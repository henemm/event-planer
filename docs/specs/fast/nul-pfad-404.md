# Mini-Spec: Pfad mit NUL-Byte liefert 404 statt 500 (Issue #48)

## Problem

`GET /app/app.css%00.js` (ebenso `/web/…`, auch `/app/%00`) endet mit 500. Nachgestellt am laufenden Dienst:
`app_datei` in `paula/dienst.py:209` ruft `Path.resolve()` auf, das bei einem NUL-Byte im Pfad
`ValueError: embedded null byte` wirft. Kein Dateizugriff, nur ein falscher Status und ein Stacktrace im Journal.
Andere Routen bauen keine Pfade aus der Adresse (geprüft per `grep match_info`).

## Was ändert sich

- `app_datei` fängt den `ValueError` beim Auflösen des Pfads und antwortet mit 404, wie bei jeder anderen
  unbekannten Datei.
- Ein Test in `tests/test_auslieferung.py` ruft beide Wege mit NUL-Byte auf.
- `docs/umsetzung.md`: im Absatz zu `app_datei` ein Halbsatz, dass unlesbare Pfade 404 bekommen.

## Was darf sich nicht ändern

- Der Schutz gegen Pfade außerhalb von `paula/web/` (`../`), die Liste der Dateiarten und alle Köpfe.
- Antworten für gültige Dateien unter `/app/…` und `/web/…`.
- Keine App-Datei (`paula/web/`) und kein App-Text ändert sich, daher keine Änderungsnotiz.

## Acceptance Criteria

- **AC-1:** `GET /app/app.css%00.js` und `GET /web/app.css%00.js` antworten mit 404, nicht mit 500.
- **AC-2:** `GET /app/%00` antwortet mit 404; im Protokoll des Dienstes erscheint dabei kein `ValueError`.
- **AC-3:** `GET /app/app.css` und `GET /web/app.css` antworten weiter mit 200 und unveränderten Köpfen.
- **AC-4:** `GET /app/../dienst.py` (mit `--path-as-is`) und eine unbekannte Datei antworten weiter mit 404.
- **AC-5:** Alle bestehenden Tests bleiben grün; der neue Test ist vor dem Fix rot.

## Scope

- `paula/dienst.py` (`app_datei`, etwa 4 Zeilen), `tests/test_auslieferung.py` (ein Test), `docs/umsetzung.md` (ein Halbsatz).

## Test Plan

- Neuer Test `test_pfad_mit_nul_byte_bekommt_404` in `tests/test_auslieferung.py` (AC-1 bis AC-4), zuerst rot.
- Ganze Testsammlung grün (AC-5).
- Nachweis am laufenden Dienst: `curl --path-as-is` auf die Adressen aus AC-1 bis AC-4, Protokoll ohne `ValueError`;
  nach dem Einspielen dieselben Aufrufe gegen den Server.

## Definition of Done

- Tests grün, Nachweis lokal und auf dem Server, Doku nachgezogen, Issue #48 geschlossen.
