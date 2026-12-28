# 2026-12-29｜GPT《小艺选股系统框架缺口与优化方案》逐条核查

- 核查基准：main `d48faad`（PR #285 合并后）；runtime-data `data/logs` 5 份回执、`data/shared_pool/facts`、`data/shared_pool/outputs`（21 个单元 latest）、`data/units/u26_learning/cases.jsonl`。
- 方法：只读核查（读代码 + 读生产回执 + 跑只读审计脚本），不改单元/阈值/调度/Secret/通知。

## 结论表

| # | GPT 提出的缺口 | 核查结论 | 关键证据 |
|---|---|---|---|
| 1 | U13 资金数据覆盖不足 | **属实**（已有 partial 标注，非静默） | `fund_flow_daily/2026-12-28` quality: status=partial；symbols_in_selected_universe=25、with_history=10、uncovered=15、records=1082（全市场 5584）；next_symbol_cursor=10（分页未跑完）；limitation：新浪回退缺成交额时成交额占比保持 UNKNOWN；flow_definition=provider_specific_main_order_net_estimate（估算） |
| 2 | U14 行情时间质量不可核验 | **属实** | `market_all/2026-12-29` quality: status=partial、unique_symbols=5584、pages_ok=56；source_timestamp=missing；date_basis=collection_date_unverified；date_verification.status=unverified，reason=sample_date_mismatch（expected 2026-12-29，observed 2026-12-28，因 01:41 盘前跑） |
| 3 | 自动调度稳定性 | **属实（P0 级）** | `schedule_coverage_audit --logs-dir`：12-28 ok=daily/intraday/prelayout，**missing=premarket/auction/close/afterhours**；GitHub `scheduled-run` 实际 created_at 17:40Z/17:06Z（cron 为 01:35Z 等）→ 延迟数小时；watchdog 回执 12-29 01:06 CST status=skipped；afterhours 于 12-29 01:40 CST 才跑且记入 12-29 账（idempotency key=afterhours|2026-12-29|normal）→ 12-28 afterhours 永久 missing、12-29 afterhours 提前记账 |
| 4 | U26 学习样本不足 | **属实** | `u26_learning` 12-29：library_total=15、new_cases=15、matured_cases=0、horizon_complete_cases 3/5/10/20/60 全 0、insufficient_cases=14、learning_candidates=0 |
| 5 | U28/U29 研究能力不足 | **部分属实**（U28 不属实、U29 属实） | U28：recommend 8 / candidate 19 / watch 32（有产出）；U29：watch 0 / pending 12 / coverage={}（覆盖为空、无 watch 结论） |
| 6 | 多 AI 协作质量 | **部分属实**（现象属实，一处代码 bug 已修复） | 共享池仅 1 个 AI（xiaoyi1，11 条）；`multi_ai_compare_audit`：agreements=11、ai_only=0、xiaoyi_only=92（同源复述，多样性不足）；跨单元输出重叠 13/51 标的（存在共识）；`unit_consensus_audit` 字段 bug（只认 unit_id）已于 PR #284 修复（groups 0→15），12-28 共识组仍 0（u29×12 pending + u28×3 watch 无重叠） |
| 7 | 选股结果偏差 | **部分属实（暂不可量化）** | U26 matured=0、horizon_complete 全 0 → 无成熟结果可评估；结构偏差迹象：u09 全 recommend（10）无 candidate、u04/u05/u11/u18/u19/u20 产出 0（6/13 单元空转）、u03/u06 风险文本同为"老龙头复活失败率高"（风格集中） |
| 8 | 缺少稳定性专项检查 | **不属实（已存在）**，但"无告警/自动修复"属实 | 已有：schedule_coverage_audit、schedule_gap_now（PR #283）、external_watchdog_health、branch_parity_audit、unit_fact_dependency_audit、unit_health_dashboard、notification_outbox_audit、multi_ai_compare_audit、pr-branch-freshness、error-fingerprint-map、receipt-lineage-validation、branch-quarantine；但全部只读不阻断、不告警；另有失败噪音：temporary-intraday-live-observation 50 runs 多次 failure（12-28 10 次）、U28 pre-layout research tests 12-28 失败 12 次 |
| 9 | 整改优先级 | **可调**（GPT 排序需重排） | 建议 P0=调度延迟+跨日归属错位（导致整组缺失与提前记账，影响所有下游）；P1=U14 时间可核验、U13 覆盖分页推进、告警化（只读→提示）；P2=U29 coverage、空转单元、多 AI 多样性；P3=U26 样本成熟（需时间，不可靠改代码加速，可回补历史/扩样本） |

## 复核说明

- "已修复"项：`unit_consensus_audit` 字段兼容（PR #284）、U29 coverage 两层白名单（PR #279）、多AI共享池持久化（PR #282）、调度应跑未跑观察（PR #283）、小艺1 推荐生成（PR #284/#285）。
- 本轮未做：不改 cron/阈值/Secret/通知，不触发任何生产运行；调度补跑仍需 Owner 决策。

## 补充核查（用户点名 8 项，第二轮）

