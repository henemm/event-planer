# Kontext: Name des Events auf dem Startbildschirm (Issue #59)

Teil von Epic #57. Schwester-Issue #60 (eigenes Symbol je Event) baut auf demselben Manifest auf und folgt danach.

## Anliegen
Wer ein Event auf den Startbildschirm legt, bekommt „Paula“ bzw. „Paula plant“ vorgeschlagen. Gewünscht: der Titel des
Events; das Symbol öffnet das Event, dessen Namen es trägt.

## Betroffene Stellen
| Stelle | Heute |
|---|---|
| `paula/dienst.py` `_manifest` (`/e/<s>?manifest`) | `name` „Paula plant“, `short_name` „Paula“, `id` und `scope` `/`, `start_url` `/e/<s>`, `no-cache` |
| `paula/web/index.html` | fest `apple-mobile-web-app-title` „Paula plant“, `<link rel="manifest" href="?manifest">` |
| `paula/web/app.js` `zeichnen` | setzt `document.title` auf „<Titel> · Paula plant“, die Meta-Angabe nicht |
| `paula/web/app.js` Start (`MERK_ZULETZT`, `paula.gestartet`) | installierte App springt einmal je Start ins zuletzt geöffnete Event |
| `paula/web/sw.js` | Gerüst je Version einmal im Vorrat; `/e/…` mit Zusatz (`?manifest`) geht ins Netz |
| Texte `app.installieren.*`, `app.installhinweis.*`, `app.info.schritt.3`, `app.erinnerungen.iphone` (de, en) | „Paula plant liegt dann … auf dem Startbildschirm“ |
| `docs/umsetzung.md`, „Installierbar“ | hält „eine App, nicht eine je Event“ fest |

`paula.zuletzt` nutzt auch die Infoseite (Startknopf); der Merker selbst muss bleiben.

## Vorhandene Tests
- `tests/test_dienst.py` (Manifest, ab Zeile 268)
- `tests/test_oberflaeche.py::test_installierte_app_springt_in_das_zuletzt_geoeffnete_event` hält den Sprung fest und
  kippt, falls er wegfällt
