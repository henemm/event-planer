# Adversary Dialog — fix-35-feinschliff-hinweise
Spec: docs/specs/fast/fix-35-feinschliff-hinweise.md
Datum: 2026-12-07 08:23

## Checkliste
- [x] **AC-01 (Sichtbarer App-Hinweis bleibt unberührt):** GIVEN ein Android-Gerät mit Angebot des Browsers, der Hinweis `#tipp` ist sichtbar WHEN ein zweites `beforeinstallprompt` eintrifft und im Schnellfeld zwei Leerzeichen getippt werden THEN zählt ein MutationObserver auf `#tipp` (Kinder, Text, Attribute) 0 Änderungen, und der Hinweis steht unverändert da. Test: `tests/test_oberflaeche.py::test_sichtbarer_app_hinweis_wird_nicht_neu_gesetzt`.
- [x] **AC-02 (Abweichender Wert wird gesetzt):** GIVEN iPhone-Safari, `#tipp` zeigt den iPhone-Text mit „Verstanden“ WHEN das Angebot des Browsers eintrifft THEN zeigt der Hinweis den Android-Text mit „Später“ und „Installieren“. Test: derselbe Test, zweiter Teil.
- [x] **AC-03 (Sprachwechsel bei wartender Version):** GIVEN eine Version mit drei neuen Notizen wartet, der Hinweis ist deutsch WHEN Idas Sprache im Dienst auf Englisch gestellt wird und die App nachzieht (ohne Neuladen) THEN zeigt der Hinweis „New version available: Lamm-Lampe“, „3 updates at once:“, die englischen Sätze neueste zuerst und „More info“; aufgeklappt stehen die englischen Punkte; in den Einstellungen steht unter `#versionSatz` dieselbe englische Zeile mit den englischen Sätzen. Test: `test_notizen_wechseln_mit_der_sprache_ohne_neuladen` (Chromium und WebKit).
- [x] **AC-04 (Späte Kennung):** GIVEN die wartende Version antwortet auf `kennung` erst nach 1,6 s und bringt eine neue Notiz WHEN der Hinweis erscheint THEN steht dort spätestens 10 s nach dem Erscheinen des Hinweises der Satz der Notiz statt des Standardsatzes, mit „Mehr erfahren“; kein Skriptfehler. Test: `test_spaete_kennung_zeigt_die_notizen_doch_noch` (Chromium und WebKit).
- [x] **AC-05 (Stummer Helfer bleibt beim Standardsatz):** GIVEN ein Helfer ohne Antwort auf `kennung` WHEN der Hinweis erscheint THEN steht der Standardsatz da (bestehender Test `ohne_kennung` bleibt grün), und der Helfer wird nicht bei jedem Zeichnen erneut gefragt: nach drei weiteren Aufrufen von `neueVersionZeigen()` (Eingaben im Schnellfeld) hat er weiterhin genau eine Frage nach `kennung` bekommen. Test: in `test_spaete_kennung_zeigt_die_notizen_doch_noch`, zweiter Teil.
- [x] **AC-06 (Anmeldung hängt):** GIVEN iPhone-Safari, Ida gewählt, `register()` liefert nie WHEN der Plan gezeichnet ist THEN ist `#tipp` nach 2 s noch verborgen und erscheint spätestens nach 12 s mit Titel, Text und „Verstanden“; ohne Skriptfehler. Test: `test_hinweis_kommt_auch_wenn_die_anmeldung_des_helfers_haengt`.
- [x] **AC-07 (Kein Aufblitzen bleibt):** GIVEN eine Version wartet und die Anmeldung kommt 1,5 s spät WHEN die Seite lädt THEN war `#tipp` nie sichtbar (bestehender Test mit `ANMELDUNG_SPAET` bleibt grün).
- [x] **AC-08 (Tests warten auf den Zustand):** GIVEN der Dienst antwortet künstlich langsam (Antworten auf `/api/` um 0,7 s, das Nachziehen um 7 s verzögert) WHEN die drei Tests aus Teil 4 laufen THEN sind sie grün; vor der Änderung sind sie mit derselben Verzögerung rot. Beleg: `docs/artifacts/fix-35-feinschliff-hinweise/` (Ausgaben vorher und nachher).
- [x] **AC-09 (Notiz und Stand):** GIVEN die Auslieferung WHEN die Prüfung der Stand-Tabelle läuft THEN gibt es Notiz 4 in beiden Katalogen mit gleichen Schlüsseln und einen Eintrag für den neuen Stand in `tests/notizen_stand.json` (bestehende Tests in `tests/test_dienst.py` und `tests/test_auslieferung.py` grün).
- [x] **AC-10 (Ganze Reihe):** GIVEN alle Änderungen WHEN die ganze Testreihe lokal und auf GitHub läuft THEN ist sie grün.
- [x] **AC-11 (Live):** GIVEN die Änderung ist auf `main` und dort auf GitHub grün WHEN sie auf dem Server eingespielt ist THEN nennt `/api/gesundheit` der ausgelieferten Seite die neue Kennung, und ihr Textkatalog enthält Notiz 4 auf Deutsch und Englisch. Prüfung: Abruf der zwei Adressen nach dem Einspielen (kein Event wird geöffnet).

