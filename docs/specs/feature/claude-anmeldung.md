---
entity_id: claude-anmeldung
type: feature
created: 2026-12-28
updated: 2026-12-28
status: draft
workflow: claude-anmeldung
version: "1.0"
tags: [pwa, claude, konnektor, oauth, anmeldung, trennen, sicherheit, textkatalog]
---

# Claude verbinden: Anmeldung und Trennen (Issue #78, PWA-19)

## Approval

- [ ] Approved

## Purpose

Claude verbindet sich heute nur über eine geheime Adresse, die sich nicht gezielt zurücknehmen lässt. Künftig meldet sich Claude über eine Anmeldung nach OAuth 2.1 an (kurz gültiger Einmal-Code aus „Mit Claude verbinden“, keine Konten, keine Passwörter), und jede Verbindung lässt sich in der App auf derselben Seite mit Rückfrage trennen; danach hat sie sofort keinen Zugang mehr. Bestehende Adress-Verbindungen laufen unverändert weiter, bis sie getrennt werden. Teil von Epic #72, ausgeliefert in drei Teilen A1, A2, B.

## Source

- **File:** `paula/anmeldung.py` (neu), `paula/speicher.py`, `paula/einstellungen.py`, `paula/dienst.py`, `paula/konnektor.py`, `paula/web/app.js`, `paula/web/app.css`, `paula/texte_de.py`, `paula/texte_en.py`
- **Identifier:** neu `class Anmeldung` in `anmeldung.py`; `SCHEMA` Stufe 8 und `Planer.event_aufnehmen`, `Planer.link_ersetzen` in `speicher.py`; Einstellung `anmeldung` (`PAULA_ANMELDUNG`); in `dienst.py` die Handler zu `/register`, `/token`, `/authorize`, `/mcp`, den beiden `/.well-known/…`-Dokumenten und den Verbindungen unter `/api/e/{s}/personen/{id}/…`; in `konnektor.py` `zugang()` und `werkzeuge()`; in `app.js` `claude()` und neu die Liste der Verbindungen mit Rückfrage nach dem Muster `ersetzenFragen`

Kontext, Analyse und Entscheidungen des Tech Leads: `docs/context/claude-anmeldung.md`. Vorbild für den Ablauf ist die OAuth-Umsetzung eines anderen Projekts des Betreibers (dort in Betrieb); Paula übernimmt sie ohne Sitzung.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `Planer`, Tabelle `verbindungen`, `personen.verbindung_id` | module | Eine Verbindung gilt für alle eigenen Events der Person; Codes und Tokens hängen an `verbindungen.id` |
| `PRAGMA foreign_keys = ON` (`speicher.py`) | module | `ON DELETE CASCADE` löst Codes und Tokens, wenn eine Verbindung gelöscht wird |
| `Planer.event_aufnehmen`, `Planer.link_ersetzen`, `Planer._aufraeumen` | function | Bestandsverhalten: aufgelöste Verbindungen nehmen ihre Anmeldungen per CASCADE mit |
| `konnektor.zugang`, `konnektor.antwort`, `konnektor.werkzeuge` | function | Bearer-Zugang neben dem Adress-Zugang; Hinweise je Werkzeug |
| `paula/einstellungen.py` | module | Neue Einstellung `PAULA_ANMELDUNG` (Vorgabe aus) und `PAULA_ANMELDUNG_LOOPBACK` (Vorgabe aus) |
| `paula/texte.py`, `texte_de.py`, `texte_en.py` | module | Alle sichtbaren Texte, auch die der Anmeldeseite |
| `paula/web/app.js` `#frage`, `ersetzenFragen`, `adressFeld`, `adresseZeigen` | module | Bausteine für Rückfrage, Adresse zum Kopieren und Dialog |
| `docs/produkt.md` | doc | Regel „eine Verbindung für alle eigenen Events“ bleibt |
| Kalender-Abos (`paula/kalender.py`), Betreiber-Konnektor | module | Unverändert |
| MCP-Programm (Python-Paket `mcp`) | tests | Nur in einer Wegwerf-Umgebung für den Beleg; keine neue Abhängigkeit im Repo |
| Keine neuen Bibliotheken im Repo | – | – |

## Scope

### Affected Files

