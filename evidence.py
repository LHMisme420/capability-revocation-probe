import base64
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def write_evidence(path: Path, report: dict, signing_key) -> None:
    payload = json.dumps(
        report, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    public_key = signing_key.public_key().public_bytes(
        Encoding.Raw, PublicFormat.Raw
    )
    envelope = {
        "format": "task-auth-evidence/v1",
        "algorithm": "Ed25519",
        "key_fingerprint_sha256": hashlib.sha256(public_key).hexdigest(),
        "payload_b64": base64.b64encode(payload).decode("ascii"),
        "signature_b64": base64.b64encode(signing_key.sign(payload)).decode("ascii"),
    }
    path.write_text(json.dumps(envelope, indent=2) + "\n", encoding="utf-8")
