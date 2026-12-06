---
entity_id: personen-kreise-und-verlauf
type: feature
created: 2026-12-06
updated: 2026-12-06
status: draft
workflow: personen-kreise-und-verlauf
version: "1.0"
tags: [personen, oberflaeche, verlauf, konnektor, barrierefreiheit]
---

# Personen-Kreise unterscheidbar und Änderungsverlauf je Eintrag (Issues #10 und #11)

## Approval

- [ ] Approved

## Purpose

Heute sehen die Kreise der Personen fast gleich aus, und niemand erfährt, wer einen Eintrag zuletzt geändert hat. Dieses Feature gibt jeder Person eines Events eine feste Farbe, ein eindeutiges Kürzel und auf Wunsch ein eigenes Emoji, die überall gleich erscheinen (Issue #10). Außerdem merkt sich Paula je Eintrag, wer ihn wann und wie geändert hat (App oder Claude), zeigt das im geöffneten Eintrag unauffällig als „Zuletzt geändert von …“ und lässt es zum Verlauf aufklappen (Issue #11). Beide Teile werden in einem Zug gebaut, weil der Verlauf die Kreise der Personen nutzt.

Der Product Owner hat die Gestaltung am 6.12.2026 freigegeben: Kreise in Variante B „gedämpft“ (zarte Tönung, Farbe in der Schrift), eigener Kreis mit Ring; Verlauf als Zeile unter den Knöpfen, Herkunft „über Claude“, höchstens 50 Änderungen je Eintrag. Wortlaut und Entscheidung stehen als Kommentar in beiden Issues.

## Source

- **File:** `paula/speicher.py`, `paula/dienst.py`, `paula/konnektor.py`, `paula/web/app.js`, `paula/web/app.css`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** `Planer` (`person_anlegen`, `person_aendern`, `eintrag_anlegen`, `eintrag_aendern`, `unterpunkt_setzen`, `schnelleingabe`, neu `verlauf`, `_unterschiede`), Konnektor-Werkzeuge `eintrag_lesen` und neu `eintrag_verlauf`, in der App `kreis()`, `kuerzel()`, `emojiWahl()`, `nachziehen()`

Kontext, freigegebene Gestaltung und Bauplan: `docs/context/personen-kreise-und-verlauf.md`.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/regeln.py` (`emoji_lesen`) | module | Eine Emoji-Regel (ein Graphem) auch für Personen; keine dritte Fassung |
| `paula/speicher.py` | module | Schema-Stufe 5, Farbe, Emoji, Tabelle `aenderungen`, `verlauf()`, `erstellt`/`zuletzt` |
| `paula/dienst.py` | module | Handelnde Person aus dem Kopf `X-Paula-Person`; neue Adresse `GET …/eintraege/<nr>/verlauf` |
| `paula/konnektor.py` | module | Person der Verbindung als Handelnde, Emoji, letzte Änderung, Werkzeug `eintrag_verlauf` |
| `paula/texte_de.py`, `paula/texte_en.py` | module | Alle neuen Texte, beide Kataloge mit denselben Schlüsseln |
| `paula/web/app.js`, `paula/web/app.css` | module | Kreise, Emoji-Wahl, Zeile und Verlauf; strenge CSP, keine `style=`-Angaben |
| `paula/kalender.py`, `paula/web/sw.js` | module | Bleiben unverändert (Kalender-Abo ohne Verlauf; Service Worker holt App-Dateien zuerst aus dem Netz) |
| SQLite (`PRAGMA user_version`) | Speicher | Schema nur als neue Stufe 5 anhängen; Stufe 2 zeigt das Muster |
| `tests/beispiel.py` | Testdaten | Erfundene Beispieldaten (Omi, Opa, Olaf, Steffi, Jonas, Mia) |
| `docs/umsetzung.md`, `docs/design.md`, `docs/produkt.md` | Doku | Nachtrag |
| Issue #9 (Sitzung „paula“, Hauptzweig) | Abstimmung | Liefert Korrekturen an `einrichten.py`, am Emoji-Test in `tests/test_konnektor.py` und an einer Zeile in `docs/produkt.md`; vor dem Zusammenführen den Hauptzweig hereinholen |

Aufrufer der geänderten Handlungen: in `dienst.py` `_sammlung`, `schnelleingabe`, `unterpunkt_setzen`; in `konnektor.py` `_eintrag_anlegen`, `_schnelleingabe`, `_eintrag_aendern`, `_eintrag_abhaken`, `_unterpunkt_abhaken`, `_person_anlegen`, `_person_aendern`, `_einstellungen`.

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/speicher.py` | MODIFY | Stufe 5 (`personen.farbe`, `personen.emoji`, Tabelle `aenderungen`); Farbvergabe; Emoji an der Person; `durch=None` an Eintrags-Handlungen; `_unterschiede`; Aufräumen auf 50; `erstellt`/`zuletzt` im Eintrag; `verlauf()` (ca. 170 Zeilen) |
| `paula/dienst.py` | MODIFY | `durch=(Person aus Kopf, "app")` nur an Eintrags-Handlungen; Adresse `…/verlauf` (ca. 15 Zeilen) |
| `paula/konnektor.py` | MODIFY | `emoji` bei Person anlegen/ändern und in „Meine Einstellungen“; `durch=(person_id, "claude")`; letzte Änderung in `eintrag_lesen`; neues Werkzeug `eintrag_verlauf` (ca. 70 Zeilen) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Neue Schlüssel `app.verlauf.…`, `app.personen.…`, `konnektor.…` (je ca. 45 Zeilen) |
| `paula/web/app.js` | MODIFY | Kürzel-Karte, `kreis(id)`, Emoji-Wahl für Personen, Zeile und Verlauf in der Leseansicht, `nachziehen()` (ca. 120 Zeilen) |
| `paula/web/app.css` | MODIFY | `--p0`…`--p7` hell und dunkel, Klassen `.f0`…`.f7`, getönter Kreis, Ring am eigenen Kreis, `.verlauf` (ca. 40 Zeilen) |
| `tests/test_speicher.py` | MODIFY | Farbe, Emoji, Stufe 5 auf alter Datei, Verlauf, `_unterschiede`; Schlüsselmenge der Person (Zeile 69) erweitern |
| `tests/test_dienst.py` | MODIFY | Kopf `X-Paula-Person`, Verlauf-Adresse, Emoji-Regel |
| `tests/test_konnektor.py` | MODIFY | Emoji, „über Claude“, `eintrag_verlauf`, beide Sprachen |
| `tests/test_oberflaeche.py` | MODIFY | Kürzel, Emoji-Wahl, Zeile und Aufklappen, Nachziehen, axe hell/dunkel, Kontrast der Kreise rechnerisch aus `app.css` |
| `tests/test_auslieferung.py` | MODIFY | Schlüsselliste ergänzen, gleiche Schlüssel in beiden Katalogen, keine `style=`-Angaben |
| `tests/test_kalender.py` | MODIFY | neuer Test: Ausgabe des Kalender-Abos bleibt gleich (die Datei bekommt einen Test, der Kalender selbst bleibt unverändert) |
| `docs/umsetzung.md`, `docs/design.md`, `docs/produkt.md` | MODIFY | Nachtrag (ca. 30 Zeilen) |
| `paula/web/sw.js`, `paula/kalender.py` | unverändert | – |

Keine neue Datei, kein neues Paket.

### Estimated Changes

- Files: 7 Quelldateien und 3 Doku-Dateien (ohne Tests) plus 5 bis 6 Testdateien
- LoC: ca. +535 bis +580/-30 ohne Tests (Summe der Angaben oben mit Spielraum), ca. +300 Tests
- Risiko: mittel (Stufe 5 auf Bestand, Berechnung der Unterschiede, Kontrast der getönten Kreise)

### Nicht im Umfang

- Die Farbe einer Person ist nicht änderbar (nur Ausgabe; als Eingabe abgelehnt, ebenso `erstellt` und `zuletzt`).
- Stille Änderungen werden nicht protokolliert: Eintrag löschen (sein Verlauf fällt mit weg), Person entfernen, Zusatzfeld löschen, Art löschen. `zuletzt` bleibt dabei stehen.
- Kein Verlauf im Kalender-Abo.
- Die Angleichung der Emoji-Regel zwischen App und Dienst (Issue #9, Punkt F003) gehört nicht dazu; Personen nutzen dieselbe Regel wie Einträge und Arten.
- `konnektor.VERSION` bleibt „1“ (das neue Werkzeug ist abwärtsverträglich); am Service Worker und am Versionsnamen ist nichts zu tun.

## Implementation Details

### Reihenfolge

Speicher Teil a (Stufe 5, Farbe, Emoji) → Speicher Teil b (Verlauf) → Dienst → Konnektor mit Texten → App (CSS mit Kontrasttest, dann JS) → Doku → ganze Testreihe. Jeder Teil beginnt mit seinen Tests (TDD).

### Speicher

- Stufe 5: `ALTER TABLE personen ADD COLUMN farbe INTEGER NOT NULL DEFAULT 0` und `… emoji TEXT NOT NULL DEFAULT ''`. Bestand: Farbe nach Reihenfolge der Anlage je Event (Anzahl früherer Personen des Events modulo 8). Neue Tabelle `aenderungen` (`id`, `eintrag_id` mit `ON DELETE CASCADE`, `person_id` mit `ON DELETE SET NULL`, `name`, `quelle`, `am`, `art`, `angaben`) mit Index `(eintrag_id, id)`.
- Konstanten `FARBEN = 8`, `VERLAUF_HOECHSTENS = 50`. Neue Person: seltenste Farbe im Event, bei Gleichstand die kleinste Nummer. `person_anlegen` und `person_aendern` nehmen `emoji` (`regeln.emoji_lesen`, nur geprüft, wenn neu gesetzt); `event_anlegen` mit `_von` übernimmt das Emoji des Anlegers.
- Handelnde Person: Schlüsselwort-Argument `durch=None`, ein Tupel `(person_id oder None, "app" oder "claude")`, an `eintrag_anlegen`, `eintrag_aendern`, `unterpunkt_setzen` und `schnelleingabe`. `schnelleingabe(event_id, daten, wer=None)` behält `wer` als zuständige Person. Ohne `durch`: Quelle `app`, ohne Person. Die rund 150 bestehenden Aufrufe in Tests bleiben unverändert.
- Unterschiede als reine Funktion `_unterschiede(alt, neu)` aus zwei Einträgen in der Form von `eintrag_lesen`; Eintrag und Verlaufszeile in derselben Schreib-Transaktion. Felder: `titel`, `tag`, `zeit`, `frist`, `zustaendig`, `art`, `emoji`, `ort`, `notiz` (ohne Wortlaut), `erledigt`, `unterpunkt`, `unterpunkte` (dazu/weg), `zusatz`. Von selbst Entfallendes beim Verschieben wird nicht gemeldet (`zeit`, wenn neu leer oder alt leer und neu „irgendwann“; `frist`, wenn der Eintrag jetzt einen Tag hat).
- Eine Zeile entsteht nur bei Unterschied; Art `angelegt` (ohne Angaben) oder `geaendert`. Danach aufräumen: je Eintrag bleiben das `angelegt` und die neuesten 49 weiteren Zeilen. Der Name wird als Text mitgespeichert.
- `_eintraege_aus` liefert `erstellt` (Zeitpunkt aus der vorhandenen Spalte `eintraege.erstellt`, Weltzeit) und `zuletzt` (neueste Verlaufszeile als `{art, person, name, quelle, am}` oder `None`, wenn es keine gibt; eine Abfrage mit `MAX(id) … GROUP BY eintrag_id`). In `verlauf()` ist `erstellt` derselbe Zeitpunkt; „Angelegt am {Datum}“ leitet sich daraus ab. `verlauf(event_id, eintrag_id)` liefert `{"erstellt": …, "aenderungen": [neueste zuerst, mit angaben]}`.

### Dienst

Die Eintrags-Zeile der Routen gibt `durch=(anfrage[WER], "app")` mit (`_sammlung(…, durch=False)` schaltet es ein); ebenso `unterpunkt_setzen` und `schnelleingabe`. Nie `_wer()` nutzen (wirft ohne Kopf). `_event()` prüft den Kopf `X-Paula-Person` bereits gegen das Event, eine fremde Person kann nicht eingetragen werden. Neue Lese-Adresse `GET /api/e/<s>/eintraege/<nr>/verlauf`. Der Plan liefert je Eintrag nur `zuletzt`.

### Konnektor

`person_anlegen`, `person_aendern`, `einstellungen` mit Angabe `emoji`; die Übersicht nennt das Emoji vor dem Namen. Alle Eintrags-Werkzeuge rufen mit `durch=(z.person_id, "claude")`. `_eintrag_text` endet mit „Zuletzt geändert: Name, Zeitpunkt (Weltzeit)“. Neues Lese-Werkzeug `eintrag_verlauf` (englisch `entry_history`) mit der Angabe `nummer`; es formt die Angaben mit denselben Schlüsseln `app.verlauf.…` wie die App. Zeitpunkte sind Weltzeit und werden ausdrücklich so benannt (ein Event kennt keine Zeitzone).

### Texte

`app.verlauf.`: `zuletzt`, `zuletzt.ohne`, `angelegt.von`, `angelegt.ohne`, `angelegt.am`, `claude`, `heute`, `gestern`, `sonst`, `jemand`, `leer`, `niemand`, `angelegt`, `titel`, `tag`, `zeit`, `frist`, `zustaendig`, `art`, `emoji`, `ort`, `notiz`, `erledigt.ja`, `erledigt.nein`, `unterpunkt.ja`, `unterpunkt.nein`, `unterpunkte.dazu`, `unterpunkte.weg`, `zusatz`; dazu `app.personen.hinweis`, `app.personen.emoji`, `app.personen.emoji.keins` und die Konnektor-Texte für das neue Werkzeug und die Emoji-Angabe. Wortlaut siehe Kontext-Dokument.

### Web-App

- `app.css`: Farben `--p0`…`--p7`, hell `#2B5FB3 #B4501A #7A3FA8 #0F6E7C #B0306A #5F6B12 #7B5230 #4A5568`, dunkel (beide Blöcke) `#8FB4F5 #F2A36E #C9A2EE #6FCBD9 #F28DB8 #C3CF6A #D4AD88 #AEB9CC`; Klassen `.f0`…`.f7` setzen `--pf`. Kreis: 24 px, Hintergrund 16 % `--pf` in `--surface`, Schrift 62 % `--pf` in `--ink`; zwei Zeichen (`.zw`) kleiner; Emoji-Kreis (`.bild`) gleiche Tönung; eigener Kreis mit Ring (`box-shadow` mit `--surface` und `--ink`); große Kreise 38 px (Kopf, „Wer bist du?“, Personen-Seite). Die Tönung greift an allen Stellen (`.av`, `.av.me-av`, `.me .av`, `.people .av`, `.vl .av`, `.av.gross`).
- `app.js`: `kuerzel()` je Plan, neu gerechnet, wenn sich Personen ändern; `kreis(id)` mit `role="img"` und `aria-label` (Name), in Knöpfen mit sichtbarem Namen `aria-hidden`; auf der Personen-Seite ist der Kreis ein Knopf und öffnet `emojiWahl(knopf, fertig, keinsText)` mit eigenem Text und „Kein Emoji“; nach dem Umbenennen werden alle Kreise der Seite aufgefrischt; Zuständig-Pillen im Formular mit Kreis.
- Leseansicht: unter `.foot` ein `<details class="verlauf">`. Die Zeile kommt aus `e.zuletzt` oder, bei Alt-Einträgen, „Angelegt am …“ (dann nicht aufklappbar). Aufklappen holt `/eintraege/<nr>/verlauf`. `nachziehen()` baut die Leseansicht nur neu, wenn sich der offene Eintrag geändert hat, und öffnet einen aufgeklappten Verlauf danach wieder und lädt ihn nach. Zeitpunkt nach der Uhr des Geräts: heute/gestern/sonst.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-43, dort Abnahme von Hand) ist durch einen automatischen Test belegt
- [ ] Der Product Owner die Instanz mit der neuen Version öffnet: Omi, Opa und Olaf sind an Farbe und Kürzel zu unterscheiden, ein Emoji lässt sich auf der Personen-Seite wählen, und im geöffneten Eintrag steht unten „Zuletzt geändert von …“ mit aufklappbarem Verlauf
- [ ] Eine Datenbank aus dem Bestand öffnet sich ohne Verlust (Stufe 5)
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün, Kalender-Abo unverändert)

