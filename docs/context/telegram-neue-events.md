# Kontext: Telegram-Meldung bei neuem Event über /neu (Issue #42)

## Auftrag
PO will eine Nachricht, wenn jemand über die offene Seite `/neu` ein eigenes Event anlegt. Meldeweg Telegram
(ausdrückliche Ausnahme von „Telegram nur für Ausfälle“, PO 8.12.2026). Ziel und Zugang aus den Einstellungen der
Instanz; ohne Einstellung nichts senden. Ausfall des Meldewegs darf das Anlegen nie verhindern oder verzögern.
Umschalter „sofort“ / „Tageszusammenfassung“ als Einstellung. Ziel als Einstellung, damit später ein eigener
Kanal ohne Umbau geht.

## Betroffene Stellen
- `paula/dienst.py` `event_neu` (POST /api/neu): legt über `Planer.event_anlegen_offen` an, Bremsen zählen danach.
  Vorbild für „im Hintergrund, Fehler nur ins Log“: `link_schicken` + `_mail_senden` (asyncio-Task, festgehalten in
  `bremsen["unterwegs"]`). Vorbild für eine Schleife neben dem Dienst: `_erinnerungen` (cleanup_ctx).
- `paula/einstellungen.py`: Dataclass aus Umgebungsvariablen `PAULA_*`; Vorlage `betrieb/einstellungen.beispiel`.
- `paula/speicher.py`: Schema-Stufen in `SCHEMA` (PRAGMA user_version, nur anhängen) – nötig, falls die
  Tageszusammenfassung Wartende dauerhaft (über Neustarts) halten soll.
- `paula/texte_de.py` / `texte_en.py`: Textkatalog, alle sichtbaren Texte; `mail._datum` formatiert Daten je Sprache.
- `paula/sichern.py` `melden`: Vorbild für einen ausgehenden HTTPS-Aufruf mit urllib und Zeitlimit.
- `docs/betrieb.md`: Einstellungen, „Neue Version einspielen“.
- Tests: `tests/test_dienst.py` ab „Eigenes Event ohne Admin“ (Fixture für /api/neu), `tests/test_auslieferung.py`
  prüft Vorlagen und Doku.

## Vorhandener Telegram-Weg auf dem Server
Claude MQ (`api.py` `send_telegram`): Bot-API `sendMessage` mit `chat_id` (Gruppe) und `message_thread_id`
(Thema „MQ“). Paula bekommt eigene Einstellungen (Zugang, Ziel, optional Thema); zum Start dieselbe Gruppe.
Nicht über `send.sh`: Priorität `high` stößt Claude-Sitzungen an, `normal` liest Telegram nicht zuverlässig.

## Laufende Instanz
Ordner der Instanz auf dem Server (software, python, daten, Einstellungsdatei, sicherung). Einspielen nach docs/betrieb.md.

## Parallel
#47 (Service Worker, Seiten ohne Event) in eigener Sitzung; berührt `paula/web/` und Seiten-Routen. Abgestimmt per
Nachricht; Überschneidung höchstens in `dienst.py`.

## Risiken
- Zugangsschlüssel (Bot-Token) darf nie ins Repo, ins Log oder in Fehlermeldungen (die URL enthält ihn).
- Netzausfall/Zeitüberschreitung von Telegram: darf die Antwort auf /api/neu nicht verzögern.
- Persönliche Angaben (Name) gehen an Telegram; E-Mail-Adresse nie.

## Vorüberlegungen der Vorgängersitzung (für /20-analyse, nicht bindend)
- Einstellungen: `PAULA_TELEGRAM_TOKEN` (Zugang), `PAULA_TELEGRAM_ZIEL` (Chat/Gruppe), `PAULA_TELEGRAM_THEMA`
  (optional, Thema in der Gruppe), `PAULA_MELDEN` = `sofort` (Vorgabe) | `tag`. Ohne Zugang oder Ziel: nichts senden.
- Senden direkt an die Bot-API (aiohttp, Zeitlimit ~10 s) als Hintergrundaufgabe nach der Antwort von /api/neu,
  Fehler nur ins Log, ohne Token in der Meldung (die URL enthält ihn).
- Tageszusammenfassung: wartende Meldungen dauerhaft halten (neue Schema-Stufe, Tabelle nur angehängt), Schleife neben
  dem Dienst sendet einmal am Tag zu fester Uhrzeit und löscht erst nach Erfolg.
- Nachricht (Deutsch, Textkatalog, Englisch mit): Titel, Zeitraum, Name des Anlegers, Sprache; nie E-Mail-Adresse,
  nie den Link zum Event (er gibt vollen Zugang). Entwurf des Wortlauts dem PO als privates Artefakt zeigen.
