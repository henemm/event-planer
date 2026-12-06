import pytest

from paula import regeln, texte
from paula.einstellungen import laden
from paula.regeln import Fehler


def test_schnelleingabe_mit_uhrzeit():
    assert regeln.schnelleingabe("15:00 Kaffee") == ("Kaffee", {"art": "uhrzeit", "beginn": "15:00", "dauer": 60})
    assert regeln.schnelleingabe(" 9.30 Uhr Brötchen holen ") == ("Brötchen holen", {"art": "uhrzeit", "beginn": "09:30", "dauer": 60})


def test_schnelleingabe_ohne_uhrzeit():
    assert regeln.schnelleingabe("Tisch decken") == ("Tisch decken", {"art": "tageszeit", "wert": "irgendwann"})
    # Eine Zahl am Anfang ist noch keine Uhrzeit.
    assert regeln.schnelleingabe("25 Stühle holen")[1]["art"] == "tageszeit"
    assert regeln.schnelleingabe("15:00")[0] == "15:00"


def test_gruppe_folgt_der_uhrzeit():
    def uhr(beginn):
        return regeln.gruppe({"art": "uhrzeit", "beginn": beginn, "dauer": 60})

    assert [uhr("08:00"), uhr("11:59"), uhr("12:00"), uhr("17:59"), uhr("18:00")] == [
        "vormittag", "vormittag", "nachmittag", "nachmittag", "abend"]
    assert regeln.gruppe({"art": "tageszeit", "wert": "frueh"}) == "frueh"
    assert regeln.gruppe(None) is None


def test_zeit_lesen():
    assert regeln.zeit_lesen(None) == {"art": "tageszeit", "wert": "irgendwann"}
    assert regeln.zeit_lesen({"art": "uhrzeit", "beginn": "7:05"}) == {"art": "uhrzeit", "beginn": "07:05", "dauer": 60}
    for falsch in ({"art": "uhrzeit", "beginn": "25:00"}, {"art": "uhrzeit", "beginn": "10:00", "dauer": 0},
                   {"art": "tageszeit", "wert": "mittags"}, "abend", {}):
        with pytest.raises(Fehler):
            regeln.zeit_lesen(falsch)


def test_kataloge_haben_dieselben_schluessel():
    assert set(texte.KATALOGE["de"]) == set(texte.KATALOGE["en"])
    for katalog in texte.KATALOGE.values():
        assert all(isinstance(t, str) and t for t in katalog.values())


def test_text_und_sprache():
    assert texte.text("en", "art.aufgabe") == "Task"
    assert texte.text("xx", "art.aufgabe") == "Aufgabe"
    assert "60" in texte.text("de", "fehler.zu_lang", laenge=60)
    assert texte.sprache_aus_kopf("en-GB,en;q=0.9,de;q=0.8") == "en"
    assert texte.sprache_aus_kopf("fr-FR, de;q=0.5") == "de"
    assert texte.sprache_aus_kopf(None) == "de"


def test_einstellungen_aus_der_umgebung():
    e = laden({"PAULA_PORT": "9000", "PAULA_ADRESSE": "https://paula.example/", "PAULA_BETREIBER_SCHLUESSEL": "geheim"})
    assert (e.port, e.adresse, e.betreiber_schluessel) == (9000, "https://paula.example", "geheim")
    assert laden({}).betreiber_schluessel == ""


# ---- Emoji: leer oder genau eines (Nachtrag 11) --------------------------------------------------------------------

FAMILIE_VIER_HAUTTOENE = "👨🏽‍👩🏽‍👧🏽‍👦🏽"  # 11 Zeichen, 19 UTF-16-Einheiten
EMOJI_GUT = ("", "🦒", "🏔️", "❤️", "👍🏽", "👨‍👩‍👧‍👦", "🇦🇹", "1️⃣", "🏴󠁧󠁢󠁳󠁣󠁴󠁿",
             "☀️", "✈️", "⭐", "✔", "➡️", "↔️", FAMILIE_VIER_HAUTTOENE)
# „→“ und 🈀 haben nicht die Eigenschaft Extended_Pictographic; 17 Zeichen sind über der Grenze von 16.
EMOJI_SCHLECHT = ("x", "ab", "1", "🎉🎉", "🎉x", "x🎉", "🇦🇹🇩🇪", "❤️❤️", "→", "\U0001f200", "‍".join("❤" * 9))


def test_emoji_genau_eines():
    # GIVEN die Regel für `emoji` / WHEN ein Wert gesetzt wird / THEN gilt: leer oder genau ein sichtbares Zeichen.
    for gut in EMOJI_GUT:
        assert regeln.emoji_lesen(gut) == gut, gut
    assert regeln.emoji_lesen(None) == ""
    for schlecht in (*EMOJI_SCHLECHT, 7):
        with pytest.raises(Fehler) as fehler:
            regeln.emoji_lesen(schlecht)
        assert fehler.value.code == "emoji", schlecht
    assert texte.text("de", "fehler.emoji") == "Bitte genau ein Emoji eingeben, keinen Text."
    assert texte.text("en", "fehler.emoji") != texte.text("de", "fehler.emoji")


def test_emoji_alter_regelwidriger_wert_bleibt_bei_anderer_aenderung(fest):
    # GIVEN ein Eintrag, dessen Emoji nach der engeren Regel nicht mehr gilt („→“, früher erlaubt)
    planer, event, personen = fest
    eintrag = planer.eintrag_anlegen(event["id"], {"titel": "Tisch decken", "tag": "2026-12-24", "zustaendig": [personen["Ida"]]})
    planer.db.execute("UPDATE eintraege SET emoji = ? WHERE id = ?", ("→", eintrag["id"]))
    # WHEN ein anderes Feld geändert wird / THEN bleibt das Emoji erhalten; nur ein neu gesetztes `emoji` wird geprüft.
    assert planer.eintrag_aendern(event["id"], eintrag["id"], {"titel": "Tisch festlich decken"})["emoji"] == "→"
    # Derselbe alte Wert, erneut mitgeschickt, gilt nicht als neu gesetzt (Konnektor-Erhalt, test_speicher.py);
    # ein anderer regelwidriger Wert dagegen wird geprüft und abgelehnt, das alte Emoji bleibt.
    with pytest.raises(Fehler):
        planer.eintrag_aendern(event["id"], eintrag["id"], {"emoji": "🈀"})
    assert planer.eintrag_lesen(event["id"], eintrag["id"])["emoji"] == "→"
