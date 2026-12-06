# Adversary Dialog — installieren-hinweis
Spec: docs/specs/feature/installieren-hinweis.md
Datum: 2026-12-06 22:24

## Checkliste
- [x] **AC-01 (Wortlaut und Kataloge):** GIVEN beide Kataloge WHEN die Texte gelesen werden THEN haben `texte_de.py` und `texte_en.py` dieselben Schlüssel, die sechs Schlüssel `app.installhinweis.…` haben den Wortlaut der Tabelle, die Texte der Seite „App installieren“ (`app.installieren.…`) sind unverändert, und kein neuer sichtbarer Text steht im Code. Test: `tests/test_auslieferung.py::test_wortlaut_des_installieren_hinweises`.
- [x] **AC-02 (Notiz 2 und Stand):** GIVEN die Kataloge und `tests/notizen_stand.json` WHEN sie geprüft werden THEN hat Notiz 2 in beiden Sprachen den Wortlaut der Tabelle (ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), die Notiznummern laufen lückenlos 1 bis 2, der letzte Schlüssel der Datei ist `STAND_DER_APP` mit dem Wert 2, und der Stand von Notiz 1 (`5715b2adad57b6f8`) steht unverändert mit dem Wert 1 davor. Test: `tests/test_auslieferung.py::test_wortlaut_der_notiz_zum_installieren_hinweis` und die bestehenden `tests/test_auslieferung.py::test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.
- [x] **AC-03 (iPhone, Safari):** GIVEN iPhone-Safari, Ida gewählt, nicht als App, kein Merker WHEN der Plan gezeichnet ist THEN steht unten `#tipp` mit `role="status"`, der Überschrift „Paula plant als App“, dem Text „Unten auf „Teilen“ tippen, dann „Zum Home-Bildschirm“ wählen. Die Schritte stehen auch in den Einstellungen.“ und genau einem Knopf „Verstanden“; „Später“ und „Installieren“ gibt es nicht; ein Tipp auf „Verstanden“ blendet ihn aus. Dasselbe gilt für ein iPad im Computer-Modus (Mac-Safari-Agent mit `MacIntel` und Berührungspunkten). Test: `tests/test_oberflaeche.py::test_hinweis_auf_iphone_und_ipad_in_safari`.
- [x] **AC-04 (Android, Angebot des Browsers):** GIVEN Chromium ohne iPhone-Agenten auf einem Gerät mit Berührungs-Eingabe (Handy: Kontext mit `has_touch=True, is_mobile=True`, `(pointer: coarse)` trifft zu), Ida gewählt, nicht als App WHEN `beforeinstallprompt` eintrifft THEN steht dort „Paula plant als App“ mit „Paula plant liegt dann auf dem Startbildschirm und öffnet sich ohne Adresszeile.“ und den Knöpfen „Später“ und „Installieren“, nicht „Verstanden“; „Installieren“ ruft `prompt()` genau einmal (`window.promptAufrufe === 1`), blendet den Hinweis sofort aus und setzt den Merker, auch wenn `prompt()` ablehnt; „Später“ blendet ihn aus, setzt den Merker und ruft `prompt()` nicht. Test: `tests/test_oberflaeche.py::test_hinweis_bei_angebot_des_browsers_spaeter_und_installieren`.
- [x] **AC-05 (Nie, wo es kein Angebot gibt):** GIVEN Ida gewählt, kein Merker WHEN die Seite gezeichnet ist THEN erscheint der Hinweis nicht (a) in Chromium auf dem Computer ohne `beforeinstallprompt`, (a2) in Chromium auf dem Computer (Maus als Hauptzeiger, Kontext ohne Touch, `(pointer: coarse)` trifft nicht zu), auch wenn `beforeinstallprompt` eintrifft, (b) in Chrome auf dem iPhone (`CriOS`), (c) wenn die Seite als App läuft (`display-mode: standalone`), auch nicht bei iPhone-Safari-Agent und auch nicht, wenn `beforeinstallprompt` eintrifft, (d) wenn der Merker gesetzt ist, auch nicht bei eintreffendem `beforeinstallprompt`. Test: `tests/test_oberflaeche.py::test_hinweis_erscheint_nie_ohne_angebot_als_app_oder_nach_merker`.
- [x] **AC-06 (Erst nach der Namenswahl):** GIVEN iPhone-Safari, noch kein Name gewählt WHEN der Dialog „Wer bist du?“ offen ist THEN ist der Hinweis nicht da; nach der Wahl von „Ida“ und dem Schließen des Dialogs erscheint er. Test: `tests/test_oberflaeche.py::test_hinweis_kommt_erst_nach_der_namenswahl`.
- [x] **AC-07 (`beforeinstallprompt` spät oder nie):** GIVEN Chromium, Ida gewählt, der Plan ist gezeichnet WHEN `beforeinstallprompt` erst nach Sekunden eintrifft THEN ist der Hinweis bis dahin nicht da und erscheint mit dem Ereignis (kein Aufblitzen, keine leere Zeile); trifft es nie ein, bleibt er weg; löst nach dem Erscheinen `appinstalled` aus, verschwindet er ohne Merker (nach dem Neuladen und neuem Ereignis ist er wieder da). Test: `tests/test_oberflaeche.py::test_hinweis_bei_spaetem_oder_ausbleibendem_angebot`.
- [x] **AC-08 (Einmal je Gerät, über alle Events):** GIVEN der Hinweis ist erschienen WHEN die Person (a) „Verstanden“, „Später“ oder „Installieren“ tippt THEN steht in `localStorage` `paula.installhinweis` der Wert `1`, der Hinweis ist nach dem Neuladen und nach dem Wechsel in ein zweites Event (anderer Schlüssel, Name dort gewählt) nicht mehr da; (b) nichts tippt THEN ist der Merker nicht gesetzt und der Hinweis erscheint nach dem Neuladen wieder. Test: `tests/test_oberflaeche.py::test_merker_gilt_fuers_geraet_und_wird_erst_beim_tippen_gesetzt`.
- [x] **AC-09 (Offener Dialog und Schnellfeld):** GIVEN der Hinweis ist sichtbar WHEN (a) ein Eintrag geöffnet wird (Formular offen) THEN ist er verborgen und nach dem Schließen wieder da; (b) im Schnellfeld Text steht THEN ist er verborgen und wieder da, sobald das Feld geleert ist; in beiden Fällen ohne Merker; ebenso erscheint er nicht, solange beim Start schon ein Dialog oder ein angefangenes Schnellfeld da ist. Test: `tests/test_oberflaeche.py::test_hinweis_weicht_offenem_dialog_und_angefangenem_schnellfeld`.
- [x] **AC-10 (Vorrang des Versions-Hinweises):** GIVEN eine Version „Lamm-Lampe“ wartet (Fixture `versionen`, mit gefälschtem iPhone-Safari-Agenten und gewählter Ida) WHEN der Plan gezeichnet ist THEN ist `#neu` sichtbar und `#tipp` verborgen, ohne Merker; ein Beobachter über die ganze Zeit (`MutationObserver` mit Zähler) hat nie beide sichtbar gesehen, auch nicht, wenn der Versions-Hinweis erst erscheint, während `#tipp` schon sichtbar ist (dann verschwindet `#tipp` im selben Schritt); nach „Später“ beim Versions-Hinweis erscheint `#tipp`, und `#neu` bleibt bis zum Neuladen verborgen. Test: `tests/test_oberflaeche.py::test_hinweis_und_versions_hinweis_nie_zugleich` (Chromium und WebKit).
- [x] **AC-11 (Merker nicht schreibbar):** GIVEN `localStorage.setItem` für `paula.installhinweis` wirft (privater Modus, per Init-Skript) WHEN die Person „Verstanden“ tippt THEN ist der Hinweis ohne Skriptfehler weg und bleibt bis zum Neuladen weg und kommt dann wieder; wirft schon `getItem`, gilt der Merker als nicht gesetzt und die Seite läuft ohne Fehler. Test: `tests/test_oberflaeche.py::test_hinweis_ohne_schreibbaren_speicher_ohne_fehler`.
- [x] **AC-12 (Seite „App installieren“ wie heute):** GIVEN `beforeinstallprompt` ist eingetroffen und die Person hat „Installieren“ im Hinweis getippt WHEN sie danach in den Einstellungen „App installieren“ öffnet THEN steht dort wie heute (nach verbrauchtem `einbau`, Chromium) „Im Menü des Browsers gibt es dafür „App installieren“ oder „Zum Startbildschirm hinzufügen“.“, kein Knopf „Jetzt installieren“, `prompt()` wurde insgesamt einmal gerufen; auf iPhone-Safari stehen dort nach „Verstanden“ weiter die drei Schritte; und GIVEN der Hinweis steht noch, WHEN die Person in den Einstellungen „Jetzt installieren“ tippt, THEN ist `prompt()` einmal gerufen, und der Hinweis erscheint nach dem Schließen des Dialogs nicht mehr (`einbau` ist leer). Test: `tests/test_oberflaeche.py::test_seite_app_installieren_funktioniert_nach_dem_hinweis_wie_heute`.
- [x] **AC-13 (Englisch):** GIVEN Idas Sprache ist Englisch (`planer.person_aendern(…, {"sprache": "en"})`, Neuladen) WHEN der Hinweis erscheint THEN lauten die Texte auf dem iPhone „Paula plant as an app“, „Tap “Share” at the bottom, then choose “Add to Home Screen”. The steps are also in the settings.“ und „Got it“, bei Angebot des Browsers „Paula plant then sits on the home screen and opens without an address bar.“, „Later“ und „Install“. Test: `tests/test_oberflaeche.py::test_hinweis_auf_englisch`.
- [x] **AC-14 (Zugänglich, hell und dunkel):** GIVEN der Hinweis auf dem iPhone und bei Angebot des Browsers, je hell und dunkel (`emulate_media`), auf Handybreite WHEN geprüft THEN hat `#tipp` `role="status"`; „Verstanden“, „Später“ und „Installieren“ sind mindestens 44 px hoch; axe meldet keinen Verstoß gegen `color-contrast` (Muster `axe(seite, …)`); die Seite rollt nicht seitlich (`kein_seitliches_rollen`); im HTML von `#tipp` steht kein `style="…"`. Test: `tests/test_oberflaeche.py::test_hinweis_zugaenglich_hell_und_dunkel` (Chromium, Parameter hell und dunkel) und `tests/test_auslieferung.py` (bestehende Prüfung auf `style=`).
- [x] **AC-15 (Überdeckt nichts):** GIVEN der Hinweis (iPhone-Text und englischer Text) WHEN er in 390 × 844 px und in 390 × 560 px angezeigt wird THEN liegt seine Oberkante nicht über der Unterkante von `header.top`, seine Unterkante nicht unter der Oberkante des Plus-Knopfes `#fab` (sichtbar) und nicht unter dem Fenster, und beide Knöpfe bzw. „Verstanden“ sind anklickbar (ein Tipp klappt ihn weg, der Plus-Knopf öffnet danach das Formular). Test: `tests/test_oberflaeche.py::test_hinweis_ueberdeckt_plus_knopf_und_kopfzeile_nie`.
- [x] **AC-16 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` gelesen wird THEN steht dort der neue Abschnitt „Hinweis „Paula plant als App“ (Issue #26)“ samt Zeile in der Paketliste mit: den Bedingungen („fällig“, Safari-Prüfung, Angebot des Browsers, nicht als App), der Reihenfolge gegenüber dem Versions-Hinweis (nur sichtbar, wenn `#neu` nicht sichtbar ist; nach „Später“ darf er erscheinen), dem Merker (`paula.installhinweis`, gilt fürs Gerät, gesetzt beim Tippen, `try/catch`), dem Zurückhalten bei Dialog und Schnellfeld, dem einmaligen `prompt()`, der unveränderten Seite „App installieren“, den Texten und der Notiz 2, den Testkniffen (gefälschter User-Agent, nachgestelltes `beforeinstallprompt`) und der Regel, dass am Computer (Maus als Hauptzeiger) nie ein Hinweis erscheint, auch wenn Chrome oder Edge `beforeinstallprompt` melden. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Dialog