| Teil | File | Change Type | Description |
|------|------|-------------|-------------|
| A1 | `paula/anmeldung.py` | CREATE | Clients (DCR), Einmal-Codes, Autorisierungs-Codes, Tokens, Bremse; nur SHA-256 gespeichert (ca. +150) |
| A1 | `paula/speicher.py` | MODIFY | Schema-Stufe 8; Aufräumen abgelaufener Einträge in `_aufraeumen` (ca. +20) |
| A1 | `paula/einstellungen.py` | MODIFY | `anmeldung`, `anmeldung_loopback` (ca. +5) |
| A2 | `paula/dienst.py` | MODIFY | Endpunkte, Schalter, 401-Antwort (ca. +120) |
| A2 | `paula/konnektor.py` | MODIFY | Bearer-Zugang (ca. +30) |
| A2 | `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Texte der Anmeldeseite (je ca. +15) |
| B | `paula/dienst.py` | MODIFY | Code erzeugen, Liste, Trennen (ca. +50) |
| B | `paula/web/app.js`, `paula/web/app.css` | MODIFY | Dialog, Liste, Rückfrage (ca. +90) |
| B | `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Texte der App und Änderungsnotiz (je ca. +20) |
| B | `tests/notizen_stand.json` | MODIFY | Neuer Stand der App mit Änderungsnotiz |
| A1/A2/B | `tests/test_anmeldung.py` (neu), `test_speicher.py`, `test_dienst.py`, `test_konnektor.py`, `test_oberflaeche.py`, `test_auslieferung.py` | CREATE/MODIFY | Tests je Teil; der Belegtest nutzt den Browser der Oberflächentests |
| B | `docs/umsetzung.md`, `docs/produkt.md`, `docs/betrieb.md` | MODIFY | Anmeldung, Schalter, Trennen |

### Estimated Changes

- Files: 9 Code- und Textdateien, 6 Testdateien, 3 Doku-Dateien
- LoC: je Teil höchstens 250 App-Code (A1 ca. 185, A2 ca. 180, B ca. 160), ca. +450 Tests insgesamt

### Auslieferung in drei Teilen

Je Teil ein eigener Pull Request, einzeln grün und für sich lauffähig; bei ausgeschaltetem Schalter ändert sich für Nutzer nichts. Kein Pull Request enthält „Closes #78“; alle verweisen mit „Refs #78“. Das Issue wird erst nach dem vollständigen Live-Beleg (AC-18 a und b) von Hand geschlossen.

### Nicht im Umfang

- Aufnehmen weiterer Events per Einmal-Code (`event_aufnehmen` bleibt mit der Adresse).
- Konten, Passwörter, Sitzungen oder E-Mail-Anmeldung.
- Änderung an Kalender-Abos und am Betreiber-Konnektor.
- Abschaffung der Adress-Verbindung; sie bleibt als Weg bestehen.
- Freier Abruf fremder Client-Beschreibungen (kein CIMD außer der festen Adresse von claude.ai).

## Implementation Details

### Datenmodell (Schema-Stufe 8, nur angehängt)

Alle Tabellen speichern Geheimnisse nur als SHA-256. Alle Verweise auf die Verbindung tragen `REFERENCES verbindungen(id) ON DELETE CASCADE`.

| Tabelle | Spalten (Auszug) |
|---|---|
| `oauth_client` | `id`, Name, Rücksprung-Adressen, angelegt |
| `anmeldecode` | `hash` (Primärschlüssel), `verbindung_id`, `ablauf` |
| `oauth_code` | `hash`, `client_id`, `verbindung_id`, `rueck`, `challenge`, `ablauf` |
| `oauth_token` | `hash`, `art` (access/refresh), `familie`, `client_id`, `verbindung_id`, `ablauf`, `benutzt`, `widerrufen`, `seit` |

Je Verbindung höchstens ein offener Einmal-Code: ein neuer ersetzt den alten.

### Abläufe

