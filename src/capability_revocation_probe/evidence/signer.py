import base64
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

KEY_PATH = Path.home() / ".capability-revocation-probe" / "signing.key"

def _load_or_create_key() -> Ed25519PrivateKey:
    KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if KEY_PATH.exists():
        return Ed25519PrivateKey.from_private_bytes(KEY_PATH.read_bytes())
    key = Ed25519PrivateKey.generate()
    KEY_PATH.write_bytes(key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    ))
    KEY_PATH.chmod(0o600)
    return key

def sign_evidence(evidence: dict) -> dict:
    canonical = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()
    digest = hashlib.sha256(canonical).hexdigest()
    signature = _load_or_create_key().sign(canonical)
    return {
        "evidence": evidence,
        "sha256": digest,
        "signature": base64.b64encode(signature).decode(),
        "key_id": "local-ed25519",
    }

