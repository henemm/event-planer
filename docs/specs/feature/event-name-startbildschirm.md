---
entity_id: event-name-startbildschirm
type: feature
created: 2026-12-16
updated: 2026-12-16
status: draft
workflow: event-name-startbildschirm
version: "1.0"
tags: [pwa, manifest, startbildschirm, event, textkatalog]
---

# Name des Events auf dem Startbildschirm (Issue #59)

## Approval

- [ ] Approved

## Purpose

Wer ein Event auf den Startbildschirm legt, bekommt heute „Paula“ bzw. „Paula plant“ vorgeschlagen, und das Symbol springt beim Start ins zuletzt geöffnete Event. Künftig trägt das Symbol den Titel des Events und öffnet immer genau dieses Event; mehrere Events liegen als mehrere Symbole nebeneinander.

Der Product Owner hat am 16.12.2026 Variante A entschieden (Symbol trägt den Titel und öffnet immer dieses Event; der Sprung ins zuletzt geöffnete Event entfällt) und die Texte aus dem Entwurf in Issue #59 freigegeben. Verworfen: Variante B (nur der Name ändert sich, der Sprung bleibt). Teil von Epic #57; das eigene Symbol je Event ist Issue #60 und nicht Teil dieser Spec.

## Source

- **File:** `paula/dienst.py`, `paula/web/app.js`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** in `dienst.py` `_manifest()`; in `app.js` der Sprung beim Start (Block mit `paula.gestartet`, Zeilen um 52 bis 96) und `zeichnen()` (Zeile um 448, `document.title`); in den Katalogen die Schlüssel der Tabelle „Texte“

Kontext, Messung im iOS-Simulator und festgelegter technischer Ansatz: `docs/context/event-name-startbildschirm.md` (Bilder und Aufbau der Messung unter `docs/artifacts/event-name-startbildschirm/`).

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/dienst.py` `_manifest()` | module | Liefert das Manifest je Event (`/e/<s>?manifest`, `no-cache`); `planer.event_lesen(...)` liefert Titel und Sprache |
| `paula/web/app.js` Start (`MERK_ZULETZT`, `alsApp`, `gemerkteEvents()`) | module | Der Sprung und `paula.gestartet` entfallen; `MERK_ZULETZT` (`paula.zuletzt`) bleibt, `eventMerken()` schreibt ihn weiter |
| `paula/web/app.js` `zeichnen()` | module | Setzt zusätzlich die Meta-Angabe `apple-mobile-web-app-title` auf den Titel |
| `paula/web/index.html` | module | Bleibt unverändert: Vorlage mit `apple-mobile-web-app-title` „Paula plant“ und `<link rel="manifest" href="?manifest">` |
| `paula/web/sw.js` | module | Unverändert: Adressen mit Zusatz (`?manifest`) gehen am Vorrat vorbei ins Netz; das Manifest trägt so immer den aktuellen Titel |
| `paula/web/info/` (Startknopf „Zu deinen Events“) | module | Liest `paula.zuletzt` und `paula.events`; muss unverändert weiter ins zuletzt geöffnete Event führen (Spec `docs/specs/fast/infoseite-startknopf.md`) |
| `tests/notizen_stand.json`, `tests/test_dienst.py`, `tests/test_auslieferung.py` | tests | Seit #24 braucht jeder neue Stand der App eine Notiz und einen Eintrag; Katalogvergleich beider Sprachen |
| `tests/test_oberflaeche.py` | tests | Der Test `test_installierte_app_springt_in_das_zuletzt_geoeffnete_event` hält den Sprung fest und wird ersetzt; Muster `buehne`, `HANDY`, Init-Skript für `standalone` |
| `docs/specs/feature/installieren-hinweis.md` (#26), `docs/specs/bugfix/sw-vorrat-nur-app.md` | spec | Verwandt; Wortlaut der Texte des Hinweises aus #26 wird hier geändert |
| Keine neuen Bibliotheken | – | – |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/dienst.py` | MODIFY | `_manifest()`: `name` und `short_name` = Titel des Events, `id` = `/e/<s>`; Docstring angepasst (ca. 6 Zeilen) |
| `paula/web/app.js` | MODIFY | Sprung samt `paula.gestartet` entfällt (ca. -8 Zeilen), Kommentar angepasst; `zeichnen()` setzt die Meta-Angabe (ca. +2 Zeilen) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Sieben Texte umformuliert, Notiz 12 neu (je ca. 8 Zeilen) |
| `tests/notizen_stand.json` | MODIFY | Neuer Stand der App mit Notiznummer 12 (angehängt) |
| `tests/test_dienst.py` | MODIFY | Manifest-Test (Zeile 265 ff.) auf Titel und `id` je Event umgestellt |
| `tests/test_oberflaeche.py` | MODIFY | Test des Sprungs ersetzt; neue Tests für Meta-Angabe, Start als App, Infoseite-Startknopf |
| `tests/test_auslieferung.py` | MODIFY | Wortlaut der geänderten Texte und der Notiz 12; bestehende Wortlaut-Tests zu #26 auf die neuen Texte angepasst |
| `docs/umsetzung.md` | MODIFY | Abschnitt „Installierbar“: „eine App, nicht eine je Event“ gekippt, Messergebnisse, Grenzen |
| `paula/web/index.html`, `paula/web/sw.js`, `paula/web/info/` | unverändert | – |

