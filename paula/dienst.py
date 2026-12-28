"""Die Schnittstelle des Dienstes (HTTP, JSON). Sie reicht nur an `Planer` weiter.

Zugang, bewusst einfach: Wer den Link eines Events hat (`/api/e/<schlüssel>`), ist dabei. Wer gerade handelt,
sagt der Kopf `X-Paula-Person` (Nummer der Person). Wer bei einem Event dabei ist, legt eigene Events an; Titel,
Zeitraum und Löschen stehen dem Anleger zu (Schutz vor Versehen, keine Sicherheit). Der Betreiber darf alles.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import html
import json
import logging
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import aiohttp
from aiohttp import web

from . import erinnern, kalender, konnektor, mail, melden, push, texte, versionswort
from .anmeldung import Anmeldung, AnmeldeFehler
from .einstellungen import Einstellungen
from .regeln import Fehler
from .speicher import Planer

PLANER = web.AppKey("planer", Planer)
EINSTELLUNGEN = web.AppKey("einstellungen", Einstellungen)
WER = web.RequestKey("wer", object)  # Nummer der handelnden Person oder None
SPRACHE = web.RequestKey("sprache", str)
BREMSEN = web.AppKey("bremsen", dict)
ANMELDUNG = web.AppKey("anmeldung", Anmeldung)
_STATUS = {"unbekannt": 404, "kein_zugang": 403, "nur_anleger": 403, "zu_viele": 429, "zu_viele_events": 429,
           "mail_fehlt": 503}
WEB = Path(__file__).parent / "web"  # die Web-App: statische Dateien, vom Dienst selbst ausgeliefert
# Die Arten der Dateien stehen hier fest (nicht jedes System kennt alle Endungen); anderes liefert der Dienst nicht aus.
_DATEI_ARTEN = {".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".txt": "text/plain",
                ".png": "image/png", ".html": "text/html", ".webp": "image/webp"}
# Symbole der installierten App (erzeugt aus symbol.svg, siehe docs/umsetzung.md).
_SYMBOLE = (("symbol-192.png", "192x192", "any"), ("symbol-512.png", "512x512", "any"), ("symbol-maske-512.png", "512x512", "maskable"))
ERINNERN_ALLE_S = 60  # so oft schaut der Dienst nach fälligen Erinnerungen
# Der Link eines Events ist geheim: nichts von fremden Servern laden, die Adresse nicht weitersagen.
_SEITE_KOEPFE = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-cache",
}


def _sprache(anfrage: web.Request) -> str:
    return texte.sprache_aus_kopf(anfrage.headers.get("Accept-Language"))


def _sprache_aus(daten: dict, anfrage: web.Request) -> str:
    """Sprache aus dem Körper, wenn es ein bekannter Katalog ist, sonst die des Browsers (Issue #41)."""
    sprache = daten.get("sprache")
    return sprache if isinstance(sprache, str) and sprache in texte.KATALOGE else _sprache(anfrage)


@web.middleware
async def _fehler(anfrage: web.Request, handler):
    """Fachliche Fehler werden zu einer Antwort mit Kennung und Text in der Sprache der Person."""
    try:
        return await handler(anfrage)
    except Fehler as f:
        sprache = anfrage.get(SPRACHE) or _sprache(anfrage)
        meldung = texte.text(sprache, "fehler." + f.code, **f.angaben)
        return web.json_response({"fehler": f.code, "meldung": meldung}, status=_STATUS.get(f.code, 400))


async def _daten(anfrage: web.Request) -> dict:
    try:
        daten = await anfrage.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise Fehler("eingabe") from None
    if not isinstance(daten, dict):
        raise Fehler("eingabe")
    return daten


def _nummer(anfrage: web.Request, name: str) -> int:
    wert = anfrage.match_info[name]
    # Höchstens 18 Ziffern: Mehr fasst die Datenbank nicht (64 Bit), eine längere Nummer gibt es also nicht.
    if not wert.isascii() or not wert.isdigit() or len(wert) > 18:
        raise Fehler("unbekannt")
    return int(wert)


def _planer(anfrage: web.Request) -> Planer:
    return anfrage.app[PLANER]


def _event(anfrage: web.Request) -> tuple[Planer, int]:
    """Event zum Link; dazu die handelnde Person, falls angegeben (bestimmt auch die Sprache von Meldungen)."""
    planer = _planer(anfrage)
    event_id = planer.event_zu_schluessel(anfrage.match_info["schluessel"])
    anfrage[WER] = None
    kopf = anfrage.headers.get("X-Paula-Person", "")
    if kopf.isascii() and kopf.isdigit():
        try:
            person = planer.person_lesen(event_id, int(kopf))
            anfrage[WER], anfrage[SPRACHE] = person["id"], person["sprache"]
        except Fehler:
            pass  # Die Person wurde inzwischen entfernt: weiter ohne Namen.
    return planer, event_id


def _wurzel(anfrage: web.Request) -> str:
    """Öffentliche Adresse der Instanz (aus den Einstellungen, sonst die des Aufrufs)."""
    return anfrage.app[EINSTELLUNGEN].adresse or f"{anfrage.scheme}://{anfrage.host}"


def _antwort(planer: Planer, event_id: int, status: int = 200, **inhalt) -> web.Response:
    """Jede Änderung meldet den neuen Stand des Events mit; die App erkennt daran, ob sie neu laden muss."""
    return web.json_response({"stand": planer.stand_nummer(event_id), **inhalt}, status=status)


# ---- Allgemein -------------------------------------------------------------------------------------------------

def _version() -> tuple[str, str]:
    """Stand der Software: merkbarer Name mit Datum („Fuchs-Laterne · 6.12.2026“) und die Commit-Kennung; sonst leer."""
    try:
        r = subprocess.run(["git", "-C", str(Path(__file__).resolve().parent.parent), "log", "-1", "--format=%h %cs"],
                           capture_output=True, text=True, timeout=5)
        kennung, datum = r.stdout.split() if r.returncode == 0 else ("", "")
    except (OSError, subprocess.SubprocessError, ValueError):
        return "", ""
    j, m, t = datum.split("-")
    return f"{versionswort.name(kennung)} · {int(t)}.{int(m)}.{j}", kennung


VERSION, KENNUNG = _version()


def _stand_der_app() -> str:
    """Prüfsumme über alles, was der Helfer (sw.js) bevorratet: App-Dateien und Textkataloge.

    Sie und nicht die Commit-Kennung macht einen neuen Helfer. So kündigt die App nur eine neue Version an, wenn sich
    an ihr etwas geändert hat, nicht schon bei einer neuen Doku oder einer Änderung nur am Dienst (wie Frieda).
    """
    summe = hashlib.sha256()
    for datei in sorted(WEB.rglob("*")):
        if datei.is_file():
            summe.update(datei.relative_to(WEB).as_posix().encode() + b"\0" + datei.read_bytes())
    summe.update(json.dumps([texte.fuer_app(s) for s in sorted(texte.KATALOGE)], sort_keys=True).encode())
    return summe.hexdigest()[:16]


STAND_DER_APP = _stand_der_app()


async def gesundheit(anfrage: web.Request) -> web.Response:
    return web.json_response({"ok": True, "version": VERSION, "kennung": KENNUNG}, headers={"Cache-Control": "no-cache"})


async def app_texte(anfrage: web.Request) -> web.Response:
    """Textkatalog der Web-App in einer Sprache; unbekannte Sprache fällt auf Deutsch zurück."""
    return web.json_response(texte.fuer_app(anfrage.match_info["sprache"]), headers={"Cache-Control": "no-cache"})


async def app_seite(anfrage: web.Request) -> web.StreamResponse:
    """Die Web-App unter dem Link eines Events. Die Seite ist für jedes Event dieselbe; den Plan holt sie selbst."""
    try:
        _planer(anfrage).event_zu_schluessel(anfrage.match_info["schluessel"])
        status = 200
    except Fehler:
        status = 404  # Die App zeigt dann die Meldung der Schnittstelle („Das gibt es nicht (mehr).“).
    if "symbol" in anfrage.query:
        return _symbol(anfrage) if status == 200 else web.Response(status=404, headers={"Cache-Control": "no-cache"})
    if "manifest" in anfrage.query and status == 200:
        return _manifest(anfrage)
    return web.FileResponse(WEB / "index.html", status=status, headers=_SEITE_KOEPFE)


def _event_emoji(anfrage: web.Request) -> str:
    planer = _planer(anfrage)
    return planer.event_lesen(planer.event_zu_schluessel(anfrage.match_info["schluessel"]))["emoji"]


def _symbol(anfrage: web.Request) -> web.Response:
    """Symbol des Events als SVG (`/e/<s>?symbol`, randlos mit `?symbol=maske`): das Emoji auf Paulas Grün.

    Ohne Wahl ist es der Paula-Haken aus symbol.svg. Die Adresse ist die des Events; sie verrät nichts Neues.
    """
    emoji = _event_emoji(anfrage)
    if not emoji:
        inhalt = (WEB / "symbol.svg").read_text(encoding="utf-8")
    else:
        # Abgerundet für Tab und `purpose: any`; die Maskenfassung füllt alles, das Emoji bleibt im sicheren Bereich.
        ecke = "0" if anfrage.query.get("symbol") == "maske" else "22"
        groesse = "46" if ecke == "0" else "60"
        inhalt = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                  f'<rect width="100" height="100" rx="{ecke}" fill="#1F6F5B"/>'
                  f'<text x="50" y="50" font-size="{groesse}" text-anchor="middle" dominant-baseline="central">'
                  f'{html.escape(emoji)}</text></svg>')
    return web.Response(text=inhalt, content_type="image/svg+xml", charset="utf-8",
                        headers={"Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff"})


