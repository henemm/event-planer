"""Web-Push von Hand: Nachricht für ein Gerät verschlüsseln (RFC 8291) und sich beim Push-Dienst ausweisen (RFC 8292).

Der Schlüssel der Instanz kommt aus den Einstellungen (`PAULA_PUSH_SCHLUESSEL`), nie aus dem Repo; einen neuen
erzeugt `python -m paula push-schluessel`. Hier steht kein sichtbarer Text und keine Datenhaltung.
"""
from __future__ import annotations

import base64
import json
import os
import time
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from .regeln import Fehler

# Der Dienst ruft die Adresse auf, die ein Gerät meldet. Deshalb nur die Push-Dienste der Browser, nichts anderes.
PUSH_DIENSTE = ("fcm.googleapis.com", ".push.apple.com", "updates.push.services.mozilla.com", ".notify.windows.com")
GUELTIG_S = 12 * 3600  # so lange gilt ein Ausweis beim Push-Dienst
AUFBEWAHREN_S = 3600  # so lange hebt der Push-Dienst eine Mitteilung für ein Gerät ohne Netz auf
NUTZLAST_MAX = 3000  # Push-Dienste nehmen rund 4 KB; darunter bleiben


def b64(roh: bytes) -> str:
    return base64.urlsafe_b64encode(roh).rstrip(b"=").decode()


def b64_lesen(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _punkt(schluessel) -> bytes:
    return schluessel.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)


def _privat(schluessel: str) -> ec.EllipticCurvePrivateKey:
    return ec.derive_private_key(int.from_bytes(b64_lesen(schluessel), "big"), ec.SECP256R1())


def schluessel_erzeugen() -> str:
    """Neuer privater Schlüssel der Instanz (für `PAULA_PUSH_SCHLUESSEL`)."""
    zahl = ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value
    return b64(zahl.to_bytes(32, "big"))


def oeffentlich(schluessel: str) -> str:
    """Der öffentliche Teil; ihn bekommt der Browser, wenn ein Gerät Erinnerungen einschaltet."""
    return b64(_punkt(_privat(schluessel)))


def erlaubt(endpunkt: str) -> bool:
    teile = urlsplit(endpunkt)
    host = teile.hostname or ""
    return teile.scheme == "https" and any(host == d or (d.startswith(".") and host.endswith(d)) for d in PUSH_DIENSTE)


def abo_lesen(daten) -> dict:
    """Prüft, was ein Gerät beim Einschalten meldet: Adresse beim Push-Dienst, seine zwei Schlüssel, seine Zeitzone."""
    if not isinstance(daten, dict) or set(daten) - {"endpunkt", "p256dh", "auth", "zeitzone"}:
        raise Fehler("eingabe")
    endpunkt, zone = daten.get("endpunkt"), daten.get("zeitzone")
    if not isinstance(endpunkt, str) or len(endpunkt) > 1000 or not erlaubt(endpunkt):
        raise Fehler("eingabe")
    try:
        p256dh, auth = b64_lesen(daten["p256dh"]), b64_lesen(daten["auth"])
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), p256dh)
        ZoneInfo(zone)
    except Exception:
        raise Fehler("eingabe") from None
    if len(p256dh) != 65 or len(auth) != 16:
        raise Fehler("eingabe")
    return {"endpunkt": endpunkt, "p256dh": b64(p256dh), "auth": b64(auth), "zeitzone": zone}


def ausweis(endpunkt: str, schluessel: str, kontakt: str, jetzt: float | None = None) -> str:
    """Kopf `Authorization` für den Push-Dienst (VAPID): ein kurzlebiger, mit dem Schlüssel der Instanz signierter Ausweis."""
    teile = urlsplit(endpunkt)
    inhalt = {"aud": f"{teile.scheme}://{teile.netloc}", "exp": int(jetzt or time.time()) + GUELTIG_S, "sub": kontakt}
    kopf = b64(json.dumps({"typ": "JWT", "alg": "ES256"}, separators=(",", ":")).encode())
    text = kopf + "." + b64(json.dumps(inhalt, separators=(",", ":")).encode())
    privat = _privat(schluessel)
    r, s = decode_dss_signature(privat.sign(text.encode(), ec.ECDSA(hashes.SHA256())))
    return f"vapid t={text}.{b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}, k={b64(_punkt(privat))}"


def _ableiten(geheimnis: bytes, salz: bytes, zweck: bytes, laenge: int) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=laenge, salt=salz, info=zweck).derive(geheimnis)


def verschluesseln(nutzlast: bytes, p256dh: str, auth: str, _eigener: str | None = None, _salz: bytes | None = None) -> bytes:
    """Verschlüsselt eine Mitteilung so, dass nur das Gerät sie lesen kann (`aes128gcm`, ein Datensatz)."""
    geraet_punkt = b64_lesen(p256dh)
    geraet = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), geraet_punkt)
    eigener = _privat(_eigener) if _eigener else ec.generate_private_key(ec.SECP256R1())
    eigener_punkt = _punkt(eigener)
    salz = _salz or os.urandom(16)
    gemeinsam = eigener.exchange(ec.ECDH(), geraet)
    grund = _ableiten(gemeinsam, b64_lesen(auth), b"WebPush: info\0" + geraet_punkt + eigener_punkt, 32)
    schluessel = _ableiten(grund, salz, b"Content-Encoding: aes128gcm\0", 16)
    einmalwert = _ableiten(grund, salz, b"Content-Encoding: nonce\0", 12)
    geheim = AESGCM(schluessel).encrypt(einmalwert, nutzlast + b"\x02", None)
    return salz + (4096).to_bytes(4, "big") + bytes([len(eigener_punkt)]) + eigener_punkt + geheim


async def senden(sitzung, geraet: dict, nutzlast: dict, schluessel: str, kontakt: str) -> int:
    """Schickt eine Mitteilung an ein Gerät; Antwort ist der Status des Push-Dienstes (404 und 410: Gerät gibt es nicht mehr)."""
    inhalt = verschluesseln(json.dumps(nutzlast, ensure_ascii=False).encode(), geraet["p256dh"], geraet["auth"])
    kopf = {"Authorization": ausweis(geraet["endpunkt"], schluessel, kontakt), "Content-Encoding": "aes128gcm",
            "Content-Type": "application/octet-stream", "TTL": str(AUFBEWAHREN_S), "Urgency": "normal"}
    async with sitzung.post(geraet["endpunkt"], data=inhalt, headers=kopf, allow_redirects=False) as antwort:
        return antwort.status
