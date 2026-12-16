# Adversary Dialog — event-name-startbildschirm
Spec: docs/specs/feature/event-name-startbildschirm.md
Datum: 2026-12-16 11:58

## Checkliste
- [x] **AC-1 (Manifest je Event):** GIVEN zwei Events „Weihnachtstage“ und „Gartenfest“ WHEN `/e/<s>?manifest` für beide abgerufen wird THEN lauten `name` und `short_name` je Event genau auf dessen Titel, `id` ist `/e/<s>` des jeweiligen Events (also verschieden), `start_url` ist `/e/<s>`, `scope` ist bei beiden `/`, und `display` bleibt `standalone`. Test: `tests/test_dienst.py::test_installierbare_app_startet_im_event` (angepasst) und neuer Test für zwei Events.
- [x] **AC-2 (Umbenennung):** GIVEN ein Event hat das Manifest geliefert WHEN es umbenannt wird und das Manifest erneut abgerufen wird THEN trägt es den neuen Titel in `name` und `short_name`, ohne dass der Vorrat des Service Workers etwas ändert. Test: `tests/test_dienst.py` (neuer Test) und `tests/test_oberflaeche.py` (Adresse `?manifest` geht ins Netz, nicht in den Vorrat).
- [x] **AC-3 (Sonderzeichen):** GIVEN ein Event mit dem Titel `Omas „Runder“ 70.: Fête & 🎉` WHEN das Manifest abgerufen wird THEN stehen Anführungszeichen, Umlaute und Emoji unverfälscht in `name` und `short_name`. Test: `tests/test_dienst.py` (neuer Test, erfundener Titel).
- [x] **AC-4 (Meta-Angabe trägt den Titel):** GIVEN ein Event „Weihnachtstage“ WHEN die Seite gezeichnet ist THEN hat `apple-mobile-web-app-title` den Wert „Weihnachtstage“; kommt die Seite aus dem Vorrat des Service Workers (Seite offline geöffnet) gilt dasselbe; nach Umbenennung und Neuladen trägt sie den neuen Titel. Test: `tests/test_oberflaeche.py::test_meta_angabe_traegt_den_titel_des_events`.
- [x] **AC-5 (Seiten ohne Event):** GIVEN die Seiten ohne Event (`info.html`, `link.html`, `neu.html`, `betreiber.html`) und die Vorlage `index.html` WHEN ihr Quelltext gelesen wird THEN steht in jeder `<title>Paula plant</title>`, `index.html` trägt als Vorlage die Meta-Angabe „Paula plant“, und keine der vier Seiten ohne Event verweist auf ein Manifest; eine Adresse mit unbekanntem Event liefert unter `?manifest` weiter 404. Test: `tests/test_auslieferung.py` (neuer Test) und der bestehende Manifest-Test in `tests/test_dienst.py`.
- [x] **AC-6 (Bleibt im Event der Adresse):** GIVEN die installierte App (`standalone`), zuletzt war „Gartenfest“ offen WHEN die Adresse von „Weihnachtstage“ als `start_url` geöffnet wird THEN zeigt `#titel` „Weihnachtstage“ und die Adresse bleibt `/e/<schlüssel von Weihnachtstage>`; `sessionStorage` enthält kein `paula.gestartet` mehr. Test: `tests/test_oberflaeche.py::test_installierte_app_bleibt_im_event_der_adresse` (ersetzt `test_installierte_app_springt_in_das_zuletzt_geoeffnete_event`).
- [x] **AC-7 (Infoseite-Startknopf):** GIVEN ein Gerät, das „Gartenfest“ zuletzt geöffnet hat (`paula.events`, `paula.zuletzt`) WHEN die Infoseite geöffnet wird THEN führt „Zu deinen Events“ weiter in „Gartenfest“ (`/e/<schlüssel>`); `paula.zuletzt` wird beim Öffnen eines Events weiter geschrieben. Test: bestehende Tests der Infoseite in `tests/test_oberflaeche.py` bleiben grün, dazu eine Prüfung von `paula.zuletzt`.
- [x] **AC-8 (Wortlaut der Texte):** GIVEN beide Kataloge WHEN die Texte gelesen werden THEN haben `texte_de.py` und `texte_en.py` dieselben Schlüssel, die sieben geänderten Schlüssel der Tabelle haben genau den dortigen Wortlaut, und die Wortlaut-Tests zu #26 (`app.installhinweis.…`, `app.installieren.…`) prüfen den neuen Wortlaut. Test: `tests/test_auslieferung.py` (neue und angepasste Wortlaut-Tests).
- [x] **AC-9 (Notiz 12):** GIVEN die Kataloge WHEN geprüft THEN hat Notiz 12 in beiden Sprachen den Wortlaut der Tabelle (ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), und die Notiznummern laufen lückenlos 1 bis 12. Test: neuer Wortlaut-Test in `tests/test_auslieferung.py` und `test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig`.
- [x] **AC-10 (Stand):** GIVEN `tests/notizen_stand.json` WHEN der Stand geprüft wird THEN ist der letzte Schlüssel `STAND_DER_APP` mit dem Wert 12 und der Stand von Notiz 11 steht unverändert davor. Test: `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.
- [x] **AC-11 (Notiz erscheint):** GIVEN eine Person, die die App mit Stand 11 kennt WHEN die neue Version geladen ist THEN zeigt der Hinweis „Neue Version“ die Notiz 12 mit Satz und beiden Punkten in der Sprache der Person. Test: `tests/test_oberflaeche.py` (Muster Abschnitt „Neue Version“, erfundene Versionswörter).
- [x] **AC-12 (Nachweis im iOS-Simulator):** GIVEN zwei erfundene Events auf einem Simulator-iPhone WHEN beide über „Zum Home-Bildschirm“ abgelegt werden THEN schlägt iOS als Namen den jeweiligen Titel vor (nicht „Paula“), zwei Symbole liegen nebeneinander und jedes öffnet sein Event; ein Bild je Schritt liegt unter `docs/artifacts/event-name-startbildschirm/`. Prüfung: Claude spielt den Ablauf im Simulator mit dem auszuliefernden Stand durch und legt die Bilder ab (kein Test in der Testreihe, keine Aktion auf echten Geräten).
- [x] **AC-13 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` gelesen wird THEN steht im Abschnitt „Installierbar“ nicht mehr „eine App, nicht eine je Event“, sondern: `id` und Name je Event, `scope` `/`, Meta-Angabe als Rückfall, kein Sprung beim Start, `paula.zuletzt` bleibt für die Infoseite, die Messergebnisse (Reihenfolge `short_name` vor Meta-Angabe, Manifest einmal beim Laden, eigener Speicher je Symbol) und die bekannten Grenzen. Prüfung: Durchsicht durch Claude vor der Auslieferung.

