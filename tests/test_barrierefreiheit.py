"""Barrierefreiheit im Browser-Test (PWA-26, Issue #82): Die Hauptansichten der App werden hell und dunkel, am Handy und am
Computer mit dem vollen axe-Regelsatz geprüft (alle Regeln, keine abgeschaltet). axe-core liegt als feste Fassung im
Paket `axe-playwright-python` (requirements.txt, Version fest); axe wird aus der installierten Datei in die Seite
eingespielt, nichts kommt zur Laufzeit von einem fremden Server. Ein Browser je Testlauf. Alle Daten sind erfunden.
"""
import pytest

pytest.importorskip("playwright")
axe_modul = pytest.importorskip("axe_playwright_python.async_playwright")
from playwright.async_api import expect  # noqa: E402

from test_oberflaeche import DESKTOP, HANDY, browser, buehne  # noqa: E402,F401 – Fixtures

# Ausnahmen je Regel, jede mit Grund (Sichtbares umzugestalten ist Sache des Product Owners, nicht dieses Tests).
# Leer, solange kein Befund eine sichtbare Umgestaltung verlangt.
AUSNAHMEN: dict[str, str] = {}

# Einträge der Einstellungen, die eine eigene Seite öffnen (nicht: Kopieren, Installieren, Wechseln des Namens).
UNTERSEITEN = ["Kalender abonnieren", "Mit Claude verbinden", "Erinnerungen", "Sprache", "Was ist neu", "Titel und Zeitraum", "Personen",
               "Arten", "Zusatzfelder", "Event löschen", "Event wechseln", "Neues Event"]


async def verstoesse(seite, wo, gefunden):
    """Prüft die Seite mit allen Regeln und sammelt die Verstöße als (Regel, Wirkung, Knoten) mit dem Ort."""
    ergebnis = await axe_modul.Axe().run(seite)
    for v in ergebnis.response["violations"]:
        if v["id"] in AUSNAHMEN:
            continue
        for n in v["nodes"]:
            ziel = " ".join(n["target"][0]) if n["target"] and isinstance(n["target"][0], list) else " ".join(map(str, n["target"]))
            gefunden.setdefault((v["id"], v["impact"], ziel[:120], (n.get("failureSummary") or "").replace("\n", " ")[:200]), set()).add(wo)


async def menue_oeffnen(seite):
    await seite.click("#meBtn")
    await expect(seite.locator("#dlg h2")).to_have_text("Einstellungen")


async def ansichten(buehne, groesse, dunkel, gefunden, gesehen):
    schema = ("dunkel" if dunkel else "hell") + f"/{groesse[0]}"

    async def pruefe(seite, name):
        gesehen.append((schema, name))
        await verstoesse(seite, f"{schema}/{name}", gefunden)

    # Plan (Zeitraum) mit vergangenen Tagen, dann Tagesansicht
    seite = await buehne["oeffnen"](groesse, dunkel=dunkel)
    await seite.click("#vSpan")  # am Handy startet die App in der Tagesansicht
    await expect(seite.locator("#board .col").first).to_be_attached()
    await seite.locator("#board .stub").click()
    await expect(seite.locator("#board .col.past").first).to_be_attached()
    await expect(seite.locator("#board .card:visible").first).to_be_visible()
    await pruefe(seite, "Plan")
    await seite.click("#vDay")
    await expect(seite.locator("#pager .grp").first).to_be_visible()
    await seite.wait_for_timeout(300)
    await pruefe(seite, "Tag")
    await seite.click("#vSpan")
    await expect(seite.locator("#board .col").first).to_be_visible()

    # Leseansicht, Bearbeiten, neuer Eintrag
    await seite.locator(".card:visible", has_text="Tisch decken").first.locator(".cb").click()
    await expect(seite.locator("#dlg .vt")).to_contain_text("Tisch decken")
    await pruefe(seite, "Eintrag lesen")
    await seite.click("#vEdit")
    await expect(seite.locator("#e-t")).to_be_visible()
    await pruefe(seite, "Eintrag bearbeiten")
    await seite.locator("#e-mehr > summary").click()
    await pruefe(seite, "Eintrag bearbeiten, alles ausgeklappt")
    await seite.keyboard.press("Escape")
    if await seite.locator("#frage").is_visible():
        await seite.locator("#frage button").first.click()
    await expect(seite.locator("#dlg")).to_be_hidden()
    await seite.evaluate("document.querySelector('#fab').click()")
    await expect(seite.locator("#e-t")).to_be_visible()
    await pruefe(seite, "Neuer Eintrag")
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()

    # Einstellungen und ihre Unterseiten
    await menue_oeffnen(seite)
    await pruefe(seite, "Einstellungen")
    for punkt in UNTERSEITEN:
        await seite.locator("#dlg .menu button", has_text=punkt).click()
        await seite.wait_for_timeout(250)
        await pruefe(seite, "Einstellungen/" + punkt)
        zurueck = seite.locator("#dlg [data-menue]")
        if await zurueck.count():
            await zurueck.first.click()
        else:
            await seite.keyboard.press("Escape")
            await menue_oeffnen(seite)
        await expect(seite.locator("#dlg h2")).to_have_text("Einstellungen")
    await seite.close()

    # Erstes Öffnen („Wer bist du?“) und die Seiten ohne Event
    seite = await buehne["oeffnen"](groesse, person=None, dunkel=dunkel)
    await expect(seite.locator("#dlg h2")).to_have_text("Wer bist du?")
    await pruefe(seite, "Wer bist du")
    await seite.close()
    basis = buehne["adresse"].rsplit("/e/", 1)[0]
    for pfad, name in (("/", "Infoseite"), ("/link", "Link erneut schicken"), ("/neu", "Neues Event")):
        seite = await buehne["oeffnen"](groesse, person=None, dunkel=dunkel, pfad=basis + pfad)
        await seite.wait_for_load_state("networkidle")
        await pruefe(seite, name)
        await seite.close()


async def test_hauptansichten_ohne_axe_verstoesse(buehne):
    gefunden, gesehen = {}, []
    for groesse in (HANDY, DESKTOP):
        for dunkel in (False, True):
            await ansichten(buehne, groesse, dunkel, gefunden, gesehen)
    assert {g[0].split("/")[0] for g in gesehen} == {"hell", "dunkel"}
    assert len(gesehen) >= 2 * 2 * 20, len(gesehen)  # sonst wurde unbemerkt zu wenig geprüft
    zeilen = [f"{r} ({w}) {k} :: {s}  ← {len(o)}x z. B. {sorted(o)[0]}" for (r, w, k, s), o in sorted(gefunden.items())]
    assert not zeilen, "\n" + "\n".join(zeilen)