### Runde 1
**Adversary:** Beweise selbst beschafft. Zielreihe `-k "tipp or hinweis or install"`: 60 passed (`adversary-test-run.txt`); `tests/test_auslieferung.py` und `tests/test_dienst.py` vollständig: 67 passed (`adversary-test-run-auslieferung-dienst.txt`). Dazu eigene Gegenproben im echten Chromium gegen den Dienst mit erfundenen Daten (Wegwerf-Skript außerhalb des Repos; Ausgabe in `adversary-probe-output.txt`). Meine Skriptdatei zog beim ersten Lauf versehentlich die ganze Reihe mit ein: 221 passed, 1 failed (mein eigener Probe-Aufruf `tippZeigen()`, das im Modul nicht global ist, kein Fehler der App).

Prüfung der „erscheint nie“-Fälle: `test_hinweis_erscheint_nie_ohne_angebot_als_app_oder_nach_merker` (tests/test_oberflaeche.py:4494) beginnt mit einer Gegenprobe (iPhone-Safari und Android mit Angebot zeigen den Hinweis), jeder Fall wartet über `hinweis_weg` (prüft `#tipp` existiert, count 1, und ist verborgen) und der Beobachter meldet `gesehen == 0`. Das „nie“ besteht also nicht von selbst.

Confirmation:
  AC: AC-01
  Code reference: paula/texte_de.py:170
  Evidence: Sechs Schlüssel `app.installhinweis.…` Zeilen 170 bis 175 (de), `paula/texte_en.py:169` ff. (en) mit dem Wortlaut der Spec-Tabelle; `tests/test_auslieferung.py:783` und die Prüfung „Kataloge gleich“ laufen grün (67 passed). Sichtbare Texte kommen im Browser nur über `t(...)` (app.js:1351 bis 1355).
  Status: CONFIRMED

