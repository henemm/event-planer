---
spec_file: docs/specs/fast/iphone-eigenheiten.md
spec_sha256: b638afec3399a941070fbfd5e11ed244a7dbb17a87e6c757d9ad2f60b54e48b4
spec_frozen_sha256: 75473a319fac0b43b338862565361b82110c66028966da369cc5f28fd196582a
---

# PO-Briefing: iphone-eigenheiten

- **Spec:** docs/specs/fast/iphone-eigenheiten.md
- **Issue:** #27
- **Erstellt:** 2026-12-07

## Was gebaut wird

Als App auf dem iPhone bleiben Plus-Knopf, Hinweise und Meldungen unten, die Seite lässt sich nicht überziehen, Symbol und Haken werden geprüft.

## Definition of Done

Alle neun Prüfungen sind grün, die neue Notiz „Was ist neu“ steht in beiden Sprachen, und Henning bestätigt am echten iPhone, dass Unteres unten bleibt.

## Wie geprüft wird

Automatische Tests prüfen Höhenausgleich, Überrollen, Symbolrand, Haken und Notiztexte in Chromium und WebKit; der Höhenfehler selbst lässt sich nur am echten iPhone sehen.

## Kritische Anmerkungen

- Haken: In WebKit nicht nachzustellen, daher nur ein Test; das Stilblatt ändert sich nur, wenn dieser rot wird.
- Überrollen gilt nur senkrecht und nur als App, damit Brett und Zurück-Geste unberührt bleiben.
- Falls die Höhe schon beim Start falsch ist, hilft die Abhilfe nicht; dann entsteht ein eigenes Issue.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
