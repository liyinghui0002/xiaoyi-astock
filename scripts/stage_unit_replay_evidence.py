"""Stage reviewed replay evidence into each owning unit's private data directory.

This copies only unit-scoped evidence references. It never writes shared_pool or production state.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "units" / "replay_evidence"
DEFAULT_TARGET = ROOT / "data" / "units"


def stage_evidence(target_root: Path = DEFAULT_TARGET) -> list[Path]:
    staged = []
    for source in sorted(SOURCE.glob("*.json")):
        record = json.loads(source.read_text(encoding="utf-8"))
        unit_id = record.get("unit_id")
        if not unit_id or source.stem != unit_id:
            raise ValueError(f"unit evidence ownership mismatch: {source.name}")
        if not isinstance(record.get("cases"), list):
            raise ValueError(f"cases must be a list: {source.name}")
        for case in record["cases"]:
            if not case.get("symbol") or not case.get("as_of"):
                raise ValueError(f"case missing symbol/as_of: {source.name}")
        dest_dir = target_root / unit_id / "replay"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / "evidence.json"
        dest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        staged.append(dest)
    return staged


if __name__ == "__main__":
    paths = stage_evidence()
    print(json.dumps({"staged": len(paths), "paths": [str(p) for p in paths],
                      "shared_pool_written": False, "production_state_written": False},
                     ensure_ascii=False, indent=2))
