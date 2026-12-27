# Adversary Dialog — link-ersetzen
Spec: docs/specs/feature/link-ersetzen.md
Datum: 2026-12-27 22:13

## Checkliste
- [x] **AC-1:** Given ein Event mit Einträgen, Personen, Arten, Zusatzfeldern und Verlauf / When die anlegende Person den Link ersetzt / Then sind Plan, Personen und Verlauf inhaltlich unverändert, nur der Schlüssel ist neu und der Stand ist gestiegen. Test: `tests/test_speicher.py::test_link_ersetzen_behaelt_alle_inhalte`. — Beleg: AC-1 belegt
- [x] **AC-2:** Given ein ersetzter Link / When Seite, API unter `/api/e/`, Manifest und Symbol mit altem und neuem Schlüssel abgerufen werden / Then antworten die alten mit 404 und die neuen mit 200; Manifest und Link in den Konnektor-Antworten nennen den neuen. Test: `tests/test_dienst.py::test_alter_link_404_neuer_link_oeffnet`. — Beleg: AC-2 belegt
- [x] **AC-3:** Given eine andere Person des Events oder ein Aufruf ohne Person / When `POST /api/e/<s>/link` aufgerufen wird / Then kommt 403 `nur_anleger` beziehungsweise 400 `wer_fehlt` und kein Schlüssel ändert sich. Test: `tests/test_dienst.py::test_link_ersetzen_nur_mit_der_berechtigung_wie_beim_loeschen`. — Beleg: AC-3 belegt
- [x] **AC-4:** Given Kalender-Abos je Person und für alle eigenen Events / When ersetzt wird / Then antworten die alten Adressen aller Beteiligten mit 404 und die neuen enthalten dieselben Termine; die Kalender-Wahl je Person bleibt. Test: `tests/test_kalender.py::test_link_ersetzen_erneuert_alle_kalenderadressen`. — Beleg: AC-4 belegt
- [x] **AC-5:** Given eine Claude-Verbindung, an der eine Person des Events und weitere Events hängen / When ersetzt wird / Then antwortet die alte Verbindungsadresse mit 404, jede Person daran hat eine eigene neue Verbindung (auch in den anderen Events), verwaiste Verbindungen sind gelöscht, und Events ohne Beteiligung bleiben unberührt. Test: `tests/test_konnektor.py::test_link_ersetzen_loest_betroffene_verbindungen_auf`. — Beleg: AC-5 belegt
- [x] **AC-6:** Given angemeldete Geräte mehrerer Personen / When ersetzt wird / Then ist kein Gerät dieses Events mehr angemeldet, Geräte anderer Events bleiben, und `erinnert_merken` für ein gelöschtes Gerät wirft keinen Fehler; das Gerät der anlegenden Person mit eingeschalteten Mitteilungen ist nach dem Wechsel auf den neuen Link ohne ihr Zutun wieder angemeldet. Test: `tests/test_erinnern.py::test_link_ersetzen_meldet_geraete_ab` und `tests/test_oberflaeche.py::test_link_ersetzen_meldet_das_eigene_geraet_wieder_an`. — Beleg: AC-6 belegt
- [x] **AC-7:** Given eine hinterlegte E-Mail-Adresse / When ersetzt wird / Then ist sie entfernt und „Link zuschicken“ verschickt für dieses Event nichts; trägt die anlegende Person sie neu ein, nennt die Mail den neuen Link. Test: `tests/test_auslieferung.py::test_link_zuschicken_nach_dem_ersetzen`. — Beleg: AC-7 belegt
- [x] **AC-8 (Rettungsweg):** Given ein ersetzter Link / When die Admin-Seite über `/api/betreiber/events` die Events liest / Then steht beim Event der neue Link, der den Plan öffnet, und der alte steht nirgends in der Antwort. Test: `tests/test_dienst.py::test_admin_sieht_nach_dem_ersetzen_den_neuen_link`. — Beleg: AC-8 belegt
- [x] **AC-9:** Given die anlegende Person auf „Titel und Zeitraum“ / When sie „Link ersetzen“ tippt und in der Rückfrage „Abbrechen“ wählt / Then ändert sich nichts; andere Personen sehen den Knopf nicht; die Rückfrage zeigt den Wortlaut der Texttabelle, den Absatz zur E-Mail nur bei hinterlegter Adresse; der Bestätigungsknopf ist rot, der Fokus liegt auf „Abbrechen“. Test: `tests/test_oberflaeche.py::test_link_ersetzen_fragt_vorher_nach`. — Beleg: AC-9 belegt
- [x] **AC-10:** Given die anlegende Person mit einem vorgemerkten, noch nicht übertragenen Haken / When sie den Link ersetzt / Then steht die Seite unter der neuen Adresse, zeigt im Fenster „Der Link ist ersetzt“ den neuen Link, fragt nicht „Wer bist du?“, erinnert im Fenster nur dann an die E-Mail-Adresse, wenn vorher eine hinterlegt war, der Haken ist erhalten, und unter „Event wechseln“ steht das Event einmal mit neuem Schlüssel (Chromium und WebKit). Test: `tests/test_oberflaeche.py::test_link_ersetzen_geraet_der_anlegenden_person_laeuft_weiter`. — Beleg: AC-10 belegt
- [x] **AC-11:** Given das Gerät hat den Link ersetzt / When die alte Adresse erneut geöffnet wird (wie die installierte App mit alter Startadresse) / Then landet es ohne Abruf der alten API beim neuen Link, auch nach zweimaligem Ersetzen. Test: `tests/test_oberflaeche.py::test_alte_adresse_leitet_auf_diesem_geraet_weiter`. — Beleg: AC-11 belegt
- [x] **AC-12:** Given ein anderes Gerät hat die Seite mit dem alten Link offen oder öffnet ihn neu / When ersetzt wurde / Then zeigt es „Das gibt es nicht (mehr).“ ohne Plan, das Event steht nicht mehr unter „Event wechseln“, die Gerätedaten zum alten Schlüssel sind gelöscht und die Seite lädt nicht in einer Schleife. Test: `tests/test_oberflaeche.py::test_fremdes_geraet_wird_bei_ersetztem_link_geleert`. — Beleg: AC-12 belegt
- [x] **AC-13:** Given beide Textkataloge / When sie verglichen werden / Then haben sie dieselben Schlüssel, die neuen Texte entsprechen den Tabellen oben, kein sichtbarer Text steht im Code, und die Änderungsnotiz ist in `tests/notizen_stand.json` eingetragen. Test: `tests/test_auslieferung.py::test_texte_zum_link_ersetzen_in_beiden_katalogen` und `tests/test_dienst.py::test_jede_app_version_hat_eine_notiz`. — Beleg: AC-13 belegt
- [ ] **AC-14 (nachgelagert):** Given die ausgelieferte Version und ein eigens angelegtes, erfundenes Event / When dort der Link ersetzt wird / Then öffnet der alte Link nichts mehr, der neue zeigt alle Einträge, und das Gerät der anlegenden Person läuft ohne Neuanmeldung weiter. — NACHGELAGERT
- [x] **AC-15:** Given die anlegende Person bestätigt die Rückfrage / When das Ersetzen scheitert (kein Netz oder der Dienst lehnt ab) / Then bleibt die Seite unter dem alten Link, die Gerätedaten bleiben unverändert, eine Meldung steht direkt am Knopf und bleibt stehen, und die Abfrage des Plans läuft weiter. Test: `tests/test_oberflaeche.py::test_link_ersetzen_scheitert_und_aendert_nichts`. — Beleg: AC-15 belegt

