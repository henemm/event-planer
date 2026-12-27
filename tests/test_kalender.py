"""Das Kalender-Abo: zuerst die Erzeugung ohne HTTP, dann der echte Weg über den Dienst. Alle Daten sind erfunden."""
import json
import re
from pathlib import Path

import pytest

from paula import kalender
from paula.dienst import app_bauen
from paula.einstellungen import Einstellungen
from tests import beispiel


def lesen(text: str) -> list[dict]:
    """Kalendertext in Einträge zerlegen: je Eintrag ein Wörterbuch Feld → Wert (Umbrüche zusammengefügt)."""
    assert text.endswith("\r\n") and "\n" not in text.replace("\r\n", "")
    assert all(len(z.encode()) <= 75 for z in text.split("\r\n"))
    zeilen = text.replace("\r\n ", "").split("\r\n")
    assert zeilen[0] == "BEGIN:VCALENDAR" and zeilen[-2] == "END:VCALENDAR"
    eintraege, offen = [], None
    for zeile in zeilen:
        if zeile == "BEGIN:VEVENT":
            offen = {}
        elif zeile == "END:VEVENT":
            eintraege.append(offen)
            offen = None
        elif offen is not None:
            feld, wert = zeile.split(":", 1)
            offen[feld] = wert
    return eintraege


def abo(planer, event_id: int, person_id: int, nur_meins: bool) -> str:
    """Das Abo einer Person für ein Event."""
    return kalender.erzeugen(planer, [(event_id, person_id)], nur_meins)


def kopf(text: str, feld: str) -> str:
    return re.search(rf"^{re.escape(feld)}:(.*)\r$", text, re.MULTILINE).group(1)


@pytest.fixture
def plan(fest):
    """Das Beispiel-Event mit Arten nach Bezeichnung: (Planer, Nummer des Events, Personen, Arten)."""
    planer, event, personen = fest
    arten = {a["emoji"]: a["id"] for a in planer.arten(event["id"])}
    return planer, event["id"], personen, {"programm": arten["🎉"], "essen": arten["🍽️"], "einkauf": arten["🛒"], "aufgabe": arten["📌"]}


def test_uhrzeit_steht_mit_beginn_und_dauer_als_ortszeit(plan):
    planer, nr, wer, art = plan
    e = planer.eintrag_anlegen(nr, {"titel": "Bescherung", "tag": "2026-12-24", "art": art["programm"], "alle": True,
                                    "zeit": {"art": "uhrzeit", "beginn": "17:00", "dauer": 90}, "ort": "Wohnzimmer"})
    text = abo(planer, nr, wer["Ida"], False)
    (termin,) = lesen(text)
    # Ohne Zeitzone und ohne „Z“: 17:00 bleibt in jeder Kalender-App 17:00.
    assert termin["DTSTART"] == "20261224T170000" and termin["DTEND"] == "20261224T183000"
    assert termin["SUMMARY"] == "🎉 Bescherung" and termin["LOCATION"] == "Wohnzimmer"
    assert termin["UID"] == kalender.kennung(e["id"]) and "TRANSP" not in termin
    assert re.fullmatch(r"\d{8}T\d{6}Z", termin["DTSTAMP"])
    assert kopf(text, "X-WR-CALNAME") == "Weihnachten bei Ida" and "TZID" not in text


def test_uhrzeit_ueber_mitternacht_endet_am_folgetag(plan):
    planer, nr, wer, art = plan
    planer.eintrag_anlegen(nr, {"titel": "Feuerzangenbowle", "tag": "2026-12-27", "art": art["programm"],
                                "zeit": {"art": "uhrzeit", "beginn": "23:30", "dauer": 120}})
    (termin,) = lesen(abo(planer, nr, wer["Ida"], False))
    assert (termin["DTSTART"], termin["DTEND"]) == ("20261227T233000", "20261228T013000")


def test_tageszeit_ist_ganztaegig_mit_angabe_im_titel(plan):
    planer, nr, wer, art = plan
    planer.eintrag_anlegen(nr, {"titel": "Plätzchen backen", "tag": "2026-12-23", "art": art["programm"], "zeit": {"art": "tageszeit", "wert": "nachmittag"}})
    planer.eintrag_anlegen(nr, {"titel": "Spaziergang", "tag": "2026-12-23", "art": art["programm"]})  # „irgendwann“
    backen, gehen = lesen(abo(planer, nr, wer["Ida"], False))
    assert backen["SUMMARY"] == "🎉 Plätzchen backen (nachmittags)" and gehen["SUMMARY"] == "🎉 Spaziergang"
    assert backen["DTSTART;VALUE=DATE"] == "20261223" and backen["DTEND;VALUE=DATE"] == "20261224"
    assert backen["TRANSP"] == "TRANSPARENT" and "DTSTART" not in backen


def test_ganztaegig_ueber_den_jahreswechsel(planer):
    event = planer.event_anlegen({"titel": "Silvester", "erster_tag": "2026-12-30", "letzter_tag": "2027-01-01", "personen": ["Ida"]})
    planer.eintrag_anlegen(event["id"], {"titel": "Raclette", "tag": "2026-12-31", "art": planer.arten(event["id"])[1]["id"],
                                         "zeit": {"art": "tageszeit", "wert": "abend"}})
    (termin,) = lesen(abo(planer, event["id"], planer.personen(event["id"])[0]["id"], False))
    assert (termin["DTSTART;VALUE=DATE"], termin["DTEND;VALUE=DATE"]) == ("20261231", "20270101")


