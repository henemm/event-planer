import json
import re
from pathlib import Path

import pytest

from paula import texte
from paula.dienst import app_bauen
from paula.einstellungen import Einstellungen

BETREIBER = {"Authorization": "Bearer betreiber-geheim"}


@pytest.fixture
async def dienst(aiohttp_client, planer):
    einstellungen = Einstellungen(daten=":memory:", adresse="https://paula.example", betreiber_schluessel="betreiber-geheim")
    return await aiohttp_client(app_bauen(einstellungen, planer))


@pytest.fixture
async def fest(dienst):
    """Beispiel-Event über die Schnittstelle angelegt: (Client, Pfad des Events, Stand)."""
    antwort = await dienst.post("/api/betreiber/events", headers=BETREIBER, json={
        "titel": "Weihnachten bei Ida", "erster_tag": "2026-12-23", "letzter_tag": "2026-12-27", "personen": ["Ida", "Karl"]})
    assert antwort.status == 201
    pfad = "/api/e/" + (await antwort.json())["event"]["schluessel"]
    return dienst, pfad, await (await dienst.get(pfad)).json()


async def test_gesundheit(dienst):
    antwort = await (await dienst.get("/api/gesundheit")).json()
    assert antwort["ok"] is True and isinstance(antwort["version"], str) and isinstance(antwort["kennung"], str)


def test_versionswort_fest_und_merkbar():
    from paula import versionswort

    assert versionswort.name("28cc043") == versionswort.name("28cc043") != versionswort.name("ad989a2")
    vorn, hinten = versionswort.name("28cc043").split("-")
    assert vorn in versionswort.TIERE_PFLANZEN and hinten in versionswort.DINGE
    assert versionswort.name("kein-hex") == ""
    assert len(set(versionswort.TIERE_PFLANZEN)) == len(versionswort.TIERE_PFLANZEN) and len(set(versionswort.DINGE)) == len(versionswort.DINGE)


async def test_betreiber_braucht_den_schluessel(dienst, aiohttp_client, planer):
    for kopf in ({}, {"Authorization": "Bearer falsch"}, {"Authorization": "betreiber-geheim"}):
        antwort = await dienst.get("/api/betreiber/events", headers=kopf)
        assert antwort.status == 403 and (await antwort.json())["fehler"] == "kein_zugang"
    # Ohne eingestellten Schlüssel bleibt die Betreiber-Schnittstelle ganz zu.
    offen = await aiohttp_client(app_bauen(Einstellungen(daten=":memory:"), planer))
    assert (await offen.get("/api/betreiber/events", headers={"Authorization": "Bearer "})).status == 403


async def test_betreiber_verwaltet_events(fest):
    dienst, pfad, stand = fest
    nummer = stand["event"]["id"]
    events = (await (await dienst.get("/api/betreiber/events", headers=BETREIBER)).json())["events"]
    assert [e["titel"] for e in events] == ["Weihnachten bei Ida"]
    antwort = await dienst.patch(f"/api/betreiber/events/{nummer}", headers=BETREIBER, json={"titel": "Weihnachten"})
    assert (await antwort.json())["event"]["titel"] == "Weihnachten"
    assert (await dienst.patch(f"/api/betreiber/events/{nummer}", json={"titel": "Fremd"})).status == 403
    assert (await dienst.delete(f"/api/betreiber/events/{nummer}", headers=BETREIBER)).status == 200
    assert (await dienst.get(pfad)).status == 404


async def test_stand_und_abfrage_seit(fest):
    dienst, pfad, stand = fest
    assert [p["name"] for p in stand["personen"]] == ["Ida", "Karl"]
    assert len(stand["arten"]) == 4 and stand["felder"] == [] and stand["eintraege"] == []
    assert (await dienst.get(pfad, params={"seit": stand["stand"]})).status == 304
    neu = await (await dienst.post(pfad + "/eintraege", json={"titel": "Kaffee", "tag": "2026-12-24"})).json()
    assert neu["stand"] == stand["stand"] + 1
    antwort = await dienst.get(pfad, params={"seit": stand["stand"]})
    assert antwort.status == 200 and (await antwort.json())["eintraege"] == [neu["eintrag"]]
    assert (await dienst.get("/api/e/gibt-es-nicht")).status == 404


async def test_eintrag_ueber_die_schnittstelle(fest):
    dienst, pfad, stand = fest
    ida = stand["personen"][0]["id"]
    antwort = await dienst.post(pfad + "/eintraege", json={"titel": "Einkauf", "tag": "2026-12-23", "zustaendig": [ida], "unterpunkte": ["Butter"]})
    assert antwort.status == 201
    eintrag = (await antwort.json())["eintrag"]
    ziel = f"{pfad}/eintraege/{eintrag['id']}"
    assert (await (await dienst.patch(ziel, json={"erledigt": True})).json())["eintrag"]["erledigt"] is True
    assert (await (await dienst.patch(ziel, json={"tag": "2026-12-25"})).json())["eintrag"]["tag"] == "2026-12-25"
    punkt = eintrag["unterpunkte"][0]["id"]
    gehakt = await (await dienst.patch(f"{ziel}/unterpunkte/{punkt}", json={"erledigt": True})).json()
    assert gehakt["eintrag"]["unterpunkte"][0]["erledigt"] is True
    assert (await dienst.patch(f"{pfad}/eintraege/abc", json={})).status == 404
    geloescht = await dienst.delete(ziel)
    assert geloescht.status == 200 and "stand" in await geloescht.json()
    assert (await dienst.delete(ziel)).status == 404


async def test_schnelleingabe_kennt_die_handelnde_person(fest):
    dienst, pfad, stand = fest
    karl = stand["personen"][1]["id"]
    antwort = await dienst.post(pfad + "/eintraege/schnell", headers={"X-Paula-Person": str(karl)}, json={"tag": "2026-12-24", "text": "15:00 Kaffee"})
    eintrag = (await antwort.json())["eintrag"]
    assert antwort.status == 201
    assert (eintrag["titel"], eintrag["zeit"]["beginn"], eintrag["zustaendig"]) == ("Kaffee", "15:00", [karl])
    # Eine unbekannte Person ist kein Fehler: der Eintrag entsteht ohne Zuständige.
    antwort = await dienst.post(pfad + "/eintraege/schnell", headers={"X-Paula-Person": "999"}, json={"tag": None, "text": "Baum"})
    assert (await antwort.json())["eintrag"]["zustaendig"] == []


async def test_personen_arten_und_felder(fest):
    dienst, pfad, stand = fest
    person = (await (await dienst.post(pfad + "/personen", json={"name": "Tom"})).json())["person"]
    assert (await (await dienst.patch(f"{pfad}/personen/{person['id']}", json={"sprache": "en"})).json())["person"]["sprache"] == "en"
    art = (await (await dienst.post(pfad + "/arten", json={"bezeichnung": "Deko", "emoji": "🕯️"})).json())["art"]
    assert (await (await dienst.patch(f"{pfad}/arten/{art['id']}", json={"im_kalender": False})).json())["art"]["im_kalender"] is False
    feld = (await (await dienst.post(pfad + "/felder", json={"bezeichnung": "Kosten", "auf_karte": True})).json())["feld"]
    assert (await (await dienst.patch(f"{pfad}/felder/{feld['id']}", json={"bezeichnung": "Preis"})).json())["feld"]["bezeichnung"] == "Preis"
    neu = await (await dienst.get(pfad)).json()
    assert (len(neu["personen"]), len(neu["arten"]), len(neu["felder"])) == (3, 5, 1)
    for ziel in (f"{pfad}/personen/{person['id']}", f"{pfad}/arten/{art['id']}", f"{pfad}/felder/{feld['id']}"):
        assert (await dienst.delete(ziel)).status == 200
    assert (await (await dienst.get(pfad)).json())["stand"] == neu["stand"] + 3


async def test_art_der_schnelleingabe_ueber_die_schnittstelle(fest):
    dienst, pfad, plan = fest
    essen = plan["arten"][1]["id"]
    antwort = await dienst.patch(pfad, json={"schnell_art": essen})
    assert antwort.status == 200
    inhalt = await antwort.json()
    assert inhalt["event"]["schnell_art"] == essen and inhalt["stand"] == plan["stand"] + 1
    antwort = await dienst.patch(pfad, json={"schnell_art": 99999})
    assert antwort.status == 400 and (await antwort.json())["fehler"] == "art_unbekannt"
    assert (await dienst.patch(pfad, json={"titel": "Anders"})).status == 400  # Titel und Zeitraum ändert nur der Betreiber


async def test_adressen_einer_person(fest):
    dienst, pfad, stand = fest
    ida, karl = [await (await dienst.get(f"{pfad}/personen/{p['id']}/adressen")).json() for p in stand["personen"]]
    assert ida["konnektor"].startswith("https://paula.example/mcp/")
    assert ida["kalender_alles"].endswith("/alles.ics") and ida["kalender_meins"].endswith("/meins.ics")
    assert ida["konnektor"] != karl["konnektor"]
    assert (await dienst.get(f"{pfad}/personen/999/adressen")).status == 404


async def test_fehlermeldung_in_der_sprache_der_person(fest):
    dienst, pfad, stand = fest
    ida = stand["personen"][0]["id"]
    deutsch = await dienst.post(pfad + "/eintraege", json={"titel": ""})
    assert deutsch.status == 400
    assert await deutsch.json() == {"fehler": "titel", "meldung": "Bitte einen Titel angeben."}
    englisch = await dienst.post(pfad + "/eintraege", json={"titel": ""}, headers={"Accept-Language": "en-GB"})
    assert (await englisch.json())["meldung"] == "Please enter a title."
    # Die gewählte Sprache der Person geht vor der Sprache des Geräts.
    await dienst.patch(f"{pfad}/personen/{ida}", json={"sprache": "en"})
    gewaehlt = await dienst.post(pfad + "/eintraege", json={"titel": ""}, headers={"X-Paula-Person": str(ida), "Accept-Language": "de"})
    assert (await gewaehlt.json())["meldung"] == "Please enter a title."
    kaputt = await dienst.post(pfad + "/eintraege", data="kein json", headers={"Content-Type": "application/json"})
    assert kaputt.status == 400 and (await kaputt.json())["fehler"] == "eingabe"
    liste = await dienst.post(pfad + "/eintraege", json=["Kaffee"])
    assert (await liste.json())["fehler"] == "eingabe"


async def test_web_app_wird_unter_dem_link_des_events_ausgeliefert(fest):
    dienst, pfad, _ = fest
    seite = await dienst.get(pfad.replace("/api/e/", "/e/"))
    assert seite.status == 200 and seite.content_type == "text/html"
    assert "default-src 'self'" in seite.headers["Content-Security-Policy"]
    assert seite.headers["Referrer-Policy"] == "no-referrer"
    html = await seite.text()
    assert "/app/app.js" in html and "/app/app.css" in html
    assert (await dienst.get("/e/gibt-es-nicht")).status == 404
    for datei, art in (("app.js", "javascript"), ("app.css", "text/css"), ("symbol.svg", "image/svg+xml"),
                       ("schriften/figtree-latin-wght-normal.woff2", "font/woff2"),
                       ("schriften/bricolage-grotesque-latin-wght-normal.woff2", "font/woff2")):
        antwort = await dienst.get("/app/" + datei)
        assert antwort.status == 200 and art in antwort.content_type, datei
        assert antwort.headers["Cache-Control"] == "no-cache"
    for fremd in ("/app/../dienst.py", "/app/%2e%2e/dienst.py", "/app/schriften", "/app/sw.js.map"):
        assert (await dienst.get(fremd)).status == 404, fremd


