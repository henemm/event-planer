# Paula plant: Umsetzung

Gedächtnis zwischen den Sitzungen. Je Arbeitspaket eine frische Sitzung; sie liest `CLAUDE.md`, diese Datei und nur die beim Paket genannten Dokumente. Am Ende eines Pakets: Stand hier nachtragen, committen, pushen, nächste Sitzung starten, Vorgängersitzung archivieren.

## Stand

| Nr. | Paket | Stand |
|---|---|---|
| 1 | Grundgerüst, Datenmodell, Schnittstelle des Dienstes | fertig (5.12.2026) |
| 2 | Web-App: Board (Zeitraum und Tag), Karte, Eintrag lesen und bearbeiten, Schnelleingabe, Filter, „Wer bist du?“ | fertig (5.12.2026) |
| 3 | Web-App: Einstellungen (Name, Sprache, Adressen kopieren), Verwaltung von Personen, Arten, Zusatzfeldern; Englisch; Ziehen | offen |
| 4 | Konnektor (MCP) mit vollem Umfang, eigene Verbindungsadresse je Person | offen |
| 5 | Kalender-Abo (iCalendar) je Person, alles oder nur meins | offen |
| 6 | Ohne Netz (Service Worker, Haken nachtragen), installierbar (PWA), Erinnerungen per Web-Push | offen |
| 7 | Auslieferung: Betreiber-Seite für neue Events, Einrichtung auf dem Server (mit Hilfe des Product Owners) | offen |

Nach Paket 2 hat der Product Owner die laufende Web-App mit erfundenen Beispieldaten als Bildschirmfotos gesehen (Handy, Tablet, Desktop, hell und dunkel).

## Architektur (entschieden)

- **Python 3.12+, aiohttp, SQLite** (Standardbibliothek `sqlite3`), wie Frieda auf demselben Server betreibbar. Ein Prozess, eine Datei als Datenbank.
- **Eine Stelle für alle Handlungen:** `paula/speicher.py`, Klasse `Planer`. Web-Schnittstelle und Konnektor rufen dieselben Methoden auf; neue Fähigkeiten kommen zuerst dort hinein, dann in beide Türen.
- **Regeln ohne Datenhaltung** in `paula/regeln.py` (Prüfen, Reihenfolge im Tag, Schnelleingabe). Fachliche Fehler sind `Fehler(code)`; der Text dazu steht im Textkatalog unter `fehler.<code>`.
- **Textkatalog** `paula/texte_de.py` und `paula/texte_en.py` mit denselben Schlüsseln (ein Test prüft das). Kein sichtbarer Text im Code, auch nicht in der Web-App: Sie bekommt ihre Texte aus dem Katalog.
- **Zugang, bewusst einfach:** Der Link eines Events enthält dessen Schlüssel (`/api/e/<schlüssel>`); wer handelt, sagt der Kopf `X-Paula-Person` (Nummer der Person). Je Person gibt es zwei weitere geheime Schlüssel: Verbindung (Konnektor, `/mcp/<schlüssel>`) und Kalender (`/kalender/<schlüssel>/alles.ics` bzw. `meins.ics`). Events anlegen, ändern, löschen darf nur der Betreiber (`Authorization: Bearer <PAULA_BETREIBER_SCHLUESSEL>`).
- **Stand-Zähler je Event:** Jede Änderung zählt `stand` eins weiter und meldet ihn zurück. `GET /api/e/<schlüssel>?seit=<stand>` antwortet 304, wenn nichts neu ist; damit hält sich die Web-App aktuell und trägt ohne Netz gesammelte Haken nach (Änderungen sind Teil-Änderungen wie `{"erledigt": true}` und dürfen wiederholt werden).
- **Schema-Stufen:** `SCHEMA` in `speicher.py` ist eine Liste; neue Tabellen oder Spalten als neue Stufe anhängen, nie eine alte ändern (`PRAGMA user_version`).
- **Nichts Instanzspezifisches im Repo:** Einstellungen kommen aus der Umgebung (`paula/einstellungen.py`): `PAULA_DATEN`, `PAULA_HOST`, `PAULA_PORT`, `PAULA_ADRESSE`, `PAULA_BETREIBER_SCHLUESSEL`.
- **Zweige:** `main` ist der Stand; jedes Paket arbeitet auf einem eigenen Zweig und kommt per Pull Request nach `main`, wenn die Tests grün sind. Auf GitHub ist als Standardzweig noch der erste Arbeitszweig der Designphase eingetragen (lässt sich aus einer Sitzung nicht umstellen); neue Sitzungen deshalb ausdrücklich von `main` starten.