| # | GPT 说法 | 核查结论 | 证据 |
|---|---|---|---|
| 1 | U13 资金覆盖只有 25 只 | **属实（需精确表述）** | `fund_flow_daily/2026-12-28`：symbols_in_selected_universe=25、symbols_with_history=10、uncovered=15、records=1082（历史累计）、symbols_requested=5、next_symbol_cursor=10（分页每轮 5 只未跑完）——是"选定宇宙 25 只 + 分页未跑完"，不是"全市场只采 25 只" |
| 2 | U14 data_date=null | **属实（回执层）** | 5 份回执的 `u14.coverage.market_all.data_date` 均为 `null`（即使 date_verification=verified 的 intraday/daily 也是 null）；fact 层 `market_all/2026-12-29` 的 data_date=采集日 2026-12-29，但 date_basis=collection_date_unverified、date_verification=unverified(sample_date_mismatch) |
| 3 | afterhours 回执 01:40 跨时段 | **属实** | 回执 `ci_afterhours_20261229_014044`：group=afterhours、started_at=2026-12-29 01:40:44（CST）、phase=premarket、idempotency key=afterhours\|2026-12-29\|normal → 时段标为盘前、且记入 12-29 账（跨时段+跨日） |
| 4 | runtime-data 仅 5 份回执 | **属实** | `runtime-data:data/logs` 仅 5 个 `ci_*.json`（12-28：intraday/daily/prelayout；12-29：watchdog/afterhours） |
| 5 | PROGRESS.md 停在 12-28 | **不属实（已更新）** | 当前 main 的 PROGRESS.md 顶部为 2026-12-29 第36–40段，进度一览表已含 12-29 核查结论表；GPT 读到的是旧快照 |
| 6 | 开放 PR 17 个 | **属实** | 本轮前 `pulls?state=open` = 17（多为 12-21~12-26 的 Draft/研究类），加本轮后 18+ |
| 7 | 仓库描述 27 vs 注册表 29 | **属实（描述过时）** | repo description = "…27独立小单元…"；`registry.UNITS`=29（含 u08_position_t 私有、u16_prewarm）；`ci/schedule_registry.GROUPS["all"]`=28（不含 u08）→ 描述应改为 29（28 公共 + 1 私有），属仓库元数据，待 Owner 更新 |
| 8 | PR #285 plan_from_outputs 新鲜度 + risks/reason 语义 | **属实，本轮已修复** | 原实现：未校验 data_date 新鲜度；`reason` 取 `risks or reason`（风险当理由）。修复：`fresh_days`（默认 3，未来/超龄跳过）+ `extra.risk_note` 存 risks、`extra.reason` 只取 item.reason；测试 9 个，全量 824 tests OK |

## 第三轮复核（2026-12-29 07:24，对照当前 main `4cbc41f7`）

| # | GPT 说法 | 复核结论 | 当前 main / 生产证据 | 状态 |
|---|---|---|---|---|
| 1 | U13 资金覆盖只有 25 只 | **属实** | `fund_flow_daily/2026-12-28`：symbols_in_selected_universe=25、with_history=10、uncovered=15、records=1082、next_symbol_cursor=10 | 未修复（P1） |
| 2 | U14 data_date=null、date_basis=collection_date_unverified | **属实** | 5 份回执 `u14.coverage.market_all.data_date` 均 null；`market_all/2026-12-29` fact 层 data_basis=collection_date_unverified、date_verification=unverified | 未修复（P1） |
| 3 | afterhours 回执 01:40 跨时段错位 | **属实** | `ci_afterhours_20261229_014044`：group=afterhours、phase=premarket、started_at=2026-12-29 01:40:44、key=afterhours\|2026-12-29\|normal | 未修复（P0，待 Owner 决策 cron/归属） |
| 4 | runtime-data 仅存 5 份回执 | **属实** | `runtime-data:data/logs` = 5 个 ci_*.json（12-28 三份 + 12-29 两份） | 与调度延迟同源 |
| 5 | PROGRESS.md 停在 12-28，PR #283/#284/#285 未登记 | **不属实（已更新）** | 当前 main 首行为 2026-12-29 第41段；全文 #283 出现 3 次、#284 5 次、#285 6 次；进度一览表含 12-29 核查表 | 已更新 |
| 6 | 开放 PR 17 个 | **属实** | `pulls?state=open` = 17（多为 12-21~12-26 Draft） | 存量未清 |
| 7 | 仓库描述 27 vs 注册表 29 | **属实（描述过时）** | repo description "27独立小单元"；`registry.UNITS`=29；`GROUPS["all"]`=28（不含私有 u08） | 待 Owner 改描述 |
| 8 | PR #285 plan_from_outputs 新鲜度 + risks/reason 语义 | **属实，已修复** | main `ci/multi_ai_xiaoyi1_emit.py` 已含 `_is_fresh` / `fresh_days=3` / `extra.risk_note` 与 `extra.reason` 分离（PR #287） | 已修复 |

### 与上一轮差异

- 第 5 项由"不属实"维持（PROGRESS 已更新到 12-29，且 #283/#284/#285 均已登记）；第 8 项由"属实待修"转为"已修复"；其余 6 项维持属实/存量。
- 本轮无新增代码改动（仅复核记录），不改 cron/阈值/Secret/通知。
