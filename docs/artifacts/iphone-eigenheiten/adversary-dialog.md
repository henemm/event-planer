# Adversary Dialog — iphone-eigenheiten
Spec: docs/specs/fast/iphone-eigenheiten.md
Datum: 2026-12-07 14:17

## Checkliste
- [x] **AC-01 (Unteres bleibt unten):** 60 px weniger Höhe bei 390 Breite, kein Feld im Fokus: `--hoehe-fehlt` ist `60px`, Unterkanten von `#fab`, `#meldung` und Probe-Hinweis `.neu` (Handy-Regel) bleiben auf 0,5 px. Test: `test_als_app_auf_dem_iphone_bleibt_unteres_unten` (Chromium und WebKit).
- [x] **AC-02 (Tastatur offen):** Textfeld im Fokus: `0px`, Plus-Knopf steht auf 784 − 18; nach `blur` wieder `60px` und 844 − 18; ein Knopf im Fokus ändert nichts. Test: `test_als_app_auf_dem_iphone_bleibt_unteres_bei_offener_tastatur_ueber_ihr`.
- [x] **AC-03 (Drehen):** 844 × 390 meldet `0px`; zurück ins Hochformat `0px`, danach wieder `60px` (eigenes Maximum je Breite). Test: `test_als_app_auf_dem_iphone_uebernimmt_drehen_keine_hoehe`.
- [x] **AC-04 (ohne Fehler nichts):** iPhone im Tab, Android und Computer als App: Eigenschaft `""`, kein Anker, Plus-Knopf folgt dem Fenster. Test: `test_ohne_iphone_als_app_gibt_es_keinen_hoehenausgleich` (3 Fälle, beide Browser). Lücke: die User-Agent-Bedingung ist nicht allein festgenagelt (siehe F001).
- [x] **AC-05 (Rechenregel):** 798 dann 859 und umgekehrt: 61 px; Breite 0 und Unterkante 0 ändern nichts; andere Breite eigenes Maximum. Test: `test_als_app_auf_dem_iphone_merkt_die_groesste_hoehe_je_breite`.
- [x] **AC-06 (Überrollen):** als App `none`/`auto` an `html` und `body` (Android und iPhone), Blätterbereich rollt waagerecht, Seite senkrecht; im Tab `auto`/`auto`, keine Klasse `als-app`. Tests: `test_als_app_laesst_sich_die_seite_nicht_ueberrollen`, `test_im_tab_bleibt_das_ueberrollen_wie_es_ist`.
- [x] **AC-07 (Symbol):** 512 × 512, keine durchsichtigen Punkte, außerhalb des Kreises (80 %) nur die Hintergrundfarbe; Positivkontrolle am randfüllenden Symbol schlägt an. Tests in `tests/test_symbol.py`.
- [x] **AC-08 (Haken im Kästchen):** „Kalender abonnieren“ und „Arten“, hell und dunkel, beide Browser: nichts außerhalb des Kästchens; Positivkontrolle (roter Rahmen) wird gefunden. Test: `test_haken_liegt_im_kaestchen`.
- [x] **AC-09 (Notiz 5):** Wortlaut in beiden Katalogen wie in der Spec, Stand `ba2d9a28859cc7e0` mit Nummer 5 angehängt. Test: `test_wortlaut_der_notiz_zur_app_auf_dem_iphone`.
- [x] **Nicht ändern:** Tab und fremde Geräte ohne Anker und ohne Eigenschaft; Waagerechtes und Dialog-Rollen unverändert; Aussehen, Symbol und Seiten unverändert; alle 475 Tests des letzten vollen Laufs grün.

## Dialog

### Runde 1
**Adversary:** Beweise selbst beschafft. Gezielte Reihe `-k "als_app or hoehenausgleich or ueberrollen or haken_liegt or maskierbares or randpruefung or png_leser or notiz_zur_app"`: 33 passed in 58 s; dazu `tests/test_auslieferung.py` und `tests/test_symbol.py` mit `-k "notiz or symbol or version"`: 12 passed. Der volle Lauf (475 passed, 13:27 min) steht in `test-run-output.txt`, nicht erneut gelaufen.