1. **Entdeckung:** `GET /.well-known/oauth-protected-resource/mcp` nennt Ressource und Anmeldeserver; `GET /.well-known/oauth-authorization-server` nennt `authorize`, `token`, `register`, Methode S256, Gewährung `authorization_code` und `refresh_token`. `POST /mcp` ohne gültigen Bearer antwortet 401 mit `WWW-Authenticate: Bearer resource_metadata=…`.
2. **DCR (`POST /register`):** Nur wenn jede Rücksprung-Adresse exakt einer der erlaubten entspricht: `https://claude.ai/api/mcp/auth_callback` und `https://claude.com/api/mcp/auth_callback` (laut Anthropic-Doku vom 28.12.2026 ist claude.ai die heutige Adresse; der Hilfeartikel kündigt einen späteren Wechsel auf claude.com an und empfiehlt, beide zuzulassen); bei `PAULA_ANMELDUNG_LOOPBACK` zusätzlich `http://127.0.0.1:<Port>/…` oder `http://localhost:<Port>/…`; sonst 400 `invalid_redirect_uri`. Die feste Client-Beschreibung von claude.ai wird ohne Abruf aus dem Netz anerkannt. Claude registriert sich als öffentlicher Client (`token_endpoint_auth_method=none`).
3. **Einmal-Code:** 8 Zeichen aus einem Alphabet ohne verwechselbare Zeichen (ca. 40 Bit), 10 Minuten gültig, einmalig. Die App erzeugt ihn auf Wunsch (Teil B).
4. **`GET /authorize`:** Seite ohne Skript mit Feld für den Einmal-Code; Prüfung von `client_id`, exaktem Rücksprung, `code_challenge` und `code_challenge_method=S256` (Pflicht). Der Parameter `resource` (RFC 8707, im MCP-Standard für Clients verlangt, in der Anthropic-Doku nicht erwähnt) ist erlaubt, aber nicht Pflicht; kommt er mit, muss er exakt `<basis>/mcp` sein, sonst Ablehnung. Dasselbe gilt in `POST /token`. Die Schutzregeln der Seite (`form-action`) erlauben das Absenden an `/authorize` und die anschließende Weiterleitung an die erlaubten Rücksprung-Adressen.
5. **`POST /authorize`:** Prüft den Einmal-Code atomar und verbraucht ihn; bei Erfolg Autorisierungs-Code (5 Minuten, einmalig) und Weiterleitung 302 an den Rücksprung mit `code` und `state`. Bei Fehler dieselbe Seite mit Meldung. Bremse im Prozess: höchstens 10 Fehleingaben je Minute insgesamt, danach Ablehnung mit Wartehinweis (auch für richtige Codes).
6. **`POST /token` (Formular, ASCII):** `authorization_code` mit PKCE-Prüfung (S256, Konstantzeit-Vergleich), gleicher Rücksprung und Client; liefert Access (1 Stunde) und Refresh (90 Tage), beide an derselben Verbindung und Familie.
7. **Refresh mit Rotation:** Jeder Refresh wird beim Einlösen verbraucht und durch einen neuen ersetzt. Wird ein schon verbrauchter Refresh erneut vorgelegt, ist die ganze Familie widerrufen.
8. **Widerruf:** Trennen widerruft die Familie (Access und Refresh); der nächste Aufruf mit ihrem Access antwortet 401, kein Token-Cache, jeder Aufruf prüft in SQLite.
9. **Aufräumen:** Abgelaufene Einmal-Codes, Autorisierungs-Codes und Tokens (auch widerrufene nach Ablauf) sowie Registrierungen, die nach 24 Stunden nie zu einem Token geführt haben, werden gelöscht, und zwar beim Anlegen neuer Einträge (Einmal-Code, Registrierung, Token) im selben Speicherzugriff; kein eigener Dienst, kein Zeitplan.

### Endpunkte

| Methode, Pfad | Zweck | Teil |
|---|---|---|
| `GET /.well-known/oauth-protected-resource/mcp`, `GET /.well-known/oauth-authorization-server` | Entdeckung | A2 |
| `POST /register`, `GET/POST /authorize`, `POST /token` | Anmeldung | A2 |
| `POST /mcp` (Bearer) | Konnektor für angemeldete Verbindungen | A2 |
| `POST /mcp/{schluessel}` | Unverändert (Adresse und Betreiber) | – |
| `POST /api/e/{s}/personen/{id}/claude/code` | Einmal-Code erzeugen, Antwort `{code, gueltig_bis}`, `no-store` | B |
| `GET /api/e/{s}/personen/{id}/claude` | Liste: je angemeldeter Familie `{id, name, seit, zuletzt}` und der Eintrag „über Adresse“ | B |
| `DELETE /api/e/{s}/personen/{id}/claude/{familie}` | Familie trennen; `familie = adresse` ersetzt den Verbindungsschlüssel; gehört die Familie nicht zur Verbindung der Person, 404 | B |
| `GET /api/e/{s}/personen/{id}/adressen` | Unverändert (Konnektor-Adresse und Kalender-Adressen) | – |

### Schalterverhalten

`PAULA_ANMELDUNG` ist standardmäßig aus. Aus: `/register`, `/authorize`, `/token`, `/mcp`, beide `/.well-known/…`-Pfade und die Pfade unter `…/claude` antworten 404 wie jede unbekannte Adresse; die App zeigt in „Mit Claude verbinden“ nur die Adresse wie heute. Ein: alle Pfade laufen. Eingeschaltet wird erst nach gelungenem Live-Beleg (AC-18); gelingt er nicht, bleibt der Schalter aus. Die Schema-Stufe 8 wird unabhängig vom Schalter angelegt.

### Bestandsverhalten

