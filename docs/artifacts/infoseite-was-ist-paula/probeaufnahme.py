import asyncio, sys
sys.path[:0] = [".", "tests"]
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright
import beispiel
from paula.dienst import app_bauen
from paula.einstellungen import Einstellungen
from paula.speicher import Planer
ZIEL = sys.argv[1]

async def main():
    planer = Planer(":memory:")
    d = beispiel.anlegen(planer)
    server = TestServer(app_bauen(Einstellungen(daten=":memory:"), planer)); await server.start_server()
    adr = f"http://{server.host}:{server.port}/e/{d['event']['schluessel']}"
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def seite(ich=True):
            k = await b.new_context(viewport={"width": 390, "height": 700}, device_scale_factor=1.5, locale="de-DE",
                                    timezone_id="Europe/Berlin", has_touch=True)
            if ich: await k.add_init_script(f"localStorage.setItem('paula.{d['event']['schluessel']}', '{{\"ich\": {d['personen']['Ida']}}}');localStorage.setItem('paula.tipp','1')")
            s = await k.new_page(); await s.clock.set_fixed_time(d["heute"] + "T10:00:00")
            await s.goto(adr); await s.wait_for_timeout(1500); return s
        s = await seite(); await s.screenshot(path=f"{ZIEL}/tag.png")
        await s.get_by_text("Kartoffelsalat vorbereiten").locator("visible=true").first.click(); await s.wait_for_timeout(800)
        await s.screenshot(path=f"{ZIEL}/eintrag.png")
        s = await seite()
        await s.locator("header button:visible").first.click(); await s.wait_for_timeout(800)
        await s.screenshot(path=f"{ZIEL}/zeitraum.png")
        s = await seite(False); await s.screenshot(path=f"{ZIEL}/wer.png")
        await b.close()
    await server.close()
asyncio.run(main())
