---
entity_id: kalender-arten-je-person
type: feature
created: 2026-12-06
updated: 2026-12-06
status: draft
workflow: kalender-arten-je-person
version: "1.0"
tags: [kalender, personen, oberflaeche, konnektor]
---

# Kalender-Abo: Arten je Person (Issue #22)

## Approval

- [ ] Approved

## Purpose

Heute legt jedes Event für alle gemeinsam fest, welche Arten von Einträgen im Kalender-Abo erscheinen (Schalter „Im Kalender zeigen“ je Art). Dieses Feature lässt jede Person selbst wählen, welche Arten des Events in ihrem abonnierten Kalender landen. Die Abo-Adresse bleibt gleich, niemand muss neu abonnieren; die Änderung wirkt beim nächsten Abruf der Kalender-App. Vorgabe ist weiter die Einstellung des Events, und wer nichts ändert, bekommt exakt denselben Kalender wie heute.

Der Product Owner hat die Gestaltung am 6.12.2026 freigegeben: Variante A (eine Zeile je Art mit Haken, darunter „Einträge ohne Art“). Verworfen sind B (ohne „Einträge ohne Art“) und C (Knöpfe statt Liste). Wortlaut und Entscheidung stehen als Kommentare „Entwurf“ und „Entwurf freigegeben“ in Issue #22; Bilder und Seite unter `docs/artifacts/kalender-arten-je-person/`.

## Source

- **File:** `paula/speicher.py`, `paula/kalender.py`, `paula/dienst.py`, `paula/konnektor.py`, `paula/web/app.js`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** `SCHEMA` (neue Stufe 6), `Planer.kalender_wahl`, `Planer.kalender_wahl_setzen`, `kalender._eintraege`, Dienst-Handler `kalender_wahl` (GET, PATCH), `konnektor._einstellungen`, in der App `kalender()`

Kontext und festgelegter technischer Ansatz: `docs/context/kalender-arten-je-person.md`.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/speicher.py` (`_Schreiben`, `_nur`, `_wahr`, `_eins`, `Fehler`) | module | Schreib-Transaktion, Eingabeprüfung, Fehlercodes; `geraet_anmelden` ist das Muster für „zählt den Stand des Events nicht weiter“ |
| `paula/kalender.py` | module | Filter der Arten im Abo (`_eintraege`); `erzeugen` bleibt in der Form unverändert |
| `paula/dienst.py` | module | Neue Adresse `…/personen/<nr>/kalender`; `kalender_abo` und `adressen` bleiben unverändert |
| `paula/konnektor.py` | module | „Meine Einstellungen“ (`_einstellungen`), `WERKZEUGE`, `ANGABEN`, `_finden` und `art_unbekannt` für Namen |
| `paula/texte_de.py`, `paula/texte_en.py` | module | Alle neuen und geänderten Texte, beide Kataloge mit denselben Schlüsseln |
| `paula/web/app.js` | module | Seite „Kalender abonnieren“; Muster Seite „Erinnerungen“ (`<label class="sw">`, Änderung sofort per `PATCH`, bei Fehler alter Zustand); strenge CSP, keine `style=`-Angaben |
| SQLite (`PRAGMA user_version`) | Speicher | Schema nur als neue Stufe 6 anhängen |
| `tests/beispiel.py`, Fixtures `fest`, `plan`, `buehne`, `dienst` | Testdaten | Erfundene Beispieldaten (Ida, Karl; Arten Programm, Essen, Einkauf, Aufgabe) |
| `docs/produkt.md`, `docs/umsetzung.md` | Doku | Nachtrag |
| Keine neuen Bibliotheken | – | – |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/speicher.py` | MODIFY | Schema-Stufe 6 (`kalender_wahl`, `personen.kalender_ohne_art`); `kalender_wahl()`, `kalender_wahl_setzen()` (ca. 60 Zeilen) |
| `paula/kalender.py` | MODIFY | `_eintraege` filtert mit der Wahl der Person statt mit `im_kalender` (ca. 12 Zeilen) |
| `paula/dienst.py` | MODIFY | Handler und zwei Routen `GET`/`PATCH …/personen/<nr>/kalender` (ca. 20 Zeilen) |
| `paula/konnektor.py` | MODIFY | Zwei Angaben, Anzeige und Änderung in „Meine Einstellungen“ (ca. 45 Zeilen) |
| `paula/web/app.js` | MODIFY | Seite „Kalender abonnieren“ nach Entwurf A (ca. 35 Zeilen) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Neue und geänderte Schlüssel (je ca. 12 Zeilen) |
| `tests/test_speicher.py`, `tests/test_kalender.py`, `tests/test_dienst.py`, `tests/test_konnektor.py`, `tests/test_oberflaeche.py`, `tests/test_auslieferung.py` | MODIFY | Tests zu den Kriterien unten; in `test_oberflaeche.py` wird `test_kalender_abonnieren_adresse_kopieren` an den neuen Hinweistext angepasst |
| `docs/produkt.md`, `docs/umsetzung.md` | MODIFY | Nachtrag (ca. 20 Zeilen) |
| `paula/web/sw.js`, `paula/regeln.py` | unverändert | – |

Keine neue Datei, kein neues Paket.

### Estimated Changes