- `event_aufnehmen`: Anmeldungen werden nicht umgehängt. Wird die aufgenommene Verbindung leer und von `_aufraeumen` gelöscht, enden ihre Einmal-Codes, Autorisierungs-Codes und Tokens per CASCADE, genau wie heute ihre Adresse. So reicht ein alter Zugang nie an weitere Events; die Anmeldungen der aufnehmenden Verbindung bleiben und reichen wie ihre Adresse an alle ihre Events.
- `link_ersetzen`: Verbindungen werden aufgelöst, ihre Codes und Tokens fallen per CASCADE weg. Das ist Absicht: alles neu, passend zur Spec „Link ersetzen“.
- Bestehende Adress-Verbindungen und deren Kalender-Adressen bleiben ohne jede Änderung gültig.

### Trennen

Die Liste in „Mit Claude verbinden“ zeigt nur die Familien der eigenen Verbindung; eine Familie einer anderen Verbindung lässt sich über diese Person weder sehen noch trennen (404). Sie zeigt je angemeldeter Familie eine Karte (Name des Clients, „verbunden seit“, „zuletzt benutzt“) und dazu die Karte „Über Adresse“. „Trennen“ öffnet im Fenster `#frage` eine Rückfrage nach dem Muster `ersetzenFragen` (roter Bestätigungsknopf, Fokus auf „Abbrechen“). Nach dem Ja:

- Familie: beide Tokens widerrufen; Liste neu laden; Meldung bei Fehlern direkt am Knopf.
- Adresse: Verbindungsschlüssel der Verbindung wird ersetzt; die alte Adresse antwortet sofort 404; Kalender-Abos (eigener Schlüssel) bleiben unberührt; die App zeigt die neue Adresse.

Neu verbinden geht jederzeit mit einem neuen Einmal-Code oder der neuen Adresse.

### Werkzeuge

`werkzeuge()` setzt `readOnlyHint` und `destructiveHint` schon. Neu ist ein Test, der für jedes Werkzeug (Person und Betreiber, beide Sprachen) beide Angaben als Wahrheitswert verlangt.

### Texte (nur im Textkatalog, DE und EN, Schlüssel gleich)

| Schlüssel | Deutsch | Englisch |
|---|---|---|
| `app.claude.anmelden.titel` | Anmelden statt Adresse | Sign in instead of an address |
| `app.claude.anmelden.text` | Erzeuge einen Code und gib ihn in Claude beim Anmelden ein. Er gilt 10 Minuten und nur einmal. | Create a code and enter it in Claude when signing in. It is valid for 10 minutes and only once. |
| `app.claude.code.neu` | Code erzeugen | Create code |
| `app.claude.code.gueltig` | Dein Code: {code}. Gültig bis {uhrzeit}. | Your code: {code}. Valid until {uhrzeit}. |
| `app.claude.liste.titel` | Verbundene Claude-Apps | Connected Claude apps |
| `app.claude.liste.leer` | Noch keine Anmeldung. | No sign-in yet. |
| `app.claude.liste.seit` | verbunden seit {datum} | connected since {datum} |
| `app.claude.liste.zuletzt` | zuletzt benutzt {datum} | last used {datum} |
| `app.claude.liste.nie` | noch nie benutzt | never used |
| `app.claude.adresse.name` | Über Adresse | Via address |
| `app.claude.trennen` | Trennen | Disconnect |
| `app.claude.trennen.frage` | Verbindung trennen? | Disconnect? |
| `app.claude.trennen.text` | Über diese Verbindung hat Claude danach keinen Zugang mehr zu deinen Events. Du kannst jederzeit neu verbinden. | Through this connection, Claude will no longer have access to your events. You can connect again at any time. |
| `app.claude.trennen.adresse` | Die bisherige Adresse funktioniert danach nicht mehr. Du bekommst eine neue. Dein Kalender-Abo bleibt unverändert. | The current address stops working. You get a new one. Your calendar subscription stays as it is. |
| `app.claude.getrennt` | Verbindung getrennt. | Disconnected. |
| `anmeldung.titel` | Claude mit Paula verbinden | Connect Claude to Paula |
| `anmeldung.text` | Gib den Code ein, den du in Paula unter „Mit Claude verbinden“ erzeugt hast. | Enter the code you created in Paula under “Connect with Claude”. |
| `anmeldung.feld` | Code | Code |
| `anmeldung.knopf` | Verbinden | Connect |
| `anmeldung.falsch` | Der Code stimmt nicht oder ist abgelaufen. | The code is wrong or has expired. |
| `anmeldung.bremse` | Zu viele Versuche. Bitte warte eine Minute. | Too many attempts. Please wait a minute. |
| `anmeldung.ungueltig` | Diese Anfrage ist ungültig. Beginne in Claude von vorn. | This request is invalid. Start again in Claude. |

