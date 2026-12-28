import pytest

from paula.regeln import Fehler
from paula.speicher import Planer


def fehler(code):
    return pytest.raises(Fehler, match=f"^{code}$")


# ---- Events ----------------------------------------------------------------------------------------------------

def test_event_bringt_tage_personen_und_arten_mit(fest):
    planer, event, personen = fest
    assert event["tage"] == ["2026-12-23", "2026-12-24", "2026-12-25", "2026-12-26", "2026-12-27"]
    assert list(personen) == ["Ida", "Karl", "Tom", "Lea"]
    arten = planer.arten(event["id"])
    assert [(a["bezeichnung"], a["emoji"], a["im_kalender"]) for a in arten] == [
        ("Programm", "🎉", True), ("Essen", "🍽️", True), ("Einkauf", "🛒", False), ("Aufgabe", "📌", False)]
    assert event["schnell_art"] == arten[3]["id"]
    assert planer.event_zu_schluessel(event["schluessel"]) == event["id"]


def test_event_auf_englisch_hat_englische_arten(planer):
    event = planer.event_anlegen({"titel": "Family party", "erster_tag": "2027-05-01", "letzter_tag": "2027-05-01", "sprache": "en"})
    assert [a["bezeichnung"] for a in planer.arten(event["id"])] == ["Programme", "Food", "Shopping", "Task"]


def test_event_prueft_die_angaben(planer):
    gut = {"titel": "Fest", "erster_tag": "2027-05-01", "letzter_tag": "2027-05-03"}
    for aenderung, code in (({"titel": " "}, "titel"), ({"letzter_tag": "2027-04-30"}, "zeitraum"),
                            ({"erster_tag": "1.5.2027"}, "datum"), ({"letzter_tag": "2027-08-01"}, "zeitraum_zu_lang"),
                            ({"sprache": "fr"}, "sprache"), ({"farbe": "rot"}, "eingabe"),
                            ({"personen": ["Ida", "ida"]}, "name_vergeben")):
        with fehler(code):
            planer.event_anlegen({**gut, **aenderung})
    assert planer.events() == []  # nichts Halbes bleibt zurück


def test_event_aendern_und_loeschen(fest):
    planer, event, _ = fest
    planer.eintrag_anlegen(event["id"], {"titel": "Abreise", "tag": "2026-12-27"})
    with fehler("eintraege_ausserhalb"):
        planer.event_aendern(event["id"], {"letzter_tag": "2026-12-26"})
    neu = planer.event_aendern(event["id"], {"titel": "Weihnachten", "letzter_tag": "2026-12-28"})
    assert (neu["titel"], len(neu["tage"])) == ("Weihnachten", 6)
    planer.event_loeschen(event["id"])
    assert planer.events() == []
    with fehler("unbekannt"):
        planer.stand(event["id"])


def test_stand_zaehlt_mit_jeder_aenderung(fest):
    planer, event, _ = fest
    vorher = planer.stand_nummer(event["id"])
    planer.eintrag_anlegen(event["id"], {"titel": "Kaffee", "tag": "2026-12-24"})
    assert planer.stand_nummer(event["id"]) == vorher + 1
    with fehler("titel"):
        planer.eintrag_anlegen(event["id"], {"titel": ""})
    assert planer.stand_nummer(event["id"]) == vorher + 1  # ein Fehler ändert nichts


# ---- Personen --------------------------------------------------------------------------------------------------

def test_personen_anlegen_aendern_entfernen(fest):
    planer, event, personen = fest
    eid = event["id"]
    greta = planer.person_anlegen(eid, {"name": " Greta "})
    # Ida, Karl, Tom und Lea tragen die Farben 0 bis 3; Greta bekommt die nächste freie.
    assert greta == {"id": greta["id"], "name": "Greta", "sprache": "de", "erinnerung_eintrag": True, "erinnerung_frist": True,
                     "farbe": 4, "emoji": ""}
    with fehler("name_vergeben"):
        planer.person_anlegen(eid, {"name": "greta"})
    with fehler("name"):
        planer.person_anlegen(eid, {"name": ""})
    geaendert = planer.person_aendern(eid, greta["id"], {"name": "Tante Greta", "sprache": "en", "erinnerung_frist": False})
    assert (geaendert["name"], geaendert["sprache"], geaendert["erinnerung_frist"]) == ("Tante Greta", "en", False)
    planer.person_aendern(eid, greta["id"], {"name": "TANTE GRETA"})  # der eigene Name darf bleiben
    with fehler("name_vergeben"):
        planer.person_aendern(eid, greta["id"], {"name": "Ida"})
    eintrag = planer.eintrag_anlegen(eid, {"titel": "Stollen", "zustaendig": [greta["id"], personen["Ida"]]})
    planer.person_entfernen(eid, greta["id"])
    assert planer.eintrag_lesen(eid, eintrag["id"])["zustaendig"] == [personen["Ida"]]
    with fehler("unbekannt"):
        planer.person_lesen(eid, greta["id"])


def test_jede_person_hat_eigene_adressen(fest):
    planer, event, personen = fest
    ida, karl = (planer.adressen(event["id"], personen[n]) for n in ("Ida", "Karl"))
    assert len({ida["verbindung"], ida["kalender"], karl["verbindung"], karl["kalender"]}) == 4
    assert planer.person_zu_verbindung(ida["verbindung"]) == (event["id"], personen["Ida"])
    assert planer.person_zu_kalender(karl["kalender"]) == (event["id"], personen["Karl"])
    with fehler("unbekannt"):
        planer.person_zu_verbindung(ida["kalender"])
    assert "verbindung" not in planer.personen(event["id"])[0]


def test_events_sind_voneinander_getrennt(fest):
    planer, event, personen = fest
    anderes = planer.event_anlegen({"titel": "Sommerfest", "erster_tag": "2027-07-01", "letzter_tag": "2027-07-02", "personen": ["Mia"]})
    eintrag = planer.eintrag_anlegen(event["id"], {"titel": "Kaffee"})
    for aufruf in (lambda: planer.eintrag_lesen(anderes["id"], eintrag["id"]),
                   lambda: planer.eintrag_aendern(anderes["id"], eintrag["id"], {"erledigt": True}),
                   lambda: planer.person_lesen(anderes["id"], personen["Ida"]),
                   lambda: planer.art_loeschen(anderes["id"], event["schnell_art"])):
        with fehler("unbekannt"):
            aufruf()
    with fehler("person_unbekannt"):
        planer.eintrag_anlegen(anderes["id"], {"titel": "Grillen", "zustaendig": [personen["Ida"]]})
    with fehler("art_unbekannt"):
        planer.eintrag_anlegen(anderes["id"], {"titel": "Grillen", "art": event["schnell_art"]})


# ---- Arten und Zusatzfelder ------------------------------------------------------------------------------------

def test_arten_verwalten(fest):
    planer, event, _ = fest
    eid = event["id"]
    deko = planer.art_anlegen(eid, {"bezeichnung": "Deko", "emoji": "🕯️", "im_kalender": False})
    assert planer.arten(eid)[-1] == deko
    with fehler("bezeichnung_vergeben"):
        planer.art_anlegen(eid, {"bezeichnung": "essen"})
    assert planer.art_aendern(eid, deko["id"], {"bezeichnung": "Schmuck", "im_kalender": True})["im_kalender"] is True
    with fehler("eingabe"):
        planer.art_aendern(eid, deko["id"], {"im_kalender": "ja"})
    eintrag = planer.eintrag_anlegen(eid, {"titel": "Kerzen", "art": deko["id"]})
    planer.art_loeschen(eid, deko["id"])
    assert planer.eintrag_lesen(eid, eintrag["id"])["art"] is None
    planer.art_loeschen(eid, event["schnell_art"])
    assert planer.event_lesen(eid)["schnell_art"] is None
    assert planer.schnelleingabe(eid, {"tag": None, "text": "Ohne Art"})["art"] is None


def test_zusatzfelder_verwalten(fest):
    planer, event, _ = fest
    eid = event["id"]
    kosten = planer.feld_anlegen(eid, {"bezeichnung": "Kosten", "auf_karte": True})
    bringt = planer.feld_anlegen(eid, {"bezeichnung": "Wer bringt mit"})
    assert planer.felder(eid) == [kosten, {"id": bringt["id"], "bezeichnung": "Wer bringt mit", "auf_karte": False}]
    eintrag = planer.eintrag_anlegen(eid, {"titel": "Baum", "zusatz": {str(kosten["id"]): "45 €", str(bringt["id"]): "Karl"}})
    # Nur das genannte Feld ändert sich; ein leerer Wert leert es.
    eintrag = planer.eintrag_aendern(eid, eintrag["id"], {"zusatz": {str(bringt["id"]): ""}})
    assert eintrag["zusatz"] == {str(kosten["id"]): "45 €"}
    with fehler("feld_unbekannt"):
        planer.eintrag_aendern(eid, eintrag["id"], {"zusatz": {"999": "x"}})
    assert planer.feld_aendern(eid, kosten["id"], {"auf_karte": False})["auf_karte"] is False
    planer.feld_loeschen(eid, kosten["id"])
    assert planer.eintrag_lesen(eid, eintrag["id"])["zusatz"] == {}


# ---- Einträge --------------------------------------------------------------------------------------------------

def test_eintrag_mit_allen_feldern(fest):
    planer, event, personen = fest
    eid = event["id"]
    art = planer.arten(eid)[0]["id"]
    eintrag = planer.eintrag_anlegen(eid, {
        "titel": "Spaziergang am See", "tag": "2026-12-24", "zeit": {"art": "uhrzeit", "beginn": "14:00", "dauer": 90},
        "alle": True, "zustaendig": [personen["Tom"], personen["Ida"]], "art": art, "emoji": "🚶",
        "ort": "Treffpunkt am Bootssteg", "notiz": "Thermoskanne mitnehmen.", "unterpunkte": ["Punsch", {"text": "Becher", "erledigt": True}],
    })
    assert eintrag["gruppe"] == "nachmittag"
    assert eintrag["zustaendig"] == sorted([personen["Tom"], personen["Ida"]])
    assert [(p["text"], p["erledigt"]) for p in eintrag["unterpunkte"]] == [("Punsch", False), ("Becher", True)]
    assert (eintrag["alle"], eintrag["art"], eintrag["emoji"], eintrag["erledigt"], eintrag["frist"]) == (True, art, "🚶", False, None)
    assert planer.stand(eid)["eintraege"] == [eintrag]


def test_eintrag_prueft_die_angaben(fest):
    planer, event, _ = fest
    eid = event["id"]
    for daten, code in (({"titel": "  "}, "titel"), ({"titel": "x" * 201}, "zu_lang"),
                        ({"titel": "A", "tag": "2026-12-28"}, "tag_ausserhalb"), ({"titel": "A", "tag": "morgen"}, "datum"),
                        ({"titel": "A", "frist": "2026-12-28"}, "frist_zu_spaet"),
                        ({"titel": "A", "tag": "2026-12-24", "zeit": {"art": "uhrzeit", "beginn": "24:00"}}, "uhrzeit"),
                        ({"titel": "A", "zustaendig": [999]}, "person_unbekannt"), ({"titel": "A", "art": 999}, "art_unbekannt"),
                        ({"titel": "A", "erledigt": "ja"}, "eingabe"), ({"titel": "A", "farbe": "rot"}, "eingabe"),
                        ({"titel": "A", "unterpunkte": [{"text": ""}]}, "unterpunkte"), ("Kaffee", "eingabe")):
        with fehler(code):
            planer.eintrag_anlegen(eid, daten)
    assert planer.eintraege(eid) == []


def test_frist_nur_in_moeglichst_bald_und_zeit_nur_am_tag(fest):
    planer, event, _ = fest
    eid = event["id"]
    bald = planer.eintrag_anlegen(eid, {"titel": "Baum besorgen", "frist": "2026-12-19", "zeit": {"art": "tageszeit", "wert": "abend"}})
    assert (bald["tag"], bald["zeit"], bald["gruppe"], bald["frist"]) == (None, None, None, "2026-12-19")
    # Verschieben auf einen Tag: die Frist entfällt, ohne Angabe gilt „irgendwann“.
    am_tag = planer.eintrag_aendern(eid, bald["id"], {"tag": "2026-12-23"})
    assert (am_tag["frist"], am_tag["zeit"]) == (None, {"art": "tageszeit", "wert": "irgendwann"})
    am_tag = planer.eintrag_aendern(eid, bald["id"], {"zeit": {"art": "uhrzeit", "beginn": "16:00", "dauer": 120}})
    # Verschieben auf einen anderen Tag behält die Uhrzeit, zurück nach „Möglichst bald“ verliert sie.
    assert planer.eintrag_aendern(eid, bald["id"], {"tag": "2026-12-25"})["zeit"]["beginn"] == "16:00"
    assert planer.eintrag_aendern(eid, bald["id"], {"tag": None})["zeit"] is None


