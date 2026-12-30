# 2026-12-30｜未执行/休眠规则调用点与真实运行证据审计

- 审计时间：2026-12-30 02:21Z–02:25Z
- 主仓基线：`liyinghui0002/xiaoyi-astock` main `2f844b3cdb09326559b7025532c42b0436fc86b6`
- 运行数据基线：`runtime-data` `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`
- 云仓基线：`liyinghui0002/ai-cloud-workstation` main `e6f9fc9c2b59a78eadf164b3f1268366b7fd152a`
- 范围：针对本轮发现的七个缺少同ID启动索引的高风险规则，以及它们直接关联的多AI共享池、每日反馈、身份/独立性与U26账本做定向核查。**不是对全部40个规则ID的完整业务调用点审计**；规则ID接线与业务是否真实运行是两件事。

## 一、结论摘要

1. **文档接线缺口真实存在**：主线 `AGENTS.md` 有40个稳定规则ID；其中7个未在启动自检正文出现，10个未列入AGENTS必需标记注册表，11个未列入启动自检必需标记注册表。本轮已在候选PR #374中加入四集合动态对账与负向测试；尚未合并，不能称主线已修复。
2. **U26案例学习确有自然运行证据**：afterhours与watchdog回执均成功，U26输出为partial，案例库已持久化；但这不证明独立AI反馈比较账本已经产生。
3. **多AI独立推演/共享池自动化仍未闭环**：云仓154条推荐均为主系统公开输出抽取来源；本地runtime-data没有 `data/multi_ai_pool`，U26目录没有独立选择池/比较账本文件；当前云仓每日反馈文件是定时窗口前的手工写回，自动化首跑未得到证据。
4. **资金态度提升证据工具是手动触发**：脚本与测试存在，但仓库工作流没有调用它；本轮没有新的自然调度回执需要归因，未运行该分析。
5. **分支清理只审计、不自动删除**：现有workflow执行只读 `--audit`；删除必须显式 `--apply --confirm-ref-deletions`。PR #369分支仍存在且未受保护，虽已合并且HEAD是main祖先，但本轮没有执行删除。

## 二、规则调用点与状态矩阵

| 规则/事项 | 代码或入口 | 触发/运行证据 | 当前状态 |
|---|---|---|---|
| `RUN_PR_EVIDENCE_RECONCILIATION_001` | `AGENTS.md`、启动自检、GitHub PR/Actions只读核验 | 本轮逐项回读#369/#372/#365/#370/#371/#38的HEAD、base、patch、review、Run/Job/日志；无独立自动消费者 | **手动触发；本轮已执行** |
| `BRANCH_CLEANUP_RECHECK_001` | `ci/branch_quarantine.py`、`.github/workflows/branch-quarantine-retention.yml`、`docs/branch-quarantine-manifest.json` | Run `52660592256` / Job `162967670152` 成功，但命令为只读 `--audit`；#369分支仍在 | **只读审计已执行；删除未执行** |
| `FUND_ATTITUDE_PROMOTION_EVIDENCE_001` | `ci/fund_attitude_promotion_evidence.py` 与对应测试 | 脚本/测试存在；仓库workflow未调用该脚本；本轮没有新的自然Run/日志基线供分析 | **手动按触发条件执行；本轮NOT_RUN** |
| `FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001` | 同一证据脚本、窗口归因测试 | 测试使用固定fixture，不等于自然调度窗口；无当前真实Run清单/窗口归因回执 | **手动按触发条件执行；本轮NOT_RUN** |
| `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001` | `ci/multi_ai_compare_audit.py`、`ci/multi_ai_daily_feedback.py`、测试 | CLI/测试存在；仓库定时workflow未调用daily feedback/compare audit | **只读代码/测试存在；自动执行未证明** |
| `MULTI_AI_POOL_CONTRACT_001` | `core/multi_ai_pool.py`、`ci/multi_ai_xiaoyi1_emit.py`、`ci/multi_ai_pool_export.py` | emit默认dry-run；`--apply`才写本地；export只读；无定时emitter workflow | **契约/工具存在；自动写入未执行** |
| `MULTI_AI_SHARED_POOL_CLOUD_001` | `ci/snapshot.py::_stage_multi_ai_pool`、`scheduled-run.yml`、外部云仓README | snapshot有可选同仓中转实现，但runtime-data无`data/multi_ai_pool`；外部云仓写入仍手动 | **实现部分存在；非零自动中转未验证** |
| `MULTI_AI_STRUCTURED_LEDGER_001` | `core/ai_feedback.py`、`units/u26_learning.py`、`ci/snapshot.py` | U26定时学习运行成功；但runtime-data的`data/units/u26_learning`只有`cases.jsonl`与`state.sqlite`，没有`multi_ai_selection_pool.jsonl`或`multi_ai_comparisons.jsonl` | **U26案例账本已运行；多AI比较账本未证明有数据** |
| `MULTI_AI_DAILY_FEEDBACK_001` | `ci/multi_ai_daily_feedback.py`、云仓`shared_pool/daily_feedback` | 2026-12-30文件在计划08:30(+08)前已提交；内容为`no_pool_data`，index标记`daily_automation_effective=false`；任务ID 22163013在当前Automations上下文不可访问 | **手工写回存在；自动首跑未验证** |
| `MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001` | 云仓`shared_pool/README.md`与席位注册表 | Hunyuan 13仍为`UNREGISTERED / READ_ONLY`，没有独立推荐写入证据 | **未注册，不是独立席位** |

