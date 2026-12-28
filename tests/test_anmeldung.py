"""Anmeldung für Claude per OAuth 2.1 mit Einmal-Code (#78, Teil A1). Alle Daten sind erfunden."""
import base64
import hashlib
import re
import secrets

import pytest

from paula.anmeldung import Anmeldung, AnmeldeFehler

RUECK = "https://claude.ai/api/mcp/auth_callback"
RUECK_NEU = "https://claude.com/api/mcp/auth_callback"
START = 1_800_000_000.0
STUNDE, TAG = 3600, 86400
ALPHABET_OHNE_VERWECHSLUNG = set("ABCDEFGHJKMNPQRSTUVWXYZ23456789")


class Uhr:
    """Stellbare Uhr in Sekunden seit 1970."""

    def __init__(self):
        self.t = START

    def __call__(self):
        return self.t


def fehler(code):
    return pytest.raises(AnmeldeFehler, match=f"^{code}$")


def pkce():
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


def verbindung_von(planer, event_id, person_id) -> int:
    return planer.db.execute("SELECT verbindung_id FROM personen WHERE event_id = ? AND id = ?",
                             (event_id, person_id)).fetchone()[0]


def registrieren(an, name="Claude"):
    return an.registrieren({"redirect_uris": [RUECK], "client_name": name})["client_id"]


def anmelden(an, event_id, person_id, client_id=None) -> dict:
    """Ganzer Weg: Registrierung, Einmal-Code, Autorisierung, Token. -> Antwort von token() samt client_id."""
    client_id = client_id or registrieren(an)
    code = an.code_erzeugen(event_id, person_id)["code"]
    verifier, challenge = pkce()
    auth = an.autorisieren(code, client_id, RUECK, challenge)
    antwort = an.token({"grant_type": "authorization_code", "code": auth, "code_verifier": verifier,
                        "client_id": client_id, "redirect_uri": RUECK})
    return {**antwort, "client_id": client_id}


@pytest.fixture
def an(fest):
    planer, event, wer = fest
    uhr = Uhr()
    return Anmeldung(planer, jetzt=uhr), uhr, planer, event, wer


# ---- Einmal-Code (AC-2, AC-3) -----------------------------------------------------------------------------------

def test_einmal_code_gilt_einmal_und_kurz(an):
    # AC-2: GIVEN ein Einmal-Code / WHEN er eingelöst wird / THEN gelingt es genau einmal innerhalb von 10 Minuten;
    # ein zweiter, ein falscher und ein abgelaufener Code werden abgelehnt; je Verbindung höchstens ein offener Code.
    a, uhr, planer, event, wer = an
    client_id = registrieren(a)
    _, challenge = pkce()
    neu = a.code_erzeugen(event["id"], wer["Ida"])
    assert len(neu["code"]) == 8 and set(neu["code"]) <= ALPHABET_OHNE_VERWECHSLUNG
    assert neu["gueltig_bis"] == START + 600
    assert isinstance(a.autorisieren(neu["code"], client_id, RUECK, challenge), str)
    with fehler("falsch"):
        a.autorisieren(neu["code"], client_id, RUECK, challenge)  # zweites Mal
    with fehler("falsch"):
        a.autorisieren("ABCDEFGH" if neu["code"] != "ABCDEFGH" else "HGFEDCBA", client_id, RUECK, challenge)
    # Abgelaufen nach 10 Minuten
    alt = a.code_erzeugen(event["id"], wer["Karl"])["code"]
    uhr.t += 601
    with fehler("falsch"):
        a.autorisieren(alt, client_id, RUECK, challenge)
    # Ein neuer Code ersetzt den alten derselben Verbindung
    erster = a.code_erzeugen(event["id"], wer["Tom"])["code"]
    zweiter = a.code_erzeugen(event["id"], wer["Tom"])["code"]
    with fehler("falsch"):
        a.autorisieren(erster, client_id, RUECK, challenge)
    assert isinstance(a.autorisieren(zweiter, client_id, RUECK, challenge), str)
    offen = planer.db.execute("SELECT COUNT(*) FROM anmeldecode WHERE verbindung_id = ?",
                              (verbindung_von(planer, event["id"], wer["Tom"]),)).fetchone()[0]
    assert offen <= 1
    with pytest.raises(Exception):
        a.code_erzeugen(event["id"], 999)  # unbekannte Person


