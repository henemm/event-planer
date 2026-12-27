---
spec_file: docs/specs/fast/zeitgrenze-anfragen.md
spec_sha256: 63484a7d41e6d5b2def2d46bd9366973824d660c8ad45b908c8ea8e0252cf6b5
spec_frozen_sha256: 73bad168ef5c828512169d3f10969b1047b3894bb0cdfc05c49db2955d945e53
---

# PO-Briefing: zeitgrenze-anfragen

- **Spec:** docs/specs/fast/zeitgrenze-anfragen.md
- **Issue:** #73
- **Erstellt:** 2026-12-28

## Was gebaut wird

Bei schwachem Netz bricht jede Anfrage der App nach rund 10 Sekunden ab, und der Nutzer sieht eine verständliche Meldung.

## Sichtbare Änderung

- **Heute:** Bei hängender Verbindung wartet die App endlos und sagt nichts.
- **Danach:** Nach rund 10 Sekunden erscheint die bekannte Meldung, etwa „Ohne Netz geht nur Abhaken.“ oder „Keine Verbindung. Bitte gleich noch einmal versuchen.“
- **Was wegfällt oder schlechter wird:** Nichts. Schnelle Antworten, Fehlermeldungen und echter Netzausfall verhalten sich unverändert.

## Definition of Done

Hängt der Dienst, erscheint nach rund 10 Sekunden die Netz-Meldung, die App bleibt bedienbar, und alle Tests sind grün.

## Wie geprüft wird

Browsertests mit vorgespulter Uhr belegen Abbruch bei hängender Antwort und hängendem Inhalt; nicht geprüft wird echtes Mobilnetz.

## Kritische Anmerkungen

- Nur Anlegen und die Seite „Event anlegen“ haben Browsertests; die übrigen Anfragen sichert nur ein Quelltext-Test ab.
- Bei langsamem, aber vorhandenem Netz erscheint „Ohne Netz“, obwohl Netz da ist; Wortlaut bleibt bewusst unverändert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
