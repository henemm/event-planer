# Adversary Dialog — kalender-arten-je-person
Spec: docs/specs/feature/kalender-arten-je-person.md
Datum: 2026-12-06 16:56

## Checkliste
- [x] **AC-01 (Schema-Stufe 6):** GIVEN eine neue und eine alte Datenbankdatei der Stufe 5 mit Personen und Arten WHEN Paula startet THEN stehen beide auf `user_version` 6 mit Tabelle `kalender_wahl` (Schlüssel `(person_id, art_id)`, beide mit `ON DELETE CASCADE`) und Spalte `personen.kalender_ohne_art` (Vorgabe 0); die alte Datei hat keine Zeilen in `kalender_wahl`, nichts ist verloren, ein zweiter Start ändert nichts. Test: `tests/test_speicher.py` mit alter Datei.
- [x] **AC-02 (Vorgabe ist die Einstellung des Events):** GIVEN eine Person ohne eigene Wahl WHEN `kalender_wahl` gelesen wird THEN liefert es je Art `{id, bezeichnung, emoji, zeigen, vorgabe}` in der Reihenfolge von `arten()`, mit `zeigen == vorgabe == im_kalender` (Programm und Essen wahr, Einkauf und Aufgabe falsch), und `ohne_art` ist falsch; eine unbekannte Person ergibt `Fehler("unbekannt")`. Test: `tests/test_speicher.py`.
- [x] **AC-03 (Abweichung setzen):** GIVEN Ida ohne eigene Wahl WHEN sie über `kalender_wahl_setzen` Einkauf einschaltet und Programm ausschaltet THEN liefert `kalender_wahl` für Einkauf `zeigen` wahr bei `vorgabe` falsch und für Programm `zeigen` falsch bei `vorgabe` wahr; die Tabelle `kalender_wahl` hat genau zwei Zeilen für Ida und keine für Karl; Karls Wahl ist unverändert die Vorgabe. Test: `tests/test_speicher.py`.
- [x] **AC-04 (Zurücknehmen löscht die Abweichung):** GIVEN Idas Abweichungen aus AC-03 WHEN sie Einkauf wieder ausschaltet und Programm wieder einschaltet (Werte gleich der Vorgabe) THEN sind beide Zeilen in `kalender_wahl` gelöscht (Zeilenzahl 0) und `kalender_wahl` liefert wieder die Vorgabe; `ohne_art` wahr setzt die Spalte auf 1, falsch auf 0. Test: `tests/test_speicher.py`.
- [x] **AC-05 (Neue Art und geänderte Vorgabe):** GIVEN Ida hat Einkauf eingeschaltet WHEN danach eine neue Art „Spiele“ angelegt wird THEN folgt sie für Ida und Karl der Vorgabe des Events (`zeigen == im_kalender`, keine Zeile); WHEN das Event die Vorgabe von Essen auf „nicht im Kalender“ ändert THEN folgt Karl (ohne Zeile) mit `zeigen` falsch, und Ida mit eigener Zeile für Einkauf behält Einkauf eingeschaltet. Test: `tests/test_speicher.py`.
- [x] **AC-06 (Aufräumen):** GIVEN Zeilen in `kalender_wahl` für Ida und Karl WHEN eine Art gelöscht, eine Person entfernt oder das Event gelöscht wird THEN verschwinden die zugehörigen Zeilen (keine verwaisten, geprüft mit einer Abfrage auf `kalender_wahl`). Test: `tests/test_speicher.py`.
- [x] **AC-07 (Eingabefehler, alles oder nichts):** GIVEN eine Anfrage an `kalender_wahl_setzen` WHEN sie eine Art eines anderen Events, eine nicht vorhandene Art, einen Schlüssel, der keine ganze Zahl ist, einen Wert, der kein Wahrheitswert ist, ein unbekanntes Feld oder `arten` als Nicht-Objekt nennt THEN wirft sie `Fehler("unbekannt")` bzw. `Fehler("eingabe")`, und auch gültige Teile derselben Anfrage sind nicht gespeichert. Test: `tests/test_speicher.py`.
- [x] **AC-08 (Zählt den Stand nicht):** GIVEN ein Event mit Stand N WHEN eine Wahl gesetzt oder zurückgenommen wird THEN ist `stand_nummer` weiter N (und `GET /api/e/<s>?seit=N` antwortet 304). Test: `tests/test_speicher.py`, `tests/test_dienst.py`.
- [x] **AC-09 (Leere Anfrage):** GIVEN eine Person mit oder ohne Wahl WHEN `kalender_wahl_setzen` mit `{}` aufgerufen wird THEN ändert sich nichts und es kommt die aktuelle Wahl zurück. Test: `tests/test_speicher.py`.
- [x] **AC-10 (Regression: Unverändertes bleibt unverändert):** GIVEN das Beispiel-Event bei fester Uhr und niemand hat eine Wahl getroffen WHEN das Abo für Ida und Karl, je „alles“ und „nur meins“, sowie das Abo für alle Events abgerufen wird THEN ist jede der Ausgaben Byte für Byte gleich dem Vergleichstext, der vor der Änderung mit dem unveränderten Stand erzeugt und fest in den Test geschrieben wurde; Einträge ohne Art fehlen weiter. Test: `tests/test_kalender.py`.
- [x] **AC-11 (Filter je Person):** GIVEN Karl schaltet Einkauf ein und Ida schaltet Programm aus WHEN die Abos erzeugt werden THEN enthält Karls Abo die Einkauf-Einträge und alle Programm-Einträge, Idas Abo enthält keinen Programm-Eintrag und keinen Einkauf-Eintrag; zwei Personen desselben Events bekommen so verschiedene Texte. Test: `tests/test_kalender.py`.
- [x] **AC-12 (Einträge ohne Art):** GIVEN ein Eintrag ohne Art WHEN Ida „ohne Art“ einschaltet THEN erscheint er in Idas Abo (Titel nur mit dem eigenen Emoji des Eintrags, falls vorhanden, ohne Fehler bei fehlender Art), in Karls Abo und bei Vorgabe nicht; nach dem Ausschalten verschwindet er wieder. Test: `tests/test_kalender.py`.
- [x] **AC-13 (Nur meins):** GIVEN Idas Wahl aus AC-11 WHEN das Abo „nur meins“ erzeugt wird THEN erscheinen nur Einträge, die Ida gehören oder für alle sind, und davon nur die Arten ihrer Wahl (beide Bedingungen gelten). Test: `tests/test_kalender.py`.
- [x] **AC-14 (Alle meine Events):** GIVEN Ida ist in zwei Events dabei und schaltet nur im ersten Event Einkauf ein WHEN das Abo für alle Events erzeugt wird THEN erscheinen Einkauf-Einträge nur aus dem ersten Event; im zweiten gilt dort ihre Wahl (die Vorgabe). Test: `tests/test_kalender.py`.
- [x] **AC-15 (Adresse bleibt, Inhalt wechselt):** GIVEN das Abo einer Person über den Dienst mit ETag E WHEN sie eine Wahl ändert THEN liefert dieselbe Adresse (Schlüssel unverändert, `GET …/adressen` unverändert) beim nächsten Abruf einen anderen Inhalt mit anderem ETag; ein Abruf mit `If-None-Match: E` bekommt 200 statt 304; ohne weitere Änderung bringt der Abruf mit dem neuen ETag 304. Test: `tests/test_kalender.py` (Abschnitt über HTTP).
- [x] **AC-16 (Lesen):** GIVEN eine Person eines Events WHEN `GET /api/e/<s>/personen/<nr>/kalender` aufgerufen wird THEN kommt 200 mit `{"arten": […], "ohne_art": …}` wie `kalender_wahl`; für eine unbekannte Person oder eine Person eines anderen Events kommt 404; der Aufruf ändert nichts. Test: `tests/test_dienst.py`.
- [x] **AC-17 (Ändern):** GIVEN eine Person WHEN `PATCH` derselben Adresse `{"arten": {"<Nummer>": true}}` oder `{"ohne_art": true}` schickt THEN kommt 200 mit der vollständigen Wahl danach; ein Eingabefehler (Nummer fremd oder unbekannt, Wert kein Wahrheitswert, unbekanntes Feld) liefert 400 bzw. 404 mit `fehler` und `meldung` in der Sprache der Person und speichert nichts. Test: `tests/test_dienst.py`.
- [x] **AC-18 (Angaben vorhanden):** GIVEN die Werkzeugliste in Deutsch und in Englisch WHEN sie geladen wird THEN trägt „Meine Einstellungen“ (`meine_einstellungen` bzw. `my_settings`) die Angaben `kalender_zeigen` und `kalender_ausblenden` bzw. `calendar_show` und `calendar_hide` als Listen von Texten, beschrieben in der Sprache der Verbindung; die Zahl der Werkzeuge bleibt 25 und `konnektor.VERSION` bleibt „1“. Test: `tests/test_konnektor.py`.
- [x] **AC-19 (Anzeige):** GIVEN die Verbindung von Ida ohne eigene Wahl WHEN „Meine Einstellungen“ ohne Angaben aufgerufen wird THEN enthält die Antwort die Zeilen „Im Kalender-Abo erscheinen aus diesem Event: Programm, Essen“ und „Im Kalender-Abo erscheinen nicht: Einkauf, Aufgabe, Einträge ohne Art“; englisch „In the calendar subscription from this event: …“ und „Not in the calendar subscription: …“ mit „Entries without a type“. Sind alle Arten gewählt und „ohne Art“ gewählt, steht bei „erscheinen nicht“ das Wort „keine“ bzw. „none“. Test: `tests/test_konnektor.py`.
- [x] **AC-20 (Ändern über Bezeichnungen):** GIVEN die Verbindung von Ida WHEN sie `kalender_zeigen: ["einkauf", "OHNE ART"]` und `kalender_ausblenden: ["Programm"]` schickt (Groß- und Kleinschreibung egal) THEN erscheinen im Abo Einkauf und Einträge ohne Art, Programm nicht; die Antwort nennt den neuen Stand; mit den englischen Namen und dem Wort „no type“ geht dasselbe; ohne diese Angaben bleibt das Verhalten von „Meine Einstellungen“ unverändert (Name, Sprache, Erinnerungen, Adressen). Test: `tests/test_konnektor.py`.
- [x] **AC-21 (Fehler ändern nichts):** GIVEN ein Aufruf mit einer unbekannten Bezeichnung (`art_unbekannt`) oder mit derselben Bezeichnung in beiden Listen (`eingabe`) und zugleich einem neuen Namen WHEN er ausgeführt wird THEN antwortet er mit dem Fehlertext der Verbindungssprache (`isError`), und weder die Wahl noch der Name haben sich geändert. Test: `tests/test_konnektor.py`.
- [x] **AC-22 (Liste zeigt die Vorgabe, Texte wörtlich):** GIVEN Ida öffnet „Kalender abonnieren“ ohne eigene Wahl THEN steht oben der Hinweis „Der Kalender hält sich von selbst aktuell; je nach Kalender-App dauert es ein paar Stunden, bis eine Änderung ankommt.“, darunter die Überschrift „Aus diesem Event in meinem Kalender“, dann je Art eine Zeile mit Emoji und Bezeichnung in der Reihenfolge des Events (Programm und Essen mit Haken, Einkauf und Aufgabe ohne), dann die Zeile „Einträge ohne Art“ ohne Haken, dann der Hinweis „Die Wahl gilt nur für dich. Deine Adresse bleibt gleich; die Kalender-App übernimmt die Änderung beim nächsten Abgleich. Aus „Möglichst bald“ erscheinen nur Einträge mit Frist.“, dann das Adressfeld. Test: `tests/test_oberflaeche.py` (ersetzt die Erwartung des Hinweises in `test_kalender_abonnieren_adresse_kopieren`).
- [x] **AC-23 (Liste steht immer da):** GIVEN die geöffnete Seite WHEN Ida zwischen „Dieses Event“ und „Alle meine Events“ sowie zwischen „Alles“ und „Nur meins“ wechselt THEN bleiben Überschrift, alle Zeilen und deren Haken unverändert stehen; bei „Alle meine Events“ lautet der Hinweis oben wörtlich „Zeigt alle Events, bei denen du dabei bist; neue kommen von selbst dazu. Welche Arten erscheinen, wählst du in jedem Event selbst.“, bei „Dieses Event“ wieder der erste Satz. Test: `tests/test_oberflaeche.py`.
- [x] **AC-24 (Sofort wirksam, Adresse bleibt):** GIVEN die geöffnete Seite mit der Adresse A im Feld WHEN Ida den Haken „Einkauf“ setzt THEN gibt es keinen Speichern-Knopf, die Seite schickt genau einen `PATCH`, der Abruf von A (HTTP, außerhalb der Seite) enthält den Einkauf-Eintrag, und das Adressfeld zeigt weiter A. Test: `tests/test_oberflaeche.py`.
- [x] **AC-25 (Zurücknehmen):** GIVEN Ida hat Einkauf gesetzt WHEN sie den Haken wieder entfernt THEN ist der Abruf von A Byte für Byte derselbe Text wie vor dem Setzen, und es ist keine Zeile in `kalender_wahl` übrig. Test: `tests/test_oberflaeche.py`.
- [x] **AC-26 (Fehler: alter Zustand):** GIVEN der `PATCH` schlägt fehl (im Test per Browser-Routing mit Fehlerantwort) WHEN Ida einen Haken umstellt THEN springt der Haken auf den alten Zustand zurück und die gespeicherte Wahl ist unverändert. Test: `tests/test_oberflaeche.py`.
- [x] **AC-27 (Wahl bleibt, jede Person ihre eigene):** GIVEN Ida hat Einkauf gesetzt und „Einträge ohne Art“ gesetzt WHEN die Seite geschlossen und neu geöffnet (auch nach Neuladen der App) wird THEN stehen die Haken wie gespeichert; Karl sieht auf seinem Gerät seine eigene Vorgabe. Test: `tests/test_oberflaeche.py`.
- [x] **AC-28 (Laden scheitert):** GIVEN der Abruf der Wahl schlägt fehl WHEN die Seite öffnet THEN erscheinen weder die Überschrift noch Zeilen noch der Hinweis unter der Liste, das Adressfeld und die Auswahlreihen arbeiten wie bisher und es gibt keinen Skriptfehler. Test: `tests/test_oberflaeche.py`.
- [x] **AC-29 (Zugänglich, ohne `style=`):** GIVEN die Seite WHEN sie auf Handybreite und Desktop in hellem und dunklem Aussehen geprüft wird THEN hat jeder Haken einen zugänglichen Namen (Bezeichnung der Art bzw. „Einträge ohne Art“, über sein `<label>`), axe meldet im hellen und im dunklen Aussehen keinen Kontrastverstoß (vorhandenes Muster `axe(seite, "color-contrast")`), die Seite rollt nicht seitlich (`kein_seitliches_rollen`), und im erzeugten HTML steht kein `style="…"`. Test: `tests/test_oberflaeche.py`, `tests/test_auslieferung.py`.
- [x] **AC-30 (Arten-Verwaltung):** GIVEN die Verwaltungsseite „Arten“ WHEN sie geöffnet wird THEN heißt der Schalter je Art „Im Kalender zeigen (Vorgabe für alle)“ (englisch „Show in calendar (default for everyone)“); das Umstellen dieses Schalters wirkt weiter wie bisher als Vorgabe des Events. Test: `tests/test_oberflaeche.py`.
- [x] **AC-31 (Textkatalog):** GIVEN beide Kataloge WHEN sie verglichen werden THEN haben `texte_de.py` und `texte_en.py` genau dieselben Schlüssel; die neuen und geänderten Schlüssel haben den Wortlaut der Tabellen oben; `app.kalender.hinweis.ohne` ist in beiden entfernt; die feste Schlüsselliste in `tests/test_auslieferung.py` ist nachgezogen; kein neuer sichtbarer Text steht im Code; Deutsch mit korrekten Umlauten. Test: `tests/test_auslieferung.py`, `tests/test_konnektor.py` (jedes Werkzeug und jede Angabe in beiden Sprachen beschrieben).
- [x] **AC-32 (Bestehende Tests bleiben grün):** GIVEN die ganze Testreihe WHEN sie nach dem Bau läuft THEN sind alle bisherigen Tests grün; geändert werden nur die Erwartungen, die den alten Hinweistext der Seite betreffen (`.hint` jetzt mit zwei Hinweisen auf der Seite, daher gezielte Auswahl). Test: gesamte Reihe, `tests/`.
- [x] **AC-33 (Keine Wirkung auf Erinnerungen und Plan):** GIVEN eine Wahl der Person WHEN Plan, Erinnerungen und Verlauf gelesen werden THEN sind sie unverändert (`stand`, `eintraege`, `zuletzt`, Erinnerungs-Schalter); die Wahl taucht im Plan (`GET /api/e/<s>`) nicht auf. Test: `tests/test_dienst.py`.
- [x] **AC-34 (Ein Event ohne Arten):** GIVEN ein Event, in dem alle Arten gelöscht sind WHEN `kalender_wahl` gelesen und die Seite geöffnet wird THEN ist die Liste der Arten leer, die Zeile „Einträge ohne Art“ steht trotzdem da und lässt sich setzen, und das Abo enthält dann genau die Einträge ohne Art (bei gesetzter Wahl). Test: `tests/test_speicher.py`, `tests/test_oberflaeche.py`.
- [x] **AC-35 (Sprache der Person):** GIVEN Karl hat Englisch als Sprache WHEN er die Seite öffnet THEN stehen alle Texte der Seite auf Englisch nach der Tabelle oben; in seinem Abo gilt dieselbe Wahl-Regel wie bei Ida, die Texte des Kalenders bleiben in seiner Sprache. Test: `tests/test_oberflaeche.py`, `tests/test_kalender.py`.
- [x] **AC-36 (Gleichzeitige Änderungen):** GIVEN Ida und Karl ändern fast gleichzeitig ihre Wahl WHEN beide `PATCH` ankommen THEN ändert jeder nur seine eigenen Zeilen und keine Änderung geht verloren. Test: `tests/test_dienst.py`.
- [x] **AC-37 (Abo-Adressen unverändert):** GIVEN das Abo einer Person WHEN die Wahl wiederholt geändert und zurückgenommen wird THEN liefern `adressen()` und `GET …/adressen` jedes Mal dieselben Schlüssel und Adressen. Test: `tests/test_speicher.py`, `tests/test_dienst.py`.
- [x] **AC-38 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/produkt.md` (Abschnitt „Kalender“, Arten) und `docs/umsetzung.md` (Kalender-Abo, Konnektor „Meine Einstellungen“, Schnittstellen-Tabelle, Datenmodell) gelesen werden THEN beschreiben sie die Wahl je Person, die Speicherung nur der Abweichungen, die gleichbleibende Adresse, die neue Adresse `…/personen/<nr>/kalender`, die zwei Angaben des Konnektors, Schema-Stufe 6 und die Bedeutung von „Vorgabe für alle“. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Dialog

### Runde 1
**Adversary:** Beweise selbst beschafft, da kein Developer bereitsteht. Ganze Reihe: `.venv/bin/python -m pytest -q -p no:cacheprovider tests` ergab 342 bestanden, 1 fehlgeschlagen (`test_unterpunkte_und_haken_in_der_leseansicht`, Ausgabe in docs/artifacts/kalender-arten-je-person/adversary-testlauf.txt). Der Test betrifft Unterpunkte, nicht die Kalender-Wahl, und prüft den Dienststand unmittelbar nach dem Haken ohne zu warten; er lief, während ich zusätzlich Browser-Skripte startete. Allein dreimal wiederholt: 3 von 3 grün; die ganze Datei tests/test_oberflaeche.py danach ohne Parallellast (Ausgabe adversary-testlauf-oberflaeche.txt). Wertung: Last-Flake, nicht verursacht von #22, aber der Test ist anfällig (F004).
Schema und Speicherung: Code reference: paula/speicher.py:107 (Tabelle `kalender_wahl`, beide Fremdschlüssel mit CASCADE, Spalte `kalender_ohne_art` Vorgabe 0). Eigene Gegenprobe mit erfundenen Daten (Wegwerf-Skript): Zeilen für Ida und Karl 4, nach Person-Entfernen 2, nach Event-Löschen 0, `user_version` 6 (AC-01, AC-06). Code reference: paula/speicher.py:518 (Lesen: eigene Zeile, sonst Vorgabe), paula/speicher.py:528 (Setzen: Zeile nur bei Abweichung, Wert gleich Vorgabe löscht sie; `_Schreiben(self, None)` zählt den Stand nicht, Zeile 183). Gegenprobe über HTTP: 40 parallele PATCH von Ida und Karl, alle 200, Stand des Events unverändert (AC-03, AC-04, AC-08, AC-36).
Regression AC-10: Ich habe das Beispiel-Event mit dem Stand 03d6670 (per `git archive`) und mit dem aktuellen Stand das Abo für Ida und Karl, je alles und nur meins, sowie für alle Events erzeugt; die Prüfsummen und Zahl der VEVENT sind in allen sechs Fällen gleich (Ausgabe scratchpad ics-base.txt gegen ics-neu.txt, kein Unterschied). Das ist unabhängig vom festgeschriebenen Vergleichstext in tests/kalender_vergleich.json. Code reference: paula/kalender.py:79 (Filter nach der Wahl; Eintrag ohne Art folgt `ohne_art`, Emoji ohne Art ohne Fehler Zeile 105).
HTTP: Code reference: paula/dienst.py:368 (GET und PATCH auf `/personen/{id}/kalender`, Sprache der Person, Zeile 531 f. Routen). Gegenprobe: unbekannte Person 404; Body Liste, kaputtes JSON, leerer Body, `arten` als Liste, `ohne_art` als "ja"/1/null, Wert null: alle 400 mit `fehler` und `meldung`; fremder oder riesiger Schlüssel (400 Ziffern) 404; Mischung aus gültig und ungültig speichert nichts (0 Zeilen). ETag: derselbe Schlüssel, 304 ohne Änderung (AC-15, AC-16, AC-17).
Konnektor: Code reference: paula/konnektor.py:576 (`_kalender_daten`: Prüfung vor jeder Änderung, Wort für „ohne Art“ aus beiden Sprachen, echte Art gleichen Namens hat Vorrang, gleiche Bezeichnung in beiden Listen ist `eingabe`) und paula/konnektor.py:610 (`_einstellungen`: erst prüfen, dann ändern, Anzeige danach). Die Tests in tests/test_konnektor.py (Zeilen 748 bis 860) prüfen Anzeige, Änderung über Bezeichnungen in beiden Sprachen, Vorrang und Fehler ohne Änderung des Namens (AC-18 bis AC-21).
Texte: Code reference: paula/texte_de.py:154 (Hinweis, Liste, Wahl-Hinweis wörtlich wie Spec; `hinweis.ohne` entfernt; Konnektor-Zeilen 474) und Code reference: paula/texte_en.py:154 (gleiche Schlüssel, englisch; Zeile 474). Die Tests in tests/test_auslieferung.py vergleichen die Schlüsselmengen (AC-31).
Oberfläche: Screenshot der Seite (390x844, hell, echte App, Beispiel-Event): docs/artifacts/kalender-arten-je-person/adversary-screenshot.png zeigt oben den Hinweis, die Überschrift „Aus diesem Event in meinem Kalender“, Programm und Essen mit Haken, Einkauf und Aufgabe ohne, „Einträge ohne Art“ ohne Haken, den zweiten Hinweis wörtlich wie AC-22 und darunter das Adressfeld; kein Skriptfehler, kein seitliches Rollen (AC-22, AC-28 bis AC-30, AC-34). Code reference: paula/web/app.js:819 (Seite baut Hinweis, Liste und Adressfeld; Liste und Hinweis verborgen bis zum Laden) und paula/web/app.js:837 (`kalenderWahl`: ein PATCH je Haken, kein Speichern-Knopf; bei Ladefehler `return` vor dem Einblenden; Fehler setzt auf `stand` zurück).
Offen aus Runde 1: (a) Wie verhält sich `kalender_wahl_setzen` bei Schlüsseln mit mehr als 4300 Ziffern? (b) Zwei Haken kurz nacheinander: Was zeigt die Seite, wenn die Antworten in anderer Reihenfolge ankommen? (c) Doku AC-38.
**Implementierer:** (kein Developer erreichbar; keine Antwort)

### Runde 2
**Adversary:** (a) Gegenprobe über den laufenden Dienst: PATCH mit `{"arten": {"<5000 mal 9>": true}}` liefert HTTP 500 („Server got itself in trouble“) und ein Traceback `ValueError: Exceeds the limit (4300 digits) for integer string conversion`. Ursache Code reference: paula/speicher.py:545: `.isdigit()` lässt die Ziffernfolge zu, `int(nummer)` wirft. Die Spec (AC-07, AC-17) verlangt `Fehler("eingabe")` bzw. 400/404. Es geht nichts verloren (Fehler tritt vor der Transaktion auf), aber das Kriterium ist wörtlich verletzt: F001. Kurze Ziffernfolgen (400 Stellen) kommen richtig als 404, Schlüssel mit Leerzeichen als 400; „01“ wird als Nummer 1 angenommen (großzügig, kein Schaden, F005).
(b) Gegenprobe im echten Browser (Chromium, Wegwerf-Skript, erfundene Daten): Antwort auf den ersten PATCH wurde per Routing um 1 s verzögert, der zweite ging sofort durch. Haken Einkauf, dann Haken Aufgabe angetippt. Ergebnis nach 2,5 s: Seite zeigt Aufgabe ohne Haken, der Dienst hat Aufgabe eingeschaltet. Die Anzeige bleibt falsch, bis die Seite neu geöffnet wird. Ursache Code reference: paula/web/app.js:849: jede Antwort setzt `stand = neu` und danach alle Haken auf `stand`; die spätere (veraltete) Antwort überschreibt die neuere. Bei Antworten in Reihenfolge ist der Fehler nur ein kurzes Zurückspringen. Das ist der Befund (1) des Developers: Ja, Defekt, mittlere Schwere: F002. Er verletzt kein Kriterium wörtlich (AC-24 verlangt einen PATCH je Haken, AC-26 den Rücksprung bei Fehler), aber die Seite lügt über den gespeicherten Stand.
(c) Doku AC-38: docs/produkt.md:70 und docs/umsetzung.md:79 und 111 bis 120 sowie die Tabellenzeile 201 nennen Wahl je Person, nur Abweichungen, gleichbleibende Adresse, Adresse `…/personen/<nr>/kalender`, die zwei Angaben des Konnektors, Stufe 6 und „Vorgabe für alle“: bestätigt.
Befund (2) des Developers (Liste und Hinweis erscheinen erst nach dem Laden, das Adressfeld rückt nach unten): Code reference: paula/web/app.js:851 blendet beide mit `hidden = false` ein. Kein Defekt gegen die Spec: AC-28 verlangt ausdrücklich, dass bei Ladefehler weder Überschrift noch Zeilen noch Hinweis erscheinen; Einblenden erst nach dem Laden ist dafür der gewählte Weg. Es bleibt ein kleiner Schönheitsmangel (Sprung des Adressfelds um etwa 270 px, bei lokalem Dienst kaum sichtbar, bei langsamem Netz Fehlklick auf „Adresse kopieren“ möglich): F003, LOW, Verbesserung statt Defekt.
Weitere Randfälle ohne Befund: Art gelöscht, während Ida dafür eine Wahl hat: Zeile verschwindet, Abo bleibt gültig (200); Event ohne Arten, Einträge ohne Art: bei `ohne_art` erscheinen alle vier (14 auf 18 Einträge im Abo); Person desselben Events fremder Nummer: 404; Abo-Schlüssel ändert sich nicht (AC-15, AC-37).
**Implementierer:** (kein Developer erreichbar; keine Antwort)

### Runde 3
**Adversary:** Nur die Behebung von F001 und F002 (Commit 1d6723a) und Regressionen geprüft; Code gelesen (`git diff 4d243bc~2 4d243bc -- paula`: nur speicher.py und app.js geändert, sechs und siebzehn Zeilen).
F001: Gegenprobe gegen den laufenden Dienst (erfundene Daten, Wegwerf-Skript außerhalb des Repos). Code reference: paula/speicher.py:546 (`int(nummer)` in `try`, bei ValueError wird die Art zu `None`, das nicht in der Vorgabe steht: `Fehler("unbekannt")`, vor der Transaktion). PATCH mit Schlüssel aus 5000 Ziffern: 404 `unbekannt` mit `meldung` (vorher 500); dasselbe mit ungültigem Wert dazu: 400 `eingabe`; gültiger Schlüssel „1“ plus 5000 Ziffern: 404 und nichts gespeichert. Leer, „1.0“, „ 1“, „+1“, „-1“, arabisch-indische Ziffer, „²“: je 400 `eingabe`. Nach allen Aufrufen ist die Wahl von Ida unverändert. Nie 500. AC-07 und AC-17 damit bewiesen.
F002: Echter Browser (Chromium), Antworten per Routing verzögert (Skript race2.py im Scratchpad). Code reference: paula/web/app.js:849 (Kette der PATCHs, Zähler `ausstehend`) und paula/web/app.js:854 (jede Anfrage erst nach der vorigen; Haken werden erst nach der letzten ausstehenden auf den gespeicherten Stand gesetzt). Ergebnisse, Anzeige gegen Dienststand: erste Antwort 1,5 s verzögert, zwei Haken: gleich; erste und zweite verzögert, drei Haken: gleich; Fehler (500) bei der mittleren von drei Anfragen: nur dieser Haken (Aufgabe) springt zurück, die anderen zwei bleiben gesetzt und sind gespeichert; Fehler mitten in der Kette plus verzögerte erste Antwort: gleich; Fehler bei der ersten von zwei: nur Einkauf zurück, Aufgabe bleibt gesetzt. In allen fünf Läufen stimmen Haken und gespeicherte Wahl überein.
Regression: Das Ausblenden der Liste bis zum Laden (Code reference: paula/web/app.js:859, AC-28) und der Rücksprung bei Fehler (AC-26) sind unverändert wirksam. Die Kalender-Tests (`-k kalender`, alle Dateien): 61 bestanden, 0 fehlgeschlagen (docs/artifacts/kalender-arten-je-person/adversary-testlauf-2.txt); die ganze Reihe lief nach dem Fix mit 347 bestanden (test-run-output.txt). Neue Defekte: keine.
**Implementierer:** (kein Developer erreichbar; keine Antwort)

## Findings

Finding:
  ID: F001
  Severity: MEDIUM
  Category: spec_violation
  Code reference: paula/speicher.py:546
  Status: BEHOBEN in Commit 1d6723a (Runde 3): `ValueError` wird gefangen, der Schlüssel ergibt `Fehler("unbekannt")`; 5000 Ziffern liefern 404, alle weiteren Formen 400, nie 500, nichts geändert.
  Description: `int(nummer)` für einen Schlüssel aus mehr als 4300 Ziffern warf ValueError; der Dienst antwortete 500 statt 400/404.
  Spec requirement: AC-07 und AC-17: Schlüssel, der keine ganze Zahl ist, ergibt `Fehler("eingabe")`, Antwort 400/404 mit `fehler` und `meldung`.
  Conflict: Nachstellen: PATCH `/api/e/<s>/personen/<nr>/kalender` mit Body `{"arten": {"999…(5000 Ziffern)": true}}` gibt 500 und Traceback.
  Remediation: Länge der Ziffernfolge begrenzen (z. B. höchstens 18 Ziffern, sonst `Fehler("unbekannt")`) oder `ValueError` fangen; Test dazu.

Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: paula/web/app.js:854
  Status: BEHOBEN in Commit 1d6723a (Runde 3): PATCHs laufen als Kette, Haken werden erst nach der letzten ausstehenden Antwort gesetzt, ein Fehler nimmt nur seinen Haken zurück; fünf Läufe im Browser mit verzögerten Antworten, Anzeige und Dienst stimmen überein.
  Description: Zwei Haken kurz nacheinander: Jede Antwort setzt `stand` und alle Haken auf den Stand dieser Antwort. Bei Antworten in umgekehrter Reihenfolge bleibt ein Haken dauerhaft falsch angezeigt (nachgestellt mit verzögerter Antwort: Seite zeigt Aufgabe ohne Haken, Dienst hat sie eingeschaltet).
  Spec requirement: AC-24 und AC-26: Die Seite zeigt den gespeicherten Stand; ein Fehler setzt auf den alten Zustand zurück.
  Conflict: Bei in Reihenfolge eintreffenden Antworten springt der zweite Haken kurz zurück (Befund 1 des Developers); bei vertauschter Reihenfolge bleibt die Anzeige falsch.
  Remediation: PATCHs nacheinander abarbeiten (Kette von Zusagen) oder die Haken nur dann auf `stand` setzen, wenn keine Anfrage mehr aussteht; Test mit verzögerter Antwort.

Finding:
  ID: F003
  Severity: LOW
  Category: anti_pattern
  Code reference: paula/web/app.js:859
  Description: Liste und Hinweis werden erst nach dem Laden eingeblendet, das Adressfeld rückt nach unten (Befund 2 des Developers). Kein Verstoß gegen AC-28, aber ein Fehlklick auf „Adresse kopieren“ ist bei langsamem Netz möglich.
  Spec requirement: AC-28 (nichts anzeigen, wenn das Laden scheitert).
  Conflict: Nur Verbesserungswunsch; die Spec verlangt das Verbergen bis zum Laden.
  Remediation: Platz für die Liste reservieren (Mindesthöhe über eine CSS-Klasse) oder das Adressfeld unter die Liste legen und erst mit ihr einblenden; kein Muss.

Finding:
  ID: F004
  Severity: LOW
  Category: anti_pattern
  Code reference: paula/web/app.js:108
  Description: `test_unterpunkte_und_haken_in_der_leseansicht` (tests/test_oberflaeche.py:279, nicht Teil von #22) prüft den Dienststand unmittelbar nach dem Haken und scheiterte einmal in der ganzen Reihe unter Last (Gegenprobe: 3 von 3 allein grün). Der Speichervorgang nach dem Haken (PATCH in Zeile 108) ist asynchron, der Test wartet nicht darauf.
  Spec requirement: AC-32: Die ganze Testreihe ist grün.
  Conflict: Die Reihe war bei diesem Lauf nicht vollständig grün; Ursache vorbestehend und unabhängig von #22.
  Remediation: Im Test `warte_bis(...)` statt direktem `assert` verwenden.

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: paula/speicher.py:543
  Description: Schlüssel mit führenden Nullen („01“) werden als Art 1 angenommen, zwei Schreibweisen derselben Art im selben Aufruf überschreiben sich still.
  Spec requirement: AC-07: Schlüssel, der keine ganze Zahl ist, ist ein Eingabefehler.
  Conflict: „01“ ist eine ganze Zahl in Dezimalschreibweise; kein Verstoß, nur Großzügigkeit.
  Remediation: Keine nötig.

## Bestätigungen

Confirmation:
  AC: AC-01
  Code reference: paula/speicher.py:107
  Evidence: Stufe 6 mit Tabelle und Spalte; `user_version` 6 in der Gegenprobe; Test mit alter Datei in tests/test_speicher.py.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: paula/kalender.py:79
  Evidence: Eigene Gegenprobe gegen den Stand 03d6670: alle Abo-Texte des Beispiel-Events ohne Wahl gleich (Prüfsummen gleich).
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: paula/dienst.py:368
  Evidence: GET/PATCH, 404 für unbekannte Person, Fehler mit `fehler` und `meldung`; Gegenprobe über HTTP.
  Status: CONFIRMED

Confirmation:
  AC: AC-19
  Code reference: paula/konnektor.py:610
  Evidence: Anzeige „erscheinen aus diesem Event“ und „erscheinen nicht“, „keine“ bei leerer Liste; Tests tests/test_konnektor.py:748.
  Status: CONFIRMED

Confirmation:
  AC: AC-31
  Code reference: paula/texte_de.py:154
  Code reference: paula/texte_en.py:154
  Evidence: Kataloge gleiche Schlüssel, Wortlaut wie Spec, `hinweis.ohne` entfernt; Tests in tests/test_auslieferung.py grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-22
  Code reference: paula/web/app.js:819
  Evidence: Screenshot adversary-screenshot.png zeigt die Seite wortgleich zur Spec.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Eigene Prüfung der neuen Schreibstellen: `kalender_wahl.zeigen` schreibt nur `kalender_wahl_setzen` (speicher.py:557), und nur wenn der Wert von der Vorgabe abweicht; Test für genau diesen Weg: `tests/test_speicher.py` (Abweichung setzen und Zurücknehmen). `personen.kalender_ohne_art` schreibt nur speicher.py:560, wenn `ohne_art` mitgegeben ist; Test für diesen Weg: tests/test_speicher.py und tests/test_konnektor.py (`kalender_zeigen: ["OHNE ART"]`).

## Verdict
**VERIFIED**
Offene Punkte: 0 / 38 (F001 und F002 behoben und bewiesen)

## Geprüfte Dateien

- sha256:bb86f157a37cdf175dd4ee53504118a07b42adc4d51c81910a5980e7f8ef4ae9  paula/dienst.py
- sha256:7c272ba1468cc3ae922a3996e2f2ad0e96a98189fb4645a4e4398f5b8d87e996  paula/kalender.py
- sha256:b6112dbcf5d9ec4751e359220344caf50d1bee99f349e07d0e206ef8dafaa2a2  paula/konnektor.py
- sha256:e25df20a87ee7628649e7d085588cbf1cc938f390d87ef61d4ba246b5c5610e8  paula/speicher.py
- sha256:4fd66e1a7dc531579e8975cb0f0388eb48c3a7ddbb4d1ffdd656ee3e126d851e  paula/texte_de.py
- sha256:84b313bda865302a4e7d3c130c472f215fa8878e2808f55764db055e4948afb8  paula/texte_en.py
- sha256:7201c3074d262a7e87cfe88e7b54396b77d7ca0ae5c8b01c0bbeaa4427d203b3  paula/web/app.js

## Prüfbasis

- base: 03d6670700405865304f9332621f8f700ec5a618
- blob:493f036a3eb8b0d41d8733173aa8ee721306f81c  paula/dienst.py
- blob:51f264424cc41a76da913c8002f66f5182d0e0bd  paula/kalender.py
- blob:9ba598528b422f38b0343a4aba62de57a7b60800  paula/konnektor.py
- blob:fc8cf3f3f3064277a7bd3cdef2336d60dce12be8  paula/speicher.py
- blob:1289409ac5f83bdcc269b150415c807dfac937fd  paula/texte_de.py
- blob:87b7f49955dd364f23f67586f1f8f4118fa3788a  paula/texte_en.py
- blob:5dfb301405e9488e813a251bfba43e1b93b34d63  paula/web/app.js
- fp:b41ded9c251a3a17e4ed76906250eb96bf72b3cdb260af740286cfd8635f9d05  paula/dienst.py
- fp:7815ab5ea4f9c7e321f9e577880fb1e4ddc7a0bc0e1246fbc4fb832ffd8869ca  paula/kalender.py
- fp:f262dc98f94be9d3784541d948a31c9306da085d8cdc31ce7ebbc298faf2ef22  paula/konnektor.py
- fp:880821175fe0be3fe9641bb9a82898da9ff48ee4ed2b78bba313bb25b5a8c5bd  paula/speicher.py
- fp:68dbe8fb3257671ac10b213d8b9bb377c2fa175e6d0907451db3274774589638  paula/texte_de.py
- fp:4988867cf8eaf8cc0988a95556eff939c0ea4d7de77e218d42d9bbe9e115e99e  paula/texte_en.py
- fp:847fa999cfb27168097e75c7cbfcc909c98f869fdb8c609c71a3e098bdec883c  paula/web/app.js

## Geprüfte Dateien

- sha256:bb86f157a37cdf175dd4ee53504118a07b42adc4d51c81910a5980e7f8ef4ae9  paula/dienst.py
- sha256:7c272ba1468cc3ae922a3996e2f2ad0e96a98189fb4645a4e4398f5b8d87e996  paula/kalender.py
- sha256:b6112dbcf5d9ec4751e359220344caf50d1bee99f349e07d0e206ef8dafaa2a2  paula/konnektor.py
- sha256:e25df20a87ee7628649e7d085588cbf1cc938f390d87ef61d4ba246b5c5610e8  paula/speicher.py
- sha256:4fd66e1a7dc531579e8975cb0f0388eb48c3a7ddbb4d1ffdd656ee3e126d851e  paula/texte_de.py
- sha256:84b313bda865302a4e7d3c130c472f215fa8878e2808f55764db055e4948afb8  paula/texte_en.py
- sha256:7201c3074d262a7e87cfe88e7b54396b77d7ca0ae5c8b01c0bbeaa4427d203b3  paula/web/app.js

## Prüfbasis

- base: 03d6670700405865304f9332621f8f700ec5a618
- blob:493f036a3eb8b0d41d8733173aa8ee721306f81c  paula/dienst.py
- blob:51f264424cc41a76da913c8002f66f5182d0e0bd  paula/kalender.py
- blob:9ba598528b422f38b0343a4aba62de57a7b60800  paula/konnektor.py
- blob:fc8cf3f3f3064277a7bd3cdef2336d60dce12be8  paula/speicher.py
- blob:1289409ac5f83bdcc269b150415c807dfac937fd  paula/texte_de.py
- blob:87b7f49955dd364f23f67586f1f8f4118fa3788a  paula/texte_en.py
- blob:5dfb301405e9488e813a251bfba43e1b93b34d63  paula/web/app.js
- fp:b41ded9c251a3a17e4ed76906250eb96bf72b3cdb260af740286cfd8635f9d05  paula/dienst.py
- fp:7815ab5ea4f9c7e321f9e577880fb1e4ddc7a0bc0e1246fbc4fb832ffd8869ca  paula/kalender.py
- fp:f262dc98f94be9d3784541d948a31c9306da085d8cdc31ce7ebbc298faf2ef22  paula/konnektor.py
- fp:880821175fe0be3fe9641bb9a82898da9ff48ee4ed2b78bba313bb25b5a8c5bd  paula/speicher.py
- fp:68dbe8fb3257671ac10b213d8b9bb377c2fa175e6d0907451db3274774589638  paula/texte_de.py
- fp:4988867cf8eaf8cc0988a95556eff939c0ea4d7de77e218d42d9bbe9e115e99e  paula/texte_en.py
- fp:847fa999cfb27168097e75c7cbfcc909c98f869fdb8c609c71a3e098bdec883c  paula/web/app.js
