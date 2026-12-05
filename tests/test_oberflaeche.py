"""Die Web-App im echten Browser (Playwright, Chromium), in Handy-, Tablet- und Desktop-Breite.

Alle Daten sind erfunden (tests/beispiel.py). „Heute“ ist im Browser auf den zweiten Tag des Beispiels gestellt.
Ohne installiertes Playwright werden diese Tests übersprungen; `PAULA_CHROMIUM` nennt bei Bedarf einen
vorhandenen Browser (siehe docs/umsetzung.md).
"""
import asyncio
import json
import os
import re

import pytest

pytest.importorskip("playwright")
from playwright.async_api import async_playwright, expect  # noqa: E402

import beispiel  # noqa: E402
from paula.dienst import app_bauen  # noqa: E402
from paula.einstellungen import Einstellungen  # noqa: E402

HANDY, TABLET, DESKTOP = (390, 844), (820, 1100), (1280, 900)
# Ob ein Test-Browser Mitteilungen erlaubt, hängt von seiner Bauart ab (ohne Fenster sind sie gesperrt). Die Tests
# legen es deshalb selbst fest: noch nicht gefragt; wer fragt, bekommt die Erlaubnis.
ERLAUBNIS = """(() => { let stand = '%s';
  Object.defineProperty(Notification, 'permission', { get: () => stand });
  Notification.requestPermission = async () => (stand = 'granted'); })()"""


@pytest.fixture
async def browser():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get("PAULA_CHROMIUM") or None)
        yield b
        await b.close()


@pytest.fixture
async def buehne(aiohttp_server, planer, browser):
    """Dienst mit Beispiel-Event und eine Funktion, die die App in einer Größe öffnet."""
    daten = beispiel.anlegen(planer)
    server = await aiohttp_server(app_bauen(Einstellungen(daten=":memory:"), planer))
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

    daten.update(oeffnen=oeffnen, planer=planer, nr=daten["event"]["id"], adresse=adresse)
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
    # Alle Spalten nebeneinander, gleich breit, nichts rollt seitwärts.
    breiten = await seite.locator("#board .col").evaluate_all("s => s.map(e => Math.round(e.getBoundingClientRect().width))")
    assert max(breiten) - min(breiten) <= 1
    assert await seite.evaluate("(b => b.scrollWidth <= b.clientWidth)(document.querySelector('#board'))")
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
    await karte.press("Enter")  # Karten lassen sich mit der Tastatur öffnen
    dialog = seite.locator("#dlg")
    await expect(dialog.locator(".subs label")).to_have_text(["Kartoffeln kochen", "Brühe ansetzen", "Gurken schneiden", "Abschmecken"])
    await dialog.get_by_label("Gurken schneiden").check()
    await expect(karte.locator(".cnt")).to_have_text("3/4")
    assert [u["erledigt"] for u in eintrag(buehne, "Kartoffelsalat vorbereiten")["unterpunkte"]] == [True, True, True, False]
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
    await expect(dialog.locator(".vt")).to_have_text("🕯️ Festtafel decken")
    assert not seite.fehler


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
    await expect(heute.locator(".card", has_text="Weihnachtslieder")).to_be_visible(timeout=10000)
    await expect(feld).to_have_value("halb getippt")  # Angefangenes übersteht das Auffrischen
    await expect(feld).to_be_focused()
    await seite.wait_for_timeout(4500)
    assert 304 in abfragen and 200 in abfragen  # ohne Neues antwortet der Dienst nur „nichts neu“


async def test_offene_leseansicht_zieht_nach(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await spalte(seite, buehne["heute"]).locator(".card", has_text="Bescherung").click()
    dialog = seite.locator("#dlg")
    nummer = eintrag(buehne, "Bescherung")["id"]
    buehne["planer"].eintrag_aendern(buehne["nr"], nummer, {"ort": "Am Kamin"})
    await expect(dialog.locator(".vl")).to_contain_text("Am Kamin", timeout=10000)
    buehne["planer"].eintrag_loeschen(buehne["nr"], nummer)
    await expect(dialog).to_be_hidden(timeout=10000)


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
        ["Ida", "Kalender abonnieren", "Mit Claude verbinden", "Erinnerungen", "Sprache", "Titel und Zeitraum", "Personen", "Arten",
         "Zusatzfelder", "Event wechseln", "Neues Event", "App installieren"])
    await expect(seite.locator("#dlg .menu small")).to_have_text([
        "Namen wechseln", "Das Event in der eigenen Kalender-App sehen", "Den Planer im Gespräch bedienen",
        "Hinweise auf dem Handy", "Deutsch", "Weihnachtstage · Mi 23. bis So 27. Dezember", "Ida, Karl, Tom, Lea",
        "Programm, Essen, Einkauf, Aufgabe", "Kosten, Wer bringt mit", "Weihnachtstage", "Ein eigenes Event anlegen", "Paula plant auf den Startbildschirm legen"])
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


