"""Abhaken mit Animation und Bedenkzeit (Issue #68), in Chromium und WebKit.

Ist „Erledigtes ausblenden“ an, bleibt eine abgehakte Karte 4 Sekunden stehen und klappt dann zu; bis dahin nimmt ein
zweiter Tipp den Haken zurück. Gespeichert wird sofort. Alle Daten sind erfunden (tests/beispiel.py).
"""
import re

import pytest

pytest.importorskip("playwright")
from playwright.async_api import async_playwright, expect  # noqa: E402

from test_oberflaeche import DESKTOP, HANDY, axe, buehne, eintrag, spalte, warte_bis  # noqa: E402, F401

FERTIG = re.compile(r"\bdone\b")
LAUFEND = "k => k.getAnimations({ subtree: true }).filter(a => a.playState === 'running').length"
# Zählt gestartete Bewegungen: Unter Last kann eine von 0,4 s vorbei sein, bevor der Test nachsieht.
ZAEHLEN = "window.bewegungen = []; addEventListener('animationstart', e => window.bewegungen.push(e.animationName))"


async def hat_sich_bewegt(seite):
    for _ in range(40):
        gestartet = await seite.evaluate("window.bewegungen")
        if {"feder", "strich", "durch"} <= set(gestartet):
            return
        await seite.wait_for_timeout(50)
    raise AssertionError(gestartet)


@pytest.fixture(params=["chromium", "webkit"])
async def browser(request):
    async with async_playwright() as p:
        b = await getattr(p, request.param).launch()
        yield b
        await b.close()


async def mit_filter(buehne, groesse=DESKTOP, **weiteres):
    """Die App mit eingeschaltetem „Erledigtes ausblenden“ und die Spalte (oder Seite) von heute."""
    seite = await buehne["oeffnen"](groesse, **weiteres)
    await seite.click("#fBtn")
    await seite.locator("#ohneErledigtes").check()
    await seite.locator("#dlg").get_by_role("button", name="Fertig").click()
    return seite, spalte(seite, buehne["heute"]) if groesse == DESKTOP else seite.locator(f'#pager .pg[data-tag="{buehne["heute"]}"]')


@pytest.mark.parametrize("groesse", [DESKTOP, HANDY], ids=["desktop", "handy"])
async def test_karte_bleibt_kurz_stehen_und_verschwindet_dann(buehne, groesse):
    seite, heute = await mit_filter(buehne, groesse)
    karte, folgende = heute.locator(".card", has_text="Spaziergang"), heute.locator(".card", has_text="Tisch decken")
    hoehe, lage = (await karte.bounding_box())["height"], (await folgende.bounding_box())["y"]
    await seite.evaluate(ZAEHLEN)
    await karte.locator(".chk").click()
    await expect(karte).to_have_class(FERTIG)
    await hat_sich_bewegt(seite)
    await warte_bis(lambda: eintrag(buehne, "Spaziergang am See")["erledigt"])  # gespeichert wird sofort
    await seite.wait_for_timeout(2500)
    await expect(karte).to_be_visible()
    # Nichts verrutscht, solange die Karte wartet.
    assert abs((await karte.bounding_box())["height"] - hoehe) <= 1 and abs((await folgende.bounding_box())["y"] - lage) <= 1
    await expect(karte).to_have_count(0, timeout=6000)
    assert (await folgende.bounding_box())["y"] < lage - 30
    assert not seite.fehler


async def test_zweiter_tipp_nimmt_den_haken_zurueck(buehne):
    seite, heute = await mit_filter(buehne)
    karte = heute.locator(".card", has_text="Tisch decken")
    await karte.locator(".chk").click()
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["erledigt"])
    await karte.locator(".chk").click()
    await expect(karte).not_to_have_class(FERTIG)
    await warte_bis(lambda: not eintrag(buehne, "Tisch decken")["erledigt"])
    await seite.wait_for_timeout(4800)
    await expect(karte).to_be_visible()
    await expect(karte).not_to_have_class(FERTIG)
    assert not seite.fehler


async def test_weiterer_tipp_verlaengert_die_frist_fuer_alle(buehne):
    seite, heute = await mit_filter(buehne)
    erste, zweite = heute.locator(".card", has_text="Tisch decken"), heute.locator(".card", has_text="Bescherung")
    await erste.locator(".chk").click()
    await seite.wait_for_timeout(2500)
    await zweite.locator(".chk").click()
    await seite.wait_for_timeout(2500)  # 5 s nach dem ersten, 2,5 s nach dem zweiten Tipp
    await expect(erste).to_be_visible()
    await expect(erste).to_have_count(0, timeout=6000)
    await expect(zweite).to_have_count(0, timeout=1000)
    assert not seite.fehler


