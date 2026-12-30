# 2026-12-30｜未执行/休眠规则调用点与真实运行证据审计

- 审计时间：2026-12-30 02:21Z–02:25Z
- 主仓基线（最新复核）：`liyinghui0002/xiaoyi-astock` main `3a53215d3a51113c3e3ac1a80b0f2db896ae39eb`
- 运行数据基线：`runtime-data` `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`
- 云仓基线：`liyinghui0002/ai-cloud-workstation` main `e6f9fc9c2b59a78eadf164b3f1268366b7fd152a`
- 范围：针对本轮发现的七个缺少同ID启动索引的高风险规则，以及它们直接关联的多AI共享池、每日反馈、身份/独立性与U26账本做定向核查。**不是对全部43个规则ID的完整业务调用点审计**；规则ID接线与业务是否真实运行是两件事。

## 一、结论摘要

1. **文档接线缺口真实存在**：主线 `AGENTS.md` 有43个稳定规则ID；其中7个未在启动自检正文出现，10个未列入AGENTS必需标记注册表，11个未列入启动自检必需标记注册表。旧审计候选PR #374并未完成四向规则守卫；该守卫已选择性重建为PR #378，精确HEAD 2121 tests / OK并通过Freshness，仍未合并。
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
- PR #365已关闭为superseded by #374；六个源patch文件均已逐文件移植到最新main候选分支，旧PR不再保留独立提交。PR #371已关闭为superseded by #374；PR #370已关闭为superseded by #373。旧分支ref仍待删除。旧PR #373/#377已关闭并由#378替代；旧PR #374由当前文档候选#380替代，均未合并。PR #38为Draft、270 ahead / 1495 behind、45个变更路径，不整支合并。
- PR #370/#371旧分支因PR #372和后续main文档提交而落后；本轮已在最新main重建候选分支。旧PR关闭后，其ref仍需独立清理；当前工具不支持删除分支。
- 不修改生产cron、Secret、Runner、真实通知、交易或U08；不触发每日反馈run_now，不补造独立AI数据，不把测试fixture/手工写回当自然运行。

## 七、下一步触发条件

1. 规则ID接线由PR #378承接：最新HEAD四集合43/43/43/43、2219 tests / OK、Freshness通过；仍待合并。
2. U26若要证明多AI比较账本，必须出现经授权的独立席位输入、真实`multi_ai_selection_pool.jsonl`/`multi_ai_comparisons.jsonl`、运行回执和runtime-data回读SHA；仅有cases.jsonl不够。
3. 每日反馈自动化必须提供当前可访问任务定义、08:30之后的run history、输出文件与index回执；provider接受/任务存在均不等于任务成功。
4. 资金态度窗口归因仅在新自然调度Run及其Job/日志/基线齐全时执行；否则保持NOT_RUN。
5. 分支删除需有可用的受控删除入口与显式确认；在此之前保留并登记，不用改ref或删除文件替代。


## 八、最新PR状态补充（2026-12-30 02:28Z）

- PR #378：`governance/rule-id-parity-main-20261230-r5`，HEAD `2cf107328c6aef6ae57ded84383c2a7418cf113e`；Run `52668824613` / Job `162994816903`，2219 tests / OK，manifest 29/0/2；Freshness Run `52668824579` / Job `162994816423`成功，base/head精确匹配、behind=0、reasons=[]。Ready for review，未合并。
- PR #380：`docs/u30-dormant-rules-architecture-current-main-20261230-r1`，从当前main `2a916403c6f4097698872fb79ce6139651cab663`选择性迁移U30专属文档、架构地图、部署与休眠规则审计；Run `52670627258` / Job `163000791865` 2218 tests / OK，Freshness Run `52670627287` / Job `163000791971`通过；base/head事件SHA匹配、behind=0、reasons=[]。旧PR #374已关闭为superseded；其旧分支ref仍需单独清理。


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
- 当前候选：PR #378（四向规则守卫，Ready，CI通过未合并）与PR #380（架构/休眠规则/U30文档迁移，2218 tests / OK，Freshness通过，未合并）。
- main在PR #372合并后另有两个docs-only提交（`06b27be`、`2f844b3`，作者`xiaoyi-work`），内容已回读并保留；后续协作更新以PR为主，避免共享文档并发覆盖。


## 十、调度触发保留风险（发现，未改生产配置）

- 当前`.github/workflows/scheduled-run.yml`设置`concurrency.group=xiaoyi-runtime`与`cancel-in-progress:false`，未设置`queue`。
- GitHub Actions默认`queue: single`：同一组最多1个running+1个pending；新触发会取消并替换旧pending。故`cancel-in-progress:false`不等于所有schedule事件都被保留，也不保证FIFO。
- 这是配置语义风险，不是本轮已证明发生了某次schedule丢失。watchdog能按回执补跑已知缺失组，但不是耐久事件队列。
- 优化方向：如业务要求保留每个schedule触发，可单独评估`queue: max`（最多100个pending）或持久化触发账本；需评估Runner分钟、积压、超时、幂等与补跑冲突。**本轮没有修改生产workflow、cron或Runner。**
- 官方依据：GitHub Actions workflow concurrency文档，明确默认仅一个pending，后续新pending替换旧pending；`queue: max`才允许多个pending。



