"""Erzeugt die Bilder der Infoseite „Was ist Paula?“ (Issue #40) aus dem erfundenen Beispiel-Event.

Aufruf: `python werkzeuge/infobilder.py` (Ziel `paula/web/info/<name>-<sprache>.webp`). Der Dienst läuft dabei nur im
Speicher mit dem Beispiel-Event aus `tests/beispiel.py` (Ida, Karl, Tom, Lea); keine Datei, keine Mail, kein echtes
Event. Die Uhr steht fest auf dem zweiten Tag um 10:00, damit jeder Lauf dieselben Bilder liefert. Anfragen an andere
Server als den Dienst im Speicher sind gesperrt. Ändert sich das Aussehen der App, die Bilder hiermit neu erzeugen.
"""
import asyncio
import base64
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO), str(REPO / "tests")]

BILDER = ("wer", "tag", "zeitraum", "eintrag")
SPRACHEN = ("de", "en")
ZIEL = REPO / "paula" / "web" / "info"
GEBIETE = {"de": "de-DE", "en": "en-GB"}  # Locale des Browsers je Sprache
FENSTER = {"width": 390, "height": 700}  # CSS-Pixel; mit Faktor 1,5 entstehen 585 × 1050 Pixel
FAKTOR = 1.5
QUALITAET = 0.8  # WebP-Qualität beim Umwandeln im Browser

# Wandelt ein PNG (Base64) im Browser nach WebP, ohne eigene Bildbibliothek.
NACH_WEBP = """async ([png, qualitaet]) => {
  const bild = new Image();
  bild.src = 'data:image/png;base64,' + png;
  await bild.decode();
  const leinwand = document.createElement('canvas');
  leinwand.width = bild.naturalWidth;
  leinwand.height = bild.naturalHeight;
  leinwand.getContext('2d').drawImage(bild, 0, 0);
  return leinwand.toDataURL('image/webp', qualitaet).split(',')[1];
}"""


async def aufnehmen(browser, sprache: str) -> dict:
    """Nimmt die vier Ansichten in einer Sprache auf; gibt Name -> PNG-Bytes zurück."""
    from aiohttp.test_utils import TestServer

    import beispiel
    from paula.dienst import app_bauen
    from paula.einstellungen import Einstellungen
    from paula.speicher import Planer

    planer = Planer(":memory:")
    d = beispiel.anlegen(planer, sprache=sprache)
    server = TestServer(app_bauen(Einstellungen(daten=":memory:"), planer))
    await server.start_server()
    basis = str(server.make_url("")).rstrip("/")  # nur der Dienst im Speicher auf diesem Rechner
    schluessel = d["event"]["schluessel"]
    bilder = {}

    async def seite(ich: bool):
        kontext = await browser.new_context(viewport=FENSTER, device_scale_factor=FAKTOR, locale=GEBIETE[sprache],
                                            timezone_id="Europe/Berlin", color_scheme="light", has_touch=True)
        # Nichts von fremden Servern: nur der Dienst im Speicher antwortet.
        await kontext.route("**/*", lambda weg: weg.continue_() if weg.request.url.startswith(basis) else weg.abort())
        merker = "localStorage.setItem('paula.installhinweis', '1');"  # kein Installationshinweis im Bild
        if ich:
            merker += f"localStorage.setItem('paula.{schluessel}', '{{\"ich\": {d['personen']['Ida']}}}');"
        await kontext.add_init_script(merker)
        s = await kontext.new_page()
        await s.clock.set_fixed_time(d["heute"] + "T10:00:00")
        await s.goto(f"{basis}/e/{schluessel}")
        await s.wait_for_timeout(1500)
        return s

    s = await seite(ich=False)
    bilder["wer"] = await s.screenshot()
    s = await seite(ich=True)
    bilder["tag"] = await s.screenshot()
    await s.get_by_text("Kartoffelsalat vorbereiten").locator("visible=true").first.click()
    await s.wait_for_timeout(800)
    # Die Verlaufszeile („Angelegt, …“) zeigt die echte Anlagezeit des Laufs; sie kommt nicht ins Bild.
    await s.evaluate("document.querySelectorAll('.verlauf').forEach(e => { e.style.display = 'none'; })")
    bilder["eintrag"] = await s.screenshot()
    s = await seite(ich=True)
    await s.locator("header button:visible").first.click()
    await s.wait_for_timeout(800)
    bilder["zeitraum"] = await s.screenshot()
    await server.close()
    return bilder


async def main():
    from playwright.async_api import async_playwright

    ZIEL.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        wandler = await (await browser.new_context()).new_page()
        for sprache in SPRACHEN:
            bilder = await aufnehmen(browser, sprache)
            for name in BILDER:
                webp = await wandler.evaluate(NACH_WEBP, [base64.b64encode(bilder[name]).decode(), QUALITAET])
                pfad = ZIEL / f"{name}-{sprache}.webp"
                pfad.write_bytes(base64.b64decode(webp))
                print(pfad.relative_to(REPO), pfad.stat().st_size)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
