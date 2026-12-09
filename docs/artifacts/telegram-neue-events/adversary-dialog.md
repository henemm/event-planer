# Adversary Dialog — telegram-neue-events
Spec: docs/specs/feature/telegram-neue-events.md
Datum: 2026-12-09 09:15

## Checkliste
- [x] **AC-1:** Given Token und Ziel sind gesetzt / When `POST /api/neu` ein Event anlegt (201) / Then geht genau eine Nachricht per POST an `<Basis>/bot<Token>/sendMessage` mit `chat_id` gleich dem Ziel und dem Text aus dem Katalog.
- [x] **AC-2:** Given `PAULA_TELEGRAM_THEMA` ist gesetzt / When gemeldet wird / Then enthält der Aufruf `message_thread_id` mit diesem Wert; ohne Thema fehlt das Feld, und in keinem Fall wird `parse_mode` mitgeschickt (Klartext).
- [x] **AC-3:** Given Token oder Ziel fehlt oder ist leer / When ein Event angelegt wird / Then gibt es keinen ausgehenden Aufruf, keinen Fehler und keinen Logeintrag, und die Antwort ist unverändert 201.
- [x] **AC-4:** Given Telegram antwortet nicht oder sehr langsam / When `POST /api/neu` aufgerufen wird / Then antwortet Paula mit 201, ohne auf Telegram zu warten; die Aufgabe ist in `bremsen["unterwegs"]` festgehalten und nach Ende (spätestens nach 10 Sekunden) wieder ausgetragen.
- [x] **AC-5:** Given Netzfehler, Zeitüberschreitung oder HTTP-Status ungleich 200 / When die Meldung scheitert / Then entsteht nur eine Logzeile mit Fehlerart oder Status; das Event bleibt angelegt, die Antwort bleibt 201, es gibt keine Wiederholung.
- [x] **AC-6:** Given das Senden scheitert in beliebiger Weise / When alle Logeinträge samt Ausnahmetexten und Tracebacks durchsucht werden / Then kommt das Token darin nicht vor, ebenso keine URL der Bot-API.
- [x] **AC-7:** Given die Anlegerin hat eine E-Mail-Adresse angegeben / When die Nachricht gebaut wird / Then enthält sie Titel, Zeitraum (formatiert wie `mail._datum`), Namen und Sprache des Events, aber nie die E-Mail-Adresse und nie den Link oder Schlüssel des Events.
- [x] **AC-8:** Given die Bremse oder die Prüfung lehnt das Anlegen ab (429 oder 400) / When `POST /api/neu` fehlschlägt / Then wird nichts gemeldet und nichts in `bremsen["unterwegs"]` eingetragen.
- [x] **AC-9:** Given die Vorgabesprache der Instanz / When die Nachricht gebaut wird / Then stammen alle Wörter aus dem Textkatalog dieser Sprache (`melden.neu_event` in `texte_de.py` und `texte_en.py`, beide mit denselben Platzhaltern), nicht aus dem Code.
- [x] **AC-10:** Given die Vorlage und die Doku / When sie geprüft werden / Then enthält `betrieb/einstellungen.beispiel` `PAULA_TELEGRAM_TOKEN=`, `PAULA_TELEGRAM_ZIEL=` und `PAULA_TELEGRAM_THEMA=` nur mit Platzhalter oder leer (kein echtes Token, keine echte Chat-Nummer), und `docs/betrieb.md` beschreibt alle drei sowie die Weitergabe des Namens.
- [x] **AC-11:** Given die gesamte Testsuite / When sie läuft / Then ruft sie nie die echte Bot-API auf (Basis-Adresse zeigt in Tests auf den lokalen Fake-Server) und alle Bestandstests bleiben grün.
- [x] **AC-12:** Given die Umsetzung / When sie geprüft wird / Then umfasst sie höchstens 5 App-Dateien und 250 Zeilen App-Code, ohne Schema-Stufe in `speicher.py` und ohne Einstellung `PAULA_MELDEN`.

## Dialog

