import argparse
import asyncio
import sys
from .probes.handle_survival import run_handle_survival_probe

def main():
    parser = argparse.ArgumentParser(description="Durable-handle survival probes")
    parser.add_argument("--target", required=True)
    parser.add_argument("--output", default="evidence.json")
    args = parser.parse_args()
    try:
        result = asyncio.run(run_handle_survival_probe(args.target, args.output))
        print(result.summary)
        sys.exit(0 if result.survived is False else 1)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
if __name__ == "__main__":
    main()
