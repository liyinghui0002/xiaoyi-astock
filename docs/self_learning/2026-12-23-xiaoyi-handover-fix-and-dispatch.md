# 小艺接手操作报告｜schedule 兑底修复、任务派发与治理评估（2026-12-23 14:15–15:00 北京时间）

**执行者**：小艺（本仓业务方 AI）
**接手入口**：用户指令——接手检查并修复小艺 A 股系统，尽量把任务分担给主舱任务板，评估中央调控与多AI选股，更新一览表并写本报告。
**本轮不改动**：U01–U28 任何策略代码、评分阈值、单元参数、生产调度分组语义；PR #56/#55 等在途修复不重复实现。

---

## 一、接手时的状态重建（先恢复事实，再动手）

按本仓惯例（ERRORS.md 铁律：改代码前先读本文件），本轮先读：

- `PROGRESS.md`（含 SYNC-20261223-1228 跨系统同步检查点）
- `ERRORS.md`（E-01～E-53）
- `docs/deployment.md`（部署契约：Actions=外部闹钟，不是中央调度器）
- `.github/workflows/scheduled-run.yml`
- GitHub Actions 全部运行记录（schedule / dispatch 事件过滤）
- 在途 30 个 open PR（全部 Draft）
- 主舱 `ai-cloud-workstation` 的 `TASK_SYSTEM_PROGRESS_BOARD.md`、`MULTI_PLATFORM_CAMPAIGN_BOARD.md`、`GPT_START_HERE.md`、`USER_GLOBAL_RULES.md` 更新协议

**环境限制与绕行**（困难一）：
- 小艺会话记忆深度检索不可用（提示记忆功能未开启）→ 不猜，全部以两个仓库的实时文件与 API 回读为准。
- 主舱为私有仓库，普通 `git clone` 失败（需认证）；带 PAT 的 `--filter=blob:none` 部分克隆在 checkout 阶段逐 blob 拉取超时 → **绕行**：改用 GitHub Contents API（`Accept: application/vnd.github.raw+json`）逐个下载关键文档，9 个文件全部 200 拉取成功。教训：大文件仓库优先 API 逐文件取，避免 partial clone 的逐 blob 会话。

## 二、诊断结论（有证据，不推断）

### E-54：当日 schedule 全天大面积丢失（本轮新发现，最高优先级）