## Test Plan

### Automated Tests (TDD RED)

Die Tests je Acceptance Criterion stehen bei den Kriterien unten. Übergreifend:

- [ ] Test 1: GIVEN eine Datenbank der Stufe 4 mit Personen und Einträgen WHEN Paula sie öffnet THEN steht sie auf Stufe 5, keine Angabe geht verloren (`tests/test_speicher.py`).
- [ ] Test 2: GIVEN Omi ändert über die App den Titel eines Eintrags WHEN der Verlauf gelesen wird THEN steht dort genau eine Zeile mit Omi, Quelle `app` und Titel alt → neu (`tests/test_speicher.py`, `tests/test_dienst.py`).
- [ ] Test 3: GIVEN Claude ändert über die Verbindung von Opa einen Eintrag WHEN `eintrag_lesen` aufgerufen wird THEN endet der Text mit „Zuletzt geändert: Opa, … (Weltzeit)“ (`tests/test_konnektor.py`).
- [ ] Test 4: GIVEN Omi, Opa und Olaf im selben Event WHEN die Oberfläche die Kreise zeichnet THEN tragen sie „Om“, „Op“ und „Ol“ (`tests/test_oberflaeche.py`).
- [ ] Test 5: GIVEN die ausgelieferte App WHEN die Dateien geprüft werden THEN gibt es keine `style=`-Angabe im erzeugten HTML und beide Textkataloge haben dieselben Schlüssel (`tests/test_auslieferung.py`).

