"""Auslieferung (Paket 7): Seite des Betreibers, „Link erneut schicken“ mit Mail und Bremse, Sicherung, Einstellungen.

Alle Daten und Adressen sind erfunden.
"""
import asyncio
import json
import re
import sqlite3
from datetime import date

import pytest

from paula import mail, sichern, texte
from paula.dienst import BREMSEN, WEB, app_bauen
from paula.einstellungen import Einstellungen, laden
from paula.speicher import Planer

BETREIBER = {"Authorization": "Bearer betreiber-geheim"}


@pytest.fixture
def postfach(tmp_path):
    return tmp_path / "mails.jsonl"


def mails(postfach):
    return [json.loads(z) for z in postfach.read_text(encoding="utf-8").splitlines()] if postfach.exists() else []


@pytest.fixture
async def dienst(aiohttp_client, fest, postfach):
    """Dienst mit Postfach-Datei; Ida legt ein eigenes Event mit ihrer Adresse an (Weihnachten ist vom Betreiber)."""
    planer, event, personen = fest
    eigenes = planer.event_anlegen_durch(event["id"], personen["Ida"], {
        "titel": "Silvester am See", "erster_tag": "2026-12-31", "letzter_tag": "2027-01-01", "email": "Ida@Beispiel.example"})
    einstellungen = Einstellungen(daten=":memory:", adresse="https://paula.example", betreiber_schluessel="betreiber-geheim",
                                  mail_datei=str(postfach))
    client = await aiohttp_client(app_bauen(einstellungen, planer))
    client.eigenes = eigenes
    return client


async def abschicken(client, email, **mehr):
    antwort = await client.post("/api/link", json={"email": email, **mehr})
    await asyncio.gather(*client.app[BREMSEN]["unterwegs"])  # die Mail geht im Hintergrund hinaus
    return antwort


# ---- Seiten --------------------------------------------------------------------------------------------------------

async def test_seiten_ohne_event_mit_strengen_koepfen(dienst):
    for pfad, skript in (("/link", "/app/link.js"), ("/admin", "/app/betreiber.js")):
        antwort = await dienst.get(pfad)
        assert antwort.status == 200 and skript in await antwort.text()
        assert "default-src 'self'" in antwort.headers["Content-Security-Policy"]
        assert antwort.headers["Referrer-Policy"] == "no-referrer"
    weiter = await dienst.get("/", allow_redirects=False)
    assert weiter.status == 302 and weiter.headers["Location"] == "/link"
    for datei in ("link.js", "betreiber.js", "seite.js"):
        assert (await dienst.get("/app/" + datei)).status == 200


def test_seiten_laden_nichts_fremdes_und_kennen_ihre_texte():
    for datei in ("link.html", "betreiber.html", "link.js", "betreiber.js", "seite.js"):
        inhalt = (WEB / datei).read_text(encoding="utf-8")
        assert not re.search(r"https?://(?!www\.w3\.org/)", inhalt), datei
        assert "style=" not in inhalt, datei  # die strenge Content-Security-Policy erlaubt keine
        for schluessel in re.findall(r"\bte?\('([a-z0-9_.]+)'", inhalt):
            for sprache in ("de", "en"):
                assert "app." + schluessel in texte.KATALOGE[sprache], (datei, schluessel)


async def test_betreiber_sieht_link_und_anleger(dienst):
    antwort = await dienst.get("/api/betreiber/events", headers=BETREIBER)
    events = {e["titel"]: e for e in (await antwort.json())["events"]}
    assert events["Weihnachten bei Ida"]["anleger_name"] is None
    assert events["Silvester am See"]["anleger_name"] == "Ida"
    assert events["Silvester am See"]["link"] == "https://paula.example/e/" + dienst.eigenes["schluessel"]
    assert "anleger_email" not in events["Silvester am See"] and "Ida@" not in await antwort.text()
    neu = await dienst.post("/api/betreiber/events", headers=BETREIBER, json={
        "titel": "Gartenfest", "erster_tag": "2027-06-12", "letzter_tag": "2027-06-12", "sprache": "en"})
    event = (await neu.json())["event"]
    assert neu.status == 201 and event["link"].startswith("https://paula.example/e/") and event["sprache"] == "en"


# ---- Link erneut schicken ------------------------------------------------------------------------------------------

async def test_bekannte_adresse_bekommt_ihre_links(dienst, postfach):
    antwort = await abschicken(dienst, "  ida@beispiel.EXAMPLE ", sprache="de")
    assert antwort.status == 200 and await antwort.json() == {"ok": True}
    [m] = mails(postfach)
    assert m["an"] == "ida@beispiel.example" and m["betreff"] == "Deine Links zu Paula plant"
    assert "Silvester am See (31. Dez. 2026 bis 1. Jan. 2027)" in m["text"]
    assert "https://paula.example/e/" + dienst.eigenes["schluessel"] in m["text"]
    assert "Weihnachten" not in m["text"]  # vom Betreiber angelegt, ohne Adresse
    assert m["text"].rstrip().endswith("https://paula.example/link")


async def test_unbekannte_adresse_bekommt_dieselbe_antwort_und_keine_mail(dienst, postfach):
    bekannt = await abschicken(dienst, "ida@beispiel.example")
    unbekannt = await abschicken(dienst, "niemand@beispiel.example")
    assert (bekannt.status, await bekannt.json()) == (unbekannt.status, await unbekannt.json())
    assert [m["an"] for m in mails(postfach)] == ["ida@beispiel.example"]


