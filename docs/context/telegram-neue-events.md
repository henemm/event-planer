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