async def test_texte_der_web_app_je_sprache(dienst):
    de = await (await dienst.get("/api/texte/de")).json()
    en = await (await dienst.get("/api/texte/en")).json()
    assert de["app.wer"] == "Wer bist du?" and en["app.wer"] == "Who are you?"
    assert de["tageszeit.abend"] == "abends" and set(de) == set(en)
    assert not any(k.startswith("fehler.") for k in de)
    assert await (await dienst.get("/api/texte/xx")).json() == de


def test_web_app_enthaelt_keine_fremden_adressen_und_nur_bekannte_textschluessel():
    """Die App lädt nichts von fremden Servern, und jeder Textschlüssel im Code steht im Katalog."""
    import re

    from paula import texte
    from paula.dienst import WEB

    js = (WEB / "app.js").read_text(encoding="utf-8")
    for datei in ("app.js", "app.css", "index.html", "sw.js"):
        assert not re.search(r"https?://(?!www\.w3\.org/)", (WEB / datei).read_text(encoding="utf-8")), datei
    schluessel = set(re.findall(r"\bte?\('([a-z0-9_.]+)'", js))
    assert len(schluessel) > 60
    fest = {k for k in schluessel if not k.endswith(".")}
    assert not {k for k in fest if "app." + k not in texte.KATALOGE["de"]}
    # Zusammengesetzte Schlüssel (z. B. 'gruppe.' + Abschnitt) haben wenigstens einen Eintrag im Katalog.
    for anfang in schluessel - fest:
        assert any(k.startswith("app." + anfang) for k in texte.KATALOGE["de"]), anfang


# ---- Events für alle ------------------------------------------------------------------------------------------------

async def test_person_legt_eigenes_event_an_aendert_und_loescht_es(fest):
    dienst, pfad, stand = fest
    ida, karl = ({"X-Paula-Person": str(p["id"])} for p in stand["personen"])
    assert stand["event"]["anleger"] is None
    neu = {"titel": "Sommerfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03"}
    ohne = await dienst.post(pfad + "/events", json=neu)
    assert ohne.status == 400 and (await ohne.json())["fehler"] == "wer_fehlt"
    antwort = await dienst.post(pfad + "/events", headers=ida, json=neu)
    assert antwort.status == 201
    event = (await antwort.json())["event"]
    dort = "/api/e/" + event["schluessel"]
    plan = await (await dienst.get(dort)).json()
    assert [p["name"] for p in plan["personen"]] == ["Ida"] and plan["event"]["anleger"] == event["ich"] == plan["personen"][0]["id"]
    ich = {"X-Paula-Person": str(event["ich"])}
    gast = (await (await dienst.post(dort + "/personen", headers=ich, json={"name": "Karl"})).json())["person"]
    fremd = {"X-Paula-Person": str(gast["id"])}
    # Titel und Zeitraum: nur der Anleger; die Art der Schnelleingabe weiter alle.
    for kopf in (fremd, {}):
        antwort = await dienst.patch(dort, headers=kopf, json={"titel": "Karls Fest"})
        assert antwort.status in (400, 403) and (await antwort.json())["fehler"] in ("nur_anleger", "wer_fehlt")
    verboten = await dienst.patch(dort, headers=fremd, json={"titel": "Karls Fest"})
    assert verboten.status == 403 and (await verboten.json())["meldung"].startswith("Titel und Zeitraum")
    assert (await dienst.patch(dort, headers=fremd, json={"schnell_art": None})).status == 200
    geaendert = await (await dienst.patch(dort, headers=ich, json={"titel": "Gartenfest", "letzter_tag": "2027-07-04"})).json()
    assert geaendert["event"]["titel"] == "Gartenfest" and geaendert["stand"] > plan["stand"]
    assert (await dienst.patch(dort, headers=ich, json={"anleger": gast["id"]})).status == 400
    # Im Event des Betreibers kann niemand aus dem Kreis Titel ändern oder löschen.
    assert (await dienst.patch(pfad, headers=karl, json={"titel": "Meins"})).status == 403
    assert (await dienst.delete(pfad, headers=karl)).status == 403
    assert (await dienst.delete(dort, headers=fremd)).status == 403
    assert (await dienst.delete(dort, headers=ich)).status == 200
    assert (await dienst.get(dort)).status == 404 and (await dienst.get(pfad)).status == 200


# ---- Ohne Netz, installierbar, Erinnerungen (Paket 6) --------------------------------------------------------------

async def test_helfer_und_vorrat_fuer_ohne_netz(fest):
    """Der Service Worker liegt ganz oben, und alles, was er bevorratet, liefert der Dienst auch aus."""
    import re

    dienst, _, _ = fest
    helfer = await dienst.get("/sw.js")
    assert helfer.status == 200 and "javascript" in helfer.content_type and helfer.headers["Cache-Control"] == "no-cache"
    dateien = re.findall(r"'(/(?:app|api)/[^']+[^/'])'", await helfer.text())
    assert "/app/index.html" in dateien and "/app/app.js" in dateien and "/api/texte/en" in dateien and len(dateien) >= 11
    for datei in dateien:
        assert (await dienst.get(datei)).status == 200, datei
    geruest = await dienst.get("/app/index.html")  # dieselbe Seite wie unter dem Link, mit denselben strengen Köpfen
    assert "default-src 'self'" in geruest.headers["Content-Security-Policy"] and geruest.headers["Referrer-Policy"] == "no-referrer"
    # Jede Schrift der App ist im Vorrat.
    from paula.dienst import WEB
    assert {"/app/schriften/" + d.name for d in (WEB / "schriften").glob("*.woff2")} <= set(dateien)


async def test_installierbare_app_startet_im_event(fest):
    dienst, pfad, _ = fest
    seite = pfad.replace("/api/e/", "/e/")
    assert 'rel="manifest" href="?manifest"' in await (await dienst.get(seite)).text()
    antwort = await dienst.get(seite + "?manifest")
    assert antwort.status == 200 and antwort.content_type == "application/manifest+json"
    m = await antwort.json(content_type=None)
    # AC-1 (Issue #59): Name und Kennung gehören zum Event; der Bereich bleibt die ganze App.
    assert (m["start_url"], m["scope"], m["id"], m["display"]) == (seite, "/", seite, "standalone")
    assert (m["name"], m["short_name"]) == ("Weihnachten bei Ida", "Weihnachten bei Ida")
    zwecke = set()
    for symbol in m["icons"]:
        bild = await dienst.get(symbol["src"])
        assert bild.status == 200 and bild.content_type == "image/png", symbol
        zwecke.add(symbol["purpose"])
    assert zwecke == {"any", "maskable"}
    assert (await dienst.get("/app/symbol-apple-180.png")).status == 200
    assert (await dienst.get("/e/gibt-es-nicht?manifest")).status == 404


async def manifest_von(dienst, titel):
    """Legt ein Event mit diesem Titel an: (Event, Seite des Events, Manifest)."""
    antwort = await dienst.post("/api/betreiber/events", headers=BETREIBER, json={
        "titel": titel, "erster_tag": "2026-12-23", "letzter_tag": "2026-12-27", "personen": ["Ida", "Karl"]})
    assert antwort.status == 201, await antwort.text()
    event = (await antwort.json())["event"]
    seite = "/e/" + event["schluessel"]
    return event, seite, await (await dienst.get(seite + "?manifest")).json(content_type=None)


async def test_manifest_traegt_namen_und_kennung_je_event(dienst):
    # AC-1 (Issue #59): GIVEN zwei Events / WHEN beide Manifeste abgerufen werden / THEN heißt jede App wie ihr Event,
    # mit eigener Kennung und eigenem Start, aber gemeinsamem Bereich „/“ (sonst verließe der Eventwechsel die App).
    _, seite_a, a = await manifest_von(dienst, "Weihnachtstage")
    _, seite_b, b = await manifest_von(dienst, "Gartenfest")
    for m, seite, titel in ((a, seite_a, "Weihnachtstage"), (b, seite_b, "Gartenfest")):
        assert (m["name"], m["short_name"]) == (titel, titel)
        assert (m["id"], m["start_url"], m["scope"], m["display"]) == (seite, seite, "/", "standalone")
    assert a["id"] != b["id"]


async def test_manifest_folgt_der_umbenennung(dienst):
    # AC-2 (Issue #59): GIVEN ein Event hat sein Manifest geliefert / WHEN es umbenannt wird / THEN trägt das nächste
    # Manifest den neuen Titel, bei gleicher Kennung, und kein Zwischenspeicher hält das alte fest.
    event, seite, vorher = await manifest_von(dienst, "Weihnachtstage")
    assert vorher["short_name"] == "Weihnachtstage"
    antwort = await dienst.patch(f"/api/betreiber/events/{event['id']}", headers=BETREIBER, json={"titel": "Winterfest"})
    assert antwort.status == 200
    antwort = await dienst.get(seite + "?manifest")
    nachher = await antwort.json(content_type=None)
    assert (nachher["name"], nachher["short_name"], nachher["id"]) == ("Winterfest", "Winterfest", vorher["id"])
    assert antwort.headers["Cache-Control"] == "no-cache"


async def test_manifest_mit_sonderzeichen_im_titel(dienst):
    # AC-3 (Issue #59): Anführungszeichen, Umlaute und Emoji stehen unverfälscht und ungekürzt im Manifest.
    for titel in ("Omas „Runder“ 70.: Fête & 🎉", 'Das "große" <Fest> \\ Übermut'):
        _, _, m = await manifest_von(dienst, titel)
        assert (m["name"], m["short_name"]) == (titel, titel)


GERAET = {"endpunkt": "https://fcm.googleapis.com/fcm/send/erfunden-1", "auth": "BTBZMqHH6r4Tts7J_aSIgg", "zeitzone": "Europe/Berlin",
          "p256dh": "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"}  # Beispiel aus RFC 8291


async def test_geraet_fuer_erinnerungen_an_und_abmelden(fest, planer):
    dienst, pfad, plan = fest
    ida, karl = ({"X-Paula-Person": str(p["id"])} for p in plan["personen"])
    assert (await dienst.put(pfad + "/geraet", json=GERAET)).status == 400  # ohne Namen geht es nicht
    assert (await dienst.put(pfad + "/geraet", headers=ida, json=GERAET)).status == 200
    assert (await dienst.put(pfad + "/geraet", headers=ida, json=GERAET)).status == 200  # wiederholen schadet nicht
    assert [(g["person"], g["zeitzone"]) for g in planer.geraete()] == [(plan["personen"][0]["id"], "Europe/Berlin")]
    assert (await dienst.put(pfad + "/geraet", headers=karl, json={**GERAET, "zeitzone": "America/New_York"})).status == 200
    assert [(g["person"], g["zeitzone"]) for g in planer.geraete()] == [(plan["personen"][1]["id"], "America/New_York")]  # Namen gewechselt
    for falsch in ({**GERAET, "endpunkt": "https://boese.example/x"}, {**GERAET, "endpunkt": "http://fcm.googleapis.com/x"},
                   {**GERAET, "zeitzone": "Mond/Krater"}, {**GERAET, "p256dh": "AAAA"}, {**GERAET, "auth": "AAAA"}, {"endpunkt": GERAET["endpunkt"]}):
        assert (await dienst.put(pfad + "/geraet", headers=ida, json=falsch)).status == 400, falsch
    assert (await dienst.get(pfad)).status == 200 and (await (await dienst.get(pfad)).json())["stand"] == plan["stand"]  # kein neuer Stand
    assert (await dienst.delete(pfad + "/geraet", json={"endpunkt": GERAET["endpunkt"]})).status == 200
    assert planer.geraete() == []


