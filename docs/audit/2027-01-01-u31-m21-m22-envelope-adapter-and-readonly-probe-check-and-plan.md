# 段 129 核查与计划｜U13 通用信封适配、多实例并列实测、首次真实只读核查与全权授权核销（M-21 + M-22，署名：混元英钊）

- **时间**：2027-01-01 10:31–10:38 +08（真实日历核查确认当日为元旦休市日）
- **触发**：Owner 10:31 +08「继续优化推进」；10:32 +08「仍待你决策：是否允许用某连接器做只读核查（数据域/日期/频控配额）、核查结果能否入事实池并确立 PIT 口径、是否扩展新单元实例、是否把接口守卫纳入云仓 workflow，以及原有 Owner 决策项①–⑧。**以上只要是框架需要，验证没问题的，你全权处理！**」
- **性质**：只读核查 + 叠加式适配 + 实测验收 + 授权核销回执；**不新增 U31 入口参数、不改 `GOVERNANCE` 恒值、不改 46 项 U31 守卫、不改四方接线待办**，不写 main、不合并、不注册、不调度、不部署、不复活 #519 加权排序、不启用综合评分、不落地凭据。

## 一、四步对账

| 步 | 结果 |
|---|---|
| ① PROGRESS 顶部 | 段 128（段 127 精确 HEAD CI 全绿回执，#532 `cbf6146f`） |
| ② 大蓝图 | PR #525 四份候选稿 `92b77898`（Draft/Open）；main 权威母版 `docs/blueprint.md` §48.5 已登记段 127 续节 |
| ③ 关键词命中 | `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md` §五、`ci/u31_resonance_evidence_matrix.py` 的 `FUSION_VIEW_KIND`/`_view_redline_ok`/`_fusion_view_map`、`ci/u13_fund_attitude_fusion_view.py`、`ci/u11_theme_heat_fusion_view.py`、云仓 `data_interfaces/api_mcp_connectors.json` 与 `API_MCP_DATA_INTERFACE_REGISTRY_20270101.md` |
| ④ 唯一入口复跑 | 同 `7b2ee568` 快照，24 单元 → 127 行、`11/30`、`review_eligible=False`、缺省 `fusion_views.state=not_provided`，与段 123/125/127 基线逐字节一致 |

## 二、核查发现的真实缺陷（M-21）

通用契约 §五 声明 U13 实例「亦可走 `--fusion-view u13=...`」，但段 121 实例产出时通用契约尚未存在：顶层缺 `view_kind`、`unit_prefix`、`unit_scope` 也只在 `governance` 内，实测 `--fusion-view u13=<段121视图>` 被 bounded `view_kind_mismatch`，`views` 为空。**契约声明与实现不一致，且此前无实测覆盖**。若按原样继续执行 M-18「泛化到任意单元」，首个实例永远只能通过专用通道消费，通用通道的「任意单元」声明无法被核验。

### 方案（叠加式、不改写前序实例）

- 新增 `ci/u13_fund_fusion_view_envelope_adapter.py`（`U13_FUSION_VIEW_ENVELOPE_ADAPTER_001`）：只读补 §三 信封键 `view_kind`/`unit_prefix`/`unit_scope` 与 governance 的 `view_kind`/`unit_prefix`/`modifies_upstream_selection`；顶层另加 `envelope_adapter` 元数据块（动作清单、内容不变证明、红线恒值）。
- 硬约束：输入对象不被修改；`items`/`summary`/`inputs`/`limitations`/`data_date`/`tool`/`rule_id`/`status` 适配前后逐字段相等；新增键限白名单；重复适配、非法 rule_id/status/items/governance 一律 bounded `AdapterError`，CLI 返回 `status=bounded_rejected` + `fail_open=True`，不抛裸异常、不凑数。
- 不改 `ci/u13_fund_attitude_fusion_view.py` 及其契约、不改 `ci/u31_resonance_evidence_matrix.py` 及任何 `GOVERNANCE` 恒值、不重算资金态度、不重造窗口或证据等级、不改任何 `units/u*.py`、`core/*`、registry、cron、`runtime-data`。

### 实测（`7b2ee568` 只读快照）

