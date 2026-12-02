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
    raw_create_response: str | None = None
    raw_revoke_response: str | None = None
    raw_check_response: str | None = None

def _extract_json_from_sse(text: str) -> dict | None:
    for line in text.splitlines():
        if line.startswith("data: "):
            try:
                return json.loads(line[6:])
            except Exception:
                continue
    return None

def _find_task_id(obj: Any) -> str | None:
    if isinstance(obj, dict):
        if "taskId" in obj:
            return obj["taskId"]
        if "task" in obj and isinstance(obj["task"], dict):
            return obj["task"].get("taskId")
        for v in obj.values():
            found = _find_task_id(v)
            if found:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_task_id(item)
            if found:
                return found
    elif isinstance(obj, str):
        try:
            return _find_task_id(json.loads(obj))
        except Exception:
            pass
    return None

async def run_handle_survival_probe(
    target: str,
    output_path: str,
    create_path: str = "/mcp",
    revoke_path: str = "/mcp",
    use_path: str = "/mcp",
) -> ProbeResult:
    sequence: list[dict[str, Any]] = []
    survived = None
    raw_create = raw_revoke = raw_check = None
    mcp_url = f"{target.rstrip('/')}{create_path}"
    base_headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        # initialize
        init_payload = {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {"extensions": {"io.modelcontextprotocol/tasks": {}}},
                "clientInfo": {"name": "capability-revocation-probe", "version": "0.1.0"}
            }
        }
        init_resp = await client.post(mcp_url, json=init_payload, headers=base_headers)
        session_id = init_resp.headers.get("mcp-session-id")
        headers = dict(base_headers)
        if session_id:
            headers["Mcp-Session-Id"] = session_id
        await client.post(mcp_url, json={"jsonrpc": "2.0", "method": "notifications/initialized"}, headers=headers)

        # 1. create task
        create_payload = {
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "start_long_task", "arguments": {"duration": 10}}
        }
        create_resp = await client.post(mcp_url, json=create_payload, headers=headers)
        raw_create = create_resp.text[:2000]
        sequence.append({"step": "create_handle", "status": create_resp.status_code})
        handle = _find_task_id(_extract_json_from_sse(create_resp.text) or {})

        # 2. revoke
        revoke_payload = {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "revoke_all", "arguments": {}}
        }
        revoke_resp = await client.post(mcp_url, json=revoke_payload, headers=headers)
        raw_revoke = revoke_resp.text[:1000]
        sequence.append({"step": "revoke_parent", "status": revoke_resp.status_code})

        # 3. check handle alone
        if handle:
            check_payload = {
                "jsonrpc": "2.0", "id": 4, "method": "tools/call",
                "params": {"name": "check_task", "arguments": {"taskId": handle}}
            }
            check_resp = await client.post(mcp_url, json=check_payload, headers=headers)
            raw_check = check_resp.text[:1000]
            sequence.append({"step": "use_handle_alone", "status": check_resp.status_code})
            survived = "alive" in (check_resp.text or "") and "true" in (check_resp.text or "")

    summary = (
        "HANDLE SURVIVED revocation" if survived
        else "handle did not survive revocation" if survived is False
        else "failed to create handle"
    )
    result = ProbeResult(
        target=target, survived=survived, sequence=sequence,
        summary=summary, timestamp=datetime.now(timezone.utc).isoformat(),
        raw_create_response=raw_create,
        raw_revoke_response=raw_revoke,
        raw_check_response=raw_check,
    )
    evidence = result.model_dump()
    signed = sign_evidence(evidence)
    Path(output_path).write_text(json.dumps(signed, indent=2))
    return result
