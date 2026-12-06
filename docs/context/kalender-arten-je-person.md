# Kontext: Kalender-Abo, Arten je Person (Issue #22)

## Request Summary

Jede Person wählt auf der Seite „Kalender abonnieren“ selbst, welche Arten von Einträgen in ihrem abonnierten Kalender erscheinen. Vorgabe ist die Einstellung des Events („Im Kalender zeigen“ je Art). Die Abo-Adresse bleibt gleich. Entwurf A ist vom Product Owner am 6.12.2026 freigegeben (Issue #22, Kommentar „Entwurf freigegeben“; Bilder in `docs/artifacts/kalender-arten-je-person/`): eine Zeile je Art mit Haken, dazu „Einträge ohne Art“.

## Related Files

| Datei | Rolle heute |
|---|---|
| `paula/speicher.py` | `SCHEMA` (Stufen 1–5), `Planer.adressen`, `person_aendern`, `arten`; `personen_zu_kalender` löst Abo-Schlüssel auf |
| `paula/kalender.py` | `_eintraege` filtert auf `art["im_kalender"]`; Eintrag ohne Art erscheint nie |
| `paula/dienst.py` | Routen; `adressen` (`GET …/personen/{id}/adressen`), `kalender_abo` |
| `paula/konnektor.py` | `_einstellungen` („Meine Einstellungen“), `WERKZEUGE` mit Angaben |
| `paula/web/app.js` | `kalender()` (Seite), `wahl`, `adressFeld`, `adresseZeigen`; Schalter-Muster `<label class="sw">` (Seite „Erinnerungen“) |
| `paula/texte_de.py`, `paula/texte_en.py` | `app.kalender.…`, `app.arten.kalender`, `konnektor.…` |
| `tests/test_kalender.py`, `test_speicher.py`, `test_dienst.py`, `test_konnektor.py`, `test_oberflaeche.py` | bestehende Tests; `test_kalender_abonnieren_adresse_kopieren` prüft den heutigen Hinweistext |

## Existing Patterns

- Neue Fähigkeit zuerst in `Planer`, dann in beide Türen (Web-Schnittstelle, Konnektor).
- Schema nur als neue Stufe anhängen (nächste: 6).
- Schalter je Person, sofort wirksam ohne Speichern-Knopf: Seite „Erinnerungen“ (`data-erinnerung`), bei Fehler alter Zustand.
- Kein `style="…"` im erzeugten HTML (CSP); Texte nur aus dem Katalog, beide Sprachen mit denselben Schlüsseln.
- Gerätebezogene Einstellungen (`geraet_anmelden`) zählen den Stand des Events nicht weiter.

## Abgleich mit den Schwester-Projekten

- **Frieda** (`frieda-reist/engine/kalender.py`, `konten.py`): Wahl je Person beim Dienst gespeichert (Tabelle `kalender_abo`, JSON), Abo-Adresse bleibt beim Ändern gleich, Bestätigung „Das Abo übernimmt sie beim nächsten Abgleich“. Test-Vorbild: `test_einstellungen_filtern_und_erinnern`. Übernommen: Speicherort, gleichbleibende Adresse, Wortlaut der Wirkung. **Nicht übernommen:** Positivliste (eine später angelegte Art fehlt dort nach dem ersten Speichern); Paula speichert nur Abweichungen von der Vorgabe des Events.
- **Gregor**, **Kotoba:** kein Kalender-Abo.

## Risks

- Bestehende Abos dürfen sich ohne eigenes Zutun nicht ändern (Regression gegen `tests/test_kalender.py`).
- Löschen einer Art oder Person muss die Wahl mit wegräumen (Fremdschlüssel mit `ON DELETE CASCADE`).
- Änderung an `app.js` erzeugt eine neue App-Version (Hinweis „Neue Version verfügbar“ erscheint, gewollt).

## Analysis

- **Type:** Feature.
- **Affected Files:** `paula/speicher.py` (MODIFY), `paula/kalender.py` (MODIFY), `paula/dienst.py` (MODIFY), `paula/konnektor.py` (MODIFY), `paula/web/app.js` (MODIFY), `paula/texte_de.py` (MODIFY), `paula/texte_en.py` (MODIFY); Tests in den fünf Testdateien; Doku `docs/produkt.md`, `docs/umsetzung.md`.
- **Scope/Risk:** rund 150 Zeilen App-Code in 7 Dateien (zwei davon die Textkataloge als Paar); mittleres Risiko, weil der Filter des Abos geändert wird. Als Tech Lead entschieden: ein Schritt, nicht geteilt, weil Dienst, Seite und Konnektor nur zusammen ausgeliefert Sinn ergeben („beide Türen“).
- **Technical Approach:**
  1. **Schema-Stufe 6:** Tabelle `kalender_wahl (person_id → personen ON DELETE CASCADE, art_id → arten ON DELETE CASCADE, zeigen INTEGER, PRIMARY KEY (person_id, art_id))` und Spalte `personen.kalender_ohne_art INTEGER NOT NULL DEFAULT 0`.
  2. **`Planer.kalender_wahl(event, person)`** → `{"arten": [{"id", "bezeichnung", "emoji", "zeigen", "vorgabe"}], "ohne_art": bool}`; `zeigen` ist die eigene Wahl, sonst die Vorgabe (`im_kalender`).
  3. **`Planer.kalender_wahl_setzen(event, person, daten)`** mit `{"arten": {"<Nummer>": bool}, "ohne_art": bool}` (beides freiwillig): Gespeichert wird nur eine Abweichung; ein Wert gleich der aktuellen Vorgabe löscht die Zeile (die Person folgt wieder dem Event). Unbekannte Art oder Art eines anderen Events: Fehler. Zählt den Stand des Events nicht weiter.
  4. **`kalender._eintraege`:** Art erscheint, wenn eigene Wahl bzw. Vorgabe „zeigen“ sagt; Eintrag ohne Art, wenn `kalender_ohne_art`. Gilt für „Alles“ und „Nur meins“, im Abo für alle Events je Event mit der Wahl der Person dort.
  5. **Web-Schnittstelle:** `GET` und `PATCH /api/e/<s>/personen/<nr>/kalender`.
  6. **Web-App:** Seite nach Entwurf A, Liste immer sichtbar, Änderung sofort per `PATCH`, bei Fehler alter Zustand; ohne Netz bleibt die Liste leer (wie die Adresse).
  7. **Konnektor:** „Meine Einstellungen“ nennt die Wahl und nimmt zwei neue Angaben (Arten zeigen, Arten ausblenden; je Liste von Bezeichnungen, dazu das Wort für „ohne Art“).
  8. **Texte** in beiden Sprachen; `app.arten.kalender` wird „Im Kalender zeigen (Vorgabe für alle)“.
- **Alternative (verworfen):** Wahl als Parameter in der Abo-Adresse. Dann müsste jede Person nach einer Änderung neu abonnieren; widerspricht dem Issue.
- **Dependencies:** keine neuen Bibliotheken.
- **Open Questions:** keine.
