"""Bausteine für Tests der Claude-Anmeldung (#78): spricht wie Claude mit den Endpunkten des Dienstes.

Der Einmal-Code entsteht mit einer eigenen `Anmeldung` am selben Planer, also in derselben Datenbank wie der Dienst;
so braucht kein Test eine interne Variable der App. Alle Daten sind erfunden.
"""
from __future__ import annotations

import base64
import hashlib
import secrets
from urllib.parse import parse_qs, urlsplit

from paula.anmeldung import Anmeldung

RUECK = "https://claude.ai/api/mcp/auth_callback"
BASIS = "https://paula.example"


def pkce() -> tuple[str, str]:
    """(code_verifier, code_challenge) nach S256."""
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


async def registrieren(client, rueck: str = RUECK) -> str:
    antwort = await client.post("/register", json={
        "client_name": "Claude", "redirect_uris": [rueck], "token_endpoint_auth_method": "none",
        "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"]})
    assert antwort.status == 201, await antwort.text()
    return (await antwort.json())["client_id"]


def einmal_code(planer, event_id: int, person_id: int) -> str:
    return Anmeldung(planer).code_erzeugen(event_id, person_id)["code"]


def anfrage(client_id: str, challenge: str, rueck: str = RUECK, **mehr) -> dict:
    """Die Angaben einer Autorisierungsanfrage, wie Claude sie in der Adresse von /authorize schickt."""
    werte = {"response_type": "code", "client_id": client_id, "redirect_uri": rueck, "code_challenge": challenge,
             "code_challenge_method": "S256", "state": "zustand-1"}
    werte.update(mehr)
    return {k: v for k, v in werte.items() if v is not None}


async def code_holen(client, werte: dict, code: str) -> str:
    """Schickt das Formular der Anmeldeseite ab und gibt den Autorisierungs-Code aus der Weiterleitung zurück."""
    antwort = await client.post("/authorize", data={**werte, "code": code}, allow_redirects=False)
    assert antwort.status == 302, await antwort.text()
    ziel = urlsplit(antwort.headers["Location"])
    assert f"{ziel.scheme}://{ziel.netloc}{ziel.path}" == werte["redirect_uri"]
    angaben = parse_qs(ziel.query)
    assert angaben["state"] == [werte["state"]]
    return angaben["code"][0]


async def anmelden(client, planer, event_id: int, person_id: int, resource: str | None = None) -> dict:
    """Ganzer Weg von der Registrierung bis zum Token; gibt die Antwort von /token zurück."""
    client_id = await registrieren(client)
    verifier, challenge = pkce()
    werte = anfrage(client_id, challenge, resource=resource)
    assert (await client.get("/authorize", params=werte)).status == 200
    auth = await code_holen(client, werte, einmal_code(planer, event_id, person_id))
    daten = {"grant_type": "authorization_code", "code": auth, "code_verifier": verifier, "client_id": client_id,
             "redirect_uri": RUECK}
    if resource is not None:
        daten["resource"] = resource
    antwort = await client.post("/token", data=daten)
    assert antwort.status == 200, await antwort.text()
    return await antwort.json()


def direkt_anmelden(planer, event_id: int, person_id: int, name: str = "Claude") -> dict:
    """Ganzer Weg ohne HTTP, mit einer eigenen `Anmeldung` am selben Planer: -> Antwort von token() samt client_id.

    Für Oberflächentests, die eine schon bestehende Anmeldung brauchen (Teil B, #78)."""
    an = Anmeldung(planer)
    client_id = an.registrieren({"redirect_uris": [RUECK], "client_name": name})["client_id"]
    verifier, challenge = pkce()
    auth = an.autorisieren(an.code_erzeugen(event_id, person_id)["code"], client_id, RUECK, challenge)
    antwort = an.token({"grant_type": "authorization_code", "code": auth, "code_verifier": verifier,
                        "client_id": client_id, "redirect_uri": RUECK})
    return {**antwort, "client_id": client_id}


LISTE = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}


async def mcp_status(client, access: str) -> int:
    """Status eines Werkzeug-Abrufs am festen Konnektor mit diesem Access-Token (200 gültig, 401 nicht)."""
    return (await client.post("/mcp", json=LISTE, headers={"Authorization": f"Bearer {access}"})).status
