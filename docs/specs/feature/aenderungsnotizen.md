---
entity_id: aenderungsnotizen
type: feature
created: 2026-12-06
updated: 2026-12-06
status: draft
workflow: aenderungsnotizen
version: "1.0"
tags: [pwa, versionshinweis, oberflaeche, service-worker, textkatalog]
---

# Änderungsnotizen im Versions-Hinweis (Issue #24)

## Approval

- [ ] Approved

## Purpose

Der Hinweis „Neue Version verfügbar: ‹Wort›“ sagt heute nur, dass es etwas Neues gibt, nicht was. Dieses Feature legt je Auslieferung eine kurze Notiz in einfacher Sprache in den Textkatalog (Deutsch und Englisch) und zeigt sie im Hinweis: ein Satz, darunter „Mehr erfahren“ klappt die Einzelheiten im Hinweis selbst auf. Wer mehrere Versionen verpasst hat, sieht sie zusammengefasst („3 Aktualisierungen auf einmal:“, höchstens vier Sätze, neueste zuerst). Gibt es keine Notiz, steht „Kleine Fehlerbehebungen und Verbesserungen.“. In den Einstellungen (#25) steht unter „Neue Version verfügbar: …“ derselbe Satz.

Der Product Owner hat die Gestaltung am 6.12.2026 freigegeben: Variante A (Einzelheiten klappen im Hinweis auf). Verworfen ist B (eigenes Blatt „Was ist neu“). Wortlaut und Entscheidung stehen als Kommentare „Entwurf“ und „Entwurf freigegeben“ in Issue #24; Bilder und Seite unter `docs/artifacts/aenderungsnotizen/`. Vorbild ist Kotoba (`client/changelog.json`, `whats-new.js`); Frieda und Gregor haben keine Änderungsnotizen zur App-Version.

## Source

- **File:** `paula/web/app.js`, `paula/web/app.css`, `paula/web/index.html`, `paula/web/sw.js`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** in `app.js` der Abschnitt „Neue Version“ (`neueVersionZeigen`, `versionVon`, `versionBlock`, `#neu`); neu `notizenDerWartenden(w)` und `notizenKurz(notizen)` (Namen als Vorschlag); in `sw.js` der `message`-Handler

Kontext und festgelegter technischer Ansatz: `docs/context/aenderungsnotizen.md`.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/web/app.js` Abschnitt „Neue Version“ | module | `helfer`, `wartet()`, `versionVon()`, `eingabeOffen()`, `spaeter`, `neueVersionZeigen()`, `versionBlock()`; werden erweitert, nicht ersetzt |
| `paula/web/sw.js` | module | Antwortet auf `{typ: 'version'}` (Wort, unverändert) und bekommt eine zweite Nachrichtenart `{typ: 'kennung'}`; der Vorrat `paula-<KENNUNG>` der wartenden Version enthält `/api/texte/de` und `/api/texte/en` (`DATEIEN`) |
| `paula/dienst.py` (`helfer_quelltext`, `STAND_DER_APP`, `app_texte`) | module | Bleibt unverändert: `app_texte` liefert alle `app.…`-Schlüssel, also auch die Notizen; die Prüfsumme `STAND_DER_APP` umfasst die Kataloge, eine neue Notiz ergibt von selbst eine neue Version |
| `paula/texte.py` (`fuer_app`, `KATALOGE`) | module | Tests ergänzen Notizen per `monkeypatch.setitem` in `KATALOGE` |
| `tests/test_oberflaeche.py` Abschnitt „Neue Version“ | tests | Fixtures `versionen` (Chromium und WebKit), `helfer_dienst`, `ausliefern`, Hilfen `FRAGE_HELFER`, `NACHSEHEN`, `warte_bis_wartet`, `versionsblock`, `axe`, `kein_seitliches_rollen` |
| `tests/test_auslieferung.py`, `tests/test_dienst.py` | tests | Katalogvergleich beider Sprachen; Helfer und Stand der App |
| Kotoba `client/src/whats-new.js`, `client/test/whats-new.test.js` | Vorlage | Auswahl „von < n ≤ bis“, Zusammenfassung, Testfälle; nur zum Nachlesen |
| Keine neuen Bibliotheken | – | – |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/web/app.js` | MODIFY | Notizen der wartenden Version lesen, Hinweis um Satz, Zusammenfassung und Aufklappen erweitern, Satz in den Einstellungen (ca. 85 Zeilen) |
| `paula/web/app.css` | MODIFY | Aufbau des Hinweises in Spalte, Einzelheiten rollbar, Höhenbegrenzung (ca. 16 Zeilen) |
| `paula/web/index.html` | MODIFY | `#neu` bekommt Titel, Satz, Kurzliste, Einzelheiten, Knopf „Mehr erfahren“ (ca. 6 Zeilen) |
| `paula/web/sw.js` | MODIFY | Eine Zeile: Antwort auf `{typ: 'kennung'}` |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Fünf neue Texte und die erste Notiz je Katalog (je ca. 14 Zeilen) |
| `tests/notizen_stand.json` | CREATE | Ordnet den Stand der App der höchsten Notiznummer zu |
| `tests/test_oberflaeche.py` | MODIFY | Tests zu den Kriterien unten (neuer Abschnitt, Erweiterung von `ausliefern`, neue Fixture `ohne_notizen`) |
| `tests/test_auslieferung.py`, `tests/test_dienst.py` | MODIFY | Katalog-, Wortlaut- und Stand-Tests |
| `docs/umsetzung.md`, `CLAUDE.md` | MODIFY | Neuer Abschnitt „Änderungsnotizen (Issue #24)“, Zeile in der Paketliste; eine Regel in `CLAUDE.md` (jede App-Änderung braucht eine Notiz) |
| `paula/dienst.py`, `docs/produkt.md` | unverändert | – |

Keine neue Bibliothek.

### Estimated Changes

- Files: 6 Quelldateien (die zwei Kataloge als Paar, `sw.js` mit einer Zeile), 2 Doku-Dateien, 3 Testdateien plus eine Datendatei. Das liegt über dem Richtwert von 4 bis 5 Dateien; jede der Dateien gehört zu demselben Hinweis (Gerüst, Gestaltung, Verhalten, Texte, Antwort des Helfers) und lässt sich nicht sinnvoll abtrennen.
- LoC: ca. +135/-10 App-Code (innerhalb des Limits von ±250), ca. +330 Tests
- Risiko: mittel (berührt den Weg der Versionsübernahme nur lesend; der Hinweis wird höher und kann am Handy Plus-Knopf und Plan überdecken, siehe AC-16)

### Nicht im Umfang

- „Das war neu“ nach dem Aktualisieren und ein Merker „zuletzt gezeigt“ auf dem Gerät (Kotobas Blatt nach stillem Update; vom Product Owner im Entwurf als „nicht geplant“ gezeigt).
- Ein eigenes Blatt „Was ist neu“ (Variante B, verworfen).
- Push-Mitteilung zu neuen Versionen.
- Notizen für Geräte, deren laufende App älter ist als diese Version: Sie kennen weder die Nachrichtenart `kennung` noch den neuen Hinweis und zeigen weiter „Neue Version verfügbar: ‹Wort›“ ohne Satz. Erst von dieser Version an gibt es Notizen (Grenze, nicht behebbar).
- `dienst.py`, der Aufbau des Versionsblocks der Einstellungen (nur eine Zeile `#versionSatz` kommt dazu) und das Aussehen von „Später“ und „Aktualisieren“.

## Implementation Details

### Reihenfolge

Texte und erste Notiz (beide Kataloge) → Tests (TDD RED) → `sw.js`, `index.html`, `app.js`, `app.css` → `tests/notizen_stand.json` (zuletzt, weil der Stand von allen App-Dateien abhängt; die Fehlermeldung des Stand-Tests nennt den einzutragenden Wert) → Doku → ganze Testreihe.

### Notizen im Textkatalog

Je Notiz `n` (laufende Nummer ab 1, in beiden Sprachen dieselben Nummern) die Schlüssel `app.notiz.<n>.satz` (ein Satz, einzeilig) und `app.notiz.<n>.punkt.<k>` (k = 1, 2, … lückenlos, mindestens einer). Notiztexte enthalten keine Platzhalter (`{`, `}`) und werden unverändert angezeigt. Eine Notiz gehört zu einer Auslieferung (nicht zu einem Issue), neueste Nummer zuerst angezeigt.

**Festlegung zur ersten Notiz:** Die zwei heute ausgelieferten Neuerungen (#22 Kalender-Arten, #25 Aktualisieren in den Einstellungen) und diese (#24) sind **eine** Notiz, `n = 1`, mit dem Satz zu #24 und drei Punkten (einer je Neuerung). Begründung: Geräte können erst ab dieser Version Notizen lesen; kein Gerät, das die Notiz sehen kann, hat die beiden vorigen Versionen ohne Hinweis übersprungen, drei Einzelnotizen ergäben sofort „3 Aktualisierungen auf einmal“ ohne Gewinn. Alternative: drei Notizen (n = 1 bis 3), verworfen, weil die laufende App vor dieser Version keine Nummer kennt und daher jedes Gerät mit einer älteren App ohnehin keine Notizen sieht.

### Welche Notizen angezeigt werden

„von“ ist die höchste Notiznummer im Katalog der **laufenden** App (ihre eigenen Texte `T`; gibt es keine, gilt 0), „bis“ die höchste im Katalog der **wartenden** Version. Angezeigt werden alle Notizen `n` mit `von < n ≤ bis`, neueste zuerst. Ein Merker auf dem Gerät ist nicht nötig (Abweichung vom Issue-Text „Merker zuletzt gezeigt“, bewusst: Ohne das Blatt „Das war neu“ nach dem Aktualisieren würde ein Merker nichts Zusätzliches entscheiden; die laufende App kennt ihren eigenen Stand).

Den Katalog der wartenden Version liest die App aus deren Vorrat, nicht über das Netz und nicht aus den eigenen Texten (der alte Helfer lieferte sonst die alten Notizen, Kotobas Befund):

1. Die App fragt den wartenden Helfer per `MessageChannel` mit `{typ: 'kennung'}` (Zeitgrenze 1 Sekunde wie bei `versionVon`); der neue `sw.js` antwortet mit `KENNUNG`.
2. `caches.has('paula-' + kennung)`; fehlt der Vorrat, gilt „keine Notizen“ (kein `caches.open`, damit kein leerer Vorrat entsteht).
3. Aus dem Vorrat `/api/texte/<Sprache>` lesen, in der Sprache, in der die App gerade ihre Texte geladen hat, und als JSON lesen.
4. Jeder Fehler (keine Antwort, kein Vorrat, Datei fehlt, kein JSON) ergibt eine leere Liste. Ein wartender Helfer vor dieser Version antwortet nicht auf `kennung` und fällt damit in diesen Fall.

Das Ergebnis wird an `w` gemerkt (`w.notizen ??=`), wie `w.version`. Nach dem Lesen prüft `neueVersionZeigen()` wie bisher erneut, ob noch dieselbe Version wartet und ob nichts Ungespeichertes offen ist.

**Abweichung vom Ansatz „Antwort um die Kennung erweitern“:** Die Antwort auf `{typ: 'version'}` bleibt das Wort als Zeichenkette; die Kennung kommt über die neue Nachrichtenart. Grund: Geräte mit der älteren App lesen die Antwort mit `String(m.data)`; eine erweiterte Antwort zeigte dort „[object Object]“ im Hinweis.

### Anzeige im Hinweis (`#neu`)

Aufbau (Elementnamen als Vorschlag): `#neuTitel` (Überschrift fett: „Neue Version verfügbar: ‹Wort›“, ohne Wort `app.neu.da_ohne`), `#neuSatz` (siehe Tabelle), `#neuKurz` (nur bei mehreren, nur zugeklappt sichtbar: Liste der Sätze und „und N weitere“), `#neuMehr` (Einzelheiten, nur aufgeklappt sichtbar), `#neuMehrKnopf` (`<button type="button">`, `aria-expanded`, `aria-controls="neuMehr"`), darunter eine Zeile mit „Später“ und „Aktualisieren“ (`#neuSpaeter`, `#neuLaden`, unverändert). Alle Notiztexte kommen über `textContent`, nie über `innerHTML`; `hidden` statt `style=`.

| Fall | `#neuSatz` | zugeklappt zusätzlich | aufgeklappt |
|---|---|---|---|
| keine neue Notiz, Fehler beim Lesen, alter Helfer | „Kleine Fehlerbehebungen und Verbesserungen.“ | kein Knopf „Mehr erfahren“ | – |
| genau eine Notiz | ihr Satz | Knopf „Mehr erfahren“ | unter dem Satz die Punkte als Liste, Knopf „Weniger“ |
| m ≥ 2 Notizen | „{m} Aktualisierungen auf einmal:“ | `#neuKurz`: die Sätze der neuesten höchstens vier Notizen als Liste, neueste zuerst; bei m > 4 darunter „und {m-4} weitere, unter „Mehr erfahren““; Knopf „Mehr erfahren“ | statt `#neuKurz`: je Notiz (alle m, neueste zuerst) ihr Satz in fett, darunter ihre Punkte als Liste; Knopf „Weniger“ |

Paulas Versionsname entsteht erst aus der fertigen Version, ältere Namen kennt die App nicht; deshalb steht über jeder Gruppe ihr Satz in fett statt eines Namens (technische Festlegung im Issue). Ein Satz steht nie doppelt: aufgeklappt ersetzt die Gruppenliste die Kurzliste. „und 1 weitere, …“ gilt auch für eine einzelne weitere Notiz, ohne eigene Einzahl.

**Regeln wie bisher:** Der Hinweis bleibt verborgen bei offenem Formular und angefangenem Schnellfeld und kommt danach wieder (`eingabeOffen()`); „Später“ verbirgt ihn bis zum nächsten Laden der Seite, gemerkt am Versionswort (`spaeter`).

**Aufklappzustand:** Er gehört zum Erscheinen des Hinweises. Beim Verbergen (offenes Formular, Schnellfeld, „Später“) und beim Neuladen ist der Hinweis wieder zugeklappt. Baut `neueVersionZeigen()` den sichtbaren Hinweis nur neu auf (etwa durch ein Ereignis im Schnellfeld, das nichts ändert), bleibt der Zustand. Der Fokus bleibt beim Aufklappen und Zuklappen auf dem Knopf.

### Einstellungen (#25)

Unter der Statuszeile `#versionStatus` steht eine neue Zeile `<p class="hint" id="versionSatz">`. Im Zustand „Version wartet“ enthält sie dasselbe wie `#neuSatz` (Satz, Zusammenfassungszeile oder Standardsatz); bei mehreren Notizen folgen darunter die höchstens vier Sätze als Liste, ohne „und N weitere“ und ohne „Mehr erfahren“ (die Einstellungen klappen nichts auf). In allen anderen Zuständen ist sie leer und verborgen. `#versionStatus` behält seinen Text („Neue Version verfügbar: ‹Wort›“); der Zustand wird weiterhin von `versionBlock()` gesetzt.

### Höhe und Gestaltung am Handy

`#neu` ist eine Spalte; seine Höhe ist auf `100dvh` abzüglich eines Platzes für die Kopfzeile (`header.top`) und den Abstand unten begrenzt (Vorschlag: `max-height: calc(100dvh - 190px)`). Nur `#neuMehr` rollt (`overflow-y: auto`, `tabindex="0"` gegen axe `scrollable-region-focusable`); Überschrift, Knopf „Weniger“ und „Später“/„Aktualisieren“ bleiben immer sichtbar und erreichbar. Der Hinweis überdeckt nie die Kopfzeile. Knöpfe mindestens 44 px hoch (Muster `.neu .btn`), „Mehr erfahren“ und „Weniger“ in der Akzentfarbe als Textknopf; nur vorhandene Farbvariablen, keine neue Farbe, kein `style=`.

### Texte

Neue Schlüssel (beide Kataloge, dieselben Schlüssel); die Anzeige liest sie mit `t('neu.…')`:

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.neu.mehr` | Mehr erfahren | More info |
| `app.neu.weniger` | Weniger | Less |
| `app.neu.mehrere` | {n} Aktualisierungen auf einmal: | {n} updates at once: |
| `app.neu.rest` | und {n} weitere, unter „Mehr erfahren“ | and {n} more, under “More info” |
| `app.neu.standard` | Kleine Fehlerbehebungen und Verbesserungen. | Small fixes and improvements. |
| `app.notiz.1.satz` | Der Hinweis auf eine neue Version sagt dir jetzt, was neu ist. | The new-version notice now tells you what's new. |
| `app.notiz.1.punkt.1` | Im Kalender wählst du selbst, welche Arten erscheinen: Unter „Kalender abonnieren“ steht je Art ein Haken. | In the calendar you choose which types appear: under “Subscribe to calendar” there is a checkbox for each type. |
| `app.notiz.1.punkt.2` | In den Einstellungen kannst du selbst nach einer neuen Version sehen: Tippe auf „Auf Neueres prüfen“. | In the settings you can look for a new version yourself: tap “Check for newer version”. |
| `app.notiz.1.punkt.3` | Dieser Hinweis zeigt dir, was neu ist, und klappt mit „Mehr erfahren“ auf. | This notice shows you what's new and opens up with “More info”. |

Mitbenutzt und unverändert: `app.neu.da`, `app.neu.da_ohne`, `app.neu.laden`, `app.neu.spaeter`, `app.version.…`. Die Beschriftung im Text von `app.neu.rest` ist dieselbe wie `app.neu.mehr` bzw. die Übersetzung (ein Test prüft das).

### Pflicht für künftige Änderungen: jede App-Version hat eine Notiz

`tests/notizen_stand.json` ist ein JSON-Objekt „Stand der App“ → „höchste Notiznummer“ in der Reihenfolge der Auslieferungen (liegt außerhalb der Prüfsumme, kein Kreis). Der Test `test_jede_app_version_hat_eine_notiz` verlangt: der letzte Schlüssel ist `STAND_DER_APP`; die Nummern steigen streng; die letzte Nummer ist die höchste Notiznummer im Katalog. Ändert jemand die App (Dateien in `paula/web/` oder die App-Texte), schlägt er fehl, mit der Meldung, welche Notiz zu schreiben und welcher Stand mit welcher Nummer einzutragen ist. Wer die App innerhalb derselben, noch nicht ausgelieferten Änderung mehrfach anfasst, ersetzt den letzten Schlüssel, statt einen neuen anzuhängen. Grenze: Der Test kann nicht wissen, was schon ausgeliefert ist; dass eine Auslieferung eine neue Nummer bekommt, steht deshalb zusätzlich in `CLAUDE.md` und `docs/umsetzung.md`.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-17, dort Abnahme von Hand) ist durch einen automatischen Test belegt
- [ ] Bei der nächsten Auslieferung nach dieser zeigt der Hinweis „Neue Version verfügbar“ auf Geräten mit dieser Version den Satz der neuen Notiz
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (die vorhandenen Tests des Abschnitts „Neue Version“ laufen unverändert grün, Regressionslauf grün)

## Test Plan

### Automated Tests (TDD RED)

Die Tests je Acceptance Criterion stehen bei den Kriterien unten. Übergreifend, im neuen Abschnitt „Änderungsnotizen im Hinweis (Issue #24)“ von `tests/test_oberflaeche.py`, mit der Fixture `versionen` (Chromium und WebKit), soweit nicht anders genannt:

- [ ] Test 1: GIVEN die laufende App kennt Notiz `h` (höchste echte) und ausgeliefert wird eine Version mit Notiz `h+1` (Katalog per `monkeypatch.setitem`) WHEN der Hinweis erscheint THEN zeigt er deren Satz aus dem Vorrat der wartenden Version, nicht aus den laufenden Texten.
- [ ] Test 2: GIVEN dieselbe Lage WHEN „Mehr erfahren“ getippt wird THEN klappen die Punkte im Hinweis auf, und „Weniger“ klappt sie zu.
- [ ] Test 3: GIVEN mehrere verpasste Notizen WHEN der Hinweis erscheint THEN steht dort die Zusammenfassung mit höchstens vier Sätzen, neueste zuerst.
- [ ] Test 4: GIVEN die wartende Version bringt keine neue Notiz WHEN der Hinweis erscheint THEN steht dort „Kleine Fehlerbehebungen und Verbesserungen.“ ohne „Mehr erfahren“.

Die Tests ergänzen `ausliefern(wort, fehlt=None, notizen=None, ohne_kennung=False)`: `notizen` ist ein Wörterbuch `{n: {"de": (satz, [punkte]), "en": (satz, [punkte])}}`, das per `monkeypatch.setitem(texte.KATALOGE[sprache], "app.notiz.<n>.satz", …)` in die Kataloge kommt, **bevor** die neue Version bereitgestellt wird; `ohne_kennung=True` entfernt aus der Kopie von `sw.js` die Zeile für `kennung` (alter wartender Helfer). Nummern der Test-Notizen sind relativ zur höchsten echten Nummer `h` (`h+1`, `h+2`, …), damit die Tests spätere echte Notizen überstehen. Die neue Fixture `ohne_notizen` löscht per `monkeypatch.delitem` alle `app.notiz.…`-Schlüssel aus beiden Katalogen und wird im Test **vor** `versionen` aufgeführt, damit die laufende App ohne Notizen startet.

## Acceptance Criteria

Alle Beispiele nutzen die erfundenen Daten des Beispiel-Events (Ida, Karl, „Weihnachtstage“) und erfundene Versionswörter („Lamm-Lampe“, „Lamm-Leiter“) und erfundene Testnotizen.

### A. Notizen, Texte und Stand

- **AC-01 (Katalog der Notizen):** GIVEN beide Kataloge WHEN sie verglichen werden THEN haben `texte_de.py` und `texte_en.py` genau dieselben Schlüssel; die Notiznummern laufen lückenlos ab 1; jede Notiz hat einen nicht leeren, einzeiligen `satz` (ohne Zeilenumbruch) und mindestens `punkt.1`, ihre Punkte laufen lückenlos; kein Notiztext enthält `{` oder `}`; Deutsch mit korrekten Umlauten. Test: `tests/test_auslieferung.py::test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig`.
- **AC-02 (Wortlaut):** GIVEN beide Kataloge WHEN die Texte gelesen werden THEN haben die fünf Schlüssel `app.neu.mehr`, `.weniger`, `.mehrere`, `.rest`, `.standard` und die Notiz 1 (`satz`, `punkt.1` bis `punkt.3`) den Wortlaut der Tabelle oben, `app.neu.rest` nennt die Beschriftung von `app.neu.mehr`, die mitbenutzten `app.neu.…` sind unverändert, und kein neuer sichtbarer Text steht im Code. Test: `tests/test_auslieferung.py::test_wortlaut_der_aenderungsnotizen`.
- **AC-03 (Jede App-Version hat eine Notiz):** GIVEN `tests/notizen_stand.json` WHEN der Stand geprüft wird THEN ist der letzte Schlüssel `STAND_DER_APP`, sind die Nummern streng steigend und ist die letzte Nummer die höchste Notiznummer im Katalog; die Prüfung (eine Funktion, die ein Wörterbuch, den Stand und die höchste Nummer bekommt) meldet für einen fehlenden Stand, eine nicht steigende Nummer und eine Nummer ungleich der höchsten je eine Meldung, die „Notiz“ und den einzutragenden Stand nennt. Test: `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz` und `tests/test_dienst.py::test_stand_pruefung_meldet_fehlende_notiz`.
- **AC-04 (Helfer nennt seine Kennung, Wort bleibt):** GIVEN die App läuft mit einem Helfer WHEN die Seite ihm `{typ: 'kennung'}` und `{typ: 'version'}` schickt THEN antwortet er auf `kennung` mit `STAND_DER_APP` und auf `version` weiter mit dem Versionswort als Zeichenkette (nicht als Objekt, damit ältere Apps den Hinweis richtig lesen). Test: `tests/test_oberflaeche.py::test_helfer_antwortet_mit_kennung_und_weiter_mit_dem_wort` (Chromium und WebKit).

### B. Anzeige im Hinweis

- **AC-05 (Eine neue Notiz):** GIVEN die laufende App kennt Notiz `h` und die Version „Lamm-Lampe“ mit der Test-Notiz `h+1` (Satz „Der Kalender zeigt jetzt die Feiertage.“ mit zwei Punkten) ist ausgeliefert WHEN der Hinweis erscheint THEN zeigt er „Neue Version verfügbar: Lamm-Lampe“, darunter genau den Satz der Notiz `h+1` (nicht den der Notiz `h`), den Knopf „Mehr erfahren“ mit `aria-expanded="false"`, keine Punkte, und die Knöpfe „Später“ und „Aktualisieren“; der Tipp auf „Aktualisieren“ lädt die neue Version wie bisher. Test: `tests/test_oberflaeche.py::test_hinweis_zeigt_den_satz_der_wartenden_version` (Chromium und WebKit).
- **AC-06 (Aufklappen und Zuklappen):** GIVEN der Hinweis aus AC-05 WHEN Ida „Mehr erfahren“ tippt THEN steht der Knopf auf `aria-expanded="true"` mit der Beschriftung „Weniger“, die zwei Punkte stehen als Listenpunkte unter dem Satz (der Satz bleibt, steht nicht doppelt), der Fokus bleibt auf dem Knopf; „Weniger“ stellt den Anfangszustand wieder her. Test: `tests/test_oberflaeche.py::test_mehr_erfahren_klappt_die_punkte_im_hinweis_auf_und_zu` (Chromium und WebKit).
- **AC-07 (Mehrere Notizen, bis zu vier):** GIVEN die laufende App kennt Notiz `h` und die wartende Version bringt die Notizen `h+1`, `h+2`, `h+3` mit je einem Satz und zwei Punkten WHEN der Hinweis erscheint THEN lautet die Zeile „3 Aktualisierungen auf einmal:“, darunter stehen die drei Sätze in der Reihenfolge `h+3`, `h+2`, `h+1`, keine Zeile „und … weitere“; aufgeklappt stehen statt der Satzliste drei Gruppen in derselben Reihenfolge, je mit dem Satz in fett (berechnete Schriftstärke mindestens 600) und seinen zwei Punkten darunter, die Zeile „3 Aktualisierungen auf einmal:“ bleibt, kein Satz steht doppelt. Test: `tests/test_oberflaeche.py::test_mehrere_notizen_werden_zusammengefasst_neueste_zuerst` (Chromium und WebKit).
- **AC-08 (Mehr als vier):** GIVEN die wartende Version bringt fünf neue Notizen (`h+1` bis `h+5`) WHEN der Hinweis erscheint THEN lautet die Zeile „5 Aktualisierungen auf einmal:“, es stehen genau vier Sätze da (`h+5` bis `h+2`) und darunter „und 1 weitere, unter „Mehr erfahren““; bei sechs neuen Notizen „6 Aktualisierungen auf einmal:“ und „und 2 weitere, unter „Mehr erfahren““; aufgeklappt stehen alle Gruppen und die Zeile „und … weitere“ ist weg. Test: `tests/test_oberflaeche.py::test_mehr_als_vier_notizen_zeigen_den_rest_unter_mehr_erfahren` (Chromium).
- **AC-09 (Ohne neue Notiz oder mit altem Helfer):** GIVEN (a) die wartende Version hat keine neuere Notiz als die laufende (so stellen es die vorhandenen Tests des Abschnitts „Neue Version“ bereit), oder (b) sie ist ein Helfer, der nicht auf `kennung` antwortet (`ausliefern(…, ohne_kennung=True)`, mit neuer Notiz im Katalog) WHEN der Hinweis erscheint THEN steht dort „Kleine Fehlerbehebungen und Verbesserungen.“ als Satz, es gibt keinen Knopf „Mehr erfahren“, die Knöpfe sind genau „Später“ und „Aktualisieren“, und die vorhandenen Tests des Abschnitts „Neue Version“ bleiben unverändert grün. Test: `tests/test_oberflaeche.py::test_hinweis_ohne_neue_notiz_oder_mit_altem_helfer_zeigt_den_standardsatz` (Chromium und WebKit) und die bestehenden Tests (`test_neue_version_wird_angekuendigt_und_erst_auf_tipp_uebernommen` u. a.).
- **AC-10 (Vorrat nicht lesbar):** GIVEN die wartende Version bringt eine neue Notiz, aber ihr Vorrat hat die Datei `/api/texte/de` nicht mehr (im Test per `caches.open(…).delete` entfernt) WHEN die Seite neu geladen wird und der Hinweis wieder erscheint THEN steht dort der Standardsatz ohne „Mehr erfahren“, es gibt keinen Skriptfehler, und „Aktualisieren“ lädt die neue Version trotzdem. Test: `tests/test_oberflaeche.py::test_hinweis_bei_unlesbarem_vorrat_zeigt_den_standardsatz` (Chromium und WebKit).
- **AC-11 (Laufende App ohne Notiznummer):** GIVEN die laufende App hat keine Notiz im Katalog (Fixture `ohne_notizen` vor `versionen`, „von“ gilt als 0) und die wartende Version bringt die Notizen 1 und 2 WHEN der Hinweis erscheint THEN zeigt er „2 Aktualisierungen auf einmal:“ mit den Sätzen der Notizen 2 und 1 (alle Notizen der wartenden Version nach der Regel für mehrere). Test: `tests/test_oberflaeche.py::test_laufende_app_ohne_notiznummer_zeigt_alle_notizen_der_wartenden` (Chromium).
- **AC-12 (Zurückhalten, Später, Aufklappzustand):** GIVEN der Hinweis aus AC-05 ist aufgeklappt WHEN (a) ein Ereignis im leeren Schnellfeld den Hinweis nur neu aufbaut, THEN bleibt er aufgeklappt; WHEN (b) „Später“ getippt wird, THEN ist er verborgen, und nach dem Neuladen der Seite erscheint er zugeklappt (`aria-expanded="false"`); WHEN (c) er aufgeklappt war, ein Eintrag geöffnet wird (Formular offen) und danach geschlossen wird, THEN ist er in der Zwischenzeit verborgen und danach zugeklappt wieder da; ebenso bei angefangenem Schnellfeld, das wieder geleert wird. Test: `tests/test_oberflaeche.py::test_aufklappzustand_gehoert_zum_erscheinen_des_hinweises` (Chromium und WebKit).

### C. Einstellungen, Sprache, Zugänglichkeit

- **AC-13 (Satz in den Einstellungen):** GIVEN eine Version mit Notiz `h+1` wartet (auch nach „Später“ auf dem Plan) WHEN Ida die Einstellungen öffnet THEN steht unter `#versionStatus` („Neue Version verfügbar: Lamm-Lampe“, unverändert) in `#versionSatz` derselbe Satz wie im Hinweis, ohne Knopf „Mehr erfahren“ und ohne Aufklappen; bei den Notizen aus AC-07 steht dort „3 Aktualisierungen auf einmal:“ mit den drei Sätzen; ohne neue Notiz steht dort der Standardsatz; in den Zuständen Ruhe und „Aktuell“ ist `#versionSatz` leer und nicht sichtbar. Test: `tests/test_oberflaeche.py::test_einstellungen_zeigen_den_satz_der_wartenden_version` (Chromium und WebKit).
- **AC-14 (Englisch):** GIVEN Idas Sprache ist Englisch (`planer.person_aendern(…, {"sprache": "en"})`, Neuladen) und die wartende Version bringt drei Notizen (mit englischen Sätzen) WHEN der Hinweis erscheint THEN lauten die Texte „3 updates at once:“, die englischen Sätze neueste zuerst, „More info“ und aufgeklappt „Less“; bei fünf neuen Notizen „and 1 more, under “More info””; ohne neue Notiz „Small fixes and improvements.“; die Notizen stammen aus dem englischen Katalog der wartenden Version. Test: `tests/test_oberflaeche.py::test_hinweis_zeigt_die_notizen_auf_englisch` (Chromium).
- **AC-15 (Zugänglich, hell und dunkel):** GIVEN der Hinweis zugeklappt (eine Notiz), aufgeklappt (mehrere Notizen) und die Einstellungen mit `#versionSatz`, je hell und dunkel (`emulate_media`), auf Handybreite WHEN geprüft THEN trägt der Knopf `aria-expanded` und `aria-controls` auf `#neuMehr`; „Mehr erfahren“ bzw. „Weniger“, „Später“ und „Aktualisieren“ sind mindestens 44 px hoch; axe meldet keinen Verstoß gegen `color-contrast` und, bei aufgeklapptem Hinweis, keinen gegen `scrollable-region-focusable` (Muster `axe(seite, …)`); die Seite rollt nicht seitlich (`kein_seitliches_rollen`); im HTML von `#neu` und `#dlg` steht kein `style="…"`. Test: `tests/test_oberflaeche.py::test_aenderungsnotizen_zugaenglich_hell_und_dunkel` (Chromium, Parameter hell und dunkel) und `tests/test_auslieferung.py` (bestehende Prüfung auf `style=`).
- **AC-16 (Höhe am Handy):** GIVEN der Hinweis aufgeklappt mit sechs Notizen WHEN er in 390 × 844 px und in 390 × 560 px (niedriges Fenster) angezeigt wird THEN liegt die Oberkante von `#neu` nicht über der Unterkante von `header.top`, die Unterkante nicht unter dem Fenster, `#neuMehr` rollt (`scrollHeight > clientHeight`) und lässt sich bis zum letzten Punkt rollen, und „Weniger“, „Später“ und „Aktualisieren“ sind sichtbar und anklickbar (ein Tipp auf „Weniger“ klappt den Hinweis zu). Test: `tests/test_oberflaeche.py::test_aufgeklappter_hinweis_ueberdeckt_die_kopfzeile_nie` (Chromium und WebKit).

### D. Dokumentation

- **AC-17 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` (neuer Abschnitt „Änderungsnotizen (Issue #24)“, Zeile in der Paketliste) und `CLAUDE.md` gelesen werden THEN stehen dort: Aufbau der Notizen im Katalog (`app.notiz.<n>.satz`, `.punkt.<k>`), die Regel „von < n ≤ bis“ ohne Merker (mit Begründung), das Lesen aus dem Vorrat der wartenden Version über die Nachrichtenart `kennung` (und warum die Antwort auf `version` unverändert bleibt), Anzeige und Aufklappzustand, Satz in den Einstellungen, die Grenze „nur ab dieser Version“ und die Pflicht, bei jeder Auslieferung eine neue Notiz zu schreiben und `tests/notizen_stand.json` zu ergänzen (in `CLAUDE.md` als Regel in einem Satz). Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Das Feature erweitert den Weg der Versionsübernahme aus #21 und #25 und führt keine neue Technik ein. Festgelegt in dieser Spec: Notizen im Textkatalog je Sprache statt einer eigenen `notizen.json` wie bei Kotoba (sichtbare Texte stehen nur im Katalog); „von“ und „bis“ aus den beiden Katalogen statt eines Merkers auf dem Gerät (einfacher, ohne Zustand; ein Merker wäre erst für ein Blatt „Das war neu“ nötig); die Kennung über eine eigene Nachrichtenart, damit ältere Apps die Antwort auf `version` weiter lesen; eine Notiz für diese Auslieferung statt dreier. Alternativen: Variante B (eigenes Blatt) und ein Merker mit „Das war neu“ nach dem Aktualisieren sind vom Product Owner verworfen bzw. als nicht geplant gezeigt; wegen der Entscheidung gegen den Merker weicht diese Spec vom Wortlaut des Issues („Merker zuletzt gezeigt“) ab.

## Changelog

- 2026-12-06: Initial spec created
