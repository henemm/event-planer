"""Erinnerungen: was wann für welches Gerät fällig ist, in der Sprache der Person. Alle Daten sind erfunden."""
from datetime import datetime, timezone

from paula import erinnern

GERAET = {"endpunkt": "https://fcm.googleapis.com/fcm/send/erfunden-1", "auth": "BTBZMqHH6r4Tts7J_aSIgg", "zeitzone": "Europe/Berlin",
          "p256dh": "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4"}


def berlin(text: str) -> datetime:
    """Uhrzeit in Berlin im Dezember (eine Stunde vor Weltzeit) als Weltzeit."""
    ort = datetime.fromisoformat(text)
    return ort.replace(hour=ort.hour - 1, tzinfo=timezone.utc)


def titel(planer, wann):
    return [(m.titel, m.text) for m in erinnern.faellige(planer, berlin(wann))]


def test_eintrag_mit_uhrzeit_dreissig_minuten_vorher(fest):
    planer, event, wer = fest
    nr = event["id"]
    planer.geraet_anmelden(nr, wer["Ida"], GERAET)
    geschenk = next(a["id"] for a in planer.arten(nr) if a["emoji"] == "🎉")
    e = planer.eintrag_anlegen(nr, {"titel": "Bescherung", "tag": "2026-12-24", "zeit": {"art": "uhrzeit", "beginn": "17:00", "dauer": 90},
                                    "alle": True, "art": geschenk, "ort": "Wohnzimmer"})
    planer.eintrag_anlegen(nr, {"titel": "Abwasch", "tag": "2026-12-24", "zeit": {"art": "uhrzeit", "beginn": "17:00", "dauer": 30}, "zustaendig": [wer["Karl"]]})
    assert titel(planer, "2026-12-24T16:29") == []
    assert titel(planer, "2026-12-24T16:30") == [("🎉 Bescherung um 17:00", "Wohnzimmer\nWeihnachten bei Ida")]
    assert titel(planer, "2026-12-24T16:59") == [("🎉 Bescherung um 17:00", "Wohnzimmer\nWeihnachten bei Ida")]
    assert titel(planer, "2026-12-24T17:00") == []  # verpasst ist verpasst
    assert titel(planer, "2026-12-23T16:45") == []
    planer.eintrag_aendern(nr, e["id"], {"erledigt": True})
    assert titel(planer, "2026-12-24T16:45") == []
    planer.eintrag_aendern(nr, e["id"], {"erledigt": False})
    planer.person_aendern(nr, wer["Ida"], {"erinnerung_eintrag": False})
    assert titel(planer, "2026-12-24T16:45") == []


def test_die_uhr_des_geraets_zaehlt(fest):
    planer, event, wer = fest
    nr = event["id"]
    planer.geraet_anmelden(nr, wer["Ida"], {**GERAET, "zeitzone": "America/New_York"})
    planer.eintrag_anlegen(nr, {"titel": "Bescherung", "tag": "2026-12-24", "zeit": {"art": "uhrzeit", "beginn": "17:00", "dauer": 90}, "alle": True})
    assert titel(planer, "2026-12-24T16:45") == []  # in New York ist es erst 10:45
    assert [m.titel for m in erinnern.faellige(planer, datetime(2026, 12, 24, 21, 45, tzinfo=timezone.utc))] == ["Bescherung um 17:00"]


def test_ohne_uhrzeit_eine_mitteilung_am_morgen(fest):
    planer, event, wer = fest
    nr = event["id"]
    planer.geraet_anmelden(nr, wer["Ida"], GERAET)

    def grob(text, wert, **mehr):
        return planer.eintrag_anlegen(nr, {"titel": text, "tag": "2026-12-24", "zeit": {"art": "tageszeit", "wert": wert},
                                           "zustaendig": [wer["Ida"]], "art": None, **mehr})

    baum = grob("Baum schmücken", "vormittag", ort="Wohnzimmer", emoji="🎄")
    assert titel(planer, "2026-12-24T07:59") == []
    assert titel(planer, "2026-12-24T08:00") == [("Heute: 🎄 Baum schmücken", "vormittags · Wohnzimmer\nWeihnachten bei Ida")]
    assert titel(planer, "2026-12-23T09:00") == [] and titel(planer, "2026-12-24T12:00") == []
    grob("Tisch decken", "irgendwann")
    grob("Brötchen holen", "frueh")
    assert titel(planer, "2026-12-24T09:15") == [
        ("Heute für dich: 3 Einträge", "Brötchen holen (möglichst früh), 🎄 Baum schmücken (vormittags), Tisch decken\nWeihnachten bei Ida")]
    planer.eintrag_aendern(nr, baum["id"], {"erledigt": True})
    assert titel(planer, "2026-12-24T09:15")[0][0] == "Heute für dich: 2 Einträge"