def test_abhaken_und_teilweise_aendern(fest):
    planer, event, personen = fest
    eid = event["id"]
    eintrag = planer.eintrag_anlegen(eid, {"titel": "Tisch decken", "tag": "2026-12-24", "zustaendig": [personen["Lea"]], "ort": "Esszimmer"})
    fertig = planer.eintrag_aendern(eid, eintrag["id"], {"erledigt": True})
    assert fertig["erledigt"] and fertig["erledigt_am"]
    assert (fertig["titel"], fertig["zustaendig"], fertig["ort"]) == ("Tisch decken", [personen["Lea"]], "Esszimmer")
    nochmal = planer.eintrag_aendern(eid, eintrag["id"], {"erledigt": True, "ort": ""})
    assert (nochmal["erledigt_am"], nochmal["ort"]) == (fertig["erledigt_am"], "")
    offen = planer.eintrag_aendern(eid, eintrag["id"], {"erledigt": False})
    assert (offen["erledigt"], offen["erledigt_am"]) == (False, None)


def test_unterpunkte_ersetzen_und_abhaken(fest):
    planer, event, _ = fest
    eid = event["id"]
    eintrag = planer.eintrag_anlegen(eid, {"titel": "Großeinkauf", "unterpunkte": ["Kartoffeln", "Gans", "Rotkohl"]})
    kartoffeln, gans, rotkohl = eintrag["unterpunkte"]
    eintrag = planer.unterpunkt_setzen(eid, eintrag["id"], gans["id"], {"erledigt": True})
    # Neue Liste: Rotkohl nach vorn, Kartoffeln entfallen, Gans bleibt abgehakt, Butter kommt dazu.
    eintrag = planer.eintrag_aendern(eid, eintrag["id"], {"unterpunkte": [{"id": rotkohl["id"]}, {"id": gans["id"], "text": "Gans (4 kg)"}, "Butter"]})
    assert [(p["text"], p["erledigt"]) for p in eintrag["unterpunkte"]] == [("Rotkohl", False), ("Gans (4 kg)", True), ("Butter", False)]
    assert [p["id"] for p in eintrag["unterpunkte"]][:2] == [rotkohl["id"], gans["id"]]
    with fehler("unbekannt"):
        planer.unterpunkt_setzen(eid, eintrag["id"], kartoffeln["id"], {"erledigt": True})
    with fehler("eingabe"):
        planer.unterpunkt_setzen(eid, eintrag["id"], gans["id"], {})


def test_reihenfolge_im_tag_und_in_moeglichst_bald(fest):
    planer, event, _ = fest
    eid = event["id"]

    def neu(titel, tag="2026-12-24", **mehr):
        planer.eintrag_anlegen(eid, {"titel": titel, "tag": tag, **mehr})

    def uhr(beginn):
        return {"zeit": {"art": "uhrzeit", "beginn": beginn}}

    def grob(wert):
        return {"zeit": {"art": "tageszeit", "wert": wert}}

    neu("Abwasch")
    neu("Würstchen", **uhr("19:00"))
    neu("Tisch decken", **grob("nachmittag"))
    neu("Bescherung", **uhr("17:30"))
    neu("Kartoffelsalat", **grob("vormittag"))
    neu("Frühstück", **uhr("08:00"))
    neu("Brötchen holen", **grob("frueh"))
    neu("Kirche", **uhr("10:30"))
    neu("Punsch", **grob("abend"))
    neu("Plätzchen", tag="2026-12-23")
    neu("Ohne Frist", tag=None)
    neu("Späte Frist", tag=None, frist="2026-12-27")
    neu("Frühe Frist", tag=None, frist="2026-12-19")
    eintraege = planer.eintraege(eid)
    assert [(e["titel"], e["gruppe"]) for e in eintraege] == [
        ("Frühe Frist", None), ("Späte Frist", None), ("Ohne Frist", None),
        ("Plätzchen", "irgendwann"),
        ("Brötchen holen", "frueh"),
        ("Frühstück", "vormittag"), ("Kartoffelsalat", "vormittag"), ("Kirche", "vormittag"),
        ("Tisch decken", "nachmittag"), ("Bescherung", "nachmittag"),
        ("Punsch", "abend"), ("Würstchen", "abend"),
        ("Abwasch", "irgendwann"),
    ]


def test_schnelleingabe(fest):
    planer, event, personen = fest
    eid = event["id"]
    kaffee = planer.schnelleingabe(eid, {"tag": "2026-12-25", "text": "15:00 Kaffee"}, wer=personen["Ida"])
    assert (kaffee["titel"], kaffee["zeit"], kaffee["zustaendig"], kaffee["art"]) == (
        "Kaffee", {"art": "uhrzeit", "beginn": "15:00", "dauer": 60}, [personen["Ida"]], event["schnell_art"])
    spuelen = planer.schnelleingabe(eid, {"tag": "2026-12-25", "text": "Spülen"})
    assert (spuelen["zeit"], spuelen["zustaendig"]) == ({"art": "tageszeit", "wert": "irgendwann"}, [])
    bald = planer.schnelleingabe(eid, {"tag": None, "text": "9:00 Stühle leihen"}, wer=personen["Tom"])
    assert (bald["titel"], bald["tag"], bald["zeit"]) == ("Stühle leihen", None, None)
    with fehler("titel"):
        planer.schnelleingabe(eid, {"tag": "2026-12-25", "text": "   "})


def test_eintrag_loeschen(fest):
    planer, event, _ = fest
    eintrag = planer.eintrag_anlegen(event["id"], {"titel": "Doppelt", "unterpunkte": ["a"]})
    planer.eintrag_loeschen(event["id"], eintrag["id"])
    assert planer.eintraege(event["id"]) == []
    assert planer.db.execute("SELECT COUNT(*) FROM unterpunkte").fetchone()[0] == 0
    with fehler("unbekannt"):
        planer.eintrag_loeschen(event["id"], eintrag["id"])


def test_daten_bleiben_in_der_datei(tmp_path):
    pfad = str(tmp_path / "paula.sqlite")
    erster = Planer(pfad)
    event = erster.event_anlegen({"titel": "Fest", "erster_tag": "2027-05-01", "letzter_tag": "2027-05-02", "personen": ["Mia"]})
    erster.eintrag_anlegen(event["id"], {"titel": "Kuchen", "tag": "2027-05-01"})
    erster.schliessen()
    zweiter = Planer(pfad)  # öffnet dieselbe Datei, ohne das Schema erneut anzulegen
    assert [e["titel"] for e in zweiter.eintraege(event["id"])] == ["Kuchen"]
    zweiter.schliessen()


def test_art_der_schnelleingabe_setzen(planer):
    event = planer.event_anlegen({"titel": "Sommerfest", "erster_tag": "2026-07-03", "letzter_tag": "2026-07-04"})
    anderes = planer.event_anlegen({"titel": "Herbstfest", "erster_tag": "2026-10-02", "letzter_tag": "2026-10-03"})
    eid, essen = event["id"], planer.arten(event["id"])[1]["id"]
    stand = planer.stand_nummer(eid)
    assert planer.schnell_art_setzen(eid, {"schnell_art": essen})["schnell_art"] == essen
    assert planer.stand_nummer(eid) == stand + 1
    assert planer.schnelleingabe(eid, {"tag": "2026-07-03", "text": "Grillen"})["art"] == essen
    for falsch, code in ((planer.arten(anderes["id"])[0]["id"], "art_unbekannt"), ("1", "eingabe"), (True, "eingabe")):
        with pytest.raises(Fehler) as f:
            planer.schnell_art_setzen(eid, {"schnell_art": falsch})
        assert f.value.code == code
    assert planer.schnell_art_setzen(eid, {"schnell_art": None})["schnell_art"] is None


# ---- Events für alle (Schema-Stufe 2) -------------------------------------------------------------------------------