## Acceptance Criteria

Alle Beispiele nutzen erfundene Personen (Omi, Opa, Olaf, Steffi, Jonas, Mia).

### A. Farbe je Person

- **AC-01 (Vergabe nach Seltenheit):** GIVEN ein Event, in dem die Farben 0 bis 7 unterschiedlich oft vergeben sind WHEN eine neue Person angelegt wird THEN erhält sie die im Event am seltensten vergebene Farbe, bei Gleichstand die kleinste Nummer; in einem leeren Event bekommen Omi, Opa, Olaf der Reihe nach 0, 1, 2. Tests: `tests/test_speicher.py` (Reihenfolge, Gleichstand, mehr als 8 Personen beginnen wieder bei den seltensten).
- **AC-02 (Stabil):** GIVEN Steffi hat Farbe 3 WHEN sie umbenannt wird, ihr Emoji sich ändert oder eine andere Person entfernt wird THEN bleibt ihre Farbe 3; die Farbe wird nie neu vergeben oder umsortiert. Test: `tests/test_speicher.py`.
- **AC-03 (Bestand wird nachgezogen):** GIVEN eine Datenbankdatei der Stufe 4 mit Personen in zwei Events WHEN Paula sie öffnet THEN hat jede Person eine Farbe nach der Reihenfolge ihrer Anlage im jeweiligen Event (modulo 8), `emoji` ist leer, und `PRAGMA user_version` steht auf 5. Test: `tests/test_speicher.py` mit alter Datei.
- **AC-04 (Farbe nur Ausgabe):** GIVEN eine Anfrage, die `farbe`, `erstellt` oder `zuletzt` einer Person als Eingabe mitschickt WHEN Dienst oder Konnektor sie verarbeiten THEN wird sie mit Begründung abgelehnt; die Person liefert `farbe` und `emoji` in der Ausgabe (Schlüsselmenge in `tests/test_speicher.py:69` erweitert). Tests: `tests/test_speicher.py`, `tests/test_dienst.py`, `tests/test_konnektor.py`.