## Dialog

### Runde 1
**Adversary:** Je Kriterium ein Beweis; Zugangswege am Dienst selbst nachgestellt.
**Implementierer:** Gezielte Tests (-k link_ersetzen/ersetzt/alte_adresse/zum_link/Notiz): 21 passed, 0 failed, 0 skipped (inkl. WebKit). Eigene Sonde: 26 Routen mit altem Schlüssel alle 404; Seite, Manifest, Symbol, Maske, ?seit alt 404 / neu 200; alte Kalender- und Verbindungsadressen 404; entfernte Person erreicht das Event über ihre alte Adresse nicht; keine verwaisten Verbindungen, foreign_key_check leer. POST ohne Person, mit Person eines anderen Events, entfernter Person oder Unsinn: 400 wer_fehlt; Karl: 403. Textkataloge gleich der Spec-Tabelle, gleiche Schlüsselmengen.

Confirmation: AC-1 belegt: tests/test_speicher.py::test_link_ersetzen_behaelt_alle_inhalte grün, Sonde "inhalt gleich True", Stand +1. CONFIRMED
Code reference: paula/speicher.py:346
Confirmation: AC-2 belegt: test_alter_link_404_neuer_link_oeffnet grün (Manifest start_url und Konnektor-Link neu), Sonde alle alten Routen 404. CONFIRMED
Code reference: paula/dienst.py:445
Confirmation: AC-3 belegt: test_link_ersetzen_nur_mit_der_berechtigung_wie_beim_loeschen grün, Sonde 403/400, Schlüssel unverändert. CONFIRMED
Code reference: paula/speicher.py:353
Confirmation: AC-4 belegt: test_link_ersetzen_erneuert_alle_kalenderadressen grün (alt 404, neu gleiche Termine, Wahl bleibt). CONFIRMED
Code reference: paula/speicher.py:346
Confirmation: AC-5 belegt: test_link_ersetzen_loest_betroffene_verbindungen_auf grün (auch fremde Events an der Verbindung, Unbeteiligte unberührt). CONFIRMED
Code reference: paula/speicher.py:353
Confirmation: AC-6 belegt: test_link_ersetzen_meldet_geraete_ab und test_link_ersetzen_meldet_das_eigene_geraet_wieder_an grün. CONFIRMED
Code reference: paula/speicher.py:366
Confirmation: AC-7 belegt: test_link_zuschicken_nach_dem_ersetzen grün. CONFIRMED
Code reference: paula/speicher.py:346
Confirmation: AC-8 belegt: test_admin_sieht_nach_dem_ersetzen_den_neuen_link grün (alter Schlüssel nirgends in der Antwort). CONFIRMED
Code reference: paula/dienst.py:632
Confirmation: AC-13 belegt: test_texte_zum_link_ersetzen_in_beiden_katalogen und test_jede_app_version_hat_eine_notiz grün, Diff ohne sichtbaren Text im Code. CONFIRMED
Code reference: paula/texte_de.py:307
Code reference: paula/texte_en.py:306
AC-14 ist nachgelagert: erst nach der Auslieferung prüfbar, hier nur vermerkt.

