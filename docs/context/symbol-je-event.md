# Kontext: Eigenes Symbol je Event (Issue #60)

Teil von Epic #57; baut auf dem Manifest je Event aus #59 auf.

## Anliegen
Alle Events zeigen dasselbe Paula-Symbol. Gewünscht: je Event ein eigenes Symbol im Browser-Tab und auf dem
Startbildschirm; ohne eigene Wahl bleibt ein sinnvoller Standard.

## Betroffene Stellen
| Stelle | Heute |
|---|---|
| `paula/speicher.py` `SCHEMA`, `event_lesen`, `event_aendern`, `event_aendern_durch` | `events` ohne Feld für ein Symbol; neue Stufen werden nur angehängt (`PRAGMA user_version`, zuletzt Stufe 6) |
| `paula/dienst.py` `_SYMBOLE`, `_manifest`, `app_datei` | feste PNGs für alle Events; Manifest je Event mit `no-cache` |
| `paula/web/index.html` | `<link rel="icon">` (SVG) und `<link rel="apple-touch-icon">` (PNG 180) fest; Gerüst für alle Events gleich |
| `paula/web/sw.js` | Gerüst je Version einmal im Vorrat; `/app/…` aus dem Vorrat nach Pfad; Mitteilungen zeigen `/app/symbol-192.png` |
| `paula/web/app.js` | `zeichnen()` setzt Titel und Meta-Angabe; `emojiWahl` und `emojiFeld` gibt es für Personen und Arten; Titel und Zeitraum ändert nur der Anleger (Fenster ab Zeile 1130) |
| `paula/konnektor.py` | `mein_event_aendern`, `event_aendern`, `mein_event_anlegen`; Angabe `emoji` ist vorhanden |
| `paula/regeln.py` `emoji_lesen` | genau ein Emoji oder leer, gleiche Form wie im Browser |
| `werkzeuge/symbole.py` | erzeugt die festen PNGs aus `symbol.svg` (Entwicklungswerkzeug) |
| `info.html`, `neu.html`, `link.html`, `betreiber.html` | gehören zu keinem Event, behalten das Paula-Symbol |

## Vorhandene Tests
`tests/test_dienst.py` (Manifest, Dateien), `tests/test_symbol.py` (maskierbares Symbol), `tests/test_oberflaeche.py`
(Manifest am Vorrat vorbei), `tests/test_speicher.py` (Schema), `tests/test_konnektor.py`. Änderungen an App-Dateien
brauchen eine neue Änderungsnotiz und einen Eintrag in `tests/notizen_stand.json`.

## Abhängigkeiten
Der Dienst läuft nur mit `aiohttp` und `cryptography`, also ohne Bildbibliothek. Neue Abhängigkeiten nur mit Freigabe.

## Aus #59 gemessen (iOS-Simulator)
Das Manifest wird einmal beim Laden der Seite geholt. Nicht gemessen: ob iOS beim Symbol das `apple-touch-icon` oder
die Bilder des Manifests nimmt und ob ein von `app.js` nachträglich gesetztes `apple-touch-icon` gilt.

## Risiken und offene Fragen
1. iOS braucht ein PNG: Wo entsteht es ohne Bildbibliothek im Dienst?
2. Das Gerüst kommt für alle Events aus dem Vorrat; der Verweis muss je Event gesetzt werden, rechtzeitig vor „Teilen“.
3. Wechsel des Symbols: Die Adresse des Bildes muss sich mit ändern, sonst zeigt ein Zwischenspeicher das alte.
4. Farbige Emojis sehen je System anders aus; ein Emoji-Bild aus Apples Schrift darf nicht ins öffentliche Repo.
5. Der Link des Events ist geheim: Die Adresse eines Bildes darf ihn nicht an Dritte verraten.
6. Schon abgelegte Symbole auf dem iPhone ändern sich nicht mehr.

## Noch offen für die Analyse
- Vorbild `henemm/frieda-reist` (ausgewertet): PNGs entstehen beim Bauen in Python mit Pillow und CairoSVG, also mit
  Bibliotheken, die Paula nicht hat. Standard ist der Kurzname weiß auf Grün, sonst ein hochgeladenes SVG oder PNG (kein
  Emoji). Größen 32, 180, 192, 512. Wechsel am Zwischenspeicher vorbei über eine Prüfsumme je Datei (`?v=…`) und einen
  neuen Service Worker. Ändern dürfen nur Organisator:innen. Übertragbar sind Größen, Prüfsumme in der Adresse und
  Rechte, nicht die Erzeugung.
- Im iOS-Simulator messen: `apple-touch-icon` oder Bilder des Manifests? Wirkt ein von `app.js` gesetztes
  `apple-touch-icon` (auch als `data:`-Adresse)? Aufbau zum Wiederverwenden:
  `docs/artifacts/event-name-startbildschirm/messung-server.py.txt` und `messung-ui-test.swift.txt`.
- Danach Vorschau für den Product Owner (heute und Entwurf, hell und dunkel, mit Alternative) und seine Entscheidung zu
  Aussehen, wer ändern darf, Kopfzeile und „Meine Events“.

