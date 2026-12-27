# 2026-12-27｜助手执行偏差复盘与防复发规则

> 性质：只读执行审计与自我学习补充；本文件随 PR #169 提交，尚未进入 main。它不是自动hook部署证明。
> 复核基线：xiaoyi-astock main `0f9da6ea39b252ec0fca95bf5d5c8eed6d86e893`；PR #169 head `3050ee651c9e5e11f060d0e6dd9c0678280bcd1d`（写入前基线）。
> 时间：2026-12-27 Asia/Shanghai。只读核验指定PR/Issue/Run/Job及权威文件；没有对195条Actions Run做本轮全量重新分页，因此该总数仍引用原诊断，不冒充本轮独立复核。

## 1. 本轮新增核验证据与原诊断纠正

### 1.1 两个失败Run不是同一个根因

| Run / Job | 实际checkout SHA | 实际失败步骤 | 已核实根因 |
|---|---|---|---|
| 52023601037 / 160853387740 | `24ed8d55eb4daf684818823914f8f654d7fe1cf0` | `Persist newly discovered announcement candidates` | 扫描器成功返回 added=16；SZSE连接重置被记录；随后 `git add data/calendar/announcement_watch.json` 因忽略目录规则失败。 |
| 51997485455 / 160769629702 | `d810583ee42e29bfe7bc24710670941704ff9e7a` | `Scan official exchange announcement indexes` | `ModuleNotFoundError: No module named 'core'`；持久化步骤 skipped，未发生 git add 失败。 |

因此原分析把两次Run统一描述为“SZSE网络故障 + git add失败”不准确。前者是来源降级/持久化路径问题；后者是直接执行脚本的导入路径问题。两者必须分别保留fingerprint、修复和回归证据，不得合并根因。

### 1.2 #166 当前测试断言已是精确匹配

- 当前PR #166 HEAD：`5a1d4758f590151fb0625dc53dc3f45b78579432`。
- `tests/test_calendar_watch.py` 当前断言先提取所有以 `git add -f ` 开头的整行，再与唯一白名单命令列表精确比较；不是旧诊断中提到的宽子串 `'git add -f data/' not in text`。
- 精确HEAD Run `52036296067`（U28 pre-layout research tests）SUCCESS，498 tests / OK（按PR记录及Run关联）。
- 因此 Issue #170 中“修复#166过宽子串断言”的子项已被当前PR内容替代；但PR仍需刷新基线、复核完整受影响CI并Review，不能据此称整个#166已完成或已上线。

### 1.3 候选PR相对当前main已发生漂移

以 main `0f9da6ea39b252ec0fca95bf5d5c8eed6d86e893` 为base重新compare：

| PR | HEAD | ahead / behind | 结论 |
|---|---|---:|---|
| #164 | `e28441f200305ade6b0c71d183f3d8a2340bea47` | 4 / 7，diverged | 旧base为24ed8d55；需先刷新到当前main，再对新HEAD重跑测试。 |
| #166 | `5a1d4758f590151fb0625dc53dc3f45b78579432` | 5 / 1，diverged | 旧base为08df851e；当前测试断言已精确，但不能跳过基线刷新。 |
| #167 | `953f373633729ea9b42d203c539a4c8f5b27c788` | 9 / 1，diverged | 旧base为08df851e；两个旧HEAD CI均成功，但刷新后必须对新HEAD重验。 |
| #169 | `3050ee651c9e5e11f060d0e6dd9c0678280bcd1d` | 1 / 0 | 文档PR与当前main同基线，可继续文档Review。 |

#164旧记录中的“behind=0”是相对于当时的24ed8d55，不是相对于当前main。#166/#167旧HEAD的绿色CI也不能自动成为刷新后HEAD的验收证据。三个PR当前均未合并；本轮未执行合并。

### 1.4 运行架构文档存在过期字段

- main 的 `.github/workflows/scheduled-run.yml` 当前watchdog cron为 `7,27,47 * * * 1-5`。
- main 的 `ci/schedule_registry.py` 同步登记该cron，并保留旧cron alias。
- `docs/deployment.md` 仍写 `7 * * * 1-5`。
- 这是状态文档漂移，不代表本轮修改生产cron。应单独登记文档修正任务；不能为修正文档而改生产配置。

