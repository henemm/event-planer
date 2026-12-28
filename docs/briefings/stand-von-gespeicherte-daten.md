---
spec_file: docs/specs/fast/stand-gespeicherte-daten.md
spec_sha256: e8ed62c81a69acba1540a2d9a40c83052072ad5eadc504914b744980f14700a2
spec_frozen_sha256: f5b7c08ee2874b01969ebdf358492fc69b78cc72aa823907198ab0de90879255
---

# PO-Briefing: stand-von-gespeicherte-daten

- **Spec:** docs/specs/fast/stand-gespeicherte-daten.md
- **Issue:** #76
- **Erstellt:** 2026-12-28

## Was gebaut wird

Ohne Netz zeigt Paula unter dem Hinweis „Ohne Netz“, von wann der gespeicherte Plan stammt.

## Sichtbare Änderung

- **Heute:** Ohne Netz oder bei Störung zeigt Paula den gespeicherten Plan, aber nicht, wie alt er ist.
- **Danach:** Unter „Ohne Netz“ steht eine zweite Zeile, zum Beispiel „Stand von So., 27.12., 14:05“ (Ortszeit, in Englisch „As of …“). Mit Netz verschwindet sie wieder.
- **Was wegfällt oder schlechter wird:** Ein gespeicherter Plan, der älter als 30 Tage ist, wird nicht mehr gezeigt, stattdessen erscheint „Keine Verbindung …“. Sonst nichts.

## Definition of Done

Ohne Netz zeigt die App den gespeicherten Plan mit „Stand von …“, und der Browser-Test ohne Netz belegt es live.

## Wie geprüft wird

Browsertests ohne Netz und bei Störung prüfen Stand-Zeile, Englisch, Verschwinden bei Netz, alte Vorräte und 30-Tage-Grenze; das Nachschreiben je Minute bleibt ungeprüft.

## Kritische Anmerkungen

- Die 30-Tage-Grenze folgt aus dem Standard („im Alter begrenzt“) und ist vom PO im Epic freigegeben; Wegfall ist gewollt.
- Zusätzlich zum Ticket entsteht eine Änderungsnotiz 21 für die Nutzer; sie ist üblich und harmlos.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
