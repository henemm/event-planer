---
spec_file: docs/specs/fast/infoseite-startknopf.md
spec_sha256: 6fc50f02725a066ddacf81b6b250090e6b28c7b7d1d45f521bac208a6cf74e7c
spec_frozen_sha256: 915915449847f998408569140cb4a9b197326ea1619f311c425d500e08afe9bf
---

# PO-Briefing: infoseite-startknopf

- **Spec:** docs/specs/fast/infoseite-startknopf.md
- **Issue:** #52
- **Erstellt:** 2026-12-09

## Was gebaut wird

Die Infoseite bekommt einen Knopf „Eigenes Event anlegen“, über den jede Person ein eigenes Event starten kann.

## Definition of Done

Live öffnet der Knopf auf neuen und bekannten Geräten „Dein eigenes Event“, und dort lässt sich ein Event anlegen.

## Wie geprüft wird

Browser-Tests prüfen Knopf, deutsche und englische Texte und den Weg bis zum angelegten Event; Bremsen und Telegram-Meldung werden nicht neu getestet.

## Kritische Anmerkungen

- Bremsen und Telegram-Meldung bleiben unverändert; die Spec setzt sie als fertig voraus und prüft sie nicht erneut.
- Zusätzlich ändern sich zwei Erklärtexte der Infoseite; das war nicht wörtlich verlangt, folgt aber dem Knopf.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