def _symbole(adresse: str, emoji: str) -> list[dict]:
    """Symbole im Manifest: ohne Wahl die festen PNGs, mit Wahl das SVG des Events (der Zusatz wechselt mit dem Emoji)."""
    if not emoji:
        return [{"src": "/app/" + datei, "sizes": groesse, "type": "image/png", "purpose": zweck} for datei, groesse, zweck in _SYMBOLE]
    zusatz = "&v=" + "-".join(f"{ord(z):x}" for z in emoji)
    return [{"src": adresse + frage + zusatz, "sizes": "any", "type": "image/svg+xml", "purpose": zweck}
            for frage, zweck in (("?symbol", "any"), ("?symbol=maske", "maskable"))]


def _manifest(anfrage: web.Request) -> web.Response:
    """Beschreibung der installierbaren App (`/e/<s>?manifest`): Sie startet im Event, aus dem heraus sie installiert wurde.

    Name und Kennung gehören zum Event: Jedes Symbol auf dem Startbildschirm trägt den Titel seines Events und öffnet
    genau dieses. `scope` bleibt `/`, sonst verließe ein Wechsel des Events auf dem iPhone die App.
    """
    planer = _planer(anfrage)
    schluessel = anfrage.match_info["schluessel"]
    event = planer.event_lesen(planer.event_zu_schluessel(schluessel))
    adresse = "/e/" + schluessel
    inhalt = {
        "id": adresse, "scope": "/", "start_url": adresse, "display": "standalone", "lang": event["sprache"],
        "name": event["titel"], "short_name": event["titel"],
        "background_color": "#F2F4F0", "theme_color": "#F2F4F0",
        "icons": _symbole(adresse, event["emoji"]),
    }
    return web.json_response(inhalt, content_type="application/manifest+json", headers={"Cache-Control": "no-cache"})


