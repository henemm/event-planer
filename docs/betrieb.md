# Paula plant: Betrieb einer Instanz

Wie Paula auf einem eigenen Server läuft. Vorlagen liegen in `betrieb/`; sie enthalten nur Platzhalter. Adresse, Schlüssel und Zugangsdaten stehen nur in der Datei `einstellungen.env` auf dem Server, nie im Repo (es ist öffentlich) und nie im Chat.

Gedacht ist: neben Frieda auf demselben Server, unter einer eigenen Unteradresse (etwa `paula.<Domain>`), mit nginx davor und HTTPS von Let's Encrypt; Mails über den Mail-Dienst Brevo (Entscheidungen des Product Owners vom 5.12.2026). Eingerichtet wird von einer Claude-Sitzung auf dem Server nach Teil B; der Product Owner erledigt nur Teil A.

## A. Was der Product Owner selbst tut

1. **Adresse anlegen.** Beim Anbieter der Domain einen neuen Eintrag für die Unteradresse `paula` anlegen, der auf denselben Server zeigt wie Frieda (am einfachsten: den Eintrag von Frieda abschreiben, nur mit dem Namen `paula`). Es dauert bis zu einer Stunde, bis er überall gilt.
2. **Brevo einrichten.** Auf brevo.com ein kostenloses Konto anlegen. Unter „Absender, Domains“ die eigene Domain hinzufügen; Brevo zeigt dann zwei oder drei Einträge, die beim Anbieter der Domain dazukommen (wie in Schritt 1). Danach unter „SMTP & API“ einen SMTP-Schlüssel erzeugen. Login und Schlüssel nicht in den Chat schreiben.
3. **Claude auf dem Server starten** (wie bei Frieda) und sagen: „Richte Paula plant nach `docs/betrieb.md` im Repo `henemm/event-planer` ein, Teil B.“ Claude fragt nach der Adresse und meldet, wann der Brevo-Zugang eingetragen werden muss.
4. **Brevo-Zugang eintragen.** Claude nennt die Datei und die zwei Zeilen; Login und SMTP-Schlüssel trägst du dort selbst ein (oder diktierst sie Claude auf dem Server, nicht hier).
5. **Ausprobieren** nach Teil C.

## B. Einrichtung auf dem Server (für die Claude-Sitzung dort)

Platzhalter: `<ORDNER>` ist `/srv/paula`, `<ADRESSE>` die Unteradresse ohne `https://`. Alles als root, außer wo `paula` steht.

1. **Voraussetzungen prüfen:** Python ab 3.12 mit `venv`, `git`, `nginx`, `certbot` mit nginx-Erweiterung, Zeitzonen-Daten (`tzdata`). Der Server muss nach außen per HTTPS die Push-Dienste der Browser erreichen (Google, Apple, Mozilla, Microsoft) und `smtp-relay.brevo.com` auf Port 587. Port 8717 darf nicht belegt sein (sonst `PAULA_PORT` und die nginx-Vorlage anpassen).
2. **Benutzer und Ordner:** `useradd --system --home <ORDNER> --shell /usr/sbin/nologin paula`; Ordner `<ORDNER>/software`, `<ORDNER>/python`, `<ORDNER>/daten`, `<ORDNER>/sicherung`, alle `paula` gehörend, `daten` und `sicherung` mit Rechten 700.
3. **Software:** `git clone --branch main https://github.com/henemm/event-planer <ORDNER>/software` (öffentlich, ohne Anmeldung); `python3 -m venv <ORDNER>/python`; `<ORDNER>/python/bin/pip install -r <ORDNER>/software/requirements.txt`. Browser für Playwright werden auf dem Server nicht gebraucht.
4. **Einstellungen:** `betrieb/einstellungen.beispiel` nach `<ORDNER>/einstellungen.env` kopieren, Besitzer `paula`, Rechte 600. Eintragen: `PAULA_DATEN=<ORDNER>/daten/paula.sqlite`, `PAULA_ADRESSE=https://<ADRESSE>`, `PAULA_PUSH_KONTAKT` und `PAULA_ABSENDER` mit einer Adresse der bei Brevo bestätigten Domain. Die zwei Schlüssel direkt in die Datei schreiben, ohne sie anzuzeigen:
   - `PAULA_BETREIBER_SCHLUESSEL` (Admin-Schlüssel): `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`
   - `PAULA_PUSH_SCHLUESSEL`: `cd <ORDNER>/software && <ORDNER>/python/bin/python -m paula push-schluessel` (einmalig, nie wieder wechseln).
   `PAULA_SMTP_BENUTZER` und `PAULA_SMTP_PASSWORT` trägt der Product Owner ein (Teil A, Schritt 4). Den Admin-Schlüssel braucht er für die Seite `/admin`: ihm sagen, wie er ihn auf dem Server selbst nachliest (`sudo grep BETREIBER <ORDNER>/einstellungen.env`), nicht in den Chat.