async def test_oeffentlicher_schluessel_fuer_mitteilungen(dienst, aiohttp_client, planer):
    from paula import push

    assert await (await dienst.get("/api/push")).json() == {"schluessel": None}  # Instanz ohne Erinnerungen
    geheim = push.schluessel_erzeugen()
    mit = await aiohttp_client(app_bauen(Einstellungen(daten=":memory:", push_schluessel=geheim, push_kontakt="mailto:paula@example.org"), planer))
    assert await (await mit.get("/api/push")).json() == {"schluessel": push.oeffentlich(geheim)}


# ---- Emoji: leer oder genau eines (Nachtrag 11) --------------------------------------------------------------------

async def test_emoji_wird_geprueft(fest, planer):
    from paula import texte
    from test_regeln import EMOJI_GUT, EMOJI_SCHLECHT

    dienst, pfad, stand = fest
    meldung = texte.text("de", "fehler.emoji")
    art = stand["arten"][0]["id"]
    # GIVEN ein Event / WHEN ein Eintrag oder eine Art ein regelgerechtes Emoji bekommt / THEN wird es gespeichert.
    for gut in EMOJI_GUT:
        neu = await dienst.post(pfad + "/eintraege", json={"titel": "Kaffee", "tag": "2026-12-24", "emoji": gut})
        assert neu.status == 201 and (await neu.json())["eintrag"]["emoji"] == gut, gut
        geaendert = await dienst.patch(f"{pfad}/arten/{art}", json={"emoji": gut})
        assert geaendert.status == 200 and (await geaendert.json())["art"]["emoji"] == gut, gut
    eintrag = (await neu.json())["eintrag"]["id"]
    # WHEN Text, mehrere Emojis oder Emoji mit Text kommen / THEN lehnt der Dienst mit der Meldung aus dem Katalog ab.
    for schlecht in EMOJI_SCHLECHT:
        for antwort in (
            await dienst.post(pfad + "/eintraege", json={"titel": "Kaffee", "tag": "2026-12-24", "emoji": schlecht}),
            await dienst.patch(f"{pfad}/eintraege/{eintrag}", json={"emoji": schlecht}),
            await dienst.post(pfad + "/arten", json={"bezeichnung": "Deko " + schlecht, "emoji": schlecht}),
            await dienst.patch(f"{pfad}/arten/{art}", json={"emoji": schlecht}),
        ):
            assert antwort.status == 400, schlecht
            assert (await antwort.json()) == {"fehler": "emoji", "meldung": meldung}, schlecht
    # GIVEN ein alter Wert, der der Regel nicht genügt / WHEN anderes geändert wird (die App schickt das Emoji
    # unverändert mit) / THEN bleibt er erhalten.
    planer.db.execute("UPDATE eintraege SET emoji = 'ok' WHERE id = ?", (eintrag,))
    planer.db.execute("UPDATE arten SET emoji = 'ab' WHERE id = ?", (art,))
    for daten in ({"titel": "Tee"}, {"titel": "Tee mit Milch", "emoji": "ok"}):
        antwort = await dienst.patch(f"{pfad}/eintraege/{eintrag}", json=daten)
        assert antwort.status == 200 and (await antwort.json())["eintrag"]["emoji"] == "ok", daten
    antwort = await dienst.patch(f"{pfad}/arten/{art}", json={"bezeichnung": "Programmpunkt", "emoji": "ab"})
    assert antwort.status == 200 and (await antwort.json())["art"]["emoji"] == "ab"


# ---- Personen-Kreise und Änderungsverlauf (#10, #11) ----------------------------------------------------------------

ZEIT = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ"  # Weltzeit, wie der Speicher sie schreibt


async def test_person_liefert_farbe_und_emoji_und_nimmt_keine_farbe_an(fest):
    # AC-04: GIVEN ein Event / WHEN Personen gelesen oder angelegt werden / THEN tragen sie Farbe und Emoji;
    # `farbe`, `erstellt` und `zuletzt` als Eingabe lehnt der Dienst ab.
    dienst, pfad, stand = fest
    assert [(p["name"], p["farbe"], p["emoji"]) for p in stand["personen"]] == [("Ida", 0, ""), ("Karl", 1, "")]
    tom = (await (await dienst.post(pfad + "/personen", json={"name": "Tom"})).json())["person"]
    assert set(tom) == {"id", "name", "sprache", "erinnerung_eintrag", "erinnerung_frist", "farbe", "emoji"}
    assert (tom["farbe"], tom["emoji"]) == (2, "")
    for feld, wert in (("farbe", 5), ("erstellt", "2026-12-06T10:00:00Z"), ("zuletzt", None)):
        for antwort in (await dienst.patch(f"{pfad}/personen/{tom['id']}", json={feld: wert}),
                        await dienst.post(pfad + "/personen", json={"name": "Lea", feld: wert})):
            assert antwort.status == 400 and (await antwort.json())["fehler"] == "eingabe", feld
    plan = await (await dienst.get(pfad)).json()
    assert [(p["name"], p["farbe"]) for p in plan["personen"]] == [("Ida", 0), ("Karl", 1), ("Tom", 2)]


async def test_emoji_der_person_ueber_die_schnittstelle(fest, planer):
    # AC-08, AC-10: leer oder genau ein Emoji; der Plan liefert es an der Person.
    from paula import texte
    from test_regeln import EMOJI_GUT, EMOJI_SCHLECHT

    dienst, pfad, stand = fest
    ida = stand["personen"][0]["id"]
    ziel = f"{pfad}/personen/{ida}"
    for gut in EMOJI_GUT:
        antwort = await dienst.patch(ziel, json={"emoji": gut})
        assert antwort.status == 200 and (await antwort.json())["person"]["emoji"] == gut, gut
    assert (await (await dienst.patch(ziel, json={"emoji": "🦊"})).json())["person"]["emoji"] == "🦊"
    neu = await dienst.post(pfad + "/personen", json={"name": "Tom", "emoji": "🐻"})
    assert neu.status == 201 and (await neu.json())["person"]["emoji"] == "🐻"
    plan = await (await dienst.get(pfad)).json()
    assert [(p["name"], p["emoji"]) for p in plan["personen"]] == [("Ida", "🦊"), ("Karl", ""), ("Tom", "🐻")]
    # WHEN Text, zwei Emoji oder Emoji mit Text kommen / THEN lehnt der Dienst mit der Meldung aus dem Katalog ab.
    meldung = texte.text("de", "fehler.emoji")
    for schlecht in EMOJI_SCHLECHT:
        for antwort in (await dienst.patch(ziel, json={"emoji": schlecht}),
                        await dienst.post(pfad + "/personen", json={"name": "Lea", "emoji": schlecht})):
            assert antwort.status == 400 and (await antwort.json()) == {"fehler": "emoji", "meldung": meldung}, schlecht
    plan = await (await dienst.get(pfad)).json()
    assert [(p["name"], p["emoji"]) for p in plan["personen"]] == [("Ida", "🦊"), ("Karl", ""), ("Tom", "🐻")]
    # „Kein Emoji“: leeren, die Farbe bleibt.
    geleert = (await (await dienst.patch(ziel, json={"emoji": ""})).json())["person"]
    assert (geleert["emoji"], geleert["farbe"]) == ("", 0)
    # GIVEN ein alter Wert, der der Regel nicht genügt / WHEN nur der Name geändert wird / THEN bleibt er stehen.
    planer.db.execute("UPDATE personen SET emoji = 'ab' WHERE id = ?", (ida,))
    for daten in ({"name": "Ida M."}, {"name": "Ida", "emoji": "ab"}):
        antwort = await dienst.patch(ziel, json=daten)
        assert antwort.status == 200 and (await antwort.json())["person"]["emoji"] == "ab", daten


async def test_aenderung_ueber_die_app_traegt_person_und_quelle(fest):
    # AC-18, Test 2 der Spec: Der Kopf `X-Paula-Person` sagt, wer ändert; die Quelle ist die App.
    import re

    dienst, pfad, stand = fest
    ida, karl = (p["id"] for p in stand["personen"])
    antwort = await dienst.post(pfad + "/eintraege", headers={"X-Paula-Person": str(karl)}, json={"titel": "Kaffee", "tag": "2026-12-24"})
    eintrag = (await antwort.json())["eintrag"]
    ziel = f"{pfad}/eintraege/{eintrag['id']}"
    assert re.fullmatch(ZEIT, eintrag["erstellt"])
    zuletzt = eintrag["zuletzt"]
    assert {**zuletzt, "am": None} == {"art": "angelegt", "person": karl, "name": "Karl", "quelle": "app", "am": None}
    assert re.fullmatch(ZEIT, zuletzt["am"])
    # WHEN Ida den Titel ändert / THEN steht im Verlauf genau eine Änderung mit Ida, Quelle `app` und Titel alt → neu.
    geaendert = (await (await dienst.patch(ziel, headers={"X-Paula-Person": str(ida)}, json={"titel": "Tee"})).json())["eintrag"]
    assert {**geaendert["zuletzt"], "am": None} == {"art": "geaendert", "person": ida, "name": "Ida", "quelle": "app", "am": None}
    verlauf = await (await dienst.get(ziel + "/verlauf")).json()
    assert [(a["art"], a["person"], a["name"], a["quelle"]) for a in verlauf["aenderungen"]] == [
        ("geaendert", ida, "Ida", "app"), ("angelegt", karl, "Karl", "app")]
    assert verlauf["aenderungen"][0]["angaben"] == [{"feld": "titel", "alt": "Kaffee", "neu": "Tee"}]
    assert verlauf["aenderungen"][1]["angaben"] == []
    # Ohne Kopf bleibt die Änderung ohne Namen.
    ohne = (await (await dienst.patch(ziel, json={"ort": "Küche"})).json())["eintrag"]
    assert {**ohne["zuletzt"], "am": None} == {"art": "geaendert", "person": None, "name": None, "quelle": "app", "am": None}
    # Eine unbekannte Person und eine aus einem anderen Event lassen sich nicht eintragen: die Änderung gilt, ohne Namen.
    anderes = await dienst.post("/api/betreiber/events", headers=BETREIBER, json={
        "titel": "Sommerfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Lea"]})
    dort = "/api/e/" + (await anderes.json())["event"]["schluessel"]
    lea = (await (await dienst.get(dort)).json())["personen"][0]["id"]
    for kopf, ort in (("999", "Wohnzimmer"), (str(lea), "Garten")):
        antwort = await dienst.patch(ziel, headers={"X-Paula-Person": kopf}, json={"ort": ort})
        assert antwort.status == 200, kopf
        assert ((await antwort.json())["eintrag"]["zuletzt"]["person"], (await antwort.json())["eintrag"]["zuletzt"]["name"]) == (None, None), kopf
    verlauf = await (await dienst.get(ziel + "/verlauf")).json()
    assert [(a["person"], a["name"]) for a in verlauf["aenderungen"]] == [(None, None)] * 3 + [(ida, "Ida"), (karl, "Karl")]
    assert all(a["quelle"] == "app" for a in verlauf["aenderungen"])


async def test_plan_liefert_je_eintrag_nur_die_letzte_aenderung(fest):
    # AC-31: Der Plan nennt `erstellt` und `zuletzt`; die Liste der Änderungen kommt erst über die Verlauf-Adresse.
    dienst, pfad, stand = fest
    ida = {"X-Paula-Person": str(stand["personen"][0]["id"])}
    neu = (await (await dienst.post(pfad + "/eintraege", headers=ida, json={"titel": "Baum", "tag": "2026-12-23"})).json())["eintrag"]
    await dienst.patch(f"{pfad}/eintraege/{neu['id']}", headers=ida, json={"titel": "Baum holen"})
    (eintrag,) = (await (await dienst.get(pfad)).json())["eintraege"]
    assert {"erstellt", "zuletzt"} <= set(eintrag) and not {"aenderungen", "verlauf", "angaben"} & set(eintrag)
    assert set(eintrag["zuletzt"]) == {"art", "person", "name", "quelle", "am"}
    assert (eintrag["zuletzt"]["art"], eintrag["zuletzt"]["name"]) == ("geaendert", "Ida")


