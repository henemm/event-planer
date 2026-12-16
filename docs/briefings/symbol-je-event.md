---
spec_file: docs/specs/feature/symbol-je-event.md
spec_sha256: bf62407b145642fcf7db528e46cb35955c3584f84ef851f4d4b653c2ca05a148
spec_frozen_sha256: 6d66a9587523cb6ee3129b3159c58dc0d2d69022c98401c75cf9c5e2b0918b2f
---

# PO-Briefing: symbol-je-event

- **Spec:** docs/specs/feature/symbol-je-event.md
- **Issue:** #60
- **Erstellt:** 2026-12-16

## Was gebaut wird

Jedes Event bekommt ein wählbares Emoji-Symbol für Browser-Tab, Startbildschirm und Konnektor; ohne Wahl bleibt der Paula-Haken.

## Definition of Done

Zwei Events zeigen im Browser-Tab verschiedene Symbole, beim Ablegen im iOS-Simulator erscheint das Event-Symbol, bestehende Events zeigen den Haken, Deutsch und Englisch.

## Wie geprüft wird

Automatische Tests belegen Speicher, Tab, Manifest, App, Konnektor und Texte; Startbildschirm auf iOS zeigt ein Simulator-Bild, Android bleibt ungeprüft.

## Kritische Anmerkungen

- Android ist ungemessen; das Startbildschirm-Symbol dort ist nur aus Dokumentation abgeleitet.
- Grüne Motive wirken auf grünem Grund schwach; bewusste Entscheidung des Product Owners für Aussehen A.
- Bereits abgelegte Symbole ändern sich nicht; Neu-Ablegen nötig.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
