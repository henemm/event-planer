# Adversary Dialog — fix-9-emoji-pruefung
Spec: docs/specs/bugfix/fix-9-emoji-pruefung.md
Datum: 2026-12-06 11:26

## Checkliste
- [x] **Input:** Werte für `emoji` bei Einträgen, Arten und Personen über Web, Konnektor und das Feld „Eigenes Emoji“.
- [x] **Output:** Dienst und Browser nehmen dieselben Werte an; „→“ und 🈀 werden abgelehnt, die genannten Symbol-Emojis angenommen.
- [x] **Side effects:** Keine; keine Datenmigration.
- [x] **AC-1:** Given der Dienst mit der neuen Bereichstabelle / When „→“ (U+2192) und 🈀 (U+1F200) als `emoji` gesetzt werden / Then lehnt `emoji_lesen` beide mit dem Fehler `emoji` ab.
- [x] **AC-2:** Given der Dienst / When ☀️, ✈️, ❤️, ⭐, ✔, ➡️ und ↔️ gesetzt werden / Then werden alle angenommen und unverändert zurückgegeben; die bisherigen Gut-Fälle (🦒 🏔️ 👍🏽 👨‍👩‍👧‍👦 🇦🇹 1️⃣ 🏴󠁧󠁢󠁳󠁣󠁴󠁿) bleiben angenommen.
- [x] **AC-3:** Given ein gespeicherter Eintrag mit dem regelwidrigen Wert „→“ als Emoji / When ein anderes Feld des Eintrags geändert wird / Then bleibt das Emoji „→“ erhalten; nur ein neu gesetztes `emoji` wird geprüft.
- [x] **AC-4:** Given das Feld „Eigenes Emoji“ / When eine Kennzeichen-Flagge ohne Abschlusszeichen (🏴 mit Kennzeichen, ohne U+E007F) eingegeben wird / Then zeigt die App die Meldung „Bitte genau ein Emoji eingeben, keinen Text.“ und übernimmt nichts; mit Abschlusszeichen (🏴󠁧󠁢󠁳󠁣󠁴󠁿) wird sie übernommen.
- [x] **AC-5:** Given das Feld „Eigenes Emoji“ / When ein Emoji mit doppeltem Variantenzeichen (zwei U+FE0F hintereinander) eingegeben wird / Then wird es im Browser abgelehnt, wie es der Dienst ablehnt.
- [x] **AC-6:** Given das Feld „Eigenes Emoji“ / When die Familie mit vier Hauttönen (👨🏽‍👩🏽‍👧🏽‍👦🏽, 11 Zeichen) eingegeben wird / Then ist das Feld nicht gekappt (`maxlength` ist 32), der Browser nimmt sie an, und nach dem Speichern trägt der Eintrag sie auch im Dienst.
- [x] **AC-7:** Given das Feld „Eigenes Emoji“ / When die Eigenschaft `maxlength` gelesen wird / Then beträgt sie 32; And Given eine Folge von 17 Zeichen, die in 32 UTF-16-Einheiten passt / When sie gespeichert werden soll / Then lehnt der Dienst sie wegen der Grenze `EMOJI_LAENGE` von 16 Zeichen ab.
- [x] **AC-8:** Given der Dienst / When die Familie mit vier Hauttönen als `emoji` gesetzt wird / Then wird sie angenommen (11 Zeichen, unter der Grenze von 16).
- [x] **AC-9:** Given Chromium und der Dienst / When für jeden Codepunkt von U+0000 bis U+10FFFF (ohne Ersatzzeichen) Chromium die Eigenschaft Extended_Pictographic meldet / Then sagt `emoji_lesen` für das Einzelzeichen dasselbe: angenommen genau dann, wenn Chromium „ja“ meldet (Ziffern, „#“ und „*“ allein sind kein Emoji und in beiden abgelehnt).
- [x] **AC-10:** Given eine gemeinsame Randfallliste zusammengesetzter Folgen (→, 🈀, Kennzeichen-Flagge mit und ohne Abschluss, doppeltes U+FE0F, Familie mit vier Hauttönen, 🇦🇹🇩🇪, ❤️❤️, 1️⃣, „x“, „🎉x“) / When Dienst und Browser (`einEmoji`) jede Folge beurteilen / Then kommen beide zu demselben Ergebnis (angenommen oder abgelehnt).
- [x] **AC-11 (F004):** Given eine Karte mit Titel, Uhrzeit und Zusatzfeldern / When der zugängliche Name von `.cb` gelesen wird / Then enthält er den ganzen sichtbaren Text der Karte (Titel, Zeit, Zusatzfelder), nicht nur den Titel (WCAG 2.5.3).
- [x] **AC-12 (F005):** Given der Kontrasttest hell und dunkel / When er läuft / Then wird vor dem axe-Lauf erwartet, dass `.prog` sichtbar ist; ist es verborgen, schlägt der Test fehl, statt unbemerkt nichts zu prüfen.
- [x] **AC-13 (F006):** Given die Tipp-Probe `TIPP` für den Haken `.chk` (46 px) / When an einem Punkt ±22 px (44 px) um die Mitte getippt wird / Then trifft der Tipp den Haken (nicht den Titel und nicht die Nachbarkarte); die Probe prüft die Fläche damit auf 44 px statt bisher 42 px.
- [x] **AC-14 (F008):** Given eine Art in den Einstellungen mit einem freien Emoji außerhalb der Auswahl / When das Emoji-Fenster der Arten geöffnet wird / Then zeigt der Knopf dieses Emoji, es steht nicht unter den 48 Vorgaben, und es bleibt nach dem Speichern erhalten.
- [x] **AC-15:** Given der gesamte Bestand / When `pytest` läuft / Then sind alle Tests grün, darunter `tests/test_dienst.py::test_emoji_wird_geprueft` und `tests/test_konnektor.py::test_emoji_wird_geprueft` mit den erweiterten Listen.

## Dialog

### Runde 1
**Adversary:** Testlauf `.venv/bin/python -m pytest tests/ -q`: 292 passed, 0 failed, 0 skipped (Ausgabe in test-run-output.txt; `qa_gate.py --run` verweigert, da `qa_gate.test_command` nicht konfiguriert ist). Eigene Probe (Skript im Scratchpad, nicht unter tests/): 43 Randfälle (→, 🈀, Flagge mit/ohne Abschluss, doppeltes FE0F, FE0F nach Hautton, doppelter Hautton, ZWJ am Rand/doppelt, Tastenzeichen, VS15, 17 Herzen, Regionalzeichen, 🏴+FE0F, Familie mit vier Hauttönen) durch `emoji_lesen` und durch die echte `EMOJI_FORM`/`einEmoji` aus app.js in Chromium geschickt: Dienst und Browser stimmen bei allen überein (einzige Abweichung ist der leere String, der im Dienst gewollt gilt).
- AC-1/AC-2/AC-8: Dienst lehnt → und 🈀 ab, nimmt die Symbol-Emojis und die Familie an (Code reference: paula/regeln.py:66-89, Test tests/test_regeln.py:69). PROVEN.
- AC-3: speicher.py:709 prüft nur bei geändertem Wert; Test tests/test_regeln.py:82. PROVEN.
- AC-4..AC-7: Browser-Bauform paula/web/app.js:368-370, maxlength 32 in app.js:372; Probe bestätigt Flagge ohne Abschluss abgelehnt, mit Abschluss angenommen, doppeltes FE0F abgelehnt, Familie angenommen. LANG_17 (17 Zeichen, 17 UTF-16-Einheiten, gültige ZWJ-Herzen) wird vom Browser angenommen und vom Dienst allein wegen der Länge abgelehnt. PROVEN.
- AC-9/AC-10: Gleichlauf-Test über alle Codepunkte (tests/test_oberflaeche.py:2082) und Randfälle (:2105) laufen grün. PROVEN.
- AC-11..AC-14: Tests grün; Mutationsprobe siehe Runde 2. PROVEN.
- Frage (a): geänderte Tests. test_emoji_alter_regelwidriger_wert...: Der Original-Test verlangte, dass dasselbe „→“ erneut mitgeschickt abgelehnt wird; das widerspricht AC-3 („nur ein neu gesetztes emoji wird geprüft“) und dem unveränderten Produktionscode speicher.py:709/:484/:604 (`daten["emoji"] != bisher`) samt Konnektor-Erhalt. Die Änderung nimmt einen anderen regelwidrigen Wert (🈀), der weiter abgelehnt werden muss, und ergänzt die Prüfung, dass das alte „→“ erhalten bleibt: begründet, nicht schwächer, eher schärfer. maxlength-Test: `get_by_text(...).first` traf den verborgenen Hinweis des Felds (gleicher Wortlaut); neu `get_by_role("status").filter(has_text=...)` prüft die sichtbare Meldung des Dienstes (index.html:45 role=status) – strenger und sachgerecht.
**Implementierer:** (nicht befragt; Spec-only-Prüfung)

### Runde 2
**Adversary:** Mutationsproben mit Wiederherstellung der Datei (Diff-Stat danach wieder identisch):
- `.card .chk{z-index:1}` entfernt: `test_tippziele_mindestens_44px` (beide Größen) schlägt fehl bei „.done .chk (44 px)“. Die Zeile ist also nötig (das abgeblendete Emoji erledigter Karten liegt sonst über der Tippfläche). z-index 1 liegt unter .top (5), .fab (6), body::before (10); keine Überdeckungsgefahr, Dialoge liegen in der Top-Layer.
- `.chk::after{inset:-12px}` zurück auf -11px: derselbe Test schlägt bei „.chk (44 px)“ fehl. Die Änderung ist nötig und der Test greift wirklich auf ±22 px. `test_haken_tippflaeche_bleibt_auf_der_karte` (Tipp 2 px außerhalb der Karte trifft den Haken nicht) bleibt mit -12 grün; `.vh .chk::after` (-8) bleibt unberührt.
- app.css ist in der Spec nicht aufgeführt, aber zwingende Folge von AC-13 (46 statt 44 px Fläche): Dokumentationslücke der Spec, kein Fehler im Code.
- AC-12: Zeile tests/test_oberflaeche.py:1512 erwartet `.prog` sichtbar vor axe. AC-11: Test :1525ff prüft alle sichtbaren Zeilen im Namen von `.cb`. AC-14: :1999ff Arten mit freiem Emoji.
- UTF-16-Grenze: 16 Zeichen belegen höchstens 32 Einheiten, passt in maxlength 32; kein Kappen gültiger Werte.
- Bestandswerte: Alte Werte bleiben beim Ändern anderer Felder (Test); Personen und Arten gleich (speicher.py:484, :604).
- Restrisiko (kein Befund): Bereichstabelle ist fester Unicode-Stand von Chromium; neuere Emojis in neuerem Browser nimmt der Dienst an, ein älterer Browser lehnt ab (in der Spec als bekannte Einschränkung). Der Gleichlauf-Test fängt Drift des Chromiums der Testumgebung.
**Implementierer:** (nicht befragt)

## Findings
Keine Befunde (CRITICAL/HIGH/MEDIUM). LOW-Hinweis F001: Spec listet app.css nicht unter Affected Files, obwohl die Änderung nötig ist 
  Code reference: paula/web/app.css:332. Kein Handlungsbedarf am Code.

## Confirmations
Confirmation: AC-1, AC-2, AC-8
  Code reference: paula/regeln.py:66
  Evidence: Bereichstabelle Extended_Pictographic, Probe und Tests grün. CONFIRMED
Confirmation: AC-3
  Code reference: paula/regeln.py:106
  Evidence: Prüfung nur bei neu gesetztem Wert (speicher.py:709), Test grün. CONFIRMED
Confirmation: AC-4, AC-5, AC-6, AC-7
  Code reference: paula/web/app.js:368
  Evidence: Browser-Bauform und maxlength 32, Probe in Chromium. CONFIRMED
Confirmation: AC-9, AC-10
  Code reference: paula/web/app.js:370
  Evidence: Gleichlauf Einzelzeichen und Randfälle. CONFIRMED
Confirmation: AC-11..AC-14
  Code reference: paula/web/app.css:334
  Evidence: Tippfläche 46 px und z-index nötig (Mutation schlägt an). CONFIRMED
Confirmation: AC-15 – 292 passed, 0 failed, 0 skipped. CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); keine Tabelle angehängt. Manuell geprüft: Feld `emoji` wird in speicher.py (Einträge :709, Arten :592/:604, Personen :475/:484) ausschließlich über `regeln.emoji_lesen` geschrieben; Bedingung davor: nur bei neu gesetztem, vom Bestand abweichendem Wert; Test für diesen Weg: test_regeln.py::test_emoji_alter_regelwidriger_wert_bleibt_bei_anderer_aenderung (Eintrag), test_speicher.py (Konnektor-Erhalt); für Arten und Personen kein eigener Test des Erhalt-Wegs (keine Änderung dieser Spec, kein Befund).