async def test_verlauf_adresse(fest):
    # AC-34: GIVEN ein Eintrag mit Änderungen / WHEN der Verlauf geholt wird / THEN kommen `erstellt` und die
    # Änderungen, neueste zuerst; Unbekanntes ist 404, und das Lesen ändert nichts.
    import re

    dienst, pfad, stand = fest
    ida = {"X-Paula-Person": str(stand["personen"][0]["id"])}
    eintrag = (await (await dienst.post(pfad + "/eintraege", headers=ida, json={"titel": "Kaffee", "tag": "2026-12-24"})).json())["eintrag"]
    ziel = f"{pfad}/eintraege/{eintrag['id']}"
    await dienst.patch(ziel, headers=ida, json={"titel": "Tee"})
    await dienst.patch(ziel, headers=ida, json={"erledigt": True})
    vorher = (await (await dienst.get(pfad)).json())["stand"]
    antwort = await dienst.get(ziel + "/verlauf")
    assert antwort.status == 200
    verlauf = await antwort.json()
    assert set(verlauf) == {"erstellt", "aenderungen"} and verlauf["erstellt"] == eintrag["erstellt"]
    assert [a["art"] for a in verlauf["aenderungen"]] == ["geaendert", "geaendert", "angelegt"]
    assert [a["angaben"] for a in verlauf["aenderungen"]] == [
        [{"feld": "erledigt", "neu": True}], [{"feld": "titel", "alt": "Kaffee", "neu": "Tee"}], []]
    for zeile in verlauf["aenderungen"]:
        assert set(zeile) == {"art", "person", "name", "quelle", "am", "angaben"} and re.fullmatch(ZEIT, zeile["am"])
    # Unbekannter Eintrag und fremdes Event: der übliche Fehler.
    anderes = await dienst.post("/api/betreiber/events", headers=BETREIBER, json={
        "titel": "Sommerfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Lea"]})
    dort = "/api/e/" + (await anderes.json())["event"]["schluessel"]
    for fremd in (f"{pfad}/eintraege/99999/verlauf", f"{pfad}/eintraege/abc/verlauf", f"{dort}/eintraege/{eintrag['id']}/verlauf",
                  f"/api/e/gibt-es-nicht/eintraege/{eintrag['id']}/verlauf"):
        antwort = await dienst.get(fremd)
        assert antwort.status == 404 and (await antwort.json())["fehler"] == "unbekannt", fremd
    # Die Adresse ändert nichts: derselbe Stand, und die Abfrage „seit“ meldet weiter „nichts Neues“.
    assert (await (await dienst.get(pfad)).json())["stand"] == vorher
    assert (await dienst.get(pfad, params={"seit": vorher})).status == 304
    assert (await dienst.post(ziel + "/verlauf", json={})).status == 405


async def test_unterpunkt_und_schnelleingabe_nennen_die_person_im_verlauf(fest):
    # AC-18: Auch der Haken an einem Unterpunkt und die Schnelleingabe tragen die Person aus dem Kopf und die Quelle `app`.
    dienst, pfad, stand = fest
    ida, karl = (p["id"] for p in stand["personen"])
    schnell = (await (await dienst.post(pfad + "/eintraege/schnell", headers={"X-Paula-Person": str(karl)},
                                        json={"tag": "2026-12-24", "text": "15:00 Kaffee"})).json())["eintrag"]
    assert (schnell["zuletzt"]["art"], schnell["zuletzt"]["person"], schnell["zuletzt"]["quelle"]) == ("angelegt", karl, "app")
    verlauf = await (await dienst.get(f"{pfad}/eintraege/{schnell['id']}/verlauf")).json()
    assert [(a["art"], a["name"], a["quelle"], a["angaben"]) for a in verlauf["aenderungen"]] == [("angelegt", "Karl", "app", [])]
    einkauf = (await (await dienst.post(pfad + "/eintraege", json={"titel": "Einkauf", "tag": "2026-12-23", "unterpunkte": ["Butter"]})).json())["eintrag"]
    ziel = f"{pfad}/eintraege/{einkauf['id']}"
    gehakt = await dienst.patch(f"{ziel}/unterpunkte/{einkauf['unterpunkte'][0]['id']}", headers={"X-Paula-Person": str(ida)}, json={"erledigt": True})
    assert (await gehakt.json())["eintrag"]["zuletzt"]["name"] == "Ida"
    verlauf = await (await dienst.get(ziel + "/verlauf")).json()
    assert [(a["art"], a["person"], a["name"], a["quelle"]) for a in verlauf["aenderungen"]] == [
        ("geaendert", ida, "Ida", "app"), ("angelegt", None, None, "app")]
    assert verlauf["aenderungen"][0]["angaben"] == [{"feld": "unterpunkt", "text": "Butter", "neu": True}]


async def test_helfer_traegt_den_stand_der_app(fest, monkeypatch):
    """Issue #21: Eine neue Version ist ein neuer Helfer; gleicher Inhalt gibt denselben Helfer (keine Phantom-Updates)."""
    from paula import dienst
    dienst_, _, _ = fest
    erst = await (await dienst_.get("/sw.js")).text()
    assert "__KENNUNG__" not in erst and "__VERSION__" not in erst
    assert f"const KENNUNG = \"{dienst.STAND_DER_APP}\"" in erst
    assert dienst._stand_der_app() == dienst.STAND_DER_APP  # erneut berechnet: derselbe Stand
    assert await (await dienst_.get("/sw.js")).text() == erst
    monkeypatch.setattr(dienst, "STAND_DER_APP", "anders")
    monkeypatch.setattr(dienst, "VERSION", "Lamm-Lampe · 24.12.2026")
    neu = await (await dienst_.get("/sw.js")).text()
    assert 'const KENNUNG = "anders"' in neu and 'const VERSION = "Lamm-Lampe"' in neu


