# Paula plant: Umsetzung

Gedächtnis zwischen den Sitzungen. Je Arbeitspaket eine frische Sitzung; sie liest `CLAUDE.md`, diese Datei und nur die beim Paket genannten Dokumente. Am Ende eines Pakets: Stand hier nachtragen, committen, pushen, nächste Sitzung starten, Vorgängersitzung archivieren.

## Stand

| Nr. | Paket | Stand |
|---|---|---|
| 1 | Grundgerüst, Datenmodell, Schnittstelle des Dienstes | fertig (5.12.2026) |
| 2 | Web-App: Board (Zeitraum und Tag), Karte, Eintrag lesen und bearbeiten, Schnelleingabe, Filter, „Wer bist du?“ | fertig (5.12.2026) |
| 3 | Web-App: Einstellungen (Name, Sprache, Adressen kopieren, Erinnerungs-Schalter), Verwaltung von Personen, Arten, Zusatzfeldern; Englisch; Ziehen | fertig (5.12.2026) |
| 4 | Konnektor (MCP) mit vollem Umfang, eigene Verbindungsadresse je Person, Betreiber-Konnektor für Events | fertig (5.12.2026) |
| 4b | Events für alle: Wer dabei ist, legt eigene Events an (Web-App und Konnektor); Titel, Zeitraum, Löschen nur durch Anleger und Betreiber; eine Verbindung zu Claude für alle eigenen Events; freiwillige E-Mail-Adresse des Anlegers | fertig (5.12.2026) |
| 5 | Kalender-Abo (iCalendar) je Person, alles oder nur meins; je Event und für alle eigenen Events | fertig (5.12.2026) |
| 6 | Ohne Netz (Service Worker, Haken nachtragen), installierbar (PWA), Erinnerungen per Web-Push | offen |
| 7 | Auslieferung: Betreiber-Seite für neue Events, Einrichtung auf dem Server (mit Hilfe des Product Owners) | offen |

Nach Paket 2 hat der Product Owner die laufende Web-App mit erfundenen Beispieldaten als Bildschirmfotos gesehen (Handy, Tablet, Desktop, hell und dunkel). In Paket 3 hat er die Verwaltungs-Dialoge vorab als Entwurf gesehen und freigegeben („So bauen“), danach die fertigen Dialoge als Bildschirmfotos. In Paket 4 hat er die Liste der Werkzeuge mit ihren deutschen Beschreibungen und Beispiel-Gespräche als Entwurf gesehen. In Paket 4b hat er die neuen Seiten der Einstellungen und drei Beispiel-Gespräche mit mehreren Events als Entwurf gesehen und freigegeben („So bauen“), dazu entschieden: E-Mail-Adresse beim Anlegen freiwillig. In Paket 5 hat er als Entwurf gesehen, wie Einträge in einer Kalender-App aussehen (Titel, Notiz, neuer Hinweistext), und freigegeben („So bauen“), dazu entschieden: zusätzlich ein Abo für alle eigenen Events.

## Architektur (entschieden)

