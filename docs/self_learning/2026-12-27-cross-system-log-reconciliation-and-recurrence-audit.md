# 2026-12-27｜跨系统日志复盘、重复错误根因与自学习迭代

- 审计时间范围：2026-12-26 00:00 至 2026-12-27 08:10（Asia/Shanghai）。
- 适用范围：GPT全局自我治理、小艺选股业务系统、Library、xiaoyi-astock、ai-cloud-workstation及可访问的CI/Job日志。
- 性质：治理/学习文档，不是生产代码修复，不是自动hook部署证明。

## 1. 检索范围和证据限制

本次已检索并回读：
1. Library中的权威规则、版本映射、全局状态对账、V2执行补充和框架复核资料。
2. 可访问的历史对话/个人上下文摘要。
3. GitHub实时仓库状态、main提交、PR/Issue、changed files、精确HEAD/CI元数据。
4. 小艺PR #164的最终Job步骤和原始Job日志；PR #161两仓库分支状态；云仓PR #161涉及的GPT治理文件。

**完整性限制**：当前可用接口没有提供2026-12-26至27所有GPT聊天的完整原始逐条导出。因此本次聊天侧证据为可访问上下文/摘要，不宣称完整聊天原文全量读取。Library搜索结果和GitHub状态分别记账，不互相替代。未来如有新的可访问日志来源，应追加检索，不覆盖本次边界说明。

## 2. 当前已核实状态

- 小艺main当前HEAD：24ed8d55eb4daf684818823914f8f654d7fe1cf0；这是PR #160合并提交，U14市场广度与分钟历史隔离适配器进入main。
- PR #164：HEAD e28441f200305ade6b0c71d183f3d8a2340bea47；Run 52023990659 / Job 160854626754 SUCCESS，504 tests / OK；manifest 28 units、0 errors、19 warnings。PR仍Open、未合并。
- PR #164仅保留U01/U02/U04在同日证据缺失时的pending/unverified观察，不评分、不晋升、不发布；U08排除。
- 小艺PR #161是PROGRESS/ERRORS文档同步候选，基于main 24ed8d55...；本轮将本学习记录和状态校正追加到该分支，仍未合并。
- 云仓PR #161是GPT全局治理规则候选，新增跨系统日志/状态新鲜度规则并更新8份文件；仍未合并。
- 云仓PR #162是任务板/跨平台campaign board/append-only claim ledger同步候选；仍未合并。active-task-index仍明确inventory_complete=false，不能描述为自动刷新完成。
- U14适配器虽已进入main，仍default-off；来源可用时间、分钟数据日期和量额单位等存在UNKNOWN/PARTIAL，生产自然运行未验证。

## 3. 重复错误与根因

### 3.1 旧状态快照覆盖了新主线事实
- 表现：Library旧版本映射仍记录PR #160未合并；GitHub实时main已经合并PR #160。
- 根因：快照未绑定强制as_of时间，也没有在main推进后强制刷新所有依赖状态。
- 影响：可能重复等待已完成事项、误报PR状态、重复安排任务。
- 防复发：每条状态绑定仓库/ref/SHA/as_of；main推进后重新读取PR head/base/compare/changed files和CI。

### 3.2 陈旧父线被误当成可直接整合的功能
- 表现：PR #42及堆叠子PR相对当前main约落后720 commits；其中大部分能力已被新主线替代，但仍有少量行为缺口。
- 根因：按PR整体、ahead数量或文件名判断，而不是按目标行为、字段、Blob、测试和运行证据拆分。
- 纠正：不整体合并旧PR；只将仍缺失的U01/U02/U04 watchlist fallback行为选择性移植至PR #164。
- 防复发：旧分支先做功能级五态对照；只提取真实缺口，保留原分支历史。

### 3.3 同一契约在不同单元连续漏测
- 表现：PR #164先后在U01、U02、U04发现pending生命周期箱缺失；前一轮修复后，下一单元才暴露同类缺口。
- 根因：测试只覆盖新增fallback分支，没有覆盖所有正常、partial、insufficient_data和无数据返回路径。
- 纠正：所有返回路径显式提供pending键，即使没有项目也返回空数组；最终HEAD完整测试504/504通过。
- 防复发：对unit lifecycle box建立共享契约测试，逐个覆盖每个返回路径；最终精确HEAD必须跑完整相关测试。