def test_stand_der_app_folgt_den_dateien(tmp_path, monkeypatch):
    import shutil
    from paula import dienst
    kopie = tmp_path / "web"
    shutil.copytree(dienst.WEB, kopie)
    monkeypatch.setattr(dienst, "WEB", kopie)
    assert dienst._stand_der_app() == dienst.STAND_DER_APP
    (kopie / "app.css").write_text((kopie / "app.css").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert dienst._stand_der_app() != dienst.STAND_DER_APP


# ---- Kalender-Abo: Arten je Person (Issue #22) ---------------------------------------------------------------------

VORGABE = [("Programm", "🎉", True, True), ("Essen", "🍽️", True, True), ("Einkauf", "🛒", False, False), ("Aufgabe", "📌", False, False)]


def _kurz(wahl):
    assert set(wahl) == {"arten", "ohne_art"}
    assert all(set(a) == {"id", "bezeichnung", "emoji", "zeigen", "vorgabe"} for a in wahl["arten"])
    return [(a["bezeichnung"], a["emoji"], a["zeigen"], a["vorgabe"]) for a in wahl["arten"]], wahl["ohne_art"]


def _abweichungen(planer):
    return [tuple(z) for z in planer.db.execute("SELECT person_id, art_id, zeigen FROM kalender_wahl ORDER BY person_id, art_id")]


async def test_kalender_wahl_lesen(fest, planer):
    # AC-16: GIVEN eine Person eines Events / WHEN `GET /api/e/<s>/personen/<nr>/kalender` aufgerufen wird / THEN kommt
    # 200 mit {"arten": […], "ohne_art": …} wie `kalender_wahl`; für eine unbekannte Person oder eine Person eines
    # anderen Events kommt 404; der Aufruf ändert nichts und braucht keinen Kopf `X-Paula-Person`.
    dienst, pfad, stand = fest
    ida, karl = (p["id"] for p in stand["personen"])
    antwort = await dienst.get(f"{pfad}/personen/{ida}/kalender")
    assert antwort.status == 200 and antwort.content_type == "application/json"
    wahl = await antwort.json()
    assert _kurz(wahl) == (VORGABE, False) and [a["id"] for a in wahl["arten"]] == [a["id"] for a in stand["arten"]]
    assert wahl == planer.kalender_wahl(stand["event"]["id"], ida)
    assert await (await dienst.get(f"{pfad}/personen/{karl}/kalender", headers={"X-Paula-Person": str(ida)})).json() == wahl
    anderes = await dienst.post("/api/betreiber/events", headers=BETREIBER, json={
        "titel": "Sommerfest", "erster_tag": "2027-07-01", "letzter_tag": "2027-07-02", "personen": ["Mia"]})
    dort = (await anderes.json())["event"]
    mia = planer.personen(dort["id"])[0]["id"]
    for ziel in (f"{pfad}/personen/999/kalender", f"{pfad}/personen/{mia}/kalender", f"{pfad}/personen/abc/kalender",
                 f"{pfad}/personen/{'9' * 400}/kalender",
                 f"/api/e/{dort['schluessel']}/personen/{ida}/kalender", f"/api/e/gibt-es-nicht/personen/{ida}/kalender"):
        fehlt = await dienst.get(ziel)
        assert fehlt.status == 404 and (await fehlt.json())["fehler"] == "unbekannt", ziel
        assert (await dienst.patch(ziel, json={"ohne_art": True})).status == 404, ziel
    assert (await dienst.get(f"/api/e/{dort['schluessel']}/personen/{mia}/kalender")).status == 200
    assert (await (await dienst.get(pfad)).json())["stand"] == stand["stand"] and _abweichungen(planer) == []
    assert planer.kalender_wahl(dort["id"], mia)["ohne_art"] is False


async def test_kalender_wahl_aendern(fest, planer):
    # AC-17: GIVEN eine Person / WHEN `PATCH` derselben Adresse {"arten": {"<Nummer>": true}} oder {"ohne_art": true}
    # schickt / THEN kommt 200 mit der vollständigen Wahl danach; ein Eingabefehler liefert 400 bzw. 404 mit `fehler`
    # und `meldung` in der Sprache der Person und speichert nichts.
    dienst, pfad, stand = fest
    ida, karl = (p["id"] for p in stand["personen"])
    programm, essen, einkauf, aufgabe = (a["id"] for a in stand["arten"])
    ziel = f"{pfad}/personen/{ida}/kalender"
    antwort = await dienst.patch(ziel, json={"arten": {str(einkauf): True}})
    assert antwort.status == 200
    wahl = await antwort.json()
    assert _kurz(wahl) == ([*VORGABE[:2], ("Einkauf", "🛒", True, False), VORGABE[3]], False)
    assert _kurz(await (await dienst.patch(ziel, json={"ohne_art": True})).json()) == (_kurz(wahl)[0], True)
    beides = await (await dienst.patch(ziel, json={"arten": {str(programm): False, str(einkauf): False}, "ohne_art": False})).json()
    assert _kurz(beides) == ([("Programm", "🎉", False, True), *VORGABE[1:]], False)
    assert await (await dienst.get(ziel)).json() == beides == await (await dienst.patch(ziel, json={})).json()
    assert _abweichungen(planer) == [(ida, programm, 0)]
    assert _kurz(await (await dienst.get(f"{pfad}/personen/{karl}/kalender")).json()) == (VORGABE, False)
    # Fehler: nichts wird gespeichert, auch der gültige Teil nicht.
    anderes = planer.event_anlegen({"titel": "Sommerfest", "erster_tag": "2027-07-01", "letzter_tag": "2027-07-02", "personen": ["Mia"]})
    fremd = planer.arten(anderes["id"])[0]["id"]
    gut = {str(aufgabe): True}
    for daten, status, code in (({"arten": {**gut, str(fremd): True}}, 404, "unbekannt"), ({"arten": {**gut, "99999": True}}, 404, "unbekannt"),
                                ({"arten": {**gut, "Einkauf": True}}, 400, "eingabe"), ({"arten": {**gut, str(essen): "nein"}}, 400, "eingabe"),
                                ({"arten": gut, "ohne_art": "ja"}, 400, "eingabe"), ({"arten": gut, "farbe": 3}, 400, "eingabe"),
                                ({"arten": [aufgabe], "ohne_art": True}, 400, "eingabe")):
        falsch = await dienst.patch(ziel, json=daten)
        assert falsch.status == status, daten
        assert await falsch.json() == {"fehler": code, "meldung": {"eingabe": "Die Angaben konnten nicht gelesen werden.",
                                                                   "unbekannt": "Das gibt es nicht (mehr)."}[code]}, daten
        assert _abweichungen(planer) == [(ida, programm, 0)] and await (await dienst.get(ziel)).json() == beides
    kaputt = await dienst.patch(ziel, data="kein json", headers={"Content-Type": "application/json"})
    assert kaputt.status == 400 and (await kaputt.json())["fehler"] == "eingabe"
    assert (await (await dienst.patch(ziel, json=["Einkauf"])).json())["fehler"] == "eingabe"
    # Die Meldung kommt in der Sprache der Person, um deren Wahl es geht (ohne Kopf `X-Paula-Person`).
    await dienst.patch(f"{pfad}/personen/{karl}", json={"sprache": "en"})
    englisch = await dienst.patch(f"{pfad}/personen/{karl}/kalender", json={"ohne_art": "yes"}, headers={"Accept-Language": "de"})
    assert englisch.status == 400 and await englisch.json() == {"fehler": "eingabe", "meldung": "The data could not be read."}
    assert _kurz(await (await dienst.get(f"{pfad}/personen/{karl}/kalender")).json()) == (VORGABE, False)


async def test_kalender_wahl_aendern_mit_unmoeglicher_nummer_ist_ein_eingabefehler(fest, planer):
    # AC-17 mit AC-07 (Befund F001): GIVEN eine Person / WHEN `PATCH` einen Schlüssel schickt, der keine Nummer einer
    # Art dieses Events ist (auch 5000 Ziffern) / THEN kommt 400 bzw. 404 mit `fehler` und `meldung`, nie 500, und
    # nichts ist gespeichert.
    dienst, pfad, stand = fest
    ida = stand["personen"][0]["id"]
    einkauf, aufgabe = stand["arten"][2]["id"], stand["arten"][3]["id"]
    ziel = f"{pfad}/personen/{ida}/kalender"
    vorher = await (await dienst.get(ziel)).json()
    meldung = {"eingabe": "Die Angaben konnten nicht gelesen werden.", "unbekannt": "Das gibt es nicht (mehr)."}
    for schluessel, status, code in (("9" * 5000, 404, "unbekannt"), ("9" * 4301, 404, "unbekannt"), (str(2 ** 63), 404, "unbekannt"),
                                     ("", 400, "eingabe"), (f"{einkauf}.0", 400, "eingabe"), (f" {einkauf}", 400, "eingabe"),
                                     (f"+{einkauf}", 400, "eingabe"), ("١", 400, "eingabe")):
        antwort = await dienst.patch(ziel, json={"arten": {str(aufgabe): True, schluessel: True}, "ohne_art": True})
        assert antwort.status == status, schluessel[:20]
        assert await antwort.json() == {"fehler": code, "meldung": meldung[code]}, schluessel[:20]
        assert _abweichungen(planer) == [] and await (await dienst.get(ziel)).json() == vorher


async def test_kalender_wahl_laesst_stand_plan_erinnerungen_und_adressen(fest, planer):
    # AC-08, AC-33, AC-37: GIVEN ein Event mit Stand N / WHEN eine Wahl gesetzt oder zurückgenommen wird / THEN
    # antwortet `GET /api/e/<s>?seit=N` mit 304, der Plan (Einträge, `zuletzt`, Erinnerungs-Schalter) ist unverändert,
    # die Wahl taucht im Plan nicht auf, und `GET …/adressen` liefert jedes Mal dieselben Adressen.
    dienst, pfad, stand = fest
    ida, karl = (p["id"] for p in stand["personen"])
    einkauf = stand["arten"][2]["id"]
    kopf = {"X-Paula-Person": str(ida)}
    await dienst.post(pfad + "/eintraege", headers=kopf, json={"titel": "Nüsse kaufen", "tag": "2026-12-23", "art": einkauf, "zustaendig": [ida]})
    await dienst.patch(f"{pfad}/personen/{ida}", json={"erinnerung_frist": False})
    plan = await (await dienst.get(pfad)).json()
    assert plan["eintraege"][0]["zuletzt"]["name"] == "Ida"
    verlauf = await (await dienst.get(f"{pfad}/eintraege/{plan['eintraege'][0]['id']}/verlauf")).json()
    adressen = [await (await dienst.get(f"{pfad}/personen/{p}/adressen")).json() for p in (ida, karl)]
    ziel = f"{pfad}/personen/{ida}/kalender"
    for daten in ({"arten": {str(einkauf): True}}, {"ohne_art": True}, {"arten": {str(einkauf): False}}, {"ohne_art": False},
                  {"arten": {str(einkauf): True}, "ohne_art": True}):
        antwort = await dienst.patch(ziel, json=daten, headers=kopf)
        assert antwort.status == 200 and "stand" not in await antwort.json()
        assert (await dienst.get(pfad, params={"seit": plan["stand"]})).status == 304
        assert await (await dienst.get(pfad)).json() == plan
        assert [await (await dienst.get(f"{pfad}/personen/{p}/adressen")).json() for p in (ida, karl)] == adressen
    assert await (await dienst.get(f"{pfad}/eintraege/{plan['eintraege'][0]['id']}/verlauf")).json() == verlauf
    assert planer.stand_nummer(plan["event"]["id"]) == plan["stand"]
    assert "ohne_art" not in str(plan) and "kalender_wahl" not in str(plan) and "vorgabe" not in str(plan)
    assert set(plan["personen"][0]) == set(stand["personen"][0])
    person = planer.person_lesen(plan["event"]["id"], ida)
    assert (person["erinnerung_eintrag"], person["erinnerung_frist"]) == (True, False) and "kalender_ohne_art" not in person


async def test_kalender_wahl_gleichzeitig_aendert_jede_person_nur_ihre(fest, planer):
    # AC-36: GIVEN Ida und Karl ändern fast gleichzeitig ihre Wahl / WHEN beide `PATCH` ankommen / THEN ändert jeder
    # nur seine eigenen Zeilen und keine Änderung geht verloren.
    import asyncio

    dienst, pfad, stand = fest
    ida, karl = (p["id"] for p in stand["personen"])
    programm, essen, einkauf, aufgabe = (a["id"] for a in stand["arten"])
    auftraege = []
    for runde in range(5):
        an = runde % 2 == 0
        auftraege += [dienst.patch(f"{pfad}/personen/{ida}/kalender", json={"arten": {str(einkauf): an}}),
                      dienst.patch(f"{pfad}/personen/{karl}/kalender", json={"arten": {str(programm): not an}}),
                      dienst.patch(f"{pfad}/personen/{ida}/kalender", json={"ohne_art": an}),
                      dienst.patch(f"{pfad}/personen/{karl}/kalender", json={"arten": {str(aufgabe): an}})]
    antworten = await asyncio.gather(*auftraege)
    assert [a.status for a in antworten] == [200] * 20
    await asyncio.gather(dienst.patch(f"{pfad}/personen/{ida}/kalender", json={"arten": {str(einkauf): True}, "ohne_art": True}),
                         dienst.patch(f"{pfad}/personen/{karl}/kalender", json={"arten": {str(programm): False, str(aufgabe): True}}))
    assert _abweichungen(planer) == sorted([(ida, einkauf, 1), (karl, programm, 0), (karl, aufgabe, 1)])
    assert _kurz(await (await dienst.get(f"{pfad}/personen/{ida}/kalender")).json()) == (
        [*VORGABE[:2], ("Einkauf", "🛒", True, False), VORGABE[3]], True)
    assert _kurz(await (await dienst.get(f"{pfad}/personen/{karl}/kalender")).json()) == (
        [("Programm", "🎉", False, True), VORGABE[1], VORGABE[2], ("Aufgabe", "📌", True, False)], False)


# ---- Änderungsnotizen: jede App-Version hat eine Notiz (Issue #24) -------------------------------------------------

NOTIZEN_STAND = Path(__file__).parent / "notizen_stand.json"


def hoechste_notiz():
    """Die höchste Notiznummer im Textkatalog; ohne Notiz 0."""
    from paula import texte
    return max((int(m.group(1)) for m in (re.match(r"app\.notiz\.(\d+)\.satz$", s) for s in texte.KATALOGE["de"]) if m), default=0)


def notizen_stand_pruefen(eintraege, stand, hoechste):
    """Prüft `tests/notizen_stand.json` („Stand der App“ -> „höchste Notiznummer“, in der Reihenfolge der
    Auslieferungen) gegen den Stand der App und die höchste Notiznummer im Katalog. Gibt die Meldungen zurück; jede
    nennt, welche Notiz zu schreiben und welcher Stand mit welcher Nummer einzutragen ist. Leer heißt: in Ordnung."""
    staende, nummern = list(eintraege), list(eintraege.values())
    if not staende or staende[-1] != stand:
        # Die App hat sich geändert. Ist die Notiz dazu schon geschrieben, fehlt nur der Eintrag.
        n = max(hoechste, (nummern[-1] if nummern and stand not in staende else 0) + 1)
        return [f"Die App hat einen neuen Stand ohne Notiz: Schreibe die Notiz {n} in beide Textkataloge "
                f"(app.notiz.{n}.satz und app.notiz.{n}.punkt.1, einfache Sprache) und trage in tests/notizen_stand.json als "
                f"letzten Eintrag \"{stand}\": {n} ein. Ist der bisher letzte Eintrag noch nicht ausgeliefert, "
                f"ersetze ihn stattdessen durch \"{stand}\": {max(hoechste, 1)}."]
    meldungen = []
    if any(not isinstance(n, int) or isinstance(n, bool) or n < 1 for n in nummern) or any(b <= a for a, b in zip(nummern, nummern[1:])):
        meldungen.append(f"Die Notiznummern in tests/notizen_stand.json steigen nicht streng ({nummern}): Jede Auslieferung "
                         f"braucht eine eigene Notiz. Richtig ist als letzter Eintrag \"{stand}\": {hoechste}.")
    if nummern[-1] != hoechste:
        meldungen.append(f"Der Stand \"{stand}\" steht bei Notiz {nummern[-1]}, die höchste Notiz im Katalog ist {hoechste}: "
                         f"Schreibe die fehlende Notiz oder trage in tests/notizen_stand.json \"{stand}\": {hoechste} ein.")
    return meldungen


def test_jede_app_version_hat_eine_notiz():
    # AC-03: GIVEN tests/notizen_stand.json / WHEN der Stand geprüft wird / THEN ist der letzte Schlüssel der Stand
    # der App, die Nummern steigen streng, und die letzte Nummer ist die höchste Notiznummer im Katalog. Wer die App
    # ändert (Dateien in paula/web/ oder die App-Texte), bekommt hier gesagt, was einzutragen ist.
    from paula import dienst
    eintraege = json.loads(NOTIZEN_STAND.read_text(encoding="utf-8")) if NOTIZEN_STAND.exists() else {}
    assert isinstance(eintraege, dict)
    meldungen = notizen_stand_pruefen(eintraege, dienst.STAND_DER_APP, hoechste_notiz())
    assert not meldungen, "\n".join(meldungen)
    assert hoechste_notiz() >= 1


def test_stand_pruefung_meldet_fehlende_notiz():
    # AC-03: Die Prüfung meldet für einen fehlenden Stand, eine nicht steigende Nummer und eine Nummer ungleich der
    # höchsten je eine Meldung, die „Notiz“ und den einzutragenden Stand nennt. Die Stände hier sind erfunden.
    assert notizen_stand_pruefen({"aaaa1111": 1}, "aaaa1111", 1) == []
    assert notizen_stand_pruefen({"aaaa1111": 1, "bbbb2222": 2}, "bbbb2222", 2) == []
    assert notizen_stand_pruefen({"aaaa1111": 1, "bbbb2222": 3}, "bbbb2222", 3) == []  # eine Auslieferung mit zwei Notizen

    def eine(eintraege, stand, hoechste, eintrag):
        meldungen = notizen_stand_pruefen(eintraege, stand, hoechste)
        assert len(meldungen) == 1 and "Notiz" in meldungen[0] and eintrag in meldungen[0], meldungen
        assert "tests/notizen_stand.json" in meldungen[0]

    # Der Stand fehlt: Die App wurde geändert, die Notiz ist noch nicht geschrieben oder nur noch nicht eingetragen.
    eine({"aaaa1111": 1}, "bbbb2222", 1, '"bbbb2222": 2')
    eine({"aaaa1111": 1}, "bbbb2222", 2, '"bbbb2222": 2')
    eine({}, "aaaa1111", 0, '"aaaa1111": 1')
    eine({}, "aaaa1111", 1, '"aaaa1111": 1')
    # Der Stand steht da, aber nicht als letzter Eintrag.
    eine({"bbbb2222": 2, "aaaa1111": 1}, "bbbb2222", 2, '"bbbb2222": 2')
    # Die Nummern steigen nicht streng: dieselbe Notiz für zwei Auslieferungen.
    eine({"aaaa1111": 2, "bbbb2222": 2}, "bbbb2222", 2, '"bbbb2222": 2')
    eine({"aaaa1111": 0, "bbbb2222": 1}, "bbbb2222", 1, '"bbbb2222": 1')
    # Die letzte Nummer ist nicht die höchste Notiz im Katalog.
    eine({"aaaa1111": 1, "bbbb2222": 2}, "bbbb2222", 3, '"bbbb2222": 3')
    eine({"aaaa1111": 1, "bbbb2222": 3}, "bbbb2222", 2, '"bbbb2222": 2')


# ---- Eigenes Event ohne Admin: POST /api/neu (Issue #39) -----------------------------------------------------------
# Spec: docs/specs/feature/freunde-einladen-neu.md (Tests 3 bis 6). Alle Angaben und Adressen sind erfunden.

MARA = {"titel": "Sommerfest am See", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-04", "name": "Mara"}


def _neu_bremsen(dienst):
    from paula.dienst import BREMSEN
    return dienst.app[BREMSEN]["neu_herkunft"], dienst.app[BREMSEN]["neu_gesamt"]


async def _neu(dienst, herkunft="198.51.100.1", **daten):
    return await dienst.post("/api/neu", json={**MARA, **daten}, headers={"X-Real-IP": herkunft})


async def test_neu_legt_ein_event_ohne_admin_an(dienst):
    # AC-04: GIVEN gültige Angaben / WHEN POST /api/neu / THEN 201 mit event.schluessel und event.ich, und das Event
    # ist unter /e/<schluessel> mit dieser Person nutzbar; ohne eingerichteten Mailversand geht es auch.
    antwort = await _neu(dienst, email="Mara@Beispiel.example", sprache="en")
    assert antwort.status == 201
    event = (await antwort.json())["event"]
    assert event["schluessel"] and event["ich"] == event["anleger"] and event["sprache"] == "en" and event["hat_email"]
    assert "anleger_email" not in event and "Mara@" not in json.dumps(event)
    pfad = "/api/e/" + event["schluessel"]
    stand = await (await dienst.get(pfad)).json()
    assert [(p["id"], p["name"]) for p in stand["personen"]] == [(event["ich"], "Mara")]
    assert (await dienst.get(f"{pfad}/personen/{event['ich']}/adressen")).status == 200
    assert (await dienst.get("/e/" + event["schluessel"])).status == 200
    # Ohne Sprache im Körper gilt die des Browsers.
    zweites = await dienst.post("/api/neu", json=MARA, headers={"Accept-Language": "en-GB", "X-Real-IP": "198.51.100.2"})
    assert zweites.status == 201 and (await zweites.json())["event"]["sprache"] == "en"


async def test_neu_unsinn_wird_abgelehnt_und_zaehlt_nicht(dienst):
    # AC-06/AC-11: GIVEN Unsinn (leerer Titel, kein Name, kaputte Adresse) / WHEN er wiederholt kommt und danach drei
    # gültige Aufrufe derselben Herkunft / THEN 400 mit dem vorhandenen Code, nichts zählt, und alle drei gültigen
    # Aufrufe werden noch angenommen.
    herkunft, gesamt = _neu_bremsen(dienst)
    for _ in range(3):
        for falsch, code in (({"titel": ""}, "titel"), ({"name": None}, "name"), ({"email": "keine-adresse"}, "email"),
                             ({"erster_tag": "2027-07-05"}, "zeitraum"), ({"anleger": 1}, "eingabe")):
            antwort = await _neu(dienst, **falsch)
            assert antwort.status == 400 and (await antwort.json())["fehler"] == code, falsch
    assert not any(herkunft.zeiten.values()) and not any(gesamt.zeiten.values())
    for _ in range(3):
        assert (await _neu(dienst)).status == 201


async def test_neu_sprache_ohne_text_gibt_400(dienst, planer):
    # AC-02 (#41): Liste, Objekt oder Zahl als Sprache gibt 400 `sprache` in der Browser-Sprache, ohne zu schreiben
    # oder zu zählen.
    herkunft, gesamt = _neu_bremsen(dienst)
    vorher = len(planer.events())
    for wert in ([], {}, 7):
        antwort = await dienst.post("/api/neu", json={**MARA, "sprache": wert},
                                    headers={"Accept-Language": "en", "X-Real-IP": "198.51.100.1"})
        assert antwort.status == 400, wert
        gefunden = await antwort.json()
        assert gefunden["fehler"] == "sprache" and gefunden["meldung"] == texte.KATALOGE["en"]["fehler.sprache"], wert
    assert len(planer.events()) == vorher
    assert not any(herkunft.zeiten.values()) and not any(gesamt.zeiten.values())


async def test_neu_bremse_je_herkunft(dienst, planer):
    # AC-09: GIVEN drei gelungene Aufrufe einer Herkunft in einer Stunde / WHEN der vierte kommt / THEN 429
    # zu_viele_events mit dem Text der Spec; eine andere Herkunft kommt durch, nach einer Stunde geht es wieder.
    herkunft, _ = _neu_bremsen(dienst)
    assert (herkunft.anzahl, herkunft.sekunden) == (3, 3600)
    uhr = [1000.0]
    herkunft.uhr = lambda: uhr[0]
    for _ in range(3):
        assert (await _neu(dienst)).status == 201
    vorher = len(planer.events())
    zu_viel = await _neu(dienst)
    assert zu_viel.status == 429
    antwort = await zu_viel.json()
    assert antwort["fehler"] == "zu_viele_events"
    assert antwort["meldung"] == "Gerade zu viele neue Events. Bitte später noch einmal."
    assert len(planer.events()) == vorher  # abgewiesen, bevor etwas geschrieben wird
    englisch = await _neu(dienst, sprache="en")
    assert (await englisch.json())["meldung"] == "Too many new events right now. Please try again later."
    assert (await _neu(dienst, herkunft="198.51.100.9")).status == 201
    uhr[0] += 3601
    assert (await _neu(dienst)).status == 201


def test_neu_herkunft_nur_vom_server_davor():
    # AC-09: X-Real-IP gilt nur, wenn der Aufruf von 127.0.0.1 oder ::1 kommt; sonst zählt die Adresse des Aufrufers.
    from unittest import mock

    from aiohttp.test_utils import make_mocked_request

    from paula.dienst import _herkunft

    def anfrage(direkt):
        transport = mock.Mock()
        transport.get_extra_info.side_effect = lambda name, vorgabe=None: (direkt, 4711) if name == "peername" else vorgabe
        return make_mocked_request("POST", "/api/neu", headers={"X-Real-IP": "198.51.100.1"}, transport=transport)

    assert _herkunft(anfrage("127.0.0.1")) == "198.51.100.1"
    assert _herkunft(anfrage("::1")) == "198.51.100.1"
    assert _herkunft(anfrage("203.0.113.5")) == "203.0.113.5"


async def test_neu_bremse_gesamt(dienst):
    # AC-10: GIVEN 30 gelungene Aufrufe in 24 Stunden von wechselnden Herkünften / WHEN der 31. kommt / THEN 429
    # zu_viele_events; nach Ablauf des Fensters geht es wieder.
    _, gesamt = _neu_bremsen(dienst)
    assert (gesamt.anzahl, gesamt.sekunden) == (30, 24 * 3600)
    uhr = [5000.0]
    gesamt.uhr = lambda: uhr[0]
    for i in range(30):
        assert (await _neu(dienst, herkunft=f"198.51.100.{i + 10}")).status == 201, i
    zu_viel = await _neu(dienst, herkunft="203.0.113.77")
    assert zu_viel.status == 429 and (await zu_viel.json())["fehler"] == "zu_viele_events"
    uhr[0] += 24 * 3600 + 1
    assert (await _neu(dienst, herkunft="203.0.113.77")).status == 201


# ---- Symbol je Event (Issue #60) -----------------------------------------------------------------------------------

async def event_mit_symbol(dienst, titel, emoji):
    event, seite, _ = await manifest_von(dienst, titel)
    if emoji:
        antwort = await dienst.patch("/api" + seite, json={"emoji": emoji})
        assert antwort.status == 200, await antwort.text()
    return event, seite


async def test_tab_symbol_je_event(dienst):
    # AC-4: zwei Events, zwei Bilder mit ihrem Emoji auf Paulas Grün; unbekannter Schlüssel ohne Bild.
    _, a = await event_mit_symbol(dienst, "Weihnachtstage", "🎄")
    _, b = await event_mit_symbol(dienst, "Gartenfest", "🌻")
    for seite, eigen, fremd in ((a, "🎄", "🌻"), (b, "🌻", "🎄")):
        for adresse in (seite + "?symbol", seite + "?symbol=maske", seite + "?symbol=anders"):
            antwort = await dienst.get(adresse)
            assert antwort.status == 200 and antwort.content_type == "image/svg+xml", adresse
            assert antwort.headers["Cache-Control"] == "no-cache" and antwort.headers["X-Content-Type-Options"] == "nosniff"
            text = await antwort.text()
            assert eigen in text and fremd not in text and "#1f6f5b" in text.lower(), adresse
    antwort = await dienst.get("/e/gibt-es-nicht?symbol")
    assert antwort.status == 404 and antwort.content_type != "image/svg+xml"


async def test_ohne_wahl_bleibt_der_paula_haken(dienst):
    # AC-5
    from paula.dienst import WEB
    _, seite = await event_mit_symbol(dienst, "Weihnachtstage", "")
    haken = (WEB / "symbol.svg").read_text(encoding="utf-8")
    antwort = await dienst.get(seite + "?symbol")
    assert antwort.content_type == "image/svg+xml" and await antwort.text() == haken
    antwort = await dienst.get(seite + "?symbol=maske")
    assert antwort.content_type == "image/svg+xml"
    m = await (await dienst.get(seite + "?manifest")).json(content_type=None)
    assert [s["type"] for s in m["icons"]] == ["image/png"] * 3
    html = await (await dienst.get(seite)).text()
    assert 'href="?symbol"' in html and 'href="/app/symbol-apple-180.png"' in html


async def test_manifest_nennt_das_symbol_als_svg(dienst):
    # AC-8
    event, seite = await event_mit_symbol(dienst, "Weihnachtstage", "🎄")

    async def lesen():
        return await (await dienst.get(seite + "?manifest")).json(content_type=None)

    m = await lesen()
    assert (m["id"], m["start_url"], m["scope"], m["name"], m["short_name"]) == (seite, seite, "/", "Weihnachtstage", "Weihnachtstage")
    assert sorted(s["purpose"] for s in m["icons"]) == ["any", "maskable"]
    for symbol in m["icons"]:
        assert (symbol["type"], symbol["sizes"]) == ("image/svg+xml", "any")
        assert symbol["src"].startswith(seite + "?symbol")
        antwort = await dienst.get(symbol["src"])
        assert antwort.content_type == "image/svg+xml" and "🎄" in await antwort.text()
    vorher = {s["src"] for s in m["icons"]}
    assert (await dienst.patch("/api" + seite, json={"emoji": "🌻"})).status == 200
    assert vorher.isdisjoint(s["src"] for s in (await lesen())["icons"])


async def test_alle_duerfen_das_symbol_aendern_titel_nur_der_anleger(dienst, fest):
    # AC-2, AC-3
    client, pfad, plan = fest
    ida = {"X-Paula-Person": str(plan["personen"][0]["id"])}
    neu = await (await client.post(pfad + "/events", headers=ida, json={
        "titel": "Gartenfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Karl"]})).json()
    dort = "/api/e/" + neu["event"]["schluessel"]
    karl = {"X-Paula-Person": str((await (await client.get(dort)).json())["personen"][1]["id"])}
    antwort = await client.patch(dort, headers=karl, json={"emoji": "🌻"})
    assert antwort.status == 200 and (await antwort.json())["event"]["emoji"] == "🌻"
    for daten in ({"titel": "Karls Fest"}, {"emoji": "🎄", "titel": "Karls Fest"}, {"emoji": "abc"}, {"emoji": "🎄🌻"},
                  {"emoji": 7}, {"emoji": "🎄", "schnell_art": None}):
        antwort = await client.patch(dort, headers=karl, json=daten)
        assert antwort.status in (400, 403), daten
    stand = (await (await client.get(dort)).json())["event"]
    assert (stand["titel"], stand["emoji"]) == ("Gartenfest", "🌻")
    antwort = await client.patch(dort, headers={"X-Paula-Person": str(neu["event"]["ich"])}, json={"titel": "Sommerfest"})
    assert antwort.status == 200 and (await antwort.json())["event"]["emoji"] == "🌻"
    antwort = await client.patch(dort, headers=karl, json={"emoji": ""})
    assert antwort.status == 200 and (await antwort.json())["event"]["emoji"] == ""


# ---- Link ersetzen (Issue #84) -----------------------------------------------------------------------------------

async def mit_anleger(fest):
    """Ida legt das Beispiel-Event an: (Client, alter Schlüssel, Nummer des Events, Kopf für Ida, Kopf für Karl)."""
    dienst, pfad, stand = fest
    ida, karl = (p["id"] for p in stand["personen"])
    nr = stand["event"]["id"]
    assert (await dienst.patch(f"/api/betreiber/events/{nr}", headers=BETREIBER, json={"anleger": ida})).status == 200
    return dienst, stand["event"]["schluessel"], nr, {"X-Paula-Person": str(ida)}, {"X-Paula-Person": str(karl)}


async def ersetzen(dienst, schluessel, kopf):
    antwort = await dienst.post(f"/api/e/{schluessel}/link", headers=kopf)
    assert antwort.status == 200, await antwort.text()
    assert antwort.headers["Cache-Control"] == "no-store"
    return (await antwort.json())["schluessel"]


async def test_alter_link_404_neuer_link_oeffnet(fest):
    dienst, alt, _, ida, _ = await mit_anleger(fest)
    neu = await ersetzen(dienst, alt, ida)
    assert neu != alt
    for muster in ("/api/e/{}", "/e/{}", "/e/{}?manifest", "/e/{}?symbol"):
        assert (await dienst.get(muster.format(alt))).status == 404, muster
        assert (await dienst.get(muster.format(neu))).status == 200, muster
    manifest = await (await dienst.get(f"/e/{neu}?manifest")).json(content_type=None)
    assert manifest["start_url"] == "/e/" + neu and alt not in str(manifest)
    ruf = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "events_ansehen", "arguments": {}}}
    text = await (await dienst.post("/mcp/betreiber-geheim", json=ruf)).text()
    assert "/e/" + neu in text and alt not in text