- **Python 3.12+, aiohttp, SQLite** (Standardbibliothek `sqlite3`), wie Frieda auf demselben Server betreibbar. Ein Prozess, eine Datei als Datenbank.
- **Eine Stelle für alle Handlungen:** `paula/speicher.py`, Klasse `Planer`. Web-Schnittstelle und Konnektor rufen dieselben Methoden auf; neue Fähigkeiten kommen zuerst dort hinein, dann in beide Türen.
- **Regeln ohne Datenhaltung** in `paula/regeln.py` (Prüfen, Reihenfolge im Tag, Schnelleingabe). Fachliche Fehler sind `Fehler(code)`; der Text dazu steht im Textkatalog unter `fehler.<code>`.
- **Textkatalog** `paula/texte_de.py` und `paula/texte_en.py` mit denselben Schlüsseln (ein Test prüft das). Kein sichtbarer Text im Code, auch nicht in der Web-App: Sie bekommt ihre Texte aus dem Katalog.
- **Zugang, bewusst einfach:** Der Link eines Events enthält dessen Schlüssel (`/api/e/<schlüssel>`); wer handelt, sagt der Kopf `X-Paula-Person` (Nummer der Person). Dazu zwei weitere geheime Schlüssel: Verbindung (Konnektor, `/mcp/<schlüssel>`; seit 4b gehört der Schlüssel der Verbindung, an der die Einträge einer Person in mehreren Events hängen; dieselbe Adresse mit dem Betreiber-Schlüssel ist der Betreiber-Konnektor) und Kalender (`/kalender/<schlüssel>/alles.ics` bzw. `meins.ics`; ein Schlüssel je Person und Event, seit Paket 5 dazu einer je Verbindung für alle eigenen Events). Der Betreiber darf bei Events alles (`Authorization: Bearer <PAULA_BETREIBER_SCHLUESSEL>`); wer bei einem Event dabei ist, legt eigene an, und Titel, Zeitraum, Löschen stehen dem Anleger zu (siehe „Events für alle“).
- **Stand-Zähler je Event:** Jede Änderung zählt `stand` eins weiter und meldet ihn zurück. `GET /api/e/<schlüssel>?seit=<stand>` antwortet 304, wenn nichts neu ist; damit hält sich die Web-App aktuell und trägt ohne Netz gesammelte Haken nach (Änderungen sind Teil-Änderungen wie `{"erledigt": true}` und dürfen wiederholt werden).
- **Schema-Stufen:** `SCHEMA` in `speicher.py` ist eine Liste; neue Tabellen oder Spalten als neue Stufe anhängen, nie eine alte ändern (`PRAGMA user_version`).
- **Nichts Instanzspezifisches im Repo:** Einstellungen kommen aus der Umgebung (`paula/einstellungen.py`): `PAULA_DATEN`, `PAULA_HOST`, `PAULA_PORT`, `PAULA_ADRESSE`, `PAULA_BETREIBER_SCHLUESSEL`.
- **Zweige:** `main` ist der Stand; jedes Paket arbeitet auf einem eigenen Zweig und kommt per Pull Request nach `main`, wenn die Tests grün sind. Auf GitHub ist als Standardzweig noch der erste Arbeitszweig der Designphase eingetragen (lässt sich aus einer Sitzung nicht umstellen); neue Sitzungen deshalb ausdrücklich von `main` starten.

## Web-App (Paket 2)

- **Ohne Bauschritt:** `paula/web/` enthält `index.html` (Gerüst ohne sichtbaren Text), `app.css`, `app.js` (ein Modul, kein Framework), `symbol.svg` und `schriften/` (Bricolage Grotesque und Figtree als WOFF2, je mit Lizenztext). Der Dienst liefert die Seite unter `/e/<schlüssel>` und die Dateien unter `/app/…` aus (`dienst.py`: `app_seite`, `app_datei`; nur bekannte Dateiarten, Browser prüft per ETag gegen). Die Seite trägt eine strenge Content-Security-Policy (nur eigene Quellen) und `Referrer-Policy: no-referrer`, weil der Link geheim ist; deshalb im HTML, das `app.js` erzeugt, keine `style="…"`-Angaben verwenden.
- **Texte:** Die App holt `GET /api/texte/<sprache>` (alle Schlüssel `app.…` und `tageszeit.…`, mit `{Platzhaltern}`) und setzt sie mit `t('…')` ein. Sprache ist die der gewählten Person, davor die des Events. Datum, Wochentag und Zahlen formt der Browser (`Intl`), die Muster dazu stehen im Katalog (`app.datum.…`). Ein Test prüft, dass jeder Schlüssel aus `app.js` im Katalog steht und die App nichts von fremden Servern lädt.
- **Zustand:** Der Plan kommt vollständig vom Dienst (`GET /api/e/<s>`), nach jeder eigenen Änderung und alle 4 Sekunden per `?seit=<stand>`; nur bei Neuem wird neu gezeichnet. Angefangene Schnelleingaben überstehen das; eine offene Leseansicht zieht nach, ein offenes Formular bleibt unberührt. Abhaken zeigt die App sofort und lässt es vom Dienst bestätigen.
- **Gerät merkt sich** je Event in `localStorage` (`paula.<schlüssel>`): Person und die drei Filter. „Heute“ ist das Datum des Geräts.
- **Abweichungen vom Entwurf, als Tech Lead entschieden:** (1) entfallen seit Paket 3 (der Personen-Kreis öffnet die Einstellungen). (2) „Löschen“ fragt mit einem zweiten Tipp nach („Wirklich löschen?“), weil der Plan allen gehört. (3) Unterpunkte lassen sich im Formular mit „×“ entfernen (der Entwurf kannte nur Hinzufügen). (4) Zusatzfelder kommen aus dem Event; in der Tag-Ansicht stehen alle als „Bezeichnung Wert“ auf der Karte. (5) entfallen seit Paket 3 (Ziehen ist da).
- **Beispieldaten:** `tests/beispiel.py` legt das erfundene Event des Entwurfs an (für Tests und zum Vorzeigen).

