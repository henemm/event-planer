# Adversary Dialog — sw-vorrat-nur-app
Spec: docs/specs/bugfix/sw-vorrat-nur-app.md
Datum: 2026-12-08 22:40

## Checkliste
- [ ] **Input:** Aufruf von `/`, `/neu`, `/link`, `/admin` in einem Browser, dessen Seite vom Helfer betreut wird (Helfer vorher über `/e/…` installiert).
- [ ] **Output:** Gestaltung, Skripte, Symbole, Infobilder und Texte dieser Seiten kommen immer vom Server (`/web/…`), nie aus dem Vorrat. Die App unter `/e/…` bekommt weiter die Dateien ihrer laufenden Version aus dem Vorrat, auch ohne Netz, bis „Aktualisieren“ getippt ist.
- [ ] **Side effects:** Im Vorrat `paula-<Kennung>` entsteht nichts unter `/web/…`. Einziger neuer sichtbarer Text ist die Notiz 9 zur neuen Version (`app.notiz.9.*`, de/en, Wortlaut vom Product Owner am 8.12.2026 gewählt, siehe Issue-Kommentar); die geänderten Dateien unter `paula/web/` ergeben einen neuen Stand der App. Weitere sichtbare Texte, neue Berechtigungen, neue Abhängigkeiten oder geänderte AppStorage-Schlüssel entstehen nicht.
- [ ] **AC-1:** (Test 1) Given eine Seite ohne Event (`/`, `/neu`, `/link`, `/admin`) unter Kontrolle des Helfers / When `ausliefern(wort)` eine neue `app.css` bereitstellt und die Seite neu geladen wird, ohne „Aktualisieren“ in der App / Then kommt die neue `app.css` an und die Probe-Zeile gilt (Chromium und WebKit, je Seite).
- [ ] **AC-2:** (Test 2) Given die Infoseite `/` unter Kontrolle des Helfers / When ein Text im Katalog geändert und die Seite neu geladen wird / Then zeigt sie den neuen Text frisch vom Server (Chromium und WebKit).
- [ ] **AC-3:** (Test 3) Given die App `/e/…` und eine ausgelieferte neue Version / When die App neu geladen wird, ohne „Aktualisieren“ zu tippen / Then liefert sie weiter die alte `app.css` aus dem Vorrat; erst nach „Aktualisieren“ gilt die neue (Chromium und WebKit).
- [ ] **AC-4:** (Test 4) Given die App war online geöffnet / When das Netz fehlt und die App neu geladen wird / Then lädt sie wie bisher vollständig aus dem Vorrat (Chromium und WebKit).
- [ ] **AC-5:** (Test 5a, Wächter) Given die Seiten `/`, `/neu`, `/link`, `/admin` und die Skripte `seite.js`, `info.js`, `neu.js`, `link.js`, `betreiber.js` / When ihr Quelltext geprüft wird / Then verweist keines auf `/app/` oder `/api/texte/`.
- [ ] **AC-6:** (Test 5b) Given der Dienst / When `GET /web/schriften/*.woff2`, `GET /web/texte/de`, `GET /web/app.css` abgefragt werden / Then 200, `Cache-Control: no-cache`, `X-Content-Type-Options: nosniff`.
- [ ] **AC-7:** (Test 5c) Given eine unbekannte Sprache / When `GET /web/texte/<sprache>` abgefragt wird / Then verhält es sich wie `GET /api/texte/<sprache>` (Status, Inhalt, Köpfe).
- [ ] **AC-8:** (Test 5d) Given Pfade, die aus `paula/web/` hinausführen oder keine erlaubte Dateiart haben / When sie unter `/web/` abgefragt werden / Then 404, wie unter `/app/`.
- [ ] **AC-9:** (Test 6) Given ein Besuch von `/`, `/neu`, `/link`, `/admin` nach dem Öffnen der App / When der Vorrat `paula-<Kennung>` gelesen wird / Then liegt nichts unter `/web/` darin.
- [ ] **AC-10:** (Regression, Test 7) Given der gesamte Bestand / When `pytest tests/` läuft / Then grün, einschließlich der auf `/web/…` umgestellten Seitenprüfungen und der Tests #21, #24, #25 zu „Neue Version“.
- [ ] **AC-11:** (Doku) Given `docs/umsetzung.md` / When gelesen wird / Then beschreibt der Abschnitt Service Worker, dass der Helfer nur `/e/…`, `/app/…` und `/api/texte/…` abfängt und die Seiten ohne Event unter `/web/…` laden, und der Abschnitt Infoseite nennt die Adressen unter `/web/…`.
- [ ] **AC-12:** (Abnahme im Simulator) Given der Stand, den der Product Owner bekommt, im Browser WebKit mit iPhone-Profil (Playwright; die Web-App läuft auf dem iPhone in WebKit) / When die App `/e/…` einmal geöffnet (Helfer installiert), danach `/` geladen wird / Then ist der Knopf „Zu deinen Events“ lesbar und die App zeigt „Ohne Netz“ weiter; Bildschirmfoto als Beleg mit erfundenen Daten.

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
