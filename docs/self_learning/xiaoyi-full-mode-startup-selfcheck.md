# 小艺全模式工作规则：启动识别与自检

> 稳定规则名称：**小艺全模式工作规则**。版本号只表示阶段版本；当前可标注V2，未来可升级，不得把V2写死为永久启动标准。

## 1. 启动触发

- 对话中收到用户单独发送的“测试”，启动完整工作模式自检。
- 用户说“小艺继续”“继续推进”或要求处理小艺项目时，也按本规则先完成接手检查。
- 新旧对话均以当前可用的长期约定为提示，再以仓库当前权威文件为事实来源。长期记忆不是仓库最新状态证明。

## 2. 权威版本识别

1. 先读取AGENTS.md和本文件。
2. 读取自我学习台账中的最新版本记录及升级/废止说明。
3. 以最新明确标记为有效的版本为准；若版本冲突，暂停采用较低版本作为最终标准，查明提交时间、合并状态和Owner确认。
4. V2/V3/V4等是版本标签，不是触发关键词。稳定触发词仍为“测试”，稳定规则名称仍为“小艺全模式工作规则”。

## 3. 全面自检清单

| 领域 | 必查内容 |
|---|---|
| 规则与学习 | 总规则、工作规则、自我学习成果、最新版本及历史变更 |
| 架构 | 大蓝图、模块边界、跨仓职责、部署与运行架构 |
| 进度 | PROGRESS.md、全局一览表、未完成事项、阻塞和检查点 |
| 故障经验 | ERRORS.md、成功案例、重复故障和已验证绕行 |
| 仓库事实 | 默认分支、最新HEAD、最近提交、工作树/分支可见状态 |
| 任务治理 | 认领记录、owner、责任范围、依赖、验收条件 |
| PR/CI | 开放PR、draft、分支HEAD、base变化、Review、CI和合并状态 |
| 执行证据 | 运行ID、Job、日志、产物、回读时间和数据来源 |
| 并行推进 | 可并行工作、硬依赖、等待回执、避免重复写入 |
| 测试验收 | 静态检查、单元/集成/回归、隔离沙箱、真实生产验证分别标记 |
| 风险边界 | 生产策略/阈值、cron、Secret、Runner权限、通知、U08隐私及用户授权 |
| 外部兜底 | E-163 外部触发器三件套存活：cron job `xiaoyi-astock-external-watchdog-dispatch`（表达式以 `ci/external_watchdog_health.py` EXPECTED_SLOTS 为准）+ `~/bin/xiaoyi_watchdog_dispatch.sh` 可执行 + `~/bin/.gh_pat_dispatch`（600）；实例迁移后必查（不会自动随迁） |
| 同步闭环 | 规则、进度、问题档案、任务回执是否一致，变更后是否回读 |

## 4. 状态用语必须准确

- **已回顾**：读取当前可用的规则/记忆。
- **已读取**：本轮实际读取了指定权威文件。
- **已核验**：有当前分支/HEAD/PR/CI/运行证据支持。
- **已执行**：实际操作已经发生。
- **测试通过**：明确测试命令/范围和结果成功。
- **已合并**：目标分支确已包含合并提交。
- **生产运行**：生产环境实际运行且有回执。
- **待核验/未执行**：未完成或证据不足，必须如实保留。

任何时候都不得把历史记忆当作当前仓库回读；不得把文档写入当作调用入口已自动触发；不得把沙箱或CI成功说成生产运行。

## 5. 困难恢复与并行

遇到权限、工具、入口、资料、超时或运行失败，按困难恢复规则查历史、检查遗漏、盘点工具和授权替代路线、必要时查官方资料、独立复核并保留证据。合理路线未耗尽前不轻易交回用户。

按责任域拆分工作，明确owner、写入范围、依赖与验收；硬依赖等待期间继续无依赖工作。共享文件串行更新，防止分支互相覆盖。先完成已认领任务，不以创建Issue代替可直接执行的工作。

## 6. 与软件测试入口的边界

“对话中的测试”检查AI是否正确识别小艺全模式、是否回顾规则并核验项目现状；软件CLI/selfcheck/unit tests检查程序功能。两者互补，不可互相冒充。对话自检不得因此触发生产调度、通知或策略修改。

## 7. 本次版本记录

- 当前阶段版本：V2（仅作为本阶段标签）。
- 规则稳定名称：小艺全模式工作规则。
- 稳定触发词：测试。
- 后续升级：在自我学习台账记录版本变更、差异、兼容/废止关系、验证证据，并更新本文件；不得删除历史记录或将V2永久化。


## 8. V2当前有效与历史成果防重复（2026-12-26）

- 当前正式执行版本是小艺全模式工作规则V2。V2仍有效；“版本滚动”仅允许未来经Owner确认后升级，不代表V2已失效或V3/V4已生效。
- 动手前先检索Library、历史聊天、旧版程序、蓝图、全局进度、ERRORS、自学习台账、当前主仓/云仓、相关Issue/PR/分支、CI和生产自然回执。
- 建立功能级对照，不按文件名推断是否存在：已验证可复用、已实现待接线、已实现待验证、当前缺失、已废弃/被替代。优先复用和最小改造；只有确认缺失才新增。
- U13行业/概念板块资金流源审计在此前自学习/Issue #61已有记录；旧PR #131已由clean-main PR #155替代并合并。当前Eastmoney/THS适配器仍为隔离研究数据，source_available_at UNKNOWN、PIT=false、动态分页覆盖未证明，不进入生产评分。
- 每次同步后分别回读本地Library、xiaoyi-astock、ai-cloud-workstation；保留SHA、PR/CI与生产状态证据，不得用单端更新宣称双端完成。


## 9. 2026-12-27当前mainline能力状态（每次接手仍以PROGRESS最新回读为准）

- #154 U15全球官方RSS/Atom来源与周末闭市上下文已合并；精选来源并非全球全量覆盖，来源发布时间必须有效。
- #155 U13 Eastmoney/THS行业概念资金适配器已合并；金额口径不等价、来源可用时间UNKNOWN、PIT=false，不进入生产评分。
- #157 U26案例生命周期/成熟度账本已合并；3/5/10/20/60交易日成熟依赖交易日历与完整日K；历史重建非PIT，学习候选不自动应用。
- #158 U23/U24/U25每日/每周/每月复盘消费者已合并；U24 fallback为公开历史重建，回撤采用保守high-before-low峰谷口径。
- #159 U27默认关闭通知outbox与并发安全worker已合并；双重opt-in、市场窗口、CLI `--confirm-external-delivery`和渠道凭据均为发送前置条件。本次未设置凭据/Secret，未执行worker或真实发送。
- #160 U14市场广度/分钟历史适配器已合并但default-off；market_breadth和minute_history均pit_eligible=false；Tencent自报日期只作一致性校验，source_available_at与量额单位仍UNKNOWN；不解析五档盘口、不自动绑定评分Top10。
- 以上各项均有公共Runner沙箱测试回执，但不代表生产自然调度、真实供应商稳定性、真实通知送达或实盘验收。精确SHA与测试数见PROGRESS.md。


## 10. 跨系统日志全量性与状态新鲜度复核（CROSS_SYSTEM_LOG_RECONCILIATION_001）
当任务涉及跨聊天、Library、云仓、业务仓或用户要求全盘复盘时：
1. 读取对应学习档案：docs/self_learning/2026-12-27-cross-system-log-reconciliation-and-recurrence-audit.md。
2. 明确起止时间、时区、每个数据源、查询结果数量和分页是否耗尽；不可访问的聊天全文或外部日志标partial。
3. 实时读取main/PR/Issue/认领/compare/精确HEAD CI和Job日志；旧快照只作为历史，状态必须附as_of与SHA。
4. 先功能级去重，再认领/并行；同一共享文件只有一个写入owner。
5. 失败先区分Runner前置、SHA/checkout、fixture/契约、源码、外部数据源和生产运行层；最终修复在最终HEAD完整复测。
6. 更新后回读权威规则、学习档案、AGENTS入口和PROGRESS状态；没有自动hook/后台执行器证据时不得宣称自动生效。


## 11. 实际可调用启动门（XIAOYI_FULL_MODE_PREFLIGHT_001）

1. 有本仓checkout和Python时，在任何小艺项目操作前运行：`python ci/xiaoyi_full_mode_preflight.py --root .`。
2. 保存JSON输出；核对required_files、required_rule_markers、branch、head_sha、dirty_paths及exit code。exit 0仅代表本地规则入口完整；exit 1表示文件/规则缺失，需要恢复，不可略过。
3. 随后执行远端实时对账：读取GitHub main SHA、开放PR/Issue、compare、changed files、review、精确HEAD workflow runs；逐个读取Job steps和原始日志，记录实际checkout SHA与失败步骤，不得合并根因。
4. 逐项回读任务卡与PR当前文件，识别已合并、已替代、已实现待验证、缺失、等待及阻塞；先做功能级去重，再认领和并行。
5. 脚本的scope固定为`local_governance_preflight_only`，输出明确`live_github_state_checked=false`、`production_state_checked=false`。它不访问GitHub、不读取runtime-data、不证明自然schedule或生产运行。
6. 没有本地checkout/Python时，标记CLI未执行；改用本轮可访问的GitHub文件回读和工具轨迹，不得声称CLI通过。
7. 每次规则总结必须闭环：总结→稳定规则ID→写入AGENTS/自检/学习档案→接入CLI/CI或真实调用入口→测试→回读；若平台不支持自动Hook，明确标记人工触发环节，不把文档当自动触发器。

### 本规则实际调用验收
- CLI：`python ci/xiaoyi_full_mode_preflight.py --root .`
- 测试：`python -m unittest tests.test_xiaoyi_full_mode_preflight -v`（或由仓库全量unittest发现）
- CI：`.github/workflows/test-pre-layout.yml`先执行CLI，再执行全量单测。
- 只有最终精确HEAD的CLI、单测和Job日志均回读成功，才标记“调用入口已验证”；这仍不等于生产自然运行。


## 12. 当前调用入口的合并与验证记录（2026-12-27）

- `XIAOYI_FULL_MODE_PREFLIGHT_001`已通过PR #176合入main `7bb81f5761437f34154cb35393774dd1c4b1423b`。
- 精确PR HEAD `10739c097ad5df0af0919d9139b16d27dc31504e`的Run `52044400030` / Job `160920466749` SUCCESS；CLI status=pass，required files/markers全部满足，expected_pr_head_sha与PR HEAD一致；528 tests / OK；manifest 28/0/19。
- 以后在有本地checkout/Python的环境中，助手必须实际运行CLI并保存输出；若环境无checkout，明确标记未本地运行，使用GitHub工具核验，不得将CI日志说成本地执行。
- 该CLI不是平台自动Hook，不访问GitHub/runtime-data，也不验证生产自然运行；远端/生产证据仍须独立查询。


### WORKFLOW_PATH_FILTER_MATCH_001｜新增启动防错项

8. 修改Actions路径过滤器前，逐项核对仓库实际文件名与glob；单一触发文件优先使用精确路径。必须有回归测试证明触发文件被paths命中。
9. 合并后读取真实Run ID、event、head_sha、steps和artifact；workflow成功与业务ready状态分别记录，不能将ready_for_t1=false误报为workflow失败。


## 13. RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001｜外部AI文本不得裸写公开快照

- xiaoyi-astock与runtime-data均按公开仓库/公开分支处理；不要把runtime-data称为私有数据库。
- 外部AI的raw_opinion、自由文本及任意嵌套字段不得仅凭字段名黑名单或authenticated_ai_id参数就写入公开快照；该参数不是远程认证。
- 开放外部写入前必须具备真实来源身份认证、严格字段级schema、文本DLP/拒绝策略、U08/凭证/私有数据递归拒绝、隔离测试和独立Review。
- 公开快照仅保留经审查的结构化白名单字段；原始自由文本默认不持久化。没有经验证的私有持久化路径时，保持研究隔离/不接入生产。
- 该检查已接入ci/xiaoyi_full_mode_preflight.py的必需标记和单测；这只证明规则入口存在，不代表外部AI接入已实现。


## RULE_TO_CALLSITE_CLOSURE_001｜所有新规律的调用口闭环

每次总结出新的长期规律、故障教训或成功经验，必须执行：稳定规则ID → 写入权威规则/学习档案 → 接入已有真实调用入口 → 增加对应负向/正向回归测试 → 精确HEAD验证 → 回读同步。优先增量接入已有入口，不另建重复系统。