Wirkung statt Variable: Die Tests lesen `getBoundingClientRect().bottom` der echten Elemente `#fab`, `#meldung` und `.neu` und vergleichen mit den Werten vor der Verkleinerung (Plus 826, Meldung 824, Hinweis 756). Um das zu beweisen, habe ich in einer Wegwerf-Kopie (Scratchpad, mit eigenem Git-Gerüst, App-Code im Repo unberührt) acht Mutationen eingebaut und die Tests laufen lassen. Alle acht wurden getötet: (1) `.fab` ohne `var(--hoehe-fehlt)` → AC-01 rot; (2) `.neu` Handy-Regel ohne Variable → AC-01 rot; (3) `.meldung` ohne Variable → AC-01 rot; (4) `overscroll-behavior-y:auto` → beide AC-06-Tests rot; (5) Bedingung zu `standalone || alsApp` → Android und Computer rot; (6) `tippt()` immer falsch → AC-02 rot; (7) Maximum nicht je Breite (fester Schlüssel) → AC-03 rot in Chromium und WebKit; (8) Prüfung auf Breite 0 und Unterkante 0 entfernt → AC-05 rot. Zusätzlich: Entfernen von `navigator.standalone === true` (iPhone im Tab) → AC-04 rot. Basis nach Zurücksetzen: 17 passed. Die Tests prüfen also die Wirkung, nicht nur das Vorhandensein der Variable.

Die eine Mutation, die überlebt: Entfernt man nur die User-Agent-Bedingung `/iPhone|iPod/` und lässt `navigator.standalone === true` stehen, bleiben alle zehn Tests grün (Befund F001). Grund: `STANDALONE` wird in der Fixture nur für Geräte injiziert, deren Name mit „iphone“ beginnt; Android und Computer haben dort kein `navigator.standalone`. Der Code selbst ist richtig: Ich habe in der Wegwerf-Kopie ein iPad im Computer-Modus (Mac-Agent, Berührungspunkte 5) mit zusätzlich wahrem `navigator.standalone` geprobt (wie auf dem echten iPad als App): kein Anker, Eigenschaft nicht gesetzt, Plus-Knopf folgt dem Fenster. Gleiche Probe mit dem Chrome-iPhone-Agent (`CriOS`, enthält „iPhone“) und wahrem `standalone`: Anker vorhanden, was gewollt ist (es ist ein iPhone; reiner Chrome-Tab hat kein `standalone`).

Gerät ohne den Fehler (Frage a): Tab, Android, Computer und iPad (Mac-Agent) bekommen weder Anker noch Eigenschaft (Tests plus Probe). iPhone beim Drehen: je Breite eigenes Maximum, der Test fährt Hoch-, Quer-, Hochformat und wieder zurück. iPhone mit offener Tastatur und Fokus auf Textfeld, `textarea`, `select`, bearbeitbarem Inhalt: 0. Fokus auf Kästchen oder Knopf: Eingabearten ohne Tastatur sind ausgenommen (`checkbox`, `radio`, `button`, `submit`, `reset`, `range`, `color`, `file`), der Test belegt es am Knopf `#meBtn`; mit Fokus auf einem Knopf bleibt der Ausgleich, was richtig ist, weil dann keine Tastatur offen ist.

Waagerecht (Frage d): Die Regel setzt nur `-y`; der Test misst `-x` als `auto` und rollt den sichtbaren Blätterbereich `#pager` seitlich (`scrollLeft > 0`) und die Seite senkrecht. Dialoge: `dialog{…overscroll-behavior:contain}` in `paula/web/app.css:173` ist im Diff nicht berührt (Diff gegen `fb0bc39` zeigt nur `html.als-app`, vier Abstandsregeln). Dort liegt kein Test auf dem Dialog-Rollen; die Regel ist unverändert und wird durch die spezifischere Dialogregel weiter bestimmt.

Symbol (c): Eigene Messung mit `bild.lesen`: `symbol-maske-512.png` 13 413 Zeichenpunkte, weitester Abstand von der Mitte 119,1 px (sicher: 204,8); `symbol-512.png` 179 370 Punkte, weitester 257,7 px, also schlägt die Positivkontrolle echt an. Der Vergleich ist exakt (`farbe != grund`), strenger als Gregors Randprüfung. Haken-Prüfung (c): Die Positivkontrolle legt einen roten Rahmen von 3 px außen um das Kästchen; sie beweist damit, dass das Zählen außerhalb funktioniert, nicht, dass jede Art Überlauf des Hakens gefunden wird (Schwelle 12 je Farbkanal, 1 px Spielraum). Für die Frage, ob der Haken überläuft, ist das ausreichend (jeder sichtbare Überlauf ist ein Abweichen außerhalb).

