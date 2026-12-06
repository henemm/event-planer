# Adversary Dialog — personen-kreise-und-verlauf
Spec: docs/specs/feature/personen-kreise-und-verlauf.md
Datum: 2026-12-06 09:33

## Checkliste
- [x] **AC-01 (Vergabe nach Seltenheit):** GIVEN ein Event, in dem die Farben 0 bis 7 unterschiedlich oft vergeben sind WHEN eine neue Person angelegt wird THEN erhält sie die im Event am seltensten vergebene Farbe, bei Gleichstand die kleinste Nummer; in einem leeren Event bekommen Omi, Opa, Olaf der Reihe nach 0, 1, 2. Tests: `tests/test_speicher.py` (Reihenfolge, Gleichstand, mehr als 8 Personen beginnen wieder bei den seltensten).
- [x] **AC-02 (Stabil):** GIVEN Steffi hat Farbe 3 WHEN sie umbenannt wird, ihr Emoji sich ändert oder eine andere Person entfernt wird THEN bleibt ihre Farbe 3; die Farbe wird nie neu vergeben oder umsortiert. Test: `tests/test_speicher.py`.
- [x] **AC-03 (Bestand wird nachgezogen):** GIVEN eine Datenbankdatei der Stufe 4 mit Personen in zwei Events WHEN Paula sie öffnet THEN hat jede Person eine Farbe nach der Reihenfolge ihrer Anlage im jeweiligen Event (modulo 8), `emoji` ist leer, und `PRAGMA user_version` steht auf 5. Test: `tests/test_speicher.py` mit alter Datei.
- [x] **AC-04 (Farbe nur Ausgabe):** GIVEN eine Anfrage, die `farbe`, `erstellt` oder `zuletzt` einer Person als Eingabe mitschickt WHEN Dienst oder Konnektor sie verarbeiten THEN wird sie mit Begründung abgelehnt; die Person liefert `farbe` und `emoji` in der Ausgabe (Schlüsselmenge in `tests/test_speicher.py:69` erweitert). Tests: `tests/test_speicher.py`, `tests/test_dienst.py`, `tests/test_konnektor.py`.
- [x] **AC-05 (Ein Zeichen, wenn möglich):** GIVEN Steffi, Jonas und Mia im selben Event WHEN die App die Kürzel rechnet THEN zeigen die Kreise „S“, „J“ und „M“. Test: `tests/test_oberflaeche.py`.
- [x] **AC-06 (Gleicher Anfang – zweites Zeichen):** GIVEN Omi, Opa und Olaf WHEN die App die Kürzel rechnet THEN lauten sie „Om“, „Op“ und „Ol“; Kürzel werden aus den Namen des Events berechnet, nicht gespeichert. Test: `tests/test_oberflaeche.py`.
- [x] **AC-07 (Weiterer Gleichstand – nächstes freies Zeichen):** GIVEN mehrere Personen, deren Namen mit demselben Zeichen beginnen (Groß- und Kleinschreibung zählt nicht) WHEN die App die Kürzel rechnet THEN geht sie diese Personen in der Reihenfolge des Plans durch (Anlagereihenfolge) und gibt jeder das erste Zeichen plus das erste spätere Zeichen ihres Namens (Buchstabe oder Ziffer, von links), dessen Paar in dieser Gruppe noch nicht vergeben ist; ist kein Zeichen des Namens mehr frei (auch dann, wenn der Name nach dem ersten Zeichen keinen Buchstaben und keine Ziffer hat, etwa „O.“), das erste Zeichen plus das erste freie Zeichen der festen Ausweichreihe: die Ziffern 2 bis 9, danach die Buchstaben a bis z. Paare werden ohne Unterschied zwischen Groß und Klein verglichen. Ein Kürzel hat nie mehr als zwei Zeichen. Eine Person, deren Anfangszeichen im Event sonst niemand hat, behält ein Zeichen (AC-05). Beispiele: Omi, Omar → „Om“, „Oa“; Omi, Omar, Oiwa → „Om“, „Oa“, „Oi“; Oma, Omar → „Om“, „Oa“; Bo, Bob, Bobo → „Bo“, „Bb“, „B2“. Das erste Zeichen wird groß, das zweite klein gezeigt (Ziffern unverändert). Damit sind alle Kürzel eines Events verschieden, solange höchstens 34 Personen mit demselben Zeichen beginnen (die Ausweichreihe hat 34 Zeichen) (Namen sind je Event schon heute eindeutig, das prüft der Speicher beim Anlegen und Umbenennen); ist auch die Ausweichreihe erschöpft, bekommt jede weitere Person das erste Zeichen plus „z“, und Farbe und Name unterscheiden weiter. Wer früher dazukam, behält sein Kürzel, wenn später jemand mit gleichem Anfang dazukommt; nur der Wechsel von einem auf zwei Zeichen trifft die bisher einzige Person mit diesem Anfang. Wird jemand umbenannt, entfernt oder kommt jemand dazu, werden die Kürzel neu gerechnet und alle Kreise der Seite aufgefrischt. Test: `tests/test_oberflaeche.py` (alle vier Beispiele, ein Name ohne zweites Zeichen, dazu Eindeutigkeit über alle Kürzel bei zwölf Namen mit gleichem Anfang).
- [x] **AC-08 (Emoji setzen in der App):** GIVEN die Personen-Seite WHEN Omi auf ihren Kreis tippt und ein Emoji wählt THEN öffnet sich die Emoji-Wahl mit dem Text „Emoji für Omi wählen“; der Hinweis der Personen-Seite lautet im Wortlaut „Namen lassen sich direkt ändern. Ein Tipp auf den Kreis wählt ein Emoji. Wer entfernt wird, verliert nur die Zuständigkeit; die Einträge bleiben.“ (englisch sinngleich), der Kreis zeigt danach das Emoji statt des Kürzels in derselben Tönung, und der Plan liefert das Emoji an der Person (jedes Gerät zeichnet die Kreise aus dem Plan). Test: `tests/test_oberflaeche.py`, `tests/test_dienst.py`.
- [x] **AC-09 („Kein Emoji“):** GIVEN Opa hat ein Emoji WHEN er „Kein Emoji (Kürzel „Op“ zeigen)“ wählt THEN ist sein Emoji leer und der Kreis zeigt wieder das Kürzel. Tests: `tests/test_oberflaeche.py`, `tests/test_speicher.py`.
- [x] **AC-10 (Regel „ein Graphem“):** GIVEN eine Angabe `emoji` bei `person_anlegen` oder `person_aendern` WHEN sie leer oder genau ein Emoji ist THEN wird sie angenommen; bei Text, zwei Emoji oder einem Emoji mit Text wird sie mit Begründung abgelehnt; die Prüfung nutzt `regeln.emoji_lesen` und läuft nur, wenn das Emoji neu gesetzt wird (ein unverändertes Alt-Emoji blockiert keine Umbenennung). Tests: `tests/test_speicher.py`, `tests/test_dienst.py`.
- [x] **AC-11 (Emoji im Konnektor):** GIVEN die Verbindung von Olaf WHEN Claude `person_anlegen`, `person_aendern` oder `einstellungen` mit `emoji` aufruft THEN wird das Emoji gespeichert und die Übersicht nennt es vor dem Namen; ungültige Angaben werden abgelehnt; die Texte gibt es auf Deutsch und Englisch. Test: `tests/test_konnektor.py`.
- [x] **AC-12 (Anleger übernimmt Emoji):** GIVEN ein Event wird mit `_von` aus einem bestehenden Event angelegt WHEN die Anlegerin ein Emoji hat THEN trägt ihre Person im neuen Event dasselbe Emoji. Test: `tests/test_speicher.py`.
- [x] **AC-13 (Gleiche Kreise an allen Stellen):** GIVEN Steffi mit Farbe 4 WHEN sie auf den Karten des Plans, im Filter nach Personen, im Kopf, in „Wer bist du?“, auf der Personen-Seite, in der Liste der Zuständigen, in Zuständig-Pillen des Formulars und im Verlauf erscheint THEN trägt jeder Kreis die Klasse `.f4`, dasselbe Kürzel oder Emoji und dieselbe Tönung; die große Fassung (38 px) gilt für Kopf, „Wer bist du?“ und Personen-Seite. Test: `tests/test_oberflaeche.py`.
- [x] **AC-14 (Ring am eigenen Kreis):** GIVEN Jonas hat sich als „ich“ gewählt WHEN seine Kreise gezeichnet werden THEN trägt sein Kreis einen Ring in Textfarbe mit Abstand zum Hintergrund (nicht mehr die gefüllte Akzentfläche), fremde Kreise tragen keinen; der Ring ist in hellem und dunklem Aussehen zu sehen. Test: `tests/test_oberflaeche.py` (berechneter Stil des Kreises).
- [x] **AC-15 (Zugänglicher Name):** GIVEN ein Kreis steht allein (ohne sichtbaren Namen daneben) WHEN ein Screenreader ihn liest THEN hat er `role="img"` und `aria-label` mit dem Namen; steht der Name sichtbar im selben Knopf, ist der Kreis `aria-hidden`, damit der Name nicht doppelt gelesen wird. Test: `tests/test_oberflaeche.py` (axe ohne Verstöße).
- [x] **AC-16 (Keine `style=`-Angaben):** GIVEN die erzeugte Oberfläche WHEN der HTML-Text und `app.js` geprüft werden THEN setzt die Farbe nur über die Klassen `.f0`…`.f7`; es gibt kein `style="…"` im erzeugten HTML (strenge CSP). Test: `tests/test_auslieferung.py`.
- [x] **AC-17 (Kontrast mindestens 4,5 –1):** GIVEN die acht Farben in hellem und dunklem Aussehen (das dunkle Aussehen steht in `app.css` in zwei Blöcken mit denselben Werten) WHEN der Kontrast von Schrift (62 % Farbe in `--ink`) zu Kreis-Hintergrund (16 % Farbe in `--surface`) rechnerisch aus den Werten in `app.css` bestimmt wird THEN liegt jedes Paar bei mindestens 4,5:1: 8 Paare im hellen Block und 8 Paare in jedem der beiden dunklen Blöcke, zusammen 24 Messungen; zusätzlich meldet axe im hellen und im dunklen Aussehen keinen Kontrastverstoß an den Kreisen. Test: `tests/test_oberflaeche.py` (Rechnung und axe).
- [x] **AC-18 (Wer und Quelle):** GIVEN Omi ändert einen Eintrag in der App (Kopf `X-Paula-Person`) und später Claude über die Verbindung von Opa WHEN der Verlauf gelesen wird THEN trägt die erste Zeile Omi mit Quelle `app`, die zweite Opa mit Quelle `claude`; ohne Kopf bleibt die Änderung ohne Namen; eine Person, die nicht zum Event gehört, kann nicht eingetragen werden. Tests: `tests/test_speicher.py`, `tests/test_dienst.py`, `tests/test_konnektor.py`.
- [x] **AC-19 (Wann):** GIVEN eine Änderung WHEN sie geschrieben wird THEN steht in `am` die Weltzeit des Schreibens; `zuletzt` nennt dieselbe Zeit. Test: `tests/test_speicher.py` (feste Uhr).
- [x] **AC-20 (Was, je Feld):** GIVEN je eine Änderung an Titel, Tag, Zeit, Frist, Zuständigen, Art, Emoji, Ort, Notiz, Erledigt, einem Unterpunkt, der Liste der Unterpunkte (dazu/weg) und einem Zusatzfeld WHEN der Verlauf gelesen wird THEN steht je Änderung eine Angabe mit Feld, altem und neuem Wert in der vorgesehenen Form (`titel`, `tag`, `zeit`, `frist`, `zustaendig` mit `alle` und `namen`, `art` als Bezeichnung, `emoji`, `ort`, `notiz` ohne Wortlaut, `erledigt` nur `neu`, `unterpunkt` mit `text` und `neu`, `unterpunkte` mit `dazu`/`weg`, `zusatz` mit `name`, `alt`, `neu`). Test: `tests/test_speicher.py` (eigene Tests für die reine Funktion `_unterschiede`).
- [x] **AC-21 (Keine Zeile ohne Unterschied):** GIVEN ein Eintrag WHEN er mit denselben Werten gespeichert wird (auch wiederholter Haken ohne Netz) THEN entsteht keine Verlaufszeile und `zuletzt` ändert sich nicht. Test: `tests/test_speicher.py`.
- [x] **AC-22 (Von selbst Entfallendes nicht melden):** GIVEN ein Eintrag mit Frist und Zeit WHEN er auf einen Tag verschoben wird oder seine Zeit von selbst entfällt THEN erscheint nur das Verschieben, nicht die entfallene Frist (jetzt hat er einen Tag) und nicht die entfallene Zeit (neu leer, oder alt leer und neu „irgendwann“). Test: `tests/test_speicher.py`.
- [x] **AC-23 („angelegt“):** GIVEN ein neuer Eintrag WHEN er angelegt wird THEN entsteht eine Zeile mit Art `angelegt` ohne Angaben, mit Person und Quelle. Test: `tests/test_speicher.py`.
- [x] **AC-24 (Grenze 50):** GIVEN ein Eintrag mit 60 Änderungen WHEN aufgeräumt wird THEN bleiben die Zeile `angelegt` und die neuesten 49 weiteren Zeilen, also höchstens 50; „angelegt“ geht nie verloren. Hat ein Eintrag keine Zeile `angelegt` (Eintrag aus der Zeit vor Stufe 5), bleiben die neuesten 50 Zeilen. Test: `tests/test_speicher.py`.
- [x] **AC-25 (Weg mit dem Eintrag):** GIVEN ein Eintrag mit Verlauf WHEN er gelöscht wird THEN ist sein Verlauf mit gelöscht (keine verwaisten Zeilen). Test: `tests/test_speicher.py`.
- [x] **AC-26 (Name überdauert die Person):** GIVEN Mia hat einen Eintrag geändert WHEN Mia aus dem Event entfernt wird THEN bleibt der Verlauf erhalten, und die Zeile zeigt weiterhin den mitgespeicherten Namen „Mia“ (`person_id` ist leer); `zuletzt` bleibt stehen. Test: `tests/test_speicher.py`.
- [x] **AC-27 (Ohne Person ohne Namen):** GIVEN eine Änderung ohne handelnde Person WHEN sie angezeigt wird THEN steht „jemand“ bzw. ohne Namen (`zuletzt.ohne`, `angelegt.ohne`), nie ein Fehler oder „None“. Tests: `tests/test_speicher.py`, `tests/test_oberflaeche.py`.
- [x] **AC-28 (Stille Änderungen):** GIVEN ein Eintrag mit Verlauf WHEN ein anderes Zusatzfeld oder eine Art gelöscht oder eine Person entfernt wird THEN entsteht keine neue Verlaufszeile und `zuletzt` bleibt stehen. Test: `tests/test_speicher.py`.
- [x] **AC-29 (Zeile „Zuletzt geändert von …“):** GIVEN Omi hat gestern 18:30 (Uhr des Geräts) einen Eintrag geändert WHEN der Eintrag in der Leseansicht geöffnet wird THEN steht unter den Knöpfen unauffällig (Nebentext, Linie oben) „Zuletzt geändert von Omi, gestern 18:30“; bei Claude mit „über Claude“; der Zeitpunkt heißt heute/gestern/sonst nach der Uhr des Geräts. Test: `tests/test_oberflaeche.py`.
- [x] **AC-30 (Aufklappbar):** GIVEN ein Eintrag mit Änderungen WHEN die Zeile angetippt oder per Tastatur gewählt wird THEN klappt ein `<details class="verlauf">` auf und zeigt je Änderung Kreis der Person, Name, Quelle, Zeitpunkt und die Angaben; neueste zuerst, „angelegt“ am Ende. Zeile hat „›“ rechts, keinen Standardmarker. Test: `tests/test_oberflaeche.py` (inkl. axe).
- [x] **AC-31 (Lädt erst beim Aufklappen):** GIVEN die Leseansicht ist geöffnet und der Verlauf zu WHEN die Seite lädt und nachzieht THEN geht keine Anfrage an `…/verlauf` hinaus; erst beim Aufklappen gibt es genau eine. Der Plan liefert je Eintrag nur `zuletzt`. Test: `tests/test_oberflaeche.py` (Netzaufrufe zählen), `tests/test_dienst.py`.
- [x] **AC-32 (Bleibt beim Nachziehen offen):** GIVEN der Verlauf ist aufgeklappt WHEN die Leseansicht nach 4 Sekunden nachzieht THEN bleibt er offen und der Knoten der Leseansicht ist derselbe wie vorher (nicht neu erzeugt); hat sich der Eintrag inzwischen geändert (`zuletzt` neu), wird die Ansicht neu gebaut, der Verlauf wieder geöffnet und nachgeladen; ändert sich der offene Eintrag nicht, wird nichts neu gebaut. Test: `tests/test_oberflaeche.py`.
- [x] **AC-33 (Alt-Einträge):** GIVEN ein Eintrag aus der Zeit vor Stufe 5 ohne Verlaufszeile WHEN er geöffnet wird THEN steht dort „Angelegt am {Datum}“ (aus `erstellt`), die Zeile ist nicht aufklappbar (kein „›“, kein `<details>`-Verhalten). Test: `tests/test_oberflaeche.py`.
- [x] **AC-34 (Verlauf-Adresse):** GIVEN ein Eintrag und eine Person des Events WHEN `GET /api/e/<s>/eintraege/<nr>/verlauf` aufgerufen wird THEN kommt `{"erstellt": …, "aenderungen": […]}` (neueste zuerst); für einen unbekannten Eintrag oder ein fremdes Event kommt der übliche Fehler; die Adresse ändert nichts. Test: `tests/test_dienst.py`.
- [x] **AC-35 (`eintrag_lesen` mit letzter Änderung):** GIVEN ein Eintrag mit Änderung WHEN Claude `eintrag_lesen` (englisch `entry_read`) ruft THEN endet der Text mit „Zuletzt geändert: Name, Zeitpunkt (Weltzeit)“ (englisch gleichwertig); ohne Änderung entfällt die Zeile nicht stumm, sondern nennt „Angelegt am …“. Test: `tests/test_konnektor.py`.
- [x] **AC-36 (Neues Werkzeug):** GIVEN die Werkzeugliste WHEN sie geladen wird THEN enthält sie `eintrag_verlauf` (englisch `entry_history`) mit der Angabe `nummer`, als reines Lese-Werkzeug; der Aufruf liefert die Änderungen neueste zuerst mit Person, „über Claude“ bzw. App, Weltzeit und den Angaben in Worten aus den `app.verlauf.…`-Texten; `konnektor.VERSION` bleibt „1“. Test: `tests/test_konnektor.py`.
- [x] **AC-37 (Beide Sprachen):** GIVEN die Verbindung steht auf Deutsch oder Englisch WHEN `eintrag_lesen` und `eintrag_verlauf` aufgerufen werden THEN kommen Beschriftungen, Werkzeugbeschreibung und Verlaufstexte in der Sprache der Verbindung. Test: `tests/test_konnektor.py`.
- [x] **AC-38 (Claude als Quelle):** GIVEN Claude legt über die Verbindung von Olaf einen Eintrag an, ändert ihn, hakt ihn ab oder einen Unterpunkt ab, oder nutzt die Schnelleingabe WHEN der Verlauf gelesen wird THEN trägt jede Zeile Olaf mit Quelle `claude`. Test: `tests/test_konnektor.py`.
- [x] **AC-39 (Schema-Stufe 5):** GIVEN eine neue und eine alte Datenbankdatei WHEN Paula startet THEN stehen beide auf `user_version` 5 mit Spalten `farbe`, `emoji` und Tabelle `aenderungen` samt Index `(eintrag_id, id)`; ein zweiter Start ändert nichts. Test: `tests/test_speicher.py`.
- [x] **AC-40 (Kalender-Abo unverändert):** GIVEN ein Event mit Einträgen, Verlauf und Personen mit Emoji WHEN das Kalender-Abo abgerufen wird THEN ist die Ausgabe Byte für Byte dieselbe wie für dasselbe Event ohne Verlauf und ohne Personen-Emoji (der Test erzeugt beide Ausgaben mit fester Uhr und vergleicht sie; kein Verlauf, kein Emoji der Person, keine Farbe); `paula/kalender.py` und `paula/web/sw.js` bleiben unverändert. Test: `tests/test_kalender.py` mit festem Vergleich.
- [x] **AC-41 (Textkatalog):** GIVEN beide Kataloge WHEN sie verglichen werden THEN haben `texte_de.py` und `texte_en.py` genau dieselben Schlüssel; kein neuer sichtbarer Text steht im Code; die feste Schlüsselliste in `tests/test_auslieferung.py` enthält die neuen `te('…')`-Schlüssel; Deutsch mit korrekten Umlauten. Test: `tests/test_auslieferung.py`.
- [x] **AC-42 (Bestehende Tests bleiben grün):** GIVEN die ganze Testreihe WHEN sie nach dem Bau läuft THEN sind alle bisherigen Tests grün; die rund 150 Aufrufe ohne `durch` verhalten sich wie zuvor (Quelle `app`, ohne Person). Test: gesamte Reihe, `tests/`.
- [x] **AC-43 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md`, `docs/design.md` und `docs/produkt.md` gelesen werden THEN beschreiben sie Farbe, Kürzel, Emoji, Ring, Verlauf, die Grenze 50 und die nicht protokollierten stillen Änderungen. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Dialog

Testlauf (Adversary, eigener Lauf): `.venv/bin/python -m pytest tests -q -x` -> 283 passed, 0 failed, 0 skipped in 143.75s; Ausgabe in `docs/artifacts/personen-kreise-und-verlauf/test-run-adversary.txt`. (`qa_gate.py --run` verweigert: `qa_gate.test_command` ist in config.yaml nicht gesetzt; die Reihe wurde deshalb direkt gelaufen.) Eigene Probe-Skripte (Planer mit temporärer Datenbank, Konnektor über HTTP, Kürzel-Funktion unter node, Playwright) liegen in /tmp/claude-1000/s/852955300971/scratchpad/ (probe1.py bis probe7.py, k.js, test_probe_ui.py, test_probe_ui2.py). Kein Quellcode und kein Test wurde verändert.

### Runde 1
**Adversary:** Jeden AC einzeln gegen Code und eigene Probe belegt (nicht nur gegen die Tests des Entwicklers).

Confirmation:
  AC: AC-01
  Code reference: paula/speicher.py:435
  Evidence: `_person_einfuegen` zählt die Farben des Events und nimmt `anzahl.index(min(anzahl))` (kleinste Nummer bei Gleichstand). Probe probe1.py: Omi, Opa, Olaf -> 0, 1, 2; Migrationsprobe: 10 Personen -> 0..7, 0, 1.
  Status: CONFIRMED

Confirmation:
  AC: AC-02
  Code reference: paula/speicher.py:480
  Evidence: `person_aendern` schreibt nie `farbe`; Entfernen einer Person (probe1.py, Mia) lässt andere Farben unberührt, da die Farbe gespeichert ist.
  Status: CONFIRMED

Confirmation:
  AC: AC-03, AC-39
  Code reference: paula/speicher.py:94
  Evidence: Stufe-4-Datei mit 13 Personen in zwei Events, absichtlich verschränkt angelegt (probe3.py): Farbe = Anzahl früherer Personen des Events modulo 8 (Event 1: 0,1,2,3,4,5,6,7,0,1; Event 2: 0,1,2), emoji leer, user_version 5, zweiter Start ändert nichts, Index `aenderungen_eintrag` auf (eintrag_id, id), Spalten wie verlangt.
  Status: CONFIRMED

Confirmation:
  AC: AC-04
  Code reference: paula/speicher.py:471
  Evidence: `_nur(...)` lässt nur name/sprache/emoji (anlegen) bzw. dazu erinnerung_* (ändern) zu: `farbe`, `erstellt`, `zuletzt` -> Fehler `eingabe` bei anlegen und ändern (probe1.py). Konnektor: `person_hinzufuegen` mit `farbe=3` -> isError "Die Angaben konnten nicht gelesen werden." (probe5.py). Person liefert `farbe` und `emoji` (paula/speicher.py:458).
  Status: CONFIRMED

Confirmation:
  AC: AC-05, AC-06, AC-07
  Code reference: paula/web/app.js:282
  Evidence: `kuerzelRechnen` unter node ausgeführt (k.js): Steffi/Jonas/Mia -> S, J, M; Omi/Opa/Olaf -> Om, Op, Ol; Omi/Omar -> Om, Oa; Omi/Omar/Oiwa -> Om, Oa, Oi; Oma/Omar -> Om, Oa; Bo/Bob/Bobo -> Bo, Bb, B2; "O." + Olaf + Omi -> O2, Ol, Om (Name ohne zweites Zeichen -> Ausweichreihe); olaf/Omi/OLGA -> Ol, Om, Og (Groß/Klein egal); zwölf Namen mit gleichem Anfang -> 12 verschiedene Kürzel; 34 Namen "O.", "O..", ... -> 34 verschiedene; 40 Namen -> 34 verschiedene, danach "Oz" (wie spezifiziert). Nie mehr als zwei Zeichen, außer bei kombinierenden Zeichen (siehe F003).
  Status: CONFIRMED

Confirmation:
  AC: AC-08, AC-09
  Code reference: paula/web/app.js:980
  Evidence: `personenKreise` macht den Kreis zum Knopf mit `aria-label` "Emoji für {name} wählen", `emojiWahl` zeigt Überschrift (`.emtitel`) und "Kein Emoji (Kürzel „{kuerzel}“ zeigen)", rechnet das Kürzel erst beim Klick. Hinweis wörtlich in paula/texte_de.py:226 und sinngleich in paula/texte_en.py:226. Test `test_emoji_fuer_eine_person_waehlen_und_leeren` grün. Plan liefert `emoji` an der Person (probe1/probe6).
  Status: CONFIRMED

Confirmation:
  AC: AC-10, AC-12
  Code reference: paula/speicher.py:480
  Evidence: probe1.py: None/"" -> "", "🦊" -> "🦊", " 🦊 " -> "🦊", "👨‍👩‍👧" angenommen; "ab", "🦊🦊", "🦊a", 5, True, Liste, "‍" -> Fehler `emoji`. Ungültiger Name zusammen mit gültigem Emoji: Emoji wird zurückgerollt. Geprüft wird nur bei Änderung (`daten["emoji"] != bisher["emoji"]`). `event_anlegen_durch` übernimmt das Emoji des Anlegers (paula/speicher.py:267, probe6.py).
  Status: CONFIRMED

Confirmation:
  AC: AC-11, AC-35 (Teil), AC-36, AC-37, AC-38
  Code reference: paula/konnektor.py:315
  Evidence: probe5.py über HTTP: `person_hinzufuegen` und `person_aendern` und `meine_einstellungen` mit emoji speichern, ungültiges Emoji -> isError mit Begründung; Übersicht nennt "🦉 Olaf, 🐙 Mia" vor dem Namen. `eintrag_verlauf` (englisch `entry_history`, readOnlyHint true) liefert neueste zuerst "Olaf, über Claude, 2026-12-06 09:37 (Weltzeit): Titel: „Kaffee“ -> „Kaffee 2“", zuletzt "Angelegt"; englisch "via Claude ... UTC". Alle Zeilen Olaf/claude (anlegen, ändern). `konnektor.VERSION` unverändert (git diff).
  Status: CONFIRMED

Confirmation:
  AC: AC-18, AC-23, AC-27
  Code reference: paula/dienst.py:354
  Evidence: `_durch` gibt `(anfrage[WER], "app")`; `_event` (paula/dienst.py:83) setzt WER nur für Personen dieses Events. Speicher schreibt für eine fremde Nummer `person_id=None, name=None` (probe1.py: durch=(9999,"app")). `angelegt`-Zeile mit angaben [] entsteht (probe1.py). Anzeige ohne Namen: paula/web/app.js:632 (`z.name ?? t('verlauf.jemand')`), paula/web/app.js:594.
  Status: CONFIRMED

Confirmation:
  AC: AC-19, AC-21, AC-22, AC-24, AC-25, AC-26, AC-28
  Code reference: paula/speicher.py:884
  Evidence: `_verlauf_schreiben` schreibt `_jetzt()`; `_verlauf_nach` schreibt nur bei Unterschied (probe1: gleiche Werte und `erledigt: False` auf offenem Eintrag -> keine Zeile). Frist+Zeit -> Tag: nur "tag" (+ echte neue Uhrzeit) gemeldet, nie die entfallene Frist (probe4/probe1). 60 Änderungen -> genau 50 Zeilen (angelegt + neueste 49); ohne angelegt-Zeile -> 50 neueste (probe7.py). Eintrag löschen und Event löschen: keine verwaisten Zeilen (probe1, probe6). Person entfernen: Name "Mia" bleibt, person_id leer, `zuletzt` bis auf `person` gleich. Zusatzfeld und Art löschen: keine neue Zeile, `zuletzt` gleich (probe1, probe4).
  Status: CONFIRMED

Confirmation:
  AC: AC-20
  Code reference: paula/speicher.py:829
  Evidence: probe4.py je Feld: titel, tag, zeit (alt/neu als Objekt), frist, zustaendig {alle,namen}, art als Bezeichnung (alt/neu None möglich), emoji, ort, notiz ohne Wortlaut, erledigt nur `neu`, unterpunkt {text,neu}, unterpunkte {dazu,weg}, zusatz {name,alt,neu}: jeweils genau eine Angabe in der vorgesehenen Form.
  Status: CONFIRMED

Confirmation:
  AC: AC-13 (Teil), AC-15, AC-16, AC-17
  Code reference: paula/web/app.js:309
  Evidence: `kreis()` setzt nur Klassen (`f0`..`f7`, `bild`, `zw`, `gross`, `me-av`), `role="img"`+`aria-label` allein, `aria-hidden` mit sichtbarem Namen. `grep style=` in app.js: nur das schon vorher vorhandene `.style.opacity` (CSSOM, kein `style=`). Kontrast eigen gerechnet (24 Messungen aus app.css): hell min. 6,56:1, dunkel min. 6,62:1, beide dunklen Blöcke tragen dieselben Werte. Eigener axe-Lauf auf Leseansicht eines erledigten Eintrags mit aufgeklapptem Verlauf: keine Verstöße (test_probe_ui.py).
  Status: CONFIRMED

Confirmation:
  AC: AC-29, AC-30, AC-31, AC-32, AC-33, AC-34
  Code reference: paula/web/app.js:608
  Evidence: `verlaufZeile` zeigt `<details class="verlauf">` nur bei `e.zuletzt`, sonst `<p class="verlauf">Angelegt am …</p>` (kein Aufklappen); `verlaufLaden` holt erst im `toggle`-Ereignis (paula/web/app.js:637); `nachziehen` (paula/web/app.js:481) baut nur bei geändertem Eintrag neu und öffnet danach wieder. Plan liefert nur `zuletzt` (paula/speicher.py:658ff., test_dienst grün). GET `/verlauf` liest nur (paula/dienst.py:398, POST -> 405 im Test), fremdes Event/unbekannter Eintrag -> 404.
  Status: CONFIRMED

Confirmation:
  AC: AC-40
  Code reference: paula/speicher.py:658
  Evidence: `git diff --stat HEAD -- paula/kalender.py paula/web/sw.js` leer; `tests/test_kalender.py::test_abo_bleibt_ohne_verlauf_und_ohne_personen_emoji` (aus dem RED-Commit) vergleicht vier Abo-Ausgaben vor/nach Emoji und vier Änderungen bytegleich bei fester Uhr.
  Status: CONFIRMED

Confirmation:
  AC: AC-41
  Code reference: paula/texte_en.py:536
  Evidence: `set(TEXTE_de) ^ set(TEXTE_en) == set()`, je 566 Schlüssel; alle `te('…')`/`t('…')`-Schlüssel der App sind im Katalog (nur dynamische Präfixe wie 'verlauf.'+feld); Umlaute korrekt (paula/texte_de.py:536ff.).
  Status: CONFIRMED

Confirmation:
  AC: AC-42, AC-43
  Code reference: paula/dienst.py:359
  Evidence: Gesamtlauf 283 passed, 0 failed, 0 skipped (test-run-adversary.txt); `_sammlung(..., durch=False)` lässt Personen, Arten, Felder unberührt. Doku: docs/umsetzung.md (Zeilen 132 bis 141: Farbe, Kürzel, Emoji, Ring, Verlauf, Grenze 50, stille Änderungen), docs/design.md ("Personen-Kreise", Verlauf), docs/produkt.md gelesen.
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: MEDIUM
  Category: spec_violation
  Code reference: paula/web/app.css:370
  Description: Die Regel `.vliste .av{margin:0;box-shadow:none}` steht nach `.av.me-av{box-shadow:… 0 0 0 3px var(--ink)}` (paula/web/app.css:352) und hat gleiche Spezifität; damit verliert der eigene Kreis im aufgeklappten Verlauf den Ring. Gemessen (test_probe_ui2.py, Jonas = „ich“): Karte `J` -> `rgb(255,255,255) 0 0 0 1.5px, rgb(26,37,33) 0 0 0 3px`; Zuständig-Pillen `J` ebenso; Verlauf `J` -> `none`.
  Spec requirement: AC-14 — „WHEN seine Kreise gezeichnet werden THEN trägt sein Kreis einen Ring in Textfarbe“; AC-13 — gleicher Kreis auch im Verlauf.
  Conflict: Im Verlauf, wo der eigene Kreis oft vorkommt (eigene Änderungen), ist er von fremden nicht zu unterscheiden. Kein Test deckt den Verlauf bei AC-14 ab (tests/test_oberflaeche.py:2177 prüft nur Kopf, Leseansicht, Personen-Seite).
  Remediation: In `.vliste .av` nur `margin:0` setzen oder `.vliste .av.me-av{box-shadow:0 0 0 1.5px var(--surface),0 0 0 3px var(--ink)}` ergänzen; Test um den Verlauf erweitern.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: spec_violation
  Code reference: paula/konnektor.py:270
  Description: `_zuletzt_text` nimmt `e["zuletzt"]` nur auf `None` aus. Ein frisch angelegter Eintrag hat aber die `angelegt`-Zeile als `zuletzt`; `eintrag_lesen`/`eintrag_anlegen` über Claude melden dann „Zuletzt geändert: Olaf, über Claude, 2026-12-06 09:37 (Weltzeit)“, obwohl nie etwas geändert wurde (probe5.py). Die App unterscheidet das korrekt („Angelegt von …“, paula/web/app.js:601ff. über `z.art === 'angelegt'`).
  Spec requirement: AC-35 — „ohne Änderung … nennt „Angelegt am …““; AC-23 sagt, `angelegt` ist keine Änderung (Art `angelegt` ohne Angaben).
  Conflict: Konnektor und App sagen für denselben Eintrag Verschiedenes; Claude liest eine Änderung, die es nicht gab. Die Spec ist hier knapp (AMBIGUOUS-Grenzfall), der Zustand „nur angelegt“ wird im Test von AC-35 nicht geprüft.
  Remediation: In `_zuletzt_text` bei `letzte["art"] == "angelegt"` „Angelegt von {name}, …“/„Angelegt am …“ ausgeben.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:282
  Description: Das zweite Kürzelzeichen wird mit `toLowerCase()` gebildet; `İ` wird zu `i` + kombinierendem Punkt (zwei Codepunkte). Probe: Namen „Oİ“, „Oa“ -> „Oi̇“ (3 Codepunkte, optisch weiter zwei Zeichen). Ebenso gruppiert `İ` nicht mit `I`/`i`.
  Spec requirement: AC-07 — „Ein Kürzel hat nie mehr als zwei Zeichen.“
  Conflict: Nur bei seltenen Buchstaben mit mehrteiliger Kleinschreibung; Darstellung bleibt zwei Zeichen breit.
  Remediation: Nach `toLowerCase()` auf ein Zeichen prüfen und sonst das Original behalten (wie bei `gross()`).

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:481
  Description: `nachziehen` vergleicht nur den JSON des Eintrags (`offen.marke`). Ändern sich Namen/Emoji/Farbe von Personen, Bezeichnungen von Arten/Zusatzfeldern, bleibt eine offene Leseansicht (Kreise der Zuständigen, Artname) bis zum Schließen veraltet; vorher wurde alle 4 s neu gebaut.
  Spec requirement: AC-32 verlangt ausdrücklich „ändert sich der offene Eintrag nicht, wird nichts neu gebaut“; AC-07 „alle Kreise der Seite aufgefrischt“.
  Conflict: Beide Sätze stehen in Spannung, nur durch Code-Lesen belegt (nicht als Lauf).
  Remediation: Marke um `plan.personen` (id, name, emoji, farbe) erweitern.

Finding:
  ID: F005
  Severity: LOW
  Category: anti_pattern
  Code reference: paula/speicher.py:829
  Description: (zu den gemeldeten Punkten c, d) Ein Unterpunkt mit geändertem Text erscheint als „weg“ plus „dazu“; ändert dieselbe Anfrage zugleich dessen Haken, geht die Haken-Änderung in der Anzeige unter (Zeile 861–863). Leere Zusatz-/Ortswerte stehen als "" im Verlauf, die Anzeige macht daraus „–“ (paula/web/app.js:617).
  Spec requirement: AC-20 nennt nur `unterpunkt` (Haken) und `unterpunkte` (dazu/weg); Textänderung ist nicht geregelt.
  Conflict: Keine Verletzung; Verhalten ist spec-konform, aber knapp.
  Remediation: Keine nötig (dokumentieren).

Finding:
  ID: F006
  Severity: LOW
  Category: spec_violation
  Code reference: paula/texte_en.py:258
  Description: Die Spec nennt für `eintrag_lesen` den englischen Namen `entry_read`; der Katalog trägt seit jeher `read_entry` (paula/texte_en.py:258). Das neue Werkzeug heißt wie in der Spec `entry_history`. Außerdem nennt AC-13 einen „Filter nach Personen“, den die App nicht hat (docs/context/personen-kreise-und-verlauf.md:153; Filter-Dialog zeigt keine Kreise).
  Spec requirement: AC-35, AC-13
  Conflict: Fehler in der Spec, nicht im Code; die Tests prüfen den tatsächlichen Namen.
  Remediation: Spec berichtigen.

**Implementierer:** (Runde 1 ohne Antwort; Prüfung läuft ohne Rückfrage.)

### Runde 2
**Adversary:** Gezielte Angriffe auf die schwächsten Stellen aus Runde 1.

1. Stufe-5-Migration auf alter Datei: zwei Events, verschränkte Anlage (probe3.py) -> richtige Farben je Event, zweiter Start ändert nichts, Zeilenzahl gleich. Alt-Eintrag ohne Verlaufszeile: `zuletzt` = None, `erstellt` gesetzt, `verlauf()` -> `aenderungen: []`; Konnektor nennt „Angelegt am 2026-12-06“ (probe5/probe7). Erste Änderung am Alt-Eintrag: keine `angelegt`-Zeile wird nachträglich erfunden, Grenze 50 gilt ohne angelegt (probe7: 50 Zeilen, neueste A59, älteste A10). Ergebnis: hält.
2. Grenze 50 mit angelegt: 60 Änderungen -> 50 Zeilen, letzte Zeile `angelegt`, zweitneueste A11 (also 49 weitere). Hält.
3. Keine Zeile ohne Unterschied: gleicher Titel, `erledigt:false` auf offenem Eintrag, wiederholter Unterpunkt-Haken (probe1) -> 1 Zeile (nur `angelegt`) bzw. 2 (ein echter Haken). Hält.
4. Von selbst Entfallendes: Eintrag mit Frist wird auf Tag verschoben -> nur `tag`; Zeit alt leer -> neu „irgendwann“ nicht gemeldet; Zeit mit echter Uhrzeit beim Verschieben wird gemeldet (spec: nur „neu leer“ oder „alt leer, neu irgendwann“ entfällt). Zurück nach „bald“: nur `tag`. Hält.
5. Person außerhalb des Events als `durch`: `durch=(9999,"app")` -> Zeile ohne Person und Namen; Dienst ignoriert Kopf einer Person aus einem anderen Event (`_event`, paula/dienst.py:83). Hält.
6. `farbe` als Eingabe: Speicher, Dienst (`_nur`), Konnektor lehnen ab (probe1, probe5). Hält.
7. Emoji-Regel: Randfälle in Runde 1; zusätzlich nicht-String-Typen abgelehnt, Emoji-Zeichen mit Leerraum getrimmt. Rollback bei zeitgleich ungültigem Namen. Hält.
8. Verlauf lädt erst beim Aufklappen: Code (`ontoggle`, kein Abruf in `lesen`), Tests `test_verlauf_laedt_erst_beim_aufklappen` und `test_aufgeklappter_verlauf_uebersteht_das_nachziehen` grün; Plan enthält kein `angaben`/`aenderungen`. Hält. Schwach: Offline beim Aufklappen bleibt die Liste still leer (`verlaufLaden` schluckt den Fehler, `still=true`), kein Test; kein AC verlangt eine Meldung.
9. `style=`: kein `style=` im erzeugten HTML des Dialogs (Test und eigener Lauf), CSS färbt über Klassen. Hält.
10. Kalender-Abo: Dateien unverändert, bytegleicher Test grün; Schwäche: der Test vergleicht dasselbe Event vor/nach, nicht zwei getrennte Events — dadurch aber nicht schwächer, weil die Uhr fest ist.
11. XSS (test_probe_ui.py): Person „<img src=x onerror=…>“, Titel `"><b>x</b>`, Ort, Zusatzfeldname und -wert, Unterpunkt-Text mit HTML -> im Verlauf, auf der Personen-Seite und im Kürzel nur als Text; `window.__x` bleibt unset, kein `<img>` im Dialog. Hält.
12. Gleiche Schlüssel in beiden Katalogen: 566/566, symmetrische Differenz leer. Hält.
13. Gemeldete Punkte (a) bis (e) bewertet:
   (a) Testkorrektur `{"erledigt": True}` -> `{"ort": "Garten"}` in `test_kreise_und_verlauf_mit_axe` (tests/test_oberflaeche.py:2236) ist legitim: erledigte Karten haben laut Design keine Fußzeile (Test zu „Baum besorgen“ prüft `.cf` count 0), der Test erwartet 8 Kreise auf der Karte. Es verdeckt keinen Mangel: eigener axe-Lauf auf der Leseansicht eines erledigten Eintrags mit aufgeklapptem Verlauf (Zeile „Abgehakt“) meldet keine Verstöße; „Abgehakt“ prüft `test_verlauf_aufklappen_zeigt_die_aenderungen` weiter.
   (b) Vierter Parameter `titel` an `emojiWahl` (paula/web/app.js:995): bestehende Aufrufer mit zwei Argumenten sind unverändert (Vorgabewerte); nötig für den Text „Emoji für Omi wählen“. Kein Mangel.
   (c) Textänderung eines Unterpunkts als „weg“+„dazu“: siehe F005, spec-konform, LOW.
   (d) Leere Zusatzwerte als "": siehe F005, Anzeige macht „–“; Konnektor ebenso (paula/konnektor.py:290). Kein Mangel.
   (e) „Filter nach Personen“ existiert nicht: Spec-Fehler, siehe F006. Kein Mangel im Code.

