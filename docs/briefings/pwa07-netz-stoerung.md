---
spec_file: docs/specs/fast/netz-stoerung.md
spec_sha256: 939306f65474282180d0f59077d4dbedc08daf9803386bff60c754c30fa43dee
spec_frozen_sha256: 0a41e5c79439a2b5ab7b29a3fff159faef0c371e94b49c57a91a3ab4d542cf64
---

# PO-Briefing: pwa07-netz-stoerung

- **Spec:** docs/specs/fast/netz-stoerung.md
- **Issue:** #74
- **Erstellt:** 2026-12-28

## Was gebaut wird

Paula sagt beim Start und im Betrieb verständlich, ob das Netz fehlt oder sie selbst gestört ist, nie mit leerer Seite.

## Sichtbare Änderung

- **Heute:** Bei Störung oder fehlendem Netz ohne gespeicherten Plan bleibt die Seite leer. Bei einer Störung meldet die Zeile oben fälschlich „wieder da“.
- **Danach:** Statt leerer Seite steht ein Satz, etwa „Paula ist gerade gestört. Es geht gleich von selbst weiter.“ Oben steht bei Störung „Paula ist gerade gestört, Haken werden nachgetragen“. Fehlen sogar die Texte, steht „Paula ist gerade nicht erreichbar.“
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Beim Start erscheint bei fehlendem Netz oder Störung immer ein verständlicher Satz, nie eine leere Seite, und er verschwindet von selbst bei Rückkehr.

## Wie geprüft wird

Browsertests simulieren kein Netz und Störung mit und ohne gespeicherten Plan sowie Rückkehr; echtes Verhalten live bleibt Nachprüfung nach dem Einspielen.

## Kritische Anmerkungen

- Das Nicht-Aufblitzen des Ersatzsatzes im Normalstart steht in AC-6, im Testplan aber nicht ausdrücklich als Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