def test_moeglichst_bald_nur_mit_frist_und_am_tag_der_frist(plan):
    planer, nr, wer, art = plan
    planer.art_aendern(nr, art["einkauf"], {"im_kalender": True})
    planer.eintrag_anlegen(nr, {"titel": "Getränke bestellen", "tag": None, "art": art["einkauf"], "frist": "2026-12-20"})
    planer.eintrag_anlegen(nr, {"titel": "Kerzen kaufen", "tag": None, "art": art["einkauf"]})
    (termin,) = lesen(abo(planer, nr, wer["Ida"], False))
    assert termin["SUMMARY"] == "🛒 Getränke bestellen (spätestens heute)"
    assert (termin["DTSTART;VALUE=DATE"], termin["DTEND;VALUE=DATE"]) == ("20261220", "20261221")


def test_nur_freigegebene_arten(plan):
    planer, nr, wer, art = plan
    planer.eintrag_anlegen(nr, {"titel": "Gans abholen", "tag": "2026-12-23", "art": art["aufgabe"]})
    planer.eintrag_anlegen(nr, {"titel": "Ohne Art", "tag": "2026-12-23"})
    planer.eintrag_anlegen(nr, {"titel": "Frühstück", "tag": "2026-12-23", "art": art["essen"]})
    assert [t["SUMMARY"] for t in lesen(abo(planer, nr, wer["Ida"], False))] == ["🍽️ Frühstück"]
    planer.art_aendern(nr, art["aufgabe"], {"im_kalender": True})
    planer.art_aendern(nr, art["essen"], {"im_kalender": False})
    assert [t["SUMMARY"] for t in lesen(abo(planer, nr, wer["Ida"], False))] == ["📌 Gans abholen"]


def test_nur_meins_sind_eigene_eintraege_und_die_fuer_alle(plan):
    planer, nr, wer, art = plan
    for titel, mehr in (("Für Ida", {"zustaendig": [wer["Ida"]]}), ("Für Karl", {"zustaendig": [wer["Karl"]]}),
                        ("Für beide", {"zustaendig": [wer["Ida"], wer["Karl"]]}), ("Für alle", {"alle": True}), ("Für niemanden", {})):
        planer.eintrag_anlegen(nr, {"titel": titel, "tag": "2026-12-25", "art": art["programm"], **mehr})
    meins = abo(planer, nr, wer["Ida"], True)
    assert {t["SUMMARY"] for t in lesen(meins)} == {"🎉 Für Ida", "🎉 Für beide", "🎉 Für alle"}
    assert kopf(meins, "X-WR-CALNAME") == "Weihnachten bei Ida (nur meins)"
    assert len(lesen(abo(planer, nr, wer["Ida"], False))) == 5


def test_eigenes_emoji_erledigt_und_beschreibung(plan):
    planer, nr, wer, art = plan
    feld = planer.feld_anlegen(nr, {"bezeichnung": "Wer bringt mit", "auf_karte": False})["id"]
    planer.eintrag_anlegen(nr, {
        "titel": "Baum schmücken; mit Kugeln, Lametta", "tag": "2026-12-24", "art": art["programm"], "emoji": "🎄", "erledigt": True,
        "zustaendig": [wer["Karl"], wer["Lea"]], "notiz": "Kiste steht im Keller.\nLeiter nicht vergessen", "zusatz": {str(feld): "Lea"},
        "unterpunkte": [{"text": "Lichterkette", "erledigt": True}, {"text": "Stern"}]})
    (termin,) = lesen(abo(planer, nr, wer["Ida"], False))
    assert termin["SUMMARY"] == "✓ 🎄 Baum schmücken\\; mit Kugeln\\, Lametta"
    assert termin["DESCRIPTION"] == ("Für: Karl\\, Lea\\nWer bringt mit: Lea\\n\\nKiste steht im Keller.\\nLeiter nicht vergessen"
                                     "\\n\\n☑ Lichterkette\\n☐ Stern")
    planer.eintrag_anlegen(nr, {"titel": "Essen", "tag": "2026-12-24", "art": art["essen"], "alle": True})
    assert lesen(abo(planer, nr, wer["Ida"], False))[1]["DESCRIPTION"] == "Für alle"


def test_texte_in_der_sprache_der_person(plan):
    planer, nr, wer, art = plan
    planer.person_aendern(nr, wer["Tom"], {"sprache": "en"})
    planer.art_aendern(nr, art["aufgabe"], {"im_kalender": True})
    planer.eintrag_anlegen(nr, {"titel": "Brunch", "tag": "2026-12-26", "art": art["essen"], "alle": True, "zeit": {"art": "tageszeit", "wert": "vormittag"}})
    planer.eintrag_anlegen(nr, {"titel": "Wrap gifts", "tag": None, "art": art["aufgabe"], "frist": "2026-12-23"})
    text = abo(planer, nr, wer["Tom"], True)
    assert [t["SUMMARY"] for t in lesen(text)] == ["🍽️ Brunch (in the morning)"]
    assert lesen(text)[0]["DESCRIPTION"] == "For everyone" and kopf(text, "X-WR-CALNAME") == "Weihnachten bei Ida (only mine)"
    assert lesen(abo(planer, nr, wer["Tom"], False))[0]["SUMMARY"] == "📌 Wrap gifts (due today)"