Confirmation:
  AC: AC-02
  Code reference: paula/texte_en.py:166
  Evidence: Notiz 2 (de Zeilen 167 bis 169, en 166 bis 168) ein Satz mit zwei Punkten; `tests/notizen_stand.json` hat `5715b2adad57b6f8: 1` unverändert, danach `704385525365e45c: 2`; `tests/test_auslieferung.py:814` und `test_dienst.py` (`test_jede_app_version_hat_eine_notiz`) grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-03
  Code reference: paula/web/app.js:1340
  Evidence: `tippFaellig()` verlangt `istApple() && istSafari()` (Zeile 872 und 1336); `index.html` hat `#tipp` mit `role="status"`. Probe: iPhone-Safari 390×844 zeigt Titel, Text, genau „Verstanden“ (Screenshot `adversary-screenshot.png`); iPad-Fall (MacIntel, 5 Berührungspunkte) im Test 4436 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-04
  Code reference: paula/web/app.js:1480
  Evidence: `tippInstallieren.onclick` leert `einbau`, setzt den Merker, blendet aus, ruft danach einmal `prompt()` im `try/catch`. Test 4460 prüft `promptAufrufe`, Ablehnung und Werfen. Android-Variante in meiner Probe (alle Größen) zeigt „Später“ und „Installieren“ (Breiten 73 und 103 px, Höhe 44).
  Status: CONFIRMED

