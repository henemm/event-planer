"""Fehler und Hänger vom Gerät im echten Browser (PWA-25, Issue #81). Alle Daten sind erfunden.

Belegt: Ereignisse kommen am Dienst an (Fehler im Skript, Hänger, ohne Netz und zurück), ohne dass Namen, Einträge,
Notizen, Suchtexte, E-Mail-Adressen oder Zugangs-Links auf dem Gerät im Protokoll stehen, gesendet oder gespeichert
werden, und die App bleibt dabei unverändert und schnell.
"""
import asyncio
import json

import pytest
from playwright.async_api import expect

from test_oberflaeche import browser, buehne, eintrag, warte_bis  # noqa: F401  (Bausteine der Browser-Tests)

async def oeffnen(buehne, browser):
    """Die App mit echter Uhr (der Öffner der Browser-Tests friert die Zeit ein; Dauern und Hänger brauchen sie)."""
    kontext = await browser.new_context(viewport={"width": 1280, "height": 900}, locale="de-DE", timezone_id="Europe/Berlin")
    schluessel = buehne["event"]["schluessel"]
    await kontext.add_init_script(f"localStorage.setItem('paula.{schluessel}', '{{\"ich\": {buehne['personen']['Ida']}}}')")
    seite = await kontext.new_page()
    seite.fehler = []
    seite.on("pageerror", lambda f: seite.fehler.append(str(f)))
    seite.on("console", lambda m: seite.fehler.append(m.text) if m.type == "error" else None)
    await seite.goto(buehne["adresse"])
    await expect(seite.locator("#board .col").first).to_be_visible()
    return seite


FEHLER_AUSLOESEN = """t => {
  document.body.addEventListener('click', () => { throw new Error('Kaputt: "' + t + '"'); }, { once: true });
  document.body.click();
  document.body.addEventListener('click', () => { Promise.reject(new Error('Abgelehnt ' + t)); }, { once: true });
  document.body.click();
}"""
SENDEN = "import('/app/spur.js').then(m => m.senden())"
FREMD = ["Ida Mustermann", "Notiz zum Zahnarzt", "Weihnachtsgans", "ida.mustermann@example.org"]


def zeilen(buehne, art=None):
    sql = "SELECT art, daten FROM geraetelog" + (" WHERE art = ?" if art else "") + " ORDER BY am, seq"
    return [(r[0], json.loads(r[1] or "{}")) for r in buehne["planer"].db.execute(sql, (art,) if art else ())]


async def alles_was_spur_ist(seite):
    """Alles, was die Spur auf dem Gerät hält: ihre localStorage-Einträge."""
    return await seite.evaluate("JSON.stringify(Object.fromEntries(Object.entries(localStorage).filter(([k]) => k.startsWith('spur.'))))")


async def gesendetes(seite):
    """Merkt sich jeden Körper, der an /api/geraetelog geht."""
    gesendet = []
    seite.on("request", lambda r: gesendet.append(r.post_data or "") if r.url.endswith("/api/geraetelog") else None)
    return gesendet


async def test_fehler_im_skript_kommt_an_ohne_inhalt(buehne, browser):
    seite = await oeffnen(buehne, browser)
    gesendet = await gesendetes(seite)
    await expect(seite.locator("#board .col").first).to_be_visible()
    seite.fehler.clear()
    for inhalt in FREMD + [buehne["adresse"]]:
        await seite.evaluate(FEHLER_AUSLOESEN, inhalt)
    await seite.evaluate("document.body.addEventListener('click', () => { null.titel }, { once: true }); document.body.click()")
    await asyncio.sleep(1.2)  # die Spur schreibt gebündelt
    await seite.evaluate(SENDEN)
    await warte_bis(lambda: zeilen(buehne, "error"))
    meldungen = [d["m"] for _, d in zeilen(buehne) if "m" in d]
    assert any(m.startswith("TypeError: Cannot read properties of null") for m in meldungen)  # Browser-Fehler: lesbar
    assert "Error" in meldungen  # eigener Fehler mit beliebigem Text: nur die Art
    # Nichts davon auf dem Gerät, in dem, was gesendet wurde, oder am Dienst.
    alles = json.dumps(zeilen(buehne), ensure_ascii=False) + await alles_was_spur_ist(seite) + "".join(gesendet)
    schluessel = buehne["event"]["schluessel"]
    for inhalt in FREMD + [schluessel, "Kartoffelsalat", "Weihnachtstage", "Greta", "Ida", "Karl"]:
        assert inhalt not in alles, inhalt