Änderungsnotiz zu Teil B mit der nächsten freien Nummer: `satz` „Du kannst Claude jetzt über eine Anmeldung verbinden und die Verbindung in der App trennen.“ / „You can now connect Claude through a sign-in and disconnect it in the app.“ und `punkt.1` „Unter „Mit Claude verbinden“ erzeugst du einen Code, siehst alle Verbindungen und trennst sie mit einem Tipp.“ / „Under “Connect with Claude” you create a code, see all connections and disconnect them with one tap.“

### Reihenfolge

Je Teil: Tests (TDD RED), Code, ganze Testreihe. Vor Teil B Entwurf der sichtbaren Stellen (Dialog, Liste, Rückfrage) mit erfundenen Daten nur zur eigenen Prüfung gegen das Bedienkonzept; keine Vorlage an den Product Owner (Auflage des Leitstands). Vor Teil B muss der Belegtest (AC-17) einmal wirklich gelaufen sein, nicht übersprungen. Teil B endet mit dem Live-Beleg AC-18 (a); der Schalter wird erst nach AC-18 (b) eingeschaltet.

### Beleg mit echtem MCP-Programm

1. In den Tests (Teil A2): Wegwerf-Umgebung mit dem MCP-Python-Paket, Dienst mit `PAULA_ANMELDUNG` und Loopback an, Einmal-Code aus dem Speicher; das Programm macht Entdeckung, DCR, Authorize, Token, Werkzeugliste, einen lesenden und einen schreibenden Aufruf. Der Anmeldeschritt läuft in einem echten Browser (dem der Oberflächentests), der die Seite öffnet, den Code eingibt und absendet, nicht als nachgebautes Formular: nur so zeigt sich, ob die Schutzregeln der Seite (`form-action`) die Weiterleitung blockieren. Wird der Test übersprungen (Paket oder Browser fehlt), gilt AC-17 als nicht belegt.
2. Live (nach Teil B, nachgelagert), zweistufig. Der Beleg braucht `PAULA_ANMELDUNG` an; deshalb nur für die Dauer des Belegs an, zu einer ruhigen Zeit, danach sofort wieder aus samt Loopback; dauerhaft an erst, wenn (a) und (b) gelungen sind. Kann die Sitzung (b) nicht selbst, schaltet sie für (b) gar nicht erst ein und meldet sich beim Leitstand. Stufen: (a) am eigens angelegten, erfundenen Test-Event mit dem MCP-Programm samt Browser; Loopback nur für diesen Beleg an und danach wieder aus; (b) claude.ai selbst. Danach Trennen und Test-Event entfernen. Kann die Sitzung (b) nicht selbst durchführen, bleibt die Anmeldung aus, das Issue offen, und sie meldet es dem Leitstand.

### Bekannte Grenzen und Risiken

- Wer den Event-Link hat, kann einen Code erzeugen; das entspricht der heute sichtbaren Adresse und ist keine neue Fläche.
- Die Bremse zählt im Prozess und ist nach einem Neustart leer; wegen 40 Bit, 10 Minuten und Einmaligkeit ausreichend.
- Rücksprung-Adressen werden exakt verglichen; PKCE S256 ist Pflicht; ein Code wird atomar verbraucht.
- Der Beleg über das SDK ersetzt nicht die echte Browser-Anmeldung; beides wird getrennt ausgewiesen.
- Fällt der Live-Beleg aus, bleibt der Schalter aus und Teil A1/A2/B sind ohne Wirkung für Nutzer.
- Wechselt Anthropic die Rücksprung-Adresse, deckt die Liste claude.ai und claude.com ab; eine weitere Adresse bräuchte eine Änderung.

## Definition of Done

- [ ] Jedes Acceptance Criterion ohne den Zusatz „nachgelagert“ ist durch einen automatischen Test belegt
- [ ] Jeder der drei Teile hat höchstens 250 Zeilen App-Code, ist einzeln grün, kein „Closes #78“; das Issue wird nach AC-18 von Hand geschlossen
- [ ] Die ganze Testreihe ist grün
- [ ] Der Live-Beleg ist erbracht (AC-18 a und b), erst danach ist `PAULA_ANMELDUNG` an und Loopback aus

## Test Plan

### Automated Tests (TDD RED)