### 1.5 本轮审计范围限制

本轮直接回读了AGENTS、自检入口、PROGRESS、ERRORS、蓝图、跨仓架构、部署说明、指纹字典、回执规则、跨系统审计、PR #164/#166/#167/#169、Issue #170，以及Run 52023601037和51997485455的Job steps/原始日志。没有本轮全量遍历195条Actions Run、没有读取runtime-data分支的新快照，也没有读取所有其他协作者/窗口的实时heartbeat。此类状态继续标UNKNOWN/引用既有审计，不声称本轮全量验证。

## 2. 为什么助手此前会反复犯错

本轮能够从原始日志和当前PR compare发现上述差异，说明问题不在于缺少规则文本，而在于执行时没有稳定落实以下动作：

1. **把历史摘要当成当前事实**：没有每次绑定仓库、ref、SHA、as_of并重新回读；旧main/旧PR base继续沿用。
2. **只看Run结论、不读Job日志**：把同为failure的Run合并成同一根因，漏掉实际checkout SHA、失败步骤和后续步骤是否执行。
3. **只看PR描述、不核对文件与patch**：Issue任务卡仍要求修复一个已在PR当前HEAD修正的断言。
4. **把旧HEAD绿色当成当前候选可合并**：未对当前main重新compare，遗漏#164 behind=7、#166/#167 behind=1。
5. **把文档规则当作自动触发**：规则写入、记忆或Library可供检索，但不等于平台每轮自动读取；必须用当轮工具轨迹证明实际调用。
6. **把全量审计结论复述成自己已全量验证**：未耗尽分页、未读取全部Run/Job或runtime-data时，仍可能使用“全部/全量”措辞。

因此，之前反复出错的直接原因是执行纪律与证据链不完整，而不是用户没有提供规则。助手必须承担“没有按已存在规则逐项调用和核验”的责任，不能再要求用户重复提醒。

## 3. 新增强制执行规则：RUN_PR_EVIDENCE_RECONCILIATION_001

适用于每次小艺项目续接、测试失败分析、PR/Issue审查、跨窗口协作及状态同步。

### A. 每个失败Run的最小证据卡

必须记录：
- workflow、run_id、job_id、event、created_at；
- 事件SHA、实际checkout SHA、目标PR head SHA；
- Job每一步的状态，实际失败步骤；
- 原始日志中的首个根因证据及后续步骤是否执行；
- 失败层分类：平台调度未触发、外部来源不可用、来源处理/契约错误、持久化错误、测试fixture/断言错误、业务逻辑错误；
- 是否被后续HEAD修复、修复HEAD、精确回归Run/Job；
- 生产自然运行是否验证，缺失则UNKNOWN。

同一workflow failure不得直接归并同一根因；必须逐Run/Job核对checkout SHA和失败步骤。

### B. 每个PR的当前基线卡

合并或Review前必须读取PR当前head_sha、base_sha、base分支最新HEAD、changed filenames、patch、Review threads和精确HEAD CI；并执行 current_main...pr_head compare。

- ahead/behind必须相对于当前main计算，不能沿用PR创建时或旧评论中的数字。
- behind>0或diverged时，标记needs_refresh；刷新后必须重新核验文件差异和精确HEAD CI。
- 旧HEAD CI只作为历史证据；新HEAD必须有对应CI。
- PR body、Issue任务卡、测试文件当前内容三者不一致时，以实际文件/HEAD为准并更新任务状态。
- 不因mergeable=false/true单字段推断安全；必须检查冲突、依赖、生产边界和Owner Review。

### C. 任务卡动态去重

每次执行Issue任务前：
1. 回读Issue正文、评论、关联PR和当前文件。
2. 对每个checkbox标记：未开始、进行中、已实现待验证、精确HEAD测试通过、已合并、生产验证、已被替代。
3. 已在当前PR实现的子项不得继续重复派发；但测试通过、PR未合并、生产未验证必须分别标注。
4. 等待Review/CI/外部回执时登记next_check与fallback_route，继续其他READY任务。
5. 共享文件单写者；写前读取Blob SHA，写后回读内容和新SHA。