## Web-App (Paket 3)

- **Einstellungen** hinter dem Personen-Kreis (`einstellungen()` in `app.js`): Menü mit Namen wechseln, Kalender abonnieren (Alles | Nur meins), Mit Claude verbinden, Erinnerungen, Sprache; darunter „Dieses Event“ mit Personen, Arten, Zusatzfelder. Jede Unterseite ist eine Funktion in `SEITEN` und hat „Zurück“. Die Adressen kommen von `…/personen/<nr>/adressen` und werden je Person einmal geholt; „Adresse kopieren“ nutzt die Zwischenablage des Browsers. Die Adressen zeigen schon auf `/mcp/…` und `/kalender/…`; dahinter antworten seit Paket 4 der Konnektor und seit Paket 5 das Kalender-Abo. Die Erinnerungs-Schalter speichern nur (`erinnerung_eintrag`, `erinnerung_frist`); verschickt wird ab Paket 6.
- **Verwaltung** (vom Product Owner als Entwurf freigegeben): Jede Änderung gilt sofort, ohne Speichern-Knopf; Text ändert sich beim Verlassen des Feldes oder mit Enter, bei einem Fehler steht der alte Wert wieder da. Entfernen braucht einen zweiten Tipp („Wirklich entfernen?“). Wer sich selbst entfernt, landet bei „Wer bist du?“. Bei den Arten: Emoji aus der Auswahl, „Im Kalender zeigen“, und welche Art die Schnelleingabe vergibt (`PATCH /api/e/<s>` mit `{"schnell_art": <nr>}`, Methode `schnell_art_setzen`). Die gemeinsame Bedienung der drei Dialoge steckt in `verwalten()`.
- **Ziehen:** In der Zeitraum-Ansicht ab 640 px sind Karten `draggable` (HTML-Drag-and-drop; am Tablet nach langem Druck). Ablegen auf einer Spalte ändert nur `tag`; die Regeln des Dienstes räumen Zeit bzw. Frist auf. Während des Ziehens zeichnet die App nicht neu (`zieht`, `zeichnenOffen`). Am Handy und in der Tag-Ansicht gibt es kein Ziehen.
- **Englisch** ist durchgesehen: „Type“ für Art, „Assigned to“ für Zuständig, „Location“ für Ort, „Extra field“ für Zusatzfeld, „Checklist“ für Unterpunkte. Neue englische Texte bleiben bei diesen Wörtern.
- **Bewusst nicht gebaut:** Ein offener Verwaltungs-Dialog zieht fremde Änderungen nicht nach (erst beim erneuten Öffnen); die Reihenfolge von Arten und Zusatzfeldern lässt sich nicht ändern.

## Konnektor (Paket 4)

