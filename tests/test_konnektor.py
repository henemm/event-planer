"""Der Konnektor für die Claude-App, geprüft über den echten HTTP-Weg des Dienstes. Alle Daten sind erfunden."""
import re

import pytest

from paula import konnektor, texte
from paula.dienst import app_bauen
from paula.einstellungen import Einstellungen
from tests import beispiel

BETREIBER = "betreiber-geheim"
T1, T2, T3 = "2026-12-23", "2026-12-24", "2026-12-25"


class Gespraech:
    """Spricht wie die Claude-App mit dem Konnektor einer Adresse."""

    def __init__(self, dienst, schluessel, bearer=None):
        """Mit Schlüssel über die Adresse, mit `bearer` (Access-Token) über die Anmeldung an `/mcp`."""
        self.dienst, self.zaehler = dienst, 0
        self.pfad = "/mcp" if bearer is not None else "/mcp/" + schluessel
        self.kopf = {"Authorization": "Bearer " + bearer} if bearer is not None else {}

    async def frage(self, methode, /, **params):
        self.zaehler += 1
        antwort = await self.dienst.post(self.pfad, headers=self.kopf,
                                         json={"jsonrpc": "2.0", "id": self.zaehler, "method": methode, "params": params})
        assert antwort.status == 200
        daten = await antwort.json()
        assert daten["jsonrpc"] == "2.0" and daten["id"] == self.zaehler
        return daten

    async def ruf(self, name, /, fehler=False, **angaben):
        ergebnis = (await self.frage("tools/call", name=name, arguments=angaben))["result"]
        assert ergebnis["isError"] is fehler, ergebnis
        return ergebnis["content"][0]["text"]


@pytest.fixture
async def dienst(aiohttp_client, planer):
    einstellungen = Einstellungen(daten=":memory:", adresse="https://paula.example", betreiber_schluessel=BETREIBER)
    return await aiohttp_client(app_bauen(einstellungen, planer))


@pytest.fixture
def fest(planer):
    """Das Beispiel-Event (Weihnachtstage, vier Personen): Event, Personen nach Namen, Einträge nach Titel."""
    daten = beispiel.anlegen(planer)
    daten["nr"] = daten["event"]["id"]
    daten["eintrag"] = lambda titel: next(e for e in planer.eintraege(daten["nr"]) if e["titel"] == titel)
    return daten


@pytest.fixture
def ida(dienst, planer, fest):
    return Gespraech(dienst, planer.adressen(fest["nr"], fest["personen"]["Ida"])["verbindung"])


@pytest.fixture
def betreiber(dienst):
    return Gespraech(dienst, BETREIBER)


# ---- Kataloge ----------------------------------------------------------------------------------------------------

def test_jedes_werkzeug_ist_in_beiden_sprachen_beschrieben():
    for sprache, katalog in texte.KATALOGE.items():
        for betreiber, liste in ((False, konnektor.WERKZEUGE), (True, konnektor.BETREIBER_WERKZEUGE)):
            werkzeuge = konnektor.werkzeuge(sprache, betreiber)
            namen = [w["name"] for w in werkzeuge]
            assert len(namen) == len(liste) == len(set(namen))
            for (intern, angaben, pflicht, _), w in zip(liste, werkzeuge):
                assert re.fullmatch(r"[a-z0-9_]{1,64}", w["name"])
                assert w["title"] and len(w["description"]) > 20
                eigenschaften = w["inputSchema"]["properties"]
                assert len(eigenschaften) == len(angaben)  # keine zwei Angaben mit demselben Namen
                assert all(re.fullmatch(r"[a-z0-9_]{1,64}", a) and e["description"] for a, e in eigenschaften.items())
                assert set(w["inputSchema"]["required"]) <= set(eigenschaften) and len(w["inputSchema"]["required"]) == len(pflicht)
        # Nichts im Katalog, das kein Werkzeug und keine Angabe (mehr) braucht.
        bekannt = {n for n, *_ in konnektor.WERKZEUGE + konnektor.BETREIBER_WERKZEUGE}
        for schluessel in katalog:
            teile = schluessel.split(".")
            if teile[:2] == ["konnektor", "werkzeug"]:
                assert teile[2] in bekannt and teile[3] in ("name", "titel", "text")
            if teile[:2] == ["konnektor", "angabe"]:
                assert teile[2] in konnektor.ANGABEN and teile[3] in ("name", "text")
    assert all(a in konnektor.ANGABEN for _, angaben, *_ in konnektor.WERKZEUGE + konnektor.BETREIBER_WERKZEUGE for a in angaben)


# ---- Zugang und Protokoll ----------------------------------------------------------------------------------------