Code reference: paula/web/app.js:65
Code reference: paula/web/app.js:75
Code reference: paula/web/app.js:55
Code reference: paula/web/app.css:169

**Implementierer:** Kein Entwickler erreichbar; Gegenbeweise stammen aus Tests, Code und eigenen Proben. Die überlebende Mutation ist eine Testlücke, kein Fehler im Code: `app.js:65` verlangt `navigator.standalone === true` und iPhone/iPod im User-Agent; das iPad mit Mac-Agent erfüllt die zweite Bedingung nicht (Probe grün). Ein Test mit `STANDALONE` auf dem Gerät „ipad“ würde die Bedingung festnageln; das ist ein Test, keine Änderung der App. Nachtrag des Orchestrators (7.12.2026): Der Fall ist ergänzt (`test_ohne_iphone_als_app_gibt_es_keinen_hoehenausgleich[…-ipad-True]`, Chromium und WebKit); ohne die User-Agent-Bedingung wird er rot (Gegenprobe gelaufen), F001 ist damit geschlossen.

### Runde 2
**Adversary:** Weitere Angriffe auf Randfälle im Code (Schlüssel: `paula/web/app.js:75` bis `:87`).

1. Start im Fehlerzustand: Wird die App schon mit zu kleinem Fenster gestartet, ist das Maximum dieser Breite der falsche Wert, und nichts wird ausgeglichen. Das steht in der Spec („Folge … hilft diese Abhilfe nicht“) und im Code-Kommentar ausdrücklich; kein Befund, nur Grenze.
2. Fokus bleibt im Feld, Tastatur ist zu (z. B. über eine „Fertig“-Taste, die den Fokus nicht abgibt): `tippt()` ist wahr, `--hoehe-fehlt` bleibt 0, der Fehler tritt auf. iOS nimmt dem Feld beim Schließen der Tastatur im Regelfall den Fokus (`focusout` löst das Nachmessen nach 50 und 400 ms aus); wo nicht, ist es die Lage von heute, keine Verschlechterung. LOW (F002).
3. Kleinere Fenster bei gleicher Breite auf dem iPhone, die nicht der Fehler sind: Auf iPhones ohne Notch verkleinert die grüne Anrufleiste oder Hotspot-Leiste das Fenster bei gleicher Breite um etwa 20 px. Der Ausgleich hielte das für den Fehler und schöbe Plus-Knopf, Meldung und Hinweis um 20 px nach unten, bis die Leiste weg ist. Ob die Leiste die Unterkante des festen Ankers tatsächlich ändert (sie nimmt Platz oben), ist ohne Gerät nicht zu belegen; die Spec nennt den Fall nicht. LOW (F003), kein Beleg am Gerät möglich.
4. Mehrere Fokuswechsel schnell nacheinander: `focusout` setzt zwei Zeitgeber, die beide `messen` aufrufen; `messen` ist idempotent (Maximum nur steigend, Eigenschaft wird immer neu gesetzt). Kein Zustand, der sich aufschaukeln kann.
5. Reihenfolge beim Sichtbarwerden: `visibilitychange` ruft `messen`, im Hintergrund liefert die Breite oder die Unterkante 0 und wird verworfen (AC-05 belegt es). Gut.
6. Negativ gewordener Abstand: Bei 60 px Fehlbetrag wird der Abstand des Plus-Knopfs `18 − 60 = −42 px`; das ist gewollt (Fenster ist 60 px zu kurz) und im Test bei 844 gemessen.
7. Ältere Seite im Browser-Cache: `sw.js` wird nicht berührt; kein neuer Pfad. Neue Eigenschaft `--hoehe-fehlt` hat überall Rückfall `0px` in `var(--hoehe-fehlt,0px)`, also wirkungslos ohne Skript.
8. Notiz 5 (e): Wortlaut Zeichen für Zeichen mit der Spec verglichen (Diff von `paula/texte_de.py:175` bis `:177` und `paula/texte_en.py:174` bis `:176`): identisch, beide Sprachen, Umlaute und Anführungszeichen. Der Test enthält denselben Wortlaut, prüft Umlaute (`OHNE_UMLAUT`), einzeilig, ohne `{}`, lückenlose Nummern 1 bis 5, Notizen 1 bis 3 unverändert und dass der Text nicht in `app.js`, `index.html` oder `sw.js` steht. `tests/notizen_stand.json` endet mit `"ba2d9a28859cc7e0": 5`; `test_jede_app_version_hat_eine_notiz` (Teil der 12 passed) bestätigt, dass dies der Stand der App ist.
9. Änderungen außerhalb der Spec (f): `git diff fb0bc39 --stat` zeigt 13 Dateien: `paula/web/app.js` (+35), `paula/web/app.css` (4 Abstandsregeln, 1 neue), `paula/texte_de.py` und `paula/texte_en.py` (je +3), `tests/bild.py` (neu), `tests/test_symbol.py` (neu), `tests/test_oberflaeche.py`, `tests/test_auslieferung.py`, `tests/notizen_stand.json`, `docs/umsetzung.md`, Spec, Briefing und `test-run-output.txt` unter `docs`. Alles steht in „Betroffene Dateien“ oder ist Prozessbeleg. App-Code ist in vier Dateien geändert und liegt mit etwa 45 Zeilen weit unter ±250 LoC. `symbol-maske-512.png`, `werkzeuge/symbole.py` und das Haken-Stilblatt sind unberührt, wie die Spec es erlaubt (Tests grün). Arbeitsbaum: nur diese Protokolldatei ist unversioniert.
10. Hinweis auf Testaufbau: `.fab` ist ab 640 px ausgeblendet; die Tests laufen mit Handy-Breite 390, also in der Regel, in der der Ausgleich zählt. Die Regel `.neu` über 639 px (Breitbild, z. B. iPhone quer) trägt dieselbe Variable und ist im Diff sichtbar (`paula/web/app.css:383`), wird aber nur über die Handy-Regel gemessen (Probe-Hinweis bei 390). LOW (F004), kein Fehler: im Querformat ist der Fehlbetrag 0.