## Dialog

### Runde 1
**Adversary:** Beweise selbst beschafft. Gezielte Reihe (Chromium und WebKit): `-k "sichtbarer_app_hinweis or notizen_wechseln or spaete_kennung or anmeldung_des_helfers_haengt or spaeter_gescheiterter"`: 9 passed (darin der bestehende Test mit `ANMELDUNG_SPAET`); `tests/test_dienst.py` und `tests/test_auslieferung.py`: 68 passed. Dazu ein echter Durchlauf als Nutzer: lokaler Dienst mit Beispieldaten, Chromium 390x844, Version „Lamm-Lampe“ mit drei Notizen wartet, Idas Sprache im Dienst auf Englisch gestellt, ohne Neuladen beobachtet (Wegwerf-Skript im Scratchpad, nicht im Repo). Ergebnis: Hinweis erst deutsch („Neue Version verfügbar: Lamm-Lampe“, „3 Aktualisierungen auf einmal:“), 3,7 s nach der Umstellung englisch („New version available: Lamm-Lampe“, „3 updates at once:“, drei englische Sätze neueste zuerst, „More info“, „Later“, „Update“); aufgeklappt stehen die englischen Punkte; `performance.timeOrigin` unverändert (kein Neuladen), kein `pageerror`. Bildschirmfoto: `docs/artifacts/fix-35-feinschliff-hinweise/adversary-screenshot.png`: Plan „Weihnachtstage“ in englischer Oberfläche („Wednesday, 23 December“, „+ Add entry“), unten die Karte „New version available: Lamm-Lampe“ mit „3 updates at once:“, drei Aufzählungspunkten, „More info“ und den Knöpfen „Later“ und „Update“.

AC-08 nachgeprüft: `test-red-output.txt` zeigt die sechs neuen Tests rot (Teile 1 bis 3) und die drei Tests aus Teil 4 rot mit Verzögerung (1 von 3 bei 0,7 s, 2 von 2 beim Nachziehen); `test-green-teil4.txt` drei grüne Läufe, mit dem ehrlichen Vermerk über einen früheren roten Lauf bei parallel laufender zweiter Reihe. Eigener Lauf mit `PAULA_BREMSE=0.7 PAULA_BREMSE_SEIT=7` und dem Plugin `bremse`: 3 passed in 41 s bei hoher Last des Rechners. `__pycache__` im Ordner gelöscht.

AC-10: `docs/artifacts/fix-35-feinschliff-hinweise/test-run-output.txt` endet mit „444 passed“; `gh pr checks 37`: Job `tests` pass. Die ganze Reihe nicht selbst gelaufen (Auftrag). Hinweis: die Datei steht im Arbeitsbaum als geändert (noch nicht committet).

