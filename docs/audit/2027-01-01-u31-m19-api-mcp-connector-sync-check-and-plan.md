# 核查与计划｜刚连接的 API / MCP 连接器同步到云仓（段 125，M-19，署名：混元英钊）

> 触发：Owner 2027-01-01 10:07 +08「继续优化推进」「把刚刚连接的API MPC同步到云仓内」。
> 性质：**只读核查 + 资料同步 + 边界固化**，纯文档段；不新增代码/接口/守卫、不改红线与口径、不接线/注册/调度/部署。云仓权威件：`ai-cloud-workstation/API_MCP_CONNECTOR_SYNC_20270101.md`。

## 一、核查问题与判定

| 核查项 | 结论 | 证据 |
|---|---|---|
| 「MPC」何指 | 按上下文核验为 **MCP（Model Context Protocol）连接器**，非新协议、非某单一 API | 本会话可用插件均为 `type=connector`、`hasMCP=true`；云仓既有 `TOOL_INTEGRATION_GUIDE.md` / `MCP_COMPATIBILITY.md` 亦以 MCP 表述 |
| 「刚刚连接」何指 | 本会话 09:45–10:07 +08 完成安装且 `status=connected` 的 **10 个金融数据类插件连接器** | `installed_plugins.json` 的 `installedAt` 落在 `2027-01-01T01:45:39Z`–`02:07:03Z`；`ifind-mcp`/`dzh-mcp` 恰为 10:07:03 +08 |
| 连接状态 | 10 组 `enabled=true`、各 1 个 `status=connected` 的 MCP 连接器 | `mcp__sandbox_proxy__list_installed_plugins` 实时回读 |
| 是否已有云仓记录 | 既有 4 份文档分别覆盖凭据审计、TinyFish 接入指南、Cloud Vault MCP 兼容设计、ashareapi 适配器更新，**均无本批连接器清单** | 云仓文件盘点 |
| 是否需改动 U31 | 否 | 唯一入口复跑同 `7b2ee568` 快照与段 123 基线逐字节一致；本批连接器不是 U31 输入、门禁或评分来源 |

## 二、缺口与优化点（M-19）

缺口：能力已连接但**未在云仓形成可核对的资料事实**，且 U31 契约 §六未显式声明「连接状态不构成授权」，易在后续被误读为可接线、可扩展或已具备权威数据。

优化：按 M-18 通用契约「同步优化升级式升级」六步纪律做**叠加式资料同步**——先只读核查，再写云仓权威件与摘要、优化报告、自我学习箱，然后登记主仓进度/大蓝图/契约边界/deployment/PR #525 索引/决策卡，最后验收与回执。不改写任何前序段结论、不改写既有云仓权威文档。

## 三、同步清单（段 125）

| 层 | 文件 | 内容 |
|---|---|---|
| 云仓权威件 | `ai-cloud-workstation/API_MCP_CONNECTOR_SYNC_20270101.md` | 安全边界、核验来源与 UTC/+08 口径、10 连接器清单、能力域与工具族示例、能力分组、与段 123 后续清单的仅能力映射、内建 3 个 MCP server 区分、与 4 份既有文档关系、红线/状态分层/双负向/复核方式 |
| 云仓摘要 | `ai-cloud-workstation/docs/self_learning/2027-01-01-connected-api-mcp-connector-sync-summary.md` | 指令核验、落地、能力映射、5 条困难×解决思路×解决办法×防复发、验收与状态分层 |
| 主仓进度 | `PROGRESS.md` 第一百二十五段 | 四步对账、核验链、M-19、能力映射与边界、三条红线、同步清单、验证、后续清单、层级与双负向 |
| 大蓝图 | `docs/blueprint.md` §48.5 段 125 续节 | M-19 索引与一览表登记 |
| 唯一契约 | `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` §六⑧ + §七补记 | 「连接状态不构成授权」边界；明确无新增参数/字段/守卫数 |
| 部署文档 | `docs/deployment.md` 第二十二节 | 段 125 补记（无新增接口/调度入口） |
| 报告 | 本文件 `docs/audit/2027-01-01-u31-m19-api-mcp-connector-sync-check-and-plan.md` | 核查、优化点、同步清单、后续计划 |
| 学习箱 | `docs/self_learning/2027-01-01-u31-m19-api-mcp-connector-sync.md` | 四步对账、5 条困难与防复发、六步纪律对照、可复用结论 |
| 演进稿 | PR #525 四份候选稿 §9 | M-19 索引行与 O37–O40 已核销优化 |
| 决策卡 | PR #532 评论 | 段 125 边界与回执 |

## 四、能力映射表（仅映射，不等于授权）

| 段 123 后续清单 | 可核查能力域 | 不等于 |
|---|---|---|
| ① 权威成分映射 / 板块资金事实恢复 | 指数板块成分、行业与资金流工具族 | 已取得映射或有效期、板块事实已恢复 |
| ② 公告/媒体真实发布时间与传播强度 | 公告、新闻、舆情、路演工具族 | 现网快照＝历史源时间戳（仍 `source_timestamp_state=missing` / `pit_eligible_claim=False`） |
| ③ 真实 PIT K 线 | 行情/K线/日内高频工具族 | 已接入 `runtime-data` 或已构成 PIT 证据 |
| ⑥ 其余单元按六步纪律扩展 | 消息面、板块异动、价格响应、技术形态对应域 | 已扩展或已接线 |
| ④ / ⑤ / ⑦ Owner 决策项 | 无对应授权 | 由连接能力推导决策 |

## 五、后续计划（须 Owner 决策或权威数据，本段不执行）

1. 是否允许用某一连接器做**只读核查**：需指定数据域、日期、频控与配额边界；本段未做任何真实 API 调用与可用性/配额探测。
2. 核查结果能否作为**已发布事实**进入 `data/shared_pool/facts`，并确立 PIT/源时间戳口径；在此之前 `knowledge_mode=public_history_reconstruction` / `pit_eligible_claim=False` 不变。
3. 是否据通用契约 §二六步纪律扩展到新单元实例（消息面、板块异动、价格响应、技术形态等）。
4. 原 Owner 决策项①–⑧ 全部不变：审核时点/cron、main 母版/SYS-01、#519 处置、U31 独立实现/M-03 准入、59-B 升格、权威 PIT/成分映射、`STRONG_BOXES` 口径、是否默认启用 `--fusion-view`。

## 六、验收与状态分层

纯文档段：U31 46 项 / U13 16 项 / U11 16 项守卫与全量 **3050 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2 基线不受影响（本段复验一次）；唯一入口输出与段 123 基线逐字节一致；`GOVERNANCE` 恒值、`ticket_arrival`、`summary`、`items` 均不变。精确 HEAD CI 回执另段补记，本地验收不冒充 CI。

只读核验 / 云仓清单 / 云仓摘要 / 主仓进度与大蓝图 / 契约与 deployment / 学习箱与报告 / PR #525 索引 / 决策卡 / 精确 HEAD CI / 已合并 / 已注册 / 已调度 / 已部署 / 已被 U31 消费 / 生产验收互不冒充。

**双负向**：`status=connected` 不等于已实测调用、数据可用/配额充足/具备 PIT 时间戳或已被 U31 与任何单元接线；能力映射不等于已取得权威成分映射、消息发布时间或真实 PIT K 线，也不等于 M-00 到达条件已满足、U31 已启用评分或综合评分已实现；未把凭据写入云仓不等于凭据不存在或连接失效；`cloud-vault/MCP_COMPATIBILITY.md` 端点未实现结论不因本段改变。