Positivkontrolle für Runde 2: gezielte Reihe nach der Mutationsprobe zurückgesetzt in der Kopie: 17 passed; Original-Repo: dieselben 33 passed wie in Runde 1.

Confirmation:
  AC: AC-01
  Code reference: paula/web/app.css:169
  Evidence: Mutationen an `.fab`, `.meldung` und der Handy-Regel `.neu` machen den Test rot (je eigener Lauf); unverändert grün in Chromium und WebKit; gemessen werden die Unterkanten der echten Elemente.
  Status: CONFIRMED

Confirmation:
  AC: AC-02
  Code reference: paula/web/app.js:71
  Evidence: `tippt()` ausgehöhlt macht den Test rot; echter Lauf zeigt 0px bei Fokus im Schnellfeld, 60px nach `blur`, Knopf-Fokus ändert nichts.
  Status: CONFIRMED

Confirmation:
  AC: AC-03
  Code reference: paula/web/app.js:79
  Evidence: Maximum je Breite (`hoechste.set(breite, max)`); fester Schlüssel macht den Test in beiden Browsern rot; Quer-, Hoch- und Querformat im Test.
  Status: CONFIRMED

Confirmation:
  AC: AC-04
  Code reference: paula/web/app.js:65
  Evidence: Android, Computer und iPhone im Tab: kein Anker, Eigenschaft leer. iPad mit Mac-Agent und wahrem `standalone` in eigener Probe ebenso. Ohne `standalone`-Bedingung rot, ohne Agent-Bedingung nicht rot (F001, Testlücke).
  Status: CONFIRMED

Confirmation:
  AC: AC-05
  Code reference: paula/web/app.js:75
  Evidence: Mutation „Prüfung auf Breite 0 und Unterkante 0 entfernt“ macht den Test rot; 61 px in beiden Reihenfolgen.
  Status: CONFIRMED

Confirmation:
  AC: AC-06
  Code reference: paula/web/app.css:258
  Evidence: `overscroll-behavior-y:auto` macht beide Tests rot; `-x` bleibt `auto`, `#pager` rollt seitlich; Dialogregel `paula/web/app.css:173` unverändert; im Tab beide `auto`, Klasse `als-app` (`paula/web/app.js:55`) fehlt.
  Status: CONFIRMED