### Runde 1 (AC-Abdeckung)
**Adversary:** Tests: `pytest tests/test_melden.py tests/test_auslieferung.py tests/test_dienst.py` = 111 passed, 0 failed. Je AC Code gelesen.
Confirmation: AC-1
Code reference: paula/melden.py:36 (URL `<adresse>/bot<token>/sendMessage`, `chat_id`, Text aus Katalog); Einhängen paula/dienst.py:292.
Confirmation: AC-2
Code reference: paula/melden.py:38 (`message_thread_id` nur wenn gesetzt, kein `parse_mode`).
Confirmation: AC-3
Code reference: paula/einstellungen.py:38 (`telegram_bereit`), paula/dienst.py:301 und paula/melden.py:34 (früher Rücksprung, kein Log).
Confirmation: AC-4
Code reference: paula/dienst.py:293 (create_task, `bremsen["unterwegs"]`, discard-Callback), paula/melden.py:19 (ZEITLIMIT 10); Test hängender Server.
Confirmation: AC-5
Code reference: paula/melden.py:43 (nur `type(e).__name__`, HTTP-Status, kein Retry).
Confirmation: AC-6
Code reference: paula/melden.py:44 (kein str(e), kein exception(), keine URL); Test 5/6 prüft caplog.
Confirmation: AC-7
Code reference: paula/melden.py:24 (nur titel, zeitraum via mail._datum, name, sprache; E-Mail und Schlüssel nicht gelesen).
Confirmation: AC-8
Code reference: paula/dienst.py:289 (Aufgabe erst nach Anlegen und Zählen; Bremse/Prüfung werfen vorher).
Confirmation: AC-9
Code reference: paula/texte_de.py:540 und paula/texte_en.py (gleiche Platzhalter titel, zeitraum, name, sprache; keine Wörter im Code).
Confirmation: AC-10
Code reference: betrieb/einstellungen.beispiel:34 (drei Zeilen leer), docs/betrieb.md:29 (Schritt 9 beschreibt alle drei und die Weitergabe des Namens); tests/test_auslieferung.py:1262.
Confirmation: AC-11
Code reference: tests/test_melden.py:33 (Fake-Server, telegram_adresse zeigt dorthin); 111 Tests grün. Die volle Suite wurde auftragsgemäß nicht gelaufen.
Confirmation: AC-12
Code reference: paula/einstellungen.py:23 (App-Dateien: melden, dienst, einstellungen, texte_de, texte_en = 5; Zeilen +80 inkl. 49 neu; keine Schema-Änderung in paula/speicher.py, kein PAULA_MELDEN).
**Implementierer:** –

### Runde 2 (Grenzfälle, Sicherheit)
**Adversary:**
- Token in Logs/aiohttp-Ausnahmen: aiohttp-Ausnahmen tragen die URL in str(), geloggt wird aber nur der Klassenname (melden.py:44); kein exc_info, kein Traceback. `except Exception` lässt CancelledError (BaseException) durch, das ist kein Leck. Ausnahmen aus `senden` können nicht in "Task exception never retrieved" münden, da alles gefangen wird. Kein Fund.
- Aufgabe festgehalten/ausgetragen: Menge `unterwegs` wird per Callback geleert; Test belegt Austrag nach Zeitlimit. Kein Fund.
- Keine Meldung bei 400/429: Test `test_abgelehnt_wird_nichts_gemeldet`; Code erreicht die Zeile nicht. Kein Fund.
- Event-Sprache unbekannter Code: `melden.nachricht` wirft KeyError (selbst probiert), wird in `_neu_melden` (dienst.py:304) gefangen und als Klassenname geloggt; Antwort 201 unberührt. Sprachcode wird zudem in speicher.py:257 vorab geprüft. Kein Fund.
- Leeres Thema: `""` ist falsy, Feld fehlt (Test 2). Leeres Token/Ziel: kein Aufruf. Kein Fund.
- Thema als String: `telegram_thema` bleibt String, geht als JSON-String "7" raus. Spec sagt "mit diesem Wert"; Telegram nimmt in der Praxis numerische Strings an, aber nicht lokal gegen die echte API belegbar. Nicht geprüft, nur Hinweis (Finding F001, LOW). Der Test erwartet offenbar den Stringwert.
- Platzhalter in Titel/Name (`{x}`) werden nicht erneut formatiert (probiert). Kein Fund.
- Ungültiger Wert für Zeit: Zeitlimit gilt für den ganzen Aufruf (ClientTimeout total).
**Implementierer:** –