### D. 全量审计的诚实边界

- “全量”必须有来源列表、时间窗、查询条件、数量、分页耗尽证据和不可访问范围。
- 只读取若干代表Run时称“抽样/重点Run复核”，不得复述成全部日志已核验。
- runtime-data、GitHub Actions、聊天/Library、其他仓库和协作者heartbeat分别记账，不能互相代替。
- 状态必须绑定 `repository + ref + SHA + as_of`；缺失数据写UNKNOWN，不推断补齐。

### E. 生产和安全边界

- schedule未触发与业务执行失败分开；平台事件缺失不能记为业务单元失败。
- 单源网络不可用应按已验证契约隔离；处理/契约错误仍保留失败信号。
- 文档中的cron必须与实际workflow/SCHEDULE_MAP对账；文档修正不得隐式修改生产cron。
- 不读取/回显/落盘PAT或Secret；已在聊天明文暴露的PAT按已泄露处理，由Owner撤销轮换。
- 不擅自合并PR，不改生产cron、Runner权限、Secret、策略阈值、真实通知或U08私有数据。

## 4. 实际调用入口与生效状态

- 小艺当前权威入口为 `AGENTS.md` + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md`；自检要求在每次续接读取规则、蓝图、进度、错误、PR/Issue/CI/生产回执。
- 本文件先进入PR #169分支，**尚未进入main**；因此不能声称已在所有后续对话自动生效。
- 现有启动自检文档已有跨系统审计入口和PR/HEAD/Run核验要求；本次新增的细化规则需在Owner Review/合并后再回读main，并在下一次真实续接中验证工具轨迹。
- 文档不是平台自动hook。若平台没有自动读取机制，必须在每次项目任务启动时由助手主动读取入口；不得用记忆代替仓库读取。

## 5. 本轮状态

- 已读取并核验：指定权威文件、PR/Issue、两个失败Run的原始日志与Job步骤、四个PR相对当前main的compare。
- 已纠正：Run 51997485455根因分类；#166断言任务卡过期；#164/#166/#167基线漂移；deployment文档watchdog cron过期。
- 已执行：本文件作为文档候选写入PR #169分支；后续需回读Blob、PR head和CI。
- 未执行：未修改任何业务代码/测试代码/生产workflow；未合并PR；未修改cron、Secret、Runner权限、策略阈值、通知或U08；未全量遍历195条Actions Run；未读取新的runtime-data快照；未验证真实生产运行。
- 下次检查点：PR #169 Review后回读main；#164/#166/#167各自刷新到当前main后，对新HEAD重跑完整相关CI；下一次自然schedule检查global_collect与业务组回执。



## 8. 主线再次推进后的最新状态校准（2026-12-27 09:59 +08）

本节覆盖并替代前文以 `0f9da6ea39b252ec0fca95bf5d5c8eed6d86e893` 为“当前main”的状态判断。再次读取GitHub后，确认PR #168已合入，当前main已推进至 `5e7c518b9464ca661b50f5e9b52fa166c8d74299`。前文0f9da6ea仅保留为历史复核基线。

| PR | HEAD | 相对当前main ahead / behind | 最新处理判断 |
|---|---|---:|---|
| #164 | `e28441f200305ade6b0c71d183f3d8a2340bea47` | 4 / 8 | 已有选择性替代分支#171；旧PR不再直接推进/合并，待#171刷新验证后再标记superseded。 |
| #166 | `5a1d4758f590151fb0625dc53dc3f45b78579432` | 5 / 2 | 当前断言精确、旧HEAD 498 tests通过；仍需刷新到5e7c并对新HEAD重验。 |
| #167 | `953f373633729ea9b42d203c539a4c8f5b27c788` | 9 / 2 | 旧HEAD双workflow 506 tests通过；仍需刷新到5e7c并对新HEAD重验。 |
| #171 | `27c2a24f7ae4da4f872a08e1ee43e157edea2c30` | 1 / 1 | 从0f9da选择性移植#164的U01/U02/U04功能；Run `52040013133` / Job `160906291647` SUCCESS，504 tests / OK；仍落后当前main 1个提交，需刷新重验。 |
| #169 | `689ab7e538f74f819ab774711eba495255fd051a` | 3 / 1 | 纯文档PR；无PR workflow run。当前文档已补入最新状态，但分支仍落后main 1个提交，Review/合并前需同步基线。 |

- PR #168已合入main，历史指纹map 48/48覆盖和validator进入main；该能力不再作为未合并候选。
- #171是#164的选择性clean-main替代，不是#164已合并；#171当前只证明旧HEAD的504项测试通过，不证明5e7c基线下验证通过。
- #166/#167与#171均不得使用旧HEAD绿色回执冒充当前main基线验收；需在新HEAD重新跑相关CI。
- runtime-data本轮未重新读取；4cd9959a仍只是原诊断快照，生产自然运行仍UNKNOWN/待回执。
- 本次状态更新没有合并PR、没有修改代码或生产配置。


## 9. 部署说明漂移已做文档修正（2026-12-27 10:10 +08）

- 已在本PR分支 `docs/deployment.md` 将旧的watchdog cron说明 `7 * * * 1-5` 更新为当前main workflow与schedule registry一致的 `7,27,47 * * * 1-5`，并注明schedule仍可能延迟/丢弃，不承诺绝对可靠。
- 只修改部署说明文档；没有修改 `.github/workflows/scheduled-run.yml`、`ci/schedule_registry.py`、生产cron或任何运行配置。
- 回读确认新文档Blob `c2e1b8089433f2608d8aadc048fdca77a4f62156`包含新cron。PR #169当前HEAD `1de87de43e67ab04333f4f0b363b196b6bc2470e`，相对最新main ahead 6 / behind 1；仍需Review前同步基线。


## 12. 2026-12-27 10:28 +08｜当前main推进后的状态校准

- 当前main已从旧审计基线推进至 `2084dea604903b8ec1bf09db2d1454802ff68d28`。
- #166公告监测与#167组级幂等已合并；#173把U01/U02/U04 pending fallback刷新到当前main并合并，精确HEAD 524 tests / OK。#164/#171旧分支已关闭未合并，不再重复开发。
- 原PR #169的文档候选相对新main diverged 18 ahead / 4 behind，故本PR分支从当前main重新创建并选择性转移分析/学习内容，避免旧父线整体合并。
- 本PR另新增 `XIAOYI_FULL_MODE_PREFLIGHT_001` 本地CLI及自动化测试，并接入现有只读CI workflow。CLI只验证本地治理入口，不查询GitHub、不读取runtime-data、不证明生产自然运行。
- 当前本PR仍是候选；最终HEAD需执行CLI、全量单测并回读Job日志，未合并前不宣称main已接入。


## 13. 2026-12-27 10:30 +08｜调用入口已合并并完成精确HEAD验收

- 当前main为`7bb81f5761437f34154cb35393774dd1c4b1423b`；PR #176已合并。旧PR #169关闭未合并，相关分析/学习内容已由#176基于最新main转移。
- 规则ID：`RUN_PR_EVIDENCE_RECONCILIATION_001`、`XIAOYI_FULL_MODE_PREFLIGHT_001`。规则进入AGENTS和启动自检；CLI为`python ci/xiaoyi_full_mode_preflight.py --root .`；测试为`tests/test_xiaoyi_full_mode_preflight.py`；现有只读CI在全量单测前调用CLI。
- PR #176精确HEAD`10739c097ad5df0af0919d9139b16d27dc31504e`，Run`52044400030`/Job`160920466749`SUCCESS：CLI status=pass、无缺失文件/规则标记、expected_pr_head_sha匹配；528 tests / OK；manifest 28/0/19。
- 这证明仓库调用入口已合并且CI已验证，不代表ChatGPT平台自动Hook已部署，也不代表生产自然运行。无本地checkout时，助手必须说明CLI未本地运行，并用远端工具轨迹核验。