- [ ] Test 1 (`test_anmeldung.py`, A1): GIVEN eine Verbindung mit Einmal-Code WHEN er zweimal eingelöst wird THEN gelingt nur das erste Mal; abgelaufene und falsche Codes scheitern; ein neuer Code ersetzt den alten.
- [ ] Test 2 (`test_anmeldung.py`, A1): GIVEN ein Refresh WHEN er zweimal eingelöst wird THEN ist die ganze Familie widerrufen; der Datenbankinhalt enthält keine Klartext-Geheimnisse.
- [ ] Test 3 (`test_speicher.py`, A1): GIVEN zwei Verbindungen mit Tokens WHEN `event_aufnehmen` und `link_ersetzen` laufen THEN enden die Tokens der aufgelösten Verbindung in beiden Fällen, die der aufnehmenden bleiben, Adress-Verbindungen unberührt.
- [ ] Test 4 (`test_dienst.py`, A2): GIVEN Schalter aus WHEN die neuen Pfade abgerufen werden THEN antworten alle mit 404; mit Schalter an laufen Entdeckung, DCR, Authorize und Token; `POST /mcp` ohne Bearer gibt 401 mit `WWW-Authenticate`.
- [ ] Test 5 (`test_konnektor.py`, A2): GIVEN die Werkzeuglisten für Person und Betreiber in DE und EN WHEN sie geprüft werden THEN trägt jedes Werkzeug `readOnlyHint` und `destructiveHint` als Wahrheitswert.
- [ ] Test 6 (`test_anmeldung.py`, A2): GIVEN eine Wegwerf-Umgebung mit MCP-Programm und Browser WHEN Anmeldung im Browser und Werkzeugaufrufe laufen THEN liefert der Konnektor die Antwort des Events.
- [ ] Test 8 (`test_anmeldung.py`, A1): GIVEN abgelaufene Codes und Tokens und eine nie benutzte, über 24 Stunden alte Registrierung WHEN ein neuer Einmal-Code angelegt wird THEN sind sie gelöscht, gültige Einträge bleiben.
- [ ] Test 7 (`test_oberflaeche.py`, B): GIVEN die Person öffnet „Mit Claude verbinden“ WHEN sie Code erzeugt, trennen wählt und die Rückfrage bestätigt THEN ist die Karte weg und der nächste Aufruf mit dem Token gibt 401.

## Acceptance Criteria

Alle Beispiele nutzen erfundene Daten (Beispiel-Event, Person „Marta“).