Notizen sind nur an diesen Stellen registriert: in den beiden Katalogen (`app.notiz.<n>.satz` und `.punkt.<m>`; `texte.fuer_app` liefert sie mit) und in `tests/notizen_stand.json` (Abgleich mit `dienst.STAND_DER_APP` in `tests/test_dienst.py`). Weitere Stellen im App-Code gibt es nach Suche nach `notiz.11` und `notizen` nicht.

### Estimated Changes

- Files: 4 App-Dateien (die zwei Kataloge als Paar), 4 Test- und Datendateien, 1 Doku-Datei. Über dem Richtwert; die Dateien gehören zu derselben Änderung (Manifest, Meta-Angabe, Texte, Beleg).
- LoC: ca. +/-40 App-Code (innerhalb des Limits von +/-250), ca. +150 Tests
- Risiko: mittel; das Verhalten schon abgelegter Symbole ändert sich (siehe Folgen), Android ist ungemessen.

### Nicht im Umfang

- Ein eigenes Symbol (Bild) je Event: Issue #60.
- Ein `scope` je Event (gemessen: Eventwechsel verlässt auf dem iPhone die App).
- Änderungen an `paula.zuletzt` und der Infoseite.
- Messung auf Android (kein Emulator vorhanden).

## Implementation Details

### Reihenfolge

Texte und Notiz 12 (beide Kataloge) -> Tests (TDD RED) -> `dienst.py`, `app.js` -> `tests/notizen_stand.json` (zuletzt, weil der Stand von allen App-Dateien abhängt; die Fehlermeldung des Stand-Tests nennt den einzutragenden Wert) -> Doku -> ganze Testreihe -> Nachweis im iOS-Simulator.

### Manifest (`dienst.py`)

- `name` und `short_name` sind der Titel des Events (`event_lesen(...)["titel"]`), unverändert und ungekürzt. Ein Rückfall ist nicht nötig: Der Titel eines Events ist Pflicht (`regeln.text_lesen(…, pflicht=True)`).
- `id` ist `/e/<schlüssel>` (je Event eine eigene App-Kennung), `start_url` bleibt `/e/<schlüssel>`, `scope` bleibt `/` (ein enger `scope` ließe auf dem iPhone beim Eventwechsel die App verlassen).
- `json_response` kodiert den Titel; Anführungszeichen, Umlaute und Emoji kommen unverfälscht an (`ensure_ascii` ist unerheblich, weil JSON sie beim Lesen zurückgibt).
- `Cache-Control: no-cache` bleibt; der Service Worker fasst `?manifest` nicht an. Das Manifest trägt deshalb auch dann den aktuellen Titel, wenn die Seite aus dem Vorrat kommt.

### Meta-Angabe und Start (`app.js`)

- `zeichnen()` setzt `apple-mobile-web-app-title` auf `plan.event.titel` (Rückfall, falls das Manifest nicht lädt; ohne Manifest gilt die Meta-Angabe, auch wenn sie erst nach dem Laden gesetzt wird, gemessen auf iOS 27.2). Bei einer Umbenennung gilt der neue Titel beim nächsten Zeichnen.
- Der Sprung beim Start entfällt vollständig, samt `sessionStorage` `paula.gestartet`. Die App startet immer im Event der Adresse (`start_url`).
- `paula.zuletzt` bleibt: `eventMerken()` schreibt ihn weiter, `eventVergessen()` räumt ihn weiter ab, die Infoseite liest ihn für „Zu deinen Events“.
- `index.html` bleibt als Vorlage bei „Paula plant“; Seiten ohne Event (`info.html`, `link.html`, `neu.html`, `betreiber.html`) tragen weder Meta-Angabe noch Manifest und bleiben unverändert; ihr `<title>` in der Datei ist „Paula plant“.

