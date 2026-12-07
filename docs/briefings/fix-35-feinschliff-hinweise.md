---
spec_file: docs/specs/fast/fix-35-feinschliff-hinweise.md
spec_sha256: 977c9313f6df269b0ba74a6d9338e560dff47906d05aca9d1c46b3c15b99c0f2
spec_frozen_sha256: 5f51018ce26a7b2ae6ed98621450e4b3b29060fd8f86a1defa74fd7b748ff0c5
---

# PO-Briefing: fix-35-feinschliff-hinweise

- **Spec:** docs/specs/fast/fix-35-feinschliff-hinweise.md
- **Issue:** #35
- **Erstellt:** 2026-12-07

## Was gebaut wird

Die Hinweise unten verhalten sich in Randfällen sauber: kein erneutes Vorlesen, Sprachwechsel sofort, späte Antworten werden berücksichtigt.

## Definition of Done

Jeder Teil ist durch einen erst roten, dann grünen Test belegt, die ganze Reihe ist grün und die neue Notiz läuft live.

## Wie geprüft wird

Automatische Tests prüfen jeden Randfall in zwei Browser-Arten, dazu ein Durchlauf im Browser; echte Geräte und Vorleseprogramme bleiben ungeprüft.

## Kritische Anmerkungen

- Die neuen Notiztexte auf Deutsch und Englisch hat Claude formuliert; der Product Owner hat sie nicht gesehen.
- Ob ein Vorleseprogramm erneut ansagt, wird nicht gemessen, nur dass der Hinweis unverändert bleibt.
- Der Live-Nachweis prüft nur Kennung und Notiztext, nicht das Verhalten der Hinweise.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
