"""Owner tool: sign an APR-* JSON file with PP_OWNER_APPROVAL_KEY."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from services.memory_evaluation_suite import OWNER_APPROVAL_KEY_ENV, sign_approval


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: sign_approval.py <approval.json>", file=sys.stderr)
        return 2
    key = os.environ.get(OWNER_APPROVAL_KEY_ENV, "")
    if len(key) < 32:
        print(f"ERROR: set {OWNER_APPROVAL_KEY_ENV} (32+ characters)", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    record = json.loads(path.read_text(encoding="utf-8"))
    record["signature"] = sign_approval(record, key)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Signed {record.get('id')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
