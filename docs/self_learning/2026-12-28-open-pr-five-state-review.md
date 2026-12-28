# 2026-12-28｜开放 PR 五态对照复核（gap-check 报告 P1-5 续接）

> 性质：只读复核 + 报告落盘。本轮未关闭任何 PR、未合并、未改生产代码/workflow/Secret。
> 复核人：小艺Work（xiaoyi-channel）。
> 基线：main `a0cdea3c`（2026-12-28 12:24 克隆）；远端 open PR 实时回读（20 条，2026-12-28 13:0x +08）。
> 依据：`2026-12-27-gap-check-and-iteration-recommendations.md` §3-P1-5（五态对照）。

## 1. 背景

12-27 核查报告记录开放 PR 45 条（Draft 44）；12-28 上午治理潮已关闭 25 条（45→20）。本轮对剩余 20 条做功能级五态对照（已实现/部分实现/未实现/被替代/需移植），方法是：PR files API 逐项取变更文件清单 → 与 main 当前文件树及关键能力（`core/sources.py` 数据源目录、units、scripts、docs）比对。

## 2. 五态对照总表（as_of 2026-12-28 13:10 +08）

| PR | 标题摘要 | 五态判定 | 证据 | 处置建议 |
|---|---|---|---|---|
| #111 | afterhours 15:45 fallback | 需移植（生产 cron） | main SCHEDULE_MAP 无 15:45 条目 | 出 Owner 审批卡后专项合并（不动） |
| #145 | Qlib 资格研究 | 未实现（研究保留） | PIT/source_available_at/再分发授权 UNKNOWN | 隔离研究继续，不进生产 |
| #146 | BaoStock 资格研究 | 未实现（研究保留） | 证券状态/复权 UNKNOWN/PARTIAL | 同上 |
| #24 | 跨 AI 交接入口与连续性 | 未实现（独有） | main 无等价交接契约 | 保留待架构评估 |
| #25 | 单元运行时独立性澄清 | 未实现（独有） | main 蓝图无该运行语义章节 | 保留待架构评估 |
| #29 | 多 AI 反馈 inbox 契约 | 未实现（独有） | main U26 为生产案例库，非跨 AI inbox | 保留待架构评估 |
| #38 | PIT fail-closed 回测 | 部分实现 | main 有 `core/replay.py`、`validate_replay_evidence.py`，但 fail-closed 机制未见 | 保留，与 U28/PIT 研究合并评估 |
| #39 | 公司级/多单元研究蓝图 | 部分实现 | main `docs/unit_blueprints/` 仅 U29 一篇 | 保留待移植评估 |
| #54 | 多 AI 共享摄取与隔离研究 | 未实现（独有） | main 无共享摄取通道 | 保留 |
| #57 | U26 逐单元 AI 输出比较 | 未实现（独有） | main U26 无比较层 | 保留 |
| #3 | 资金优先参考排序 | 部分被替代 | main `core/store.py` 含 strategy 概念（19 处）；`units/fund_scoring.py` 未入 main | 待评估移植（strategy ranking） |
| #9 | 大模型/研报/多源时钟 | 未实现 | main 无 `core/llm.py`/`research_sources.py`/`source_catalog.py`/`time_sync.py` | 保留（数据源扩展候选） |
| #10 | 巨潮官方公告适配器 | 未实现（源级） | main `u10_announcement` 用 `sina_bulletin`（新浪），巨潮官方源未接入 | 保留（U10 第二源候选） |
| #11 | 东财个股与指数资金流历史 | 被替代（待最后确认） | main `core/sources.py` 已有 `eastmoney_stock_moneyflow`（个股资金流 daykline） | 核对指数资金流覆盖后可关闭 |
| #12 | 统计局官方 RSS | 未实现 | main 无中国官方源（仅全球英文 RSS） | 保留（U15 中国源候选） |
| #13 | 证监会官网新闻 | 未实现 | 同上 | 保留 |
| #14 | OpenAI 兼容模型目录探测 | 未实现 | main 无 `core/llm.py` | 保留，依赖 #9 批量评估 |
| #15 | 工信部产业政策源 | 未实现 | main 无工信部源 | 保留 |
| #18 | 数据源健康度事件留痕 | 未实现 | main 无 `core/source_health.py`（健康度仅散见于各单元 coverage 字段） | 保留（可观测性增强候选） |
| #34 | U06 叙事闭环+回放 | 部分被替代 | main 已有 `u28_pre_layout.py`、`u13_fund_flow_windows.py`、`backtest_changshan_000158.py`、`replay_qtrade_u28_universe.py`、`stage/validate_replay_evidence.py`；但 `u06` 叙事/承接闭环（grep 0 处）、`replay_leader_demon_*` 脚本、unit_blueprints 文档未移植 | 待选择性移植评估 |

## 3. 结论

1. **12-28 治理潮（45→20）的保留决策正确**：剩余 20 条中 10 条（#24/#25/#29/#38/#39/#54/#57/#111/#145/#146）含 main 未具备的独有增量，本轮复核全部确认不应关闭。
2. **10 条 12-21~12-23 旧 Draft 中仅 #1 条满足被替代标准**（#11，且需最后核对"指数资金流历史"覆盖；`eastmoney_stock_moneyflow` 为个股级）。
3. 其余 9 条为"未实施蓝图增量"（数据源扩展/可观测性/研究能力），**不构成 superseded**；建议转入 roadmap 评估而非长期 Draft 悬挂（后续可 issue 化或打 `roadmap` 标签，本轮不动）。
4. PR 库存膨胀问题（E-152）经 12-28 治理潮 + 本轮复核后，剩余条目均有明确保留理由，E-152 的 PR 部分可视为收敛；剩余为架构评估欠账。

## 4. 边界与安全

- 本轮全部为只读 API 调用 + 本地 clone 比对；未关闭/合并/评论任何 PR，未修改任何分支 ref。
- 12:36 会话曾中断（工具结果丢失），13:05 经用户唤醒断点续作；断点前的证据（PR files API 输出）在中断前已获取并记录于本文件。
- 凭证未写入任何仓库文件；PAT 仅存于本地受保护文件（600 权限）。