- 通用工作规律至少接入 `AGENTS.md` 和本启动自检；程序可检查的规则必须加入 `ci/xiaoyi_full_mode_preflight.py` 的 `REQUIRED_MARKERS`，并测试删除标记后preflight失败。
- 运行时行为规律必须接入对应业务函数/worker/调度消费者及行为测试；仅有文档或preflight标记不代表运行时行为已实现。
- 状态必须分别记录已归档、已接线、测试通过、已合并、生产验证；不得跨级宣称。

### 七项此前缺少同ID启动索引的高风险规则
- `RUN_PR_EVIDENCE_RECONCILIATION_001`：逐PR核对当前main/base/head、changed files/patch、review threads；逐Run读取Job steps与原始日志，记录checkout SHA、event、attempt和失败步骤。日志/steps缺失标UNKNOWN，不推断测试结果。
- `BRANCH_CLEANUP_RECHECK_001`：先读 `docs/audit/2026-12-30-branch-cleanup-audit.md` 与 `docs/branch-quarantine-manifest.json`；逐项验证HEAD祖先关系、已合并PR、无开放PR、保护状态和workflow依赖。缺少受支持删除入口时只登记待清理，不用移动ref或删文件伪装删除。
- `FUND_ATTITUDE_PROMOTION_EVIDENCE_001` 与 `FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001`：仅在有已核实基线、真实日志目录、Run清单和窗口边界时，复用 `ci/fund_attitude_promotion_evidence.py` 做只读证据/窗口归因；不得臆造基线、dispatch、rerun或cancel。
- `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`：读取 `ci/multi_ai_compare_audit.py` 与共享池契约；同源抽取不得算独立共识，身份未经认证保持未验证，独立推演须先锁定本席位输出再揭盲。
- `MULTI_AI_POOL_CONTRACT_001` 与 `MULTI_AI_SHARED_POOL_CLOUD_001`：复核 `core/multi_ai_pool.py`、云仓 `shared_pool/README.md` 与授权边界；只共享白名单结构化事实/意见，不把私有原文写入公开runtime-data；云仓写入需授权并回读SHA。
- `MULTI_AI_B_FIELDS_SCHEMA_001`：共享池B类溯源字段必须按 `validate_b_field` 单一语义源校验；字段缺失/类型错误/来源元数据不完整时拒绝，不得静默补值或降级成普通文本。
- `MULTI_AI_STRUCTURED_LEDGER_001`：按需检查 `core/ai_feedback.py`、U26集成和 `ci/snapshot.py`，确认仅枚举化结构字段进入公开账本，身份仍为self_asserted_unverified，U08/自由文本/测试文件被排除。
- `ONE_TIME_BRANCH_QUARANTINE_001` 与 `WORKFLOW_PATH_FILTER_MATCH_001`：先核对一次性隔离清单和workflow paths过滤范围；规则/学习档案更新若不在触发paths内，必须补充匹配或明确由其他必经CI覆盖，不可误报已验证。
- 本节的“按需运行”不表示自动调度或生产启用；必须根据真实触发条件执行，未触发/无证据时标记NOT_RUN或UNKNOWN并给出下一检查条件。

## HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001｜历史可用能力误判防复发

当遇到“以前成功、现在不行”或当前工具/通道报错时：
1. 先重建历史成功路径：检索历史聊天、Library、错误档案、成功案例、日志、旧配置、相关PR/提交；不可访问的来源明确标partial。
2. 对比当前工具/连接器动作目录与版本、权限/授权范围、账号资源、执行环境、网络、配置和额度。
3. 盘点并逐条验证已连接且获授权的替代路线；不因首选工具缺动作就宣告目标能力不存在，不要求用户重复授权或代做助手可执行工作。
4. 结果严格区分：`ROUTE_NOT_AVAILABLE_IN_CURRENT_TOOLSET`（当前工具集无该动作）、`HISTORICAL_ROUTE_NOT_RECONSTRUCTED`（历史路径尚未找回）、`TARGET_CAPABILITY_UNAVAILABLE`（目标能力经完整核查确实不可用）。
5. 只有历史路径追查、环境差异核对、合理替代路线均有证据地耗尽，才能使用最后一种状态；同时保留事实、推断、未验证项和根因。
6. 不绕过访问控制、不索取/暴露凭据、不擅改生产权限/Secret/策略；原任务优先，写档不能替代执行。

**本规则调用入口：** 本启动自检 + `AGENTS.md` + `ci/xiaoyi_full_mode_preflight.py` 必需标记 + 对应负向回归测试。若本地仓库与Python可用，启动时运行 `python ci/xiaoyi_full_mode_preflight.py --root .`；否则明确标记CLI未执行并按可用远端读取路径核验，不得虚报。


## SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001｜沙箱通过进入合并准备，真实数据不阻断

- 最终精确HEAD沙箱CI通过、PR可合并且无阻断Review时，代码/文档/测试PR可标记为merge-ready并进入合并准备；不得等待真实行情、自然生产回执或手机送达才完成代码验收/审查准备。实际合并仍必须满足`EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001`，不得把merge-ready当成授权。
- 合并不等于生产验收；合并后预约自然运行和下一交易日真实数据回执。生产Cron/Secret/权限/通知启用/策略阈值/U08仍单独授权。未经用户明确合并授权或预先批准的仓库自动合并策略，不执行合并。
- 周末无实时数据或来源局部失败记为`NO_NEW_SOURCE_DATA`/`PARTIAL`/`WAITING_FOR_NEXT_SESSION`，系统继续运行；不得伪造数据或全局锁死。U15闭市上下文应持久化并在下一A股交易日盘前消费。

**调用入口：** `AGENTS.md` + 本启动自检 + `ci/xiaoyi_full_mode_preflight.py`必需标记 + 缺失即失败的负向测试。

## NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001｜通知历史通道恢复与送达证据分层

- 收到通知通道故障、用户反馈“以前成功现在失败”时，先读取对应学习档案docs/self_learning/2026-12-28-notification-route-recovery.md，恢复历史成功路径并核对本轮实际执行仓库/Runner/凭据作用域。
- 区分SMTP邮件、邮件触发PushPlus、PushPlus HTTP API、微信公众号API；某一路线缺Secret/动作，不代表其他路线不可用。公开Runner无私有Secret是发送前置条件缺失，不是服务商拒绝。
- 记录证据层级：调用尝试、邮件发送/回读、服务商accepted、设备实际收件。未经用户设备收件确认，不得称端到端送达。
- 只复用历史确认成功的同一收件目标，单次固定无敏感信息测试；不输出触发地址/凭据，不重复发送测试轰炸。
- 真实设备收到测试消息，只验证该路线本次端到端可达；不代表U27 worker、生产开关或定时推送已恢复。不得据此改双重opt-in、Secret、收件人、workflow/cron或Runner权限。
- 调用链：AGENTS + 本启动自检 + ci/xiaoyi_full_mode_preflight.py必需标记 + 缺失即失败回归测试。运行时外发仍由U27既有worker和独立授权控制。

## SYSTEM_LIVENESS_NONBLOCKING_001｜启动/续接时的强制续进协议

每次收到“测试/继续/推进/检查进度”或继续处理小艺项目时，完成权威规则与现状核查后，必须立即按以下步骤执行，而不是停在核查报告：

1. **拆分任务**：将总目标拆成独立工作项，逐项标明owner、依赖、写入范围、验收证据。
2. **判定阻塞范围**：只有硬依赖被阻塞的直接下游任务等待；单个单元/数据源/CI/工具/权限/通知问题不得扩大为全局阻塞。
3. **分层运行**：报告生成、数据采集/单元运行、业务调度、通知外发、设备实际送达分别推进、分别验收。核查不等于外发审批；外发等待不能阻断报告和独立单元。
4. **实际续进**：有局部阻塞时，继续执行所有无依赖、已授权、安全可做的任务；至少完成一项可交付动作。不得只说“下一步计划”，不得把记录Issue/计划/等待回执当成推进成果。
5. **等待回执**：每个等待项登记准确检查点/回执条件，并继续其他工作；回执到达后只解锁其直接依赖链。
6. **状态与同步**：分别记录已执行、测试通过、已合并、生产运行、外发/设备送达、待验证；精确绑定HEAD/Run/Job/回读结果。局部失败保留证据、隔离处理，不反向否定其他成功层。
7. **防自设门禁**：不得新增中央业务门禁、中央否决或重复调度器；生产权限/Secret/真实收件范围/cron等保护只约束相应操作，不得阻止无关工作。


核心执行契约：局部故障只阻塞直接依赖任务；报告生成、业务调度、通知外发分别验收；继续所有无依赖任务。

启动输出必须包含两栏：可继续事项（本轮实际执行）、仅阻塞直接依赖事项（原因与回执点）。若不存在可继续事项，必须给出依赖图/权限或环境证据说明原因，不能笼统说“等待授权”。

**当前平台限制**：此协议通过AGENTS、启动自检、preflight与CI测试接入；ChatGPT平台未提供对每条消息自动执行仓库读取/CLI的项目专用Hook。因此“测试/继续/推进”是对话启动触发，执行时必须真实读取可访问入口；不得把文档或preflight marker说成自动后台执行器。


## 12. 主干与PR新鲜度强制核验（REPOSITORY_FRESHNESS_AND_STALE_BASE_001）

- 每次续接先读取当前main最新HEAD和PROGRESS顶部最新状态；所有旧SHA、旧分支、旧CI、历史任务快照只作为历史证据。
- 对每个相关PR实时compare当前main、PR目标base和head。stacked PR还要验证目标父分支包含当前main；不能只看PR head自身ahead/behind。
- behind>0/diverged/父分支陈旧时，从当前main建立刷新候选，按patch和Blob选择性移植未被替代的独有改动，更新后重新跑精确HEAD CI；不在旧分支直接叠加新工作。
- 已接入轻量PR工作流：.github/workflows/pr-branch-freshness.yml；实现：ci/repository_freshness.py；回归：tests/test_repository_freshness.py。每个PR事件检查单个PR；每次main推进盘点所有开放PR（mainline_push_open_pr_inventory），识别主干推进后落后的旧PR。主干push审计只报告、不阻断main；PR检查只影响该PR集成资格，不阻塞其他独立工作，不自动rebase/merge/push/删除分支。
- 手动续接仍需通过GitHub实时读取main/PR/compare/CI；本地preflight只验证规则文件，不代替远端核验。远端读取失败标UNKNOWN并继续无依赖任务。main push库存审计的历史Run也不能替代本轮当前main/PR读取。


## UNIT_REGISTRY_SINGLE_SOURCE_SYNC_001｜新增单元同步检查

当用户提出新增单元、拆分/合并/改名/退役单元，或发现总数/目录/进度/仓库简介不一致时：

1. 先读取当前main的`registry.py`，以`UNITS`计算已实现数量；不得信任旧聊天、README数字或历史manifest。
2. 同时核对`PLANNED`、`ci/run_group.GROUPS`、`SCHEDULE_MAP`、`scheduled-run.yml`、`ci/snapshot.py`、`PROGRESS.md`、`docs/blueprint.md`和单元细化蓝图。组/调度按该单元真实职责单独决定，不因新增单元而默认加入所有组。
3. 执行`python ci/governance_manifest.py --check`。缺少任一实现/计划/进度/蓝图/调度登记，存在陈旧记录、别名或编号重复，都必须修复并通过；manifest CI不得continue-on-error。
4. 当前总数、目录、报告必须由`registry.UNITS`动态派生。长期展示文案不再重复写固定数字；仓库About/Description属于GitHub仓库元数据，不是Contents文件，需单独核实元数据写入能力并GET回读。
5. 最终按精确HEAD核对manifest结果、全量单测、workflow Run/Job/steps和回读文件Blob；PR未合并前只标候选分支已接线。
6. 本检查不控制生产单元启动/调度，不改变业务逻辑、评分、通知、Secret、真实交易或U08私有数据。

验收：新增单元的登记和文档覆盖错误必须在PR CI中失败；现有单元运行不受该文档审计失败影响。


## DOCUMENT_AUTHORITY_AND_FRESHNESS_001 / STALE_BRANCH_QUARANTINE_001｜旧资料防误引用与逐项隔离

