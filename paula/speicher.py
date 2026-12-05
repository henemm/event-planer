"""Datenhaltung in SQLite und alle Handlungen des Planers.

`Planer` ist die eine Stelle, über die gelesen und geschrieben wird: Die Schnittstelle der Web-App und der
Konnektor rufen dieselben Methoden auf („zwei gleichwertige Türen“).
"""
from __future__ import annotations

import secrets
import sqlite3
from datetime import date, datetime, timedelta, timezone

from . import regeln, texte
from .regeln import Fehler

HOECHSTENS_TAGE = 60
# Arten, die ein neues Event mitbringt: Kennung im Textkatalog, Emoji, im Kalender zeigen.
STANDARD_ARTEN = (("programm", "🎉", 1), ("essen", "🍽️", 1), ("einkauf", "🛒", 0), ("aufgabe", "📌", 0))
SCHNELL_ART = "aufgabe"

# Jede Stufe hebt das Schema um eins an (PRAGMA user_version); neue Stufen nur anhängen.
SCHEMA = (
    """
    CREATE TABLE events (
        id INTEGER PRIMARY KEY, schluessel TEXT NOT NULL UNIQUE, titel TEXT NOT NULL,
        erster_tag TEXT NOT NULL, letzter_tag TEXT NOT NULL, sprache TEXT NOT NULL,
        schnell_art INTEGER, stand INTEGER NOT NULL DEFAULT 1, erstellt TEXT NOT NULL);
    CREATE TABLE personen (
        id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
        name TEXT NOT NULL, sprache TEXT NOT NULL, verbindung TEXT NOT NULL UNIQUE, kalender TEXT NOT NULL UNIQUE,
        erinnerung_eintrag INTEGER NOT NULL DEFAULT 1, erinnerung_frist INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE arten (
        id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
        bezeichnung TEXT NOT NULL, emoji TEXT NOT NULL DEFAULT '', im_kalender INTEGER NOT NULL DEFAULT 1,
        position INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE felder (
        id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
        bezeichnung TEXT NOT NULL, auf_karte INTEGER NOT NULL DEFAULT 0, position INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE eintraege (
        id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
        titel TEXT NOT NULL, tag TEXT, zeit_art TEXT, beginn TEXT, dauer INTEGER, tageszeit TEXT, frist TEXT,
        alle INTEGER NOT NULL DEFAULT 0, art_id INTEGER REFERENCES arten(id) ON DELETE SET NULL,
        emoji TEXT NOT NULL DEFAULT '', erledigt INTEGER NOT NULL DEFAULT 0, erledigt_am TEXT,
        ort TEXT NOT NULL DEFAULT '', notiz TEXT NOT NULL DEFAULT '', erstellt TEXT NOT NULL, geaendert TEXT NOT NULL);
    CREATE INDEX eintraege_event ON eintraege(event_id, tag);
    CREATE TABLE zustaendige (
        eintrag_id INTEGER NOT NULL REFERENCES eintraege(id) ON DELETE CASCADE,
        person_id INTEGER NOT NULL REFERENCES personen(id) ON DELETE CASCADE,
        PRIMARY KEY (eintrag_id, person_id));
    CREATE TABLE unterpunkte (
        id INTEGER PRIMARY KEY, eintrag_id INTEGER NOT NULL REFERENCES eintraege(id) ON DELETE CASCADE,
        text TEXT NOT NULL, erledigt INTEGER NOT NULL DEFAULT 0, position INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE feldwerte (
        eintrag_id INTEGER NOT NULL REFERENCES eintraege(id) ON DELETE CASCADE,
        feld_id INTEGER NOT NULL REFERENCES felder(id) ON DELETE CASCADE,
        wert TEXT NOT NULL, PRIMARY KEY (eintrag_id, feld_id));
    """,
)

_EINTRAG_FELDER = {
    "titel", "tag", "zeit", "frist", "zustaendig", "alle", "art", "emoji",
    "erledigt", "ort", "notiz", "unterpunkte", "zusatz",
}


def _jetzt() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _wahr(wert, code: str = "eingabe") -> int:
    if not isinstance(wert, bool):
        raise Fehler(code)
    return int(wert)


def _nur(daten, erlaubt) -> dict:
    """Eingabe muss ein Objekt sein und darf nur bekannte Felder tragen (Tippfehler fallen so auf)."""
    if not isinstance(daten, dict) or set(daten) - set(erlaubt):
        raise Fehler("eingabe")
    return daten