async def test_kalender_abonnieren_adresse_kopieren(buehne):
    seite = await buehne["oeffnen"](DESKTOP)
    await seite.context.grant_permissions(["clipboard-read", "clipboard-write"])
    await menue(seite, "Kalender abonnieren")
    await expect(seite.locator("#dlg .hint")).to_have_text(
        "Der Kalender hält sich von selbst aktuell; je nach Kalender-App dauert es ein paar Stunden, bis eine Änderung ankommt."
        " Im Kalender erscheinen Programm und Essen, aus „Möglichst bald“ nur Einträge mit Frist.")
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
    await expect(seite.locator("#dlg .hint")).to_contain_text("neue kommen von selbst dazu")
    await seite.locator("#dlg .opt", has_text="Alles").click()
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/kalender/{alle}/alles\.ics$"))
    await seite.locator("#dlg .opt", has_text="Dieses Event").click()
    await expect(seite.locator("#adresse")).to_have_text(re.compile(rf"/kalender/{kalender}/alles\.ics$"))
    await expect(seite.locator("#dlg .hint")).to_contain_text("Programm und Essen")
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
        ["Lea", "Subscribe to calendar", "Connect to Claude", "Reminders", "Language", "Title and period", "People", "Types",
         "Extra fields", "Switch event", "New event", "Install app"])
    await expect(seite.locator("#dlg .menu small").nth(4)).to_have_text("English")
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
    await expect(seite.locator("#dlg .menu small").nth(6)).to_have_text("Ida, Karla, Lea, Greta")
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
    await expect(seite.locator("#dlg .sw span").first).to_have_text("Show in calendar")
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
    await expect(seite.locator("#dlg .menu small").nth(5)).to_have_text("Gartenfest · Fr 2. bis So 4. Juli")
    await expect(seite.locator(".ev h1")).to_have_text("Gartenfest")
    assert planer.event_lesen(neu["id"])["letzter_tag"] == "2027-07-04" and planer.event_lesen(neu["id"])["hat_email"]
    await seite.locator("#dlg .menu button", has_text="Titel und Zeitraum").click()
    assert await seite.input_value("#ev-m") == ""  # die Adresse zeigt die App niemandem
    await expect(seite.locator("#dlg .fld .hint")).to_contain_text("Es ist eine Adresse hinterlegt.")
    await seite.click("#evOhne")
    await warte_bis(lambda: not planer.event_lesen(neu["id"])["hat_email"])
    await expect(seite.locator("#evOhne")).to_have_count(0)
    # Löschen: erst der zweite Tipp; danach geht es zu einem anderen Event, das das Gerät kennt (hier: keines).
    await seite.click("#evWeg")
    await expect(seite.locator("#evWeg")).to_have_text("Wirklich löschen? Alle Einträge verschwinden, für alle.")
    assert len(planer.events()) == 2
    await seite.click("#evWeg")
    await warte_bis(lambda: len(planer.events()) == 1)
    await expect(seite.locator("#hinweis")).to_have_text("Das gibt es nicht (mehr).")
    assert await seite.evaluate("localStorage.getItem('paula.events')") == "[]"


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


async def test_installierte_app_springt_in_das_zuletzt_geoeffnete_event(buehne, browser):
    """Als App gestartet (ohne Adresszeile) öffnet Paula das Event, das zuletzt offen war."""
    planer = buehne["planer"]
    anderes = planer.event_anlegen_durch(buehne["nr"], buehne["personen"]["Ida"], {"titel": "Gartenfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-04"})
    seite = await buehne["oeffnen"](HANDY)
    await expect(seite.locator("#titel")).to_have_text("Weihnachtstage")
    await seite.goto(buehne["adresse"].rsplit("/", 1)[0] + "/" + anderes["schluessel"])
    await seite.locator("#dlg button", has_text="Ida").click()
    await expect(seite.locator("#titel")).to_have_text("Gartenfest")
    # Dasselbe Gerät startet die installierte App: Sie beginnt im Event, aus dem sie installiert wurde.
    await seite.context.add_init_script("matchMedia = (alt => q => q.includes('standalone') ? { matches: true } : alt(q))(matchMedia.bind(window))")
    await seite.goto(buehne["adresse"])
    await expect(seite.locator("#titel")).to_have_text("Gartenfest")
    assert seite.url.endswith("/e/" + anderes["schluessel"])
    await seite.click("#meBtn")
    await expect(seite.locator("#dlg .menu b").last).to_have_text("Neues Event")  # installiert: kein „App installieren“ mehr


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

    return {"oeffnen": oeffnen, "postfach": postfach, "planer": planer}


async def test_link_erneut_schicken(ohne_event):
    seite = await ohne_event["oeffnen"]("/")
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