async def test_haenger_wird_gemeldet_mit_ansicht_statt_adresse(buehne, browser):
    seite = await oeffnen(buehne, browser)
    await expect(seite.locator("#board .col").first).to_be_visible()
    hielt = asyncio.Event()

    async def langsam(route):
        if "seit=" in route.request.url:
            await hielt.wait()
        await route.continue_()

    await seite.route("**/api/e/**", langsam)
    await asyncio.sleep(10)  # die Abfrage im Takt hängt; nach 5 s steht es in der Spur
    await seite.evaluate(SENDEN)
    await warte_bis(lambda: zeilen(buehne, "stuck"), 15)
    hielt.set()
    stau = zeilen(buehne, "stuck")[0][1]
    assert stau["ms"] >= 5000 and stau["open"][0].startswith("/api/e/*")
    assert buehne["event"]["schluessel"] not in json.dumps(zeilen(buehne))
    assert not seite.fehler


async def test_ohne_netz_und_rueckkehr(buehne, browser):
    seite = await oeffnen(buehne, browser)
    await expect(seite.locator("#board .col").first).to_be_visible()
    await seite.context.set_offline(True)
    await seite.wait_for_function("navigator.onLine === false")
    await asyncio.sleep(5)  # die Abfrage im Takt scheitert; das Gerät schreibt es auf
    assert zeilen(buehne, "offline") == []  # ohne Netz kommt nichts an
    await seite.context.set_offline(False)
    await warte_bis(lambda: zeilen(buehne, "offline") and zeilen(buehne, "online"), 15)  # „online“ löst das Senden aus
    arten = [a for a, _ in zeilen(buehne)]
    assert arten.index("offline") < arten.index("online")
    nachweis = [d for a, d in zeilen(buehne, "req") if d["r"] == "net"]
    assert nachweis and all(d["p"] == "/api/e/*" for d in nachweis)


async def test_ein_gestoertes_protokoll_bleibt_unsichtbar_und_bremst_nicht(buehne, browser):
    seite = await oeffnen(buehne, browser)
    await expect(seite.locator("#board .col").first).to_be_visible()
    vorher = await seite.locator("body").inner_text()

    async def haengt(route):
        await asyncio.sleep(30)

    await seite.route("**/api/geraetelog", haengt)
    await seite.evaluate(FEHLER_AUSLOESEN, "x")
    await seite.evaluate(SENDEN)
    # Die App antwortet weiter sofort, zeigt nichts Neues und keinen Fehler.
    assert await seite.locator("body").inner_text() == vorher
    await seite.click("#meBtn")
    await expect(seite.locator("#dlg")).to_be_visible(timeout=1000)  # sofort, trotz hängender Meldung
    await seite.keyboard.press("Escape")
    await seite.unroute("**/api/geraetelog")
    await seite.route("**/api/geraetelog", lambda r: r.fulfill(status=500, body="kaputt"))
    await seite.evaluate(FEHLER_AUSLOESEN, "y")
    await seite.evaluate(SENDEN)
    await asyncio.sleep(0.5)
    assert await seite.locator("body").inner_text() == vorher
    # Außer den eben selbst ausgelösten Fehlern und der Zeile, die der Browser zum 500 selbst schreibt: nichts.
    assert not [f for f in seite.fehler if not f.startswith(("Kaputt", "Abgelehnt", "Failed to load resource"))]


async def test_inhalte_aus_der_benutzung_stehen_nirgends(buehne, browser):
    seite = await oeffnen(buehne, browser)
    await expect(seite.locator("#board .col").first).to_be_visible()
    gesendet = await gesendetes(seite)
    await seite.get_by_text("Tischkarten basteln").first.click()  # Eintrag öffnen: Anfragen mit Nummer
    await expect(seite.locator("#dlg")).to_be_visible()
    await seite.keyboard.press("Escape")
    await asyncio.sleep(5)
    await seite.evaluate(SENDEN)
    await warte_bis(lambda: zeilen(buehne, "req"))
    alles = json.dumps(zeilen(buehne), ensure_ascii=False) + await alles_was_spur_ist(seite) + "".join(gesendet)
    for inhalt in ["Tischkarten", "Leihstühle", "Geschenke", "Gemeindehaus", "Ida", "Karl", "Tom", "Lea", "Weihnachtstage",
                   buehne["event"]["schluessel"]]:
        assert inhalt not in alles, inhalt
    assert {d["p"] for _, d in zeilen(buehne, "req")} <= {"/api/e/*", "/api/e/*/eintraege", "/api/texte", "/app/spur.js"}, zeilen(buehne, "req")


async def test_in_der_app_ist_nichts_davon_zu_sehen(buehne, browser):
    seite = await oeffnen(buehne, browser)
    await expect(seite.locator("#board .col").first).to_be_visible()
    text = (await seite.content()).lower()
    for wort in ("spur", "protokoll", "diagnose", "geraetelog", "gerätelog"):
        assert wort not in text.replace("/app/spur.js", ""), wort
    await seite.click("#meBtn")
    menue = (await seite.locator("#dlg").inner_text()).lower()
    assert not any(w in menue for w in ("spur", "protokoll", "diagnose", "fehler melden"))
