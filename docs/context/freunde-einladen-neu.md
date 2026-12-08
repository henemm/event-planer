# Kontext: Freunde einladen, offene Seite `/neu` (Issue #39)

## Auftrag

Entscheidung des Product Owners vom 8.12.2026 (Kommentar im Issue): **Variante B, offene Seite.** Unter der festen
Adresse `/neu` legt jede Person ohne den Admin ihr erstes Event an. Kein Einladungslink, Admin-Seite unverändert.
Wortlaute und Felder wie im Entwurf (Kommentar im Issue). Schritt 3 („Event steht“) nutzt das vorhandene Blatt der App
nach dem Anlegen. Ein Hinweis auf `/neu` auf „Link verloren?“ oder bei `GET /` ist **nicht** entschieden: nicht bauen.

## Betroffene Stellen

| Bereich | Datei | Was dort heute ist |
|---|---|---|
| Schnittstelle | `paula/dienst.py` | `link_seite`, `link_schicken` (Muster für Seite ohne Event, Bremse, `_herkunft` mit `X-Real-IP` nur von 127.0.0.1/::1), `_STATUS` (Fehlercode → HTTP), `app_bauen` (Routen, `BREMSEN`) |
| Bremse | `paula/mail.py` | `Bremse(anzahl, sekunden)`, nur im Speicher, `erlaubt()` zählt mit |
| Anlegen | `paula/speicher.py` | `event_anlegen(daten, _von)` (Titel, Zeitraum, Sprache, Standard-Arten, Personen; mit `_von` wird eine bestehende Person zum Anleger), `event_anlegen_durch` (E-Mail, `ich`), `_person_einfuegen` (ohne `verbindung_id` eigene Verbindung zu Claude), `_email` |
| Seiten ohne Event | `paula/web/link.html`, `link.js`, `seite.js`, `app.css` („Seiten ohne Event“) | Gerüst ohne Texte, Texte aus `/api/texte/<sprache>`, Sprache des Browsers |
| App nach dem Anlegen | `paula/web/app.js` `eventNeu()`, `eventAngelegt()`, `geradeAngelegt()` | Merkt `localStorage['paula.'+schluessel] = {ich}` und `sessionStorage['paula.neu'] = schluessel`, öffnet `/e/<schluessel>`; dort einmal „‹Titel› ist angelegt“ mit Link zum Weitergeben |
| Texte | `paula/texte_de.py`, `texte_en.py` | `app.link.*`, `app.events.*`, `fehler.*`; Präfix `app.neu.*` ist schon belegt (Hinweis „Neue Version“) |
| nginx | `betrieb/nginx-paula.conf`, `nginx-paula-zone.conf` | Zonen `paula_link` (10r/m) und `paula_api`; `location = /api/link` |
| Versions-Hinweis | `docs/umsetzung.md` „Pflicht bei jeder Auslieferung“, `tests/notizen_stand.json` | Jede Änderung an `paula/web/` oder App-Texten ändert `STAND_DER_APP` und braucht eine Notiz |
| Doku | `docs/produkt.md` Zeile 24 („Das allererste Event legt der Betreiber an“), `docs/umsetzung.md`, `docs/betrieb.md` | |

## Tests (Muster)

- `tests/test_auslieferung.py`: `test_seiten_ohne_event_mit_strengen_koepfen`, `test_seiten_laden_nichts_fremdes_und_kennen_ihre_texte`, Bremse von `/api/link`, `test_nginx_vorlagen_zone_getrennt` (Menge der Zonen fest).
- `tests/test_oberflaeche.py`: Fixture `ohne_event`, `test_link_erneut_schicken` (Playwright, de/en, kein seitliches Rollen).
- `tests/test_speicher.py`, `tests/test_dienst.py`.

## Risiken

- Offene Seite: jeder kann Events anlegen. Schutz nur durch Bremsen (3/Stunde je Herkunft, 30/Tag gesamt, dazu nginx).
  Bremsen im Speicher, Neustart setzt zurück (wie bei „Link verloren?“).
- Neue Dateien in `paula/web/` und neue App-Texte ändern `STAND_DER_APP`: Notiz im Versions-Hinweis wird Pflicht.
- Vertipper dürfen das Kontingent nicht aufbrauchen: zählen erst nach erfolgreichem Anlegen.

## Analysis

Art: Feature. Analyse direkt im Code (Kontext war schon vollständig, die Stellen sind klein und bekannt).

### Ansatz

