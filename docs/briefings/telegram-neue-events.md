---
spec_file: docs/specs/feature/telegram-neue-events.md
spec_sha256: 1d3820c33f466737a16011a46be5932c59d0a1ae012372ec42d94e59785a042c
spec_frozen_sha256: f91b2bb60aaf4e365c48c5464d2f79c2568241e77a4adcc2ad21f406dc71b25b
---

# PO-Briefing: telegram-neue-events

- **Spec:** docs/specs/feature/telegram-neue-events.md
- **Issue:** #42
- **Erstellt:** 2026-12-09

## Was gebaut wird

Der Betreiber bekommt sofort eine Telegram-Nachricht, wenn jemand über die offene Seite ein eigenes Event anlegt.

## Definition of Done

Ein über die Seite angelegtes Event löst eine Nachricht in der Telegram-Gruppe aus; ohne Einstellungen passiert nichts, das Anlegen klappt immer.

## Wie geprüft wird

Automatische Tests mit einem Telegram-Ersatz belegen Inhalt, Ausfallsicherheit und fehlende E-Mail-Adresse; die echte Zustellung zeigt erst die Testmeldung auf dem Server.

## Kritische Anmerkungen

- Tageszusammenfassung und Umschalter fehlen bewusst (nach Ihrer Entscheidung in #50 verschoben); es gibt nur die Sofortmeldung.
- Titel und Name des Anlegers gehen an Telegram; fehlgeschlagene Meldungen werden nicht wiederholt, sondern gehen verloren.
- Die Grenze von fünf Dateien und 250 Zeilen hat keinen automatischen Test, sie wird nur manuell geprüft.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