- **AC-1:** Given Schema-Stufe 7 mit bestehenden Verbindungen / When die Datenbank auf Stufe 8 migriert / Then sind die Tabellen `oauth_client`, `anmeldecode`, `oauth_code`, `oauth_token` da, alle bestehenden Adressen antworten unverändert, und Tokens fallen beim Löschen ihrer Verbindung per CASCADE weg. Test: `tests/test_speicher.py::test_schema_8_laesst_bestand_unveraendert`.
- **AC-2:** Given ein Einmal-Code / When er eingelöst wird / Then gelingt es genau einmal innerhalb von 10 Minuten; ein zweiter, ein falscher und ein abgelaufener Code werden abgelehnt, und je Verbindung gibt es höchstens einen offenen Code. Test: `tests/test_anmeldung.py::test_einmal_code_gilt_einmal_und_kurz`.
- **AC-3:** Given zehn Fehleingaben innerhalb einer Minute / When danach ein richtiger Code eingegeben wird / Then wird auch er mit Wartehinweis abgelehnt, und nach Ablauf der Minute geht es wieder. Test: `tests/test_anmeldung.py::test_bremse_bei_fehleingaben`.
- **AC-4:** Given die Datenbank nach Anmeldungen / When ihr gesamter Inhalt durchsucht wird / Then steht kein Code, Access- oder Refresh-Token im Klartext darin, nur SHA-256. Test: `tests/test_anmeldung.py::test_nur_pruefsummen_gespeichert`.
- **AC-5:** Given eine Registrierung / When `POST /register` mit `https://claude.ai/api/mcp/auth_callback` oder `https://claude.com/api/mcp/auth_callback` aufgerufen wird / Then gelingt sie; mit jeder anderen Adresse (Loopback nur bei eingeschalteter Einstellung, auch Varianten mit anderem Pfad, Port oder Schema) antwortet 400 `invalid_redirect_uri`; die feste Beschreibung von claude.ai wird ohne Abruf aus dem Netz anerkannt. Test: `tests/test_dienst.py::test_register_nur_erlaubte_ruecksprunge`.
- **AC-6:** Given eine Autorisierungsanfrage / When `code_challenge_method` fehlt oder nicht S256 ist, der Rücksprung nicht exakt stimmt oder `code_verifier` falsch ist / Then wird sie abgelehnt; mit gültigen Angaben kommt Access (1 Stunde) und Refresh (90 Tage), sowohl ohne `resource` als auch mit `resource=<basis>/mcp`; ein anderer Wert von `resource` wird abgelehnt. Test: `tests/test_dienst.py::test_authorize_und_token_mit_pkce` und `tests/test_dienst.py::test_resource_parameter`.
- **AC-7:** Given ein ausgegebener Refresh / When er zweimal vorgelegt wird / Then ist beim zweiten Mal die ganze Familie widerrufen und ihr Access antwortet 401. Test: `tests/test_anmeldung.py::test_refresh_wiederverwendung_widerruft_familie`.
- **AC-8:** Given Schalter `PAULA_ANMELDUNG` aus / When `/register`, `/authorize`, `/token`, `/mcp`, beide `/.well-known/…` und die Pfade unter `…/claude` aufgerufen werden / Then antworten alle 404, und „Mit Claude verbinden“ zeigt nur die Adresse wie heute. Test: `tests/test_dienst.py::test_schalter_aus_neue_pfade_404` und `tests/test_oberflaeche.py::test_claude_dialog_ohne_anmeldung`.
- **AC-9:** Given Schalter an und ein Aufruf von `POST /mcp` / When der Bearer fehlt, ist unbekannt oder widerrufen / Then kommt 401 mit `WWW-Authenticate: Bearer resource_metadata=…`; ein gültiger Bearer erreicht alle Events der Verbindung wie die Adresse. Test: `tests/test_konnektor.py::test_bearer_zugang`.
- **AC-10:** Given bestehende Adress-Verbindungen / When die Anmeldung eingeführt und eingeschaltet wird / Then antwortet `POST /mcp/{schluessel}` weiter wie bisher, bis die Person trennt, und Kalender-Abos sowie Betreiber-Konnektor sind unverändert. Test: `tests/test_konnektor.py::test_adresse_laeuft_weiter`.
- **AC-11:** Given Tokens an einer Verbindung, die bei `event_aufnehmen` aufgenommen und dadurch leer wird / When `event_aufnehmen` läuft / Then enden ihre Tokens und Codes mit ihr wie ihre Adresse (401), reichen nie an die Events der aufnehmenden Verbindung, und die Tokens der aufnehmenden Verbindung bleiben gültig; bei `link_ersetzen` sind die Tokens der aufgelösten Verbindungen ebenso ungültig. Test: `tests/test_speicher.py::test_aufnehmen_und_ersetzen_beenden_tokens_der_aufgeloesten`.
- **AC-12:** Given ein Werkzeug in der Werkzeugliste einer Person oder des Betreibers (Deutsch und Englisch) / When die Liste erzeugt wird / Then trägt es `readOnlyHint` und `destructiveHint` als Wahrheitswert, lesende Werkzeuge mit `readOnlyHint=true`. Test: `tests/test_konnektor.py::test_jedes_werkzeug_sagt_ob_es_nur_liest`.
- **AC-13:** Given die geöffnete App und Schalter an / When die Person in „Mit Claude verbinden“ „Code erzeugen“ tippt / Then zeigt der Dialog zum Kopieren die feste Konnektor-Adresse `<basis>/mcp` für die Anmeldung und darunter wie heute die Adresse der Verbindung (sie bleibt nötig zum Aufnehmen weiterer Events und für bestehende Verbindungen), es steht ein 8-stelliger Code mit Ablaufzeit da, die Liste zeigt je Anmeldung Name, „verbunden seit“ und „zuletzt benutzt“ und den Eintrag „Über Adresse“. Test: `tests/test_oberflaeche.py::test_claude_code_und_liste`.
- **AC-14:** Given eine angemeldete Verbindung in der Liste / When die Person „Trennen“ tippt und die Rückfrage bestätigt (Bestätigung rot, Fokus auf „Abbrechen“, „Abbrechen“ ändert nichts) / Then antwortet der Access dieser Familie sofort mit 401, die Karte verschwindet auf derselben Seite, andere Familien bleiben gültig, und ein neuer Code verbindet neu. Test: `tests/test_oberflaeche.py::test_claude_trennen_fragt_vorher_nach_und_wirkt_sofort`.
- **AC-14a:** Given eine Familie, die zur Verbindung einer anderen Person gehört / When über die eigene Person `DELETE …/claude/{familie}` aufgerufen wird / Then antwortet 404, und die fremde Familie bleibt gültig. Test: `tests/test_dienst.py::test_fremde_verbindung_nicht_trennbar`.
- **AC-15:** Given die Karte „Über Adresse“ / When sie getrennt wird / Then antwortet die alte Adresse sofort 404, die App zeigt eine neue Adresse, das Kalender-Abo der Person liefert weiter dieselben Termine, und angemeldete Familien bleiben gültig. Test: `tests/test_dienst.py::test_adresse_trennen_laesst_kalender_und_anmeldungen`.
- **AC-16:** Given beide Textkataloge / When sie verglichen werden / Then haben sie dieselben Schlüssel, die Texte entsprechen den Tabellen oben, die Anmeldeseite hat kein Skript und keinen Text im Code, und die Änderungsnotiz steht in `tests/notizen_stand.json`. Test: `tests/test_auslieferung.py::test_texte_zur_claude_anmeldung_in_beiden_katalogen` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.
- **AC-17:** Given eine Wegwerf-Umgebung mit dem echten MCP-Programm, eigenem Dienst in der Testumgebung und dem Browser der Oberflächentests / When das Programm Entdeckung und DCR durchläuft, der Browser die Anmeldeseite öffnet, den Einmal-Code eingibt und absendet, und das Programm danach Token, Werkzeugliste, einen lesenden und einen schreibenden Aufruf macht / Then folgt der Browser der Weiterleitung an den Rücksprung (nicht von den Schutzregeln der Seite blockiert), beide Aufrufe gelingen am erfundenen Event, und ein anschließendes Trennen macht den nächsten Aufruf zu 401. Test: `tests/test_anmeldung.py::test_belegprogramm_mit_mcp_sdk`. Übersprungen gilt AC-17 als nicht belegt; er muss vor Teil B einmal wirklich gelaufen sein.
- **AC-18 (nachgelagert):** Given die ausgelieferte Version und ein eigens angelegtes, erfundenes Test-Event / When (a) das MCP-Programm samt Browser sich live mit einem Einmal-Code anmeldet (Loopback nur dafür an, danach wieder aus), lesend und schreibend aufruft und die Verbindung in der App getrennt wird, und (b) danach claude.ai selbst sich ebenso anmeldet, aufruft und getrennt wird / Then gelingen Anmeldung und Aufrufe, der nächste Aufruf bekommt jeweils 401, und das Test-Event wird danach entfernt; erst nach (b) wird `PAULA_ANMELDUNG` eingeschaltet. Gelingt (a) oder (b) nicht oder kann (b) nicht selbst durchgeführt werden, bleibt `PAULA_ANMELDUNG` aus, das Issue offen, und die Sitzung meldet es dem Leitstand.
- **AC-19:** Given die drei Teile A1, A2, B / When die Pull Requests geprüft werden / Then hat jeder höchstens 250 Zeilen App-Code, ist ohne die späteren Teile lauffähig, und keiner enthält „Closes #78“ (nur „Refs #78“); das Issue wird nach AC-18 von Hand geschlossen. Beleg: Zeilenzählung im jeweiligen Pull Request.
- **AC-20:** Given abgelaufene Einmal-Codes, Autorisierungs-Codes und Tokens sowie eine Registrierung, die seit über 24 Stunden nie zu einem Token geführt hat / When ein neuer Einmal-Code, eine Registrierung oder ein Token angelegt wird / Then sind diese Einträge gelöscht, gültige bleiben, und dafür läuft kein eigener Dienst. Test: `tests/test_anmeldung.py::test_aufraeumen_abgelaufener_eintraege`.

