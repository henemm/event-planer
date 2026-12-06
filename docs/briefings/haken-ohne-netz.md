---
spec_file: docs/specs/fast/haken-ohne-netz.md
spec_sha256: 61a81fd57ec10287166d9c99a586beed239105fa879b0a127eccf8f8db2c40b9
spec_frozen_sha256: 123cc7c78d6d395854ea6dafd80ba31d252751005933a33704aef31d84173577
---

# PO-Briefing: haken-ohne-netz

- **Spec:** docs/specs/fast/haken-ohne-netz.md
- **Issue:** #28
- **Erstellt:** 2026-12-06

## Was gebaut wird

Als App abgelegt, bittet Paula das Gerät, ihre Daten, also Plan und vorgemerkte Haken, nicht wegzuräumen.

## Definition of Done

Beim Start der abgelegten App geht genau eine Bitte ans Gerät, im Browser-Tab keine, und die „Was ist neu“-Notiz erscheint in Deutsch und Englisch.

## Wie geprüft wird

Automatische Tests prüfen Bitte, Tab-Verhalten, Fehlerfälle, Notiztexte und das Nachtragen bei gestörtem Dienst; ob das Gerät die Daten wirklich behält, lässt sich nicht prüfen.

## Kritische Anmerkungen

- Abweichung: Der verlangte Umzug in den anderen Speicher entfällt, begründet mit Quellen; das Issue erlaubte das mit „wo nötig“.
- Zusatz: Eine neue „Was ist neu“-Notiz kommt dazu, die das Issue nicht verlangte.
- Zwei Tests entstehen nur, falls bestehende Tests das nicht schon abdecken; die Spec lässt offen, welche.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