def test_person_legt_event_an_und_ist_anleger(fest):
    planer, event, wer = fest
    planer.person_aendern(event["id"], wer["Karl"], {"sprache": "en", "erinnerung_frist": False})
    neu = planer.event_anlegen_durch(event["id"], wer["Karl"], {"titel": "Sommerfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Lea"]})
    dort = planer.personen(neu["id"])
    assert [p["name"] for p in dort] == ["Karl", "Lea"] and neu["anleger"] == neu["ich"] == dort[0]["id"]
    assert dort[0]["sprache"] == "en" and dort[0]["erinnerung_frist"] is False and neu["sprache"] == "en"
    assert planer.adressen(neu["id"], neu["ich"])["verbindung"] == planer.adressen(event["id"], wer["Karl"])["verbindung"]
    assert planer.adressen(neu["id"], neu["ich"])["kalender"] != planer.adressen(event["id"], wer["Karl"])["kalender"]
    assert [e["titel"] for e in planer.meine_events(neu["id"], neu["ich"])] == ["Weihnachten bei Ida", "Sommerfest"]
    assert [e["titel"] for e in planer.meine_events(neu["id"], dort[1]["id"])] == ["Sommerfest"]
    assert planer.event_lesen(event["id"])["anleger"] is None
    with pytest.raises(Fehler, match="unbekannt"):
        planer.event_anlegen_durch(event["id"], 999, {"titel": "X", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03"})
    with pytest.raises(Fehler, match="eingabe"):
        planer.event_anlegen_durch(event["id"], wer["Karl"], {"titel": "X", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "sprache": "de"})


def test_nur_der_anleger_aendert_titel_zeitraum_und_loescht(fest):
    planer, event, wer = fest
    neu = planer.event_anlegen_durch(event["id"], wer["Karl"], {"titel": "Sommerfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Lea"]})
    karl, lea = [p["id"] for p in planer.personen(neu["id"])]
    for handlung in (lambda: planer.event_aendern_durch(neu["id"], lea, {"titel": "Leas Fest"}),
                     lambda: planer.event_loeschen_durch(neu["id"], lea),
                     lambda: planer.event_aendern_durch(event["id"], wer["Ida"], {"titel": "Meins"}),  # vom Betreiber angelegt
                     lambda: planer.event_loeschen_durch(event["id"], wer["Ida"])):
        with pytest.raises(Fehler, match="nur_anleger"):
            handlung()
    with pytest.raises(Fehler, match="unbekannt"):
        planer.event_aendern_durch(neu["id"], wer["Karl"], {"titel": "X"})  # Karls Nummer aus dem anderen Event gilt hier nicht
    with pytest.raises(Fehler, match="eingabe"):
        planer.event_aendern_durch(neu["id"], karl, {"anleger": lea})  # die Rolle vergibt nur der Betreiber
    stand = planer.stand_nummer(neu["id"])
    assert planer.event_aendern_durch(neu["id"], karl, {"titel": "Gartenfest", "letzter_tag": "2027-07-04"})["tage"][-1] == "2027-07-04"
    assert planer.stand_nummer(neu["id"]) == stand + 1
    # Der Betreiber darf alles und kann die Rolle weitergeben; ohne Anleger bleibt nur er.
    assert planer.event_aendern(neu["id"], {"anleger": lea})["anleger"] == lea
    assert planer.event_aendern_durch(neu["id"], lea, {"titel": "Leas Fest"})["titel"] == "Leas Fest"
    with pytest.raises(Fehler, match="person_unbekannt"):
        planer.event_aendern(neu["id"], {"anleger": wer["Ida"]})
    planer.person_entfernen(neu["id"], lea)
    assert planer.event_lesen(neu["id"])["anleger"] is None
    assert planer.event_aendern(neu["id"], {"anleger": karl})["anleger"] == karl
    planer.event_loeschen_durch(neu["id"], karl)
    assert [e["id"] for e in planer.events()] == [event["id"]]
    assert planer.db.execute("SELECT COUNT(*) FROM verbindungen").fetchone()[0] == 4  # keine verwaisten Verbindungen


def test_event_aufnehmen_fuehrt_verbindungen_zusammen(fest):
    planer, event, wer = fest
    b = planer.event_anlegen({"titel": "Ostern", "erster_tag": "2027-03-26", "letzter_tag": "2027-03-29", "personen": ["Ida", "Tom"]})
    c = planer.event_anlegen_durch(b["id"], planer.personen(b["id"])[0]["id"], {"titel": "Pfingsten", "erster_tag": "2027-05-15", "letzter_tag": "2027-05-17"})
    ida_b = planer.personen(b["id"])[0]["id"]
    alt = planer.adressen(b["id"], ida_b)["verbindung"]
    neue = planer.event_aufnehmen(event["id"], wer["Ida"], "https://paula.example/mcp/" + alt)
    assert [e["titel"] for e in neue] == ["Ostern", "Pfingsten"] and neue[0]["ich"] == ida_b
    assert [e["titel"] for e in planer.meine_events(event["id"], wer["Ida"])] == ["Weihnachten bei Ida", "Ostern", "Pfingsten"]
    meine = planer.adressen(event["id"], wer["Ida"])["verbindung"]
    assert planer.adressen(c["id"], c["ich"])["verbindung"] == meine
    assert planer.person_zu_verbindung(meine) == (event["id"], wer["Ida"])
    with pytest.raises(Fehler, match="unbekannt"):
        planer.person_zu_verbindung(alt)
    for falsch in (alt, "", None, 7):
        with pytest.raises(Fehler, match="adresse_unbekannt"):
            planer.event_aufnehmen(event["id"], wer["Ida"], falsch)
    with pytest.raises(Fehler, match="schon_dabei"):
        planer.event_aufnehmen(event["id"], wer["Ida"], planer.adressen(b["id"], planer.personen(b["id"])[1]["id"])["verbindung"])
    # Fällt das erste Event weg, führt dieselbe Adresse zum nächsten.
    planer.event_loeschen(event["id"])
    assert planer.person_zu_verbindung(meine) == (b["id"], ida_b)


def test_alte_datenbank_bekommt_verbindungen_und_bleibt_erreichbar(tmp_path):
    import sqlite3
    from paula import speicher
    pfad = str(tmp_path / "alt.db")
    db = sqlite3.connect(pfad, isolation_level=None)
    db.executescript("BEGIN;" + speicher.SCHEMA[0] + "PRAGMA user_version = 1; COMMIT;")
    db.execute("INSERT INTO events (id, schluessel, titel, erster_tag, letzter_tag, sprache, erstellt) VALUES (1,'link','Altes Fest','2026-12-23','2026-12-24','de','')")
    db.execute("INSERT INTO personen (id, event_id, name, sprache, verbindung, kalender) VALUES (5, 1, 'Ida', 'de', 'alte-adresse', 'alter-kalender')")
    db.close()
    planer = Planer(pfad)
    assert planer.person_zu_verbindung("alte-adresse") == (1, 5) and {k: v for k, v in planer.adressen(1, 5).items() if k != "kalender_alle"} == {"verbindung": "alte-adresse", "kalender": "alter-kalender"}
    assert planer.event_lesen(1)["anleger"] is None
    neu = planer.event_anlegen_durch(1, 5, {"titel": "Neues Fest", "erster_tag": "2027-01-01", "letzter_tag": "2027-01-02"})
    assert planer.adressen(neu["id"], neu["ich"])["verbindung"] == "alte-adresse"
    planer.schliessen()


def test_freiwillige_email_des_anlegers(fest):
    planer, event, wer = fest
    basis = {"titel": "Sommerfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03"}
    for falsch in ("karl", "karl@", "a b@c.de", 7):
        with pytest.raises(Fehler, match="email"):
            planer.event_anlegen_durch(event["id"], wer["Karl"], {**basis, "email": falsch})
    assert len(planer.events()) == 1  # nichts halb angelegt
    ohne = planer.event_anlegen_durch(event["id"], wer["Karl"], {**basis, "titel": "Ohne"})
    neu = planer.event_anlegen_durch(event["id"], wer["Karl"], {**basis, "email": " Karl@Beispiel.example ", "personen": ["Lea"]})
    assert neu["hat_email"] and not ohne["hat_email"] and "email" not in neu
    assert "karl@beispiel.example" not in str(planer.stand(neu["id"]))  # die Adresse steht in keinem Plan
    assert [e["id"] for e in planer.events_zu_email("KARL@beispiel.example")] == [neu["id"]]
    assert planer.events_zu_email("niemand@beispiel.example") == [] and planer.events_zu_email("") == []
    karl, lea = [p["id"] for p in planer.personen(neu["id"])]
    with pytest.raises(Fehler, match="nur_anleger"):
        planer.event_aendern_durch(neu["id"], lea, {"email": "lea@beispiel.example"})
    assert planer.event_aendern_durch(ohne["id"], ohne["ich"], {"email": "karl@beispiel.example"})["hat_email"]
    assert len(planer.events_zu_email("karl@beispiel.example")) == 2
    assert not planer.event_aendern_durch(ohne["id"], ohne["ich"], {"email": ""})["hat_email"]
    assert planer.event_aendern_durch(neu["id"], karl, {"titel": "Gartenfest"})["hat_email"]  # bleibt, wenn sie nicht genannt wird
    # Wechselt die Rolle, gehört die Adresse niemandem mehr.
    assert not planer.event_aendern(neu["id"], {"anleger": lea})["hat_email"]
    assert planer.events_zu_email("karl@beispiel.example") == []


# ---- Farbe und Emoji je Person (Issue #10) ----------------------------------------------------------------------

def _event(planer, *namen, titel="Familienfest"):
    event = planer.event_anlegen({"titel": titel, "erster_tag": "2027-05-01", "letzter_tag": "2027-05-05", "personen": list(namen)})
    return event["id"], {p["name"]: p["id"] for p in planer.personen(event["id"])}


def _farben(planer, eid):
    return {p["name"]: p["farbe"] for p in planer.personen(eid)}


def test_farbe_der_reihe_nach_und_danach_die_seltenste(planer):
    # AC-01: leeres Event der Reihe nach; mehr als acht Personen beginnen wieder vorn.
    eid, wer = _event(planer, "Omi", "Opa", "Olaf")
    assert _farben(planer, eid) == {"Omi": 0, "Opa": 1, "Olaf": 2}
    for name in ("Steffi", "Jonas", "Mia", "Ben", "Cleo"):
        planer.person_anlegen(eid, {"name": name})
    assert [p["farbe"] for p in planer.personen(eid)] == [0, 1, 2, 3, 4, 5, 6, 7]
    assert planer.person_anlegen(eid, {"name": "Dana"})["farbe"] == 0
    assert planer.person_anlegen(eid, {"name": "Emil"})["farbe"] == 1
    # Seltenste Farbe zuerst: 3 und 5 werden frei und sind dann am seltensten; bei Gleichstand gewinnt die kleinste Nummer.
    planer.person_entfernen(eid, next(p["id"] for p in planer.personen(eid) if p["name"] == "Mia"))
    planer.person_entfernen(eid, next(p["id"] for p in planer.personen(eid) if p["name"] == "Steffi"))
    assert planer.person_anlegen(eid, {"name": "Finn"})["farbe"] == 3
    assert planer.person_anlegen(eid, {"name": "Gesa"})["farbe"] == 5
    assert planer.person_anlegen(eid, {"name": "Hugo"})["farbe"] == 2
    # Jedes Event zählt für sich.
    anderes, _ = _event(planer, "Mia", titel="Sommerfest")
    assert _farben(planer, anderes) == {"Mia": 0}


def test_farbe_bleibt_und_ist_keine_eingabe(planer):
    # AC-02, AC-04
    eid, wer = _event(planer, "Omi", "Opa", "Olaf", "Steffi")
    planer.person_aendern(eid, wer["Steffi"], {"name": "Stefanie", "emoji": "🦊"})
    planer.person_entfernen(eid, wer["Opa"])
    assert _farben(planer, eid) == {"Omi": 0, "Olaf": 2, "Stefanie": 3}
    for angabe in ({"farbe": 5}, {"erstellt": "2026-01-01T00:00:00Z"}, {"zuletzt": None}):
        with fehler("eingabe"):
            planer.person_aendern(eid, wer["Omi"], angabe)
        with fehler("eingabe"):
            planer.person_anlegen(eid, {"name": "Neu", **angabe})
    assert _farben(planer, eid) == {"Omi": 0, "Olaf": 2, "Stefanie": 3}


def test_emoji_der_person_setzen_leeren_und_pruefen(planer):
    # AC-09, AC-10
    eid, wer = _event(planer, "Omi", "Opa")
    assert planer.person_lesen(eid, wer["Opa"])["emoji"] == ""
    assert planer.person_aendern(eid, wer["Opa"], {"emoji": "🎩"})["emoji"] == "🎩"
    assert planer.person_anlegen(eid, {"name": "Olaf", "emoji": " ⛄ "})["emoji"] == "⛄"
    assert planer.person_anlegen(eid, {"name": "Mia", "emoji": ""})["emoji"] == ""
    for falsch in ("ab", "🎩🎩", "🎩 Opa", 7):
        with fehler("emoji"):
            planer.person_aendern(eid, wer["Opa"], {"emoji": falsch})
        with fehler("emoji"):
            planer.person_anlegen(eid, {"name": "Jonas", "emoji": falsch})
    assert planer.person_lesen(eid, wer["Opa"])["emoji"] == "🎩" and "Jonas" not in _farben(planer, eid)
    assert planer.person_aendern(eid, wer["Opa"], {"emoji": ""})["emoji"] == ""
    # Geprüft wird nur, was neu gesetzt wird: ein alter, nicht regelgerechter Wert blockiert keine Umbenennung.
    planer.db.execute("UPDATE personen SET emoji = 'alt' WHERE id = ?", (wer["Omi"],))
    geaendert = planer.person_aendern(eid, wer["Omi"], {"name": "Oma", "emoji": "alt"})
    assert (geaendert["name"], geaendert["emoji"]) == ("Oma", "alt")


def test_anlegerin_nimmt_ihr_emoji_ins_neue_event_mit(planer):
    # AC-12
    eid, wer = _event(planer, "Steffi", "Jonas")
    planer.person_aendern(eid, wer["Steffi"], {"emoji": "🦊"})
    neu = planer.event_anlegen_durch(eid, wer["Steffi"], {"titel": "Gartenfest", "erster_tag": "2027-07-01", "letzter_tag": "2027-07-02", "personen": ["Mia"]})
    dort = {p["name"]: p for p in planer.personen(neu["id"])}
    assert (dort["Steffi"]["emoji"], dort["Steffi"]["farbe"]) == ("🦊", 0)
    assert (dort["Mia"]["emoji"], dort["Mia"]["farbe"]) == ("", 1)


def _alte_datei(tmp_path):
    """Datenbank der Stufe 4 mit zwei Events, Personen und einem Eintrag; die Nummern der Personen sind gemischt."""
    import sqlite3
    from paula import speicher
    pfad = str(tmp_path / "stufe4.db")
    db = sqlite3.connect(pfad, isolation_level=None)
    db.executescript("BEGIN;" + speicher.SCHEMA[0] + "PRAGMA user_version = 1; COMMIT;")
    for nr, titel in ((1, "Altes Fest"), (2, "Anderes Fest")):
        db.execute("INSERT INTO events (id, schluessel, titel, erster_tag, letzter_tag, sprache, erstellt) VALUES (?,?,?,'2026-12-23','2026-12-24','de','')",
                   (nr, f"link{nr}", titel))
    namen = ["Omi", "Opa", "Olaf", "Steffi", "Jonas", "Mia", "Ben", "Cleo", "Dana"]
    for nr, name in enumerate(namen, start=1):
        db.execute("INSERT INTO personen (id, event_id, name, sprache, verbindung, kalender) VALUES (?,1,?,'de',?,?)", (nr * 2, name, f"v{nr}", f"k{nr}"))
    for nr, name in ((3, "Ida"), (5, "Karl")):
        db.execute("INSERT INTO personen (id, event_id, name, sprache, verbindung, kalender) VALUES (?,2,?,'de',?,?)", (nr, name, f"w{nr}", f"l{nr}"))
    db.execute("INSERT INTO eintraege (id, event_id, titel, tag, zeit_art, tageszeit, erstellt, geaendert)"
               " VALUES (7, 1, 'Baum besorgen', '2026-12-23', 'tageszeit', 'irgendwann', '2026-11-01T08:00:00Z', '2026-11-02T09:00:00Z')")
    db.execute("INSERT INTO zustaendige VALUES (7, 4)")
    for stufe in (1, 2, 3):
        db.executescript("BEGIN;" + speicher.SCHEMA[stufe] + f"PRAGMA user_version = {stufe + 1}; COMMIT;")
    db.close()
    return pfad


def test_alte_datenbank_kommt_ohne_verlust_auf_die_neueste_stufe(tmp_path):
    # AC-03, AC-39 und Test 1 des Testplans (#10, #11); seit #22 ist die neueste Stufe 6
    pfad = _alte_datei(tmp_path)
    for _ in range(2):  # der zweite Start ändert nichts
        planer = Planer(pfad)
        assert planer.db.execute("PRAGMA user_version").fetchone()[0] == 8
        assert [(p["name"], p["farbe"], p["emoji"]) for p in planer.personen(1)] == [
            ("Omi", 0, ""), ("Opa", 1, ""), ("Olaf", 2, ""), ("Steffi", 3, ""), ("Jonas", 4, ""), ("Mia", 5, ""),
            ("Ben", 6, ""), ("Cleo", 7, ""), ("Dana", 0, "")]
        assert [(p["name"], p["farbe"]) for p in planer.personen(2)] == [("Ida", 0), ("Karl", 1)]
        eintrag = planer.eintrag_lesen(1, 7)
        assert (eintrag["titel"], eintrag["tag"], eintrag["zustaendig"]) == ("Baum besorgen", "2026-12-23", [4])
        # Ein Eintrag aus der Zeit davor hat keinen Verlauf, kennt aber den Tag seiner Anlage.
        assert (eintrag["erstellt"], eintrag["zuletzt"]) == ("2026-11-01T08:00:00Z", None)
        assert planer.verlauf(1, 7) == {"erstellt": "2026-11-01T08:00:00Z", "aenderungen": []}
        planer.schliessen()


def test_neue_datenbank_hat_die_verlaufstabelle(planer):
    # AC-39 (#10, #11); seit #22 ist die neueste Stufe 6
    assert planer.db.execute("PRAGMA user_version").fetchone()[0] == 8
    spalten = {z["name"] for z in planer.db.execute("PRAGMA table_info(personen)")}
    assert {"farbe", "emoji"} <= spalten
    assert {z["name"] for z in planer.db.execute("PRAGMA table_info(aenderungen)")} == {
        "id", "eintrag_id", "person_id", "name", "quelle", "am", "art", "angaben"}
    indexe = [[s["name"] for s in planer.db.execute(f"PRAGMA index_info({z['name']})")]
              for z in planer.db.execute("PRAGMA index_list(aenderungen)")]
    assert ["eintrag_id", "id"] in indexe


# ---- Änderungsverlauf je Eintrag (Issue #11) ---------------------------------------------------------------------

@pytest.fixture
def uhr(monkeypatch):
    """Feste Uhr des Speichers, die sich von Hand weiterstellen lässt."""
    from paula import speicher
    stand = {"jetzt": "2026-12-06T10:00:00Z"}
    monkeypatch.setattr(speicher, "_jetzt", lambda: stand["jetzt"])
    return lambda zeit: stand.update(jetzt=zeit)


def _zeilen(planer, eid, nr):
    return planer.verlauf(eid, nr)["aenderungen"]


def _letzte(planer, eid, nr):
    """Die Angaben der neuesten Änderung."""
    zeile = _zeilen(planer, eid, nr)[0]
    assert zeile["art"] == "geaendert"
    return zeile["angaben"]


def test_verlauf_nennt_wer_wann_und_ueber_welchen_weg(fest, uhr):
    # AC-18, AC-19, AC-23 und Test 2 des Testplans
    planer, event, wer = fest
    eid = event["id"]
    eintrag = planer.eintrag_anlegen(eid, {"titel": "Kaffee", "tag": "2026-12-24"}, durch=(wer["Ida"], "app"))
    assert eintrag["erstellt"] == "2026-12-06T10:00:00Z"
    assert eintrag["zuletzt"] == {"art": "angelegt", "person": wer["Ida"], "name": "Ida", "quelle": "app", "am": "2026-12-06T10:00:00Z"}
    uhr("2026-12-06T11:30:00Z")
    eintrag = planer.eintrag_aendern(eid, eintrag["id"], {"titel": "Kaffee und Kuchen"}, durch=(wer["Karl"], "claude"))
    assert eintrag["zuletzt"] == {"art": "geaendert", "person": wer["Karl"], "name": "Karl", "quelle": "claude", "am": "2026-12-06T11:30:00Z"}
    assert planer.eintraege(eid)[0]["zuletzt"] == eintrag["zuletzt"]  # der Plan liefert dieselbe Angabe
    assert planer.verlauf(eid, eintrag["id"]) == {"erstellt": "2026-12-06T10:00:00Z", "aenderungen": [
        {"art": "geaendert", "person": wer["Karl"], "name": "Karl", "quelle": "claude", "am": "2026-12-06T11:30:00Z",
         "angaben": [{"feld": "titel", "alt": "Kaffee", "neu": "Kaffee und Kuchen"}]},
        {"art": "angelegt", "person": wer["Ida"], "name": "Ida", "quelle": "app", "am": "2026-12-06T10:00:00Z", "angaben": []},
    ]}
    assert "aenderungen" not in eintrag and "verlauf" not in eintrag  # den Verlauf gibt es nur auf Nachfrage
    anderes = planer.event_anlegen({"titel": "Sommerfest", "erster_tag": "2027-07-01", "letzter_tag": "2027-07-02"})
    for aufruf in (lambda: planer.verlauf(anderes["id"], eintrag["id"]), lambda: planer.verlauf(eid, 999)):
        with fehler("unbekannt"):
            aufruf()


def test_verlauf_ohne_handelnde_person(fest, uhr):
    # AC-27, AC-42: Aufrufe ohne „durch“ verhalten sich wie zuvor und zählen als App ohne Namen.
    planer, event, wer = fest
    eid = event["id"]
    eintrag = planer.eintrag_anlegen(eid, {"titel": "Kaffee"})
    planer.eintrag_aendern(eid, eintrag["id"], {"ort": "Küche"}, durch=(None, "claude"))
    planer.eintrag_aendern(eid, eintrag["id"], {"ort": "Garten"})
    assert [(z["art"], z["person"], z["name"], z["quelle"]) for z in _zeilen(planer, eid, eintrag["id"])] == [
        ("geaendert", None, None, "app"), ("geaendert", None, None, "claude"), ("angelegt", None, None, "app")]


def test_verlauf_je_feld(fest, uhr):
    # AC-20
    planer, event, wer = fest
    eid = event["id"]
    programm, essen, einkauf, aufgabe = (a["id"] for a in planer.arten(eid))
    kosten = str(planer.feld_anlegen(eid, {"bezeichnung": "Kosten"})["id"])
    eintrag = planer.eintrag_anlegen(eid, {
        "titel": "Brunch", "tag": "2026-12-24", "zeit": {"art": "uhrzeit", "beginn": "10:30", "dauer": 60}, "art": aufgabe,
        "zustaendig": [wer["Ida"]], "emoji": "🥐", "ort": "Küche", "notiz": "Geheimes Rezept", "zusatz": {kosten: "45 €"},
        "unterpunkte": ["Brötchen", "Eier"]})
    nr = eintrag["id"]
    broetchen, eier = eintrag["unterpunkte"]

    def nach(daten):
        planer.eintrag_aendern(eid, nr, daten, durch=(wer["Ida"], "app"))
        return _letzte(planer, eid, nr)

    assert nach({"titel": "Großer Brunch"}) == [{"feld": "titel", "alt": "Brunch", "neu": "Großer Brunch"}]
    assert nach({"tag": "2026-12-25"}) == [{"feld": "tag", "alt": "2026-12-24", "neu": "2026-12-25"}]
    assert nach({"zeit": {"art": "tageszeit", "wert": "abend"}}) == [
        {"feld": "zeit", "alt": {"art": "uhrzeit", "beginn": "10:30", "dauer": 60}, "neu": {"art": "tageszeit", "wert": "abend"}}]
    assert nach({"zustaendig": [wer["Karl"], wer["Lea"]]}) == [
        {"feld": "zustaendig", "alt": {"alle": False, "namen": ["Ida"]}, "neu": {"alle": False, "namen": ["Karl", "Lea"]}}]
    assert nach({"alle": True, "zustaendig": []}) == [
        {"feld": "zustaendig", "alt": {"alle": False, "namen": ["Karl", "Lea"]}, "neu": {"alle": True, "namen": []}}]
    assert nach({"art": essen}) == [{"feld": "art", "alt": "Aufgabe", "neu": "Essen"}]
    assert nach({"emoji": "🥞"}) == [{"feld": "emoji", "alt": "🥐", "neu": "🥞"}]
    assert nach({"ort": "Wintergarten"}) == [{"feld": "ort", "alt": "Küche", "neu": "Wintergarten"}]
    notiz = nach({"notiz": "Noch geheimeres Rezept"})
    assert [a["feld"] for a in notiz] == ["notiz"] and "Rezept" not in str(notiz)  # ohne Wortlaut
    assert nach({"erledigt": True}) == [{"feld": "erledigt", "neu": True}]
    assert nach({"erledigt": False}) == [{"feld": "erledigt", "neu": False}]
    assert nach({"zusatz": {kosten: "50 €"}}) == [{"feld": "zusatz", "name": "Kosten", "alt": "45 €", "neu": "50 €"}]
    # Unterpunkte: abhaken über die Liste, dazu und weg.
    assert nach({"unterpunkte": [{"id": broetchen["id"], "erledigt": True}, {"id": eier["id"]}]}) == [
        {"feld": "unterpunkt", "text": "Brötchen", "neu": True}]
    assert nach({"unterpunkte": [{"id": broetchen["id"]}, "Lachs", "Saft"]}) == [
        {"feld": "unterpunkte", "dazu": ["Lachs", "Saft"], "weg": ["Eier"]}]
    # Mehrere Felder in einem Zug ergeben eine Zeile mit mehreren Angaben.
    assert {a["feld"] for a in nach({"titel": "Brunch", "ort": "Küche"})} == {"titel", "ort"}
    # „Möglichst bald“ mit Frist
    bald = planer.eintrag_anlegen(eid, {"titel": "Baum besorgen", "frist": "2026-12-23"})
    planer.eintrag_aendern(eid, bald["id"], {"frist": "2026-12-24"})
    assert _letzte(planer, eid, bald["id"]) == [{"feld": "frist", "alt": "2026-12-23", "neu": "2026-12-24"}]


def test_unterpunkt_abhaken_steht_im_verlauf(fest, uhr):
    # AC-20, AC-21
    planer, event, wer = fest
    eid = event["id"]
    eintrag = planer.eintrag_anlegen(eid, {"titel": "Großeinkauf", "unterpunkte": ["Kartoffeln", "Gans"]})
    nr, gans = eintrag["id"], eintrag["unterpunkte"][1]["id"]
    uhr("2026-12-06T12:00:00Z")
    eintrag = planer.unterpunkt_setzen(eid, nr, gans, {"erledigt": True}, durch=(wer["Tom"], "claude"))
    assert eintrag["zuletzt"] == {"art": "geaendert", "person": wer["Tom"], "name": "Tom", "quelle": "claude", "am": "2026-12-06T12:00:00Z"}
    assert _letzte(planer, eid, nr) == [{"feld": "unterpunkt", "text": "Gans", "neu": True}]
    uhr("2026-12-06T13:00:00Z")
    planer.unterpunkt_setzen(eid, nr, gans, {"erledigt": True}, durch=(wer["Lea"], "app"))  # wiederholter Haken ohne Netz
    assert len(_zeilen(planer, eid, nr)) == 2 and planer.eintrag_lesen(eid, nr)["zuletzt"]["name"] == "Tom"
    planer.unterpunkt_setzen(eid, nr, gans, {"erledigt": False}, durch=(wer["Lea"], "app"))
    assert _letzte(planer, eid, nr) == [{"feld": "unterpunkt", "text": "Gans", "neu": False}]


def test_keine_zeile_ohne_unterschied(fest, uhr):
    # AC-21
    planer, event, wer = fest
    eid = event["id"]
    eintrag = planer.eintrag_anlegen(eid, {"titel": "Tisch decken", "tag": "2026-12-24", "ort": "Esszimmer"}, durch=(wer["Lea"], "app"))
    nr = eintrag["id"]
    planer.eintrag_aendern(eid, nr, {"erledigt": True}, durch=(wer["Lea"], "app"))
    vorher = planer.eintrag_lesen(eid, nr)["zuletzt"]
    uhr("2026-12-07T08:00:00Z")
    for gleich in ({"erledigt": True}, {"titel": "Tisch decken", "ort": "Esszimmer"}, {"tag": "2026-12-24"}, {}):
        planer.eintrag_aendern(eid, nr, gleich, durch=(wer["Karl"], "claude"))
    assert len(_zeilen(planer, eid, nr)) == 2 and planer.eintrag_lesen(eid, nr)["zuletzt"] == vorher


def test_von_selbst_entfallendes_wird_nicht_gemeldet(fest, uhr):
    # AC-22
    planer, event, wer = fest
    eid = event["id"]
    # Aus „Möglichst bald“ auf einen Tag: die Frist entfällt von selbst, die Zeit wird von selbst „irgendwann“.
    bald = planer.eintrag_anlegen(eid, {"titel": "Baum besorgen", "frist": "2026-12-23"})
    planer.eintrag_aendern(eid, bald["id"], {"tag": "2026-12-24"})
    assert _letzte(planer, eid, bald["id"]) == [{"feld": "tag", "alt": None, "neu": "2026-12-24"}]
    # Vom Tag nach „Möglichst bald“: die Uhrzeit entfällt von selbst.
    tag = planer.eintrag_anlegen(eid, {"titel": "Brunch", "tag": "2026-12-25", "zeit": {"art": "uhrzeit", "beginn": "10:30", "dauer": 60}})
    planer.eintrag_aendern(eid, tag["id"], {"tag": None})
    assert _letzte(planer, eid, tag["id"]) == [{"feld": "tag", "alt": "2026-12-25", "neu": None}]
    # Wer beim Verschieben auf einen Tag selbst eine Uhrzeit nennt, sieht sie im Verlauf.
    planer.eintrag_aendern(eid, tag["id"], {"tag": "2026-12-26", "zeit": {"art": "tageszeit", "wert": "abend"}})
    assert _letzte(planer, eid, tag["id"]) == [
        {"feld": "tag", "alt": None, "neu": "2026-12-26"}, {"feld": "zeit", "alt": None, "neu": {"art": "tageszeit", "wert": "abend"}}]


def test_verlauf_behaelt_hoechstens_50_zeilen(fest, uhr):
    # AC-24
    planer, event, wer = fest
    eid = event["id"]
    nr = planer.eintrag_anlegen(eid, {"titel": "Liste 0"}, durch=(wer["Ida"], "app"))["id"]
    for n in range(1, 61):
        planer.eintrag_aendern(eid, nr, {"titel": f"Liste {n}"}, durch=(wer["Karl"], "app"))
    zeilen = _zeilen(planer, eid, nr)
    assert len(zeilen) == 50 and zeilen[-1]["art"] == "angelegt" and zeilen[-1]["name"] == "Ida"
    assert zeilen[0]["angaben"] == [{"feld": "titel", "alt": "Liste 59", "neu": "Liste 60"}]
    assert zeilen[-2]["angaben"] == [{"feld": "titel", "alt": "Liste 11", "neu": "Liste 12"}]  # die neuesten 49
    assert planer.db.execute("SELECT COUNT(*) FROM aenderungen WHERE eintrag_id = ?", (nr,)).fetchone()[0] == 50
    # Ein Eintrag aus der Zeit davor (ohne „angelegt“) behält die neuesten 50.
    planer.db.execute("DELETE FROM aenderungen WHERE eintrag_id = ? AND art = 'angelegt'", (nr,))
    for n in range(61, 64):
        planer.eintrag_aendern(eid, nr, {"titel": f"Liste {n}"})
    zeilen = _zeilen(planer, eid, nr)
    assert len(zeilen) == 50 and {z["art"] for z in zeilen} == {"geaendert"}
    assert zeilen[-1]["angaben"] == [{"feld": "titel", "alt": "Liste 13", "neu": "Liste 14"}]


def test_verlauf_faellt_mit_dem_eintrag_weg(fest):
    # AC-25
    planer, event, wer = fest
    eid = event["id"]
    nr = planer.eintrag_anlegen(eid, {"titel": "Kaffee"}, durch=(wer["Ida"], "app"))["id"]
    bleibt = planer.eintrag_anlegen(eid, {"titel": "Kuchen"})["id"]
    planer.eintrag_aendern(eid, nr, {"erledigt": True})
    planer.eintrag_loeschen(eid, nr)
    assert [z["eintrag_id"] for z in planer.db.execute("SELECT eintrag_id FROM aenderungen")] == [bleibt]


def test_name_im_verlauf_ueberdauert_die_person(planer, uhr):
    # AC-26
    eid, wer = _event(planer, "Mia", "Jonas")
    nr = planer.eintrag_anlegen(eid, {"titel": "Picknick", "zustaendig": [wer["Mia"]]}, durch=(wer["Jonas"], "app"))["id"]
    planer.eintrag_aendern(eid, nr, {"ort": "Am See"}, durch=(wer["Mia"], "claude"))
    planer.person_aendern(eid, wer["Jonas"], {"name": "Jo"})  # der Verlauf nennt den Namen von damals
    planer.person_entfernen(eid, wer["Mia"])
    eintrag = planer.eintrag_lesen(eid, nr)
    assert eintrag["zustaendig"] == []
    assert eintrag["zuletzt"] == {"art": "geaendert", "person": None, "name": "Mia", "quelle": "claude", "am": "2026-12-06T10:00:00Z"}
    assert [(z["person"], z["name"]) for z in _zeilen(planer, eid, nr)] == [(None, "Mia"), (wer["Jonas"], "Jonas")]


def test_stille_aenderungen_schreiben_keinen_verlauf(fest, uhr):
    # AC-28
    planer, event, wer = fest
    eid = event["id"]
    deko = planer.art_anlegen(eid, {"bezeichnung": "Deko"})["id"]
    kosten = planer.feld_anlegen(eid, {"bezeichnung": "Kosten"})["id"]
    nr = planer.eintrag_anlegen(eid, {"titel": "Kerzen", "art": deko, "zustaendig": [wer["Lea"], wer["Tom"]], "zusatz": {str(kosten): "12 €"}},
                                durch=(wer["Ida"], "app"))["id"]
    vorher = planer.eintrag_lesen(eid, nr)["zuletzt"]
    uhr("2026-12-08T09:00:00Z")
    planer.feld_loeschen(eid, kosten)
    planer.art_loeschen(eid, deko)
    planer.person_entfernen(eid, wer["Tom"])
    eintrag = planer.eintrag_lesen(eid, nr)
    assert (eintrag["art"], eintrag["zusatz"], eintrag["zustaendig"]) == (None, {}, [wer["Lea"]])
    assert eintrag["zuletzt"] == vorher and len(_zeilen(planer, eid, nr)) == 1


def test_schnelleingabe_kennt_zustaendige_und_handelnde_person(fest, uhr):
    # AC-18: „wer“ bleibt die zuständige Person, „durch“ ist die handelnde.
    planer, event, wer = fest
    eid = event["id"]
    eintrag = planer.schnelleingabe(eid, {"tag": "2026-12-24", "text": "15:00 Kaffee"}, wer["Karl"], durch=(wer["Lea"], "claude"))
    assert eintrag["zustaendig"] == [wer["Karl"]]
    assert eintrag["zuletzt"] == {"art": "angelegt", "person": wer["Lea"], "name": "Lea", "quelle": "claude", "am": "2026-12-06T10:00:00Z"}
    ohne = planer.schnelleingabe(eid, {"tag": None, "text": "Baum"}, wer["Karl"])
    assert (ohne["zuletzt"]["person"], ohne["zuletzt"]["quelle"]) == (None, "app")


def test_unterschiede_als_reine_funktion(fest):
    # AC-20: zwei Einträge in der Form von eintrag_lesen hinein, Liste der Angaben heraus; nichts wird gelesen oder geschrieben.
    planer, event, wer = fest
    eid = event["id"]
    alt = planer.eintrag_anlegen(eid, {"titel": "Brunch", "tag": "2026-12-24", "ort": "Küche", "unterpunkte": ["Eier"]})
    stand = planer.stand_nummer(eid)
    assert planer._unterschiede(alt, alt) == []
    assert planer._unterschiede(alt, {**alt, "geaendert": "2027-01-01T00:00:00Z", "erledigt_am": None, "gruppe": "abend"}) == []
    assert planer._unterschiede(alt, {**alt, "titel": "Später Brunch", "ort": ""}) == [
        {"feld": "titel", "alt": "Brunch", "neu": "Später Brunch"}, {"feld": "ort", "alt": "Küche", "neu": ""}]
    assert planer._unterschiede(alt, {**alt, "erledigt": True}) == [{"feld": "erledigt", "neu": True}]
    assert planer._unterschiede(alt, {**alt, "unterpunkte": [{**alt["unterpunkte"][0], "erledigt": True}]}) == [
        {"feld": "unterpunkt", "text": "Eier", "neu": True}]
    assert planer._unterschiede(alt, {**alt, "unterpunkte": []}) == [{"feld": "unterpunkte", "dazu": [], "weg": ["Eier"]}]
    assert planer.stand_nummer(eid) == stand


# ---- Kalender-Abo: Arten je Person (Issue #22) -------------------------------------------------------------------

def _arten(planer, eid):
    """Nummern der Arten nach Bezeichnung."""
    return {a["bezeichnung"]: a["id"] for a in planer.arten(eid)}


def _wahl(planer, eid, person):
    """Die Wahl einer Person kurz: je Bezeichnung (zeigen, vorgabe), dazu „ohne Art“."""
    wahl = planer.kalender_wahl(eid, person)
    assert set(wahl) == {"arten", "ohne_art"}
    return {a["bezeichnung"]: (a["zeigen"], a["vorgabe"]) for a in wahl["arten"]}, wahl["ohne_art"]


def _wahl_zeilen(planer):
    """Was wirklich gespeichert ist: (Person, Art, zeigen) je Abweichung."""
    return [tuple(z) for z in planer.db.execute("SELECT person_id, art_id, zeigen FROM kalender_wahl ORDER BY person_id, art_id")]


VORGABE = {"Programm": (True, True), "Essen": (True, True), "Einkauf": (False, False), "Aufgabe": (False, False)}


def test_schema_stufe_6_neu_und_aus_dem_bestand(planer, tmp_path):
    # AC-01: GIVEN eine neue und eine alte Datenbankdatei der Stufe 5 mit Personen und Arten / WHEN Paula startet /
    # THEN stehen beide auf Stufe 6 mit Tabelle `kalender_wahl` und Spalte `personen.kalender_ohne_art` (Vorgabe 0);
    # die alte Datei hat keine Zeilen in `kalender_wahl`, nichts ist verloren, ein zweiter Start ändert nichts.
    from tests import beispiel

    pfad = str(tmp_path / "stufe5.db")
    alt = beispiel.stufe5_datei(pfad)
    for start in range(2):
        bestand = Planer(pfad)
        for db in (planer.db, bestand.db):
            assert db.execute("PRAGMA user_version").fetchone()[0] == 8
            spalten = {z["name"]: z for z in db.execute("PRAGMA table_info(kalender_wahl)")}
            assert set(spalten) == {"person_id", "art_id", "zeigen"}
            assert {n: z["pk"] for n, z in spalten.items()} == {"person_id": 1, "art_id": 2, "zeigen": 0}
            assert all(z["notnull"] for z in spalten.values())
            fremd = {z["from"]: (z["table"], z["on_delete"]) for z in db.execute("PRAGMA foreign_key_list(kalender_wahl)")}
            assert fremd == {"person_id": ("personen", "CASCADE"), "art_id": ("arten", "CASCADE")}
            ohne = next(z for z in db.execute("PRAGMA table_info(personen)") if z["name"] == "kalender_ohne_art")
            assert ohne["notnull"] == 1 and str(ohne["dflt_value"]) == "0"
        assert bestand.db.execute("SELECT COUNT(*) FROM kalender_wahl").fetchone()[0] == 0
        assert bestand.db.execute("SELECT COUNT(*) FROM personen WHERE kalender_ohne_art <> 0").fetchone()[0] == 0
        assert [(p["id"], p["name"], p["sprache"], p["farbe"]) for p in bestand.personen(1)] == [(2, "Ida", "de", 0), (4, "Karl", "en", 1)]
        assert [(a["id"], a["bezeichnung"], a["emoji"], a["im_kalender"]) for a in bestand.arten(1)] == [
            (11, "Programm", "🎉", True), (12, "Essen", "🍽️", True), (13, "Einkauf", "🛒", False), (14, "Aufgabe", "📌", False)]
        assert [(e["id"], e["art"]) for e in bestand.eintraege(1)] == [(24, 14), (26, 11), (23, 13), (22, 12), (21, 11), (25, None)]
        assert bestand.stand_nummer(1) == 9 and bestand.adressen(1, 2) == {"verbindung": "v2", "kalender": "k2", "kalender_alle": "alle2"}
        assert _wahl(bestand, 1, alt["personen"]["Karl"]) == (VORGABE, False)
        bestand.schliessen()


def test_kalender_wahl_ohne_eigene_wahl_ist_die_vorgabe_des_events(fest):
    # AC-02: GIVEN eine Person ohne eigene Wahl / WHEN `kalender_wahl` gelesen wird / THEN liefert es je Art
    # {id, bezeichnung, emoji, zeigen, vorgabe} in der Reihenfolge von `arten()` mit zeigen == vorgabe == im_kalender,
    # und `ohne_art` ist falsch; eine unbekannte Person ergibt `Fehler("unbekannt")`.
    planer, event, wer = fest
    eid = event["id"]
    wahl = planer.kalender_wahl(eid, wer["Ida"])
    assert wahl == {"ohne_art": False, "arten": [
        {"id": a["id"], "bezeichnung": a["bezeichnung"], "emoji": a["emoji"], "zeigen": a["im_kalender"], "vorgabe": a["im_kalender"]}
        for a in planer.arten(eid)]}
    assert [(a["bezeichnung"], a["emoji"], a["zeigen"], a["vorgabe"]) for a in wahl["arten"]] == [
        ("Programm", "🎉", True, True), ("Essen", "🍽️", True, True), ("Einkauf", "🛒", False, False), ("Aufgabe", "📌", False, False)]
    assert all(type(a[feld]) is bool for a in wahl["arten"] for feld in ("zeigen", "vorgabe")) and wahl["ohne_art"] is False
    anderes = planer.event_anlegen({"titel": "Sommerfest", "erster_tag": "2027-07-01", "letzter_tag": "2027-07-02", "personen": ["Mia"]})
    for event_nr, person in ((eid, 99999), (anderes["id"], wer["Ida"]), (99999, wer["Ida"])):
        with fehler("unbekannt"):
            planer.kalender_wahl(event_nr, person)
    assert _wahl_zeilen(planer) == []  # Lesen legt nichts an


def test_kalender_wahl_setzen_speichert_nur_die_abweichung(fest):
    # AC-03: GIVEN Ida ohne eigene Wahl / WHEN sie Einkauf einschaltet und Programm ausschaltet / THEN zeigt ihre Wahl
    # Einkauf (Vorgabe falsch) und kein Programm (Vorgabe wahr); gespeichert sind genau zwei Zeilen für Ida, keine für Karl.
    planer, event, wer = fest
    eid, art = event["id"], _arten(planer, event["id"])
    danach = planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {str(art["Einkauf"]): True, str(art["Programm"]): False}})
    assert danach == planer.kalender_wahl(eid, wer["Ida"])
    assert _wahl(planer, eid, wer["Ida"]) == ({**VORGABE, "Einkauf": (True, False), "Programm": (False, True)}, False)
    assert _wahl_zeilen(planer) == sorted([(wer["Ida"], art["Programm"], 0), (wer["Ida"], art["Einkauf"], 1)])
    assert _wahl(planer, eid, wer["Karl"]) == (VORGABE, False)
    # Dieselbe Wahl noch einmal: keine zweite Zeile. Ein Wert gleich der Vorgabe legt keine Zeile an.
    planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {str(art["Einkauf"]): True, str(art["Essen"]): True}})
    assert len(_wahl_zeilen(planer)) == 2
    # Karl wählt für sich; Idas Wahl bleibt.
    planer.kalender_wahl_setzen(eid, wer["Karl"], {"arten": {str(art["Aufgabe"]): True}})
    assert _wahl(planer, eid, wer["Karl"])[0]["Aufgabe"] == (True, False)
    assert _wahl(planer, eid, wer["Ida"])[0]["Aufgabe"] == (False, False) and len(_wahl_zeilen(planer)) == 3


