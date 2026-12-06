"""Fachregeln ohne Datenhaltung: Prüfen, Ordnen, Schnelleingabe.

Web-App und Konnektor nutzen dieselben Regeln; nichts hiervon kennt HTTP oder SQLite.
"""
from __future__ import annotations

import re
from datetime import date

TAGESZEITEN = ("frueh", "vormittag", "nachmittag", "abend", "irgendwann")
# Ordnungswert in Minuten ab Mitternacht: grobe Tageszeiten stehen zwischen den festen Uhrzeiten (wie im Entwurf).
_ORDNUNG = {"frueh": -1, "vormittag": 540, "nachmittag": 840, "abend": 1080, "irgendwann": 9999}
SPRACHEN = ("de", "en")
DAUER_VORGABE = 60
_UHR = re.compile(r"^([01]?\d|2[0-3])[:.]([0-5]\d)$")
_SCHNELL = re.compile(r"^\s*([01]?\d|2[0-3])[:.]([0-5]\d)(?:\s*Uhr)?\s+(\S.*)$", re.IGNORECASE)


class Fehler(Exception):
    """Fachlicher Fehler; `code` ist zugleich der Schlüssel des Textes im Textkatalog (`fehler.<code>`)."""

    def __init__(self, code: str, **angaben):
        super().__init__(code)
        self.code = code
        self.angaben = angaben


def tag_lesen(wert, code: str = "datum") -> str:
    """Datum als JJJJ-MM-TT prüfen und so zurückgeben."""
    try:
        return date.fromisoformat(str(wert)).isoformat()
    except ValueError:
        raise Fehler(code) from None


def uhrzeit_lesen(wert) -> str:
    """Uhrzeit prüfen und als HH:MM zurückgeben."""
    m = _UHR.match(str(wert).strip())
    if not m:
        raise Fehler("uhrzeit")
    return f"{int(m.group(1)):02d}:{m.group(2)}"


def text_lesen(wert, laenge: int, code: str, pflicht: bool = False) -> str:
    """Freitext säubern (Ränder weg) und auf eine Höchstlänge prüfen."""
    if wert is None:
        wert = ""
    if not isinstance(wert, str):
        raise Fehler(code)
    wert = wert.strip()
    if pflicht and not wert:
        raise Fehler(code)
    if len(wert) > laenge:
        raise Fehler("zu_lang", laenge=laenge)
    return wert


# Genau ein Emoji, ohne Bibliothek: Bauform aus Grundzeichen der Emoji-Bereiche von Unicode, optional Variantenzeichen
# (U+FE0F) und Hautton, beliebig oft mit dem Verbindungszeichen U+200D verbunden; dazu die Sonderformen Flagge aus zwei
# Regionalzeichen, Tastenzeichen (1️⃣) und Flagge mit Kennzeichen-Folge (🏴 + Kennzeichen + Abschluss).
_EMOJI_GRUND = (
    "©®‼⁉™ℹ←-⇿⌀-⏿Ⓜ■-◿☀-➿⤀-⥿"
    "⬀-⯿〰〽㊗㊙\U0001f000-\U0001f1e5\U0001f200-\U0001f3fa\U0001f400-\U0001faff"
)
_EMOJI_TEIL = f"[{_EMOJI_GRUND}]️?[\U0001f3fb-\U0001f3ff]?"
_EMOJI = re.compile(
    rf"{_EMOJI_TEIL}(?:‍{_EMOJI_TEIL})*"
    r"|[\U0001f1e6-\U0001f1ff]{2}"
    r"|[0-9#*]️?⃣"
    r"|\U0001f3f4[\U000e0020-\U000e007e]+\U000e007f"
)
EMOJI_LAENGE = 16


def emoji_lesen(wert) -> str:
    """Emoji eines Eintrags oder einer Art: leer oder genau ein sichtbares Zeichen (Graphem) aus Emojis."""
    if wert is None:
        return ""
    if not isinstance(wert, str):
        raise Fehler("emoji")
    wert = wert.strip()
    if wert and (len(wert) > EMOJI_LAENGE or not _EMOJI.fullmatch(wert)):
        raise Fehler("emoji")
    return wert


def zeit_lesen(wert) -> dict:
    """Zeitangabe eines Eintrags: Uhrzeit mit Dauer oder grobe Tageszeit. Ohne Angabe gilt „irgendwann“."""
    if wert is None:
        return {"art": "tageszeit", "wert": "irgendwann"}
    if not isinstance(wert, dict):
        raise Fehler("zeit")
    if wert.get("art") == "uhrzeit":
        dauer = wert.get("dauer", DAUER_VORGABE)
        if isinstance(dauer, bool) or not isinstance(dauer, int) or not 5 <= dauer <= 24 * 60:
            raise Fehler("dauer")
        return {"art": "uhrzeit", "beginn": uhrzeit_lesen(wert.get("beginn", "")), "dauer": dauer}
    if wert.get("art") == "tageszeit" and wert.get("wert") in TAGESZEITEN:
        return {"art": "tageszeit", "wert": wert["wert"]}
    raise Fehler("zeit")


def minuten(beginn: str) -> int:
    return int(beginn[:2]) * 60 + int(beginn[3:])


def gruppe(zeit: dict | None) -> str | None:
    """Abschnitt des Tages, in dem ein Eintrag steht (Früh, Vormittag, Nachmittag, Abend, Irgendwann)."""
    if zeit is None:
        return None
    if zeit["art"] == "tageszeit":
        return zeit["wert"]
    m = minuten(zeit["beginn"])
    return "vormittag" if m < 720 else "nachmittag" if m < 1080 else "abend"


def ordnung(eintrag: dict) -> tuple:
    """Sortierschlüssel innerhalb einer Spalte.

    Im Tag zählt der Ablauf, in „Möglichst bald“ die Frist (früheste zuerst, ohne Frist am Ende).
    """
    if eintrag["tag"] is None:
        return (0, eintrag["frist"] or "9999-99-99", eintrag["id"])
    zeit = eintrag["zeit"]
    wert = minuten(zeit["beginn"]) if zeit["art"] == "uhrzeit" else _ORDNUNG[zeit["wert"]]
    return (1, TAGESZEITEN.index(gruppe(zeit)), wert, eintrag["id"])


def schnelleingabe(text: str) -> tuple[str, dict]:
    """„15:00 Kaffee“ wird zu Titel „Kaffee“ mit Uhrzeit 15:00 und einer Stunde Dauer; sonst „irgendwann“."""
    m = _SCHNELL.match(text or "")
    if m:
        zeit = {"art": "uhrzeit", "beginn": f"{int(m.group(1)):02d}:{m.group(2)}", "dauer": DAUER_VORGABE}
        return m.group(3).strip(), zeit
    return (text or "").strip(), {"art": "tageszeit", "wert": "irgendwann"}
