"""Der Konnektor für die Claude-App (MCP über HTTP): die zweite Tür neben der Web-App.

Jede Person hat eine eigene Verbindungsadresse (`/mcp/<Verbindungsschlüssel>`); daran erkennt der Planer, wer
spricht. An einer Verbindung hängen alle Events der Person; welches gemeint ist, sagt die Angabe `in_event`
(nötig nur bei mehr als einem Event). Unter dem Schlüssel des Betreibers antwortet stattdessen der Betreiber-Konnektor (Events anlegen, ändern,
löschen). Die Werkzeuge rufen dieselben Methoden von `Planer` auf wie die Web-Schnittstelle; hier wird nur übersetzt:
Namen statt Nummern hinein, kurzer Text heraus. Alle Namen, Beschreibungen und Ausgaben stehen im Textkatalog
(`konnektor.…`), in der Sprache der Person.
"""
from __future__ import annotations

import hmac
from dataclasses import dataclass
from datetime import date

from . import regeln, texte
from .regeln import Fehler
from .speicher import Planer

PROTOKOLLE = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
VERSION = "1"

# Angaben der Werkzeuge (interner Name → Form). Name und Beschreibung je Sprache: konnektor.angabe.<name>.name/.text
_TEXT = {"type": "string"}
_JA_NEIN = {"type": "boolean"}
_ZAHL = {"type": "integer"}
_NAMEN = {"type": "array", "items": {"type": "string"}}
ANGABEN = {
    "nummer": _ZAHL, "titel": _TEXT, "tag": _TEXT, "welcher_tag": _TEXT, "uhrzeit": _TEXT, "dauer": _ZAHL,
    "tageszeit": _TEXT, "frist": _TEXT, "zustaendig": _NAMEN, "alle": _JA_NEIN, "art": _TEXT, "emoji": _TEXT,
    "ort": _TEXT, "notiz": _TEXT, "unterpunkte": _NAMEN, "zusatz": {"type": "object", "additionalProperties": _TEXT},
    "erledigt": _JA_NEIN, "text": _TEXT, "nur_meins": _JA_NEIN, "nur_offen": _JA_NEIN,
    "unterpunkt": {"type": ["integer", "string"]}, "person": _TEXT, "name": _TEXT,
    "sprache": {"type": "string", "enum": list(regeln.SPRACHEN)}, "bezeichnung": _TEXT, "im_kalender": _JA_NEIN,
    "schnelleingabe": _JA_NEIN, "feld": _TEXT, "auf_karte": _JA_NEIN, "erinnerung_eintrag": _JA_NEIN,
    "erinnerung_frist": _JA_NEIN, "event": _ZAHL, "erster_tag": _TEXT, "letzter_tag": _TEXT, "personen": _NAMEN,
    "in_event": {"type": ["integer", "string"]}, "adresse": _TEXT, "anleger": _TEXT, "email": _TEXT,
    "kalender_zeigen": _NAMEN, "kalender_ausblenden": _NAMEN,
}
_EINTRAG = ["titel", "tag", "uhrzeit", "dauer", "tageszeit", "frist", "zustaendig", "alle", "art", "emoji", "ort",
            "notiz", "unterpunkte", "zusatz"]
# Werkzeuge: (interner Name, Angaben, Pflichtangaben, Wirkung). Texte je Sprache: konnektor.werkzeug.<name>.…
WERKZEUGE = (
    ("plan", ["welcher_tag", "nur_meins", "nur_offen"], [], "lesen"),
    ("eintrag_lesen", ["nummer"], ["nummer"], "lesen"),
    ("eintrag_verlauf", ["nummer"], ["nummer"], "lesen"),
    ("eintrag_anlegen", _EINTRAG, ["titel"], "aendern"),
    ("schnelleingabe", ["text", "tag"], ["text"], "aendern"),
    ("eintrag_aendern", ["nummer", *_EINTRAG, "erledigt"], ["nummer"], "aendern"),
    ("eintrag_abhaken", ["nummer", "erledigt"], ["nummer"], "aendern"),
    ("unterpunkt_abhaken", ["nummer", "unterpunkt", "erledigt"], ["nummer", "unterpunkt"], "aendern"),
    ("eintrag_loeschen", ["nummer"], ["nummer"], "loeschen"),
    ("uebersicht", [], [], "lesen"),
    ("person_anlegen", ["name", "sprache", "emoji"], ["name"], "aendern"),
    ("person_aendern", ["person", "name", "sprache", "emoji"], ["person"], "aendern"),
    ("person_entfernen", ["person"], ["person"], "loeschen"),
    ("art_anlegen", ["bezeichnung", "emoji", "im_kalender", "schnelleingabe"], ["bezeichnung"], "aendern"),
    ("art_aendern", ["art", "bezeichnung", "emoji", "im_kalender", "schnelleingabe"], ["art"], "aendern"),
    ("art_loeschen", ["art"], ["art"], "loeschen"),
    ("feld_anlegen", ["bezeichnung", "auf_karte"], ["bezeichnung"], "aendern"),
    ("feld_aendern", ["feld", "bezeichnung", "auf_karte"], ["feld"], "aendern"),
    ("feld_loeschen", ["feld"], ["feld"], "loeschen"),
    ("einstellungen", ["name", "sprache", "erinnerung_eintrag", "erinnerung_frist", "emoji", "kalender_zeigen",
                       "kalender_ausblenden"], [], "aendern"),
    ("meine_events", [], [], "lesen"),
    ("mein_event_anlegen", ["titel", "erster_tag", "letzter_tag", "personen", "email"], ["titel", "erster_tag", "letzter_tag"], "aendern"),
    ("mein_event_aendern", ["titel", "erster_tag", "letzter_tag", "email", "emoji"], [], "aendern"),
    ("mein_event_loeschen", [], ["in_event"], "loeschen"),
    ("event_aufnehmen", ["adresse"], ["adresse"], "aendern"),
)
# Diese Werkzeuge gelten für die ganze Verbindung; alle anderen bekommen die Angabe `in_event` dazu.
OHNE_EVENT = {"meine_events", "mein_event_anlegen", "event_aufnehmen"}
WERKZEUGE = tuple((name, angaben if name in OHNE_EVENT else [*angaben, "in_event"], pflicht, wirkung)
                  for name, angaben, pflicht, wirkung in WERKZEUGE)