async def app_helfer(anfrage: web.Request) -> web.StreamResponse:
    """Der Service Worker der App (ohne Netz, Mitteilungen). Er liegt ganz oben, damit er für alle Events gilt."""
    kopf = {"Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'"}
    return web.Response(text=helfer_quelltext(), headers=kopf)


def helfer_quelltext() -> str:
    """sw.js mit dem Stand der Software: Jede neue Version ist so ein neuer Helfer, den der Browser als Update erkennt.

    Den Stand liest diese Funktion bei jedem Abruf (STAND_DER_APP, VERSION), damit Tests eine neue Version vorspielen können.
    """
    wort = VERSION.split(" · ")[0]
    quelle = (WEB / "sw.js").read_text(encoding="utf-8")
    return quelle.replace("'__KENNUNG__'", json.dumps(STAND_DER_APP)).replace("'__VERSION__'", json.dumps(wort))


async def push_schluessel(anfrage: web.Request) -> web.Response:
    """Öffentlicher Schlüssel für Mitteilungen; `null`, solange die Instanz keine Erinnerungen verschickt."""
    geheim = anfrage.app[EINSTELLUNGEN].push_schluessel
    return web.json_response({"schluessel": push.oeffentlich(geheim) if geheim else None}, headers={"Cache-Control": "no-cache"})


async def app_datei(anfrage: web.Request) -> web.StreamResponse:
    """Skript, Gestaltung, Symbol und Schriften der App. Der Browser prüft sie bei jedem Aufruf gegen (ETag)."""
    wurzel = WEB.resolve()
    try:
        pfad = (wurzel / anfrage.match_info["pfad"]).resolve()
        gefunden = wurzel in pfad.parents and pfad.suffix in _DATEI_ARTEN and pfad.is_file()
    except (ValueError, OSError):  # NUL-Byte oder zu langer Name im Pfad: keine Datei (Issue #48)
        gefunden = False
    if not gefunden:
        raise web.HTTPNotFound()
    if pfad.suffix == ".html":  # das Gerüst der Seite, für den Vorrat ohne Netz; mit denselben strengen Köpfen
        return web.FileResponse(pfad, headers=_SEITE_KOEPFE)
    art = _DATEI_ARTEN[pfad.suffix]
    kopf = {"Content-Type": art + "; charset=utf-8" if art.startswith("text/") else art,
            "Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff"}
    return web.FileResponse(pfad, headers=kopf)


async def betreiber_seite(anfrage: web.Request) -> web.StreamResponse:
    """Die geschützte Seite des Betreibers. Die Seite selbst ist nicht geheim; sie fragt nach dem Betreiber-Schlüssel."""
    return web.FileResponse(WEB / "betreiber.html", headers=_SEITE_KOEPFE)


async def link_seite(anfrage: web.Request) -> web.StreamResponse:
    """„Link erneut schicken“: für alle, die den Link ihres Events nicht mehr finden."""
    return web.FileResponse(WEB / "link.html", headers=_SEITE_KOEPFE)


async def wurzel_seite(anfrage: web.Request) -> web.StreamResponse:
    """Infoseite „Was ist Paula?“ für alle, die nur die Adresse der Instanz kennen; „Link verloren?“ ist dort verlinkt."""
    return web.FileResponse(WEB / "info.html", headers=_SEITE_KOEPFE)


def _herkunft(anfrage: web.Request) -> str:
    """Adresse des Aufrufers. Hinter dem Server davor (gleiche Maschine) nennt sie dessen Kopf X-Real-IP."""
    direkt = anfrage.remote or ""
    if direkt in ("127.0.0.1", "::1") and anfrage.headers.get("X-Real-IP"):
        return anfrage.headers["X-Real-IP"]
    return direkt


async def link_schicken(anfrage: web.Request) -> web.Response:
    """Schickt die Links aller Events, die mit dieser Adresse angelegt wurden, an genau diese Adresse.

    Die Antwort ist immer dieselbe, ob die Adresse bekannt ist oder nicht; verschickt wird im Hintergrund.
    """
    einstellungen, bremsen = anfrage.app[EINSTELLUNGEN], anfrage.app[BREMSEN]
    daten = await _daten(anfrage)
    sprache = _sprache_aus(daten, anfrage)
    anfrage[SPRACHE] = sprache
    if not einstellungen.mail_bereit:
        raise Fehler("mail_fehlt")
    if not bremsen["herkunft"].erlaubt(_herkunft(anfrage)):
        raise Fehler("zu_viele")
    email = daten.get("email")
    if not isinstance(email, str) or not email.strip():
        raise Fehler("email")
    events = _planer(anfrage).events_zu_email(email)  # prüft auch die Form der Adresse (400 bei Unsinn)
    adresse = email.strip().lower()
    if events and bremsen["adresse"].erlaubt(adresse):
        if bremsen["gesamt"].erlaubt():
            betreff, text = mail.link_mail(sprache, events, _wurzel(anfrage))
            aufgabe = asyncio.create_task(_mail_senden(einstellungen, adresse, betreff, text))
            bremsen["unterwegs"].add(aufgabe)  # festhalten, bis die Mail draußen ist
            aufgabe.add_done_callback(bremsen["unterwegs"].discard)
        else:
            logging.getLogger("paula.mail").warning("Bremse: mehr als %s Mails in der Stunde, Anfrage verworfen", mail.GESAMT[0])
    return web.json_response({"ok": True})


