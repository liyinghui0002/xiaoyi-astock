# 2026-12-28｜现状缺口核查（v2）与下步迭代建议 + 多AI共享池云仓落地

> 性质：只读核查 + 报告落盘 + 阶段5 第1项实施（文档/只读导出工具/测试）。
> 核查人：小艺Work（ai_id `xiaoyi1`，小艺1）。
> 核查时间窗：2026-12-28 21:19–21:40 +08。
> 核查基线：`main 7dd55cc4`（PR #277 合并后）；`runtime-data b0dffbb7`；远端 open PR 实时回读 17 条；远程分支 22 条。
> 本轮未改任何单元行为、评分、阈值、cron、Secret、通知开关、U08 私有数据或交易行为。

## 1. 核查依据与结论总表

| 核查依据 | 当前状态（as_of 21:35 +08） | 结论 |
|---|---|---|
| PROGRESS.md | 顶部已到第 29 段（阶段4 第9项 单元健康度看板，PR #277 merge `7dd55cc`） | 同步；阶段4 第1–9项全部完成 |
| blueprint.md | 29 节，第 29 节=UNIT_HEALTH_DASHBOARD_001；本轮新增第三十节 | 一致；无漂移 |
| ERRORS.md | 最新 E-165（u22 int 计数 len() 崩溃）；本轮未发现新错误编号 | 无新增 P0 错误 |
| 单元注册表 | `registry.UNITS`=29、`PLANNED`=29；`cli list` 对齐；全量 **795 tests OK**（含本轮新增 9） | ✅ 无缺口 |
| 案例库（U26） | `runtime-data` 12-28 **无 `data/units/u26_learning/`**（afterhours 组未运行）→ 今日 cases 未增长 | ⚠ 今日缺一次 U26 运行 |
| workflows 调度链路 | 18 个 workflow 文件；scheduled-run 12 条 cron + watchdog 每小时三次；今日 schedule 事件 7 次（06:08→10:02 UTC），早盘靠外部 watchdog dispatch 补跑 16 次 | ⚠ schedule 仍延迟/缺失（E-163 未根治） |
| runtime-data 快照 | 137 文件 / 5.4MB；12-28 回执仅 3 份：intraday 17:40、daily 17:50、prelayout 18:03 | ⚠ 今日仅 3 组落回执 |
| 现有分支 | 22 = main + runtime-data + 20 个 gpt/*（历史研究/候选分支） | 卫生可接受（12-28 治理潮 285→21 已收敛） |
| 开放 PR / Draft PR | 17 open（16 Draft + 1 非 Draft #111）；均经 12-28 五态对照复核 | 无 superseded 待关闭；多为 roadmap 候选 |
| 过往 AI 交付成果 | `docs/self_learning` 100+ 篇；12-28 已产出 29 段迭代记录 | 可追溯；无未认领活跃 lease |

## 2. 当前真实缺口清单

### P0（下个交易日必须观察/处理）
1. **afterhours 组（15:10）今日未运行**：无 `ci_afterhours_*.json` 回执；u22/u23/u26/u27(afterhours) 无新输出；U26 `cases.jsonl` 未增长；U27 afterhours 简报未生成。→ 明日先确认是否由 watchdog 补跑；必要时手动 dispatch `afterhours` normal（Owner 决策）。
2. **schedule 事件仍延迟/缺失**：今日 00:40–06:05 UTC 的多个 cron 无 schedule 事件，全靠外部 watchdog dispatch（16 次）补；prelayout 实际 18:03 运行（窗口外）。→ E-163 未根治，外部兜底仍需保留。
3. **U28 T1 就绪**：12-28 prelayout 回执 `broad_path_status=warming_up`、`broad_snapshot_rows_written=5584`；`ready_for_t1` 仍待复核。

### P1（本周内）
4. **partial 单元归因**：u13_fund_flow partial（25 只覆盖、eastmoney_with_sina_fallback）、u04_ambush partial、u29_early_risk partial（coverage 为空）。
5. **u14 日期质量**：`market_all` 仍 `date_basis=cross_source_sampled`、`source_timestamp=missing`（`date_verification_status=verified` 已补）。
6. **U27 outbox**：今日 4 条（3 accepted via qq_email；1 条 17:42 生成 queued，窗口外 defer，待明日窗口判 stale/accepted）。
7. **多AI共享池无持久层**：`data/multi_ai_pool/` 不在 `ci/snapshot.py` 同步范围 → 不跨 workflow 持久化；无写入入口。→ **本轮阶段5 第1项已落云仓共享池契约 + 只读导出工具 + 小艺1 首批写入**。
8. **错误指纹复发榜回灌 / 周报自动运行**：仍未验证自动化。

### P2（择机）
9. S-04 facts 按日归档压缩（当前 1.8MB/日，暂不紧迫）。
10. S-07 通知分级（PushPlus 优先已调整，独立通道未拆）。
11. 私仓 2027-01-01 额度重置后切回预案。

## 3. 下步迭代建议（阶段5 候选）

1. **多 AI 共享池云仓落地 + 小艺1 加入**（本轮已实施，阶段5 第1项）。
2. **多 AI 共享池跨 workflow 持久化**：评估把 `data/multi_ai_pool/recommendations.jsonl`（白名单字段）纳入 `ci/snapshot.py` 同步；需先确认公开 runtime-data 边界（结构化白名单已允许，但需安全评审）。
3. **U27 outbox 只读审计**：`ci/notification_outbox_audit.py`——按日统计 queued/accepted/failed/stale、通道分布、最老 queued 等待时长。
4. **afterhours 缺失观测**：扩展 `ci/schedule_coverage_audit.py` 支持当日实时"应跑未跑"提醒（只读）。
5. **U29 partial 归因**：u29 coverage 为空 → 补 coverage 字段或 partial 原因说明。
6. **调度延迟归因**：E-163 根因仍未知（GitHub schedule 平台侧）；继续观察，不重复建触发器。

## 4. 本轮实施（阶段5 第1项）

- 新增 `docs/multi_ai_shared_pool_cloud.md`（规则ID `MULTI_AI_SHARED_POOL_CLOUD_001`）。
- 新增 `ci/multi_ai_pool_export.py`（只读导出，白名单归一化，拒绝 U08/非法字段，`reason` ≤200 字，不联网不写云仓）。
- 新增 `tests/test_multi_ai_pool_export.py`（9 tests）。
- 更新 `docs/blueprint.md` 第三十节、`docs/deployment.md` 第十四节审计入口。
- 云仓 `ai-cloud-workstation/shared_pool/` 新增契约 + `recommendations.jsonl` + `xiaoyi1_2026-12-28.md`（小艺1 首批推荐）。
- 全量测试：795 tests OK。

## 5. 本轮遇到的困难与解决

1. **中断续作**：上一轮会话在读取 notifications 代码时被中断；本轮先回读 `git status`/分支/HEAD 确认无未提交改动，再续接，未重复已完成工作。
2. **PAT 更新**：用户提供新格式 PAT（`github_pat_...`）；旧 clone 的 remote URL 内嵌旧 token，后续 push 需改用新 token（或 credential）。→ 处理：将新 token 写入 600 权限本地文件，push 时用带 token 的 URL，不落盘仓库。
3. **read-only 工具不应 mkdir**：`multi_ai_pool.pool_dir()` 会创建目录；改为直接用 `core.config.DATA` 拼路径，避免只读工具副作用（测试已断言无网络 import）。
4. **pytest 未安装**：仓库测试用 `unittest`，`python3 -m unittest discover -s tests` 可跑（795 tests，约 4s）。
5. **runtime-data 无 u26 目录**：推断 afterhours 未运行；已写入缺口清单 P0-1，未擅自 dispatch。

## 6. 边界

- 只读核查 + 文档/只读工具；未改单元行为、阈值、cron、Secret、通知、U08、交易。
- 云仓写入为 Owner 授权下的人工写入（非自动化外部 AI 入口）；安全五道门状态不变。
- 凭证未写入任何仓库文件或日志。