async def test_neuzeichnen_startet_die_animation_nicht_neu(buehne):
    seite, heute = await mit_filter(buehne)
    karte = heute.locator(".card", has_text="Tisch decken")
    await karte.locator(".chk").click()
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["erledigt"])
    await seite.wait_for_timeout(900)
    await seite.click("#vSpan")  # zeichnet das ganze Brett neu
    await expect(karte).to_have_class(FERTIG)
    assert await karte.evaluate(LAUFEND) == 0
    await expect(karte).to_have_count(0, timeout=6000)  # und die Frist läuft weiter


async def test_finger_auf_dem_plan_haelt_die_karte(buehne):
    seite, heute = await mit_filter(buehne)
    karte = heute.locator(".card", has_text="Tisch decken")
    await karte.locator(".chk").click()
    await seite.wait_for_timeout(2500)
    await heute.locator(".ch").hover()
    await seite.mouse.down()
    await seite.wait_for_timeout(2300)  # 4,8 s nach dem Tipp; die Maustaste liegt noch auf dem Plan
    await expect(karte).to_be_visible()
    await seite.mouse.up()
    await expect(karte).to_have_count(0, timeout=3000)


async def test_ohne_filter_bleibt_die_karte_als_zeile(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    karte = spalte(seite, buehne["heute"]).locator(".card", has_text="Spaziergang")
    await seite.evaluate(ZAEHLEN)
    await karte.locator(".chk").click()
    await expect(karte).to_have_class(FERTIG)
    await expect(karte.locator(".tm")).to_have_count(0)
    await hat_sich_bewegt(seite)
    await seite.wait_for_timeout(5000)
    await expect(karte).to_be_visible()
    # Der Frist-Hinweis an einem Tag geht in jedem Fall, ebenfalls erst nach der Frist.
    hinweis = spalte(seite, buehne["heute"]).locator(".duehint")
    await spalte(seite, "bald").locator(".card", has_text="Geschenke einpacken").locator(".chk").click()
    await seite.wait_for_timeout(1000)
    await expect(hinweis).to_have_class(FERTIG)
    await expect(hinweis).to_have_count(0, timeout=6000)
    assert not seite.fehler


async def test_weniger_bewegung_gleiche_frist_ohne_animation(buehne):
    seite, heute = await mit_filter(buehne)
    await seite.emulate_media(reduced_motion="reduce")
    karte = heute.locator(".card", has_text="Tisch decken")
    await karte.locator(".chk").click()
    await expect(karte).to_have_class(FERTIG)
    assert await karte.evaluate(LAUFEND) == 0
    await seite.wait_for_timeout(2500)
    await expect(karte).to_be_visible()
    await expect(karte).to_have_count(0, timeout=6000)


async def test_tastatur_behaelt_den_haken_und_leseansicht_bleibt(buehne):
    seite, heute = await mit_filter(buehne)
    karte = heute.locator(".card", has_text="Tisch decken")
    await karte.locator(".chk").focus()
    await seite.keyboard.press("Space")
    await expect(karte).to_have_class(FERTIG)
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["erledigt"])
    await expect(karte.locator(".chk")).to_be_focused()
    await seite.keyboard.press("Space")
    await expect(karte).not_to_have_class(FERTIG)
    # In der Leseansicht verschwindet nichts unter der Hand: Der Haken lässt sich dort auch später zurücknehmen.
    await karte.locator(".cb").click()
    await seite.locator("#vDone").focus()
    await seite.keyboard.press("Space")
    await expect(seite.locator("#dlg .vh")).to_have_class(FERTIG)
    await expect(seite.locator("#vDone")).to_be_focused()
    await expect(karte).to_have_count(0, timeout=6000)
    await seite.keyboard.press("Space")
    await expect(karte).to_have_count(1)
    assert not seite.fehler


@pytest.mark.parametrize("dunkel", [False, True], ids=["hell", "dunkel"])
async def test_wartende_karten_halten_den_kontrast(buehne, dunkel):
    seite, heute = await mit_filter(buehne, dunkel=dunkel)
    # Die Frist läuft hier nicht ab, damit axe auch unter Last wartende Karten sieht.
    await seite.evaluate("() => { const echt = setTimeout; window.setTimeout = (f, ms, ...a) => ms === 4000 ? 0 : echt(f, ms, ...a) }")
    haken = heute.locator(".card .chk")
    anzahl = await haken.count()
    for i in range(anzahl):
        await haken.nth(i).click()
    await expect(heute.locator(".card.halt")).to_have_count(anzahl)
    await seite.wait_for_timeout(700)  # Bewegung zu Ende
    assert anzahl >= 3 and await axe(seite, "color-contrast") == []
