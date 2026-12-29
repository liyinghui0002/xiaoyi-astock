# 自我学习箱｜段 59-A 呼应升格就绪度只读观测：困难、解决思路与办法（2026-12-29）

规则：`FUND_ATTITUDE_PROMOTION_READINESS_001`；基线 main `e727345`（#318 已合并）；候选分支 `feat/fund-attitude-promotion-readiness-20261229`。

## 一、连续顺延让主线长期空挂（决策方式问题）

- **困难**：段 57（G2 诊断）、段 58（回放 PIT）都是按"先决条件优先 + 可确定性验证"插入的独立段，每次都把原分段表整体顺延。到本轮时，段 59（呼应升格加减分）已被顺延两次，规则 ID 与段号跟着走，主线一直没有开工迹象；再插一段并第三次顺延，虽然合规，但等价于用流程动作回避核心待办。
- **解决思路**：把"段"与"待办"解耦——段号是进度记录单位，不必与规则 ID 一一绑定整段移动；可以**把一个待办拆成前置可验证部分与决策部分**，前置部分独立成段（新规则 ID），决策部分保留原规则 ID 与段号位置。
- **办法**：段 59 拆为 **59-A（本段，只读就绪度观测，新规则 ID）** 与 **59-B（`FUND_ATTITUDE_006` 呼应升格加减分，原位挂起）**；段 60/61/62 与既有规则 ID 一律不动，不重编号、不复用。报告第四节加"段 59 拆分（不再整体顺延）"说明，决策记录第 8 项落痕。

## 二、"上线后回执"怎么判定才不依赖外部时钟

- **困难**：59-B 的门槛是"先看 005 / 诊断字段 / `minute_live_requests` 上线后的自然 schedule 回执"。直觉做法是用回执时间戳与各 PR 的 merged_at 比较，但这需要 GitHub API、依赖当前时钟与合入时间记录，沙箱测试无法确定性复现；且 `runtime-data` 回执的 `started_at` 格式与 commit 时间并非同一语义，容易造出"看起来是新回执"的假阳性。
- **解决思路**：**用代码版本自带的字段做标记**——只有合入后的 U13/U19 才可能写出 `fund_flow_priority_targets`（005/#314）、`sector_flow_failure_category`（诊断/#316）、`minute_live_requests`（PIT/#318）三个 coverage 标量键。最新回执是否同时带这三个键，天然就回答了"是不是上线后产物"，不需要任何外部输入，历史回执也无需回溯改写。
- **办法**：`POST_MERGE_MARKERS` 字面登记三键与所属单元/段，`marker_checks()` 对最新 U19/U13 回执逐键给出 `observed`/`value`/`segment`，`missing_fields` 驱动 `blocked_pre_merge_receipts`。配套静态守卫测试：三键必须同时出现在 `ci/governance_summary.py` 的 `SAFE_COVERAGE_FIELDS` 与 `ci/snapshot.py` 的 `_safe_ci_coverage`（否则公开回执会被 sanitizer 静默丢弃，U29 阶段5第2项同型坑），并由两个 sanitizer 的行为测试确认保留。

## 三、口径重复导致误判"就绪"（实现中实际踩到并修正）

- **困难**：初版 `readiness_status()` 直接读 `u19.get("sector_flow_failure_category")`，但复用的 `fund_attitude_coverage_audit.summarize_u19()` **并不返回这个键**（它只聚合五态、比率与两个 003 板块键）。于是 `category` 恒为 `None`，条件 `category in (None, "none")` 恒真——即使快照真实失败（`provider_transport`）也可能被误判为 `eligible_for_owner_review`，把未达标状态提交给 Owner。
- **解决思路**：覆盖语义只在 `sector_checks()` 一处计算（含 `snapshot_available_ok` / `alignment_annotation_ok` / `no_snapshot_failure_ok` / `all_ok`），状态机只消费 `sector["all_ok"]`，消除两处独立判断。
- **办法**：`readiness_status(u19, markers, sector)` 接收已算好的板块检查结果；新增测试 `test_snapshot_failure_category_blocks_even_with_annotation`（`available=True`、`annotated=3`、`category=snapshot_pagination` 仍须阻塞）与 `test_boolean_annotated_is_not_evidence`（`True` 不算计数），把这类口径漂移钉死。教训：**复用别人的摘要函数时，先确认它返回哪些键，不要凭字段名想当然**。

## 四、只读观测不能被误读为"批准"或"生产门禁"

- **困难**：工具名带 readiness、状态是"条件达成"，很容易被后续流程当成自动放行；仓库里 `ci/schedule_coverage_audit.py` 的文档头特意声明"central regulation, not a gate"，说明本仓对"门禁"一词敏感。
- **解决思路**：把"不可批准"做成**结构不变量**而不是文档措辞。
- **办法**：bounded 状态集最高只到 `eligible_for_owner_review`，不含任何 `approved`/`promote` 字样；输出恒带 `owner_decision_required=True`、`promotion_approved=False`、`non_gate=True`、`layer=static_read_only_observation`；测试断言 `STATUSES` 精确等于固定集合且每个状态名不含 approve/promote 子串；建议文案在达成态明确写"可提交 Owner 审阅……本工具不批准、不启用、不改任何评分逻辑"。

## 五、并发席位活动容易被误当作调度恢复

- **困难**：核查时看到 11:42–11:45Z 密集的 `U28 pre-layout research tests` / `Pull request branch freshness` 运行（含一次 failure），第一眼容易以为调度链路恢复或本线 PR 出问题。
- **解决思路**：把 Actions runs 按 `head_branch` 与 `event` 同时归因，不只看时间密度。
- **办法**：逐条核对后确认这些全是 `pull_request` 事件且 `head_branch=feat/u30-cross-board-p0-prototype-20261229-r2`（另一席位 #317 的 U30 分支），与本线无关；`xiaoyi-scheduled-run`（workflow 462675744）最后一次 schedule 仍是 09:48:06Z，`xiaoyi-market-calendar-watch`（468251438）最后 10:18:59Z，近 2 小时**无任何 schedule 事件**。据此把"无新回执"判为 E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 同类调度通道风险，**非代码故障**；工具建议与测试都显式写入"不 dispatch、不 rerun、不 cancel"，不用人工触发掩盖调度事件延迟/丢失。

## 六、分层纪律（本段没有冒充任何层级）

沙箱测试（19 tests）／真实 runtime-data 历史回执**静态只读观测**（`receipts_scanned=11`、`blocked_pre_merge_receipts`、三标记全缺、`all_insufficient`）／精确 HEAD CI／自然 schedule／真实行情质量／生产验收，逐层分开标注。本工具**不产生**自然回执，也不改变 U19/U13 的任何行为；它的价值是把"要不要升格"从主观印象变成可复现的只读判定。

## 七、边界

未改任何单元代码、评分/阈值/推荐逻辑、五态资金态度与加减分、板块呼应是否加减分（仍只标注）、`fund_flow_daily` 事实语义、U13 采集轮转、U19 回放 PIT 门禁与血缘、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未新增 coverage 键（故无需双白名单登记）、未引入备用板块源、未 dispatch/rerun/cancel、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交。
