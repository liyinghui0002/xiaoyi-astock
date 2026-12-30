# 自我学习箱｜段 78：标注覆盖对账 + 多平台多线并发下的旧分支复核清理（2026-12-30）

> 规则：`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001` / `BRANCH_CLEANUP_RECHECK_001`。
> 承接 `RULE_TO_CALLSITE_CLOSURE_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、
> `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`、`INTERRUPT_RESUME_CHECKLIST_001`、V2 防重复开发。
> 本文按用户要求汇总本段**遇到的困难、解决思路、解决办法**，供后续断点续传直接复用。

## 一、本段做了什么

1. 按「旧分支复核无用后删除或标记好」对公开仓 92 个远程分支逐条复核：删除 37 个确定无用分支，保留标记 55 个 + 2 个受保护主干，全部登记 HEAD SHA 与恢复命令于 `docs/audit/2026-12-30-branch-cleanup-audit.md`。
2. 按「多平台多线，查明别的 AI 进程会不会干扰」做了并发干扰核查，并据此调整开工/合并策略。
3. 补齐一个真实只读缺口：段 77 只透传独立性分层标注，不校验标注覆盖的 ai_id 与本反馈包实际观测集合是否一致；扩展同一 `ci/multi_ai_daily_feedback.py`，新增 bounded 六态覆盖对账，不传新参数时旧契约逐字不变。

## 二、困难、思路、办法

| # | 困难 / 现象 | 解决思路 | 解决办法 |
|---|---|---|---|
| 1 | 多平台多线并发：其他 AI 窗口在核查期间创建并合并 #362（U30 P5，含 `PROGRESS.md`、`docs/blueprint.md`），随后又出现 U30 P6 分支，main 从 `c8a1e57` → `206bb13` → `5bbe0b1` | 不能假设 main 静止；开工/合并前实时回读，同文件冲突以「保留双方」为原则 | 每轮 `git fetch origin --prune` + `gh pr list` + 全量 PR/分支回读；功能分支从最新 main 拉出；合并前 `git merge origin/main` 刷新并复测；冲突解决保留双方段级内容，不覆盖协作者段落；不把刷新前 CI 冒充最终 HEAD 结论 |
| 2 | 删除远程分支可能误删其他 AI 进程正在使用的分支 | 先查「谁在用」再删：活跃分支清单、开放 PR、Actions headBranch、workflow 触发面、本地锁/进程 | 近 20 个 Actions run 的 headBranch 仅 4 个；除已合并 #361 分支外均不在删除集；全仓 36 个 workflow 无 `on: delete`；`ps` 无其他 agent 会话、两仓无 `.git/*.lock`；判定三条同时成立才删；分批 ≤10 且每批前核 SHA 与最新 open PR heads、删后回读验证 |
| 3 | 如何区分「已合并可删」与「squash/rebase 合并但 HEAD 不是 main 祖先」 | 不凭分支名/时间臆断，用祖先关系 + PR 关联双证据 | `git merge-base --is-ancestor` + `gh api pulls` 的 head.ref/merged_at；DIVERGED 且含独有提交的一律保留标记，写入台账并给出恢复命令，留待 Owner 逐条决策 |
| 4 | 台账首版表格行缺换行，Markdown 渲染成 `|...||...|` | 生成脚本统一行尾 | 重写生成脚本，所有表格行用 `add()` 统一追加 `\n`，重生成后逐段复核 |
| 5 | preflight 数字误判：以为 113 → 115，实际 `required_rule_markers_total=117` | preflight 的 total 是**两个列表各标记检查项之和**，每列表加 2 个标记 = 4 个新检查项 | 按实际回读 `117/117` 更正；新规则段写 117/117，段 77 历史回执保持 113/113 不追溯改写 |
| 6 | 批量数字替换误伤段 77 历史回执（113/113 → 115/115） | 历史回执是快照，不应被后续段落的批量替换改写 | 精确上下文定位段 77 的「调用入口与验证」行，恢复 `113/113`；后续改数字一律带上下文替换，不用全局替换 |
| 7 | 形状负例测试误把 `xiaoyi-1` 当作非法 ai_id，先红 | ai_id 合法性唯一语义源是 `core.multi_ai_pool.AI_ID_RE`，不能凭直觉 | 回读正则 `^[a-z0-9][a-z0-9_-]{1,31}$`：中间连字符合法、开头连字符非法；改用 `-xiaoyi1`，并把该偏差写入本学习箱 |
| 8 | 新增覆盖字段可能抬升证据等级或改变段 77 已合并契约 | 用「可选第 N 参数 + 不传逐字不变」范式，且对账字段不含 `state` | `_independence_coverage` 只返回 `coverage_*` / `observed_*` / `missing_*` / `extra_*` / `annotation_covers_observed`，不覆盖 `state`；`independence_bridge_section` 与 `build_feedback` 新增可选参数；`annotation_covers_observed=True` 只在完全匹配时成立，note 明确「不代表独立性已核验」 |
| 9 | 观测集合为 dict / 含非 str / 含非法 ai_id 时如何 fail closed | 形状校验与状态分层分离 | `_validate_observed_ai_ids` 只接受 list/tuple/set/frozenset 且全元素过 `AI_ID_RE`；非法即 `coverage_shape_invalid`，`observed_ai_ids=[]`、`annotation_covers_observed=False`，不影响桥接自身 state |
| 10 | 只给观测集合、不给标注时容易误产生新键 | 旧契约优先：无标注即无桥接节 | `build_feedback` 的条件表达式仍以 `independence_annotation is not None` 为唯一开关，观测参数在无标注时被忽略；CLI 帮助文本明确写明「no effect if --independence-annotation is omitted」 |
| 11 | Markdown 追加对账行可能破坏「五节 `##` 结构不变」 | 只在既有章节内追加 bullet | `to_markdown` 在「四、证据分层与运行事实」的 `if b:` 分支追加一行，不新增 `##`/`###`；测试断言五节 `##` 与无覆盖子标题 |

## 三、可复用范式

- **分支清理三条件**：HEAD 是 main 祖先 + 关联已合并 PR + 无开放 PR；二次独立复核；分批 ≤10；台账登记 SHA 与 `git push origin <SHA>:refs/heads/<name>` 恢复命令；关联开放 PR / `archive/quarantine/*` / 含独有提交一律保留标记。
- **并发干扰核查清单**：三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面、branch protection / rules、`ps` 与 `.git/*.lock`；同文件冲突「保留双方」；合并前刷新分支并复测。
- **规则到调用点闭环**：段 76 分层 → 段 77 桥接进反馈包 → 段 78 覆盖对账；每一步只扩展唯一入口，不新建平行入口，不重复解析共享池/对比报告。
- **证据纪律**：`counts_are_consensus_evidence` / `independence_verified` / `outcome_verified` / `asserts_performance` 恒 False，`non_gate` 恒 True；「覆盖一致」≠「独立性已核验」；同源抽取不得混算独立共识。

## 四、边界

未部署、未启用触发器、未改 cron/Secret/Runner/通知/交易/生产调度、未开放外部 AI 写入或身份认证、未发送真实通知；未写共享池 JSONL / U26 意见账本 / runtime-data；未改 `core/multi_ai_pool.py` schema、未新增 B/C 类字段、未追溯改写 154 条历史记录；删除已合并分支不构成部署或生产变更。回写云仓仍须 Owner 授权审核，私仓无 Actions 额度、不宣称私仓运行或验收。

## 五、实测数字复核补记

- 首轮新测试 65 项：55 项先绿，9 项接线守卫先红后绿，1 项形状负例因 `AI_ID_RE` 理解偏差先红后绿（非 56/9）。
- 真实 154 条快照实测：段 76 结果 declared=['xiaoyi1','xiaoyi_duck']，故观测集合 `xiaoyi1,xiaoyi_duck` 是**覆盖匹配**，不是 mismatch；不匹配用例为 `xiaoyi1,other_ai`（missing=['other_ai']，extra=['xiaoyi_duck']）。PROGRESS 与 §45.25 首稿曾误写为「`xiaoyi1,xiaoyi_duck` 得 mismatch」，按实测回读已更正——**文档结论必须跟随真实 CLI 输出，不能沿用 fixture 直觉**。
- preflight 实际 117/117（非 115/115）；全量 1702 tests OK；CI paths 179；manifest 29/0/2；依赖审计 32 units。并发窗口 main 在核查期间由 `c8a1e57` → `206bb13` → `5bbe0b1` → `8ec2e37`，每段均回读不假设静止。
