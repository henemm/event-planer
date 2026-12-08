# Kontext: Vorrat des Helfers nur für die App (Issue #47)

## Anfrage

Befund des Product Owners (8.12.2026, iPhone): Auf der Infoseite `/` bleibt der Knopf „Zu deinen Events“ leer, obwohl
die Korrektur aus #45 live ist. Seiten ohne Event sollen immer den Stand des Servers zeigen, ohne „Ohne Netz“ und
„Neue Version ankündigen“ (#21) der App zu verschlechtern.

## Betroffene Dateien

- `paula/web/sw.js`, Handler `fetch` (Zeile 71–77): `/e/…` ohne Suchteil → Gerüst aus dem Vorrat; **jede** Anfrage auf
  `/app/…` und `/api/texte/…` → `ausVorrat()` (Vorrat der laufenden Version, sonst Netz und merken). Der Helfer gilt für
  den Geltungsbereich `/`, also auch für `/` (Infoseite), `/neu`, `/link`, `/admin`. Diese laden `/app/app.css`,
  `/app/seite.js`, `/app/<seite>.js`, `/app/symbol*.{svg,png}` und `/api/texte/<sprache>` (über `seite.js`).
- `paula/dienst.py`: alle Dateien unter `/app/` und die Texte mit `Cache-Control: no-cache`; der HTTP-Zwischenspeicher
  des Browsers ist also nicht die Ursache. `Referrer-Policy: no-referrer` → die Herkunft einer Anfrage lässt sich im
  Helfer nicht über `request.referrer` erkennen, nur über `FetchEvent.clientId` → `clients.get()`.
- `tests/test_oberflaeche.py`, Abschnitt „Neue Version“ (ab Zeile 2737): Fixture `versionen` (Chromium und WebKit)
  mit `ausliefern(wort)`, das eine neue Version mit Probe-Zeile in `app.css` bereitstellt; `GELADEN` prüft per `fetch`,
  ob die neue `app.css` ankommt.
- `docs/umsetzung.md`, Abschnitt Service Worker (Zeile 97, 112–116) und Infoseite (Zeile 259).

## Ähnliche Lösungen

- Frieda, Gregor und Kotoba trennen nicht nach Seite, weil dort alle Seiten zur App gehören.
- Infoseite (#40): „Der Service Worker bevorratet die Seite und die Bilder nicht“ — das gilt nur für das Bevorraten
  beim Einrichten; beim Abruf merkt `ausVorrat()` sie trotzdem.

## Abhängigkeiten und Risiken

- Die App (`/e/…`) muss ohne Netz weiter aus dem Vorrat laden (Tests „ohne Netz“).
- Die App muss weiter die Dateien der laufenden Version bekommen, bis „Aktualisieren“ getippt ist (Tests #21, #24, #25).
- `clientId` kann leer sein (z. B. Anfragen ohne Seite); dann darf die App nicht schlechter werden.
- Übergang: Geräte mit dem heutigen Helfer bekommen den neuen erst nach „Aktualisieren“ in der App oder wenn keine
  Seite mehr offen ist (bewusstes Verhalten aus #21).

## Empfohlener Lösungsweg (Vorarbeit für /20-analyse)

- Im `fetch`-Handler für `/app/…` und `/api/texte/…`: Seite der Anfrage über `self.clients.get(e.clientId)` ermitteln.
  Ist sie bekannt und ihr Pfad beginnt **nicht** mit `/e/`, direkt `fetch(anfrage)` (kein Vorrat, kein Merken). Ist sie
  eine App-Seite **oder unbekannt** (leere `clientId`, `get` scheitert), weiter `ausVorrat()` wie heute; so wird „Ohne
  Netz“ der App in keinem Fall schlechter. `respondWith` muss synchron fallen, deshalb eine async-Hilfsfunktion
  innerhalb von `respondWith`.
- Alternative (verworfen): eigene, versionierte Adressen für die Seiten ohne Event — mehr Dateien, Dienst und alle
  HTML-Seiten betroffen; kippt, wenn `clientId` in WebKit unzuverlässig wäre.
- Rote Tests (Chromium + WebKit, Fixture `versionen`): zweite Seite im selben Kontext auf `/`, `/neu`, `/link`, `/admin`,
  vom Helfer betreut; `ausliefern("Lamm-Lampe")`, Seite neu laden → `GELADEN` wahr und die Gestaltung wirkt; App-Seite
  bekommt weiter die alte `app.css` (bis Tipp). Außerdem: Dateien, die nur die Seiten ohne Event laden (`info.js`,
  `neu.js`, …), landen nicht im Vorrat.
- Übergang auf Hennings iPhone: Der neue Helfer wirkt erst nach „Aktualisieren“ in der App (Hinweis erscheint, weil
  `sw.js` sich ändert); danach sofort auf allen Seiten. Kein Entwurf nötig (Auftrag des PO).

## Analysis

### Art
Bugfix. Root Cause belegt: `paula/web/sw.js:75` beantwortet jede Anfrage auf `/app/…` und `/api/texte/…` aus dem
Vorrat der laufenden Version (`ausVorrat`, merkt auch Neues), unabhängig von der anfragenden Seite. Die Seiten ohne
Event (`info.html`, `neu.html`, `link.html`, `betreiber.html`) liegen im Scope `/` und laden genau diese Adressen.

### Varianten (strategische Bewertung, Plan/Sonnet)

| Variante | App-Code | Dateien | Wirkung mit heute installiertem Helfer | Risiko App offline / #21 |
|---|---|---|---|---|
| A: Helfer prüft `clientId` → `clients.get()`, Vorrat nur für Seiten unter `/e/` | ~12 Z. | 1 (`sw.js`) | erst nach „Aktualisieren“ bzw. ohne offene Seite | mittel: `clientId` in WebKit teils leer (WebKit-Bug 245425, Worker; Navigationen generell leer) |
| **B: Seiten ohne Event laden unter eigener Adresse `/web/…`, Texte unter `/web/texte/<sprache>`** | ~30 Z. | 7 (4 HTML, `seite.js`, `info.js`, `dienst.py`) | **sofort** (der heutige Helfer fängt `/web/` nicht ab) | sehr gering: `sw.js`, `app.js`, `index.html` unverändert |
| C: A + B | ~42 Z. | 8 | sofort | wie A |
| D: Scope des Helfers auf `/e/` verkleinern | ~5 Z. | 2 | schlecht: neue Registrierung neben alter, Push-Abos hängen an `/`, Manifest-Identität | hoch |

Regel-Nulllinie: kein Modell beteiligt; B ist rein deterministisch (feste Adressen).

### Empfehlung: B
- Einzige Variante, die auf Geräten mit dem heute installierten Helfer sofort wirkt (Gerät des PO).
- Der Helfer bleibt unverändert, also kein Risiko für „Ohne Netz“ und „Neue Version ankündigen“ (#21, #24, #25).
- Alternative A würde gelten, wenn wir später Seiten ohne Event bewusst offline anbieten wollen; dann müsste die
  Entscheidung „Infoseite wird nicht bevorratet“ (#40) kippen.

### Umsetzungsdetails B
- `dienst.py`: Route `GET /web/{pfad:.+}` mit demselben Handler wie `/app/` (`app_datei`), `GET /web/texte/{sprache}`
  mit `app_texte`. Gleiche Köpfe (`no-cache`, `nosniff`).
- `info.html`, `neu.html` (inkl. `modulepreload`), `link.html`, `betreiber.html`: `/app/` → `/web/` (CSS, Skript, Symbole).
- `app.css` lädt Schriften relativ (`url(schriften/…)`) → unter `/web/schriften/…` automatisch richtig.
- `seite.js` (Z. 17, 67): `/api/texte/` → `/web/texte/`. `seite.js` wird nur von den Seiten ohne Event importiert
  (relativ `./seite.js`), nicht von `app.js`.
- `info.js:66`: Bilder `/app/info/…` → `/web/info/…`.
- `docs/umsetzung.md`: Abschnitt Service Worker und Infoseite nachziehen.

### Tests (rot vor Fix, Chromium und WebKit, Fixture `versionen`)
1. Infoseite `/` unter Kontrolle des Helfers, `ausliefern(wort)`, neu laden → neue `app.css` wirkt (Probe-Zeile). Ebenso `/neu`, `/link`, `/admin`.
2. Texte auf `/` kommen nach einer Textänderung frisch vom Server.
3. App `/e/…` behält die alte `app.css` bis „Aktualisieren“ (grün vor und nach Fix).
4. App ohne Netz lädt weiter aus dem Vorrat (bestehende Tests).
5. Wächter ohne Browser: keine Seite ohne Event und keins ihrer Skripte verweist auf `/app/` oder `/api/texte/`;
   `GET /web/schriften/*.woff2` und `/web/texte/de` liefern 200.
6. Nach Besuch von `/` liegt nichts unter `/web/` im Vorrat `paula-<Kennung>`.

### Umfang
~30 Zeilen App-Code in 7 Dateien: über der Grenze von 4–5 Dateien, aber rein mechanisch (Adressen tauschen) und nicht
sinnvoll teilbar (halbe Umstellung ließe einzelne Seiten weiter alt). Freigabe des PO am 8.12.2026: „In einem Stück“.

### Risiko
Niedrig. Übergang: Der Helfer hat Dateien unter `/app/` bereits gemerkt; die Seiten fragen sie nicht mehr ab.
