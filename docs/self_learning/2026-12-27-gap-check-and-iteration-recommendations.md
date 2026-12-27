# 2026-12-27｜现状缺口核查与下步迭代建议报告

> 性质：只读核查 + 报告落盘。本轮未改业务代码、workflow、生产 Cron、Secret、Runner 权限、策略阈值、真实通知开关或 U08 私有数据。
> 核查人：小艺Work（xiaoyi-channel）。
> 核查时间窗：2026-12-27 12:23–12:40 +08。
> 核查基线：`main 21feab557b…`；`runtime-data 68e1c2c2`（runtime snapshot 52052363091）；远端 open PR 实时回读（45 条）；Actions 最近 15 条 Run。

## 1. 核查依据与结论总表

| 核查依据 | 当前状态 | 结论 |
|---|---|---|
| PROGRESS.md | 顶部"当前状态入口"已更新至 12-27 台账对称性回读（基准 22b6a63）；此后 main 又合入 #167 幂等、#164 回退、#166 日历修复、schedule-coverage-audit、ops-security 手册回写（HEAD 21feab55） | 基本同步；里程碑 M1–M10 全部完成 |
| blueprint.md | 纯业务蓝图定稿（28 单元构思）；代码注册表 28/28 与 PLANNED 对齐（12-27 修复 9 处 id 错位） | 一致；无漂移 |
| ERRORS.md | 已登记至 E-156；12-27 新增 E-153/U01-04 空箱、E-155 幂等 fixture、E-156 路径过滤器 | 指纹字典已建立（#165），复发榜回灌 ERRORS 未完成 |
| 单元注册表 | registry.py UNITS=28、PLANNED=28，cli list 28/28；治理自检 0 issue；最新 536 tests / OK | ✅ 无缺口 |
| 案例库 | U26 cases.jsonl（runtime-data）30 条生产案例；生命周期/成熟度账本已合并（#157），U23–U25 已接入消费（#158） | 已建闭环；跨 workflow 案例增长待自然运行积累 |
| workflows 调度链路 | scheduled-run 12 条 cron + watchdog 每小时三次（E-54）；新增 schedule-coverage-audit 只读审计（3cec4afb，Run 52054251198 SUCCESS）；组级幂等 #167 已合并 | 链路完整；周末组仍无 watchdog 兜底 |
| data/runtime-data/reports 快照 | 最新回执仅 `ci_global_collect_20261227_114448…json`（12-27 11:44 迟到补跑，late→ok）；12-25 全组 8/8 覆盖 OK（4 组 duplicate）；根目录 reports/daily_brief 停在 12-25（12-26/27 为周末，正常） | 交易日自然回执链已恢复；周一（12-28）全组自然触发待验证 |
| 现有分支 | 远程 186 个分支；大量 gpt/doubao/integrate 历史分支已合并未清理 | 仅卫生问题，不阻塞 |
| 开放 PR / Draft PR | 远端 open 45（其中 Draft 44）；#60/#126/#164 已关闭（功能分别由 #176/#179、#173/#164→main 替代） | 库存膨胀是当前最大非技术缺口（E-152） |
| 过往 AI 交付成果 | docs/self_learning 60+ 篇（12-22→12-27）；gpt 分支 100+；豆包 T1–T5 状态已对账；12-27 迭代分析报告 P0 任务已全部完成合并 | 交付成果可追溯；无未认领活跃 lease |

## 2. 12-27 上午迭代报告 P0 任务的完成验证

`2026-12-27-iteration-analysis-and-next-steps.md` 中的 P0 已全部落地（main 实证）：

- **#164 U01/U02/U04 缺证据 watchlist 回退**：merge `2084dea6`，Run 52023990659 / 504 tests OK ✅
- **#166 calendar-watch 部分成功持久化 + git add -f 白名单**：merge `e4c4386d`，498 tests OK ✅
- **#167 组级幂等 (group, trade_date, mode)**：merge `af884cea`，506 tests OK ✅
- **#165 错误指纹字典**：merge `5e7c518b`（E-156 同步修复路径过滤器）✅
- **schedule 缺失审计**：`3cec4afb` schedule-coverage-audit 上线，Run 52054251198 SUCCESS，12-25~12-27 覆盖回读 0 missing ✅
- **周末 global_collect 触发**：12-27 08:00 计划未按时触发，11:44 迟到补跑成功（Run 52052363091），审计改判 ok(late) ✅（触发延迟 3h44m 仍待归因）