def test_aenderung_ersetzt_statt_zu_verdoppeln(plan):
    planer, nr, wer, art = plan
    e = planer.eintrag_anlegen(nr, {"titel": "Kaffee", "tag": "2026-12-25", "art": art["essen"], "zeit": {"art": "uhrzeit", "beginn": "15:00"}})
    (vorher,) = lesen(abo(planer, nr, wer["Ida"], False))
    planer.eintrag_aendern(nr, e["id"], {"titel": "Kaffee und Stollen", "tag": "2026-12-26", "zeit": {"art": "tageszeit", "wert": "nachmittag"}})
    (nachher,) = lesen(abo(planer, nr, wer["Ida"], False))
    assert vorher["UID"] == nachher["UID"] and nachher["SUMMARY"] == "🍽️ Kaffee und Stollen (nachmittags)"
    planer.eintrag_loeschen(nr, e["id"])
    assert lesen(abo(planer, nr, wer["Ida"], False)) == []


def test_lange_zeilen_werden_umbrochen_ohne_zeichen_zu_teilen(plan):
    planer, nr, wer, art = plan
    titel = "Großes Fest 🎉🎄 " * 9
    planer.eintrag_anlegen(nr, {"titel": titel, "tag": "2026-12-25", "art": art["programm"]})
    text = abo(planer, nr, wer["Ida"], False)
    text.encode()  # jede Zeile für sich gültig, geprüft in lesen()
    assert lesen(text)[0]["SUMMARY"] == "🎉 " + titel.strip()


def test_abo_fuer_alle_eigenen_events(plan):
    planer, nr, wer, art = plan
    planer.eintrag_anlegen(nr, {"titel": "Bescherung", "tag": "2026-12-24", "art": art["programm"], "zustaendig": [wer["Karl"]]})
    fest = planer.event_anlegen_durch(nr, wer["Ida"], {"titel": "Sommerfest", "erster_tag": "2027-07-03", "letzter_tag": "2027-07-04"})
    grillen = planer.eintrag_anlegen(fest["id"], {"titel": "Grillen", "tag": "2027-07-03", "art": planer.arten(fest["id"])[1]["id"],
                                                 "zustaendig": [fest["ich"]], "zeit": {"art": "uhrzeit", "beginn": "18:00"}})
    paare, alle = planer.personen_zu_kalender(planer.adressen(nr, wer["Ida"])["kalender_alle"])
    assert alle and paare == [(nr, wer["Ida"]), (fest["id"], fest["ich"])]
    text = kalender.erzeugen(planer, paare, False, alle)
    assert [(t["SUMMARY"], t["DESCRIPTION"]) for t in lesen(text)] == [
        ("🎉 Bescherung", "Event: Weihnachten bei Ida\\nFür: Karl"), ("🍽️ Grillen", "Event: Sommerfest\\nFür: Ida")]
    assert kopf(text, "X-WR-CALNAME") == "Paula plant"
    meins = kalender.erzeugen(planer, paare, True, alle)
    assert [t["UID"] for t in lesen(meins)] == [kalender.kennung(grillen["id"])] and kopf(meins, "X-WR-CALNAME") == "Paula plant (nur meins)"
    # Das Abo eines Events bleibt daneben bestehen und zeigt nur dieses Event, ohne die Zeile zum Event.
    einzeln, nicht_alle = planer.personen_zu_kalender(planer.adressen(nr, wer["Ida"])["kalender"])
    assert not nicht_alle and [t["DESCRIPTION"] for t in lesen(kalender.erzeugen(planer, einzeln, False))] == ["Für: Karl"]
    # Karl hängt an einer anderen Verbindung: Sein Abo für alle Events kennt das Sommerfest nicht.
    assert planer.personen_zu_kalender(planer.adressen(nr, wer["Karl"])["kalender_alle"]) == ([(nr, wer["Karl"])], True)


def test_abo_fuer_alle_folgt_aufgenommenen_und_geloeschten_events(plan):
    planer, nr, wer, art = plan
    anderes = planer.event_anlegen({"titel": "Geburtstag", "erster_tag": "2027-03-01", "letzter_tag": "2027-03-01", "personen": ["Ida"]})
    dort = planer.personen(anderes["id"])[0]["id"]
    alt = planer.adressen(anderes["id"], dort)
    planer.event_aufnehmen(nr, wer["Ida"], alt["verbindung"])
    schluessel = planer.adressen(nr, wer["Ida"])["kalender_alle"]
    assert planer.adressen(anderes["id"], dort)["kalender_alle"] == schluessel
    assert planer.personen_zu_kalender(schluessel)[0] == [(nr, wer["Ida"]), (anderes["id"], dort)]
    # Die Adresse der aufgenommenen Verbindung gilt nicht mehr, das Abo des einzelnen Events schon.
    from paula.regeln import Fehler
    with pytest.raises(Fehler):
        planer.personen_zu_kalender(alt["kalender_alle"])
    assert planer.personen_zu_kalender(alt["kalender"]) == ([(anderes["id"], dort)], False)
    planer.event_loeschen(anderes["id"])
    assert planer.personen_zu_kalender(schluessel)[0] == [(nr, wer["Ida"])]