BETREIBER_WERKZEUGE = (
    ("events_lesen", [], [], "lesen"),
    ("event_anlegen", ["titel", "erster_tag", "letzter_tag", "personen", "sprache"], ["titel", "erster_tag", "letzter_tag"], "aendern"),
    ("event_aendern", ["event", "titel", "erster_tag", "letzter_tag", "anleger", "emoji"], ["event"], "aendern"),
    ("event_loeschen", ["event"], ["event"], "loeschen"),
)


@dataclass
class Zugang:
    """Wer über den Konnektor spricht: eine Person (mit allen Events ihrer Verbindung) oder der Betreiber."""
    planer: Planer
    sprache: str
    wurzel: str  # öffentliche Adresse der Instanz, für Links und Kalender-Adressen
    stamm: tuple[int, int] | None = None  # Event und Person, über die die Verbindung gefunden wurde
    event_id: int | None = None  # das Event, um das es im laufenden Aufruf geht, und die Person dort
    person_id: int | None = None

    @property
    def betreiber(self) -> bool:
        return self.stamm is None

    def t(self, schluessel: str, /, **angaben) -> str:
        return texte.text(self.sprache, "konnektor." + schluessel, **angaben)


def zugang(planer: Planer, schluessel: str, betreiber_schluessel: str, wurzel: str) -> Zugang:
    """Der Schlüssel aus der Adresse entscheidet; ein unbekannter bekommt keinen Zugang (`Fehler("unbekannt")`)."""
    if betreiber_schluessel and hmac.compare_digest(schluessel.encode(), betreiber_schluessel.encode()):
        return Zugang(planer, texte.VORGABE, wurzel)
    event_id, person_id = planer.person_zu_verbindung(schluessel)
    return Zugang(planer, planer.person_lesen(event_id, person_id)["sprache"], wurzel, (event_id, person_id), event_id, person_id)


def zugang_angemeldet(planer: Planer, verbindung_id: int, wurzel: str) -> Zugang:
    """Zugang über die Anmeldung (Bearer an `/mcp`): dieselbe Verbindung wie ihre Adresse, nie der Betreiber."""
    schluessel = planer._eins("SELECT schluessel FROM verbindungen WHERE id = ?", verbindung_id)["schluessel"]
    return zugang(planer, schluessel, "", wurzel)


def _events_kurz(z: Zugang, events: list[dict]) -> str:
    return "; ".join(z.t("aus.event_kurz", nummer=e["id"], titel=e["titel"], von=e["erster_tag"], bis=e["letzter_tag"]) for e in events)


def _event_waehlen(z: Zugang, werte: dict) -> None:
    """Legt fest, um welches Event der Verbindung es in diesem Aufruf geht.

    Bei einem einzigen Event ist es dieses. Bei mehreren sagt es die Angabe `in_event` (Nummer oder Titel); fehlt
    sie, hilft nur noch die Nummer eines Eintrags (sie gibt es über alle Events hinweg nur einmal).
    """
    meine = z.planer.meine_events(*z.stamm)
    wahl = werte.pop("in_event", None)
    if isinstance(wahl, str):
        wahl = wahl.strip().lstrip("#").strip()
    if wahl in (None, ""):
        treffer = meine if len(meine) == 1 else [e for e in meine if _hat_eintrag(z, e, werte.get("nummer"))]
        if len(treffer) != 1:
            raise Fehler("event_waehlen", events=_events_kurz(z, meine))
    else:
        if isinstance(wahl, str) and wahl.isascii() and wahl.isdigit():
            wahl = int(wahl)
        treffer = [e for e in meine if e["id"] == wahl or (isinstance(wahl, str) and e["titel"].casefold() == wahl.casefold())]
        if len(treffer) != 1:
            raise Fehler("event_unbekannt", events=_events_kurz(z, meine))
    z.event_id, z.person_id = treffer[0]["id"], treffer[0]["ich"]


def _hat_eintrag(z: Zugang, event: dict, nummer) -> bool:
    try:
        z.planer.eintrag_lesen(event["id"], _nummer(nummer))
        return True
    except Fehler:
        return False


# ---- Werkzeugliste in der Sprache der Person ---------------------------------------------------------------------

def _k(sprache: str, schluessel: str) -> str:
    return texte.text(sprache, "konnektor." + schluessel)