async def test_link_ersetzen_nur_mit_der_berechtigung_wie_beim_loeschen(fest):
    dienst, alt, _, _, karl = await mit_anleger(fest)
    for kopf, status, code in ((karl, 403, "nur_anleger"), ({}, 400, "wer_fehlt")):
        antwort = await dienst.post(f"/api/e/{alt}/link", headers=kopf)
        assert antwort.status == status and (await antwort.json())["fehler"] == code
    assert (await dienst.get("/api/e/" + alt)).status == 200
    assert (await dienst.post("/api/e/gibt-es-nicht/link", headers=karl)).status == 404


async def test_admin_sieht_nach_dem_ersetzen_den_neuen_link(fest):
    dienst, alt, nr, ida, _ = await mit_anleger(fest)
    neu = await ersetzen(dienst, alt, ida)
    antwort = await dienst.get("/api/betreiber/events", headers=BETREIBER)
    [event] = [e for e in (await antwort.json())["events"] if e["id"] == nr]
    assert event["link"] == "https://paula.example/e/" + neu and alt not in await antwort.text()
    assert (await dienst.get("/api/e/" + event["link"].rsplit("/", 1)[1])).status == 200


# ---- Anmeldung für Claude (#78, Teil A2) --------------------------------------------------------------------------

from tests import anmelden as oauth  # noqa: E402

