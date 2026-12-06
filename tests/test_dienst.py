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
    assert (m["start_url"], m["scope"], m["id"], m["display"], m["name"]) == (seite, "/", "/", "standalone", "Paula plant")
    zwecke = set()
    for symbol in m["icons"]:
        bild = await dienst.get(symbol["src"])
        assert bild.status == 200 and bild.content_type == "image/png", symbol
        zwecke.add(symbol["purpose"])
    assert zwecke == {"any", "maskable"}
    assert (await dienst.get("/app/symbol-apple-180.png")).status == 200
    assert (await dienst.get("/e/gibt-es-nicht?manifest")).status == 404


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
