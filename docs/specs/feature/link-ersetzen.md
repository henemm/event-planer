---
entity_id: link-ersetzen
type: feature
created: 2026-12-27
updated: 2026-12-27
status: draft
workflow: link-ersetzen
version: "1.0"
tags: [pwa, zugang, link, kalender, konnektor, mitteilungen, textkatalog]
---

# Link eines Events ersetzen (Issue #84)

## Approval

- [ ] Approved

## Purpose

Ein weitergegebener Link lässt sich heute nicht zurückziehen. Wer das Event angelegt hat, kann ihn künftig durch einen neuen ersetzen: Der alte Link und alles, was aus ihm entstanden ist, öffnet nichts mehr, der neue öffnet alles, kein Eintrag geht verloren, und das Gerät der anlegenden Person läuft ohne Neuanmeldung weiter. Teil von Epic #72.

## Source

- **File:** `paula/speicher.py`, `paula/dienst.py`, `paula/web/app.js`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** in `speicher.py` neu `Planer.link_ersetzen(event_id, person_id)`, angepasst `erinnert_merken`; in `dienst.py` neue Route `POST /api/e/{schluessel}/link`; in `app.js` `eventTitel()`, `laden()`, `gestartet()`, der Abschnitt „Gedächtnis des Geräts“ und neu die Rückfrage, der Umzug der Gerätedaten und das Fenster „Link ersetzt“