async def neu_seite(anfrage: web.Request) -> web.StreamResponse:
    """„Dein eigenes Event“: offene Seite, auf der jede Person ohne den Admin ein Event anlegt."""
    return web.FileResponse(WEB / "neu.html", headers=_SEITE_KOEPFE)


async def event_neu(anfrage: web.Request) -> web.Response:
    """Legt über die offene Seite ein Event an; die Person ist danach Anleger (`ich` ist ihre Nummer).

    Die Bremsen prüfen vorher und zählen erst nach dem Gelingen, damit Vertipper das Kontingent nicht verbrauchen.
    """
    bremsen = anfrage.app[BREMSEN]
    daten = await _daten(anfrage)
    anfrage[SPRACHE] = _sprache_aus(daten, anfrage)
    daten.setdefault("sprache", anfrage[SPRACHE])
    herkunft = _herkunft(anfrage)
    if not bremsen["neu_herkunft"].frei(herkunft) or not bremsen["neu_gesamt"].frei():
        raise Fehler("zu_viele_events")
    event = _planer(anfrage).event_anlegen_offen(daten)
    bremsen["neu_herkunft"].zaehlen(herkunft)
    bremsen["neu_gesamt"].zaehlen()
    aufgabe = asyncio.create_task(_neu_melden(anfrage.app[EINSTELLUNGEN], _planer(anfrage), event))
    bremsen["unterwegs"].add(aufgabe)  # festhalten, bis die Meldung draußen ist
    aufgabe.add_done_callback(bremsen["unterwegs"].discard)
    return web.json_response({"event": event}, status=201)


async def _neu_melden(einstellungen: Einstellungen, planer: Planer, event: dict) -> None:
    """Meldet ein neues Event an Telegram; Fehler nur als eine Logzeile mit der Fehlerart (nie Text oder Traceback)."""
    if not einstellungen.telegram_bereit:
        return
    try:
        name = planer.person_lesen(event["id"], event["ich"])["name"]
        text = melden.nachricht(einstellungen, event, name)
    except Exception as e:
        logging.getLogger("paula.melden").warning("Telegram-Meldung fehlgeschlagen: %s", type(e).__name__)
        return
    await melden.senden(einstellungen, text)


async def _mail_senden(einstellungen: Einstellungen, an: str, betreff: str, text: str) -> None:
    try:
        await asyncio.to_thread(mail.senden, einstellungen, an, betreff, text)
    except Exception:
        logging.getLogger("paula.mail").exception("Mail konnte nicht verschickt werden")


# ---- Betreiber -------------------------------------------------------------------------------------------------

def _betreiber(anfrage: web.Request) -> Planer:
    schluessel = anfrage.app[EINSTELLUNGEN].betreiber_schluessel
    kopf = anfrage.headers.get("Authorization", "")
    if not schluessel or not hmac.compare_digest(kopf.encode(), ("Bearer " + schluessel).encode()):
        raise Fehler("kein_zugang")
    return _planer(anfrage)


def _fuer_betreiber(anfrage: web.Request, planer: Planer, event: dict) -> dict:
    """Ein Event, wie der Betreiber es sieht: dazu der Link zum Weitergeben und der Name des Anlegers."""
    name = planer.person_lesen(event["id"], event["anleger"])["name"] if event["anleger"] else None
    return {**event, "link": f"{_wurzel(anfrage)}/e/{event['schluessel']}", "anleger_name": name}


async def events_lesen(anfrage):
    planer = _betreiber(anfrage)
    return web.json_response({"events": [_fuer_betreiber(anfrage, planer, e) for e in planer.events()]},
                             headers={"Cache-Control": "no-store"})


async def event_anlegen(anfrage):
    planer = _betreiber(anfrage)
    return web.json_response({"event": _fuer_betreiber(anfrage, planer, planer.event_anlegen(await _daten(anfrage)))}, status=201)


async def event_aendern(anfrage):
    planer = _betreiber(anfrage)
    return web.json_response({"event": planer.event_aendern(_nummer(anfrage, "id"), await _daten(anfrage))})


async def event_loeschen(anfrage):
    _betreiber(anfrage).event_loeschen(_nummer(anfrage, "id"))
    return web.json_response({"ok": True})


# ---- Innerhalb eines Events ------------------------------------------------------------------------------------

async def stand(anfrage):
    """Der ganze Plan. Mit `?seit=<stand>` kommt 304 ohne Inhalt, wenn sich nichts geändert hat."""
    planer, event_id = _event(anfrage)
    if anfrage.query.get("seit") == str(planer.stand_nummer(event_id)):
        return web.Response(status=304)
    return web.json_response(planer.stand(event_id))


def _wer(anfrage: web.Request) -> int:
    """Die handelnde Person; ohne sie geht nicht, was einer Person zugerechnet wird."""
    if anfrage[WER] is None:
        raise Fehler("wer_fehlt")
    return anfrage[WER]


async def einstellung_setzen(anfrage):
    """Die Art der Schnelleingabe und das Symbol dürfen alle Beteiligten ändern, Titel und Zeitraum nur der Anleger."""
    planer, event_id = _event(anfrage)
    daten = await _daten(anfrage)
    if "schnell_art" in daten:
        event = planer.schnell_art_setzen(event_id, daten)
    elif "emoji" in daten:
        event = planer.symbol_setzen(event_id, daten)
    else:
        event = planer.event_aendern_durch(event_id, _wer(anfrage), daten)
    return _antwort(planer, event_id, event=event)


