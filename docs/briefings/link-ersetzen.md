---
spec_file: docs/specs/feature/link-ersetzen.md
spec_sha256: c8f87e154f21b39aeb81453e03466fd9433ab171973345b073f40fa31b3b3a58
spec_frozen_sha256: 82faea379bc9a08e2f4be3655f9062a266b7a483fa7165ae46a29b0e426c204c
---

# PO-Briefing: link-ersetzen

- **Spec:** docs/specs/feature/link-ersetzen.md
- **Issue:** #84
- **Erstellt:** 2026-12-27

## Was gebaut wird

Wer das Event angelegt hat, ersetzt dessen Link; der alte öffnet danach nichts mehr.

## Sichtbare Änderung

- **Heute:** Ein weitergegebener Link lässt sich nicht zurückziehen.
- **Danach:** Unter „Titel und Zeitraum“ steht „Link ersetzen“ (gleiche Berechtigung wie beim Löschen). Nach einer Rückfrage siehst du den neuen Link zum Kopieren. Scheitert es, steht eine Meldung am Knopf. Wer den alten öffnet, liest „Das gibt es nicht (mehr).“, ebenso bei gelöschten Events.
- **Was wegfällt oder schlechter wird:** Der alte Link, auch in Startbildschirm-Apps anderer. Alle richten Kalender-Abo und Claude-Verbindung neu ein, auch du. Mitteilungen anderer ruhen, bis sie den neuen Link öffnen; wer Paula plant neu auf den Startbildschirm legt, schaltet sie neu ein. Deine E-Mail-Adresse wird entfernt. Noch nicht übertragene Haken anderer gehen verloren.

## Definition of Done

Am erfundenen Event öffnet der alte Link nichts, der neue alle Einträge, und dein Gerät läuft ohne Neuanmeldung weiter.

## Wie geprüft wird

Automatische Tests prüfen alte und neue Wege sowie gescheitertes Ersetzen; die Probe am ausgelieferten System folgt erst danach.

## Kritische Anmerkungen

- Leitstand, nicht du, entschied: Claude-Verbindungen enden auch für andere Events; deine E-Mail-Adresse wird entfernt.
- „Kein Eintrag verloren“ hat eine Grenze: Noch nicht übertragene Haken anderer gehen verloren.
- Ersetzt du im Browser, musst du eine getrennt gespeicherte Startbildschirm-App neu anlegen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
