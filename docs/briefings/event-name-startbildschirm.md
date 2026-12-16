---
spec_file: docs/specs/feature/event-name-startbildschirm.md
spec_sha256: 0fda7eb4df07f0e71191a08be4d9788c93fc811beaa89b14f876070e595a265e
spec_frozen_sha256: 9aab7b9197fe2195d21ef836fa7e10d4bd724976a6cfc87587205fe4f62148fd
---

# PO-Briefing: event-name-startbildschirm

- **Spec:** docs/specs/feature/event-name-startbildschirm.md
- **Issue:** #59
- **Erstellt:** 2026-12-16

## Was gebaut wird

Ein Event auf dem Startbildschirm trägt seinen Titel statt „Paula“ und öffnet beim Antippen immer genau dieses Event.

## Definition of Done

Im iOS-Simulator schlagen zwei Events beim Ablegen ihren jeweiligen Titel vor, zwei Symbole liegen nebeneinander, und jedes öffnet sein Event.

## Wie geprüft wird

Automatische Tests prüfen Titel, Umbenennung, Sonderzeichen und Start im richtigen Event; Android und iPad sind nicht gemessen.

## Kritische Anmerkungen

- Android ist nur aus Dokumentation abgeleitet, nicht getestet; das Issue verlangt Android. iPad wird nicht ausdrücklich geprüft.
- Bereits abgelegte „Paula“-Symbole behalten Namen und öffnen fest ihr altes Event; Umbenennung wirkt erst nach Neuladen.
- Zusätzlich neue Hinweisnotiz „Neue Version“; die Texte sind laut Issue vom PO freigegeben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