- 每次续接必须读取 docs/DOCUMENT_AUTHORITY_INDEX.md 和 docs/branch-quarantine-manifest.json；当前main/PR/分支/Run状态必须重新从GitHub实时读取，不能把PROGRESS旧快照、旧分支内容、旧HEAD绿灯或聊天摘要当作当前事实。
- 对每条旧分支逐项读取PR body、changed files、完整patch、精确head SHA、main对应文件Blob/语义、开放PR head/base依赖、分支保护状态及workflow引用。behind很多、时间久或文件同名均不能证明已被替代。
- 只有全部独有内容已进入main或明确无保留价值、PR已关闭/合并、无开放PR依赖且精确SHA未变化，才可登记为eligible。仍有独有代码/研究/证据的分支必须保留。
- 当前自动化仅对 docs/branch-quarantine-manifest.json 显式allowlist做只读审计；未登记分支不会被处理，eligible不等于已隔离。当前workflow无contents: write、无apply路径，不创建/删除任何ref。
- 实际archive/删除原分支及50天期满删除均未启用；必须另行取得Owner明确授权并单独审查部署写操作入口。未来隔离后如发现原分支重建、archive SHA变化、开放PR引用或隔离后workflow运行，标记HOLD_USED并停止后续删除。
- 未登记分支永远不会被自动删除；archive/quarantine仅是未来经授权后才可用的归档ref命名空间，当前审计不创建它。
- 当前只允许处理逐项证明完全替代的候选；权限错误、API未知、CI未启动均保留分支，不绕过保护。不得把候选登记、workflow配置或分支复制说成已隔离/已删除。
- 文档状态性段落必须注明as_of和source_main_sha；旧快照改标HISTORICAL_ONLY，不能保留“实时/当前”标题误导后续接手。
- 调用入口：AGENTS.md、本启动自检、ci/xiaoyi_full_mode_preflight.py必需文件/标记、tests/test_branch_quarantine.py正反回归、.github/workflows/branch-quarantine-retention.yml（复用现有Freshness所有成功PR/main-push/schedule运行；无新增cron、无写权限）。此workflow只管理显式allowlist，不是ChatGPT平台on-message Hook。

## U13_FUND_FACT_QUALITY_001｜U13 资金事实质量自检

任何 AI 接手、改动 U13 资金事实/窗口/板块联动，或用户提到「U13 资金事实质量」时，先确认：

1. 已读 `docs/U13_FUND_FACT_QUALITY_CONTRACT.md`，能说出四个方向各自解决什么：时间证据分层、历史窗口质量字段、多源符号校验、板块资金联动。
2. **时间证据分层**：`time_evidence_tier` 三档 + `availability_lower_bound` / `availability_upper_bound`；date-only 源用「15:00 收盘 ~ 首次观察」，绝不伪造发布时刻；`first_observed_at` 刷新时取最早，不被覆盖。
3. 窗口只**新增**描述统计（首尾日、日均、斜率、前后半段位移、成交额覆盖、`horizon_alignment`），不改 `net_amount` / `direction` / 既有判定。
4. 多源校验只比符号（`sign_only_no_arithmetic`）与同源内部一致性，绝不相加/相减/相除、绝不改写任一源；`provider_switches` 必须可见。
5. 板块联动由 U13 轮转生产 `sector_fund_flow_industry_daily`（`industry`），外呼受参数硬上限且仅 `normal` 模式非回放发起；**只比方向**，不与个股金额相加或算占比；失败只降级 UNKNOWN，不阻断个股窗口。
6. 不重造第二套资金源/窗口聚合/板块 taxonomy/证据等级/中央门禁；不改评分/阈值/调度/Secret/Runner/通知/交易/U08/`runtime-data`。
7. 契约已写 ≠ 规则已接线 ≠ 精确 HEAD CI ≠ 已合并 ≠ 云仓回写 ≠ 自然运行回执 ≠ 生产验收；困难与解决办法写入双仓自我学习箱。

## U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001｜U13 资金事实诊断余量覆盖对齐自检

任何 AI 接手、改动 `ci/snapshot.py::_safe_ci_coverage`、或用户提到「U13 资金事实诊断余量覆盖对齐」「u13 coverage 只剩 24 键」时，先确认：

1. 已读 `docs/U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_CONTRACT.md`，能说出本段只补「U13 已产出的受控标量诊断在回执/治理摘要/公开池三层可见」，不改评分与判定、不放宽自由文本边界、不改 `units/u13_fund_flow.py`。
2. 已用 AST 提取源码 coverage 顶层键并对照 `runtime-data`（`be4e746c`）35 份历史回执：U13 源码 52 键、21 次运行只见 24 键，27 个受控标量从未出现；登记前探针为回执层 0/27、治理摘要层 0/27、公开池层 2/27。`be4e746c` 属合并前运行，只作缺口实证。
3. 三层白名单（`ci/snapshot.py`、`ci/governance_summary.py`、`core/pool.py`）**同段登记 27 键**（pool 只追加 25 键）；`fund_flow_provider_by_symbol`（机内 dict 映射）及 `sampling_rule`/`broad_error`/`error`/`error_frame`/`consumed_facts`/`u08_position_t`/`written`/`published_to_pool` 仍被丢弃；不照抄 AST 全量、不扩到 U30/U26/U23/U24/U25。
4. 不回退段 92/95/96 成果：`fund_flow_time_evidence_full_timestamp_records`、`sector_industry_lookup_failed_this_run`、`sector_flow_failure_code`、`units_in_brief`、`kline_coverage` 仍在；pool/snapshot 长串仍受 `_MAX_TEXT` 截断，治理摘要按既有口径不截断普通字符串。
5. 区分「U13 资金事实质量」（段 92）、「回执层可读」（段 94）、「公开输出可读」（段 95）、「回执层 U27/U28 受控标量」（段 96）与本段；不改任何单元 `status` 判定/计数。
6. 契约已写 ≠ 规则已接线 ≠ 精确 HEAD CI ≠ 已合并 ≠ 云仓回写 ≠ 下一次自然回执 U13 coverage 完整 ≠ 生产验收；困难与解决办法写入双仓自我学习箱。

## RECEIPT_COVERAGE_ALIGNMENT_001｜回执层受控标量覆盖对齐自检

任何 AI 接手、改动 `ci/snapshot.py::_safe_ci_coverage`，或用户提到「回执层受控标量覆盖对齐」「u27/u28 coverage 被剥」时，先确认：

1. 已读 `docs/RECEIPT_COVERAGE_ALIGNMENT_CONTRACT.md`，能说出本段只补「单元已产出的受控标量在回执/治理摘要/公开池三层可见」，不改评分与判定、不放宽自由文本边界。
2. 已用 AST 提取源码 coverage 顶层键并对照 34 份历史回执：`u27_display` 源码 10 键、回执只见 2（`day`/`file`）；`u28_pre_layout` 源码 32 键、回执只见 5。三层白名单对 32 键探针全丢。
3. 三层白名单（`ci/snapshot.py`、`ci/governance_summary.py`、`core/pool.py`）**同段登记 32 键**；`sampling_rule`/`broad_error`/`error`/`error_frame`/`consumed_facts`/`u08_position_t`/`written`/`published_to_pool` 仍被丢弃；不照抄 193 键全量。
4. 不回退段 94/95 成果：`phase`/`skip_reason_code`/`index_failure_type`、`sector_flow_failure_code`/`sector_snapshot_order` 仍在；pool/snapshot 长串仍受 `_MAX_TEXT` 截断，治理摘要按既有口径不截断普通字符串。
5. 区分「回执层可读」（段 94）、「公开输出可读」（段 95）与「回执层 U27/U28 受控标量」（本段）；不改任何单元 `status` 判定/计数；其余单元的回执层漂移另立项。
6. 契约已写 ≠ 规则已接线 ≠ 精确 HEAD CI ≠ 已合并 ≠ 云仓回写 ≠ 下一次自然回执 U27/U28 coverage 完整 ≠ 生产验收；困难与解决办法写入双仓自我学习箱。

## PUBLIC_COVERAGE_ALIGNMENT_001｜公开输出覆盖对齐自检

任何 AI 接手、改动 `core/pool.py::_PUBLIC_NESTED_FIELDS` 或 `ci/governance_summary.py::SAFE_COVERAGE_FIELDS`，或用户提到「公开输出覆盖对齐」「公开池 coverage 被剥」时，先确认：

1. 已读 `docs/PUBLIC_COVERAGE_ALIGNMENT_CONTRACT.md`，能说出「公开输出覆盖对齐」只补「回执已登记的受控标量在池公开输出与治理摘要可见」，不改评分与判定、不放宽自由文本边界。
2. 已回读 34 份历史回执并重扫：pool 层曾剥 8 个单元共 24 键（u19 14→1、u13 7→2），治理摘要缺 8 键（U29 六键 + U28 两键）。
3. pool 白名单同段登记实测缺失 24 键 + 段 92 U13 17 键 + 段 93 U19 2 键（含 `sector_flow_failure_code`、`sector_snapshot_order`）；治理摘要白名单补 8 键。
4. 不回退安全边界：`error`/`error_frame`/`consumed_facts`/`u08_position_t`/`raw_note` 等仍被丢弃；长字符串仍受 `_MAX_TEXT` 截断；不照抄回执 `allowed` 全量。
5. 区分「回执层可见」（段 94）与「公开输出可见」（本段）；段 95 不改任何单元 `status` 判定/计数。
6. 契约已写 ≠ 规则已接线 ≠ 精确 HEAD CI ≠ 已合并 ≠ 云仓回写 ≠ 公开池 `latest.json` 完整 ≠ 生产验收；困难与解决办法写入双仓自我学习箱。

## CI_COVERAGE_VISIBILITY_001｜回执覆盖可见性自检

任何 AI 接手、改动 U17/U15 的 coverage 或三层 coverage 白名单，或用户提到「回执覆盖可见性」「coverage={}」时，先确认：

