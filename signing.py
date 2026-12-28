import base64
import json

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

import db


def new_key():
    return Ed25519PrivateKey.generate()


def public_text(private_key):
    return base64.b64encode(private_key.public_key().public_bytes_raw()).decode()


def key_file(agent_id):
    return db.data_dir() / "keys" / f"{agent_id}.key"


def save_key(agent_id, key):
    key_file(agent_id).parent.mkdir(parents=True, exist_ok=True)
    key_file(agent_id).write_bytes(key.private_bytes_raw())


def load_key(agent_id):
    return Ed25519PrivateKey.from_private_bytes(key_file(agent_id).read_bytes())


def signed_bytes(message):
    # Sorted and compact, so the same message always gives the same bytes.
    body = {name: value for name, value in message.items() if name != "signature"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode()


def sign(message, private_key):
    signature = private_key.sign(signed_bytes(message))
    return {**message, "signature": base64.b64encode(signature).decode()}


def verify(message, public_text):
    # Messages come from strangers: anything broken is simply "no".
    try:
        signature = base64.b64decode(message["signature"], validate=True)
        raw_key = base64.b64decode(public_text, validate=True)
        Ed25519PublicKey.from_public_bytes(raw_key).verify(signature, signed_bytes(message))
        return True
    except Exception:
        return False
