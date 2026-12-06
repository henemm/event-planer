# Kontext: Rest von Issue #9 – Emoji-Prüfung angleichen und Prüflücken der Tests schließen

## Anfrage
Offen aus #9 (der Rest ist laut Kommentar im Issue erledigt und live): F003 (Emoji-Prüfung im Dienst und im Browser stimmt bei Randzeichen nicht überein, `maxlength=16` kappt lange Folgen) sowie die Prüflücken F004, F005, F006, F008 in den Browser-Tests. Quelle der Einzelheiten: `docs/artifacts/befunde-live-pruefung/adversary-dialog.md` (Runde 1 und 2).

## Betroffene Dateien
- `paula/regeln.py:58-88` – `_EMOJI_GRUND`, `_EMOJI`, `emoji_lesen`; Dienst-Prüfung per Regex über breite Unicode-Bereiche, `EMOJI_LAENGE = 16` (Zeichen, nicht UTF-16).
- `paula/web/app.js:362-377` – `EMOJI_FORM` (nutzt `\p{Extended_Pictographic}`), `einEmoji` (Graphem-Zählung), `emojiFeld` mit `maxlength="16"` (zählt UTF-16-Einheiten).
- `tests/test_regeln.py:66` (`test_emoji_genau_eines`, Listen `EMOJI_GUT`/`EMOJI_SCHLECHT`), `tests/test_oberflaeche.py`: `test_karte_zwei_knoepfe_ohne_verschachtelung_mit_axe` (~1530, F004), `test_kontrast_hell_und_dunkel_mit_axe` (~1503, F005), `TIPP` (~1156, F006), `test_emoji_auswahl_hat_48_und_behaelt_freies_emoji` (~1964, F008).

## Befunde im Wortlaut (Kurz)
- F003: Dienst nimmt an, Browser lehnt ab: Pfeile/Symbole in breiten Bereichen (←-⇿, ■-◿, ☀-➿) ohne Emoji-Eigenschaft, 🈀 (U+1F200). Browser nimmt an, Dienst lehnt ab: Kennzeichen-Flagge ohne Abschlusszeichen, doppeltes U+FE0F. `maxlength=16` kappt z. B. Familie mit vier Hauttönen (19 UTF-16-Einheiten). Abhilfe-Hinweis: Dienst-Bereiche enger an Extended_Pictographic fassen; maxlength anheben oder weglassen (Dienst begrenzt ohnehin).
- F004: Test prüft nur den Titel im Namen von `.cb`, nicht den ganzen sichtbaren Inhalt (Zeit, Zusatzfelder).
- F005: Sichtbarkeit von `.prog` vor dem axe-Lauf erwarten.
- F006: Tipp-Probe ±21 px (42 px) auf ±22 (44 px) schärfen; `.chk` hat 46 px.
- F008: Freies Emoji außerhalb der Auswahl bei den Arten im Browser-Test prüfen.

## Bestehende Muster
Spec zu #8: `docs/specs/` (AC-36/37/38 Emoji). Tests mit erfundenen Daten; Browser-Tests mit Playwright und axe.

## Abhängigkeiten
`emoji_lesen` wird in `paula/speicher.py` (Einträge, Arten, Personen) und über Web und Konnektor verwendet; alte regelwidrige Werte bleiben beim Ändern anderer Felder erhalten (nicht anfassen).

## Risiken
- Zu enge Dienst-Prüfung könnte bereits gespeicherte oder gängige Emojis ablehnen → Gut-Liste mit gängigen Emojis (auch ältere Symbole wie ☀️, ✈️, ❤️, ⭐) absichern.
- Browser und Dienst können nicht dieselbe Unicode-Tabelle nutzen; Angleichung über gemeinsame Fallliste in einem Test (Dienst) und im Browser-Test.

## Bestehende Spezifikationen
Spec zu #8 (Emoji-Regeln). Neue Spec ergänzt nur die Randfälle.

## Analysis

**Type:** Feature (Randfälle/Prüflücken), kein Fehler im Betrieb.

**Affected Files**
- MODIFY `paula/regeln.py` – Emoji-Bereiche aus `_EMOJI_GRUND` ersetzen durch die genauen Bereiche der Unicode-Eigenschaft Extended_Pictographic (statt breiter Blöcke, die Pfeile wie „→“ und 🈀 durchlassen).
- MODIFY `paula/web/app.js` – `EMOJI_FORM` auf dieselbe Bauform wie der Dienst bringen (Kennzeichen-Flagge nur mit Abschluss, höchstens ein U+FE0F je Teil); `maxlength="16"` am Feld durch `32` ersetzen (16 Zeichen des Dienstes zählen im Browser bis zu 32 UTF-16-Einheiten).
- MODIFY `tests/test_regeln.py` – Randfälle in `EMOJI_GUT`/`EMOJI_SCHLECHT` (→, 🈀, Kennzeichen-Flagge ohne Abschluss, doppeltes U+FE0F, Familie mit vier Hauttönen).
- MODIFY `tests/test_oberflaeche.py` – neuer Gleichlauf-Test (Dienst gegen Browser für alle Codepunkte und die Randfälle), F004 (ganzer sichtbarer Inhalt im Namen von `.cb`), F005 (`.prog` sichtbar vor axe), F006 (Probe ±22 px), F008 (freies Emoji bei Arten).

**Scope/Risk:** 4 Dateien, ca. 60–100 Zeilen. Risiko niedrig bis mittel: Zu enge Dienst-Prüfung würde gängige Emojis ablehnen; abgesichert durch Gleichlauf-Test gegen die Unicode-Eigenschaft im Browser über alle Codepunkte. Bereits gespeicherte regelwidrige Werte bleiben unverändert (bestehende Regel).

**Technical Approach**
1. Bereiche für Extended_Pictographic einmalig aus dem Browser (Chromium) ermitteln und in `regeln.py` fest eintragen; die Bauform (Variantenzeichen, Hautton, ZWJ, Flagge, Tastenzeichen, Kennzeichen-Flagge) bleibt.
2. Browser-Regex an dieselbe Bauform anpassen.
3. Gleichlauf-Test: Chromium meldet je Codepunkt „Extended_Pictographic ja/nein“; der Dienst muss dasselbe sagen (Einzelzeichen), plus Liste der Randfälle zusammengesetzter Folgen.
4. Die vier Prüflücken in den Tests schließen.

**Dependencies:** `emoji_lesen` in `paula/speicher.py` unverändert; Textkatalog unverändert.

**Open Questions:** Keine. Entscheidung: Maßgeblich ist die Unicode-Eigenschaft Extended_Pictographic (so wie der Browser sie kennt). Einfache Pfeile wie „→“ zählen damit nicht mehr als Emoji (✔ ➡️ ↔️ bleiben erlaubt).