## Gemessen am 16.12.2026 (iOS-Simulator, iOS 27.2, eigenes Gerät)
Aufbau und Bilder: `docs/artifacts/symbol-je-event/messung-*`.

| Fall | `apple-touch-icon` in der Seite | nach dem Laden vom Skript gesetzt | Bild im Manifest | iOS nimmt |
|---|---|---|---|---|
| B | keins | – | PNG | Manifest |
| C | PNG | andere Adresse | PNG | das vom Skript gesetzte |
| D | PNG | `data:`-PNG | PNG | das vom Skript gesetzte |
| E | PNG | `data:`-PNG | kein Manifest | das vom Skript gesetzte |
| F | keins | – | nur SVG mit Emoji als Text | Manifest, Emoji richtig gezeichnet |
| G | keins | `data:`-PNG | PNG | das vom Skript gesetzte |

Fall A (nichts vom Skript gesetzt) lief nicht durch: „Teilen“ wurde beim ersten Start von Safari nicht gefunden.
Folge: `apple-touch-icon` gewinnt gegen das Manifest, und ein erst von `app.js` gesetztes gilt, auch als `data:`-Adresse.

## Analysis

### Typ
Feature, Risiko mittel (Datenbankstufe 7, vier Wege zum Symbol: Tab, iPhone, Android, Konnektor).

### Ansatz (empfohlen)
Gespeichert wird nur das Emoji (`events.emoji`, leer = Paula-Haken). Niemand speichert oder verschickt ein Bild.
1. **Browser-Tab:** `<link rel="icon" href="?symbol">`, relativ wie `?manifest` aus #59. Der Dienst antwortet je Event mit
   einem SVG (Grund und Emoji als Text), ohne Wahl mit `symbol.svg`. `no-cache`; nach einem Wechsel ändert `app.js` die Adresse.
2. **iPhone und iPad:** `app.js` zeichnet das Emoji auf ein Canvas (180 Pixel, randlos) und setzt es als `data:`-PNG ins
   `apple-touch-icon`. Gemessen: gilt, gewinnt gegen das Manifest. Kein Zwischenspeicher, kein altes Bild.
3. **Android:** Das Manifest nennt bei eigener Wahl das SVG (`sizes: any`), sonst die heutigen PNGs.
4. **Konnektor und API:** `emoji` beim Lesen, Anlegen und Ändern des Events, geprüft mit `regeln.emoji_lesen`.

### Verworfen
- PNG im Dienst erzeugen: braucht eine Bildbibliothek und eine Emoji-Schrift (neue Abhängigkeit).
- PNG im Browser zeichnen und hochladen: Bilder in der Datenbank; bei Wahl über den Konnektor fehlt das Bild.
- Vorab erzeugte PNGs im Repo: nur die Emojis der Liste, keine eigenen; Apples Schrift scheidet aus.
- Gegenentwurf ohne Auswahl (Datum mit Farbe): technisch gleich machbar, Entscheidung des Product Owners.

Keine frühere Entscheidung kippt; `scope` und `id` des Manifests aus #59 bleiben.

### Offene Risiken
- Android ist nicht gemessen (kein Android-Emulator vorhanden). Chromium hatte einen Fehler bei SVG-Symbolen, der laut
  Änderungsverlauf behoben ist (chromium/src f9fe5dc98edd). Beim Bauen prüfen: Chromium meldet die App als installierbar.
- Safari am Mac tauscht ein Tab-Symbol nach einem Wechsel womöglich erst beim nächsten Laden.

### Umfang (Schätzung)
App-Code: `speicher.py`, `dienst.py`, `konnektor.py`, `app.js`, `index.html` (5 Dateien, etwa 120 bis 160 Zeilen), dazu
Textkataloge, Änderungsnotiz, Tests, `docs/umsetzung.md`. Keine neue Abhängigkeit.

### Entwurf
`docs/artifacts/symbol-je-event/entwurf.html`. Empfohlen war B (Emoji auf hellem Grund), weil der Baum auf Grün im Tab fast untergeht.

### Entscheidung des Product Owners (16.12.2026)
1. **Aussehen A:** Emoji auf Paulas Grün (#1F6F5B); ohne Wahl der Paula-Haken. Verworfen: B (Emoji auf Hell), C (Datum mit Farbe).
2. **Ändern dürfen alle im Event** (wie Einträge und Arten), nicht nur, wer es angelegt hat.
3. **In der App:** in „Meine Events“ und in der Kopfzeile auf breiten Bildschirmen; am Handy bleibt die Kopfzeile wie heute.

Folgen: Titel und Zeitraum bleiben beim Anleger, das Symbol braucht deshalb einen eigenen Weg im Speicher (wie
`schnell_art_setzen`) und im Konnektor. Das Fenster „Titel und Zeitraum“ zeigt anderen heute nur Text; die Wahl des
Symbols muss dort für alle bedienbar sein.
Der abgestimmte Text „Kein eigenes Symbol (Paula-Haken)“ und „Symbol des Events“ gelten.
