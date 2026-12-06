# Kontext: Personen-Kreise und Änderungsverlauf (Issues #10, #11)

## Auftrag

- **#10:** Personen-Kreise unterscheidbar: feste Farbe je Person, eindeutiges Kürzel, eigenes Emoji; überall gleich.
- **#11:** Im geöffneten Eintrag unauffällig „Zuletzt geändert von …“, aufklappbar zum Verlauf (wer, wann, was).
- Entwurf vom Product Owner am 6.12.2026 freigegeben (Wortlaut und Entscheidung als Kommentar in beiden Issues):
  Kreise in **Variante B „gedämpft“** (zarte Tönung, Farbe in der Schrift), eigener Kreis mit Ring; Verlauf „So bauen“
  (Zeile unter den Knöpfen, „über Claude“, höchstens 50 Änderungen je Eintrag).

## Betroffene Dateien

| Datei | Was |
|---|---|
| `paula/speicher.py` | Schema-Stufe 5 (`personen.farbe`, `personen.emoji`, Tabelle `aenderungen`); Personen mit Farbe und Emoji; Einträge schreiben den Verlauf; `verlauf()`; Einträge liefern `erstellt` und `zuletzt` |
| `paula/dienst.py` | handelnde Person an die Eintrags-Handlungen weiterreichen; `GET …/eintraege/<nr>/verlauf` |
| `paula/konnektor.py` | `emoji` bei Person hinzufügen/ändern und in „Meine Einstellungen“; Einträge mit Person der Verbindung; letzte Änderung in `eintrag_lesen`; neues Werkzeug `eintrag_verlauf` |
| `paula/texte_de.py`, `paula/texte_en.py` | neue Texte (`app.verlauf.…`, `app.personen.…`, `konnektor.…`) |
| `paula/web/app.js`, `paula/web/app.css` | Kreise (Farbe, Kürzel, Emoji, Ring), Emoji-Wahl auf der Personen-Seite, Zeile und Verlauf in der Leseansicht |
| `tests/…` | Speicher, Dienst, Konnektor, Oberfläche (Kontrast hell/dunkel) |
| `docs/umsetzung.md`, `docs/design.md` | Nachtrag |

## Bestehende Muster

- Alle Handlungen in `Planer` (`speicher.py`); Web-Schnittstelle und Konnektor rufen dieselben Methoden.
- Schema nur als neue Stufe anhängen (`SCHEMA`, `PRAGMA user_version`); Stufe 2 zeigt, wie Bestand nachgezogen wird.
- Emoji-Regel `regeln.emoji_lesen` (ein Graphem), geprüft nur, wenn neu gesetzt.
- Texte nur im Katalog, beide Sprachen mit denselben Schlüsseln (Test); die App holt `app.…`.
- Konnektor: Zeile in `WERKZEUGE`, Funktion `_<intern>`, Texte in beiden Katalogen, Test.
- Web-App ohne Bauschritt, strenge CSP (keine `style="…"`-Angaben im erzeugten HTML), Emoji-Fenster `emojiFeld()`/`emojiWahl()`.

## Entscheidungen des Tech Lead

- Farbe: Nummer 0 bis 7 an der Person; neue Person bekommt die im Event am seltensten vergebene. Nicht änderbar.
- Kürzel rechnet die App aus den Namen des Events (nicht gespeichert): ein Buchstabe; bei gleichem Anfang zweites Zeichen,
  bei weiterem Gleichstand das erste unterscheidende Zeichen.
- Wer handelt: Web-App über `X-Paula-Person`, Konnektor über die Person der Verbindung; Quelle `app` oder `claude`.
  Ohne Person (Kopf fehlt) bleibt die Änderung ohne Namen.
- Verlauf je Änderung: Art (`angelegt`, `geaendert`) und Liste der geänderten Angaben (alt → neu, Notiz ohne Wortlaut);
  eine Änderung ohne Unterschied schreibt nichts (wiederholte Haken ohne Netz). Name als Text mitgespeichert.
- Der Plan liefert je Eintrag nur `zuletzt`; den Verlauf holt die App erst beim Aufklappen.
- Zeitpunkte sind Weltzeit; die App zeigt die Uhr des Geräts, der Konnektor nennt Weltzeit ausdrücklich (ein Event kennt keine Zeitzone).

## Bauplan (ausgearbeitet, noch nichts davon gebaut)

Der wörtliche Auftrag mit den Angaben zum Betrieb steht außerhalb des Repos in `.claude/auftrag.md` des Worktrees.

### Speicher (`paula/speicher.py`)