- Files: 7 Quelldateien (die zwei Textkataloge als Paar) und 2 Doku-Dateien, dazu 6 Testdateien
- LoC: ca. +190/-10 App-Code (Summe der Angaben oben), ca. +300 Tests
- Mehr als 5 Dateien: als Tech Lead festgelegt und im Kontext-Dokument begründet. Dienst, Seite und Konnektor ergeben nur zusammen ausgeliefert Sinn („beide Türen“), die Kataloge sind ein Paar; ein Teilen in zwei Schritte ließe die Seite oder den Konnektor ohne Wirkung zurück.
- Risiko: mittel (der Filter des Abos ändert sich; Schutz durch AC-10)

### Nicht im Umfang

- Erinnerungen (bleiben je Person, unabhängig von dieser Wahl).
- Reihenfolge der Arten.
- Ein Knopf „Zurück zur Vorgabe“. Wer alle Haken wieder auf die Vorgabe stellt, hat sie damit zurück (AC-04).
- Die Wahl in der Adresse (verworfen: dann müsste jede Person nach einer Änderung neu abonnieren).
- Eine Wahl je Zusatzfeld, je Tag oder je Eintrag; nur Arten und „Einträge ohne Art“.
- `konnektor.VERSION` bleibt „1“ (zwei neue freiwillige Angaben sind abwärtsverträglich); Service Worker und Versionsnamen sind nicht anzufassen (eine geänderte `app.js` erzeugt von selbst eine neue App-Version und damit den Hinweis „Neue Version verfügbar“, gewollt).

## Implementation Details

### Reihenfolge

Speicher (Stufe 6, Wahl lesen und setzen) → Kalender-Filter → Dienst → Texte → Konnektor → App → Doku → ganze Testreihe. Jeder Teil beginnt mit seinen Tests (TDD). Vor der ersten Codeänderung wird der Vergleichstext für AC-10 mit dem unveränderten Stand erzeugt und fest in den Test geschrieben.

### Speicher

- **Stufe 6 (nur anhängen):** Tabelle `kalender_wahl (person_id INTEGER NOT NULL REFERENCES personen(id) ON DELETE CASCADE, art_id INTEGER NOT NULL REFERENCES arten(id) ON DELETE CASCADE, zeigen INTEGER NOT NULL, PRIMARY KEY (person_id, art_id))` und `ALTER TABLE personen ADD COLUMN kalender_ohne_art INTEGER NOT NULL DEFAULT 0`. Bestand bekommt keine Zeilen und 0: Alle Abos bleiben, wie sie sind.
- **Gespeichert wird nur eine Abweichung** von der Vorgabe des Events (`arten.im_kalender`). Eine Zeile in `kalender_wahl` heißt: Diese Person weicht bei dieser Art ab (oder hat ihre Wahl ausdrücklich getroffen); sie gilt, bis die Person sie selbst zurücknimmt. Ändert das Event später seine Vorgabe, folgt eine Person ohne Zeile der neuen Vorgabe, eine Person mit Zeile behält ihre Wahl. Eine neu angelegte Art hat bei niemandem eine Zeile und folgt damit der Vorgabe.
- **`Planer.kalender_wahl(event_id, person_id)`** liefert `{"arten": [{"id", "bezeichnung", "emoji", "zeigen", "vorgabe"}], "ohne_art": bool}`. Die Arten stehen in der Reihenfolge von `arten()` (wie im Event); `vorgabe` ist `im_kalender`, `zeigen` die eigene Zeile, sonst die Vorgabe; `ohne_art` ist die Spalte. Unbekannte Person: `Fehler("unbekannt")`.
- **`Planer.kalender_wahl_setzen(event_id, person_id, daten)`:** `daten` darf nur `arten` (Objekt `{"<Nummer der Art>": true|false}`) und `ohne_art` (Wahrheitswert) tragen, beides freiwillig (`_nur`, `_wahr`). Alles wird zuerst geprüft, dann in einer Schreib-Transaktion gesetzt (alles oder nichts). Je Art: Ist der Wert gleich der aktuellen Vorgabe, wird die Zeile gelöscht; sonst eingefügt oder ersetzt. `ohne_art` wird als 0 oder 1 gespeichert (Vorgabe ist 0). Eine Nummer, die keine ganze Zahl ist: `Fehler("eingabe")`; eine Nummer, die nicht zu einer Art dieses Events gehört (auch die eines anderen Events): `Fehler("unbekannt")`; ein Wert, der kein Wahrheitswert ist: `Fehler("eingabe")`. Rückgabe ist `kalender_wahl(…)` nach der Änderung. Die Transaktion ist `_Schreiben(self, None)`: **der Stand des Events zählt nicht weiter** (die Wahl ist persönlich, wie bei `geraet_anmelden`).

### Kalender

`kalender._eintraege` holt einmal `wahl = planer.kalender_wahl(event_id, person_id)` und rechnet daraus die Nummern der Arten mit `zeigen`. Ein Eintrag erscheint, wenn seine Art in dieser Menge liegt, oder wenn er keine Art hat und `wahl["ohne_art"]` gilt. `nur_meins` bleibt eine zusätzliche Bedingung (zuständig oder „alle“). Im Abo für alle Events ruft `erzeugen` `_eintraege` je (Event, Person) auf und damit gilt je Event die Wahl der Person dort. Achtung beim Ändern: Der Titel nutzt `art["emoji"]`; für einen Eintrag ohne Art (`art` ist `None`) gilt nur das eigene Emoji des Eintrags (sonst keines). Alles andere an `erzeugen` bleibt: Adressen, Schlüssel, Kopfzeilen, Beschreibung.