### B. Kürzel

- **AC-05 (Ein Zeichen, wenn möglich):** GIVEN Steffi, Jonas und Mia im selben Event WHEN die App die Kürzel rechnet THEN zeigen die Kreise „S“, „J“ und „M“. Test: `tests/test_oberflaeche.py`.
- **AC-06 (Gleicher Anfang – zweites Zeichen):** GIVEN Omi, Opa und Olaf WHEN die App die Kürzel rechnet THEN lauten sie „Om“, „Op“ und „Ol“; Kürzel werden aus den Namen des Events berechnet, nicht gespeichert. Test: `tests/test_oberflaeche.py`.
- **AC-07 (Weiterer Gleichstand – nächstes freies Zeichen):** GIVEN mehrere Personen, deren Namen mit demselben Zeichen beginnen (Groß- und Kleinschreibung zählt nicht) WHEN die App die Kürzel rechnet THEN geht sie diese Personen in der Reihenfolge des Plans durch (Anlagereihenfolge) und gibt jeder das erste Zeichen plus das erste spätere Zeichen ihres Namens (Buchstabe oder Ziffer, von links), dessen Paar in dieser Gruppe noch nicht vergeben ist; ist kein Zeichen des Namens mehr frei (auch dann, wenn der Name nach dem ersten Zeichen keinen Buchstaben und keine Ziffer hat, etwa „O.“), das erste Zeichen plus das erste freie Zeichen der festen Ausweichreihe: die Ziffern 2 bis 9, danach die Buchstaben a bis z. Paare werden ohne Unterschied zwischen Groß und Klein verglichen. Ein Kürzel hat nie mehr als zwei Zeichen. Eine Person, deren Anfangszeichen im Event sonst niemand hat, behält ein Zeichen (AC-05). Beispiele: Omi, Omar → „Om“, „Oa“; Omi, Omar, Oiwa → „Om“, „Oa“, „Oi“; Oma, Omar → „Om“, „Oa“; Bo, Bob, Bobo → „Bo“, „Bb“, „B2“. Das erste Zeichen wird groß, das zweite klein gezeigt (Ziffern unverändert). Damit sind alle Kürzel eines Events verschieden, solange höchstens 34 Personen mit demselben Zeichen beginnen (die Ausweichreihe hat 34 Zeichen) (Namen sind je Event schon heute eindeutig, das prüft der Speicher beim Anlegen und Umbenennen); ist auch die Ausweichreihe erschöpft, bekommt jede weitere Person das erste Zeichen plus „z“, und Farbe und Name unterscheiden weiter. Wer früher dazukam, behält sein Kürzel, wenn später jemand mit gleichem Anfang dazukommt; nur der Wechsel von einem auf zwei Zeichen trifft die bisher einzige Person mit diesem Anfang. Wird jemand umbenannt, entfernt oder kommt jemand dazu, werden die Kürzel neu gerechnet und alle Kreise der Seite aufgefrischt. Test: `tests/test_oberflaeche.py` (alle vier Beispiele, ein Name ohne zweites Zeichen, dazu Eindeutigkeit über alle Kürzel bei zwölf Namen mit gleichem Anfang).

