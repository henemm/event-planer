# Kontext: Befunde aus der Live-Prüfung (Issue #8)

## Auftrag

Alle Befunde aus Issue #8 beheben (Beschreibung: 15 Befunde der Browser- und iOS-Prüfung; Kommentar: 9 Korrekturen an `docs/betrieb.md`), neue Version einspielen, gegen die laufende Instanz prüfen.

## Betroffene Dateien

| Datei | Was |
|---|---|
| `paula/web/app.css` | Eingabefelder (Breite von Datum/Uhrzeit in iOS-Safari, Schrift mindestens 16 px), Schriftgrößen in rem, Tippflächen, Kontrast, Zeitraum-Ansicht bei langen Events, Kopfzeile am Handy |
| `paula/web/app.js` | Karte (Haken und Inhalt als zwei Knöpfe), Zeichnen wartet während eines Tipps, veraltete Antworten des Dienstes, Formular (Frist leeren, Frist höchstens letzter Tag) |
| `paula/texte_de.py`, `paula/texte_en.py` | neue Schlüssel |
| `paula/mail.py`, `paula/einstellungen.py` | Antwortadresse (`PAULA_ANTWORT_AN`) |
| `paula/einrichten.py` (neu), `paula/__main__.py` | Schlüssel in die Einstellungsdatei schreiben, ohne sie auszugeben |
| `paula/sichern.py` | Erfolg der Sicherung an eine Überwachung melden (`PAULA_SICHERUNG_MELDEN`) |
| `betrieb/` | nginx-Vorlage aufteilen (Bremse in `conf.d/`), Einstellungs-Vorlage |
| `requirements*.txt`, `requirements.in` | schlanke Liste für den Betrieb |
| `docs/betrieb.md`, `docs/umsetzung.md`, `docs/design.md` | Anleitung, Stand, Abweichungen |
| `tests/test_oberflaeche.py`, `tests/test_auslieferung.py` | neue Prüfungen |

## Bestehende Muster

- Kein sichtbarer Text im Code; Texte in beiden Katalogen mit denselben Schlüsseln.
- Strenge Content-Security-Policy: keine `style="…"`-Angaben im erzeugten HTML.
- Oberflächentests mit Playwright (Chromium) in Handy-, Tablet- und Desktop-Breite, Beispieldaten aus `tests/beispiel.py`.
- Einstellungen nur aus der Umgebung (`paula/einstellungen.py`), Vorlage `betrieb/einstellungen.beispiel`.

## Ursachen (soweit bekannt)

- Befund 3/4: iOS-Safari gibt `input[type=date|time]` eine eigene Mindestbreite und rechnet Innenabstand und Rahmen zu `width:100%` dazu.
- Befund 5: iOS-Safari zoomt beim Antippen von Feldern mit Schrift unter 16 px hinein und bleibt gezoomt.
- Befund 6: Trifft eine Antwort des Dienstes zwischen Drücken und Loslassen ein, tauscht das Neuzeichnen die Karte aus und der Klick geht verloren; dazu kann eine vor dem Haken losgeschickte Abfrage ihn kurz zurücknehmen.
- Befund 1/2: Am Desktop teilen sich alle Spalten die Breite ohne Mindestbreite.

## Risiken

- iOS-Verhalten lässt sich nur im Simulator prüfen, nicht in den Tests des Repos; dort decken Prüfungen die Ursache ab (Feldbreite, Schriftgröße, Regeln der Gestaltung).
- Befund 1/2 und der Titel am Handy ändern Sichtbares: vorher Entwurf für den Product Owner.
- Die Instanz läuft; vor dem Einspielen sichern.

## Analysis

**Type:** Bugfix (Sammelrunde: 15 Befunde der Oberfläche, 9 Korrekturen am Betrieb), dazu zwei kleine Einstellungen (`PAULA_ANTWORT_AN`, `PAULA_SICHERUNG_MELDEN`) und ein Betriebsbefehl (`schluessel`).

### Affected Files