def werkzeuge(sprache: str, betreiber: bool = False) -> list[dict]:
    """Die Werkzeuge, wie die Claude-App sie sieht: Namen, Beschreibungen und Angaben aus dem Textkatalog."""
    liste = []
    for name, angaben, pflicht, wirkung in BETREIBER_WERKZEUGE if betreiber else WERKZEUGE:
        eigenschaften = {}
        for angabe in angaben:
            form = dict(ANGABEN[angabe], description=_k(sprache, f"angabe.{angabe}.text"))
            if angabe == "tageszeit":
                form["enum"] = [_k(sprache, "wert." + w) for w in regeln.TAGESZEITEN]
            eigenschaften[_k(sprache, f"angabe.{angabe}.name")] = form
        liste.append({
            "name": _k(sprache, f"werkzeug.{name}.name"),
            "title": _k(sprache, f"werkzeug.{name}.titel"),
            "description": _k(sprache, f"werkzeug.{name}.text"),
            "inputSchema": {"type": "object", "properties": eigenschaften, "additionalProperties": False,
                            "required": [_k(sprache, f"angabe.{a}.name") for a in pflicht]},
            "annotations": {"readOnlyHint": wirkung == "lesen", "destructiveHint": wirkung == "loeschen"},
        })
    return liste


def _intern(betreiber: bool, name, eingabe) -> tuple[str, dict]:
    """Namen von Werkzeug und Angaben zurück in die internen; beide Sprachen gelten (die Person kann sie wechseln)."""
    if eingabe is None:
        eingabe = {}
    if not isinstance(eingabe, dict):
        raise Fehler("eingabe")
    for intern, angaben, pflicht, _ in BETREIBER_WERKZEUGE if betreiber else WERKZEUGE:
        if name not in {_k(s, f"werkzeug.{intern}.name") for s in texte.KATALOGE}:
            continue
        namen = {_k(s, f"angabe.{a}.name"): a for a in angaben for s in texte.KATALOGE}
        if set(eingabe) - set(namen):
            raise Fehler("eingabe")
        werte = {namen[k]: v for k, v in eingabe.items()}
        if any(a not in werte for a in pflicht):
            raise Fehler("eingabe")
        return intern, werte
    raise LookupError(name)


def _wort(schluessel: str, wert) -> bool:
    """Ist `wert` das Wort des Katalogs für `konnektor.wert.<schluessel>` (in einer der Sprachen)?"""
    return isinstance(wert, str) and wert.strip().casefold() in {_k(s, "wert." + schluessel).casefold() for s in texte.KATALOGE}


# ---- Ausgabe: kurzer Text für das Gespräch -----------------------------------------------------------------------

def _tag_text(z: Zugang, tag: str) -> str:
    return z.t("aus.tag", wochentag=z.t(f"wochentag.{date.fromisoformat(tag).weekday()}"), tag=tag)


def _zeit_text(z: Zugang, e: dict, kurz: bool = False) -> str:
    """Uhrzeit von–bis, grobe Tageszeit oder Frist; in der kurzen Zeile bleibt „irgendwann“ weg."""
    if e["tag"] is None:
        return z.t("aus.frist", tag=_tag_text(z, e["frist"])) if e["frist"] else ""
    zeit = e["zeit"]
    if zeit["art"] == "uhrzeit":
        ende = regeln.minuten(zeit["beginn"]) + zeit["dauer"]
        return f"{zeit['beginn']}–{ende // 60 % 24:02d}:{ende % 60:02d}"
    return "" if kurz and zeit["wert"] == "irgendwann" else texte.text(z.sprache, "tageszeit." + zeit["wert"])


def _marke(erledigt: bool) -> str:
    return "✓" if erledigt else "○"


def _titel(s: dict, e: dict) -> str:
    art = _eins(s["arten"], e["art"])
    emoji = e["emoji"] or (art["emoji"] if art else "")
    return f"{emoji} {e['titel']}" if emoji else e["titel"]


def _eins(liste: list[dict], nummer) -> dict | None:
    return next((d for d in liste if d["id"] == nummer), None)


def _wer(z: Zugang, s: dict, e: dict) -> str:
    if e["alle"]:
        return z.t("aus.alle")
    return ", ".join(p["name"] for p in s["personen"] if p["id"] in e["zustaendig"])


def _zeile(z: Zugang, s: dict, e: dict) -> str:
    """Ein Eintrag in einer Zeile, wie auf der Karte: Nummer, Haken, Zeit, Titel, das Wichtigste in Klammern."""
    art = _eins(s["arten"], e["art"])
    fertig = sum(p["erledigt"] for p in e["unterpunkte"])
    klammer = [art["bezeichnung"] if art else "", _wer(z, s, e), e["ort"],
               f"{fertig}/{len(e['unterpunkte'])}" if e["unterpunkte"] else ""]
    klammer = "; ".join(k for k in klammer if k)
    teile = [f"#{e['id']}", _marke(e["erledigt"]), _zeit_text(z, e, kurz=True), _titel(s, e), f"({klammer})" if klammer else ""]
    return " ".join(t for t in teile if t)


def _eintrag_text(z: Zugang, e: dict) -> str:
    """Ein Eintrag mit allen ausgefüllten Angaben, wie die Leseansicht."""
    s = z.planer.stand(z.event_id)
    art = _eins(s["arten"], e["art"])
    wann = z.t("aus.bald") if e["tag"] is None else _tag_text(z, e["tag"])
    zeilen = [f"#{e['id']} {_marke(e['erledigt'])} {_titel(s, e)}",
              z.t("aus.feld.tag", wert=", ".join(t for t in (wann, _zeit_text(z, e)) if t))]
    for feld, wert in (("art", art["bezeichnung"] if art else ""), ("zustaendig", _wer(z, s, e)), ("ort", e["ort"]), ("notiz", e["notiz"])):
        if wert:
            zeilen.append(z.t("aus.feld." + feld, wert=wert))
    zeilen += [f"{f['bezeichnung']}: {e['zusatz'][str(f['id'])]}" for f in s["felder"] if str(f["id"]) in e["zusatz"]]
    if e["unterpunkte"]:
        zeilen.append(z.t("aus.feld.unterpunkte"))
        zeilen += [f"  {n}. {_marke(p['erledigt'])} {p['text']}" for n, p in enumerate(e["unterpunkte"], 1)]
    zeilen.append(_zuletzt_text(z, e))
    return "\n".join(zeilen)


