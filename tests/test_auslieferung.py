"""Auslieferung (Paket 7): Seite des Betreibers, „Link erneut schicken“ mit Mail und Bremse, Sicherung, Einstellungen.

Alle Daten und Adressen sind erfunden.
"""
import asyncio
import importlib
import importlib.util
import json
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path

import pytest

from paula import mail, sichern, texte
from paula.dienst import BREMSEN, WEB, app_bauen
from paula.einstellungen import Einstellungen, laden
from paula.speicher import Planer

BETREIBER = {"Authorization": "Bearer betreiber-geheim"}
REPO = Path(__file__).resolve().parent.parent


@pytest.fixture
def postfach(tmp_path):
    return tmp_path / "mails.jsonl"


def mails(postfach):
    return [json.loads(z) for z in postfach.read_text(encoding="utf-8").splitlines()] if postfach.exists() else []


@pytest.fixture
async def dienst(aiohttp_client, fest, postfach):
    """Dienst mit Postfach-Datei; Ida legt ein eigenes Event mit ihrer Adresse an (Weihnachten ist vom Betreiber)."""
    planer, event, personen = fest
    eigenes = planer.event_anlegen_durch(event["id"], personen["Ida"], {
        "titel": "Silvester am See", "erster_tag": "2026-12-31", "letzter_tag": "2027-01-01", "email": "Ida@Beispiel.example"})
    einstellungen = Einstellungen(daten=":memory:", adresse="https://paula.example", betreiber_schluessel="betreiber-geheim",
                                  mail_datei=str(postfach))
    client = await aiohttp_client(app_bauen(einstellungen, planer))
    client.eigenes = eigenes
    return client


async def abschicken(client, email, **mehr):
    antwort = await client.post("/api/link", json={"email": email, **mehr})
    await asyncio.gather(*client.app[BREMSEN]["unterwegs"])  # die Mail geht im Hintergrund hinaus
    return antwort


# ---- Seiten --------------------------------------------------------------------------------------------------------

async def test_seiten_ohne_event_mit_strengen_koepfen(dienst):
    # Die Startadresse liefert seit Issue #40 die Infoseite „Was ist Paula?“ (keine Weiterleitung nach /link mehr).
    for pfad, skript in (("/", "/web/info.js"), ("/link", "/web/link.js"), ("/admin", "/web/betreiber.js")):
        antwort = await dienst.get(pfad, allow_redirects=False)
        assert antwort.status == 200 and skript in await antwort.text(), pfad
        assert "default-src 'self'" in antwort.headers["Content-Security-Policy"]
        assert antwort.headers["Referrer-Policy"] == "no-referrer"
    for datei in ("info.js", "link.js", "betreiber.js", "seite.js"):
        assert (await dienst.get("/web/" + datei)).status == 200
        assert (await dienst.get("/app/" + datei)).status == 200  # bleibt für Geräte mit altem Stand der Seiten


async def test_pfad_mit_nul_byte_bekommt_404(dienst, caplog):
    # Issue #48: ein NUL-Byte im Pfad ließ `Path.resolve()` mit ValueError scheitern (500 statt 404).
    for pfad in ("/app/app.css%00.js", "/web/app.css%00.js", "/app/%00"):
        assert (await dienst.get(pfad)).status == 404, pfad
    assert "ValueError" not in caplog.text
    for pfad in ("/app/app.css", "/web/app.css"):
        antwort = await dienst.get(pfad)
        assert antwort.status == 200 and antwort.headers["X-Content-Type-Options"] == "nosniff", pfad
    assert (await dienst.get("/app/gibt-es-nicht.css")).status == 404
    assert (await dienst.get("/app/" + "a" * 300 + ".css")).status == 404  # zu langer Name: OSError, ebenfalls 404
    assert (await dienst.get("/app/../dienst.py", skip_auto_headers=())).status == 404