### C. Emoji je Person

- **AC-08 (Emoji setzen in der App):** GIVEN die Personen-Seite WHEN Omi auf ihren Kreis tippt und ein Emoji wählt THEN öffnet sich die Emoji-Wahl mit dem Text „Emoji für Omi wählen“; der Hinweis der Personen-Seite lautet im Wortlaut „Namen lassen sich direkt ändern. Ein Tipp auf den Kreis wählt ein Emoji. Wer entfernt wird, verliert nur die Zuständigkeit; die Einträge bleiben.“ (englisch sinngleich), der Kreis zeigt danach das Emoji statt des Kürzels in derselben Tönung, und der Plan liefert das Emoji an der Person (jedes Gerät zeichnet die Kreise aus dem Plan). Test: `tests/test_oberflaeche.py`, `tests/test_dienst.py`.
- **AC-09 („Kein Emoji“):** GIVEN Opa hat ein Emoji WHEN er „Kein Emoji (Kürzel „Op“ zeigen)“ wählt THEN ist sein Emoji leer und der Kreis zeigt wieder das Kürzel. Tests: `tests/test_oberflaeche.py`, `tests/test_speicher.py`.
- **AC-10 (Regel „ein Graphem“):** GIVEN eine Angabe `emoji` bei `person_anlegen` oder `person_aendern` WHEN sie leer oder genau ein Emoji ist THEN wird sie angenommen; bei Text, zwei Emoji oder einem Emoji mit Text wird sie mit Begründung abgelehnt; die Prüfung nutzt `regeln.emoji_lesen` und läuft nur, wenn das Emoji neu gesetzt wird (ein unverändertes Alt-Emoji blockiert keine Umbenennung). Tests: `tests/test_speicher.py`, `tests/test_dienst.py`.
- **AC-11 (Emoji im Konnektor):** GIVEN die Verbindung von Olaf WHEN Claude `person_anlegen`, `person_aendern` oder `einstellungen` mit `emoji` aufruft THEN wird das Emoji gespeichert und die Übersicht nennt es vor dem Namen; ungültige Angaben werden abgelehnt; die Texte gibt es auf Deutsch und Englisch. Test: `tests/test_konnektor.py`.
- **AC-12 (Anleger übernimmt Emoji):** GIVEN ein Event wird mit `_von` aus einem bestehenden Event angelegt WHEN die Anlegerin ein Emoji hat THEN trägt ihre Person im neuen Event dasselbe Emoji. Test: `tests/test_speicher.py`.