Confirmation:
  AC: AC-05
  Code reference: paula/web/app.js:1342
  Evidence: `angebot` ist nur `einbau ? matchMedia('(pointer: coarse)').matches : istApple() && istSafari()`; `CriOS` ist in `istSafari` ausgeschlossen; `alsApp` und Merker brechen in Zeile 1341 ab. Eigene Probe: Computer-Agent mit `beforeinstallprompt` bei 1280×900 und bei 820×1100: Hinweis nicht sichtbar. Gegenprobe vorhanden (siehe oben).
  Status: CONFIRMED

Confirmation:
  AC: AC-06
  Code reference: paula/web/app.js:1341
  Evidence: `!st.ich || !ichPerson()` und `eingabeOffen()` (Dialog offen) halten ihn zurück; `dlg` `close` ruft `neueVersionZeigen()` (Zeile 1488). Eigene Probe, zweites Event ohne Namen: bei offenem „Wer bist du?“ nicht sichtbar, nach der Wahl sichtbar (ohne Merker), mit Merker auch nach der Wahl nicht.
  Status: CONFIRMED

Confirmation:
  AC: AC-07
  Code reference: paula/web/app.js:941
  Evidence: Der `beforeinstallprompt`-Handler ruft `neueVersionZeigen()`, der `appinstalled`-Handler (942) leert `einbau` ohne Merker. Test 4544 prüft 2,5 s Wartezeit ohne Aufblitzen (`gesehen == 0`), erstes Einblenden vollständig, `appinstalled` blendet ohne Merker aus.
  Status: CONFIRMED

