# capability-revocation-probe

Differential probes that test whether a durable application-level handle
continues to authorize actions after the parent credential is revoked.

**Revocation acknowledged is not revocation demonstrated.**

## What it does

The probe runs a short sequence:

1. Obtain a credential / session
2. Create a durable handle (taskId, job ID, capability, etc.)
3. Revoke the parent credential
4. Attempt to use **only** the handle

If the handle still authorizes work, the probe reports `HANDLE SURVIVED revocation` and writes a signed evidence file.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Run against the included deliberate server (full demo)

```bash
# terminal 1
python deliberate_task_server.py

# terminal 2
capability-probe --target http://127.0.0.1:3002 --output evidence.json
python -m capability_revocation_probe.verify evidence.json
```

You should see `HANDLE SURVIVED revocation` and a verified signature.

## Status

Working end-to-end demonstration against a local MCP server that deliberately keeps task handles alive after revoke.

## Real task-handle demo

A minimal TypeScript server that returns proper taskIds was tested.
The probe extracted the handle and reported:

```
HANDLE SURVIVED revocation/session drop
```

Signed evidence: evidence-ts-tasks.json

## Verifying the in-process evidence

The file evidence-in-process.json is a signed report of the in-process authorization tests.

Expected public key fingerprint (SHA-256 of the raw Ed25519 public key):

```
1b976c72b6400aeab7b8dd182cfd6fc020d2e22ee7b2411f6c3c111bd6cd7e
```

To verify, supply your own trusted copy of the public key and run the verification script shown in the project discussion.

Confirm the fingerprint through an independently trusted channel before relying on the signature.

## Verifying the in-process evidence

The file evidence-in-process.json is a signed report of the in-process authorization tests.

Expected public key fingerprint (SHA-256 of the raw Ed25519 public key):

```
1b976c72b6400aeab7b8dd182cfd6fc020d2e22ee7b2411f6c3c111bd6cd7e
```

To verify, supply your own trusted copy of the public key and run the verification script shown in the project discussion.

Confirm the fingerprint through an independently trusted channel before relying on the signature.
