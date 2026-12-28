# Adversary Dialog — claude-anmeldung
Spec: docs/specs/feature/claude-anmeldung.md
Datum: 2026-12-28 09:38

## Checkliste
- [x] **AC-1:** Given Schema-Stufe 7 mit bestehenden Verbindungen / When die Datenbank auf Stufe 8 migriert / Then sind die Tabellen `oauth_client`, `anmeldecode`, `oauth_code`, `oauth_token` da, alle bestehenden Adressen antworten unverändert, und Tokens fallen beim Löschen ihrer Verbindung per CASCADE weg. Test: `tests/test_speicher.py::test_schema_8_laesst_bestand_unveraendert`. — Beleg: Gezielter Lauf
- [x] **AC-2:** Given ein Einmal-Code / When er eingelöst wird / Then gelingt es genau einmal innerhalb von 10 Minuten; ein zweiter, ein falscher und ein abgelaufener Code werden abgelehnt, und je Verbindung gibt es höchstens einen offenen Code. Test: `tests/test_anmeldung.py::test_einmal_code_gilt_einmal_und_kurz`. — Beleg: Gezielter Lauf
- [x] **AC-3:** Given zehn Fehleingaben innerhalb einer Minute / When danach ein richtiger Code eingegeben wird / Then wird auch er mit Wartehinweis abgelehnt, und nach Ablauf der Minute geht es wieder. Test: `tests/test_anmeldung.py::test_bremse_bei_fehleingaben`. — Beleg: Gezielter Lauf
- [x] **AC-4:** Given die Datenbank nach Anmeldungen / When ihr gesamter Inhalt durchsucht wird / Then steht kein Code, Access- oder Refresh-Token im Klartext darin, nur SHA-256. Test: `tests/test_anmeldung.py::test_nur_pruefsummen_gespeichert`. — Beleg: Gezielter Lauf
- [x] **AC-5:** Given eine Registrierung / When `POST /register` mit `https://claude.ai/api/mcp/auth_callback` oder `https://claude.com/api/mcp/auth_callback` aufgerufen wird / Then gelingt sie; mit jeder anderen Adresse (Loopback nur bei eingeschalteter Einstellung, auch Varianten mit anderem Pfad, Port oder Schema) antwortet 400 `invalid_redirect_uri`; die feste Beschreibung von claude.ai wird ohne Abruf aus dem Netz anerkannt. Test: `tests/test_dienst.py::test_register_nur_erlaubte_ruecksprunge`. — Beleg: Kaputte DCR-Körper
- [x] **AC-6:** Given eine Autorisierungsanfrage / When `code_challenge_method` fehlt oder nicht S256 ist, der Rücksprung nicht exakt stimmt oder `code_verifier` falsch ist / Then wird sie abgelehnt; mit gültigen Angaben kommt Access (1 Stunde) und Refresh (90 Tage), sowohl ohne `resource` als auch mit `resource=<basis>/mcp`; ein anderer Wert von `resource` wird abgelehnt. Test: `tests/test_dienst.py::test_authorize_und_token_mit_pkce` und `tests/test_dienst.py::test_resource_parameter`. — Beleg: alle ungültigen Anfragen antworten 400 ohne Location-Kopf
- [x] **AC-7:** Given ein ausgegebener Refresh / When er zweimal vorgelegt wird / Then ist beim zweiten Mal die ganze Familie widerrufen und ihr Access antwortet 401. Test: `tests/test_anmeldung.py::test_refresh_wiederverwendung_widerruft_familie`. — Beleg: Gezielter Lauf
- [x] **AC-8:** Given Schalter `PAULA_ANMELDUNG` aus / When `/register`, `/authorize`, `/token`, `/mcp`, beide `/.well-known/…` und die Pfade unter `…/claude` aufgerufen werden / Then antworten alle 404, und „Mit Claude verbinden“ zeigt nur die Adresse wie heute. Test: `tests/test_dienst.py::test_schalter_aus_neue_pfade_404` und `tests/test_oberflaeche.py::test_claude_dialog_ohne_anmeldung`. — Beleg: Schalter aus: `test_schalter_aus_neue_pfade_404`
- [x] **AC-9:** Given Schalter an und ein Aufruf von `POST /mcp` / When der Bearer fehlt, ist unbekannt oder widerrufen / Then kommt 401 mit `WWW-Authenticate: Bearer resource_metadata=…`; ein gültiger Bearer erreicht alle Events der Verbindung wie die Adresse. Test: `tests/test_konnektor.py::test_bearer_zugang`. — Beleg: Refresh und Betreiber-Schlüssel als Bearer 401
- [x] **AC-10:** Given bestehende Adress-Verbindungen / When die Anmeldung eingeführt und eingeschaltet wird / Then antwortet `POST /mcp/{schluessel}` weiter wie bisher, bis die Person trennt, und Kalender-Abos sowie Betreiber-Konnektor sind unverändert. Test: `tests/test_konnektor.py::test_adresse_laeuft_weiter`. — Beleg: `/mcp/{schluessel}` bleibt unverändert
- [x] **AC-11:** Given Tokens an einer Verbindung, die bei `event_aufnehmen` aufgenommen und dadurch leer wird / When `event_aufnehmen` läuft / Then enden ihre Tokens und Codes mit ihr wie ihre Adresse (401), reichen nie an die Events der aufnehmenden Verbindung, und die Tokens der aufnehmenden Verbindung bleiben gültig; bei `link_ersetzen` sind die Tokens der aufgelösten Verbindungen ebenso ungültig. Test: `tests/test_speicher.py::test_aufnehmen_und_ersetzen_beenden_tokens_der_aufgeloesten`. — Beleg: Gezielter Lauf
- [x] **AC-12:** Given ein Werkzeug in der Werkzeugliste einer Person oder des Betreibers (Deutsch und Englisch) / When die Liste erzeugt wird / Then trägt es `readOnlyHint` und `destructiveHint` als Wahrheitswert, lesende Werkzeuge mit `readOnlyHint=true`. Test: `tests/test_konnektor.py::test_jedes_werkzeug_sagt_ob_es_nur_liest`. — Beleg: Gezielter Lauf
- [x] **AC-13:** Given die geöffnete App und Schalter an / When die Person in „Mit Claude verbinden“ „Code erzeugen“ tippt / Then zeigt der Dialog zum Kopieren die feste Konnektor-Adresse `<basis>/mcp` für die Anmeldung und darunter wie heute die Adresse der Verbindung (sie bleibt nötig zum Aufnehmen weiterer Events und für bestehende Verbindungen), es steht ein 8-stelliger Code mit Ablaufzeit da, die Liste zeigt je Anmeldung Name, „verbunden seit“ und „zuletzt benutzt“ und den Eintrag „Über Adresse“. Test: `tests/test_oberflaeche.py::test_claude_code_und_liste`. — Beleg: Teil B, nicht Umfang von A2 (Spec: Auslieferung in drei Teilen)
- [x] **AC-14:** Given eine angemeldete Verbindung in der Liste / When die Person „Trennen“ tippt und die Rückfrage bestätigt (Bestätigung rot, Fokus auf „Abbrechen“, „Abbrechen“ ändert nichts) / Then antwortet der Access dieser Familie sofort mit 401, die Karte verschwindet auf derselben Seite, andere Familien bleiben gültig, und ein neuer Code verbindet neu. Test: `tests/test_oberflaeche.py::test_claude_trennen_fragt_vorher_nach_und_wirkt_sofort`. — Beleg: Teil B, nicht Umfang von A2 (Spec: Auslieferung in drei Teilen)
- [x] **AC-14a:** Given eine Familie, die zur Verbindung einer anderen Person gehört / When über die eigene Person `DELETE …/claude/{familie}` aufgerufen wird / Then antwortet 404, und die fremde Familie bleibt gültig. Test: `tests/test_dienst.py::test_fremde_verbindung_nicht_trennbar`. — Beleg: Teil B, nicht Umfang von A2 (Spec: Auslieferung in drei Teilen)
- [x] **AC-15:** Given die Karte „Über Adresse“ / When sie getrennt wird / Then antwortet die alte Adresse sofort 404, die App zeigt eine neue Adresse, das Kalender-Abo der Person liefert weiter dieselben Termine, und angemeldete Familien bleiben gültig. Test: `tests/test_dienst.py::test_adresse_trennen_laesst_kalender_und_anmeldungen`. — Beleg: Teil B, nicht Umfang von A2 (Spec: Auslieferung in drei Teilen)
- [x] **AC-16:** Given beide Textkataloge / When sie verglichen werden / Then haben sie dieselben Schlüssel, die Texte entsprechen den Tabellen oben, die Anmeldeseite hat kein Skript und keinen Text im Code, und die Änderungsnotiz steht in `tests/notizen_stand.json`. Test: `tests/test_auslieferung.py::test_texte_zur_claude_anmeldung_in_beiden_katalogen` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`. — Beleg: stimmen wörtlich mit der Spec-Tabelle überein
- [x] **AC-17:** Given eine Wegwerf-Umgebung mit dem echten MCP-Programm, eigenem Dienst in der Testumgebung und dem Browser der Oberflächentests / When das Programm Entdeckung und DCR durchläuft, der Browser die Anmeldeseite öffnet, den Einmal-Code eingibt und absendet, und das Programm danach Token, Werkzeugliste, einen lesenden und einen schreibenden Aufruf macht / Then folgt der Browser der Weiterleitung an den Rücksprung (nicht von den Schutzregeln der Seite blockiert), beide Aufrufe gelingen am erfundenen Event, und ein anschließendes Trennen macht den nächsten Aufruf zu 401. Test: `tests/test_anmeldung.py::test_belegprogramm_mit_mcp_sdk`. Übersprungen gilt AC-17 als nicht belegt; er muss vor Teil B einmal wirklich gelaufen sein. — Beleg: Belegtest `test_belegprogramm_mit_mcp_sdk` lief einzeln wirklich
- [ ] **AC-18 (nachgelagert):** Given die ausgelieferte Version und ein eigens angelegtes, erfundenes Test-Event / When (a) das MCP-Programm samt Browser sich live mit einem Einmal-Code anmeldet (Loopback nur dafür an, danach wieder aus), lesend und schreibend aufruft und die Verbindung in der App getrennt wird, und (b) danach claude.ai selbst sich ebenso anmeldet, aufruft und getrennt wird / Then gelingen Anmeldung und Aufrufe, der nächste Aufruf bekommt jeweils 401, und das Test-Event wird danach entfernt; erst nach (b) wird `PAULA_ANMELDUNG` eingeschaltet. Gelingt (a) oder (b) nicht oder kann (b) nicht selbst durchgeführt werden, bleibt `PAULA_ANMELDUNG` aus, das Issue offen, und die Sitzung meldet es dem Leitstand. — NACHGELAGERT
- [x] **AC-19:** Given die drei Teile A1, A2, B / When die Pull Requests geprüft werden / Then hat jeder höchstens 250 Zeilen App-Code, ist ohne die späteren Teile lauffähig, und keiner enthält „Closes #78“ (nur „Refs #78“); das Issue wird nach AC-18 von Hand geschlossen. Beleg: Zeilenzählung im jeweiligen Pull Request. — Beleg: Neue App-Zeilen (ohne Leerzeilen, Kommentare, Texte) rund 127
- [x] **AC-20:** Given abgelaufene Einmal-Codes, Autorisierungs-Codes und Tokens sowie eine Registrierung, die seit über 24 Stunden nie zu einem Token geführt hat / When ein neuer Einmal-Code, eine Registrierung oder ein Token angelegt wird / Then sind diese Einträge gelöscht, gültige bleiben, und dafür läuft kein eigener Dienst. Test: `tests/test_anmeldung.py::test_aufraeumen_abgelaufener_eintraege`. — Beleg: Gezielter Lauf

## Dialog

### Runde 1
**Adversary:** Angriff auf Sicherheit und Umfang A2 mit eigener Probe (aiohttp-Testclient, erfundene Daten, Schalter an): ungültiger Rücksprung (evil.example), unbekannte client_id, code_challenge_method plain/fehlt, kurze Challenge, response_type=token, fremder resource-Wert, jeweils GET und POST /authorize mit gültigem Einmal-Code; CIMD-Client mit fremdem Rücksprung; Token mit falschem Verifier, falschem Client, falschem Rücksprung, resource mit Schrägstrich/ohne Pfad; Wiederverwendung des Autorisierungs-Codes; Refresh als Bearer; Betreiber-Schlüssel als Bearer; Access als Refresh; Rotation und Wiederverwendung; Events einer fremden Verbindung; Bearer-Schreibweisen.
**Implementierer:** Ergebnisse der Probe: alle ungültigen Anfragen antworten 400 ohne Location-Kopf und ohne Formular (GET und POST); CSP der gültigen Seite lautet `default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self' https://claude.ai/api/mcp/auth_callback`; CIMD-Client mit evil-Rücksprung 400, mit claude.com-Rücksprung 200; die fehlgeschlagenen Token-Anfragen (alle 400) verbrauchen den Autorisierungs-Code nicht, danach gelingt die gültige (200, expires_in 3600); zweite Einlösung 400; Refresh und Betreiber-Schlüssel als Bearer 401; Access als Refresh 400; Wiederverwendung eines Refresh widerruft die Familie (Access danach 401); ein Event einer fremden Verbindung ergibt "gehört nicht zu dieser Verbindung" (isError), plan_lesen nennt nur Events der eigenen Verbindung. Kaputte DCR-Körper (`[]`, `null`, Zeichenkette, leer, Nicht-JSON) alle 400. state mit Sonderzeichen wird in der Weiterleitung korrekt kodiert und im Formular HTML-maskiert.
Code reference: paula/dienst.py:597
Code reference: paula/anmeldung.py:107
Code reference: paula/konnektor.py:109