**Implementierer:** (keine Antwort; Entscheidung liegt beim Orchestrator.)

### Runde 3 (Nachprüfung der Behebungen F001, F002, F004)
**Adversary:** Eigener Gesamtlauf `.venv/bin/python -m pytest -q tests/` -> 285 passed, 0 failed, 0 skipped (146 s), Ausgabe in `docs/artifacts/personen-kreise-und-verlauf/test-run-adversary.txt`. Zeilenangaben aller `Code reference:`-Zitate an den jetzigen Stand angepasst. Kataloge: 566 Schlüssel je Sprache, symmetrische Differenz leer. kalender.py und sw.js weiter unverändert.

Confirmation:
  AC: AC-14
  Code reference: paula/web/app.css:370
  Evidence: `.vliste .av.me-av` (Spezifität 0,3,0) gibt dem eigenen Kreis im Verlauf den Ring. Eigene Playwright-Probe (test_probe_ui3.py::test_ring, hell und dunkel): hell Jonas `rgb(255,255,255) 0 0 0 1.5px, rgb(26,37,33) 0 0 0 3px` (= --ink #1A2521), dunkel `rgb(29,37,35) 1.5px, rgb(233,238,235) 3px` (= --ink #E9EEEB); fremder Kreis „S“ im Verlauf `none`. F001 behoben.
  Status: CONFIRMED

Confirmation:
  AC: AC-35
  Code reference: paula/konnektor.py:270
  Evidence: `_zuletzt_text`, Probe probe8.py über HTTP, de und en: nur angelegt über App mit Person -> „Angelegt von Omi, … (Weltzeit)“ / „Created by Omi, … UTC“; über Claude -> „Angelegt von Omi, über Claude, …“ / „Created by Omi, via Claude, …“; ohne Person (App wie Claude) -> „Angelegt am 2026-12-06“ / „Created on …“; nach echter Änderung weiter „Zuletzt geändert: Omi, über Claude, … (Weltzeit)“ / „Last changed: Omi, via Claude, … UTC“; Eintrag ohne Verlaufszeile -> „Angelegt am …“ (Runde 1). Neue Schlüssel in beiden Katalogen (paula/texte_de.py:570, paula/texte_en.py:570). F002 behoben.
  Status: CONFIRMED

Confirmation:
  AC: AC-32
  Code reference: paula/web/app.js:481
  Evidence: `leseMarke(e)` (paula/web/app.js:478) umfasst Eintrag, „ich“ und (id, name, emoji, farbe) aller Personen. Probe test_probe_ui3.py::test_rename_offen: Verlauf offen, 9 s warten -> Knoten des `details` derselbe, 0 DOM-Mutationen (kein Neuaufbau, kein Flackern). Nach Umbenennen Steffi -> Stefanie mit Emoji von außen: Leseansicht zeigt nach dem Nachziehen „Stefanie“ und das Emoji, Verlauf bleibt offen und geladen (2 Kreise, neuer Name/Emoji in der Liste); danach 9 s lang keine weiteren Mutationen (4 -> 4), also kein Neuaufbau-Loop. F004 behoben.
  Status: CONFIRMED

Confirmation:
  AC: AC-35, AC-41
  Code reference: paula/texte_de.py:570
  Evidence: Deutsche Texte `konnektor.aus.eintrag_angelegt` (Zeile 570) und `.claude` (571) sowie die `app.verlauf.…`-Texte ab Zeile 536 gelesen: korrekte Umlaute, dieselben Schlüssel wie im englischen Katalog (566 je Sprache).
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: paula/web/app.js:309
  Evidence: Bewertet an den vorhandenen Stellen: Karten, Kopf, „Wer bist du?“, Personen-Seite, Zuständigenliste der Leseansicht, Zuständig-Pillen und Verlauf tragen alle über `kreis()` dieselbe Klasse `.fN` und dasselbe Kürzel/Emoji; große Fassung 38 px für Kopf, „Wer bist du?“ und Personen-Seite (Test `test_kreise_tragen_ueberall_dieselbe_farbe_und_groesse` grün). Einen „Filter nach Personen“ gibt es in der App nicht (Spec-Ungenauigkeit, im Kontext-Dokument docs/context/personen-kreise-und-verlauf.md:153 vermerkt); dieser Teil des AC ist gegenstandslos und nicht prüfbar, kein Mangel im Code.
  Status: CONFIRMED (ohne den nicht vorhandenen Filter)

Neue Befunde: keine. Offen bleiben nur die LOW-Hinweise F003 (kombinierendes Zeichen bei `İ`), F005 (Textänderung Unterpunkt als weg/dazu, spec-konform) und F006 (Spec nennt `entry_read` und einen nicht vorhandenen Filter; Spec-Fehler). Stand der Behebungen: F001, F002, F004 behoben und geprüft.

**Implementierer:** F001, F002, F004 behoben (uncommittet im Worktree).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); der Orchestrator hat keine Tabelle angehängt. Von Hand geprüft für die neuen Felder:

| Feld | Produktions-Schreibstellen | Bedingung davor | Test für diesen Weg |
|------|---------------------------|-----------------|---------------------|
| `personen.farbe` | paula/speicher.py:435 (`_person_einfuegen`) und Migration paula/speicher.py:94 | nur beim Anlegen einer Person (seltenste Farbe) bzw. einmal bei Stufe 5; nie bei Änderung | tests/test_speicher.py (Reihenfolge, Gleichstand, alte Datei) |
| `personen.emoji` | paula/speicher.py:480 (`person_aendern`), paula/speicher.py:267 (`_von`) | nur wenn `emoji` neu gesetzt wird und `regeln.emoji_lesen` besteht | tests/test_speicher.py, tests/test_dienst.py, tests/test_konnektor.py |
| `aenderungen` (Zeilen) | paula/speicher.py:884 (`_verlauf_schreiben`) | `angelegt` bei jedem neuen Eintrag; `geaendert` nur bei nicht leerer Liste aus `_unterschiede` | tests/test_speicher.py (kein Unterschied, Grenze 50, stille Änderungen) |

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Die Behebungen F001, F002 und F004 halten der Nachprüfung stand; keine neuen Befunde. Offen nur LOW: F003, F005, F006 (Spec-Fehler, kein Codemangel).
Tests: 285 passed, 0 failed, 0 übersprungen
Edge cases: Ring hell/dunkel im Verlauf, Konnektor de/en mit/ohne Person und Quelle, Neuaufbau bei Umbenennen ohne Loop: alle geprüft, nichts gebrochen
Regressions: Keine gefunden
Checklist: 43/43 Punkte bewiesen (AC-13 ohne den in der App nicht vorhandenen Filter nach Personen; AC-43 durch Lesen der Doku)