# ---- Verlauf: wer hat wann und wie geändert (Zeiten in Weltzeit, ein Event kennt keine Zeitzone) -------------------

def _v(z: Zugang, schluessel: str, **angaben) -> str:
    """Dieselben Texte wie im Verlauf der App (`app.verlauf.…`)."""
    return texte.text(z.sprache, "app.verlauf." + schluessel, **angaben)


def _weltzeit(am: str) -> str:
    return f"{am[:10]} {am[11:16]}"


def _zuletzt_text(z: Zugang, e: dict) -> str:
    """Letzte Zeile eines Eintrags: wer ihn zuletzt geändert hat, oder bei Einträgen ohne Verlauf, wann er angelegt wurde."""
    letzte = e["zuletzt"]
    if letzte is None:
        return _v(z, "angelegt.am", datum=e["erstellt"][:10])
    claude = letzte["quelle"] == "claude"
    if letzte["art"] == "angelegt":  # seit der Anlage unverändert: wie in der App „Angelegt von …“
        if not letzte["name"]:
            return _v(z, "angelegt.am", datum=e["erstellt"][:10])
        return z.t("aus.eintrag_angelegt.claude" if claude else "aus.eintrag_angelegt", name=letzte["name"], am=_weltzeit(letzte["am"]))
    name = letzte["name"] or _v(z, "jemand")
    return z.t("aus.zuletzt.claude" if claude else "aus.zuletzt", name=name, am=_weltzeit(letzte["am"]))


def _wert_text(z: Zugang, feld: str, wert) -> str:
    """Ein alter oder neuer Wert im Verlauf in Worten; leer wird zum Strich."""
    if feld == "tag":
        return z.t("aus.bald") if wert is None else _tag_text(z, wert)
    if feld == "zeit" and wert:
        if wert["art"] == "uhrzeit":
            ende = regeln.minuten(wert["beginn"]) + wert["dauer"]
            return f"{wert['beginn']}–{ende // 60 % 24:02d}:{ende % 60:02d}"
        return texte.text(z.sprache, "tageszeit." + wert["wert"])
    if feld == "zustaendig":
        return z.t("aus.alle") if wert["alle"] else ", ".join(wert["namen"]) or _v(z, "niemand")
    return wert or _v(z, "leer")


def _angabe_text(z: Zugang, a: dict) -> list[str]:
    feld = a["feld"]
    if feld == "notiz":
        return [_v(z, "notiz")]
    if feld == "erledigt":
        return [_v(z, "erledigt.ja" if a["neu"] else "erledigt.nein")]
    if feld == "unterpunkt":
        return [_v(z, "unterpunkt.ja" if a["neu"] else "unterpunkt.nein", text=a["text"])]
    if feld == "unterpunkte":
        return [_v(z, "unterpunkte." + art, liste=", ".join(a[art])) for art in ("dazu", "weg") if a[art]]
    if feld == "titel":
        return [_v(z, "titel", alt=a["alt"], neu=a["neu"])]
    if feld == "zusatz":
        return [_v(z, "zusatz", name=a["name"], alt=a["alt"] or _v(z, "leer"), neu=a["neu"] or _v(z, "leer"))]
    return [_v(z, feld, alt=_wert_text(z, feld, a["alt"]), neu=_wert_text(z, feld, a["neu"]))]


def _eintrag_verlauf(z, a):
    e = z.planer.eintrag_lesen(z.event_id, _nummer(a["nummer"]))
    verlauf = z.planer.verlauf(z.event_id, e["id"])
    zeilen = [z.t("aus.verlauf.kopf", nummer=e["id"], titel=e["titel"])]
    for zeile in verlauf["aenderungen"]:
        was = [_v(z, "angelegt")] if zeile["art"] == "angelegt" else [t for angabe in zeile["angaben"] for t in _angabe_text(z, angabe)]
        zeilen.append(z.t("aus.verlauf.zeile.claude" if zeile["quelle"] == "claude" else "aus.verlauf.zeile",
                          name=zeile["name"] or _v(z, "jemand"), am=_weltzeit(zeile["am"]), was="; ".join(was)))
    zeilen.append(_v(z, "angelegt.am", datum=verlauf["erstellt"][:10]))
    return "\n".join(zeilen)


def _ja_nein(z: Zugang, wert: bool) -> str:
    return z.t("aus.ja" if wert else "aus.nein")


# ---- Eingabe: Namen und Wörter aus dem Gespräch in die Form von `Planer` ------------------------------------------

def _nummer(wert) -> int:
    if isinstance(wert, bool) or not isinstance(wert, int):
        raise Fehler("eingabe")
    return wert


def _finden(liste: list[dict], feld: str, wert, code: str) -> dict:
    """Person, Art oder Zusatzfeld über den Namen finden (Groß- und Kleinschreibung egal)."""
    if isinstance(wert, str):
        for ding in liste:
            if ding[feld].casefold() == wert.strip().casefold():
                return ding
    raise Fehler(code)


