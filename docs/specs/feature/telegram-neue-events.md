---
entity_id: telegram-neue-events
type: feature
created: 2026-12-09
updated: 2026-12-09
status: draft
workflow: telegram-neue-events
version: "1.0"
tags: [neu, telegram, melden, hintergrund, textkatalog, einstellungen]
---

# Telegram-Meldung bei neuem Event über /neu (Issue #42)

## Approval

- [ ] Approved

## Purpose

Wer über die offene Seite `/neu` ein eigenes Event anlegt, tut das ohne Wissen des Betreibers. Künftig bekommt der Betreiber dazu sofort eine Telegram-Nachricht mit Titel, Zeitraum, Name des Anlegers und Sprache des Events, damit er sieht, was auf seiner Instanz entsteht. Zugang und Ziel kommen aus den Einstellungen der Instanz; ohne sie bleibt alles beim Alten. Ein Ausfall von Telegram darf das Anlegen weder verhindern noch verzögern.

Entscheidung des Product Owners vom 9.12.2026: Variante A, „erst nur sofort“. Die Tageszusammenfassung samt Umschalter und Schema-Stufe ist Issue #50 und wird erst bei Bedarf gebaut. Telegram ist hier eine ausdrückliche Ausnahme von „Telegram nur für Ausfälle“ (PO, 8.12.2026).

## Source

- **File:** `paula/melden.py` (neu), `paula/dienst.py`, `paula/einstellungen.py`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** neu `melden.nachricht()` und `melden.senden()`; geändert `event_neu()` in `dienst.py`; neue Felder `Einstellungen.telegram_*`

Kontext und Analyse: `docs/context/telegram-neue-events.md`.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/dienst.py` `event_neu`, `link_schicken`, `_mail_senden`, `bremsen["unterwegs"]` | module | Vorbild und Einhängestelle: Hintergrundaufgabe, festgehalten bis sie fertig ist, Fehler nur ins Log |
| `paula/mail.py` `_datum` | module | Formatierung von Datum und Zeitraum je Sprache; wird von `melden.py` mitbenutzt (kein Neubau) |
| `paula/texte.py`, `texte_de.py`, `texte_en.py` | module | Textkatalog; `texte.VORGABE` ist die Vorgabesprache der Instanz |
| `paula/einstellungen.py` | module | Neue Felder aus `PAULA_TELEGRAM_*` |
| `paula/speicher.py` `person_lesen` (über `Planer`) | module | Name des Anlegers aus `event["ich"]`; die E-Mail-Adresse wird nicht gelesen |
| `paula/sichern.py` `melden` | module | Nur Vorbild für „ausgehender Aufruf mit Zeitlimit“; bleibt unverändert (urllib, nicht aiohttp) |
| `aiohttp` (Client und Test-Server) | Bibliothek | Schon Abhängigkeit; kein neuer Pool-Thread, keine neue Bibliothek |
| Telegram Bot-API `sendMessage` | extern | Ziel des POST; in Tests nur ein lokaler Fake-Server |
| `tests/test_dienst.py` (Fixture `dienst`, `_neu`, `MARA`), `tests/test_auslieferung.py` | tests | Muster; die Auslieferungstests prüfen Vorlage und Doku |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/melden.py` | CREATE | `nachricht(einstellungen, event, name)` und `senden(einstellungen, text)` (ca. 45 Zeilen) |
| `paula/dienst.py` | MODIFY | `event_neu` startet nach dem Zählen die Aufgabe, festgehalten in `bremsen["unterwegs"]` (ca. 12 Zeilen) |
| `paula/einstellungen.py` | MODIFY | Felder `telegram_token`, `telegram_ziel`, `telegram_thema`, `telegram_adresse` und Laden (ca. 10 Zeilen) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Text `melden.neu_event` (je ca. 3 Zeilen) |
| `betrieb/einstellungen.beispiel` | MODIFY | Drei Platzhalterzeilen mit Erklärung |
| `docs/betrieb.md` | MODIFY | Die drei Einstellungen beschreiben; Hinweis, dass der Name an Telegram geht |
| `tests/test_melden.py` | CREATE | Fake-Telegram-Server und alle Fälle aus dem Test Plan |
| `tests/test_auslieferung.py` | MODIFY | Vorlage enthält die drei Einstellungen ohne Wert; `docs/betrieb.md` nennt sie |
| `paula/speicher.py`, `paula/mail.py`, `paula/sichern.py`, `paula/web/*` | unverändert | Keine Schema-Stufe, kein Eingriff in die Oberfläche |

### Estimated Changes