- **Adresse und Transport:** `POST /mcp/<Schlüssel>` in `dienst.py` (`mcp`), die Logik in `paula/konnektor.py`. MCP über HTTP wie bei Frieda von Hand: eine JSON-RPC-Nachricht hinein, eine JSON-Antwort heraus (`initialize`, `ping`, `tools/list`, `tools/call`), kein Strom, keine Sitzung, keine zusätzliche Bibliothek. Mitteilungen ohne Kennung bekommen 202, `GET` 405. Ein unbekannter Schlüssel bekommt 404 wie jede unbekannte Adresse.
- **Wer spricht:** Der Verbindungsschlüssel (`Planer.person_zu_verbindung`) bestimmt Person und Sprache; die Anweisung an Claude (`konnektor.anweisung`) nennt den Namen und die Events der Verbindung. Wer aus allen Events seiner Verbindung entfernt ist, verliert den Zugang. Mehr dazu unter „Events für alle“.
- **Betreiber-Konnektor (Lösung für „Neue Events legt nur der Betreiber an, über Claude …“ aus `docs/produkt.md`):** Unter `/mcp/<PAULA_BETREIBER_SCHLUESSEL>` antwortet derselbe Dienst mit vier anderen Werkzeugen (Events ansehen, anlegen, ändern, löschen; `BETREIBER_WERKZEUGE`). Personen-Konnektoren haben diese Werkzeuge nicht. Ohne eingestellten Schlüssel gibt es ihn nicht. Er spricht Deutsch (Vorgabe); nach dem Anlegen nennt er den Link `…/e/<schlüssel>`.
- **Werkzeuge einer Person** (`WERKZEUGE`, 24 Stück; die fünf für Events stehen unter „Events für alle“): Plan lesen (ganz, ein Tag, „bald“, nur meins, nur Offenes), Eintrag lesen, anlegen, Schnelleingabe, ändern (auch verschieben), abhaken, Unterpunkt abhaken, löschen; Event ansehen; Person hinzufügen, ändern, entfernen; Art anlegen, ändern (auch „für Schnelleingabe“, ruft `schnell_art_setzen`), löschen; Zusatzfeld anlegen, ändern, löschen; Meine Einstellungen (Name, Sprache, Erinnerungs-Schalter, Kalender-Adressen). Jedes ruft nur Methoden von `Planer` auf; der Konnektor übersetzt Namen in Nummern (Personen, Arten, Zusatzfelder über ihre Bezeichnung, Groß- und Kleinschreibung egal) und antwortet mit kurzem Text. Nummern gibt es nur für Einträge (`#12`) und Events; Unterpunkte spricht man über ihre Stelle (1, 2, 3) oder ihren Text an.
- **Texte:** Alles steht im Katalog unter `konnektor.…`: `werkzeug.<intern>.name/.titel/.text`, `angabe.<intern>.name/.text`, `wert.…` (Wörter für Tageszeiten und „bald“), `aus.…` (Ausgaben), `anweisung`. Die Namen der Werkzeuge und Angaben sind je Sprache verschieden (`plan_lesen` / `read_plan`); beim Aufruf gelten immer die Namen beider Sprachen, weil eine Person die Sprache mitten im Gespräch wechseln kann. Neues Werkzeug: Zeile in `WERKZEUGE`, Funktion `_<intern>` in `konnektor.py`, Texte in beiden Katalogen, Test in `tests/test_konnektor.py` (ein Test prüft, dass jedes Werkzeug und jede Angabe in beiden Sprachen beschrieben ist).
- **Fehler:** Fachliche Fehler kommen als Text aus `fehler.<code>` mit `isError`; ein unbekanntes Werkzeug ist ein Fehler des Protokolls (-32602).
- **Löschen:** Die Anweisung und die Beschreibungen sagen Claude, vor dem Löschen und Entfernen nachzufragen (Gegenstück zum zweiten Tipp in der Web-App).
- **Bewusst nicht gebaut:** Reihenfolge von Arten und Zusatzfeldern; Symbole und strukturierte Ausgaben des Protokolls.

