"""Fehler und Hänger vom Gerät (PWA-25, Issue #81): Annahme, Begrenzung und Aufbewahrung.

Das Gerät schreibt technische Ereignisse auf („Anfrage 12 s lang ohne Antwort“, „Fehler im Skript“) und schickt sie
an `POST /api/geraetelog`. Nie dabei: Namen, Einträge, Notizen, Suchtexte, E-Mail-Adressen, Zugangs-Links. Das Gerät
kürzt schon vor dem Schreiben (`web/spur.js`); hier gilt zusätzlich eine feste Liste: nur bekannte Arten von
Ereignissen, nur bekannte Felder, jedes in fester Form; alles andere wird verworfen, nicht gespeichert.
Gelesen wird es auf dem Server mit `betrieb/geraetelog.sh`.
"""
from __future__ import annotations

import json
import re
import sqlite3

TAGE = 60  # so lange bleibt ein Ereignis, gezählt ab Empfang (nicht ab der Uhr des Geräts)
KOERPER_MAX = 64 * 1024  # größte Anfrage in Bytes
JE_ANFRAGE = 200  # Zeilen je Anfrage
JE_GERAET = 2000  # so viele Zeilen behält ein Gerät, die neuesten
INSGESAMT = 100_000  # so viele Zeilen insgesamt; darüber fallen die ältesten weg
ANFRAGEN_JE_STUNDE = 60  # je Gerät
ANFRAGEN_GESAMT_JE_STUNDE = 3000  # alle Geräte zusammen

ARTEN = ("start", "req", "error", "rejection", "stuck", "unstuck", "online", "offline", "shown", "hidden", "screen")
GERAET = re.compile(r"^[A-Za-z0-9-]{8,64}$")

_E_MAIL = re.compile(r"\S*@\S*")
_ADRESSE = re.compile(r"[a-z][a-z0-9+.-]*://\S*", re.I)
_PFAD = re.compile(r"(^|\s|\()/\S*")
_LANG = re.compile(r"[A-Za-z0-9_-]{16,}")
_ZITAT = re.compile(r'"[^"]*"|\'[^\']*\'|`[^`]*`')
_ENGINE = ("TypeError", "ReferenceError", "SyntaxError", "RangeError", "EvalError", "URIError", "DOMException")


def kurz(text, grenze: int = 80) -> str:
    """Ein Fehlertext ohne alles, was Inhalt sein könnte: Anführungen, Adressen, Pfade, E-Mail-Adressen, lange Kennungen."""
    text = _ZITAT.sub("…", str(text))
    text = _ADRESSE.sub("…", text)
    text = _E_MAIL.sub("…", text)
    text = _PFAD.sub(lambda m: m.group(1) + "…", text)
    text = _LANG.sub("…", text)
    return " ".join(text.split())[:grenze]


_KLASSE = re.compile(r"\b((?:[A-Z][A-Za-z]{0,30})?Error)\b")
_BEKANNT = re.compile(
    r"[A-Za-z_$][\w$.]{0,40} is not (?:a function|defined|an object|iterable|a constructor)"
    r"|Cannot (?:read|set) properties of (?:undefined|null)|Failed to fetch|Load failed|Script error"
    r"|NetworkError when attempting to fetch resource|ResizeObserver loop[a-z ]{0,40}|Out of memory"
    r"|Maximum call stack size exceeded|Zeitgrenze")


def fehlertext(wert) -> str | None:
    """Von einem Fehlertext bleiben nur die Art des Fehlers (`TypeError`) und eine bekannte Standardwendung des Browsers
    („Failed to fetch“); alles andere fällt weg, denn freier Text kann Inhalte enthalten, und verrutschte Anführungszeichen
    machen jedes Herausschneiden unsicher. Das Gerät kürzt ebenso (`spur.js`, `fehlertext`)."""
    if not isinstance(wert, str):
        return None
    text = re.sub(r"\"[^\"]*\"|'[^']*'|`[^`]*`|“[^”]*”|‘[^’]*’", "", wert[:2000])
    text = _ADRESSE.sub("", text)
    text = _E_MAIL.sub("", text)
    text = _LANG.sub("", text)
    klasse, bekannt = _KLASSE.search(text), _BEKANNT.search(text)
    return ": ".join(m.group(0) for m in (klasse, bekannt) if m)[:120] or None


def ansicht(pfad) -> str:
    """Eine Adresse als Ansicht: ohne Schlüssel, Nummern und Suchangaben. `/api/e/<schlüssel>/eintraege/7?q=…` → `/api/e/*/eintraege`."""
    teile = str(pfad).split("?")[0].split("#")[0].split("/")
    rein = lambda s: re.sub(r"[^A-Za-z0-9_.-]", "", s)[:20]  # noqa: E731
    if teile[:3] == ["", "api", "e"]:
        return "/".join(["/api/e/*"] + [rein(s) for s in teile[4:5]]).rstrip("/")
    if teile[:2] == ["", "e"]:
        return "/e/*"
    if teile[:2] in (["", "api"], ["", "app"], ["", "web"]):
        return "/".join(rein(s) for s in teile[:3]) if len(teile) > 2 else "/".join(teile)
    return "?"


