"""Einstellungen der Instanz. Sie kommen aus der Umgebung, nie aus dem Repo."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Einstellungen:
    daten: str = "paula.sqlite"  # PAULA_DATEN: Pfad der SQLite-Datei
    host: str = "127.0.0.1"  # PAULA_HOST
    port: int = 8717  # PAULA_PORT
    adresse: str = ""  # PAULA_ADRESSE: öffentliche Adresse der Instanz, ohne Schrägstrich am Ende
    betreiber_schluessel: str = ""  # PAULA_BETREIBER_SCHLUESSEL: ohne ihn ist die Betreiber-Schnittstelle gesperrt
    push_schluessel: str = ""  # PAULA_PUSH_SCHLUESSEL: privater Schlüssel für Mitteilungen (python -m paula push-schluessel); ohne ihn keine Erinnerungen
    push_kontakt: str = ""  # PAULA_PUSH_KONTAKT: Ansprechadresse für die Push-Dienste der Browser, als mailto:… oder https://…
    # Mails („Link erneut schicken“), über ein Postfach mit SMTP: Port 587 mit STARTTLS, Port 465 mit TLS von Anfang an.
    smtp_server: str = ""  # PAULA_SMTP_SERVER: ohne ihn (und ohne PAULA_MAIL_DATEI) verschickt Paula keine Mails
    smtp_port: int = 587  # PAULA_SMTP_PORT
    smtp_benutzer: str = ""  # PAULA_SMTP_BENUTZER
    smtp_passwort: str = ""  # PAULA_SMTP_PASSWORT
    absender: str = ""  # PAULA_ABSENDER: Absenderadresse der Mails (Vorgabe: PAULA_SMTP_BENUTZER)
    antwort_an: str = ""  # PAULA_ANTWORT_AN: wohin Antworten auf die Mails gehen (Reply-To); ohne Angabe an den Absender
    datenschutz_de: str = ""  # PAULA_DATENSCHUTZ_DE: Adresse (https://…) der Datenschutzseite, deutsch; leer: kein Link „Datenschutz“
    datenschutz_en: str = ""  # PAULA_DATENSCHUTZ_EN: dasselbe auf Englisch
    sicherung_melden: str = ""  # PAULA_SICHERUNG_MELDEN: Adresse (https://…), die nach jeder gelungenen Sicherung aufgerufen wird
    mail_datei: str = ""  # PAULA_MAIL_DATEI: nur zum Ausprobieren; statt zu senden je Mail eine JSON-Zeile in diese Datei
    # Telegram-Meldung bei neuem Event über /neu; ohne Token und Ziel wird nichts gemeldet.
    telegram_token: str = ""  # PAULA_TELEGRAM_TOKEN: Zugang des Bots
    telegram_ziel: str = ""  # PAULA_TELEGRAM_ZIEL: Chat oder Gruppe (chat_id)
    telegram_thema: str = ""  # PAULA_TELEGRAM_THEMA: optional, Thema in der Gruppe (message_thread_id)
    telegram_adresse: str = "https://api.telegram.org"  # nicht aus der Umgebung; nur Tests setzen sie anders

    @property
    def mail_bereit(self) -> bool:
        return bool(self.smtp_server or self.mail_datei)

    @property
    def telegram_bereit(self) -> bool:
        return bool(self.telegram_token and self.telegram_ziel)


def _https(wert: str) -> str:
    """Nur eine https-Adresse taugt als Link; alles andere gilt als nicht eingetragen."""
    wert = wert.strip()
    return wert if wert.startswith("https://") and " " not in wert else ""


def laden(umgebung=None) -> Einstellungen:
    u = os.environ if umgebung is None else umgebung
    vorgabe = Einstellungen()
    return Einstellungen(
        daten=u.get("PAULA_DATEN", vorgabe.daten),
        host=u.get("PAULA_HOST", vorgabe.host),
        port=int(u.get("PAULA_PORT", vorgabe.port)),
        adresse=u.get("PAULA_ADRESSE", "").rstrip("/"),
        betreiber_schluessel=u.get("PAULA_BETREIBER_SCHLUESSEL", ""),
        push_schluessel=u.get("PAULA_PUSH_SCHLUESSEL", ""),
        push_kontakt=u.get("PAULA_PUSH_KONTAKT", ""),
        smtp_server=u.get("PAULA_SMTP_SERVER", ""),
        smtp_port=int(u.get("PAULA_SMTP_PORT") or vorgabe.smtp_port),
        smtp_benutzer=u.get("PAULA_SMTP_BENUTZER", ""),
        smtp_passwort=u.get("PAULA_SMTP_PASSWORT", ""),
        absender=u.get("PAULA_ABSENDER", "") or u.get("PAULA_SMTP_BENUTZER", ""),
        antwort_an=u.get("PAULA_ANTWORT_AN", ""),
        datenschutz_de=_https(u.get("PAULA_DATENSCHUTZ_DE", "")),
        datenschutz_en=_https(u.get("PAULA_DATENSCHUTZ_EN", "")),
        sicherung_melden=u.get("PAULA_SICHERUNG_MELDEN", ""),
        mail_datei=u.get("PAULA_MAIL_DATEI", ""),
        telegram_token=u.get("PAULA_TELEGRAM_TOKEN", ""),
        telegram_ziel=u.get("PAULA_TELEGRAM_ZIEL", ""),
        telegram_thema=u.get("PAULA_TELEGRAM_THEMA", ""),
    )
