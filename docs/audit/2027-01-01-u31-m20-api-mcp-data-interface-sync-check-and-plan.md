# 核查与计划｜连接器开关核验与云仓数据接口层同步（段 127，M-20，署名：混元英钊）

> 触发：Owner 2027-01-01 10:17 +08「继续优化推进」「继续同步到云仓数据接口！（刚刚做的连接器之前没点开启开关是不是没同步？）」。
> 性质：**只读核查 + 云仓接口层资料同步 + 边界固化**，主仓纯文档段；不新增代码/接口/守卫、不改红线与口径、不接线/注册/调度/部署。

## 一、核查问题与判定

| 核查项 | 结论 | 证据 |
|---|---|---|
| 连接器启用开关是否未点开 | **否，10/10 已开启** | `mcp__sandbox_proxy__list_installed_plugins`：10 组 `enabled=true`；本地插件配置无 `enabled=false` / `disabled=true` 项 |
| 账号是否已连接 | **是，10/10 `status=connected`** | 同上；`installed_plugins.json` 中 10 个 connector 插件齐全，`installedAt` 09:45–10:07 +08 |
| 段 125 是否已同步 | **已同步资料清单层** | 云仓 `API_MCP_CONNECTOR_SYNC_20270101.md` + 摘要；主仓段 125/126 与 #525 M-19 |
| 是否缺「云仓数据接口」层 | **是，缺机器可读接口登记层** | 云仓既有接口层盘点：仅 `gpt-task-agent.yaml`（REST 规范）、`MCP_COMPATIBILITY.md`（设计决策）、`shared_pool/README.md`（推荐池）、`governance/task-index-sources.json`（任务源），无连接器接口注册表 |
| 是否需改动 U31 | 否 | 唯一入口复跑同 `7b2ee568` 快照与段 123/125 基线逐字节一致；接口层不是 U31 输入、门禁或评分来源 |

**结论**：「没点开启开关」不成立（`disabled_or_unconnected=0`）；Owner 的感觉对在**第④层**——上一轮只有人读清单，没有机器可读的接口登记条目。按 M-18 通用契约「同步优化升级式升级」六步纪律补齐，不改写段 125 任何结论。

## 二、接口层既有资产盘点（不改写、只索引）

| 既有文件 | 本轮处理 |
|---|---|
| `cloud-vault/openapi/gpt-task-agent.yaml` | Cloud Vault Task API 的 OpenAPI 规范（私有 REST + HMAC，明确非 MCP endpoint）；不新增 path、不改协议 |
| `cloud-vault/MCP_COMPATIBILITY.md` | 「MCP endpoint 未实现、仅设计决策」结论不变 |
| `shared_pool/README.md`（`MULTI_AI_SHARED_POOL_CLOUD_001`） | 不写 `recommendations.jsonl` / `daily_feedback/index.jsonl`，不产生买卖建议 |
| `governance/task-index-sources.json` | 不新增仓库源，`automatic_dispatch=false` 不变 |
| `CREDENTIAL_AND_PROVIDER_INTEGRATION_AUDIT_20261221.md` / `TOOL_INTEGRATION_GUIDE.md` | 沿用不落地明文凭据与三层分离原则 |
| `API_MCP_CONNECTOR_SYNC_20270101.md`（段 125） | 资料清单层权威件，本层与其 10 个 `connector_id` 一致 |

## 三、同步清单（段 127）

