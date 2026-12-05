"""Start des Dienstes: python -m paula. Mit `python -m paula push-schluessel` entsteht ein Schlüssel für Mitteilungen."""
import sys

from aiohttp import web

from . import push

from .dienst import app_bauen
from .einstellungen import laden


def main() -> None:
    if sys.argv[1:] == ["push-schluessel"]:
        print(push.schluessel_erzeugen())  # gehört in die Einstellungen der Instanz (PAULA_PUSH_SCHLUESSEL), nie ins Repo
        return
    einstellungen = laden()
    web.run_app(app_bauen(einstellungen), host=einstellungen.host, port=einstellungen.port)


if __name__ == "__main__":
    main()
