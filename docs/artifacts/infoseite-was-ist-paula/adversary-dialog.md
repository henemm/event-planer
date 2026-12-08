# Adversary Dialog — infoseite-was-ist-paula
Spec: docs/specs/feature/infoseite-was-ist-paula.md
Datum: 2026-12-08 17:42

## Checkliste
- [x] **Input:** Aufruf von `GET /`, mit oder ohne `?sprache=de|en`, mit oder ohne gemerkte Events im Gerät.
- [x] **Output:** Die Infoseite in der gewählten Sprache (`?sprache=` vor Browsersprache, sonst Deutsch); Knopf „Zu deinen Events“ nur, wenn das Gerät ein Event kennt und `paula.zuletzt` in `paula.events` steht, mit Ziel `/e/<schlüssel>`; vier Bilder zum Blättern mit Zähler; drei Gespräche; vier Schritte; „Link verloren?“ oben und unten (Ziel `/link`).
- [x] **Side effects:** Keine. Die Seite schreibt nichts ins Gerät, ruft keine Schnittstelle außer `/api/texte/<sprache>` auf und lädt nichts von fremden Servern.
- [x] **AC-01 (Startseite):** GIVEN der laufende Dienst WHEN `GET /` (ohne Weiterleitung folgen) aufgerufen wird THEN antwortet er mit Status 200 (nicht 302), der Inhalt verweist auf `/app/info.js`, `Content-Security-Policy` enthält `default-src 'self'`, `Referrer-Policy` ist `no-referrer`, `X-Content-Type-Options` ist `nosniff`, und im HTML steht `<meta name="robots" content="noindex">`. Test: `tests/test_auslieferung.py::test_seiten_ohne_event_mit_strengen_koepfen` (angepasst: nimmt `/` in die Schleife der Seiten mit Skript auf und entfernt die Erwartung `302 /link`) und `tests/test_auslieferung.py::test_infoseite_wird_unter_der_startadresse_ausgeliefert`.
- [x] **AC-02 (`/link` unverändert):** GIVEN der laufende Dienst WHEN `GET /link` aufgerufen wird THEN gilt weiter 200, `/app/link.js` und die strengen Köpfe; `link.html`, `link.js` und `POST /api/link` sind unverändert. Test: `tests/test_auslieferung.py::test_seiten_ohne_event_mit_strengen_koepfen`.
- [x] **AC-03 (nichts Fremdes, Texte vorhanden):** GIVEN `info.html` und `info.js` WHEN sie geprüft werden THEN enthalten sie keine Adresse eines fremden Servers (`https?://` außer `www.w3.org`), kein `style=`, und jeder Schlüssel aus `te('…')`/`t('…')` steht in beiden Katalogen. Test: `tests/test_auslieferung.py::test_seiten_laden_nichts_fremdes_und_kennen_ihre_texte` (Dateiliste um `info.html` und `info.js` erweitert).
- [x] **AC-04 (Bilder ausgeliefert):** GIVEN `paula/web/info/` WHEN `GET /app/info/<name>-<sprache>.webp` für `wer`, `tag`, `zeitraum`, `eintrag` in `de` und `en` aufgerufen wird THEN antwortet der Dienst jeweils mit 200 und `Content-Type: image/webp` (Köpfe `nosniff`, `no-cache`); der Inhalt beginnt mit `RIFF` und enthält `WEBP`; alle acht Bilder zusammen sind kleiner als 600 KB; Pfade außerhalb von `paula/web` und unbekannte Endungen liefert der Dienst weiter nicht aus (404). Test: `tests/test_auslieferung.py::test_infobilder_je_sprache_mit_richtigem_typ`.
- [x] **AC-05 (Kataloge vollständig und gleichschlüsselig):** GIVEN beide Kataloge WHEN die Schlüssel `app.info.*` gelesen werden THEN gibt es in beiden dieselben Schlüssel (Tabelle „Textschlüssel“ vollständig: titel, lead, zu, kein_link, link, prinzipien, 9 Prinzipien je Titel und Text, bilder, bilder.ein, 4 Bildunterschriften, Zähler, die zwei Knopfnamen, gespraeche, gespraeche.ein, drei Gespräche mit Titel, Person und Zeilen, Sprecher `claude`, schritte, 4 Schritte, Sprache, Sprachnamen), kein Wert ist leer, der Wortlaut entspricht dem Entwurf (Stichproben: `app.info.titel`, `app.info.zu`, `app.info.link`, `app.info.gespraech.heute.1`), und kein sichtbarer Text steht im Code. Test: `tests/test_auslieferung.py::test_texte_der_infoseite_in_beiden_katalogen`.
- [x] **AC-06 (Notiz 6 und Stand):** GIVEN die Kataloge und `tests/notizen_stand.json` WHEN sie geprüft werden THEN hat Notiz 6 in beiden Sprachen den Wortlaut der Tabelle (ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), die Notiznummern laufen lückenlos 1 bis 6, der letzte Eintrag der Datei ist der Stand der App mit dem Wert 6, und die Stände 1 bis 5 stehen unverändert davor. Test: `tests/test_auslieferung.py::test_wortlaut_der_notiz_zur_infoseite` und die bestehenden `tests/test_auslieferung.py::test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.
- [x] **AC-07 (Aufbau):** GIVEN ein Gerät ohne gemerktes Event, Browsersprache Deutsch, Handybreite WHEN `/` geöffnet ist THEN steht oben der Kopf „Paula plant“ mit dem Verweis „Link verloren?“ (Ziel `/link`), darunter genau eine `h1` „Was ist Paula?“ mit Einleitung und dem Hinweis auf den Link; danach in dieser Reihenfolge „So funktioniert Paula“ mit neun Kacheln, „So sieht Paula aus“ mit vier Bildern, „Beispiele aus dem Gespräch mit Claude“ mit drei Gesprächen, „So fängst du an“ als nummerierte Liste mit vier Schritten und der Fuß mit „Link verloren?“ (Ziel `/link`) und dem Sprachumschalter; es gibt keinen Knopf „Zu deinen Events“ und keinen Probe-Kasten „Entwurf“. Test: `tests/test_oberflaeche.py::test_infoseite_hat_den_aufbau`.
- [x] **AC-08 (Sprechblasen):** GIVEN die Gespräche WHEN sie gezeichnet sind THEN steht in jedem Gespräch die erste und dritte Zeile als Sprechblase der Person rechts (`.blase.person`) mit dem Etikett des Sprechers (Ida, Tom bzw. Karl) und die zweite und vierte als Sprechblase von Claude links (`.blase.claude`) mit dem Etikett „Claude“; das Gespräch „Was ist noch offen?“ hat genau zwei Blasen, die anderen beiden vier; die Blasen der Person liegen rechts von denen von Claude (Lage per Begrenzungsrahmen). Test: `tests/test_oberflaeche.py::test_infoseite_gespraeche_als_sprechblasen`.
- [x] **AC-09 (Bilder):** GIVEN die Galerie WHEN sie geladen ist THEN gibt es vier Bilder in der Reihenfolge `wer`, `tag`, `zeitraum`, `eintrag` mit Quelle `/app/info/<name>-de.webp` (in Englisch `-en.webp`), jedes mit nicht leerem `alt` (gleich der Bildunterschrift), alle sind geladen (`naturalWidth > 0`). Test: `tests/test_oberflaeche.py::test_infoseite_zeigt_vier_bilder_je_sprache`.
- [x] **AC-10 (Knopf nur bei bekanntem Event):** GIVEN `localStorage` `paula.events` enthält zwei Events (erfundene Schlüssel `weihnacht` und `silvester`) und `paula.zuletzt` ist `silvester` WHEN `/` geöffnet wird THEN steht oben ein Knopf „Zu deinen Events“ mit Ziel `/e/silvester` (englisch: “To your events”); fehlt `paula.zuletzt`, steht er nicht in `paula.events`, ist `paula.events` kaputt (kein JSON) oder wirft das Lesen (per Init-Skript), dann gibt es keinen Knopf und keinen Skriptfehler; die Infoseite bleibt in allen Fällen die Seite (keine Weiterleitung). Test: `tests/test_oberflaeche.py::test_knopf_zu_deinen_events_nur_bei_bekanntem_event`.
- [x] **AC-11 (`?sprache=` vor Browsersprache):** GIVEN Browsersprache Deutsch WHEN `/?sprache=en` geöffnet wird THEN ist die Seite englisch (`lang="en"`, Titel “What is Paula?”); GIVEN Browsersprache Englisch WHEN `/?sprache=de` THEN deutsch; GIVEN `/?sprache=fr` oder kein Parameter THEN gilt die Browsersprache (Deutsch, wenn keine der beiden). Test: `tests/test_oberflaeche.py::test_infoseite_sprache_per_adresse_vor_browsersprache`.
- [x] **AC-12 (Umschalter):** GIVEN die Seite im Fuß WHEN sie gezeichnet ist THEN sind „Deutsch“ und „English“ Links (`a`) auf `?sprache=de` und `?sprache=en`, der Link der gewählten Sprache hat `aria-current="true"` (der andere nicht), beide sind mindestens 44 px hoch, und ein Tipp auf den anderen schaltet die ganze Seite um (Titel, Bildunterschriften, Gespräche, Schritte, Bilder `-en`). Test: `tests/test_oberflaeche.py::test_infoseite_umschalter_mit_aria_current`.
- [x] **AC-13 (Galerie blättert):** GIVEN die Galerie auf Handybreite WHEN „›“ getippt wird THEN rollt sie zum nächsten Bild und der Zähler zeigt „Bild 2 von 4“ (englisch “Picture 2 of 4”); „‹“ geht zurück; bei Fokus auf der Galerie blättern die Pfeiltasten rechts und links genauso; am ersten und letzten Bild bleibt die Galerie stehen, ohne Fehler; die Knöpfe sind mindestens 44 px breit und hoch und haben einen zugänglichen Namen. Test: `tests/test_oberflaeche.py::test_infoseite_galerie_blaettert_mit_knoepfen_und_tasten`.
- [x] **AC-14 (Kein seitliches Rollen):** GIVEN die Seite WHEN sie auf 390 und auf 320 Pixel Breite in Deutsch und Englisch gezeichnet ist THEN ist die Seite nicht breiter als das Fenster (`kein_seitliches_rollen`); nur die Galerie rollt in sich. Test: `tests/test_oberflaeche.py::test_infoseite_rollt_am_handy_nicht_seitlich`.
- [x] **AC-15 (axe hell und dunkel):** GIVEN die Seite in Deutsch und Englisch, je hell und dunkel (`emulate_media`), auf Handybreite WHEN geprüft THEN meldet axe keinen Verstoß gegen `color-contrast` und keinen schweren oder kritischen Verstoß; es gibt genau eine `h1`, die Überschriften folgen aufeinander (`h1`, `h2`, `h3`), jedes Bild hat Alternativtext. Test: `tests/test_oberflaeche.py::test_infoseite_zugaenglich_hell_und_dunkel`.
- [x] **AC-16 (Werkzeug erzeugt wiederholbare Bilder):** GIVEN `werkzeuge/infobilder.py` WHEN es läuft THEN erzeugt es acht WebP-Dateien `paula/web/info/<name>-<sprache>.webp` (585 × 1050 Pixel) aus dem erfundenen Beispiel-Event, in der Sprache des Dateinamens (Englisch mit Locale `en-GB` und Event-Sprache `en`), mit fester Uhr (zweiter Tag, 10:00), ohne Installationshinweis (`paula.installhinweis` = `1`) und ohne die echte Anlagezeit des Eintrags („Angelegt, …“) im Bild; es lädt nichts von fremden Servern. Prüfung: Das Werkzeug wird beim Bau einmal gelaufen; der Test `tests/test_auslieferung.py::test_infobilder_je_sprache_mit_richtigem_typ` belegt Vorhandensein, Typ und Größe, und `tests/test_auslieferung.py::test_infobilder_werkzeug_benennt_die_bilder` belegt, dass die Namensliste des Werkzeugs (`BILDER`, `SPRACHEN`) mit den Dateien und mit den Schlüsseln `app.info.bild.<name>` übereinstimmt. Die Durchsicht der Bildinhalte ist Abnahme von Hand (siehe Definition of Done).
- [x] **AC-17 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/umsetzung.md` und `docs/produkt.md` gelesen werden THEN steht in `docs/umsetzung.md` der neue Abschnitt „Infoseite „Was ist Paula?“ (Issue #40)“ (Auslieferung unter `/`, Dateien, Sprachwahl per `?sprache=`, Knopf „Zu deinen Events“ mit den Schlüsseln `paula.zuletzt` und `paula.events`, Bilder und Aufruf des Werkzeugs, Textschlüssel, Notiz 6, Hinweis zu `/neu`), die Zeile `GET /` in der Schnittstellentabelle lautet „liefert die Infoseite“ (nicht mehr „leitet nach `/link`“) samt Zeile in der Paketliste; in `docs/produkt.md` ist der Satz zu „Link verloren?“ so geändert, dass die Seite unter `/link` liegt und die blanke Adresse die Infoseite zeigt. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Dialog

### Runde 1
**Adversary:** Zielgerichtete Tests gelaufen: tests/test_auslieferung.py komplett (39 passed), tests/test_oberflaeche.py -k "infoseite or knopf_zu or startseite or link" (13 passed), tests/test_dienst.py -k "notiz or version" (3 passed). Unverändertheit: `git diff --stat 39901e7~5..HEAD -- app.js sw.js link.html link.js` leer. Ersetzte Testzeile: expect.poll -> wait_for_function mit derselben Bedingung (complete && naturalWidth > 0), gleiche Frist 5000 ms, Element-Handle des gleichen Bildes; nicht schwächer (wirft bei Zeitüberschreitung).
**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Angriffe per Code-Lesung: paula.events null/Objekt/Zahl -> Array.isArray-Prüfung, Einträge null -> `e && e.s`; Lesefehler -> try/catch; Schlüssel mit Sonderzeichen -> encodeURIComponent, Text per textContent; `?sprache=EN`/leer/fr -> nur exakt de|en gelten, sonst Browsersprache, Rückfall de; Pfad-Traversal /app/ -> resolve + parents-Prüfung + Endungsliste (dienst.py:207-210); alt/figcaption/Texte laufen durch te() (escaped); kein style= und kein Inline-Skript in info.html (Skript per src); Galerie-Enden per Math.min/max geklemmt, letzter Rand per scrollWidth-Prüfung; Zähler hängt am scroll-Ereignis (auch Wischen); Bilder zusammen 239356 Byte < 600 KB; Notiz 6 in beiden Katalogen wörtlich gleich Spec (Tabelle Zeilen 152-154). Kein Bruch gefunden. Kontrast, 320 px, Umschalter, Galerie durch die laufenden Browsertests belegt (axe hell/dunkel, kein seitliches Rollen). Nicht selbst durchgeführt: Durchsicht der Bildinhalte (AC-16, Handabnahme) und die komplette Suite (kommt später).
**Implementierer:** (nicht beteiligt)

### Runde 3 — Nachprüfung nach Abgleich mit main (Zusammenführung mit ab3ba0b, #39)
**Adversary:** Diff f0bb1e0..7116bb8 und ab3ba0b..HEAD gelesen. Von #39 nichts verloren: neu.html, neu.js, mail.py, speicher.py, app.neu_event.*, fehler.zu_viele_events und Notiz 6 (DE und EN Zeile für Zeile gleich ab3ba0b) sind vorhanden; Stand-Datei hat 1..5, 6 (fe8f0cf0686a4d0f, wie in main), dann 7 (7613f64867e81e3c). Von #40 nichts verloren: Notiz 7 = Spec-Wortlaut (nur die Nummer verschoben), info.html/js/webp/seite.js/app.css/dienst.py unverändert. Keine doppelten Schlüssel außer dem schon in main doppelten app.name (vorher vorhanden, nicht neu). Gelockerter #39-Test (nummern[:6] statt ==, len >= 6 statt == 6): vertretbar, denn die Notiz-6-Schlüssel und der Wortlaut bleiben im selben Test festgenagelt, und der #40-Test test_wortlaut_der_notiz_zur_infoseite erzwingt lückenlos 1..7, genau 7 Stände, Stände 1..6 unverändert und Wert 7 zuletzt; zusammen nicht schwächer. #39-Test für `/` erwartet 200 und /app/info.js statt 302, richtig. Tests: tests/test_auslieferung.py 43 passed; tests/test_dienst.py -k "notiz or version or neu" 8 passed; tests/test_oberflaeche.py -k "infoseite or knopf_zu or neu or link" 41 passed; 0 failed, 0 übersprungen.
**Implementierer:** (nicht beteiligt)

## Bestätigungen
Confirmation:
  AC: AC-01, AC-02
  Code reference: paula/dienst.py:229
  Evidence: wurzel_seite liefert info.html mit _SEITE_KOEPFE statt 302; link.html/link.js unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-04
  Code reference: paula/dienst.py:33
  Evidence: .webp -> image/webp, nosniff, no-cache, Traversal-Schutz 207-210; Test grün, 239356 Byte.
  Status: CONFIRMED

Confirmation:
  AC: AC-03, AC-05, AC-06
  Code reference: paula/texte_de.py:179
  Evidence: Notiz 6 DE wörtlich wie Spec, EN paula/texte_en.py:177; Katalog-Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-07..AC-10, Output, Side effects
  Code reference: paula/web/info.js:12
  Evidence: bekanntesEvent robust, Ziel encodeURIComponent, schreibt nichts, Aufbau/Sprechblasen/Bilder/Knopf-Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-11, AC-12
  Code reference: paula/web/seite.js:61
  Evidence: ?sprache=de|en vor Browsersprache, aria-current in info.js; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-13..AC-15, Input
  Code reference: paula/web/info.js:24
  Evidence: stelle/blaettern mit Klemmung an den Enden; Galerie-, 320px- und axe-Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: werkzeuge/infobilder.py:16
  Evidence: BILDER/SPRACHEN, en-GB, feste Uhr, installhinweis=1; Namenstest grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-17
  Code reference: paula/dienst.py:230
  Evidence: docs/umsetzung.md Abschnitt Infoseite, Tabellenzeile GET /, produkt.md angepasst (Diff gelesen).
  Status: CONFIRMED


Confirmation:
  AC: Abdeckung der geänderten Dateien
  Code reference: paula/texte_en.py:179
  Evidence: EN-Katalog Notiz 6 und app.info.* gleichschlüsselig (Test grün)
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 55 passed, 0 failed, 0 übersprungen (gezielt; volle Suite steht aus)
Edge cases: alle geprüft, keine gebrochen
Regressions: keine gefunden
Checklist: 20/20 Punkte belegt (AC-16 Bildinhalt und AC-17 Doku: Handabnahme, Doku-Diff gelesen)

## Geprüfte Dateien

- sha256:0c498e41c418fc5f9b4cfc02ac6342cb957cb5ef17b63c739603be0191e9dfcc  paula/dienst.py
- sha256:177661504bd040d3b000d21674b5a37f250deae51e7ff77ffae50c29638543f0  paula/texte_de.py
- sha256:414846bf1ceb0e726443f52ef606c1080e6d664da136bd9d733234fe3c2145f0  paula/texte_en.py
- sha256:301c64d9beb7fe06a8b80cdaed62103ce0ba425dbe6236f2f37f694a3d66dcad  paula/web/info.js
- sha256:e62fb8bc01331ef9098cbc9a70a79b9eab627259baee395e2e5828c1d762264c  paula/web/seite.js
- sha256:55c4d4fa32bc2e16a980dd4b3e68936ded2dca9490a5bcda492b8d9688ad6713  werkzeuge/infobilder.py

## Prüfbasis

- base: f24ded3c87d9a15c80584f90c3d7b8db5255f078
- blob:e0d2bacede0616b1d42e9f90d224d497ee6b9624  paula/dienst.py
- blob:49f09c25758b4e7b62502a90acf8a0a0d5a87cd5  paula/texte_de.py
- blob:0769aa2a3ae31e1cc8d16fde2262deade2bf56a3  paula/texte_en.py
- blob:af549e36fc61c60c30a676a73d49efbae44c521b  paula/web/info.js
- blob:e30fa9a87d1ca309a233d2967be5fbcadd241cc4  paula/web/seite.js
- blob:337614794b05afc4b786e39aa8af0729ed159dcb  werkzeuge/infobilder.py
- fp:5f6dfd50dc1a080c47e27aa0a98dd5673f1bbdbc92359aef9bdcdc0caa7e38e7  paula/dienst.py
- fp:9620d37af96b0256e5f88ad43f08311290d701e274271d59ae360c6a36f1af27  paula/texte_de.py
- fp:3d57cb11e99dd7418ca04867d1a4f7f75a02c30d8bdf1e3cf587f913153af39c  paula/texte_en.py
- fp:1dc719ef08754647fbd6869fe272aa9b36b5c39632f55a803d8b638db21155a2  paula/web/info.js
- fp:3d492245c1513e6c3a6766467ed8fd0dc83a3f7b5ca8aa5b063a671f4577b5b4  paula/web/seite.js
- fp:501de69b8c18fb966efa5b598d1a3557217c3815873998547f31f48e483f6620  werkzeuge/infobilder.py

## Geprüfte Dateien

- sha256:0c498e41c418fc5f9b4cfc02ac6342cb957cb5ef17b63c739603be0191e9dfcc  paula/dienst.py
- sha256:177661504bd040d3b000d21674b5a37f250deae51e7ff77ffae50c29638543f0  paula/texte_de.py
- sha256:414846bf1ceb0e726443f52ef606c1080e6d664da136bd9d733234fe3c2145f0  paula/texte_en.py
- sha256:301c64d9beb7fe06a8b80cdaed62103ce0ba425dbe6236f2f37f694a3d66dcad  paula/web/info.js
- sha256:e62fb8bc01331ef9098cbc9a70a79b9eab627259baee395e2e5828c1d762264c  paula/web/seite.js
- sha256:55c4d4fa32bc2e16a980dd4b3e68936ded2dca9490a5bcda492b8d9688ad6713  werkzeuge/infobilder.py

## Prüfbasis

- base: f24ded3c87d9a15c80584f90c3d7b8db5255f078
- blob:e0d2bacede0616b1d42e9f90d224d497ee6b9624  paula/dienst.py
- blob:49f09c25758b4e7b62502a90acf8a0a0d5a87cd5  paula/texte_de.py
- blob:0769aa2a3ae31e1cc8d16fde2262deade2bf56a3  paula/texte_en.py
- blob:af549e36fc61c60c30a676a73d49efbae44c521b  paula/web/info.js
- blob:e30fa9a87d1ca309a233d2967be5fbcadd241cc4  paula/web/seite.js
- blob:337614794b05afc4b786e39aa8af0729ed159dcb  werkzeuge/infobilder.py
- fp:5f6dfd50dc1a080c47e27aa0a98dd5673f1bbdbc92359aef9bdcdc0caa7e38e7  paula/dienst.py
- fp:9620d37af96b0256e5f88ad43f08311290d701e274271d59ae360c6a36f1af27  paula/texte_de.py
- fp:3d57cb11e99dd7418ca04867d1a4f7f75a02c30d8bdf1e3cf587f913153af39c  paula/texte_en.py
- fp:1dc719ef08754647fbd6869fe272aa9b36b5c39632f55a803d8b638db21155a2  paula/web/info.js
- fp:3d492245c1513e6c3a6766467ed8fd0dc83a3f7b5ca8aa5b063a671f4577b5b4  paula/web/seite.js
- fp:501de69b8c18fb966efa5b598d1a3557217c3815873998547f31f48e483f6620  werkzeuge/infobilder.py

## Geprüfte Dateien

- sha256:1812cd621dbfa98d7f88d53974a46116de0fa2924b71e75ddc90b6a12f2877ad  paula/dienst.py
- sha256:787b2ad66763236bc7d168f707bf167d11a067699972a5e47dd7bb76cbdc8a9e  paula/texte_de.py
- sha256:5549cfef80a5b52d9fed4d2a4bc86e51649385a591a976fd09bbc9344bac1392  paula/texte_en.py
- sha256:301c64d9beb7fe06a8b80cdaed62103ce0ba425dbe6236f2f37f694a3d66dcad  paula/web/info.js
- sha256:e62fb8bc01331ef9098cbc9a70a79b9eab627259baee395e2e5828c1d762264c  paula/web/seite.js
- sha256:55c4d4fa32bc2e16a980dd4b3e68936ded2dca9490a5bcda492b8d9688ad6713  werkzeuge/infobilder.py

## Prüfbasis

- base: ab3ba0b7f1e25c8f4a954609dff6cbcae945e057
- blob:5ad4447b3c928a6c6a55aae02dc883f7f5d48550  paula/dienst.py
- blob:f3460ca00582abc0fe2efb105be0b3b0a45f3ff6  paula/texte_de.py
- blob:f0e3a100f5c3148981639ec0a06b030ad8bc7ea7  paula/texte_en.py
- blob:af549e36fc61c60c30a676a73d49efbae44c521b  paula/web/info.js
- blob:e30fa9a87d1ca309a233d2967be5fbcadd241cc4  paula/web/seite.js
- blob:337614794b05afc4b786e39aa8af0729ed159dcb  werkzeuge/infobilder.py
- fp:5f6dfd50dc1a080c47e27aa0a98dd5673f1bbdbc92359aef9bdcdc0caa7e38e7  paula/dienst.py
- fp:8d6f6537d3fb8a6f7a86e07535b82115457130cb75060ce9c708183aff4be30b  paula/texte_de.py
- fp:002b0efc07739054a95138d77cb47faf5b963e67619873c1f3411a1626a6db62  paula/texte_en.py
- fp:1dc719ef08754647fbd6869fe272aa9b36b5c39632f55a803d8b638db21155a2  paula/web/info.js
- fp:3d492245c1513e6c3a6766467ed8fd0dc83a3f7b5ca8aa5b063a671f4577b5b4  paula/web/seite.js
- fp:501de69b8c18fb966efa5b598d1a3557217c3815873998547f31f48e483f6620  werkzeuge/infobilder.py
