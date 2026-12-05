"""Start des Dienstes: python -m paula"""
from aiohttp import web

from .dienst import app_bauen
from .einstellungen import laden


def main() -> None:
    einstellungen = laden()
    web.run_app(app_bauen(einstellungen), host=einstellungen.host, port=einstellungen.port)


if __name__ == "__main__":
    main()