## Klarstellungen

- Teil B (Tech Lead, 28.12.2026): `GET …/adressen` trägt zusätzlich `anmeldung` (Wahrheitswert des Schalters); sonst unverändert. Die App fragt die Liste `…/claude` nur bei `anmeldung=true` ab, weil ein erwarteter 404 im Browser als Fehler erscheint. AC-8 bleibt: alle neuen Pfade antworten bei Schalter aus 404.
- Teil B: „zuletzt benutzt“ ist der Ausgabezeitpunkt des jüngsten gültigen Refresh der Familie (Ablauf minus 90 Tage), ohne neue Spalte.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** OAuth 2.1 mit Einmal-Code statt Konten folgt dem bewährten Vorbild und der Produktregel „Paula hat bewusst keine Konten“; keine neue Bibliothek im Repo. Echte Konten mit Sitzung würden diese Regel kippen und wären eine eigene Entscheidung. Die Festlegungen stehen in dieser Spec und im Kontext.

## Changelog

- 2026-12-28: Initial spec created
- 2026-12-28: Auflagen des Leitstands: kein Umhängen bei `event_aufnehmen`, Belegtest im echten Browser, AC-18 zweistufig, kein „Closes“, Rücksprung claude.ai und claude.com, `resource`, fremde Verbindung nicht trennbar, Aufräumen, Rückfragetext.
- 2026-12-28: Klarstellung des Leitstands zu AC-18: Schalter nur für die Dauer des Belegs an, zu ruhiger Zeit, danach sofort aus samt Loopback; ohne eigene Durchführung von (b) gar nicht erst einschalten.
- 2026-12-28: Klarstellungen zu Teil B (Feld `anmeldung` in `adressen`, Herkunft von „zuletzt benutzt“).