async def eigenes_event_anlegen(anfrage):
    """Wer dabei ist, legt ein eigenes Event an und ist dort sofort dabei (`ich` ist die Nummer im neuen Event)."""
    planer, event_id = _event(anfrage)
    return web.json_response({"event": planer.event_anlegen_durch(event_id, _wer(anfrage), await _daten(anfrage))}, status=201)


async def eigenes_event_loeschen(anfrage):
    planer, event_id = _event(anfrage)
    planer.event_loeschen_durch(event_id, _wer(anfrage))
    return web.json_response({"ok": True})


async def link_ersetzen(anfrage):
    """Neuer Link für das Event (nur der Anleger); der alte öffnet danach nichts mehr."""
    planer, event_id = _event(anfrage)
    return web.json_response({"schluessel": planer.link_ersetzen(event_id, _wer(anfrage))}, headers={"Cache-Control": "no-store"})


async def adressen(anfrage):
    """Persönliche Adressen für Konnektor und Kalender-Abo, gebaut aus der Adresse der Instanz."""
    planer, event_id = _event(anfrage)
    schluessel = planer.adressen(event_id, _nummer(anfrage, "id"))
    wurzel = _wurzel(anfrage)
    return web.json_response({
        "konnektor": f"{wurzel}/mcp/{schluessel['verbindung']}",
        "kalender_alles": f"{wurzel}/kalender/{schluessel['kalender']}/alles.ics",
        "kalender_meins": f"{wurzel}/kalender/{schluessel['kalender']}/meins.ics",
        "kalender_alle_alles": f"{wurzel}/kalender/{schluessel['kalender_alle']}/alles.ics",
        "kalender_alle_meins": f"{wurzel}/kalender/{schluessel['kalender_alle']}/meins.ics",
        "anmeldung": anfrage.app[EINSTELLUNGEN].anmeldung,  # zeigt der App, ob es Code und Liste gibt (#78)
    })


async def kalender_wahl(anfrage):
    """Welche Arten im Kalender-Abo dieser Person erscheinen: lesen (GET) oder ändern (PATCH); der Stand zählt nicht weiter."""
    planer, event_id = _event(anfrage)
    person = planer.person_lesen(event_id, _nummer(anfrage, "id"))
    anfrage[SPRACHE] = person["sprache"]  # Meldungen in der Sprache der Person, um deren Wahl es geht
    if anfrage.method == "PATCH":
        return web.json_response(planer.kalender_wahl_setzen(event_id, person["id"], await _daten(anfrage)))
    return web.json_response(planer.kalender_wahl(event_id, person["id"]))


async def geraet_anmelden(anfrage):
    """Dieses Gerät bekommt die Erinnerungen der handelnden Person (Abo beim Push-Dienst und Zeitzone des Geräts)."""
    planer, event_id = _event(anfrage)
    planer.geraet_anmelden(event_id, _wer(anfrage), await _daten(anfrage))
    return web.json_response({"ok": True})


async def geraet_abmelden(anfrage):
    planer, event_id = _event(anfrage)
    planer.geraet_abmelden(event_id, await _daten(anfrage))
    return web.json_response({"ok": True})


def _durch(anfrage: web.Request) -> tuple:
    """Wer in der App handelt (für den Verlauf eines Eintrags); ohne Kopf bleibt die Änderung ohne Namen."""
    return anfrage[WER], "app"


def _sammlung(name: str, anlegen: str, aendern: str, loeschen: str, durch: bool = False):
    """Anlegen, Ändern und Löschen für Personen, Arten, Zusatzfelder und Einträge folgen demselben Muster.

    Mit `durch` erfahren Anlegen und Ändern, wer handelt (nur Einträge haben einen Verlauf)."""

    def mehr(anfrage):
        return {"durch": _durch(anfrage)} if durch else {}

    async def neu(anfrage):
        planer, event_id = _event(anfrage)
        ding = getattr(planer, anlegen)(event_id, await _daten(anfrage), **mehr(anfrage))
        return _antwort(planer, event_id, 201, **{name: ding})

    async def anders(anfrage):
        planer, event_id = _event(anfrage)
        ding = getattr(planer, aendern)(event_id, _nummer(anfrage, "id"), await _daten(anfrage), **mehr(anfrage))
        return _antwort(planer, event_id, **{name: ding})

    async def weg(anfrage):
        planer, event_id = _event(anfrage)
        getattr(planer, loeschen)(event_id, _nummer(anfrage, "id"))
        return _antwort(planer, event_id)

    return neu, anders, weg


async def schnelleingabe(anfrage):
    planer, event_id = _event(anfrage)
    eintrag = planer.schnelleingabe(event_id, await _daten(anfrage), anfrage[WER], durch=_durch(anfrage))
    return _antwort(planer, event_id, 201, eintrag=eintrag)


async def unterpunkt_setzen(anfrage):
    planer, event_id = _event(anfrage)
    eintrag = planer.unterpunkt_setzen(event_id, _nummer(anfrage, "id"), _nummer(anfrage, "punkt"), await _daten(anfrage),
                                       durch=_durch(anfrage))
    return _antwort(planer, event_id, eintrag=eintrag)


