"""Start des Dienstes: python -m paula.

Dazu Befehle für den Betrieb: `python -m paula schluessel <datei>` trägt die zwei Schlüssel der Instanz in ihre
Einstellungsdatei ein, ohne sie anzuzeigen; `python -m paula push-schluessel` gibt einen Schlüssel für Mitteilungen aus;
`python -m paula sichern <ordner>` legt eine Sicherung der Datenbank in diesen Ordner.
"""
import logging
import sys

from aiohttp import web

from . import einrichten, push, sichern, texte
from .dienst import app_bauen
from .einstellungen import laden


def main() -> None:
    if sys.argv[1:] == ["push-schluessel"]:
        print(push.schluessel_erzeugen())  # gehört in die Einstellungen der Instanz (PAULA_PUSH_SCHLUESSEL), nie ins Repo
        return
    if len(sys.argv) == 3 and sys.argv[1] == "schluessel":
        print(einrichten.schluessel_eintragen(sys.argv[2]))  # nennt nur, was eingetragen wurde, nie die Schlüssel selbst
        return
    einstellungen = laden()
    if len(sys.argv) == 3 and sys.argv[1] == "sichern":
        print(sichern.sichern(einstellungen.daten, sys.argv[2]))
        sichern.melden(einstellungen.sicherung_melden)  # erst nach der geprüften Sicherung; scheitert sie, bleibt die Meldung aus
        return
    if sys.argv[1:]:
        raise SystemExit(texte.text(texte.VORGABE, "betrieb.aufruf"))
    # Nur die Telegram-Meldung auch im Erfolgsfall ins Log; das Zugriffslog bleibt aus (Adressen enthalten Schlüssel).
    melden_log = logging.getLogger("paula.melden")
    melden_log.setLevel(logging.INFO)
    melden_log.addHandler(logging.StreamHandler())
    web.run_app(app_bauen(einstellungen), host=einstellungen.host, port=einstellungen.port)


if __name__ == "__main__":
    main()
