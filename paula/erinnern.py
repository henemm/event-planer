"""Erinnerungen: was ist für welches Gerät gerade fällig, und der Lauf, der es verschickt.

Wann erinnert wird (Product Owner, 5.12.2026):
- eigener Eintrag mit Uhrzeit: `VORLAUF_MIN` Minuten vor Beginn;
- eigene Einträge ohne Uhrzeit (grobe Tageszeit): eine gemeinsame Mitteilung am Morgen des Tages (8 Uhr);
- Frist eines eigenen Eintrags in „Möglichst bald“: wie ein ganztägiger Termin, am Morgen des Tages der Frist.
Feste Zeiten, bewusst ohne Einstellung.
„Eigen“ heißt wie überall: zuständig oder „alle“. Erledigtes erinnert nicht.

Ein Event kennt keine Zeitzone. Jedes Gerät meldet beim Einschalten seine eigene; „17:00“ ist für die Erinnerung
17:00 auf der Uhr dieses Geräts (wie im Kalender-Abo). Jede Erinnerung trägt eine Marke; ein Gerät bekommt
dieselbe nur einmal. Verschiebt sich der Eintrag, ändert sich die Marke, und es wird neu erinnert.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from . import texte
from .speicher import Planer

VORLAUF_MIN = 30
MORGENS, MORGENS_BIS = time(8, 0), time(12, 0)  # Fenster der Mitteilungen am Morgen (wer später einschaltet, bekommt sie noch)
TEXT_MAX = 300
_log = logging.getLogger("paula.erinnern")


@dataclass
class Mitteilung:
    geraet: dict
    marke: str
    titel: str
    text: str
    link: str

    def nutzlast(self) -> dict:
        return {"titel": self.titel[:120], "text": self.text[:TEXT_MAX], "link": self.link, "marke": self.marke}


def _kuerzen(text: str) -> str:
    return text if len(text) <= TEXT_MAX else text[:TEXT_MAX - 1].rstrip() + "…"


def faellige(planer: Planer, jetzt: datetime) -> list[Mitteilung]:
    """Alle Mitteilungen, die in diesem Augenblick (Weltzeit) an ein Gerät gehen sollen und noch nicht gegangen sind."""
    ergebnis: list[Mitteilung] = []
    events: dict[int, tuple[dict, list[dict], dict[int, str]]] = {}
    for g in planer.geraete():
        if not (g["erinnerung_eintrag"] or g["erinnerung_frist"]):
            continue
        if g["event"] not in events:
            arten = {a["id"]: a["emoji"] for a in planer.arten(g["event"])}
            events[g["event"]] = (planer.event_lesen(g["event"]), planer.eintraege(g["event"]), arten)
        event, eintraege, arten = events[g["event"]]
        ort = jetzt.astimezone(ZoneInfo(g["zeitzone"])).replace(tzinfo=None)  # die Uhr des Geräts
        heute = ort.date().isoformat()
        am_morgen = MORGENS <= ort.time() < MORGENS_BIS
        link = "/e/" + event["schluessel"]

        def t(schluessel, **angaben):
            return texte.text(g["sprache"], "erinnerung." + schluessel, **angaben)

        def name(e):
            emoji = e["emoji"] or arten.get(e["art"], "")
            return f"{emoji} {e['titel']}" if emoji else e["titel"]

        def dazu(marke, titel, zeilen):
            if marke not in g["gemeldet"]:
                ergebnis.append(Mitteilung(g, marke, titel, _kuerzen("\n".join(z for z in zeilen if z)), link))

        meine = [e for e in eintraege if not e["erledigt"] and (e["alle"] or g["person"] in e["zustaendig"])]
        if g["erinnerung_eintrag"]:
            for e in meine:
                if e["tag"] and e["zeit"]["art"] == "uhrzeit":
                    beginn = datetime.fromisoformat(f"{e['tag']}T{e['zeit']['beginn']}")
                    if beginn - timedelta(minutes=VORLAUF_MIN) <= ort < beginn:
                        dazu(f"zeit:{e['id']}:{e['tag']}T{e['zeit']['beginn']}",
                             t("zeit.titel", titel=name(e), uhrzeit=e["zeit"]["beginn"]), [e["ort"], event["titel"]])
            grob = [e for e in meine if e["tag"] == heute and e["zeit"]["art"] == "tageszeit"]
            if am_morgen and grob:
                def mit_zeit(e):
                    wert = e["zeit"]["wert"]
                    if wert == "irgendwann":
                        return name(e)
                    return t("tag.eintrag", titel=name(e), tageszeit=texte.text(g["sprache"], "tageszeit." + wert))
                if len(grob) == 1:
                    e = grob[0]
                    wert = e["zeit"]["wert"]
                    wann = "" if wert == "irgendwann" else texte.text(g["sprache"], "tageszeit." + wert)
                    dazu(f"tag:{heute}", t("tag.einer.titel", titel=name(e)), [" · ".join(x for x in (wann, e["ort"]) if x), event["titel"]])
                else:
                    dazu(f"tag:{heute}", t("tag.mehrere.titel", anzahl=len(grob)), [", ".join(mit_zeit(e) for e in grob), event["titel"]])
        if g["erinnerung_frist"] and am_morgen:
            for e in meine:
                if e["tag"] is None and e["frist"] == heute:
                    dazu(f"frist:{e['id']}:{heute}", t("frist.titel", titel=name(e)), [event["titel"]])
    return ergebnis


async def lauf(planer: Planer, senden, jetzt: datetime | None = None) -> int:
    """Verschickt, was fällig ist; `senden(geraet, nutzlast)` liefert den Status des Push-Dienstes. Antwort: Zahl der Mitteilungen."""
    gesendet = 0
    for m in faellige(planer, jetzt or datetime.now(timezone.utc)):
        try:
            status = await senden(m.geraet, m.nutzlast())
        except Exception as f:  # Netz oder Push-Dienst gestört: beim nächsten Lauf noch einmal
            _log.warning("Erinnerung nicht verschickt: %s", type(f).__name__)
            continue
        if status in (404, 410):
            planer.geraet_vergessen(m.geraet["endpunkt"])  # das Gerät hat die Erinnerungen abbestellt
        elif status < 300:
            planer.erinnert_merken(m.geraet["id"], m.marke)
            gesendet += 1
        elif status in (400, 401, 403, 413):
            _log.warning("Push-Dienst lehnt ab: %s", status)  # erneut versuchen hilft hier nicht
            planer.erinnert_merken(m.geraet["id"], m.marke)
        else:
            _log.warning("Push-Dienst antwortet mit %s", status)
    return gesendet