- 交易日 2026-12-23 计划时点 08:40/09:20/10:05/10:15/10:25/10:35/11:05/11:35/13:05/13:35/14:05（北京时间）**全部未产生 schedule 事件**（Actions API `event=schedule` 过滤：当日仅 1 条）。
- 唯一触发：03:07 UTC 的 watchdog cron（`7 * * * 1-5`）延迟至 03:16 UTC 触发，Run 51236032767 / Job 158260719380 success，日志回读确认 `EVENT_SCHEDULE: 7 * * * 1-5`，catchup_plan = premarket + daily + prelayout + intraday，一次性补齐上午全部缺失组。
- 此后 04:07/05:07/06:07 UTC 的 watchdog 兑底同样未触发 → 午后盘中组（13:05/13:35/14:05）完全无兜底。
- 同时段 gpt/* 分支 push/PR CI 正常（05:00–05:10 UTC 密集成功），证明 Actions 平台可用，属 GitHub schedule 高负载丢弃（E-24 类别恶化）。
- **推论**：watchdog 是当前唯一的兑底入口，但它自己也是 schedule 事件，单点脆弱。

### U28 首个生产运行口径修正

- U28 今日确实进入了生产运行（11:16 watchdog 补跑 catchup_plan 含 prelayout），但这是 **watchdog 补跑，不是 10:25 独立 schedule**——"首个独立 10:25 schedule 回执"仍未发生。
- 该轮 U28 消费了前一日 `market_all` fact_date（u14 在同轮稍后才采集当日 5583 只），生产者先行顺序问题已由 PR #56 立项修复，本轮不重复实现、不记为已解决。

### 在途 PR 盘点（30 个 open，全部 Draft）

主线依赖关系：#42（主线恢复父线）→ #55/#56（E-103/E-104）；#39（蓝图）→ #57（U26 多AI比较）；#51/#52（U13/U14 与 watchdog 父线刷新）；#54（多AI共享采集协议）；#58/#59（U27 通知链）。均无 CI 失败挂起的急症，属可并行派发验收。

## 三、本轮执行的修复（最小可逆变更）

1. **立即缓解**：14:24 手动 `workflow_dispatch` watchdog（Run 51265375568），补跑当日午后缺失的 intraday 组。不改代码，纯调度设计内动作（E-24 兜底用途）。
2. **watchdog 兑底加密（E-54 治理）**：
   - `.github/workflows/scheduled-run.yml`：`7 * * * 1-5` → `7,27,47 * * * 1-5`（每小时 07/27/47 三次；无缺失时 catchup_plan 秒退，成本可忽略）。
   - `ci/run_group.py` SCHEDULE_MAP 登记新键，旧键保留映射（兼容历史回执）。
   - 新增回归测试 `test_watchdog_cron_densified_to_every_20_minutes`。
   - 本地全量单测 **52/52 通过**。
   - 效果：单事件丢弃 → 任意计划组最迟 20–40 分钟内补跑；watchdog 需连续两次被丢才可能超 40 分钟延迟。
   - 附带收益：修改默认分支 cron 会触发 GitHub 重新注册 schedule（E-24 官方排障路径），可能一并恢复当日已丢失的 schedule 注册。
3. **文档与一览表**：ERRORS.md 登记 E-54；PROGRESS.md 更新总体状态与单元进度行，并新增"十三、小艺接手记录"。

## 四、任务派发到主舱任务板（分工，不独吞）

已按主舱 `USER_GLOBAL_RULES.md` 更新协议，将以下任务写入 `ai-cloud-workstation/TASK_SYSTEM_PROGRESS_BOARD.md` 顶部新条目（检查点 SYNC-20261223-1500），同步 Campaign Board：

| 派发任务 | 建议承接 | 验收口径 |
|---|---|---|
| T1｜下交易日核验 schedule 恢复 + 07/27/47 watchdog 回执 + U28 独立 10:25 首个 schedule 回执与跨 workflow SQLite 回读 | 任一在线 AI（只读核对即可） | Actions API event=schedule 回执 + U28 状态库 fact_date=当日 |
| T2｜PR #56（watchdog 生产者先行顺序）推进验收与合并决策 | GPT 主脑（原实现者） | 精确 HEAD CI + 合并后生产 run 回执 |
| T3｜PR #55（研究模式隔离 fail-closed）、PR #51/#52（父线刷新）review 推进 | GPT 主脑 | 逐 PR 精确 HEAD 验证 |
| T4｜多AI参与选股功能设计评审（PR #54 共享采集隔离协议 + PR #57 U26 逐单元多AI比较 + #29 反馈收件箱）：确认外部 AI 只读快照授权、研究沙箱、U26 自动归档边界，先出评审结论再谈实现 | GPT 主脑 + 小艺 | 评审文档 + 用户授权决策 |
| T5｜28 单元"中央调控/中央治理"方案评估（见第六节原则） | GPT 主脑（governance 域） | 评估文档入主舱，不改动本仓架构 |

小艺自留任务（不外派）：本仓 PROGRESS.md/ERRORS.md/自我学习箱维护；E-54 下交易日回执核对的执行侧；U28 生产验收的业务判断。

## 五、中央调控/中央治理评估结论（用户议题）

**结论：28 单元框架已经形成，需要的是"轻量中央协调"，不是"中央调度器/中央门禁"。**

本仓架构哲学（deployment.md、blueprint、GPT_START_HERE 反复确认）：单元独立、只通过共享池通信、失败局部隔离、外部闹钟不是中央调度器。这与"加中央治理"并不冲突，关键是边界：

**中央可以做的三类事（非否决性协调）**：
1. **全景状态对账（只读仪表盘）**：把各单元回执、schedule 触发、数据新鲜度、PR/分支 owner 汇总成单一视图——本轮发现 E-54 正是因为缺少这个视图，需要人工逐层翻 Actions。派发任务 T5 落地。
2. **任务/分支登记与领取（防重复工作）**：主舱已有 governance/agent-registry + line-claim + task-loop 工具，思路可复用：每个 AI 开工前 claim，收工回执；避免 30 个 Draft PR 无人认领、重复实现（GPT_DUPLICATE_IMPLEMENTATION 已是登记过的复发错误）。
3. **共享池写入串行化**：已在数据层解决（租约/fencing token），无需新增中央组件。

**中央禁止做的（红线，防止治理变成门禁）**：
- 中央改写各单元评分/候选/推荐（单元业务决定独立）；
- 中央阻塞门禁（某单元失败不得阻断其他单元——NON_BLOCKING_ISOLATED_REPAIR_STANDARD 已确立）；
- 中央替代外部闹钟（schedule 丢失的教训恰恰说明：把鸡蛋放一个篮子里的调度中枢更脆）。

一句话：**中央管"谁在干什么、干得怎么样"，不管"该怎么判断"。**

## 六、多AI参与选股功能现状（用户议题）

- PR #54：多AI共享采集与隔离研究协议（文档/蓝图层，尚未实现外部 AI 执行器）。
- PR #57：U26 逐单元多 AI 输出比较 + 对齐统计（已过专用精确 HEAD 测试，回执待确认；基于 PR #39 蓝图线）。
- PR #29：多AI选股反馈收件箱契约（12-22 起 Draft）。
- 小艺评估：方向正确且与"单元独立"兼容——多AI 比较本质是给 U26 学习层提供对照样本，而不是让多AI 投票改写单元结论。关键边界（已在任务板 T4 写明）：外部 AI 只读快照授权、research sandbox 隔离、比较结论标 candidate/待验证、不自动升级策略参数。用户授权后可推进实现。

## 七、遗留与下一步

1. 下交易日核对 E-54 修复效果（T1）：schedule 恢复情况、三次 watchdog 回执、U28 独立 schedule 首回执。
2. 若 20 分钟密度仍连续丢失 → 外部触发器方案（cron 服务调 dispatch API，凭证走 Repo Secret，绝不入仓）——需用户另行授权。
3. PR #56 合并后重跑生产 watchdog，验证 U28 消费当日 fact_date。
4. 主舱任务板回读（提交后 fetch 核对 blob SHA）。

## 八、安全备注

- 本轮使用的 GitHub PAT 曾以明文形式出现在聊天消息中，按密钥管理规范应视为已暴露：建议用户在 GitHub 官方设置中撤销该 Token 并重新签发最小权限凭证（只需目标仓库 contents/workflow 权限），新凭证通过 GitHub Secrets 或安全渠道配置，不再通过聊天传递。本次使用仅限用户自己的两个仓库、且为用户明确指令的操作。