def test_seiten_laden_nichts_fremdes_und_kennen_ihre_texte():
    for datei in ("index.html", "app.js", "link.html", "betreiber.html", "link.js", "betreiber.js", "seite.js", "info.html",
                  "info.js"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        assert not re.search(r"https?://(?!www\.w3\.org/)", inhalt), datei
        assert "style=" not in inhalt, datei  # die strenge Content-Security-Policy erlaubt keine
        for schluessel in re.findall(r"\bte?\('([a-z0-9_.]+)'", inhalt):
            if schluessel.endswith("."):
                continue  # zusammengesetzter Schlüssel ('gruppe.' + …); den prüfen die Tests der Oberfläche
            for sprache in ("de", "en"):
                assert "app." + schluessel in texte.KATALOGE[sprache], (datei, schluessel)
    # Die Texte dieser Runde stehen in beiden Katalogen (Pfeilknöpfe, Frist, Event löschen, eigenes Emoji, Betrieb).
    for schluessel in ("app.zeitraum.zurueck", "app.zeitraum.heute", "app.zeitraum.weiter", "app.frist.leeren",
                       "app.frist.hoechstens", "app.events.loeschen.text", "app.emoji.eigen", "app.emoji.eigen.hinweis",
                       "fehler.emoji", "betrieb.melden_adresse", "betrieb.schluessel.datei", "betrieb.schluessel.fehlt",
                       # Personen-Kreise und Änderungsverlauf (#10, #11): neue te('…')-Schlüssel der App
                       "app.personen.hinweis", "app.personen.emoji", "app.personen.emoji.keins", "app.verlauf.angelegt.am",
                       "app.verlauf.zuletzt", "app.verlauf.zuletzt.ohne", "app.verlauf.angelegt.von", "app.verlauf.angelegt.ohne",
                       "app.verlauf.claude", "app.verlauf.heute", "app.verlauf.gestern", "app.verlauf.sonst", "app.verlauf.jemand",
                       "app.verlauf.leer", "app.verlauf.niemand", "app.verlauf.angelegt", "app.verlauf.titel", "app.verlauf.zusatz",
                       "app.verlauf.notiz", "app.verlauf.erledigt.ja", "app.verlauf.erledigt.nein", "app.verlauf.unterpunkt.ja",
                       "app.verlauf.unterpunkt.nein", "app.verlauf.unterpunkte.dazu", "app.verlauf.unterpunkte.weg"):
        for sprache in ("de", "en"):
            assert texte.KATALOGE[sprache].get(schluessel), (sprache, schluessel)


async def test_betreiber_sieht_link_und_anleger(dienst):
    antwort = await dienst.get("/api/betreiber/events", headers=BETREIBER)
    events = {e["titel"]: e for e in (await antwort.json())["events"]}
    assert events["Weihnachten bei Ida"]["anleger_name"] is None
    assert events["Silvester am See"]["anleger_name"] == "Ida"
    assert events["Silvester am See"]["link"] == "https://paula.example/e/" + dienst.eigenes["schluessel"]
    assert "anleger_email" not in events["Silvester am See"] and "Ida@" not in await antwort.text()
    neu = await dienst.post("/api/betreiber/events", headers=BETREIBER, json={
        "titel": "Gartenfest", "erster_tag": "2027-06-12", "letzter_tag": "2027-06-12", "sprache": "en"})
    event = (await neu.json())["event"]
    assert neu.status == 201 and event["link"].startswith("https://paula.example/e/") and event["sprache"] == "en"


# ---- Link erneut schicken ------------------------------------------------------------------------------------------

async def test_bekannte_adresse_bekommt_ihre_links(dienst, postfach):
    antwort = await abschicken(dienst, "  ida@beispiel.EXAMPLE ", sprache="de")
    assert antwort.status == 200 and await antwort.json() == {"ok": True}
    [m] = mails(postfach)
    assert m["an"] == "ida@beispiel.example" and m["betreff"] == "Deine Links zu Paula plant"
    assert "Silvester am See (31. Dez. 2026 bis 1. Jan. 2027)" in m["text"]
    assert "https://paula.example/e/" + dienst.eigenes["schluessel"] in m["text"]
    assert "Weihnachten" not in m["text"]  # vom Betreiber angelegt, ohne Adresse
    assert m["text"].rstrip().endswith("https://paula.example/link")


async def test_unbekannte_adresse_bekommt_dieselbe_antwort_und_keine_mail(dienst, postfach):
    bekannt = await abschicken(dienst, "ida@beispiel.example")
    unbekannt = await abschicken(dienst, "niemand@beispiel.example")
    assert (bekannt.status, await bekannt.json()) == (unbekannt.status, await unbekannt.json())
    assert [m["an"] for m in mails(postfach)] == ["ida@beispiel.example"]


async def test_unsinn_wird_abgelehnt(dienst):
    for wert in ("", "   ", "keine-adresse", None, 7):
        antwort = await dienst.post("/api/link", json={"email": wert})
        assert antwort.status == 400 and (await antwort.json())["fehler"] == "email"


async def test_mail_in_der_sprache_der_seite(dienst, postfach):
    await abschicken(dienst, "ida@beispiel.example", sprache="en")
    [m] = mails(postfach)
    assert m["betreff"] == "Your links to Paula plant" and "(31 Dec 2026 to 1 Jan 2027)" in m["text"]


async def test_sprache_ohne_text_gilt_als_fehlend(dienst, postfach):
    # AC-01 (#41): eine Liste oder ein Objekt als Sprache gilt wie ein unbekannter Text als fehlend (Browser-Sprache).
    for wert in ([], {}):
        dienst.app[BREMSEN]["adresse"] = mail.Bremse(*mail.JE_ADRESSE)  # je Adresse nur eine Mail in 15 Minuten
        antwort = await dienst.post("/api/link", json={"email": "ida@beispiel.example", "sprache": wert},
                                    headers={"Accept-Language": "en"})
        await asyncio.gather(*dienst.app[BREMSEN]["unterwegs"])
        assert antwort.status == 200 and await antwort.json() == {"ok": True}
    betreffe = [m["betreff"] for m in mails(postfach)]
    assert betreffe == ["Your links to Paula plant"] * 2


async def test_bremse_je_adresse_und_je_herkunft(dienst, postfach):
    for _ in range(3):
        assert (await abschicken(dienst, "ida@beispiel.example")).status == 200
    assert len(mails(postfach)) == 1  # je Adresse eine Mail in 15 Minuten, die Antwort bleibt dieselbe
    for _ in range(2):
        assert (await abschicken(dienst, "jemand@beispiel.example")).status == 200
    zu_viel = await abschicken(dienst, "noch.jemand@beispiel.example")  # sechste Anfrage derselben Herkunft
    assert zu_viel.status == 429 and (await zu_viel.json())["fehler"] == "zu_viele"
    # Hinter dem Server davor zählt die Adresse, die er nennt.
    anders = await dienst.post("/api/link", json={"email": "jemand@beispiel.example"}, headers={"X-Real-IP": "192.0.2.7"})
    assert anders.status == 200


def test_bremse_vergisst_nach_dem_zeitfenster():
    uhr = [0.0]
    bremse = mail.Bremse(2, 60, uhr=lambda: uhr[0])
    assert bremse.erlaubt("a") and bremse.erlaubt("a") and not bremse.erlaubt("a") and bremse.erlaubt("b")
    uhr[0] = 61
    assert bremse.erlaubt("a")


async def test_ohne_eingerichtete_mail(aiohttp_client, planer):
    client = await aiohttp_client(app_bauen(Einstellungen(daten=":memory:"), planer))
    antwort = await client.post("/api/link", json={"email": "ida@beispiel.example"}, headers={"Accept-Language": "en"})
    assert antwort.status == 503 and (await antwort.json())["meldung"] == texte.text("en", "fehler.mail_fehlt")


def test_versand_ueber_smtp(monkeypatch):
    gesehen = []

    class Verbindung:
        def __init__(self, server, port, timeout, context=None):
            gesehen.append(("verbinde", server, port, context is not None))

        def __enter__(self):
            return self

        def __exit__(self, *_):
            gesehen.append("zu")

        def starttls(self, context):
            gesehen.append("starttls")

        def login(self, benutzer, passwort):
            gesehen.append(("login", benutzer))

        def send_message(self, nachricht):
            gesehen.append((nachricht["From"], nachricht["To"], nachricht["Subject"]))

    monkeypatch.setattr(mail.smtplib, "SMTP", Verbindung)
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", Verbindung)
    e = Einstellungen(smtp_server="smtp.beispiel.invalid", smtp_benutzer="paula@beispiel.example", smtp_passwort="x",
                      absender="paula@beispiel.example")
    mail.senden(e, "ida@beispiel.example", "Betreff", "Text")
    assert gesehen == [("verbinde", "smtp.beispiel.invalid", 587, False), "starttls", ("login", "paula@beispiel.example"),
                       ("Paula plant <paula@beispiel.example>", "ida@beispiel.example", "Betreff"), "zu"]
    gesehen.clear()
    mail.senden(Einstellungen(smtp_server="smtp.beispiel.invalid", smtp_port=465, absender="paula@beispiel.example"),
                "ida@beispiel.example", "Betreff", "Text")
    assert gesehen[0] == ("verbinde", "smtp.beispiel.invalid", 465, True) and "starttls" not in gesehen


def test_einstellungen_fuer_mails():
    e = laden({"PAULA_SMTP_SERVER": "smtp.beispiel.invalid", "PAULA_SMTP_PORT": "465", "PAULA_SMTP_BENUTZER": "paula@beispiel.example",
               "PAULA_SMTP_PASSWORT": "geheim"})
    assert (e.smtp_server, e.smtp_port, e.absender, e.mail_bereit) == ("smtp.beispiel.invalid", 465, "paula@beispiel.example", True)
    assert laden({}).smtp_port == 587 and not laden({}).mail_bereit


# ---- Sicherung -----------------------------------------------------------------------------------------------------

def test_sicherung_der_datenbank(tmp_path):
    quelle = tmp_path / "paula.sqlite"
    planer = Planer(str(quelle))
    planer.event_anlegen({"titel": "Gartenfest", "erster_tag": "2027-06-12", "letzter_tag": "2027-06-12"})
    ordner = tmp_path / "sicherung"
    for tag in range(1, 18):
        ziel = sichern.sichern(str(quelle), str(ordner), heute=date(2027, 1, tag))
    planer.schliessen()
    assert ziel.name == "paula-2027-01-17.sqlite" and oct(ziel.stat().st_mode)[-3:] == "600"
    dateien = sorted(p.name for p in ordner.iterdir())
    assert len(dateien) == sichern.BEHALTEN and dateien[0] == "paula-2027-01-04.sqlite"
    with sqlite3.connect(ziel) as db:
        assert db.execute("SELECT titel FROM events").fetchone()[0] == "Gartenfest"
    with pytest.raises(SystemExit):
        sichern.sichern(str(tmp_path / "fehlt.sqlite"), str(ordner))


# ---- Befunde der Live-Prüfung: Betrieb (Issue #8) -----------------------------------------------------------------

@pytest.fixture
def einrichten():
    return importlib.import_module("paula.einrichten")


@pytest.fixture
def haupt(monkeypatch):
    """`python -m paula <befehl …>` im Test: setzt die Befehlszeile und ruft `main()`."""
    def rufen(*befehl):
        monkeypatch.setattr(sys, "argv", ["paula", *befehl])
        importlib.import_module("paula.__main__").main()
    return rufen


class Smtp:
    """Nimmt statt eines Mail-Servers die Nachricht entgegen."""
    gesehen: list = []

    def __init__(self, *_, **__):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def starttls(self, context):
        pass

    def login(self, benutzer, passwort):
        pass

    def send_message(self, nachricht):
        Smtp.gesehen.append(nachricht)


def test_mail_reply_to_aus_einstellung(monkeypatch):
    monkeypatch.setattr(mail.smtplib, "SMTP", Smtp)
    monkeypatch.setattr(Smtp, "gesehen", [])
    umgebung = {"PAULA_SMTP_SERVER": "smtp.beispiel.invalid", "PAULA_ABSENDER": "paula@beispiel.example"}
    # GIVEN PAULA_ANTWORT_AN ist gesetzt / WHEN eine Mail gebaut wird / THEN trägt sie den Kopf Reply-To.
    mail.senden(laden({**umgebung, "PAULA_ANTWORT_AN": "ida@beispiel.example"}), "karl@beispiel.example", "Betreff", "Text")
    # GIVEN keine Einstellung / THEN gibt es keinen solchen Kopf.
    mail.senden(laden(umgebung), "karl@beispiel.example", "Betreff", "Text")
    mit, ohne = Smtp.gesehen
    assert mit["Reply-To"] == "ida@beispiel.example" and mit["From"] == "Paula plant <paula@beispiel.example>"
    assert "Reply-To" not in ohne


VORLAGE_ENV = """# Einstellungen (erfunden)
PAULA_PORT=8717
PAULA_BETREIBER_SCHLUESSEL=
# Mitteilungen
PAULA_PUSH_SCHLUESSEL=
PAULA_ABSENDER=paula@example.org
"""


def werte(datei):
    return dict(z.split("=", 1) for z in datei.read_text(encoding="utf-8").splitlines() if "=" in z and not z.startswith("#"))


def test_schluessel_eintragen_ohne_ausgabe_der_werte(einrichten, tmp_path):
    datei = tmp_path / "einstellungen.env"
    datei.write_text(VORLAGE_ENV, encoding="utf-8")
    datei.chmod(0o600)
    besitzer = datei.stat().st_uid
    assert set(einrichten.ERZEUGER) == {"PAULA_BETREIBER_SCHLUESSEL", "PAULA_PUSH_SCHLUESSEL"}
    # GIVEN zwei leere Zeilen / WHEN schluessel_eintragen läuft / THEN sind beide gefüllt, sonst ist nichts anders.
    ausgabe = einrichten.schluessel_eintragen(str(datei))
    neu = werte(datei)
    admin, push = neu["PAULA_BETREIBER_SCHLUESSEL"], neu["PAULA_PUSH_SCHLUESSEL"]
    assert len(admin) >= 32 and len(push) >= 32 and admin != push
    assert re.sub(r"(SCHLUESSEL=).+", r"\1", datei.read_text(encoding="utf-8")) == VORLAGE_ENV
    assert oct(datei.stat().st_mode)[-3:] == "600" and datei.stat().st_uid == besitzer
    assert list(tmp_path.iterdir()) == [datei]  # die Nachbardatei ist wieder weg
    # THEN nennt die Ausgabe nur die Namen, nie die Werte.
    assert "PAULA_BETREIBER_SCHLUESSEL" in ausgabe and "PAULA_PUSH_SCHLUESSEL" in ausgabe
    assert admin not in ausgabe and push not in ausgabe
    # WHEN der Befehl noch einmal läuft / THEN bleibt die Datei byte-gleich.
    vorher = datei.read_bytes()
    assert einrichten.schluessel_eintragen(str(datei)) == texte.text(texte.VORGABE, "betrieb.schluessel.nichts")
    assert datei.read_bytes() == vorher
    # GIVEN nur eine leere Zeile / THEN wird nur sie gefüllt und nur sie genannt.
    datei.write_text(VORLAGE_ENV.replace("BETREIBER_SCHLUESSEL=", "BETREIBER_SCHLUESSEL=schon-da"), encoding="utf-8")
    ausgabe = einrichten.schluessel_eintragen(str(datei))
    assert werte(datei)["PAULA_BETREIBER_SCHLUESSEL"] == "schon-da" and werte(datei)["PAULA_PUSH_SCHLUESSEL"]
    assert "PAULA_PUSH_SCHLUESSEL" in ausgabe and "PAULA_BETREIBER_SCHLUESSEL" not in ausgabe


def test_schluessel_eintragen_bricht_bei_fehlender_datei_oder_zeile_ab(einrichten, tmp_path):
    # GIVEN keine Datei / THEN Abbruch mit der Meldung aus dem Katalog, und es entsteht keine.
    fehlt = tmp_path / "fehlt.env"
    with pytest.raises(SystemExit) as abbruch:
        einrichten.schluessel_eintragen(str(fehlt))
    assert str(abbruch.value) == texte.text(texte.VORGABE, "betrieb.schluessel.datei", pfad=str(fehlt))
    assert not list(tmp_path.iterdir())
    # GIVEN eine Datei ohne die Zeile PAULA_PUSH_SCHLUESSEL= / THEN Abbruch, und die Datei bleibt byte-gleich.
    datei = tmp_path / "einstellungen.env"
    datei.write_text(VORLAGE_ENV.replace("PAULA_PUSH_SCHLUESSEL=\n", ""), encoding="utf-8")
    vorher = datei.read_bytes()
    with pytest.raises(SystemExit) as abbruch:
        einrichten.schluessel_eintragen(str(datei))
    assert str(abbruch.value) == texte.text(texte.VORGABE, "betrieb.schluessel.fehlt", name="PAULA_PUSH_SCHLUESSEL")
    assert datei.read_bytes() == vorher and list(tmp_path.iterdir()) == [datei]


def test_schluessel_eintragen_randfaelle_verweis_crlf_anfuehrungszeichen(einrichten, tmp_path):
    # GIVEN die Einstellungsdatei ist ein Verweis (Symlink) / THEN bleibt der Verweis, gefüllt wird sein Ziel.
    ziel = tmp_path / "echt.env"
    ziel.write_text(VORLAGE_ENV, encoding="utf-8")
    ziel.chmod(0o600)
    verweis = tmp_path / "verweis.env"
    verweis.symlink_to(ziel)
    einrichten.schluessel_eintragen(str(verweis))
    assert verweis.is_symlink() and verweis.resolve() == ziel
    assert werte(ziel)["PAULA_BETREIBER_SCHLUESSEL"] and werte(ziel)["PAULA_PUSH_SCHLUESSEL"]
    assert sorted(x.name for x in tmp_path.iterdir()) == ["echt.env", "verweis.env"]
    # GIVEN Windows-Zeilenenden und leere Werte in Anführungszeichen / THEN gefüllt, CRLF bleibt erhalten.
    datei = tmp_path / "crlf.env"
    vorlage = VORLAGE_ENV.replace("BETREIBER_SCHLUESSEL=", 'BETREIBER_SCHLUESSEL=""').replace("PUSH_SCHLUESSEL=", "PUSH_SCHLUESSEL=\'\'")
    datei.write_bytes(vorlage.replace("\n", "\r\n").encode("utf-8"))
    ausgabe = einrichten.schluessel_eintragen(str(datei))
    assert "PAULA_BETREIBER_SCHLUESSEL" in ausgabe and "PAULA_PUSH_SCHLUESSEL" in ausgabe
    roh = datei.read_bytes().decode("utf-8")
    assert roh.count("\r\n") == VORLAGE_ENV.count("\n") and "\n" not in roh.replace("\r\n", "")
    gefuellt = dict(z.split("=", 1) for z in roh.split("\r\n") if "=" in z and not z.startswith("#"))
    assert len(gefuellt["PAULA_BETREIBER_SCHLUESSEL"]) >= 32 and '"' not in gefuellt["PAULA_BETREIBER_SCHLUESSEL"]
    assert len(gefuellt["PAULA_PUSH_SCHLUESSEL"]) >= 32 and "\'" not in gefuellt["PAULA_PUSH_SCHLUESSEL"]


def test_schluessel_befehl_in_main(haupt, tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("PAULA_DATEN", raising=False)
    datei = tmp_path / "einstellungen.env"
    datei.write_text(VORLAGE_ENV, encoding="utf-8")
    # WHEN `python -m paula schluessel <datei>` läuft / THEN sind die Schlüssel eingetragen und nicht zu sehen.
    haupt("schluessel", str(datei))
    ausgabe = capsys.readouterr().out
    neu = werte(datei)
    assert neu["PAULA_BETREIBER_SCHLUESSEL"] and neu["PAULA_PUSH_SCHLUESSEL"]
    assert "PAULA_BETREIBER_SCHLUESSEL" in ausgabe
    assert neu["PAULA_BETREIBER_SCHLUESSEL"] not in ausgabe and neu["PAULA_PUSH_SCHLUESSEL"] not in ausgabe
    assert "schluessel" in texte.text(texte.VORGABE, "betrieb.aufruf")


def test_sicherung_meldet_nur_bei_erfolg(haupt, tmp_path, monkeypatch):
    rufe = []

    class Antwort:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read(self):
            return b"ok"

    monkeypatch.setattr(sichern.urllib.request, "urlopen", lambda adresse, **_: rufe.append(adresse) or Antwort())
    # Ohne Einstellung geschieht nichts; eine Adresse ohne https:// bricht mit der Meldung aus dem Katalog ab.
    sichern.melden("")
    assert laden({}).sicherung_melden == ""
    with pytest.raises(SystemExit) as abbruch:
        sichern.melden("http://ueberwachung.example/abc")
    assert str(abbruch.value) == texte.text(texte.VORGABE, "betrieb.melden_adresse") and rufe == []
    # GIVEN PAULA_SICHERUNG_MELDEN / WHEN die Sicherung gelingt / THEN wird die Adresse genau einmal aufgerufen.
    quelle, ordner = tmp_path / "paula.sqlite", tmp_path / "sicherung"
    Planer(str(quelle)).schliessen()
    monkeypatch.setenv("PAULA_DATEN", str(quelle))
    monkeypatch.setenv("PAULA_SICHERUNG_MELDEN", "https://ueberwachung.example/abc")
    haupt("sichern", str(ordner))
    assert rufe == ["https://ueberwachung.example/abc"] and len(list(ordner.iterdir())) == 1
    # WHEN die Sicherung scheitert (Datei fehlt; Prüfung nicht „ok“) / THEN bleibt der Aufruf aus.
    monkeypatch.setenv("PAULA_DATEN", str(tmp_path / "fehlt.sqlite"))
    with pytest.raises(SystemExit):
        haupt("sichern", str(ordner))

    def kaputt(*_, **__):
        raise SystemExit(texte.text(texte.VORGABE, "betrieb.sicherung_kaputt", ergebnis="fehlerhaft"))

    monkeypatch.setenv("PAULA_DATEN", str(quelle))
    monkeypatch.setattr(sichern, "sichern", kaputt)
    with pytest.raises(SystemExit):
        haupt("sichern", str(ordner))
    assert len(rufe) == 1


def lies(pfad):
    datei = REPO / pfad
    assert datei.exists(), f"{pfad} fehlt"
    return datei.read_text(encoding="utf-8")


def test_nginx_vorlagen_zone_getrennt():
    zonen, seite, anleitung = lies("betrieb/nginx-paula-zone.conf"), lies("betrieb/nginx-paula.conf"), lies("docs/betrieb.md")
    ohne_kommentar = "\n".join(z for z in seite.splitlines() if not z.lstrip().startswith("#"))
    # THEN stehen beide Bremsen in der Zonendatei und keine in der Seitendatei; jede benutzte Zone ist definiert.
    definiert = set(re.findall(r"^limit_req_zone\s+\S+\s+zone=(\w+):", zonen, re.MULTILINE))
    assert definiert == {"paula_link", "paula_api"}
    assert "limit_req_zone" not in ohne_kommentar and "server {" not in zonen
    benutzt = set(re.findall(r"limit_req\s+zone=(\w+)", ohne_kommentar))
    assert benutzt and benutzt <= definiert
    # THEN nennt die Anleitung conf.d/ für die Zonendatei und die Adresse als Namen der Seitendatei.
    assert "nginx-paula-zone.conf" in anleitung and "conf.d/" in anleitung
    assert "sites-available/<ADRESSE>" in anleitung and "sites-available/paula" not in anleitung + seite


def test_schlanke_abhaengigkeitsliste():
    betrieb = [z.strip() for z in lies("requirements-betrieb.txt").splitlines() if z.strip() and not z.startswith("#")]
    namen = {z.split("==")[0].lower() for z in betrieb}
    assert all("==" in z for z in betrieb) and {"aiohttp", "cryptography"} <= namen
    assert not namen & {"playwright", "pytest", "pytest-aiohttp", "pytest-asyncio", "axe-playwright-python", "greenlet"}
    alles = lies("requirements.txt")
    assert "-r requirements-betrieb.txt" in alles.splitlines()
    for werkzeug in ("playwright==", "pytest==", "pytest-aiohttp==", "axe-playwright-python=="):
        assert werkzeug in alles, werkzeug
    assert "aiohttp==" not in alles.replace("pytest-aiohttp==", "")  # steht nur noch in der schlanken Liste
    assert "axe-playwright-python" in lies("requirements.in")
    # Der Zieh-Test läuft in Firefox, der Frist-Test in WebKit (Safari); die Prüfung auf GitHub muss beide laden.
    assert re.search(r"playwright install .*firefox", lies(".github/workflows/tests.yml"))
    assert re.search(r"playwright install .*webkit", lies(".github/workflows/tests.yml"))


def test_betriebsanleitung_nennt_alle_korrekturen():
    anleitung = lies("docs/betrieb.md")
    stichworte = {
        1: ("SMTP-Schlüssel", "relay.data.userName", "Autorisierte IPs", "IPv4", "525"),
        2: ("PAULA_ANTWORT_AN",),
        3: ("-m paula schluessel <ORDNER>/einstellungen.env",),
        4: ("Server-Backup", "systemctl start paula-sichern"),
        5: ("nginx-paula-zone.conf", "conf.d/", "sites-available/<ADRESSE>"),
        6: ("requirements-betrieb.txt",),
        7: ("/api/gesundheit", "PAULA_SICHERUNG_MELDEN"),
        8: ("chown", "<ORDNER>/software"),
        9: ("event_aendern", "anleger", "/api/betreiber/events/"),
    }
    for nummer, worte in stichworte.items():
        for wort in worte:
            assert wort in anleitung, f"Korrektur {nummer}: „{wort}“ fehlt"
    # (3) Kein Schlüssel wird mehr im Klartext erzeugt; (6) der Server installiert nur die schlanke Liste.
    assert "token_urlsafe" not in anleitung and "token_urlsafe" not in lies("betrieb/einstellungen.beispiel")
    assert "software/requirements.txt" not in anleitung
    # (4) Das Server-Backup stößt die Sicherung selbst an, statt sich auf zwei Uhrzeiten zu verlassen.
    assert re.search(r"Server-Backup[^.]*(löst|stößt|startet)[^.]*paula-sichern", anleitung)
    # Nur Platzhalter: keine echte Adresse, kein Pfad eines bestimmten Servers.
    erlaubt = {"github.com", "<ADRESSE>", "127.0.0.1:8717", "paula.example.org", "ueberwachung.example", "api.brevo.com"}
    for ort in re.findall(r"https?://([^/\s`„“)]+)", anleitung):
        assert ort in erlaubt, ort
    for ip in re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", anleitung):
        assert ip == "127.0.0.1", ip
    assert not re.search(r"/home/|/root/|henemm\.com", anleitung)
    assert set(re.findall(r"(?<![\w>.])/(?:srv|opt|var)/[\w/.-]+", anleitung)) <= {"/srv/paula"}
    vorlage = lies("betrieb/einstellungen.beispiel")
    assert re.search(r"^PAULA_ANTWORT_AN=", vorlage, re.MULTILINE) and re.search(r"^PAULA_SICHERUNG_MELDEN=", vorlage, re.MULTILINE)


def test_doku_nachgezogen():
    umsetzung, design = lies("docs/umsetzung.md"), lies("docs/design.md")
    for wort in ("Live-Prüfung", "PAULA_ANTWORT_AN", "PAULA_SICHERUNG_MELDEN", "-m paula schluessel", "axe", "Firefox",
                 "Event löschen", "Eigenes Emoji", "requirements-betrieb.txt"):
        assert wort in umsetzung, f"umsetzung.md: „{wort}“ fehlt"
    for wort in ("240 px", "„Heute“", "Kontrast", "zwei Knöpfe", "Event löschen", "Eigenes Emoji", "48"):
        assert wort in design, f"design.md: „{wort}“ fehlt"


# ---- Personen-Kreise und Änderungsverlauf (#10, #11) ----------------------------------------------------------------

# Die Texte dieser Runde: Zeile und Verlauf im geöffneten Eintrag, Emoji-Wahl auf der Personen-Seite.
TEXTE_KREISE_UND_VERLAUF = tuple("app.verlauf." + s for s in (
    "zuletzt", "zuletzt.ohne", "angelegt.von", "angelegt.ohne", "angelegt.am", "claude", "heute", "gestern", "sonst", "jemand",
    "leer", "niemand", "angelegt", "titel", "tag", "zeit", "frist", "zustaendig", "art", "emoji", "ort", "notiz", "erledigt.ja",
    "erledigt.nein", "unterpunkt.ja", "unterpunkt.nein", "unterpunkte.dazu", "unterpunkte.weg", "zusatz",
)) + ("app.personen.hinweis", "app.personen.emoji", "app.personen.emoji.keins")


def test_texte_fuer_kreise_und_verlauf_in_beiden_katalogen():
    # AC-41: Jeder neue Schlüssel steht auf Deutsch und Englisch im Katalog, und beide Kataloge haben dieselben Schlüssel.
    from paula import texte_de, texte_en

    assert texte.KATALOGE["de"] is texte_de.TEXTE and texte.KATALOGE["en"] is texte_en.TEXTE
    for sprache in ("de", "en"):
        fehlt = [s for s in TEXTE_KREISE_UND_VERLAUF if not texte.KATALOGE[sprache].get(s)]
        assert not fehlt, (sprache, fehlt)
    assert set(texte_de.TEXTE) == set(texte_en.TEXTE)
    # Dieselben Platzhalter in beiden Sprachen.
    for schluessel in TEXTE_KREISE_UND_VERLAUF:
        de, en = (set(re.findall(r"\{(\w+)\}", texte.KATALOGE[s][schluessel])) for s in ("de", "en"))
        assert de == en, schluessel


def test_wortlaut_der_texte_fuer_kreise_und_verlauf():
    # AC-08, AC-29, AC-33: der freigegebene Wortlaut.
    de = texte.KATALOGE["de"]
    assert de["app.personen.hinweis"] == ("Namen lassen sich direkt ändern. Ein Tipp auf den Kreis wählt ein Emoji. "
                                          "Wer entfernt wird, verliert nur die Zuständigkeit; die Einträge bleiben.")
    assert de.get("app.personen.emoji") == "Emoji für {name} wählen"
    assert de.get("app.verlauf.claude") == "über Claude"
    assert de.get("app.verlauf.angelegt.am") == "Angelegt am {datum}"
    en = texte.KATALOGE["en"]
    assert "emoji" in en["app.personen.hinweis"].lower() and en["app.personen.hinweis"] != de["app.personen.hinweis"]
    assert "{name}" in en.get("app.personen.emoji", "") and "{datum}" in en.get("app.verlauf.angelegt.am", "")


def test_kreisfarben_nur_ueber_klassen():
    # AC-16: Die Farbe einer Person kommt über die Klassen `.f0` bis `.f7` (Variablen `--p0` bis `--p7`), nie über `style=`.
    css = (WEB / "app.css").read_text(encoding="utf-8")
    fehlt = [name for n in range(8) for name, muster in ((f".f{n}", rf"\.f{n}\b[^{{}}]*\{{"), (f"--p{n}", rf"--p{n}\s*:")) if not re.search(muster, css)]
    assert not fehlt, f"app.css: {fehlt} fehlt"
    assert "--pf" in css
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert "style=" not in js and not re.search(r"setAttribute\(\s*['\"]style['\"]", js)
    assert re.search(r"['\"`]f['\"`]\s*\+|\bf\$\{", js), "app.js setzt die Farbklasse f0…f7 nicht"


# ---- Kalender-Abo: Arten je Person (#22) -----------------------------------------------------------------------------

# Der freigegebene Wortlaut (Issue #22, Kommentar „Entwurf freigegeben“): Schlüssel → (Deutsch, Englisch).
TEXTE_KALENDER_WAHL = {
    "app.kalender.hinweis": (
        "Der Kalender hält sich von selbst aktuell; je nach Kalender-App dauert es ein paar Stunden, bis eine Änderung ankommt.",
        "The calendar keeps itself up to date; depending on your calendar app, a change can take a few hours to show up."),
    "app.kalender.liste": ("Aus diesem Event in meinem Kalender", "From this event in my calendar"),
    "app.kalender.ohne_art": ("Einträge ohne Art", "Entries without a type"),
    "app.kalender.wahl.hinweis": (
        "Die Wahl gilt nur für dich. Deine Adresse bleibt gleich; die Kalender-App übernimmt die Änderung beim nächsten Abgleich. "
        "Aus „Möglichst bald“ erscheinen nur Einträge mit Frist.",
        "This choice is only for you. Your address stays the same; your calendar app picks up the change at its next sync. "
        "From “As soon as possible” only entries with a deadline appear."),
    "app.kalender.alle.hinweis": (
        "Zeigt alle Events, bei denen du dabei bist; neue kommen von selbst dazu. Welche Arten erscheinen, wählst du in jedem Event selbst.",
        "Shows every event you are part of; new ones are added automatically. You choose which types appear in each event yourself."),
    "app.arten.kalender": ("Im Kalender zeigen (Vorgabe für alle)", "Show in calendar (default for everyone)"),
    "konnektor.angabe.kalender_zeigen.name": ("kalender_zeigen", "calendar_show"),
    "konnektor.angabe.kalender_zeigen.text": (
        "Arten (mit ihrer Bezeichnung), deren Einträge in meinem Kalender-Abo dieses Events erscheinen sollen. „ohne Art“ steht für Einträge ohne Art.",
        "Types (by name) whose entries should appear in my calendar subscription for this event. “no type” stands for entries without a type."),
    "konnektor.angabe.kalender_ausblenden.name": ("kalender_ausblenden", "calendar_hide"),
    "konnektor.angabe.kalender_ausblenden.text": (
        "Arten (mit ihrer Bezeichnung), deren Einträge in meinem Kalender-Abo dieses Events nicht erscheinen sollen. „ohne Art“ steht für Einträge ohne Art.",
        "Types (by name) whose entries should not appear in my calendar subscription for this event. “no type” stands for entries without a type."),
    "konnektor.kalender.ohne_art": ("ohne Art", "no type"),
    "konnektor.aus.kalender_ohne_art": ("Einträge ohne Art", "Entries without a type"),
    "konnektor.aus.kalender_keine": ("keine", "none"),
    "konnektor.werkzeug.einstellungen.text": (
        "Zeigt die eigenen Einstellungen (Name, Sprache, Erinnerungen), welche Arten in meinem Kalender-Abo erscheinen und die Adressen "
        "für das Kalender-Abo; ändert, was mitgegeben wird.",
        "Shows your own settings (name, language, reminders), which types appear in your calendar subscription and the addresses "
        "for the calendar subscription; changes whatever is passed along."),
}


def test_texte_fuer_die_wahl_im_kalender_in_beiden_katalogen():
    # AC-31, Test 5 des Testplans: GIVEN beide Kataloge / WHEN sie verglichen werden / THEN haben sie genau dieselben
    # Schlüssel; die neuen und geänderten haben den freigegebenen Wortlaut; `app.kalender.hinweis.ohne` und der
    # Platzhalter `{arten}` sind entfallen.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    assert set(de) == set(en)
    for schluessel, (deutsch, englisch) in TEXTE_KALENDER_WAHL.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
    for katalog in (de, en):
        assert "app.kalender.hinweis.ohne" not in katalog
        assert not [s for s, text in katalog.items() if "{arten}" in text]
    # „Meine Einstellungen“: die zwei neuen Zeilen stehen direkt nach der Zeile zur Frist, sonst ist der Text wie bisher.
    for katalog, frist, zeigt, fehlt, danach in (
            (de, "Erinnerung, wenn eine Frist näherrückt: {frist}", "Im Kalender-Abo erscheinen aus diesem Event: {zeigt}",
             "Im Kalender-Abo erscheinen nicht: {fehlt}", "Kalender-Abo für dieses Event, alles: {alles}"),
            (en, "Reminder when a deadline is getting close: {frist}", "In the calendar subscription from this event: {zeigt}",
             "Not in the calendar subscription: {fehlt}", "Calendar subscription for this event, everything: {alles}")):
        zeilen = katalog["konnektor.aus.einstellungen"].split("\n")
        assert len(zeilen) == 10 and zeilen[3:7] == [frist, zeigt, fehlt, danach]
        assert set(re.findall(r"\{(\w+)\}", katalog["konnektor.aus.einstellungen"])) == {
            "name", "sprache", "eintrag", "frist", "zeigt", "fehlt", "alles", "meins", "alle_alles", "alle_meins"}
    # Die Web-App bekommt die neuen Texte ausgeliefert und nennt jeden davon im Code (kein sichtbarer Text im Code selbst).
    js = (WEB / "app.js").read_text(encoding="utf-8")
    for schluessel in ("kalender.liste", "kalender.ohne_art", "kalender.wahl.hinweis", "kalender.alle.hinweis", "kalender.hinweis"):
        assert "app." + schluessel in texte.fuer_app("de") and re.search(rf"\bte?\('{re.escape(schluessel)}'", js), schluessel
    assert "kalender.hinweis.ohne" not in js
    for wort in ("Einträge ohne Art", "Entries without a type", "Aus diesem Event", "Vorgabe für alle"):
        assert wort not in js, wort


# Wortlaut des Versionsblocks der Einstellungen (Issue #25, freigegebener Entwurf A): Schlüssel -> (Deutsch, Englisch).
TEXTE_VERSIONSBLOCK = {
    "app.version.pruefen": ("Auf Neueres prüfen", "Check for newer version"),
    "app.version.pruefe": ("Prüfe …", "Checking …"),
    "app.version.laedt": ("Neue Version wird geladen …", "Downloading the new version …"),
    "app.version.aktuell": ("Aktuell: Es gibt keine neuere Version.", "Up to date: there is no newer version."),
    "app.version.offline": ("Ohne Netz nicht prüfbar.", "Can't check while offline."),
    "app.version.fehler": ("Gerade nicht prüfbar. Bitte später noch einmal.", "Can't check right now. Please try again later."),
}
TEXTE_NEUE_VERSION = {  # vorhanden seit #21, vom Versionsblock mitbenutzt und unverändert
    "app.version": ("Version {version}", "Version {version}"),
    "app.neu.da": ("Neue Version verfügbar: {version}", "New version available: {version}"),
    "app.neu.da_ohne": ("Neue Version verfügbar", "New version available"),
    "app.neu.laden": ("Aktualisieren", "Update"),
    "app.neu.spaeter": ("Später", "Later"),
}


def test_texte_fuer_den_versionsblock_in_beiden_katalogen():
    # AC-15: GIVEN beide Kataloge / WHEN sie verglichen werden / THEN haben sie genau dieselben Schlüssel, die sechs
    # neuen haben den freigegebenen Wortlaut, die mitbenutzten `app.neu.…` sind unverändert, und kein neuer sichtbarer
    # Text steht im Code.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    assert set(de) == set(en)
    for schluessel, (deutsch, englisch) in {**TEXTE_VERSIONSBLOCK, **TEXTE_NEUE_VERSION}.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
    assert sorted(s for s in de if s.startswith("app.version.")) == sorted(TEXTE_VERSIONSBLOCK)
    # Die Web-App bekommt die neuen Texte ausgeliefert; im Code und im Gerüst der Seite steht keiner davon.
    for sprache in ("de", "en"):
        for schluessel in TEXTE_VERSIONSBLOCK:
            assert schluessel in texte.fuer_app(sprache), (sprache, schluessel)
    for datei in ("app.js", "index.html", "sw.js"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        for deutsch, englisch in TEXTE_VERSIONSBLOCK.values():
            assert deutsch not in inhalt and englisch not in inhalt, (datei, deutsch)
    # Der Helfer bleibt, wie er ist: Er nennt auf Nachfrage sein Versionswort und übernimmt erst auf Zuruf.
    helfer = (WEB / "sw.js").read_text(encoding="utf-8")
    assert "e.data?.typ === 'version'" in helfer and "e.data?.typ === 'uebernehmen'" in helfer


# ---- Änderungsnotizen im Versions-Hinweis (Issue #24) ----------------------------------------------------------------

# Freigegebener Wortlaut (Entwurf A, Issue #24): Schlüssel -> (Deutsch, Englisch).
TEXTE_AENDERUNGSNOTIZEN = {
    "app.neu.mehr": ("Mehr erfahren", "More info"),
    "app.neu.weniger": ("Weniger", "Less"),
    "app.neu.mehrere": ("{n} Aktualisierungen auf einmal:", "{n} updates at once:"),
    "app.neu.rest": ("und {n} weitere, unter „Mehr erfahren“", "and {n} more, under “More info”"),
    "app.neu.standard": ("Kleine Fehlerbehebungen und Verbesserungen.", "Small fixes and improvements."),
}
ERSTE_NOTIZ = {
    "app.notiz.1.satz": ("Der Hinweis auf eine neue Version sagt dir jetzt, was neu ist.",
                         "The new-version notice now tells you what's new."),
    "app.notiz.1.punkt.1": ("Im Kalender wählst du selbst, welche Arten erscheinen: Unter „Kalender abonnieren“ steht je Art ein Haken.",
                            "In the calendar you choose which types appear: under “Subscribe to calendar” there is a checkbox for each type."),
    "app.notiz.1.punkt.2": ("In den Einstellungen kannst du selbst nach einer neuen Version sehen: Tippe auf „Auf Neueres prüfen“.",
                            "In the settings you can look for a new version yourself: tap “Check for newer version”."),
    "app.notiz.1.punkt.3": ("Dieser Hinweis zeigt dir, was neu ist, und klappt mit „Mehr erfahren“ auf.",
                            "This notice shows you what's new and opens up with “More info”."),
}
# Umschriften, die in deutschen Texten auf fehlende Umlaute hindeuten.
OHNE_UMLAUT = re.compile(r"fuer|ueber|aender|waehl|moeglich|spaeter|pruef|verfueg|erklaer|naechst|zusaetz|oeffn|loesch|enthaelt|"
                         r"laesst|muess|koenn|eintraeg|gewaehlt|zurueck|hinzufueg|uebernehm|geraet|schliess|groess", re.I)


def test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig():
    # AC-01: GIVEN beide Kataloge / WHEN sie verglichen werden / THEN haben sie genau dieselben Schlüssel; die
    # Notiznummern laufen lückenlos ab 1; jede Notiz hat einen nicht leeren, einzeiligen Satz und mindestens Punkt 1,
    # ihre Punkte laufen lückenlos; kein Notiztext enthält { oder }; Deutsch mit korrekten Umlauten.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    assert set(de) == set(en)
    for sprache, katalog in (("de", de), ("en", en)):
        notizen = {}
        for schluessel, wert in katalog.items():
            if not schluessel.startswith("app.notiz"):
                continue
            teil = re.fullmatch(r"app\.notiz\.([1-9]\d*)\.(?:(satz)|punkt\.([1-9]\d*)|datum)", schluessel)
            assert teil, f"{sprache}: {schluessel} hat nicht die Form app.notiz.<n>.satz, .datum oder .punkt.<k>"
            notiz = notizen.setdefault(int(teil.group(1)), {"satz": None, "punkte": {}})
            if teil.group(2):
                notiz["satz"] = wert
            elif teil.group(3) is None:  # das Datum prüft test_jede_notiz_hat_ein_datum
                continue
            else:
                notiz["punkte"][int(teil.group(3))] = wert
            assert isinstance(wert, str) and wert.strip() and wert == wert.strip(), (sprache, schluessel)
            assert "{" not in wert and "}" not in wert, (sprache, schluessel)
            assert "\n" not in wert and "\r" not in wert, (sprache, schluessel)
            if sprache == "de":
                assert not OHNE_UMLAUT.search(wert), (schluessel, wert)
        assert notizen, f"{sprache}: Im Katalog steht keine Änderungsnotiz (app.notiz.1.satz, app.notiz.1.punkt.1)"
        assert sorted(notizen) == list(range(1, len(notizen) + 1)), (sprache, sorted(notizen))
        for n, notiz in notizen.items():
            assert notiz["satz"], f"{sprache}: Notiz {n} hat keinen Satz"
            assert notiz["punkte"], f"{sprache}: Notiz {n} hat keinen Punkt"
            assert sorted(notiz["punkte"]) == list(range(1, len(notiz["punkte"]) + 1)), (sprache, n, sorted(notiz["punkte"]))
    # Die Web-App bekommt die Notizen mit ihren Texten ausgeliefert.
    for sprache in ("de", "en"):
        assert "app.notiz.1.satz" in texte.fuer_app(sprache), sprache


def test_jede_notiz_hat_ein_datum():
    # Issue #70: Die Liste „Was ist neu“ ordnet nach Datum. Jede Notiz hat ein echtes Datum (JJJJ-MM-TT), in beiden
    # Sprachen dasselbe, und die Daten steigen mit der Nummer (gleiche Tage sind erlaubt).
    from datetime import date
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    nummern = sorted(int(m.group(1)) for m in (re.fullmatch(r"app\.notiz\.(\d+)\.satz", s) for s in de) if m)
    tage = []
    for n in nummern:
        schluessel = f"app.notiz.{n}.datum"
        assert schluessel in de, f"Notiz {n} hat kein Datum: {schluessel} fehlt in den Katalogen"
        assert de[schluessel] == en.get(schluessel), schluessel
        assert date.fromisoformat(de[schluessel]).isoformat() == de[schluessel], schluessel
        tage.append(de[schluessel])
    assert tage and tage == sorted(tage)


def test_wortlaut_der_aenderungsnotizen():
    # AC-02: GIVEN beide Kataloge / WHEN die Texte gelesen werden / THEN haben die fünf neuen Schlüssel und die Notiz 1
    # den freigegebenen Wortlaut, `app.neu.rest` nennt die Beschriftung von `app.neu.mehr`, die mitbenutzten
    # `app.neu.…` sind unverändert, und kein neuer sichtbarer Text steht im Code.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    for schluessel, (deutsch, englisch) in {**TEXTE_AENDERUNGSNOTIZEN, **ERSTE_NOTIZ, **TEXTE_NEUE_VERSION}.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
    assert sorted(s for s in de if s.startswith("app.notiz.1.") and not s.endswith(".datum")) == sorted(ERSTE_NOTIZ)
    assert sorted(s for s in de if s.startswith("app.neu.")) == sorted(
        s for s in {**TEXTE_AENDERUNGSNOTIZEN, **TEXTE_NEUE_VERSION} if s.startswith("app.neu."))
    # Der Verweis in „und N weitere“ nennt den Knopf so, wie er beschriftet ist.
    assert "„" + de["app.neu.mehr"] + "“" in de["app.neu.rest"] and "“" + en["app.neu.mehr"] + "”" in en["app.neu.rest"]
    for sprache, katalog in (("de", de), ("en", en)):
        for schluessel in ("app.neu.mehrere", "app.neu.rest"):
            assert re.findall(r"\{(\w+)\}", katalog[schluessel]) == ["n"], (sprache, schluessel)
    # Die Web-App bekommt die Texte ausgeliefert und nennt die fünf im Code; dort und im Gerüst steht kein Wortlaut.
    js = (WEB / "app.js").read_text(encoding="utf-8")
    for schluessel in TEXTE_AENDERUNGSNOTIZEN:
        for sprache in ("de", "en"):
            assert schluessel in texte.fuer_app(sprache), (sprache, schluessel)
        assert re.search(rf"['\"]{re.escape(schluessel.removeprefix('app.'))}['\"]", js), schluessel
    for datei in ("app.js", "index.html", "sw.js", "app.css"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        for deutsch, englisch in {**TEXTE_AENDERUNGSNOTIZEN, **ERSTE_NOTIZ}.values():
            for wortlaut in (deutsch, englisch):
                if wortlaut not in ("Weniger", "Less"):  # zu kurz für eine Suche im Code; die prüft der Test der Oberfläche
                    assert wortlaut not in inhalt, (datei, wortlaut)
    # Der Helfer nennt weiter sein Versionswort und zusätzlich seine Kennung.
    helfer = (WEB / "sw.js").read_text(encoding="utf-8")
    assert "e.data?.typ === 'version'" in helfer and "postMessage(VERSION)" in helfer


# ---- Hinweis „Dieses Event als App“ (Issue #26, Wortlaut seit #59) ------------------------------------------------------------------------

# Freigegebener Wortlaut (Entwurf A, Issue #26; Titel, Android und „App installieren“ seit Issue #59): Schlüssel -> (Deutsch, Englisch).
TEXTE_INSTALLHINWEIS = {
    "app.installhinweis.titel": ("Dieses Event als App", "This event as an app"),
    "app.installhinweis.iphone": (
        "Unten auf „Teilen“ tippen, dann „Zum Home-Bildschirm“ wählen. Die Schritte stehen auch in den Einstellungen.",
        "Tap “Share” at the bottom, then choose “Add to Home Screen”. The steps are also in the settings."),
    "app.installhinweis.android": ("Das Event liegt dann mit seinem Namen auf dem Startbildschirm und öffnet sich ohne Adresszeile.",
                                   "The event then sits on the home screen under its own name and opens without an address bar."),
    "app.installhinweis.verstanden": ("Verstanden", "Got it"),
    "app.installhinweis.spaeter": ("Später", "Later"),
    "app.installhinweis.installieren": ("Installieren", "Install"),
}
TEXTE_APP_INSTALLIEREN = {  # die Seite „App installieren“ der Einstellungen, vom Hinweis nicht mitbenutzt
    "app.installieren": ("App installieren", "Install app"),
    "app.installieren.klein": ("Dieses Event auf den Startbildschirm legen", "Put this event on the home screen"),
    "app.installieren.text": ("Das Event liegt dann wie eine App auf dem Startbildschirm und öffnet sich ohne Adresszeile.",
                              "The event then sits on the home screen like an app and opens without an address bar."),
    "app.installieren.jetzt": ("Jetzt installieren", "Install now"),
    "app.installieren.iphone.text": ("Das Event liegt dann wie eine App auf dem Home-Bildschirm.",
                                     "The event then sits on the Home Screen like an app."),
    "app.installieren.iphone.1": ("In Safari unten auf „Teilen“ tippen.", "In Safari, tap “Share” at the bottom."),
    "app.installieren.iphone.2": ("„Zum Home-Bildschirm“ wählen.", "Choose “Add to Home Screen”."),
    "app.installieren.iphone.3": ("Die App dort öffnen und einmal den eigenen Namen wählen.",
                                  "Open the app there and pick your name once."),
    "app.installieren.sonst": ("Im Menü des Browsers gibt es dafür „App installieren“ oder „Zum Startbildschirm hinzufügen“.",
                               "The browser menu offers “Install app” or “Add to home screen” for this."),
}
ZWEITE_NOTIZ = {
    "app.notiz.2.satz": ("Paula plant sagt dir jetzt einmal, wie du die App auf den Startbildschirm legst.",
                         "Paula plant now tells you once how to put the app on your home screen."),
    "app.notiz.2.punkt.1": ("Der Hinweis kommt nur einmal auf diesem Gerät und nicht, wenn Paula plant schon als App geöffnet ist.",
                            "The tip comes only once on this device, and not when Paula plant is already open as an app."),
    "app.notiz.2.punkt.2": ("Die Schritte findest du jederzeit in den Einstellungen unter „App installieren“.",
                            "You can always find the steps in the settings under “Install app”."),
}
STAND_ERSTE_NOTIZ = "5715b2adad57b6f8"  # der Stand der App, mit dem Notiz 1 ausgeliefert wurde (#24)


def test_wortlaut_des_installieren_hinweises():
    # AC-01: GIVEN beide Kataloge / WHEN die Texte gelesen werden / THEN haben sie dieselben Schlüssel, die sechs
    # Schlüssel `app.installhinweis.…` haben den freigegebenen Wortlaut, die Texte der Seite „App installieren“
    # (`app.installieren.…`) ebenso (Issue #59), und kein neuer sichtbarer Text steht im Code.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    assert set(de) == set(en)
    for schluessel, (deutsch, englisch) in {**TEXTE_INSTALLHINWEIS, **TEXTE_APP_INSTALLIEREN}.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
    assert sorted(s for s in de if s.startswith("app.installhinweis.")) == sorted(TEXTE_INSTALLHINWEIS)
    assert sorted(s for s in de if s == "app.installieren" or s.startswith("app.installieren.")) == sorted(TEXTE_APP_INSTALLIEREN)
    for deutsch, englisch in TEXTE_INSTALLHINWEIS.values():
        assert not OHNE_UMLAUT.search(deutsch), deutsch
        assert "{" not in deutsch + englisch and "\n" not in deutsch + englisch
    # Die Web-App bekommt die Texte ausgeliefert und holt sie aus dem Katalog; im Code, im Gerüst und in der
    # Gestaltung steht kein Wortlaut.
    for sprache in ("de", "en"):
        for schluessel in TEXTE_INSTALLHINWEIS:
            assert schluessel in texte.fuer_app(sprache), (sprache, schluessel)
    assert "installhinweis." in (WEB / "app.js").read_text(encoding="utf-8")
    for datei in ("app.js", "index.html", "sw.js", "app.css"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        for schluessel in ("app.installhinweis.titel", "app.installhinweis.iphone", "app.installhinweis.android"):
            for wortlaut in TEXTE_INSTALLHINWEIS[schluessel]:  # die Knopftexte sind zu kurz für eine Suche im Code
                assert wortlaut not in inhalt, (datei, wortlaut)
    # Der Hinweis steht im Gerüst der Seite, ohne sichtbaren Text und ohne style="…".
    geruest = (WEB / "index.html").read_text(encoding="utf-8")
    assert re.search(r'<div class="neu" id="tipp" role="status" hidden>', geruest)
    assert "style=" not in geruest


def test_wortlaut_der_notiz_zum_installieren_hinweis():
    # AC-02: GIVEN die Kataloge und tests/notizen_stand.json / WHEN sie geprüft werden / THEN hat Notiz 2 in beiden
    # Sprachen den freigegebenen Wortlaut (ein Satz, zwei Punkte, einzeilig, ohne { und }), die Notiznummern laufen
    # lückenlos ab 1, und der Stand von Notiz 1 steht unverändert mit dem Wert 1 vor dem Stand dieser Auslieferung
    # mit dem Wert 2. (Dass der letzte Schlüssel der Stand der App ist, prüft test_jede_app_version_hat_eine_notiz.)
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    for schluessel, (deutsch, englisch) in ZWEITE_NOTIZ.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
        for wortlaut in (deutsch, englisch):
            assert "{" not in wortlaut and "}" not in wortlaut and "\n" not in wortlaut, schluessel
    for katalog in (de, en):
        assert sorted(s for s in katalog if s.startswith("app.notiz.2.") and not s.endswith(".datum")) == sorted(ZWEITE_NOTIZ)
        nummern = sorted({int(m.group(1)) for m in (re.match(r"app\.notiz\.(\d+)\.", s) for s in katalog) if m})
        assert nummern[:2] == [1, 2] and nummern == list(range(1, len(nummern) + 1)), nummern
    for schluessel in ERSTE_NOTIZ:  # Notiz 1 bleibt, wie sie ausgeliefert wurde
        assert (de.get(schluessel), en.get(schluessel)) == ERSTE_NOTIZ[schluessel], schluessel
    for sprache in ("de", "en"):
        assert "app.notiz.2.satz" in texte.fuer_app(sprache), sprache
    # Der neue Stand ist angehängt, nicht an die Stelle des Standes von Notiz 1 gesetzt.
    eintraege = json.loads((Path(__file__).parent / "notizen_stand.json").read_text(encoding="utf-8"))
    staende = list(eintraege.items())
    assert staende[0] == (STAND_ERSTE_NOTIZ, 1), staende
    assert len(staende) >= 2 and staende[1][1] == 2 and staende[1][0] != STAND_ERSTE_NOTIZ, staende


# ---- Haken ohne Netz robuster (Issue #28) ----------------------------------------------------------------------------

# Wortlaut aus der Mini-Spec docs/specs/fast/haken-ohne-netz.md: Schlüssel -> (Deutsch, Englisch).
DRITTE_NOTIZ = {
    "app.notiz.3.satz": ("Als App abgelegt, bittet Paula dein Gerät jetzt, ihre Daten nicht wegzuräumen.",
                         "When installed as an app, Paula now asks your device not to clear its data."),
    "app.notiz.3.punkt.1": ("So bleiben dein Plan und vorgemerkte Haken auch ohne Netz erhalten.",
                            "That keeps your plan and pending ticks safe while you are offline."),
}
STAND_ZWEITE_NOTIZ = "704385525365e45c"  # der Stand der App, mit dem Notiz 2 ausgeliefert wurde (#26)


def test_wortlaut_der_notiz_zum_dauerhaften_speicher():
    # GIVEN die Kataloge und tests/notizen_stand.json / WHEN sie geprüft werden / THEN hat Notiz 3 in beiden Sprachen
    # den Wortlaut der Mini-Spec (ein Satz, ein Punkt, einzeilig, ohne { und }), die Notiznummern laufen lückenlos ab
    # 1, Notiz 1 und 2 sind unverändert, und ihre Stände stehen vor dem Stand dieser Auslieferung mit dem Wert 3.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    for schluessel, (deutsch, englisch) in DRITTE_NOTIZ.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
        assert not OHNE_UMLAUT.search(deutsch), deutsch
        for wortlaut in (deutsch, englisch):
            assert "{" not in wortlaut and "}" not in wortlaut and "\n" not in wortlaut, schluessel
    for katalog in (de, en):
        assert sorted(s for s in katalog if s.startswith("app.notiz.3.") and not s.endswith(".datum")) == sorted(DRITTE_NOTIZ)
        nummern = sorted({int(m.group(1)) for m in (re.match(r"app\.notiz\.(\d+)\.", s) for s in katalog) if m})
        assert nummern[:3] == [1, 2, 3] and nummern == list(range(1, len(nummern) + 1)), nummern
    for schluessel, wortlaut in {**ERSTE_NOTIZ, **ZWEITE_NOTIZ}.items():  # bleiben, wie sie ausgeliefert wurden
        assert (de.get(schluessel), en.get(schluessel)) == wortlaut, schluessel
    for sprache in ("de", "en"):
        assert "app.notiz.3.satz" in texte.fuer_app(sprache), sprache
    # Die Notiz steht nur im Katalog, nicht im Code der App.
    for datei in ("app.js", "index.html", "sw.js"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        for wortlaut in DRITTE_NOTIZ["app.notiz.3.satz"]:
            assert wortlaut not in inhalt, (datei, wortlaut)
    # Der neue Stand ist angehängt; die Stände von Notiz 1 und 2 bleiben davor stehen.
    eintraege = json.loads((Path(__file__).parent / "notizen_stand.json").read_text(encoding="utf-8"))
    staende = list(eintraege.items())
    assert staende[:2] == [(STAND_ERSTE_NOTIZ, 1), (STAND_ZWEITE_NOTIZ, 2)], staende
    assert len(staende) >= 3 and staende[2][1] == 3 and staende[2][0] not in (STAND_ERSTE_NOTIZ, STAND_ZWEITE_NOTIZ), staende


# ---- Abgelegte App auf dem iPhone (Issue #27) ------------------------------------------------------------------------

# Wortlaut aus der Mini-Spec docs/specs/fast/iphone-eigenheiten.md: Schlüssel -> (Deutsch, Englisch).
FUENFTE_NOTIZ = {
    "app.notiz.5.satz": ("Als App auf dem iPhone bleibt jetzt alles Untere an seinem Platz.",
                         "As an app on the iPhone, everything at the bottom now stays in place."),
    "app.notiz.5.punkt.1": ("Plus-Knopf, Hinweise und Meldungen stehen auch nach dem Schließen der Tastatur am unteren Rand.",
                            "The plus button, hints and messages stay at the bottom edge after the keyboard closes."),
    "app.notiz.5.punkt.2": ("Als App lässt sich die Seite nicht mehr über ihren Rand hinausziehen.",
                            "As an app, the page no longer stretches past its edge when you pull it."),
}
# Die Stände der App, mit denen die Notizen 1 bis 4 ausgeliefert wurden (#24, #26, #28, #35), in dieser Reihenfolge.
STAENDE_BIS_NOTIZ_4 = [(STAND_ERSTE_NOTIZ, 1), (STAND_ZWEITE_NOTIZ, 2), ("b291155920406853", 3), ("1cf9caf7c5af17c6", 4)]


def test_wortlaut_der_notiz_zur_app_auf_dem_iphone():
    # AC-09: GIVEN die Kataloge und tests/notizen_stand.json / WHEN sie geprüft werden / THEN hat Notiz 5 in beiden
    # Sprachen den Wortlaut der Mini-Spec (ein Satz, zwei Punkte, einzeilig, ohne { und }), die Notiznummern laufen
    # lückenlos ab 1, die Notizen 1 bis 3 sind unverändert, und die Stände der Notizen 1 bis 4 stehen vor dem Stand
    # dieser Auslieferung mit dem Wert 5. (Dass er der Stand der App ist, prüft test_jede_app_version_hat_eine_notiz.)
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    for schluessel, (deutsch, englisch) in FUENFTE_NOTIZ.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
        assert not OHNE_UMLAUT.search(deutsch), deutsch
        for wortlaut in (deutsch, englisch):
            assert "{" not in wortlaut and "}" not in wortlaut and "\n" not in wortlaut, schluessel
    for katalog in (de, en):
        assert sorted(s for s in katalog if s.startswith("app.notiz.5.") and not s.endswith(".datum")) == sorted(FUENFTE_NOTIZ)
        nummern = sorted({int(m.group(1)) for m in (re.match(r"app\.notiz\.(\d+)\.", s) for s in katalog) if m})
        assert nummern[:5] == [1, 2, 3, 4, 5] and nummern == list(range(1, len(nummern) + 1)), nummern
    for schluessel, wortlaut in {**ERSTE_NOTIZ, **ZWEITE_NOTIZ, **DRITTE_NOTIZ}.items():  # bleiben, wie ausgeliefert
        assert (de.get(schluessel), en.get(schluessel)) == wortlaut, schluessel
    for sprache in ("de", "en"):
        assert "app.notiz.5.satz" in texte.fuer_app(sprache), sprache
    # Die Notiz steht nur im Katalog, nicht im Code der App.
    for datei in ("app.js", "index.html", "sw.js"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        for wortlaut in FUENFTE_NOTIZ["app.notiz.5.satz"]:
            assert wortlaut not in inhalt, (datei, wortlaut)
    # Der neue Stand ist angehängt; die vier Stände davor bleiben stehen.
    eintraege = json.loads((Path(__file__).parent / "notizen_stand.json").read_text(encoding="utf-8"))
    staende = list(eintraege.items())
    assert staende[:4] == STAENDE_BIS_NOTIZ_4, staende
    assert len(staende) >= 5 and staende[4][1] == 5 and staende[4][0] not in dict(STAENDE_BIS_NOTIZ_4), staende


# ---- Eigenes Event ohne Admin: Seite /neu (Issue #39) --------------------------------------------------------------
# Spec: docs/specs/feature/freunde-einladen-neu.md (Tests 7 und 8).

NEU_EVENT_TEXTE = {
    "app.neu_event.titel": ("Dein eigenes Event", "Your own event"),
    "app.neu_event.einleitung": ("Ein Urlaub, ein Fest, ein Umzug: Hier legst du es an. Danach lädst du alle ein, die mitplanen.",
                                 "A holiday, a party, a move: create it here. Then invite everyone who plans along."),
    "app.neu_event.feld.titel": ("Wie heißt das Event?", "What is the event called?"),
    "app.neu_event.feld.erster": ("Erster Tag", "First day"),
    "app.neu_event.feld.letzter": ("Letzter Tag", "Last day"),
    "app.neu_event.feld.name": ("Dein Name", "Your name"),
    "app.neu_event.feld.email": ("E-Mail-Adresse (freiwillig)", "Email address (optional)"),
    "app.neu_event.email.hinweis": ("Damit kannst du dir den Link später noch einmal schicken lassen. Niemand sonst sieht sie.",
                                    "With it you can have the link sent to you again later. Nobody else sees it."),
    "app.neu_event.knopf": ("Event anlegen", "Create event"),
    "fehler.zu_viele_events": ("Gerade zu viele neue Events. Bitte später noch einmal.",
                               "Too many new events right now. Please try again later."),
}
SECHSTE_NOTIZ = {
    "app.notiz.6.satz": ("Freunde können jetzt selbst ein eigenes Event anlegen.", "Friends can now create an event of their own."),
    "app.notiz.6.punkt.1": ("Hängst du „/neu“ an die Adresse von Paula plant, öffnet sich die Seite „Dein eigenes Event“. "
                            "Diese Adresse kannst du weitergeben.",
                            "If you add “/neu” to the address of Paula plant, the page “Your own event” opens. "
                            "You can pass this address on."),
    "app.notiz.6.punkt.2": ("Wer schon dabei ist, legt neue Events wie bisher in der App an, mit „Neues Event“.",
                            "If you are already in, you create new events in the app as before, with “New event”."),
}
STAENDE_BIS_NOTIZ_5 = STAENDE_BIS_NOTIZ_4 + [("ba2d9a28859cc7e0", 5)]


async def test_seite_neu_mit_strengen_koepfen(dienst):
    # AC-01/AC-02: GIVEN GET /neu / WHEN geladen / THEN 200 mit denselben strengen Köpfen wie /link, das Gerüst lädt
    # neu.js und seite.js; „/“ und „/link“ bleiben, wie sie sind (AC-13).
    antwort = await dienst.get("/neu")
    seite = await antwort.text()
    assert antwort.status == 200 and "/web/neu.js" in seite and "/web/seite.js" in seite
    link = await dienst.get("/link")
    for kopf in ("Content-Security-Policy", "Referrer-Policy", "Cache-Control", "X-Content-Type-Options"):
        assert antwort.headers.get(kopf) == link.headers.get(kopf), kopf
    assert "default-src 'self'" in antwort.headers["Content-Security-Policy"]
    assert (await dienst.get("/web/neu.js")).status == 200
    start = await dienst.get("/", allow_redirects=False)  # seit Issue #40 die Infoseite statt Weiterleitung nach /link
    assert start.status == 200 and "/web/info.js" in await start.text()
    assert "/neu" not in await link.text()


def test_seite_neu_laedt_nichts_fremdes_und_kennt_ihre_texte():
    # AC-01/AC-02: GIVEN neu.html und neu.js / WHEN geprüft / THEN laden sie nichts Fremdes, haben kein style=, und
    # jeder Textschlüssel steht in beiden Katalogen; die Wortlaute stehen nicht im Code.
    for datei in ("neu.html", "neu.js"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        assert not re.search(r"https?://(?!www\.w3\.org/)", inhalt), datei
        assert "style=" not in inhalt, datei
        for schluessel in re.findall(r"\bte?\('([a-z0-9_.]+)'", inhalt):
            if schluessel.endswith("."):
                continue
            for sprache in ("de", "en"):
                assert "app." + schluessel in texte.KATALOGE[sprache], (datei, schluessel)
        for deutsch, englisch in NEU_EVENT_TEXTE.values():
            assert deutsch not in inhalt and englisch not in inhalt, (datei, deutsch)
    skript = (WEB / "neu.js").read_text(encoding="utf-8")
    for schluessel in ("neu_event.titel", "neu_event.feld.titel", "neu_event.feld.email", "neu_event.knopf"):
        assert schluessel in skript, schluessel
    assert "/api/neu" in skript and "paula.neu" in skript


def test_nginx_begrenzt_api_neu_mit_der_vorhandenen_zone():
    # AC-12: GIVEN die Vorlage / WHEN geprüft / THEN begrenzt location = /api/neu mit Zone paula_link, und die Menge
    # der Zonen ist unverändert (keine neue Zone).
    seite = lies("betrieb/nginx-paula.conf")
    ohne_kommentar = "\n".join(z for z in seite.splitlines() if not z.lstrip().startswith("#"))
    block = re.search(r"location\s*=\s*/api/neu\s*\{(.*?)\}", ohne_kommentar, re.DOTALL)
    assert block, "location = /api/neu fehlt"
    assert re.search(r"limit_req\s+zone=paula_link\b", block.group(1))
    zonen = set(re.findall(r"^limit_req_zone\s+\S+\s+zone=(\w+):", lies("betrieb/nginx-paula-zone.conf"), re.MULTILINE))
    assert zonen == {"paula_link", "paula_api"}
    assert "/api/neu" in lies("docs/betrieb.md")


def test_wortlaut_der_seite_neu_und_der_notiz_6():
    # AC-03: GIVEN beide Kataloge / WHEN verglichen / THEN haben die zehn Texte und Notiz 6 den Wortlaut der Spec
    # (Notiz: ein Satz, zwei Punkte, einzeilig, ohne { und }), die Notiznummern laufen lückenlos 1 bis 6, die
    # Notizen 1 bis 5 sind unverändert, und der neue Stand ist mit dem Wert 6 angehängt.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    for schluessel, (deutsch, englisch) in {**NEU_EVENT_TEXTE, **SECHSTE_NOTIZ}.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
        assert not OHNE_UMLAUT.search(deutsch), deutsch
    for schluessel, wortlaute in SECHSTE_NOTIZ.items():
        for wortlaut in wortlaute:
            assert "{" not in wortlaut and "}" not in wortlaut and "\n" not in wortlaut, schluessel
    for katalog in (de, en):
        assert sorted(s for s in katalog if s.startswith("app.notiz.6.") and not s.endswith(".datum")) == sorted(SECHSTE_NOTIZ)
        assert sorted(s for s in katalog if s.startswith("app.neu_event.")) == sorted(s for s in NEU_EVENT_TEXTE if s.startswith("app."))
        nummern = sorted({int(m.group(1)) for m in (re.match(r"app\.notiz\.(\d+)\.", s) for s in katalog) if m})
        assert nummern[:6] == [1, 2, 3, 4, 5, 6], nummern  # spätere Notizen (ab 7, Issue #40) dürfen folgen
    for schluessel, (deutsch, englisch) in {**ERSTE_NOTIZ, **ZWEITE_NOTIZ, **DRITTE_NOTIZ, **FUENFTE_NOTIZ}.items():
        assert (de.get(schluessel), en.get(schluessel)) == (deutsch, englisch), schluessel
    for sprache in ("de", "en"):
        assert "app.neu_event.titel" in texte.fuer_app(sprache), sprache
    eintraege = list(json.loads((Path(__file__).parent / "notizen_stand.json").read_text(encoding="utf-8")).items())
    assert eintraege[:5] == STAENDE_BIS_NOTIZ_5, eintraege
    assert len(eintraege) >= 6 and eintraege[5][1] == 6 and eintraege[5][0] not in dict(STAENDE_BIS_NOTIZ_5), eintraege
# ---- Infoseite „Was ist Paula?“ (Issue #40) --------------------------------------------------------------------------

INFOBILDER = ("wer", "tag", "zeitraum", "eintrag")
# Die Schlüssel der Infoseite (Spec docs/specs/feature/infoseite-was-ist-paula.md, Tabelle „Textschlüssel“).
INFO_SCHLUESSEL = {
    *(f"app.info.{s}" for s in ("titel", "lead", "zu", "neu", "kein_link", "link", "prinzipien", "bilder", "bilder.ein",
                                 "bild.zaehler", "bild.zurueck", "bild.vor", "gespraeche", "gespraeche.ein",
                                 "gespraech.claude", "schritte", "sprache", "sprache.de", "sprache.en")),
    *(f"app.info.prinzip.{n}.{teil}" for n in range(1, 10) for teil in ("titel", "text")),
    *(f"app.info.bild.{name}" for name in INFOBILDER),
    *(f"app.info.gespraech.{name}.{teil}" for name, zeilen in (("heute", 4), ("eintragen", 4), ("offen", 2))
      for teil in ("titel", "person", *(str(z) for z in range(1, zeilen + 1)))),
    *(f"app.info.schritt.{n}" for n in range(1, 5)),
}
# Stichproben des freigegebenen Wortlauts (Entwurf docs/artifacts/infoseite-was-ist-paula/index.html, Objekt T).
INFO_WORTLAUT = {
    "app.info.titel": ("Was ist Paula?", "What is Paula?"),
    "app.info.zu": ("Zu deinen Events", "To your events"),
    "app.info.neu": ("Eigenes Event anlegen", "Create your own event"),
    "app.info.link": ("Link verloren?", "Lost your link?"),
    "app.info.gespraech.heute.1": ("Was steht heute für mich an?", "What's on for me today?"),
    "app.info.gespraech.heute.titel": ("Was steht heute an?", "What's on today?"),
    "app.info.gespraech.heute.person": ("Ida", "Ida"),
    "app.info.gespraech.eintragen.person": ("Tom", "Tom"),
    "app.info.gespraech.offen.person": ("Karl", "Karl"),
    "app.info.gespraech.claude": ("Claude", "Claude"),
    "app.info.prinzip.1.titel": ("Ein Plan je Event", "One plan per event"),
    "app.info.prinzip.9.titel": ("Mit Claude verbinden", "Connect Claude"),
    "app.info.bild.zaehler": ("Bild {i} von {n}", "Picture {i} of {n}"),
    "app.info.bild.zurueck": ("Voriges Bild", "Previous picture"),
    "app.info.bild.vor": ("Nächstes Bild", "Next picture"),
    "app.info.bild.wer": ("Beim ersten Öffnen: Wer bist du?", "Opening it for the first time: who are you?"),
    "app.info.schritte": ("So fängst du an", "How to start"),
    "app.info.schritt.1": ("Öffne den Link, den du zu einem Event bekommen hast, oder leg mit „Eigenes Event anlegen“ dein eigenes an.",
                           "Open the link you were sent for an event, or create your own with “Create your own event”."),
    "app.info.sprache": ("Sprache", "Language"),
    "app.info.sprache.de": ("Deutsch", "Deutsch"),
    "app.info.sprache.en": ("English", "English"),
}
# Notiz 7 (Wortlaut der Spec, Tabelle „Notiz 6“; Nummer 7, weil Issue #39 die 6 belegt): Schlüssel -> (Deutsch, Englisch).
SIEBTE_NOTIZ = {
    "app.notiz.7.satz": ("Die Startseite von Paula plant erklärt jetzt, was Paula ist.",
                         "The start page of Paula plant now explains what Paula is."),
    "app.notiz.7.punkt.1": ("Mit Bildern, Beispielen aus Gesprächen mit Claude und den ersten Schritten, auf Deutsch und Englisch.",
                            "With pictures, examples from conversations with Claude and the first steps, in German and English."),
    "app.notiz.7.punkt.2": ("„Link verloren?“ findest du dort oben und unten.",
                            "You will find “Lost your link?” there, at the top and at the bottom."),
}
STAENDE_BIS_NOTIZ_6 = [*STAENDE_BIS_NOTIZ_5, ("fe8f0cf0686a4d0f", 6)]


async def test_infoseite_wird_unter_der_startadresse_ausgeliefert(dienst):
    # AC-01: GIVEN der laufende Dienst / WHEN GET / ohne Weiterleitung / THEN 200 mit der Infoseite, den strengen
    # Köpfen und noindex; GET /link bleibt die Seite „Link verloren?“.
    antwort = await dienst.get("/", allow_redirects=False)
    assert antwort.status == 200, antwort.status
    html = await antwort.text()
    assert "/web/info.js" in html
    assert re.search(r'<meta\s+name="robots"\s+content="noindex"\s*/?>', html), html[:400]
    assert "default-src 'self'" in antwort.headers["Content-Security-Policy"]
    assert antwort.headers["Referrer-Policy"] == "no-referrer"
    assert antwort.headers["X-Content-Type-Options"] == "nosniff"
    assert "Location" not in antwort.headers
    link = await dienst.get("/link", allow_redirects=False)
    assert link.status == 200 and "/web/link.js" in await link.text()


def test_texte_der_infoseite_in_beiden_katalogen():
    # AC-05: GIVEN beide Kataloge / WHEN die Schlüssel app.info.* gelesen werden / THEN dieselben Schlüssel in beiden
    # (vollständig nach der Spec), kein Wert leer, der Wortlaut der Stichproben wie im Entwurf, kein Text im Code.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    for sprache, katalog in (("de", de), ("en", en)):
        vorhanden = {s for s in katalog if s.startswith("app.info.")}
        assert vorhanden == INFO_SCHLUESSEL, (sprache, sorted(INFO_SCHLUESSEL - vorhanden), sorted(vorhanden - INFO_SCHLUESSEL))
        for schluessel in INFO_SCHLUESSEL:
            wert = katalog[schluessel]
            assert isinstance(wert, str) and wert.strip() and wert == wert.strip(), (sprache, schluessel)
            if sprache == "de":
                assert not OHNE_UMLAUT.search(wert), (schluessel, wert)
    for schluessel, (deutsch, englisch) in INFO_WORTLAUT.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
    for sprache in ("de", "en"):
        assert "app.info.titel" in texte.fuer_app(sprache), sprache
    # Sichtbare Texte stehen nur im Katalog, nicht in Gerüst oder Skript der Seite.
    for datei in ("info.html", "info.js"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        for schluessel in ("app.info.titel", "app.info.zu", "app.info.lead", "app.info.prinzip.1.titel", "app.info.bild.wer",
                           "app.info.gespraech.heute.1", "app.info.schritt.1"):
            for wortlaut in (de[schluessel], en[schluessel]):
                assert wortlaut not in inhalt, (datei, wortlaut)


def test_wortlaut_der_notiz_zur_infoseite():
    # AC-06: GIVEN die Kataloge und tests/notizen_stand.json / WHEN sie geprüft werden / THEN hat die Notiz der
    # Infoseite (Nummer 7, weil Issue #39 die 6 belegt) in beiden Sprachen den Wortlaut der Spec (ein Satz, zwei Punkte,
    # einzeilig, ohne { und }), die Notiznummern laufen lückenlos ab 1 und enthalten 1 bis 7 (spätere Notizen folgen), und die Stände der Notizen 1 bis 6 stehen
    # unverändert vor dem Stand mit dem Wert 7.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    for schluessel, (deutsch, englisch) in SIEBTE_NOTIZ.items():
        assert de.get(schluessel) == deutsch, schluessel
        assert en.get(schluessel) == englisch, schluessel
        assert not OHNE_UMLAUT.search(deutsch), deutsch
        for wortlaut in (deutsch, englisch):
            assert "{" not in wortlaut and "}" not in wortlaut and "\n" not in wortlaut, schluessel
    for katalog in (de, en):
        assert sorted(s for s in katalog if s.startswith("app.notiz.7.") and not s.endswith(".datum")) == sorted(SIEBTE_NOTIZ)
        nummern = sorted({int(m.group(1)) for m in (re.match(r"app\.notiz\.(\d+)\.", s) for s in katalog) if m})
        assert nummern[:7] == [1, 2, 3, 4, 5, 6, 7] and nummern == list(range(1, len(nummern) + 1)), nummern
    for schluessel, wortlaut in {**ERSTE_NOTIZ, **ZWEITE_NOTIZ, **DRITTE_NOTIZ, **FUENFTE_NOTIZ, **SECHSTE_NOTIZ}.items():
        assert (de.get(schluessel), en.get(schluessel)) == wortlaut, schluessel
    for sprache in ("de", "en"):
        assert "app.notiz.7.satz" in texte.fuer_app(sprache), sprache
    for datei in ("info.js", "info.html", "app.js"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        for wortlaut in SIEBTE_NOTIZ["app.notiz.7.satz"]:
            assert wortlaut not in inhalt, (datei, wortlaut)
    eintraege = json.loads((Path(__file__).parent / "notizen_stand.json").read_text(encoding="utf-8"))
    staende = list(eintraege.items())
    assert staende[:6] == STAENDE_BIS_NOTIZ_6, staende
    assert len(staende) >= 7 and staende[6][1] == 7 and staende[6][0] not in dict(STAENDE_BIS_NOTIZ_6), staende


async def test_infobilder_je_sprache_mit_richtigem_typ(dienst):
    # AC-04: GIVEN paula/web/info/ / WHEN GET /app/info/<name>-<sprache>.webp / THEN 200, image/webp, nosniff,
    # no-cache, Inhalt RIFF…WEBP; zusammen unter 600 KB; Fremdes und unbekannte Endungen weiter 404.
    gesamt = 0
    for name in INFOBILDER:
        for sprache in ("de", "en"):
            antwort = await dienst.get(f"/app/info/{name}-{sprache}.webp")
            assert antwort.status == 200, (name, sprache)
            assert antwort.headers["Content-Type"] == "image/webp", antwort.headers["Content-Type"]
            assert antwort.headers["X-Content-Type-Options"] == "nosniff"
            assert antwort.headers["Cache-Control"] == "no-cache"
            inhalt = await antwort.read()
            assert inhalt[:4] == b"RIFF" and inhalt[8:12] == b"WEBP", (name, sprache, inhalt[:12])
            gesamt += len(inhalt)
    assert gesamt < 600 * 1024, gesamt
    assert sorted(p.name for p in (WEB / "info").iterdir()) == sorted(
        f"{name}-{sprache}.webp" for name in INFOBILDER for sprache in ("de", "en"))
    for pfad in ("/app/info/wer-fr.webp", "/app/info/../../dienst.py", "/app/info/%2e%2e/%2e%2e/dienst.py",
                 "/app/info/wer-de.exe"):
        assert (await dienst.get(pfad)).status == 404, pfad


def test_infobilder_werkzeug_benennt_die_bilder():
    # AC-16: GIVEN werkzeuge/infobilder.py / WHEN seine Namensliste gelesen wird / THEN stimmt sie mit den Dateien in
    # paula/web/info/ und den Schlüsseln app.info.bild.<name> überein; es lädt nichts von fremden Servern.
    pfad = REPO / "werkzeuge" / "infobilder.py"
    quelle = pfad.read_text(encoding="utf-8")
    assert not re.search(r"https?://(?!(127\.0\.0\.1|localhost)\b)", quelle), "das Werkzeug lädt nichts von fremden Servern"
    spez = importlib.util.spec_from_file_location("infobilder", pfad)
    werkzeug = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(werkzeug)  # nur laden: ohne Aufruf von main() entstehen keine Bilder
    assert tuple(werkzeug.BILDER) == INFOBILDER
    assert tuple(werkzeug.SPRACHEN) == ("de", "en")
    for name in werkzeug.BILDER:
        for sprache in werkzeug.SPRACHEN:
            assert (WEB / "info" / f"{name}-{sprache}.webp").is_file(), (name, sprache)
            assert texte.KATALOGE[sprache].get(f"app.info.bild.{name}"), (name, sprache)
    assert "paula.installhinweis" in quelle  # kein Installationshinweis im Bild
    assert "en-GB" in quelle and "de-DE" in quelle


# ---- Seiten ohne Event am Vorrat vorbei (Issue #47) ---------------------------------------------------------------
# Die Seiten ohne Event laden alles unter /web/…; der Helfer fängt nur /e/…, /app/… und /api/texte/… ab.

SEITEN_OHNE_EVENT = ("/", "/neu", "/link", "/admin")
SKRIPTE_DER_SEITEN = ("seite.js", "info.js", "neu.js", "link.js", "betreiber.js")


async def test_seiten_ohne_event_verweisen_nicht_auf_den_vorrat(dienst):
    # AC-5 (Wächter): GIVEN die ausgelieferten Seiten und ihre Skripte / WHEN ihr Text gelesen wird / THEN steht darin
    # weder /app/ noch /api/texte/; die Seiten und die Skripte mit eigenen Abrufen nennen /web/.
    for pfad in SEITEN_OHNE_EVENT:
        html = await (await dienst.get(pfad, allow_redirects=False)).text()
        assert "/app/" not in html and "/api/texte/" not in html, (pfad, re.findall(r"/(?:app|api/texte)/[^\"' ]*", html))
        assert "/web/" in html, pfad
    for datei in SKRIPTE_DER_SEITEN:
        antwort = await dienst.get("/web/" + datei)
        assert antwort.status == 200, datei
        quelle = await antwort.text()
        assert "/app/" not in quelle and "/api/texte/" not in quelle, datei
    for datei in ("seite.js", "info.js"):
        assert "/web/" in (WEB / datei).read_text(encoding="utf-8"), datei


async def test_web_adressen_mit_den_koepfen_der_app(dienst):
    # AC-6: GIVEN der Dienst / WHEN Schriften, Texte, Gestaltung, Symbol und Infobilder unter /web/ abgefragt werden /
    # THEN 200, no-cache und nosniff, wie unter /app/.
    schriften = sorted(p.name for p in (WEB / "schriften").glob("*.woff2"))
    assert schriften
    pfade = ([f"/web/schriften/{s}" for s in schriften] + ["/web/app.css", "/web/symbol.svg", "/web/symbol-apple-180.png"]
             + [f"/web/info/{n}-{sp}.webp" for n in INFOBILDER for sp in ("de", "en")])
    for pfad in pfade:
        antwort = await dienst.get(pfad)
        assert antwort.status == 200, pfad
        assert antwort.headers["Cache-Control"] == "no-cache", pfad
        assert antwort.headers["X-Content-Type-Options"] == "nosniff", pfad
        app = await dienst.get(pfad.replace("/web/", "/app/", 1))
        assert antwort.headers["Content-Type"] == app.headers["Content-Type"], pfad
    texte_de = await dienst.get("/web/texte/de")
    assert texte_de.status == 200 and texte_de.headers["Cache-Control"] == "no-cache"
    assert (await texte_de.json()) == (await (await dienst.get("/api/texte/de")).json())


@pytest.mark.parametrize("sprache", ["de", "en", "fr", "xx"])
async def test_web_texte_wie_api_texte(dienst, sprache):
    # AC-7: GIVEN eine bekannte oder unbekannte Sprache / WHEN /web/texte/<sprache> abgefragt wird / THEN dieselbe
    # Antwort wie /api/texte/<sprache> (unbekannt: Rückfall auf Deutsch), mit denselben Köpfen.
    web_antwort, api_antwort = await dienst.get(f"/web/texte/{sprache}"), await dienst.get(f"/api/texte/{sprache}")
    assert web_antwort.status == api_antwort.status == 200
    assert (await web_antwort.json()) == (await api_antwort.json())
    for kopf in ("Content-Type", "Cache-Control"):
        assert web_antwort.headers.get(kopf) == api_antwort.headers.get(kopf), kopf


@pytest.mark.parametrize("pfad", ["../dienst.py", "%2e%2e/dienst.py", "schriften", "sw.js.map", "info/wer-fr.webp",
                                  "info/wer-de.exe", "info/../../dienst.py", "texte"])
async def test_web_weist_ab_wie_app(dienst, pfad):
    # AC-8: GIVEN Pfade außerhalb von paula/web/ oder ohne erlaubte Dateiart / WHEN unter /web/ abgefragt /
    # THEN 404, genau wie unter /app/ — und die Route /web/ gibt es überhaupt (sonst wäre 404 kein Beleg).
    assert (await dienst.get("/web/app.css")).status == 200
    assert (await dienst.get("/web/" + pfad)).status == 404, pfad
    assert (await dienst.get("/app/" + pfad)).status == 404, pfad


# ---- Telegram-Meldung bei neuem Event (Issue #42) -----------------------------------------------------------------

def test_telegram_einstellungen_in_vorlage_und_doku():
    # Test 10 / AC-10: GIVEN Vorlage und Doku / WHEN geprüft / THEN stehen PAULA_TELEGRAM_TOKEN, _ZIEL und _THEMA in der
    # Vorlage leer (kein echtes Token, keine echte Chat-Nummer) und in docs/betrieb.md, samt Hinweis auf den Namen.
    vorlage, anleitung = lies("betrieb/einstellungen.beispiel"), lies("docs/betrieb.md")
    for name in ("PAULA_TELEGRAM_TOKEN", "PAULA_TELEGRAM_ZIEL", "PAULA_TELEGRAM_THEMA"):
        zeile = re.search(rf"^{name}=(.*)$", vorlage, re.MULTILINE)
        assert zeile, f"{name} fehlt in der Vorlage"
        assert zeile.group(1).strip() == "", f"{name} hat in der Vorlage einen Wert"
        assert name in anleitung, f"docs/betrieb.md: {name} fehlt"
    assert not re.search(r"\b\d{6,}:[\w-]{20,}", vorlage + anleitung)  # kein Bot-Token
    assert not re.search(r"-100\d{6,}", vorlage + anleitung)  # keine Chat-Nummer einer Gruppe
    assert "Telegram" in anleitung and re.search(r"Name[^\n]*Telegram|Telegram[^\n]*Name", anleitung)
    assert "PAULA_TELEGRAM_ADRESSE" not in vorlage


# ---- Name des Events auf dem Startbildschirm (Issue #59) ----------------------------------------------------------

# Freigegebener Wortlaut (Issue #59): Schlüssel -> (Deutsch, Englisch). Die übrigen geänderten Texte stehen oben in
# TEXTE_INSTALLHINWEIS und TEXTE_APP_INSTALLIEREN.
TEXTE_EVENT_ALS_APP = {
    "app.erinnerungen.iphone": ("Auf dem iPhone kommen Erinnerungen nur an, wenn dieses Event auf dem Home-Bildschirm liegt.",
                                "On an iPhone, reminders only arrive once this event is on the Home Screen."),
    "app.info.schritt.3": ("Leg das Event auf den Startbildschirm; dann öffnet es sich wie eine App.",
                           "Put the event on your home screen; it then opens like an app."),
}
ZWOELFTE_NOTIZ = {
    "app.notiz.12.satz": ("Ein Event auf dem Startbildschirm trägt jetzt seinen eigenen Namen.",
                          "An event on the home screen now carries its own name."),
    "app.notiz.12.punkt.1": ("Jedes Symbol öffnet genau sein Event; mehrere Events liegen nebeneinander.",
                             "Each icon opens exactly its event; several events sit side by side."),
    "app.notiz.12.punkt.2": ("Ein Symbol „Paula“, das schon da ist, bleibt. Für den neuen Namen lege das Event neu ab.",
                             "A “Paula” icon that is already there stays. For the new name, add the event again."),
}
STAND_ELFTE_NOTIZ = "1a14670236739c9c"  # der Stand der App, mit dem Notiz 11 ausgeliefert wurde (#58)


def test_wortlaut_der_texte_zum_event_als_app():
    # AC-8: GIVEN beide Kataloge / WHEN die Texte gelesen werden / THEN gleiche Schlüssel, freigegebener Wortlaut.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    assert set(de) == set(en)
    for schluessel, wortlaut in TEXTE_EVENT_ALS_APP.items():
        assert (de.get(schluessel), en.get(schluessel)) == wortlaut, schluessel


def test_wortlaut_der_notiz_zum_namen_auf_dem_startbildschirm():
    # AC-9, AC-10: GIVEN die Kataloge und tests/notizen_stand.json / WHEN sie geprüft werden / THEN hat Notiz 12 in
    # beiden Sprachen den Wortlaut der Spec, die Nummern laufen lückenlos ab 1, und der Stand von Notiz 11 steht
    # unverändert direkt vor dem Stand mit dem Wert 12.
    de, en = texte.KATALOGE["de"], texte.KATALOGE["en"]
    for schluessel, wortlaut in ZWOELFTE_NOTIZ.items():
        assert (de.get(schluessel), en.get(schluessel)) == wortlaut, schluessel
        for text in wortlaut:
            assert "{" not in text and "}" not in text and "\n" not in text, schluessel
    for sprache, katalog in (("de", de), ("en", en)):
        assert sorted(s for s in katalog if s.startswith("app.notiz.12.") and not s.endswith(".datum")) == sorted(ZWOELFTE_NOTIZ)
        nummern = sorted({int(m.group(1)) for m in (re.match(r"app\.notiz\.(\d+)\.", s) for s in katalog) if m})
        assert nummern[:12] == list(range(1, 13)) and nummern == list(range(1, len(nummern) + 1)), nummern
        assert "app.notiz.12.satz" in texte.fuer_app(sprache), sprache
    staende = list(json.loads((Path(__file__).parent / "notizen_stand.json").read_text(encoding="utf-8")).items())
    assert staende[10] == (STAND_ELFTE_NOTIZ, 11), staende
    assert len(staende) >= 12 and staende[11][1] == 12, staende


def test_seiten_ohne_event_heissen_weiter_paula_plant():
    # AC-5: GIVEN die Seiten ohne Event und die Vorlage index.html / WHEN ihr Quelltext gelesen wird / THEN heißen sie
    # „Paula plant“; nur die Vorlage trägt die Angabe für den Startbildschirm und das Manifest. (Wächter, schon vor #59 so.)
    angabe = '<meta name="apple-mobile-web-app-title" content="Paula plant">'
    for datei in ("info.html", "link.html", "neu.html", "betreiber.html", "index.html"):
        quelle = (WEB / datei).read_text(encoding="utf-8")
        assert "<title>Paula plant</title>" in quelle, datei
        vorlage = datei == "index.html"
        assert (angabe in quelle) is vorlage and ('rel="manifest"' in quelle) is vorlage, datei


# ---- Symbol je Event (Issue #60) -----------------------------------------------------------------------------------

TEXTE_SYMBOL_JE_EVENT = {
    "app.events.symbol": ("Symbol des Events", "Event symbol"),
    "app.events.symbol.keins": ("Kein eigenes Symbol (Paula-Haken)", "No symbol of its own (Paula check mark)"),
    "app.events.symbol.vorlesen": ("Symbol des Events wählen", "Choose the event symbol"),
    "aus.symbol": ("Symbol: {emoji}", "Symbol: {emoji}"),
}
NOTIZ_13 = {
    "app.notiz.13.satz": ("Jedes Event kann jetzt ein eigenes Symbol tragen.", "Each event can now have its own symbol."),
    "app.notiz.13.punkt.1": ("Alle im Event dürfen es wählen: unter „Titel und Zeitraum“, links vom Titel.",
                             "Everyone in the event can choose it: under “Title and period”, to the left of the title."),
    "app.notiz.13.punkt.2": ("Es erscheint im Browser-Tab und auf dem Startbildschirm. Ein Symbol, das schon abgelegt ist, ändert sich nicht; lege das Event dafür neu ab.",
                             "It appears in the browser tab and on the home screen. An icon that has already been added does not change; add the event again for that."),
}


@pytest.mark.parametrize("wortlaut", [TEXTE_SYMBOL_JE_EVENT, NOTIZ_13], ids=["texte", "notiz"])
def test_wortlaut_zum_symbol_je_event(wortlaut):
    # AC-14, AC-15
    for schluessel, (deutsch, englisch) in wortlaut.items():
        assert texte.KATALOGE["de"].get(schluessel) == deutsch, schluessel
        assert texte.KATALOGE["en"].get(schluessel) == englisch, schluessel


def test_stand_der_notiz_13():
    # AC-16: Der Stand von Notiz 12 bleibt, dahinter steht der neue Stand mit 13.
    staende = list(json.loads((Path(__file__).parent / "notizen_stand.json").read_text(encoding="utf-8")).items())
    assert staende[11] == ("208afa674eeb5b10", 12) and len(staende) >= 13 and staende[12][1] == 13, staende


def test_werkzeug_event_aendern_nennt_das_symbol():
    # AC-13 (Befund F002): Die Beschreibung sagt, dass jede Person das Symbol ändern darf, den Rest nur der Anleger.
    assert texte.KATALOGE["de"]["konnektor.werkzeug.mein_event_aendern.text"] == (
        "Ändert Titel oder Zeitraum eines Events, die hinterlegte E-Mail-Adresse oder das Symbol des Events. Das Symbol"
        " darf jede Person im Event ändern; Titel, Zeitraum und E-Mail nur, wer das Event angelegt hat.")
    assert texte.KATALOGE["en"]["konnektor.werkzeug.mein_event_aendern.text"] == (
        "Changes the title or period of an event, the stored email address or the event symbol. Anyone in the event can"
        " change the symbol; title, period and email only the person who created the event.")


# ---- Link ersetzen (Issue #84) -----------------------------------------------------------------------------------

async def test_link_zuschicken_nach_dem_ersetzen(dienst, fest, postfach):
    planer = fest[0]
    nr, ich, alt = (dienst.eigenes[k] for k in ("id", "ich", "schluessel"))
    neu = planer.link_ersetzen(nr, ich)
    assert not planer.event_lesen(nr)["hat_email"]
    await abschicken(dienst, "ida@beispiel.example")
    assert mails(postfach) == []
    planer.event_aendern_durch(nr, ich, {"email": "ida.neu@beispiel.example"})
    await abschicken(dienst, "ida.neu@beispiel.example")
    text = json.dumps(mails(postfach))
    assert "https://paula.example/e/" + neu in text and alt not in text


LINK_ERSETZEN_TEXTE = {
    "app.events.ersetzen": ("Link ersetzen", "Replace link"),
    "app.events.ersetzen.frage": ("Link ersetzen?", "Replace the link?"),
    "app.events.ersetzen.text": (
        "Der alte Link öffnet danach nichts mehr. Gib den neuen an alle weiter, die weiter mitplanen sollen. Alle Einträge bleiben.",
        "The old link will no longer open anything. Send the new one to everyone who should keep planning. All entries stay."),
    "app.events.ersetzen.folgen": (
        "Alle richten Kalender-Abo und Verbindung zu Claude neu ein, auch du. Eine solche Verbindung gilt dann auch für andere "
        "Events nicht mehr. Wer Paula plant neu auf den Startbildschirm legt, schaltet auch die Mitteilungen neu ein. Haken, die "
        "andere noch nicht übertragen haben, gehen verloren.",
        "Everyone has to set up the calendar subscription and the Claude connection again, including you. Such a connection then "
        "stops working for other events too. Anyone who adds Paula plant to the home screen again also has to turn notifications "
        "on again. Ticks that others have not yet synced are lost."),
    "app.events.ersetzen.email": (
        "Deine hinterlegte E-Mail-Adresse wird entfernt. Trage sie danach neu ein, wenn du dir den Link später schicken lassen willst.",
        "Your stored email address will be removed. Enter it again afterwards if you want to have the link sent to you later."),
    "app.events.ersetzt": ("Der Link ist ersetzt", "The link has been replaced"),
    "app.events.ersetzt.hinweis": (
        "Gib diesen neuen Link an alle weiter, die mitplanen sollen. Der alte öffnet nichts mehr.",
        "Send this new link to everyone who should keep planning. The old one no longer opens anything."),
    "app.events.ersetzt.email": (
        "Deine E-Mail-Adresse ist entfernt. Trage sie unter „Titel und Zeitraum“ neu ein.",
        "Your email address has been removed. Enter it again under “Title and period”."),
    "app.events.ersetzt.neu_einrichten": (
        "Kalender-Abo und Verbindung zu Claude richtest du in den Einstellungen neu ein.",
        "Set up the calendar subscription and the Claude connection again in the settings."),
    "app.notiz.17.satz": ("Du kannst den Link deines Events jetzt ersetzen.", "You can now replace the link of your event."),
    "app.notiz.17.punkt.1": (
        "Wer das Event angelegt hat, findet „Link ersetzen“ unter „Titel und Zeitraum“. Der alte Link öffnet danach nichts mehr.",
        "If you created the event, you find “Replace link” under “Title and period”. The old link then no longer opens anything."),
}


def test_texte_zum_link_ersetzen_in_beiden_katalogen():
    assert set(texte.KATALOGE["de"]) == set(texte.KATALOGE["en"])
    for schluessel, (de, en) in LINK_ERSETZEN_TEXTE.items():
        assert texte.KATALOGE["de"].get(schluessel) == de, schluessel
        assert texte.KATALOGE["en"].get(schluessel) == en, schluessel
    assert texte.KATALOGE["de"].get("app.notiz.17.datum")


ANMELDESEITE = {  # Wortlaut aus der Spec „Claude verbinden“ (#78), Tabelle „Texte“
    "anmeldung.titel": ("Claude mit Paula verbinden", "Connect Claude to Paula"),
    "anmeldung.text": ("Gib den Code ein, den du in Paula unter „Mit Claude verbinden“ erzeugt hast.",
                       "Enter the code you created in Paula under “Connect with Claude”."),
    "anmeldung.feld": ("Code", "Code"),
    "anmeldung.knopf": ("Verbinden", "Connect"),
    "anmeldung.falsch": ("Der Code stimmt nicht oder ist abgelaufen.", "The code is wrong or has expired."),
    "anmeldung.bremse": ("Zu viele Versuche. Bitte warte eine Minute.", "Too many attempts. Please wait a minute."),
    "anmeldung.ungueltig": ("Diese Anfrage ist ungültig. Beginne in Claude von vorn.",
                            "This request is invalid. Start again in Claude."),
}


APP_CLAUDE = {  # Wortlaut aus der Spec „Claude verbinden“ (#78), Tabelle „Texte“, Teil B (App)
    "app.claude.anmelden.titel": ('Anmelden statt Adresse', 'Sign in instead of an address'),
    "app.claude.anmelden.text": ('Erzeuge einen Code und gib ihn in Claude beim Anmelden ein. Er gilt 10 Minuten und nur einmal.', 'Create a code and enter it in Claude when signing in. It is valid for 10 minutes and only once.'),
    "app.claude.code.neu": ('Code erzeugen', 'Create code'),
    "app.claude.code.gueltig": ('Dein Code: {code}. Gültig bis {uhrzeit}.', 'Your code: {code}. Valid until {uhrzeit}.'),
    "app.claude.liste.titel": ('Verbundene Claude-Apps', 'Connected Claude apps'),
    "app.claude.liste.leer": ('Noch keine Anmeldung.', 'No sign-in yet.'),
    "app.claude.liste.seit": ('verbunden seit {datum}', 'connected since {datum}'),
    "app.claude.liste.zuletzt": ('zuletzt benutzt {datum}', 'last used {datum}'),
    "app.claude.liste.nie": ('noch nie benutzt', 'never used'),
    "app.claude.adresse.name": ('Über Adresse', 'Via address'),
    "app.claude.trennen": ('Trennen', 'Disconnect'),
    "app.claude.trennen.frage": ('Verbindung trennen?', 'Disconnect?'),
    "app.claude.trennen.text": ('Über diese Verbindung hat Claude danach keinen Zugang mehr zu deinen Events. Du kannst jederzeit neu verbinden.', 'Through this connection, Claude will no longer have access to your events. You can connect again at any time.'),
    "app.claude.trennen.adresse": ('Die bisherige Adresse funktioniert danach nicht mehr. Du bekommst eine neue. Dein Kalender-Abo bleibt unverändert.', 'The current address stops working. You get a new one. Your calendar subscription stays as it is.'),
    "app.claude.getrennt": ('Verbindung getrennt.', 'Disconnected.'),
}
NOTIZ_ANMELDUNG = {  # Änderungsnotiz zu Teil B, Wortlaut aus der Spec
    "de": ("Du kannst Claude jetzt über eine Anmeldung verbinden und die Verbindung in der App trennen.",
           "Unter „Mit Claude verbinden“ erzeugst du einen Code, siehst alle Verbindungen und trennst sie mit einem Tipp."),
    "en": ("You can now connect Claude through a sign-in and disconnect it in the app.",
           "Under “Connect with Claude” you create a code, see all connections and disconnect them with one tap."),
}


def test_texte_zur_claude_anmeldung_in_beiden_katalogen():
    for schluessel, (de, en) in {**ANMELDESEITE, **APP_CLAUDE}.items():
        assert texte.KATALOGE["de"].get(schluessel) == de, schluessel
        assert texte.KATALOGE["en"].get(schluessel) == en, schluessel
    neu = {s for k in texte.KATALOGE.values() for s in k if s.startswith("anmeldung.")}
    assert neu == set(ANMELDESEITE)
    # Die Anmeldeseite trägt ihren Text nur aus dem Katalog, nie im Code.
    quelle = (Path(__file__).parent.parent / "paula" / "dienst.py").read_text(encoding="utf-8")
    for de, en in ANMELDESEITE.values():
        if de != "Code":
            assert de not in quelle and en not in quelle
    # Die App-Texte (Teil B) stehen nur im Katalog, nicht in der App selbst. Als „im Code“ gilt ein Text nur als ganzer
    # Textinhalt: in Anführungszeichen ('X', "X", `X`) oder als Inhalt eines Elements (>X<). Kennungen wie
    # „frageTrennen“ enthalten das Wort, sind aber kein sichtbarer Text.
    app = (Path(__file__).parent.parent / "paula" / "web" / "app.js").read_text(encoding="utf-8")
    for de, en in APP_CLAUDE.values():
        for text in (de, en):
            for auf, zu in (("'", "'"), ('"', '"'), ("`", "`"), (">", "<")):
                assert auf + text + zu not in app, text
    # Die Änderungsnotiz zu Teil B steht in beiden Katalogen unter derselben Nummer.
    nummern = {}
    for sprache, (satz, punkt) in NOTIZ_ANMELDUNG.items():
        k = texte.KATALOGE[sprache]
        nummern[sprache] = {s.split(".")[2] for s, wert in k.items()
                            if re.fullmatch(r"app\.notiz\.\d+\.satz", s) and wert == satz
                            and k.get(s.replace(".satz", ".punkt.1")) == punkt}
    assert nummern["de"] and nummern["de"] == nummern["en"], nummern
