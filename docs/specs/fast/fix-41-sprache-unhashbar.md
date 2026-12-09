# Mini-Spec: Sprache als Liste oder Objekt gibt 500 statt 400 (Issue #41)

Befund F001 aus der unabhängigen Prüfung zu #39 (niedrig). Ein Schritt, ein Pull Request.

## Problem

`POST /api/link` und `POST /api/neu` schlagen die Angabe `sprache` aus dem Körper mit
`daten.get("sprache") in texte.KATALOGE` nach. `KATALOGE` ist ein `dict`; ein unhashbarer Wert (`[]`, `{}`)
wirft dort `TypeError`, und der Dienst antwortet mit 500 statt mit einer sauberen Antwort
(`paula/dienst.py`, `link_schicken` und `event_neu`). Geschrieben oder gezählt wird dabei nichts.

## Scope

- `paula/dienst.py` (eine Hilfsfunktion, zwei Aufrufstellen, etwa 8 Zeilen)
- `tests/test_auslieferung.py`, `tests/test_dienst.py` (je ein Test)
- `docs/umsetzung.md` (ein Satz)

## Was ändert sich

- `paula/dienst.py`: neue kleine Hilfsfunktion `_sprache_aus(daten, anfrage)`. Sie gibt `daten["sprache"]` zurück,
  wenn der Wert ein Text und ein bekannter Katalog ist, sonst die Sprache des Browsers (`_sprache(anfrage)`).
  `link_schicken` und `event_neu` nutzen sie statt des Nachschlagens im `dict`.
- `/api/link`: ein Wert, der kein Text ist, gilt wie bisher ein unbekannter Text als fehlende Sprache; Antwort und
  Mail in der Sprache des Browsers.
- `/api/neu`: Meldungen in der Sprache des Browsers; der ungültige Wert bleibt im Körper und wird von
  `event_anlegen` wie jeder unbekannte Text mit 400 `sprache` abgelehnt (Spec von #39). Nichts wird geschrieben,
  keine Bremse zählt.
- Tests in `tests/test_auslieferung.py` (`/api/link`) und `tests/test_dienst.py` (`/api/neu`).
- `docs/umsetzung.md`: ein Satz zu #41 im Abschnitt zu #39.

## Was darf sich nicht ändern

- Gültige Sprachen (`de`, `en`) und fehlende Sprache verhalten sich wie bisher (Browser-Sprache bzw. Vorgabe).
- Ein unbekannter Text bei `/api/neu` bleibt 400 `sprache`; bei `/api/link` bleibt er Browser-Sprache.
- Keine Änderung an `paula/web/`, also keine neue Änderungsnotiz.
- Alle bestehenden Tests bleiben grün.

## Acceptance Criteria

- **AC-01 (Link mit Liste oder Objekt):** GIVEN eine bekannte Adresse WHEN `POST /api/link` mit `"sprache": []`
  bzw. `"sprache": {}` und `Accept-Language: en` kommt THEN antwortet der Dienst mit 200 `{"ok": true}`, und die
  Mail geht in Englisch hinaus (Betreff „Your links to Paula plant“). Test:
  `tests/test_auslieferung.py::test_sprache_ohne_text_gilt_als_fehlend`.
- **AC-02 (Neues Event mit Liste oder Objekt):** GIVEN gültige Angaben für ein neues Event WHEN `POST /api/neu` mit
  `"sprache": []`, `{}` oder `7` kommt THEN antwortet der Dienst mit 400 `sprache`, die Meldung steht in der
  Sprache des Browsers, kein Event wird angelegt und keine Bremse zählt. Test:
  `tests/test_dienst.py::test_neu_sprache_ohne_text_gibt_400`.
- **AC-03 (Nichts sonst ändert sich):** GIVEN die Änderung WHEN die ganze Testreihe lokal und auf GitHub läuft THEN
  ist sie grün.
- **AC-04 (Live):** GIVEN die Änderung ist auf `main` und auf dem Server eingespielt WHEN `POST /api/neu` mit
  `"sprache": []` und leerem Titel an die ausgelieferte Seite geht THEN antwortet sie mit 400 und nicht mit 500
  (es wird nichts angelegt, keine Bremse zählt); `/api/gesundheit` meldet `ok`.

## Test Plan

- Zuerst rot: beide neuen Tests scheitern heute mit 500 (AC-01, AC-02).
- Danach grün, dazu die ganze Testreihe (AC-03).
- Nach dem Einspielen ein Aufruf an die ausgelieferte Seite (AC-04).

## Definition of Done

- AC-01 bis AC-04 belegt, Änderung auf `main`, auf dem Server eingespielt (vorher gesichert), Issue #41 geschlossen.

## Manuelle Test-Schritte

Keine; alles automatisch geprüft.