def _tag(wert):
    """Ein Tag als JJJJ-MM-TT; das Wort für „Möglichst bald“ (oder nichts) heißt: ohne festen Tag."""
    return None if wert is None or _wort("bald", wert) else wert


def _eintrag_daten(z: Zugang, a: dict, bisher: dict | None = None) -> dict:
    s = z.planer.stand(z.event_id)
    d = {feld: a[feld] for feld in ("titel", "emoji", "ort", "notiz", "alle", "erledigt") if feld in a}
    if "tag" in a:
        d["tag"] = _tag(a["tag"])
    if "frist" in a:
        d["frist"] = a["frist"] or None
    alt = bisher["zeit"] if bisher and bisher["zeit"] and bisher["zeit"]["art"] == "uhrzeit" else None
    if "uhrzeit" in a and "tageszeit" in a:
        raise Fehler("zeit")
    if "uhrzeit" in a:
        d["zeit"] = {"art": "uhrzeit", "beginn": a["uhrzeit"], "dauer": a.get("dauer", alt["dauer"] if alt else regeln.DAUER_VORGABE)}
    elif "tageszeit" in a:
        wert = next((w for w in regeln.TAGESZEITEN if _wort(w, a["tageszeit"])), None)
        if wert is None:
            raise Fehler("zeit")
        d["zeit"] = {"art": "tageszeit", "wert": wert}
    elif "dauer" in a:
        if not alt:
            raise Fehler("zeit")
        d["zeit"] = {**alt, "dauer": a["dauer"]}
    if "zustaendig" in a:
        if not isinstance(a["zustaendig"], list):
            raise Fehler("eingabe")
        d["zustaendig"] = [_finden(s["personen"], "name", name, "person_unbekannt")["id"] for name in a["zustaendig"]]
    if "art" in a:
        d["art"] = _finden(s["arten"], "bezeichnung", a["art"], "art_unbekannt")["id"] if a["art"] else None
    if "zusatz" in a:
        if not isinstance(a["zusatz"], dict):
            raise Fehler("eingabe")
        d["zusatz"] = {str(_finden(s["felder"], "bezeichnung", k, "feld_unbekannt")["id"]): v for k, v in a["zusatz"].items()}
    if "unterpunkte" in a:
        if not isinstance(a["unterpunkte"], list) or not all(isinstance(p, str) for p in a["unterpunkte"]):
            raise Fehler("unterpunkte")
        # Die Liste ersetzt die alte; ein Punkt mit demselben Text behält seinen Haken.
        frei = list(bisher["unterpunkte"]) if bisher else []
        d["unterpunkte"] = []
        for text in a["unterpunkte"]:
            gleich = next((p for p in frei if p["text"].casefold() == text.strip().casefold()), None)
            if gleich:
                frei.remove(gleich)
            d["unterpunkte"].append({"id": gleich["id"]} if gleich else {"text": text})
    return d


# ---- Werkzeuge einer Person ----------------------------------------------------------------------------------------

def _plan(z: Zugang, a: dict) -> str:
    s = z.planer.stand(z.event_id)
    event, eintraege = s["event"], s["eintraege"]
    if a.get("nur_meins"):
        eintraege = [e for e in eintraege if e["alle"] or z.person_id in e["zustaendig"]]
    if a.get("nur_offen"):
        eintraege = [e for e in eintraege if not e["erledigt"]]
    gefragt = "welcher_tag" in a and a["welcher_tag"] not in (None, "")
    if not gefragt:
        spalten = [None, *event["tage"]]
    elif _wort("bald", a["welcher_tag"]):
        spalten = [None]
    else:
        tag = regeln.tag_lesen(a["welcher_tag"])
        if tag not in event["tage"]:
            raise Fehler("tag_ausserhalb")
        spalten = [tag]
    zeilen = [_kopf(z, event)]
    for spalte in spalten:
        hier = [e for e in eintraege if e["tag"] == spalte]
        # Wie im Board: Am Tag einer Frist steht oben der Hinweis auf noch Offenes aus „Möglichst bald“.
        fristen = [e for e in eintraege if spalte and e["tag"] is None and e["frist"] == spalte and not e["erledigt"]]
        if not hier and not fristen and not gefragt:
            continue
        zeilen += ["", z.t("aus.bald") if spalte is None else _tag_text(z, spalte)]
        if fristen:
            zeilen += [z.t("aus.frist_am_tag"), *(_zeile(z, s, e) for e in fristen)]
        zeilen += [_zeile(z, s, e) for e in hier] or ([] if fristen else [z.t("aus.leer")])
    if len(zeilen) == 1:
        zeilen += ["", z.t("aus.leer")]
    return "\n".join(zeilen)


def _kopf(z: Zugang, event: dict) -> str:
    name = z.planer.person_lesen(z.event_id, z.person_id)["name"]
    return z.t("aus.kopf", titel=event["titel"], von=event["erster_tag"], bis=event["letzter_tag"], name=name)


def _durch(z: Zugang) -> tuple:
    """Für den Verlauf: Es handelt die Person der Verbindung, über Claude."""
    return z.person_id, "claude"


def _eintrag_lesen(z, a):
    return _eintrag_text(z, z.planer.eintrag_lesen(z.event_id, _nummer(a["nummer"])))


def _eintrag_anlegen(z, a):
    return z.t("aus.angelegt") + "\n" + _eintrag_text(z, z.planer.eintrag_anlegen(z.event_id, _eintrag_daten(z, a), durch=_durch(z)))


