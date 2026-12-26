# 2026-12-25 全框架复核与中央治理推进构想（只读分析，不改代码）

> 作者：小艺Work（OpenClaw）
> 时间：2026-12-25 20:44（Asia/Shanghai）
> 基线：`xiaoyi-astock@main 29c4238e15`，`runtime-data 930048a9`，`ai-cloud-workstation@main 5e66e58e51`
> 性质：只读分析与规划；代码、合并、PR 收敛等执行项已挂主仓任务看板（ai-cloud-workstation Issues）。

## 一、本次任务与读取范围

本次任务是对小艺选股整体框架做一次“蓝图—现实”对齐复核，并给出中央调控/中央治理的下一步方案。实际读取：

- 文档：`PROGRESS.md`、`docs/blueprint.md`（结构+关键段）、`ERRORS.md`（全部条目标题+E-54/E-110 等）、`README.md`、`AGENTS.md`、`docs/architecture.md`、`docs/deployment.md`、`docs/cross-repository-architecture.md`、`SUGGESTIONS.md`、`docs/self_learning/` 全部文件清单与近两日文档。
- 代码/注册表：`registry.py`（U01–U28 与 `u27_display`）、`ci/run_group.py`（GROUPS / SCHEDULE_MAP）、`ci/snapshot.py` 行为（经回执推断）。
- 调度入口：`.github/workflows/`（`scheduled-run.yml` 的 cron 与分组、`temporary-intraday-live-observation*.yml`）、以及 `runtime-data` 的 `data/logs/ci_*.json` 回执。
- 状态与运行：近 4 天（12-22~12-25）Actions 运行记录、今日（12-25）`scheduled-run` 9 次 schedule 成功、今日各组回执（premarket/auction/close/intraday/daily/prelayout 齐全，**afterhours 缺**）、`reports/daily_brief_2026-12-21..24.md`。
- 协作面：`xiaoyi-astock` 47 个开放 PR（含 #80/#81/#82 三个 Draft）、`ai-cloud-workstation` 开放 Issues #145/#143/#120/#119、Issue #74 的 D1–D9/N1–N6 复核清单、Issue #68 的 G1–G4 中央治理规划、`governance/active-task-index.json` 与 `governance/README.md`。

## 二、结论先行

1. **业务骨架符合蓝图**：单元独立、共享事实池、双向参考单向归属、无中央业务门禁、U08 隔离、只给建议不下单——这些红线目前没有被破坏。U01–U27 已进入调度，U28 作为研究单元独立调度。
2. **当前最大的系统性缺口不在业务单元，而在“可验证性”**：调度是否真的跑、跑出来的输出是否当日新鲜、事实有没有血缘、回执能不能跨天回读。E-54（schedule 大面积丢失）、OPS-RECEIPT-001（回执等待导致整体停滞）、E-56（afterhours 回执被误当日终完成）、N2（U27 简报混入陈旧输入）、N3（回执只留当日）都指向同一类问题。
3. **中央调控应加在“观测层”，不能加在“门禁层”**：继续按 Issue #68 的 G1–G4 做只读汇总（manifest / 回执账本 / 事实血缘 / 学习与变更视图），只做“发现与提示”，不做拦截、不做评分、不做决策。
4. **今天的端到端断点在 afterhours**：今日 premarket→daily→prelayout 回执齐全，但 15:10 的 afterhours 组在 20:17 复核时仍未观察到自然 schedule（`SCHEDULE_EVENT_NOT_OBSERVED`），且 U27 当日简报缺失。这是“调度丢失 + watchdog 未补”的叠加，不是单元代码失败。

## 三、蓝图 vs 现状的逐项对照

| 蓝图要求 | 现状 | 判定 |
|---|---|---|
| 单元独立启动/周期/私有存储/回执 | 各单元独立 group 与 lock，回执在 `runtime-data/data/logs` | ✅ 符合 |
| 共享事实池，业务决定不入池 | facts/outputs 分离，输出仅 published_to_pool 的公共信息 | ✅ 符合 |
| 单向归属、不得互相改写 | 未发现跨单元写业务结论 | ✅ 符合 |
| 无中央门禁 | 目前没有任何中央拦截 | ✅ 符合（且必须保持） |
| 不使用未来数据 | 有 PIT 回放与消费者未来数据拒绝测试（12-23 起） | ✅ 基本符合，但 U28 预热中 `broad_events=0`，需继续验证 |
| 风险只提示不否决 | U12 风险档案为提示型 | ✅ 符合 |
| 只给建议不自动下单 | 无下单链路 | ✅ 符合 |
| 实盘与测试隔离 | test 模式不写生产 cases/pool；但 E-110 隔离观察 workflow 固定 checkout 旧分支 | ⚠️ 部分符合（证据链需收紧） |
| 事件只追加不覆盖 | 回执/事件追加式；但回执只保留当日（N3） | ⚠️ 部分符合 |
| 调度可靠 | E-54 连续两天 schedule 大面积丢失，watchdog 自身也是 schedule | ❌ 不符合（当前最痛） |
| 完成验收 | 曾出现“跑过≠输出新鲜”（E-56/D2） | ❌ 不符合，需统一为“新鲜 output + 回执”双验收 |