1. 已读 `docs/CI_COVERAGE_VISIBILITY_CONTRACT.md`，能说出「回执覆盖可见性」只解决「跳过/partial 原因在回执可读」，不改评分与判定、不放宽自由文本持久化。
2. 已回读自然回执：12-30 `ci_auction_*` 的 `u17_auction skipped coverage={}`（实际 `{"phase":"afterhours"}`）与 12-30 11:03 `ci_watchdog_*` 的 `u15_global_review partial coverage={}`（11 个受控标量全被剥空）。
3. 三层白名单同段登记：`core/pool.py::_PUBLIC_NESTED_FIELDS`、`ci/snapshot.py::_safe_ci_coverage`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS` 均含 13 个受控标量键；`index_error`/`global_news_feeds` 仍被丢弃。
4. U17 两个 skipped 分支写 `skip_reason_code`（`phase_outside_auction_window` / `no_watch_symbols`）；U15 写 `index_failure_type`（仅异常类名，成功为空串）。
5. 不分不清「跳过原因」（`phase`/`skip_reason_code`）与「失败原因」（`index_fetch`/`index_failure_type`）；`u17_auction skipped` 是时段边界不是故障。
6. 契约已写 ≠ 规则已接线 ≠ 精确 HEAD CI ≠ 已合并 ≠ 云仓回写 ≠ 下一次自然回执 coverage 非空 ≠ 生产验收；困难与解决办法写入双仓自我学习箱。

## SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001｜板块快照可用性自检

任何 AI 接手、改动板块资金快照读取或 U19/U13 的板块段，或用户提到「板块快照可用性」「U19 板块资金一直 false」时，先确认：

1. 已读 `docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md`，能说出「板块快照可用性」只解决「读得到 + 读全 + 标明排序口径」，不改评分与判定。
2. 已回读自然回执：`sector_flow_failure_category` → `sector_flow_failure_code` → `sector_snapshot_order`；了解历史 6 条 U19 回执里 `sector_flow_available` 从未 true、`sector_alignment_annotated` 恒 0。
3. 重试口径：仅 `snapshot_pagination` 失败、`stable_retry=True` 时以 `fid=f12`/`po=0` 重试一次，页数硬顶 6 页；传输/字段/响应失败不重试；稳定排序也不完整时继续 fail closed，不补零不截断。
4. 新键 `sector_flow_failure_code`、`sector_snapshot_order` 已在 `ci/snapshot.py` 与 `ci/governance_summary.py` 双白名单；U13 只把排序口径写入板块事实 quality，不新增 coverage 键。
5. 不换源、不启用 THS、不给 `snapshot_pagination` 之外的失败找借口；不在无证据时把「重试」说成「线上已恢复」。
6. 契约已写 ≠ 规则已接线 ≠ 精确 HEAD CI ≠ 已合并 ≠ 云仓回写 ≠ 下一次自然回执是否恢复 ≠ 生产验收；困难与解决办法写入双仓自我学习箱。

## MULTI_AI_OPEN_ITEMS_LEDGER_001｜未完成项与下一检查点台账自检

任何 AI 接手、用户问「还有多少未完成」或说「继续」时，先确认：

1. 已读 `docs/MULTI_AI_OPEN_ITEMS_LEDGER.md` 全页，并能说出 A/B/C/D 四类分层、B 类 5 项等待自然证据的完成判据、C 类 3 项未实现能力各是什么。
2. **先对账再答未完成**：已回读双仓 HEAD、开放 PR/Issue、云仓优化计划第一节、休眠规则审计、任务板 T4、`runtime-data` 分支树、当日反馈 index 与 `governance` 目录；不重造待办系统/第二套台账/派发器/自动核查器。
3. **没有证据写 UNKNOWN**：证据到达后先登记 SHA/Run/Job 再改为已完成，不补造、不把「等待」说成「做完」；台账已写 ≠ 证据已到达 ≠ 每日自动执行生效 ≠ 生产验收。
4. **不 run_now 不擅自合并**：P0-1 平台 CI 复验、P1-4 历史 PR 去重、阶段 2 schema 与 C 类能力只回读状态、不越权认领；开放 PR/Issue 只逐文件回读，不整支合并、不批量关闭。
5. 数字随并发窗口变化以本轮实测为准，历史段不追溯改写；并发窗口共享文档按「保留双方」解决。
6. 台账是只读状态分层登记，不是门禁、不是平台自动 Hook、不是调度器；不改变段 87 意图、段 89 揭盲时序与 8 阶段 checklist、段 90 三项必查与 `authorization_ref` 语义。
7. 困难与解决办法写入双仓自我学习箱。

## MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001｜共享池写入授权审核契约自检

任何 AI 接手，或准备把记录追加到云仓 `shared_pool/recommendations.jsonl` 前，先确认：

1. 已读 `docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md` 全页，并能说出「三项必查」「`authorization_ref` 六字段」「写入流程第 3 步前的审核关卡」各是什么。
2. 已对账既有唯一入口（云仓 README 硬边界六条与写入流程 4 步、`core/multi_ai_pool.py` 白名单、段 51 映射表与段 65 B 类字段、成员表 `status`/`provenance`、段 86 授权审核先例、段 89 运营契约），不重造平行共享池/中央审核器/身份认证入口/第二套字段 schema。
3. 三项必查逐项核验：① 身份与授权引用（成员表登记、`status`、`authorization_ref`）② 字段白名单（A/B/C 分类、C 类不落池、幂等键不冲突）③ 非买卖建议/非 U08/非 Secret（硬边界六条）；任一项未通过即不写入并在当日反馈如实登记。
4. `authorization_ref` 六字段只作可复核只读引用，不携带凭证、不自动拉取、不冒充数字签名或身份核验；不可核验写 `UNKNOWN`，不臆造历史授权；与段 89 `consumer_refs` 互不替代。
5. 审核是人工/授权动作，不是定时触发或平台自动 Hook；写后回读 SHA，确认历史 160 条/154 条 provenance、`index.jsonl` 与 digest 逐字不变。
6. 三项必查不是评分、不是席位加权、不按账号数裁决；不改变段 89 揭盲时序、8 阶段 checklist 与「选最优」语义。
7. 困难与解决办法写入双仓自我学习箱；契约已写 ≠ 每次写入已自动审核 ≠ 身份认证已实现 ≠ 每日自动执行已生效 ≠ 生产验收。

## MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001｜多 AI 长期对比运营契约自检

任何 AI 接手或准备做「每日反馈 / 揭盲 / 比较 / 后续表现 / 选最优 / 自我学习」动作时，先确认：

1. 已读 `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md` 全页，并能说出「每日最小节奏约定」「8 阶段 checklist」「`consumer_refs` 六字段」三项各是什么。
2. 已对账既有唯一入口（每日反馈生成器、对比审计 `comparison_layering_attribution`、云仓共享池、U26 只读消费方），不重造平行系统、不新建中央揭盲器或调度器。
3. 时序铁律：**先锁定 → 后揭盲 → 再比较**；揭盲是人工/授权审核动作，不是定时触发；未锁定即见他人输出须标 `NON_BLIND`，不冒称 `INDEPENDENT`。
4. 对比按 `independence_status` 四态分组不混算；后续表现只接受 T+1/T+3/T+5/T+10 布尔窗口标记、不计算收益、不臆造行情；154 条历史同源抽取不得作为独立样本。
5. 「选最优」是长期可复核、经 Owner 审查的候选改进，进入 U26 自我学习与双仓自我学习箱；不投票、不自动改策略/权重/阈值/推荐、不覆盖单元输出。
6. 8 阶段（HOST_STARTED → WRITEBACK_AUTHORIZED）每阶段无证据写 `UNKNOWN`，不跳级；写后回读 SHA，困难与解决办法写入双仓自我学习箱。
7. 这是会话启动纪律与运营约定，不是平台自动 Hook；文档已写 ≠ 每日自动执行已生效 ≠ 身份认证已实现 ≠ 生产验收。

## MULTI_AI_OWNER_INTENT_ONBOARDING_001｜接手先读 Owner 意图自检

任何 AI 接手或用户说「继续」时，先确认：

1. 已读 `docs/MULTI_AI_PARTICIPATION_INTENT.md` 全页，并能用四句话复述：差异是输入不是噪声 / 每天按原有节奏反馈到云仓共享池、无新增也反馈 / 长期比「思维与为什么选这个票」、选最优 / 自我学习让整个大系统升级但不投票不覆盖不自动改策略。
2. 已确认「意图层」（Owner 说的性格/模型差异）与「验证层」（§39 身份四层、独立性四态、不预设固定人格）不矛盾；不因读不懂意图就新建平行共享池、中央调度器、推荐器、身份认证入口或第二套反馈包。
3. 已回读 `PROGRESS.md` 顶部最新段、`docs/blueprint.md` §14 一览表与 §39 意图导读 / §45.34、云仓 `shared_pool/README.md`；旧快照不作当前状态。
4. 困难、解决思路、解决办法写入双仓自我学习箱；问题查云仓 `ERROR_BOX.md`，办法查 `SUCCESS_CASES.md`。
5. 这是会话启动纪律，不是平台自动 Hook；宿主未自动加载 AGENTS.md 时须由宿主显式加载入口。文档已写 ≠ 每日自动执行已生效 ≠ 身份认证已实现。

## MULTI_AI_PARTICIPANT_BOOTSTRAP_001｜新AI席位加入自检

新AI首次进入仓库、收到项目任务或从其他沙箱续接时，逐项确认：

0. 已完成 `MULTI_AI_OWNER_INTENT_ONBOARDING_001` 意图自检（读一页纸并复述四句话）。
1. 已读取根目录 AGENTS.md。宿主未自动加载AGENTS.md时，必须由该宿主的项目指令/启动配置显式加载本入口；不能把仓库文件存在等同于宿主已加载或AI已被唤醒。
2. 已读取蓝图第39.9–39.12节、共享池契约第6–10节、对应意见存储隐私审查档案、PROGRESS中的MAI-ACCOUNT状态和当前 registry.py 的U01–U29登记，并识别本任务适用的单元规则。
3. 已区分宿主账号身份、席位身份、模型身份和运行环境。未登记席位默认UNREGISTERED / READ_ONLY；身份未经验证时保持只读；模型/运行环境无法验证时标记unknown。
4. MULTI_AI_INDEPENDENT_INFERENCE_001：共享事实，不继承他人推荐。输入只包含获准的共享事实快照和规则；没有把其他席位的候选、评分、理由、排序或共识带入盲测前输入。若已接触同伴推荐，明确标记非盲/非独立。
5. 已先锁定本席位输出，再揭盲比较；记录run_id、snapshot_id、as_of、规则版本、模型模式和生成来源。
6. 写回前确认身份认证与写入授权；只读席位不得写共享池。

以上是席位本地启动自检，不是中央控制器。宿主不支持仓库指令自动加载时，仍需由该宿主显式配置项目入口；本仓库不能远程唤醒或强制控制第三方AI。

## MULTI_AI_OPINION_STORAGE_PRIVACY_001｜多AI完整意见存储安全自检

1. 已区分公共事实输入、结构化共享推荐与U26逐单元完整研究意见；不把它们合并成重复公共池。
2. 已确认xiaoyi-astock及runtime-data分支公开可读；原始raw_opinion和自由文本不得写入公开runtime-data。
3. 已确认authenticated_ai_id参数不是远端认证；结构化字段检查不是自由文本DLP。没有真实认证、DLP与受控私有存储时，完整意见只留在各席位隔离区。
4. 已审阅PR #57的独有实现、旧父线、快照白名单与测试SHA；仅作选择性移植参考，不整支合并、不原样移植公开快照写入。
5. 原始raw_opinion不得写入公开runtime-data；authenticated_ai_id不是远端身份认证。


## MULTI_AI_STRUCTURED_LEDGER_001｜U26账本接手检查（2026-12-29）

- 读取 `core/ai_feedback.py` 与U26集成方法，确认只接收枚举化结构字段，不存在raw_opinion/自由文本字段。
- 所有AI身份必须显示为 `self_asserted_unverified`，除非未来真实认证服务有独立证据；不得把参数比对或ai_id标签称为认证。
- 核对 `ci/snapshot.py` 只允许生产结构化JSONL进入runtime-data；test文件、自由文本和U08仍被排除。
- 逐条验证同快照严格对照、date_only_unverified不计胜负、追加账本完整性、幂等和冲突拒绝。
- 外部AI自动运行、只读权限、真实认证、后续OutcomeLabel效果评估未接通时必须保留未实现状态。



## ONE_TIME_BRANCH_QUARANTINE_001｜接手验证

- PR #39/#57原分支ref已删除，精确SHA保存在archive/quarantine，manifest状态quarantined。
- 一次性apply workflow已移除；当前branch-quarantine-retention workflow仍只读。
- 不得复用本次旧授权去删除其他分支；未来每次删除都必须重新获得Owner明确授权并进行精确SHA/PR依赖/保护状态审计。


## MULTI_AI_DAILY_FEEDBACK_001｜多 AI 每日反馈接手检查（2026-12-30）

- 接手时先确认多 AI 参与选股系统已存在（U26 / core.multi_ai_pool.py / ci/multi_ai_xiaoyi1_emit.py / ci/multi_ai_pool_export.py / ci/multi_ai_compare_audit.py），不得重复造轮子或另建平行共享池、中央调度器。
- 每日续接按 `python ci/multi_ai_daily_feedback.py --feedback-date <日期>` 生成只读反馈包；检查 `FEEDBACK_STATUSES`、幂等键 `ai_id+unit_id+data_date+symbol+box`、`u08_position_t` 拒绝、字段白名单与 reason ≤200 字。
- 无当日推荐记录时保持 `feedback_no_new_records`，明确"不臆造选股、不复制历史记录冒充当日推演"；`--as-of` / `--source-main-sha` 只透传已核实事实，缺省不猜。
- 回写云仓 `shared_pool/daily_feedback/` 须 Owner 授权审核并回读 SHA；工具只读生成、文档或工具存在不等于每日自动执行已生效；私仓无 Actions 额度，回写仅为资料权威回写，不宣称私仓运行或验收。
- 状态分层：只读生成 / 授权审核回写 / 精确 HEAD CI / 真实自然 schedule 回执 / 每日自动执行生效互不冒充；不产生回执、不触发调度、不启用新触发器。

## MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001｜本席位称呼接手检查（2026-12-30）

- 接手时先确认多 AI 参与链路与云仓 `shared_pool/README.md` 成员表、每日反馈契约已存在，不得另建平行共享池、中央调度器或身份认证入口。
- 中文称呼「混元13」只作 `display_name`；稳定 `ai_id=hunyuan13` 须通过 `core.multi_ai_pool.AI_ID_RE`，不进幂等键、不写 `recommendations.jsonl`。
- 每日续接按需运行 `python ci/multi_ai_seat_identity.py --ai-id hunyuan13 --display-name 混元13 --member-table <云仓 README> --format md` 生成只读席位身份卡；核对 `SEAT_STATUSES` / `IDENTITY_AUTH_STATES` / `INDEPENDENCE_STATES` / `WRITE_ACCESS_STATES` bounded 常量。
- 真实身份认证入口未实现（五道安全门第 1 门），`identity_auth_verified=False`、独立性 `UNVERIFIED`、`write_access=read_only`、`recommendations_written=0`；不宣称独立推演/盲测/模型身份已核验。
- 状态分层：席位别名登记 / 只读身份卡 / 精确 HEAD CI / 真实自然 schedule 回执 / 每日自动执行生效 / 生产验收互不冒充；零网络、不自动写云仓、不产生回执、不触发调度、不启用新触发器。

## MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001｜席位桥接接手检查（2026-12-30）

- 接手时先确认每日反馈生成器、席位身份卡与云仓成员表已存在，不得另建第二套反馈包或平行共享池。
- 每日续接按需加 `--seat-ai-id hunyuan13 --seat-member-table <云仓 README>`；核对 `SEAT_BRIDGE_STATES` / 11 项字段白名单、五节 `##` 结构不变、digest 不受席位桥接影响。
- 不合规 ai_id 判 `seat_card_invalid_ai_id`；不传参数时 `seat_card_omitted`，旧契约逐字不变。
- 席位状态不构成推荐、不构成身份认证；`writes_recommendations=False`、`recommendations_written=0`；不宣称独立推演/盲测/模型身份已核验或私仓运行。
## FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001｜自然回执增量接手检查（2026-12-30）

