"""Manual U27 notification worker entrypoint; no schedule or provider runs by default."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.notifications import process_outbox  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manual U27 notification worker")
    parser.add_argument(
        "--confirm-external-delivery",
        action="store_true",
        help="Allow the worker to honor explicit environment opt-ins and provider credentials.",
    )
    args = parser.parse_args(argv)
    env = dict(os.environ)
    if not args.confirm_external_delivery:
        # Even if CI/local environment variables were accidentally set, the default CLI is dry.
        env["U27_NOTIFICATIONS_ENABLED"] = "false"
        env["U27_NOTIFICATIONS_APPROVED"] = "false"
    result = process_outbox(ROOT, env=env)
    print("U27_NOTIFICATION_RECEIPTS=" + str(result), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