- Stufe 5: `ALTER TABLE personen ADD COLUMN farbe INTEGER NOT NULL DEFAULT 0`, `… emoji TEXT NOT NULL DEFAULT ''`;
  Bestand: `UPDATE personen SET farbe = (SELECT COUNT(*) FROM personen q WHERE q.event_id = personen.event_id AND q.id < personen.id) % 8`;
  `CREATE TABLE aenderungen (id INTEGER PRIMARY KEY, eintrag_id … ON DELETE CASCADE, person_id … ON DELETE SET NULL, name TEXT, quelle TEXT, am TEXT, art TEXT, angaben TEXT)` mit Index `(eintrag_id, id)`.
- `FARBEN = 8`, `VERLAUF_HOECHSTENS = 50`. `_person_einfuegen(…, emoji=None)`: Farbe = seltenste im Event (bei Gleichstand die kleinste Nummer); `_person_aus` liefert `farbe`, `emoji`; `person_anlegen` und `person_aendern` nehmen `emoji` (`regeln.emoji_lesen`, nur geprüft, wenn geändert); `event_anlegen` mit `_von` übernimmt das Emoji des Anlegers.
- Wer handelt: `durch = (person_id oder None, "app" | "claude")` als neues letztes Argument von `eintrag_anlegen`, `eintrag_aendern`, `unterpunkt_setzen`; `schnelleingabe(…, wer, quelle)`.
- Unterschiede nach dem Schreiben aus altem und neuem Eintrag (Form von `eintrag_lesen`) als Liste:
  `{"feld":"titel","alt","neu"}`, `tag`, `zeit` (Zeit-Objekt), `frist`, `zustaendig` (`{"alle":bool,"namen":[…]}`), `art` (Bezeichnung), `emoji`, `ort`, `notiz` (ohne Wortlaut), `erledigt` (`neu`), `unterpunkt` (`text`, `neu`), `unterpunkte` (`dazu`, `weg`: Texte), `zusatz` (`name`, `alt`, `neu`).
  Von selbst Entfallendes beim Verschieben nicht melden: `zeit` nicht, wenn neu leer ist oder alt leer und neu „irgendwann“; `frist` nicht, wenn der Eintrag jetzt einen Tag hat.
- Zeile nur bei Unterschied; Art `angelegt` (ohne Angaben) oder `geaendert`. Danach aufräumen: je Eintrag das `angelegt` und die neuesten 49.
- `_eintraege_aus` ergänzt `erstellt` und `zuletzt` (`{art, person, name, quelle, am}` oder `None`; eine Abfrage mit `MAX(id) … GROUP BY eintrag_id`). `verlauf(event_id, eintrag_id)` → `{"erstellt": …, "aenderungen": [neueste zuerst, mit angaben]}`.

### Dienst und Konnektor

- `dienst.py`: Eintrags-Handlungen bekommen `durch=(anfrage[WER], "app")`; `GET /api/e/<s>/eintraege/<nr>/verlauf`.
- `konnektor.py`: `person_anlegen`/`person_aendern`/`einstellungen` mit Angabe `emoji`; Übersicht nennt Emoji vor dem Namen; alle Eintrags-Werkzeuge mit `durch=(z.person_id, "claude")`; `_eintrag_text` endet mit „Zuletzt geändert: Name, Zeitpunkt (Weltzeit)“; neues Lese-Werkzeug `eintrag_verlauf` (en `entry_history`), Angabe `nummer`. Der Konnektor formt die Angaben mit denselben Schlüsseln `app.verlauf.…` wie die App.

### Texte (beide Sprachen)