def test_schema_stufe_3_gibt_bestehenden_verbindungen_einen_kalender(tmp_path):
    import sqlite3

    from paula import speicher
    pfad = str(tmp_path / "alt.db")
    db = sqlite3.connect(pfad, isolation_level=None)
    db.executescript("BEGIN;" + speicher.SCHEMA[0] + speicher.SCHEMA[1] + "PRAGMA user_version = 2; COMMIT;")
    db.execute("INSERT INTO events (schluessel, titel, erster_tag, letzter_tag, sprache, erstellt) VALUES ('e','Alt','2026-01-01','2026-01-02','de','x')")
    for nummer in (1, 2):
        db.execute("INSERT INTO verbindungen (id, schluessel) VALUES (?, ?)", (nummer, f"v{nummer}"))
        db.execute("INSERT INTO personen (event_id, name, sprache, verbindung, kalender, verbindung_id) VALUES (1, ?, 'de', ?, ?, ?)",
                   (f"Person {nummer}", f"v{nummer}", f"k{nummer}", nummer))
    db.close()
    planer = speicher.Planer(pfad)
    eins, zwei = (planer.adressen(1, n) for n in (1, 2))
    assert eins["kalender"] == "k1" and len(eins["kalender_alle"]) >= 32 and eins["kalender_alle"] != zwei["kalender_alle"]
    assert planer.personen_zu_kalender(zwei["kalender_alle"]) == ([(1, 2)], True)
    planer.schliessen()


# ---- über den echten HTTP-Weg ------------------------------------------------------------------------------------

@pytest.fixture
async def dienst(aiohttp_client, planer):
    return await aiohttp_client(app_bauen(Einstellungen(daten=":memory:", adresse="https://paula.example"), planer))


async def test_abo_ueber_http(dienst, plan):
    planer, nr, wer, art = plan
    planer.eintrag_anlegen(nr, {"titel": "Bescherung", "tag": "2026-12-24", "art": art["programm"], "zustaendig": [wer["Karl"]],
                                "zeit": {"art": "uhrzeit", "beginn": "17:00", "dauer": 90}})
    schluessel = (await (await dienst.get(f"/api/e/{planer.event_lesen(nr)['schluessel']}/personen/{wer['Ida']}/adressen")).json())
    pfad = schluessel["kalender_alles"].removeprefix("https://paula.example")
    antwort = await dienst.get(pfad)
    assert antwort.status == 200 and antwort.headers["Content-Type"] == "text/calendar; charset=utf-8"
    assert [t["SUMMARY"] for t in lesen((await antwort.read()).decode())] == ["🎉 Bescherung"]
    meins = await dienst.get(schluessel["kalender_meins"].removeprefix("https://paula.example"))
    assert meins.status == 200 and lesen((await meins.read()).decode()) == []
    # Das Abo für alle eigenen Events: eigene Adresse, dieselben Einträge, mit der Zeile zum Event.
    assert schluessel["kalender_alle_alles"] != schluessel["kalender_alles"]
    alle = await dienst.get(schluessel["kalender_alle_alles"].removeprefix("https://paula.example"))
    assert alle.status == 200 and lesen((await alle.read()).decode())[0]["DESCRIPTION"] == "Event: Weihnachten bei Ida\\nFür: Karl"
    alle_meins = await dienst.get(schluessel["kalender_alle_meins"].removeprefix("https://paula.example"))
    assert alle_meins.status == 200 and lesen((await alle_meins.read()).decode()) == []


async def test_abo_unveraendert_ist_304_und_nach_aenderung_neu(dienst, plan):
    planer, nr, wer, art = plan
    pfad = f"/kalender/{planer.adressen(nr, wer['Ida'])['kalender']}/alles.ics"
    marke = (await dienst.get(pfad)).headers["ETag"]
    assert (await dienst.get(pfad, headers={"If-None-Match": marke})).status == 304
    planer.eintrag_anlegen(nr, {"titel": "Frühstück", "tag": "2026-12-24", "art": art["essen"]})
    neu = await dienst.get(pfad, headers={"If-None-Match": marke})
    assert neu.status == 200 and neu.headers["ETag"] != marke


async def test_abo_unbekannt_ist_404(dienst, plan):
    planer, nr, wer, art = plan
    schluessel = planer.adressen(nr, wer["Ida"])
    assert (await dienst.get("/kalender/gibt-es-nicht/alles.ics")).status == 404
    assert (await dienst.get(f"/kalender/{schluessel['kalender']}/anderes.ics")).status == 404
    # Weder der Link des Events noch die Verbindungsadresse öffnen einen Kalender.
    assert (await dienst.get(f"/kalender/{planer.event_lesen(nr)['schluessel']}/alles.ics")).status == 404
    assert (await dienst.get(f"/kalender/{schluessel['verbindung']}/alles.ics")).status == 404
    planer.person_entfernen(nr, wer["Ida"])
    assert (await dienst.get(f"/kalender/{schluessel['kalender']}/alles.ics")).status == 404