### Dienst

`GET /api/e/<s>/personen/<nr>/kalender` liefert die Wahl der Person (Form wie oben). `PATCH` derselben Adresse nimmt `{"arten": {...}, "ohne_art": …}`, antwortet mit der vollständigen Wahl danach und ändert nichts am Stand. Wie bei `…/adressen` braucht der Aufruf keinen Kopf `X-Paula-Person`; eine Person, die nicht zum Event des Schlüssels gehört, bekommt 404 (`_event` und `person_lesen`), Eingabefehler 400 mit Text in der Sprache der Person. Die Adressen in `GET …/adressen` bleiben unverändert.

### Konnektor

- **Neue Angaben** (nur am Werkzeug „Meine Einstellungen“, intern `einstellungen`; Form je Liste von Texten wie `_NAMEN`): intern `kalender_zeigen` und `kalender_ausblenden`; sichtbar Deutsch `kalender_zeigen` und `kalender_ausblenden`, Englisch `calendar_show` und `calendar_hide`. Beim Aufruf gelten wie bei allen Angaben die Namen beider Sprachen.
- **Wirkung:** Die Listen enthalten Bezeichnungen von Arten des gewählten Events (Groß- und Kleinschreibung egal, übersetzt über `_art`/`_finden`, unbekannt: `art_unbekannt`). Das Wort für „ohne Art“ (Katalog `konnektor.kalender.ohne_art`: deutsch „ohne Art“, englisch „no type“; es gelten die Wörter beider Sprachen, eine Art, die wirklich so heißt, hat Vorrang) steht für Einträge ohne Art. Alles in `kalender_zeigen` wird auf „zeigen“ gesetzt, alles in `kalender_ausblenden` auf „nicht zeigen“, über `Planer.kalender_wahl_setzen`. Steht dieselbe Bezeichnung in beiden Listen, ist das `Fehler("eingabe")`. Zuerst wird geprüft (Namen, Widerspruch), danach geändert; bei einem Fehler ändert der Aufruf nichts, auch nicht Name oder Sprache aus demselben Aufruf. Die Angaben `kalender_*` gehen nicht an `person_aendern`.
- **Anzeige:** Die Ausgabe von „Meine Einstellungen“ nennt, welche Arten dieses Events im Abo erscheinen und welche nicht (je als Liste von Bezeichnungen, „Einträge ohne Art“ eingeschlossen; leere Liste als „keine“ bzw. „none“), nach der Änderung im selben Aufruf.

### Texte