### D. Kreise überall gleich

- **AC-13 (Gleiche Kreise an allen Stellen):** GIVEN Steffi mit Farbe 4 WHEN sie auf den Karten des Plans, im Filter nach Personen, im Kopf, in „Wer bist du?“, auf der Personen-Seite, in der Liste der Zuständigen, in Zuständig-Pillen des Formulars und im Verlauf erscheint THEN trägt jeder Kreis die Klasse `.f4`, dasselbe Kürzel oder Emoji und dieselbe Tönung; die große Fassung (38 px) gilt für Kopf, „Wer bist du?“ und Personen-Seite. Test: `tests/test_oberflaeche.py`.
- **AC-14 (Ring am eigenen Kreis):** GIVEN Jonas hat sich als „ich“ gewählt WHEN seine Kreise gezeichnet werden THEN trägt sein Kreis einen Ring in Textfarbe mit Abstand zum Hintergrund (nicht mehr die gefüllte Akzentfläche), fremde Kreise tragen keinen; der Ring ist in hellem und dunklem Aussehen zu sehen. Test: `tests/test_oberflaeche.py` (berechneter Stil des Kreises).
- **AC-15 (Zugänglicher Name):** GIVEN ein Kreis steht allein (ohne sichtbaren Namen daneben) WHEN ein Screenreader ihn liest THEN hat er `role="img"` und `aria-label` mit dem Namen; steht der Name sichtbar im selben Knopf, ist der Kreis `aria-hidden`, damit der Name nicht doppelt gelesen wird. Test: `tests/test_oberflaeche.py` (axe ohne Verstöße).
- **AC-16 (Keine `style=`-Angaben):** GIVEN die erzeugte Oberfläche WHEN der HTML-Text und `app.js` geprüft werden THEN setzt die Farbe nur über die Klassen `.f0`…`.f7`; es gibt kein `style="…"` im erzeugten HTML (strenge CSP). Test: `tests/test_auslieferung.py`.
- **AC-17 (Kontrast mindestens 4,5 –1):** GIVEN die acht Farben in hellem und dunklem Aussehen (das dunkle Aussehen steht in `app.css` in zwei Blöcken mit denselben Werten) WHEN der Kontrast von Schrift (62 % Farbe in `--ink`) zu Kreis-Hintergrund (16 % Farbe in `--surface`) rechnerisch aus den Werten in `app.css` bestimmt wird THEN liegt jedes Paar bei mindestens 4,5:1: 8 Paare im hellen Block und 8 Paare in jedem der beiden dunklen Blöcke, zusammen 24 Messungen; zusätzlich meldet axe im hellen und im dunklen Aussehen keinen Kontrastverstoß an den Kreisen. Test: `tests/test_oberflaeche.py` (Rechnung und axe).

### E. Verlauf speichern

