# PO-Briefing: personen-kreise-und-verlauf

- **Spec:** docs/specs/feature/personen-kreise-und-verlauf.md
- **Issue:** #10 und #11
- **Erstellt:** 2026-12-06

## Was gebaut wird

Personen bekommen Farbe, eindeutiges Kürzel und Wunsch-Emoji; Einträge zeigen unauffällig, wer zuletzt geändert hat, mit aufklappbarem Verlauf.

## Definition of Done

Omi, Opa und Olaf sind an Farbe und Kürzel unterscheidbar, ein Emoji ist wählbar, und unten im Eintrag steht aufklappbar „Zuletzt geändert von …“.

## Wie geprüft wird

Automatische Tests belegen Kürzel, Farben, Kontrast, Verlauf, Claude-Zugriff und unveränderten Kalender; nur die Doku-Nachträge prüft der Product Owner von Hand.

## Kritische Anmerkungen

- Nicht verlangt: Wer ein Event anlegt, übernimmt sein Emoji; die Farbe einer Person ist nicht änderbar.
- Stille Löschungen (Zusatzfeld, Art, Person entfernen) erscheinen nicht im Verlauf.
- Claude nennt Weltzeit, die App die Gerätezeit; Uhrzeiten können abweichen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
