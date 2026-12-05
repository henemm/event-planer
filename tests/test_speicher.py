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
    assert greta == {"id": greta["id"], "name": "Greta", "sprache": "de", "erinnerung_eintrag": True, "erinnerung_frist": True}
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
