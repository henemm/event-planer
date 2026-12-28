"""Datenhaltung in SQLite und alle Handlungen des Planers.

`Planer` ist die eine Stelle, über die gelesen und geschrieben wird: Die Schnittstelle der Web-App und der
Konnektor rufen dieselben Methoden auf („zwei gleichwertige Türen“).
"""
from __future__ import annotations

import json
import re
import secrets
import sqlite3
from datetime import date, datetime, timedelta, timezone

from . import push, regeln, texte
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
    # Stufe 2 (Events für alle): Anleger je Event; die Verbindung zu Claude als eigenes Ding, an dem die Einträge
    # einer Person in mehreren Events hängen; der geheime Schlüssel der Adresse gehört jetzt der Verbindung. Bisherige
    # Personen bekommen je eine eigene Verbindung mit ihrem bisherigen Schlüssel (ihre Adressen gelten weiter);
    # die Spalte personen.verbindung ist seitdem unbenutzt. Bisherige Events haben keinen Anleger (Betreiber).
    """
    CREATE TABLE verbindungen (id INTEGER PRIMARY KEY, schluessel TEXT NOT NULL UNIQUE);
    ALTER TABLE personen ADD COLUMN verbindung_id INTEGER REFERENCES verbindungen(id);
    INSERT INTO verbindungen (id, schluessel) SELECT id, verbindung FROM personen;
    UPDATE personen SET verbindung_id = id;
    CREATE INDEX personen_verbindung ON personen(verbindung_id);
    ALTER TABLE events ADD COLUMN anleger INTEGER REFERENCES personen(id) ON DELETE SET NULL;
    ALTER TABLE events ADD COLUMN anleger_email TEXT NOT NULL DEFAULT '';
    """,
    # Stufe 3 (Kalender-Abo für alle eigenen Events): eigener geheimer Schlüssel je Verbindung, getrennt von dem der
    # Verbindungsadresse, damit eine Kalender-App nie den Zugang zum Konnektor in die Hand bekommt.
    """
    ALTER TABLE verbindungen ADD COLUMN kalender TEXT;
    UPDATE verbindungen SET kalender = lower(hex(randomblob(24)));
    CREATE UNIQUE INDEX verbindungen_kalender ON verbindungen(kalender);
    """,
    # Stufe 4 (Erinnerungen): Geräte, die Mitteilungen für eine Person bekommen (Abo beim Push-Dienst des Browsers,
    # dazu die Zeitzone des Geräts, weil ein Event keine kennt), und was welchem Gerät schon gemeldet wurde.
    """
    CREATE TABLE geraete (
        id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL REFERENCES personen(id) ON DELETE CASCADE,
        endpunkt TEXT NOT NULL, p256dh TEXT NOT NULL, auth TEXT NOT NULL, zeitzone TEXT NOT NULL,
        angelegt TEXT NOT NULL, UNIQUE (endpunkt, person_id));
    CREATE TABLE erinnert (
        geraet_id INTEGER NOT NULL REFERENCES geraete(id) ON DELETE CASCADE,
        marke TEXT NOT NULL, am TEXT NOT NULL, PRIMARY KEY (geraet_id, marke));
    """,
    # Stufe 5 (Personen-Kreise und Änderungsverlauf): feste Farbe (0 bis 7) und freiwilliges Emoji je Person; bisherige
    # Personen bekommen ihre Farbe nach der Reihenfolge ihrer Anlage im Event. Dazu je Eintrag, wer ihn wann und über
    # welchen Weg (App oder Claude) wie geändert hat; der Name steht als Text dabei, damit er die Person überdauert.
    """
    ALTER TABLE personen ADD COLUMN farbe INTEGER NOT NULL DEFAULT 0;
    ALTER TABLE personen ADD COLUMN emoji TEXT NOT NULL DEFAULT '';
    UPDATE personen SET farbe = (SELECT COUNT(*) FROM personen q WHERE q.event_id = personen.event_id AND q.id < personen.id) % 8;
    CREATE TABLE aenderungen (
        id INTEGER PRIMARY KEY, eintrag_id INTEGER NOT NULL REFERENCES eintraege(id) ON DELETE CASCADE,
        person_id INTEGER REFERENCES personen(id) ON DELETE SET NULL, name TEXT, quelle TEXT NOT NULL,
        am TEXT NOT NULL, art TEXT NOT NULL, angaben TEXT NOT NULL DEFAULT '[]');
    CREATE INDEX aenderungen_eintrag ON aenderungen(eintrag_id, id);
    """,
    # Stufe 6 (Kalender-Arten je Person): Welche Arten im Kalender-Abo einer Person erscheinen. Gespeichert wird nur,
    # wo sie von der Vorgabe des Events (arten.im_kalender) abweicht; ohne Zeile folgt sie der Vorgabe. Dazu je Person,
    # ob Einträge ohne Art erscheinen (Vorgabe: nein). Der Bestand bekommt keine Zeilen: Alle Abos bleiben, wie sie sind.
    """
    CREATE TABLE kalender_wahl (
        person_id INTEGER NOT NULL REFERENCES personen(id) ON DELETE CASCADE,
        art_id INTEGER NOT NULL REFERENCES arten(id) ON DELETE CASCADE,
        zeigen INTEGER NOT NULL, PRIMARY KEY (person_id, art_id));
    ALTER TABLE personen ADD COLUMN kalender_ohne_art INTEGER NOT NULL DEFAULT 0;
    """,
    # Stufe 7 (Symbol je Event, #60): ein Emoji als Symbol des Events; leer heißt Paula-Haken. Gespeichert wird nur das
    # Emoji, kein Bild. Der Bestand bekommt '' und sieht aus wie bisher.
    """
    ALTER TABLE events ADD COLUMN emoji TEXT NOT NULL DEFAULT '';
    """,
    # Stufe 8 (Anmeldung für Claude, #78, am 28.12.2026 verworfen): Die Tabellen bleiben ungenutzt stehen, weil Stufen
    # nur angehängt werden und eine Datenbank sie schon haben kann; nichts liest oder schreibt sie.
    """
    CREATE TABLE oauth_client (
        id TEXT PRIMARY KEY, name TEXT NOT NULL DEFAULT '', rueck TEXT NOT NULL, angelegt REAL NOT NULL,
        hat_token INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE anmeldecode (
        hash TEXT PRIMARY KEY,
        verbindung_id INTEGER NOT NULL UNIQUE REFERENCES verbindungen(id) ON DELETE CASCADE, ablauf REAL NOT NULL);
    CREATE TABLE oauth_code (
        hash TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES oauth_client(id) ON DELETE CASCADE,
        verbindung_id INTEGER NOT NULL REFERENCES verbindungen(id) ON DELETE CASCADE,
        rueck TEXT NOT NULL, challenge TEXT NOT NULL, ablauf REAL NOT NULL, benutzt INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE oauth_token (
        hash TEXT PRIMARY KEY, art TEXT NOT NULL, familie TEXT NOT NULL,
        client_id TEXT NOT NULL REFERENCES oauth_client(id) ON DELETE CASCADE,
        verbindung_id INTEGER NOT NULL REFERENCES verbindungen(id) ON DELETE CASCADE, ablauf REAL NOT NULL,
        benutzt INTEGER NOT NULL DEFAULT 0, widerrufen INTEGER NOT NULL DEFAULT 0, seit REAL NOT NULL);
    CREATE INDEX oauth_code_verbindung ON oauth_code(verbindung_id);
    CREATE INDEX oauth_token_verbindung ON oauth_token(verbindung_id);
    CREATE INDEX oauth_token_familie ON oauth_token(familie);
    """,
    # Stufe 9 (Fehler und Hänger vom Gerät, #81): technische Ereignisse ohne Inhalte, 60 Tage ab Empfang (geraetelog.py).
    """
    CREATE TABLE geraetelog (
        geraet TEXT NOT NULL, seq INTEGER NOT NULL, am INTEGER NOT NULL, art TEXT NOT NULL, daten TEXT,
        empfangen INTEGER NOT NULL, PRIMARY KEY (geraet, seq));
    CREATE INDEX geraetelog_empfangen ON geraetelog(empfangen);
    """,
)

