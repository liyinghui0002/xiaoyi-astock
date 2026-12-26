"""Manual U27 notification worker entrypoint; no schedule or provider runs by default."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.notifications import process_outbox  # noqa: E402


def main() -> int:
    result = process_outbox(ROOT)
    print("U27_NOTIFICATION_RECEIPTS=" + str(result), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