Geänderte Schlüssel (Wortlaut nach Entwurf, Issue #22): `app.kalender.hinweis`, `app.kalender.alle.hinweis`, `app.arten.kalender`, `konnektor.werkzeug.einstellungen.text`, `konnektor.aus.einstellungen`. Neue Schlüssel: `app.kalender.liste`, `app.kalender.ohne_art`, `app.kalender.wahl.hinweis`, `konnektor.angabe.kalender_zeigen.name`/`.text`, `konnektor.angabe.kalender_ausblenden.name`/`.text`, `konnektor.kalender.ohne_art`, `konnektor.aus.kalender_ohne_art`, `konnektor.aus.kalender_keine`. Entfallen: `app.kalender.hinweis.ohne` (der Hinweis nennt die Arten nicht mehr) und der Platzhalter `{arten}`.

Wortlaut Deutsch:

| Schlüssel | Text |
|---|---|
| `app.kalender.hinweis` | Der Kalender hält sich von selbst aktuell; je nach Kalender-App dauert es ein paar Stunden, bis eine Änderung ankommt. |
| `app.kalender.liste` | Aus diesem Event in meinem Kalender |
| `app.kalender.ohne_art` | Einträge ohne Art |
| `app.kalender.wahl.hinweis` | Die Wahl gilt nur für dich. Deine Adresse bleibt gleich; die Kalender-App übernimmt die Änderung beim nächsten Abgleich. Aus „Möglichst bald“ erscheinen nur Einträge mit Frist. |
| `app.kalender.alle.hinweis` | Zeigt alle Events, bei denen du dabei bist; neue kommen von selbst dazu. Welche Arten erscheinen, wählst du in jedem Event selbst. |
| `app.arten.kalender` | Im Kalender zeigen (Vorgabe für alle) |
| `konnektor.angabe.kalender_zeigen.name` | kalender_zeigen |
| `konnektor.angabe.kalender_zeigen.text` | Arten (mit ihrer Bezeichnung), deren Einträge in meinem Kalender-Abo dieses Events erscheinen sollen. „ohne Art“ steht für Einträge ohne Art. |
| `konnektor.angabe.kalender_ausblenden.name` | kalender_ausblenden |
| `konnektor.angabe.kalender_ausblenden.text` | Arten (mit ihrer Bezeichnung), deren Einträge in meinem Kalender-Abo dieses Events nicht erscheinen sollen. „ohne Art“ steht für Einträge ohne Art. |
| `konnektor.kalender.ohne_art` | ohne Art |
| `konnektor.aus.kalender_ohne_art` | Einträge ohne Art |
| `konnektor.aus.kalender_keine` | keine |
| `konnektor.werkzeug.einstellungen.text` | Zeigt die eigenen Einstellungen (Name, Sprache, Erinnerungen), welche Arten in meinem Kalender-Abo erscheinen und die Adressen für das Kalender-Abo; ändert, was mitgegeben wird. |
| `konnektor.aus.einstellungen` | wie bisher, nach der Zeile „Erinnerung, wenn eine Frist näherrückt: {frist}“ eingefügt: „Im Kalender-Abo erscheinen aus diesem Event: {zeigt}“ und „Im Kalender-Abo erscheinen nicht: {fehlt}“ |

Wortlaut Englisch (mit den Wörtern aus `docs/umsetzung.md`, „type“ für Art):

| Schlüssel | Text |
|---|---|
| `app.kalender.hinweis` | The calendar keeps itself up to date; depending on your calendar app, a change can take a few hours to show up. |
| `app.kalender.liste` | From this event in my calendar |
| `app.kalender.ohne_art` | Entries without a type |
| `app.kalender.wahl.hinweis` | This choice is only for you. Your address stays the same; your calendar app picks up the change at its next sync. From “As soon as possible” only entries with a deadline appear. |
| `app.kalender.alle.hinweis` | Shows every event you are part of; new ones are added automatically. You choose which types appear in each event yourself. |
| `app.arten.kalender` | Show in calendar (default for everyone) |
| `konnektor.angabe.kalender_zeigen.name` | calendar_show |
| `konnektor.angabe.kalender_zeigen.text` | Types (by name) whose entries should appear in my calendar subscription for this event. “no type” stands for entries without a type. |
| `konnektor.angabe.kalender_ausblenden.name` | calendar_hide |
| `konnektor.angabe.kalender_ausblenden.text` | Types (by name) whose entries should not appear in my calendar subscription for this event. “no type” stands for entries without a type. |
| `konnektor.kalender.ohne_art` | no type |
| `konnektor.aus.kalender_ohne_art` | Entries without a type |
| `konnektor.aus.kalender_keine` | none |
| `konnektor.werkzeug.einstellungen.text` | Shows your own settings (name, language, reminders), which types appear in your calendar subscription and the addresses for the calendar subscription; changes whatever is passed along. |
| `konnektor.aus.einstellungen` | as before, inserted after the line “Reminder when a deadline is getting close: {frist}”: “In the calendar subscription from this event: {zeigt}” and “Not in the calendar subscription: {fehlt}” |

### Web-App

Die Seite „Kalender abonnieren“ hat von oben nach unten: Hinweis `#kalHinweis` (`app.kalender.hinweis`; bei „Alle meine Events“ steht dort `app.kalender.alle.hinweis`, bei „Dieses Event“ wieder der erste Satz), die zwei Auswahlreihen (Dieses Event | Alle meine Events, Alles | Nur meins; unverändert), die Überschrift `app.kalender.liste` im Stil der vorhandenen Abschnittsüberschriften, die Liste, den Hinweis `#kalWahlHinweis` (`app.kalender.wahl.hinweis`), das Adressfeld, „Zurück“. Die Liste hat je Art des Events (Reihenfolge wie `plan.arten`) eine Zeile `<label class="sw">` mit Emoji (falls vorhanden) und Bezeichnung und einem Haken (`<input type="checkbox">`, Attribut `data-kalender-art="<Nummer>"`), darunter eine Zeile „Einträge ohne Art“ (Attribut `data-kalender-ohne`). Die Liste steht immer da, auch bei „Alle meine Events“ und „Nur meins“, und gilt für dieses Event.

Beim Öffnen holt die Seite `GET …/personen/<ich>/kalender` und setzt die Haken aus `zeigen` und `ohne_art`. Jede Änderung eines Hakens schickt sofort `PATCH` mit nur diesem Wert (kein Speichern-Knopf); bei Erfolg setzt die Seite alle Haken aus der Antwort, bei einem Fehler springt der Haken auf den alten Zustand zurück (wie `data-erinnerung`). Scheitert schon das Laden (zum Beispiel ohne Netz), erscheinen Überschrift, Liste und Hinweis darunter nicht; das Adressfeld arbeitet wie bisher. Kein `style="…"`, alle Texte über `te(...)`/`t(...)`.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-38, dort Abnahme von Hand) ist durch einen automatischen Test belegt
- [ ] Der Product Owner die Instanz mit der neuen Version öffnet: Auf „Kalender abonnieren“ steht die Liste der Arten mit Haken, ein Umstellen wirkt sofort, und die bisherige Adresse zeigt beim nächsten Abruf den neuen Inhalt
- [ ] Eine Datenbank aus dem Bestand öffnet sich ohne Verlust (Stufe 6) und liefert dasselbe Abo wie vorher
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Test Plan

### Automated Tests (TDD RED)

Die Tests je Acceptance Criterion stehen bei den Kriterien unten. Übergreifend:

- [ ] Test 1: GIVEN eine Datenbank der Stufe 5 mit Personen, Arten und Einträgen WHEN Paula sie öffnet THEN steht sie auf Stufe 6, keine Angabe geht verloren und jedes Abo ist Byte für Byte wie vorher (`tests/test_speicher.py`, `tests/test_kalender.py`).
- [ ] Test 2: GIVEN Ida und Karl im selben Event WHEN Ida „Einkauf“ einschaltet und „Programm“ ausschaltet THEN enthält Idas Abo Einkauf-Einträge und keine Programm-Einträge, Karls Abo ist unverändert (`tests/test_kalender.py`).
- [ ] Test 3: GIVEN die geöffnete Seite „Kalender abonnieren“ WHEN Ida den Haken „Einkauf“ setzt THEN enthält der Abruf der angezeigten Adresse den Einkauf-Eintrag, und die Adresse im Feld ist dieselbe wie vorher (`tests/test_oberflaeche.py`).
- [ ] Test 4: GIVEN die Verbindung von Ida WHEN Claude „Meine Einstellungen“ mit `kalender_ausblenden: ["Programm"]` aufruft THEN erscheint Programm nicht mehr in Idas Abo und die Antwort nennt es unter „erscheinen nicht“ (`tests/test_konnektor.py`).
- [ ] Test 5: GIVEN beide Textkataloge WHEN sie verglichen werden THEN haben sie dieselben Schlüssel, die neuen stehen in der festen Liste und der entfallene Schlüssel ist weg (`tests/test_auslieferung.py`).

## Acceptance Criteria

Alle Beispiele nutzen erfundene Personen (Ida, Karl) und die Arten des Beispiel-Events (Programm 🎉 und Essen 🍽️ im Kalender, Einkauf 🛒 und Aufgabe 📌 nicht).

### A. Speicher

- **AC-01 (Schema-Stufe 6):** GIVEN eine neue und eine alte Datenbankdatei der Stufe 5 mit Personen und Arten WHEN Paula startet THEN stehen beide auf `user_version` 6 mit Tabelle `kalender_wahl` (Schlüssel `(person_id, art_id)`, beide mit `ON DELETE CASCADE`) und Spalte `personen.kalender_ohne_art` (Vorgabe 0); die alte Datei hat keine Zeilen in `kalender_wahl`, nichts ist verloren, ein zweiter Start ändert nichts. Test: `tests/test_speicher.py` mit alter Datei.
- **AC-02 (Vorgabe ist die Einstellung des Events):** GIVEN eine Person ohne eigene Wahl WHEN `kalender_wahl` gelesen wird THEN liefert es je Art `{id, bezeichnung, emoji, zeigen, vorgabe}` in der Reihenfolge von `arten()`, mit `zeigen == vorgabe == im_kalender` (Programm und Essen wahr, Einkauf und Aufgabe falsch), und `ohne_art` ist falsch; eine unbekannte Person ergibt `Fehler("unbekannt")`. Test: `tests/test_speicher.py`.
- **AC-03 (Abweichung setzen):** GIVEN Ida ohne eigene Wahl WHEN sie über `kalender_wahl_setzen` Einkauf einschaltet und Programm ausschaltet THEN liefert `kalender_wahl` für Einkauf `zeigen` wahr bei `vorgabe` falsch und für Programm `zeigen` falsch bei `vorgabe` wahr; die Tabelle `kalender_wahl` hat genau zwei Zeilen für Ida und keine für Karl; Karls Wahl ist unverändert die Vorgabe. Test: `tests/test_speicher.py`.
- **AC-04 (Zurücknehmen löscht die Abweichung):** GIVEN Idas Abweichungen aus AC-03 WHEN sie Einkauf wieder ausschaltet und Programm wieder einschaltet (Werte gleich der Vorgabe) THEN sind beide Zeilen in `kalender_wahl` gelöscht (Zeilenzahl 0) und `kalender_wahl` liefert wieder die Vorgabe; `ohne_art` wahr setzt die Spalte auf 1, falsch auf 0. Test: `tests/test_speicher.py`.
- **AC-05 (Neue Art und geänderte Vorgabe):** GIVEN Ida hat Einkauf eingeschaltet WHEN danach eine neue Art „Spiele“ angelegt wird THEN folgt sie für Ida und Karl der Vorgabe des Events (`zeigen == im_kalender`, keine Zeile); WHEN das Event die Vorgabe von Essen auf „nicht im Kalender“ ändert THEN folgt Karl (ohne Zeile) mit `zeigen` falsch, und Ida mit eigener Zeile für Einkauf behält Einkauf eingeschaltet. Test: `tests/test_speicher.py`.
- **AC-06 (Aufräumen):** GIVEN Zeilen in `kalender_wahl` für Ida und Karl WHEN eine Art gelöscht, eine Person entfernt oder das Event gelöscht wird THEN verschwinden die zugehörigen Zeilen (keine verwaisten, geprüft mit einer Abfrage auf `kalender_wahl`). Test: `tests/test_speicher.py`.
- **AC-07 (Eingabefehler, alles oder nichts):** GIVEN eine Anfrage an `kalender_wahl_setzen` WHEN sie eine Art eines anderen Events, eine nicht vorhandene Art, einen Schlüssel, der keine ganze Zahl ist, einen Wert, der kein Wahrheitswert ist, ein unbekanntes Feld oder `arten` als Nicht-Objekt nennt THEN wirft sie `Fehler("unbekannt")` bzw. `Fehler("eingabe")`, und auch gültige Teile derselben Anfrage sind nicht gespeichert. Test: `tests/test_speicher.py`.
- **AC-08 (Zählt den Stand nicht):** GIVEN ein Event mit Stand N WHEN eine Wahl gesetzt oder zurückgenommen wird THEN ist `stand_nummer` weiter N (und `GET /api/e/<s>?seit=N` antwortet 304). Test: `tests/test_speicher.py`, `tests/test_dienst.py`.
- **AC-09 (Leere Anfrage):** GIVEN eine Person mit oder ohne Wahl WHEN `kalender_wahl_setzen` mit `{}` aufgerufen wird THEN ändert sich nichts und es kommt die aktuelle Wahl zurück. Test: `tests/test_speicher.py`.