## Dialog

### Runde 1
**Adversary:** Alle Punkte gegen Code und Tests geprüft. Gezielte Läufe: `tests/test_dienst.py` und `tests/test_auslieferung.py` 107 passed; neun gezielte Tests aus `tests/test_oberflaeche.py` (Bleibt im Event, Meta-Angabe, Manifest am Vorrat vorbei, Notiz 12, Infoseite, `paula.zuletzt`) 9 passed; `node --check` für `app.js` ohne Fehler. Widerlegungsversuche: Sonderzeichen im Titel (Anführungszeichen, Backslash, spitze Klammern, `&`, Emoji) kommen unverfälscht in Manifest und Meta an; Umbenennung wirkt im Manifest sofort und in der Meta nach Neuladen, auch offline aus dem Vorrat; unbekanntes Event liefert unter `?manifest` weiter 404; der Schlüssel ist URL-sicher (`token_urlsafe`), die `id` braucht keine Kodierung; vom Sprung ist nichts übrig (`paula.gestartet` kommt nur noch in Tests als Gegenprobe vor); `paula.zuletzt` wird weiter geschrieben, abgeräumt und von der Infoseite gelesen; alle zehn Zeilen der Texttabelle stimmen in beiden Sprachen Zeichen für Zeichen; Stand 208afa674eeb5b10 mit Wert 12, Eintrag für 11 unverändert davor. AC-12 in Runde 1 „Beweis ausstehend“.
Befunde: F001 (LOW, toter Schlüssel `app.name.kurz`), F002 (LOW, veraltete Doku-Zeile).
Nachfragen für Runde 2: Bilder je Schritt für AC-12 mit Bezug zum auszuliefernden Stand; Doku-Zeile; Umgang mit F001; Gesamtlauf; Herkunft der Vorbedingungen.
**Implementierer:** Bilder und Korrekturen für Runde 2 zugesagt.