def _schnelleingabe(z, a):
    eintrag = z.planer.schnelleingabe(z.event_id, {"tag": _tag(a.get("tag")), "text": a["text"]}, z.person_id, durch=_durch(z))
    return z.t("aus.angelegt") + "\n" + _eintrag_text(z, eintrag)


def _eintrag_aendern(z, a):
    nummer = _nummer(a.pop("nummer"))
    bisher = z.planer.eintrag_lesen(z.event_id, nummer)
    eintrag = z.planer.eintrag_aendern(z.event_id, nummer, _eintrag_daten(z, a, bisher), durch=_durch(z))
    return z.t("aus.geaendert") + "\n" + _eintrag_text(z, eintrag)


def _eintrag_abhaken(z, a):
    erledigt = a.get("erledigt", True)
    eintrag = z.planer.eintrag_aendern(z.event_id, _nummer(a["nummer"]), {"erledigt": erledigt}, durch=_durch(z))
    return z.t("aus.abgehakt" if eintrag["erledigt"] else "aus.wieder_offen") + "\n" + _eintrag_text(z, eintrag)


def _unterpunkt_abhaken(z, a):
    nummer, welcher = _nummer(a["nummer"]), a["unterpunkt"]
    punkte = z.planer.eintrag_lesen(z.event_id, nummer)["unterpunkte"]
    if isinstance(welcher, int) and not isinstance(welcher, bool) and 1 <= welcher <= len(punkte):
        punkt = punkte[welcher - 1]
    else:
        punkt = _finden(punkte, "text", welcher, "unbekannt")
    eintrag = z.planer.unterpunkt_setzen(z.event_id, nummer, punkt["id"], {"erledigt": a.get("erledigt", True)}, durch=_durch(z))
    return z.t("aus.geaendert") + "\n" + _eintrag_text(z, eintrag)


def _eintrag_loeschen(z, a):
    eintrag = z.planer.eintrag_lesen(z.event_id, _nummer(a["nummer"]))
    z.planer.eintrag_loeschen(z.event_id, eintrag["id"])
    return z.t("aus.geloescht", was=eintrag["titel"])


def _uebersicht(z, a):
    s = z.planer.stand(z.event_id)
    schnell = _eins(s["arten"], s["event"]["schnell_art"])
    zeilen = [_kopf(z, s["event"]), "", z.t("aus.personen", wert=", ".join(f"{p['emoji']} {p['name']}".strip() for p in s["personen"]) or z.t("aus.keine")), "", z.t("aus.arten")]
    zeilen += [f"- {art['emoji']} {art['bezeichnung']}".replace("  ", " ") + " ("
               + z.t("aus.im_kalender" if art["im_kalender"] else "aus.nicht_im_kalender") + ")" for art in s["arten"]]
    zeilen.append(z.t("aus.schnell", wert=schnell["bezeichnung"] if schnell else z.t("aus.keine")))
    zeilen += ["", z.t("aus.felder")]
    zeilen += [f"- {f['bezeichnung']}" + (" (" + z.t("aus.auf_karte") + ")" if f["auf_karte"] else "") for f in s["felder"]] or ["- " + z.t("aus.keine")]
    return "\n".join(zeilen)


def _person(z, name) -> dict:
    return _finden(z.planer.personen(z.event_id), "name", name, "person_unbekannt")


def _person_anlegen(z, a):
    return z.t("aus.angelegt_was", was=z.planer.person_anlegen(z.event_id, a)["name"])


def _person_aendern(z, a):
    person = _person(z, a.pop("person"))
    return z.t("aus.geaendert_was", was=z.planer.person_aendern(z.event_id, person["id"], a)["name"])


def _person_entfernen(z, a):
    person = _person(z, a["person"])
    z.planer.person_entfernen(z.event_id, person["id"])
    return z.t("aus.entfernt_was", was=person["name"])


def _art(z, bezeichnung) -> dict:
    return _finden(z.planer.arten(z.event_id), "bezeichnung", bezeichnung, "art_unbekannt")


def _art_schnell(z, art: dict, schnell) -> None:
    """„Die Schnelleingabe vergibt diese Art“ ein- oder ausschalten (wie der Schalter in der Verwaltung)."""
    if schnell is None:
        return
    if not isinstance(schnell, bool):
        raise Fehler("eingabe")
    jetzt = z.planer.event_lesen(z.event_id)["schnell_art"]
    if schnell and jetzt != art["id"]:
        z.planer.schnell_art_setzen(z.event_id, {"schnell_art": art["id"]})
    elif not schnell and jetzt == art["id"]:
        z.planer.schnell_art_setzen(z.event_id, {"schnell_art": None})


def _art_anlegen(z, a):
    schnell = a.pop("schnelleingabe", None)
    art = z.planer.art_anlegen(z.event_id, a)
    _art_schnell(z, art, schnell)
    return z.t("aus.angelegt_was", was=art["bezeichnung"])


def _art_aendern(z, a):
    art, schnell = _art(z, a.pop("art")), a.pop("schnelleingabe", None)
    if a:
        art = z.planer.art_aendern(z.event_id, art["id"], a)
    _art_schnell(z, art, schnell)
    return z.t("aus.geaendert_was", was=art["bezeichnung"])


def _art_loeschen(z, a):
    art = _art(z, a["art"])
    z.planer.art_loeschen(z.event_id, art["id"])
    return z.t("aus.geloescht", was=art["bezeichnung"])


