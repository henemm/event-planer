"""Einstellungen der Instanz. Sie kommen aus der Umgebung, nie aus dem Repo."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Einstellungen:
    daten: str = "paula.sqlite"  # PAULA_DATEN: Pfad der SQLite-Datei
    host: str = "127.0.0.1"  # PAULA_HOST
    port: int = 8717  # PAULA_PORT
    adresse: str = ""  # PAULA_ADRESSE: öffentliche Adresse der Instanz, ohne Schrägstrich am Ende
    betreiber_schluessel: str = ""  # PAULA_BETREIBER_SCHLUESSEL: ohne ihn ist die Betreiber-Schnittstelle gesperrt
    push_schluessel: str = ""  # PAULA_PUSH_SCHLUESSEL: privater Schlüssel für Mitteilungen (python -m paula push-schluessel); ohne ihn keine Erinnerungen
    push_kontakt: str = ""  # PAULA_PUSH_KONTAKT: Ansprechadresse für die Push-Dienste der Browser, als mailto:… oder https://…


def laden(umgebung=None) -> Einstellungen:
    u = os.environ if umgebung is None else umgebung
    vorgabe = Einstellungen()
    return Einstellungen(
        daten=u.get("PAULA_DATEN", vorgabe.daten),
        host=u.get("PAULA_HOST", vorgabe.host),
        port=int(u.get("PAULA_PORT", vorgabe.port)),
        adresse=u.get("PAULA_ADRESSE", "").rstrip("/"),
        betreiber_schluessel=u.get("PAULA_BETREIBER_SCHLUESSEL", ""),
        push_schluessel=u.get("PAULA_PUSH_SCHLUESSEL", ""),
        push_kontakt=u.get("PAULA_PUSH_KONTAKT", ""),
    )
