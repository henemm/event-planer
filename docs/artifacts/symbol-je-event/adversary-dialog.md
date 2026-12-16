# Adversary Dialog — symbol-je-event
Spec: docs/specs/feature/symbol-je-event.md
Datum: 2026-12-16 15:30

## Checkliste
- [x] **AC-1 (Schema-Umstieg):** GIVEN eine bestehende Datenbank auf Stufe 6 mit Events, Personen und Einträgen WHEN der Dienst sie öffnet THEN steht `PRAGMA user_version` auf der neuen Stufe, `events.emoji` existiert mit `''` für alle bisherigen Events, und alle bisherigen Daten sind unverändert. Prüfung: `tests/test_speicher.py` (neuer Test, Datenbank der Stufe 6 aus der Schemafolge aufgebaut).
- [x] **AC-2 (Ungültiges Emoji abgelehnt):** GIVEN ein Event WHEN `emoji` mit Text („abc“), zwei Emojis oder einer Zahl über die Schnittstelle, den Speicher oder den Konnektor gesetzt wird THEN lehnt der Dienst mit der Meldung zu `emoji` ab (gleiche Prüfung wie `regeln.emoji_lesen`), und Emoji und Stand des Events bleiben unverändert; ein leerer Wert nimmt die Wahl zurück. Prüfung: `tests/test_speicher.py`, `tests/test_dienst.py`.
- [x] **AC-3 (Alle dürfen ändern, Titel bleibt gesperrt):** GIVEN Ida hat das Event angelegt und Karl nicht WHEN Karl `emoji` setzt THEN gilt es für alle im Event; WHEN Karl den Titel ändern will (`titel` allein, oder `emoji` und `titel` zugleich in einer Anfrage) THEN wird abgelehnt und weder Titel noch Emoji ändern sich; Titel, Zeitraum und E-Mail ändert weiter nur Ida. Prüfung: `tests/test_dienst.py` (Karl und Ida, beide Fälle).
- [x] **AC-4 (Zwei Events, zwei Tab-Symbole):** GIVEN zwei Events „Weihnachtstage“ mit 🎄 und „Gartenfest“ mit 🌻 WHEN `/e/<s>?symbol` abgerufen wird THEN liefert jede Adresse ein SVG mit Emoji als Text auf der grünen Fläche #1F6F5B des jeweiligen Events (verschieden), `Content-Type` `image/svg+xml`, `Cache-Control: no-cache`, `X-Content-Type-Options: nosniff`; ein unbekannter Schlüssel liefert 404 ohne Bild; und der Tab trägt `link[rel=icon]` mit `href` auf `?symbol`. Prüfung: `tests/test_dienst.py` (SVG je Event, 404) und `tests/test_oberflaeche.py` (Seite).
- [x] **AC-5 (Standard ohne Wahl):** GIVEN ein Event ohne Wahl (auch jedes bestehende) WHEN `?symbol`, `?symbol=maske`, `apple-touch-icon` und das Manifest gelesen werden THEN liefert `?symbol` den Inhalt von `symbol.svg`, `apple-touch-icon` zeigt `/app/symbol-apple-180.png`, und das Manifest nennt die heutigen drei PNGs aus `_SYMBOLE` unverändert (Name, `id`, `scope` wie in #59). Prüfung: `tests/test_dienst.py`, `tests/test_oberflaeche.py`.
- [x] **AC-6 (Wechsel ohne Neuladen, auch auf dem zweiten Gerät):** GIVEN eine offene Seite des Events mit 🎄 und ein zweites Gerät mit derselben Seite WHEN jemand 🌻 wählt THEN ändern sich auf der ersten Seite sofort, auf dem zweiten beim nächsten Abgleich ohne Neuladen die Adresse des Tab-Symbols (neuer Zusatz in `href`, sodass kein Zwischenspeicher das alte Bild hält) und das `apple-touch-icon`; WHEN die Wahl zurückgenommen wird THEN zeigen beide wieder `?symbol` ohne Emoji-Zusatz bzw. `/app/symbol-apple-180.png`; solange sich das Emoji nicht ändert, werden beide Adressen nicht neu gesetzt. Prüfung: `tests/test_oberflaeche.py` (zwei Seiten im selben Browser-Kontext).
- [x] **AC-7 (apple-touch-icon als 180er PNG):** GIVEN ein Event mit 🎄 WHEN die Seite gezeichnet ist THEN ist `apple-touch-icon` ein `data:image/png`, das sich zu einem Bild von genau 180 x 180 Pixeln dekodieren lässt, dessen Ecken und Randpixel grün (#1F6F5B) sind (randlos, nicht abgerundet) und dessen Mitte nicht grün ist (Emoji gezeichnet). Prüfung: `tests/test_oberflaeche.py` (Bild im Browser dekodiert, Pixel gelesen).
- [x] **AC-8 (Manifest mit SVG und Maskenfassung):** GIVEN ein Event mit 🎄 WHEN das Manifest abgerufen wird THEN nennt `icons` genau zwei Einträge, beide `type` `image/svg+xml` und `sizes` `any`, einer mit `purpose` `any`, einer mit `purpose` `maskable`, deren `src` auf `/e/<s>?symbol…` zeigen, einen Zusatz tragen, der sich mit dem Emoji ändert, und deren Adresse ein SVG liefert (die Maskenfassung randlos über die ganze Fläche, Emoji innerhalb des sicheren Bereichs); `id`, `scope`, `start_url`, Name und `short_name` bleiben wie in #59; und Chromium meldet für diese Seite keine Installationshindernisse wegen des Symbols (Installierbarkeitsprüfung über das Chrome-DevTools-Protokoll, `Page.getInstallabilityErrors`, ohne Fehler zu Symbolen). Prüfung: `tests/test_dienst.py` (Manifest) und `tests/test_oberflaeche.py` (Installierbarkeit in Chromium; Android selbst nicht gemessen).
- [x] **AC-9 (Meine Events und Kopfzeile):** GIVEN zwei Events mit 🎄 und ohne Wahl WHEN die App auf einem breiten Bildschirm (ab 640 Pixel) gezeichnet ist THEN zeigt die Kopfzeile dort, wo `.top .mark` heute sichtbar ist, das Emoji (ohne Wahl den Paula-Haken), und „Meine Events“ zeigt vor jedem Titel das Emoji bzw. den Haken, auch für ein gemerktes Event ohne Feld `emoji` im alten Stand von `paula.events`; WHEN die App auf einem Handy (unter 640 Pixel) gezeichnet ist THEN ist die Kopfzeile wie heute (keine Marke sichtbar). Prüfung: `tests/test_oberflaeche.py` (Muster `buehne`, `HANDY`).
- [x] **AC-10 (Wahl im Fenster „Titel und Zeitraum“):** GIVEN Karl hat das Event nicht angelegt WHEN er „Titel und Zeitraum“ öffnet THEN sieht er Titel und Zeitraum nur als Text mit dem Hinweis `app.events.nur`, das Emoji-Feld links vom Titel (Beschriftung „Symbol des Events“ für Vorlesehilfen) ist bedienbar, öffnet die vorhandene Auswahl samt eigenem Emoji-Feld und dem Eintrag „Kein eigenes Symbol (Paula-Haken)“, und ein Tipp gilt sofort für alle; bei Ida (Anlegerin) ist das Feld ebenso da. Prüfung: `tests/test_oberflaeche.py` (Karl und Ida).
- [x] **AC-11 (Angefangene Eingaben bleiben):** GIVEN Ida hat im Fenster „Titel und Zeitraum“ einen anderen Titel und einen anderen letzten Tag eingetippt, noch nicht gespeichert WHEN sie ein Emoji wählt THEN gilt das Emoji sofort, und Titel und Zeitraum im Formular stehen unverändert mit den eingetippten Werten da (das Fenster wird nicht neu aufgebaut). Prüfung: `tests/test_oberflaeche.py`.
- [x] **AC-12 (Konnektor: lesen):** GIVEN ein Event mit 🎄 WHEN Claude `meine_events`, `events_lesen` (Betreiber) oder die Auskunft nach einer Änderung liest THEN nennt die Auskunft das Symbol (`aus.symbol`); ohne Wahl nennt sie keines und ist wie heute. Prüfung: `tests/test_konnektor.py`.
- [x] **AC-13 (Konnektor: setzen):** GIVEN Karl (nicht Anleger) WHEN er über `mein_event_aendern` `emoji` setzt THEN gilt es; WHEN er `emoji` und `titel` zugleich schickt THEN wird nichts geändert (weder Emoji noch Titel; erst prüfen, dann schreiben, eine Transaktion) und die Meldung `nur_anleger` kommt; WHEN der Betreiber über `event_aendern` `emoji` setzt (auch mit Titel) THEN gilt es; ein ungültiges Emoji lehnt der Konnektor mit der Meldung zu `emoji` ab. Prüfung: `tests/test_konnektor.py`.
- [x] **AC-14 (Deutsch und Englisch):** GIVEN beide Kataloge WHEN die Texte gelesen werden THEN haben `texte_de.py` und `texte_en.py` dieselben Schlüssel, die vier neuen Texte der Tabelle („Symbol des Events“, „Kein eigenes Symbol (Paula-Haken)“, Beschriftung für Vorlesehilfen, Auskunft) haben in beiden Sprachen genau den dortigen Wortlaut, und die App zeigt in der Sprache der Person die richtigen Texte im Fenster. Prüfung: `tests/test_auslieferung.py` (Wortlaut, Schlüsselvergleich) und `tests/test_oberflaeche.py` (Englisch).
- [x] **AC-15 (Notiz 13):** GIVEN die Kataloge WHEN geprüft THEN hat Notiz 13 in beiden Sprachen den Wortlaut der Tabelle (ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), und die Notiznummern laufen lückenlos 1 bis 13. Prüfung: Wortlaut-Test in `tests/test_auslieferung.py` und `test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig`.
- [x] **AC-16 (Stand):** GIVEN `tests/notizen_stand.json` WHEN der Stand geprüft wird THEN ist der letzte Schlüssel `STAND_DER_APP` mit dem Wert 13 und der Stand von Notiz 12 steht unverändert davor. Prüfung: `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.
- [x] **AC-17 (Notiz erscheint):** GIVEN eine Person, die die App mit Stand 12 kennt WHEN die neue Version geladen ist THEN zeigt der Hinweis „Neue Version“ die Notiz 13 mit Satz und beiden Punkten in der Sprache der Person. Prüfung: `tests/test_oberflaeche.py` (Muster Abschnitt „Neue Version“).
- [x] **AC-18 (Nichts anderes ändert sich):** GIVEN `sw.js`, die Seiten ohne Event und Mitteilungen WHEN die Auslieferung geprüft wird THEN ist `sw.js` unverändert bis auf den Stand, `info.html`, `neu.html`, `link.html` und `betreiber.html` tragen weiter `/app/symbol.svg` und `/app/symbol-apple-180.png`, Mitteilungen zeigen `/app/symbol-192.png`, und eine Adresse `/e/<s>?symbol` wird vom Service Worker nicht aus dem Vorrat bedient (geht ins Netz, auch bei geändertem Emoji). Prüfung: `tests/test_auslieferung.py`, `tests/test_oberflaeche.py` (Adresse mit Suchteil am Vorrat vorbei).
- [x] **AC-19 (Nachweis im iOS-Simulator):** GIVEN zwei erfundene Events auf einem Simulator-iPhone, eines mit 🎄 gewählt, eines ohne Wahl WHEN beide über „Zum Home-Bildschirm“ abgelegt werden THEN zeigt der Vorschlag von iOS das gewählte Symbol bzw. beim zweiten den Paula-Haken, zwei verschiedene Symbole liegen nebeneinander, und jedes öffnet sein Event; zusätzlich ein Bild des Tab-Symbols in Safari mit zwei Events. Ein Bild je Schritt liegt unter `docs/artifacts/symbol-je-event/`. Prüfung: Claude spielt den Ablauf im Simulator mit dem auszuliefernden Stand durch und legt die Bilder ab (kein Test in der Testreihe, keine Aktion auf echten Geräten).
- [x] **AC-20 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` gelesen wird THEN steht dort: Emoji je Event in `events.emoji` (kein Bild gespeichert), vier Wege (Tab per `?symbol`, iPhone per `data:`-PNG aus `app.js`, Android per SVG im Manifest mit `maskable`, Konnektor), Aussehen A mit der Begründung des Product Owners, wer ändern darf, die Messung (`apple-touch-icon` gewinnt gegen das Manifest, auch nachträglich gesetzt oder als `data:`-Adresse) und die bekannten Grenzen. Prüfung: Durchsicht durch Claude vor der Auslieferung.

## Dialog

### Runde 1
**Adversary:** Zeig mir je Kriterium den Beleg. Gesamtlauf über das QA-Gate: 599 bestanden, 0 fehlgeschlagen, 0 übersprungen. Danach Diff gegen den Stand vor den Tests gelesen.
**Implementierer:** (antwortet durch Code und Tests; die Belege stehen in den Bestätigungen unten.)

### Runde 2
**Adversary:** Alles grün ist kein Beweis. Eigene Proben (erfundene Events, Chromium, HTTP und Konnektor): ungültige Werte (Zahl, Liste, Text, zwei Emojis, gemischt mit anderen Angaben), unbekannter Schlüssel, unbekannter Wert von ?symbol, Kennzeichen-Flagge aus vielen Zeichen, 639 und 640 Pixel, zweites Gerät bei offenem Fenster, ohne Netz, Eingabetaste im Feld "Eigenes Emoji", Werkzeugbeschreibung des Konnektors. Drei Befunde.
**Implementierer:** (offen)

## Befunde

Finding:
  ID: F001
  Status: BEHOBEN in Runde 3
  Severity: HIGH
  Category: spec_violation
  Code reference: paula/web/app.js:1148
  Description: Die Emoji-Auswahl samt Feld "Eigenes Emoji" wird innerhalb des Formulars evF eingefügt. Die Eingabetaste (am Handy "Return"/"Öffnen") in diesem Feld sendet das Formular ab, wenn das Feld leer ist oder ungültigen Text enthält.
  Spec requirement: AC-11 - angefangene Eingaben bleiben stehen, noch nicht gespeichert, das Fenster wird nicht neu aufgebaut.
  Conflict: Reproduktion als Anlegerin: Titel ändern (nicht speichern), Symbol antippen, im Feld "Eigenes Emoji" Enter. Ergebnis: der halb getippte Titel ist für alle gespeichert, das Fenster wechselt zu "Einstellungen". Zweimal bestätigt (Feld leer; Feld mit "x"); mit "abc" ebenso.
  Remediation: Enter im Feld em-eigen abfangen (preventDefault bei keydown), mit Test. Das Eintragsfenster hat denselben Aufbau.

Finding:
  ID: F002
  Status: BEHOBEN in Runde 3
  Severity: MEDIUM
  Category: spec_violation
  Code reference: paula/texte_de.py:383
  Description: Die Beschreibung des Werkzeugs mein_event_aendern sagt in beiden Sprachen (auch Code reference: paula/texte_en.py:382) "Das kann nur, wer das Event angelegt hat" und nennt das Symbol nicht.
  Spec requirement: AC-13 - wer nicht Anleger ist, setzt das Symbol über mein_event_aendern.
  Conflict: Claude liest diese Beschreibung aus tools/list und wird die Bitte einer Person, die das Event nicht angelegt hat, voraussichtlich ablehnen, obwohl der Dienst sie erlaubt.
  Remediation: Beschreibung ergänzen: das Symbol darf jede Person im Event setzen.

Finding:
  ID: F003
  Status: BEHOBEN in Runde 3
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:1159
  Description: Der Knopf im offenen Fenster "Titel und Zeitraum" wird nur nach eigenem Tipp neu gezeichnet. Ändert ein anderes Gerät das Symbol, zeigt die Kopfzeile das neue Emoji, der Knopf noch den alten Stand, bis das Fenster neu geöffnet wird.
  Spec requirement: AC-6 (nennt nur Adressen der Symbole; daher gering).
  Conflict: Uneinheitliche Anzeige auf demselben Bildschirm.
  Remediation: in symbolSetzen auch den Inhalt von ev-em setzen.

Hinweis ohne Befundrang: Der Konnektor lehnt emoji = null bei Nicht-Anlegern mit nur_anleger ab, die Schnittstelle nimmt null als Zurücknehmen an; ein leerer Text wirkt an beiden Stellen.

## Bestätigungen

Confirmation:
  AC: AC-1
  Code reference: paula/speicher.py:116
  Evidence: Stufe 7 nur angehängt, Vorgabe leer; Test der Stufe-6-Datenbank grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: paula/speicher.py:441
  Evidence: symbol_setzen prüft mit emoji_lesen; Probe: Zahl, Liste, Text, zwei Emojis je 400 "emoji", Wert unverändert; leer/null nimmt zurück.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: paula/dienst.py:426
  Evidence: eigener Zweig für emoji; _nur lehnt Mischung mit Titel/Tag/schnell_art ab, nichts geändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: paula/dienst.py:179
  Evidence: SVG je Event mit no-cache und nosniff; unbekannter Schlüssel 404 mit leerem Körper.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: paula/dienst.py:199
  Evidence: ohne Wahl symbol.svg, drei PNGs, apple-touch-icon fest; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: paula/web/app.js:305
  Evidence: setzt nur bei Änderung, Zusatz v; Test mit zwei Seiten grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: paula/web/app.js:293
  Evidence: Canvas 180x180 vollflächig; Pixeltest grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: paula/dienst.py:222
  Evidence: zwei SVG mit any/maskable und wechselndem Zusatz; Installierbarkeitstest grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: paula/web/app.js:290
  Evidence: marke für Kopfzeile und "Meine Events"; Probe 639 px keine Marke, 640 px eine.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: paula/web/app.js:1160
  Evidence: Feld für Anlegerin und andere; Bilder der Proben zeigen Auswahl, eigenes Feld, Eintrag ohne Symbol.
  Status: CONFIRMED

AC-11: in Runde 2 widerlegt (F001), in Runde 3 belegt, siehe unten.

Confirmation:
  AC: AC-12
  Code reference: paula/konnektor.py:629
  Evidence: Auskunft nennt das Symbol nur bei Wahl; auch die Liste des Betreibers nutzt diesen Text.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: paula/konnektor.py:647
  Evidence: erst Berechtigung, dann ein Schreibvorgang; Probe emoji mit E-Mail als Nicht-Anleger ändert nichts.
  Status: CONFIRMED (Verhalten; zur Beschreibung siehe F002)

Confirmation:
  AC: AC-14
  Code reference: paula/texte_de.py:274
  Code reference: paula/texte_en.py:273
  Evidence: Wortlaut wie Tabelle, Gegenstück Code reference: paula/texte_en.py:273; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: paula/texte_de.py:195
  Evidence: Notiz 13 wortgleich; Lückenlosigkeits-Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: tests/notizen_stand.json:14
  Evidence: neuer Stand mit 13 angehängt, 12 davor; Stand-Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-17
  Code reference: tests/test_oberflaeche.py:6283
  Evidence: Hinweis "Neue Version" zeigt Notiz 13 (Chromium, WebKit) grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-18
  Code reference: paula/web/sw.js:74
  Evidence: sw.js und die Seiten ohne Event ohne Änderung im Diff; Adressen mit Suchteil gehen ins Netz.
  Status: CONFIRMED

AC-19: in Runde 3 bewertet, siehe unten.

Confirmation:
  AC: AC-20
  Code reference: docs/umsetzung.md:110
  Evidence: events.emoji, vier Wege, Aussehen A mit Begründung, wer ändern darf, Messung und Grenzen stehen dort.
  Status: CONFIRMED

Weitere geprüfte Datei: Code reference: paula/konnektor.py:67

### Runde 3 (Nachprüfung der Behebung, letzte Runde)
**Adversary:** Die drei Befunde nachgestellt und Nebenwirkungen gesucht. Eigene Probe in Chromium und WebKit: Eingabetaste im Feld "Eigenes Emoji" in "Titel und Zeitraum", "Personen", "Arten" (vorhandene und neue Art) und im Eintragsfenster, jeweils leer und ungültig; gültiges Emoji gefolgt von Enter. In keinem Fenster wird etwas abgeschickt oder angelegt, Eingaben bleiben, ungültiger Text zeigt die Fehlermeldung. Enter in den Namens- und Titelfeldern speichert bzw. fügt weiter hinzu. Keine Skriptfehler. Gezielte Tests: 231 bestanden (Speicher, Dienst, Konnektor, Auslieferung) und 52 bestanden (Oberfläche: Symbol, Emoji, Enter, Notiz, Arten, Personen), 0 fehlgeschlagen, 0 übersprungen. Die ganze Testreihe auf diesem Stand habe ich nicht ausgeführt; sie läuft danach über das QA-Gate beim Orchestrator. Der Lauf mit 599 Tests aus Runde 1 gilt für den Stand vor der Behebung.
**Implementierer:** Enter abgefangen, Werkzeugbeschreibung ergänzt, Symbol-Knopf wird mitgeführt; drei neue Tests.

## Nachprüfung der Befunde

Confirmation:
  AC: AC-11
  Code reference: paula/web/app.js:445
  Evidence: F001 behoben; die Eingabetaste schickt das Formular nicht mehr ab. Probe in beiden Browsern: Titel nicht gespeichert, Fenster bleibt.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: paula/texte_de.py:383
  Evidence: F002 behoben; Beschreibung erlaubt jeder Person das Symbol, Gegenstück Code reference: paula/texte_en.py:382.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: paula/web/app.js:312
  Evidence: F003 behoben; der Knopf im offenen Fenster folgt dem anderen Gerät, Eingaben bleiben (Test grün).
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: tests/notizen_stand.json:14
  Evidence: Stand der noch nicht ausgelieferten Notiz 13 auf den neuen Stand der App ersetzt, 12 unverändert davor; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-19
  Code reference: docs/artifacts/symbol-je-event/ac19.md:17
  Evidence: Alle acht Bilder angesehen. Vorschlag zeigt Tannenbaum bzw. Haken, beide Symbole liegen nebeneinander, jedes öffnet sein Event ohne Browser-Leiste, die Tab-Übersicht zeigt zwei verschiedene Tab-Symbole. Aufgenommen vor der Behebung; diese berührt nur Enter und den Knopf, nicht die Symbol-Wege.
  Status: CONFIRMED

Hinweis ohne Befundrang: Die Beschreibung des Betreiber-Werkzeugs event_aendern nennt nur Titel und Zeitraum; die Angabe emoji selbst erklärt das Symbol, es widerspricht sich nichts.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

F001, F002, F003 behoben, keine neuen Befunde. 20 von 20 Kriterien belegt. Gezielte Tests auf dem aktuellen Stand: 231 und 52 bestanden, 0 fehlgeschlagen, 0 übersprungen. Vorbehalt: Die ganze Testreihe auf diesem Stand führt der Orchestrator über das QA-Gate aus; schlägt dort etwas fehl, gilt dieses Urteil nicht.

## Geprüfte Dateien

- sha256:0e4bc68fee80b6686653bc15685ac0d1e5687ad989c72cf2641879c1dcb49330  docs/artifacts/symbol-je-event/ac19.md
- sha256:4d3722605b91d47abdf3518cde4bed9244e84db3fd7a21920315f9f4993194e8  docs/umsetzung.md
- sha256:376471c806da1dc4b39042dc52b5b514508e3a340c932677a387cb79e0374126  paula/dienst.py
- sha256:b7ffacd513b5c9bd2e021ebfb3893712bfadbb28094a6efe4080a34feb920908  paula/konnektor.py
- sha256:2fda1762aa88dd3eae96d7752089a5dcc0d63f94d350ebcb2e576f66db804687  paula/speicher.py
- sha256:91e7cd867cdee401c491f73b26df442c069e63a2711d1955a458dab31fe4f0c1  paula/texte_de.py
- sha256:2dc2d46e5a32d4328268d678a08408070ba703961548415fcc8c1af35d2201f0  paula/texte_en.py
- sha256:35e256ebc103fa2633b6df8fe5256d1d77dbace8556024ae97aed271536900a6  paula/web/app.js
- sha256:de7624bfde894dc578369c2412e9a72ce936f85e0e40590563d9e21dd110683a  paula/web/sw.js
- sha256:8be70a339b5e9fa6be5abee458f910f01e9719e825883f028ef1295b1478ec87  tests/notizen_stand.json
- sha256:3586d8c53aaefc9b387b52b3c6f72f83f431ed324691c1d4f3a1f09a7d699ffb  tests/test_oberflaeche.py

## Prüfbasis

- base: 4103f070c7b13cf5f611454f5288df5e89700def
- blob:94c375567811a09904822fae38b22c4e9205178b  docs/artifacts/symbol-je-event/ac19.md
- blob:fea63e02674bff7c62920eec1c6d1b76851ba37f  docs/umsetzung.md
- blob:8981c4949fda79deb48ab91e03867c1df1a3d577  paula/dienst.py
- blob:7a71e103b3db58616f150371d05ef0e35a82532e  paula/konnektor.py
- blob:cb227d86eae500790b4595554ee2de0c1b28b0aa  paula/speicher.py
- blob:2bbd771d19f133459cc3b1a89180883b5a6c358c  paula/texte_de.py
- blob:7cc25e1fc6041e7f23502b72d455938fe4d920e3  paula/texte_en.py
- blob:130500720501e23e4a7093838199826502890bba  paula/web/app.js
- blob:6dedaa59b378e28ba345b59f74504e4c88423046  paula/web/sw.js
- blob:c36167305d4dcfd920b242dac17ba24809a3e9a5  tests/notizen_stand.json
- blob:023ccebc1bc4b7406b68a70c5e11034863337f34  tests/test_oberflaeche.py
- fp:154ab4fea04a9e622af5055b0869797ba7b7667cc991fe7397aee878a70cd75b  docs/artifacts/symbol-je-event/ac19.md
- fp:0de278b01621caff3cb4bb3550fe6fa908fecdbeb549f21efae3369c85cd99d4  docs/umsetzung.md
- fp:c67f26b0e5f3a18d68f833aa113cb3aff68e320e76c30ee0e5aa8c993dca3f95  paula/dienst.py
- fp:e5d51d50692df7f894c7017e8bcf6e8c76b2aab1d1424c65fd03318645a0ad10  paula/konnektor.py
- fp:82f3f210cb27465cd2ff0ee681289549f82cb17c74ec45d811fabfff4e8c042b  paula/speicher.py
- fp:aaa57550fdf38e813a3ea60ae43433a1f03340943e276120777d2f7e9486045e  paula/texte_de.py
- fp:16a72df1a28adef5cedc2f7b8b4d09a2a1d0d01e1d3a6d9cf01592d6aea6b578  paula/texte_en.py
- fp:ebf536079c337e3e9dfc139c82ee5a76c360d90e36124057d20c514b049a72f3  paula/web/app.js
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  paula/web/sw.js
- fp:8b3ed77341f0a0a9de7dae37c7e906fc2b0fd07e0b979f5d1456286f48390f84  tests/notizen_stand.json
- fp:6cdcf3f6aa0d2a142c2c65b9bc3cbb15158a063fbe8aac6d45cd76e2c7564693  tests/test_oberflaeche.py
