"""运行状态仓库中转（runtime-data 分支，单提交快照，force 更新）。

restore：从 runtime-data 分支取回 data/（状态库 + 共享池），facts 解压还原。
save   ：把生产运行数据打包成单根提交 force-push 到 runtime-data。

红线与瘦身：
- u08_position_t 目录（用户持仓私有）永不上传；
- 测试库 state.test.sqlite / shared_pool-test / logs / .lock 永不上传；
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
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BRANCH = "runtime-data"
FACT_KEEP_PER_DAY = 4
FACT_KEEP_DAYS = 7
EXCLUDE_UNITS = {"u08_position_t"}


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



def _copy_ai_feedback(staging: Path) -> int:
    """Persist only public AI feedback payloads; never copy U08 private Position-T data."""
    source = DATA / "ai_feedback"
    if not source.exists():
        return 0
    copied = 0
    for area in ("inbox", "raw"):
        area_root = source / area
        if not area_root.exists():
            continue
        for path in area_root.rglob("*"):
            if not path.is_file() or path.is_symlink():
                continue
            rel = path.relative_to(source)
            # Unit IDs are the second path component: <area>/<ai_id>/<unit_id>/...
            parts = rel.parts
            if len(parts) >= 3 and parts[2] == "u08_position_t":
                continue
            if path.suffix not in (".json", ".jsonl"):
                continue
            target = staging / "data" / "ai_feedback" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            copied += 1
    return copied


def _stage(staging: Path) -> None:
    """把允许中转的生产数据复制到 staging/data。"""
    # 1) 各单元状态库与用户配置（排除私有单元/测试库）
    units_dir = DATA / "units"
    if units_dir.exists():
        for ud in sorted(units_dir.iterdir()):
            if not ud.is_dir() or ud.name in EXCLUDE_UNITS:
                continue
            for fname in ("state.sqlite", "config.json"):
                src = ud / fname
                if src.exists():
                    dst = staging / "data" / "units" / ud.name / fname
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
    # U26 multi-AI comparison history is durable public learning output.
    u26_compare = units_dir / "u26_learning" / "ai_comparisons"
    if u26_compare.exists():
        shutil.copytree(u26_compare, staging / "data" / "units" / "u26_learning" / "ai_comparisons")
    # 2) 共享池 outputs（公开结论，追加式事件流）
    out_src = DATA / "shared_pool" / "outputs"
    if out_src.exists():
        shutil.copytree(out_src, staging / "data" / "shared_pool" / "outputs")
    # 3) 多 AI 反馈信息箱：只中转公开 JSON/JSONL；严格排除 U08 私有单元。
    feedback_count = _copy_ai_feedback(staging)
    print(f"[snapshot] 多 AI 反馈公开文件中转 {feedback_count} 个（U08 私有数据排除）。")
    registry = DATA / "ai_feedback" / "ai_registry.json"
    if registry.exists() and not registry.is_symlink():
        target = staging / "data" / "ai_feedback" / "ai_registry.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(registry, target)
    # 4) facts：限日期、限份数、gzip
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