- `tests/notizen_stand.json`: Änderungen an App-Dateien oder App-Texten brauchen eine neue Änderungsnotiz (Issue #24)

## Verwandte Specs
`docs/specs/feature/installieren-hinweis.md` (#26), `docs/specs/bugfix/sw-vorrat-nur-app.md`,
`docs/specs/fast/infoseite-startknopf.md`.

## Stand der Recherche (Websuche 16.12.2026)
- Welche Angabe iOS beim Ablegen nimmt, wenn Meta-Angabe und Manifest beide da sind, ist nirgends verbindlich belegt:
  im Simulator messen (iOS 27.2 und 26.5 sind vorhanden), mit unterscheidbaren Werten je Quelle.
- Auf iOS hat jedes abgelegte Symbol seinen eigenen Speicher. Ob `id` dort etwas bewirkt, ist nicht belegt.
- Chrome erkennt eine installierte App an der `id`; gleiche `id` heißt gleiche App. Ändern sich bei gleicher `id` `name`,
  `short_name` oder `start_url`, aktualisiert Chrome die vorhandene App.
  (https://developer.chrome.com/docs/capabilities/pwa-manifest-id, https://web.dev/articles/manifest-updates)
- Mehrere Apps mit überlappendem `scope` auf einer Adresse gelten in der Chromium-Diskussion als mehrdeutig und besser
  zu vermeiden. (https://groups.google.com/a/chromium.org/g/pwa-dev/c/e_TLLm3ZR1E)

## Risiken und offene Fragen
1. Bleibt `id` `/`, benennt Chrome auf Android eine abgelegte App womöglich um, sobald ein anderes Event geöffnet wird.
   Eine `id` je Event vermeidet das, macht aus schon abgelegten Apps aber eine andere App (Folgen prüfen).
2. `scope` je Event trennt sauber, „Event wechseln“ verlässt dann aber die App; `scope` `/` überlappt.
3. Der Sprung ins zuletzt geöffnete Event widerspricht einem Symbol mit Event-Namen. Schon abgelegte „Paula“-Symbole
   verlieren ohne ihn ihr bisheriges Verhalten.
4. Mitteilungen hängen am Gerät (Push-Abo je Service Worker) und öffnen das Event des Links: Verhalten bei mehreren Apps.
5. Der Titel muss gesetzt sein, bevor „Teilen“ getippt wird, auch beim Start aus dem Vorrat und nach Umbenennung.
6. Lange Titel werden unter dem Symbol gekürzt: Darstellung messen.

## Analysis

### Art
Feature (sichtbare Änderung), Teil von Epic #57.

### Messung im iOS-Simulator (16.12.2026, eigene Simulatoren, erfundene Werte je Quelle)
Aufbau und Bilder: `docs/artifacts/event-name-startbildschirm/` (`messung-*`).

| Frage | Ergebnis |
|---|---|
| Meta-Angabe oder Manifest? | **`short_name` des Manifests gewinnt** gegen Meta-Angabe, `name` und `<title>` (iOS 27.2 und 26.5). Deshalb heute „Paula“. |
| Ohne Manifest | Die Meta-Angabe gilt, auch wenn JavaScript sie erst nach dem Laden setzt (iOS 27.2). |
| Zeitpunkt | Das Manifest wird **einmal beim Laden der Seite** geholt. Ein später geänderter `href` oder ein ersetztes `<link>` wirkt nicht (iOS 27.2). |
| Mehrere Symbole bei gleicher `id` `/` | Bestehen nebeneinander, jedes öffnet seine `start_url` und hat einen eigenen Speicher (iOS 27.2). |
| Enger `scope` je Event | Beim Wechsel in ein anderes Event legt iOS eine Browser-Ansicht mit Adresse und Leisten über die App (iOS 27.2). |
| Lange Titel | Im Vorschlag vollständig, unter dem Symbol nach etwa 14 Zeichen mit „…“ gekürzt (iOS 27.2). |

Android ist nicht gemessen (kein Emulator vorhanden). Belegt aus Doku und Chromium-Quelltext: Die `id` bestimmt, welche
App es ist; bei gleicher `id` würde Chrome die vorhandene App umbenennen. Das Menü zum Installieren richtet sich nach der
`id` der Seite (`AppMenuPropertiesDelegateImpl.buildAddToHomescreenListItem`). Welche von mehreren Apps mit gleichem
`scope` Android für einen fremden Link öffnet, ist nicht festgelegt; der Inhalt ist in jedem Fall das Event des Links.

### Technischer Ansatz (Empfehlung)
1. `_manifest`: `name` und `short_name` = Titel des Events, `id` = `/e/<s>`, `start_url` unverändert, `scope` bleibt `/`.
2. `app.js` `zeichnen`: setzt `apple-mobile-web-app-title` auf den Titel (Rückfall, falls das Manifest nicht lädt).
3. `app.js` Start: der Sprung ins zuletzt geöffnete Event entfällt samt `paula.gestartet`; `paula.zuletzt` bleibt (Infoseite).
4. Texte de/en zum Ablegen auf „das Event“ umstellen, Änderungsnotiz, `docs/umsetzung.md`, Tests.

Das Manifest geht immer ins Netz (der Service Worker fasst Adressen mit Zusatz nicht an). Es trägt deshalb auch dann den
aktuellen Titel, wenn die Seite aus dem Vorrat kommt.

### Verworfen
- **Nur Name ändern, Sprung behalten:** Ein Symbol „Weihnachtstage“ öffnete nach einem Wechsel „Gartenfest“.
- **`id` `/` behalten:** Auf Android änderte sich der Name des vorhandenen Symbols beim Öffnen eines anderen Events.
- **`scope` je Event:** Eventwechsel verlässt auf dem iPhone die App (gemessen).

Kippt die Entscheidung „eine App, nicht eine je Event“ (`docs/umsetzung.md`, „Installierbar“).

### Folgen
- Schon abgelegte „Paula“-Symbole bleiben, behalten ihren Namen und öffnen fest das Event, aus dem sie entstanden.
- Auf dem iPhone fragt jedes neue Symbol einmal nach dem Namen und braucht Erinnerungen eigens eingeschaltet (eigener
  Speicher je Symbol). Das ist heute bei einem zweiten Symbol genauso.
- Grenze: Wird das Event umbenannt, während die Seite offen ist, gilt der neue Titel erst nach erneutem Laden der Seite.

### Umfang
App-Code: `paula/dienst.py`, `paula/web/app.js`, `paula/texte_de.py`, `paula/texte_en.py`; etwa ±40 Zeilen. Dazu Tests und
Doku. Risiko mittel: Verhalten schon abgelegter Symbole ändert sich; Android ungemessen.

### Entscheidung des Product Owners (16.12.2026)
Variante A und die Texte aus dem Entwurf. Verbindlicher Wortlaut de/en: https://github.com/henemm/event-planer/issues/59#issuecomment-7767841010
