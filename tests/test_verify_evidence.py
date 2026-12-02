import json
from pathlib import Path

import pytest

from verify_evidence import verify


PUBLIC_KEY = Path.home() / "keys" / "ed25519-public.pem"
EVIDENCE = Path("evidence-in-process.json")


def test_published_evidence_verifies():
    assert verify(EVIDENCE, PUBLIC_KEY) is True


def test_tampered_payload_fails():
    evidence = json.loads(EVIDENCE.read_text())
    # flip one byte in the base64 payload
    payload_b64 = evidence["payload_b64"]
    tampered = payload_b64[:-1] + ("A" if payload_b64[-1] != "A" else "B")
    evidence["payload_b64"] = tampered
    tampered_path = Path("/tmp/tampered-evidence.json")
    tampered_path.write_text(json.dumps(evidence))
    assert verify(tampered_path, PUBLIC_KEY) is False
