---
entity_id: infoseite-was-ist-paula
type: feature
created: 2026-12-08
updated: 2026-12-08
status: draft
workflow: infoseite-was-ist-paula
version: "1.0"
tags: [infoseite, startseite, textkatalog, bilder, oberflaeche]
---

# Infoseite „Was ist Paula?“ als Startseite (Issue #40)

## Approval

- [ ] Approved

## Purpose

Wer nur die Adresse des Planers aufruft, sieht heute eine Weiterleitung auf „Link verloren?“ und erfährt nicht, was Paula ist. Die Startseite `/` wird deshalb zu einer offenen Infoseite in einfacher Sprache (Deutsch und Englisch): was Paula ist, neun Grundprinzipien, vier Bilder aus einem erfundenen Beispiel-Event zum Blättern, drei Beispiel-Gespräche mit Claude als Sprechblasen und die ersten Schritte. „Link verloren?“ bleibt unter `/link` und ist oben und unten auf der Seite verlinkt.

Entscheidungen des Product Owners vom 8.12.2026 (Rückfrage): Ort ist die Startseite `/`; Umfang mit Bildern und zwei bis drei Gesprächen, kürzer als bei Frieda; wer auf dem Gerät schon Events geöffnet hat, sieht trotzdem die Infoseite, oben mit dem Knopf „Zu deinen Events“. Der Entwurf der Seite liegt unter `docs/artifacts/infoseite-was-ist-paula/` (Artefakt, Wortlaute DE/EN im Skript-Objekt `T`); die Freigabe dieser Spec gilt zugleich für den Entwurf. Der Probe-Kasten „Entwurf“ oben im Entwurf gehört nicht zur echten Seite. Vorbild: „Was ist Frieda?“ (`henemm/frieda-reist` #436, #440).

Kontext und festgelegter technischer Ansatz: `docs/context/infoseite-was-ist-paula.md`.

## Source

- **File:** `paula/dienst.py`, `paula/web/info.html`, `paula/web/info.js`, `paula/web/seite.js`, `paula/web/app.css`, `paula/texte_de.py`, `paula/texte_en.py`, `werkzeuge/infobilder.py`
- **Identifier:** in `dienst.py` `wurzel_seite` (liefert die Seite statt `HTTPFound("/link")`) und `_DATEI_ARTEN` (neu `.webp`); neu `info.html`, `info.js`; in `seite.js` neu eine Funktion am Dateiende (Sprachwahl per `?sprache=`); in `app.css` neuer Abschnitt „Infoseite“ am Dateiende; Schlüssel `app.info.*` und Notiz 6

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/dienst.py` `link_seite`, `_SEITE_KOEPFE`, `app_datei` | module | Muster für die Auslieferung (FileResponse mit strengen Köpfen); Bilder gehen über `app_datei` unter `/app/info/…` |
| `paula/web/link.html`, `link.js`, `seite.js` | module | Vorlage für Seiten ohne Event (Gerüst ohne Texte, Texte aus `/api/texte/<sprache>`, `te()`, `t()`); `texteLaden()` bleibt unverändert |
| `paula/web/app.css` Abschnitt „Seiten ohne Event“ (`.blatt`, `.blatt-karte`), Schriften unter `paula/web/schriften` | module | Gestaltung und Schriften der Seite; der neue Abschnitt „Infoseite“ ergänzt nur Galerie, Sprechblasen, Prinzipien und Fuß |
| `paula/web/app.js` Schlüssel `paula.zuletzt` (Schlüssel des zuletzt geöffneten Events) und `paula.events` (Liste von `{s, titel, von, bis}`) | module | Nur gelesen für „Zu deinen Events“; `app.js` bleibt unverändert |
| `paula/web/app.js` Schlüssel `paula.installhinweis` | module | Nur Befund: Der Merker des Installationshinweises (nicht `paula.tipp`, der in der Probe stand); das Aufnahmewerkzeug setzt ihn auf `1`, damit kein Hinweis im Bild steht |
| `paula/web/sw.js` | module | Unverändert: `/` läuft nie über den Vorrat (nur `/e/`, `/app/`, `/api/texte/`); die Bilder liegen nicht in `DATEIEN` |
| `paula/dienst.py` `_stand_der_app()` | module | Die Prüfsumme umfasst alles unter `paula/web/` (auch `info/`) und beide Kataloge; die Änderung bringt einen neuen Stand und braucht deshalb Notiz 6 und einen Eintrag in `tests/notizen_stand.json` (Regel aus #24) |
| `tests/beispiel.py` | tests | Erfundenes Beispiel-Event „Weihnachtstage“ (Ida, Karl, Tom, Lea) für die Bilder und für die Tests |
| `tests/test_auslieferung.py`, `tests/test_oberflaeche.py`, `tests/test_dienst.py` | tests | Muster `axe(seite, regel)`, `kein_seitliches_rollen`, Katalogvergleich, Notiz- und Stand-Tests |
| Playwright (Python, Chromium) | Werkzeug | Schon für die Tests im Einsatz; kein neues Paket |
| Issue #39 (`/neu`) | Abstimmung | Ändert parallel `seite.js`, `app.css`, beide Kataloge (nur anhängen); fasst `GET /` nicht an; wer später ausliefert, gleicht ab |
| Keine neuen Bibliotheken | – | – |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/dienst.py` | MODIFY | `wurzel_seite` liefert `info.html` mit `_SEITE_KOEPFE`; `_DATEI_ARTEN` bekommt `".webp": "image/webp"` (ca. 5 Zeilen) |
| `paula/web/info.html` | CREATE | Gerüst ohne Texte, `meta robots noindex`, kein `style=`, kein fremder Verweis (ca. 40 Zeilen) |
| `paula/web/info.js` | CREATE | Baut die Seite aus `app.info.*`, Knopf „Zu deinen Events“, Galerie, Sprechblasen, Umschalter (ca. 120 Zeilen) |
| `paula/web/info/<name>-<sprache>.webp` | CREATE | Acht Bilder (`wer`, `tag`, `zeitraum`, `eintrag` je `de` und `en`), erzeugt, nicht von Hand |
| `werkzeuge/infobilder.py` | CREATE | Erzeugt die Bilder aus dem Beispiel-Event (ca. 110 Zeilen) |
| `paula/web/seite.js` | MODIFY | Neue Funktion am Dateiende für die Sprachwahl per `?sprache=`; bestehende Funktionen bleiben (ca. 12 Zeilen) |
| `paula/web/app.css` | MODIFY | Neuer Abschnitt „Infoseite“ am Dateiende (ca. 60 Zeilen) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Schlüssel `app.info.*` und Notiz 6 je Katalog (je ca. 75 Zeilen) |
| `tests/notizen_stand.json` | MODIFY | Neuer Stand der App mit Notiznummer 6 (angehängt) |
| `tests/test_auslieferung.py` | MODIFY | Test der Seite `/` (der bestehende Test erwartet `/` → 302 `/link` und wird angepasst), Kataloge, Bilder, Notiz 6 |
| `tests/test_oberflaeche.py` | MODIFY | Neuer Abschnitt „Infoseite (Issue #40)“ |
| `docs/umsetzung.md` | MODIFY | Neuer Abschnitt „Infoseite „Was ist Paula?“ (Issue #40)“, Tabellenzeile `GET /`, Zeile in der Paketliste |
| `docs/produkt.md` | MODIFY | Satz „Seite „Link verloren?“, die auch erscheint, wenn man nur die Adresse des Planers aufruft“ stimmt nicht mehr; neu: Infoseite unter `/`, „Link verloren?“ unter `/link` und von dort verlinkt |
| `paula/web/app.js`, `paula/web/sw.js`, `paula/web/link.html`, `paula/web/link.js`, `CLAUDE.md` | unverändert | – |

### Estimated Changes

- Files: 6 App-Dateien (die zwei Kataloge als Paar, ohne die Bilder), 1 Werkzeug, 8 Bilder, 3 Testdateien/Datendateien, 2 Doku-Dateien. Über dem Richtwert von 4 bis 5 Dateien; alles gehört zu einer Seite (Auslieferung, Gerüst, Texte, Bilder, Werkzeug) und lässt sich nicht sinnvoll abtrennen.
- LoC: ca. +240 App-Code und Werkzeug, ca. +150 Katalog (Texte), ca. +300 Tests (innerhalb des Limits für Code von ±250; die Texte der Kataloge sind Daten)
- Bilder: ca. 8 WebP-Dateien, einige hundert KB zusammen, Obergrenze 600 KB
- Risiko: mittel. Jede Person, die die blanke Adresse öffnet, sieht künftig die Infoseite statt „Link verloren?“. Alte Links auf `/link` und `/e/…` bleiben.

### Nicht im Umfang

- Verweis auf `/neu` und Knopf „Eigenes Event anlegen“ (Issue #39 ist noch nicht ausgeliefert; siehe Known Limitations).
- Änderungen an der App (`app.js`), am Service Worker oder an `/link`.
- Dunkle Bilder (die Bilder sind nur hell; die Seite selbst folgt dem Gerät hell und dunkel).
- Statistik darüber, wer die Seite aufruft.
- Weitere Sprachen als Deutsch und Englisch.

## Implementation Details

### Reihenfolge

Texte und Notiz 6 (beide Kataloge) → Tests (TDD RED) → `dienst.py`, `info.html`, `info.js`, `seite.js`, `app.css` → `werkzeuge/infobilder.py` und Bilder erzeugen → `tests/notizen_stand.json` (zuletzt, weil der Stand von allen Dateien unter `paula/web/` abhängt; die Fehlermeldung des Stand-Tests nennt den einzutragenden Wert) → Doku → ganze Testreihe.

### Auslieferung

- `GET /` antwortet 200 mit `info.html` und `_SEITE_KOEPFE` (Content-Security-Policy `default-src 'self'; img-src 'self' data:`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, `Cache-Control: no-cache`); `info.html` enthält `<meta name="robots" content="noindex">`. Es gibt keine Weiterleitung mehr. `GET /link` bleibt unverändert.
- Skript und Bilder gehen über `app_datei`: `/app/info.js`, `/app/info/<name>-<sprache>.webp`. `_DATEI_ARTEN` bekommt `".webp": "image/webp"`; das Bild kommt mit `Content-Type: image/webp`, `X-Content-Type-Options: nosniff`, `Cache-Control: no-cache`. Der Service Worker bevorratet die Bilder nicht; beim Aufruf ohne Netz zeigt `/` die gewohnte Browserseite.

### Sprache (`seite.js`, neue Funktion am Dateiende)

Eine neue exportierte Funktion (Name beim Bau, z. B. `texteLadenMitWahl()`) liest `?sprache=` aus der Adresse. Ist der Wert `de` oder `en`, gilt er; sonst die Browsersprache wie in `texteLaden()` (Deutsch, wenn keine passt). Sie lädt `/api/texte/<sprache>`, setzt `documentElement.lang` und `document.title` (`t('info.titel')`) und gibt die Sprache zurück. Bestehende Funktionen (`texteLaden` u. a.) bleiben unverändert, damit die parallele Arbeit an #39 nicht kollidiert. Der Umschalter im Fuß besteht aus zwei Links `?sprache=de` und `?sprache=en`; der Link der gerade gewählten Sprache trägt `aria-current="true"`. Ein Link ändert die Adresse und lädt die Seite neu (kein Skript-Umschalten).

### Aufbau der Seite (`info.js`, Gerüst `info.html`)

Reihenfolge, alle Texte über `te('info.…')` und `textContent`, nie im Code:

1. **Kopf:** Symbol, Name „Paula plant“ (bestehender Schlüssel `app.name`) und rechts der Verweis `app.info.link` („Link verloren?“) auf `/link`.
2. **Karte „Titel“:** Überschrift `h1` (`app.info.titel`), Einleitung (`app.info.lead`), Knopf `app.info.zu` („Zu deinen Events“, nur für Wiederkehrende, siehe unten) und der Hinweis `app.info.kein_link` („kein Link“).
3. **Karte „So funktioniert Paula“** (`h2`): neun Prinzipien aus `app.info.prinzip.<n>.titel` und `.text` (n = 1 bis 9) als Kacheln (Raster, am Handy eine Spalte).
4. **Karte „So sieht Paula aus“** (`h2`): Einleitung `app.info.bilder.ein`, Galerie mit vier Bildern (Reihenfolge `wer`, `tag`, `zeitraum`, `eintrag`), je `<figure>` mit `<img>` (`alt` und `figcaption` aus `app.info.bild.<name>`; `loading="lazy"`; feste Seitenverhältnisse, damit nichts springt) und darunter die Knöpfe `‹` und `›` (zugängliche Namen `app.info.bild.zurueck`, `app.info.bild.vor`) sowie der Zähler `app.info.bild.zaehler` („Bild {i} von {n}“). Die Galerie ist ein waagerecht blätterbares Fenster mit Einrasten (`scroll-snap`), per Tastatur fokussierbar; Pfeiltasten links und rechts blättern um ein Bild; die Knöpfe blättern um ein Bild; der Zähler folgt dem Blättern. Das Bild einer Sprache heißt `/app/info/<name>-<sprache>.webp`.
5. **Karte „Beispiele aus dem Gespräch mit Claude“** (`h2`): Einleitung `app.info.gespraeche.ein`, drei Gespräche (`heute`, `eintragen`, `offen`) mit Überschrift `h3` (`app.info.gespraech.<name>.titel`), Sprechblasen im Wechsel: Zeile 1 und 3 die Person (`.blase.person`, rechts, Etikett aus `app.info.gespraech.<name>.person`), Zeile 2 und 4 Claude (`.blase.claude`, links, Etikett `app.info.gespraech.claude`). Die Gespräche „heute“ und „eintragen“ haben vier Zeilen (`.1` bis `.4`), „offen“ hat zwei (`.1`, `.2`).
6. **Karte „So fängst du an“** (`h2`): nummerierte Liste (`<ol>`) aus `app.info.schritt.1` bis `.4`.
7. **Fuß:** Verweis `app.info.link` auf `/link` und der Sprachumschalter (Beschriftung `app.info.sprache`, Links „Deutsch“ und „English“ aus `app.info.sprache.de` und `app.info.sprache.en`, in beiden Katalogen gleich).

Die Seite hat genau eine `h1`, danach `h2` je Karte und `h3` für Prinzip- und Gesprächsüberschriften. Zwischen den Karten steht eine Spalte bis 680 px Breite; am Handy dieselbe Reihenfolge, kein seitliches Rollen der Seite (die Galerie rollt in sich).

### „Zu deinen Events“

`info.js` liest in `try/catch` `localStorage['paula.zuletzt']` (Schlüssel des zuletzt geöffneten Events) und `localStorage['paula.events']` (JSON-Liste mit Einträgen `{s, titel, von, bis}`). Der Knopf (`a.btn`, Ziel `/e/<schlüssel>`, `encodeURIComponent`) erscheint nur, wenn `paula.zuletzt` ein Text ist und die Liste einen Eintrag mit diesem `s` enthält. Sonst bleibt der Knopf verborgen (`hidden`). Wirft das Lesen oder ist der Inhalt kaputt, gilt das Gerät als unbekannt, ohne Skriptfehler. Kein Dienstaufruf. Die Infoseite selbst ändert nichts im Speicher.

### Textschlüssel

Alle Schlüssel in beiden Katalogen, dieselben Schlüssel; Wortlaut Deutsch und Englisch wie im Entwurf (`docs/artifacts/infoseite-was-ist-paula/index.html`, Objekt `T`, dort `de` und `en`), mit „Titel/Text“ der Prinzipien und Gespräche unverändert übernommen:

| Schlüssel | Inhalt (Entwurf `T`) |
|---|---|
| `app.info.titel` | `titel` („Was ist Paula?“ / “What is Paula?”); auch Titel der Seite im Tab |
| `app.info.lead` | `lead` |
| `app.info.zu` | `zu` („Zu deinen Events“ / “To your events”) |
| `app.info.kein_link` | `kein_link` |
| `app.info.link` | `link` („Link verloren?“ / “Lost your link?”) |
| `app.info.prinzipien` | `prinzipien` (Überschrift der Karte) |
| `app.info.prinzip.<n>.titel`, `app.info.prinzip.<n>.text` | `p[n-1]` (n = 1 bis 9): Ein Plan je Event, Ein Link statt Konto, „Wer bist du?“, Tage als Spalten, Möglichst bald, Abhaken auch ohne Netz, Im eigenen Kalender, Erinnerungen, Mit Claude verbinden |
| `app.info.bilder` | `bilder` (Überschrift „So sieht Paula aus“) |
| `app.info.bilder.ein` | `bilder_ein` |
| `app.info.bild.wer`, `.tag`, `.zeitraum`, `.eintrag` | `b[…]`: Bildunterschrift und Alternativtext je Bild |
| `app.info.bild.zaehler` | `zaehler` („Bild {i} von {n}“ / “Picture {i} of {n}”) |
| `app.info.bild.zurueck`, `app.info.bild.vor` | zugängliche Namen der Knöpfe ‹ und › („Voriges Bild“, „Nächstes Bild“ / “Previous picture”, “Next picture”) |
| `app.info.gespraeche` | `gespraeche` (Überschrift der Karte) |
| `app.info.gespraeche.ein` | `gespraeche_ein` |
| `app.info.gespraech.heute.titel`, `.person`, `.1` bis `.4` | `g[0]`: „Was steht heute an?“, Ida |
| `app.info.gespraech.eintragen.titel`, `.person`, `.1` bis `.4` | `g[1]`: „Etwas eintragen“, Tom |
| `app.info.gespraech.offen.titel`, `.person`, `.1`, `.2` | `g[2]`: „Was ist noch offen?“, Karl |
| `app.info.gespraech.claude` | Sprecher-Etikett „Claude“ (in beiden Katalogen gleich) |
| `app.info.schritte` | `schritte` (Überschrift „So fängst du an“) |
| `app.info.schritt.1` bis `app.info.schritt.4` | `s[0..3]` |
| `app.info.sprache`, `app.info.sprache.de`, `app.info.sprache.en` | `sprache` („Sprache“ / “Language”), „Deutsch“, „English“ |
| `app.notiz.6.satz`, `app.notiz.6.punkt.1`, `app.notiz.6.punkt.2` | Notiz 6, Wortlaut siehe unten |

Die Texte nennen nur erfundene Personen (Ida, Karl, Tom, Lea) und Daten des Beispiel-Events. Bildunterschriften und Gespräche stehen nur in den Katalogen, nicht in `info.js`. Der Schlüssel `app.info.link` wird für Kopf und Fuß benutzt.

Notiz 6 (eine Notiz je Auslieferung, Regel aus #24; ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`):

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.notiz.6.satz` | Die Startseite von Paula plant erklärt jetzt, was Paula ist. | The start page of Paula plant now explains what Paula is. |
| `app.notiz.6.punkt.1` | Mit Bildern, Beispielen aus Gesprächen mit Claude und den ersten Schritten, auf Deutsch und Englisch. | With pictures, examples from conversations with Claude and the first steps, in German and English. |
| `app.notiz.6.punkt.2` | „Link verloren?“ findest du dort oben und unten. | You will find “Lost your link?” there, at the top and at the bottom. |

`tests/notizen_stand.json` bekommt einen neuen Schlüssel (der Stand der App nach dieser Änderung) mit dem Wert 6, angehängt. Die vorhandenen Stände 1 bis 5 bleiben unverändert. Wird vor der Auslieferung eine andere Notiz 6 durch #39 vergeben, rückt diese Notiz auf die nächste freie Nummer (Abgleich beim Zusammenführen).

### Bilder (`werkzeuge/infobilder.py`)

Aufruf: `python werkzeuge/infobilder.py` (kein Argument nötig; Ziel `paula/web/info/`). Das Werkzeug ersetzt die Probe `docs/artifacts/infoseite-was-ist-paula/probeaufnahme.py` und arbeitet so:

- Je Sprache (`de`, `en`) startet es den Dienst im Speicher mit dem Beispiel-Event aus `tests/beispiel.py` (wie die Tests; keine Datei, keine Mail, kein echtes Event) und nimmt vier Ansichten auf: `wer` (Dialog „Wer bist du?“, noch keine Person), `tag` (Ida gewählt, der Tag), `zeitraum` („Möglichst bald“), `eintrag` (Eintrag „Kartoffelsalat vorbereiten“ geöffnet, mit Notiz und Unterpunkten). Die Person wird wie in der App über „Wer bist du?“ bzw. den gemerkten Schlüssel gewählt.
- Chromium, Fenster 390 × 700 CSS-Pixel, Faktor 1,5, nur hell. Deutsch: Locale `de-DE`, Zeitzone `Europe/Berlin`, Event-Sprache `de`. Englisch: Locale `en-GB`, Event-Sprache `en` (das Beispiel-Event wird in der Sprache angelegt oder die Person der Sprache angepasst, damit die Oberfläche englisch ist).
- Die Uhr steht fest auf den zweiten Tag des Events um 10:00 (`d["heute"]`, wie in der Probe), damit „heute“, die Frist und die Tagesansicht in jeder Aufnahme dieselben sind.
- Der Merker `paula.installhinweis` wird mit dem Wert `1` gesetzt (Schlüssel aus `app.js`), damit kein Installationshinweis im Bild steht. Fremde Anfragen sind gesperrt.
- Wiederholbarkeit: Die Verlaufszeile im geöffneten Eintrag („Angelegt, …“) zeigt die echte Anlagezeit des Beispiel-Events und würde sich bei jedem Lauf ändern. Das Werkzeug blendet sie vor der Aufnahme aus (per eingefügtem Gestaltungs-Eintrag über Seiten-Skript, der Selektor kommt beim Bau aus `app.js`) oder stellt die Anlagezeit des Beispiel-Events auf einen festen Wert. Gleiches gilt für alles andere, was von der Echtzeit abhängt; ein Lauf zeigt in den Bildern nie die Uhrzeit des Laufs.
- Ausgabe: PNG im Browser per `canvas.toDataURL('image/webp', Qualität)` nach WebP gewandelt, geschrieben als `paula/web/info/<name>-<sprache>.webp`. Keine neue Bibliothek (kein Pillow). Breite 585 Pixel (390 × 1,5), Höhe 1050.
- Nur erfundene Daten; Bilder kommen aus dem Beispiel-Event, nie aus einem echten Event.

### Gestaltung, Zugänglichkeit

- `app.css`: neuer Abschnitt „Infoseite“ am Dateiende; wiederverwendet die Bausteine aus „Seiten ohne Event“ (`.blatt`, `.blatt-karte`) und nur vorhandene Farbvariablen (hell und dunkel nach `docs/design.md`); kein `style=` im HTML, kein Fremdverweis.
- Knöpfe und Umschalter-Links mindestens 44 px hoch; der Fokus ist sichtbar; Sprechblasen mit Sprecher-Etikett (nicht nur Farbe, nicht nur Seite); das Bild-Blättern achtet auf `prefers-reduced-motion` (kein weiches Rollen dann).
- Die Seite deklariert ihre Sprache (`<html lang>`) nach der gewählten Sprache; die Titelzeile des Tabs ist `app.info.titel`.

## Expected Behavior

- **Input:** Aufruf von `GET /`, mit oder ohne `?sprache=de|en`, mit oder ohne gemerkte Events im Gerät.
- **Output:** Die Infoseite in der gewählten Sprache (`?sprache=` vor Browsersprache, sonst Deutsch); Knopf „Zu deinen Events“ nur, wenn das Gerät ein Event kennt und `paula.zuletzt` in `paula.events` steht, mit Ziel `/e/<schlüssel>`; vier Bilder zum Blättern mit Zähler; drei Gespräche; vier Schritte; „Link verloren?“ oben und unten (Ziel `/link`).
- **Side effects:** Keine. Die Seite schreibt nichts ins Gerät, ruft keine Schnittstelle außer `/api/texte/<sprache>` auf und lädt nichts von fremden Servern.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-17, dort Abnahme von Hand) ist durch einen automatischen Test belegt
- [ ] Die Seite am Handy (Simulator oder Browser, 390 Pixel breit) hell und dunkel, auf Deutsch und Englisch, mit und ohne gemerktes Event als Nutzer durchgespielt ist (Bilder blättern, Umschalter, „Link verloren?“ oben und unten)
- [ ] Die acht Bilder von Hand durchgesehen sind: nur erfundene Daten, keine Uhrzeit des Laufs, kein Installationshinweis, richtige Sprache
- [ ] Keine bestehende Funktion ist kaputtgegangen (die vorhandenen Tests, besonders die Abschnitte der Seiten ohne Event, „Neue Version“ und „Ohne Netz, installierbar“, laufen grün; der Test, der `/` → 302 `/link` erwartete, ist angepasst)

## Test Plan

### Automated Tests (TDD RED)

Auslieferung und Kataloge in `tests/test_auslieferung.py`, Oberfläche im neuen Abschnitt „Infoseite (Issue #40)“ von `tests/test_oberflaeche.py`. Die Oberflächentests nutzen das Beispiel-Event (Fixture wie bei den Seiten ohne Event) und für „Wiederkehrende“ ein Init-Skript, das `paula.events` und `paula.zuletzt` setzt (erfundener Schlüssel, erfundener Titel).

- [ ] Test 1: GIVEN der laufende Dienst WHEN `GET /` ohne Weiterleitung aufgerufen wird THEN antwortet er 200 mit der Seite (verweist auf `/app/info.js`), den strengen Köpfen und `noindex`; `GET /link` antwortet unverändert 200.
- [ ] Test 2: GIVEN beide Kataloge WHEN die Schlüssel `app.info.*` verglichen werden THEN haben sie in beiden Sprachen dieselben Schlüssel (vollständig: 9 Prinzipien, 4 Bildunterschriften, 3 Gespräche, 4 Schritte, Notiz 6), und jeder in `info.js` benutzte Schlüssel steht in beiden.
- [ ] Test 3: GIVEN die acht Bilder WHEN `GET /app/info/<name>-<sprache>.webp` aufgerufen wird THEN antwortet der Dienst 200 mit `Content-Type: image/webp`, der Inhalt beginnt mit `RIFF` und enthält `WEBP`, und alle Bilder zusammen sind kleiner als 600 KB.
- [ ] Test 4: GIVEN ein Gerät ohne gemerktes Event WHEN die Seite auf Handybreite geöffnet wird THEN stehen Titel, neun Prinzipien, vier Bilder, drei Gespräche mit Sprechblasen links und rechts, vier Schritte und „Link verloren?“ oben und unten da, und es gibt keinen Knopf „Zu deinen Events“.
- [ ] Test 5: GIVEN ein Gerät mit gemerktem Event WHEN die Seite geöffnet wird THEN steht oben „Zu deinen Events“ mit Ziel `/e/<schlüssel>` des zuletzt geöffneten Events.
- [ ] Test 6: GIVEN die Seite WHEN `?sprache=en` aufgerufen wird (Browsersprache Deutsch) THEN ist sie englisch, und der Umschalter markiert „English“ mit `aria-current`.
- [ ] Test 7: GIVEN die Galerie WHEN „›“, „‹“ oder die Pfeiltasten benutzt werden THEN blättert sie um ein Bild, und der Zähler folgt.
- [ ] Test 8: GIVEN die Seite auf Handybreite (390 Pixel) WHEN sie in Deutsch und Englisch gezeichnet ist THEN rollt sie nicht seitlich, und axe meldet hell und dunkel keinen Verstoß gegen `color-contrast` und keinen schweren Verstoß.

## Acceptance Criteria

Alle Beispiele nutzen die erfundenen Daten des Beispiel-Events (Ida, Karl, Tom, Lea, „Weihnachtstage“).

### A. Auslieferung

- **AC-01 (Startseite):** GIVEN der laufende Dienst WHEN `GET /` (ohne Weiterleitung folgen) aufgerufen wird THEN antwortet er mit Status 200 (nicht 302), der Inhalt verweist auf `/app/info.js`, `Content-Security-Policy` enthält `default-src 'self'`, `Referrer-Policy` ist `no-referrer`, `X-Content-Type-Options` ist `nosniff`, und im HTML steht `<meta name="robots" content="noindex">`. Test: `tests/test_auslieferung.py::test_seiten_ohne_event_mit_strengen_koepfen` (angepasst: nimmt `/` in die Schleife der Seiten mit Skript auf und entfernt die Erwartung `302 /link`) und `tests/test_auslieferung.py::test_infoseite_wird_unter_der_startadresse_ausgeliefert`.
- **AC-02 (`/link` unverändert):** GIVEN der laufende Dienst WHEN `GET /link` aufgerufen wird THEN gilt weiter 200, `/app/link.js` und die strengen Köpfe; `link.html`, `link.js` und `POST /api/link` sind unverändert. Test: `tests/test_auslieferung.py::test_seiten_ohne_event_mit_strengen_koepfen`.
- **AC-03 (nichts Fremdes, Texte vorhanden):** GIVEN `info.html` und `info.js` WHEN sie geprüft werden THEN enthalten sie keine Adresse eines fremden Servers (`https?://` außer `www.w3.org`), kein `style=`, und jeder Schlüssel aus `te('…')`/`t('…')` steht in beiden Katalogen. Test: `tests/test_auslieferung.py::test_seiten_laden_nichts_fremdes_und_kennen_ihre_texte` (Dateiliste um `info.html` und `info.js` erweitert).
- **AC-04 (Bilder ausgeliefert):** GIVEN `paula/web/info/` WHEN `GET /app/info/<name>-<sprache>.webp` für `wer`, `tag`, `zeitraum`, `eintrag` in `de` und `en` aufgerufen wird THEN antwortet der Dienst jeweils mit 200 und `Content-Type: image/webp` (Köpfe `nosniff`, `no-cache`); der Inhalt beginnt mit `RIFF` und enthält `WEBP`; alle acht Bilder zusammen sind kleiner als 600 KB; Pfade außerhalb von `paula/web` und unbekannte Endungen liefert der Dienst weiter nicht aus (404). Test: `tests/test_auslieferung.py::test_infobilder_je_sprache_mit_richtigem_typ`.

### B. Texte, Notiz und Stand

- **AC-05 (Kataloge vollständig und gleichschlüsselig):** GIVEN beide Kataloge WHEN die Schlüssel `app.info.*` gelesen werden THEN gibt es in beiden dieselben Schlüssel (Tabelle „Textschlüssel“ vollständig: titel, lead, zu, kein_link, link, prinzipien, 9 Prinzipien je Titel und Text, bilder, bilder.ein, 4 Bildunterschriften, Zähler, die zwei Knopfnamen, gespraeche, gespraeche.ein, drei Gespräche mit Titel, Person und Zeilen, Sprecher `claude`, schritte, 4 Schritte, Sprache, Sprachnamen), kein Wert ist leer, der Wortlaut entspricht dem Entwurf (Stichproben: `app.info.titel`, `app.info.zu`, `app.info.link`, `app.info.gespraech.heute.1`), und kein sichtbarer Text steht im Code. Test: `tests/test_auslieferung.py::test_texte_der_infoseite_in_beiden_katalogen`.
- **AC-06 (Notiz 6 und Stand):** GIVEN die Kataloge und `tests/notizen_stand.json` WHEN sie geprüft werden THEN hat Notiz 6 in beiden Sprachen den Wortlaut der Tabelle (ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), die Notiznummern laufen lückenlos 1 bis 6, der letzte Eintrag der Datei ist der Stand der App mit dem Wert 6, und die Stände 1 bis 5 stehen unverändert davor. Test: `tests/test_auslieferung.py::test_wortlaut_der_notiz_zur_infoseite` und die bestehenden `tests/test_auslieferung.py::test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.

### C. Aufbau und Inhalt

- **AC-07 (Aufbau):** GIVEN ein Gerät ohne gemerktes Event, Browsersprache Deutsch, Handybreite WHEN `/` geöffnet ist THEN steht oben der Kopf „Paula plant“ mit dem Verweis „Link verloren?“ (Ziel `/link`), darunter genau eine `h1` „Was ist Paula?“ mit Einleitung und dem Hinweis auf den Link; danach in dieser Reihenfolge „So funktioniert Paula“ mit neun Kacheln, „So sieht Paula aus“ mit vier Bildern, „Beispiele aus dem Gespräch mit Claude“ mit drei Gesprächen, „So fängst du an“ als nummerierte Liste mit vier Schritten und der Fuß mit „Link verloren?“ (Ziel `/link`) und dem Sprachumschalter; es gibt keinen Knopf „Zu deinen Events“ und keinen Probe-Kasten „Entwurf“. Test: `tests/test_oberflaeche.py::test_infoseite_hat_den_aufbau`.
- **AC-08 (Sprechblasen):** GIVEN die Gespräche WHEN sie gezeichnet sind THEN steht in jedem Gespräch die erste und dritte Zeile als Sprechblase der Person rechts (`.blase.person`) mit dem Etikett des Sprechers (Ida, Tom bzw. Karl) und die zweite und vierte als Sprechblase von Claude links (`.blase.claude`) mit dem Etikett „Claude“; das Gespräch „Was ist noch offen?“ hat genau zwei Blasen, die anderen beiden vier; die Blasen der Person liegen rechts von denen von Claude (Lage per Begrenzungsrahmen). Test: `tests/test_oberflaeche.py::test_infoseite_gespraeche_als_sprechblasen`.
- **AC-09 (Bilder):** GIVEN die Galerie WHEN sie geladen ist THEN gibt es vier Bilder in der Reihenfolge `wer`, `tag`, `zeitraum`, `eintrag` mit Quelle `/app/info/<name>-de.webp` (in Englisch `-en.webp`), jedes mit nicht leerem `alt` (gleich der Bildunterschrift), alle sind geladen (`naturalWidth > 0`). Test: `tests/test_oberflaeche.py::test_infoseite_zeigt_vier_bilder_je_sprache`.

### D. Wiederkehrende

- **AC-10 (Knopf nur bei bekanntem Event):** GIVEN `localStorage` `paula.events` enthält zwei Events (erfundene Schlüssel `weihnacht` und `silvester`) und `paula.zuletzt` ist `silvester` WHEN `/` geöffnet wird THEN steht oben ein Knopf „Zu deinen Events“ mit Ziel `/e/silvester` (englisch: “To your events”); fehlt `paula.zuletzt`, steht er nicht in `paula.events`, ist `paula.events` kaputt (kein JSON) oder wirft das Lesen (per Init-Skript), dann gibt es keinen Knopf und keinen Skriptfehler; die Infoseite bleibt in allen Fällen die Seite (keine Weiterleitung). Test: `tests/test_oberflaeche.py::test_knopf_zu_deinen_events_nur_bei_bekanntem_event`.

### E. Sprache

- **AC-11 (`?sprache=` vor Browsersprache):** GIVEN Browsersprache Deutsch WHEN `/?sprache=en` geöffnet wird THEN ist die Seite englisch (`lang="en"`, Titel “What is Paula?”); GIVEN Browsersprache Englisch WHEN `/?sprache=de` THEN deutsch; GIVEN `/?sprache=fr` oder kein Parameter THEN gilt die Browsersprache (Deutsch, wenn keine der beiden). Test: `tests/test_oberflaeche.py::test_infoseite_sprache_per_adresse_vor_browsersprache`.
- **AC-12 (Umschalter):** GIVEN die Seite im Fuß WHEN sie gezeichnet ist THEN sind „Deutsch“ und „English“ Links (`a`) auf `?sprache=de` und `?sprache=en`, der Link der gewählten Sprache hat `aria-current="true"` (der andere nicht), beide sind mindestens 44 px hoch, und ein Tipp auf den anderen schaltet die ganze Seite um (Titel, Bildunterschriften, Gespräche, Schritte, Bilder `-en`). Test: `tests/test_oberflaeche.py::test_infoseite_umschalter_mit_aria_current`.

### F. Galerie

- **AC-13 (Galerie blättert):** GIVEN die Galerie auf Handybreite WHEN „›“ getippt wird THEN rollt sie zum nächsten Bild und der Zähler zeigt „Bild 2 von 4“ (englisch “Picture 2 of 4”); „‹“ geht zurück; bei Fokus auf der Galerie blättern die Pfeiltasten rechts und links genauso; am ersten und letzten Bild bleibt die Galerie stehen, ohne Fehler; die Knöpfe sind mindestens 44 px breit und hoch und haben einen zugänglichen Namen. Test: `tests/test_oberflaeche.py::test_infoseite_galerie_blaettert_mit_knoepfen_und_tasten`.

### G. Zugänglichkeit und Ansicht

- **AC-14 (Kein seitliches Rollen):** GIVEN die Seite WHEN sie auf 390 und auf 320 Pixel Breite in Deutsch und Englisch gezeichnet ist THEN ist die Seite nicht breiter als das Fenster (`kein_seitliches_rollen`); nur die Galerie rollt in sich. Test: `tests/test_oberflaeche.py::test_infoseite_rollt_am_handy_nicht_seitlich`.
- **AC-15 (axe hell und dunkel):** GIVEN die Seite in Deutsch und Englisch, je hell und dunkel (`emulate_media`), auf Handybreite WHEN geprüft THEN meldet axe keinen Verstoß gegen `color-contrast` und keinen schweren oder kritischen Verstoß; es gibt genau eine `h1`, die Überschriften folgen aufeinander (`h1`, `h2`, `h3`), jedes Bild hat Alternativtext. Test: `tests/test_oberflaeche.py::test_infoseite_zugaenglich_hell_und_dunkel`.

### H. Bilder und Werkzeug

- **AC-16 (Werkzeug erzeugt wiederholbare Bilder):** GIVEN `werkzeuge/infobilder.py` WHEN es läuft THEN erzeugt es acht WebP-Dateien `paula/web/info/<name>-<sprache>.webp` (585 × 1050 Pixel) aus dem erfundenen Beispiel-Event, in der Sprache des Dateinamens (Englisch mit Locale `en-GB` und Event-Sprache `en`), mit fester Uhr (zweiter Tag, 10:00), ohne Installationshinweis (`paula.installhinweis` = `1`) und ohne die echte Anlagezeit des Eintrags („Angelegt, …“) im Bild; es lädt nichts von fremden Servern. Prüfung: Das Werkzeug wird beim Bau einmal gelaufen; der Test `tests/test_auslieferung.py::test_infobilder_je_sprache_mit_richtigem_typ` belegt Vorhandensein, Typ und Größe, und `tests/test_auslieferung.py::test_infobilder_werkzeug_benennt_die_bilder` belegt, dass die Namensliste des Werkzeugs (`BILDER`, `SPRACHEN`) mit den Dateien und mit den Schlüsseln `app.info.bild.<name>` übereinstimmt. Die Durchsicht der Bildinhalte ist Abnahme von Hand (siehe Definition of Done).

### I. Dokumentation

- **AC-17 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` und `docs/produkt.md` gelesen werden THEN steht in `docs/umsetzung.md` der neue Abschnitt „Infoseite „Was ist Paula?“ (Issue #40)“ (Auslieferung unter `/`, Dateien, Sprachwahl per `?sprache=`, Knopf „Zu deinen Events“ mit den Schlüsseln `paula.zuletzt` und `paula.events`, Bilder und Aufruf des Werkzeugs, Textschlüssel, Notiz 6, Hinweis zu `/neu`), die Zeile `GET /` in der Schnittstellentabelle lautet „liefert die Infoseite“ (nicht mehr „leitet nach `/link`“) samt Zeile in der Paketliste; in `docs/produkt.md` ist der Satz zu „Link verloren?“ so geändert, dass die Seite unter `/link` liegt und die blanke Adresse die Infoseite zeigt. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Known Limitations

- **Kein Verweis auf `/neu`:** Die Infoseite enthält noch keinen Knopf „Eigenes Event anlegen“ und keinen Schritt dazu. Folgearbeit: Sobald Issue #39 (`/neu`) ausgeliefert ist, ergänzt eine kleine Folgeänderung den Knopf und den Schritt in beiden Katalogen (und die Bilder bleiben). Bis dahin steht in „kein Link“, dass man die planende Person fragt.
- Die Bilder sind eine Momentaufnahme der Oberfläche. Ändert sich das Aussehen der App, müssen sie mit `werkzeuge/infobilder.py` neu erzeugt werden; kein Test erkennt das automatisch.
- Die Bilder sind nur hell, auch wenn die Seite dunkel ist.
- Ohne Netz zeigt `/` die Browserseite; die Infoseite liegt nicht im Vorrat der App (sie ist für Neue, nicht für die installierte App).
- Wer „Zu deinen Events“ antippt und das Event nicht mehr kennt (gelöscht), sieht die Fehlerseite der App wie bei jedem veralteten Link.
- Ein Event, das ein Gerät nur über die installierte App öffnete und dessen Merker ohne Speicher (privater Modus) fehlt, zeigt den Knopf nicht.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Seite folgt dem bestehenden Weg der Seiten ohne Event (Gerüst, Katalog, `seite.js`, strenge Köpfe) und führt keine neue Technik ein. Festgelegt in dieser Spec: Auslieferung unter `/` statt unter einem neuen Pfad (Entscheidung des Product Owners); Bilder aus einem eigenen Werkzeug mit der vorhandenen Playwright-Umgebung und Umwandlung nach WebP im Browser (statt einer Bildbibliothek); „Zu deinen Events“ aus dem Speicher des Geräts (statt eines Dienstaufrufs); Sprachwahl per `?sprache=` über eine neue Funktion in `seite.js` (statt eine bestehende zu ändern, wegen der parallelen Arbeit an #39). Alternativen: Weiterleitung von `/` bleibt (verworfen), eigene Seite unter `/info` (verworfen, weil die blanke Adresse die Frage „Was ist das?“ beantworten soll).

## Changelog

- 2026-12-08: Initial spec created