## Findings
Code reference: paula/melden.py:38
- {id: F001, severity: LOW, category: edge_case, description: "message_thread_id wird als String statt Zahl gesendet; die Telegram-Bot-API nennt den Parameter Integer", evidence: "siehe Code reference", remediation: "Optional: bei rein numerischem Thema int() verwenden. Kein Spec-Verstoß (AC-2 nennt nur den Wert), keine Änderung nötig."}

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 111 passed, 0 failed, 0 übersprungen (Teilmenge; volle Suite nicht gelaufen)
Edge cases: geprüft, keine kaputt (F001 nur LOW-Hinweis)
Regressions: keine gefunden
Checklist: 12/12 belegt

## Geprüfte Dateien

- sha256:64a71cf93f730dbe348189acc978e0f8a4e3e54c420c6baa28a4f02ef1e36fc2  betrieb/einstellungen.beispiel
- sha256:8a1257af8e5269c4f1053959553d9779055c746a23faad0db4fa47c3f9a203c9  paula/dienst.py
- sha256:2cd25561f35503742d202caba763ce6e0503da18c063a4d7abc300d9b404952f  paula/einstellungen.py
- sha256:00930b7f23fe059333705af9451a24536df076a08dc2622e745de9e18428645f  paula/melden.py
- sha256:2c1d33869689ead16781c282ab5e376de7d1914512a665920a8db530317d26b8  paula/texte_de.py
- sha256:79d16b7647a9a66091d9addbb5dd9231a20ccdc0fcff735abe2e068fc12c1508  tests/test_melden.py

## Prüfbasis

- base: ef1063ef62a934252206f01b636f9c73a38cfc55
- blob:d6799b37cbad5723279f578f38a87cb28eeb1154  betrieb/einstellungen.beispiel
- blob:3a306e5354de750ec9660c4c6ac9d86bd7e3f479  paula/dienst.py
- blob:a08c6227e3f83ba102d3dac8e389d6a3d2aab1d9  paula/einstellungen.py
- blob:cba4c7c2e62c9d638960e39fb4f3892c501b3e31  paula/melden.py
- blob:ef8eaf0a1aff695bf9dd10e3f8efb646f9f52467  paula/texte_de.py
- blob:a78edf32efb7316e4bac95c48468f74d468960a6  tests/test_melden.py
- fp:eb6a82f2166165962af47ab8bc40ef91f5f0ef45f0710c64e9116c012d62b01e  betrieb/einstellungen.beispiel
- fp:6b3aed80e4604b7ad543725a906b2d3a0d0a4402b5643b41e4b0ae09e1c1b3db  paula/dienst.py
- fp:e9b0096ad7c3f662be200eba84b56d592e2e2c1a79f4a1b55035d965543db929  paula/einstellungen.py
- fp:3f6ac1358f6518f88e2f08d0f02f72fb3c692f600c771c1700123fa4006d18cd  paula/melden.py
- fp:cb06e789fc55a64e112dcbc55877f794032f2da13063b6dee49e211cb797e2df  paula/texte_de.py
- fp:52cfdf208a4c162a4f417c8e4af59d35e0dc6123dbdd1c1526ebc59a5867ca8b  tests/test_melden.py

## Nachtrag Orchestrator

Code reference: paula/texte_en.py:539 (AC-9 englischer Katalog, `melden.neu_event`, gleiche Platzhalter wie DE).
- F001 (LOW, Thema als String): bewusst belassen; AC-2 erfüllt, Telegram nimmt numerische Kennungen auch als Text an. Wird beim echten Testlauf auf dem Server mitbelegt.