## Web-App (Paket 2)

- **Ohne Bauschritt:** `paula/web/` enthält `index.html` (Gerüst ohne sichtbaren Text), `app.css`, `app.js` (ein Modul, kein Framework), `symbol.svg` und `schriften/` (Bricolage Grotesque und Figtree als WOFF2, je mit Lizenztext). Der Dienst liefert die Seite unter `/e/<schlüssel>` und die Dateien unter `/app/…` aus (`dienst.py`: `app_seite`, `app_datei`; nur bekannte Dateiarten, Browser prüft per ETag gegen). Die Seite trägt eine strenge Content-Security-Policy (nur eigene Quellen) und `Referrer-Policy: no-referrer`, weil der Link geheim ist; deshalb im HTML, das `app.js` erzeugt, keine `style="…"`-Angaben verwenden.
- **Texte:** Die App holt `GET /api/texte/<sprache>` (alle Schlüssel `app.…` und `tageszeit.…`, mit `{Platzhaltern}`) und setzt sie mit `t('…')` ein. Sprache ist die der gewählten Person, davor die des Events. Datum, Wochentag und Zahlen formt der Browser (`Intl`), die Muster dazu stehen im Katalog (`app.datum.…`). Ein Test prüft, dass jeder Schlüssel aus `app.js` im Katalog steht und die App nichts von fremden Servern lädt.
- **Zustand:** Der Plan kommt vollständig vom Dienst (`GET /api/e/<s>`), nach jeder eigenen Änderung und alle 4 Sekunden per `?seit=<stand>`; nur bei Neuem wird neu gezeichnet. Angefangene Schnelleingaben überstehen das; eine offene Leseansicht zieht nach, ein offenes Formular bleibt unberührt. Abhaken zeigt die App sofort und lässt es vom Dienst bestätigen.
- **Gerät merkt sich** je Event in `localStorage` (`paula.<schlüssel>`): Person und die drei Filter. „Heute“ ist das Datum des Geräts.
- **Abweichungen vom Entwurf, als Tech Lead entschieden:** (1) Der Personen-Kreis öffnet bis Paket 3 direkt „Wer bist du?“ zum Wechseln; die Einstellungen kommen dort dazwischen. (2) „Löschen“ fragt mit einem zweiten Tipp nach („Wirklich löschen?“), weil der Plan allen gehört. (3) Unterpunkte lassen sich im Formular mit „×“ entfernen (der Entwurf kannte nur Hinzufügen). (4) Zusatzfelder kommen aus dem Event; in der Tag-Ansicht stehen alle als „Bezeichnung Wert“ auf der Karte. (5) Ziehen von Karten folgt in Paket 3; verschoben wird bis dahin über „Verschieben auf“ und das Formular.
- **Beispieldaten:** `tests/beispiel.py` legt das erfundene Event des Entwurfs an (für Tests und zum Vorzeigen).

## Datenmodell (kurz)

Event (Titel, erster und letzter Tag, Sprache, Art der Schnelleingabe) → Personen, Arten (Bezeichnung, Emoji, im Kalender), Zusatzfelder (Bezeichnung, auf der Karte), Einträge. Ein Eintrag: Titel, Tag oder „Möglichst bald“ (`tag: null`), Zeit (`{"art":"uhrzeit","beginn":"14:00","dauer":90}` oder `{"art":"tageszeit","wert":"frueh|vormittag|nachmittag|abend|irgendwann"}`), Frist (nur ohne Tag), Zuständige (Nummern) und `alle`, Art, eigenes Emoji, erledigt, Ort, Notiz, Unterpunkte, Zusatzwerte (`zusatz: {"<Feldnummer>": "Wert"}`). Der Dienst liefert Einträge fertig geordnet und mit `gruppe` (Abschnitt des Tages).