| Datei | Change | Was |
|---|---|---|
| `paula/web/app.css` | MODIFY | liegt großteils vor (rem, Felder ≥ 16 px, Datum/Uhrzeit ohne eigenes Aussehen, Tippflächen); offen: Zeitraum mit Mindestbreite und seitlichem Rollen auch ab 1100 px (`.board` selbst, nicht nur in der Regel bis 1099 px), Kontrast (`--muted`, `.col.past` ohne Opazität auf Text, `.done .ct`), Titel im Kopf am Handy zweizeilig (`line-clamp:2` statt `nowrap`) |
| `paula/web/app.js` | MODIFY | liegt großteils vor (Karte als zwei Knöpfe, kein Neuzeichnen während eines Tipps, `mindestStand`, Frist leeren/höchstens letzter Tag); offen: Pfeilknöpfe und Start bei „Heute“ am Desktop, Notausstieg der Tipp-Sperre |
| `paula/web/index.html` | MODIFY | Pfeilknöpfe der Zeitraum-Ansicht (falls nicht aus app.js erzeugt) |
| `paula/einrichten.py` | CREATE | Schlüssel in die Einstellungsdatei schreiben, nur Namen ausgeben |
| `paula/sichern.py` | MODIFY | `melden()` liegt vor; `from . import texte` fehlt, Importe ordnen |
| `paula/__main__.py`, `paula/einstellungen.py`, `paula/mail.py` | MODIFY | liegen vor (Befehl `schluessel`, zwei Einstellungen, Reply-To) |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | liegen vor; neue Schlüssel für die Pfeilknöpfe |
| `betrieb/nginx-paula.conf` | MODIFY | nur noch die Seite; Bremse heraus |
| `betrieb/nginx-paula-zone.conf` | CREATE | `limit_req_zone` für `conf.d/` |
| `betrieb/einstellungen.beispiel` | MODIFY | zwei neue Zeilen |
| `requirements-betrieb.txt` | CREATE | aiohttp, cryptography und deren Abhängigkeiten, feste Versionen |
| `requirements.txt`, `requirements.in` | MODIFY | `-r requirements-betrieb.txt` plus Testwerkzeuge, dazu axe-playwright-python |
| `tests/test_oberflaeche.py` | MODIFY | Karten-Markup (Z. 274 `press("Enter")` auf `.cb`; Klicks auf `.cb` statt Kartenmitte), neue Prüfungen je Befund |
| `tests/test_auslieferung.py` | MODIFY | Reply-To, `schluessel`, `melden`, schlanke Liste, nginx-Vorlagen |
| `docs/betrieb.md`, `docs/umsetzung.md`, `docs/design.md` | MODIFY | 9 Korrekturen, Stand, geänderte Regeln (Zeitraum am Desktop, Farbtabelle, Karte) |

### Scope / Risk

Rest etwa 400 Zeilen (Code rund 150, Tests rund 150, Betrieb und Doku rund 100), dazu die rund 270 vorhandenen. **Risiko mittel:** Der Umbau der Karte und die Tipp-Sperre treffen die zentrale Bedienung und sind noch ungetestet; iOS-Verhalten zeigt sich erst im Simulator. Betrieb, Kontrast und Titel sind risikoarm.

### Technical Approach

Reihenfolge: (1) `einrichten.py` und Import in `sichern.py` (ohne sie startet nichts), (2) bestehende Tests an das neue Karten-Markup anpassen und grün ziehen, (3) Tipp-Sperre absichern, (4) Zeitraum-Ansicht, (5) Kontrast und Titel, (6) axe-Prüfung, (7) Betrieb und Doku, (8) Beleg im iOS-Simulator vor dem Pull Request.

Befunde der strategischen Bewertung gegen die Vorarbeit, alle in die Spec:

- **Tipp-Sperre kann hängen bleiben** (`gedrueckt`, app.js): Bleibt `pointerup` aus (Kontextmenü, Fenster verliert den Fokus), zeichnet die App nichts mehr bis zum nächsten Klick. Freigabe zusätzlich bei `contextmenu`, `blur`, `visibilitychange` und nach einer Notfrist von 3 s.
- **Ziehen in Firefox:** Ein Ziehen, das auf einem `<button>` in einem `draggable`-Element beginnt, startet in Firefox nicht. Vor der Umsetzung mit Playwright-Firefox prüfen; schlägt es fehl, wird der Inhalt der Karte wieder ein Element ohne Knopf-Rolle mit einem Verweis-Knopf nur für Tastatur und Screenreader (Titel als Knopf, Rest der Karte per Klick-Delegation), sodass weder verschachtelte Bedienelemente noch ein Knopf unter dem Zeiger entstehen. Ein Test mit Firefox hält das fest.
- **Tippfläche des Hakens** (`.chk::after{inset:-10px}`) ragt in Titel und Nachbarkarte (Abstand 7 px): auf die Karte begrenzen (oben/unten höchstens der Innenabstand der Karte).
- **`position:relative` auf vielen Elementen** für die Tippflächen: Aussehen in den Oberflächentests und im Entwurf gegenprüfen (`summary`, `.link`).
- `mindestStand` ist tragfähig: Der Dienst liefert `stand` bei schreibenden Aufrufen und zählt monoton.

### Dependencies

Neu nur für Tests: `axe-playwright-python`. Betrieb unverändert `aiohttp`, `cryptography`. CI (`.github/workflows/tests.yml`) installiert weiter `requirements.txt`; sie muss zusätzlich Firefox für Playwright laden, falls der Zieh-Test dort läuft.

### Open Questions

