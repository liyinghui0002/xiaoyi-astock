# 2026-12-29｜板块资金流备用源替代性评估：困难与解决办法（段 59-F）

规则 ID：`FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001`；对应 `PROGRESS.md` 第六十三段、蓝图 §45.11、核查报告第六节续八、`docs/deployment.md` 第十四节接口入口表。

## 背景

段 57 的 `--probe` 得 `provider_transport` / HTTP 502，东财 push2 板块快照网关长期不可用；G2 阻塞段 61 概念板块与 59-B 的先决条件。用户提出方向性意见：「东财可以被腾讯替代啊，咱们还有很多接口，同花顺大智慧新浪等」。本轮按断点续传回读远端：main `9bb4cd61`、PR #323 仍 Draft/Open/clean、runtime-data 仍 `638283b`、`xiaoyi-scheduled-run` 自 09:48:06Z 起约 2 小时 53 分无 schedule 事件 → 延续 E-54 / `SCHEDULE_EVENT_NOT_OBSERVED`，不 dispatch/rerun/cancel。

## 困难 1：Owner 方向性意见与既有"不引入备用板块源"决策的张力

- **表现**：决策记录第 3 项与段 59-A 明文"不引入备用板块源（真实行情质量未验证）"；若把用户这句话直接理解为"批准接入 THS/腾讯"，就会改动 U19 生产调用、扩张外部请求面并绕过口径分层铁律；若完全不响应，则无视 Owner 明确的技术方向输入。
- **办法**：按"方向性建议"而非"批准"处理——先把**替代性本身**做成可机器判定的只读证据，不改 U19、不启用备用源、不改评分；把"是否批准接线"显式登记为**新增 Owner 决策项**。回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` / `TASK_SYSTEM_PROGRESS_BOARD.md` 取得事实依据：腾讯旧 ff_ 资金端点已退役、东财 Push2 在 Hosted runner 因 IP 限流停用不应反复重试、THS/10jqka 资金流经 AKShare、大智慧官方 MCP 只读适配器在**另一仓**且需 `key`、U13 已有东财优先新浪回退降级范式与 `tests/test_provider_failover.py` 成功案例。
- **收益**：既推进了 Owner 关心的方向，又守住 `EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001` 与 §16.4 口径分层边界。

## 困难 2：「有适配器」不等于「可 drop-in 替换」（真实契约缺口）

- **表现**：核查发现 U19 有**两处同口径耦合的东财依赖**：`eastmoney_sector_fund_flow_snapshot("industry")` 产板块净额行，由 `core.fund_attitude.build_sector_net_map` 按字面契约 `board_name` + `main_net_cny` 读取；`eastmoney_stock_industry_board(sym)` 产个股行业名，用于 `sector_net_map.get(sector_board)`。两者同属东财 taxonomy 与 `f62` 订单规模估算。腾讯只有 `tencent_quotes`（S-01 行情备用源，U14 全市场快照降级链已落地）与 `tencent_minute`，**无板块净额适配器**；新浪有板块名单（`boards`）与个股资金流但无板块当日净额快照；大智慧本仓未接入。
- **办法**：建 5 源 × 5 能力的**静态能力事实矩阵**，把"适配器存在"与"能力可用/口径等价"明确分开：`available` 只表示适配器存在，不代表实时可用或生产验收；每条事实保留 `entry` / `flow_definition` / `taxonomy` / `pit_eligible` / `quality` 标注，另附 `detail` 说明端点退役、授权依赖等限制。
- **收益**：一眼可见"腾讯能替代行情报价层、不能替代板块资金流"，"同花顺是唯一有板块净额快照的备用源"。

## 困难 3：THS 归一只能修「键契约」，修不了「taxonomy」

- **表现**：`ths_sector_fund_flow_snapshot` 输出 `net_amount`（AKShare 亿元已由适配器换算为 CNY）与 THS 行业名；直接喂 `build_sector_net_map` 因缺 `main_net_cny` 得空 map（被 U19 记为 `empty_net_map`）。即便把键归一成功，THS 板块名与东财 `industry_board` 属不同 taxonomy，`sector_net_map.get(sector_board)` 仍会**静默全 miss**，呼应全部降级 `sector_flow_unknown`——表面"换源成功"、实际重演 §44「代码在、证据不在」的空跑。
- **办法**：① `normalize_ths_snapshot_rows` 仅做投影（`net_amount` → `main_net_cny`），保留 `provider_taxonomy` / `flow_definition` / `pit_eligible=False` / `quality=partial`，标 `normalized_for=assessment_only`；不二次换算单位、不改输入、坏行/重复行丢弃不补零。② `contract_demo` **直接调用真实** `build_sector_net_map`（不重实现映射器）做 SIMULATION_ONLY 内存演练，实证原生 THS 行 **0 条** → 归一后 **1 条**，并在文案中明写"归一仅修键契约、不修 taxonomy"。
- **验证**：25 tests 中契约字面守卫直接读 `core/fund_attitude.py` 源码，确认 `row.get("board_name")` 与 `row.get("main_net_cny")` 仍在 `build_sector_net_map` 函数体内，防止语义源漂移。

## 困难 4：不让评估工具变成"擅自批准备用源"

- **表现**：若 `assessment.status` 出现 approve/eligible 类字样或决策卡允许 `backup_provider_enabled=True`，容易被后续断点续传误读为已授权接线。
- **办法**：bounded `SUBSTITUTION_REASONS` 与 `ASSESSMENT_STATUSES`（`no_drop_in_replacement` / `eligible_with_mapping` / `unknown`）；taxonomy 对齐只在原生一致或 `mapping_verified=True`（须 Owner 批准的显式映射，本段**不实现、不臆造**）时成立；`--assume-mapping-verified` 只是纯内存情景假设且恒标 `simulation_only=True`。决策卡恒 `owner_decision_required=True` / `backup_provider_enabled=False` / `taxonomy_mapping_defined=False` / `promotion_approved=False` / `score_formula_unchanged=True` / `flow_definition_layer_unchanged=True` / `non_gate=True`。建议文案写明口径分层铁律（§16.4 / 蓝图 §1256）与 E-54 三不；**零网络请求、无 `--probe`**、默认 stdout 不写盘、显式 `--output` 才写。
- **实测**：默认五源原因码 `incumbent` / `no_endpoint` / `taxonomy_mismatch` / `no_endpoint` / `requires_authorization`，`no_drop_in_replacement`；情景假设下得 `eligible_with_mapping` 但决策卡仍不批准。

## 困难 5：API 回读的凭据格式坑与测试断言精度

- **表现**：① 从 `.git/config` 取出的凭据为 `x-access-token:<PAT>` 形式，整串作 `Authorization: Bearer` 得 `401 Bad credentials`，导致 main / PR / runtime-data / schedule 回读全为 `None`；② 静态守卫 `assertNotIn("--probe", source)` 被工具 docstring 中"G2 `--probe` returned..."误命中。
- **办法**：① 按冒号后 PAT 解析（未改动、未打印任何凭据），重新回读得到 `9bb4cd61` / #323 / `638283b` / 09:48:06Z 等真实基线；② 断言改为精确匹配 `'parser.add_argument("--probe"'`，正向断言层级声明存在。这与段 56 "PAT 拼接一位字符"、段 58 "子串误命中"属同型坑，统一按"精确结构断言 + 凭据格式先确认"处理。
- **收益**：25 tests 全过；全量 **1069 tests OK**（1044 + 25），preflight pass、`--drift-only` 31 units 零漂移、manifest 0/1、YAML 159 paths。

## 结论与下轮检查点

备用源方向已转为可复现证据：**当前无 drop-in 替代源**，同花顺是唯一具备板块当日净额快照的候选，但需同时解决 `net_amount` 键契约归一、THS↔东财 taxonomy 映射（或成对更换个股行业归属）、akshare 可选依赖与 `pit_eligible=False` / `quality=partial` 标注。是否批准"THS 归一化 + taxonomy 映射 + 同口径个股行业归属"专项段属 **Owner 决策项**，涉及 U19 生产数据语义与口径分层，未批准前不改 U19 生产调用。

首要检查点仍是 **005 / 诊断字段 / `minute_live_requests` 上线后的自然 schedule 回执**：运行一次 `ci/fund_attitude_promotion_evidence.py` 得含 `marker_absence` 形态归因的完整证据包；仅 `consistency.decision_ready=True` 且 `evidence_caveats` 为空才把 59-B（含分值表设计）提交 Owner 决策。层级：沙箱测试 / 静态能力评估 / 内存契约演练（SIMULATION_ONLY）/ 精确 HEAD CI / 自然 schedule / 生产验收互不冒充；本工具不产生自然回执、不接通备用源。段 60/61/62 不重编号，#305 转正前不占用 §46。