- 接手时先回读 runtime-data 与开放 PR；用已核实基线 run_id 集合运行 `ci/fund_attitude_promotion_evidence.py --baseline-runs`，不臆造基线、不访问 GitHub。
- 核对 `DELTA_VERDICTS` bounded 常量、`target_units` 是否从 59-J `next_expected_groups` 派生、`new_runs` 是否仅文件级事实透传。
- 新增自然回执须如实登记为窗口推进，但非目标组回执不得说成三标记齐备；`decision_ready` 与 59-B 证据前提不受本层影响。
- 状态分层：只读增量归因 / 精确 HEAD CI / 真实自然 schedule 回执 / 生产验收互不冒充；不 dispatch、不 rerun、不 cancel。
## U27_REPORT_WINDOW_DELIVERY_001｜U27定时报告类型与独立窗口（长期规则）

- U27报告生成与通知外发必须分层：报告文件生成成功不等于报告已入队、渠道已接受或设备已送达。
- 调度组职责固定：`premarket`末尾运行U27并生成`morning_report`；`close`末尾运行U27并生成`close_watch_report`；`afterhours`末尾运行U27并生成`closing_report`。watchdog合并补跑时，U27仍只运行一次，并按补跑组优先级`afterhours > premarket > close`选择报告类型。
- 北京时间窗口（仅`core.clock.market_context()`确认交易日时有效）：`morning_report` 08:30–08:55；`close_watch_report` 14:30–14:59；`closing_report` 15:05–15:30。
- 只有上述显式类型的报告可以使用对应非连续竞价窗口；普通盘中事件、推荐和异动仍必须使用`is_market_notification_window()`。不得用`force`、全局放开或伪造消息类型绕过。
- 报告必须同日生成、文件存在、当前处于本类型窗口才可入队；worker和每个provider发送入口都复核同一类型窗口。过窗报告标记`expired_window`，不得跨日补发；日历unknown保持静默。
- 14:35必须是独立close cron（UTC `35 6 * * 1-5`），盘中09:35/10:35/11:35/13:35使用独立intraday cron；旧合并cron仅保留兼容解析。若14:35 schedule漏投，外部watchdog在14:50按既有catchup窗口补跑close。
- 双重opt-in、worker CLI `--confirm-external-delivery`、渠道凭据和收件目标边界保持不变。此规则不授权改Secret、仓库变量、收件人或真实设备测试。
- 回归必须覆盖：三个窗口正反边界、普通事件仍被交易时段门禁阻断、报告幂等入队、报告过窗不发送、premarket/close/afterhours组包含U27且U27最后执行、14:35 cron与schedule registry一致。
### U27_REPORT_WINDOW_DELIVERY_001 启动核验
- 对照 `.github/workflows/scheduled-run.yml` 与 `ci/schedule_registry.py`：14:35独立close cron；GitHub watchdog的08:47、14:47、15:27 tick与独立Work cron的08:50、14:50、15:20 dispatch是不同触发源，分别可在早报、尾盘观察、收盘复盘窗口内补跑对应组；08:40 premarket、14:35 close、15:10 afterhours均将U27排在本组最后。
- 对照 `core/clock.py`、`core/notifications.py`、`units/u27_display.py`：报告类型、文件、入队键、发送窗口一致；普通事件仍使用原交易时段门禁。
- 对照通知回执：生成、入队、provider accepted、设备实际收到分别记录；无回执不推断成功。
- PushPlus code 200 只证明服务端收到了异步请求；查询 `shortCode` 需先用用户 token + `secretKey` 获取短时 AccessKey、启用开放接口并配置安全 IP。当前没有 AccessKey 刷新/查询/回调接收链路；provider 查询状态 `status=2` 仅表示「已发送」，多渠道还要检查 `errorMessage`；仍不等于手机设备实收。不读取/修改 Secret，不把 `PUSHPLUS_TOKEN` 擅自当作用户 token、secretKey 或 AccessKey。
- 新鲜度复核不能只看输出日期：核对输出 `data_date`、每个底层 `fact_ref.data_date`、完整 `source_timestamp` 与 `quality_status`。盘前A股事实日期允许目标交易日或本地交易日历确认的上一交易日；尾盘/收盘A股事实日期要求目标日；全球指数/新闻来源时间允许上一交易日至目标日。只有 `quality_status=ok` 且日期落在报告窗口内才标记 fresh；已知超窗为 stale，缺失/不完整/非 ok 为 unknown；不以采集时间替代来源时间。
- source_timestamp必须是完整日期时间，且北京时间日期必须匹配报告目标日；quality_status必须为ok才可标记fresh。回读U27报告文本中的 `freshness_reason` / `stale_input`，并检查机器可读 `source_timestamp` / `quality_status` 经 `core.facts.public_ref()` → `core.pool` 安全白名单 → U27 的透传链。

## FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001｜断点续传证据检查点接手检查（2026-12-30）

- 接手时先回读 PROGRESS 顶部最新段、§45.21、runtime-data 与开放 PR；确认 `ci/fund_attitude_promotion_evidence.py` 已是 59-A/59-C/59-D/59-E/59-I/59-J/段 71 的唯一入口，不另建平行观测器。
- 按需运行 `python ci/fund_attitude_promotion_evidence.py --logs-dir <真实回执只读目录> --days 3 --post-merge-since <已核实边界> --checkpoint-date <已核实日期> --format json`；核对 `CHECKPOINT_STATES` bounded 六态、`CHECKPOINT_NOTES` / `CHECKPOINT_NEXT_HINTS` 全覆盖、`checkpoint_annotation` 单一语义源、`consistency_check` 第 7 参数可选且旧契约不变。
- 缺 `--checkpoint-date` 或边界未核实时只能是 `checkpoint_unconfigured`，不臆造「今天」、不以 head_sha 断言代码版本；`awaiting_expected_group_receipt` 是可判定的等待状态，不是调度通道缺失，仍按 E-54 不 dispatch、不 rerun、不 cancel。
- `checkpoint_ready` 不等于升格批准；59-B 仍以 `decision_ready=True` 且 caveats 为空为证据前提。检查点判定 / 精确 HEAD CI / 真实自然 schedule 回执 / 生产验收互不冒充。
- 状态分层：只读检查点 / 规则已接线 / 精确 HEAD 测试通过 / 已合并 / 生产运行验证逐级标记，不跨级宣称。

## NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001｜通知回执状态分层接手检查（2026-12-30）

- 接手时先确认 `ci/notification_outbox_audit.py` 是 U27 outbox 回执概览的唯一入口；云仓 `governance/task-index-operational-activity.mjs` 只做脱敏摘要，不另建平行观测器、不联网取云仓摘要。
- 按需运行 `python ci/notification_outbox_audit.py --dir <只读outbox目录> --now <已核实ISO时间> [--days <N>] [--governance-summary <调用方显式提供的脱敏摘要JSON>]`；核对 `DELIVERY_LAYER_STATES` 五态 / `CROSS_REPO_STATES` 六态与 `mismatch_keys`、`next_check_hint`；不传摘要时旧输出契约逐字不变。
- **provider 接受不等于设备送达**：`device_delivery_proven=False`、`provider_acceptance_is_device_delivery=False`；accepted 只是服务商接受，设备实际收到须有独立证据；回执生成 / 入队 / provider accepted / 设备收到 / 摘要 / CI / 合并 / 生产验收逐层记账。
- 摘要缺省即 `summary_not_supplied`，不自行 fetch；`complete` 非 True 或形状非法则 fail closed；`days == window_days` 才作指示性计数比对，窗口语义不等价即 `window_scope_mismatch`，不误报不一致；`counts_aligned` 不是送达证明。
- 放在 `--dir` 内的摘要文件由 `load_messages(exclude_names=...)` 排除，不得被误读成回执；不改 U27 default-off、双重 opt-in、市场窗口、渠道凭据或收件目标，不发送真实通知。

## MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001｜多 AI 对比独立性分层接手检查（2026-12-30，第七十六段）

- 接手多 AI 参与选股系统时先对账：`ci/multi_ai_compare_audit.py` 已存在；`core/multi_ai_pool.py` 的 `AI_ID_RE` / `ISO_TIME_RE`、云仓 `shared_pool/README.md` 契约第 13 节 independence 四态与 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` P1-1/P1-2 是唯一语义源，不另建平行比较器、共享池或中央调度器。
- **同源抽取不得混算为独立共识**：154 条历史记录均为 `main_system_output_extraction`，不得当 `INDEPENDENT` 样本；`comparison_layering_attribution` 只按调用方显式标注分组，未标注 ai_id 单列、不折叠进 `UNVERIFIED`，不从文风/评分/推荐差异反推独立性。
- 标注缺省即 `manifest_not_supplied`，不自行 fetch 云仓；`MANIFEST_KEYS` 五键白名单、非法 ai_id/类别/时间/窗口一律 fail closed；`build_comparison` 第 3 参数可选、旧输出契约逐字不变，分层注解不改 `counts`。
- 恒 `independence_verified=False`、`independent_inference_claimed=False`、`blind_test_claimed=False`、`counts_are_consensus_evidence=False`、`outcome_verified=False`、`asserts_performance=False`、`non_gate=True`；`locked_before_reveal_declared` 只是声明顺序，不等于揭盲已核验；T+1/T+3/T+5/T+10 只接受布尔窗口标记，不计算收益、不臆造行情。
- 状态分层：对比计数 / 独立性分组 / 锁定→揭盲时序 / 后续表现声明 / 精确 HEAD CI / 合并 / 生产验收互不冒充；不开放外部 AI 写入、不改 schema/白名单、不追溯改写历史记录。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001｜每日反馈对比独立性桥接接手检查（2026-12-30，第七十七段）

- 接手多 AI 参与选股系统时先对账：段 69 `ci/multi_ai_daily_feedback.py` 是每日反馈唯一入口，段 72 `seat_bridge_section` 已桥接席位身份卡，段 76 `ci/multi_ai_compare_audit.py::comparison_layering_attribution` 是独立性分层唯一语义源；按 `RULE_TO_CALLSITE_CLOSURE_001` 只扩展同一反馈入口，不另建第二套反馈包/共享池/中央调度器。
- 按需运行 `python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <调用方显式提供的段76分层结果JSON> --format json`；核对 `INDEPENDENCE_BRIDGE_STATES` 三态、7 项 `INDEPENDENCE_BRIDGE_FIELDS` 白名单映射、`by_independence_counts` 四态分组计数与 `next_check_hint`；不传标注即 `annotation_not_supplied`，旧输出契约、digest 源与五节 `##` 结构逐字不变。
- **分层结果只做只读透传**：标注必须由调用方显式提供，缺省不自行 fetch 云仓、不从反馈包自身反推独立性；`INDEPENDENCE_BRIDGE_FLAGS` 12 项标志在段 76 结果中必须恒 False、`non_gate` 恒 True，任何抬升/缺失/非法形状一律 `annotation_shape_invalid` 且只记状态不纳入字段。
- 恒 `writes_recommendations=False`、`auto_write_to_cloud=False`、`produces_receipts=False`、`triggers_schedule=False`、`asserts_performance=False`、`counts_are_consensus_evidence=False`、`independence_verified=False`、`outcome_verified=False`；`annotation_included` 不等于独立推演、揭盲或收益已核验；154 条 `main_system_output_extraction` 历史记录不得混算为独立共识。
- 状态分层：分层结果产出 / 只读透传进反馈包 / 精确 HEAD CI / 合并 / Owner 授权回写 / 每日自动执行生效 / 真实行情核验互不冒充；不新增 `##`/`###` 章节、不改 `boundary`/`seat_bridge`、不开放外部 AI 写入、不改 schema/白名单、不追溯改写历史记录。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001｜标注覆盖对账与分支清理接手检查（2026-12-30，第七十八段）

