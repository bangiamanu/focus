"""Shared crypto for the Focus app. AES-256-GCM, key = PBKDF2-SHA256(pass, salt, ITER).
Blob format (same as the app): {"v":1,"iter":N,"salt":b64,"iv":b64,"ct":b64}. Passphrase from env FOCUS_PASS."""
import base64, json, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ITER = 250000
_keys = {}

def _key(pw, salt, it):
    k = (salt, it)
    if k not in _keys:
        _keys[k] = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=it).derive(pw.encode())
    return _keys[k]

def password():
    return os.environ["FOCUS_PASS"]

def encrypt(obj, pw=None):
    pw = pw or password()
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(_key(pw, salt, ITER)).encrypt(iv, json.dumps(obj, separators=(",", ":")).encode(), None)
    b = lambda x: base64.b64encode(x).decode()
    return {"v": 1, "iter": ITER, "salt": b(salt), "iv": b(iv), "ct": b(ct)}

def decrypt(blob, pw=None):
    pw = pw or password()
    if isinstance(blob, str):
        blob = json.loads(blob)
    d = lambda s: base64.b64decode(s)
    pt = AESGCM(_key(pw, d(blob["salt"]), int(blob["iter"]))).decrypt(d(blob["iv"]), d(blob["ct"]), None)
    return json.loads(pt)