### Runde 2
**Adversary:** Angriff auf den Gerätespeicher-Umzug im echten Browser (Chromium, 390 px): langsame Antwort, Abhaken während des Wechsels, zweiter Tab, Abfrage während des Wechsels, doppeltes Ersetzen, Neuladen bei 404.
**Implementierer:** Gezielte Browser-Tests grün; eigene Sonden mit erfundenem Event "Sommerfest".

Confirmation: AC-9 belegt: test_link_ersetzen_fragt_vorher_nach grün (Abbrechen ändert nichts, Fokus, rot, E-Mail-Absatz nur mit Adresse, Knopf nur für Anleger). CONFIRMED
Code reference: paula/web/app.js:1324
Confirmation: AC-10 belegt: test_link_ersetzen_geraet_der_anlegenden_person_laeuft_weiter grün in Chromium und WebKit; Sonde "normal": neue Adresse, Fenster, events einmal neu, keine Seitenfehler; Screenshot docs/artifacts/link-ersetzen/adversary-screenshot.png. CONFIRMED
Code reference: paula/web/app.js:54
Confirmation: AC-11 belegt: test_alte_adresse_leitet_auf_diesem_geraet_weiter grün (zweimaliges Ersetzen, kein Abruf der alten API). CONFIRMED
Code reference: paula/web/app.js:1864
Confirmation: AC-12 belegt: test_fremdes_geraet_wird_bei_ersetztem_link_geleert grün (keine Schleife, Daten gelöscht); Code: Neuladen nur mit geladenem Plan, nach dem Neuladen ist plan leer. CONFIRMED
Code reference: paula/web/app.js:275
Confirmation: AC-15 belegt: test_link_ersetzen_scheitert_und_aendert_nichts grün (kein Netz und Ablehnung). CONFIRMED
Code reference: paula/web/app.js:1335

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: paula/web/app.js:1339
  Description: Die vorgemerkten Haken werden vor dem POST als Momentaufnahme gelesen; nachtragen() läuft während des Wechsels weiter. Wer das Fenster während der Anfrage schließt und abhakt, verliert den Haken: PATCH auf den alten Link gibt 404 und gilt als "Eintrag gibt es nicht mehr" (app.js:161), bei Sendefehler fällt er aus der Momentaufnahme und eventVergessen löscht paula.offen.alt.
  Spec requirement: Umzug von paula.offen.alt unmittelbar nach der Antwort; verloren gehen nur Haken anderer.
  Conflict: Sonde haken_waehrend (Antwort 4 s verzögert): Seite zeigt den Haken, danach ist der Eintrag beim Dienst nicht erledigt und nichts mehr vorgemerkt, ohne Meldung.
  Remediation: in nachtragen/vorgemerktesSenden bei wechselt nichts senden und vorgemerkt() erst in geraetUmziehen (vor eventVergessen) lesen.
Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:161
  Description: Zweiter offener Tab desselben Geräts: Haken nach dem Ersetzen und vor der nächsten Abfrage geht verloren (404 wird als gelöschter Eintrag gewertet), obwohl paula.umzug.alt schon bekannt ist.
  Spec requirement: Bekannte Grenzen nennen nur Geräte anderer.
  Conflict: Sonde tab_haken: Eintrag nicht erledigt, Tab steht danach auf dem neuen Link.
  Remediation: bei 404 mit vorhandenem paula.umzug.alt den Haken auf den neuen Schlüssel umziehen.
Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: paula/web/app.js:275
  Description: Fragt ein zweiter Tab desselben Geräts ab, während die Antwort auf das Ersetzen noch unterwegs ist, räumt er auf und zeigt "Das gibt es nicht (mehr)."; ein erneutes Laden leitet weiter, der erste Tab läuft korrekt.
  Spec requirement: Das Gerät der anlegenden Person läuft weiter.
  Conflict: Sonde tab_abfrage (Antwort 12 s verzögert).
  Remediation: Absicht zum Ersetzen im Gerätespeicher vermerken, oder als Grenze in die Spec.