Kontext und Ansatz: `docs/context/link-ersetzen.md`.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `Planer._nur_anleger` | function | Berechtigung: dieselbe wie beim Löschen des Events |
| `Planer._Schreiben` | class | Alle Änderungen in einer Transaktion, der Stand des Events zählt weiter |
| `Planer._aufraeumen` | function | Entfernt Claude-Verbindungen, an denen niemand mehr hängt |
| `paula/dienst.py` `_event`, `_wer`, `_antwort`, `_fuer_betreiber`, `app_seite`, `_manifest` | module | Zugang zur neuen Route; Admin-Seite, Seite, Manifest und Symbol lesen den Schlüssel bei jedem Abruf |
| `paula/web/betreiber.js` | module | Zeigt den Link aus `/api/betreiber/events`; unverändert |
| `paula/web/sw.js` | module | Unverändert: liefert das Gerüst auch für alte Adressen, die App entscheidet nach der Antwort des Dienstes |
| `paula/web/app.js` `#frage`, `linkFeld`, `linkBedienen`, `eventVergessen`, `eventLink`, `nachtragen`, `geraetAbgleichen` | module | Vorhandene Bausteine für Rückfrage, Anzeige des Links, Aufräumen und erneutes Anmelden des Geräts |
| `paula/konnektor.py`, `paula/kalender.py`, `paula/mail.py`, `paula/erinnern.py` | module | Bauen Links und Adressen aus dem aktuellen Stand; unverändert |
| `tests/notizen_stand.json` | tests | Neuer Stand der App mit neuer Änderungsnotiz |
| Keine neuen Bibliotheken, keine neue Schema-Stufe | – | – |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/speicher.py` | MODIFY | `link_ersetzen`; `erinnert_merken` verträgt ein gelöschtes Gerät (ca. +40 Zeilen) |
| `paula/dienst.py` | MODIFY | Route `POST /api/e/{s}/link` (ca. +10 Zeilen) |
| `paula/web/app.js` | MODIFY | Knopf, Rückfrage, Umzug der Gerätedaten, Weiterleitung, Neuladen bei 404, Fenster mit neuem Link (ca. +80 Zeilen) |
| `paula/web/app.css` | MODIFY | Meldung in Warnfarbe unter dem Knopf (ca. +2 Zeilen) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Neue Texte und Änderungsnotiz (je ca. +12 Zeilen) |
| `tests/notizen_stand.json` | MODIFY | Ein Eintrag zum neuen Stand |
| `tests/test_speicher.py`, `test_dienst.py`, `test_konnektor.py`, `test_kalender.py`, `test_erinnern.py`, `test_auslieferung.py`, `test_oberflaeche.py` | MODIFY | Tests zu den Kriterien |
| `docs/umsetzung.md`, `docs/produkt.md` | MODIFY | Ersetzen des Links, neue Zeile in der Tabelle der Schnittstelle |

### Estimated Changes

- Files: 6 Code- und Textdateien (mit `notizen_stand.json`), 7 Testdateien, 2 Doku-Dateien
- LoC: unter +250/-10 App-Code, ca. +250 Tests

### Nicht im Umfang

- Kein Konnektor-Werkzeug zum Ersetzen (das Ticket verlangt es in der App).
- Kein Knopf zum Ersetzen auf der Admin-Seite; sie zeigt nur den jeweils gültigen Link.
- Keine Änderung an der Berechtigung: gleiche wie beim Löschen. Ein stärkerer Schutz ist ein eigener Teil von Epic #72.
- `sw.js` bleibt unverändert.

## Implementation Details

### Speicher

`link_ersetzen(event_id, person_id)` prüft zuerst `_nur_anleger` und macht dann in einer Transaktion (`_Schreiben` mit dem Event):

1. neuer Schlüssel des Events (`secrets.token_urlsafe(16)`);
2. je Person des Events ein neuer Kalender-Schlüssel;
3. jede Claude-Verbindung, an der eine Person des Events hängt, wird ganz aufgelöst: Jede Person daran, auch in anderen Events, bekommt eine eigene neue Verbindung mit neuem Verbindungs- und Kalender-Schlüssel; danach `_aufraeumen`;
4. die Geräte für Mitteilungen aller Personen des Events werden gelöscht;
5. `anleger_email` wird geleert.

Rückgabe ist der neue Schlüssel. Einträge, Personen, Arten, Zusatzfelder, Verlauf, Kalender-Wahl und Anleger bleiben unverändert. Damit wird alles zurückgesetzt, was zum alten Link gehört, nicht nur der Schlüssel selbst.

`erinnert_merken` schreibt nur, wenn das Gerät noch existiert (`INSERT OR IGNORE … SELECT … WHERE EXISTS`), damit ein Lauf der Erinnerungen, während dessen der Link ersetzt wurde, nicht abbricht.

### Dienst

`POST /api/e/{s}/link` ohne Körper: `_event`, `_wer`, `link_ersetzen`; Antwort 200 `{"schluessel": "<neu>"}` mit `Cache-Control: no-store`. Fehler wie beim Löschen: `wer_fehlt` (400), `nur_anleger` (403, vorhandener Text unverändert), unbekannter Schlüssel 404.

### App

- **Knopf:** auf „Titel und Zeitraum“ unter „Link für alle“, nur für die anlegende Person.
- **Rückfrage:** im Fenster `#frage`, Knöpfe „Link ersetzen“ (rot wie „Event löschen“, weil es sich nicht zurücknehmen lässt) und „Abbrechen“; der Fokus liegt auf „Abbrechen“ (BED-06). Der Absatz zur E-Mail-Adresse erscheint nur, wenn eine hinterlegt ist.
- **Ablauf nach dem Ja:** erst `nachtragen()` (vorgemerkte Haken noch zum Dienst), dann die Abfrage des Plans anhalten (der eigene Tab darf sich während des Wechsels nicht selbst leeren), dann `POST /link`. Scheitert er, bleibt alles wie es ist; die Meldung des Dienstes oder „Ohne Netz geht nur Abhaken.“ steht direkt am Knopf „Link ersetzen“ und bleibt dort stehen, bis erneut getippt oder die Ansicht verlassen wird (BED-05); die Abfrage läuft weiter.
- **Umzug im Gerätespeicher**, unmittelbar nach der Antwort: `paula.<alt>`, `paula.plan.<alt>` (mit dem neuen Schlüssel im gemerkten Event) und `paula.offen.<alt>` auf den neuen Schlüssel; in `paula.events` und `paula.zuletzt` den Schlüssel ersetzen; Weiterleitung `paula.umzug.<alt>` = neu nur in diesem Gerätespeicher. Danach `sessionStorage` `paula.ersetzt` = neu und `location.replace` auf den neuen Link (echte Navigation, damit Seite, Manifest und Gerät-Anmeldung neu aufsetzen).
- **Weiterleitung:** `app.js` prüft beim Start vor dem ersten Abruf `paula.umzug.<Schlüssel der Adresse>` und geht dann auf den neuen Link, ohne die alte Adresse abzufragen. So folgt auch die installierte App mit alter `start_url`; mehrfaches Ersetzen folgt Schritt für Schritt.
- **Fenster danach:** wie nach dem Anlegen, mit dem neuen Link und „Link kopieren“. War eine E-Mail-Adresse hinterlegt (vor dem Wechsel in `sessionStorage` vermerkt), erinnert das Fenster daran, sie neu einzutragen.
- **Mitteilungen:** Die Anmeldung des Browsers bleibt bestehen (`sw.js` gilt für alle Events). Auf demselben Gerät meldet der Abgleich (`geraetAbgleichen`) das Gerät von selbst wieder an, beim Start oder nach „Wer bist du?“; die anlegende Person muss nichts tun. Nur wer Paula plant mit dem neuen Link neu auf den Startbildschirm legt (auf dem iPhone ein eigener Speicher), schaltet die Mitteilungen neu ein; das sagt die Rückfrage.
- **Offene Seiten mit altem Link:** Antwortet die Abfrage des Plans (nur diese, nicht Aufrufe zu einzelnen Einträgen) bei schon geladenem Plan mit 404, lädt die Seite einmal neu. Der Start mit 404 räumt wie heute auf (`eventVergessen`) und zeigt „Das gibt es nicht (mehr).“ statt des Plans. Das gilt damit auch für ein gelöschtes Event.