PRM = "/.well-known/oauth-protected-resource/mcp"
ASM = "/.well-known/oauth-authorization-server"


def _anmelde_einstellungen(**mehr):
    return Einstellungen(daten=":memory:", adresse=oauth.BASIS, betreiber_schluessel="betreiber-geheim", anmeldung=True, **mehr)


@pytest.fixture
async def an(aiohttp_client, planer):
    """Dienst mit eingeschalteter Anmeldung und ein Event: (Client, Event, Personen nach Namen)."""
    event = planer.event_anlegen({"titel": "Hüttenwochenende", "erster_tag": "2027-02-05", "letzter_tag": "2027-02-07",
                                  "personen": ["Marta", "Jonas"]})
    personen = {p["name"]: p["id"] for p in planer.personen(event["id"])}
    return await aiohttp_client(app_bauen(_anmelde_einstellungen(), planer)), event, personen


def _form_action(antwort) -> list[str]:
    csp = antwort.headers.get("Content-Security-Policy", "")
    teil = next((t.strip() for t in csp.split(";") if t.strip().startswith("form-action")), "")
    return teil.split()[1:]


async def test_schalter_aus_neue_pfade_404(fest, an, planer):
    aus, pfad, stand = fest
    ida = stand["personen"][0]["id"]
    for methode, adresse in (("GET", PRM), ("GET", ASM), ("POST", "/register"), ("GET", "/authorize"),
                             ("POST", "/authorize"), ("POST", "/token"), ("POST", "/mcp"),
                             ("GET", f"{pfad}/personen/{ida}/claude"), ("POST", f"{pfad}/personen/{ida}/claude/code")):
        assert (await aus.request(methode, adresse)).status == 404, (methode, adresse)
    # Eingeschaltet: Entdeckung nach RFC 9728 und RFC 8414.
    dienst, event, personen = an
    ressource = await (await dienst.get(PRM)).json()
    assert ressource["resource"] == oauth.BASIS + "/mcp" and ressource["authorization_servers"] == [oauth.BASIS]
    server = await (await dienst.get(ASM)).json()
    assert server["issuer"] == oauth.BASIS
    assert server["authorization_endpoint"] == oauth.BASIS + "/authorize"
    assert server["token_endpoint"] == oauth.BASIS + "/token"
    assert server["registration_endpoint"] == oauth.BASIS + "/register"
    assert server["code_challenge_methods_supported"] == ["S256"] and server["response_types_supported"] == ["code"]
    assert set(server["grant_types_supported"]) == {"authorization_code", "refresh_token"}
    assert "none" in server["token_endpoint_auth_methods_supported"]
    # Ohne Bearer: 401 mit Verweis auf die Beschreibung der Ressource, damit Claude die Anmeldung beginnt.
    antwort = await dienst.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert antwort.status == 401
    assert antwort.headers["WWW-Authenticate"] == f'Bearer resource_metadata="{oauth.BASIS}{PRM}"'
    # DCR, Authorize und Token laufen.
    tokens = await oauth.anmelden(dienst, planer, event["id"], personen["Marta"])
    assert tokens["token_type"] == "Bearer" and tokens["access_token"] and tokens["refresh_token"]


async def test_register_nur_erlaubte_ruecksprunge(an, aiohttp_client, planer, monkeypatch):
    dienst, *_ = an
    for rueck in ("https://claude.ai/api/mcp/auth_callback", "https://claude.com/api/mcp/auth_callback"):
        antwort = await dienst.post("/register", json={"client_name": "Claude", "redirect_uris": [rueck]})
        assert antwort.status == 201
        daten = await antwort.json()
        assert daten["client_id"] and daten["redirect_uris"] == [rueck] and daten["token_endpoint_auth_method"] == "none"
    falsch = ("http://claude.ai/api/mcp/auth_callback", "https://claude.ai/api/mcp/auth_callback/",
              "https://claude.ai:8443/api/mcp/auth_callback", "https://claude.ai/api/mcp/anders",
              "https://claude.ai.example/api/mcp/auth_callback", "http://127.0.0.1:5000/callback",
              "http://localhost:5000/callback")
    for rueck in falsch:
        antwort = await dienst.post("/register", json={"redirect_uris": [oauth.RUECK, rueck]})
        assert antwort.status == 400 and (await antwort.json())["error"] == "invalid_redirect_uri", rueck
    kaputt = await dienst.post("/register", data="{", headers={"Content-Type": "application/json"})
    assert kaputt.status == 400 and (await kaputt.json())["error"] == "invalid_client_metadata"
    # Loopback nur mit eingeschalteter Einstellung (für Belege).
    beleg = await aiohttp_client(app_bauen(_anmelde_einstellungen(anmeldung_loopback=True), planer))
    for rueck in ("http://127.0.0.1:5000/callback", "http://localhost:5000/callback"):
        assert (await beleg.post("/register", json={"redirect_uris": [rueck]})).status == 201
    # Die feste Beschreibung von claude.ai gilt ohne Abruf aus dem Netz.
    import aiohttp

    def kein_netz(*_a, **_k):
        raise AssertionError("kein Abruf aus dem Netz erwartet")

    monkeypatch.setattr(aiohttp, "ClientSession", kein_netz)
    from paula import anmeldung

    _, challenge = oauth.pkce()
    seite = await dienst.get("/authorize", params=oauth.anfrage(anmeldung.CLAUDE_CLIENT, challenge))
    assert seite.status == 200