### B. Kalender

- **AC-10 (Regression: Unverändertes bleibt unverändert):** GIVEN das Beispiel-Event bei fester Uhr und niemand hat eine Wahl getroffen WHEN das Abo für Ida und Karl, je „alles“ und „nur meins“, sowie das Abo für alle Events abgerufen wird THEN ist jede der Ausgaben Byte für Byte gleich dem Vergleichstext, der vor der Änderung mit dem unveränderten Stand erzeugt und fest in den Test geschrieben wurde; Einträge ohne Art fehlen weiter. Test: `tests/test_kalender.py`.
- **AC-11 (Filter je Person):** GIVEN Karl schaltet Einkauf ein und Ida schaltet Programm aus WHEN die Abos erzeugt werden THEN enthält Karls Abo die Einkauf-Einträge und alle Programm-Einträge, Idas Abo enthält keinen Programm-Eintrag und keinen Einkauf-Eintrag; zwei Personen desselben Events bekommen so verschiedene Texte. Test: `tests/test_kalender.py`.
- **AC-12 (Einträge ohne Art):** GIVEN ein Eintrag ohne Art WHEN Ida „ohne Art“ einschaltet THEN erscheint er in Idas Abo (Titel nur mit dem eigenen Emoji des Eintrags, falls vorhanden, ohne Fehler bei fehlender Art), in Karls Abo und bei Vorgabe nicht; nach dem Ausschalten verschwindet er wieder. Test: `tests/test_kalender.py`.
- **AC-13 (Nur meins):** GIVEN Idas Wahl aus AC-11 WHEN das Abo „nur meins“ erzeugt wird THEN erscheinen nur Einträge, die Ida gehören oder für alle sind, und davon nur die Arten ihrer Wahl (beide Bedingungen gelten). Test: `tests/test_kalender.py`.
- **AC-14 (Alle meine Events):** GIVEN Ida ist in zwei Events dabei und schaltet nur im ersten Event Einkauf ein WHEN das Abo für alle Events erzeugt wird THEN erscheinen Einkauf-Einträge nur aus dem ersten Event; im zweiten gilt dort ihre Wahl (die Vorgabe). Test: `tests/test_kalender.py`.
- **AC-15 (Adresse bleibt, Inhalt wechselt):** GIVEN das Abo einer Person über den Dienst mit ETag E WHEN sie eine Wahl ändert THEN liefert dieselbe Adresse (Schlüssel unverändert, `GET …/adressen` unverändert) beim nächsten Abruf einen anderen Inhalt mit anderem ETag; ein Abruf mit `If-None-Match: E` bekommt 200 statt 304; ohne weitere Änderung bringt der Abruf mit dem neuen ETag 304. Test: `tests/test_kalender.py` (Abschnitt über HTTP).

### C. Web-Schnittstelle

- **AC-16 (Lesen):** GIVEN eine Person eines Events WHEN `GET /api/e/<s>/personen/<nr>/kalender` aufgerufen wird THEN kommt 200 mit `{"arten": […], "ohne_art": …}` wie `kalender_wahl`; für eine unbekannte Person oder eine Person eines anderen Events kommt 404; der Aufruf ändert nichts. Test: `tests/test_dienst.py`.
- **AC-17 (Ändern):** GIVEN eine Person WHEN `PATCH` derselben Adresse `{"arten": {"<Nummer>": true}}` oder `{"ohne_art": true}` schickt THEN kommt 200 mit der vollständigen Wahl danach; ein Eingabefehler (Nummer fremd oder unbekannt, Wert kein Wahrheitswert, unbekanntes Feld) liefert 400 bzw. 404 mit `fehler` und `meldung` in der Sprache der Person und speichert nichts. Test: `tests/test_dienst.py`.

### D. Konnektor