def test_abo_bleibt_ohne_verlauf_und_ohne_personen_emoji(plan, monkeypatch):
    # AC-40: GIVEN ein Event bei fester Uhr / WHEN Personen ein Emoji bekommen und Einträge einen Verlauf (Änderungen
    # über Claude hin und zurück) / THEN ist das Abo Byte für Byte dasselbe wie vorher.
    monkeypatch.setattr("paula.speicher._jetzt", lambda: "2026-12-06T10:00:00Z")
    planer, nr, wer, art = plan
    kaffee = planer.eintrag_anlegen(nr, {"titel": "Kaffee", "tag": "2026-12-25", "art": art["essen"], "zustaendig": [wer["Ida"]],
                                         "zeit": {"art": "uhrzeit", "beginn": "15:00"}, "unterpunkte": ["Stollen"]})
    planer.eintrag_anlegen(nr, {"titel": "Geschenke einpacken", "tag": None, "frist": "2026-12-23", "art": art["programm"], "alle": True})

    def ausgaben():
        return [abo(planer, nr, wer[name], meins) for name in ("Ida", "Karl") for meins in (False, True)]

    vorher = ausgaben()
    assert len(lesen(vorher[0])) == 2 and "20261206T100000Z" in vorher[0]
    for name, emoji in (("Ida", "🦊"), ("Karl", "🐻")):
        assert planer.person_aendern(nr, wer[name], {"emoji": emoji})["emoji"] == emoji
    durch = (wer["Karl"], "claude")
    planer.eintrag_aendern(nr, kaffee["id"], {"titel": "Tee"}, durch=durch)
    planer.eintrag_aendern(nr, kaffee["id"], {"titel": "Kaffee"}, durch=durch)
    punkt = kaffee["unterpunkte"][0]["id"]
    planer.unterpunkt_setzen(nr, kaffee["id"], punkt, {"erledigt": True}, durch=durch)
    planer.unterpunkt_setzen(nr, kaffee["id"], punkt, {"erledigt": False}, durch=durch)
    aenderungen = planer.verlauf(nr, kaffee["id"])["aenderungen"]
    assert [(a["art"], a["name"], a["quelle"]) for a in aenderungen] == [("geaendert", "Karl", "claude")] * 4 + [("angelegt", None, "app")]
    nachher = ausgaben()
    assert [n.encode() for n in nachher] == [v.encode() for v in vorher]
    assert not any(zeichen in text for text in nachher for zeichen in ("🦊", "🐻", "claude", "Claude"))


# ---- Arten je Person (Issue #22) -----------------------------------------------------------------------------------

UHR = "2026-12-06T10:00:00Z"
# Der Vergleichstext für AC-10: mit dem Stand vor der Änderung erzeugt (feste Uhr, nur erfundene Daten) und abgelegt.
VERGLEICH = Path(__file__).parent / "kalender_vergleich.json"


def vergleich_beispiel(planer) -> dict[str, str]:
    """Die Abos des Beispiel-Events, ohne dass jemand eine Wahl getroffen hat: je Abo sein Text.

    Ida und Karl, je „alles“ und „nur meins“, dazu Idas Abo für alle ihre Events (ein zweites Event mit einem Eintrag
    einer freigegebenen und einer nicht freigegebenen Art). Ein Eintrag ohne Art steht im Plan und fehlt im Abo.
    """
    daten = beispiel.anlegen(planer)
    nr, wer = daten["event"]["id"], daten["personen"]
    planer.eintrag_anlegen(nr, {"titel": "Noch ohne Art", "tag": daten["heute"], "alle": True, "emoji": "🧩"})
    fest = planer.event_anlegen_durch(nr, wer["Ida"], {"titel": "Sommerfest", "erster_tag": "2027-07-03", "letzter_tag": "2027-07-04"})
    dort = {a["emoji"]: a["id"] for a in planer.arten(fest["id"])}
    planer.eintrag_anlegen(fest["id"], {"titel": "Grillen", "tag": "2027-07-03", "art": dort["🍽️"], "zustaendig": [fest["ich"]],
                                        "zeit": {"art": "uhrzeit", "beginn": "18:00"}})
    planer.eintrag_anlegen(fest["id"], {"titel": "Kohle kaufen", "tag": "2027-07-03", "art": dort["🛒"], "zustaendig": [fest["ich"]]})
    aus = {f"{name.lower()}_{'meins' if meins else 'alles'}": abo(planer, nr, wer[name], meins)
           for name in ("Ida", "Karl") for meins in (False, True)}
    paare, alle = planer.personen_zu_kalender(planer.adressen(nr, wer["Ida"])["kalender_alle"])
    assert alle and len(paare) == 2
    aus["ida_alle_alles"] = kalender.erzeugen(planer, paare, False, alle)
    aus["ida_alle_meins"] = kalender.erzeugen(planer, paare, True, alle)
    return aus


def vergleich_stufe5(pfad: str) -> dict[str, str]:
    """Die Abos aus einer Datenbankdatei der Stufe 5 (Bestand): Ida und Karl, je „alles“ und „nur meins“."""
    from paula import speicher

    alt = beispiel.stufe5_datei(pfad)
    planer = speicher.Planer(pfad)
    try:
        return {f"stufe5_{name.lower()}_{'meins' if meins else 'alles'}": abo(planer, alt["nr"], alt["personen"][name], meins)
                for name in ("Ida", "Karl") for meins in (False, True)}
    finally:
        planer.schliessen()


def titel_im(text: str) -> list[str]:
    return [t["SUMMARY"] for t in lesen(text)]


def test_abo_ohne_eigene_wahl_bleibt_byte_fuer_byte_gleich(planer, monkeypatch):
    # AC-10: GIVEN das Beispiel-Event bei fester Uhr und niemand hat eine Wahl getroffen / WHEN die Abos für Ida und
    # Karl (alles, nur meins) und das Abo für alle Events abgerufen werden / THEN ist jede Ausgabe Byte für Byte gleich
    # dem Text, der vor der Änderung erzeugt wurde; Einträge ohne Art fehlen weiter.
    monkeypatch.setattr("paula.speicher._jetzt", lambda: UHR)
    erwartet = json.loads(VERGLEICH.read_text(encoding="utf-8"))
    ausgaben = vergleich_beispiel(planer)
    assert set(ausgaben) == {"ida_alles", "ida_meins", "karl_alles", "karl_meins", "ida_alle_alles", "ida_alle_meins"}
    for name, text in ausgaben.items():
        assert text.encode() == erwartet[name].encode(), name
        assert "Noch ohne Art" not in text and "Kohle kaufen" not in text and "Großeinkauf" not in text, name
    assert "20261206T100000Z" in ausgaben["ida_alles"] and len(lesen(ausgaben["ida_alles"])) == 14
    assert "Grillen" in ausgaben["ida_alle_meins"] and ausgaben["ida_alles"] != ausgaben["ida_meins"]