### Runde 2
**Adversary:** Nachfassen: Bearer-Schreibweise und Umfang. Die Probe zeigt `bearer <token>` (klein) und `Bearer  <token>` (zwei Leerzeichen) ergeben 401, obwohl das Schema nach RFC 7235 nicht zwischen Groß- und Kleinschreibung unterscheidet; `GET /mcp` ergibt 405. Außerdem: Funktionslänge (keine über 50 Zeilen) und Zeilenzahl, Texte im Code, Schalter aus, Texte DE/EN.
**Implementierer:** Gezielter Lauf `tests/test_dienst.py tests/test_konnektor.py tests/test_anmeldung.py tests/test_auslieferung.py tests/test_speicher.py`: 266 bestanden, 0 übersprungen; der Belegtest `test_belegprogramm_mit_mcp_sdk` lief einzeln wirklich (1 bestanden, nicht übersprungen), mit echtem MCP-SDK und Browser. Schalter aus: `test_schalter_aus_neue_pfade_404` prüft alle neuen Pfade auf 404, und die Routen werden nur bei `einstellungen.anmeldung` angelegt (`paula/dienst.py:798`); `/mcp/{schluessel}` bleibt unverändert, `mcp()` ruft nur die herausgelöste `_konnektor_antwort`. Bearer-Zugang nutzt `zugang(..., "", ...)` mit leerem Betreiber-Schlüssel, ergibt also nie Betreiber-Rechte. Texte: die sieben Schlüssel `anmeldung.*` stehen in beiden Katalogen und stimmen wörtlich mit der Spec-Tabelle überein; die Seite holt sie über `texte.text`. Neue App-Zeilen (ohne Leerzeilen, Kommentare, Texte) rund 127, unter 250. Einzige Funktion über 50 Zeilen ist `app_bauen` (63 Zeilen, vorher 61, schon vor A2 über der Grenze, um 2 Zeilen gewachsen). Befund F001 (LOW): Bearer-Schema nur exakt `Bearer ` akzeptiert; F002 (LOW): `app_bauen` wuchs von 61 auf 63 Zeilen. Beide ohne Wirkung auf Claude (sendet `Bearer`) und Sicherheit.
Code reference: paula/dienst.py:681
Code reference: paula/texte_de.py:773
Code reference: paula/texte_en.py:772
Code reference: tests/mcp_beleg.py:23