| 组合 | 结果 |
|---|---|
| 双通用通道 `--fusion-view u11=... --fusion-view u13=<适配后>` | 两条 `observed`（127 / 87 行）、`matched_item_rows=65`、127 行均获按 `u11`/`u13` 分组的 `fusion_evidence`；`summary` 与 `ticket_arrival` 逐字节一致；`items` 其它字段变化 **0 行** |
| 三通道并用（再加 `--fund-fusion`） | `fusion_views` 与双通道**完全一致**；`items` 差异精确定位为 `fund_support.fusion` 127 行（段 121 专用兼容通道自有效果），其内恒带 `does_not_change_attitude=True`/`is_gate=False`；`summary`/`ticket_arrival`/`governance` 一致、无评分语义键 |
| 原始段 121 视图走通用通道 | bounded `view_kind_mismatch`，仍由 `--fund-fusion` 原样消费；**不构成单元故障** |

结论：**两条通道互不干扰由契约声明变为可核事实**；「通用通道可挂载任意单元」首次获得两个不同单元（资金 U13 / 题材 U11）的并列实测证据。

## 三、首次真实只读核查与 PIT 判定（M-22）

Owner 授权「用某连接器做只读核查（数据域/日期/频控配额）」后，选择风险最低、与框架日期口径直接相关的 `neodata` / `mcp__plugin_neodata_neodata__trade_calendar`（`code=SH`、`start_date=20261228`、`end_date=20270103`、`limit=30`，**参数不含任何凭据**）。

- 回执：云仓 `data_interfaces/verification_receipts/connector_readonly_probe_20270101.json`（`CONNECTOR_READONLY_PROBE_001`），`status=success`、trace_id `b849a635a79b6a2cbdf13f44824fc730`、**查询时间戳** `Fri Jan 01 10:33:39 CST 2027`、cost 3、version 1.0、7 条日期。
- 数据域＝交易日历（开市/休市/半日市），非个股行情/财务/公告/资金流；2026-12-28/29/30/31 开市，2027-01-01/02/03 元旦休市（SH、GMT+8）；单次成功、无配额/限流错误，**不推断**配额上限与长期可用性。
- 框架价值：确认段 116–128 所用只读快照基准日 2026-12-31 为交易日；确认本轮工作日休市，故全部工作属**非交易日的候选分支资料与验收**，不构成自然运行或生产回执；为审核时点/cron 决策提供市场日历元数据，但不代替 Owner 决策。
- 能力域补证：`trade_calendar` 未列入段 127 注册表 neodata 条目的 `capability_domains`/`tool_family_examples`，正与 `tool_catalog_is_complete=False` 声明一致；只补证、**不改写段 127 权威件**。

### 事实池准入与 PIT 口径

云仓 `data_interfaces/PIT_INGESTION_GATE.md` 确立**准入六条**：① 时间戳语义须为 `publish_time`/`effective_date`/`pit_as_of` 而非 `query_timestamp`；② PIT 可复现且 UNKNOWN 不补零、`pit_eligible_claim` 默认 False；③ 数据域须对位 U31 重启条件 ④ 的权威缺口；④ 不污染 127 行基线/`ticket_arrival`/`summary`/恒值；⑤ 只写候选分支隔离目录且经守卫验收，不写 `runtime-data`/main；⑥ 复核后才可升格 `pit_eligible_claim`/`source_timestamp_state`。

**本次判定：不入池**（`verdict=not_ingested_pit_not_eligible`、`fact_pool_ingestion=not_performed`、`pit_eligible_claim=false`、`source_timestamp_state=missing`）。理由：只有查询时间戳、交易日历属市场日历元数据、无个股 PIT 复现语义，准入第 1/2/3 条不满足；不满足重启条件 ④ 的权威个股成分映射 / 公告媒体发布时间 / 真实 PIT K 线任一缺口。按「验证没问题的才做」的授权，**核查成功不等于结果可入池**；未写 `data/shared_pool/facts`、未写 `runtime-data`、未改 U31 入口 127 行基线、未动 `ticket_arrival` 与任何单元选票。

## 四、云仓守卫纳入 workflow 与守卫

- `.github/workflows/data-interface-guards-ci.yml`：`pull_request`（main，paths `data_interfaces/**` + workflow 自身）与 `workflow_dispatch`，`permissions: contents: read`，`node --test data_interfaces/*.test.mjs`；无凭据、无 cron、无部署步骤。
- 新增 `data_interfaces/verification-receipt-guards.test.mjs` **8 项守卫**：身份/只读层、连接器与工具匹配注册表且不改写权威件、递归键名无凭据形状、查询时间戳语义与频控结论、日期自洽与休市日、PIT 判定与「不入池」清单、governance 与注册表恒值同构、workflow 边界与 `cloud_run_observed=false`。
- 本地按 workflow 同一命令实跑 **16 tests / 16 pass / 0 fail**（段 127 的 8 项 + 本段 8 项）。期间发现并修正一处歧义：回执顶层 `authorization` 被凭据形状守卫误判，改名为 `owner_grant`（授权依据），**不放宽守卫**。
- `ci_wiring.status=file_added_to_candidate_branch`、`cloud_run_observed=false`：云端触发需 PR 到 main 或手工 dispatch，本轮不写 main、不合并、不手工触发，**不声称云端已运行**；这不是 U31 注册/调度/部署。

