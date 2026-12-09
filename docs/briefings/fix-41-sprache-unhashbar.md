---
spec_file: docs/specs/fast/fix-41-sprache-unhashbar.md
spec_sha256: 77276b9e162d1d7ffb3807ab2d3f87b2e66bd382a22be7507faec713b23bece8
spec_frozen_sha256: 903566b32e19f9b2fdd0e5fecea7f3d390f4af1cb02db8221c3169cbb4392198
---

# PO-Briefing: fix-41-sprache-unhashbar

- **Spec:** docs/specs/fast/fix-41-sprache-unhashbar.md
- **Issue:** #41
- **Erstellt:** 2026-12-09

## Was gebaut wird

Eine Liste oder ein Objekt als Sprache führt beim Link-Versand und beim Event-Anlegen nicht mehr zu einem Serverfehler.

## Definition of Done

Beim Anlegen kommt bei solcher Sprache eine saubere 400-Antwort, beim Link-Versand die normale Mail in Browser-Sprache; auf dem Server bestätigt.

## Wie geprüft wird

Je ein automatischer Test für Link-Versand und Event-Anlegen, dazu die ganze Testreihe und ein Live-Aufruf nach dem Einspielen.

## Kritische Anmerkungen

- Die Spec behandelt zusätzlich die Zahl 7 als ungültig, vom Ticket nicht verlangt; gleiche Behandlung, harmlos.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
