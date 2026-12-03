# capability-revocation-probe

**Revocation acknowledged is not revocation demonstrated.**

GitHub private Gists survive token revocation.

Signed proof is in examples/github-gist-survived.json

## Try it

python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]" fastapi uvicorn
python app/main.py

Then open http://127.0.0.1:8002