- 接手时先对账：段 77 的 `independence_bridge_section` 只做白名单透传，不校验段 76 标注覆盖的 ai_id 与**本反馈包实际观测到的 ai_id** 是否一致；按 `RULE_TO_CALLSITE_CLOSURE_001` 只扩展同一入口，不另建第二套反馈包/平行共享池/中央调度器/身份认证入口；`docs/audit/2026-12-30-branch-cleanup-audit.md` 是旧分支复核清理的唯一权威台账。
- 按需运行 `python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76结果JSON> --independence-observed-ai-ids <逗号分隔ai_id 或 @JSON文件> --format json`；核对 `COVERAGE_STATES` 六态、`observed_ai_ids` / `missing_in_annotation` / `extra_in_annotation` / `annotation_covers_observed` 与 `coverage_hint`。
- **标注覆盖只对账不裁决**：观测集合必须由调用方显式提供，零 IO/零网络/无时钟、不重复解析共享池或对比报告、不自行 fetch 云仓；形状非法（非容器/元素非 str/ai_id 不合规）即 `coverage_shape_invalid`，集合不一致即 `annotation_scope_mismatch` 并单列 missing/extra，fail closed 不把该标注视为本包有效证据。
- 不传第 2 参数时桥接输出与段 77 逐字不变，不传标注时反馈包无 `independence_bridge` 键、digest 源与五节 `##` 结构不变；Markdown 只在「四、证据分层与运行事实」追加一行只读标注，不新增 `##`/`###` 章节。恒 `counts_are_consensus_evidence=False` / `independence_verified=False` / `outcome_verified=False` / `non_gate=True`；`annotation_covers_observed=True` 只表示覆盖一致，不代表独立性、揭盲或收益已核验。
- 多平台多线并发纪律：开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面与本地锁；删除远程分支仅当「HEAD 是 main 祖先 + 关联已合并 PR + 无开放 PR」三条全中，分批 ≤10 且逐批核对 SHA；关联开放 PR、`archive/quarantine/*` 归档、含独有提交的分支一律保留标记，恢复方式 `git push origin <HEAD SHA>:refs/heads/<分支名>`。
- 状态分层：标注覆盖对账 / 分支复核清理 / 台账登记 / 精确 HEAD CI / 合并 / 资料权威回写 / 生产验收互不冒充；并发窗口内容以「保留双方」解决冲突，不覆盖协作者段落。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001｜分组归属一致性对账接手检查（2026-12-30，第七十九段）

- 接手时先对账：段 69 `ci/multi_ai_daily_feedback.py` 是每日反馈唯一入口，段 76 `comparison_layering_attribution` 是分层唯一语义源，段 77 `independence_bridge_section` 只做白名单透传、段 78 `_independence_coverage` 只做覆盖对账；按 `RULE_TO_CALLSITE_CLOSURE_001` 只扩展同一入口，不另建第二套反馈包/平行共享池/中央调度器/身份认证入口；`docs/audit/2026-12-30-branch-cleanup-audit.md` 仍是旧分支复核清理唯一权威台账。
- 按需运行 `python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76结果JSON> [--independence-observed-ai-ids <逗号分隔或@JSON>] --independence-group-parity --format json`；核对 `GROUP_PARITY_STATES` 七态、`group_ai_ids_by_class` / `group_ai_ids_union` / `missing_in_groups` / `extra_in_groups` / `duplicate_group_ai_ids` / `undeclared_in_group_ai_ids` / `group_ai_ids_aligned` 与 `group_parity_hint`。
- **分组归属只对账不裁决**：`annotation_covers_observed_ai_ids`（段 78）成立不代表分组计数可信；本段独立校验「四态分组 ai_id ↔ declared/undeclared」归属，形状/计数形状/重复/未标注混入/集合不一致优先级固定，一律 fail closed 只记状态、不抬升证据等级、不合并或求和 `agreements` / `ai_only`。
- 开关缺省时段 77/78 桥接输出、旧契约、digest 源与五节 `##` 结构逐字不变，Markdown 只在「四、证据分层与运行事实」追加一行；恒 `group_counts_are_consensus_evidence=False` / `group_parity_non_gate=True` / `group_parity_is_gate=False`，不覆盖桥接既有 `counts_are_consensus_evidence` / `independence_verified` / `outcome_verified` / `non_gate` 键；`group_parity_verified` 不等于独立推演、揭盲或收益已核验。
- 多平台多线并发纪律沿用段 78：开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面与本地锁；删除远程分支须三条件同时成立并二次独立复核、分批 ≤10、逐批核对 SHA；本段自身分支收尾按同条件复核后删除或标记并登记台账。
- 状态分层：分组归属对账 / 接线守卫 / 精确 HEAD CI / 合并 / 资料权威回写 / 生产验收互不冒充；并发窗口内容以「保留双方」解决冲突，不覆盖协作者段落。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001｜分层状态字段自洽对账接手检查（2026-12-30，第八十段）

- 接手时先对账：段 69 `ci/multi_ai_daily_feedback.py` 是每日反馈唯一入口，段 76 `comparison_layering_attribution` 是分层唯一语义源，段 77 只做白名单透传、段 78 `_independence_coverage` 只做覆盖对账、段 79 `_independence_group_parity` 只做分组归属对账；按 `RULE_TO_CALLSITE_CLOSURE_001` 只扩展同一入口，不另建第二套反馈包/平行共享池/中央调度器/身份认证入口；`docs/audit/2026-12-30-branch-cleanup-audit.md` 仍是旧分支复核清理唯一权威台账。
- 按需运行 `python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76结果JSON> [--independence-observed-ai-ids <逗号分隔或@JSON>] [--independence-group-parity] --independence-coherence --format json`；核对 `COHERENCE_STATES` 六态、`expected_layering_state` / `observed_layering_state` / `nonempty_independence_classes` / `outcome_state_observed` / `outcome_horizons_observed` / `coherence_aligned` 与 `coherence_hint`。
- **分层字段只对账不裁决**：`annotation_covers_observed_ai_ids`（段 78）与 `group_parity_verified`（段 79）成立不代表透传状态字段彼此自洽；本段按段 76 唯一判定式从四态分组非空类别机械重算期望 `layering_state`，并显式拦截不可达的 `reveal_shape_invalid` / `outcome_shape_invalid` 与「无后续表现数据却声明窗口」，形状/重算/揭盲/窗口优先级固定，一律 fail closed 只记状态、不抬升证据等级、不合并或求和 `agreements` / `ai_only`。
- 开关缺省时段 77/78/79 桥接输出、旧契约、digest 源与五节 `##` 结构逐字不变，Markdown 只在「四、证据分层与运行事实」追加一行；恒 `coherence_is_consensus_evidence=False` / `coherence_non_gate=True` / `coherence_is_gate=False`，不覆盖桥接既有证据纪律键；`coherence_verified` 不等于独立推演、揭盲或收益已核验。
- 多平台多线并发纪律沿用段 78：开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面与本地锁；删除远程分支须三条件同时成立并二次独立复核、分批 ≤10、逐批核对 SHA；本段自身分支收尾按同条件复核后删除或标记并登记台账。
- 状态分层：字段自洽对账 / 接线守卫 / 精确 HEAD CI / 合并 / 资料权威回写 / 生产验收互不冒充；并发窗口内容以「保留双方」解决冲突，不覆盖协作者段落。


## EVIDENCE_DRIVEN_PROGRESS_001｜证据驱动推进与反空转接手检查

- 每轮先读取权威入口与当前远端状态；历史记忆只导航，不代替实时main/PR/HEAD/CI/回执回读。
- 同一根因连续两轮没有新证据，必须停止原样重复并切换排查路线；只有直接依赖可等待，其他独立任务继续。
- 区分已检查、已修改、精确HEAD测试通过、已提交、已合并、已部署/调度、自然运行、生产运行、真实设备收件；provider accepted不等于设备送达。
- 其他窗口/AI只有实际心跳、提交、日志或明确started/accepted回执才可标记进行中；平台不能远程唤醒休眠聊天窗口时，明确限制并给出可粘贴接续指令。
- 每轮留下可回读产出、阻塞证据、失败路线、替代路线和下一复查条件；共享文件单写者，main前进后刷新分支并在最终HEAD重测。
- 普通代码/文档/隔离测试/只读审计继续推进；未经单独授权不触碰生产workflow、cron、Runner权限、Secret、运行数据、真实通知或交易。
- 规则接入：AGENTS.md 的 EVIDENCE_DRIVEN_PROGRESS_001；本地只读启动门 `python ci/xiaoyi_full_mode_preflight.py --root .` 只验证规则文件/标记，不冒充GitHub或生产状态核验。

## 段 81 来源声明相容对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001）

- 手里有段 76 分层结果并用段 77 桥接时，段 78 覆盖、段 79 分组归属、段 80 字段自洽**都不看 provenance**；须显式开启 `--independence-provenance-parity` 复核来源声明与四态分组非空类别是否相容，不靠前三层通过推断来源成立。
- 读 `provenance_parity_state` / `provenance_parity_note` / `provenance_observed` / `provenance_independent_ai_ids` / `provenance_extraction_ai_ids` / `provenance_nonempty_classes` / `provenance_aligned`；六态 bounded、NOTES/HINTS 全覆盖、fail closed 只记状态。
- **来源声明只对账不裁决**：`provenance_parity_verified` 不代表独立推演、揭盲完成或收益结论成立；恒 `provenance_is_consensus_evidence=False` / `provenance_non_gate=True` / `provenance_is_gate=False`；只扩展 `ci/multi_ai_daily_feedback.py` 唯一入口，可选开关缺省时段 77/78/79/80 输出、digest 与五节 `##` 结构逐字不变。
- 接线守卫：`tests/test_multi_ai_daily_feedback_provenance_parity.py` 81 tests、preflight 两个必需标记列表 128 → 132/132、workflow paths 182 → 183、AGENTS 规则段、deployment 第十四节、blueprint §45.28、PROGRESS 第八十一段、双仓自我学习档案；并发窗口内容以「保留双方」解决冲突，不覆盖协作者段落。

## 段 82 成员身份互斥完备对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001）

- 手里有段 76 分层结果并用段 77 桥接时，段 78 覆盖、段 79 分组归属、段 80 字段自洽、段 81 来源相容**一律用 set() 折叠重复项**；须显式开启 `--independence-membership-parity` 复核 `declared_ai_ids` / `undeclared_ai_ids` / `outcome_horizons_declared` 的重复、已标注与未标注互斥、未标注与本包观测集合相容，不靠前四层通过推断成员身份成立。
- 读 `membership_parity_state` / `membership_parity_note` / `membership_declared_ai_ids` / `membership_duplicate_declared` / `membership_overlap_ai_ids` / `membership_undeclared_in_observed` / `membership_aligned`；八态 bounded、NOTES/HINTS 全覆盖、17 项 `membership_` 前缀白名单，fail closed 只记状态；观测集合复用 `--independence-observed-ai-ids`，不新增输入通道。
- **成员身份只对账不裁决**：`membership_parity_verified` 不代表独立推演、揭盲完成或收益结论成立；恒 `membership_is_consensus_evidence=False` / `membership_non_gate=True` / `membership_is_gate=False`；只扩展 `ci/multi_ai_daily_feedback.py` 唯一入口，可选开关缺省时段 77/78/79/80/81 输出、digest 与五节 `##` 结构逐字不变。
- 接线守卫：`tests/test_multi_ai_daily_feedback_membership_parity.py` 87 tests、preflight 两个必需标记列表 132 → 136/136、workflow paths 183 → 184、AGENTS 规则段、deployment 第十四节、blueprint §45.29、PROGRESS 第八十二段、双仓自我学习档案；按并发窗口 #373 四向口径把规则 ID 同时登记在 AGENTS 正文、本自检正文与两个必需标记元组。

