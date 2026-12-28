"""Belegprogramm für die Claude-Anmeldung (#78, AC-17): ein echtes MCP-Programm meldet sich an Paula an.

Läuft nicht unter pytest, sondern in einer Wegwerf-Umgebung mit dem MCP-Python-Paket; der Test
`test_anmeldung.py::test_belegprogramm_mit_mcp_sdk` startet es. Ablauf: Entdeckung und Registrierung macht das
Paket; die Adresse der Anmeldeseite gibt das Programm als Zeile `OEFFNEN <adresse>` aus, der Test öffnet sie im
Browser und gibt dort den Einmal-Code ein. Danach holt das Paket die Tokens, und das Programm ruft die Werkzeugliste,
ein lesendes und ein schreibendes Werkzeug auf. Am Ende steht eine Zeile `ERGEBNIS <json>`.

Aufruf: python mcp_beleg.py <adresse des Konnektors, …/mcp>
"""
import asyncio
import json
import sys

from mcp import Client
from mcp.client.oauth import BrowserAuth


def _text(ergebnis) -> str:
    return "".join(getattr(teil, "text", "") for teil in ergebnis.content)


def _fehler(ergebnis) -> bool:
    """Das Paket nennt das Feld ab Version 2 `is_error`, davor `isError`."""
    return bool(getattr(ergebnis, "is_error", getattr(ergebnis, "isError", False)))


async def beleg(adresse: str) -> dict:
    async def oeffnen(ziel: str) -> None:
        print("OEFFNEN", ziel, flush=True)

    auth = BrowserAuth("Paula-Beleg", open_url=oeffnen)
    async with Client(adresse, auth=auth) as client:
        werkzeuge = [w.name for w in (await client.list_tools()).tools]
        lesen = await client.call_tool("plan_lesen", {})
        schreiben = await client.call_tool("eintrag_anlegen", {"titel": "Schlitten leihen", "tag": "bald"})
    tokens = await auth.for_server(adresse).get_tokens()
    return {"werkzeuge": werkzeuge, "lesen": _text(lesen), "lesen_fehler": _fehler(lesen),
            "schreiben": _text(schreiben), "schreiben_fehler": _fehler(schreiben),
            "access_token": tokens.access_token}


if __name__ == "__main__":
    print("ERGEBNIS", json.dumps(asyncio.run(beleg(sys.argv[1]))), flush=True)
