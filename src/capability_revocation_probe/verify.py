import base64
import hashlib
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

def verify(path: str) -> bool:
    data = json.loads(Path(path).read_text())
    evidence = data["evidence"]
    expected = data["sha256"]
    sig = base64.b64decode(data["signature"])

    canonical = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()
    actual = hashlib.sha256(canonical).hexdigest()
    if actual != expected:
        print("hash mismatch")
        return False

    # For local use we re-derive the public key from the private key that signed it.
    # In a real distribution you would publish the public key.
    key_path = Path.home() / ".capability-revocation-probe" / "signing.key"
    if not key_path.exists():
        print("no local signing key found")
        return False
    priv = key_path.read_bytes()
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    private_key = Ed25519PrivateKey.from_private_bytes(priv)
    public_key = private_key.public_key()
    try:
        public_key.verify(sig, canonical)
        print("signature ok")
        return True
    except Exception:
        print("signature failed")
        return False

if __name__ == "__main__":
    ok = verify(sys.argv[1] if len(sys.argv) > 1 else "evidence.json")
    sys.exit(0 if ok else 1)
