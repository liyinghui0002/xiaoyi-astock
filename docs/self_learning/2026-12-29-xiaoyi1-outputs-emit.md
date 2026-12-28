# 2026-12-29｜小艺1 公开输出自动生成推荐（阶段5 第7项）

## 背景
共识源（U26 cases ≥2 单元）在真实数据常为 0（12-28：u29×12 pending + u28×3 watch，无重叠）→ 小艺1 无稳定产出，共享池对比缺数据。

## 实现
- `ci/multi_ai_xiaoyi1_emit.py --source outputs`：读 13 个策略/研究单元最新公开输出（pool.read_output_history limit=1），抽 recommend/candidate → 小艺1 推荐；extra.reason = 公开 risks 拼接 ≤200 字。
- 排除 u08/u27/u29；watch/pending 不产出；默认 dry-run，--apply 才写；幂等/白名单复用 core.multi_ai_pool。
- 7 tests；全量 822 OK；实测 u03/u06/u09 → 37 条。

## 教训
- 公开输出 payload 的箱型键是 `recommend/candidate/watch/pending`（不是 public_boxes），`multi_ai_pool._safe_items` 已兼容两者。
- 公开理由只放 extra（云仓导出可见），runtime-data snapshot 仍剥离自由文本——安全边界不破。
