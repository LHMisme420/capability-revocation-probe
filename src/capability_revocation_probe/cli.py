import argparse
import asyncio
import sys
from .probes.handle_survival import run_handle_survival_probe
from .probes.revoke_then_reissue import run_revoke_then_reissue

def main():
    parser = argparse.ArgumentParser(description="Durable-handle probes")
    parser.add_argument("--probe", choices=["survival", "reissue"], default="survival")
    parser.add_argument("--target", required=True)
    parser.add_argument("--output", default="evidence.json")
    parser.add_argument("--create-path", default="/mcp")
    parser.add_argument("--revoke-path", default="/oauth/revoke")
    parser.add_argument("--reissue-path", default="/oauth/token")
    args = parser.parse_args()

    try:
        if args.probe == "reissue":
            result = asyncio.run(run_revoke_then_reissue(
                args.target, args.output,
                create_path=args.create_path,
                revoke_path=args.revoke_path,
                reissue_path=args.reissue_path,
            ))
        else:
            result = asyncio.run(run_handle_survival_probe(
                args.target, args.output,
                create_path=args.create_path,
                revoke_path=args.revoke_path,
            ))
        print(result.summary)
        sys.exit(0 if result.survived is False else 1)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)

if __name__ == "__main__":
    main()
