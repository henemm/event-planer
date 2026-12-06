---
entity_id: fix-9-emoji-pruefung
type: bugfix
created: 2026-12-06
updated: 2026-12-06
status: draft
workflow: fix-9-emoji-pruefung
version: "1.0"
tags: [emoji, oberflaeche, tests]
---

# Emoji-Prüfung in Dienst und Browser angleichen, Prüflücken der Oberflächentests schließen (Rest von Issue #9)

## Approval

- [ ] Approved

## Purpose

Die Emoji-Regel „leer oder genau ein Emoji“ (AC-36 bis AC-38 der Spec `befunde-live-pruefung`) wird im Dienst und im Browser unterschiedlich geprüft: Der Dienst lässt Pfeile wie „→“ und das Zeichen 🈀 durch, die der Browser ablehnt, und der Browser nimmt Folgen an, die der Dienst ablehnt. Außerdem kappt `maxlength="16"` am Eingabefeld lange, zusammengesetzte Emojis wie eine Familie mit vier Hauttönen. Diese Änderung macht die Unicode-Eigenschaft Extended_Pictographic in beiden maßgeblich, belegt den Gleichlauf mit einem Test und schließt vier Prüflücken (F004, F005, F006, F008) in den Oberflächentests. Quelle der Einzelheiten: `docs/artifacts/befunde-live-pruefung/adversary-dialog.md` (Runde 1 und 2), Befund F003 bis F008.

## Source

- **File:** `paula/regeln.py`, `paula/web/app.js`, `tests/test_regeln.py`, `tests/test_oberflaeche.py`
- **Identifier:** `_EMOJI_GRUND`, `_EMOJI`, `emoji_lesen`, `EMOJI_LAENGE` (Dienst); `EMOJI_FORM`, `einEmoji`, `emojiFeld` (Browser); `TIPP` und die Tests zu Karte, Kontrast und Emoji-Auswahl

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/regeln.py` (`emoji_lesen`) | module | Prüfung im Dienst; wird von `paula/speicher.py` (Einträge, Arten, Personen), Web-Schnittstelle und Konnektor verwendet und bleibt in der Signatur unverändert |
| `paula/web/app.js` | module | Prüfung im Browser (`EMOJI_FORM`, `einEmoji`) und Eingabefeld „Eigenes Emoji“ |
| `paula/texte_de.py`, `paula/texte_en.py` | module | Meldung `emoji.falsch` und Fehlertext des Dienstes; unverändert |
| `docs/specs/bugfix/befunde-live-pruefung.md` | Spec | Ausgangsregel AC-36, AC-37, AC-38; diese Spec ergänzt nur die Randfälle |
| Playwright (Chromium), `axe-playwright-python` | Testwerkzeug | Gleichlauf-Test (Chromium kennt `\p{Extended_Pictographic}`) und die Prüflücken |
| `tests/beispiel.py` | Testdaten | Erfundene Beispieldaten |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/regeln.py` | MODIFY | `_EMOJI_GRUND` auf die genauen Bereiche von Extended_Pictographic bringen (aus Chromium ermittelt und fest eingetragen); Bauform und `EMOJI_LAENGE = 16` bleiben |
| `paula/web/app.js` | MODIFY | `EMOJI_FORM` in derselben Bauform wie der Dienst; `maxlength` am Feld von 16 auf 32 |
| `tests/test_regeln.py` | MODIFY | Randfälle in `EMOJI_GUT` und `EMOJI_SCHLECHT` |
| `tests/test_oberflaeche.py` | MODIFY | Gleichlauf-Test; Schließen der Prüflücken F004, F005, F006, F008 |

### Estimated Changes

- Files: 4
- LoC: etwa +90/-15

### Out of Scope

Die Bauform der Emoji-Prüfung (Variantenzeichen, Hautton, Verbindungszeichen, Flaggen, Tastenzeichen, Kennzeichen-Flagge), der Textkatalog, `paula/speicher.py` und der Konnektor bleiben unverändert. Bereits gespeicherte regelwidrige Werte werden nicht angefasst.

## Implementation Details

### Dienst (Punkt 1)

1. Die Bereiche für Extended_Pictographic werden einmalig aus Chromium ermittelt (je Codepunkt `\p{Extended_Pictographic}`) und als genaue Bereiche in `_EMOJI_GRUND` eingetragen; die bisherigen breiten Blöcke (←-⇿, ■-◿, ☀-➿, 🈀 und weitere) entfallen.
2. Damit gelten „→“ (U+2192) und 🈀 (U+1F200) nicht mehr als Emoji. Erlaubt bleiben ☀️ ✈️ ❤️ ⭐ ✔ ➡️ ↔️ (alle haben die Eigenschaft Extended_Pictographic).
3. Die Bauform (`_EMOJI_TEIL` mit höchstens einem U+FE0F und Hautton, Verbindung mit U+200D, Regionalzeichen-Paar, Tastenzeichen, Kennzeichen-Flagge mit Abschlusszeichen U+E007F) und die Grenze `EMOJI_LAENGE = 16` Zeichen bleiben.