## 段 83 计数席位守恒对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001）

- 手里有段 76 分层结果并用段 77 桥接时，段 79 只验 `agreements`/`ai_only` 为非负整数、段 80/81/82 只看类别非空、状态字段、来源声明与成员列表；须显式开启 `--independence-count-seat-conservation` 复核四态分组计数与席位的两条必要不变量（空席位零计数、类内行计数不低于席位数），不靠前六层通过推断计数与席位一致。
- 读 `conservation_state` / `conservation_note` / `conservation_seats_by_class` / `conservation_counts_by_class` / `conservation_empty_agreements_classes` / `conservation_empty_ai_only_classes` / `conservation_below_lower_bound_classes` / `conservation_aligned`；六态 bounded、NOTES/HINTS 全覆盖、15 项 `conservation_` 前缀白名单，fail closed 只记状态；只做类内下界判定，不跨类别汇总、不把计数当共识证据。
- **计数席位只对账不裁决**：`conservation_verified` 不代表独立推演、揭盲完成或收益结论成立；恒 `conservation_is_consensus_evidence=False` / `conservation_non_gate=True` / `conservation_is_gate=False`；只扩展 `ci/multi_ai_daily_feedback.py` 唯一入口，可选开关缺省时段 77/78/79/80/81/82 输出、digest 与五节 `##` 结构逐字不变。
- 接线守卫：`tests/test_multi_ai_daily_feedback_count_seat_conservation.py` 89 tests、preflight 两个必需标记列表 136 → 140/140、workflow paths 184 → 185、AGENTS 规则段、deployment 第十四节、blueprint §45.30、PROGRESS 第八十三段、双仓自我学习档案；按并发窗口 #373 四向口径把规则 ID 同时登记在 AGENTS 正文、本自检正文与两个必需标记元组。

## 段 84 规范形态对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_NARRATIVE_PARITY_001）

- 手里有段 76 分层结果并用段 77 桥接时，段 77 只透传 7 项白名单字段且对 `counts[*].ai_ids` 做 `sorted()` 归一化，段 78/79/80/81/82/83 一律用 set/sorted 折叠；须显式开启 `--independence-narrative-parity` 复核 `notes` 三键 / `next_check_hint` 与三个状态的机械映射，以及三个透传列表与四组 `by_independence.ai_ids` 的规范有序性，不靠前七层通过推断标注是唯一入口原样产物。
- 读 `narrative_state` / `narrative_note` / `narrative_mismatched_fields` / `narrative_unsorted_transmitted_lists` / `narrative_unsorted_group_classes` / `narrative_aligned`；九态 bounded、NOTES/HINTS 全覆盖、15 项 `narrative_` 前缀白名单，fail closed 只记状态；有序性从**原始** annotation 复验，不靠段 77 归一化结果掩盖顺序改写；不重新生成分层结果、不改标注字段、不把文案当共识证据。
- **规范形态只对账不裁决**：`narrative_parity_verified` 不代表独立推演、揭盲完成或收益结论成立；恒 `narrative_is_consensus_evidence=False` / `narrative_non_gate=True` / `narrative_is_gate=False`；只扩展 `ci/multi_ai_daily_feedback.py` 唯一入口，可选开关缺省时段 77/78/79/80/81/82/83 输出、digest 与五节 `##` 结构逐字不变。
- 接线守卫：`tests/test_multi_ai_daily_feedback_narrative_parity.py` 98 tests、preflight 两个必需标记列表 140 → 144/144、workflow paths 185 → 186、AGENTS 规则段、deployment 第十四节、blueprint §45.31、PROGRESS 第八十四段、双仓自我学习档案；按并发窗口 #373 / #378 四向口径把规则 ID 同时登记在 AGENTS 正文、本自检正文与两个必需标记元组。

## 段 85 参与席位准入与每日反馈状态对账（MULTI_AI_DAILY_FEEDBACK_SEAT_ADMISSION_PARITY_001）

- Owner 指定「混元9815」为**另一个账户**（稳定 `ai_id=hunyuan9815`，通过 `AI_ID_RE`）；已有账户「混元13」/`hunyuan13` 本就存在，两者并存、互不替代、不改名、不互相冒充。按 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 与 `MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001` 规矩加入：只读登记席位别名，不开放共享池写入、不自建身份认证入口、不改定时任务 `22163013` 的 prompt。
- 段 72 席位桥接只传 `ai_id` 不传 `display_name`，固定沿用已有账户默认称呼；须显式开启 `--seat-admission-parity`（配合 `--seat-ai-id hunyuan9815 --seat-member-table <云仓 shared_pool/README.md>`）按 `seat.SEAT_ALIASES` 单一语义源解析已登记别名，并由 `seat.member_table_display_name` 同源只读复验成员表名称列。读 `seat_admission_state` / `seat_admission_note` / `seat_admission_hint` / `seat_admission_alias_registered` / `seat_admission_member_table_name_matches` / `seat_admission_read_only_admission`；八态 bounded、NOTES/HINTS 全覆盖、17 项 `seat_admission_` 前缀白名单，fail closed 只记状态。
- **席位准入只对账不裁决**：`seat_admission_verified` 只表示别名/成员表登记行/只读准入标志机械一致，不裁决语义、不改席位卡、不开放写入、不产生回执；恒 `seat_admission_non_gate=True` / `seat_admission_is_gate=False` / `seat_admission_is_consensus_evidence=False`。
- **状态分层互不冒充**：席位别名登记 / 只读身份卡 / 每日反馈包只读生成 / 授权审核回写 / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收互不替代；恒 `seat_admission_daily_automation_effective=False` / `seat_admission_first_run_receipt_state=UNKNOWN` / `seat_admission_non_gate=True` / `seat_admission_is_gate=False` / `seat_admission_is_consensus_evidence=False`。每日自动写入的是固定五节合规反馈包，**不是自动选股或股票推荐**；不 `run_now`、不 dispatch/rerun/cancel、不臆造推荐或回执。
- 接线守卫：`tests/test_multi_ai_daily_feedback_seat_admission_parity.py` 56 tests、preflight 两个必需标记列表 144 → 148/148、workflow paths 186 → 187、AGENTS 规则段、deployment 第十四节、blueprint §45.32、PROGRESS 第八十五段、云仓 `shared_pool/README.md` 成员表登记行、双仓自我学习档案；按四向口径把规则 ID 同时登记在 AGENTS 正文、本自检正文与两个必需标记元组。


## MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001｜多 AI 独立性泄露通道收口自检（段 104）

- 接手先读 `docs/MULTI_AI_INDEPENDENCE_LEAK_HARDENING_CONTRACT.md`，再读 `ci/multi_ai_independence_leak_audit.py`、`PROGRESS.md` 第一百零四段、云仓 `shared_pool/README.md` 成员表与当日反馈节。回读 `automation_list` 的 6 个任务，确认阶段任务 prompt 为「纯跟进、不得追加任何新推荐」口径。
- **只读复验命令**：`python3 ci/multi_ai_independence_leak_audit.py --pool <云仓 shared_pool/recommendations.jsonl> --docs-dir <shared_pool 目录> --data-date <YYYY-MM-DD>`；读 `by_ai_id` / `cross_seat_overlap` / `homologous_extraction` / `visibility_declarations` / `first_run_checks` / `architecture_gaps` / `adjudication`。脚本只读、零裁决、fail-open，缺文件降级 `missing`/`unknown`，不阻断任何单元。
- **双负向纪律**：不得把 `NON_BLIND` 报成 `INDEPENDENT`、不得把 154 条同源抽取当独立共识样本、不得把声明顺序说成揭盲已核验、不得把 `platform_managed` 说成本地大模型；也不得因声明缺失直接判违规或崩溃。架构四项恒 `UNKNOWN`，本段不实现身份认证/物理输入隔离/盲测编排/自动 OutcomeLabel。
- **口径防混算**：全池 51 个 symbol 重叠是跨日期同源抽取的 symbol 集合重叠；同日跨席位 `symbol` 交集是另一口径，不得相加或互相替代。
- **状态分层**：契约已写 / 规则已接线 / prompt 已收紧 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 12-31 首次自然回执 / 每日自动执行生效 / 物理输入隔离实现 / 身份认证实现 / 生产验收互不冒充；不 `run_now`/dispatch/rerun/cancel，不改 cron/Secret/Runner/通知/交易/U08/`runtime-data`。


## U30_MAINLINE_ADMISSION_AUDIT_001｜U30 并线准入与 coverage 生效证据接手自检（段 105）

- 接手先读 `docs/U30_MAINLINE_ADMISSION_CONTRACT.md`、`ci/u30_mainline_admission_audit.py`、`PROGRESS.md` 第一百零五段与段 104 契约；每次「继续」先重跑 `python ci/u30_mainline_admission_audit.py --root .`，需要 U30 回执证据时用 `--runtime-tree` 指向只读展开目录。
- **只读核对项**：`registry.units_count` / `planned_count`（应为 29/29）、`u30_registered` / `u30_planned`（false）、`run_group` U30 缺席、`unit_source_present` true、`gate_items` 9 项状态、`adjudication=none`、`admission_verdict=not_adjudicated`；`workflow_test_path_references` 只作测试路径线索，不等于运行组或调度。
- **双负向纪律**：不得把「代码在 main」「草图入图」「workflow 测试路径」报成已注册/已调度/已生产运行；也不得因缺声明、缺蓝图文字把 U30 判成不存在、代码未合入或违规。P2 许可、P7 评审、U30 自然运行回执保持 UNKNOWN / not_observed，重启条件见契约第三节。
- **生效证据**：`runtime-data` `b87dee5a` 的 `ci_close_20261230_223901_690969_52771959657.json` 中 64 个 coverage 顶层键三层净化零丢弃（`market_all` 嵌套除外），段 96/97/104 的 coverage 可见性生效证据已核实；不扩权为每日自动执行生效、生产验收或 12-31 首跑已到达。
- **状态分层**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / coverage 生效证据已核实 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收互不冒充；不 `run_now`/dispatch/rerun/cancel。


## COVERAGE_DRIFT_EVIDENCE_TIER_001｜coverage 漂移证据分层接手自检（段 106）

- 接手先读 `docs/COVERAGE_DRIFT_EVIDENCE_TIER_CONTRACT.md`、`ci/coverage_drift_evidence_audit.py`、`PROGRESS.md` 第一百零六段与段 97/105 契约；每次「继续」先重跑 `python ci/coverage_drift_evidence_audit.py --root . --receipts-dir <只读 runtime-data data/logs 展开目录>`。
- **只读核对项**：`whitelist_key_counts`（snapshot 136 / governance 137 / pool AST 可见常量 379）、`summary.total_ast_keys` / `total_unregistered_ast_keys` / **`total_whitelist_gap_keys`**、`tier_counts`、`adjudication=none`、`policy` 三标志。
- **双负向纪律**：不得把 AST 未登记键报成可登记白名单缺口或 `whitelist_gap`；不得把回执未见的键报成「代码未上线/部署失败/违规」；不得把 `market_all` 计为漂移；不得照抄 AST 全量或放宽自由文本/机内键白名单。
- **立项条件**：只有 `whitelist_gap` 出现时，才按段 97 四项取证（源码键集/运行次数/回执键集/三层探针）对**单个单元**立项，三层同段登记受控标量、排除 `sampling_rule`/`broad_error` 等自由文本，再走精确 HEAD CI 与授权合并；`runtime_evidence_gap` 与 `no_receipt` 等自然证据，不触发人工运行。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 真实运行态历史 / 白名单登记 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收互不冒充；不 `run_now`/dispatch/rerun/cancel。


## U30_PHASE_EVIDENCE_CONVERGENCE_001｜U30 阶段证据等级汇合接手自检（段 107）