### Runde 3
**Adversary:** Abgrenzung des Umfangs.
**Implementierer:** AC-13, AC-14, AC-14a, AC-15: Teil B, nicht Umfang von A2 (Spec: Auslieferung in drei Teilen). Die Oberfläche und das Trennen kommen erst in Teil B; AC-18 bleibt nachgelagert.
Code reference: paula/dienst.py:798

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Alle Punkte von Teil A2 (AC-5, 6, 8 Dienstteil, 9, 10, 12, 16, 17, 19) belegt, A1-Punkte ohne Regression, gezielter Lauf 266 bestanden, Belegtest wirklich gelaufen. Nur zwei LOW-Befunde (F001 Bearer-Groß-/Kleinschreibung, F002 app_bauen 63 Zeilen, schon vorher 61). Teil-B-Punkte (AC-13, 14, 14a, 15) und AC-18 außerhalb des Umfangs.

## Geprüfte Dateien

- sha256:9b00c3847589c8ba7e086e2d125be3c0dc0907197b79a005ec8ff4902f7c0b81  paula/anmeldung.py
- sha256:b3c1799a37ce06f3f69e0d7bdb0c7cccdddf526f759bf0be6cd46c430abe7f03  paula/dienst.py
- sha256:0ab3442ba9d6ebd780b4e8e1562eb5552da04f47bd7812fd9bab110c1db14420  paula/konnektor.py
- sha256:806ccca83ebe2213ae23c46579363e472655ab2a30e9138860a5402e1b05ef0a  paula/texte_de.py
- sha256:f47c577cd478368c31a442363e5b62418f057f1636066451cd6eaa945fea15f1  paula/texte_en.py
- sha256:57d11f1e47df9e9cbc27e5d744322fd9a19748161318fa30e84158211dfa75de  tests/mcp_beleg.py