async def verlauf(anfrage):
    """Der Verlauf eines Eintrags; die App holt ihn erst, wenn er aufgeklappt wird. Lesen ändert nichts."""
    planer, event_id = _event(anfrage)
    return web.json_response(planer.verlauf(event_id, _nummer(anfrage, "id")))


async def mcp(anfrage):
    """Der Konnektor für die Claude-App: eine Nachricht (JSON-RPC) hinein, eine Antwort heraus (`konnektor.py`).

    Der Schlüssel in der Adresse sagt, wer spricht; ein unbekannter bekommt 404 wie jede andere unbekannte Adresse.
    """
    zugang = konnektor.zugang(_planer(anfrage), anfrage.match_info["schluessel"],
                              anfrage.app[EINSTELLUNGEN].betreiber_schluessel, _wurzel(anfrage))
    return await _konnektor_antwort(anfrage, zugang)


async def _konnektor_antwort(anfrage: web.Request, zugang: konnektor.Zugang) -> web.Response:
    anfrage[SPRACHE] = zugang.sprache
    try:
        nachricht = await anfrage.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise Fehler("eingabe") from None
    antwort = konnektor.antwort(zugang, nachricht)
    if antwort is None:
        return web.Response(status=202)  # Mitteilung ohne Kennung: angenommen, nichts zu sagen
    return web.json_response(antwort, headers={"Cache-Control": "no-store"})


# ---- Anmeldung für Claude (#78): nur bei eingeschalteter Einstellung `anmeldung` --------------------------------

_ANFRAGE_FELDER = ("response_type", "client_id", "redirect_uri", "code_challenge", "code_challenge_method", "state",
                   "resource")


def _ressource(anfrage: web.Request) -> str:
    return _wurzel(anfrage) + "/mcp"


def _nicht_angemeldet(wurzel: str) -> web.Response:
    """401 mit dem Verweis auf die Beschreibung der Ressource; daran beginnt Claude die Anmeldung."""
    wo = wurzel + "/.well-known/oauth-protected-resource/mcp"
    return web.json_response({"error": "invalid_token"}, status=401,
                             headers={"WWW-Authenticate": f'Bearer resource_metadata="{wo}"'})


async def ressource_beschreibung(anfrage):
    wurzel = _wurzel(anfrage)
    return web.json_response({"resource": wurzel + "/mcp", "authorization_servers": [wurzel],
                              "bearer_methods_supported": ["header"]})


async def server_beschreibung(anfrage):
    w = _wurzel(anfrage)
    return web.json_response({
        "issuer": w, "authorization_endpoint": w + "/authorize", "token_endpoint": w + "/token",
        "registration_endpoint": w + "/register", "code_challenge_methods_supported": ["S256"],
        "response_types_supported": ["code"], "grant_types_supported": ["authorization_code", "refresh_token"],
        "token_endpoint_auth_methods_supported": ["none"]})


async def registrieren(anfrage):
    try:
        daten = await anfrage.json()
        return web.json_response(anfrage.app[ANMELDUNG].registrieren(daten), status=201,
                                 headers={"Cache-Control": "no-store"})
    except (json.JSONDecodeError, UnicodeDecodeError):
        return web.json_response({"error": "invalid_client_metadata"}, status=400)
    except AnmeldeFehler as f:
        return web.json_response({"error": str(f)}, status=400)


def _anfrage_pruefen(anfrage: web.Request, werte: dict) -> None:
    """Wirft AnmeldeFehler, wenn die Autorisierungsanfrage nicht in allen Angaben stimmt."""
    resource = werte.get("resource")
    if werte.get("response_type") != "code" or werte.get("code_challenge_method") != "S256" \
            or (resource is not None and resource != _ressource(anfrage)):
        raise AnmeldeFehler("invalid_request")
    anfrage.app[ANMELDUNG].anfrage_pruefen(werte.get("client_id"), werte.get("redirect_uri"), werte.get("code_challenge"))


def _anmeldeseite(anfrage: web.Request, werte: dict, status: int = 200, meldung: str = "", formular: bool = True):
    """Die Seite ohne Skript; Absenden nur an sich selbst, Weiterleitung nur an den Rücksprung der Anfrage."""
    sprache, e = _sprache(anfrage), html.escape
    t = lambda schluessel: e(texte.text(sprache, "anmeldung." + schluessel))  # noqa: E731
    teile = [f'<!doctype html><html lang="{sprache}"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width, initial-scale=1">'
             f'<title>{t("titel")}</title></head><body><main><h1>{t("titel")}</h1>']
    if meldung:
        teile.append(f'<p role="alert">{t(meldung)}</p>')
    ziel = "'self'"
    if formular:
        verborgen = "".join(f'<input type="hidden" name="{n}" value="{e(werte[n])}">' for n in _ANFRAGE_FELDER if n in werte)
        teile.append(f'<p>{t("text")}</p><form method="post" action="/authorize">{verborgen}'
                     f'<label for="code">{t("feld")}</label> <input id="code" name="code" required autocomplete="off"'
                     f' autocapitalize="characters" spellcheck="false"> <button type="submit">{t("knopf")}</button></form>')
        ziel += " " + werte["redirect_uri"].replace(";", "%3B").replace(",", "%2C")
    teile.append("</main></body></html>")
    koepfe = {"Content-Security-Policy": f"default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action {ziel}",
              "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"}
    return web.Response(text="".join(teile), status=status, content_type="text/html", headers=koepfe)


def _anfrage_werte(daten) -> dict:
    return {n: daten[n] for n in _ANFRAGE_FELDER if isinstance(daten.get(n), str)}