## 三、已核实的U26真实运行与持久化

- Afterhours Run `52555489926` / Job `162608683983` 成功；runtime-data回执 `data/logs/ci_afterhours_20261229_234402_370504_52555489926.json` 中U26为partial、written=14、new_cases=8、library_total=47。
- Watchdog Run `52627450092` / Job `162857079013` 成功；回执 `data/logs/ci_watchdog_20261230_062752_577035_52627450092.json` 的catchup_plan包含afterhours，U26为partial、written=14、new_cases=8、library_total=71。
- runtime-data `data/shared_pool/outputs/u26_learning/latest.json` 的run_id为`u26_learning-20261230062755`，data_date为2026-12-30，new_cases=8、library_total=71；`events.jsonl`有8行。
- `data/units/u26_learning/cases.jsonl` 有72行、71个唯一key；其中一个key有两条revision，因此行数与library_total不同不等于丢失。该文件和state.sqlite存在，证明U26案例库有持久化。
- 但同目录没有`multi_ai_selection_pool.jsonl`与`multi_ai_comparisons.jsonl`；`data/multi_ai_pool`在当前runtime-data目录树中也不存在。公开latest payload没有ai_comparison运行指标。故不能把U26案例学习运行等同于多AI独立反馈账本已运行。

## 四、云仓共享池与每日反馈核查

- 云仓`shared_pool/recommendations.jsonl`当前154条，xiaoyi1 77条、xiaoyi_duck 77条；云仓README将这些记录标为`main_system_output_extraction`。这是主系统输出抽取，不是独立模型推演，不可作为独立共识。
- 云仓`shared_pool/daily_feedback/2026-12-30.md`的提交时间为`2026-12-29T23:04:33Z`，早于文档计划的`2026-12-30T08:30+08:00`首个调度窗口；文件内容标记`no_pool_data`。同目录index记录`daily_automation_effective=false`、`records_today=0`。因此该文件不能充当08:30自动任务首跑回执。
- 云仓文档所列任务ID `22163013` 在当前Automations工具上下文不可访问；当前可见25项任务中未发现同名每日反馈任务。此结果只表示当前连接范围无法验证，不推断该任务已删除或从未存在。
- `ci/multi_ai_pool_export.py`是只读导出；`ci/multi_ai_xiaoyi1_emit.py`默认dry-run；`ci/multi_ai_daily_feedback.py`输出反馈包但没有被仓库定时workflow调用。云仓实际写入仍需单独授权与回读SHA。

## 五、已合并的来源守卫不等于独立推演

PR #372已合并（merge commit `e42b5d4bcd76f0c77a0e3f4528b4fbdfdcb39d41`），其`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001`只验证provenance与四态分组相容性，避免同源抽取被错误声明为独立席位。该守卫是只读内容校验；即使`provenance_parity_verified`也不证明模型身份、独立推演、盲测完成或自动任务执行。

## 六、分支与未执行项

- PR #369已合并，head `637711a12d30bd749e8c8ac16abd13027ae04e85`是当前main祖先；分支`docs/evidence-driven-progress-discipline-20261230`仍存在且protected=false，无开放PR引用。当前GitHub工具没有delete-branch动作；分支清理workflow只运行`--audit`，实际删除要求显式`--apply --confirm-ref-deletions`。本轮不伪称已删除，标记`MERGED_PENDING_REF_DELETE`。
- PR #365已关闭为superseded by #374；六个源patch文件均已逐文件移植到最新main候选分支，旧PR不再保留独立提交。PR #371已关闭为superseded by #374；PR #370已关闭为superseded by #373。旧分支ref仍待删除。PR #373与#374为当前活动候选，均未合并。PR #38为Draft、270 ahead / 1474 behind、45个变更路径，不整支合并。
- PR #370/#371旧分支因PR #372和后续main文档提交而落后；本轮已在最新main重建候选分支。旧PR关闭后，其ref仍需独立清理；当前工具不支持删除分支。
- 不修改生产cron、Secret、Runner、真实通知、交易或U08；不触发每日反馈run_now，不补造独立AI数据，不把测试fixture/手工写回当自然运行。

## 七、下一步触发条件

1. 规则ID接线PR #374精确HEAD Full-mode CI通过并经Owner审阅后，才可合并；合并后再核验40个ID四集合一致。
2. U26若要证明多AI比较账本，必须出现经授权的独立席位输入、真实`multi_ai_selection_pool.jsonl`/`multi_ai_comparisons.jsonl`、运行回执和runtime-data回读SHA；仅有cases.jsonl不够。
3. 每日反馈自动化必须提供当前可访问任务定义、08:30之后的run history、输出文件与index回执；provider接受/任务存在均不等于任务成功。
4. 资金态度窗口归因仅在新自然调度Run及其Job/日志/基线齐全时执行；否则保持NOT_RUN。
5. 分支删除需有可用的受控删除入口与显式确认；在此之前保留并登记，不用改ref或删除文件替代。