## 四、点对点 / 端到端不符合清单（按优先级）

**P0（今天就在发生）**

1. **afterhours 端到端断裂**：12-25 的 `ci_afterhours_*.json` 不存在，U27 无当日 `daily_brief_2026-12-25.md`。watchdog 在 08:32/15:06 的 `catchup_plan` 未覆盖 15:10 之后的组（补跑窗口判断偏早）。→ 应把 watchdog 的窗口判断改为“按组计划时间 + 宽限”，并对 afterhours 单独设 15:40 之后的兑底点。
2. **回执只保留当日（N3）**：`ci/snapshot.py` 只中转 `started_at` 为当天的 `ci_*.json`，跨天事后审计必然丢证据。→ 改为最近 N 个交易日（建议 7–14）压缩保留，含 group/mode/run_id/unit status/coverage/fact_date/error/consumed_facts。
3. **隔离观察 workflow 固定 checkout 旧分支（E-110）**：`temporary-intraday-live-observation.yml` 仍 checkout `gpt/p0-fact-lineage-20261222`，其 success 不能当 main 证据。→ 改为受控 ref 输入，或明确标注“非 main 证据”。

**P1（已合/待合 PR 的收口）**

4. **U27 简报陈旧输入无标注（N2）**：12-24 简报里主线龙头/补涨仍引 12-23 16:42 输出。→ 汇总时给每个单元打 `published_at/data_date/fact_date`，非当日标 `stale_input`，不与当日推荐混排。
5. **完成判定缺“当日新鲜 output”**：afterhours/afterhours-like 组需校验消费者（u21/u22/u23/u26/u27）当日 output 时间戳，而不是只看组回执 status。
6. **事实血缘仍薄（D7）**：PR #79 已合入最小 `fact_id/version/consumed_facts`，但生产回执里尚未看到 `consumed_fact_ids` 落盘。→ 需要一轮生产回执回读验证。
7. **U26 案例持久化已合入但未在生产回执中体现（#77/#106）**：`cases.jsonl` 是否进入 runtime-data 快照白名单、当日是否新增，需要回执确认。
8. **PR 堆积与旧父线（N5/D6）**：#80/#81/#82 三个 Draft 是“旧父线 refresh”，#67/#71/#73/#69/#70 仍开放。合并前必须按依赖顺序 rebase，否则会重复改同一文件（PROGRESS/ERRORS 已多次冲突）。
9. **状态分层混写（N1）**：文档/分支/CI/生产/main 五类状态在 PROGRESS 中时有混用。→ 统一口径：`已合入 main` / `CI 通过` / `生产回执已回读` 三档分开写。

**P2（数据源与能力）**

10. **U13 供应商资金流 disabled_by_default**，当前以市场行为代理；U13 VWAP 极端值已由 #78 修，需回读生产确认。
11. **U10 来源不新鲜 / U12 不可用**：U27 简报已如实标注，但缺结构化“陈旧来源清单”，治理摘要应列出当日未刷新单元。
12. **U28 预热期 `broad_events=0`**：属预期，但需在治理视图里标 `accumulating` 而不是“无事件”。
13. **时区文档混用 Asia/Taipei（D9）**：应统一 Asia/Shanghai。
14. **私有仓 Actions 仍 `runner_id=0`**（12-15 起）：私有仓 CI 不可用；目前靠公有仓桥接（`private-repo-ci-bridge.yml` 与 `free-ai-hub-public-runner-validation.yml`）替代。需在文档里明确“桥接不是私有仓 CI 恢复”。

## 五、中央调控 / 中央治理：怎么继续加

**定位不变**：协调观测层（read-only coordination layer），不是中央门禁、不是中央评分、不是交易决策中心。任何“拦截/否决/改写单元结论”的设计都违反蓝图。

**G1 单元与调度登记表（manifest）**
- 从 `registry.py` + `ci/run_group.py` 派生：unit_id、周期、组、输入事实类别、输出类别、私有/研究标记、时段窗口、规则版本、数据源健康要求。
- 增加“一致性校验”：新增单元时同时检查 registry / GROUPS / SCHEDULE_MAP / workflow / watchdog / snapshot 白名单 / 文档。这是防 E-47、E-50 这类“注册了但没入口”的复发。