def test_kalender_wahl_zuruecknehmen_loescht_die_abweichung(fest):
    # AC-04: GIVEN Idas Abweichungen / WHEN sie Einkauf wieder aus- und Programm wieder einschaltet / THEN sind beide
    # Zeilen gelöscht und die Wahl ist wieder die Vorgabe; `ohne_art` wahr setzt die Spalte auf 1, falsch auf 0.
    planer, event, wer = fest
    eid, art = event["id"], _arten(planer, event["id"])
    planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {str(art["Einkauf"]): True, str(art["Programm"]): False}})
    planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {str(art["Einkauf"]): False}})
    assert _wahl_zeilen(planer) == [(wer["Ida"], art["Programm"], 0)]
    planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {str(art["Programm"]): True}})
    assert _wahl_zeilen(planer) == [] and _wahl(planer, eid, wer["Ida"]) == (VORGABE, False)

    def spalte(person):
        return planer.db.execute("SELECT kalender_ohne_art FROM personen WHERE id = ?", (wer[person],)).fetchone()[0]

    assert planer.kalender_wahl_setzen(eid, wer["Ida"], {"ohne_art": True})["ohne_art"] is True
    assert (spalte("Ida"), spalte("Karl")) == (1, 0) and _wahl(planer, eid, wer["Karl"])[1] is False
    assert planer.kalender_wahl_setzen(eid, wer["Ida"], {"ohne_art": False})["ohne_art"] is False
    assert spalte("Ida") == 0 and _wahl_zeilen(planer) == []


