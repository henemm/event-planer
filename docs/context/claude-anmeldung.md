# Kontext: Claude verbinden mit Anmeldung und Trennen (#78, PWA-19)

## Auftrag

Claude verbindet sich mit Paula über eine Anmeldung statt über eine geheime Adresse; jede Verbindung lässt sich in der
App trennen. Auflagen des Leitstands am Ticket (28.12.2026): bestehende Verbindungen bleiben bis zum Trennen, keine
Konten oder Passwörter (Anmeldung über einen kurz gültigen Einmal-Code aus „Mit Claude verbinden“), Trennen auf
derselben Seite mit Rückfrage, Kalender-Abos und Betreiber-Konnektor unverändert, jedes Werkzeug sagt, ob es nur liest,
Beleg mit echtem MCP-Programm samt Browser-Anmeldung, Auslieferung in Teilen über 250 Zeilen App-Code.

## Heute

- `paula/dienst.py`: `POST /mcp/{schluessel}` → `konnektor.zugang()`; der Schlüssel ist der Betreiber-Schlüssel oder
  der einer Verbindung. `GET /api/e/<s>/personen/<id>/adressen` liefert `konnektor=<basis>/mcp/<verbindungsschlüssel>`
  und die Kalender-Adressen.
- `paula/speicher.py`: Tabelle `verbindungen(id, schluessel, kalender)`; Personen hängen über `verbindung_id` daran
  (eine Verbindung für alle eigenen Events). `event_aufnehmen` verschmilzt Verbindungen, `link_ersetzen` löst sie auf,
  `_aufraeumen` löscht leere. Schema-Stufen 1–7 in `SCHEMA`.
- `paula/konnektor.py`: `Zugang` mit `stamm=(event, person)`; Werkzeuge tragen schon `readOnlyHint`/`destructiveHint`
  (PWA-19 Teil „sagt, ob es nur liest“ ist erfüllt, Test fehlt ggf.).
- `paula/web/app.js#claude`: Dialog „Mit Claude verbinden“ mit Adresse zum Kopieren und Hinweis zum Aufnehmen.
  Rückfrage-Muster: `ersetzenFragen` (Dialog `#frage`, Fokus auf „Abbrechen“).
- Keine Konten, keine Sitzungen: Zugang zur App ist der Link des Events.

## Vorbilder

- `buha:src/belege/oauth.py#Oauth`: DCR nur mit claude.ai-Rücksprung, CIMD, PKCE S256, Code 5 min einmalig, Access 1 h,
  Refresh 90 Tage mit Rotation und Widerruf der Familie, nur SHA-256 gespeichert, `verbindungen()`/`trennen()`.
- `buha:src/belege/dienst.py`: `/register`, `/token` (Formular, ASCII), `GET/POST /authorize` (Seite ohne Skript),
  `/.well-known/oauth-protected-resource/mcp`, `/.well-known/oauth-authorization-server`, 401 mit
  `WWW-Authenticate: Bearer resource_metadata=…`.
- `unified-inbox-app:inbox/oberflaeche/app.js#verbinden/#zugang`: Anleitung mit Adresse und „Kopieren“, je Zugang eine
  Karte mit „Widerrufen“ samt Rückfrage; Einmal-Code für ein neues Gerät (`/api/anmeldung/code`).

## Unterschiede zu buha

Paula hat keine Sitzung; wer sich anmeldet, beweist es mit einem Einmal-Code aus der geöffneten App. Der Code gehört zu
einer Verbindung; Tokens gehören zu dieser Verbindung und reichen so an alle Events der Person.

## Risiken

- Sicherheit: Raten des Codes (Bremse, kurze Gültigkeit, einmalig), Rücksprung-Adressen (nur claude.ai und Loopback).
- Bestand: alte Adressen müssen weiterlaufen; `event_aufnehmen` und `link_ersetzen` müssen Tokens mitnehmen bzw. lösen.
- Testumgebung: Python-`mcp` ist nicht installiert (keine neue Abhängigkeit im Repo); der Beleg mit echtem
  MCP-Programm läuft aus einer Wegwerf-Umgebung.

## Analysis

### Art und Ansatz

Feature mit Sicherheitsbezug. OAuth 2.1 nach Vorbild buha (`oauth.py`, in Betrieb), angepasst an Paula ohne Konten:
`/authorize` ist eine Seite ohne Skript, die statt einer Sitzung den Einmal-Code aus „Mit Claude verbinden“ abfragt.
Der Code gehört zu einer Verbindung; Codes und Tokens hängen an `verbindung_id` (gleiche Reichweite wie heute die
Adresse: alle eigenen Events der Person).

### Entscheidungen (Tech Lead)

