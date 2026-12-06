---
spec_file: docs/specs/bugfix/fix-9-emoji-pruefung.md
spec_sha256: ac5b254e54ae2bd5ae9fe8e0f78434f4b7f516aa998343a48be2ff0e6f7f3731
spec_frozen_sha256: 357147aef867d6edc783e33f0f7d3d614857ad6c27a66a126f3ca0f898c03f20
---

# PO-Briefing: fix-9-emoji-pruefung

- **Spec:** docs/specs/bugfix/fix-9-emoji-pruefung.md
- **Issue:** #9
- **Erstellt:** 2026-12-06

## Was gebaut wird

Dienst und Browser lehnen dieselben Emoji-Eingaben ab, auch lange Familien-Emojis passen ins Eingabefeld, und vier Testlücken werden geschlossen.

## Definition of Done

Pfeile wie „→“ werden überall abgelehnt, Symbole wie ☀️ und ✈️ und die Familie mit vier Hauttönen überall angenommen, alle Tests grün.

## Wie geprüft wird

Automatische Tests vergleichen Dienst und Browser für alle Zeichen und Randfälle; nicht geprüft werden künftige Unicode-Neuerungen, dort bleibt eine Nachpflege nötig.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