def test_kalender_wahl_neue_art_und_geaenderte_vorgabe(fest):
    # AC-05: GIVEN Ida hat Einkauf eingeschaltet / WHEN eine neue Art angelegt wird / THEN folgt sie für alle der
    # Vorgabe (keine Zeile); WHEN das Event die Vorgabe von Essen ausschaltet / THEN folgt Karl, Ida behält Einkauf.
    planer, event, wer = fest
    eid, art = event["id"], _arten(planer, event["id"])
    planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {str(art["Einkauf"]): True}})
    planer.art_anlegen(eid, {"bezeichnung": "Spiele", "emoji": "🎲", "im_kalender": True})
    planer.art_anlegen(eid, {"bezeichnung": "Deko", "emoji": "🕯️", "im_kalender": False})
    for person in ("Ida", "Karl"):
        wahl = _wahl(planer, eid, wer[person])[0]
        assert (wahl["Spiele"], wahl["Deko"]) == ((True, True), (False, False)), person
        assert list(wahl) == ["Programm", "Essen", "Einkauf", "Aufgabe", "Spiele", "Deko"]
    assert _wahl_zeilen(planer) == [(wer["Ida"], art["Einkauf"], 1)]
    planer.art_aendern(eid, art["Essen"], {"im_kalender": False})
    assert _wahl(planer, eid, wer["Karl"])[0]["Essen"] == (False, False)
    ida = _wahl(planer, eid, wer["Ida"])[0]
    assert ida["Essen"] == (False, False) and ida["Einkauf"] == (True, False)
    # Die eigene Zeile gilt, bis die Person sie zurücknimmt: auch wenn das Event die Vorgabe auf denselben Wert stellt.
    planer.art_aendern(eid, art["Einkauf"], {"im_kalender": True})
    assert _wahl(planer, eid, wer["Ida"])[0]["Einkauf"] == (True, True) and _wahl(planer, eid, wer["Karl"])[0]["Einkauf"] == (True, True)
    planer.art_aendern(eid, art["Einkauf"], {"im_kalender": False})
    assert _wahl(planer, eid, wer["Ida"])[0]["Einkauf"] == (True, False) and _wahl(planer, eid, wer["Karl"])[0]["Einkauf"] == (False, False)
    # Umbenennen und neues Emoji der Art stehen in der Wahl, die Wahl bleibt.
    planer.art_aendern(eid, art["Einkauf"], {"bezeichnung": "Besorgung", "emoji": "🧺"})
    einkauf = next(a for a in planer.kalender_wahl(eid, wer["Ida"])["arten"] if a["id"] == art["Einkauf"])
    assert einkauf == {"id": art["Einkauf"], "bezeichnung": "Besorgung", "emoji": "🧺", "zeigen": True, "vorgabe": False}