## Prüfbasis

- base: 22789b262ff36ff41b35169950f07affbfcfaa3c
- blob:4714dc2753c890ee89158fac90b335643936b613  paula/anmeldung.py
- blob:4a7210b691dfe5059425319c0654c46449dee937  paula/dienst.py
- blob:f73cb0aa22a59dc355dec37fecc9a5a692cbcc62  paula/konnektor.py
- blob:b8857955f4af2c4b35f13c9c08e3f1c5d2ea6ca9  paula/texte_de.py
- blob:e9eb38fddece7c517b3df423a23d064d0208ed08  paula/texte_en.py
- blob:1496f14aa6e48209581554bf1e93d6ced39104fc  tests/mcp_beleg.py
- fp:696937195a1688ad72fc8e82900d52965ebfb415636ef06d879cc439ef416c4a  paula/anmeldung.py
- fp:5a7d820d78744549b4c44a74fca42aae0b1b3293102a133a94ad07b69987d52b  paula/dienst.py
- fp:9a5054a5a0cb2aeecca419f2bae60e5043c226ebee19e4569031c4c615174b10  paula/konnektor.py
- fp:4ec48ba56f21ee227ef44cdcb628d8a189e98261654f32dd05588ce5621a3cf1  paula/texte_de.py
- fp:a6e917e1b8e970955762168ee0033d466a3dd654d9e5498fd04a35f3c5ecc52b  paula/texte_en.py
- fp:76566cb926e44718c4702c58329e845c0e1a548eade9ed9bff1c4250b5889c9e  tests/mcp_beleg.py

