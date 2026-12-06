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


# Genau ein Emoji, ohne Bibliothek: Bauform aus Grundzeichen mit der Unicode-Eigenschaft Extended_Pictographic, optional
# Variantenzeichen (U+FE0F) und Hautton, beliebig oft mit dem Verbindungszeichen U+200D verbunden; dazu die Sonderformen
# Flagge aus zwei Regionalzeichen, Tastenzeichen (1️⃣) und Flagge mit Kennzeichen-Folge (🏴 + Kennzeichen + Abschluss).
# Die Bereiche sind ein fester Stand von Extended_Pictographic, je Codepunkt aus Chromium ermittelt
# (/\p{Extended_Pictographic}/u), damit Dienst und Browser (EMOJI_FORM in app.js) dasselbe annehmen. Bei einer neuen
# Unicode-Version neu ermitteln; der Gleichlauf-Test in tests/test_oberflaeche.py zeigt Abweichungen.
_EMOJI_GRUND = (
    "\u00a9\u00ae\u203c\u2049\u2122\u2139\u2194-\u2199\u21a9-\u21aa\u231a-\u231b\u2328\u23cf\u23e9-\u23f3"
    "\u23f8-\u23fa\u24c2\u25aa-\u25ab\u25b6\u25c0\u25fb-\u25fe\u2600-\u2604\u260e\u2611\u2614-\u2615"
    "\u2618\u261d\u2620\u2622-\u2623\u2626\u262a\u262e-\u262f\u2638-\u263a\u2640\u2642\u2648-\u2653"
    "\u265f-\u2660\u2663\u2665-\u2666\u2668\u267b\u267e-\u267f\u2692-\u2697\u2699\u269b-\u269c"
    "\u26a0-\u26a1\u26a7\u26aa-\u26ab\u26b0-\u26b1\u26bd-\u26be\u26c4-\u26c5\u26c8\u26ce-\u26cf\u26d1"
    "\u26d3-\u26d4\u26e9-\u26ea\u26f0-\u26f5\u26f7-\u26fa\u26fd\u2702\u2705\u2708-\u270d\u270f\u2712"
    "\u2714\u2716\u271d\u2721\u2728\u2733-\u2734\u2744\u2747\u274c\u274e\u2753-\u2755\u2757\u2763-\u2764"
    "\u2795-\u2797\u27a1\u27b0\u27bf\u2934-\u2935\u2b05-\u2b07\u2b1b-\u2b1c\u2b50\u2b55\u3030\u303d\u3297"
    "\u3299\U0001f004\U0001f02c-\U0001f02f\U0001f094-\U0001f09f\U0001f0af-\U0001f0b0\U0001f0c0"
    "\U0001f0cf-\U0001f0d0\U0001f0f6-\U0001f0ff\U0001f170-\U0001f171\U0001f17e-\U0001f17f\U0001f18e"
    "\U0001f191-\U0001f19a\U0001f1ae-\U0001f1e5\U0001f201-\U0001f20f\U0001f21a\U0001f22f"
    "\U0001f232-\U0001f23a\U0001f23c-\U0001f23f\U0001f249-\U0001f25f\U0001f266-\U0001f321"
    "\U0001f324-\U0001f393\U0001f396-\U0001f397\U0001f399-\U0001f39b\U0001f39e-\U0001f3f0"
    "\U0001f3f3-\U0001f3f5\U0001f3f7-\U0001f3fa\U0001f400-\U0001f4fd\U0001f4ff-\U0001f53d"
    "\U0001f549-\U0001f54e\U0001f550-\U0001f567\U0001f56f-\U0001f570\U0001f573-\U0001f57a\U0001f587"
    "\U0001f58a-\U0001f58d\U0001f590\U0001f595-\U0001f596\U0001f5a4-\U0001f5a5\U0001f5a8"
    "\U0001f5b1-\U0001f5b2\U0001f5bc\U0001f5c2-\U0001f5c4\U0001f5d1-\U0001f5d3\U0001f5dc-\U0001f5de"
    "\U0001f5e1\U0001f5e3\U0001f5e8\U0001f5ef\U0001f5f3\U0001f5fa-\U0001f64f\U0001f680-\U0001f6c5"
    "\U0001f6cb-\U0001f6d2\U0001f6d5-\U0001f6e5\U0001f6e9\U0001f6eb-\U0001f6f0\U0001f6f3-\U0001f6ff"
    "\U0001f7da-\U0001f7ff\U0001f80c-\U0001f80f\U0001f848-\U0001f84f\U0001f85a-\U0001f85f"
    "\U0001f888-\U0001f88f\U0001f8ae-\U0001f8af\U0001f8bc-\U0001f8bf\U0001f8c2-\U0001f8cf"
    "\U0001f8d9-\U0001f8ff\U0001f90c-\U0001f93a\U0001f93c-\U0001f945\U0001f947-\U0001f9ff"
    "\U0001fa58-\U0001fa5f\U0001fa6e-\U0001faff\U0001fc00-\U0001fffd"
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
