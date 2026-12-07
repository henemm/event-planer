"""Das maskierbare Symbol der abgelegten App (Issue #27, AC-07): Android schneidet es rund zu.

Geprüft wird der Bildinhalt, nicht das Vorhandensein der Datei (Vorbild: Gregors Randprüfung, hier ohne Pillow und
strenger): Garantiert sichtbar ist nur der Kreis um die Bildmitte mit 80 % der Kante als Durchmesser. Außerhalb darf
nichts vom Zeichen liegen. Die Prüfung trägt ihre Positivkontrolle: Beim randfüllenden Symbol muss sie anschlagen.
"""
import struct
import zlib
from pathlib import Path

import pytest

import bild

# Relativ zur Testdatei, damit ein Lauf aus einer Arbeitskopie nicht die Dateien eines anderen Ordners misst.
WEB = Path(__file__).resolve().parent.parent / "paula" / "web"
MASKE = WEB / "symbol-maske-512.png"
RANDFUELLEND = WEB / "symbol-512.png"
SICHER = 0.8  # Durchmesser des garantiert sichtbaren Kreises als Anteil der Kante


def ausserhalb_des_kreises(pfad, anteil=SICHER):
    """Alle Bildpunkte außerhalb des sicheren Kreises, die nicht exakt die Hintergrundfarbe (Bildpunkt 0, 0) tragen:
    Liste aus (x, y, Farbe). Leer heißt: Das Zeichen liegt ganz im Kreis."""
    breite, hoehe, zeilen = bild.lesen(pfad)
    grund = zeilen[0][0]
    mx, my, radius = breite / 2, hoehe / 2, min(breite, hoehe) * anteil / 2
    return [(x, y, farbe) for y, zeile in enumerate(zeilen) for x, farbe in enumerate(zeile)
            if farbe != grund and (x + 0.5 - mx) ** 2 + (y + 0.5 - my) ** 2 > radius ** 2]


def test_maskierbares_symbol_liegt_im_sicheren_kreis():
    # AC-07: GIVEN symbol-maske-512.png / THEN ist es 512 × 512, ohne durchsichtige Stellen, und außerhalb des Kreises
    # mit 80 % Durchmesser trägt jeder Bildpunkt die Hintergrundfarbe; im Kreis steht das Zeichen.
    breite, hoehe, zeilen = bild.lesen(MASKE)
    assert (breite, hoehe) == (512, 512)
    durchsichtig = [(x, y) for y, zeile in enumerate(zeilen) for x, f in enumerate(zeile) if f[3] < 255]
    assert not durchsichtig, f"{len(durchsichtig)} durchsichtige Bildpunkte, z. B. {durchsichtig[:5]}"
    fremde = ausserhalb_des_kreises(MASKE)
    assert not fremde, (f"{len(fremde)} Bildpunkte des Zeichens liegen außerhalb des Kreises mit {int(SICHER * 100)} % "
                        f"Durchmesser, z. B. {fremde[:5]}: Android schnitte sie weg")
    grund = zeilen[0][0]
    assert any(f != grund for zeile in zeilen for f in zeile), "Das Symbol ist einfarbig: Das Zeichen fehlt"


def test_randpruefung_schlaegt_beim_randfuellenden_symbol_an():
    # AC-07, Positivkontrolle: Dieselbe Prüfung findet beim randfüllenden symbol-512.png Abweichungen. Fände sie dort
    # nichts, mäße sie nichts, und ihr grünes Ergebnis am maskierbaren Symbol wäre wertlos.
    assert ausserhalb_des_kreises(RANDFUELLEND)


def png(breite, hoehe, farbtyp, zeilen, tiefe=8, verschachtelt=0):
    """Baut ein kleines PNG aus fertigen (schon gefilterten) Zeilen: je Zeile (Filter, Bytes)."""
    def stueck(art, inhalt):
        return struct.pack(">I", len(inhalt)) + art + inhalt + struct.pack(">I", zlib.crc32(art + inhalt))
    roh = b"".join(bytes([f]) + bytes(b) for f, b in zeilen)
    gepackt = zlib.compress(roh)
    return (bild.KENNUNG + stueck(b"IHDR", struct.pack(">IIBBBBB", breite, hoehe, tiefe, farbtyp, 0, 0, verschachtelt))
            + stueck(b"IDAT", gepackt[:5]) + stueck(b"IDAT", gepackt[5:]) + stueck(b"IEND", b""))


def test_png_leser_kann_alle_zeilenfilter():
    # Der Leser, auf den sich die Bildprüfungen stützen, rechnet jeden der fünf Zeilenfilter richtig zurück (von Hand
    # gefilterte Zeilen, Daten auf zwei IDAT-Stücke verteilt), liest RGB mit a = 255 und RGBA mit seinem a.
    # Zwei Bildpunkte je Zeile, RGB. Erwartet ist in jeder Zeile (10, 20, 30), (13, 24, 35).
    erste = (0, [10, 20, 30, 13, 24, 35])              # ohne Filter
    sub = (1, [10, 20, 30, 3, 4, 5])                   # Unterschied zum linken Nachbarn
    up = (2, [0, 0, 0, 0, 0, 0])                       # Unterschied zur Zeile darüber
    mittel = (3, [5, 10, 15, 2, 2, 3])                 # minus Mittel aus links und oben (abgerundet)
    paeth = (4, [0, 0, 0, 0, 0, 0])                    # Paeth wählt hier jeweils den Wert darüber
    breite, hoehe, zeilen = bild.lesen(png(2, 5, 2, [erste, sub, up, mittel, paeth]))
    assert (breite, hoehe) == (2, 5)
    assert zeilen == [[(10, 20, 30, 255), (13, 24, 35, 255)]] * 5
    # Paeth mit Auswahl des linken Nachbarn und Überlauf über 255; RGBA behält sein a.
    _, _, rgba = bild.lesen(png(2, 2, 6, [(0, [0, 0, 0, 7, 0, 0, 0, 9]), (4, [250, 1, 2, 3, 10, 0, 0, 0])]))
    assert rgba == [[(0, 0, 0, 7), (0, 0, 0, 9)], [(250, 1, 2, 10), (4, 1, 2, 10)]]


@pytest.mark.parametrize("angaben", [dict(farbtyp=3), dict(farbtyp=2, tiefe=16), dict(farbtyp=6, verschachtelt=1)])
def test_png_leser_lehnt_anderes_format_klar_ab(angaben):
    # Palette, 16 Bit und verschachtelte Bilder kann der Leser nicht; er sagt es, statt Falsches zu liefern.
    with pytest.raises(bild.BildFehler, match="nicht unterstützt"):
        bild.lesen(png(1, 1, angaben["farbtyp"], [(0, [0] * 8)], tiefe=angaben.get("tiefe", 8),
                       verschachtelt=angaben.get("verschachtelt", 0)))
    with pytest.raises(bild.BildFehler, match="Kein PNG"):
        bild.lesen(b"GIF89a" + bytes(20))
