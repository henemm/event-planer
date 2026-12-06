"""Datensicherung der SQLite-Datei: `python -m paula sichern <ordner>` (täglich vom Systemdienst, siehe docs/betrieb.md).

Eine bloße Kopie der Datei im laufenden Betrieb kann unbrauchbar sein; deshalb über die Backup-Schnittstelle von SQLite,
geprüft mit `integrity_check`. Je Tag eine Datei `paula-<datum>.sqlite`; die neuesten `BEHALTEN` bleiben liegen.
"""
from __future__ import annotations

import urllib.request

import sqlite3
from datetime import date
from pathlib import Path

from . import texte

BEHALTEN = 14


def sichern(quelle: str, ordner: str, heute: date | None = None, behalten: int = BEHALTEN) -> Path:
    if not Path(quelle).is_file():
        raise SystemExit(texte.text(texte.VORGABE, "betrieb.daten_fehlen", pfad=quelle))
    ziel_ordner = Path(ordner)
    ziel_ordner.mkdir(parents=True, exist_ok=True, mode=0o700)
    ziel = ziel_ordner / f"paula-{(heute or date.today()).isoformat()}.sqlite"
    neu = ziel.with_suffix(".neu")
    neu.unlink(missing_ok=True)
    von = sqlite3.connect(quelle)  # liest nur; im WAL-Modus braucht auch Lesen Schreibrecht an der Datei -shm
    nach = sqlite3.connect(neu)
    try:
        von.backup(nach)
        ergebnis = nach.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        von.close()
        nach.close()
    if ergebnis != "ok":
        neu.unlink(missing_ok=True)
        raise SystemExit(texte.text(texte.VORGABE, "betrieb.sicherung_kaputt", ergebnis=ergebnis))
    neu.chmod(0o600)
    neu.replace(ziel)
    for alt in sorted(ziel_ordner.glob("paula-*.sqlite"))[:-behalten]:
        alt.unlink()
    return ziel


def melden(adresse: str) -> None:
    """Der Überwachung sagen, dass die Sicherung gelungen ist (PAULA_SICHERUNG_MELDEN); ohne Adresse geschieht nichts.

    Nur der Erfolg wird gemeldet: Bleibt der Aufruf aus, schlägt die Überwachung Alarm.
    """
    if not adresse:
        return
    if not adresse.startswith("https://"):
        raise SystemExit(texte.text(texte.VORGABE, "betrieb.melden_adresse"))
    with urllib.request.urlopen(adresse, timeout=20) as antwort:
        antwort.read()
