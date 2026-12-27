# 2026-12-27｜PR 库存五态治理执行记录 + #111 afterhours fallback 审批卡

> 性质：治理操作 + 文档落盘。依据 2026-12-27 缺口核查报告（PR #181）§3-P1 任务 5。
> 治理人：小艺Work。执行时间：2026-12-27 12:4x +08。
> 执行前基线：main `34d9b2a7`；open PR 45（Draft 44）。
> 执行后基线：open PR 22（详见下表），全部关闭均附 reason comment，可随时 reopen。2026-12-27 晚补充：#7 亦已关闭（由 PR #183 替代），当前 open PR 21。

## 1. 五态对照结论与关闭清单（23 个，全部 closed + comment）

### A. 已实现/被替代（superseded，16 个）

| PR | 关闭依据（main 实证） |
|---|---|
| #2 v2.2.0 集成 | 内容已分步合入：M10 部署调度层、S-03 core/calendar+data/calendar、registry 对齐 `6b4bb39e`、单元刷新 #157/#158/#159/#164；分支落后 main 822 commits（compare 实证） |
| #5 U09 watch 输入 | v2 M6 已实现 subscribe_units 参数化 + watch/candidate/recommend 箱（units/u09_candidate_t.py 现读实现） |
| #6 U27 简报 u09 展示 | v2 u27_display.py 单元表已含 u09_candidate_t；基于旧代码，增量如需再按当前 main 重放 |
| #8 U27 邮件简报 | #159 default-off outbox（email provider mock）替代；真实启用走独立授权 |
| #26 run_group 生命周期隔离 | per-unit try/except + partial 状态已在 main（runner-unit-isolation 链，E-26/E-28） |
| #27 共享池审计 | 审计类，发现已由 12-22 重构吸收，无待合并代码 |
| #28 双份存储架构 | runtime-data `data/units/<uid>/` + `data/shared_pool/` 结构已实现 |
| #30 生命周期+调度审计 | 生命周期=#26 已实现；schedule 审计=schedule-coverage-audit（`3cec4afb`，Run 52054251198）落地 |
| #31 fact identity | 由 #150 事实写入血缘 + #151 同秒快照不可变替代 |
| #42 PR35 主线恢复 | 落后 720+ commits；独有增量 U01/U02/U04 watchlist fallback 已由 #164 合入（`2084dea6`） |
| #51 U13/U14 producers | 当前 main 已有替代（PROGRESS 12-27 明确） |
| #52 watchdog receipt/order | 当前 main 已有替代（PROGRESS 12-27 明确） |
| #55 fail-closed mode guard | E-103 已在 main 修复（#176/#179 链） |
| #56 watchdog 顺序修复 | E-104 已在 main 修复 |
| #58 U27 盘中微信推送 | 代码层由 #159 outbox 替代；真实外发需单独授权 |
| #59 U27 异步邮件→PushPlus→微信 | 同 #58；渠道契约保留在 #159 的 mock provider |

### B. 重复候选（duplicate_candidate，7 个）

| PR | 处理 |
|---|---|
| #16/#17/#19/#20 source health 各方案 | 重复族；统一保留 #18（JSONL 记录器 + 路径 owner 显式）为唯一设计入口 |
| #21 U13 接入 / #22 U14 接入 / #23 U14 接入(变体) | 依赖统一设计 #18 定稿后重放；#22 与 #23 互为重复 |

## 2. 保留 open 的 22 个 PR（真实缺口/研究/待审批）

| 类别 | PR | 说明 |
|---|---|---|
| 小型代码缺口 | #3 | U01 策略专属资金优先参考排序（main u01 未实现；基于旧代码，需在当前 main 重放评估） |
| 小型代码缺口 | #7 | U08 持仓输入校验（main `_load_positions` 静默吞损坏 JSON，#7 要求显式报错；小改动，优先级可提） |
| 数据源适配器 | #9/#10/#11/#12/#13/#14/#15 | 官方源/资金流历史/LLM 目录/研报适配器，main 全部未实现（core/ 无 official_feeds、cninfo、llm 等）；需逐个在当前 main 重放 |
| 治理设计 | #18 | 数据源健康度统一设计（该族唯一保留入口） |
| 跨 AI 协作 | #24（交接入口）/ #29（反馈信息箱）/ #54（蓝图 27.12 协议）/ #57（U26 跨 AI 对比）/ #39（蓝图 27 章）/ #25（SYSTEM_OVERVIEW 文档） | 互相关联的多 AI 协作族；建议合并为 1-2 个设计 PR 再实现 |
| 研究知识 | #32（二六三案例）/ #34（U06 叙事闭环） | 内容型增量，可移植进 U26 案例库/docs |
| 研究机制 | #38 | fail-closed PIT 回测；main 已有 replay evidence 工具，剩 fail-closed 增量待重放 |
| 待审批 | #111 | afterhours fallback（见 §3 审批卡） |
| 资格研究 | #145/#146 | Qlib/BaoStock，继续隔离研究 |

## 3. #111 afterhours fallback 审批卡

- **PR**：#111 `fix(watchdog): add 15:45 afterhours fallback check`（head `d38725955`，12-27 更新）。
- **独有增量**：现有 watchdog cron 族（07/27/47 分每小时三次）之外，新增一个 15:45 时点的 afterhours 专项 fallback 检查（PR 描述的时区口径为 15:45 Asia/Shanghai，合并前需核对 workflow cron 实际写法是 UTC 还是本地）。
- **风险与依赖**：
  1. 新增生产 cron 时点 → 与 #167 组级幂等（已合并 `af884cea`）交互：同键 `(afterhours, trade_date, mode)` 已有成功终态时应 skip，需在 12-28 生产首验确认该行为后再评估。
  2. GitHub Actions 分钟额度：公共 Runner 每日新增 1 次触发，额度影响可接受。
  3. 与 watchdog catchup 的去重：#111 若与 watchdog 的 catchup_plan 重复补跑同组，幂等键必须兜住（依赖 1 的验证）。
- **决策项（Owner）**：是否批准新增 15:45 生产 cron 时点。
- **建议**：12-28 幂等生产首验通过后，刷新 #111 到当前 main 并重跑 CI，再决策合并；在此之前不合并。

## 4. 后续动作（挂入迭代计划）

1. ✅ 已完成（2026-12-27）：PR #7 独有增量已由 PR #183 在当前 main 干净重放并合并（squash `5e2ed306`，CI Run `52061059470` SUCCESS，559 tests OK）；PR #7 关闭为 superseded；test-pre-layout paths 同步补全 u08 两文件。
2. #9–#15 数据源适配器族 → 12-30 起研究日逐个重放（配合 #18 健康度设计一起评估）。
3. 跨 AI 协作族（#24/#25/#29/#39/#54/#57）→ 合并设计后统一提案。
4. #111 → 12-28 幂等首验后按 §3 流程推进。

## 5. 边界

- 全部关闭操作附 reason comment，可 reopen；未 force-push、未删除任何分支。
- 未改业务代码、生产 Cron、Secret、Runner 权限、策略阈值、真实通知或 U08 私有数据。