### Browser (Punkt 2)

- `EMOJI_FORM` bekommt dieselbe Bauform wie der Dienst: Die Kennzeichen-Flagge (🏴 mit Kennzeichen) wird nur mit Abschlusszeichen U+E007F angenommen, je Teil steht höchstens ein U+FE0F, der Hautton höchstens einmal. Die Graphem-Zählung (`einEmoji`) bleibt.
- `maxlength` am Eingabefeld „Eigenes Emoji“ steigt von 16 auf 32, weil der Browser UTF-16-Einheiten zählt und 16 Zeichen des Dienstes bis zu 32 Einheiten sind. Die Grenze des Dienstes (16 Zeichen) bleibt die maßgebliche; sie trifft Folgen, die in 32 Einheiten passen, aber mehr als 16 Zeichen haben, mit der Meldung des Dienstes.
- Die Familie mit vier Hauttönen (11 Zeichen, 19 UTF-16-Einheiten) wird in beiden angenommen.

### Gleichlauf-Test (Punkt 3)

Chromium meldet je Codepunkt „Extended_Pictographic ja/nein“; der Dienst muss für das Einzelzeichen dasselbe sagen. Dazu kommt eine Liste zusammengesetzter Randfälle (gemeinsam für Dienst und Browser), die beide gleich beurteilen müssen. Gleichlauf heißt hier: Dienst und Browser nehmen dieselben Werte an und lehnen dieselben ab; Unterschiede bei der Länge (16 Zeichen im Dienst) sind ausdrücklich ausgenommen und eigens geprüft.

### Prüflücken (Punkt 4)

- F004: Der zugängliche Name von `.cb` enthält den ganzen sichtbaren Inhalt der Karte (Titel, Zeit, Zusatzfelder), nicht nur den Titel.
- F005: Vor dem axe-Lauf zum Kontrast wird erwartet, dass `.prog` sichtbar ist.
- F006: Die Tipp-Probe (`TIPP`) trifft bis ±22 px um die Mitte (44 px) statt ±21 px (42 px); `.chk` hat 46 px.
- F008: Ein freies Emoji außerhalb der Auswahl wird auch bei den Arten im Browser geprüft (angezeigt, beim Speichern erhalten).

### Bestandsdaten

Gespeicherte Werte, die der neuen, engeren Regel nicht genügen (etwa „→“ als Emoji), bleiben beim Ändern anderer Felder erhalten; geprüft wird nur, wenn `emoji` neu gesetzt wird.

## Expected Behavior

- **Input:** Werte für `emoji` bei Einträgen, Arten und Personen über Web, Konnektor und das Feld „Eigenes Emoji“.
- **Output:** Dienst und Browser nehmen dieselben Werte an; „→“ und 🈀 werden abgelehnt, die genannten Symbol-Emojis angenommen.
- **Side effects:** Keine; keine Datenmigration.

## Known Limitations

- Die Tabelle der Bereiche in `regeln.py` ist ein fester Stand der Unicode-Eigenschaft in Chromium; neue Unicode-Versionen erfordern ein erneutes Ermitteln. Der Gleichlauf-Test macht eine Abweichung sichtbar.
- Die Emoji-Tastatur kann keine Zeichen liefern, die der Browser nicht kennt; ältere Browser mit älterer Unicode-Tabelle können neue Emojis ablehnen, der Dienst nimmt sie an (maßgeblich bleibt der Dienst).

## Definition of Done

- [ ] Jedes Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

Testdateien: `R` = `tests/test_regeln.py`; `O` = `tests/test_oberflaeche.py` (Playwright Chromium, erfundene Daten aus `tests/beispiel.py`).

### Punkt 1: Dienst auf Extended_Pictographic

- **AC-1:** Given der Dienst mit der neuen Bereichstabelle / When „→“ (U+2192) und 🈀 (U+1F200) als `emoji` gesetzt werden / Then lehnt `emoji_lesen` beide mit dem Fehler `emoji` ab.
  - Test: `R::test_emoji_genau_eines` (Randfälle in `EMOJI_SCHLECHT`)
