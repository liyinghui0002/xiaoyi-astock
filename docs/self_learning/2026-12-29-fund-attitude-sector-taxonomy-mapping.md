# 自我学习箱｜段 59-G：THS 归一化 + taxonomy 映射 + 同口径个股行业归属（2026-12-29）

规则 ID：`FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001`｜第六十四段｜蓝图 §45.12

## 一、本段困难

1. 用户「可以」是对上一轮"新增 Owner 决策项"的批准，需精确区分**批准专项段**与**批准启用备用源**；若误读为后者，会把 THS 口径直接混进 U19 生产资金事实，违反 §16.4 口径分层铁律。
2. 段 59-F 已证明 THS 归一（`net_amount` → `main_net_cny`）只修键契约。真正的静默失败在 `sector_net_map.get(sector_board)`：THS 板块名与东财个股行业名不同 taxonomy，且本仓**没有** THS 个股行业归属适配器。
3. 不能臆造"THS 行业名 ↔ 东财行业名"对照表：本仓无可验证的两侧真实板块名证据，硬编码一份会让后续断点续传误以为映射已验收。
4. 动 U19 生产语义风险高：已上线 coverage 键集合、双白名单、59-A/59-C/59-D 输出契约、回放 PIT 门禁与 `--probe` 诊断链路都不允许回归。
5. 远端 API 首次回读偶发超时返回空响应，若据此判"仓库不可达"会误判基线。

## 二、解决思路

| # | 困难 | 思路 | 具体办法与留痕 |
|---|---|---|---|
| 1 | "可以"的授权边界 | 把授权显式化、决策卡恒不批准 | 文档写明"批准专项段 ≠ 批准启用备用源"，59-A「不引入备用板块源」约束继续生效；`backup_provider_enabled` / `promotion_approved` 恒 False，`owner_decision_required` 恒 True |
| 2 | 归一修不了 taxonomy | 把两处依赖绑成**成对门禁** | `resolve_paired_sector_context` 从 `core.sector_flow_providers.capability` 读唯一 taxonomy 事实；仅换快照源 → `taxonomy_mismatch` + `blocked=True`；U19 两处东财调用由同一 `sector_pairing` 守卫 |
| 3 | 不臆造对照表 | 映射做成**显式、可验证契约** | `--mapping-file` 只接受显式映射；`validate_mapping` 去重/查冲突/丢坏项；`verify_taxonomy_mapping` 用两侧真实板块名算 coverage、`unmapped_ths_boards`、`unknown_lookup_targets`，仅全覆盖且无冲突无未知目标才 `mapping_verified` |
| 4 | U19 回归风险 | 只加只读守卫，默认路径逐字不变 | 默认 eastmoney/eastmoney 为 `native_aligned`；阻断时用既有 bounded `unknown` 类别标注，不新增 coverage 键、不扩类别集合；26 tests 含 coverage 键集合与双白名单静态守卫 |
| 5 | 口径分层被带偏 | 把铁律写进代码标注与建议文案 | 投影每行保留 `vendor` / `flow_definition` / `pit_eligible=False` / `quality=partial`，`equivalence_to_eastmoney` 恒 False；`normalize_sector_label` 只做文本归一、不做同义改写；建议明写 §16.4 / §1256 与 E-54 三不 |
| 6 | API 偶发空响应 | 先诊断再重试，不改凭据 | 用 `--max-time` + HTTP 状态码诊断，确认 `x-access-token:` 前缀解析正确后重试得 200；凭据未写入任何仓库文件、日志或提交 |

## 三、可复用办法（沉淀）

- **"两处依赖同口径耦合"是资金态度单元的结构性特征**：换源前必须成对更换或提供经验证的显式映射，否则"代码在、证据不在"的空跑会重演 §44 与 FUND_ATTITUDE_004。
- **归一 ≠ 对齐**：键契约归一、taxonomy 对齐、口径等价是三个独立层；分别做 bounded 状态与演练证据，避免一个"通过了"掩盖另外两个"没通过"。
- **演练要用真实语义源**：`contract_demo` 直接调用 `classify_sector_flow_alignment`，实证归一后 `sector_flow_unknown` → 显式映射后 `sector_flow_resonant`，比自写断言更能防语义漂移。
- **Owner 批准专项段时，把"启用"再留一道门**：`verified_not_enabled` 状态与"接线另需 Owner 决策"文案，让断点续传不会把"映射验证通过"读成"已可上线"。
- **验收分层不冒充**：沙箱测试 / 静态映射验证 / 内存演练 / 精确 HEAD CI / 自然 schedule / 生产验收；本工具零网络、无 `--probe`、不产生自然回执。

## 四、验证结果

- 主仓全量 **1095 tests OK**（1069 + 26，`tests/test_sector_flow_taxonomy_mapping.py`）；preflight pass（`missing_files=[]` / `missing_rule_markers=[]`）、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML **162 paths**（精确登记 3 个新文件）。
- 工具实测（零网络）：`mapping_not_defined` / `no_mapping` / coverage 0.0 / `network_calls=0`；当前配对 `native_aligned`（blocked False）、仅换 THS 快照 `taxonomy_mismatch`（blocked True）；SIMULATION_ONLY 演练 `sector_flow_unknown` → `sector_flow_resonant`（投影 1 条），情景状态 `verified_not_enabled`、决策卡仍不批准。
- 主线演进：先按 Owner 授权合并 #324（段 59-F），main `7285f74e` → `9226eee3`；本段从新 main 起分支并建 Draft PR，精确 HEAD CI 回执另附评论。
- 首要检查点仍未满足：runtime-data `638283b`（09:48:20Z）、三上线标记回执 0 条、`xiaoyi-scheduled-run` 自 09:48:06Z 起约 2 小时 58 分无 schedule 事件，按 E-54 处理，未 dispatch/rerun/cancel、未部署。
