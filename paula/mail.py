"""Mails der Instanz: „Link erneut schicken“. Versand über das Postfach aus den Einstellungen (SMTP), Texte im Katalog.

Der Dienst verrät nie, ob eine Adresse bekannt ist: Er antwortet immer gleich und verschickt im Hintergrund nur dann,
wenn zur Adresse Events gehören. Die Bremse hält Massenanfragen auf (je Adresse, je Herkunft, insgesamt).
"""
from __future__ import annotations

import json
import smtplib
import ssl
import time
from collections import deque
from datetime import date
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

from . import texte
from .einstellungen import Einstellungen

# Bremse (als Tech Lead festgelegt): je Adresse höchstens eine Mail in 15 Minuten, je Herkunft (IP) höchstens
# 5 Anfragen in der Stunde, insgesamt höchstens 50 Mails in der Stunde.
JE_ADRESSE = (1, 15 * 60)
JE_HERKUNFT = (5, 60 * 60)
GESAMT = (50, 60 * 60)


class Bremse:
    """Zählt Ereignisse je Schlüssel in einem gleitenden Zeitfenster (nur im Speicher; ein Neustart setzt zurück)."""

    def __init__(self, anzahl: int, sekunden: int, uhr=time.monotonic):
        self.anzahl, self.sekunden, self.uhr = anzahl, sekunden, uhr
        self.zeiten: dict[str, deque] = {}

    def erlaubt(self, schluessel: str = "") -> bool:
        """Zählt den Versuch mit, wenn er erlaubt ist."""
        jetzt = self.uhr()
        zeiten = self.zeiten.setdefault(schluessel, deque())
        while zeiten and zeiten[0] <= jetzt - self.sekunden:
            zeiten.popleft()
        if len(zeiten) >= self.anzahl:
            return False
        zeiten.append(jetzt)
        if len(self.zeiten) > 10000:  # Vergessenes aufräumen, damit der Speicher nicht wächst
            for k in [k for k, z in self.zeiten.items() if not z or z[-1] <= jetzt - self.sekunden]:
                del self.zeiten[k]
        return True

    def _aufraeumen(self, schluessel: str) -> deque:
        jetzt = self.uhr()
        zeiten = self.zeiten.get(schluessel, deque())
        while zeiten and zeiten[0] <= jetzt - self.sekunden:
            zeiten.popleft()
        if len(self.zeiten) > 10000:  # Vergessenes aufräumen, damit der Speicher nicht wächst
            for k in [k for k, z in self.zeiten.items() if not z or z[-1] <= jetzt - self.sekunden]:
                del self.zeiten[k]
        return zeiten

    def frei(self, schluessel: str = "") -> bool:
        """Prüft nur, ob noch Platz ist, ohne mitzuzählen."""
        return len(self._aufraeumen(schluessel)) < self.anzahl

    def zaehlen(self, schluessel: str = "") -> None:
        """Trägt ein Ereignis ein (nach einem gelungenen Versuch)."""
        self.zeiten[schluessel] = self._aufraeumen(schluessel)
        self.zeiten[schluessel].append(self.uhr())


def _datum(sprache: str, tag: str) -> str:
    d = date.fromisoformat(tag)
    monat = texte.text(sprache, "mail.monate").split()[d.month - 1]
    return texte.text(sprache, "mail.datum", tag=d.day, monat=monat, jahr=d.year)


def link_mail(sprache: str, events: list[dict], wurzel: str) -> tuple[str, str]:
    """Betreff und Text der Mail mit den Links zu diesen Events."""
    zeilen = []
    for e in events:
        zeitraum = (_datum(sprache, e["erster_tag"]) if e["erster_tag"] == e["letzter_tag"] else
                    texte.text(sprache, "mail.zeitraum", von=_datum(sprache, e["erster_tag"]), bis=_datum(sprache, e["letzter_tag"])))
        zeilen.append(texte.text(sprache, "mail.link.event", titel=e["titel"], zeitraum=zeitraum, link=f"{wurzel}/e/{e['schluessel']}"))
    text = texte.text(sprache, "mail.link.text", events="\n\n".join(zeilen), seite=f"{wurzel}/link")
    return texte.text(sprache, "mail.link.betreff"), text


def senden(einstellungen: Einstellungen, an: str, betreff: str, text: str) -> None:
    """Eine Mail verschicken (blockiert; der Dienst ruft das in einem eigenen Faden auf)."""
    if einstellungen.mail_datei:
        with open(einstellungen.mail_datei, "a", encoding="utf-8") as datei:
            datei.write(json.dumps({"an": an, "betreff": betreff, "text": text}, ensure_ascii=False) + "\n")
        return
    nachricht = EmailMessage()
    nachricht["From"] = formataddr((texte.text(texte.VORGABE, "app.name"), einstellungen.absender))
    nachricht["To"] = an
    if einstellungen.antwort_an:
        nachricht["Reply-To"] = einstellungen.antwort_an
    nachricht["Subject"] = betreff
    nachricht["Date"] = formatdate(localtime=True)
    nachricht["Message-ID"] = make_msgid(domain=einstellungen.absender.rpartition("@")[2] or None)
    nachricht.set_content(text)
    kontext = ssl.create_default_context()
    if einstellungen.smtp_port == 465:
        verbindung = smtplib.SMTP_SSL(einstellungen.smtp_server, 465, timeout=20, context=kontext)
    else:
        verbindung = smtplib.SMTP(einstellungen.smtp_server, einstellungen.smtp_port, timeout=20)
    with verbindung as s:
        if einstellungen.smtp_port != 465:
            s.starttls(context=kontext)
        if einstellungen.smtp_benutzer:
            s.login(einstellungen.smtp_benutzer, einstellungen.smtp_passwort)
        s.send_message(nachricht)