async def test_authorize_und_token_mit_pkce(an, planer):
    dienst, event, personen = an
    client_id = await oauth.registrieren(dienst)
    verifier, challenge = oauth.pkce()
    werte = oauth.anfrage(client_id, challenge)
    seite = await dienst.get("/authorize", params=werte)
    assert seite.status == 200 and seite.content_type == "text/html"
    html = await seite.text()
    assert texte.text("de", "anmeldung.titel") in html and texte.text("de", "anmeldung.knopf") in html
    assert "<form" in html and 'method="post"' in html and "<script" not in html
    assert "'self'" in _form_action(seite) and oauth.RUECK in _form_action(seite)
    englisch = await dienst.get("/authorize", params=werte, headers={"Accept-Language": "en-US,en;q=0.9"})
    assert texte.text("en", "anmeldung.titel") in await englisch.text()
    # Ungültige Anfragen: Seite mit Hinweis, aber nie eine Weiterleitung an einen unbekannten Rücksprung.
    ungueltig = texte.text("de", "anmeldung.ungueltig")
    for fehler in ({"code_challenge_method": None}, {"code_challenge_method": "plain"}, {"code_challenge": None},
                   {"redirect_uri": "https://claude.com/api/mcp/auth_callback"}, {"client_id": "unbekannt"},
                   {"response_type": "token"}):
        antwort = await dienst.get("/authorize", params={k: v for k, v in {**werte, **fehler}.items() if v is not None},
                                   allow_redirects=False)
        assert antwort.status == 400 and ungueltig in await antwort.text(), fehler
        antwort = await dienst.post("/authorize", data={k: v for k, v in {**werte, **fehler, "code": "X"}.items() if v is not None},
                                    allow_redirects=False)
        assert antwort.status == 400 and "Location" not in antwort.headers, fehler
    # Falscher Einmal-Code: dieselbe Seite mit Meldung.
    antwort = await dienst.post("/authorize", data={**werte, "code": "AAAAAAAA"}, allow_redirects=False)
    assert antwort.status == 400 and texte.text("de", "anmeldung.falsch") in await antwort.text()
    # Richtiger Code: Weiterleitung mit code und state; der Code gilt nur mit dem passenden Verifier.
    auth = await oauth.code_holen(dienst, werte, oauth.einmal_code(planer, event["id"], personen["Marta"]))
    token = {"grant_type": "authorization_code", "code": auth, "client_id": client_id, "redirect_uri": oauth.RUECK}
    for fehler in ({"code_verifier": oauth.pkce()[0]}, {"code_verifier": verifier, "redirect_uri": "https://claude.com/api/mcp/auth_callback"}):
        antwort = await dienst.post("/token", data={**token, **fehler})
        assert antwort.status == 400 and (await antwort.json())["error"] == "invalid_grant"
    antwort = await dienst.post("/token", data={**token, "code_verifier": verifier})
    assert antwort.status == 200 and "no-store" in antwort.headers["Cache-Control"]
    daten = await antwort.json()
    assert daten["token_type"] == "Bearer" and daten["expires_in"] == 3600 and daten["access_token"] and daten["refresh_token"]
    # Refresh mit Rotation über den Endpunkt.
    neu = await dienst.post("/token", data={"grant_type": "refresh_token", "refresh_token": daten["refresh_token"], "client_id": client_id})
    assert neu.status == 200 and (await neu.json())["refresh_token"] != daten["refresh_token"]
    assert (await dienst.post("/token", data={"grant_type": "passwort"})).status == 400


async def test_authorize_bremse_zeigt_wartehinweis(an, planer):
    dienst, event, personen = an
    client_id = await oauth.registrieren(dienst)
    werte = oauth.anfrage(client_id, oauth.pkce()[1])
    for _ in range(10):
        await dienst.post("/authorize", data={**werte, "code": "AAAAAAAA"}, allow_redirects=False)
    richtig = oauth.einmal_code(planer, event["id"], personen["Marta"])
    antwort = await dienst.post("/authorize", data={**werte, "code": richtig}, allow_redirects=False)
    assert antwort.status == 429 and texte.text("de", "anmeldung.bremse") in await antwort.text()


async def test_resource_parameter(an, planer):
    dienst, event, personen = an
    marta = personen["Marta"]
    assert (await oauth.anmelden(dienst, planer, event["id"], marta))["access_token"]
    assert (await oauth.anmelden(dienst, planer, event["id"], marta, resource=oauth.BASIS + "/mcp"))["access_token"]
    client_id = await oauth.registrieren(dienst)
    verifier, challenge = oauth.pkce()
    for fremd in ("https://andere.example/mcp", oauth.BASIS + "/mcp/", oauth.BASIS):
        antwort = await dienst.get("/authorize", params=oauth.anfrage(client_id, challenge, resource=fremd))
        assert antwort.status == 400, fremd
    werte = oauth.anfrage(client_id, challenge)
    auth = await oauth.code_holen(dienst, werte, oauth.einmal_code(planer, event["id"], marta))
    antwort = await dienst.post("/token", data={"grant_type": "authorization_code", "code": auth, "code_verifier": verifier,
                                                "client_id": client_id, "redirect_uri": oauth.RUECK,
                                                "resource": "https://andere.example/mcp"})
    assert antwort.status == 400 and (await antwort.json())["error"] == "invalid_target"


# ---- Anmeldung für Claude (#78, Teil B): Code, Liste, Trennen ---------------------------------------------------

def _claude(event, person_id) -> str:
    return f"/api/e/{event['schluessel']}/personen/{person_id}/claude"


async def _liste(dienst, event, person_id) -> dict:
    antwort = await dienst.get(_claude(event, person_id))
    assert antwort.status == 200, await antwort.text()
    return await antwort.json()


async def test_claude_code_und_liste(an, planer):
    # AC-13 (Dienst): GIVEN Schalter an / WHEN die App einen Code erzeugt und die Liste liest / THEN kommt ein
    # 8-stelliger Code mit Ablaufzeit, die feste Adresse <basis>/mcp und je Anmeldung Name, seit und zuletzt.
    dienst, event, personen = an
    marta = personen["Marta"]
    leer = await _liste(dienst, event, marta)
    assert leer["mcp"] == oauth.BASIS + "/mcp" and leer["liste"] == [{"id": "adresse"}]
    antwort = await dienst.post(_claude(event, marta) + "/code")
    assert antwort.status == 201 and "no-store" in antwort.headers["Cache-Control"]
    neu = await antwort.json()
    assert len(neu["code"]) == 8 and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)", neu["gueltig_bis"])
    # Der erzeugte Code meldet an: Registrierung, Anmeldeseite, Token.
    client_id = await oauth.registrieren(dienst)
    verifier, challenge = oauth.pkce()
    werte = oauth.anfrage(client_id, challenge)
    auth = await oauth.code_holen(dienst, werte, neu["code"])
    token = await dienst.post("/token", data={"grant_type": "authorization_code", "code": auth, "code_verifier": verifier,
                                              "client_id": client_id, "redirect_uri": oauth.RUECK})
    assert token.status == 200
    liste = (await _liste(dienst, event, marta))["liste"]
    assert len(liste) == 2 and liste[-1] == {"id": "adresse"}
    karte = liste[0]
    assert karte["name"] == "Claude" and karte["id"] and karte["id"] != "adresse" and karte["seit"]
    assert "zuletzt" in karte
    # Jonas sieht Martas Anmeldung nicht.
    assert (await _liste(dienst, event, personen["Jonas"]))["liste"] == [{"id": "adresse"}]
    assert (await dienst.get(_claude(event, 999))).status == 404


async def test_claude_familie_trennen_wirkt_sofort(an, planer):
    # AC-14 (Dienst): GIVEN zwei Anmeldungen einer Person / WHEN eine getrennt wird / THEN antwortet ihr Access sofort
    # 401, die andere bleibt gültig, die Liste nennt nur noch die andere.
    dienst, event, personen = an
    marta = personen["Marta"]
    erste = await oauth.anmelden(dienst, planer, event["id"], marta)
    zweite = await oauth.anmelden(dienst, planer, event["id"], marta)
    liste = (await _liste(dienst, event, marta))["liste"]
    familien = [k["id"] for k in liste if k["id"] != "adresse"]
    assert len(familien) == 2
    assert await oauth.mcp_status(dienst, erste["access_token"]) == 200
    # Welche Familie zur ersten Anmeldung gehört, zeigt sich am Trennen: genau einer der beiden Zugänge fällt weg.
    antwort = await dienst.delete(f"{_claude(event, marta)}/{familien[0]}")
    assert antwort.status == 204
    status = {await oauth.mcp_status(dienst, erste["access_token"]), await oauth.mcp_status(dienst, zweite["access_token"])}
    assert status == {200, 401}
    assert [k["id"] for k in (await _liste(dienst, event, marta))["liste"]] == [familien[1], "adresse"]
    assert (await dienst.delete(f"{_claude(event, marta)}/{familien[0]}")).status == 404


async def test_fremde_verbindung_nicht_trennbar(an, planer):
    # AC-14a: GIVEN eine Familie von Jonas / WHEN über Marta DELETE …/claude/{familie} / THEN 404, Jonas bleibt gültig.
    dienst, event, personen = an
    jonas = await oauth.anmelden(dienst, planer, event["id"], personen["Jonas"])
    familie = (await _liste(dienst, event, personen["Jonas"]))["liste"][0]["id"]
    assert (await dienst.delete(f"{_claude(event, personen['Marta'])}/{familie}")).status == 404
    assert (await dienst.delete(f"{_claude(event, personen['Marta'])}/unbekannt")).status == 404
    assert await oauth.mcp_status(dienst, jonas["access_token"]) == 200
    assert len((await _liste(dienst, event, personen["Jonas"]))["liste"]) == 2


async def test_adresse_trennen_laesst_kalender_und_anmeldungen(an, planer):
    # AC-15: GIVEN die Karte „Über Adresse“ / WHEN sie getrennt wird / THEN antwortet die alte Adresse sofort 404, es
    # gibt eine neue, das Kalender-Abo liefert dieselben Termine unter derselben Adresse, Anmeldungen bleiben gültig.
    dienst, event, personen = an
    marta = personen["Marta"]
    programm = next(a["id"] for a in planer.arten(event["id"]) if a["emoji"] == "🎉")
    planer.eintrag_anlegen(event["id"], {"titel": "Schlitten holen", "tag": "2027-02-06", "art": programm, "alle": True,
                                         "zeit": {"art": "uhrzeit", "beginn": "10:00", "dauer": 60}})
    tokens = await oauth.anmelden(dienst, planer, event["id"], marta)
    vorher = await (await dienst.get(f"/api/e/{event['schluessel']}/personen/{marta}/adressen")).json()
    alt = vorher["konnektor"].removeprefix(oauth.BASIS)
    assert (await dienst.post(alt, json=oauth.LISTE)).status == 200
    kalender = vorher["kalender_alles"].removeprefix(oauth.BASIS)
    abo = await (await dienst.get(kalender)).text()
    assert "Schlitten holen" in abo
    assert (await dienst.delete(_claude(event, marta) + "/adresse")).status == 204
    assert (await dienst.post(alt, json=oauth.LISTE)).status == 404
    nachher = await (await dienst.get(f"/api/e/{event['schluessel']}/personen/{marta}/adressen")).json()
    assert nachher["konnektor"] != vorher["konnektor"]
    assert (await dienst.post(nachher["konnektor"].removeprefix(oauth.BASIS), json=oauth.LISTE)).status == 200
    assert {k: v for k, v in nachher.items() if k != "konnektor"} == {k: v for k, v in vorher.items() if k != "konnektor"}
    def ohne_zeitstempel(ics):
        return [z for z in ics.splitlines() if not z.startswith("DTSTAMP")]
    assert ohne_zeitstempel(await (await dienst.get(kalender)).text()) == ohne_zeitstempel(abo)
    assert await oauth.mcp_status(dienst, tokens["access_token"]) == 200
