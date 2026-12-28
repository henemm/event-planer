"""Fehler und Hänger vom Gerät (PWA-25, Issue #81): Annahme und Aufbewahrung am Dienst. Alle Daten sind erfunden."""
import asyncio
import json
import os
import time

import pytest

from paula import geraetelog
from paula.dienst import app_bauen
from paula.einstellungen import Einstellungen

GERAET = "0b1c2d3e-4f50-4a6b-8c7d-9e0f1a2b3c4d"
# Was nie am Dienst ankommen darf: Namen, Einträge, Notizen, Suchtexte, Adressen, Zugangs-Links.
INHALTE = ["Ida Mustermann", "Zahnarzt bei Dr. Beispiel", "Notiz: Geschenk für Karl", "suche=Weihnachtsgans",
           "ida@example.org", "https://paula.example/e/geheimerschluessel123", "/e/geheimerschluessel123"]


@pytest.fixture
async def dienst(aiohttp_client, planer):
    return await aiohttp_client(app_bauen(Einstellungen(daten=":memory:"), planer))


def zeile(s=1, t=None, k="req", **d):
    return {"s": s, "t": t or int(time.time() * 1000), "k": k, **({"d": d} if d else {})}


def alles(planer):
    return [tuple(r) for r in planer.db.execute("SELECT geraet, seq, art, daten FROM geraetelog ORDER BY seq")]


async def senden(dienst, zeilen, geraet=GERAET):
    return await dienst.post("/api/geraetelog", json={"geraet": geraet, "zeilen": zeilen})


async def test_ereignis_kommt_an_und_ist_lesbar(dienst, planer):
    antwort = await senden(dienst, [zeile(1, k="start", v="Lamm-Lampe", online=True), zeile(2, k="req", p="/api/e/*", ms=1200, r="ok")])
    assert antwort.status == 200
    gespeichert = alles(planer)
    assert [g[2] for g in gespeichert] == ["start", "req"]
    assert json.loads(gespeichert[1][3]) == {"p": "/api/e/*", "ms": 1200, "r": "ok"}


async def test_doppelte_zeilen_zaehlen_einmal(dienst, planer):
    await senden(dienst, [zeile(1, k="start")])
    await senden(dienst, [zeile(1, k="start"), zeile(2, k="online")])
    assert len(alles(planer)) == 2


async def test_inhalte_werden_nie_gespeichert(dienst, planer):
    # Selbst wenn ein Gerät sie schickt (Fehler im Client, fremder Aufruf): nur bekannte Felder, Texte bereinigt.
    # Wie Browser-Fehler aussehen, wenn Inhalt hineingerät: in Anführungen, als Adresse, Pfad oder E-Mail-Adresse.
    zeilen = [zeile(1, k="error", m=f'SyntaxError: Unexpected token \'I\', "{i}" is not valid JSON', at="app.js:12") for i in INHALTE]
    zeilen += [zeile(1, k="rejection", m=f"TypeError: Fehler bei {i}") for i in INHALTE if i[0] in "/h" or "@" in i]
    zeilen += [zeile(1, k="rejection", m=f"Error: {i}") for i in INHALTE]  # allgemeiner Error: nur die Art bleibt
    zeilen.append(zeile(2, k="req", p="/api/e/geheimerschluessel123/eintraege/7?q=Weihnachtsgans", ms=5, r="ok", titel="Zahnarzt bei Dr. Beispiel"))
    zeilen.append(zeile(3, k="notiz", text="Notiz: Geschenk für Karl"))  # unbekannte Art
    antwort = await senden(dienst, zeilen)
    assert antwort.status == 200
    gespeichert = json.dumps(alles(planer), ensure_ascii=False)
    for inhalt in INHALTE + ["Weihnachtsgans", "geheimerschluessel123", "Ida", "Karl", "Zahnarzt"]:
        assert inhalt not in gespeichert, inhalt
    assert all(g[2] in geraetelog.ARTEN for g in alles(planer))


