---
spec_file: docs/specs/feature/link-ersetzen.md
spec_sha256: 3475c0296c5c4f9fb5e1d9c52434439a575514515affeb98b51c62af0b262135
spec_frozen_sha256: 470521d5910820654a811fa1bbd0793f7b94257a8c444eedb3cc92e4cdc5ffee
---

# PO-Briefing: link-ersetzen

- **Spec:** docs/specs/feature/link-ersetzen.md
- **Issue:** #84
- **Erstellt:** 2026-12-27

## Was gebaut wird

Wer das Event angelegt hat, ersetzt dessen Link; der alte öffnet danach nichts mehr.

## Sichtbare Änderung

- **Heute:** Ein weitergegebener Link lässt sich nicht zurückziehen.
- **Danach:** Unter „Titel und Zeitraum“ steht „Link ersetzen“ (gleiche Berechtigung wie beim Löschen). Nach einer Rückfrage siehst du den neuen Link zum Kopieren. Scheitert das Ersetzen, erscheint eine Meldung. Wer den alten öffnet, liest „Das gibt es nicht (mehr).“, ebenso bei gelöschten Events.
- **Was wegfällt oder schlechter wird:** Der alte Link. Alle richten Kalender-Abo und Claude-Verbindung neu ein, auch du. Mitteilungs-Anmeldungen aller Beteiligten werden gelöscht. Deine hinterlegte E-Mail-Adresse wird entfernt. Noch nicht übertragene Haken anderer gehen verloren.

## Definition of Done

Am erfundenen Event öffnet der alte Link nichts, der neue alle Einträge, und dein Gerät läuft ohne Neuanmeldung weiter.

## Wie geprüft wird

Automatische Tests prüfen alte und neue Wege sowie gescheitertes Ersetzen; die Probe am ausgelieferten System folgt erst danach.

## Kritische Anmerkungen

- Betroffene Claude-Verbindungen enden auch für andere Events und deren Personen.
- Ticket verlangt „kein Eintrag verloren“; noch nicht übertragene Haken anderer gehen trotzdem verloren.
- Geht die Antwort unterwegs verloren, kennt dein Gerät den neuen Link nicht; der Betreiber sieht ihn.

## Freigabe-Frage

Soll das Ersetzen auch Claude-Verbindungen anderer Events trennen und deine hinterlegte E-Mail-Adresse entfernen?

## Ampel

Ampel: rot
