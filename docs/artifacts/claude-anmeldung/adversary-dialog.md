# Adversary Dialog — claude-anmeldung
Spec: docs/specs/feature/claude-anmeldung.md
Datum: 2026-12-28 08:33

## Checkliste
- [x] **AC-1:** Given Schema-Stufe 7 mit bestehenden Verbindungen / When die Datenbank auf Stufe 8 migriert / Then sind die Tabellen `oauth_client`, `anmeldecode`, `oauth_code`, `oauth_token` da, alle bestehenden Adressen antworten unverändert, und Tokens fallen beim Löschen ihrer Verbindung per CASCADE weg. Test: `tests/test_speicher.py::test_schema_8_laesst_bestand_unveraendert`. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt
- [x] **AC-2:** Given ein Einmal-Code / When er eingelöst wird / Then gelingt es genau einmal innerhalb von 10 Minuten; ein zweiter, ein falscher und ein abgelaufener Code werden abgelehnt, und je Verbindung gibt es höchstens einen offenen Code. Test: `tests/test_anmeldung.py::test_einmal_code_gilt_einmal_und_kurz`. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt
- [x] **AC-3:** Given zehn Fehleingaben innerhalb einer Minute / When danach ein richtiger Code eingegeben wird / Then wird auch er mit Wartehinweis abgelehnt, und nach Ablauf der Minute geht es wieder. Test: `tests/test_anmeldung.py::test_bremse_bei_fehleingaben`. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt
- [x] **AC-4:** Given die Datenbank nach Anmeldungen / When ihr gesamter Inhalt durchsucht wird / Then steht kein Code, Access- oder Refresh-Token im Klartext darin, nur SHA-256. Test: `tests/test_anmeldung.py::test_nur_pruefsummen_gespeichert`. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt
- [x] **AC-5:** Given eine Registrierung / When `POST /register` mit `https://claude.ai/api/mcp/auth_callback` oder `https://claude.com/api/mcp/auth_callback` aufgerufen wird / Then gelingt sie; mit jeder anderen Adresse (Loopback nur bei eingeschalteter Einstellung, auch Varianten mit anderem Pfad, Port oder Schema) antwortet 400 `invalid_redirect_uri`; die feste Beschreibung von claude.ai wird ohne Abruf aus dem Netz anerkannt. Test: `tests/test_dienst.py::test_register_nur_erlaubte_ruecksprunge`. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt
- [x] **AC-6:** Given eine Autorisierungsanfrage / When `code_challenge_method` fehlt oder nicht S256 ist, der Rücksprung nicht exakt stimmt oder `code_verifier` falsch ist / Then wird sie abgelehnt; mit gültigen Angaben kommt Access (1 Stunde) und Refresh (90 Tage), sowohl ohne `resource` als auch mit `resource=<basis>/mcp`; ein anderer Wert von `resource` wird abgelehnt. Test: `tests/test_dienst.py::test_authorize_und_token_mit_pkce` und `tests/test_dienst.py::test_resource_parameter`. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt
- [x] **AC-7:** Given ein ausgegebener Refresh / When er zweimal vorgelegt wird / Then ist beim zweiten Mal die ganze Familie widerrufen und ihr Access antwortet 401. Test: `tests/test_anmeldung.py::test_refresh_wiederverwendung_widerruft_familie`. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt
- [x] **AC-8:** Given Schalter `PAULA_ANMELDUNG` aus / When `/register`, `/authorize`, `/token`, `/mcp`, beide `/.well-known/…` und die Pfade unter `…/claude` aufgerufen werden / Then antworten alle 404, und „Mit Claude verbinden“ zeigt nur die Adresse wie heute. Test: `tests/test_dienst.py::test_schalter_aus_neue_pfade_404` und `tests/test_oberflaeche.py::test_claude_dialog_ohne_anmeldung`. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [x] **AC-9:** Given Schalter an und ein Aufruf von `POST /mcp` / When der Bearer fehlt, ist unbekannt oder widerrufen / Then kommt 401 mit `WWW-Authenticate: Bearer resource_metadata=…`; ein gültiger Bearer erreicht alle Events der Verbindung wie die Adresse. Test: `tests/test_konnektor.py::test_bearer_zugang`. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [x] **AC-10:** Given bestehende Adress-Verbindungen / When die Anmeldung eingeführt und eingeschaltet wird / Then antwortet `POST /mcp/{schluessel}` weiter wie bisher, bis die Person trennt, und Kalender-Abos sowie Betreiber-Konnektor sind unverändert. Test: `tests/test_konnektor.py::test_adresse_laeuft_weiter`. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [x] **AC-11:** Given Tokens an einer Verbindung, die bei `event_aufnehmen` aufgenommen und dadurch leer wird / When `event_aufnehmen` läuft / Then enden ihre Tokens und Codes mit ihr wie ihre Adresse (401), reichen nie an die Events der aufnehmenden Verbindung, und die Tokens der aufnehmenden Verbindung bleiben gültig; bei `link_ersetzen` sind die Tokens der aufgelösten Verbindungen ebenso ungültig. Test: `tests/test_speicher.py::test_aufnehmen_und_ersetzen_beenden_tokens_der_aufgeloesten`. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt
- [x] **AC-12:** Given ein Werkzeug in der Werkzeugliste einer Person oder des Betreibers (Deutsch und Englisch) / When die Liste erzeugt wird / Then trägt es `readOnlyHint` und `destructiveHint` als Wahrheitswert, lesende Werkzeuge mit `readOnlyHint=true`. Test: `tests/test_konnektor.py::test_jedes_werkzeug_sagt_ob_es_nur_liest`. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [x] **AC-13:** Given die geöffnete App und Schalter an / When die Person in „Mit Claude verbinden“ „Code erzeugen“ tippt / Then zeigt der Dialog zum Kopieren die feste Konnektor-Adresse `<basis>/mcp` für die Anmeldung und darunter wie heute die Adresse der Verbindung (sie bleibt nötig zum Aufnehmen weiterer Events und für bestehende Verbindungen), es steht ein 8-stelliger Code mit Ablaufzeit da, die Liste zeigt je Anmeldung Name, „verbunden seit“ und „zuletzt benutzt“ und den Eintrag „Über Adresse“. Test: `tests/test_oberflaeche.py::test_claude_code_und_liste`. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [x] **AC-14:** Given eine angemeldete Verbindung in der Liste / When die Person „Trennen“ tippt und die Rückfrage bestätigt (Bestätigung rot, Fokus auf „Abbrechen“, „Abbrechen“ ändert nichts) / Then antwortet der Access dieser Familie sofort mit 401, die Karte verschwindet auf derselben Seite, andere Familien bleiben gültig, und ein neuer Code verbindet neu. Test: `tests/test_oberflaeche.py::test_claude_trennen_fragt_vorher_nach_und_wirkt_sofort`. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [x] **AC-14a:** Given eine Familie, die zur Verbindung einer anderen Person gehört / When über die eigene Person `DELETE …/claude/{familie}` aufgerufen wird / Then antwortet 404, und die fremde Familie bleibt gültig. Test: `tests/test_dienst.py::test_fremde_verbindung_nicht_trennbar`. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [x] **AC-15:** Given die Karte „Über Adresse“ / When sie getrennt wird / Then antwortet die alte Adresse sofort 404, die App zeigt eine neue Adresse, das Kalender-Abo der Person liefert weiter dieselben Termine, und angemeldete Familien bleiben gültig. Test: `tests/test_dienst.py::test_adresse_trennen_laesst_kalender_und_anmeldungen`. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [x] **AC-16:** Given beide Textkataloge / When sie verglichen werden / Then haben sie dieselben Schlüssel, die Texte entsprechen den Tabellen oben, die Anmeldeseite hat kein Skript und keinen Text im Code, und die Änderungsnotiz steht in `tests/notizen_stand.json`. Test: `tests/test_auslieferung.py::test_texte_zur_claude_anmeldung_in_beiden_katalogen` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [x] **AC-17:** Given eine Wegwerf-Umgebung mit dem echten MCP-Programm, eigenem Dienst in der Testumgebung und dem Browser der Oberflächentests / When das Programm Entdeckung und DCR durchläuft, der Browser die Anmeldeseite öffnet, den Einmal-Code eingibt und absendet, und das Programm danach Token, Werkzeugliste, einen lesenden und einen schreibenden Aufruf macht / Then folgt der Browser der Weiterleitung an den Rücksprung (nicht von den Schutzregeln der Seite blockiert), beide Aufrufe gelingen am erfundenen Event, und ein anschließendes Trennen macht den nächsten Aufruf zu 401. Test: `tests/test_anmeldung.py::test_belegprogramm_mit_mcp_sdk`. Übersprungen gilt AC-17 als nicht belegt; er muss vor Teil B einmal wirklich gelaufen sein. — Beleg: Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen)
- [ ] **AC-18 (nachgelagert):** Given die ausgelieferte Version und ein eigens angelegtes, erfundenes Test-Event / When (a) das MCP-Programm samt Browser sich live mit einem Einmal-Code anmeldet (Loopback nur dafür an, danach wieder aus), lesend und schreibend aufruft und die Verbindung in der App getrennt wird, und (b) danach claude.ai selbst sich ebenso anmeldet, aufruft und getrennt wird / Then gelingen Anmeldung und Aufrufe, der nächste Aufruf bekommt jeweils 401, und das Test-Event wird danach entfernt; erst nach (b) wird `PAULA_ANMELDUNG` eingeschaltet. Gelingt (a) oder (b) nicht oder kann (b) nicht selbst durchgeführt werden, bleibt `PAULA_ANMELDUNG` aus, das Issue offen, und die Sitzung meldet es dem Leitstand. — NACHGELAGERT
- [x] **AC-19:** Given die drei Teile A1, A2, B / When die Pull Requests geprüft werden / Then hat jeder höchstens 250 Zeilen App-Code, ist ohne die späteren Teile lauffähig, und keiner enthält „Closes #78“ (nur „Refs #78“); das Issue wird nach AC-18 von Hand geschlossen. Beleg: Zeilenzählung im jeweiligen Pull Request. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt
- [x] **AC-20:** Given abgelaufene Einmal-Codes, Autorisierungs-Codes und Tokens sowie eine Registrierung, die seit über 24 Stunden nie zu einem Token geführt hat / When ein neuer Einmal-Code, eine Registrierung oder ein Token angelegt wird / Then sind diese Einträge gelöscht, gültige bleiben, und dafür läuft kein eigener Dienst. Test: `tests/test_anmeldung.py::test_aufraeumen_abgelaufener_eintraege`. — Beleg: AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt

## Dialog

### Runde 1
**Adversary:** Nachprüfung F001 bis F003 und Regression A1. Probeskripte erneut: Loopback mit Zeilenumbruch, arabischen Ziffern, Port 99999 abgelehnt; Challenge mit Schlussumbruch abgelehnt; Surrogat in autorisieren/token/refresh/zugang ergibt AnmeldeFehler bzw. None statt UnicodeEncodeError; Parallel-Einlösen weiter 1 Erfolg; Bremse, Klartextsuche, Refresh-Wiederverwendung, Ablauf unverändert grün. Gezielt tests/test_anmeldung.py + tests/test_speicher.py: 88 passed.
**Implementierer:** Behoben mit fullmatch, [0-9]{1,5} und _bytes(). AC-1, AC-2, AC-3, AC-4, AC-7, AC-11, AC-20, AC-19 weiter belegt (kein Verhalten dort geändert). AC-5/6 auf Klassenebene bestätigt: feste Rücksprünge exakt, Loopback nur mit Einstellung, PKCE S256.
Code reference: paula/anmeldung.py:27
Code reference: paula/einstellungen.py:31
Code reference: paula/speicher.py:118
Teil A2/B, nicht Umfang von A1 (Spec: Auslieferung in drei Teilen) gilt für AC-5/6 HTTP, AC-8, 9, 10, 12 bis 17.