## Verdict
**VERIFIED**

Teil A2 belegt; Teil-B-Punkte laut Spec abgegrenzt.

## Geprüfte Dateien

- sha256:9b00c3847589c8ba7e086e2d125be3c0dc0907197b79a005ec8ff4902f7c0b81  paula/anmeldung.py
- sha256:b3c1799a37ce06f3f69e0d7bdb0c7cccdddf526f759bf0be6cd46c430abe7f03  paula/dienst.py
- sha256:0ab3442ba9d6ebd780b4e8e1562eb5552da04f47bd7812fd9bab110c1db14420  paula/konnektor.py
- sha256:806ccca83ebe2213ae23c46579363e472655ab2a30e9138860a5402e1b05ef0a  paula/texte_de.py
- sha256:f47c577cd478368c31a442363e5b62418f057f1636066451cd6eaa945fea15f1  paula/texte_en.py
- sha256:57d11f1e47df9e9cbc27e5d744322fd9a19748161318fa30e84158211dfa75de  tests/mcp_beleg.py

## Prüfbasis

- base: 22789b262ff36ff41b35169950f07affbfcfaa3c
- blob:4714dc2753c890ee89158fac90b335643936b613  paula/anmeldung.py
- blob:4a7210b691dfe5059425319c0654c46449dee937  paula/dienst.py
- blob:f73cb0aa22a59dc355dec37fecc9a5a692cbcc62  paula/konnektor.py
- blob:b8857955f4af2c4b35f13c9c08e3f1c5d2ea6ca9  paula/texte_de.py
- blob:e9eb38fddece7c517b3df423a23d064d0208ed08  paula/texte_en.py
- blob:1496f14aa6e48209581554bf1e93d6ced39104fc  tests/mcp_beleg.py
- fp:696937195a1688ad72fc8e82900d52965ebfb415636ef06d879cc439ef416c4a  paula/anmeldung.py
- fp:5a7d820d78744549b4c44a74fca42aae0b1b3293102a133a94ad07b69987d52b  paula/dienst.py
- fp:9a5054a5a0cb2aeecca419f2bae60e5043c226ebee19e4569031c4c615174b10  paula/konnektor.py
- fp:4ec48ba56f21ee227ef44cdcb628d8a189e98261654f32dd05588ce5621a3cf1  paula/texte_de.py
- fp:a6e917e1b8e970955762168ee0033d466a3dd654d9e5498fd04a35f3c5ecc52b  paula/texte_en.py
- fp:76566cb926e44718c4702c58329e845c0e1a548eade9ed9bff1c4250b5889c9e  tests/mcp_beleg.py