def _feld(z, bezeichnung) -> dict:
    return _finden(z.planer.felder(z.event_id), "bezeichnung", bezeichnung, "feld_unbekannt")


def _feld_anlegen(z, a):
    return z.t("aus.angelegt_was", was=z.planer.feld_anlegen(z.event_id, a)["bezeichnung"])


def _feld_aendern(z, a):
    feld = _feld(z, a.pop("feld"))
    return z.t("aus.geaendert_was", was=z.planer.feld_aendern(z.event_id, feld["id"], a)["bezeichnung"])


def _feld_loeschen(z, a):
    feld = _feld(z, a["feld"])
    z.planer.feld_loeschen(z.event_id, feld["id"])
    return z.t("aus.geloescht", was=feld["bezeichnung"])


def _kalender_daten(z, a: dict) -> dict | None:
    """Die Angaben `kalender_zeigen` und `kalender_ausblenden` (Bezeichnungen) in der Form von `kalender_wahl_setzen`.

    Das Wort für „ohne Art“ (beider Sprachen) meint Einträge ohne Art; eine Art, die wirklich so heißt, hat Vorrang.
    Hier wird nur geprüft: unbekannte Bezeichnung oder dieselbe in beiden Listen ist ein Fehler. Ohne Angaben: nichts.
    """
    listen = [(a.pop(angabe), zeigen) for angabe, zeigen in (("kalender_zeigen", True), ("kalender_ausblenden", False)) if angabe in a]
    if any(not isinstance(liste, list) or not all(isinstance(n, str) for n in liste) for liste, _ in listen):
        raise Fehler("eingabe")
    arten, wahl = z.planer.arten(z.event_id), {}
    for liste, zeigen in listen:
        for bezeichnung in liste:
            try:
                ziel = str(_finden(arten, "bezeichnung", bezeichnung, "art_unbekannt")["id"])
            except Fehler:
                if bezeichnung.strip().casefold() not in {_k(s, "kalender.ohne_art").casefold() for s in texte.KATALOGE}:
                    raise
                ziel = None  # Einträge ohne Art
            if wahl.setdefault(ziel, zeigen) != zeigen:
                raise Fehler("eingabe")
    if not wahl:
        return None
    ohne = {"ohne_art": wahl.pop(None)} if None in wahl else {}
    return {"arten": wahl, **ohne}


def _kalender_text(z: Zugang, wahl: dict, zeigen: bool) -> str:
    """Was im Kalender-Abo erscheint (oder nicht): Bezeichnungen der Arten, am Ende „Einträge ohne Art“."""
    namen = [a["bezeichnung"] for a in wahl["arten"] if a["zeigen"] == zeigen]
    if wahl["ohne_art"] == zeigen:
        namen.append(z.t("aus.kalender_ohne_art"))
    return ", ".join(namen) or z.t("aus.kalender_keine")


def _einstellungen(z, a):
    kalender_wahl = _kalender_daten(z, a)  # zuerst prüfen: Bei einem Fehler ändert der Aufruf nichts
    if a:
        z.sprache = z.planer.person_aendern(z.event_id, z.person_id, a)["sprache"]
    if kalender_wahl:
        z.planer.kalender_wahl_setzen(z.event_id, z.person_id, kalender_wahl)
    person = z.planer.person_lesen(z.event_id, z.person_id)
    wahl = z.planer.kalender_wahl(z.event_id, z.person_id)
    schluessel = z.planer.adressen(z.event_id, z.person_id)
    kalender, alle = (f"{z.wurzel}/kalender/{schluessel[s]}" for s in ("kalender", "kalender_alle"))
    return z.t("aus.einstellungen", name=person["name"], sprache=z.t("sprache." + person["sprache"]),
               eintrag=_ja_nein(z, person["erinnerung_eintrag"]), frist=_ja_nein(z, person["erinnerung_frist"]),
               zeigt=_kalender_text(z, wahl, True), fehlt=_kalender_text(z, wahl, False),
               alles=kalender + "/alles.ics", meins=kalender + "/meins.ics",
               alle_alles=alle + "/alles.ics", alle_meins=alle + "/meins.ics")


# ---- Eigene Events einer Person ------------------------------------------------------------------------------------

def _mein_event_text(z: Zugang, event: dict) -> str:
    anleger = _eins(z.planer.personen(event["id"]), event["anleger"])
    if anleger and anleger["id"] == event.get("ich"):
        wer = z.t("aus.anleger_ich") + "\n" + z.t("aus.email_ja" if event["hat_email"] else "aus.email_nein")
    else:
        wer = anleger["name"] if anleger else z.t("aus.anleger_betreiber")
    symbol = "\n" + texte.text(z.sprache, "aus.symbol", emoji=event["emoji"]) if event["emoji"] else ""
    return _event_text(z, event) + symbol + "\n" + z.t("aus.angelegt_von", wer=wer)


def _meine_events(z, a):
    return "\n\n".join(_mein_event_text(z, e) for e in z.planer.meine_events(*z.stamm))


def _mein_event_anlegen(z, a):
    return z.t("aus.angelegt") + "\n" + _mein_event_text(z, z.planer.event_anlegen_durch(*z.stamm, a)) + "\n" + z.t("aus.event_neu")


