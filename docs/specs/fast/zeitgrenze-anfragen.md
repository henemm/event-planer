# Mini-Spec: Zeitgrenze für jede Anfrage (Issue #73, PWA-06)

## Problem

Die Web-App ruft den Dienst mit `fetch` ohne Zeitgrenze auf (`paula/web/app.js`: `api`, `texteLaden`, Abruf der
Version, Push-Schlüssel; `paula/web/seite.js`: `api`, `texteLaden`, `texteLadenMitWahl`). Bei schwachem Netz kann eine
Anfrage oder das Lesen ihres Inhalts beliebig lange hängen: die App wartet dann ohne jede Rückmeldung.

## Was ändert sich

- Ein kleiner Baustein `anfrage(pfad, optionen, lesen, grenze)` nach dem Vorbild `buha:src/belege/web/app.js#anfrage`,
  je einmal in `app.js` und `seite.js` (beide laden nichts voneinander). Er bricht nach 10 s ab, auch wenn die Köpfe
  schon da sind und nur der Inhalt hängt: Abbruch per `AbortController` und zusätzlich ein Wettlauf mit der Uhr, damit
  auch ein Lesen, das den Abbruch nicht bemerkt, endet.
- Alle `fetch`-Aufrufe beider Dateien laufen über diesen Baustein; Antworten werden innerhalb der Zeitgrenze gelesen.
- Eine abgelaufene Zeitgrenze wird behandelt wie ein Netzfehler: in der App die Zeile „Ohne Netz …“ und die
  vorhandene Meldung („Keine Verbindung. Bitte gleich noch einmal versuchen.“ bzw. „Ohne Netz geht nur Abhaken.“),
  auf den Seiten ohne Event die Meldung „Keine Verbindung …“. Kein neuer Wortlaut, daher kein Entwurf.
- Haken werden wie bisher mit festem Wert (`erledigt: true/false`) nachgetragen; ein abgebrochener Haken, der doch
  angekommen ist, schadet beim Wiederholen nicht.

## Was darf sich nicht ändern

- Verhalten bei schneller Antwort, Fehlerstatus (4xx/5xx) und echtem Netzausfall.
- Service Worker (`sw.js`): er bedient nur Dateien aus dem Vorrat; der Abbruch der Seite gilt auch für seine Abrufe.
- Kein sichtbarer Text, kein Textkatalog.

## Acceptance Criteria

- **AC-1:** GIVEN die App ist geladen / WHEN eine Änderung (Eintrag anlegen) gesendet wird und der Dienst gar nicht antwortet / THEN erscheint nach rund 10 s die Meldung „Ohne Netz geht nur Abhaken.“ und die Zeile „Ohne Netz“, ohne Fehler im Browser.
- **AC-2:** GIVEN die App ist geladen / WHEN der Dienst Köpfe schickt, der Inhalt der Antwort aber nie fertig wird / THEN endet die Anfrage ebenso nach rund 10 s mit derselben Meldung.
- **AC-3:** GIVEN die Seite „Event anlegen“ (/neu) / WHEN beim Senden der Dienst nicht antwortet / THEN zeigt sie nach rund 10 s „Keine Verbindung. Bitte gleich noch einmal versuchen.“ und bleibt bedienbar.
- **AC-4:** GIVEN eine Antwort kommt nach 9 s / WHEN die Zeitgrenze von 10 s gilt / THEN wird sie normal verarbeitet (kein Abbruch vor der Grenze).
- **AC-5:** Kein `fetch(` in `app.js` und `seite.js` außerhalb des Bausteins (Test über den Quelltext); alle bestehenden Tests bleiben grün.

## Scope

- `paula/web/app.js` (Baustein, 4 Aufrufe), `paula/web/seite.js` (Baustein, 3 Aufrufe), zusammen etwa 40 Zeilen.
- `tests/test_oberflaeche.py` (neue Browsertests mit Playwright-Uhr, damit kein echtes Warten nötig ist).
- `docs/umsetzung.md`: ein Absatz zur Zeitgrenze. Änderungsnotiz nur, falls das Projekt sie für unsichtbare Änderungen verlangt.

## Test Plan

- Browsertests zuerst rot: hängende Anfrage (Route ohne Antwort), hängender Inhalt (Antwort mit nie endendem Datenstrom),
  /neu ohne Antwort, Antwort knapp unter der Grenze; Uhr per `page.clock` vorgespult.
- Quelltexttest für AC-5; ganze Testsammlung grün.
- Nach dem Einspielen: Dienst antwortet normal (Gesundheit, Seite lädt).

## Definition of Done

- Tests grün, eingespielt, Doku nachgezogen, Issue #73 geschlossen.

## Klarstellungen

- **Notiz 18 (Tech Lead, 28.12.2026, nach Befund F001/F002 der Prüfung):** Das Projekt verlangt je neuem Stand der App
  eine Änderungsnotiz (`tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`), auch für unsichtbare
  Änderungen (Vorbild: Notiz 3, Issue #28). „Kein sichtbarer Text“ oben gilt daher nur für die App selbst; die Notiz
  ist die einzige Ausnahme. Wortlaut:
  - `app.notiz.18.datum`: „2026-12-28“
  - `app.notiz.18.satz`: „Bei schwachem Netz wartet Paula nicht mehr endlos.“ / „On a weak connection, Paula no longer waits forever.“
  - `app.notiz.18.punkt.1`: „Kommt nach 10 Sekunden keine Antwort, zeigt sie „Ohne Netz“; Haken trägt sie später nach.“ / „If there is no answer within 10 seconds, she shows “Offline”; ticks are sent later.“