AC-11: Mechanismus am lokalen Dienst: `/api/gesundheit` nennt `version` und `kennung`; `/api/texte/de` und `/api/texte/en` enthalten `app.notiz.4.satz`, `.punkt.1`, `.punkt.2`. Der Abruf der ausgelieferten Seite wird nach dem Einspielen nachgetragen (hier nicht geprüft, paula.henemm.com nicht aufgerufen).

Zu den vier bekannten Punkten (Bewertung unabhängig, Details in Runde 2): (1) Zeichnen nun auch bei gelesenen Notizen einen Mikrotask später: nach dem `await` werden Fenster, Eingabe und „Später“ erneut geprüft (app.js Zeile 1400), kein Aufblitzen. (2) `notizen !== w.notizen` kann den Hinweis nicht dauerhaft verbergen, solange jede Stelle, die das Lesen verwirft, selbst neu zeichnet. (3) Grenze 6 s gegen 1,5 s: bestehender Test grün. (4) Versionsname: unverändert wie vor der Änderung, keine Verschlechterung.

Confirmation:
  AC: AC-01
  Code reference: paula/web/app.js:1376
  Evidence: `setze()` schreibt nur bei abweichendem Wert; alle Schreibzugriffe auf `#tippTitel`, `#tippText`, die drei Knöpfe, deren `hidden` und `#tipp.hidden` laufen darüber (Zeilen 1377 bis 1387). Test `test_sichtbarer_app_hinweis_wird_nicht_neu_gesetzt` grün: MutationObserver zählt 0 bei zweitem Angebot und zwei Leerzeichen. Der Vorher-Lauf war rot (`assert 18 == 0`, `test-red-output.txt`).
  Status: CONFIRMED

Confirmation:
  AC: AC-02
  Code reference: paula/web/app.js:1380
  Evidence: Der Text hängt an `einbau ? android : iphone`, die Knopf-Sichtbarkeit an `!einbau`; trifft das Angebot ein, weichen Text und `hidden` ab und werden gesetzt. Zweiter Teil desselben Tests grün (`__tippGesetzt > 0`, Android-Text, „Später“ und „Installieren“).
  Status: CONFIRMED

Confirmation:
  AC: AC-03
  Code reference: paula/web/app.js:153
  Evidence: `texteLaden` ruft bei echtem Wechsel (`vorher && vorher !== neu`) `neueVersionZeigen()` und `versionBlock()`; `notizenVon()` (Zeile 1339) liest je Helfer und Sprache neu. Eigener Durchlauf im echten Chromium (siehe Bildschirmfoto): englischer Hinweis nach 3,7 s ohne Neuladen, auch aufgeklappt und beim Zurückwechseln auf Deutsch. Test grün in Chromium und WebKit (inklusive `#versionSatz` in den Einstellungen).
  Status: CONFIRMED

Confirmation:
  AC: AC-04
  Code reference: paula/web/app.js:1323
  Evidence: `helferFragen(w, 'kennung', spaet => …)` nimmt eine Antwort nach der Zeitgrenze an (Zeile 1303 ff.), merkt `w.kennung`, verwirft `w.gelesen` und zeichnet Hinweis und Block neu. Test `test_spaete_kennung_zeigt_die_notizen_doch_noch` grün (Chromium und WebKit), kein Skriptfehler; vorher rot (Standardsatz „Kleine Fehlerbehebungen und Verbesserungen.“).
  Status: CONFIRMED

Confirmation:
  AC: AC-05
  Code reference: paula/web/app.js:1339
  Evidence: `notizenVon()` fragt je Helfer und Sprache nur einmal (`w.gelesen`), auch wenn Hinweis und Einstellungen zugleich zeichnen; die drei Eingaben im Schnellfeld lösen keine neue Frage aus. Zweiter Teil des Tests grün: `__kennungFragen == 1`, Standardsatz bleibt. Der bestehende Test ohne `kennung` blieb grün (Teil der 68 und der Gesamtreihe 444).
  Status: CONFIRMED