def test_kalender_wahl_wird_mit_art_person_und_event_weggeraeumt(fest):
    # AC-06: GIVEN Zeilen in `kalender_wahl` für Ida und Karl / WHEN eine Art gelöscht, eine Person entfernt oder das
    # Event gelöscht wird / THEN verschwinden die zugehörigen Zeilen (keine verwaisten).
    planer, event, wer = fest
    eid, art = event["id"], _arten(planer, event["id"])
    anderes = planer.event_anlegen({"titel": "Sommerfest", "erster_tag": "2027-07-01", "letzter_tag": "2027-07-02", "personen": ["Mia"]})
    mia, dort = planer.personen(anderes["id"])[0]["id"], _arten(planer, anderes["id"])
    planer.kalender_wahl_setzen(anderes["id"], mia, {"arten": {str(dort["Einkauf"]): True}})
    for person in ("Ida", "Karl"):
        planer.kalender_wahl_setzen(eid, wer[person], {"arten": {str(art["Einkauf"]): True, str(art["Programm"]): False, str(art["Aufgabe"]): True}})
    assert len(_wahl_zeilen(planer)) == 7
    planer.art_loeschen(eid, art["Aufgabe"])
    assert art["Aufgabe"] not in [z[1] for z in _wahl_zeilen(planer)] and len(_wahl_zeilen(planer)) == 5
    planer.person_entfernen(eid, wer["Karl"])
    assert wer["Karl"] not in [z[0] for z in _wahl_zeilen(planer)] and len(_wahl_zeilen(planer)) == 3
    planer.event_loeschen(eid)
    assert _wahl_zeilen(planer) == [(mia, dort["Einkauf"], 1)]
    verwaist = planer.db.execute("SELECT COUNT(*) FROM kalender_wahl WHERE person_id NOT IN (SELECT id FROM personen)"
                                 " OR art_id NOT IN (SELECT id FROM arten)").fetchone()[0]
    assert verwaist == 0


