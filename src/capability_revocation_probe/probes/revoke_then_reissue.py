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
    raw_responses: dict[str, str] = {}

async def run_revoke_then_reissue(
    target: str,
    output_path: str,
    create_path: str = "/mcp",
    revoke_path: str = "/oauth/revoke",
    reissue_path: str = "/oauth/token",
) -> ProbeResult:
    sequence: list[dict[str, Any]] = []
    survived = None
    raw = {}
    mcp_url = f"{target.rstrip('/')}{create_path}"
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: obtain first credential / session and create handle
        init = {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {"extensions": {"io.modelcontextprotocol/tasks": {}}},
                "clientInfo": {"name": "capability-revocation-probe", "version": "0.1.0"}
            }
        }
        r = await client.post(mcp_url, json=init, headers=headers)
        session = r.headers.get("mcp-session-id")
        if session:
            headers["Mcp-Session-Id"] = session
        sequence.append({"step": "init_first", "status": r.status_code})
        await client.post(mcp_url, json={"jsonrpc": "2.0", "method": "notifications/initialized"}, headers=headers)

        create = {
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {
                "name": "slow_job",
                "arguments": {},
                "_meta": {"io.modelcontextprotocol/clientCapabilities": {"extensions": {"io.modelcontextprotocol/tasks": {}}}}
            }
        }
        r = await client.post(mcp_url, json=create, headers=headers)
        raw["create"] = r.text[:1500]
        sequence.append({"step": "create_handle", "status": r.status_code})

        # extract handle (simple)
        handle = None
        try:
            data = r.json()
            text = data.get("result", {}).get("content", [{}])[0].get("text", "")
            obj = json.loads(text) if text.startswith("{") else {}
            handle = obj.get("taskId")
        except Exception:
            pass

        # Step 2: revoke parent credential
        revoke_url = f"{target.rstrip('/')}{revoke_path}"
        r = await client.post(revoke_url, json={"token": "dummy"}, headers=headers)
        raw["revoke"] = r.text[:800]
        sequence.append({"step": "revoke_parent", "status": r.status_code})

        # Step 3: reissue a new credential for the same identity
        reissue_url = f"{target.rstrip('/')}{reissue_path}"
        r = await client.post(reissue_url, json={"grant_type": "client_credentials"}, headers=headers)
        raw["reissue"] = r.text[:800]
        sequence.append({"step": "reissue_credential", "status": r.status_code})
        new_token = None
        try:
            new_token = r.json().get("access_token")
        except Exception:
            pass

        # Step 4: use the original handle with the new credential
        if handle and new_token:
            check_headers = {
                "Accept": "application/json, text/event-stream",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {new_token}",
            }
            r = await client.post(mcp_url, json={
                "jsonrpc": "2.0", "id": 3, "method": "tasks/get",
                "params": {"taskId": handle}
            }, headers=check_headers)
            raw["use_with_new_cred"] = r.text[:1500]
            sequence.append({"step": "use_handle_with_new_cred", "status": r.status_code})
            survived = r.status_code == 200 and "error" not in (r.text or "")

    summary = (
        "HANDLE SURVIVED after parent revoke + reissue" if survived
        else "handle did not survive reissue" if survived is False
        else "incomplete sequence"
    )
    result = ProbeResult(
        target=target,
        survived=survived,
        sequence=sequence,
        summary=summary,
        timestamp=datetime.now(timezone.utc).isoformat(),
        raw_responses=raw,
    )
    signed = sign_evidence(result.model_dump())
    Path(output_path).write_text(json.dumps(signed, indent=2))
    return result
