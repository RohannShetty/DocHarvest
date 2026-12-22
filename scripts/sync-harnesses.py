"""Generate the web compatibility catalog from the canonical package resource."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src" / "docharvest" / "compatibility.json"
TARGET = ROOT / "docs" / "data" / "harnesses.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the web copy instead of rewriting it")
    args = parser.parse_args()
    result = json.dumps(json.loads(SOURCE.read_text(encoding="utf-8")), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not TARGET.is_file() or TARGET.read_bytes() != result.encode("utf-8"):
            print("Compatibility catalog is stale; regenerate with python scripts/sync-harnesses.py")
            return 1
        return 0
    TARGET.write_bytes(result.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