- Files: 5 App-Dateien (die zwei Kataloge als Paar), dazu Vorlage, Doku und 2 Testdateien. Innerhalb der Grenze von 5 App-Dateien.
- LoC: ca. +80 App-Code (Grenze 250), ca. +150 Tests
- Risiko: gering bis mittel. Neuer ausgehender Aufruf mit Geheimnis (Token in der URL) und Weitergabe des Namens an einen Drittanbieter; gemindert durch Logregel und Test, Zeitlimit und Hintergrundaufgabe.

### Nicht im Umfang

- Umschalter `PAULA_MELDEN`, Tageszusammenfassung, Uhrzeit-Einstellung und Schema-Stufe (Tabelle für den Meldestand): Issue #50, erst bei Bedarf.
- Meldungen zu anderen Ereignissen (Anlegen durch den Admin, Teilnehmer, Fehler). Nur `POST /api/neu`.
- Wiederholen fehlgeschlagener Meldungen; eine verlorene Meldung bleibt verloren (nur Log).
- Der Link zum Event und die E-Mail-Adresse in der Nachricht (siehe Wortlaut).
- Auslieferung: Eintragen der echten Werte in die Einstellungsdatei der Instanz; das geschieht nach dem Einspielen, nicht im Repo.

## Implementation Details

1. **Einstellungen.** `PAULA_TELEGRAM_TOKEN` (Zugang des Bots), `PAULA_TELEGRAM_ZIEL` (Chat oder Gruppe, `chat_id`), `PAULA_TELEGRAM_THEMA` (optional, Nummer des Themas in der Gruppe, `message_thread_id`). Das Feld `telegram_adresse` hat die Vorgabe `https://api.telegram.org` und wird nicht aus der Umgebung gelesen; nur Tests setzen es auf den Fake-Server. Eine Eigenschaft `telegram_bereit` ist wahr, wenn Token und Ziel gesetzt sind.
2. **Nachricht.** `melden.nachricht` baut den Text aus dem Katalog in der Vorgabesprache der Instanz (`texte.VORGABE`). Der Zeitraum entsteht wie in `mail.link_mail`: ein Tag über `mail._datum`, sonst `mail.zeitraum` mit zwei Daten, formatiert in der Sprache der Nachricht. Die Sprache des Events steht ausgeschrieben im Text, als Name aus dem vorhandenen Katalog (`app.sprache.de` „Deutsch“, `app.sprache.en` „English“). Eingaben der Person (Titel, Name) gehen unverändert als Klartext hinein.
3. **Senden.** `melden.senden` macht per aiohttp einen POST auf `<telegram_adresse>/bot<token>/sendMessage` mit den Feldern `chat_id`, `text` und, nur wenn gesetzt, `message_thread_id`; kein `parse_mode`. Gesamtzeitlimit 10 Sekunden. Bei `telegram_bereit` falsch kehrt die Funktion sofort zurück, ohne Verbindung und ohne Logeintrag.
4. **Fehler.** `senden` fängt Netzfehler, Zeitüberschreitung und HTTP-Status ungleich 200 ab und schreibt eine Zeile in den Logger `paula.melden`: nur die Fehlerart (Klassenname) oder den Status, zum Beispiel „Telegram-Meldung fehlgeschlagen: TimeoutError“ oder „… HTTP 403“. Nie `str(e)`, nie `exception()`/Traceback, nie die URL, denn sie enthält das Token. Auch die Antwort von Telegram wird nicht geloggt.
5. **Einhängen.** In `event_neu` nach `bremsen["neu_gesamt"].zaehlen()` wird eine asyncio-Aufgabe gestartet, in `bremsen["unterwegs"]` festgehalten und mit `add_done_callback(discard)` freigegeben, wie bei `link_schicken`. Die Antwort 201 wartet nicht darauf. Der Name kommt aus `person_lesen(event["id"], event["ich"])`. Wirft das Bauen der Nachricht selbst, fängt die Aufgabe es ebenfalls ab (gleiche Logregel); die Antwort ist davon nie betroffen. Wo ein Fehler vor dem Anlegen auftritt (Bremse, ungültige Eingabe), wird die Zeile nicht erreicht: es gibt keine Meldung.
6. **Datenschutz.** Titel, Zeitraum, Name und Sprache gehen an Telegram. Die E-Mail-Adresse und der Link zum Event (`/e/<schluessel>`, gibt vollen Zugang) gehen nie hinein. `docs/betrieb.md` sagt das offen.

## Wortlaut der Nachricht

Zur Freigabe durch den Product Owner. Klartext, mehrere Zeilen. Beispiel mit erfundenen Angaben (Titel „Sommerfest am See“, Anlegerin „Mara“, 2. bis 4. Juli 2027).