- **AC-18 (Wer und Quelle):** GIVEN Omi ändert einen Eintrag in der App (Kopf `X-Paula-Person`) und später Claude über die Verbindung von Opa WHEN der Verlauf gelesen wird THEN trägt die erste Zeile Omi mit Quelle `app`, die zweite Opa mit Quelle `claude`; ohne Kopf bleibt die Änderung ohne Namen; eine Person, die nicht zum Event gehört, kann nicht eingetragen werden. Tests: `tests/test_speicher.py`, `tests/test_dienst.py`, `tests/test_konnektor.py`.
- **AC-19 (Wann):** GIVEN eine Änderung WHEN sie geschrieben wird THEN steht in `am` die Weltzeit des Schreibens; `zuletzt` nennt dieselbe Zeit. Test: `tests/test_speicher.py` (feste Uhr).
- **AC-20 (Was, je Feld):** GIVEN je eine Änderung an Titel, Tag, Zeit, Frist, Zuständigen, Art, Emoji, Ort, Notiz, Erledigt, einem Unterpunkt, der Liste der Unterpunkte (dazu/weg) und einem Zusatzfeld WHEN der Verlauf gelesen wird THEN steht je Änderung eine Angabe mit Feld, altem und neuem Wert in der vorgesehenen Form (`titel`, `tag`, `zeit`, `frist`, `zustaendig` mit `alle` und `namen`, `art` als Bezeichnung, `emoji`, `ort`, `notiz` ohne Wortlaut, `erledigt` nur `neu`, `unterpunkt` mit `text` und `neu`, `unterpunkte` mit `dazu`/`weg`, `zusatz` mit `name`, `alt`, `neu`). Test: `tests/test_speicher.py` (eigene Tests für die reine Funktion `_unterschiede`).
- **AC-21 (Keine Zeile ohne Unterschied):** GIVEN ein Eintrag WHEN er mit denselben Werten gespeichert wird (auch wiederholter Haken ohne Netz) THEN entsteht keine Verlaufszeile und `zuletzt` ändert sich nicht. Test: `tests/test_speicher.py`.
- **AC-22 (Von selbst Entfallendes nicht melden):** GIVEN ein Eintrag mit Frist und Zeit WHEN er auf einen Tag verschoben wird oder seine Zeit von selbst entfällt THEN erscheint nur das Verschieben, nicht die entfallene Frist (jetzt hat er einen Tag) und nicht die entfallene Zeit (neu leer, oder alt leer und neu „irgendwann“). Test: `tests/test_speicher.py`.
- **AC-23 („angelegt“):** GIVEN ein neuer Eintrag WHEN er angelegt wird THEN entsteht eine Zeile mit Art `angelegt` ohne Angaben, mit Person und Quelle. Test: `tests/test_speicher.py`.
- **AC-24 (Grenze 50):** GIVEN ein Eintrag mit 60 Änderungen WHEN aufgeräumt wird THEN bleiben die Zeile `angelegt` und die neuesten 49 weiteren Zeilen, also höchstens 50; „angelegt“ geht nie verloren. Hat ein Eintrag keine Zeile `angelegt` (Eintrag aus der Zeit vor Stufe 5), bleiben die neuesten 50 Zeilen. Test: `tests/test_speicher.py`.
- **AC-25 (Weg mit dem Eintrag):** GIVEN ein Eintrag mit Verlauf WHEN er gelöscht wird THEN ist sein Verlauf mit gelöscht (keine verwaisten Zeilen). Test: `tests/test_speicher.py`.
- **AC-26 (Name überdauert die Person):** GIVEN Mia hat einen Eintrag geändert WHEN Mia aus dem Event entfernt wird THEN bleibt der Verlauf erhalten, und die Zeile zeigt weiterhin den mitgespeicherten Namen „Mia“ (`person_id` ist leer); `zuletzt` bleibt stehen. Test: `tests/test_speicher.py`.
- **AC-27 (Ohne Person ohne Namen):** GIVEN eine Änderung ohne handelnde Person WHEN sie angezeigt wird THEN steht „jemand“ bzw. ohne Namen (`zuletzt.ohne`, `angelegt.ohne`), nie ein Fehler oder „None“. Tests: `tests/test_speicher.py`, `tests/test_oberflaeche.py`.
- **AC-28 (Stille Änderungen):** GIVEN ein Eintrag mit Verlauf WHEN ein anderes Zusatzfeld oder eine Art gelöscht oder eine Person entfernt wird THEN entsteht keine neue Verlaufszeile und `zuletzt` bleibt stehen. Test: `tests/test_speicher.py`.

### F. Verlauf anzeigen

- **AC-29 (Zeile „Zuletzt geändert von …“):** GIVEN Omi hat gestern 18:30 (Uhr des Geräts) einen Eintrag geändert WHEN der Eintrag in der Leseansicht geöffnet wird THEN steht unter den Knöpfen unauffällig (Nebentext, Linie oben) „Zuletzt geändert von Omi, gestern 18:30“; bei Claude mit „über Claude“; der Zeitpunkt heißt heute/gestern/sonst nach der Uhr des Geräts. Test: `tests/test_oberflaeche.py`.
- **AC-30 (Aufklappbar):** GIVEN ein Eintrag mit Änderungen WHEN die Zeile angetippt oder per Tastatur gewählt wird THEN klappt ein `<details class="verlauf">` auf und zeigt je Änderung Kreis der Person, Name, Quelle, Zeitpunkt und die Angaben; neueste zuerst, „angelegt“ am Ende. Zeile hat „›“ rechts, keinen Standardmarker. Test: `tests/test_oberflaeche.py` (inkl. axe).
- **AC-31 (Lädt erst beim Aufklappen):** GIVEN die Leseansicht ist geöffnet und der Verlauf zu WHEN die Seite lädt und nachzieht THEN geht keine Anfrage an `…/verlauf` hinaus; erst beim Aufklappen gibt es genau eine. Der Plan liefert je Eintrag nur `zuletzt`. Test: `tests/test_oberflaeche.py` (Netzaufrufe zählen), `tests/test_dienst.py`.
- **AC-32 (Bleibt beim Nachziehen offen):** GIVEN der Verlauf ist aufgeklappt WHEN die Leseansicht nach 4 Sekunden nachzieht THEN bleibt er offen und der Knoten der Leseansicht ist derselbe wie vorher (nicht neu erzeugt); hat sich der Eintrag inzwischen geändert (`zuletzt` neu), wird die Ansicht neu gebaut, der Verlauf wieder geöffnet und nachgeladen; ändert sich der offene Eintrag nicht, wird nichts neu gebaut. Test: `tests/test_oberflaeche.py`.
- **AC-33 (Alt-Einträge):** GIVEN ein Eintrag aus der Zeit vor Stufe 5 ohne Verlaufszeile WHEN er geöffnet wird THEN steht dort „Angelegt am {Datum}“ (aus `erstellt`), die Zeile ist nicht aufklappbar (kein „›“, kein `<details>`-Verhalten). Test: `tests/test_oberflaeche.py`.
- **AC-34 (Verlauf-Adresse):** GIVEN ein Eintrag und eine Person des Events WHEN `GET /api/e/<s>/eintraege/<nr>/verlauf` aufgerufen wird THEN kommt `{"erstellt": …, "aenderungen": […]}` (neueste zuerst); für einen unbekannten Eintrag oder ein fremdes Event kommt der übliche Fehler; die Adresse ändert nichts. Test: `tests/test_dienst.py`.

