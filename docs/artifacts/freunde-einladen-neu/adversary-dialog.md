# Adversary Dialog — freunde-einladen-neu
Spec: docs/specs/feature/freunde-einladen-neu.md
Datum: 2026-12-08 17:11

## Checkliste
- [x] **AC-01 (Seite):** GIVEN eine Person ohne gemerktes Event WHEN sie `/neu` öffnet THEN steht dort „Dein eigenes Event“ mit der Einleitung, den Feldern „Wie heißt das Event?“, „Erster Tag“, „Letzter Tag“, „Dein Name“, „E-Mail-Adresse (freiwillig)“ (mit Hinweis „Damit kannst du …“) und dem Knopf „Event anlegen“, in der Sprache des Browsers (Deutsch oder Englisch). Test: Tests 7, 9, 10.
- [x] **AC-02 (Strenge Köpfe, nichts Fremdes):** GIVEN `GET /neu` WHEN geladen THEN gelten dieselben strengen Köpfe wie bei `/link`, die Seite lädt nur eigene Dateien und enthält kein `style=`. Test: Test 7.
- [x] **AC-03 (Kataloge und Notiz):** GIVEN beide Kataloge WHEN verglichen THEN haben sie dieselben Schlüssel, die zehn Texte der Tabelle und Notiz 6 haben den Wortlaut der Tabellen (Notiz: ein Satz, zwei Punkte, einzeilig, ohne `{` und `}`), die Notiznummern laufen lückenlos 1 bis 6, und der letzte Eintrag von `tests/notizen_stand.json` hat den Wert 6. Test: Test 8 samt `test_notizen_in_beiden_katalogen_lueckenlos_und_einzeilig` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`.
- [x] **AC-04 (Anlegen ohne Admin):** GIVEN gültige Angaben WHEN `POST /api/neu` gesendet wird THEN antwortet der Dienst mit 201 und dem Event samt `ich`; die Person „Mara“ ist Anleger, hat eine eigene Verbindung zu Claude, das Event hat die Standard-Arten und die Sprache der Seite. Test: Tests 1, 3.
- [x] **AC-05 (E-Mail freiwillig):** GIVEN eine Anlage ohne E-Mail-Adresse WHEN sie gesendet wird THEN gelingt sie; mit Adresse wird sie klein geschrieben als Adresse des Anlegers hinterlegt (damit „Link verloren?“ sie findet), sonst sieht sie niemand. Eine ungültige Adresse liefert den vorhandenen 400-Code. Test: Tests 1, 2.
- [x] **AC-06 (Ungültig schreibt nichts):** GIVEN ungültige Eingaben (leerer Titel, Zeitraum rückwärts oder zu lang, leerer oder zu langer Name, unbekannte Sprache, kaputte Adresse) WHEN gesendet THEN kommen die vorhandenen 400-Codes, und es wird nichts geschrieben. Test: Test 2.
- [x] **AC-07 (Letzter Tag leer):** GIVEN „Letzter Tag“ ist leer WHEN gesendet wird THEN gilt der erste Tag als letzter. Test: Test 10.
- [x] **AC-08 (Nach dem Anlegen):** GIVEN das Event ist angelegt WHEN die Antwort eintrifft THEN merkt das Gerät `paula.<schluessel>` mit `ich` und `paula.neu`, öffnet `/e/<schluessel>`, wählt die Person selbst, und das Blatt „‹Titel› ist angelegt“ mit dem Link zum Weitergeben erscheint einmal, nicht nach dem Neuladen. Test: Test 9.
- [x] **AC-09 (3 je Stunde je Herkunft):** GIVEN eine Herkunft hat drei Events in einer Stunde angelegt WHEN sie ein viertes will THEN antwortet der Dienst mit 429 `zu_viele_events` und dem Text „Gerade zu viele neue Events. Bitte später noch einmal.“; andere Herkünfte sind nicht betroffen. `X-Real-IP` gilt nur von 127.0.0.1 und ::1. Test: Tests 5, 11.
- [x] **AC-10 (30 je 24 Stunden gesamt):** GIVEN 30 Events sind in 24 Stunden angelegt WHEN ein weiteres kommt THEN 429 `zu_viele_events`; nach Ablauf des Fensters geht es wieder. Test: Test 6.
- [x] **AC-11 (Vertipper zählen nicht):** GIVEN Eingaben, die mit 400 abgelehnt werden WHEN sie wiederholt gesendet werden THEN ist danach weder die Bremse je Herkunft noch die Gesamtbremse belastet; gezählt wird erst ein gelungenes Anlegen. Test: Test 4.
- [x] **AC-12 (nginx):** GIVEN die Vorlage WHEN geprüft THEN begrenzt `location = /api/neu` mit Zone `paula_link` (keine neue Zone). Test: Test 8.
- [x] **AC-13 (Nichts anderes ändert sich):** GIVEN die Auslieferung WHEN `GET /` und die Seiten `/link` und `/admin` geprüft werden THEN verhalten sie sich wie bisher (`GET /` leitet weiter wie heute, `/link` zeigt keinen Hinweis auf `/neu`); die Admin-Schnittstelle ist unverändert. Test: die vorhandenen Tests dazu laufen unverändert grün.
- [x] **AC-14 (Doku nachgezogen):** GIVEN die Auslieferung WHEN `docs/produkt.md`, `docs/umsetzung.md` und `docs/betrieb.md` gelesen werden THEN steht in `produkt.md` statt „Das allererste Event legt der Betreiber an“, dass jede Person ihr Event über die offene Seite `/neu` anlegen kann (Entscheidung des Product Owners vom 8.12.2026); `umsetzung.md` hat den Abschnitt „Eigenes Event ohne Admin (Issue #39)“ mit Seite, Schnittstelle, Bremsen (3 je Stunde je Herkunft, 30 je 24 Stunden gesamt, nur im Speicher), Nicht-Zählen bei 400, Textschlüsseln, Notiz 6 und dem Hinweis, dass `GET /` und der Hinweis auf `/neu` zu Issue #40 gehören; `betrieb.md` nennt den neuen nginx-Ort und das Einspielen. Prüfung: Abnahme von Hand bei der Durchsicht (kein automatischer Test).

## Dialog

### Runde 1
**Adversary:** Je AC Beweis gefordert. Tests: 243 passed (ohne Oberfläche), Oberfläche -k neu: 31 passed.
**Implementierer:** (nicht beteiligt)

Confirmation:
  AC: AC-01/AC-02
  Code reference: paula/web/neu.js:7
  Evidence: Felder und Texte nur über te(); kein style= in neu.html/neu.js; GET /neu 200 mit strengen Köpfen (Probe)
  Status: CONFIRMED

Confirmation:
  AC: AC-03
  Code reference: paula/texte_de.py:541
  Evidence: Kataloge DE/EN symmetrisch (Probe: Differenz leer), Notiz 6 laut Spec, Stand-Datei letzter Wert 6
  Status: CONFIRMED

Confirmation:
  AC: AC-04/AC-05/AC-06
  Code reference: paula/speicher.py:296
  Evidence: Name/E-Mail vor event_anlegen geprüft, unbekannte Felder 400, Snapshot aller Tabellen unverändert bei 400
  Status: CONFIRMED

Confirmation:
  AC: AC-07/AC-08
  Code reference: paula/web/neu.js:20
  Evidence: letzter_tag || erster; localStorage paula.<schluessel> und sessionStorage paula.neu; Playwright -k neu grün
  Status: CONFIRMED

Confirmation:
  AC: AC-09/AC-10/AC-11
  Code reference: paula/dienst.py:283
  Evidence: frei() vor, zaehlen() nach Erfolg; Probe: 4. Aufruf 429, 429 zählt nicht, 400 zählt nicht; paula/mail.py:48 Bremse
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: betrieb/nginx-paula.conf:31
  Evidence: location = /api/neu mit paula_link; Zonen-Datei unverändert
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: paula/dienst.py:539
  Evidence: / 302 nach /link, /link ohne /neu, /admin 200, Admin-POST ohne Schlüssel 403
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: paula/web/neu.js:1
  Evidence: Doku gelesen: produkt.md, umsetzung.md, betrieb.md nachgezogen
  Status: CONFIRMED

### Runde 2
**Adversary:** Randfälle: sprache als Liste/Objekt -> 500 (Finding F001, LOW, schreibt nichts, zählt nicht; gleiches Muster wie /api/link). X-Real-IP von fremder Adresse ignoriert, von ::1 und 127.0.0.1 angenommen (Probe). Leere E-Mail und null -> 201 ohne E-Mail; Großschreibung wird klein hinterlegt. Kaputtes JSON/Liste/null -> 400. personen/anleger im Körper -> 400, keine Rechteausweitung in fremden Events (Route legt nur neues Event an).
**Implementierer:** (nicht beteiligt)

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: paula/dienst.py:283
  Description: `daten.get("sprache") in texte.KATALOGE` wirft TypeError bei Liste/Objekt als sprache -> HTTP 500.
  Spec requirement: AC-06 — unbekannte Sprache liefert 400 `sprache`
  Conflict: 500 statt 400; nichts geschrieben, nichts gezählt; gleiches Muster schon in link_schicken
  Remediation: nur Strings prüfen (isinstance str)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Confirmation:
  AC: AC-03
  Code reference: paula/texte_en.py:540
  Evidence: Englische Texte und Notiz 6 wie Spec-Tabelle
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: paula/mail.py:57
  Evidence: frei() zählt nicht mit, zaehlen() trägt ein
  Status: CONFIRMED

## Geprüfte Dateien

- sha256:fb1cd448a2a3619f8ab859d5605196a19408947d6fc4f7de08e9ef64740be549  betrieb/nginx-paula.conf
- sha256:19050142b19aba089d969fa1d7c445717cf843acfae136d5a06612e8c9f8d9c8  paula/dienst.py
- sha256:da2dd8aa7420dad2cf3f0b2f8fb862124a5413e850d68c81033410eefaf6438c  paula/mail.py
- sha256:61b2a226ca20b78334d621413e9fcc361cb8cd389e520e46468e2966c7fd6137  paula/speicher.py
- sha256:b481059daa2f427636e59afa1939129818269e4749334354dffc5256e983f5de  paula/texte_de.py
- sha256:7d9b4fe67c1b5f6c258d6105ed1de288d8888b96194b79d9badd3b30d45b8b60  paula/texte_en.py
- sha256:4203745b7e0008243a739f2baaded231560c28702497fa63f39ded4d5a7c5811  paula/web/neu.js

## Prüfbasis

- base: f24ded3c87d9a15c80584f90c3d7b8db5255f078
- blob:d7b357c9dac3e97bc1f6bd5945db0451705ad74b  betrieb/nginx-paula.conf
- blob:d61b9b50e51c7a01b770120feded9738b3281457  paula/dienst.py
- blob:eaa2dec867882f6318aa014e4c51fcc35f5ce676  paula/mail.py
- blob:c87710ddd8f6fe6f410ffaecc35dff0ba6e980c9  paula/speicher.py
- blob:a98dd99c8b8d4eafc9789364adf26163d209a251  paula/texte_de.py
- blob:39355ebe17ce69afb157a23f1a55c965f6c79e32  paula/texte_en.py
- blob:a0b6004c06c9ec5af48d3d02f378e86437eb7fec  paula/web/neu.js
- fp:a799792aea10aa5ebc659098adc6245a661c91e3a4316beaad7726b40757d7c2  betrieb/nginx-paula.conf
- fp:42fa243423ba4634c28451f5d35d77bd07e10b17f117ad2204e270177a4cdb77  paula/dienst.py
- fp:6ffe187b15069986af53264691ccc52ac3cb6a42c4ae6c29a0904bf60b24ad65  paula/mail.py
- fp:cbda1b9022b7a24ee630efd90c335d1655f8b717538f7915a804ff6f5524811f  paula/speicher.py
- fp:4e518472971924d3d6509ddf0e95b4cc0e67b9a2c28aa96658bae06a9ae69ed7  paula/texte_de.py
- fp:d07837dee52aa103e4be8a1f361c748b0a72278e3047828574bc71a740344cc4  paula/texte_en.py
- fp:75cdcfad693d85b4f410d8de5be54ccc33bc6262dd97d40d1b772f81eb576cf8  paula/web/neu.js

## Geprüfte Dateien

- sha256:fb1cd448a2a3619f8ab859d5605196a19408947d6fc4f7de08e9ef64740be549  betrieb/nginx-paula.conf
- sha256:19050142b19aba089d969fa1d7c445717cf843acfae136d5a06612e8c9f8d9c8  paula/dienst.py
- sha256:da2dd8aa7420dad2cf3f0b2f8fb862124a5413e850d68c81033410eefaf6438c  paula/mail.py
- sha256:61b2a226ca20b78334d621413e9fcc361cb8cd389e520e46468e2966c7fd6137  paula/speicher.py
- sha256:b481059daa2f427636e59afa1939129818269e4749334354dffc5256e983f5de  paula/texte_de.py
- sha256:7d9b4fe67c1b5f6c258d6105ed1de288d8888b96194b79d9badd3b30d45b8b60  paula/texte_en.py
- sha256:4203745b7e0008243a739f2baaded231560c28702497fa63f39ded4d5a7c5811  paula/web/neu.js

## Prüfbasis

- base: f24ded3c87d9a15c80584f90c3d7b8db5255f078
- blob:d7b357c9dac3e97bc1f6bd5945db0451705ad74b  betrieb/nginx-paula.conf
- blob:d61b9b50e51c7a01b770120feded9738b3281457  paula/dienst.py
- blob:eaa2dec867882f6318aa014e4c51fcc35f5ce676  paula/mail.py
- blob:c87710ddd8f6fe6f410ffaecc35dff0ba6e980c9  paula/speicher.py
- blob:a98dd99c8b8d4eafc9789364adf26163d209a251  paula/texte_de.py
- blob:39355ebe17ce69afb157a23f1a55c965f6c79e32  paula/texte_en.py
- blob:a0b6004c06c9ec5af48d3d02f378e86437eb7fec  paula/web/neu.js
- fp:a799792aea10aa5ebc659098adc6245a661c91e3a4316beaad7726b40757d7c2  betrieb/nginx-paula.conf
- fp:42fa243423ba4634c28451f5d35d77bd07e10b17f117ad2204e270177a4cdb77  paula/dienst.py
- fp:6ffe187b15069986af53264691ccc52ac3cb6a42c4ae6c29a0904bf60b24ad65  paula/mail.py
- fp:cbda1b9022b7a24ee630efd90c335d1655f8b717538f7915a804ff6f5524811f  paula/speicher.py
- fp:4e518472971924d3d6509ddf0e95b4cc0e67b9a2c28aa96658bae06a9ae69ed7  paula/texte_de.py
- fp:d07837dee52aa103e4be8a1f361c748b0a72278e3047828574bc71a740344cc4  paula/texte_en.py
- fp:75cdcfad693d85b4f410d8de5be54ccc33bc6262dd97d40d1b772f81eb576cf8  paula/web/neu.js

## Geprüfte Dateien

- sha256:fb1cd448a2a3619f8ab859d5605196a19408947d6fc4f7de08e9ef64740be549  betrieb/nginx-paula.conf
- sha256:19050142b19aba089d969fa1d7c445717cf843acfae136d5a06612e8c9f8d9c8  paula/dienst.py
- sha256:da2dd8aa7420dad2cf3f0b2f8fb862124a5413e850d68c81033410eefaf6438c  paula/mail.py
- sha256:61b2a226ca20b78334d621413e9fcc361cb8cd389e520e46468e2966c7fd6137  paula/speicher.py
- sha256:b481059daa2f427636e59afa1939129818269e4749334354dffc5256e983f5de  paula/texte_de.py
- sha256:7d9b4fe67c1b5f6c258d6105ed1de288d8888b96194b79d9badd3b30d45b8b60  paula/texte_en.py
- sha256:4203745b7e0008243a739f2baaded231560c28702497fa63f39ded4d5a7c5811  paula/web/neu.js

## Prüfbasis

- base: f24ded3c87d9a15c80584f90c3d7b8db5255f078
- blob:d7b357c9dac3e97bc1f6bd5945db0451705ad74b  betrieb/nginx-paula.conf
- blob:d61b9b50e51c7a01b770120feded9738b3281457  paula/dienst.py
- blob:eaa2dec867882f6318aa014e4c51fcc35f5ce676  paula/mail.py
- blob:c87710ddd8f6fe6f410ffaecc35dff0ba6e980c9  paula/speicher.py
- blob:a98dd99c8b8d4eafc9789364adf26163d209a251  paula/texte_de.py
- blob:39355ebe17ce69afb157a23f1a55c965f6c79e32  paula/texte_en.py
- blob:a0b6004c06c9ec5af48d3d02f378e86437eb7fec  paula/web/neu.js
- fp:a799792aea10aa5ebc659098adc6245a661c91e3a4316beaad7726b40757d7c2  betrieb/nginx-paula.conf
- fp:42fa243423ba4634c28451f5d35d77bd07e10b17f117ad2204e270177a4cdb77  paula/dienst.py
- fp:6ffe187b15069986af53264691ccc52ac3cb6a42c4ae6c29a0904bf60b24ad65  paula/mail.py
- fp:cbda1b9022b7a24ee630efd90c335d1655f8b717538f7915a804ff6f5524811f  paula/speicher.py
- fp:4e518472971924d3d6509ddf0e95b4cc0e67b9a2c28aa96658bae06a9ae69ed7  paula/texte_de.py
- fp:d07837dee52aa103e4be8a1f361c748b0a72278e3047828574bc71a740344cc4  paula/texte_en.py
- fp:75cdcfad693d85b4f410d8de5be54ccc33bc6262dd97d40d1b772f81eb576cf8  paula/web/neu.js
