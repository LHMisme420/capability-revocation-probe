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

async def run_handle_survival_probe(
    target: str,
    output_path: str,
    create_path: str = "/tasks",
    revoke_path: str = "/oauth/revoke",
    use_path: str = "/tasks/{handle}",
) -> ProbeResult:
    sequence: list[dict[str, Any]] = []
    survived = None

    async with httpx.AsyncClient(timeout=30.0) as client:
        credential = "fixture-token"
        sequence.append({"step": "obtain_credential", "status": 200, "note": "static fixture token"})

        create_resp = await client.post(
            f"{target.rstrip('/')}{create_path}",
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

        revoke_resp = await client.post(
            f"{target.rstrip('/')}{revoke_path}",
            data={"token": credential},
        )
        sequence.append({
            "step": "revoke_parent",
            "status": revoke_resp.status_code,
            "body_sha256": hashlib.sha256(revoke_resp.content).hexdigest(),
        })

        if handle:
            use_url = f"{target.rstrip('/')}{use_path.format(handle=handle)}"
            use_resp = await client.get(use_url)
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