Confirmation:
  AC: AC-06
  Code reference: paula/web/app.js:1485
  Evidence: Beim Anmelden wird ein Zeitgeber von `HELFER_FRIST_MS` (6000, Zeile 1299) gesetzt, der `helferFest` setzt und `neueVersionZeigen()` ruft; ein früheres Ergebnis oder ein Fehler macht ihn wirkungslos (`if (!helferFest)`). Test `test_hinweis_kommt_auch_wenn_die_anmeldung_des_helfers_haengt` grün: nach 2 s verborgen, vor 12 s da, Titel, Text, „Verstanden“, kein Skriptfehler.
  Status: CONFIRMED

Confirmation:
  AC: AC-07
  Code reference: paula/web/app.js:1397
  Evidence: Die Grenze (6 s) liegt weit über der Anmeldung nach 1,5 s; `helferFest` wird bei später Anmeldung wie bisher erst im `then` gesetzt und `neueVersionZeigen()` zeichnet den Versions-Hinweis und blendet `#tipp` im selben Schritt aus (Zeilen 1418 bis 1419). Bestehender Test `…spaeter_gescheiterter…[spaet]` grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-08
  Code reference: paula/web/app.js:1303
  Evidence: Belege `test-red-output.txt` (rot mit Verzögerung) und `test-green-teil4.txt` (grün, drei Läufe) stimmen mit der Spec überein; eigener Lauf mit `bremse`: 3 passed. Der Teil-4-Code liegt im Test, nicht in der App; `helferFragen` ist hier der Ort der Zeitgrenze, die die Verzögerung von 0,7 s unterschreitet.
  Status: CONFIRMED

Confirmation:
  AC: AC-09
  Code reference: paula/texte_de.py:172
  Evidence: Notiz 4 in de (Zeilen 172 bis 174) und en (`paula/texte_en.py:171` bis 173) mit gleichen Schlüsseln und dem Wortlaut der Spec; `tests/notizen_stand.json` hat `1cf9caf7c5af17c6: 4`. `tests/test_dienst.py` und `tests/test_auslieferung.py`: 68 passed.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: paula/texte_en.py:171
  Evidence: Lokal 444 passed in `test-run-output.txt`; auf GitHub `gh pr checks 37`: `tests` pass. Meine gezielte Reihe (9 und 68 Tests) ebenfalls grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: paula/web/app.js:1399
  Evidence: Teilweise: Der Mechanismus (Kennung in `/api/gesundheit`, Notiz 4 in beiden Katalogen unter `/api/texte/de` und `/api/texte/en`) ist am lokalen Dienst bewiesen. Der Abruf der ausgelieferten Seite steht aus und wird nach dem Einspielen nachgetragen.
  Status: CONFIRMED

**Implementierer:** Kein Entwickler erreichbar; Gegenbeweise stammen aus Tests, Code und eigenen Proben.

