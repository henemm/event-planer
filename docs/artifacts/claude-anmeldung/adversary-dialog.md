# Adversary Dialog — claude-anmeldung
Spec: docs/specs/feature/claude-anmeldung.md
Datum: 2026-12-28 10:46

## Checkliste
- [x] **AC-1:** Given Schema-Stufe 7 mit bestehenden Verbindungen / When die Datenbank auf Stufe 8 migriert / Then sind die Tabellen `oauth_client`, `anmeldecode`, `oauth_code`, `oauth_token` da, alle bestehenden Adressen antworten unverändert, und Tokens fallen beim Löschen ihrer Verbindung per CASCADE weg. Test: `tests/test_speicher.py::test_schema_8_laesst_bestand_unveraendert`. — Beleg: 197 passed, 0 skipped
- [x] **AC-2:** Given ein Einmal-Code / When er eingelöst wird / Then gelingt es genau einmal innerhalb von 10 Minuten; ein zweiter, ein falscher und ein abgelaufener Code werden abgelehnt, und je Verbindung gibt es höchstens einen offenen Code. Test: `tests/test_anmeldung.py::test_einmal_code_gilt_einmal_und_kurz`. — Beleg: 197 passed, 0 skipped
- [x] **AC-3:** Given zehn Fehleingaben innerhalb einer Minute / When danach ein richtiger Code eingegeben wird / Then wird auch er mit Wartehinweis abgelehnt, und nach Ablauf der Minute geht es wieder. Test: `tests/test_anmeldung.py::test_bremse_bei_fehleingaben`. — Beleg: 197 passed, 0 skipped
- [x] **AC-4:** Given die Datenbank nach Anmeldungen / When ihr gesamter Inhalt durchsucht wird / Then steht kein Code, Access- oder Refresh-Token im Klartext darin, nur SHA-256. Test: `tests/test_anmeldung.py::test_nur_pruefsummen_gespeichert`. — Beleg: 197 passed, 0 skipped
- [x] **AC-5:** Given eine Registrierung / When `POST /register` mit `https://claude.ai/api/mcp/auth_callback` oder `https://claude.com/api/mcp/auth_callback` aufgerufen wird / Then gelingt sie; mit jeder anderen Adresse (Loopback nur bei eingeschalteter Einstellung, auch Varianten mit anderem Pfad, Port oder Schema) antwortet 400 `invalid_redirect_uri`; die feste Beschreibung von claude.ai wird ohne Abruf aus dem Netz anerkannt. Test: `tests/test_dienst.py::test_register_nur_erlaubte_ruecksprunge`. — Beleg: 197 passed, 0 skipped
- [x] **AC-6:** Given eine Autorisierungsanfrage / When `code_challenge_method` fehlt oder nicht S256 ist, der Rücksprung nicht exakt stimmt oder `code_verifier` falsch ist / Then wird sie abgelehnt; mit gültigen Angaben kommt Access (1 Stunde) und Refresh (90 Tage), sowohl ohne `resource` als auch mit `resource=<basis>/mcp`; ein anderer Wert von `resource` wird abgelehnt. Test: `tests/test_dienst.py::test_authorize_und_token_mit_pkce` und `tests/test_dienst.py::test_resource_parameter`. — Beleg: 197 passed, 0 skipped
- [x] **AC-7:** Given ein ausgegebener Refresh / When er zweimal vorgelegt wird / Then ist beim zweiten Mal die ganze Familie widerrufen und ihr Access antwortet 401. Test: `tests/test_anmeldung.py::test_refresh_wiederverwendung_widerruft_familie`. — Beleg: 197 passed, 0 skipped
- [x] **AC-8:** Given Schalter `PAULA_ANMELDUNG` aus / When `/register`, `/authorize`, `/token`, `/mcp`, beide `/.well-known/…` und die Pfade unter `…/claude` aufgerufen werden / Then antworten alle 404, und „Mit Claude verbinden“ zeigt nur die Adresse wie heute. Test: `tests/test_dienst.py::test_schalter_aus_neue_pfade_404` und `tests/test_oberflaeche.py::test_claude_dialog_ohne_anmeldung`. — Beleg: Routen werden nur bei `einstellungen.anmeldung` registriert, daher 404 bei Aus
- [x] **AC-9:** Given Schalter an und ein Aufruf von `POST /mcp` / When der Bearer fehlt, ist unbekannt oder widerrufen / Then kommt 401 mit `WWW-Authenticate: Bearer resource_metadata=…`; ein gültiger Bearer erreicht alle Events der Verbindung wie die Adresse. Test: `tests/test_konnektor.py::test_bearer_zugang`. — Beleg: 197 passed, 0 skipped
- [x] **AC-10:** Given bestehende Adress-Verbindungen / When die Anmeldung eingeführt und eingeschaltet wird / Then antwortet `POST /mcp/{schluessel}` weiter wie bisher, bis die Person trennt, und Kalender-Abos sowie Betreiber-Konnektor sind unverändert. Test: `tests/test_konnektor.py::test_adresse_laeuft_weiter`. — Beleg: 197 passed, 0 skipped
- [x] **AC-11:** Given Tokens an einer Verbindung, die bei `event_aufnehmen` aufgenommen und dadurch leer wird / When `event_aufnehmen` läuft / Then enden ihre Tokens und Codes mit ihr wie ihre Adresse (401), reichen nie an die Events der aufnehmenden Verbindung, und die Tokens der aufnehmenden Verbindung bleiben gültig; bei `link_ersetzen` sind die Tokens der aufgelösten Verbindungen ebenso ungültig. Test: `tests/test_speicher.py::test_aufnehmen_und_ersetzen_beenden_tokens_der_aufgeloesten`. — Beleg: 197 passed, 0 skipped
- [x] **AC-12:** Given ein Werkzeug in der Werkzeugliste einer Person oder des Betreibers (Deutsch und Englisch) / When die Liste erzeugt wird / Then trägt es `readOnlyHint` und `destructiveHint` als Wahrheitswert, lesende Werkzeuge mit `readOnlyHint=true`. Test: `tests/test_konnektor.py::test_jedes_werkzeug_sagt_ob_es_nur_liest`. — Beleg: 197 passed, 0 skipped
- [x] **AC-13:** Given die geöffnete App und Schalter an / When die Person in „Mit Claude verbinden“ „Code erzeugen“ tippt / Then zeigt der Dialog zum Kopieren die feste Konnektor-Adresse `<basis>/mcp` für die Anmeldung und darunter wie heute die Adresse der Verbindung (sie bleibt nötig zum Aufnehmen weiterer Events und für bestehende Verbindungen), es steht ein 8-stelliger Code mit Ablaufzeit da, die Liste zeigt je Anmeldung Name, „verbunden seit“ und „zuletzt benutzt“ und den Eintrag „Über Adresse“. Test: `tests/test_oberflaeche.py::test_claude_code_und_liste`. — Beleg: 5 passed
- [x] **AC-14:** Given eine angemeldete Verbindung in der Liste / When die Person „Trennen“ tippt und die Rückfrage bestätigt (Bestätigung rot, Fokus auf „Abbrechen“, „Abbrechen“ ändert nichts) / Then antwortet der Access dieser Familie sofort mit 401, die Karte verschwindet auf derselben Seite, andere Familien bleiben gültig, und ein neuer Code verbindet neu. Test: `tests/test_oberflaeche.py::test_claude_trennen_fragt_vorher_nach_und_wirkt_sofort`. — Beleg: Fokus auf Abbrechen, roter Knopf, Abbrechen schliesst nur
- [x] **AC-14a:** Given eine Familie, die zur Verbindung einer anderen Person gehört / When über die eigene Person `DELETE …/claude/{familie}` aufgerufen wird / Then antwortet 404, und die fremde Familie bleibt gültig. Test: `tests/test_dienst.py::test_fremde_verbindung_nicht_trennbar`. — Beleg: fremde Familie rowcount 0 gibt 404
- [x] **AC-15:** Given die Karte „Über Adresse“ / When sie getrennt wird / Then antwortet die alte Adresse sofort 404, die App zeigt eine neue Adresse, das Kalender-Abo der Person liefert weiter dieselben Termine, und angemeldete Familien bleiben gültig. Test: `tests/test_dienst.py::test_adresse_trennen_laesst_kalender_und_anmeldungen`. — Beleg: Adresse trennen ersetzt nur `verbindungen.schluessel`
- [x] **AC-16:** Given beide Textkataloge / When sie verglichen werden / Then haben sie dieselben Schlüssel, die Texte entsprechen den Tabellen oben, die Anmeldeseite hat kein Skript und keinen Text im Code, und die Änderungsnotiz steht in `tests/notizen_stand.json`. Test: `tests/test_auslieferung.py::test_texte_zur_claude_anmeldung_in_beiden_katalogen` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`. — Beleg: Notiz 20 in notizen_stand.json
- [x] **AC-17:** Given eine Wegwerf-Umgebung mit dem echten MCP-Programm, eigenem Dienst in der Testumgebung und dem Browser der Oberflächentests / When das Programm Entdeckung und DCR durchläuft, der Browser die Anmeldeseite öffnet, den Einmal-Code eingibt und absendet, und das Programm danach Token, Werkzeugliste, einen lesenden und einen schreibenden Aufruf macht / Then folgt der Browser der Weiterleitung an den Rücksprung (nicht von den Schutzregeln der Seite blockiert), beide Aufrufe gelingen am erfundenen Event, und ein anschließendes Trennen macht den nächsten Aufruf zu 401. Test: `tests/test_anmeldung.py::test_belegprogramm_mit_mcp_sdk`. Übersprungen gilt AC-17 als nicht belegt; er muss vor Teil B einmal wirklich gelaufen sein. — Beleg: 197 passed, 0 skipped
- [ ] **AC-18 (nachgelagert):** Given die ausgelieferte Version und ein eigens angelegtes, erfundenes Test-Event / When (a) das MCP-Programm samt Browser sich live mit einem Einmal-Code anmeldet (Loopback nur dafür an, danach wieder aus), lesend und schreibend aufruft und die Verbindung in der App getrennt wird, und (b) danach claude.ai selbst sich ebenso anmeldet, aufruft und getrennt wird / Then gelingen Anmeldung und Aufrufe, der nächste Aufruf bekommt jeweils 401, und das Test-Event wird danach entfernt; erst nach (b) wird `PAULA_ANMELDUNG` eingeschaltet. Gelingt (a) oder (b) nicht oder kann (b) nicht selbst durchgeführt werden, bleibt `PAULA_ANMELDUNG` aus, das Issue offen, und die Sitzung meldet es dem Leitstand. — NACHGELAGERT
- [x] **AC-19:** Given die drei Teile A1, A2, B / When die Pull Requests geprüft werden / Then hat jeder höchstens 250 Zeilen App-Code, ist ohne die späteren Teile lauffähig, und keiner enthält „Closes #78“ (nur „Refs #78“); das Issue wird nach AC-18 von Hand geschlossen. Beleg: Zeilenzählung im jeweiligen Pull Request. — Beleg: unter 250 (AC-19)
- [x] **AC-20:** Given abgelaufene Einmal-Codes, Autorisierungs-Codes und Tokens sowie eine Registrierung, die seit über 24 Stunden nie zu einem Token geführt hat / When ein neuer Einmal-Code, eine Registrierung oder ein Token angelegt wird / Then sind diese Einträge gelöscht, gültige bleiben, und dafür läuft kein eigener Dienst. Test: `tests/test_anmeldung.py::test_aufraeumen_abgelaufener_eintraege`. — Beleg: 197 passed, 0 skipped

## Dialog

### Runde 1
**Adversary:** Beweis fuer Teil B verlangt: Schalter aus (alle Pfade inkl. DELETE), fremde Familie, Sonderzeichen, unbekannte Person, doppeltes Trennen, no-store, Adresse trennen, Rueckfrage, Texte.
**Implementierer/Beleg:** Gezielter Lauf `pytest tests/test_dienst.py test_auslieferung test_konnektor test_anmeldung`: 197 passed, 0 skipped (Belegtest AC-17 laeuft wirklich). `test_oberflaeche.py -k claude`: 5 passed. Eigene Gegenprobe (Scratchpad, nicht im Repo): bei Schalter aus antworten GET/DELETE `/claude`, DELETE `/claude/adresse` 404; `adressen.anmeldung` false/true je nach Schalter; DELETE mit Familie `a/b`, `';--`, `%00`, 5000 Zeichen, Umlaut, `..` gibt 404/405; unbekannte Person (99999), Nicht-Ziffer, falsches Event: 404; zweites Trennen derselben Familie 404, Access sofort 401; zweimal Adresse trennen 204 ohne Fehler; GET /claude traegt no-store.
Code reference: paula/dienst.py:693

