---
spec_file: docs/specs/bugfix/sw-vorrat-nur-app.md
spec_sha256: 4a32fdd61e729ce1896d82507603e57d0174ffa7de94ab9d1088857e999e1bfe
spec_frozen_sha256: 845349e9b8576cf6434fcf49b44973202d19454ccf874c4f42d4c63e361b924b
---

# PO-Briefing: sw-vorrat-nur-app

- **Spec:** docs/specs/bugfix/sw-vorrat-nur-app.md
- **Issue:** #47
- **Erstellt:** 2026-12-08

## Was gebaut wird

Infoseite, „Neu“, „Link“ und „Admin“ zeigen nach jeder Auslieferung sofort den Serverstand, während die App unverändert offline funktioniert.

## Definition of Done

Auf dem iPhone-Profil ist der Knopf „Zu deinen Events“ lesbar, die App zeigt weiter „Ohne Netz“, und der Server liefert die neue Gestaltung.

## Wie geprüft wird

Automatische Tests in Chromium und WebKit belegen frische Seiten und unveränderte App; echte iPhone-Prüfung und Serverabnahme bleiben manuell.

## Kritische Anmerkungen

- Offen gehaltene alte Tabs zeigen bis zum Neuladen den alten Stand (dokumentiert).
- Umfang von sieben App-Dateien übersteigt die Richtgrenze, von dir mit „In einem Stück“ freigegeben.
- Neu ist ein sichtbarer Hinweistext (Notiz 9 zur neuen Version), von dir gewählt; er hat keinen eigenen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
