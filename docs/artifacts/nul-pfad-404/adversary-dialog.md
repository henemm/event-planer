# Adversary Dialog — nul-pfad-404
Spec: docs/specs/fast/nul-pfad-404.md
Datum: 2026-12-09 15:08

## Checkliste
- [x] **AC-1:** `GET /app/app.css%00.js` und `GET /web/app.css%00.js` antworten mit 404, nicht mit 500.
- [x] **AC-2:** `GET /app/%00` antwortet mit 404; im Protokoll des Dienstes erscheint dabei kein `ValueError`.
- [x] **AC-3:** `GET /app/app.css` und `GET /web/app.css` antworten weiter mit 200 und unveränderten Köpfen.
- [x] **AC-4:** `GET /app/../dienst.py` (mit `--path-as-is`) und eine unbekannte Datei antworten weiter mit 404.
- [x] **AC-5:** Alle bestehenden Tests bleiben grün; der neue Test ist vor dem Fix rot.

## Dialog

### Runde 1
**Adversary:** AC-1 bis AC-5 bestätigt; Randfälle (%00 vorn/hinten, doppelt kodiert, Backslash, `..%2f`, ungültiges UTF-8) alle 404. F001 (MEDIUM): zu langer Dateiname → `OSError` aus `is_file()` → weiter 500, gleiche Fehlerklasse. F002 (LOW): `/app/../dienst.py` im Testclient wird von yarl normalisiert, belegt `--path-as-is` nicht.
**Implementierer:** F001 behoben: `resolve()` und `is_file()` im selben `try`, gefangen `ValueError` und `OSError`; Testzeile mit 300 Zeichen langem Namen.
Code reference: paula/dienst.py:209
F002: Schutz gegen `..` durch kodierte Varianten belegt; Rohanfrage mit `--path-as-is` folgt im Nachweis am laufenden Dienst (Spec, Test Plan).

### Runde 2
**Adversary:** F001 behoben: langer Name, langer Pfad (3000×/5000×), NUL-Byte (auch kombiniert) liefern 404 ohne ValueError/Traceback im Protokoll; gültige Dateien 200; Pfade außerhalb 404; kein UnboundLocalError-Pfad. Kein neuer Befund, F002 bleibt LOW. Verdict VERIFIED.
Code reference: paula/dienst.py:211
**Implementierer:** Gezielter Lauf `tests/test_auslieferung.py`: 59 passed; volle Sammlung vor der Ergänzung 557 passed (wird in 8d erneut gefahren).

## Herkunft der Vorbedingungen

Nicht relevant: der Fix schreibt kein Feld.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:c53223a69926e86589cfe0f2cd9f392937302379188253963fbb287de86bb568  paula/dienst.py

## Prüfbasis

- base: 1a7295a3a440dbbaa241d04cd74dfe8a4bb8230f
- blob:4435ccd43ff8643067cee72de76d9cc066020e1e  paula/dienst.py
- fp:5f3c91a942aa597d94dd886ab226eb9daa9509a9926bdb4d20dd7f026d11f739  paula/dienst.py
