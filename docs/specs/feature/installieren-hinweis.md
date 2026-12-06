---
entity_id: installieren-hinweis
type: feature
created: 2026-12-06
updated: 2026-12-06
status: draft
workflow: installieren-hinweis
version: "1.0"
tags: [pwa, installieren, hinweis, oberflaeche, textkatalog]
---

# Einmaliger Hinweis „Paula plant als App“ (Issue #26)

## Approval

- [ ] Approved

## Purpose

Wer seinen Namen gewählt hat, bekommt auf jedem Gerät einmal einen kleinen Hinweis unten, Paula plant als App auf den Startbildschirm zu legen: auf iPhone und iPad (Safari) mit den zwei Schritten in Worten, wo der Browser das Ablegen selbst anbietet (`beforeinstallprompt`) mit den Knöpfen „Später“ und „Installieren“. Heute gibt es nur den Punkt „App installieren“ in den Einstellungen, den kaum jemand findet.

Der Product Owner hat am 6.12.2026 Entwurf A freigegeben (Kommentar „Entwurf freigegeben“ in Issue #26; Bilder und Seite unter `docs/artifacts/installieren-hinweis/`). Verworfen: B (eigenes Blatt) und „nicht bauen“. Vorbilder: Gregor (`iosHinweisFaellig`) und Kotoba (`client/src/install.js`).

## Source

- **File:** `paula/web/app.js`, `paula/web/index.html`, `paula/web/app.css`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** in `app.js` der Abschnitt „App installieren“ (`einbau`, `installieren()`, `istApple()`, `alsApp`) und der Abschnitt „Neue Version“ (`neueVersionZeigen()`, `neuVerbergen()`, `eingabeOffen()`); neu `tippFaellig()` und `tippZeigen()` (Namen als Vorschlag); in `index.html` neu `#tipp`

Kontext und festgelegter technischer Ansatz: `docs/context/installieren-hinweis.md`.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/web/app.js` Abschnitt „App installieren“ | module | `einbau` (gemerktes `beforeinstallprompt`), `istApple()`, `alsApp`; `installieren()` und die Seite in den Einstellungen bleiben unverändert |
| `paula/web/app.js` Abschnitt „Neue Version“ | module | `wartet()`, `eingabeOffen()`, `neueVersionZeigen()`, `neuVerbergen()`, `spaeter`; `#neu` bleibt unverändert, beide Funktionen rufen am Ende `tippZeigen()` |
| `st.ich`, `ichPerson()`, `plan`, `sprache`, `t()` | module | Person gewählt, Plan gezeichnet, Texte geladen; Anzeige aus dem Textkatalog der Person |
| `paula/web/app.css` `.neu`, `.neu-zeile`, `.neu .btn` | module | Gestaltung wird geteilt (fester Hinweis unten, am Handy über dem Plus-Knopf, Knöpfe mindestens 44 px) |
| `tests/test_oberflaeche.py` | tests | Muster `axe(seite, regel)`, `kein_seitliches_rollen`, Fixture-Muster `versionen` (eigener Browser-Kontext mit Init-Skript, Ida gewählt), Konstanten `HANDY` u. a. |
| `tests/test_auslieferung.py`, `tests/test_dienst.py`, `tests/notizen_stand.json` | tests | Katalogvergleich beider Sprachen und Wortlaut; seit #24: jeder Stand der App braucht eine Notiz und einen Eintrag |
| Gregor `frontend/src/routes/+layout.svelte`, Kotoba `client/src/install.js` | Vorlage | Nur zum Nachlesen |
| Keine neuen Bibliotheken | – | – |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/web/app.js` | MODIFY | `tippFaellig()`, `tippZeigen()`, Knöpfe, Merker lesen und schreiben, Aufruf am Ende von `neueVersionZeigen()` und `neuVerbergen()`, Handler von `beforeinstallprompt` und `appinstalled` rufen `neueVersionZeigen()` (ca. 45 Zeilen) |
| `paula/web/index.html` | MODIFY | `#tipp` neben `#neu` (ca. 4 Zeilen) |
| `paula/web/app.css` | MODIFY | Nur was `.neu` nicht schon leistet, falls überhaupt (höchstens 3 Zeilen) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Sechs neue Texte und die Notiz 2 je Katalog (je ca. 10 Zeilen) |
| `tests/notizen_stand.json` | MODIFY | Neuer Stand der App mit Notiznummer 2 (angehängt) |
| `tests/test_oberflaeche.py` | MODIFY | Neuer Abschnitt „Hinweis Paula plant als App (Issue #26)“ |
| `tests/test_auslieferung.py` | MODIFY | Wortlaut der neuen Texte und der Notiz 2 |
| `docs/umsetzung.md` | MODIFY | Neuer Abschnitt „Hinweis „Paula plant als App“ (Issue #26)“, Zeile in der Paketliste |
| `paula/dienst.py`, `paula/web/sw.js`, `docs/produkt.md`, `CLAUDE.md` | unverändert | – |

### Estimated Changes

- Files: 5 App-Dateien (die zwei Kataloge als Paar), 3 Testdateien/Datendateien, 1 Doku-Datei. Über dem Richtwert von 4 bis 5 Dateien; die Dateien gehören alle zu demselben Hinweis (Gerüst, Gestaltung, Verhalten, Texte) und lassen sich nicht sinnvoll abtrennen.
- LoC: ca. +60 App-Code (innerhalb des Limits von ±250), ca. +260 Tests
- Risiko: niedrig; berührt den Versions-Hinweis nur durch einen Aufruf am Ende seiner zwei Funktionen.

### Nicht im Umfang

- Ein eigenes Blatt mit Begründung und Schritten (Variante B, verworfen).
- Änderungen an der Seite „App installieren“ in den Einstellungen (Aufbau, Texte, Knopf). Sie setzt den Merker des Hinweises nicht.
- Statistik darüber, wer den Hinweis sieht oder antippt.
- Issue #27.

## Implementation Details

### Reihenfolge

Texte und Notiz 2 (beide Kataloge) → Tests (TDD RED) → `index.html`, `app.js`, `app.css` → `tests/notizen_stand.json` (zuletzt, weil der Stand von allen App-Dateien abhängt; die Fehlermeldung des Stand-Tests nennt den einzutragenden Wert) → Doku → ganze Testreihe.

### Wann der Hinweis erscheint (`tippFaellig()`)

Er ist fällig, wenn **alle** Bedingungen gelten:

1. Die Person ist gewählt (`st.ich` und `ichPerson()`), der Plan ist gezeichnet (`plan`) und die Texte sind geladen (`sprache`).
2. Die Seite läuft nicht als App (`!alsApp`).
3. Der Merker ist nicht gesetzt: `localStorage` `paula.installhinweis` hat nicht den Wert `1`. Der Schlüssel gilt für das Gerät, nicht je Event (anders als `paula.<schlüssel>`), damit der Hinweis in einem zweiten Event nicht noch einmal kommt.
4. Es gibt ein Angebot: entweder ein gemerktes `beforeinstallprompt` (`einbau` ist gesetzt) **auf einem Gerät mit Berührungs-Eingabe als Hauptzeiger** (`matchMedia('(pointer: coarse)').matches`; Chrome und Edge auf dem Computer mit Maus bekommen nie einen Hinweis, auch wenn sie das Ereignis melden) oder iPhone/iPad in Safari. „iPhone/iPad in Safari“ ist `istApple()` (iPhone, iPad, iPod im User-Agent oder „MacIntel mit mehr als einem Berührungspunkt“, Kotobas iPad-Erkennung) **und** der User-Agent enthält `Safari` und keines von `CriOS|FxiOS|EdgiOS|OPiOS` (Gregors Prüfung). Chrome auf dem iPhone, eingebettete Ansichten und jeder Computer mit Maus als Hauptzeiger bekommen nie einen Hinweis.
5. Es ist nichts Ungespeichertes offen: `!eingabeOffen()` (kein Dialog, kein angefangenes Schnellfeld).
6. Der Versions-Hinweis steht fest und ist nicht sichtbar: `#neu` ist verborgen, und wartet ein Helfer (`wartet()`), ist dessen Auswertung fertig (`w.notizen` ist gesetzt).

Gezeigt wird der Hinweis mit `tippZeigen()`; sie setzt `#tipp.hidden` aus `tippFaellig()` und füllt bei Bedarf den Text. Sie wird **nur** am Ende von `neueVersionZeigen()` und `neuVerbergen()` gerufen (beide laufen schon bei Plan gezeichnet, Dialog geschlossen, Eingabe im Schnellfeld, `beforeinstallprompt`, „Später“). Der Handler von `beforeinstallprompt` merkt wie heute `einbau` und ruft danach `neueVersionZeigen()`; der von `appinstalled` setzt `einbau = null` und ruft ebenfalls `neueVersionZeigen()`. Ein gemeinsamer Weg, damit nie zwei feste Hinweise zugleich sichtbar sind: Im selben Schritt, in dem `neueVersionZeigen()` `#neu` einblendet, wird `#tipp` ausgeblendet.

### Welche Variante

Gibt es `einbau`, gilt die Android-Variante („Später“, „Installieren“), sonst die Apple-Variante („Verstanden“). Die Variante steht nicht fest, solange der Hinweis sichtbar ist; sie wird bei jedem Aufbau neu gewählt (`beforeinstallprompt` trifft nie zusammen mit iPhone-Safari ein).

### Vorrang gegenüber dem Versions-Hinweis (einfachste stimmige Regel)

Der Hinweis „Neue Version verfügbar“ geht vor. Der Hinweis „Paula plant als App“ ist **nur dann** sichtbar, wenn `#neu` nicht sichtbar ist.

- Steht der Versions-Hinweis da, bleibt dieser Hinweis verborgen, ohne Merker.
- Erscheint der Versions-Hinweis, während dieser Hinweis sichtbar ist, verschwindet dieser im selben Schritt, ohne Merker. Er kommt wieder, sobald `#neu` wieder verborgen ist.
- Tippt jemand beim Versions-Hinweis „Später“, ist `#neu` verborgen und dieser Hinweis darf erscheinen (Regel „nicht sichtbar“, keine zweite Merkregel). Er verdrängt den Versions-Hinweis nie; nach „Später“ kommt der Versions-Hinweis erst beim nächsten Laden der Seite wieder.
- Wartet eine Version und ist sie noch nicht ausgewertet (die Fragen an den Helfer dauern bis zu 1 Sekunde), bleibt dieser Hinweis verborgen, damit er nicht kurz aufblitzt und wieder verschwindet.

### Offener Dialog und angefangenes Schnellfeld

Wie beim Versions-Hinweis: Solange `eingabeOffen()` gilt, ist der Hinweis verborgen, ohne Merker. Er kommt, sobald der Dialog schließt (`dlg` `close`) bzw. das Schnellfeld leer ist (`input`); beide Ereignisse rufen schon `neueVersionZeigen()`. Der Dialog „Wer bist du?“ nach dem ersten Öffnen zählt dazu: Der Hinweis erscheint erst nach der Namenswahl und dem Schließen des Dialogs.

### Der Merker

- Gesetzt wird er **beim Tippen** auf einen der Knöpfe („Verstanden“, „Später“, „Installieren“), nicht beim Erscheinen. Wer nichts tippt, sieht den Hinweis beim nächsten Start wieder (wie bei Gregor).
- Verborgen ohne Merker wird er nur durch Zurückhalten (offener Dialog, Schnellfeld, Versions-Hinweis, Wechsel der Lage wie `appinstalled`).
- Lesen und Schreiben in `try/catch`. Wirft das Lesen, gilt der Merker als nicht gesetzt. Wirft das Schreiben (privater Modus), merkt sich die Seite die Entscheidung in einer Variablen bis zum Neuladen; der Hinweis kommt dann beim nächsten Laden wieder, kein Skriptfehler.
- „Installieren“: `einbau` wird zuerst geleert und der Merker gesetzt, dann `await e.prompt()` genau einmal (Fehler des Aufrufs werden verschluckt; lehnt die Person im Dialog des Browsers ab, bleibt der Merker). Der Hinweis ist sofort weg.

### Die Seite „App installieren“ in den Einstellungen

Bleibt unverändert. Insbesondere: Hat der Hinweis `einbau` verbraucht, zeigt die Seite danach wie heute den Hinweis auf das Menü des Browsers (`app.installieren.sonst`), weil `einbau` leer ist und der Browser nicht Apple ist; auf iPhone und iPad stehen dort wie bisher die drei Schritte. Der Knopf „Jetzt installieren“ der Seite ruft `prompt()` nur, solange `einbau` gesetzt ist; ein Weg, `prompt()` zweimal zu rufen, gibt es nicht. Wer „App installieren“ in den Einstellungen nutzt, setzt den Merker des Hinweises nicht; hat er dort `einbau` verbraucht, ist der Hinweis in dieser Sitzung nicht mehr fällig (kein Angebot mehr), und beim nächsten Start gilt wieder die Regel oben.

### Aufbau, Gestaltung, Zugänglichkeit

- `index.html`: `<div class="neu" id="tipp" role="status" hidden>` mit `<strong id="tippTitel">`, `<p id="tippText">` und `<div class="neu-zeile">` mit den Knöpfen `#tippSpaeter` (Android, `btn quiet`), `#tippInstallieren` (Android, `btn`) und `#tippVerstanden` (Apple, `btn`); `hidden` statt `style=`. Die Klasse `neu` teilt die Gestaltung mit dem Versions-Hinweis (fest unten, am Handy über dem Plus-Knopf, `max-height`, Knöpfe mindestens 44 px, nur vorhandene Farbvariablen); Selektoren, die `#neu` meinen, bleiben bei der ID.
- Alle Texte kommen über `textContent` aus dem Katalog der Person (`t('installhinweis.…')`), Inhalt wird vor dem Einblenden gesetzt, damit `role="status"` ihn vorliest.
- Der Hinweis überdeckt nie die Kopfzeile (`header.top`) und, am Handy, nie den Plus-Knopf (`#fab`); die Seite rollt nicht seitlich.

### Texte

Neue Schlüssel (beide Kataloge, dieselben Schlüssel); Englisch mit den Wörtern der vorhandenen Texte zu „App installieren“ (“Share”, “Add to Home Screen”, “home screen”, “address bar”).

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.installhinweis.titel` | Paula plant als App | Paula plant as an app |
| `app.installhinweis.iphone` | Unten auf „Teilen“ tippen, dann „Zum Home-Bildschirm“ wählen. Die Schritte stehen auch in den Einstellungen. | Tap “Share” at the bottom, then choose “Add to Home Screen”. The steps are also in the settings. |
| `app.installhinweis.android` | Paula plant liegt dann auf dem Startbildschirm und öffnet sich ohne Adresszeile. | Paula plant then sits on the home screen and opens without an address bar. |
| `app.installhinweis.verstanden` | Verstanden | Got it |
| `app.installhinweis.spaeter` | Später | Later |
| `app.installhinweis.installieren` | Installieren | Install |
| `app.notiz.2.satz` | Paula plant sagt dir jetzt einmal, wie du die App auf den Startbildschirm legst. | Paula plant now tells you once how to put the app on your home screen. |
| `app.notiz.2.punkt.1` | Der Hinweis kommt nur einmal auf diesem Gerät und nicht, wenn Paula plant schon als App geöffnet ist. | The tip comes only once on this device, and not when Paula plant is already open as an app. |
| `app.notiz.2.punkt.2` | Die Schritte findest du jederzeit in den Einstellungen unter „App installieren“. | You can always find the steps in the settings under “Install app”. |

Die Notiz 2 gehört zu dieser Auslieferung (eine Notiz je Auslieferung, Regel aus #24). `tests/notizen_stand.json` bekommt einen neuen Schlüssel (der Stand der App nach dieser Änderung) mit dem Wert 2; der Stand von Notiz 1 gehört zu einer schon im Hauptzweig liegenden Auslieferung (#24), er wird deshalb nicht ersetzt, sondern der neue Eintrag wird angehängt. Die Texte der Seite „App installieren“ bleiben unverändert und werden nicht mitbenutzt.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-16, dort Abnahme von Hand) ist durch einen automatischen Test belegt
- [ ] Der Hinweis im Simulator bzw. im Browser mit gefälschtem iPhone-Safari-Agenten und mit gefälschtem `beforeinstallprompt` als Nutzer durchgespielt ist (Namen wählen, Hinweis sehen, tippen, Neuladen, zweites Event)
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (die vorhandenen Tests, besonders die Abschnitte „Neue Version“ und „Ohne Netz, installierbar“, laufen unverändert grün; sie lösen den Hinweis nicht aus, weil die Testbrowser weder iPhone-Safari sind noch ein Angebot melden)

## Test Plan

### Automated Tests (TDD RED)

Im neuen Abschnitt „Hinweis Paula plant als App (Issue #26)“ von `tests/test_oberflaeche.py`. Eine Fixture `tipp_seite` öffnet das Beispiel-Event in einem eigenen Browser-Kontext (Chromium, Handybreite; Handy: `has_touch=True, is_mobile=True`, damit trifft `(pointer: coarse)` zu, in Chromium geprüft; Computer: `has_touch=False`, dann trifft es nicht zu) mit wählbarem User-Agent, Berührungspunkten und `standalone`, mit Ida als gewählter Person (wie `versionen`) oder ohne. Ein Init-Skript stellt `beforeinstallprompt` nach: ein Ereignis mit `preventDefault()` und `prompt()`, das einen Zähler `window.promptAufrufe` erhöht und `{outcome: 'dismissed'}` liefert; die Seite löst es auf Zuruf aus. Agenten: iPhone-Safari (`iPhone … Version/17.5 Mobile/15E148 Safari/604.1`), Chrome auf dem iPhone (`… CriOS/126.0.0.0 Mobile/15E148 Safari/604.1`), iPad im Computer-Modus (Mac-Safari-Agent plus `navigator.platform = 'MacIntel'`, `maxTouchPoints = 5`).

- [ ] Test 1: GIVEN iPhone-Safari, Ida gewählt, nicht als App WHEN der Plan gezeichnet ist THEN erscheint „Paula plant als App“ mit dem iPhone-Text und „Verstanden“; nach dem Tippen ist er weg und bleibt auch nach Neuladen weg.
- [ ] Test 2: GIVEN ein Browser, der `beforeinstallprompt` meldet WHEN das Ereignis eintrifft THEN erscheint der Hinweis mit „Später“ und „Installieren“; „Installieren“ ruft `prompt()` genau einmal, der Hinweis ist weg und bleibt weg.
- [ ] Test 3: GIVEN der Hinweis wartet auf `eingabeOffen()` oder den Versions-Hinweis WHEN dieser Zustand endet THEN erscheint der Hinweis; zu keinem Zeitpunkt sind `#tipp` und `#neu` zugleich sichtbar.

## Acceptance Criteria

Alle Beispiele nutzen die erfundenen Daten des Beispiel-Events (Ida, Karl, „Weihnachtstage“) und erfundene Versionswörter („Lamm-Lampe“) und erfundene Testnotizen.

### A. Texte, Notiz und Stand

- **AC-01 (Wortlaut und Kataloge):** GIVEN beide Kataloge WHEN die Texte gelesen werden THEN haben `texte_de.py` und `texte_en.py` dieselben Schlüssel, die sechs Schlüssel `app.installhinweis.…` haben den Wortlaut der Tabelle, die Texte der Seite „App installieren“ (`app.installieren.…`) sind unverändert, und kein neuer sichtbarer Text steht im Code. Test: `tests/test_auslieferung.py::test_wortlaut_des_installieren_hinweises`.
- **AC-02 (Notiz 2 und Stand):** GIVEN die Kataloge und `tests/notizen_stand.json` WHEN sie geprüft werden THEN hat Notiz 2 in beiden Sprachen den Wortlaut der Tabelle (ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), die Notiznummern laufen lückenlos 1 bis 2, der letzte Schlüssel der Datei ist `STAND_DER_APP` mit dem Wert 2, und der Stand von Notiz 1 (`5715b2adad57b6f8`) steht unverändert mit dem Wert 1 davor. Test: `tests/test_auslieferung.py::test_wortlaut_der_notiz_zum_installieren_hinweis` und die bestehenden `tests/test_auslieferung.py::test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.

### B. Wann der Hinweis erscheint

- **AC-03 (iPhone, Safari):** GIVEN iPhone-Safari, Ida gewählt, nicht als App, kein Merker WHEN der Plan gezeichnet ist THEN steht unten `#tipp` mit `role="status"`, der Überschrift „Paula plant als App“, dem Text „Unten auf „Teilen“ tippen, dann „Zum Home-Bildschirm“ wählen. Die Schritte stehen auch in den Einstellungen.“ und genau einem Knopf „Verstanden“; „Später“ und „Installieren“ gibt es nicht; ein Tipp auf „Verstanden“ blendet ihn aus. Dasselbe gilt für ein iPad im Computer-Modus (Mac-Safari-Agent mit `MacIntel` und Berührungspunkten). Test: `tests/test_oberflaeche.py::test_hinweis_auf_iphone_und_ipad_in_safari`.
- **AC-04 (Android, Angebot des Browsers):** GIVEN Chromium ohne iPhone-Agenten auf einem Gerät mit Berührungs-Eingabe (Handy: Kontext mit `has_touch=True, is_mobile=True`, `(pointer: coarse)` trifft zu), Ida gewählt, nicht als App WHEN `beforeinstallprompt` eintrifft THEN steht dort „Paula plant als App“ mit „Paula plant liegt dann auf dem Startbildschirm und öffnet sich ohne Adresszeile.“ und den Knöpfen „Später“ und „Installieren“, nicht „Verstanden“; „Installieren“ ruft `prompt()` genau einmal (`window.promptAufrufe === 1`), blendet den Hinweis sofort aus und setzt den Merker, auch wenn `prompt()` ablehnt; „Später“ blendet ihn aus, setzt den Merker und ruft `prompt()` nicht. Test: `tests/test_oberflaeche.py::test_hinweis_bei_angebot_des_browsers_spaeter_und_installieren`.
- **AC-05 (Nie, wo es kein Angebot gibt):** GIVEN Ida gewählt, kein Merker WHEN die Seite gezeichnet ist THEN erscheint der Hinweis nicht (a) in Chromium auf dem Computer ohne `beforeinstallprompt`, (a2) in Chromium auf dem Computer (Maus als Hauptzeiger, Kontext ohne Touch, `(pointer: coarse)` trifft nicht zu), auch wenn `beforeinstallprompt` eintrifft, (b) in Chrome auf dem iPhone (`CriOS`), (c) wenn die Seite als App läuft (`display-mode: standalone`), auch nicht bei iPhone-Safari-Agent und auch nicht, wenn `beforeinstallprompt` eintrifft, (d) wenn der Merker gesetzt ist, auch nicht bei eintreffendem `beforeinstallprompt`. Test: `tests/test_oberflaeche.py::test_hinweis_erscheint_nie_ohne_angebot_als_app_oder_nach_merker`.
- **AC-06 (Erst nach der Namenswahl):** GIVEN iPhone-Safari, noch kein Name gewählt WHEN der Dialog „Wer bist du?“ offen ist THEN ist der Hinweis nicht da; nach der Wahl von „Ida“ und dem Schließen des Dialogs erscheint er. Test: `tests/test_oberflaeche.py::test_hinweis_kommt_erst_nach_der_namenswahl`.
- **AC-07 (`beforeinstallprompt` spät oder nie):** GIVEN Chromium, Ida gewählt, der Plan ist gezeichnet WHEN `beforeinstallprompt` erst nach Sekunden eintrifft THEN ist der Hinweis bis dahin nicht da und erscheint mit dem Ereignis (kein Aufblitzen, keine leere Zeile); trifft es nie ein, bleibt er weg; löst nach dem Erscheinen `appinstalled` aus, verschwindet er ohne Merker (nach dem Neuladen und neuem Ereignis ist er wieder da). Test: `tests/test_oberflaeche.py::test_hinweis_bei_spaetem_oder_ausbleibendem_angebot`.

### C. Merker und Reihenfolge

- **AC-08 (Einmal je Gerät, über alle Events):** GIVEN der Hinweis ist erschienen WHEN die Person (a) „Verstanden“, „Später“ oder „Installieren“ tippt THEN steht in `localStorage` `paula.installhinweis` der Wert `1`, der Hinweis ist nach dem Neuladen und nach dem Wechsel in ein zweites Event (anderer Schlüssel, Name dort gewählt) nicht mehr da; (b) nichts tippt THEN ist der Merker nicht gesetzt und der Hinweis erscheint nach dem Neuladen wieder. Test: `tests/test_oberflaeche.py::test_merker_gilt_fuers_geraet_und_wird_erst_beim_tippen_gesetzt`.
- **AC-09 (Offener Dialog und Schnellfeld):** GIVEN der Hinweis ist sichtbar WHEN (a) ein Eintrag geöffnet wird (Formular offen) THEN ist er verborgen und nach dem Schließen wieder da; (b) im Schnellfeld Text steht THEN ist er verborgen und wieder da, sobald das Feld geleert ist; in beiden Fällen ohne Merker; ebenso erscheint er nicht, solange beim Start schon ein Dialog oder ein angefangenes Schnellfeld da ist. Test: `tests/test_oberflaeche.py::test_hinweis_weicht_offenem_dialog_und_angefangenem_schnellfeld`.
- **AC-10 (Vorrang des Versions-Hinweises):** GIVEN eine Version „Lamm-Lampe“ wartet (Fixture `versionen`, mit gefälschtem iPhone-Safari-Agenten und gewählter Ida) WHEN der Plan gezeichnet ist THEN ist `#neu` sichtbar und `#tipp` verborgen, ohne Merker; ein Beobachter über die ganze Zeit (`MutationObserver` mit Zähler) hat nie beide sichtbar gesehen, auch nicht, wenn der Versions-Hinweis erst erscheint, während `#tipp` schon sichtbar ist (dann verschwindet `#tipp` im selben Schritt); nach „Später“ beim Versions-Hinweis erscheint `#tipp`, und `#neu` bleibt bis zum Neuladen verborgen. Test: `tests/test_oberflaeche.py::test_hinweis_und_versions_hinweis_nie_zugleich` (Chromium und WebKit).
- **AC-11 (Merker nicht schreibbar):** GIVEN `localStorage.setItem` für `paula.installhinweis` wirft (privater Modus, per Init-Skript) WHEN die Person „Verstanden“ tippt THEN ist der Hinweis ohne Skriptfehler weg und bleibt bis zum Neuladen weg und kommt dann wieder; wirft schon `getItem`, gilt der Merker als nicht gesetzt und die Seite läuft ohne Fehler. Test: `tests/test_oberflaeche.py::test_hinweis_ohne_schreibbaren_speicher_ohne_fehler`.

### D. Einstellungen, Sprache, Zugänglichkeit

- **AC-12 (Seite „App installieren“ wie heute):** GIVEN `beforeinstallprompt` ist eingetroffen und die Person hat „Installieren“ im Hinweis getippt WHEN sie danach in den Einstellungen „App installieren“ öffnet THEN steht dort wie heute (nach verbrauchtem `einbau`, Chromium) „Im Menü des Browsers gibt es dafür „App installieren“ oder „Zum Startbildschirm hinzufügen“.“, kein Knopf „Jetzt installieren“, `prompt()` wurde insgesamt einmal gerufen; auf iPhone-Safari stehen dort nach „Verstanden“ weiter die drei Schritte; und GIVEN der Hinweis steht noch, WHEN die Person in den Einstellungen „Jetzt installieren“ tippt, THEN ist `prompt()` einmal gerufen, und der Hinweis erscheint nach dem Schließen des Dialogs nicht mehr (`einbau` ist leer). Test: `tests/test_oberflaeche.py::test_seite_app_installieren_funktioniert_nach_dem_hinweis_wie_heute`.
- **AC-13 (Englisch):** GIVEN Idas Sprache ist Englisch (`planer.person_aendern(…, {"sprache": "en"})`, Neuladen) WHEN der Hinweis erscheint THEN lauten die Texte auf dem iPhone „Paula plant as an app“, „Tap “Share” at the bottom, then choose “Add to Home Screen”. The steps are also in the settings.“ und „Got it“, bei Angebot des Browsers „Paula plant then sits on the home screen and opens without an address bar.“, „Later“ und „Install“. Test: `tests/test_oberflaeche.py::test_hinweis_auf_englisch`.
- **AC-14 (Zugänglich, hell und dunkel):** GIVEN der Hinweis auf dem iPhone und bei Angebot des Browsers, je hell und dunkel (`emulate_media`), auf Handybreite WHEN geprüft THEN hat `#tipp` `role="status"`; „Verstanden“, „Später“ und „Installieren“ sind mindestens 44 px hoch; axe meldet keinen Verstoß gegen `color-contrast` (Muster `axe(seite, …)`); die Seite rollt nicht seitlich (`kein_seitliches_rollen`); im HTML von `#tipp` steht kein `style="…"`. Test: `tests/test_oberflaeche.py::test_hinweis_zugaenglich_hell_und_dunkel` (Chromium, Parameter hell und dunkel) und `tests/test_auslieferung.py` (bestehende Prüfung auf `style=`).
- **AC-15 (Überdeckt nichts):** GIVEN der Hinweis (iPhone-Text und englischer Text) WHEN er in 390 × 844 px und in 390 × 560 px angezeigt wird THEN liegt seine Oberkante nicht über der Unterkante von `header.top`, seine Unterkante nicht unter der Oberkante des Plus-Knopfes `#fab` (sichtbar) und nicht unter dem Fenster, und beide Knöpfe bzw. „Verstanden“ sind anklickbar (ein Tipp klappt ihn weg, der Plus-Knopf öffnet danach das Formular). Test: `tests/test_oberflaeche.py::test_hinweis_ueberdeckt_plus_knopf_und_kopfzeile_nie`.

### E. Dokumentation

- **AC-16 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` gelesen wird THEN steht dort der neue Abschnitt „Hinweis „Paula plant als App“ (Issue #26)“ samt Zeile in der Paketliste mit: den Bedingungen („fällig“, Safari-Prüfung, Angebot des Browsers, nicht als App), der Reihenfolge gegenüber dem Versions-Hinweis (nur sichtbar, wenn `#neu` nicht sichtbar ist; nach „Später“ darf er erscheinen), dem Merker (`paula.installhinweis`, gilt fürs Gerät, gesetzt beim Tippen, `try/catch`), dem Zurückhalten bei Dialog und Schnellfeld, dem einmaligen `prompt()`, der unveränderten Seite „App installieren“, den Texten und der Notiz 2, den Testkniffen (gefälschter User-Agent, nachgestelltes `beforeinstallprompt`) und der Regel, dass am Computer (Maus als Hauptzeiger) nie ein Hinweis erscheint, auch wenn Chrome oder Edge `beforeinstallprompt` melden. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Das Feature fügt dem Weg aus #21 und #25 einen weiteren festen Hinweis hinzu und führt keine neue Technik ein. Festgelegt in dieser Spec: Vorrang des Versions-Hinweises über die einzige Regel „nur sichtbar, wenn `#neu` nicht sichtbar ist“ (statt eines zweiten Merkers oder einer Warteschlange; nach „Später“ darf der Hinweis erscheinen); der Merker wird beim Tippen gesetzt (wie bei Gregor), nicht beim Erscheinen; ein Merker je Gerät in `localStorage` statt je Event; die Seite „App installieren“ bleibt unberührt. Alternativen: eigenes Blatt mit Begründung (Variante B) und „nicht bauen“ sind vom Product Owner verworfen; „Hinweis erst nach einem Besuch mehr“ (Kotobas Verzögerung) bleibt ungebaut, weil der Product Owner „einmal nach der Namenswahl“ gewählt hat.

## Changelog

- 2026-12-06: Initial spec created
- 2026-12-06: Am Computer (Maus als Hauptzeiger) nie ein Hinweis, auch bei `beforeinstallprompt`: Bedingung 4, AC-04, AC-05, AC-16 und Testaufbau angepasst (Entscheidung des Product Owners)