1. **Speicher:** neue Methode `event_anlegen_offen(daten)` in `paula/speicher.py`: erlaubt `titel`, `erster_tag`,
   `letzter_tag`, `name`, `email`, `sprache`. Ruft `event_anlegen` (ohne `personen`, Sprache der Seite), fügt dann in
   derselben Schreibsperre bzw. direkt danach die erste Person mit eigener Verbindung ein, setzt `anleger` und
   optional `anleger_email` (über `_email`, leer erlaubt). Antwort wie `event_anlegen_durch`: Event plus `ich`.
   Ungültiger Name/Titel/Zeitraum/E-Mail → vorhandene Fehlercodes (400), **bevor** etwas geschrieben wird; damit das
   gelingt, Name und E-Mail vor dem Anlegen prüfen (`regeln.text_lesen`, `_email`) oder alles in einer Schreibsperre.
2. **Dienst:** `GET /neu` → `neu.html` mit `_SEITE_KOEPFE`; `POST /api/neu` → Sprache wie bei `/api/link`, Bremsen
   prüfen (ohne zu zählen), anlegen, erst bei Erfolg beide Bremsen zählen, 201 mit `{event}`. Neue Bremsen in
   `app[BREMSEN]`: `neu_herkunft` (3 je Stunde, Schlüssel `_herkunft`), `neu_gesamt` (30 je 24 h). Darüber
   `Fehler("zu_viele_events")` → 429 mit eigenem Wortlaut „Gerade zu viele neue Events. Bitte später noch einmal.“
   (der vorhandene `zu_viele` hat einen anderen Text). `mail.Bremse` bekommt eine Abfrage ohne Mitzählen
   (`frei(schluessel)`), damit Vertipper das Kontingent nicht verbrauchen.
3. **Seite:** `paula/web/neu.html` + `neu.js` nach dem Muster `link.html`/`link.js` (`seite.js`, „Seiten ohne Event“).
   Nach Erfolg: `localStorage['paula.'+schluessel] = {ich}`, `sessionStorage['paula.neu'] = schluessel`,
   `location.href = '/e/'+schluessel` → die App zeigt einmal das vorhandene Blatt „‹Titel› ist angelegt“ (Entscheidung
   PO: vorhandenes Blatt). „Letzter Tag“ übernimmt beim Leerlassen den ersten Tag (wie `eventNeu`).
4. **Texte:** `app.neu_event.*` (Präfix `app.neu.*` ist belegt) in de und en: Titel „Dein eigenes Event“, Einleitung,
   Feldnamen, E-Mail-Hinweis, Knopf; Fehlertext `fehler.zu_viele_events`.
5. **Versions-Hinweis:** Neue Dateien in `paula/web/` und neue `app.*`-Texte ändern `STAND_DER_APP` →
   Notiz Nr. 6 ist nach Projektregel Pflicht (Test erzwingt sie). Wortlaut in der Spec, Freigabe mit der Spec.
6. **nginx:** `location = /api/neu` mit der vorhandenen Zone `paula_link` (gleiche Art Anfrage: offen, selten);
   keine neue Zone, damit Vorlagen und `test_nginx_vorlagen_zone_getrennt` gleich bleiben. Auf dem Server einspielen.
7. **Doku:** `docs/produkt.md` (Zeile „Das allererste Event legt der Betreiber an“), `docs/umsetzung.md` (neuer
   Abschnitt), `docs/betrieb.md` (nginx-Ort).

### Nicht im Umfang

Hinweis auf `/neu` auf „Link verloren?“ oder bei `GET /` (nicht entschieden); Admin-Seite unverändert.

### Tests

- `test_speicher.py`: Anlegen offen (Person ist Anleger mit eigener Verbindung, Sprache, E-Mail optional, ungültige
  Eingaben schreiben nichts).
- `test_dienst.py`: `POST /api/neu` 201, 400 bei Unsinn ohne Zählen, 429 nach 3 je Herkunft und nach 30 gesamt,
  `X-Real-IP` nur von 127.0.0.1; `GET /neu` mit strengen Köpfen.
- `test_auslieferung.py`: neue Seite in den Listen „Seiten ohne Event“; nginx `location = /api/neu`.
- `test_oberflaeche.py`: Playwright de/en: Seite ausfüllen → App öffnet Event, Blatt „ist angelegt“ einmal, Person
  gewählt, kein seitliches Rollen; Bremsen-Meldung.

### Risiko

Mittel: offene, nicht angemeldete Schreibstelle. Gemindert durch zwei Bremsen im Dienst plus nginx; Daten bleiben
getrennt je Event (kein Zugriff auf Fremdes). Neustart setzt die Bremsen zurück (bekannt, wie bei „Link verloren?“).