### Texte

Neue Schlüssel in beiden Katalogen:

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.events.ersetzen` | Link ersetzen | Replace link |
| `app.events.ersetzen.frage` | Link ersetzen? | Replace the link? |
| `app.events.ersetzen.text` | Der alte Link öffnet danach nichts mehr. Gib den neuen an alle weiter, die weiter mitplanen sollen. Alle Einträge bleiben. | The old link will no longer open anything. Send the new one to everyone who should keep planning. All entries stay. |
| `app.events.ersetzen.folgen` | Alle richten Kalender-Abo und Verbindung zu Claude neu ein, auch du. Eine solche Verbindung gilt dann auch für andere Events nicht mehr. Wer Paula plant neu auf den Startbildschirm legt, schaltet auch die Mitteilungen neu ein. Haken, die andere noch nicht übertragen haben, gehen verloren. | Everyone has to set up the calendar subscription and the Claude connection again, including you. Such a connection then stops working for other events too. Anyone who adds Paula plant to the home screen again also has to turn notifications on again. Ticks that others have not yet synced are lost. |
| `app.events.ersetzen.email` | Deine hinterlegte E-Mail-Adresse wird entfernt. Trage sie danach neu ein, wenn du dir den Link später schicken lassen willst. | Your stored email address will be removed. Enter it again afterwards if you want to have the link sent to you later. |
| `app.events.ersetzt` | Der Link ist ersetzt | The link has been replaced |
| `app.events.ersetzt.hinweis` | Gib diesen neuen Link an alle weiter, die mitplanen sollen. Der alte öffnet nichts mehr. | Send this new link to everyone who should keep planning. The old one no longer opens anything. |
| `app.events.ersetzt.email` | Deine E-Mail-Adresse ist entfernt. Trage sie unter „Titel und Zeitraum“ neu ein. | Your email address has been removed. Enter it again under “Title and period”. |
| `app.events.ersetzt.neu_einrichten` | Kalender-Abo und Verbindung zu Claude richtest du in den Einstellungen neu ein. | Set up the calendar subscription and the Claude connection again in the settings. |

Änderungsnotiz mit der nächsten freien Nummer (Stand heute 17), Datum des Tags der Auslieferung:

| Feld | Deutsch | Englisch |
|---|---|---|
| `satz` | Du kannst den Link deines Events jetzt ersetzen. | You can now replace the link of your event. |
| `punkt.1` | Wer das Event angelegt hat, findet „Link ersetzen“ unter „Titel und Zeitraum“. Der alte Link öffnet danach nichts mehr. | If you created the event, you find “Replace link” under “Title and period”. The old link then no longer opens anything. |

### Reihenfolge

Zuerst Entwurf der sichtbaren Stellen (Knopf, Rückfrage, Fenster mit neuem Link, Texte) als privates Artefakt mit erfundenen Daten zur Prüfung nach dem Bedienkonzept durch den Leitstand (2026-12-27). Dann Tests (TDD RED), Speicher, Dienst, Texte, App, Notiz, Doku, ganze Testreihe.

### Bekannte Grenzen

- Berechtigung zum Ersetzen wie beim Löschen.
- Nicht übertragene Haken auf Geräten anderer gehen mit dem alten Link verloren; ein Gerät ohne Netz behält seinen zuletzt geladenen Stand.
- Wurde im Browser ersetzt und hat die installierte App einen eigenen Speicher, wird sie mit dem neuen Link neu angelegt.
- Geht die Antwort auf das Ersetzen unterwegs verloren (Netzabbruch), kennt das Gerät den neuen Link nicht; der Admin sieht ihn auf der Admin-Seite.
- Ein Event ohne anlegende Person kann in der App niemand ersetzen.

## Definition of Done

- [ ] Jedes Acceptance Criterion ohne den Zusatz „nachgelagert“ ist durch einen automatischen Test belegt
- [ ] Der Entwurf ist vor dem Bau durch den Leitstand nach dem Bedienkonzept geprüft
- [ ] Die ganze Testreihe ist grün
- [ ] Nach der Auslieferung ist an einem erfundenen Event belegt: alter Link tot, neuer öffnet alles (AC-14)

## Test Plan

### Automated Tests (TDD RED)

- [ ] Test 1 (`test_speicher.py`): GIVEN das Beispiel-Event mit Einträgen, Kalender-Adressen, Claude-Verbindung, Gerät und E-Mail WHEN die anlegende Person den Link ersetzt THEN sind alle alten Schlüssel unbekannt, die neuen führen zum selben Event, und der Plan ist inhaltlich gleich.
- [ ] Test 2 (`test_dienst.py`): GIVEN ein ersetzter Link WHEN alte und neue Adresse für Seite, API, Manifest und Symbol abgefragt werden THEN antworten die alten mit 404 und die neuen mit 200.
- [ ] Test 3 (`test_dienst.py`): GIVEN ein ersetzter Link WHEN die Admin-Seite ihre Events über `/api/betreiber/events` liest THEN steht dort der neue Link, und er öffnet den Plan.
- [ ] Test 4 (`test_oberflaeche.py`): GIVEN die anlegende Person hat das Event offen WHEN sie den Link ersetzt und die Rückfrage bestätigt THEN sieht sie den neuen Link und den vollständigen Plan, ohne „Wer bist du?“.
- [ ] Test 5 (`test_oberflaeche.py`): GIVEN eine zweite Person hat die Seite mit dem alten Link offen WHEN ersetzt wird THEN zeigt ihre Seite „Das gibt es nicht (mehr).“ statt des Plans.

## Acceptance Criteria

Alle Beispiele nutzen die erfundenen Daten des Beispiel-Events.

- **AC-1:** Given ein Event mit Einträgen, Personen, Arten, Zusatzfeldern und Verlauf / When die anlegende Person den Link ersetzt / Then sind Plan, Personen und Verlauf inhaltlich unverändert, nur der Schlüssel ist neu und der Stand ist gestiegen. Test: `tests/test_speicher.py::test_link_ersetzen_behaelt_alle_inhalte`.
- **AC-2:** Given ein ersetzter Link / When Seite, API unter `/api/e/`, Manifest und Symbol mit altem und neuem Schlüssel abgerufen werden / Then antworten die alten mit 404 und die neuen mit 200; Manifest und Link in den Konnektor-Antworten nennen den neuen. Test: `tests/test_dienst.py::test_alter_link_404_neuer_link_oeffnet`.
- **AC-3:** Given eine andere Person des Events oder ein Aufruf ohne Person / When `POST /api/e/<s>/link` aufgerufen wird / Then kommt 403 `nur_anleger` beziehungsweise 400 `wer_fehlt` und kein Schlüssel ändert sich. Test: `tests/test_dienst.py::test_link_ersetzen_nur_mit_der_berechtigung_wie_beim_loeschen`.
- **AC-4:** Given Kalender-Abos je Person und für alle eigenen Events / When ersetzt wird / Then antworten die alten Adressen aller Beteiligten mit 404 und die neuen enthalten dieselben Termine; die Kalender-Wahl je Person bleibt. Test: `tests/test_kalender.py::test_link_ersetzen_erneuert_alle_kalenderadressen`.
- **AC-5:** Given eine Claude-Verbindung, an der eine Person des Events und weitere Events hängen / When ersetzt wird / Then antwortet die alte Verbindungsadresse mit 404, jede Person daran hat eine eigene neue Verbindung (auch in den anderen Events), verwaiste Verbindungen sind gelöscht, und Events ohne Beteiligung bleiben unberührt. Test: `tests/test_konnektor.py::test_link_ersetzen_loest_betroffene_verbindungen_auf`.
- **AC-6:** Given angemeldete Geräte mehrerer Personen / When ersetzt wird / Then ist kein Gerät dieses Events mehr angemeldet, Geräte anderer Events bleiben, und `erinnert_merken` für ein gelöschtes Gerät wirft keinen Fehler; das Gerät der anlegenden Person mit eingeschalteten Mitteilungen ist nach dem Wechsel auf den neuen Link ohne ihr Zutun wieder angemeldet. Test: `tests/test_erinnern.py::test_link_ersetzen_meldet_geraete_ab` und `tests/test_oberflaeche.py::test_link_ersetzen_meldet_das_eigene_geraet_wieder_an`.
- **AC-7:** Given eine hinterlegte E-Mail-Adresse / When ersetzt wird / Then ist sie entfernt und „Link zuschicken“ verschickt für dieses Event nichts; trägt die anlegende Person sie neu ein, nennt die Mail den neuen Link. Test: `tests/test_auslieferung.py::test_link_zuschicken_nach_dem_ersetzen`.
- **AC-8 (Rettungsweg):** Given ein ersetzter Link / When die Admin-Seite über `/api/betreiber/events` die Events liest / Then steht beim Event der neue Link, der den Plan öffnet, und der alte steht nirgends in der Antwort. Test: `tests/test_dienst.py::test_admin_sieht_nach_dem_ersetzen_den_neuen_link`.
- **AC-9:** Given die anlegende Person auf „Titel und Zeitraum“ / When sie „Link ersetzen“ tippt und in der Rückfrage „Abbrechen“ wählt / Then ändert sich nichts; andere Personen sehen den Knopf nicht; die Rückfrage zeigt den Wortlaut der Texttabelle, den Absatz zur E-Mail nur bei hinterlegter Adresse; der Bestätigungsknopf ist rot, der Fokus liegt auf „Abbrechen“. Test: `tests/test_oberflaeche.py::test_link_ersetzen_fragt_vorher_nach`.
- **AC-10:** Given die anlegende Person mit einem vorgemerkten, noch nicht übertragenen Haken / When sie den Link ersetzt / Then steht die Seite unter der neuen Adresse, zeigt im Fenster „Der Link ist ersetzt“ den neuen Link, fragt nicht „Wer bist du?“, erinnert im Fenster nur dann an die E-Mail-Adresse, wenn vorher eine hinterlegt war, der Haken ist erhalten, und unter „Event wechseln“ steht das Event einmal mit neuem Schlüssel (Chromium und WebKit). Test: `tests/test_oberflaeche.py::test_link_ersetzen_geraet_der_anlegenden_person_laeuft_weiter`.
- **AC-11:** Given das Gerät hat den Link ersetzt / When die alte Adresse erneut geöffnet wird (wie die installierte App mit alter Startadresse) / Then landet es ohne Abruf der alten API beim neuen Link, auch nach zweimaligem Ersetzen. Test: `tests/test_oberflaeche.py::test_alte_adresse_leitet_auf_diesem_geraet_weiter`.
- **AC-12:** Given ein anderes Gerät hat die Seite mit dem alten Link offen oder öffnet ihn neu / When ersetzt wurde / Then zeigt es „Das gibt es nicht (mehr).“ ohne Plan, das Event steht nicht mehr unter „Event wechseln“, die Gerätedaten zum alten Schlüssel sind gelöscht und die Seite lädt nicht in einer Schleife. Test: `tests/test_oberflaeche.py::test_fremdes_geraet_wird_bei_ersetztem_link_geleert`.
- **AC-13:** Given beide Textkataloge / When sie verglichen werden / Then haben sie dieselben Schlüssel, die neuen Texte entsprechen den Tabellen oben, kein sichtbarer Text steht im Code, und die Änderungsnotiz ist in `tests/notizen_stand.json` eingetragen. Test: `tests/test_auslieferung.py::test_texte_zum_link_ersetzen_in_beiden_katalogen` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.
- **AC-14 (nachgelagert):** Given die ausgelieferte Version und ein eigens angelegtes, erfundenes Event / When dort der Link ersetzt wird / Then öffnet der alte Link nichts mehr, der neue zeigt alle Einträge, und das Gerät der anlegenden Person läuft ohne Neuanmeldung weiter.
- **AC-15:** Given die anlegende Person bestätigt die Rückfrage / When das Ersetzen scheitert (kein Netz oder der Dienst lehnt ab) / Then bleibt die Seite unter dem alten Link, die Gerätedaten bleiben unverändert, eine Meldung steht direkt am Knopf und bleibt stehen, und die Abfrage des Plans läuft weiter. Test: `tests/test_oberflaeche.py::test_link_ersetzen_scheitert_und_aendert_nichts`.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Keine neue Technik und keine neue Schema-Stufe: vorhandene Schlüssel werden neu erzeugt, die Berechtigung ist dieselbe wie beim Löschen. Die Festlegung „alles zurücksetzen, was zum alten Link gehört“ steht in dieser Spec.

## Entscheidungen

- Leitstand, 2026-12-27 (nicht Henning): Betroffene Claude-Verbindungen werden ganz aufgelöst, auch für andere Events, und die hinterlegte E-Mail-Adresse wird entfernt. Grund: Das Ticket verlangt eine bewusste Entscheidung je Weg. Damit ist dazu keine Frage mehr offen.

## Changelog

- 2026-12-27: Initial spec created