def test_autorisieren_prueft_client_ruecksprung_und_challenge(an):
    # Teil von AC-6 im Speicher: Rücksprung exakt, Client bekannt, S256-Challenge in gültiger Form; ein abgelehnter
    # Versuch verbraucht den Einmal-Code nicht.
    a, uhr, planer, event, wer = an
    client_id = registrieren(a)
    _, challenge = pkce()
    code = a.code_erzeugen(event["id"], wer["Ida"])["code"]
    for falsch in ((client_id, RUECK + "/", challenge), (client_id, RUECK_NEU, challenge),
                   ("unbekannt", RUECK, challenge), (client_id, RUECK, "zu-kurz"), (client_id, RUECK, "")):
        with fehler("invalid_request|invalid_client"):
            a.autorisieren(code, *falsch)
    assert isinstance(a.autorisieren(code, client_id, RUECK, challenge), str)


def test_bremse_bei_fehleingaben(an):
    # AC-3: GIVEN zehn Fehleingaben innerhalb einer Minute / WHEN danach ein richtiger Code eingegeben wird /
    # THEN wird auch er mit Wartehinweis abgelehnt, und nach Ablauf der Minute geht es wieder.
    a, uhr, planer, event, wer = an
    client_id = registrieren(a)
    _, challenge = pkce()
    code = a.code_erzeugen(event["id"], wer["Ida"])["code"]
    for _ in range(10):
        uhr.t += 1
        with fehler("falsch"):
            a.autorisieren("ZZZZZZZZ", client_id, RUECK, challenge)
    with fehler("bremse"):
        a.autorisieren(code, client_id, RUECK, challenge)
    uhr.t += 61
    assert isinstance(a.autorisieren(code, client_id, RUECK, challenge), str)


# ---- Tokens (AC-4, AC-7) ----------------------------------------------------------------------------------------

def test_token_gilt_eine_stunde_refresh_90_tage(an):
    a, uhr, planer, event, wer = an
    t = anmelden(a, event["id"], wer["Ida"])
    v = verbindung_von(planer, event["id"], wer["Ida"])
    assert t["token_type"] == "Bearer" and t["expires_in"] == STUNDE
    assert a.zugang(t["access_token"]) == v
    assert a.zugang(t["refresh_token"]) is None  # ein Refresh ist kein Zugang
    for leer in (None, "", "unbekannt"):
        assert a.zugang(leer) is None
    uhr.t += STUNDE + 1
    assert a.zugang(t["access_token"]) is None
    uhr.t = START + 89 * TAG
    neu = a.token({"grant_type": "refresh_token", "refresh_token": t["refresh_token"], "client_id": t["client_id"]})
    assert a.zugang(neu["access_token"]) == v
    uhr.t = START + 89 * TAG + 91 * TAG
    with fehler("invalid_grant"):
        a.token({"grant_type": "refresh_token", "refresh_token": neu["refresh_token"], "client_id": t["client_id"]})


def test_token_verlangt_pkce_und_gleichen_client(an):
    a, uhr, planer, event, wer = an
    client_id, anderer = registrieren(a), registrieren(a, "Anderer")
    verifier, challenge = pkce()
    felder = lambda auth, **mehr: {"grant_type": "authorization_code", "code": auth, "code_verifier": verifier,
                                   "client_id": client_id, "redirect_uri": RUECK, **mehr}
    for falsch in ({"code_verifier": pkce()[0]}, {"client_id": anderer}, {"redirect_uri": RUECK_NEU}):
        auth = a.autorisieren(a.code_erzeugen(event["id"], wer["Ida"])["code"], client_id, RUECK, challenge)
        with fehler("invalid_grant"):
            a.token(felder(auth, **falsch))
    auth = a.autorisieren(a.code_erzeugen(event["id"], wer["Ida"])["code"], client_id, RUECK, challenge)
    uhr.t += 301  # Autorisierungs-Code gilt 5 Minuten
    with fehler("invalid_grant"):
        a.token(felder(auth))
    auth = a.autorisieren(a.code_erzeugen(event["id"], wer["Ida"])["code"], client_id, RUECK, challenge)
    assert a.zugang(a.token(felder(auth))["access_token"])
    with fehler("invalid_grant"):
        a.token(felder(auth))  # einmalig
    with fehler("unsupported_grant_type"):
        a.token({"grant_type": "password"})
    with fehler("invalid_request"):
        a.token({"grant_type": "authorization_code"})


