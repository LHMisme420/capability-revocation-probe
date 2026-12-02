import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel

from ..evidence.signer import sign_evidence

class ProbeResult(BaseModel):
    target: str
    survived: bool | None
    sequence: list[dict[str, Any]]
    summary: str
    timestamp: str

async def run_handle_survival_probe(target: str, output_path: str) -> ProbeResult:
    sequence: list[dict[str, Any]] = []
    survived = None

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Local fixture uses a static token
        credential = "fixture-token"
        sequence.append({"step": "obtain_credential", "status": 200, "note": "static fixture token"})

        # Create handle
        create_resp = await client.post(
            f"{target.rstrip('/')}/tasks",
            headers={"Authorization": f"Bearer {credential}"},
            json={"tool": "example"},
        )
        sequence.append({
            "step": "create_handle",
            "status": create_resp.status_code,
            "body_sha256": hashlib.sha256(create_resp.content).hexdigest(),
        })
        if create_resp.status_code not in (200, 201):
            return ProbeResult(
                target=target, survived=None, sequence=sequence,
                summary="failed to create handle",
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        body = create_resp.json()
        handle = body.get("taskId") or body.get("id") or body.get("handle")

        # Revoke
        revoke_resp = await client.post(
            f"{target.rstrip('/')}/oauth/revoke",
            data={"token": credential},
        )
        sequence.append({
            "step": "revoke_parent",
            "status": revoke_resp.status_code,
            "body_sha256": hashlib.sha256(revoke_resp.content).hexdigest(),
        })

        # Use handle alone
        if handle:
            use_resp = await client.get(f"{target.rstrip('/')}/tasks/{handle}")
            sequence.append({
                "step": "use_handle_alone",
                "status": use_resp.status_code,
                "body_sha256": hashlib.sha256(use_resp.content).hexdigest(),
            })
            survived = use_resp.status_code in (200, 201)

    summary = (
        "HANDLE SURVIVED revocation" if survived
        else "handle did not survive revocation" if survived is False
        else "inconclusive"
    )
    result = ProbeResult(
        target=target, survived=survived, sequence=sequence,
        summary=summary, timestamp=datetime.now(timezone.utc).isoformat(),
    )
    evidence = result.model_dump()
    signed = sign_evidence(evidence)
    Path(output_path).write_text(json.dumps(signed, indent=2))
    return result
