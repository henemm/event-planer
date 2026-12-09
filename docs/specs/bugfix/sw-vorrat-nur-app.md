---
entity_id: sw-vorrat-nur-app
type: bugfix
created: 2026-12-08
updated: 2026-12-08
status: draft
workflow: sw-vorrat-nur-app
version: "1.0"
tags: [service-worker, vorrat, infoseite, auslieferung]
---

# Seiten ohne Event bekommen ihre Dateien nicht mehr aus dem Vorrat der App (Issue #47)

## Approval

- [ ] Approved

## Purpose

Die Seiten ohne Event (Infoseite `/`, `/neu`, `/link`, `/admin`) liegen im Geltungsbereich des Service Workers und laden ihre Gestaltung, Skripte, Symbole, Infobilder und Texte unter `/app/…` und `/api/texte/…`. Der Helfer beantwortet genau diese Adressen aus dem Vorrat der laufenden App-Version; deshalb zeigte die Infoseite auf dem iPhone des Product Owners nach der Korrektur aus #45 weiter den alten Stand (Knopf „Zu deinen Events“ leer). Diese Änderung gibt den Seiten ohne Event eigene Adressen unter `/web/…`, die der Helfer nicht abfängt: Sie zeigen immer den Stand des Servers, während „Ohne Netz“ und „Neue Version ankündigen“ (#21, #24, #25) der App unverändert bleiben. Entscheidung Variante B, vom Product Owner am 8.12.2026 freigegeben, Umsetzung „in einem Stück“.

## Source

- **File:** `paula/dienst.py`, `paula/web/info.html`, `paula/web/neu.html`, `paula/web/link.html`, `paula/web/betreiber.html`, `paula/web/seite.js`, `paula/web/info.js`
- **Identifier:** `app_bauen` (Routen `/app/{pfad}` und `/api/texte/{sprache}`), `app_datei`, `app_texte`; `fetch`-Handler und `ausVorrat()` in `paula/web/sw.js` (Ursache, bleibt unverändert)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/web/sw.js` | module (unverändert) | Fängt nur `/e/…` (ohne Suchteil), `/app/…` und `/api/texte/…` ab; `/web/…` geht ungefiltert ins Netz |
| `paula/web/app.js`, `paula/web/index.html` | module (unverändert) | Die App behält `/app/…` und `/api/texte/…` und damit ihren Vorrat |
| `paula/web/app.css` | module (unverändert) | Schriften stehen als `url(schriften/…)` relativ und lösen unter `/web/` automatisch auf `/web/schriften/…` auf |
| `paula/web/neu.js`, `link.js`, `betreiber.js` | module (unverändert) | Importieren `./seite.js` relativ und enthalten keine `/app/`-Adresse |
| `paula/texte.py` (`fuer_app`) | module (unverändert) | Liefert den Textkatalog; unbekannte Sprache fällt auf Deutsch zurück |
| `tests/test_oberflaeche.py` | Tests | Abschnitt „Neue Version“: Fixture `versionen`, `ausliefern`, `GELADEN` |
| `tests/test_auslieferung.py`, `tests/test_dienst.py` | Tests | Bestehende Prüfungen der Seiten und Routen |
| `docs/umsetzung.md` | Doku | Abschnitt Service Worker und Infoseite |
| Playwright (Chromium, WebKit) | Testwerkzeug | Prüfung unter Kontrolle des Helfers |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/dienst.py` | MODIFY | Zwei neue Routen: `GET /web/{pfad:.+}` mit `app_datei`, `GET /web/texte/{sprache}` mit `app_texte`; gleiche Köpfe wie unter `/app/` und `/api/texte/` |
| `paula/web/info.html` | MODIFY | Symbol, Apple-Symbol, `app.css`, `info.js` von `/app/` auf `/web/` |
| `paula/web/neu.html` | MODIFY | Dasselbe, dazu `modulepreload` von `seite.js` und `neu.js` |
| `paula/web/link.html` | MODIFY | Dasselbe für `link.js` |
| `paula/web/betreiber.html` | MODIFY | Dasselbe für `betreiber.js` |
| `paula/web/seite.js` | MODIFY | Zwei Abrufe (Zeile 17 und 67) und der Kopfkommentar: `/api/texte/` wird `/web/texte/` |
| `paula/web/info.js` | MODIFY | Infobilder (Zeile 66): `/app/info/…` wird `/web/info/…` |
| `docs/umsetzung.md` | MODIFY | Abschnitt Service Worker und Infoseite nachziehen (Seiten ohne Event, Adressen unter `/web/`, kein Vorrat) |
| `tests/test_oberflaeche.py` | MODIFY | Neue Prüfungen im Abschnitt „Neue Version“; Infobild-Test (Quelle endet auf `/web/info/…`) anpassen |
| `tests/test_auslieferung.py` | MODIFY | Bestehende Prüfungen, die `/app/info.js`, `/app/link.js`, `/app/betreiber.js`, `/app/neu.js`, `/app/seite.js` in den Seiten erwarten, auf `/web/…` umstellen; Wächter und Routenprüfungen neu |
| `tests/test_dienst.py` | MODIFY | Nur falls dort Seiten ohne Event geprüft werden; sonst unverändert |

