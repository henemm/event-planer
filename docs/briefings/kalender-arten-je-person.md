---
spec_file: docs/specs/feature/kalender-arten-je-person.md
spec_sha256: d33809428939eaf2a008f582ed3b99df7ee3c12cdca3c0e87963fe520c99496c
spec_frozen_sha256: 401e6b99f64b18bfa26850d8593310d92bb67a2aa68a2a98d25305076f089145
---

# PO-Briefing: kalender-arten-je-person

- **Spec:** docs/specs/feature/kalender-arten-je-person.md
- **Issue:** #22
- **Erstellt:** 2026-12-06

## Was gebaut wird

Jede Person wählt selbst, welche Arten von Einträgen in ihrem Kalender-Abo erscheinen; die Abo-Adresse bleibt gleich.

## Definition of Done

Auf „Kalender abonnieren“ steht je Art ein Haken; Umstellen wirkt sofort, und die bisherige Adresse liefert beim nächsten Abruf den neuen Inhalt.

## Wie geprüft wird

Automatische Tests belegen jede Anforderung, auch dass unveränderte Abos Byte für Byte gleich bleiben; nur die Doku-Nachträge prüft der Product Owner von Hand.

## Kritische Anmerkungen

- Die Änderung berührt mehr als fünf Dateien; bewusst nicht geteilt, sonst bliebe Seite oder Claude-Anbindung ohne Wirkung.
- Ändert das Event später seine Vorgabe, folgen nur Personen, die diese Art nie umgestellt haben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