## 十一、2026-12-30 02:55Z 最新主线更正与执行状态

- 当前main基线：`cd550a40fbdc2df5b7b31725d0c44a84428b74c5`；runtime-data仍为`b9547daf9439f0389362ec3d42d9317d7ea7d1d7`。
- 规则ID四向守卫在main仍未合并；main当前43个AGENTS规则ID、36个启动自检正文ID、33个AGENTS必需标记、32个自检必需标记。PR #378候选将四集合提升为43/43/43/43，并加入动态守卫。
- PR #378 Full-mode Run `52668824613` / Job `162994816903`：2219 tests / OK，manifest 29/0/2；Freshness Run `52668824579` / Job `162994816423`：base/head事件SHA匹配、behind=0、reasons=[]。PR未合并。
- U30 P6：PR #364已合并，Full-mode Run `52650898999` 1638 tests / OK，Freshness Run `52650899076`成功。它证明U30CrossBoard(mode=test)在合成fixture下完成两次隔离运行；U30仍未注册、未调度、未生产运行。
- 当前main registry为29个注册单元、29个PLANNED项；U30代码文件未注册。P2成员许可/可信时间字段仍阻塞；P5严格PIT仍阻塞，复用PR #38共享引擎，不复制引擎。
- 重要旧PR现状：PR #38为270 ahead / 1495 behind / 45 changed paths；PR #34为202 ahead / 1510 behind / 47 paths；PR #25为83 ahead / 1532 behind / 43 paths。均不应整支合并，先逐文件提取独有价值并处理共享引擎/接口冲突。
- 休眠规则矩阵仅审计了与本轮相关的规则与自动化链路，不代表全部42条规则的业务运行行为都已逐一验证；每条未触发项继续标记NOT_RUN/UNKNOWN。


## 十二、2026-12-30 03:12Z｜第84段主线与最新PR回执

- 最新main `2a916403c6f4097698872fb79ce6139651cab663`，相对上一核验main `79b462d491d8c0493258b5ae07124a426cd14c5c`仅增加报告/PROGRESS/outbox运行产物；未修改AGENTS、自检或Preflight。PR #380已基于该最新main重建；PR #379为另一窗口的第84段规范形态PR，已合并，二者不可混淆。
- 最新main规则ID计数：AGENTS 43、自检正文36、AGENTS标记33、自检标记32。PR #378候选分支四集合43/43/43/43，动态守卫与负向测试已回读。
- PR #378最新HEAD `2cf107328c6aef6ae57ded84383c2a7418cf113e`：Full-mode Run `52668824613` / Job `162994816903` **2219 tests / OK**；manifest 29/0/2；Freshness Run `52668824579` / Job `162994816423`成功，base/head匹配、behind=0、reasons=[]。PR未合并。
- U30 P6 PR #364已合并并通过CI；证明U30CrossBoard(mode=test)在合成fixture下完成两次隔离运行，不代表真实行情、U30注册/调度或生产运行。
- 最新PR陈旧度：#38 270/1489/45 paths；#34 202/1510/47；#25 83/1532/43。禁止整支合并，逐文件审查与依赖复用。


## 十三、PR #379并行合入与文档PR编号更正（2026-12-30）

- 另一窗口的PR #379是第84段多AI叙事规范/排序一致性功能，不是本轮U30文档候选；PR #379 merge SHA `83308ef3f659582243c77c959b448097951fdabf`，已进入当前main祖先链。
- 本轮U30架构/休眠规则文档候选分支仍为`docs/u30-dormant-rules-architecture-current-main-20261230-r1`，其PR编号应为**#380**，创建后再核验精确HEAD CI。
- PR #374已关闭为superseded；旧分支保留以便提取README/blueprint/PROGRESS的延后hunks。不得因PR #379已合并而误关#374或把两项工作混为一项。


## 十五、2026-12-30 03:40Z｜最新主线与精确HEAD复核（断点续传）

