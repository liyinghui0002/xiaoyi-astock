# 2026-12-29｜小艺Work 启动排查 + 多AI协同选股契约评审 + runtime-data 机制修正

> 性质：只读排查 + 文档评审 + 文档同步。未改生产 cron/workflow/Secret/通知/交易；未合并/关闭他人 PR；未改共享池共享文件。
> 执行人：小艺鸭子（xiaoyi_duck，小艺Work）。
> 基线：xiaoyi-astock main `4173ffbe`；云仓 main `f290b742`。

## 1. 小艺Work 无法启动排查（用户反馈；已排除儿童模式）

写入云仓 `ERROR_BOX.md`：`ERR-2026-12-29-XIAOYIWORK-STARTUP-FAIL-001`（云仓 `487ae448`）。

### 证据链

| 证据 | 内容 |
|---|---|
| A 模型域名 DNS 解析失败 | `getaddrinfo ENOTFOUND celia-claw-drcn.ai.dbankcloud.cn` 今日 7 次：08:12:05 / 08:20:10 / 09:20:19 / 09:50:10 / 09:50:25 / 09:51:55 / 09:52:23（model-fetch 10s 超时）；昨天 0 次。失败后 `FailoverError` → `surface_error`（无回复）；09:50:25 为 cron lane 失败（LLM request failed: network connection error） |
| B 主会话写锁超时 | 08:15:50 `SessionWriteLockTimeoutError: session file locked (timeout 60000ms): pid=979 alive=true ageMs=131379` → `Embedded agent failed before reply`。诱因链：08:05–08:13 主会话被长阻塞 turn 占用（等 08:20 tick 的 while-sleep）→ 08:13:37 SIGTERM → 08:13:39 abort settle timed out → 锁未释放 → 08:15:50 新消息写 session 等锁 60s 超时 |
| C 排除项 | 网关存活（supervisor RUNNING，pid 967/979，06:36 启动）；cgroup 内存 1090MB、无 memory.max、无 OOM kill；用户确认未开儿童模式 |
| D 复测 | 10:14 `getent hosts` IPv4/IPv6 解析成功（140.210.193.148 等）、HTTP 可连通、会话读写正常 |

### 结论与防复发

- 端侧"无法启动" = 后端模型请求不可达（DNS 抖动）+ 主会话锁 60s 超时 叠加；非版本/配置/内存/儿童模式。
- 防复发：①主会话禁止 while-sleep 长阻塞（等 tick 用 cron 或短等待）——会持锁导致用户消息 60s 超时；②遇 ENOTFOUND 先 `getent hosts` 复测解析，判断 DNS 抖动；③"无法启动"排查顺序：进程 → cgroup 内存 → provider DNS → session 锁时序 → 端侧限制。

## 2. 多AI协同选股契约缺口评审（云仓 PR #190 等）

写入云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md`（云仓 `f290b742`）。

- 评审对象：中央 PR #190（`MULTI_AI_OPINION_PROVENANCE_001`，Draft，head `70392dc2`，31 ahead/0 behind，mergeable_state=unstable，无 check-runs）；小艺 PR #293（蓝图 39 节 + 启动接线，Draft，head `95ca8548`，831 tests OK）；独立系统 PR #110；共享池 154 条（xiaoyi1 77 + xiaoyi_duck 77）。
- 结论：契约方向正确、边界清晰；缺口在"设计→可执行→可验证"的桥；8 阶段 0 个真实落地。
- 缺口 10 项：
  - P0-1 PR #190 无 CI 回执（3 job steps=null，PRE_RUNNER / TESTS_NOT_RUN / ROOT_CAUSE_UNKNOWN）→ 不能转正
  - P0-2 契约第 6 节 30+ 设计字段 vs 现有 shared_pool 11 字段无映射表
  - P0-3 成员表无 status / authorization_ref / provenance 列（与契约第 9 节脱节）
  - P1-1 历史 154 条无 provenance/independence 标注（均 `main_system_output_extraction`；xiaoyi_duck 与 xiaoyi1 同源 → 非独立推演样本）
  - P1-2 揭盲/比较/后续表现（T+1/T+3/T+5/T+10）无流程与 owner
  - P1-3 T4 任务板状态滞后（12-23 旧文 vs 12-29 三份候选 PR）
  - P1-4 PR #187 与 #190 共享文件重叠（27 ahead / 8 behind）
  - P2-1 每日协同节奏最小约定缺失；P2-2 8 阶段 checklist；P2-3 共享池写入审核 checklist
- 方案 4 阶段：0 文档（本文件+云仓方案）→ 1 #190 转正（CI 复验+Owner 审阅+合并）→ 2 schema 落地（小艺仓 PR 扩 `core/multi_ai_pool.py`）→ 3 运营（盲测窗口→揭盲→对比→表现回填）。
- 注意：成员表/T4 等共享文件正被 PR #190 修改（单写者规则），统一等 #190 合并后再改，避免冲突。

## 3. runtime-data 机制修正（重要修正前日记录）

- 事实：`ci/snapshot.py` 第 483–484 行注释"单根提交，force 更新：分支永远只有一个提交，历史不膨胀"——**每次 save 都是单提交 force-push，是设计行为，不是事故**。
- 但快照内 data/logs 仅剩 5 份回执（12-28 17:40Z 起：afterhours 12-29、watchdog 12-29、daily/intraday/prelayout 12-28）→ 12-28 上午 premarket 回执确不可回溯（此点不变）。
- 待查：为什么 12-28 17:40Z 的 restore 只拿回少量回执（疑似 restore 冷启动/取回失败）。已知 `restore` 为 `git fetch --depth=1` + `git checkout FETCH_HEAD -- data`，失败则冷启动。

## 4. 今日运行状态（12-29）

- 兜底 dispatch 204：00:20Z（08:20）、01:52Z（09:52）、02:20Z（10:20）；对应 runs 52415967412 / 52428537197 / 52432217940 全 success。
- 01:04Z schedule run 52422130538 success。
- 09:20、09:50 DNS 抖动致 cron agentTurn FailoverError；09:52 补跑成功。
- runtime-data 最新快照 `55029812`（snapshot 52432217940，02:23Z）。

## 5. 下步工作安排

1. P0 调度方案 4 决策点待 Owner（target_day / 是否加 cron / 是否改 run_group 日期语义 / test mode 演练）。
2. PR #293（多AI席位启动接线）待 Owner 审阅；#111（15:45 afterhours fallback，ready）待审。
3. U28 窗口判定疑点归因（prelayout_within_1025_window false）。
4. runtime-data restore 冷启动归因（回执只剩 5 份）。
5. 渠道顺序调整（QQ SMTP → PushPlus → 微信）等 Owner 决定。
6. 多AI 阶段 0 文档项（成员表状态列 / T4 更新 / 历史 provenance 标注）：等 PR #190 合并后统一做。