## Events für alle (Paket 4b)

- **Schema-Stufe 2:** `events.anleger` (Person dieses Events oder leer), `events.anleger_email`, Tabelle `verbindungen` (Nummer, Schlüssel) und `personen.verbindung_id`. Bestehende Personen bekommen je eine eigene Verbindung mit ihrem bisherigen Schlüssel, ihre Adressen gelten weiter; die Spalte `personen.verbindung` ist seitdem unbenutzt (wird nur noch gefüllt, weil sie Pflicht ist). Verbindungen ohne Personen räumt `Planer._aufraeumen` weg.
- **Handlungen in `Planer`:** ohne „_durch“ handelt der Betreiber (`event_anlegen`, `event_aendern`, `event_loeschen`; darf alles), mit „_durch“ eine Person: `event_anlegen_durch(event, person, daten)` legt ein Event an, die Person ist dort sofort dabei (gleicher Name, gleiche Sprache und Erinnerungs-Schalter, dieselbe Verbindung) und Anleger; `event_aendern_durch` und `event_loeschen_durch` prüfen den Anleger (`Fehler("nur_anleger")`, in der Schnittstelle 403). `meine_events(event, person)` liefert alle Events der Verbindung mit `ich` (Nummer der Person dort).
- **Wer darf Titel, Zeitraum, Löschen (als Tech Lead festgelegt, dem Product Owner im Entwurf gezeigt):** der Anleger und der Betreiber. Ein Event ohne Anleger (vom Betreiber angelegt, also auch alle Events von vor 4b; oder der Anleger wurde aus dem Event entfernt) ändert nur der Betreiber. Er kann die Rolle vergeben: `event_aendern` mit `anleger` (Nummer der Person oder `null`), im Betreiber-Konnektor die Angabe `anleger` (Name, leer nimmt sie zurück). Eine Person kann die Rolle nicht selbst weitergeben.
- **Eine Verbindung für alle Events:** Ein selbst angelegtes Event hängt sofort an der Verbindung des Anlegers. Ein Event, zu dem man später dazukommt, nimmt `event_aufnehmen(event, person, adresse)` auf: `adresse` ist die Verbindungsadresse (oder nur der Schlüssel), die die Web-App dort unter „Mit Claude verbinden“ zeigt; alles, was an jener Verbindung hängt, wechselt in die eigene, die aufgenommene Adresse gilt danach nicht mehr, und die Web-App zeigt dort künftig die eine Adresse. Wer im selben Event schon unter anderem Namen dabei ist, bekommt `schon_dabei`. Aus einer Verbindung herausnehmen lässt sich ein Event nicht (außer durch Entfernen der Person).
- **Konnektor:** fünf neue Werkzeuge der Person (intern `meine_events`, `mein_event_anlegen`, `mein_event_aendern`, `mein_event_loeschen`, `event_aufnehmen`; sichtbar `meine_events`, `event_anlegen`, `event_aendern`, `event_loeschen`, `event_aufnehmen`). Alle anderen Werkzeuge bekommen von selbst die Angabe `in_event` (sichtbar `event`: Nummer oder Titel; `OHNE_EVENT` nennt die Ausnahmen). `_event_waehlen` bestimmt je Aufruf Event und Person: bei einem Event dieses; bei mehreren die Angabe; fehlt sie, hilft die Nummer eines Eintrags (sie ist über alle Events eindeutig); sonst `event_waehlen` mit der Liste zur Wahl, und Claude fragt nach. Löschen verlangt die Angabe immer. `Zugang.stamm` ist der Eintrag der Person im ersten Event der Verbindung (Name und Sprache der Anweisung); `event_id` und `person_id` gelten je Aufruf. Einstellungen und Kalender-Adressen gelten je Event.
- **Web-App:** in den Einstellungen unter „Dieses Event“ die Seite „Titel und Zeitraum“ (Anleger: Formular, E-Mail, „Event löschen“ mit zweitem Tipp; alle anderen: nur lesen, mit dem Namen des Anlegers bzw. „der Betreiber“; für alle „Link für alle“ zum Kopieren), darunter „Meine Events“ mit „Event wechseln“ und „Neues Event“. Nach dem Anlegen öffnet die App das neue Event (das Gerät kennt dort schon die Person) und zeigt einmal den Link zum Weitergeben (`sessionStorage` `paula.neu`). „Event wechseln“ zeigt, was das Gerät schon geöffnet hat (`localStorage` `paula.events`: Schlüssel, Titel, Zeitraum; aktualisiert bei jedem Laden, bei 404 entfernt). Bewusst keine Liste vom Dienst: Sonst käme man über einen fremden Namen an die Links anderer Events.
- **E-Mail des Anlegers (Product Owner, 5.12.2026: freiwillig):** beim Anlegen und unter „Titel und Zeitraum“ bzw. als Angabe `email` der Werkzeuge. Der Planer gibt die Adresse nie heraus, nur `hat_email` im Event; `Planer.events_zu_email(adresse)` findet die Events für „Link erneut schicken“. Das Verschicken selbst kommt mit der Auslieferung (Paket 7). Wechselt der Anleger, wird die Adresse gelöscht.
- **Bekannte Folge, vom Product Owner in Kauf genommen:** Wer den Link eines Events hat, kann dort jeden Namen wählen, sieht dessen Verbindungsadresse und erreicht darüber alle Events dieser Person.
- **Bewusst nicht gebaut:** Arten, Zusatzfelder oder Personen aus einem anderen Event übernehmen; die Rolle des Anlegers in der Web-App abgeben; die Liste „Event wechseln“ von Hand aufräumen.

