---
entity_id: aktualisieren-in-einstellungen
type: feature
created: 2026-12-06
updated: 2026-12-06
status: draft
workflow: aktualisieren-in-einstellungen
version: "1.0"
tags: [pwa, einstellungen, oberflaeche, service-worker]
---

# „Aktualisieren“ und „Auf Neueres prüfen“ in den Einstellungen (Issue #25)

## Approval

- [ ] Approved

## Purpose

Heute zeigt Paula eine neue Version nur als Hinweis auf dem Plan („Neue Version verfügbar“, „Später“, „Aktualisieren“) und sieht nur von selbst nach (beim Zurückkehren in die App, alle 30 Minuten, höchstens einmal je Minute). Wer „Später“ getippt hat, kommt bis zum nächsten Laden der Seite nicht mehr an die wartende Version, und wer wissen will, ob es etwas Neues gibt, kann nicht nachsehen lassen. Dieses Feature setzt unter die Versionszeile der Einstellungen einen Knopf „Auf Neueres prüfen“ mit Statuszeile; wartet eine Version (auch nach „Später“), steht dort „Aktualisieren“.

Der Product Owner hat die Gestaltung am 6.12.2026 freigegeben: Variante A (alles unten bei der Versionszeile). Verworfen ist B (wartende Version als Kasten ganz oben). Wortlaut und Entscheidung stehen als Kommentare „Entwurf“ und „Entwurf freigegeben“ in Issue #25; Bilder und Seite unter `docs/artifacts/aktualisieren-in-einstellungen/`. Die Prüfung ist eine Kopie von `swPruefen()` aus Frieda (`frieda-reist`, mit zweitem `update()` gegen Frieda #705); „wartet auch nach Später“ stammt von Kotoba.

## Source

- **File:** `paula/web/app.js`, `paula/web/app.css`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** in `app.js` `einstellungen()` (Versionszeile `#version`) und der Abschnitt „Neue Version“ (`helfer`, `wartet`, `neueVersionZeigen`, `versionVon`, `uebernehmen`, `helferAnmelden`); neu `helferPruefen()` und die Versionsblock-Funktion `versionBlock()`

