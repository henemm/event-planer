# Adversary Dialog — sw-vorrat-nur-app
Spec: docs/specs/bugfix/sw-vorrat-nur-app.md
Datum: 2026-12-08 22:40

## Checkliste
- [x] **Input:** Aufruf von `/`, `/neu`, `/link`, `/admin` in einem Browser, dessen Seite vom Helfer betreut wird (Helfer vorher über `/e/…` installiert).
- [x] **Output:** Gestaltung, Skripte, Symbole, Infobilder und Texte dieser Seiten kommen immer vom Server (`/web/…`), nie aus dem Vorrat. Die App unter `/e/…` bekommt weiter die Dateien ihrer laufenden Version aus dem Vorrat, auch ohne Netz, bis „Aktualisieren“ getippt ist.
- [x] **Side effects:** Im Vorrat `paula-<Kennung>` entsteht nichts unter `/web/…`. Einziger neuer sichtbarer Text ist die Notiz 9 zur neuen Version (`app.notiz.9.*`, de/en, Wortlaut vom Product Owner am 8.12.2026 gewählt, siehe Issue-Kommentar); die geänderten Dateien unter `paula/web/` ergeben einen neuen Stand der App. Weitere sichtbare Texte, neue Berechtigungen, neue Abhängigkeiten oder geänderte AppStorage-Schlüssel entstehen nicht.
- [x] **AC-1:** (Test 1) Given eine Seite ohne Event (`/`, `/neu`, `/link`, `/admin`) unter Kontrolle des Helfers / When `ausliefern(wort)` eine neue `app.css` bereitstellt und die Seite neu geladen wird, ohne „Aktualisieren“ in der App / Then kommt die neue `app.css` an und die Probe-Zeile gilt (Chromium und WebKit, je Seite).
- [x] **AC-2:** (Test 2) Given die Infoseite `/` unter Kontrolle des Helfers / When ein Text im Katalog geändert und die Seite neu geladen wird / Then zeigt sie den neuen Text frisch vom Server (Chromium und WebKit).
- [x] **AC-3:** (Test 3) Given die App `/e/…` und eine ausgelieferte neue Version / When die App neu geladen wird, ohne „Aktualisieren“ zu tippen / Then liefert sie weiter die alte `app.css` aus dem Vorrat; erst nach „Aktualisieren“ gilt die neue (Chromium und WebKit).
- [x] **AC-4:** (Test 4) Given die App war online geöffnet / When das Netz fehlt und die App neu geladen wird / Then lädt sie wie bisher vollständig aus dem Vorrat (Chromium und WebKit).
- [x] **AC-5:** (Test 5a, Wächter) Given die Seiten `/`, `/neu`, `/link`, `/admin` und die Skripte `seite.js`, `info.js`, `neu.js`, `link.js`, `betreiber.js` / When ihr Quelltext geprüft wird / Then verweist keines auf `/app/` oder `/api/texte/`.
- [x] **AC-6:** (Test 5b) Given der Dienst / When `GET /web/schriften/*.woff2`, `GET /web/texte/de`, `GET /web/app.css` abgefragt werden / Then 200, `Cache-Control: no-cache`, `X-Content-Type-Options: nosniff`.
- [x] **AC-7:** (Test 5c) Given eine unbekannte Sprache / When `GET /web/texte/<sprache>` abgefragt wird / Then verhält es sich wie `GET /api/texte/<sprache>` (Status, Inhalt, Köpfe).
- [x] **AC-8:** (Test 5d) Given Pfade, die aus `paula/web/` hinausführen oder keine erlaubte Dateiart haben / When sie unter `/web/` abgefragt werden / Then 404, wie unter `/app/`.
- [x] **AC-9:** (Test 6) Given ein Besuch von `/`, `/neu`, `/link`, `/admin` nach dem Öffnen der App / When der Vorrat `paula-<Kennung>` gelesen wird / Then liegt nichts unter `/web/` darin.
- [x] **AC-10:** (Regression, Test 7) Given der gesamte Bestand / When `pytest tests/` läuft / Then grün, einschließlich der auf `/web/…` umgestellten Seitenprüfungen und der Tests #21, #24, #25 zu „Neue Version“.
- [x] **AC-11:** (Doku) Given `docs/umsetzung.md` / When gelesen wird / Then beschreibt der Abschnitt Service Worker, dass der Helfer nur `/e/…`, `/app/…` und `/api/texte/…` abfängt und die Seiten ohne Event unter `/web/…` laden, und der Abschnitt Infoseite nennt die Adressen unter `/web/…`.
- [x] **AC-12:** (Abnahme im Simulator) Given der Stand, den der Product Owner bekommt, im Browser WebKit mit iPhone-Profil (Playwright; die Web-App läuft auf dem iPhone in WebKit) / When die App `/e/…` einmal geöffnet (Helfer installiert), danach `/` geladen wird / Then ist der Knopf „Zu deinen Events“ lesbar und die App zeigt „Ohne Netz“ weiter; Bildschirmfoto als Beleg mit erfundenen Daten.