def test_abo_aus_dem_bestand_bleibt_byte_fuer_byte_gleich(tmp_path):
    # Test 1 des Testplans, AC-10: GIVEN eine Datenbank der Stufe 5 mit Personen, Arten und Einträgen / WHEN Paula sie
    # öffnet / THEN ist jedes Abo Byte für Byte wie vorher (auch nach einem zweiten Start).
    erwartet = json.loads(VERGLEICH.read_text(encoding="utf-8"))
    ausgaben = vergleich_stufe5(str(tmp_path / "stufe5.db"))
    assert len(ausgaben) == 4
    for name, text in ausgaben.items():
        assert text.encode() == erwartet[name].encode(), name
    assert titel_im(ausgaben["stufe5_karl_alles"]) == ["🎉 Kirchgang (due today)", "🍽️ Frühstück (as early as possible)", "🎁 Bescherung"]
    from paula import speicher
    planer = speicher.Planer(str(tmp_path / "stufe5.db"))
    assert abo(planer, 1, 2, False).encode() == erwartet["stufe5_ida_alles"].encode()
    planer.schliessen()


def test_jede_person_bekommt_die_arten_ihrer_wahl(plan):
    # AC-11, Test 2 des Testplans: GIVEN Karl schaltet Einkauf ein und Ida schaltet Programm aus / WHEN die Abos erzeugt
    # werden / THEN enthält Karls Abo Einkauf und Programm, Idas weder Programm noch Einkauf; Tom ist unverändert.
    planer, nr, wer, art = plan
    for titel, welche in (("Bescherung", "programm"), ("Festessen", "programm"), ("Frühstück", "essen"), ("Großeinkauf", "einkauf"),
                          ("Getränke holen", "einkauf"), ("Abwasch", "aufgabe")):
        planer.eintrag_anlegen(nr, {"titel": titel, "tag": "2026-12-24", "art": art[welche]})
    vorher = abo(planer, nr, wer["Tom"], False)
    planer.kalender_wahl_setzen(nr, wer["Karl"], {"arten": {str(art["einkauf"]): True}})
    planer.kalender_wahl_setzen(nr, wer["Ida"], {"arten": {str(art["programm"]): False}})
    ida, karl = abo(planer, nr, wer["Ida"], False), abo(planer, nr, wer["Karl"], False)
    assert titel_im(karl) == ["🎉 Bescherung", "🎉 Festessen", "🍽️ Frühstück", "🛒 Großeinkauf", "🛒 Getränke holen"]
    assert titel_im(ida) == ["🍽️ Frühstück"]
    assert ida != karl
    assert abo(planer, nr, wer["Tom"], False).encode() == vorher.encode()
    # Ida schaltet Einkauf ein und Programm bleibt aus: Karls Abo ändert sich dadurch nicht.
    planer.kalender_wahl_setzen(nr, wer["Ida"], {"arten": {str(art["einkauf"]): True}})
    assert titel_im(abo(planer, nr, wer["Ida"], False)) == ["🍽️ Frühstück", "🛒 Großeinkauf", "🛒 Getränke holen"]
    assert abo(planer, nr, wer["Karl"], False).encode() == karl.encode()


def test_eintraege_ohne_art_nur_fuer_wer_sie_waehlt(plan):
    # AC-12: GIVEN Einträge ohne Art / WHEN Ida „ohne Art“ einschaltet / THEN erscheinen sie in Idas Abo (Titel nur mit
    # dem eigenen Emoji des Eintrags), bei Karl und bei Vorgabe nicht; nach dem Ausschalten verschwinden sie wieder.
    planer, nr, wer, art = plan
    planer.eintrag_anlegen(nr, {"titel": "Überraschung", "tag": "2026-12-24", "emoji": "🧩", "alle": True})
    planer.eintrag_anlegen(nr, {"titel": "Noch offen", "tag": "2026-12-25", "zeit": {"art": "uhrzeit", "beginn": "11:00", "dauer": 30}})
    planer.eintrag_anlegen(nr, {"titel": "Brief einwerfen", "tag": None, "frist": "2026-12-23"})
    planer.eintrag_anlegen(nr, {"titel": "Irgendwann ohne Frist", "tag": None})
    assert lesen(abo(planer, nr, wer["Ida"], False)) == []
    planer.kalender_wahl_setzen(nr, wer["Ida"], {"ohne_art": True})
    termine = lesen(abo(planer, nr, wer["Ida"], False))
    assert [t["SUMMARY"] for t in termine] == ["Brief einwerfen (spätestens heute)", "🧩 Überraschung", "Noch offen"]
    assert termine[1]["DESCRIPTION"] == "Für alle" and termine[2]["DTSTART"] == "20261225T110000"
    assert lesen(abo(planer, nr, wer["Karl"], False)) == []
    planer.kalender_wahl_setzen(nr, wer["Ida"], {"ohne_art": False})
    assert lesen(abo(planer, nr, wer["Ida"], False)) == []