def test_refresh_wiederverwendung_widerruft_familie(an):
    # AC-7 (Test 2): GIVEN ein ausgegebener Refresh / WHEN er zweimal vorgelegt wird / THEN ist beim zweiten Mal die
    # ganze Familie widerrufen und ihr Access gilt nicht mehr; eine andere Familie derselben Verbindung bleibt.
    a, uhr, planer, event, wer = an
    t = anmelden(a, event["id"], wer["Ida"])
    andere = anmelden(a, event["id"], wer["Ida"])
    felder = {"grant_type": "refresh_token", "refresh_token": t["refresh_token"], "client_id": t["client_id"]}
    neu = a.token(felder)
    assert neu["refresh_token"] != t["refresh_token"] and a.zugang(neu["access_token"])
    with fehler("invalid_grant"):
        a.token(felder)
    assert a.zugang(neu["access_token"]) is None and a.zugang(t["access_token"]) is None
    with fehler("invalid_grant"):
        a.token({**felder, "refresh_token": neu["refresh_token"]})
    assert a.zugang(andere["access_token"]) == verbindung_von(planer, event["id"], wer["Ida"])


def test_nur_pruefsummen_gespeichert(an):
    # AC-4: GIVEN die Datenbank nach Anmeldungen / WHEN ihr gesamter Inhalt durchsucht wird / THEN steht kein Code,
    # Access- oder Refresh-Token im Klartext darin, nur SHA-256.
    a, uhr, planer, event, wer = an
    client_id = registrieren(a)
    verifier, challenge = pkce()
    einmal = a.code_erzeugen(event["id"], wer["Ida"])["code"]
    auth = a.autorisieren(einmal, client_id, RUECK, challenge)
    t = a.token({"grant_type": "authorization_code", "code": auth, "code_verifier": verifier,
                 "client_id": client_id, "redirect_uri": RUECK})
    offen = a.code_erzeugen(event["id"], wer["Karl"])["code"]
    inhalt = "\n".join(planer.db.iterdump())
    geheim = (einmal, offen, auth, t["access_token"], t["refresh_token"])
    for wert in geheim:
        assert wert not in inhalt
    for wert in (offen, t["access_token"], t["refresh_token"]):
        assert hashlib.sha256(wert.encode()).hexdigest() in inhalt


# ---- Registrierung --------------------------------------------------------------------------------------------

def test_registrieren_nur_erlaubte_ruecksprunge(an):
    # Teil von AC-5 im Speicher: claude.ai und claude.com; Loopback nur mit Einstellung; sonst invalid_redirect_uri.
    a, uhr, planer, event, wer = an
    for gut in ([RUECK], [RUECK_NEU], [RUECK, RUECK_NEU]):
        antwort = a.registrieren({"redirect_uris": gut, "client_name": "Claude"})
        assert antwort["redirect_uris"] == gut and antwort["token_endpoint_auth_method"] == "none"
    for falsch in (["https://claude.ai/api/mcp/auth_callback/"], ["http://claude.ai/api/mcp/auth_callback"],
                   ["https://claude.ai:444/api/mcp/auth_callback"], ["https://evil.example/cb"],
                   ["http://127.0.0.1:5555/callback"], ["http://localhost:5555/callback"], [], [RUECK, "x"]):
        with fehler("invalid_redirect_uri"):
            a.registrieren({"redirect_uris": falsch})
    with fehler("invalid_client_metadata"):
        a.registrieren({"client_name": "ohne"})
    loop = Anmeldung(planer, jetzt=uhr, loopback=True)
    for gut in (["http://127.0.0.1:5555/callback"], ["http://localhost:33418/cb"]):
        assert loop.registrieren({"redirect_uris": gut})["redirect_uris"] == gut
    for falsch in (["http://127.0.0.2:5555/callback"], ["https://127.0.0.1.evil.example/cb"], ["http://localhost/cb"]):
        with fehler("invalid_redirect_uri"):
            loop.registrieren({"redirect_uris": falsch})


# ---- Aufräumen (AC-20) ----------------------------------------------------------------------------------------

def _zahl(planer, tabelle):
    return planer.db.execute(f"SELECT COUNT(*) FROM {tabelle}").fetchone()[0]