## Dialog

### Runde 1
**Adversary:** Behauptung: Seiten ohne Event laden nie /app/ oder /api/texte/. Ich suche indirekte Wege (CSS, Importe, Manifest, Bilder, Vorrat).
- Quelltext-Suche in seite.js, info.js, neu.js, link.js, betreiber.js und den vier Seiten: keine /app/- oder /api/texte/-Adresse mehr. Importe sind relativ (`./seite.js`), Schriften in app.css `url(schriften/…)` relativ, also /web/schriften/…; die Seiten haben keinen Manifest-Link.
- Eigener Lauf (WebKit, iPhone-13-Profil): App /e/… geöffnet, Helfer aktiv und steuernd, danach `/`. Geladene Pfade der Infoseite: /web/app.css, /web/info.js, /web/seite.js, /web/schriften/*.woff2, /web/texte/de; nichts unter /app/ oder /api/texte/. Der Vorrat enthält nur /app/… und /api/texte/…, nichts unter /web/. Bildschirmfoto: docs/artifacts/sw-vorrat-nur-app/adversary-screenshot.png (Knopf „Zu deinen Events“ weiß auf Grün, lesbar).
- Ohne Netz (gleicher Lauf): App /e/… neu geladen, zeigt „Weihnachtstage“ und „Ohne Netz, Haken werden nachgetragen“.
- sw.js (unverändert, Zeilen 74-75) fängt nur /e/ ohne Suchteil, /app/, /api/texte/ ab; /web/ geht ins Netz (Lauf oben bestätigt es).
- Routen: `/web/texte/{sprache}` steht vor `/web/{pfad:.+}` (dienst.py:550-551); /web/texte/de liefert JSON, /web/texte/.. 404.
**Implementierer:** (Diff und grüne Läufe in green-targeted.txt)

### Runde 2
**Adversary:** Pfad-Traversal und Sonderfälle unter /web/ mit eigenem Dienst: /web/%2e%2e/dienst.py, /web/..%2fdienst.py, /web//etc/passwd, /web/%2fetc%2fpasswd, /web/info/..%2f..%2fdienst.py, /web/.%2e/.%2e/etc/passwd, /web/texte/, /web/texte/de/x, /web/info/ alle 404. /web/texte/%2e%2e%2fapp.css liefert den deutschen Katalog (wie /api/texte/…, kein Dateizugriff). Köpfe unter /web/: no-cache, nosniff. Gezielter Browserlauf (Chromium und WebKit): `pytest tests/test_oberflaeche.py -k "ohne_event or landen_nicht or neue_gestaltung or infoseite_zeigt_neue or infoseite_zeigt_vier or ohne_netz or aktualisieren"`: 23 passed (Datei adversary-targeted-run.txt). test_auslieferung -k "web or seiten_ohne or notiz": 22 passed; Notiz-Tests: 9 passed (notizen_stand.json Eintrag 9, Texte in texte_de.py/texte_en.py, nur Notiz 9 neu).
Gefunden: `/web/app.css%00.js` (NUL-Byte) gibt 500 statt 404; dasselbe unter /app/ (Bestand, nicht neu, siehe F001).
**Implementierer:** offen

## Findings und Confirmations

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: paula/dienst.py:206
  Description: `app_datei` ruft `.resolve()` auf einen Pfad mit NUL-Byte auf; das wirft ValueError und ergibt 500. Unter dem neuen Pfad /web/ gleich wie unter /app/ (Bestand).
  Spec requirement: AC-8 — Pfade ohne erlaubte Dateiart unter /web/: 404 wie unter /app/
  Conflict: Verhält sich exakt wie /app/ (500 beide), also keine Abweichung von AC-8; nur ein schon vorher vorhandener Schönheitsfehler, keine Sicherheitslücke (kein Dateizugriff).
  Remediation: Optional `ValueError` fangen und 404 liefern; eigener Auftrag, nicht für diesen Fix.

Confirmation:
  AC: Input/Output
  Code reference: paula/web/seite.js:17
  Evidence: Beide Textabrufe (Zeile 17 und 67) gehen an /web/texte/; eigener WebKit-Lauf zeigt nur /web/…-Abrufe der Infoseite.
  Status: CONFIRMED

Confirmation:
  AC: AC-1, AC-2, AC-9
  Code reference: paula/web/info.js:66
  Evidence: Infobilder von /web/info/…; Tests neue_gestaltung (je Seite, Chromium und WebKit), infoseite_zeigt_neue_texte, seiten_ohne_event_landen_nicht_im_vorrat bestanden.
  Status: CONFIRMED

Confirmation:
  AC: AC-3, AC-4
  Code reference: paula/dienst.py:549
  Evidence: /app/{pfad} bleibt unverändert; Tests zu „Neue Version“ und „ohne Netz“ bestanden (23 passed), eigener Lauf: App offline neu geladen zeigt Titel und Netzhinweis.
  Status: CONFIRMED

Confirmation:
  AC: AC-5, AC-6, AC-7, AC-8
  Code reference: paula/dienst.py:550
  Evidence: Routen /web/texte/{sprache} vor /web/{pfad:.+}; test_seiten_ohne_event_verweisen_nicht_auf_den_vorrat, test_web_adressen_mit_den_koepfen_der_app, test_web_texte_wie_api_texte, test_web_weist_ab_wie_app bestanden; eigene Traversal-Proben 404.
  Status: CONFIRMED

Confirmation:
  AC: Side effects (Notiz 9)
  Code reference: paula/texte_de.py:186
  Evidence: app.notiz.9.satz/punkt.1 mit Gegenstück paula/texte_en.py:185; Test auf Notizen-Stand bestanden; kein weiterer sichtbarer Text im Diff.
  Status: CONFIRMED

Confirmation:
  AC: Side effects (Notiz 9, Englisch)
  Code reference: paula/texte_en.py:185
  Evidence: Zeilen 185-186 tragen app.notiz.9.satz („The start page now shows what’s new right away.“) und app.notiz.9.punkt.1 („Until now, it could keep showing the old version on the iPhone for a while.“); Wortlaut stimmt mit dem Issue-#47-Kommentar des PO (8.12.2026) überein, Schlüssel passen zu texte_de.py:186-187.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: tests/test_auslieferung.py:1198
  Evidence: Gesamte Suite 542 passed laut docs/artifacts/sw-vorrat-nur-app/green-targeted.txt (nicht neu gelaufen, nur gezielt wiederholt).
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: docs/umsetzung.md:97
  Evidence: Abschnitt Service Worker nennt /e/…, /app/…, /api/texte/… und /web/…; Infoseite (Zeile 259) nennt /web/info.js, /web/app.css, /web/info/…, /web/texte/<sprache>; Routentabelle ergänzt.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: tests/test_oberflaeche.py:2791
  Evidence: Eigener WebKit-Lauf mit iPhone-13-Profil (Fixture-Muster versionen), erfundene Daten aus tests/beispiel.py; Bildschirmfoto adversary-screenshot.png zeigt lesbaren Knopf; App offline zeigt „Ohne Netz“.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 23 passed (gezielt, Chromium und WebKit) + 22 passed + 9 passed, 0 failed, 0 übersprungen; Gesamtsuite zuvor 542 passed.
Edge cases: Traversal unter /web/ alles 404; NUL-Byte 500 wie im Bestand (F001, LOW).
Regressions: keine.
Checklist: 15/15 points proven.

## Geprüfte Dateien

- sha256:8fad95a0bfc50439185aa7eb2f65274b100dd6689ff9636d80dfa55ffdcae6bf  docs/umsetzung.md
- sha256:d1b0dde66224188892ae2ff37047c4a60986bef0797279eb7f67eec9094f1ab9  paula/dienst.py
- sha256:4c79d43d3d9217df1c0bfe318917977c1b84b579eed5b63abcaf3147f1c56447  paula/texte_de.py
- sha256:cb3b214b8ff68783c045ace0e60d395404fa752a2176f9984031ac3f51153e04  paula/web/info.js
- sha256:188e11f3579637685f3f64efc7fa8e47fcd8c4aa3f08c410828ed197218151b5  paula/web/seite.js
- sha256:ab68460f8357f18eba5de34a49e3ffebc1dccca000aea3e07ba3eb45df8f556d  tests/test_auslieferung.py
- sha256:ce4a7d8dc4e2873c95d326ff6f03b6d898de6cc9b00a8155c2f4156baf0ed620  tests/test_oberflaeche.py

## Prüfbasis

- base: f75af03c9e78ad2b623cc00150c9d211d748c4a5
- blob:24a624581a0856239fca9d7534b0b70b69f25ada  docs/umsetzung.md
- blob:77d0dd2049f2158a86d204378a5a54951429fd5a  paula/dienst.py
- blob:6037f8798ca3a7b2135848b1580febb371680d81  paula/texte_de.py
- blob:f05d8fcada0d68d94d39d3d8f9979e2098f2bb60  paula/web/info.js
- blob:2c24779ea69ce13e849e8304fec56f1d88587169  paula/web/seite.js
- blob:a6b4ff4c3addba88bd5785327b5ee90da552b3fe  tests/test_auslieferung.py
- blob:b1e71e91ad9e2b8bf29bfc1b09c8f4cd19d9120f  tests/test_oberflaeche.py
- fp:5d6db8119e5490d6e2f325f9d525b0e72c3e9666e1d9e647175bf71dc264e15b  docs/umsetzung.md
- fp:a645d936f0389c02ad64167a92153bddef8ce15ebc4693c65325e4c2c46411fc  paula/dienst.py
- fp:5c7ab3a16470d46d9f49cf7ff68f8a59fa07d8d3a8a18de5013d87da602aeb32  paula/texte_de.py
- fp:c14e6c1ea9debd79248639627d05e55201e6cf3192bba251a62ca44462e462b3  paula/web/info.js
- fp:99149ab1c5e91e1a42ed359cd937e160ebb0b0707798fa405dcfcc60420014da  paula/web/seite.js
- fp:fafce17a6471efd3a88aad4185d57f3e5b336d5bd7257b8b742f25225ccd183a  tests/test_auslieferung.py
- fp:dc7e250709aae9318a6a7dd36a19f15ae5d0c69db4e3180b7e60df050c6c3d37  tests/test_oberflaeche.py

## Geprüfte Dateien

- sha256:8fad95a0bfc50439185aa7eb2f65274b100dd6689ff9636d80dfa55ffdcae6bf  docs/umsetzung.md
- sha256:d1b0dde66224188892ae2ff37047c4a60986bef0797279eb7f67eec9094f1ab9  paula/dienst.py
- sha256:4c79d43d3d9217df1c0bfe318917977c1b84b579eed5b63abcaf3147f1c56447  paula/texte_de.py
- sha256:cb3b214b8ff68783c045ace0e60d395404fa752a2176f9984031ac3f51153e04  paula/web/info.js
- sha256:188e11f3579637685f3f64efc7fa8e47fcd8c4aa3f08c410828ed197218151b5  paula/web/seite.js
- sha256:ab68460f8357f18eba5de34a49e3ffebc1dccca000aea3e07ba3eb45df8f556d  tests/test_auslieferung.py
- sha256:ce4a7d8dc4e2873c95d326ff6f03b6d898de6cc9b00a8155c2f4156baf0ed620  tests/test_oberflaeche.py

## Prüfbasis

- base: f75af03c9e78ad2b623cc00150c9d211d748c4a5
- blob:24a624581a0856239fca9d7534b0b70b69f25ada  docs/umsetzung.md
- blob:77d0dd2049f2158a86d204378a5a54951429fd5a  paula/dienst.py
- blob:6037f8798ca3a7b2135848b1580febb371680d81  paula/texte_de.py
- blob:f05d8fcada0d68d94d39d3d8f9979e2098f2bb60  paula/web/info.js
- blob:2c24779ea69ce13e849e8304fec56f1d88587169  paula/web/seite.js
- blob:a6b4ff4c3addba88bd5785327b5ee90da552b3fe  tests/test_auslieferung.py
- blob:b1e71e91ad9e2b8bf29bfc1b09c8f4cd19d9120f  tests/test_oberflaeche.py
- fp:5d6db8119e5490d6e2f325f9d525b0e72c3e9666e1d9e647175bf71dc264e15b  docs/umsetzung.md
- fp:a645d936f0389c02ad64167a92153bddef8ce15ebc4693c65325e4c2c46411fc  paula/dienst.py
- fp:5c7ab3a16470d46d9f49cf7ff68f8a59fa07d8d3a8a18de5013d87da602aeb32  paula/texte_de.py
- fp:c14e6c1ea9debd79248639627d05e55201e6cf3192bba251a62ca44462e462b3  paula/web/info.js
- fp:99149ab1c5e91e1a42ed359cd937e160ebb0b0707798fa405dcfcc60420014da  paula/web/seite.js
- fp:fafce17a6471efd3a88aad4185d57f3e5b336d5bd7257b8b742f25225ccd183a  tests/test_auslieferung.py
- fp:dc7e250709aae9318a6a7dd36a19f15ae5d0c69db4e3180b7e60df050c6c3d37  tests/test_oberflaeche.py

## Geprüfte Dateien

- sha256:8fad95a0bfc50439185aa7eb2f65274b100dd6689ff9636d80dfa55ffdcae6bf  docs/umsetzung.md
- sha256:d1b0dde66224188892ae2ff37047c4a60986bef0797279eb7f67eec9094f1ab9  paula/dienst.py
- sha256:4c79d43d3d9217df1c0bfe318917977c1b84b579eed5b63abcaf3147f1c56447  paula/texte_de.py
- sha256:920d4c8209cd54b5a52676544c65ebb2df9e50c6798224a179caa2af3b056871  paula/texte_en.py
- sha256:cb3b214b8ff68783c045ace0e60d395404fa752a2176f9984031ac3f51153e04  paula/web/info.js
- sha256:188e11f3579637685f3f64efc7fa8e47fcd8c4aa3f08c410828ed197218151b5  paula/web/seite.js
- sha256:ab68460f8357f18eba5de34a49e3ffebc1dccca000aea3e07ba3eb45df8f556d  tests/test_auslieferung.py
- sha256:ce4a7d8dc4e2873c95d326ff6f03b6d898de6cc9b00a8155c2f4156baf0ed620  tests/test_oberflaeche.py

## Prüfbasis

- base: f75af03c9e78ad2b623cc00150c9d211d748c4a5
- blob:24a624581a0856239fca9d7534b0b70b69f25ada  docs/umsetzung.md
- blob:77d0dd2049f2158a86d204378a5a54951429fd5a  paula/dienst.py
- blob:6037f8798ca3a7b2135848b1580febb371680d81  paula/texte_de.py
- blob:6045d657e31d57f75e8d6e08c0e8a2bb08652df9  paula/texte_en.py
- blob:f05d8fcada0d68d94d39d3d8f9979e2098f2bb60  paula/web/info.js
- blob:2c24779ea69ce13e849e8304fec56f1d88587169  paula/web/seite.js
- blob:a6b4ff4c3addba88bd5785327b5ee90da552b3fe  tests/test_auslieferung.py
- blob:b1e71e91ad9e2b8bf29bfc1b09c8f4cd19d9120f  tests/test_oberflaeche.py
- fp:5d6db8119e5490d6e2f325f9d525b0e72c3e9666e1d9e647175bf71dc264e15b  docs/umsetzung.md
- fp:a645d936f0389c02ad64167a92153bddef8ce15ebc4693c65325e4c2c46411fc  paula/dienst.py
- fp:5c7ab3a16470d46d9f49cf7ff68f8a59fa07d8d3a8a18de5013d87da602aeb32  paula/texte_de.py
- fp:befdbb21465fe510d0117302e3b8ff087e8ac86ae0176bd673dcf0ed9119c73b  paula/texte_en.py
- fp:c14e6c1ea9debd79248639627d05e55201e6cf3192bba251a62ca44462e462b3  paula/web/info.js
- fp:99149ab1c5e91e1a42ed359cd937e160ebb0b0707798fa405dcfcc60420014da  paula/web/seite.js
- fp:fafce17a6471efd3a88aad4185d57f3e5b336d5bd7257b8b742f25225ccd183a  tests/test_auslieferung.py
- fp:dc7e250709aae9318a6a7dd36a19f15ae5d0c69db4e3180b7e60df050c6c3d37  tests/test_oberflaeche.py
