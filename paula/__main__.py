"""Start des Dienstes: python -m paula.

Dazu zwei Befehle für den Betrieb: `python -m paula push-schluessel` erzeugt einen Schlüssel für Mitteilungen,
`python -m paula sichern <ordner>` legt eine Sicherung der Datenbank in diesen Ordner.
"""
import sys

from aiohttp import web

from . import push, sichern, texte
from .dienst import app_bauen
from .einstellungen import laden


def main() -> None:
    if sys.argv[1:] == ["push-schluessel"]:
        print(push.schluessel_erzeugen())  # gehört in die Einstellungen der Instanz (PAULA_PUSH_SCHLUESSEL), nie ins Repo
        return
    einstellungen = laden()
    if len(sys.argv) == 3 and sys.argv[1] == "sichern":
        print(sichern.sichern(einstellungen.daten, sys.argv[2]))
        return
    if sys.argv[1:]:
        raise SystemExit(texte.text(texte.VORGABE, "betrieb.aufruf"))
    web.run_app(app_bauen(einstellungen), host=einstellungen.host, port=einstellungen.port)


if __name__ == "__main__":
    main()
