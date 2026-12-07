"""Liest PNG-Bilder für die Tests mit Bordmitteln (`zlib`, `struct`), ohne neue Abhängigkeit.

Kann, was die Tests brauchen: 8 Bit je Kanal, RGB (Farbtyp 2) oder RGBA (Farbtyp 6), nicht verschachtelt, alle fünf
Zeilenfilter. Alles andere wird mit einer klaren Meldung abgelehnt, statt falsch gelesen zu werden.
"""
import struct
import zlib
from pathlib import Path

KENNUNG = b"\x89PNG\r\n\x1a\n"
KANAELE = {2: 3, 6: 4}  # Farbtyp -> Bytes je Bildpunkt


class BildFehler(ValueError):
    """Die Datei ist kein PNG oder eines, das dieser Leser nicht kann."""


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else b if pb <= pc else c


def _zeile_entfiltern(art, roh, davor, n):
    """Macht einen Zeilenfilter rückgängig: `roh` ist die gefilterte Zeile, `davor` die fertige Zeile darüber."""
    zeile = bytearray(roh)
    if art == 0:
        return zeile
    for i in range(len(zeile)):
        links = zeile[i - n] if i >= n else 0
        oben = davor[i]
        schraeg = davor[i - n] if i >= n else 0
        if art == 1:
            dazu = links
        elif art == 2:
            dazu = oben
        elif art == 3:
            dazu = (links + oben) // 2
        elif art == 4:
            dazu = _paeth(links, oben, schraeg)
        else:
            raise BildFehler(f"PNG: unbekannter Zeilenfilter {art}")
        zeile[i] = (zeile[i] + dazu) & 255
    return zeile


def lesen(quelle):
    """Gibt (Breite, Höhe, Zeilen); jede Zeile ist eine Liste aus (r, g, b, a). RGB-Bilder bekommen a = 255.
    `quelle` ist ein Pfad oder der Inhalt der Datei als Bytes."""
    daten = bytes(quelle) if isinstance(quelle, (bytes, bytearray)) else Path(quelle).read_bytes()
    if daten[:8] != KENNUNG:
        raise BildFehler("Kein PNG: Die Kennung am Anfang fehlt")
    kopf, gepackt, ort = None, bytearray(), 8
    while ort + 8 <= len(daten):
        laenge, art = struct.unpack(">I4s", daten[ort:ort + 8])
        inhalt = daten[ort + 8:ort + 8 + laenge]
        if art == b"IHDR":
            kopf = struct.unpack(">IIBBBBB", inhalt)
        elif art == b"IDAT":
            gepackt += inhalt
        elif art == b"IEND":
            break
        ort += 12 + laenge
    if kopf is None:
        raise BildFehler("PNG ohne Kopf (IHDR)")
    breite, hoehe, tiefe, farbtyp, _, _, verschachtelt = kopf
    if tiefe != 8 or farbtyp not in KANAELE or verschachtelt:
        raise BildFehler(f"PNG-Format nicht unterstützt: {tiefe} Bit, Farbtyp {farbtyp}, verschachtelt {verschachtelt} "
                         "(gelesen werden 8 Bit, Farbtyp 2 oder 6, nicht verschachtelt)")
    n = KANAELE[farbtyp]
    schritt = breite * n
    roh = zlib.decompress(bytes(gepackt))
    if len(roh) != hoehe * (schritt + 1):
        raise BildFehler(f"PNG: {len(roh)} Bytes Bilddaten, erwartet {hoehe * (schritt + 1)}")
    zeilen, davor = [], bytearray(schritt)
    for y in range(hoehe):
        anfang = y * (schritt + 1)
        davor = _zeile_entfiltern(roh[anfang], roh[anfang + 1:anfang + 1 + schritt], davor, n)
        zeilen.append([(davor[i], davor[i + 1], davor[i + 2], davor[i + 3] if n == 4 else 255)
                       for i in range(0, schritt, n)])
    return breite, hoehe, zeilen