### G. Konnektor

- **AC-35 (`eintrag_lesen` mit letzter Änderung):** GIVEN ein Eintrag mit Änderung WHEN Claude `eintrag_lesen` (englisch `entry_read`) ruft THEN endet der Text mit „Zuletzt geändert: Name, Zeitpunkt (Weltzeit)“ (englisch gleichwertig); ohne Änderung entfällt die Zeile nicht stumm, sondern nennt „Angelegt am …“. Test: `tests/test_konnektor.py`.
- **AC-36 (Neues Werkzeug):** GIVEN die Werkzeugliste WHEN sie geladen wird THEN enthält sie `eintrag_verlauf` (englisch `entry_history`) mit der Angabe `nummer`, als reines Lese-Werkzeug; der Aufruf liefert die Änderungen neueste zuerst mit Person, „über Claude“ bzw. App, Weltzeit und den Angaben in Worten aus den `app.verlauf.…`-Texten; `konnektor.VERSION` bleibt „1“. Test: `tests/test_konnektor.py`.
- **AC-37 (Beide Sprachen):** GIVEN die Verbindung steht auf Deutsch oder Englisch WHEN `eintrag_lesen` und `eintrag_verlauf` aufgerufen werden THEN kommen Beschriftungen, Werkzeugbeschreibung und Verlaufstexte in der Sprache der Verbindung. Test: `tests/test_konnektor.py`.
- **AC-38 (Claude als Quelle):** GIVEN Claude legt über die Verbindung von Olaf einen Eintrag an, ändert ihn, hakt ihn ab oder einen Unterpunkt ab, oder nutzt die Schnelleingabe WHEN der Verlauf gelesen wird THEN trägt jede Zeile Olaf mit Quelle `claude`. Test: `tests/test_konnektor.py`.

### H. Übergreifend

- **AC-39 (Schema-Stufe 5):** GIVEN eine neue und eine alte Datenbankdatei WHEN Paula startet THEN stehen beide auf `user_version` 5 mit Spalten `farbe`, `emoji` und Tabelle `aenderungen` samt Index `(eintrag_id, id)`; ein zweiter Start ändert nichts. Test: `tests/test_speicher.py`.
- **AC-40 (Kalender-Abo unverändert):** GIVEN ein Event mit Einträgen, Verlauf und Personen mit Emoji WHEN das Kalender-Abo abgerufen wird THEN ist die Ausgabe Byte für Byte dieselbe wie für dasselbe Event ohne Verlauf und ohne Personen-Emoji (der Test erzeugt beide Ausgaben mit fester Uhr und vergleicht sie; kein Verlauf, kein Emoji der Person, keine Farbe); `paula/kalender.py` und `paula/web/sw.js` bleiben unverändert. Test: `tests/test_kalender.py` mit festem Vergleich.
- **AC-41 (Textkatalog):** GIVEN beide Kataloge WHEN sie verglichen werden THEN haben `texte_de.py` und `texte_en.py` genau dieselben Schlüssel; kein neuer sichtbarer Text steht im Code; die feste Schlüsselliste in `tests/test_auslieferung.py` enthält die neuen `te('…')`-Schlüssel; Deutsch mit korrekten Umlauten. Test: `tests/test_auslieferung.py`.
- **AC-42 (Bestehende Tests bleiben grün):** GIVEN die ganze Testreihe WHEN sie nach dem Bau läuft THEN sind alle bisherigen Tests grün; die rund 150 Aufrufe ohne `durch` verhalten sich wie zuvor (Quelle `app`, ohne Person). Test: gesamte Reihe, `tests/`.
- **AC-43 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md`, `docs/design.md` und `docs/produkt.md` gelesen werden THEN beschreiben sie Farbe, Kürzel, Emoji, Ring, Verlauf, die Grenze 50 und die nicht protokollierten stillen Änderungen. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Das Feature folgt den bestehenden Mustern (alle Handlungen in `Planer`, Schema nur als neue Stufe, ein Textkatalog je Sprache, Farbe über Klassen wegen CSP) und führt keine neue Technik, kein neues Paket und keine neue Schnittstellenart ein; die Festlegungen (Verlauf nur bei Unterschied, stille Änderungen ohne Protokoll, Farbe nicht änderbar) stehen in dieser Spec.

## Changelog

- 2026-12-06: Initial spec created
