# capability-revocation-probe

Differential probes that test whether a durable application-level handle
continues to authorize actions after the parent credential is revoked.

**Revocation acknowledged is not revocation demonstrated.**

## Real finding: GitHub Actions run IDs

A GitHub Actions run ID created under token A remained fully readable after
token A was revoked and replaced with token B.

- Handle: `46944061980`
- Evidence: [`evidence-github-actions.json`](./evidence-github-actions.json)

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
