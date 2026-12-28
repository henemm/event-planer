# Teil B: Entwurf der sichtbaren Stellen, eigene Prüfung gegen das Bedienkonzept

Stand 28.12.2026. Nur zur eigenen Prüfung (Auflage des Leitstands), keine Vorlage an den Product Owner. Erfundene Daten:
Event „Hüttenwochenende“, Person „Marta“.

## Dialog „Mit Claude verbinden“ (Schalter an)

1. Abschnitt „Anmelden statt Adresse“ mit einem Satz und dem gefüllten Hauptknopf „Code erzeugen“.
2. Nach dem Tipp: „Dein Code: K7MPQ2XR. Gültig bis 10:10.“, darunter die feste Adresse `<basis>/mcp` mit „Kopieren“.
3. Darunter wie heute: Hinweis, Adresse der Verbindung mit „Kopieren“, Hinweis zum Aufnehmen.
4. Abschnitt „Verbundene Claude-Apps“: je Anmeldung eine Karte (Name, „verbunden seit 28.12.2026“,
   „zuletzt benutzt 28.12.2026“, Knopf „Trennen“), ohne Anmeldung der Satz „Noch keine Anmeldung.“, immer die
   Karte „Über Adresse“ mit „Trennen“.
5. „Trennen“ öffnet die Rückfrage „Verbindung trennen?“ mit dem Text je Art, rotem Knopf „Trennen“ und „Abbrechen“
   (Fokus). Nach dem Ja: Karte weg bzw. neue Adresse sichtbar, kurze Meldung „Verbindung getrennt.“; ein Fehler steht
   am Knopf.

Schalter aus: der Dialog bleibt wie heute (nur Adresse); die App erkennt das am Feld `anmeldung` der Adressen-Antwort (ein erwarteter 404 der Liste erschiene im Browser als Fehler).

## Abgleich

| Regel | Ergebnis |
|---|---|
| BED-09 Seltene Funktionen im Konto-Menü | Bleibt im bestehenden Punkt „Mit Claude verbinden“ der Einstellungen |
| BED-07 Fenster | Kein neues Blatt; alles im offenen Dialog, nur die Rückfrage liegt darüber |
| BED-06 Rückfrage | Nur vor dem unumkehrbaren Trennen, Fenster in der Mitte, Knopf nennt die Folge, Fokus auf „Abbrechen“; Muster `ersetzenFragen` |
| BED-15 Knöpfe | Ein gefüllter Hauptknopf („Code erzeugen“); „Kopieren“ und „Trennen“ zurückhaltend |
| BED-05 Fehler | Direkt am Knopf („Code erzeugen“ bzw. „Trennen“), nie als Fenster |
| BED-04 Bestätigung | „Verbindung getrennt.“ als kurze Zeile unten (`melden`) |
| BED-16 Leere Liste | Ein Satz an Stelle der Liste; der Weg zum ersten Eintrag ist der Knopf darüber |
| BED-13 Handlungen am Eintrag | „Trennen“ als sichtbarer Knopf je Karte |
| PWA-10 / PWA-19 | Jeder Zugang (Anmeldung und Adresse) lässt sich in der App zurückziehen; Vorbild `unified-inbox-app:inbox/oberflaeche/app.js#zugang` (Karte mit Name, „zuletzt“, Widerruf mit Rückfrage) |

Ergebnis: Der Entwurf wendet nur bestehende Regeln an; nichts davon geht zur Auswahl an den Product Owner.

## Technische Festlegungen

- „zuletzt benutzt“ ist die Ausgabe des jüngsten Tokens der Familie (Ablauf des jüngsten Refresh minus 90 Tage).
  Claude holt nach jeder abgelaufenen Stunde Nutzung ein neues Paar, also stimmt der Tag ohne neue Spalte und ohne
  Schreibzugriff bei jedem Aufruf. Ohne Angabe zeigt die Karte „noch nie benutzt“.
- Die Liste liefert zusätzlich die feste Adresse `<basis>/mcp`, damit die App sie nicht selbst zusammensetzt.