def _zahl(wert, hoechstens=10**9):
    return wert if type(wert) is int and 0 <= wert <= hoechstens else None


def _wahr(wert):
    return wert if isinstance(wert, bool) else None


def _wort(wert):
    return wert if isinstance(wert, str) and re.fullmatch(r"[a-z0-9:_-]{1,24}", wert) else None


def _ergebnis(wert):
    return wert if isinstance(wert, str) and re.fullmatch(r"ok|net|zeit|[1-5]\d\d", wert) else None


def _fundstelle(wert):
    return wert if isinstance(wert, str) and re.fullmatch(r"[\w.-]{1,40}:\d{0,6}", wert) else None


def _offene(wert):
    if not isinstance(wert, list):
        return None
    return [f"{ansicht(a)} {kurz(b, 12)}" for a, _, b in (str(x).partition(" ") for x in wert[:5])]


# Je Feld die Prüfung; was nicht besteht, wird weggelassen. Textfelder laufen immer durch `kurz`/`ansicht`.
_FELDER = {
    "v": lambda x: kurz(x, 30) if isinstance(x, str) else None, "online": _wahr, "standalone": _wahr, "sw": _wahr,
    "w": _wort, "ms": lambda x: _zahl(x, 86_400_000), "r": _ergebnis, "p": lambda x: ansicht(x) if isinstance(x, str) else None,
    "m": fehlertext, "at": _fundstelle, "open": _offene,
}


def pruefen(koerper) -> tuple[str, list[dict]] | None:
    """Gerätekennung und gültige Zeilen, oder `None`, wenn die Anfrage ihre Form verfehlt (dann wird nichts gespeichert)."""
    if not isinstance(koerper, dict) or set(koerper) != {"geraet", "zeilen"}:
        return None
    geraet, zeilen = koerper["geraet"], koerper["zeilen"]
    if not (isinstance(geraet, str) and GERAET.fullmatch(geraet) and isinstance(zeilen, list) and 1 <= len(zeilen) <= JE_ANFRAGE):
        return None
    sauber = []
    for z in zeilen:
        if not (isinstance(z, dict) and {"s", "t", "k"} <= set(z) <= {"s", "t", "k", "d"}
                and _zahl(z["s"], 2**53) is not None and _zahl(z["t"], 2**53) is not None and isinstance(z["k"], str)
                and isinstance(z.get("d", {}), dict)):
            return None
        if z["k"] not in ARTEN:
            continue  # eine Art, die es nicht gibt: nicht speichern
        daten = {k: w for k, f in _FELDER.items() if (w := f(z.get("d", {}).get(k))) is not None}
        sauber.append({"s": z["s"], "t": z["t"], "k": z["k"], "d": daten})
    return geraet, sauber


def annehmen(db: sqlite3.Connection, geraet: str, zeilen: list[dict], jetzt: int) -> None:
    """Schreibt die Zeilen (eine schon vorhandene Nummer zählt nicht doppelt) und hält die Grenzen je Gerät und insgesamt ein."""
    db.execute("BEGIN")
    try:
        db.executemany(
            "INSERT OR IGNORE INTO geraetelog (geraet, seq, am, art, daten, empfangen) VALUES (?, ?, ?, ?, ?, ?)",
            [(geraet, z["s"], z["t"], z["k"], json.dumps(z["d"], ensure_ascii=False) if z.get("d") else None, jetzt) for z in zeilen])
        db.execute("DELETE FROM geraetelog WHERE geraet = ? AND seq NOT IN "
                   "(SELECT seq FROM geraetelog WHERE geraet = ? ORDER BY seq DESC LIMIT ?)", (geraet, geraet, JE_GERAET))
        zu_viel = db.execute("SELECT COUNT(*) FROM geraetelog").fetchone()[0] - INSGESAMT
        if zu_viel > 0:
            db.execute("DELETE FROM geraetelog WHERE rowid IN (SELECT rowid FROM geraetelog ORDER BY empfangen, rowid LIMIT ?)", (zu_viel,))
        db.execute("COMMIT")
    except sqlite3.Error:
        db.execute("ROLLBACK")
        raise


def aufraeumen(db: sqlite3.Connection, jetzt: int) -> int:
    """Löscht, was länger als `TAGE` her angekommen ist; gibt die Zahl der gelöschten Zeilen zurück."""
    return db.execute("DELETE FROM geraetelog WHERE empfangen < ?", (jetzt - TAGE * 24 * 3600 * 1000,)).rowcount