def test_nur_meins_und_die_wahl_gelten_beide(plan):
    # AC-13: GIVEN Ida hat Programm aus- und Einkauf eingeschaltet / WHEN das Abo „nur meins“ erzeugt wird / THEN
    # erscheinen nur Einträge, die Ida gehören oder für alle sind, und davon nur die Arten ihrer Wahl.
    planer, nr, wer, art = plan
    for titel, welche, mehr in (("Programm für Ida", "programm", {"zustaendig": [wer["Ida"]]}), ("Essen für Ida", "essen", {"zustaendig": [wer["Ida"]]}),
                                ("Essen für Karl", "essen", {"zustaendig": [wer["Karl"]]}), ("Essen für alle", "essen", {"alle": True}),
                                ("Einkauf für Ida", "einkauf", {"zustaendig": [wer["Ida"]]}), ("Einkauf für Karl", "einkauf", {"zustaendig": [wer["Karl"]]}),
                                ("Einkauf für niemanden", "einkauf", {}), ("Aufgabe für Ida", "aufgabe", {"zustaendig": [wer["Ida"]]})):
        planer.eintrag_anlegen(nr, {"titel": titel, "tag": "2026-12-25", "art": art[welche], **mehr})
    planer.kalender_wahl_setzen(nr, wer["Ida"], {"arten": {str(art["programm"]): False, str(art["einkauf"]): True}})
    assert titel_im(abo(planer, nr, wer["Ida"], True)) == ["🍽️ Essen für Ida", "🍽️ Essen für alle", "🛒 Einkauf für Ida"]
    assert titel_im(abo(planer, nr, wer["Ida"], False)) == ["🍽️ Essen für Ida", "🍽️ Essen für Karl", "🍽️ Essen für alle", "🛒 Einkauf für Ida",
                                                            "🛒 Einkauf für Karl", "🛒 Einkauf für niemanden"]
    assert titel_im(abo(planer, nr, wer["Karl"], True)) == ["🍽️ Essen für Karl", "🍽️ Essen für alle"]


def test_abo_fuer_alle_events_nimmt_je_event_die_wahl_dort(plan):
    # AC-14: GIVEN Ida ist in zwei Events dabei und schaltet nur im ersten Einkauf ein / WHEN das Abo für alle Events
    # erzeugt wird / THEN erscheinen Einkauf-Einträge nur aus dem ersten Event; im zweiten gilt die Vorgabe.
    planer, nr, wer, art = plan
    planer.eintrag_anlegen(nr, {"titel": "Nüsse kaufen", "tag": "2026-12-23", "art": art["einkauf"]})
    planer.eintrag_anlegen(nr, {"titel": "Bescherung", "tag": "2026-12-24", "art": art["programm"]})
    fest = planer.event_anlegen_durch(nr, wer["Ida"], {"titel": "Sommerfest", "erster_tag": "2027-07-03", "letzter_tag": "2027-07-04"})
    dort = {a["emoji"]: a["id"] for a in planer.arten(fest["id"])}
    planer.eintrag_anlegen(fest["id"], {"titel": "Kohle kaufen", "tag": "2027-07-03", "art": dort["🛒"]})
    planer.eintrag_anlegen(fest["id"], {"titel": "Grillen", "tag": "2027-07-03", "art": dort["🍽️"]})
    planer.kalender_wahl_setzen(nr, wer["Ida"], {"arten": {str(art["einkauf"]): True}})
    paare, alle = planer.personen_zu_kalender(planer.adressen(nr, wer["Ida"])["kalender_alle"])
    assert titel_im(kalender.erzeugen(planer, paare, False, alle)) == ["🛒 Nüsse kaufen", "🎉 Bescherung", "🍽️ Grillen"]
    # Umgekehrt: Im zweiten Event Essen ausschalten trifft das erste nicht.
    planer.kalender_wahl_setzen(fest["id"], fest["ich"], {"arten": {str(dort["🍽️"]): False, str(dort["🛒"]): True}})
    planer.eintrag_anlegen(nr, {"titel": "Frühstück", "tag": "2026-12-25", "art": art["essen"]})
    assert titel_im(kalender.erzeugen(planer, paare, False, alle)) == ["🛒 Nüsse kaufen", "🎉 Bescherung", "🍽️ Frühstück", "🛒 Kohle kaufen"]


def test_wahl_gilt_gleich_in_jeder_sprache_und_die_texte_bleiben(plan):
    # AC-35 (Kalender): GIVEN Karl hat Englisch als Sprache / WHEN er eine Wahl trifft / THEN gilt dieselbe Regel wie
    # bei Ida, und die Texte seines Kalenders bleiben englisch.
    planer, nr, wer, art = plan
    planer.person_aendern(nr, wer["Karl"], {"sprache": "en"})
    planer.eintrag_anlegen(nr, {"titel": "Brunch", "tag": "2026-12-26", "art": art["essen"], "alle": True, "zeit": {"art": "tageszeit", "wert": "vormittag"}})
    planer.eintrag_anlegen(nr, {"titel": "Wrap gifts", "tag": None, "art": art["aufgabe"], "frist": "2026-12-23"})
    planer.eintrag_anlegen(nr, {"titel": "Loose end", "tag": "2026-12-26", "zustaendig": [wer["Karl"]]})
    for person in ("Karl", "Ida"):
        planer.kalender_wahl_setzen(nr, wer[person], {"arten": {str(art["aufgabe"]): True, str(art["essen"]): False}, "ohne_art": True})
    karl = abo(planer, nr, wer["Karl"], True)
    assert titel_im(karl) == ["Loose end"] and kopf(karl, "X-WR-CALNAME") == "Weihnachten bei Ida (only mine)"
    alles = lesen(abo(planer, nr, wer["Karl"], False))
    assert [t["SUMMARY"] for t in alles] == ["📌 Wrap gifts (due today)", "Loose end"] and alles[1]["DESCRIPTION"] == "For: Karl"
    assert titel_im(abo(planer, nr, wer["Ida"], False)) == ["📌 Wrap gifts (spätestens heute)", "Loose end"]