- **AC-18 (Angaben vorhanden):** GIVEN die Werkzeugliste in Deutsch und in Englisch WHEN sie geladen wird THEN trägt „Meine Einstellungen“ (`meine_einstellungen` bzw. `my_settings`) die Angaben `kalender_zeigen` und `kalender_ausblenden` bzw. `calendar_show` und `calendar_hide` als Listen von Texten, beschrieben in der Sprache der Verbindung; die Zahl der Werkzeuge bleibt 25 und `konnektor.VERSION` bleibt „1“. Test: `tests/test_konnektor.py`.
- **AC-19 (Anzeige):** GIVEN die Verbindung von Ida ohne eigene Wahl WHEN „Meine Einstellungen“ ohne Angaben aufgerufen wird THEN enthält die Antwort die Zeilen „Im Kalender-Abo erscheinen aus diesem Event: Programm, Essen“ und „Im Kalender-Abo erscheinen nicht: Einkauf, Aufgabe, Einträge ohne Art“; englisch „In the calendar subscription from this event: …“ und „Not in the calendar subscription: …“ mit „Entries without a type“. Sind alle Arten gewählt und „ohne Art“ gewählt, steht bei „erscheinen nicht“ das Wort „keine“ bzw. „none“. Test: `tests/test_konnektor.py`.
- **AC-20 (Ändern über Bezeichnungen):** GIVEN die Verbindung von Ida WHEN sie `kalender_zeigen: ["einkauf", "OHNE ART"]` und `kalender_ausblenden: ["Programm"]` schickt (Groß- und Kleinschreibung egal) THEN erscheinen im Abo Einkauf und Einträge ohne Art, Programm nicht; die Antwort nennt den neuen Stand; mit den englischen Namen und dem Wort „no type“ geht dasselbe; ohne diese Angaben bleibt das Verhalten von „Meine Einstellungen“ unverändert (Name, Sprache, Erinnerungen, Adressen). Test: `tests/test_konnektor.py`.
- **AC-21 (Fehler ändern nichts):** GIVEN ein Aufruf mit einer unbekannten Bezeichnung (`art_unbekannt`) oder mit derselben Bezeichnung in beiden Listen (`eingabe`) und zugleich einem neuen Namen WHEN er ausgeführt wird THEN antwortet er mit dem Fehlertext der Verbindungssprache (`isError`), und weder die Wahl noch der Name haben sich geändert. Test: `tests/test_konnektor.py`.

### E. Oberfläche (Browser)

- **AC-22 (Liste zeigt die Vorgabe, Texte wörtlich):** GIVEN Ida öffnet „Kalender abonnieren“ ohne eigene Wahl THEN steht oben der Hinweis „Der Kalender hält sich von selbst aktuell; je nach Kalender-App dauert es ein paar Stunden, bis eine Änderung ankommt.“, darunter die Überschrift „Aus diesem Event in meinem Kalender“, dann je Art eine Zeile mit Emoji und Bezeichnung in der Reihenfolge des Events (Programm und Essen mit Haken, Einkauf und Aufgabe ohne), dann die Zeile „Einträge ohne Art“ ohne Haken, dann der Hinweis „Die Wahl gilt nur für dich. Deine Adresse bleibt gleich; die Kalender-App übernimmt die Änderung beim nächsten Abgleich. Aus „Möglichst bald“ erscheinen nur Einträge mit Frist.“, dann das Adressfeld. Test: `tests/test_oberflaeche.py` (ersetzt die Erwartung des Hinweises in `test_kalender_abonnieren_adresse_kopieren`).
- **AC-23 (Liste steht immer da):** GIVEN die geöffnete Seite WHEN Ida zwischen „Dieses Event“ und „Alle meine Events“ sowie zwischen „Alles“ und „Nur meins“ wechselt THEN bleiben Überschrift, alle Zeilen und deren Haken unverändert stehen; bei „Alle meine Events“ lautet der Hinweis oben wörtlich „Zeigt alle Events, bei denen du dabei bist; neue kommen von selbst dazu. Welche Arten erscheinen, wählst du in jedem Event selbst.“, bei „Dieses Event“ wieder der erste Satz. Test: `tests/test_oberflaeche.py`.
- **AC-24 (Sofort wirksam, Adresse bleibt):** GIVEN die geöffnete Seite mit der Adresse A im Feld WHEN Ida den Haken „Einkauf“ setzt THEN gibt es keinen Speichern-Knopf, die Seite schickt genau einen `PATCH`, der Abruf von A (HTTP, außerhalb der Seite) enthält den Einkauf-Eintrag, und das Adressfeld zeigt weiter A. Test: `tests/test_oberflaeche.py`.
- **AC-25 (Zurücknehmen):** GIVEN Ida hat Einkauf gesetzt WHEN sie den Haken wieder entfernt THEN ist der Abruf von A Byte für Byte derselbe Text wie vor dem Setzen, und es ist keine Zeile in `kalender_wahl` übrig. Test: `tests/test_oberflaeche.py`.
- **AC-26 (Fehler: alter Zustand):** GIVEN der `PATCH` schlägt fehl (im Test per Browser-Routing mit Fehlerantwort) WHEN Ida einen Haken umstellt THEN springt der Haken auf den alten Zustand zurück und die gespeicherte Wahl ist unverändert. Test: `tests/test_oberflaeche.py`.
- **AC-27 (Wahl bleibt, jede Person ihre eigene):** GIVEN Ida hat Einkauf gesetzt und „Einträge ohne Art“ gesetzt WHEN die Seite geschlossen und neu geöffnet (auch nach Neuladen der App) wird THEN stehen die Haken wie gespeichert; Karl sieht auf seinem Gerät seine eigene Vorgabe. Test: `tests/test_oberflaeche.py`.
- **AC-28 (Laden scheitert):** GIVEN der Abruf der Wahl schlägt fehl WHEN die Seite öffnet THEN erscheinen weder die Überschrift noch Zeilen noch der Hinweis unter der Liste, das Adressfeld und die Auswahlreihen arbeiten wie bisher und es gibt keinen Skriptfehler. Test: `tests/test_oberflaeche.py`.
- **AC-29 (Zugänglich, ohne `style=`):** GIVEN die Seite WHEN sie auf Handybreite und Desktop in hellem und dunklem Aussehen geprüft wird THEN hat jeder Haken einen zugänglichen Namen (Bezeichnung der Art bzw. „Einträge ohne Art“, über sein `<label>`), axe meldet im hellen und im dunklen Aussehen keinen Kontrastverstoß (vorhandenes Muster `axe(seite, "color-contrast")`), die Seite rollt nicht seitlich (`kein_seitliches_rollen`), und im erzeugten HTML steht kein `style="…"`. Test: `tests/test_oberflaeche.py`, `tests/test_auslieferung.py`.
- **AC-30 (Arten-Verwaltung):** GIVEN die Verwaltungsseite „Arten“ WHEN sie geöffnet wird THEN heißt der Schalter je Art „Im Kalender zeigen (Vorgabe für alle)“ (englisch „Show in calendar (default for everyone)“); das Umstellen dieses Schalters wirkt weiter wie bisher als Vorgabe des Events. Test: `tests/test_oberflaeche.py`.

