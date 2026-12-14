"""Test only synthetic ADR-36 data. No wallet or network required."""
import base64
import hashlib
import sqlite3
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from bech32 import bech32_encode, convertbits
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deployment"))
import wallet_auth as auth

ORIGIN = "https://loopact.example"
TYPE = "tendermint/PubKeySecp256k1"


def encode(b):
    return base64.b64encode(b).decode()


class Wallet(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.key = ec.generate_private_key(ec.SECP256K1())
        self.pub = self.key.public_key().public_bytes(serialization.Encoding.X962,
                                                       serialization.PublicFormat.CompressedPoint)
        raw = hashlib.new("ripemd160", hashlib.sha256(self.pub).digest()).digest()
        self.address = bech32_encode("fetch", convertbits(raw, 8, 5))
        self.message, self.cookie = self.challenge()

    def challenge(self, cookie=""):
        body, tok = auth.authenticate(self.db, dict(action="challenge", address=self.address), ORIGIN, cookie)
        return body["message"], tok

    def sign(self, message):
        sig = self.key.sign(auth._sign_bytes(self.address, message), ec.ECDSA(hashes.SHA256()))
        raw = b"".join(n.to_bytes(32, "big") for n in utils.decode_dss_signature(sig))
        return {"pub_key": {"value": encode(self.pub), "type": TYPE}, "signature": encode(raw)}

    def verify(self, cookie=None, origin=ORIGIN, signature=None):
        data = dict(action="verify", address=self.address, signature=signature or self.sign(self.message))
        return auth.authenticate(self.db, data, origin, self.cookie if cookie is None else cookie)[1]

    def test_known_answer(self):
        # Independently signed by Node crypto with ieee-p1363 and a disposable key.
        address = "fetch1rvncdayv73976976sjfae80epc76r4f89cs0cg"
        std = {"pub_key": {"type": TYPE, "value": "Aj5IaJkmdtl/gcBcn6HOPFkcVBGy20hffO6zVoQaeGq6"},
               "signature": "OedOSpY9e49Vp1wzmuOQjtVjkP0njyB48KZpIKQhwrRPxASh2SqiN/pmkiCihBxJDa3K9aLv4Ck6rA8RsVd/qw=="}
        auth._verify(address, "random", std)
        with self.assertRaises(PermissionError):
            auth._verify(self.address, "random", std)

    def test_cookie_replay_logout(self):
        self.assertIn(self.address, self.message)
        self.assertIn(ORIGIN, self.message)
        with self.assertRaises(PermissionError):
            auth.user(self.db, self.cookie)
        session = self.verify()
        self.assertNotEqual(session, self.cookie)
        identity = auth.user(self.db, session)
        self.assertNotIn(self.address, str(identity))
        with self.assertRaises(PermissionError):
            self.verify()
        self.assertEqual(auth.authenticate(self.db, {"action": "logout"}, ORIGIN, session), ({"ok": True}, ""))
        with self.assertRaises(PermissionError):
            auth.user(self.db, session)
        self.message, self.cookie = self.challenge()
        self.assertEqual(identity, auth.user(self.db, self.verify()))

    def test_binding(self):
        with self.assertRaises(PermissionError):
            self.verify(cookie="another")
        with self.assertRaises(PermissionError):
            self.verify(origin="https://different.example")
        with self.assertRaises(PermissionError):
            self.verify(signature=self.sign(self.message + " "))
        _, new_token = self.challenge(self.cookie)
        with self.assertRaises(PermissionError):
            self.verify()
        with self.assertRaises(PermissionError):
            self.verify(cookie=new_token)

    def test_expiry(self):
        with patch.object(auth.time, "time", return_value=10):
            self.message, self.cookie = self.challenge()
            session = self.verify()
            self.message, self.cookie = self.challenge()
        with patch.object(auth.time, "time", return_value=310):
            with self.assertRaises(PermissionError):
                self.verify()
        with patch.object(auth.time, "time", return_value=86410):
            with self.assertRaises(PermissionError):
                auth.user(self.db, session)

    def test_malformed(self):
        for invalid in ("bad", {"pub_key": []}, {"pub_key": {"type": TYPE, "value": "%"*44}}):
            with self.assertRaises(PermissionError):
                self.verify(signature=invalid)
        with self.assertRaises(ValueError):
            auth.authenticate(self.db, dict(action="challenge", address="cosmos1bad"), ORIGIN, "")


if __name__ == "__main__":
    unittest.main()
