"""统一路径与全局配置（只放基础设施，不放业务规则）。"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("XIAOYI_ASTOCK_HOME", Path(__file__).resolve().parent.parent))
DATA = ROOT / "data"
UNITS_DATA = DATA / "units"
POOL = DATA / "shared_pool"
POOL_TEST = DATA / "shared_pool-test"
LOGS = DATA / "logs"

APP_VERSION = "2.0.0"


def ensure_dirs() -> None:
    for d in (DATA, UNITS_DATA, POOL, POOL_TEST, LOGS):
        d.mkdir(parents=True, exist_ok=True)


def unit_dir(unit_id: str) -> Path:
    d = UNITS_DATA / unit_id
    d.mkdir(parents=True, exist_ok=True)
    return d