async def anmeldeseite(anfrage):
    werte = _anfrage_werte(anfrage.query)
    try:
        _anfrage_pruefen(anfrage, werte)
    except AnmeldeFehler:
        return _anmeldeseite(anfrage, werte, 400, "ungueltig", formular=False)
    return _anmeldeseite(anfrage, werte)


async def anmelden(anfrage):
    daten = await anfrage.post()
    werte = _anfrage_werte(daten)
    try:
        _anfrage_pruefen(anfrage, werte)
    except AnmeldeFehler:
        return _anmeldeseite(anfrage, werte, 400, "ungueltig", formular=False)
    try:
        code = anfrage.app[ANMELDUNG].autorisieren(daten.get("code"), werte["client_id"], werte["redirect_uri"],
                                                   werte["code_challenge"])
    except AnmeldeFehler as f:
        bremse = str(f) == "bremse"
        return _anmeldeseite(anfrage, werte, 429 if bremse else 400, "bremse" if bremse else "falsch")
    rueck = werte["redirect_uri"]
    zusatz = {"code": code, **({"state": werte["state"]} if "state" in werte else {})}
    ort = rueck + ("&" if "?" in rueck else "?") + urlencode(zusatz)
    return web.Response(status=302, headers={"Location": ort, "Cache-Control": "no-store"})


async def token(anfrage):
    daten = {k: v for k, v in (await anfrage.post()).items() if isinstance(v, str)}
    try:
        if "resource" in daten and daten["resource"] != _ressource(anfrage):
            raise AnmeldeFehler("invalid_target")
        antwort, status = anfrage.app[ANMELDUNG].token(daten), 200
    except AnmeldeFehler as f:
        antwort, status = {"error": str(f)}, 400
    return web.json_response(antwort, status=status, headers={"Cache-Control": "no-store", "Pragma": "no-cache"})


async def mcp_angemeldet(anfrage):
    """Der Konnektor für angemeldete Verbindungen: Access-Token im Kopf statt Schlüssel in der Adresse."""
    kopf = anfrage.headers.get("Authorization", "")
    verbindung = anfrage.app[ANMELDUNG].zugang(kopf[7:]) if kopf.startswith("Bearer ") else None
    if verbindung is None:
        return _nicht_angemeldet(_wurzel(anfrage))
    return await _konnektor_antwort(anfrage, konnektor.zugang_angemeldet(_planer(anfrage), verbindung, _wurzel(anfrage)))


# Verbindungen der Person in der App (Teil B): Code erzeugen, Liste, Trennen.

def _zeit(sekunden: float | None) -> str | None:
    return None if sekunden is None else datetime.fromtimestamp(sekunden, timezone.utc).isoformat()


async def claude_code(anfrage):
    """Neuer Einmal-Code für die Verbindung der Person; ein offener alter verfällt."""
    _, event_id = _event(anfrage)
    neu = anfrage.app[ANMELDUNG].code_erzeugen(event_id, _nummer(anfrage, "id"))
    return web.json_response({"code": neu["code"], "gueltig_bis": _zeit(neu["gueltig_bis"])}, status=201,
                             headers={"Cache-Control": "no-store"})


async def claude_liste(anfrage):
    """Die Anmeldungen der eigenen Verbindung, danach der Eintrag „über Adresse“; dazu die feste Adresse für Claude."""
    _, event_id = _event(anfrage)
    liste = [{**a, "seit": _zeit(a["seit"]), "zuletzt": _zeit(a["zuletzt"])}
             for a in anfrage.app[ANMELDUNG].anmeldungen(event_id, _nummer(anfrage, "id"))]
    return web.json_response({"mcp": _ressource(anfrage), "liste": [*liste, {"id": "adresse"}]},
                             headers={"Cache-Control": "no-store"})


async def claude_trennen(anfrage):
    """Trennt eine Familie der eigenen Verbindung; `adresse` ersetzt stattdessen den Schlüssel der Verbindung."""
    _, event_id = _event(anfrage)
    person_id, familie = _nummer(anfrage, "id"), anfrage.match_info["familie"]
    if familie == "adresse":
        anfrage.app[ANMELDUNG].adresse_ersetzen(event_id, person_id)
    elif not anfrage.app[ANMELDUNG].trennen(event_id, person_id, familie):
        raise Fehler("unbekannt")
    return web.Response(status=204)


def _anmeldung_einrichten(app: web.Application) -> None:
    einstellungen = app[EINSTELLUNGEN]
    app[ANMELDUNG] = Anmeldung(app[PLANER], loopback=einstellungen.anmeldung_loopback)
    r = app.router
    r.add_get("/.well-known/oauth-protected-resource/mcp", ressource_beschreibung)
    r.add_get("/.well-known/oauth-authorization-server", server_beschreibung)
    r.add_post("/register", registrieren)
    r.add_get("/authorize", anmeldeseite)
    r.add_post("/authorize", anmelden)
    r.add_post("/token", token)
    r.add_post("/mcp", mcp_angemeldet)
    claude = "/api/e/{schluessel}/personen/{id}/claude"
    r.add_post(claude + "/code", claude_code)
    r.add_get(claude, claude_liste)
    r.add_delete(claude + "/{familie}", claude_trennen)