def test_kalender_wahl_eingabefehler_aendern_nichts(fest):
    # AC-07: GIVEN eine Anfrage an `kalender_wahl_setzen` / WHEN sie eine Art eines anderen Events, eine nicht
    # vorhandene Art, einen Schlüssel, der keine ganze Zahl ist, einen Wert, der kein Wahrheitswert ist, ein
    # unbekanntes Feld oder `arten` als Nicht-Objekt nennt / THEN wirft sie `unbekannt` bzw. `eingabe`, und auch
    # gültige Teile derselben Anfrage sind nicht gespeichert.
    planer, event, wer = fest
    eid, art = event["id"], _arten(planer, event["id"])
    anderes = planer.event_anlegen({"titel": "Sommerfest", "erster_tag": "2027-07-01", "letzter_tag": "2027-07-02", "personen": ["Mia"]})
    fremd = _arten(planer, anderes["id"])["Einkauf"]
    gut = {str(art["Einkauf"]): True}
    for daten, code in (({"arten": {**gut, str(fremd): True}}, "unbekannt"), ({"arten": {**gut, "99999": True}}, "unbekannt"),
                        ({"arten": {**gut, "Einkauf": True}}, "eingabe"), ({"arten": {**gut, "1.5": True}}, "eingabe"),
                        ({"arten": {**gut, "": True}}, "eingabe"),
                        ({"arten": {**gut, str(art["Programm"]): "nein"}}, "eingabe"), ({"arten": {**gut, str(art["Programm"]): 0}}, "eingabe"),
                        ({"arten": {**gut, str(art["Programm"]): None}}, "eingabe"),
                        ({"arten": gut, "ohne_art": "ja"}, "eingabe"), ({"arten": gut, "ohne_art": 1}, "eingabe"),
                        ({"arten": gut, "zeigen": True}, "eingabe"), ({"arten": gut, "ohne_art": True, "name": "Ida B."}, "eingabe"),
                        ({"ohne_art": True, "arten": [art["Einkauf"]]}, "eingabe"), ({"ohne_art": True, "arten": "alle"}, "eingabe"),
                        ({"ohne_art": True, "arten": None}, "eingabe"), ([], "eingabe"), ("Einkauf", "eingabe")):
        with fehler(code):
            planer.kalender_wahl_setzen(eid, wer["Ida"], daten)
        assert _wahl_zeilen(planer) == [] and _wahl(planer, eid, wer["Ida"]) == (VORGABE, False), daten
    for event_nr, person in ((eid, 99999), (anderes["id"], wer["Ida"])):
        with fehler("unbekannt"):
            planer.kalender_wahl_setzen(event_nr, person, {"arten": gut, "ohne_art": True})
    assert _wahl_zeilen(planer) == []
    # Auch eine bestehende Wahl bleibt bei einem Fehler, wie sie ist.
    planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": gut, "ohne_art": True})
    with fehler("unbekannt"):
        planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {str(art["Einkauf"]): False, "99999": True}, "ohne_art": False})
    assert _wahl_zeilen(planer) == [(wer["Ida"], art["Einkauf"], 1)] and _wahl(planer, eid, wer["Ida"])[1] is True


def test_kalender_wahl_schluessel_ist_nur_die_nummer_einer_art(fest):
    # AC-07 (Befund F001): GIVEN ein Schlüssel in `arten`, der keine Nummer einer Art dieses Events ist / WHEN
    # `kalender_wahl_setzen` ihn bekommt / THEN ist es `eingabe`, wenn er keine ganze Zahl aus den Ziffern 0 bis 9 ist,
    # und `unbekannt`, wenn es die Zahl als Art nicht gibt, auch bei mehr Ziffern, als Python in eine Zahl umwandelt;
    # nichts ist gespeichert, auch der gültige Teil nicht.
    planer, event, wer = fest
    eid, art = event["id"], _arten(planer, event["id"])
    nr = str(art["Einkauf"])
    gut = {str(art["Aufgabe"]): True}
    for schluessel, code in (("9" * 5000, "unbekannt"), ("9" * 4301, "unbekannt"), ("9" * 30, "unbekannt"), (str(2 ** 63), "unbekannt"),
                             ("0", "unbekannt"), ("0" * 5000, "unbekannt"),
                             ("", "eingabe"), (" ", "eingabe"), (nr + ".0", "eingabe"), (" " + nr, "eingabe"), (nr + " ", "eingabe"),
                             ("+" + nr, "eingabe"), ("-" + nr, "eingabe"), (nr + "\n", "eingabe"), ("1e3", "eingabe"), ("0x1", "eingabe"),
                             ("1_0", "eingabe"), ("١", "eingabe"), ("１", "eingabe"), ("²", "eingabe"), ("9" * 5000 + "x", "eingabe")):
        with fehler(code):
            planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {**gut, schluessel: True}, "ohne_art": True})
        assert _wahl_zeilen(planer) == [] and _wahl(planer, eid, wer["Ida"]) == (VORGABE, False), schluessel[:20]
    # Ein unlesbarer Wert zählt vor einer unbekannten Nummer, wie bei kurzen Nummern.
    for unbekannte in ("99999", "9" * 5000):
        with fehler("eingabe"):
            planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {unbekannte: True, nr: "ja"}})
    assert _wahl_zeilen(planer) == []


def test_kalender_wahl_zaehlt_den_stand_nicht_und_laesst_adressen_und_plan(fest):
    # AC-08, AC-37, AC-33: GIVEN ein Event mit Stand N / WHEN eine Wahl gesetzt oder zurückgenommen wird / THEN ist
    # `stand_nummer` weiter N, `adressen()` liefert jedes Mal dieselben Schlüssel und der Plan ist unverändert.
    planer, event, wer = fest
    eid, art = event["id"], _arten(planer, event["id"])
    planer.eintrag_anlegen(eid, {"titel": "Nüsse kaufen", "tag": "2026-12-23", "art": art["Einkauf"], "zustaendig": [wer["Ida"]]})
    stand, adressen, plan = planer.stand_nummer(eid), [planer.adressen(eid, wer[n]) for n in ("Ida", "Karl")], planer.stand(eid)
    for daten in ({"arten": {str(art["Einkauf"]): True}}, {"ohne_art": True}, {"arten": {str(art["Programm"]): False}, "ohne_art": False},
                  {"arten": {str(art["Einkauf"]): False, str(art["Programm"]): True}}, {}):
        planer.kalender_wahl_setzen(eid, wer["Ida"], daten)
        assert planer.stand_nummer(eid) == stand
        assert [planer.adressen(eid, wer[n]) for n in ("Ida", "Karl")] == adressen
        assert planer.stand(eid) == plan
    assert "kalender" not in str(plan["personen"]) and "ohne_art" not in str(plan)


def test_kalender_wahl_leere_anfrage_aendert_nichts(fest):
    # AC-09: GIVEN eine Person mit oder ohne Wahl / WHEN `kalender_wahl_setzen` mit `{}` aufgerufen wird / THEN ändert
    # sich nichts und es kommt die aktuelle Wahl zurück.
    planer, event, wer = fest
    eid, art = event["id"], _arten(planer, event["id"])
    ohne = planer.kalender_wahl(eid, wer["Karl"])
    assert planer.kalender_wahl_setzen(eid, wer["Karl"], {}) == ohne and _wahl_zeilen(planer) == []
    assert planer.kalender_wahl_setzen(eid, wer["Karl"], {"arten": {}}) == ohne and _wahl_zeilen(planer) == []
    mit = planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {str(art["Einkauf"]): True}, "ohne_art": True})
    zeilen = _wahl_zeilen(planer)
    assert planer.kalender_wahl_setzen(eid, wer["Ida"], {}) == mit == planer.kalender_wahl(eid, wer["Ida"])
    assert _wahl_zeilen(planer) == zeilen == [(wer["Ida"], art["Einkauf"], 1)] and mit["ohne_art"] is True


def test_kalender_wahl_in_einem_event_ohne_arten(fest):
    # AC-34: GIVEN ein Event, in dem alle Arten gelöscht sind / WHEN `kalender_wahl` gelesen wird / THEN ist die Liste
    # der Arten leer, und „ohne Art“ lässt sich trotzdem setzen.
    planer, event, wer = fest
    eid = event["id"]
    planer.kalender_wahl_setzen(eid, wer["Ida"], {"arten": {str(planer.arten(eid)[2]["id"]): True}})
    for art in planer.arten(eid):
        planer.art_loeschen(eid, art["id"])
    assert planer.kalender_wahl(eid, wer["Ida"]) == {"arten": [], "ohne_art": False} and _wahl_zeilen(planer) == []
    assert planer.kalender_wahl_setzen(eid, wer["Ida"], {"ohne_art": True}) == {"arten": [], "ohne_art": True}
    assert planer.kalender_wahl(eid, wer["Karl"]) == {"arten": [], "ohne_art": False}


def test_kalender_wahl_bleibt_in_der_datei(tmp_path):
    # AC-27 (Speicher): Die Wahl übersteht einen Neustart des Dienstes.
    pfad = str(tmp_path / "paula.db")
    planer = Planer(pfad)
    event = planer.event_anlegen({"titel": "Fest", "erster_tag": "2027-05-01", "letzter_tag": "2027-05-02", "personen": ["Ida", "Karl"]})
    ida, karl = (p["id"] for p in planer.personen(event["id"]))
    art = _arten(planer, event["id"])
    gesetzt = planer.kalender_wahl_setzen(event["id"], ida, {"arten": {str(art["Einkauf"]): True, str(art["Essen"]): False}, "ohne_art": True})
    planer.schliessen()
    wieder = Planer(pfad)
    assert wieder.kalender_wahl(event["id"], ida) == gesetzt
    assert _wahl(wieder, event["id"], karl) == (VORGABE, False)
    wieder.schliessen()


# ---- Eigenes Event ohne Admin (Issue #39) --------------------------------------------------------------------------
# Spec: docs/specs/feature/freunde-einladen-neu.md (Tests 1 und 2). Alle Angaben sind erfunden.
from paula import texte  # noqa: E402
from paula.speicher import STANDARD_ARTEN  # noqa: E402


def _anzahl(planer):
    return tuple(planer.db.execute(f"SELECT COUNT(*) FROM {tabelle}").fetchone()[0]
                 for tabelle in ("events", "personen", "verbindungen", "arten"))


def test_event_anlegen_offen_macht_die_person_zum_anleger(planer):
    # AC-04/AC-05: GIVEN gültige Angaben mit Name, ohne E-Mail / WHEN event_anlegen_offen läuft / THEN gibt es das
    # Event mit Standard-Arten und genau eine Person „Mara“; sie ist Anleger mit eigener Verbindung, `ich` nennt sie,
    # die Sprache stimmt, und es ist keine Adresse hinterlegt.
    vorher = _anzahl(planer)
    neu = planer.event_anlegen_offen({"titel": "  Sommerfest am See ", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-04",
                                      "name": " Mara ", "sprache": "en"})
    dort = planer.personen(neu["id"])
    assert neu["titel"] == "Sommerfest am See" and neu["tage"][0] == "2027-07-02" and neu["tage"][-1] == "2027-07-04"
    assert [p["name"] for p in dort] == ["Mara"] and neu["ich"] == neu["anleger"] == dort[0]["id"]
    assert neu["sprache"] == "en" and dort[0]["sprache"] == "en" and neu["hat_email"] is False
    assert [a["bezeichnung"] for a in planer.arten(neu["id"])] == [texte.text("en", "art." + k) for k, _, _ in STANDARD_ARTEN]
    assert _anzahl(planer)[:3] == (vorher[0] + 1, vorher[1] + 1, vorher[2] + 1)  # eigene, neue Verbindung zu Claude
    assert planer.adressen(neu["id"], neu["ich"])["verbindung"]
    assert planer.person_zu_verbindung(planer.adressen(neu["id"], neu["ich"])["verbindung"]) == (neu["id"], neu["ich"])
    # Ohne Sprache gilt die Vorgabe; mit Adresse ist sie klein geschrieben hinterlegt und „Link verloren?“ findet sie.
    mit = planer.event_anlegen_offen({"titel": "Umzug", "erster_tag": "2027-08-01", "letzter_tag": "2027-08-01",
                                      "name": "Mara", "email": "Mara@Beispiel.EXAMPLE"})
    assert mit["sprache"] == "de" and mit["hat_email"] is True
    assert [e["id"] for e in planer.events_zu_email("mara@beispiel.example")] == [mit["id"]]
    leer = planer.event_anlegen_offen({"titel": "Grillen", "erster_tag": "2027-08-08", "letzter_tag": "2027-08-08",
                                       "name": "Mara", "email": ""})
    assert leer["hat_email"] is False


@pytest.mark.parametrize("falsch, code", [
    ({"titel": "   "}, "titel"),
    ({"titel": None}, "titel"),
    ({"name": ""}, "name"),
    ({"name": None}, "name"),
    ({"name": "M" * 61}, "zu_lang"),
    ({"erster_tag": "2027-07-04", "letzter_tag": "2027-07-02"}, "zeitraum"),
    ({"letzter_tag": "2027-12-31"}, "zeitraum_zu_lang"),
    ({"sprache": "fr"}, "sprache"),
    ({"email": "keine-adresse"}, "email"),
    ({"anleger": 1}, "eingabe"),
    ({"personen": ["Lea"]}, "eingabe"),
])
def test_event_anlegen_offen_schreibt_bei_unsinn_nichts(planer, falsch, code):
    # AC-05/AC-06: GIVEN ungültiger Titel, Name, Zeitraum, Sprache, E-Mail-Adresse oder ein fremdes Feld / WHEN
    # event_anlegen_offen läuft / THEN kommt der vorhandene 400-Code, und es gibt kein neues Event, keine Person, keine
    # Verbindung und keine Arten.
    vorher = _anzahl(planer)
    daten = {"titel": "Sommerfest am See", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-04", "name": "Mara",
             "email": "mara@beispiel.example", "sprache": "de", **falsch}
    with pytest.raises(Fehler, match=code):
        planer.event_anlegen_offen(daten)
    assert _anzahl(planer) == vorher


