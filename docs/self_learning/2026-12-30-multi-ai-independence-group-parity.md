# 2026-12-30｜第七十九段：分组归属一致性对账自我学习档案

> 规则 ID：`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001`（段 79）
> 上位规则：`MULTI_AI_DAILY_FEEDBACK_001`（段 69）、`MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001`（段 72）、`MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001`（段 76）、`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001`（段 77）、`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001`（段 78）、`BRANCH_CLEANUP_RECHECK_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发、`SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。
> 性质：资料与规律归档（资料权威回写）；只读规则入口，不是自动 Hook、不是调度器、不是生产验收。

## 1. 触发与断点续传

- 用户「继续优化推进」；沿用 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策，及段 78 的三条纪律：该修改就修改、该优化就优化、需要合并就合并；旧分支复核无用后删除或标记好；多平台多线一定查明别的 AI 进程会不会干扰。
- 实时回读：public main `d021fcd`、云仓 main `d181540`、runtime-data `b9547da`（无新增）、开放 PR 13 个（仅 #365 非 Draft，U30 P6 同步，最后活动 `2026-12-30T01:06:33Z`）、远程分支 59 个；近 15 个 Actions run 全部为 01:02–01:09Z 的 main 卫生检查（SUCCESS），无 `on: delete`、两仓无 `.git/*.lock`、本地仅宿主 prewarm 进程。基线 `python3 -m unittest discover -s tests -p 'test_*.py'` → **1703 tests OK**、preflight **117/117**、CI paths **179**、manifest **0 errors / 2 warnings**。
- 结论：另一 AI 窗口（U30 系列）在 09:06 之后无新写入，本段纯内容扩展不与其冲突；合并前仍按纪律再回读一次。

## 2. 困难与解决思路（本段重点）

| 困难 / 风险 | 解决思路 | 解决办法 |
|---|---|---|
| 会话重启后凭据环境变量为空，`gh pr list` 报未登录 | 先查 `gh auth status` 与凭据文件，区分「未登录」与「变量未 source」 | `source gh_env.sh`（仅 `GITHUB_TOKEN`，不写入仓库/日志/提交）后每个 Bash 调用前置加载；不打印凭据值 |
| `python3.11 -m pytest -q` 因 pylama 缺 `pkg_resources` 报错 | 不能把工具链故障当成项目测试失败 | 回读 PROGRESS 历史命令，改用仓库既有口径 `python3 -m unittest discover -s tests -p 'test_*.py'`，得 1703 tests OK |
| preflight 无 `--format json` 参数，首次解析失败 | 先 `--help` 核对真实 CLI 契约再调用 | 直接运行 `python3 ci/xiaoyi_full_mode_preflight.py`（输出即 JSON），不臆造参数 |
| 沿用段 76/77/78 链条时容易「再建一个审计脚本」 | V2 防重复开发 + `RULE_TO_CALLSITE_CLOSURE_001`：先功能级盘点既有能力，再判缺口 | 只扩展 `ci/multi_ai_daily_feedback.py` 唯一入口，新增 3 个纯内容函数与 1 个可选开关，不新建 ci 脚本/共享池/调度器 |
| 新增字段可能与段 77 桥接既有键（`state` / `non_gate` / `counts_are_consensus_evidence`）串台 | 命名隔离 + 测试断言 | 新键统一 `group_` 前缀，恒假标志另起 `group_counts_are_consensus_evidence`；测试显式核对桥接既有键未被覆盖 |
| 测试里 `fb.compare` 与测试模块 `compare` 是不同模块对象（ci 包导入 vs 顶层导入） | 不按对象身份断言，按语义源内容断言 | 改为 `fb.compare.LAYERING_STATES` 与 `fb.multi_ai_pool.AI_ID_RE` 内容断言，`GROUP_PARITY_CLASSES` 用值相等 |
| 覆盖成立（段 78）仍可能分组错乱，审核者误把错乱计数当分层证据 | 把「覆盖对账」与「分组归属对账」拆成两个独立只读段落，互不冒充 | 七态 bounded + 固定优先级（形状 → 计数形状 → 重复 → 未标注混入 → 集合不一致），fail closed 只记状态、不裁决 |
| 分组计数 `agreements`/`ai_only` 被求和/合并会诱导「共识证据」误读 | 段 76 明确"不合并 counts、不改对比结论" | 只验非负整数形状，`group_counts_shape_valid` 布尔；不输出合计值、恒 `group_counts_are_consensus_evidence=False` |

## 3. 缺口定位（先核查再动手）

