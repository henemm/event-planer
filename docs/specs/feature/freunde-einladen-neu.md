---
entity_id: freunde-einladen-neu
type: feature
created: 2026-12-08
updated: 2026-12-08
status: draft
workflow: freunde-einladen-neu
version: "1.0"
tags: [neu, offene-seite, event-anlegen, bremse, nginx, textkatalog]
---

# Freunde einladen: Eigenes Event ohne Admin anlegen (Issue #39)

## Approval

- [ ] Approved

## Purpose

Heute legt nur der Admin das allererste Event an; wer Paula plant einem Freund zeigen will, muss erst den Admin bitten. Künftig öffnet jede Person die feste Adresse `/neu`, füllt die Seite „Dein eigenes Event“ aus (Titel, Zeitraum, eigener Name, freiwillig E-Mail-Adresse) und ist danach sofort Anleger ihres Events, ohne Einladungslink und ohne Admin. Das Event öffnet sich in der App und zeigt einmal das vorhandene Blatt „‹Titel› ist angelegt“ mit dem Link zum Weitergeben.

Der Product Owner hat am 8.12.2026 den Entwurf gesehen und Variante B gewählt: offene Seite `/neu` (Kommentar „Entscheidung“ in Issue #39). Wortlaute der Seite (Schritt 2) und der Bremsen-Meldung stammen aus dem Entwurf. Schritt 3 („Event steht“) nutzt das vorhandene Blatt der App, es gibt keine neue Gestaltung. Verworfen: Variante A (Einladungslink des Admins).

## Source

- **File:** `paula/dienst.py`, `paula/speicher.py`, `paula/mail.py`, `paula/web/neu.html` (neu), `paula/web/neu.js` (neu), `paula/web/app.css`, `paula/texte_de.py`, `paula/texte_en.py`, `betrieb/nginx-paula.conf`
- **Identifier:** neu `neu_seite()` und `event_neu()` in `dienst.py`; `Speicher.event_anlegen_offen()`; `Bremse.frei()` und `Bremse.zaehlen()` (`zaehlen`) in `mail.py`

Kontext und festgelegter technischer Ansatz: `docs/context/freunde-einladen-neu.md`.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/dienst.py` `link_seite`, `link_schicken` | module | Muster für eine Seite ohne Event und eine offene Schreibstelle mit Bremse |
| `paula/dienst.py` `_herkunft`, `_STATUS`, `_SEITE_KOEPFE`, `_daten`, `_sprache`, `app_bauen` (`BREMSEN`) | module | Herkunft des Aufrufers (`X-Real-IP` nur von 127.0.0.1 und ::1), Fehlercode → HTTP-Status, strenge Köpfe, Routen, Bremsen |
| `paula/mail.py` `Bremse` | module | Gleitendes Zeitfenster im Speicher; bekommt `frei()` (prüft ohne mitzuzählen) und `zaehlen()` |
| `paula/speicher.py` `event_anlegen`, `event_anlegen_durch`, `_person_einfuegen`, `_email` | module | Anlegen mit Standard-Arten, Person mit eigener Verbindung zu Claude, Prüfung der E-Mail-Adresse; die vorhandenen 400-Codes |
| `paula/web/link.html`, `link.js`, `seite.js`, `app.css` Abschnitt „Seiten ohne Event“ | module | Gerüst ohne Texte, `api()`, `texteLaden()`, Sprache des Browsers, Gestaltung der kleinen Seiten |
| `paula/web/app.js` `eventNeu()`, `eventAngelegt()`, `geradeAngelegt()` | module | Merk-Schlüssel `paula.<schluessel>` und `paula.neu`; das Blatt „angelegt“ wird dort unverändert genutzt (Datei bleibt unverändert) |
| `paula/texte_de.py`, `paula/texte_en.py`, `tests/notizen_stand.json` | module | Neue Texte, Notiz 6; `STAND_DER_APP` ändert sich durch neue Dateien in `paula/web/` und neue `app.*`-Texte |
| `betrieb/nginx-paula-zone.conf` Zone `paula_link` | module | Wird mitbenutzt, keine neue Zone |
| `tests/test_speicher.py`, `test_dienst.py`, `test_auslieferung.py`, `test_oberflaeche.py` | tests | Muster: `test_seiten_ohne_event_mit_strengen_koepfen`, `test_seiten_laden_nichts_fremdes_und_kennen_ihre_texte`, `test_nginx_vorlagen_zone_getrennt`, Fixture `ohne_event`, `test_link_erneut_schicken` |
| Keine neuen Bibliotheken | – | – |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/speicher.py` | MODIFY | `Speicher.event_anlegen_offen(daten)` (ca. 25 Zeilen) |
| `paula/mail.py` | MODIFY | `Bremse.frei()` und `Bremse.zaehlen()` (ca. 12 Zeilen) |
| `paula/dienst.py` | MODIFY | `GET /neu`, `POST /api/neu`, Bremsen `neu_herkunft` und `neu_gesamt`, `_STATUS["zu_viele_events"] = 429` (ca. 35 Zeilen) |
| `paula/web/neu.html` | CREATE | Gerüst ohne Texte nach dem Muster `link.html` |
| `paula/web/neu.js` | CREATE | Formular, Absenden, Merken der Person, Weiterleitung (ca. 60 Zeilen) |
| `paula/web/app.css` | MODIFY | Nur falls das Formular mehr braucht als der Abschnitt „Seiten ohne Event“ leistet: ein eigener, angehängter Abschnitt „Eigenes Event (neu.html)“ |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Texte `app.neu_event.*`, `fehler.zu_viele_events`, Notiz 6 (je ca. 16 Zeilen) |
| `betrieb/nginx-paula.conf` | MODIFY | `location = /api/neu` mit Zone `paula_link` (ca. 4 Zeilen) |
| `tests/notizen_stand.json` | MODIFY | Neuer Stand der App mit Notiznummer 6 (angehängt) |
| `tests/test_speicher.py`, `tests/test_dienst.py`, `tests/test_auslieferung.py`, `tests/test_oberflaeche.py` | MODIFY | Neue Tests, siehe Test Plan |
| `docs/produkt.md` | MODIFY | Satz „Das allererste Event legt der Betreiber an …“ ersetzen |
| `docs/umsetzung.md` | MODIFY | Neuer Abschnitt „Eigenes Event ohne Admin (Issue #39)“, Zeile in der Paketliste, Schnittstellentabelle |
| `docs/betrieb.md` | MODIFY | nginx-Ort `/api/neu` einspielen |
| `paula/web/app.js`, `paula/web/seite.js` (außer höchstens neue Funktionen am Ende), `paula/web/link.*`, `paula/web/betreiber.*`, `betrieb/nginx-paula-zone.conf`, `CLAUDE.md` | unverändert | – |

### Estimated Changes

- Files: 8 App-, Betriebs- und Gerüstdateien (die zwei Kataloge als Paar), 5 Test- und Datendateien, 3 Doku-Dateien. Über dem Richtwert von 4 bis 5 Dateien; Seite, Schnittstelle, Speicher, Bremse, Texte und Server-Ort gehören zu einer einzigen Funktion und lassen sich nicht sinnvoll trennen.
- LoC: ca. +150 App-Code (innerhalb des Limits von ±250), ca. +300 Tests
- Risiko: mittel; offene, nicht angemeldete Schreibstelle. Gemindert durch zwei Bremsen im Dienst plus nginx. Daten bleiben je Event getrennt, die Seite liest nichts Fremdes.

### Nicht im Umfang

- Ein Hinweis auf `/neu` auf „Link verloren?“ oder bei `GET /` (nicht entschieden). `GET /` bleibt unberührt, es gehört zu Issue #40.
- Die Admin-Seite und `POST /api/betreiber/events` bleiben unverändert.
- Ein Einladungslink (Variante A, verworfen), Anmeldung, Captcha.
- Eine neue Gestaltung für „Event steht“; das vorhandene Blatt der App wird genutzt.
- Abstimmung mit Issue #40: In `app.css` höchstens ein eigener, angehängter Abschnitt oder der vorhandene Abschnitt „Seiten ohne Event“; in `seite.js` höchstens neue Funktionen am Ende, keine Änderung vorhandener.

## Implementation Details

### Reihenfolge

Texte und Notiz 6 (beide Kataloge) → Tests (TDD RED) → `mail.py`, `speicher.py`, `dienst.py` → `neu.html`, `neu.js`, `app.css` → nginx-Vorlage → `tests/notizen_stand.json` (zuletzt, weil der Stand von allen App-Dateien abhängt; die Fehlermeldung des Stand-Tests nennt den einzutragenden Wert) → Doku → ganze Testreihe.

### Speicher: `event_anlegen_offen(daten)`

- Erlaubte Felder: `titel`, `erster_tag`, `letzter_tag`, `name`, `email` (freiwillig), `sprache`; andere Felder werden wie bei den vorhandenen Methoden abgelehnt.
- Es legt über `event_anlegen` ein Event mit den Standard-Arten an, in der Sprache der Seite (fehlt sie oder ist sie unbekannt: Vorgabe bzw. 400 `sprache` wie bisher), und die erste Person (der Name) mit eigener Verbindung zu Claude. Diese Person wird `anleger` des Events. Eine hinterlegte E-Mail-Adresse wird über `_email` geprüft und geschrieben (leer: keine).
- Ungültiger Titel, Zeitraum, Name, E-Mail-Adresse oder Sprache liefert die vorhandenen 400-Codes, und es wird nichts geschrieben (Prüfung vor dem Anlegen oder alles in einer Schreibsperre, die bei einem Fehler zurückrollt).
- Antwort wie `event_anlegen_durch`: das Event samt `ich` (Nummer der Person im neuen Event).

### Bremse: `frei()` und `zaehlen()`

`Bremse.erlaubt()` bleibt unverändert (prüft und zählt zugleich). Neu: `frei(schluessel="")` prüft nur, ob noch Platz ist, ohne mitzuzählen; `zaehlen(schluessel="")` trägt ein Ereignis ein. Beide räumen Vergessenes wie `erlaubt()` auf.

### Dienst

- `GET /neu` liefert `neu.html` mit `_SEITE_KOEPFE` (wie `link_seite`).
- `POST /api/neu`: Sprache wie bei `/api/link` (aus dem Körper, sonst vom Browser). Dann `neu_herkunft.frei(_herkunft(anfrage))` und `neu_gesamt.frei()`; ist eine voll, `Fehler("zu_viele_events")` (HTTP 429). Danach `Speicher.event_anlegen_offen(daten)`. Erst bei Erfolg werden beide Bremsen mit `zaehlen()` gezählt. Eine Eingabe, die mit 400 abgelehnt wird, zählt nicht, damit Vertipper das Kontingent nicht verbrauchen. Antwort 201 mit `{"event": …}` wie `event_anlegen_durch` (Event und `ich`).
- Grenzen: 3 je Stunde je Herkunft (`neu_herkunft`, Schlüssel `_herkunft`; `X-Real-IP` zählt nur, wenn der Aufruf von 127.0.0.1 oder ::1 kommt), 30 je 24 Stunden gesamt (`neu_gesamt`). Die Bremsen liegen im Speicher, ein Neustart setzt sie zurück (bekannt, wie bei „Link verloren?“).
- Die Mail-Einstellung wird nicht gebraucht: Anlegen geht auch, wenn kein Mailversand eingerichtet ist (anders als `/api/link`).

### Seite `/neu`

- `neu.html` ist ein Gerüst ohne Texte und ohne `style=` (Muster `link.html`), `neu.js` lädt die Texte über `/api/texte/<sprache>` in der Sprache des Browsers (`seite.js`).
- Felder in dieser Reihenfolge: Titel („Wie heißt das Event?“), „Erster Tag“ und „Letzter Tag“ (Datumsfelder), „Dein Name“, „E-Mail-Adresse“ (Eingabeart E-Mail, nicht verpflichtend) mit dem Hinweis darunter; Knopf „Event anlegen“; Fehler wie bei `link.js` in einem `role="alert"`-Absatz, Knopf während des Sendens gesperrt.
- Lässt die Person „Letzter Tag“ leer, übernimmt die Seite den ersten Tag (wie `eventNeu()` in der App). Gesendet wird `{titel, erster_tag, letzter_tag, name, email, sprache}`; die E-Mail-Adresse nur, wenn sie ausgefüllt ist.
- Nach Erfolg (201) merkt das Gerät die Person wie `eventNeu()` in `app.js`: `localStorage['paula.' + schluessel] = {"ich": ich}` und `sessionStorage['paula.neu'] = schluessel` (beides in `try/catch`; ohne Speicher fragt das Event „Wer bist du?“), dann `location.href = '/e/' + schluessel`. Die App zeigt dort einmal das vorhandene Blatt „‹Titel› ist angelegt“ mit dem Link zum Weitergeben.
- Fehler aus dem Dienst (400-Meldungen, 429 „zu viele neue Events“) erscheinen im Fehlerabsatz; die Eingaben bleiben stehen.

### nginx

`location = /api/neu` mit `limit_req zone=paula_link burst=5 nodelay` und derselben Weitergabe wie `location = /api/link`; keine neue Zone, damit `nginx-paula-zone.conf` und `test_nginx_vorlagen_zone_getrennt` gleich bleiben. Die Vorlage wird nach der Prüfung auf dem Server eingespielt (`docs/betrieb.md`).

### Texte

Neue Schlüssel in beiden Katalogen. Das Präfix `app.neu.*` ist durch den Versions-Hinweis belegt, deshalb `app.neu_event.*`. Deutsch wörtlich nach dem Entwurf des Product Owners; Englisch ist ein Vorschlag, sinngemäß und mit den Wörtern der vorhandenen Texte („event“, “email address”).

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.neu_event.titel` | Dein eigenes Event | Your own event |
| `app.neu_event.einleitung` | Ein Urlaub, ein Fest, ein Umzug: Hier legst du es an. Danach lädst du alle ein, die mitplanen. | A holiday, a party, a move: create it here. Then invite everyone who plans along. |
| `app.neu_event.feld.titel` | Wie heißt das Event? | What is the event called? |
| `app.neu_event.feld.erster` | Erster Tag | First day |
| `app.neu_event.feld.letzter` | Letzter Tag | Last day |
| `app.neu_event.feld.name` | Dein Name | Your name |
| `app.neu_event.feld.email` | E-Mail-Adresse (freiwillig) | Email address (optional) |
| `app.neu_event.email.hinweis` | Damit kannst du dir den Link später noch einmal schicken lassen. Niemand sonst sieht sie. | With it you can have the link sent to you again later. Nobody else sees it. |
| `app.neu_event.knopf` | Event anlegen | Create event |
| `fehler.zu_viele_events` | Gerade zu viele neue Events. Bitte später noch einmal. | Too many new events right now. Please try again later. |

Zur Kennzeichnung „freiwillig“: Der Entwurf im Issue schreibt „E-Mail-Adresse“ (freiwillig: „Damit kannst du …“); die Marke steht deshalb am Feldnamen, der Hinweis beginnt mit „Damit“.

### Versions-Hinweis: Notiz 6 (Wortlaut zur Freigabe)

Neue Dateien in `paula/web/` und neue `app.*`-Texte ändern `STAND_DER_APP`; nach der Projektregel („Pflicht bei jeder Auslieferung“ in `docs/umsetzung.md`, erzwungen von `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`) ist deshalb Notiz 6 Pflicht. Der Knopf für neue Events in der App heißt „Neues Event“ (`app.events.neu`, er steht in der Liste „Event wechseln“); `punkt.2` nennt ihn so. **Dieser Wortlaut ist Teil der Spec und wird mit ihr freigegeben.**

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.notiz.6.satz` | Freunde können jetzt selbst ein eigenes Event anlegen. | Friends can now create an event of their own. |
| `app.notiz.6.punkt.1` | Hängst du „/neu“ an die Adresse von Paula plant, öffnet sich die Seite „Dein eigenes Event“. Diese Adresse kannst du weitergeben. | If you add “/neu” to the address of Paula plant, the page “Your own event” opens. You can pass this address on. |
| `app.notiz.6.punkt.2` | Wer schon dabei ist, legt neue Events wie bisher in der App an, mit „Neues Event“. | If you are already in, you create new events in the app as before, with “New event”. |

`tests/notizen_stand.json` bekommt einen neuen Schlüssel (der Stand der App nach dieser Änderung) mit dem Wert 6; die früheren Einträge bleiben, der neue wird angehängt.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-14, dort Abnahme von Hand) durch einen automatischen Test belegt ist
- [ ] `/neu` im Browser auf dem Handy und am Computer, in Deutsch und Englisch, von Hand durchgespielt ist (ausfüllen, Event öffnet, Blatt „angelegt“ einmal, Link weitergeben, Neuladen)
- [ ] Keine bestehende Funktion kaputtgegangen ist (die vorhandenen Tests laufen unverändert grün, besonders „Seiten ohne Event“, „Link erneut schicken“ und „Events für alle“)
- [ ] Die nginx-Vorlage auf dem Server eingespielt und `/api/neu` dort erreichbar ist

## Test Plan

### Automated Tests (TDD RED)

- [ ] Test 1 (`tests/test_speicher.py`): GIVEN gültige Angaben mit Name und ohne E-Mail WHEN `event_anlegen_offen` läuft THEN gibt es das Event mit Standard-Arten, genau eine Person mit diesem Namen, sie ist `anleger` und hat eine eigene Verbindung, `ich` nennt sie, die Sprache stimmt, und `hat_email` ist falsch; mit E-Mail ist `hat_email` wahr und die Adresse klein geschrieben hinterlegt.
- [ ] Test 2 (`tests/test_speicher.py`): GIVEN ungültiger Titel, Name, Zeitraum, Sprache oder E-Mail-Adresse WHEN `event_anlegen_offen` läuft THEN kommt der vorhandene 400-Code, und es gibt danach kein neues Event, keine Person und keine Verbindung.
- [ ] Test 3 (`tests/test_dienst.py`): GIVEN `POST /api/neu` mit gültigen Angaben WHEN gesendet THEN 201 mit `event.schluessel` und `event.ich`, und das Event ist unter `/e/<schluessel>` mit dieser Person nutzbar.
- [ ] Test 4 (`tests/test_dienst.py`): GIVEN Unsinn (leerer Titel, kein Name) WHEN dreimal und danach ein gültiger Aufruf kommt THEN 400 ohne zu zählen, und der gültige Aufruf wird noch angenommen.
- [ ] Test 5 (`tests/test_dienst.py`): GIVEN drei gelungene Aufrufe von einer Herkunft WHEN der vierte kommt THEN 429 mit Code `zu_viele_events`; eine andere Herkunft kommt durch; `X-Real-IP` gilt nur bei Aufruf von 127.0.0.1, sonst zählt die Adresse des Aufrufers.
- [ ] Test 6 (`tests/test_dienst.py`): GIVEN 30 gelungene Aufrufe in 24 Stunden von wechselnden Herkünften WHEN der 31. kommt THEN 429; nach Ablauf der Zeit (Uhr der Bremse vorgestellt) geht es wieder.
- [ ] Test 7 (`tests/test_auslieferung.py`): GIVEN `GET /neu` WHEN geladen THEN 200 mit den strengen Köpfen wie bei `/link`; `neu.html` und `neu.js` stehen in den Listen der Seiten ohne Event; die Seite lädt nichts Fremdes und kennt alle ihre Textschlüssel in beiden Katalogen; kein `style=`.
- [ ] Test 8 (`tests/test_auslieferung.py`): GIVEN die Vorlage `betrieb/nginx-paula.conf` WHEN geprüft THEN gibt es `location = /api/neu` mit Zone `paula_link`, die Menge der Zonen in `nginx-paula-zone.conf` ist unverändert, und der Wortlaut der neuen Texte und der Notiz 6 stimmt in beiden Sprachen.
- [ ] Test 9 (`tests/test_oberflaeche.py`, Playwright): GIVEN ein Browser ohne gemerktes Event, Deutsch WHEN `/neu` ausgefüllt und „Event anlegen“ getippt wird THEN öffnet sich `/e/<schluessel>`, die gewählte Person ist der Name, das Blatt „‹Titel› ist angelegt“ steht genau einmal da (nach Neuladen nicht mehr), und die Seite rollt nicht seitlich.
- [ ] Test 10 (`tests/test_oberflaeche.py`, Playwright): GIVEN ein Browser mit Sprache Englisch WHEN `/neu` geöffnet und mit leerem „Last day“ gesendet wird THEN stehen alle Texte englisch, der letzte Tag ist der erste, und das Event öffnet sich.
- [ ] Test 11 (`tests/test_oberflaeche.py`, Playwright): GIVEN die Bremse ist voll WHEN gesendet wird THEN steht „Gerade zu viele neue Events. Bitte später noch einmal.“ im Fehlerabsatz, die Eingaben bleiben stehen, der Knopf ist wieder frei.

## Acceptance Criteria

Alle Beispiele nutzen erfundene Daten (Titel „Sommerfest am See“, Name „Mara“, Adresse „mara@beispiel.example“).

### A. Seite und Texte

- **AC-01 (Seite):** GIVEN eine Person ohne gemerktes Event WHEN sie `/neu` öffnet THEN steht dort „Dein eigenes Event“ mit der Einleitung, den Feldern „Wie heißt das Event?“, „Erster Tag“, „Letzter Tag“, „Dein Name“, „E-Mail-Adresse (freiwillig)“ (mit Hinweis „Damit kannst du …“) und dem Knopf „Event anlegen“, in der Sprache des Browsers (Deutsch oder Englisch). Test: Tests 7, 9, 10.
- **AC-02 (Strenge Köpfe, nichts Fremdes):** GIVEN `GET /neu` WHEN geladen THEN gelten dieselben strengen Köpfe wie bei `/link`, die Seite lädt nur eigene Dateien und enthält kein `style=`. Test: Test 7.
- **AC-03 (Kataloge und Notiz):** GIVEN beide Kataloge WHEN verglichen THEN haben sie dieselben Schlüssel, die zehn Texte der Tabelle und Notiz 6 haben den Wortlaut der Tabellen (Notiz: ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), die Notiznummern laufen lückenlos 1 bis 6, und der letzte Eintrag von `tests/notizen_stand.json` hat den Wert 6. Test: Test 8 samt `test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.

### B. Anlegen

- **AC-04 (Anlegen ohne Admin):** GIVEN gültige Angaben WHEN `POST /api/neu` gesendet wird THEN antwortet der Dienst mit 201 und dem Event samt `ich`; die Person „Mara“ ist Anleger, hat eine eigene Verbindung zu Claude, das Event hat die Standard-Arten und die Sprache der Seite. Test: Tests 1, 3.
- **AC-05 (E-Mail freiwillig):** GIVEN eine Anlage ohne E-Mail-Adresse WHEN sie gesendet wird THEN gelingt sie; mit Adresse wird sie klein geschrieben als Adresse des Anlegers hinterlegt (damit „Link verloren?“ sie findet), sonst sieht sie niemand. Eine ungültige Adresse liefert den vorhandenen 400-Code. Test: Tests 1, 2.
- **AC-06 (Ungültig schreibt nichts):** GIVEN ungültige Eingaben (leerer Titel, Zeitraum rückwärts oder zu lang, leerer oder zu langer Name, unbekannte Sprache, kaputte Adresse) WHEN gesendet THEN kommen die vorhandenen 400-Codes, und es wird nichts geschrieben. Test: Test 2.
- **AC-07 (Letzter Tag leer):** GIVEN „Letzter Tag“ ist leer WHEN gesendet wird THEN gilt der erste Tag als letzter. Test: Test 10.
- **AC-08 (Nach dem Anlegen):** GIVEN das Event ist angelegt WHEN die Antwort eintrifft THEN merkt das Gerät `paula.<schluessel>` mit `ich` und `paula.neu`, öffnet `/e/<schluessel>`, wählt die Person selbst, und das Blatt „‹Titel› ist angelegt“ mit dem Link zum Weitergeben erscheint einmal, nicht nach dem Neuladen. Test: Test 9.

### C. Bremsen

- **AC-09 (3 je Stunde je Herkunft):** GIVEN eine Herkunft hat drei Events in einer Stunde angelegt WHEN sie ein viertes will THEN antwortet der Dienst mit 429 `zu_viele_events` und dem Text „Gerade zu viele neue Events. Bitte später noch einmal.“; andere Herkünfte sind nicht betroffen. `X-Real-IP` gilt nur von 127.0.0.1 und ::1. Test: Tests 5, 11.
- **AC-10 (30 je 24 Stunden gesamt):** GIVEN 30 Events sind in 24 Stunden angelegt WHEN ein weiteres kommt THEN 429 `zu_viele_events`; nach Ablauf des Fensters geht es wieder. Test: Test 6.
- **AC-11 (Vertipper zählen nicht):** GIVEN Eingaben, die mit 400 abgelehnt werden WHEN sie wiederholt gesendet werden THEN ist danach weder die Bremse je Herkunft noch die Gesamtbremse belastet; gezählt wird erst ein gelungenes Anlegen. Test: Test 4.
- **AC-12 (nginx):** GIVEN die Vorlage WHEN geprüft THEN begrenzt `location = /api/neu` mit Zone `paula_link` (keine neue Zone). Test: Test 8.

### D. Umfang und Doku

- **AC-13 (Nichts anderes ändert sich):** GIVEN die Auslieferung WHEN `GET /` und die Seiten `/link` und `/admin` geprüft werden THEN verhalten sie sich wie bisher (`GET /` leitet weiter wie heute, `/link` zeigt keinen Hinweis auf `/neu`); die Admin-Schnittstelle ist unverändert. Test: die vorhandenen Tests dazu laufen unverändert grün.
- **AC-14 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/produkt.md`, `docs/umsetzung.md` und `docs/betrieb.md` gelesen werden THEN steht in `produkt.md` statt „Das allererste Event legt der Betreiber an“, dass jede Person ihr Event über die offene Seite `/neu` anlegen kann (Entscheidung des Product Owners vom 8.12.2026); `umsetzung.md` hat den Abschnitt „Eigenes Event ohne Admin (Issue #39)“ mit Seite, Schnittstelle, Bremsen (3 je Stunde je Herkunft, 30 je 24 Stunden gesamt, nur im Speicher), Nicht-Zählen bei 400, Textschlüsseln, Notiz 6 und dem Hinweis, dass `GET /` und der Hinweis auf `/neu` zu Issue #40 gehören; `betrieb.md` nennt den neuen nginx-Ort und das Einspielen. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Known Limitations

- Offene Schreibstelle: Jede Person mit der Adresse kann Events anlegen. Geschützt ist sie nur durch die Bremsen (3 je Stunde je Herkunft, 30 je 24 Stunden gesamt) und die nginx-Grenze. Wer viele Herkünfte hat, kann die 30 am Tag ausschöpfen und andere kurz aussperren; das ist hingenommen.
- Die Bremsen liegen im Speicher; ein Neustart des Dienstes setzt sie zurück (wie bei „Link verloren?“).
- Hinter einem gemeinsamen Netzzugang (Haushalt, Firma) teilen sich Personen die Grenze von 3 je Stunde.
- Auf `/neu` verweist noch nichts; die Adresse muss weitergegeben werden. Ein Hinweis auf „Link verloren?“ oder bei `GET /` ist nicht entschieden und gehört, soweit es `GET /` betrifft, zu Issue #40.
- Die Seite fragt nicht nach einer Sprache, sie folgt dem Browser; die Sprache des Events und der Person ist die dieser Seite.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Funktion nutzt vorhandene Bausteine (Seiten ohne Event, Bremsen im Speicher, Anlegen im Speicher, Blatt „angelegt“) und führt keine neue Technik ein. Festgelegt in dieser Spec: offene Seite statt Einladungslink (Entscheidung des Product Owners, Variante B); Bremsen prüfen vor dem Anlegen und zählen erst nach Erfolg (`frei()` und `zaehlen()`), damit Vertipper das Kontingent nicht aufbrauchen; die vorhandene nginx-Zone `paula_link` wird mitbenutzt statt einer neuen Zone; ein eigener Textschlüssel-Präfix `app.neu_event.*`, weil `app.neu.*` belegt ist. Alternative Variante A (Einladungslink des Admins) ist verworfen.

## Changelog

- 2026-12-08: Initial spec created
