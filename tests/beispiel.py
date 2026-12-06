"""Erfundenes Beispiel-Event für Tests der Oberfläche und zum Vorzeigen: fünf Tage ab einem Starttag."""
from __future__ import annotations

from datetime import date, timedelta

from paula.speicher import Planer


def anlegen(planer: Planer, erster_tag: str = "2026-12-23", titel: str = "Weihnachtstage", sprache: str = "de") -> dict:
    """Legt das Event an; „heute“ ist im Beispiel der zweite Tag. Gibt Event, Personen und Felder zurück."""
    start = date.fromisoformat(erster_tag)
    tag = [(start + timedelta(days=n)).isoformat() for n in range(-4, 5)]  # tag[4] ist der erste Tag
    t1, t2, t3, t4, t5 = tag[4:9]
    event = planer.event_anlegen({"titel": titel, "erster_tag": t1, "letzter_tag": t5, "sprache": sprache,
                                  "personen": ["Ida", "Karl", "Tom", "Lea"]})
    nr = event["id"]
    wer = {p["name"]: p["id"] for p in planer.personen(nr)}
    art = {a["id"]: a for a in planer.arten(nr)}
    programm, essen, einkauf, aufgabe = list(art)
    kosten = planer.feld_anlegen(nr, {"bezeichnung": "Kosten", "auf_karte": True})["id"]
    bringt = planer.feld_anlegen(nr, {"bezeichnung": "Wer bringt mit", "auf_karte": False})["id"]

    def uhr(beginn, dauer):
        return {"art": "uhrzeit", "beginn": beginn, "dauer": dauer}

    def grob(wert):
        return {"art": "tageszeit", "wert": wert}

    def punkte(texte, fertig):
        return [{"text": t, "erledigt": i < fertig} for i, t in enumerate(texte)]

    def neu(titel, tag, zeit, zustaendig, art_nr, **mehr):
        daten = {"titel": titel, "tag": tag, "art": art_nr, **mehr}
        if zustaendig == "alle":
            daten["alle"] = True
        else:
            daten["zustaendig"] = [wer[n] for n in zustaendig]
        if tag is not None:
            daten["zeit"] = zeit
        return planer.eintrag_anlegen(nr, daten)

    neu("Baum besorgen", None, None, ["Karl"], aufgabe, emoji="🎄", erledigt=True, frist=tag[0], zusatz={str(kosten): "45 €"})
    neu("Getränke bestellen", None, None, ["Tom"], einkauf, erledigt=True, frist=tag[2], zusatz={str(kosten): "60 €"})
    neu("Gästezimmer herrichten", None, None, ["Lea"], aufgabe, erledigt=True, frist=tag[3])
    neu("Geschenke einpacken", None, None, ["Ida", "Lea"], aufgabe, frist=t2,
        unterpunkte=punkte(["Oma", "Opa", "Karl", "Tom", "Tante Greta"], 3))
    neu("Tischkarten basteln", None, None, ["Lea"], aufgabe)
    neu("Leihstühle zurückbringen", None, None, ["Tom"], aufgabe, frist=t5, ort="Gemeindehaus")
    neu("Großeinkauf", t1, grob("vormittag"), ["Karl", "Tom"], einkauf, erledigt=True, zusatz={str(kosten): "180 €"},
        unterpunkte=punkte(["Kartoffeln", "Würstchen", "Gans", "Rotkohl", "Butter", "Sahne"], 6))
    neu("Baum aufstellen und schmücken", t1, uhr("16:00", 120), "alle", programm, erledigt=True)
    neu("Plätzchen backen", t1, grob("abend"), ["Ida", "Lea"], essen, erledigt=True)
    neu("Frische Brötchen holen", t2, grob("frueh"), ["Tom"], einkauf, erledigt=True, ort="Bäckerei am Markt")
    neu("Kartoffelsalat vorbereiten", t2, grob("vormittag"), ["Ida"], essen, notiz="Nach Omas Rezept, ohne Mayonnaise.",
        unterpunkte=punkte(["Kartoffeln kochen", "Brühe ansetzen", "Gurken schneiden", "Abschmecken"], 2))
    neu("Spaziergang am See", t2, uhr("14:00", 90), "alle", programm, ort="Treffpunkt am Bootssteg",
        notiz="Thermoskanne mit Punsch mitnehmen.")
    neu("Tisch decken", t2, grob("nachmittag"), ["Lea"], aufgabe)
    neu("Bescherung", t2, uhr("17:30", 60), "alle", programm, emoji="🎁", ort="Wohnzimmer")
    neu("Würstchen und Kartoffelsalat", t2, uhr("19:00", 90), ["Karl"], essen)
    neu("Gans in den Ofen", t3, uhr("10:00", 240), ["Karl"], essen,
        unterpunkte=punkte(["Füllen", "Zunähen", "Alle 30 Minuten begießen"], 1))
    neu("Rotkohl und Klöße", t3, grob("vormittag"), ["Ida"], essen)
    neu("Festessen", t3, uhr("14:00", 120), "alle", programm)
    neu("Spieleabend", t3, grob("abend"), "alle", programm, emoji="🎲", zusatz={str(bringt): "Tom bringt die Spiele mit"})
    neu("Abwasch", t3, grob("irgendwann"), ["Tom", "Lea"], aufgabe)
    neu("Brunch", t4, uhr("10:30", 120), ["Lea"], essen, zusatz={str(kosten): "25 €"})
    neu("Besuch bei Tante Greta", t4, uhr("15:00", 180), "alle", programm, ort="Lindenweg 4",
        zusatz={str(bringt): "Ida bringt Stollen mit"})
    neu("Reste-Essen", t4, grob("abend"), [], essen)
    neu("Aufräumen", t5, grob("vormittag"), "alle", aufgabe,
        unterpunkte=punkte(["Küche", "Wohnzimmer", "Betten abziehen", "Müll rausbringen"], 0))
    neu("Lea zum Bahnhof bringen", t5, uhr("15:00", 60), ["Karl", "Lea"], programm, ort="Hauptbahnhof")
    neu("Leergut wegbringen", t5, grob("irgendwann"), ["Tom"], einkauf)
    return {"event": event, "personen": wer, "heute": t2, "felder": {"kosten": kosten, "bringt": bringt}}