- 接手先读 `docs/U30_PHASE_EVIDENCE_CONVERGENCE_CONTRACT.md`、`ci/u30_phase_evidence_convergence.py`、`PROGRESS.md` 第一百零七段与段 105/106 契约；每次「继续」先重跑 `python ci/u30_phase_evidence_convergence.py --root . --runtime-tree <只读 runtime-data 展开目录>`，并同跑段 105/106 两个只读视图。
- **只读核对项**：`natural_receipts.status` 与 `evidence_tier_counts.natural_run_receipt`（当前 `not_observed`/`0`）、`phases.items` 8 项 `evidence_tier` 与 `restart_condition`、`coverage_key_preclassification`（24 键、`registration_performed=false`）、`policy` 五标志、`adjudication=none`、`complementary_views`。
- **双负向纪律**：不得把蓝图里的「已合入 / SUCCESS / 通过 CI / 已验证」、一次性只读探针或 CI 合成 fixture 报成 U30 已注册、已调度、已自然运行或已生产验收；也不得因缺自然回执把 U30 判成代码未合入、部署失败或违规。`evidence_refs` 只是蓝图中记载回执的线索，不验证 SHA、不等于阶段验收。
- **立项门槛**：只有段 106 的 `summary.total_whitelist_gap_keys > 0` 才可按段 97 四项取证对单单元立项，且只登记受控标量、排除自由文本与机内键；本段不登记任何键、不改三层白名单。U30 并线须 Owner 单独授权后逐项核销段 105 的 G1–G9 再单独立项。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / CI 合成 fixture / 一次性只读探针 / 蓝图声明 / 自然运行回执 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收互不冒充；不 `run_now`/dispatch/rerun/cancel。


## RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001｜自然回执交付链对齐接手自检（段 108）

- 接手先读 `docs/RECEIPT_DELIVERY_CHAIN_ALIGNMENT_CONTRACT.md`、`ci/receipt_delivery_chain_alignment.py`、`PROGRESS.md` 第一百零八段与 §47.6 G1/G3/G5；每次「继续」先重跑 `python ci/receipt_delivery_chain_alignment.py --root . --runtime-tree <只读 runtime-data 展开目录>`，并同跑段 105/106/107 三个只读视图。
- **只读核对项**：`g1.stage_order`（12）、`g1.upstream_stages`（7）、`g1.upstream_receipts_wired`（当前 false）、`receipts.group_counts` / `phase_counts` / `catchup_plan_counts`、`alignment.phase_report_alignment`（当前 `premarket_vs_closing_title`）、`alignment.report` 的 `stale_input_*` 与 `recommendation_total`、`stage_evidence_gap` 的 G3/G5 重启条件、`adjudication=none`。
- **双负向纪律**：不得把「简报存在 / `report_generated=ok` / `provider accepted`」报成 G3 交付闭环、微信实收或当日有效推荐证据；不得因 `phase=premarket`、`stale_input=true` 或「当日有效来源为空」把简报判成生成失败、部署失败或违规。前 7 阶段恒 unknown 是 G1 观测边界，不是违规判定。
- **立项门槛**：只有段 106 的 `summary.total_whitelist_gap_keys > 0` 才可按段 97 四项取证对单单元立项；U30 并线须 Owner 单独授权后逐项核销段 105 的 G1–G9 再单独立项；微信实收须由用户确认，不从 provider 回执推断。
- **状态分层**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然回执到达 / 报告已生成 / outbox queued / provider accepted / 微信实收 / G3 交付闭环 / 当日有效推荐证据 / G5 稳定性验收 / 生产验收互不冒充；不 `run_now`/dispatch/rerun/cancel。


## MIGRATION_INTERFACE_CONTINUITY_001｜迁移前后接口连续性接手检查

- 只有任务涉及实例/宿主/账号/仓库/Runner/连接器/模型或工具环境迁移、重建、升级、切换时触发；普通续接不运行迁移CLI，也不形成全局业务门禁。
- 迁移前必须完成12类接口基线：读取迁移规则档案和12类接口合同，完成依赖影响矩阵、维护窗口与回滚点；运行 `python ci/migration_interface_preflight.py --phase before --evidence <私有脱敏证据包>`。
- 迁移后逐接口核验：用同一migration_id和基线运行 `python ci/migration_interface_preflight.py --phase after --baseline <迁移前基线> --evidence <迁移后证据包>`；任何差异必须附影响分析与修复/批准变更/回滚证据。专项回归：`python -m unittest tests.test_migration_interface_preflight -v`。
- 12类接口包括仓库/分支、workflow/CI、外部cron、宿主/Runner、凭据元数据、API/连接器、状态存储、时间日历、通知送达、依赖产物、身份权限、监控恢复。未知/缺失不能标完成。
- E-163外部兜底需逐项核对cron job、`~/bin/xiaoyi_watchdog_dispatch.sh`、`~/bin/.gh_pat_dispatch`（只查存在与600权限，不读明文），并取得本地dispatch日志与GitHub Run双回执；迁移后不假设三件套自动随迁。
- **人工触发，不宣称平台自动Hook**：ChatGPT当前没有已验证的项目专用迁移自动Hook；迁移负责人必须在迁移工单/Runbook中显式运行before/after。启动自检只验证规则接线，不替代外部接口检查。
## XIAOYI_EVIDENCE_CHAIN_TROUBLESHOOTING_001｜端到端故障排查接手检查
- 用户反馈交付异常时，先读 docs/self_learning/2026-12-30-xiaoyi-evidence-chain-troubleshooting.md，按用户可见结果→成功/失败实例对照→触发/Run/Job原始日志→单元回执/原始事实→报告渲染→outbox→worker门禁→provider→设备实收的顺序定位第一个断点。
- 必须记录稳定 run_id/message_id/attempt_id、实际 checkout SHA、event、Job steps、原始日志、payload 与 receipt；缺少证据标 UNKNOWN，不以历史案例替代本次证据。
- 只修已证实的故障层，保留授权门禁、默认行为、fail-open 与单元独立性；用真实 payload 形态补正向/负向测试，并在最终精确 HEAD 复测。
- 分别标注代码修改、测试、提交、合并、自然运行、provider accepted 与设备实收；accepted 不等于送达，CI 绿色不等于 schedule 恢复。
- 本规则由 AGENTS.md、本启动自检、ci/xiaoyi_full_mode_preflight.py 必需文件/标记和 tests/test_xiaoyi_full_mode_preflight.py 守卫接入；本地 checkout 可用时人工运行 preflight，平台没有已验证的对话自动 Hook。
- 规则标记复核：从用户可见结果向内追踪第一个断点；provider accepted 不等于用户设备实收。


## 段 108 证据驱动升级｜U30 投产准入核销（U30_PRODUCTION_ADMISSION_RECONCILIATION_001）

Owner 04:58「以上问题，你需要同时解决啊，不解决这个，U30还是无法实际投产啊」：段 105 的 3 个 gate 曾硬编码为 `not_observed` / `UNKNOWN` / `UNKNOWN`，段 106 只看 coverage 键，段 107 只补汇合视图，**判读链未闭环**。本段同时做两件事：① 在 `ci/u30_mainline_admission_audit.py` 内新增 `evidence_driven_phase_status`，把三项状态改为从 U30 蓝图文本标记判读（实测 `ci_synthetic_fixture_only` / `license_not_verified` / `not_started`），`static_status_eliminated=true`，段 105 守卫同步期望键集并新增 2 条禁止硬编码回归的静态守卫；② 新增 `ci/u30_production_admission_reconciliation.py`，把段 105/106/107/108 四张只读视图合成一张核销表，9 个 gate 各带 `evidence_source` / `evidence_tier` / `evidence_state` / `requires`。唯一契约 `docs/U30_PRODUCTION_ADMISSION_RECONCILIATION_CONTRACT.md`。

**证据驱动判读链已闭合，物理投产前置未到达**：`production_readiness.status=not_adjudicated`、`owner_authorization_required=true`，六项前置为 Owner 单独授权、P2 许可、P7 评审、U30 自然回执、G3 微信实收、G5 稳定性验收；不得以文档、契约、测试或只读视图代替生产验收（§47.6 G5 / §47.8）。`adjudication=none`、fail-open、双负向：既不把硬编码已消除/四视图已汇合报成 U30 已投产，也不因仍缺证据判代码未合入/部署失败/违规。不改 `registry.py`/`PLANNED`/`ci/run_group.py`/单元代码/三层白名单/调度/cron/Secret/Runner/通知/交易/U08/`runtime-data`，不注册 U30、不启动 P6/P7，不 `run_now`/dispatch/rerun/cancel。

- **规则标记**：U30 投产准入证据核销接手自检（段 108 证据驱动升级）


## TARGET_DAY_SAFE_RECEIPT_001｜跨日目标日期持久化

原始组回执中的业务目标日必须由 `ci/snapshot.py::_safe_ci_date` 严格校验并由安全白名单保留；缺失/非法写null。测试必须走 `snapshot._stage` 并回读最终JSON。不得从报告文件名或coverage.day推断组回执已持久化目标日；不得改变其他隐私字段白名单。

## SCHEDULE_GROUP_AWARE_WATCHDOG_001｜按目标Cron组识别自然调度活性

自然schedule必须同时核对event与run-name中的Cron，并经`ci.schedule_registry.SCHEDULE_MAP`映射业务组。15:05–16:10只接受afterhours/watchdog自然Cron；迟到auction/premarket不得掩盖盘后缺失。workflow_dispatch不算自然活性，近期watchdog dispatch只走独立冷却；未知状态/时间fail-closed。run-name需显式输出Cron或manual group，下一自然tick回读真实API display_title。 直接执行`python3 ci/schedule_guard.py`时必须通过隔离脚本入口导入测试。

## U14_INDEX_PROVIDER_RIGHTS_GATE_001｜五指数历史K线供应商许可与PIT隔离

U14指数历史K线必须逐endpoint核对覆盖、字段单位、发布时间和使用权；书面授权未核实前只允许离线规范化/比较，不运行在线探针、不写生产facts/runtime-data、不接入生产collector。provider timestamp缺失不得伪造；date-only只以真实first observation给availability上界；历史重建PIT=false；零样本比较incomplete，不得match。

## U30_BOARD_EVENT_SESSION_CONTINUITY_001｜板块观察差值必须验证交易日连续性

U30只消费quality_status=ok的板块观察；只有两端为交易日且闭区间恰为2个交易日时才标记加速/减速。跨缺失交易日保留原始差值但标记nonconsecutive；日历未知、休市日和两条观察但指标缺失必须分别输出UNKNOWN状态。该研究规则不注册U30、不改变生产策略。


## UNIFIED_RESONANCE_SCREEN_001｜集中筛选候选研究视图接手自检（段 111）

- 接手先读 `docs/UNIFIED_RESONANCE_SCREEN_CONTRACT.md`、`ci/unified_resonance_screen.py`、`docs/audit/2026-12-31-fund-attitude-gap-check-and-unified-screen-plan.md` 与 PROGRESS 第一百零九/一百一十/一百一十一段；每次「继续」先重跑 `python ci/unified_resonance_screen.py --outputs-dir <只读 runtime-data 展开目录>/data/shared_pool/outputs --data-date <已核实日期> [--cases <U26 cases.jsonl>]`，并同跑段 110 的资金态度唯一入口复核。
- **只读核对项**：`status`（5 态 bounded）、`outputs_scan.units_loaded` / `units_skipped_date` / `units_excluded`、`summary.total_symbols` / `multi_unit_symbols` / `multi_unit_with_fund_symbols` / `attitude_counts`、`case_consensus`（仅交叉对照）、`governance` 全部恒值、`limitations`、`resonance_weights` 与 `score_formula`。
- **双负向纪律**：不得把视图排序、127 标的、46 组共振报成中央集中筛选已上线/已部署/已验收，也不得把 `not_observed` / `insufficient_data` 报成资金不认可；题材/板块命中是单元级主线同名线索，不代表个股权威成分映射。
- **立项门槛**：升级为正式集中筛选/展示层或中央综合评分，须 Owner 明确修订 §47.4/§46.10 红线并单独授权；59-B 呼应升格须段 110 检查点到 `checkpoint_ready` 且 59-C 上界 >0；不 `run_now`/dispatch/rerun/cancel。
- **状态分层**：契约已写 / 规则已接线 / 本地测试 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / Owner 红线修订 / 展示层升级 / 部署 / 自然运行 / 真实行情验收 / 生产验收互不冒充。