| 层 | 文件 | 内容 |
|---|---|---|
| 云仓接口注册表 | `data_interfaces/api_mcp_connectors.json` | `schema_version=1`、`API_MCP_DATA_INTERFACE_REGISTRY_001`、`layer=cloud_vault_data_interface_read_only`、`activation_switch_check`（10/10 开启、0 缺失）、`governance` 恒值、10 条 `interfaces` |
| 云仓契约 | `data_interfaces/README.md` | 字段规范、恒值、与 6 份既有接口文档关系、红线、验收与复核 |
| 云仓守卫 | `data_interfaces/registry-guards.test.mjs` | 8 项只读守卫 |
| 云仓权威件/摘要 | `API_MCP_DATA_INTERFACE_REGISTRY_20270101.md` / `docs/self_learning/2027-01-01-api-mcp-data-interface-sync-summary.md` | 开关核验四层结论、接口条目索引、字段恒值、状态分层双负向、5 条困难与防复发 |
| 主仓进度/大蓝图 | `PROGRESS.md` 第一百二十七段 / `docs/blueprint.md` §48.5 段 127 续节 | M-20 索引与一览表登记 |
| 唯一契约 | `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` §六⑨ + §七补记 | 接口登记不构成接线或核查授权、守卫未调度 |
| 部署文档 | `docs/deployment.md` 第二十二节 | 段 127 补记（无新增接口/调度入口） |
| 报告/学习箱 | 本文件 / `docs/self_learning/2027-01-01-u31-m20-api-mcp-data-interface-sync.md` | 核查、优化点、同步清单、困难与防复发 |
| 演进稿/决策卡 | PR #525 四份候选稿 §9 / PR #532 评论 | M-20 索引与 O41–O44；段 127 边界与回执 |

## 四、接口条目结构与恒值

每条 `interfaces[*]`：身份（connector_id / plugin_id / display_name / mcp_server / version）、开关与账号恒值、UTC/+08 双时间、能力域、工具族示例（`tool_catalog_is_complete=False`）、概念性 `invocation_route`（无凭据/Header/内部代理地址）、`u31_gap_mapping`（仅 ①②③）、`credential_ref=platform_managed_none_in_vault`、`read_only=True`，`is_gate`/`registered`/`scheduled`/`deployed`=`False`、`verified_at`。

顶层 `governance` 与 U31 口径同构：`composite_score`/`weighted_sum`/`ranking`/`vote`/`writes_upstream`/`writes_runtime`/`registry_entry_created`/`scheduled`/`deployed`/`pit_eligible_claim`=`False`；`non_gate`/`fail_open`/`not_a_u31_prerequisite`/`does_not_change_unit_selection`/`does_not_wire_four_way_shared_files`/`does_not_change_governance_constants`=`True`；`adjudication=none`、`ordering=connector_id_lexicographic_stable_not_ranking`。`finenter`→`mcp-server-brm`、`ifind-mcp`→`iFinD-MCP` 为路由差异。

## 五、后续计划（须 Owner 决策或权威数据，本段不执行）

1. 是否允许用某一连接器做**只读核查**：需指定数据域、日期、频控与配额边界；本段未做任何真实 API 调用与可用性/配额探测。
2. 核查结果能否作为**已发布事实**进入 `data/shared_pool/facts` 并确立 PIT/源时间戳口径；在此之前 `knowledge_mode=public_history_reconstruction` / `pit_eligible_claim=False` 不变。
3. 是否据通用契约 §二六步纪律扩展到新单元实例。
4. 是否把本层守卫纳入云仓既有 workflow（当前**未纳入、未调度**）。
5. 原 Owner 决策项①–⑧ 全部不变。

## 六、验收与状态分层

云仓 `node --test data_interfaces/registry-guards.test.mjs` → **8 tests / 0 fail**；主仓纯文档段：46 项 U31 + 16 项 U13 + 16 项 U11 守卫、全量 **3050 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2 基线不变，唯一入口输出与段 123/125 基线逐字节一致；`GOVERNANCE` 恒值、`ticket_arrival`、`summary`、`items` 均不变。精确 HEAD CI 回执另段补记，本地验收不冒充 CI。

状态分层：开关已开且已核验 / 资料清单层已同步 / 数据接口层已登记 / 接口守卫已验收 / 主仓与云仓记录已同步 / 决策卡 / 精确 HEAD CI / 只读核查授权 / 事实入池 / 已接线 / 已注册 / 已调度 / 已部署 / 已被 U31 消费 / 生产验收互不冒充。

**双负向**：`enabled=true` + `connected` 不等于已实测调用、数据可用/配额充足/具备 PIT 时间戳或已被 U31 与任何单元接线；接口条目与缺口标签不等于权威数据已具备、M-00 到达条件已满足或综合评分已实现；未把凭据写入云仓不等于凭据不存在或连接失效；本层存在不等于 `MCP_COMPATIBILITY.md` 端点已实现或 `gpt-task-agent.yaml` 协议已变更；接口守卫通过不等于云仓现有 workflow 已运行该守卫或该层已被 CI 调度。