Confirmation:
  AC: AC-07
  Code reference: tests/test_symbol.py:22
  Evidence: Eigene Messung: Zeichen der Maske höchstens 119,1 px von der Mitte (erlaubt 204,8); randfüllendes Symbol 257,7 px, die Positivkontrolle schlägt an.
  Status: CONFIRMED

Confirmation:
  AC: AC-08
  Code reference: tests/test_oberflaeche.py:5433
  Evidence: Test grün hell und dunkel in beiden Browsern; Positivkontrolle mit rotem Rahmen wird gefunden. Sie belegt das Zählen, nicht jede Überlaufform.
  Status: CONFIRMED

Confirmation:
  AC: AC-09
  Code reference: paula/texte_de.py:175
  Evidence: Wortlaut gegen die Spec verglichen, deutsch (`paula/texte_de.py:175` bis `:177`) und englisch (`paula/texte_en.py:174` bis `:176`); Stand-Datei endet mit `ba2d9a28859cc7e0: 5`; Test grün.
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: paula/web/app.js:65
  Description: Die Bedingung `navigator.standalone === true && /iPhone|iPod/.test(navigator.userAgent)` ist in den Tests nicht einzeln festgenagelt: Entfernt man nur den User-Agent-Teil, bleiben alle zehn einschlägigen Tests grün, weil die Fixture `STANDALONE` nur auf Geräte mit Namen „iphone…“ setzt. Der Code ist richtig (iPad mit Mac-Agent und wahrem `standalone` bekommt weder Anker noch Eigenschaft, eigene Probe).
  Evidence: Mutation in Wegwerf-Kopie: 10 passed; Probe `test_PROBE_ipad[chromium-ipad]` grün.
  Remediation: Test AC-04 um das Gerät „ipad“ mit wahrem `navigator.standalone` erweitern (nicht die App ändern).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:71
  Description: Bleibt der Fokus in einem Textfeld, obwohl die Tastatur zu ist, gilt der Ausgleich als „Tastatur offen“ (0) und der Fehler bleibt sichtbar. Die Lage ist wie vor der Änderung, keine Verschlechterung.
  Evidence: Code `tippt()` Zeilen 71 bis 74; `focusout` löst nur beim Verlassen aus (Zeile 86).
  Remediation: Keine; bei Meldung vom Gerät eigenes Issue.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:75
  Description: Ein Fenster, das auf dem iPhone legitim bei gleicher Breite niedriger wird (Anruf- oder Hotspot-Leiste bei iPhones ohne Notch), könnte als Fehler gelten und Unteres nach unten schieben. Ob die Unterkante des Ankers sich dabei ändert, ist ohne Gerät nicht belegbar.
  Evidence: Rechenregel `fehlt = max - unten` ohne Unterscheidung (Zeilen 77 bis 81); die Spec nennt den Fall nicht.
  Remediation: Am Gerät beobachten; bei Bedarf eigenes Issue.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.css:383
  Description: Die breite `.neu`-Regel trägt die Variable, die Tests messen sie aber nur über die Handy-Regel (Breite 390). Im Querformat und bei breiten Fenstern ist der Fehlbetrag 0.
  Evidence: `paula/web/app.css:383` und `:393` (Diff).
  Remediation: Keine nötig.

## Herkunft der Vorbedingungen

- Fenster 390 × 844, Verkleinerung auf 784 (60 px) und 394 × 798/859 (61 px): aus der Spec AC-01, AC-05; 844 × 390 aus AC-03.
- `navigator.standalone` und `display-mode: standalone`: im Test per `add_init_script` gesetzt (Geräteprofile `GERAETE`, `ALS_APP`, `STANDALONE`), weil es kein echtes iPhone gibt und Henning-Geräte nicht angefasst werden. Der echte Höhenfehler lässt sich nur am Gerät auslösen; die Tests stellen ihn nach, indem das Fenster bei gleicher Breite weniger Höhe meldet (so in Spec und `docs/umsetzung.md` benannt).
- Beispielevent aus `tests/beispiel.py`, Ida gewählt, Installier-Hinweis unterdrückt (`localStorage`), feste Uhr 10:00.
- Symbolmaße (512 × 512, 80 % Kreis): aus Spec AC-07; Messung mit `tests/bild.py`.
- Notiz-5-Wortlaut und Stand: aus der Spec; Stand `ba2d9a28859cc7e0` stammt aus der App-Kennung (geprüft durch `test_jede_app_version_hat_eine_notiz`).
- Mutationen und Probe-Test: nur in einer Wegwerf-Kopie im Scratchpad (mit eigenem Git-Gerüst), nicht im Repo.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:cba89c92d6c53597a4fd4a7d1962c644fca37e3589ef29dc66922ba62c8b25fc  paula/texte_de.py
- sha256:579170c20eb7066015eeb8af08969d08a268ee8246e18d2c12f1361652aa1384  paula/web/app.css
- sha256:1274951f2fd38cd42b95b6c78b6ab18d908d35b563d2a83a8de52753ded8ae1d  paula/web/app.js
- sha256:17c684626526feb01de1eaa132bef6932b31be108c2b3f15f66be126d74f36ef  tests/test_oberflaeche.py
- sha256:eb134005801bed4501f14299209ed2c23961849189f529dc5728176c8c252fdb  tests/test_symbol.py

