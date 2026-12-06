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


def stufe5_datei(pfad: str) -> dict:
    """Erfundene Datenbankdatei der Schema-Stufe 5 (Stand vor „Kalender-Arten je Person“), ohne den Planer geschrieben.

    Ein Event mit Ida (Deutsch) und Karl (Englisch), den vier üblichen Arten und Einträgen mit und ohne Art; alle
    Zeitstempel stehen fest. Gibt die Nummern zurück: Event, Personen nach Namen, Arten nach Bezeichnung.
    """
    import sqlite3

    from paula import speicher

    db = sqlite3.connect(pfad, isolation_level=None)
    db.executescript("BEGIN;" + "".join(speicher.SCHEMA[:5]) + "PRAGMA user_version = 5; COMMIT;")
    db.execute("INSERT INTO events (id, schluessel, titel, erster_tag, letzter_tag, sprache, stand, erstellt)"
               " VALUES (1, 'link-erfunden', 'Altes Fest', '2026-12-23', '2026-12-25', 'de', 9, '2026-11-01T08:00:00Z')")
    for nr, name, sprache, farbe in ((2, "Ida", "de", 0), (4, "Karl", "en", 1)):
        db.execute("INSERT INTO verbindungen (id, schluessel, kalender) VALUES (?, ?, ?)", (nr, f"v{nr}", f"alle{nr}"))
        db.execute("INSERT INTO personen (id, event_id, name, sprache, verbindung, kalender, verbindung_id, farbe)"
                   " VALUES (?, 1, ?, ?, ?, ?, ?, ?)", (nr, name, sprache, f"v{nr}", f"k{nr}", nr, farbe))
    arten = {"Programm": 11, "Essen": 12, "Einkauf": 13, "Aufgabe": 14}
    for position, (bezeichnung, emoji, zeigen) in enumerate((("Programm", "🎉", 1), ("Essen", "🍽️", 1), ("Einkauf", "🛒", 0), ("Aufgabe", "📌", 0))):
        db.execute("INSERT INTO arten (id, event_id, bezeichnung, emoji, im_kalender, position) VALUES (?, 1, ?, ?, ?, ?)",
                   (arten[bezeichnung], bezeichnung, emoji, zeigen, position))
    spalten = "id, event_id, titel, tag, zeit_art, beginn, dauer, tageszeit, frist, alle, art_id, emoji, erstellt, geaendert"
    for zeile in ((21, "Bescherung", "2026-12-24", "uhrzeit", "17:00", 90, None, None, 1, 11, "🎁"),
                  (22, "Frühstück", "2026-12-24", "tageszeit", None, None, "frueh", None, 0, 12, ""),
                  (23, "Getränke holen", "2026-12-23", "tageszeit", None, None, "vormittag", None, 0, 13, ""),
                  (24, "Karten schreiben", None, None, None, None, None, "2026-12-23", 0, 14, ""),
                  (25, "Noch ohne Art", "2026-12-25", "tageszeit", None, None, "irgendwann", None, 1, None, "🧩"),
                  (26, "Kirchgang", None, None, None, None, None, "2026-12-24", 0, 11, "")):
        db.execute(f"INSERT INTO eintraege ({spalten}) VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '2026-11-01T08:00:00Z', '2026-11-02T09:00:00Z')", zeile)
    for eintrag, person in ((22, 2), (23, 4), (24, 2), (26, 4)):
        db.execute("INSERT INTO zustaendige VALUES (?, ?)", (eintrag, person))
    db.close()
    return {"nr": 1, "personen": {"Ida": 2, "Karl": 4}, "arten": arten}