Schlüssel `melden.neu_event`, Platzhalter `{titel}`, `{zeitraum}`, `{name}`, `{sprache}`.

Deutsch (Vorgabesprache der Instanz, hier wird gesendet):

```
Neues Event bei Paula plant: Sommerfest am See
Zeitraum: 2. Juli 2027 bis 4. Juli 2027
Angelegt von: Mara
Sprache des Events: Deutsch
```

Englisch (Katalog `texte_en`, wird gesendet, wenn die Instanz englisch eingestellt ist):

```
New event on Paula plant: Sommerfest am See
Dates: 2 Jul 2027 to 4 Jul 2027
Created by: Mara
Event language: Deutsch
```

Katalogtext DE: `"Neues Event bei Paula plant: {titel}\nZeitraum: {zeitraum}\nAngelegt von: {name}\nSprache des Events: {sprache}"`.
Katalogtext EN: `"New event on Paula plant: {titel}\nDates: {zeitraum}\nCreated by: {name}\nEvent language: {sprache}"`.

Eintägiges Event: der Zeitraum ist nur ein Datum („2. Juli 2027“). Die Monatsnamen kommen aus `mail.monate` (deutsch gekürzt, etwa „Juli“, „März“, „Sept.“), also kann ein Datum auch „2. Sept. 2027“ lauten.

## Test Plan

### Automated Tests (TDD RED)

Neue Datei `tests/test_melden.py`. Ein Fake-Telegram-Server (`aiohttp.test_utils.TestServer`) nimmt `POST /bot<token>/sendMessage` an und merkt sich Aufrufe; die Einstellungen der App zeigen mit `telegram_adresse` darauf. Es gibt keinen Aufruf an die echte Bot-API. Alle Werte (Token `123456:ERFUNDEN-token-abc`, Ziel `-1001234567890`, Thema `7`, Namen, Adressen `mara@beispiel.example`) sind erfunden.

- [ ] Test 1: GIVEN Token, Ziel und Thema sind gesetzt / WHEN `POST /api/neu` gelingt / THEN ruft der Fake-Server genau einmal `sendMessage` auf mit `chat_id`, `message_thread_id`, ohne `parse_mode` und mit dem Text aus `melden.nachricht`.
- [ ] Test 2: GIVEN ohne Thema / WHEN ein Event angelegt wird / THEN fehlt `message_thread_id` im Aufruf.
- [ ] Test 3: GIVEN Token oder Ziel fehlt (je ein Fall) / WHEN ein Event angelegt wird / THEN antwortet `/api/neu` mit 201 und der Fake-Server sieht keinen Aufruf.
- [ ] Test 4: GIVEN der Fake-Server antwortet nie (hängt länger als das Zeitlimit) / WHEN `POST /api/neu` / THEN kommt 201 sofort, die Aufgabe steht in `bremsen["unterwegs"]` und ist nach Ablauf des Zeitlimits ausgetragen.
- [ ] Test 5: GIVEN der Fake-Server antwortet 403, 500 oder ist nicht erreichbar / WHEN ein Event angelegt wird / THEN 201, und das Log enthält eine Zeile mit Fehlerart oder Status, aber keinen Traceback.
- [ ] Test 6: GIVEN die Fälle aus Test 5 / WHEN alle Logeinträge (`caplog`) samt Ausnahmetexten durchsucht werden / THEN steht das Token nirgends, auch nicht als Teil einer URL.
- [ ] Test 7: GIVEN die Anlegerin gibt eine E-Mail-Adresse an / WHEN die Meldung gesendet wird / THEN enthält der Text weder die Adresse noch `/e/` noch den Schlüssel des Events.
- [ ] Test 8: GIVEN die Bremse `neu_herkunft` ist erschöpft und danach ein ungültiger Aufruf (leerer Titel) / WHEN `POST /api/neu` mit 429 und 400 abgelehnt wird / THEN gibt es keinen Aufruf am Fake-Server.
- [ ] Test 9: GIVEN Vorgabesprache `de` und ein Event mit `sprache=en` / WHEN gemeldet wird / THEN ist der Text deutsch und nennt die Sprache des Events ausgeschrieben (z. B. „English“); für die englische Instanz entsteht der englische Text (direkt gegen `melden.nachricht`).
- [ ] Test 10: GIVEN `betrieb/einstellungen.beispiel` und `docs/betrieb.md` / WHEN geprüft / THEN stehen die drei Einstellungen in der Vorlage ohne Wert und in der Doku.

## Acceptance Criteria