- Für die Auslieferung: Zugang und Ziel des vorhandenen Bots (Claude MQ, Thema MQ) in die Einstellungsdatei der
  Instanz kopieren, ohne die Werte anzuzeigen.
- #47-Sitzung „issue-47-sw-cache-be“: ändert app_bauen und event_neu nicht; nur zwei Routen /web/… in dienst.py und
  Textschlüssel app.notiz.9.*; meldet sich vor dem Einspielen auf dem Server. Vor dem Ausliefern auf main rebasen.

## Analysis

### Art
Feature (neuer Meldeweg nach außen), Analyse aus Quellcode und strategischer Bewertung (Plan/Sonnet), 9.12.2026.

### Ansatz „sofort“
- In `event_neu` nach dem Gelingen (nach `zaehlen`) eine asyncio-Task starten, festgehalten in `bremsen["unterwegs"]`
  wie bei `link_schicken`. Antwort 201 geht sofort raus; die Task läuft unabhängig.
- Senden mit aiohttp (schon Abhängigkeit, kein Pool-Thread), Zeitlimit ca. 10 s, POST an Bot-API `sendMessage`
  mit `chat_id`, optional `message_thread_id`, Klartext ohne `parse_mode` (kein Escaping-Risiko).
- Fehler nur ins Log, und zwar nur Fehlerart/HTTP-Status, nie `str(e)`, `exception()` oder die URL (enthält das Token).
- Neues Modul `paula/melden.py` (Nachricht bauen, senden); Texte im Katalog, Sprache = Vorgabesprache der Instanz.
- Einstellungen: `PAULA_TELEGRAM_TOKEN`, `PAULA_TELEGRAM_ZIEL` (chat_id), `PAULA_TELEGRAM_THEMA` (optional),
  `PAULA_MELDEN` = `sofort` | `tag` (Vorgabe `sofort`). Ohne Token oder Ziel: nichts senden.
- Inhalt (Spec, Entwurf an PO): Titel, Name des Anlegers, Zeitraum, Sprache des Events. Nie E-Mail, nie Event-Link
  (der Link gibt vollen Zugang).

### Ansatz „Tageszusammenfassung“
- Keine Warteschlange: Abfrage auf `events` (`erstellt` > Merker, angelegt über /neu).
- Merker über Neustarts: neue Schema-Stufe mit Tabelle `meldestand(id=1, bis TEXT)`, gesetzt erst nach erfolgreichem
  Senden. Alternative ohne Persistenz verliert bei Neustart Meldungen oder sendet doppelt; Spalte `events.gemeldet`
  wäre ein größerer Eingriff in alte Daten.
- Schleife nach Muster `_erinnerungen` (cleanup_ctx), nur im Modus `tag`, Uhrzeit als Einstellung.

### Varianten (Schätzung App-Code)
| Variante | App-Dateien | Zeilen |
|---|---|---|
| A: nur sofort | 4 (melden.py neu, dienst.py, einstellungen.py, texte_de/en) | 70–90 |
| B: nur Zusammenfassung | 5 (A + speicher.py) | 120–150 |
| C: beides | 5–6 | 180–230 |
Dazu Vorlage `betrieb/einstellungen.beispiel`, `docs/betrieb.md`, Tests (Fake-Telegram-Server, nie echte Aufrufe).

### Empfehlung
Aufteilen: #42 liefert „sofort“ mit Ziel als Einstellung (Variante A). Die Tageszusammenfassung samt Umschalter
und Schema-Stufe wird ein eigenes Issue und erst gebaut, wenn es zu viel wird (deckt sich mit der PO-Ergänzung vom
8.12.2026). Vorteil: die nicht zurücknehmbare Schema-Änderung bleibt draußen, Grenze je Änderung klar eingehalten.
Alternative: C in einem Zug (an der Grenze von 5 Dateien/250 Zeilen); kippt, wenn der PO den Umschalter sofort
nutzbar haben will. PO-Bestätigung nötig, weil das Issue den Umschalter nennt.

### Risiken
- Token in Logs/Fehlertexten → nur Fehlerart loggen, Test prüft Log auf Token.
- Menge: Bremse `neu_gesamt` begrenzt auf 30 neue Events/Tag, gemeldet wird nur Gelungenes.
- Name geht an Telegram (Drittanbieter); E-Mail nie.
- Parallelsitzung #47 berührt `dienst.py` (Routen); vor dem Ausliefern auf neuesten Stand bringen.

### Entscheidung PO (9.12.2026)
„Erst nur sofort“: #42 = Variante A ohne `PAULA_MELDEN`; Tageszusammenfassung samt Umschalter und Schema-Stufe → #50, erst bei Bedarf.
