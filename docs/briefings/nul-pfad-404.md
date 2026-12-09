---
spec_file: docs/specs/fast/nul-pfad-404.md
spec_sha256: 4e29995330e7fec0cb1b8ca15e2cc0b392f9e45e480ffe156724b124e4dd4dac
spec_frozen_sha256: d7bc16ac5289dc1ab4095e9cc12b6aa78ae247556595dd7fd1d0ec2d9d74030c
---

# PO-Briefing: nul-pfad-404

- **Spec:** docs/specs/fast/nul-pfad-404.md
- **Issue:** #48
- **Erstellt:** 2026-12-09

## Was gebaut wird

Eine Adresse mit verstecktem Sonderzeichen liefert künftig „nicht gefunden“ statt eines Serverfehlers.

## Definition of Done

Die Problem-Adressen unter beiden Pfaden antworten mit 404, gültige Dateien und der Schutz vor fremden Ordnern funktionieren unverändert, lokal und auf dem Server.

## Wie geprüft wird

Ein neuer automatischer Test deckt die Adressen ab; das Fehlen von Fehlermeldungen im Protokoll wird nur manuell per Aufruf am Dienst geprüft.

## Kritische Anmerkungen

- Keine Abweichung vom Ticket; die Zusätze (Doku-Halbsatz, Protokoll-Prüfung) sind klein und unkritisch.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