- **AC-1:** Given Token und Ziel sind gesetzt / When `POST /api/neu` ein Event anlegt (201) / Then geht genau eine Nachricht per POST an `<Basis>/bot<Token>/sendMessage` mit `chat_id` gleich dem Ziel und dem Text aus dem Katalog.
- **AC-2:** Given `PAULA_TELEGRAM_THEMA` ist gesetzt / When gemeldet wird / Then enthält der Aufruf `message_thread_id` mit diesem Wert; ohne Thema fehlt das Feld, und in keinem Fall wird `parse_mode` mitgeschickt (Klartext).
- **AC-3:** Given Token oder Ziel fehlt oder ist leer / When ein Event angelegt wird / Then gibt es keinen ausgehenden Aufruf, keinen Fehler und keinen Logeintrag, und die Antwort ist unverändert 201.
- **AC-4:** Given Telegram antwortet nicht oder sehr langsam / When `POST /api/neu` aufgerufen wird / Then antwortet Paula mit 201, ohne auf Telegram zu warten; die Aufgabe ist in `bremsen["unterwegs"]` festgehalten und nach Ende (spätestens nach 10 Sekunden) wieder ausgetragen.
- **AC-5:** Given Netzfehler, Zeitüberschreitung oder HTTP-Status ungleich 200 / When die Meldung scheitert / Then entsteht nur eine Logzeile mit Fehlerart oder Status; das Event bleibt angelegt, die Antwort bleibt 201, es gibt keine Wiederholung.
- **AC-6:** Given das Senden scheitert in beliebiger Weise / When alle Logeinträge samt Ausnahmetexten und Tracebacks durchsucht werden / Then kommt das Token darin nicht vor, ebenso keine URL der Bot-API.
- **AC-7:** Given die Anlegerin hat eine E-Mail-Adresse angegeben / When die Nachricht gebaut wird / Then enthält sie Titel, Zeitraum (formatiert wie `mail._datum`), Namen und Sprache des Events, aber nie die E-Mail-Adresse und nie den Link oder Schlüssel des Events.
- **AC-8:** Given die Bremse oder die Prüfung lehnt das Anlegen ab (429 oder 400) / When `POST /api/neu` fehlschlägt / Then wird nichts gemeldet und nichts in `bremsen["unterwegs"]` eingetragen.
- **AC-9:** Given die Vorgabesprache der Instanz / When die Nachricht gebaut wird / Then stammen alle Wörter aus dem Textkatalog dieser Sprache (`melden.neu_event` in `texte_de.py` und `texte_en.py`, beide mit denselben Platzhaltern), nicht aus dem Code.
- **AC-10:** Given die Vorlage und die Doku / When sie geprüft werden / Then enthält `betrieb/einstellungen.beispiel` `PAULA_TELEGRAM_TOKEN=`, `PAULA_TELEGRAM_ZIEL=` und `PAULA_TELEGRAM_THEMA=` nur mit Platzhalter oder leer (kein echtes Token, keine echte Chat-Nummer), und `docs/betrieb.md` beschreibt alle drei sowie die Weitergabe des Namens.
- **AC-11:** Given die gesamte Testsuite / When sie läuft / Then ruft sie nie die echte Bot-API auf (Basis-Adresse zeigt in Tests auf den lokalen Fake-Server) und alle Bestandstests bleiben grün.
- **AC-12:** Given die Umsetzung / When sie geprüft wird / Then umfasst sie höchstens 5 App-Dateien und 250 Zeilen App-Code, ohne Schema-Stufe in `speicher.py` und ohne Einstellung `PAULA_MELDEN`.

## Definition of Done

- Alle AC-1 bis AC-12 durch Tests belegt; Tests zuerst rot, dann grün; gesamte Testsuite grün.
- Durchlauf belegt: Paula lokal gestartet, Event über `/neu` angelegt, Nachricht kommt beim lokalen Fake-Server an; ohne Einstellungen kein Aufruf.
- Kein Token, keine Chat-Nummer im Repo; Vorlage und `docs/betrieb.md` aktualisiert.
- Auf dem Server eingespielt (nach Sicherung) mit Zugang und Ziel in der Einstellungsdatei der Instanz; eine echte Testmeldung ist in der Gruppe angekommen.
- Issue #42 mit Ergebnis kommentiert und geschlossen; #50 bleibt offen.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Kleine, rückholbare Erweiterung nach dem vorhandenen Muster (Hintergrundaufgabe wie `link_schicken`, Einstellung aus der Umgebung). Die nicht rückholbare Schema-Änderung ist bewusst ausgeschlossen (Issue #50).

## Changelog

- 2026-12-09: Initial spec created
