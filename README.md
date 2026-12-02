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