- **Datenmodell, Schema-Stufe 8 (nur angehängt):** `oauth_client` (DCR), `oauth_code` und `oauth_token` wie buha, aber
  mit `verbindung_id REFERENCES verbindungen(id) ON DELETE CASCADE` (`PRAGMA foreign_keys = ON` ist gesetzt,
  `speicher.py:161`); `anmeldecode(hash, verbindung_id, ablauf)`. Nur SHA-256 gespeichert.
- **Einmal-Code:** 8 Zeichen aus einem Alphabet ohne verwechselbare Zeichen (≈ 40 Bit), 10 Minuten, einmalig; je
  Verbindung höchstens ein offener Code (ein neuer ersetzt den alten). Bremse im Prozess: höchstens 10 Fehleingaben je
  Minute insgesamt, danach Ablehnung mit Wartehinweis.
- **Clients:** DCR nur mit dem Rücksprung von claude.ai; CIMD wie buha nur für die feste Adresse von claude.ai (kein
  freier Abruf, also keine SSRF-Fläche). Loopback-Rücksprung (für den Beleg mit dem MCP-SDK) nur, wenn die Einstellung
  ihn erlaubt; im Betrieb aus.
- **Ressource:** neue feste `POST /mcp` mit Bearer neben dem unveränderten `POST /mcp/{schluessel}`; 401 mit
  `WWW-Authenticate: Bearer resource_metadata=…`; `/.well-known/oauth-protected-resource/mcp`,
  `/.well-known/oauth-authorization-server`, `/register`, `/token`, `GET/POST /authorize`. Kein Token-Cache: jeder
  Aufruf prüft in SQLite, damit Trennen sofort wirkt.
- **Schalter:** `PAULA_ANMELDUNG` (Vorgabe aus). Aus: alle neuen Pfade 404, App zeigt wie heute nur die Adresse.
  Eingeschaltet erst nach gelungenem Live-Beleg.
- **Bestand:** `event_aufnehmen` hängt nichts um: Codes/Tokens der aufgenommenen Verbindung enden mit ihr per CASCADE wie ihre Adresse (Leitstand 28.12.2026);
  `link_ersetzen` löst Verbindungen auf, ihre Tokens fallen per CASCADE weg (Absicht: alles neu). `event_aufnehmen`
  bleibt mit der Adresse; Aufnehmen per Einmal-Code ist nicht verlangt und wird nicht gebaut.
- **Trennen:** je angemeldeter Token-Familie ein Eintrag (seit, zuletzt benutzt); dazu ein Eintrag „über Adresse“.
  Trennen einer Familie widerruft sie; Trennen der Adresse ersetzt den Verbindungsschlüssel (alte Adresse sofort 404,
  Kalender-Abos unberührt). Rückfrage nach dem Muster `ersetzenFragen`.
- **Werkzeuge:** `readOnlyHint`/`destructiveHint` sind da; es fehlt ein Test, der für jedes Werkzeug die Angabe
  verlangt.

### Schnitt (drei Auslieferungen, „Closes“ nur in der letzten)

| Teil | Inhalt | App-Code (Schätzung) | Dateien |
|---|---|---|---|
| A1 | Schema 8, `paula/anmeldung.py` (Clients, Codes, Tokens, Einmal-Code, Bremse), Umhängen/CASCADE in `speicher.py`, Einstellung | ≈ 200 | anmeldung.py (neu), speicher.py, einstellungen.py |
| A2 | Endpunkte, Bearer-Zugang in `konnektor.py`, Authorize-Seite (Texte DE/EN), Beleg mit echtem MCP-SDK in Tests (Wegwerf-Umgebung) | ≈ 190 | dienst.py, konnektor.py, texte_de.py, texte_en.py |
| B | Code erzeugen, Liste der Verbindungen, Trennen mit Rückfrage, Hinweistexte; Live-Beleg an erfundenem Test-Event, dann einschalten | ≈ 150 | dienst.py, app.js, texte_de.py, texte_en.py (+ app.css) |

Verworfen: alles in einem (≈ 540 Zeilen, verletzt die Auflage); zwei Teile Dienst/App (Teil A mit 6 Dateien).
Alternative, die eine frühere Entscheidung kippen würde: echte Konten mit Sitzung statt Einmal-Code (würde
„Paula hat bewusst keine Konten“ aus `docs/produkt.md` kippen).

### Risiken

- Sicherheit: Raten des Codes (40 Bit, 10 Minuten, Bremse), exakter Rücksprung-Vergleich, PKCE S256 Pflicht,
  Code einmalig (atomar), Refresh-Wiederverwendung widerruft die Familie.
- Wer den Event-Link hat, kann einen Code erzeugen; das entspricht heute der sichtbaren Adresse, keine neue Fläche.
- Beleg: Protokollweg mit dem MCP-SDK (Browser-Schritt per HTTP-Formular) in Tests; die echte Browser-Anmeldung über
  claude.ai erst live. Beides getrennt ausweisen.