- 已存在：段 69 每日反馈生成器、段 72 `seat_bridge_section`、段 76 `comparison_layering_attribution`（四态 `by_independence`）、段 77 `independence_bridge_section`（7 项字段白名单 + `by_independence_counts` + 12 项证据纪律恒假标志）、段 78 `_independence_coverage`（declared ↔ observed 六态对账）。
- 真实缺口：段 78 只比 `declared_ai_ids` 与本包观测集合，**段 77 透传的四态分组内 ai_id 从未经归属一致性校验**。标注由调用方显式提供（可能是手工改写或从别处快照复制的 JSON），因此存在「`annotation_covers_observed_ai_ids` 成立但分组归属错乱」：组内/跨组重复席位、未标注 ai_id 混入分组、分组并集 ≠ 已标注集合、`agreements`/`ai_only` 形状非法。
- 判定：这是纯内容守卫缺口，不需要新数据、不需要新入口、不需要生产授权，符合「只扩展唯一入口」范式。

## 4. 实现契约

- `independence_bridge_section(annotation, observed_ai_ids=None, group_parity=False)` 第 3 个可选参数；`build_feedback(..., independence_group_parity=False)` 新关键字；CLI `--independence-group-parity`（`store_true`）。
- 新增 `_group_parity_shape(counts, fields)`（键集/`ai_ids`/declared/undeclared 形状）、`_group_counts_shape_valid(counts)`（非负整数，排除 bool）、`_independence_group_parity(normalized)`（纯内容判定，零 IO/零网络/无时钟，独立 fail closed 不依赖上游已校验）。
- bounded `GROUP_PARITY_STATES` 七态 + `GROUP_PARITY_NOTES` / `GROUP_PARITY_HINTS` 全覆盖；`GROUP_PARITY_CLASSES` 复用 `ci/multi_ai_compare_audit.py::INDEPENDENCE_CLASSES`，`AI_ID_RE` 复用 `core.multi_ai_pool` 单一语义源。
- 输出：`group_ai_ids_by_class`（四态排序列表）、`group_ai_ids_union`、`missing_in_groups` / `extra_in_groups`（仅不一致态）、`duplicate_group_ai_ids`、`undeclared_in_group_ai_ids`、`group_ai_ids_aligned`、`group_counts_shape_valid`、`group_parity_note` / `group_parity_hint`。
- 契约不变：不传开关时段 77/78 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注，不新增 `##` / `###` 章节。

## 5. 接线与验证闭环

1. 先写 70 tests 跑出红（12 failures / 52 errors），再实现代码 → 仅剩接线守卫红 → 逐项接线后全绿；复核时又补 2 项「输出字段白名单 / 共享键不变」守卫，共 **72 tests** 全绿，符合「先红后绿」与「一定多复核」。
2. 接线：`AGENTS.md` 规则段、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（117 → 121/121）、`.github/workflows/test-pre-layout.yml` 精确 paths（179 → 180）、`docs/deployment.md` 第十四节唯一权威接口表、`docs/blueprint.md` §45.26、`PROGRESS.md` 顶部第七十九段、双仓自我学习档案。
3. 验收口径：全量 unittest、preflight、CI paths 计数、governance manifest、单元-事实依赖审计、真实 154 条共享池快照只读实测、精确 HEAD check-runs / compare / reviews / behind、合并后 main 复验与云仓资料权威回写。
4. 分支治理：本段自身分支按 `BRANCH_CLEANUP_RECHECK_001` 三条件复核后删除或标记，登记 `docs/audit/2026-12-30-branch-cleanup-audit.md`；并发窗口内容以「保留双方」解决冲突。

## 6. 证据纪律与边界

- **分组归属只对账不裁决**：`group_parity_verified` 不代表独立推演、揭盲完成或收益已核验；恒 `group_counts_are_consensus_evidence=False` / `group_parity_non_gate=True` / `group_parity_is_gate=False`，不覆盖桥接既有 `counts_are_consensus_evidence` / `independence_verified` / `outcome_verified` / `non_gate` 键；154 条 `main_system_output_extraction` 同源记录不得混算为独立共识。
- 状态分层：分组归属对账 / 接线守卫 / 精确 HEAD CI / 合并 / 资料权威回写 / 每日自动执行生效 / 生产验收互不冒充。
- 未改 `core/multi_ai_pool.py` 白名单/schema、未新增 B/C 类字段、未追溯改写 154 条历史记录、未写共享池 JSONL / runtime-data、未改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 写入或身份认证、未发送真实通知。
- 挂起（诚实标注 UNKNOWN）：U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 实际产物、provider accepted ≠ 设备送达的设备端证据，均未到达或需生产授权，不 `run_now`。