## Kalender-Abo (Paket 5)

- **Erzeugung ohne HTTP** in `paula/kalender.py`: `erzeugen(planer, paare, nur_meins, alle_events)` liefert den iCalendar-Text (RFC 5545, von Hand, keine Bibliothek); `paare` ist je Event (Event, Person). Der Dienst (`kalender_abo` in `dienst.py`) reicht nur weiter: `text/calendar`, ETag und 304 bei unverändertem Inhalt, 404 bei unbekanntem Schlüssel. `Planer.personen_zu_kalender(schlüssel)` löst beide Arten von Schlüsseln auf.
- **Zeitzone (als Tech Lead entschieden):** Ein Event kennt keine, und es bekommt auch keine Einstellung. Uhrzeiten stehen als „schwebende“ Ortszeit im Kalender (`DTSTART:20261224T170000`, ohne `TZID`, ohne „Z“): 17:00 im Planer ist in jeder Kalender-App 17:00, gleich in welcher Zeitzone das Gerät steht. Ganztägige Einträge sind reine Datumsangaben (`VALUE=DATE`, Ende ist der Folgetag) und tragen `TRANSP:TRANSPARENT` (belegen den Tag nicht). Nur `DTSTAMP` und `LAST-MODIFIED` stehen in Weltzeit (aus `geaendert` des Eintrags, damit derselbe Inhalt dasselbe ETag ergibt). Braucht ein Event später doch eine Zeitzone, genügt eine Spalte am Event und `TZID` an diesen zwei Zeilen.
- **Was erscheint** (Regeln aus `docs/produkt.md`): nur Arten mit „Im Kalender zeigen“ (ein Eintrag ohne Art erscheint nicht); Uhrzeit mit Beginn und Dauer (auch über Mitternacht); grobe Tageszeit ganztägig mit „(nachmittags)“ im Titel, „irgendwann“ ohne Zusatz; „Möglichst bald“ nur mit Frist, ganztägig am Tag der Frist mit „(spätestens heute)“; Emoji (eigenes, sonst das der Art) vor dem Titel; Erledigtes bleibt stehen mit „✓“ davor. Ort als `LOCATION`; in der Beschreibung: Zuständige bzw. „Für alle“, Zusatzfelder, Notiz, Unterpunkte (☐/☑). „Nur meins“: zuständig oder „alle“.
- **Feste Kennung:** `UID` ist `eintrag-<Nummer>@paula-plant` (`kalender.kennung`); eine Änderung ersetzt den Kalendereintrag, ein gelöschter Eintrag verschwindet.
- **Texte** unter `kalender.…` im Katalog, in der Sprache der Person (beim Abo für alle Events: der Person im ersten Event). Der Kalender heißt wie das Event, bei „nur meins“ mit Zusatz.
- **Abo für alle eigenen Events (Product Owner, 5.12.2026):** Schema-Stufe 3 gibt jeder Verbindung einen eigenen Kalender-Schlüssel (`verbindungen.kalender`), bewusst getrennt vom Schlüssel der Verbindungsadresse, damit eine Kalender-App nie den Zugang zum Konnektor bekommt. Dieselben zwei Adressen (`alles.ics`, `meins.ics`) mit diesem Schlüssel zeigen alle Events der Verbindung; neue und aufgenommene Events kommen von selbst dazu, der Kalender heißt „Paula plant“, und jede Beschreibung beginnt mit „Event: <Titel>“. Wird eine Verbindung in eine andere aufgenommen (`event_aufnehmen`), gilt ihre Adresse für alle Events nicht mehr (wie ihre Verbindungsadresse); die Abos der einzelnen Events bleiben.
- **Wo man die Adressen findet:** Web-App, Seite „Kalender abonnieren“ (Dieses Event | Alle meine Events, darunter Alles | Nur meins; der Hinweis wechselt mit); Konnektor, „Meine Einstellungen“ (vier Adressen). `…/personen/<nr>/adressen` liefert `kalender_alles`, `kalender_meins`, `kalender_alle_alles`, `kalender_alle_meins`.
- **Aktualität:** `REFRESH-INTERVAL` und `X-PUBLISHED-TTL` bitten um stündliches Nachfragen; wie oft eine Kalender-App wirklich fragt, bestimmt sie selbst (deshalb der Hinweis „ein paar Stunden“ auf der Seite).
- **Bewusst nicht gebaut:** der Link zum Event im Kalendereintrag (Kalender werden oft geteilt, der Link öffnet den ganzen Plan); das Event selbst als mehrtägiger Balken; Erinnerungen (`VALARM`), die kommen mit Paket 6 als Web-Push.