def test_event_ohne_arten_zeigt_genau_die_eintraege_ohne_art(plan):
    # AC-34 (Kalender): GIVEN ein Event, in dem alle Arten gelöscht sind / WHEN „ohne Art“ gesetzt ist / THEN enthält
    # das Abo genau die Einträge ohne Art.
    planer, nr, wer, art = plan
    planer.eintrag_anlegen(nr, {"titel": "War Programm", "tag": "2026-12-24", "art": art["programm"]})
    planer.eintrag_anlegen(nr, {"titel": "Nie eine Art", "tag": "2026-12-25"})
    for nummer in art.values():
        planer.art_loeschen(nr, nummer)
    assert lesen(abo(planer, nr, wer["Ida"], False)) == []
    assert planer.kalender_wahl_setzen(nr, wer["Ida"], {"ohne_art": True}) == {"arten": [], "ohne_art": True}
    assert titel_im(abo(planer, nr, wer["Ida"], False)) == ["War Programm", "Nie eine Art"]
    assert lesen(abo(planer, nr, wer["Karl"], False)) == []


async def test_adresse_bleibt_und_der_inhalt_wechselt_mit_der_wahl(dienst, plan):
    # AC-15: GIVEN das Abo einer Person über den Dienst mit ETag E / WHEN sie eine Wahl ändert / THEN liefert dieselbe
    # Adresse einen anderen Inhalt mit anderem ETag (200 statt 304); ohne weitere Änderung bringt der neue ETag 304.
    planer, nr, wer, art = plan
    planer.eintrag_anlegen(nr, {"titel": "Nüsse kaufen", "tag": "2026-12-23", "art": art["einkauf"]})
    planer.eintrag_anlegen(nr, {"titel": "Bescherung", "tag": "2026-12-24", "art": art["programm"]})
    wo = f"/api/e/{planer.event_lesen(nr)['schluessel']}/personen/{wer['Ida']}"
    adressen = await (await dienst.get(wo + "/adressen")).json()
    pfad = adressen["kalender_alles"].removeprefix("https://paula.example")
    erste = await dienst.get(pfad)
    marke, vorher = erste.headers["ETag"], (await erste.read()).decode()
    assert titel_im(vorher) == ["🎉 Bescherung"]
    assert (await dienst.get(pfad, headers={"If-None-Match": marke})).status == 304
    geaendert = await dienst.patch(wo + "/kalender", json={"arten": {str(art["einkauf"]): True}})
    assert geaendert.status == 200
    neu = await dienst.get(pfad, headers={"If-None-Match": marke})
    assert neu.status == 200 and neu.headers["ETag"] != marke
    assert titel_im((await neu.read()).decode()) == ["🛒 Nüsse kaufen", "🎉 Bescherung"]
    assert (await dienst.get(pfad, headers={"If-None-Match": neu.headers["ETag"]})).status == 304
    assert await (await dienst.get(wo + "/adressen")).json() == adressen
    # Karls Abo ist davon unberührt.
    karl = f"/kalender/{planer.adressen(nr, wer['Karl'])['kalender']}/alles.ics"
    assert titel_im((await (await dienst.get(karl)).read()).decode()) == ["🎉 Bescherung"]
    # Zurückgenommen: wieder genau der Text von vorher.
    await dienst.patch(wo + "/kalender", json={"arten": {str(art["einkauf"]): False}})
    assert (await (await dienst.get(pfad)).read()).decode().encode() == vorher.encode()


# ---- Link ersetzen (Issue #84) -----------------------------------------------------------------------------------

async def test_link_ersetzen_erneuert_alle_kalenderadressen(aiohttp_client, plan):
    planer, nr, wer, art = plan
    planer.event_aendern(nr, {"anleger": wer["Ida"]})
    planer.eintrag_anlegen(nr, {"titel": "Bescherung", "tag": "2026-12-24", "art": art["programm"], "alle": True})
    planer.eintrag_anlegen(nr, {"titel": "Einkauf", "tag": "2026-12-23", "art": art["einkauf"], "zustaendig": [wer["Karl"]]})
    planer.kalender_wahl_setzen(nr, wer["Karl"], {"arten": {str(art["einkauf"]): True}})
    client = await aiohttp_client(app_bauen(Einstellungen(daten=":memory:"), planer))

    async def termine(schluessel, welcher):
        antwort = await client.get(f"/kalender/{schluessel}/{welcher}.ics")
        return antwort.status, [t["SUMMARY"] for t in lesen(await antwort.text())] if antwort.status == 200 else None

    alt = {n: planer.adressen(nr, p) for n, p in wer.items()}
    vorher = {(n, k, w): await termine(a[k], w) for n, a in alt.items() for k in ("kalender", "kalender_alle") for w in ("alles", "meins")}
    assert all(status == 200 for status, _ in vorher.values())
    wahl = planer.kalender_wahl(nr, wer["Karl"])
    planer.link_ersetzen(nr, wer["Ida"])
    for (n, k, w), (_, liste) in vorher.items():
        assert (await termine(alt[n][k], w))[0] == 404, (n, k, w)
        assert await termine(planer.adressen(nr, wer[n])[k], w) == (200, liste), (n, k, w)
    assert planer.kalender_wahl(nr, wer["Karl"]) == wahl