`app.verlauf.`: `zuletzt` („Zuletzt geändert von {name}, {wann}“), `zuletzt.ohne`, `angelegt.von`, `angelegt.ohne`, `angelegt.am` („Angelegt am {datum}“), `claude` („über Claude“), `heute` („heute {uhr}“), `gestern`, `sonst` („{datum}, {uhr}“), `jemand`, `leer` („–“), `niemand`, `angelegt`, `titel` („Titel: „{alt}“ → „{neu}““), `tag` („Verschoben: {alt} → {neu}“), `zeit`, `frist`, `zustaendig`, `art`, `emoji`, `ort`, `notiz` („Notiz geändert“), `erledigt.ja` („Abgehakt“), `erledigt.nein` („Wieder geöffnet“), `unterpunkt.ja`/`.nein`, `unterpunkte.dazu`/`.weg`, `zusatz` („{name}: {alt} → {neu}“). Dazu `app.personen.hinweis` neu (siehe Issue #10), `app.personen.emoji` („Emoji für {name} wählen“), `app.personen.emoji.keins` („Kein Emoji (Kürzel „{kuerzel}“ zeigen)“), Konnektor-Texte für das neue Werkzeug und die Emoji-Angabe.

### Web-App

- `app.css`: `--p0` bis `--p7` hell `#2B5FB3 #B4501A #7A3FA8 #0F6E7C #B0306A #5F6B12 #7B5230 #4A5568`, dunkel (beide Blöcke) `#8FB4F5 #F2A36E #C9A2EE #6FCBD9 #F28DB8 #C3CF6A #D4AD88 #AEB9CC`; Klassen `.f0`…`.f7` setzen `--pf`.
  Kreis: `background:color-mix(in srgb,var(--pf) 16%,var(--surface)); color:color-mix(in srgb,var(--pf) 62%,var(--ink))`, 24 px, zwei Zeichen (`.zw`) kleiner; Emoji-Kreis (`.bild`) gleiche Tönung; eigener Kreis `box-shadow:0 0 0 1.5px var(--surface),0 0 0 3px var(--ink)`; große Kreise 38 px (Kopf, „Wer bist du?“, Personen-Seite).
  Verlauf: `.verlauf` (Linie oben, 0,8125 rem, Nebentext), `summary` ohne Marker mit „›“ rechts, `.vliste` als Raster 24 px + Rest.
- `app.js`: `kuerzel()` je Plan; `kreis(id)` mit `role="img"` und `aria-label` (Name), in Knöpfen mit sichtbarem Namen `aria-hidden`; Personen-Seite: Kreis ist Knopf und öffnet `emojiWahl` (eigene Auswahl für Personen, „Kein Emoji“); nach Umbenennen alle Kreise der Seite auffrischen; Zuständig-Pillen im Formular mit Kreis.
  Leseansicht: unter `.foot` `<details class="verlauf">`; Zeile aus `e.zuletzt` bzw. „Angelegt am …“ (dann nicht aufklappbar); Aufklappen holt `/eintraege/<nr>/verlauf`; `nachziehen()` behält den aufgeklappten Zustand und holt nach, wenn `zuletzt` neu ist. Zeitpunkt: heute/gestern/sonst nach der Uhr des Geräts.

### Tests

Speicher (Farbe der Reihe nach und stabil, Emoji-Regel, Stufe 5 auf alter Datei, Verlauf je Feld, kein Eintrag ohne Unterschied, Grenze 50, weg mit dem Eintrag, Name überdauert entfernte Person), Dienst (Kopf `X-Paula-Person`, Verlauf-Adresse), Konnektor (Emoji, „über Claude“, neues Werkzeug, beide Sprachen), Kalender unverändert, Oberfläche (Kürzel „Om“/„Op“, Emoji-Wahl, Zeile und Aufklappen, bleibt beim Nachziehen offen, axe hell/dunkel), Kontrast der Kreise rechnerisch aus `app.css`.

## Risiken

- Bestehende Datenbank: Stufe 5 muss auf Bestand laufen (Test mit alter Datei).
- Kontrast der getönten Kreise in hell und dunkel (mindestens 4,5:1), geprüft rechnerisch und mit axe.
- Die Leseansicht zieht alle 4 Sekunden nach: aufgeklappter Verlauf darf dabei nicht zuklappen.
- Kalender-Abo darf sich nicht ändern (kein Verlauf im Kalender).

## Analysis

- **Type:** Feature (zwei Teile: Personen-Kreise #10, Änderungsverlauf #11), ein Zug.
- **Ergebnis:** Der Bauplan trägt. Gegen den Code geprüft; die folgenden Festlegungen ergänzen oder berichtigen ihn.

### Affected Files

| Datei | Change Type | Umfang (geschätzt) |
|---|---|---|
| `paula/speicher.py` | MODIFY | ca. 170 Zeilen |
| `paula/dienst.py` | MODIFY | ca. 15 |
| `paula/konnektor.py` | MODIFY | ca. 70 |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | je ca. 45 |
| `paula/web/app.js` | MODIFY | ca. 120 |
| `paula/web/app.css` | MODIFY | ca. 40 |
| `tests/test_speicher.py`, `test_dienst.py`, `test_konnektor.py`, `test_oberflaeche.py`, `test_auslieferung.py` | MODIFY | ca. 300 |
| `docs/umsetzung.md`, `docs/design.md`, `docs/produkt.md` | MODIFY | ca. 30 |
| `paula/web/sw.js`, `paula/kalender.py` | unverändert | – |

Keine neue Datei, kein neues Paket.

### Scope / Risk

- Rund 580 Zeilen ohne Tests in 9 Dateien; Risiko **mittel**.
- Stufe 5 auf Bestand (Test mit Datei der Stufe 4); Berechnung der Unterschiede (viele Sonderfälle, deshalb reine Funktion mit eigenen Tests); Kontrast der getönten Kreise (rechnerisch aus `app.css` und mit axe).
- Niedrig: Kalender, Stand-Zähler (`events.stand`, `?seit=`) und Erinnerungen lesen nur bekannte Felder; die Web-App ignoriert unbekannte Felder, die Schnittstelle wächst nur.

### Technical Approach (Festlegungen zum Bauplan)

1. **`durch` statt `wer`:** `schnelleingabe(event_id, daten, wer=None)` behält `wer` als *zuständige* Person. Die handelnde Person kommt überall als Schlüsselwort-Argument `durch=None` (Tupel `(person_id | None, "app" | "claude")`) in `eintrag_anlegen`, `eintrag_aendern`, `unterpunkt_setzen`, `schnelleingabe`. Ohne `durch`: Quelle `app`, ohne Person. Die rund 150 bestehenden Aufrufe in Tests bleiben unverändert.
2. **Dienst:** `_sammlung(…, durch=False)`; nur die Eintrags-Zeile der Routen schaltet es ein und gibt `durch=(anfrage[WER], "app")` mit; ebenso `unterpunkt_setzen` und `schnelleingabe`. Nie `_wer()` nutzen (wirft ohne Kopf). `_event()` prüft den Kopf `X-Paula-Person` bereits gegen das Event (`person_lesen(event_id, …)`), eine fremde Person kann nicht eingetragen werden. Neue Lese-Adresse `GET …/eintraege/{id}/verlauf`.
3. **Vergleichsbasis:** `eintrag_aendern` hat `bisher` schon vor dem Schreiben; `unterpunkt_setzen` liest den Eintrag vor dem Ändern. Unterschiede als reine Funktion `_unterschiede(alt, neu)` aus zwei Einträgen in der Form von `eintrag_lesen`; Eintrag und Verlaufszeile in derselben Schreib-Transaktion. `erstellt` kommt aus `eintraege.erstellt` (Spalte gibt es schon).
4. **Stille Änderungen werden nicht protokolliert:** Eintrag löschen (Verlauf fällt mit weg), Person entfernen, Zusatzfeld löschen, Art löschen. `zuletzt` bleibt dabei stehen; dazu ein Test und eine Zeile im Nachtrag. (Variante „protokollieren“: 60–80 Zeilen, N Zeilen je Handlung, verdrängt bei Grenze 50 echte Änderungen.)
5. **Eingabe:** `emoji` in die erlaubten Angaben von `person_anlegen`/`person_aendern`; `farbe`, `erstellt`, `zuletzt` sind nur Ausgabe und bleiben als Eingabe abgelehnt. `tests/test_speicher.py:69` (exakte Schlüsselmenge der Person) wird erweitert.
6. **Emoji-Prüfung:** dieselbe Regel wie bei Einträgen und Arten (`regeln.emoji_lesen` im Dienst, `einEmoji` in der App), keine dritte Fassung. Die bekannte Abweichung zwischen beiden (Issue #9, Punkt F003) fasst die Sitzung „paula“ nach dieser Auslieferung an.
7. **App, Kreise:** heute `.av`, `.av.me-av` (gefüllt in Akzentfarbe, wird durch Tönung mit Ring ersetzt), `.me .av`, `.people .av`, `.vl .av`, `.av.gross`; die Tönung muss an allen Stellen greifen. Farbe nur über Klassen `.f0`…`.f7` (kein `style=`, wegen CSP und `test_auslieferung.py`). Kürzel als Karte je Plan, neu gerechnet, wenn sich Personen ändern.
8. **App, Emoji-Wahl:** `emojiWahl(knopf, fertig, keinsText)` mit eigenem Text für Personen; die Personen-Zeile ist schon `.vz`, die Suche passt.
9. **App, Nachziehen:** `nachziehen()` baut die Leseansicht nur neu, wenn sich der offene Eintrag geändert hat (`zuletzt`/`geaendert`), und merkt sich dabei, ob der Verlauf aufgeklappt war (dann wieder öffnen und nachladen).
10. **Service Worker und Version:** nichts zu tun. `sw.js` holt App-Dateien zuerst aus dem Netz (`frisch()`), der Dienst liefert sie mit `no-cache` und ETag; der Versionsname rechnet sich aus dem Commit. `konnektor.VERSION` bleibt „1“ (neues Werkzeug ist abwärtsverträglich).
11. **Tests der Auslieferung:** neue `te('…')`-Schlüssel gleichzeitig in beiden Katalogen; feste Schlüsselliste in `tests/test_auslieferung.py` ergänzen.

### Reihenfolge

Speicher Teil a (Stufe 5, Farbe, Emoji) → Speicher Teil b (Verlauf) → Dienst → Konnektor mit Texten → App (CSS mit Kontrasttest, dann JS) → Doku → ganze Testreihe.

### Dependencies

- Aufrufer: `dienst.py` (`_sammlung`, `schnelleingabe`, `unterpunkt_setzen`), `konnektor.py` (`_eintrag_anlegen`, `_schnelleingabe`, `_eintrag_aendern`, `_eintrag_abhaken`, `_unterpunkt_abhaken`, `_person_anlegen`, `_person_aendern`, `_einstellungen`).
- Vor dem Zusammenführen `main` hereinholen: Die Sitzung „paula“ liefert dort Korrekturen zu Issue #9 aus (`einrichten.py`, Emoji-Test in `tests/test_konnektor.py`, eine Zeile in `docs/produkt.md`).
- Spec-Format: wie `docs/specs/bugfix/befunde-live-pruefung.md` (Frontmatter, Approval, Scope, AC-nn mit Given/When/Then).

### Open Questions

Keine. Die Gestaltung ist vom Product Owner freigegeben; alles Übrige ist Technik.

## Hinweise aus der Testphase (RED, 6.12.2026)

55 Tests scheitern wie geplant (54 neue, dazu die erweiterte Schlüsselmenge der Person), 228 bisherige sind grün. Beleg: `docs/artifacts/personen-kreise-und-verlauf/test-red-output.txt`.

- **Testumgebung:** Der Worktree braucht eine eigene `.venv` (`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, Browser für Playwright); das Python des Systems kennt `aiohttp` nicht. Die RED-Läufe nutzten die Umgebung eines Nachbar-Worktrees nur als Interpreter.
- **Speicher:** `planer._unterschiede(alt, neu)` wird an der Instanz aufgerufen (Methode oder statisch, beides passt). Reihenfolge der Angaben wie in der Spec (`titel`, `tag`, `zeit`, …). Fehler bei ungültigem Personen-Emoji: Code `emoji`. Leere Liste bei `unterpunkte`: `{"feld": "unterpunkte", "dazu": [], "weg": […]}`.
- **Dienst:** Eine fremde oder unbekannte Person im Kopf `X-Paula-Person` wird wie heute nicht abgelehnt; die Änderung bleibt ohne Namen (Status 200, `zuletzt.person` und `name` leer). `…/verlauf`: 404 mit `unbekannt` für unbekannten Eintrag, `abc`, fremdes Event; POST dorthin 405.
- **Konnektor:** Englisch heißt das Lese-Werkzeug im Katalog `read_entry` (Angabe `number`), das neue `entry_history`; Katalogschlüssel `konnektor.werkzeug.eintrag_verlauf.…`; `annotations` wie die übrigen Lese-Werkzeuge. `event_ansehen` nennt „Personen: 🦉 Ida, 🐻 Karl, Tom, …“. Letzte Zeile deutsch „Zuletzt geändert: Name, … (Weltzeit)“ bzw. „Angelegt am …“, englisch „Last changed …“ mit „UTC“ bzw. „Created …“; Verlaufstexte englisch mit „via Claude“ und englischen Anführungszeichen.
- **Auslieferung:** neue Schlüssel in der Liste `TEXTE_KREISE_UND_VERLAUF`; sie gehören beim Bau auch in die bestehende feste Liste der `te('…')`-Schlüssel. `app.css` braucht `--pf` und `.f<n>{--pf:var(--p<n>)}`; `app.js` setzt die Klasse als `'f' + …` oder `` `f${…}` ``.
- **Oberfläche:** Die App hat heute keinen Filter nach Personen (nur „Nur meine“); diese Stelle aus AC-13 ist nicht getestet. Angenommene Selektoren: Zuständig-Pillen `label:has(input[name="wer"]) .av`; Personen-Seite `.vz .av` als Knopf; Emoji-Wahl `.emgrid` mit „Emoji für Omi wählen“ (Text oder `aria-label`), „Kein Emoji …“ als `button.none`; Alt-Eintrag `.verlauf` ohne geöffnetes `details` und ohne `.vliste`. Tests hinter `durch`, Emoji und Tabelle `aenderungen` sind noch nie bis zum Ende gelaufen; kleine Anpassungen an Selektoren können beim Bau nötig sein (Verhalten bleibt, wie in der Spec).