- **AC-2:** Given der Dienst / When ☀️, ✈️, ❤️, ⭐, ✔, ➡️ und ↔️ gesetzt werden / Then werden alle angenommen und unverändert zurückgegeben; die bisherigen Gut-Fälle (🦒 🏔️ 👍🏽 👨‍👩‍👧‍👦 🇦🇹 1️⃣ 🏴󠁧󠁢󠁳󠁣󠁴󠁿) bleiben angenommen.
  - Test: `R::test_emoji_genau_eines` (Randfälle in `EMOJI_GUT`)
- **AC-3:** Given ein gespeicherter Eintrag mit dem regelwidrigen Wert „→“ als Emoji / When ein anderes Feld des Eintrags geändert wird / Then bleibt das Emoji „→“ erhalten; nur ein neu gesetztes `emoji` wird geprüft.
  - Test: `R::test_emoji_alter_regelwidriger_wert_bleibt_bei_anderer_aenderung` (ruft den Speicher über `tests/beispiel.py` auf)

### Punkt 2: Browser in derselben Bauform

- **AC-4:** Given das Feld „Eigenes Emoji“ / When eine Kennzeichen-Flagge ohne Abschlusszeichen (🏴 mit Kennzeichen, ohne U+E007F) eingegeben wird / Then zeigt die App die Meldung „Bitte genau ein Emoji eingeben, keinen Text.“ und übernimmt nichts; mit Abschlusszeichen (🏴󠁧󠁢󠁳󠁣󠁴󠁿) wird sie übernommen.
  - Test: `O::test_emoji_feld_kennzeichen_flagge_nur_mit_abschluss`
- **AC-5:** Given das Feld „Eigenes Emoji“ / When ein Emoji mit doppeltem Variantenzeichen (zwei U+FE0F hintereinander) eingegeben wird / Then wird es im Browser abgelehnt, wie es der Dienst ablehnt.
  - Test: `O::test_emoji_feld_doppeltes_variantenzeichen_abgelehnt`
- **AC-6:** Given das Feld „Eigenes Emoji“ / When die Familie mit vier Hauttönen (👨🏽‍👩🏽‍👧🏽‍👦🏽, 11 Zeichen) eingegeben wird / Then ist das Feld nicht gekappt (`maxlength` ist 32), der Browser nimmt sie an, und nach dem Speichern trägt der Eintrag sie auch im Dienst.
  - Test: `O::test_emoji_feld_familie_mit_vier_hauttoenen_wird_angenommen`
- **AC-7:** Given das Feld „Eigenes Emoji“ / When die Eigenschaft `maxlength` gelesen wird / Then beträgt sie 32; And Given eine Folge von 17 Zeichen, die in 32 UTF-16-Einheiten passt / When sie gespeichert werden soll / Then lehnt der Dienst sie wegen der Grenze `EMOJI_LAENGE` von 16 Zeichen ab.
  - Test: `O::test_emoji_feld_maxlength_32_und_dienstgrenze_16_zeichen`; Dienst-Grenze zusätzlich `R::test_emoji_genau_eines` (17 Zeichen in `EMOJI_SCHLECHT`)
- **AC-8:** Given der Dienst / When die Familie mit vier Hauttönen als `emoji` gesetzt wird / Then wird sie angenommen (11 Zeichen, unter der Grenze von 16).
  - Test: `R::test_emoji_genau_eines` (Familie in `EMOJI_GUT`)

### Punkt 3: Gleichlauf Dienst und Browser