class Planer:
    def __init__(self, pfad: str):
        self.db = sqlite3.connect(pfad, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        if pfad != ":memory:":
            self.db.execute("PRAGMA journal_mode = WAL")
        self._schema()

    def schliessen(self) -> None:
        self.db.close()

    # ---- Grundlagen -------------------------------------------------------------------------------------------

    def _schema(self) -> None:
        stufe = self.db.execute("PRAGMA user_version").fetchone()[0]
        for nummer in range(stufe, len(SCHEMA)):
            self.db.executescript("BEGIN;" + SCHEMA[nummer] + f"PRAGMA user_version = {nummer + 1}; COMMIT;")

    class _Schreiben:
        """Eine Änderung als Ganzes: alles oder nichts, und der Stand des Events zählt eins weiter."""

        def __init__(self, planer: "Planer", event_id: int | None):
            self.planer, self.event_id = planer, event_id

        def __enter__(self):
            self.planer.db.execute("BEGIN IMMEDIATE")
            return self.planer.db

        def __exit__(self, art, wert, spur):
            if art is None:
                if self.event_id is not None:
                    self.planer.db.execute("UPDATE events SET stand = stand + 1 WHERE id = ?", (self.event_id,))
                self.planer.db.execute("COMMIT")
            else:
                self.planer.db.execute("ROLLBACK")
            return False

    def _eins(self, sql: str, *werte):
        zeile = self.db.execute(sql, werte).fetchone()
        if zeile is None:
            raise Fehler("unbekannt")
        return zeile

    def _event(self, event_id: int):
        return self._eins("SELECT * FROM events WHERE id = ?", event_id)

    # ---- Zugang -----------------------------------------------------------------------------------------------

    def event_zu_schluessel(self, schluessel: str) -> int:
        """Der gemeinsame Link eines Events führt zu seiner Nummer."""
        return self._eins("SELECT id FROM events WHERE schluessel = ?", schluessel)["id"]

    def person_zu_verbindung(self, schluessel: str) -> tuple[int, int]:
        """Persönliche Verbindungsadresse (Konnektor): Event und Person."""
        z = self._eins("SELECT event_id, id FROM personen WHERE verbindung = ?", schluessel)
        return z["event_id"], z["id"]

    def person_zu_kalender(self, schluessel: str) -> tuple[int, int]:
        """Persönliche Kalenderadresse: Event und Person."""
        z = self._eins("SELECT event_id, id FROM personen WHERE kalender = ?", schluessel)
        return z["event_id"], z["id"]

    def adressen(self, event_id: int, person_id: int) -> dict:
        """Die geheimen Schlüssel einer Person; daraus baut der Dienst Verbindungs- und Kalenderadresse."""
        z = self._eins("SELECT verbindung, kalender FROM personen WHERE event_id = ? AND id = ?", event_id, person_id)
        return {"verbindung": z["verbindung"], "kalender": z["kalender"]}

    # ---- Events (nur der Betreiber) ---------------------------------------------------------------------------

    @staticmethod
    def _zeitraum(erster, letzter) -> tuple[str, str]:
        erster, letzter = regeln.tag_lesen(erster), regeln.tag_lesen(letzter)
        if letzter < erster:
            raise Fehler("zeitraum")
        if (date.fromisoformat(letzter) - date.fromisoformat(erster)).days >= HOECHSTENS_TAGE:
            raise Fehler("zeitraum_zu_lang", tage=HOECHSTENS_TAGE)
        return erster, letzter

    def event_anlegen(self, daten: dict) -> dict:
        daten = _nur(daten, {"titel", "erster_tag", "letzter_tag", "personen", "sprache"})
        titel = regeln.text_lesen(daten.get("titel"), 120, "titel", pflicht=True)
        erster, letzter = self._zeitraum(daten.get("erster_tag"), daten.get("letzter_tag"))
        sprache = daten.get("sprache", texte.VORGABE)
        if sprache not in regeln.SPRACHEN:
            raise Fehler("sprache")
        namen = daten.get("personen", [])
        if not isinstance(namen, list):
            raise Fehler("eingabe")
        with self._Schreiben(self, None) as db:
            event_id = db.execute(
                "INSERT INTO events (schluessel, titel, erster_tag, letzter_tag, sprache, erstellt) VALUES (?,?,?,?,?,?)",
                (secrets.token_urlsafe(16), titel, erster, letzter, sprache, _jetzt()),
            ).lastrowid
            for position, (kennung, emoji, im_kalender) in enumerate(STANDARD_ARTEN):
                art_id = db.execute(
                    "INSERT INTO arten (event_id, bezeichnung, emoji, im_kalender, position) VALUES (?,?,?,?,?)",
                    (event_id, texte.text(sprache, "art." + kennung), emoji, im_kalender, position),
                ).lastrowid
                if kennung == SCHNELL_ART:
                    db.execute("UPDATE events SET schnell_art = ? WHERE id = ?", (art_id, event_id))
            for name in namen:
                self._person_einfuegen(db, event_id, name, sprache)
        return self.event_lesen(event_id)

    def event_lesen(self, event_id: int) -> dict:
        z = self._event(event_id)
        erster, letzter = date.fromisoformat(z["erster_tag"]), date.fromisoformat(z["letzter_tag"])
        return {
            "id": z["id"], "schluessel": z["schluessel"], "titel": z["titel"],
            "erster_tag": z["erster_tag"], "letzter_tag": z["letzter_tag"],
            "tage": [(erster + timedelta(days=n)).isoformat() for n in range((letzter - erster).days + 1)],
            "sprache": z["sprache"], "schnell_art": z["schnell_art"],
        }

    def events(self) -> list[dict]:
        return [self.event_lesen(z["id"]) for z in self.db.execute("SELECT id FROM events ORDER BY erster_tag, id")]

    def event_aendern(self, event_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"titel", "erster_tag", "letzter_tag"})
        alt = self._event(event_id)
        titel = regeln.text_lesen(daten.get("titel", alt["titel"]), 120, "titel", pflicht=True)
        erster, letzter = self._zeitraum(daten.get("erster_tag", alt["erster_tag"]), daten.get("letzter_tag", alt["letzter_tag"]))
        with self._Schreiben(self, event_id) as db:
            draussen = db.execute(
                "SELECT 1 FROM eintraege WHERE event_id = ? AND (tag < ? OR tag > ? OR frist > ?) LIMIT 1",
                (event_id, erster, letzter, letzter),
            ).fetchone()
            if draussen:
                raise Fehler("eintraege_ausserhalb")
            db.execute("UPDATE events SET titel = ?, erster_tag = ?, letzter_tag = ? WHERE id = ?", (titel, erster, letzter, event_id))
        return self.event_lesen(event_id)

    def schnell_art_setzen(self, event_id: int, daten: dict) -> dict:
        """Legt fest, welche Art die Schnelleingabe vergibt (oder keine); das dürfen alle im Event."""
        art_id = _nur(daten, {"schnell_art"}).get("schnell_art")
        if art_id is not None:
            if not isinstance(art_id, int) or isinstance(art_id, bool):
                raise Fehler("eingabe")
            try:
                self.art_lesen(event_id, art_id)
            except Fehler:
                raise Fehler("art_unbekannt") from None
        with self._Schreiben(self, event_id) as db:
            db.execute("UPDATE events SET schnell_art = ? WHERE id = ?", (art_id, event_id))
        return self.event_lesen(event_id)

    def event_loeschen(self, event_id: int) -> None:
        self._event(event_id)
        with self._Schreiben(self, None) as db:
            db.execute("DELETE FROM events WHERE id = ?", (event_id,))

    # ---- Lesen ------------------------------------------------------------------------------------------------

    def stand_nummer(self, event_id: int) -> int:
        return self._event(event_id)["stand"]

    def stand(self, event_id: int) -> dict:
        """Der ganze Plan eines Events, fertig geordnet; `stand` zählt mit jeder Änderung weiter."""
        return {
            "event": self.event_lesen(event_id),
            "stand": self.stand_nummer(event_id),
            "personen": self.personen(event_id),
            "arten": self.arten(event_id),
            "felder": self.felder(event_id),
            "eintraege": self.eintraege(event_id),
        }

    # ---- Personen ---------------------------------------------------------------------------------------------

    def _name_frei(self, db, event_id: int, name: str, ausser: int | None = None) -> None:
        for z in db.execute("SELECT id, name FROM personen WHERE event_id = ?", (event_id,)):
            if z["id"] != ausser and z["name"].casefold() == name.casefold():
                raise Fehler("name_vergeben")

    def _person_einfuegen(self, db, event_id: int, name, sprache: str) -> int:
        name = regeln.text_lesen(name, 60, "name", pflicht=True)
        self._name_frei(db, event_id, name)
        return db.execute(
            "INSERT INTO personen (event_id, name, sprache, verbindung, kalender) VALUES (?,?,?,?,?)",
            (event_id, name, sprache, secrets.token_urlsafe(24), secrets.token_urlsafe(24)),
        ).lastrowid

    @staticmethod
    def _person_aus(z) -> dict:
        return {
            "id": z["id"], "name": z["name"], "sprache": z["sprache"],
            "erinnerung_eintrag": bool(z["erinnerung_eintrag"]), "erinnerung_frist": bool(z["erinnerung_frist"]),
        }

    def personen(self, event_id: int) -> list[dict]:
        return [self._person_aus(z) for z in self.db.execute("SELECT * FROM personen WHERE event_id = ? ORDER BY id", (event_id,))]

    def person_lesen(self, event_id: int, person_id: int) -> dict:
        return self._person_aus(self._eins("SELECT * FROM personen WHERE event_id = ? AND id = ?", event_id, person_id))

    def person_anlegen(self, event_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"name", "sprache"})
        sprache = daten.get("sprache", self._event(event_id)["sprache"])
        if sprache not in regeln.SPRACHEN:
            raise Fehler("sprache")
        with self._Schreiben(self, event_id) as db:
            person_id = self._person_einfuegen(db, event_id, daten.get("name"), sprache)
        return self.person_lesen(event_id, person_id)

    def person_aendern(self, event_id: int, person_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"name", "sprache", "erinnerung_eintrag", "erinnerung_frist"})
        self.person_lesen(event_id, person_id)
        with self._Schreiben(self, event_id) as db:
            if "name" in daten:
                name = regeln.text_lesen(daten["name"], 60, "name", pflicht=True)
                self._name_frei(db, event_id, name, ausser=person_id)
                db.execute("UPDATE personen SET name = ? WHERE id = ?", (name, person_id))
            if "sprache" in daten:
                if daten["sprache"] not in regeln.SPRACHEN:
                    raise Fehler("sprache")
                db.execute("UPDATE personen SET sprache = ? WHERE id = ?", (daten["sprache"], person_id))
            for feld in ("erinnerung_eintrag", "erinnerung_frist"):
                if feld in daten:
                    db.execute(f"UPDATE personen SET {feld} = ? WHERE id = ?", (_wahr(daten[feld]), person_id))
        return self.person_lesen(event_id, person_id)

    def person_entfernen(self, event_id: int, person_id: int) -> None:
        """Nimmt die Person aus dem Event; ihre Einträge bleiben, nur die Zuständigkeit entfällt."""
        self.person_lesen(event_id, person_id)
        with self._Schreiben(self, event_id) as db:
            db.execute("DELETE FROM personen WHERE id = ?", (person_id,))

    # ---- Arten und Zusatzfelder -------------------------------------------------------------------------------

    def _liste(self, tabelle: str, event_id: int, aus) -> list[dict]:
        return [aus(z) for z in self.db.execute(f"SELECT * FROM {tabelle} WHERE event_id = ? ORDER BY position, id", (event_id,))]

    def _bezeichnung(self, db, tabelle: str, event_id: int, wert, ausser: int | None = None) -> str:
        wert = regeln.text_lesen(wert, 40, "bezeichnung", pflicht=True)
        for z in db.execute(f"SELECT id, bezeichnung FROM {tabelle} WHERE event_id = ?", (event_id,)):
            if z["id"] != ausser and z["bezeichnung"].casefold() == wert.casefold():
                raise Fehler("bezeichnung_vergeben")
        return wert

    def _naechste_position(self, db, tabelle: str, event_id: int) -> int:
        return db.execute(f"SELECT COALESCE(MAX(position), -1) + 1 FROM {tabelle} WHERE event_id = ?", (event_id,)).fetchone()[0]

    @staticmethod
    def _art_aus(z) -> dict:
        return {"id": z["id"], "bezeichnung": z["bezeichnung"], "emoji": z["emoji"], "im_kalender": bool(z["im_kalender"])}

    def arten(self, event_id: int) -> list[dict]:
        return self._liste("arten", event_id, self._art_aus)

    def art_lesen(self, event_id: int, art_id: int) -> dict:
        return self._art_aus(self._eins("SELECT * FROM arten WHERE event_id = ? AND id = ?", event_id, art_id))

    def art_anlegen(self, event_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"bezeichnung", "emoji", "im_kalender"})
        self._event(event_id)
        with self._Schreiben(self, event_id) as db:
            art_id = db.execute(
                "INSERT INTO arten (event_id, bezeichnung, emoji, im_kalender, position) VALUES (?,?,?,?,?)",
                (
                    event_id, self._bezeichnung(db, "arten", event_id, daten.get("bezeichnung")),
                    regeln.text_lesen(daten.get("emoji"), 16, "eingabe"), _wahr(daten.get("im_kalender", True)),
                    self._naechste_position(db, "arten", event_id),
                ),
            ).lastrowid
        return self.art_lesen(event_id, art_id)

    def art_aendern(self, event_id: int, art_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"bezeichnung", "emoji", "im_kalender"})
        self.art_lesen(event_id, art_id)
        with self._Schreiben(self, event_id) as db:
            if "bezeichnung" in daten:
                db.execute("UPDATE arten SET bezeichnung = ? WHERE id = ?", (self._bezeichnung(db, "arten", event_id, daten["bezeichnung"], art_id), art_id))
            if "emoji" in daten:
                db.execute("UPDATE arten SET emoji = ? WHERE id = ?", (regeln.text_lesen(daten["emoji"], 16, "eingabe"), art_id))
            if "im_kalender" in daten:
                db.execute("UPDATE arten SET im_kalender = ? WHERE id = ?", (_wahr(daten["im_kalender"]), art_id))
        return self.art_lesen(event_id, art_id)

    def art_loeschen(self, event_id: int, art_id: int) -> None:
        """Löscht die Art; ihre Einträge bleiben und haben dann keine Art mehr."""
        self.art_lesen(event_id, art_id)
        with self._Schreiben(self, event_id) as db:
            db.execute("UPDATE events SET schnell_art = NULL WHERE id = ? AND schnell_art = ?", (event_id, art_id))
            db.execute("DELETE FROM arten WHERE id = ?", (art_id,))

    @staticmethod
    def _feld_aus(z) -> dict:
        return {"id": z["id"], "bezeichnung": z["bezeichnung"], "auf_karte": bool(z["auf_karte"])}

    def felder(self, event_id: int) -> list[dict]:
        return self._liste("felder", event_id, self._feld_aus)

    def feld_lesen(self, event_id: int, feld_id: int) -> dict:
        return self._feld_aus(self._eins("SELECT * FROM felder WHERE event_id = ? AND id = ?", event_id, feld_id))

    def feld_anlegen(self, event_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"bezeichnung", "auf_karte"})
        self._event(event_id)
        with self._Schreiben(self, event_id) as db:
            feld_id = db.execute(
                "INSERT INTO felder (event_id, bezeichnung, auf_karte, position) VALUES (?,?,?,?)",
                (
                    event_id, self._bezeichnung(db, "felder", event_id, daten.get("bezeichnung")),
                    _wahr(daten.get("auf_karte", False)), self._naechste_position(db, "felder", event_id),
                ),
            ).lastrowid
        return self.feld_lesen(event_id, feld_id)

    def feld_aendern(self, event_id: int, feld_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"bezeichnung", "auf_karte"})
        self.feld_lesen(event_id, feld_id)
        with self._Schreiben(self, event_id) as db:
            if "bezeichnung" in daten:
                db.execute("UPDATE felder SET bezeichnung = ? WHERE id = ?", (self._bezeichnung(db, "felder", event_id, daten["bezeichnung"], feld_id), feld_id))
            if "auf_karte" in daten:
                db.execute("UPDATE felder SET auf_karte = ? WHERE id = ?", (_wahr(daten["auf_karte"]), feld_id))
        return self.feld_lesen(event_id, feld_id)

    def feld_loeschen(self, event_id: int, feld_id: int) -> None:
        """Löscht das Zusatzfeld samt seinen Werten in allen Einträgen."""
        self.feld_lesen(event_id, feld_id)
        with self._Schreiben(self, event_id) as db:
            db.execute("DELETE FROM felder WHERE id = ?", (feld_id,))

    # ---- Einträge ---------------------------------------------------------------------------------------------

    def _eintraege_aus(self, zeilen) -> list[dict]:
        zeilen = list(zeilen)
        if not zeilen:
            return []
        marken = ",".join("?" * len(zeilen))
        nummern = [z["id"] for z in zeilen]
        wer, punkte, werte = {}, {}, {}
        for z in self.db.execute(f"SELECT * FROM zustaendige WHERE eintrag_id IN ({marken}) ORDER BY person_id", nummern):
            wer.setdefault(z["eintrag_id"], []).append(z["person_id"])
        for z in self.db.execute(f"SELECT * FROM unterpunkte WHERE eintrag_id IN ({marken}) ORDER BY position, id", nummern):
            punkte.setdefault(z["eintrag_id"], []).append({"id": z["id"], "text": z["text"], "erledigt": bool(z["erledigt"])})
        for z in self.db.execute(f"SELECT * FROM feldwerte WHERE eintrag_id IN ({marken})", nummern):
            werte.setdefault(z["eintrag_id"], {})[str(z["feld_id"])] = z["wert"]
        ergebnis = []
        for z in zeilen:
            if z["tag"] is None:
                zeit = None
            elif z["zeit_art"] == "uhrzeit":
                zeit = {"art": "uhrzeit", "beginn": z["beginn"], "dauer": z["dauer"]}
            else:
                zeit = {"art": "tageszeit", "wert": z["tageszeit"]}
            ergebnis.append({
                "id": z["id"], "titel": z["titel"], "tag": z["tag"], "zeit": zeit, "gruppe": regeln.gruppe(zeit),
                "frist": z["frist"], "zustaendig": wer.get(z["id"], []), "alle": bool(z["alle"]), "art": z["art_id"],
                "emoji": z["emoji"], "erledigt": bool(z["erledigt"]), "erledigt_am": z["erledigt_am"],
                "ort": z["ort"], "notiz": z["notiz"], "unterpunkte": punkte.get(z["id"], []),
                "zusatz": werte.get(z["id"], {}), "geaendert": z["geaendert"],
            })
        ergebnis.sort(key=lambda e: (e["tag"] or "", regeln.ordnung(e)))
        return ergebnis

    def eintraege(self, event_id: int) -> list[dict]:
        """Alle Einträge: zuerst „Möglichst bald“ (nach Frist), dann Tag für Tag im Ablauf des Tages."""
        return self._eintraege_aus(self.db.execute("SELECT * FROM eintraege WHERE event_id = ?", (event_id,)))

    def eintrag_lesen(self, event_id: int, eintrag_id: int) -> dict:
        return self._eintraege_aus([self._eins("SELECT * FROM eintraege WHERE event_id = ? AND id = ?", event_id, eintrag_id)])[0]

    def _eintrag_pruefen(self, event_id: int, daten: dict, bisher: dict | None) -> dict:
        """Eingabe (auch nur einzelne Felder) auf den bisherigen Eintrag legen, prüfen und in Form bringen."""
        daten = _nur(daten, _EINTRAG_FELDER)
        event = self._event(event_id)
        e = dict(bisher) if bisher else {
            "titel": "", "tag": None, "zeit": None, "frist": None, "zustaendig": [], "alle": False, "art": None,
            "emoji": "", "erledigt": False, "ort": "", "notiz": "", "unterpunkte": [], "zusatz": {},
        }
        e["titel"] = regeln.text_lesen(daten.get("titel", e["titel"]), 200, "titel", pflicht=True)
        for feld, laenge in (("emoji", 16), ("ort", 200), ("notiz", 4000)):
            if feld in daten:
                e[feld] = regeln.text_lesen(daten[feld], laenge, "eingabe")
        for feld in ("alle", "erledigt"):
            if feld in daten:
                e[feld] = bool(_wahr(daten[feld]))

        if "tag" in daten:
            e["tag"] = None if daten["tag"] is None else regeln.tag_lesen(daten["tag"])
        if e["tag"] is not None and not event["erster_tag"] <= e["tag"] <= event["letzter_tag"]:
            raise Fehler("tag_ausserhalb")
        if e["tag"] is None:
            # „Möglichst bald“ kennt keine Tageszeit, dafür auf Wunsch eine Frist.
            e["zeit"] = None
            if "frist" in daten:
                e["frist"] = None if daten["frist"] is None else regeln.tag_lesen(daten["frist"])
            if e["frist"] is not None and e["frist"] > event["letzter_tag"]:
                raise Fehler("frist_zu_spaet")
        else:
            # Ein Eintrag an einem Tag hat keine Frist; ohne Zeitangabe gilt „irgendwann“.
            e["frist"] = None
            e["zeit"] = regeln.zeit_lesen(daten["zeit"] if "zeit" in daten else e["zeit"])

        if "zustaendig" in daten:
            wer = daten["zustaendig"]
            if not isinstance(wer, list) or any(isinstance(p, bool) or not isinstance(p, int) for p in wer):
                raise Fehler("eingabe")
            bekannt = {z["id"] for z in self.db.execute("SELECT id FROM personen WHERE event_id = ?", (event_id,))}
            if set(wer) - bekannt:
                raise Fehler("person_unbekannt")
            e["zustaendig"] = sorted(set(wer))
        if "art" in daten:
            if daten["art"] is not None and (isinstance(daten["art"], bool) or not isinstance(daten["art"], int)):
                raise Fehler("art_unbekannt")
            if daten["art"] is not None and not self.db.execute("SELECT 1 FROM arten WHERE event_id = ? AND id = ?", (event_id, daten["art"])).fetchone():
                raise Fehler("art_unbekannt")
            e["art"] = daten["art"]
        if "zusatz" in daten:
            if not isinstance(daten["zusatz"], dict):
                raise Fehler("eingabe")
            bekannt = {str(z["id"]) for z in self.db.execute("SELECT id FROM felder WHERE event_id = ?", (event_id,))}
            if set(daten["zusatz"]) - bekannt:
                raise Fehler("feld_unbekannt")
            # Nur genannte Felder ändern sich; ein leerer Wert leert das Feld.
            zusatz = {**e["zusatz"], **{k: regeln.text_lesen(v, 200, "eingabe") for k, v in daten["zusatz"].items()}}
            e["zusatz"] = {k: v for k, v in zusatz.items() if v}
        if "unterpunkte" in daten:
            e["unterpunkte"] = self._unterpunkte_lesen(daten["unterpunkte"], e["unterpunkte"])
        return e

    @staticmethod
    def _unterpunkte_lesen(liste, bisher: list[dict]) -> list[dict]:
        """Die neue Liste ersetzt die alte; Punkte mit bekannter Nummer behalten sie, fehlende entfallen."""
        if not isinstance(liste, list) or len(liste) > 100:
            raise Fehler("unterpunkte")
        alt = {p["id"]: p for p in bisher}
        neu = []
        for punkt in liste:
            if isinstance(punkt, str):
                punkt = {"text": punkt}
            if not isinstance(punkt, dict) or set(punkt) - {"id", "text", "erledigt"}:
                raise Fehler("unterpunkte")
            vorher = alt.get(punkt.get("id"), {})
            text = regeln.text_lesen(punkt.get("text", vorher.get("text")), 200, "unterpunkte", pflicht=True)
            erledigt = punkt.get("erledigt", vorher.get("erledigt", False))
            neu.append({"id": vorher.get("id"), "text": text, "erledigt": bool(_wahr(erledigt, "unterpunkte"))})
        return neu

    def _eintrag_schreiben(self, db, event_id: int, eintrag_id: int | None, e: dict, bisher: dict | None) -> int:
        jetzt = _jetzt()
        zeit = e["zeit"] or {}
        erledigt_am = None
        if e["erledigt"]:
            erledigt_am = bisher["erledigt_am"] if bisher and bisher["erledigt"] else jetzt
        werte = (
            e["titel"], e["tag"], zeit.get("art"), zeit.get("beginn"), zeit.get("dauer"), zeit.get("wert"), e["frist"],
            int(e["alle"]), e["art"], e["emoji"], int(e["erledigt"]), erledigt_am, e["ort"], e["notiz"], jetzt,
        )
        if eintrag_id is None:
            eintrag_id = db.execute(
                "INSERT INTO eintraege (titel, tag, zeit_art, beginn, dauer, tageszeit, frist, alle, art_id, emoji,"
                " erledigt, erledigt_am, ort, notiz, geaendert, erstellt, event_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                werte + (jetzt, event_id),
            ).lastrowid
        else:
            db.execute(
                "UPDATE eintraege SET titel=?, tag=?, zeit_art=?, beginn=?, dauer=?, tageszeit=?, frist=?, alle=?, art_id=?,"
                " emoji=?, erledigt=?, erledigt_am=?, ort=?, notiz=?, geaendert=? WHERE id=?",
                werte + (eintrag_id,),
            )
            db.execute("DELETE FROM zustaendige WHERE eintrag_id = ?", (eintrag_id,))
            db.execute("DELETE FROM feldwerte WHERE eintrag_id = ?", (eintrag_id,))
        db.executemany("INSERT INTO zustaendige VALUES (?,?)", [(eintrag_id, p) for p in e["zustaendig"]])
        db.executemany("INSERT INTO feldwerte VALUES (?,?,?)", [(eintrag_id, int(k), v) for k, v in e["zusatz"].items()])
        behalten = [p["id"] for p in e["unterpunkte"] if p["id"] is not None]
        db.execute(
            f"DELETE FROM unterpunkte WHERE eintrag_id = ? AND id NOT IN ({','.join('?' * len(behalten))})",
            [eintrag_id, *behalten],
        )
        for position, p in enumerate(e["unterpunkte"]):
            if p["id"] is None:
                db.execute("INSERT INTO unterpunkte (eintrag_id, text, erledigt, position) VALUES (?,?,?,?)", (eintrag_id, p["text"], int(p["erledigt"]), position))
            else:
                db.execute("UPDATE unterpunkte SET text = ?, erledigt = ?, position = ? WHERE id = ?", (p["text"], int(p["erledigt"]), position, p["id"]))
        return eintrag_id

    def eintrag_anlegen(self, event_id: int, daten: dict) -> dict:
        with self._Schreiben(self, event_id) as db:
            e = self._eintrag_pruefen(event_id, daten, None)
            eintrag_id = self._eintrag_schreiben(db, event_id, None, e, None)
        return self.eintrag_lesen(event_id, eintrag_id)

    def eintrag_aendern(self, event_id: int, eintrag_id: int, daten: dict) -> dict:
        """Ändert nur die genannten Felder; so sind Abhaken ({"erledigt": true}) und Verschieben ({"tag": …}) je ein Aufruf."""
        with self._Schreiben(self, event_id) as db:
            bisher = self.eintrag_lesen(event_id, eintrag_id)
            e = self._eintrag_pruefen(event_id, daten, bisher)
            self._eintrag_schreiben(db, event_id, eintrag_id, e, bisher)
        return self.eintrag_lesen(event_id, eintrag_id)

    def eintrag_loeschen(self, event_id: int, eintrag_id: int) -> None:
        self.eintrag_lesen(event_id, eintrag_id)
        with self._Schreiben(self, event_id) as db:
            db.execute("DELETE FROM eintraege WHERE id = ?", (eintrag_id,))

    def schnelleingabe(self, event_id: int, daten: dict, wer: int | None = None) -> dict:
        """Titel tippen und bestätigen: Art Aufgabe, zuständig die eigene Person, „15:00 Kaffee“ übernimmt die Uhrzeit."""
        daten = _nur(daten, {"tag", "text"})
        titel, zeit = regeln.schnelleingabe(daten.get("text") if isinstance(daten.get("text"), str) else "")
        eintrag = {"titel": titel, "tag": daten.get("tag"), "art": self._event(event_id)["schnell_art"]}
        if eintrag["tag"] is not None:
            eintrag["zeit"] = zeit
        if wer is not None:
            eintrag["zustaendig"] = [wer]
        return self.eintrag_anlegen(event_id, eintrag)

    def unterpunkt_setzen(self, event_id: int, eintrag_id: int, punkt_id: int, daten: dict) -> dict:
        """Einen Unterpunkt abhaken oder wieder öffnen."""
        daten = _nur(daten, {"erledigt"})
        self.eintrag_lesen(event_id, eintrag_id)
        self._eins("SELECT 1 FROM unterpunkte WHERE eintrag_id = ? AND id = ?", eintrag_id, punkt_id)
        with self._Schreiben(self, event_id) as db:
            db.execute("UPDATE unterpunkte SET erledigt = ? WHERE id = ?", (_wahr(daten.get("erledigt")), punkt_id))
            db.execute("UPDATE eintraege SET geaendert = ? WHERE id = ?", (_jetzt(), eintrag_id))
        return self.eintrag_lesen(event_id, eintrag_id)