@pytest.mark.parametrize("koerper", [
    {}, {"geraet": "kurz", "zeilen": [zeile()]}, {"geraet": GERAET, "zeilen": []}, {"geraet": GERAET, "zeilen": "x"},
    {"geraet": GERAET + "!§", "zeilen": [zeile()]}, {"geraet": GERAET, "zeilen": [zeile()], "name": "Ida"},
    {"geraet": GERAET, "zeilen": [{"s": "a", "t": 1, "k": "req"}]}, [1, 2],
])
async def test_ungueltiges_wird_abgelehnt_ohne_zu_speichern(dienst, planer, koerper):
    antwort = await dienst.post("/api/geraetelog", json=koerper)
    assert antwort.status == 400
    assert alles(planer) == []


async def test_zu_gross_wird_abgelehnt(dienst, planer):
    antwort = await dienst.post("/api/geraetelog", data=b"{" + b" " * (geraetelog.KOERPER_MAX + 10) + b"}",
                                headers={"Content-Type": "application/json"})
    assert antwort.status == 413 and alles(planer) == []
    antwort = await senden(dienst, [zeile(i) for i in range(1, geraetelog.JE_ANFRAGE + 2)])
    assert antwort.status == 400 and alles(planer) == []


def test_je_geraet_nur_die_neuesten(planer, monkeypatch):
    jetzt = int(time.time() * 1000)
    for runde in range(3):
        geraetelog.annehmen(planer.db, GERAET, [zeile(runde * 100 + i + 1, jetzt) for i in range(100)], jetzt)
    monkeypatch.setattr(geraetelog, "JE_GERAET", 150)
    geraetelog.annehmen(planer.db, GERAET, [zeile(1000, jetzt)], jetzt)
    seqs = [r[0] for r in planer.db.execute("SELECT seq FROM geraetelog ORDER BY seq")]
    assert len(seqs) == 150 and seqs[-1] == 1000


def test_insgesamt_begrenzt(planer, monkeypatch):
    monkeypatch.setattr(geraetelog, "INSGESAMT", 30)
    jetzt = int(time.time() * 1000)
    for g in range(5):
        geraetelog.annehmen(planer.db, f"geraet-{g:08d}", [zeile(i + 1, jetzt) for i in range(10)], jetzt)
    assert planer.db.execute("SELECT COUNT(*) FROM geraetelog").fetchone()[0] <= 30


def test_nach_der_frist_wird_geloescht(planer):
    jetzt = int(time.time() * 1000)
    tag = 24 * 3600 * 1000
    for s_, vor in ((1, 61), (2, 59), (3, 0)):  # angekommen vor 61, 59 und 0 Tagen
        geraetelog.annehmen(planer.db, GERAET, [zeile(s_, jetzt)], jetzt - vor * tag)
    assert geraetelog.aufraeumen(planer.db, jetzt) == 1
    assert [r[0] for r in planer.db.execute("SELECT seq FROM geraetelog ORDER BY seq")] == [2, 3]


async def test_frist_gilt_ab_empfang_nicht_ab_zeit_der_zeile(planer):
    # Ein Gerät, dessen Uhr falsch geht, kann nichts „für immer“ ablegen: die Frist zählt ab Empfang.
    jetzt = int(time.time() * 1000)
    geraetelog.annehmen(planer.db, GERAET, [zeile(1, jetzt + 400 * 24 * 3600 * 1000)], jetzt)
    assert geraetelog.aufraeumen(planer.db, jetzt + 61 * 24 * 3600 * 1000) == 1


async def test_dienst_raeumt_selbst_auf(aiohttp_client, planer, monkeypatch):
    monkeypatch.setattr("paula.dienst.AUFRAEUMEN_ALLE_S", 0.05)
    alt = int(time.time() * 1000) - 61 * 24 * 3600 * 1000
    geraetelog.annehmen(planer.db, GERAET, [zeile(1, alt)], alt)
    await aiohttp_client(app_bauen(Einstellungen(daten=":memory:"), planer))
    import asyncio
    for _ in range(40):
        if not alles(planer):
            break
        await asyncio.sleep(0.05)
    assert alles(planer) == []


async def test_stoerung_im_protokoll_bleibt_unsichtbar(aiohttp_client, planer):
    planer.db.execute("DROP TABLE geraetelog")
    dienst = await aiohttp_client(app_bauen(Einstellungen(daten=":memory:"), planer))
    antwort = await senden(dienst, [zeile()])
    assert antwort.status == 204  # kein Fehler, nichts zu zeigen; das Gerät versucht es später nicht neu zu erzwingen


