"""Telegram-Meldung an den Betreiber, wenn jemand über /neu ein Event anlegt.

Datenschutz: In die Nachricht kommen nur Titel, Zeitraum, Name des Anlegers und Sprache des Events, nie die
E-Mail-Adresse oder der Link. Logregel: nur die Fehlerart oder der HTTP-Status, nie die URL (sie enthält das Token),
nie der Ausnahmetext und nie die Antwort von Telegram.
"""
from __future__ import annotations

import logging

import aiohttp

from . import texte
from .einstellungen import Einstellungen
from .mail import _datum

ZEITLIMIT = 10  # Sekunden für den ganzen Aufruf

_log = logging.getLogger("paula.melden")


def nachricht(einstellungen: Einstellungen, event: dict, name: str) -> str:
    """Text der Meldung in der Vorgabesprache der Instanz; Zeitraum wie in der Link-Mail."""
    sprache = texte.VORGABE
    von, bis = event["erster_tag"], event["letzter_tag"]
    zeitraum = (_datum(sprache, von) if von == bis else
                texte.text(sprache, "mail.zeitraum", von=_datum(sprache, von), bis=_datum(sprache, bis)))
    sprache_event = texte.text(sprache, f"app.sprache.{event['sprache']}")
    return texte.text(sprache, "melden.neu_event", titel=event["titel"], zeitraum=zeitraum, name=name,
                      sprache=sprache_event)


async def senden(einstellungen: Einstellungen, text: str) -> None:
    """Schickt den Text per sendMessage; Fehler landen als eine Logzeile, ohne Wiederholung."""
    if not einstellungen.telegram_bereit:
        return
    url = f"{einstellungen.telegram_adresse}/bot{einstellungen.telegram_token}/sendMessage"
    daten = {"chat_id": einstellungen.telegram_ziel, "text": text}
    if einstellungen.telegram_thema:
        daten["message_thread_id"] = einstellungen.telegram_thema
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=ZEITLIMIT)) as sitzung:
            async with sitzung.post(url, json=daten) as antwort:
                status = antwort.status
    except Exception as e:  # Netzfehler, Zeitüberschreitung: nur die Fehlerart
        _log.warning("Telegram-Meldung fehlgeschlagen: %s", type(e).__name__)
        return
    if status != 200:
        _log.warning("Telegram-Meldung fehlgeschlagen: HTTP %s", status)
