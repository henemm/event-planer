# Kontext: Link eines Events ersetzen (Issue #84, Teil von Epic #72, PWA-10)

## Anliegen
Ein weitergegebener Link lässt sich nicht zurückziehen. Wer das Event angelegt hat, ersetzt ihn durch einen neuen:
vorher Rückfrage, danach wird der neue Link zum Weitergeben gezeigt. Der alte Link öffnet über keinen Weg mehr etwas,
kein Eintrag geht verloren, das Gerät der anlegenden Person läuft ohne Neuanmeldung weiter.

## Wege, die am alten Link hängen
| Weg | Heute | Zu entscheiden |
|---|---|---|
| Seite `/e/<s>`, API `/api/e/<s>/…`, Manifest, Symbol | `events.schluessel` | neuer Schlüssel; alter Weg antwortet 404 |
| Kalender-Abo je Person | `personen.kalender` | neu erzeugen |
| Claude-Verbindung | `verbindungen.schluessel`, `verbindungen.kalender` | ebenso; eine Verbindung kann an mehreren Events hängen |
| Mitteilungen | `geraete` je Person; `erinnern.py` baut den Link aus dem aktuellen Schlüssel | Geräte abmelden |
| Installierte App | `start_url` und `id` im Manifest = `/e/<s>` | Gerät der anlegenden Person braucht einen Weg zum neuen Link |
| Daten auf dem Gerät | `paula.<s>`, `paula.plan.<s>`, `paula.offen.<s>`, `paula.events`, `paula.zuletzt` | umziehen (vorgemerkte Haken behalten); fremde Geräte bei 404 leeren |
| „Link zuschicken“ | `events_zu_email`, `mail.link_mail` nehmen den aktuellen Schlüssel | hinterlegte Adresse zurücksetzen |
| Vorrat (`sw.js`) | Gerüst wird auch für alte Adresse bedient | API-404 muss zu leerer Seite mit Meldung führen |
| Konnektor | Werkzeugtexte nennen den Link des Events | nennen den neuen |

## Betroffene Stellen
`paula/speicher.py` (Schlüssel erneuern, `_nur_anleger`), `paula/dienst.py` (neue Route, Manifest), `paula/web/app.js`
(Einstellungen/Angaben des Events, Rückfrage `#frage`, `linkFeld`, `laden`/404, `eventVergessen`), `paula/web/sw.js`,
`paula/texte_de.py`, `paula/texte_en.py`, Änderungsnotiz und `tests/notizen_stand.json`.

## Befunde
- Das Ersetzen verlangt dieselbe Berechtigung wie das Löschen (entschieden, kein Umbau in diesem Ticket). Ein
  stärkerer Schutz ist ein eigener Teil von Epic #72.
- `app.js` vergisst ein Event bei 404 (`eventVergessen`), auch bei `f.status === 404` beim Start; der gemerkte Plan
  wird nur ohne Netz gezeigt.
- Mitteilungsabgleich (`geraetAbgleichen`) meldet das Gerät bei jedem Start neu an.

## Vorbilder
`buha` (Sperre je Anfrage), `unified-inbox-app` `entziehen` (Entzug beendet alle Sitzungen), `frieda-reist`
`_widerrufen` (Sitzungen, Token und Codes in einem Zug löschen): Entzug erfasst alles, was daraus entstanden ist.

## Tests
`tests/test_speicher.py`, `test_dienst.py`, `test_konnektor.py`, `test_kalender.py`, `test_erinnern.py`,
`test_oberflaeche.py` (Browser), `test_auslieferung.py`, `beispiel.py`.

## Analysis

**Art:** Feature, vollständiger Ablauf (Zugang und Unumkehrbares).

**Ansatz (nach Gegenprüfung):**
1. `speicher.link_ersetzen(event_id, person_id)`, nur anlegende Person, in einer Transaktion: neuer Event-Schlüssel;
   je Person des Events neuer Kalender-Schlüssel; jede Claude-Verbindung, an der eine Person des Events hängt, wird
   ganz aufgelöst (jede Person daran, auch in anderen Events, bekommt eine eigene neue); Geräte aller Personen des
   Events werden gelöscht; die hinterlegte E-Mail-Adresse wird entfernt.
2. `POST /api/e/{s}/link` liefert den neuen Schlüssel.
3. App: Knopf unter dem Link auf „Titel und Zeitraum“ (nur anlegende Person), Rückfrage im Fenster `#frage`; danach
   Gerätedaten samt vorgemerkter Haken auf den neuen Schlüssel umziehen, Weiterleitung alt→neu nur in diesem
   Gerätespeicher (greift vor dem ersten Abruf), echte Navigation, neuen Link zeigen. Offene Seiten mit altem Link
   laden bei 404 neu.
4. `erinnert_merken` verträgt ein inzwischen gelöschtes Gerät.
5. Kein Konnektor-Werkzeug (Ticket: „in der App“).

**Ergebnis der Gegenprüfung:** Nur die Schlüssel zu tauschen reicht nicht; zurückgesetzt wird alles, was zum alten
Link gehört.

**Bekannte Grenzen:**
- Gleiche Berechtigung wie beim Löschen.
- Nicht übertragene Haken auf Geräten anderer gehen mit dem alten Link verloren; ein Gerät ohne Netz behält seinen
  letzten Stand.
- Hat die installierte App einen eigenen Speicher und wurde im Browser ersetzt, wird sie mit dem neuen Link neu
  angelegt.

**Umfang:** rund 7 Dateien (davon 2 Textkataloge), unter 250 Zeilen App-Code.