Confirmation:
  AC: AC-08
  Code reference: paula/web/app.js:1335
  Evidence: Merker `paula.installhinweis` ohne Event-Schlüssel (Gerät); `tippMerken` (1338) wird nur in den Klick-Handlern 1479 und 1480 gerufen, nicht beim Einblenden. Test 4567 deckt Neuladen und zweites Event ab; meine Probe P4 bestätigt das Verhalten im zweiten Event.
  Status: CONFIRMED

Confirmation:
  AC: AC-09
  Code reference: paula/web/app.js:1342
  Evidence: `eingabeOffen()` (Zeile 1294) prüft `dlg.open` und gefüllte `.quick`; `zeigen()` (551) ruft `neuVerbergen()` nach `showModal()`; `input` am Schnellfeld (1489) baut neu. Test 4618 grün. Eine Eingabe nur aus Leerzeichen zählt nicht als angefangen (`trim()`), siehe F001.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: paula/web/app.js:1389
  Evidence: `#neu.hidden = false` und `tippZeigen()` stehen im selben synchronen Schritt (1388 bis 1389); `tippFaellig` verlangt `$('#neu').hidden` (1343) und `w.notizen !== undefined` (1345). Test 4662 (Chromium und WebKit) mit MutationObserver: `beide == 0`. Nach „Später“ (`spaeter`) bleibt `#neu` verborgen und `#tipp` erscheint.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: paula/web/app.js:1337
  Evidence: `tippGemerkt` und `tippMerken` fangen jede Ausnahme; `tippErledigt` hält bis zum Neuladen. Eigene Probe P5: `setItem` wirft: nach Tipp und nach Dialog auf und zu bleibt er weg, `pageerror` leer; `getItem` wirft: Hinweis sichtbar, nach Tipp weg, keine Fehler.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: paula/web/app.js:941
  Evidence: Der Diff ändert die Funktion `installieren()` und ihre Seite nicht; nur die beiden Ereignis-Handler rufen zusätzlich `neueVersionZeigen()`. Test 4825 grün (Seite nach „Installieren“ im Hinweis; „Jetzt installieren“ bei stehendem Hinweis).
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: paula/web/app.js:1351
  Evidence: Texte über `t('installhinweis.…')` in der Sprache der Person; Test 4870 grün; meine Probe `iphone-en` zeigt den englischen Hinweis ohne Verstoß gegen Lage und Größe (Knopf „Got it“ 67 px breit, 44 px hoch).
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: paula/web/index.html:52
  Evidence: `#tipp` mit `role="status"`, kein `style=`. Eigene Maße in Hell und Dunkel (alle 18 Fälle der Probe): Tippflächen 44 px hoch, kein seitliches Rollen; Kontrast und axe prüft Test 4892 (grün).
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: paula/web/app.js:1348
  Evidence: Gestaltung über die Klasse `.neu` (app.css:380 bis 390, unverändert), am Handy 88 px über Fensterunterkante. Eigene Maße 320×568, 390×560 und 390×844, iPhone, Android und Englisch, hell und dunkel: Oberkante größer als Unterkante der Kopfzeile, Unterkante kleiner gleich Oberkante des Plus-Knopfes, jeder Knopf trifft sich selbst; Tipp auf Plus öffnet danach das Formular. Android-Tablet 1280×800: Plus-Knopf ausgeblendet, Hinweis ganz im Fenster.
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: paula/web/app.js:1340
  Evidence: `docs/umsetzung.md` Zeile 22 (Paketliste) und der Abschnitt ab Zeile 138 nennen Bedingungen, Reihenfolge, Merker, Zurückhalten, einmaliges `prompt()`, Seite „App installieren“, Texte und Notiz 2, Testkniffe und die Computer-Regel. Von Hand gelesen.
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:1349
  Description: `tippZeigen()` setzt Titel, Text und Knöpfe bei jedem Aufruf neu, auch wenn `#tipp` schon sichtbar ist. Gemessen: ein erneutes `neueVersionZeigen()` (z. B. `appinstalled` oder ein zweites `beforeinstallprompt`) erzeugt 5 Text-Mutationen; jedes Leerzeichen im Schnellfeld (zählt wegen `trim()` nicht als angefangen) ebenfalls 5. Das 4-Sekunden-Nachziehen des Plans löst nichts aus (0 Mutationen in 13 s).
  Spec requirement: AC-14 — zugänglicher Hinweis mit `role="status"`
  Conflict: Ein Vorleseprogramm könnte den Hinweis bei Leerzeichen-Eingaben im Schnellfeld erneut ansagen; im Alltag selten und folgenlos.
  Remediation: Texte nur setzen, wenn `#tipp` verborgen ist oder der Wert abweicht.