Ohne Befund: zweites Antippen während einer langsamen Anfrage (2 POSTs, Endzustand richtig).

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

AC-1 bis AC-13 und AC-15 belegt, AC-14 nachgelagert. 21 gezielte Tests bestanden, 0 fehlgeschlagen, 0 übersprungen; die ganze Testreihe läuft separat. Nicht blockierend: F001 (MEDIUM, Haken während des laufenden Wechsels geht verloren), F002 und F003 (LOW, zweiter Tab). F001 sollte vor der Auslieferung behoben werden.

## Geprüfte Dateien

- sha256:78f1d1c4ea3807dfb2e82ff9a5c59dd180a52386431620b18ec589d03ad4e1b8  paula/dienst.py
- sha256:d3d8e16238bc325b4e5502685e42cb812a6ce5a16443c27b5bb035b7658eaffb  paula/speicher.py
- sha256:cdafc97964986b4683740d5cd99fed1c791aac2394ee0c6e03fb7979ea6b4e39  paula/texte_de.py
- sha256:c320928bab7a7658f1d49fc1592acd760ca5b168dae86744ba59add671668c13  paula/texte_en.py
- sha256:7f43820e2c4e9c572226d7f4c2221d117f7211530d95c1acbfc64b3d8fee97fd  paula/web/app.js

## Prüfbasis

- base: 79044c8bfbf9f52ee71e6f571dd7d0b397b63693
- blob:c93cb19e52821e8280dafe9de1c819f66d3580bc  paula/dienst.py
- blob:fb0e5a00c0be102d8a4dacb48daf0773f5fb5d34  paula/speicher.py
- blob:c0deebaa4a9d40ed85c01f7626bcdbfe60d62a6f  paula/texte_de.py
- blob:d1a1c5b08ea287e565b1aea1c3a11aab7b6b8f76  paula/texte_en.py
- blob:f0c481345adf76096c3902822396ed082008d12a  paula/web/app.js
- fp:ff97429d8de03459b2145cba252051e3eaab8720e82d3fad092359c34e1f926a  paula/dienst.py
- fp:5439f532f6d11d9a80d9b228c46788e45411b360bcea8bdfb85bac3717ad8828  paula/speicher.py
- fp:19816ed5b255458d1c7e5ac987ffdd83db44114be3b9a838ef12faaae8dceb11  paula/texte_de.py
- fp:af29f53a36b89532a8f55c183e1dadd7fac2c751d2fa41f066f2878a32268811  paula/texte_en.py
- fp:5d262642f496f7823190434a59f24a0841b53c18efb88e7cdbeb0c1483b940e8  paula/web/app.js