async def test_unbekannter_schluessel_bekommt_keinen_zugang(dienst, fest):
    for schluessel in ("gibt-es-nicht", fest["event"]["schluessel"]):  # auch der Link des Events öffnet den Konnektor nicht
        antwort = await dienst.post("/mcp/" + schluessel, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert antwort.status == 404 and (await antwort.json())["fehler"] == "unbekannt"
    assert (await dienst.get("/mcp/gibt-es-nicht")).status == 405


async def test_ohne_betreiber_schluessel_gibt_es_keinen_betreiber_konnektor(aiohttp_client, planer):
    offen = await aiohttp_client(app_bauen(Einstellungen(daten=":memory:"), planer))
    for schluessel in ("x", BETREIBER):
        assert (await offen.post("/mcp/" + schluessel, json={"jsonrpc": "2.0", "id": 1, "method": "ping"})).status == 404


async def test_adresse_der_web_app_fuehrt_zum_konnektor(dienst, fest):
    kopf = {"X-Paula-Person": str(fest["personen"]["Tom"])}
    pfad = f"/api/e/{fest['event']['schluessel']}/personen/{fest['personen']['Tom']}/adressen"
    adresse = (await (await dienst.get(pfad, headers=kopf)).json())["konnektor"]
    assert adresse.startswith("https://paula.example/mcp/")
    tom = Gespraech(dienst, adresse.rsplit("/", 1)[1])
    assert "Es spricht Tom." in (await tom.frage("initialize", protocolVersion="2025-06-18"))["result"]["instructions"]


async def test_anmeldung_sagt_wer_spricht(ida):
    ergebnis = (await ida.frage("initialize", protocolVersion="2025-06-18", capabilities={}))["result"]
    assert ergebnis["protocolVersion"] == "2025-06-18" and ergebnis["capabilities"] == {"tools": {}}
    assert ergebnis["serverInfo"]["title"] == "Paula plant"
    assert "#1 „Weihnachtstage“" in ergebnis["instructions"] and "Es spricht Ida" in ergebnis["instructions"]
    assert "plan_lesen" in ergebnis["instructions"]
    assert (await ida.frage("initialize", protocolVersion="1999-01-01"))["result"]["protocolVersion"] == konnektor.PROTOKOLLE[0]
    assert (await ida.frage("ping"))["result"] == {}
    # Mitteilungen ohne Kennung bekommen keine Antwort, Unbekanntes eine Fehlermeldung des Protokolls.
    antwort = await ida.dienst.post(ida.pfad, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert antwort.status == 202 and await antwort.text() == ""
    assert (await ida.frage("resources/list"))["error"]["code"] == -32601
    assert (await ida.frage("tools/call", name="gibt_es_nicht", arguments={}))["error"]["code"] == -32602
    assert (await (await ida.dienst.post(ida.pfad, json=[1])).json())["error"]["code"] == -32600
    kaputt = await ida.dienst.post(ida.pfad, data="{", headers={"Content-Type": "application/json"})
    assert kaputt.status == 400


async def test_werkzeugliste_in_der_sprache_der_person(ida, betreiber, planer, fest):
    namen = [w["name"] for w in (await ida.frage("tools/list"))["result"]["tools"]]
    assert len(namen) == len(konnektor.WERKZEUGE) and "plan_lesen" in namen and "events_ansehen" not in namen
    planer.person_aendern(fest["nr"], fest["personen"]["Ida"], {"sprache": "en"})
    werkzeuge = {w["name"]: w for w in (await ida.frage("tools/list"))["result"]["tools"]}
    assert "read_plan" in werkzeuge and "part_of_day" in werkzeuge["add_entry"]["inputSchema"]["properties"]
    assert werkzeuge["add_entry"]["inputSchema"]["properties"]["part_of_day"]["enum"][0] == "early"
    assert werkzeuge["delete_entry"]["annotations"] == {"readOnlyHint": False, "destructiveHint": True}
    assert "You are talking to Ida" in await ida.ruf("read_plan")
    assert "Es spricht" not in await ida.ruf("plan_lesen")  # die deutschen Namen gelten weiter, die Antwort ist englisch
    assert [w["name"] for w in (await betreiber.frage("tools/list"))["result"]["tools"]] == [
        "events_ansehen", "event_anlegen", "event_aendern", "event_loeschen"]


# ---- Lesen -------------------------------------------------------------------------------------------------------

async def test_plan_lesen(ida, planer, fest):
    plan = await ida.ruf("plan_lesen")
    assert plan.startswith("Weihnachtstage, 2026-12-23 bis 2026-12-27. Es spricht Ida.")
    assert plan.index("\nMöglichst bald\n") < plan.index("\nMittwoch, 2026-12-23\n") < plan.index("\nSonntag, 2026-12-27\n")
    gans = fest["eintrag"]("Gans in den Ofen")
    zeile = next(z for z in plan.splitlines() if "Gans in den Ofen" in z)
    assert zeile.startswith(f"#{gans['id']} ○ 10:00–14:00 ") and zeile.endswith(" Gans in den Ofen (Essen; Karl; 1/3)")
    assert next(z for z in plan.splitlines() if "Leergut" in z).split(" ")[2] != "irgendwann"  # „irgendwann“ steht nicht in der Zeile
    tag = await ida.ruf("plan_lesen", tag=T3)
    assert "Freitag, 2026-12-25" in tag and "Festessen" in tag and "Brunch" not in tag and "Möglichst bald" not in tag
    assert tag.index("Gans in den Ofen") < tag.index("Festessen") < tag.index("Spieleabend") < tag.index("Abwasch")
    assert "(Programm; alle)" in next(z for z in tag.splitlines() if "Festessen" in z)
    bald = await ida.ruf("plan_lesen", tag="bald")
    assert "Möglichst bald" in bald and "Festessen" not in bald
    meins = await ida.ruf("plan_lesen", nur_meins=True)
    assert "Rotkohl und Klöße" in meins and "Festessen" in meins and "Abwasch" not in meins
    for e in planer.eintraege(fest["nr"]):
        if e["tag"] == T3:
            planer.eintrag_aendern(fest["nr"], e["id"], {"erledigt": True})
    assert "✓" in await ida.ruf("plan_lesen", tag=T3)
    assert (await ida.ruf("plan_lesen", tag=T3, nur_offen=True)).endswith("Freitag, 2026-12-25\nNichts eingetragen.")
    assert await ida.ruf("plan_lesen", fehler=True, tag="2027-01-01") == "Dieser Tag gehört nicht zum Event."
    assert await ida.ruf("plan_lesen", fehler=True, tag="morgen") == "Das Datum ist ungültig."
    assert await ida.ruf("plan_lesen", fehler=True, unbekannt=1) == "Die Angaben konnten nicht gelesen werden."


async def test_frist_steht_am_tag_als_hinweis(ida):
    await ida.ruf("eintrag_anlegen", titel="Baum schmücken", frist=T2)
    tag = await ida.ruf("plan_lesen", tag=T2)
    assert "Frist an diesem Tag, noch offen:\n#" in tag and "spätestens Donnerstag, 2026-12-24 Baum schmücken" in tag


async def test_eintrag_lesen_und_event_ansehen(ida, fest):
    gans = await ida.ruf("eintrag_lesen", nummer=fest["eintrag"]("Gans in den Ofen")["id"])
    assert "Wann: Freitag, 2026-12-25, 10:00–14:00" in gans and "Art: Essen" in gans and "Zuständig: Karl" in gans
    assert "Unterpunkte:\n  1. ✓ Füllen\n  2. ○ Zunähen\n  3. ○ Alle 30 Minuten begießen" in gans
    assert "Kosten: 25 €" in await ida.ruf("eintrag_lesen", nummer=fest["eintrag"]("Brunch")["id"])
    assert await ida.ruf("eintrag_lesen", fehler=True, nummer=99999) == "Das gibt es nicht (mehr)."
    assert await ida.ruf("eintrag_lesen", fehler=True) == "Die Angaben konnten nicht gelesen werden."
    event = await ida.ruf("event_ansehen")
    assert "Personen: Ida, Karl, Tom, Lea" in event and "Essen (im Kalender)" in event
    assert "Die Schnelleingabe vergibt: Aufgabe" in event and "- Kosten (steht auf der Karte)" in event and "- Wer bringt mit\n" in event + "\n"


# ---- Einträge ----------------------------------------------------------------------------------------------------

async def test_eintrag_anlegen_mit_namen_statt_nummern(ida, planer, fest):
    text = await ida.ruf("eintrag_anlegen", titel="Plätzchen backen", tag=T1, uhrzeit="15:00", dauer=90, zustaendig=["tom", "Lea"],
                         art="essen", ort="Küche", notiz="Rezept von Oma", unterpunkte=["Teig", "Ausstechen"],
                         zusatzfelder={"Kosten": "12 €"})
    assert text.startswith("Angelegt:\n#") and "Wann: Mittwoch, 2026-12-23, 15:00–16:30" in text
    assert "Zuständig: Tom, Lea" in text and "Kosten: 12 €" in text and "  2. ○ Ausstechen" in text
    e = fest["eintrag"]("Plätzchen backen")
    assert e["zeit"] == {"art": "uhrzeit", "beginn": "15:00", "dauer": 90} and e["ort"] == "Küche"
    assert e["zustaendig"] == sorted([fest["personen"]["Tom"], fest["personen"]["Lea"]])
    grob = await ida.ruf("eintrag_anlegen", titel="Spaziergang", tag=T2, tageszeit="nachmittag", alle=True)
    assert "Wann: Donnerstag, 2026-12-24, nachmittags" in grob and "Zuständig: alle" in grob
    bald = await ida.ruf("eintrag_anlegen", titel="Geschenke einpacken", frist="2026-12-20")
    assert "Wann: Möglichst bald, spätestens Sonntag, 2026-12-20" in bald
    for angaben, meldung in (
        ({"titel": "X", "zustaendig": ["Unbekannt"]}, "Diese Person gehört nicht zum Event."),
        ({"titel": "X", "art": "Gibt es nicht"}, "Diese Art gibt es in diesem Event nicht."),
        ({"titel": "X", "zusatzfelder": {"Farbe": "rot"}}, "Dieses Zusatzfeld gibt es in diesem Event nicht."),
        ({"titel": "X", "tag": T1, "uhrzeit": "15:00", "tageszeit": "abend"}, "Die Zeitangabe ist ungültig."),
        ({"titel": "X", "tag": T1, "tageszeit": "mittags"}, "Die Zeitangabe ist ungültig."),
        ({"titel": "X", "tag": T1, "uhrzeit": "25:00"}, "Die Uhrzeit ist ungültig."),
        ({"titel": " "}, "Bitte einen Titel angeben."),
        ({"titel": "X", "tag": "2027-01-01"}, "Dieser Tag gehört nicht zum Event."),
    ):
        assert await ida.ruf("eintrag_anlegen", fehler=True, **angaben) == meldung


async def test_schnelleingabe(ida, fest):
    text = await ida.ruf("schnelleingabe", text="15:00 Kaffee", tag=T2)
    assert "Wann: Donnerstag, 2026-12-24, 15:00–16:00" in text and "Art: Aufgabe" in text and "Zuständig: Ida" in text
    assert fest["eintrag"]("Kaffee")["zustaendig"] == [fest["personen"]["Ida"]]
    assert "Wann: Möglichst bald" in await ida.ruf("schnelleingabe", text="Kerzen kaufen")
    assert "Wann: Möglichst bald" in await ida.ruf("schnelleingabe", text="Servietten kaufen", tag="bald")
    assert await ida.ruf("schnelleingabe", fehler=True, text="") == "Bitte einen Titel angeben."


async def test_eintrag_aendern_und_verschieben(ida, planer, fest):
    nummer = fest["eintrag"]("Gans in den Ofen")["id"]
    text = await ida.ruf("eintrag_aendern", nummer=nummer, titel="Gans braten", uhrzeit="11:00", zustaendig=["Ida", "Karl"],
                         unterpunkte=["Füllen", "Begießen"], zusatzfelder={"Kosten": "40 €"})
    assert text.startswith("Geändert:") and "11:00–15:00" in text  # die Dauer bleibt
    assert "  1. ✓ Füllen\n  2. ○ Begießen" in text and "Zuständig: Ida, Karl" in text and "Kosten: 40 €" in text
    assert "11:00–11:30" in await ida.ruf("eintrag_aendern", nummer=nummer, dauer=30)
    assert "möglichst früh" in await ida.ruf("eintrag_aendern", nummer=nummer, tageszeit="früh")
    assert await ida.ruf("eintrag_aendern", fehler=True, nummer=nummer, dauer=30) == "Die Zeitangabe ist ungültig."
    verschoben = await ida.ruf("eintrag_aendern", nummer=nummer, tag=T2)
    assert "Wann: Donnerstag, 2026-12-24, möglichst früh" in verschoben
    bald = await ida.ruf("eintrag_aendern", nummer=nummer, tag="bald", frist=T1, art="", zusatzfelder={"Kosten": ""})
    assert "Wann: Möglichst bald, spätestens Mittwoch, 2026-12-23" in bald and "Art:" not in bald and "Kosten" not in bald
    assert "spätestens" not in await ida.ruf("eintrag_aendern", nummer=nummer, frist="")
    e = planer.eintrag_lesen(fest["nr"], nummer)
    assert e["titel"] == "Gans braten" and e["tag"] is None and e["art"] is None and [p["erledigt"] for p in e["unterpunkte"]] == [True, False]
    assert await ida.ruf("eintrag_aendern", fehler=True, nummer="1") == "Die Angaben konnten nicht gelesen werden."


async def test_abhaken_und_unterpunkte(ida, planer, fest):
    nummer = fest["eintrag"]("Gans in den Ofen")["id"]
    assert (await ida.ruf("eintrag_abhaken", nummer=nummer)).startswith(f"Abgehakt:\n#{nummer} ✓")
    assert planer.eintrag_lesen(fest["nr"], nummer)["erledigt"]
    assert (await ida.ruf("eintrag_abhaken", nummer=nummer, erledigt=False)).startswith(f"Wieder offen:\n#{nummer} ○")
    assert "  2. ✓ Zunähen" in await ida.ruf("unterpunkt_abhaken", nummer=nummer, unterpunkt=2)
    assert "  3. ✓ Alle 30 Minuten begießen" in await ida.ruf("unterpunkt_abhaken", nummer=nummer, unterpunkt="alle 30 minuten begießen")
    assert "  1. ○ Füllen" in await ida.ruf("unterpunkt_abhaken", nummer=nummer, unterpunkt=1, erledigt=False)
    assert [p["erledigt"] for p in planer.eintrag_lesen(fest["nr"], nummer)["unterpunkte"]] == [False, True, True]
    assert await ida.ruf("unterpunkt_abhaken", fehler=True, nummer=nummer, unterpunkt=9) == "Das gibt es nicht (mehr)."
    assert await ida.ruf("unterpunkt_abhaken", fehler=True, nummer=nummer, unterpunkt="Salzen") == "Das gibt es nicht (mehr)."


async def test_eintrag_loeschen(ida, planer, fest):
    nummer = fest["eintrag"]("Abwasch")["id"]
    stand = planer.stand_nummer(fest["nr"])
    assert await ida.ruf("eintrag_loeschen", nummer=nummer) == "Gelöscht: Abwasch"
    assert planer.stand_nummer(fest["nr"]) == stand + 1  # die Web-App der anderen bemerkt die Änderung
    assert await ida.ruf("eintrag_loeschen", fehler=True, nummer=nummer) == "Das gibt es nicht (mehr)."


# ---- Personen, Arten, Zusatzfelder, Einstellungen ----------------------------------------------------------------

async def test_personen_verwalten(ida, planer, fest):
    assert await ida.ruf("person_hinzufuegen", name="Greta", sprache="en") == "Angelegt: Greta"
    assert await ida.ruf("person_aendern", person="greta", name="Tante Greta", sprache="de") == "Geändert: Tante Greta"
    assert [(p["name"], p["sprache"]) for p in planer.personen(fest["nr"])][-1] == ("Tante Greta", "de")
    assert await ida.ruf("person_hinzufuegen", fehler=True, name="Karl") == "Diesen Namen gibt es in diesem Event schon."
    assert await ida.ruf("person_entfernen", person="Tante Greta") == "Entfernt: Tante Greta"
    assert await ida.ruf("person_entfernen", fehler=True, person="Tante Greta") == "Diese Person gehört nicht zum Event."


async def test_wer_entfernt_wurde_hat_keinen_zugang_mehr(ida, dienst, planer, fest):
    tom = Gespraech(dienst, planer.adressen(fest["nr"], fest["personen"]["Tom"])["verbindung"])
    assert await ida.ruf("person_entfernen", person="Tom") == "Entfernt: Tom"
    assert (await dienst.post(tom.pfad, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})).status == 404


async def test_arten_verwalten(ida, planer, fest):
    assert await ida.ruf("art_anlegen", bezeichnung="Ausflug", emoji="🥾", im_kalender=False, fuer_schnelleingabe=True) == "Angelegt: Ausflug"
    ausflug = planer.arten(fest["nr"])[-1]
    assert (ausflug["emoji"], ausflug["im_kalender"]) == ("🥾", False) and planer.event_lesen(fest["nr"])["schnell_art"] == ausflug["id"]
    assert await ida.ruf("art_aendern", art="ausflug", bezeichnung="Unterwegs", im_kalender=True, fuer_schnelleingabe=False) == "Geändert: Unterwegs"
    assert planer.arten(fest["nr"])[-1]["im_kalender"] and planer.event_lesen(fest["nr"])["schnell_art"] is None
    assert await ida.ruf("art_aendern", art="Essen", fuer_schnelleingabe=True) == "Geändert: Essen"
    assert "Die Schnelleingabe vergibt: Essen" in await ida.ruf("event_ansehen")
    assert await ida.ruf("art_anlegen", fehler=True, bezeichnung="essen") == "Diese Bezeichnung gibt es in diesem Event schon."
    assert await ida.ruf("art_loeschen", art="Unterwegs") == "Gelöscht: Unterwegs"
    assert await ida.ruf("art_loeschen", fehler=True, art="Unterwegs") == "Diese Art gibt es in diesem Event nicht."


async def test_zusatzfelder_verwalten(ida, planer, fest):
    assert await ida.ruf("zusatzfeld_anlegen", bezeichnung="Dauer der Fahrt", auf_karte=True) == "Angelegt: Dauer der Fahrt"
    assert await ida.ruf("zusatzfeld_aendern", zusatzfeld="dauer der fahrt", bezeichnung="Fahrzeit", auf_karte=False) == "Geändert: Fahrzeit"
    assert planer.felder(fest["nr"])[-1] == {"id": planer.felder(fest["nr"])[-1]["id"], "bezeichnung": "Fahrzeit", "auf_karte": False}
    assert await ida.ruf("zusatzfeld_loeschen", zusatzfeld="Kosten") == "Gelöscht: Kosten"
    assert fest["eintrag"]("Brunch")["zusatz"] == {}
    assert await ida.ruf("zusatzfeld_loeschen", fehler=True, zusatzfeld="Kosten") == "Dieses Zusatzfeld gibt es in diesem Event nicht."


async def test_meine_einstellungen(ida, planer, fest):
    text = await ida.ruf("meine_einstellungen")
    kalender = planer.adressen(fest["nr"], fest["personen"]["Ida"])["kalender"]
    assert text.startswith("Name: Ida\nSprache: Deutsch\n") and f"https://paula.example/kalender/{kalender}/meins.ics" in text
    geaendert = await ida.ruf("meine_einstellungen", sprache="en", erinnerung_frist=False, name="Ida B.")
    assert geaendert.startswith("Name: Ida B.\nLanguage: English\n") and "getting close: off" in geaendert
    person = planer.person_lesen(fest["nr"], fest["personen"]["Ida"])
    assert (person["sprache"], person["erinnerung_frist"], person["erinnerung_eintrag"]) == ("en", False, True)
    assert await ida.ruf("my_settings", fehler=True, language="fr") == "This language does not exist."


# ---- Betreiber ---------------------------------------------------------------------------------------------------

async def test_betreiber_verwaltet_events(betreiber, planer):
    assert "Konnektor des Admins" in (await betreiber.frage("initialize"))["result"]["instructions"]
    assert await betreiber.ruf("events_ansehen") == "Noch kein Event angelegt."
    text = await betreiber.ruf("event_anlegen", titel="Sommerfest", erster_tag="2027-07-02", letzter_tag="2027-07-04", personen=["Mia", "Jon"])
    event = planer.events()[0]
    assert text == f"Angelegt:\n#{event['id']} Sommerfest, 2027-07-02 bis 2027-07-04\nPersonen: Mia, Jon\nLink für alle: https://paula.example/e/{event['schluessel']}"
    assert "Gartenfest, 2027-07-02 bis 2027-07-03" in await betreiber.ruf("event_aendern", event=event["id"], titel="Gartenfest", letzter_tag="2027-07-03")
    assert "Gartenfest" in await betreiber.ruf("events_ansehen")
    assert await betreiber.ruf("event_anlegen", fehler=True, titel="X", erster_tag="2027-07-02", letzter_tag="2027-07-01") == "Der letzte Tag darf nicht vor dem ersten liegen."
    assert await betreiber.ruf("event_loeschen", event=event["id"]) == "Gelöscht: Gartenfest"
    assert await betreiber.ruf("event_loeschen", fehler=True, event=event["id"]) == "Das gibt es nicht (mehr)."
    # Werkzeuge einer Person gibt es beim Betreiber nicht, und umgekehrt.
    assert (await betreiber.frage("tools/call", name="plan_lesen", arguments={}))["error"]["code"] == -32602


async def test_person_hat_die_werkzeuge_des_betreibers_nicht(ida):
    assert (await ida.frage("tools/call", name="events_ansehen", arguments={}))["error"]["code"] == -32602
    # Das Event hat der Betreiber angelegt: Ida kann weder Titel noch Zeitraum ändern noch löschen.
    verboten = "Titel und Zeitraum ändern und das Event löschen kann nur, wer es angelegt hat."
    assert await ida.ruf("event_aendern", fehler=True, titel="Meins") == verboten
    assert await ida.ruf("event_loeschen", fehler=True, event=1) == verboten


# ---- Events für alle: eine Verbindung, mehrere Events --------------------------------------------------------------

async def test_person_legt_eigenes_event_an_und_hat_es_sofort_in_der_verbindung(ida, planer, fest):
    assert "#1 Weihnachtstage" in await ida.ruf("meine_events") and "Angelegt von: dem Admin" in await ida.ruf("meine_events")
    text = await ida.ruf("event_anlegen", titel="Sommerfest", erster_tag="2027-07-02", letzter_tag="2027-07-03", personen=["Karl", "ida"])
    neu = next(e for e in planer.events() if e["titel"] == "Sommerfest")
    assert f"#{neu['id']} Sommerfest, 2027-07-02 bis 2027-07-03" in text and "Personen: Ida, Karl" in text
    assert f"https://paula.example/e/{neu['schluessel']}" in text and "Angelegt von: dir" in text
    assert [p["name"] for p in planer.personen(neu["id"])] == ["Ida", "Karl"] and neu["anleger"] == planer.personen(neu["id"])[0]["id"]
    # Dieselbe Adresse wie bisher; auch die Web-App des neuen Events zeigt sie.
    assert planer.adressen(neu["id"], neu["anleger"])["verbindung"] == ida.pfad.rsplit("/", 1)[1]
    assert "#1 „Weihnachtstage“" in (await ida.frage("initialize"))["result"]["instructions"]
    assert f"#{neu['id']} „Sommerfest“" in (await ida.frage("initialize"))["result"]["instructions"]
    # Bei zwei Events muss klar sein, welches gemeint ist: Nummer oder Titel.
    frage = await ida.ruf("plan_lesen", fehler=True)
    assert frage.startswith("Um welches Event geht es?") and "„Sommerfest“" in frage and "„Weihnachtstage“" in frage
    assert (await ida.ruf("plan_lesen", event="sommerfest")).startswith("Sommerfest, 2027-07-02 bis 2027-07-03. Es spricht Ida.")
    assert (await ida.ruf("plan_lesen", event=1)).startswith("Weihnachtstage")
    assert (await ida.ruf("plan_lesen", event="#1")).startswith("Weihnachtstage")
    assert (await ida.ruf("plan_lesen", fehler=True, event="Ostern")).startswith("Dieses Event gehört nicht zu dieser Verbindung.")
    assert (await ida.ruf("plan_lesen", fehler=True, event=999)).startswith("Dieses Event gehört nicht")
    await ida.ruf("eintrag_anlegen", event="Sommerfest", titel="Grill anheizen", tag="2027-07-02", zustaendig=["Karl"])
    grill = next(e for e in planer.eintraege(neu["id"]) if e["titel"] == "Grill anheizen")
    assert planer.personen(neu["id"])[1]["id"] in grill["zustaendig"]
    # Die Nummer eines Eintrags gibt es nur einmal; damit ist auch das Event klar.
    assert "Abgehakt" in await ida.ruf("eintrag_abhaken", nummer=grill["id"])
    assert "Bescherung" in await ida.ruf("eintrag_lesen", nummer=fest["eintrag"]("Bescherung")["id"])
    assert await ida.ruf("eintrag_lesen", fehler=True, nummer=grill["id"], event=1) == "Das gibt es nicht (mehr)."
    assert "Karl" in await ida.ruf("event_ansehen", event=neu["id"])
    # Einstellungen gelten je Event: die Kalender-Adresse ist die des gewählten Events.
    assert planer.adressen(neu["id"], neu["anleger"])["kalender"] in await ida.ruf("meine_einstellungen", event="Sommerfest")


async def test_anleger_aendert_und_loescht_andere_nicht(dienst, ida, planer, fest):
    await ida.ruf("event_anlegen", titel="Sommerfest", erster_tag="2027-07-02", letzter_tag="2027-07-03", personen=["Karl"])
    neu = next(e for e in planer.events() if e["titel"] == "Sommerfest")
    karl = Gespraech(dienst, planer.adressen(neu["id"], planer.personen(neu["id"])[1]["id"])["verbindung"])
    assert "Angelegt von: Ida" in await karl.ruf("meine_events")
    verboten = "Titel und Zeitraum ändern und das Event löschen kann nur, wer es angelegt hat."
    assert await karl.ruf("event_aendern", fehler=True, titel="Karls Fest") == verboten
    assert await karl.ruf("event_loeschen", fehler=True, event="Sommerfest") == verboten
    assert "Angelegt" in await karl.ruf("eintrag_anlegen", titel="Getränke", tag="2027-07-02")  # alles andere dürfen alle
    assert "#%d Gartenfest, 2027-07-02 bis 2027-07-04" % neu["id"] in await ida.ruf("event_aendern", event="Sommerfest", titel="Gartenfest", letzter_tag="2027-07-04")
    assert await ida.ruf("event_aendern", fehler=True, event="Gartenfest", erster_tag="2027-07-03") == "Im Plan stehen Einträge an Tagen außerhalb des neuen Zeitraums."
    assert await ida.ruf("event_loeschen", fehler=True) == "Die Angaben konnten nicht gelesen werden."  # nie ohne Angabe des Events
    assert await ida.ruf("event_loeschen", event="Gartenfest") == "Gelöscht: Gartenfest"
    assert [e["titel"] for e in planer.events()] == ["Weihnachtstage"]
    assert (await ida.ruf("plan_lesen")).startswith("Weihnachtstage")  # wieder nur ein Event: keine Angabe nötig
    assert (await dienst.post(karl.pfad, json={"jsonrpc": "2.0", "id": 1, "method": "ping"})).status == 404  # Karls Verbindung hing nur daran


async def test_event_in_bestehende_verbindung_aufnehmen(dienst, ida, betreiber, planer, fest):
    await betreiber.ruf("event_anlegen", titel="Omas Geburtstag", erster_tag="2027-03-05", letzter_tag="2027-03-06", personen=["Ida", "Greta"])
    oma = next(e for e in planer.events() if e["titel"] == "Omas Geburtstag")
    dort = {p["name"]: p["id"] for p in planer.personen(oma["id"])}
    adresse = "https://paula.example/mcp/" + planer.adressen(oma["id"], dort["Ida"])["verbindung"]
    assert "Omas Geburtstag" not in await ida.ruf("meine_events")
    assert (await ida.ruf("event_aufnehmen", fehler=True, adresse="https://paula.example/mcp/falsch")).startswith("Diese Adresse kennt der Planer nicht.")
    text = await ida.ruf("event_aufnehmen", adresse=adresse + " ")
    assert text.startswith("Aufgenommen.") and "Omas Geburtstag" in text and "Greta" in text
    assert "Omas Geburtstag" in await ida.ruf("meine_events") and "Weihnachtstage" in await ida.ruf("meine_events")
    assert (await ida.ruf("plan_lesen", event="Omas Geburtstag")).startswith("Omas Geburtstag")
    # Die Web-App des aufgenommenen Events zeigt jetzt die Adresse der einen Verbindung; die alte gilt nicht mehr.
    assert planer.adressen(oma["id"], dort["Ida"])["verbindung"] == ida.pfad.rsplit("/", 1)[1]
    assert (await dienst.post(adresse.replace("https://paula.example", ""), json={"jsonrpc": "2.0", "id": 1, "method": "ping"})).status == 404
    assert (await ida.ruf("event_aufnehmen", adresse=ida.pfad)).startswith("Aufgenommen.")  # noch einmal schadet nicht
    # Wer in einem Event schon unter einem Namen dabei ist, nimmt dort keinen zweiten auf.
    greta = planer.adressen(oma["id"], dort["Greta"])["verbindung"]
    assert await ida.ruf("event_aufnehmen", fehler=True, adresse=greta) == "Das Event „Omas Geburtstag“ ist schon in dieser Verbindung, dort unter dem Namen Ida."
    # Wird Ida aus dem ersten Event entfernt, bleibt die Verbindung mit dem anderen bestehen.
    planer.person_entfernen(fest["nr"], fest["personen"]["Ida"])
    assert (await ida.ruf("plan_lesen")).startswith("Omas Geburtstag")


async def test_betreiber_macht_eine_person_zum_anleger(ida, betreiber, planer, fest):
    assert "Angelegt von: dem Admin" in await betreiber.ruf("events_ansehen")
    assert "Angelegt von: Ida" in await betreiber.ruf("event_aendern", event=fest["nr"], anleger="ida")
    assert "Feiertage" in await ida.ruf("event_aendern", titel="Feiertage")
    assert await betreiber.ruf("event_aendern", fehler=True, event=fest["nr"], anleger="Niemand") == "Diese Person gehört nicht zum Event."
    assert "Angelegt von: dem Admin" in await betreiber.ruf("event_aendern", event=fest["nr"], anleger="")
    assert (await ida.ruf("event_aendern", fehler=True, titel="Nochmal")).startswith("Titel und Zeitraum")


async def test_mehrere_events_auf_englisch(ida, planer, fest):
    planer.person_aendern(fest["nr"], fest["personen"]["Ida"], {"sprache": "en"})
    text = await ida.ruf("add_event", titel="Summer party", erster_tag="2027-07-02", letzter_tag="2027-07-03")
    assert "Created by: you" in text and "Assigned" not in text
    assert (await ida.ruf("read_plan", fehler=True)).startswith("Which event is this about?")
    assert (await ida.ruf("read_plan", event="Summer party")).startswith("Summer party")
    neu = next(e for e in planer.events() if e["titel"] == "Summer party")
    assert [a["bezeichnung"] for a in planer.arten(neu["id"])][0] == texte.text("en", "art.programm")


async def test_email_beim_anlegen_ist_freiwillig_und_bleibt_verborgen(ida, planer, fest):
    text = await ida.ruf("event_anlegen", titel="Sommerfest", erster_tag="2027-07-02", letzter_tag="2027-07-03")
    assert "keine hinterlegt (freiwillig)" in text
    assert await ida.ruf("event_aendern", fehler=True, event="Sommerfest", email="ida") == "Die E-Mail-Adresse ist ungültig."
    text = await ida.ruf("event_aendern", event="Sommerfest", email="ida@beispiel.example")
    assert "„Link erneut schicken“: hinterlegt" in text and "ida@beispiel.example" not in text
    assert "ida@beispiel.example" not in await ida.ruf("meine_events")
    assert [e["titel"] for e in planer.events_zu_email("ida@beispiel.example")] == ["Sommerfest"]
    assert "keine hinterlegt" in await ida.ruf("event_aendern", event="Sommerfest", email="")
    werkzeuge = {w["name"]: w for w in (await ida.frage("tools/list"))["result"]["tools"]}
    assert "email" in werkzeuge["event_anlegen"]["inputSchema"]["properties"] and "email" not in werkzeuge["event_anlegen"]["inputSchema"]["required"]
    assert "event" in werkzeuge["plan_lesen"]["inputSchema"]["properties"] and "event" not in werkzeuge["meine_events"]["inputSchema"]["properties"]


# ---- Emoji: leer oder genau eines (Nachtrag 11) --------------------------------------------------------------------

async def test_emoji_wird_geprueft(ida, planer, fest):
    # GIVEN der Konnektor / WHEN ein Eintrag oder eine Art genau ein Emoji bekommt / THEN wird es gespeichert.
    await ida.ruf("eintrag_anlegen", titel="Flagge hissen", tag=T2, emoji="🇦🇹")
    assert fest["eintrag"]("Flagge hissen")["emoji"] == "🇦🇹"
    await ida.ruf("art_anlegen", bezeichnung="Ausflug", emoji="🏔️")
    assert next(a for a in planer.arten(fest["nr"]) if a["bezeichnung"] == "Ausflug")["emoji"] == "🏔️"
    # WHEN Text oder mehrere Emojis kommen / THEN lehnt er mit der Meldung aus dem Katalog ab und ändert nichts.
    meldung = texte.text("de", "fehler.emoji")
    assert meldung in await ida.ruf("eintrag_anlegen", fehler=True, titel="Zwei Emojis", tag=T2, emoji="🎉🎉")
    assert meldung in await ida.ruf("eintrag_aendern", fehler=True, nummer=fest["eintrag"]("Flagge hissen")["id"], emoji="x")
    assert meldung in await ida.ruf("art_anlegen", fehler=True, bezeichnung="Deko", emoji="ab")
    assert meldung in await ida.ruf("art_aendern", fehler=True, art="Ausflug", emoji="🎉x")
    assert fest["eintrag"]("Flagge hissen")["emoji"] == "🇦🇹"
    assert not any(e["titel"] == "Zwei Emojis" for e in planer.eintraege(fest["nr"]))
    assert not any(a["bezeichnung"] == "Deko" for a in planer.arten(fest["nr"]))
    # GIVEN ein alter Wert, der der Regel nicht genügt / WHEN über den Konnektor anderes geändert wird
    # THEN bleibt er erhalten (wie über die Web-App).
    nummer = fest["eintrag"]("Flagge hissen")["id"]
    art = next(a for a in planer.arten(fest["nr"]) if a["bezeichnung"] == "Ausflug")["id"]
    planer.db.execute("UPDATE eintraege SET emoji = 'ok' WHERE id = ?", (nummer,))
    planer.db.execute("UPDATE arten SET emoji = 'ab' WHERE id = ?", (art,))
    await ida.ruf("eintrag_aendern", nummer=nummer, titel="Flagge einholen")
    assert fest["eintrag"]("Flagge einholen")["emoji"] == "ok"
    await ida.ruf("art_aendern", art="Ausflug", bezeichnung="Wanderung")
    assert next(a for a in planer.arten(fest["nr"]) if a["id"] == art)["emoji"] == "ab"
    # THEN sagt die Beschreibung der Angabe in beiden Sprachen, dass genau ein Emoji erwartet wird.
    assert "genau ein Emoji" in texte.text("de", "konnektor.angabe.emoji.text")
    assert "exactly one emoji" in texte.text("en", "konnektor.angabe.emoji.text")


# ---- Personen-Kreise: Farbe nur Ausgabe, Emoji je Person (Issue #10) ------------------------------------------------

async def test_farbe_einer_person_ist_keine_eingabe(ida, planer, fest):
    # AC-04: GIVEN der Konnektor / WHEN `farbe` als Angabe mitkommt / THEN lehnt er ab und ändert nichts.
    abgelehnt = "Die Angaben konnten nicht gelesen werden."
    assert await ida.ruf("person_hinzufuegen", fehler=True, name="Olaf", farbe=3) == abgelehnt
    assert await ida.ruf("person_aendern", fehler=True, person="Karl", farbe=3) == abgelehnt
    assert await ida.ruf("meine_einstellungen", fehler=True, farbe=3) == abgelehnt
    assert [p["name"] for p in planer.personen(fest["nr"])] == ["Ida", "Karl", "Tom", "Lea"]
    # THEN liefert die Person Farbe und Emoji trotzdem in der Ausgabe.
    karl = planer.person_lesen(fest["nr"], fest["personen"]["Karl"])
    assert karl["farbe"] in range(8) and karl["emoji"] == ""


async def test_emoji_einer_person_ueber_den_konnektor(ida, planer, fest):
    # AC-11: GIVEN die Verbindung von Ida / WHEN Personen mit `emoji` angelegt oder geändert werden / THEN ist es gespeichert.
    assert await ida.ruf("person_hinzufuegen", name="Olaf", emoji="🦊") == "Angelegt: Olaf"
    olaf = next(p for p in planer.personen(fest["nr"]) if p["name"] == "Olaf")
    assert planer.person_lesen(fest["nr"], olaf["id"])["emoji"] == "🦊"
    assert await ida.ruf("person_aendern", person="Karl", emoji="🐻") == "Geändert: Karl"
    assert planer.person_lesen(fest["nr"], fest["personen"]["Karl"])["emoji"] == "🐻"
    await ida.ruf("meine_einstellungen", emoji="🦉")
    assert planer.person_lesen(fest["nr"], fest["personen"]["Ida"])["emoji"] == "🦉"
    # THEN nennt die Übersicht das Emoji vor dem Namen; wer keines hat, steht wie bisher da.
    event = await ida.ruf("event_ansehen")
    assert "Personen: 🦉 Ida, 🐻 Karl, Tom, Lea, 🦊 Olaf" in event
    # WHEN das Emoji geleert wird / THEN steht wieder nur der Name da.
    await ida.ruf("person_aendern", person="Olaf", emoji="")
    assert planer.person_lesen(fest["nr"], olaf["id"])["emoji"] == ""
    assert "Lea, Olaf" in await ida.ruf("event_ansehen")


async def test_emoji_einer_person_wird_geprueft(ida, planer, fest):
    # AC-11: WHEN Text oder zwei Emojis kommen / THEN lehnt der Konnektor mit der Meldung aus dem Katalog ab und ändert nichts.
    meldung = texte.text("de", "fehler.emoji")
    assert await ida.ruf("person_hinzufuegen", fehler=True, name="Mia", emoji="ab") == meldung
    assert await ida.ruf("person_hinzufuegen", fehler=True, name="Jonas", emoji="🦊🦊") == meldung
    assert await ida.ruf("person_aendern", fehler=True, person="Karl", emoji="ab") == meldung
    assert await ida.ruf("meine_einstellungen", fehler=True, emoji="🎉🎉") == meldung
    assert [p["name"] for p in planer.personen(fest["nr"])] == ["Ida", "Karl", "Tom", "Lea"]
    assert all(p["emoji"] == "" for p in planer.personen(fest["nr"]))


def test_werkzeuge_fuer_personen_nennen_die_angabe_emoji_in_beiden_sprachen():
    # AC-11: THEN führen die Werkzeuge für Personen und „Meine Einstellungen“ die Angabe `emoji`, Deutsch und Englisch.
    for sprache, namen in (("de", ("person_hinzufuegen", "person_aendern", "meine_einstellungen")),
                           ("en", ("add_person", "change_person", "my_settings"))):
        werkzeuge = {w["name"]: w for w in konnektor.werkzeuge(sprache)}
        for name in namen:
            eigenschaften = werkzeuge[name]["inputSchema"]["properties"]
            assert "emoji" in eigenschaften, (sprache, name)
            assert eigenschaften["emoji"]["description"] == texte.text(sprache, "konnektor.angabe.emoji.text")
            assert "emoji" not in werkzeuge[name]["inputSchema"]["required"]
            assert "farbe" not in eigenschaften and "colour" not in eigenschaften and "color" not in eigenschaften


# ---- Änderungsverlauf je Eintrag (Issue #11) -----------------------------------------------------------------------

async def test_verlauf_nennt_die_person_der_verbindung_und_claude(ida, planer, fest):
    # AC-38: GIVEN die Verbindung von Ida / WHEN Claude anlegt, ändert, abhakt, einen Unterpunkt abhakt
    # THEN trägt jede Zeile des Verlaufs Ida mit der Quelle „claude“.
    await ida.ruf("eintrag_anlegen", titel="Kaffee", tag=T2, uhrzeit="15:00", unterpunkte=["Tassen", "Kuchen"])
    nummer = fest["eintrag"]("Kaffee")["id"]
    await ida.ruf("eintrag_aendern", nummer=nummer, titel="Kaffee und Kuchen")
    await ida.ruf("eintrag_abhaken", nummer=nummer)
    await ida.ruf("unterpunkt_abhaken", nummer=nummer, unterpunkt="Tassen")
    zeilen = planer.verlauf(fest["nr"], nummer)["aenderungen"]
    assert [z["art"] for z in zeilen] == ["geaendert", "geaendert", "geaendert", "angelegt"]  # neueste zuerst
    for zeile in zeilen:
        assert (zeile["person"], zeile["name"], zeile["quelle"]) == (fest["personen"]["Ida"], "Ida", "claude")
    # WHEN die Schnelleingabe genutzt wird / THEN gilt dasselbe.
    await ida.ruf("schnelleingabe", text="Kerzen kaufen")
    kerzen = planer.verlauf(fest["nr"], fest["eintrag"]("Kerzen kaufen")["id"])["aenderungen"]
    assert [(z["art"], z["person"], z["name"], z["quelle"]) for z in kerzen] == [("angelegt", fest["personen"]["Ida"], "Ida", "claude")]
    # THEN nennt auch der Eintrag selbst die letzte Änderung so.
    zuletzt = planer.eintrag_lesen(fest["nr"], nummer)["zuletzt"]
    assert (zuletzt["person"], zuletzt["name"], zuletzt["quelle"]) == (fest["personen"]["Ida"], "Ida", "claude")


async def test_verlauf_unterscheidet_app_und_claude(dienst, ida, planer, fest):
    # AC-18: GIVEN Karl ändert einen Eintrag in der App und später Claude über die Verbindung von Tom
    # WHEN der Verlauf gelesen wird / THEN steht oben Tom mit Quelle „claude“, darunter Karl mit Quelle „app“.
    nummer = fest["eintrag"]("Abwasch")["id"]
    planer.eintrag_aendern(fest["nr"], nummer, {"ort": "Küche"}, durch=(fest["personen"]["Karl"], "app"))
    tom = Gespraech(dienst, planer.adressen(fest["nr"], fest["personen"]["Tom"])["verbindung"])
    await tom.ruf("eintrag_aendern", nummer=nummer, ort="Spülküche")
    zeilen = planer.verlauf(fest["nr"], nummer)["aenderungen"]
    assert [(z["person"], z["name"], z["quelle"]) for z in zeilen[:2]] == [
        (fest["personen"]["Tom"], "Tom", "claude"), (fest["personen"]["Karl"], "Karl", "app")]
    # Lesen über den Konnektor schreibt keine Zeile.
    await ida.ruf("eintrag_lesen", nummer=nummer)
    await ida.ruf("plan_lesen")
    assert len(planer.verlauf(fest["nr"], nummer)["aenderungen"]) == len(zeilen)


async def test_eintrag_lesen_endet_mit_der_letzten_aenderung(ida, planer, fest, monkeypatch):
    # AC-35, Test 3 der Spec: GIVEN Claude ändert über die Verbindung von Ida einen Eintrag (feste Uhr)
    # WHEN `eintrag_lesen` gerufen wird / THEN endet der Text mit „Zuletzt geändert: Ida, Zeitpunkt (Weltzeit)“.
    monkeypatch.setattr("paula.speicher._jetzt", lambda: "2026-12-06T10:00:00Z")
    nummer = fest["eintrag"]("Gans in den Ofen")["id"]
    await ida.ruf("eintrag_aendern", nummer=nummer, ort="Küche")
    gans = await ida.ruf("eintrag_lesen", nummer=nummer)
    assert "Unterpunkte:\n  1. ✓ Füllen" in gans  # der bisherige Text bleibt, die Zeile kommt dahinter
    letzte = gans.splitlines()[-1]
    assert letzte.startswith("Zuletzt geändert: Ida, ") and letzte.endswith("(Weltzeit)")
    assert ("2026" in letzte or "6.12." in letzte) and "10:00" in letzte
    # Auch die Antwort auf die Änderung selbst endet so.
    geaendert = await ida.ruf("eintrag_abhaken", nummer=nummer)
    assert geaendert.splitlines()[-1].startswith("Zuletzt geändert: Ida, ")


async def test_eintrag_lesen_nennt_bei_alten_eintraegen_das_anlegen(ida, planer, fest):
    # AC-35: GIVEN ein Eintrag ohne Verlaufszeile (aus der Zeit vor dem Verlauf)
    # WHEN `eintrag_lesen` gerufen wird / THEN fehlt die Zeile nicht stumm, sondern nennt „Angelegt am …“.
    nummer = fest["eintrag"]("Bescherung")["id"]
    assert (await ida.ruf("eintrag_lesen", nummer=nummer)).splitlines()[-1].startswith(("Zuletzt geändert", "Angelegt"))
    planer.db.execute("DELETE FROM aenderungen WHERE eintrag_id = ?", (nummer,))
    assert planer.eintrag_lesen(fest["nr"], nummer)["zuletzt"] is None
    text = await ida.ruf("eintrag_lesen", nummer=nummer)
    letzte = text.splitlines()[-1]
    assert letzte.startswith("Angelegt am ") and "Zuletzt geändert" not in text
    assert planer.eintrag_lesen(fest["nr"], nummer)["erstellt"][:4] in letzte  # das Jahr des Anlegens steht dabei


def test_werkzeug_eintrag_verlauf_steht_in_der_liste():
    # AC-36: GIVEN die Werkzeugliste / THEN enthält sie `eintrag_verlauf` (englisch `entry_history`) mit der
    # Pflichtangabe `nummer`, als reines Lese-Werkzeug; die Version des Konnektors bleibt „1“.
    assert konnektor.VERSION == "1"
    for sprache, name, lesen, nummer in (("de", "eintrag_verlauf", "eintrag_lesen", "nummer"), ("en", "entry_history", "read_entry", "number")):
        werkzeuge = {w["name"]: w for w in konnektor.werkzeuge(sprache)}
        assert name in werkzeuge, sprache
        verlauf = werkzeuge[name]
        assert verlauf["inputSchema"]["required"] == [nummer]
        assert set(verlauf["inputSchema"]["properties"]) == set(werkzeuge[lesen]["inputSchema"]["properties"])  # Nummer und Event
        assert verlauf["annotations"] == werkzeuge[lesen]["annotations"] == {"readOnlyHint": True, "destructiveHint": False}
        assert verlauf["title"] and verlauf["description"] != werkzeuge[lesen]["description"]
    assert not any(n in ("eintrag_verlauf", "entry_history") for w in konnektor.werkzeuge("de", True) for n in [w["name"]])


async def test_eintrag_verlauf_zeigt_die_aenderungen_in_worten(ida, planer, fest):
    # AC-36: GIVEN ein Eintrag, den Claude über Idas Verbindung angelegt, umbenannt und abgehakt hat
    # WHEN `eintrag_verlauf` gerufen wird / THEN stehen die Änderungen da, neueste zuerst, mit Person, „über Claude“,
    # Weltzeit und den Angaben in Worten.
    await ida.ruf("eintrag_anlegen", titel="Kaffee", tag=T2, uhrzeit="15:00")
    nummer = fest["eintrag"]("Kaffee")["id"]
    await ida.ruf("eintrag_aendern", nummer=nummer, titel="Kaffee und Kuchen")
    await ida.ruf("eintrag_abhaken", nummer=nummer)
    stand = planer.stand_nummer(fest["nr"])
    text = await ida.ruf("eintrag_verlauf", nummer=nummer)
    assert "„Kaffee“ → „Kaffee und Kuchen“" in text and "Abgehakt" in text
    assert text.index("Abgehakt") < text.index("„Kaffee“ → „Kaffee und Kuchen“")  # neueste zuerst
    assert text.count("Ida") >= 3 and text.count("über Claude") >= 3 and "Weltzeit" in text
    assert planer.stand_nummer(fest["nr"]) == stand  # nur gelesen
    # GIVEN eine Änderung über die App / THEN steht dort der Name ohne „über Claude“.
    planer.eintrag_aendern(fest["nr"], nummer, {"ort": "Wohnzimmer"}, durch=(fest["personen"]["Karl"], "app"))
    text = await ida.ruf("eintrag_verlauf", nummer=nummer)
    oben = next(z for z in text.splitlines() if "Karl" in z)
    assert "über Claude" not in oben and text.index("Karl") < text.index("Abgehakt")
    assert await ida.ruf("eintrag_verlauf", fehler=True, nummer=99999) == "Das gibt es nicht (mehr)."
    assert await ida.ruf("eintrag_verlauf", fehler=True) == "Die Angaben konnten nicht gelesen werden."


async def test_letzte_aenderung_und_verlauf_auf_englisch(ida, planer, fest, monkeypatch):
    # AC-37: GIVEN die Verbindung steht auf Englisch / WHEN Eintrag und Verlauf gelesen werden
    # THEN kommen Beschriftungen, Werkzeugbeschreibung und Verlaufstexte auf Englisch.
    monkeypatch.setattr("paula.speicher._jetzt", lambda: "2026-12-06T10:00:00Z")
    planer.person_aendern(fest["nr"], fest["personen"]["Ida"], {"sprache": "en"})
    await ida.ruf("add_entry", titel="Coffee", tag=T2, uhrzeit="15:00")
    nummer = fest["eintrag"]("Coffee")["id"]
    await ida.ruf("change_entry", number=nummer, titel="Coffee and cake")
    await ida.ruf("check_off_entry", number=nummer)
    letzte = (await ida.ruf("read_entry", number=nummer)).splitlines()[-1]
    assert letzte.startswith("Last changed") and "Ida" in letzte and "UTC" in letzte and "10:00" in letzte
    assert "Weltzeit" not in letzte and "Zuletzt geändert" not in letzte
    text = await ida.ruf("entry_history", number=nummer)
    assert "via Claude" in text and "UTC" in text and "Ida" in text
    assert "“Coffee” → “Coffee and cake”" in text
    for deutsch in ("Zuletzt geändert", "über Claude", "Abgehakt", "Weltzeit", "Angelegt", "Titel"):
        assert deutsch not in text, deutsch
    assert text == await ida.ruf("eintrag_verlauf", nummer=nummer)  # die deutschen Namen gelten weiter, die Antwort ist englisch
    # Alt-Eintrag ohne Verlaufszeile: auch „Angelegt am …“ gibt es auf Englisch.
    alt = fest["eintrag"]("Bescherung")["id"]
    planer.db.execute("DELETE FROM aenderungen WHERE eintrag_id = ?", (alt,))
    letzte = (await ida.ruf("read_entry", number=alt)).splitlines()[-1]
    assert "Angelegt" not in letzte and letzte.startswith("Created")
    # Die Beschreibung des Werkzeugs ist in der Liste der Verbindung englisch.
    werkzeuge = {w["name"]: w for w in (await ida.frage("tools/list"))["result"]["tools"]}
    assert "entry_history" in werkzeuge and "eintrag_verlauf" not in werkzeuge
    assert werkzeuge["entry_history"]["description"] == texte.text("en", "konnektor.werkzeug.eintrag_verlauf.text")
    assert werkzeuge["entry_history"]["description"] != texte.text("de", "konnektor.werkzeug.eintrag_verlauf.text")


async def test_eintrag_lesen_nennt_bei_nur_angelegten_eintraegen_wer_angelegt_hat(ida, planer, fest, monkeypatch):
    # AC-35: GIVEN ein Eintrag, der seit der Anlage nicht geändert wurde / WHEN `eintrag_lesen` gerufen wird
    # THEN steht „Angelegt von …“ (wie in der App), nicht „Zuletzt geändert“; ohne Person „Angelegt am …“.
    monkeypatch.setattr("paula.speicher._jetzt", lambda: "2026-12-06T10:00:00Z")
    text = await ida.ruf("eintrag_anlegen", titel="Kerzen", tag=T2)
    letzte = text.splitlines()[-1]
    assert letzte == "Angelegt von Ida, über Claude, 2026-12-06 10:00 (Weltzeit)" and "Zuletzt geändert" not in text
    nummer = fest["eintrag"]("Kerzen")["id"]
    planer.eintrag_anlegen(fest["nr"], {"titel": "Laterne", "tag": T2}, durch=(fest["personen"]["Karl"], "app"))
    laterne = fest["eintrag"]("Laterne")["id"]
    assert (await ida.ruf("eintrag_lesen", nummer=laterne)).splitlines()[-1] == "Angelegt von Karl, 2026-12-06 10:00 (Weltzeit)"
    ohne = planer.eintrag_anlegen(fest["nr"], {"titel": "Sterne", "tag": T2})["id"]
    assert (await ida.ruf("eintrag_lesen", nummer=ohne)).splitlines()[-1] == "Angelegt am 2026-12-06"
    # Englisch gleichwertig.
    planer.person_aendern(fest["nr"], fest["personen"]["Ida"], {"sprache": "en"})
    assert (await ida.ruf("read_entry", number=nummer)).splitlines()[-1] == "Created by Ida, via Claude, 2026-12-06 10:00 UTC"
    assert (await ida.ruf("read_entry", number=ohne)).splitlines()[-1] == "Created on 2026-12-06"


# ---- Kalender-Abo: Arten je Person (Issue #22) ---------------------------------------------------------------------

def _im_abo(planer, fest, name="Ida"):
    """Welche Arten (nach Emoji der Art bzw. „ohne“) im Abo der Person vorkommen."""
    from paula import kalender

    nr = fest["nr"]
    text = kalender.erzeugen(planer, [(nr, fest["personen"][name])], False).replace("\r\n ", "")
    titel = {e["titel"]: e for e in planer.eintraege(nr)}
    arten = {a["id"]: a["bezeichnung"] for a in planer.arten(nr)}
    gefunden = set()
    for zeile in re.findall(r"^SUMMARY:(.*)\r$", text, re.MULTILINE):
        eintrag = next(e for t, e in titel.items() if t in zeile)
        gefunden.add(arten.get(eintrag["art"], "ohne"))
    return gefunden


def _zeilen_zum_kalender(text, zeigt, fehlt, davor):
    """Die zwei Zeilen zur Wahl stehen direkt nach der Zeile zur Erinnerung an Fristen."""
    zeilen = text.split("\n")
    stelle = next(i for i, z in enumerate(zeilen) if z.startswith(davor))
    return zeilen[stelle + 1:stelle + 3] == [zeigt, fehlt]


def test_meine_einstellungen_fuehrt_die_angaben_zum_kalender():
    # AC-18: GIVEN die Werkzeugliste in Deutsch und in Englisch / THEN trägt „Meine Einstellungen“ die Angaben
    # `kalender_zeigen` und `kalender_ausblenden` bzw. `calendar_show` und `calendar_hide` als Listen von Texten,
    # beschrieben in der Sprache der Verbindung; die Zahl der Werkzeuge bleibt 25 und die Version „1“.
    assert konnektor.VERSION == "1" and len(konnektor.WERKZEUGE) == 25 and len(konnektor.BETREIBER_WERKZEUGE) == 4
    wortlaut = {
        ("de", "kalender_zeigen"): "Arten (mit ihrer Bezeichnung), deren Einträge in meinem Kalender-Abo dieses Events erscheinen sollen. "
                                   "„ohne Art“ steht für Einträge ohne Art.",
        ("de", "kalender_ausblenden"): "Arten (mit ihrer Bezeichnung), deren Einträge in meinem Kalender-Abo dieses Events nicht erscheinen "
                                       "sollen. „ohne Art“ steht für Einträge ohne Art.",
        ("en", "calendar_show"): "Types (by name) whose entries should appear in my calendar subscription for this event. "
                                 "“no type” stands for entries without a type.",
        ("en", "calendar_hide"): "Types (by name) whose entries should not appear in my calendar subscription for this event. "
                                 "“no type” stands for entries without a type."}
    for sprache, werkzeug, angaben in (("de", "meine_einstellungen", ("kalender_zeigen", "kalender_ausblenden")),
                                       ("en", "my_settings", ("calendar_show", "calendar_hide"))):
        liste = konnektor.werkzeuge(sprache)
        assert len(liste) == 25
        schema = next(w for w in liste if w["name"] == werkzeug)["inputSchema"]
        for angabe in angaben:
            assert angabe in schema["properties"], (sprache, angabe)
            assert schema["properties"][angabe] == {"type": "array", "items": {"type": "string"}, "description": wortlaut[sprache, angabe]}
            assert angabe not in schema["required"]
        # Nur „Meine Einstellungen“ trägt sie.
        assert not [w["name"] for w in liste if w["name"] != werkzeug and set(angaben) & set(w["inputSchema"]["properties"])]
        assert not [w["name"] for w in konnektor.werkzeuge(sprache, True) if set(angaben) & set(w["inputSchema"]["properties"])]
    assert texte.text("de", "konnektor.werkzeug.einstellungen.text") == (
        "Zeigt die eigenen Einstellungen (Name, Sprache, Erinnerungen), welche Arten in meinem Kalender-Abo erscheinen und die "
        "Adressen für das Kalender-Abo; ändert, was mitgegeben wird.")
    assert texte.text("en", "konnektor.werkzeug.einstellungen.text") == (
        "Shows your own settings (name, language, reminders), which types appear in your calendar subscription and the "
        "addresses for the calendar subscription; changes whatever is passed along.")


async def test_meine_einstellungen_nennen_die_wahl_fuer_den_kalender(ida, planer, fest):
    # AC-19: GIVEN die Verbindung von Ida ohne eigene Wahl / WHEN „Meine Einstellungen“ ohne Angaben aufgerufen wird /
    # THEN nennt die Antwort, was im Abo erscheint und was nicht; sind alle Arten und „ohne Art“ gewählt, steht bei
    # „erscheinen nicht“ das Wort „keine“ bzw. „none“.
    nr, ich = fest["nr"], fest["personen"]["Ida"]
    text = await ida.ruf("meine_einstellungen")
    assert _zeilen_zum_kalender(text, "Im Kalender-Abo erscheinen aus diesem Event: Programm, Essen",
                                "Im Kalender-Abo erscheinen nicht: Einkauf, Aufgabe, Einträge ohne Art", "Erinnerung, wenn eine Frist näherrückt: "), text
    assert text.startswith("Name: Ida\nSprache: Deutsch\n") and text.count("Kalender-Abo für") == 4
    alle = {str(a["id"]): True for a in planer.arten(nr)}
    planer.kalender_wahl_setzen(nr, ich, {"arten": alle, "ohne_art": True})
    text = await ida.ruf("meine_einstellungen")
    assert _zeilen_zum_kalender(text, "Im Kalender-Abo erscheinen aus diesem Event: Programm, Essen, Einkauf, Aufgabe, Einträge ohne Art",
                                "Im Kalender-Abo erscheinen nicht: keine", "Erinnerung, wenn eine Frist näherrückt: "), text
    planer.kalender_wahl_setzen(nr, ich, {"arten": {nummer: False for nummer in alle}, "ohne_art": False})
    text = await ida.ruf("meine_einstellungen")
    assert _zeilen_zum_kalender(text, "Im Kalender-Abo erscheinen aus diesem Event: keine",
                                "Im Kalender-Abo erscheinen nicht: Programm, Essen, Einkauf, Aufgabe, Einträge ohne Art",
                                "Erinnerung, wenn eine Frist näherrückt: "), text
    # Englisch: dieselben Zeilen in der Sprache der Verbindung (die Bezeichnungen der Arten bleiben, wie sie im Event heißen).
    planer.person_aendern(nr, ich, {"sprache": "en"})
    text = await ida.ruf("my_settings")
    assert _zeilen_zum_kalender(text, "In the calendar subscription from this event: none",
                                "Not in the calendar subscription: Programm, Essen, Einkauf, Aufgabe, Entries without a type",
                                "Reminder when a deadline is getting close: "), text
    planer.kalender_wahl_setzen(nr, ich, {"arten": alle, "ohne_art": True})
    text = await ida.ruf("my_settings")
    assert _zeilen_zum_kalender(text, "In the calendar subscription from this event: Programm, Essen, Einkauf, Aufgabe, Entries without a type",
                                "Not in the calendar subscription: none", "Reminder when a deadline is getting close: "), text
    # Karl hat seine eigene Wahl: die Vorgabe.
    karl = Gespraech(ida.dienst, planer.adressen(nr, fest["personen"]["Karl"])["verbindung"])
    assert "Im Kalender-Abo erscheinen nicht: Einkauf, Aufgabe, Einträge ohne Art" in await karl.ruf("meine_einstellungen")


async def test_meine_einstellungen_aendern_die_wahl_ueber_bezeichnungen(ida, planer, fest):
    # AC-20, Test 4 des Testplans: GIVEN die Verbindung von Ida / WHEN sie `kalender_zeigen: ["einkauf", "OHNE ART"]`
    # und `kalender_ausblenden: ["Programm"]` schickt / THEN erscheinen im Abo Einkauf und Einträge ohne Art, Programm
    # nicht; die Antwort nennt den neuen Stand; mit den englischen Namen und „no type“ geht dasselbe; ohne diese
    # Angaben bleibt „Meine Einstellungen“ wie bisher.
    nr, ich = fest["nr"], fest["personen"]["Ida"]
    planer.eintrag_anlegen(nr, {"titel": "Noch ohne Art", "tag": T2, "alle": True})
    assert _im_abo(planer, fest) == {"Programm", "Essen"}
    stand = planer.stand_nummer(nr)
    text = await ida.ruf("meine_einstellungen", kalender_zeigen=["einkauf", "OHNE ART"], kalender_ausblenden=["Programm"])
    assert _zeilen_zum_kalender(text, "Im Kalender-Abo erscheinen aus diesem Event: Essen, Einkauf, Einträge ohne Art",
                                "Im Kalender-Abo erscheinen nicht: Programm, Aufgabe", "Erinnerung, wenn eine Frist näherrückt: "), text
    assert _im_abo(planer, fest) == {"Essen", "Einkauf", "ohne"}
    assert _im_abo(planer, fest, "Karl") == {"Programm", "Essen"} and planer.stand_nummer(nr) == stand
    wahl = planer.kalender_wahl(nr, ich)
    assert [a["zeigen"] for a in wahl["arten"]] == [False, True, True, False] and wahl["ohne_art"] is True
    # Nur eine der beiden Angaben; die englischen Namen und Wörter gelten auch in einer deutschen Verbindung.
    text = await ida.ruf("meine_einstellungen", calendar_hide=["No Type", "essen"])
    assert "Im Kalender-Abo erscheinen aus diesem Event: Einkauf\n" in text and _im_abo(planer, fest) == {"Einkauf"}
    text = await ida.ruf("my_settings", calendar_show=["Programm", "Aufgabe"], calendar_hide=["Einkauf"])
    assert "Im Kalender-Abo erscheinen nicht: Essen, Einkauf, Einträge ohne Art" in text and _im_abo(planer, fest) == {"Programm", "Aufgabe"}
    # Zusammen mit anderen Angaben: beides wird gesetzt, die Antwort kommt in der neuen Sprache.
    text = await ida.ruf("meine_einstellungen", sprache="en", erinnerung_frist=False, kalender_zeigen=["ohne Art"])
    assert text.startswith("Name: Ida\nLanguage: English\n") and "getting close: off\n" in text
    assert "In the calendar subscription from this event: Programm, Aufgabe, Entries without a type\n" in text
    assert planer.kalender_wahl(nr, ich)["ohne_art"] is True and planer.person_lesen(nr, ich)["erinnerung_frist"] is False
    # Leere Listen ändern nichts.
    vorher = planer.kalender_wahl(nr, ich)
    await ida.ruf("my_settings", calendar_show=[], calendar_hide=[])
    assert planer.kalender_wahl(nr, ich) == vorher
    # Ohne diese Angaben bleibt alles beim Alten: Name, Sprache, Erinnerungen, Adressen.
    text = await ida.ruf("my_settings", name="Ida B.")
    kalender = planer.adressen(nr, ich)["kalender"]
    assert text.startswith("Name: Ida B.\nLanguage: English\n") and f"https://paula.example/kalender/{kalender}/meins.ics" in text
    assert planer.kalender_wahl(nr, ich) == vorher


async def test_eine_art_namens_ohne_art_hat_vorrang(ida, planer, fest):
    # Spec, Konnektor „Wirkung“: Das Wort „ohne Art“ steht für Einträge ohne Art; eine Art, die wirklich so heißt, hat Vorrang.
    nr, ich = fest["nr"], fest["personen"]["Ida"]
    echte = planer.art_anlegen(nr, {"bezeichnung": "Ohne Art", "emoji": "❔", "im_kalender": False})
    text = await ida.ruf("meine_einstellungen", kalender_zeigen=["ohne art"])
    wahl = planer.kalender_wahl(nr, ich)
    assert next(a for a in wahl["arten"] if a["id"] == echte["id"])["zeigen"] is True and wahl["ohne_art"] is False
    assert "Im Kalender-Abo erscheinen aus diesem Event: Programm, Essen, Ohne Art\n" in text
    # Das englische Wort meint weiter die Einträge ohne Art.
    await ida.ruf("meine_einstellungen", kalender_zeigen=["no type"])
    assert planer.kalender_wahl(nr, ich)["ohne_art"] is True


async def test_meine_einstellungen_fehler_bei_der_wahl_aendern_nichts(ida, planer, fest):
    # AC-21: GIVEN ein Aufruf mit einer unbekannten Bezeichnung (`art_unbekannt`) oder mit derselben Bezeichnung in
    # beiden Listen (`eingabe`) und zugleich einem neuen Namen / WHEN er ausgeführt wird / THEN antwortet er mit dem
    # Fehlertext der Verbindungssprache, und weder die Wahl noch der Name haben sich geändert.
    nr, ich = fest["nr"], fest["personen"]["Ida"]
    planer.kalender_wahl_setzen(nr, ich, {"arten": {str(planer.arten(nr)[3]["id"]): True}})
    wahl, person = planer.kalender_wahl(nr, ich), planer.person_lesen(nr, ich)
    unbekannt, eingabe = "Diese Art gibt es in diesem Event nicht.", "Die Angaben konnten nicht gelesen werden."
    for angaben, meldung in (({"kalender_zeigen": ["Einkauf", "Gibt es nicht"]}, unbekannt), ({"kalender_ausblenden": ["Programm", "Deko"]}, unbekannt),
                             ({"kalender_zeigen": ["Einkauf"], "kalender_ausblenden": ["Essen", "Feuerwerk"]}, unbekannt),
                             ({"kalender_zeigen": ["Einkauf", "Programm"], "kalender_ausblenden": ["Programm"]}, eingabe),
                             ({"kalender_zeigen": ["Einkauf"], "kalender_ausblenden": ["einkauf"]}, eingabe),
                             ({"kalender_zeigen": ["Einkauf", "ohne Art"], "kalender_ausblenden": ["ohne Art"]}, eingabe),
                             ({"kalender_zeigen": "Einkauf"}, eingabe), ({"kalender_zeigen": ["Einkauf", 7]}, eingabe)):
        assert await ida.ruf("meine_einstellungen", fehler=True, name="Ida B.", sprache="en", erinnerung_eintrag=False, **angaben) == meldung, angaben
        assert planer.kalender_wahl(nr, ich) == wahl and planer.person_lesen(nr, ich) == person, angaben
    # Umgekehrt: Ein Fehler in den anderen Angaben lässt auch die Wahl, wie sie ist.
    assert await ida.ruf("meine_einstellungen", fehler=True, sprache="fr", kalender_zeigen=["Einkauf"]) == "Diese Sprache gibt es nicht."
    assert planer.kalender_wahl(nr, ich) == wahl
    # In einer englischen Verbindung kommt der Fehlertext auf Englisch.
    planer.person_aendern(nr, ich, {"sprache": "en"})
    assert await ida.ruf("my_settings", fehler=True, calendar_show=["Nothing like it"]) == "This type does not exist in this event."
    assert planer.kalender_wahl(nr, ich) == wahl


# ---- Symbol je Event (Issue #60) -----------------------------------------------------------------------------------

async def test_symbol_ueber_den_konnektor_setzen_und_lesen(dienst, ida, betreiber, planer, fest):
    # AC-12, AC-13
    await ida.ruf("event_anlegen", titel="Gartenfest", erster_tag="2027-07-02", letzter_tag="2027-07-03", personen=["Karl"])
    neu = next(e for e in planer.events() if e["titel"] == "Gartenfest")
    karl = Gespraech(dienst, planer.adressen(neu["id"], planer.personen(neu["id"])[1]["id"])["verbindung"])
    assert "Symbol:" not in await karl.ruf("meine_events")
    assert "Symbol: 🌻" in await karl.ruf("event_aendern", emoji="🌻")
    assert planer.event_lesen(neu["id"])["emoji"] == "🌻"
    assert "Symbol: 🌻" in await karl.ruf("meine_events")
    verboten = "Titel und Zeitraum ändern und das Event löschen kann nur, wer es angelegt hat."
    assert await karl.ruf("event_aendern", fehler=True, emoji="🎄", titel="Karls Fest") == verboten
    assert (planer.event_lesen(neu["id"])["emoji"], planer.event_lesen(neu["id"])["titel"]) == ("🌻", "Gartenfest")
    assert texte.text("de", "fehler.emoji") in await karl.ruf("event_aendern", fehler=True, emoji="abc")
    text = await betreiber.ruf("event_aendern", event=neu["id"], emoji="🎄", titel="Winterfest")
    assert "Winterfest" in text and "Symbol: 🎄" in text
    assert "Symbol: 🎄" in await betreiber.ruf("events_ansehen")
    assert texte.text("de", "fehler.emoji") in await betreiber.ruf("event_aendern", fehler=True, event=neu["id"], emoji="🎄🌻")
    await betreiber.ruf("event_aendern", event=neu["id"], emoji="")
    assert "Symbol:" not in await ida.ruf("meine_events")


# ---- Link ersetzen (Issue #84) -----------------------------------------------------------------------------------

async def test_link_ersetzen_loest_betroffene_verbindungen_auf(dienst, planer, fest):
    nr, wer = fest["nr"], fest["personen"]
    planer.event_aendern(nr, {"anleger": wer["Ida"]})
    feier = {"erster_tag": "2027-07-02", "letzter_tag": "2027-07-03"}
    garten = planer.event_anlegen_durch(nr, wer["Ida"], {"titel": "Gartenfest", **feier})  # hängt an Idas Verbindung
    oma = planer.event_anlegen({"titel": "Omas Geburtstag", "personen": ["Greta"], **feier})
    [greta] = [p["id"] for p in planer.personen(oma["id"])]
    planer.event_aufnehmen(nr, wer["Karl"], planer.adressen(oma["id"], greta)["verbindung"])  # Greta hängt an Karl
    fremd = planer.event_anlegen({"titel": "Fremdes Fest", "personen": ["Mia"], **feier})
    [mia] = [p["id"] for p in planer.personen(fremd["id"])]
    leute = [(nr, p) for p in wer.values()] + [(garten["id"], garten["ich"]), (oma["id"], greta)]
    alt = {planer.adressen(*p)["verbindung"] for p in leute}
    mia_vorher = planer.adressen(fremd["id"], mia)

    async def ping(schluessel):
        return (await dienst.post("/mcp/" + schluessel, json={"jsonrpc": "2.0", "id": 1, "method": "ping"})).status

    planer.link_ersetzen(nr, wer["Ida"])
    for schluessel in alt:
        assert await ping(schluessel) == 404
    neu = [planer.adressen(*p)["verbindung"] for p in leute]
    assert len(set(neu)) == len(leute) and not set(neu) & alt  # jede Person eine eigene neue
    for schluessel in neu:
        assert await ping(schluessel) == 200
    assert planer.adressen(fremd["id"], mia) == mia_vorher
    belegt = planer.db.execute("SELECT COUNT(DISTINCT verbindung_id) FROM personen").fetchone()[0]
    assert planer.db.execute("SELECT COUNT(*) FROM verbindungen").fetchone()[0] == belegt


# ---- Anmeldung für Claude (#78, Teil A2) --------------------------------------------------------------------------

from tests import anmelden as oauth  # noqa: E402

_WARUM = f'Bearer resource_metadata="{oauth.BASIS}/.well-known/oauth-protected-resource/mcp"'


@pytest.fixture
async def mit_anmeldung(aiohttp_client, planer):
    einstellungen = Einstellungen(daten=":memory:", adresse=oauth.BASIS, betreiber_schluessel=BETREIBER, anmeldung=True)
    return await aiohttp_client(app_bauen(einstellungen, planer))


async def test_bearer_zugang(mit_anmeldung, planer, fest):
    dienst = mit_anmeldung
    ida = fest["personen"]["Ida"]
    tokens = await oauth.anmelden(dienst, planer, fest["nr"], ida)
    per_adresse = Gespraech(dienst, planer.adressen(fest["nr"], ida)["verbindung"])
    angemeldet = Gespraech(dienst, None, bearer=tokens["access_token"])
    # Ein gültiger Bearer erreicht dieselben Events wie die Adresse der Verbindung.
    hallo = (await angemeldet.frage("initialize", protocolVersion="2025-06-18", capabilities={}))["result"]
    assert hallo["instructions"] == (await per_adresse.frage("initialize", protocolVersion="2025-06-18", capabilities={}))["result"]["instructions"]
    assert "Es spricht Ida" in hallo["instructions"]
    assert await angemeldet.ruf("plan_lesen") == await per_adresse.ruf("plan_lesen")
    await angemeldet.ruf("eintrag_anlegen", titel="Schlitten leihen", tag="bald")
    assert any(e["titel"] == "Schlitten leihen" for e in planer.eintraege(fest["nr"]))
    # Fehlt, unbekannt oder widerrufen: 401 mit dem Hinweis, wo die Anmeldung beginnt.
    frage = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    for kopf in ({}, {"Authorization": "Bearer gibt-es-nicht"}, {"Authorization": tokens["access_token"]},
                 {"Authorization": "Bearer " + tokens["refresh_token"]}):
        antwort = await dienst.post("/mcp", headers=kopf, json=frage)
        assert antwort.status == 401 and antwort.headers["WWW-Authenticate"] == _WARUM, kopf
    planer.db.execute("UPDATE oauth_token SET widerrufen = 1")
    antwort = await dienst.post("/mcp", headers=angemeldet.kopf, json=frage)
    assert antwort.status == 401 and antwort.headers["WWW-Authenticate"] == _WARUM


async def test_adresse_laeuft_weiter(mit_anmeldung, planer, fest):
    dienst = mit_anmeldung
    schluessel = planer.adressen(fest["nr"], fest["personen"]["Ida"])
    ida = Gespraech(dienst, schluessel["verbindung"])
    assert "Es spricht Ida" in (await ida.frage("initialize", protocolVersion="2025-06-18"))["result"]["instructions"]
    assert "Weihnachtstage" in await ida.ruf("plan_lesen")
    betreiber = Gespraech(dienst, BETREIBER)
    assert [w["name"] for w in (await betreiber.frage("tools/list"))["result"]["tools"]][0] == "events_ansehen"
    abo = await dienst.get(f"/kalender/{schluessel['kalender']}/alles.ics")
    assert abo.status == 200 and "BEGIN:VCALENDAR" in await abo.text()
    # Eine Anmeldung ändert an der Adresse nichts.
    await oauth.anmelden(dienst, planer, fest["nr"], fest["personen"]["Ida"])
    assert planer.adressen(fest["nr"], fest["personen"]["Ida"]) == schluessel
    assert "Weihnachtstage" in await ida.ruf("plan_lesen")


def test_jedes_werkzeug_sagt_ob_es_nur_liest():
    lesend = {"plan", "eintrag_lesen", "eintrag_verlauf", "uebersicht", "meine_events", "events_lesen"}
    for sprache in texte.KATALOGE:
        for betreiber, liste in ((False, konnektor.WERKZEUGE), (True, konnektor.BETREIBER_WERKZEUGE)):
            for (intern, *_), w in zip(liste, konnektor.werkzeuge(sprache, betreiber)):
                hinweise = w["annotations"]
                assert isinstance(hinweise["readOnlyHint"], bool) and isinstance(hinweise["destructiveHint"], bool), w["name"]
                assert hinweise["readOnlyHint"] is (intern in lesend), w["name"]
                if hinweise["readOnlyHint"]:
                    assert hinweise["destructiveHint"] is False, w["name"]
