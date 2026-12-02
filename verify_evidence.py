import argparse
import base64
import json
import sys
from pathlib import Path

from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.exceptions import InvalidSignature


def verify(evidence_path: Path, public_key_path: Path) -> bool:
    public_key = load_pem_public_key(public_key_path.read_bytes())
    evidence = json.loads(evidence_path.read_text())
    payload = base64.b64decode(evidence["payload_b64"])
    signature = base64.b64decode(evidence["signature_b64"])
    try:
        public_key.verify(signature, payload)
        return True
    except InvalidSignature:
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--public-key", type=Path, required=True)
    args = parser.parse_args()
    ok = verify(args.evidence, args.public_key)
    print("SIGNATURE OK" if ok else "SIGNATURE FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