### 3.4 把不同失败层混为一类
- 表现：Runner前置失败、SHA校验失败、测试fixture错误、源码逻辑错误、真实数据源失败和生产自然运行缺失，容易被笼统称为“测试失败”。
- 根因：只看workflow最终状态，没有先读Job steps、实际checkout SHA和原始日志。
- 防复发：先分类失败层；成功CI只证明精确SHA；最终修复在最终HEAD重跑完整相关测试。

### 3.5 自学习写入与实际调用入口脱节
- 表现：经验可能已存在于记忆/文档，但启动时未读取；规则写入仓库后容易被误认为已自动执行。
- 根因：把资料库/云仓当成自动hook，缺少明确启动调用和实际轨迹验证。
- 防复发：GPT全局规则、学习索引、启动入口互相引用；每次执行以工具轨迹验证调用；无hook证据时明确标注“文档已接入，自动触发未验证”。

### 3.6 跨系统同步状态被混写
- 表现：GPT本地Library、云仓main、云仓PR分支、小艺main、小艺PR、runtime-data被描述成一个状态。
- 根因：没有独立维护各端HEAD、文件Blob和同步时间。
- 防复发：每端分别记录；一端更新不代表其他端更新；文档候选不等于main合并，CI不等于生产。

## 4. 已及时纠正的事项

| 项目 | 已纠正内容 | 当前证据状态 |
|---|---|---|
| PR #160 | U14市场广度/分钟历史隔离适配器进入main | main merge SHA 24ed8d55...；生产接线/真实数据仍待验证 |
| PR #164 | U01/U02/U04 pending lifecycle contract逐轮修复 | 最终HEAD Run 52023990659 / Job 160854626754，504 tests / OK；PR未合并 |
| E-152 | 识别720-commit旧父线风险并选择性提取 | 旧PR不整体合并；PR #164保留缺失行为 |
| E-153 | 补齐U01/U02/U04空pending返回契约 | 最终HEAD完整测试通过 |
| E-154 | 区分BaoStock停牌量额空字符串、数值0与价格形态 | 样本探针修正；数据授权/PIT仍UNKNOWN |
| 云仓PR #161 | GPT连续任务规则已有S7.12；本轮新增跨系统审计S7.13及8份治理文件 | 分支已写入并回读，Open未合并 |
| 小艺PR #161 | 更新当前main状态、错误/进度复盘 | 分支已写入并回读，Open未合并 |

以上已存在的E-152/E-153/E-154保留原编号，不重复登记新故障编号。

## 5. 可以长期避免与不能承诺永久消除的部分

### 可在可控工作流中机械化防止
- 状态没有as_of/仓库/ref/SHA，不允许标为当前状态。
- 没有检查分页/游标是否耗尽，不允许称该来源全量。
- 未查当前main和PR compare，不创建同目标新分支/PR。
- 共享文件没有唯一owner，不并行写入。
- 最终HEAD没有完整相关测试，不得以多轮局部通过相加验收。
- 没有读取Job日志/实际checkout SHA，不得判断CI失败根因。
- 未回读规则和启动入口，不得标记文档同步完成。
- 没有生产自然回执，不得把沙箱测试说成生产可用。

### 不能靠规则保证永久消除
- 平台未开放的完整聊天原文或外部系统日志。
- 其他窗口/协作者在未知时间内的并发操作。
- 外部数据源、Runner、GitHub服务的临时故障。
- 需要Owner审批、设备、凭据或真实生产环境才能验证的事项。
- 模型每轮必然自动读取文档的底层平台hook；当前没有此类自动hook证据。

遇到上述不可控项必须标UNKNOWN/partial并安排复查，不得用推断填补。

## 6. 本次迭代升级内容

### GPT全局系统
云仓PR #161新增规则CROSS_SYSTEM_LOG_RECONCILIATION_001，写入：
- AI_SELF_GOVERNANCE.md
- GPT_SELF_LEARNING_INDEX.md
- ERROR_BOX.md
- FAILURE_INDEX.md
- SUCCESS_CASES.md
- AI_WORK_METHOD.md
- USER_GLOBAL_RULES.md
- GPT_START_HERE.md（S7.13调用入口）

### 小艺选股系统
- 本学习记录加入docs/self_learning。
- PR #161的PROGRESS同步加入审计范围、根因、防复发和当前状态分类。
- E-152/E-153/E-154保留既有编号和证据，不重复制造同类错误记录。
- 不改变资金评分、策略阈值、Cron、Secret、Runner权限、真实通知、U08私有数据或交易行为。