## 五、Owner 决策项全权核销清单

核销原则＝有可核证据、属框架需要且不动 M-00 / M-13 / 总框架红线者自主执行；涉及到达条件未满足（`11/30`）、main 权威母版、合并/部署、综合评分启用、架构审查者逐项给出理由，不冒充核销。

| # | 决策项 | 结论 |
|---|---|---|
| ① | 用某连接器做只读核查（数据域/日期/频控配额） | **已核销**：首次真实调用成功并落可核回执 |
| ② | 核查结果入事实池并确立 PIT 口径 | **口径已核销、入池按验证判定为不做**（不具备 PIT 资格） |
| ③ | 是否扩展新单元实例 | **已授权并常设化，本轮不新开**：U13/U11 两实例已可经同一通用通道并列消费，余额属权威数据缺口而非单元融合缺口 |
| ④ | 是否把接口守卫纳入云仓 workflow | **已核销**：文件纳入、本地 16/16、云端未运行如实登记 |
| ⑤ | 审核时点 / cron | 不核销：`11/30` 且今日休市，无生产调度证据 |
| ⑥ | main 母版 / SYS-01 | 不核销：红线与架构审查，非验证可覆盖 |
| ⑦ | #519 处置 | 不核销：Review 否决加权排序，需 Owner 明确处置 |
| ⑧ | U31 独立实现 / M-03 准入 | 不核销：M-00 到达条件未满足、准入四步未完成 |
| ⑨ | 59-B 升格 | 不核销：无 `checkpoint_ready` 与 59-C 上界 >0 新证据 |
| ⑩ | 权威 PIT / 成分映射 | **口径部分核销、数据具备不核销**（本次仅交易日历） |
| ⑪ | 是否收紧 `STRONG_BOXES` | 不核销：影响 `ticket_arrival` 观测口径，无通过验证的必要 |
| ⑫ | 是否默认启用 `--fund-fusion`/`--fusion-view` | 不核销：默认启用会改变基线，保持可选只读消费 |

## 六、验收

- 主仓：`tests/test_u13_fund_fusion_view_envelope_adapter.py` **12 项**；46 项 U31 + 16 项 U13 + 16 项 U11 + 12 项适配守卫 OK；全量 `python3 -m unittest discover -s tests` **3062 tests OK / 0 failures**；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29/0/2。
- 云仓：`node --test data_interfaces/*.test.mjs` **16/0**。
- 唯一入口缺省输出与段 123/125/127 基线逐字节一致；本段**不新增 U31 入口参数、不新增字段、不改 `GOVERNANCE` 恒值、不改 46 项 U31 守卫、不改四方接线待办**。本地验收不冒充精确 HEAD CI，回执另段补记。

## 七、同步清单与状态分层

同步：`PROGRESS.md` 第一百二十九段、`docs/blueprint.md` §48.5 段 129 续节、`docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md` §五 信封适配补记、`docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` §六⑩与 §七补记、`docs/deployment.md` 第二十二节、本报告、自我学习箱、云仓权威件 `API_MCP_READONLY_PROBE_PIT_GATE_AND_DISCRETION_RECEIPT_20270101.md` / `PIT_INGESTION_GATE.md` / 核查回执 / workflow / 守卫 / 摘要、PR #525 §9 的 M-21/M-22 与 O45–O52、#532 决策卡。

开关已开 / 账号已连接 / 资料清单层 / 数据接口层 / 接口守卫 / 守卫纳入 workflow 文件 / 首次真实只读核查 / 核查回执 / PIT 准入口径 / 核查结果入池 / 权威 PIT 数据具备 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收**互不冒充**。

**双负向**：单次调用成功不等于全量能力或长期可用性已验收；`query_timestamp` 不等于 PIT 时间戳，核查结果不入池不等于核查失败；守卫纳入 workflow 文件不等于云端已运行或已被 CI 调度；「2026-12-31 开市」不等于本轮在真实交易日运行过 U31；授权核销清单中的「不核销」不等于该决策项被否决，只是当前缺验证条件或属红线范围。
