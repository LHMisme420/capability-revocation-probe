# capability-revocation-probe

**Revocation acknowledged is not revocation demonstrated.**

## Findings

| System | Handle | Survived? | Evidence |
|--------|--------|-----------|----------|
| GitHub | Private Gist | Yes | examples/github-gist-survived.json |
| Stripe | Customer ID | Yes | examples/stripe-customer-survived.json |

## Try it

python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]" fastapi uvicorn
python app/main.py

Open http://127.0.0.1:8002