### Runde 2
**Adversary:** Zweite Gegenprobe: Regression durch fullmatch? Gültiger Loopback http://localhost:80/a?b=1 und feste Rücksprünge bleiben erlaubt; Challenge mit 43 Zeichen gültig; Gesamtumfang A1 weiter unter 250 Zeilen.
**Implementierer:** Probelauf: gültige Loopback-Adresse ERLAUBT, alle Varianten der festen Adressen abgelehnt, volle Anmeldung (anmelden) grün. Keine Regression.
Code reference: paula/anmeldung.py:70

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

F001 bis F003 behoben und geprüft, keine Regression, 88 gezielte Tests grün.

## Geprüfte Dateien

- sha256:3cb6cc9bf9bd05cffdd03ac541d4ea34e47fe0d8c390980773306d9181122b29  paula/anmeldung.py
- sha256:dd75e2c101a452140fa7bf7ade88c9a390c2d8b1028b50ca37c7a9adddbd511f  paula/einstellungen.py
- sha256:4977916365c81563f2f5654e6192acde367638d6e54733a64c278dd9182903e2  paula/speicher.py

## Prüfbasis

- base: a0248f0f32ecd4337696fd2d91bb1332e899377f
- blob:6bac53aec30591652dad2b8833286c0794265e44  paula/anmeldung.py
- blob:06f3d959f2cca5b9df7e0c8bdfc7846176b3e37f  paula/einstellungen.py
- blob:3b56217642e1a09e680d8152a823a6695c51d99e  paula/speicher.py
- fp:b85ca3fce5b624ec895c36c4ba30abf513bc943bc03f64bbdb567a6a1b607653  paula/anmeldung.py
- fp:3c60c100726f2705db757d8a571cf335b0eeca7f83930d00a9790cd6c6e6c2d0  paula/einstellungen.py
- fp:2481b66bcc43290cea185b7d5a160291cfec82091c97d282dd6a38e5e2283d18  paula/speicher.py