## Geprüfte Dateien

- sha256:62225b29796486d2ad9b2fac2cce0dc6eb474c30111212cc092a51d10c5afa02  paula/dienst.py
- sha256:7cb2888e6ee71ee529a2ffefed9f70c80d78dd2380fa5dc1eeaa2ef570120203  paula/konnektor.py
- sha256:69ea08856bdbd09470669e632593506726ad7faf0302c0b3f3f0ec93850bd2aa  paula/speicher.py
- sha256:ba7e35c7f4033f3e6f6cebbe1e29c34d7eb76870296bffd2d1c472bde048965f  paula/texte_de.py
- sha256:54b13bf34c0c7f69084a99e5a3be53d3a56fc98822edc3946aa20bae936f8a03  paula/texte_en.py
- sha256:1fe2a0d287552ddd44f410a0db45dd99bd737df910195d2eb74e16fcb10ef2f3  paula/web/app.css
- sha256:dfc749cd9f859c00594fcd090d519df2d229fb27019b998e0996aaa85ea26177  paula/web/app.js

## Prüfbasis

- base: 85cb4bae380d5cbd6e48c05cdd973a1b80193499
- blob:9efd8d717bd739368e2373c77fa43e079cb92009  paula/dienst.py
- blob:c9874a9d1e94f15b068f754855ab1b7534a1e6c0  paula/konnektor.py
- blob:299125d920b370aa9b7d456869a1b08fad760021  paula/speicher.py
- blob:c441364126e72e871a836f4ea8c8f914bfba2908  paula/texte_de.py
- blob:1f1bb8c7736d9994a5eeb21488d39435804cefa1  paula/texte_en.py
- blob:b57a62eba1a18e198bcf0320cb2f43a8b7efafbc  paula/web/app.css
- blob:bcc123c9e4d915949d51686ccc6a18f1aab6314e  paula/web/app.js
- fp:c20cfe08d1ad2842e15f4549540be0832c556560a9436b7675e0e166ae9dded1  paula/dienst.py
- fp:0cc40a4764a187a13c038252c043062b2428ff619f0f3c9ba2394a7b82d9e0a8  paula/konnektor.py
- fp:e887d38e498d37486f9c8bd10fb52d7814525094f2a5a84ef1c8575e878038d5  paula/speicher.py
- fp:4aeb85320c6beab6492d342814b1f0849a3d70cb0d2e1258120dad79f568a738  paula/texte_de.py
- fp:f8e765029bff02d9d9d93a67f20d38c407582428716964dcb82640579638c10b  paula/texte_en.py
- fp:f03e9449c801caacf125f523d595739a2507ca2e5df9af839bb822e231236dec  paula/web/app.css
- fp:b6f11a8ca6fcd50030f6bc177ecdd8fab87c6d42d22eeb1269e952f339bd3319  paula/web/app.js
