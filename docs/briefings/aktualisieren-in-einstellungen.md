---
spec_file: docs/specs/feature/aktualisieren-in-einstellungen.md
spec_sha256: dc1c477bdf5fdbc2a9e9ca6131741aab1e5d0225bffd1eadbff60d608719ab39
spec_frozen_sha256: cc188c92e0fe669b8a31c0678ddb1554c454b0b47e342d0f43faf236778f5286
---

# PO-Briefing: aktualisieren-in-einstellungen

- **Spec:** docs/specs/feature/aktualisieren-in-einstellungen.md
- **Issue:** #25
- **Erstellt:** 2026-12-06

## Was gebaut wird

In den Einstellungen kann man nach einer neuen Version suchen lassen und eine wartende Version übernehmen, auch nach „Später“.

## Definition of Done

Unter der Versionszeile steht „Auf Neueres prüfen“; ein Tipp meldet „Aktuell“ oder bietet „Aktualisieren“ an, auch nach „Später“.

## Wie geprüft wird

Automatische Tests in zwei Browsern belegen jede Anforderung, auch Friedas Sonderfall mit zusammengelegter Prüfung; nur der Doku-Nachtrag wird von Hand geprüft.

## Kritische Anmerkungen

- Zusatz: Offene Einstellungen wechseln von selbst auf „Aktualisieren“, sobald eine Version geladen ist; im Ticket nicht verlangt.
- Der Test zum Warten bis 90 Sekunden prüft nur 5 Sekunden Verzögerung; die Obergrenze selbst bleibt ungetestet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
