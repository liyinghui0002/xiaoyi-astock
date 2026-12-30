# 2026-12-30｜段 82 成员身份互斥完备对账：困难、思路与办法（自我学习箱）

规则：`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001`（蓝图 §45.29，多 AI 参与选股系统单元）。
触发：用户「继续未完成的工作，继续全面的排查，需要合并/优化/修改/往后推进的所有工作继续」。
性质：纯内容只读守卫扩展，只改 `ci/multi_ai_daily_feedback.py` 唯一入口与文档/测试接线；零 IO / 零网络 / 无时钟；不部署、不启用触发器、不写运行数据、不发送通知、不交易。

## 一、全面排查的口径（先查明再动手）

| 排查面 | 实测结果 | 处理 |
|---|---|---|
| 三仓 HEAD | public main `2f844b3`、云仓 `33f4944`、runtime-data `b9547da` 无新增 | 基线固定，凭据只由 `gh_env.sh` 的 `GITHUB_TOKEN` 加载 |
| 开放 PR / 分支 | 15 个开放 PR（仅 #365 非 Draft）/ 66 远程分支 | 本单元自身无未合并 PR；并发窗口 PR 不擅自合并 |
| 并发窗口 | 关闭 #370 / #371（均未合并），新建 #373（非 Draft、`clean`，四向规则 ID 对账）与 #374（Draft） | 逐条读 #373 diff 与断言，接线按四向口径；共享文件保留双方 |
| 基线 | 1944 tests / preflight 132/132 / paths 183 / manifest 29 units 0 errors 2 warnings / 依赖审计 32 units | 每段实测，不沿用上一版数字 |
| 契约清单 | 段 76 唯一分层语义源、段 77 七项白名单透传、段 78/79/80/81 四层对账 | 先去重再认领缺口 |
| 挂起项 | #305、B/C 类字段、U19 自然回执、08:30 首次运行回执、云仓 `operational-activity.json` | 证据未到达或需生产授权，如实 UNKNOWN、不 `run_now` |

## 二、缺口实证（避免臆造优化点）

初判「`undeclared_ai_ids` 从未被对账」，但用真实 154 条共享池快照实测发现段 79
`_independence_group_parity` 会做 `union & set(undeclared)`；把 `undeclared_ai_ids`
改成 `['xiaoyi1']` 会触发 `undeclared_in_groups`。**收窄假设**：真正盲区是
「五层一律用 `set()` 折叠重复项」，段 79 只查分组并集与 `declared` 的去重集合，
段 78 只查 `declared` 与观测的去重集合，段 80/81 也用 `sorted(set(...))` 派生输出。

三类篡改在四开关同开下前五层全部仍通过，实证盲区：

| 篡改 | 段 78 | 段 79 | 段 80 | 段 81 |
|---|---|---|---|---|
| `declared_ai_ids=['xiaoyi1','xiaoyi_duck','xiaoyi_duck']` | `annotation_covers_observed_ai_ids` | `group_parity_verified` | `coherence_verified` | `provenance_parity_verified` |
| `undeclared_ai_ids=['ghost_ai','ghost_ai']` | 同 | 同 | 同 | 同 |
| `outcome_horizons_declared=['T+1','T+1']` | 同 | 同 | 同 | 同 |

思路：不新建平行观测器，按 `RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发，
只给 `independence_bridge_section` 加第 6 个可选参数与 `build_feedback` 新关键字、
CLI `--independence-membership-parity`；观测集合直接复用段 78 参数，不新增输入通道。

## 三、困难与解决办法

| 困难 | 根因 | 办法 |
|---|---|---|
| 盲区假设过宽，实测被段 79 部分覆盖 | 只读代码未看 `_independence_group_parity` 对 `undeclared` 的交叉检查 | 先用真实快照逐项跑 CLI 实测，把缺口收窄到「重复项静默折叠」再写测试 |
| 先红 87 tests 中 `test_switch_on_without_annotation` 失败 | 测试辅助 `_bridge(annotation=None)` 会把 `None` 换成默认有效标注 | 直接调用 `fb.independence_bridge_section(None, None, False, False, False, True)` 显式表达「未提供」（沿用段 80 同类教训） |
| `test_membership_line_in_section_four` 断言用错章节索引 | 五节 `##` 标题为 [4,11,18,24,29]，第四节是 heads[3]、第五节 heads[4] | 按真实 Markdown 行号改为 `target > heads[3]` 且 `target < heads[4]`，不改实现 |
| 并发窗口 #370/#371 关闭、#373 改 preflight/AGENTS/自检 | 多平台多线共享文件 | 先读 #373 diff 与四向断言；新 RULE 同时登记在 AGENTS 正文、自检正文、两个必需标记元组；`replace_all` 只匹配含「来源声明只对账不裁决」的两个权威列表，不误伤 README 第三列表 |
| 接线数字首稿按惯性写 | preflight/paths 每次实际增量 | 以实测为准：preflight 132 → **136/136**、paths 183 → **184**；不沿用上一版数字 |

## 四、实现与证据纪律

- 八态 bounded `MEMBERSHIP_PARITY_STATES`：`membership_not_checked` / `membership_shape_invalid` /
  `duplicate_declared_ai_ids` / `duplicate_undeclared_ai_ids` / `duplicate_outcome_horizons` /
  `declared_undeclared_overlap` / `undeclared_in_observed` / `membership_parity_verified`；
  NOTES/HINTS 全覆盖；17 项 `MEMBERSHIP_PARITY_FIELDS` 一律 `membership_` 前缀，不与段 79/80/81 键串台。
- 优先级固定：未提供标注 → 形状（含观测集合形状）→ 三类重复 → 已标注/未标注重叠 → 未标注与观测冲突 → 互斥完备成立；
  一律 fail closed 只记状态、不裁决、不抬升；`agreements`/`ai_only` 不合并、不求和。
- `ai_id` 复用 `core.multi_ai_pool.AI_ID_RE`、窗口复用 `compare.OUTCOME_HORIZONS` 单一语义源；
  不重复解析共享池或对比报告、不重新生成段 76 分层结果。
- 恒 `membership_is_consensus_evidence=False` / `membership_non_gate=True` / `membership_is_gate=False`；
  **成员身份只对账不裁决**，不代表独立推演、揭盲或收益已核验。
- 不传开关时段 77/78/79/80/81 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；
  Markdown 仅在「四、证据分层与运行事实」追加一行只读标注。

## 五、状态分层（不跨级宣称）

已检查（基线/并发/契约）→ 已修改（唯一入口 + 接线）→ 精确 HEAD 测试（先红后绿：87 tests，
14 failures / 68 errors → 仅接线守卫红 → 逐项接线后全绿）→ 已提交 → 已合并 → 资料权威回写 →
分支清理登记 → 生产验收（未到达，UNKNOWN）。PR 关闭不等于合并；CI 通过不等于生产运行。

## 六、边界

未改 `core/multi_ai_pool.py` 白名单/schema、未新增 B/C 类字段、未追溯改写 154 条历史记录、
未写共享池 JSONL / runtime-data、未改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、
cron/Secret/Runner、通知、交易、U08 或定时任务配置；未关闭或编辑其他窗口 PR、未合并 #305、
未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 写入、未发送真实通知。
Owner 授权只代行普通代码/文档/测试 PR 合并决策，不扩张到部署或生产副作用。