Regeln, die der Dienst selbst durchsetzt: Ein Eintrag an einem Tag hat keine Frist und ohne Angabe die Zeit „irgendwann“; ein Eintrag in „Möglichst bald“ hat keine Zeit. Beim Verschieben fällt das jeweils andere von selbst weg.

## Schnittstelle

Alles JSON. Fehler: `{"fehler": "<code>", "meldung": "<Text in der Sprache der Person>"}` mit 400, 403 oder 404. Jede Änderung antwortet mit `stand` und dem geänderten Ding.

| Aufruf | Zweck |
|---|---|
| `GET /api/gesundheit` | lebt der Dienst |
| `GET /e/<s>`, `GET /app/<datei>` | Web-App eines Events und ihre Dateien |
| `GET /api/texte/<sprache>` | Texte der Web-App (`de`, `en`; Unbekanntes fällt auf Deutsch zurück) |
| `GET, POST /api/betreiber/events`, `PATCH, DELETE /api/betreiber/events/<nr>` | Events verwalten (nur Betreiber) |
| `GET /api/e/<s>` | ganzer Plan: `event` (mit `tage`), `stand`, `personen`, `arten`, `felder`, `eintraege` |
| `POST /api/e/<s>/personen`, `PATCH, DELETE …/personen/<nr>` | Personen; ändern auch `sprache`, `erinnerung_eintrag`, `erinnerung_frist` |
| `GET /api/e/<s>/personen/<nr>/adressen` | Adressen für Konnektor und Kalender |
| `POST /api/e/<s>/arten`, `PATCH, DELETE …/arten/<nr>` | Arten |
| `POST /api/e/<s>/felder`, `PATCH, DELETE …/felder/<nr>` | Zusatzfelder |
| `POST /api/e/<s>/eintraege`, `PATCH, DELETE …/eintraege/<nr>` | Einträge; `PATCH` ändert nur die genannten Felder (Abhaken, Verschieben) |
| `POST /api/e/<s>/eintraege/schnell` | Schnelleingabe `{"tag": …, "text": "15:00 Kaffee"}` |
| `PATCH /api/e/<s>/eintraege/<nr>/unterpunkte/<nr>` | Unterpunkt abhaken |

## Bauen und testen

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium   # einmalig: Browser für die Tests der Oberfläche
.venv/bin/python -m pytest -q          # alle Tests
PAULA_BETREIBER_SCHLUESSEL=probe .venv/bin/python -m paula   # Dienst lokal auf Port 8717
```

Die Oberfläche prüft `tests/test_oberflaeche.py` im echten Browser (Playwright, Chromium) in Handy-, Tablet- und Desktop-Breite. In einer Claude-Sitzung ist der Browser schon da: statt `playwright install` die Tests mit `PAULA_CHROMIUM=/opt/pw-browsers/chromium` starten. Ohne installiertes Playwright werden diese Tests übersprungen.

Neue Bibliothek: in `requirements.in` eintragen, in frischer Umgebung installieren, `pip freeze` nach `requirements.txt`. Tests nutzen nur erfundene Daten (`tests/conftest.py`).

## Hinweise für die nächsten Pakete

- **Web-App (3):** Einstellungen-Dialog hinter dem Personen-Kreis (Menü wie im Entwurf: Namen wechseln, Kalender abonnieren, Mit Claude verbinden, Erinnerungen, Sprache; Adressen über `…/personen/<nr>/adressen`), Verwaltung von Personen, Arten und Zusatzfeldern, Ziehen von Karten auf eine andere Spalte (CSS `.col.over` ist schon da), englische Texte durchsehen. Dialoge baut `app.js` mit `oeffnen(titel, html)`; neue Texte als `app.…` in beide Kataloge. Was der Product Owner sieht, vorher als Entwurf zeigen, soweit es über den freigegebenen Entwurf hinausgeht (die Verwaltungs-Dialoge).
- **Konnektor (4):** Werkzeuge bilden die Methoden von `Planer` ab; `person_zu_verbindung` sagt, wer spricht.
- **Kalender (5):** `person_zu_kalender`; Regeln stehen in `docs/produkt.md`, Abschnitt Kalender. Feste Kennung je Eintrag, damit Änderungen ersetzen statt verdoppeln.
- **Erinnerungen (6):** Abos der Geräte als neue Schema-Stufe; die Schalter je Person gibt es schon.