### Runde 2
**Adversary:** AC-12 geprüft an den fünf neuen Bildern. Das Zeitstempel-Datum der Dateien ist 16.12. 12:10, der Stand der App ist per `dienst.STAND_DER_APP` nachgerechnet: 208afa674eeb5b10, gleich dem Eintrag in `tests/notizen_stand.json`.
- `nachweis-1-vorschlag-weihnachtstage.png`: Blatt „Zum Home-Bildschirm“, vorgeschlagener Name „Weihnachtstage“ (nicht „Paula“).
- `nachweis-2-vorschlag-gartenfest.png`: vorgeschlagener Name „Gartenfest“.
- `nachweis-3-startbildschirm.png`: zwei Symbole nebeneinander, beschriftet „Weihnachtstage“ und „Gartenfest“.
- `nachweis-4-start-weihnachtstage.png` und `nachweis-5-start-gartenfest.png`: jedes Symbol öffnet sein Event (Kopf „Weihnachtstage“ mit 23. bis 27. Dezember, Kopf „Gartenfest“ mit 11. bis 13. Juni); beide fragen einmal „Wer bist du?“, also eigener Speicher je Symbol wie gemessen. Die Adresse in den Bildern ist die lokale Wegwerf-Adresse, keine echten Daten.
Bewertung der weißen Startbilder (2 und 6 Sekunden nach dem Antippen, einmal nach 15 Sekunden vollständig): Die Änderung entfernt am Start nur den Sprungblock (`paula/web/app.js`, vorher Zeilen 90 bis 96) und setzt die Meta-Angabe erst in `zeichnen()` (`paula/web/app.js:442`), also nach dem Laden des Plans; sie fügt nichts hinzu, was den Start blockieren oder verlängern könnte. Das Manifest ist unabhängig von der Seite (`paula/dienst.py:171`). Dass das Bild bei erneutem Öffnen nach 2 Sekunden da ist und der Kaltstart des Simulators beteiligt war, passt zur Deutung des Implementierers. Nicht beweisbar ist es mit den Bildern, daher F003 als LOW-Beobachtung, keine Blockade.
Doku: `docs/umsetzung.md` Zeile 237 korrigiert (F002 behoben); `app.name.kurz` bleibt bewusst stehen und ist dort dokumentiert (F001 akzeptiert). Der Stand ist unverändert (208afa674eeb5b10).
Offen: Der Gesamtlauf der Testreihe über `qa_gate` läuft gesondert; das Urteil gilt vorbehaltlich dieses Laufs.
Nachfragen: keine weiteren.
**Implementierer:** Bilder und Doku-Korrektur geliefert; weißer Start als Kaltstart des Simulators gedeutet; F001 bewusst belassen.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: paula/dienst.py:183
  Evidence: `name` und `short_name` sind der Titel; `id` und `start_url` sind `/e/<s>`, `scope` `/`, `display` `standalone`; Test `tests/test_dienst.py` mit zwei Events grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: paula/dienst.py:171
  Evidence: `_manifest()` liest den Titel bei jedem Abruf neu; `Cache-Control: no-cache`; der Vorrat enthält kein Manifest (Test in `tests/test_oberflaeche.py`).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: paula/dienst.py:183
  Evidence: Titel mit Anführungszeichen, Umlauten, Backslash, spitzen Klammern, `&` und Emoji kommen unverfälscht an (Test grün).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: paula/web/app.js:442
  Evidence: `zeichnen()` setzt `apple-mobile-web-app-title` auf den Titel; Test deckt Netz, Vorrat offline und Umbenennung mit Neuladen ab.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: paula/dienst.py:171
  Evidence: Seiten ohne Event tragen `<title>Paula plant</title>` und kein Manifest, `index.html` die Vorlage; unbekanntes Event liefert 404 unter `?manifest`.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: paula/web/app.js:53
  Evidence: Der Sprungblock samt `paula.gestartet` ist entfernt; der Kommentar bei `MERK_ZULETZT` beschreibt das neue Verhalten; Test `test_installierte_app_bleibt_im_event_der_adresse` grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: paula/web/app.js:39
  Evidence: `eventMerken()` schreibt `paula.zuletzt` weiter, `eventVergessen()` räumt es ab; die Infoseite liest es unverändert; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: paula/texte_de.py:195
  Evidence: Die sieben geänderten Schlüssel stehen in Deutsch (Zeilen 195, 197, 229, 236, 237, 239, 707) und Englisch (Zeile 194 und folgende) mit dem Wortlaut der Spec-Tabelle.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: paula/texte_en.py:191
  Evidence: Notiz 12 in Deutsch (`paula/texte_de.py:192`) und Englisch (`paula/texte_en.py:191`) mit Satz und zwei Punkten, einzeilig, ohne Klammern; Nummern lückenlos.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: paula/texte_de.py:192
  Evidence: Der Stand 208afa674eeb5b10 mit Wert 12 steht als letzter Eintrag, der Eintrag für 11 davor unverändert; `dienst.STAND_DER_APP` liefert den Wert.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: paula/texte_en.py:191
  Evidence: Der Hinweis „Neue Version“ zeigt Satz und beide Punkte der Notiz 12 in de und en (Test grün).
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: paula/dienst.py:171
  Evidence: Fünf Bilder `nachweis-1` bis `nachweis-5` unter `docs/artifacts/event-name-startbildschirm/`: Vorschlag „Weihnachtstage“ und „Gartenfest“, zwei Symbole nebeneinander, jedes öffnet sein Event; Stand 208afa674eeb5b10.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: paula/web/app.js:442
  Evidence: `docs/umsetzung.md` Abschnitt „Installierbar, ein Symbol je Event“ nennt `id` und Name je Event, `scope` `/`, Meta-Angabe als Rückfall, keinen Sprung, `paula.zuletzt` für die Infoseite, Messergebnisse und Grenzen; Zeile 237 korrigiert.
  Status: CONFIRMED

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: anti_pattern
  Code reference: paula/texte_de.py:299
  Description: Der Schlüssel `app.name.kurz` (englisch `paula/texte_en.py:298`) wird nach der Änderung nirgends mehr gelesen, weil `_manifest()` den Titel des Events nimmt.
  Spec requirement: Texte — alle anderen Texte bleiben unverändert.
  Conflict: Toter Text; kein Fehler, die Kataloge sind deckungsgleich.
  Remediation: Bewusst stehen gelassen und in `docs/umsetzung.md` Zeile 237 dokumentiert; später mit anderem Textaufräumen entfernen. Status: akzeptiert.