## Datenmodell (kurz)

Event (Titel, erster und letzter Tag, Sprache, Art der Schnelleingabe, Anleger, `hat_email`) → Personen (jede hängt an einer Verbindung), Arten (Bezeichnung, Emoji, im Kalender), Zusatzfelder (Bezeichnung, auf der Karte), Einträge. Ein Eintrag: Titel, Tag oder „Möglichst bald“ (`tag: null`), Zeit (`{"art":"uhrzeit","beginn":"14:00","dauer":90}` oder `{"art":"tageszeit","wert":"frueh|vormittag|nachmittag|abend|irgendwann"}`), Frist (nur ohne Tag), Zuständige (Nummern) und `alle`, Art, eigenes Emoji, erledigt, Ort, Notiz, Unterpunkte, Zusatzwerte (`zusatz: {"<Feldnummer>": "Wert"}`). Der Dienst liefert Einträge fertig geordnet und mit `gruppe` (Abschnitt des Tages).

Regeln, die der Dienst selbst durchsetzt: Ein Eintrag an einem Tag hat keine Frist und ohne Angabe die Zeit „irgendwann“; ein Eintrag in „Möglichst bald“ hat keine Zeit. Beim Verschieben fällt das jeweils andere von selbst weg.

## Schnittstelle

Alles JSON. Fehler: `{"fehler": "<code>", "meldung": "<Text in der Sprache der Person>"}` mit 400, 403 oder 404. Jede Änderung antwortet mit `stand` und dem geänderten Ding.