Nicht geändert: `paula/web/sw.js`, `paula/web/app.js`, `paula/web/index.html`, das Manifest (Symbole der installierten App bleiben unter `/app/…`).

### Estimated Changes

- Files: 7 App-Dateien, dazu Doku und Tests
- LoC: +30/-25 App-Code, Tests und Doku zusätzlich

Hinweis zur Grenze „4–5 Dateien“: Überschreitung bewusst und vom Product Owner am 8.12.2026 mit „In einem Stück“ freigegeben; die Änderung ist rein mechanisch (Adressen tauschen) und lässt sich nicht sinnvoll teilen, weil eine halbe Umstellung einzelne Seiten weiter am alten Vorrat hielte.

### Out of Scope

- Änderungen am Helfer (`sw.js`): Variante A (Seite über `clientId` erkennen) wird nicht gebaut.
- Seiten ohne Event offline anbieten; die Entscheidung aus #40 („Infoseite wird nicht bevorratet“) bleibt.
- Entfernen der Adressen unter `/app/…` für die Seiten: `/app/…` bleibt für die App und für Geräte mit altem Stand der Seiten erreichbar.

## Implementation Details

### Ursache

`sw.js` (`fetch`-Handler, Zeile 75) beantwortet jede Anfrage auf `/app/…` und `/api/texte/…` über `ausVorrat()` aus dem Vorrat `paula-<Kennung>` der laufenden Version (und merkt Neues), unabhängig davon, welche Seite fragt. Der Helfer gilt für `/`, also auch für die Seiten ohne Event. Der Zwischenspeicher des Browsers ist nicht die Ursache: Der Dienst sendet alles unter `/app/…` und die Texte mit `Cache-Control: no-cache`. Die Herkunft einer Anfrage lässt sich im Helfer nicht über `request.referrer` erkennen (`Referrer-Policy: no-referrer`).

### Lösung (Variante B)

- Die Seiten ohne Event laden alles unter `/web/…`. Der heutige Helfer fängt `/web/` nicht ab; die Wirkung tritt auf Geräten mit dem installierten Helfer sofort ein, ohne „Aktualisieren“.
- `dienst.py`: `r.add_get("/web/{pfad:.+}", app_datei)` und `r.add_get("/web/texte/{sprache}", app_texte)`. Die Route `/web/texte/{sprache}` steht vor `/web/{pfad:.+}`, sonst fiele sie in die Dateiauslieferung (dort 404, es gibt kein `texte/` in `paula/web/`). Dieselben Handler heißt dieselben Köpfe: `no-cache`, `nosniff`, dieselben erlaubten Dateiarten, dieselbe Abweisung von Pfaden außerhalb von `paula/web/`.
- Alternative (verworfen): Variante A prüft im Helfer `clientId` über `clients.get()` und umgeht den Vorrat nur für Seiten außerhalb von `/e/`. Sie wirkt erst nach „Aktualisieren“ in der App, und `clientId` ist in WebKit bei Navigationen und Workern teils leer (WebKit-Bug 245425). Variante D (Geltungsbereich verkleinern) gefährdet Push-Anmeldungen und die Manifest-Identität. Variante A würde gelten, wenn die Seiten ohne Event später bewusst offline angeboten werden sollen; dann müsste die Entscheidung aus #40 kippen.
- Regel vor Modell: kein Modell beteiligt, feste Adressen.

