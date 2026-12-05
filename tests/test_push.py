"""Web-Push von Hand: Verschlüsselung nach RFC 8291, Ausweis nach RFC 8292. Alle Schlüssel sind erfunden oder aus der Norm."""
import json

import pytest
from aiohttp import ClientSession, web
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from paula import push
from paula.regeln import Fehler

# Beispiel aus RFC 8291, Anhang A
GERAET_PRIVAT = "q1dXpw3UpT5VOmu_cf_v6ih07Aems3njxI-JWgLcM94"
GERAET = {"p256dh": "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4", "auth": "BTBZMqHH6r4Tts7J_aSIgg"}


def entschluesseln(inhalt: bytes) -> bytes:
    """Was das Gerät tut: aus dem Kopf der Nachricht und seinem eigenen Schlüssel den Inhalt zurückgewinnen."""
    salz, laenge = inhalt[:16], inhalt[20]
    sender_punkt, geheim = inhalt[21:21 + laenge], inhalt[21 + laenge:]
    sender = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), sender_punkt)
    gemeinsam = push._privat(GERAET_PRIVAT).exchange(ec.ECDH(), sender)
    grund = push._ableiten(gemeinsam, push.b64_lesen(GERAET["auth"]), b"WebPush: info\0" + push.b64_lesen(GERAET["p256dh"]) + sender_punkt, 32)
    klar = AESGCM(push._ableiten(grund, salz, b"Content-Encoding: aes128gcm\0", 16)).decrypt(
        push._ableiten(grund, salz, b"Content-Encoding: nonce\0", 12), geheim, None)
    assert klar.endswith(b"\x02")
    return klar[:-1]


def test_verschluesselung_trifft_das_beispiel_der_norm():
    inhalt = push.verschluesseln(b"When I grow up, I want to be a watermelon", GERAET["p256dh"], GERAET["auth"],
                                 _eigener="yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw", _salz=push.b64_lesen("DGv6ra1nlYgDCS1FRnbzlw"))
    assert push.b64(inhalt) == (
        "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_"
        "yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN")


def test_jede_nachricht_ist_anders_verschluesselt_und_fuer_das_geraet_lesbar():
    a, b = (push.verschluesseln("Bescherung um 17:00".encode(), GERAET["p256dh"], GERAET["auth"]) for _ in range(2))
    assert a != b and entschluesseln(a) == entschluesseln(b) == "Bescherung um 17:00".encode()


def test_ausweis_ist_mit_dem_schluessel_der_instanz_signiert():
    geheim = push.schluessel_erzeugen()
    kopf = push.ausweis("https://fcm.googleapis.com/fcm/send/erfunden", geheim, "mailto:paula@example.org", jetzt=1_800_000_000)
    assert kopf.startswith("vapid t=") and kopf.endswith(", k=" + push.oeffentlich(geheim))
    marke = kopf[len("vapid t="):].split(",")[0]
    k, inhalt, signatur = marke.split(".")
    assert json.loads(push.b64_lesen(k)) == {"typ": "JWT", "alg": "ES256"}
    assert json.loads(push.b64_lesen(inhalt)) == {"aud": "https://fcm.googleapis.com", "exp": 1_800_000_000 + 12 * 3600, "sub": "mailto:paula@example.org"}
    roh = push.b64_lesen(signatur)
    oeffentlich = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), push.b64_lesen(push.oeffentlich(geheim)))
    oeffentlich.verify(encode_dss_signature(int.from_bytes(roh[:32], "big"), int.from_bytes(roh[32:], "big")),
                       f"{k}.{inhalt}".encode(), ec.ECDSA(hashes.SHA256()))  # wirft, wenn die Signatur nicht passt


def test_nur_push_dienste_der_browser_sind_erlaubt():
    for gut in ("https://fcm.googleapis.com/fcm/send/x", "https://web.push.apple.com/x", "https://updates.push.services.mozilla.com/wpush/v2/x",
                "https://db5p.notify.windows.com/w/?token=x"):
        assert push.erlaubt(gut), gut
    for schlecht in ("http://fcm.googleapis.com/x", "https://fcm.googleapis.com.boese.example/x", "https://127.0.0.1/x",
                     "https://boesepush.apple.com/x", "https://paula.example/x", "ftp://web.push.apple.com/x", ""):
        assert not push.erlaubt(schlecht), schlecht
    with pytest.raises(Fehler):
        push.abo_lesen({**GERAET, "endpunkt": "https://paula.example/x", "zeitzone": "Europe/Berlin"})
    gut = push.abo_lesen({**GERAET, "endpunkt": "https://web.push.apple.com/x", "zeitzone": "Europe/Berlin"})
    assert gut["zeitzone"] == "Europe/Berlin" and gut["p256dh"] == GERAET["p256dh"]


async def test_senden_schickt_verschluesselt_mit_ausweis(aiohttp_server):
    angekommen = {}

    async def dienst(anfrage):
        angekommen.update(kopf=dict(anfrage.headers), inhalt=await anfrage.read())
        return web.Response(status=201)

    app = web.Application()
    app.router.add_post("/push/erfunden", dienst)
    server = await aiohttp_server(app)
    geheim = push.schluessel_erzeugen()
    async with ClientSession() as sitzung:
        status = await push.senden(sitzung, {**GERAET, "endpunkt": str(server.make_url("/push/erfunden"))},
                                   {"titel": "🎁 Bescherung um 17:00", "text": "Wohnzimmer"}, geheim, "mailto:paula@example.org")
    assert status == 201
    assert angekommen["kopf"]["Content-Encoding"] == "aes128gcm" and angekommen["kopf"]["TTL"] == "3600"
    assert angekommen["kopf"]["Authorization"].startswith("vapid t=")
    assert json.loads(entschluesseln(angekommen["inhalt"])) == {"titel": "🎁 Bescherung um 17:00", "text": "Wohnzimmer"}
    assert "Bescherung".encode() not in angekommen["inhalt"]