## 八、最新PR状态补充（2026-12-30 02:28Z）

- PR #373：`governance/rule-id-startup-parity-20261230-r3`，HEAD `0054bc34d677be0ae0ebd7e72420d850ba6df276`；Run `52662898632` / Job `162975400317`，Preflight通过、1945 tests / OK，manifest 29/0/2；Freshness Run `52662898582`成功。已Ready for review，未合并。
- PR #374：`docs/u30-p6-dormant-rule-audit-20261230-r3`，前一HEAD `31f437ed4a5d956a9b54cd0e73cc94dbdb425f0a`；Run `52662782560` / Job `162975003824`，1944 tests / OK，manifest 29/0/2；Freshness Run `52662782548`成功。随后增加了当前快照/旧PR关闭状态，必须以新HEAD重跑CI后再Ready。


## 九、开放PR陈旧度清单（2026-12-30 02:30Z）

除本轮PR #373/#374外，当前另有12个Draft PR；全部相对main处于diverged，均不得整支合并。ahead/behind为GitHub compare against当前main，文件数为compare返回的changed paths：

| PR | 主题 | Ahead | Behind | 变更路径 | 最近更新（UTC） | 处置 |
|---|---|---:|---:|---:|---|---|
| #38 | PIT历史回测机制 | 270 | 1474 | 45 | 2026-12-30 00:51 | 保留独有研究；先拆分共享引擎改动、审查review/Issue要求，再选择性移植 |
| #25 | 27单元运行独立性/Runner调度语义 | 83 | 1517 | 43 | 2026-12-27 10:06 | 已核验其27单元计数过期；当前registry为29。有效执行语义已重写进`SYSTEM_OVERVIEW.md`候选，CI通过后关闭旧PR |
| #146 | U14 BaoStock证券状态/复权API | 17 | 721 | 7 | 2026-12-26 23:04 | 保留研究；对照当前provider contract选择性移植 |
| #145 | U14 Qlib归档/股票池资格 | 9 | 721 | 3 | 2026-12-26 23:04 | 保留研究；先核对当前数据源和证据边界 |
| #34 | U06妖股叙事/资金承接闭环 | 202 | 1495 | 47 | 2026-12-23 03:09 | 高风险大PR；拆分规则、代码、测试后逐项审查 |
| #18 | 单元私有数据源健康事件 | 61 | 1517 | 37 | 2026-12-21 23:46 | 逐文件查重后再决定移植/关闭 |
| #15 | 工信部政策新闻来源 | 58 | 1517 | 35 | 2026-12-21 23:37 | 逐文件查重后再决定移植/关闭 |
| #14 | OpenAI兼容模型目录探测 | 54 | 1517 | 34 | 2026-12-21 23:34 | 逐文件查重后再决定移植/关闭 |
| #13 | 证监会官网新闻来源 | 47 | 1517 | 34 | 2026-12-21 23:33 | 逐文件查重后再决定移植/关闭 |
| #12 | 国家统计局RSS来源 | 39 | 1517 | 33 | 2026-12-21 23:26 | 逐文件查重后再决定移植/关闭 |
| #11 | 东方财富历史资金流来源 | 35 | 1517 | 31 | 2026-12-21 23:25 | 逐文件查重后再决定移植/关闭 |
| #10 | 巨潮资讯公告适配器 | 28 | 1517 | 30 | 2026-12-21 23:18 | 逐文件查重后再决定移植/关闭 |

- 12个PR均为Draft/diverged；behind数大、changed paths多不代表其独有改动无价值。不得批量关闭或整支合并。
- 当前主线另有两个新治理PR：#373已Ready、#374仍待本轮新增文档精确HEAD CI；两者均未合并。
- main在PR #372合并后另有两个docs-only提交（`06b27be`、`2f844b3`，作者`xiaoyi-work`），内容已回读并保留；后续协作更新以PR为主，避免共享文档并发覆盖。


## 十、调度触发保留风险（发现，未改生产配置）

- 当前`.github/workflows/scheduled-run.yml`设置`concurrency.group=xiaoyi-runtime`与`cancel-in-progress:false`，未设置`queue`。
- GitHub Actions默认`queue: single`：同一组最多1个running+1个pending；新触发会取消并替换旧pending。故`cancel-in-progress:false`不等于所有schedule事件都被保留，也不保证FIFO。
- 这是配置语义风险，不是本轮已证明发生了某次schedule丢失。watchdog能按回执补跑已知缺失组，但不是耐久事件队列。
- 优化方向：如业务要求保留每个schedule触发，可单独评估`queue: max`（最多100个pending）或持久化触发账本；需评估Runner分钟、积压、超时、幂等与补跑冲突。**本轮没有修改生产workflow、cron或Runner。**
- 官方依据：GitHub Actions workflow concurrency文档，明确默认仅一个pending，后续新pending替换旧pending；`queue: max`才允许多个pending。

