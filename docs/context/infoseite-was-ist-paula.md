# Kontext: Infoseite „Was ist Paula?“ (#40)

## Auftrag
Offene Infoseite in einfacher Sprache (DE/EN), analog „Was ist Frieda?“ (henemm/frieda-reist #436, #440).

## Entscheidungen des Product Owners (8.12.2026, per Rückfrage)
- **Ort:** Die Infoseite wird die Startseite `/` (heute: Weiterleitung nach `/link`). „Link verloren?“ bleibt unter `/link` und ist auf der Infoseite oben und unten verlinkt; alte Links in Mails funktionieren weiter.
- **Umfang:** mit Bildschirmbildern aus dem erfundenen Beispiel-Event (`tests/beispiel.py`) und zwei bis drei Beispiel-Gesprächen mit Claude als Sprechblasen aus dem Textkatalog; kürzer als bei Frieda.
- **Wiederkehr:** Wer auf dem Gerät schon Events geöffnet hat, sieht trotzdem die Infoseite, oben mit Knopf „Zu deinen Events“ (führt ins zuletzt geöffnete Event).

## Betroffene Stellen in Paula
- `paula/dienst.py`: `wurzel_seite` (GET `/` → 302 `/link`) wird zur Auslieferung der Infoseite; Muster wie `link_seite` (FileResponse + `_SEITE_KOEPFE`, CSP `default-src 'self'; img-src 'self' data:`). Neue Bilder brauchen eine Auslieferung (z. B. über `app_datei` unter `/app/info/…`; `_DATEI_ARTEN` prüfen).
- `paula/web/link.html` + `link.js` + `seite.js`: Vorlage für kleine Seiten ohne Event (Gerüst ohne Texte, Texte aus `/api/texte/<sprache>`, Schlüssel `app.…`). Sprache heute nur aus dem Browser; die Infoseite braucht einen Umschalter (`?sprache=`), Erweiterung von `texteLaden` am Dateiende von `seite.js`.
- `paula/web/app.css`: Abschnitt „Seiten ohne Event“ (`.blatt`, `.blatt-karte`); die Infoseite bekommt einen eigenen Abschnitt am Dateiende.
- `paula/texte_de.py`, `texte_en.py`: neue Schlüssel `app.info.*`.
- Zuletzt geöffnetes Event: `app.js` merkt sich geöffnete Events auf dem Gerät (localStorage); Schlüssel dort nachsehen für „Zu deinen Events“.
- Service Worker `sw.js`: Bereich `/`; prüfen, dass `/` nicht aus dem Vorrat der App beantwortet wird.
- Tests: `tests/test_auslieferung.py` (`test_seiten_ohne_event_mit_strengen_koepfen` prüft heute `/` → 302 `/link`; anpassen), `test_seiten_laden_nichts_fremdes_und_kennen_ihre_texte`, Oberflächentests mit Playwright (`tests/test_oberflaeche.py`).

## Vorbild Frieda (origin/main)
- Aufbau: Kopf (Titel, Einleitungssatz, Handlungsknöpfe), „So funktioniert …“ (Karten mit Grundprinzipien), Bildergalerie zum Wischen, „Beispiele aus dem Gespräch“ (Sprechblasen `.blase.person` rechts, `.blase.claude` links, Sprecher-Etikett), „Erste Schritte“ (nummerierte Liste), Fuß mit Sprachumschalter (`?sprache=`, `aria-current`).
- Gesprächs-Schlüssel: `info.gespraech.<name>.titel`, `.person`, `.<n>`; `info.gespraech.claude`.
- Bilder: `engine/info/erzeugen.py` + `aufnehmen.mjs` (Playwright Chromium, 390×700 CSS-px, Faktor 2, Uhr fest, fremde Anfragen gesperrt), WebP 585×1050, je Sprache, nur hell.
- #440: Seite auch für Angemeldete erreichbar (bei Paula durch den Knopf „Zu deinen Events“ gelöst).

## Abstimmung mit #39 (/neu)
- #39 baut eigene Dateien für `/neu`, nutzt `seite.js` und `app.css` „Seiten ohne Event“, Texte `app.neu.*`; GET `/` fasst #39 nicht an. Die Infoseite verlinkt `/neu`, sobald es ausgeliefert ist.
- Wer zuerst ausliefert, die andere Sitzung zieht nach.

## Risiken
- Kundenwirkung: Jede Person, die die blanke Adresse öffnet, sieht künftig die Infoseite statt „Link verloren?“.
- Bilder im öffentlichen Repo: nur erfundene Beispieldaten.
- Bildgröße und Ladezeit; die CSP erlaubt nur eigene Quellen.

## Analysis

### Art und Umfang
Feature, eine neue öffentliche Seite. Kein Eingriff in Datenmodell, Schnittstelle oder App.

### Ansatz (Entscheidung Tech Lead)
- **GET `/`** liefert `paula/web/info.html` (FileResponse, `_SEITE_KOEPFE`) statt 302 nach `/link`. `/link` bleibt unverändert.
- **Neue Dateien:** `paula/web/info.html` (Gerüst ohne Texte), `paula/web/info.js` (baut die Seite aus `app.info.*`), Bilder unter `paula/web/info/<name>-<sprache>.webp`, ausgeliefert über das vorhandene `app_datei` (`/app/info/…`); `_DATEI_ARTEN` bekommt `.webp`.
- **Sprache:** `?sprache=de|en` vor Browsersprache; neue Funktion am Ende von `seite.js` (Absprache mit #39: keine Änderung an bestehenden Funktionen). Umschalter im Fuß als Links `?sprache=…` mit `aria-current`.
- **„Zu deinen Events“:** `info.js` liest `localStorage['paula.zuletzt']` und zeigt den Knopf nur, wenn dieser Schlüssel in `paula.events` steht → `/e/<schlüssel>`. Kein Dienstaufruf nötig.
- **Bilder:** Skript `werkzeuge/infobilder.py` (Python-Playwright wie die Tests, Chromium, 390×700 CSS-px, Faktor 1,5, fester Tag, fremde Anfragen gesperrt) startet den Dienst mit `tests/beispiel.py` je Sprache, nimmt die Ansichten auf und wandelt PNG im Browser per `canvas.toDataURL('image/webp')` um. Damit keine neue Bibliothek (kein Pillow). Nur hell, je Sprache.
- **Sprechblasen** wie Frieda (`.blase.person` rechts, `.blase.claude` links), Texte `app.info.gespraech.<name>.*`.
- **CSS:** ein Abschnitt „Infoseite“ am Ende von `app.css`, sonst die Bausteine von „Seiten ohne Event“.
- **Service Worker:** `/` läuft nicht über den Vorrat (nur `/e/`, `/app/`, `/api/texte/`); Bilder unter `/app/info/` landen bei Bedarf im Vorrat der Version. Keine Änderung an `sw.js` nötig.
- **Indexierung:** wie die übrigen Seiten `noindex` (Paula ist eine Instanz für einen Freundeskreis, kein öffentliches Angebot).

### Betroffene Dateien
| Datei | Art |
|---|---|
| `paula/dienst.py` (`wurzel_seite`, `_DATEI_ARTEN`) | MODIFY |
| `paula/web/info.html`, `paula/web/info.js` | CREATE |
| `paula/web/info/*.webp` | CREATE (erzeugt) |
| `paula/web/seite.js` (eine Funktion am Ende) | MODIFY |
| `paula/web/app.css` (Abschnitt am Ende) | MODIFY |
| `paula/texte_de.py`, `paula/texte_en.py` (`app.info.*`) | MODIFY |
| `werkzeuge/infobilder.py` | CREATE |
| `tests/test_auslieferung.py`, `tests/test_oberflaeche.py` | MODIFY |
| `docs/umsetzung.md`, `docs/produkt.md` | MODIFY |

### Abhängigkeiten
- `seite.js`, `app.css`, Textkataloge werden parallel von #39 geändert; Absprache: nur anhängen. Wer später ausliefert, gleicht ab.
- Verweis auf `/neu`: erst, wenn #39 ausgeliefert ist (dann Knopf „Eigenes Event anlegen“ auf der Infoseite); bis dahin „Erste Schritte“ ohne diesen Knopf.

### Risiko
Mittel: Die blanke Adresse zeigt künftig etwas anderes (alte Links auf `/link` und `/e/…` bleiben). Bilder vergrößern das Repo um einige hundert KB.

### Reihenfolge
1. Entwurf als Artefakt (Wortlaute, Aufbau, Bildauswahl) → Freigabe PO → Inhalt ins Issue.
2. Spec, Tests (Auslieferung `/`, Köpfe, Texte beider Sprachen, Sprachumschalter, Knopf „Zu deinen Events“, Bilder vorhanden, axe hell/dunkel).
3. Bau, Bilder erzeugen, Prüfung, Einspielen.
