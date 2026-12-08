---
spec_file: docs/specs/bugfix/sw-vorrat-nur-app.md
spec_sha256: 7ff80c51ee2173903b7c6b962f5986a545105ea2349ed7e803f9709655a6e46e
spec_frozen_sha256: aa93a1ddd6985e349167091eba64f74a635d604ad964bdaada630c07d72fc714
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
