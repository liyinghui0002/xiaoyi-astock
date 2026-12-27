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


## 9. 2026-12-27 10:10 +08｜后续原始Run复核与当前main状态校准

本节追加，不覆盖前文08:10时点的历史状态。前文main 24ed8d55、PR #164 504 tests等均保留为当时证据，不再代表当前main。

### 9.1 最新主线
- PR #168历史fingerprint回填已合入；当前小艺main为 `5e7c518b9464ca661b50f5e9b52fa166c8d74299`，48/48历史E编号覆盖已进入main。
- PR #171从0f9da旧main选择性移植#164的U01/U02/U04 fallback，HEAD `27c2a24f7ae4da4f872a08e1ee43e157edea2c30`，相对当前main ahead 1 / behind 1；旧HEAD Run `52040013133` / Job `160906291647` SUCCESS，504 tests / OK。刷新到5e7c后仍需重验。
- PR #164旧分支相对当前main ahead 4 / behind 8，已有#171替代候选；未合并、未关闭，待#171刷新/Review后再决定superseded。
- PR #166相对当前main ahead 5 / behind 2；旧HEAD 498 tests / OK，当前测试断言已精确。PR #167 ahead 9 / behind 2；旧HEAD双workflow 506 tests / OK。两者都需刷新基线并对新HEAD重验。
- PR #169文档候选HEAD `0c6650ee1578717a561573581ec4be5822ad9865`，相对当前main ahead 8 / behind 1；包含分析、自我学习防复发和deployment文档cron修正，未合并。
- `docs/deployment.md`中的watchdog cron说明已在PR #169分支改为 `7,27,47 * * * 1-5`；生产workflow与schedule_registry未改。

### 9.2 指定失败Run逐项根因纠正
- Run `52023601037` / Job `160853387740`：实际checkout `24ed8d55eb4daf684818823914f8f654d7fe1cf0`；扫描器added=16，SZSE连接重置被记录；随后 `git add data/calendar/announcement_watch.json`因忽略目录规则失败。
- Run `51997485455` / Job `160769629702`：实际checkout `d810583ee42e29bfe7bc24710670941704ff9e7a`；扫描步骤出现 `ModuleNotFoundError: No module named 'core'`，持久化步骤skipped，没有执行git add。
- 两次Run根因不同；原诊断若将它们统一描述为“S Z S E网络错误+git add失败”应予纠正。
- PR #167的Run `52036904494` / Job `160896375675`与Run `52036904481` / Job `160896376010`均因同一个测试fixture缺少phase/trade_day而在`_finish()`触发KeyError；补齐fixture后的Run `52037200372`、`52037200376`在最终旧HEAD均506 tests / OK。该失败属于测试契约，不是已证实生产逻辑缺陷。

### 9.3 本轮证据覆盖限制
- 本轮直接读取指定Run的Job steps/原始日志、相关PR文件/patch、Issue #170和main...head compare；未重新分页全部195条Actions Run，未重新读取runtime-data新快照，未核实所有其他窗口/Agent heartbeat。
- 因此本轮结论是重点Run/PR复核，不是全量Actions审计；runtime-data生产自然运行状态继续UNKNOWN。
- 新增防复发规则必须在每轮任务由助手主动执行；本仓文档和记忆不是平台自动hook，未证明自动加载。


## 10. PR #169当前精确HEAD CI回执（2026-12-27 10:11 +08）

- 当前PR #169 HEAD：`8b4cfab95460061fa15e82e2cf85c3e4664fc245`；Run `52042623967` / Job `160914666525` SUCCESS。
- 原始Job日志：`Ran 501 tests in 1.332s`，`OK`；manifest `units=28 errors=0 warnings=19`。这是该精确HEAD的完整仓库CI/沙箱证据，不是生产自然运行证明。
- PR #169仍Open/未合并；相对当前main `5e7c518b9464ca661b50f5e9b52fa166c8d74299` ahead 12 / behind 1，mergeable=true。文档分支尚未同步main；合入前仍需Owner Review和基线刷新。
- 本次CI通过不替代runtime-data新快照、自然schedule、周末global_collect业务回执或真实生产验证。


## 10. PR #169最新精确HEAD回执（2026-12-27 10:12 +08）

- 当前PR #169 HEAD `a2f1a573c16733ed46c36aeea41d3c9c6e49386b`；Run `52042854296` / Job `160915420538` SUCCESS，501 tests / OK，manifest 28 units / 0 errors / 19 warnings。
- 该PR仍Open/未合并，当前main为 `5e7c518b9464ca661b50f5e9b52fa166c8d74299`，ahead 15 / behind 1。该回执不证明生产自然运行或runtime-data更新。



## 2026-12-27 10:25 +08｜当前主线状态校准（PR169刷新候选）

- 小艺main现为 `e4c4386d1572001129fe719a1cc78ca403334014`；PR #166公告监测隔离/精确持久化已合并，merge commit同为该SHA。旧HEAD Run `52036296067` / Job `160894417640`为498 tests / OK；仅证明合并前精确HEAD沙箱CI通过，生产自然schedule仍待观察。
- PR #167组级幂等已合并，merge commit `af884cea6c672e47eb371fe3017109418b3f605e`。旧HEAD两条workflow均506 tests / OK；main回读三个变更文件Blob与审查HEAD一致。合并后push/natural schedule回执尚未返回。
- PR #171旧父线已关闭并由当前主线替代PR #172承接。PR #172 HEAD `ff7c85ef486bef48d8d8534fd5499d8e17c4dfaa`，相对main 2 ahead / 0 behind；Run `52043777242` / Job `160918415331` SUCCESS，524 tests / OK，manifest 28 units / 0 errors / 19 warnings；PR事件Run `52043866430`当时queued，需以最终回执再决定合并。
- PR #165/#168的fingerprint字典及48/48历史E编号映射已进入main；云仓侧ledger bridge schema已由云仓PR #171合入，但map自动导入/周报调度仍是独立任务。
- runtime-data本轮未重新读取；生产自然运行、周末global_collect业务回执仍UNKNOWN。没有改生产Cron、Secret、Runner权限、策略阈值、真实通知或U08私有数据。



## 2026-12-27 10:27 +08｜主线重复合入与最终状态校准

- 当前main已推进至 `2084dea604903b8ec1bf09db2d1454802ff68d28`。该单父提交将U01/U02/U04 pending/unverified fallback带入main；对比确认三个unit文件、三个新增测试和U28契约测试共7个Blob与旧PR #172精确HEAD完全相同，main workflow也含全部6条fallback路径。
- 旧PR #171已关闭为superseded；current-main PR #172因main已含相同7个文件及6条workflow路径，也关闭为superseded，避免重复合并。PR #172精确HEAD Run `52043777242`通过524 tests / OK，manifest 28/0/19；但main commit `2084dea6`的post-merge CI尚无回执，必须保留待验证。
- PR #166公告监测修复与PR #167组级幂等已合并到main；前者旧精确HEAD 498 tests / OK，后者旧精确HEAD双workflow各506 tests / OK。合并后自然schedule/真实市场环境仍未验证。
- PR #169旧文档分支已被current-main文档候选替代；本分支为PR #174的再次刷新，当前main 2084已包含fallback能力。云仓侧PR #174周报生成器、PR #175显式map导入器仍为候选，均未自动调度或跨仓抓取。
- runtime-data本轮未重新读取；周末global_collect真实业务回执和生产自然运行状态仍UNKNOWN。没有修改生产Cron、Secret、Runner权限、策略阈值、真实通知或U08私有数据。
