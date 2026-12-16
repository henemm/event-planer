---
entity_id: symbol-je-event
type: feature
created: 2026-12-16
updated: 2026-12-16
status: draft
workflow: symbol-je-event
version: "1.0"
tags: [pwa, symbol, emoji, event, tab, startbildschirm, konnektor, textkatalog]
---

# Eigenes Symbol je Event (Issue #60)

## Approval

- [ ] Approved

## Purpose

Alle Events zeigen heute im Browser-Tab, auf dem Startbildschirm und in der App dasselbe Paula-Symbol, auch wenn mehrere Events nebeneinander liegen (seit #59 mit eigenem Namen). Künftig kann jede Person im Event ein Emoji als Symbol des Events wählen: Es erscheint auf Paulas Grün im Browser-Tab, als Symbol auf dem Startbildschirm (iPhone, iPad, Android), in „Meine Events“ und in der Kopfzeile breiter Bildschirme. Ohne Wahl bleibt überall der Paula-Haken, bestehende Events ändern sich nicht.

Der Product Owner hat am 16.12.2026 entschieden: Aussehen A (Emoji auf Grün #1F6F5B, ohne Wahl der Paula-Haken; verworfen B Emoji auf hellem Grund, C Datum mit Farbe), alle Personen im Event dürfen das Symbol ändern (nicht nur der Anleger), Anzeige zusätzlich in „Meine Events“ und in der Kopfzeile auf breiten Bildschirmen, am Handy bleibt die Kopfzeile wie heute. Empfohlen war B, weil grüne Motive auf Grün im Tab schwach erkennbar sind; das nimmt der Product Owner bewusst in Kauf (siehe Bekannte Grenzen). Teil von Epic #57; baut auf dem Manifest je Event aus #59 auf.

## Source

- **File:** `paula/speicher.py`, `paula/dienst.py`, `paula/konnektor.py`, `paula/web/app.js`, `paula/web/index.html`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** in `speicher.py` `SCHEMA` (neue Stufe 7), `event_lesen`, `event_aendern`, neu `symbol_setzen` (Muster `schnell_art_setzen`, Zeile um 416); in `dienst.py` `app_seite`, `_manifest`, `_SYMBOLE`, `einstellung_setzen` (Zeile um 383); in `konnektor.py` `WERKZEUGE` (`mein_event_aendern`), `BETREIBER_WERKZEUGE` (`event_aendern`), `_mein_event_aendern`, `_event_aendern`, `_mein_event_text`; in `app.js` `eventMerken()`, `zeichnen()`, `eventTitel()` (Zeile um 1128); in `index.html` `<link rel="icon">` und `<link rel="apple-touch-icon">`

Kontext, Messung im iOS-Simulator und Analyse: `docs/context/symbol-je-event.md` (Bilder und Aufbau der Messung unter `docs/artifacts/symbol-je-event/`, Entwurf `docs/artifacts/symbol-je-event/entwurf.html`).

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/speicher.py` `SCHEMA`, `Planer.__init__` (Stufen über `PRAGMA user_version`) | module | Stufe 7 wird nur angehängt: `ALTER TABLE events ADD COLUMN emoji TEXT NOT NULL DEFAULT ''` |
| `paula/speicher.py` `schnell_art_setzen`, `_nur`, `_Schreiben` | module | Muster für `symbol_setzen`: erlaubte Angaben mit `_nur`, Schreiben in einer Transaktion, Stand steigt (andere Geräte ziehen nach) |
| `paula/regeln.py` `emoji_lesen` | module | Prüft „genau ein Emoji oder leer“, gleiche Form wie im Browser; unverändert |
| `paula/dienst.py` `app_seite`, `_manifest`, `_SYMBOLE`, `_SEITE_KOEPFE`, `einstellung_setzen` | module | Antwort auf `/e/<s>?symbol`, Manifest mit SVG-Symbolen, Weg zum Setzen |
| `paula/web/symbol.svg` (ausgeliefert als `/app/symbol.svg`) | asset | Paula-Haken; Vorlage für Form und Farbe (abgerundete grüne Fläche) und Inhalt der Antwort ohne Wahl |
| `paula/web/sw.js` | module | Unverändert: Adressen unter `/e/` mit Suchteil (`?symbol`, `?manifest`) gehen am Vorrat vorbei ins Netz (Zeile 74, `!adresse.search`); Mitteilungen behalten `/app/symbol-192.png` |
| `paula/web/app.js` `emojiWahl`, `emojiFeld` | module | Vorhandene Auswahl samt eigenem Emoji-Feld (bei Personen, Arten, Einträgen) wird für das Event wiederverwendet |
| `paula/web/app.js` `eventMerken()`, `gemerkteEvents()` (`paula.events`) | module | Gemerkte Events bekommen `emoji`; alte Einträge ohne Feld zeigen den Paula-Haken |
| `paula/web/app.css` (`.top .mark`, Regel bei `max-width:639px`) | module | Kopfzeile: Symbol nur dort sichtbar, wo heute `.top .mark` sichtbar ist (ab 640 Pixel) |
| `paula/konnektor.py` (`_TEXT`-Angabe `emoji`, `_mein_event_text`) | module | Angabe `emoji` ist im Katalog vorhanden; die Event-Auskunft nennt das Symbol |
| `tests/notizen_stand.json`, `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz` | tests | Jeder neue Stand der App braucht eine Notiz und einen Eintrag (Regel aus #24) |
| `docs/specs/feature/event-name-startbildschirm.md` (#59) | spec | Vorgänger: `id`, `scope`, Name im Manifest je Event bleiben |
| `docs/specs/feature/installieren-hinweis.md` (#26), `docs/specs/bugfix/sw-vorrat-nur-app.md` | spec | Verwandt; Vorrat und Adressen mit Zusatz |
| Keine neuen Bibliotheken | – | Der Dienst läuft nur mit `aiohttp` und `cryptography`; kein Bild in der Datenbank |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/speicher.py` | MODIFY | Stufe 7 (Spalte `emoji`); `event_lesen` liefert `emoji`; neu `symbol_setzen`; `event_aendern` nimmt `emoji` an (ca. +25 Zeilen) |
| `paula/dienst.py` | MODIFY | `app_seite`: `?symbol` je Event (Normal- und Maskenfassung); `_manifest`: SVG-Symbole bei Wahl; `einstellung_setzen`: `emoji` (ca. +40 Zeilen) |
| `paula/web/index.html` | MODIFY | `<link rel="icon" href="?symbol" type="image/svg+xml">` statt `/app/symbol.svg` (ca. +/-1 Zeile) |
| `paula/web/app.js` | MODIFY | Tab-Symbol und `apple-touch-icon` nachführen (Canvas, `data:`-PNG); Kopfzeile; `eventMerken`; Emoji-Feld im Fenster „Titel und Zeitraum“ (ca. +45 Zeilen) |
| `paula/web/app.css` | MODIFY | Kopfzeile: Emoji statt Haken, Größe (ca. +4 Zeilen); zählt zu den App-Dateien nur, wenn nötig |
| `paula/konnektor.py` | MODIFY | `emoji` bei `mein_event_aendern` und `event_aendern`; Prüfen vor Schreiben; Auskunft nennt das Symbol (ca. +20 Zeilen) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Drei neue Texte der App, Text der Auskunft, Hinweis zur Angabe `emoji`, Notiz 13 (je ca. 10 Zeilen) |
| `tests/notizen_stand.json` | MODIFY | Neuer Stand der App mit Notiznummer 13 (angehängt) |
| `tests/test_speicher.py`, `tests/test_dienst.py`, `tests/test_konnektor.py`, `tests/test_oberflaeche.py`, `tests/test_auslieferung.py` | MODIFY | Tests zu den Kriterien unten |
| `docs/umsetzung.md` | MODIFY | Abschnitt „Installierbar“ und Symbole: Ansatz, Messung, Grenzen |
| `paula/web/sw.js`, `paula/web/symbol.svg`, `paula/web/info.html`, `neu.html`, `link.html`, `betreiber.html`, `werkzeuge/symbole.py` | unverändert | Die Seiten ohne Event behalten das Paula-Symbol; die festen PNGs entstehen weiter aus `symbol.svg` |

Notizen sind nur an diesen Stellen registriert: in den beiden Katalogen (`app.notiz.<n>.satz` und `.punkt.<m>`) und in `tests/notizen_stand.json` (Abgleich mit `dienst.STAND_DER_APP`).

### Estimated Changes

- Files: 5 App-Dateien (`speicher.py`, `dienst.py`, `konnektor.py`, `app.js`, `index.html`) plus Textkataloge (Paar) und gegebenenfalls `app.css`; dazu Tests, `notizen_stand.json`, `docs/umsetzung.md`. Über dem Richtwert; die Dateien gehören zu derselben Änderung (Speicher, Dienst, Oberfläche, Konnektor).
- LoC: ca. 120 bis 160 Zeilen App-Code (Grenze +/-250), ca. +250 Tests
- Risiko: mittel (Datenbankstufe 7, vier Wege zum Symbol: Tab, iPhone, Android, Konnektor; Android ungemessen)

### Nicht im Umfang

- Das Symbol beim Anlegen eines Events wählen (nur nachträglich im Fenster „Titel und Zeitraum“, über den Konnektor und über die Schnittstelle).
- Symbole in Mitteilungen, Mails, Kalender, auf der Infoseite und den Seiten ohne Event.
- Schon abgelegte Symbole ändern (iOS ändert sie nicht).
- Eigene Bilder hochladen; ein Bild in der Datenbank; eine Bildbibliothek im Dienst.
- Messung auf Android (kein Emulator vorhanden).

## Implementation Details

### Reihenfolge

Texte und Notiz 13 (beide Kataloge) -> Tests (TDD RED) -> `speicher.py`, `dienst.py`, `index.html`, `app.js`/`app.css`, `konnektor.py` -> `tests/notizen_stand.json` (zuletzt, weil der Stand von allen App-Dateien abhängt; die Fehlermeldung des Stand-Tests nennt den einzutragenden Wert) -> Doku -> ganze Testreihe -> Nachweis im iOS-Simulator.

### Speicher (`speicher.py`)

- Stufe 7 nur anhängen: `ALTER TABLE events ADD COLUMN emoji TEXT NOT NULL DEFAULT ''`. Bestehende Events bekommen `''` (Paula-Haken); der Stand der Datenbank steigt auf `user_version` 7, ohne dass Daten verloren gehen.
- `event_lesen` liefert `emoji` (leer = ohne Wahl); damit enthalten `stand`, `meine_events` und `events` es ohne weitere Änderung.
- Neu `symbol_setzen(event_id, daten)` nach dem Muster von `schnell_art_setzen`: `_nur(daten, {"emoji"})`, Prüfung mit `regeln.emoji_lesen` (genau ein Emoji oder leer; sonst `Fehler("emoji")`), Schreiben in `_Schreiben`, sodass der Stand des Events steigt und andere Geräte beim nächsten Abgleich nachziehen. Es braucht keine Person und keine Anleger-Prüfung; wer im Event ist, darf es (die Prüfung der Zugehörigkeit liegt wie bei `schnell_art` im Dienst und im Konnektor).
- `event_aendern` (Betreiber) nimmt zusätzlich `emoji` an und prüft es ebenso; `event_aendern_durch` (Anleger, Titel/Zeitraum/E-Mail) bleibt ohne `emoji`: Das Symbol hat einen eigenen Weg.

### Dienst (`dienst.py`)

- `einstellung_setzen`: Enthält die Anfrage `emoji`, geht sie an `symbol_setzen`; wie bei `schnell_art` über `_nur`, sodass zusätzliche Angaben wie `titel`, `erster_tag` oder `schnell_art` mit der Meldung für eine unbekannte Angabe abgelehnt werden und nichts geändert wird. Wer Symbol und Titel ändern will, schickt zwei Anfragen (die App tut das, siehe unten). Reihenfolge der Zweige: `schnell_art`, dann `emoji`, sonst `event_aendern_durch`; die Anfrage mit `schnell_art` und `emoji` zugleich wird vom Zweig `schnell_art` über `_nur` abgelehnt.
- `app_seite` antwortet auf `/e/<s>?symbol` vor der Seite (wie `?manifest`) mit einem SVG: Ohne Wahl mit dem Inhalt von `symbol.svg`; mit Wahl dasselbe Format (abgerundete Fläche in #1F6F5B, wie `symbol.svg`) mit dem Emoji als zentrierter Text. Die Maskenfassung (`?symbol=maske`) ist randlos: Fläche über die ganze Fläche, Emoji im sicheren Bereich (innere 80 Prozent), für `purpose: maskable`. Kopfzeilen: `Content-Type: image/svg+xml`, `Cache-Control: no-cache`, `X-Content-Type-Options: nosniff`. Das Emoji wird in der Antwort als XML-Text maskiert (Zeichen wie `<`, `&` sind nach `regeln.emoji_lesen` ohnehin ausgeschlossen; trotzdem `html.escape`). Unbekannter Schlüssel: 404 ohne Bild (nicht die Seite `index.html`); unbekannter Wert von `?symbol` außer `maske`: wie ohne Wert.
- Der Link des Events bleibt geheim: Die Adresse des Bildes ist `/e/<s>?symbol`, also genau die Adresse des Events; Dritte erfahren nichts, was sie nicht schon haben.
- `_manifest`: Hat das Event ein Emoji, nennt `icons` zwei Einträge: `/e/<s>?symbol=…` mit `sizes: any`, `type: image/svg+xml`, `purpose: any` und die Maskenfassung mit `purpose: maskable`; die Adresse trägt einen Zusatz, der sich mit dem Emoji ändert (z. B. `&v=<Emoji als Hexwerte der Zeichen>`), damit Chromium bei einem Wechsel ein neues Bild holt. Ohne Wahl bleiben die heutigen drei PNGs aus `_SYMBOLE` unverändert.

### Oberfläche (`index.html`, `app.js`, `app.css`)

- `index.html`: `<link rel="icon" href="?symbol" type="image/svg+xml">`, relativ wie `?manifest` aus #59; `apple-touch-icon` bleibt als Vorlage auf `/app/symbol-apple-180.png`. `sw.js` fängt Adressen mit Suchteil unter `/e/` nicht ab (`!adresse.search`), das Tab-Symbol kommt daher immer aus dem Netz; `sw.js` bleibt unverändert.
- `zeichnen()`: Nur wenn sich `plan.event.emoji` gegenüber dem zuletzt gesetzten Wert geändert hat (auch beim ersten Zeichnen), wird gesetzt: das `href` von `link[rel=icon]` auf `?symbol&v=<Emoji>` (Zusatz ändert die Adresse); das `href` von `link[rel=apple-touch-icon]` auf ein `data:`-PNG, auf einem Canvas gezeichnet (180 x 180 Pixel, randlos, ganze Fläche #1F6F5B, Emoji zentriert; kein abgerundeter Rand, iOS rundet selbst), ohne Wahl zurück auf `/app/symbol-apple-180.png`. Gemessen auf iOS 27.2 (Fälle D, E, G): Ein erst von `app.js` gesetztes `apple-touch-icon`, auch als `data:`-Adresse, gewinnt gegen das Manifest.
- Die Kopfzeile zeigt das Emoji statt des Haken-Symbols, wo `.top .mark` heute sichtbar ist (ab 640 Pixel); am Handy (unter 640 Pixel) bleibt sie wie heute.
- `eventMerken()` schreibt `emoji` in den gemerkten Eintrag (`paula.events`); „Meine Events“ zeigt es vor dem Titel, bei Einträgen ohne Feld (alter Stand des Geräts) und bei leerem Emoji den Paula-Haken. Das Fenster „Event wechseln“ bleibt bis zur ersten Öffnung des Events auf dem Gerät auf dem alten Stand; beim Zeichnen eines Events wird sein Eintrag aktualisiert.
- Fenster „Titel und Zeitraum“ (`eventTitel`): Links vom Titel steht ein Emoji-Feld (wie im Eintragsfenster, Beschriftung „Symbol des Events“). Es öffnet die vorhandene Auswahl samt eigenem Emoji-Feld und dem Eintrag „Kein eigenes Symbol (Paula-Haken)“. Ein Tipp gilt sofort für alle (eigene Anfrage `PATCH` mit nur `emoji`), ohne „Speichern“; angefangene Eingaben bei Titel, Zeitraum und E-Mail bleiben stehen (kein Neuaufbau des Fensters, nur das Emoji-Feld wird aktualisiert). Wer das Event nicht angelegt hat, sieht Titel und Zeitraum weiter nur als Text (Hinweis `app.events.nur` bleibt richtig), das Emoji-Feld ist aber bedienbar. Das Feld hat eine Beschriftung für Vorlesehilfen (`app.events.symbol.vorlesen`).
- Wechsel und Zurücknehmen wirken ohne Neuladen; ein zweites Gerät sieht sie beim nächsten Abgleich (Stand steigt).

### Konnektor (`konnektor.py`)

- `mein_event_aendern` und der Betreiber-`event_aendern` bekommen die Angabe `emoji` (im Katalog vorhanden; der Text der Angabe nennt bisher Eintrag und Person und wird um „beim Event steht es als Symbol im Browser-Tab und auf dem Startbildschirm“ ergänzt).
- Bei `mein_event_aendern` darf `emoji` jede Person im Event setzen, auch wenn sie nicht Anleger ist. Titel, Zeitraum und E-Mail ändert weiter nur der Anleger. Werden Emoji und Titel zusammen geschickt und die Person darf den Titel nicht ändern, wird nichts geändert: Zuerst wird die Berechtigung geprüft (`_nur_anleger`), erst dann geschrieben, beides in einer Transaktion.
- Die Event-Auskunft (`_mein_event_text`) nennt das Symbol (neuer Text `aus.symbol`), wenn eines gewählt ist; ohne Wahl bleibt die Auskunft wie heute.

### Texte

Verbindlich nach Entscheidung des Product Owners. Neue Schlüssel (beide Kataloge), alle anderen Texte bleiben; der Hinweis `app.events.nur` gilt weiter.

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.events.symbol` | Symbol des Events | Event symbol |
| `app.events.symbol.keins` | Kein eigenes Symbol (Paula-Haken) | No symbol of its own (Paula check mark) |
| `app.events.symbol.vorlesen` | Symbol des Events wählen | Choose the event symbol |
| `aus.symbol` | Symbol: {emoji} | Symbol: {emoji} |
| `app.notiz.13.satz` | Jedes Event kann jetzt ein eigenes Symbol tragen. | Each event can now have its own symbol. |
| `app.notiz.13.punkt.1` | Alle im Event dürfen es wählen: unter „Titel und Zeitraum“, links vom Titel. | Everyone in the event can choose it: under “Title and period”, to the left of the title. |
| `app.notiz.13.punkt.2` | Es erscheint im Browser-Tab und auf dem Startbildschirm. Ein Symbol, das schon abgelegt ist, ändert sich nicht; lege das Event dafür neu ab. | It appears in the browser tab and on the home screen. An icon that has already been added does not change; add the event again for that. |

Die Notiz 13 gehört zu dieser Auslieferung (eine Notiz je Auslieferung, Regel aus #24). `tests/notizen_stand.json` bekommt einen neuen Schlüssel (der Stand der App nach dieser Änderung) mit dem Wert 13, angehängt; die früheren Einträge bleiben. Wird vor der Auslieferung eine andere Notiz 13 vergeben, rückt diese Notiz auf die nächste freie Nummer.

### Bekannte Grenzen

- Android ist nicht gemessen; belegt sind nur Dokumentation und der Änderungsverlauf von Chromium (SVG-Symbole im Manifest, Fehler behoben in chromium/src f9fe5dc98edd). Beim Bauen wird geprüft, dass Chromium keine Installationshindernisse wegen des Symbols meldet.
- Grüne Motive (Baum, Tannenbaum, Gras, Frosch) sind auf Paulas Grün im Tab schwach erkennbar. Das ist die bewusste Entscheidung des Product Owners für Aussehen A (empfohlen war B).
- Emojis sehen auf jedem System anders aus (Apple, Google, Microsoft); ein Emoji-Bild aus Apples Schrift liegt nicht im Repo, es wird auf dem Gerät gezeichnet.
- Safari am Mac tauscht das Tab-Symbol nach einem Wechsel womöglich erst beim nächsten Laden der Seite.
- Ohne Netz gibt es beim ersten Laden kein Tab-Symbol (`?symbol` kommt nicht aus dem Vorrat); das Symbol auf dem Startbildschirm und die Kopfzeile sind nicht betroffen.
- Schon auf dem Startbildschirm abgelegte Symbole ändern sich nicht mehr (iOS); sie zeigen weiter das, was beim Ablegen galt.
- Auf dem iPhone wird das Manifest nur beim Laden der Seite geholt; das `apple-touch-icon` führt `app.js` nach dem Laden nach (gemessen, gilt).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-19 und AC-20, dort Nachweis im Simulator bzw. Durchsicht der Doku) ist durch einen automatischen Test belegt
- [ ] Der Nachweis im iOS-Simulator mit Bild liegt unter `docs/artifacts/symbol-je-event/` (AC-19)
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (die vorhandenen Tests laufen grün, besonders Manifest je Event aus #59, „Ohne Netz, installierbar“, Schemastufen in `tests/test_speicher.py`)

## Test Plan

### Automated Tests (TDD RED)

Speicher in `tests/test_speicher.py`, Dienst in `tests/test_dienst.py`, Oberfläche im neuen Abschnitt „Symbol je Event (Issue #60)“ von `tests/test_oberflaeche.py`, Konnektor in `tests/test_konnektor.py`, Wortlaut in `tests/test_auslieferung.py`. Alle Beispiele nutzen erfundene Daten (Events „Weihnachtstage“ und „Gartenfest“, Ida, Karl) und Emojis wie 🎄 und 🌻.

- [ ] Test 1: GIVEN zwei Events mit 🎄 und 🌻 WHEN `/e/<s>?symbol` für beide abgerufen wird THEN liefert jedes ein SVG mit seinem Emoji, `no-cache`, `nosniff`.
- [ ] Test 2: GIVEN ein Event ohne Wahl WHEN `?symbol`, Manifest und Seite gelesen werden THEN gilt überall der Paula-Haken (Inhalt von `symbol.svg`, die drei PNGs, `apple-touch-icon` auf `/app/symbol-apple-180.png`).
- [ ] Test 3: GIVEN Karl hat das Event nicht angelegt WHEN er 🌻 setzt und danach den Titel zu ändern versucht THEN gilt das Symbol und der Titel bleibt.
- [ ] Test 4: GIVEN ein Event WHEN `emoji` „abc“ oder zwei Emojis geschickt wird THEN lehnt der Dienst ab und nichts ändert sich.
- [ ] Test 5: GIVEN eine geöffnete Seite mit 🎄 WHEN jemand 🌻 setzt und die Seite abgleicht THEN ändert sich die Adresse des Tab-Symbols ohne Neuladen; beim Zurücknehmen kehrt sie zum Paula-Haken zurück; ein zweites Gerät zieht beim Abgleich nach.
- [ ] Test 6: GIVEN ein Event mit 🎄 WHEN die Seite gezeichnet ist THEN ist `apple-touch-icon` ein `data:`-PNG von 180 x 180 Pixeln mit grüner Fläche und Emoji.
- [ ] Test 7: GIVEN ein Event mit Wahl WHEN das Manifest abgerufen wird THEN nennt es zwei SVG mit `any` und `maskable`, ohne die PNGs; und `?symbol=maske` ist randlos.
- [ ] Test 8: GIVEN eine breite und eine schmale Ansicht WHEN die App gezeichnet ist THEN zeigen „Meine Events“ und die breite Kopfzeile das Emoji, die schmale Kopfzeile wie heute.
- [ ] Test 9: GIVEN angefangene Eingaben im Fenster „Titel und Zeitraum“ WHEN ein Emoji getippt wird THEN bleiben die Eingaben stehen.
- [ ] Test 10: GIVEN Claude über den Konnektor WHEN `mein_event_aendern` und `event_aendern` mit `emoji` aufgerufen werden THEN steht es im Event, und die Auskunft nennt es.
- [ ] Test 11: GIVEN eine Datenbank der Stufe 6 mit Events WHEN sie geöffnet wird THEN steigt sie auf Stufe 7 und alle Events haben `emoji` `''`.

## Acceptance Criteria

### A. Speicher und Schnittstelle

- **AC-1 (Schema-Umstieg):** GIVEN eine bestehende Datenbank auf Stufe 6 mit Events, Personen und Einträgen WHEN der Dienst sie öffnet THEN steht `PRAGMA user_version` auf der neuen Stufe, `events.emoji` existiert mit `''` für alle bisherigen Events, und alle bisherigen Daten sind unverändert. Prüfung: `tests/test_speicher.py` (neuer Test, Datenbank der Stufe 6 aus der Schemafolge aufgebaut).
- **AC-2 (Ungültiges Emoji abgelehnt):** GIVEN ein Event WHEN `emoji` mit Text („abc“), zwei Emojis oder einer Zahl über die Schnittstelle, den Speicher oder den Konnektor gesetzt wird THEN lehnt der Dienst mit der Meldung zu `emoji` ab (gleiche Prüfung wie `regeln.emoji_lesen`), und Emoji und Stand des Events bleiben unverändert; ein leerer Wert nimmt die Wahl zurück. Prüfung: `tests/test_speicher.py`, `tests/test_dienst.py`.
- **AC-3 (Alle dürfen ändern, Titel bleibt gesperrt):** GIVEN Ida hat das Event angelegt und Karl nicht WHEN Karl `emoji` setzt THEN gilt es für alle im Event; WHEN Karl den Titel ändern will (`titel` allein, oder `emoji` und `titel` zugleich in einer Anfrage) THEN wird abgelehnt und weder Titel noch Emoji ändern sich; Titel, Zeitraum und E-Mail ändert weiter nur Ida. Prüfung: `tests/test_dienst.py` (Karl und Ida, beide Fälle).

### B. Tab, Startbildschirm, Manifest

- **AC-4 (Zwei Events, zwei Tab-Symbole):** GIVEN zwei Events „Weihnachtstage“ mit 🎄 und „Gartenfest“ mit 🌻 WHEN `/e/<s>?symbol` abgerufen wird THEN liefert jede Adresse ein SVG mit Emoji als Text auf der grünen Fläche #1F6F5B des jeweiligen Events (verschieden), `Content-Type` `image/svg+xml`, `Cache-Control: no-cache`, `X-Content-Type-Options: nosniff`; ein unbekannter Schlüssel liefert 404 ohne Bild; und der Tab trägt `link[rel=icon]` mit `href` auf `?symbol`. Prüfung: `tests/test_dienst.py` (SVG je Event, 404) und `tests/test_oberflaeche.py` (Seite).
- **AC-5 (Standard ohne Wahl):** GIVEN ein Event ohne Wahl (auch jedes bestehende) WHEN `?symbol`, `?symbol=maske`, `apple-touch-icon` und das Manifest gelesen werden THEN liefert `?symbol` den Inhalt von `symbol.svg`, `apple-touch-icon` zeigt `/app/symbol-apple-180.png`, und das Manifest nennt die heutigen drei PNGs aus `_SYMBOLE` unverändert (Name, `id`, `scope` wie in #59). Prüfung: `tests/test_dienst.py`, `tests/test_oberflaeche.py`.
- **AC-6 (Wechsel ohne Neuladen, auch auf dem zweiten Gerät):** GIVEN eine offene Seite des Events mit 🎄 und ein zweites Gerät mit derselben Seite WHEN jemand 🌻 wählt THEN ändern sich auf der ersten Seite sofort, auf dem zweiten beim nächsten Abgleich ohne Neuladen die Adresse des Tab-Symbols (neuer Zusatz in `href`, sodass kein Zwischenspeicher das alte Bild hält) und das `apple-touch-icon`; WHEN die Wahl zurückgenommen wird THEN zeigen beide wieder `?symbol` ohne Emoji-Zusatz bzw. `/app/symbol-apple-180.png`; solange sich das Emoji nicht ändert, werden beide Adressen nicht neu gesetzt. Prüfung: `tests/test_oberflaeche.py` (zwei Seiten im selben Browser-Kontext).
- **AC-7 (apple-touch-icon als 180er PNG):** GIVEN ein Event mit 🎄 WHEN die Seite gezeichnet ist THEN ist `apple-touch-icon` ein `data:image/png`, das sich zu einem Bild von genau 180 x 180 Pixeln dekodieren lässt, dessen Ecken und Randpixel grün (#1F6F5B) sind (randlos, nicht abgerundet) und dessen Mitte nicht grün ist (Emoji gezeichnet). Prüfung: `tests/test_oberflaeche.py` (Bild im Browser dekodiert, Pixel gelesen).
- **AC-8 (Manifest mit SVG und Maskenfassung):** GIVEN ein Event mit 🎄 WHEN das Manifest abgerufen wird THEN nennt `icons` genau zwei Einträge, beide `type` `image/svg+xml` und `sizes` `any`, einer mit `purpose` `any`, einer mit `purpose` `maskable`, deren `src` auf `/e/<s>?symbol…` zeigen, einen Zusatz tragen, der sich mit dem Emoji ändert, und deren Adresse ein SVG liefert (die Maskenfassung randlos über die ganze Fläche, Emoji innerhalb des sicheren Bereichs); `id`, `scope`, `start_url`, Name und `short_name` bleiben wie in #59; und Chromium meldet für diese Seite keine Installationshindernisse wegen des Symbols (Installierbarkeitsprüfung über das Chrome-DevTools-Protokoll, `Page.getInstallabilityErrors`, ohne Fehler zu Symbolen). Prüfung: `tests/test_dienst.py` (Manifest) und `tests/test_oberflaeche.py` (Installierbarkeit in Chromium; Android selbst nicht gemessen).

### C. In der App

- **AC-9 (Meine Events und Kopfzeile):** GIVEN zwei Events mit 🎄 und ohne Wahl WHEN die App auf einem breiten Bildschirm (ab 640 Pixel) gezeichnet ist THEN zeigt die Kopfzeile dort, wo `.top .mark` heute sichtbar ist, das Emoji (ohne Wahl den Paula-Haken), und „Meine Events“ zeigt vor jedem Titel das Emoji bzw. den Haken, auch für ein gemerktes Event ohne Feld `emoji` im alten Stand von `paula.events`; WHEN die App auf einem Handy (unter 640 Pixel) gezeichnet ist THEN ist die Kopfzeile wie heute (keine Marke sichtbar). Prüfung: `tests/test_oberflaeche.py` (Muster `buehne`, `HANDY`).
- **AC-10 (Wahl im Fenster „Titel und Zeitraum“):** GIVEN Karl hat das Event nicht angelegt WHEN er „Titel und Zeitraum“ öffnet THEN sieht er Titel und Zeitraum nur als Text mit dem Hinweis `app.events.nur`, das Emoji-Feld links vom Titel (Beschriftung „Symbol des Events“ für Vorlesehilfen) ist bedienbar, öffnet die vorhandene Auswahl samt eigenem Emoji-Feld und dem Eintrag „Kein eigenes Symbol (Paula-Haken)“, und ein Tipp gilt sofort für alle; bei Ida (Anlegerin) ist das Feld ebenso da. Prüfung: `tests/test_oberflaeche.py` (Karl und Ida).
- **AC-11 (Angefangene Eingaben bleiben):** GIVEN Ida hat im Fenster „Titel und Zeitraum“ einen anderen Titel und einen anderen letzten Tag eingetippt, noch nicht gespeichert WHEN sie ein Emoji wählt THEN gilt das Emoji sofort, und Titel und Zeitraum im Formular stehen unverändert mit den eingetippten Werten da (das Fenster wird nicht neu aufgebaut). Prüfung: `tests/test_oberflaeche.py`.

### D. Konnektor

- **AC-12 (Konnektor: lesen):** GIVEN ein Event mit 🎄 WHEN Claude `meine_events`, `events_lesen` (Betreiber) oder die Auskunft nach einer Änderung liest THEN nennt die Auskunft das Symbol (`aus.symbol`); ohne Wahl nennt sie keines und ist wie heute. Prüfung: `tests/test_konnektor.py`.
- **AC-13 (Konnektor: setzen):** GIVEN Karl (nicht Anleger) WHEN er über `mein_event_aendern` `emoji` setzt THEN gilt es; WHEN er `emoji` und `titel` zugleich schickt THEN wird nichts geändert (weder Emoji noch Titel; erst prüfen, dann schreiben, eine Transaktion) und die Meldung `nur_anleger` kommt; WHEN der Betreiber über `event_aendern` `emoji` setzt (auch mit Titel) THEN gilt es; ein ungültiges Emoji lehnt der Konnektor mit der Meldung zu `emoji` ab. Prüfung: `tests/test_konnektor.py`.

### E. Texte, Notiz und Stand

- **AC-14 (Deutsch und Englisch):** GIVEN beide Kataloge WHEN die Texte gelesen werden THEN haben `texte_de.py` und `texte_en.py` dieselben Schlüssel, die vier neuen Texte der Tabelle („Symbol des Events“, „Kein eigenes Symbol (Paula-Haken)“, Beschriftung für Vorlesehilfen, Auskunft) haben in beiden Sprachen genau den dortigen Wortlaut, und die App zeigt in der Sprache der Person die richtigen Texte im Fenster. Prüfung: `tests/test_auslieferung.py` (Wortlaut, Schlüsselvergleich) und `tests/test_oberflaeche.py` (Englisch).
- **AC-15 (Notiz 13):** GIVEN die Kataloge WHEN geprüft THEN hat Notiz 13 in beiden Sprachen den Wortlaut der Tabelle (ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), und die Notiznummern laufen lückenlos 1 bis 13. Prüfung: Wortlaut-Test in `tests/test_auslieferung.py` und `test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig`.
- **AC-16 (Stand):** GIVEN `tests/notizen_stand.json` WHEN der Stand geprüft wird THEN ist der letzte Schlüssel `STAND_DER_APP` mit dem Wert 13 und der Stand von Notiz 12 steht unverändert davor. Prüfung: `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.
- **AC-17 (Notiz erscheint):** GIVEN eine Person, die die App mit Stand 12 kennt WHEN die neue Version geladen ist THEN zeigt der Hinweis „Neue Version“ die Notiz 13 mit Satz und beiden Punkten in der Sprache der Person. Prüfung: `tests/test_oberflaeche.py` (Muster Abschnitt „Neue Version“).

### F. Unverändertes

- **AC-18 (Nichts anderes ändert sich):** GIVEN `sw.js`, die Seiten ohne Event und Mitteilungen WHEN die Auslieferung geprüft wird THEN ist `sw.js` unverändert bis auf den Stand, `info.html`, `neu.html`, `link.html` und `betreiber.html` tragen weiter `/app/symbol.svg` und `/app/symbol-apple-180.png`, Mitteilungen zeigen `/app/symbol-192.png`, und eine Adresse `/e/<s>?symbol` wird vom Service Worker nicht aus dem Vorrat bedient (geht ins Netz, auch bei geändertem Emoji). Prüfung: `tests/test_auslieferung.py`, `tests/test_oberflaeche.py` (Adresse mit Suchteil am Vorrat vorbei).

### G. Nachweis und Doku

- **AC-19 (Nachweis im iOS-Simulator):** GIVEN zwei erfundene Events auf einem Simulator-iPhone, eines mit 🎄 gewählt, eines ohne Wahl WHEN beide über „Zum Home-Bildschirm“ abgelegt werden THEN zeigt der Vorschlag von iOS das gewählte Symbol bzw. beim zweiten den Paula-Haken, zwei verschiedene Symbole liegen nebeneinander, und jedes öffnet sein Event; zusätzlich ein Bild des Tab-Symbols in Safari mit zwei Events. Ein Bild je Schritt liegt unter `docs/artifacts/symbol-je-event/`. Prüfung: Claude spielt den Ablauf im Simulator mit dem auszuliefernden Stand durch und legt die Bilder ab (kein Test in der Testreihe, keine Aktion auf echten Geräten).
- **AC-20 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` gelesen wird THEN steht dort: Emoji je Event in `events.emoji` (kein Bild gespeichert), vier Wege (Tab per `?symbol`, iPhone per `data:`-PNG aus `app.js`, Android per SVG im Manifest mit `maskable`, Konnektor), Aussehen A mit der Begründung des Product Owners, wer ändern darf, die Messung (`apple-touch-icon` gewinnt gegen das Manifest, auch nachträglich gesetzt oder als `data:`-Adresse) und die bekannten Grenzen. Prüfung: Durchsicht durch Claude vor der Auslieferung.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung nutzt vorhandene Technik (Manifest je Event aus #59, `regeln.emoji_lesen`, Muster `schnell_art_setzen`) und führt keine neue Abhängigkeit ein. Festgelegt in dieser Spec: gespeichert wird nur das Emoji, kein Bild; das Bild entsteht im Dienst als SVG (Tab, Android) und im Browser als `data:`-PNG (iPhone), weil der Dienst ohne Bildbibliothek läuft. Verworfen: PNG im Dienst erzeugen (Bildbibliothek und Emoji-Schrift), PNG im Browser zeichnen und hochladen (Bilder in der Datenbank, bei Wahl über den Konnektor fehlt das Bild), vorab erzeugte PNGs im Repo (nur die Emojis der Liste; Apples Schrift scheidet aus), Aussehen B und C (Entscheidung des Product Owners für A).

## Changelog

- 2026-12-16: Initial spec created
