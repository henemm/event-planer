# Adversary Dialog — zeitgrenze-anfragen
Spec: docs/specs/fast/zeitgrenze-anfragen.md
Datum: 2026-12-28 01:50

## Checkliste
- [x] **AC-1:** GIVEN die App ist geladen / WHEN eine Änderung (Eintrag anlegen) gesendet wird und der Dienst gar nicht antwortet / THEN erscheint nach rund 10 s die Meldung „Ohne Netz geht nur Abhaken.“ und die Zeile „Ohne Netz“, ohne Fehler im Browser. — Beleg: 6 passed
- [x] **AC-2:** GIVEN die App ist geladen / WHEN der Dienst Köpfe schickt, der Inhalt der Antwort aber nie fertig wird / THEN endet die Anfrage ebenso nach rund 10 s mit derselben Meldung. — Beleg: 6 passed
- [x] **AC-3:** GIVEN die Seite „Event anlegen“ (/neu) / WHEN beim Senden der Dienst nicht antwortet / THEN zeigt sie nach rund 10 s „Keine Verbindung. Bitte gleich noch einmal versuchen.“ und bleibt bedienbar. — Beleg: 6 passed
- [x] **AC-4:** GIVEN eine Antwort kommt nach 9 s / WHEN die Zeitgrenze von 10 s gilt / THEN wird sie normal verarbeitet (kein Abbruch vor der Grenze). — Beleg: 6 passed
- [x] **AC-5:** Kein `fetch(` in `app.js` und `seite.js` außerhalb des Bausteins (Test über den Quelltext); alle bestehenden Tests bleiben grün. — Beleg: 681 passed

## Dialog

### Runde 1
**Adversary:** Nachprüfung aller 4 Dateien: Zeitgrenze-Tests, Baustein, Notiz 18 wörtlich, Sammlung.
**Implementierer:** `-k zeitgrenze`: 6 passed. Kein fetch( außer im Baustein (app.js:266, seite.js:56). Notiz 18 (de/en, datum, satz, punkt.1) stimmt wörtlich mit der Klarstellung überein; notizen_stand.json enthält 69835f752a03bc3a: 18. Sammlung laut test-run-output.txt: 681 passed.
Code reference: paula/web/app.js:266
Code reference: paula/web/seite.js:56
Code reference: paula/texte_de.py:234
Code reference: paula/texte_en.py:233

### Runde 2
**Adversary:** Gegenprobe: unbehandelte Ablehnungen nach abgebrochenem fetch, 4xx/5xx- und 304-Pfad, Netzfehler-Pfad auf seite.js.
**Implementierer:** Gezielter Lauf `-k "zeitgrenze or netz or 304 or fehler or keine_verbindung"`: 15 passed, 0 failed; die Zeitgrenze-Tests prüfen `seite.fehler` leer (keine pageerror, also keine unbehandelte Ablehnung nach abort). Im Code hängt Promise.race Handler an Abruf und Uhr, clearTimeout im finally. 304 liefert weiter null (lesen gibt null, kein json-Lesen), bei 4xx/5xx kommt die Meldung weiter aus inhalt.meldung (lesen fängt Lesefehler mit catch -> {}); seite.js api wirft bei Netzfehler/Zeitablauf `netz: true` mit t('fehler.netz') (AC-3 Test grün). Kein Versuch, die Umsetzung zu brechen, hat funktioniert.
Code reference: paula/web/app.js:266
Code reference: paula/web/seite.js:56
Code reference: paula/texte_de.py:234
Code reference: paula/texte_en.py:233

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Alle 4 Dateien geprüft, AC-1..AC-5 und Notiz 18 belegt.

## Geprüfte Dateien

- sha256:bcb3d573c3a9575a90690a7848700dc6a0531dfe9c8d074b8b539c3e87ad8bbd  paula/texte_de.py
- sha256:19816d26445a471bc42057d4d8caec01fe5bc45a29f4d60daf3871c64b29abda  paula/texte_en.py
- sha256:325be1294ba369b8747a8b2e183a20bec4c3bad7d38e5ec9360a197535014e0e  paula/web/app.js
- sha256:a0595720decdda395808552bdd470221bc62683fb77736eee91e1f37fbed2e0c  paula/web/seite.js

## Prüfbasis

- base: 7422b110f94c5698ce03030e06bf0e46bd4e10e1
- blob:4d006f7114b85ea6f60cedd7040906879bcc85bc  paula/texte_de.py
- blob:549dcb2679dc2ac776d1a549ec5f6a62f0764334  paula/texte_en.py
- blob:8dc56f6f9baf536c75ef533c8cbd41b964743596  paula/web/app.js
- blob:1c4c4df39398ccacd37e593d3d84ac33c8da2860  paula/web/seite.js
- fp:d2d688917ae4c0710762e96dd7d99e91011abd10091cc52be368d7637e8c0955  paula/texte_de.py
- fp:0a45d47711519d0515bfd012e16d7488a068989ac973422472b6dcb14b527df2  paula/texte_en.py
- fp:cba5fe55a91dbaf858e3c3f0793bbe7de8f2cdf8e138fa1a0a8c8a6c6ba3aea0  paula/web/app.js
- fp:d0442ef1753bc422a46e0c0d43772ab80ec6ae46dae1bf559c868d173458ec87  paula/web/seite.js

## Verdict
**VERIFIED**

Zweite Runde (Gegenprobe) bestanden, alle 4 Dateien geprüft.

## Geprüfte Dateien

- sha256:bcb3d573c3a9575a90690a7848700dc6a0531dfe9c8d074b8b539c3e87ad8bbd  paula/texte_de.py
- sha256:19816d26445a471bc42057d4d8caec01fe5bc45a29f4d60daf3871c64b29abda  paula/texte_en.py
- sha256:325be1294ba369b8747a8b2e183a20bec4c3bad7d38e5ec9360a197535014e0e  paula/web/app.js
- sha256:a0595720decdda395808552bdd470221bc62683fb77736eee91e1f37fbed2e0c  paula/web/seite.js

## Prüfbasis

- base: 7422b110f94c5698ce03030e06bf0e46bd4e10e1
- blob:4d006f7114b85ea6f60cedd7040906879bcc85bc  paula/texte_de.py
- blob:549dcb2679dc2ac776d1a549ec5f6a62f0764334  paula/texte_en.py
- blob:8dc56f6f9baf536c75ef533c8cbd41b964743596  paula/web/app.js
- blob:1c4c4df39398ccacd37e593d3d84ac33c8da2860  paula/web/seite.js
- fp:d2d688917ae4c0710762e96dd7d99e91011abd10091cc52be368d7637e8c0955  paula/texte_de.py
- fp:0a45d47711519d0515bfd012e16d7488a068989ac973422472b6dcb14b527df2  paula/texte_en.py
- fp:cba5fe55a91dbaf858e3c3f0793bbe7de8f2cdf8e138fa1a0a8c8a6c6ba3aea0  paula/web/app.js
- fp:d0442ef1753bc422a46e0c0d43772ab80ec6ae46dae1bf559c868d173458ec87  paula/web/seite.js