## Verdict
VERDICT: VERIFIED
Tests: 292 passed, 0 failed, 0 übersprungen
Edge cases: alle geprüft, keine gebrochen
Regressions: keine
Checklist: 18/18 Punkte bewiesen

## Geprüfte Dateien

- sha256:ce6d4567958873b92d7965460df42b024437c16a833481f86c8bb6ade1987279  paula/regeln.py
- sha256:414eb328918576888e51239ed14c78ccc4af3a0dbadf77fede5decd06546ecaa  paula/web/app.css
- sha256:856f37b292345029a1d525a188ce73465689b04fdfeb25167adc349437082990  paula/web/app.js

## Prüfbasis

- base: 8423845c5ec6911096625d3782960e6d36dd16e4
- blob:7cee3cf47c1ba82553734b4b6619d3229ae859c2  paula/regeln.py
- blob:a915decd8f6776e58a26c7272b699b86a7188c64  paula/web/app.css
- blob:2ba59becb0a452718e455443db51cd25747b9e5c  paula/web/app.js
- fp:614fb2ae7f8b2ff6b4945f0403a782bbf70ca7a9ca743a8d03087b00fdb2596f  paula/regeln.py
- fp:9ca0f365195875d2198a5c414d8a92b35612f6e03dd45161131d8adf5febf74d  paula/web/app.css
- fp:b52e46c5b7c96de53c2a589766ee66d1b4fb94510970c4c328363b2b11f0f88d  paula/web/app.js