# ---- Symbol je Event (Issue #60) -----------------------------------------------------------------------------------

def test_alte_datenbank_der_stufe_6_bekommt_das_symbol_ohne_verlust(tmp_path):
    # AC-1: GIVEN eine Datenbank der Stufe 6 mit Events, Personen und Eintrag / WHEN Paula sie öffnet /
    # THEN steht sie auf Stufe 7, alle Events haben kein Symbol, nichts ist verloren.
    import sqlite3
    from paula import speicher

    pfad = str(tmp_path / "stufe6.db")
    db = sqlite3.connect(pfad, isolation_level=None)
    for stufe in range(6):
        db.executescript("BEGIN;" + speicher.SCHEMA[stufe] + f"PRAGMA user_version = {stufe + 1}; COMMIT;")
    db.execute("INSERT INTO events (id, schluessel, titel, erster_tag, letzter_tag, sprache, erstellt)"
               " VALUES (1,'link1','Altes Fest','2026-12-23','2026-12-24','de','')")
    db.execute("INSERT INTO personen (id, event_id, name, sprache, verbindung, kalender) VALUES (2,1,'Ida','de','v1','k1')")
    db.execute("INSERT INTO eintraege (id, event_id, titel, erstellt, geaendert) VALUES (7,1,'Baum besorgen','','')")
    db.close()
    for _ in range(2):
        planer = Planer(pfad)
        assert planer.db.execute("PRAGMA user_version").fetchone()[0] == 8
        assert (planer.event_lesen(1)["titel"], planer.event_lesen(1)["emoji"]) == ("Altes Fest", "")
        assert [p["name"] for p in planer.personen(1)] == ["Ida"]
        assert planer.eintrag_lesen(1, 7)["titel"] == "Baum besorgen"
        planer.schliessen()


def test_symbol_setzen_pruefen_und_zuruecknehmen(fest):
    # AC-2
    planer, event, _ = fest
    eid = event["id"]
    assert planer.event_lesen(eid)["emoji"] == ""
    vorher = planer.stand_nummer(eid)
    planer.symbol_setzen(eid, {"emoji": "🎄"})
    assert planer.event_lesen(eid)["emoji"] == "🎄" and planer.stand_nummer(eid) > vorher
    stand = planer.stand_nummer(eid)
    for falsch in ("abc", "🎄🌻", 7):
        with fehler("emoji"):
            planer.symbol_setzen(eid, {"emoji": falsch})
    with pytest.raises(Fehler):
        planer.symbol_setzen(eid, {"emoji": "🌻", "titel": "Fremd"})
    assert (planer.event_lesen(eid)["emoji"], planer.stand_nummer(eid)) == ("🎄", stand)
    planer.symbol_setzen(eid, {"emoji": ""})
    assert planer.event_lesen(eid)["emoji"] == ""
    assert planer.event_aendern(eid, {"emoji": "🌻"})["emoji"] == "🌻"
    with fehler("emoji"):
        planer.event_aendern(eid, {"emoji": "abc"})


def test_symbol_und_titel_in_einer_transaktion(fest):
    # AC-13: Emoji und Titel zusammen; scheitert etwas, ist weder Titel noch Emoji geschrieben.
    planer, event, wer = fest
    neu = planer.event_anlegen_durch(event["id"], wer["Karl"], {"titel": "Gartenfest", "erster_tag": "2027-07-02",
                                                                "letzter_tag": "2027-07-03", "personen": ["Lea"]})
    karl, lea = [p["id"] for p in planer.personen(neu["id"])]
    stand = planer.stand_nummer(neu["id"])
    for wer_, daten, symbol, code in ((lea, {"titel": "Leas Fest"}, "🌻", "nur_anleger"),
                                      (karl, {"titel": "Sommerfest"}, "abc", "emoji"),
                                      (karl, {"titel": ""}, "🌻", "titel"),
                                      (karl, {"titel": "Sommerfest", "letzter_tag": "2027-06-01"}, "🌻", None)):
        with pytest.raises(Fehler, match=code):
            planer.event_aendern_durch(neu["id"], wer_, daten, symbol)
        e = planer.event_lesen(neu["id"])
        assert (e["titel"], e["emoji"], e["letzter_tag"], planer.stand_nummer(neu["id"])) == (
            "Gartenfest", "", "2027-07-03", stand), daten
    e = planer.event_aendern_durch(neu["id"], karl, {"titel": "Sommerfest"}, "🌻")
    assert (e["titel"], e["emoji"], planer.stand_nummer(neu["id"])) == ("Sommerfest", "🌻", stand + 1)


# ---- Link ersetzen (Issue #84) -----------------------------------------------------------------------------------

def test_link_ersetzen_behaelt_alle_inhalte(fest):
    planer, event, wer = fest
    nr = event["id"]
    planer.event_aendern(nr, {"anleger": wer["Ida"]})
    planer.feld_anlegen(nr, {"bezeichnung": "Kosten", "auf_karte": True})
    eintrag = planer.eintrag_anlegen(nr, {"titel": "Stollen", "tag": "2026-12-24", "unterpunkte": ["Butter"]})
    planer.eintrag_aendern(nr, eintrag["id"], {"erledigt": True})
    vorher, verlauf = planer.stand(nr), planer.verlauf(nr, eintrag["id"])
    neu = planer.link_ersetzen(nr, wer["Ida"])
    nachher = planer.stand(nr)
    assert neu != event["schluessel"] and nachher["event"]["schluessel"] == neu
    assert planer.event_zu_schluessel(neu) == nr
    with fehler("unbekannt"):
        planer.event_zu_schluessel(event["schluessel"])
    assert nachher["stand"] > vorher["stand"]
    assert nachher["event"] == {**vorher["event"], "schluessel": neu}
    for teil in ("personen", "arten", "felder", "eintraege"):
        assert nachher[teil] == vorher[teil], teil
    assert planer.verlauf(nr, eintrag["id"]) == verlauf


# ---- Anmeldung für Claude (#78, Teil A1) ---------------------------------------------------------------------

def test_schema_8_laesst_bestand_unveraendert(planer, tmp_path):
    # AC-1: GIVEN Schema-Stufe 7 mit bestehenden Verbindungen / WHEN die Datenbank auf Stufe 8 migriert / THEN sind
    # die Tabellen oauth_client, anmeldecode, oauth_code, oauth_token da, alle bestehenden Adressen antworten
    # unverändert, und Tokens fallen beim Löschen ihrer Verbindung per CASCADE weg.
    import sqlite3
    from paula import speicher
    from paula.anmeldung import Anmeldung
    from tests.test_anmeldung import Uhr, anmelden, verbindung_von

    pfad = str(tmp_path / "stufe7.db")
    alt = Planer(pfad)
    alt.db.execute("PRAGMA user_version = 7")
    alt.schliessen()
    roh = sqlite3.connect(pfad)  # eine echte Stufe-7-Datei: alle Stufen bis 7, keine danach
    for tabelle in ("oauth_token", "oauth_code", "anmeldecode", "oauth_client"):
        roh.execute(f"DROP TABLE IF EXISTS {tabelle}")
    roh.commit()
    roh.close()
    alt = Planer(pfad)
    event = alt.event_anlegen({"titel": "Fest", "erster_tag": "2027-05-01", "letzter_tag": "2027-05-02", "personen": ["Ida"]})
    ida = alt.personen(event["id"])[0]["id"]
    adressen = alt.adressen(event["id"], ida)
    alt.schliessen()
    for _ in range(2):
        bestand = Planer(pfad)
        for db in (planer.db, bestand.db):
            assert db.execute("PRAGMA user_version").fetchone()[0] == len(speicher.SCHEMA) == 8
            tabellen = {z[0] for z in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            assert {"oauth_client", "anmeldecode", "oauth_code", "oauth_token"} <= tabellen
            for tabelle in ("anmeldecode", "oauth_code", "oauth_token"):
                fremd = {z["from"]: (z["table"], z["on_delete"]) for z in db.execute(f"PRAGMA foreign_key_list({tabelle})")}
                assert fremd.get("verbindung_id") == ("verbindungen", "CASCADE"), tabelle
        assert bestand.adressen(event["id"], ida) == adressen
        assert bestand.person_zu_verbindung(adressen["verbindung"]) == (event["id"], ida)
        bestand.schliessen()
    bestand = Planer(pfad)
    an = Anmeldung(bestand, jetzt=Uhr())
    t = anmelden(an, event["id"], ida)
    v = verbindung_von(bestand, event["id"], ida)
    bestand.db.execute("UPDATE personen SET verbindung_id = NULL WHERE verbindung_id = ?", (v,))
    bestand.db.execute("DELETE FROM verbindungen WHERE id = ?", (v,))
    assert bestand.db.execute("SELECT COUNT(*) FROM oauth_token").fetchone()[0] == 0
    assert an.zugang(t["access_token"]) is None
    bestand.schliessen()


def test_aufnehmen_und_ersetzen_beenden_tokens_der_aufgeloesten(fest):
    # AC-11 (Test 3): GIVEN Tokens an einer Verbindung, die bei event_aufnehmen aufgenommen und dadurch leer wird /
    # WHEN event_aufnehmen läuft / THEN enden ihre Tokens und Codes mit ihr wie ihre Adresse, reichen nie an die
    # Events der aufnehmenden Verbindung, und die Tokens der aufnehmenden bleiben gültig; bei link_ersetzen sind die
    # Tokens der aufgelösten Verbindungen ebenso ungültig. Adress-Verbindungen anderer Events bleiben unberührt.
    from paula.anmeldung import Anmeldung
    from tests.test_anmeldung import Uhr, anmelden, verbindung_von

    planer, event, wer = fest
    planer.event_aendern(event["id"], {"anleger": wer["Ida"]})
    an = Anmeldung(planer, jetzt=Uhr())
    b = planer.event_anlegen({"titel": "Ostern", "erster_tag": "2027-03-26", "letzter_tag": "2027-03-29", "personen": ["Ida"]})
    d = planer.event_anlegen({"titel": "Sommerfest", "erster_tag": "2027-07-03", "letzter_tag": "2027-07-04", "personen": ["Mia"]})
    ida_b, mia = planer.personen(b["id"])[0]["id"], planer.personen(d["id"])[0]["id"]
    hier = anmelden(an, event["id"], wer["Ida"])
    dort = anmelden(an, b["id"], ida_b)
    offen = an.code_erzeugen(b["id"], ida_b)["code"]
    fremd = anmelden(an, d["id"], mia)
    adresse_d = planer.adressen(d["id"], mia)["verbindung"]
    v_hier = verbindung_von(planer, event["id"], wer["Ida"])

    planer.event_aufnehmen(event["id"], wer["Ida"], planer.adressen(b["id"], ida_b)["verbindung"])
    assert an.zugang(dort["access_token"]) is None
    assert an.zugang(hier["access_token"]) == v_hier == verbindung_von(planer, b["id"], ida_b)
    from tests.test_anmeldung import pkce, RUECK
    with pytest.raises(Exception, match="falsch"):
        an.autorisieren(offen, hier["client_id"], RUECK, pkce()[1])
    with pytest.raises(Exception, match="invalid_grant"):
        an.token({"grant_type": "refresh_token", "refresh_token": dort["refresh_token"], "client_id": dort["client_id"]})

    planer.link_ersetzen(event["id"], wer["Ida"])
    assert an.zugang(hier["access_token"]) is None
    with pytest.raises(Exception, match="invalid_grant"):
        an.token({"grant_type": "refresh_token", "refresh_token": hier["refresh_token"], "client_id": hier["client_id"]})
    assert an.zugang(fremd["access_token"]) == verbindung_von(planer, d["id"], mia)
    assert planer.person_zu_verbindung(adresse_d) == (d["id"], mia)