async def kalender_abo(anfrage):
    """Das Kalender-Abo einer Person für ein Event oder für alle ihre Events (`kalender.py`): `alles.ics` oder `meins.ics`.

    Der Schlüssel in der Adresse sagt, wessen Kalender es ist; ein unbekannter bekommt 404. Kalender-Apps fragen
    regelmäßig nach; hat sich nichts geändert, genügt ihnen die Antwort 304 (ETag).
    """
    planer = _planer(anfrage)
    paare, alle_events = planer.personen_zu_kalender(anfrage.match_info["schluessel"])
    inhalt = kalender.erzeugen(planer, paare, anfrage.match_info["welcher"] == "meins", alle_events).encode()
    marke = '"' + hashlib.sha256(inhalt).hexdigest()[:32] + '"'
    kopf = {"ETag": marke, "Cache-Control": "private, no-cache", "X-Content-Type-Options": "nosniff"}
    if anfrage.headers.get("If-None-Match") == marke:
        return web.Response(status=304, headers=kopf)
    return web.Response(body=inhalt, headers={**kopf, "Content-Type": "text/calendar; charset=utf-8"})


async def _erinnerungen(app: web.Application):
    """Läuft neben dem Dienst her und verschickt jede Minute, was fällig ist (`erinnern.py`)."""
    einstellungen, planer = app[EINSTELLUNGEN], app[PLANER]

    async def schleife():
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as sitzung:
            async def senden(geraet, nutzlast):
                return await push.senden(sitzung, geraet, nutzlast, einstellungen.push_schluessel, einstellungen.push_kontakt)

            while True:
                try:
                    await erinnern.lauf(planer, senden)
                except Exception:
                    logging.getLogger("paula.erinnern").exception("Lauf der Erinnerungen gescheitert")
                await asyncio.sleep(ERINNERN_ALLE_S)

    aufgabe = asyncio.create_task(schleife())
    yield
    aufgabe.cancel()
    await asyncio.gather(aufgabe, return_exceptions=True)


def app_bauen(einstellungen: Einstellungen, planer: Planer | None = None) -> web.Application:
    app = web.Application(middlewares=[_fehler], client_max_size=256 * 1024)
    app[EINSTELLUNGEN] = einstellungen
    app[PLANER] = planer or Planer(einstellungen.daten)
    app[BREMSEN] = {"adresse": mail.Bremse(*mail.JE_ADRESSE), "herkunft": mail.Bremse(*mail.JE_HERKUNFT),
                    "gesamt": mail.Bremse(*mail.GESAMT), "unterwegs": set(),
                    # Offene Seite „/neu“: 3 neue Events je Stunde je Herkunft, 30 je 24 Stunden insgesamt.
                    "neu_herkunft": mail.Bremse(3, 60 * 60), "neu_gesamt": mail.Bremse(30, 24 * 60 * 60)}

    async def schliessen(app):
        app[PLANER].schliessen()

    app.on_cleanup.append(schliessen)
    if einstellungen.push_schluessel:
        app.cleanup_ctx.append(_erinnerungen)
    r = app.router
    r.add_get("/api/gesundheit", gesundheit)
    r.add_get("/", wurzel_seite)
    r.add_get("/link", link_seite)
    r.add_post("/api/link", link_schicken)
    r.add_get("/neu", neu_seite)
    r.add_post("/api/neu", event_neu)
    r.add_get("/admin", betreiber_seite)
    r.add_get("/api/texte/{sprache}", app_texte)
    r.add_get("/api/push", push_schluessel)
    r.add_get("/sw.js", app_helfer)
    r.add_get("/e/{schluessel}", app_seite)
    r.add_get("/app/{pfad:.+}", app_datei)
    r.add_get("/web/texte/{sprache}", app_texte)
    r.add_get("/web/{pfad:.+}", app_datei)
    r.add_get("/api/betreiber/events", events_lesen)
    r.add_post("/api/betreiber/events", event_anlegen)
    r.add_patch("/api/betreiber/events/{id}", event_aendern)
    r.add_delete("/api/betreiber/events/{id}", event_loeschen)
    e = "/api/e/{schluessel}"
    r.add_get(e, stand)
    r.add_patch(e, einstellung_setzen)
    r.add_delete(e, eigenes_event_loeschen)
    r.add_post(e + "/link", link_ersetzen)
    r.add_post(e + "/events", eigenes_event_anlegen)
    r.add_get(e + "/personen/{id}/adressen", adressen)
    r.add_get(e + "/personen/{id}/kalender", kalender_wahl)
    r.add_patch(e + "/personen/{id}/kalender", kalender_wahl)
    r.add_put(e + "/geraet", geraet_anmelden)
    r.add_delete(e + "/geraet", geraet_abmelden)
    for pfad, name, anlegen, aendern, loeschen, durch in (
        ("personen", "person", "person_anlegen", "person_aendern", "person_entfernen", False),
        ("arten", "art", "art_anlegen", "art_aendern", "art_loeschen", False),
        ("felder", "feld", "feld_anlegen", "feld_aendern", "feld_loeschen", False),
        ("eintraege", "eintrag", "eintrag_anlegen", "eintrag_aendern", "eintrag_loeschen", True),
    ):
        neu, anders, weg = _sammlung(name, anlegen, aendern, loeschen, durch)
        r.add_post(f"{e}/{pfad}", neu)
        r.add_patch(f"{e}/{pfad}/{{id}}", anders)
        r.add_delete(f"{e}/{pfad}/{{id}}", weg)
    r.add_post(e + "/eintraege/schnell", schnelleingabe)
    r.add_patch(e + "/eintraege/{id}/unterpunkte/{punkt}", unterpunkt_setzen)
    r.add_get(e + "/eintraege/{id}/verlauf", verlauf)
    r.add_post("/mcp/{schluessel}", mcp)
    r.add_get("/kalender/{schluessel}/{welcher:alles|meins}.ics", kalender_abo)
    if einstellungen.anmeldung:
        _anmeldung_einrichten(app)
    return app
