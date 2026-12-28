"""Anmeldung für Claude nach OAuth 2.1 mit Einmal-Code statt Konto (#78).

Die Person erzeugt in der App einen Einmal-Code; wer ihn auf der Anmeldeseite eingibt, bekommt Tokens für die
Verbindung der Person, also für alle ihre Events wie mit der Adresse. Von Codes und Tokens speichert Paula nur die
SHA-256-Prüfsumme. Abgelaufenes räumt sich beim Anlegen neuer Einträge mit weg; ein eigener Dienst ist nicht nötig.
Die Fehler tragen die Kennungen aus OAuth (`invalid_grant` …) oder `falsch` und `bremse` für die Anmeldeseite.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import time
import uuid

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # ohne 0/O, 1/I/L
CODE_DAUER = 600  # Einmal-Code: 10 Minuten
AUTH_DAUER = 300  # Autorisierungs-Code: 5 Minuten
ACCESS_DAUER = 3600  # 1 Stunde
REFRESH_DAUER = 90 * 86400  # 90 Tage
CLIENT_OHNE_TOKEN = 86400  # Registrierungen ohne Token verschwinden nach 24 Stunden
BREMSE_ZAHL, BREMSE_FENSTER = 10, 60  # höchstens 10 Fehleingaben je Minute, im Prozess gezählt
RUECKSPRUENGE = ("https://claude.ai/api/mcp/auth_callback", "https://claude.com/api/mcp/auth_callback")
# Die feste Client-Beschreibung von claude.ai (CIMD) gilt ohne Abruf aus dem Netz, mit beiden Rücksprüngen.
CLAUDE_CLIENT = "https://claude.ai/oauth/mcp-oauth-client-metadata"
_LOOPBACK = re.compile(r"http://(?:127\.0\.0\.1|localhost):([0-9]{1,5})/[^\s#]*")  # nur mit fullmatch
_CHALLENGE = re.compile(r"[A-Za-z0-9_-]{43}")  # Base64url einer SHA-256-Prüfsumme, nur mit fullmatch


class AnmeldeFehler(Exception):
    """Abgelehnte Anmeldung; der Text ist die Kennung des Fehlers."""


def _bytes(wert: str) -> bytes:
    """Einzelne Surrogate ergeben Bytes, die kein gültiges UTF-8 sind; sie treffen so nie einen echten Wert."""
    return wert.encode(errors="surrogatepass")


def _pruefsumme(wert: str) -> str:
    return hashlib.sha256(_bytes(wert)).hexdigest()


def _text(daten: dict, name: str) -> str:
    wert = daten.get(name)
    if not isinstance(wert, str) or not wert:
        raise AnmeldeFehler("invalid_request")
    return wert


class Anmeldung:
    def __init__(self, planer, jetzt=time.time, loopback: bool = False):
        self.planer, self.db, self.jetzt, self.loopback = planer, planer.db, jetzt, loopback
        self._fehleingaben: list[float] = []

    def _schreiben(self):
        return self.planer._Schreiben(self.planer, None)

    def _aufraeumen(self, db, jetzt: float) -> None:
        """Abgelaufene Codes und Tokens (auch widerrufene) und alte Registrierungen, die nie ein Token bekamen."""
        for tabelle in ("anmeldecode", "oauth_code", "oauth_token"):
            db.execute(f"DELETE FROM {tabelle} WHERE ablauf <= ?", (jetzt,))
        db.execute("DELETE FROM oauth_client WHERE angelegt < ? AND hat_token = 0", (jetzt - CLIENT_OHNE_TOKEN,))

    # ---- Registrierung (DCR) ----------------------------------------------------------------------------------

    def _erlaubt(self, rueck) -> bool:
        if not isinstance(rueck, str):
            return False
        treffer = self.loopback and _LOOPBACK.fullmatch(rueck)
        return rueck in RUECKSPRUENGE or bool(treffer and 1 <= int(treffer.group(1)) <= 65535)

    def registrieren(self, daten: dict) -> dict:
        """Öffentlicher Client: nur erlaubte Rücksprung-Adressen, exakt verglichen."""
        if not isinstance(daten, dict) or "redirect_uris" not in daten:
            raise AnmeldeFehler("invalid_client_metadata")
        rueck = daten["redirect_uris"]
        if not isinstance(rueck, list) or not rueck or not all(self._erlaubt(r) for r in rueck):
            raise AnmeldeFehler("invalid_redirect_uri")
        name = daten.get("client_name") if isinstance(daten.get("client_name"), str) else ""
        client_id, jetzt = str(uuid.uuid4()), self.jetzt()
        with self._schreiben() as db:
            self._aufraeumen(db, jetzt)
            db.execute("INSERT INTO oauth_client (id, name, rueck, angelegt) VALUES (?,?,?,?)",
                       (client_id, name[:100], json.dumps(rueck), jetzt))
        return {"client_id": client_id, "client_name": name[:100], "redirect_uris": rueck,
                "token_endpoint_auth_method": "none", "grant_types": ["authorization_code", "refresh_token"],
                "response_types": ["code"]}

    # ---- Einmal-Code und Autorisierung ------------------------------------------------------------------------

    def code_erzeugen(self, event_id: int, person_id: int) -> dict:
        """Neuer Einmal-Code für die Verbindung der Person; ein offener alter Code verfällt dabei."""
        verbindung_id = self.planer._eins("SELECT verbindung_id FROM personen WHERE event_id = ? AND id = ?",
                                          event_id, person_id)["verbindung_id"]
        code = "".join(secrets.choice(ALPHABET) for _ in range(8))
        jetzt = self.jetzt()
        with self._schreiben() as db:
            self._aufraeumen(db, jetzt)
            db.execute("DELETE FROM anmeldecode WHERE verbindung_id = ?", (verbindung_id,))
            db.execute("INSERT INTO anmeldecode (hash, verbindung_id, ablauf) VALUES (?,?,?)",
                       (_pruefsumme(code), verbindung_id, jetzt + CODE_DAUER))
        return {"code": code, "gueltig_bis": jetzt + CODE_DAUER}

    def anfrage_pruefen(self, client_id, rueck, challenge) -> None:
        """Client bekannt, Rücksprung exakt registriert, S256-Challenge in gültiger Form."""
        zeile = self.db.execute("SELECT rueck FROM oauth_client WHERE id = ?", (client_id,)).fetchone()
        if zeile is None and client_id != CLAUDE_CLIENT:
            raise AnmeldeFehler("invalid_client")
        erlaubt = RUECKSPRUENGE if client_id == CLAUDE_CLIENT else json.loads(zeile["rueck"])
        if rueck not in erlaubt or not isinstance(challenge, str) or not _CHALLENGE.fullmatch(challenge):
            raise AnmeldeFehler("invalid_request")

    def autorisieren(self, code, client_id, rueck, challenge) -> str:
        """Verbraucht den Einmal-Code und gibt einen Autorisierungs-Code (5 Minuten, einmalig) zurück."""
        self.anfrage_pruefen(client_id, rueck, challenge)
        jetzt = self.jetzt()
        self._fehleingaben = [t for t in self._fehleingaben if t > jetzt - BREMSE_FENSTER]
        if len(self._fehleingaben) >= BREMSE_ZAHL:
            raise AnmeldeFehler("bremse")
        eingabe = code.strip().upper() if isinstance(code, str) else ""
        auth = secrets.token_urlsafe(32)
        with self._schreiben() as db:
            zeile = db.execute("DELETE FROM anmeldecode WHERE hash = ? AND ablauf > ? RETURNING verbindung_id",
                               (_pruefsumme(eingabe), jetzt)).fetchone()
            if zeile is not None:
                if client_id == CLAUDE_CLIENT:  # der feste Client braucht eine Zeile für die Verweise, die nie verfällt
                    db.execute("INSERT OR IGNORE INTO oauth_client (id, name, rueck, angelegt, hat_token)"
                               " VALUES (?, 'Claude', ?, ?, 1)", (client_id, json.dumps(RUECKSPRUENGE), jetzt))
                db.execute("INSERT INTO oauth_code (hash, client_id, verbindung_id, rueck, challenge, ablauf)"
                           " VALUES (?,?,?,?,?,?)",
                           (_pruefsumme(auth), client_id, zeile["verbindung_id"], rueck, challenge, jetzt + AUTH_DAUER))
        if zeile is None:
            self._fehleingaben.append(jetzt)
            raise AnmeldeFehler("falsch")
        return auth

    # ---- Tokens -----------------------------------------------------------------------------------------------

    def token(self, daten: dict) -> dict:
        """Token-Endpunkt: `authorization_code` mit PKCE oder `refresh_token` mit Rotation."""
        art = daten.get("grant_type") if isinstance(daten, dict) else None
        if art == "authorization_code":
            return self._mit_code(daten)
        if art == "refresh_token":
            return self._mit_refresh(daten)
        raise AnmeldeFehler("unsupported_grant_type")

    def _ausgeben(self, db, jetzt: float, client_id: str, verbindung_id: int, familie: str, seit: float) -> dict:
        access, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        for wert, art, dauer in ((access, "access", ACCESS_DAUER), (refresh, "refresh", REFRESH_DAUER)):
            db.execute("INSERT INTO oauth_token (hash, art, familie, client_id, verbindung_id, ablauf, seit)"
                       " VALUES (?,?,?,?,?,?,?)", (_pruefsumme(wert), art, familie, client_id, verbindung_id,
                                                   jetzt + dauer, seit))
        db.execute("UPDATE oauth_client SET hat_token = 1 WHERE id = ?", (client_id,))
        self._aufraeumen(db, jetzt)
        return {"access_token": access, "token_type": "Bearer", "expires_in": ACCESS_DAUER, "refresh_token": refresh}

    def _mit_code(self, daten: dict) -> dict:
        code, verifier = _text(daten, "code"), _text(daten, "code_verifier")
        client_id, rueck = _text(daten, "client_id"), _text(daten, "redirect_uri")
        pruef = base64.urlsafe_b64encode(hashlib.sha256(_bytes(verifier)).digest()).rstrip(b"=").decode()
        jetzt = self.jetzt()
        with self._schreiben() as db:
            z = db.execute("SELECT * FROM oauth_code WHERE hash = ? AND benutzt = 0 AND ablauf > ?",
                           (_pruefsumme(code), jetzt)).fetchone()
            if z is None or z["client_id"] != client_id or z["rueck"] != rueck \
                    or not hmac.compare_digest(pruef.encode(), z["challenge"].encode()):
                raise AnmeldeFehler("invalid_grant")
            db.execute("UPDATE oauth_code SET benutzt = 1 WHERE hash = ?", (z["hash"],))
            return self._ausgeben(db, jetzt, client_id, z["verbindung_id"], secrets.token_urlsafe(12), jetzt)

    def _mit_refresh(self, daten: dict) -> dict:
        """Jeder Refresh gilt einmal; wird ein verbrauchter erneut vorgelegt, ist die ganze Familie widerrufen."""
        refresh, client_id = _text(daten, "refresh_token"), _text(daten, "client_id")
        jetzt = self.jetzt()
        with self._schreiben() as db:
            z = db.execute("SELECT * FROM oauth_token WHERE hash = ? AND art = 'refresh' AND client_id = ?"
                           " AND widerrufen = 0 AND ablauf > ?", (_pruefsumme(refresh), client_id, jetzt)).fetchone()
            if z is not None and z["benutzt"]:
                db.execute("UPDATE oauth_token SET widerrufen = 1 WHERE familie = ?", (z["familie"],))
            elif z is not None:
                db.execute("UPDATE oauth_token SET benutzt = 1 WHERE hash = ?", (z["hash"],))
                return self._ausgeben(db, jetzt, client_id, z["verbindung_id"], z["familie"], z["seit"])
        raise AnmeldeFehler("invalid_grant")

    def zugang(self, access) -> int | None:
        """Verbindung zu einem gültigen Access-Token, sonst None; jeder Aufruf fragt die Datenbank."""
        if not isinstance(access, str) or not access:
            return None
        z = self.db.execute("SELECT verbindung_id FROM oauth_token WHERE hash = ? AND art = 'access'"
                            " AND widerrufen = 0 AND ablauf > ?", (_pruefsumme(access), self.jetzt())).fetchone()
        return None if z is None else z["verbindung_id"]

    # ---- Verbindungen der Person: Liste und Trennen (Teil B) --------------------------------------------------

    def _verbindung(self, event_id: int, person_id: int) -> int:
        return self.planer._eins("SELECT verbindung_id FROM personen WHERE event_id = ? AND id = ?",
                                 event_id, person_id)["verbindung_id"]

    def anmeldungen(self, event_id: int, person_id: int) -> list[dict]:
        """Je gültige Familie der eigenen Verbindung: Name des Clients, seit wann und zuletzt benutzt.

        „Zuletzt“ ist die Ausgabe des jüngsten Refresh (sein Ablauf minus 90 Tage); eine eigene Spalte braucht es nicht."""
        zeilen = self.db.execute(
            "SELECT t.familie, c.name, MIN(t.seit) AS seit, MAX(CASE WHEN t.art = 'refresh' THEN t.ablauf END) AS bis"
            " FROM oauth_token t JOIN oauth_client c ON c.id = t.client_id WHERE t.verbindung_id = ?"
            " AND t.widerrufen = 0 AND t.ablauf > ? GROUP BY t.familie ORDER BY seit, t.familie",
            (self._verbindung(event_id, person_id), self.jetzt())).fetchall()
        return [{"id": z["familie"], "name": z["name"], "seit": z["seit"],
                 "zuletzt": None if z["bis"] is None else z["bis"] - REFRESH_DAUER} for z in zeilen]

    def trennen(self, event_id: int, person_id: int, familie: str) -> bool:
        """Widerruft Access und Refresh der Familie, nur an der eigenen Verbindung; False, wenn es dort keine gibt."""
        verbindung_id = self._verbindung(event_id, person_id)
        with self._schreiben() as db:
            return db.execute("UPDATE oauth_token SET widerrufen = 1 WHERE familie = ? AND verbindung_id = ?"
                              " AND widerrufen = 0 AND ablauf > ?", (familie, verbindung_id, self.jetzt())).rowcount > 0

    def adresse_ersetzen(self, event_id: int, person_id: int) -> None:
        """Neuer Schlüssel der Verbindung: die alte Adresse gilt sofort nicht mehr; Kalender und Anmeldungen bleiben."""
        verbindung_id = self._verbindung(event_id, person_id)
        with self._schreiben() as db:
            db.execute("UPDATE verbindungen SET schluessel = ? WHERE id = ?", (secrets.token_urlsafe(24), verbindung_id))
