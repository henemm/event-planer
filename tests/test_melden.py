"""Telegram-Meldung bei neuem Event über /neu (Issue #42).

Spec: docs/specs/feature/telegram-neue-events.md (Tests 1 bis 9). Ein lokaler Fake-Telegram-Server nimmt die Aufrufe
entgegen; die echte Bot-API wird nie aufgerufen. Token, Chat-Nummer, Namen und Adressen sind erfunden.
"""
import asyncio
import logging

import pytest
from aiohttp import web

from paula.dienst import BREMSEN, EINSTELLUNGEN, app_bauen
from paula.einstellungen import Einstellungen

TOKEN = "123456:ERFUNDEN-token-abc"
ZIEL = "-1001234567890"
THEMA = "7"
MARA = {"titel": "Sommerfest am See", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-04", "name": "Mara"}


@pytest.fixture
async def telegram(aiohttp_server):
    """Fake-Server der Bot-API: merkt sich jeden sendMessage-Aufruf. `art` steuert die Antwort (ok, 403, 500, haengt)."""
    zustand = {"aufrufe": [], "art": "ok"}

    async def senden(anfrage: web.Request) -> web.Response:
        zustand["aufrufe"].append({"token": anfrage.match_info["token"], "daten": await _koerper(anfrage)})
        if zustand["art"] == "haengt":
            await asyncio.sleep(60)
        if zustand["art"] in ("403", "500"):
            return web.json_response({"ok": False, "description": f"Fehler mit {TOKEN}"}, status=int(zustand["art"]))
        if zustand["art"] == "leer":
            return web.json_response({"ok": True, "result": {}})
        return web.json_response({"ok": True, "result": {
            "message_id": 4711, "message_thread_id": 7, "text": "geheimer Text",
            "chat": {"id": int(ZIEL), "type": "supergroup", "title": "Gruppe"}}})

    app = web.Application()
    app.router.add_post("/bot{token}/sendMessage", senden)
    # Ohne Access-Log: das wäre das Serverlog von Telegram (mit Token im Pfad), nicht Paulas Log.
    server = await aiohttp_server(app, access_log=None)
    zustand["adresse"] = str(server.make_url("")).rstrip("/")
    return zustand


async def _koerper(anfrage: web.Request) -> dict:
    if anfrage.content_type == "application/json":
        return {k: str(v) for k, v in (await anfrage.json()).items()}
    return dict(await anfrage.post())


def _einstellungen(adresse: str, token=TOKEN, ziel=ZIEL, thema=THEMA) -> Einstellungen:
    return Einstellungen(daten=":memory:", adresse="https://paula.example", telegram_token=token, telegram_ziel=ziel,
                         telegram_thema=thema, telegram_adresse=adresse)


async def _paula(aiohttp_client, planer, einstellungen):
    return await aiohttp_client(app_bauen(einstellungen, planer))


async def _neu(client, herkunft="198.51.100.1", **daten):
    return await client.post("/api/neu", json={**MARA, **daten}, headers={"X-Real-IP": herkunft})


async def _abwarten(client):
    """Wartet, bis alle Hintergrundaufgaben (Meldungen) fertig sind."""
    unterwegs = client.app[BREMSEN]["unterwegs"]
    if unterwegs:
        await asyncio.gather(*list(unterwegs), return_exceptions=True)


def _alle_logtexte(caplog) -> str:
    teile = [caplog.text]
    for r in caplog.records:
        teile.append(r.getMessage())
        if r.exc_info:
            teile.append(logging.Formatter().formatException(r.exc_info))
        if r.exc_text:
            teile.append(r.exc_text)
    return "\n".join(teile)


async def test_meldung_mit_ziel_und_thema(aiohttp_client, planer, telegram):
    # Test 1 / AC-1, AC-2: GIVEN Token, Ziel und Thema / WHEN POST /api/neu gelingt / THEN genau ein sendMessage mit
    # chat_id, message_thread_id, ohne parse_mode, Text aus melden.nachricht.
    from paula import melden

    paula = await _paula(aiohttp_client, planer, _einstellungen(telegram["adresse"]))
    antwort = await _neu(paula, sprache="de")
    assert antwort.status == 201
    event = (await antwort.json())["event"]
    await _abwarten(paula)
    assert len(telegram["aufrufe"]) == 1
    aufruf = telegram["aufrufe"][0]
    assert aufruf["token"] == TOKEN
    daten = aufruf["daten"]
    assert daten["chat_id"] == ZIEL and daten["message_thread_id"] == THEMA and "parse_mode" not in daten
    erwartet = melden.nachricht(paula.app[EINSTELLUNGEN], event, "Mara")
    assert daten["text"] == erwartet


async def test_zustellung_steht_als_nachweis_im_log(aiohttp_client, planer, telegram, caplog):
    # GIVEN Telegram nimmt an / THEN eine Logzeile mit Nachrichtennummer und Art des Chats, ohne Chat-Nummer und Text.
    caplog.set_level(logging.INFO, logger="paula.melden")
    paula = await _paula(aiohttp_client, planer, _einstellungen(telegram["adresse"]))
    assert (await _neu(paula)).status == 201
    await _abwarten(paula)
    zeilen = [r.getMessage() for r in caplog.records if r.name == "paula.melden"]
    assert zeilen == ["Telegram-Meldung zugestellt: Nachricht 4711, Chat supergroup, Thema ja"]


async def test_antwort_ohne_nachrichtennummer_ist_ein_fehler(aiohttp_client, planer, telegram, caplog):
    # GIVEN HTTP 200 ohne message_id / THEN gilt nichts als zugestellt.
    telegram["art"] = "leer"
    caplog.set_level(logging.INFO, logger="paula.melden")
    paula = await _paula(aiohttp_client, planer, _einstellungen(telegram["adresse"]))
    assert (await _neu(paula)).status == 201
    await _abwarten(paula)
    zeilen = [r for r in caplog.records if r.name == "paula.melden"]
    assert len(zeilen) == 1 and zeilen[0].levelno == logging.WARNING


async def test_ohne_thema_kein_thread(aiohttp_client, planer, telegram):
    # Test 2 / AC-2: GIVEN ohne Thema / WHEN ein Event angelegt wird / THEN fehlt message_thread_id.
    paula = await _paula(aiohttp_client, planer, _einstellungen(telegram["adresse"], thema=""))
    assert (await _neu(paula)).status == 201
    await _abwarten(paula)
    assert len(telegram["aufrufe"]) == 1
    daten = telegram["aufrufe"][0]["daten"]
    assert "message_thread_id" not in daten and "parse_mode" not in daten and daten["chat_id"] == ZIEL


@pytest.mark.parametrize("fehlt", [{"token": ""}, {"ziel": ""}])
async def test_ohne_zugang_keine_meldung(aiohttp_client, planer, telegram, caplog, fehlt):
    # Test 3 / AC-3: GIVEN Token oder Ziel fehlt / WHEN ein Event angelegt wird / THEN 201, kein Aufruf, kein Logeintrag.
    caplog.set_level(logging.DEBUG, logger="paula.melden")
    einstellungen = _einstellungen(telegram["adresse"], **fehlt)
    assert einstellungen.telegram_bereit is False
    paula = await _paula(aiohttp_client, planer, einstellungen)
    assert (await _neu(paula)).status == 201
    await _abwarten(paula)
    assert telegram["aufrufe"] == []
    assert [r for r in caplog.records if r.name == "paula.melden"] == []


def test_einstellungen_aus_der_umgebung():
    # AC-1/AC-3: Die drei Werte kommen aus PAULA_TELEGRAM_*; die Basisadresse ist fest und nicht aus der Umgebung.
    from paula.einstellungen import laden

    e = laden({"PAULA_TELEGRAM_TOKEN": TOKEN, "PAULA_TELEGRAM_ZIEL": ZIEL, "PAULA_TELEGRAM_THEMA": THEMA,
               "PAULA_TELEGRAM_ADRESSE": "http://anderswo.example"})
    assert (e.telegram_token, e.telegram_ziel, e.telegram_thema) == (TOKEN, ZIEL, THEMA)
    assert e.telegram_adresse == "https://api.telegram.org" and e.telegram_bereit is True
    leer = laden({})
    assert (leer.telegram_token, leer.telegram_ziel, leer.telegram_thema) == ("", "", "") and leer.telegram_bereit is False


async def test_haengendes_telegram_haelt_nichts_auf(aiohttp_client, planer, telegram, monkeypatch, caplog):
    # Test 4 / AC-4: GIVEN der Fake-Server antwortet nie / WHEN POST /api/neu / THEN 201 sofort, die Aufgabe steht in
    # bremsen["unterwegs"] und ist nach Ablauf des Zeitlimits ausgetragen.
    from paula import melden

    assert melden.ZEITLIMIT == 10
    monkeypatch.setattr(melden, "ZEITLIMIT", 0.5)
    telegram["art"] = "haengt"
    caplog.set_level(logging.DEBUG, logger="paula.melden")
    paula = await _paula(aiohttp_client, planer, _einstellungen(telegram["adresse"]))
    beginn = asyncio.get_running_loop().time()
    antwort = await _neu(paula)
    assert antwort.status == 201 and asyncio.get_running_loop().time() - beginn < 0.4
    unterwegs = paula.app[BREMSEN]["unterwegs"]
    assert len(unterwegs) == 1
    await asyncio.wait_for(_abwarten(paula), timeout=3)
    await asyncio.sleep(0)
    assert unterwegs == set()
    zeilen = [r for r in caplog.records if r.name == "paula.melden"]
    assert len(zeilen) == 1 and "TimeoutError" in zeilen[0].getMessage() and zeilen[0].exc_info is None


@pytest.mark.parametrize("art", ["403", "500", "weg"])
async def test_fehler_nur_eine_logzeile_ohne_token(aiohttp_client, planer, telegram, caplog, art):
    # Test 5 und 6 / AC-5, AC-6: GIVEN 403, 500 oder nicht erreichbar / WHEN ein Event angelegt wird / THEN 201, eine
    # Logzeile mit Fehlerart oder Status, kein Traceback, und das Token und die Bot-URL stehen nirgends im Log.
    caplog.set_level(logging.DEBUG)
    adresse = telegram["adresse"]
    if art == "weg":
        adresse = "http://127.0.0.1:9"  # niemand lauscht dort
    else:
        telegram["art"] = art
    paula = await _paula(aiohttp_client, planer, _einstellungen(adresse))
    antwort = await _neu(paula)
    assert antwort.status == 201
    await _abwarten(paula)
    assert len(planer.events()) == 1
    zeilen = [r for r in caplog.records if r.name == "paula.melden"]
    assert len(zeilen) == 1, [r.getMessage() for r in zeilen]
    assert zeilen[0].exc_info is None and not zeilen[0].exc_text
    text = zeilen[0].getMessage()
    if art == "weg":
        assert "Error" in text
    else:
        assert f"HTTP {art}" in text
    alles = _alle_logtexte(caplog)
    assert TOKEN not in alles and "ERFUNDEN-token" not in alles and "/bot" not in alles
    assert len(telegram["aufrufe"]) == (0 if art == "weg" else 1)  # keine Wiederholung


async def test_nachricht_ohne_adresse_und_link(aiohttp_client, planer, telegram):
    # Test 7 / AC-7: GIVEN eine E-Mail-Adresse / WHEN gemeldet wird / THEN weder Adresse noch /e/ noch Schlüssel im Text,
    # aber Titel, Zeitraum, Name und Sprache.
    paula = await _paula(aiohttp_client, planer, _einstellungen(telegram["adresse"]))
    antwort = await _neu(paula, email="mara@beispiel.example", sprache="de")
    event = (await antwort.json())["event"]
    await _abwarten(paula)
    text = telegram["aufrufe"][0]["daten"]["text"]
    assert "beispiel.example" not in text.lower() and "@" not in text
    assert "/e/" not in text and event["schluessel"] not in text
    for teil in ("Sommerfest am See", "2. Juli 2027", "4. Juli 2027", "Mara", "Deutsch"):
        assert teil in text, teil


async def test_abgelehnt_wird_nichts_gemeldet(aiohttp_client, planer, telegram):
    # Test 8 / AC-8: GIVEN die Bremse ist erschöpft bzw. die Eingabe ungültig / WHEN 429 bzw. 400 / THEN kein Aufruf
    # und nichts in bremsen["unterwegs"].
    paula = await _paula(aiohttp_client, planer, _einstellungen(telegram["adresse"]))
    for _ in range(3):
        assert (await _neu(paula)).status == 201
    await _abwarten(paula)
    vorher = len(telegram["aufrufe"])
    assert vorher == 3
    assert (await _neu(paula)).status == 429
    assert paula.app[BREMSEN]["unterwegs"] == set()
    assert (await _neu(paula, herkunft="198.51.100.2", titel="")).status == 400
    assert paula.app[BREMSEN]["unterwegs"] == set()
    await asyncio.sleep(0.05)
    assert len(telegram["aufrufe"]) == vorher


def test_wortlaut_in_der_sprache_der_instanz(monkeypatch):
    # Test 9 / AC-7, AC-9: GIVEN Vorgabesprache de und ein Event in en / WHEN gemeldet / THEN deutscher Text mit der
    # ausgeschriebenen Sprache des Events; für eine englische Instanz der englische Text. Beide Kataloge mit denselben
    # Platzhaltern, Wörter nur aus dem Katalog.
    from paula import melden, texte, texte_de, texte_en

    e = Einstellungen()
    event = {"titel": "Sommerfest am See", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-04", "sprache": "en"}
    assert melden.nachricht(e, event, "Mara") == (
        "Neues Event bei Paula plant: Sommerfest am See\nZeitraum: 2. Juli 2027 bis 4. Juli 2027\n"
        "Angelegt von: Mara\nSprache des Events: English")
    eintaegig = {**event, "letzter_tag": "2027-09-02", "erster_tag": "2027-09-02", "sprache": "de"}
    assert "Zeitraum: 2. Sept. 2027\n" in melden.nachricht(e, eintaegig, "Mara")
    monkeypatch.setattr(texte, "VORGABE", "en")
    assert melden.nachricht(e, {**event, "sprache": "de"}, "Mara") == (
        "New event on Paula plant: Sommerfest am See\nDates: 2 Jul 2027 to 4 Jul 2027\n"
        "Created by: Mara\nEvent language: Deutsch")
    platzhalter = {"{titel}", "{zeitraum}", "{name}", "{sprache}"}
    for katalog in (texte_de.TEXTE, texte_en.TEXTE):
        assert all(p in katalog["melden.neu_event"] for p in platzhalter)


async def test_nachricht_wirft_antwort_bleibt(aiohttp_client, planer, telegram, monkeypatch, caplog):
    # AC-5 (Implementation Details 5): GIVEN das Bauen der Nachricht wirft / WHEN ein Event angelegt wird / THEN 201,
    # eine Logzeile mit der Fehlerart, kein Traceback, kein Aufruf.
    from paula import melden

    def kaputt(*_):
        raise KeyError("geheim")

    monkeypatch.setattr(melden, "nachricht", kaputt)
    caplog.set_level(logging.DEBUG, logger="paula.melden")
    paula = await _paula(aiohttp_client, planer, _einstellungen(telegram["adresse"]))
    assert (await _neu(paula)).status == 201
    await _abwarten(paula)
    assert telegram["aufrufe"] == []
    zeilen = [r for r in caplog.records if r.name == "paula.melden"]
    assert len(zeilen) == 1 and "KeyError" in zeilen[0].getMessage() and zeilen[0].exc_info is None
    assert "geheim" not in _alle_logtexte(caplog)