### Messung (iOS-Simulator, 16.12.2026, iOS 27.2 und 26.5)

`short_name` des Manifests gewinnt gegen Meta-Angabe, `name` und `<title>`. Das Manifest wird einmal beim Laden der Seite geholt; ein später geänderter `href` wirkt nicht. Mehrere Symbole bei gleicher `id` bestehen nebeneinander, jedes mit eigenem Speicher. Lange Titel erscheinen im Vorschlag vollständig und unter dem Symbol nach etwa 14 Zeichen mit „…“ gekürzt.

### Bekannte Grenzen

- Android ist ungemessen; belegt sind nur Dokumentation und Chromium-Quelltext (die `id` bestimmt die App; eine `id` je Event verhindert, dass Chrome beim Öffnen eines anderen Events ein vorhandenes Symbol umbenennt).
- Lange Titel werden unter dem Symbol nach etwa 14 Zeichen gekürzt.
- Wird das Event umbenannt, während die Seite offen ist, gilt der neue Titel als Vorschlag beim Ablegen erst nach erneutem Laden der Seite (iOS holt das Manifest nur beim Laden).
- Schon abgelegte „Paula“-Symbole bleiben, behalten ihren Namen und öffnen fest das Event, aus dem sie entstanden.
- Auf dem iPhone hat jedes Symbol seinen eigenen Speicher: Jedes neue Symbol fragt einmal nach dem Namen und braucht Erinnerungen eigens eingeschaltet.

### Texte

