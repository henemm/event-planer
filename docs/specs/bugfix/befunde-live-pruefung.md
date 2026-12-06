---
entity_id: befunde-live-pruefung
type: bugfix
created: 2026-12-05
updated: 2026-12-06
status: draft
workflow: befunde-live-pruefung
version: "1.0"
tags: [oberflaeche, betrieb, barrierefreiheit, ios-safari]
---

# Befunde aus der Live-Prüfung beheben (15 Befunde der Oberfläche, 9 Korrekturen am Betrieb, 2 Nachträge)

## Approval

- [ ] Approved

## Purpose

Die Live-Prüfung der laufenden Instanz (Issue #8) hat 15 Befunde an der Oberfläche (Browser und iOS-Safari) und 9 Fehler in der Betriebsanleitung ergeben. Diese Sammelrunde behebt alle, damit Paula plant auf Handy, Tablet und Desktop nutzbar, barrierefrei und zuverlässig betreibbar ist. Dazu kommen zwei kleine Einstellungen (`PAULA_ANTWORT_AN`, `PAULA_SICHERUNG_MELDEN`) und der Betriebsbefehl `python -m paula schluessel <datei>`. Der Product Owner hat am 5.12.2026 zwei Punkte nachgetragen, die in dieselbe Runde gehören: „Event löschen“ ist nicht auffindbar (Nachtrag 10), und als Emoji soll jedes Emoji möglich sein, aber nur ein Emoji (Nachtrag 11).

## Source

- **File:** `paula/web/app.css`, `paula/web/app.js`, `paula/web/index.html`, `paula/einrichten.py`, `paula/sichern.py`, `paula/mail.py`, `paula/einstellungen.py`, `paula/__main__.py`, `betrieb/`, `requirements*.txt`
- **Identifier:** Zeitraum-Ansicht (`.view-span .board`), Karte (`.chk`, `.cb`), Tipp-Sperre (`gedrueckt`, `mindestStand`), `einrichten.schluessel_eintragen`, `sichern.melden`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `paula/texte_de.py`, `paula/texte_en.py` | module | Alle neuen sichtbaren Texte; beide Kataloge mit denselben Schlüsseln |
| `paula/web/app.css`, `paula/web/app.js`, `paula/web/index.html` | module | Oberfläche (Felder, Karte, Zeitraum, Kopfzeile, Frist) |
| `paula/mail.py`, `paula/einstellungen.py` | module | Reply-To aus `PAULA_ANTWORT_AN` |
| `paula/sichern.py`, `paula/__main__.py` | module | Sicherung, `melden()`, Befehl `schluessel` |
| `paula/einrichten.py` | module (neu) | Schlüssel in die Einstellungsdatei schreiben |
| `betrieb/nginx-paula.conf`, `betrieb/nginx-paula-zone.conf`, `betrieb/einstellungen.beispiel` | Vorlagen | Betrieb |
| `requirements-betrieb.txt`, `requirements.txt`, `requirements.in` | Abhängigkeiten | Schlanke Betriebsliste; Testwerkzeuge getrennt |
| `axe-playwright-python` | Testbibliothek (neu, nur Tests) | Prüfung von Kontrast und verschachtelten Bedienelementen |
| Playwright (Chromium, zusätzlich Firefox) | Testwerkzeug | Oberflächentests in Handy-, Tablet-, Desktop-Breite; Zieh-Test in Firefox |
| `.github/workflows/tests.yml` | CI | Muss Firefox für Playwright laden |
| `aiohttp`, `cryptography` | Bibliotheken | Betrieb, unverändert |
| `tests/beispiel.py` | Testdaten | Erfundene Beispieldaten |
| `docs/design.md`, `docs/umsetzung.md`, `docs/betrieb.md` | Doku | Nachzug |

## Scope

### Reihenfolge der Umsetzung

1. `paula/einrichten.py` anlegen (ohne die Datei scheitert der Befehl `schluessel`), Importordnung in `paula/sichern.py`.
2. Bestehende Tests an das neue Karten-Markup anpassen und grün ziehen.
3. Tipp-Sperre mit Notausstieg absichern.
4. Zeitraum-Ansicht mit Pfeilknöpfen.
5. Kontrast und Titel am Handy.
6. axe-Prüfung und Firefox-Zieh-Prüfung.
7. Nachtrag 11 (Emoji-Regel im Dienst, Feld und größere Auswahl in der App) und Nachtrag 10 (Event löschen als eigener Punkt).
8. Betrieb (Vorlagen, Listen) und Doku.
9. Beleg im iOS-Simulator und Prüfung gegen die laufende Instanz vor dem Pull Request (siehe „Abnahme außerhalb der Tests“).

### Affected Files

Status: „liegt vor, ungetestet“ = uncommittet im Arbeitsordner, noch ohne Tests; „offen“ = fehlt noch.

| File | Change Type | Description |
|------|-------------|-------------|
| `paula/web/app.css` | MODIFY | Liegt vor, ungetestet: rem, Felder mindestens 16 px, Datum/Uhrzeit ohne eigenes Aussehen, Tippflächen, Regel für Zeitraum bis 1099 px. Offen: Zeitraum mit Mindestbreite 240 px und Rollen auf allen Breiten (`.board` selbst), Pfeilknöpfe gestalten, Kontrast (`--muted`, `.col.past` ohne Opazität auf Text, `.done .ct`, `.duehint span`, `.grp`, `.prog`), Titel im Kopf am Handy zweizeilig (`line-clamp:2` statt `nowrap`), Tippfläche `.chk::after` auf die Karte begrenzen, `position:relative` auf `summary` und `.link` gegenprüfen |
| `paula/web/app.js` | MODIFY | Liegt vor, ungetestet: Karte als zwei Knöpfe, kein Neuzeichnen während eines Tipps, `mindestStand`, Frist leeren und auf letzten Tag begrenzen. Offen: Pfeilknöpfe und Start bei „Heute“ am Desktop, Notausstieg der Tipp-Sperre, Rückfall der Karte bei Firefox-Zieh-Problem, Punkt und Seite „Event löschen“ (Nachtrag 10), Feld „Eigenes Emoji“ und Auswahl mit 48 Emojis (Nachtrag 11) |
| `paula/web/index.html` | MODIFY | Pfeilknöpfe der Zeitraum-Ansicht, falls nicht aus `app.js` erzeugt (offen) |
| `paula/regeln.py`, `paula/speicher.py`, `paula/konnektor.py` | MODIFY | Offen: Regel „leer oder genau ein Emoji“ für Einträge und Arten, in der Web-Schnittstelle und im Konnektor (Nachtrag 11) |
| `paula/einrichten.py` | CREATE | Offen: `ERZEUGER` für `PAULA_BETREIBER_SCHLUESSEL` und `PAULA_PUSH_SCHLUESSEL`; `schluessel_eintragen(pfad)` |
| `paula/sichern.py` | MODIFY | `melden()` und `from . import texte` liegen vor, ungetestet; offen: Importe ordnen (Standardbibliothek zusammen, alphabetisch) |
| `paula/__main__.py`, `paula/einstellungen.py`, `paula/mail.py` | MODIFY | Liegen vor, ungetestet: Befehl `schluessel`, zwei Einstellungen, Reply-To |
| `paula/texte_de.py`, `paula/texte_en.py` | MODIFY | Liegen vor, ungetestet; offen: Schlüssel für die Pfeilknöpfe („Zurück“, „Heute“, „Weiter“ als Beschriftung für Screenreader) |
| `betrieb/nginx-paula.conf` | MODIFY | Offen: nur noch die Seite, Bremse heraus |
| `betrieb/nginx-paula-zone.conf` | CREATE | Offen: `limit_req_zone` für `conf.d/` |
| `betrieb/einstellungen.beispiel` | MODIFY | Offen: zwei neue Zeilen (`PAULA_ANTWORT_AN`, `PAULA_SICHERUNG_MELDEN`) |
| `betrieb/paula-sichern.service`, `betrieb/paula-sichern.timer` | MODIFY | Offen, soweit für Betriebspunkt 4 nötig (Zeit der Sicherung) |
| `requirements-betrieb.txt` | CREATE | Offen: `aiohttp`, `cryptography` und deren Abhängigkeiten, feste Versionen |
| `requirements.txt`, `requirements.in` | MODIFY | Offen: `-r requirements-betrieb.txt` plus Testwerkzeuge, dazu `axe-playwright-python` |
| `.github/workflows/tests.yml` | MODIFY | Offen: Firefox für Playwright installieren |
| `tests/test_oberflaeche.py` | MODIFY | Offen: Karten-Markup (`press("Enter")` auf `.cb`, Klicks auf `.cb` statt Kartenmitte), neue Prüfungen je Befund |
| `tests/test_regeln.py`, `tests/test_dienst.py`, `tests/test_konnektor.py` | MODIFY | Offen: Emoji-Regel (Nachtrag 11) |
| `tests/test_auslieferung.py` | MODIFY | Offen: Reply-To, `schluessel`, `melden`, schlanke Liste, nginx-Vorlagen |
| `docs/betrieb.md`, `docs/umsetzung.md`, `docs/design.md` | MODIFY | Offen: 9 Korrekturen, Stand, geänderte Regeln |

### Estimated Changes

- Files: rund 27
- LoC: etwa +600 offen (Code rund 250, Tests rund 230, Betrieb und Doku rund 120) zusätzlich zu den rund 270 vorhandenen Zeilen

### Out of Scope

Alles, was das Issue unter „Nicht geprüft“ nennt: Querformat auf iOS, Start vom Home-Bildschirm, Netzausfall auf iOS, Android, der Konnektor in der Claude-App. Der Konnektor war unauffällig und bleibt unverändert. Verworfen (Entscheidung des Product Owners): Umbruch der Tage in Zeilen statt seitlichem Blättern.

## Implementation Details

### Ursachen

- Befund 3 und 4: iOS-Safari gibt `input[type=date|time]` eine eigene Mindestbreite und rechnet Innenabstand und Rahmen zu `width:100%` dazu. Abhilfe: eigenes Aussehen abschalten, `box-sizing:border-box`, `min-width:0`, `max-width:100%`, dieselbe Höhe wie die übrigen Felder (`.in`, mindestens 44 px).
- Befund 5: iOS-Safari zoomt beim Antippen von Feldern unter 16 px Schrift hinein und bleibt gezoomt. Abhilfe: alle Eingabefelder mindestens 16 px (`1rem`).
- Befund 6: Trifft eine Antwort des Dienstes zwischen Drücken und Loslassen ein, tauscht das Neuzeichnen die Karte aus und der Klick geht verloren. Zusätzlich kann eine vor dem Haken losgeschickte Abfrage ihn kurz zurücknehmen. Abhilfe: kein Neuzeichnen während eines Tipps; ältere Antworten verwerfen (`mindestStand`; der Dienst liefert `stand` bei schreibenden Aufrufen und zählt monoton, daher tragfähig).
- Befund 1 und 2: Am Desktop teilen sich alle Spalten die Breite ohne Mindestbreite.

### Kleinere Befunde (7, 10, 12, 13)

- Befund 7: `--muted` ist auf `--col` und in der vergangenen Spalte (Opazität auf dem Text) zu hell bzw. im Dunkelmodus zu dunkel. Abhilfe: `--muted` in beiden Farbschemata so wählen, dass es auf `--surface`, `--bg` und `--col` mindestens 4,5:1 erreicht; die vergangene Spalte dämpft den Hintergrund, nicht den Text.
- Befund 10: Schriftgrößen standen in festen px; sie stehen in rem, damit die Textvergrößerung des Browsers greift.
- Befund 12: Die Namensknöpfe in „Wer bist du?“ brechen lange Namen um (`overflow-wrap:anywhere`, `min-width:0`).
- Befund 13: Die Spalte des Tag-Felds trägt `.fld.breit` mit einer Grundbreite von 230 px und bricht am kleinen Handy in eine eigene Zeile um.

### Zeitraum-Ansicht (Befund 1/2, Entscheidung des Product Owners)

- Jede Tagesspalte mindestens 240 px breit, auf allen Breiten. Passen nicht alle nebeneinander, rollt die Reihe seitlich und rastet ein.
- Ab 640 px stehen in der Kopfzeile drei Knöpfe „‹“, „Heute“, „›“, je 44 px hoch, sichtbar nur, wenn die Reihe überläuft.
- Die Pfeile blättern um rund 80 % der sichtbaren Breite; „Heute“ stellt die heutige Spalte nach vorn. Beim Öffnen steht „Heute“ vorn.
- Kurze Events sehen aus wie bisher: Die Spalten teilen sich die Breite.

### Tipp-Sperre

Während ein Finger oder die Maustaste auf dem Plan liegt (`gedrueckt`), wird nicht neu gezeichnet; das Neuzeichnen wird nachgeholt. Freigabe im Normalfall bei `pointerup`. Notausstieg, falls es ausbleibt: `pointercancel`, `contextmenu`, `blur`, `visibilitychange`, spätestens nach 3 s (fünf Auslöser). Vorarbeit kennt bisher nur `pointerup`, `pointercancel`, `dragend`.

### Karte (Befund 8) und Firefox

Die Karte besteht aus zwei Knöpfen: `.chk` (Haken) und `.cb` (Inhalt öffnen), keine verschachtelten Bedienelemente; der Name des Knopfs enthält den sichtbaren Text (WCAG 2.5.3). Ein Ziehen, das auf einem `<button>` in einem `draggable`-Element beginnt, startet in Firefox womöglich nicht. Das wird vor der weiteren Umsetzung mit Playwright-Firefox geprüft. Schlägt es fehl, gilt der Rückfall: Es bleibt bei genau zwei Knöpfen, `.chk` und `.cb`; `.cb` umfasst dann aber nur noch den Titel, und der übrige Inhalt der Karte ist ein Element ohne Knopf-Rolle, das per Klick-Delegation dasselbe öffnet. So entstehen keine verschachtelten Bedienelemente, und das Ziehen kann außerhalb des Titels beginnen. Der Firefox-Test hält das Ergebnis fest.

### Tippfläche des Hakens (Befund 9)

`.chk::after{inset:-10px}` ragt in Titel und Nachbarkarte (Abstand 7 px). Die Tippfläche wird auf die Karte begrenzt: oben und unten höchstens der Innenabstand der Karte, und sie bleibt mindestens 44 px × 44 px. Dafür ist jede Karte mindestens 44 px hoch.

### Titel im Kopf (Befund 11)

Bis zu zwei Zeilen; kurze Titel einzeilig und so groß wie bisher, ein umbrechender Titel etwas kleiner, nach zwei Zeilen gekürzt (`line-clamp:2`).

### Frist (Befund 14 und 15)

Ein „×“ neben „Spätestens bis“ (Tippfläche 44 px) ist nur sichtbar, wenn eine Frist eingetragen ist, und leert sie. Liegt die Frist nach dem letzten Tag des Events, wird sie auf den letzten Tag gesetzt und eine Meldung zeigt das an.

### Frist nach dem letzten Tag (Befund 15, Entscheidung des Product Owners vom 5.12.2026)

Den Kalender des Datumsfelds zeichnet iOS selbst; das Ausgrauen der Tage nach dem letzten Event-Tag lässt sich von der Seite aus nicht erzwingen. Entschieden ist deshalb: Eine zu späte Frist wird auf den letzten Tag gesetzt, mit der Meldung „Die Frist kann höchstens am letzten Tag des Events liegen ({datum}).“

### Event löschen (Nachtrag 10, Entscheidung des Product Owners nach Entwurf)

- In den Einstellungen steht unter „Dieses Event“ als letzter Punkt (nach „Zusatzfelder“) ein eigener Punkt „Event löschen“, rot abgesetzt. Kleine Zeile darunter: für den Anleger „Alle Einträge verschwinden, für alle“, für alle anderen „Das kann nur {name}“ bzw. bei einem Event ohne Anleger „Das kann nur der Admin“.
- Ein Tipp auf den Punkt löscht nichts, sondern öffnet die Seite „Event löschen“: Titel des Events, Zeitraum, für den Anleger zusätzlich Zahl der Personen und Einträge, der Text „Mit dem Event verschwinden alle Einträge, für alle Beteiligten. Der Link und das Kalender-Abo funktionieren danach nicht mehr. Das lässt sich nicht rückgängig machen.“, darunter der Knopf „Event löschen“ und „Zurück“.
- Erst der zweite Tipp löscht (wie bisher): Nach dem ersten Tipp heißt der Knopf „Wirklich löschen? Noch einmal tippen“. Nach dem Löschen öffnet die App wie bisher das nächste gemerkte Event oder lädt neu.
- Wer das Event nicht angelegt hat, sieht auf der Seite statt des Knopfs den Hinweis, wer es löschen kann („Dieses Event kann nur {name} löschen; … hat es angelegt.“ bzw. der Admin), und „Zurück“.
- Die Knöpfe stehen direkt unter dem Text oben im Fenster, damit sie am iPhone nicht unter der Safari-Leiste liegen. Der bisherige Verweis „Event löschen“ am Ende von „Titel und Zeitraum“ entfällt.
- Der Dienst bleibt unverändert: Löschen darf weiter nur der Anleger (bzw. der Admin über seinen Zugang).

### Eigenes Emoji (Nachtrag 11, Entscheidung des Product Owners nach Entwurf)

- **Regel im Dienst** (`regeln.emoji_lesen`, für `emoji` bei Einträgen und Arten, Web-Schnittstelle und Konnektor): erlaubt ist leer oder genau ein Emoji, also ein einzelnes sichtbares Zeichen (Graphem). Dazu zählen auch zusammengesetzte Emojis: mit Variantenzeichen (❤️), Hautton, Verbindungszeichen (👨‍👩‍👧‍👦), Flaggen aus zwei Regionalzeichen (🇦🇹), Flaggen mit Kennzeichen-Folge und Tastenzeichen (1️⃣). Abgelehnt werden Text („x“), mehrere Emojis und Emoji plus Text, mit einer Meldung aus dem Textkatalog. Umsetzung ohne neue Bibliothek im Betrieb: eigene Prüfung der Bauform (Grundzeichen aus den Emoji-Bereichen von Unicode, optional Variantenzeichen U+FE0F und Hautton, beliebig oft mit U+200D verbunden; Sonderformen Regionalzeichen-Paar, Tastenzeichen, Kennzeichen-Folge), Obergrenze weiter 16 Zeichen.
- Gespeicherte Werte, die der Regel nicht genügen, bleiben unangetastet; geprüft wird nur, wenn `emoji` neu gesetzt wird.
- Die Beschreibung der Angabe `emoji` im Konnektor sagt in beiden Sprachen, dass genau ein Emoji erwartet wird.
- **App:** Im Emoji-Fenster (Eintrag bearbeiten und Arten in den Einstellungen) steht oben ein Feld „Eigenes Emoji“ mit dem Hinweis „Hier tippen und auf der Emoji-Tastatur eins aussuchen.“ Eine gültige Eingabe wird als Emoji übernommen; bei ungültiger Eingabe erscheint „Bitte genau ein Emoji eingeben, keinen Text.“ und nichts wird übernommen. Die App prüft mit derselben Bauform (Graphem-Zerlegung des Browsers); maßgeblich bleibt der Dienst. Eine Webseite kann die Emoji-Tastatur nicht selbst aufklappen; das Feld ist ein gewöhnliches Textfeld (Schrift mindestens 16 px, 44 px hoch).
- Die feste Auswahl wächst von 24 auf 48: die bisherigen 24, dazu 🎈 🎆 🍰 🍕 🍝 🥘 🍷 🍺 🧃 🧊 🔥 🏕️ 🏖️ 🏔️ 🚲 ✈️ 🚌 🧳 🛏️ 🧺 🐕 👶 💶 📞. Ein frei gesetztes Emoji, das nicht in der Auswahl steht, bleibt erhalten und wird auf dem Knopf angezeigt.

### Betrieb (Kommentar des Besitzers im Issue, 9 Korrekturen)

1. Brevo-SMTP-Zugang in der Anleitung: Der SMTP-Schlüssel ist nicht der API-Schlüssel und lässt sich nur in der Brevo-Oberfläche erzeugen; der SMTP-Login steht in der API unter `/v3/account` → `relay.data.userName`; unter „Autorisierte IPs“ muss die IPv4-Adresse des Servers stehen (IPv6 allein reicht nicht, der Versand scheitert sonst mit `525 Unauthorized IP address`).
2. Antwortadresse: Einstellung `PAULA_ANTWORT_AN` setzt den Kopf `Reply-To`; ohne Angabe kein Kopf.
3. Schlüssel erzeugen ohne Ausgabe: `python -m paula schluessel <datei>`. `einrichten.ERZEUGER` ordnet `PAULA_BETREIBER_SCHLUESSEL` und `PAULA_PUSH_SCHLUESSEL` je einen Erzeuger zu. `schluessel_eintragen(pfad)` füllt nur leere Zeilen `NAME=` (vorhandene Werte bleiben unangetastet), schreibt über eine Nachbardatei mit Rechten 600 und `os.replace`, behält Rechte und Besitzer der Datei und gibt nur Namen aus, nie Werte. Fehlt die Datei oder eine der Zeilen, bricht der Befehl mit einer Meldung aus dem Textkatalog ab, ohne etwas zu ändern.
4. Sicherungszeit: Das Server-Backup löst die Paula-Sicherung vorher selbst aus (`systemctl start paula-sichern`, wartet bis fertig), statt dass sich zwei feste Uhrzeiten zufällig überlappen; der Timer bleibt als Absicherung.
5. nginx: `limit_req_zone` kommt in eine eigene Datei `betrieb/nginx-paula-zone.conf` für `conf.d/`; die Seitendatei wird nach der Adresse benannt (`<ADRESSE>`), nicht „paula“.
6. Schlanke `requirements-betrieb.txt` (nur aiohttp, cryptography und Abhängigkeiten, feste Versionen); der Server installiert nur sie, nicht Playwright oder axe.
7. Überwachung: Der Uptime-Monitor prüft `/api/gesundheit`. Die Sicherung ruft nach Erfolg die Adresse `PAULA_SICHERUNG_MELDEN` auf (`https://`, sonst Abbruch mit Meldung) und nur dann; bei Fehlschlag der Sicherung erfolgt kein Aufruf.
8. Besitzer von `<ORDNER>` und `software/` so setzen, dass `git pull` als Benutzer `paula` funktioniert.
9. Anleger für den Mail-Test: Ein auf `/admin` angelegtes Event hat keinen Anleger, „Titel und Zeitraum“ mit E-Mail-Adresse gibt es aber nur für den Anleger. Die Anleitung sagt, wie man den Anleger setzt: Werkzeug `event_aendern` des Betreiber-Konnektors mit `anleger` oder `PATCH /api/betreiber/events/<id>` mit `anleger`.

## Expected Behavior

- **Input:** Bedienung der Oberfläche in Handy-, Tablet-, Desktop-Breite (iOS-Safari, Chromium, Firefox); Betriebsbefehle `schluessel` und `sichern`.
- **Output:** Felder, Karten, Zeitraum und Kopfzeile verhalten sich wie unter Acceptance Criteria; Betriebsbefehle verändern nur, was dort steht.
- **Side effects:** `schluessel` verändert die Einstellungsdatei (nur leere Zeilen); `sichern` ruft bei Erfolg die konfigurierte Überwachungsadresse auf.

## Known Limitations

- Echtes iOS-Safari lässt sich im Repo nicht automatisch prüfen (siehe „Abnahme außerhalb der Tests“); die Tests prüfen dort die Ursache.
- Das Verhalten des Ziehens in Firefox ist vor der Umsetzung zu belegen; der Rückfall ist beschrieben.
- Die Prüfung mit axe deckt nur das ab, was automatisch erkennbar ist.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jedes Acceptance Criterion unten (außer AC-31, dort Abnahme von Hand) ist durch einen automatischen Test belegt
- [ ] Der Product Owner die Instanz mit der neuen Version öffnet: Das lange Event lässt sich seitlich blättern, am iPhone zoomt nichts hängen, Datum- und Uhrzeitfelder passen, ein Haken geht nicht verloren
- [ ] Die Betriebsanleitung lässt sich ohne Nachfragen von oben nach unten abarbeiten
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

Testdateien: `O` = `tests/test_oberflaeche.py` (Playwright Chromium, Handy 390 px, Tablet 820 px, Desktop 1440 px, erfundene Daten aus `tests/beispiel.py`); `A` = `tests/test_auslieferung.py`.

- **AC-1 (Befund 1/2):** Given ein Event mit 16 Tagen und ein Event mit 7 Tagen plus vergangenen Tagen in der Zeitraum-Ansicht / When die Seite in 390, 820 und 1440 px Breite geöffnet wird / Then ist jede Tagesspalte mindestens 240 px breit, die Reihe rollt seitlich und jede Spalte rastet ein (`scroll-snap`), auch bei 1440 px.
  - Test: `O::test_zeitraum_spalten_mindestens_240px_auf_allen_breiten`
- **AC-2 (Befund 1/2):** Given ein überlaufendes Event bei mindestens 640 px / When die Kopfzeile gezeichnet ist / Then stehen dort drei Knöpfe „‹“, „Heute“, „›“, je 44 px hoch; Given ein kurzes Event oder eine Breite unter 640 px / Then sind sie nicht sichtbar.
  - Test: `O::test_zeitraum_knoepfe_nur_bei_ueberlauf_und_ab_640px`
- **AC-3 (Befund 1/2):** Given ein überlaufendes Event / When „›“ gedrückt wird / Then verschiebt sich die Reihe um 80 % der sichtbaren Breite (Toleranz eine Spalte durch Einrasten), „‹“ entsprechend zurück, „Heute“ stellt die heutige Spalte an den linken Rand, und beim Öffnen steht „Heute“ vorn.
  - Test: `O::test_zeitraum_pfeile_blaettern_und_heute_steht_vorn`
- **AC-4 (Befund 1/2):** Given ein kurzes Event (Spalten passen nebeneinander) / When es bei 1440 px geöffnet wird / Then teilen sich die Spalten die Breite wie bisher und die Reihe rollt nicht.
  - Test: `O::test_zeitraum_kurzes_event_teilt_die_breite`
- **AC-5 (Befund 3):** Given das Formular mit `#e-uhr` und „Dauer“ / When die CSS geprüft wird / Then haben `input[type=date]` und `input[type=time]` kein eigenes Systemaussehen (`appearance:none`), `box-sizing:border-box`, `min-width:0`, `max-width:100%` und dieselbe Höhe wie ein Textfeld daneben (`.in`, mindestens 44 px); im Browser überlappt `#e-uhr` „Dauer“ nicht und ist nicht breiter als seine Spalte.
  - Test: `O::test_datum_und_uhrzeitfelder_regeln_und_breite` (Regel-Prüfung der CSS und Breitenmessung)
- **AC-6 (Befund 4):** Given die Datumsfelder `#e-frist`, `#ev-a`, `#ev-b` und im Admin `#erster`, `#letzter` / When geöffnet / Then ist keines breiter als sein Eltern-Element (gemessen bei 390 px) und die Regel aus AC-5 gilt für alle.
  - Test: `O::test_datumsfelder_nicht_breiter_als_eltern`
- **AC-7 (Befund 5):** Given alle Eingabefelder (`#email`, `.quick`, `#neuText`, `#neuName`, `#ev-t`, alle `input`, `select`, `textarea`) / When ihre berechnete Schriftgröße gelesen wird / Then ist sie mindestens 16 px.
  - Test: `O::test_eingabefelder_mindestens_16px`
- **AC-8 (Befund 6):** Given ein Haken wird gedrückt und zwischen Drücken und Loslassen trifft eine Antwort des Dienstes ein / When losgelassen wird / Then wird der Haken gesetzt und bleibt gesetzt (Karte wurde nicht ausgetauscht); das Neuzeichnen wird danach nachgeholt.
  - Test: `O::test_haken_tipp_geht_bei_antwort_dazwischen_nicht_verloren`
- **AC-9 (Befund 6):** Given ein Tipp ohne `pointerup` / When `pointercancel`, `contextmenu`, `blur` oder `visibilitychange` eintritt, oder 3 s vergehen / Then ist die Sperre gelöst und der Plan zeichnet wieder (je Auslöser ein Fall).
  - Test: `O::test_tipp_sperre_loest_sich_bei_notausstieg` (parametrisiert über alle fünf Auslöser)
- **AC-10 (Befund 6):** Given eine Antwort mit einem `stand`, der kleiner ist als der Stand nach der letzten eigenen Änderung / When sie eintrifft / Then wird sie verworfen und der Haken bleibt gesetzt.
  - Test: `O::test_veraltete_antwort_nimmt_haken_nicht_zurueck`
- **AC-11 (Befund 7):** Given Plan, Tag-Ansicht, vergangene Spalte, erledigte Karte, Frist-Hinweis, Gruppenkopf, Fortschritt / When axe mit der Regel `color-contrast` läuft, einmal hell, einmal dunkel (`prefers-color-scheme`) / Then gibt es keinen Verstoß; betroffene Stellen sind `.tm` in vergangener Spalte, `.done .ct`, `.duehint span`, `.grp`, `.prog`. Der Text steht dabei ohne Opazität (`.col.past`).
  - Test: `O::test_kontrast_hell_und_dunkel_mit_axe`
- **AC-12 (Befund 8):** Given eine Karte / When axe läuft / Then gibt es keinen Verstoß gegen `nested-interactive`; die Karte enthält genau zwei Knöpfe (`.chk`, `.cb`; `.cb` umfasst den Inhalt, im Rückfall nur den Titel), und der zugängliche Name von `.cb` enthält den sichtbaren Text (WCAG 2.5.3).
  - Test: `O::test_karte_zwei_knoepfe_ohne_verschachtelung_mit_axe`
- **AC-13 (Befund 8):** Given eine Karte in Firefox / When sie mit der Maus gezogen wird, beginnend auf dem Inhalt / Then startet das Ziehen und ändert die Position. Gelingt das mit `.cb` über dem ganzen Inhalt nicht, wird der Rückfall aus „Implementation Details“ gebaut; der Test zieht dann am Inhalt außerhalb des Titels und muss damit bestehen. AC-12 gilt in beiden Fällen.
  - Test: `O::test_karte_ziehen_in_firefox` (Playwright Firefox)
- **AC-14 (Befund 9):** Given `#fBtn`, `#meBtn`, `.x`, `.chk`, `#vSpan` / When die Größe der Tippfläche gemessen wird (Element samt Erweiterung) / Then ist sie mindestens 44 px × 44 px.
  - Test: `O::test_tippziele_mindestens_44px`
- **AC-15 (Befund 9):** Given zwei untereinander stehende Karten / When die Tippfläche des Hakens der oberen gemessen wird / Then reicht sie nicht in die Fläche der Nachbarkarte und nicht über die Karte hinaus (oben und unten höchstens der Innenabstand); ein Tipp auf die Mitte der Nachbarkarte trifft deren `.cb`.
  - Test: `O::test_haken_tippflaeche_bleibt_auf_der_karte`
- **AC-16 (Befund 10):** Given `app.css` / When geprüft wird / Then steht keine Schriftgröße in `px` (alle `font-size` in `rem` oder `em`; einzige Ausnahme ist die Untergrenze `max(16px,1rem)` der Eingabefelder aus AC-7); bei vergrößerter Grundschrift (200 %) skaliert die sichtbare Schrift mit.
  - Test: `O::test_schriftgroessen_in_rem`
- **AC-17 (Befund 11):** Given die Kopfzeile bei 390 px / When der Titel kurz ist / Then ist er einzeilig und in der bisherigen Größe; When er lang ist, Then umbricht er in höchstens zwei Zeilen, ist etwas kleiner und wird nach der zweiten Zeile gekürzt (`line-clamp:2`).
  - Test: `O::test_titel_im_kopf_am_handy_ein_oder_zwei_zeilen`
- **AC-18 (Befund 12):** Given ein sehr langer Name ohne Leerzeichen / When „Wer bist du?“ angezeigt wird / Then läuft er nicht über den Rand (`scrollWidth` der Zeile höchstens `clientWidth`).
  - Test: `O::test_langer_name_laeuft_nicht_ueber`
- **AC-19 (Befund 13):** Given `#e-tag` bei 375 px Breite / When das Formular offen ist / Then steht das Feld allein in seiner Zeile und nimmt deren volle Breite ein (die Spalte `.fld.breit` bricht um, statt sich die Zeile zu teilen); ab Tablet-Breite steht es wie bisher neben dem Nachbarfeld.
  - Test: `O::test_e_tag_volle_breite_am_kleinen_handy`
- **AC-20 (Befund 14):** Given das Formular „Spätestens bis“ / When keine Frist eingetragen ist / Then ist das „×“ verborgen; When eine Frist eingetragen ist, Then ist es sichtbar, mindestens 44 px × 44 px groß, hat einen Namen aus dem Textkatalog, und ein Tipp leert das Feld und verbirgt das „×“ wieder.
  - Test: `O::test_frist_x_sichtbar_nur_mit_frist_und_leert`
- **AC-21 (Befund 15):** Given ein Event bis zum 20. eines Monats / When eine Frist nach dem 20. gewählt wird / Then wird sie auf den 20. gesetzt und eine Meldung erscheint; eine Frist am oder vor dem letzten Tag bleibt unverändert und es erscheint keine Meldung.
  - Test: `O::test_frist_nach_letztem_tag_wird_begrenzt`
- **AC-32 (Nachtrag 10):** Given die Einstellungen / When sie geöffnet sind / Then steht unter „Dieses Event“ als letzter Punkt „Event löschen“; als Anleger mit der Zeile „Alle Einträge verschwinden, für alle“, als andere Person mit dem Namen des Anlegers, bei einem Event ohne Anleger mit dem Hinweis auf den Admin. In „Titel und Zeitraum“ gibt es keinen Lösch-Verweis mehr.
  - Test: `O::test_einstellungen_zeigen_event_loeschen_als_eigenen_punkt`
- **AC-33 (Nachtrag 10):** Given der Anleger auf der Seite „Event löschen“ / When er den Knopf einmal tippt / Then ist nichts gelöscht und der Knopf fragt nach; When er ein zweites Mal tippt, Then ist das Event gelöscht und die App öffnet das nächste gemerkte Event oder lädt neu. „Zurück“ nach dem ersten Tipp löscht nichts.
  - Test: `O::test_event_loeschen_erst_beim_zweiten_tipp`
- **AC-34 (Nachtrag 10):** Given eine Person, die das Event nicht angelegt hat / When sie die Seite „Event löschen“ öffnet / Then gibt es keinen Lösch-Knopf, sondern den Hinweis mit dem Namen des Anlegers; bei einem Event ohne Anleger (vom Admin angelegt) sieht jede Person den Hinweis auf den Admin und keinen Lösch-Knopf; das Event besteht weiter.
  - Test: `O::test_event_loeschen_fuer_andere_nur_hinweis`
- **AC-35 (Nachtrag 10):** Given ein Handy mit 390 px × 664 px sichtbarer Fläche / When die Seite „Event löschen“ offen ist / Then liegen der Lösch-Knopf und „Zurück“ vollständig im sichtbaren Bereich, ohne zu rollen, und sind mindestens 44 px hoch.
  - Test: `O::test_event_loeschen_knoepfe_im_sichtbaren_bereich`
- **AC-36 (Nachtrag 11):** Given die Regel für `emoji` / When ein Wert gesetzt wird / Then werden leer, 🦒, 🏔️, ❤️, 👨‍👩‍👧‍👦, 🇦🇹 und 1️⃣ angenommen und „x“, „ab“, „🎉🎉“ und „🎉x“ mit der Meldung aus dem Katalog abgelehnt; das gilt für Einträge und Arten, über die Web-Schnittstelle und über den Konnektor. Ein vorhandener, nicht regelgerechter Wert bleibt bei einer Änderung anderer Felder erhalten.
  - Test: `tests/test_regeln.py::test_emoji_genau_eines`, `tests/test_dienst.py::test_emoji_wird_geprueft`, `tests/test_konnektor.py::test_emoji_wird_geprueft`
- **AC-37 (Nachtrag 11):** Given das Emoji-Fenster im Formular „Eintrag bearbeiten“ und bei den Arten / When im Feld „Eigenes Emoji“ 🦒 eingegeben wird / Then zeigt der Emoji-Knopf 🦒 und nach dem Speichern trägt der Eintrag bzw. die Art dieses Emoji; When „x“ eingegeben wird, Then erscheint die Meldung, und das bisherige Emoji bleibt. Das Feld hat ein Label aus dem Textkatalog, Schrift mindestens 16 px und ist mindestens 44 px hoch.
  - Test: `O::test_eigenes_emoji_eingeben_im_eintrag_und_bei_arten`
- **AC-38 (Nachtrag 11):** Given das Emoji-Fenster / When es offen ist / Then bietet es 48 Emojis an (die bisherigen 24 und die 24 neuen aus „Implementation Details“), jedes mit mindestens 44 px Tippfläche; ein gespeichertes Emoji außerhalb der Auswahl wird auf dem Knopf angezeigt und bleibt beim Speichern erhalten.
  - Test: `O::test_emoji_auswahl_hat_48_und_behaelt_freies_emoji`
- **AC-22 (Texte und CSP):** Given die Kataloge `texte_de.py` und `texte_en.py` und das erzeugte HTML / When geprüft wird / Then haben beide Kataloge dieselben Schlüssel (auch die neuen), und im erzeugten HTML und in `index.html` steht kein `style="…"`-Attribut.
  - Test: `A::test_seiten_laden_nichts_fremdes_und_kennen_ihre_texte` (erweitert) und `tests/test_regeln.py::test_kataloge_haben_dieselben_schluessel` (vorhanden)
- **AC-23 (Betrieb 2):** Given `PAULA_ANTWORT_AN` ist gesetzt / When eine Mail gebaut wird / Then trägt sie den Kopf `Reply-To` mit dieser Adresse; ohne Einstellung gibt es keinen `Reply-To`-Kopf.
  - Test: `A::test_mail_reply_to_aus_einstellung`
- **AC-24 (Betrieb 3):** Given eine Einstellungsdatei mit leeren Zeilen `PAULA_BETREIBER_SCHLUESSEL=` und `PAULA_PUSH_SCHLUESSEL=` / When `schluessel_eintragen(pfad)` läuft / Then sind beide Zeilen gefüllt, die Rechte (600) und der Besitzer der Datei bleiben, die Ausgabe nennt nur die Namen und enthält keinen Wert, bereits gefüllte Zeilen bleiben unverändert (zweiter Lauf ändert nichts). Fehlt die Datei oder eine Zeile, bricht der Befehl ab und die Datei bleibt byte-gleich. Der Befehl `python -m paula schluessel <datei>` ruft diese Funktion auf.
  - Test: `A::test_schluessel_eintragen_ohne_ausgabe_der_werte`, `A::test_schluessel_eintragen_bricht_bei_fehlender_datei_oder_zeile_ab`, `A::test_schluessel_befehl_in_main`
- **AC-25 (Betrieb 7):** Given `PAULA_SICHERUNG_MELDEN` ist gesetzt / When die Sicherung gelingt / Then wird die Adresse einmal aufgerufen; When die Sicherung scheitert (Datei fehlt, Prüfung nicht „ok“), Then wird sie nicht aufgerufen; eine Adresse ohne `https://` bricht mit der Meldung aus dem Katalog ab; ohne Einstellung geschieht nichts.
  - Test: `A::test_sicherung_meldet_nur_bei_erfolg`
- **AC-26 (Betrieb 5):** Given die Vorlagen in `betrieb/` / When sie gelesen werden / Then enthält `nginx-paula-zone.conf` beide `limit_req_zone` und `nginx-paula.conf` keine; jedes in `nginx-paula.conf` verwendete `zone=` ist in der Zonendatei definiert; die Anleitung nennt `conf.d/` für die Zonendatei und die Adresse als Namen der Seitendatei.
  - Test: `A::test_nginx_vorlagen_zone_getrennt`
- **AC-27 (Betrieb 6):** Given `requirements-betrieb.txt` / When gelesen / Then enthält sie `aiohttp` und `cryptography` mit festen Versionen (`==`) und keines der Testwerkzeuge (`playwright`, `pytest`, `axe-playwright-python`); `requirements.txt` bindet sie mit `-r requirements-betrieb.txt` ein und fügt die Testwerkzeuge hinzu.
  - Test: `A::test_schlanke_abhaengigkeitsliste`
- **AC-28 (Betrieb 1 bis 9, Doku):** Given `docs/betrieb.md` / When gelesen wird / Then sind alle 9 Korrekturen eingearbeitet: (1) Brevo mit SMTP-Schlüssel, Login und autorisierter IPv4; (2) `PAULA_ANTWORT_AN`; (3) Befehl `schluessel` statt Schlüssel im Klartext; (4) Server-Backup löst `paula-sichern` vorher aus; (5) nginx-Zonendatei in `conf.d/`, Seitendatei nach Adresse; (6) `requirements-betrieb.txt` statt `requirements.txt` beim Einrichten und Aktualisieren; (7) Uptime auf `/api/gesundheit` und `PAULA_SICHERUNG_MELDEN`; (8) Besitzer von `<ORDNER>` und `software/`; (9) Anleger für den Mail-Test. Die Datei enthält keine echte Adresse, keinen echten Schlüssel und keine Pfade außerhalb der Platzhalter. `betrieb/einstellungen.beispiel` führt die zwei neuen Einstellungen.
  - Test: `A::test_betriebsanleitung_nennt_alle_korrekturen` (prüft Stichworte, die Platzhalter-Regel und die Einstellungs-Vorlage)
- **AC-29 (Doku):** Given `docs/umsetzung.md` und `docs/design.md` / When gelesen / Then beschreibt `umsetzung.md` den Stand dieser Runde (Befunde, Nachträge, neue Einstellungen, Befehl `schluessel`, Prüfwerkzeuge axe und Firefox) und `design.md` die Zeitraum-Ansicht am Desktop (Mindestbreite 240 px, Pfeilknöpfe), die angepasste Farbtabelle (Kontrast), die Karte als zwei Knöpfe, den Punkt und die Seite „Event löschen“ und das Emoji-Fenster mit Feld und 48 Emojis.
  - Test: `A::test_doku_nachgezogen` (Stichwortprüfung)
- **AC-30 (Regression):** Given der gesamte Bestand / When `pytest` läuft / Then sind alle Tests grün, darunter die angepassten Karten-Tests (Enter auf `.cb`, Klicks auf `.cb`).
  - Test: `pytest tests/` (gesamt)
- **AC-31 (Abnahme außerhalb der Tests):** Given die neue Version / When die Abnahme nach dem folgenden Abschnitt durchgeführt ist / Then ist je Punkt ein Beleg im Pull Request vermerkt.
  - Test: keiner automatisch; Beleg von Hand (siehe nächster Abschnitt)

## Abnahme außerhalb der Tests

Echtes iOS-Safari lässt sich im Repo nicht automatisch prüfen. Dort prüfen die Tests die Ursache (AC-5, AC-6, AC-7, AC-19, AC-20: Regeln, gemessene Breiten, Schriftgröße). Vor dem Pull Request sind zusätzlich zu belegen:

1. Im iOS-Simulator (iPhone, Hochformat) mit erfundenen Beispieldaten: Befund 3 (`#e-uhr` überlappt „Dauer“ nicht und ist so hoch wie die Felder daneben), Befund 4 (alle Datumsfelder passen in die Spalte), Befund 5 (kein hängender Zoom beim Antippen von `#email`, `.quick`, `#neuText`, `#neuName`, `#ev-t`), Befund 13 (`#e-tag` volle Breite am kleinen Handy), Befund 14 („×“ erscheint nur mit Frist und leert sie), Nachtrag 10 (Lösch-Knopf und „Zurück“ liegen nicht unter der Safari-Leiste), Nachtrag 11 (ein Emoji von der Emoji-Tastatur, auch eine Flagge, wird übernommen).
2. Gegen die laufende Instanz nach dem Einspielen (vorher sichern: `systemctl start paula-sichern`): Zeitraum-Ansicht eines langen Events am Desktop mit Pfeilen und „Heute“, Haken tippen, Meldung der Sicherung beim nächsten Lauf, Gesundheitsprüfung (`/api/gesundheit`).
3. Als Beleg gelten Bildschirmfotos oder eine kurze Beschreibung im Pull Request mit erfundenen Daten, nie mit echten Events oder Namen.

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):

