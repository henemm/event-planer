# Adversary Dialog — aktualisieren-in-einstellungen
Spec: docs/specs/feature/aktualisieren-in-einstellungen.md
Datum: 2026-12-06 18:39

## Checkliste
- [x] **AC-01 (Versionsblock und Ruhezustand):** GIVEN Ida öffnet die Einstellungen in einem Browser mit Service Worker WHEN die Seite steht und nichts wartet THEN steht unter der Versionszeile `#version` eine Statuszeile `#versionStatus` (leer) und der aktive Knopf „Auf Neueres prüfen“ (englisch „Check for newer version“). Test: `tests/test_oberflaeche.py::test_einstellungen_zeigen_den_knopf_auf_neueres_pruefen` (Chromium und WebKit).
- [x] **AC-02 (Ohne Service Worker kein Block):** GIVEN ein Browser ohne `navigator.serviceWorker` WHEN Ida die Einstellungen öffnet THEN steht dort nur die Versionszeile wie bisher, weder Knopf noch Statuszeile, und es gibt keinen Skriptfehler. Test: `tests/test_oberflaeche.py::test_einstellungen_ohne_service_worker_ohne_block` (Chromium, Service Worker per Init-Skript entfernt).
- [x] **AC-03 (Prüfung läuft, Knopf gesperrt):** GIVEN `sw.js` wird um 3 Sekunden verzögert WHEN Ida „Auf Neueres prüfen“ tippt THEN steht sofort „Prüfe …“ in der Statuszeile und der Knopf ist gesperrt (`disabled`), bis das Ergebnis da ist; danach ist er wieder aktiv. Test: `tests/test_oberflaeche.py::test_pruefen_sperrt_den_knopf_und_meldet_pruefe` (Chromium und WebKit).
- [x] **AC-04 (Nichts Neues, genau zwei Anfragen):** GIVEN keine neue Version WHEN Ida einmal tippt THEN fragt die Seite `sw.js` genau zweimal an (die zweite Prüfung nach Frieda #705), danach ist kein Helfer `installing` oder `waiting`, die Statuszeile lautet „Aktuell: Es gibt keine neuere Version.“ und der Knopf heißt weiter „Auf Neueres prüfen“. Test: `tests/test_oberflaeche.py::test_pruefen_ohne_fund_fragt_zweimal_und_meldet_aktuell` (Chromium und WebKit; Friedas Fall 2).
- [x] **AC-05 (Fund bei der ersten Prüfung):** GIVEN die neue Version „Lamm-Lampe“ ist ausgeliefert WHEN Ida tippt THEN erscheint nach höchstens 15 Sekunden „Neue Version verfügbar: Lamm-Lampe“ und der Knopf heißt „Aktualisieren“, und `sw.js` wurde genau einmal angefragt (keine zweite Prüfung, wenn schon etwas installiert wird); während des Ladens stand „Neue Version wird geladen …“ bei gesperrtem Knopf. Test: `tests/test_oberflaeche.py::test_pruefen_findet_neue_version_mit_einer_anfrage` (Chromium und WebKit; Friedas Fall 4).
- [x] **AC-06 (Zusammengelegte Prüfung, #705):** GIVEN `sw.js` wird um 3 Sekunden verzögert und der Test löst selbst ein Nachsehen aus, wartet bis `sw.js` angefragt ist, stellt dann die neue Version bereit und nimmt die Verzögerung weg WHEN Ida danach den Knopf tippt THEN erscheint innerhalb von 30 Sekunden „Aktualisieren“ (die zweite Prüfung hat die neue Version gefunden, obwohl der Browser den Klick mit der laufenden Prüfung zusammengelegt hat), und der Tipp lädt die neue Version. Test: `tests/test_oberflaeche.py::test_zusammengelegte_pruefung_findet_die_neue_version` (Chromium und WebKit; Friedas Fall 1).
- [x] **AC-07 (Bis 90 Sekunden warten):** GIVEN die Installation der neuen Version dauert länger als die Anfrage (Datei des Vorrats verzögert) WHEN Ida tippt THEN bleibt „Neue Version wird geladen …“ mit gesperrtem Knopf stehen, bis der Helfer fertig ist (nicht nur ein paar Sekunden), und endet dann in „Neue Version verfügbar: ‹Wort›“; der Test setzt dafür die Wartezeit der Seite nicht herab, die Verzögerung liegt bei 5 Sekunden. Test: `tests/test_oberflaeche.py::test_pruefen_wartet_auf_das_laden_der_neuen_version` (Chromium).
- [x] **AC-08 (Ohne Netz):** GIVEN der Browser ist ohne Netz (`set_offline`) WHEN Ida tippt THEN gibt es keine Anfrage an `sw.js`, die Statuszeile lautet „Ohne Netz nicht prüfbar.“ und der Knopf ist wieder aktiv. Test: `tests/test_oberflaeche.py::test_pruefen_ohne_netz_meldet_ohne_netz_nicht_pruefbar` (nur Chromium; Friedas Fall 3).
- [x] **AC-09 (Störung):** GIVEN der Dienst antwortet auf `sw.js` mit Fehler 500 (per `monkeypatch` auf die Auslieferung) und es wartet nichts WHEN Ida tippt THEN lautet die Statuszeile „Gerade nicht prüfbar. Bitte später noch einmal.“, der Knopf ist wieder aktiv und es gibt keinen Skriptfehler. Test: `tests/test_oberflaeche.py::test_pruefen_bei_stoerung_meldet_gerade_nicht_pruefbar` (Chromium).
- [x] **AC-10 (Wartet nach „Später“):** GIVEN eine Version „Lamm-Lampe“ wartet, der Hinweis auf dem Plan erschien und Ida tippte „Später“ WHEN sie die Einstellungen öffnet THEN steht dort sofort „Neue Version verfügbar: Lamm-Lampe“ mit dem Knopf „Aktualisieren“ (ohne Prüfung), und der Tipp lädt die neue Version (neuer Helfer „Lamm-Lampe“ läuft, neue Dateien, nur noch deren Vorrat). Test: `tests/test_oberflaeche.py::test_wartende_version_nach_spaeter_in_den_einstellungen_aktualisieren` (Chromium und WebKit).
- [x] **AC-11 (Knopf nach dem Tipp gesperrt):** GIVEN die Einstellungen bieten „Aktualisieren“ WHEN Ida tippt THEN ist der Knopf sofort gesperrt und `uebernehmen` wird genau einmal an den wartenden Helfer geschickt (auch bei einem zweiten schnellen Tipp). Test: `tests/test_oberflaeche.py::test_aktualisieren_in_den_einstellungen_sperrt_den_knopf` (Chromium und WebKit).
- [x] **AC-12 (Offene Einstellungen ziehen nach):** GIVEN die Einstellungen sind offen und es wartet nichts WHEN währenddessen eine neue Version fertig installiert wird (Nachsehen von außen ausgelöst, ohne Tipp auf den Knopf) THEN wechseln Statuszeile und Knopf von selbst auf „Neue Version verfügbar: ‹Wort›“ und „Aktualisieren“; eine laufende eigene Prüfung wird dabei nicht überschrieben, und bei geschlossenen Einstellungen geschieht nichts. Test: `tests/test_oberflaeche.py::test_offene_einstellungen_ziehen_bei_neuer_version_nach` (Chromium und WebKit).
- [x] **AC-13 (Plan-Hinweis unverändert):** GIVEN eine Version wartet WHEN der Hinweis auf dem Plan erscheint und Ida „Später“ tippt THEN ist sein Verhalten wie bisher (nur die vorhandenen Tests des Abschnitts „Neue Version“ gelten unverändert), und „Später“ ändert nichts an Statuszeile und Knopf der Einstellungen (AC-10). Test: `tests/test_oberflaeche.py::test_neue_version_wird_angekuendigt_und_erst_auf_tipp_uebernommen` (bestehend, unverändert grün) und AC-10.
- [x] **AC-14 (Zugänglich, ohne `style=`):** GIVEN die Einstellungen in den Zuständen Ruhe, „Aktuell“ und „Version wartet“ WHEN sie auf Handybreite in hellem und dunklem Aussehen geprüft werden THEN hat die Statuszeile `role="status"`, der Knopf ist mindestens 44 px hoch, axe meldet keinen Kontrastverstoß (vorhandenes Muster `axe(seite, "color-contrast")`), die Seite rollt nicht seitlich (`kein_seitliches_rollen`), und im erzeugten HTML und in `app.js` steht kein `style="…"`. Test: `tests/test_oberflaeche.py::test_versionsblock_zugaenglich_hell_und_dunkel` (Chromium), `tests/test_auslieferung.py` (bestehende Prüfung auf `style=`).
- [x] **AC-15 (Textkatalog, App-Version unberührt):** GIVEN beide Kataloge WHEN sie verglichen werden THEN haben `texte_de.py` und `texte_en.py` genau dieselben Schlüssel, die sechs neuen Schlüssel `app.version.pruefen`, `.pruefe`, `.laedt`, `.aktuell`, `.offline`, `.fehler` haben den Wortlaut der Tabelle oben, die mitbenutzten `app.neu.…` sind unverändert, kein neuer sichtbarer Text steht im Code, Deutsch mit korrekten Umlauten; `sw.js` und `paula/dienst.py` sind unverändert, die App-Version ändert sich wie bisher nur durch die App-Dateien (geänderte `app.js`, `app.css` und Kataloge erzeugen von selbst eine neue Version). Test: `tests/test_auslieferung.py::test_texte_fuer_den_versionsblock_in_beiden_katalogen`.
- [x] **AC-16 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` (Abschnitt „Neue Version ankündigen (Issue #21)“) gelesen wird THEN beschreibt sie den Versionsblock der Einstellungen (Zustände, Prüfung mit zweitem `update()` nach Frieda #705, Warten bis 90 Sekunden, Nachziehen offener Einstellungen, Hinweis auf dem Plan unverändert) und die neuen Tests; `docs/produkt.md` ist nachgezogen, falls dort die Einstellungen beschrieben sind. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Dialog

### Runde 1
**Adversary:** Gelesen: `git diff origin/main -- paula tests` (app.js +48, app.css +5, Kataloge je +6, Tests). Gezielter Lauf `-k "version or neu or pruef or texte or style or auslief"`: 60 passed (Ausgabe `docs/artifacts/aktualisieren-in-einstellungen/adversary-test-run.txt`, davor 29 passed für `-k "version or neu or pruef"`). Jede AC-Test-Zeile wurde gelesen: die Tests setzen den Zustand über den echten Dienst (`helfer_dienst` greift im Dienst ein, nicht im Browser) und prüfen die sichtbare Statuszeile, den Knopf und die Zahl der `sw.js`-Anfragen; `test_aktualisieren_in_den_einstellungen_sperrt_den_knopf` zählt `uebernehmen` am echten `ServiceWorker.postMessage`. Gegenproben im echten Chromium gegen den Dienst mit erfundenen Daten (Wegwerf-Skript außerhalb des Repos):

- Gegenprobe 1, Installation scheitert (Datei `app.css` fehlt in der neuen Version): Knopf getippt, Ergebnis Statuszeile „Aktuell: Es gibt keine neuere Version.“, Knopf aktiv, Helfer weder `installing` noch `waiting`. Es gibt aber eine neuere Version, sie lässt sich nur nicht laden. Code reference: paula/web/app.js:1351
- Gegenprobe 2, Wartezeit abgelaufen (die 90 Sekunden per Init-Skript auf 4 Sekunden gekürzt, Datei des Vorrats 12 Sekunden verzögert): nach Ablauf steht „Aktuell: Es gibt keine neuere Version.“, obwohl der Helfer noch `installing` ist (AC-04 verlangt für „Aktuell“, dass kein Helfer `installing` oder `waiting` ist). Zwölf Sekunden später zieht der Block selbst auf „Neue Version verfügbar: Lamm-Lampe“ nach, nur solange die Einstellungen offen sind. Code reference: paula/web/app.js:1347
- Gegenprobe 3, erstes `update()` scheitert (500), zweites gelingt: „Aktuell“ nach drei Anfragen an `sw.js`. Spec: „Wirft eine `update()` und es wartet nichts, gilt Störung.“ Wörtlich gelesen wäre es Störung; sinnvoll gelesen zählt die letzte, gelungene Prüfung, die `sw.js` frisch gelesen hat. Code reference: paula/web/app.js:1338
- Gegenprobe 4, Versionswort unbekannt (`version`-Nachricht verschluckt): der Block steht beim Öffnen sofort da (0,01 s) mit „Neue Version verfügbar“ ohne Wort, weil `neueVersionZeigen()` das leere Wort schon beim Laden gemerkt hat (`w.version ??=` ist bei `''` nicht null). Die Verzögerung bis 1 Sekunde entsteht nur, wenn jemand die Einstellungen innerhalb von 1 Sekunde nach dem Laden öffnet und der Helfer nicht antwortet. Code reference: paula/web/app.js:1316
- Gegenprobe 5, Anmeldung des Helfers 2,5 s verzögert (Init-Skript): Einstellungen sofort offen, `#versionBlock` zählt 0; nach der Anmeldung erscheint er von selbst mit leerer Statuszeile und „Auf Neueres prüfen“. Umgesetzt wie in der Spec, aber kein Test. Code reference: paula/web/app.js:1366
- Gegenprobe 6, doppeltes Tippen (zwei `click()` unmittelbar) bei `sw.js` um 3 s verzögert, dann Schließen und Wiederöffnen mitten in der Prüfung: insgesamt genau 2 Anfragen an `sw.js`, wiedergeöffneter Block zeigt „Prüfe …“ mit gesperrtem Knopf, am Ende „Aktuell“ im neuen Block, keine Konsolenfehler, kein Skriptfehler. Zweites Wiederöffnen mitten im Lauf: dasselbe, 2 Anfragen. Code reference: paula/web/app.js:1328
- Gegenprobe 7, „Aktualisieren“ getippt, Einstellungen sofort geschlossen und wieder geöffnet (die Seite lädt erst nach 4 s neu): der neue Block hat den Knopf wieder aktiv, ein zweiter Tipp schickt `uebernehmen` ein zweites Mal (Zähler 2). Ursache: `versionBlock()` setzt `k.disabled = !!pruefung`, ohne das Tippen zu kennen. Folge harmlos (der Helfer übernimmt zweimal dasselbe), widerspricht aber „genau einmal“ aus AC-11 in diesem Randfall. Code reference: paula/web/app.js:1324
- Screenshot Handybreite 390×844, hell, ganz nach unten gerollt, Zustand „Version wartet“: `docs/artifacts/aktualisieren-in-einstellungen/adversary-screenshot.png`; Versionszeile, Statuszeile „Neue Version verfügbar: Lamm-Lampe“ und Knopf „Aktualisieren“ voll sichtbar, nichts abgeschnitten, 44 px hoch.
- Kataloge: gleiche Schlüssel und Wortlaut wie Spec. Code reference: paula/texte_de.py:151 und paula/texte_en.py:151; Auslieferung `sw.js` und `paula/dienst.py` ohne Änderung im Diff.

Frühe Übereinstimmung wird nicht unterstellt: AC-04 und AC-07 sind durch Gegenprobe 1 und 2 nicht erledigt.
**Implementierer:** Kein Implementierer verfügbar (Anweisung des Auftraggebers); Rückfragen offen.

### Runde 2
**Adversary:** Randfälle vertieft.

Bewertung der fünf Punkte (Defekt ja/nein, gemessen an Spec und dem, was eine Person liest):
1. Nach 90 Sekunden Ladezeit oder gescheiterter Installation meldet die Statuszeile „Aktuell: Es gibt keine neuere Version.“: **Defekt ja** (Finding F001). Die Aussage ist falsch: es gibt eine neuere Version. Bei der Wartezeit ist der Helfer sogar noch `installing`, was AC-04 für „Aktuell“ ausschließt. Beim Zeitablauf korrigiert sich der Block selbst, wenn die Installation später fertig wird und die Einstellungen offen sind; bei gescheiterter Installation bleibt die falsche Aussage stehen, bis man neu tippt. Abhilfe: nach dem Warten, wenn `helfer.installing` noch gesetzt ist oder der Helfer `redundant` wurde, `version.fehler` melden statt `version.aktuell`.
2. Erstes `update()` scheitert, zweites gelingt, Meldung „Aktuell“: **kein Defekt**. Das gelungene zweite `update()` hat `sw.js` frisch gelesen, die Aussage stimmt. Die Spec ist wörtlich uneindeutig („Wirft eine `update()` … gilt Störung“); die Umsetzung entscheidet sich für das letzte Ergebnis, was für die Person richtig ist. Empfehlung: Spec-Satz klarstellen, kein Code.
3. Versionswort unbekannt, Block bis 1 Sekunde verzögert: **kein Defekt**, LOW. Tritt nur auf, wenn die Einstellungen innerhalb einer Sekunde nach dem Laden geöffnet werden und der wartende Helfer nicht antwortet; sonst steht das Wort schon (Gegenprobe 4). Der Block erscheint dann mit „Neue Version verfügbar“ ohne Wort, wie im Hinweis auf dem Plan (`neu.da_ohne`).
4. Helfer meldet sich erst nach dem Öffnen an, umgesetzt ohne Test: **Defekt ja, LOW** (Finding F003, fehlender Test). Das Verhalten stimmt (Gegenprobe 5), aber nichts hält es fest; wer `versionBlock()` im `register`-Zweig streicht, bekommt keinen roten Test. Die Spec nennt den Fall ausdrücklich.
5. Doppeltes schnelles Tippen und Schließen/Öffnen während der Prüfung: **kein Defekt** (Gegenprobe 6): genau zwei `sw.js`-Anfragen, keine zwei parallelen Prüfungen, kein Schreiben in einen verschwundenen Block (`offen?.art`-Wache in Zeile 1317), keine Konsolenfehler. Ein verwandter Randfall bei „Aktualisieren“ ist F002 (LOW, Gegenprobe 7).

Prüfung der Tests auf Nutzen: AC-03, AC-04, AC-05, AC-06, AC-08, AC-09, AC-11, AC-12 prüfen die sichtbaren Texte und die echte Anfragezahl gegen einen echten Dienst; kein Test stellt sich das Ergebnis selbst her. Lücke: kein Test für Zeitablauf oder gescheiterte Installation (Folge: F001 blieb unentdeckt) und keiner für spät angemeldeten Helfer (F003).
**Implementierer:** Kein Implementierer verfügbar.


### Runde 3 (Nachprüfung des Fixes cb8e70d)
**Adversary:** Gelesen: `git show cb8e70d -- paula tests`. Eigene Gegenproben im echten Browser (Wegwerf-Skript außerhalb des Repos, erfundene Daten, Chromium und WebKit, gegen den echten Dienst), 7 passed:

- F001 behoben, Fall gescheitertes Laden (diesmal `app.js` statt `app.css` fehlt): Statuszeile „Gerade nicht prüfbar. Bitte später noch einmal.“, Knopf frei, in der mitgeschriebenen Zustandsfolge kommt „Aktuell“ nie vor. Code reference: paula/web/app.js:1353
- F001 behoben, Fall Zeitablauf (Wartezeit auf 2 s gekürzt, Datei des Vorrats 6 s verzögert): nach Ablauf „Gerade nicht prüfbar“, Knopf frei; wird die Installation fertig, wechselt der Block von selbst auf „Neue Version verfügbar: Lamm-Lampe“ mit „Aktualisieren“; „Aktuell“ nie dazwischen. Code reference: paula/web/app.js:1351
- Gegenprobe Normalfall (keine neue Version): weiter „Aktuell: Es gibt keine neuere Version.“, Knopf frei (Chromium und WebKit). Der Zweig `version.aktuell` bleibt erreichbar, weil `w` nur gesetzt ist, wenn überhaupt etwas installiert wurde.
- F002 behoben: Tipp auf „Aktualisieren“, Einstellungen schließen und öffnen: Knopf gesperrt (`disabled`), ein erzwungenes `click()` schickt `uebernehmen` nicht ein zweites Mal (Zähler 1). Code reference: paula/web/app.js:1324
- Nebenwirkung bewertet: Wer „Aktualisieren“ im Hinweis auf dem Plan tippt und bis zum Neuladen die Einstellungen öffnet, sieht dort „Neue Version verfügbar: Lamm-Lampe“ mit gesperrtem Knopf (Chromium und WebKit, `uebernehmen` ging genau einmal hinaus). Das ist stimmig: Die Übernahme läuft bereits, die Seite lädt innerhalb von 4 Sekunden neu, und ein zweiter Tipp hätte nichts Neues ausgelöst. Kein Defekt.
- F003 behoben: `test_block_erscheint_wenn_der_helfer_sich_nach_dem_oeffnen_anmeldet` hält `register` per Init-Skript zurück, prüft vor der Anmeldung `#versionBlock` = 0 (damit der Test nicht von selbst grün ist) und danach Block, Knopftext „Auf Neueres prüfen“, aktiv, Statuszeile leer. Er prüft das Richtige; er schlägt fehl, wenn `versionBlock()` im `register`-Zweig fehlt (Aufruf in Zeile 1370). Code reference: paula/web/app.js:1370
- Neue Tests zu F001 (`test_pruefen_bei_gescheitertem_laden_meldet_nicht_aktuell`, `test_pruefen_nach_ablauf_der_wartezeit_meldet_nicht_aktuell`) lesen die Zustandsfolge mit und verlangen, dass „Aktuell“ nie vorkommt; der zweite kürzt nur den 90-s-Wecker.
- Regression: gezielter Lauf `-k "version or neu or pruef"` plus `tests/test_auslieferung.py`, Ausgabe `docs/artifacts/aktualisieren-in-einstellungen/adversary-testlauf-2.txt`: 33 passed (Oberfläche, gezielt) und 28 passed (Auslieferung), 0 failed. Vom Auftraggeber gemeldet: ganze Reihe 377 passed.
- Kataloge unverändert gegenüber Runde 1. Code reference: paula/texte_de.py:151 und paula/texte_en.py:151.

Neue Defekte: keine gefunden. Frühe Übereinstimmung wird nicht unterstellt: Jeder Punkt wurde mit eigener Gegenprobe im Browser belegt, nicht nur mit den neuen Tests.
**Implementierer:** Kein Implementierer verfügbar.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Manuell geprüft: Die beiden neuen Zustandsvariablen sind `pruefung` (app.js:1312, geschrieben nur in `versionPruefen()`, Bedingung: Tipp auf „Auf Neueres prüfen“, Test `test_pruefen_sperrt_den_knopf_und_meldet_pruefe`) und `helfer` (app.js:1368, geschrieben in `helferAnmelden()` nach `register`, Test: `helfer_bereit` in jeder `versionen`-Fixture; der Weg „Anmeldung nach dem Öffnen der Einstellungen“ hat seit cb8e70d den Test `test_block_erscheint_wenn_der_helfer_sich_nach_dem_oeffnen_anmeldet`, F003 behoben).


## Findings

Finding:
  ID: F001
  Severity: HIGH
  Category: spec_violation
  Code reference: paula/web/app.js:1353
  Description: [BEHOBEN in cb8e70d, Runde 3, Beleg: Gegenproben und zwei neue Tests] Nach dem Warten (Zeile 1347, 90 s) oder nach einer gescheiterten Installation (Helfer `redundant`) liefert `helferPruefen()` `version.aktuell`, weil nur `wartet()` und `gestoert` geprüft werden.
  Spec requirement: AC-04 — „Aktuell“ nur, wenn kein Helfer `installing` oder `waiting` ist; AC-07 — bis zum Fertigwerden warten.
  Conflict: Die Person liest „Aktuell: Es gibt keine neuere Version.“, obwohl es eine neuere gibt (bei Zeitablauf noch `installing`, bei gescheiterter Installation dauerhaft). Nachstellen: Chromium, neue Version mit fehlender `app.css` ausliefern, Einstellungen öffnen, „Auf Neueres prüfen“ tippen, Statuszeile ansehen; oder Datei des Vorrats 12 s verzögern und die 90 s per Init-Skript verkürzen.
  Remediation: Nach dem Warten: wenn `helfer.installing` noch gesetzt ist oder der Helfer `redundant` wurde, `version.fehler` zurückgeben statt `version.aktuell`; je ein Test dafür.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:1324
  Description: [BEHOBEN in cb8e70d, Runde 3, Beleg: Gegenprobe und Test `test_aktualisieren_bleibt_nach_erneutem_oeffnen_gesperrt`] `versionBlock()` setzt `k.disabled = !!pruefung`; nach dem Tipp auf „Aktualisieren“ ist `pruefung` leer, jede Neuzeichnung (Schließen und Öffnen) macht den Knopf wieder aktiv.
  Spec requirement: AC-11 — `uebernehmen` genau einmal.
  Conflict: Randfall: Wiederöffnen innerhalb der 4 Sekunden vor dem Neuladen erlaubt einen zweiten Tipp, `uebernehmen` geht zweimal (Zähler 2). Folge harmlos.
  Remediation: Zustand „übernehme“ merken (z. B. `gewollt`) und den Knopf dann gesperrt lassen.

Finding:
  ID: F003
  Severity: LOW
  Category: anti_pattern
  Code reference: paula/web/app.js:1370
  Description: [BEHOBEN in cb8e70d, Runde 3, Beleg: Test `test_block_erscheint_wenn_der_helfer_sich_nach_dem_oeffnen_anmeldet`] Der Aufruf `versionBlock()` im `register`-Zweig (Spec: Anmeldung nach dem Öffnen der Einstellungen) hat keinen Test.
  Spec requirement: Spec Abschnitt „Offene Einstellungen ziehen nach“ — der Fall wird ausdrücklich genannt.
  Conflict: Streichen der Zeile bliebe unbemerkt; das Verhalten stimmt heute (Gegenprobe 5).
  Remediation: Test mit verzögertem `register` per Init-Skript, wie die Gegenprobe.

## Confirmations

Confirmation:
  AC: AC-01
  Code reference: paula/web/app.js:1318
  Evidence: Block mit `#versionStatus` (role=status) und Knopf wird unter `#version` eingefügt; Test und Screenshot belegen Ruhezustand.
  Status: CONFIRMED

Confirmation:
  AC: AC-02
  Code reference: paula/web/app.js:1317
  Evidence: Ohne `helfer` kein Block (`!helfer` kehrt zurück); `test_einstellungen_ohne_service_worker_ohne_block` grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-03
  Code reference: paula/web/app.js:1328
  Evidence: `zeigen('version.pruefe')` setzt `pruefung` synchron; Gegenprobe 6 zeigt „Prüfe …“ und gesperrten Knopf auch nach Wiederöffnen.
  Status: CONFIRMED

Confirmation:
  AC: AC-04
  Code reference: paula/web/app.js:1342
  Evidence: Zweites `update()` nur ohne `installing`/`waiting`; Test zählt genau zwei Anfragen. F001 (Meldung nach Zeitablauf) ist in Runde 3 behoben.
  Status: CONFIRMED

Confirmation:
  AC: AC-05
  Code reference: paula/web/app.js:1343
  Evidence: Bei `installing` kein zweites `update()`, Meldung `laedt`; Test grün in beiden Browsern.
  Status: CONFIRMED

Confirmation:
  AC: AC-06
  Code reference: paula/web/app.js:1342
  Evidence: Zweite Prüfung findet die zusammengelegte neue Version; Test mit 3 s Verzögerung grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-08
  Code reference: paula/web/app.js:1336
  Evidence: Ohne Netz keine Anfrage, Meldung `version.offline`; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-09
  Code reference: paula/web/app.js:1353
  Evidence: `gestoert` führt zu `version.fehler`; Test mit 500 grün, keine Skriptfehler.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: paula/web/app.js:1316
  Evidence: Wartende Version wird beim Öffnen sofort angezeigt (`wartet()`), ohne Prüfung; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: paula/web/app.js:1325
  Evidence: Knopf wird im Tipp gesperrt, Test zählt `uebernehmen` genau einmal. Randfall F002 (Wiederöffnen) ist in Runde 3 behoben.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: paula/web/app.js:1373
  Evidence: `statechange`-Handler ruft `versionBlock()`; Test grün, `pruefung` verhindert Überschreiben (Zeile 1322).
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: paula/web/app.js:1373
  Evidence: `neueVersionZeigen()` unverändert vor `versionBlock()`; bestehender Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: paula/web/app.css:388
  Evidence: Knopf `min-height:44px`, role=status in Zeile 1319, kein `style=` in app.js; axe-Test grün, Screenshot ohne Abschneiden.
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: paula/texte_de.py:151
  Evidence: Sechs Schlüssel in `texte_de.py` und `texte_en.py` (Zeile 151), Test `test_texte_fuer_den_versionsblock_in_beiden_katalogen` grün; `sw.js` und `dienst.py` nicht im Diff.
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: docs/umsetzung.md:112
  Evidence: Versionsblock, Prüfung und Tests beschrieben (Zeilen 112 bis 118).
  Status: CONFIRMED

Code reference: paula/texte_en.py:151
Code reference: paula/texte_de.py:151
Code reference: paula/web/app.js:1314
Code reference: docs/umsetzung.md:112

## Verdict
**VERIFIED**

Begründung: F001 bis F003 sind durch eigene Gegenproben im echten Browser (Chromium und WebKit) behoben; „Aktuell“ erscheint im Normalfall weiter und nie bei ladender oder gescheiterter neuer Version. Die Nebenwirkung von F002 (gesperrter Knopf nach „Aktualisieren“ im Hinweis) ist stimmig. Keine neuen Defekte, keine Regression im gezielten Lauf.

## Geprüfte Dateien

- sha256:e5776c90e07e0a006af7e306812042a5ba924c7e18a9c9a6539f0aeb7dc8509b  docs/umsetzung.md
- sha256:8ed0fd900748ad60e96288e9caff8d1b4ed085b34a0aaacf7569d62928db5e4f  paula/texte_de.py
- sha256:f60894a41bcbb7896dc345bbee2a2582d230c44e7c3d2fda4f2a0af63b4fac0a  paula/texte_en.py
- sha256:c22d411420c8ee853542f6c558947befe00bc10cddc02585988ac312941e9587  paula/web/app.css
- sha256:4ee8b6497647a277ba2ce5aadea48e8dcc12239e2f202bff4203adc48f9c2311  paula/web/app.js

## Prüfbasis

- base: 01b3adae14e56553fcc98c91423ade1fda3c84c3
- blob:5e401ce7465ef08498976551b7f2a4dee1de995e  docs/umsetzung.md
- blob:18990b2c51112234fc54898a4e139d6248230bb1  paula/texte_de.py
- blob:aeecfe75f8113dfe9885842b19ebf4495b9ad593  paula/texte_en.py
- blob:e21b128f02d5a83d55b43c10d6e878858841b14f  paula/web/app.css
- blob:58faa510bde57d3af9611561e35f61891c168440  paula/web/app.js
- fp:9a43285da8c587822a7b955f846cb96964d2eee053938c7f0392336fa4215e09  docs/umsetzung.md
- fp:cdf0ab8b0088568164ea9b7577f017b41bb9d9a67e5344c595f88c62930640e4  paula/texte_de.py
- fp:a74642490fad2469c8c4363a59d0068d54fdaf5fdfb0810dc245f69a1277dfb6  paula/texte_en.py
- fp:c14a309eafac818cb9b51ad85c471ef56633176209f27891ff7a18b68884edcf  paula/web/app.css
- fp:8576acc52fcc12ca022669fc5d56593d7e1357232b15a2cd769ac99946878eb5  paula/web/app.js

## Geprüfte Dateien

- sha256:e5776c90e07e0a006af7e306812042a5ba924c7e18a9c9a6539f0aeb7dc8509b  docs/umsetzung.md
- sha256:8ed0fd900748ad60e96288e9caff8d1b4ed085b34a0aaacf7569d62928db5e4f  paula/texte_de.py
- sha256:f60894a41bcbb7896dc345bbee2a2582d230c44e7c3d2fda4f2a0af63b4fac0a  paula/texte_en.py
- sha256:c22d411420c8ee853542f6c558947befe00bc10cddc02585988ac312941e9587  paula/web/app.css
- sha256:4ee8b6497647a277ba2ce5aadea48e8dcc12239e2f202bff4203adc48f9c2311  paula/web/app.js

## Prüfbasis

- base: 01b3adae14e56553fcc98c91423ade1fda3c84c3
- blob:5e401ce7465ef08498976551b7f2a4dee1de995e  docs/umsetzung.md
- blob:18990b2c51112234fc54898a4e139d6248230bb1  paula/texte_de.py
- blob:aeecfe75f8113dfe9885842b19ebf4495b9ad593  paula/texte_en.py
- blob:e21b128f02d5a83d55b43c10d6e878858841b14f  paula/web/app.css
- blob:58faa510bde57d3af9611561e35f61891c168440  paula/web/app.js
- fp:9a43285da8c587822a7b955f846cb96964d2eee053938c7f0392336fa4215e09  docs/umsetzung.md
- fp:cdf0ab8b0088568164ea9b7577f017b41bb9d9a67e5344c595f88c62930640e4  paula/texte_de.py
- fp:a74642490fad2469c8c4363a59d0068d54fdaf5fdfb0810dc245f69a1277dfb6  paula/texte_en.py
- fp:c14a309eafac818cb9b51ad85c471ef56633176209f27891ff7a18b68884edcf  paula/web/app.css
- fp:8576acc52fcc12ca022669fc5d56593d7e1357232b15a2cd769ac99946878eb5  paula/web/app.js