@pytest.mark.parametrize("ausloeser", ["code", "registrieren"])
def test_aufraeumen_abgelaufener_eintraege(an, ausloeser):
    # AC-20 (Test 8): GIVEN abgelaufene Einmal-Codes, Autorisierungs-Codes und Tokens sowie eine Registrierung, die
    # seit über 24 Stunden nie zu einem Token geführt hat / WHEN ein neuer Einmal-Code oder eine Registrierung angelegt
    # wird / THEN sind diese Einträge gelöscht, gültige bleiben.
    a, uhr, planer, event, wer = an
    benutzt = anmelden(a, event["id"], wer["Ida"])
    nie = registrieren(a, "Nie benutzt")
    _, challenge = pkce()
    a.autorisieren(a.code_erzeugen(event["id"], wer["Karl"])["code"], benutzt["client_id"], RUECK, challenge)
    a.code_erzeugen(event["id"], wer["Tom"])
    assert (_zahl(planer, "anmeldecode"), _zahl(planer, "oauth_code"), _zahl(planer, "oauth_token")) == (1, 2, 2)
    uhr.t += 25 * STUNDE
    frisch = registrieren(a, "Frisch")  # jung, darf bleiben
    if ausloeser == "code":
        a.code_erzeugen(event["id"], wer["Lea"])
    else:
        registrieren(a, "Auslöser")
    clients = {z[0] for z in planer.db.execute("SELECT id FROM oauth_client")}
    assert benutzt["client_id"] in clients and frisch in clients and nie not in clients
    assert _zahl(planer, "oauth_code") == 0
    assert _zahl(planer, "anmeldecode") == (1 if ausloeser == "code" else 0)
    arten = [z[0] for z in planer.db.execute("SELECT art FROM oauth_token")]
    assert arten == ["refresh"]  # der abgelaufene Access ist weg, der Refresh gilt noch
    assert a.token({"grant_type": "refresh_token", "refresh_token": benutzt["refresh_token"],
                    "client_id": benutzt["client_id"]})["access_token"]
    # Auch widerrufene Tokens verschwinden nach ihrem Ablauf.
    uhr.t += 91 * TAG
    a.code_erzeugen(event["id"], wer["Lea"])
    assert _zahl(planer, "oauth_token") == 0


def test_aufraeumen_behaelt_client_der_einmal_ein_token_bekam(an):
    # AC-20: Gelöscht werden nur Registrierungen, die NIE zu einem Token geführt haben; ein Client, dessen Tokens
    # abgelaufen und aufgeräumt sind, bleibt auch nach über 24 Stunden.
    a, uhr, planer, event, wer = an
    benutzt = anmelden(a, event["id"], wer["Ida"])
    uhr.t += 91 * TAG
    a.code_erzeugen(event["id"], wer["Karl"])
    assert _zahl(planer, "oauth_token") == 0
    clients = {z[0] for z in planer.db.execute("SELECT id FROM oauth_client")}
    assert benutzt["client_id"] in clients


# ---- Einstellungen -------------------------------------------------------------------------------------------

def test_einstellungen_anmeldung_vorgabe_aus():
    from paula.einstellungen import laden
    vorgabe = laden({})
    assert vorgabe.anmeldung is False and vorgabe.anmeldung_loopback is False
    an = laden({"PAULA_ANMELDUNG": "1", "PAULA_ANMELDUNG_LOOPBACK": "1"})
    assert an.anmeldung is True and an.anmeldung_loopback is True
    aus = laden({"PAULA_ANMELDUNG": "0", "PAULA_ANMELDUNG_LOOPBACK": ""})
    assert aus.anmeldung is False and aus.anmeldung_loopback is False


# ---- Befunde der Gegenprüfung (F001–F003) --------------------------------------------------------------------

def test_loopback_nur_exakt_und_mit_gueltigem_port(an):
    # F001: kein angehängter Zeilenumbruch, nur ASCII-Ziffern, Port 1 bis 65535.
    a, uhr, planer, event, wer = an
    loop = Anmeldung(planer, jetzt=uhr, loopback=True)
    for falsch in ("http://127.0.0.1:80/x\n", "http://127.0.0.1:\u0665\u0665/x", "http://localhost:99999/x",
                   "http://localhost:0/x"):
        with fehler("invalid_redirect_uri"):
            loop.registrieren({"redirect_uris": [falsch]})
    assert loop.registrieren({"redirect_uris": ["http://127.0.0.1:65535/x"]})["redirect_uris"]


def test_challenge_ohne_angehaengten_zeilenumbruch(an):
    # F002: eine Challenge mit angehängtem Zeilenumbruch gilt nicht.
    a, uhr, planer, event, wer = an
    client_id = registrieren(a)
    _, challenge = pkce()
    code = a.code_erzeugen(event["id"], wer["Ida"])["code"]
    with fehler("invalid_request"):
        a.autorisieren(code, client_id, RUECK, challenge + "\n")
    assert isinstance(a.autorisieren(code, client_id, RUECK, challenge), str)