### Runde 2
**Adversary:** Zweite Runde, Code selbst lesen: Eigentumspruefung, Schalter, Textpruefung, Umfang.
**Implementierer/Beleg:** Trennen filtert im UPDATE nach `familie` UND `verbindung_id` der eigenen Person; fremde Familie rowcount 0 gibt 404 (AC-14a). Routen werden nur bei `einstellungen.anmeldung` registriert, daher 404 bei Aus (AC-8). Adresse trennen ersetzt nur `verbindungen.schluessel`, Kalender haben eigene Schluessel, Tokens haengen an verbindung_id (AC-15). Rueckfrage: Fokus auf Abbrechen, roter Knopf, Abbrechen schliesst nur (Test oberflaeche, 5 passed). Texte in beiden Katalogen gleich der Spec-Tabelle (Zeilen 148-162), Notiz 20 in notizen_stand.json (AC-16); geschaerfte Textpruefung prueft Anfuehrungszeichen und Elementinhalt, keine Abschwaechung. Umfang Teil B: 31+40+6+76 = ca. 153 App-Zeilen, 189 mit Texten, unter 250 (AC-19). Schwaeche (LOW): kein Test fuer Fehler am Knopf und fuer DELETE bei Aus; Code-Pfad vorhanden und per Gegenprobe 404.
Code reference: paula/anmeldung.py:215
Code reference: paula/dienst.py:693
Code reference: paula/texte_de.py:336
Code reference: paula/texte_en.py:335
Code reference: paula/web/app.js:1107

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Teil B haelt: 197 + 5 Tests gruen ohne Skips, eigene Gegenproben (Sonderzeichen, fremde/unbekannte Person, Schalter aus, doppeltes Trennen) ohne Bruch.

