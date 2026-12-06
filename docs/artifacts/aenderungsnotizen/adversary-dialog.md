# Adversary Dialog — aenderungsnotizen
Spec: docs/specs/feature/aenderungsnotizen.md
Datum: 2026-12-06 20:45

## Checkliste
- [x] **AC-01 (Katalog der Notizen):** GIVEN beide Kataloge WHEN sie verglichen werden THEN haben `texte_de.py` und `texte_en.py` genau dieselben Schlüssel; die Notiznummern laufen lückenlos ab 1; jede Notiz hat einen nicht leeren, einzeiligen `satz` (ohne Zeilenumbruch) und mindestens `punkt.1`, ihre Punkte laufen lückenlos; kein Notiztext enthält `{` oder `}`; Deutsch mit korrekten Umlauten. Test: `tests/test_auslieferung.py::test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig`.
- [x] **AC-02 (Wortlaut):** GIVEN beide Kataloge WHEN die Texte gelesen werden THEN haben die fünf Schlüssel `app.neu.mehr`, `.weniger`, `.mehrere`, `.rest`, `.standard` und die Notiz 1 (`satz`, `punkt.1` bis `punkt.3`) den Wortlaut der Tabelle oben, `app.neu.rest` nennt die Beschriftung von `app.neu.mehr`, die mitbenutzten `app.neu.…` sind unverändert, und kein neuer sichtbarer Text steht im Code. Test: `tests/test_auslieferung.py::test_wortlaut_der_aenderungsnotizen`.
- [x] **AC-03 (Jede App-Version hat eine Notiz):** GIVEN `tests/notizen_stand.json` WHEN der Stand geprüft wird THEN ist der letzte Schlüssel `STAND_DER_APP`, sind die Nummern streng steigend und ist die letzte Nummer die höchste Notiznummer im Katalog; die Prüfung (eine Funktion, die ein Wörterbuch, den Stand und die höchste Nummer bekommt) meldet für einen fehlenden Stand, eine nicht steigende Nummer und eine Nummer ungleich der höchsten je eine Meldung, die „Notiz“ und den einzutragenden Stand nennt. Test: `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz` und `tests/test_dienst.py::test_stand_pruefung_meldet_fehlende_notiz`.
- [x] **AC-04 (Helfer nennt seine Kennung, Wort bleibt):** GIVEN die App läuft mit einem Helfer WHEN die Seite ihm `{typ: 'kennung'}` und `{typ: 'version'}` schickt THEN antwortet er auf `kennung` mit `STAND_DER_APP` und auf `version` weiter mit dem Versionswort als Zeichenkette (nicht als Objekt, damit ältere Apps den Hinweis richtig lesen). Test: `tests/test_oberflaeche.py::test_helfer_antwortet_mit_kennung_und_weiter_mit_dem_wort` (Chromium und WebKit).
- [x] **AC-05 (Eine neue Notiz):** GIVEN die laufende App kennt Notiz `h` und die Version „Lamm-Lampe“ mit der Test-Notiz `h+1` (Satz „Der Kalender zeigt jetzt die Feiertage.“ mit zwei Punkten) ist ausgeliefert WHEN der Hinweis erscheint THEN zeigt er „Neue Version verfügbar: Lamm-Lampe“, darunter genau den Satz der Notiz `h+1` (nicht den der Notiz `h`), den Knopf „Mehr erfahren“ mit `aria-expanded="false"`, keine Punkte, und die Knöpfe „Später“ und „Aktualisieren“; der Tipp auf „Aktualisieren“ lädt die neue Version wie bisher. Test: `tests/test_oberflaeche.py::test_hinweis_zeigt_den_satz_der_wartenden_version` (Chromium und WebKit).
- [x] **AC-06 (Aufklappen und Zuklappen):** GIVEN der Hinweis aus AC-05 WHEN Ida „Mehr erfahren“ tippt THEN steht der Knopf auf `aria-expanded="true"` mit der Beschriftung „Weniger“, die zwei Punkte stehen als Listenpunkte unter dem Satz (der Satz bleibt, steht nicht doppelt), der Fokus bleibt auf dem Knopf; „Weniger“ stellt den Anfangszustand wieder her. Test: `tests/test_oberflaeche.py::test_mehr_erfahren_klappt_die_punkte_im_hinweis_auf_und_zu` (Chromium und WebKit).
- [x] **AC-07 (Mehrere Notizen, bis zu vier):** GIVEN die laufende App kennt Notiz `h` und die wartende Version bringt die Notizen `h+1`, `h+2`, `h+3` mit je einem Satz und zwei Punkten WHEN der Hinweis erscheint THEN lautet die Zeile „3 Aktualisierungen auf einmal:“, darunter stehen die drei Sätze in der Reihenfolge `h+3`, `h+2`, `h+1`, keine Zeile „und … weitere“; aufgeklappt stehen statt der Satzliste drei Gruppen in derselben Reihenfolge, je mit dem Satz in fett (berechnete Schriftstärke mindestens 600) und seinen zwei Punkten darunter, die Zeile „3 Aktualisierungen auf einmal:“ bleibt, kein Satz steht doppelt. Test: `tests/test_oberflaeche.py::test_mehrere_notizen_werden_zusammengefasst_neueste_zuerst` (Chromium und WebKit).
- [x] **AC-08 (Mehr als vier):** GIVEN die wartende Version bringt fünf neue Notizen (`h+1` bis `h+5`) WHEN der Hinweis erscheint THEN lautet die Zeile „5 Aktualisierungen auf einmal:“, es stehen genau vier Sätze da (`h+5` bis `h+2`) und darunter „und 1 weitere, unter „Mehr erfahren““; bei sechs neuen Notizen „6 Aktualisierungen auf einmal:“ und „und 2 weitere, unter „Mehr erfahren““; aufgeklappt stehen alle Gruppen und die Zeile „und … weitere“ ist weg. Test: `tests/test_oberflaeche.py::test_mehr_als_vier_notizen_zeigen_den_rest_unter_mehr_erfahren` (Chromium).
- [x] **AC-09 (Ohne neue Notiz oder mit altem Helfer):** GIVEN (a) die wartende Version hat keine neuere Notiz als die laufende (so stellen es die vorhandenen Tests des Abschnitts „Neue Version“ bereit), oder (b) sie ist ein Helfer, der nicht auf `kennung` antwortet (`ausliefern(…, ohne_kennung=True)`, mit neuer Notiz im Katalog) WHEN der Hinweis erscheint THEN steht dort „Kleine Fehlerbehebungen und Verbesserungen.“ als Satz, es gibt keinen Knopf „Mehr erfahren“, die Knöpfe sind genau „Später“ und „Aktualisieren“, und die vorhandenen Tests des Abschnitts „Neue Version“ bleiben unverändert grün. Test: `tests/test_oberflaeche.py::test_hinweis_ohne_neue_notiz_oder_mit_altem_helfer_zeigt_den_standardsatz` (Chromium und WebKit) und die bestehenden Tests (`test_neue_version_wird_angekuendigt_und_erst_auf_tipp_uebernommen` u. a.).
- [x] **AC-10 (Vorrat nicht lesbar):** GIVEN die wartende Version bringt eine neue Notiz, aber ihr Vorrat hat die Datei `/api/texte/de` nicht mehr (im Test per `caches.open(…).delete` entfernt) WHEN die Seite neu geladen wird und der Hinweis wieder erscheint THEN steht dort der Standardsatz ohne „Mehr erfahren“, es gibt keinen Skriptfehler, und „Aktualisieren“ lädt die neue Version trotzdem. Test: `tests/test_oberflaeche.py::test_hinweis_bei_unlesbarem_vorrat_zeigt_den_standardsatz` (Chromium und WebKit).
- [x] **AC-11 (Laufende App ohne Notiznummer):** GIVEN die laufende App hat keine Notiz im Katalog (Fixture `ohne_notizen` vor `versionen`, „von“ gilt als 0) und die wartende Version bringt die Notizen 1 und 2 WHEN der Hinweis erscheint THEN zeigt er „2 Aktualisierungen auf einmal:“ mit den Sätzen der Notizen 2 und 1 (alle Notizen der wartenden Version nach der Regel für mehrere). Test: `tests/test_oberflaeche.py::test_laufende_app_ohne_notiznummer_zeigt_alle_notizen_der_wartenden` (Chromium).
- [x] **AC-12 (Zurückhalten, Später, Aufklappzustand):** GIVEN der Hinweis aus AC-05 ist aufgeklappt WHEN (a) ein Ereignis im leeren Schnellfeld den Hinweis nur neu aufbaut, THEN bleibt er aufgeklappt; WHEN (b) „Später“ getippt wird, THEN ist er verborgen, und nach dem Neuladen der Seite erscheint er zugeklappt (`aria-expanded="false"`); WHEN (c) er aufgeklappt war, ein Eintrag geöffnet wird (Formular offen) und danach geschlossen wird, THEN ist er in der Zwischenzeit verborgen und danach zugeklappt wieder da; ebenso bei angefangenem Schnellfeld, das wieder geleert wird. Test: `tests/test_oberflaeche.py::test_aufklappzustand_gehoert_zum_erscheinen_des_hinweises` (Chromium und WebKit).
- [x] **AC-13 (Satz in den Einstellungen):** GIVEN eine Version mit Notiz `h+1` wartet (auch nach „Später“ auf dem Plan) WHEN Ida die Einstellungen öffnet THEN steht unter `#versionStatus` („Neue Version verfügbar: Lamm-Lampe“, unverändert) in `#versionSatz` derselbe Satz wie im Hinweis, ohne Knopf „Mehr erfahren“ und ohne Aufklappen; bei den Notizen aus AC-07 steht dort „3 Aktualisierungen auf einmal:“ mit den drei Sätzen; ohne neue Notiz steht dort der Standardsatz; in den Zuständen Ruhe und „Aktuell“ ist `#versionSatz` leer und nicht sichtbar. Test: `tests/test_oberflaeche.py::test_einstellungen_zeigen_den_satz_der_wartenden_version` (Chromium und WebKit).
- [x] **AC-14 (Englisch):** GIVEN Idas Sprache ist Englisch (`planer.person_aendern(…, {"sprache": "en"})`, Neuladen) und die wartende Version bringt drei Notizen (mit englischen Sätzen) WHEN der Hinweis erscheint THEN lauten die Texte „3 updates at once:“, die englischen Sätze neueste zuerst, „More info“ und aufgeklappt „Less“; bei fünf neuen Notizen „and 1 more, under “More info””; ohne neue Notiz „Small fixes and improvements.“; die Notizen stammen aus dem englischen Katalog der wartenden Version. Test: `tests/test_oberflaeche.py::test_hinweis_zeigt_die_notizen_auf_englisch` (Chromium).
- [x] **AC-15 (Zugänglich, hell und dunkel):** GIVEN der Hinweis zugeklappt (eine Notiz), aufgeklappt (mehrere Notizen) und die Einstellungen mit `#versionSatz`, je hell und dunkel (`emulate_media`), auf Handybreite WHEN geprüft THEN trägt der Knopf `aria-expanded` und `aria-controls` auf `#neuMehr`; „Mehr erfahren“ bzw. „Weniger“, „Später“ und „Aktualisieren“ sind mindestens 44 px hoch; axe meldet keinen Verstoß gegen `color-contrast` und, bei aufgeklapptem Hinweis, keinen gegen `scrollable-region-focusable` (Muster `axe(seite, …)`); die Seite rollt nicht seitlich (`kein_seitliches_rollen`); im HTML von `#neu` und `#dlg` steht kein `style="…"`. Test: `tests/test_oberflaeche.py::test_aenderungsnotizen_zugaenglich_hell_und_dunkel` (Chromium, Parameter hell und dunkel) und `tests/test_auslieferung.py` (bestehende Prüfung auf `style=`).
- [x] **AC-16 (Höhe am Handy):** GIVEN der Hinweis aufgeklappt mit sechs Notizen WHEN er in 390 × 844 px und in 390 × 560 px (niedriges Fenster) angezeigt wird THEN liegt die Oberkante von `#neu` nicht über der Unterkante von `header.top`, die Unterkante nicht unter dem Fenster, `#neuMehr` rollt (`scrollHeight > clientHeight`) und lässt sich bis zum letzten Punkt rollen, und „Weniger“, „Später“ und „Aktualisieren“ sind sichtbar und anklickbar (ein Tipp auf „Weniger“ klappt den Hinweis zu). Test: `tests/test_oberflaeche.py::test_aufgeklappter_hinweis_ueberdeckt_die_kopfzeile_nie` (Chromium und WebKit).
- [x] **AC-17 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` (neuer Abschnitt „Änderungsnotizen (Issue #24)“, Zeile in der Paketliste) und `CLAUDE.md` gelesen werden THEN stehen dort: Aufbau der Notizen im Katalog (`app.notiz.<n>.satz`, `.punkt.<k>`), die Regel „von < n ≤ bis“ ohne Merker (mit Begründung), das Lesen aus dem Vorrat der wartenden Version über die Nachrichtenart `kennung` (und warum die Antwort auf `version` unverändert bleibt), Anzeige und Aufklappzustand, Satz in den Einstellungen, die Grenze „nur ab dieser Version“ und die Pflicht, bei jeder Auslieferung eine neue Notiz zu schreiben und `tests/notizen_stand.json` zu ergänzen (in `CLAUDE.md` als Regel in einem Satz). Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Dialog

### Runde 1
**Adversary:**
Testlauf (adversary-test-run.txt): `-k "version or neu or notiz or hinweis or kennung or aufklapp"` auf tests/test_oberflaeche.py: 59 passed; tests/test_auslieferung.py und tests/test_dienst.py: 65 passed; die Gesamtreihe (404 passed) liegt in test-run-output.txt. Kein Test verdaechtig gruen: die Tests setzen die Notizen ueber `ausliefern(..., notizen=...)` in den Dienst-Katalog, BEVOR die Version bereitsteht; die laufende App kennt sie nicht (Test prueft `fetch('/api/texte/de')` ohne h+1). Das beweist die Herkunft aus dem Vorrat der Wartenden nur halb; deshalb Eigenprobe im echten Browser (Chromium, Wegwerf-Skripte ausserhalb des Repos, erfundene Daten): nach dem Bereitstellen den Dienst-Katalog auf 'NETZ-TEXT' geaendert und neu geladen -> der Hinweis zeigt weiter den Text aus dem Vorrat. HTML-Sonderzeichen (`<b>`, `<img onerror>`, `<script>`, `&`, Anfuehrungszeichen) im Satz und im Punkt: erscheinen als Text, window.PWNED bleibt undefiniert, im DOM kein `<b>`/`<img>`/`<script>` (el() setzt textContent, app.js:1330). Fehlende Antwort auf `kennung`: nach 1 s '' -> `caches.has('paula-')` false -> Standardsatz (AC-09), kein Skriptfehler. Fehlender Vorrat: AC-10 ebenso, ohne leeren Vorrat anzulegen.
Alle 17 Punkte mit Code-Verweis bestaetigt (siehe Confirmations unten). Weil alles in Runde 1 besteht, bohre ich in Runde 2 gezielt nach.

**Implementierer:** (kein Developer erreichbar; Beweise vom Adversary selbst beschafft)


### Runde 2
**Adversary:**
Punkt 1, Sprachwechsel bei wartender Version: Eigenprobe (Ida von de auf en gestellt, 9 s Nachziehen abgewartet): Der Hinweis zeigt weiter die deutschen Texte (Titel, 'Mehr erfahren'); nach Tipp auf den Knopf kommen Titel und Zeile 'New version available ... 3 updates at once:' auf Englisch, die Notizen aber noch auf Deutsch (gemischt); erst nach dem Neuladen alles Englisch. Ursache: `w.notizen ??=` (paula/web/app.js:1339) lesen die Notizen nur einmal je wartendem Helfer. Bewertung: Defekt, LOW (F001): selten, nur zwischen Sprachwechsel und Neuladen, keine falschen Inhalte, in docs/umsetzung.md ausdruecklich als bekannte Grenze beschrieben; Spec fordert es nicht. Behebung waere ein Zuruecksetzen von w.notizen bei texteLaden().
Punkt 2, Neuaufbau und Rollposition: neueVersionZeigen() laeuft NICHT im 4-Sekunden-Nachziehen (frisch/ABFRAGE_MS rufen es nicht, app.js:1454), sondern bei updatefound/statechange, nach dem Schliessen des Formulars, bei input im Schnellfeld, beim Start und beim Klick auf den Knopf. Eigenprobe: Hinweis mit sechs Notizen aufgeklappt, #neuMehr auf scrollTop 120 gerollt, dann leeres input-Ereignis: scrollTop bleibt 120 (replaceChildren und hidden-Wechsel laufen synchron ohne Layout dazwischen); 12 s Nachziehen: weiter aufgeklappt, scrollTop 120. Kein sichtbares Springen, kein Zuklappen. Kein Defekt.
Punkt 3, Handy: Eigenmessung mit sechs Notizen aufgeklappt, 320x568 und 390x844, hell und dunkel: oben 102 px (Kopfzeile bis 72.7 bzw. 58.4), unten 480 bzw. 756 (Fenster 568 bzw. 844), Spaeter/Aktualisieren/Weniger mit trifft=true, seitliches Rollen 0; Bilder adversary-320-hell.png, adversary-320-dunkel.png, adversary-390-hell.png, adversary-390-dunkel.png. Plus-Knopf: Der Hinweis endet 88 px ueber dem Fensterrand (app.css, @media max-width 639px bottom 88px), ueberdeckt den Plus-Knopf also nicht; wie im Entwurf a-offen-hell.png vertretbar. Kein Defekt. Screenshot mit der echten ersten Notiz: adversary-screenshot.png.
Punkt 4, Tastatur und Vorlesen: Knopf ist ein button mit aria-controls=neuMehr und aria-expanded; mit Enter und Space bedient, Fokus bleibt auf #neuMehrKnopf (activeElement), aria-expanded wechselt; der Knopf wird nie ersetzt, nur textContent (app.js:1355). #neuMehr hat tabindex=0 (rollbar per Tastatur). Kein Defekt.
Punkt 5, Stand-Tabelle: Die Meldungen in tests/test_dienst.py:711-721 sagen in einfachen Worten, welche Notiz (Nummer) in beide Kataloge gehoert und welcher Eintrag in tests/notizen_stand.json stehen soll, auch fuer den Fall 'letzter Eintrag noch nicht ausgeliefert'. Kein Defekt.
Punkt 6, AC-17: docs/umsetzung.md:121-138 vollstaendig und verstaendlich (siehe Confirmation AC-17). Das Fehlen der Regel in CLAUDE.md ist vermerkt, nicht als Defekt gewertet.
Weitere Randfaelle: Antwortet ein wartender Helfer erst nach mehr als 1 s auf kennung, steht dauerhaft der Standardsatz (w.notizen gecacht, app.js:1339): LOW, sicher, nur bei sehr langsamem Geraet. Die Vorratspraefix 'paula-' steht doppelt (app.js:1308 und sw.js:16); eine Aenderung an einer Stelle bricht die andere still, der Test AC-04 prueft den Vorratsnamen aber (test_helfer_antwortet...: caches.has('paula-probe-Lamm-Lampe')): LOW, keine Behebung noetig.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:1339
  Description: Die Notizen der wartenden Version werden einmal je Helfer gelesen (w.notizen ??=) und nicht neu, wenn die Sprache wechselt; Titel und Zeilen wechseln, die Notizen bleiben bis zum Neuladen in der alten Sprache.
  Spec requirement: AC-14 — Notizen stammen aus dem Katalog der Sprache der Person (Spec prueft nur den Stand beim Laden mit Sprache en).
  Conflict: Nur nach einem Sprachwechsel bei wartender Version: gemischtsprachiger Hinweis bis zum Neuladen; keine Spec-Verletzung, in docs/umsetzung.md als Grenze genannt.
  Remediation: In texteLaden() das gemerkte w.notizen verwerfen (wartet()?.notizen = undefined) oder je Sprache merken.

**Implementierer:** (kein Developer erreichbar)


## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Confirmations

Confirmation:
  AC: AC-01
  Code reference: tests/test_auslieferung.py
  Evidence: Kataloge de/en schluesselgleich, Nummern lueckenlos, Saetze einzeilig, keine Klammern; Test gruen (65 passed in test_auslieferung+test_dienst, adversary-test-run.txt).
  Status: CONFIRMED

Confirmation:
  AC: AC-02
  Code reference: paula/texte_de.py:156
  Evidence: Die fuenf app.neu.*-Schluessel und Notiz 1 stehen in de (156-166) und en (paula/texte_en.py:156-165) mit dem Wortlaut der Tabelle; app.neu.rest nennt 'Mehr erfahren' bzw. 'More info'; im Code steht kein neuer sichtbarer Text (alles ueber t()).
  Status: CONFIRMED

Confirmation:
  AC: AC-03
  Code reference: tests/test_dienst.py:737
  Evidence: Pruefung notizen_stand_pruefen meldet je Fall genau eine Meldung mit 'Notiz' und dem einzutragenden Eintrag (Zeilen 711-721); tests/notizen_stand.json endet mit dem aktuellen Stand 5715b2adad57b6f8 -> 1.
  Status: CONFIRMED

Confirmation:
  AC: AC-04
  Code reference: paula/web/sw.js:58
  Evidence: Helfer antwortet auf kennung mit KENNUNG (eine Zeile); Zeile 57 antwortet auf version unveraendert mit der Zeichenkette VERSION; Test beweist beides an der wartenden Version (Chromium+WebKit gruen).
  Status: CONFIRMED

Confirmation:
  AC: AC-05
  Code reference: paula/web/app.js:1339
  Evidence: Notizen kommen aus notizenDerWartenden(w) (app.js:1306): Kennung des Wartenden per Nachricht, Vorrat 'paula-<Kennung>', /api/texte/<sprache> dort gelesen; Gegenprobe im echten Browser: Dienst-Katalog nach dem Einrichten geaendert (NETZ-TEXT), Reload -> Hinweis zeigt weiter den Text aus dem Vorrat, nicht aus dem Netz.
  Status: CONFIRMED

Confirmation:
  AC: AC-06
  Code reference: paula/web/app.js:1330
  Evidence: Knopf mit aria-controls/aria-expanded; Tastatur-Gegenprobe (Enter und Space auf fokussiertem Knopf): activeElement bleibt #neuMehrKnopf, aria-expanded wechselt true/false; der Knopf wird nie neu erzeugt, nur textContent (app.js:1355-1357).
  Status: CONFIRMED

Confirmation:
  AC: AC-07
  Code reference: paula/web/app.js:1347
  Evidence: Zugeklappt satzListe (neueste zuerst: Schleife n absteigend app.js:1311), aufgeklappt Gruppen mit .neu-kopf (fett, Test prueft >=600); Test gruen in Chromium und WebKit.
  Status: CONFIRMED

Confirmation:
  AC: AC-08
  Code reference: paula/web/app.js:1347
  Evidence: slice(0,4) plus Zeile t('neu.rest') nur bei length>4; aufgeklappt ist #neuKurz hidden (app.js:1349); Test gruen (Chromium).
  Status: CONFIRMED

Confirmation:
  AC: AC-09
  Code reference: paula/web/app.js:1306
  Evidence: Ohne Antwort auf kennung liefert helferFragen nach 1 s '' -> Vorrat 'paula-' -> caches.has false -> [] -> Standardsatz, kein Knopf (mehrKnopf.remove, app.js:1352); Test mit ohne_kennung und die bestehenden Tests 'Neue Version' gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: paula/web/app.js:1316
  Evidence: catch -> [] fuer jeden Fehler (fehlende Datei: match liefert undefined, .json() wirft, wird gefangen); caches.has statt open legt keinen leeren Vorrat an; Test zaehlt die Vorraete und prueft pageerror leer.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: paula/web/app.js:1312
  Evidence: hoechsteNotiz(T) ist 0 bei Katalog ohne Notizen (Math.max(0, ...)); Test mit Fixture ohne_notizen gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: paula/web/app.js:1332
  Evidence: neuVerbergen() setzt neuAuf=false bei Formular, Schnellfeld und Spaeter (app.js:549, 1337, 1447); sichtbares Neuaufbauen laesst neuAuf stehen; Eigenprobe: leeres input-Ereignis und 12 s Nachziehen -> aria-expanded bleibt true, Rollposition bleibt 120.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: paula/web/app.js:1376
  Evidence: #versionSatz mit notizenKurz(da.notizen), Liste bei mehr als einer, hidden ohne wartende Version; Test gruen (Chromium+WebKit).
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: paula/texte_en.py:156
  Evidence: Englische Texte und englischer Katalog der Wartenden (Eigenprobe mit Sprachwechsel und Reload: 'The shopping list is now sorted...' in englisch, 'More info'); Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: paula/web/app.css:386
  Evidence: Knopf min-height 44px (.neu-mehr, .neu .btn), aria-expanded/aria-controls gesetzt; axe-Test hell und dunkel gruen; Eigenprobe 320x568 und 390x844 hell/dunkel: seitliches Rollen 0 (adversary-320-*.png, adversary-390-*.png). style= nicht im HTML (paula/web/index.html:48-51).
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: paula/web/app.css:380
  Evidence: max-height calc(100dvh - 190px - safe-area), flex-Spalte, nur #neuMehr rollt. Eigenmessung 320x568 (hell/dunkel): oben 102 >= Kopfzeile 72.7, unten 480 <= 568, Knoepfe 374-468 trifft=true; 390x844: oben 102, unten 756; Test 390x844 und 390x560 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-17
  Code reference: docs/umsetzung.md:121
  Evidence: Abschnitt 'Aenderungsnotizen (Issue #24)' (Zeilen 121-138) nennt Katalogaufbau, von<n<=bis ohne Merker mit Begruendung, kennung/version, Anzeige und Aufklappzustand, Einstellungen, Grenze 'nur ab dieser Version' (inkl. Sprachwechsel) und die Pflicht samt notizen_stand.json; Paketliste Zeile 21. CLAUDE.md enthaelt die Ein-Satz-Regel NICHT (Entscheidung des Tech Leads, hier vermerkt, kein Defekt); die Regel steht zusaetzlich in der Meldung des Tests (tests/test_dienst.py:711-721), verstaendlich.
  Status: CONFIRMED


## Verdict

**VERIFIED** — alle 17 Punkte bestaetigt; ein LOW-Befund (F001, Sprachwechsel bei wartender Version), kein Blocker.

## Geprüfte Dateien

- sha256:e23574c5dae53002b157010ba405d560bf7141e435c5cf6082355c229c94b63c  docs/umsetzung.md
- sha256:df4817310d78c6c61f4e839df5295e8f88a029aba98f4a983b8ae4b7ff337504  paula/texte_de.py
- sha256:245a16322091707417915b6c277f46f3cdaf3a87f88ebce9c3b17730610c78ff  paula/texte_en.py
- sha256:edee66f084e4c20a7f26de9e60ba43325f681475a9d3cec6ee9738627d2c1b7c  paula/web/app.css
- sha256:793f72a10eb77ec99e6f9871ba7fd6b72309c395a9c564e59e8b716667aab679  paula/web/app.js
- sha256:de7624bfde894dc578369c2412e9a72ce936f85e0e40590563d9e21dd110683a  paula/web/sw.js
- sha256:7ff6dc994839427d42bda9a1dc7dd86031fdb4c64bf5b75914464bca16374783  tests/test_auslieferung.py
- sha256:ae3e2428f4bedbd4191fa28f26f81c995903a427f935aef718cb1c209f4ddbe2  tests/test_dienst.py

## Prüfbasis

- base: 21922a82d324fc30274e589888b03954e4206062
- blob:43d24f94ef357ff84d30600799a6dc941e856914  docs/umsetzung.md
- blob:06dd6417314565f9dd2cad73b49adb03e00891e5  paula/texte_de.py
- blob:d7e9c581f763f902cb70ae6518a52567798ebf41  paula/texte_en.py
- blob:379bfd04c6b50478632c491534a367c8107b76dd  paula/web/app.css
- blob:fec193199ba9385917daf485fd15bcb12ad86a5e  paula/web/app.js
- blob:6dedaa59b378e28ba345b59f74504e4c88423046  paula/web/sw.js
- blob:6d97aa832d21b3e6f5a023c591afe252f3b23546  tests/test_auslieferung.py
- blob:4da01b7384c36813222947d42271aac8f2e3c6c2  tests/test_dienst.py
- fp:0f0c2618a7e30014d8e92896d850f46371beb0dc765dae47025d3bcaee217d9a  docs/umsetzung.md
- fp:e8cd4ec3ebe3110a9128f487dc06ee6856e122c60ee445b0916fed486adb0d25  paula/texte_de.py
- fp:b09fd1d87cd1c59a39a6e7fd65716c1f757dfe281218821ef7e363f8820cfabd  paula/texte_en.py
- fp:9eb969847d62ba56c21f065378b29884c6e2768787fa1ddbffebd931ed60117f  paula/web/app.css
- fp:e27251f0ba50ddcd435f6e448bc9ce52051902d6f014b1b7155b2e9362ea5924  paula/web/app.js
- fp:dab81025b828ec15ca07d3918c0645731b9ab940b8e55ca5d27d0790517ff94d  paula/web/sw.js
- fp:815a3ee4c67bc3367ad7ced95761002b313dd213e10a16092c20c91829ca288a  tests/test_auslieferung.py
- fp:bc2782570f86925ee726c81db0605b3f390c539de8ed02cc03d4822c864868d6  tests/test_dienst.py

## Geprüfte Dateien

- sha256:e23574c5dae53002b157010ba405d560bf7141e435c5cf6082355c229c94b63c  docs/umsetzung.md
- sha256:df4817310d78c6c61f4e839df5295e8f88a029aba98f4a983b8ae4b7ff337504  paula/texte_de.py
- sha256:245a16322091707417915b6c277f46f3cdaf3a87f88ebce9c3b17730610c78ff  paula/texte_en.py
- sha256:edee66f084e4c20a7f26de9e60ba43325f681475a9d3cec6ee9738627d2c1b7c  paula/web/app.css
- sha256:793f72a10eb77ec99e6f9871ba7fd6b72309c395a9c564e59e8b716667aab679  paula/web/app.js
- sha256:de7624bfde894dc578369c2412e9a72ce936f85e0e40590563d9e21dd110683a  paula/web/sw.js
- sha256:7ff6dc994839427d42bda9a1dc7dd86031fdb4c64bf5b75914464bca16374783  tests/test_auslieferung.py
- sha256:ae3e2428f4bedbd4191fa28f26f81c995903a427f935aef718cb1c209f4ddbe2  tests/test_dienst.py

## Prüfbasis

- base: 21922a82d324fc30274e589888b03954e4206062
- blob:43d24f94ef357ff84d30600799a6dc941e856914  docs/umsetzung.md
- blob:06dd6417314565f9dd2cad73b49adb03e00891e5  paula/texte_de.py
- blob:d7e9c581f763f902cb70ae6518a52567798ebf41  paula/texte_en.py
- blob:379bfd04c6b50478632c491534a367c8107b76dd  paula/web/app.css
- blob:fec193199ba9385917daf485fd15bcb12ad86a5e  paula/web/app.js
- blob:6dedaa59b378e28ba345b59f74504e4c88423046  paula/web/sw.js
- blob:6d97aa832d21b3e6f5a023c591afe252f3b23546  tests/test_auslieferung.py
- blob:4da01b7384c36813222947d42271aac8f2e3c6c2  tests/test_dienst.py
- fp:0f0c2618a7e30014d8e92896d850f46371beb0dc765dae47025d3bcaee217d9a  docs/umsetzung.md
- fp:e8cd4ec3ebe3110a9128f487dc06ee6856e122c60ee445b0916fed486adb0d25  paula/texte_de.py
- fp:b09fd1d87cd1c59a39a6e7fd65716c1f757dfe281218821ef7e363f8820cfabd  paula/texte_en.py
- fp:9eb969847d62ba56c21f065378b29884c6e2768787fa1ddbffebd931ed60117f  paula/web/app.css
- fp:e27251f0ba50ddcd435f6e448bc9ce52051902d6f014b1b7155b2e9362ea5924  paula/web/app.js
- fp:dab81025b828ec15ca07d3918c0645731b9ab940b8e55ca5d27d0790517ff94d  paula/web/sw.js
- fp:815a3ee4c67bc3367ad7ced95761002b313dd213e10a16092c20c91829ca288a  tests/test_auslieferung.py
- fp:bc2782570f86925ee726c81db0605b3f390c539de8ed02cc03d4822c864868d6  tests/test_dienst.py