## Geprüfte Dateien

- sha256:64a71cf93f730dbe348189acc978e0f8a4e3e54c420c6baa28a4f02ef1e36fc2  betrieb/einstellungen.beispiel
- sha256:8a1257af8e5269c4f1053959553d9779055c746a23faad0db4fa47c3f9a203c9  paula/dienst.py
- sha256:2cd25561f35503742d202caba763ce6e0503da18c063a4d7abc300d9b404952f  paula/einstellungen.py
- sha256:00930b7f23fe059333705af9451a24536df076a08dc2622e745de9e18428645f  paula/melden.py
- sha256:2c1d33869689ead16781c282ab5e376de7d1914512a665920a8db530317d26b8  paula/texte_de.py
- sha256:79d16b7647a9a66091d9addbb5dd9231a20ccdc0fcff735abe2e068fc12c1508  tests/test_melden.py

## Prüfbasis

- base: ef1063ef62a934252206f01b636f9c73a38cfc55
- blob:d6799b37cbad5723279f578f38a87cb28eeb1154  betrieb/einstellungen.beispiel
- blob:3a306e5354de750ec9660c4c6ac9d86bd7e3f479  paula/dienst.py
- blob:a08c6227e3f83ba102d3dac8e389d6a3d2aab1d9  paula/einstellungen.py
- blob:cba4c7c2e62c9d638960e39fb4f3892c501b3e31  paula/melden.py
- blob:ef8eaf0a1aff695bf9dd10e3f8efb646f9f52467  paula/texte_de.py
- blob:a78edf32efb7316e4bac95c48468f74d468960a6  tests/test_melden.py
- fp:eb6a82f2166165962af47ab8bc40ef91f5f0ef45f0710c64e9116c012d62b01e  betrieb/einstellungen.beispiel
- fp:6b3aed80e4604b7ad543725a906b2d3a0d0a4402b5643b41e4b0ae09e1c1b3db  paula/dienst.py
- fp:e9b0096ad7c3f662be200eba84b56d592e2e2c1a79f4a1b55035d965543db929  paula/einstellungen.py
- fp:3f6ac1358f6518f88e2f08d0f02f72fb3c692f600c771c1700123fa4006d18cd  paula/melden.py
- fp:cb06e789fc55a64e112dcbc55877f794032f2da13063b6dee49e211cb797e2df  paula/texte_de.py
- fp:52cfdf208a4c162a4f417c8e4af59d35e0dc6123dbdd1c1526ebc59a5867ca8b  tests/test_melden.py
- AC-11 vollständig: ganze Testsuite grün (556 bestanden), siehe docs/artifacts/telegram-neue-events/test-run-output.txt.

## Geprüfte Dateien

- sha256:64a71cf93f730dbe348189acc978e0f8a4e3e54c420c6baa28a4f02ef1e36fc2  betrieb/einstellungen.beispiel
- sha256:8a1257af8e5269c4f1053959553d9779055c746a23faad0db4fa47c3f9a203c9  paula/dienst.py
- sha256:2cd25561f35503742d202caba763ce6e0503da18c063a4d7abc300d9b404952f  paula/einstellungen.py
- sha256:00930b7f23fe059333705af9451a24536df076a08dc2622e745de9e18428645f  paula/melden.py
- sha256:2c1d33869689ead16781c282ab5e376de7d1914512a665920a8db530317d26b8  paula/texte_de.py
- sha256:79d16b7647a9a66091d9addbb5dd9231a20ccdc0fcff735abe2e068fc12c1508  tests/test_melden.py

## Prüfbasis