| Aufruf | Zweck |
|---|---|
| `GET /api/gesundheit` | lebt der Dienst |
| `GET /e/<s>`, `GET /app/<datei>` | Web-App eines Events und ihre Dateien |
| `GET /api/texte/<sprache>` | Texte der Web-App (`de`, `en`; Unbekanntes fällt auf Deutsch zurück) |
| `GET, POST /api/betreiber/events`, `PATCH, DELETE /api/betreiber/events/<nr>` | Events verwalten (nur Betreiber); `PATCH` auch `anleger` |
| `GET /api/e/<s>` | ganzer Plan: `event` (mit `tage`), `stand`, `personen`, `arten`, `felder`, `eintraege` |
| `PATCH /api/e/<s>` | `{"schnell_art": <nr> oder null}` dürfen alle; `titel`, `erster_tag`, `letzter_tag`, `email` nur der Anleger (sonst 403 `nur_anleger`) |
| `DELETE /api/e/<s>` | Event löschen (nur der Anleger) |
| `POST /api/e/<s>/events` | eigenes Event anlegen (`titel`, `erster_tag`, `letzter_tag`, freiwillig `personen`, `email`); braucht `X-Paula-Person`; Antwort `event` mit `schluessel` und `ich` |
| `POST /api/e/<s>/personen`, `PATCH, DELETE …/personen/<nr>` | Personen; ändern auch `sprache`, `erinnerung_eintrag`, `erinnerung_frist` |
| `GET /api/e/<s>/personen/<nr>/adressen` | Adressen für Konnektor und Kalender (dieses Event und alle eigenen Events) |
| `POST /api/e/<s>/arten`, `PATCH, DELETE …/arten/<nr>` | Arten |
| `POST /api/e/<s>/felder`, `PATCH, DELETE …/felder/<nr>` | Zusatzfelder |
| `POST /api/e/<s>/eintraege`, `PATCH, DELETE …/eintraege/<nr>` | Einträge; `PATCH` ändert nur die genannten Felder (Abhaken, Verschieben) |
| `POST /api/e/<s>/eintraege/schnell` | Schnelleingabe `{"tag": …, "text": "15:00 Kaffee"}` |
| `PATCH /api/e/<s>/eintraege/<nr>/unterpunkte/<nr>` | Unterpunkt abhaken |
| `GET /kalender/<Kalenderschlüssel>/alles.ics`, `…/meins.ics` | Kalender-Abo (iCalendar): mit dem Schlüssel einer Person ein Event, mit dem einer Verbindung alle eigenen Events |
| `POST /mcp/<Verbindungsschlüssel>` | Konnektor einer Person für die Claude-App (MCP); mit dem Betreiber-Schlüssel der Betreiber-Konnektor |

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

- **Auslieferung (7):** Der Betreiber verbindet seinen Claude mit `<Adresse der Instanz>/mcp/<PAULA_BETREIBER_SCHLUESSEL>`; der Schlüssel muss lang und zufällig sein, weil er in der Adresse steht. **Link erneut schicken:** eine kleine Seite oder ein Aufruf, der eine E-Mail-Adresse annimmt und die Links aus `Planer.events_zu_email` an genau diese Adresse schickt; Mail-Versand aus den Einstellungen der Instanz, immer dieselbe Antwort (nicht verraten, ob die Adresse bekannt ist), Bremse gegen Massenanfragen; Texte der Mail im Katalog. Seite und Mailtext vorher als Entwurf zeigen.
- **Erinnerungen (6):** Abos der Geräte als neue Schema-Stufe (die nächste ist Stufe 4); die Schalter je Person gibt es schon. Auch hier kennt das Event keine Zeitzone: Wann „bald“ ist, muss das Paket festlegen (siehe „Zeitzone“ beim Kalender-Abo; eine Einstellung je Event wäre eine Produktfrage).
- **Ohne Netz (6):** Die Seite „Kalender abonnieren“ holt ihre Adressen vom Dienst; ohne Netz bleibt das Adressfeld leer.