Finding:
  ID: F002
  Severity: LOW
  Category: spec_violation
  Code reference: paula/dienst.py:171
  Description: `docs/umsetzung.md` Zeile 237 nannte `app.name` und `app.name.kurz` noch für die installierte App, obwohl `_manifest()` den Titel des Events nimmt.
  Spec requirement: AC-13 — Doku nachgezogen.
  Conflict: Veraltete Aussage in der Doku.
  Remediation: In Runde 2 korrigiert. Status: behoben.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:442
  Description: Im Simulator war das Bild des Starts nach 2 und 6 Sekunden teils weiß, nach 15 Sekunden vollständig. Die Änderung entfernt beim Start nur Code und setzt die Meta-Angabe nach dem Laden des Plans.
  Spec requirement: AC-6 — die App bleibt im Event der Adresse.
  Conflict: Keiner nachweisbar; Kaltstart von WebKit im Simulator ist die wahrscheinliche Ursache, belegt nur durch das schnellere Öffnen beim zweiten Mal.
  Remediation: Kein Eingriff; bei einer Messung auf echtem Gerät durch die Auftraggeberin beobachten. Status: Beobachtung, keine Blockade.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Umsetzung hat den Widerlegungsversuchen standgehalten.
Tests: gezielt 116 bestanden (107 + 9), 0 fehlgeschlagen, 0 übersprungen; die ganze Testreihe läuft gesondert über qa_gate, das Urteil gilt vorbehaltlich dieses Laufs.
Edge cases: Sonderzeichen, Umbenennung, unbekanntes Event, Meta aus dem Vorrat, Reste des Sprungs, `paula.zuletzt`, Infoseite geprüft, keine gebrochen.
Regressions: keine gefunden.
Checklist: 13/13 Punkte belegt; offene Befunde: nur LOW (F001 akzeptiert, F002 behoben, F003 Beobachtung).

## Geprüfte Dateien

- sha256:a135eb1c6a6465fc807537e9f9d7c5c266e1f99d31be8c21a292adb19f392080  paula/dienst.py
- sha256:85553435bbd3bc47f49ec6d0e14b9ec3f8ab9737c8d475939e0f0c54c9e8a356  paula/texte_de.py
- sha256:be0931c4c962aa54c7805329d66f0d0cb052438ff918135edc9b7c4d1da8a8ea  paula/texte_en.py
- sha256:1b208b4c22a14d9e0da88643f9f51173179804eb5dcf8e1213384dbec66aa09b  paula/web/app.js

## Prüfbasis

- base: ea1097aa8445027143354400568d842c829fba4a
- blob:8415102a688a10381070b83bd9025446606b17cb  paula/dienst.py
- blob:6a94abaf717ca5f26f2517a6a8177759570c690d  paula/texte_de.py
- blob:fba8b8d0d8a4635c9d55ddebdf30339247b47020  paula/texte_en.py
- blob:fab71f1a438e3cfacba5d4ed08b5c3a6bfc0f825  paula/web/app.js
- fp:f6acd0cbe4488c0b0512be770cb40f2ec1dfd3b5e8aba10c2367d361c6b040b0  paula/dienst.py
- fp:a14254a0ce4389c600b47d1dd674211f4a42cf4fc99aef2bf93e5edb37904c9c  paula/texte_de.py
- fp:36608dc16cb3a825aafd596d2f2a036c8dacdc7f3e3eb38016e75087c0e7c758  paula/texte_en.py
- fp:f5ec96f47af50c1b8130cdd720ceef336e145351f779767abcad4837c5c594a4  paula/web/app.js
