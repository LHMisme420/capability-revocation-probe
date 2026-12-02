import argparse
import asyncio
import sys
from .probes.handle_survival import run_handle_survival_probe

def main():
    parser = argparse.ArgumentParser(description="Durable-handle survival probes")
    parser.add_argument("--target", required=True, help="Base URL")
    parser.add_argument("--output", default="evidence.json")
    parser.add_argument("--create-path", default="/tasks", help="Path that creates the handle")
    parser.add_argument("--revoke-path", default="/oauth/revoke", help="Path that revokes the parent credential")
    parser.add_argument("--use-path", default="/tasks/{handle}", help="Path that uses the handle (must contain {handle})")
    args = parser.parse_args()

    try:
        result = asyncio.run(run_handle_survival_probe(
            args.target,
            args.output,
            create_path=args.create_path,
            revoke_path=args.revoke_path,
            use_path=args.use_path,
        ))
        print(result.summary)
        sys.exit(0 if result.survived is False else 1)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)

if __name__ == "__main__":
    main()