- 当前main已前进至 `3a53215d3a51113c3e3ac1a80b0f2db896ae39eb`。本次6个main提交涉及规则入口、Preflight、seat-admission parity、PROGRESS、蓝图、部署说明及审计；不把旧base `2a916403`下的回执当作当前主线验证。
- PR #380重建前HEAD `ddd8cc1284199d74519340146eeb5ad7e0c83567`：Full-mode Run `52671015840` / Job `163002077416` **2274 tests / OK**，manifest 29/0/2；Freshness Run `52671015982` / Job `163002078425`失败，原因是事件base SHA过期且head落后base 3 commits。失败是新鲜度问题，不是全量测试失败。
- PR #380分支包含并行窗口补充的架构能力矩阵，已保留。候选将以最新main为父提交重建，随后必须重跑精确HEAD CI与Freshness。
- PR #378旧HEAD `2cf107328c6aef6ae57ded84383c2a7418cf113e`的2219 tests / OK与Freshness仅属于旧base；当前main增加规则后必须重新核对动态四向集合并重跑。
- U30状态：P2数据许可/可信时间仍暂停；P3完整资金—价格响应矩阵依赖U13公开窗口字段；P4代码/测试已合并但无真实运行态历史；P5复用PR #38共享PIT引擎、严格PIT数据缺口仍阻塞；P6的U30CrossBoard合成fixture mode=test烟测通过；P7未开始。U30仍未注册、未调度、未生产运行。
- PR #38最新陈旧度：270 ahead / 1495 behind / 45 paths；#34 202 ahead / 1516 behind / 47 paths；#25 83 ahead / 1538 behind / 43 paths。均不整支合并，按文件与依赖选择性复用。
- workflow并发语义：`scheduled-run.yml`的`cancel-in-progress:false`不代表保留所有schedule触发；默认`queue: single`仅保留一个pending，新pending会替换旧pending。watchdog不是耐久FIFO队列。可评估`queue: max`，但本轮未改生产workflow/cron，需单独容量、幂等和积压评估。


## 十六、2026-12-30 03:55Z｜最新规则与U30运行证据校准

- 规则ID当前main 44项；PR #384候选四向集合44/44/44/44，动态守卫和新增ID负向测试已接线；Full-mode 2277 tests / OK，Freshness通过。旧PR #378关闭未合并，不再作为当前候选。
- PR #380当前HEAD `9625fbaa2528e8e46c142bd9c89460497e454b30`：Full-mode 2276 tests / OK，Freshness精确base/head、behind=0；未合并。
- P6并非泛指UnitBase通用生命周期：main的`tests/test_u30_isolated_mode.py`直接实例化U30CrossBoard(mode=test)，以合成公开输出/市场/板块输入执行两次，首次newly_observed、二次role_expanded；只写测试状态文件和测试共享池。该CI证明U30类隔离路径可运行，但不证明真实数据、自然运行、registry/schedule或生产状态。
- P2成员源许可/可信时间仍暂停；P3窗口已公开可消费，但U13摘要缺逐窗来源时间/knowledge_mode，U30强制pit_eligible=false；P5共享引擎只存在PR #38候选，尚未进入main；P7未开始。
- PR #38/#34/#25分别270/1495/45、202/1516/47、83/1538/43，保持选择性复用，不整支合并。


## 2026-12-30 04:22Z｜P5共享PIT引擎核心合并回执与U30边界

- main已合入PR #391，merge commit `e795b879ac3de91a6a6de917ce78c52a124cd208`，源HEAD `1c6c9643d29e69461986d2479dcc328ec9e453bc`。
- 精确HEAD Full-mode Run `52677552299` / Job `163023454488`：**2311 tests / OK**；manifest **29 units / 0 errors / 2 warnings**。Freshness Run `52677552238` / Job `163023454502` SUCCESS；5 ahead / 0 behind。
- PR #387已closed/unmerged并由#391选择性承接；PR #38仍保留，继续负责尚未解决的OutcomeLabel ledger、adapter、ReplayContext与运行集成工作，不重复提取已合并的engine core。
- 核心限制已写入PR #391：payload_sha256由可信adapter提供，核心不独立抓取原始payload复算；includes_delisted/coverage_complete是adapter断言，不证明供应商全量完整；network_disabled仅为进程内常见socket API monkeypatch，不是OS网络沙箱，不能执行不可信代码。
- 对U30仅表示可复用共享引擎核心；不代表U30 adapter、ledger、严格PIT数据源或生产回放已完成。U30仍未注册、未调度、未生产运行。


## 2026-12-30｜P5共享OutcomeLedger合并校准（main d8b63aa）

- PR #396已合入main，包含append LOCK_EX、read LOCK_SH、损坏行整本fail-closed、末行JSONL分隔符恢复；精确HEAD 2324 tests / OK，专项10 tests / OK，manifest 29/0/2，Freshness SUCCESS。
- PR #394已closed/unmerged，由PR #396当前主线承接；PR #38仍保留为旧adapter/replay工作来源，但其engine和OutcomeLedger文件已分别被PR #391/#396选择性合入，不得整支合并覆盖。
- 当前main ReplayContext没有旧adapter传入的evidence_mode；UnitStore.record_finding仍以墙钟now_iso记录事件，未使用replay as_of。P5 adapter必须先解决此时间语义，不得仅删除历史事件时间断言。
- U30 P5仍未完成adapter/回放集成；P2/P3来源许可和时间证据仍阻塞严格PIT；U30未注册、未调度、未生产运行。