FARBEN = 8  # Anzahl der Farben für Personen-Kreise (Klassen .f0 bis .f7 in app.css)
VERLAUF_HOECHSTENS = 50  # so viele Änderungen behält ein Eintrag höchstens, „angelegt“ eingeschlossen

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


_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _email(wert) -> str:
    """Freiwillige E-Mail-Adresse des Anlegers (leer: keine); klein geschrieben, damit sie sich wiederfindet."""
    wert = regeln.text_lesen(wert, 254, "email").lower()
    if wert and not _EMAIL.match(wert):
        raise Fehler("email")
    return wert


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
        """Verbindungsadresse (Konnektor): Event und Person des ersten Events, das an der Verbindung hängt.

        An derselben Verbindung können weitere Events hängen (`meine_events`)."""
        z = self._eins(
            "SELECT p.event_id, p.id FROM verbindungen v JOIN personen p ON p.verbindung_id = v.id"
            " JOIN events e ON e.id = p.event_id WHERE v.schluessel = ? ORDER BY e.erster_tag, e.id LIMIT 1", schluessel)
        return z["event_id"], z["id"]

    def person_zu_kalender(self, schluessel: str) -> tuple[int, int]:
        """Persönliche Kalenderadresse: Event und Person."""
        z = self._eins("SELECT event_id, id FROM personen WHERE kalender = ?", schluessel)
        return z["event_id"], z["id"]

    def personen_zu_kalender(self, schluessel: str) -> tuple[list[tuple[int, int]], bool]:
        """Kalenderadresse: (Event, Person) je Event, das dazugehört, und ob es das Abo für alle eigenen Events ist.

        Der Schlüssel einer Person führt zu einem Event, der einer Verbindung zu allen Events, die an ihr hängen
        (in der Reihenfolge von `meine_events`); ein später aufgenommenes oder angelegtes Event kommt von selbst dazu.
        """
        zeilen = self.db.execute(
            "SELECT p.event_id, p.id FROM verbindungen v JOIN personen p ON p.verbindung_id = v.id"
            " JOIN events e ON e.id = p.event_id WHERE v.kalender = ? ORDER BY e.erster_tag, e.id", (schluessel,)).fetchall()
        if zeilen:
            return [(z["event_id"], z["id"]) for z in zeilen], True
        return [self.person_zu_kalender(schluessel)], False

    def adressen(self, event_id: int, person_id: int) -> dict:
        """Die geheimen Schlüssel einer Person; daraus baut der Dienst Verbindungs- und Kalenderadresse."""
        z = self._eins("SELECT v.schluessel AS verbindung, p.kalender, v.kalender AS kalender_alle FROM personen p"
                       " JOIN verbindungen v ON v.id = p.verbindung_id WHERE p.event_id = ? AND p.id = ?", event_id, person_id)
        return {"verbindung": z["verbindung"], "kalender": z["kalender"], "kalender_alle": z["kalender_alle"]}

    # ---- Events ------------------------------------------------------------------------------------------------
    # Ohne „_durch“: Handlungen des Betreibers (er darf alles). Mit „_durch“: Handlungen einer Person; Titel,
    # Zeitraum und Löschen stehen nur dem Anleger zu. Ein Event ohne Anleger (vom Betreiber angelegt, oder der
    # Anleger wurde entfernt) ändert nur der Betreiber; er kann mit `anleger` eine Person dazu machen.

    @staticmethod
    def _zeitraum(erster, letzter) -> tuple[str, str]:
        erster, letzter = regeln.tag_lesen(erster), regeln.tag_lesen(letzter)
        if letzter < erster:
            raise Fehler("zeitraum")
        if (date.fromisoformat(letzter) - date.fromisoformat(erster)).days >= HOECHSTENS_TAGE:
            raise Fehler("zeitraum_zu_lang", tage=HOECHSTENS_TAGE)
        return erster, letzter

    def event_anlegen(self, daten: dict, _von: tuple[int, int] | None = None) -> dict:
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
            if _von:
                # Wer anlegt, ist sofort dabei: gleicher Name, gleiche Einstellungen, dieselbe Verbindung zu Claude.
                ich = db.execute("SELECT * FROM personen WHERE event_id = ? AND id = ?", _von).fetchone()
                anleger = self._person_einfuegen(db, event_id, ich["name"], ich["sprache"], ich["verbindung_id"], ich["emoji"])
                db.execute("UPDATE personen SET erinnerung_eintrag = ?, erinnerung_frist = ? WHERE id = ?",
                           (ich["erinnerung_eintrag"], ich["erinnerung_frist"], anleger))
                db.execute("UPDATE events SET anleger = ? WHERE id = ?", (anleger, event_id))
                namen = [n for n in namen if not (isinstance(n, str) and n.strip().casefold() == ich["name"].casefold())]
            for name in namen:
                self._person_einfuegen(db, event_id, name, sprache)
        return self.event_lesen(event_id)

    def event_anlegen_durch(self, event_id: int, person_id: int, daten: dict) -> dict:
        """Eine Person legt ein eigenes Event an; `ich` in der Antwort ist ihre Nummer im neuen Event."""
        daten = dict(_nur(daten, {"titel", "erster_tag", "letzter_tag", "personen", "email"}))
        email = _email(daten.pop("email", ""))
        daten["sprache"] = self.person_lesen(event_id, person_id)["sprache"]
        event = self.event_anlegen(daten, (event_id, person_id))
        if email:
            self.db.execute("UPDATE events SET anleger_email = ? WHERE id = ?", (email, event["id"]))
        return {**self.event_lesen(event["id"]), "ich": event["anleger"]}

    def event_anlegen_offen(self, daten: dict) -> dict:
        """Jemand ohne Event legt über die offene Seite „/neu“ ein eigenes an und ist danach dessen Anleger.

        Name und E-Mail-Adresse werden vor dem Anlegen geprüft, damit Unsinn nichts schreibt; die Person bekommt eine
        eigene Verbindung zu Claude. `ich` in der Antwort ist ihre Nummer im neuen Event."""
        daten = dict(_nur(daten, {"titel", "erster_tag", "letzter_tag", "name", "email", "sprache"}))
        name = regeln.text_lesen(daten.pop("name", None), 60, "name", pflicht=True)
        email = _email(daten.pop("email", ""))
        event = self.event_anlegen({**daten, "personen": [name]})
        [ich] = self.personen(event["id"])
        self.db.execute("UPDATE events SET anleger = ?, anleger_email = ? WHERE id = ?",
                        (ich["id"], email, event["id"]))
        return {**self.event_lesen(event["id"]), "ich": ich["id"]}

    def _nur_anleger(self, event_id: int, person_id: int) -> None:
        self.person_lesen(event_id, person_id)
        if self._event(event_id)["anleger"] != person_id:
            raise Fehler("nur_anleger")

    def event_aendern_durch(self, event_id: int, person_id: int, daten: dict, symbol: str | None = None) -> dict:
        """Titel, Zeitraum und die freiwillige E-Mail-Adresse (für „Link erneut schicken“; leer entfernt sie).

        `symbol` (Konnektor): ein Emoji, das in derselben Transaktion mitgeschrieben wird; scheitert etwas, gilt nichts.
        """
        self._nur_anleger(event_id, person_id)
        daten = dict(_nur(daten, {"titel", "erster_tag", "letzter_tag", "email"}))
        email = _email(daten.pop("email")) if "email" in daten else None
        if symbol is not None:
            daten["emoji"] = symbol
        event = self.event_aendern(event_id, daten)
        if email is not None:
            self.db.execute("UPDATE events SET anleger_email = ? WHERE id = ?", (email, event_id))
        return self.event_lesen(event_id)

    def events_zu_email(self, email) -> list[dict]:
        """Die Events, deren Anleger diese Adresse hinterlegt hat (für „Link erneut schicken“, Paket 7)."""
        email = _email(email)
        zeilen = self.db.execute("SELECT id FROM events WHERE anleger IS NOT NULL AND anleger_email = ? AND ? <> ''"
                                 " ORDER BY erster_tag, id", (email, email))
        return [self.event_lesen(z["id"]) for z in zeilen]

    def event_loeschen_durch(self, event_id: int, person_id: int) -> None:
        self._nur_anleger(event_id, person_id)
        self.event_loeschen(event_id)

    def link_ersetzen(self, event_id: int, person_id: int) -> str:
        """Ersetzt den Link des Events und gibt den neuen Schlüssel zurück; nur für den Anleger, die Inhalte bleiben.

        Zurückgesetzt wird alles, was zum alten Link gehört: Kalender-Schlüssel, Geräte und E-Mail-Adresse. Verbindungen
        zu Claude, an denen eine Person des Events hängt, werden ganz aufgelöst: Jede Person daran, auch in anderen
        Events, bekommt eine eigene neue.
        """
        self._nur_anleger(event_id, person_id)
        neu = secrets.token_urlsafe(16)
        with self._Schreiben(self, event_id) as db:
            db.execute("UPDATE events SET schluessel = ?, anleger_email = '' WHERE id = ?", (neu, event_id))
            for z in db.execute("SELECT id FROM personen WHERE event_id = ?", (event_id,)).fetchall():
                db.execute("UPDATE personen SET kalender = ? WHERE id = ?", (secrets.token_urlsafe(24), z["id"]))
            betroffen = db.execute("SELECT id FROM personen WHERE verbindung_id IN"
                                   " (SELECT verbindung_id FROM personen WHERE event_id = ?)", (event_id,)).fetchall()
            for z in betroffen:
                verbindung_id = db.execute("INSERT INTO verbindungen (schluessel, kalender) VALUES (?,?)",
                                           (secrets.token_urlsafe(24), secrets.token_urlsafe(24))).lastrowid
                db.execute("UPDATE personen SET verbindung_id = ? WHERE id = ?", (verbindung_id, z["id"]))
            self._aufraeumen(db)
            db.execute("DELETE FROM geraete WHERE person_id IN (SELECT id FROM personen WHERE event_id = ?)", (event_id,))
        return neu

    def meine_events(self, event_id: int, person_id: int) -> list[dict]:
        """Alle Events der Verbindung, an der diese Person hängt; `ich` ist jeweils ihre Nummer dort."""
        zeilen = self.db.execute(
            "SELECT p.event_id, p.id FROM personen p JOIN events e ON e.id = p.event_id WHERE p.verbindung_id ="
            " (SELECT verbindung_id FROM personen WHERE event_id = ? AND id = ?) ORDER BY e.erster_tag, e.id",
            (event_id, person_id),
        ).fetchall()
        if not zeilen:
            raise Fehler("unbekannt")
        return [{**self.event_lesen(z["event_id"]), "ich": z["id"]} for z in zeilen]

    def event_aufnehmen(self, event_id: int, person_id: int, adresse) -> list[dict]:
        """Nimmt weitere Events in die Verbindung dieser Person auf und gibt sie zurück.

        `adresse` ist die Verbindungsadresse (oder nur ihr Schlüssel), die die Web-App im anderen Event unter
        „Mit Claude verbinden“ zeigt. Alles, was an jener Verbindung hängt, hängt danach an dieser; die Web-App zeigt
        dort künftig die Adresse dieser Verbindung, die aufgenommene Adresse gilt nicht mehr.
        """
        if not isinstance(adresse, str):
            raise Fehler("adresse_unbekannt")
        schluessel = adresse.strip().rstrip("/").rsplit("/", 1)[-1]
        dort = self.db.execute("SELECT id FROM verbindungen WHERE schluessel = ?", (schluessel,)).fetchone()
        if dort is None:
            raise Fehler("adresse_unbekannt")
        meine = {e["id"]: e["ich"] for e in self.meine_events(event_id, person_id)}
        neue = self.db.execute("SELECT event_id, id FROM personen WHERE verbindung_id = ? ORDER BY id", (dort["id"],)).fetchall()
        for z in neue:
            if meine.get(z["event_id"], z["id"]) != z["id"]:
                raise Fehler("schon_dabei", titel=self._event(z["event_id"])["titel"],
                             name=self.person_lesen(z["event_id"], meine[z["event_id"]])["name"])
        with self._Schreiben(self, None) as db:
            db.execute("UPDATE personen SET verbindung_id = (SELECT verbindung_id FROM personen WHERE id = ?) WHERE verbindung_id = ?",
                       (person_id, dort["id"]))
            self._aufraeumen(db)
        return [{**self.event_lesen(z["event_id"]), "ich": z["id"]} for z in neue]

    @staticmethod
    def _aufraeumen(db) -> None:
        """Verbindungen, an denen niemand mehr hängt, verschwinden."""
        db.execute("DELETE FROM verbindungen WHERE id NOT IN (SELECT verbindung_id FROM personen WHERE verbindung_id IS NOT NULL)")

    def event_lesen(self, event_id: int) -> dict:
        z = self._event(event_id)
        erster, letzter = date.fromisoformat(z["erster_tag"]), date.fromisoformat(z["letzter_tag"])
        return {
            "id": z["id"], "schluessel": z["schluessel"], "titel": z["titel"],
            "erster_tag": z["erster_tag"], "letzter_tag": z["letzter_tag"],
            "tage": [(erster + timedelta(days=n)).isoformat() for n in range((letzter - erster).days + 1)],
            "sprache": z["sprache"], "schnell_art": z["schnell_art"], "anleger": z["anleger"], "emoji": z["emoji"],
            # Die Adresse selbst verlässt den Planer nur per Mail an sie; alle anderen erfahren nur, ob es eine gibt.
            "hat_email": bool(z["anleger_email"]),
        }

    def events(self) -> list[dict]:
        return [self.event_lesen(z["id"]) for z in self.db.execute("SELECT id FROM events ORDER BY erster_tag, id")]

    def event_aendern(self, event_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"titel", "erster_tag", "letzter_tag", "anleger", "emoji"})
        alt = self._event(event_id)
        emoji = regeln.emoji_lesen(daten["emoji"]) if "emoji" in daten else alt["emoji"]
        anleger = daten.get("anleger", alt["anleger"])
        if anleger is not None:
            try:
                self.person_lesen(event_id, anleger if isinstance(anleger, int) and not isinstance(anleger, bool) else -1)
            except Fehler:
                raise Fehler("person_unbekannt") from None
        titel = regeln.text_lesen(daten.get("titel", alt["titel"]), 120, "titel", pflicht=True)
        erster, letzter = self._zeitraum(daten.get("erster_tag", alt["erster_tag"]), daten.get("letzter_tag", alt["letzter_tag"]))
        with self._Schreiben(self, event_id) as db:
            draussen = db.execute(
                "SELECT 1 FROM eintraege WHERE event_id = ? AND (tag < ? OR tag > ? OR frist > ?) LIMIT 1",
                (event_id, erster, letzter, letzter),
            ).fetchone()
            if draussen:
                raise Fehler("eintraege_ausserhalb")
            db.execute("UPDATE events SET titel = ?, erster_tag = ?, letzter_tag = ?, anleger = ?, emoji = ? WHERE id = ?",
                       (titel, erster, letzter, anleger, emoji, event_id))
            if anleger != alt["anleger"]:  # die hinterlegte Adresse gehörte dem bisherigen Anleger
                db.execute("UPDATE events SET anleger_email = '' WHERE id = ?", (event_id,))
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

    def symbol_setzen(self, event_id: int, daten: dict) -> dict:
        """Legt das Symbol des Events fest (ein Emoji, leer: Paula-Haken); das dürfen alle im Event."""
        emoji = regeln.emoji_lesen(_nur(daten, {"emoji"}).get("emoji"))
        self._event(event_id)
        with self._Schreiben(self, event_id) as db:
            db.execute("UPDATE events SET emoji = ? WHERE id = ?", (emoji, event_id))
        return self.event_lesen(event_id)

    def event_loeschen(self, event_id: int) -> None:
        self._event(event_id)
        with self._Schreiben(self, None) as db:
            db.execute("DELETE FROM events WHERE id = ?", (event_id,))
            self._aufraeumen(db)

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

    def _person_einfuegen(self, db, event_id: int, name, sprache: str, verbindung_id: int | None = None,
                          emoji: str = "") -> int:
        """Neue Person im Event; ohne `verbindung_id` bekommt sie eine eigene Verbindung zu Claude.

        Die Farbe ist die im Event am seltensten vergebene (bei Gleichstand die kleinste Nummer) und bleibt danach fest.
        """
        name = regeln.text_lesen(name, 60, "name", pflicht=True)
        self._name_frei(db, event_id, name)
        anzahl = [0] * FARBEN
        for z in db.execute("SELECT farbe FROM personen WHERE event_id = ?", (event_id,)):
            anzahl[z["farbe"] % FARBEN] += 1
        farbe = anzahl.index(min(anzahl))
        if verbindung_id is None:
            verbindung_id = db.execute("INSERT INTO verbindungen (schluessel, kalender) VALUES (?,?)",
                                       (secrets.token_urlsafe(24), secrets.token_urlsafe(24))).lastrowid
        return db.execute(
            "INSERT INTO personen (event_id, name, sprache, verbindung, kalender, verbindung_id, farbe, emoji)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (event_id, name, sprache, secrets.token_urlsafe(8), secrets.token_urlsafe(24), verbindung_id, farbe, emoji),
        ).lastrowid

    @staticmethod
    def _person_aus(z) -> dict:
        return {
            "id": z["id"], "name": z["name"], "sprache": z["sprache"],
            "erinnerung_eintrag": bool(z["erinnerung_eintrag"]), "erinnerung_frist": bool(z["erinnerung_frist"]),
            "farbe": z["farbe"], "emoji": z["emoji"],
        }

    def personen(self, event_id: int) -> list[dict]:
        return [self._person_aus(z) for z in self.db.execute("SELECT * FROM personen WHERE event_id = ? ORDER BY id", (event_id,))]

    def person_lesen(self, event_id: int, person_id: int) -> dict:
        return self._person_aus(self._eins("SELECT * FROM personen WHERE event_id = ? AND id = ?", event_id, person_id))

    def person_anlegen(self, event_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"name", "sprache", "emoji"})
        sprache = daten.get("sprache", self._event(event_id)["sprache"])
        if sprache not in regeln.SPRACHEN:
            raise Fehler("sprache")
        emoji = regeln.emoji_lesen(daten.get("emoji"))
        with self._Schreiben(self, event_id) as db:
            person_id = self._person_einfuegen(db, event_id, daten.get("name"), sprache, emoji=emoji)
        return self.person_lesen(event_id, person_id)

    def person_aendern(self, event_id: int, person_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"name", "sprache", "erinnerung_eintrag", "erinnerung_frist", "emoji"})
        bisher = self.person_lesen(event_id, person_id)
        with self._Schreiben(self, event_id) as db:
            if "emoji" in daten and daten["emoji"] != bisher["emoji"]:  # geprüft wird nur, was neu gesetzt wird
                db.execute("UPDATE personen SET emoji = ? WHERE id = ?", (regeln.emoji_lesen(daten["emoji"]), person_id))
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
            self._aufraeumen(db)

    # ---- Kalender-Abo: Arten je Person ------------------------------------------------------------------------

    def kalender_wahl(self, event_id: int, person_id: int) -> dict:
        """Welche Arten im Kalender-Abo dieser Person erscheinen: ihre eigene Wahl, sonst die Vorgabe des Events."""
        ohne = self._eins("SELECT kalender_ohne_art FROM personen WHERE event_id = ? AND id = ?", event_id, person_id)[0]
        eigene = {z["art_id"]: bool(z["zeigen"]) for z in
                  self.db.execute("SELECT art_id, zeigen FROM kalender_wahl WHERE person_id = ?", (person_id,))}
        return {"arten": [{"id": a["id"], "bezeichnung": a["bezeichnung"], "emoji": a["emoji"],
                           "zeigen": eigene.get(a["id"], a["im_kalender"]), "vorgabe": a["im_kalender"]}
                          for a in self.arten(event_id)],
                "ohne_art": bool(ohne)}

    def kalender_wahl_setzen(self, event_id: int, person_id: int, daten: dict) -> dict:
        """Setzt die Wahl für einzelne Arten (`arten`: Nummer → wahr/falsch) und für Einträge ohne Art (`ohne_art`).

        Gespeichert wird nur die Abweichung von der Vorgabe des Events; ein Wert gleich der Vorgabe nimmt sie zurück.
        Die Wahl ist persönlich: Der Stand des Events zählt nicht weiter.
        """
        daten = _nur(daten, {"arten", "ohne_art"})
        self.person_lesen(event_id, person_id)
        arten = daten.get("arten", {})
        if not isinstance(arten, dict):
            raise Fehler("eingabe")
        ohne = _wahr(daten["ohne_art"]) if "ohne_art" in daten else None
        vorgabe = {a["id"]: a["im_kalender"] for a in self.arten(event_id)}
        wahl = {}
        for nummer, zeigen in arten.items():
            if not (isinstance(nummer, str) and nummer.isascii() and nummer.isdigit()):
                raise Fehler("eingabe")
            try:
                art_id = int(nummer)
            except ValueError:  # mehr Ziffern, als Python in eine Zahl umwandelt: Eine solche Art gibt es nicht
                art_id = None
            wahl[art_id] = _wahr(zeigen)
        if set(wahl) - set(vorgabe):
            raise Fehler("unbekannt")
        with self._Schreiben(self, None) as db:
            for art_id, zeigen in wahl.items():
                if bool(zeigen) == vorgabe[art_id]:
                    db.execute("DELETE FROM kalender_wahl WHERE person_id = ? AND art_id = ?", (person_id, art_id))
                else:
                    db.execute("INSERT OR REPLACE INTO kalender_wahl (person_id, art_id, zeigen) VALUES (?,?,?)",
                               (person_id, art_id, zeigen))
            if ohne is not None:
                db.execute("UPDATE personen SET kalender_ohne_art = ? WHERE id = ?", (ohne, person_id))
        return self.kalender_wahl(event_id, person_id)

    # ---- Geräte für Erinnerungen ------------------------------------------------------------------------------

    def geraet_anmelden(self, event_id: int, person_id: int, daten: dict) -> None:
        """Dieses Gerät bekommt ab jetzt die Erinnerungen der Person; wiederholen schadet nicht (frischt die Zeitzone auf).

        Ein Gerät gehört in einem Event zu einer Person: Wer dort den Namen wechselt, nimmt das Gerät mit.
        """
        abo = push.abo_lesen(daten)
        self.person_lesen(event_id, person_id)
        with self._Schreiben(self, None) as db:
            db.execute("DELETE FROM geraete WHERE endpunkt = ? AND person_id <> ? AND person_id IN "
                       "(SELECT id FROM personen WHERE event_id = ?)", (abo["endpunkt"], person_id, event_id))
            db.execute(
                "INSERT INTO geraete (person_id, endpunkt, p256dh, auth, zeitzone, angelegt) VALUES (?,?,?,?,?,?) "
                "ON CONFLICT (endpunkt, person_id) DO UPDATE SET p256dh = excluded.p256dh, auth = excluded.auth, "
                "zeitzone = excluded.zeitzone",
                (person_id, abo["endpunkt"], abo["p256dh"], abo["auth"], abo["zeitzone"], _jetzt()))

    def geraet_abmelden(self, event_id: int, daten: dict) -> None:
        """Das Gerät bekommt für dieses Event keine Erinnerungen mehr."""
        endpunkt = _nur(daten, {"endpunkt"}).get("endpunkt")
        if not isinstance(endpunkt, str):
            raise Fehler("eingabe")
        self._event(event_id)
        with self._Schreiben(self, None) as db:
            db.execute("DELETE FROM geraete WHERE endpunkt = ? AND person_id IN (SELECT id FROM personen WHERE event_id = ?)",
                       (endpunkt, event_id))

    def geraet_vergessen(self, endpunkt: str) -> None:
        """Der Push-Dienst kennt das Gerät nicht mehr: überall streichen."""
        with self._Schreiben(self, None) as db:
            db.execute("DELETE FROM geraete WHERE endpunkt = ?", (endpunkt,))

    def geraete(self) -> list[dict]:
        """Alle Geräte mit Person, Event und dem, was ihnen schon gemeldet wurde (für `erinnern.py`)."""
        gemeldet: dict[int, set[str]] = {}
        for z in self.db.execute("SELECT geraet_id, marke FROM erinnert"):
            gemeldet.setdefault(z["geraet_id"], set()).add(z["marke"])
        return [{
            "id": z["id"], "endpunkt": z["endpunkt"], "p256dh": z["p256dh"], "auth": z["auth"], "zeitzone": z["zeitzone"],
            "person": z["person_id"], "event": z["event_id"], "sprache": z["sprache"],
            "erinnerung_eintrag": bool(z["erinnerung_eintrag"]), "erinnerung_frist": bool(z["erinnerung_frist"]),
            "gemeldet": gemeldet.get(z["id"], set()),
        } for z in self.db.execute(
            "SELECT g.*, p.event_id, p.sprache, p.erinnerung_eintrag, p.erinnerung_frist "
            "FROM geraete g JOIN personen p ON p.id = g.person_id ORDER BY g.id")]

    def erinnert_merken(self, geraet_id: int, marke: str) -> None:
        """Hält fest, dass ein Gerät diese Erinnerung bekommen hat; Altes (über zwei Wochen) fällt dabei weg.

        Ein Gerät, das es nicht mehr gibt (abgemeldet, während die Erinnerungen hinausgingen), wird übergangen."""
        with self._Schreiben(self, None) as db:
            db.execute("INSERT OR IGNORE INTO erinnert (geraet_id, marke, am) SELECT ?,?,? WHERE EXISTS"
                       " (SELECT 1 FROM geraete WHERE id = ?)", (geraet_id, marke, _jetzt(), geraet_id))
            db.execute("DELETE FROM erinnert WHERE am < ?", ((datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%SZ"),))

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
                    regeln.emoji_lesen(daten.get("emoji")), _wahr(daten.get("im_kalender", True)),
                    self._naechste_position(db, "arten", event_id),
                ),
            ).lastrowid
        return self.art_lesen(event_id, art_id)

    def art_aendern(self, event_id: int, art_id: int, daten: dict) -> dict:
        daten = _nur(daten, {"bezeichnung", "emoji", "im_kalender"})
        bisher = self.art_lesen(event_id, art_id)
        with self._Schreiben(self, event_id) as db:
            if "bezeichnung" in daten:
                db.execute("UPDATE arten SET bezeichnung = ? WHERE id = ?", (self._bezeichnung(db, "arten", event_id, daten["bezeichnung"], art_id), art_id))
            if "emoji" in daten and daten["emoji"] != bisher["emoji"]:  # geprüft wird nur, was neu gesetzt wird
                db.execute("UPDATE arten SET emoji = ? WHERE id = ?", (regeln.emoji_lesen(daten["emoji"]), art_id))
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
        zuletzt = {z["eintrag_id"]: self._aenderung_aus(z) for z in self.db.execute(
            "SELECT * FROM aenderungen WHERE id IN (SELECT MAX(id) FROM aenderungen"
            f" WHERE eintrag_id IN ({marken}) GROUP BY eintrag_id)", nummern)}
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
                "erstellt": z["erstellt"], "zuletzt": zuletzt.get(z["id"]),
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
        if "emoji" in daten and daten["emoji"] != e["emoji"]:  # ein alter, nicht regelgerechter Wert bleibt erhalten
            e["emoji"] = regeln.emoji_lesen(daten["emoji"])
        for feld, laenge in (("ort", 200), ("notiz", 4000)):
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

    # ---- Änderungsverlauf ---------------------------------------------------------------------------------------
    # Wer handelt, sagt `durch`: (Nummer der Person oder None, "app" oder "claude"); ohne Angabe gilt die App ohne
    # Namen. Eine Zeile entsteht nur, wenn sich etwas unterscheidet. Nicht protokolliert werden stille Änderungen:
    # Eintrag löschen (sein Verlauf fällt mit weg), Person entfernen, Zusatzfeld oder Art löschen.

    @staticmethod
    def _aenderung_aus(z, angaben: bool = False) -> dict:
        zeile = {"art": z["art"], "person": z["person_id"], "name": z["name"], "quelle": z["quelle"], "am": z["am"]}
        if angaben:
            zeile["angaben"] = json.loads(z["angaben"])
        return zeile

    def _unterschiede(self, alt: dict, neu: dict) -> list[dict]:
        """Was sich zwischen zwei Fassungen eines Eintrags (Form von `eintrag_lesen`) geändert hat, Feld für Feld.

        Liest nur Namen von Personen, Arten und Zusatzfeldern nach; schreibt nichts. Was beim Verschieben von selbst
        entfällt (die Frist, wenn der Eintrag jetzt einen Tag hat; die Zeit, wenn sie jetzt leer ist oder von leer zu
        „irgendwann“ wird), wird nicht gemeldet. Die Notiz erscheint ohne Wortlaut.
        """
        angaben = []
        for feld in ("titel", "tag"):
            if alt[feld] != neu[feld]:
                angaben.append({"feld": feld, "alt": alt[feld], "neu": neu[feld]})
        irgendwann = {"art": "tageszeit", "wert": "irgendwann"}
        if alt["zeit"] != neu["zeit"] and neu["zeit"] is not None and not (alt["zeit"] is None and neu["zeit"] == irgendwann):
            angaben.append({"feld": "zeit", "alt": alt["zeit"], "neu": neu["zeit"]})
        if alt["frist"] != neu["frist"] and neu["tag"] is None:
            angaben.append({"feld": "frist", "alt": alt["frist"], "neu": neu["frist"]})
        if (alt["alle"], alt["zustaendig"]) != (neu["alle"], neu["zustaendig"]):
            namen = {z["id"]: z["name"] for z in self.db.execute(
                f"SELECT id, name FROM personen WHERE id IN ({','.join('?' * len(alt['zustaendig'] + neu['zustaendig']))})",
                [*alt["zustaendig"], *neu["zustaendig"]])}

            def wer(e):
                return {"alle": e["alle"], "namen": [namen[p] for p in e["zustaendig"] if p in namen]}
            angaben.append({"feld": "zustaendig", "alt": wer(alt), "neu": wer(neu)})
        if alt["art"] != neu["art"]:
            def art(nummer):
                z = self.db.execute("SELECT bezeichnung FROM arten WHERE id = ?", (nummer,)).fetchone()
                return z["bezeichnung"] if z else None
            angaben.append({"feld": "art", "alt": art(alt["art"]), "neu": art(neu["art"])})
        for feld in ("emoji", "ort"):
            if alt[feld] != neu[feld]:
                angaben.append({"feld": feld, "alt": alt[feld], "neu": neu[feld]})
        if alt["notiz"] != neu["notiz"]:
            angaben.append({"feld": "notiz"})
        if alt["erledigt"] != neu["erledigt"]:
            angaben.append({"feld": "erledigt", "neu": neu["erledigt"]})
        vorher = {p["id"]: p for p in alt["unterpunkte"]}
        nachher = {p["id"]: p for p in neu["unterpunkte"]}
        for p in neu["unterpunkte"]:
            v = vorher.get(p["id"])
            if v is not None and v["text"] == p["text"] and v["erledigt"] != p["erledigt"]:
                angaben.append({"feld": "unterpunkt", "text": p["text"], "neu": p["erledigt"]})
        dazu = [p["text"] for p in neu["unterpunkte"] if p["id"] not in vorher or vorher[p["id"]]["text"] != p["text"]]
        weg = [p["text"] for p in alt["unterpunkte"] if p["id"] not in nachher or nachher[p["id"]]["text"] != p["text"]]
        if dazu or weg:
            angaben.append({"feld": "unterpunkte", "dazu": dazu, "weg": weg})
        if alt["zusatz"] != neu["zusatz"]:
            for z in self.db.execute("SELECT id, bezeichnung FROM felder WHERE event_id ="
                                     " (SELECT event_id FROM eintraege WHERE id = ?) ORDER BY position, id", (neu["id"],)):
                k = str(z["id"])
                if alt["zusatz"].get(k, "") != neu["zusatz"].get(k, ""):
                    angaben.append({"feld": "zusatz", "name": z["bezeichnung"],
                                    "alt": alt["zusatz"].get(k, ""), "neu": neu["zusatz"].get(k, "")})
        return angaben

    def _verlauf_schreiben(self, db, event_id: int, eintrag_id: int, durch, art: str, angaben: list) -> None:
        """Eine Zeile im Verlauf, danach aufräumen: „angelegt“ bleibt, dazu die neuesten Änderungen bis zur Grenze."""
        person_id, quelle = durch or (None, "app")
        name = None
        if person_id is not None:
            z = db.execute("SELECT name FROM personen WHERE event_id = ? AND id = ?", (event_id, person_id)).fetchone()
            person_id, name = (person_id, z["name"]) if z else (None, None)
        db.execute("INSERT INTO aenderungen (eintrag_id, person_id, name, quelle, am, art, angaben) VALUES (?,?,?,?,?,?,?)",
                   (eintrag_id, person_id, name, quelle, _jetzt(), art, json.dumps(angaben, ensure_ascii=False)))
        angelegt = db.execute("SELECT COUNT(*) FROM aenderungen WHERE eintrag_id = ? AND art = 'angelegt'", (eintrag_id,)).fetchone()[0]
        db.execute("DELETE FROM aenderungen WHERE eintrag_id = ? AND art <> 'angelegt' AND id NOT IN (SELECT id FROM aenderungen"
                   " WHERE eintrag_id = ? AND art <> 'angelegt' ORDER BY id DESC LIMIT ?)",
                   (eintrag_id, eintrag_id, VERLAUF_HOECHSTENS - angelegt))

    def _verlauf_nach(self, db, event_id: int, eintrag_id: int, bisher: dict, durch) -> None:
        angaben = self._unterschiede(bisher, self.eintrag_lesen(event_id, eintrag_id))
        if angaben:
            self._verlauf_schreiben(db, event_id, eintrag_id, durch, "geaendert", angaben)

    def verlauf(self, event_id: int, eintrag_id: int) -> dict:
        """Wann der Eintrag angelegt wurde und seine Änderungen, neueste zuerst."""
        z = self._eins("SELECT erstellt FROM eintraege WHERE event_id = ? AND id = ?", event_id, eintrag_id)
        return {"erstellt": z["erstellt"], "aenderungen": [self._aenderung_aus(a, True) for a in self.db.execute(
            "SELECT * FROM aenderungen WHERE eintrag_id = ? ORDER BY id DESC", (eintrag_id,))]}

    def eintrag_anlegen(self, event_id: int, daten: dict, durch=None) -> dict:
        with self._Schreiben(self, event_id) as db:
            e = self._eintrag_pruefen(event_id, daten, None)
            eintrag_id = self._eintrag_schreiben(db, event_id, None, e, None)
            self._verlauf_schreiben(db, event_id, eintrag_id, durch, "angelegt", [])
        return self.eintrag_lesen(event_id, eintrag_id)

    def eintrag_aendern(self, event_id: int, eintrag_id: int, daten: dict, durch=None) -> dict:
        """Ändert nur die genannten Felder; so sind Abhaken ({"erledigt": true}) und Verschieben ({"tag": …}) je ein Aufruf."""
        bisher = self.eintrag_lesen(event_id, eintrag_id)
        if daten and all(k in bisher and bisher[k] == v for k, v in daten.items()):
            return bisher  # Wiederholung (PWA-17): schon so, also weder Stand noch Änderungszeit noch Verlauf anfassen
        with self._Schreiben(self, event_id) as db:
            bisher = self.eintrag_lesen(event_id, eintrag_id)
            e = self._eintrag_pruefen(event_id, daten, bisher)
            self._eintrag_schreiben(db, event_id, eintrag_id, e, bisher)
            self._verlauf_nach(db, event_id, eintrag_id, bisher, durch)
        return self.eintrag_lesen(event_id, eintrag_id)

    def eintrag_loeschen(self, event_id: int, eintrag_id: int) -> None:
        self.eintrag_lesen(event_id, eintrag_id)
        with self._Schreiben(self, event_id) as db:
            db.execute("DELETE FROM eintraege WHERE id = ?", (eintrag_id,))

    def schnelleingabe(self, event_id: int, daten: dict, wer: int | None = None, durch=None) -> dict:
        """Titel tippen und bestätigen: Art Aufgabe, zuständig die eigene Person, „15:00 Kaffee“ übernimmt die Uhrzeit.

        `wer` ist die zuständige Person, `durch` die handelnde (für den Verlauf)."""
        daten = _nur(daten, {"tag", "text"})
        titel, zeit = regeln.schnelleingabe(daten.get("text") if isinstance(daten.get("text"), str) else "")
        eintrag = {"titel": titel, "tag": daten.get("tag"), "art": self._event(event_id)["schnell_art"]}
        if eintrag["tag"] is not None:
            eintrag["zeit"] = zeit
        if wer is not None:
            eintrag["zustaendig"] = [wer]
        return self.eintrag_anlegen(event_id, eintrag, durch=durch)

    def unterpunkt_setzen(self, event_id: int, eintrag_id: int, punkt_id: int, daten: dict, durch=None) -> dict:
        """Einen Unterpunkt abhaken oder wieder öffnen."""
        daten = _nur(daten, {"erledigt"})
        vorher = self.eintrag_lesen(event_id, eintrag_id)
        self._eins("SELECT 1 FROM unterpunkte WHERE eintrag_id = ? AND id = ?", eintrag_id, punkt_id)
        if any(u["id"] == punkt_id and u["erledigt"] == _wahr(daten.get("erledigt")) for u in vorher["unterpunkte"]):
            return vorher  # Wiederholung (PWA-17): schon so, also nichts schreiben
        with self._Schreiben(self, event_id) as db:
            bisher = self.eintrag_lesen(event_id, eintrag_id)
            db.execute("UPDATE unterpunkte SET erledigt = ? WHERE id = ?", (_wahr(daten.get("erledigt")), punkt_id))
            db.execute("UPDATE eintraege SET geaendert = ? WHERE id = ?", (_jetzt(), eintrag_id))
            self._verlauf_nach(db, event_id, eintrag_id, bisher, durch)
        return self.eintrag_lesen(event_id, eintrag_id)
