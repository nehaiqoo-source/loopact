"""Fetch Wallet ADR-36 login. Caller validates Origin and owns the transaction."""
import base64
import hashlib
import json
import re
import secrets
import time
from datetime import datetime, timezone

from bech32 import bech32_decode, convertbits
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, utils

CHALLENGE_TTL = 300
SESSION_TTL = 86400


def _setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS wallet_users
        (fingerprint TEXT PRIMARY KEY, uid TEXT UNIQUE NOT NULL, alias TEXT UNIQUE NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS wallet_challenges
        (token TEXT PRIMARY KEY, address TEXT NOT NULL, origin TEXT NOT NULL,
         message TEXT NOT NULL, expires INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS wallet_sessions
        (token TEXT PRIMARY KEY, uid TEXT NOT NULL, expires INTEGER NOT NULL)""")


def _hash(value):
    return hashlib.sha256(value.encode()).hexdigest()


def _address(address):
    if not isinstance(address, str) or len(address) != 44 or not address.startswith("fetch1"):
        raise ValueError("Choose a Fetch wallet address.")
    prefix, payload = bech32_decode(address)
    raw = convertbits(payload, 5, 8, False) if prefix == "fetch" else None
    if not raw or len(raw) != 20:
        raise ValueError("Invalid Fetch wallet address.")
    return bytes(raw)


def _sign_bytes(address, message):
    # Fetch Wallet packages/cosmos/src/adr-36/amino.ts and signing/encode.ts.
    value = {"signer": address, "data": base64.b64encode(message.encode()).decode()}
    doc = {"account_number": "0", "chain_id": "", "fee": {"amount": [], "gas": "0"},
           "memo": "", "msgs": [{"type": "sign/MsgSignData", "value": value}], "sequence": "0"}
    return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()


def _decode(encoded, size):
    if not isinstance(encoded, str) or len(encoded) != 4 * ((size + 2) // 3):
        raise ValueError()
    raw = base64.b64decode(encoded, validate=True)
    if len(raw) != size:
        raise ValueError()
    return raw


def _verify(address, message, std):
    try:
        pk = std["pub_key"]
        if pk["type"] != "tendermint/PubKeySecp256k1":
            raise ValueError()
        compressed = _decode(pk["value"], 33)
        signature = _decode(std["signature"], 64)
        key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256K1(), compressed)
        fingerprint = hashlib.new("ripemd160", hashlib.sha256(compressed).digest()).digest()
        if not secrets.compare_digest(fingerprint, _address(address)):
            raise ValueError()
        der = utils.encode_dss_signature(int.from_bytes(signature[:32], "big"),
                                         int.from_bytes(signature[32:], "big"))
        key.verify(der, _sign_bytes(address, message), ec.ECDSA(hashes.SHA256()))
    except (InvalidSignature, TypeError, KeyError, ValueError) as exc:
        raise PermissionError("Wallet signature could not be verified.") from exc


def user(db, cookie):
    _setup(db)
    row = db.execute("""SELECT u.uid,u.alias FROM wallet_sessions s
        JOIN wallet_users u ON u.uid=s.uid WHERE s.token=? AND s.expires>?""",
                     (_hash(cookie or ""), int(time.time()))).fetchone()
    if not row:
        raise PermissionError("Sign in with Fetch Wallet.")
    return tuple(row)


def authenticate(db, data, origin, cookie):
    _setup(db)
    action = data.get("action")
    now = int(time.time())
    token = _hash(cookie or "")
    for table in ("wallet_sessions", "wallet_challenges"):
        db.execute(f"DELETE FROM {table} WHERE expires<=?", (now,))
        if action in ("challenge", "logout"):
            db.execute(f"DELETE FROM {table} WHERE token=?", (token,))
    if action == "logout":
        return {"ok": True}, ""
    if action not in ("challenge", "verify"):
        raise ValueError("Unknown wallet action.")
    if not isinstance(origin, str) or len(origin) > 300 or not re.fullmatch(
            r"https://[A-Za-z0-9.-]+(?::[0-9]+)?|http://(?:localhost|127\.0\.0\.1)(?::[0-9]+)?", origin):
        raise ValueError("Invalid application origin.")
    address = data.get("address")
    _address(address)
    fresh = secrets.token_urlsafe(32)
    if action == "challenge":
        expires = now + CHALLENGE_TTL
        stamp = datetime.fromtimestamp(expires, timezone.utc).isoformat()
        message = (f"Sign in to Loopact at {origin}\nWallet: {address}\n"
                   f"Nonce: {secrets.token_urlsafe(32)}\nExpires: {stamp}\n"
                   "This signature only signs you in. It does not authorize a transaction.")
        db.execute("INSERT INTO wallet_challenges VALUES (?,?,?,?,?)",
                   (_hash(fresh), address, origin, message, expires))
        return {"message": message}, fresh

    row = db.execute("""SELECT message FROM wallet_challenges WHERE token=?
        AND address=? AND origin=? AND expires>?""", (token, address, origin, now)).fetchone()
    if not row:
        raise PermissionError("Start a new wallet sign-in.")
    _verify(address, row[0], data.get("signature"))
    used = db.execute("DELETE FROM wallet_challenges WHERE token=? AND expires>?",
                      (token, int(time.time())))
    if used.rowcount != 1:
        raise PermissionError("This sign-in request expired or was already used.")
    identity = _hash("loopact:fetch:" + address)
    row = db.execute("SELECT uid FROM wallet_users WHERE fingerprint=?", (identity,)).fetchone()
    if row:
        uid = row[0]
    else:
        uid = secrets.token_hex(16)
        alias = "Orbit-" + secrets.token_hex(5)
        db.execute("INSERT INTO wallet_users VALUES (?,?,?)", (identity, uid, alias))
    db.execute("INSERT INTO wallet_sessions VALUES (?,?,?)", (_hash(fresh), uid, now + SESSION_TTL))
    return {"ok": True}, fresh