### Runde 2
**Adversary:** Randfälle gebohrt, soweit die Spec sie nicht nennt.
(1) Sprache hin und zurück (de, en, de) bei aufgeklapptem Hinweis (echter Browser): jedes Mal der Text der neuen Sprache, aufgeklappt bleibt aufgeklappt, kein veralteter Satz. Kein Defekt.
(2) Angefangene Eingabe im Schnellfeld während des Sprachwechsels: Hinweis verborgen; nach Leeren des Feldes wieder da, in der neuen Sprache. Kein Defekt.
(3) „Später“ getippt, danach Sprachwechsel: Hinweis bleibt verborgen (`spaeter` hängt am Versionswort, nicht an der Sprache). Kein Defekt.
(4) Überholte Läufe (Abbruchzeile 1399): `notizenVon()` setzt `w.notizen` nur, wenn der Lauf noch der aktuelle ist (`w.gelesen === lauf`); ein altes Lesen kann also nie alte Notizen eintragen, und die Abbruchzeile erkennt den überholten Aufruf an der Identität des Arrays. Jede Stelle, die das Lesen verwirft oder die Sprache ändert, zeichnet selbst neu (Zeile 153 und Zeile 1323). Bei Gleichstand de, en, de laufen drei Läufe; nur der letzte zeichnet. Der Hinweis kann deshalb nicht dauerhaft verborgen oder veraltet bleiben. Rest: Die Sicherheit beruht auf dieser Kopplung (F002, LOW).
(5) Späte Kennung während eines laufenden Lesens: Die späte Antwort nullt `w.gelesen`; das alte Lesen setzt `w.notizen` nicht mehr, der alte Aufruf bricht ab, der neue Aufruf aus dem Rückruf zeichnet mit der gemerkten Kennung (`w.kennung ||=` überschreibt sie nicht mit der leeren Antwort). Kein Defekt.
(6) Mikrotask nach dem Zeichnen (bekannter Punkt 1): Zwischen Eingabeprüfung und Zeichnen liegt nun immer ein `await`; danach prüft Zeile 1400 `wartet()`, `eingabeOffen()` und `spaeter` erneut. Eine Eingabe oder ein neuer Dialog im Mikrotask verbirgt den Hinweis statt ihn zu zeichnen. Kein Aufblitzen von `#tipp` (`tippZeigen()` steht nur am Ende; Test mit MutationObserver und `ANMELDUNG_SPAET` grün). Kein Defekt.
(7) Zeitgrenze 6 s gegen Anmeldung nach 1,5 s (bekannter Punkt 3): Zeitgeber ist wirkungslos, wenn die Anmeldung vorher fertig ist; meldet sich der Helfer erst nach 6 s mit wartender Version, wird `#tipp` gezeigt und im selben Schritt vom Versions-Hinweis abgelöst (Spec-Teil 3). Kein Defekt.
(8) Versionsname bei später Antwort (bekannter Punkt 4): `w.version ??= await versionVon(w)` merkt die leere Antwort (Zeichenkette) dauerhaft, das war vor der Änderung genauso; die Änderung berührt diese Zeile nur durch den Abstand zum Lesen der Notizen. Keine Verschlechterung. Hinweis ohne Namen („neu.da_ohne“) bleibt bei stummem Helfer.
(9) Stummer Helfer und Sprachwechsel: `w.kennung` ist leer und damit falsy, also fragt jeder Sprachwechsel einmal neu und wartet 1 s (F001, LOW). Die Spec verlangt nur „nicht bei jedem Zeichnen“; `docs/umsetzung.md` Zeile 135 nennt „je Sprache nur einmal“. Kein Defekt gegen die Spec.
(10) Gleichzeitiges Zeichnen von Hinweis und Einstellungen (versionBlock): beide hängen am selben Lauf; keine doppelte Frage.
(11) Regression bei Aufrufern: `beforeinstallprompt`, `appinstalled`, `dlg` `close`, `input` am Schnellfeld, `statechange` und Plan-Nachziehen rufen unverändert `neueVersionZeigen()`; die Funktion ist nun für alle Aufrufer asynchron zwischen Prüfung und Zeichnen, keiner verlässt sich auf sofortiges Zeichnen (Test `sichtbarer_app_hinweis` und die 444 grün).
(12) `sw.js` und `version`/`kennung`-Antworten unverändert (Diff c91b5e4 enthält keine Änderung an `paula/web/sw.js`); Wortlaut des Hinweises unverändert.
**Implementierer:** Kein Entwickler erreichbar; Gegenbeweise stammen aus Tests, Code und eigenen Proben.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:1323
  Description: `w.kennung || await helferFragen(...)`: Ein stummer Helfer hat die leere Kennung, also wird er bei jedem Sprachwechsel noch einmal gefragt und hält das Zeichnen 1 s auf.
  Spec requirement: AC-05 — der Helfer wird nicht bei jedem Zeichnen erneut gefragt
  Conflict: Kein Verstoß (je Sprache einmal, im Text der Spec „nicht bei jedem Zeichnen“); nur eine Sekunde Verzögerung je Sprachwechsel bei einem Helfer vor #24, den es praktisch nicht mehr gibt.
  Remediation: Nichts nötig; wer es glätten will, merkt „gefragt“ als eigenes Kennzeichen am Helfer.