- base: ef1063ef62a934252206f01b636f9c73a38cfc55
- blob:d6799b37cbad5723279f578f38a87cb28eeb1154  betrieb/einstellungen.beispiel
- blob:3a306e5354de750ec9660c4c6ac9d86bd7e3f479  paula/dienst.py
- blob:a08c6227e3f83ba102d3dac8e389d6a3d2aab1d9  paula/einstellungen.py
- blob:cba4c7c2e62c9d638960e39fb4f3892c501b3e31  paula/melden.py
- blob:ef8eaf0a1aff695bf9dd10e3f8efb646f9f52467  paula/texte_de.py
- blob:a78edf32efb7316e4bac95c48468f74d468960a6  tests/test_melden.py
- fp:eb6a82f2166165962af47ab8bc40ef91f5f0ef45f0710c64e9116c012d62b01e  betrieb/einstellungen.beispiel
- fp:6b3aed80e4604b7ad543725a906b2d3a0d0a4402b5643b41e4b0ae09e1c1b3db  paula/dienst.py
- fp:e9b0096ad7c3f662be200eba84b56d592e2e2c1a79f4a1b55035d965543db929  paula/einstellungen.py
- fp:3f6ac1358f6518f88e2f08d0f02f72fb3c692f600c771c1700123fa4006d18cd  paula/melden.py
- fp:cb06e789fc55a64e112dcbc55877f794032f2da13063b6dee49e211cb797e2df  paula/texte_de.py
- fp:52cfdf208a4c162a4f417c8e4af59d35e0dc6123dbdd1c1526ebc59a5867ca8b  tests/test_melden.py

## Geprüfte Dateien

- sha256:64a71cf93f730dbe348189acc978e0f8a4e3e54c420c6baa28a4f02ef1e36fc2  betrieb/einstellungen.beispiel
- sha256:8a1257af8e5269c4f1053959553d9779055c746a23faad0db4fa47c3f9a203c9  paula/dienst.py
- sha256:2cd25561f35503742d202caba763ce6e0503da18c063a4d7abc300d9b404952f  paula/einstellungen.py
- sha256:00930b7f23fe059333705af9451a24536df076a08dc2622e745de9e18428645f  paula/melden.py
- sha256:2c1d33869689ead16781c282ab5e376de7d1914512a665920a8db530317d26b8  paula/texte_de.py
- sha256:93b37a417490895d95b20efe12eb4c49c894cdc0912ae456f1c729d03aa2d024  paula/texte_en.py
- sha256:79d16b7647a9a66091d9addbb5dd9231a20ccdc0fcff735abe2e068fc12c1508  tests/test_melden.py

## Prüfbasis

- base: ef1063ef62a934252206f01b636f9c73a38cfc55
- blob:d6799b37cbad5723279f578f38a87cb28eeb1154  betrieb/einstellungen.beispiel
- blob:3a306e5354de750ec9660c4c6ac9d86bd7e3f479  paula/dienst.py
- blob:a08c6227e3f83ba102d3dac8e389d6a3d2aab1d9  paula/einstellungen.py
- blob:cba4c7c2e62c9d638960e39fb4f3892c501b3e31  paula/melden.py
- blob:ef8eaf0a1aff695bf9dd10e3f8efb646f9f52467  paula/texte_de.py
- blob:5ab37efff2b009abcfd7ae2dcb4dc7f6e92fae0c  paula/texte_en.py
- blob:a78edf32efb7316e4bac95c48468f74d468960a6  tests/test_melden.py
- fp:eb6a82f2166165962af47ab8bc40ef91f5f0ef45f0710c64e9116c012d62b01e  betrieb/einstellungen.beispiel
- fp:6b3aed80e4604b7ad543725a906b2d3a0d0a4402b5643b41e4b0ae09e1c1b3db  paula/dienst.py
- fp:e9b0096ad7c3f662be200eba84b56d592e2e2c1a79f4a1b55035d965543db929  paula/einstellungen.py
- fp:3f6ac1358f6518f88e2f08d0f02f72fb3c692f600c771c1700123fa4006d18cd  paula/melden.py
- fp:cb06e789fc55a64e112dcbc55877f794032f2da13063b6dee49e211cb797e2df  paula/texte_de.py
- fp:5db8b4fb6d350f0a7a04dff8d5bad5547874432c90f12b2a5db046c919139093  paula/texte_en.py
- fp:52cfdf208a4c162a4f417c8e4af59d35e0dc6123dbdd1c1526ebc59a5867ca8b  tests/test_melden.py