**G2 回执账本（receipt ledger）**
- 统一状态枚举：`success / partial / failed / skipped / insufficient_data / not_implemented / unknown`。
- 每条记录：run_id、started/finished、mode、fact_date、事实年龄、coverage 摘要、consumed_fact_ids、输出文件、错误类别、是否隔离。
- 保留窗口与 facts 对齐（7–14 交易日），追加式，不改写历史。
- 只读：不替单元修结论，只做“事实陈述 + 异常标记”。

**G3 事实血缘与新鲜度**
- 每条公共事实带 `fact_id / version / data_date / source / fetched_at`。
- 每个输出带 `consumed_fact_ids`，治理视图可反查“这条结论吃了哪天的什么事实”。
- 新鲜度规则：输出 `data_date` 必须等于交易日；跨日引用标 `stale_input` 并降级展示强度。

**G4 学习、变更与通知视图**
- 学习：U26 案例成熟度（pending→observed→matured）、3 日/5 日/60 日结果、失败-恢复序列。
- 变更：本周合入的 PR 与影响面（单元/事实/调度）。
- 通知：默认关闭；U27 outbox 只在 Owner 明确批准渠道与 Secret 后才开。
- 故障复发：`recurrence_key` 聚合（E-54 这类应自动升级为“基础设施级问题”）。

**推进顺序（建议）**
1. 先合 P0：#73（JSON 解析隔离 + afterhours 输出日期验收）→ 生产稳定。
2. 再合 #62 → #63 → #70 → #69（案例持久化、事实补强、血缘、只读治理摘要）。
3. 然后 #64/#65/#66（watchdog 顺序、生命周期案例、复盘闭环）。
4. 最后 #67（通知，需 Owner 授权）与 #71（回执类型严格化）。
5. 同步做治理侧两项小改：回执保留窗口（N3）、watchdog 按组窗口（P0-1）。

**必须防止的事**
- 不要把治理层做成“中央业务门禁”或“中央评分”。
- 不要让治理层写业务结论、改阈值、改单元参数。
- 不要在未授权的情况下配置外部触发器/Secret/通知渠道。
- 不要把“CI success”“分支存在”“文档写了”当成“生产已生效”。
- 不要用隔离分支的运行结果作为 main 验收证据。
- 不要为跨仓库架构调整改动小艺现有正常 workflow/cron/Runner/runtime-data。

## 六、需要 Owner 决策的两件事

1. **E-54 的根治**：是否授权外部 cron/外部服务调用 `workflow_dispatch`（凭证走 Secret，不入仓）。这是目前唯一能摆脱“watchdog 自身也是 schedule”的单点方案。未授权前，只能继续加密 watchdog 与人工 dispatch。
2. **私有仓额度的处置**：Billing 加 minutes / 调 spending limit / 等 1 号重置 / 自建 runner。在此之前，私有仓 CI 只能走公有仓桥接。

## 七、本次执行过程记录

1. 读取 `README.md`/`AGENTS.md`/`docs/deployment.md`/`docs/cross-repository-architecture.md`，确认仓库职责与红线。
2. 读 `PROGRESS.md` 标题结构与首尾段、`ERRORS.md` 全部条目标题，定位近期问题簇（E-54、E-110、OPS-RECEIPT-001、E-56、E-57、E-106）。
3. 读 `registry.py` 与 `ci/run_group.py`，确认 U27=`u27_display` 属 afterhours 组、watchdog cron 已加密为 `7,27,47 * * * 1-5`。
4. 读 `runtime-data/data/logs/ci_*.json`（12-25）确认各组回执，发现 afterhours 缺失。
5. 读 `xiaoyi-astock` 开放 PR（47）与 `ai-cloud-workstation` 开放 Issue（#145/#143/#120/#119），读 Issue #74（D1–D9/N1–N6）与 Issue #68（G1–G4）。
6. 读 `governance/active-task-index.json` 与 `governance/README.md`，确认看板由 Issues 派生、容量 15、`enforcement=advisory`。
7. 查询 12-22~12-25 Actions 运行记录（scheduled-run、temporary-intraday-live-observation、temporary-…-secondary），确认 schedule 丢失规律与今日恢复情况。
8. 全程只读；未修改任何代码、workflow、cron、Secret 或配置。产出写入本文件与 `PROGRESS.md`，执行类任务挂到主仓看板。

## 八、对下一轮 AI 的提醒

- 先看本文件 + Issue #74 的 N 系列，再看 `runtime-data` 当日回执；不要只看 latest output 的时间戳。
- 任何“完成”结论都要能指出：哪个 run、哪个 SHA、哪个回执文件、哪个 fact_date。
- 私有仓 Actions 的 `runner_id=0` 不是“单元失败”，不要写成业务故障。
