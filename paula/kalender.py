"""Das Kalender-Abo (iCalendar, RFC 5545) als Text, ohne HTTP. Die Regeln stehen in `docs/produkt.md`, Abschnitt Kalender.

Zeitzone: Ein Event kennt keine. Uhrzeiten stehen deshalb als „schwebende“ Ortszeit im Kalender (ohne Zeitzone, ohne
„Z“): 17:00 im Planer ist in jeder Kalender-App 17:00, gleich wo das Gerät gerade ist. Ganztägige Einträge sind reine
Datumsangaben und kennen ohnehin keine Zeitzone. Nur der Zeitstempel der letzten Änderung steht in Weltzeit.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from . import texte
from .speicher import Planer

_ZEILE = 75  # höchstens so viele Bytes je Zeile, längere werden umbrochen (Fortsetzung beginnt mit einem Leerzeichen)


def _text(wert: str) -> str:
    """Freitext für einen Wert: Sonderzeichen entschärfen, Zeilenwechsel als „\\n“."""
    wert = wert.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return wert.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")


def _falten(zeile: str) -> str:
    """Lange Zeilen umbrechen, ohne ein Zeichen (zum Beispiel ein Emoji) in der Mitte zu teilen."""
    teile, laenge, stueck = [], 0, ""
    for zeichen in zeile:
        breite = len(zeichen.encode())
        if laenge + breite > _ZEILE:
            teile.append(stueck)
            stueck, laenge = " ", 1
        stueck += zeichen
        laenge += breite
    return "\r\n".join(teile + [stueck])


def _datum(tag: str) -> str:
    return tag.replace("-", "")


def _stempel(geaendert: str) -> str:
    """„2026-12-05T12:00:00Z“ wird zu „20261205T120000Z“."""
    return geaendert.replace("-", "").replace(":", "")


def kennung(eintrag_id: int) -> str:
    """Feste Kennung eines Eintrags: Eine Änderung im Planer ersetzt den Kalendereintrag, statt ihn zu verdoppeln."""
    return f"eintrag-{eintrag_id}@paula-plant"


def _gehoert_mir(eintrag: dict, person_id: int) -> bool:
    return eintrag["alle"] or person_id in eintrag["zustaendig"]


def _beschreibung(t, eintrag: dict, namen: dict[int, str], felder: list[dict], event_titel: str | None) -> str:
    zeilen = [t("kalender.event", titel=event_titel)] if event_titel else []
    if eintrag["alle"]:
        zeilen.append(t("kalender.fuer.alle"))
    elif eintrag["zustaendig"]:
        zeilen.append(t("kalender.fuer", namen=", ".join(namen[n] for n in eintrag["zustaendig"] if n in namen)))
    for feld in felder:
        wert = eintrag["zusatz"].get(str(feld["id"]))
        if wert:
            zeilen.append(t("kalender.feld", bezeichnung=feld["bezeichnung"], wert=wert))
    if eintrag["notiz"]:
        zeilen += ["", eintrag["notiz"]]
    if eintrag["unterpunkte"]:
        zeilen.append("")
        zeilen += [t("kalender.punkt.erledigt" if p["erledigt"] else "kalender.punkt.offen", text=p["text"]) for p in eintrag["unterpunkte"]]
    return "\n".join(zeilen).strip()


def _eintraege(planer: Planer, event_id: int, person_id: int, nur_meins: bool, sprache: str, event_titel: str | None) -> list[str]:
    """Die Kalendereinträge eines Events als Zeilen (ohne Rahmen); mit `event_titel` nennt die Beschreibung das Event."""

    def t(schluessel, **angaben):
        return texte.text(sprache, schluessel, **angaben)

    arten = {a["id"]: a for a in planer.arten(event_id)}
    wahl = planer.kalender_wahl(event_id, person_id)
    zeigen = {a["id"] for a in wahl["arten"] if a["zeigen"]}
    namen = {p["id"]: p["name"] for p in planer.personen(event_id)}
    felder = planer.felder(event_id)
    zeilen = []
    for e in planer.eintraege(event_id):
        art = arten.get(e["art"])
        if not (art["id"] in zeigen if art else wahl["ohne_art"]):
            continue  # nur, was diese Person für ihren Kalender gewählt hat (ohne eigene Wahl: die Vorgabe des Events)
        if nur_meins and not _gehoert_mir(e, person_id):
            continue
        titel = e["titel"]
        if e["tag"] is None:
            if not e["frist"]:
                continue  # „Möglichst bald“ ohne Frist hat keinen Tag, an dem es stehen könnte
            titel = t("kalender.titel.frist", titel=titel)
            beginn = ende = None
            tag = e["frist"]
        elif e["zeit"]["art"] == "uhrzeit":
            tag = e["tag"]
            beginn = datetime.fromisoformat(f"{tag}T{e['zeit']['beginn']}")
            ende = beginn + timedelta(minutes=e["zeit"]["dauer"])
        else:
            tag, beginn, ende = e["tag"], None, None
            if e["zeit"]["wert"] != "irgendwann":
                titel = t("kalender.titel.tageszeit", titel=titel, tageszeit=t("tageszeit." + e["zeit"]["wert"]))
        emoji = e["emoji"] or (art["emoji"] if art else "")
        if emoji:
            titel = f"{emoji} {titel}"
        if e["erledigt"]:
            titel = t("kalender.titel.erledigt", titel=titel)
        zeilen += ["BEGIN:VEVENT", "UID:" + kennung(e["id"]), "DTSTAMP:" + _stempel(e["geaendert"]),
                   "LAST-MODIFIED:" + _stempel(e["geaendert"])]
        if beginn:
            zeilen += ["DTSTART:" + beginn.strftime("%Y%m%dT%H%M%S"), "DTEND:" + ende.strftime("%Y%m%dT%H%M%S")]
        else:
            danach = (date.fromisoformat(tag) + timedelta(days=1)).isoformat()
            # Ganztägig: Das Ende ist der Folgetag (ausschließlich). Solche Einträge belegen den Tag nicht als „beschäftigt“.
            zeilen += ["DTSTART;VALUE=DATE:" + _datum(tag), "DTEND;VALUE=DATE:" + _datum(danach), "TRANSP:TRANSPARENT"]
        zeilen.append("SUMMARY:" + _text(titel))
        if e["ort"]:
            zeilen.append("LOCATION:" + _text(e["ort"]))
        beschreibung = _beschreibung(t, e, namen, felder, event_titel)
        if beschreibung:
            zeilen.append("DESCRIPTION:" + _text(beschreibung))
        zeilen.append("END:VEVENT")
    return zeilen


def erzeugen(planer: Planer, paare: list[tuple[int, int]], nur_meins: bool, alle_events: bool = False) -> str:
    """Der Kalender einer Person: alles oder nur meins, Texte in ihrer Sprache.

    `paare` nennt je Event die Nummer des Events und die der Person dort: eines für das Abo eines Events, alle Events
    der Verbindung für das Abo „Alle meine Events“ (`alle_events`). Dort heißt der Kalender nicht nach einem Event,
    und jeder Eintrag nennt in der Beschreibung, zu welchem Event er gehört. Die Sprache ist die der Person im ersten Event.
    """
    sprache = planer.person_lesen(*paare[0])["sprache"]
    titel = {event_id: planer.event_lesen(event_id)["titel"] for event_id, _ in paare}
    name = texte.text(sprache, "kalender.name.alle") if alle_events else titel[paare[0][0]]
    if nur_meins:
        name = texte.text(sprache, "kalender.name.meins", titel=name)
    zeilen = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Paula plant//Kalender-Abo//DE", "CALSCALE:GREGORIAN",
              "METHOD:PUBLISH", "X-WR-CALNAME:" + _text(name), "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H"]
    for event_id, person_id in paare:
        zeilen += _eintraege(planer, event_id, person_id, nur_meins, sprache, titel[event_id] if alle_events else None)
    zeilen.append("END:VCALENDAR")
    return "\r\n".join(_falten(z) for z in zeilen) + "\r\n"
