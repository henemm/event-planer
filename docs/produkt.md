# Event-Planer: Produktbild

Arbeitstitel „Event-Planer“; der Name wird in der Designphase gewählt.
Stand: Ergebnis der Abstimmung mit dem Product Owner vom 5.12.2026.

## Wozu

Private, mehrtägige Events gemeinsam planen: eine Weihnachtsfeier, die Weihnachtsfeiertage, ein Familienfest.
Alle Beteiligten sehen denselben Plan als Board, in dem jeder Tag eine Spalte ist, und haken ab, was erledigt ist.
Der Planer lässt sich vollständig in der Web-App bedienen und ebenso vollständig im Gespräch über die Claude-App (MCP-Konnektor).
Die Grundmechanik folgt Frieda Reist (Konnektor, Kalender-Abo, Web-App zum Installieren, getrennte Texte je Sprache); der Planer enthält wie Frieda keine eigene KI.

## Grundsätze

- **Einfachheit vor Umfang.** Die Darstellung soll auf einen Blick verständlich sein; wenig Einstellungen, keine Schulung.
- **Wenig Sicherheit, bewusst.** Es geht um private Feiern, nicht um vertrauliche Daten. Wer den Link hat, ist dabei.
- **Zwei gleichwertige Türen.** Alles, was die Web-App kann, kann auch der Konnektor, und umgekehrt.
- **Alle sehen alles.** Jede Person liest auch die Einträge der anderen; Filter machen es persönlich.
- **Handy, Tablet und Desktop.** Die Web-App funktioniert auf allen drei gleichermaßen und in vollem Umfang; auf dem Handy steht ein Tag im Vordergrund, auf großen Bildschirmen der ganze Zeitraum.

## Events und Personen

- Eine Installation trägt mehrere Events. Ein Event hat Titel, Zeitraum (erster bis letzter Tag) und eine Liste von Personen.
- **Neue Events legt nur der Betreiber an** (über Claude oder eine geschützte Seite).
- **Innerhalb eines Events dürfen alle alles:** Einträge anlegen, ändern, verschieben, abhaken, Personen, Arten und Zusatzfelder ergänzen.
- **Anmeldung in der Web-App:** ein gemeinsamer Link je Event. Beim ersten Öffnen tippt man seinen Namen in der Personenliste an (oder trägt sich neu ein); das Gerät merkt ihn sich. Der Name lässt sich später wechseln.
- **Anmeldung in der Claude-App:** Jede Person kann den Planer mit ihrem eigenen Claude verbinden. Dafür gibt es je Person eine eigene Verbindungsadresse, die die Web-App anzeigt; der Planer weiß dadurch, wer spricht („meine Aufgaben“).

## Das Board

- **Jeder Tag des Events ist eine Spalte**, mit Wochentag und Datum im Kopf; es soll wie ein Kalender wirken.
- **Spalte „Vorher“** vor dem ersten Tag: alles, was vor dem Event erledigt sein muss und keinen festen Tag hat, auf Wunsch mit Frist.
- **Ansichten:** gesamter Zeitraum (alle Spalten nebeneinander) oder ein einzelner Tag.
- **Filter:** nur meine Einträge; Erledigtes ausblenden; vergangene Tage ausblenden (so voreingestellt).
- **Verschieben** eines Eintrags auf einen anderen Tag durch Ziehen.
- **Abhaken** mit einem Tipp direkt auf der Karte.
- Innerhalb einer Spalte stehen die Einträge in der Reihenfolge des Tages: möglichst früh, vormittags, feste Uhrzeiten an ihrer Stelle, nachmittags, abends; ohne Zeitangabe („irgendwann“) am Ende.

## Der Eintrag

Jeder Eintrag hat dieselben festen Felder, dazu die Zusatzfelder des Events.

| Feld | Auf der Karte | Bemerkung |
|---|---|---|
| Titel | ja | Pflicht |
| Tag | Spalte | ein Tag des Events oder „Vorher“ |
| Zeit | ja | entweder Uhrzeit mit Dauer oder eine grobe Tageszeit: möglichst früh, vormittags, nachmittags, abends, irgendwann |
| Zuständige | ja | keine, eine oder mehrere Personen; „alle“ ist möglich |
| Art | Farbe | z. B. Programm, Essen, Einkauf, Aufgabe; je Event frei benennbar |
| Erledigt | Haken | jeder Eintrag ist abhakbar, auch Termine |
| Ort | nein | |
| Notiz | nein | |
| Unterpunkte | Zähler (2/5) | kleine Liste zum Abhaken, z. B. Einkaufsliste |
| Frist | ja, in „Vorher“ | nur für Einträge in der Spalte „Vorher“ |
| Zusatzfelder | einstellbar | je Event eigene Felder (z. B. „Kosten“, „Wer bringt mit“); je Feld ist festgelegt, ob es auf der Karte steht |

Eine Uhrzeit hat immer eine Dauer (Vorgabe eine Stunde), weil der Kalendereintrag sie braucht.

## Arten

Eine Art gehört zum Event und legt fest: Bezeichnung, Farbe und ob ihre Einträge im Kalender erscheinen.
Ein neues Event bringt einen kleinen Satz üblicher Arten mit, der sich ändern lässt.

## Kalender

- Jede Person kann den Kalender des Events in ihrer Kalender-App abonnieren und wählt dabei: alles oder nur meins (Einträge, für die sie zuständig ist, und Einträge für alle).
- Im Abo stehen nur Einträge der Arten, die für den Kalender freigegeben sind.
- Einträge mit Uhrzeit stehen mit Beginn und Dauer im Kalender, Einträge mit grober Tageszeit als ganztägige Termine mit der Angabe im Titel.
- Änderungen im Planer ersetzen den Kalendereintrag, statt ihn zu verdoppeln.

## Erste Version: Umfang

Dabei:

- Board mit Tages-Spalten, Spalte „Vorher“, Ansichten, Filter, Ziehen, Abhaken
- Einträge mit allen Feldern oben, Unterpunkten und Zusatzfeldern
- Konnektor für die Claude-App mit vollem Umfang (lesen, anlegen, ändern, abhaken, Events, Personen, Arten, Zusatzfelder)
- Kalender-Abo je Person
- **Erinnerungen** auf dem Handy, wenn ein eigener Eintrag bald ansteht oder eine Frist näherrückt
- **Ohne Netz nutzbar:** letzter Stand bleibt sichtbar, Haken werden nachgetragen, sobald wieder Netz da ist
- Web-App zum Installieren auf dem Startbildschirm (Progressive Web App)
- Deutsch und Englisch, je Person wählbar

Bewusst nicht in der ersten Version:

- Kommentare an Einträgen
- Rollen innerhalb eines Events
- Anmeldung mit E-Mail und Code

## Betrieb

Der Planer läuft neben Frieda auf demselben Server unter einer eigenen Adresse. Nichts Instanzspezifisches steht in diesem Repo.

## Ablauf des Vorhabens

1. Abstimmung (dieses Dokument)
2. Designphase: Entwurf des Boards und der Karte als Vorschau mit erfundenen Beispieldaten, dazu Namensvorschläge; gebaut wird erst nach Zustimmung des Product Owners
3. Umsetzung durch Claude, eigenständig bis zum laufenden Dienst