5. **Systemdienst:** `betrieb/paula.service`, `paula-sichern.service` und `paula-sichern.timer` nach `/etc/systemd/system/` kopieren, `__BENUTZER__` durch `paula` und `__ORDNER__` durch `<ORDNER>` ersetzen; `systemctl daemon-reload`; `systemctl enable --now paula paula-sichern.timer`. Prüfen: `curl -s http://127.0.0.1:8717/api/gesundheit` meldet `{"ok": true}`, `journalctl -u paula` ist ohne Fehler.
6. **nginx und HTTPS:** `betrieb/nginx-paula.conf` nach `/etc/nginx/sites-available/paula` kopieren, `__ADRESSE__` ersetzen, nach `sites-enabled` verlinken, `nginx -t`, `systemctl reload nginx`; dann `certbot --nginx -d <ADRESSE>`. Liegen die Bausteine von Frieda anders (etwa in `conf.d/`), dorthin, wo nginx auf diesem Server seine Seiten einbindet; die Zeilen `limit_req_zone` gehören in den http-Block. Paula hat ihre eigene Adresse; nginx reicht alles durch (`/`, `/link`, `/admin`, `/sw.js`, `/e/…`, `/app/…`, `/api/…`, `/kalender/…`, `/mcp/…`).
7. **Prüfen von außen:** `https://<ADRESSE>/api/gesundheit`; `https://<ADRESSE>/` leitet zu „Link verloren?“; `https://<ADRESSE>/api/push` liefert einen Schlüssel (nicht `null`). Sobald der Brevo-Zugang eingetragen ist: `systemctl restart paula`, auf `/admin` ein Test-Event anlegen, in dessen App unter „Titel und Zeitraum“ eine eigene Adresse eintragen, auf `/link` die Links anfordern; kommt nichts an, steht der Grund in `journalctl -u paula` (`paula.mail`).
8. **Sicherung:** Der Timer legt täglich um 3:17 eine geprüfte Kopie nach `<ORDNER>/sicherung/paula-<datum>.sqlite` (die letzten 14 bleiben). Von Hand: `systemctl start paula-sichern`. Das Server-Backup muss `<ORDNER>/sicherung/` und `<ORDNER>/einstellungen.env` mitnehmen (ohne den Push-Schlüssel verlieren alle Geräte ihre Erinnerungen). **Zurückholen:** `systemctl stop paula`; die Sicherung als `<ORDNER>/daten/paula.sqlite` einsetzen, `paula.sqlite-wal` und `paula.sqlite-shm` daneben löschen, Besitzer `paula`; `systemctl start paula`.
9. **Admin-Konnektor** (Events über Claude anlegen): In der Claude-App des Product Owners als Konnektor `https://<ADRESSE>/mcp/<Admin-Schlüssel>` hinzufügen. Er trägt die Adresse selbst ein.

**Neue Version einspielen** (nach jedem Paket, das in `main` ist): `sudo -u paula git -C <ORDNER>/software pull --ff-only origin main`; `<ORDNER>/python/bin/pip install -r <ORDNER>/software/requirements.txt`; `systemctl restart paula`; dann Schritt 7. Die Datenbank hebt ihr Schema beim Start selbst an; vorher sichern (`systemctl start paula-sichern`).

## C. Ausprobieren mit dem Product Owner (nach der Einrichtung)

Auf einem Android-Gerät und einem iPhone, mit einem Test-Event von der Seite `/admin`:

1. Link öffnen, Namen wählen, „App installieren“ (iPhone: Teilen, „Zum Home-Bildschirm“), die App vom Startbildschirm öffnen.
2. In den Einstellungen „Erinnerungen“, „Auf diesem Gerät einschalten“, Mitteilungen erlauben.
3. Einen eigenen Eintrag mit Uhrzeit in etwa 35 Minuten anlegen (Erinnerung kommt 30 Minuten vorher), die Mitteilung abwarten und antippen: Die App öffnet das Event.
4. Flugmodus an, einen Eintrag abhaken („Ohne Netz, Haken werden nachgetragen“), Flugmodus aus: Der Haken ist nach ein paar Sekunden auch auf dem anderen Gerät da.
5. „Link verloren?“ mit der eigenen Adresse ausprobieren.

Was dabei auffällt, beheben (in einer Sitzung mit dem Repo), dann „Neue Version einspielen“.