### Runde 2
**Adversary:** Randfälle gebohrt, jeweils gemessen.
(1) Anmeldung des Service Workers hängt ewig (`register()` liefert nie): Hinweis nach 6 s weiterhin nicht sichtbar (Probe P1), `helferFest` bleibt `false` (app.js:1291, 1341). Keine Zeitgrenze. Bewertung: kein Defekt: `register()` löst in der Praxis sofort ein, scheitert oder der Dienst fehlt (alle drei Fälle sind abgedeckt: Zeilen 1291, 1458, 1476; Test 4771); das Aussetzen für eine Sitzung ist harmlos, der Merker bleibt ungesetzt, nächster Start zeigt ihn.
(2) Version erst nach dem Laden gefunden: Hinweis steht, bis der Versions-Hinweis kommt, und weicht im selben Schritt (app.js:1388 bis 1389); nach „Später“ am Versions-Hinweis kommt er zurück (`spaeter` hält `#neu` verborgen, Zeile 1371), ohne Merker. Nie beide zugleich: Test 4662 mit MutationObserver, Chromium und WebKit, `beide == 0`. Kein Defekt, so von der Spec verlangt.
(3) Wiederholtes Ansagen: Der Plan wird alle 4 s nachgezogen, das baut `#tipp` nicht neu (0 Mutationen in 13 s, auch nicht bei `focus`, `visibilitychange`, `online` und Dialog auf und zu: 5 Mutationen je Dialog-Schließen, aber da war er verborgen). Gleicher Text wird aber bei jedem `neueVersionZeigen()` als neuer Text-Knoten gesetzt, solange er sichtbar ist: nur bei Leerzeichen-Eingabe und doppelten Browser-Ereignissen. Kein Defekt im Alltag, F001 (LOW).
(4) Zweites Event auf demselben Gerät: Merker gilt; bei „Wer bist du?“ kein Hinweis, nach der Wahl ohne Merker Hinweis, mit Merker keiner (Probe P4). Kein Defekt.
(5) Privater Modus: kein Fehler, Hinweis für diese Sitzung weg (Probe P5). Kein Defekt.
(6) Computer mit Maus nie, auch mit `beforeinstallprompt` (1280×900 und 820×1100); Android-Tablet breit (1280×800, Berührung) ja (Probe P6). Kein Defekt.
(7) 320×568 und 390×844, hell und dunkel: überdeckt weder Kopfzeile noch Plus-Knopf, kein seitliches Rollen, 44 px Höhe (Probe P7, 18 Fälle, alle OK). Kein Defekt.
(8) Seite „App installieren“ unverändert (Diff, Test 4825). Kein Defekt.
(9) Notiz 2 und `notizen_stand.json` stimmen mit der App überein (Tests grün). Kein Defekt.
Weitere Randfälle ohne Befund: Chrome auf iPad (`CriOS`) bleibt ausgeschlossen; Mac-Safari ohne Berührung (`maxTouchPoints` 0) zeigt keinen Hinweis; `getItem` wirft: Seite läuft fehlerfrei.
**Implementierer:** Kein Entwickler erreichbar; Gegenbeweise stammen aus den Tests und den Proben oben.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**
Alle 16 Punkte bewiesen, ein Befund der Stufe LOW (F001), kein Defekt gegen die Spec.