Kontext und festgelegter technischer Ansatz: `docs/context/aktualisieren-in-einstellungen.md`.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/web/app.js` Abschnitt „Neue Version“ | module | `helfer` (Registrierung), `wartet()`, `versionVon()`, `uebernehmen()`, `helferAnmelden()`; werden wiederverwendet, nicht ersetzt |
| `paula/web/sw.js` | module | Antwortet auf `{typ: 'version'}` und `{typ: 'uebernehmen'}`; bleibt unverändert |
| `paula/dienst.py` (`app_helfer`, `STAND_DER_APP`, `VERSION`, `WEB`) | module | Liefert `sw.js` mit dem Stand der App; bleibt unverändert, Tests tauschen Stand und Dateien per `monkeypatch` aus (wie Abschnitt „Neue Version“) |
| `paula/texte_de.py`, `paula/texte_en.py` | module | Neue Schlüssel `app.version.…`; vorhandene `app.neu.da`, `app.neu.da_ohne`, `app.neu.laden` werden mitbenutzt |
| `tests/test_oberflaeche.py` Abschnitt „Neue Version“ | tests | Fixture `versionen` (Chromium und WebKit), `FRAGE_HELFER`, `NACHSEHEN`, `warte_bis_wartet`, `helfer_bereit`, `axe`, `kein_seitliches_rollen` |
| `tests/test_auslieferung.py` | tests | Katalogvergleich beider Sprachen, Prüfung auf `style=` |
| Frieda `engine/tests/pwa_browser.mjs` (ab Zeile 106) | Vorlage | Vier Fälle der Prüfung als Test-Vorlage, nur zum Nachlesen |
| Keine neuen Bibliotheken | – | – |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/web/app.js` | MODIFY | Versionsblock in `einstellungen()`, `helferPruefen()`, Nachziehen bei laufender Installation (ca. 55 Zeilen) |
| `paula/web/app.css` | MODIFY | Statuszeile und Knopf unter `.version` (ca. 6 Zeilen) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Sechs neue Schlüssel je Katalog (je ca. 6 Zeilen) |
| `tests/test_oberflaeche.py` | MODIFY | Tests zu den Kriterien unten (Abschnitt „Neue Version“) |
| `tests/test_auslieferung.py` | MODIFY | Katalogtest zu den neuen Schlüsseln |
| `docs/umsetzung.md` | MODIFY | Nachtrag im Abschnitt „Neue Version ankündigen (Issue #21)“ (ca. 8 Zeilen) |
| `docs/produkt.md` | MODIFY (nur falls nötig) | Nur wenn dort die Einstellungen aufgezählt sind; sonst unverändert |
| `paula/web/sw.js`, `paula/dienst.py` | unverändert | – |

Keine neue Datei, kein neues Paket.

### Estimated Changes

- Files: 4 Quelldateien (die zwei Textkataloge als Paar), 1 bis 2 Doku-Dateien, 2 Testdateien
- LoC: ca. +70/-3 App-Code (innerhalb des Limits von ±250), ca. +230 Tests
- Risiko: niedrig bis mittel (berührt den Weg der Versionsübernahme, nutzt aber nur Vorhandenes lesend plus `uebernehmen()`)

### Nicht im Umfang

- Änderungsnotizen zur neuen Version (Issue #24).
- Der Kasten ganz oben (Variante B, verworfen).
- Push-Mitteilung zu neuen Versionen.
- Der Hinweis auf dem Plan (`#neu`, „Später“, „Aktualisieren“) bleibt unverändert; „Später“ dort ändert nichts an den Einstellungen.
- `sw.js` und der Dienst bleiben unverändert (AC-15).

## Implementation Details

### Reihenfolge

Texte (beide Kataloge) → Tests (TDD RED, zuerst die vier Fälle aus Frieda, dann „wartet nach Später“) → `app.js` und `app.css` → Doku → ganze Testreihe.

### Aufbau des Versionsblocks

`einstellungen()` hängt unter `<p class="hint version" id="version">` einen Block `#versionBlock` an: eine Statuszeile `<p id="versionStatus" role="status">` und einen Knopf `<button class="btn" id="versionKnopf" type="button">`. Nur die Statuszeile wird ersetzt (Text), damit Fokus und Knopf stehen bleiben. Ohne Service Worker (`navigator.serviceWorker` fehlt) oder solange `helfer` noch nicht angemeldet ist, entsteht der Block nicht, es bleibt die Versionszeile wie heute. Kein `style=`, alle Texte über `t(...)`.

Zustände (eine Funktion `versionBlock()` setzt Statuszeile und Knopf aus dem Zustand):

| Zustand | Statuszeile | Knopf |
|---|---|---|
| Ruhe (nichts wartet) | leer | „Auf Neueres prüfen“, aktiv |
| Prüfung läuft | „Prüfe …“ | gesperrt |
| Fund wird geladen (`installing`) | „Neue Version wird geladen …“ | gesperrt |
| Nichts Neues | „Aktuell: Es gibt keine neuere Version.“ | „Auf Neueres prüfen“, aktiv |
| Version wartet (`wartet()`) | „Neue Version verfügbar: ‹Versionswort›“, ohne bekanntes Wort „Neue Version verfügbar“ | „Aktualisieren“, aktiv |
| Tipp auf „Aktualisieren“ | unverändert | gesperrt |
| Ohne Netz (`navigator.onLine === false`) | „Ohne Netz nicht prüfbar.“ | „Auf Neueres prüfen“, aktiv |
| Störung (`update()` wirft, nichts wartet) | „Gerade nicht prüfbar. Bitte später noch einmal.“ | „Auf Neueres prüfen“, aktiv |

Das Versionswort kommt wie beim Hinweis aus `versionVon(wartet())` (zwischengespeichert in `w.version`).

### Prüfung (Kopie von Friedas `swPruefen`)

`helferPruefen()`: Ohne Netz keine Anfrage, Meldung „Ohne Netz nicht prüfbar.“ Sonst `helfer.update()`; läuft schon eine Prüfung des Browsers, legt er den Klick mit ihr zusammen und sie kann `sw.js` vor dem neuen Stand gelesen haben (Frieda #705). Darum, wenn danach weder `installing` noch `waiting` vorhanden ist, genau eine zweite `update()`. Steht danach ein Helfer in `installing`, zeigt die Statuszeile „Neue Version wird geladen …“ und die Funktion wartet auf dessen `statechange` (bis zu 90 Sekunden). Am Ende gilt: wartet eine Version, Zustand „Version wartet“; sonst „Nichts Neues“. Wirft eine `update()` und es wartet nichts, gilt „Störung“. Die Drossel „höchstens einmal je Minute“ des selbsttätigen Nachsehens (`nachsehen`) gilt für den Knopf nicht; das selbsttätige Nachsehen läuft weiter nicht, solange eine Version wartet. Der Knopf „Aktualisieren“ ruft das vorhandene `uebernehmen()` und ist beim Tipp sofort gesperrt.

### Offene Einstellungen ziehen nach

Wird eine Version fertig installiert, während die Einstellungen offen sind (der vorhandene `statechange`-Handler in `helferAnmelden()`, auch wenn die Anmeldung erst nach dem Öffnen fertig wird), ruft dieser zusätzlich `versionBlock()` auf; das ist die einfachste Lösung (kein neuer Zeitgeber, kein neuer Ereignisweg). `versionBlock()` tut nichts, wenn die Einstellungen nicht offen sind (`offen?.art !== 'einstellungen'`), und überschreibt keine Prüfung, die gerade läuft. Der Hinweis `#neu` bleibt bei offenem Dialog wie bisher verborgen und kommt nach dem Schließen (vorhandene Regel).

### Texte

Neue Schlüssel (beide Kataloge, dieselben Schlüssel): `app.version.pruefen`, `app.version.pruefe`, `app.version.laedt`, `app.version.aktuell`, `app.version.offline`, `app.version.fehler`. Mitbenutzt: `app.neu.da`, `app.neu.da_ohne`, `app.neu.laden`.

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.version.pruefen` | Auf Neueres prüfen | Check for newer version |
| `app.version.pruefe` | Prüfe … | Checking … |
| `app.version.laedt` | Neue Version wird geladen … | Downloading the new version … |
| `app.version.aktuell` | Aktuell: Es gibt keine neuere Version. | Up to date: there is no newer version. |
| `app.version.offline` | Ohne Netz nicht prüfbar. | Can't check while offline. |
| `app.version.fehler` | Gerade nicht prüfbar. Bitte später noch einmal. | Can't check right now. Please try again later. |
| `app.neu.da` (vorhanden) | Neue Version verfügbar: {version} | New version available: {version} |
| `app.neu.da_ohne` (vorhanden) | Neue Version verfügbar | New version available |
| `app.neu.laden` (vorhanden) | Aktualisieren | Update |

### Gestaltung

`app.css` setzt Statuszeile und Knopf zentriert unter `.version` (`.version`: Schriftgröße .8125rem, zentriert); der Knopf hat mindestens 44 px Höhe (Muster `.neu .btn`), nutzt vorhandene Farbvariablen, keine neue Farbe. Erlaubt ist nur, was die strenge CSP zulässt (Klassen, kein `style=`).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-16, dort Abnahme von Hand) ist durch einen automatischen Test belegt
- [ ] Der Product Owner nach der Auslieferung die Einstellungen öffnet: unter der Versionszeile steht „Auf Neueres prüfen“, ein Tipp meldet „Aktuell: Es gibt keine neuere Version.“ oder bietet „Aktualisieren“ an
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Test Plan

### Automated Tests (TDD RED)

Die Tests je Acceptance Criterion stehen bei den Kriterien unten. Übergreifend, alle im Abschnitt „Neue Version“ von `tests/test_oberflaeche.py`, mit der Fixture `versionen` (Chromium und WebKit), soweit nicht anders genannt:

- [ ] Test 1: GIVEN `sw.js` wird um 3 Sekunden verzögert und ein Nachsehen des Browsers läuft WHEN eine neue Version bereitgestellt und der Knopf getippt wird THEN legt der Browser beide zusammen, die zweite Prüfung findet die neue Version, „Aktualisieren“ erscheint und der Tipp lädt sie (Friedas Fall 1, #705).
- [ ] Test 2: GIVEN keine neue Version WHEN der Knopf getippt wird THEN fragt die Seite `sw.js` genau zweimal an und meldet „Aktuell: Es gibt keine neuere Version.“ (Friedas Fall 2).
- [ ] Test 3: GIVEN kein Netz (nur Chromium) WHEN der Knopf getippt wird THEN keine Anfrage und „Ohne Netz nicht prüfbar.“ (Friedas Fall 3).
- [ ] Test 4: GIVEN die neue Version steht schon bei der ersten Prüfung bereit WHEN der Knopf getippt wird THEN erscheint „Aktualisieren“ nach nur einer Anfrage (Friedas Fall 4).
- [ ] Test 5: GIVEN eine Version wartet und „Später“ wurde getippt WHEN die Einstellungen geöffnet werden THEN bieten sie „Aktualisieren“ und der Tipp lädt die neue Version.

## Acceptance Criteria

Alle Beispiele nutzen die erfundenen Daten des Beispiel-Events (Ida, Karl, „Weihnachtstage“) und erfundene Versionswörter („Lamm-Lampe“, „Lamm-Leiter“).

### A. Aufbau und Zustände

- **AC-01 (Versionsblock und Ruhezustand):** GIVEN Ida öffnet die Einstellungen in einem Browser mit Service Worker WHEN die Seite steht und nichts wartet THEN steht unter der Versionszeile `#version` eine Statuszeile `#versionStatus` (leer) und der aktive Knopf „Auf Neueres prüfen“ (englisch „Check for newer version“). Test: `tests/test_oberflaeche.py::test_einstellungen_zeigen_den_knopf_auf_neueres_pruefen` (Chromium und WebKit).
- **AC-02 (Ohne Service Worker kein Block):** GIVEN ein Browser ohne `navigator.serviceWorker` WHEN Ida die Einstellungen öffnet THEN steht dort nur die Versionszeile wie bisher, weder Knopf noch Statuszeile, und es gibt keinen Skriptfehler. Test: `tests/test_oberflaeche.py::test_einstellungen_ohne_service_worker_ohne_block` (Chromium, Service Worker per Init-Skript entfernt).
- **AC-03 (Prüfung läuft, Knopf gesperrt):** GIVEN `sw.js` wird um 3 Sekunden verzögert WHEN Ida „Auf Neueres prüfen“ tippt THEN steht sofort „Prüfe …“ in der Statuszeile und der Knopf ist gesperrt (`disabled`), bis das Ergebnis da ist; danach ist er wieder aktiv. Test: `tests/test_oberflaeche.py::test_pruefen_sperrt_den_knopf_und_meldet_pruefe` (Chromium und WebKit).
- **AC-04 (Nichts Neues, genau zwei Anfragen):** GIVEN keine neue Version WHEN Ida einmal tippt THEN fragt die Seite `sw.js` genau zweimal an (die zweite Prüfung nach Frieda #705), danach ist kein Helfer `installing` oder `waiting`, die Statuszeile lautet „Aktuell: Es gibt keine neuere Version.“ und der Knopf heißt weiter „Auf Neueres prüfen“. Test: `tests/test_oberflaeche.py::test_pruefen_ohne_fund_fragt_zweimal_und_meldet_aktuell` (Chromium und WebKit; Friedas Fall 2).
- **AC-05 (Fund bei der ersten Prüfung):** GIVEN die neue Version „Lamm-Lampe“ ist ausgeliefert WHEN Ida tippt THEN erscheint nach höchstens 15 Sekunden „Neue Version verfügbar: Lamm-Lampe“ und der Knopf heißt „Aktualisieren“, und `sw.js` wurde genau einmal angefragt (keine zweite Prüfung, wenn schon etwas installiert wird); während des Ladens stand „Neue Version wird geladen …“ bei gesperrtem Knopf. Test: `tests/test_oberflaeche.py::test_pruefen_findet_neue_version_mit_einer_anfrage` (Chromium und WebKit; Friedas Fall 4).
- **AC-06 (Zusammengelegte Prüfung, #705):** GIVEN `sw.js` wird um 3 Sekunden verzögert und der Test löst selbst ein Nachsehen aus, wartet bis `sw.js` angefragt ist, stellt dann die neue Version bereit und nimmt die Verzögerung weg WHEN Ida danach den Knopf tippt THEN erscheint innerhalb von 30 Sekunden „Aktualisieren“ (die zweite Prüfung hat die neue Version gefunden, obwohl der Browser den Klick mit der laufenden Prüfung zusammengelegt hat), und der Tipp lädt die neue Version. Test: `tests/test_oberflaeche.py::test_zusammengelegte_pruefung_findet_die_neue_version` (Chromium und WebKit; Friedas Fall 1).
- **AC-07 (Bis 90 Sekunden warten):** GIVEN die Installation der neuen Version dauert länger als die Anfrage (Datei des Vorrats verzögert) WHEN Ida tippt THEN bleibt „Neue Version wird geladen …“ mit gesperrtem Knopf stehen, bis der Helfer fertig ist (nicht nur ein paar Sekunden), und endet dann in „Neue Version verfügbar: ‹Wort›“; der Test setzt dafür die Wartezeit der Seite nicht herab, die Verzögerung liegt bei 5 Sekunden. Test: `tests/test_oberflaeche.py::test_pruefen_wartet_auf_das_laden_der_neuen_version` (Chromium).
- **AC-08 (Ohne Netz):** GIVEN der Browser ist ohne Netz (`set_offline`) WHEN Ida tippt THEN gibt es keine Anfrage an `sw.js`, die Statuszeile lautet „Ohne Netz nicht prüfbar.“ und der Knopf ist wieder aktiv. Test: `tests/test_oberflaeche.py::test_pruefen_ohne_netz_meldet_ohne_netz_nicht_pruefbar` (nur Chromium; Friedas Fall 3).
- **AC-09 (Störung):** GIVEN der Dienst antwortet auf `sw.js` mit Fehler 500 (per `monkeypatch` auf die Auslieferung) und es wartet nichts WHEN Ida tippt THEN lautet die Statuszeile „Gerade nicht prüfbar. Bitte später noch einmal.“, der Knopf ist wieder aktiv und es gibt keinen Skriptfehler. Test: `tests/test_oberflaeche.py::test_pruefen_bei_stoerung_meldet_gerade_nicht_pruefbar` (Chromium).

### B. Wartende Version

- **AC-10 (Wartet nach „Später“):** GIVEN eine Version „Lamm-Lampe“ wartet, der Hinweis auf dem Plan erschien und Ida tippte „Später“ WHEN sie die Einstellungen öffnet THEN steht dort sofort „Neue Version verfügbar: Lamm-Lampe“ mit dem Knopf „Aktualisieren“ (ohne Prüfung), und der Tipp lädt die neue Version (neuer Helfer „Lamm-Lampe“ läuft, neue Dateien, nur noch deren Vorrat). Test: `tests/test_oberflaeche.py::test_wartende_version_nach_spaeter_in_den_einstellungen_aktualisieren` (Chromium und WebKit).
- **AC-11 (Knopf nach dem Tipp gesperrt):** GIVEN die Einstellungen bieten „Aktualisieren“ WHEN Ida tippt THEN ist der Knopf sofort gesperrt und `uebernehmen` wird genau einmal an den wartenden Helfer geschickt (auch bei einem zweiten schnellen Tipp). Test: `tests/test_oberflaeche.py::test_aktualisieren_in_den_einstellungen_sperrt_den_knopf` (Chromium und WebKit).
- **AC-12 (Offene Einstellungen ziehen nach):** GIVEN die Einstellungen sind offen und es wartet nichts WHEN währenddessen eine neue Version fertig installiert wird (Nachsehen von außen ausgelöst, ohne Tipp auf den Knopf) THEN wechseln Statuszeile und Knopf von selbst auf „Neue Version verfügbar: ‹Wort›“ und „Aktualisieren“; eine laufende eigene Prüfung wird dabei nicht überschrieben, und bei geschlossenen Einstellungen geschieht nichts. Test: `tests/test_oberflaeche.py::test_offene_einstellungen_ziehen_bei_neuer_version_nach` (Chromium und WebKit).
- **AC-13 (Plan-Hinweis unverändert):** GIVEN eine Version wartet WHEN der Hinweis auf dem Plan erscheint und Ida „Später“ tippt THEN ist sein Verhalten wie bisher (nur die vorhandenen Tests des Abschnitts „Neue Version“ gelten unverändert), und „Später“ ändert nichts an Statuszeile und Knopf der Einstellungen (AC-10). Test: `tests/test_oberflaeche.py::test_neue_version_wird_angekuendigt_und_erst_auf_tipp_uebernommen` (bestehend, unverändert grün) und AC-10.

### C. Zugänglichkeit und Texte

- **AC-14 (Zugänglich, ohne `style=`):** GIVEN die Einstellungen in den Zuständen Ruhe, „Aktuell“ und „Version wartet“ WHEN sie auf Handybreite in hellem und dunklem Aussehen geprüft werden THEN hat die Statuszeile `role="status"`, der Knopf ist mindestens 44 px hoch, axe meldet keinen Kontrastverstoß (vorhandenes Muster `axe(seite, "color-contrast")`), die Seite rollt nicht seitlich (`kein_seitliches_rollen`), und im erzeugten HTML und in `app.js` steht kein `style="…"`. Test: `tests/test_oberflaeche.py::test_versionsblock_zugaenglich_hell_und_dunkel` (Chromium), `tests/test_auslieferung.py` (bestehende Prüfung auf `style=`).
- **AC-15 (Textkatalog, App-Version unberührt):** GIVEN beide Kataloge WHEN sie verglichen werden THEN haben `texte_de.py` und `texte_en.py` genau dieselben Schlüssel, die sechs neuen Schlüssel `app.version.pruefen`, `.pruefe`, `.laedt`, `.aktuell`, `.offline`, `.fehler` haben den Wortlaut der Tabelle oben, die mitbenutzten `app.neu.…` sind unverändert, kein neuer sichtbarer Text steht im Code, Deutsch mit korrekten Umlauten; `sw.js` und `paula/dienst.py` sind unverändert, die App-Version ändert sich wie bisher nur durch die App-Dateien (geänderte `app.js`, `app.css` und Kataloge erzeugen von selbst eine neue Version). Test: `tests/test_auslieferung.py::test_texte_fuer_den_versionsblock_in_beiden_katalogen`.
- **AC-16 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` (Abschnitt „Neue Version ankündigen (Issue #21)“) gelesen wird THEN beschreibt sie den Versionsblock der Einstellungen (Zustände, Prüfung mit zweitem `update()` nach Frieda #705, Warten bis 90 Sekunden, Nachziehen offener Einstellungen, Hinweis auf dem Plan unverändert) und die neuen Tests; `docs/produkt.md` ist nachgezogen, falls dort die Einstellungen beschrieben sind. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Das Feature folgt dem bestehenden Weg der Versionsübernahme aus Issue #21 (Registrierung, `wartet()`, `uebernehmen()`) und führt keine neue Technik ein. Festgelegt in dieser Spec: Übernahme der Prüfung von Frieda samt zweitem `update()` (statt einer eigenen, weniger erprobten Lösung) und Nachziehen offener Einstellungen über den vorhandenen `statechange`-Handler (statt eines Zeitgebers oder eines neuen Ereignisweges). Alternative Variante B (Kasten oben) ist vom Product Owner verworfen.

## Changelog

- 2026-12-06: Initial spec created