## Prüfbasis

- base: fb0bc39088b196ae3cc9738cfed5bd4364161e97
- blob:c78e7d6613faabd089eefe1055ee34f95549ef59  paula/texte_de.py
- blob:f43fbe7610d57dbfc39c3ab302c0962ad755e6cf  paula/web/app.css
- blob:10f64d782ecc048263da834266383d0b74c2b1de  paula/web/app.js
- blob:09c2cfcdb8f4b4c3295d0de6df1096ae95f5e2fb  tests/test_oberflaeche.py
- blob:342a0ceec8139b9c23c38e20684536577f36c11e  tests/test_symbol.py
- fp:15d7c1dff46aee43810350668ea6a4c2e4b4be82c6fdc29bbbe27a8f626ee2da  paula/texte_de.py
- fp:7ef8bbf4f11684480b914bb29ef0991ccf140baa134a42bab62de3fd931775c7  paula/web/app.css
- fp:43609e198d0fcaae47b93ab7d0c10a611a9408636313e0a68d426b955ecd9b9f  paula/web/app.js
- fp:da6e0a42461f740cc612934f738534e474b22c86a3ba60ecb41f45a323d473a6  tests/test_oberflaeche.py
- fp:7b76658522b6ac272d224d688055acf26702aff97498159f365581d9406a10b5  tests/test_symbol.py

## Geprüfte Dateien

- sha256:cba89c92d6c53597a4fd4a7d1962c644fca37e3589ef29dc66922ba62c8b25fc  paula/texte_de.py
- sha256:579170c20eb7066015eeb8af08969d08a268ee8246e18d2c12f1361652aa1384  paula/web/app.css
- sha256:1274951f2fd38cd42b95b6c78b6ab18d908d35b563d2a83a8de52753ded8ae1d  paula/web/app.js
- sha256:17c684626526feb01de1eaa132bef6932b31be108c2b3f15f66be126d74f36ef  tests/test_oberflaeche.py
- sha256:eb134005801bed4501f14299209ed2c23961849189f529dc5728176c8c252fdb  tests/test_symbol.py

## Prüfbasis

- base: fb0bc39088b196ae3cc9738cfed5bd4364161e97
- blob:c78e7d6613faabd089eefe1055ee34f95549ef59  paula/texte_de.py
- blob:f43fbe7610d57dbfc39c3ab302c0962ad755e6cf  paula/web/app.css
- blob:10f64d782ecc048263da834266383d0b74c2b1de  paula/web/app.js
- blob:09c2cfcdb8f4b4c3295d0de6df1096ae95f5e2fb  tests/test_oberflaeche.py
- blob:342a0ceec8139b9c23c38e20684536577f36c11e  tests/test_symbol.py
- fp:15d7c1dff46aee43810350668ea6a4c2e4b4be82c6fdc29bbbe27a8f626ee2da  paula/texte_de.py
- fp:7ef8bbf4f11684480b914bb29ef0991ccf140baa134a42bab62de3fd931775c7  paula/web/app.css
- fp:43609e198d0fcaae47b93ab7d0c10a611a9408636313e0a68d426b955ecd9b9f  paula/web/app.js
- fp:da6e0a42461f740cc612934f738534e474b22c86a3ba60ecb41f45a323d473a6  tests/test_oberflaeche.py
- fp:7b76658522b6ac272d224d688055acf26702aff97498159f365581d9406a10b5  tests/test_symbol.py
