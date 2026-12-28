# 2026-12-28｜多AI共享池跨 workflow 持久化 + 对比闭环实测（阶段5 第4项）

## 问题
共享池推荐在 `data/multi_ai_pool/` 下，`ci/snapshot.py` 只中转 units/shared_pool/facts → CI 每轮 restore 后丢失，compare_audit 无数据。

## 解决
- `_stage_multi_ai_pool()`：结构化白名单中转（10 字段），丢弃 reason/extra；逐条校验 + 拒绝 U08；无自由文本进公开 runtime-data（符合安全边界）。
- restore 复用 `git checkout FETCH_HEAD -- data`，无需额外代码。
- 4 tests；全量 809 OK。

## 对比闭环实测
- 云仓小艺1 11 条 + runtime-data 12-28 公开输出 → agreements=11、ai_only=0、xiaoyi_only=92。
- 小艺1 首批与主系统同单元同箱型 → 一致率 100%（预期，基线对齐）。

## 教训
- 跨 workflow 状态要进 snapshot 才能持久化；进公开 runtime-data 前必须剥离自由文本。
- 对比审计读 `data/shared_pool/outputs/<unit>/events.jsonl`（不是 latest.json）——本地实测需要 events.jsonl。
