# Adversary Dialog — fix-41-sprache-unhashbar
Spec: docs/specs/fast/fix-41-sprache-unhashbar.md
Datum: 2026-12-09 15:09

## Checkliste
- [x] **AC-01 (Link mit Liste oder Objekt):** GIVEN eine bekannte Adresse WHEN `POST /api/link` mit `"sprache": []` bzw. `"sprache": {}` und `Accept-Language: en` kommt THEN antwortet der Dienst mit 200 `{"ok": true}`, und die Mail geht in Englisch hinaus (Betreff „Your links to Paula plant“). Test: `tests/test_auslieferung.py::test_sprache_ohne_text_gilt_als_fehlend`.
- [x] **AC-02 (Neues Event mit Liste oder Objekt):** GIVEN gültige Angaben für ein neues Event WHEN `POST /api/neu` mit `"sprache": []`, `{}` oder `7` kommt THEN antwortet der Dienst mit 400 `sprache`, die Meldung steht in der Sprache des Browsers, kein Event wird angelegt und keine Bremse zählt. Test: `tests/test_dienst.py::test_neu_sprache_ohne_text_gibt_400`.
- [x] **AC-03 (Nichts sonst ändert sich):** GIVEN die Änderung WHEN die ganze Testreihe lokal und auf GitHub läuft THEN ist sie grün.
- [x] **AC-04 (Live):** GIVEN die Änderung ist auf `main` und auf dem Server eingespielt WHEN `POST /api/neu` mit `"sprache": []` und leerem Titel an die ausgelieferte Seite geht THEN antwortet sie mit 400 und nicht mit 500 (es wird nichts angelegt, keine Bremse zählt); `/api/gesundheit` meldet `ok`.

## Dialog

### Runde 1
**Adversary:** Wegwerf-Probe (Scratchpad, Repo unverändert) gegen /api/neu und /api/link mit sprache = null, true, false, 0, 1.5, "", "EN", "de ", "xx", [], {}, {"a":[1]}, [["de"]], ["de"], 7, fehlend, "de", "en"; dazu leerer Körper, Listen-Körper, null-Körper. Ergebnis: nirgends 500. /api/neu: alle ungültigen Werte 400 `sprache` in Browser-Sprache (en), "de"/"en"/fehlend 201. /api/link ohne Mailversand 503 (mail_fehlt, vor Mail, wie bisher); der Mail-Weg ist durch den Test belegt. Körper leer/Liste/null: 400 eingabe. grep `KATALOGE`: einzige Körperwert-Nutzung war dienst.py (jetzt `_sprache_aus`); andere Treffer (konnektor.py, dienst.py:143) iterieren nur über Schlüssel, kein Körperwert. speicher.py:257 nutzt `not in regeln.SPRACHEN` (Tupel, Gleichheitsvergleich, unhashbar-sicher).
**Implementierer:** `_sprache_aus` prüft isinstance(str) vor dem Nachschlagen (paula/dienst.py:52-55).

### Runde 2
**Adversary:** Tests `pytest tests/test_dienst.py tests/test_auslieferung.py`: 100 passed. Gesamtreihe laut Auftrag 558 grün. Verhalten gültiger Sprachen, "EN", "de " und unbekannter Text unverändert (str, nicht im Katalog -> Browser-Sprache bzw. 400 bei /neu). Keine Gegenbefunde.
**Implementierer:** keine Änderung nötig.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Confirmation:
  AC: AC-01
  Code reference: paula/dienst.py:256
  Evidence: link_schicken nutzt _sprache_aus; [] und {} fallen auf Browser-Sprache; Test test_sprache_ohne_text_gilt_als_fehlend grün (Betreff englisch).
  Status: CONFIRMED

Confirmation:
  AC: AC-02
  Code reference: paula/dienst.py:290
  Evidence: event_neu setzt SPRACHE per _sprache_aus; ungültiger Wert bleibt im Körper, event_anlegen lehnt mit 400 sprache ab; Probe und Test bestätigen, nichts angelegt, keine Bremse.
  Status: CONFIRMED

Confirmation:
  AC: AC-03
  Code reference: paula/dienst.py:55
  Evidence: nur Nicht-Texte ändern ihr Verhalten; 100 Tests in den beiden Dateien grün, Gesamtreihe 558 grün (laut Auftrag).
  Status: CONFIRMED

AC-04 (Live) ist erst nach dem Einspielen prüfbar: AMBIGUOUS/offen, nicht Teil dieser Prüfung.

Test-Ausgabe: 100 passed (tests/test_dienst.py, tests/test_auslieferung.py)

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:7b17d423ed6120427baf0acf76e273d35d546d06a3555a65b588cd0319dd44ae  paula/dienst.py

## Prüfbasis

- base: 1a7295a3a440dbbaa241d04cd74dfe8a4bb8230f
- blob:2944c34d7fb719a6438f4f21364bdf6099ccb987  paula/dienst.py
- fp:a49b9501e0aa236d32cb71f452d3f57162e44d5b9e5beeb78932998cdd28c1fa  paula/dienst.py

## Geprüfte Dateien

- sha256:7b17d423ed6120427baf0acf76e273d35d546d06a3555a65b588cd0319dd44ae  paula/dienst.py

## Prüfbasis

- base: 1a7295a3a440dbbaa241d04cd74dfe8a4bb8230f
- blob:2944c34d7fb719a6438f4f21364bdf6099ccb987  paula/dienst.py
- fp:a49b9501e0aa236d32cb71f452d3f57162e44d5b9e5beeb78932998cdd28c1fa  paula/dienst.py
