# 2026-12-29｜小艺1 共识推荐自动生成 + 共识审计字段兼容修复（阶段5 第6项）

## 发现的困难
- `ci/unit_consensus_audit.py` 用 `case.get("unit_id")`，但 U26 cases schema_version 2 字段是 `"unit"`；单测用 `unit_id` 所以没暴露 → 生产 15 条 cases 共识恒为 0（`groups=0`）。
- 排查方法：拉 runtime-data 的 `data/units/u26_learning/cases.jsonl` 本地跑审计，看 `total_cases=15` 而 `groups=0`，对比 cases 字段名定位。

## 解决
- 兼容读取 `unit_id or unit`；实测 `groups` 0 → 15。
- 新增 `ci/multi_ai_xiaoyi1_emit.py`：复用 `build_consensus` + `core.multi_ai_pool.append_recommendation`（幂等/白名单/U08 拒绝），默认 dry-run，`--apply` 才写；只对强箱（recommend/candidate）单元产出。
- 5 tests；全量 820 tests OK。

## 教训
- 单测夹具字段要和真实 schema 对齐，否则会掩盖"生产恒空"的静默失效；真实数据回归（拉一份 runtime-data 实跑）是有效手段。
- 自动生成器默认 dry-run，写盘显式 `--apply`，避免流水线副作用。
