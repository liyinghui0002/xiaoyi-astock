"""运行状态仓库中转（runtime-data 分支，单提交快照，force 更新）。

restore：从 runtime-data 分支取回 data/（状态库 + 共享池），facts 解压还原。
save   ：把生产运行数据打包成单根提交 force-push 到 runtime-data。

红线与瘦身：
- u08_position_t 目录（用户持仓私有）永不上传；
- 测试库 state.test.sqlite / shared_pool-test / logs / .lock 永不上传；
- CI回执保留最近14个A股交易日及其间周末/节假日回执，日历未知/不完整时保守回退30个自然日；
- facts 每 kind/date 只保留最新 4 份快照并 gzip；日期超过 7 天的 facts 清除
  （outputs 事件流与各单元状态库是追加式历史，完整保留）。
"""
from __future__ import annotations

import gzip
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT))  # 直接运行（python3 ci/snapshot.py）时保证 core 可导入（E-26）
BRANCH = "runtime-data"
FACT_KEEP_PER_DAY = 4
FACT_KEEP_DAYS = 7
EXCLUDE_UNITS = {"u08_position_t"}
# U26 正式案例库属于生产学习状态；test/ 下案例不进入 runtime-data。
EXTRA_UNIT_FILES = {"u26_learning": ("cases.jsonl",)}


def _receipt_retention_cutoff(today: date) -> date:
    """Keep 14 A-share trading days, respecting calendar overrides and uncertainty."""
    try:
        from core import calendar

        start = today - timedelta(days=60)
        trading_days = []
        day = start
        while day <= today:
            state = calendar.status(day)
            is_trading = state.get("trading_day")
            source = state.get("source")
            if is_trading is None:
                return today - timedelta(days=30)

            # A weekday marked closed by the cached calendar must be explained
            # by workday_closed; otherwise the annual calendar may be incomplete.
            if day.weekday() < 5 and is_trading is False and source != "override":
                if day.isoformat() not in calendar.holiday_list(day.year):
                    return today - timedelta(days=30)

            if is_trading is True:
                trading_days.append(day)
            day += timedelta(days=1)

        if len(trading_days) >= 14:
            return trading_days[-14]
    except Exception:
        pass

    # If the calendar is missing/incomplete or contains unexplained weekdays,
    # preserve a wider window rather than pruning audit evidence.
    return today - timedelta(days=30)


def git(*args: str, check: bool = True, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, check=check,
                          capture_output=True, text=True, env=env)


def restore() -> None:
    r = git("fetch", "--depth=1", "origin", BRANCH, check=False)
    if r.returncode != 0:
        print(f"[restore] 分支 {BRANCH} 不存在或不可达，冷启动。stderr={r.stderr.strip()[:200]}")
        return
    # 只取 data/，不碰工作区代码
    git("checkout", "FETCH_HEAD", "--", "data")
    git("reset", "-q", "--", "data")  # 取消暂存，避免污染后续 main 提交
    n = 0
    for gz in DATA.rglob("*.json.gz"):
        raw = gz.with_suffix("")  # *.json
        with gzip.open(gz, "rb") as fi, open(raw, "wb") as fo:
            shutil.copyfileobj(fi, fo)
        gz.unlink()
        n += 1
    print(f"[restore] 已取回运行状态，facts 解压 {n} 份。")