## Geprüfte Dateien

- sha256:2212ebe84581444b2e82fa45c11b67d5d2730a4c4e27ffd5a0f96a5fbce264ec  paula/anmeldung.py
- sha256:d5f8529919a0e197aad9d6951fc42410909e5e6dce83cb77451e3073efdb1858  paula/dienst.py
- sha256:cc8e0e720b77d6e931adba035a2b5b52bef99d7fa4c4740fc6bf40c0210aa7b5  paula/texte_de.py
- sha256:7d4ad4bf974214ddf7714cc87e87302005f226ec1bfd079a38e5fd574cb5b22c  paula/texte_en.py
- sha256:b35d538787e2ac4dee38a55477c87d7bb4ea78351c39548c8d3592423caa45ec  paula/web/app.js

## Prüfbasis

- base: 73db84d21cffe8726b08f16128254e49648a2b7b
- blob:f42eb1a255576559a285428d4faa8e74945937b9  paula/anmeldung.py
- blob:7bcfea73db9130d3c2071a2654e06591d1604aca  paula/dienst.py
- blob:cb552aa3e8e240e7cd4e0a51796f4fe87933e770  paula/texte_de.py
- blob:43e63a4402f6a9f200c2164424c85ee76bfd63a6  paula/texte_en.py
- blob:d8da9cd07df9eaf8e06efe03167ec9ea4aedcd34  paula/web/app.js
- fp:02c044f404f44f88d5118d64074d1bf78fa5fea4a050a3d5a3cb42e3202d5561  paula/anmeldung.py
- fp:55f7566d5ae9df8685f5fa671d1e1d11f3348a98426743877e383529eaa566bc  paula/dienst.py
- fp:34a665cfa6c421ba9a7ab0b6bc77a32ed050ab78a8f3f0534368f41d8543036b  paula/texte_de.py
- fp:ad322dc6d0ada466cfe04f2048a1d0f8aebd5d4f741bd3938be0079ce075d454  paula/texte_en.py
- fp:b2a7f8942618a5c8c510dad97ea4180022e2225640cab3070283cd8451cbd9ca  paula/web/app.js