### F. Texte und übergreifend

- **AC-31 (Textkatalog):** GIVEN beide Kataloge WHEN sie verglichen werden THEN haben `texte_de.py` und `texte_en.py` genau dieselben Schlüssel; die neuen und geänderten Schlüssel haben den Wortlaut der Tabellen oben; `app.kalender.hinweis.ohne` ist in beiden entfernt; die feste Schlüsselliste in `tests/test_auslieferung.py` ist nachgezogen; kein neuer sichtbarer Text steht im Code; Deutsch mit korrekten Umlauten. Test: `tests/test_auslieferung.py`, `tests/test_konnektor.py` (jedes Werkzeug und jede Angabe in beiden Sprachen beschrieben).
- **AC-32 (Bestehende Tests bleiben grün):** GIVEN die ganze Testreihe WHEN sie nach dem Bau läuft THEN sind alle bisherigen Tests grün; geändert werden nur die Erwartungen, die den alten Hinweistext der Seite betreffen (`.hint` jetzt mit zwei Hinweisen auf der Seite, daher gezielte Auswahl). Test: gesamte Reihe, `tests/`.
- **AC-33 (Keine Wirkung auf Erinnerungen und Plan):** GIVEN eine Wahl der Person WHEN Plan, Erinnerungen und Verlauf gelesen werden THEN sind sie unverändert (`stand`, `eintraege`, `zuletzt`, Erinnerungs-Schalter); die Wahl taucht im Plan (`GET /api/e/<s>`) nicht auf. Test: `tests/test_dienst.py`.
- **AC-34 (Ein Event ohne Arten):** GIVEN ein Event, in dem alle Arten gelöscht sind WHEN `kalender_wahl` gelesen und die Seite geöffnet wird THEN ist die Liste der Arten leer, die Zeile „Einträge ohne Art“ steht trotzdem da und lässt sich setzen, und das Abo enthält dann genau die Einträge ohne Art (bei gesetzter Wahl). Test: `tests/test_speicher.py`, `tests/test_oberflaeche.py`.
- **AC-35 (Sprache der Person):** GIVEN Karl hat Englisch als Sprache WHEN er die Seite öffnet THEN stehen alle Texte der Seite auf Englisch nach der Tabelle oben; in seinem Abo gilt dieselbe Wahl-Regel wie bei Ida, die Texte des Kalenders bleiben in seiner Sprache. Test: `tests/test_oberflaeche.py`, `tests/test_kalender.py`.
- **AC-36 (Gleichzeitige Änderungen):** GIVEN Ida und Karl ändern fast gleichzeitig ihre Wahl WHEN beide `PATCH` ankommen THEN ändert jeder nur seine eigenen Zeilen und keine Änderung geht verloren. Test: `tests/test_dienst.py`.
- **AC-37 (Abo-Adressen unverändert):** GIVEN das Abo einer Person WHEN die Wahl wiederholt geändert und zurückgenommen wird THEN liefern `adressen()` und `GET …/adressen` jedes Mal dieselben Schlüssel und Adressen. Test: `tests/test_speicher.py`, `tests/test_dienst.py`.
- **AC-38 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/produkt.md` (Abschnitt „Kalender“, Arten) und `docs/umsetzung.md` (Kalender-Abo, Konnektor „Meine Einstellungen“, Schnittstellen-Tabelle, Datenmodell) gelesen werden THEN beschreiben sie die Wahl je Person, die Speicherung nur der Abweichungen, die gleichbleibende Adresse, die neue Adresse `…/personen/<nr>/kalender`, die zwei Angaben des Konnektors, Schema-Stufe 6 und die Bedeutung von „Vorgabe für alle“. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Das Feature folgt den bestehenden Mustern (alle Handlungen in `Planer`, Schema nur als neue Stufe, Schalter sofort wirksam wie „Erinnerungen“, ein Textkatalog je Sprache, gerätenahe Einstellungen zählen den Stand nicht weiter) und führt keine neue Technik ein. Festgelegt in dieser Spec: Speicherung nur der Abweichungen von der Vorgabe des Events (statt einer Positivliste wie bei Frieda, damit später angelegte Arten nicht fehlen) und die Wahl im Dienst statt in der Abo-Adresse (die Adresse bleibt gleich, niemand muss neu abonnieren).

## Changelog

- 2026-12-06: Initial spec created