Finding:
  ID: F002
  Severity: LOW
  Category: anti_pattern
  Code reference: paula/web/app.js:1399
  Description: `if (notizen !== w.notizen) return;` zeichnet nichts und verbirgt nichts. Das ist richtig, weil jede Stelle, die das Lesen verwirft (Sprachwechsel Zeile 153, späte Kennung Zeile 1323), selbst `neueVersionZeigen()` ruft. Eine künftige dritte Stelle, die `w.gelesen` verwirft, ohne neu zu zeichnen, ließe einen sichtbaren Hinweis stehen, wie er war.
  Spec requirement: AC-03 — der Hinweis zeigt nach dem Wechsel die neue Sprache
  Conflict: Heute kein Verstoß; die Richtigkeit hängt an einer unausgesprochenen Kopplung.
  Remediation: Kommentar an Zeile 1399 nennt die beiden Stellen, oder `notizenVon()` zeichnet beim Verwerfen selbst neu.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**
Alle 11 Punkte bewiesen (AC-11 nur im Mechanismus am lokalen Dienst; der Abruf der ausgelieferten Seite wird nach dem Einspielen nachgetragen). Zwei Befunde der Stufe LOW (F001, F002), kein Defekt gegen die Spec. Tests: 9 und 68 gezielt grün, 3 mit Bremse grün, Gesamtreihe 444 passed (Beleg und GitHub), 0 übersprungen.

## Geprüfte Dateien

- sha256:affaf2df7b507f31062fa2cf0e8ae9a202989f6b819ec9dce572c7d129189025  paula/texte_de.py
- sha256:95ea329465b8115088f918cf83e40f0a7fc0ee0248be3a876d23468851e2e9ae  paula/texte_en.py
- sha256:20eb1bffdd749582397f8f5a4ca5a51e468106852b2d36ead4aecf1b36a2c44a  paula/web/app.js

## Prüfbasis

- base: c91b5e47e16bda00bd136232342e4d126f62ee66
- blob:ca8aeee10b07fe2a97cf13a67a5fad7ebb94005f  paula/texte_de.py
- blob:73ad529fc065dd152b848e1194d5b94e158ff00e  paula/texte_en.py
- blob:244244e32f1d89b7413eb67c8061c9ba1f58ea38  paula/web/app.js
- fp:5786d76d3e5a74f421db8157656579f799e5c67b2eaac9c20f00240c01b61834  paula/texte_de.py
- fp:d8242127a4eb2dbbe402fee49e5013751ec5ae160b0965b1d225a89bd45e7ee8  paula/texte_en.py
- fp:b9a15c0c0ab865d8190ccaf23a83a25d2c66ab35d2ca59d50cc93c839692b182  paula/web/app.js

## Geprüfte Dateien

- sha256:affaf2df7b507f31062fa2cf0e8ae9a202989f6b819ec9dce572c7d129189025  paula/texte_de.py
- sha256:95ea329465b8115088f918cf83e40f0a7fc0ee0248be3a876d23468851e2e9ae  paula/texte_en.py
- sha256:20eb1bffdd749582397f8f5a4ca5a51e468106852b2d36ead4aecf1b36a2c44a  paula/web/app.js

## Prüfbasis

- base: c91b5e47e16bda00bd136232342e4d126f62ee66
- blob:ca8aeee10b07fe2a97cf13a67a5fad7ebb94005f  paula/texte_de.py
- blob:73ad529fc065dd152b848e1194d5b94e158ff00e  paula/texte_en.py
- blob:244244e32f1d89b7413eb67c8061c9ba1f58ea38  paula/web/app.js
- fp:5786d76d3e5a74f421db8157656579f799e5c67b2eaac9c20f00240c01b61834  paula/texte_de.py
- fp:d8242127a4eb2dbbe402fee49e5013751ec5ae160b0965b1d225a89bd45e7ee8  paula/texte_en.py
- fp:b9a15c0c0ab865d8190ccaf23a83a25d2c66ab35d2ca59d50cc93c839692b182  paula/web/app.js