- **AC-9:** Given Chromium und der Dienst / When für jeden Codepunkt von U+0000 bis U+10FFFF (ohne Ersatzzeichen) Chromium die Eigenschaft Extended_Pictographic meldet / Then sagt `emoji_lesen` für das Einzelzeichen dasselbe: angenommen genau dann, wenn Chromium „ja“ meldet (Ziffern, „#“ und „*“ allein sind kein Emoji und in beiden abgelehnt).
  - Test: `O::test_emoji_gleichlauf_einzelzeichen_chromium_gegen_dienst`
- **AC-10:** Given eine gemeinsame Randfallliste zusammengesetzter Folgen (→, 🈀, Kennzeichen-Flagge mit und ohne Abschluss, doppeltes U+FE0F, Familie mit vier Hauttönen, 🇦🇹🇩🇪, ❤️❤️, 1️⃣, „x“, „🎉x“) / When Dienst und Browser (`einEmoji`) jede Folge beurteilen / Then kommen beide zu demselben Ergebnis (angenommen oder abgelehnt).
  - Test: `O::test_emoji_gleichlauf_randfaelle_dienst_und_browser`

### Punkt 4: Prüflücken der Oberflächentests

- **AC-11 (F004):** Given eine Karte mit Titel, Uhrzeit und Zusatzfeldern / When der zugängliche Name von `.cb` gelesen wird / Then enthält er den ganzen sichtbaren Text der Karte (Titel, Zeit, Zusatzfelder), nicht nur den Titel (WCAG 2.5.3).
  - Test: `O::test_karte_zwei_knoepfe_ohne_verschachtelung_mit_axe` (verschärft)
- **AC-12 (F005):** Given der Kontrasttest hell und dunkel / When er läuft / Then wird vor dem axe-Lauf erwartet, dass `.prog` sichtbar ist; ist es verborgen, schlägt der Test fehl, statt unbemerkt nichts zu prüfen.
  - Test: `O::test_kontrast_hell_und_dunkel_mit_axe` (verschärft)
- **AC-13 (F006):** Given die Tipp-Probe `TIPP` für den Haken `.chk` (46 px) / When an einem Punkt ±22 px (44 px) um die Mitte getippt wird / Then trifft der Tipp den Haken (nicht den Titel und nicht die Nachbarkarte); die Probe prüft die Fläche damit auf 44 px statt bisher 42 px.
  - Test: `O::test_haken_tippflaeche_bleibt_auf_der_karte` und `O::test_tippziele_mindestens_44px` (Probe mit ±22 px)
- **AC-14 (F008):** Given eine Art in den Einstellungen mit einem freien Emoji außerhalb der Auswahl / When das Emoji-Fenster der Arten geöffnet wird / Then zeigt der Knopf dieses Emoji, es steht nicht unter den 48 Vorgaben, und es bleibt nach dem Speichern erhalten.
  - Test: `O::test_emoji_auswahl_hat_48_und_behaelt_freies_emoji` (um den Fall „Arten“ erweitert)

### Regression

- **AC-15:** Given der gesamte Bestand / When `pytest` läuft / Then sind alle Tests grün, darunter `tests/test_dienst.py::test_emoji_wird_geprueft` und `tests/test_konnektor.py::test_emoji_wird_geprueft` mit den erweiterten Listen.
  - Test: `pytest tests/` (gesamt)

## Test Plan

### Automated Tests (TDD RED)

- [ ] Test 1: GIVEN der Dienst WHEN „→“ oder 🈀 als Emoji gesetzt wird THEN lehnt er ab, und ☀️ ✈️ ❤️ ⭐ ✔ ➡️ ↔️ nimmt er an (`tests/test_regeln.py`, AC-1, AC-2)
- [ ] Test 2: GIVEN ein gespeicherter Eintrag mit regelwidrigem Emoji WHEN ein anderes Feld geändert wird THEN bleibt das Emoji erhalten (`tests/test_regeln.py`, AC-3)
- [ ] Test 3: GIVEN das Feld „Eigenes Emoji“ WHEN Kennzeichen-Flagge ohne Abschluss, doppeltes U+FE0F oder die Familie mit vier Hauttönen eingegeben wird THEN lehnt der Browser die ersten beiden ab und nimmt die Familie an (`tests/test_oberflaeche.py`, AC-4 bis AC-6)
- [ ] Test 4: GIVEN `maxlength` 32 WHEN 17 Zeichen eingegeben werden THEN lehnt der Dienst sie ab (`tests/test_oberflaeche.py`, `tests/test_regeln.py`, AC-7, AC-8)
- [ ] Test 5: GIVEN Chromium und Dienst WHEN alle Codepunkte und die Randfallliste verglichen werden THEN stimmen beide überein (`tests/test_oberflaeche.py`, AC-9, AC-10)
- [ ] Test 6: GIVEN die vier Prüflücken WHEN die verschärften Tests laufen THEN prüfen sie den ganzen Namen von `.cb`, die Sichtbarkeit von `.prog`, ±22 px und das freie Emoji bei Arten (`tests/test_oberflaeche.py`, AC-11 bis AC-14)

Reihenfolge TDD RED: zuerst die Dienst-Tests (AC-1 bis AC-3, AC-8), dann der Gleichlauf-Test (AC-9, AC-10), dann Browser-Randfälle (AC-4 bis AC-7), dann die Prüflücken (AC-11 bis AC-14). Testdaten nur aus `tests/beispiel.py` oder erfundene Zeichenfolgen.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Angleichung einer Prüfung innerhalb der bestehenden Architektur (Dienst maßgeblich, Browser prüft vorab, Textkatalog je Sprache); die Wahl von Extended_Pictographic als Maßstab ist eine Fachentscheidung des Product Owners für dieses Issue, keine Architekturentscheidung.

## Changelog

- 2026-12-06: Initial spec created
