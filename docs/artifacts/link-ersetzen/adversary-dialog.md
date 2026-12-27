# Adversary Dialog — link-ersetzen
Spec: docs/specs/feature/link-ersetzen.md
Datum: 2026-12-27 22:28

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
**Adversary:** Sind F001 und F002 wirklich behoben? Nachstellungen aus der ersten Prüfung wiederholen.
**Implementierer:** Commit 64fbe21. Sonde haken_waehrend: Eintrag beim Dienst erledigt (vorher nicht). Sonde tab_haken: Eintrag erledigt, zweiter Tab steht auf dem neuen Link. Gezielte Tests (Link ersetzen, Haken, ohne Netz, Abhaken, Notiz): 72 passed, 0 failed, 0 skipped.

F001 behoben: die Haken werden erst beim Umzug gelesen, während des Wechsels geht nichts an die alte Adresse.
Code reference: paula/web/app.js:55
Code reference: paula/web/app.js:162
F002 behoben: Haken folgen paula.umzug zum neuen Schlüssel, 404 bei ungültigem Link verwirft nichts.
Code reference: paula/web/app.js:126
Code reference: paula/web/app.js:171
F003 ist bewusst nicht gebaut: Sonde tab_abfrage zeigt es unverändert (LOW, neu Laden leitet weiter, erster Tab läuft korrekt).
Code reference: paula/web/app.js:286

### Runde 2
**Adversary:** Nebenwirkungen der Behebung: bleibt ein gelöschter Eintrag weiter ohne Haken, gehen Haken nach einem gescheiterten Ersetzen raus, gibt es Schleifen oder Fehler?
**Implementierer:** Eigene Sonden im Browser: Eintrag gelöscht (Haken entfällt, kein Neuladen); PATCH scheitert vor dem Ersetzen (Haken zieht um, kommt an); Ersetzen scheitert und dabei abgehakt (Haken kommt über den alten Link an, Seite bleibt); doppeltes Antippen unverändert richtig; keine Seitenfehler. Geht die Antwort verloren, obwohl der Dienst ersetzt hat, ist auch der Haken weg: fällt unter die bekannte Grenze der Spec (Gerät kennt den neuen Link nicht). Dienst, Speicher und Texte sind im Commit unverändert.

Confirmation: AC-1 belegt: test_link_ersetzen_behaelt_alle_inhalte, Speicher unverändert seit der ersten Prüfung. CONFIRMED
Code reference: paula/speicher.py:346
Confirmation: AC-2 belegt: test_alter_link_404_neuer_link_oeffnet grün; Sonde der ersten Prüfung (26 Routen) gilt, Dienst unverändert. CONFIRMED
Code reference: paula/dienst.py:445
Confirmation: AC-3 belegt: test_link_ersetzen_nur_mit_der_berechtigung_wie_beim_loeschen grün. CONFIRMED
Code reference: paula/speicher.py:353
Confirmation: AC-4 belegt: test_link_ersetzen_erneuert_alle_kalenderadressen grün. CONFIRMED
Code reference: paula/speicher.py:346
Confirmation: AC-5 belegt: test_link_ersetzen_loest_betroffene_verbindungen_auf grün. CONFIRMED
Code reference: paula/speicher.py:353
Confirmation: AC-6 belegt: Tests zum Abmelden und Wiederanmelden des Geräts grün. CONFIRMED
Code reference: paula/speicher.py:366
Confirmation: AC-7 belegt: test_link_zuschicken_nach_dem_ersetzen grün. CONFIRMED
Code reference: paula/speicher.py:346
Confirmation: AC-8 belegt: test_admin_sieht_nach_dem_ersetzen_den_neuen_link grün. CONFIRMED
Code reference: paula/dienst.py:632
Confirmation: AC-9 belegt: test_link_ersetzen_fragt_vorher_nach grün. CONFIRMED
Code reference: paula/web/app.js:1336
Confirmation: AC-10 belegt: test_link_ersetzen_geraet_der_anlegenden_person_laeuft_weiter grün, neue Tests zum Haken während der Anfrage und im zweiten Tab grün. CONFIRMED
Code reference: paula/web/app.js:54
Confirmation: AC-11 belegt: test_alte_adresse_leitet_auf_diesem_geraet_weiter grün. CONFIRMED
Code reference: paula/web/app.js:126
Confirmation: AC-12 belegt: test_fremdes_geraet_wird_bei_ersetztem_link_geleert grün, keine Schleife. CONFIRMED
Code reference: paula/web/app.js:286
Confirmation: AC-13 belegt: Textkatalog-Test und Notiz-Test grün (Stand 17 neu eingetragen). CONFIRMED
Code reference: paula/texte_de.py:307
Code reference: paula/texte_en.py:306
AC-14 ist nachgelagert: erst nach der Auslieferung prüfbar.
Confirmation: AC-15 belegt: test_link_ersetzen_scheitert_und_aendert_nichts grün; Sonde abgelehnt_offline_haken. CONFIRMED
Code reference: paula/web/app.js:1358

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

F001 und F002 behoben, keine neuen Befunde durch die Behebung. F003 (LOW) bleibt bewusst offen. 72 gezielte Tests bestanden, 0 fehlgeschlagen, 0 übersprungen; die ganze Testreihe läuft separat.

## Geprüfte Dateien

- sha256:78f1d1c4ea3807dfb2e82ff9a5c59dd180a52386431620b18ec589d03ad4e1b8  paula/dienst.py
- sha256:d3d8e16238bc325b4e5502685e42cb812a6ce5a16443c27b5bb035b7658eaffb  paula/speicher.py
- sha256:cdafc97964986b4683740d5cd99fed1c791aac2394ee0c6e03fb7979ea6b4e39  paula/texte_de.py
- sha256:c320928bab7a7658f1d49fc1592acd760ca5b168dae86744ba59add671668c13  paula/texte_en.py
- sha256:aa9f1224604ede6af59199d5a50888c287a9f12245ef7000eba5b72639bf6cdc  paula/web/app.js

## Prüfbasis

- base: 79044c8bfbf9f52ee71e6f571dd7d0b397b63693
- blob:c93cb19e52821e8280dafe9de1c819f66d3580bc  paula/dienst.py
- blob:fb0e5a00c0be102d8a4dacb48daf0773f5fb5d34  paula/speicher.py
- blob:c0deebaa4a9d40ed85c01f7626bcdbfe60d62a6f  paula/texte_de.py
- blob:d1a1c5b08ea287e565b1aea1c3a11aab7b6b8f76  paula/texte_en.py
- blob:dc60aa34160ecd626dce1d957c7b1a4f81747d64  paula/web/app.js
- fp:ff97429d8de03459b2145cba252051e3eaab8720e82d3fad092359c34e1f926a  paula/dienst.py
- fp:5439f532f6d11d9a80d9b228c46788e45411b360bcea8bdfb85bac3717ad8828  paula/speicher.py
- fp:19816ed5b255458d1c7e5ac987ffdd83db44114be3b9a838ef12faaae8dceb11  paula/texte_de.py
- fp:af29f53a36b89532a8f55c183e1dadd7fac2c751d2fa41f066f2878a32268811  paula/texte_en.py
- fp:15a573e9fd914726e09e71813dd458161067d4d355cadbc41042e31f70e00394  paula/web/app.js