Verbindlich nach Entscheidung des Product Owners (Issue #59). Die Schlüssel gibt es schon (außer Notiz 12); es ändert sich der Wortlaut. Alle anderen Texte bleiben unverändert.

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.installhinweis.titel` | Dieses Event als App | This event as an app |
| `app.installhinweis.android` | Das Event liegt dann mit seinem Namen auf dem Startbildschirm und öffnet sich ohne Adresszeile. | The event then sits on the home screen under its own name and opens without an address bar. |
| `app.installieren.klein` | Dieses Event auf den Startbildschirm legen | Put this event on the home screen |
| `app.installieren.text` | Das Event liegt dann wie eine App auf dem Startbildschirm und öffnet sich ohne Adresszeile. | The event then sits on the home screen like an app and opens without an address bar. |
| `app.installieren.iphone.text` | Das Event liegt dann wie eine App auf dem Home-Bildschirm. | The event then sits on the Home Screen like an app. |
| `app.erinnerungen.iphone` | Auf dem iPhone kommen Erinnerungen nur an, wenn dieses Event auf dem Home-Bildschirm liegt. | On an iPhone, reminders only arrive once this event is on the Home Screen. |
| `app.info.schritt.3` | Leg das Event auf den Startbildschirm; dann öffnet es sich wie eine App. | Put the event on your home screen; it then opens like an app. |
| `app.notiz.12.satz` | Ein Event auf dem Startbildschirm trägt jetzt seinen eigenen Namen. | An event on the home screen now carries its own name. |
| `app.notiz.12.punkt.1` | Jedes Symbol öffnet genau sein Event; mehrere Events liegen nebeneinander. | Each icon opens exactly its event; several events sit side by side. |
| `app.notiz.12.punkt.2` | Ein Symbol „Paula“, das schon da ist, bleibt. Für den neuen Namen lege das Event neu ab. | A “Paula” icon that is already there stays. For the new name, add the event again. |

Die Notiz 12 gehört zu dieser Auslieferung (eine Notiz je Auslieferung, Regel aus #24). `tests/notizen_stand.json` bekommt einen neuen Schlüssel (der Stand der App nach dieser Änderung) mit dem Wert 12, angehängt; die früheren Einträge bleiben. Wird vor der Auslieferung eine andere Notiz 12 vergeben, rückt diese Notiz auf die nächste freie Nummer.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-12 und AC-13, dort Nachweis im Simulator bzw. Durchsicht der Doku) ist durch einen automatischen Test belegt
- [ ] Der Nachweis im iOS-Simulator mit Bild liegt unter `docs/artifacts/event-name-startbildschirm/` (AC-12)
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (die vorhandenen Tests laufen grün, besonders „Ohne Netz, installierbar“ und die Infoseite)

## Test Plan

### Automated Tests (TDD RED)

Manifest in `tests/test_dienst.py`, Oberfläche im neuen Abschnitt „Name des Events auf dem Startbildschirm (Issue #59)“ von `tests/test_oberflaeche.py`, Wortlaut in `tests/test_auslieferung.py`. Alle Beispiele nutzen erfundene Daten (Event „Weihnachtstage“, zweites Event „Gartenfest“, Ida, Karl) und erfundene Titel mit Sonderzeichen.

- [ ] Test 1: GIVEN zwei Events „Weihnachtstage“ und „Gartenfest“ WHEN beide Manifeste abgerufen werden THEN haben sie verschiedene `name`, `short_name` und `id`, aber gleichen `scope` `/`.
- [ ] Test 2: GIVEN ein Event wird umbenannt WHEN das Manifest erneut abgerufen wird THEN trägt es den neuen Titel.
- [ ] Test 3: GIVEN die installierte App (`standalone`) mit zuletzt geöffnetem „Gartenfest“ WHEN die Adresse von „Weihnachtstage“ geöffnet wird THEN bleibt sie in „Weihnachtstage“.
- [ ] Test 4: GIVEN ein Event WHEN die Seite gezeichnet ist THEN trägt `apple-mobile-web-app-title` den Titel, auch aus dem Vorrat und nach Umbenennung nach dem Neuladen.

## Acceptance Criteria

### A. Manifest

- **AC-1 (Manifest je Event):** GIVEN zwei Events „Weihnachtstage“ und „Gartenfest“ WHEN `/e/<s>?manifest` für beide abgerufen wird THEN lauten `name` und `short_name` je Event genau auf dessen Titel, `id` ist `/e/<s>` des jeweiligen Events (also verschieden), `start_url` ist `/e/<s>`, `scope` ist bei beiden `/`, und `display` bleibt `standalone`. Test: `tests/test_dienst.py::test_installierbare_app_startet_im_event` (angepasst) und neuer Test für zwei Events.
- **AC-2 (Umbenennung):** GIVEN ein Event hat das Manifest geliefert WHEN es umbenannt wird und das Manifest erneut abgerufen wird THEN trägt es den neuen Titel in `name` und `short_name`, ohne dass der Vorrat des Service Workers etwas ändert. Test: `tests/test_dienst.py` (neuer Test) und `tests/test_oberflaeche.py` (Adresse `?manifest` geht ins Netz, nicht in den Vorrat).
- **AC-3 (Sonderzeichen):** GIVEN ein Event mit dem Titel `Omas „Runder“ 70.: Fête & 🎉` WHEN das Manifest abgerufen wird THEN stehen Anführungszeichen, Umlaute und Emoji unverfälscht in `name` und `short_name`. Test: `tests/test_dienst.py` (neuer Test, erfundener Titel).

### B. Meta-Angabe

- **AC-4 (Meta-Angabe trägt den Titel):** GIVEN ein Event „Weihnachtstage“ WHEN die Seite gezeichnet ist THEN hat `apple-mobile-web-app-title` den Wert „Weihnachtstage“; kommt die Seite aus dem Vorrat des Service Workers (Seite offline geöffnet) gilt dasselbe; nach Umbenennung und Neuladen trägt sie den neuen Titel. Test: `tests/test_oberflaeche.py::test_meta_angabe_traegt_den_titel_des_events`.
- **AC-5 (Seiten ohne Event):** GIVEN die Seiten ohne Event (`info.html`, `link.html`, `neu.html`, `betreiber.html`) und die Vorlage `index.html` WHEN ihr Quelltext gelesen wird THEN steht in jeder `<title>Paula plant</title>`, `index.html` trägt als Vorlage die Meta-Angabe „Paula plant“, und keine der vier Seiten ohne Event verweist auf ein Manifest; eine Adresse mit unbekanntem Event liefert unter `?manifest` weiter 404. Test: `tests/test_auslieferung.py` (neuer Test) und der bestehende Manifest-Test in `tests/test_dienst.py`.

### C. Start als App

- **AC-6 (Bleibt im Event der Adresse):** GIVEN die installierte App (`standalone`), zuletzt war „Gartenfest“ offen WHEN die Adresse von „Weihnachtstage“ als `start_url` geöffnet wird THEN zeigt `#titel` „Weihnachtstage“ und die Adresse bleibt `/e/<schlüssel von Weihnachtstage>`; `sessionStorage` enthält kein `paula.gestartet` mehr. Test: `tests/test_oberflaeche.py::test_installierte_app_bleibt_im_event_der_adresse` (ersetzt `test_installierte_app_springt_in_das_zuletzt_geoeffnete_event`).
- **AC-7 (Infoseite-Startknopf):** GIVEN ein Gerät, das „Gartenfest“ zuletzt geöffnet hat (`paula.events`, `paula.zuletzt`) WHEN die Infoseite geöffnet wird THEN führt „Zu deinen Events“ weiter in „Gartenfest“ (`/e/<schlüssel>`); `paula.zuletzt` wird beim Öffnen eines Events weiter geschrieben. Test: bestehende Tests der Infoseite in `tests/test_oberflaeche.py` bleiben grün, dazu eine Prüfung von `paula.zuletzt`.

### D. Texte, Notiz und Stand

- **AC-8 (Wortlaut der Texte):** GIVEN beide Kataloge WHEN die Texte gelesen werden THEN haben `texte_de.py` und `texte_en.py` dieselben Schlüssel, die sieben geänderten Schlüssel der Tabelle haben genau den dortigen Wortlaut, und die Wortlaut-Tests zu #26 (`app.installhinweis.…`, `app.installieren.…`) prüfen den neuen Wortlaut. Test: `tests/test_auslieferung.py` (neue und angepasste Wortlaut-Tests).
- **AC-9 (Notiz 12):** GIVEN die Kataloge WHEN geprüft THEN hat Notiz 12 in beiden Sprachen den Wortlaut der Tabelle (ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), und die Notiznummern laufen lückenlos 1 bis 12. Test: neuer Wortlaut-Test in `tests/test_auslieferung.py` und `test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig`.
- **AC-10 (Stand):** GIVEN `tests/notizen_stand.json` WHEN der Stand geprüft wird THEN ist der letzte Schlüssel `STAND_DER_APP` mit dem Wert 12 und der Stand von Notiz 11 steht unverändert davor. Test: `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.
- **AC-11 (Notiz erscheint):** GIVEN eine Person, die die App mit Stand 11 kennt WHEN die neue Version geladen ist THEN zeigt der Hinweis „Neue Version“ die Notiz 12 mit Satz und beiden Punkten in der Sprache der Person. Test: `tests/test_oberflaeche.py` (Muster Abschnitt „Neue Version“, erfundene Versionswörter).

### E. Nachweis und Doku

- **AC-12 (Nachweis im iOS-Simulator):** GIVEN zwei erfundene Events auf einem Simulator-iPhone WHEN beide über „Zum Home-Bildschirm“ abgelegt werden THEN schlägt iOS als Namen den jeweiligen Titel vor (nicht „Paula“), zwei Symbole liegen nebeneinander und jedes öffnet sein Event; ein Bild je Schritt liegt unter `docs/artifacts/event-name-startbildschirm/`. Prüfung: Claude spielt den Ablauf im Simulator mit dem auszuliefernden Stand durch und legt die Bilder ab (kein Test in der Testreihe, keine Aktion auf echten Geräten).
- **AC-13 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` gelesen wird THEN steht im Abschnitt „Installierbar“ nicht mehr „eine App, nicht eine je Event“, sondern: `id` und Name je Event, `scope` `/`, Meta-Angabe als Rückfall, kein Sprung beim Start, `paula.zuletzt` bleibt für die Infoseite, die Messergebnisse (Reihenfolge `short_name` vor Meta-Angabe, Manifest einmal beim Laden, eigener Speicher je Symbol) und die bekannten Grenzen. Prüfung: Durchsicht durch Claude vor der Auslieferung.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung nutzt die vorhandene Technik (Manifest je Event, Meta-Angabe) und führt nichts Neues ein. Festgelegt in dieser Spec: ein Symbol je Event mit eigener `id` und eigenem Namen; `scope` bleibt `/`, weil ein enger `scope` auf dem iPhone beim Eventwechsel die App verlässt (gemessen); der Sprung ins zuletzt geöffnete Event entfällt, weil er einem Symbol mit Event-Namen widerspricht. Das kippt die Aussage „eine App, nicht eine je Event“ in `docs/umsetzung.md`, die dort nachgezogen wird. Verworfen: Variante B (nur Name, Sprung bleibt), `id` `/` behalten (Android könnte das vorhandene Symbol umbenennen) und `scope` je Event.

## Changelog

- 2026-12-16: Initial spec created