## Geprüfte Dateien

- sha256:ce6d4567958873b92d7965460df42b024437c16a833481f86c8bb6ade1987279  paula/regeln.py
- sha256:414eb328918576888e51239ed14c78ccc4af3a0dbadf77fede5decd06546ecaa  paula/web/app.css
- sha256:856f37b292345029a1d525a188ce73465689b04fdfeb25167adc349437082990  paula/web/app.js

## Prüfbasis

- base: 8423845c5ec6911096625d3782960e6d36dd16e4
- blob:7cee3cf47c1ba82553734b4b6619d3229ae859c2  paula/regeln.py
- blob:a915decd8f6776e58a26c7272b699b86a7188c64  paula/web/app.css
- blob:2ba59becb0a452718e455443db51cd25747b9e5c  paula/web/app.js
- fp:614fb2ae7f8b2ff6b4945f0403a782bbf70ca7a9ca743a8d03087b00fdb2596f  paula/regeln.py
- fp:9ca0f365195875d2198a5c414d8a92b35612f6e03dd45161131d8adf5febf74d  paula/web/app.css
- fp:b52e46c5b7c96de53c2a589766ee66d1b4fb94510970c4c328363b2b11f0f88d  paula/web/app.js

## Geprüfte Dateien

- sha256:ce6d4567958873b92d7965460df42b024437c16a833481f86c8bb6ade1987279  paula/regeln.py
- sha256:414eb328918576888e51239ed14c78ccc4af3a0dbadf77fede5decd06546ecaa  paula/web/app.css
- sha256:856f37b292345029a1d525a188ce73465689b04fdfeb25167adc349437082990  paula/web/app.js

## Prüfbasis

- base: 8423845c5ec6911096625d3782960e6d36dd16e4
- blob:7cee3cf47c1ba82553734b4b6619d3229ae859c2  paula/regeln.py
- blob:a915decd8f6776e58a26c7272b699b86a7188c64  paula/web/app.css
- blob:2ba59becb0a452718e455443db51cd25747b9e5c  paula/web/app.js
- fp:614fb2ae7f8b2ff6b4945f0403a782bbf70ca7a9ca743a8d03087b00fdb2596f  paula/regeln.py
- fp:9ca0f365195875d2198a5c414d8a92b35612f6e03dd45161131d8adf5febf74d  paula/web/app.css
- fp:b52e46c5b7c96de53c2a589766ee66d1b4fb94510970c4c328363b2b11f0f88d  paula/web/app.js