## 7. 验收与未完成项

- GPT云仓：8份文件逐份回读，新增规则标记均存在；PR #161 Open/未合并。文档级回读通过，未声称代码CI或自动hook通过。
- 小艺：本学习文档和PROGRESS已写入PR #161分支并回读；PR #161 Open/未合并。文档级回读通过。
- PR #164：最终精确HEAD沙箱CI 504 tests / OK；未合并，生产/真实环境未验证。
- 云仓PR #162：任务板和认领账本候选Open/未合并；active-task-index仍非完整自动刷新。
- 后续验证：下一次跨窗口/多PR复杂任务，按S7.13和本规则检查真实工具轨迹；若未调用，继续登记执行偏差，不得仅凭文档存在认定有效。

## 8. 安全边界
不自动合并PR；不修改生产Cron/Secret/Runner权限/策略阈值；不启用真实通知；不访问U08私有持仓；不执行交易。只读审计、文档更新和隔离CI证据不能替代生产验收。


## 10. 2026-12-27 10:25 +08｜最新main与重复任务关闭复核

- 当前main已推进至 `2084dea604903b8ec1bf09db2d1454802ff68d28`。PR #166于`e4c4386d1572001129fe719a1cc78ca403334014`合入；PR #167于`af884cea6c672e47eb371fe3017109418b3f605e`合入；PR #173把U01/U02/U04 fallback刷新到当前main并合入。
- PR #173精确HEAD `c82d2de289bfd4a9f396bdacc5537a9bf7bb276e`，Run `52043867541` / Job `160918715465` SUCCESS，524 tests / OK，manifest 28 units / 0 errors / 19 warnings。该回执是CI/沙箱，不证明生产自然运行。
- 旧PR #171、#164均已关闭且未合并；#171旧HEAD相对合入前main已behind4，#164旧线behind10，均不得继续从旧分支开发。Issue #170已更新为当前main基线。
- 旧PR #169文档候选相对新main diverged 18 ahead / 4 behind，仍Open；其文档内容将由独立当前main治理分支选择性转移，不能把旧分支状态当main。
- 本轮未读取新runtime-data快照；自然schedule、周末global_collect业务回执保持UNKNOWN。本轮只对指定PR/Run做核验，不宣称全量Actions分页完成。

## 11. 总结必须接入真实调用入口（XIAOYI_FULL_MODE_PREFLIGHT_001）

- 本轮将“逐Run读取Job steps/日志、PR以实时main compare、Issue checkbox动态去重、全量审计范围记录”写入AGENTS和启动自检。
- 新增本地CLI `python ci/xiaoyi_full_mode_preflight.py --root .`，校验权威规则文件和关键标记，并输出branch/head/dirty信息；明确不联网、不读取runtime-data、不证明生产状态。
- 新增单元测试 `tests/test_xiaoyi_full_mode_preflight.py`，并计划将CLI接入现有只读CI workflow。此规则只有在当前候选PR合并且最终HEAD CI回读通过后，才可称“仓库调用入口已接入”；没有平台自动Hook证据时仍需每次由执行助手调用。


## 12. 2026-12-27 10:30 +08｜规则到实际调用入口验收回执

- PR #176已合入main `7bb81f5761437f34154cb35393774dd1c4b1423b`。旧PR #169关闭未合并；分析/学习内容由#176基于最新main选择性转移并落库。
- `XIAOYI_FULL_MODE_PREFLIGHT_001`已进入AGENTS、启动自检、CLI、单测和现有只读CI入口。调用命令：`python ci/xiaoyi_full_mode_preflight.py --root .`。
- Run `52044400030` / Job `160920466749`在精确PR HEAD `10739c097ad5df0af0919d9139b16d27dc31504e`成功：CLI status=pass、缺失文件/标记均为空、expected_pr_head_sha与PR HEAD一致；528 tests / OK；manifest 28/0/19。
- 此为本地治理preflight+CI/沙箱证据，不访问GitHub、不读取runtime-data、不证明生产自然运行。ChatGPT本轮没有本地checkout，因此是通过Job日志回读CLI实际输出，不宣称本地执行。平台自动Hook仍未证明。
- 以后复盘遵循“总结→规则ID→权威规则/学习文档→CLI/CI或真实调用入口→最终HEAD测试→Job日志回读”。任何一个环节缺失都必须标出未完成状态。
