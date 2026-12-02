import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from cryptography.hazmat.primitives.serialization import load_pem_private_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from evidence import write_evidence


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--signing-key", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("evidence.json"))
    args = parser.parse_args()

    key = load_pem_private_key(args.signing_key.read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        parser.error("--signing-key must point to an Ed25519 private key")

    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], text=True).strip()

    commit = git("rev-parse", "HEAD")
    dirty = bool(git("status", "--porcelain"))
    test_file = "tests/test_task_revocation.py"

    with TemporaryDirectory() as tmp:
        xml_path = Path(tmp) / "pytest.xml"
        run = subprocess.run([
            sys.executable, "-m", "pytest", "-q", test_file,
            f"--junitxml={xml_path}",
        ])
        if not xml_path.is_file():
            print("No pytest report was produced; nothing was signed.", file=sys.stderr)
            return run.returncode or 1

        cases = []
        for case in ET.parse(xml_path).iter("testcase"):
            outcome = next(
                (tag for tag in ("error", "failure", "skipped")
                 if case.find(tag) is not None),
                "passed",
            )
            cases.append({
                "name": case.attrib["name"],
                "outcome": outcome,
            })

    write_evidence(args.output, {
        "scope": "in_process_fixture",
        "git_commit": commit,
        "working_tree_dirty_at_start": dirty,
        "test_file": test_file,
        "pytest_exit_code": run.returncode,
        "cases": cases,
    }, key)
    print(f"Signed fixture results written to {args.output}")
    return run.returncode


if __name__ == "__main__":
    raise SystemExit(main())
