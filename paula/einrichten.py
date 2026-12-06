"""Einrichten einer Instanz: `python -m paula schluessel <datei>` trägt die Schlüssel in die Einstellungsdatei ein.

Gefüllt werden nur leere Zeilen `NAME=` (auch `NAME=""` oder `NAME=''`); vorhandene Werte bleiben unangetastet. Die Schlüssel erscheinen nie auf dem
Bildschirm (und damit nicht im Verlauf der Shell oder im Protokoll), die Ausgabe nennt nur die Namen.
"""
from __future__ import annotations

import os
import re
import secrets
from pathlib import Path

from . import push, texte

ERZEUGER = {
    "PAULA_BETREIBER_SCHLUESSEL": lambda: secrets.token_urlsafe(32),
    "PAULA_PUSH_SCHLUESSEL": push.schluessel_erzeugen,
}


def schluessel_eintragen(pfad: str) -> str:
    """Leere Schlüsselzeilen füllen; gibt die Meldung zurück, welche Namen eingetragen wurden."""
    # Ein Verweis (Symlink) bleibt Verweis: geschrieben wird die Datei, auf die er zeigt.
    datei = Path(os.path.realpath(pfad))
    if not datei.is_file():
        raise SystemExit(texte.text(texte.VORGABE, "betrieb.schluessel.datei", pfad=pfad))
    # Zeilenenden unverändert lassen (auch CRLF).
    with open(datei, encoding="utf-8", newline="") as quelle:
        inhalt = quelle.read()
    for name in ERZEUGER:
        if not re.search(rf"^{name}=", inhalt, re.MULTILINE):
            raise SystemExit(texte.text(texte.VORGABE, "betrieb.schluessel.fehlt", name=name))
    eingetragen = []
    for name, erzeuger in ERZEUGER.items():
        leer = re.compile(rf"^{name}=[ \t]*(?:\"\"|'')?[ \t]*(\r?)$", re.MULTILINE)
        if leer.search(inhalt):
            inhalt = leer.sub(lambda treffer: f"{name}={erzeuger()}{treffer.group(1)}", inhalt, count=1)
            eingetragen.append(name)
    if not eingetragen:
        return texte.text(texte.VORGABE, "betrieb.schluessel.nichts")
    # Über eine Nachbardatei schreiben (Rechte 600 von Anfang an), dann austauschen: nie eine halbe Datei.
    alt = datei.stat()
    neu = datei.with_name(datei.name + ".neu")
    kennung = os.open(neu, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(kennung, "w", encoding="utf-8", newline="") as ziel:
            ziel.write(inhalt)
        os.chmod(neu, alt.st_mode & 0o777)
        if (os.stat(neu).st_uid, os.stat(neu).st_gid) != (alt.st_uid, alt.st_gid):
            os.chown(neu, alt.st_uid, alt.st_gid)
        os.replace(neu, datei)
    except BaseException:
        neu.unlink(missing_ok=True)
        raise
    return texte.text(texte.VORGABE, "betrieb.schluessel.gesetzt", namen=", ".join(eingetragen))
