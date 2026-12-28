"""Die Web-App im echten Browser (Playwright, Chromium), in Handy-, Tablet- und Desktop-Breite.

Alle Daten sind erfunden (tests/beispiel.py). „Heute“ ist im Browser auf den zweiten Tag des Beispiels gestellt.
Ohne installiertes Playwright werden diese Tests übersprungen; `PAULA_CHROMIUM` nennt bei Bedarf einen
vorhandenen Browser (siehe docs/umsetzung.md).
"""
import asyncio
import json
import math
import os
import re

import pytest

pytest.importorskip("playwright")
from playwright.async_api import async_playwright, expect  # noqa: E402

import aiohttp  # noqa: E402
import anmelden  # noqa: E402
import beispiel  # noqa: E402
import bild  # noqa: E402
from paula.anmeldung import Anmeldung  # noqa: E402
from paula.dienst import app_bauen  # noqa: E402
from paula.einstellungen import Einstellungen  # noqa: E402

HANDY, TABLET, DESKTOP = (390, 844), (820, 1100), (1280, 900)
# Ob ein Test-Browser Mitteilungen erlaubt, hängt von seiner Bauart ab (ohne Fenster sind sie gesperrt). Die Tests
# legen es deshalb selbst fest: noch nicht gefragt; wer fragt, bekommt die Erlaubnis.
# So lange darf es dauern, bis die App eine Änderung im Dienst nachgezogen hat (sie fragt alle 4 s; unter Last kommt
# die Antwort spät). Tests warten auf den Zustand, nicht eine feste Zeit (Issue #35).
NACHZIEHEN_MS = 30000
ERLAUBNIS = """(() => { let stand = '%s';
  Object.defineProperty(Notification, 'permission', { get: () => stand });
  Notification.requestPermission = async () => (stand = 'granted'); })()"""


@pytest.fixture
async def browser(request):
    async with async_playwright() as p:
        if getattr(request, "param", "chromium") == "webkit":  # einzelne Tests laufen zusätzlich in WebKit
            b = await p.webkit.launch()
        else:
            b = await p.chromium.launch(executable_path=os.environ.get("PAULA_CHROMIUM") or None)
        yield b
        await b.close()


@pytest.fixture
async def buehne(request, aiohttp_server, planer, browser):
    """Dienst mit Beispiel-Event und eine Funktion, die die App in einer Größe öffnet.

    Indirekt parametrisiert (`indirect=True`) nimmt sie weitere Einstellungen, etwa `{"anmeldung": True}`."""
    daten = beispiel.anlegen(planer)
    server = await aiohttp_server(app_bauen(Einstellungen(daten=":memory:", **getattr(request, "param", {})), planer))
    schluessel = daten["event"]["schluessel"]
    adresse = f"http://{server.host}:{server.port}/e/{schluessel}"

    async def oeffnen(groesse=DESKTOP, person="Ida", dunkel=False, pfad=None):
        kontext = await browser.new_context(
            viewport={"width": groesse[0], "height": groesse[1]}, locale="de-DE", timezone_id="Europe/Berlin",
            color_scheme="dark" if dunkel else "light", has_touch=groesse[0] < 1100)
        if person:
            merk = '{"ich": %d}' % daten["personen"][person]
            await kontext.add_init_script(
                f"if(!localStorage.getItem('paula.{schluessel}'))localStorage.setItem('paula.{schluessel}', '{merk}')")
        await kontext.add_init_script(ERLAUBNIS % "default")
        seite = await kontext.new_page()
        await seite.clock.set_fixed_time(daten["heute"] + "T10:00:00")
        fehler = []
        seite.on("pageerror", lambda f: fehler.append(str(f)))
        seite.on("console", lambda m: fehler.append(m.text) if m.type == "error" else None)
        seite.fehler = fehler
        await seite.goto(pfad or adresse)
        return seite

    daten.update(oeffnen=oeffnen, planer=planer, nr=daten["event"]["id"], adresse=adresse,
                 wurzel=f"http://{server.host}:{server.port}")
    return daten


def eintrag(buehne, titel):
    return next(e for e in buehne["planer"].eintraege(buehne["nr"]) if e["titel"] == titel)


async def warte_bis(pruefung, sekunden=5):
    """Der Dienst bekommt die Änderung kurz nach dem Tipp; so lange wird nachgesehen."""
    for _ in range(int(sekunden * 20)):
        if pruefung():
            return
        await asyncio.sleep(0.05)
    assert pruefung()


async def kein_seitliches_rollen(seite):
    assert await seite.evaluate("document.scrollingElement.scrollWidth <= innerWidth")


def spalte(seite, tag):
    return seite.locator(f'#board .col[data-tag="{tag}"]')


# ---- Erstes Öffnen ---------------------------------------------------------------------------------------------

async def test_erstes_oeffnen_fragt_wer_bist_du_und_merkt_es_sich(buehne):
    seite = await buehne["oeffnen"](person=None)
    dialog = seite.locator("#dlg")
    await expect(dialog.locator("h2")).to_have_text("Wer bist du?")
    await expect(dialog.locator(".people button")).to_have_text(["IIda", "KKarl", "TTom", "LLea"])
    await seite.keyboard.press("Escape")  # ohne Namen geht es nicht weiter
    await seite.keyboard.press("Escape")
    await expect(dialog.locator("h2")).to_have_text("Wer bist du?")
    await dialog.get_by_role("button", name="Karl").click()
    await expect(dialog).to_be_hidden()
    await expect(seite.locator("#meBtn .av")).to_have_text("K")
    await seite.reload()
    await expect(seite.locator("#board .col").first).to_be_visible()
    await expect(dialog).to_be_hidden()
    await expect(seite.locator("#meBtn .av")).to_have_text("K")
    assert not seite.fehler


async def test_neue_person_eintragen_und_namen_wechseln(buehne):
    seite = await buehne["oeffnen"](person=None)
    await seite.fill("#neuName", "Ida")
    await seite.click("#neuBtn")
    await expect(seite.locator("#meldung")).to_have_text("Diesen Namen gibt es in diesem Event schon.")
    await seite.fill("#neuName", "Greta")
    await seite.click("#neuBtn")
    await expect(seite.locator("#dlg")).to_be_hidden()
    await expect(seite.locator("#meBtn .av")).to_have_text("G")
    assert "Greta" in [p["name"] for p in buehne["planer"].personen(buehne["nr"])]
    await seite.click("#meBtn")  # Einstellungen; derselbe Dialog dient zum Wechseln, jetzt mit Schließen-Knopf
    await seite.locator("#dlg .menu button", has_text="Namen wechseln").click()
    await expect(seite.locator("#dlg .people button")).to_have_count(5)
    await seite.locator("#dlg .people button", has_text="Tom").click()
    await expect(seite.locator("#meBtn .av")).to_have_text("T")


# ---- Zeitraum --------------------------------------------------------------------------------------------------

async def test_zeitraum_am_desktop(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await expect(seite.locator("#zeitraum")).to_have_text("Mi 23. bis So 27. Dezember · Paula plant")
    await expect(seite).to_have_title("Weihnachtstage · Paula plant")
    await expect(seite.locator("#vSpan")).to_have_attribute("aria-pressed", "true")
    await expect(seite.locator("#vSpan .lbl")).to_be_visible()
    # Vergangene Tage sind zuerst ein schmaler Streifen; dann „Möglichst bald“ und vier Tage nebeneinander.
    await expect(seite.locator("#board .stub")).to_have_text("‹1 vergangener Tag")
    await expect(seite.locator("#board .col")).to_have_count(5)
    await expect(seite.locator("#board .col").first.locator(".vr")).to_have_text("Möglichst bald")
    heute = spalte(seite, buehne["heute"])
    await expect(heute).to_have_class(re.compile(r"\btoday\b"))
    await expect(heute.locator(".ch .dn")).to_have_text("24")
    await expect(heute.locator(".ch .wd")).to_have_text("Donnerstag")
    await expect(heute.locator(".ch .sm")).to_have_text("Heute")
    await expect(heute.locator(".prog")).to_have_text("1/6")
    await expect(heute.locator(".grp")).to_have_text(["Früh", "Vormittag", "Nachmittag", "Abend"])
    await expect(heute.locator(".card .ct")).to_have_text([
        "🛒 Frische Brötchen holen", "🍽️ Kartoffelsalat vorbereiten", "🎉 Spaziergang am See", "📌 Tisch decken",
        "🎁 Bescherung", "🍽️ Würstchen und Kartoffelsalat"])
    await expect(heute.locator(".card", has_text="Spaziergang").locator(".tm")).to_have_text("14:00 · 1,5 Std.")
    await expect(heute.locator(".card", has_text="Spaziergang").locator(".all")).to_have_text("Alle")
    await expect(heute.locator(".card", has_text="Kartoffelsalat vorbereiten").locator(".cnt")).to_have_text("2/4")
    await expect(heute.locator(".card", has_text="Kartoffelsalat vorbereiten").locator(".av.me-av")).to_have_text("I")
    await expect(heute.locator(".duehint")).to_have_text("Spätestens heute: 📌 Geschenke einpacken")
    # „Möglichst bald“ ordnet nach Frist; Überschrittenes wäre rot, Erledigtes ist blass und ohne Fußzeile.
    bald = spalte(seite, "bald")
    await expect(bald.locator(".card:not(.done) .ct")).to_have_text(
        ["📌 Geschenke einpacken", "📌 Leihstühle zurückbringen", "📌 Tischkarten basteln"])
    await expect(bald.locator(".card", has_text="Geschenke").locator(".tm")).to_have_text("spätestens 24.12.")
    await expect(bald.locator(".card.done", has_text="Baum besorgen").locator(".cf")).to_have_count(0)
    # Zusatzfeld, das für die Karte freigegeben ist
    await expect(spalte(seite, "2026-12-26").locator(".card", has_text="Brunch").locator(".cf")).to_contain_text("Kosten 25 €")
    await expect(spalte(seite, "2026-12-26").locator(".card", has_text="Tante Greta").locator(".cf")).not_to_contain_text("Stollen")
    # Spalten gleich breit und mindestens 240 px; die Reihe rollt seitlich (AC-1), nur die Seite selbst nicht.
    breiten = await seite.locator("#board .col").evaluate_all("s => s.map(e => Math.round(e.getBoundingClientRect().width))")
    assert max(breiten) - min(breiten) <= 1 and min(breiten) >= 240, breiten
    assert await seite.evaluate("(b => b.scrollWidth > b.clientWidth)(document.querySelector('#board'))")
    await kein_seitliches_rollen(seite)
    # Die Schriften kommen von der App selbst.
    await seite.evaluate("document.fonts.ready")
    assert await seite.evaluate("document.fonts.check('700 21px \"Bricolage Grotesque\"') && document.fonts.check('15px Figtree')")
    assert await seite.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(242, 244, 240)"
    assert not seite.fehler


async def test_vergangene_tage_ein_und_ausblenden(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await seite.click("#board .stub")
    await expect(seite.locator("#board .col")).to_have_count(6)
    gestern = spalte(seite, "2026-12-23")
    await expect(gestern).to_have_class(re.compile(r"\bpast\b"))
    await gestern.get_by_role("button", name="ausblenden").click()
    await expect(seite.locator("#board .col")).to_have_count(5)
    await expect(seite.locator("#board .stub")).to_be_visible()


async def test_leeres_event_zeigt_noch_nichts_geplant(buehne):
    leer = buehne["planer"].event_anlegen({"titel": "Sommerfest", "erster_tag": "2026-12-24", "letzter_tag": "2026-12-24", "personen": ["Ida"]})
    seite = await buehne["oeffnen"](DESKTOP, person=None, pfad=buehne["adresse"].rsplit("/", 1)[0] + "/" + leer["schluessel"])
    await seite.get_by_role("button", name="Ida").click()
    await expect(seite.locator("#zeitraum")).to_have_text("Do 24. Dezember · Paula plant")
    await expect(seite.locator("#board .col .empty")).to_have_text(["Noch nichts geplant."] * 2)
    await expect(seite.locator("#board .quick")).to_have_count(2)


async def test_unbekannter_link(buehne):
    seite = await buehne["oeffnen"](DESKTOP, person=None, pfad=buehne["adresse"] + "x")
    await expect(seite.locator("#hinweis")).to_have_text("Das gibt es nicht (mehr).")
    await expect(seite.locator("#app")).to_be_hidden()


# ---- Karte, Abhaken, Schnelleingabe ----------------------------------------------------------------------------

async def test_abhaken_auf_der_karte_oeffnet_nicht(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    heute = spalte(seite, buehne["heute"])
    karte = heute.locator(".card", has_text="Tisch decken")
    await karte.locator(".chk").click()
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))
    await expect(heute.locator(".prog")).to_have_text("2/6")
    await expect(seite.locator("#dlg")).to_be_hidden()
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["erledigt"] == True)
    await karte.locator(".chk").click()
    await expect(karte).not_to_have_class(re.compile(r"\bdone\b"))
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["erledigt"] == False)


async def test_schnelleingabe_mit_und_ohne_uhrzeit(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    heute = spalte(seite, buehne["heute"])
    feld = heute.locator(".quick")
    await expect(feld).to_have_attribute("placeholder", "+ Eintrag, z. B. „15:00 Kaffee“")
    await feld.fill("15:00 Kaffee")
    await feld.press("Enter")
    karte = heute.locator(".card", has_text="Kaffee")
    await expect(karte.locator(".tm")).to_have_text("15:00 · 1 Std.")
    await expect(karte.locator(".ct")).to_have_text("📌 Kaffee")
    await expect(karte.locator(".av.me-av")).to_have_text("I")
    await expect(feld).to_have_value("")
    await expect(feld).to_be_focused()  # bereit für den nächsten Eintrag
    await feld.fill("Kerzen anzünden")
    await feld.press("Enter")
    await expect(heute.locator(".grp")).to_have_text(["Früh", "Vormittag", "Nachmittag", "Abend", "Irgendwann"])
    neu = eintrag(buehne, "Kerzen anzünden")
    assert neu["zeit"] == {"art": "tageszeit", "wert": "irgendwann"} and neu["zustaendig"] == [buehne["personen"]["Ida"]]
    bald = spalte(seite, "bald").locator(".quick")
    await expect(bald).to_have_attribute("placeholder", "+ Eintrag")
    await bald.fill("Punsch kaufen")
    await bald.press("Enter")
    await expect(spalte(seite, "bald").locator(".card", has_text="Punsch kaufen")).to_be_visible()
    assert eintrag(buehne, "Punsch kaufen")["tag"] is None


# ---- Eintrag lesen ---------------------------------------------------------------------------------------------

async def test_eintrag_oeffnen_leseansicht_und_verschieben(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await spalte(seite, buehne["heute"]).locator(".card", has_text="Spaziergang").click()
    dialog = seite.locator("#dlg")
    await expect(dialog).to_have_class("side")  # am Desktop als Seitenleiste, das Board bleibt sichtbar
    assert (await dialog.bounding_box())["width"] == 440
    await expect(dialog.locator(".vk")).to_have_text("Programm")
    await expect(dialog.locator(".vt")).to_have_text("🎉 Spaziergang am See")
    zeilen = dialog.locator(".vl > div")
    await expect(zeilen).to_have_text([
        "Donnerstag, 24. Dezember14:00 bis 15:30 Uhr · 1,5 Std.", "Alle", "Treffpunkt am Bootssteg",
        "Thermoskanne mit Punsch mitnehmen."])
    await expect(dialog.locator(".move .pill")).to_have_text(
        ["Möglichst bald", "Mi 23.", "Do 24.", "Fr 25.", "Sa 26.", "So 27."])
    await expect(dialog.locator('.move .pill[aria-pressed="true"]')).to_have_text("Do 24.")
    await dialog.locator(".move .pill", has_text="Fr 25.").click()
    await expect(dialog.locator('.move .pill[aria-pressed="true"]')).to_have_text("Fr 25.")
    await expect(spalte(seite, "2026-12-25").locator(".card", has_text="Spaziergang")).to_be_visible()
    assert eintrag(buehne, "Spaziergang am See")["tag"] == "2026-12-25"
    # Nach „Möglichst bald“ fällt die Uhrzeit weg.
    await dialog.locator(".move .pill", has_text="Möglichst bald").click()
    await expect(zeilen.first).to_have_text("Möglichst baldohne festen Tag")
    assert eintrag(buehne, "Spaziergang am See")["zeit"] is None
    await dialog.get_by_role("button", name="Fertig").click()
    await expect(dialog).to_be_hidden()


async def test_unterpunkte_und_haken_in_der_leseansicht(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    karte = spalte(seite, buehne["heute"]).locator(".card", has_text="Kartoffelsalat vorbereiten")
    await karte.locator(".cb").press("Enter")  # Karten lassen sich mit der Tastatur öffnen (über ihren Knopf .cb, AC-12)
    dialog = seite.locator("#dlg")
    await expect(dialog.locator(".subs label")).to_have_text(["Kartoffeln kochen", "Brühe ansetzen", "Gurken schneiden", "Abschmecken"])
    await dialog.get_by_label("Gurken schneiden").check()
    await expect(karte.locator(".cnt")).to_have_text("3/4")
    await warte_bis(lambda: [u["erledigt"] for u in eintrag(buehne, "Kartoffelsalat vorbereiten")["unterpunkte"]] == [True, True, True, False])
    await dialog.locator("#vDone").click()
    await expect(dialog.locator(".vk")).to_have_text("Essen · erledigt")
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))
    await seite.keyboard.press("Escape")
    await expect(dialog).to_be_hidden()


async def test_frist_hinweis_oeffnet_den_eintrag(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await spalte(seite, buehne["heute"]).locator(".duehint").click()
    dialog = seite.locator("#dlg")
    await expect(dialog.locator(".vt")).to_have_text("📌 Geschenke einpacken")
    await expect(dialog.locator(".vl > div").first).to_have_text("Möglichst baldspätestens 24.12.")
    await expect(dialog.locator(".vl .who .p")).to_have_text(["IIda", "LLea"])
    await expect(spalte(seite, "2026-12-27").locator(".duehint")).to_have_text("Spätestens an diesem Tag: 📌 Leihstühle zurückbringen")


# ---- Eintrag bearbeiten ----------------------------------------------------------------------------------------

async def test_eintrag_bearbeiten_alle_felder(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await spalte(seite, buehne["heute"]).locator(".card", has_text="Tisch decken").click()
    dialog = seite.locator("#dlg")
    await dialog.get_by_role("button", name="Bearbeiten").click()
    await expect(dialog.locator(".dh h2")).to_have_text("Eintrag bearbeiten")
    await expect(dialog.locator("#e-mehr")).not_to_have_attribute("open", "")  # nichts ausgefüllt: zugeklappt
    await expect(dialog.locator("#e-em")).to_have_text("📌")  # blass das Emoji der Art
    await dialog.locator("#e-t").fill("Festtafel decken")
    await dialog.locator("#e-em").click()
    await expect(dialog.locator("#emgrid .none")).to_have_text("Kein eigenes Emoji (das der Art gilt)")
    await dialog.locator('#emgrid [data-em="🕯️"]').click()
    await expect(dialog.locator("#e-em")).to_have_text("🕯️")
    await dialog.locator(".opt", has_text="Programm").click()
    await expect(dialog.locator("#fristF")).to_be_hidden()  # „Spätestens bis“ nur bei „Möglichst bald“
    await dialog.locator("#e-tag").select_option("2026-12-25")
    await dialog.locator(".opt", has_text="Uhrzeit").click()
    await dialog.locator("#e-uhr").fill("13:15")
    await dialog.locator("#e-dauer").select_option("30")
    await dialog.locator(".opt", has_text="Karl").click()
    await dialog.locator("summary").click()
    await dialog.locator("#e-ort").fill("Esszimmer")
    await dialog.locator("#e-notiz").fill("Das gute Geschirr.")
    await dialog.locator("#e-punkt").fill("Servietten falten")
    await dialog.locator("#e-punkt").press("Enter")
    await dialog.locator("#e-punkt").fill("Kerzen")  # ohne Enter: wird beim Speichern mitgenommen
    await dialog.get_by_label("Kosten").fill("12 €")
    await dialog.get_by_role("button", name="Speichern").click()
    # Danach wieder die Leseansicht
    await expect(dialog.locator(".vt")).to_have_text("🕯️ Festtafel decken")
    await expect(dialog.locator(".vk")).to_have_text("Programm")
    await expect(dialog.locator(".vl > div")).to_have_text([
        "Freitag, 25. Dezember13:15 bis 13:45 Uhr · 30 Min.", "KKarlLLea", "Esszimmer", "Das gute Geschirr.",
        "Servietten faltenKerzen", "Kosten12 €"])
    e = eintrag(buehne, "Festtafel decken")
    assert e["emoji"] == "🕯️" and e["tag"] == "2026-12-25" and e["zeit"] == {"art": "uhrzeit", "beginn": "13:15", "dauer": 30}
    assert e["zustaendig"] == [buehne["personen"]["Karl"], buehne["personen"]["Lea"]] and not e["alle"]
    assert e["ort"] == "Esszimmer" and e["zusatz"] == {str(buehne["felder"]["kosten"]): "12 €"}
    assert [u["text"] for u in e["unterpunkte"]] == ["Servietten falten", "Kerzen"]
    # Erneut bearbeiten: „Weitere Angaben“ ist von selbst offen; „Alle“ ersetzt die Personen; Unterpunkt entfernen.
    await dialog.get_by_role("button", name="Bearbeiten").click()
    await expect(dialog.locator("#e-mehr")).to_have_attribute("open", "")
    await dialog.locator(".opt", has_text="Alle").click()
    await expect(dialog.locator('[name="wer"]:checked')).to_have_count(0)
    await dialog.get_by_role("button", name="„Kerzen“ entfernen").click()
    await dialog.locator("#e-tag").select_option("bald")
    await expect(dialog.locator("#zeitF")).to_be_hidden()
    await dialog.locator("#e-frist").fill("2026-12-26")
    await dialog.get_by_role("button", name="Speichern").click()
    await expect(dialog.locator(".vl > div").first).to_have_text("Möglichst baldspätestens 26.12.")
    e = eintrag(buehne, "Festtafel decken")
    assert e["alle"] and e["zustaendig"] == [] and e["tag"] is None and e["frist"] == "2026-12-26"
    assert [u["text"] for u in e["unterpunkte"]] == ["Servietten falten"]
    # Abbrechen führt zurück zur Leseansicht, ohne zu ändern.
    await dialog.get_by_role("button", name="Bearbeiten").click()
    await dialog.locator("#e-t").fill("Etwas anderes")
    await dialog.get_by_role("button", name="Abbrechen").click()
    await seite.get_by_role("button", name="Verwerfen").click()
    await expect(dialog.locator(".vt")).to_have_text("🕯️ Festtafel decken")
    assert not seite.fehler


async def formular_offen(seite, buehne):
    """Öffnet „Tisch decken“ zum Bearbeiten; gibt Formular-Dialog und Rückfrage zurück."""
    await seite.locator(".card:visible", has_text="Tisch decken").first.click()
    await seite.locator("#vEdit").click()
    return seite.locator("#dlg"), seite.locator("#frage")


@pytest.mark.parametrize("groesse", [HANDY, (375, 560), TABLET, DESKTOP, (1280, 600)])
async def test_speichern_bleibt_im_bild(buehne, groesse):
    seite = await buehne["oeffnen"](groesse)
    dialog, _ = await formular_offen(seite, buehne)
    knopf = dialog.get_by_role("button", name="Speichern")
    await dialog.locator("#e-mehr > summary").click()  # alles ausgeklappt: das Formular ist höher als das Bild
    assert await dialog.evaluate("d => d.scrollHeight > d.clientHeight + 100") or groesse == TABLET
    # GIVEN das lange Formular / WHEN es oben, in der Mitte oder unten steht / THEN ist „Speichern“ ganz im Bild und tippbar.
    for anteil in (0, 0.5, 1):
        await dialog.evaluate("(d, a) => { d.scrollTop = a * (d.scrollHeight - d.clientHeight); }", anteil)
        assert await knopf.evaluate("""k => { const r = k.getBoundingClientRect();
          return r.top >= 0 && r.bottom <= innerHeight && document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === k; }""")
    # THEN verdeckt die Leiste am Ende kein Feld.
    unten = await dialog.locator("#e-mehr").bounding_box()
    leiste = await dialog.locator("#f > .foot").bounding_box()
    assert unten["y"] + unten["height"] <= leiste["y"] + 1


async def test_rueckfrage_auf_jedem_weg_aus_dem_formular(haus, jeder_browser):
    link = haus["neu"]("2026-12-24", "2026-12-26")
    seite = await haus["oeffnen"](link, DESKTOP, womit=jeder_browser)
    await expect(seite.locator("#board .col").first).to_be_visible()
    await seite.evaluate("document.querySelector('#fab').click()")  # am Desktop ist das Plus verborgen
    dialog, frage = seite.locator("#dlg"), seite.locator("#frage")

    async def aussen():
        await seite.mouse.click(200, 450)
    wege = [lambda: dialog.locator("[data-zu]").click(), lambda: dialog.locator("#abbruch").click(), aussen,
            lambda: seite.keyboard.press("Escape")]
    # GIVEN ein neuer Eintrag mit Titel / WHEN man ihn auf irgendeinem Weg verlässt / THEN kommt die Rückfrage, und
    # „Weiter bearbeiten“ führt mit den Eingaben zurück; auch mehrmals hintereinander, auch mit Escape in der Rückfrage.
    await dialog.locator("#e-t").fill("Waffeln")
    for weg in wege + wege[-1:]:
        await weg()
        await expect(frage.locator("h2")).to_have_text("Änderungen speichern?")
        await frage.get_by_role("button", name="Weiter bearbeiten").click()
        await expect(frage).to_be_hidden()
        await expect(dialog.locator("#e-t")).to_have_value("Waffeln")
    for _ in range(3):
        await seite.keyboard.press("Escape")
        await expect(frage).to_be_visible()
        await seite.keyboard.press("Escape")
        await expect(frage).to_be_hidden()
        await expect(dialog.locator("#e-t")).to_have_value("Waffeln")
    # WHEN „Verwerfen“ / THEN ist alles zu und nichts angelegt.
    await dialog.locator("[data-zu]").click()
    await frage.get_by_role("button", name="Verwerfen").click()
    await expect(dialog).to_be_hidden()
    await expect(seite.locator(".card", has_text="Waffeln")).to_have_count(0)
    assert not seite.fehler


async def test_rueckfrage_speichern_und_ohne_aenderung_keine_frage(buehne):
    seite = await buehne["oeffnen"](HANDY)
    dialog, frage = await formular_offen(seite, buehne)
    # GIVEN nichts geändert, oder geändert und zurückgestellt / WHEN man das Formular verlässt / THEN fragt niemand.
    await dialog.locator("#e-t").fill("Anders")
    await dialog.locator("#e-t").fill("Tisch decken")
    await dialog.locator("#abbruch").click()
    await expect(dialog.locator(".vt")).to_contain_text("Tisch decken")
    await expect(frage).to_be_hidden()
    # GIVEN nur ein angefangener Unterpunkt / WHEN schließen, „Speichern“ / THEN ist er gespeichert.
    await dialog.locator("#vEdit").click()
    await dialog.locator("#e-mehr > summary").click()
    await dialog.locator("#e-punkt").fill("Kerzen")
    await dialog.locator("[data-zu]").click()
    await frage.get_by_role("button", name="Speichern").click()
    await expect(dialog.locator(".vt")).to_contain_text("Tisch decken")
    await expect(frage).to_be_hidden()
    assert [u["text"] for u in eintrag(buehne, "Tisch decken")["unterpunkte"]] == ["Kerzen"]
    await dialog.locator("[data-zu]").first.click()
    await expect(dialog).to_be_hidden()
    assert not seite.fehler


async def test_formular_weicht_der_tastatur_aus(buehne):
    seite = await buehne["oeffnen"](HANDY)
    dialog, _ = await formular_offen(seite, buehne)
    # GIVEN das offene Formular / WHEN die Bildschirmtastatur 340 px verdeckt / THEN steht „Speichern“ darüber;
    # WHEN sie zugeht / THEN steht das Formular wieder unten.
    stellen = """h => { const v = visualViewport; Object.defineProperty(v, 'height', { configurable: true, get: () => innerHeight - h });
      v.dispatchEvent(new Event('resize')); }"""
    for tastatur in (340, 0):
        await seite.evaluate(stellen, tastatur)
        kasten = await dialog.bounding_box()
        assert abs(kasten["y"] + kasten["height"] - (HANDY[1] - tastatur)) < 1 and kasten["y"] >= 0, kasten
        await expect(dialog.get_by_role("button", name="Speichern")).to_be_in_viewport(ratio=1)


async def test_fehlermeldung_des_dienstes_laesst_das_formular_offen(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await spalte(seite, buehne["heute"]).locator(".card", has_text="Tisch decken").click()
    dialog = seite.locator("#dlg")
    await dialog.get_by_role("button", name="Bearbeiten").click()
    await dialog.locator(".opt", has_text="Uhrzeit").click()
    await dialog.locator("#e-dauer").evaluate("s => { s.options[0].value = '1'; s.selectedIndex = 0 }")
    await dialog.get_by_role("button", name="Speichern").click()
    await expect(seite.locator("#meldung")).to_have_text("Die Dauer ist ungültig.")
    await expect(dialog.locator(".dh h2")).to_have_text("Eintrag bearbeiten")


async def test_eintrag_loeschen_erst_beim_zweiten_tipp(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await spalte(seite, buehne["heute"]).locator(".card", has_text="Tisch decken").click()
    dialog = seite.locator("#dlg")
    await dialog.get_by_role("button", name="Bearbeiten").click()
    await dialog.get_by_role("button", name="Löschen").click()
    await expect(dialog.locator("#weg")).to_have_text("Wirklich löschen?")
    assert eintrag(buehne, "Tisch decken")
    await dialog.locator("#weg").click()
    await expect(dialog).to_be_hidden()
    await expect(seite.locator("#board .card", has_text="Tisch decken")).to_have_count(0)
    assert "Tisch decken" not in [e["titel"] for e in buehne["planer"].eintraege(buehne["nr"])]


# ---- Filter ----------------------------------------------------------------------------------------------------

async def test_filter(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    heute = spalte(seite, buehne["heute"])
    await seite.click("#fBtn")
    dialog = seite.locator("#dlg")
    await expect(dialog.locator(".dh h2")).to_have_text("Filter")
    await expect(dialog.locator(".sw b")).to_have_text(["Nur meine", "Erledigtes ausblenden", "Vergangene Tage ausblenden"])
    await expect(dialog.locator(".sw small")).to_have_text("Einträge, für die Ida zuständig ist, und Einträge für alle")
    await expect(dialog.locator("#ohneVergangene")).to_be_checked()  # voreingestellt an
    await dialog.locator("#nurMeine").check()
    await expect(heute.locator(".card .ct")).to_have_text(["🍽️ Kartoffelsalat vorbereiten", "🎉 Spaziergang am See", "🎁 Bescherung"])
    await expect(heute.locator(".prog")).to_have_text("1/6")  # der Ring zählt weiter alles
    await dialog.locator("#ohneErledigtes").check()
    await expect(seite.locator("#board .card.done")).to_have_count(0)
    await dialog.locator("#ohneVergangene").uncheck()
    await expect(seite.locator("#board .col")).to_have_count(6)
    await dialog.get_by_role("button", name="Fertig").click()
    await expect(seite.locator("#fBtn .dot")).to_be_visible()
    await expect(seite.locator("#active button")).to_have_text(["Nur meine ✕", "Erledigtes ausgeblendet ✕"])
    await seite.reload()  # das Gerät merkt sich die Filter
    await expect(seite.locator("#active button")).to_have_count(2)
    await expect(seite.locator("#board .col")).to_have_count(6)
    await seite.locator("#active button", has_text="Nur meine").click()
    await expect(heute.locator(".card:not(.done)")).to_have_count(5)
    await seite.locator("#active button").click()
    await expect(seite.locator("#fBtn .dot")).to_have_count(0)
    await expect(heute.locator(".card")).to_have_count(6)


# ---- Tag-Ansicht -----------------------------------------------------------------------------------------------

async def test_tag_ansicht_am_desktop(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await seite.click("#vDay")
    await expect(seite.locator("#board")).to_be_hidden()
    await expect(seite.locator('#strip [aria-pressed="true"]')).to_have_text("Do24")
    await expect(seite.locator("#strip .days button")).to_have_text(["‹", "mögl.bald", "Do24", "Fr25", "Sa26", "So27"])
    heute = seite.locator(f'#pager .pg[data-tag="{buehne["heute"]}"]')
    await expect(heute.locator("h2")).to_have_text("Donnerstag, 24. DezemberHeute")
    await expect(heute.locator(".prog")).to_have_text("1/6")
    assert (await heute.locator(".pgin").bounding_box())["width"] <= 720
    # Zeitspalte links, die Karte zeigt auch Ort und Notiz, die Zeit steht nicht noch einmal auf der Karte.
    zeile = heute.locator(".arow", has_text="Spaziergang")
    await expect(zeile.locator(".at")).to_have_text("14:001,5 Std.")
    await expect(zeile.locator(".card .cd")).to_have_text(["Treffpunkt am Bootssteg", "Thermoskanne mit Punsch mitnehmen."])
    await expect(zeile.locator(".card .tm")).to_have_count(0)
    # Punkt unter Tagen, an denen Ida noch etwas Offenes hat
    await expect(seite.locator('#strip [data-tag="2026-12-25"] .pip')).to_have_count(1)
    await expect(seite.locator('#strip [data-tag="2026-12-26"] .pip')).to_have_count(0)
    # Pfeilknöpfe, Pfeiltasten und die Tagesleiste wechseln den Tag.
    await seite.get_by_role("button", name="Tag weiter").click()
    await expect(seite.locator('#strip [aria-pressed="true"]')).to_have_text("Fr25")
    await expect(seite.locator('#pager .pg[data-tag="2026-12-25"] h2')).to_be_in_viewport()
    await seite.locator("#pager").press("ArrowRight")
    await expect(seite.locator('#strip [aria-pressed="true"]')).to_have_text("Sa26")
    await expect(seite.locator('#pager .pg[data-tag="2026-12-26"] .cf', has_text="Wer bringt mit Ida bringt Stollen mit")).to_be_visible()
    await seite.locator('#strip [data-tag="bald"]').click()
    await expect(seite.locator('#pager .pg[data-tag="bald"] h2')).to_be_in_viewport()
    await expect(seite.locator('#pager .pg[data-tag="bald"] .hint')).to_have_text("Ohne festen Tag. Auf Wunsch mit „spätestens bis“.")
    await seite.locator("#strip .older").click()  # vergangene Tage einblenden
    await expect(seite.locator("#strip .days button")).to_have_count(6)
    await kein_seitliches_rollen(seite)


# ---- Handy -----------------------------------------------------------------------------------------------------

async def test_handy_startet_im_tag_und_wischt(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await expect(seite.locator("#vDay")).to_have_attribute("aria-pressed", "true")
    await expect(seite.locator('#strip [aria-pressed="true"]')).to_have_text("Do24")
    await expect(seite.locator(f'#pager .pg[data-tag="{buehne["heute"]}"] h2')).to_be_in_viewport()
    await expect(seite.locator(".top .mark")).to_be_hidden()
    await expect(seite.locator("#vDay .lbl")).to_be_hidden()
    await expect(seite.locator("#strip .arr").first).to_be_hidden()
    await kein_seitliches_rollen(seite)
    # Wischen: der Ablauf rastet auf dem nächsten Tag ein, die Tagesleiste folgt.
    await seite.locator("#pager").evaluate("p => p.scrollTo({left: p.scrollLeft + p.clientWidth})")
    await expect(seite.locator('#strip [aria-pressed="true"]')).to_have_text("Fr25")
    assert await seite.evaluate("getComputedStyle(document.querySelector('#pager')).scrollSnapType") == "x mandatory"
    # Der Plus-Knopf öffnet das Formular für den gezeigten Tag, als Blatt von unten über die volle Breite.
    await expect(seite.locator("#fab")).to_be_visible()
    await seite.click("#fab")
    dialog = seite.locator("#dlg")
    await expect(dialog.locator(".dh h2")).to_have_text("Neuer Eintrag")
    kasten = await dialog.bounding_box()
    assert kasten["width"] == 390 and round(kasten["y"] + kasten["height"]) == 844
    await expect(dialog.locator("#e-tag")).to_have_value("2026-12-25")
    await expect(dialog.locator('[name="art"]:checked + span')).to_have_text("📌 Aufgabe")
    await expect(dialog.locator('[name="wer"]:checked + span')).to_have_text("Ida")
    await expect(dialog.locator("#weg")).to_have_count(0)
    await dialog.locator("#e-t").fill("Morgenspaziergang")
    await dialog.locator("#e-tz").select_option("frueh")
    await dialog.get_by_role("button", name="Speichern").click()
    await expect(dialog).to_be_hidden()
    tag = seite.locator('#pager .pg[data-tag="2026-12-25"]')
    await expect(tag.locator(".grp").first).to_have_text("Früh")
    await expect(tag.locator(".card").first.locator(".ct")).to_have_text("📌 Morgenspaziergang")
    await expect(tag.locator(".quick")).to_be_visible()  # Schnelleingabe am Ende des Tages
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


async def test_handy_zeitraum_spalten_zum_wischen_und_eintrag_als_blatt(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await seite.click("#vSpan")
    await expect(seite.locator("#fab")).to_be_visible()
    breite = (await seite.locator("#board .col").first.bounding_box())["width"]
    assert abs(breite - 0.86 * (await seite.locator("#board").bounding_box())["width"]) < 2
    assert await seite.evaluate("(b => b.scrollWidth > b.clientWidth)(document.querySelector('#board'))")
    await kein_seitliches_rollen(seite)
    karte = seite.locator("#board .card", has_text="Kartoffelsalat vorbereiten")
    await karte.scroll_into_view_if_needed()
    await karte.locator(".ct").tap()
    dialog = seite.locator("#dlg")
    await expect(dialog.locator(".vt")).to_have_text("🍽️ Kartoffelsalat vorbereiten")
    assert (await dialog.bounding_box())["width"] == 390
    # Verschieben auf dem Handy: die Pillen der Leseansicht
    await dialog.locator(".move .pill", has_text="Sa 26.").tap()
    await warte_bis(lambda: eintrag(buehne, "Kartoffelsalat vorbereiten")["tag"] == "2026-12-26")


# ---- Tablet ----------------------------------------------------------------------------------------------------

async def test_tablet(buehne):
    seite = await buehne["oeffnen"](TABLET)
    await expect(seite.locator("#vSpan")).to_have_attribute("aria-pressed", "true")
    await expect(seite.locator(".top .mark")).to_be_visible()
    await expect(seite.locator("#vSpan .lbl")).to_be_hidden()  # Worte erst ab 900 px
    await expect(seite.locator("#fab")).to_be_hidden()
    breiten = await seite.locator("#board .col").evaluate_all("s => s.map(e => e.getBoundingClientRect().width)")
    assert min(breiten) >= 240
    assert await seite.evaluate("(b => b.scrollWidth > b.clientWidth)(document.querySelector('#board'))")
    await kein_seitliches_rollen(seite)
    await spalte(seite, buehne["heute"]).locator(".card", has_text="Bescherung").locator(".ct").tap()
    dialog = seite.locator("#dlg")
    await expect(dialog.locator(".vt")).to_have_text("🎁 Bescherung")
    kasten = await dialog.bounding_box()
    assert kasten["width"] == 520 and abs(kasten["x"] - (820 - 520) / 2) <= 1  # Dialog mittig
    await dialog.get_by_role("button", name="Schließen").tap()
    await seite.locator("#vDay").tap()
    await expect(seite.locator("#strip .arr").first).to_be_visible()
    await kein_seitliches_rollen(seite)


# ---- Aktuell bleiben, Sprache, Dunkel --------------------------------------------------------------------------

async def test_app_haelt_sich_ueber_den_stand_zaehler_aktuell(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    heute = spalte(seite, buehne["heute"])
    await expect(heute.locator(".card")).to_have_count(6)
    abfragen = []
    seite.on("response", lambda a: abfragen.append(a.status) if "?seit=" in a.url else None)
    feld = heute.locator(".quick")
    await feld.fill("halb getippt")
    # Jemand anderes ändert den Plan (hier direkt im Dienst).
    buehne["planer"].schnelleingabe(buehne["nr"], {"tag": buehne["heute"], "text": "20:30 Weihnachtslieder"}, buehne["personen"]["Tom"])
    await expect(heute.locator(".card", has_text="Weihnachtslieder")).to_be_visible(timeout=NACHZIEHEN_MS)
    await expect(feld).to_have_value("halb getippt")  # Angefangenes übersteht das Auffrischen
    await expect(feld).to_be_focused()
    # Ohne Neues antwortet der Dienst nur „nichts neu“ (beim nächsten Nachziehen, wann immer es unter Last ankommt).
    await warte_bis(lambda: 304 in abfragen and 200 in abfragen, NACHZIEHEN_MS / 1000)


async def test_offene_leseansicht_zieht_nach(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await spalte(seite, buehne["heute"]).locator(".card", has_text="Bescherung").click()
    dialog = seite.locator("#dlg")
    nummer = eintrag(buehne, "Bescherung")["id"]
    buehne["planer"].eintrag_aendern(buehne["nr"], nummer, {"ort": "Am Kamin"})
    await expect(dialog.locator(".vl")).to_contain_text("Am Kamin", timeout=NACHZIEHEN_MS)
    buehne["planer"].eintrag_loeschen(buehne["nr"], nummer)
    await expect(dialog).to_be_hidden(timeout=NACHZIEHEN_MS)


async def test_englisch_fuer_eine_person(buehne):
    buehne["planer"].person_aendern(buehne["nr"], buehne["personen"]["Lea"], {"sprache": "en"})
    seite = await buehne["oeffnen"](DESKTOP, person="Lea")
    heute = spalte(seite, buehne["heute"])
    await expect(heute.locator(".ch .sm")).to_have_text("Today")
    await expect(heute.locator(".ch .wd")).to_have_text("Thursday")
    await expect(seite.locator("html")).to_have_attribute("lang", "en")
    await expect(seite.locator("#zeitraum")).to_have_text("Wed 23 to Sun 27 December · Paula plant")
    await expect(heute.locator(".card", has_text="Spaziergang").locator(".tm")).to_have_text("14:00 · 1.5 h")
    await expect(heute.locator(".quick")).to_have_attribute("placeholder", "+ Add entry, e.g. “15:00 coffee”")
    await seite.click("#fBtn")
    await expect(seite.locator("#dlg .sw b")).to_have_text(["Only mine", "Hide completed", "Hide past days"])


async def test_dunkel_folgt_dem_geraet(buehne):
    seite = await buehne["oeffnen"](HANDY, dunkel=True)
    await expect(seite.locator("#pager .card").first).to_be_visible()
    assert await seite.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(17, 22, 20)"
    assert await seite.evaluate("getComputedStyle(document.querySelector('#pager .card:not(.done)')).backgroundColor") == "rgb(29, 37, 35)"


# ---- Einstellungen ---------------------------------------------------------------------------------------------

async def menue(seite, punkt):
    await seite.click("#meBtn")
    await expect(seite.locator("#dlg h2")).to_have_text("Einstellungen")
    await seite.locator("#dlg .menu button", has_text=punkt).click()


@pytest.mark.parametrize("groesse", [HANDY, TABLET, DESKTOP])
async def test_einstellungen_menue_und_zurueck(buehne, groesse):
    seite = await buehne["oeffnen"](groesse)
    await expect(seite.locator("#meBtn")).to_have_attribute("aria-label", "Einstellungen")
    await seite.click("#meBtn")
    await expect(seite.locator("#dlg .menu b")).to_have_text(
        ["Ida", "Kalender abonnieren", "Mit Claude verbinden", "Erinnerungen", "Sprache", "Was ist neu", "Link für alle", "Titel und Zeitraum", "Personen",
         "Arten", "Zusatzfelder", "Event löschen", "Event wechseln", "Neues Event", "App installieren"])
    await expect(seite.locator("#dlg .menu small")).to_have_text([
        "Namen wechseln", "Das Event in der eigenen Kalender-App sehen", "Den Planer im Gespräch bedienen",
        "Hinweise auf dem Handy", "Deutsch", "Neuerungen der letzten Versionen", buehne["adresse"], "Weihnachtstage · Mi 23. bis So 27. Dezember", "Ida, Karl, Tom, Lea",
        "Programm, Essen, Einkauf, Aufgabe", "Kosten, Wer bringt mit", "Das kann nur der Admin", "Weihnachtstage", "Ein eigenes Event anlegen", "Dieses Event auf den Startbildschirm legen"])
    await expect(seite.locator("#dlg .menu .trenner")).to_have_text(["Dieses Event", "Meine Events"])
    await seite.locator("#dlg .menu button", has_text="Erinnerungen").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Erinnerungen")
    await seite.locator("#dlg button", has_text="Zurück").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Einstellungen")
    await kein_seitliches_rollen(seite)
    assert "style=" not in await seite.inner_html("#dlg")
    await seite.click("#dlg .x")
    await expect(seite.locator("#dlg")).to_be_hidden()
    assert not seite.fehler


@pytest.mark.parametrize("sprache, name, kopieren, kopiert, dunkel", [
    ("de", "Link für alle", "Link kopieren", "Kopiert", False),
    ("en", "Link for everyone", "Copy link", "Copied", True)])
async def test_link_in_den_einstellungen_per_symbol_kopieren(buehne, sprache, name, kopieren, kopiert, dunkel):
    # GIVEN die offenen Einstellungen (#58) / WHEN man das Kopier-Symbol antippt / THEN liegt der Link des offenen
    # Events in der Zwischenablage, und daneben steht „Kopiert“.
    buehne["planer"].person_aendern(buehne["nr"], buehne["personen"]["Ida"], {"sprache": sprache})
    seite = await buehne["oeffnen"](HANDY, dunkel=dunkel)
    await seite.context.grant_permissions(["clipboard-read", "clipboard-write"])
    await seite.click("#meBtn")
    zeile = seite.locator("#dlg .teilen")
    await expect(zeile.locator("b")).to_have_text(name)
    await expect(zeile.locator("small")).to_have_text(buehne["adresse"])
    knopf = zeile.get_by_role("button", name=kopieren, exact=True)
    kasten = await knopf.bounding_box()
    assert kasten["width"] >= 44 and kasten["height"] >= 44, kasten
    await expect(zeile.get_by_role("status")).to_have_text("")
    await knopf.click()
    await expect(zeile.get_by_role("status")).to_have_text(kopiert)
    assert await seite.evaluate("navigator.clipboard.readText()") == buehne["adresse"]
    await kein_seitliches_rollen(seite)
    assert await axe(seite, "color-contrast") == [] and await axe(seite, "button-name") == []
    assert not seite.fehler


async def test_link_in_den_einstellungen_kopieren_gescheitert(buehne):
    # GIVEN ein Browser, der das Kopieren ablehnt / WHEN man tippt / THEN kommt die Meldung und kein „Kopiert“.
    seite = await buehne["oeffnen"](HANDY)
    await seite.evaluate("() => { navigator.clipboard.writeText = () => Promise.reject(new Error('nein')); }")
    await seite.click("#meBtn")
    await seite.click("#linkSymbol")
    await expect(seite.locator("#meldung")).to_have_text("Kopieren hat nicht geklappt. Bitte die Adresse antippen und von Hand kopieren.")
    await expect(seite.locator("#linkStand")).to_have_text("")


# Wortlaut der Seite „Kalender abonnieren“ seit #22 (freigegebener Entwurf A).
KAL_HINWEIS = "Der Kalender hält sich von selbst aktuell; je nach Kalender-App dauert es ein paar Stunden, bis eine Änderung ankommt."
KAL_ALLE_HINWEIS = ("Zeigt alle Events, bei denen du dabei bist; neue kommen von selbst dazu. "
                    "Welche Arten erscheinen, wählst du in jedem Event selbst.")
KAL_LISTE = "Aus diesem Event in meinem Kalender"
KAL_OHNE_ART = "Einträge ohne Art"
KAL_WAHL_HINWEIS = ("Die Wahl gilt nur für dich. Deine Adresse bleibt gleich; die Kalender-App übernimmt die Änderung beim nächsten "
                    "Abgleich. Aus „Möglichst bald“ erscheinen nur Einträge mit Frist.")


async def test_kalender_abonnieren_adresse_kopieren(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await seite.context.grant_permissions(["clipboard-read", "clipboard-write"])
    await menue(seite, "Kalender abonnieren")
    # Seit #22 (AC-22, AC-32) nennt der Hinweis oben die Arten nicht mehr; die Seite hat darunter einen zweiten Hinweis.
    await expect(seite.locator("#kalHinweis")).to_have_text(KAL_HINWEIS)
    kalender = buehne["planer"].adressen(buehne["nr"], buehne["personen"]["Ida"])["kalender"]
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"^http://[^/]+/kalender/{kalender}/alles\.ics$"))
    await seite.click("#kopieren")
    await expect(seite.locator("#kopieren")).to_have_text("Kopiert")
    assert (await seite.evaluate("navigator.clipboard.readText()")).endswith(f"/kalender/{kalender}/alles.ics")
    await seite.locator("#dlg .opt", has_text="Nur meins").click()
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/kalender/{kalender}/meins\.ics$"))
    await expect(seite.locator("#kopieren")).to_have_text("Adresse kopieren")
    await seite.click("#kopieren")
    assert (await seite.evaluate("navigator.clipboard.readText()")).endswith("/meins.ics")
    # Das Abo für alle eigenen Events hat eine eigene Adresse; der Hinweis wechselt mit.
    alle = buehne["planer"].adressen(buehne["nr"], buehne["personen"]["Ida"])["kalender_alle"]
    await seite.locator("#dlg .opt", has_text="Alle meine Events").click()
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/kalender/{alle}/meins\.ics$"))
    await expect(seite.locator("#kalHinweis")).to_have_text(KAL_ALLE_HINWEIS)
    await seite.locator("#dlg .opt", has_text="Alles").click()
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/kalender/{alle}/alles\.ics$"))
    await seite.locator("#dlg .opt", has_text="Dieses Event").click()
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/kalender/{kalender}/alles\.ics$"))
    await expect(seite.locator("#kalHinweis")).to_have_text(KAL_HINWEIS)
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


async def test_mit_claude_verbinden_zeigt_die_adresse_der_person(buehne):
    seite = await buehne["oeffnen"](HANDY, person="Karl")
    await seite.context.grant_permissions(["clipboard-read", "clipboard-write"])
    await menue(seite, "Mit Claude verbinden")
    await expect(seite.locator("#dlg .hint").first).to_contain_text("weiß, dass Karl spricht")
    await expect(seite.locator("#dlg .hint").nth(1)).to_contain_text("Sag Claude: „Nimm dieses Event auf“ und gib ihm diese Adresse.")
    verbindung = buehne["planer"].adressen(buehne["nr"], buehne["personen"]["Karl"])["verbindung"]
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/mcp/{verbindung}$"))
    await seite.click("#kopieren")
    assert (await seite.evaluate("navigator.clipboard.readText()")).endswith(f"/mcp/{verbindung}")
    await kein_seitliches_rollen(seite)


# ---- Anmeldung für Claude (#78, Teil B) --------------------------------------------------------------------------

ANMELDUNG_AN = pytest.mark.parametrize("buehne", [{"anmeldung": True}], indirect=True)


async def mcp_status(buehne, pfad, access=None) -> int:
    """Status eines Werkzeug-Abrufs am Dienst der Bühne: an `/mcp` mit Access-Token oder an einer Adresse."""
    kopf = {"Authorization": f"Bearer {access}"} if access else {}
    async with aiohttp.ClientSession() as sitzung:
        async with sitzung.post(buehne["wurzel"] + pfad, json=anmelden.LISTE, headers=kopf) as antwort:
            return antwort.status


async def test_claude_dialog_ohne_anmeldung(buehne):
    # AC-8 (App): GIVEN Schalter aus / WHEN „Mit Claude verbinden“ / THEN nur die Adresse wie heute, kein Code, keine Liste.
    seite = await buehne["oeffnen"](HANDY, person="Karl")
    await menue(seite, "Mit Claude verbinden")
    verbindung = buehne["planer"].adressen(buehne["nr"], buehne["personen"]["Karl"])["verbindung"]
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/mcp/{verbindung}$"))
    await expect(seite.locator("#dlg")).not_to_contain_text("Anmelden statt Adresse")
    await expect(seite.locator("#codeNeu")).to_have_count(0)
    await expect(seite.locator("#claudeListe")).to_have_count(0)
    assert not seite.fehler


@ANMELDUNG_AN
async def test_claude_code_und_liste(buehne):
    # AC-13: GIVEN Schalter an und eine bestehende Anmeldung / WHEN „Code erzeugen“ / THEN zeigt der Dialog den Code mit
    # Ablaufzeit, die feste Adresse <basis>/mcp zum Kopieren, darunter die Adresse der Verbindung, und die Liste mit
    # Name, „verbunden seit“, „zuletzt benutzt“ und „Über Adresse“.
    ida = buehne["personen"]["Ida"]
    anmelden.direkt_anmelden(buehne["planer"], buehne["nr"], ida, name="Claude")
    seite = await buehne["oeffnen"](HANDY)
    await seite.context.grant_permissions(["clipboard-read", "clipboard-write"])
    await menue(seite, "Mit Claude verbinden")
    await expect(seite.locator("#dlg")).to_contain_text("Anmelden statt Adresse")
    karten = seite.locator("#claudeListe .karte")
    await expect(karten).to_have_count(2)
    await expect(karten.nth(0)).to_contain_text("Claude")
    await expect(karten.nth(0)).to_contain_text(re.compile(r"verbunden seit \d{1,2}\.\d{1,2}\.\d{4}"))
    await expect(karten.nth(0)).to_contain_text(re.compile(r"zuletzt benutzt \d{1,2}\.\d{1,2}\.\d{4}"))
    await expect(karten.nth(1)).to_contain_text("Über Adresse")
    await expect(seite.locator("#claudeListe button", has_text="Trennen")).to_have_count(2)
    await seite.click("#codeNeu")
    await expect(seite.locator("#code")).to_have_text(re.compile(r"^Dein Code: [A-Z0-9]{8}\. Gültig bis \d{1,2}:\d\d\.$"))
    await expect(seite.locator("#mcpAdresse")).to_have_text(buehne["wurzel"] + "/mcp")
    await seite.click("#mcpKopieren")
    assert await seite.evaluate("navigator.clipboard.readText()") == buehne["wurzel"] + "/mcp"
    verbindung = buehne["planer"].adressen(buehne["nr"], ida)["verbindung"]
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/mcp/{verbindung}$"))
    # Der gezeigte Code meldet wirklich an.
    code = re.search(r"[A-Z0-9]{8}", await seite.locator("#code").text_content()).group(0)
    an = Anmeldung(buehne["planer"])
    client_id = an.registrieren({"redirect_uris": [anmelden.RUECK], "client_name": "Claude"})["client_id"]
    assert an.autorisieren(code, client_id, anmelden.RUECK, anmelden.pkce()[1])
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


@ANMELDUNG_AN
async def test_claude_liste_leer(buehne):
    # AC-13 / BED-16: ohne Anmeldung steht ein Satz an Stelle der Liste; „Über Adresse“ bleibt.
    seite = await buehne["oeffnen"](DESKTOP)
    await menue(seite, "Mit Claude verbinden")
    await expect(seite.locator("#claudeListe")).to_contain_text("Noch keine Anmeldung.")
    await expect(seite.locator("#claudeListe .karte")).to_have_count(1)
    await expect(seite.locator("#claudeListe .karte")).to_contain_text("Über Adresse")
    assert not seite.fehler


@ANMELDUNG_AN
async def test_claude_trennen_fragt_vorher_nach_und_wirkt_sofort(buehne):
    # AC-14: GIVEN zwei Anmeldungen / WHEN „Trennen“ und Bestätigen (rot, Fokus auf „Abbrechen“; „Abbrechen“ ändert
    # nichts) / THEN 401 für diese Familie, Karte weg, die andere bleibt; AC-15: „Über Adresse“ trennen gibt eine neue.
    ida = buehne["personen"]["Ida"]
    erste = anmelden.direkt_anmelden(buehne["planer"], buehne["nr"], ida, name="Claude")
    zweite = anmelden.direkt_anmelden(buehne["planer"], buehne["nr"], ida, name="Claude Desktop")
    seite = await buehne["oeffnen"](HANDY)
    await menue(seite, "Mit Claude verbinden")
    frage = seite.locator("#frage")
    karte = seite.locator("#claudeListe .karte", has_text="Claude Desktop")
    await expect(karte).to_have_count(1)
    await karte.locator("button", has_text="Trennen").click()
    await expect(frage).to_be_visible()
    await expect(frage.locator("h2")).to_have_text("Verbindung trennen?")
    await expect(frage).to_contain_text("Über diese Verbindung hat Claude danach keinen Zugang mehr zu deinen Events.")
    await expect(seite.locator("#frageTrennen")).to_have_text("Trennen")
    await expect(seite.locator("#frageTrennen")).to_have_class(re.compile(r"\brot\b"))
    await expect(seite.locator("#frageAbbrechen")).to_be_focused()
    await seite.click("#frageAbbrechen")
    await expect(frage).to_be_hidden()
    await expect(seite.locator("#claudeListe .karte")).to_have_count(3)
    assert await mcp_status(buehne, "/mcp", zweite["access_token"]) == 200
    await karte.locator("button", has_text="Trennen").click()
    await seite.click("#frageTrennen")
    await expect(seite.locator("#meldung")).to_have_text("Verbindung getrennt.")
    await expect(seite.locator("#claudeListe .karte")).to_have_count(2)
    await expect(seite.locator("#claudeListe")).not_to_contain_text("Claude Desktop")
    assert await mcp_status(buehne, "/mcp", zweite["access_token"]) == 401
    assert await mcp_status(buehne, "/mcp", erste["access_token"]) == 200
    # „Über Adresse“: eigener Text der Rückfrage, danach eine neue Adresse auf derselben Seite, die alte ist tot.
    alt = buehne["planer"].adressen(buehne["nr"], ida)["verbindung"]
    await seite.locator("#claudeListe .karte", has_text="Über Adresse").locator("button", has_text="Trennen").click()
    await expect(frage).to_contain_text("Die bisherige Adresse funktioniert danach nicht mehr. Du bekommst eine neue.")
    await seite.click("#frageTrennen")
    await expect(seite.locator("#adresse")).not_to_have_text(re.compile(rf"/mcp/{alt}$"))
    neu = buehne["planer"].adressen(buehne["nr"], ida)["verbindung"]
    assert neu != alt
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/mcp/{neu}$"))
    assert await mcp_status(buehne, f"/mcp/{alt}") == 404
    assert await mcp_status(buehne, f"/mcp/{neu}") == 200
    assert await mcp_status(buehne, "/mcp", erste["access_token"]) == 200
    assert not seite.fehler


async def test_erinnerungen_schalter_werden_je_person_gespeichert(buehne):
    seite = await buehne["oeffnen"](TABLET, person="Tom")
    await menue(seite, "Erinnerungen")
    schalter = seite.locator("#dlg .sw input")
    await expect(schalter).to_have_count(2)
    await expect(schalter.nth(0)).to_be_checked()
    await seite.locator("#dlg .sw", has_text="Wenn eine Frist näherrückt").click()

    def tom():
        return buehne["planer"].person_lesen(buehne["nr"], buehne["personen"]["Tom"])
    await warte_bis(lambda: tom()["erinnerung_frist"] is False)
    assert tom()["erinnerung_eintrag"] is True
    assert buehne["planer"].person_lesen(buehne["nr"], buehne["personen"]["Ida"])["erinnerung_frist"] is True
    await seite.locator("#dlg button", has_text="Zurück").click()
    await seite.locator("#dlg .menu button", has_text="Erinnerungen").click()
    await expect(seite.locator("#dlg .sw input").nth(1)).not_to_be_checked()


async def test_sprache_wechseln_gilt_fuer_die_person(buehne):
    seite = await buehne["oeffnen"](DESKTOP, person="Lea")
    await menue(seite, "Sprache")
    await seite.locator("#dlg .opt", has_text="English").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Language")
    await expect(seite.locator("#dlg .foot button")).to_have_text("Back")
    await expect(spalte(seite, buehne["heute"]).locator(".ch .sm")).to_have_text("Today")
    assert buehne["planer"].person_lesen(buehne["nr"], buehne["personen"]["Lea"])["sprache"] == "en"
    assert buehne["planer"].person_lesen(buehne["nr"], buehne["personen"]["Ida"])["sprache"] == "de"
    await seite.locator("#dlg .foot button").click()
    await expect(seite.locator("#dlg .menu b")).to_have_text(
        ["Lea", "Subscribe to calendar", "Connect to Claude", "Reminders", "Language", "What's new", "Link for everyone", "Title and period", "People", "Types",
         "Extra fields", "Delete event", "Switch event", "New event", "Install app"])
    await expect(seite.locator("#dlg .menu small").nth(4)).to_have_text("English")
    await expect(seite.locator("#dlg .menu small").nth(11)).to_have_text("Only the admin can do this")
    assert not seite.fehler


# ---- Verwaltung ------------------------------------------------------------------------------------------------

def namen(buehne, was):
    return [d.get("name") or d.get("bezeichnung") for d in getattr(buehne["planer"], was)(buehne["nr"])]


@pytest.mark.parametrize("groesse", [HANDY, TABLET, DESKTOP])
async def test_personen_umbenennen_hinzufuegen_entfernen(buehne, groesse):
    seite = await buehne["oeffnen"](groesse)
    await menue(seite, "Personen")
    felder = seite.locator("#dlg [data-text=name]")
    await expect(felder).to_have_count(4)
    await felder.nth(1).fill("Karla")
    await felder.nth(1).press("Enter")
    await warte_bis(lambda: namen(buehne, "personen") == ["Ida", "Karla", "Tom", "Lea"])
    await expect(seite.locator("#dlg .vz .av").nth(1)).to_have_text("K")
    await felder.nth(2).fill("Ida")  # vergeben: Meldung, der alte Name steht wieder da
    await felder.nth(2).press("Enter")
    await expect(seite.locator("#meldung")).to_have_text("Diesen Namen gibt es in diesem Event schon.")
    await expect(felder.nth(2)).to_have_value("Tom")
    await seite.fill("#neuText", "Greta")
    await seite.locator("#neuF button", has_text="Hinzufügen").click()
    await expect(felder).to_have_count(5)
    assert namen(buehne, "personen")[-1] == "Greta"
    await seite.get_by_label("Tom entfernen").click()  # erst der zweite Tipp entfernt
    assert "Tom" in namen(buehne, "personen")
    await seite.locator("#dlg button", has_text="Wirklich entfernen?").click()
    await expect(felder).to_have_count(4)
    assert namen(buehne, "personen") == ["Ida", "Karla", "Lea", "Greta"]
    assert eintrag(buehne, "Leergut wegbringen")["zustaendig"] == []  # der Eintrag bleibt, ohne Zuständigkeit
    await kein_seitliches_rollen(seite)
    assert "style=" not in await seite.inner_html("#dlg")
    await seite.locator("#dlg button", has_text="Zurück").click()
    await expect(seite.locator("#dlg .menu small").nth(8)).to_have_text("Ida, Karla, Lea, Greta")
    assert not [f for f in seite.fehler if "400" not in f]


async def test_wer_sich_selbst_entfernt_wird_neu_gefragt(buehne):
    seite = await buehne["oeffnen"](DESKTOP, person="Lea")
    await menue(seite, "Personen")
    await seite.get_by_label("Lea entfernen").click()
    await seite.locator("#dlg button", has_text="Wirklich entfernen?").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Wer bist du?")
    await expect(seite.locator("#dlg .people button")).to_have_count(3)
    await expect(seite.locator("#dlg .x")).to_have_count(0)


@pytest.mark.parametrize("groesse", [HANDY, DESKTOP])
async def test_arten_verwalten(buehne, groesse):
    seite = await buehne["oeffnen"](groesse)
    nr, planer = buehne["nr"], buehne["planer"]
    await menue(seite, "Arten")
    felder = seite.locator("#dlg [data-text=bezeichnung]")
    await expect(felder).to_have_count(4)
    assert await felder.evaluate_all("f => f.map(x => x.value)") == ["Programm", "Essen", "Einkauf", "Aufgabe"]
    await felder.nth(2).fill("Besorgung")
    await felder.nth(2).press("Enter")
    await warte_bis(lambda: namen(buehne, "arten")[2] == "Besorgung")
    schalter = seite.locator("#dlg [data-an=im_kalender]")
    await expect(schalter.nth(0)).to_be_checked()
    await expect(schalter.nth(2)).not_to_be_checked()
    await seite.locator("#dlg .sw").nth(2).click()
    await warte_bis(lambda: planer.arten(nr)[2]["im_kalender"] is True)
    # Emoji einer Art wählen
    await seite.locator("#dlg [data-emoji]").nth(0).click()
    await seite.locator("#dlg .emgrid button", has_text="🎲").click()
    await warte_bis(lambda: planer.arten(nr)[0]["emoji"] == "🎲")
    await expect(seite.locator("#dlg [data-emoji]").nth(0)).to_have_text("🎲")
    await expect(seite.locator("#dlg .emgrid")).to_have_count(0)
    await expect(spalte(seite, eintrag(buehne, "Festessen")["tag"]).locator(".card", has_text="Festessen").locator(".em")).to_have_text("🎲")
    # Neue Art mit eigenem Emoji
    await seite.locator("#dlg [data-emoji=neu]").click()
    await seite.locator("#dlg .emgrid button", has_text="🚗").click()
    await seite.fill("#neuText", "Fahrt")
    await seite.locator("#neuF button", has_text="Hinzufügen").click()
    await expect(felder).to_have_count(5)
    assert planer.arten(nr)[4] == {"id": planer.arten(nr)[4]["id"], "bezeichnung": "Fahrt", "emoji": "🚗", "im_kalender": True}
    # Art der Schnelleingabe
    await expect(seite.locator("#dlg [name=schnell]:checked + span")).to_contain_text("Aufgabe")
    await seite.locator("#dlg .opt", has_text="Fahrt").click()
    await warte_bis(lambda: planer.event_lesen(nr)["schnell_art"] == planer.arten(nr)[4]["id"])
    # Entfernen: Einträge bleiben ohne Art
    await seite.get_by_label("Essen entfernen").click()
    await seite.locator("#dlg button", has_text="Wirklich entfernen?").click()
    await expect(felder).to_have_count(4)
    assert namen(buehne, "arten") == ["Programm", "Besorgung", "Aufgabe", "Fahrt"]
    assert eintrag(buehne, "Brunch")["art"] is None
    await kein_seitliches_rollen(seite)
    assert "style=" not in await seite.inner_html("#dlg")
    assert not seite.fehler


async def test_zusatzfelder_verwalten(buehne):
    seite = await buehne["oeffnen"](TABLET)
    nr, planer = buehne["nr"], buehne["planer"]
    await menue(seite, "Zusatzfelder")
    felder = seite.locator("#dlg [data-text=bezeichnung]")
    await expect(felder).to_have_count(2)
    assert await felder.evaluate_all("f => f.map(x => x.value)") == ["Kosten", "Wer bringt mit"]
    await expect(seite.locator("#dlg .sw span")).to_have_text(["Steht auf der Karte", "Steht auf der Karte"])
    await seite.locator("#dlg .sw").nth(1).click()
    await warte_bis(lambda: planer.felder(nr)[1]["auf_karte"] is True)
    await felder.nth(0).fill("Preis")
    await felder.nth(0).press("Enter")
    await warte_bis(lambda: namen(buehne, "felder") == ["Preis", "Wer bringt mit"])
    await seite.fill("#neuText", "Preis")
    await seite.press("#neuText", "Enter")
    await expect(seite.locator("#meldung")).to_have_text("Diese Bezeichnung gibt es in diesem Event schon.")
    await seite.fill("#neuText", "Dauer der Anfahrt")
    await seite.press("#neuText", "Enter")
    await expect(felder).to_have_count(3)
    assert planer.felder(nr)[2]["auf_karte"] is False
    await seite.get_by_label("Preis entfernen").click()
    await seite.locator("#dlg button", has_text="Wirklich entfernen?").click()
    await expect(felder).to_have_count(2)
    assert namen(buehne, "felder") == ["Wer bringt mit", "Dauer der Anfahrt"]
    assert eintrag(buehne, "Brunch")["zusatz"] == {}
    await seite.click("#dlg .x")
    await expect(spalte(seite, eintrag(buehne, "Spieleabend")["tag"]).locator(".card", has_text="Spieleabend")).to_contain_text("Tom bringt die Spiele mit")


async def test_verwaltung_auf_englisch(buehne):
    buehne["planer"].person_aendern(buehne["nr"], buehne["personen"]["Lea"], {"sprache": "en"})
    seite = await buehne["oeffnen"](DESKTOP, person="Lea")
    await seite.click("#meBtn")
    await seite.locator("#dlg .menu button", has_text="Types").click()
    await expect(seite.locator("#dlg .sw span").first).to_have_text("Show in calendar (default for everyone)")  # seit #22 (AC-30)
    await expect(seite.locator("#dlg .lb")).to_have_text("Quick entries are created as")
    await expect(seite.get_by_label("Remove Essen")).to_be_visible()

# ---- Ziehen ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("groesse", [TABLET, DESKTOP])
async def test_karte_auf_andere_spalte_ziehen_verschiebt(buehne, groesse):
    seite = await buehne["oeffnen"](groesse)
    heute, morgen = spalte(seite, buehne["heute"]), spalte(seite, eintrag(buehne, "Festessen")["tag"])
    karte = heute.locator(".card", has_text="Tisch decken")
    await expect(karte).to_have_attribute("draggable", "true")
    await karte.drag_to(morgen.locator(".ch"))
    await expect(morgen.locator(".card", has_text="Tisch decken")).to_be_visible()
    await expect(heute.locator(".card", has_text="Tisch decken")).to_have_count(0)
    assert eintrag(buehne, "Tisch decken")["tag"] == eintrag(buehne, "Festessen")["tag"]
    await expect(seite.locator("#board .col.over")).to_have_count(0)
    await expect(seite.locator("#dlg")).to_be_hidden()  # Ziehen öffnet die Karte nicht
    assert not seite.fehler


async def test_ziehen_nach_moeglichst_bald_nimmt_die_zeit_weg(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await spalte(seite, buehne["heute"]).locator(".card", has_text="Bescherung").drag_to(spalte(seite, "bald").locator(".cards"))
    await expect(spalte(seite, "bald").locator(".card", has_text="Bescherung")).to_be_visible()
    assert eintrag(buehne, "Bescherung")["tag"] is None
    assert eintrag(buehne, "Bescherung")["zeit"] is None


async def test_handy_und_tag_ansicht_ohne_ziehen(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await seite.click("#vSpan")
    await expect(seite.locator("#board .card").first).to_be_visible()
    await expect(seite.locator("#board .card[draggable]")).to_have_count(0)
    await expect(seite.locator("#pager .card[draggable]")).to_have_count(0)


# ---- Events für alle ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("groesse", [HANDY, DESKTOP])
async def test_neues_event_anlegen_link_weitergeben_und_wechseln(buehne, groesse):
    planer = buehne["planer"]
    seite = await buehne["oeffnen"](groesse, person="Karl")
    await seite.context.grant_permissions(["clipboard-read", "clipboard-write"])
    await menue(seite, "Neues Event")
    await expect(seite.locator("#dlg .hint").last).to_have_text("Du bist als Karl sofort dabei. Titel und Zeitraum kannst später nur du ändern.")
    await kein_seitliches_rollen(seite)
    assert "style=" not in await seite.inner_html("#dlg")
    await seite.fill("#ev-t", "Sommerfest")
    await seite.fill("#ev-a", "2027-07-03")
    await seite.dispatch_event("#ev-a", "change")
    assert await seite.input_value("#ev-b") == "2027-07-03"  # der letzte Tag folgt dem ersten, bis man ihn setzt
    await seite.fill("#ev-b", "2027-07-02")
    await seite.locator("#dlg button", has_text="Anlegen").click()
    await expect(seite.locator("#meldung")).to_have_text("Der letzte Tag darf nicht vor dem ersten liegen.")
    await seite.fill("#ev-b", "2027-07-04")
    await seite.fill("#ev-m", "Karl@Beispiel.example")
    await seite.locator("#dlg button", has_text="Anlegen").click()
    # Das neue Event öffnet sich; Karl ist dort schon dabei und sieht den Link zum Weitergeben.
    await expect(seite.locator("#dlg h2")).to_have_text("Sommerfest ist angelegt")
    neu = next(e for e in planer.events() if e["titel"] == "Sommerfest")
    assert seite.url.endswith("/e/" + neu["schluessel"])
    await expect(seite.locator("#link")).to_have_text(seite.url)
    await seite.click("#linkKopieren")
    await expect(seite.locator("#linkKopieren")).to_have_text("Kopiert")
    assert await seite.evaluate("navigator.clipboard.readText()") == seite.url
    assert [p["name"] for p in planer.personen(neu["id"])] == ["Karl"] and neu["anleger"] == planer.personen(neu["id"])[0]["id"]
    assert neu["hat_email"] and [e["id"] for e in planer.events_zu_email("karl@beispiel.example")] == [neu["id"]]
    await seite.click("#dlg .x")
    await expect(seite.locator(".ev h1")).to_have_text("Sommerfest")
    await seite.reload()
    await expect(seite.locator("#dlg")).to_be_hidden()  # der Hinweis kommt nur einmal, und „Wer bist du?“ gar nicht
    # Zurück zum ersten Event über „Event wechseln“.
    await menue(seite, "Event wechseln")
    await expect(seite.locator("#dlg .menu b")).to_have_text(["Weihnachtstage", "Sommerfest"])
    await expect(seite.locator("#dlg .menu button", has_text="Sommerfest").locator(".da")).to_have_text("gerade offen")
    await kein_seitliches_rollen(seite)
    await seite.locator("#dlg .menu button", has_text="Weihnachtstage").click()
    await expect(seite.locator(".ev h1")).to_have_text("Weihnachtstage")
    assert seite.url == buehne["adresse"]
    assert not [f for f in seite.fehler if "400" not in f]


async def test_titel_und_zeitraum_aendert_nur_wer_angelegt_hat(buehne):
    planer = buehne["planer"]
    neu = planer.event_anlegen_durch(buehne["nr"], buehne["personen"]["Ida"], {"titel": "Sommerfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Karl"]})
    ida, karl = [p["id"] for p in planer.personen(neu["id"])]
    pfad = buehne["adresse"].rsplit("/", 1)[0] + "/" + neu["schluessel"]

    async def als(person):
        seite = await buehne["oeffnen"](DESKTOP, person=None, pfad=pfad)
        await seite.locator("#dlg .people button", has_text=person).click()
        await menue(seite, "Titel und Zeitraum")
        return seite

    seite = await als("Karl")
    await expect(seite.locator("#dlg .hint")).to_have_text(
        ["Freitag, 2. Juli bis Samstag, 3. Juli", "Titel und Zeitraum ändert Ida; diese Person hat das Event angelegt."])
    await expect(seite.locator("#link")).to_have_text(pfad)
    await expect(seite.locator("#dlg input, #evWeg")).to_have_count(0)
    # Im Event des Betreibers steht dort der Betreiber.
    erstes = await buehne["oeffnen"](HANDY)
    await menue(erstes, "Titel und Zeitraum")
    await expect(erstes.locator("#dlg .hint").nth(1)).to_have_text("Titel und Zeitraum ändert der Admin.")
    await kein_seitliches_rollen(erstes)

    seite = await als("Ida")
    await seite.fill("#ev-t", "Gartenfest")
    await seite.fill("#ev-b", "2027-07-04")
    await seite.fill("#ev-m", "ida@beispiel.example")
    await seite.locator("#dlg button", has_text="Speichern").click()
    await expect(seite.locator("#dlg .menu small").nth(7)).to_have_text("Gartenfest · Fr 2. bis So 4. Juli")
    await expect(seite.locator(".ev h1")).to_have_text("Gartenfest")
    assert planer.event_lesen(neu["id"])["letzter_tag"] == "2027-07-04" and planer.event_lesen(neu["id"])["hat_email"]
    await seite.locator("#dlg .menu button", has_text="Titel und Zeitraum").click()
    assert await seite.input_value("#ev-m") == ""  # die Adresse zeigt die App niemandem
    await expect(seite.locator("#dlg .fld .hint")).to_contain_text("Es ist eine Adresse hinterlegt.")
    await seite.click("#evOhne")
    await warte_bis(lambda: not planer.event_lesen(neu["id"])["hat_email"])
    await expect(seite.locator("#evOhne")).to_have_count(0)
    # Gelöscht wird nicht mehr hier, sondern auf der eigenen Seite „Event löschen“ (siehe unten, Nachtrag 10).
    await expect(seite.locator("#ev-t")).to_be_visible()
    await expect(seite.locator("#evWeg")).to_have_count(0)


# ---- Ohne Netz, installierbar, Erinnerungen (Paket 6) --------------------------------------------------------------

async def helfer_bereit(seite):
    """Der Service Worker hat die App bevorratet und betreut die Seite."""
    await seite.evaluate("navigator.serviceWorker.ready.then(() => new Promise(fertig => { const pruefen = () => "
                         "navigator.serviceWorker.controller ? fertig() : setTimeout(pruefen, 50); pruefen(); }))")


@pytest.mark.parametrize("groesse", [HANDY, DESKTOP])
async def test_ohne_netz_bleibt_der_plan_und_haken_werden_nachgetragen(buehne, groesse):
    seite = await buehne["oeffnen"](groesse)
    wo = "#pager" if groesse == HANDY else "#board"
    karte = seite.locator(f"{wo} .card", has_text="Kartoffelsalat vorbereiten")
    await expect(karte).to_be_visible()
    await helfer_bereit(seite)
    zeile = seite.locator("#netz")
    await expect(zeile).to_be_hidden()
    assert not seite.fehler
    await seite.context.set_offline(True)
    await karte.locator(".chk").click()
    await expect(karte).to_have_class(re.compile("done"))
    await expect(zeile).to_have_text("Ohne Netz, Haken werden nachgetragen")
    assert eintrag(buehne, "Kartoffelsalat vorbereiten")["erledigt"] is False
    # Neu öffnen ohne Netz: App, Texte und der zuletzt geladene Plan kommen vom Gerät, der Haken bleibt sichtbar.
    await seite.reload()
    await expect(karte).to_have_class(re.compile("done"))
    await expect(zeile).to_be_visible()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    assert await seite.evaluate("document.fonts.check('700 20px \"Bricolage Grotesque\"')")
    # Alles andere wartet auf das Netz.
    feld = seite.locator(f"{wo} .quick").first
    await feld.fill("15:00 Kaffee")
    await feld.press("Enter")
    await expect(seite.locator("#meldung")).to_have_text("Ohne Netz geht nur Abhaken.")
    await seite.context.set_offline(False)
    await warte_bis(lambda: eintrag(buehne, "Kartoffelsalat vorbereiten")["erledigt"] is True, 10)
    await expect(zeile).to_be_hidden()
    await expect(karte).to_have_class(re.compile("done"))
    assert await seite.evaluate("localStorage.getItem('paula.offen.' + location.pathname.split('/')[2])") in ("{}", None)


async def test_unterpunkt_ohne_netz_abhaken(buehne):
    seite = await buehne["oeffnen"](TABLET)
    e = next(x for x in buehne["planer"].eintraege(buehne["nr"]) if any(not u["erledigt"] for u in x["unterpunkte"]))
    punkt = next(u for u in e["unterpunkte"] if not u["erledigt"])
    await helfer_bereit(seite)
    await seite.locator(f'#board .card[data-id="{e["id"]}"]').click()
    await seite.context.set_offline(True)
    await seite.locator(f'#dlg [data-punkt="{punkt["id"]}"]').check()
    await expect(seite.locator("#netz")).to_be_visible()
    await seite.context.set_offline(False)

    def erledigt():
        return next(u for u in buehne["planer"].eintrag_lesen(buehne["nr"], e["id"])["unterpunkte"] if u["id"] == punkt["id"])["erledigt"]
    await warte_bis(erledigt, 10)
    await expect(seite.locator(f'#dlg [data-punkt="{punkt["id"]}"]')).to_be_checked()


async def test_erinnerungen_ohne_einrichtung_und_installieren(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await menue(seite, "Erinnerungen")
    await expect(seite.locator("#dlg .sw input")).to_have_count(2)
    await expect(seite.locator("#dlg .hint").last).to_have_text("Einträge mit Uhrzeit: 30 Minuten vorher. Ohne Uhrzeit und Fristen: am Morgen des Tages um 8.")
    await seite.locator("#dlg button", has_text="Auf diesem Gerät einschalten").click()
    await expect(seite.locator("#dlg .db p").first).to_have_text("Erinnerungen sind bei diesem Planer noch nicht eingerichtet.")
    await seite.locator("#dlg button", has_text="Zurück").click()
    await seite.locator("#dlg .menu button", has_text="App installieren").click()
    await expect(seite.locator("#dlg h2")).to_have_text("App installieren")
    await expect(seite.locator("#dlg .db p").first).to_have_text("Im Menü des Browsers gibt es dafür „App installieren“ oder „Zum Startbildschirm hinzufügen“.")
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


async def test_erinnerungen_auf_dem_geraet_ein_und_ausschalten(aiohttp_server, planer, browser):
    """Mit eingerichteter Instanz: Das Gerät meldet sich mit Abo und Zeitzone an und wieder ab.

    Den Push-Dienst des Browsers gibt es im Test nicht; an seiner Stelle steht ein erfundenes Abo.
    """
    from paula import push

    daten = beispiel.anlegen(planer)
    geheim = push.schluessel_erzeugen()
    server = await aiohttp_server(app_bauen(Einstellungen(daten=":memory:", push_schluessel=geheim, push_kontakt="mailto:paula@example.org"), planer))
    ursprung = f"http://{server.host}:{server.port}"
    kontext = await browser.new_context(viewport={"width": 390, "height": 844}, locale="de-DE", timezone_id="Europe/Berlin")
    await kontext.add_init_script(ERLAUBNIS % "default")
    schluessel = daten["event"]["schluessel"]
    abo = {"endpoint": "https://fcm.googleapis.com/fcm/send/erfunden-geraet",
           "keys": {"p256dh": push.oeffentlich(push.schluessel_erzeugen()), "auth": push.b64(bytes(16))}}
    await kontext.add_init_script("""(() => {
      const abo = %s; let an = null;
      localStorage.setItem('paula.%s', '{"ich": %d}');
      const echt = { endpoint: abo.endpoint, toJSON: () => abo, unsubscribe: async () => { an = null; return true; } };
      PushManager.prototype.subscribe = async function (wahl) { window.pushWahl = wahl; an = echt; return echt; };
      PushManager.prototype.getSubscription = async () => an;
    })()""" % (json.dumps(abo), schluessel, daten["personen"]["Ida"]))
    seite = await kontext.new_page()
    await seite.goto(f"{ursprung}/e/{schluessel}")
    await menue(seite, "Erinnerungen")
    await seite.locator("#dlg button", has_text="Auf diesem Gerät einschalten").click()
    await expect(seite.locator("#dlg .an span")).to_have_text("Auf diesem Gerät eingeschaltet")
    assert await seite.evaluate("pushWahl.userVisibleOnly && pushWahl.applicationServerKey.length") == 65
    geraete = planer.geraete()
    assert [(g["person"], g["endpunkt"], g["zeitzone"]) for g in geraete] == [(daten["personen"]["Ida"], abo["endpoint"], "Europe/Berlin")]
    await expect(seite.locator("#dlg .sw input")).to_have_count(2)
    await seite.locator("#dlg button", has_text="Ausschalten").click()
    await expect(seite.locator("#dlg button", has_text="Auf diesem Gerät einschalten")).to_be_visible()
    assert planer.geraete() == []
    await kontext.close()


# ---- Name des Events auf dem Startbildschirm (Issue #59) ------------------------------------------------------------
# Das Symbol trägt den Titel des Events und öffnet immer genau dieses Event (docs/specs/feature/event-name-startbildschirm.md).

NAME_AUF_DEM_STARTBILDSCHIRM = 'meta[name="apple-mobile-web-app-title"]'


def zweites_event(buehne):
    return buehne["planer"].event_anlegen_durch(buehne["nr"], buehne["personen"]["Ida"], {
        "titel": "Gartenfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-04"})


async def test_installierte_app_bleibt_im_event_der_adresse(buehne):
    # AC-6, AC-7: GIVEN als App gestartet, zuletzt war „Gartenfest“ offen / WHEN die Adresse von „Weihnachtstage“
    # öffnet / THEN bleibt sie dort; die Infoseite führt weiter in das zuletzt geöffnete Event.
    anderes = zweites_event(buehne)
    basis = buehne["adresse"].rsplit("/e/", 1)[0]
    seite = await buehne["oeffnen"](HANDY)
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await seite.goto(basis + "/e/" + anderes["schluessel"])
    await seite.locator("#dlg button", has_text="Ida").click()
    await expect(seite.locator("#titel")).to_have_text("Gartenfest")
    assert await seite.evaluate("localStorage.getItem('paula.zuletzt')") == anderes["schluessel"]
    await seite.goto(basis + "/")
    await expect(seite.get_by_role("link", name="Zu deinen Events", exact=True)).to_have_attribute("href", "/e/" + anderes["schluessel"])
    # Dasselbe Gerät öffnet das Symbol von „Weihnachtstage“. Ein neues Fenster ist ein neuer Start der App.
    await seite.context.add_init_script("matchMedia = (alt => q => q.includes('standalone') ? { matches: true } : alt(q))(matchMedia.bind(window))")
    app = await seite.context.new_page()
    besucht = []
    app.on("framenavigated", lambda f: besucht.append(f.url))
    await app.goto(buehne["adresse"])
    await expect(app.locator("#titel")).to_have_text("Weihnachtstage")
    assert besucht == [buehne["adresse"]] and app.url == buehne["adresse"], besucht
    assert await app.evaluate("sessionStorage.getItem('paula.gestartet')") is None
    assert await app.evaluate("localStorage.getItem('paula.zuletzt')") == buehne["adresse"].rsplit("/", 1)[1]
    await app.click("#meBtn")
    await expect(app.locator("#dlg .menu b").last).to_have_text("Neues Event")  # installiert: kein „App installieren“ mehr


async def test_meta_angabe_traegt_den_titel_des_events(buehne):
    # AC-4: GIVEN ein Event / WHEN die Seite gezeichnet ist / THEN trägt die Angabe für den Startbildschirm seinen
    # Titel, auch ohne Netz aus dem Vorrat und nach einer Umbenennung mit Neuladen.
    seite = await buehne["oeffnen"](HANDY)
    name = seite.locator(NAME_AUF_DEM_STARTBILDSCHIRM)
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await expect(name).to_have_count(1)
    await expect(name).to_have_attribute("content", "Weihnachtstage")
    await helfer_bereit(seite)
    await seite.context.set_offline(True)
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await expect(name).to_have_attribute("content", "Weihnachtstage")
    await seite.context.set_offline(False)
    titel = "Omas „Runder“ & 🎉"
    buehne["planer"].event_aendern(buehne["nr"], {"titel": titel})
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text(titel, timeout=NACHZIEHEN_MS)
    await expect(name).to_have_attribute("content", titel)


async def test_manifest_kommt_am_vorrat_vorbei_mit_neuem_titel(buehne):
    # AC-2: GIVEN der Helfer betreut die Seite / WHEN das Event umbenannt und das Manifest erneut geholt wird / THEN
    # trägt es den neuen Titel, und im Vorrat liegt kein Manifest.
    seite = await buehne["oeffnen"](HANDY)
    await helfer_bereit(seite)
    holen = "fetch('?manifest').then(a => a.json()).then(m => [m.name, m.short_name])"
    assert await seite.evaluate(holen) == ["Weihnachtstage", "Weihnachtstage"]
    buehne["planer"].event_aendern(buehne["nr"], {"titel": "Winterfest"})
    assert await seite.evaluate(holen) == ["Winterfest", "Winterfest"]
    assert await seite.evaluate("""(async () => { const da = [];
      for (const k of await caches.keys()) for (const r of await (await caches.open(k)).keys()) da.push(r.url);
      return da.filter(u => u.includes('manifest')); })()""") == []


# ---- Haken ohne Netz robuster (Issue #28) --------------------------------------------------------------------------

# Zählt die Bitten an den Browser, die Daten nicht zu verdrängen; ANTWORT ist, was `persist()` tut.
BITTE_ZAEHLEN = """(() => { window.__bitten = 0;
  const persist = () => { window.__bitten++; ANTWORT; };
  Object.defineProperty(Navigator.prototype, 'storage', { get: () => ({ persist }) }); })()"""
OHNE_SPEICHERVERWALTUNG = "Object.defineProperty(Navigator.prototype, 'storage', { get: () => undefined })"
BITTE_UM_SPEICHER = {  # Fall -> (als App geöffnet?, Init-Skript, erwartete Zahl der Bitten)
    "browser_tab": (False, BITTE_ZAEHLEN.replace("ANTWORT", "return Promise.resolve(true)"), 0),
    "als_app": (True, BITTE_ZAEHLEN.replace("ANTWORT", "return Promise.resolve(true)"), 1),
    "browser_lehnt_ab": (True, BITTE_ZAEHLEN.replace("ANTWORT", "return Promise.reject(new Error('erfundene Ablehnung'))"), 1),
    "persist_wirft": (True, BITTE_ZAEHLEN.replace("ANTWORT", "throw new Error('erfundener Fehler')"), 1),
    "ohne_speicherverwaltung": (True, OHNE_SPEICHERVERWALTUNG, None),
}
VORGEMERKT = "localStorage.getItem('paula.offen.' + location.pathname.split('/')[2])"


async def nichts_vorgemerkt(seite, sekunden=10):
    """Wartet, bis die App alle vorgemerkten Haken beim Dienst nachgetragen und gestrichen hat."""
    for _ in range(sekunden * 20):
        if await seite.evaluate(VORGEMERKT) == "{}":
            return
        await asyncio.sleep(0.05)
    raise AssertionError("vorgemerkt bleibt: " + str(await seite.evaluate(VORGEMERKT)))


@pytest.mark.parametrize("fall", list(BITTE_UM_SPEICHER))
async def test_abgelegte_app_bittet_um_dauerhaften_speicher(buehne, fall):
    als_app, skript, erwartet = BITTE_UM_SPEICHER[fall]
    seite = await buehne["oeffnen"](HANDY)
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    # GIVEN dasselbe Gerät öffnet Paula als abgelegte App oder im Browser-Tab / WHEN die App startet
    for vorweg in ([ALS_APP] if als_app else []) + [skript]:
        await seite.context.add_init_script(vorweg)
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await expect(seite.locator("#pager .card", has_text="Kartoffelsalat vorbereiten")).to_be_visible()
    assert await seite.evaluate("matchMedia('(display-mode: standalone)').matches") is als_app  # der Aufbau stimmt
    # THEN geht als App genau eine Bitte an den Browser, im Tab keine, auch nicht beim späteren Nachfragen.
    await neu_geladen(seite)
    if erwartet is None:
        assert await seite.evaluate("navigator.storage === undefined")
    else:
        assert await seite.evaluate("window.__bitten") == erwartet
    # THEN startet die App ohne Fehler, auch wenn der Browser ablehnt, `persist()` wirft oder es gar nicht kennt.
    assert not seite.fehler, seite.fehler


async def test_haken_bleibt_vorgemerkt_wenn_der_dienst_gestoert_ist(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    karte = spalte(seite, buehne["heute"]).locator(".card", has_text="Tisch decken")
    await expect(karte).to_be_visible()
    nr = eintrag(buehne, "Tisch decken")["id"]
    versuche = []

    async def gestoert(weg):
        versuche.append(weg.request.method)
        await weg.fulfill(status=500, content_type="application/json", body='{"fehler": "erfunden"}')
    # GIVEN der Dienst ist gestört (antwortet auf den Haken mit 500) / WHEN abgehakt wird
    await seite.route(re.compile(rf"/api/e/[^/]+/eintraege/{nr}$"), gestoert)
    await karte.locator(".chk").click()
    await warte_bis(lambda: len(versuche) >= 1)
    # THEN bleibt der Haken sichtbar und vorgemerkt, auch nach weiteren Versuchen und nach dem Neuladen der Seite.
    await seite.evaluate("dispatchEvent(new Event('online'))")
    await warte_bis(lambda: len(versuche) >= 2)
    await seite.wait_for_timeout(200)
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))
    assert json.loads(await seite.evaluate(VORGEMERKT)) == {f"e{nr}": True}
    assert eintrag(buehne, "Tisch decken")["erledigt"] is False
    await seite.reload()
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))
    await warte_bis(lambda: len(versuche) >= 3)
    await seite.wait_for_timeout(200)
    assert json.loads(await seite.evaluate(VORGEMERKT)) == {f"e{nr}": True}
    assert set(versuche) == {"PATCH"} and eintrag(buehne, "Tisch decken")["erledigt"] is False
    # WHEN der Dienst sich erholt / THEN wird nachgetragen und der Vormerker gestrichen.
    await seite.unroute(re.compile(rf"/api/e/[^/]+/eintraege/{nr}$"))
    await seite.evaluate("dispatchEvent(new Event('online'))")
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["erledigt"] is True, 10)
    await nichts_vorgemerkt(seite)
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))
    await expect(seite.locator("#netz")).to_be_hidden()


async def test_haken_waehrend_des_nachtragens_erneut_umgestellt(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    karte = spalte(seite, buehne["heute"]).locator(".card", has_text="Tisch decken")
    await expect(karte).to_be_visible()
    nr = eintrag(buehne, "Tisch decken")["id"]
    wuensche, weiter = [], asyncio.Event()

    async def verzoegert(weg):
        wuensche.append(json.loads(weg.request.post_data)["erledigt"])
        if len(wuensche) == 1:
            await weiter.wait()  # die Antwort auf den ersten Haken lässt auf sich warten
        await weg.continue_()
    await seite.route(re.compile(rf"/api/e/[^/]+/eintraege/{nr}$"), verzoegert)
    # GIVEN der erste Haken ist unterwegs / WHEN derselbe Haken zurückgestellt wird
    await karte.locator(".chk").click()
    await warte_bis(lambda: wuensche == [True])
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))
    await karte.locator(".chk").click()
    await expect(karte).not_to_have_class(re.compile(r"\bdone\b"))
    assert json.loads(await seite.evaluate(VORGEMERKT)) == {f"e{nr}": False}
    weiter.set()
    # THEN gilt am Ende der letzte Wunsch, beim Dienst und in der Anzeige, und kein Vormerker bleibt hängen.
    await nichts_vorgemerkt(seite)
    assert wuensche == [True, False]
    assert eintrag(buehne, "Tisch decken")["erledigt"] is False
    await neu_geladen(seite)
    await expect(karte).not_to_have_class(re.compile(r"\bdone\b"))
    await expect(karte.locator(".chk")).to_have_attribute("aria-pressed", "false")
    assert json.loads(await seite.evaluate(VORGEMERKT)) == {}
    assert not seite.fehler, seite.fehler


# ---- Seiten ohne Event (Paket 7) -----------------------------------------------------------------------------------

@pytest.fixture
async def ohne_event(aiohttp_server, planer, browser, tmp_path):
    """Dienst mit Beispiel-Event, Betreiber-Schlüssel und Postfach-Datei; öffnet eine Seite ohne Event."""
    daten = beispiel.anlegen(planer)
    ida = daten["personen"]["Ida"]
    planer.event_anlegen_durch(daten["event"]["id"], ida, {
        "titel": "Silvester am See", "erster_tag": "2026-12-31", "letzter_tag": "2027-01-01", "email": "ida@beispiel.example"})
    postfach = tmp_path / "mails.jsonl"
    einstellungen = Einstellungen(daten=":memory:", betreiber_schluessel="betreiber-geheim", mail_datei=str(postfach))
    server = await aiohttp_server(app_bauen(einstellungen, planer))

    async def oeffnen(pfad, groesse=HANDY, sprache="de-DE"):
        kontext = await browser.new_context(viewport={"width": groesse[0], "height": groesse[1]}, locale=sprache)
        seite = await kontext.new_page()
        seite.fehler = []
        seite.on("pageerror", lambda f: seite.fehler.append(str(f)))
        await seite.goto(f"http://{server.host}:{server.port}{pfad}")
        return seite

    return {"oeffnen": oeffnen, "postfach": postfach, "planer": planer, "server": server}


async def test_link_erneut_schicken(ohne_event):
    seite = await ohne_event["oeffnen"]("/link")  # die Startadresse zeigt seit Issue #40 die Infoseite
    await expect(seite.get_by_role("heading", name="Link verloren?")).to_be_visible()
    await seite.get_by_label("E-Mail-Adresse").fill("keine-adresse")
    await seite.get_by_role("button", name="Links schicken").click()
    await expect(seite.get_by_role("alert")).to_have_text("Die E-Mail-Adresse ist ungültig.")
    await seite.get_by_label("E-Mail-Adresse").fill("ida@beispiel.example")
    await seite.get_by_role("button", name="Links schicken").click()
    await expect(seite.get_by_role("heading", name="Schau in dein Postfach")).to_be_visible()
    await warte_bis(lambda: ohne_event["postfach"].exists())
    assert "Silvester am See" in ohne_event["postfach"].read_text(encoding="utf-8")
    await seite.get_by_role("button", name="Andere Adresse").click()
    await expect(seite.get_by_label("E-Mail-Adresse")).to_have_value("ida@beispiel.example")
    await kein_seitliches_rollen(seite)
    assert not seite.fehler
    englisch = await ohne_event["oeffnen"]("/link", sprache="en-GB")
    await expect(englisch.get_by_role("heading", name="Lost your link?")).to_be_visible()


async def test_betreiber_seite(ohne_event):
    seite = await ohne_event["oeffnen"]("/admin", groesse=TABLET)
    await seite.get_by_label("Admin-Schlüssel").fill("falsch")
    await seite.get_by_role("button", name="Anmelden").click()
    await expect(seite.get_by_role("alert")).to_have_text("Der Schlüssel passt nicht.")
    await seite.get_by_label("Admin-Schlüssel").fill("betreiber-geheim")
    await seite.get_by_role("button", name="Anmelden").click()
    await expect(seite.get_by_role("heading", name="Weihnachtstage")).to_be_visible()
    await expect(seite.get_by_text("angelegt von Ida")).to_be_visible()
    await seite.get_by_text("Neues Event").click()
    await seite.get_by_label("Titel").fill("Gartenfest")
    await seite.get_by_label("Erster Tag").fill("2027-06-12")
    await seite.get_by_label("Letzter Tag").fill("2027-06-13")
    await seite.get_by_label("Personen (freiwillig)").fill("Ida, Karl")
    await seite.get_by_role("button", name="Anlegen", exact=True).click()
    await expect(seite.get_by_role("heading", name="Gartenfest ist angelegt")).to_be_visible()
    event = next(e for e in ohne_event["planer"].events() if e["titel"] == "Gartenfest")
    assert [p["name"] for p in ohne_event["planer"].personen(event["id"])] == ["Ida", "Karl"]
    await expect(seite.locator("#neu .addr span")).to_have_text(re.compile(r"/e/" + re.escape(event["schluessel"]) + "$"))
    # Das Gerät bleibt angemeldet; Löschen braucht einen zweiten Tipp.
    await seite.reload()
    eintrag = seite.locator(".betreiber-event", has=seite.get_by_role("heading", name="Gartenfest"))
    await eintrag.get_by_role("button", name="Löschen").click()
    assert any(e["titel"] == "Gartenfest" for e in ohne_event["planer"].events())
    await eintrag.get_by_role("button", name="Wirklich löschen?").click()
    await expect(seite.get_by_role("heading", name="Gartenfest")).to_have_count(0)
    assert not any(e["titel"] == "Gartenfest" for e in ohne_event["planer"].events())
    await seite.get_by_role("button", name="Abmelden").click()
    await expect(seite.get_by_label("Admin-Schlüssel")).to_be_visible()
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


# ---- Befunde der Live-Prüfung (Issue #8) ---------------------------------------------------------------------------
# Je Befund eine Prüfung; die Nummern (AC-…) stehen in docs/specs/bugfix/befunde-live-pruefung.md.

GROSS, KLEIN = (1440, 900), (375, 812)
LANGER_TITEL = "Großes Familientreffen zum achtzigsten Geburtstag von Tante Greta am See"
# Trifft ein Tipp 21 px neben der Mitte (links, rechts, oben, unten) noch dieses Element? Dann ist es 44 × 44 px groß
# zu treffen, auch wenn es kleiner aussieht; verdeckt etwas die Fläche, zählt das nicht.
TIPP = """el => { const r = el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
  return [[-21, 0], [21, 0], [0, -21], [0, 21]].every(([dx, dy]) => { const t = document.elementFromPoint(x + dx, y + dy); return !!t && el.contains(t); }); }"""
# Wie TIPP, aber bis 22 px (44 px) um die Mitte: für den Haken `.chk`, der 46 px hat (Befund F006, Issue #9).
TIPP_44 = """el => { const r = el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
  return [[-22, 0], [22, 0], [0, -22], [0, 22]].every(([dx, dy]) => { const t = document.elementFromPoint(x + dx, y + dy); return !!t && el.contains(t); }); }"""
NEUE_EMOJIS = ["🎈", "🎆", "🍰", "🍕", "🍝", "🥘", "🍷", "🍺", "🧃", "🧊", "🔥", "🏕️", "🏖️", "🏔️", "🚲", "✈️", "🚌", "🧳", "🛏️", "🧺",
               "🐕", "👶", "💶", "📞"]
ALTE_EMOJIS = ["🎄", "🎁", "⭐", "🕯️", "🎉", "🎂", "🥂", "🍽️", "🍗", "🥗", "🥐", "🍪", "☕", "🛒", "🧹", "🚗", "🚆", "🚶", "🎲", "🎵",
               "📷", "🏠", "❤️", "❗"]
EMOJI_FALSCH = "Bitte genau ein Emoji eingeben, keinen Text."


@pytest.fixture
async def haus(aiohttp_server, planer, browser):
    """Dienst ohne Events: `neu` legt ein erfundenes Event an, `oeffnen` zeigt es einer Person."""
    server = await aiohttp_server(app_bauen(Einstellungen(daten=":memory:"), planer))

    def neu(erster, letzter, titel="Sommerlager am See", personen=("Ida", "Karl")):
        return planer.event_anlegen({"titel": titel, "erster_tag": erster, "letzter_tag": letzter, "personen": list(personen)})

    async def oeffnen(event, groesse=GROSS, person="Ida", heute="2026-12-24", dunkel=False, merk=None, womit=None):
        s = event["schluessel"]
        ich = next((p["id"] for p in planer.personen(event["id"]) if p["name"] == person), None)
        kontext = await (womit or browser).new_context(
            viewport={"width": groesse[0], "height": groesse[1]}, locale="de-DE", timezone_id="Europe/Berlin",
            color_scheme="dark" if dunkel else "light")
        if ich:
            gemerkt = json.dumps({"ich": ich, **(merk or {})})
            await kontext.add_init_script(f"if(!localStorage.getItem('paula.{s}'))localStorage.setItem('paula.{s}', '{gemerkt}')")
        seite = await kontext.new_page()
        await seite.clock.set_fixed_time(heute + "T10:00:00")
        seite.fehler = []
        seite.on("pageerror", lambda f: seite.fehler.append(str(f)))
        await seite.goto(f"http://{server.host}:{server.port}/e/{s}")
        await expect(seite.locator("#board .col").first).to_be_attached()
        return seite

    return {"neu": neu, "oeffnen": oeffnen, "planer": planer}


async def ruhig(seite, wahl="#board"):
    """Wartet, bis die Reihe nicht mehr rollt, und nennt ihre Stellung."""
    return await seite.evaluate("""async wahl => { const b = document.querySelector(wahl); let alt = -1, gleich = 0;
      while (gleich < 4) { await new Promise(r => setTimeout(r, 60)); gleich = b.scrollLeft === alt ? gleich + 1 : 0; alt = b.scrollLeft; }
      return alt; }""", wahl)


def blaettern(seite):
    kopf = seite.locator("header.top")
    return [kopf.get_by_role("button", name=name, exact=True) for name in ("Zurück", "Heute", "Weiter")]


async def formular(seite, titel=None):
    """Öffnet „Eintrag bearbeiten“ für einen Eintrag oder, ohne Titel, einen neuen Eintrag in „Möglichst bald“."""
    await expect(seite.locator(".card:visible").first).to_be_visible()  # der Plan ist geladen
    if titel:
        await seite.locator(".card:visible", has_text=titel).first.locator(".cb").click()
        await seite.click("#vEdit")
    else:
        await seite.evaluate("document.querySelector('#fab').click()")  # am Desktop ist das Plus verborgen
        await seite.select_option("#e-tag", "bald")
    await expect(seite.locator("#e-t")).to_be_visible()


async def neu_geladen(seite):
    """Lässt die App jetzt beim Dienst nachfragen und wartet die Antwort ab."""
    async with seite.expect_response(lambda a: "/api/e/" in a.url and a.request.method == "GET"):
        await seite.evaluate("dispatchEvent(new Event('online'))")
    await seite.wait_for_timeout(150)


async def axe(seite, regel):
    from axe_playwright_python.async_playwright import Axe

    ergebnis = await Axe().run(seite, options={"runOnly": {"type": "rule", "values": [regel]}})
    return [(n["target"], n.get("failureSummary", "")[:160]) for v in ergebnis.response["violations"] for n in v["nodes"]]


# ---- Zeitraum: seitlich blättern (Befund 1/2) ----------------------------------------------------------------------

@pytest.mark.parametrize("groesse", [HANDY, TABLET, GROSS])
async def test_zeitraum_spalten_mindestens_240px_auf_allen_breiten(haus, groesse):
    # GIVEN ein Event mit 16 Tagen und eines mit 7 Tagen samt vergangenen / WHEN geöffnet in 390, 820, 1440 px
    for event, spalten in ((haus["neu"]("2026-12-24", "2027-01-08"), 17), (haus["neu"]("2026-12-21", "2026-12-27"), 8)):
        seite = await haus["oeffnen"](event, groesse, merk={"ohneVergangene": False})
        await seite.click("#vSpan")
        await expect(seite.locator("#board .col")).to_have_count(spalten)
        # THEN ist jede Tagesspalte mindestens 240 px breit, die Reihe rollt seitlich und jede Spalte rastet ein.
        mass = await seite.evaluate("""() => { const b = document.querySelector('#board'), s = getComputedStyle(b);
          return { breiten: [...b.querySelectorAll('.col')].map(c => c.getBoundingClientRect().width), rollt: b.scrollWidth > b.clientWidth + 1,
            rast: s.scrollSnapType, quer: s.overflowX, spalte: [...b.querySelectorAll('.col')].map(c => getComputedStyle(c).scrollSnapAlign) }; }""")
        assert min(mass["breiten"]) >= 240, mass["breiten"]
        assert mass["rollt"] and mass["quer"] in ("auto", "scroll") and mass["rast"].startswith("x"), mass
        assert set(mass["spalte"]) == {"start"}
        await kein_seitliches_rollen(seite)
        assert not seite.fehler


async def test_zeitraum_knoepfe_nur_bei_ueberlauf_und_ab_640px(haus):
    lang, kurz = haus["neu"]("2026-12-24", "2027-01-08"), haus["neu"]("2026-12-24", "2026-12-25", titel="Kurzbesuch")
    # GIVEN ein überlaufendes Event ab 640 px / THEN stehen in der Kopfzeile „‹“, „Heute“, „›“, je 44 px hoch.
    for groesse in (TABLET, GROSS):
        seite = await haus["oeffnen"](lang, groesse)
        await seite.click("#vSpan")
        for knopf, text in zip(blaettern(seite), ("‹", "Heute", "›")):
            await expect(knopf).to_be_visible()
            await expect(knopf).to_have_text(text)
            assert (await knopf.bounding_box())["height"] >= 44
        await kein_seitliches_rollen(seite)
        # In der Tag-Ansicht gibt es nichts zu blättern.
        await seite.click("#vDay")
        for knopf in blaettern(seite):
            await expect(knopf).to_be_hidden()
    # GIVEN ein kurzes Event oder eine Breite unter 640 px / THEN sind sie nicht zu sehen.
    for event, groesse in ((kurz, GROSS), (kurz, TABLET), (lang, HANDY)):
        seite = await haus["oeffnen"](event, groesse)
        await seite.click("#vSpan")
        await expect(seite.locator("#board .col").first).to_be_visible()
        for knopf in blaettern(seite):
            await expect(knopf).to_be_hidden()


async def test_zeitraum_pfeile_blaettern_und_heute_steht_vorn(haus):
    seite = await haus["oeffnen"](haus["neu"]("2026-12-22", "2027-01-06"), GROSS, merk={"ohneVergangene": False})
    zurueck, heute, weiter = blaettern(seite)
    abstand = "(() => { const b = document.querySelector('#board'); return b.querySelector('.col.today').getBoundingClientRect().left - b.getBoundingClientRect().left; })()"
    # THEN steht beim Öffnen „Heute“ vorn, obwohl davor „Möglichst bald“ und zwei vergangene Tage liegen.
    start = await ruhig(seite)
    assert start > 0 and abs(await seite.evaluate(abstand)) <= 3
    sichtbar = await seite.evaluate("document.querySelector('#board').clientWidth")
    spalte_breit = await seite.evaluate("document.querySelector('#board .col').offsetWidth") + 10
    # WHEN „›“ gedrückt wird / THEN rückt die Reihe um 80 % der sichtbaren Breite weiter (Einrasten: höchstens eine Spalte).
    await weiter.click()
    vorn = await ruhig(seite)
    assert abs((vorn - start) - 0.8 * sichtbar) <= spalte_breit, (start, vorn, sichtbar)
    await zurueck.click()
    assert abs(await ruhig(seite) - start) <= spalte_breit
    # WHEN „Heute“ gedrückt wird / THEN steht die heutige Spalte wieder am linken Rand.
    await weiter.click()
    await ruhig(seite)
    await weiter.click()
    assert await ruhig(seite) > vorn
    await heute.click()
    await ruhig(seite)
    assert abs(await seite.evaluate(abstand)) <= 3
    assert not seite.fehler


async def test_zeitraum_kurzes_event_teilt_die_breite(haus):
    seite = await haus["oeffnen"](haus["neu"]("2026-12-24", "2026-12-26", titel="Kurzbesuch"), GROSS)
    mass = await seite.evaluate("""() => { const b = document.querySelector('#board'), r = b.getBoundingClientRect();
      const c = [...b.querySelectorAll('.col')].map(x => x.getBoundingClientRect());
      return { rollt: b.scrollWidth > b.clientWidth, breiten: c.map(x => Math.round(x.width)), links: c[0].left - r.left, rechts: r.right - c.at(-1).right }; }""")
    assert not mass["rollt"] and len(set(mass["breiten"])) == 1 and mass["breiten"][0] > 300, mass
    assert abs(mass["links"]) <= 1 and abs(mass["rechts"]) <= 1, mass


# ---- Felder am iPhone (Befund 3, 4, 5, 13) -------------------------------------------------------------------------

def test_datum_und_uhrzeitfelder_regeln_in_der_gestaltung():
    # Die Ursache auf iOS: eigenes Aussehen und eigene Mindestbreite der Felder. Die Regel schaltet beides ab.
    from paula.dienst import WEB

    css = re.sub(r"/\*.*?\*/", "", (WEB / "app.css").read_text(encoding="utf-8"), flags=re.DOTALL)
    regel = re.search(r"input\[type=date\],\s*input\[type=time\]\s*\{([^}]*)\}", css)
    assert regel, "Regel für input[type=date],input[type=time] fehlt"
    for teil in ("-webkit-appearance:none", "appearance:none", "box-sizing:border-box", "min-width:0", "max-width:100%"):
        assert teil in regel.group(1).replace(" ", ""), teil


async def test_datum_und_uhrzeitfelder_regeln_und_breite(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await formular(seite, "Bescherung")
    mass = await seite.evaluate("""() => { const m = s => document.querySelector(s).getBoundingClientRect(), u = document.querySelector('#e-uhr');
      const c = getComputedStyle(u), spalte = u.parentElement.getBoundingClientRect();
      return { uhr: m('#e-uhr'), dauer: m('#e-dauer'), spalte, aussehen: c.appearance, kasten: c.boxSizing }; }""")
    # THEN hat die Uhrzeit kein Systemaussehen, ist so hoch wie die Felder daneben und überlappt „Dauer“ nicht.
    assert mass["aussehen"] == "none" and mass["kasten"] == "border-box"
    assert mass["uhr"]["height"] >= 44 and abs(mass["uhr"]["height"] - mass["dauer"]["height"]) <= 1, mass
    assert mass["uhr"]["right"] <= mass["dauer"]["left"] or mass["uhr"]["bottom"] <= mass["dauer"]["top"], mass
    assert mass["uhr"]["width"] <= mass["spalte"]["width"] + 0.5
    await kein_seitliches_rollen(seite)


async def test_offene_schublade_haelt_den_hintergrund_still(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await formular(seite, "Bescherung")
    # GIVEN die offene Schublade / WHEN man darauf wischt / THEN rollt nicht die Seite dahinter.
    vorher = await seite.evaluate("scrollY")
    await seite.mouse.move(200, 700)
    await seite.mouse.wheel(0, 600)
    await seite.wait_for_timeout(300)
    stil = await seite.evaluate("""() => ({ html: getComputedStyle(document.documentElement).overflow,
      dialog: getComputedStyle(document.querySelector('dialog[open]')).overscrollBehaviorY, y: scrollY })""")
    assert stil["html"] == "hidden" and stil["dialog"] == "contain" and stil["y"] == vorher, stil


async def test_einstellungen_zeigen_die_version(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await seite.locator("#meBtn").click()
    await expect(seite.locator("#version")).to_have_text(re.compile(r"^Version \S+"))


IN_DER_SPALTE = """el => { const r = el.getBoundingClientRect(), p = el.parentElement.getBoundingClientRect(), c = getComputedStyle(el);
  return c.appearance === 'none' && c.boxSizing === 'border-box' && r.width <= p.width + 0.5 && r.left >= p.left - 0.5 && r.right <= p.right + 0.5 && r.height >= 44; }"""


async def test_datumsfelder_nicht_breiter_als_eltern(buehne, ohne_event):
    seite = await buehne["oeffnen"](HANDY)
    # GIVEN „Spätestens bis“ im Formular und die Tage eines neuen Events / THEN ist keines breiter als sein Platz.
    await formular(seite)
    await seite.fill("#e-frist", "2026-12-25")
    assert await seite.locator("#e-frist").evaluate(IN_DER_SPALTE)
    await seite.click("#abbruch")
    await seite.click("#frageVerwerfen")
    await seite.click("#meBtn")
    await seite.click("#dlg [data-seite=neu]")
    await seite.fill("#ev-a", "2027-06-12")
    for feld in ("#ev-a", "#ev-b"):
        assert await seite.locator(feld).evaluate(IN_DER_SPALTE), feld
    await kein_seitliches_rollen(seite)
    # GIVEN die Admin-Seite / THEN gilt dasselbe für „Erster Tag“ und „Letzter Tag“.
    admin = await ohne_event["oeffnen"]("/admin")
    await admin.get_by_label("Admin-Schlüssel").fill("betreiber-geheim")
    await admin.get_by_role("button", name="Anmelden").click()
    await admin.get_by_text("Neues Event").click()
    for name in ("Erster Tag", "Letzter Tag"):
        await admin.get_by_label(name).fill("2027-06-12")
        assert await admin.get_by_label(name).evaluate(IN_DER_SPALTE), name
    await kein_seitliches_rollen(admin)


async def test_eingabefelder_mindestens_16px(buehne, ohne_event):
    kleinste = "Math.min(...[...document.querySelectorAll('input:not([type=checkbox]):not([type=radio]),select,textarea')].map(f => parseFloat(getComputedStyle(f).fontSize)))"

    async def pruefen(seite, *felder):
        for feld in felder:
            await expect(seite.locator(feld).first).to_be_attached()
        assert await seite.evaluate(kleinste) >= 16, felder

    # GIVEN alle Eingabefelder am Handy / THEN ist ihre Schrift mindestens 16 px groß (sonst zoomt iOS-Safari hinein).
    erste = await buehne["oeffnen"](HANDY, person=None)
    await pruefen(erste, "#neuName", ".quick")
    seite = await buehne["oeffnen"](HANDY)
    await formular(seite, "Bescherung")
    await pruefen(seite, "#e-t", "#e-tag", "#e-uhr", "#e-dauer", "#e-ort", "#e-notiz", "#e-punkt", "#e-frist")
    await seite.click("#abbruch")
    await seite.locator("#dlg [data-zu]").first.click()
    for punkt, feld in (("Arten", "#neuText"), ("Personen", "#neuText"), ("Zusatzfelder", "#neuText"), ("Titel und Zeitraum", "#link")):
        await menue(seite, punkt)
        await pruefen(seite, feld)
        await seite.locator("#dlg [data-zu]").first.click()
    await seite.click("#meBtn")
    await seite.click("#dlg [data-seite=neu]")
    await pruefen(seite, "#ev-t", "#ev-a", "#ev-m")
    link = await ohne_event["oeffnen"]("/link")
    await expect(link.get_by_label("E-Mail-Adresse")).to_be_visible()
    assert await link.evaluate(kleinste) >= 16


async def test_e_tag_volle_breite_am_kleinen_handy(buehne):
    lage = """() => { const r = s => document.querySelector(s).getBoundingClientRect(), tag = document.querySelector('#e-tag');
      return { tag: r('#e-tag'), spalte: tag.closest('.fld').getBoundingClientRect(), zeile: tag.closest('.row').getBoundingClientRect(), frist: r('#fristF') }; }"""
    # GIVEN 375 px Breite / THEN steht das Tag-Feld allein in seiner Zeile und füllt sie; die Frist steht darunter.
    seite = await buehne["oeffnen"](KLEIN)
    await formular(seite)
    m = await seite.evaluate(lage)
    assert abs(m["spalte"]["width"] - m["zeile"]["width"]) <= 1 and abs(m["tag"]["width"] - m["zeile"]["width"]) <= 1, m
    assert m["frist"]["top"] >= m["spalte"]["bottom"], m
    await kein_seitliches_rollen(seite)
    # GIVEN Tablet-Breite / THEN stehen beide wie bisher nebeneinander.
    seite = await buehne["oeffnen"](TABLET)
    await formular(seite)
    m = await seite.evaluate(lage)
    assert abs(m["frist"]["top"] - m["spalte"]["top"]) <= 1 and m["frist"]["left"] >= m["spalte"]["right"], m


# ---- Haken und Tipp-Sperre (Befund 6) ------------------------------------------------------------------------------

async def test_haken_tipp_geht_bei_antwort_dazwischen_nicht_verloren(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    heute = spalte(seite, buehne["heute"])
    karte = heute.locator(".card", has_text="Tisch decken")
    await karte.evaluate("k => { k.dataset.marke = 'dieselbe'; }")
    mitte = await karte.locator(".chk").bounding_box()
    # GIVEN der Haken ist gedrückt / WHEN dazwischen eine Antwort des Dienstes mit einer Änderung eintrifft
    await seite.mouse.move(mitte["x"] + mitte["width"] / 2, mitte["y"] + mitte["height"] / 2)
    await seite.mouse.down()
    buehne["planer"].eintrag_aendern(buehne["nr"], eintrag(buehne, "Bescherung")["id"], {"titel": "Bescherung am Baum"})
    await neu_geladen(seite)
    await expect(karte).to_have_attribute("data-marke", "dieselbe")  # die Karte unter dem Finger wurde nicht ausgetauscht
    await expect(heute.locator(".card", has_text="Bescherung am Baum")).to_have_count(0)
    # WHEN losgelassen wird / THEN ist der Haken gesetzt und bleibt es; das Neuzeichnen wird nachgeholt.
    await seite.mouse.up()
    await expect(heute.locator(".card", has_text="Tisch decken")).to_have_class(re.compile(r"\bdone\b"))
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["erledigt"] is True)
    await expect(heute.locator(".card", has_text="Bescherung am Baum")).to_be_visible()
    await neu_geladen(seite)
    await expect(heute.locator(".card", has_text="Tisch decken")).to_have_class(re.compile(r"\bdone\b"))
    await expect(seite.locator("#dlg")).to_be_hidden()
    assert not seite.fehler


NOTAUSSTIEG = {
    "pointercancel": "document.querySelector('#board .card').dispatchEvent(new PointerEvent('pointercancel', { bubbles: true }))",
    "contextmenu": "document.querySelector('#board .card').dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true }))",
    "blur": "dispatchEvent(new Event('blur'))",
    "visibilitychange": "document.dispatchEvent(new Event('visibilitychange'))",
    "drei_sekunden": None,
}


@pytest.mark.parametrize("ausloeser", list(NOTAUSSTIEG))
async def test_tipp_sperre_loest_sich_bei_notausstieg(buehne, ausloeser):
    seite = await buehne["oeffnen"](DESKTOP)
    heute = spalte(seite, buehne["heute"])
    await expect(heute.locator(".card").first).to_be_visible()
    # GIVEN ein Tipp, dessen Loslassen nie ankommt: Der Plan zeichnet so lange nicht neu.
    await seite.evaluate("document.querySelector('#board .card').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))")
    buehne["planer"].eintrag_aendern(buehne["nr"], eintrag(buehne, "Bescherung")["id"], {"titel": "Bescherung am Baum"})
    await neu_geladen(seite)
    await expect(heute.locator(".card", has_text="Bescherung am Baum")).to_have_count(0)
    # WHEN der Notausstieg eintritt (oder 3 s vergehen) / THEN ist die Sperre gelöst und der Plan zeichnet wieder.
    if NOTAUSSTIEG[ausloeser]:
        await seite.evaluate(NOTAUSSTIEG[ausloeser])
    await expect(heute.locator(".card", has_text="Bescherung am Baum")).to_be_visible(timeout=3600 if not NOTAUSSTIEG[ausloeser] else 1500)
    assert not seite.fehler


async def test_veraltete_antwort_nimmt_haken_nicht_zurueck(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    karte = spalte(seite, buehne["heute"]).locator(".card", has_text="Tisch decken")
    await expect(karte).to_be_visible()
    veraltet = json.dumps(buehne["planer"].stand(buehne["nr"]))  # der Plan vor dem Haken
    await karte.locator(".chk").click()
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["erledigt"] is True)
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))
    await seite.wait_for_timeout(300)
    # WHEN danach eine Antwort mit älterem Stand eintrifft (vor dem Haken losgeschickt) / THEN wird sie verworfen.
    await seite.route(re.compile(r"/api/e/[^/]+\?seit="), lambda weg: weg.fulfill(status=200, content_type="application/json", body=veraltet))
    await neu_geladen(seite)
    await neu_geladen(seite)
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))
    await expect(karte.locator(".chk")).to_have_attribute("aria-pressed", "true")


# ---- Kontrast, Karte, Tippflächen, Schrift (Befund 7 bis 12) -------------------------------------------------------

@pytest.mark.parametrize("dunkel", [False, True])
async def test_kontrast_hell_und_dunkel_mit_axe(buehne, dunkel):
    seite = await buehne["oeffnen"](DESKTOP, dunkel=dunkel)
    await seite.locator("#board .stub").click()  # vergangene Tage zeigen
    vergangen = seite.locator("#board .col.past").first
    await expect(vergangen.locator(".card.done").first).to_be_visible()
    await expect(seite.locator("#board .duehint").first).to_be_visible()
    await expect(seite.locator("#board .prog").first).to_be_visible()  # sonst prüft axe unbemerkt nichts
    # WHEN axe den Kontrast prüft (Zeitraum, dann Tag) / THEN gibt es keinen Verstoß.
    assert await axe(seite, "color-contrast") == []
    # THEN dämpft die vergangene Spalte den Hintergrund, nicht den Text.
    assert await vergangen.evaluate("s => getComputedStyle(s).opacity") == "1"
    await seite.click("#vDay")
    await expect(seite.locator("#pager .grp").first).to_be_visible()
    assert await axe(seite, "color-contrast") == []
    await seite.locator("#strip [data-tag]").nth(1).click()  # ein vergangener Tag in der Tag-Ansicht
    await ruhig(seite, "#pager")
    assert await axe(seite, "color-contrast") == []


async def test_karte_zwei_knoepfe_ohne_verschachtelung_mit_axe(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await expect(seite.locator("#board .card").first).to_be_visible()
    assert await axe(seite, "nested-interactive") == []
    # THEN hat jede Karte genau zwei Knöpfe (Haken, Inhalt) und sonst nichts zum Bedienen; der Name des zweiten
    # enthält, was sichtbar dasteht (WCAG 2.5.3).
    karten = await seite.evaluate("""() => [...document.querySelectorAll('#board .card')].map(k => ({
      knoepfe: [...k.querySelectorAll('button,a,input,select,[role=button],[tabindex]')].map(b => b.className),
      rolle: k.getAttribute('role'), tab: k.getAttribute('tabindex'),
      name: k.querySelector('.cb').getAttribute('aria-label') ?? k.querySelector('.cb').innerText, titel: k.querySelector('.ct').innerText.trim(),
      sichtbar: k.querySelector('.cb').innerText.split('\\n').map(z => z.trim()).filter(Boolean) }))""")
    assert len(karten) > 10
    for k in karten:
        assert k["knoepfe"] == ["chk", "cb"] and k["rolle"] is None and k["tab"] is None, k
        assert k["titel"] in k["name"], k
        # F004: der Name enthält den ganzen sichtbaren Inhalt (Titel, Zeit, Zusatzfelder), nicht nur den Titel.
        assert all(zeile in k["name"] for zeile in k["sichtbar"]), k
    karte = spalte(seite, buehne["heute"]).locator(".card", has_text="Tisch decken")
    await expect(karte.get_by_role("button", name="Tisch decken erledigt")).to_have_attribute("aria-pressed", "false")
    # Mit der Tastatur: Enter auf dem Inhalt öffnet den Eintrag.
    await karte.locator(".cb").press("Enter")
    await expect(seite.locator("#dlg .vt")).to_contain_text("Tisch decken")


@pytest.fixture
async def firefox():
    async with async_playwright() as p:
        b = await p.firefox.launch()
        yield b
        await b.close()


async def test_karte_ziehen_in_firefox(haus, firefox):
    planer, event = haus["planer"], haus["neu"]("2026-12-24", "2026-12-26", titel="Kurzbesuch")
    ida = planer.personen(event["id"])[0]["id"]
    planer.eintrag_anlegen(event["id"], {"titel": "Tisch decken", "tag": "2026-12-24", "zustaendig": [ida]})
    seite = await haus["oeffnen"](event, GROSS, womit=firefox)
    heute, morgen = spalte(seite, "2026-12-24"), spalte(seite, "2026-12-25")
    karte = heute.locator(".card", has_text="Tisch decken")
    await expect(karte).to_have_attribute("draggable", "true")
    # WHEN die Karte am Inhalt (unter dem Titel) gegriffen und auf den nächsten Tag gezogen wird / THEN liegt sie dort.
    await karte.locator(".cf").drag_to(morgen.locator(".ch"))
    await expect(morgen.locator(".card", has_text="Tisch decken")).to_be_visible()
    await warte_bis(lambda: planer.eintraege(event["id"])[0]["tag"] == "2026-12-25")
    await expect(seite.locator("#dlg")).to_be_hidden()  # Ziehen öffnet die Karte nicht
    # Ein Klick auf dieselbe Stelle öffnet sie weiterhin.
    await morgen.locator(".card .cf").click()
    await expect(seite.locator("#dlg .vt")).to_contain_text("Tisch decken")
    assert not seite.fehler


@pytest.mark.parametrize("groesse", [HANDY, DESKTOP])
async def test_tippziele_mindestens_44px(buehne, groesse):
    seite = await buehne["oeffnen"](groesse)
    await expect(seite.locator(".card:visible").first).to_be_visible()
    offen, erledigt = seite.locator(".card:visible:not(.done) .chk").first, seite.locator(".card.done:visible .chk").first
    for name, ziel in (("#fBtn", seite.locator("#fBtn")), ("#meBtn", seite.locator("#meBtn")), ("#vSpan", seite.locator("#vSpan")),
                       ("#vDay", seite.locator("#vDay")), (".chk", offen), (".done .chk", erledigt)):
        await ziel.scroll_into_view_if_needed()
        assert await ziel.evaluate(TIPP), name
    for name, ziel in ((".chk", offen), (".done .chk", erledigt)):  # F006: der Haken hat 46 px, getippt wird bis ±22 px
        await ziel.scroll_into_view_if_needed()
        assert await ziel.evaluate(TIPP_44), name + " (44 px)"
    await seite.click("#fBtn")
    assert await seite.locator("#dlg .x").evaluate(TIPP), ".x"
    await seite.locator("#dlg .x").click()
    await seite.locator(".card:visible:not(.done) .cb").first.click()
    for name in ("#dlg .x", "#vDone"):
        assert await seite.locator(name).evaluate(TIPP), name


@pytest.mark.parametrize("groesse", [HANDY, DESKTOP])
async def test_haken_tippflaeche_bleibt_auf_der_karte(buehne, groesse):
    seite = await buehne["oeffnen"](groesse)
    await expect(seite.locator(".card:visible").first).to_be_visible()
    # GIVEN untereinander stehende Karten (offene und erledigte) / THEN ist jede mindestens 44 px hoch, und knapp über
    # und unter ihr trifft ein Tipp nicht mehr ihren Haken.
    fremd = await seite.evaluate("""() => { const sichtbar = [...document.querySelectorAll('.card')].filter(k => k.offsetParent), falsch = [];
      for (const k of sichtbar) { const r = k.getBoundingClientRect(), c = k.querySelector('.chk').getBoundingClientRect(), x = c.left + c.width / 2;
        if (r.height < 44) falsch.push(['zu flach', k.innerText, r.height]);
        for (const y of [r.top - 2, r.bottom + 2]) { const t = document.elementFromPoint(x, y); if (t && k.contains(t)) falsch.push(['ragt hinaus', k.innerText, y - r.top]); } }
      return [sichtbar.length, falsch]; }""")
    assert fremd[0] >= 5 and fremd[1] == [], fremd
    # WHEN die Mitte der Nachbarkarte getippt wird / THEN öffnet sich die Nachbarkarte (ihr Inhalt, nicht der Haken darüber).
    tag = buehne["heute"]
    untere = seite.locator(f'#pager .pg[data-tag="{tag}"] .card' if groesse == HANDY else f'#board .col[data-tag="{tag}"] .card').nth(1)
    titel = (await untere.locator(".ct").inner_text()).strip()
    kasten = await untere.bounding_box()
    haken = await untere.locator(".chk").bounding_box()
    await seite.mouse.click(haken["x"] + haken["width"] + 30, kasten["y"] + kasten["height"] / 2)
    await expect(seite.locator("#dlg .vt")).to_contain_text(titel)


def test_schriftgroessen_in_rem_in_der_gestaltung():
    from paula.dienst import WEB

    css = re.sub(r"/\*.*?\*/", "", (WEB / "app.css").read_text(encoding="utf-8"), flags=re.DOTALL)
    angaben = re.findall(r"(?<![\w-])(font(?:-size)?)\s*:\s*([^;}]+)", css)
    assert len(angaben) > 60
    # THEN steht keine Schriftgröße in px; einzige Ausnahme ist die Untergrenze max(16px, …) der Eingabefelder.
    in_px = [f"{name}:{wert}" for name, wert in angaben if re.search(r"\d\s*px", wert.replace("max(16px,", "max("))]
    assert in_px == []


async def test_schriftgroessen_in_rem(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await expect(seite.locator("#board .card").first).to_be_visible()
    messen = "['#titel', '#zeitraum', '.ch .wd', '.ct', '.cf', '.grp', '.prog', '#vSpan .lbl'].map(s => parseFloat(getComputedStyle(document.querySelector(s)).fontSize))"
    vorher = await seite.evaluate(messen)
    # WHEN die Grundschrift auf 200 % steht / THEN wächst die sichtbare Schrift mit.
    await seite.evaluate("document.documentElement.style.fontSize = '200%'")
    nachher = await seite.evaluate(messen)
    assert [round(n / v, 2) for v, n in zip(vorher, nachher)] == [2.0] * len(vorher), (vorher, nachher)


async def test_titel_im_kopf_am_handy_ein_oder_zwei_zeilen(buehne, haus):
    messen = """() => { const h = document.querySelector('#titel'), c = getComputedStyle(h);
      return { zeilen: Math.round(h.getBoundingClientRect().height / parseFloat(c.lineHeight)), schrift: parseFloat(c.fontSize),
        gekuerzt: h.scrollHeight > h.clientHeight + 1, klammer: c.webkitLineClamp, text: h.textContent }; }"""
    # GIVEN ein kurzer Titel bei 390 px / THEN steht er einzeilig in der bisherigen Größe.
    kurz = await buehne["oeffnen"](HANDY)
    await expect(kurz.locator("#titel")).to_have_text("Weihnachtstage")
    m = await kurz.evaluate(messen)
    assert (m["zeilen"], m["schrift"]) == (1, 19), m
    # GIVEN ein langer Titel / THEN bricht er in zwei Zeilen um, ist etwas kleiner und wird danach gekürzt.
    lang = await haus["oeffnen"](haus["neu"]("2026-12-24", "2026-12-26", titel=LANGER_TITEL), HANDY)
    await expect(lang.locator("#titel")).to_have_text(LANGER_TITEL)
    m = await lang.evaluate(messen)
    assert m["zeilen"] == 2 and 15 <= m["schrift"] < 19 and m["klammer"] == "2" and m["gekuerzt"], m
    await kein_seitliches_rollen(lang)
    for knopf in ("#vSpan", "#fBtn", "#meBtn"):
        await expect(lang.locator(knopf)).to_be_in_viewport(ratio=1)
    # Ein Titel, der in zwei Zeilen passt, wird nicht gekürzt.
    mittel = await haus["oeffnen"](haus["neu"]("2026-12-24", "2026-12-26", titel="Familientreffen bei Tante Greta"), HANDY)
    m = await mittel.evaluate(messen)
    assert m["zeilen"] == 2 and not m["gekuerzt"], m


async def test_langer_name_laeuft_nicht_ueber(haus):
    name = "Maximilianealexandrinakonstantinatheodoravonundzuhohenstein"
    seite = await haus["oeffnen"](haus["neu"]("2026-12-24", "2026-12-26", personen=("Ida", name)), HANDY, person=None)
    await expect(seite.locator("#dlg .people button", has_text=name)).to_be_visible()
    # THEN läuft der Name weder über seinen Knopf noch über die Zeile oder das Fenster hinaus.
    for wahl in ("#dlg .people", "#dlg .people button >> nth=1", "#dlg"):
        assert await seite.locator(wahl).evaluate("z => z.scrollWidth <= z.clientWidth"), wahl
    await kein_seitliches_rollen(seite)


# ---- Frist (Befund 14 und 15) --------------------------------------------------------------------------------------

async def test_frist_x_sichtbar_nur_mit_frist_und_leert(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await formular(seite)
    weg = seite.locator("#dlg").get_by_role("button", name="Frist entfernen")
    # GIVEN keine Frist / THEN ist das „×“ verborgen; mit Frist ist es da und groß genug zu treffen.
    await expect(seite.locator("#e-frist-x")).to_be_hidden()
    await seite.fill("#e-frist", "2026-12-25")
    await expect(weg).to_be_visible()
    await expect(weg).to_have_text("×")
    assert await weg.evaluate(TIPP)
    # WHEN es getippt wird / THEN ist das Feld leer und das „×“ wieder weg; gespeichert wird ohne Frist.
    await weg.click()
    await expect(seite.locator("#e-frist")).to_have_value("")
    await expect(seite.locator("#e-frist-x")).to_be_hidden()
    await seite.fill("#e-t", "Kerzen kaufen")
    await seite.locator("#dlg button", has_text="Speichern").click()
    await warte_bis(lambda: any(e["titel"] == "Kerzen kaufen" for e in buehne["planer"].eintraege(buehne["nr"])))
    assert eintrag(buehne, "Kerzen kaufen")["frist"] is None
    # Ein Eintrag mit Frist zeigt das „×“ gleich beim Öffnen.
    await seite.locator("#strip [data-tag=bald]").click()
    await formular(seite, "Leihstühle zurückbringen")
    await expect(seite.locator("#e-frist-x")).to_be_visible()


@pytest.fixture
async def webkit():
    async with async_playwright() as p:
        b = await p.webkit.launch()
        yield b
        await b.close()


@pytest.fixture(params=["chromium", "firefox", "webkit"])
async def jeder_browser(request, browser):
    """Chromium (aus `browser`), Firefox und WebKit nacheinander."""
    if request.param == "chromium":
        yield browser
        return
    async with async_playwright() as p:
        b = await getattr(p, request.param).launch()
        yield b
        await b.close()


async def test_frist_leeren_und_speichern_in_jedem_browser(haus, jeder_browser):
    # Safari (WebKit) hielt ein per „×“ geleertes Datumsfeld mit Obergrenze für ungültig und schickte nichts ab;
    # bei einem Eintrag, der schon eine Frist hatte, setzte WebKit beim Leeren die alte Frist wieder ein.
    planer, event = haus["planer"], haus["neu"]("2026-12-23", "2026-12-27", titel="Weihnachten bei Ida")
    nr = planer.eintrag_anlegen(event["id"], {"titel": "Leihstühle zurückbringen", "tag": None, "frist": "2026-12-25"})["id"]
    frist = lambda: next(e for e in planer.eintraege(event["id"]) if e["id"] == nr)["frist"]  # noqa: E731
    seite = await haus["oeffnen"](event, HANDY, womit=jeder_browser)
    await seite.locator("#strip [data-tag=bald]").click()
    feld, weg = seite.locator("#e-frist"), seite.locator("#e-frist-x")

    # GIVEN ein bestehender Eintrag mit Frist / WHEN das „×“ getippt wird / THEN ist das Feld leer, gültig, das „×“ weg.
    await formular(seite, "Leihstühle zurückbringen")
    await expect(feld).to_have_value("2026-12-25")
    await weg.click()
    await expect(feld).to_have_value("")
    await expect(weg).to_be_hidden()
    assert await feld.evaluate("f => f.checkValidity()")
    # WHEN gespeichert wird / THEN steht der Eintrag ohne Frist im Planer.
    await seite.locator("#dlg button", has_text="Speichern").click()
    await warte_bis(lambda: frist() is None)
    await seite.click("#vEdit")
    await expect(feld).to_have_value("")

    # GIVEN wieder eine Frist / WHEN „×“ und danach eine neue Frist / THEN gilt die neue Frist.
    await seite.fill("#e-frist", "2026-12-25")
    await seite.locator("#dlg button", has_text="Speichern").click()
    await warte_bis(lambda: frist() == "2026-12-25")
    await seite.click("#vEdit")
    await weg.click()
    await expect(feld).to_have_value("")
    await seite.fill("#e-frist", "2026-12-26")
    await expect(weg).to_be_visible()
    await seite.locator("#dlg button", has_text="Speichern").click()
    await warte_bis(lambda: frist() == "2026-12-26")

    # GIVEN ein neuer Eintrag mit Frist / WHEN das „×“ getippt und gespeichert wird / THEN ohne Frist, Formular zu.
    await seite.reload()
    await seite.locator("#strip [data-tag=bald]").click()
    await formular(seite)
    await seite.fill("#e-frist", "2026-12-25")
    await weg.click()
    await expect(feld).to_have_value("")
    assert await feld.evaluate("f => f.checkValidity()")
    await seite.fill("#e-t", "Kerzen kaufen")
    await seite.locator("#dlg button", has_text="Speichern").click()
    await warte_bis(lambda: any(e["titel"] == "Kerzen kaufen" for e in planer.eintraege(event["id"])))
    assert next(e for e in planer.eintraege(event["id"]) if e["titel"] == "Kerzen kaufen")["frist"] is None
    await expect(seite.locator("#dlg")).to_be_hidden()
    assert not seite.fehler


async def test_frist_nach_letztem_tag_wird_begrenzt(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await formular(seite)
    meldung = seite.locator("#meldung")
    # GIVEN ein Event bis zum 27. / WHEN die Frist am oder vor dem letzten Tag liegt / THEN bleibt sie, ohne Meldung.
    for tag in ("2026-12-26", "2026-12-27"):
        await seite.fill("#e-frist", tag)
        await seite.locator("#e-frist").blur()
        await expect(seite.locator("#e-frist")).to_have_value(tag)
        await expect(meldung).to_be_hidden()
    # WHEN sie danach liegt / THEN wird sie auf den letzten Tag gesetzt, und eine Meldung sagt es.
    await seite.fill("#e-frist", "2026-12-30")
    await seite.locator("#e-frist").blur()
    await expect(seite.locator("#e-frist")).to_have_value("2026-12-27")
    await expect(meldung).to_have_text("Die Frist kann höchstens am letzten Tag des Events liegen (Sonntag, 27. Dezember).")
    await seite.fill("#e-t", "Kerzen kaufen")
    await seite.locator("#dlg button", has_text="Speichern").click()
    await warte_bis(lambda: any(e["titel"] == "Kerzen kaufen" for e in buehne["planer"].eintraege(buehne["nr"])))
    assert eintrag(buehne, "Kerzen kaufen")["frist"] == "2026-12-27"


# ---- Event löschen als eigener Punkt (Nachtrag 10) -----------------------------------------------------------------

LOESCHEN_TEXT = ("Mit dem Event verschwinden alle Einträge, für alle Beteiligten. Der Link und das Kalender-Abo funktionieren "
                 "danach nicht mehr. Das lässt sich nicht rückgängig machen.")


@pytest.fixture
def sommerfest(buehne):
    """Ein Event, das Ida angelegt hat, mit Karl und drei Einträgen: (Event, Funktion zum Öffnen als Person)."""
    planer = buehne["planer"]
    neu = planer.event_anlegen_durch(buehne["nr"], buehne["personen"]["Ida"], {
        "titel": "Sommerfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Karl"]})
    for titel in ("Grill aufbauen", "Salate", "Musik"):
        planer.eintrag_anlegen(neu["id"], {"titel": titel, "tag": "2027-07-02"})
    pfad = buehne["adresse"].rsplit("/", 1)[0] + "/" + neu["schluessel"]

    async def als(person, groesse=HANDY):
        seite = await buehne["oeffnen"](groesse, person=None, pfad=pfad)
        await seite.locator("#dlg .people button", has_text=person).click()
        await expect(seite.locator("#dlg")).to_be_hidden()
        return seite

    return neu, als


def loesch_knopf(seite):
    return seite.locator("#dlg .db").get_by_role("button", name=re.compile("löschen"))


async def test_einstellungen_zeigen_event_loeschen_als_eigenen_punkt(buehne, sommerfest):
    _, als = sommerfest

    async def punkt(seite):
        await seite.click("#meBtn")
        # THEN steht „Event löschen“ als letzter Punkt unter „Dieses Event“, gleich nach „Zusatzfelder“, rot abgesetzt.
        folge = await seite.evaluate("[...document.querySelectorAll('#dlg .menu > *')].map(x => x.querySelector('b')?.textContent ?? '—' + x.textContent)")
        ort = folge.index("Event löschen")
        assert folge[ort - 1] == "Zusatzfelder" and folge[ort + 1] == "—Meine Events", folge
        knopf = seite.locator("#dlg .menu button", has_text="Event löschen")
        rot = await seite.evaluate("(() => { const p = document.createElement('i'); p.className = 'loeschen'; document.body.append(p); const f = getComputedStyle(p).color; p.remove(); return f; })()")
        assert await knopf.locator("b").evaluate("b => getComputedStyle(b).color") == rot
        await knopf.scroll_into_view_if_needed()  # seit der Link-Zeile (#58) kann der Punkt unter dem Rand liegen
        assert await knopf.evaluate(TIPP)
        return knopf.locator("small")

    # GIVEN wer das Event angelegt hat / eine andere Person / ein Event ohne Anleger
    ida = await als("Ida")
    await expect(await punkt(ida)).to_have_text("Alle Einträge verschwinden, für alle")
    await expect(await punkt(await als("Karl"))).to_have_text("Das kann nur Ida")
    await expect(await punkt(await buehne["oeffnen"](HANDY))).to_have_text("Das kann nur der Admin")
    # THEN gibt es in „Titel und Zeitraum“ keinen Lösch-Verweis mehr.
    await ida.locator("#dlg .menu button", has_text="Titel und Zeitraum").click()
    await expect(ida.locator("#ev-t")).to_be_visible()
    await expect(ida.locator("#evWeg")).to_have_count(0)
    await expect(ida.locator("#dlg").get_by_text("Event löschen")).to_have_count(0)
    assert not ida.fehler


async def test_event_loeschen_erst_beim_zweiten_tipp(buehne, sommerfest):
    neu, als = sommerfest
    planer = buehne["planer"]
    seite = await als("Ida")
    await menue(seite, "Event löschen")
    # THEN zeigt die Seite, was verschwindet: Titel, Zeitraum, Zahl der Personen und Einträge, den Hinweis.
    await expect(seite.locator("#dlg h2")).to_have_text("Event löschen")
    for text in ("Sommerfest", "Freitag, 2. Juli bis Samstag, 3. Juli", "2 Personen", "3 Einträge", LOESCHEN_TEXT):
        await expect(seite.locator("#dlg .db")).to_contain_text(text)
    knopf = loesch_knopf(seite)
    await expect(knopf).to_have_text("Event löschen")
    # WHEN einmal getippt / THEN ist nichts gelöscht und der Knopf fragt nach; „Zurück“ löscht auch nichts.
    await knopf.click()
    await expect(knopf).to_have_text("Wirklich löschen? Noch einmal tippen")
    await seite.locator("#dlg .db").get_by_role("button", name="Zurück").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Einstellungen")
    await seite.wait_for_timeout(300)
    assert len(planer.events()) == 2 and len(planer.eintraege(neu["id"])) == 3
    # WHEN die Seite neu geöffnet und zweimal getippt wird / THEN ist das Event gelöscht; das Gerät vergisst es.
    await seite.locator("#dlg .menu button", has_text="Event löschen").click()
    await expect(loesch_knopf(seite)).to_have_text("Event löschen")
    await loesch_knopf(seite).click()
    assert len(planer.events()) == 2
    await loesch_knopf(seite).click()
    await warte_bis(lambda: len(planer.events()) == 1)
    await expect(seite.locator("#hinweis")).to_have_text("Das gibt es nicht (mehr).")
    assert await seite.evaluate("localStorage.getItem('paula.events')") == "[]"


async def test_event_loeschen_oeffnet_das_naechste_gemerkte_event(buehne, sommerfest):
    neu, als = sommerfest
    seite = await als("Ida")
    # GIVEN das Gerät kennt ein weiteres Event / WHEN gelöscht ist / THEN öffnet die App das andere.
    await seite.goto(buehne["adresse"])
    await seite.locator("#dlg .people button", has_text="Ida").click()
    await seite.go_back()
    await expect(seite.locator("#titel")).to_have_text("Sommerfest")
    await menue(seite, "Event löschen")
    await loesch_knopf(seite).click()
    await loesch_knopf(seite).click()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    assert [e["titel"] for e in buehne["planer"].events()] == ["Weihnachtstage"]


async def test_event_loeschen_fuer_andere_nur_hinweis(buehne, sommerfest):
    _, als = sommerfest
    # GIVEN eine Person, die das Event nicht angelegt hat / THEN sieht sie den Hinweis auf Ida und keinen Lösch-Knopf.
    karl = await als("Karl")
    await menue(karl, "Event löschen")
    await expect(karl.locator("#dlg h2")).to_have_text("Event löschen")
    await expect(karl.locator("#dlg .db")).to_contain_text("Sommerfest")
    await expect(karl.locator("#dlg .db")).to_contain_text("Dieses Event kann nur Ida löschen")
    await expect(karl.locator("#dlg .db")).not_to_contain_text("3 Einträge")
    await expect(karl.locator("#dlg .db button")).to_have_text(["Zurück"])
    # GIVEN ein Event ohne Anleger (vom Admin angelegt) / THEN sieht jede Person den Hinweis auf den Admin.
    ida = await buehne["oeffnen"](HANDY)
    await menue(ida, "Event löschen")
    await expect(ida.locator("#dlg .db")).to_contain_text("Dieses Event kann nur der Admin löschen")
    await expect(ida.locator("#dlg .db button")).to_have_text(["Zurück"])
    await ida.locator("#dlg .db button").click()
    await expect(ida.locator("#dlg h2")).to_have_text("Einstellungen")
    assert len(buehne["planer"].events()) == 2


async def test_event_loeschen_knoepfe_im_sichtbaren_bereich(sommerfest):
    _, als = sommerfest
    # GIVEN ein iPhone mit 390 × 664 px sichtbarer Fläche (Safari-Leisten abgezogen)
    seite = await als("Ida", (390, 664))
    await menue(seite, "Event löschen")
    # THEN liegen der Lösch-Knopf und „Zurück“ ganz im Bild, ohne zu rollen, und sind mindestens 44 px hoch.
    for knopf in (loesch_knopf(seite), seite.locator("#dlg .db").get_by_role("button", name="Zurück")):
        await expect(knopf).to_be_in_viewport(ratio=1)
        kasten = await knopf.bounding_box()
        assert kasten["height"] >= 44 and kasten["y"] >= 0 and kasten["y"] + kasten["height"] <= 664, kasten
    assert await seite.evaluate("document.querySelector('#dlg').scrollTop") == 0
    # Auch nach dem ersten Tipp (längerer Text) bleibt beides im Bild.
    await loesch_knopf(seite).click()
    for knopf in (loesch_knopf(seite), seite.locator("#dlg .db").get_by_role("button", name="Zurück")):
        await expect(knopf).to_be_in_viewport(ratio=1)
    await kein_seitliches_rollen(seite)


# ---- Eigenes Emoji (Nachtrag 11) -----------------------------------------------------------------------------------

async def test_eigenes_emoji_eingeben_im_eintrag_und_bei_arten(buehne):
    planer = buehne["planer"]
    seite = await buehne["oeffnen"](HANDY)
    await formular(seite, "Tisch decken")
    knopf, feld = seite.locator("#e-em"), seite.locator("#dlg").get_by_label("Eigenes Emoji", exact=True)
    art_emoji = await knopf.inner_text()
    await knopf.click()
    # THEN steht oben im Emoji-Fenster ein Feld mit Hinweis, groß genug für den Finger und ohne Zoom auf iOS.
    await expect(feld).to_be_visible()
    await expect(seite.locator("#dlg").get_by_text("Hier tippen und auf der Emoji-Tastatur eins aussuchen.")).to_be_visible()
    mass = await feld.evaluate("f => [parseFloat(getComputedStyle(f).fontSize), f.getBoundingClientRect().height, f.getBoundingClientRect().top < document.querySelector('.emgrid [data-em]').getBoundingClientRect().top]")
    assert mass[0] >= 16 and mass[1] >= 44 and mass[2], mass
    # WHEN Text eingegeben wird / THEN erscheint die Meldung, und das bisherige Emoji bleibt.
    for falsch in ("x", "🎉🎉"):
        await feld.fill(falsch)
        await expect(seite.get_by_text(EMOJI_FALSCH).first).to_be_visible()
        await expect(knopf).to_have_text(art_emoji)
    # WHEN ein Emoji eingegeben wird (auch eine Flagge) / THEN zeigt es der Knopf, und nach dem Speichern trägt es der Eintrag.
    # Die Emoji-Tastatur hat keine Eingabetaste: Es gilt, sobald es im Feld steht.
    for gut in ("🇦🇹", "🦒"):
        if not await feld.is_visible():
            await knopf.click()
        await feld.fill(gut)
        await expect(knopf).to_have_text(gut)
    await seite.locator("#dlg button", has_text="Speichern").click()
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["emoji"] == "🦒")
    await seite.locator("#dlg [data-zu]").first.click()
    # Dasselbe bei den Arten in den Einstellungen.
    await menue(seite, "Arten")
    erste = planer.arten(buehne["nr"])[0]
    art_knopf = seite.locator(f'#dlg [data-emoji="{erste["id"]}"]')
    await art_knopf.click()
    feld = seite.locator("#dlg").get_by_label("Eigenes Emoji", exact=True)
    await feld.fill("ab")
    await expect(seite.get_by_text(EMOJI_FALSCH).first).to_be_visible()
    assert planer.arten(buehne["nr"])[0]["emoji"] == erste["emoji"]
    await feld.fill("🦒")
    await warte_bis(lambda: planer.arten(buehne["nr"])[0]["emoji"] == "🦒")
    await expect(seite.locator(f'#dlg [data-emoji="{erste["id"]}"]')).to_have_text("🦒")
    assert not seite.fehler


async def test_emoji_auswahl_hat_48_und_behaelt_freies_emoji(buehne):
    planer = buehne["planer"]
    planer.eintrag_aendern(buehne["nr"], eintrag(buehne, "Tisch decken")["id"], {"emoji": "🦒"})
    seite = await buehne["oeffnen"](HANDY)
    await formular(seite, "Tisch decken")
    # GIVEN ein gespeichertes Emoji außerhalb der Auswahl / THEN zeigt es der Knopf.
    await expect(seite.locator("#e-em")).to_have_text("🦒")
    await seite.click("#e-em")
    # THEN bietet das Fenster 48 Emojis an (die bisherigen 24 und 24 neue), jedes mindestens 44 × 44 px groß.
    wahl = seite.locator("#emgrid button[data-em]:not(.none)")
    await expect(wahl).to_have_count(48)
    assert await wahl.all_inner_texts() == ALTE_EMOJIS + NEUE_EMOJIS
    kaesten = await wahl.evaluate_all("alle => alle.map(k => { const r = k.getBoundingClientRect(); return Math.min(r.width, r.height); })")
    assert min(kaesten) >= 44, min(kaesten)
    await kein_seitliches_rollen(seite)
    # WHEN anderes geändert und gespeichert wird / THEN bleibt das freie Emoji erhalten.
    await seite.fill("#e-t", "Tisch festlich decken")
    await seite.locator("#dlg button", has_text="Speichern").click()
    await warte_bis(lambda: any(e["titel"] == "Tisch festlich decken" for e in planer.eintraege(buehne["nr"])))
    assert eintrag(buehne, "Tisch festlich decken")["emoji"] == "🦒"
    # Die Auswahl bei den Arten ist dieselbe.
    await seite.locator("#dlg [data-zu]").first.click()
    await menue(seite, "Arten")
    await seite.locator("#dlg [data-emoji]").first.click()
    await expect(seite.locator("#dlg .emgrid button[data-em]:not(.none)")).to_have_count(48)
    # F008: Ein freies Emoji außerhalb der Auswahl steht auch bei den Arten auf dem Knopf, nicht unter den 48, und bleibt erhalten.
    art = planer.arten(buehne["nr"])[1]
    planer.art_aendern(buehne["nr"], art["id"], {"emoji": "🦒"})
    await seite.reload()
    await menue(seite, "Arten")
    knopf = seite.locator(f'#dlg [data-emoji="{art["id"]}"]')
    await expect(knopf).to_have_text("🦒")
    await knopf.click()
    await expect(seite.locator("#dlg .emgrid button[data-em]:not(.none)")).to_have_count(48)
    assert "🦒" not in await seite.locator("#dlg .emgrid button[data-em]:not(.none)").all_inner_texts()
    name = seite.locator(f'#dlg input[data-id="{art["id"]}"][data-text="bezeichnung"]')
    await name.fill("Fahrten")
    await name.blur()
    await warte_bis(lambda: planer.arten(buehne["nr"])[1]["bezeichnung"] == "Fahrten")
    assert planer.arten(buehne["nr"])[1]["emoji"] == "🦒"


# ---- Emoji-Prüfung: Dienst und Browser gleich (Issue #9) -----------------------------------------------------------

FAMILIE = "👨🏽‍👩🏽‍👧🏽‍👦🏽"
FLAGGE_OHNE_ABSCHLUSS = "\U0001f3f4" + "".join(chr(c) for c in (0xE0067, 0xE0062, 0xE0073, 0xE0063, 0xE0074))
FLAGGE_MIT_ABSCHLUSS = FLAGGE_OHNE_ABSCHLUSS + "\U000e007f"
DOPPELT_FE0F = "❤️️"
LANG_17 = "‍".join("❤" * 9)  # 17 Zeichen, 17 UTF-16-Einheiten: passt in maxlength 32, ist über der Grenze des Dienstes
RANDFAELLE = {"→": False, "\U0001f200": False, FLAGGE_OHNE_ABSCHLUSS: False, FLAGGE_MIT_ABSCHLUSS: True, DOPPELT_FE0F: False,
              FAMILIE: True, "🇦🇹🇩🇪": False, "❤️❤️": False, "1️⃣": True, "x": False, "🎉x": False}


async def emoji_feld_offen(buehne):
    seite = await buehne["oeffnen"](HANDY)
    await formular(seite, "Tisch decken")
    await seite.click("#e-em")
    return seite, seite.locator("#dlg").get_by_label("Eigenes Emoji", exact=True)


async def browser_nimmt(seite, feld, wert):
    """Der Browser nimmt den Wert an, wenn das Feld ihn übernimmt (leert sich); sonst bleibt er stehen."""
    if not await feld.is_visible():
        await seite.click("#e-em")
    await feld.evaluate("f => { f.value = ''; }")
    await feld.fill(wert)
    return await feld.evaluate("f => f.value === ''")


async def test_emoji_feld_kennzeichen_flagge_nur_mit_abschluss(buehne):
    seite, feld = await emoji_feld_offen(buehne)
    vorher = await seite.locator("#e-em").inner_text()
    await feld.fill(FLAGGE_OHNE_ABSCHLUSS)
    await expect(seite.get_by_text(EMOJI_FALSCH).first).to_be_visible()
    await expect(seite.locator("#e-em")).to_have_text(vorher)
    await feld.fill(FLAGGE_MIT_ABSCHLUSS)
    await expect(seite.locator("#e-em")).to_have_text(FLAGGE_MIT_ABSCHLUSS)


async def test_emoji_feld_doppeltes_variantenzeichen_abgelehnt(buehne):
    seite, feld = await emoji_feld_offen(buehne)
    vorher = await seite.locator("#e-em").inner_text()
    await feld.fill(DOPPELT_FE0F)
    await expect(seite.get_by_text(EMOJI_FALSCH).first).to_be_visible()
    await expect(seite.locator("#e-em")).to_have_text(vorher)


async def test_emoji_feld_familie_mit_vier_hauttoenen_wird_angenommen(buehne):
    seite, feld = await emoji_feld_offen(buehne)
    assert await feld.get_attribute("maxlength") == "32"
    await feld.fill(FAMILIE)
    await expect(seite.locator("#e-em")).to_have_text(FAMILIE)
    await seite.locator("#dlg button", has_text="Speichern").click()
    await warte_bis(lambda: eintrag(buehne, "Tisch decken")["emoji"] == FAMILIE)


async def test_emoji_feld_maxlength_32_und_dienstgrenze_16_zeichen(buehne):
    seite, feld = await emoji_feld_offen(buehne)
    assert await feld.evaluate("f => f.maxLength") == 32
    vorher = eintrag(buehne, "Tisch decken")["emoji"]
    await feld.fill(LANG_17)
    # THEN lehnt der Dienst die 17 Zeichen ab (Grenze 16), der Eintrag behält sein Emoji, und die Meldung erscheint.
    await seite.locator("#dlg button", has_text="Speichern").click()
    # Die Meldung des Dienstes steht in der Statuszeile; der gleichlautende Hinweis des Felds bleibt verborgen im Fenster.
    await expect(seite.get_by_role("status").filter(has_text=EMOJI_FALSCH)).to_be_visible()
    assert eintrag(buehne, "Tisch decken")["emoji"] == vorher


async def test_emoji_gleichlauf_einzelzeichen_chromium_gegen_dienst(buehne):
    from paula import regeln
    seite = await buehne["oeffnen"](HANDY)
    # WHEN Chromium für jeden Codepunkt (ohne Ersatzzeichen) die Eigenschaft Extended_Pictographic meldet
    ja = set(await seite.evaluate("""() => { const r = /^\\p{Extended_Pictographic}$/u, treffer = [];
      for (let c = 0; c <= 0x10FFFF; c++) { if (c >= 0xD800 && c <= 0xDFFF) continue; if (r.test(String.fromCodePoint(c))) treffer.push(c); }
      return treffer; }"""))
    assert 1000 < len(ja) < 5000
    # THEN sagt der Dienst für das Einzelzeichen dasselbe.
    abweichend = []
    for c in range(0x110000):
        if 0xD800 <= c <= 0xDFFF:
            continue
        zeichen = chr(c)
        try:
            angenommen = regeln.emoji_lesen(zeichen) == zeichen
        except regeln.Fehler:
            angenommen = False
        if angenommen != (c in ja):
            abweichend.append(hex(c))
    assert abweichend == [], abweichend[:20]


async def test_emoji_gleichlauf_randfaelle_dienst_und_browser(buehne):
    from paula import regeln
    seite, feld = await emoji_feld_offen(buehne)
    for wert, erwartet in RANDFAELLE.items():
        try:
            dienst = regeln.emoji_lesen(wert) == wert
        except regeln.Fehler:
            dienst = False
        browser = await browser_nimmt(seite, feld, wert)
        assert (dienst, browser) == (erwartet, erwartet), (wert.encode("unicode_escape"), dienst, browser)


# ---- Personen-Kreise und Änderungsverlauf (Issues #10 und #11) ------------------------------------------------------
# Erfundene Personen: Omi, Opa, Olaf und Steffi, Jonas, Mia. Die Uhr des Geräts steht auf dem 24.12.2026, 11:00 Uhr
# (Europe/Berlin); die Uhr des Dienstes (Weltzeit) stellt `uhr`.

KURZ = 2500  # Millisekunden: Neues soll schnell da sein
KREISE_HELL = "#2B5FB3 #B4501A #7A3FA8 #0F6E7C #B0306A #5F6B12 #7B5230 #4A5568".split()
KREISE_DUNKEL = "#8FB4F5 #F2A36E #C9A2EE #6FCBD9 #F28DB8 #C3CF6A #D4AD88 #AEB9CC".split()
PERSONEN_HINWEIS = ("Namen lassen sich direkt ändern. Ein Tipp auf den Kreis wählt ein Emoji. "
                    "Wer entfernt wird, verliert nur die Zuständigkeit; die Einträge bleiben.")
GESTERN_1830, HEUTE_0905, HEUTE_0920, FRUEHER_1215 = (
    "2026-12-23T17:30:00Z", "2026-12-24T08:05:00Z", "2026-12-24T08:20:00Z", "2026-12-20T11:15:00Z")
KREIS_REGELN = ["color-contrast", "aria-allowed-attr", "aria-allowed-role", "aria-hidden-focus", "button-name",
                "nested-interactive", "role-img-alt", "summary-name"]


@pytest.fixture
def fest_am_see(haus, monkeypatch):
    """Legt ein erfundenes Event mit den genannten Personen an; `neu` legt Einträge am ersten Tag an, `uhr` stellt die Uhr des Dienstes."""
    planer = haus["planer"]

    def bauen(*namen):
        event = haus["neu"]("2026-12-24", "2026-12-26", titel="Gartenfest", personen=namen)
        nr = event["id"]

        def neu(titel, **mehr):
            durch = {"durch": mehr.pop("durch")} if "durch" in mehr else {}
            daten = {"titel": titel, "tag": "2026-12-24", "zeit": {"art": "tageszeit", "wert": "vormittag"}, **mehr}
            return planer.eintrag_anlegen(nr, daten, **durch)["id"]

        return {"event": event, "nr": nr, "planer": planer, "neu": neu,
                "wer": {p["name"]: p["id"] for p in planer.personen(nr)},
                "aendern": lambda eintrag_nr, daten, **durch: planer.eintrag_aendern(nr, eintrag_nr, daten, **durch),
                "oeffnen": lambda person, groesse=DESKTOP, dunkel=False: haus["oeffnen"](event, groesse, person=person, dunkel=dunkel)}

    bauen.uhr = lambda zeit: monkeypatch.setattr("paula.speicher._jetzt", lambda: zeit)
    return bauen


async def leseansicht(seite, titel):
    """Öffnet den Eintrag in der Leseansicht."""
    await seite.locator("#board .card", has_text=titel).first.locator(".cb").click()
    await expect(seite.locator("#dlg .vt")).to_contain_text(titel)
    return seite.locator("#dlg")


async def dialog_zu(seite):
    if await seite.locator("#dlg").is_visible():
        await seite.locator("#dlg [data-zu]").first.click()
    await expect(seite.locator("#dlg")).to_be_hidden()


async def kreise(wahl):
    """Je Kreis: Farbklasse (f0 bis f7), Breite in px, alle Klassen, gezeigter Text."""
    await expect(wahl.first).to_be_visible(timeout=KURZ)
    roh = await wahl.evaluate_all("alle => alle.map(k => [k.className, k.getBoundingClientRect().width, k.innerText.trim()])")
    return [{"farbe": " ".join(c for c in klassen.split() if re.fullmatch(r"f[0-7]", c)), "breite": breite,
             "klassen": klassen.split(), "text": text} for klassen, breite, text in roh]


async def kuerzel_von(haus, namen):
    """Die Kürzel, die die Personen-Seite für diese Namen zeigt (je Namensliste ein frisches Event)."""
    event = haus["neu"]("2026-12-24", "2026-12-26", titel="Gartenfest", personen=namen)
    seite = await haus["oeffnen"](event, DESKTOP, person=namen[0])
    await menue(seite, "Personen")
    wahl = seite.locator("#dlg .vz .av")
    await expect(wahl).to_have_count(len(namen))
    texte = [t.strip() for t in await wahl.all_inner_texts()]
    await seite.context.close()
    return texte


def verlauf_anfragen(seite):
    """Zählt ab jetzt die Anfragen an eine Adresse, die auf /verlauf endet."""
    from urllib.parse import urlparse

    gezaehlt = []
    seite.on("request", lambda a: gezaehlt.append(a.url) if urlparse(a.url).path.endswith("/verlauf") else None)
    return gezaehlt


async def axe_kreise(seite, wo):
    from axe_playwright_python.async_playwright import Axe

    ergebnis = await Axe().run(seite, options={"runOnly": {"type": "rule", "values": KREIS_REGELN}})
    return [(wo, v["id"], n["target"]) for v in ergebnis.response["violations"] for n in v["nodes"]]


# AC-05, AC-06: ein Zeichen, wenn der Anfang eindeutig ist; bei gleichem Anfang das zweite Zeichen dazu.
async def test_kuerzel_ein_zeichen_und_zweites_bei_gleichem_anfang(haus):
    assert await kuerzel_von(haus, ("Steffi", "Jonas", "Mia")) == ["S", "J", "M"]
    assert await kuerzel_von(haus, ("Omi", "Opa", "Olaf")) == ["Om", "Op", "Ol"]
    # Wer als Einzige mit ihrem Zeichen beginnt, behält ein Zeichen.
    assert await kuerzel_von(haus, ("Omi", "Steffi", "Opa")) == ["Om", "S", "Op"]


# AC-07: weiterer Gleichstand nimmt das nächste freie Zeichen des Namens, danach die Ausweichreihe 2 bis 9, a bis z.
async def test_kuerzel_bei_weiterem_gleichstand(haus):
    faelle = [(("Omi", "Omar"), ["Om", "Oa"]), (("Omi", "Omar", "Oiwa"), ["Om", "Oa", "Oi"]), (("Oma", "Omar"), ["Om", "Oa"]),
              (("Bo", "Bob", "Bobo"), ["Bo", "Bb", "B2"]), (("Omi", "O."), ["Om", "O2"])]
    falsch = []
    for namen, soll in faelle:
        ist = await kuerzel_von(haus, namen)
        if ist != soll:
            falsch.append((namen, ist, soll))
    assert not falsch, falsch
    # Zwölf Namen mit gleichem Anfang: alle Kürzel verschieden, keines länger als zwei Zeichen.
    zwoelf = ("Ada", "Adam", "Adele", "Agnes", "Alma", "Anna", "Anne", "Anton", "Arne", "Asta", "Ava", "Axel")
    alle = await kuerzel_von(haus, zwoelf)
    assert len({k.lower() for k in alle}) == 12 and all(len(k) == 2 and k[0] == "A" for k in alle), alle


# AC-08, AC-09: Emoji auf der Personen-Seite wählen und wieder leeren.
async def test_emoji_fuer_eine_person_waehlen_und_leeren(fest_am_see):
    f = fest_am_see("Omi", "Opa", "Olaf")
    planer, nr = f["planer"], f["nr"]
    seite = await f["oeffnen"]("Opa")
    await menue(seite, "Personen")
    dialog = seite.locator("#dlg")
    await expect(dialog.locator("p.hint").first).to_have_text(PERSONEN_HINWEIS, timeout=KURZ)
    kreis = dialog.locator(".vz .av").first  # Omi
    await expect(kreis).to_have_text("Om", timeout=KURZ)
    assert await kreis.evaluate("k => !!k.closest('button')"), "Der Kreis der Personen-Seite ist kein Knopf"
    # WHEN Omis Kreis angetippt wird / THEN öffnet sich die Emoji-Wahl mit eigenem Text.
    await kreis.click()
    wahl = dialog.locator(".emgrid")
    await expect(wahl).to_be_visible(timeout=KURZ)
    text = "Emoji für Omi wählen"
    assert await wahl.evaluate("(g, t) => g.innerText.includes(t) || !!g.querySelector(`[aria-label='${t}']`)", text), text
    await expect(wahl.locator("button.none")).to_have_text("Kein Emoji (Kürzel „Om“ zeigen)")
    # WHEN ein Emoji gewählt wird / THEN zeigt es der Kreis in derselben Tönung, und der Plan trägt es.
    await wahl.locator('button[data-em="🎄"]').click()
    await warte_bis(lambda: planer.personen(nr)[0].get("emoji") == "🎄")
    await expect(kreis).to_have_text("🎄")
    await expect(kreis).to_have_class(re.compile(r"\bbild\b"))
    await expect(kreis).to_have_class(re.compile(r"\bf0\b"))
    # WHEN „Kein Emoji“ gewählt wird / THEN ist das Emoji leer, und der Kreis zeigt wieder das Kürzel.
    await seite.wait_for_timeout(300)
    if not await wahl.count():
        await kreis.click()
    await wahl.locator("button.none").click()
    await warte_bis(lambda: planer.personen(nr)[0].get("emoji") == "")
    await expect(kreis).to_have_text("Om")
    await expect(kreis).not_to_have_class(re.compile(r"\bbild\b"))
    assert "style=" not in await seite.inner_html("#dlg")
    assert not seite.fehler


# AC-13: derselbe Kreis an allen Stellen (Farbklasse, Größe).
async def test_kreise_tragen_ueberall_dieselbe_farbe_und_groesse(fest_am_see):
    f = fest_am_see("Steffi", "Jonas", "Mia")
    planer, nr, wer = f["planer"], f["nr"], f["wer"]
    farbe = {p["name"]: p.get("farbe") for p in planer.personen(nr)}
    assert farbe == {"Steffi": 0, "Jonas": 1, "Mia": 2}, farbe
    kuchen = f["neu"]("Kuchen backen", zustaendig=[wer["Steffi"], wer["Jonas"]])
    seite = await f["oeffnen"]("Jonas")

    async def pruefen(wo, wahl, farben, breite):
        ist = await kreise(wahl)
        assert [k["farbe"] for k in ist] == farben, (wo, [k["klassen"] for k in ist])
        assert all(abs(k["breite"] - breite) < 0.5 for k in ist), (wo, [k["breite"] for k in ist])

    await pruefen("Karte", seite.locator("#board .card", has_text="Kuchen backen").locator(".who .av"), ["f0", "f1"], 24)
    await pruefen("Kopf", seite.locator("#meBtn .av"), ["f1"], 38)
    dialog = await leseansicht(seite, "Kuchen backen")
    await pruefen("Leseansicht", dialog.locator(".vl .who .av"), ["f0", "f1"], 24)
    await seite.click("#vEdit")
    await expect(seite.locator("#e-t")).to_be_visible()
    await pruefen("Zuständig im Formular", dialog.locator('label:has(input[name="wer"]) .av'), ["f0", "f1", "f2"], 24)
    await seite.keyboard.press("Escape")
    await dialog_zu(seite)
    await menue(seite, "Personen")
    await pruefen("Personen-Seite", dialog.locator(".vz .av"), ["f0", "f1", "f2"], 38)
    await dialog.locator("[data-menue]").click()
    await dialog.locator(".menu button", has_text="Namen wechseln").click()
    await pruefen("Wer bist du?", dialog.locator(".people .av"), ["f0", "f1", "f2"], 38)
    await dialog_zu(seite)
    # Im Verlauf: Steffi ändert den Eintrag, ihr Kreis steht in der Liste.
    f["aendern"](kuchen, {"ort": "Küche"}, durch=(wer["Steffi"], "app"))
    await neu_geladen(seite)
    dialog = await leseansicht(seite, "Kuchen backen")
    await dialog.locator("details.verlauf summary").click(timeout=KURZ)
    await pruefen("Verlauf", dialog.locator(".vliste .av").first, ["f0"], 24)
    assert not seite.fehler


# AC-14: der eigene Kreis trägt einen Ring in Textfarbe statt der gefüllten Akzentfläche; fremde Kreise tragen keinen.
async def test_eigener_kreis_mit_ring_hell_und_dunkel(fest_am_see):
    f = fest_am_see("Steffi", "Jonas", "Mia")
    kuchen = f["neu"]("Kuchen backen", zustaendig=[f["wer"]["Steffi"], f["wer"]["Jonas"]])
    # Für den Verlauf: erst Steffi, dann Jonas ändern; neueste zuerst steht Jonas oben.
    f["aendern"](kuchen, {"ort": "Küche"}, durch=(f["wer"]["Steffi"], "app"))
    f["aendern"](kuchen, {"ort": "Garten"}, durch=(f["wer"]["Jonas"], "app"))

    def rgb(hexwert):
        return "rgb(%d, %d, %d)" % tuple(int(hexwert.strip().lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))

    for dunkel in (False, True):
        seite = await f["oeffnen"]("Jonas", dunkel=dunkel)
        tinte, akzent = [rgb(await seite.evaluate(f"getComputedStyle(document.documentElement).getPropertyValue('{n}')"))
                         for n in ("--ink", "--accent")]

        async def stil(wahl):
            await expect(wahl.first).to_be_visible(timeout=KURZ)
            return await wahl.evaluate_all("alle => alle.map(k => { const s = getComputedStyle(k); return [s.boxShadow, s.backgroundColor]; })")

        def ring(wo, werte, eigener):
            for stelle, (schatten, grund) in enumerate(werte):
                if stelle == eigener:
                    assert schatten != "none" and tinte in schatten, (wo, dunkel, "eigener Kreis ohne Ring in Textfarbe", schatten)
                    assert grund != akzent, (wo, dunkel, "eigener Kreis noch als gefüllte Akzentfläche", grund)
                else:
                    assert schatten == "none", (wo, dunkel, "fremder Kreis mit Ring", schatten)

        ring("Kopf", await stil(seite.locator("#meBtn .av")), 0)
        dialog = await leseansicht(seite, "Kuchen backen")
        ring("Leseansicht", await stil(dialog.locator(".vl .who .av")), 1)
        await dialog.locator("details.verlauf summary").click(timeout=KURZ)
        await expect(dialog.locator(".vliste .av")).to_have_count(2, timeout=KURZ)
        ring("Verlauf", await stil(dialog.locator(".vliste .av")), 0)
        await dialog_zu(seite)
        await menue(seite, "Personen")
        ring("Personen-Seite", await stil(dialog.locator(".vz .av")), 1)
        await seite.context.close()


# AC-15: allein stehender Kreis mit Rolle und Namen; neben dem sichtbaren Namen im Knopf bleibt er stumm.
async def test_kreis_hat_einen_namen_fuer_vorleseprogramme(fest_am_see):
    f = fest_am_see("Omi", "Opa", "Olaf")
    f["neu"]("Kaffee kochen", zustaendig=[f["wer"]["Opa"], f["wer"]["Olaf"]])
    seite = await f["oeffnen"]("Omi")
    karte = seite.locator("#board .card", has_text="Kaffee kochen").locator(".who .av")
    await expect(karte).to_have_count(2)
    assert await karte.evaluate_all("alle => alle.map(k => [k.getAttribute('role'), k.getAttribute('aria-label')])") == [
        ["img", "Opa"], ["img", "Olaf"]]
    await seite.click("#meBtn")
    await seite.locator("#dlg .menu button", has_text="Namen wechseln").click()
    knoepfe = seite.locator("#dlg .people button .av")
    await expect(knoepfe).to_have_count(3)
    assert await knoepfe.evaluate_all("alle => alle.map(k => k.getAttribute('aria-hidden'))") == ["true"] * 3


# AC-15, AC-17 (axe-Teil), AC-30 (axe): keine Verstöße an Plan, Personen-Seite und aufgeklapptem Verlauf.
@pytest.mark.parametrize("dunkel", [False, True])
async def test_kreise_und_verlauf_mit_axe(fest_am_see, dunkel):
    f = fest_am_see("Omi", "Opa", "Olaf", "Steffi", "Jonas", "Mia", "Ida", "Karl")  # alle acht Farben
    planer, nr, wer = f["planer"], f["nr"], f["wer"]
    planer.person_aendern(nr, wer["Opa"], {"emoji": "🦊"})
    fest_am_see.uhr(GESTERN_1830)
    kaffee = f["neu"]("Kaffee", zustaendig=list(wer.values()), durch=(wer["Omi"], "app"))
    fest_am_see.uhr(HEUTE_0905)
    f["aendern"](kaffee, {"titel": "Kaffee und Kuchen"}, durch=(wer["Opa"], "claude"))
    f["aendern"](kaffee, {"ort": "Garten"}, durch=(wer["Olaf"], "app"))
    seite = await f["oeffnen"]("Omi", dunkel=dunkel)
    await expect(seite.locator("#board .card .who .av")).to_have_count(8)
    assert await axe_kreise(seite, "Plan") == []
    await menue(seite, "Personen")
    await expect(seite.locator("#dlg .vz .av")).to_have_count(8)
    assert await axe_kreise(seite, "Personen-Seite") == []
    await seite.locator("#dlg [data-menue]").click()
    await dialog_zu(seite)
    dialog = await leseansicht(seite, "Kaffee und Kuchen")
    await dialog.locator("details.verlauf summary").click(timeout=KURZ)
    await expect(dialog.locator(".vliste .av")).to_have_count(3, timeout=KURZ)
    assert await axe_kreise(seite, "Leseansicht mit Verlauf") == []
    assert "style=" not in await seite.inner_html("#dlg")
    assert not seite.fehler


# AC-17: Kontrast der getönten Kreise rechnerisch aus app.css (8 Farben hell, je 8 in beiden dunklen Blöcken).
def test_kreisfarben_kontrast_in_der_gestaltung():
    from paula.dienst import WEB

    css = re.sub(r"/\*.*?\*/", "", (WEB / "app.css").read_text(encoding="utf-8"), flags=re.DOTALL)

    def block(kopf):
        werte = {}
        for treffer in re.finditer(r"(?<![\w\])])" + re.escape(kopf) + r"\s*\{([^}]*)\}", css):
            werte.update((n, w.strip()) for n, w in re.findall(r"(--[\w-]+)\s*:\s*([^;}]+)", treffer.group(1)))
        assert werte, f"Block {kopf} fehlt in app.css"
        return werte

    def rgb(hexwert):
        assert re.fullmatch(r"#[0-9A-Fa-f]{6}", hexwert), hexwert
        return [int(hexwert[i:i + 2], 16) for i in (1, 3, 5)]

    def mischen(farbe, anteil, andere):  # wie color-mix(in srgb, farbe anteil, andere)
        return [a * anteil + b * (1 - anteil) for a, b in zip(farbe, andere)]

    def helligkeit(farbe):
        r, g, b = [(w / 255) / 12.92 if w / 255 <= 0.04045 else ((w / 255 + 0.055) / 1.055) ** 2.4 for w in farbe]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def kontrast(a, b):
        hell, dunkel = sorted((helligkeit(a), helligkeit(b)), reverse=True)
        return (hell + 0.05) / (dunkel + 0.05)

    gemessen, zu_schwach = 0, []
    for kopf, soll in ((":root", KREISE_HELL), (':root:not([data-theme="light"])', KREISE_DUNKEL), (':root[data-theme="dark"]', KREISE_DUNKEL)):
        werte = block(kopf)
        farben = [werte.get(f"--p{n}", "fehlt") for n in range(8)]
        assert [w.upper() for w in farben] == soll, (kopf, farben)
        tinte, flaeche = rgb(werte["--ink"]), rgb(werte["--surface"])
        for n, wert in enumerate(farben):
            k = kontrast(mischen(rgb(wert), 0.62, tinte), mischen(rgb(wert), 0.16, flaeche))
            gemessen += 1
            if k < 4.5:
                zu_schwach.append((kopf, n, round(k, 2)))
    assert gemessen == 24 and not zu_schwach, zu_schwach
    # Die Klassen f0 bis f7 setzen die Farbe des Kreises.
    for n in range(8):
        assert re.search(rf"\.f{n}\s*\{{\s*--pf\s*:\s*var\(--p{n}\)", css), f".f{n} setzt --pf nicht"


# AC-29, AC-27: die Zeile „Zuletzt geändert von …“ unter den Knöpfen, Zeitpunkt nach der Uhr des Geräts.
async def test_zeile_zuletzt_geaendert_in_der_leseansicht(fest_am_see):
    f = fest_am_see("Omi", "Opa", "Olaf")
    wer = f["wer"]
    a, b, c, d = [f["neu"](titel) for titel in ("Kaffee kochen", "Kuchen holen", "Stühle stellen", "Lampions aufhängen")]
    fest_am_see.uhr(GESTERN_1830)
    f["aendern"](a, {"ort": "Küche"}, durch=(wer["Omi"], "app"))
    f["aendern"](d, {"ort": "Terrasse"})  # ohne handelnde Person
    fest_am_see.uhr(HEUTE_0905)
    f["aendern"](b, {"ort": "Bäckerei"}, durch=(wer["Opa"], "claude"))
    fest_am_see.uhr(FRUEHER_1215)
    f["aendern"](c, {"ort": "Garten"}, durch=(wer["Olaf"], "app"))
    seite = await f["oeffnen"]("Omi")

    async def zeile(titel):
        await dialog_zu(seite)
        dialog = await leseansicht(seite, titel)
        summe = dialog.locator("details.verlauf > summary")
        await expect(summe).to_be_visible(timeout=KURZ)
        assert await dialog.evaluate("d => !!(d.querySelector('.foot').compareDocumentPosition(d.querySelector('details.verlauf')) & 4)"), "Verlauf steht nicht unter den Knöpfen"
        return " ".join((await summe.inner_text()).split())

    text = await zeile("Kaffee kochen")
    assert "Zuletzt geändert von Omi, gestern 18:30" in text and "über Claude" not in text, text
    text = await zeile("Kuchen holen")
    assert "Zuletzt geändert von Opa" in text and "heute 09:05" in text and "über Claude" in text, text
    text = await zeile("Stühle stellen")
    assert "Zuletzt geändert von Olaf" in text and "12:15" in text and re.search(r"\b20\.", text), text
    assert "heute" not in text and "gestern" not in text, text
    # AC-27: ohne Person kein Name und kein Platzhalter.
    text = await zeile("Lampions aufhängen")
    assert "Zuletzt geändert" in text and "gestern 18:30" in text, text
    assert not re.search(r"None|null|undefined|Omi|Opa|Olaf", text), text
    assert not seite.fehler


# AC-30: aufklappen per Tipp und per Tastatur; je Änderung Kreis, Name, Zeitpunkt, Angaben; neueste zuerst.
async def test_verlauf_aufklappen_zeigt_die_aenderungen(fest_am_see):
    f = fest_am_see("Omi", "Opa", "Olaf")
    wer = f["wer"]
    fest_am_see.uhr(GESTERN_1830)
    kaffee = f["neu"]("Kaffee", durch=(wer["Omi"], "app"))
    fest_am_see.uhr(HEUTE_0905)
    f["aendern"](kaffee, {"titel": "Kaffee und Kuchen"}, durch=(wer["Opa"], "claude"))
    fest_am_see.uhr(HEUTE_0920)
    f["aendern"](kaffee, {"erledigt": True}, durch=(wer["Olaf"], "app"))
    seite = await f["oeffnen"]("Omi")
    dialog = await leseansicht(seite, "Kaffee und Kuchen")
    verlauf, summe, liste = dialog.locator("details.verlauf"), dialog.locator("details.verlauf > summary"), dialog.locator(".vliste")
    await expect(summe).to_contain_text("Zuletzt geändert von Olaf, heute 09:20", timeout=KURZ)
    assert await verlauf.get_attribute("open") is None  # zu, bis jemand tippt
    # Kein Standardmarker des Browsers.
    assert await summe.evaluate("s => { const c = getComputedStyle(s); return c.listStyleType === 'none' || c.display !== 'list-item'; }")
    await summe.click()
    await expect(dialog.locator("details.verlauf[open]")).to_be_visible(timeout=KURZ)
    await expect(liste.locator(".av")).to_have_text(["Ol", "Op", "Om"], timeout=KURZ)
    text = " ".join((await liste.inner_text()).split())
    folge = ["Olaf", "heute 09:20", "Abgehakt", "Opa", "heute 09:05", "Titel: „Kaffee“ → „Kaffee und Kuchen“", "Omi", "gestern 18:30"]
    stellen = [text.find(teil) for teil in folge]
    assert -1 not in stellen and stellen == sorted(stellen), (text, stellen)  # neueste zuerst
    assert text.count("über Claude") == 1 and text.find("Opa") < text.find("über Claude") < text.find("Omi"), text
    assert text.lower().rfind("angelegt") > text.find("Titel:"), text  # „angelegt“ steht am Ende
    assert not re.search(r"None|null|undefined", text), text
    # Zuklappen und per Tastatur wieder aufklappen.
    await summe.click()
    await expect(dialog.locator("details.verlauf[open]")).to_have_count(0)
    await summe.focus()
    await seite.keyboard.press("Enter")
    await expect(dialog.locator("details.verlauf[open]")).to_be_visible(timeout=KURZ)
    await expect(liste.locator(".av")).to_have_count(3, timeout=KURZ)
    assert "style=" not in await seite.inner_html("#dlg")
    assert not seite.fehler


# AC-31: der Verlauf wird erst beim Aufklappen geholt, dann genau einmal.
async def test_verlauf_laedt_erst_beim_aufklappen(fest_am_see):
    f = fest_am_see("Omi", "Opa", "Olaf")
    kaffee, andere = f["neu"]("Kaffee kochen"), f["neu"]("Stühle stellen")
    f["aendern"](kaffee, {"ort": "Küche"}, durch=(f["wer"]["Omi"], "app"))
    seite = await f["oeffnen"]("Opa")
    anfragen = verlauf_anfragen(seite)
    dialog = await leseansicht(seite, "Kaffee kochen")
    await expect(dialog.locator("details.verlauf > summary")).to_be_visible(timeout=KURZ)
    # WHEN die Seite nachzieht (jemand ändert einen anderen Eintrag) / THEN geht keine Anfrage nach dem Verlauf hinaus.
    f["aendern"](andere, {"ort": "Garten"})
    await neu_geladen(seite)
    assert anfragen == []
    # WHEN aufgeklappt wird / THEN genau eine.
    await dialog.locator("details.verlauf > summary").click()
    await expect(dialog.locator(".vliste")).to_be_visible(timeout=KURZ)
    await seite.wait_for_timeout(300)
    assert len(anfragen) == 1, anfragen


# AC-32 (Teil ohne Verlauf): ändert sich der offene Eintrag nicht, wird die Leseansicht nicht neu gebaut.
async def test_nachziehen_baut_unveraenderte_leseansicht_nicht_neu(fest_am_see):
    f = fest_am_see("Omi", "Opa", "Olaf")
    f["neu"]("Kaffee kochen", ort="Küche")
    andere = f["neu"]("Stühle stellen")
    seite = await f["oeffnen"]("Opa")
    dialog = await leseansicht(seite, "Kaffee kochen")
    await dialog.locator(".vl").evaluate("k => { k.marke = 'bleibt'; }")
    f["aendern"](andere, {"titel": "Bänke stellen"})
    await neu_geladen(seite)
    await expect(seite.locator("#board .card", has_text="Bänke stellen")).to_be_attached()  # der Plan ist nachgezogen
    assert await dialog.locator(".vl").evaluate("k => k.marke") == "bleibt", "Die Leseansicht wurde neu gebaut, obwohl sich der Eintrag nicht geändert hat"


# AC-32: der aufgeklappte Verlauf bleibt beim Nachziehen offen; nach einer Änderung von außen steht die neue Zeile da.
async def test_aufgeklappter_verlauf_uebersteht_das_nachziehen(fest_am_see):
    f = fest_am_see("Omi", "Opa", "Olaf")
    wer = f["wer"]
    fest_am_see.uhr(GESTERN_1830)
    kaffee, andere = f["neu"]("Kaffee", durch=(wer["Omi"], "app")), f["neu"]("Stühle stellen")
    seite = await f["oeffnen"]("Olaf")
    dialog = await leseansicht(seite, "Kaffee")
    offen = dialog.locator("details.verlauf[open]")
    await dialog.locator("details.verlauf > summary").click(timeout=KURZ)
    await expect(offen.locator(".vliste .av")).to_have_count(1, timeout=KURZ)
    await offen.evaluate("k => { k.marke = 'bleibt'; }")
    # WHEN nachgezogen wird, ohne dass sich der offene Eintrag geändert hat / THEN ist es derselbe Knoten, weiter offen.
    f["aendern"](andere, {"ort": "Garten"})
    await neu_geladen(seite)
    assert await offen.evaluate("k => k.marke", timeout=KURZ) == "bleibt"
    await expect(offen.locator(".vliste .av")).to_have_count(1)
    # WHEN jemand den offenen Eintrag ändert / THEN ist die Ansicht neu, der Verlauf wieder offen und nachgeladen.
    fest_am_see.uhr(HEUTE_0905)
    f["aendern"](kaffee, {"titel": "Kaffee und Kuchen"}, durch=(wer["Opa"], "claude"))
    await neu_geladen(seite)
    await expect(dialog.locator(".vt")).to_contain_text("Kaffee und Kuchen")
    await expect(dialog.locator("details.verlauf > summary")).to_contain_text("Zuletzt geändert von Opa, heute 09:05")
    await expect(offen.locator(".vliste")).to_contain_text("Titel: „Kaffee“ → „Kaffee und Kuchen“", timeout=KURZ)
    await expect(offen.locator(".vliste .av")).to_have_text(["Op", "Om"])
    assert not seite.fehler


# AC-07 mit AC-32: Wird eine Person umbenannt oder bekommt sie ein Emoji, zeichnet die offene Leseansicht ihre Kreise neu.
async def test_offene_leseansicht_folgt_namen_und_emoji_der_personen(fest_am_see):
    f = fest_am_see("Omi", "Opa", "Olaf")
    planer, nr, wer = f["planer"], f["nr"], f["wer"]
    f["neu"]("Kaffee kochen", zustaendig=[wer["Omi"], wer["Olaf"]])
    seite = await f["oeffnen"]("Opa")
    dialog = await leseansicht(seite, "Kaffee kochen")
    await expect(dialog.locator(".vl .who .av")).to_have_text(["Om", "Ol"])
    await dialog.locator(".vl").evaluate("k => { k.marke = 'alt'; }")
    planer.person_aendern(nr, wer["Omi"], {"name": "Erna"})
    planer.person_aendern(nr, wer["Olaf"], {"emoji": "🦊"})
    await neu_geladen(seite)
    await expect(dialog.locator(".vl .who")).to_contain_text("Erna", timeout=KURZ)
    await expect(dialog.locator(".vl .who .av")).to_have_text(["E", "🦊"])
    assert await dialog.locator(".vl").evaluate("k => k.marke") is None, "Die Leseansicht wurde nicht neu gezeichnet"
    assert not seite.fehler


# AC-33: ein Eintrag aus der Zeit vor dem Verlauf zeigt „Angelegt am …“ und lässt sich nicht aufklappen.
async def test_alter_eintrag_ohne_verlauf_zeigt_angelegt_am(fest_am_see):
    f = fest_am_see("Omi", "Opa", "Olaf")
    fest_am_see.uhr(FRUEHER_1215)
    alt = f["neu"]("Zelt aufbauen")
    f["planer"].db.execute("DELETE FROM aenderungen WHERE eintrag_id = ?", (alt,))
    seite = await f["oeffnen"]("Omi")
    anfragen = verlauf_anfragen(seite)
    dialog = await leseansicht(seite, "Zelt aufbauen")
    zeile = dialog.locator(".verlauf")
    await expect(zeile).to_be_visible(timeout=KURZ)
    text = " ".join((await zeile.inner_text()).split())
    assert re.search(r"Angelegt am .*\b20\.", text) and "Zuletzt" not in text, text
    assert await dialog.evaluate("d => !!(d.querySelector('.foot').compareDocumentPosition(d.querySelector('.verlauf')) & 4)")
    # WHEN die Zeile angetippt wird / THEN klappt nichts auf, und nichts wird geholt.
    await zeile.click()
    await seite.wait_for_timeout(300)
    await expect(dialog.locator("details.verlauf[open]")).to_have_count(0)
    await expect(dialog.locator(".vliste")).to_have_count(0)
    assert anfragen == []
    assert not seite.fehler


# ---- Neue Version ankündigen und auf Tipp übernehmen (Issue #21) -----------------------------------------------------
# Wie in Frieda (engine/tests/pwa_browser.mjs) und Gregor (e2e/pwa-update-*): Der Dienst liefert unter derselben Adresse
# einen neuen Helfer aus, die Seite fragt nach (registration.update), und der Test sieht nach, was der Browser tut.

FRAGE_HELFER = """async wer => { const r = await navigator.serviceWorker.getRegistration();
  const w = wer === 'wartet' ? r && r.waiting : navigator.serviceWorker.controller;
  if (!w) return null;
  return await new Promise(fertig => { const k = new MessageChannel(); k.port1.onmessage = m => fertig(m.data);
    setTimeout(() => fertig('keine Antwort'), 3000); w.postMessage({ typ: 'version' }, [k.port2]); }); }"""
NACHSEHEN = "navigator.serviceWorker.getRegistration().then(r => r.update()).catch(() => {})"
GELADEN = "fetch('/app/app.css').then(r => r.text()).then(t => t.includes('/* Probe #21 */'))"


class HelferDienst:
    """Stellschrauben am Dienst der Bühne für die Prüfung auf Neueres (Issue #25), wie der Testserver in Frieda
    (`/__verz/<ms>`): `sw.js` verzögern oder scheitern lassen, eine Datei des Vorrats verzögern, Anfragen zählen."""

    def __init__(self):
        self.verzoegerung = 0.0  # Sekunden, die eine Anfrage an sw.js liegen bleibt
        self.status = 200        # anderer Wert: sw.js antwortet mit diesem Fehler
        self.dateien = {}        # Datei unter /app/ -> Sekunden Verzögerung (langsames Laden einer neuen Version)
        self.anfragen = []       # je Anfrage an sw.js ein Eintrag: der Stand, den sie beim Eintreffen sah


@pytest.fixture
def helfer_dienst(monkeypatch):
    """Greift im Dienst selbst ein, nicht im Browser: Das Umleiten von Anfragen durch Playwright erreicht die Prüfung
    des Service Workers nicht. Die Fixture muss vor `app_bauen` stehen, weil der Dienst seine Wege beim Bauen festlegt."""
    from aiohttp import web
    from paula import dienst
    stell = HelferDienst()
    echt_helfer, echt_datei = dienst.app_helfer, dienst.app_datei

    async def app_helfer(anfrage):
        stell.anfragen.append(dienst.STAND_DER_APP)
        if stell.status != 200:
            return web.Response(status=stell.status, text="Erfundene Störung")
        antwort = await echt_helfer(anfrage)  # der Inhalt vom Eintreffen der Anfrage, auch wenn sie danach liegen bleibt
        if stell.verzoegerung:
            await asyncio.sleep(stell.verzoegerung)
        return antwort

    async def app_datei(anfrage):
        sekunden = stell.dateien.get(anfrage.match_info["pfad"])
        if sekunden:
            await asyncio.sleep(sekunden)
        return await echt_datei(anfrage)

    monkeypatch.setattr(dienst, "app_helfer", app_helfer)
    monkeypatch.setattr(dienst, "app_datei", app_datei)
    return stell


@pytest.fixture(params=["chromium", "webkit"])
async def versionen(request, aiohttp_server, planer, tmp_path, monkeypatch, helfer_dienst):
    """Dienst mit Beispiel-Event, eine Seite der App im gewählten Browser und `ausliefern`, das eine neue Version
    bereitstellt: neue Prüfsumme, neues Versionswort, App-Dateien aus einer Kopie (mit Probe-Zeile, ohne `fehlt`).
    `notizen` (Issue #24) kommt vorher in beide Textkataloge: `{n: {"de": (satz, [punkte]), "en": (satz, [punkte])}}`;
    `ohne_kennung` liefert einen Helfer aus, der wie vor #24 nicht auf `{typ: 'kennung'}` antwortet; mit
    `kennung_nach_ms` (Issue #35) antwortet er darauf erst nach dieser Zeit."""
    import shutil
    from paula import dienst, texte
    daten = beispiel.anlegen(planer)
    server = await aiohttp_server(app_bauen(Einstellungen(daten=":memory:"), planer))
    schluessel = daten["event"]["schluessel"]
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=os.environ.get("PAULA_CHROMIUM") or None)
                   if request.param == "chromium" else p.webkit.launch())
        kontext = await b.new_context(viewport={"width": HANDY[0], "height": HANDY[1]}, locale="de-DE", has_touch=True)
        await kontext.add_init_script(f"localStorage.setItem('paula.{schluessel}', '{{\"ich\": {daten['personen']['Ida']}}}')")
        seite = await kontext.new_page()
        await seite.goto(f"http://{server.host}:{server.port}/e/{schluessel}")
        await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
        await helfer_bereit(seite)

        def ausliefern(wort, fehlt=None, notizen=None, ohne_kennung=False, kennung_nach_ms=0):
            for n, je_sprache in (notizen or {}).items():
                for sprache, (satz, punkte) in je_sprache.items():
                    monkeypatch.setitem(texte.KATALOGE[sprache], f"app.notiz.{n}.satz", satz)
                    monkeypatch.setitem(texte.KATALOGE[sprache], f"app.notiz.{n}.datum", "2026-12-28")
                    for k, punkt in enumerate(punkte, 1):
                        monkeypatch.setitem(texte.KATALOGE[sprache], f"app.notiz.{n}.punkt.{k}", punkt)
            kopie = tmp_path / wort
            shutil.copytree(dienst.WEB, kopie)
            with open(kopie / "app.css", "a", encoding="utf-8") as f:
                f.write("\n/* Probe #21 */\n")
            if fehlt:
                (kopie / fehlt).unlink()
            if ohne_kennung:
                zeilen = (kopie / "sw.js").read_text(encoding="utf-8").splitlines(keepends=True)
                bleibt = [z for z in zeilen if "'kennung'" not in z]
                assert len(zeilen) - len(bleibt) == 1 and any("=== 'version'" in z for z in bleibt), (
                    "sw.js: Die Antwort auf {typ: 'kennung'} steht nicht in einer eigenen Zeile (Spec #24: eine Zeile)")
                (kopie / "sw.js").write_text("".join(bleibt), encoding="utf-8")
            if kennung_nach_ms:
                helfer = (kopie / "sw.js").read_text(encoding="utf-8")
                sofort = "e.ports[0]?.postMessage(KENNUNG);"
                assert helfer.count(sofort) == 1, "sw.js: Die Antwort auf {typ: 'kennung'} sieht anders aus als erwartet"
                (kopie / "sw.js").write_text(helfer.replace(
                    sofort, "setTimeout(() => e.ports[0]?.postMessage(KENNUNG), %d);" % kennung_nach_ms), encoding="utf-8")
            monkeypatch.setattr(dienst, "WEB", kopie)
            monkeypatch.setattr(dienst, "STAND_DER_APP", "probe-" + wort)
            monkeypatch.setattr(dienst, "VERSION", wort + " · 24.12.2026")

        yield seite, ausliefern
        await b.close()


async def test_neue_version_wird_angekuendigt_und_erst_auf_tipp_uebernommen(versionen):
    seite, ausliefern = versionen
    alt = await seite.evaluate(FRAGE_HELFER, "laeuft")
    hinweis = seite.locator("#neu")
    await expect(hinweis).to_be_hidden()
    ausliefern("Lamm-Lampe")
    await seite.evaluate(NACHSEHEN)
    await expect(hinweis).to_be_visible(timeout=15000)
    await expect(hinweis).to_contain_text("Neue Version verfügbar: Lamm-Lampe")
    await expect(hinweis.locator("button")).to_have_text(["Später", "Aktualisieren"])
    assert await seite.evaluate(FRAGE_HELFER, "wartet") == "Lamm-Lampe"
    # Ohne Tipp bleibt die alte Version, auch nach dem Neuladen der Seite; der Hinweis kommt wieder.
    assert not await seite.evaluate(GELADEN)
    await seite.reload()
    await expect(hinweis).to_be_visible(timeout=15000)
    assert await seite.evaluate(FRAGE_HELFER, "laeuft") == alt and not await seite.evaluate(GELADEN)
    # „Später“ blendet ihn aus.
    await seite.locator("#neuSpaeter").click()
    await expect(hinweis).to_be_hidden()
    await seite.reload()
    await expect(hinweis).to_be_visible(timeout=15000)
    # Der Tipp lädt die neue Version: neuer Helfer, neue Dateien, nur noch ihr Vorrat.
    async with seite.expect_navigation():
        await seite.locator("#neuLaden").click()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await helfer_bereit(seite)
    assert await seite.evaluate(FRAGE_HELFER, "laeuft") == "Lamm-Lampe"
    assert await seite.evaluate(GELADEN)
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate("caches.keys().then(k => k.filter(n => n.startsWith('paula-')))") == ["paula-probe-Lamm-Lampe"]


async def test_hinweis_wartet_bis_nichts_ungespeichertes_offen_ist(versionen):
    seite, ausliefern = versionen
    hinweis = seite.locator("#neu")
    feld = seite.locator("#pager .quick").first
    await feld.fill("15:00 Kaffee")  # angefangen, noch nicht gespeichert
    ausliefern("Lamm-Lampe")
    await seite.evaluate(NACHSEHEN)
    await warte_bis_wartet(seite)
    await expect(hinweis).to_be_hidden()
    await feld.fill("")
    await expect(hinweis).to_be_visible()
    # Ein offenes Formular hält ihn ebenso zurück; nach dem Schließen ist er wieder da.
    await seite.locator("#pager .card").first.click()
    await expect(seite.locator("#dlg")).to_be_visible()
    await expect(hinweis).to_be_hidden()
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()
    await expect(hinweis).to_be_visible()


async def warte_bis_wartet(seite, sekunden=15):
    for _ in range(sekunden * 10):
        if await seite.evaluate(FRAGE_HELFER, "wartet"):
            return
        await asyncio.sleep(0.1)
    raise AssertionError("keine neue Version wartet")


async def test_unvollstaendiges_update_wird_verworfen(versionen):
    seite, ausliefern = versionen
    alt = await seite.evaluate(FRAGE_HELFER, "laeuft")
    ausliefern("Lamm-Lampe", fehlt="app.css")  # Funkloch: eine Datei kommt nicht an
    await seite.evaluate(NACHSEHEN)
    await seite.wait_for_function("navigator.serviceWorker.getRegistration().then(r => !r.installing)")
    await asyncio.sleep(0.5)
    assert await seite.evaluate(FRAGE_HELFER, "wartet") is None
    await expect(seite.locator("#neu")).to_be_hidden()
    assert await seite.evaluate(FRAGE_HELFER, "laeuft") == alt
    assert await seite.evaluate("caches.keys().then(k => k.filter(n => n.startsWith('paula-')).length)") == 1
    # Kommt die Version beim nächsten Nachsehen vollständig an, wird sie angeboten.
    ausliefern("Lamm-Leiter")
    await seite.evaluate(NACHSEHEN)
    await expect(seite.locator("#neu")).to_contain_text("Lamm-Leiter", timeout=15000)


# ---- Seiten ohne Event am Vorrat vorbei (Issue #47) ---------------------------------------------------------------
# Die Seiten ohne Event (/, /neu, /link, /admin) liegen im Geltungsbereich des Helfers. Sie laden ihre Dateien und
# Texte unter /web/…, das der Helfer nicht abfängt, und zeigen so immer den Stand des Servers; die App unter /e/…
# behält ihren Vorrat bis „Aktualisieren“.

SEITEN_OHNE_EVENT = ("/", "/neu", "/link", "/admin")
SEITE_GELADEN = """async () => { const links = [...document.querySelectorAll('link[rel=stylesheet]')];
  if (!links.length) return 'keine Gestaltung';
  const texte = await Promise.all(links.map(l => fetch(l.href).then(r => r.text())));
  return texte.every(t => t.includes('/* Probe #21 */')); }"""
GENUTZTE_PFADE = "performance.getEntriesByType('resource').map(r => new URL(r.name).pathname)"
VORRAT_PFADE = """async () => { const pfade = [];
  for (const name of (await caches.keys()).filter(n => n.startsWith('paula-')))
    for (const r of await (await caches.open(name)).keys()) pfade.push(new URL(r.url).pathname);
  return pfade; }"""


async def seite_ohne_event(app, pfad):
    """Zweite Seite im Kontext der App, also unter Kontrolle des Helfers, auf einer Seite ohne Event."""
    seite = await app.context.new_page()
    await seite.goto(app.url.split("/e/")[0] + pfad)
    await expect(seite.locator("h1").first).not_to_have_text("")
    assert await seite.evaluate("!!navigator.serviceWorker.controller"), f"{pfad}: nicht unter Kontrolle des Helfers"
    return seite


@pytest.mark.parametrize("pfad", SEITEN_OHNE_EVENT)
async def test_seite_ohne_event_bekommt_neue_gestaltung_ohne_aktualisieren(versionen, pfad):
    # AC-1: GIVEN die App ist offen, der Helfer läuft, eine zweite Seite zeigt eine Seite ohne Event / WHEN eine neue
    # Version ausgeliefert und die zweite Seite neu geladen wird, ohne „Aktualisieren“ / THEN kommt die neue
    # Gestaltung an; die App selbst behält ihren Stand (AC-3).
    app, ausliefern = versionen
    seite = await seite_ohne_event(app, pfad)
    assert await seite.evaluate(SEITE_GELADEN) is False
    ausliefern("Lamm-Lampe")
    await seite.reload()
    await expect(seite.locator("h1").first).not_to_have_text("")
    assert await seite.evaluate(SEITE_GELADEN) is True, f"{pfad}: Gestaltung kommt aus dem Vorrat der App"
    assert not await app.evaluate(GELADEN)  # die App bleibt bei ihrem Stand, bis „Aktualisieren“ getippt ist
    await seite.close()


async def test_infoseite_zeigt_neue_texte_ohne_aktualisieren(versionen, monkeypatch):
    # AC-2: GIVEN die Infoseite unter Kontrolle des Helfers / WHEN ein Text im Katalog geändert und die Seite neu
    # geladen wird / THEN steht der neue Text frisch vom Server darauf.
    from paula import texte
    app, _ = versionen
    seite = await seite_ohne_event(app, "/")
    alt = await seite.locator("h1").inner_text()
    monkeypatch.setitem(texte.KATALOGE["de"], "app.info.titel", "Was ist Paula? (Probe #47)")
    await seite.reload()
    await expect(seite.locator("h1")).to_have_text("Was ist Paula? (Probe #47)")
    assert alt != "Was ist Paula? (Probe #47)"
    await seite.close()


async def test_seiten_ohne_event_landen_nicht_im_vorrat(versionen):
    # AC-9: GIVEN die App war geöffnet (Vorrat angelegt) / WHEN danach /, /neu, /link und /admin besucht werden /
    # THEN laden sie ihre Dateien unter /web/, und im Vorrat liegt nichts unter /web/.
    app, _ = versionen
    for pfad in SEITEN_OHNE_EVENT:
        seite = await seite_ohne_event(app, pfad)
        genutzt = await seite.evaluate(GENUTZTE_PFADE)
        assert "/web/app.css" in genutzt, (pfad, genutzt)
        assert not [p for p in genutzt if p.startswith(("/app/", "/api/texte/"))], (pfad, genutzt)
        await seite.close()
    vorrat = await app.evaluate(VORRAT_PFADE)
    assert vorrat and not [p for p in vorrat if p.startswith("/web/")], vorrat


# ---- „Auf Neueres prüfen“ und „Aktualisieren“ in den Einstellungen (Issue #25) ----------------------------------------
# Die vier Fälle der Prüfung sind eine Kopie aus Frieda (engine/tests/pwa_browser.mjs ab Zeile 106), dazu „wartet nach
# Später“ (Kotoba). `sw.js` wird im Dienst der Bühne verzögert (Fixture `helfer_dienst`).

V_PRUEFEN, V_LADEN = "Auf Neueres prüfen", "Aktualisieren"
V_PRUEFE, V_LAEDT = "Prüfe …", "Neue Version wird geladen …"
V_AKTUELL = "Aktuell: Es gibt keine neuere Version."
V_OFFLINE = "Ohne Netz nicht prüfbar."
V_FEHLER = "Gerade nicht prüfbar. Bitte später noch einmal."
V_DA = "Neue Version verfügbar: "
NUR_CHROMIUM = pytest.mark.parametrize("versionen", ["chromium"], indirect=True)
# Nachsehen von außen, ohne auf das Ergebnis zu warten.
NACHSEHEN_OHNE_WARTEN = "void navigator.serviceWorker.getRegistration().then(r => r.update()).catch(() => {})"
HELFER_STAND = "navigator.serviceWorker.getRegistration().then(r => ({ laedt: !!r.installing, wartet: !!r.waiting }))"
LAGE = """() => { const v = document.querySelector('#version'), b = document.querySelector('#versionBlock'),
  s = document.querySelector('#versionStatus'), k = document.querySelector('#versionKnopf');
  return { block: !!b && b.contains(s) && b.contains(k), unterVersion: !!b && !!(v.compareDocumentPosition(b) & 4),
    knopfNachStatus: !!(s.compareDocumentPosition(k) & 4), art: k.getAttribute('type'), marke: k.tagName + ' ' + s.tagName }; }"""
# Schreibt jeden Zustand des Versionsblocks mit: [Statuszeile, Knopftext, gesperrt].
MITSCHREIBEN = """() => { window.__verlauf = [];
  const lesen = () => { const s = document.querySelector('#versionStatus'), k = document.querySelector('#versionKnopf');
    if (s && k) window.__verlauf.push([s.textContent.trim(), k.textContent.trim(), k.disabled]); };
  new MutationObserver(lesen).observe(document.querySelector('#dlg'),
    { subtree: true, childList: true, characterData: true, attributes: true }); }"""
# Zählt, wie oft die Seite einem Helfer „uebernehmen“ schickt, und hält die Nachricht zurück (die Seite bleibt stehen).
UEBERNEHMEN_ZAEHLEN = """() => { window.__uebernehmen = 0; const echt = ServiceWorker.prototype.postMessage;
  ServiceWorker.prototype.postMessage = function (nachricht, ...rest) {
    if (nachricht && nachricht.typ === 'uebernehmen') { window.__uebernehmen++; return; }
    return echt.call(this, nachricht, ...rest); }; }"""


async def versionsblock(seite):
    """Öffnet die Einstellungen; gibt Statuszeile und Knopf unter der Versionszeile zurück."""
    await seite.click("#meBtn")
    await expect(seite.locator("#dlg h2")).to_have_text("Einstellungen")
    status, knopf = seite.locator("#versionStatus"), seite.locator("#versionKnopf")
    await expect(knopf).to_be_visible()
    return status, knopf


async def neue_version_laeuft(seite, wort):
    """Nach dem Tipp auf „Aktualisieren“: neuer Helfer, neue Dateien, nur noch ihr Vorrat."""
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await helfer_bereit(seite)
    assert await seite.evaluate(FRAGE_HELFER, "laeuft") == wort
    assert await seite.evaluate(GELADEN)
    assert await seite.evaluate("caches.keys().then(k => k.filter(n => n.startsWith('paula-')))") == ["paula-probe-" + wort]


async def test_einstellungen_zeigen_den_knopf_auf_neueres_pruefen(versionen, helfer_dienst, planer):
    # AC-01: GIVEN Ida öffnet die Einstellungen in einem Browser mit Service Worker / WHEN nichts wartet / THEN steht
    # unter der Versionszeile eine leere Statuszeile und der aktive Knopf „Auf Neueres prüfen“.
    seite, _ = versionen
    helfer_dienst.anfragen.clear()
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    await expect(knopf).to_be_enabled()
    await expect(status).to_have_count(1)
    await expect(status).to_have_text("")
    await expect(seite.locator("#version")).to_have_text(re.compile(r"^Version \S"))
    assert await seite.evaluate(LAGE) == {"block": True, "unterVersion": True, "knopfNachStatus": True, "art": "button", "marke": "BUTTON P"}
    assert "btn" in (await knopf.get_attribute("class")).split()
    assert "style=" not in await seite.inner_html("#dlg")
    await seite.wait_for_timeout(300)
    assert helfer_dienst.anfragen == []  # das Öffnen allein prüft nicht
    # Englisch.
    nr = planer.event_zu_schluessel(seite.url.rstrip("/").rsplit("/", 1)[1])
    ida = next(p["id"] for p in planer.personen(nr) if p["name"] == "Ida")
    planer.person_aendern(nr, ida, {"sprache": "en"})
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await helfer_bereit(seite)
    await seite.click("#meBtn")
    await expect(seite.locator("#dlg h2")).to_have_text("Settings")
    await expect(seite.locator("#versionKnopf")).to_have_text("Check for newer version")
    await expect(seite.locator("#versionStatus")).to_have_text("")


async def test_einstellungen_ohne_service_worker_ohne_block(buehne, browser):
    # AC-02: GIVEN ein Browser ohne `navigator.serviceWorker` / WHEN Ida die Einstellungen öffnet / THEN steht dort nur
    # die Versionszeile wie bisher, weder Knopf noch Statuszeile, und es gibt keinen Skriptfehler.
    # Gegenprobe zuerst: Mit Service Worker steht der Block da (sonst bewiese das Fehlen unten nichts).
    mit = await buehne["oeffnen"](HANDY)
    await expect(mit.locator("#titel")).to_have_text("Weihnachtstage")
    await helfer_bereit(mit)
    _, knopf = await versionsblock(mit)
    await expect(knopf).to_have_text(V_PRUEFEN)
    schluessel, ida = buehne["event"]["schluessel"], buehne["personen"]["Ida"]
    kontext = await browser.new_context(viewport={"width": HANDY[0], "height": HANDY[1]}, locale="de-DE", has_touch=True)
    await kontext.add_init_script("delete Navigator.prototype.serviceWorker")
    await kontext.add_init_script(f"localStorage.setItem('paula.{schluessel}', '{{\"ich\": {ida}}}')")
    ohne = await kontext.new_page()
    skript = []
    ohne.on("pageerror", lambda f: skript.append(str(f)))
    await ohne.goto(buehne["adresse"])
    await expect(ohne.locator("#titel")).to_have_text("Weihnachtstage")
    assert await ohne.evaluate("navigator.serviceWorker === undefined")
    await ohne.click("#meBtn")
    await expect(ohne.locator("#dlg h2")).to_have_text("Einstellungen")
    await expect(ohne.locator("#version")).to_have_text(re.compile(r"^Version \S"))
    await ohne.wait_for_timeout(500)
    await expect(ohne.locator("#versionBlock, #versionStatus, #versionKnopf")).to_have_count(0)
    assert skript == []


async def test_pruefen_sperrt_den_knopf_und_meldet_pruefe(versionen, helfer_dienst):
    # AC-03: GIVEN `sw.js` wird um 3 Sekunden verzögert / WHEN Ida „Auf Neueres prüfen“ tippt / THEN steht sofort
    # „Prüfe …“ da und der Knopf ist gesperrt, bis das Ergebnis da ist; danach ist er wieder aktiv.
    seite, _ = versionen
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    await knopf.evaluate("k => { k.__probe = true; }")
    helfer_dienst.verzoegerung = 3
    helfer_dienst.anfragen.clear()
    await knopf.click()
    await expect(status).to_have_text(V_PRUEFE, timeout=1000)
    await expect(knopf).to_be_disabled(timeout=1000)
    await warte_bis(lambda: len(helfer_dienst.anfragen) >= 1)
    await seite.wait_for_timeout(1500)  # die Antwort liegt noch beim Dienst
    await expect(status).to_have_text(V_PRUEFE, timeout=500)
    await expect(knopf).to_be_disabled(timeout=500)
    await expect(status).to_have_text(V_AKTUELL, timeout=20000)
    await expect(knopf).to_be_enabled()
    await expect(knopf).to_have_text(V_PRUEFEN)
    # Nur die Statuszeile wurde ersetzt; der Knopf ist derselbe geblieben.
    assert await knopf.evaluate("k => k.__probe === true")


async def test_pruefen_ohne_fund_fragt_zweimal_und_meldet_aktuell(versionen, helfer_dienst):
    # AC-04, Test 2 (Friedas Fall 2): GIVEN keine neue Version / WHEN Ida einmal tippt / THEN fragt die Seite `sw.js`
    # genau zweimal an, danach lädt und wartet kein Helfer, und die Statuszeile meldet „Aktuell: …“.
    seite, _ = versionen
    alt = await seite.evaluate(FRAGE_HELFER, "laeuft")
    status, knopf = await versionsblock(seite)
    helfer_dienst.anfragen.clear()
    await knopf.click()
    await expect(status).to_have_text(V_AKTUELL, timeout=15000)
    await expect(knopf).to_have_text(V_PRUEFEN)
    await expect(knopf).to_be_enabled()
    await seite.wait_for_timeout(500)
    assert len(helfer_dienst.anfragen) == 2
    assert await seite.evaluate(HELFER_STAND) == {"laedt": False, "wartet": False}
    assert await seite.evaluate(FRAGE_HELFER, "laeuft") == alt
    # Der Knopf prüft bei jedem Tipp, auch gleich noch einmal (die Drossel des selbsttätigen Nachsehens gilt für ihn nicht).
    await knopf.click()
    await warte_bis(lambda: len(helfer_dienst.anfragen) == 4)
    await expect(status).to_have_text(V_AKTUELL, timeout=15000)
    await expect(knopf).to_be_enabled()


async def test_pruefen_findet_neue_version_mit_einer_anfrage(versionen, helfer_dienst):
    # AC-05, Test 4 (Friedas Fall 4): GIVEN die neue Version „Lamm-Lampe“ ist ausgeliefert / WHEN Ida tippt / THEN
    # erscheinen „Neue Version verfügbar: Lamm-Lampe“ und „Aktualisieren“ nach nur einer Anfrage; während des Ladens
    # stand „Neue Version wird geladen …“ bei gesperrtem Knopf.
    seite, ausliefern = versionen
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    ausliefern("Lamm-Lampe")
    helfer_dienst.dateien = {"app.css": 0.5}  # das Laden dauert einen Augenblick, damit der Zwischenstand sicher zu sehen ist
    helfer_dienst.anfragen.clear()
    # Erst mitschreiben, wenn die Versionszeile steht: Ihr Eintreffen ändert den Dialog und schriebe sonst den Ruhezustand mit.
    await expect(seite.locator("#version")).to_have_text(re.compile(r"^Version \S"))
    await seite.evaluate(MITSCHREIBEN)
    await knopf.click()
    await expect(status).to_have_text(V_DA + "Lamm-Lampe", timeout=15000)
    await expect(knopf).to_have_text(V_LADEN)
    await expect(knopf).to_be_enabled()
    await seite.wait_for_timeout(500)
    assert helfer_dienst.anfragen == ["probe-Lamm-Lampe"]  # keine zweite Prüfung, wenn schon etwas geladen wird
    assert await seite.evaluate(FRAGE_HELFER, "wartet") == "Lamm-Lampe"
    verlauf = await seite.evaluate("window.__verlauf")
    assert [V_LAEDT, V_PRUEFEN, True] in verlauf, verlauf
    # AC-12 (zweiter Teil): Solange die eigene Prüfung läuft, überschreibt sie nichts; der Knopf wird erst mit dem
    # Ergebnis wieder aktiv, und „Aktuell“ steht nie da.
    assert not [z for z in verlauf if not z[2] and not z[0].startswith(V_DA)], verlauf
    assert V_AKTUELL not in [z[0] for z in verlauf], verlauf
    # Der Hinweis auf dem Plan bleibt bei offenem Dialog verborgen und kommt nach dem Schließen (vorhandene Regel).
    await expect(seite.locator("#neu")).to_be_hidden()
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#neu")).to_contain_text(V_DA + "Lamm-Lampe")


async def test_zusammengelegte_pruefung_findet_die_neue_version(versionen, helfer_dienst):
    # AC-06, Test 1 (Friedas Fall 1, Frieda #705): GIVEN `sw.js` wird um 3 Sekunden verzögert, ein Nachsehen läuft, und
    # erst danach steht die neue Version bereit / WHEN Ida den Knopf tippt / THEN erscheint innerhalb von 30 Sekunden
    # „Aktualisieren“, obwohl der Browser den Klick mit der laufenden Prüfung zusammenlegt, und der Tipp lädt sie.
    seite, ausliefern = versionen
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    helfer_dienst.verzoegerung = 3
    helfer_dienst.anfragen.clear()
    await seite.evaluate(NACHSEHEN_OHNE_WARTEN)
    await warte_bis(lambda: len(helfer_dienst.anfragen) >= 1)  # die laufende Prüfung hat sw.js im alten Stand gelesen
    ausliefern("Lamm-Lampe")
    helfer_dienst.verzoegerung = 0
    await knopf.click()
    await expect(knopf).to_have_text(V_LADEN, timeout=30000)
    await expect(status).to_have_text(V_DA + "Lamm-Lampe")
    assert await seite.evaluate(FRAGE_HELFER, "wartet") == "Lamm-Lampe"
    async with seite.expect_navigation():
        await knopf.click()
    await neue_version_laeuft(seite, "Lamm-Lampe")


@NUR_CHROMIUM
async def test_pruefen_wartet_auf_das_laden_der_neuen_version(versionen, helfer_dienst):
    # AC-07: GIVEN das Laden der neuen Version dauert länger als die Anfrage (eine Datei des Vorrats kommt erst nach
    # 5 Sekunden) / WHEN Ida tippt / THEN bleibt „Neue Version wird geladen …“ mit gesperrtem Knopf stehen, bis der
    # Helfer fertig ist, und endet in „Neue Version verfügbar: Lamm-Leiter“. Die Wartezeit der Seite bleibt, wie sie ist.
    seite, ausliefern = versionen
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    ausliefern("Lamm-Leiter")
    helfer_dienst.dateien = {"app.css": 5}
    beginn = asyncio.get_running_loop().time()
    await knopf.click()
    await expect(status).to_have_text(V_LAEDT, timeout=3000)
    await expect(knopf).to_be_disabled()
    await seite.wait_for_timeout(3000)  # länger als „ein paar Sekunden“: der Helfer lädt noch
    assert await seite.evaluate(HELFER_STAND) == {"laedt": True, "wartet": False}
    await expect(status).to_have_text(V_LAEDT, timeout=500)
    await expect(knopf).to_be_disabled(timeout=500)
    await expect(status).to_have_text(V_DA + "Lamm-Leiter", timeout=20000)
    assert asyncio.get_running_loop().time() - beginn >= 5
    await expect(knopf).to_have_text(V_LADEN)
    await expect(knopf).to_be_enabled()


@NUR_CHROMIUM
async def test_pruefen_ohne_netz_meldet_ohne_netz_nicht_pruefbar(versionen, helfer_dienst):
    # AC-08, Test 3 (Friedas Fall 3): GIVEN der Browser ist ohne Netz / WHEN Ida tippt / THEN gibt es keine Anfrage an
    # `sw.js`, die Statuszeile lautet „Ohne Netz nicht prüfbar.“, und der Knopf ist wieder aktiv.
    seite, _ = versionen
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    helfer_dienst.anfragen.clear()
    await seite.context.set_offline(True)
    await knopf.click()
    await expect(status).to_have_text(V_OFFLINE)
    await expect(knopf).to_have_text(V_PRUEFEN)
    await expect(knopf).to_be_enabled()
    await seite.wait_for_timeout(500)
    assert helfer_dienst.anfragen == []
    # Mit Netz prüft derselbe Knopf wieder.
    await seite.context.set_offline(False)
    await knopf.click()
    await expect(status).to_have_text(V_AKTUELL, timeout=15000)
    assert len(helfer_dienst.anfragen) == 2


@NUR_CHROMIUM
async def test_pruefen_bei_stoerung_meldet_gerade_nicht_pruefbar(versionen, helfer_dienst):
    # AC-09: GIVEN der Dienst antwortet auf `sw.js` mit Fehler 500 und es wartet nichts / WHEN Ida tippt / THEN lautet
    # die Statuszeile „Gerade nicht prüfbar. Bitte später noch einmal.“, der Knopf ist wieder aktiv, kein Skriptfehler.
    seite, _ = versionen
    skript = []
    seite.on("pageerror", lambda f: skript.append(str(f)))
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    helfer_dienst.status = 500
    helfer_dienst.anfragen.clear()
    await knopf.click()
    await expect(status).to_have_text(V_FEHLER, timeout=15000)
    await expect(knopf).to_have_text(V_PRUEFEN)
    await expect(knopf).to_be_enabled()
    assert helfer_dienst.anfragen  # die Seite hat wirklich angefragt
    assert await seite.evaluate(HELFER_STAND) == {"laedt": False, "wartet": False}
    # Ist die Störung vorbei, meldet der nächste Tipp wieder das Ergebnis.
    helfer_dienst.status = 200
    await knopf.click()
    await expect(status).to_have_text(V_AKTUELL, timeout=15000)
    await seite.wait_for_timeout(300)
    assert skript == []


async def test_pruefen_bei_gescheitertem_laden_meldet_nicht_aktuell(versionen, helfer_dienst):
    # F001 (a): GIVEN es gibt eine neuere Version, aber eine Datei ihres Vorrats fehlt (das Laden scheitert) / WHEN Ida
    # tippt / THEN steht „Gerade nicht prüfbar. …“ da, nie „Aktuell“, und der Knopf ist wieder frei.
    seite, ausliefern = versionen
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    ausliefern("Lamm-Lampe", fehlt="app.css")
    await expect(seite.locator("#version")).to_have_text(re.compile(r"^Version \S"))
    await seite.evaluate(MITSCHREIBEN)
    await knopf.click()
    await expect(knopf).to_be_enabled(timeout=15000)
    await expect(status).to_have_text(V_FEHLER)
    await expect(knopf).to_have_text(V_PRUEFEN)
    assert await seite.evaluate(HELFER_STAND) == {"laedt": False, "wartet": False}
    verlauf = await seite.evaluate("window.__verlauf")
    assert V_AKTUELL not in [z[0] for z in verlauf], verlauf
    # Kommt die Version danach vollständig an, findet sie derselbe Knopf.
    ausliefern("Lamm-Leiter")
    await knopf.click()
    await expect(status).to_have_text(V_DA + "Lamm-Leiter", timeout=15000)


# Kürzt nur die Wartezeit der Prüfung (90 Sekunden) auf 2 Sekunden; alle anderen Wecker der Seite bleiben, wie sie sind.
WARTEZEIT_KUERZEN = """() => { const echt = window.setTimeout;
  window.setTimeout = (f, ms, ...rest) => echt(f, ms === 90000 ? 2000 : ms, ...rest); }"""


@NUR_CHROMIUM
async def test_pruefen_nach_ablauf_der_wartezeit_meldet_nicht_aktuell(versionen, helfer_dienst):
    # F001 (b): GIVEN das Laden der neuen Version dauert länger als die Wartezeit der Prüfung / WHEN sie abläuft / THEN
    # steht „Gerade nicht prüfbar. …“ da (der Helfer lädt noch), nie „Aktuell“, der Knopf ist frei; wird das Laden
    # danach fertig, wechselt der Block von selbst auf „Aktualisieren“.
    seite, ausliefern = versionen
    await seite.add_init_script(f"({WARTEZEIT_KUERZEN})()")
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await helfer_bereit(seite)
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    ausliefern("Lamm-Lampe")
    helfer_dienst.dateien = {"app.css": 8}
    await expect(seite.locator("#version")).to_have_text(re.compile(r"^Version \S"))
    await seite.evaluate(MITSCHREIBEN)
    await knopf.click()
    await expect(status).to_have_text(V_LAEDT, timeout=3000)
    await expect(knopf).to_be_enabled(timeout=5000)  # die gekürzte Wartezeit ist um
    assert await seite.evaluate(HELFER_STAND) == {"laedt": True, "wartet": False}
    await expect(status).to_have_text(V_FEHLER)
    await expect(knopf).to_have_text(V_PRUEFEN)
    await expect(status).to_have_text(V_DA + "Lamm-Lampe", timeout=20000)
    await expect(knopf).to_have_text(V_LADEN)
    await expect(knopf).to_be_enabled()
    verlauf = await seite.evaluate("window.__verlauf")
    assert V_AKTUELL not in [z[0] for z in verlauf], verlauf


async def test_wartende_version_nach_spaeter_in_den_einstellungen_aktualisieren(versionen, helfer_dienst):
    # AC-10, Test 5: GIVEN „Lamm-Lampe“ wartet, der Hinweis auf dem Plan erschien, und Ida tippte „Später“ / WHEN sie
    # die Einstellungen öffnet / THEN steht dort sofort „Neue Version verfügbar: Lamm-Lampe“ mit „Aktualisieren“ (ohne
    # Prüfung), und der Tipp lädt die neue Version. AC-13: „Später“ ändert daran nichts.
    seite, ausliefern = versionen
    hinweis = seite.locator("#neu")
    ausliefern("Lamm-Lampe")
    await seite.evaluate(NACHSEHEN)
    await expect(hinweis).to_contain_text(V_DA + "Lamm-Lampe", timeout=15000)
    await seite.locator("#neuSpaeter").click()
    await expect(hinweis).to_be_hidden()
    helfer_dienst.anfragen.clear()
    status, knopf = await versionsblock(seite)
    await expect(status).to_have_text(V_DA + "Lamm-Lampe", timeout=2000)
    await expect(knopf).to_have_text(V_LADEN)
    await expect(knopf).to_be_enabled()
    assert helfer_dienst.anfragen == []
    # Auch nach dem Schließen bleibt „Später“ gültig (kein Hinweis), und die Einstellungen bieten sie weiter an.
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()
    await expect(hinweis).to_be_hidden()
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_LADEN)
    async with seite.expect_navigation():
        await knopf.click()
    await neue_version_laeuft(seite, "Lamm-Lampe")
    await expect(hinweis).to_be_hidden()
    # Danach wartet nichts mehr: wieder „Auf Neueres prüfen“.
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    await expect(status).to_have_text("")


async def test_aktualisieren_in_den_einstellungen_sperrt_den_knopf(versionen):
    # AC-11: GIVEN die Einstellungen bieten „Aktualisieren“ / WHEN Ida tippt / THEN ist der Knopf sofort gesperrt, und
    # `uebernehmen` geht genau einmal an den wartenden Helfer, auch bei einem zweiten schnellen Tipp.
    seite, ausliefern = versionen
    ausliefern("Lamm-Lampe")
    await seite.evaluate(NACHSEHEN)
    await warte_bis_wartet(seite)
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_LADEN)
    await expect(status).to_have_text(V_DA + "Lamm-Lampe")
    await seite.evaluate(UEBERNEHMEN_ZAEHLEN)
    await knopf.evaluate("k => { k.click(); k.click(); }")  # zwei Tipps unmittelbar hintereinander
    await expect(knopf).to_be_disabled(timeout=1000)
    await knopf.click(force=True, timeout=1000)  # und ein dritter auf den gesperrten Knopf
    await seite.wait_for_timeout(300)
    assert await seite.evaluate("window.__uebernehmen") == 1
    await expect(status).to_have_text(V_DA + "Lamm-Lampe")  # die Statuszeile bleibt
    await expect(knopf).to_have_text(V_LADEN)


async def test_aktualisieren_bleibt_nach_erneutem_oeffnen_gesperrt(versionen):
    # F002: GIVEN Ida hat „Aktualisieren“ getippt / WHEN sie die Einstellungen schließt und wieder öffnet, bevor die
    # Seite neu lädt / THEN ist der Knopf weiter gesperrt, und `uebernehmen` ging genau einmal an den wartenden Helfer.
    seite, ausliefern = versionen
    ausliefern("Lamm-Lampe")
    await seite.evaluate(NACHSEHEN)
    await warte_bis_wartet(seite)
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_LADEN)
    await seite.evaluate(UEBERNEHMEN_ZAEHLEN)
    await knopf.click()
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()
    status, knopf = await versionsblock(seite)
    await expect(status).to_have_text(V_DA + "Lamm-Lampe")
    await expect(knopf).to_have_text(V_LADEN)
    await expect(knopf).to_be_disabled(timeout=1000)
    await knopf.evaluate("k => k.click()")
    assert await seite.evaluate("window.__uebernehmen") == 1


async def test_offene_einstellungen_ziehen_bei_neuer_version_nach(versionen, helfer_dienst):
    # AC-12: GIVEN die Einstellungen sind offen und es wartet nichts / WHEN währenddessen eine neue Version fertig
    # geladen wird (Nachsehen von außen, ohne Tipp auf den Knopf) / THEN wechseln Statuszeile und Knopf von selbst auf
    # „Neue Version verfügbar: Lamm-Lampe“ und „Aktualisieren“. Bei geschlossenen Einstellungen geschieht nichts.
    # (Dass eine laufende eigene Prüfung nicht überschrieben wird, prüft der Test zu AC-05.)
    seite, ausliefern = versionen
    skript = []
    seite.on("pageerror", lambda f: skript.append(str(f)))
    status, knopf = await versionsblock(seite)
    await expect(knopf).to_have_text(V_PRUEFEN)
    await expect(status).to_have_text("")
    await knopf.evaluate("k => { k.__probe = true; }")
    ausliefern("Lamm-Lampe")
    await seite.evaluate(NACHSEHEN)
    await expect(status).to_have_text(V_DA + "Lamm-Lampe", timeout=15000)
    await expect(knopf).to_have_text(V_LADEN)
    await expect(knopf).to_be_enabled()
    assert await knopf.evaluate("k => k.__probe === true")
    await expect(seite.locator("#neu")).to_be_hidden()  # bei offenem Dialog bleibt der Hinweis auf dem Plan verborgen
    # Geschlossene Einstellungen: Die nächste Version kommt an, ohne Skriptfehler; der Plan zeigt nur seinen Hinweis.
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()
    await expect(seite.locator("#neu")).to_contain_text(V_DA + "Lamm-Lampe")
    ausliefern("Lamm-Leiter")
    await seite.evaluate(NACHSEHEN)
    await expect(seite.locator("#neu")).to_contain_text(V_DA + "Lamm-Leiter", timeout=15000)
    await expect(seite.locator("#dlg")).to_be_hidden()
    assert skript == []
    # Beim nächsten Öffnen steht der neue Stand da, und der Tipp lädt ihn.
    status, knopf = await versionsblock(seite)
    await expect(status).to_have_text(V_DA + "Lamm-Leiter", timeout=2000)
    async with seite.expect_navigation():
        await knopf.click()
    await neue_version_laeuft(seite, "Lamm-Leiter")


# Hält die Anmeldung des Helfers zurück, bis der Test `window.__anmelden()` ruft.
ANMELDUNG_HALTEN = """() => { const sw = navigator.serviceWorker, echt = sw.register.bind(sw);
  const frei = new Promise(los => { window.__anmelden = los; });
  sw.register = (...angaben) => frei.then(() => echt(...angaben)); }"""


async def test_block_erscheint_wenn_der_helfer_sich_nach_dem_oeffnen_anmeldet(versionen):
    # F003 (Spec „Offene Einstellungen ziehen nach“): GIVEN der Helfer ist noch nicht angemeldet und die Einstellungen
    # sind schon offen (ohne Block) / WHEN er sich anmeldet / THEN erscheint der Block von selbst im Ruhezustand.
    seite, _ = versionen
    await seite.add_init_script(f"({ANMELDUNG_HALTEN})()")
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await seite.click("#meBtn")
    await expect(seite.locator("#dlg h2")).to_have_text("Einstellungen")
    await expect(seite.locator("#version")).to_have_text(re.compile(r"^Version \S"))
    await seite.wait_for_timeout(300)
    assert await seite.locator("#versionBlock").count() == 0
    await seite.evaluate("window.__anmelden()")
    await expect(seite.locator("#versionKnopf")).to_have_text(V_PRUEFEN)
    await expect(seite.locator("#versionKnopf")).to_be_enabled()
    await expect(seite.locator("#versionStatus")).to_have_text("")


@NUR_CHROMIUM
@pytest.mark.parametrize("dunkel", [False, True])
async def test_versionsblock_zugaenglich_hell_und_dunkel(versionen, dunkel):
    # AC-14: GIVEN die Einstellungen in den Zuständen Ruhe, „Aktuell“ und „Version wartet“ / WHEN sie auf Handybreite
    # hell und dunkel geprüft werden / THEN hat die Statuszeile `role="status"`, der Knopf ist mindestens 44 px hoch,
    # axe meldet keinen Kontrastverstoß, die Seite rollt nicht seitlich, und im erzeugten HTML steht kein `style="…"`.
    seite, ausliefern = versionen
    await seite.emulate_media(color_scheme="dark" if dunkel else "light")
    status, knopf = await versionsblock(seite)

    async def pruefen(zustand):
        await expect(status).to_have_attribute("role", "status")
        assert (await knopf.bounding_box())["height"] >= 44, zustand
        assert await axe(seite, "color-contrast") == [], zustand
        await kein_seitliches_rollen(seite)
        assert "style=" not in await seite.inner_html("#dlg"), zustand
        # Beide stehen mittig unter der Versionszeile.
        mitten = await seite.evaluate("""() => ['#version', '#versionKnopf'].map(w => { const r = document.querySelector(w).getBoundingClientRect();
          return r.left + r.width / 2; })""")
        assert abs(mitten[0] - mitten[1]) <= 2, (zustand, mitten)
        assert await status.evaluate("s => getComputedStyle(s).textAlign") == "center", zustand

    await expect(knopf).to_have_text(V_PRUEFEN)
    await pruefen("Ruhe")
    await knopf.click()
    await expect(status).to_have_text(V_AKTUELL, timeout=15000)
    await pruefen("Aktuell")
    ausliefern("Lamm-Lampe")
    await knopf.click()
    await expect(status).to_have_text(V_DA + "Lamm-Lampe", timeout=15000)
    await expect(knopf).to_have_text(V_LADEN)
    await pruefen("Version wartet")


# ---- Kalender-Abo: Arten je Person (Issue #22) ---------------------------------------------------------------------

REIHENFOLGE = """ueberschrift => { const d = document.querySelector('#dlg');
  const kopf = [...d.querySelectorAll('*')].find(e => !e.children.length && e.textContent.trim() === ueberschrift);
  const teile = [d.querySelector('#kalHinweis'), d.querySelector('.opts'), kopf, ...d.querySelectorAll('[data-kalender-art]'),
    d.querySelector('[data-kalender-ohne]'), d.querySelector('#kalWahlHinweis'), d.querySelector('#adresse'), d.querySelector('.foot')];
  return teile.every(Boolean) && teile.slice(1).every((e, i) => !!(teile[i].compareDocumentPosition(e) & Node.DOCUMENT_POSITION_FOLLOWING)); }"""


async def kalender_seite(seite, arten=4, punkt="Kalender abonnieren"):
    """Öffnet „Kalender abonnieren“ und wartet, bis Liste und Adresse da sind; gibt die Haken der Arten und den für „ohne Art“."""
    await seite.click("#meBtn")
    await seite.locator("#dlg .menu button", has_text=punkt).click()
    haken, ohne = seite.locator("#dlg [data-kalender-art]"), seite.locator("#dlg [data-kalender-ohne]")
    await expect(haken).to_have_count(arten)
    await expect(ohne).to_have_count(1)
    await expect(seite.locator("#adresse")).to_have_text(re.compile(r"\.ics$"))
    return haken, ohne


async def gesetzt(haken):
    return await haken.evaluate_all("h => h.map(x => x.checked)")


def wahl_von(buehne, person="Ida"):
    """Die gespeicherte Wahl kurz: (Bezeichnungen mit Haken, ohne Art)."""
    wahl = buehne["planer"].kalender_wahl(buehne["nr"], buehne["personen"][person])
    return [a["bezeichnung"] for a in wahl["arten"] if a["zeigen"]], wahl["ohne_art"]


def abweichungen(planer):
    return planer.db.execute("SELECT COUNT(*) FROM kalender_wahl").fetchone()[0]


def art_nr(buehne, bezeichnung):
    return next(a["id"] for a in buehne["planer"].arten(buehne["nr"]) if a["bezeichnung"] == bezeichnung)


def kalender_anfragen(seite, methode):
    """Zählt die Anfragen der Seite an `…/personen/<nr>/kalender` mit dieser Methode."""
    from urllib.parse import urlparse

    gezaehlt = []
    seite.on("request", lambda a: gezaehlt.append(a) if a.method == methode and urlparse(a.url).path.endswith("/kalender") else None)
    return gezaehlt


async def abruf(seite):
    """Holt die Adresse aus dem Feld über HTTP, außerhalb der Seite: (Adresse, Kalendertext)."""
    adresse = await seite.locator("#adresse").inner_text()
    antwort = await seite.request.get(adresse)
    assert antwort.status == 200 and antwort.headers["content-type"].startswith("text/calendar")
    return adresse, (await antwort.body()).decode()


async def test_kalender_liste_zeigt_die_vorgabe_mit_dem_freigegebenen_wortlaut(buehne):
    # AC-22: GIVEN Ida öffnet „Kalender abonnieren“ ohne eigene Wahl / THEN stehen von oben nach unten: der Hinweis, die
    # Überschrift, je Art eine Zeile mit Emoji und Bezeichnung (Programm und Essen mit Haken, Einkauf und Aufgabe ohne),
    # die Zeile „Einträge ohne Art“ ohne Haken, der Hinweis zur Wahl, das Adressfeld.
    seite = await buehne["oeffnen"](DESKTOP)
    geholt = kalender_anfragen(seite, "GET")
    haken, ohne = await kalender_seite(seite)
    await expect(seite.locator("#kalHinweis")).to_have_text(KAL_HINWEIS)
    await expect(seite.locator("#dlg").get_by_text(KAL_LISTE, exact=True)).to_be_visible()
    zeilen = seite.locator("#dlg label.sw")
    await expect(zeilen).to_have_text([re.compile(r"^\s*🎉\s*Programm\s*$"), re.compile(r"^\s*🍽️\s*Essen\s*$"), re.compile(r"^\s*🛒\s*Einkauf\s*$"),
                                       re.compile(r"^\s*📌\s*Aufgabe\s*$"), re.compile(rf"^\s*{KAL_OHNE_ART}\s*$")])
    assert await zeilen.locator("input[type=checkbox]").count() == 5
    assert await gesetzt(haken) == [True, True, False, False]
    assert await haken.evaluate_all("h => h.map(x => x.dataset.kalenderArt)") == [str(a["id"]) for a in buehne["planer"].arten(buehne["nr"])]
    await expect(ohne).not_to_be_checked()
    await expect(seite.locator("#kalWahlHinweis")).to_have_text(KAL_WAHL_HINWEIS)
    await expect(seite.locator("#dlg .hint")).to_have_text([KAL_HINWEIS, KAL_WAHL_HINWEIS])
    assert await seite.evaluate(REIHENFOLGE, KAL_LISTE)
    await expect(seite.locator("#dlg button", has_text="Speichern")).to_have_count(0)
    assert geholt and geholt[0].url.endswith(f"/personen/{buehne['personen']['Ida']}/kalender")
    assert abweichungen(buehne["planer"]) == 0  # Ansehen speichert nichts
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


async def test_kalender_liste_bleibt_bei_jeder_auswahl_stehen(buehne):
    # AC-23: GIVEN die geöffnete Seite / WHEN Ida zwischen „Dieses Event“ und „Alle meine Events“ sowie „Alles“ und
    # „Nur meins“ wechselt / THEN bleiben Überschrift, Zeilen und Haken stehen; der Hinweis oben wechselt wörtlich.
    buehne["planer"].kalender_wahl_setzen(buehne["nr"], buehne["personen"]["Ida"], {"arten": {str(art_nr(buehne, "Einkauf")): True}, "ohne_art": True})
    seite = await buehne["oeffnen"](HANDY)
    haken, ohne = await kalender_seite(seite)
    erwartet = [True, True, True, False]
    assert await gesetzt(haken) == erwartet
    for auswahl, hinweis in (("Alle meine Events", KAL_ALLE_HINWEIS), ("Nur meins", KAL_ALLE_HINWEIS), ("Dieses Event", KAL_HINWEIS),
                             ("Alles", KAL_HINWEIS), ("Alle meine Events", KAL_ALLE_HINWEIS), ("Dieses Event", KAL_HINWEIS)):
        await seite.locator("#dlg .opt", has_text=auswahl).click()
        await expect(seite.locator("#kalHinweis")).to_have_text(hinweis)
        await expect(seite.locator("#dlg").get_by_text(KAL_LISTE, exact=True)).to_be_visible()
        await expect(haken).to_have_count(4)
        assert await gesetzt(haken) == erwartet, auswahl
        await expect(ohne).to_be_checked()
        await expect(seite.locator("#kalWahlHinweis")).to_have_text(KAL_WAHL_HINWEIS)
        assert await seite.evaluate(REIHENFOLGE, KAL_LISTE), auswahl
    # Auch bei „Alle meine Events“ gilt ein Haken für dieses Event.
    await seite.locator("#dlg .opt", has_text="Alle meine Events").click()
    await haken.nth(3).check()
    await warte_bis(lambda: wahl_von(buehne) == (["Programm", "Essen", "Einkauf", "Aufgabe"], True))
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


async def test_kalender_haken_wirkt_sofort_und_die_adresse_bleibt(buehne):
    # AC-24, AC-25, Test 3 des Testplans: GIVEN die geöffnete Seite mit der Adresse A im Feld / WHEN Ida den Haken
    # „Einkauf“ setzt / THEN gibt es keinen Speichern-Knopf, die Seite schickt genau einen `PATCH`, der Abruf von A
    # enthält den Einkauf-Eintrag, und das Feld zeigt weiter A. WHEN sie den Haken wieder entfernt / THEN ist der Abruf
    # von A Byte für Byte derselbe Text wie vorher, und es ist keine Zeile in `kalender_wahl` übrig.
    seite = await buehne["oeffnen"](DESKTOP)
    haken, ohne = await kalender_seite(seite)
    geschickt = kalender_anfragen(seite, "PATCH")
    adresse, vorher = await abruf(seite)
    assert "Großeinkauf" not in vorher and "Spaziergang am See" in vorher
    einkauf = art_nr(buehne, "Einkauf")
    await seite.locator("#dlg label.sw", has_text="Einkauf").click()
    await warte_bis(lambda: wahl_von(buehne) == (["Programm", "Essen", "Einkauf"], False))
    await expect(haken.nth(2)).to_be_checked()
    assert len(geschickt) == 1 and geschickt[0].post_data_json == {"arten": {str(einkauf): True}}
    assert geschickt[0].url.endswith(f"/personen/{buehne['personen']['Ida']}/kalender")
    await expect(seite.locator("#dlg button", has_text="Speichern")).to_have_count(0)
    selbe, nachher = await abruf(seite)
    assert selbe == adresse and "Großeinkauf" in nachher and "Leergut wegbringen" in nachher and "Spaziergang am See" in nachher
    assert buehne["planer"].adressen(buehne["nr"], buehne["personen"]["Ida"])["kalender"] in adresse
    assert await gesetzt(haken) == [True, True, True, False]
    # Karl bekommt davon nichts.
    assert wahl_von(buehne, "Karl") == (["Programm", "Essen"], False)
    # „Einträge ohne Art“ ist ein eigener Wert im selben Weg.
    await ohne.check()
    await warte_bis(lambda: wahl_von(buehne)[1] is True)
    assert len(geschickt) == 2 and geschickt[1].post_data_json == {"ohne_art": True}
    await ohne.uncheck()
    await warte_bis(lambda: wahl_von(buehne)[1] is False)
    # Zurücknehmen
    await haken.nth(2).uncheck()
    await warte_bis(lambda: wahl_von(buehne) == (["Programm", "Essen"], False))
    assert geschickt[-1].post_data_json == {"arten": {str(einkauf): False}} and len(geschickt) == 4
    selbe, zurueck = await abruf(seite)
    assert selbe == adresse and zurueck.encode() == vorher.encode()
    assert abweichungen(buehne["planer"]) == 0
    assert not seite.fehler


async def test_kalender_haken_springt_bei_fehler_zurueck(buehne):
    # AC-26: GIVEN der `PATCH` schlägt fehl / WHEN Ida einen Haken umstellt / THEN springt der Haken auf den alten
    # Zustand zurück und die gespeicherte Wahl ist unverändert.
    seite = await buehne["oeffnen"](DESKTOP)
    versuche = []

    async def scheitern(weg):
        if weg.request.method != "PATCH":
            return await weg.continue_()
        versuche.append(weg.request.post_data_json)
        await weg.fulfill(status=503, content_type="application/json", body='{"fehler": "eingabe", "meldung": "Erfundener Fehler."}')

    await seite.route(re.compile(r"/personen/\d+/kalender$"), scheitern)
    haken, ohne = await kalender_seite(seite)
    await seite.locator("#dlg label.sw", has_text="Einkauf").click()
    await warte_bis(lambda: len(versuche) == 1)
    await expect(haken.nth(2)).not_to_be_checked()
    await seite.locator("#dlg label.sw", has_text="Programm").click()
    await warte_bis(lambda: len(versuche) == 2)
    await expect(haken.nth(0)).to_be_checked()
    await seite.locator("#dlg label.sw", has_text=KAL_OHNE_ART).click()
    await warte_bis(lambda: len(versuche) == 3)
    await expect(ohne).not_to_be_checked()
    assert await gesetzt(haken) == [True, True, False, False]
    assert wahl_von(buehne) == (["Programm", "Essen"], False) and abweichungen(buehne["planer"]) == 0
    assert not [f for f in seite.fehler if "503" not in f]


def kalender_antworten_verzoegern(antworten, sekunden=1.0, scheitert=False):
    """Routing für `…/kalender`: Die Antwort auf den ersten `PATCH` kommt erst nach `sekunden` bei der Seite an
    (auf Wunsch als Fehler, ohne den Dienst zu erreichen); alle weiteren gehen sofort durch."""
    async def weg_nehmen(weg):
        if weg.request.method != "PATCH":
            return await weg.continue_()
        erste = not antworten
        antworten.append(None)
        platz = len(antworten) - 1
        if erste and scheitert:
            await asyncio.sleep(sekunden)
            await weg.fulfill(status=503, content_type="application/json", body='{"fehler": "eingabe", "meldung": "Erfundener Fehler."}')
        else:
            antwort = await weg.fetch()
            if erste:
                await asyncio.sleep(sekunden)
            await weg.fulfill(response=antwort)
        antworten[platz] = weg.request.post_data_json
    return weg_nehmen


async def test_kalender_zwei_haken_schnell_nacheinander_bleiben_beide(buehne):
    # Befund F002 (zu AC-24): GIVEN die Antwort auf den ersten `PATCH` kommt verzögert / WHEN Ida zwei Haken schnell
    # nacheinander setzt / THEN stehen am Ende beide Haken, und beide sind gespeichert.
    seite = await buehne["oeffnen"](DESKTOP)
    antworten = []
    await seite.route(re.compile(r"/personen/\d+/kalender$"), kalender_antworten_verzoegern(antworten))
    haken, ohne = await kalender_seite(seite)
    await seite.locator("#dlg label.sw", has_text="Einkauf").click()
    await seite.locator("#dlg label.sw", has_text="Aufgabe").click()
    assert await gesetzt(haken) == [True, True, True, True]  # sofort, vor jeder Antwort
    einkauf, aufgabe = art_nr(buehne, "Einkauf"), art_nr(buehne, "Aufgabe")
    await warte_bis(lambda: antworten == [{"arten": {str(einkauf): True}}, {"arten": {str(aufgabe): True}}])
    await asyncio.sleep(0.3)  # die Seite hat beide Antworten verarbeitet
    assert await gesetzt(haken) == [True, True, True, True]
    await expect(ohne).not_to_be_checked()
    assert wahl_von(buehne) == (["Programm", "Essen", "Einkauf", "Aufgabe"], False)
    assert not seite.fehler


async def test_kalender_fehler_zwischen_zwei_haken_nimmt_nur_den_einen_zurueck(buehne):
    # Befund F002 mit AC-26: GIVEN der erste `PATCH` scheitert verzögert, der zweite gelingt / WHEN Ida zwei Haken
    # schnell nacheinander setzt / THEN springt nur der erste zurück; der zweite steht und ist gespeichert.
    seite = await buehne["oeffnen"](DESKTOP)
    antworten = []
    await seite.route(re.compile(r"/personen/\d+/kalender$"), kalender_antworten_verzoegern(antworten, scheitert=True))
    haken, ohne = await kalender_seite(seite)
    await seite.locator("#dlg label.sw", has_text="Einkauf").click()
    await seite.locator("#dlg label.sw", has_text="Aufgabe").click()
    await warte_bis(lambda: len(antworten) == 2 and None not in antworten)
    await asyncio.sleep(0.3)
    assert await gesetzt(haken) == [True, True, False, True]
    assert wahl_von(buehne) == (["Programm", "Essen", "Aufgabe"], False) and abweichungen(buehne["planer"]) == 1
    assert not [f for f in seite.fehler if "503" not in f]


async def test_kalender_wahl_bleibt_und_jede_person_hat_ihre(buehne):
    # AC-27: GIVEN Ida hat Einkauf und „Einträge ohne Art“ gesetzt / WHEN die Seite geschlossen und neu geöffnet wird
    # (auch nach Neuladen der App) / THEN stehen die Haken wie gespeichert; Karl sieht auf seinem Gerät seine Vorgabe.
    seite = await buehne["oeffnen"](DESKTOP)
    haken, ohne = await kalender_seite(seite)
    await haken.nth(2).check()
    await warte_bis(lambda: wahl_von(buehne) == (["Programm", "Essen", "Einkauf"], False))
    await ohne.check()
    await warte_bis(lambda: wahl_von(buehne) == (["Programm", "Essen", "Einkauf"], True))
    await seite.locator("#dlg button", has_text="Zurück").click()
    await seite.locator("#dlg .menu button", has_text="Kalender abonnieren").click()
    await expect(haken).to_have_count(4)
    assert await gesetzt(haken) == [True, True, True, False]
    await expect(ohne).to_be_checked()
    await seite.click("#dlg .x")
    await seite.reload()
    await expect(seite.locator("#board .card").first).to_be_visible()
    haken, ohne = await kalender_seite(seite)
    assert await gesetzt(haken) == [True, True, True, False]
    await expect(ohne).to_be_checked()
    karl = await buehne["oeffnen"](HANDY, person="Karl")
    seine, sein_ohne = await kalender_seite(karl)
    assert await gesetzt(seine) == [True, True, False, False]
    await expect(sein_ohne).not_to_be_checked()
    await seine.nth(0).uncheck()
    await warte_bis(lambda: wahl_von(buehne, "Karl") == (["Essen"], False))
    assert wahl_von(buehne) == (["Programm", "Essen", "Einkauf"], True)
    assert not seite.fehler and not karl.fehler


async def test_kalender_ohne_geladene_wahl_bleibt_das_adressfeld(buehne):
    # AC-28: GIVEN der Abruf der Wahl schlägt fehl / WHEN die Seite öffnet / THEN erscheinen weder die Überschrift noch
    # Zeilen noch der Hinweis unter der Liste; Adressfeld und Auswahlreihen arbeiten wie bisher, ohne Skriptfehler.
    seite = await buehne["oeffnen"](DESKTOP)
    versuche = []

    async def scheitern(weg):
        versuche.append(weg.request.method)
        await weg.fulfill(status=503, content_type="application/json", body='{"fehler": "eingabe", "meldung": "Erfundener Fehler."}')

    await seite.route(re.compile(r"/personen/\d+/kalender$"), scheitern)
    skript = []
    seite.on("pageerror", lambda f: skript.append(str(f)))
    await menue(seite, "Kalender abonnieren")
    kalender = buehne["planer"].adressen(buehne["nr"], buehne["personen"]["Ida"])["kalender"]
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/kalender/{kalender}/alles\.ics$"))
    await warte_bis(lambda: "GET" in versuche)  # die Seite hat die Wahl angefragt
    await expect(seite.locator("#kalHinweis")).to_have_text(KAL_HINWEIS)
    await expect(seite.locator("#dlg").get_by_text(KAL_LISTE, exact=True)).to_be_hidden()
    await expect(seite.locator("#dlg [data-kalender-art]:visible")).to_have_count(0)
    await expect(seite.locator("#dlg [data-kalender-ohne]:visible")).to_have_count(0)
    await expect(seite.locator("#dlg label.sw:visible")).to_have_count(0)
    await expect(seite.locator("#kalWahlHinweis")).to_be_hidden()
    await seite.locator("#dlg .opt", has_text="Nur meins").click()
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/kalender/{kalender}/meins\.ics$"))
    alle = buehne["planer"].adressen(buehne["nr"], buehne["personen"]["Ida"])["kalender_alle"]
    await seite.locator("#dlg .opt", has_text="Alle meine Events").click()
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/kalender/{alle}/meins\.ics$"))
    await expect(seite.locator("#kalHinweis")).to_have_text(KAL_ALLE_HINWEIS)
    await expect(seite.locator("#kopieren")).to_be_enabled()
    await seite.locator("#dlg button", has_text="Zurück").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Einstellungen")
    assert skript == [] and not [f for f in seite.fehler if "503" not in f]


@pytest.mark.parametrize("groesse", [HANDY, DESKTOP])
@pytest.mark.parametrize("dunkel", [False, True])
async def test_kalender_liste_zugaenglich_ohne_style_hell_und_dunkel(buehne, groesse, dunkel):
    # AC-29: GIVEN die Seite auf Handybreite und Desktop, hell und dunkel / THEN hat jeder Haken einen zugänglichen
    # Namen (Bezeichnung der Art bzw. „Einträge ohne Art“, über sein <label>), axe meldet keinen Kontrastverstoß, die
    # Seite rollt nicht seitlich, und im erzeugten HTML steht kein `style="…"`.
    seite = await buehne["oeffnen"](groesse, dunkel=dunkel)
    haken, ohne = await kalender_seite(seite)
    for name in ("Programm", "Essen", "Einkauf", "Aufgabe", KAL_OHNE_ART):
        await expect(seite.locator("#dlg").get_by_role("checkbox", name=name)).to_have_count(1)
    namen_der_haken = await seite.locator("#dlg label.sw input[type=checkbox]").evaluate_all(
        "h => h.map(x => x.labels.length === 1 && x.closest('label') === x.labels[0] ? x.labels[0].innerText.trim() : null)")
    assert len(namen_der_haken) == 5 and all(namen_der_haken)
    assert all(n.endswith(art) for n, art in zip(namen_der_haken, ("Programm", "Essen", "Einkauf", "Aufgabe"))) and namen_der_haken[4] == KAL_OHNE_ART
    await expect(seite.locator("#kalWahlHinweis")).to_be_visible()
    assert await axe(seite, "color-contrast") == []
    await kein_seitliches_rollen(seite)
    assert "style=" not in await seite.inner_html("#dlg")
    # Mit der Tastatur: Leertaste auf dem Haken stellt ihn um.
    await haken.nth(3).focus()
    await seite.keyboard.press("Space")
    await warte_bis(lambda: wahl_von(buehne) == (["Programm", "Essen", "Aufgabe"], False))
    assert await axe(seite, "color-contrast") == []
    assert not seite.fehler


async def test_arten_schalter_heisst_vorgabe_fuer_alle_und_bleibt_die_vorgabe(buehne):
    # AC-30: GIVEN die Verwaltungsseite „Arten“ / THEN heißt der Schalter je Art „Im Kalender zeigen (Vorgabe für
    # alle)“; das Umstellen wirkt weiter als Vorgabe des Events (und damit für alle ohne eigene Wahl).
    nr, planer = buehne["nr"], buehne["planer"]
    planer.kalender_wahl_setzen(nr, buehne["personen"]["Karl"], {"arten": {str(art_nr(buehne, "Einkauf")): False, str(art_nr(buehne, "Essen")): False}})
    seite = await buehne["oeffnen"](DESKTOP)
    await menue(seite, "Arten")
    await expect(seite.locator("#dlg .sw span")).to_have_text(["Im Kalender zeigen (Vorgabe für alle)"] * 4)
    await seite.locator("#dlg .sw").nth(2).click()
    await warte_bis(lambda: planer.arten(nr)[2]["im_kalender"] is True)
    assert wahl_von(buehne) == (["Programm", "Essen", "Einkauf"], False)
    # Karl hat Essen selbst ausgeschaltet (eigene Zeile); sein „Einkauf aus“ war die Vorgabe und folgt ihr deshalb weiter.
    assert wahl_von(buehne, "Karl") == (["Programm", "Einkauf"], False)
    await seite.locator("#dlg button", has_text="Zurück").click()
    await seite.locator("#dlg .menu button", has_text="Kalender abonnieren").click()
    haken = seite.locator("#dlg [data-kalender-art]")
    await expect(haken).to_have_count(4)
    assert await gesetzt(haken) == [True, True, True, False]
    assert not seite.fehler


async def test_kalender_seite_in_einem_event_ohne_arten(haus):
    # AC-34: GIVEN ein Event, in dem alle Arten gelöscht sind / WHEN die Seite geöffnet wird / THEN ist die Liste der
    # Arten leer, die Zeile „Einträge ohne Art“ steht trotzdem da und lässt sich setzen, und das Abo enthält dann genau
    # die Einträge ohne Art.
    planer = haus["planer"]
    event = haus["neu"]("2026-12-24", "2026-12-26", titel="Gartenfest")
    nr = event["id"]
    ida = planer.personen(nr)[0]["id"]
    planer.eintrag_anlegen(nr, {"titel": "Lampions aufhängen", "tag": "2026-12-24", "art": planer.arten(nr)[0]["id"]})
    planer.eintrag_anlegen(nr, {"titel": "Stühle stellen", "tag": "2026-12-25"})
    for art in planer.arten(nr):
        planer.art_loeschen(nr, art["id"])
    seite = await haus["oeffnen"](event)
    haken, ohne = await kalender_seite(seite, arten=0)
    await expect(seite.locator("#dlg").get_by_text(KAL_LISTE, exact=True)).to_be_visible()
    await expect(seite.locator("#dlg label.sw")).to_have_text([KAL_OHNE_ART])
    await expect(ohne).not_to_be_checked()
    adresse, vorher = await abruf(seite)
    assert "BEGIN:VEVENT" not in vorher
    await ohne.check()
    await warte_bis(lambda: planer.kalender_wahl(nr, ida) == {"arten": [], "ohne_art": True})
    selbe, nachher = await abruf(seite)
    assert selbe == adresse and re.findall(r"SUMMARY:(.*)\r", nachher) == ["Lampions aufhängen", "Stühle stellen"]
    assert not seite.fehler


async def test_kalender_seite_auf_englisch(buehne):
    # AC-35: GIVEN Karl hat Englisch als Sprache / WHEN er die Seite öffnet / THEN stehen alle Texte der Seite auf
    # Englisch nach dem freigegebenen Wortlaut; die Bezeichnungen der Arten bleiben, wie sie im Event heißen.
    buehne["planer"].person_aendern(buehne["nr"], buehne["personen"]["Karl"], {"sprache": "en"})
    seite = await buehne["oeffnen"](DESKTOP, person="Karl")
    haken, ohne = await kalender_seite(seite, punkt="Subscribe to calendar")
    await expect(seite.locator("#dlg h2")).to_have_text("Subscribe to calendar")
    await expect(seite.locator("#kalHinweis")).to_have_text(
        "The calendar keeps itself up to date; depending on your calendar app, a change can take a few hours to show up.")
    await expect(seite.locator("#dlg").get_by_text("From this event in my calendar", exact=True)).to_be_visible()
    await expect(seite.locator("#dlg label.sw")).to_have_text([re.compile("Programm"), re.compile("Essen"), re.compile("Einkauf"),
                                                              re.compile("Aufgabe"), "Entries without a type"])
    await expect(seite.locator("#kalWahlHinweis")).to_have_text(
        "This choice is only for you. Your address stays the same; your calendar app picks up the change at its next sync. "
        "From “As soon as possible” only entries with a deadline appear.")
    await seite.locator("#dlg .opt", has_text="All my events").click()
    await expect(seite.locator("#kalHinweis")).to_have_text(
        "Shows every event you are part of; new ones are added automatically. You choose which types appear in each event yourself.")
    await seite.get_by_role("checkbox", name="Entries without a type").check()
    await warte_bis(lambda: wahl_von(buehne, "Karl") == (["Programm", "Essen"], True))
    assert wahl_von(buehne) == (["Programm", "Essen"], False)
    assert not seite.fehler


# ---- Änderungsnotizen im Hinweis (Issue #24) ------------------------------------------------------------------------
# Der Hinweis „Neue Version verfügbar“ sagt, was neu ist: Die Notizen stehen im Textkatalog (`app.notiz.<n>.satz`,
# `.punkt.<k>`), die App liest sie aus dem Vorrat der wartenden Version. Die Test-Notizen sind erfunden und zählen
# von der höchsten echten Nummer `h` an weiter (`h+1`, `h+2`, …), damit die Tests spätere echte Notizen überstehen.

N_MEHR, N_WENIGER = "Mehr erfahren", "Weniger"
N_STANDARD = "Kleine Fehlerbehebungen und Verbesserungen."
# Erfundene Notizen: (Deutsch, Englisch), je (Satz, [Punkte]). Die erste ist die aus AC-05.
PROBE_NOTIZEN = [
    (("Der Kalender zeigt jetzt die Feiertage.",
      ["Feiertage stehen als eigene Zeile über den Einträgen des Tages.", "In den Einstellungen wählst du, für welches Land sie gelten."]),
     ("The calendar now shows public holidays.",
      ["Public holidays appear as a separate line above the day's entries.", "In the settings you choose which country they apply to."])),
    (("Einträge lassen sich jetzt auf einen anderen Tag kopieren.",
      ["Halte eine Karte gedrückt und wähle „Kopieren“ aus dem Menü.", "Unterpunkte und Zuständige wandern mit auf den neuen Tag."]),
     ("Entries can now be copied to another day.",
      ["Press and hold a card and choose “Copy” from the menu.", "Subtasks and the people in charge move along to the new day."])),
    (("Die Einkaufsliste sortiert sich jetzt nach den Abteilungen im Laden.",
      ["Obst und Gemüse stehen oben, Getränke und Vorräte weiter unten.", "Die Reihenfolge stellst du einmal ein, sie gilt dann für alle."]),
     ("The shopping list is now sorted by the aisles of the shop.",
      ["Fruit and vegetables come first, drinks and supplies further down.", "You set the order once and it then applies to everyone."])),
    (("Erinnerungen kommen jetzt auch am Vorabend eines Eintrags.",
      ["Wähle beim Eintrag „Am Abend davor“, dann meldet sich Paula um 19 Uhr.", "Die Mitteilung nennt den Tag, die Uhrzeit und wer zuständig ist."]),
     ("Reminders now also arrive the evening before an entry.",
      ["Choose “The evening before” on the entry and Paula reminds you at 7 pm.", "The notification names the day, the time and who is in charge."])),
    (("An jeden Eintrag lässt sich jetzt ein Foto hängen.",
      ["Tippe im Eintrag auf die Kamera und wähle ein Bild vom Gerät aus.", "Alle Beteiligten sehen das Foto, sobald der Eintrag gespeichert ist."]),
     ("You can now attach a photo to every entry.",
      ["Tap the camera in the entry and pick a picture from your device.", "Everyone involved sees the photo as soon as the entry is saved."])),
    (("Der Plan lässt sich jetzt als Blatt zum Ausdrucken öffnen.",
      ["Unter „Teilen“ steht der neue Punkt „Drucken“ für den ganzen Zeitraum.", "Jeder Tag beginnt auf einer eigenen Seite, Erledigtes ist abgehakt."]),
     ("The plan can now be opened as a sheet for printing.",
      ["Under “Share” there is the new item “Print” for the whole period.", "Each day starts on its own page, finished things are ticked off."])),
]
# Wie FRAGE_HELFER, mit wählbarer Nachrichtenart.
FRAGE_HELFER_ART = """async ([wer, typ]) => { const r = await navigator.serviceWorker.getRegistration();
  const w = wer === 'wartet' ? r && r.waiting : navigator.serviceWorker.controller;
  if (!w) return null;
  return await new Promise(fertig => { const k = new MessageChannel(); k.port1.onmessage = m => fertig(m.data);
    setTimeout(() => fertig('keine Antwort'), 3000); w.postMessage({ typ }, [k.port2]); }); }"""
# Was der Hinweis gerade zeigt (nur Sichtbares): Titel, Satz, Kurzliste, Zeile „und N weitere“, Knopf, Gruppen
# (je Liste in den Einzelheiten: der Text direkt darüber, ihre Punkte, die Schriftstärke des Textes darüber).
LAGE_NEU = """() => { const q = s => document.querySelector(s), da = e => !!e && e.getClientRects().length > 0;
  const text = e => e.textContent.replace(/\\s+/g, ' ').trim();
  const ohneListe = e => { const k = e.cloneNode(true); k.querySelectorAll('ul, ol').forEach(l => l.remove()); return text(k); };
  const kopf = l => { let k = l.previousElementSibling; if (!k) return [null, 0];
    while (k.children.length === 1 && text(k.firstElementChild) === text(k)) k = k.firstElementChild;
    return [text(k), Number(getComputedStyle(k).fontWeight)]; };
  const kurz = q('#neuKurz'), mehr = q('#neuMehr'), knopf = q('#neuMehrKnopf');
  return { titel: da(q('#neuTitel')) ? text(q('#neuTitel')) : null, satz: da(q('#neuSatz')) ? text(q('#neuSatz')) : null,
    kurz: da(kurz) ? [...kurz.querySelectorAll('li')].map(text) : null, rest: da(kurz) ? ohneListe(kurz) : null,
    knopf: da(knopf) ? [text(knopf), knopf.getAttribute('aria-expanded')] : null,
    gruppen: da(mehr) ? [...mehr.querySelectorAll('ul, ol')].map(l => [kopf(l)[0], [...l.querySelectorAll('li')].map(text), kopf(l)[1]]) : null }; }"""
# Maße des aufgeklappten Hinweises; rollt die Einzelheiten dabei ans Ende.
MASSE_NEU = """() => { const r = s => document.querySelector(s).getBoundingClientRect(), m = document.querySelector('#neuMehr');
  m.scrollTop = m.scrollHeight;
  const letzter = [...m.querySelectorAll('li')].pop().getBoundingClientRect(), mr = m.getBoundingClientRect();
  const knoepfe = ['#neuMehrKnopf', '#neuSpaeter', '#neuLaden'].map(s => { const e = document.querySelector(s), b = e.getBoundingClientRect();
    const treffer = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
    return { wer: s, oben: b.top, unten: b.bottom, trifft: !!treffer && e.contains(treffer) }; });
  return { kopf: r('header.top').bottom, oben: r('#neu').top, unten: r('#neu').bottom, fenster: innerHeight,
    hoehe: [m.scrollHeight, m.clientHeight], gerollt: m.scrollTop, letzter: [letzter.top, letzter.bottom], mehr: [mr.top, mr.bottom], knoepfe }; }"""


def n_mehrere(m, sprache="de"):
    return f"{m} Aktualisierungen auf einmal:" if sprache == "de" else f"{m} updates at once:"


def n_rest(n, sprache="de"):
    return f"und {n} weitere, unter „Mehr erfahren“" if sprache == "de" else f"and {n} more, under “More info”"


def hoechste_notiz():
    """Die höchste Notiznummer im deutschen Katalog, wie er gerade ist; ohne Notiz 0."""
    from paula import texte
    return max((int(m.group(1)) for m in (re.match(r"app\.notiz\.(\d+)\.satz$", s) for s in texte.KATALOGE["de"]) if m), default=0)


def probe_notizen(h, anzahl):
    """Die ersten `anzahl` erfundenen Notizen mit den Nummern `h+1` bis `h+anzahl`, in der Form für `ausliefern`."""
    return {h + 1 + i: {"de": PROBE_NOTIZEN[i][0], "en": PROBE_NOTIZEN[i][1]} for i in range(anzahl)}


def saetze(notizen, sprache="de"):
    """Die Sätze, neueste zuerst."""
    return [notizen[n][sprache][0] for n in sorted(notizen, reverse=True)]


def gruppen(notizen, sprache="de"):
    """Je Notiz [Satz, Punkte], neueste zuerst."""
    return [[notizen[n][sprache][0], list(notizen[n][sprache][1])] for n in sorted(notizen, reverse=True)]


@pytest.fixture
def ohne_notizen(monkeypatch):
    """Die laufende App hat keine Notiz im Katalog („von“ gilt als 0). Muss im Test vor `versionen` stehen."""
    from paula import texte
    for katalog in texte.KATALOGE.values():
        for schluessel in [s for s in katalog if s.startswith("app.notiz.")]:
            monkeypatch.delitem(katalog, schluessel)


async def version_wartet(seite, ausliefern, wort, notizen=None, da="Neue Version verfügbar: ", **angaben):
    """Liefert eine Version aus, lässt die Seite nachsehen und wartet, bis der Hinweis sie nennt."""
    ausliefern(wort, notizen=notizen, **angaben)
    await seite.evaluate(NACHSEHEN)
    hinweis = seite.locator("#neu")
    await expect(hinweis).to_be_visible(timeout=15000)
    await expect(hinweis).to_contain_text(da + wort, timeout=15000)
    return hinweis


async def test_helfer_antwortet_mit_kennung_und_weiter_mit_dem_wort(versionen):
    # AC-04: GIVEN die App läuft mit einem Helfer / WHEN die Seite ihm `{typ: 'kennung'}` und `{typ: 'version'}`
    # schickt / THEN antwortet er auf `kennung` mit dem Stand der App und auf `version` weiter mit dem Versionswort als
    # Zeichenkette (ältere Apps lesen die Antwort mit String(…)). Dasselbe gilt für eine wartende Version.
    from paula import dienst
    seite, ausliefern = versionen
    stand, wort = dienst.STAND_DER_APP, dienst.VERSION.split(" · ")[0]
    assert await seite.evaluate(FRAGE_HELFER_ART, ["laeuft", "kennung"]) == stand
    assert await seite.evaluate(FRAGE_HELFER_ART, ["laeuft", "version"]) == wort
    ausliefern("Lamm-Lampe")
    await seite.evaluate(NACHSEHEN)
    await warte_bis_wartet(seite)
    assert await seite.evaluate(FRAGE_HELFER_ART, ["wartet", "kennung"]) == "probe-Lamm-Lampe"
    antwort = await seite.evaluate(FRAGE_HELFER_ART, ["wartet", "version"])
    assert antwort == "Lamm-Lampe" and isinstance(antwort, str)
    # Der Vorrat der wartenden Version heißt nach ihrer Kennung; dort liest die App die Notizen.
    assert await seite.evaluate("caches.has('paula-probe-Lamm-Lampe')")


async def test_hinweis_zeigt_den_satz_der_wartenden_version(versionen):
    # AC-05, Test 1: GIVEN die laufende App kennt Notiz h, und „Lamm-Lampe“ mit der Notiz h+1 ist ausgeliefert / WHEN
    # der Hinweis erscheint / THEN zeigt er die Überschrift, genau den Satz der Notiz h+1 (aus dem Vorrat der
    # wartenden Version, nicht aus den laufenden Texten), „Mehr erfahren“ zugeklappt, keine Punkte, „Später“ und
    # „Aktualisieren“; der Tipp auf „Aktualisieren“ lädt die neue Version wie bisher.
    from paula import texte
    seite, ausliefern = versionen
    h = hoechste_notiz()
    alter_satz = texte.KATALOGE["de"].get(f"app.notiz.{h}.satz")
    notizen = probe_notizen(h, 1)
    (satz, punkte), = (notizen[h + 1]["de"],)
    hinweis = await version_wartet(seite, ausliefern, "Lamm-Lampe", notizen)
    await expect(seite.locator("#neuTitel")).to_have_text("Neue Version verfügbar: Lamm-Lampe")
    await expect(seite.locator("#neuSatz")).to_have_text(satz)
    knopf = seite.locator("#neuMehrKnopf")
    await expect(knopf).to_have_text(N_MEHR)
    await expect(knopf).to_have_attribute("aria-expanded", "false")
    await expect(hinweis.locator("button")).to_have_text([N_MEHR, "Später", "Aktualisieren"])
    await expect(seite.locator("#neuMehr")).to_be_hidden()
    lage = await seite.evaluate(LAGE_NEU)
    assert lage == {"titel": "Neue Version verfügbar: Lamm-Lampe", "satz": satz, "kurz": None, "rest": None,
                    "knopf": [N_MEHR, "false"], "gruppen": None}, lage
    sichtbar = await hinweis.inner_text()
    assert sichtbar.count(satz) == 1 and not [p for p in punkte if p in sichtbar], sichtbar
    assert not alter_satz or alter_satz not in sichtbar, sichtbar
    assert await seite.locator("#neuTitel").evaluate("e => Number(getComputedStyle(e).fontWeight)") >= 600
    # Die laufende App selbst kennt die Notiz nicht: Ihre Texte (aus ihrem eigenen Vorrat) enthalten den Satz nicht.
    assert f"app.notiz.{h + 1}.satz" not in await seite.evaluate("fetch('/api/texte/de').then(a => a.json())")
    async with seite.expect_navigation():
        await seite.locator("#neuLaden").click()
    await neue_version_laeuft(seite, "Lamm-Lampe")
    await expect(hinweis).to_be_hidden()


@pytest.fixture
def nur_bis_notiz_11(monkeypatch):
    """Die laufende App kennt die Notizen 1 bis 11; gibt die echte Notiz 12 zurück. Muss im Test vor `versionen` stehen."""
    from paula import texte
    zwoelf = {}
    for sprache, katalog in texte.KATALOGE.items():
        for schluessel in [s for s in katalog if (n := re.match(r"app\.notiz\.(\d+)\.", s)) and int(n.group(1)) >= 12]:
            if schluessel.startswith("app.notiz.12."):
                zwoelf.setdefault(sprache, {})[schluessel.removeprefix("app.notiz.12.")] = katalog[schluessel]
            monkeypatch.delitem(katalog, schluessel)
    return {sprache: (n["satz"], [n[k] for k in sorted(n) if k.startswith("punkt.")]) for sprache, n in zwoelf.items()}


@pytest.mark.parametrize("sprache", ["de", "en"])
async def test_hinweis_zeigt_notiz_12(nur_bis_notiz_11, versionen, planer, sprache):
    # AC-11 (Issue #59): GIVEN die laufende App kennt Notiz 11 / WHEN die Version mit Notiz 12 wartet / THEN zeigt der
    # Hinweis deren Satz und nach „Mehr erfahren“ beide Punkte, in der Sprache der Person.
    satz, punkte = {
        "de": ("Ein Event auf dem Startbildschirm trägt jetzt seinen eigenen Namen.",
               ["Jedes Symbol öffnet genau sein Event; mehrere Events liegen nebeneinander.",
                "Ein Symbol „Paula“, das schon da ist, bleibt. Für den neuen Namen lege das Event neu ab."]),
        "en": ("An event on the home screen now carries its own name.",
               ["Each icon opens exactly its event; several events sit side by side.",
                "A “Paula” icon that is already there stays. For the new name, add the event again."]),
    }[sprache]
    assert nur_bis_notiz_11, "Notiz 12 steht nicht im Katalog"
    seite, ausliefern = versionen
    if sprache == "en":
        nr = planer.event_zu_schluessel(seite.url.rstrip("/").rsplit("/", 1)[1])
        ida = next(p["id"] for p in planer.personen(nr) if p["name"] == "Ida")
        planer.person_aendern(nr, ida, {"sprache": "en"})
        await seite.reload()
        await expect(seite.locator("html")).to_have_attribute("lang", "en")
        await helfer_bereit(seite)
    await version_wartet(seite, ausliefern, "Lamm-Lampe", {12: nur_bis_notiz_11}, da={"de": "Neue Version verfügbar: ", "en": "New version available: "}[sprache])
    await expect(seite.locator("#neuSatz")).to_have_text(satz)
    await seite.locator("#neuMehrKnopf").click()
    await expect(seite.locator("#neuMehr li")).to_have_text(punkte)


async def test_mehr_erfahren_klappt_die_punkte_im_hinweis_auf_und_zu(versionen):
    # AC-06, Test 2: GIVEN der Hinweis mit einer Notiz / WHEN Ida „Mehr erfahren“ tippt / THEN steht der Knopf auf
    # aria-expanded="true" mit „Weniger“, die zwei Punkte stehen als Liste unter dem Satz (der Satz bleibt, nicht
    # doppelt), der Fokus bleibt auf dem Knopf; „Weniger“ stellt den Anfangszustand wieder her.
    seite, ausliefern = versionen
    h = hoechste_notiz()
    notizen = probe_notizen(h, 1)
    satz, punkte = notizen[h + 1]["de"]
    hinweis = await version_wartet(seite, ausliefern, "Lamm-Lampe", notizen)
    knopf, mehr = seite.locator("#neuMehrKnopf"), seite.locator("#neuMehr")
    anfang = {"titel": "Neue Version verfügbar: Lamm-Lampe", "satz": satz, "kurz": None, "rest": None,
              "knopf": [N_MEHR, "false"], "gruppen": None}
    await expect(knopf).to_have_text(N_MEHR)
    assert await seite.evaluate(LAGE_NEU) == anfang
    assert await knopf.evaluate("k => k.tagName + ' ' + k.type + ' ' + k.getAttribute('aria-controls')") == "BUTTON button neuMehr"
    # Mit der Tastatur: Der Fokus liegt auf dem Knopf und bleibt dort.
    await knopf.focus()
    await seite.keyboard.press("Enter")
    await expect(knopf).to_have_attribute("aria-expanded", "true")
    await expect(knopf).to_have_text(N_WENIGER)
    await expect(mehr).to_be_visible()
    await expect(mehr.locator("li")).to_have_text(punkte)
    await expect(seite.locator("#neuSatz")).to_have_text(satz)
    lage = await seite.evaluate(LAGE_NEU)
    assert lage["gruppen"] is not None and [g[1] for g in lage["gruppen"]] == [punkte] and lage["kurz"] is None, lage
    assert (await hinweis.inner_text()).count(satz) == 1
    oben, unten = await seite.locator("#neuSatz").bounding_box(), await mehr.bounding_box()
    assert unten["y"] >= oben["y"] + oben["height"] - 1, (oben, unten)
    assert await seite.evaluate("document.activeElement.id") == "neuMehrKnopf"
    await expect(hinweis.locator("button")).to_have_text([N_WENIGER, "Später", "Aktualisieren"])
    await seite.keyboard.press("Enter")
    await expect(knopf).to_have_attribute("aria-expanded", "false")
    await expect(mehr).to_be_hidden()
    assert await seite.evaluate(LAGE_NEU) == anfang
    assert await seite.evaluate("document.activeElement.id") == "neuMehrKnopf"
    # Mit dem Finger ebenso, auf und wieder zu.
    await knopf.click()
    await expect(knopf).to_have_text(N_WENIGER)
    await expect(mehr.locator("li")).to_have_text(punkte)
    await knopf.click()
    await expect(knopf).to_have_text(N_MEHR)
    assert await seite.evaluate(LAGE_NEU) == anfang


async def test_mehrere_notizen_werden_zusammengefasst_neueste_zuerst(versionen):
    # AC-07, Test 3: GIVEN die wartende Version bringt die Notizen h+1 bis h+3 / WHEN der Hinweis erscheint / THEN
    # lautet die Zeile „3 Aktualisierungen auf einmal:“, darunter die drei Sätze, neueste zuerst, ohne „und … weitere“;
    # aufgeklappt stehen statt der Satzliste drei Gruppen: Satz in fett, darunter seine Punkte; kein Satz doppelt.
    seite, ausliefern = versionen
    notizen = probe_notizen(hoechste_notiz(), 3)
    hinweis = await version_wartet(seite, ausliefern, "Lamm-Lampe", notizen)
    knopf = seite.locator("#neuMehrKnopf")
    await expect(seite.locator("#neuSatz")).to_have_text(n_mehrere(3))
    await expect(seite.locator("#neuKurz li")).to_have_text(saetze(notizen))
    lage = await seite.evaluate(LAGE_NEU)
    assert lage == {"titel": "Neue Version verfügbar: Lamm-Lampe", "satz": n_mehrere(3), "kurz": saetze(notizen), "rest": "",
                    "knopf": [N_MEHR, "false"], "gruppen": None}, lage
    assert "weitere" not in await hinweis.inner_text()
    await knopf.click()
    await expect(knopf).to_have_attribute("aria-expanded", "true")
    await expect(knopf).to_have_text(N_WENIGER)
    await expect(seite.locator("#neuKurz")).to_be_hidden()
    await expect(seite.locator("#neuSatz")).to_have_text(n_mehrere(3))
    lage = await seite.evaluate(LAGE_NEU)
    assert lage["kurz"] is None and [g[:2] for g in lage["gruppen"]] == gruppen(notizen), lage
    assert all(g[2] >= 600 for g in lage["gruppen"]), lage  # der Satz über jeder Gruppe ist fett
    sichtbar = await hinweis.inner_text()
    assert [sichtbar.count(s) for s in saetze(notizen)] == [1, 1, 1] and sichtbar.count(n_mehrere(3)) == 1, sichtbar
    # „Weniger“ zeigt wieder die Satzliste.
    await knopf.click()
    await expect(seite.locator("#neuKurz li")).to_have_text(saetze(notizen))
    await expect(seite.locator("#neuMehr")).to_be_hidden()


@NUR_CHROMIUM
async def test_mehr_als_vier_notizen_zeigen_den_rest_unter_mehr_erfahren(versionen):
    # AC-08: GIVEN fünf neue Notizen / WHEN der Hinweis erscheint / THEN „5 Aktualisierungen auf einmal:“, genau vier
    # Sätze (h+5 bis h+2) und „und 1 weitere, unter „Mehr erfahren““; bei sechs „6 …“ und „und 2 weitere, …“;
    # aufgeklappt stehen alle Gruppen, und die Zeile „und … weitere“ ist weg.
    seite, ausliefern = versionen
    h = hoechste_notiz()
    knopf = seite.locator("#neuMehrKnopf")
    for wort, anzahl in (("Lamm-Lampe", 5), ("Lamm-Leiter", 6)):
        notizen = probe_notizen(h, anzahl)
        hinweis = await version_wartet(seite, ausliefern, wort, notizen)
        await expect(seite.locator("#neuSatz")).to_have_text(n_mehrere(anzahl))
        await expect(seite.locator("#neuKurz li")).to_have_text(saetze(notizen)[:4])
        lage = await seite.evaluate(LAGE_NEU)
        assert lage["rest"] == n_rest(anzahl - 4) and lage["knopf"] == [N_MEHR, "false"] and lage["gruppen"] is None, lage
        # Die Zeile steht unter den vier Sätzen.
        sichtbar = await hinweis.inner_text()
        assert sichtbar.index(saetze(notizen)[3]) < sichtbar.index(n_rest(anzahl - 4)), sichtbar
        assert saetze(notizen)[4] not in sichtbar, sichtbar
        await knopf.click()
        await expect(knopf).to_have_text(N_WENIGER)
        lage = await seite.evaluate(LAGE_NEU)
        assert lage["kurz"] is None and [g[:2] for g in lage["gruppen"]] == gruppen(notizen), lage
        assert "weitere" not in await hinweis.inner_text()
        await knopf.click()
        await expect(knopf).to_have_text(N_MEHR)


async def test_hinweis_ohne_neue_notiz_oder_mit_altem_helfer_zeigt_den_standardsatz(versionen):
    # AC-09, Test 4: GIVEN (a) die wartende Version hat keine neuere Notiz als die laufende, oder (b) sie ist ein
    # Helfer, der nicht auf `kennung` antwortet (mit neuer Notiz im Katalog) / WHEN der Hinweis erscheint / THEN steht
    # dort „Kleine Fehlerbehebungen und Verbesserungen.“, ohne „Mehr erfahren“, mit genau „Später“ und „Aktualisieren“.
    seite, ausliefern = versionen
    h = hoechste_notiz()

    async def standard(wort):
        await expect(seite.locator("#neuTitel")).to_have_text("Neue Version verfügbar: " + wort)
        await expect(seite.locator("#neuSatz")).to_have_text(N_STANDARD)
        await expect(seite.locator("#neuMehrKnopf")).to_be_hidden()
        await expect(seite.locator("#neu button")).to_have_text(["Später", "Aktualisieren"])
        lage = await seite.evaluate(LAGE_NEU)
        assert lage == {"titel": "Neue Version verfügbar: " + wort, "satz": N_STANDARD, "kurz": None, "rest": None,
                        "knopf": None, "gruppen": None}, lage
        assert N_MEHR not in await seite.locator("#neu").inner_text()

    # (a) ohne neue Notiz
    await version_wartet(seite, ausliefern, "Lamm-Lampe")
    await standard("Lamm-Lampe")
    # (b) alter Helfer: Die Notiz liegt in seinem Vorrat, aber er nennt seine Kennung nicht.
    notizen = probe_notizen(h, 1)
    await version_wartet(seite, ausliefern, "Lamm-Leiter", notizen, ohne_kennung=True)
    assert await seite.evaluate(FRAGE_HELFER_ART, ["wartet", "kennung"]) == "keine Antwort"
    assert await seite.evaluate(FRAGE_HELFER_ART, ["wartet", "version"]) == "Lamm-Leiter"
    im_vorrat = await seite.evaluate("caches.open('paula-probe-Lamm-Leiter').then(v => v.match('/api/texte/de')).then(a => a.json())")
    assert im_vorrat[f"app.notiz.{h + 1}.satz"] == notizen[h + 1]["de"][0]
    await standard("Lamm-Leiter")
    # Auch nach dem Neuladen der Seite (die Notizen werden neu gelesen) bleibt es beim Standardsatz.
    await seite.reload()
    await expect(seite.locator("#neu")).to_be_visible(timeout=15000)
    await standard("Lamm-Leiter")


async def test_hinweis_bei_unlesbarem_vorrat_zeigt_den_standardsatz(versionen):
    # AC-10: GIVEN die wartende Version bringt eine neue Notiz, aber ihr Vorrat hat `/api/texte/de` nicht mehr / WHEN
    # die Seite neu geladen wird und der Hinweis wieder erscheint / THEN steht dort der Standardsatz ohne „Mehr
    # erfahren“, ohne Skriptfehler, und „Aktualisieren“ lädt die neue Version trotzdem.
    seite, ausliefern = versionen
    h = hoechste_notiz()
    notizen = probe_notizen(h, 1)
    hinweis = await version_wartet(seite, ausliefern, "Lamm-Lampe", notizen)
    await expect(seite.locator("#neuSatz")).to_have_text(notizen[h + 1]["de"][0])  # Gegenprobe: lesbar zeigt er die Notiz
    assert await seite.evaluate("caches.open('paula-probe-Lamm-Lampe').then(v => v.delete('/api/texte/de'))") is True
    skript = []
    seite.on("pageerror", lambda f: skript.append(str(f)))
    await seite.reload()
    await expect(hinweis).to_be_visible(timeout=15000)
    await expect(seite.locator("#neuTitel")).to_have_text("Neue Version verfügbar: Lamm-Lampe")
    await expect(seite.locator("#neuSatz")).to_have_text(N_STANDARD)
    await expect(seite.locator("#neuMehrKnopf")).to_be_hidden()
    await expect(hinweis.locator("button")).to_have_text(["Später", "Aktualisieren"])
    # Das Lesen hat keinen weiteren Vorrat angelegt.
    assert len(await seite.evaluate("caches.keys().then(k => k.filter(n => n.startsWith('paula-')))")) == 2
    assert skript == []
    async with seite.expect_navigation():
        await seite.locator("#neuLaden").click()
    await neue_version_laeuft(seite, "Lamm-Lampe")
    assert skript == []


@NUR_CHROMIUM
async def test_laufende_app_ohne_notiznummer_zeigt_alle_notizen_der_wartenden(ohne_notizen, versionen):
    # AC-11: GIVEN die laufende App hat keine Notiz im Katalog („von“ gilt als 0), und die wartende Version bringt die
    # Notizen 1 und 2 / WHEN der Hinweis erscheint / THEN zeigt er „2 Aktualisierungen auf einmal:“ mit den Sätzen der
    # Notizen 2 und 1.
    seite, ausliefern = versionen
    assert hoechste_notiz() == 0
    assert not [s for s in await seite.evaluate("fetch('/api/texte/de').then(a => a.json())") if s.startswith("app.notiz.")]
    notizen = probe_notizen(0, 2)
    assert sorted(notizen) == [1, 2]
    await version_wartet(seite, ausliefern, "Lamm-Lampe", notizen)
    await expect(seite.locator("#neuSatz")).to_have_text(n_mehrere(2))
    await expect(seite.locator("#neuKurz li")).to_have_text([notizen[2]["de"][0], notizen[1]["de"][0]])
    await expect(seite.locator("#neuMehrKnopf")).to_have_text(N_MEHR)
    await seite.locator("#neuMehrKnopf").click()
    await expect(seite.locator("#neuMehrKnopf")).to_have_text(N_WENIGER)
    assert [g[:2] for g in (await seite.evaluate(LAGE_NEU))["gruppen"]] == gruppen(notizen)


async def test_aufklappzustand_gehoert_zum_erscheinen_des_hinweises(versionen):
    # AC-12: GIVEN der Hinweis ist aufgeklappt / WHEN (a) ein Ereignis im leeren Schnellfeld ihn nur neu aufbaut, THEN
    # bleibt er aufgeklappt; WHEN (c) ein Eintrag geöffnet und geschlossen oder das Schnellfeld angefangen und wieder
    # geleert wird, THEN ist er dazwischen verborgen und danach zugeklappt wieder da; WHEN (b) „Später“ getippt wird,
    # THEN ist er verborgen und erscheint nach dem Neuladen zugeklappt.
    seite, ausliefern = versionen
    h = hoechste_notiz()
    notizen = probe_notizen(h, 1)
    satz, punkte = notizen[h + 1]["de"]
    hinweis = await version_wartet(seite, ausliefern, "Lamm-Lampe", notizen)
    knopf, mehr = seite.locator("#neuMehrKnopf"), seite.locator("#neuMehr")
    feld = seite.locator("#pager .quick").first

    async def aufklappen():
        await expect(knopf).to_have_attribute("aria-expanded", "false")
        await knopf.click()
        await expect(knopf).to_have_attribute("aria-expanded", "true")
        await expect(mehr.locator("li")).to_have_text(punkte)

    async def zugeklappt_da():
        await expect(hinweis).to_be_visible(timeout=15000)
        await expect(seite.locator("#neuSatz")).to_have_text(satz)
        await expect(knopf).to_have_attribute("aria-expanded", "false")
        await expect(knopf).to_have_text(N_MEHR)
        await expect(mehr).to_be_hidden()

    await aufklappen()
    # (a) Nur neu aufgebaut: Der Zustand bleibt.
    await feld.dispatch_event("input")
    await seite.wait_for_timeout(300)
    await expect(hinweis).to_be_visible()
    await expect(knopf).to_have_attribute("aria-expanded", "true")
    await expect(knopf).to_have_text(N_WENIGER)
    await expect(mehr.locator("li")).to_have_text(punkte)
    # (c) Offenes Formular: verborgen, danach zugeklappt wieder da.
    await seite.locator("#pager .card").first.click()
    await expect(seite.locator("#dlg")).to_be_visible()
    await expect(hinweis).to_be_hidden()
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()
    await zugeklappt_da()
    # (c) Angefangenes Schnellfeld, wieder geleert: ebenso.
    await aufklappen()
    await feld.fill("15:00 Kaffee")
    await expect(hinweis).to_be_hidden()
    await feld.fill("")
    await zugeklappt_da()
    # (b) „Später“: verborgen; nach dem Neuladen zugeklappt wieder da.
    await aufklappen()
    await seite.locator("#neuSpaeter").click()
    await expect(hinweis).to_be_hidden()
    await seite.reload()
    await zugeklappt_da()
    await expect(seite.locator("#neuTitel")).to_have_text("Neue Version verfügbar: Lamm-Lampe")


async def test_einstellungen_zeigen_den_satz_der_wartenden_version(versionen):
    # AC-13: GIVEN eine Version wartet / WHEN Ida die Einstellungen öffnet / THEN steht unter der Statuszeile in
    # `#versionSatz` derselbe Satz wie im Hinweis, ohne „Mehr erfahren“ und ohne Aufklappen: ohne neue Notiz der
    # Standardsatz, bei einer Notiz ihr Satz, bei dreien „3 Aktualisierungen auf einmal:“ mit den drei Sätzen; in Ruhe
    # und bei „Aktuell“ ist die Zeile leer und nicht sichtbar. „Später“ auf dem Plan ändert daran nichts.
    seite, ausliefern = versionen
    h = hoechste_notiz()
    status, knopf = await versionsblock(seite)
    satz, block = seite.locator("#versionSatz"), seite.locator("#versionBlock")
    leer = "(document.querySelector('#versionSatz')?.textContent ?? '').trim() === ''"

    async def wartet(wort, text):
        await expect(status).to_have_text(V_DA + wort, timeout=15000)
        await expect(knopf).to_have_text(V_LADEN)
        await expect(satz).to_be_visible()
        await expect(satz).to_contain_text(text)
        assert "hint" in (await satz.get_attribute("class")).split()
        assert await seite.evaluate("!!(document.querySelector('#versionStatus').compareDocumentPosition(document.querySelector('#versionSatz')) & 4)"
                                    " && document.querySelector('#versionBlock').contains(document.querySelector('#versionSatz'))")
        # Die Einstellungen klappen nichts auf.
        await expect(block.locator("button")).to_have_count(1)
        await expect(block.locator("[aria-expanded]")).to_have_count(0)
        sichtbar = await block.inner_text()
        assert N_MEHR not in sichtbar and "weitere" not in sichtbar, sichtbar
        return sichtbar

    # Ruhe und „Aktuell“: leer und nicht sichtbar.
    await expect(knopf).to_have_text(V_PRUEFEN)
    await expect(satz).to_be_hidden()
    assert await seite.evaluate(leer)
    await knopf.click()
    await expect(status).to_have_text(V_AKTUELL, timeout=15000)
    await expect(satz).to_be_hidden()
    assert await seite.evaluate(leer)
    # Ohne neue Notiz: der Standardsatz.
    ausliefern("Lamm-Lampe")
    await knopf.click()
    await wartet("Lamm-Lampe", N_STANDARD)
    await expect(satz).to_have_text(N_STANDARD)
    # Eine Notiz: ihr Satz, ohne die Punkte. Die offenen Einstellungen ziehen nach.
    eine = probe_notizen(h, 1)
    ausliefern("Lamm-Leiter", notizen=eine)
    await seite.evaluate(NACHSEHEN)
    sichtbar = await wartet("Lamm-Leiter", eine[h + 1]["de"][0])
    await expect(satz).to_have_text(eine[h + 1]["de"][0])
    assert not [p for p in eine[h + 1]["de"][1] if p in sichtbar], sichtbar
    await expect(block.locator("li")).to_have_count(0)
    # Drei Notizen: die Zusammenfassungszeile, darunter die drei Sätze als Liste, neueste zuerst.
    drei = probe_notizen(h, 3)
    ausliefern("Lamm-Laterne", notizen=drei)
    await seite.evaluate(NACHSEHEN)
    sichtbar = await wartet("Lamm-Laterne", n_mehrere(3))
    await expect(block.locator("li")).to_have_text(saetze(drei))
    assert sichtbar.count(n_mehrere(3)) == 1 and [sichtbar.count(s) for s in saetze(drei)] == [1, 1, 1], sichtbar
    assert sichtbar.index(V_DA + "Lamm-Laterne") < sichtbar.index(n_mehrere(3)) < sichtbar.index(saetze(drei)[0]), sichtbar
    # Nach „Später“ auf dem Plan steht der Satz weiter in den Einstellungen, derselbe wie im Hinweis.
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()
    await expect(seite.locator("#neuSatz")).to_have_text(n_mehrere(3))
    await expect(seite.locator("#neuKurz li")).to_have_text(saetze(drei))
    await seite.locator("#neuSpaeter").click()
    await expect(seite.locator("#neu")).to_be_hidden()
    status, knopf = await versionsblock(seite)
    await wartet("Lamm-Laterne", n_mehrere(3))
    await expect(block.locator("li")).to_have_text(saetze(drei))


@NUR_CHROMIUM
async def test_hinweis_zeigt_die_notizen_auf_englisch(versionen, planer):
    # AC-14: GIVEN Idas Sprache ist Englisch / WHEN der Hinweis erscheint / THEN ohne neue Notiz „Small fixes and
    # improvements.“; bei drei Notizen „3 updates at once:“, die englischen Sätze neueste zuerst, „More info“ und
    # aufgeklappt „Less“; bei fünf „and 1 more, under “More info””. Die Notizen stammen aus dem englischen Katalog
    # der wartenden Version.
    seite, ausliefern = versionen
    h = hoechste_notiz()
    nr = planer.event_zu_schluessel(seite.url.rstrip("/").rsplit("/", 1)[1])
    ida = next(p["id"] for p in planer.personen(nr) if p["name"] == "Ida")
    planer.person_aendern(nr, ida, {"sprache": "en"})
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await helfer_bereit(seite)
    await expect(seite.locator("html")).to_have_attribute("lang", "en")
    knopf, da = seite.locator("#neuMehrKnopf"), "New version available: "
    # Ohne neue Notiz.
    await version_wartet(seite, ausliefern, "Lamm-Lampe", da=da)
    await expect(seite.locator("#neuTitel")).to_have_text(da + "Lamm-Lampe")
    await expect(seite.locator("#neuSatz")).to_have_text("Small fixes and improvements.")
    await expect(knopf).to_be_hidden()
    await expect(seite.locator("#neu button")).to_have_text(["Later", "Update"])
    # Drei Notizen.
    drei = probe_notizen(h, 3)
    hinweis = await version_wartet(seite, ausliefern, "Lamm-Leiter", drei, da=da)
    await expect(seite.locator("#neuSatz")).to_have_text("3 updates at once:")
    await expect(seite.locator("#neuKurz li")).to_have_text(saetze(drei, "en"))
    await expect(knopf).to_have_text("More info")
    await expect(seite.locator("#neu button")).to_have_text(["More info", "Later", "Update"])
    await knopf.click()
    await expect(knopf).to_have_text("Less")
    lage = await seite.evaluate(LAGE_NEU)
    assert lage["satz"] == "3 updates at once:" and [g[:2] for g in lage["gruppen"]] == gruppen(drei, "en"), lage
    sichtbar = await hinweis.inner_text()
    assert not [s for s in saetze(drei, "de") if s in sichtbar], sichtbar  # nichts aus dem deutschen Katalog
    await knopf.click()
    await expect(knopf).to_have_text("More info")
    # Fünf Notizen.
    fuenf = probe_notizen(h, 5)
    await version_wartet(seite, ausliefern, "Lamm-Laterne", fuenf, da=da)
    await expect(seite.locator("#neuSatz")).to_have_text("5 updates at once:")
    await expect(seite.locator("#neuKurz li")).to_have_text(saetze(fuenf, "en")[:4])
    assert (await seite.evaluate(LAGE_NEU))["rest"] == n_rest(1, "en")


@NUR_CHROMIUM
@pytest.mark.parametrize("dunkel", [False, True])
async def test_aenderungsnotizen_zugaenglich_hell_und_dunkel(versionen, dunkel):
    # AC-15: GIVEN der Hinweis zugeklappt (eine Notiz), aufgeklappt (mehrere Notizen) und die Einstellungen mit
    # `#versionSatz`, hell und dunkel, auf Handybreite / WHEN geprüft / THEN trägt der Knopf aria-expanded und
    # aria-controls auf `#neuMehr`; die Knöpfe sind mindestens 44 px hoch; axe meldet keinen Verstoß gegen
    # color-contrast und, aufgeklappt, keinen gegen scrollable-region-focusable; die Seite rollt nicht seitlich; im
    # HTML von `#neu` und `#dlg` steht kein style="…".
    seite, ausliefern = versionen
    await seite.emulate_media(color_scheme="dark" if dunkel else "light")
    h = hoechste_notiz()
    knopf = seite.locator("#neuMehrKnopf")

    async def pruefen(zustand, auf):
        await expect(knopf).to_have_attribute("aria-expanded", auf)
        await expect(knopf).to_have_attribute("aria-controls", "neuMehr")
        assert await seite.evaluate("!!document.getElementById('neuMehr') && document.querySelector('#neu').contains(document.getElementById('neuMehr'))"), zustand
        for wer in ("#neuMehrKnopf", "#neuSpaeter", "#neuLaden"):
            assert (await seite.locator(wer).bounding_box())["height"] >= 44, (zustand, wer)
        assert await axe(seite, "color-contrast") == [], zustand
        await kein_seitliches_rollen(seite)
        assert "style=" not in await seite.evaluate("document.querySelector('#neu').outerHTML"), zustand

    # Zugeklappt, eine Notiz.
    eine = probe_notizen(h, 1)
    await version_wartet(seite, ausliefern, "Lamm-Lampe", eine)
    await expect(seite.locator("#neuSatz")).to_have_text(eine[h + 1]["de"][0])
    await pruefen("zugeklappt", "false")
    # Die Einstellungen mit dem Satz.
    status, _ = await versionsblock(seite)
    await expect(status).to_have_text(V_DA + "Lamm-Lampe")
    await expect(seite.locator("#versionSatz")).to_have_text(eine[h + 1]["de"][0])
    await expect(seite.locator("#versionSatz")).to_be_visible()
    assert await axe(seite, "color-contrast") == []
    await kein_seitliches_rollen(seite)
    assert "style=" not in await seite.inner_html("#dlg")
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()
    # Aufgeklappt, mehrere Notizen (so viele, dass die Einzelheiten rollen).
    sechs = probe_notizen(h, 6)
    await version_wartet(seite, ausliefern, "Lamm-Leiter", sechs)
    await expect(seite.locator("#neuSatz")).to_have_text(n_mehrere(6))
    await pruefen("mehrere, zugeklappt", "false")
    await knopf.click()
    await expect(knopf).to_have_text(N_WENIGER)
    await expect(seite.locator("#neuMehr")).to_be_visible()
    await pruefen("aufgeklappt", "true")
    assert await axe(seite, "scrollable-region-focusable") == []
    assert await seite.evaluate("(m => m.scrollHeight > m.clientHeight)(document.querySelector('#neuMehr'))")  # sonst prüfte axe nichts


async def test_aufgeklappter_hinweis_ueberdeckt_die_kopfzeile_nie(versionen):
    # AC-16: GIVEN der Hinweis aufgeklappt mit sechs Notizen / WHEN er in 390 × 844 px und in 390 × 560 px angezeigt
    # wird / THEN liegt seine Oberkante nicht über der Unterkante der Kopfzeile, seine Unterkante nicht unter dem
    # Fenster, die Einzelheiten rollen bis zum letzten Punkt, und „Weniger“, „Später“ und „Aktualisieren“ sind
    # sichtbar und anklickbar.
    seite, ausliefern = versionen
    sechs = probe_notizen(hoechste_notiz(), 6)
    hinweis = await version_wartet(seite, ausliefern, "Lamm-Lampe", sechs)
    knopf = seite.locator("#neuMehrKnopf")
    await expect(seite.locator("#neuSatz")).to_have_text(n_mehrere(6))
    await knopf.click()
    await expect(knopf).to_have_text(N_WENIGER)
    for groesse in ((390, 844), (390, 560)):
        await seite.set_viewport_size({"width": groesse[0], "height": groesse[1]})
        await seite.wait_for_timeout(300)
        await expect(hinweis).to_be_visible()
        await expect(knopf).to_have_attribute("aria-expanded", "true")
        assert [g[:2] for g in (await seite.evaluate(LAGE_NEU))["gruppen"]] == gruppen(sechs), groesse
        m = await seite.evaluate(MASSE_NEU)
        assert m["fenster"] == groesse[1], (groesse, m)
        assert m["oben"] >= m["kopf"] - 0.5, (groesse, m)      # überdeckt die Kopfzeile nicht
        assert m["unten"] <= m["fenster"] + 0.5, (groesse, m)  # ragt nicht unter das Fenster
        assert m["hoehe"][0] > m["hoehe"][1] and m["gerollt"] > 0, (groesse, m)  # die Einzelheiten rollen
        # Am Ende ist der letzte Punkt ganz zu sehen.
        assert m["letzter"][0] >= m["mehr"][0] - 1 and m["letzter"][1] <= m["mehr"][1] + 1, (groesse, m)
        for k in m["knoepfe"]:
            assert k["oben"] >= m["kopf"] - 0.5 and k["unten"] <= m["fenster"] + 0.5 and k["trifft"], (groesse, k, m)
        for wer in ("#neuMehrKnopf", "#neuSpaeter", "#neuLaden"):
            await expect(seite.locator(wer)).to_be_visible()
        assert (await seite.locator("#neuTitel").bounding_box())["y"] >= m["kopf"] - 0.5, groesse
    # Im niedrigen Fenster: Ein Tipp auf „Weniger“ klappt zu, „Später“ verbirgt den Hinweis.
    await knopf.click()
    await expect(knopf).to_have_attribute("aria-expanded", "false")
    await expect(seite.locator("#neuMehr")).to_be_hidden()
    await seite.locator("#neuSpaeter").click()
    await expect(hinweis).to_be_hidden()


# ---- Hinweis „Dieses Event als App“ (Issue #26, Wortlaut seit #59) ------------------------------------------------------------------------
# Wer seinen Namen gewählt hat, bekommt einmal je Gerät unten den Hinweis, Paula plant als App abzulegen. Die Nummern
# (AC-…) stehen in docs/specs/feature/installieren-hinweis.md. Testkniffe wie in Gregor und Kotoba: ein gefälschter
# User-Agent (iPhone-Safari, Chrome auf dem iPhone, iPad im Computer-Modus) und ein nachgestelltes
# `beforeinstallprompt`, das die Seite auf Zuruf auslöst (`angebot()`); `prompt()` zählt in `window.promptAufrufe`.

TH_TITEL = "Dieses Event als App"
TH_IPHONE = "Unten auf „Teilen“ tippen, dann „Zum Home-Bildschirm“ wählen. Die Schritte stehen auch in den Einstellungen."
TH_ANDROID = "Das Event liegt dann mit seinem Namen auf dem Startbildschirm und öffnet sich ohne Adresszeile."
TH_VERSTANDEN, TH_SPAETER, TH_INSTALLIEREN = "Verstanden", "Später", "Installieren"
TH_EN_TITEL = "This event as an app"
TH_EN_IPHONE = "Tap “Share” at the bottom, then choose “Add to Home Screen”. The steps are also in the settings."
TH_EN_ANDROID = "The event then sits on the home screen under its own name and opens without an address bar."
TH_EN_VERSTANDEN, TH_EN_SPAETER, TH_EN_INSTALLIEREN = "Got it", "Later", "Install"
TH_SONST = "Im Menü des Browsers gibt es dafür „App installieren“ oder „Zum Startbildschirm hinzufügen“."
TH_SCHRITTE = ["In Safari unten auf „Teilen“ tippen.", "„Zum Home-Bildschirm“ wählen.",
               "Die App dort öffnen und einmal den eigenen Namen wählen."]

IPHONE_SAFARI = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
                 "Version/17.5 Mobile/15E148 Safari/604.1")
IPHONE_CHROME = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
                 "CriOS/126.0.0.0 Mobile/15E148 Safari/604.1")
MAC_SAFARI = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) "
              "Version/17.5 Safari/605.1.15")
ANDROID_CHROME = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/126.0.0.0 Mobile Safari/537.36")
COMPUTER_CHROME = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/126.0.0.0 Safari/537.36")
# Gerät -> (User-Agent, navigator.platform, Berührungspunkte, Berührung als Hauptzeiger). Plattform und Berührungspunkte
# stehen fest, damit die Tests auf jedem Rechner dasselbe prüfen (Chromium auf dem Mac meldet sonst „MacIntel“).
GERAETE = {
    "iphone": (IPHONE_SAFARI, "iPhone", 5, True),
    "iphone-chrome": (IPHONE_CHROME, "iPhone", 5, True),
    "ipad": (MAC_SAFARI, "MacIntel", 5, True),  # iPad im Computer-Modus: Mac-Safari-Agent, aber Berührungspunkte
    "android": (ANDROID_CHROME, "Linux armv81", 5, True),
    "computer": (COMPUTER_CHROME, "Win32", 0, False),
}
# Das Angebot des Browsers, nachgestellt: `angebot()` löst `beforeinstallprompt` aus und sagt, ob die Seite es
# angenommen hat (preventDefault). `prompt()` zählt, braucht `dauer` Millisekunden und lehnt ab oder wirft.
ANGEBOT = """(() => { window.promptAufrufe = 0;
  window.angebot = ({ wirft = false, dauer = 0 } = {}) => { const e = new Event('beforeinstallprompt', { cancelable: true });
    e.prompt = async () => { window.promptAufrufe++; await new Promise(r => setTimeout(r, dauer));
      if (wirft) throw new DOMException('Erfundene Ablehnung', 'NotAllowedError');
      return { outcome: 'dismissed' }; };
    e.userChoice = Promise.resolve({ outcome: 'dismissed' });
    dispatchEvent(e);
    return e.defaultPrevented; }; })()"""
ALS_APP = "matchMedia = (alt => q => q.includes('standalone') ? { matches: true } : alt(q))(matchMedia.bind(window))"
# Sieht über die ganze Zeit zu: Waren `#tipp` und `#neu` je zugleich sichtbar? War `#tipp` je sichtbar, und was stand
# beim ersten Mal darin (der Inhalt muss vor dem Einblenden gesetzt sein)?
BEOBACHTER = """(() => { window.__tipp = { beide: 0, gesehen: 0, erster: null };
  const da = s => { const e = document.querySelector(s); return !!e && !e.hidden; };
  const text = s => document.querySelector(s)?.textContent ?? null;
  new MutationObserver(() => { const b = window.__tipp;
    if (!da('#tipp')) return;
    if (da('#neu')) b.beide++;
    if (!b.gesehen++) b.erster = { titel: text('#tippTitel'), text: text('#tippText'),
      knoepfe: [...document.querySelectorAll('#tipp button')].filter(k => k.getClientRects().length).map(k => k.textContent) };
  }).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ['hidden'] }); })()"""
# Privater Modus: Lesen oder Schreiben des Merkers wirft (WAS ist getItem oder setItem).
SPERRE = """(() => { const echt = Storage.prototype.WAS;
  Storage.prototype.WAS = function (k, ...rest) {
    if (k === 'paula.installhinweis') throw new DOMException('Erfundene Sperre', 'SecurityError');
    return echt.call(this, k, ...rest); }; })()"""
SPERRE_WIRKT = "(() => { try { localStorage.WAS('paula.installhinweis', '1'); return false; } catch { return true; } })()"
MERKER = "localStorage.getItem('paula.installhinweis')"
# Maße des Hinweises gegen Kopfzeile, Plus-Knopf und Fenster; je sichtbarem Knopf, ob ein Tipp in seine Mitte ihn trifft.
MASSE_TIPP = """() => { const r = s => document.querySelector(s).getBoundingClientRect(), t = r('#tipp'), f = r('#fab');
  const knoepfe = [...document.querySelectorAll('#tipp button')].filter(k => k.getClientRects().length).map(k => {
    const b = k.getBoundingClientRect(), treffer = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
    return { wer: k.id, oben: b.top, unten: b.bottom, hoehe: b.height, trifft: !!treffer && k.contains(treffer) }; });
  return { kopf: r('header.top').bottom, oben: t.top, unten: t.bottom, fab: f.top, fabHoehe: f.height, fenster: innerHeight, knoepfe }; }"""


def geraet_skript(plattform, punkte, agent=None):
    """Init-Skript: stellt `navigator.platform`, die Berührungspunkte und bei Bedarf den User-Agent fest ein."""
    werte = {"platform": plattform, "maxTouchPoints": punkte, **({"userAgent": agent} if agent else {})}
    return "".join(f"Object.defineProperty(Navigator.prototype, '{name}', {{ get: () => {json.dumps(wert)} }});"
                   for name, wert in werte.items())


@pytest.fixture
async def tipp_seite(aiohttp_server, planer, browser):
    """Dienst mit Beispiel-Event und `oeffnen`, das die App in einem eigenen Browser-Kontext (Chromium) als ein Gerät
    aus `GERAETE` zeigt: mit Ida als gewählter Person oder ohne, bei Bedarf als App geöffnet (`als_app`), mit schon
    gesetztem Merker (`merker`) oder mit weiteren Init-Skripten. Jede Seite kennt `angebot()` und den Beobachter."""
    daten = beispiel.anlegen(planer)
    server = await aiohttp_server(app_bauen(Einstellungen(daten=":memory:"), planer))
    schluessel = daten["event"]["schluessel"]
    adresse = f"http://{server.host}:{server.port}/e/{schluessel}"

    async def oeffnen(geraet="iphone", person="Ida", groesse=HANDY, als_app=False, merker=False, dunkel=False, skripte=()):
        agent, plattform, punkte, beruehrung = GERAETE[geraet]
        kontext = await browser.new_context(
            viewport={"width": groesse[0], "height": groesse[1]}, locale="de-DE", timezone_id="Europe/Berlin",
            color_scheme="dark" if dunkel else "light", user_agent=agent, has_touch=beruehrung, is_mobile=beruehrung)
        if person:
            merk = '{"ich": %d}' % daten["personen"][person]
            await kontext.add_init_script(
                f"if(!localStorage.getItem('paula.{schluessel}'))localStorage.setItem('paula.{schluessel}', '{merk}')")
        if merker:
            await kontext.add_init_script("localStorage.setItem('paula.installhinweis', '1')")
        vorweg = [ERLAUBNIS % "default", geraet_skript(plattform, punkte), ANGEBOT, BEOBACHTER, *([ALS_APP] if als_app else []), *skripte]
        for skript in vorweg:
            await kontext.add_init_script(skript)
        seite = await kontext.new_page()
        await seite.clock.set_fixed_time(daten["heute"] + "T10:00:00")
        seite.fehler = []
        seite.on("pageerror", lambda f: seite.fehler.append(str(f)))
        await seite.goto(adresse)
        # Der Aufbau stimmt: Das Gerät meldet, was es melden soll.
        assert await seite.evaluate("[navigator.userAgent, navigator.platform, navigator.maxTouchPoints, matchMedia('(pointer: coarse)').matches]") == [
            agent, plattform, punkte, beruehrung]
        return seite

    daten.update(oeffnen=oeffnen, planer=planer, nr=daten["event"]["id"], adresse=adresse,
                 wurzel=f"http://{server.host}:{server.port}")
    return daten


async def hinweis_da(seite, text=TH_IPHONE, knoepfe=(TH_VERSTANDEN,), titel=TH_TITEL):
    """Der Hinweis steht da, mit Überschrift, Text und genau diesen sichtbaren Knöpfen."""
    hinweis = seite.locator("#tipp")
    await expect(hinweis).to_be_visible()
    await expect(seite.locator("#tippTitel")).to_have_text(titel)
    await expect(seite.locator("#tippText")).to_have_text(text)
    await expect(hinweis.locator("button:visible")).to_have_text(list(knoepfe))
    return hinweis


async def hinweis_weg(seite, ms=500):
    """Der Plan ist gezeichnet, und der Hinweis ist auch nach einer Wartezeit nicht zu sehen. `#tipp` gehört zum
    Gerüst der Seite; so besteht die Prüfung nicht schon deshalb, weil es den Hinweis gar nicht gibt."""
    await expect(seite.locator("#titel")).to_have_text(re.compile(r"\S"))
    await seite.wait_for_timeout(ms)
    await expect(seite.locator("#tipp")).to_have_count(1)
    await expect(seite.locator("#tipp")).to_be_hidden()


async def angebot(seite, **angaben):
    """Der Browser bietet das Ablegen an; die Seite nimmt das Ereignis an (wie heute schon für die Einstellungen)."""
    assert await seite.evaluate("angaben => angebot(angaben)", angaben) is True


async def beobachtet(seite):
    return await seite.evaluate("window.__tipp")


@pytest.mark.parametrize("geraet, groesse", [("iphone", HANDY), ("ipad", TABLET)])
async def test_hinweis_auf_iphone_und_ipad_in_safari(tipp_seite, geraet, groesse):
    # AC-03: GIVEN iPhone-Safari (oder ein iPad im Computer-Modus), Ida gewählt, nicht als App, kein Merker / WHEN der
    # Plan gezeichnet ist / THEN steht unten `#tipp` mit role="status", der Überschrift, dem iPhone-Text und genau einem
    # Knopf „Verstanden“; „Später“ und „Installieren“ gibt es nicht; ein Tipp auf „Verstanden“ blendet ihn aus.
    seite = await tipp_seite["oeffnen"](geraet, groesse=groesse)
    hinweis = await hinweis_da(seite, TH_IPHONE, (TH_VERSTANDEN,))
    await expect(hinweis).to_have_attribute("role", "status")
    await expect(seite.locator("#tippSpaeter")).to_be_hidden()
    await expect(seite.locator("#tippInstallieren")).to_be_hidden()
    sichtbar = await hinweis.inner_text()
    assert TH_SPAETER not in sichtbar and TH_INSTALLIEREN not in sichtbar and sichtbar.count(TH_TITEL) == 1, sichtbar
    # Er steht unten und ganz im Fenster; der Inhalt war schon beim Einblenden gesetzt (role="status" liest ihn vor).
    kasten = await hinweis.bounding_box()
    assert kasten["y"] > groesse[1] / 2 and kasten["y"] + kasten["height"] <= groesse[1] + 0.5, kasten
    gesehen = await beobachtet(seite)
    assert gesehen["erster"] == {"titel": TH_TITEL, "text": TH_IPHONE, "knoepfe": [TH_VERSTANDEN]}, gesehen
    assert gesehen["beide"] == 0
    assert await seite.evaluate(MERKER) is None  # das Erscheinen allein setzt keinen Merker
    await seite.locator("#tippVerstanden").click()
    await expect(hinweis).to_be_hidden()
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


async def test_hinweis_bei_angebot_des_browsers_spaeter_und_installieren(tipp_seite):
    # AC-04: GIVEN Chromium ohne iPhone-Agenten auf einem Gerät mit Berührungs-Eingabe, Ida gewählt, nicht als App /
    # WHEN `beforeinstallprompt` eintrifft / THEN steht dort der Hinweis mit dem Android-Text und „Später“ und
    # „Installieren“, nicht „Verstanden“; „Installieren“ ruft `prompt()` genau einmal, blendet den Hinweis sofort aus
    # und setzt den Merker, auch wenn `prompt()` ablehnt oder wirft; „Später“ blendet ihn aus, setzt den Merker und
    # ruft `prompt()` nicht.
    faelle = (("#tippInstallieren", 1, {"dauer": 1500}), ("#tippInstallieren", 1, {"wirft": True}), ("#tippSpaeter", 0, {}))
    for knopf, aufrufe, angaben in faelle:
        seite = await tipp_seite["oeffnen"]("android")
        await hinweis_weg(seite, 300)  # ohne Angebot des Browsers noch nicht
        await angebot(seite, **angaben)
        hinweis = await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
        await expect(hinweis).to_have_attribute("role", "status")
        await expect(seite.locator("#tippVerstanden")).to_be_hidden()
        assert TH_VERSTANDEN not in await hinweis.inner_text()
        assert await seite.evaluate(MERKER) is None and await seite.evaluate("promptAufrufe") == 0
        await seite.locator(knopf).click()
        # Sofort weg und gemerkt, auch während der Dialog des Browsers noch offen ist (prompt() braucht hier 1,5 s).
        await expect(hinweis).to_be_hidden(timeout=700)
        assert await seite.evaluate(MERKER) == "1", (knopf, angaben)
        assert await seite.evaluate("promptAufrufe") == aufrufe, (knopf, angaben)
        # Ein weiteres Angebot in derselben Sitzung und nach dem Neuladen: Der Hinweis bleibt weg, prompt() ruht.
        await seite.wait_for_timeout(1700 if angaben.get("dauer") else 200)
        await angebot(seite)
        await hinweis_weg(seite, 300)
        assert await seite.evaluate("promptAufrufe") == aufrufe, (knopf, angaben)
        await seite.reload()
        await angebot(seite)
        await hinweis_weg(seite)
        assert await seite.evaluate("promptAufrufe") == 0 and (await beobachtet(seite))["gesehen"] == 0
        assert not seite.fehler, (knopf, angaben, seite.fehler)
        await seite.context.close()


async def test_hinweis_erscheint_nie_ohne_angebot_als_app_oder_nach_merker(tipp_seite):
    # AC-05: GIVEN Ida gewählt, kein Merker / WHEN die Seite gezeichnet ist / THEN erscheint der Hinweis nicht (a) am
    # Computer ohne `beforeinstallprompt`, (a2) am Computer (Maus als Hauptzeiger), auch wenn `beforeinstallprompt`
    # eintrifft, (b) in Chrome auf dem iPhone (CriOS), (c) wenn die Seite als App läuft, auch nicht bei
    # iPhone-Safari-Agent und auch nicht bei eintreffendem `beforeinstallprompt`, (d) wenn der Merker gesetzt ist.
    oeffnen = tipp_seite["oeffnen"]
    # Gegenprobe: Mit Angebot und ohne Hindernis erscheint er, auf beiden Wegen. Sonst bestünde „nie“ von selbst.
    seite = await oeffnen("iphone")
    await hinweis_da(seite, TH_IPHONE, (TH_VERSTANDEN,))
    seite = await oeffnen("android")
    await angebot(seite)
    await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    faelle = (  # Name, Gerät, Aufbau, mit eintreffendem Angebot des Browsers
        ("a: Computer ohne Angebot", "computer", {"groesse": DESKTOP}, False),
        ("a2: Computer mit Angebot", "computer", {"groesse": DESKTOP}, True),
        ("a2: Computer mit Angebot, schmales Fenster", "computer", {}, True),
        ("b: Chrome auf dem iPhone", "iphone-chrome", {}, False),
        ("c: als App, iPhone-Safari", "iphone", {"als_app": True}, False),
        ("c: als App, Angebot trifft ein", "android", {"als_app": True}, True),
        ("d: Merker gesetzt, iPhone-Safari", "iphone", {"merker": True}, False),
        ("d: Merker gesetzt, Angebot trifft ein", "android", {"merker": True}, True),
    )
    for name, geraet, aufbau, mit_angebot in faelle:
        seite = await oeffnen(geraet, **aufbau)
        await expect(seite.locator(".card:visible").first).to_be_visible()  # Ida ist gewählt, der Plan steht
        await hinweis_weg(seite)
        if mit_angebot:
            await angebot(seite)
            await hinweis_weg(seite)
        assert (await beobachtet(seite))["gesehen"] == 0, name
        assert await seite.evaluate(MERKER) == ("1" if aufbau.get("merker") else None), name
        assert not seite.fehler, (name, seite.fehler)
        await seite.context.close()


async def test_hinweis_kommt_erst_nach_der_namenswahl(tipp_seite):
    # AC-06: GIVEN iPhone-Safari, noch kein Name gewählt / WHEN der Dialog „Wer bist du?“ offen ist / THEN ist der
    # Hinweis nicht da; nach der Wahl von „Ida“ und dem Schließen des Dialogs erscheint er.
    seite = await tipp_seite["oeffnen"]("iphone", person=None)
    dialog = seite.locator("#dlg")
    await expect(dialog.locator("h2")).to_have_text("Wer bist du?")
    await hinweis_weg(seite, 800)
    assert (await beobachtet(seite))["gesehen"] == 0
    await dialog.get_by_role("button", name="Ida").click()
    await expect(dialog).to_be_hidden()
    await hinweis_da(seite, TH_IPHONE, (TH_VERSTANDEN,))
    assert await seite.evaluate(MERKER) is None
    assert not seite.fehler


async def test_hinweis_bei_spaetem_oder_ausbleibendem_angebot(tipp_seite):
    # AC-07: GIVEN Chromium, Ida gewählt, der Plan ist gezeichnet / WHEN `beforeinstallprompt` erst nach Sekunden
    # eintrifft / THEN ist der Hinweis bis dahin nicht da und erscheint mit dem Ereignis (kein Aufblitzen, keine leere
    # Zeile); trifft es nie ein, bleibt er weg; löst nach dem Erscheinen `appinstalled` aus, verschwindet er ohne
    # Merker (nach dem Neuladen und neuem Ereignis ist er wieder da).
    seite = await tipp_seite["oeffnen"]("android")
    await expect(seite.locator("#pager .card").first).to_be_visible()
    await hinweis_weg(seite, 2500)
    assert await beobachtet(seite) == {"beide": 0, "gesehen": 0, "erster": None}  # nie aufgeblitzt
    await angebot(seite)
    hinweis = await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    # Schon beim Einblenden vollständig: keine leere Zeile, keine falsche Variante.
    assert (await beobachtet(seite))["erster"] == {"titel": TH_TITEL, "text": TH_ANDROID, "knoepfe": [TH_SPAETER, TH_INSTALLIEREN]}
    await seite.evaluate("dispatchEvent(new Event('appinstalled'))")
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate(MERKER) is None and await seite.evaluate("promptAufrufe") == 0
    await seite.reload()
    await hinweis_weg(seite, 300)
    await angebot(seite)
    await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    assert not seite.fehler


async def test_merker_gilt_fuers_geraet_und_wird_erst_beim_tippen_gesetzt(tipp_seite):
    # AC-08: GIVEN der Hinweis ist erschienen / WHEN die Person (b) nichts tippt / THEN ist der Merker nicht gesetzt
    # und der Hinweis erscheint nach dem Neuladen wieder; WHEN sie (a) „Verstanden“ (bzw. „Später“) tippt / THEN steht
    # in localStorage `paula.installhinweis` der Wert 1, und der Hinweis ist nach dem Neuladen und nach dem Wechsel in
    # ein zweites Event (anderer Schlüssel, Name dort gewählt) nicht mehr da.
    planer = tipp_seite["planer"]
    anderes = planer.event_anlegen_durch(tipp_seite["nr"], tipp_seite["personen"]["Ida"],
                                         {"titel": "Gartenfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-04"})
    zweites = tipp_seite["adresse"].rsplit("/", 1)[0] + "/" + anderes["schluessel"]

    async def ins_zweite(seite):
        await seite.goto(zweites)
        await seite.locator("#dlg button", has_text="Ida").click()
        await expect(seite.locator("#dlg")).to_be_hidden()
        await expect(seite.locator("#titel")).to_have_text("Gartenfest")

    seite = await tipp_seite["oeffnen"]("iphone")
    await hinweis_da(seite)
    # (b) Nichts getippt: kein Merker, nach dem Neuladen wieder da; auch im zweiten Event, nach der Namenswahl dort.
    assert await seite.evaluate(MERKER) is None
    await seite.reload()
    await hinweis_da(seite)
    assert await seite.evaluate(MERKER) is None
    await ins_zweite(seite)
    hinweis = await hinweis_da(seite)
    assert await seite.evaluate(MERKER) is None
    # (a) Getippt: Der Merker gilt fürs Gerät, in jedem Event.
    await seite.locator("#tippVerstanden").click()
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate(MERKER) == "1"
    assert sorted(await seite.evaluate("Object.keys(localStorage).filter(k => k.includes('installhinweis'))")) == ["paula.installhinweis"]
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Gartenfest")
    await hinweis_weg(seite)
    await seite.goto(tipp_seite["adresse"])
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await hinweis_weg(seite)
    assert (await beobachtet(seite))["gesehen"] == 0 and not seite.fehler
    # Dasselbe mit dem Angebot des Browsers: „Später“ im ersten Event gilt auch im zweiten.
    seite = await tipp_seite["oeffnen"]("android")
    await angebot(seite)
    hinweis = await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    await seite.locator("#tippSpaeter").click()
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate(MERKER) == "1"
    await ins_zweite(seite)
    await angebot(seite)
    await hinweis_weg(seite)
    assert (await beobachtet(seite))["gesehen"] == 0 and not seite.fehler


async def test_hinweis_weicht_offenem_dialog_und_angefangenem_schnellfeld(tipp_seite):
    # AC-09: GIVEN der Hinweis ist sichtbar / WHEN (a) ein Eintrag geöffnet wird / THEN ist er verborgen und nach dem
    # Schließen wieder da; (b) im Schnellfeld Text steht / THEN ist er verborgen und wieder da, sobald das Feld geleert
    # ist; in beiden Fällen ohne Merker; ebenso erscheint er nicht, solange beim Eintreffen des Angebots schon ein
    # Dialog oder ein angefangenes Schnellfeld da ist.
    seite = await tipp_seite["oeffnen"]("iphone")
    dialog, feld = seite.locator("#dlg"), seite.locator("#pager .quick").first
    hinweis = await hinweis_da(seite)
    # (a) Eintrag geöffnet.
    await seite.locator("#pager .card").first.click()
    await expect(dialog).to_be_visible()
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate(MERKER) is None
    await seite.keyboard.press("Escape")
    await expect(dialog).to_be_hidden()
    await hinweis_da(seite)
    # (b) Angefangenes Schnellfeld.
    await feld.fill("15:00 Kaffee")
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate(MERKER) is None
    await feld.fill("")
    await hinweis_da(seite)
    assert await seite.evaluate(MERKER) is None and not seite.fehler
    # Das Angebot des Browsers trifft ein, während schon etwas offen ist: Der Hinweis wartet, bis es zu ist.
    seite = await tipp_seite["oeffnen"]("android")
    dialog, feld = seite.locator("#dlg"), seite.locator("#pager .quick").first
    await feld.fill("15:00 Kaffee")
    await angebot(seite)
    await hinweis_weg(seite)
    assert (await beobachtet(seite))["gesehen"] == 0
    await feld.fill("")
    hinweis = await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    await seite.reload()
    await seite.locator("#pager .card").first.click()
    await expect(dialog).to_be_visible()
    await angebot(seite)
    await hinweis_weg(seite)
    assert (await beobachtet(seite))["gesehen"] == 0
    await seite.keyboard.press("Escape")
    await expect(dialog).to_be_hidden()
    await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    assert await seite.evaluate(MERKER) is None and await seite.evaluate("promptAufrufe") == 0 and not seite.fehler


async def test_hinweis_und_versions_hinweis_nie_zugleich(versionen):
    # AC-10: GIVEN eine Version „Lamm-Lampe“ wartet (iPhone-Safari-Agent, Ida gewählt) / WHEN der Plan gezeichnet ist /
    # THEN ist `#neu` sichtbar und `#tipp` verborgen, ohne Merker; der Beobachter hat nie beide sichtbar gesehen, auch
    # nicht, wenn der Versions-Hinweis erst erscheint, während `#tipp` schon sichtbar ist (dann verschwindet `#tipp`
    # im selben Schritt); nach „Später“ beim Versions-Hinweis erscheint `#tipp`, und `#neu` bleibt bis zum Neuladen
    # verborgen. (Test 3 der Spec.)
    seite, ausliefern = versionen
    fehler = []
    seite.on("pageerror", lambda f: fehler.append(str(f)))
    await seite.context.add_init_script(geraet_skript("iPhone", 5, IPHONE_SAFARI))
    await seite.context.add_init_script(BEOBACHTER)
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await helfer_bereit(seite)
    assert await seite.evaluate("navigator.userAgent") == IPHONE_SAFARI
    neu, tipp = seite.locator("#neu"), seite.locator("#tipp")

    async def nie_beide():
        assert (await beobachtet(seite))["beide"] == 0

    # Der Versions-Hinweis erscheint, während `#tipp` schon sichtbar ist: `#tipp` weicht, ohne Merker.
    await hinweis_da(seite)
    await expect(neu).to_be_hidden()
    ausliefern("Lamm-Lampe")
    await seite.evaluate(NACHSEHEN)
    await expect(neu).to_be_visible(timeout=15000)
    await expect(neu).to_contain_text("Neue Version verfügbar: Lamm-Lampe")
    await expect(tipp).to_be_hidden()
    await nie_beide()
    assert await seite.evaluate(MERKER) is None
    # Die Version wartet schon beim Laden: `#neu` steht da, `#tipp` nicht.
    await seite.reload()
    await expect(neu).to_be_visible(timeout=15000)
    await expect(neu).to_contain_text("Neue Version verfügbar: Lamm-Lampe")
    await seite.wait_for_timeout(500)
    await expect(neu).to_be_visible()
    await expect(tipp).to_be_hidden()
    await nie_beide()
    assert await seite.evaluate(MERKER) is None
    # Nach „Später“ beim Versions-Hinweis darf `#tipp` erscheinen; `#neu` bleibt verborgen, auch wenn ein Dialog auf-
    # und zugeht (beides baut die Hinweise neu auf).
    await seite.locator("#neuSpaeter").click()
    await expect(neu).to_be_hidden()
    await hinweis_da(seite)
    await seite.wait_for_timeout(1200)  # länger, als die Fragen an den Helfer dauern
    await expect(neu).to_be_hidden()
    await expect(tipp).to_be_visible()
    await seite.locator("#pager .card").first.click()
    await expect(seite.locator("#dlg")).to_be_visible()
    await expect(tipp).to_be_hidden()
    await expect(neu).to_be_hidden()
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()
    await hinweis_da(seite)
    await expect(neu).to_be_hidden()
    await nie_beide()
    assert await seite.evaluate(MERKER) is None
    await seite.locator("#tippVerstanden").click()
    await expect(tipp).to_be_hidden()
    assert await seite.evaluate(MERKER) == "1"
    await seite.wait_for_timeout(300)
    await expect(neu).to_be_hidden()
    # Nach dem Neuladen ist der Versions-Hinweis wieder da, `#tipp` nicht mehr.
    await seite.reload()
    await expect(neu).to_be_visible(timeout=15000)
    await expect(tipp).to_be_hidden()
    assert await beobachtet(seite) == {"beide": 0, "gesehen": 0, "erster": None}
    assert fehler == []


# Die Anmeldung des Helfers nachgestellt: Sie dauert länger als das Zeichnen des Plans (SPAET), scheitert (SCHEITERT)
# oder es gibt gar keinen Service Worker (OHNE_HELFER).
ANMELDUNG_SPAET = """(() => { const c = navigator.serviceWorker, echt = c.register.bind(c);
  c.register = (...a) => new Promise(r => setTimeout(r, 1500)).then(() => echt(...a)); })()"""
ANMELDUNG_SCHEITERT = "navigator.serviceWorker.register = () => Promise.reject(new DOMException('Erfundene Störung', 'SecurityError'))"
OHNE_HELFER = "delete Navigator.prototype.serviceWorker"


async def test_hinweis_blitzt_beim_laden_nicht_vor_dem_versions_hinweis_auf(versionen):
    # Lücke neben AC-10 (Entscheidung des Tech Leads): GIVEN eine Version „Lamm-Lampe“ wartet schon beim Laden
    # (iPhone-Safari-Agent, Ida gewählt, kein Merker) / WHEN die Seite lädt, auch wenn der Plan gezeichnet ist, bevor
    # die Anmeldung des Helfers abgeschlossen ist / THEN war `#tipp` zu keinem Zeitpunkt sichtbar, bis der
    # Versions-Hinweis mit „Später“ weggetippt ist; danach erscheint er.
    seite, ausliefern = versionen
    fehler = []
    seite.on("pageerror", lambda f: fehler.append(str(f)))
    neu = seite.locator("#neu")
    ausliefern("Lamm-Lampe")
    await seite.evaluate(NACHSEHEN)
    await expect(neu).to_be_visible(timeout=15000)
    await seite.context.add_init_script(geraet_skript("iPhone", 5, IPHONE_SAFARI))
    await seite.context.add_init_script(BEOBACHTER)
    for spaet in (False, True):
        if spaet:
            await seite.context.add_init_script(ANMELDUNG_SPAET)
        await seite.reload()
        await expect(neu).to_be_visible(timeout=15000)
        await expect(neu).to_contain_text("Neue Version verfügbar: Lamm-Lampe")
        await seite.wait_for_timeout(500)
        assert await seite.evaluate("navigator.userAgent") == IPHONE_SAFARI
        assert await beobachtet(seite) == {"beide": 0, "gesehen": 0, "erster": None}, f"aufgeblitzt (späte Anmeldung: {spaet})"
    assert await seite.evaluate(MERKER) is None
    await seite.locator("#neuSpaeter").click()
    await expect(neu).to_be_hidden()
    await hinweis_da(seite)
    assert (await beobachtet(seite))["beide"] == 0 and fehler == []


@pytest.mark.parametrize("skript", [ANMELDUNG_SPAET, ANMELDUNG_SCHEITERT, OHNE_HELFER], ids=["spaet", "scheitert", "ohne"])
async def test_hinweis_kommt_auch_bei_spaeter_gescheiterter_oder_fehlender_anmeldung_des_helfers(tipp_seite, skript):
    # Gegenstück: Der Hinweis wartet nur, bis feststeht, ob eine Version wartet. GIVEN iPhone-Safari, Ida gewählt, und
    # die Anmeldung des Helfers dauert, scheitert oder es gibt keinen Service Worker / WHEN der Plan gezeichnet ist /
    # THEN erscheint der Hinweis trotzdem, ohne Skriptfehler.
    seite = await tipp_seite["oeffnen"]("iphone", skripte=[skript])
    assert await seite.evaluate("'serviceWorker' in navigator") is (skript != OHNE_HELFER)
    hinweis = await hinweis_da(seite)
    assert (await beobachtet(seite))["erster"] == {"titel": TH_TITEL, "text": TH_IPHONE, "knoepfe": [TH_VERSTANDEN]}
    await seite.locator("#tippVerstanden").click()
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate(MERKER) == "1" and not seite.fehler, seite.fehler


async def test_hinweis_ohne_schreibbaren_speicher_ohne_fehler(tipp_seite):
    # AC-11: GIVEN `localStorage.setItem` für `paula.installhinweis` wirft (privater Modus) / WHEN die Person
    # „Verstanden“ tippt / THEN ist der Hinweis ohne Skriptfehler weg und bleibt bis zum Neuladen weg und kommt dann
    # wieder; wirft schon `getItem`, gilt der Merker als nicht gesetzt und die Seite läuft ohne Fehler.
    seite = await tipp_seite["oeffnen"]("iphone", skripte=[SPERRE.replace("WAS", "setItem")])
    assert await seite.evaluate(SPERRE_WIRKT.replace("WAS", "setItem"))  # der Aufbau stimmt: das Schreiben wirft
    hinweis = await hinweis_da(seite)
    await seite.locator("#tippVerstanden").click()
    await expect(hinweis).to_be_hidden()
    # Bis zum Neuladen bleibt er weg, auch wenn ein Dialog auf- und zugeht oder das Schnellfeld benutzt wird.
    await seite.locator("#pager .card").first.click()
    await expect(seite.locator("#dlg")).to_be_visible()
    await seite.keyboard.press("Escape")
    await expect(seite.locator("#dlg")).to_be_hidden()
    feld = seite.locator("#pager .quick").first
    await feld.fill("15:00 Kaffee")
    await feld.fill("")
    await hinweis_weg(seite)
    assert await seite.evaluate(MERKER) is None and not seite.fehler, seite.fehler
    await seite.reload()
    await hinweis_da(seite)
    assert not seite.fehler, seite.fehler
    # Schon das Lesen wirft: Der Merker gilt als nicht gesetzt, der Hinweis kommt und lässt sich wegtippen.
    seite = await tipp_seite["oeffnen"]("iphone", skripte=[SPERRE.replace("WAS", "getItem")])
    assert await seite.evaluate(SPERRE_WIRKT.replace("WAS", "getItem"))
    hinweis = await hinweis_da(seite)
    await seite.locator("#tippVerstanden").click()
    await expect(hinweis).to_be_hidden()
    await expect(seite.locator("#pager .card").first).to_be_visible()
    assert not seite.fehler, seite.fehler
    # Dasselbe beim Angebot des Browsers: „Später“ ohne schreibbaren Speicher, ohne Fehler und ohne prompt().
    seite = await tipp_seite["oeffnen"]("android", skripte=[SPERRE.replace("WAS", "setItem")])
    await angebot(seite)
    hinweis = await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    await seite.locator("#tippSpaeter").click()
    await expect(hinweis).to_be_hidden()
    await angebot(seite)
    await hinweis_weg(seite, 300)
    assert await seite.evaluate("promptAufrufe") == 0 and not seite.fehler, seite.fehler


async def test_seite_app_installieren_funktioniert_nach_dem_hinweis_wie_heute(tipp_seite):
    # AC-12: GIVEN `beforeinstallprompt` ist eingetroffen und die Person hat „Installieren“ im Hinweis getippt / WHEN
    # sie danach in den Einstellungen „App installieren“ öffnet / THEN steht dort wie heute der Hinweis auf das Menü
    # des Browsers, kein Knopf „Jetzt installieren“, `prompt()` wurde insgesamt einmal gerufen; auf iPhone-Safari
    # stehen dort nach „Verstanden“ weiter die drei Schritte; und GIVEN der Hinweis steht noch / WHEN die Person in den
    # Einstellungen „Jetzt installieren“ tippt / THEN ist `prompt()` einmal gerufen, und der Hinweis erscheint nach
    # dem Schließen des Dialogs nicht mehr.
    dialog_text = "#dlg .db p"
    # Nach „Installieren“ im Hinweis.
    seite = await tipp_seite["oeffnen"]("android")
    await angebot(seite)
    hinweis = await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    await seite.locator("#tippInstallieren").click()
    await expect(hinweis).to_be_hidden()
    await menue(seite, "App installieren")
    await expect(seite.locator("#dlg h2")).to_have_text("App installieren")
    await expect(seite.locator(dialog_text).first).to_have_text(TH_SONST)
    await expect(seite.locator("#einbauen")).to_have_count(0)
    assert "Jetzt installieren" not in await seite.locator("#dlg").inner_text()
    assert await seite.evaluate("promptAufrufe") == 1 and not seite.fehler
    # iPhone-Safari nach „Verstanden“: weiter die drei Schritte.
    seite = await tipp_seite["oeffnen"]("iphone")
    hinweis = await hinweis_da(seite)
    await seite.locator("#tippVerstanden").click()
    await expect(hinweis).to_be_hidden()
    await menue(seite, "App installieren")
    await expect(seite.locator(dialog_text).first).to_have_text("Das Event liegt dann wie eine App auf dem Home-Bildschirm.")
    await expect(seite.locator("#dlg ol.schritte li")).to_have_text(TH_SCHRITTE)
    assert not seite.fehler
    # Der Hinweis steht noch, die Person nimmt den Weg über die Einstellungen: ein prompt(), danach kein Hinweis mehr
    # (das Angebot ist verbraucht), und die Seite der Einstellungen setzt den Merker des Hinweises nicht.
    seite = await tipp_seite["oeffnen"]("android")
    await angebot(seite)
    hinweis = await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    await menue(seite, "App installieren")
    await expect(hinweis).to_be_hidden()
    await expect(seite.locator(dialog_text).first).to_have_text(
        "Das Event liegt dann wie eine App auf dem Startbildschirm und öffnet sich ohne Adresszeile.")
    await seite.locator("#einbauen", has_text="Jetzt installieren").click()
    await expect(seite.locator("#dlg")).to_be_hidden()
    await hinweis_weg(seite)
    assert await seite.evaluate("promptAufrufe") == 1
    assert await seite.evaluate(MERKER) is None and not seite.fehler


async def test_hinweis_auf_englisch(tipp_seite):
    # AC-13: GIVEN Idas Sprache ist Englisch / WHEN der Hinweis erscheint / THEN lauten die Texte auf dem iPhone „Paula
    # plant as an app“, der englische iPhone-Text und „Got it“, bei Angebot des Browsers der englische Android-Text,
    # „Later“ und „Install“.
    tipp_seite["planer"].person_aendern(tipp_seite["nr"], tipp_seite["personen"]["Ida"], {"sprache": "en"})
    seite = await tipp_seite["oeffnen"]("iphone")
    await expect(seite.locator("html")).to_have_attribute("lang", "en")
    hinweis = await hinweis_da(seite, TH_EN_IPHONE, (TH_EN_VERSTANDEN,), titel=TH_EN_TITEL)
    assert (await beobachtet(seite))["erster"] == {"titel": TH_EN_TITEL, "text": TH_EN_IPHONE, "knoepfe": [TH_EN_VERSTANDEN]}
    sichtbar = await hinweis.inner_text()
    assert not [w for w in (TH_TITEL, TH_VERSTANDEN, "Teilen") if w in sichtbar], sichtbar
    seite = await tipp_seite["oeffnen"]("android")
    await angebot(seite)
    hinweis = await hinweis_da(seite, TH_EN_ANDROID, (TH_EN_SPAETER, TH_EN_INSTALLIEREN), titel=TH_EN_TITEL)
    sichtbar = await hinweis.inner_text()
    assert not [w for w in (TH_TITEL, TH_SPAETER, TH_INSTALLIEREN, "Startbildschirm") if w in sichtbar], sichtbar
    await seite.locator("#tippInstallieren").click()
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate("promptAufrufe") == 1 and not seite.fehler


@pytest.mark.parametrize("dunkel", [False, True])
async def test_hinweis_zugaenglich_hell_und_dunkel(tipp_seite, dunkel):
    # AC-14: GIVEN der Hinweis auf dem iPhone und bei Angebot des Browsers, je hell und dunkel, auf Handybreite / WHEN
    # geprüft / THEN hat `#tipp` role="status"; „Verstanden“, „Später“ und „Installieren“ sind mindestens 44 px hoch;
    # axe meldet keinen Verstoß gegen color-contrast; die Seite rollt nicht seitlich; im HTML von `#tipp` steht kein
    # style="…".
    from axe_playwright_python.async_playwright import Axe
    for geraet, text, knoepfe in (("iphone", TH_IPHONE, (TH_VERSTANDEN,)), ("android", TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))):
        seite = await tipp_seite["oeffnen"](geraet, dunkel=dunkel)
        assert await seite.evaluate("matchMedia('(prefers-color-scheme: dark)').matches") is dunkel
        if geraet == "android":
            await angebot(seite)
        hinweis = await hinweis_da(seite, text, knoepfe)
        await expect(hinweis).to_have_attribute("role", "status")
        sichtbare = await hinweis.locator("button:visible").all()
        assert len(sichtbare) == len(knoepfe)
        for knopf in sichtbare:
            assert (await knopf.bounding_box())["height"] >= 44, (geraet, await knopf.inner_text())
        assert await axe(seite, "color-contrast") == [], geraet
        # Gegenprobe: axe hat die Texte und Knöpfe des Hinweises wirklich bewertet (nicht ausgelassen).
        ergebnis = await Axe().run(seite, options={"runOnly": {"type": "rule", "values": ["color-contrast"]}})
        bewertet = {str(z) for p in ergebnis.response["passes"] for n in p["nodes"] for z in n["target"]}
        erwartet = {"#tippTitel", "#tippText"} | {"#" + await k.get_attribute("id") for k in sichtbare}
        assert erwartet <= bewertet, (geraet, erwartet - bewertet)
        await kein_seitliches_rollen(seite)
        assert "style=" not in await seite.evaluate("document.querySelector('#tipp').outerHTML"), geraet
        assert not seite.fehler
        await seite.context.close()


@pytest.mark.parametrize("sprache", ["de", "en"])
@pytest.mark.parametrize("groesse", [(390, 844), (390, 560)])
async def test_hinweis_ueberdeckt_plus_knopf_und_kopfzeile_nie(tipp_seite, groesse, sprache):
    # AC-15: GIVEN der Hinweis (iPhone-Text und englischer Text, dazu die Variante mit zwei Knöpfen) / WHEN er in
    # 390 × 844 px und in 390 × 560 px angezeigt wird / THEN liegt seine Oberkante nicht über der Unterkante von
    # `header.top`, seine Unterkante nicht unter der Oberkante des Plus-Knopfes `#fab` (sichtbar) und nicht unter dem
    # Fenster, und die Knöpfe sind anklickbar (ein Tipp klappt ihn weg, der Plus-Knopf öffnet danach das Formular).
    deutsch = sprache == "de"
    if not deutsch:
        tipp_seite["planer"].person_aendern(tipp_seite["nr"], tipp_seite["personen"]["Ida"], {"sprache": "en"})
    faelle = (("iphone", TH_IPHONE if deutsch else TH_EN_IPHONE, (TH_VERSTANDEN if deutsch else TH_EN_VERSTANDEN,), "#tippVerstanden"),
              ("android", TH_ANDROID if deutsch else TH_EN_ANDROID,
               (TH_SPAETER, TH_INSTALLIEREN) if deutsch else (TH_EN_SPAETER, TH_EN_INSTALLIEREN), "#tippSpaeter"))
    for geraet, text, knoepfe, weg in faelle:
        seite = await tipp_seite["oeffnen"](geraet, groesse=groesse)
        if geraet == "android":
            await angebot(seite)
        hinweis = await hinweis_da(seite, text, knoepfe, titel=TH_TITEL if deutsch else TH_EN_TITEL)
        await expect(seite.locator("#fab")).to_be_visible()
        m = await seite.evaluate(MASSE_TIPP)
        assert m["fenster"] == groesse[1], (geraet, m)
        assert m["oben"] >= m["kopf"] - 0.5, (geraet, m)                 # überdeckt die Kopfzeile nicht
        assert m["fabHoehe"] > 0 and m["unten"] <= m["fab"] + 0.5, (geraet, m)  # überdeckt den Plus-Knopf nicht
        assert m["unten"] <= m["fenster"] + 0.5, (geraet, m)             # ragt nicht unter das Fenster
        assert len(m["knoepfe"]) == len(knoepfe), (geraet, m)
        for k in m["knoepfe"]:
            assert k["trifft"] and k["hoehe"] >= 44 and k["oben"] >= m["kopf"] - 0.5 and k["unten"] <= m["fenster"] + 0.5, (geraet, k, m)
        await kein_seitliches_rollen(seite)
        # Ein Tipp klappt ihn weg; der Plus-Knopf öffnet danach das Formular.
        await seite.locator(weg).click()
        await expect(hinweis).to_be_hidden()
        await seite.locator("#fab").click()
        await expect(seite.locator("#e-t")).to_be_visible()
        assert not seite.fehler
        await seite.context.close()


# ---- Feinschliff an den Hinweisen unten (Issue #35) ------------------------------------------------------------

# Zählt ab jetzt jede Änderung an `#tipp`: Kinder, Text und Attribute (auch ein gleich gebliebener Wert zählt).
TIPP_ZAEHLER = """() => { window.__tippGesetzt = 0;
  new MutationObserver(liste => { window.__tippGesetzt += liste.length; }).observe(document.querySelector('#tipp'),
    { subtree: true, childList: true, characterData: true, attributes: true }); }"""
ANMELDUNG_HAENGT = "navigator.serviceWorker.register = () => new Promise(() => {})"
# Zählt ab jetzt die Fragen nach der Kennung an jeden Helfer.
KENNUNG_ZAEHLER = """() => { window.__kennungFragen = 0; const echt = ServiceWorker.prototype.postMessage;
  ServiceWorker.prototype.postMessage = function (nachricht, ...rest) {
    if (nachricht?.typ === 'kennung') window.__kennungFragen++;
    return echt.call(this, nachricht, ...rest); }; }"""


async def test_sichtbarer_app_hinweis_wird_nicht_neu_gesetzt(tipp_seite):
    # AC-01: GIVEN der Hinweis `#tipp` ist sichtbar / WHEN ein zweites `beforeinstallprompt` oder `appinstalled`
    # eintrifft oder im Schnellfeld Leerzeichen getippt werden / THEN wird an `#tipp` nichts gesetzt (ein
    # Vorleseprogramm sagte ihn sonst erneut an).
    seite = await tipp_seite["oeffnen"]("android")
    await angebot(seite)
    await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    await seite.evaluate(TIPP_ZAEHLER)
    await angebot(seite)  # zweites Angebot des Browsers
    await seite.locator("#pager .quick").first.press_sequentially("  ")
    await seite.wait_for_timeout(300)
    assert await seite.evaluate("window.__tippGesetzt") == 0
    await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    assert not seite.fehler
    await seite.context.close()
    seite = await tipp_seite["oeffnen"]("iphone")
    await hinweis_da(seite)
    await seite.evaluate(TIPP_ZAEHLER)
    await seite.evaluate("dispatchEvent(new Event('appinstalled'))")
    await seite.locator("#pager .quick").first.press_sequentially("  ")
    await seite.wait_for_timeout(300)
    assert await seite.evaluate("window.__tippGesetzt") == 0
    await hinweis_da(seite)
    # AC-02: Weicht der Wert ab (das Angebot des Browsers trifft ein), wird er gesetzt.
    await angebot(seite)
    await hinweis_da(seite, TH_ANDROID, (TH_SPAETER, TH_INSTALLIEREN))
    assert await seite.evaluate("window.__tippGesetzt") > 0 and not seite.fehler


async def test_notizen_wechseln_mit_der_sprache_ohne_neuladen(versionen, planer):
    # AC-03: GIVEN eine Version mit drei neuen Notizen wartet, der Hinweis ist deutsch / WHEN Idas Sprache auf Englisch
    # gestellt wird und die App nachzieht / THEN zeigen Hinweis und Einstellungen ohne Neuladen die englischen Notizen.
    seite, ausliefern = versionen
    fehler = []
    seite.on("pageerror", lambda f: fehler.append(str(f)))
    drei = probe_notizen(hoechste_notiz(), 3)
    await version_wartet(seite, ausliefern, "Lamm-Lampe", drei)
    await expect(seite.locator("#neuKurz li")).to_have_text(saetze(drei))
    geladen = await seite.evaluate("performance.timeOrigin")
    nr = planer.event_zu_schluessel(seite.url.rstrip("/").rsplit("/", 1)[1])
    ida = next(p["id"] for p in planer.personen(nr) if p["name"] == "Ida")
    planer.person_aendern(nr, ida, {"sprache": "en"})
    await expect(seite.locator("html")).to_have_attribute("lang", "en", timeout=NACHZIEHEN_MS)
    knopf = seite.locator("#neuMehrKnopf")
    await expect(seite.locator("#neuTitel")).to_have_text("New version available: Lamm-Lampe")
    await expect(seite.locator("#neuSatz")).to_have_text("3 updates at once:")
    await expect(seite.locator("#neuKurz li")).to_have_text(saetze(drei, "en"))
    await expect(seite.locator("#neu button")).to_have_text(["More info", "Later", "Update"])
    await knopf.click()
    await expect(knopf).to_have_text("Less")
    await expect(seite.locator("#neuMehr li")).to_have_text([p for _, punkte in gruppen(drei, "en") for p in punkte])
    # Der Block in den Einstellungen zeigt dieselben Notizen.
    await seite.click("#meBtn")  # nicht `versionsblock()`: das erwartet die deutsche Überschrift
    await expect(seite.locator("#dlg h2")).to_have_text("Settings")
    await expect(seite.locator("#versionSatz")).to_have_text("3 updates at once:")
    await expect(seite.locator("#versionBlock li")).to_have_text(saetze(drei, "en"))
    assert await seite.evaluate("performance.timeOrigin") == geladen, "die Seite wurde neu geladen"
    assert fehler == []


async def test_spaete_kennung_zeigt_die_notizen_doch_noch(versionen):
    # AC-04: GIVEN die wartende Version antwortet auf `kennung` erst nach der Zeitgrenze von 1 s / WHEN der Hinweis
    # erscheint / THEN zeigt er kurz darauf die Notiz statt dauerhaft den Standardsatz.
    seite, ausliefern = versionen
    fehler = []
    seite.on("pageerror", lambda f: fehler.append(str(f)))
    h = hoechste_notiz()
    eine = probe_notizen(h, 1)
    await version_wartet(seite, ausliefern, "Lamm-Lampe", eine, kennung_nach_ms=1600)
    await expect(seite.locator("#neuSatz")).to_have_text(saetze(eine)[0], timeout=10000)
    await expect(seite.locator("#neuMehrKnopf")).to_have_text(N_MEHR)
    # AC-05: Ein Helfer, der nie antwortet, bleibt beim Standardsatz und wird nur einmal gefragt.
    await seite.evaluate(KENNUNG_ZAEHLER)
    await version_wartet(seite, ausliefern, "Lamm-Leiter", probe_notizen(h, 2), ohne_kennung=True)
    await expect(seite.locator("#neuSatz")).to_have_text(N_STANDARD)
    await seite.locator("#pager .quick").first.press_sequentially("   ")  # zeichnet den Hinweis dreimal neu
    await seite.wait_for_timeout(1500)
    await expect(seite.locator("#neuSatz")).to_have_text(N_STANDARD)
    assert await seite.evaluate("window.__kennungFragen") == 1
    assert fehler == []


async def test_hinweis_kommt_auch_wenn_die_anmeldung_des_helfers_haengt(tipp_seite):
    # AC-06: GIVEN iPhone-Safari, Ida gewählt, und die Anmeldung des Helfers liefert nie ein Ergebnis / WHEN der Plan
    # gezeichnet ist / THEN wartet der Hinweis erst (eine wartende Version ginge vor) und erscheint nach der Zeitgrenze.
    seite = await tipp_seite["oeffnen"]("iphone", skripte=[ANMELDUNG_HAENGT])
    await hinweis_weg(seite, 2000)
    await expect(seite.locator("#tipp")).to_be_visible(timeout=12000)
    await hinweis_da(seite)
    assert (await beobachtet(seite))["erster"] == {"titel": TH_TITEL, "text": TH_IPHONE, "knoepfe": [TH_VERSTANDEN]}
    assert not seite.fehler, seite.fehler


# ---- Abgelegte App auf dem iPhone (Issue #27) ------------------------------------------------------------------------

# Auf dem iPhone sagt `navigator.standalone`, dass die App vom Home-Bildschirm läuft (kein anderer Browser kennt es).
STANDALONE = "Object.defineProperty(Navigator.prototype, 'standalone', { get: () => true, configurable: true })"
APPLE_GERAETE = ("iphone", "iphone-chrome", "ipad")  # auch das iPad kennt `navigator.standalone`
HOEHE_FEHLT = "document.documentElement.style.getPropertyValue('--hoehe-fehlt')"
# Der Wert nach zwei Bildwechseln: Bis dahin hat die Seite auf eine Größenänderung reagiert, falls sie es tut.
HOEHE_FEHLT_DANACH = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(%s))))" % HOEHE_FEHLT
UNTERKANTEN = """() => Object.fromEntries(['#fab', '#meldung', '#probe'].map(
  s => [s, document.querySelector(s).getBoundingClientRect().bottom]))"""
PLUS_UNTEN = "document.querySelector('#fab').getBoundingClientRect().bottom"
ROLLEN_SCHUTZ = """() => [document.documentElement, document.body].map(e => {
  const s = getComputedStyle(e); return [s.overscrollBehaviorY, s.overscrollBehaviorX]; })"""


@pytest.fixture(params=["chromium", "webkit"])
async def abgelegt(request, aiohttp_server, planer):
    """Dienst mit Beispiel-Event und `oeffnen`, das die App in Chromium oder WebKit als ein Gerät aus `GERAETE` zeigt:
    als abgelegte App (`als_app`; auf dem iPhone meldet dann auch `navigator.standalone` wahr) oder im Browser-Tab,
    mit Ida als gewählter Person, ohne den Installier-Hinweis, mit `schaerfe` Bildpunkten je CSS-Pixel."""
    daten = beispiel.anlegen(planer)
    server = await aiohttp_server(app_bauen(Einstellungen(daten=":memory:"), planer))
    schluessel = daten["event"]["schluessel"]
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=os.environ.get("PAULA_CHROMIUM") or None)
                   if request.param == "chromium" else p.webkit.launch())

        async def oeffnen(geraet="iphone", als_app=True, groesse=HANDY, dunkel=False, schaerfe=1):
            agent, plattform, punkte, beruehrung = GERAETE[geraet]
            kontext = await b.new_context(
                viewport={"width": groesse[0], "height": groesse[1]}, locale="de-DE", timezone_id="Europe/Berlin",
                color_scheme="dark" if dunkel else "light", user_agent=agent, has_touch=beruehrung,
                device_scale_factor=schaerfe)
            merk = '{"ich": %d}' % daten["personen"]["Ida"]
            vorweg = [f"if(!localStorage.getItem('paula.{schluessel}'))localStorage.setItem('paula.{schluessel}', '{merk}')",
                      "localStorage.setItem('paula.installhinweis', '1')", ERLAUBNIS % "default", geraet_skript(plattform, punkte),
                      *([ALS_APP] if als_app else []), *([STANDALONE] if als_app and geraet in APPLE_GERAETE else [])]
            for skript in vorweg:
                await kontext.add_init_script(skript)
            seite = await kontext.new_page()
            await seite.clock.set_fixed_time(daten["heute"] + "T10:00:00")
            seite.fehler = []
            seite.on("pageerror", lambda f: seite.fehler.append(str(f)))
            await seite.goto(f"http://{server.host}:{server.port}/e/{schluessel}")
            await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
            assert await seite.evaluate("[navigator.userAgent, navigator.platform, navigator.standalone === true]") == [
                agent, plattform, als_app and geraet in APPLE_GERAETE]
            return seite

        yield oeffnen
        await b.close()


async def warten_bis(seite, ausdruck, ms=5000):
    """Wartet, bis der Ausdruck in der Seite wahr ist. `wait_for_function` geht hier nicht: Es fragt wiederholt mit
    `eval` nach, und das verbietet die Inhaltsrichtlinie der Seite."""
    for _ in range(ms // 50):
        if await seite.evaluate(ausdruck):
            return
        await seite.wait_for_timeout(50)
    raise AssertionError(f"Nach {ms} ms noch nicht wahr: {ausdruck}")


async def unteres_zeigen(seite):
    """Macht alles Untere sichtbar: Plus-Knopf (steht schon), eine Meldung und einen Probe-Hinweis. Der Probe-Hinweis
    prüft die Regel `.neu`; die echten Hinweise `#neu` und `#tipp` blendet die App selbst ein und aus."""
    await seite.evaluate("""() => { const m = document.querySelector('#meldung'); m.textContent = 'Probe'; m.showPopover();
      document.body.insertAdjacentHTML('beforeend', '<div class="neu" id="probe">Probe</div>'); }""")
    await expect(seite.locator("#fab")).to_be_visible()
    await expect(seite.locator("#meldung")).to_be_visible()
    await expect(seite.locator("#probe")).to_be_visible()


async def hoehe(seite, breite, hoch, erwartet):
    """Das Fenster meldet eine neue Größe; sobald die Seite davon erfahren hat (`resize`, in WebKit erst nach einigen
    Bildwechseln), steht `--hoehe-fehlt` auf dem erwarteten Wert. Der Lauscher hier kommt nach dem der App an die Reihe."""
    await seite.evaluate("""() => { window.__gemeldet = false;
      addEventListener('resize', () => { window.__gemeldet = true; }, { once: true }); }""")
    await seite.set_viewport_size({"width": breite, "height": hoch})
    await warten_bis(seite, "window.__gemeldet === true")
    assert await seite.evaluate(HOEHE_FEHLT) == erwartet
    assert await seite.evaluate("[innerWidth, innerHeight]") == [breite, hoch]


async def test_als_app_auf_dem_iphone_bleibt_unteres_unten(abgelegt):
    # AC-01: GIVEN Paula als abgelegte App auf dem iPhone, Fenster 390 × 844 / WHEN das Fenster bei gleicher Breite
    # 60 px weniger Höhe meldet und kein Eingabefeld den Fokus hat / THEN ist `--hoehe-fehlt` `60px`, und die
    # Unterkanten von Plus-Knopf, Meldung und Hinweis liegen dort, wo sie vorher lagen.
    seite = await abgelegt()
    await unteres_zeigen(seite)
    vorher = await seite.evaluate(UNTERKANTEN)
    assert vorher == {"#fab": 844 - 18, "#meldung": 844 - 20, "#probe": 844 - 88}
    assert await seite.evaluate(HOEHE_FEHLT_DANACH) == "0px"
    await expect(seite.locator("[data-hoehe-anker]")).to_have_count(1)
    await hoehe(seite, 390, 784, "60px")
    nachher = await seite.evaluate(UNTERKANTEN)
    for wer, unten in vorher.items():
        assert abs(nachher[wer] - unten) <= 0.5, (wer, unten, nachher[wer])
    assert await seite.evaluate("innerHeight") == 784
    assert not seite.fehler, seite.fehler


async def test_als_app_auf_dem_iphone_bleibt_unteres_bei_offener_tastatur_ueber_ihr(abgelegt):
    # AC-02: GIVEN der Zustand aus AC-01 / WHEN ein Textfeld den Fokus bekommt / THEN ist `--hoehe-fehlt` `0px` (die
    # Tastatur ist wirklich offen, der Plus-Knopf steht 60 px höher); nach dem Verlassen des Felds wieder `60px`.
    seite = await abgelegt()
    await hoehe(seite, 390, 784, "60px")
    assert await seite.evaluate(PLUS_UNTEN) == 844 - 18
    feld = seite.locator("#pager .quick:visible").first  # das Schnellfeld des Tags, auf dem Handy sichtbar
    await feld.focus()
    await warten_bis(seite, f"{HOEHE_FEHLT} === '0px'")
    assert await seite.evaluate(PLUS_UNTEN) == 784 - 18
    await feld.blur()
    await warten_bis(seite, f"{HOEHE_FEHLT} === '60px'")
    assert await seite.evaluate(PLUS_UNTEN) == 844 - 18
    # Ein Knopf ist kein Eingabefeld: Mit ihm im Fokus bleibt der Ausgleich.
    await seite.locator("#meBtn").focus()
    assert await seite.evaluate(HOEHE_FEHLT_DANACH) == "60px"
    assert not seite.fehler, seite.fehler


async def test_als_app_auf_dem_iphone_uebernimmt_drehen_keine_hoehe(abgelegt):
    # AC-03: GIVEN Paula als abgelegte App auf dem iPhone im Hochformat gemessen / WHEN das Fenster 844 × 390 meldet /
    # THEN ist `--hoehe-fehlt` `0px`; zurück im Hochformat gilt wieder dessen eigenes Maximum.
    seite = await abgelegt()
    assert await seite.evaluate(HOEHE_FEHLT_DANACH) == "0px"
    await hoehe(seite, 844, 390, "0px")
    await hoehe(seite, 390, 844, "0px")
    await hoehe(seite, 390, 784, "60px")
    await hoehe(seite, 844, 390, "0px")
    assert not seite.fehler, seite.fehler


async def test_als_app_auf_dem_iphone_merkt_die_groesste_hoehe_je_breite(abgelegt):
    # AC-05: GIVEN die Messwerte 798, dann 859 bei Breite 394 (umgekehrte Reihenfolge) / THEN bleibt 859 gemerkt
    # (Fehlbetrag 61, sobald wieder 798 kommt); eine Messung mit 0 ändert nichts.
    seite = await abgelegt(groesse=(394, 798))
    assert await seite.evaluate(HOEHE_FEHLT_DANACH) == "0px"
    await hoehe(seite, 394, 859, "0px")
    await hoehe(seite, 394, 798, "61px")
    # Breite 0 (kommt im Hintergrund vor) ist keine Messung: Der Wert bleibt.
    await seite.evaluate("""() => { window.__breite = Object.getOwnPropertyDescriptor(window, 'innerWidth');
      Object.defineProperty(window, 'innerWidth', { get: () => 0, configurable: true });
      dispatchEvent(new Event('resize')); }""")
    assert await seite.evaluate("innerWidth") == 0
    assert await seite.evaluate(HOEHE_FEHLT_DANACH) == "61px"
    await seite.evaluate("Object.defineProperty(window, 'innerWidth', window.__breite)")
    assert await seite.evaluate("innerWidth") == 394
    # Unterkante 0 ebenso.
    await seite.evaluate("""() => { const anker = document.querySelector('[data-hoehe-anker]');
      anker.getBoundingClientRect = () => ({ bottom: 0 });
      dispatchEvent(new Event('resize')); }""")
    assert await seite.evaluate(HOEHE_FEHLT_DANACH) == "61px"
    await seite.evaluate("delete document.querySelector('[data-hoehe-anker]').getBoundingClientRect")
    # Danach wird wieder gemessen: Die volle Höhe ergibt 0.
    await hoehe(seite, 394, 859, "0px")
    await hoehe(seite, 394, 798, "61px")
    assert not seite.fehler, seite.fehler


@pytest.mark.parametrize("geraet, als_app", [("iphone", False), ("android", True), ("computer", True), ("ipad", True)])
async def test_ohne_iphone_als_app_gibt_es_keinen_hoehenausgleich(abgelegt, geraet, als_app):
    # AC-04: GIVEN (a) ein iPhone im Browser-Tab, (b) ein Android-Gerät oder Computer als abgelegte App / WHEN das
    # Fenster kleiner wird / THEN ist `--hoehe-fehlt` nicht gesetzt, kein Anker im Dokument, und der Plus-Knopf folgt
    # dem Fenster wie heute.
    seite = await abgelegt(geraet=geraet, als_app=als_app)
    await expect(seite.locator("#fab")).to_be_visible()
    assert await seite.evaluate(PLUS_UNTEN) == 844 - 18
    await hoehe(seite, 390, 784, "")
    await expect(seite.locator("[data-hoehe-anker]")).to_have_count(0)
    assert await seite.evaluate(PLUS_UNTEN) == 784 - 18
    assert not seite.fehler, seite.fehler


@pytest.mark.parametrize("geraet", ["android", "iphone"])
async def test_als_app_laesst_sich_die_seite_nicht_ueberrollen(abgelegt, geraet):
    # AC-06: GIVEN Paula als abgelegte App / THEN haben `html` und `body` `overscroll-behavior-y: none` und
    # `overscroll-behavior-x: auto`, das Brett rollt waagerecht, die Seite senkrecht.
    seite = await abgelegt(geraet=geraet)
    assert await seite.evaluate(ROLLEN_SCHUTZ) == [["none", "auto"], ["none", "auto"]]
    assert await seite.evaluate("document.documentElement.classList.contains('als-app')") is True
    await seite.set_viewport_size({"width": 390, "height": 500})
    # Auf dem Handy steht die Tagesansicht: Dort rollt statt `#board` der Blätterbereich `#pager` waagerecht (Tag für
    # Tag). Geprüft wird der sichtbare der beiden.
    wer = await seite.evaluate("""() => { const e = [...document.querySelectorAll('#board, #pager')].find(x => x.getClientRects().length);
      e.scrollBy({ left: e.clientWidth, behavior: 'instant' }); return e.id; }""")
    assert wer == "pager"
    await warten_bis(seite, "document.getElementById('pager').scrollLeft > 0")
    assert await seite.evaluate("document.documentElement.scrollHeight > innerHeight + 100")
    await seite.evaluate("scrollTo(0, 200)")
    await warten_bis(seite, "scrollY > 0")
    assert not seite.fehler, seite.fehler


async def test_im_tab_bleibt_das_ueberrollen_wie_es_ist(abgelegt):
    # AC-06: GIVEN Paula im Browser-Tab / THEN ist `overscroll-behavior` an `html` und `body` in beiden Richtungen
    # `auto` („zum Neuladen herunterziehen“ bleibt), und `html` trägt die Klasse `als-app` nicht.
    seite = await abgelegt(als_app=False)
    assert await seite.evaluate(ROLLEN_SCHUTZ) == [["auto", "auto"], ["auto", "auto"]]
    assert await seite.evaluate("document.documentElement.classList.contains('als-app')") is False
    assert not seite.fehler, seite.fehler


async def haken_messen(seite, schaerfe):
    """Fotografiert das erste angehakte Kästchen der offenen Seite der Einstellungen mit 5 px Rand ringsum und zählt
    die Bildpunkte, die um mehr als 12 je Farbkanal vom Hintergrund (Eckpunkt des Fotos) abweichen: (Anzahl im
    Kästchen, Liste der abweichenden außerhalb in CSS-px relativ zur linken oberen Ecke des Kästchens, Maße des
    Kästchens). Das Kästchen hat 1 CSS-px Spielraum (Kantenglättung)."""
    kasten = seite.locator("#dlg .sw input:checked").first
    await kasten.scroll_into_view_if_needed()
    links, oben, rechts, unten = await kasten.evaluate(
        "e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }")
    x0, y0, x1, y1 = math.floor(links) - 5, math.floor(oben) - 5, math.ceil(rechts) + 5, math.ceil(unten) + 5
    foto = await seite.screenshot(clip={"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}, animations="disabled")
    breite, hoch, zeilen = bild.lesen(foto)
    assert (breite, hoch) == ((x1 - x0) * schaerfe, (y1 - y0) * schaerfe)
    grund, innen, aussen = zeilen[0][0], 0, []
    for y, zeile in enumerate(zeilen):
        cy = y0 + (y + 0.5) / schaerfe
        for x, farbe in enumerate(zeile):
            if max(abs(farbe[k] - grund[k]) for k in range(3)) <= 12:
                continue
            cx = x0 + (x + 0.5) / schaerfe
            if links - 1 <= cx <= rechts + 1 and oben - 1 <= cy <= unten + 1:
                innen += 1
            else:
                aussen.append((cx - links, cy - oben))
    return innen, aussen, (rechts - links, unten - oben)


def haken_befund(wo, aussen, masse):
    """Die Meldung für Bildpunkte außerhalb des Kästchens: Anzahl und umschließendes Rechteck."""
    if not aussen:
        return ""
    xs, ys = [p[0] for p in aussen], [p[1] for p in aussen]
    return (f"{wo}: {len(aussen)} Bildpunkte außerhalb des Kästchens ({masse[0]:g} × {masse[1]:g} CSS-px) weichen vom "
            f"Hintergrund ab; umschließendes Rechteck in CSS-px ab der linken oberen Ecke des Kästchens: "
            f"x {min(xs):.2f} bis {max(xs):.2f}, y {min(ys):.2f} bis {max(ys):.2f}")


@pytest.mark.parametrize("dunkel", [False, True], ids=["hell", "dunkel"])
async def test_haken_liegt_im_kaestchen(abgelegt, dunkel):
    # AC-08: GIVEN „Kalender abonnieren“ und „Arten“, hell und dunkel, in WebKit mit iPhone-Profil und in Chromium /
    # WHEN ein Haken gesetzt ist / THEN weicht außerhalb des Kästchens (1 px Spielraum) kein Bildpunkt vom Hintergrund
    # ab; die Prüfung schlägt an, wenn künstlich über den Rand gezeichnet wird (Positivkontrolle).
    seite = await abgelegt(als_app=False, dunkel=dunkel, schaerfe=3)
    for wo in ("Kalender abonnieren", "Arten"):
        if wo == "Arten":
            await seite.reload()
            await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
            await menue(seite, wo)
        else:
            await kalender_seite(seite)
        await expect(seite.locator("#dlg .sw input:checked").first).to_be_visible()
        innen, aussen, masse = await haken_messen(seite, 3)
        assert masse == (20, 20), (wo, masse)
        assert innen > 0, f"{wo}: Im Kästchen ist nichts gezeichnet"
        assert not aussen, haken_befund(wo, aussen, masse)
        # Positivkontrolle: Ein Rahmen außen um das Kästchen wird von derselben Prüfung gefunden.
        # (Die Regel kommt ins vorhandene Stilblatt: Ein eigenes <style> lässt die Inhaltsrichtlinie der Seite nicht zu.)
        await seite.evaluate("""() => { const blatt = document.styleSheets[0];
          blatt.insertRule('#dlg .sw input{outline:3px solid red;outline-offset:0}', blatt.cssRules.length); }""")
        _, kontrolle, _ = await haken_messen(seite, 3)
        assert kontrolle and "außerhalb des Kästchens" in haken_befund(wo, kontrolle, masse), wo
    assert not seite.fehler, seite.fehler


# ---- Eigenes Event ohne Admin: Seite /neu (Issue #39) --------------------------------------------------------------
# Spec: docs/specs/feature/freunde-einladen-neu.md (Tests 9 bis 11). Alle Angaben sind erfunden.

async def neu_ausfuellen(seite, titel, erster, letzter, name, email="", deutsch=True):
    felder = (("Wie heißt das Event?", "Erster Tag", "Letzter Tag", "Dein Name", "E-Mail-Adresse (freiwillig)") if deutsch
              else ("What is the event called?", "First day", "Last day", "Your name", "Email address (optional)"))
    for feld, wert in zip(felder, (titel, erster, letzter, name, email)):
        if wert:
            await seite.get_by_label(feld, exact=True).fill(wert)


@pytest.mark.parametrize("groesse", [HANDY, DESKTOP])
async def test_neu_event_anlegen_und_oeffnen(ohne_event, groesse):
    # AC-01/AC-08: GIVEN ein Browser ohne gemerktes Event, Deutsch / WHEN /neu ausgefüllt und „Event anlegen“ getippt
    # wird / THEN öffnet sich /e/<schluessel>, die gewählte Person ist der Name, das Blatt „‹Titel› ist angelegt“ steht
    # genau einmal da (nach dem Neuladen nicht mehr), und die Seite rollt nicht seitlich.
    planer = ohne_event["planer"]
    seite = await ohne_event["oeffnen"]("/neu", groesse=groesse)
    await expect(seite.get_by_role("heading", name="Dein eigenes Event")).to_be_visible()
    await expect(seite.get_by_text("Ein Urlaub, ein Fest, ein Umzug: Hier legst du es an.", exact=False)).to_be_visible()
    await expect(seite.get_by_text("Damit kannst du dir den Link später noch einmal schicken lassen.", exact=False)).to_be_visible()
    await expect(seite.get_by_label("E-Mail-Adresse (freiwillig)", exact=True)).to_have_attribute("type", "email")
    await kein_seitliches_rollen(seite)
    assert "style=" not in await seite.content()
    await neu_ausfuellen(seite, "Sommerfest am See", "2027-07-02", "2027-07-04", "Mara", "Mara@Beispiel.example")
    await seite.get_by_role("button", name="Event anlegen").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Sommerfest am See ist angelegt")
    neu = next(e for e in planer.events() if e["titel"] == "Sommerfest am See")
    assert seite.url.endswith("/e/" + neu["schluessel"])
    [mara] = planer.personen(neu["id"])
    assert mara["name"] == "Mara" and neu["anleger"] == mara["id"] and neu["hat_email"]
    gemerkt = await seite.evaluate(f"JSON.parse(localStorage.getItem('paula.{neu['schluessel']}'))")
    assert gemerkt["ich"] == mara["id"]
    await expect(seite.locator("#link")).to_have_text(seite.url)
    await seite.click("#dlg .x")
    await expect(seite.locator(".ev h1")).to_have_text("Sommerfest am See")
    await seite.reload()
    await expect(seite.locator(".ev h1")).to_have_text("Sommerfest am See")
    await expect(seite.locator("#dlg")).to_be_hidden()  # das Blatt kommt nur einmal, und „Wer bist du?“ gar nicht
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


async def test_neu_auf_englisch_mit_leerem_letzten_tag(ohne_event):
    # AC-01/AC-07: GIVEN ein Browser mit Sprache Englisch / WHEN /neu geöffnet und mit leerem „Last day“ gesendet wird /
    # THEN stehen alle Texte englisch, der letzte Tag ist der erste, und das Event öffnet sich.
    planer = ohne_event["planer"]
    seite = await ohne_event["oeffnen"]("/neu", sprache="en-GB")
    await expect(seite.get_by_role("heading", name="Your own event")).to_be_visible()
    await expect(seite.get_by_text("A holiday, a party, a move: create it here.", exact=False)).to_be_visible()
    await expect(seite.get_by_text("Nobody else sees it.", exact=False)).to_be_visible()
    await neu_ausfuellen(seite, "Garden party", "2027-06-12", "", "Mara", deutsch=False)
    await seite.get_by_role("button", name="Create event").click()
    await expect(seite.locator("#dlg h2")).to_have_text(re.compile(r"^Garden party"))
    neu = next(e for e in planer.events() if e["titel"] == "Garden party")
    assert neu["tage"] == ["2027-06-12"] and neu["sprache"] == "en" and not neu["hat_email"]
    assert seite.url.endswith("/e/" + neu["schluessel"])
    assert not seite.fehler


async def test_neu_bremse_zeigt_ihre_meldung(ohne_event):
    # AC-09: GIVEN die Bremse ist voll / WHEN gesendet wird / THEN steht „Gerade zu viele neue Events. Bitte später noch
    # einmal.“ im Fehlerabsatz, die Eingaben bleiben stehen, und der Knopf ist wieder frei.
    from paula.dienst import BREMSEN

    ohne_event["server"].app[BREMSEN]["neu_gesamt"].anzahl = 0
    planer = ohne_event["planer"]
    vorher = len(planer.events())
    seite = await ohne_event["oeffnen"]("/neu")
    await neu_ausfuellen(seite, "Sommerfest am See", "2027-07-02", "2027-07-04", "Mara")
    await seite.get_by_role("button", name="Event anlegen").click()
    await expect(seite.get_by_role("alert")).to_have_text("Gerade zu viele neue Events. Bitte später noch einmal.")
    await expect(seite.get_by_label("Wie heißt das Event?", exact=True)).to_have_value("Sommerfest am See")
    await expect(seite.get_by_label("Dein Name", exact=True)).to_have_value("Mara")
    await expect(seite.get_by_role("button", name="Event anlegen")).to_be_enabled()
    assert len(planer.events()) == vorher and seite.url.endswith("/neu")
    assert not seite.fehler
# ---- Infoseite (Issue #40) -------------------------------------------------------------------------------------------
# Die Startseite „Was ist Paula?“; Nummern (AC-…) aus docs/specs/feature/infoseite-was-ist-paula.md. Erfundene Daten.

INFO_H2 = {"de": ["So funktioniert Paula", "So sieht Paula aus", "Beispiele aus dem Gespräch mit Claude", "So fängst du an"],
           "en": ["How Paula works", "What Paula looks like", "Examples from a conversation with Claude", "How to start"]}
INFO_GESPRAECHE = [("Was steht heute an?", "Ida", 4), ("Etwas eintragen", "Tom", 4), ("Was ist noch offen?", "Karl", 2)]
# Gemerkte Events eines Geräts, das schon zwei (erfundene) Events geöffnet hat.
GEMERKT = json.dumps([{"s": "weihnacht", "titel": "Weihnachtstage", "von": "2026-12-23", "bis": "2026-12-27"},
                      {"s": "silvester", "titel": "Silvester am See", "von": "2026-12-31", "bis": "2027-01-01"}])
# Alle Überschriften der Seite in ihrer Reihenfolge, mit Ebene.
UEBERSCHRIFTEN = "[...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => [Number(h.tagName[1]), h.textContent.trim()])"


@pytest.fixture
async def infoseite(aiohttp_server, planer, browser):
    """Dienst mit Beispiel-Event; `oeffnen` zeigt die Startadresse in einer Sprache, Größe und Helligkeit."""
    beispiel.anlegen(planer)
    server = await aiohttp_server(app_bauen(Einstellungen(daten=":memory:"), planer))
    basis = f"http://{server.host}:{server.port}"

    async def oeffnen(pfad="/", groesse=HANDY, sprache="de-DE", dunkel=False, speicher=None, vorher=None):
        kontext = await browser.new_context(viewport={"width": groesse[0], "height": groesse[1]}, locale=sprache,
                                            color_scheme="dark" if dunkel else "light", has_touch=groesse[0] < 1100)
        for schluessel, wert in (speicher or {}).items():
            await kontext.add_init_script(f"localStorage.setItem({json.dumps(schluessel)}, {json.dumps(wert)})")
        if vorher:
            await kontext.add_init_script(vorher)
        seite = await kontext.new_page()
        seite.fehler = []
        seite.on("pageerror", lambda f: seite.fehler.append(str(f)))
        seite.on("console", lambda m: seite.fehler.append(m.text) if m.type == "error" else None)
        await seite.goto(basis + pfad)
        await expect(seite.locator("h1")).not_to_have_text("")  # die Texte sind geladen
        await expect(seite.locator("ol > li")).to_have_count(4)
        return seite

    return {"oeffnen": oeffnen, "basis": basis}


def zu_deinen_events(seite, sprache="de"):
    return seite.get_by_role("link", name={"de": "Zu deinen Events", "en": "To your events"}[sprache], exact=True)


async def lage(locator):
    return await locator.evaluate("e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }")


async def test_infoseite_hat_den_aufbau(infoseite):
    # AC-07: GIVEN ein Gerät ohne gemerktes Event, Deutsch, Handybreite / WHEN / geöffnet ist / THEN Kopf mit
    # „Link verloren?“, eine h1, dann die vier Karten in Reihenfolge und der Fuß; kein Knopf „Zu deinen Events“.
    seite = await infoseite["oeffnen"]()
    assert seite.url.rstrip("/") == infoseite["basis"]  # keine Weiterleitung
    await expect(seite).to_have_title("Was ist Paula?")
    await expect(seite.locator("html")).to_have_attribute("lang", "de")
    await expect(seite.locator("h1")).to_have_count(1)
    await expect(seite.locator("h1")).to_have_text("Was ist Paula?")
    await expect(seite.get_by_text("Paula plant", exact=True).first).to_be_visible()
    await expect(seite.get_by_text(INFO_KEIN_LINK["de"], exact=True)).to_be_visible()
    ueberschriften = await seite.evaluate(UEBERSCHRIFTEN)
    assert [t for e, t in ueberschriften if e == 2] == INFO_H2["de"], ueberschriften
    # Unter „So funktioniert Paula“ neun Kacheln, unter den Gesprächen drei Überschriften.
    zwischen = {}
    aktuell = None
    for ebene, text in ueberschriften:
        if ebene == 2:
            aktuell = text
        elif ebene == 3:
            zwischen.setdefault(aktuell, []).append(text)
    assert len(zwischen.get("So funktioniert Paula", [])) == 9, zwischen
    assert zwischen["So funktioniert Paula"][0] == "Ein Plan je Event" and zwischen["So funktioniert Paula"][8] == "Mit Claude verbinden"
    assert zwischen.get("Beispiele aus dem Gespräch mit Claude") == [g[0] for g in INFO_GESPRAECHE], zwischen
    await expect(seite.locator("figure img")).to_have_count(4)
    schritte = seite.locator("ol > li")
    await expect(schritte).to_have_count(4)
    await expect(schritte.first).to_have_text(INFO_SCHRITT_1["de"])
    # „Link verloren?“ oben (über der h1) und unten (unter den Schritten), beide auf /link.
    links = seite.get_by_role("link", name="Link verloren?", exact=True)
    await expect(links).to_have_count(2)
    for i in range(2):
        assert (await links.nth(i).get_attribute("href")) == "/link"
    assert (await lage(links.first))[3] <= (await lage(seite.locator("h1")))[1]
    assert (await lage(links.last))[1] >= (await lage(schritte.last))[3]
    await expect(seite.get_by_role("link", name="Deutsch", exact=True)).to_be_visible()
    await expect(seite.get_by_role("link", name="English", exact=True)).to_be_visible()
    await expect(zu_deinen_events(seite)).to_have_count(0)
    await expect(seite.get_by_text("Entwurf")).to_have_count(0)
    assert not seite.fehler


async def test_infoseite_gespraeche_als_sprechblasen(infoseite):
    # AC-08: GIVEN die Gespräche / WHEN gezeichnet / THEN Zeile 1 und 3 Person rechts mit Etikett, 2 und 4 Claude
    # links mit Etikett „Claude“; „Was ist noch offen?“ zwei Blasen, die anderen vier.
    seite = await infoseite["oeffnen"]()
    gespraeche = await seite.evaluate("""() => { const gruppen = new Map();
      for (const b of document.querySelectorAll('.blase')) {
        const r = b.getBoundingClientRect();
        if (!gruppen.has(b.parentElement)) gruppen.set(b.parentElement, []);
        gruppen.get(b.parentElement).push({ person: b.classList.contains('person'), claude: b.classList.contains('claude'),
          text: b.innerText.trim(), links: r.left, rechts: r.right });
      }
      return [...gruppen].map(([g, blasen]) => ({ titel: (g.querySelector('h3') || {}).textContent, blasen })); }""")
    assert [g["titel"] for g in gespraeche] == [g[0] for g in INFO_GESPRAECHE], gespraeche
    for (titel, person, zeilen), gespraech in zip(INFO_GESPRAECHE, gespraeche):
        blasen = gespraech["blasen"]
        assert len(blasen) == zeilen, (titel, blasen)
        for i, blase in enumerate(blasen):
            if i % 2 == 0:
                assert blase["person"] and not blase["claude"], (titel, i)
                assert blase["text"].startswith(person), (titel, i, blase["text"])
            else:
                assert blase["claude"] and not blase["person"], (titel, i)
                assert blase["text"].startswith("Claude"), (titel, i, blase["text"])
        person_blasen = [b for b in blasen if b["person"]]
        claude_blasen = [b for b in blasen if b["claude"]]
        # Die Person spricht rechts, Claude links.
        assert min(b["rechts"] for b in person_blasen) > max(b["rechts"] for b in claude_blasen), (titel, blasen)
        assert min(b["links"] for b in person_blasen) > min(b["links"] for b in claude_blasen), (titel, blasen)
    assert not seite.fehler


async def test_infoseite_zeigt_vier_bilder_je_sprache(infoseite):
    # AC-09: GIVEN die Galerie / WHEN geladen / THEN vier Bilder in der Reihenfolge wer, tag, zeitraum, eintrag aus
    # /web/info/<name>-<sprache>.webp (Issue #47: am Vorrat vorbei), alt gleich Bildunterschrift, alle geladen.
    for sprache, locale in (("de", "de-DE"), ("en", "en-GB")):
        seite = await infoseite["oeffnen"](sprache=locale)
        figuren = seite.locator("figure")
        await expect(figuren).to_have_count(4)
        for i, name in enumerate(("wer", "tag", "zeitraum", "eintrag")):
            bild = figuren.nth(i).locator("img")
            quelle = await bild.get_attribute("src")
            assert quelle.endswith(f"/web/info/{name}-{sprache}.webp"), quelle
            alt = await bild.get_attribute("alt")
            assert alt and alt.strip() == (await figuren.nth(i).locator("figcaption").inner_text()).strip(), (name, alt)
            await bild.scroll_into_view_if_needed()
            # Python-Playwright kennt kein expect.poll: warten, bis das Bild geladen ist (naturalWidth > 0).
            await seite.wait_for_function("b => b.complete && b.naturalWidth > 0", arg=await bild.element_handle(), timeout=5000)
        if sprache == "de":
            await expect(figuren.first.locator("figcaption")).to_have_text("Beim ersten Öffnen: Wer bist du?")
        else:
            await expect(figuren.first.locator("figcaption")).to_have_text("Opening it for the first time: who are you?")
        assert not seite.fehler


async def test_knopf_zu_deinen_events_nur_bei_bekanntem_event(infoseite):
    # AC-10: GIVEN paula.events mit zwei Events und paula.zuletzt = silvester / WHEN / geöffnet / THEN Knopf
    # „Zu deinen Events“ auf /e/silvester; fehlt, passt nicht, kaputt oder wirft: kein Knopf, kein Fehler.
    bekannt = {"paula.events": GEMERKT, "paula.zuletzt": "silvester"}
    seite = await infoseite["oeffnen"](speicher=bekannt)
    knopf = zu_deinen_events(seite)
    await expect(knopf).to_be_visible()
    assert await knopf.get_attribute("href") == "/e/silvester"
    assert (await lage(knopf))[3] <= (await lage(seite.get_by_role("heading", name="So funktioniert Paula")))[1]  # oben
    assert seite.url.rstrip("/") == infoseite["basis"] and not seite.fehler
    # Die Infoseite schreibt nichts ins Gerät.
    assert await seite.evaluate("localStorage.getItem('paula.zuletzt')") == "silvester"
    assert await seite.evaluate("localStorage.length") == 2
    englisch = await infoseite["oeffnen"]("/?sprache=en", speicher=bekannt)
    await expect(zu_deinen_events(englisch, "en")).to_be_visible()
    assert await zu_deinen_events(englisch, "en").get_attribute("href") == "/e/silvester"
    faelle = {
        "ohne zuletzt": ({"paula.events": GEMERKT}, None),
        "zuletzt unbekannt": ({"paula.events": GEMERKT, "paula.zuletzt": "fruehling"}, None),
        "events kaputt": ({"paula.events": "{kein json", "paula.zuletzt": "silvester"}, None),
        "events kein Feld": ({"paula.events": '{"s": "silvester"}', "paula.zuletzt": "silvester"}, None),
        "lesen wirft": (bekannt, "Storage.prototype.getItem = function () { throw new DOMException('gesperrt', 'SecurityError'); };"),
    }
    for fall, (speicher, vorher) in faelle.items():
        seite = await infoseite["oeffnen"](speicher=speicher, vorher=vorher)
        await expect(zu_deinen_events(seite)).to_have_count(0)
        await expect(seite.locator("h1")).to_have_text("Was ist Paula?")
        assert seite.url.rstrip("/") == infoseite["basis"], fall
        assert not seite.fehler, (fall, seite.fehler)


async def test_infoseite_sprache_per_adresse_vor_browsersprache(infoseite):
    # AC-11: ?sprache= geht vor der Browsersprache; unbekannter Wert oder keiner: Browsersprache, sonst Deutsch.
    for pfad, locale, erwartet in (("/?sprache=en", "de-DE", "en"), ("/?sprache=de", "en-GB", "de"), ("/?sprache=fr", "en-GB", "en"),
                                   ("/?sprache=fr", "de-DE", "de"), ("/", "en-GB", "en"), ("/", "fr-FR", "de")):
        seite = await infoseite["oeffnen"](pfad, sprache=locale)
        titel = {"de": "Was ist Paula?", "en": "What is Paula?"}[erwartet]
        await expect(seite.locator("html")).to_have_attribute("lang", erwartet)
        await expect(seite).to_have_title(titel)
        await expect(seite.locator("h1")).to_have_text(titel)
        assert not seite.fehler, (pfad, locale)


async def test_infoseite_umschalter_mit_aria_current(infoseite):
    # AC-12: „Deutsch“ und „English“ sind Links auf ?sprache=de|en, der gewählte trägt aria-current="true", beide
    # mindestens 44 px hoch; ein Tipp auf den anderen schaltet die ganze Seite um.
    seite = await infoseite["oeffnen"]()
    deutsch = seite.get_by_role("link", name="Deutsch", exact=True)
    englisch = seite.get_by_role("link", name="English", exact=True)
    assert (await deutsch.get_attribute("href")).endswith("?sprache=de")
    assert (await englisch.get_attribute("href")).endswith("?sprache=en")
    await expect(deutsch).to_have_attribute("aria-current", "true")
    assert await englisch.get_attribute("aria-current") is None
    for link in (deutsch, englisch):
        assert (await link.bounding_box())["height"] >= 44
    await englisch.click()
    await expect(seite.locator("h1")).to_have_text("What is Paula?")
    await expect(seite).to_have_title("What is Paula?")
    await expect(seite.locator("html")).to_have_attribute("lang", "en")
    await expect(seite.locator("figure figcaption").first).to_have_text("Opening it for the first time: who are you?")
    assert (await seite.locator("figure img").first.get_attribute("src")).endswith("wer-en.webp")
    await expect(seite.get_by_role("heading", name="What's on today?")).to_be_visible()
    await expect(seite.locator("ol > li").first).to_have_text(INFO_SCHRITT_1["en"])
    await expect(seite.get_by_role("link", name="English", exact=True)).to_have_attribute("aria-current", "true")
    assert await seite.get_by_role("link", name="Deutsch", exact=True).get_attribute("aria-current") is None
    await expect(seite.get_by_role("link", name="Lost your link?", exact=True)).to_have_count(2)
    assert not seite.fehler


async def test_infoseite_galerie_blaettert_mit_knoepfen_und_tasten(infoseite):
    # AC-13: „›“ blättert ein Bild weiter, der Zähler folgt; „‹“ zurück; Pfeiltasten bei Fokus ebenso; an den Enden
    # bleibt die Galerie stehen; Knöpfe mindestens 44 × 44 px mit zugänglichem Namen.
    for locale, zaehler, vor_name, zurueck_name in (("de-DE", "Bild {} von 4", "Nächstes Bild", "Voriges Bild"),
                                                    ("en-GB", "Picture {} of 4", "Next picture", "Previous picture")):
        seite = await infoseite["oeffnen"](sprache=locale)
        figuren = seite.locator("figure")
        galerie = seite.locator(":has(> figure)")
        await expect(galerie).to_have_count(1)
        vor = seite.get_by_role("button", name=vor_name, exact=True)
        zurueck = seite.get_by_role("button", name=zurueck_name, exact=True)
        for knopf in (vor, zurueck):
            groesse = await knopf.bounding_box()
            assert groesse["width"] >= 44 and groesse["height"] >= 44, groesse
        await galerie.scroll_into_view_if_needed()
        stand = seite.get_by_text(re.compile(zaehler.format(r"\d") + "$"))
        await expect(stand).to_have_text(zaehler.format(1))
        await zurueck.click()  # am ersten Bild bleibt sie stehen
        await expect(stand).to_have_text(zaehler.format(1))
        await vor.click()
        await expect(stand).to_have_text(zaehler.format(2))
        await expect(figuren.nth(1)).to_be_in_viewport(ratio=0.9)
        await zurueck.click()
        await expect(stand).to_have_text(zaehler.format(1))
        await expect(figuren.nth(0)).to_be_in_viewport(ratio=0.9)
        await galerie.focus()
        assert await galerie.evaluate("g => g === document.activeElement"), "die Galerie ist per Tastatur fokussierbar"
        for erwartet in (2, 3, 4, 4):  # am letzten Bild bleibt sie stehen
            await seite.keyboard.press("ArrowRight")
            await expect(stand).to_have_text(zaehler.format(erwartet))
        await expect(figuren.nth(3)).to_be_in_viewport(ratio=0.9)
        await vor.click()
        await expect(stand).to_have_text(zaehler.format(4))
        await galerie.focus()
        await seite.keyboard.press("ArrowLeft")
        await expect(stand).to_have_text(zaehler.format(3))
        await kein_seitliches_rollen(seite)
        assert not seite.fehler


async def test_infoseite_rollt_am_handy_nicht_seitlich(infoseite):
    # AC-14: auf 390 und 320 px Breite, Deutsch und Englisch, ist die Seite nicht breiter als das Fenster.
    for breite in (390, 320):
        for locale in ("de-DE", "en-GB"):
            seite = await infoseite["oeffnen"](groesse=(breite, 800), sprache=locale)
            await kein_seitliches_rollen(seite)
            # Die Galerie rollt in sich: sie ist breiter im Inhalt als im Fenster.
            assert await seite.locator(":has(> figure)").evaluate("g => g.scrollWidth > g.clientWidth")
            assert not seite.fehler


async def test_infoseite_zugaenglich_hell_und_dunkel(infoseite):
    # AC-15: Deutsch und Englisch, hell und dunkel, Handybreite: kein Verstoß gegen color-contrast, kein schwerer oder
    # kritischer Verstoß; genau eine h1, Überschriften folgen aufeinander, jedes Bild hat Alternativtext.
    # #45: mit bekanntem Event im Gerät, damit axe auch den Knopf „Zu deinen Events“ bewertet.
    from axe_playwright_python.async_playwright import Axe

    bekannt = {"paula.events": GEMERKT, "paula.zuletzt": "silvester"}
    for locale in ("de-DE", "en-GB"):
        for dunkel in (False, True):
            seite = await infoseite["oeffnen"](sprache=locale, dunkel=dunkel, speicher=bekannt)
            wo = (locale, "dunkel" if dunkel else "hell")
            await expect(seite.locator("#zu")).to_be_visible()  # sonst prüft axe den Knopf unbemerkt nicht
            assert await axe(seite, "color-contrast") == [], wo
            ergebnis = await Axe().run(seite)
            schwer = [(v["id"], [n["target"] for n in v["nodes"]]) for v in ergebnis.response["violations"]
                      if v.get("impact") in ("serious", "critical")]
            assert schwer == [], (wo, schwer)
            ebenen = [e for e, _ in await seite.evaluate(UEBERSCHRIFTEN)]
            assert ebenen.count(1) == 1 and ebenen[0] == 1, (wo, ebenen)
            assert all(b <= a + 1 for a, b in zip(ebenen, ebenen[1:])), (wo, ebenen)
            assert await seite.evaluate("[...document.images].every(b => (b.getAttribute('alt') || '').trim())"), wo
            # Der Knopf schreibt in der Schriftfarbe der Hauptknöpfe, nicht in der Akzentfarbe seiner Fläche.
            farben = await seite.locator("#zu").evaluate(
                "k => { const s = getComputedStyle(k), p = document.createElement('i'); p.style.color = 'var(--on-accent)';"
                " k.after(p); const soll = getComputedStyle(p).color; p.remove();"
                " return [s.color, s.backgroundColor, soll]; }")
            assert farben[0] == farben[2] and farben[0] != farben[1], (wo, farben)
            assert not seite.fehler, wo


# ---- Infoseite führt zum eigenen Event (Issue #52) -------------------------------------------------------------------
# Spec: docs/specs/fast/infoseite-startknopf.md. Alle Angaben sind erfunden.

INFO_NEU = {"de": "Eigenes Event anlegen", "en": "Create your own event"}
INFO_KEIN_LINK = {"de": "Du hast einen Link zu einem Event bekommen? Öffne ihn, dann bist du dabei. Sonst legst du hier "
                        "dein eigenes Event an.",
                  "en": "Been sent a link to an event? Open it and you're in. Otherwise, create your own event here."}
INFO_SCHRITT_1 = {"de": "Öffne den Link, den du zu einem Event bekommen hast, oder leg mit „Eigenes Event anlegen“ dein "
                        "eigenes an.",
                  "en": "Open the link you were sent for an event, or create your own with “Create your own event”."}


def eigenes_event(seite, sprache="de"):
    return seite.get_by_role("link", name=INFO_NEU[sprache], exact=True)


async def knopfart(locator):
    return await locator.evaluate("e => e.className")


async def test_infoseite_neues_geraet_hat_knopf_zum_eigenen_event(infoseite):
    # AC-1: GIVEN neues Gerät, Deutsch, Handybreite / WHEN / geöffnet / THEN gefüllter Knopf „Eigenes Event anlegen“
    # auf /neu in der ersten Karte über „So funktioniert Paula“, kein „Zu deinen Events“, Satz und Schritt 1 neu.
    seite = await infoseite["oeffnen"]()
    knopf = eigenes_event(seite)
    await expect(knopf).to_be_visible()
    assert await knopf.get_attribute("href") == "/neu"
    assert await knopfart(knopf) == "btn"
    assert (await lage(knopf))[3] <= (await lage(seite.get_by_role("heading", name="So funktioniert Paula")))[1]
    await expect(zu_deinen_events(seite)).to_have_count(0)
    await expect(seite.get_by_text(INFO_KEIN_LINK["de"], exact=True)).to_be_visible()
    await expect(seite.locator("ol > li").first).to_have_text(INFO_SCHRITT_1["de"])
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


async def test_infoseite_bekanntes_geraet_hat_beide_knoepfe(infoseite):
    # AC-2: GIVEN bekanntes Gerät / WHEN / geöffnet / THEN zuerst „Zu deinen Events“ (gefüllt), daneben
    # „Eigenes Event anlegen“ (ruhig, /neu), beide in derselben Zeile.
    seite = await infoseite["oeffnen"](speicher={"paula.events": GEMERKT, "paula.zuletzt": "silvester"})
    zu, neu = zu_deinen_events(seite), eigenes_event(seite)
    await expect(zu).to_be_visible()
    await expect(neu).to_be_visible()
    assert await zu.get_attribute("href") == "/e/silvester" and await neu.get_attribute("href") == "/neu"
    assert await knopfart(zu) == "btn" and await knopfart(neu) == "btn quiet"
    lz, ln = await lage(zu), await lage(neu)
    # „Zu deinen Events“ zuerst: daneben, oder am schmalen Handy darunter (die Zeile bricht um).
    assert (lz[2] <= ln[0] and abs(lz[1] - ln[1]) < 2) or lz[3] <= ln[1], (lz, ln)
    assert ln[1] <= (await lage(seite.get_by_role("heading", name="So funktioniert Paula")))[1]
    await kein_seitliches_rollen(seite)
    assert not seite.fehler


async def test_infoseite_knopf_zum_eigenen_event_englisch(infoseite):
    # AC-3: GIVEN Englisch per Adresse / WHEN geöffnet / THEN Knopf, Satz und Schritt 1 englisch.
    seite = await infoseite["oeffnen"]("/?sprache=en")
    await expect(eigenes_event(seite, "en")).to_be_visible()
    assert await eigenes_event(seite, "en").get_attribute("href") == "/neu"
    await expect(seite.get_by_text(INFO_KEIN_LINK["en"], exact=True)).to_be_visible()
    await expect(seite.locator("ol > li").first).to_have_text(INFO_SCHRITT_1["en"])
    assert not seite.fehler


async def test_infoseite_fuehrt_bis_zum_eigenen_event(infoseite, planer):
    # AC-4: GIVEN neues Gerät auf der Infoseite / WHEN „Eigenes Event anlegen“ angetippt und /neu ausgefüllt wird /
    # THEN öffnet sich „Dein eigenes Event“ und danach das neue Event.
    seite = await infoseite["oeffnen"]()
    await eigenes_event(seite).click()
    await expect(seite.get_by_role("heading", name="Dein eigenes Event")).to_be_visible()
    assert seite.url.rstrip("/") == infoseite["basis"] + "/neu"
    await neu_ausfuellen(seite, "Laternenfest im Hof", "2027-11-11", "2027-11-11", "Juna")
    await seite.get_by_role("button", name="Event anlegen").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Laternenfest im Hof ist angelegt")
    neu = next(e for e in planer.events() if e["titel"] == "Laternenfest im Hof")
    assert seite.url.endswith("/e/" + neu["schluessel"])
    assert not seite.fehler


# ---- Symbol je Event (Issue #60) -----------------------------------------------------------------------------------
# docs/specs/feature/symbol-je-event.md. Feld im Fenster „Titel und Zeitraum“: #ev-em; Marke in Kopfzeile und
# „Meine Events“: .mark.

TAB_SYMBOL = 'link[rel="icon"]'
TOUCH_SYMBOL = 'link[rel="apple-touch-icon"]'
HAKEN = 'svg.mark path[d="M17 33l7 7 15-15"]'
# Bild laden und Pixel lesen: Größe, die vier Ecken, die Mitten der vier Ränder und ob die Mitte etwas anderes zeigt.
PIXEL = """async adresse => { const b = new Image(); b.src = adresse; await b.decode();
  const c = document.createElement('canvas'); c.width = b.naturalWidth || 180; c.height = b.naturalHeight || 180;
  const g = c.getContext('2d'); g.drawImage(b, 0, 0, c.width, c.height);
  const w = c.width, h = c.height, px = (x, y) => [...g.getImageData(x, y, 1, 1).data];
  const gruen = p => p[3] === 255 && Math.abs(p[0] - 31) < 4 && Math.abs(p[1] - 111) < 4 && Math.abs(p[2] - 91) < 4;
  const m = g.getImageData(w * .3, h * .3, w * .4, h * .4).data; let anderes = 0;
  for (let i = 0; i < m.length; i += 4) if (!gruen([m[i], m[i + 1], m[i + 2], m[i + 3]])) anderes++;
  return { breite: w, hoehe: h, ecken: [px(0, 0), px(w - 1, 0), px(0, h - 1), px(w - 1, h - 1)].map(gruen),
    raender: [px(w >> 1, 0), px(w >> 1, h - 1), px(0, h >> 1), px(w - 1, h >> 1)].map(gruen), anderes }; }"""


async def test_symbol_wechselt_ohne_neuladen_auch_auf_dem_zweiten_geraet(buehne):
    # AC-4, AC-5, AC-6, AC-7, AC-18
    planer, nr = buehne["planer"], buehne["nr"]
    seite = await buehne["oeffnen"](DESKTOP)
    await expect(seite.locator(TAB_SYMBOL)).to_have_attribute("href", "?symbol")
    await expect(seite.locator(TOUCH_SYMBOL)).to_have_attribute("href", "/app/symbol-apple-180.png")
    zweite = await seite.context.new_page()
    await zweite.goto(buehne["adresse"])
    await expect(zweite.locator("#titel")).to_have_text("Weihnachtstage")
    for s in (seite, zweite):
        await s.evaluate("window.ohneNeuladen = true")

    planer.symbol_setzen(nr, {"emoji": "🎄"})
    for s in (seite, zweite):
        await expect(s.locator(TAB_SYMBOL)).to_have_attribute("href", re.compile(r"^\?symbol&v=."), timeout=NACHZIEHEN_MS)
        await expect(s.locator(TOUCH_SYMBOL)).to_have_attribute("href", re.compile("^data:image/png"))
    bild = await seite.evaluate(PIXEL, await seite.get_attribute(TOUCH_SYMBOL, "href"))
    assert (bild["breite"], bild["hoehe"]) == (180, 180)
    assert all(bild["ecken"]) and all(bild["raender"]) and bild["anderes"] > 100, bild
    tanne = [await seite.get_attribute(x, "href") for x in (TAB_SYMBOL, TOUCH_SYMBOL)]
    # Gleiches Emoji: Die Adressen werden nicht neu gesetzt.
    await seite.evaluate("""window.gesetzt = 0; new MutationObserver(l => { gesetzt += l.length; })
      .observe(document.head, { subtree: true, attributes: true, attributeFilter: ['href'] })""")
    planer.event_aendern(nr, {"titel": "Winterfest"})
    await expect(seite.locator("#titel")).to_have_text("Winterfest", timeout=NACHZIEHEN_MS)
    assert await seite.evaluate("gesetzt") == 0

    planer.symbol_setzen(nr, {"emoji": "🌻"})
    await expect(seite.locator(TAB_SYMBOL)).not_to_have_attribute("href", tanne[0], timeout=NACHZIEHEN_MS)
    await expect(seite.locator(TOUCH_SYMBOL)).not_to_have_attribute("href", tanne[1])
    # Auch mit Helfer kommt das Tab-Symbol aus dem Netz, nicht aus dem Vorrat.
    await helfer_bereit(seite)
    holen = "fetch('?symbol').then(a => a.text())"
    assert "🌻" in await seite.evaluate(holen)
    planer.symbol_setzen(nr, {"emoji": "🎄"})
    assert "🎄" in await seite.evaluate(holen)

    planer.symbol_setzen(nr, {"emoji": ""})
    for s in (seite, zweite):
        await expect(s.locator(TAB_SYMBOL)).to_have_attribute("href", "?symbol", timeout=NACHZIEHEN_MS)
        await expect(s.locator(TOUCH_SYMBOL)).to_have_attribute("href", "/app/symbol-apple-180.png")
        assert await s.evaluate("window.ohneNeuladen")
    assert not seite.fehler


async def test_symbol_im_manifest_ist_randlos_maskierbar_und_installierbar(buehne):
    # AC-8
    buehne["planer"].symbol_setzen(buehne["nr"], {"emoji": "🎄"})
    seite = await buehne["oeffnen"](DESKTOP)
    await helfer_bereit(seite)
    icons = await seite.evaluate("fetch('?manifest').then(a => a.json()).then(m => m.icons)")
    assert [i["type"] for i in icons] == ["image/svg+xml"] * 2
    je = {i["purpose"]: await seite.evaluate(PIXEL, i["src"]) for i in icons}
    assert all(je["maskable"]["ecken"]) and all(je["maskable"]["raender"]) and je["maskable"]["anderes"] > 0, je
    assert not any(je["any"]["ecken"]) and all(je["any"]["raender"]) and je["any"]["anderes"] > 0, je
    cdp = await seite.context.new_cdp_session(seite)
    hindernisse = (await cdp.send("Page.getInstallabilityErrors"))["installabilityErrors"]
    assert not [h for h in hindernisse if "icon" in h["errorId"]], hindernisse


@pytest.mark.parametrize("groesse", [HANDY, DESKTOP])
async def test_symbol_in_kopfzeile_und_meine_events(buehne, groesse):
    # AC-9
    anderes = zweites_event(buehne)
    buehne["planer"].symbol_setzen(buehne["nr"], {"emoji": "🎄"})
    alt = [{"s": anderes["schluessel"], "titel": "Gartenfest", "von": "2027-07-02", "bis": "2027-07-04"}]  # ohne `emoji`
    seite = await buehne["oeffnen"](groesse)
    await seite.evaluate("""alt => { const da = JSON.parse(localStorage.getItem('paula.events') || '[]');
      localStorage.setItem('paula.events', JSON.stringify([...da.filter(e => e.s !== alt[0].s), ...alt])); }""", alt)
    marke = seite.locator(".top .mark:visible")
    if groesse == HANDY:
        await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
        await expect(marke).to_have_count(0)
    else:
        await expect(marke).to_have_text("🎄")
    await menue(seite, "Event wechseln")
    punkte = seite.locator("#dlg .menu button[data-event]")
    await expect(punkte.filter(has_text="Weihnachtstage").locator(".mark")).to_have_text("🎄")
    await expect(punkte.filter(has_text="Gartenfest").locator(HAKEN)).to_have_count(1)
    await kein_seitliches_rollen(seite)
    if groesse == DESKTOP:
        buehne["planer"].symbol_setzen(buehne["nr"], {"emoji": ""})
        await seite.reload()
        await expect(seite.locator(".top " + HAKEN)).to_be_visible()
        await expect(seite.locator(".top .mark:visible")).to_have_count(1)
    assert not seite.fehler


async def test_symbol_waehlen_im_fenster_titel_und_zeitraum(buehne):
    # AC-10, AC-11
    planer = buehne["planer"]
    neu = planer.event_anlegen_durch(buehne["nr"], buehne["personen"]["Ida"], {
        "titel": "Gartenfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Karl"]})
    pfad = buehne["adresse"].rsplit("/", 1)[0] + "/" + neu["schluessel"]

    async def als(person):
        seite = await buehne["oeffnen"](HANDY, person=None, pfad=pfad)
        await seite.locator("#dlg .people button", has_text=person).click()
        await menue(seite, "Titel und Zeitraum")
        return seite

    def symbol():
        return planer.event_lesen(neu["id"])["emoji"]

    seite = await als("Karl")
    feld = seite.locator("#ev-em")
    await expect(feld).to_have_attribute("aria-label", "Symbol des Events wählen")
    await expect(seite.locator("#dlg input")).to_have_count(0)
    await feld.click()
    await expect(seite.locator("#dlg .emgrid .emtitel")).to_have_text("Symbol des Events")
    await expect(seite.locator("#dlg .emgrid .none")).to_have_text("Kein eigenes Symbol (Paula-Haken)")
    await expect(seite.locator("#em-eigen")).to_be_visible()
    await seite.locator('#dlg .emgrid [data-em="🎄"]').click()
    await warte_bis(lambda: symbol() == "🎄")
    await expect(feld).to_have_text("🎄")
    await kein_seitliches_rollen(seite)

    seite = await als("Ida")
    await seite.fill("#ev-t", "Sommerfest")
    await seite.fill("#ev-b", "2027-07-05")
    await seite.locator("#ev-em").click()
    await seite.fill("#em-eigen", "🌻")
    await warte_bis(lambda: symbol() == "🌻")
    await expect(seite.locator("#ev-em")).to_have_text("🌻")
    assert await seite.input_value("#ev-t") == "Sommerfest" and await seite.input_value("#ev-b") == "2027-07-05"
    assert planer.event_lesen(neu["id"])["titel"] == "Gartenfest"
    await seite.locator("#ev-em").click()
    await seite.locator("#dlg .emgrid .none").click()
    await warte_bis(lambda: symbol() == "")
    assert await seite.input_value("#ev-t") == "Sommerfest"
    assert not seite.fehler


async def test_symbol_fenster_auf_englisch(buehne):
    # AC-14
    buehne["planer"].person_aendern(buehne["nr"], buehne["personen"]["Ida"], {"sprache": "en"})
    seite = await buehne["oeffnen"](HANDY)
    await seite.click("#meBtn")
    await seite.locator("#dlg .menu button", has_text="Title and period").click()
    await expect(seite.locator("#ev-em")).to_have_attribute("aria-label", "Choose the event symbol")
    await seite.locator("#ev-em").click()
    await expect(seite.locator("#dlg .emgrid .none")).to_have_text("No symbol of its own (Paula check mark)")


@pytest.fixture
def vor_notiz_13(monkeypatch):
    """Die laufende App kennt nur die Notizen bis 12; gibt die Notiz 13 zurück. Muss vor `versionen` stehen."""
    from paula import texte
    notiz = {k: v for k, v in texte.KATALOGE["de"].items() if k.startswith("app.notiz.13.")}
    for katalog in texte.KATALOGE.values():
        for schluessel in [k for k in katalog if k.startswith("app.notiz.") and int(k.split(".")[2]) >= 13]:
            monkeypatch.delitem(katalog, schluessel)
    return notiz


async def test_notiz_13_erscheint_im_hinweis_auf_die_neue_version(vor_notiz_13, versionen):
    # AC-17: Die Seite kennt den Stand mit Notiz 12; der neue Helfer bringt die Notiz 13 mit.
    seite, ausliefern = versionen
    assert vor_notiz_13, "Notiz 13 fehlt im Katalog"
    satz = vor_notiz_13["app.notiz.13.satz"]
    punkte = [vor_notiz_13["app.notiz.13.punkt.1"], vor_notiz_13["app.notiz.13.punkt.2"]]
    hinweis = await version_wartet(seite, ausliefern, "Lamm-Lampe", notizen={13: {"de": (satz, punkte)}})
    await expect(hinweis).to_contain_text(satz)


async def test_eingabetaste_im_eigenen_emoji_feld_schickt_nichts_ab(buehne):
    # AC-11 (Befund F001): Enter im Feld „Eigenes Emoji“ speichert keine halben Eingaben, weder im Fenster „Titel und
    # Zeitraum“ noch im Eintragsfenster; das Fenster bleibt stehen.
    planer, nr = buehne["planer"], buehne["nr"]
    neu = planer.event_anlegen_durch(nr, buehne["personen"]["Ida"], {
        "titel": "Gartenfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Karl"]})
    seite = await buehne["oeffnen"](HANDY, person=None, pfad=buehne["adresse"].rsplit("/", 1)[0] + "/" + neu["schluessel"])
    await seite.locator("#dlg .people button", has_text="Ida").click()
    await menue(seite, "Titel und Zeitraum")
    await seite.fill("#ev-t", "Sommerfest")
    await seite.locator("#ev-em").click()
    for getippt in ("", "x"):
        await seite.fill("#em-eigen", getippt)
        await seite.press("#em-eigen", "Enter")
    await seite.wait_for_timeout(300)
    assert await seite.input_value("#ev-t") == "Sommerfest"
    assert (planer.event_lesen(neu["id"])["titel"], planer.event_lesen(neu["id"])["emoji"]) == ("Gartenfest", "")

    seite = await buehne["oeffnen"](DESKTOP)
    await spalte(seite, buehne["heute"]).locator(".card", has_text="Tisch decken").click()
    dialog = seite.locator("#dlg")
    await dialog.get_by_role("button", name="Bearbeiten").click()
    await dialog.locator("#e-t").fill("Halb getippt")
    await dialog.locator("#e-em").click()
    for getippt in ("", "x"):
        await seite.fill("#em-eigen", getippt)
        await seite.press("#em-eigen", "Enter")
    await seite.wait_for_timeout(300)
    await expect(dialog.locator(".dh h2")).to_have_text("Eintrag bearbeiten")
    assert "Halb getippt" not in [e["titel"] for e in planer.eintraege(nr)]
    assert not seite.fehler


async def test_symbol_knopf_folgt_einem_anderen_geraet(buehne):
    # Befund F003: Ändert ein anderes Gerät das Symbol, zeigt das offene Fenster es beim Abgleich; Eingaben bleiben.
    planer = buehne["planer"]
    neu = planer.event_anlegen_durch(buehne["nr"], buehne["personen"]["Ida"], {
        "titel": "Gartenfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03", "personen": ["Karl"]})
    nr = neu["id"]
    seite = await buehne["oeffnen"](HANDY, person=None, pfad=buehne["adresse"].rsplit("/", 1)[0] + "/" + neu["schluessel"])
    await seite.locator("#dlg .people button", has_text="Ida").click()
    await menue(seite, "Titel und Zeitraum")
    await seite.fill("#ev-t", "Sommerfest")
    planer.symbol_setzen(nr, {"emoji": "🌻"})
    await expect(seite.locator("#ev-em")).to_have_text("🌻", timeout=NACHZIEHEN_MS)
    assert await seite.input_value("#ev-t") == "Sommerfest"
    planer.symbol_setzen(nr, {"emoji": ""})
    await expect(seite.locator("#ev-em " + HAKEN)).to_have_count(1, timeout=NACHZIEHEN_MS)
    assert await seite.input_value("#ev-t") == "Sommerfest"


# ---- „Aktualisiert“ nach stillem Wechsel und Liste „Was ist neu“ (Issue #70) ----------------------------------------

async def still_wechseln(seite):
    """Schließt die App, während eine Version wartet, und öffnet sie neu: Der Browser übernimmt die neue ohne Hinweis."""
    kontext, adresse = seite.context, seite.url
    await seite.close()
    for _ in range(10):  # der Wechsel geschieht kurz nach dem Schließen, je Browser verschieden schnell
        await asyncio.sleep(1)
        neu = await kontext.new_page()
        neu.fehler = []
        neu.on("pageerror", lambda f, liste=neu.fehler: liste.append(str(f)))
        await neu.goto(adresse)
        await expect(neu.locator("#titel")).to_have_text("Weihnachtstage")
        await helfer_bereit(neu)
        if not await neu.evaluate(FRAGE_HELFER, "wartet"):
            return neu
        await neu.close()
    raise AssertionError("die neue Version hat nach dem Schließen nicht übernommen")


async def still_ausliefern(seite, ausliefern, wort, notizen=None):
    ausliefern(wort, notizen=notizen)
    await seite.evaluate(NACHSEHEN)
    await warte_bis_wartet(seite)
    return await still_wechseln(seite)


MERKER_LESEN = "localStorage.getItem('paula.notiz')"


async def test_stiller_wechsel_zeigt_einmal_aktualisiert(versionen):
    # Der nachgestellte Fehler: Die App wird geschlossen, während eine Version wartet, und startet still mit der neuen.
    seite, ausliefern = versionen
    h = hoechste_notiz()
    await expect(seite.locator("#neu")).to_be_hidden()
    assert await seite.evaluate(MERKER_LESEN) == str(h)  # Erstbesuch: nichts verpasst, nur gemerkt
    notizen = probe_notizen(h, 1)
    satz, punkte = notizen[h + 1]["de"]
    seite = await still_ausliefern(seite, ausliefern, "Lamm-Lampe", notizen)
    hinweis = seite.locator("#neu")
    await expect(hinweis).to_be_visible(timeout=15000)
    await expect(seite.locator("#neuTitel")).to_have_text("Aktualisiert: Lamm-Lampe")
    await expect(seite.locator("#neuSatz")).to_have_text(satz)
    await expect(seite.locator("#neuSpaeter")).to_be_hidden()
    await expect(seite.locator("#neuLaden")).to_have_text("OK")
    await expect(seite.locator("#tipp")).to_be_hidden()
    await seite.locator("#neuMehrKnopf").click()
    await expect(seite.locator("#neuMehr li")).to_have_text(list(punkte))
    # Ein offener Dialog hält ihn zurück, danach ist er wieder da; ohne „OK“ kommt er auch nach dem Neuladen wieder.
    await seite.locator("#pager .card").first.click()
    await expect(hinweis).to_be_hidden()
    await seite.keyboard.press("Escape")
    await expect(hinweis).to_be_visible()
    await seite.reload()
    await expect(hinweis).to_be_visible(timeout=15000)
    geladen = await seite.evaluate("performance.timeOrigin")
    await seite.locator("#neuLaden").click()
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate("performance.timeOrigin") == geladen, "„OK“ hat die Seite neu geladen"
    await seite.reload()
    await helfer_bereit(seite)
    await asyncio.sleep(1.5)
    await expect(hinweis).to_be_hidden()
    assert seite.fehler == []


async def test_mehrere_verpasste_versionen_werden_zusammengefasst(versionen):
    seite, ausliefern = versionen
    fuenf = probe_notizen(hoechste_notiz(), 5)
    seite = await still_ausliefern(seite, ausliefern, "Lamm-Lampe", fuenf)
    await expect(seite.locator("#neuTitel")).to_have_text("Aktualisiert: Lamm-Lampe", timeout=15000)
    await expect(seite.locator("#neuSatz")).to_have_text("5 Aktualisierungen auf einmal:")
    await expect(seite.locator("#neuKurz li")).to_have_text(saetze(fuenf)[:4])


async def test_nach_aktualisieren_kommt_kein_zweiter_hinweis(versionen):
    seite, ausliefern = versionen
    h = hoechste_notiz()
    await version_wartet(seite, ausliefern, "Lamm-Lampe", probe_notizen(h, 1))
    async with seite.expect_navigation():
        await seite.locator("#neuLaden").click()
    await neue_version_laeuft(seite, "Lamm-Lampe")
    assert await seite.evaluate(MERKER_LESEN) == str(h + 1)
    await asyncio.sleep(1.5)
    await expect(seite.locator("#neu")).to_be_hidden()


async def test_bekanntes_geraet_ohne_merker_bekommt_nur_die_neueste_notiz(versionen):
    # Ein Gerät von vor #70: Es kennt Events, hat aber keinen Merker.
    from paula import texte
    seite, _ = versionen
    await seite.evaluate("localStorage.removeItem('paula.notiz')")
    await seite.reload()
    await expect(seite.locator("#neu")).to_be_visible(timeout=15000)
    await expect(seite.locator("#neuSatz")).to_have_text(texte.KATALOGE["de"][f"app.notiz.{hoechste_notiz()}.satz"])
    await expect(seite.locator("#neuKurz")).to_be_hidden()


async def test_wartende_version_geht_vor_aktualisiert(versionen):
    seite, ausliefern = versionen
    await seite.evaluate("localStorage.removeItem('paula.notiz')")
    ausliefern("Lamm-Lampe", notizen=probe_notizen(hoechste_notiz(), 1))
    await seite.evaluate(NACHSEHEN)
    await warte_bis_wartet(seite)
    await seite.reload()
    await expect(seite.locator("#neuTitel")).to_have_text("Neue Version verfügbar: Lamm-Lampe", timeout=15000)
    await expect(seite.locator("#neuSpaeter")).to_be_visible()
    await expect(seite.locator("#neuLaden")).to_have_text("Aktualisieren")


@pytest.mark.parametrize("groesse", [HANDY, DESKTOP])
@pytest.mark.parametrize("dunkel", [False, True])
async def test_liste_was_ist_neu(buehne, groesse, dunkel):
    from paula import texte
    de = texte.KATALOGE["de"]
    seite = await buehne["oeffnen"](groesse, dunkel=dunkel)
    await seite.click("#meBtn")
    await seite.locator("#dlg .menu button", has_text="Was ist neu").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Was ist neu")
    h = hoechste_notiz()
    await expect(seite.locator("#wasneu p")).to_have_text([de[f"app.notiz.{n}.satz"] for n in range(h, 0, -1)])
    assert await seite.locator("#wasneu li").count() == sum(1 for s in de if re.match(r"app\.notiz\.\d+\.punkt\.", s))
    ueberschriften = await seite.locator("#wasneu h3").all_text_contents()
    assert ueberschriften[-4:] == ["9. Dezember", "8. Dezember", "7. Dezember", "6. Dezember"], ueberschriften
    assert len(ueberschriften) == len({de[f"app.notiz.{n}.datum"] for n in range(1, h + 1)})
    await kein_seitliches_rollen(seite)
    assert "style=" not in await seite.inner_html("#dlg")
    await seite.locator("#dlg button", has_text="Zurück").click()
    await expect(seite.locator("#dlg h2")).to_have_text("Einstellungen")
    assert not seite.fehler


async def test_liste_gelesen_erledigt_den_hinweis_aktualisiert(versionen):
    seite, _ = versionen
    await seite.evaluate("localStorage.removeItem('paula.notiz')")
    await seite.reload()
    await expect(seite.locator("#neu")).to_be_visible(timeout=15000)
    await seite.click("#meBtn")
    await seite.locator('#dlg [data-seite="wasneu"]').click()
    await expect(seite.locator("#wasneu p").first).to_be_visible()
    await seite.click("#dlg .x")
    await asyncio.sleep(.5)
    await expect(seite.locator("#neu")).to_be_hidden()


async def test_aktualisiert_und_liste_auf_englisch(versionen, planer):
    from paula import texte
    seite, _ = versionen
    nr = planer.event_zu_schluessel(seite.url.rstrip("/").rsplit("/", 1)[1])
    planer.person_aendern(nr, next(p["id"] for p in planer.personen(nr) if p["name"] == "Ida"), {"sprache": "en"})
    await seite.evaluate("localStorage.removeItem('paula.notiz')")
    await seite.reload()
    await expect(seite.locator("#neuTitel")).to_have_text(re.compile("^Updated: "), timeout=15000)
    await expect(seite.locator("#neuLaden")).to_have_text("OK")
    await seite.click("#meBtn")
    await seite.locator('#dlg [data-seite="wasneu"]').click()
    await expect(seite.locator("#dlg h2")).to_have_text("What's new")
    await expect(seite.locator("#wasneu h3").last).to_have_text("December 6")
    await expect(seite.locator("#wasneu p").first).to_have_text(texte.KATALOGE["en"][f"app.notiz.{hoechste_notiz()}.satz"])


# ---- Link ersetzen (Issue #84) -----------------------------------------------------------------------------------

MAIL_HINWEIS = "Deine hinterlegte E-Mail-Adresse wird entfernt."
MAIL_DANACH = "Deine E-Mail-Adresse ist entfernt."


def ersetzen_knopf(wo):
    return wo.get_by_role("button", name="Link ersetzen", exact=True)


async def bis_zur_rueckfrage(seite):
    await menue(seite, "Titel und Zeitraum")
    await ersetzen_knopf(seite.locator("#dlg")).click()
    await expect(seite.locator("#frage h2")).to_have_text("Link ersetzen?")


async def link_ersetzen(seite, alt):
    """Ersetzt über die Oberfläche und gibt den neuen Schlüssel zurück."""
    await bis_zur_rueckfrage(seite)
    await ersetzen_knopf(seite.locator("#frage")).click()
    await expect(seite.locator("#dlg h2")).to_have_text("Der Link ist ersetzt", timeout=NACHZIEHEN_MS)
    neu = seite.url.rsplit("/", 1)[1]
    assert neu != alt
    return neu


async def geraetedaten(seite):
    return await seite.evaluate("Object.fromEntries(Object.entries(localStorage))")


async def test_link_ersetzen_fragt_vorher_nach(buehne, sommerfest):
    from paula import texte
    neu, als = sommerfest
    planer = buehne["planer"]
    karl = await als("Karl")
    await menue(karl, "Titel und Zeitraum")
    await expect(karl.locator("#link")).to_be_visible()
    await expect(ersetzen_knopf(karl.locator("#dlg"))).to_have_count(0)
    ida = await als("Ida")
    await bis_zur_rueckfrage(ida)
    frage = ida.locator("#frage")
    for schluessel in ("app.events.ersetzen.text", "app.events.ersetzen.folgen"):
        await expect(frage).to_contain_text(texte.KATALOGE["de"][schluessel])
    await expect(frage).not_to_contain_text(MAIL_HINWEIS)
    rot = await ida.evaluate("(() => { const p = document.createElement('i'); p.className = 'loeschen'; document.body.append(p); const f = getComputedStyle(p).color; p.remove(); return f; })()")
    assert await ersetzen_knopf(frage).evaluate("b => getComputedStyle(b).backgroundColor") == rot
    await expect(frage.get_by_role("button", name="Abbrechen")).to_be_focused()
    await frage.get_by_role("button", name="Abbrechen").click()
    await expect(frage).to_be_hidden()
    assert planer.event_lesen(neu["id"])["schluessel"] == neu["schluessel"] and ida.url.endswith(neu["schluessel"])
    planer.event_aendern_durch(neu["id"], neu["ich"], {"email": "ida@beispiel.example"})
    await ida.reload()
    await bis_zur_rueckfrage(ida)
    await expect(ida.locator("#frage")).to_contain_text(MAIL_HINWEIS)


@pytest.mark.parametrize("mit_email", [False, True], ids=["ohne_email", "mit_email"])
@pytest.mark.parametrize("browser", ["chromium", "webkit"], indirect=True)
async def test_link_ersetzen_geraet_der_anlegenden_person_laeuft_weiter(buehne, sommerfest, mit_email):
    neu, als = sommerfest
    planer, alt = buehne["planer"], neu["schluessel"]
    if mit_email:
        planer.event_aendern_durch(neu["id"], neu["ich"], {"email": "ida@beispiel.example"})
    eintrag_nr = planer.eintraege(neu["id"])[0]["id"]
    seite = await als("Ida")
    await bis_zur_rueckfrage(seite)
    await seite.evaluate("([s, n]) => localStorage.setItem('paula.offen.' + s, JSON.stringify({ ['e' + n]: true }))", [alt, eintrag_nr])
    await ersetzen_knopf(seite.locator("#frage")).click()
    dialog = seite.locator("#dlg")
    await expect(dialog.locator("h2")).to_have_text("Der Link ist ersetzt", timeout=NACHZIEHEN_MS)
    s = planer.event_lesen(neu["id"])["schluessel"]
    assert s != alt and seite.url.endswith("/e/" + s)
    await expect(dialog.locator("#link")).to_have_text(re.compile("/e/" + re.escape(s) + "$"))
    await expect(dialog.get_by_role("button", name="Link kopieren")).to_be_visible()
    await expect(dialog.get_by_text(MAIL_DANACH)).to_have_count(1 if mit_email else 0)
    await warte_bis(lambda: planer.eintrag_lesen(neu["id"], eintrag_nr)["erledigt"], 10)
    daten = await geraetedaten(seite)
    assert [e["s"] for e in json.loads(daten["paula.events"])] == [s]
    assert daten["paula.zuletzt"] == s and daten["paula.umzug." + alt] == s and "paula." + s in daten
    assert not {"paula." + alt, "paula.plan." + alt, "paula.offen." + alt} & set(daten)
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Sommerfest")
    await expect(dialog).to_be_hidden()


async def test_alte_adresse_leitet_auf_diesem_geraet_weiter(buehne, sommerfest):
    neu, als = sommerfest
    basis = buehne["adresse"].rsplit("/", 1)[0] + "/"
    erster = neu["schluessel"]
    seite = await als("Ida")
    zweiter = await link_ersetzen(seite, erster)
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Sommerfest")

    async def alte_oeffnen(alt, ziel):
        abrufe = []
        seite.on("request", lambda r: abrufe.append(r.url))
        await seite.goto(basis + alt)
        await expect(seite).to_have_url(basis + ziel, timeout=NACHZIEHEN_MS)
        await expect(seite.locator("#titel")).to_have_text("Sommerfest")
        assert not [u for u in abrufe if "/api/e/" + alt in u], abrufe

    await alte_oeffnen(erster, zweiter)
    dritter = await link_ersetzen(seite, zweiter)
    await seite.reload()
    await expect(seite.locator("#titel")).to_have_text("Sommerfest")
    await alte_oeffnen(erster, dritter)


async def test_fremdes_geraet_wird_bei_ersetztem_link_geleert(buehne, sommerfest):
    neu, als = sommerfest
    planer, alt = buehne["planer"], neu["schluessel"]
    karl = await als("Karl")
    await expect(karl.locator("#titel")).to_have_text("Sommerfest")
    planer.link_ersetzen(neu["id"], neu["ich"])
    hinweis = karl.locator("#hinweis")

    async def geleert():
        await expect(hinweis).to_have_text("Das gibt es nicht (mehr).", timeout=NACHZIEHEN_MS)
        await expect(karl.locator("#app")).to_be_hidden()
        daten = await geraetedaten(karl)
        assert json.loads(daten["paula.events"]) == [], daten
        assert not {"paula." + alt, "paula.plan." + alt, "paula.offen." + alt, "paula.zuletzt"} & set(daten), daten

    await geleert()
    geladen = []
    karl.on("framenavigated", lambda f: geladen.append(f.url))
    await karl.wait_for_timeout(6000)
    assert geladen == []  # keine Schleife
    await karl.reload()
    await geleert()


@pytest.mark.parametrize("grund", ["kein_netz", "abgelehnt"])
async def test_link_ersetzen_scheitert_und_aendert_nichts(buehne, sommerfest, grund):
    neu, als = sommerfest
    planer, alt = buehne["planer"], neu["schluessel"]
    seite = await als("Ida")
    await bis_zur_rueckfrage(seite)
    vorher = await geraetedaten(seite)
    if grund == "kein_netz":
        await seite.context.set_offline(True)
        meldung = "Ohne Netz geht nur Abhaken."
    else:
        meldung = "Erfundene Ablehnung."
        await seite.route("**/api/e/*/link", lambda r: r.fulfill(status=403, json={"fehler": "nur_anleger", "meldung": meldung}))
    await ersetzen_knopf(seite.locator("#frage")).click()
    text = seite.locator("#dlg").get_by_text(meldung)
    await expect(text).to_be_visible()
    knopf = await ersetzen_knopf(seite.locator("#dlg")).bounding_box()
    unter = await text.bounding_box()
    assert 0 <= unter["y"] - (knopf["y"] + knopf["height"]) < 40  # direkt am Knopf
    assert seite.url.endswith(alt) and planer.event_lesen(neu["id"])["schluessel"] == alt
    daten = await geraetedaten(seite)
    assert set(daten) == set(vorher) and daten["paula.events"] == vorher["paula.events"]
    await seite.context.set_offline(False)
    planer.eintrag_anlegen(neu["id"], {"titel": "Lampions", "tag": "2027-07-02"})
    await seite.wait_for_function("s => (localStorage.getItem('paula.plan.' + s) || '').includes('Lampions')", arg=alt,
                                  timeout=NACHZIEHEN_MS)
    await expect(text).to_be_visible()  # bleibt stehen


async def test_link_ersetzen_meldet_das_eigene_geraet_wieder_an(aiohttp_server, planer, browser):
    from paula import push

    daten = beispiel.anlegen(planer)
    nr, ida = daten["nr"] if "nr" in daten else daten["event"]["id"], daten["personen"]["Ida"]
    planer.event_aendern(nr, {"anleger": ida})
    einstellungen = Einstellungen(daten=":memory:", push_schluessel=push.schluessel_erzeugen(), push_kontakt="mailto:paula@example.org")
    server = await aiohttp_server(app_bauen(einstellungen, planer))
    kontext = await browser.new_context(viewport={"width": 390, "height": 844}, locale="de-DE", timezone_id="Europe/Berlin")
    await kontext.add_init_script(ERLAUBNIS % "granted")
    alt = daten["event"]["schluessel"]
    abo = {"endpoint": "https://fcm.googleapis.com/fcm/send/erfunden-geraet",
           "keys": {"p256dh": push.oeffentlich(push.schluessel_erzeugen()), "auth": push.b64(bytes(16))}}
    await kontext.add_init_script("""(() => {
      const abo = %s;
      if (!localStorage.getItem('paula.umzug.%s') && !localStorage.getItem('paula.%s')) localStorage.setItem('paula.%s', '{"ich": %d}');
      const echt = { endpoint: abo.endpoint, toJSON: () => abo, unsubscribe: async () => true };
      PushManager.prototype.getSubscription = async () => echt;
    })()""" % (json.dumps(abo), alt, alt, alt, ida))
    seite = await kontext.new_page()
    await seite.goto(f"http://{server.host}:{server.port}/e/{alt}")
    await warte_bis(lambda: len(planer.geraete()) == 1, 15)
    await link_ersetzen(seite, alt)
    await warte_bis(lambda: [(g["person"], g["endpunkt"]) for g in planer.geraete()] == [(ida, abo["endpoint"])], 15)
    await kontext.close()


@pytest.mark.parametrize("ausgang", ["ersetzt", "abgelehnt"])
async def test_link_ersetzen_haken_waehrend_der_anfrage_bleibt(buehne, sommerfest, ausgang):
    """GIVEN das Ersetzen ist unterwegs WHEN das Fenster geschlossen und abgehakt wird THEN geht der Haken nicht verloren."""
    neu, als = sommerfest
    planer, alt = buehne["planer"], neu["schluessel"]
    nr = next(e["id"] for e in planer.eintraege(neu["id"]) if e["titel"] == "Salate")
    seite = await als("Ida")
    karte = seite.locator("#pager .card", has_text="Salate")
    await expect(karte).to_be_visible()
    beim_dienst, weiter, gesendet = asyncio.Event(), asyncio.Event(), []

    async def verzoegert(weg):
        antwort = await weg.fetch() if ausgang == "ersetzt" else None
        beim_dienst.set()
        await weiter.wait()  # die Antwort lässt auf sich warten
        if antwort:
            await weg.fulfill(response=antwort)
        else:
            await weg.fulfill(status=403, json={"fehler": "nur_anleger", "meldung": "Erfundene Ablehnung."})
    await seite.route("**/api/e/*/link", verzoegert)
    await bis_zur_rueckfrage(seite)
    await ersetzen_knopf(seite.locator("#frage")).click()
    await asyncio.wait_for(beim_dienst.wait(), 10)
    seite.on("request", lambda r: gesendet.append(r.url) if r.method == "PATCH" else None)
    await seite.locator("#dlg [data-zu]").click()
    await karte.locator(".chk").click()
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))
    await seite.wait_for_timeout(500)
    assert gesendet == []  # solange der Wechsel offen ist, geht nichts an die alte Adresse
    assert json.loads(await seite.evaluate("s => localStorage.getItem('paula.offen.' + s)", alt)) == {f"e{nr}": True}
    weiter.set()
    await warte_bis(lambda: planer.eintrag_lesen(neu["id"], nr)["erledigt"], 15)
    s = planer.event_lesen(neu["id"])["schluessel"]
    assert (s != alt) == (ausgang == "ersetzt")
    await expect(seite).to_have_url(re.compile("/e/" + re.escape(s) + "$"))
    await seite.wait_for_function("s => (localStorage.getItem('paula.offen.' + s) || '{}') === '{}'", arg=s)
    if ausgang == "ersetzt":
        assert "paula.offen." + alt not in await geraetedaten(seite)


async def test_link_ersetzen_haken_im_zweiten_tab_zieht_mit_um(buehne, sommerfest):
    """GIVEN ein zweiter Tab weiß noch nichts vom neuen Link WHEN dort abgehakt wird THEN kommt der Haken trotzdem an."""
    neu, als = sommerfest
    planer, alt = buehne["planer"], neu["schluessel"]
    nr = next(e["id"] for e in planer.eintraege(neu["id"]) if e["titel"] == "Salate")
    seite = await als("Ida")
    zweiter = await seite.context.new_page()
    await zweiter.goto(seite.url)
    karte = zweiter.locator("#pager .card", has_text="Salate")
    await expect(karte).to_be_visible()
    weiter, antworten = asyncio.Event(), []

    async def abfrage(weg):
        await weiter.wait()  # der zweite Tab erfährt vorerst nichts
        await weg.continue_()
    await zweiter.route(re.compile(r"/api/e/[^/]+\?seit="), abfrage)
    zweiter.on("response", lambda r: antworten.append(r.status) if r.request.method == "PATCH" else None)
    s = await link_ersetzen(seite, alt)
    await seite.close()  # nur der zweite Tab kann den Haken noch übertragen
    await karte.locator(".chk").click()
    await warte_bis(lambda: antworten == [404], 10)
    await zweiter.wait_for_timeout(300)
    daten = await geraetedaten(zweiter)
    assert json.loads(daten["paula.offen." + s]) == {f"e{nr}": True} and "paula.offen." + alt not in daten
    weiter.set()
    await expect(zweiter).to_have_url(re.compile("/e/" + re.escape(s) + "$"), timeout=NACHZIEHEN_MS)
    await warte_bis(lambda: planer.eintrag_lesen(neu["id"], nr)["erledigt"], 15)
    await expect(karte).to_have_class(re.compile(r"\bdone\b"))


# ---- Zeitgrenze für jede Anfrage (Issue #73, PWA-06) ---------------------------------------------------------------
# Die Uhr der Seite wird vorgespult (`clock.fast_forward`), damit kein Test echte 10 s wartet.
SCHNELL = re.compile(r"/api/e/[^/]+/eintraege/schnell$")
EVENT_API = re.compile(r"/api/e/[^/?]+([/?].*)?$")  # jede Anfrage an die Schnittstelle des Events, nicht Texte und Dateien
HAENGENDER_INHALT = """(() => { const echt = window.fetch;
  window.fetch = (adresse, optionen = {}) => String(adresse).includes('/api/e/')
    ? Promise.resolve(new Response(new ReadableStream({ start(k) { k.enqueue(new TextEncoder().encode('{')); } }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }))
    : echt(adresse, optionen); })()"""


async def schnell_eintragen(seite, buehne, text):
    feld = spalte(seite, buehne["heute"]).locator(".quick")
    await feld.fill(text)
    await feld.press("Enter")


async def test_zeitgrenze_dienst_antwortet_nicht(buehne):
    # AC-1: GIVEN die App ist geladen / WHEN ein Eintrag angelegt wird und der Dienst gar nicht antwortet
    # THEN erscheint nach rund 10 s „Ohne Netz geht nur Abhaken.“ und die Zeile „Ohne Netz“, ohne Fehler im Browser.
    seite = await buehne["oeffnen"](DESKTOP)
    await expect(spalte(seite, buehne["heute"]).locator(".card").first).to_be_visible()
    angefragt = []
    # „Gar nicht antworten“: Keine Anfrage an das Event kommt mehr durch, auch nicht das Nachladen danach; sonst nähme
    # der erste gelungene Abruf die Zeile „Ohne Netz“ gleich wieder weg.
    await seite.route(EVENT_API, lambda weg: angefragt.append(weg) if SCHNELL.search(weg.request.url) else None)
    await schnell_eintragen(seite, buehne, "15:00 Kaffee")
    await warte_bis(lambda: angefragt)
    await seite.wait_for_timeout(200)
    await expect(seite.locator("#meldung")).to_be_hidden()
    await seite.clock.fast_forward(10_500)
    await expect(seite.locator("#meldung")).to_have_text("Ohne Netz geht nur Abhaken.")
    await expect(seite.locator("#netz")).to_be_visible()
    assert not seite.fehler, seite.fehler


async def test_zeitgrenze_inhalt_der_antwort_haengt(buehne):
    # AC-2: GIVEN die App ist geladen / WHEN die Köpfe kommen, der Inhalt aber nie fertig wird
    # THEN endet die Anfrage ebenso nach rund 10 s mit derselben Meldung.
    seite = await buehne["oeffnen"](DESKTOP)
    await expect(spalte(seite, buehne["heute"]).locator(".card").first).to_be_visible()
    await seite.evaluate(HAENGENDER_INHALT)  # jede Antwort des Events hängt, auch die des Nachladens (siehe AC-1)
    await schnell_eintragen(seite, buehne, "15:00 Kaffee")
    await seite.wait_for_timeout(300)
    await expect(seite.locator("#meldung")).to_be_hidden()
    await seite.clock.fast_forward(10_500)
    await expect(seite.locator("#meldung")).to_have_text("Ohne Netz geht nur Abhaken.")
    await expect(seite.locator("#netz")).to_be_visible()
    assert not seite.fehler, seite.fehler


async def test_zeitgrenze_neues_event_ohne_antwort(ohne_event):
    # AC-3: GIVEN die Seite „Event anlegen“ (/neu) / WHEN beim Senden der Dienst nicht antwortet
    # THEN zeigt sie nach rund 10 s „Keine Verbindung. Bitte gleich noch einmal versuchen.“ und bleibt bedienbar.
    seite = await ohne_event["oeffnen"]("/neu")
    await seite.clock.install()
    angefragt = []
    await seite.route("**/api/neu", lambda weg: angefragt.append(weg))  # nie beantwortet
    await neu_ausfuellen(seite, "Sommerfest am See", "2027-07-02", "2027-07-04", "Mara")
    knopf = seite.get_by_role("button", name="Event anlegen")
    await knopf.click()
    await warte_bis(lambda: angefragt)
    await expect(knopf).to_be_disabled()
    await seite.clock.fast_forward(10_500)
    await expect(seite.get_by_role("alert")).to_have_text("Keine Verbindung. Bitte gleich noch einmal versuchen.")
    await expect(knopf).to_be_enabled()
    assert not seite.fehler, seite.fehler


async def test_zeitgrenze_antwort_kurz_vor_der_grenze_gilt(buehne):
    # AC-4: GIVEN eine Antwort kommt nach 9 s / WHEN die Zeitgrenze von 10 s gilt
    # THEN wird sie normal verarbeitet: kein Abbruch, keine Meldung, der Eintrag ist angelegt.
    seite = await buehne["oeffnen"](DESKTOP)
    await expect(spalte(seite, buehne["heute"]).locator(".card").first).to_be_visible()
    weiter, angefragt = asyncio.Event(), []

    async def spaet(weg):
        angefragt.append(weg)
        await weiter.wait()
        await weg.continue_()
    await seite.route(SCHNELL, spaet)
    await schnell_eintragen(seite, buehne, "15:00 Kaffee")
    await warte_bis(lambda: angefragt)
    await seite.clock.fast_forward(9_000)
    weiter.set()
    await warte_bis(lambda: any(e["titel"] == "Kaffee" for e in buehne["planer"].eintraege(buehne["nr"])))
    await expect(spalte(seite, buehne["heute"]).locator(".card", has_text="Kaffee")).to_be_visible()
    await seite.wait_for_timeout(300)
    await expect(seite.locator("#meldung")).to_be_hidden()
    await expect(seite.locator("#netz")).to_be_hidden()
    assert not seite.fehler, seite.fehler


@pytest.mark.parametrize("datei", ["app.js", "seite.js"])
def test_zeitgrenze_jeder_abruf_laeuft_ueber_den_baustein(datei):
    # AC-5: Kein `fetch(` außerhalb des Bausteins `anfrage` (genau ein Aufruf, und der steht in ihm).
    quelle = open(os.path.join(os.path.dirname(__file__), "..", "paula", "web", datei), encoding="utf-8").read()
    baustein = re.search(r"\n(?:export )?async function anfrage\(.*?\n}\n", quelle, re.S)
    assert baustein, "Baustein anfrage fehlt"
    assert quelle.count("fetch(") == 1 and "fetch(" in baustein.group(0)


# ---- „Kein Netz“ und „Dienst gestört“ getrennt (Issue #74, PWA-07) --------------------------------------------------
# Kein Netz: `set_offline` oder eine abgebrochene Anfrage; gestört: 502 mit einer HTML-Seite (wie von Nginx), ohne
# `meldung`. Die App fragt im Takt (4 s) selbst nach; die Uhr der Seite wird dafür vorgespult.
STOERUNG_HTML = "<html><head><title>502 Bad Gateway</title></head><body><h1>502 Bad Gateway</h1></body></html>"
START_OHNE_NETZ = "Keine Verbindung. Paula versucht es gleich von selbst wieder."
START_GESTOERT = "Paula ist gerade gestört. Es geht gleich von selbst weiter."
ZEILE_OHNE_NETZ = "Ohne Netz, Haken werden nachgetragen"
ZEILE_GESTOERT = "Paula ist gerade gestört, Haken werden nachgetragen"
ERSATZ_DE, ERSATZ_EN = "Paula ist gerade nicht erreichbar.", "Paula can’t be reached right now."
PLAN_VERGESSEN = "localStorage.removeItem('paula.plan.' + location.pathname.split('/')[2])"
# Merkt sich, ob der Ersatzsatz je sichtbar war (innerText zählt nur Sichtbares), ab dem fertigen Gerüst.
ERSATZ_BEOBACHTEN = """(() => { window.__ersatzGesehen = false;
  const pruefen = () => { if ((document.body?.innerText || '').includes('%s')) window.__ersatzGesehen = true; };
  document.addEventListener('DOMContentLoaded', () => {
    pruefen();
    new MutationObserver(pruefen).observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true });
  }); })()""" % ERSATZ_DE
NETZ_TEXTE = {
    "app.netz.gestoert": ("Paula ist gerade gestört, Haken werden nachgetragen",
                          "Paula is having trouble, ticks will be sent later"),
    "app.fehler.gestoert": ("Paula ist gerade gestört. Bitte gleich noch einmal versuchen.",
                            "Paula is having trouble right now. Please try again in a moment."),
    "app.start.ohne_netz": ("Keine Verbindung. Paula versucht es gleich von selbst wieder.",
                            "No connection. Paula will try again on her own shortly."),
    "app.start.gestoert": ("Paula ist gerade gestört. Es geht gleich von selbst weiter.",
                           "Paula is having trouble right now. She will carry on by herself shortly."),
}


async def stoerung(weg):
    await weg.fulfill(status=502, content_type="text/html", body=STOERUNG_HTML)


async def von_selbst(seite, pruefung, sekunden=30):
    """Wartet, bis die App im Takt selbst nachgefragt hat und `pruefung` (async, ohne Argument) zutrifft."""
    for _ in range(int(sekunden * 2)):
        if await pruefung():
            return
        await seite.clock.fast_forward(4_100)
        await asyncio.sleep(0.5)
    assert await pruefung()


def js(ausdruck):
    return lambda seite: (lambda: seite.evaluate(ausdruck))


PLAN_DA_ZEILE_WEG = js("!!document.querySelector('#pager .card, #board .card') && document.getElementById('netz').hidden"
                       " && document.getElementById('hinweis').hidden")


def test_texte_fuer_kein_netz_und_stoerung_in_beiden_katalogen():
    # AC-7: Die neuen Texte stehen mit dem Wortlaut der Spec in beiden Katalogen.
    from paula import texte_de, texte_en
    for schluessel, (deutsch, englisch) in NETZ_TEXTE.items():
        assert texte_de.TEXTE.get(schluessel) == deutsch, schluessel
        assert texte_en.TEXTE.get(schluessel) == englisch, schluessel


async def test_start_ohne_plan_und_ohne_netz_zeigt_einen_satz(buehne):
    # AC-1: GIVEN kein Plan auf dem Gerät und kein Netz / WHEN die App startet
    # THEN steht an Stelle des Plans „Keine Verbindung. Paula versucht es gleich von selbst wieder.“
    seite = await buehne["oeffnen"](HANDY)
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await helfer_bereit(seite)  # App und Texte liegen im Vorrat, nur der Plan nicht
    await seite.context.set_offline(True)
    await seite.evaluate(PLAN_VERGESSEN)
    await seite.reload()
    hinweis = seite.locator("#hinweis")
    await expect(hinweis).to_have_text(START_OHNE_NETZ)
    await expect(hinweis).to_be_visible()
    await expect(seite.locator("#pager .card")).to_have_count(0)


async def test_start_ohne_plan_bei_stoerung_nennt_die_stoerung(buehne):
    # AC-2: GIVEN kein Plan auf dem Gerät / WHEN der Dienst beim Start 502 mit einer HTML-Seite schickt
    # THEN steht an Stelle des Plans „Paula ist gerade gestört. Es geht gleich von selbst weiter.“
    seite = await buehne["oeffnen"](HANDY)
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await seite.route(EVENT_API, stoerung)
    await seite.evaluate(PLAN_VERGESSEN)
    await seite.reload()
    hinweis = seite.locator("#hinweis")
    await expect(hinweis).to_have_text(START_GESTOERT)
    await expect(hinweis).to_be_visible()


async def test_start_mit_plan_bei_stoerung_zeigt_den_plan_vom_geraet(buehne):
    # AC-3: GIVEN ein Plan liegt auf dem Gerät / WHEN der Dienst beim Start 502 mit HTML schickt
    # THEN zeigt die App den Plan vom Gerät und oben die Zeile „Paula ist gerade gestört, Haken werden nachgetragen“.
    seite = await buehne["oeffnen"](HANDY)
    karte = seite.locator("#pager .card", has_text="Kartoffelsalat vorbereiten")
    await expect(karte).to_be_visible()
    await seite.route(EVENT_API, stoerung)
    await seite.reload()
    await expect(karte).to_be_visible()
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    zeile = seite.locator("#netz")
    await expect(zeile).to_have_text(ZEILE_GESTOERT)
    await expect(zeile).to_be_visible()
    await expect(seite.locator("#hinweis")).to_be_hidden()


@pytest.mark.parametrize("fall", ["stoerung_mit_plan", "stoerung_ohne_plan", "ohne_netz_ohne_plan"])
async def test_nach_stoerung_oder_ohne_netz_geht_es_von_selbst_weiter(buehne, fall):
    # AC-4: GIVEN die App zeigt eine Störung oder „Ohne Netz“, auch ohne Plan beim Start / WHEN der Dienst wieder
    # normal antwortet / THEN verschwindet die Zeile bzw. der Satz von selbst, ohne Neuladen, und der Plan erscheint.
    seite = await buehne["oeffnen"](HANDY)
    karte = seite.locator("#pager .card", has_text="Kartoffelsalat vorbereiten")
    await expect(karte).to_be_visible()
    await helfer_bereit(seite)
    ohne_netz = fall.startswith("ohne_netz")
    if ohne_netz:
        await seite.context.set_offline(True)
    else:
        await seite.route(EVENT_API, stoerung)
    if fall.endswith("ohne_plan"):
        await seite.evaluate(PLAN_VERGESSEN)
    await seite.reload()
    zeile, hinweis = seite.locator("#netz"), seite.locator("#hinweis")
    if fall == "stoerung_mit_plan":
        await expect(karte).to_be_visible()
        await expect(zeile).to_have_text(ZEILE_GESTOERT)
    else:
        await expect(hinweis).to_have_text(START_OHNE_NETZ if ohne_netz else START_GESTOERT)
    await seite.evaluate("window.__ohneNeuladen = true")
    if ohne_netz:
        await seite.context.set_offline(False)
    else:
        await seite.unroute(EVENT_API)
    await von_selbst(seite, PLAN_DA_ZEILE_WEG(seite))
    await expect(karte).to_be_visible()
    await expect(zeile).to_be_hidden()
    await expect(hinweis).to_be_hidden()
    assert await seite.evaluate("window.__ohneNeuladen === true"), "die Seite wurde neu geladen"


async def test_stoerung_nach_ohne_netz_laesst_die_zeile_stehen(buehne):
    # AC-5: GIVEN die App ist geladen und „Ohne Netz“ steht oben / WHEN der Dienst mit 502 antwortet
    # THEN verschwindet die Zeile nicht, sondern zeigt „gestört“ (kein „wieder da“ ohne echte Antwort).
    seite = await buehne["oeffnen"](DESKTOP)
    await expect(spalte(seite, buehne["heute"]).locator(".card").first).to_be_visible()
    zeile = seite.locator("#netz")
    await expect(zeile).to_be_hidden()
    zustand, gestoert = {"art": "ohne"}, []

    async def dienst(weg):
        if zustand["art"] == "ohne":
            await weg.abort()
        else:
            gestoert.append(weg.request.url)
            await stoerung(weg)
    await seite.route(EVENT_API, dienst)
    await von_selbst(seite, js("!document.getElementById('netz').hidden")(seite))
    await expect(zeile).to_have_text(ZEILE_OHNE_NETZ)
    zustand["art"] = "gestoert"

    async def beantwortet():
        return bool(gestoert)
    await von_selbst(seite, beantwortet)
    await seite.wait_for_timeout(300)
    await expect(zeile).to_be_visible()
    await expect(zeile).to_have_text(ZEILE_GESTOERT)


@pytest.mark.parametrize("grund", ["kein_netz", "stoerung"])
async def test_ohne_texte_im_vorrat_steht_ein_fester_ersatzsatz(buehne, browser, grund):
    # AC-6: GIVEN kein Plan und keine Texte im Vorrat / WHEN beim Start kein Netz ist oder der Dienst 502 schickt
    # THEN steht an Stelle des Plans „Paula ist gerade nicht erreichbar. / Paula can’t be reached right now.“;
    # im Normalstart ist dieser Satz nie sichtbar.
    # Ohne Service Worker gibt es keinen Vorrat: Texte kommen nur aus dem Netz, und das fällt hier aus.
    kontext = await browser.new_context(viewport={"width": HANDY[0], "height": HANDY[1]}, locale="de-DE",
                                        timezone_id="Europe/Berlin", service_workers="block")
    schluessel = buehne["event"]["schluessel"]
    await kontext.add_init_script(
        f"if(!localStorage.getItem('paula.{schluessel}'))localStorage.setItem('paula.{schluessel}', '{{\"ich\": {buehne['personen']['Ida']}}}')")
    await kontext.add_init_script(ERSATZ_BEOBACHTEN)
    seite = await kontext.new_page()
    await seite.clock.set_fixed_time(buehne["heute"] + "T10:00:00")

    async def langsam(weg):  # Normalstart mit etwas Wartezeit auf den Plan: auch dabei kein Aufblitzen
        await asyncio.sleep(0.3)
        await weg.continue_()
    await seite.route(EVENT_API, langsam)
    await seite.goto(buehne["adresse"])
    await expect(seite.locator("#pager .card", has_text="Kartoffelsalat vorbereiten")).to_be_visible()
    await seite.wait_for_timeout(300)
    assert await seite.evaluate("window.__ersatzGesehen") is False, "Ersatzsatz im Normalstart sichtbar"
    await seite.unroute(EVENT_API)
    await seite.route(EVENT_API, (lambda weg: weg.abort()) if grund == "kein_netz" else stoerung)
    await seite.route(re.compile(r"/api/texte/"), lambda weg: weg.abort())
    await seite.evaluate(PLAN_VERGESSEN)
    await seite.reload()
    seite_text = seite.locator("body")
    await expect(seite_text).to_contain_text(ERSATZ_DE, use_inner_text=True)
    await expect(seite_text).to_contain_text(ERSATZ_EN, use_inner_text=True)
    await kontext.close()


# ---- „Stand von …“ an gespeicherten Daten (Issue #76, PWA-16) ---------------------------------------------------------

ORT_VORRAT = "'paula.plan.' + location.pathname.split('/')[2]"
# Vorrat neu schreiben: mit Hülle (v2) und einem Abrufzeitpunkt in Ortszeit des Browsers; ohne Zeit: der Plan allein (alter Stand).
VORRAT_SETZEN = """([jahr, monat, tag, std, min, tage_zurueck, huelle]) => {
  const ort = %s, roh = JSON.parse(localStorage.getItem(ort)), plan = roh.plan || roh;
  let zeit = new Date(jahr, monat - 1, tag, std, min);
  if (tage_zurueck) zeit = new Date(Date.now() - tage_zurueck * 86400000);
  localStorage.setItem(ort, JSON.stringify(huelle ? { v: 2, abgerufen: zeit.toISOString(), plan } : plan));
}""" % ORT_VORRAT


async def vorrat_stand_setzen(seite, *, ort=(2026, 12, 27, 14, 5), tage_zurueck=0, huelle=True):
    await seite.evaluate(VORRAT_SETZEN, [*ort, tage_zurueck, huelle])


async def test_vorrat_traegt_den_abrufzeitpunkt_in_einem_eintrag(buehne):
    # AC-1: GIVEN die App hat den Plan geladen / WHEN der Vorrat gelesen wird / THEN steht in einem einzigen Eintrag
    # der Plan samt Abrufzeitpunkt (nicht älter als eine Minute).
    seite = await buehne["oeffnen"](HANDY)
    await expect(seite.locator("#pager .card", has_text="Kartoffelsalat vorbereiten")).to_be_visible()
    roh = await seite.evaluate(f"JSON.parse(localStorage.getItem({ORT_VORRAT}))")
    assert roh["v"] == 2 and roh["plan"]["event"]["titel"] == "Weihnachtstage", roh.keys()
    alter = await seite.evaluate(f"Date.now() - Date.parse(JSON.parse(localStorage.getItem({ORT_VORRAT})).abgerufen)")
    assert 0 <= alter < 60_000, alter


@pytest.mark.parametrize("grund", ["ohne_netz", "stoerung"])
async def test_ohne_netz_steht_der_stand_unter_der_zeile(buehne, grund):
    # AC-2/AC-3/AC-4: GIVEN ein Vorrat mit Stand 27.12. 14:05 / WHEN die App ohne Netz bzw. bei Störung startet
    # THEN zeigt sie den Plan, die Netz-Zeile und darunter „Stand von So., 27.12., 14:05“; mit dem Netz gehen beide weg.
    seite = await buehne["oeffnen"](HANDY)
    karte = seite.locator("#pager .card", has_text="Kartoffelsalat vorbereiten")
    await expect(karte).to_be_visible()
    await helfer_bereit(seite)
    await vorrat_stand_setzen(seite)
    if grund == "ohne_netz":
        await seite.context.set_offline(True)
    else:
        await seite.route(EVENT_API, stoerung)
    await seite.reload()
    await expect(karte).to_be_visible()
    zeile, stand = seite.locator("#netz"), seite.locator("#stand")
    await expect(zeile).to_have_text(ZEILE_OHNE_NETZ if grund == "ohne_netz" else ZEILE_GESTOERT)
    await expect(stand).to_be_visible()
    await expect(stand).to_have_text("Stand von So., 27.12., 14:05")
    await seite.evaluate("window.__ohneNeuladen = true")
    if grund == "ohne_netz":
        await seite.context.set_offline(False)
    else:
        await seite.unroute(EVENT_API)
    await von_selbst(seite, PLAN_DA_ZEILE_WEG(seite))
    await expect(stand).to_be_hidden()
    assert await seite.evaluate("window.__ohneNeuladen === true"), "die Seite wurde neu geladen"


async def test_stand_in_englisch(buehne):
    # AC-3 (Englisch): „As of …“ in der Sprache der App.
    seite = await buehne["oeffnen"](HANDY)
    await expect(seite.locator("#pager .card", has_text="Kartoffelsalat vorbereiten")).to_be_visible()
    await helfer_bereit(seite)
    await vorrat_stand_setzen(seite)
    await seite.evaluate(f"(() => {{ const o = {ORT_VORRAT}, r = JSON.parse(localStorage.getItem(o)); r.plan.event.sprache = 'en'; "
                         "r.plan.personen.forEach(p => { p.sprache = 'en'; }); localStorage.setItem(o, JSON.stringify(r)); })()")
    await seite.context.set_offline(True)
    await seite.reload()
    await expect(seite.locator("#stand")).to_have_text(re.compile(r"^As of \w{3},? 12/27(/\d+)?, 2:05\s?PM$"))


async def test_alter_vorrat_ohne_huelle_zeigt_keinen_stand(buehne):
    # AC-5: GIVEN ein Vorrat ohne Hülle (alter Stand) / WHEN die App ohne Netz startet / THEN Plan, aber keine Stand-Zeile.
    seite = await buehne["oeffnen"](HANDY)
    karte = seite.locator("#pager .card", has_text="Kartoffelsalat vorbereiten")
    await expect(karte).to_be_visible()
    await helfer_bereit(seite)
    await vorrat_stand_setzen(seite, huelle=False)
    await seite.context.set_offline(True)
    await seite.reload()
    await expect(karte).to_be_visible()
    await expect(seite.locator("#netz")).to_be_visible()
    await expect(seite.locator("#stand")).to_be_hidden()


async def test_zu_alter_vorrat_wird_nicht_mehr_gezeigt(buehne):
    # AC-6: GIVEN ein Vorrat, der 31 Tage alt ist / WHEN die App ohne Netz startet / THEN nicht der Plan, sondern
    # „Keine Verbindung …“; der Vorrat ist gelöscht.
    seite = await buehne["oeffnen"](HANDY)
    await expect(seite.locator("#pager .card", has_text="Kartoffelsalat vorbereiten")).to_be_visible()
    await helfer_bereit(seite)
    await vorrat_stand_setzen(seite, tage_zurueck=31)
    await seite.context.set_offline(True)
    await seite.reload()
    await expect(seite.locator("#hinweis")).to_have_text(START_OHNE_NETZ)
    await expect(seite.locator("#pager .card")).to_have_count(0)
    assert await seite.evaluate(f"localStorage.getItem({ORT_VORRAT})") is None