### Übergang

Der Helfer hat Dateien unter `/app/…` bei früheren Besuchen der Seiten bereits gemerkt; die Seiten fragen sie nicht mehr ab, sie bleiben harmlos im Vorrat der App und verschwinden mit dem nächsten Versionswechsel (der Vorrat wird je Version neu angelegt). Hennings iPhone: keine Handlung nötig, die Seiten ohne Event laden nach dem Einspielen sofort frisch.

## Expected Behavior

- **Input:** Aufruf von `/`, `/neu`, `/link`, `/admin` in einem Browser, dessen Seite vom Helfer betreut wird (Helfer vorher über `/e/…` installiert).
- **Output:** Gestaltung, Skripte, Symbole, Infobilder und Texte dieser Seiten kommen immer vom Server (`/web/…`), nie aus dem Vorrat. Die App unter `/e/…` bekommt weiter die Dateien ihrer laufenden Version aus dem Vorrat, auch ohne Netz, bis „Aktualisieren“ getippt ist.
- **Side effects:** Im Vorrat `paula-<Kennung>` entsteht nichts unter `/web/…`. Einziger neuer sichtbarer Text ist die Notiz 9 zur neuen Version (`app.notiz.9.*`, de/en, Wortlaut vom Product Owner am 8.12.2026 gewählt, siehe Issue-Kommentar); die geänderten Dateien unter `paula/web/` ergeben einen neuen Stand der App. Weitere sichtbare Texte, neue Berechtigungen, neue Abhängigkeiten oder geänderte AppStorage-Schlüssel entstehen nicht.

## Known Limitations