- `pytest tests/test_oberflaeche.py` mit Chromium in Handy-, Tablet- und Desktop-Breite, axe über `axe-playwright-python` (Regeln `nested-interactive` und `color-contrast`, hell und dunkel) und Firefox für den Zieh-Test.
- `pytest tests/test_regeln.py tests/test_dienst.py tests/test_konnektor.py` für die Emoji-Regel.
- `pytest tests/test_auslieferung.py` für Reply-To, `schluessel`, `melden`, Abhängigkeitslisten, nginx-Vorlagen und Doku-Stichworte.
- Reihenfolge der roten Tests (TDD RED): zuerst AC-24 und AC-25 (`paula/einrichten.py` fehlt noch), dann Karten-Markup, dann je Befund.
- GIVEN/WHEN/THEN je Test wie in den Acceptance Criteria; Testdaten nur aus `tests/beispiel.py`.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Fehlerbehebung und kleine Betriebserweiterungen innerhalb der bestehenden Architektur (Web-App, Textkatalog je Sprache, Einstellungen aus der Umgebung); die Entscheidung zur Zeitraum-Ansicht (seitlich blättern) fällt in die Gestaltung und steht in `docs/design.md`, nicht in eine Architekturentscheidung.

## Changelog

- 2026-12-05: Initial spec created
- 2026-12-06: Nachträge 10 (Event löschen) und 11 (eigenes Emoji) des Product Owners und seine Entscheidung zu Befund 15 aufgenommen