async def test_unsinn_wird_abgelehnt(dienst):
    for wert in ("", "   ", "keine-adresse", None, 7):
        antwort = await dienst.post("/api/link", json={"email": wert})
        assert antwort.status == 400 and (await antwort.json())["fehler"] == "email"


async def test_mail_in_der_sprache_der_seite(dienst, postfach):
    await abschicken(dienst, "ida@beispiel.example", sprache="en")
    [m] = mails(postfach)
    assert m["betreff"] == "Your links to Paula plant" and "(31 Dec 2026 to 1 Jan 2027)" in m["text"]


async def test_bremse_je_adresse_und_je_herkunft(dienst, postfach):
    for _ in range(3):
        assert (await abschicken(dienst, "ida@beispiel.example")).status == 200
    assert len(mails(postfach)) == 1  # je Adresse eine Mail in 15 Minuten, die Antwort bleibt dieselbe
    for _ in range(2):
        assert (await abschicken(dienst, "jemand@beispiel.example")).status == 200
    zu_viel = await abschicken(dienst, "noch.jemand@beispiel.example")  # sechste Anfrage derselben Herkunft
    assert zu_viel.status == 429 and (await zu_viel.json())["fehler"] == "zu_viele"
    # Hinter dem Server davor zählt die Adresse, die er nennt.
    anders = await dienst.post("/api/link", json={"email": "jemand@beispiel.example"}, headers={"X-Real-IP": "192.0.2.7"})
    assert anders.status == 200


def test_bremse_vergisst_nach_dem_zeitfenster():
    uhr = [0.0]
    bremse = mail.Bremse(2, 60, uhr=lambda: uhr[0])
    assert bremse.erlaubt("a") and bremse.erlaubt("a") and not bremse.erlaubt("a") and bremse.erlaubt("b")
    uhr[0] = 61
    assert bremse.erlaubt("a")


async def test_ohne_eingerichtete_mail(aiohttp_client, planer):
    client = await aiohttp_client(app_bauen(Einstellungen(daten=":memory:"), planer))
    antwort = await client.post("/api/link", json={"email": "ida@beispiel.example"}, headers={"Accept-Language": "en"})
    assert antwort.status == 503 and (await antwort.json())["meldung"] == texte.text("en", "fehler.mail_fehlt")


def test_versand_ueber_smtp(monkeypatch):
    gesehen = []

    class Verbindung:
        def __init__(self, server, port, timeout, context=None):
            gesehen.append(("verbinde", server, port, context is not None))

        def __enter__(self):
            return self

        def __exit__(self, *_):
            gesehen.append("zu")

        def starttls(self, context):
            gesehen.append("starttls")

        def login(self, benutzer, passwort):
            gesehen.append(("login", benutzer))

        def send_message(self, nachricht):
            gesehen.append((nachricht["From"], nachricht["To"], nachricht["Subject"]))

    monkeypatch.setattr(mail.smtplib, "SMTP", Verbindung)
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", Verbindung)
    e = Einstellungen(smtp_server="smtp.beispiel.invalid", smtp_benutzer="paula@beispiel.example", smtp_passwort="x",
                      absender="paula@beispiel.example")
    mail.senden(e, "ida@beispiel.example", "Betreff", "Text")
    assert gesehen == [("verbinde", "smtp.beispiel.invalid", 587, False), "starttls", ("login", "paula@beispiel.example"),
                       ("Paula plant <paula@beispiel.example>", "ida@beispiel.example", "Betreff"), "zu"]
    gesehen.clear()
    mail.senden(Einstellungen(smtp_server="smtp.beispiel.invalid", smtp_port=465, absender="paula@beispiel.example"),
                "ida@beispiel.example", "Betreff", "Text")
    assert gesehen[0] == ("verbinde", "smtp.beispiel.invalid", 465, True) and "starttls" not in gesehen


def test_einstellungen_fuer_mails():
    e = laden({"PAULA_SMTP_SERVER": "smtp.beispiel.invalid", "PAULA_SMTP_PORT": "465", "PAULA_SMTP_BENUTZER": "paula@beispiel.example",
               "PAULA_SMTP_PASSWORT": "geheim"})
    assert (e.smtp_server, e.smtp_port, e.absender, e.mail_bereit) == ("smtp.beispiel.invalid", 465, "paula@beispiel.example", True)
    assert laden({}).smtp_port == 587 and not laden({}).mail_bereit


# ---- Sicherung -----------------------------------------------------------------------------------------------------

def test_sicherung_der_datenbank(tmp_path):
    quelle = tmp_path / "paula.sqlite"
    planer = Planer(str(quelle))
    planer.event_anlegen({"titel": "Gartenfest", "erster_tag": "2027-06-12", "letzter_tag": "2027-06-12"})
    ordner = tmp_path / "sicherung"
    for tag in range(1, 18):
        ziel = sichern.sichern(str(quelle), str(ordner), heute=date(2027, 1, tag))
    planer.schliessen()
    assert ziel.name == "paula-2027-01-17.sqlite" and oct(ziel.stat().st_mode)[-3:] == "600"
    dateien = sorted(p.name for p in ordner.iterdir())
    assert len(dateien) == sichern.BEHALTEN and dateien[0] == "paula-2027-01-04.sqlite"
    with sqlite3.connect(ziel) as db:
        assert db.execute("SELECT titel FROM events").fetchone()[0] == "Gartenfest"
    with pytest.raises(SystemExit):
        sichern.sichern(str(tmp_path / "fehlt.sqlite"), str(ordner))