## 3. 当前真实缺口清单（按优先级）

### P0（下个交易日 12-28 周一必须验证）
1. **自然调度全链路回执**：12-28 是 12-27 合并潮（#164/#166/#167）后的首个交易日，premarket→auction→intraday→daily→prelayout→close→afterhours 全组自然触发 + runtime-data 回执需完整观测；用 schedule-coverage-audit 对 12-28 回读。
2. **#167 组级幂等首次生产验证**：观察同键 (group, trade_date, mode) 不重复执行、watchdog catchup 回执计入对应组。
3. **U28 T1 就绪证据**：`ready_for_t1=false`（baseline_ready_count=0、broad_path_status=warming_up、watchdog 三窗口缺失）；等 10:25 prelayout 自然回执后重跑只读 SQLite 审计（#60 工具，分支 `docs/u28-audit-third-observation-20261227` 可续接）。
4. **#166 修复后的首次自然 schedule**：market-calendar-watch 需出现 event=schedule 且 success（不再被 SZSE 单源故障拖整体失败）。

### P1（本周内）
5. **PR 库存治理**：45 open / 44 Draft 中约 40 个为 12-21~12-23 旧堆叠分支，已被 main 替代；按"功能级五态对照"（已实现/部分/无/被替代/需移植）批量关闭 superseded；#42 的独有增量已由 #164 移植合并，可直接关闭。
6. **#111 afterhours 15:45 fallback**：独有增量是生产 cron，需 Owner 专项审批；不得在无审批下合并。
7. **G2/G3 状态单一来源自动化**：PROGRESS/ERRORS 仍靠手写"当前状态入口"，需从 runtime-data + Actions API 派生自动 STATUS，文档只引用生成结果（E-148/E-152 根治）。
8. **#145/#146 外部历史数据资格研究**：Qlib/BaoStock 的 PIT、source_available_at、证券状态、复权、再分发授权仍 UNKNOWN/PARTIAL；继续隔离研究，不进生产评分。
9. **错误指纹复发榜回灌**：ERRORS 各条补 fingerprint/first-last/recurrence/regression_test，`recurrence_key=fingerprint` 写入云仓 ledger，周报回灌。

### P2（择机）
10. **U27 真实通知启用**：当前 default-off + mock-only；启用需用户单独授权，且 #58/#59 真实外发草案需与 #159 outbox 去重。
11. **分支卫生**：186 个远程分支中已合并历史分支可清理（保留 tag/PR 引用即可）。
12. **建议箱条目**：S-02 龙虎榜源、S-04 facts 按日归档压缩、S-07 通知分级，按需评估。

## 4. 下步迭代建议（推荐执行顺序）

```text
12-28（周一，观察日，只读）
 ├─ 09:00 起 每2h 回读 Actions + runtime-data，核对全组自然触发
 ├─ 10:25 prelayout 自然回执 → 重跑 U28 只读审计 → 判 T1
 ├─ 全日收集 #167 幂等键行为证据（迟到/重复/补跑）
 └─ 收盘后 schedule-coverage-audit 回读 12-28 → 判定调度链是否达标
12-29（治理日）
 ├─ PR 库存五态对照 → 批量关闭 superseded Draft（每关闭一批先出清单）
 ├─ #111 出审批卡：写清生产 cron 影响、与 watchdog 契约去重关系
 └─ G2/G3 状态单一来源 PoC（只读派生 STATUS.md，不改生产）
12-30 起（研究/增强）
 ├─ #145/#146 资格研究续接（授权/PIT/复权三 UNKNOWN）
 ├─ 指纹复发榜回灌 ERRORS + 周报
 └─ U27 真实通知启用评估（需用户授权后再动）
```

## 5. 边界与安全

- 本报告所有状态结论均绑定：仓库/ref/HEAD SHA/Run ID/时间窗；旧 HEAD 回执只作历史证据。
- 12-27 曾暴露于聊天的 GitHub PAT 仍未轮换（既往文档已多次提醒）；建议尽快撤销重签，后续凭证只走受保护通道。
- 未读取、未修改 U08 私有数据；未启用任何真实发送。

## 6. 下次复核点

- 12-28 收盘后：全组自然回执 + U28 T1 审计 + #167 幂等生产证据，三者均有则本报告 §3-P0 清零。