def _mein_event_aendern(z, a):
    """Das Symbol darf jede Person im Event setzen, den Rest nur der Anleger; erst alles prüfen, dann schreiben."""
    symbol = a.pop("emoji", None)
    if a or symbol is None:  # Titel, Zeitraum, E-Mail und Symbol zusammen in einer Transaktion
        event = z.planer.event_aendern_durch(z.event_id, z.person_id, a, symbol)
    else:
        event = z.planer.symbol_setzen(z.event_id, {"emoji": symbol})
    return z.t("aus.geaendert") + "\n" + _mein_event_text(z, {**event, "ich": z.person_id})


def _mein_event_loeschen(z, a):
    event = z.planer.event_lesen(z.event_id)
    z.planer.event_loeschen_durch(z.event_id, z.person_id)
    return z.t("aus.geloescht", was=event["titel"])


def _event_aufnehmen(z, a):
    neue = z.planer.event_aufnehmen(*z.stamm, a["adresse"])
    return z.t("aus.aufgenommen") + "\n\n" + "\n\n".join(_mein_event_text(z, e) for e in neue)


# ---- Werkzeuge des Betreibers ------------------------------------------------------------------------------------

def _event_text(z: Zugang, event: dict) -> str:
    namen = ", ".join(p["name"] for p in z.planer.personen(event["id"])) or z.t("aus.keine")
    return z.t("aus.event", nummer=event["id"], titel=event["titel"], von=event["erster_tag"], bis=event["letzter_tag"],
               personen=namen, link=f"{z.wurzel}/e/{event['schluessel']}")


def _events_lesen(z, a):
    return "\n\n".join(_mein_event_text(z, e) for e in z.planer.events()) or z.t("aus.keine_events")


def _event_anlegen(z, a):
    return z.t("aus.angelegt") + "\n" + _event_text(z, z.planer.event_anlegen(a))


def _event_aendern(z, a):
    nummer = _nummer(a.pop("event"))
    if "anleger" in a:  # Name einer Person des Events; leer heißt: wieder nur der Betreiber
        a["anleger"] = _finden(z.planer.personen(nummer), "name", a["anleger"], "person_unbekannt")["id"] if a["anleger"] else None
    return z.t("aus.geaendert") + "\n" + _mein_event_text(z, z.planer.event_aendern(nummer, a))


def _event_loeschen(z, a):
    event = z.planer.event_lesen(_nummer(a["event"]))
    z.planer.event_loeschen(event["id"])
    return z.t("aus.geloescht", was=event["titel"])


_AUSFUEHREN = {name: globals()["_" + name] for name, *_ in WERKZEUGE + BETREIBER_WERKZEUGE}


def aufrufen(z: Zugang, name, eingabe) -> tuple[str, bool]:
    """Ein Werkzeug ausführen: (Text für das Gespräch, ist es eine Fehlermeldung?)."""
    try:
        intern, werte = _intern(z.betreiber, name, eingabe)
        if not z.betreiber and intern not in OHNE_EVENT:
            _event_waehlen(z, werte)
        return _AUSFUEHREN[intern](z, werte), False
    except Fehler as f:
        return texte.text(z.sprache, "fehler." + f.code, **f.angaben), True


# ---- Protokoll (JSON-RPC, eine Antwort je Anfrage) -----------------------------------------------------------------

def anweisung(z: Zugang) -> str:
    """Was Claude zu Beginn erfährt: welcher Planer, wer spricht, welche Events an der Verbindung hängen."""
    if z.betreiber:
        return z.t("anweisung.betreiber", events=z.t("werkzeug.events_lesen.name"), anleger=z.t("angabe.anleger.name"))
    name = z.planer.person_lesen(*z.stamm)["name"]
    return z.t("anweisung", name=name, events=_events_kurz(z, z.planer.meine_events(*z.stamm)),
               plan=z.t("werkzeug.plan.name"), bald=z.t("wert.bald"), event=z.t("angabe.in_event.name"),
               meine_events=z.t("werkzeug.meine_events.name"), anlegen=z.t("werkzeug.mein_event_anlegen.name"),
               aufnehmen=z.t("werkzeug.event_aufnehmen.name"))


def antwort(z: Zugang, nachricht) -> dict | None:
    """Antwort auf eine Nachricht der Claude-App; Mitteilungen ohne Kennung bekommen keine."""
    if not isinstance(nachricht, dict) or not isinstance(nachricht.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": texte.text(z.sprache, "fehler.eingabe")}}
    if "id" not in nachricht:
        return None
    kennung, methode, p = nachricht["id"], nachricht["method"], nachricht.get("params")
    p = p if isinstance(p, dict) else {}

    def ok(ergebnis: dict) -> dict:
        return {"jsonrpc": "2.0", "id": kennung, "result": ergebnis}

    def fehler(code: int) -> dict:
        return {"jsonrpc": "2.0", "id": kennung, "error": {"code": code, "message": texte.text(z.sprache, "fehler.unbekannt")}}

    if methode == "initialize":
        gewuenscht = p.get("protocolVersion")
        return ok({"protocolVersion": gewuenscht if gewuenscht in PROTOKOLLE else PROTOKOLLE[0],
                   "capabilities": {"tools": {}},
                   "serverInfo": {"name": "paula-plant", "title": z.t("name"), "version": VERSION},
                   "instructions": anweisung(z)})
    if methode == "ping":
        return ok({})
    if methode == "tools/list":
        return ok({"tools": werkzeuge(z.sprache, z.betreiber)})
    if methode == "tools/call":
        try:
            text, ist_fehler = aufrufen(z, p.get("name"), p.get("arguments"))
        except LookupError:
            return fehler(-32602)
        return ok({"content": [{"type": "text", "text": text}], "isError": ist_fehler})
    return fehler(-32601)