## Verdict
**VERIFIED**

Nach zweiter Runde unverändert VERIFIED.

## Geprüfte Dateien

- sha256:3cb6cc9bf9bd05cffdd03ac541d4ea34e47fe0d8c390980773306d9181122b29  paula/anmeldung.py
- sha256:dd75e2c101a452140fa7bf7ade88c9a390c2d8b1028b50ca37c7a9adddbd511f  paula/einstellungen.py
- sha256:4977916365c81563f2f5654e6192acde367638d6e54733a64c278dd9182903e2  paula/speicher.py

## Prüfbasis

- base: a0248f0f32ecd4337696fd2d91bb1332e899377f
- blob:6bac53aec30591652dad2b8833286c0794265e44  paula/anmeldung.py
- blob:06f3d959f2cca5b9df7e0c8bdfc7846176b3e37f  paula/einstellungen.py
- blob:3b56217642e1a09e680d8152a823a6695c51d99e  paula/speicher.py
- fp:b85ca3fce5b624ec895c36c4ba30abf513bc943bc03f64bbdb567a6a1b607653  paula/anmeldung.py
- fp:3c60c100726f2705db757d8a571cf335b0eeca7f83930d00a9790cd6c6e6c2d0  paula/einstellungen.py
- fp:2481b66bcc43290cea185b7d5a160291cfec82091c97d282dd6a38e5e2283d18  paula/speicher.py