def _stage(staging: Path) -> None:
    """把允许中转的生产数据复制到 staging/data。"""
    # 1) 各单元状态库与用户配置（排除私有单元/测试库）
    units_dir = DATA / "units"
    # Resolve only real unit directories directly beneath data/units.  A
    # symlinked unit directory must not bypass EXCLUDE_UNITS.
    if units_dir.exists() and not units_dir.is_symlink():
        units_root = units_dir.resolve(strict=True)
        for ud in sorted(units_dir.iterdir()):
            if ud.name in EXCLUDE_UNITS or ud.is_symlink() or not ud.is_dir():
                continue
            try:
                unit_root = ud.resolve(strict=True)
                unit_root.relative_to(units_root)
            except (OSError, RuntimeError, ValueError):
                continue
            extra_files = EXTRA_UNIT_FILES.get(ud.name, ())
            for fname in ("state.sqlite", "config.json", *extra_files):
                src = ud / fname
                # copy2 follows symlinks by default. Reject them explicitly,
                # then verify the resolved regular file remains in this unit.
                if src.is_symlink() or not src.is_file():
                    continue
                try:
                    resolved_src = src.resolve(strict=True)
                    resolved_src.relative_to(unit_root)
                except (OSError, RuntimeError, ValueError):
                    continue
                dst = staging / "data" / "units" / ud.name / fname
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(resolved_src, dst)
    # 2) 共享池 outputs（公开结论，追加式事件流）
    out_src = DATA / "shared_pool" / "outputs"
    if out_src.exists():
        shutil.copytree(out_src, staging / "data" / "shared_pool" / "outputs")
    # 3) facts：限日期、限份数、gzip
    # 4) CI回执：保留最近14个A股交易日及其间周末/节假日，供跨日审计与watchdog回读
    import json as _json
    from core.clock import today_str as _today
    today = date.fromisoformat(_today())
    cutoff = _receipt_retention_cutoff(today)
    logs_src = DATA / "logs"
    retained_receipts = 0
    if logs_src.exists() and not logs_src.is_symlink():
        try:
            logs_root = logs_src.resolve(strict=True)
        except (OSError, RuntimeError):
            logs_root = None
        if logs_root is not None:
            for f in sorted(logs_src.glob("ci_*.json")):
                if f.is_symlink() or not f.is_file():
                    continue
                try:
                    resolved = f.resolve(strict=True)
                    resolved.relative_to(logs_root)
                    receipt = _json.loads(resolved.read_text(encoding="utf-8"))
                    if not isinstance(receipt, dict):
                        continue
                    mode = str(receipt.get("mode") or "normal").strip().lower()
                    if mode != "normal":
                        continue
                    started = str(receipt.get("started_at") or "")
                    receipt_day = date.fromisoformat(started[:10])
                except (OSError, RuntimeError, ValueError, _json.JSONDecodeError):
                    continue
                if cutoff <= receipt_day <= today:
                    dst = staging / "data" / "logs" / f.name
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(resolved, dst)
                    retained_receipts += 1
    print(f"[snapshot] 保留CI回执 {retained_receipts} 份，窗口 {cutoff.isoformat()} 至 {today.isoformat()}")
    facts_src = DATA / "shared_pool" / "facts"
    if facts_src.exists():
        from datetime import date
        cutoff = (date.today() - timedelta(days=FACT_KEEP_DAYS)).isoformat()
        for kind_dir in sorted(facts_src.iterdir()):
            if not kind_dir.is_dir():
                continue
            for date_dir in sorted(kind_dir.iterdir()):
                if not date_dir.is_dir() or date_dir.name < cutoff:
                    continue
                files = sorted(date_dir.glob("*.json"))[-FACT_KEEP_PER_DAY:]
                for f in files:
                    dst = (staging / "data" / "shared_pool" / "facts" /
                           kind_dir.name / date_dir.name / (f.name + ".gz"))
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with open(f, "rb") as fi, gzip.open(dst, "wb", compresslevel=6) as fo:
                        shutil.copyfileobj(fi, fo)


def save() -> None:
    with tempfile.TemporaryDirectory() as td:
        staging = Path(td)
        _stage(staging)
        if not any(staging.rglob("*")):
            print("[save] 无可中转数据，跳过。")
            return
        idx = Path(td) / "index"
        env = {**os.environ, "GIT_INDEX_FILE": str(idx)}
        git("read-tree", "--empty", env=env)
        files = [p for p in staging.rglob("*") if p.is_file()]
        # 分批 add，避免命令行过长
        for i in range(0, len(files), 200):
            batch = files[i:i + 200]
            rels = [str(p.relative_to(staging)) for p in batch]
            subprocess.run(["git", "--work-tree", str(staging), "add", "--", *rels],
                           cwd=ROOT, check=True, env=env, capture_output=True, text=True)
        tree = git("write-tree", env=env).stdout.strip()
        msg = f"runtime snapshot {os.environ.get('GITHUB_RUN_ID', 'local')}"
        commit = git("commit-tree", tree, "-m", msg, env=env).stdout.strip()
        # 单根提交，force 更新：分支永远只有一个提交，历史不膨胀
        r = git("push", "--force", "origin", f"{commit}:refs/heads/{BRANCH}", check=False)
        if r.returncode != 0:
            print(f"[save] push 失败：{r.stderr.strip()[:300]}")
            sys.exit(1)
        size = sum(p.stat().st_size for p in files)
        print(f"[save] 已中转 {len(files)} 个文件（{size/1024/1024:.1f} MB）→ {BRANCH}@{commit[:8]}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "restore":
        restore()
    elif cmd == "save":
        save()
    else:
        raise SystemExit("用法: python3 ci/snapshot.py restore|save")
