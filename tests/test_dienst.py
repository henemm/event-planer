import pytest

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
    assert await (await dienst.get("/api/gesundheit")).json() == {"ok": True}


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
    for fremd in ("/app/../dienst.py", "/app/%2e%2e/dienst.py", "/app/index.html", "/app/schriften"):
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
    for datei in ("app.js", "app.css", "index.html"):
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