async def test_bremse_je_geraet(dienst, planer):
    stati = {(await senden(dienst, [zeile(i)])).status for i in range(1, geraetelog.ANFRAGEN_JE_STUNDE + 5)}
    assert stati == {200, 429}


def test_lesewege_fuer_den_server(tmp_path):
    """`betrieb/geraetelog.sh` zeigt Fehler, Hänger und die Stunden ohne Netz als Zeitleiste."""
    import subprocess
    from pathlib import Path

    from paula.speicher import Planer

    datei = str(tmp_path / "paula.sqlite")
    planer = Planer(datei)
    jetzt = int(time.time() * 1000)
    geraetelog.annehmen(planer.db, GERAET, [
        zeile(1, jetzt - 7_200_000, k="start", v="Lamm-Lampe"), zeile(2, jetzt - 7_100_000, k="req", p="/api/e/*", ms=12000, r="zeit"),
        zeile(3, jetzt - 7_000_000, k="stuck", w="zeitraum", ms=5000, open=["/api/e/* 5.1s"])], jetzt)
    planer.schliessen()
    skript = Path(__file__).parent.parent / "betrieb" / "geraetelog.sh"
    aus = subprocess.run([str(skript), "1"], env={**os.environ, "PAULA_DATEN": datei},
                         capture_output=True, text=True)
    assert aus.returncode == 0, aus.stderr
    aus = aus.stdout
    assert "3 Zeilen von 1 Gerät(en)" in aus and "hängen geblieben 1×" in aus and "Anfragen ohne Erfolg 1" in aus
    assert "!! " in aus and "/api/e/* 5.1s" in aus


async def test_koerper_in_mehreren_stuecken_wird_ganz_gelesen(dienst, planer):
    # Auf echtem Netz kommt ein Körper in Stücken an; der Test-Client schickt sonst alles auf einmal.
    roh = json.dumps({"geraet": GERAET, "zeilen": [zeile(i) for i in range(1, 150)]}).encode()

    async def stuecke():
        for i in range(0, len(roh), 1000):
            yield roh[i:i + 1000]
            await asyncio.sleep(0.02)

    antwort = await dienst.post("/api/geraetelog", data=stuecke(), headers={"Content-Type": "application/json"})
    assert antwort.status == 200 and len(alles(planer)) == 149


def test_fehlertexte_nur_art_und_bekannte_wendung():
    f = geraetelog.fehlertext
    assert f("TypeError: Cannot read properties of null (reading 'Notiz')") == "TypeError: Cannot read properties of null"
    assert f("TypeError: x is not a function") == "TypeError: x is not a function"
    assert f("TypeError: Failed to fetch") == "TypeError: Failed to fetch"
    # Verrutschte Anführungszeichen (Apostroph im Namen, Anführungszeichen im Titel, abgeschnittenes Zitat, typografisch):
    for text in [
        "DOMException: Failed to execute 'querySelector' on 'Document': '[data-n=\"Oma's Kuchen\"]' is not a valid selector.",
        "SyntaxError: Unexpected token 'h', \"...Oma's Kuchen bei \"Ida\" Mus\"... is not valid JSON",
        "SyntaxError: JSON.parse: unexpected character at line 1 column 7 of the JSON data: „Zahnarzt bei Dr. Beispiel“ ’Ida‘ ‘Karl’",
        "Error: Notiz: Geschenk für Karl, ida@example.org https://paula.example/e/geheimerschluessel123",
        "RangeError: Weihnachtsgans 'x \" y' Ida Mustermann",
    ]:
        erg = f(text)
        for inhalt in ["Oma", "Kuchen", "Ida", "Mus", "Zahnarzt", "Beispiel", "Karl", "Geschenk", "Notiz", "geheim", "example", "Weihnachtsgans"]:
            assert inhalt not in (erg or ""), (text, erg)
    assert f("Error: Notiz zum Zahnarzt") == "Error"
    assert geraetelog.pruefen({"geraet": GERAET + "\n", "zeilen": [zeile()]}) is None