- Die Seiten ohne Event funktionieren ohne Netz weiterhin nicht (bewusst, #40).
- Geräte mit einer noch älteren Fassung der Seiten im Browser (offen gehaltene Tabs) laden bis zum Neuladen die alten `/app/…`-Adressen; nach einem Neuladen gilt der neue Stand.
- Die Dateien unter `/app/…` bleiben für Seiten ohne Event weiterhin erreichbar (Rückwärtsverträglichkeit); der Wächter (AC-5) sorgt nur dafür, dass die Seiten selbst sie nicht mehr verwenden.

## Test Plan

Alle Tests zuerst rot, dann grün. Browsertests laufen in Chromium und WebKit mit der Fixture `versionen` (zweite Seite im selben Kontext, vom Helfer betreut); `ausliefern(wort)` stellt eine neue Version mit Probe-Zeile in `app.css` bereit. `GELADEN` (Abruf von `/app/app.css`) bleibt für die App; für die Seiten ohne Event kommt ein Gegenstück, das `/web/app.css` über die Seite selbst und die tatsächlich angewendete Gestaltung prüft.

### Automated Tests (TDD RED)

- [ ] Test 1 (`test_oberflaeche.py`, Chromium und WebKit, je `/`, `/neu`, `/link`, `/admin`): GIVEN die App ist offen, der Helfer läuft, eine zweite Seite im selben Kontext zeigt die Seite ohne Event / WHEN `ausliefern("Lamm-Lampe")` und die zweite Seite neu geladen wird, ohne dass „Aktualisieren“ getippt wurde / THEN kommt die neue `app.css` mit der Probe-Zeile an (rot heute, weil sie aus dem alten Vorrat kommt).
- [ ] Test 2 (`test_oberflaeche.py`, Chromium und WebKit): GIVEN dieselbe Lage und ein geänderter Text im Katalog (`monkeypatch.setitem` auf `texte.KATALOGE`) / WHEN die Infoseite `/` neu geladen wird / THEN steht der neue Text auf der Seite (rot heute: alter Text aus dem Vorrat).
- [ ] Test 3 (`test_oberflaeche.py`, Chromium und WebKit): GIVEN die App `/e/…` und `ausliefern("Lamm-Lampe")` / WHEN die App neu geladen wird, ohne zu tippen / THEN liefert `/app/app.css` weiter den alten Stand (`GELADEN` falsch) und der Hinweis erscheint; nach „Aktualisieren“ ist `GELADEN` wahr (grün vor und nach der Änderung, bestehende Tests #21, #24, #25 bleiben grün).
- [ ] Test 4 (`test_oberflaeche.py`, Chromium und WebKit): GIVEN die App war online geöffnet / WHEN der Kontext offline geschaltet und die App neu geladen wird / THEN lädt sie aus dem Vorrat wie bisher (bestehende „ohne Netz“-Tests, unverändert grün).
- [ ] Test 5a (`test_auslieferung.py`, ohne Browser): GIVEN die ausgelieferten Seiten `/`, `/neu`, `/link`, `/admin` und die Skripte `seite.js`, `info.js`, `neu.js`, `link.js`, `betreiber.js` / WHEN ihr Text gelesen wird / THEN steht darin weder `/app/` noch `/api/texte/`, und `/web/` kommt vor.
- [ ] Test 5b (`test_auslieferung.py`): GIVEN die Routen / WHEN `GET /web/schriften/<datei>.woff2` für jede Schrift und `GET /web/texte/de` abgefragt werden / THEN 200, `Cache-Control: no-cache` und `X-Content-Type-Options: nosniff`; dasselbe für `/web/app.css`, `/web/symbol.svg` und `/web/info/<name>-<sprache>.webp`.
- [ ] Test 5c (`test_auslieferung.py`): GIVEN `GET /web/texte/<sprache>` mit unbekannter Sprache / WHEN abgefragt / THEN dieselbe Antwort wie `GET /api/texte/<sprache>` (Rückfall auf Deutsch, gleiche Köpfe).
- [ ] Test 5d (`test_auslieferung.py`): GIVEN Pfade `/web/../dienst.py`, `/web/%2e%2e/dienst.py`, `/web/schriften`, `/web/sw.js.map`, `/web/info/wer-fr.webp`, `/web/info/wer-de.exe` / WHEN abgefragt / THEN 404, genau wie die entsprechenden Pfade unter `/app/`.
- [ ] Test 6 (`test_oberflaeche.py`, Chromium und WebKit): GIVEN die App war geöffnet (Vorrat `paula-<Kennung>` angelegt) / WHEN danach `/`, `/neu`, `/link` und `/admin` besucht werden / THEN enthält der Vorrat keinen Schlüssel, dessen Pfad mit `/web/` beginnt.
- [ ] Test 7 (bestehende Tests anpassen): GIVEN die Prüfungen in `test_auslieferung.py` (Seiten verweisen auf `/app/info.js`, `/app/link.js`, `/app/neu.js`, `/app/seite.js`, `/app/betreiber.js`) und in `test_oberflaeche.py` (Infobilder enden auf `/app/info/…`) / WHEN sie auf `/web/…` umgestellt sind / THEN grün; Prüfungen der Dateien selbst unter `/app/…` (`test_dienst.py`, Infobild-Auslieferung) bleiben unverändert grün.

## Acceptance Criteria

- **AC-1:** (Test 1) Given eine Seite ohne Event (`/`, `/neu`, `/link`, `/admin`) unter Kontrolle des Helfers / When `ausliefern(wort)` eine neue `app.css` bereitstellt und die Seite neu geladen wird, ohne „Aktualisieren“ in der App / Then kommt die neue `app.css` an und die Probe-Zeile gilt (Chromium und WebKit, je Seite).
- **AC-2:** (Test 2) Given die Infoseite `/` unter Kontrolle des Helfers / When ein Text im Katalog geändert und die Seite neu geladen wird / Then zeigt sie den neuen Text frisch vom Server (Chromium und WebKit).
- **AC-3:** (Test 3) Given die App `/e/…` und eine ausgelieferte neue Version / When die App neu geladen wird, ohne „Aktualisieren“ zu tippen / Then liefert sie weiter die alte `app.css` aus dem Vorrat; erst nach „Aktualisieren“ gilt die neue (Chromium und WebKit).
- **AC-4:** (Test 4) Given die App war online geöffnet / When das Netz fehlt und die App neu geladen wird / Then lädt sie wie bisher vollständig aus dem Vorrat (Chromium und WebKit).
- **AC-5:** (Test 5a, Wächter) Given die Seiten `/`, `/neu`, `/link`, `/admin` und die Skripte `seite.js`, `info.js`, `neu.js`, `link.js`, `betreiber.js` / When ihr Quelltext geprüft wird / Then verweist keines auf `/app/` oder `/api/texte/`.
- **AC-6:** (Test 5b) Given der Dienst / When `GET /web/schriften/*.woff2`, `GET /web/texte/de`, `GET /web/app.css` abgefragt werden / Then 200, `Cache-Control: no-cache`, `X-Content-Type-Options: nosniff`.
- **AC-7:** (Test 5c) Given eine unbekannte Sprache / When `GET /web/texte/<sprache>` abgefragt wird / Then verhält es sich wie `GET /api/texte/<sprache>` (Status, Inhalt, Köpfe).
- **AC-8:** (Test 5d) Given Pfade, die aus `paula/web/` hinausführen oder keine erlaubte Dateiart haben / When sie unter `/web/` abgefragt werden / Then 404, wie unter `/app/`.
- **AC-9:** (Test 6) Given ein Besuch von `/`, `/neu`, `/link`, `/admin` nach dem Öffnen der App / When der Vorrat `paula-<Kennung>` gelesen wird / Then liegt nichts unter `/web/` darin.
- **AC-10:** (Regression, Test 7) Given der gesamte Bestand / When `pytest tests/` läuft / Then grün, einschließlich der auf `/web/…` umgestellten Seitenprüfungen und der Tests #21, #24, #25 zu „Neue Version“.
- **AC-11:** (Doku) Given `docs/umsetzung.md` / When gelesen wird / Then beschreibt der Abschnitt Service Worker, dass der Helfer nur `/e/…`, `/app/…` und `/api/texte/…` abfängt und die Seiten ohne Event unter `/web/…` laden, und der Abschnitt Infoseite nennt die Adressen unter `/web/…`.
- **AC-12:** (Abnahme im Simulator) Given der Stand, den der Product Owner bekommt, im Browser WebKit mit iPhone-Profil (Playwright; die Web-App läuft auf dem iPhone in WebKit) / When die App `/e/…` einmal geöffnet (Helfer installiert), danach `/` geladen wird / Then ist der Knopf „Zu deinen Events“ lesbar und die App zeigt „Ohne Netz“ weiter; Bildschirmfoto als Beleg mit erfundenen Daten.

## Definition of Done

- Alle Tests aus dem Test Plan zuerst rot (Tests 1, 2, 5, 6), dann grün; gesamter Bestand grün in Chromium und WebKit.
- Durchlauf als Nutzer belegt (AC-12) mit dem ausgelieferten Stand.
- `docs/umsetzung.md` nachgezogen (AC-11), Issue #47 mit Ergebnis kommentiert.
- Auf dem Server eingespielt (vorher gesichert) und dort geprüft: `/web/app.css` liefert die Korrektur aus #45, die Infoseite lädt keine Datei mehr unter `/app/`.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Fehlerbehebung innerhalb der bestehenden Architektur (Service Worker mit Vorrat je Version, Dienst liefert Dateien aus `paula/web/`); die Wahl von Variante B gegenüber A, C, D steht in dieser Spec und im Kontext `docs/context/sw-vorrat-nur-app.md`.

## Changelog

- 2026-12-08: Initial spec created
- 2026-12-08: Notiz 9 ergänzt (neuer Stand der App durch die geänderten Seiten; Wortlaut vom Product Owner gewählt)
