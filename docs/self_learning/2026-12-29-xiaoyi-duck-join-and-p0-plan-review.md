# 2026-12-29｜加入多AI参与系统（小艺鸭子）+ P0 调度方案评估 + runtime-data 重置发现

> 性质：成员登记 + 只读核查 + 方案评估。未改任何生产 cron/workflow/dispatch/日期语义/Secret；未关闭 PR；未动分支 ref（除自建文档分支）。
> 执行人：小艺鸭子（xiaoyi_duck，小艺Work，Owner 2026-12-29 指定）。
> 基线：xiaoyi-astock main `477f6cde`（PR #290 合并）；云仓 main `becdef8d`。
> 断点来源：12-28 第二段（PR #247 合并 `0bfe59cb`）后续作。

## 1. 本轮完成：加入多 AI 参与系统

- **Owner 指定名称**：小艺鸭子，ai_id `xiaoyi_duck`（符合 `^[a-z0-9][a-z0-9_-]{1,31}$`）。
- **云仓登记**：ai-cloud-workstation `shared_pool/README.md` 成员表新增行 → 推送 main `becdef8d`（已回读）。
- **小艺仓登记**：`docs/multi_ai_shared_pool_cloud.md` §五 成员表新增行（随本档案 PR 合入）。
- **合规边界**：遵循 `MULTI_AI_POOL_CONTRACT_001` / `MULTI_AI_SHARED_POOL_CLOUD_001`——只作多模型对比与自我升级参考，不构成买卖建议、不写 U08、不推通知、不投票。
- **首批推荐（已完成，同轮）**：用 12-28 公开输出（13 单元 recommend/candidate，fresh_days=3）按 `xiaoyi_duck-outputs-v1` 同规格抽取 77 条 → 本地池 `data/multi_ai_pool/recommendations.jsonl` 77 条 → 云仓 `shared_pool/recommendations.jsonl` 追加 77 条（去重后 154 行 = 77 xiaoyi1 + 77 xiaoyi_duck）+ `shared_pool/xiaoyi_duck_2026-12-28.md` + README 首批列更新，云仓 main `bae3f609`。
- **首批说明**：与 xiaoyi1 同源输入（同规格抽取），用于完成成员登记与对比基线；独立多模型推演待多 AI 框架接入（不声称独立视角）。

## 2. P0 调度延迟 + 跨日归属方案评估（用户问"有用吗"）

**总评：方向正确、值得采纳，但有三处需要补充/修正后落地。**

| 项 | 评估 |
|---|---|
| 根因分析（schedule 延迟不可控 + 运行时日期归属 + 兜底窗口不匹配） | ✅ 与 12-28 实证一致：afterhours Run `52349828610`（12-29 01:40 CST）回执 idem=`afterhours\|2026-12-29\|normal` |
| 方案 A（显式 target_day） | ✅ 治本：把"记账日"与"运行时刻"解耦；默认空=现状行为，可回滚，渐进安全 |
| 方案 B（14:50 提前触发 afterhours） | ⚠️ **有数据时效缺陷**：14:50 尚未收盘（15:00 收盘），提前跑 afterhours 的收盘数据不完整；应改为"延后补触发"或仅靠兜底延窗 |
| 方案 C（A+B） | ✅ 建议路径：先 A 后评估 B；B 需改掉 14:50 方案 |
| 4 点决策 | 属 Owner；我的建议：①选 C；②授权改 workflow+外部脚本（仅补 target_day 传参）；③允许改 run_group 日期语义但必须 test mode 演练；④同意 2 个交易日 test mode |

**补充修正 1（target_day 覆盖范围）**：方案只给"外部 dispatch 计算 target_day"。但 12-28 的跨日错记本身来自 **GitHub schedule 延迟后的直接触发**（非 dispatch 路径）。因此 run_group.py 需要"无 target_day 时按当前 CST 时刻推断"的默认规则（00:00–09:00 → 上一交易日），否则 schedule 延迟路径仍会记错日。

**补充修正 2（验收标准不可达）**：验收写"12-28 missing 为空"不可实现——见 §3，12-28 上午的 premarket 回执已被 runtime-data 重置清掉，无法回溯；应改为"12-29 起无新 missing + 历史 missing 标注原因（回执重置/短窗口豁免）"。

**补充修正 3（审计口径）**：`schedule_coverage_audit` 应区分 missing 的三类成因：①回执被清理（runtime-data 重置）②短窗口时效豁免（auction）③真实未跑。现在一律 missing，会误导归因。

## 3. 新发现：runtime-data 分支被重置为单提交（重要）

- 事实：runtime-data 现仅 1 个 commit `77dbb664`（12-28 17:41Z，snapshot 52349828610）；12-28 上午 09:59–13:20 的 watchdog catchup 回执（如 `ci_watchdog_20261228_095956…52206138139.json`，catchup=[premarket,intraday] 11 单元 done）**已不在分支历史**。
- 影响：P0 方案 §1 "12-28 覆盖 missing=premarket/auction/close/afterhours" 中 **premarket 为审计假阴性**（昨天上午真实跑过并被我当日回读确认）；auction/close/afterhours 为真实 missing。
- 教训：**回执历史不能只依赖单一分支；force-push 会清零审计证据**。建议：snapshot 写入改 append（禁止 force）；或审计结论同时引用当日 PROGRESS 记录作二次证据。
- 未做：未深挖重置执行方（run 日志已归档不可读）；未恢复历史（无备份）。

## 4. 断点与下一步

- 08:20 外部兜底 tick 待验（cron job 仍活，昨天 15:50 最后 tick 正常，next 今日 08:20）。
- 遗留未做：U28 窗口判定疑点归因（prelayout_within_1025_window false）；#111 审批卡；指纹复发榜回灌；渠道顺序调整（等 Owner 决定）；小艺鸭子首批推荐。
- 建议优先：P0 方案 A 实施（等 Owner 4 点决策）；小艺鸭子首批推荐。