Keine. Der Product Owner hat am 5.12.2026 anhand eines Entwurfs entschieden (Wortlaut im Issue #8):

1. **Lange Events:** seitlich blättern. Jede Tagesspalte mindestens 240 px breit, auf allen Breiten; passen nicht alle nebeneinander, rollt die Reihe seitlich und rastet ein. Ab 640 px stehen in der Kopfzeile drei Knöpfe „‹“, „Heute“, „›“ (je 44 px hoch), sichtbar nur, wenn die Reihe überläuft; die Pfeile blättern um rund 80 % der sichtbaren Breite, „Heute“ stellt die heutige Spalte nach vorn. Beim Öffnen steht „Heute“ vorn. Kurze Events sehen aus wie bisher (Spalten teilen sich die Breite). Verworfen: Umbruch der Tage in Zeilen.
2. **Titel am Handy:** bis zu zwei Zeilen; kurze Titel einzeilig und so groß wie bisher, ein umbrechender Titel etwas kleiner, nach zwei Zeilen wird gekürzt.
3. **Frist entfernen:** kleines „×“ neben „Spätestens bis“, nur sichtbar, wenn eine Frist eingetragen ist.

4. **Befund 15** (6.12.2026): Eine zu späte Frist wird auf den letzten Tag gekürzt, mit Meldung; das Ausgrauen im iOS-Kalender lässt sich nicht erzwingen.
5. **Nachtrag 10, Event löschen** (6.12.2026, nach Entwurf): eigener, rot abgesetzter Punkt in den Einstellungen unter „Dieses Event“, eigene Seite mit Erklärung, Löschen erst beim zweiten Tipp; alle anderen lesen dort, wer löschen kann.
6. **Nachtrag 11, eigenes Emoji** (6.12.2026, nach Entwurf): Feld „Eigenes Emoji“ im Emoji-Fenster (Eintrag und Arten), feste Auswahl 48 statt 24, der Dienst nimmt nur genau ein Emoji an (auch über den Konnektor).

## Übergabe

Arbeitsstand und Auftrag der Vorgängersitzung (außerhalb des Repos, vor dem Pull Request diesen Abschnitt entfernen): `/tmp/claude-1000/s/558103155301/scratchpad/uebergabe.md`. Ein Teil der Umsetzung liegt schon uncommittet im Arbeitsordner (vor dem Start des Workflows entstanden); Analyse und Spec beschreiben ihn mit. Quelltext des freigegebenen Entwurfs (drei Bilder: Zeitraum A, Zeitraum B, Handy): `/tmp/claude-1000/s/683733029399/scratchpad/entwurf/project/`; die Entscheidung steht im Issue #8 und oben unter „Open Questions“.

Quelltext des zweiten Entwurfs (Event löschen, eigenes Emoji; drei Bilder): `/tmp/claude-1000/s/786324302497/scratchpad/entwurf/project/`; Entscheidung im Issue #8 (Kommentar vom 6.12.2026). Die Spec ist freigegeben (Ampel grün, 38 Acceptance Criteria); nächster Schritt `/40-tdd-red #8`.

## Stand nach den roten Tests (6.12.2026)

- Beleg: `docs/artifacts/befunde-live-pruefung/test-red-output.txt` (37 rot, 2 Fehler, 183 grün). Testumgebung: `.venv` im Arbeitsordner (mit `axe-playwright-python`, Chromium und Firefox); Lauf mit `.venv/bin/python -m pytest`.
- Fünf Tests aus dem Bestand sind durch die Vorarbeit rot und gehören zu Schritt 2 der Spec (AC-30): `test_unterpunkte_und_haken_in_der_leseansicht`, `test_filter`, `test_tag_ansicht_am_desktop`, `test_handy_startet_im_tag_und_wischt`, `test_unterpunkt_ohne_netz_abhaken`. Ursache bei den Klicks: die unsichtbare Tippfläche (`::after`) von `label` liegt über dem Kästchen („label intercepts pointer events“).
- Schon grün dank Vorarbeit (bleiben als Absicherung): Felder ab 16 px, Datumsfelder in der Spalte, Haken bei Antwort dazwischen, veraltete Antwort, Karte als zwei Knöpfe (axe), Schrift in rem, langer Name, Frist-× und Frist begrenzen, Reply-To. Das Ziehen in Firefox gelingt mit `.cb` über dem ganzen Inhalt; der Rückfall aus der Spec ist nicht nötig.
- Festlegungen, die die Tests treffen (wo die Spec offen war): Fehlercode `emoji` mit `fehler.emoji` („Bitte genau ein Emoji eingeben, keinen Text.“); ein unverändert mitgeschicktes altes Emoji wird nicht neu geprüft; Katalogschlüssel `app.zeitraum.zurueck|heute|weiter`, `app.events.loeschen.text`, `app.emoji.eigen`, `app.emoji.eigen.hinweis`; Pfeilknöpfe in `header.top` mit den Namen „Zurück“, „Heute“, „Weiter“; das Feld „Eigenes Emoji“ übernimmt bei der Eingabe (ohne Eingabetaste); Seite „Event löschen“ nennt „2 Personen“ und „3 Einträge“, für andere „Dieses Event kann nur Ida löschen“ bzw. „… nur der Admin löschen“, Menüzeile „Das kann nur Ida“ / „Das kann nur der Admin“; Emoji-Knöpfe mindestens 44 × 44 px; Tippflächen werden per Treffer 21 px neben der Mitte gemessen (auch `#vSpan`/`#vDay` nebeneinander); `#e-uhr` so hoch wie `#e-dauer`.