## Geprüfte Dateien

- sha256:333b169d21d4a34d02ac2ba8478669e7117d75f6dd9ab21d2da955184af4344c  paula/texte_de.py
- sha256:2261dedd35d159ae8f9040bfc69cc0b7346988e759e812df73bcefbc98064631  paula/texte_en.py
- sha256:400559fb4de383dbeafe896f85d2c93494eef25f0a721c8cb3a5bce7b0664fed  paula/web/app.js
- sha256:7b231db6d2a4291b5fbbafa4e74dca514d6ed16218ed95b5a564b3b61526e1a9  paula/web/index.html

## Prüfbasis

- base: a692f84fccb9cc0ade92d9b05afd072e900ed3f5
- blob:de141bcc8282ac31eca942a9fd662e1c570ffaf2  paula/texte_de.py
- blob:51efd900918e63afa2b6cc602383cf607b293f54  paula/texte_en.py
- blob:78872d5277687f79d521b8db6bde532d4fbf728f  paula/web/app.js
- blob:51e785cc7a6ddc0baee668fd0efa1ca6aa700b86  paula/web/index.html
- fp:b37c0d66c33b29c6b4d17078d90c982f2b035ffa5d94732b0fd7ce91c5c584cf  paula/texte_de.py
- fp:635983223fb0d1de207b4be2b53e60d65f61b6570f043416046a155ee5889d36  paula/texte_en.py
- fp:6f16ba16119d152588d145b3ec625ca4238a1084d2229af6ea2a608a757ab1a2  paula/web/app.js
- fp:56b4e5658c3e54802a0da2815be5b0a5db15426d4eb4b805714d3c35d66514f3  paula/web/index.html

## Geprüfte Dateien

- sha256:333b169d21d4a34d02ac2ba8478669e7117d75f6dd9ab21d2da955184af4344c  paula/texte_de.py
- sha256:2261dedd35d159ae8f9040bfc69cc0b7346988e759e812df73bcefbc98064631  paula/texte_en.py
- sha256:400559fb4de383dbeafe896f85d2c93494eef25f0a721c8cb3a5bce7b0664fed  paula/web/app.js
- sha256:7b231db6d2a4291b5fbbafa4e74dca514d6ed16218ed95b5a564b3b61526e1a9  paula/web/index.html

## Prüfbasis

- base: a692f84fccb9cc0ade92d9b05afd072e900ed3f5
- blob:de141bcc8282ac31eca942a9fd662e1c570ffaf2  paula/texte_de.py
- blob:51efd900918e63afa2b6cc602383cf607b293f54  paula/texte_en.py
- blob:78872d5277687f79d521b8db6bde532d4fbf728f  paula/web/app.js
- blob:51e785cc7a6ddc0baee668fd0efa1ca6aa700b86  paula/web/index.html
- fp:b37c0d66c33b29c6b4d17078d90c982f2b035ffa5d94732b0fd7ce91c5c584cf  paula/texte_de.py
- fp:635983223fb0d1de207b4be2b53e60d65f61b6570f043416046a155ee5889d36  paula/texte_en.py
- fp:6f16ba16119d152588d145b3ec625ca4238a1084d2229af6ea2a608a757ab1a2  paula/web/app.js
- fp:56b4e5658c3e54802a0da2815be5b0a5db15426d4eb4b805714d3c35d66514f3  paula/web/index.html