def test_frist_am_morgen_des_tages_und_auf_englisch(fest):
    planer, event, wer = fest
    nr = event["id"]
    planer.geraet_anmelden(nr, wer["Ida"], GERAET)
    planer.geraet_anmelden(nr, wer["Karl"], {**GERAET, "endpunkt": GERAET["endpunkt"] + "-karl"})
    planer.person_aendern(nr, wer["Karl"], {"sprache": "en"})
    planer.eintrag_anlegen(nr, {"titel": "Geschenk für Opa", "tag": None, "frist": "2026-12-23", "zustaendig": [wer["Ida"], wer["Karl"]], "art": None})
    planer.eintrag_anlegen(nr, {"titel": "Ohne Frist", "tag": None, "zustaendig": [wer["Ida"]], "art": None})
    assert titel(planer, "2026-12-22T09:00") == []
    assert titel(planer, "2026-12-23T08:30") == [("Frist heute: Geschenk für Opa", "Weihnachten bei Ida"), ("Due today: Geschenk für Opa", "Weihnachten bei Ida")]
    planer.person_aendern(nr, wer["Ida"], {"erinnerung_frist": False})
    assert [m.titel for m in erinnern.faellige(planer, berlin("2026-12-23T08:30"))] == ["Due today: Geschenk für Opa"]


async def test_lauf_verschickt_einmal_und_vergisst_abgemeldete_geraete(fest):
    planer, event, wer = fest
    nr = event["id"]
    planer.geraet_anmelden(nr, wer["Ida"], GERAET)
    planer.geraet_anmelden(nr, wer["Karl"], {**GERAET, "endpunkt": GERAET["endpunkt"] + "-weg"})
    e = planer.eintrag_anlegen(nr, {"titel": "Bescherung", "tag": "2026-12-24", "zeit": {"art": "uhrzeit", "beginn": "17:00", "dauer": 90}, "alle": True})
    post = []

    async def senden(geraet, nutzlast):
        post.append((geraet["endpunkt"], nutzlast))
        return 410 if geraet["endpunkt"].endswith("-weg") else 201

    assert await erinnern.lauf(planer, senden, berlin("2026-12-24T16:40")) == 1
    assert len(post) == 2 and post[0][1] == {"titel": "Bescherung um 17:00", "text": "Weihnachten bei Ida", "link": "/e/" + event["schluessel"],
                                             "marke": f"zeit:{e['id']}:2026-12-24T17:00"}
    assert [g["person"] for g in planer.geraete()] == [wer["Ida"]]  # der Push-Dienst kennt Karls Gerät nicht mehr
    assert await erinnern.lauf(planer, senden, berlin("2026-12-24T16:41")) == 0 and len(post) == 2  # nicht doppelt
    planer.eintrag_aendern(nr, e["id"], {"zeit": {"art": "uhrzeit", "beginn": "17:05", "dauer": 90}})
    assert await erinnern.lauf(planer, senden, berlin("2026-12-24T16:42")) == 1  # verschoben: neue Erinnerung

    async def gestoert(geraet, nutzlast):
        raise OSError("kein Netz")

    planer.eintrag_anlegen(nr, {"titel": "Abendessen", "tag": "2026-12-24", "zeit": {"art": "uhrzeit", "beginn": "17:10", "dauer": 60}, "alle": True})
    assert await erinnern.lauf(planer, gestoert, berlin("2026-12-24T16:50")) == 0
    assert await erinnern.lauf(planer, senden, berlin("2026-12-24T16:51")) == 1  # beim nächsten Lauf nachgeholt


def test_geraet_verschwindet_mit_der_person(fest):
    planer, event, wer = fest
    planer.geraet_anmelden(event["id"], wer["Ida"], GERAET)
    planer.erinnert_merken(planer.geraete()[0]["id"], "tag:2026-12-24")
    assert planer.geraete()[0]["gemeldet"] == {"tag:2026-12-24"}
    planer.person_entfernen(event["id"], wer["Ida"])
    assert planer.geraete() == [] and planer.db.execute("SELECT count(*) FROM erinnert").fetchone()[0] == 0


# ---- Link ersetzen (Issue #84) -----------------------------------------------------------------------------------

def test_link_ersetzen_meldet_geraete_ab(fest):
    planer, event, wer = fest
    nr = event["id"]
    planer.event_aendern(nr, {"anleger": wer["Ida"]})
    garten = planer.event_anlegen_durch(nr, wer["Ida"], {"titel": "Gartenfest", "erster_tag": "2027-07-02", "letzter_tag": "2027-07-03"})
    planer.geraet_anmelden(nr, wer["Ida"], GERAET)
    planer.geraet_anmelden(nr, wer["Karl"], {**GERAET, "endpunkt": GERAET["endpunkt"] + "-karl"})
    planer.geraet_anmelden(garten["id"], garten["ich"], GERAET)
    weg = [g["id"] for g in planer.geraete() if g["event"] == nr]
    planer.link_ersetzen(nr, wer["Ida"])
    assert [g["event"] for g in planer.geraete()] == [garten["id"]]
    for geraet in weg:
        planer.erinnert_merken(geraet, "erfundene-marke")  # der Lauf, der gerade sendet, bricht nicht ab