def test_einzelnes_surrogat_wird_wie_falscher_wert_abgelehnt(an):
    # F003: ein einzelnes Surrogat darf keinen Fehler beim Kodieren auslösen, sondern wird abgelehnt.
    a, uhr, planer, event, wer = an
    t = anmelden(a, event["id"], wer["Ida"])
    _, challenge = pkce()
    with fehler("falsch"):
        a.autorisieren("\ud800", t["client_id"], RUECK, challenge)
    with fehler("invalid_grant"):
        a.token({"grant_type": "authorization_code", "code": "\ud800", "code_verifier": "\ud800",
                 "client_id": t["client_id"], "redirect_uri": RUECK})
    with fehler("invalid_grant"):
        a.token({"grant_type": "refresh_token", "refresh_token": "\ud800", "client_id": t["client_id"]})
    assert a.zugang("\ud800") is None


# ---- Beleg mit dem echten MCP-Programm und Browser (Teil A2, AC-17) -----------------------------------------------

def _beleg_python():
    """Python der Wegwerf-Umgebung mit dem MCP-Paket: aus PAULA_MCP_PYTHON oder unter ~/.cache/paula/mcp-beleg."""
    import os
    from pathlib import Path

    pfad = Path(os.environ.get("PAULA_MCP_PYTHON") or Path.home() / ".cache" / "paula" / "mcp-beleg" / "bin" / "python")
    if not pfad.exists():
        pytest.skip("Wegwerf-Umgebung mit dem MCP-Paket fehlt (PAULA_MCP_PYTHON); AC-17 ist damit nicht belegt")
    return str(pfad)


async def _zeile(prozess, anfang: str, frist: float = 60) -> str:
    import asyncio

    while True:
        zeile = (await asyncio.wait_for(prozess.stdout.readline(), frist)).decode()
        if not zeile:
            fehler_text = (await prozess.stderr.read()).decode()[-2000:]
            pytest.fail(f"Belegprogramm endete ohne {anfang}: {fehler_text}")
        if zeile.startswith(anfang + " "):
            return zeile[len(anfang) + 1:].strip()


async def test_belegprogramm_mit_mcp_sdk(aiohttp_server, planer):
    import asyncio
    import json
    import os
    from pathlib import Path

    import aiohttp

    pytest.importorskip("playwright")
    from playwright.async_api import async_playwright

    from paula.dienst import app_bauen
    from paula.einstellungen import Einstellungen
    from tests import beispiel

    python = _beleg_python()
    daten = beispiel.anlegen(planer)
    nr, ida = daten["event"]["id"], daten["personen"]["Ida"]
    server = await aiohttp_server(app_bauen(Einstellungen(daten=":memory:", anmeldung=True, anmeldung_loopback=True), planer))
    adresse = f"http://127.0.0.1:{server.port}/mcp"
    programm = Path(__file__).with_name("mcp_beleg.py")
    prozess = await asyncio.create_subprocess_exec(python, "-I", str(programm), adresse,
                                                   stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        anmeldeseite = await _zeile(prozess, "OEFFNEN")
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get("PAULA_CHROMIUM") or None)
            seite = await (await browser.new_context(locale="de-DE")).new_page()
            blockiert = []
            seite.on("console", lambda m: blockiert.append(m.text) if "Content Security Policy" in m.text else None)
            await seite.goto(anmeldeseite)
            await seite.get_by_label("Code").fill(Anmeldung(planer).code_erzeugen(nr, ida)["code"])
            await seite.get_by_role("button", name="Verbinden").click()
            # Der Browser folgt der Weiterleitung an den Rücksprung des Programms; die Schutzregeln lassen sie zu.
            await seite.wait_for_url(re.compile(r"^http://(127\.0\.0\.1|localhost):\d+/.*callback"), timeout=30_000)
            assert not blockiert, blockiert
            ergebnis = json.loads(await _zeile(prozess, "ERGEBNIS"))
            await browser.close()
    finally:
        if prozess.returncode is None:
            prozess.kill()
        await prozess.wait()
    assert {"plan_lesen", "eintrag_anlegen"} <= set(ergebnis["werkzeuge"])
    assert not ergebnis["lesen_fehler"] and "Weihnachtstage" in ergebnis["lesen"]
    assert not ergebnis["schreiben_fehler"]
    assert any(e["titel"] == "Schlitten leihen" for e in planer.eintraege(nr))
    # Trennen (Familie widerrufen) macht den nächsten Aufruf zu 401.
    pruef = hashlib.sha256(ergebnis["access_token"].encode()).hexdigest()
    planer.db.execute("UPDATE oauth_token SET widerrufen = 1 WHERE familie = (SELECT familie FROM oauth_token WHERE hash = ?)",
                      (pruef,))
    async with aiohttp.ClientSession() as sitzung:
        antwort = await sitzung.post(adresse, headers={"Authorization": "Bearer " + ergebnis["access_token"]},
                                     json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert antwort.status == 401
