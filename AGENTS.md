# AI 接手与贡献规则（先读）

> **最高优先级提醒：`xiaoyi-astock` 是小艺选股业务主仓，不因其为公开仓库就自动成为全系统公共控制仓。先核实控制/workflow仓、源码仓、实际Runner、状态/结果位置和当前额度，再行动。**

## 每次接手先读

1. 本文件 `AGENTS.md` 与 `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md`：识别当前规则版本、启动自检触发和安全边界。
2. `PROGRESS.md`：确认当前进度、未完成事项、最新main HEAD及运行回执。
3. `ERRORS.md`：复用已知故障根因、避坑规则和成功处理办法。
4. `docs/blueprint.md`：遵守小艺原有业务方向与单元设计。
5. `docs/cross-repository-architecture.md`：确认跨仓库职责、阶段性额度安排及执行边界。
6. `docs/deployment.md`：确认本仓库现有Actions、Runner、调度和runtime-data中转方式。
7. `docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md` 与 `docs/architecture-convergence-plan.md`：涉及全局方向/架构规划时读取，作为讨论与交接资料，不覆盖 `docs/blueprint.md` 权威母版。

## 动手前必须确认

- 业务源码仓、workflow/控制仓、实际执行环境、状态/数据/结果位置分别是什么。
- 当前额度和权限是否支持计划中的路径；不得凭仓库名称、公开/私有属性或 Secret“存在”状态推断。
- 本次改动是否会影响小艺现有 workflow、cron、Runner、runtime-data、单元独立性、U08隐私边界或业务策略。

## 不得误操作

- **GitHub Contents API写入分支硬规则**：调用create_file/update_file/delete_file时必须显式传入目标`branch`，不得省略；省略会写入仓库默认分支。写入前核对main与目标branch的HEAD，写入后回读commit SHA、branch HEAD、changed files和compare；若发现误写默认分支，立即停止后续写入，按最小范围通过revert PR纠正，再在显式分支重做。除非项目权威规则和Owner明确授权，不直接写默认分支。

- 私仓额度限制是阶段性安排；额度或权限变化后重新评估，不得写成永久禁止私仓执行。
- 不得把小艺业务主仓直接等同于全系统公共控制仓，也不得把 workflow 所在仓库直接等同于实际 Runner。
- 不为跨仓库架构说明而迁移、重建或改造小艺现有正常运行机制；不另起炉灶、不新增全局门禁或中央业务接管。
- 未经明确授权，不修改生产 workflow、cron、Runner权限、Secret、策略阈值或运行数据；绝不读取、输出或索取密钥明文。
- 变更保持最小化；完成后回读文件、核对提交和受影响验证回执，并同步更新 `PROGRESS.md`。

**证据不足时标记待核实并继续核查，不猜测仓库职责；一个局部问题不得阻塞其他独立工作。**


## 闭市与测试模式规则（2026-12-26）
- `mode=test`：周末/节假日允许启动，不要求实时真实行情，不要求 `--force`；使用隔离测试状态/数据池，明确标注历史、缓存或模拟数据。
- `mode=normal`：闭市保持生产保护；禁止用 `--force`绕过。测试模式不得回写生产runtime-data或生产主报告。
- 不要把“真实生产数据验收”设为测试、修复、回放或独立开发的启动门槛；真实数据质量只影响相应生产结论，不阻断无依赖任务。


## 闭市测试与afterhours质量规则（2026-12-26）
- 闭市/节假日 `mode=test`直接允许启动，不要求实时行情或force；使用隔离测试状态/数据池，历史/缓存/模拟数据按实际来源标注。
- `mode=normal`闭市继续保护；normal+force拒绝；test dispatch不得回写生产runtime-data或生产主报告。
- UnitBase仅接受normal/test，未知mode在创建单元目录、SQLite、lock前拒绝。
- Afterhours交付完成与来源质量分开：当日可用market_all及同日receipt-bound输出仍是完成条件；partial/stale/unknown可带明确警告完成，不因来源不完美无限补跑；缺当日market_all、输出缺失/错日、run_id不一致或质量结构异常仍不能完成。
- 不以真实生产回执作为闭市test、回放、修复或独立开发的启动门槛。


## 统一时间入口与三方面独立决策（2026-12-26）
- 统一时间事实入口为 `core.clock.market_context()`，时区固定 `Asia/Shanghai`；`core.calendar`提供年度日历、临时覆盖和交易时段事实。不得在其他模块另写周末/节假日判定口径。
- 通知、运行/测试、市场日历监测是三个独立消费方：共用时间事实，不共享业务开关，不互相阻断。
- 非交易时间不发送盘中行情通知；通知单元独立调用 `is_market_notification_window()`。当前main已有U27 default-off outbox和独立worker，但默认不入队/不发送；worker还要求CLI `--confirm-external-delivery`、双重opt-in、市场窗口和渠道凭据。未获单独授权不得启用真实发送或改通知Secret/收件人/调度。
- 闭市仍允许代码开发、隔离测试、历史/缓存/模拟数据回放；不得要求真实实时行情作为测试启动条件。
- U15使用独立 `global_collect` 组采集官方RSS/Atom全球来源并保存周末闭市上下文；同时保留海外指数快照，下一交易日按规则交给U27展示。当前来源是经过筛选的官方来源集合，不得冒充完整全球新闻覆盖。
- U15离市快照仅在日历明确返回休市时保存；日历状态未知不得伪装成休市。历史快照只在采集日之后的第一个A股交易日展示，不在后续交易日重复推送；历史留存不因展示而删除。
- `market-calendar-watch` 独立轮询交易所公告列表，新增公告只记为待复核候选；不得自动写入交易日历/override，不发送通知，也不成为其他单元的启动门槛。
- 不新增中央业务门禁。已明确的休市日仍保持现有交易组normal保护；日历状态unknown不作为全局闭市事实，不得因此锁住所有单元，交由各单元按自身数据与时段职责处理。U15的global_collect独立运行。test闭市放行规则不变。


## 断点续接与多线任务认领规则（2026-12-26补充）

- 接手大任务时，先读取PROGRESS、ERRORS、业务蓝图、跨仓库架构、部署说明、Issue/PR/Actions和已登记成功/失败案例；先对账再认领，不重复造轮。
- 将任务按责任域/仓库/文件/运行环境拆分；每项明确协作协调责任人、可并行子任务、依赖、验收标准和证据回执。对同一共享文件或不可分割写入范围，明确唯一主写入责任人，避免并发覆盖；这不是任务级单AI限制。
- MULTI_AI_OPEN_COLLABORATION_WRITE_SCOPE_001｜开放协作、写入范围单责、规则变更受治理：
  - 多AI、多平台、多窗口、多线并行共同建造是默认模式。任何AI/平台/窗口均可参与研究、设计、编码、测试、审查、文档、数据源和接口工作；允许独立方案、竞争性实验与交叉验证，不得仅因不是某PR主写入者而拒绝贡献。
  - 先查重再分工：核对蓝图、任务表、Issue/PR、认领、分支/HEAD、现有实现和回执；同一目标优先拆接口、模块、测试、文档或数据源并行。目标相同不等于重复；只有相同功能/相同代码无独有价值的重复实现才标duplicate。
  - 写入冲突只约束同一共享文件/同一不可分割写入范围：设唯一主写入责任人负责协调集成；其他协作者仍可在独立分支、独立文件、测试、补丁或实验中开发，再通过审查集成。不得把只读审查扩大成禁止开发或贡献。
  - 任何AI均可提出全局规则变更和提供证据；涉及全局架构、单元职责、评分/推荐机制、准入、数据权限或隐私边界的变更，须公开提案、影响分析、相关单元/协作者协商、权威版本更新和验证回读。未经流程不得把局部意见直接视为全局生效规则。
  - 各业务单元保持独立研究目标、方法、评分、证据和推荐结论；可互供数据、证据、接口与能力，不得互相控制、覆盖或改写结论。研究路径可多样，最终按可追溯证据、精确HEAD测试和治理验收汇总，并保留失败/替代方案记录。
- 多窗口发现同一目标时，不得默认只保留一个开发分支或把其他分支标记duplicate；先拆分接口/文件/测试/文档并允许并行贡献。仅同一共享文件或不可分割写入范围设唯一主写入责任人，其他协作者可独立开发并提交可审查补丁，由主写入责任人协调集成。共享文件的实际写入按依赖顺序避免覆盖，但不限制其他任务并行。
- 只有硬依赖任务等待；等待时登记下一检查时间/预约回执，并继续其他无依赖任务。不得因一个CI、平台、单元或Agent等待而让总进度停摆。
- 单任务失败只隔离该任务；修复失败后分析根因、尝试备用路线，其他独立线继续。
- 回执分层：静态审查、代码修改、精确HEAD CI、单元动态运行、自然schedule、生产数据真实性、生产验收不得混写。
- 同步文档时保留历史记录，不覆盖原始回执；每次更新后回读文件内容与SHA。未实际收到其他Agent accepted/started回执，不得宣称对方已接单；静态claim/Issue评论不等于Agent心跳。
- 不因推进速度越权修改生产workflow/cron、Runner权限、Secret、外部触发器、通知或交易策略；U08私有数据保持排除。未获授权的生产调度变更先保留候选，不合并、不启用。


## CI回执保留必须尊重日历状态（2026-12-26）

- 14交易日回执保留窗口必须逐日调用calendar.status()，尊重force_open/force_closed override；不得只用静态list_trading_days忽略override。
- 任一日期状态unknown、年度日历缺失、或工作日休市未由workday_closed/override解释时，回退30自然日，不得提前剪枝。
- test/replay、symlink、越界路径和U08私有数据不进入runtime-data。

## 通知静默窗口执行细则（2026-12-26）
- 当前main的U27已实现default-off outbox、双重opt-in、市场窗口复核、并发安全worker和额外CLI确认；真实渠道发送仍未启用/验证，任何启用都需单独授权。
- 真正外发前，worker和每个QQ SMTP/PushPlus/公众号provider入口都必须复核`core.clock.is_market_notification_window()`；非交易日、盘前、午休、盘后、日历unknown或时间接口异常均静默。
- worker运行期间若窗口关闭，当前消息必须退回queued、不写失败attempt、不切换fallback；不能在15:00后继续发送下一条。
- U27简报生成/数据采集/测试与通知发送分离；静默窗口不能阻断简报或其他单元运行。
- 任何真实通知schedule、Secret、仓库变量、收件范围或外部触发器均须Owner单独批准；default-off不等于已获准合并生产cron。


## 公共CI回执持久化安全规则（2026-12-26）

- runtime-data为公开持久化边界；CI回执必须先按字段白名单净化，再写入快照。禁止原样复制error/cleanup_error正文、URL query/token、绝对路径、任意嵌套payload或U08 receipt。
- 仅保留watchdog和审计需要的状态、时间、组/单元/run_id、coverage、consumed_fact_ids、error_present/type/frame等字段。
- scheduled-run artifact只上传净化后的治理摘要，不上传raw ci_*.json；治理观察步骤必须continue-on-error。
- G2跨日账本必须消费滚动14交易日窗口；历史run_id未知时写UNKNOWN，不得用当前workflow id填充历史记录。

## 小艺全模式工作规则识别与启动自检（长期规则；版本滚动）

- 规则体系的稳定名称是“**小艺全模式工作规则**”；V2、V3、V4等仅表示阶段版本，不是永久启动名称或固定验收上限。每次接手必须识别并采用当前权威入口声明的最新有效版本；新版本经确认生效后，旧版本仅作历史记录，不得继续作为最高标准。
- 用户在任意新旧对话中单独发送“测试”时，视为“小艺全模式启动自检”触发词，而非仅检查消息连通。助手应回顾当前可用长期约定，并在权限可用时读取本仓权威规则、学习台账、蓝图、全局进度、错误档案、开放任务/PR和最新执行回执。
- 自检至少覆盖：规则版本识别；总规则与自我学习成果；大蓝图和全局一览表；主仓最新HEAD/提交；已认领任务及责任归属；开放PR/分支/CI；历史问题与成功案例；多线并行和依赖阻塞；困难恢复路径；测试/回归/沙箱边界；文档与验收回执同步；生产风险与未授权变更。
- 输出必须逐项区分“已回顾、已读取、已核验、已执行、测试通过、已合并、生产运行、待核验/未执行”。长期记忆或历史摘要不能冒充本轮仓库读取；读取文档不能冒充运行测试；CI成功不能冒充生产运行。
- 如果仓库/连接器/权限不可用，先按困难恢复规则检查可用替代路径；仍无法完成时，明确列出实际完成项、受阻项、证据和所需权限，不得虚报“全面通过”。
- 对话中的“测试”自检与业务CLI/单元测试是两个不同入口：前者检查AI工作模式和项目治理状态；后者检查软件行为。不得用其中一个替代另一个，也不得因自检触发而修改生产调度、cron、Secret、Runner权限、策略阈值、通知或U08私有数据。
- 自检发现待办后，优先续接已认领任务；硬依赖等待必须登记回执检查点，同时推进无依赖工作。任务完成后按“总结→立规矩→写入权威规则→接入实际调用入口→验证回读”闭环。
- 当前阶段版本可在学习台账中标注为V2，但本节长期规则名称和触发约定不随版本号改变；版本升级时更新版本指针、检查项和验收记录，不另造互相冲突的触发词。


## 小艺全模式V2当前有效与防重复开发（2026-12-26）

- 当前正式执行阶段版本为**小艺全模式工作规则V2**。V2仍有效；不得把“版本号可滚动”误解为V2已被V3/V4替代。只有Owner确认升级、权威规则/版本映射/启动入口/主仓云仓同步及验证回读完成后，才可宣布新版本生效。
- 规则稳定名称仍为“小艺全模式工作规则”；V2是当前版本指针，不是永久固定上限。
- 每次动手前必须完成历史成果对账：本地Library、历史聊天/交接、业务大蓝图、全局进度、错误档案、自学习台账、旧版脚本/程序、当前代码、所有相关PR/分支/Issue、测试/CI和生产自然回执。
- 对每项能力标记：`已验证可复用 / 已实现待接线 / 已实现待验证 / 当前缺失 / 已废弃或被替代`。比较实际功能、数据字段、来源、质量边界、测试和运行证据；不得只按文件名或main目录中是否存在某文件判断历史上是否做过。
- 已验证能力优先复用；已有但未接线只补最小接线；已有但待验证只补针对性验证；只有证据确认缺失才新增。重复实现必须说明迁移/兼容收益和弃用路径。
- 每次更新后分别回读本地Library、xiaoyi-astock主仓和ai-cloud-workstation云仓；一个端成功不得宣称双端同步。记录文件SHA、分支HEAD、PR/CI和验收层级。
- 2026-12-27纠偏：U13行业/概念板块资金流源审计早已在Issue #61/历史学习记录出现；旧PR #131已由clean-main PR #155替代并合并。当前Eastmoney/THS适配器仍是隔离研究数据，source_available_at UNKNOWN、PIT=false、动态分页覆盖未证明，不进入生产评分。


## 当前mainline能力边界（2026-12-27；详细SHA见PROGRESS.md）

- U15：官方RSS/Atom全球来源与周末闭市上下文已进入main；这是精选来源集合，不代表全球全量覆盖，发布时间缺失/未来/非法条目必须隔离。
- U13：Eastmoney/THS板块资金适配器已合并，但资金定义不等价、source_available_at UNKNOWN、PIT=false；不与个股资金流相加，不进入生产评分。
- U26及U23-U25：案例生命周期/复盘消费者已合并；历史OHLC回补非PIT，成熟依赖交易日历和完整交易日K；学习候选仅供人工复核，不自动修改策略/权重/阈值。
- U27：通知outbox/worker已合并但default-off；真实外发需要双重opt-in、CLI显式确认、市场窗口及渠道凭据；本轮没有配置Secret或发送真实通知。
- U14：市场广度/分钟历史适配器已合并但default-off且pit_eligible=false；分钟源时间/单位仍UNKNOWN，不解析五档盘口，也未自动绑定评分Top10。
- 上述代码进入main及公共Runner测试通过不等于生产自然运行或真实行情验收；当前生产回执仍以PROGRESS和runtime-data的本轮回读为准。


## 跨系统日志复盘与重复错误防复发调用
- 当用户要求“全盘/全部/从昨天到现在”或任务涉及GPT、Library、云仓、业务仓、多窗口/多PR时，必须读取 docs/self_learning/2026-12-27-cross-system-log-reconciliation-and-recurrence-audit.md（若该记录尚未进入main，则从关联PR分支/交接记录核对；不得假定main已包含）。
- 逐源登记时间范围/时区、检索条件、结果数量、分页耗尽、最后更新时间和不可访问范围；完整GPT聊天原文不可读取时明确标partial，不得声称全量。
- 当前状态必须绑定仓库/ref/SHA/as_of；main推进后重新核对PR head/base/compare/changed files/CI与实际checkout SHA。
- 新建任务/分支/PR前按目标行为、字段、来源、Blob、测试和运行证据去重；旧大父线优先选择性提取真实缺口；共享文件单写者。
- 最终修复在最终精确HEAD完成完整相关测试并回读；文档候选/CI/沙箱/生产自然运行分别标记，不相互冒充。

- 规则唯一标识：CROSS_SYSTEM_LOG_RECONCILIATION_001；详细规则正文与来源边界见 docs/self_learning/2026-12-27-cross-system-log-reconciliation-and-recurrence-audit.md。
- 编辑 ERRORS.md 或新增/补充 E 事件前，必须读取 `docs/self_learning/fingerprints.md` 与 `docs/self_learning/error-fingerprint-map.json`；每个新 E 必须记录 fingerprint、首次/最近发生时间、可证实的复发次数、根因置信状态、实际回归测试名、run_id/head_sha/fact_date（缺失写UNKNOWN）和 next_check_at。未知分类用 `unclassified`，不得猜测；历史回填分批进行，并区分唯一E编号、标题块和补充段落。
- 复发统计必须按去重事件/Run/Job/attempt聚合；同一错误在多个文档重复出现不等于多次复发。若回归测试尚未存在，明确标pending并登记独立任务，不得写成已覆盖。
- 以上指纹字典是文档规则候选；只有后续接入ledger/周报生成器并完成精确HEAD测试后，才可称自动统计生效。

- 修改`ERRORS.md`、`fingerprints.md`或`error-fingerprint-map.json`时，必须运行`python ci/validate_error_fingerprint_map.py`和`python -m unittest discover -s tests -p 'test_error_fingerprint_map.py'`；PR必须提供当前ERRORS Blob SHA、标题块/唯一E ID计数、map覆盖率和精确HEAD CI回执。CI失败或没有日志/steps时不得写成测试失败/通过，需标UNKNOWN并恢复。


## RUN_PR_EVIDENCE_RECONCILIATION_001｜逐Run、逐PR、逐Issue核验

- 每个失败Run必须独立读取Job steps和原始日志，记录run_id/job_id/event/attempt、实际checkout SHA、失败步骤及后续步骤是否执行；不得只按workflow conclusion或同日失败合并根因。
- 日志不可用或steps为空时标记PRE_STEP/TESTS_NOT_RUN/UNKNOWN；不得推断为源码测试失败或通过。
- 每个PR必须以本轮实时main SHA重新compare，记录head/base SHA、ahead/behind、changed files、patch、Review threads和精确HEAD CI。behind>0或diverged时先刷新基线，再对新HEAD重跑完整相关CI；旧HEAD绿色只作历史证据。
- 执行Issue checkbox前回读当前PR文件/patch/测试；已实现项改为“已实现待新HEAD验证/待Review/待生产观察”，不得重复派发。
- “全量”审计必须记录来源列表、时间范围/时区、结果数量和分页耗尽证据；只读重点Run时称“重点Run复核”。
- 共享文件写入前回读Blob SHA；同一共享文件单写者，冲突时重读并合并，不覆盖其他窗口提交。

## REPOSITORY_FRESHNESS_AND_STALE_BASE_001｜主干新鲜度与陈旧分支防复发

- 每轮续接/行动以本轮实时读取的默认分支HEAD为唯一当前基线；记忆、聊天摘要、旧PROGRESS段落、PR创建时base SHA、旧CI均只作历史证据。
- 每个PR必须实时检查目标base分支与PR head：head必须包含目标base的最新提交；若为stacked PR，其目标base也必须包含当前main。每次main推进盘点所有开放PR（mainline_push_open_pr_inventory），主干推进后重新标识旧PR。记录repo、main/base/head ref与SHA、as_of、ahead/behind、merge-base、changed files。
- behind>0、diverged、父分支落后main或远端证据无法取得时，不得把旧分支/旧CI当作当前可合并状态；先从当前main刷新候选基线，按patch/Blob选择性移植仍缺的独有改动，再在新HEAD重跑相关测试。
- PR新鲜度检查只影响该PR的集成资格，不暂停其他PR、单元、报告、调度或无依赖任务；检查为只读，不自动rebase/merge/push/删除分支。
- 历史分支即使仍存在也不等于活跃实现；先查是否已被main/其他PR替代，避免重复开发。旧文档快照保留历史并标明时间及替代回执；当前状态只看最新回读。
- 调用入口：.github/workflows/pr-branch-freshness.yml 在每个PR opened/synchronize/reopened/edited事件检查该PR；每次main push还会用GitHub API读取全部开放PR并逐个复核，避免主干推进后旧PR保留旧绿灯。本地可执行 python ci/repository_freshness.py --root . --event-path <GitHub PR event JSON>。主干push库存审计只报告陈旧项、不阻断main；PR事件检查只影响该PR。全模式preflight检查规则/文件接线；脚本只读，不改仓库或生产状态。
- 正向/负向回归：当前main祖先包含在PR head时通过；PR head落后目标base、stacked父分支落后main、PR事件字段缺失时失败；外部fork通过GitHub pull ref核验。main push库存审计逐项输出陈旧PR，但不阻断main。
- CI通过只证明该PR的分支祖先关系，不代表代码正确、已合并或生产运行；main push审计只证明当次开放PR库存的快照检查。

## RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001｜公开runtime-data中的外部文本与AI研究数据

- 小艺主仓与runtime-data分支均为公开仓库；任何进入runtime-data的文件都按公开发布处理，不得称为私有存储。
- 外部AI/协作者提交的raw_opinion、自由文本、任意嵌套selection_output/market_context/result_linkage，不得仅凭字段名黑名单或调用方传入authenticated_ai_id就写入公开runtime-data。
- authenticated_ai_id只是可信适配层提供的身份声明，不是远程认证。只有真实认证入口、来源授权、字段级schema、文本DLP/拒绝策略、大小限制、U08别名/凭证/私有数据拒绝和隔离测试全部验证后，才可开放外部写入。
- 公开持久化只允许经过审查的结构化白名单字段；原始自由文本默认不持久化到公开分支。若无经验证的私有持久化路径，保留为本地隔离研究/不接入生产，不得为追求跨workflow持久化而放宽安全边界。
- 不得将AI输出转成用户买卖建议、交易指令或对其他单元的投票/覆盖；U08持仓、私有SQLite和凭证字段始终排除。
- 该规则必须由小艺全模式preflight检查标记，并由测试覆盖缺失规则时失败；规则文档存在不代表外部AI入口已实现或获准启用。

## XIAOYI_FULL_MODE_PREFLIGHT_001｜实际可调用启动门

- 有仓库checkout和Python环境时，每次小艺项目启动/续接/行动前先运行：`python ci/xiaoyi_full_mode_preflight.py --root .`。
- 保存并核对JSON输出与退出码；exit 0仅证明本地权威文件/规则标记存在，exit 1表示入口或规则缺失，必须恢复并记录；Git分支/HEAD/dirty状态若不可读取则显示UNKNOWN。
- 随后仍必须实时读取GitHub main、PR、Issue、Actions Job和runtime-data证据；该脚本不联网，不检查远端PR/CI，也不证明生产运行。
- 若当前执行环境没有仓库checkout/Python，明确标注CLI未运行，改用GitHub文件回读和工具轨迹核验；不得虚报脚本通过。
- 入口文件：`ci/xiaoyi_full_mode_preflight.py`；自动回归：`tests/test_xiaoyi_full_mode_preflight.py`；CI调用：`.github/workflows/test-pre-layout.yml`。


## WORKFLOW_PATH_FILTER_MATCH_001｜工作流路径过滤器精确校验

- 修改或新增Actions的`paths`/`paths-ignore`时，必须逐项对照仓库中的真实tracked文件名；不得凭文件前缀猜测glob是否命中。
- 对单一触发文件优先使用精确路径；使用glob时必须添加回归测试证明真实文件名匹配。
- 合并后核验触发Run的run_id、event、head_sha、steps与artifact；没有Run不等于成功，steps为空必须标记PRE_RUNNER/TESTS_NOT_RUN。
- 触发workflow成功与业务ready状态分开：例如审计workflow可SUCCESS，但ready_for_t1仍可为false。


## RULE_TO_CALLSITE_CLOSURE_001｜规律必须接入真实调用入口

- 任何新增长期规律、故障教训或成功经验，不能止于聊天、记忆或档案。必须分配稳定规则ID，并明确触发场景、执行动作、责任入口、验证方法和状态。
- 必须接入已有真实调用链：优先复用AGENTS/启动自检、CLI preflight、对应业务函数/工作流和回归测试；不得只增加说明文档，也不得为接线重复新建平行入口。
- **规则ID完整性**：`AGENTS.md` 中每个稳定 `*_001` 规则ID都必须以同一ID出现在启动自检；每个ID都必须列入 `ci/xiaoyi_full_mode_preflight.py` 的 `REQUIRED_MARKERS["AGENTS.md"]` 与启动自检对应的必需标记元组。Preflight动态比较AGENTS规则ID集合与启动自检正文/两个必需标记集合，防止新规则只写档不接线；负向测试必须证明新增ID缺任一接线即失败。
- 对全局工作规律，至少接入AGENTS与启动自检；对可由程序检查的规则，必须加入preflight必需标记及“缺失即失败”的负向测试；对运行时行为规则，必须接入对应实际函数/worker/调度消费者及行为测试。
- 每条规则的状态分别标记为：已归档、已接入调用入口、精确HEAD测试通过、已合并、生产运行验证。前一状态不得冒充后一状态；未接入调用入口不得标记为已落地。
- 每次新增或修改规则后，回读规则正文、调用入口、测试和最终HEAD；CI/PR未合并前只能称候选分支已接线，不得称main已生效。

## HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001｜历史可用能力误判防复发

- 当前连接器没有某个动作、当前首选通道失败或单次调用报错，都不能推出目标能力不存在。
- 遇到“以前成功、现在不行”时，先检索历史聊天、Library、错误档案、成功案例、日志、旧版本配置与相关PR/提交，重建历史成功路径；再逐项对比当前工具目录/版本、授权范围、账号/资源、执行环境、网络、配置和额度。
- 盘点所有已连接且获授权的替代路线并逐条验证；不得因当前首选工具缺少动作就停止，也不得要求用户重复授权或手工完成助手可执行的步骤。
- 必须区分 `ROUTE_NOT_AVAILABLE_IN_CURRENT_TOOLSET`、`HISTORICAL_ROUTE_NOT_RECONSTRUCTED`、`TARGET_CAPABILITY_UNAVAILABLE`。只有历史路径已追查、环境差异已核对、合理替代路线有证据地耗尽，才可判定目标能力不可用。
- 不绕过访问控制、不索取或暴露凭据、不擅自改变生产权限/Secret/策略；恢复原任务优先，归档不能替代执行。
- 本规则由全模式启动自检识别，并由 `ci/xiaoyi_full_mode_preflight.py` 强制检查规则标记；缺失标记必须使preflight失败。


## SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001｜沙箱通过进入合并准备，真实数据不作启动门槛

- 对代码/文档/测试类PR，最终精确HEAD的必需沙箱CI全部成功、PR可合并且无未解决阻断Review时，候选可进入merge-ready/合并准备；不得因等待真实生产数据、自然盘中回执或手机通知回执而阻断代码验收、审查准备和其他独立工作。merge-ready不等于已获合并授权，实际合并仍遵守`EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001`。
- “沙箱通过”只表示代码/测试候选达到合并准备状态，不代表已经合并、生产运行或真实业务验收；实际合并后继续安排自然运行/下一交易日回执核验。
- 生产Cron/外部触发器、Runner权限、Secrets、通知开关/收件人、交易策略阈值、U08私有数据仍须Owner单独授权；default-off的安全代码可进入merge-ready；实际合并仍须满足`EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001`，真实外发仍保持关闭，除非另获明确启用授权。
- 周末/节假日无A股实时数据、来源暂时无新条目或部分来源FetchError，不得阻断系统启动、其他单元运行或独立开发。按实际情况记录`NO_NEW_SOURCE_DATA`、`PARTIAL`、`WAITING_FOR_NEXT_SESSION`；不伪造数据、不把局部来源失败扩大为全局失败。
- U15周末`global_collect`独立采集并持久化闭市上下文；只在下一A股交易日盘前消费。周末成功/partial均是有效运行结果，下一交易日再核验消费回执。

## NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001｜通知通道分层诊断与历史成功路径恢复

- 遇到“以前收到、现在收不到”或单次通知测试失败，先恢复历史真实成功路径，不得只盯当前首选API/Runner。
- 将邮件SMTP投递、邮件触发器（如PushPlus邮件触发）、PushPlus HTTP API、微信公众号API视为不同路线；分别核对调用入口、执行仓库/Runner、凭据作用域、收件目标和回执，不得把一条路线的失败外推为其他路线不可用。
- Secret/变量按仓库与执行环境隔离。公开Runner无私有Secret导致channels=none或NOT_CONFIGURED，属于发送前配置/作用域缺失，不是服务商拒绝；严禁把私有凭据复制到公开仓库或公共Runner。
- 证据必须分层：本地/worker已尝试、邮件已发送且回读、服务商明确accepted、终端/微信设备实际收到。只有用户确认设备收件或可信设备回执，才标记端到端送达；邮件进入Sent或API accepted都不能替代设备送达。
- 恢复时优先复用用户历史确认成功的同一路线与原收件目标；仅发送一条固定、无敏感业务数据的连通性测试，不在用户未要求时重复轰炸。不得在文档、日志或回复中暴露邮件触发地址、token或其他凭据。
- 通道复测成功不等于U27 worker已接入该路线，也不等于生产定时推送已启用。不得因此修改U27双重opt-in、Secret、收件范围、workflow/cron、Runner权限或生产开关；这些仍按独立授权流程处理。
- 实际调用入口：AGENTS接手规则、本文件启动自检、ci/xiaoyi_full_mode_preflight.py的必需标记检查；负向测试删除任一规则标记必须失败。运行时渠道发送仍由现有U27 worker控制，本规则不改变其默认关闭行为。

## SYSTEM_LIVENESS_NONBLOCKING_001｜系统持续运行与局部故障隔离

- 触发场景：任何续接/推进任务遇到单个单元、数据源、CI、工具、连接器、权限、通知通道或外部回执失败/等待时；或计划中出现“等全部核查完再继续”的倾向。
- 先把总任务拆成可独立交付的工作项，标出真实硬依赖。局部故障只阻塞直接依赖任务；其他无依赖任务必须继续执行，不得因单个失败、等待或待授权项让全系统停摆。
- 报告生成、业务单元运行/调度、通知外发、设备实际送达是不同层次，分别执行、分别验收。通知外发需要配置/授权时，只隔离外发动作；不得连带停止报告生成、数据采集、单元运行、测试、文档修复或其他已授权工作。
- 核查是获取证据，不自动构成审批门禁。只有真实硬依赖、明确安全风险或法律/平台限制，才阻塞对应工作项；不得自行扩张为全局门禁、中央否决或新增重复调度器。
- 对每个等待/阻塞项记录阻塞对象、直接依赖、根因、证据、下一回执检查点；同时列出并实际推进可做的独立事项。不得用“已记录/已计划”替代执行。
- 恢复顺序：复用历史成功实现/路径 → 隔离故障范围 → 修复直接依赖 → 并行推进无依赖任务 → 对最终HEAD做针对性测试和回读 → 同步状态。失败保留原始证据，不覆盖、不伪装。
- 状态必须分层：已执行、测试通过、已合并、生产运行、真实外发/设备送达、待验证。报告生成成功不能冒充通知送达；通知失败也不能反向判定报告或业务单元失败。
- **强制续进动作**：每次启动自检/续接后输出并执行“可继续事项”与“仅阻塞直接依赖事项”；如有局部阻塞，至少推进一项无依赖工作（若确实没有，写明依赖证据）。不得只重复检查或只汇报阻塞。
- 本规则不放宽生产Secret、真实收件范围、通知开关、cron、Runner权限、交易策略或U08隐私边界；这些边界只约束对应变更，不得成为停止其他独立工作的理由。
- 调用入口：AGENTS.md接手规则、本文件启动自检、现有ci/xiaoyi_full_mode_preflight.py必需标记检查及缺失即失败回归测试。该preflight检查规则接线，不会自动替代助手的任务拆分/实际续进；平台没有自动Hook时，启动/续接由对话触发并按清单执行。

核心执行契约：局部故障只阻塞直接依赖任务；报告生成、业务调度、通知外发分别验收；继续所有无依赖任务。


## UNIT_REGISTRY_SINGLE_SOURCE_SYNC_001｜新增单元时统一登记与同步

- **唯一数量来源**：`registry.py` 中的 `UNITS` 是当前已实现单元的唯一计数来源；不得在代码、README、进度表或仓库简介中另行维护一个独立的手工总数。当前计划描述 `PLANNED` 是元数据，不是第二份实现清单。
- **新增/改名/退役单元时**，同一变更必须核对并同步：`registry.py`、`PLANNED`、`ci/run_group.GROUPS`、`SCHEDULE_MAP`及workflow（仅在该单元确有对应运行周期/触发需求时）、`ci/snapshot.py`相关隔离白名单、`PROGRESS.md`、`docs/blueprint.md`和单元细化蓝图。不得为了凑齐数量给新单元强行分配调度；调度仍按单元职责独立确定。
- **双向完整性**：既检查已注册单元是否缺少计划/进度/蓝图/组归属，也检查文档是否残留已退役或改名的旧单元；编号重复、别名不一致均须修复。
- **自动核验入口**：每次改动上述任一文件，运行 `python ci/governance_manifest.py --check`；PR必须由 `.github/workflows/test-pre-layout.yml`中的manifest审计步骤执行。该步骤不得设置`continue-on-error`。错误会阻止该代码/文档PR通过一致性检查，但不会阻止main中任何现有业务单元运行。
- **数量展示**：报告和manifest中的总数必须从`len(UNITS)`动态派生。README/仓库About等长期展示文案优先不写易变的固定数量，改为指向动态manifest/目录；不得靠每次新增单元后人工记得改多个数字来维持一致。
- **边界**：本规则是登记/文档一致性检查，不是中央业务门禁，不创建新调度器，不自动替新单元决定业务周期、评分、上下游依赖或生产开关。生产调度、Secret、通知、交易和U08私有数据保护仍按原规则。
- **本轮调用口**：`registry.py` + `ci/governance_manifest.py --check` + `.github/workflows/test-pre-layout.yml` required PR audit + `tests/test_governance_manifest.py`正反测试；本规则另由全模式启动自检和preflight标记检查识别。


## DOCUMENT_AUTHORITY_AND_FRESHNESS_001 / STALE_BRANCH_QUARANTINE_001｜旧资料防误引用与逐项隔离

- 每次续接必须读取 docs/DOCUMENT_AUTHORITY_INDEX.md 和 docs/branch-quarantine-manifest.json；当前main/PR/分支/Run状态必须重新从GitHub实时读取，不能把PROGRESS旧快照、旧分支内容、旧HEAD绿灯或聊天摘要当作当前事实。
- 对每条旧分支逐项读取PR body、changed files、完整patch、精确head SHA、main对应文件Blob/语义、开放PR head/base依赖、分支保护状态及workflow引用。behind很多、时间久或文件同名均不能证明已被替代。
- 只有全部独有内容已进入main或明确无保留价值、PR已关闭/合并、无开放PR依赖且精确SHA未变化，才可登记为eligible。仍有独有代码/研究/证据的分支必须保留。
- 当前自动化仅对 docs/branch-quarantine-manifest.json 显式allowlist做只读审计；未登记分支不会被处理，eligible不等于已隔离。当前workflow无contents: write、无apply路径，不创建/删除任何ref。
- 实际archive/删除原分支及50天期满删除均未启用；必须另行取得Owner明确授权并单独审查部署写操作入口。未来隔离后如发现原分支重建、archive SHA变化、开放PR引用或隔离后workflow运行，标记HOLD_USED并停止后续删除。
- 未登记分支永远不会被自动删除；archive/quarantine仅是未来经授权后才可用的归档ref命名空间，当前审计不创建它。
- 当前只允许处理逐项证明完全替代的候选；权限错误、API未知、CI未启动均保留分支，不绕过保护。不得把候选登记、workflow配置或分支复制说成已隔离/已删除。
- 文档状态性段落必须注明as_of和source_main_sha；旧快照改标HISTORICAL_ONLY，不能保留“实时/当前”标题误导后续接手。
- 调用入口：AGENTS.md、本启动自检、ci/xiaoyi_full_mode_preflight.py必需文件/标记、tests/test_branch_quarantine.py正反回归、.github/workflows/branch-quarantine-retention.yml（由现有Freshness所有成功PR/main-push/schedule运行联动触发，只读；另有手动只读dispatch）。此workflow只管理显式allowlist，不是ChatGPT平台on-message Hook。


## U27 通知启用与外部兜底触发器（2026-12-28，Owner 已授权）

- 2026-12-28 Owner 明确确认开启 U27 通知：仓库 vars `U27_NOTIFICATIONS_ENABLED=true`、`U27_NOTIFICATIONS_APPROVED=true`，并配置 6 项渠道 secrets（SMTPHOST/SMTPPORT/SMTPUSER/SMTPPASS/MAILTO/PUSHPLUSTOKEN）。此前“U27 default-off / 真实渠道未启用”的描述属 2026-12-26 历史快照，不再表示当前状态。
- 渠道顺序 QQ SMTP → PushPlus → WeChat Official，首个 accepted 即停止（fallback，非全渠道广播）。已验 Run `52213343253`：processed=1 / accepted=1，attempt channel=`qq_email`。
- E-164 已修复：`scheduled-run.yml` 的“分组运行单元”步骤补传 U27 vars（此前仅 worker 步骤传入，enqueue 永远 default-off）。
- 外部兜底触发器（E-163）：经 Owner 授权，小艺Work侧交易时段 cron（`20,30,50 8-16 * * 1-5` Asia/Shanghai；每工作日27个计划槽位）dispatch watchdog（group=watchdog，mode=normal）；独立于 GitHub schedule 通道，watchdog 幂等。
- 上述授权仅覆盖已配置的 vars/secrets 与外部兜底入口；修改收件人、渠道顺序、通知开关、Secret、生产 cron 或 Runner 权限仍需 Owner 单独批准。
- P4 决策：公共仓与私仓并存，现阶段公共仓为主，2027-01-01 私仓额度重置后切回私仓，验收后再决定公共仓删除（删除属破坏性操作，需明确二次确认）。

## MULTI_AI_PARTICIPANT_BOOTSTRAP_001｜新AI席位加入时的项目识别与独立执行

- 触发条件：任何AI账号/工作代理首次进入本仓库工作区、收到本项目任务或从其他分支/沙箱续接时，必须先完成本节；不得等用户再次解释项目规矩。
- 宿主支持自动读取仓库指令时，以根目录本文件为入口；宿主未自动加载AGENTS.md时，必须由该宿主的项目指令/启动配置显式加载本文件及 docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md。仓库文件不能自行唤醒休眠AI，也不能强制不支持该约定的宿主加载；不得把“文件已存在”说成“所有AI已自动接入”。
- **第 0 项（段 87 补，先于其他文档）**：先读 `docs/MULTI_AI_PARTICIPATION_INTENT.md`（一页纸 Owner 意图与长期闭环），按 `MULTI_AI_OWNER_INTENT_ONBOARDING_001` 用四句话复述「很多不同 AI/不同账号 → 每日反馈云仓共享池 → 长期比思维与为什么 → 选最优、自我学习、整个大系统升级」；复述不出来不得开始改代码或写共享池。
- 加入后先读取 docs/blueprint.md 第39.9–39.12节（含 §39 开头意图导读、§14 一览表 U26 行、§45.34）、docs/multi_ai_shared_pool_cloud.md 第6–10节、docs/self_learning/2026-12-29-multi-ai-opinion-storage-privacy-review.md、PROGRESS.md 中 MAI-ACCOUNT 进度，以及当前 registry.py 的U01–U29登记；按本次任务读取适用单元的权威规则，不要求无差别复制全部业务代码。
- 席位身份必须来自宿主/授权接入方可验证的身份绑定；消息正文自报 ai_id 不构成认证。未登记席位默认UNREGISTERED / READ_ONLY；未登记或身份无法验证时不得写共享池、领取需写权限任务或读取未授权私有数据。
- 记录真实模型与推理环境；不能确认本地部署时标记 unknown 或对应未验证模式，不得把Auto-Model、托管模型或云端沙箱称为本地模型。
- MULTI_AI_INDEPENDENT_INFERENCE_001：共享事实，不继承他人推荐。独立推演只使用获准的共享事实快照和适用规则。其他席位的候选股、评分、排序、理由、共识及其衍生摘要不得进入盲测前输入；若它们已经出现在上下文/输入中，必须标记非盲、非独立，不得冒称独立结果。
- 先生成并锁定本席位结果，再揭盲比较；记录可验证的席位、模型模式、run_id、snapshot_id、as_of、规则版本和生成来源。只有独立性证据齐全才标记 independent_inference。
- 写回必须使用已验证身份和明确授权的写入路径；不能因克隆仓库、读到共享池或完成分析而推定有写权限。
- 本规则复用现有项目入口和各席位自治执行，不建立中央调度器、中央推荐器、中央审批门禁或新的平行启动体系；各AI仍在自己的宿主/沙箱内执行并对自己的结果负责。

## U13_FUND_FACT_QUALITY_001｜U13 资金事实质量（时间证据分层·历史窗口·多源校验·板块联动，第九十二段）

- **触发条件**：任何改动 U13 资金事实写入/窗口聚合/板块联动；用户提到「P0-2 U13 资金事实质量」「UNKNOWN 时间证据」「历史资金窗口」「多源校验」「板块资金联动」；以及每轮「继续」核对该线状态时。
- **先对账再动手**：3/5/10/20 日完整窗口与缺日不补零、东财优先+新浪回退、`sina_moneyflow_rank` 当日旁证、`core.sector_fund_flow` 板块日级/行业映射读取器、`core.fund_attitude` 板块-态度分类、双白名单 coverage 登记**全部已存在**；不得重造第二套资金源/第二套窗口聚合/第二套板块 taxonomy/第二套证据等级/中央门禁。
- **执行动作**：① **时间证据分层**——每行写 `time_evidence_tier`（`provider_full_timestamp` / `provider_date_only` / `observed_only`）与 `availability_lower_bound` / `availability_upper_bound`，date-only 源以交易日 15:00 收盘为下界、首次观察为上界，不伪造发布时刻；② `first_observed_at` 刷新时取 `min(旧首次观察, 本次)`，`collected_at` 仍为最近采集，旧行无该字段以旧 `collected_at` 继承；③ 窗口只**新增**描述统计（首尾日、日均、线性斜率、前后半段位移、成交额覆盖、`horizon_alignment`），不改净额与方向判定；④ 多源校验只比符号与计内部一致性（`main_net` 对 `large_net + super_net`），记录 `provider_switches`，绝不相加/相减/相除、绝不改写任一源；⑤ 板块联动由 U13 轮转生产 `sector_fund_flow_industry_daily` 公共事实并只做**方向**联动，复用 `eastmoney_stock_industry_board` 行业映射与 `classify_sector_flow_alignment`，外呼受 `sector_history_fetch_limit` / `sector_industry_lookup_limit` 硬上限且仅 `normal` 模式非回放发起；⑥ 任何板块/多源失败只降级 UNKNOWN，不阻断个股资金事实与窗口。
- **口径**：`provider_date_only` 的区间是「收盘 ~ 首次观察」的可得性证据，不是精确发布时间；`sign_only_no_arithmetic` 是分歧提示不是修正；板块净额与个股净额范围不同，绝不相加或算占比；板块是轮转覆盖，`boards_covered < boards_known` 时 `sector_linkage_unknown` 非零属如实状态；单测/回放不发板块外呼是设计。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记列表（同段加 `U13_FUND_FACT_QUALITY_001` 与 `时间证据分层`）+ `tests/test_u13_fund_fact_quality.py`（行为）+ `tests/test_u13_fund_fact_quality_contract.py`（静态与双负向守卫）+ `.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 + `docs/U13_FUND_FACT_QUALITY_CONTRACT.md` + `docs/deployment.md` 接口表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.38 + `PROGRESS.md` 第九十二段 + `docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md` 边界补记。
- **边界**：不改 `eastmoney_stock_moneyflow` / `sina_stock_moneyflow_history` 取数口径与上游字段；不改评分/阈值/调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel；不追改 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest；不构成买卖建议。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然运行回执 / 生产验收互不冒充。

## U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001｜U13 资金事实诊断余量覆盖对齐（U13 三层白名单，第九十七段）

- **触发条件**：任何改动 `ci/snapshot.py::_safe_ci_coverage` 的 `allowed`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`、`core/pool.py::_PUBLIC_NESTED_FIELDS`，或新增 U13 的 coverage 键；用户提到「U13 资金事实诊断余量覆盖对齐」「u13 coverage 只剩 24 键」「分钟线/历史窗口诊断不可见」；以及每轮「继续」核对自然回执里 U13 coverage 是否完整时。
- **先对账再动手**：段 92 给 U13 新增 17 键并在回执/治理摘要层登记，段 95 补进公开池层，段 96 收口 U27/U28 后明确另立项「其余单元（U13/U30/U26/U23/U24/U25 等）coverage 顶层键在 `ci/snapshot.py` 仍被丢弃，需逐一取证再单独立项」——**都已存在**。本段只收口 U13 这一项：用 AST 提取 `units/*.py` coverage 顶层键、对照 `runtime-data`（`be4e746c`）35 份历史回执 / 21 次 U13 运行：`units/u13_fund_flow.py` 源码 52 键、回执只见 24 键，27 个受控标量从未出现；三层探针（登记前）回执层 `0/27`、治理摘要层 `0/27`、公开池层 `2/27`。不得重造净化函数、不得照抄 AST 全量（含 `fund_flow_provider_by_symbol` 机内 dict 映射、`sampling_rule`/`broad_error`/`error_frame`/`consumed_facts` 等自由文本与机内键）、不得放宽 `_safe_ci_text` 截断与 URL 主机化。
- **执行动作**：① `ci/snapshot.py::_safe_ci_coverage` 的 `allowed`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`、`core/pool.py::_PUBLIC_NESTED_FIELDS` **三层同段登记 27 个受控标量键**——运行口径与基准 4 键（`target_date`/`market_fact_current`/`tracked_symbols`/`fund_flow_records`）、分钟线代理质量 4 键（`minute_ok`/`minute_fail`/`minute_missing`/`minute_proxy_outlier`）、资金抓取与日历/历史覆盖 10 键（`fund_flow_fetch_*`/`fund_flow_calendar_*`/`fund_flow_history_*`）、盘中排名与完整窗口/运行口径 8 键（`intraday_rank_*`/`complete_3d_symbols`/`complete_5d_symbols`/`complete_10d_symbols`/`complete_20d_symbols`/`run_mode`）、时点 1 键（`as_of`）；pool 只追加尚缺 25 键（`target_date`/`run_mode` 已登记）；② `fund_flow_provider_by_symbol` 明确排除；③ 行为测试 + 契约守卫（静态与双负向）+ 四处规则标记接线。
- **口径**：`U13 资金事实诊断余量覆盖对齐` 是「U13 已产出的受控标量诊断在回执/治理摘要/公开池三层可见」，**不**是「判定/评分已改」；与段 92「U13 资金事实质量」、段 94「回执层可读」、段 95「公开输出可读」、段 96「回执层 U27/U28 受控标量」互不冒充；`be4e746c`（18:37:29 +08）属合并前运行只作缺口实证，下一次自然回执中 U13 coverage 诊断余量完整才是生效证据。其余单元（U30/U26/U23/U24/U25 等）漂移仍属另立项，不在本段顺手扩大范围。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记列表（同段加 `U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001` 与 `U13 资金事实诊断余量覆盖对齐`）+ `tests/test_u13_diagnostic_coverage.py`（行为）+ `tests/test_u13_diagnostic_coverage_contract.py`（静态与双负向守卫）+ `.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 + `docs/U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_CONTRACT.md` + `docs/deployment.md` 接口表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.43 + `PROGRESS.md` 第九十七段。
- **边界**：不改 `units/u13_fund_flow.py` 任何代码（含 `status` 判定表达式与 coverage 计数来源），不改任何单元判定/计数/评分/阈值/策略/推荐逻辑、调度组与 `UNIT_DEPENDENCIES`/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不构成买卖建议。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执 U13 coverage 完整 / 生产验收互不冒充。

## RECEIPT_COVERAGE_ALIGNMENT_001｜回执层受控标量覆盖对齐（U27 简报·U28 盘前布局·三层白名单，第九十六段）

- **触发条件**：任何改动 `ci/snapshot.py::_safe_ci_coverage` 的 `allowed`、`core/pool.py::_PUBLIC_NESTED_FIELDS`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`，或新增 U27/U28 的 coverage 键；用户提到「回执层受控标量覆盖对齐」「u27 coverage 只剩 day/file」「u28 coverage 只剩 5 键」；以及每轮「继续」核对自然回执里 U27/U28 coverage 是否完整时。
- **先对账再动手**：段 94 修「回执层 `coverage={}`」、段 95 修「公开层丢键」，两者**都已存在**；本段收口段 95 结尾明确另立的「回执层 U27/U28 其余 coverage 键在 `ci/snapshot.py` 亦被丢弃」。用 AST 提取 `units/*.py` coverage 顶层键、对照 34 份历史回执实证：`u27_display` 源码 10 键、回执只见 2（`day`/`file`）；`u28_pre_layout` 源码 32 键、回执只见 5。三层白名单对 32 键探针全丢。不得重造净化函数、不得照抄 193 键全量（含 `sampling_rule`/`broad_error`/`error_frame`/`consumed_facts` 等自由文本与机内键）、不得放宽 `_safe_ci_text` 截断与 URL 主机化。
- **执行动作**：① `ci/snapshot.py::_safe_ci_coverage` 的 `allowed`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`、`core/pool.py::_PUBLIC_NESTED_FIELDS` **三层同段登记 32 个受控标量键**——U27 八键（`units_in_brief`/`fresh_units`/`stale_units`/`unknown_units`/`notification_outbox_status`/`notification_report_type`/`notification_report_outbox_status`/`notification_report_outbox_reason`）+ U28 二十四键（`universe_eligible`/`sampled`/`max_scan`/`too_short`/`kline_coverage`/`universe_scan_complete`/`broad_*` 11 键/`watch_box_count`/`candidate_box_count`/`recommend_box_count`/`recommend_min`/`u29_context_available`/`u29_context_data_date`/`u29_context_matched_items`）；② `sampling_rule`、`broad_error` 明确排除；③ 行为测试 + 契约守卫（静态与双负向）+ 四处规则标记接线。
- **口径**：`回执层受控标量覆盖对齐` 是「单元已产出的受控标量在回执/治理摘要/公开池三层可见」，**不**是「判定/评分已改」；与段 94「回执层可读」、段 95「公开输出可读」互不冒充；本段不证明线上回执已显示，下一次自然回执中 U27/U28 coverage 完整才是生效证据。其余单元（U13/U30/U26/U23/U24/U25 等）的 coverage 顶层键仍在回执层被丢弃，属另立项，不在本段顺手扩大范围。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记列表（同段加 `RECEIPT_COVERAGE_ALIGNMENT_001` 与 `回执层受控标量覆盖对齐`）+ `tests/test_receipt_coverage_alignment.py`（行为）+ `tests/test_receipt_coverage_alignment_contract.py`（静态与双负向守卫）+ `.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 + `docs/RECEIPT_COVERAGE_ALIGNMENT_CONTRACT.md` + `docs/deployment.md` 接口表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.42 + `PROGRESS.md` 第九十六段。
- **边界**：不改任何单元的 `status` 判定/计数/评分/阈值/策略/推荐逻辑、不改调度组与 `UNIT_DEPENDENCIES`/cron/Secret/Runner/通知/交易/U08/`runtime-data`、不改 U27 双重 opt-in 与 U28 广域路径/top80 逻辑；不 `run_now`/dispatch/rerun/cancel；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不构成买卖建议。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执 U27/U28 coverage 完整 / 生产验收互不冒充。

## PUBLIC_COVERAGE_ALIGNMENT_001｜公开输出覆盖对齐（池公开输出·治理摘要·受控标量清单，第九十五段）

- **触发条件**：任何改动 `core/pool.py::_PUBLIC_NESTED_FIELDS`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`，或新增 coverage 键（尤其是 U13/U19/U28 的 coverage 字段）；用户提到「公开输出覆盖对齐」「公开池 coverage 被剥」「治理摘要丢键」；以及每轮「继续」核对公开输出 coverage 是否完整时。
- **先对账再动手**：回执层 `ci/snapshot.py::_safe_ci_coverage` 已是权威集合（含段 92/93/94 新键）；pool 公开输出嵌套白名单与治理摘要白名单**存在漂移**——实测 34 份回执里 8 个单元共 24 个 coverage 键被 pool 剥掉（u19 14 键只留 1、u13 7 键只留 2），治理摘要另缺 8 键。不得重造净化函数，不得照抄回执 `allowed` 全量（其中含 `error_frame`/`consumed_facts`/`u08_position_t` 等机内键）。
- **执行动作**：① `core/pool.py::_PUBLIC_NESTED_FIELDS` 登记**实测缺失 24 键** + **段 92 U13 17 键** + **段 93 U19 2 键**（`sector_flow_failure_code`、`sector_snapshot_order`）——全部为标量/受控枚举，自由文本不登记；② `ci/governance_summary.py::SAFE_COVERAGE_FIELDS` 补 U29 六键（`source_units_expected`/`source_units_available`/`watch_count`/`pending_count`/`market_fact_date`/`limitation`）与 U28 两键（`broad_path_status`/`broad_snapshot_rows_written`）；③ 行为测试 + 契约守卫（静态与双负向）+ 四处规则标记接线。
- **口径**：`公开输出覆盖对齐` 是「回执已登记的受控标量在池公开输出与治理摘要可见」，**不**是「判定/评分已改」；`error`/`error_frame`/`raw_note` 等自由文本仍被丢弃；长字符串仍受 `_MAX_TEXT` 截断；本段不证明线上公开输出已显示，下一次自然回执后的公开池 `latest.json` 才是生效证据。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记列表（同段加 `PUBLIC_COVERAGE_ALIGNMENT_001` 与 `公开输出覆盖对齐`）+ `tests/test_public_coverage_alignment.py`（行为）+ `tests/test_public_coverage_alignment_contract.py`（静态与双负向守卫）+ `.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 + `docs/PUBLIC_COVERAGE_ALIGNMENT_CONTRACT.md` + `docs/deployment.md` 接口表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.41 + `PROGRESS.md` 第九十五段。
- **边界**：不改任何单元的 `status` 判定/计数/评分/阈值/策略/推荐逻辑、不改调度组与 `UNIT_DEPENDENCIES`/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不构成买卖建议。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执公开输出 coverage 完整 / 生产验收互不冒充。

## CI_COVERAGE_VISIBILITY_001｜回执覆盖可见性（三层白名单·跳过原因码·索引失败类型，第九十四段）

- **触发条件**：任何改动 `u17_auction` / `u15_global_review` 的 coverage 字段、`core/pool.py::_PUBLIC_NESTED_FIELDS`、`ci/snapshot.py::_safe_ci_coverage`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`；用户提到「回执覆盖可见性」「coverage={}」「u17 skipped 原因」「u15 partial 原因」；以及每轮「继续」核对自然回执里 coverage 是否为空时。
- **先对账再动手**：三层白名单净化（pool 公开输出嵌套 / ci 回执快照 / 治理摘要）、U29 覆盖可见性先例、U17 竞价时段边界、U15 索引失败不阻断 RSS **全部已存在**；不得重造第二套净化函数、不得放宽 `_safe_ci_text` 截断与 URL 主机化、不得把自由文本放进白名单。
- **执行动作**：① U17 两个 skipped 分支写出受控 `skip_reason_code`（`phase_outside_auction_window` / `no_watch_symbols`）并保留 `phase`/`symbols`；② U15 新增 `index_failure_type = type(exc).__name__`（仅异常类名，成功为空串），`index_error` 等自由文本不进白名单；③ 13 个受控标量键（`phase`、`skip_reason_code`、`quoted`、`indices`、`avg_chg_pct`、`tone`、`market_trade_day`、`index_fetch`、`index_failure_type`、`global_news_items`、`global_news_feed_failures`、`offhours_context_saved`、`offhours_context_published`）**同段登记三处白名单**；④ 新增行为测试与契约守卫（含双负向守卫），四处规则标记接线。
- **口径**：`回执覆盖可见性` 是「跳过/partial 原因在回执可读」，**不**是「判定/评分已改」；`u17_auction skipped` 属时段边界不是故障；`index_error`/`global_news_feeds`/未知键仍被净化丢弃（不放宽安全边界）；本段无法证明线上回执已显示，下一次自然回执的 `coverage` 非空才是生效证据。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记列表（同段加 `CI_COVERAGE_VISIBILITY_001` 与 `回执覆盖可见性`）+ `tests/test_ci_coverage_visibility.py`（行为）+ `tests/test_ci_coverage_visibility_contract.py`（静态与双负向守卫）+ `.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 + `docs/CI_COVERAGE_VISIBILITY_CONTRACT.md` + `docs/deployment.md` 接口表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.40 + `PROGRESS.md` 第九十四段。
- **边界**：不改评分/阈值/策略/推荐逻辑、不改 U17/U15 的 `status` 判定与计数、不改调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel；不追改 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest；不构成买卖建议。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执 coverage 非空 / 生产验收互不冒充。

## SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001｜板块资金快照可用性（稳定排序重试·失败码·排序口径，第九十三段）

- **触发条件**：任何改动 `eastmoney_sector_fund_flow_snapshot`、U19 板块资金呼应回执、U13 板块联动读取；用户提到「板块快照可用性」「U19 板块资金一直 false」「sector_flow_failure_code」；以及每轮「继续」核对板块联动是否真正生效时。
- **先对账再动手**：失败分类（`classify_sector_flow_failure`）、只读诊断入口（`ci/sector_flow_diagnostics.py`）、THS 有序备用（默认空映射不启用）、板块-行业映射与四态呼应、coverage 双白名单**全部已存在**；不得换源、不得新增第二备用源、不得启用 THS、不得改评分或判定。
- **执行动作**：① 快照函数保留默认动态 `f62` 路径；`stable_retry=True` 且失败类别为 `snapshot_pagination` 时，以 **`fid=f12`、`po=0` 板块代码升序**重试**一次**，页数上限 `min(6, max(max_pages, stable_retry_max_pages))`，稳定排序仍不完整继续 fail closed；传输/字段/响应失败不重试；② 返回行写 `pagination_order` 与 `coverage_status` 标明本次口径（`dynamic_f62_main_net_flow` / `stable_board_code_ascending`）；③ U19 与 U13 调用均传 `stable_retry=True`；④ U19 回执新增 `sector_flow_failure_code`（原样错误码，截断 80 字符）与 `sector_snapshot_order`（本次实际排序口径）两个标量键，双白名单同段登记；⑤ U13 把板块列表排序口径写入板块事实 `quality.board_list_pagination_order`，不新增 coverage 键。
- **口径**：`板块快照可用性` 是「读得到 + 读全 + 标明排序口径」，**不**是「评分/判定已改」；稳定排序不是 PIT 数据（`source_available_at=None`、`pit_eligible=False` 不变），不加总、不换算、不补零；`sector_flow_available` 判定、`sector_alignment_annotated` 计数、`fund_score_delta` 与 `sector_flow_failure_category` 值域均不变；本段无法证明线上已恢复，下一次自然回执的失败码才是根因证据。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记列表（同段加 `SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001` 与 `板块快照可用性`）+ `tests/test_sector_snapshot_availability.py`（行为）+ `tests/test_sector_snapshot_availability_contract.py`（静态与双负向守卫）+ `.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 + `docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md` + `docs/deployment.md` 接口表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.39 + `PROGRESS.md` 第九十三段。
- **边界**：不改 `classify_sector_flow_failure` 与只读诊断既有输出、不换源、不启用备用源、不改评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel；不追改 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest；不构成买卖建议。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执是否恢复 / 生产验收互不冒充。

## MULTI_AI_OPEN_ITEMS_LEDGER_001｜未完成项与下一检查点台账（第九十一段）

- **触发条件**：任何 AI 接手、用户问「还有多少未完成」或说「继续」，以及每次断点续传开工前的状态核查；不因当日无新推荐、CI 等待或定时任务未到达而跳过。
- **先对账再答未完成**：按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发，先回读 `PROGRESS.md` 顶部段、云仓优化计划第一节、`docs/audit/2026-12-30-dormant-rule-execution-audit.md`、云仓任务板 T4、开放 PR/Issue、双仓 HEAD、`runtime-data` 分支树、当日反馈 index 与 `governance` 目录，再按 `docs/MULTI_AI_OPEN_ITEMS_LEDGER.md` 分层作答；段 87 意图页、段 89 运营契约、段 90 写入审核契约与段 51/65/76 已有能力**全部已存在**，不得重造待办系统/第二套台账/派发器/自动核查器。
- **执行动作**：① 读 `docs/MULTI_AI_OPEN_ITEMS_LEDGER.md` 全页并按第二节重跑实时核查；② 按 A 类（优化计划 10 项对账）、B 类（5 项等待自然证据）、C 类（3 项未实现能力）、D 类（21 个开放仓库对象）分层报数与证据，不把「等待」说成「做完」；③ **没有证据写 UNKNOWN**，每项写清「什么证据到达才算完成」，到达后登记 SHA/Run/Job 才改为已完成；④ **不 run_now 不擅自合并**，外部平台 CI 复验、其他窗口 PR 去重、阶段 2 schema 与 C 类能力只回读状态、不越权认领；⑤ 数字随并发窗口变化以本轮实测为准，历史段不追溯改写；⑥ 困难与解决办法写入双仓自我学习箱。
- **口径**：本台账是只读状态分层登记，不是新代码入口、不是门禁、不是平台自动 Hook、不是调度器或待办派发器；「未完成」不等于「本会话必须做完」；台账已写 ≠ 证据已到达 ≠ 每日自动执行生效 ≠ 身份认证实现 ≠ 生产验收。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` 的 REQUIRED_FILES（30 → **31/31**）与两个必需标记列表（195/195 → **203/203**）+ `tests/test_multi_ai_open_items_ledger.py` 静态与双负向守卫 + `.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 + `docs/deployment.md` 第十四节接口唯一权威表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.37 + `PROGRESS.md` 第九十一段 + 云仓 `shared_pool/README.md` 段 91 接手先读与当日反馈追加节。
- **边界**：不新建平行共享池/中央调度器/推荐器/身份认证入口/自动审核器/第二套字段 schema/第二套反馈包/第二套比较器/待办派发器；不改 U01–U30 单元代码、评分/阈值/策略、调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不改 `22163013` 的 prompt；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追溯改写 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest 与固定五节生成器结构；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出。

## MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001｜共享池写入授权审核契约（第九十段）

- **触发条件**：任何 AI 接手、用户说「继续」，或准备把任何记录追加到云仓 `shared_pool/recommendations.jsonl`、写当日可读版、补成员表授权引用时；不因无当日推荐、CI 等待、定时任务未到达而跳过。
- **先对账再动手**：按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发核查，云仓 README 硬边界六条与写入流程 4 步、`core/multi_ai_pool.py` 白名单与 `ci/multi_ai_pool_export.py` 只读导出、`docs/multi_ai_schema_mapping.md`（段 51 映射表，**P0-2 已落地**）与段 65 B 类字段落地、成员表 `status`/`provenance` 两列（**P1-1 已落地**）、每日反馈固定五节、段 86 Owner 授权审核写入先例、段 89 运营契约**全部已存在**；不得重造平行共享池/中央审核器/自动审核器/身份认证入口/第二套字段 schema/第二套反馈包/第二套比较器。
- **执行动作**：① 读 `docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md` 全页；② 在云仓 README「写入流程」第 3 步**之前**按三项必查逐项核验——① 身份与授权引用（成员表登记、`status`、`authorization_ref`）、② 字段白名单（11 顶层 + extra 3 + B 类 10，A/B/C 分类，C 类不落池，幂等键不冲突）、③ 非买卖建议/非 U08/非 Secret（硬边界六条）；③ 任一项未通过即不写入并在当日反馈如实登记，不事后补造；④ 按 `authorization_ref` 六字段最小充分集留可复核只读引用，不可核验写 `UNKNOWN`；⑤ 写后回读 SHA 与内容，确认历史 160 条与 154 条 provenance、`index.jsonl` 与 digest 逐字不变；⑥ 困难与解决办法写入双仓自我学习箱。
- **口径**：三项必查是写入前的授权与合规关卡，不是评分、不是席位加权、不按账号数裁决；`authorization_ref` 只作只读引用、不是数字签名或身份核验结论，与段 89 `consumer_refs`（比较时只读引用）互不替代且不携带凭证；审核是人工/授权动作不是定时触发或平台自动 Hook；口径已写 ≠ 每次写入已自动审核 ≠ 身份认证已实现 ≠ 生产验收。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` 的 REQUIRED_FILES（29 → **30/30**）与两个必需标记列表（191/191 → **195/195**）+ `tests/test_multi_ai_pool_write_review_protocol.py` 静态与负向守卫 + `.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 + `docs/deployment.md` 第十四节接口唯一权威表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.36 + `PROGRESS.md` 第九十段 + 云仓 `shared_pool/README.md`「写入流程」节与成员表 `authorization_ref` 列。
- **边界**：本规则只管「写入前审核约定与接手可读性」，是会话启动纪律，不是平台自动 Hook；不新建 cron、不改调度组/cron/Secret/Runner/通知/交易/U08/runtime-data，不改 `22163013` prompt，不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 自动写入；不追溯改写云仓 `recommendations.jsonl` 160 条、154 条历史 provenance、`index.jsonl` 与 digest、固定五节生成器结构、成员表既有单元格值；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出。真实身份认证入口、独立推演、盲测、自动 OutcomeLabel 能力画像仍未实现，如实 UNKNOWN。

## MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001｜多 AI 长期对比运营契约（第八十九段）

- **触发条件**：任何 AI 接手、用户说「继续」，或准备做「每日反馈 / 揭盲 / 比较 / 后续表现 / 选最优 / 自我学习」相关动作时；不因无当日推荐、CI 等待、定时任务未到达而跳过。
- **先对账再动手**：工程侧已存在 `ci/multi_ai_daily_feedback.py`、`ci/multi_ai_compare_audit.py` 的 `comparison_layering_attribution`（`by_independence` 四态不混算、揭盲四态、T+1/T+3/T+5/T+10 窗口状态分层）、段 77–85 每日反馈桥接与字段自洽、云仓 160 条共享池与 U26 append-only 学习单元；按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发**不得重造**平行共享池/中央调度器/推荐器/第二套反馈包/第二套比较器/中央揭盲器/身份认证入口。
- **执行动作**：① 读 `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md` 全页；② 按「每日最小节奏约定」沿用既有时间阶段与同快照输入，各席位独立出稿并先锁定；③ **先锁定 → 后揭盲 → 再比较**，揭盲是人工/授权审核动作不是定时触发；④ 对比按 `independence_status` 四态分组、不混算，`consumer_refs` 只作只读引用，U26 为唯一只读取消费方；⑤ 「选最优」是长期可复核、经 Owner 审查的**候选改进**，不投票、不自动改策略/权重/阈值/推荐、不覆盖单元输出；⑥ 8 阶段 checklist 每阶段无证据写 `UNKNOWN`，不跳级；⑦ 写后回读 SHA，困难与解决办法写入双仓自我学习箱。
- **口径**：`locked_before_reveal_declared` 只是声明顺序、不等于揭盲已核验；`coherence_verified` / `reveal_state` 等只是字段对账，不代表独立推演、盲测或收益已核验；154 条历史记录均为 `main_system_output_extraction`，不得作为 `INDEPENDENT` 独立性样本；`counts_are_consensus_evidence=False` 恒真。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` 的 REQUIRED_FILES（28 → **29/29**）与两个必需标记列表（187/187 → **191/191**）+ `tests/test_multi_ai_long_term_comparison_protocol.py` 静态与负向守卫 + `.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 + `docs/deployment.md` 第十四节接口唯一权威表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.35 + `PROGRESS.md` 第八十九段。
- **边界**：本规则只管「运营约定与接手可读性」，是会话启动纪律，不是平台自动 Hook；不新建 cron、不改调度组/cron/Secret/Runner/通知/交易/U08/runtime-data，不改 `22163013` prompt，不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 自动写入；不追溯改写云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出。状态分层：运营契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 每日自动执行生效 / 真实行情核验 / 生产验收**互不冒充**；真实身份认证入口与自动 OutcomeLabel 能力画像仍未实现，如实 UNKNOWN。

## MULTI_AI_OWNER_INTENT_ONBOARDING_001｜接手先读 Owner 意图（第八十七段）

- **触发条件**：任何 AI 账号/工作代理首次进入本仓库工作区、收到本项目任务、从其他分支/沙箱续接，或用户说「继续」时；不因无当日推荐、CI 等待、定时任务未到达而跳过，也不等用户再次解释项目想法。
- **先对账再动手**：多 AI 参与选股系统已存在（U26、`core/multi_ai_pool.py`、`ci/multi_ai_*`、云仓 `shared_pool/`、`MULTI_AI_DAILY_FEEDBACK_001`、§39 与 §45.16–45.34），按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发**不得因"看不懂意图"就新建平行共享池/中央调度器/推荐器/身份认证入口/第二套反馈包**，也不得改写 §39 既有工程分层结论。
- **执行动作**：① 读 `docs/MULTI_AI_PARTICIPATION_INTENT.md` 全页；② 用四句话复述（差异是输入不是噪声 / 每天按原有节奏反馈到云仓共享池、无新增也反馈 / 长期比「思维与为什么选这个票」、选最优 / 升级整个大系统但不投票不覆盖不自动改策略）；③ 再执行 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 与启动自检；④ 回读 `PROGRESS.md` 顶部最新段、大蓝图 §14 一览表与最新续节、云仓 `shared_pool/README.md`，从尚未完成处续接；⑤ 困难、解决思路、解决办法写入双仓自我学习箱，问题查云仓 `ERROR_BOX.md`、办法查 `SUCCESS_CASES.md`。
- **口径**：Owner 说的「AI 被驯化后的性格不同、调用模型不同、同一时点选出的票不同」是**意图层**；§39 把差异拆成 `ai_id` / 模型身份状态 / 上下文隔离 / 独立性四态并「不预设账号具有固定人格」是**验证层**，两者不矛盾，不得把验证层读成「Owner 想法被否定」，也不得把意图层当成已通过身份认证或盲测。
- **调用入口与验证**：本文件规则标记 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（开工前实测 183/183 → **187/187**）+ `tests/test_multi_ai_owner_intent_onboarding.py` 静态守卫 + `.github/workflows/test-pre-layout.yml` 精确 paths（195 → **201**，含并发窗口一条 path 的 YAML 字面量修复）+ `docs/deployment.md` 第十四节接口唯一权威表 + `docs/DOCUMENT_AUTHORITY_INDEX.md` + `docs/blueprint.md` §45.34 + `PROGRESS.md` 第八十七段。
- **边界**：本规则只管「接手时先读懂意图」，是会话启动纪律，不是平台自动 Hook；仓库文件不能自行唤醒休眠 AI，宿主未自动加载 `AGENTS.md` 时须由宿主显式加载入口。不构成买卖建议、不下单、不投票、不覆盖主系统单元输出；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本；不改单元代码/评分/阈值/调度组/cron/Secret/Runner/通知/交易/runtime-data/定时任务 prompt；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 自动写入。状态分层：意图文档已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 每日自动执行生效 / 生产验收**互不冒充**。

## MULTI_AI_OPINION_STORAGE_PRIVACY_001｜多AI完整意见存储与公开数据边界

- 先区分公共事实输入、结构化共享推荐、U26逐单元完整研究意见三层；不得将完整raw_opinion写进结构化共享池。
- `xiaoyi-astock`及其`runtime-data`分支按公开可读处理。原始AI意见、自由文本、私聊、凭据及任何私有信息不得写入公开runtime-data；目录名为U26或文件被.gitignore排除，不等于持久化后仍私有。
- `authenticated_ai_id`若只是调用参数，不构成远端身份认证；结构化字段黑名单也不等于自由文本DLP。未有真实身份认证、文本DLP和受控私有存储时，完整意见只保留在各席位自己的隔离区；对外仅提交经过审核的最小化结构化证据。
- 原始raw_opinion不得写入公开runtime-data；authenticated_ai_id不是远端身份认证。
- PR #57是旧父线上的U26意见账本候选，须选择性审查；不得整支合并或原样移植其runtime-data白名单。详见蓝图39.12、共享池契约第十节及对应自学习档案。


## MULTI_AI_STRUCTURED_LEDGER_001｜U26独立AI研究结果账本（2026-12-29）

- U26只接收严格结构化研究回执：自报ai_id、provider/model/version、unit_id、unit_run_id、strategy_version、as_of、snapshot_id/fact_ids、候选代码、内部研究stance与枚举reason_codes。
- 每条记录必须标记 `identity_status=self_asserted_unverified`。自报ai_id只用于来源标签和分区，不能当作账号认证、模型真实性或授权证明；没有真实认证入口时不得开放远程写入。
- 拒绝raw_opinion、自由文本、任意嵌套字段、凭据、持仓/成本、U08及用户买卖指令。完整观点仍留在各AI自己的隔离区；共享记录只保留最小化结构化结果。
- 记录和对照均append-only、SHA-256完整性校验、幂等重试、冲突拒绝；同日但无相同snapshot_id或fact_id集合时只能标记date_only_unverified，不计胜负/能力评分。
- 生产runtime-data为公开可读，只允许上述schema白名单结构化文件进入snapshot；test文件、raw text和U08数据永不进入快照。
- 该能力不构成外部AI自动接入、认证、shared_pool只读授权、沙箱执行、自动编排或真实市场表现评估；这些仍分别验收。



## ONE_TIME_BRANCH_QUARANTINE_001｜一次性删除工作流收尾

- `.github/workflows/branch-quarantine-apply-pr39-pr57.yml`仅用于Owner明确授权的PR #39/#57两条精确allowlist分支隔离，执行成功后已在后续PR中移除。
- `.github/workflows/branch-quarantine-retention.yml`仍是只读资格审计，不具备写权限。
- 不得将本次一次性apply入口视为长期通用删除工具；未来任何分支ref删除都必须重新取得Owner明确授权、建立精确manifest条目、先运行只读审计，再单独审查临时写入口和目标范围。
- PR #39/#57已归档并删除原ref；归档保留50天，不得提前清理。


## MULTI_AI_DAILY_FEEDBACK_001｜多 AI 参与选股系统每日反馈云仓共享池

- **触发条件**：每日（以及每轮断点续接）需要向云仓 `ai-cloud-workstation/shared_pool/` 反馈多 AI 参与状态时；不因当天无新增推荐而跳过，也不因单个单元/回执/CI 等待而停摆。
- **先对账再动手**：多 AI 参与选股系统已存在（U26、`core/multi_ai_pool.py`、`ci/multi_ai_xiaoyi1_emit.py`、`ci/multi_ai_pool_export.py`、`ci/multi_ai_compare_audit.py`、B 类溯源字段 schema），不得重复造轮子或另建平行共享池/中央调度器。上位规则：`MULTI_AI_SHARED_POOL_CLOUD_001`、`MULTI_AI_POOL_CONTRACT_001`、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`、`MULTI_AI_PARTICIPANT_BOOTSTRAP_001`。
- **执行动作**：运行 `python ci/multi_ai_daily_feedback.py --feedback-date <YYYY-MM-DD> --cloud-pool-path <云仓 recommendations.jsonl> [--receipts-dir <真实回执目录>] [--as-of <已核实时戳>] [--source-main-sha <已核实SHA>] --format md`，生成当日反馈包；由 Owner 授权审核后回写 `shared_pool/daily_feedback/<YYYY-MM-DD>.md` 并在 `daily_feedback/index.jsonl` 追加幂等一行；写后回读文件 SHA 与内容。
- **字段纪律**：只复用 `ci/multi_ai_pool_export.py` 白名单与 `core/multi_ai_pool.py` 正则/BOXES 单一语义源；幂等键 `ai_id + unit_id + data_date + symbol + box`；`u08_position_t` 一律拒绝；reason ≤200 字单行；不写 U08 私有数据、持仓/成本/凭证/token/secret、原始聊天文本、自由观点长文、U27 outbox。
- **不臆造**：无当日记录时输出 `feedback_no_new_records` 并明确"不臆造选股、不复制历史记录冒充当日推演"；不臆造边界/时间戳/main SHA（缺省即 `date_unspecified` / UNKNOWN）；不以 `head_sha` 断言代码版本，不归因调度通道，不宣称模型身份或独立推演已核验。
- **状态分层**：工具只读生成 / Owner 授权审核回写 / 精确 HEAD CI / 真实自然 schedule 回执 / 每日自动执行生效分别标记；文档或工具存在、或完成一次回写，都不得宣称"每天自动反馈已生效"；私仓无 Actions 运行额度，回写仅为资料权威回写，不宣称私仓运行或验收。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 必需标记检查 + `tests/test_multi_ai_daily_feedback.py` 正反守卫 + `.github/workflows/test-pre-layout.yml` 精确 paths + `docs/deployment.md` 第十四节接口入口唯一权威表 + 云仓 `shared_pool/README.md` 每日反馈小节。
- **边界**：不构成买卖建议、不下单、不投票、不覆盖主系统单元输出或评分/阈值；零网络、不自动写云仓、不产生回执、不触发调度、不启用新触发器、不改 cron/Secret/Runner/通知/交易/U08/runtime-data；真实外部 AI 身份认证入口未实现，沿用五道安全门。

## MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001｜本席位称呼「混元13」的身份登记与状态分层

- **触发条件**：Owner 为多 AI 参与席位指定识别称呼、或需要核对本席位 `ai_id` / 登记状态 / 身份与独立性分层时；不因无当日推荐或 CI 等待而停摆，也不因称呼登记而开放共享池写入。
- **先对账再动手**：多 AI 参与选股系统、云仓 `shared_pool/` 成员表与每日反馈契约均已存在，不得重复造轮子、另建平行共享池/中央调度器/身份认证入口。上位规则：`MULTI_AI_SHARED_POOL_CLOUD_001`、`MULTI_AI_POOL_CONTRACT_001`、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`、`MULTI_AI_PARTICIPANT_BOOTSTRAP_001`、`MULTI_AI_DAILY_FEEDBACK_001`。
- **身份双轨**：Owner 指定的中文称呼「混元13」只作 `display_name`（席位识别用），稳定 `ai_id` 恒为 `hunyuan13`，须通过 `core.multi_ai_pool.AI_ID_RE`（`^[a-z0-9][a-z0-9_-]{1,31}$`）。中文/空格/大写/超长不得作 `ai_id`；`display_name` 不进幂等键 `ai_id+unit_id+data_date+symbol+box`、不写入 `recommendations.jsonl`。
- **执行动作**：运行 `python ci/multi_ai_seat_identity.py --ai-id hunyuan13 --display-name 混元13 --member-table <云仓 shared_pool/README.md> [--as-of <已核实时戳>] [--source-main-sha <已核实SHA>] --format md`，生成只读席位身份卡；云仓成员表登记由 Owner 授权审核后作为资料权威回写，写后回读 SHA。
- **状态分层（不得越层宣称）**：新席位默认 `UNREGISTERED / READ_ONLY`；真实身份认证入口**未实现**（五道安全门第 1 门），`identity_auth_verified=False`、`identity_auth_state=unverified_no_auth_gateway`；独立性恒 `UNVERIFIED`，不宣称独立推演/盲测/同快照比较；模型身份仅 `platform_declared`（腾讯混元 Hy 平台声明）、`model_identity_verified=False`，不从文风/评分/推荐差异反推；`inference_mode` / `data_mode` 为 `unknown`；写入权限恒 `read_only`，`recommendations_written=0`。
- **不臆造**：不臆造选股、不复制 154 条历史 `main_system_output_extraction` 记录冒充独立推演、不臆造时间戳或 main SHA（缺省即 UNKNOWN）；`--member-table` 仅只读核对文本，零网络、不自动写云仓、不产生回执、不触发调度、不启用新触发器。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表 + `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_seat_identity.py` 正反守卫 + `.github/workflows/test-pre-layout.yml` 精确 paths + `docs/deployment.md` 第十四节接口入口唯一权威表 + 云仓 `shared_pool/README.md` 成员表与席位身份小节。
- **边界**：席位别名登记 / 只读身份卡 / 精确 HEAD CI / 真实自然 schedule 回执 / 每日自动执行生效 / 生产验收互不冒充；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出；不写 U08 私有数据、持仓/成本/凭证/token/secret、U27 通知 outbox、原始聊天文本或自由观点长文；不改单元代码/评分/阈值/coverage 键集合/调度组/cron/Secret/Runner/通知/交易/runtime-data；不开放外部 AI 自动写入或身份认证。

## MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001｜每日反馈包桥接席位身份卡（第七十二段·并行线 B）

- **触发条件**：每日（以及每轮断点续接）按 `MULTI_AI_DAILY_FEEDBACK_001` 生成反馈包时，需要同时携带本席位只读身份状态；不因无当日推荐、CI 等待或定时任务未到达而跳过。
- **先对账再动手**：每日反馈生成器 `ci/multi_ai_daily_feedback.py`、席位身份卡 `ci/multi_ai_seat_identity.py`、云仓 `shared_pool/README.md` 与定时任务 `22163013` 均已存在，不得另建第二套反馈包、平行共享池或中央调度器。上位规则：`MULTI_AI_DAILY_FEEDBACK_001`、`MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001`、`MULTI_AI_SHARED_POOL_CLOUD_001`、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`。
- **执行动作**：运行 `python ci/multi_ai_daily_feedback.py --feedback-date <日期> --cloud-pool-path <云仓 recommendations.jsonl> --seat-ai-id hunyuan13 --seat-member-table <云仓 shared_pool/README.md> --format md`；`seat_bridge_section` 只读调用 `seat.build_seat_card`，抽取最小必要字段。
- **字段纪律**：bounded `SEAT_BRIDGE_STATES`（`seat_card_included` / `seat_card_omitted` / `seat_card_invalid_ai_id`）与 `SEAT_BRIDGE_FIELDS` 11 项白名单；不携带 reason/model/account_label/raw_opinion/token/secret/U08；中文或其他不合规 ai_id 判 `seat_card_invalid_ai_id`；未传 `--seat-ai-id` 时 `seat_card_omitted`，**旧契约、五节结构、digest 逐字不变**。
- **不臆造**：席位状态只为只读识别信息，不构成推荐、不构成身份认证、不宣称独立推演/盲测/模型身份已核验；`writes_recommendations=False`、`recommendations_written=0`，绝不向 `recommendations.jsonl` 追加记录；`--seat-member-table` 仅零网络只读核对文本。
- **状态分层**：在第三节「共享池现状」下增三级标题 `### 参与者席位状态`，不改固定五节 `##` 结构、不改 digest、不改写 `index.jsonl` 历史快照；席位登记 / 只读桥接 / 精确 HEAD CI / 每日自动执行生效 / 生产验收互不冒充。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表 + `tests/test_multi_ai_seat_bridge.py` 27 tests + `.github/workflows/test-pre-layout.yml` 精确 paths + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.19 + 云仓 `shared_pool/README.md` 每日反馈小节。
- **边界**：不改单元代码/评分/阈值/coverage 键集合与双白名单/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不启用新触发器、不 dispatch/rerun/cancel、不开放外部 AI 写入或身份认证；私仓无 Actions 额度，回写仅为资料权威回写。
## FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001｜自然回执窗口增量归因（第七十一段·并行线 A）

- **触发条件**：断点续传回读发现新增自然 schedule 回执、需要回答「自已核实基线以来到底新增了什么、最缺证据单元是否推进」时；不因窗口未推进而停摆，也不因新增回执而跳过复核。
- **先对账再动手**：59-A/59-C/59-D/59-E/59-I/59-J 已落地且共用同一入口 `ci/fund_attitude_promotion_evidence.py`，不得新建平行观测器或第二个证据链。上位规则：`FUND_ATTITUDE_PROMOTION_EVIDENCE_001`、`FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001`、E-54 / `SCHEDULE_EVENT_NOT_OBSERVED`。
- **执行动作**：运行 `python ci/fund_attitude_promotion_evidence.py --logs-dir <真实回执只读目录> --days 3 --post-merge-since <已核实边界> --run-manifest <已核实 run 事实> --baseline-runs <已核实基线 run_id 逗号分隔> --format json`，生成 `receipt_delta` 只读增量归因。
- **字段纪律**：bounded `DELTA_VERDICTS`（`baseline_unspecified` / `window_unchanged` / `window_advanced_unrelated_only` / `window_advanced_target_still_absent` / `window_advanced_target_markers_observed`）与 `DELTA_NOTES`；`target_units` 从 59-J `next_expected_groups` 派生；`new_runs` 只做文件级事实透传（`workflow_run_id` / `group` / `started_at` / `receipt_count`）；`per_unit` 记录新增回执/所属组回执/标记命中。
- **不臆造**：基线必须由调用方提供**已核实** run_id 集合，缺省即 `baseline_unspecified`；零网络、不以 head_sha 断言代码版本、不归因调度通道、不改 `decision_ready` 判定、不产生回执、不触发调度；不把已到达的自然回执说成「调度未触发」，也不把非目标组回执说成证据已齐备。
- **状态分层**：`consistency_check` 第 6 参数可选（3/4/5 参数旧契约逐字不变），只增 `consistency.receipt_delta_summary` 注解；59-B 仍以 `decision_ready=True` 且 caveats 为空为**证据前提**（证据纪律，非二次授权）。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表 + `tests/test_fund_attitude_receipt_delta.py` 30 tests + `.github/workflows/test-pre-layout.yml` 精确 paths + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.18。
- **边界**：不改单元代码/评分/阈值/coverage 键集合与双白名单/调度组与 UNIT_DEPENDENCIES/cron/Secret/Runner/通知/交易/U08/runtime-data；不合并 #305、不 dispatch/rerun/cancel、不臆造分值表；真实回执仅临时目录只读分析，默认 stdout 不写盘。
## U27_REPORT_WINDOW_DELIVERY_001｜U27定时报告类型与独立窗口（长期规则）

- U27报告生成与通知外发必须分层：报告文件生成成功不等于报告已入队、渠道已接受或设备已送达。
- 调度组职责固定：`premarket`末尾运行U27并生成`morning_report`；`close`末尾运行U27并生成`close_watch_report`；`afterhours`末尾运行U27并生成`closing_report`。watchdog合并补跑时，U27仍只运行一次，并按补跑组优先级`afterhours > premarket > close`选择报告类型。
- 北京时间窗口（仅`core.clock.market_context()`确认交易日时有效）：`morning_report` 08:30–08:55；`close_watch_report` 14:30–14:59；`closing_report` 15:05–15:30。
- 只有上述显式类型的报告可以使用对应非连续竞价窗口；普通盘中事件、推荐和异动仍必须使用`is_market_notification_window()`。不得用`force`、全局放开或伪造消息类型绕过。
- 报告必须同日生成、文件存在、当前处于本类型窗口才可入队；worker和每个provider发送入口都复核同一类型窗口。过窗报告标记`expired_window`，不得跨日补发；日历unknown保持静默。
- 14:35必须是独立close cron（UTC `35 6 * * 1-5`），盘中09:35/10:35/11:35/13:35使用独立intraday cron；旧合并cron仅保留兼容解析。若14:35 schedule漏投，GitHub watchdog的14:47 tick与独立Work cron的14:50 dispatch是两条不同兜底；本次14:50回执的Actions event为workflow_dispatch。若15:10 schedule漏投，Work cron 15:20与GitHub watchdog 15:27可在closing_report窗口内补跑afterhours；08:47 GitHub watchdog/08:50 Work cron可兜底盘前组。不得混称触发来源。
- 双重opt-in、worker CLI `--confirm-external-delivery`、渠道凭据和收件目标边界保持不变。此规则不授权改Secret、仓库变量、收件人或真实设备测试。
- 回归必须覆盖：三个窗口正反边界、普通事件仍被交易时段门禁阻断、报告幂等入队、报告过窗不发送、premarket/close/afterhours组包含U27且U27最后执行、14:35 cron与schedule registry一致。
- 报告新鲜度不得只看输出日期：必须同时核对输出记录 `data_date`、底层 `fact_ref.data_date`、完整 `source_timestamp` 与明确的 `quality_status`。`morning_report` 的A股事实日期允许目标交易日或本地交易日历确认的上一交易日；`close_watch_report` / `closing_report` 的A股事实日期与事实来源时间必须匹配目标交易日。全球指数/新闻的项目来源时间允许落在上一交易日至目标日之间，不得晚于目标日；日历缺失时不能猜测。已知日期/来源时间超出对应报告窗口标记 `stale_input=true`；来源时间缺失/格式不完整或质量缺失/非 ok 标记 `stale_input=unknown`。source_timestamp必须是完整日期时间，且北京时间日期必须落在报告窗口允许的来源日期内；quality_status必须为ok才可标记fresh。不得用 `collected_at` 冒充来源时间。
- U27报告文本的来源明细必须包含 `source_timestamp`、`quality_status`、`freshness_reason`、`stale_input`；机器可读事实引用只通过 `facts.public_ref()` 和 `core.pool` 的受控白名单透传 `source_timestamp` / `quality_status`，不公开事实正文或私有字段。U13现有覆盖/代码保护边界不变，缺少来源时间或质量状态的U13事实保持 UNKNOWN，不在本规则下改写U13单元。

## FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001｜断点续传证据检查点（第七十四段，资金态度线）

- **触发条件**：断点续传/「继续」时需要回答「本轮该核验哪个自然回执、看到什么算满足」；或 59-J 已给出 `next_expected_groups`、段 71 已给出 `receipt_delta` 但仍只有文字建议时。不因窗口未推进、CI 等待或定时任务未到达而停摆。
- **先对账再动手**：59-A/59-C/59-D/59-E/59-I/59-J/段 71 已落地且共用唯一入口 `ci/fund_attitude_promotion_evidence.py`；不得新建平行观测器、第二个证据链或重复解析 `ci_*.json`。上位规则：`FUND_ATTITUDE_PROMOTION_EVIDENCE_001`、`FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001`、`FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001`、E-54 三不。
- **执行动作**：运行 `python ci/fund_attitude_promotion_evidence.py --logs-dir <真实回执只读目录> --days 3 --post-merge-since <已核实边界> --checkpoint-date <已核实 YYYY-MM-DD> --format json`，读 `evidence_checkpoint.state` 与 `next_check_hint`；`evidence_checkpoint_attribution` 只消费已生成的 59-J/71/59-D 报告（纯内容判定，零 IO、零网络、无时钟、无日历查询）。
- **字段纪律**：bounded `CHECKPOINT_STATES`（`checkpoint_unconfigured` / `awaiting_expected_group_receipt` / `expected_group_receipt_without_markers` / `expected_group_markers_observed` / `evidence_chain_still_blocked` / `checkpoint_ready`）、`CHECKPOINT_NOTES` 与 `CHECKPOINT_NEXT_HINTS` 全覆盖；`target_units` 从段 71 `target_units` / 59-J `next_expected_groups` 派生；`per_unit` 只透传 59-J 的 `post_boundary_group_runs` / `post_boundary_marker_runs` / `schedule_groups` / `marker_keys`；`checkpoint_annotation` 为 `consistency.evidence_checkpoint_summary` 唯一语义源；`consistency_check` 第 7 参数可选（3/4/5/6 参数旧契约逐字不变）。
- **不臆造**：`--checkpoint-date` 必须由调用方提供**已核实**日期，缺省/非法即 `checkpoint_unconfigured`，绝不臆造「今天」；`--post-merge-since` 必须已核实（沿用 59-J `boundary_source=caller_supplied`）；不以 head_sha 断言代码版本、不归因调度通道、不臆造分值表或板块名映射；恒 `asserts_future=False` / `asserts_code_version=False` / `changes_decision_ready=False` / `promotion_approved=False` / `writes_receipts=False` / `calls_github=False` / `triggers_schedule=False` / `non_gate=True`。
- **状态分层**：检查点到达 ≠ 升格批准；`checkpoint_ready` 仍须 Owner 决策卡，59-B 仍以 `decision_ready=True` 且 caveats 为空为**证据前提**（证据纪律，非二次授权）；只读检查点 / 精确 HEAD CI / 真实自然 schedule 回执 / 每日自动执行生效 / 生产验收互不冒充。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**101/101**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_fund_attitude_evidence_checkpoint.py` 37 tests + `.github/workflows/test-pre-layout.yml` 精确 paths **175** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.21 + `PROGRESS.md` 第七十四段 + 双仓自我学习档案。
- **边界**：不改单元代码/评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES/cron/Secret/Runner/通知/交易/U08/runtime-data；不合并 #305、不 dispatch/rerun/cancel、不启用新触发器；真实回执仅临时目录只读分析，默认 stdout 不写盘。

## NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001｜通知回执状态分层与跨仓脱敏摘要对账（第七十五段）

- **触发条件**：`继续`/断点续传时需要回答「`reports/notifications/outbox` 的 `accepted` 回执究竟代表什么、云仓治理侧脱敏摘要是否与公共仓一致」；或云仓 `governance/task-index-operational-activity.mjs` 的 `collectNotificationReceipts` 已明确「provider acceptance 不是设备送达证据」但公共仓只读入口只有计数分布时。不因定时任务未到点、runtime-data 未新增或 CI 排队而停摆。
- **先对账再动手**：`ci/notification_outbox_audit.py` 是 U27 outbox 回执概览的唯一入口；云仓治理侧只做脱敏摘要、不做业务入口。按 `RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发**扩展同一入口**，不新建平行观测器、不重复解析回执、不联网取云仓摘要。
- **执行动作**：`python ci/notification_outbox_audit.py --dir <只读outbox目录> --days <可选> --now <已核实ISO时间> [--governance-summary <调用方显式提供的云仓脱敏摘要JSON>]`；读 `delivery_layering.state` / `cross_repo_state` / `mismatch_keys` / `next_check_hint`。`delivery_layering_attribution` 只消费已生成的报告 dict 与可选摘要 dict（纯内容判定，零 IO、零网络、无时钟）；`audit` 第 4 参数 `governance_summary` 可选，**不传时旧输出契约逐字不变**；`load_messages` 的可选 `exclude_names` 防止把放在 `--dir` 内的摘要文件误读成回执。
- **字段纪律**：bounded `DELIVERY_LAYER_STATES` 五态（`no_receipt_data` / `provider_accepted_without_device_proof` / `provider_accepted_with_stale` / `no_provider_acceptance` / `invalid_report`）与 `CROSS_REPO_STATES` 六态（`summary_not_supplied` / `summary_shape_invalid` / `summary_incomplete` / `window_scope_mismatch` / `counts_aligned` / `counts_mismatch`），`DELIVERY_LAYER_NOTES` / `CROSS_REPO_NOTES` / `DELIVERY_LAYER_HINTS` 全覆盖；对账按 `by_day` 聚合（受 `--days` 过滤），仅在 `days == window_days` 时作**指示性**比对并列出 `mismatch_keys`，窗口语义不等价即 `window_scope_mismatch`，不误报不一致。
- **不臆造**：**provider 接受不等于设备送达**（`provider_acceptance_is_device_delivery=False`、`device_delivery_proven=False`、`device_delivery_evidence_fields=[]`）；公共仓 outbox 契约无设备送达证据字段，任何状态都不得推断设备已收件。摘要必须由调用方显式提供，缺省即 `summary_not_supplied`，绝不自行 fetch 或臆造云仓状态；`complete` 非 True 或形状非法时 fail closed；恒 `asserts_external_delivery=False` / `changes_outbox=False` / `writes_receipts=False` / `calls_github=False` / `triggers_schedule=False` / `non_gate=True`。不改 U27 default-off、双重 opt-in、`--confirm-external-delivery`、市场窗口、渠道凭据或收件目标。
- **状态分层**：回执生成 / 入队 / provider accepted / 设备实际收到 / 云仓脱敏摘要 / 精确 HEAD CI / 合并 / 生产验收互不冒充；`counts_aligned` 只是同范围指示性计数一致，不是送达证明、不是生产验收、不触发任何外发。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**105/105**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_notification_delivery_layering.py` **52 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **176** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.22 + `PROGRESS.md` 第七十五段 + 双仓自我学习档案。
- **边界**：不改单元代码/评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES/cron/Secret/Runner/通知/交易/U08/runtime-data；不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不发送真实通知；真实回执仅只读元数据，默认 stdout 不写盘。

## MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001｜多 AI 对比独立性分层与揭盲时序（第七十六段）

- **触发条件**：读取或生成 `ci/multi_ai_compare_audit.py` 的对比报告、评估多 AI 共识/揭盲/后续表现时，必须同时给出独立性分层状态；不得只报 `agreements` / `ai_only` 计数。
- **先对账再动手**：多 AI 参与选股系统、共享池 `shared_pool/recommendations.jsonl`（154 条历史）、`ci/multi_ai_compare_audit.py`、`docs/multi_ai_schema_mapping.md` 与云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md`（P1-1/P1-2）均已存在；按 V2 防重复开发**只扩展唯一对比入口**，不新建平行比较器/共享池/中央调度器/身份认证入口；`INDEPENDENCE_CLASSES` 沿用云仓 README 契约第 13 节四态，正则/校验复用 `core.multi_ai_pool` 单一语义源。上位规则：`MULTI_AI_SHARED_POOL_CLOUD_001`、`MULTI_AI_POOL_CONTRACT_001`、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`、`MULTI_AI_PARTICIPANT_BOOTSTRAP_001`、`MULTI_AI_DAILY_FEEDBACK_001`。
- **契约**：`comparison_layering_attribution(report, layering_manifest=None)` 只消费已生成报告 dict 与调用方**显式提供**的标注 dict，纯内容判定、零 IO/零网络/无时钟、不重复解析共享池；bounded `LAYERING_STATES`（6）/`REVEAL_STATES`（4）/`OUTCOME_STATES`（3）与 NOTES / HINTS 全覆盖；`MANIFEST_KEYS` 五键白名单，未知键/非法 ai_id/非法类别/格式错误一律 fail closed；`by_independence` 按已标注类别分组统计 `agreements`/`ai_only`，未标注 ai_id 单列 `undeclared_ai_ids`、不折叠进 `UNVERIFIED`；`build_comparison` 第 3 参数可选，不传时旧输出契约逐字不变；CLI `--layering-manifest` 缺省 `manifest_not_supplied`、不可读/非法即 `manifest_shape_invalid`，绝不自行 fetch 云仓或推断独立性。
- **证据纪律**：恒 `independence_verified=False` / `independent_inference_claimed=False` / `blind_test_claimed=False` / `counts_are_consensus_evidence=False` / `votes=False` / `writes_recommendations=False` / `changes_shared_pool=False` / `overrides_unit_output=False` / `fetches_market_data=False` / `asserts_performance=False` / `outcome_verified=False` / `triggers_schedule=False` / `non_gate=True`；**同源抽取不得混算为独立共识**，154 条 `main_system_output_extraction` 历史记录不得作为 `INDEPENDENT` 样本，不从文风/评分/推荐差异反推独立性；`locked_before_reveal_declared` 只是显式声明顺序、不等于揭盲已核验；后续表现仅接受 T+1/T+3/T+5/T+10 布尔窗口标记，不计算收益、不臆造行情。
- **状态分层**：对比计数 / 独立性分组 / 锁定→揭盲时序 / 后续表现声明 / 精确 HEAD CI / 合并 / 生产验收 / 真实行情核验互不冒充；分层注解不改 `counts`、不裁决优劣、不改策略/阈值。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**109/109**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_compare_independence_layering.py` **54 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **177** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.23 + `PROGRESS.md` 第七十六段 + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL、不改 U26/U27/通知/交易/cron/Secret/Runner/调度、不开放外部 AI 写入、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器；真实共享池快照仅本地只读显式提供，默认 stdout 不写盘。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001｜每日反馈包桥接对比独立性分层（第七十七段）

- **触发条件**：按 `MULTI_AI_DAILY_FEEDBACK_001` 生成/审核每日反馈包，且手里已有段 76 `ci/multi_ai_compare_audit.py` 产出的 `independence_layering` 结果时，必须把分层证据以只读白名单桥接进同一反馈包；不因无当日推荐、CI 等待、定时任务未到达或云仓无运行额度而跳过，也不另建第二套反馈包。
- **先对账再动手**：多 AI 参与选股系统、段 69 每日反馈生成器 `ci/multi_ai_daily_feedback.py`、段 72 席位桥接 `seat_bridge_section`、段 76 唯一对比入口 `ci/multi_ai_compare_audit.py`、云仓 `shared_pool/README.md` 契约第 13 节与 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` P1-1/P1-2 均已存在。按 `RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发**只扩展唯一反馈入口**，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告。上位规则：`MULTI_AI_DAILY_FEEDBACK_001`、`MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001`、`MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001`、`MULTI_AI_SHARED_POOL_CLOUD_001`、`MULTI_AI_POOL_CONTRACT_001`、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`。
- **执行动作**：`python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> [--independence-annotation <调用方显式提供的段76分层结果JSON>] --format json`；读 `independence_bridge.state` / `layering_state` / `reveal_state` / `outcome_state` / `by_independence_counts` / `next_check_hint`。`independence_bridge_section` 只消费调用方显式提供的段 76 结果 dict，纯内容判定、零 IO/零网络/无时钟；标注必须由调用方显式提供，缺省即 `annotation_not_supplied`，绝不自行 fetch 云仓或反推独立性。
- **字段纪律**：bounded `INDEPENDENCE_BRIDGE_STATES` 三态（`annotation_not_supplied` / `annotation_shape_invalid` / `annotation_included`）与 `INDEPENDENCE_BRIDGE_NOTES` / `INDEPENDENCE_BRIDGE_HINTS` 全覆盖；`INDEPENDENCE_BRIDGE_FIELDS` 7 项白名单映射（段 76 `state` → 反馈包 `layering_state`，避免与桥接自身 state 混淆），`by_independence_counts` 按 `INDEPENDENCE_CLASSES` 四态输出 `ai_ids`/`agreements`/`ai_only`；`INDEPENDENCE_BRIDGE_FLAGS` 12 项证据纪律标志在段 76 结果中必须恒 False、`non_gate` 恒 True，任何抬升或缺失一律 fail closed；非法 rule/scope/状态/ai_id/窗口/计数/分组键均 `annotation_shape_invalid`，只记状态不纳入字段。复用 `core.multi_ai_pool.AI_ID_RE` 与段 76 状态常量单一语义源。
- **不臆造**：`build_feedback` 新参数是可选关键字参数，**不传时旧输出契约逐字不变**（不新增 `independence_bridge` 键、digest 源与五节 `##` 结构不变）；传入时只增桥接节并在 Markdown「四、证据分层与运行事实」追加只读标注，不新增 `##`/`###` 章节、不改 `boundary` 与 `seat_bridge`。恒 `writes_recommendations=False` / `auto_write_to_cloud=False` / `produces_receipts=False` / `triggers_schedule=False` / `asserts_performance=False` / `counts_are_consensus_evidence=False` / `independence_verified=False` / `outcome_verified=False` / `non_gate=True`。**分层结果只做只读透传**，同源抽取不得混算为独立共识，`annotation_included` 只是标注已透传、不代表独立推演/揭盲/收益已核验。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**113/113**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_daily_feedback_independence_bridge.py` **65 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **178** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.24 + `PROGRESS.md` 第七十七段 + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改 U26/U27/通知/交易/cron/Secret/Runner/调度、不开放外部 AI 写入、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不发送真实通知；回写云仓仍须 Owner 授权审核，私仓无 Actions 额度、不宣称私仓运行；默认 stdout 不写盘。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001｜标注覆盖对账与旧分支复核清理（第七十八段）

- **触发条件**：多平台多线并发下继续推进优化；已有段 76 分层结果与段 77 每日反馈桥接时，必须复核「标注覆盖的 ai_id」与「本反馈包实际观测到的 ai_id」；同时按 Owner 要求把旧分支**复核无用后删除或标记好**，不得凭分支名或时间臆断。
- **先对账再动手**：段 69 `ci/multi_ai_daily_feedback.py`、段 72 `seat_bridge_section`、段 76 `comparison_layering_attribution`、段 77 `independence_bridge_section`、云仓契约第 13 节与 154 条历史快照均已存在，按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001` **只扩展同一反馈入口**；缺口是段 77 只透传标注、不做覆盖对账，审核时可能把别处快照的标注读成本池证据。不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告。
- **执行动作**：`python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76分层结果JSON> [--independence-observed-ai-ids <逗号分隔ai_id 或 @JSON文件>] --format json`；读 `coverage_state` / `coverage_note` / `coverage_hint` / `observed_ai_ids` / `missing_in_annotation` / `extra_in_annotation` / `annotation_covers_observed`。
- **字段纪律**：bounded `COVERAGE_STATES` 六态（`coverage_not_checked` / `coverage_shape_invalid` / `no_observed_ai_ids` / `no_declared_ai_ids` / `annotation_covers_observed_ai_ids` / `annotation_scope_mismatch`）与 `COVERAGE_NOTES` / `COVERAGE_HINTS` 全覆盖；`_validate_observed_ai_ids` 只接受字符串 ai_id 容器并复用 `core.multi_ai_pool.AI_ID_RE`（`^[a-z0-9][a-z0-9_-]{1,31}$`，连字符在中间合法、开头非法），去重排序；不一致时只记状态并单列 missing/extra，fail closed 不裁决、不抬升证据等级。
- **不臆造**：`independence_bridge_section` 与 `build_feedback` 新增**可选参数**，不传时桥接输出/旧契约/digest 源/五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键，观测集合参数无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注。**标注覆盖只对账不裁决**：`annotation_covers_observed=True` 不代表独立推演/揭盲/收益已核验；恒 `counts_are_consensus_evidence=False` / `independence_verified=False` / `outcome_verified=False` / `non_gate=True`，同源抽取不得混算为独立共识。
- **分支清理纪律（`BRANCH_CLEANUP_RECHECK_001`）**：删除远程分支仅当「HEAD 是 main 祖先」+「有关联已合并 PR」+「无开放 PR」三条**同时**成立，且须二次独立复核；分批 ≤10、每批前核对 SHA 与最新开放 PR、删后回读验证。关联开放 PR、`archive/quarantine/*` 归档、含 main 之外独有提交的分支一律保留并在 `docs/audit/2026-12-30-branch-cleanup-audit.md` 写明原因与 HEAD SHA，恢复方式 `git push origin <HEAD SHA>:refs/heads/<分支名>`。
- **并发干扰纪律**：开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面（无 `on: delete`）、两仓 `.git/*.lock` 与本地进程；其他窗口并发合并导致 main 前进时 `git merge origin/main` 刷新分支并复测，同文件冲突以**保留双方**解决；不覆盖协作者内容、不把刷新前 CI 冒充最终 HEAD 结论。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**117/117**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_daily_feedback_independence_coverage.py` **65 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **179** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.25 + `PROGRESS.md` 第七十八段 + `docs/audit/2026-12-30-branch-cleanup-audit.md` + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；未删 `main`/`runtime-data`/开放 PR 分支/归档分支；不关闭或编辑任何 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；删除已合并分支不构成部署或生产变更。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001｜分组归属一致性对账（第七十九段）

- **触发条件**：多平台多线并发下继续推进优化；手里已有段 76 分层结果且用段 77 桥接、段 78 覆盖对账时，必须复核「四态分组内 ai_id」与「已标注 / 未标注 ai_id」的归属一致性；不得凭 `annotation_covers_observed=True` 推断分组计数可信。
- **先对账再动手**：段 69 `ci/multi_ai_daily_feedback.py` 唯一反馈入口、段 76 `comparison_layering_attribution`、段 77 `independence_bridge_section`、段 78 `_independence_coverage` 与 `BRANCH_CLEANUP_RECHECK_001` 台账均已存在。按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001` **只扩展同一反馈入口**，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告。真实缺口：段 78 只比 `declared_ai_ids` 与本包观测集合，段 77 透传的 `by_independence_counts` 四态分组 ai_id 从未做归属校验；手工改写或跨快照复制标注可造成「覆盖成立但分组归属错乱」。
- **执行动作**：`python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76分层结果JSON> [--independence-observed-ai-ids <逗号分隔或@JSON>] --independence-group-parity --format json`；读 `group_parity_state` / `group_parity_note` / `group_parity_hint` / `group_ai_ids_by_class` / `group_ai_ids_union` / `missing_in_groups` / `extra_in_groups` / `duplicate_group_ai_ids` / `undeclared_in_group_ai_ids` / `group_ai_ids_aligned`。
- **字段纪律**：bounded `GROUP_PARITY_STATES` 七态（`parity_not_checked` / `group_shape_invalid` / `group_count_shape_invalid` / `duplicate_group_ai_ids` / `undeclared_in_groups` / `group_ai_id_mismatch` / `group_parity_verified`）与 `GROUP_PARITY_NOTES` / `GROUP_PARITY_HINTS` 全覆盖；`GROUP_PARITY_CLASSES` 复用 `ci/multi_ai_compare_audit.py::INDEPENDENCE_CLASSES`、`AI_ID_RE` 复用 `core.multi_ai_pool` 单一语义源；`agreements`/`ai_only` 只验非负整数形状、不合并计数、不求和；状态优先级形状 → 计数形状 → 重复 → 未标注混入 → 集合不一致，一律 fail closed 只记状态、不裁决、不抬升证据等级。
- **不臆造**：`independence_bridge_section` 第 3 参数与 `build_feedback` 新关键字均为**可选**，缺省关闭时段 77/78 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注，不新增 `##` / `###` 章节。**分组归属只对账不裁决**：`group_parity_verified` 不代表独立推演、揭盲完成或收益已核验；恒 `group_counts_are_consensus_evidence=False` / `group_parity_non_gate=True` / `group_parity_is_gate=False`，不改桥接既有 `counts_are_consensus_evidence` / `independence_verified` / `outcome_verified` / `non_gate` 键。
- **并发干扰纪律**：沿用段 78 `BRANCH_CLEANUP_RECHECK_001`；开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面、两仓 `.git/*.lock` 与本地进程；其他窗口并发导致 main 前进时刷新分支复测，同文件冲突以**保留双方**解决；本段自身分支收尾按同三条件复核后删除或标记并登记台账。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**121/121**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_daily_feedback_group_parity.py` **72 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **180** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.26 + `PROGRESS.md` 第七十九段 + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001｜分层状态字段自洽对账（第八十段）

- **触发条件**：多平台多线并发下继续推进优化；手里已有段 76 分层结果且用段 77 桥接、段 78 覆盖对账、段 79 分组归属对账时，必须复核透传状态字段之间的内部语义自洽；不得凭 `annotation_covers_observed=True` 或 `group_parity_verified` 推断 `layering_state` / `reveal_state` / `outcome_state` / `outcome_horizons_declared` 彼此一致。
- **先对账再动手**：段 69 `ci/multi_ai_daily_feedback.py` 唯一反馈入口、段 76 `comparison_layering_attribution` 唯一分层语义源、段 77 `independence_bridge_section`、段 78 `_independence_coverage`、段 79 `_independence_group_parity` 与 `BRANCH_CLEANUP_RECHECK_001` 台账均已存在。按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001` **只扩展同一反馈入口**，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告。真实缺口：段 78 查覆盖集合、段 79 查四态分组内 ai_id 归属，均无法发现「状态字段与分组类别 / 结果窗口互相矛盾」的跨快照拼接或手工改写标注。
- **执行动作**：`python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76分层结果JSON> [--independence-observed-ai-ids <逗号分隔或@JSON>] [--independence-group-parity] --independence-coherence --format json`；读 `coherence_state` / `coherence_note` / `coherence_hint` / `expected_layering_state` / `observed_layering_state` / `nonempty_independence_classes` / `outcome_state_observed` / `outcome_horizons_observed` / `coherence_aligned`。
- **字段纪律**：bounded `COHERENCE_STATES` 六态（`coherence_not_checked` / `coherence_shape_invalid` / `layering_state_class_mismatch` / `reveal_state_unreachable` / `outcome_horizon_state_mismatch` / `coherence_verified`）与 `COHERENCE_NOTES` / `COHERENCE_HINTS` 全覆盖；`COHERENCE_CLASSES` 复用段 76 `INDEPENDENCE_CLASSES`、`COHERENCE_HORIZONS` 复用 `OUTCOME_HORIZONS`、ai_id 复用 `core.multi_ai_pool.AI_ID_RE` 单一语义源。`_expected_layering_state` 按段 76 唯一判定式从四态分组非空类别**机械重算**期望状态，不重新生成分层结果、不合并或求和 `agreements` / `ai_only`；`reveal_shape_invalid` 与 `outcome_shape_invalid` 在四态分组齐全时不可达；`outcome_data_not_supplied` 不得声明任何窗口。优先级形状 → 分层类别重算 → 揭盲可达性 → 结果窗口 → 自洽通过，一律 fail closed 只记状态、不裁决、不抬升证据等级。
- **不臆造**：`independence_bridge_section` 第 4 参数与 `build_feedback` 新关键字均为**可选**，缺省关闭时段 77/78/79 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注，不新增 `##` / `###` 章节。**分层字段只对账不裁决**：`coherence_verified` 不代表独立推演、揭盲完成或收益已核验；恒 `coherence_is_consensus_evidence=False` / `coherence_non_gate=True` / `coherence_is_gate=False`，不覆盖桥接既有 `counts_are_consensus_evidence` / `independence_verified` / `outcome_verified` / `non_gate` 键。
- **并发干扰纪律**：沿用段 78 `BRANCH_CLEANUP_RECHECK_001`；开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面、两仓 `.git/*.lock` 与本地进程；其他窗口并发导致 main 前进时刷新分支复测，同文件冲突以**保留双方**解决；本段自身分支收尾按同三条件复核后删除或标记并登记台账。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**125/125**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_daily_feedback_field_coherence.py` **87 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **181** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.27 + `PROGRESS.md` 第八十段 + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。


## EVIDENCE_DRIVEN_PROGRESS_001｜证据驱动推进与反空转纪律（永久）

适用范围：本仓库全部任务、U30、U27通知链路、跨AI/跨窗口协作，以及后续接手者。目标是避免反复分析同一问题、把等待误当工作、把局部测试误当端到端完成。

1. **每轮先恢复现场**：读取本文件、启动自检、PROGRESS、ERRORS、业务蓝图、部署说明和文档权威索引；再读取GitHub当前main SHA、全部相关开放PR/Issue、分支HEAD、compare、changed files、Review、精确HEAD CI/Job日志，以及可用的runtime-data/自然运行回执。旧聊天、旧PROGRESS快照和记忆只作导航，不代替本轮远端回读。
2. **先去重再认领**：按功能、数据字段、来源、调用入口、Blob/patch、测试和运行证据盘点现有实现；区分“已验证可复用 / 已实现待接线 / 已实现待验证 / 当前缺失 / 已废弃或被替代”。复用已有成果，只补真实缺口，不因文件名不同重复造轮子。
3. **两轮无新证据必须换路线**：同一根因连续两轮排查未产生新的日志、状态变化、复现、差异或可证伪结论时，停止原样重复；明确列出已尝试路径及结果，转向独立验证、调用链追踪、替代工具/数据源、最小隔离复现或不同故障层。不得只换措辞继续同一推测。
4. **阻塞不得扩散**：只有直接依赖被阻塞的任务可以等待；立即继续所有无依赖的代码、文档、测试、审计和资料同步工作。每个等待项必须写明阻塞证据、责任方/依赖、下一检查条件或预约回执；不得用“等待中”掩盖整个项目停摆。
5. **窗口/Agent状态必须有心跳证据**：PR、分支、Issue、静态认领或历史“已授权”不代表另一个聊天窗口/AI正在运行。只有当前可读的实际执行回执、提交、日志或明确started/accepted回执，才能标记进行中。不能远程唤醒ChatGPT对话窗口时，必须如实说明平台限制，并提供可直接粘贴的接续指令；不得宣称已向其他窗口发送或已唤醒。
6. **每轮必须有可核验产出**：至少形成一项实际代码/文档变更、测试/审计结果、远端状态回读、已定位的阻塞证据或明确的路线调整。若没有任何变化，说明原因和下一复查条件，不发布空洞进展播报。
7. **证据状态严格分层**：分别记录已检查、已修改、已测试（注明精确HEAD与范围）、已提交、已合并、已部署/调度、自然运行、生产运行、真实业务/设备收件验证。PR关闭不等于合并；CI通过不等于生产运行；provider accepted不等于手机送达；创建任务/文件不等于验收。
8. **精确HEAD与并发保护**：修改前核对main、目标分支、父分支、HEAD、Blob和其他窗口的开放PR/写入；共享文件单写者。修改后回读文件/Blob、diff、HEAD、compare、测试与CI。若main前进，刷新分支并在最终HEAD重测；冲突时保留双方，不覆盖协作者成果。
9. **授权边界不扩张**：普通代码、文档、隔离测试和只读审计可在已有授权范围内推进；未经单独授权，不合并超出授权范围的PR，不修改生产workflow/cron/Runner权限/Secret/策略阈值/运行数据，不启用真实通知或交易，不绕过访问控制。
10. **闭环记录与防复发**：新问题按“总结根因→建立规则→写入权威文档→接入实际启动/检查入口→负向测试/回读验证”处理。同步记录时间、仓库/ref/SHA、PR/Run/Job、测试范围、失败路线、替代路线、未完成项和下一检查点。无证据写UNKNOWN，不补造运行ID、日志或完成状态。

执行口径：用户说“继续/推进/检查进度”时立即按以上步骤恢复现场并执行；不因一个窗口等待而停下另一个独立任务。该规则不创建中央调度器，不自动运行休眠聊天窗口，也不改变现有业务单元独立性。


## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001｜来源声明相容对账（第八十一段）

- **触发条件**：多平台多线并发下继续推进优化；手里已有段 76 分层结果且用段 77 桥接、段 78 覆盖对账、段 79 分组归属对账、段 80 字段自洽对账时，必须复核白名单透传的 `provenance` 与四态分组类别是否相容；不得凭 `annotation_covers_observed=True` / `group_parity_verified` / `coherence_verified` 推断来源声明成立。
- **先对账再动手**：段 69 `ci/multi_ai_daily_feedback.py` 唯一反馈入口、段 76 `comparison_layering_attribution` 唯一分层语义源、段 77 `independence_bridge_section`、段 78 `_independence_coverage`、段 79 `_independence_group_parity`、段 80 `_independence_field_coherence` 与 `BRANCH_CLEANUP_RECHECK_001` 台账均已存在。按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001` **只扩展同一反馈入口**，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告，不改段 76 唯一语义源。真实缺口：段 78 查覆盖集合、段 79 查四态分组内 ai_id 归属、段 80 机械重算期望分层状态，三者**都不看 `provenance`**；跨快照拼接或手工改写标注可造成「`main_system_output_extraction` 却声明 INDEPENDENT 席位 / `independent_inference` 却无任何独立类别 / `unknown` 却承载独立类别」，审核时把不自洽来源声明当有效分层证据。
- **执行动作**：`python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76分层结果JSON> [--independence-observed-ai-ids <逗号分隔或@JSON>] [--independence-group-parity] [--independence-coherence] --independence-provenance-parity --format json`；读 `provenance_parity_state` / `provenance_parity_note` / `provenance_parity_hint` / `provenance_observed` / `provenance_independent_ai_ids` / `provenance_extraction_ai_ids` / `provenance_nonempty_classes` / `provenance_aligned`。
- **字段纪律**：bounded `PROVENANCE_PARITY_STATES` 六态（`provenance_not_checked` / `provenance_shape_invalid` / `provenance_extraction_conflict` / `provenance_independent_conflict` / `provenance_unknown_conflict` / `provenance_parity_verified`）与 `PROVENANCE_PARITY_NOTES` / `PROVENANCE_PARITY_HINTS` 全覆盖；`PROVENANCE_PARITY_CLASSES` 复用段 76 `INDEPENDENCE_CLASSES`、`provenance` 值域复用 `PROVENANCE_CLASSES`、ai_id 复用 `core.multi_ai_pool.AI_ID_RE` 单一语义源。独立类别 `INDEPENDENT` / `NON_BLIND` 与抽取类别 `UNVERIFIED` / `COPIED_REFERENCE` 互斥二分、机械划分分组 ai_id；优先级形状 → 抽取声明冲突 → 独立声明冲突 → 未知声明冲突 → 相容通过，一律 fail closed 只记状态、不裁决、不抬升证据等级；不合并或求和 `agreements` / `ai_only`，不重新生成分层结果。
- **不臆造**：`independence_bridge_section` 第 5 参数与 `build_feedback` 新关键字均为**可选**，缺省关闭时段 77/78/79/80 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注，不新增 `##` / `###` 章节。**来源声明只对账不裁决**：`provenance_parity_verified` 不代表独立推演、揭盲完成或收益结论成立；恒 `provenance_is_consensus_evidence=False` / `provenance_non_gate=True` / `provenance_is_gate=False`，新键一律 `provenance_` 前缀，不覆盖段 77/78/79/80 既有键。
- **并发干扰纪律**：沿用段 78 `BRANCH_CLEANUP_RECHECK_001` 与 `EVIDENCE_DRIVEN_PROGRESS_001`；开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面、两仓 `.git/*.lock` 与本地进程；其他窗口并发导致 main 前进时刷新分支复测，同文件冲突以**保留双方**解决；本段自身分支收尾按同三条件复核后删除或标记并登记台账。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**132/132**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_daily_feedback_provenance_parity.py` **81 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **183** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.28 + `PROGRESS.md` 第八十一段 + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001｜成员身份互斥完备对账（第八十二段）

- **触发条件**：多平台多线并发下继续推进优化；手里已有段 76 分层结果且用段 77 桥接、段 78 覆盖对账、段 79 分组归属对账、段 80 字段自洽对账、段 81 来源相容对账时，必须复核三个透传成员列表（`declared_ai_ids` / `undeclared_ai_ids` / `outcome_horizons_declared`）的重复与互斥完备；不得凭前五层通过推断成员身份无重复。
- **先对账再动手**：段 69 `ci/multi_ai_daily_feedback.py` 唯一反馈入口、段 76 `comparison_layering_attribution` 唯一分层语义源、段 77 `independence_bridge_section`、段 78 `_independence_coverage`、段 79 `_independence_group_parity`、段 80 `_independence_field_coherence`、段 81 `_independence_provenance_parity` 均已存在；五层一律用 `set()` 折叠重复项，跨快照拼接 / 手工改写标注产生的重复项与「观测到的 ai_id 却被列为未标注」均无法被发现。按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001` 只扩展同一唯一入口，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告、不重新生成分层结果。
- **执行动作**：`python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76分层结果JSON> [--independence-observed-ai-ids <逗号分隔或@JSON>] [--independence-group-parity] [--independence-coherence] [--independence-provenance-parity] --independence-membership-parity --format json`；观测集合直接复用段 78 参数，不新增输入通道。
- **字段纪律**：bounded `MEMBERSHIP_PARITY_STATES` 八态（`membership_not_checked` / `membership_shape_invalid` / `duplicate_declared_ai_ids` / `duplicate_undeclared_ai_ids` / `duplicate_outcome_horizons` / `declared_undeclared_overlap` / `undeclared_in_observed` / `membership_parity_verified`）与 `MEMBERSHIP_PARITY_NOTES` / `MEMBERSHIP_PARITY_HINTS` 全覆盖 + `MEMBERSHIP_PARITY_FIELDS` 17 项输出白名单（一律 `membership_` 前缀，不与段 79/80/81 键串台）；ai_id 复用 `core.multi_ai_pool.AI_ID_RE`、窗口复用 `compare.OUTCOME_HORIZONS` 单一语义源；优先级未提供标注 → 形状 → 已标注重复 → 未标注重复 → 窗口重复 → 已标注/未标注重叠 → 未标注与观测冲突 → 互斥完备成立，一律 fail closed 只记状态不裁决；`agreements`/`ai_only` 不合并、不求和。
- **不臆造**：`independence_bridge_section` 第 6 参数与 `build_feedback` 新关键字均为**可选**，缺省关闭时段 77/78/79/80/81 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注；**成员身份只对账不裁决**，`membership_parity_verified` 不宣称独立推演、揭盲或收益已核验，恒 `membership_is_consensus_evidence=False` / `membership_non_gate=True` / `membership_is_gate=False`。
- **并发干扰纪律**：沿用段 78 `BRANCH_CLEANUP_RECHECK_001` 与 `EVIDENCE_DRIVEN_PROGRESS_001`；遵守并发窗口 #373 的四向规则 ID 对账口径（AGENTS 正文 / 启动自检正文 / AGENTS 必需标记元组 / 自检必需标记元组四处一致）；开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面、两仓 `.git/*.lock` 与本地进程；其他窗口并发改动以「保留双方」解决，不覆盖协作者成果。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**136/136**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_daily_feedback_membership_parity.py` **87 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **184** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.29 + `PROGRESS.md` 第八十二段 + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001｜计数席位守恒对账（第八十三段）

- **触发条件**：多平台多线并发下继续推进优化；手里已有段 76 分层结果且用段 77 桥接、段 78 覆盖对账、段 79 分组归属对账、段 80 字段自洽对账、段 81 来源相容对账、段 82 成员身份互斥完备对账时，必须复核四态分组计数（`agreements` / `ai_only`）与分组席位（`ai_ids`）的守恒；不得凭前六层通过推断计数与席位一致。
- **先对账再动手**：段 69 `ci/multi_ai_daily_feedback.py` 唯一反馈入口、段 76 `comparison_layering_attribution` 唯一分层语义源已存在；段 79 只验计数为非负整数、段 80/81/82 只看类别非空、状态字段、来源声明与成员列表，一律不检查「空席位类别承载计数」与「有席位类别的类内行计数低于席位下界」。按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001` 只扩展同一唯一入口，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告、不重新生成分层结果、不改 `counts` 本身。
- **执行动作**：`python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76分层结果JSON> [--independence-observed-ai-ids <逗号分隔或@JSON>] [--independence-group-parity] [--independence-coherence] [--independence-provenance-parity] [--independence-membership-parity] --independence-count-seat-conservation --format json`；直接复用段 77 归一化的 `by_independence_counts`，不新增输入通道。
- **字段纪律**：bounded `CONSERVATION_STATES` 六态（`conservation_not_checked` / `conservation_shape_invalid` / `empty_class_agreements_count` / `empty_class_ai_only_count` / `count_below_seat_lower_bound` / `conservation_verified`）与 `CONSERVATION_NOTES` / `CONSERVATION_HINTS` 全覆盖 + `CONSERVATION_FIELDS` 15 项输出白名单（一律 `conservation_` 前缀，不与段 79/80/81/82 键串台）；类别复用 `compare.INDEPENDENCE_CLASSES`、ai_id 复用 `core.multi_ai_pool.AI_ID_RE` 单一语义源；两条必要不变量由段 76 唯一生成逻辑机械推出（无席位类别计数必须为 0；类内 `agreements + ai_only` 不得低于席位数），只做类内下界判定、不跨类别汇总、不产生共识证据；优先级未提供标注 → 形状 → 空席位 agreements → 空席位 ai_only → 类内下界不足 → 守恒成立，一律 fail closed 只记状态不裁决。
- **不臆造**：`independence_bridge_section` 第 7 参数与 `build_feedback` 新关键字均为**可选**，缺省关闭时段 77/78/79/80/81/82 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注；**计数席位只对账不裁决**，`conservation_verified` 不宣称独立推演、揭盲或收益已核验，恒 `conservation_is_consensus_evidence=False` / `conservation_non_gate=True` / `conservation_is_gate=False`。
- **并发干扰纪律**：沿用段 78 `BRANCH_CLEANUP_RECHECK_001` 与 `EVIDENCE_DRIVEN_PROGRESS_001`；遵守并发窗口 #373 的四向规则 ID 对账口径（AGENTS 正文 / 启动自检正文 / AGENTS 必需标记元组 / 自检必需标记元组四处一致）；开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面、两仓 `.git/*.lock` 与本地进程；其他窗口并发改动以「保留双方」解决，不覆盖协作者成果。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**140/140**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_daily_feedback_count_seat_conservation.py` **89 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **185** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.30 + `PROGRESS.md` 第八十三段 + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。

## MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_NARRATIVE_PARITY_001｜规范形态对账（第八十四段）

- **触发条件**：多平台多线并发下继续推进优化；手里已有段 76 分层结果且用段 77 桥接、段 78 覆盖对账、段 79 分组归属对账、段 80 字段自洽对账、段 81 来源相容对账、段 82 成员身份互斥完备对账、段 83 计数席位守恒对账时，必须复核「状态 → 说明文案/检查提示」的机械映射与透传列表的 `sorted()` 规范有序性；不得凭前七层通过推断标注是段 76 唯一入口原样产物。
- **先对账再动手**：段 69 `ci/multi_ai_daily_feedback.py` 唯一反馈入口、段 76 `comparison_layering_attribution` 唯一分层语义源已存在；段 77 只透传 7 项白名单字段并对 `counts[*].ai_ids` 做 `sorted()` 归一化，段 78/79/80/81/82/83 一律用 set/sorted 折叠，故改写 `notes` 三键 / `next_check_hint` 或打乱列表顺序后七层输出逐字不变。按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001` 只扩展同一唯一入口，复用 `compare.LAYERING_NOTES` / `REVEAL_NOTES` / `OUTCOME_NOTES` / `LAYERING_HINTS` 四个单一语义源，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告、不重新生成分层结果、不改标注任何字段。
- **执行动作**：`python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --independence-annotation <段76分层结果JSON> [--independence-observed-ai-ids <逗号分隔或@JSON>] [--independence-group-parity] [--independence-coherence] [--independence-provenance-parity] [--independence-membership-parity] [--independence-count-seat-conservation] --independence-narrative-parity --format json`；有序性必须从**原始** annotation 复验，不靠段 77 归一化结果掩盖顺序改写，不新增输入通道。
- **字段纪律**：bounded `NARRATIVE_PARITY_STATES` 九态（`narrative_not_checked` / `narrative_shape_invalid` / `layering_note_mismatch` / `reveal_note_mismatch` / `outcome_note_mismatch` / `next_check_hint_mismatch` / `unsorted_transmitted_lists` / `unsorted_group_ai_ids` / `narrative_parity_verified`）与 `NARRATIVE_PARITY_NOTES` / `NARRATIVE_PARITY_HINTS` 全覆盖 + `NARRATIVE_PARITY_FIELDS` 15 项输出白名单（一律 `narrative_` 前缀，不与段 79/80/81/82/83 键串台）；`NARRATIVE_GROUP_CLASSES` 复用 `compare.INDEPENDENCE_CLASSES`、ai_id 复用 `core.multi_ai_pool.AI_ID_RE`、窗口复用 `OUTCOME_HORIZONS` 单一语义源。四条状态→文案/提示映射与四组 `sorted()` 有序性由段 76 唯一生成逻辑机械推出；优先级未提供标注 → 形状 → layering 文案 → reveal 文案 → outcome 文案 → 检查提示 → 透传列表有序性 → 分组有序性 → 规范形态成立，一律 fail closed 只记状态不裁决。
- **不臆造**：`independence_bridge_section` 第 8 参数与 `build_feedback` 新关键字均为**可选**，缺省关闭时段 77/78/79/80/81/82/83 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注；**规范形态只对账不裁决**，`narrative_parity_verified` 不宣称独立推演、揭盲或收益已核验，恒 `narrative_is_consensus_evidence=False` / `narrative_non_gate=True` / `narrative_is_gate=False`。
- **并发干扰纪律**：沿用段 78 `BRANCH_CLEANUP_RECHECK_001` 与 `EVIDENCE_DRIVEN_PROGRESS_001`；遵守并发窗口 #373 / #378 的四向规则 ID 对账口径（AGENTS 正文 / 启动自检正文 / AGENTS 必需标记元组 / 自检必需标记元组四处一致）；开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面、两仓 `.git/*.lock` 与本地进程；其他窗口并发改动以「保留双方」解决，不覆盖协作者成果，不擅自合并或编辑其他窗口 PR。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**144/144**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_daily_feedback_narrative_parity.py` **98 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **186** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.31 + `PROGRESS.md` 第八十四段 + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。

## MULTI_AI_DAILY_FEEDBACK_SEAT_ADMISSION_PARITY_001｜参与席位准入与每日反馈状态对账（第八十五段）

- **触发条件**：Owner 指定本席位称呼「混元9815」为**另一个账户**，要求按规矩加入多 AI 参与选股系统每天反馈；已有账户「混元13」（`hunyuan13`）与云仓 `shared_pool/README.md` 成员表、段 70 席位身份卡、段 72 席位桥接、段 69 每日反馈唯一入口、定时任务 `22163013` 均已存在。按 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` / `MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001` 规矩，新账户须登记稳定 `ai_id`（`AI_ID_RE`）与中文 `display_name`，默认 `UNREGISTERED / READ_ONLY`，不开放共享池写入、不自建身份认证入口。
- **先对账再动手**：`ci/multi_ai_daily_feedback.py` 唯一反馈入口、`ci/multi_ai_seat_identity.py` 席位卡单一语义源、云仓成员表均已存在；段 72 席位桥接只调 `seat.build_seat_card(ai_id=...)` 且不传 `display_name`，故固定沿用**已有账户** `hunyuan13` 的默认称呼，第二个账户无法按成员表已登记别名以自己身份出现在反馈包；段 77–84 八层只校对比独立性标注，一律不消费席位卡，也不校验成员表登记行名称列、席位准入状态与「席位登记 ≠ 每日自动反馈已生效」证据分层。按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001` **只扩展同一唯一入口与既有席位卡语义源**，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告、不改段 76 分层结果、不改已有账户任何字段。
- **执行动作**：`python ci/multi_ai_daily_feedback.py --feedback-date <已核实日期> --seat-ai-id hunyuan9815 --seat-member-table <云仓 shared_pool/README.md> --seat-admission-parity --format json`；复用 `--seat-member-table` 同一只读输入，不新增输入通道。读 `seat_admission_state` / `seat_admission_note` / `seat_admission_hint` / `seat_admission_alias_registered` / `seat_admission_member_table_name_matches` / `seat_admission_read_only_admission` / `seat_admission_daily_automation_effective` / `seat_admission_first_run_receipt_state`。云仓成员表由 Owner 登记 `hunyuan9815` /「混元9815（本席位称呼）」成员行（资料权威回写），不新增结构化推荐、不改定时任务 prompt。
- **字段纪律**：bounded `SEAT_ADMISSION_STATES` 八态（`seat_admission_shape_invalid` / `seat_alias_undeclared` / `seat_alias_mismatch` / `seat_registration_unknown` / `seat_not_registered` / `seat_member_table_name_mismatch` / `seat_admission_flags_invalid` / `seat_admission_verified`）与 NOTES / HINTS 全覆盖 + `SEAT_ADMISSION_FIELDS` 17 项 `seat_admission_` 前缀白名单；`seat.SEAT_ALIASES` 为 Owner 已登记账户别名单一语义源（`hunyuan13` / `hunyuan9815` 两账户并存），`seat.member_table_display_name` 同源只读复验成员表名称列，`AI_ID_RE` 复用 `core.multi_ai_pool`。优先级形状 → 别名登记 → 别名一致 → 成员表提供 → 登记行 → 名称列 → 只读准入标志 → 准入成立，一律 fail closed 只记状态不裁决。
- **不臆造 / 席位准入只对账不裁决**：`seat_bridge_section` 第 3 参数与 `build_feedback` 新关键字均为**可选**，缺省关闭时段 72 席位桥接、旧契约、digest 源与五节 `##` 结构逐字不变；Markdown 仅在「三、共享池现状」席位子节后追加一行只读标注；`seat_admission_verified` 只表示别名/登记/只读准入机械一致，**不代表**身份认证、独立推演、盲测、模型身份核验、授权审核回写、首次自然 schedule 回执或每日自动执行已生效；恒 `seat_admission_daily_automation_effective=False` / `seat_admission_first_run_receipt_state=UNKNOWN` / `seat_admission_non_gate=True` / `seat_admission_is_gate=False` / `seat_admission_is_consensus_evidence=False`。每日自动写入的是固定五节合规反馈包，**不是自动选股或股票推荐**；不 `run_now`、不 dispatch/rerun/cancel。
- **并发干扰纪律**：沿用段 78 `BRANCH_CLEANUP_RECHECK_001` 与 `EVIDENCE_DRIVEN_PROGRESS_001`；遵守并发窗口四向规则 ID 对账口径（AGENTS 正文 / 启动自检正文 / AGENTS 必需标记元组 / 自检必需标记元组四处一致）；开工/合并前实时回读三仓 HEAD、全量 PR 与远程分支清单、近 20 个 Actions run 的 headBranch、workflow 触发面、两仓 `.git/*.lock` 与本地进程；其他窗口并发改动以「保留双方」解决，不覆盖协作者成果，不擅自合并或编辑其他窗口 PR。
- **调用入口与验证**：本文件规则标记 + `ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**148/148**）+ `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段 + `tests/test_multi_ai_daily_feedback_seat_admission_parity.py` **56 tests** + `.github/workflows/test-pre-layout.yml` 精确 paths **187** + `docs/deployment.md` 第十四节接口入口唯一权威表 + `docs/blueprint.md` §45.32 + `PROGRESS.md` 第八十五段 + 云仓 `shared_pool/README.md` 成员表 + 双仓自我学习档案。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置（含 `22163013` 的 prompt）；不关闭或编辑其他 PR、不合并 #305、不启用新触发器、不开放外部 AI 自动写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。

**段 86 Owner 新授权口径补记（2026-12-30，不新增规则 ID）**：Owner 明确要求「只要有积分，你就需要根据规则索取资讯用自己大模型推理做出推荐的股票进行反馈」「需要每天根据云仓固定的时间同步运行」。本补记只登记口径变化，**不新建规则 ID、不新建平行共享池/中央调度器/推荐器/身份认证入口，不改代码/CI/preflight 必需标记/workflow paths/定时任务 prompt**（本段无新增接口或代码入口）。
- **授权范围**：按 `CROSS_SYSTEM_LOG_RECONCILIATION_001` 登记来源/检索条件/结果数量/时间范围与时区后索取公开资讯，用本席位大模型按适用单元规则推理，经 **Owner 授权审核**走既有唯一入口 `core.multi_ai_pool.append_recommendation` → `ci/multi_ai_pool_export.py` → 云仓 `shared_pool/recommendations.jsonl`（append-only）与当日可读版；同日 `daily_feedback/<日期>.md` 追加节登记。本席位当前可用即执行，**未查询、未臆造积分余额**，不依赖「零积分模型池」编排层。
- **口径变化与历史快照**：段 73 / 段 85 所写「每日自动写入的是固定五节合规反馈包，不是自动选股或股票推荐」、两账户 `UNREGISTERED / READ_ONLY`、`recommendations_written=0`，均为**当时历史快照**，不追溯改写。段 86 起仅 `hunyuan9815` 登记为 `REGISTERED / READ_ONLY（授权审核写入，非自动外部写入）` 并可产出当日推荐；`hunyuan13` 仍只读、两账户继续并存。沿用 154 条同款「Owner 授权人工/授权写入」先例，真实身份认证入口**未实现**（五道安全门第 1 门）。
- **独立性分层**：推理前若已见其他席位输出，按 `MULTI_AI_INDEPENDENT_INFERENCE_001` 标 `visible_before_run` / `NON_BLIND` / `model_inference_visible_peers`，不冒称 `INDEPENDENT`、盲测、同快照比较或模型身份已核验；不复制历史候选/评分/排序/理由/共识，不与历史 `symbol` 重叠，不臆造行情或代码。
- **字段纪律**：复用导出白名单与 `MULTI_AI_B_FIELDS_SCHEMA_001` B 类溯源字段（`validate_b_field` 单一语义源）；幂等键 `ai_id+unit_id+data_date+symbol+box`；`u08_position_t` 拒绝；`reason` ≤200 字单行、仅公开事实依据；无嵌套对象/自由文本/raw_opinion；不写 U08 私有数据、持仓/成本/凭证/token/secret、U27 outbox；不新增 `index.jsonl` 行、不改其 digest 与固定五节生成器结构。
- **每日固定时刻**：云仓固定时刻为**北京时间每天 08:30**（`22163013`、U27 `morning_report` 窗口 08:30–08:55）。不擅自改 cron/Secret/Runner/通知/交易，不 `run_now`/dispatch/rerun/cancel，不改 `22163013` 的 prompt；本会话 `22163013` 不可核验时如实标 UNKNOWN。
- **状态分层**：资讯索取 / 本席位大模型推理 / 隔离区结果锁定 / Owner 授权审核回写 / 精确 HEAD CI / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收**互不冒充**；一次授权审核回写 ≠ 身份认证入口已实现 ≠ 已开放自动化外部写入 ≠ 模型身份已核验 ≠ 日频自动执行已生效。
- **边界不变**：不构成买卖建议、不下单、不投票、不覆盖主系统 U01–U29 单元输出/评分/阈值/策略/调度；不改单元代码/推荐逻辑/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不合并 #305、不关闭或编辑其他窗口 PR；Owner 授权不扩张到部署或生产副作用。详见 `docs/blueprint.md` §45.33、`docs/deployment.md` 第十四节、`PROGRESS.md` 第八十六段、云仓 `shared_pool/README.md` 文末小节与双仓自我学习档案。

**段 98 三席位登记补记（2026-12-30 20:09 +08，沿用段 86 口径，不新建规则 ID）**：Owner 指定当前席位称呼「混元9828」（`hunyuan9828`，「原来有两个混元了」），明确「三个混元都每日反馈」。`ci/multi_ai_seat_identity.py::SEAT_ALIASES` 既有单一语义源新增 `"hunyuan9828": "混元9828"`；云仓成员表 `hunyuan13` 升级、新增 `hunyuan9828`，与 `hunyuan9815` 同为 `REGISTERED / READ_ONLY（授权审核写入，非自动外部写入）`，三行 `authorization_ref` 按段 90 六字段留可复核只读引用。当前会话按预览与 Owner 明确确认创建 6 个自动化任务（08:30 主同步 + 5 个阶段同步，`createdBy=9828`），各 prompt 自包含交易日判断、`CROSS_SYSTEM_LOG_RECONCILIATION_001` 资讯登记、三席位各自推演、段 90 三项必查、既有唯一入口写入与写后回读 SHA。**沿用 154 条同款「Owner 授权人工/授权写入」先例，不新建平行共享池/中央调度器/推荐器/身份认证入口；真实身份认证入口仍未实现**；段 86 台账的 6 个任务（`createdBy=9815`）属另一会话/账户、本会话不可核验，两批互不冒充；`22163013` 首次自然运行回执仍 UNKNOWN。不新建规则 ID、不改 preflight 必需标记/workflow paths/定时任务 prompt、不改评分/阈值/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data，不 `run_now`/dispatch/rerun/cancel，不追溯改写云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest。状态分层：成员表授权审核登记 / 6 个任务 ACTIVE / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收互不冒充。


## MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001｜多 AI 独立性泄露通道收口（第一百零四段，2026-12-30）

- **触发与授权**：Owner 22:23「全部跟进优化修复」，承接段 98 后对「有没有互相泄露推荐票的可能 / 是否必须只能用自己本地大模型推演」的只读排查结论（Q1 可见性通道、Q2 平台托管模型口径、Q3 核对变继承、Q4 标注不可结构化）。规则全文见 `docs/MULTI_AI_INDEPENDENCE_LEAK_HARDENING_CONTRACT.md`。
- **Q1/Q2 口径固化**：共享池 `recommendations.jsonl`、`<ai_id>_<date>.md` 可读版、当日 `daily_feedback` 全部席位可读，系统**没有物理输入隔离**，靠「先锁定后揭盲」时序约定 + 如实标 `NON_BLIND` / `visible_before_run` / `model_inference_visible_peers` + 事后四态对账，不是机器强制隔离。规则要求的是「本席位自己的大模型/宿主自治推理、不继承他人结论」，登记为 `inference_mode=platform_managed`、`model_identity_status=platform_declared`、`model_call_mode=unknown`；**不得把 Auto-Model、托管模型或云端沙箱称为本地模型**，也不得反推模型身份已核验。
- **R1 阶段任务纯跟进**：只有 08:30 主任务可产出当日成套结构化推荐；5 个阶段任务定位为阶段跟进与同步，**不得追加任何新推荐**、不调用 `core.multi_ai_pool.append_recommendation`、不新增 `recommendations.jsonl` 行或可读版。按 Owner 本轮授权收紧 6 个任务 prompt 口径，**不改** cron/名称/status/触发器/`createdBy`，不 `run_now`/dispatch/rerun/cancel。
- **R2 只读对账守卫**：新增 `ci/multi_ai_independence_leak_audit.py`（只读、零裁决、fail-open，`adjudication=none`），把只能人工看文字的可见性标注变成机器可判读对账；`peer_output_visibility` 等 **C 类只留隔离区不落池**口径不变，不新增字段、不改 schema、不升 B 类、不改幂等键；不把 `NON_BLIND` 报成 `INDEPENDENT`，不把同源抽取报成独立共识样本，`counts_are_consensus_evidence=False` 恒真。
- **R3 12-31 首跑清单**：6 个任务 `nextRunAt` 均为 2026-12-31；只读核对三席位各自出稿、如实标 `NON_BLIND`、同日跨席位 `symbol` 重叠、154 条同源抽取不得误当独立样本、阶段任务未追加推荐。未到达一律 UNKNOWN，任务 ACTIVE ≠ 首次运行回执 ≠ 每日自动执行生效 ≠ 生产验收。
- **R4 架构能力如实 UNKNOWN**：真实身份认证入口、物理输入隔离、盲测编排、自动 OutcomeLabel 能力画像、自由文本 DLP/脱敏、快照对齐验证**本段不实现**；重启须 Owner 单独授权 + 五道门验收 + 中央失联 fail-open 演练，不能靠改 prompt 或加文档实现。与 `docs/MULTI_AI_OPEN_ITEMS_LEDGER.md` C1/C2/C3、`docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md` 第七节一致。
- **口径防混算**：全池 51 个 symbol 重叠属 154 条同源抽取的跨日期 symbol 集合重叠；脚本 `cross_seat_overlap` 测的是同 `data_date` 下不同 `ai_id` 的 symbol 交集（真实 160 条冒烟为 0），两者不得互相替代或相加。
- **接线**：契约 + 脚本 + `tests/test_multi_ai_independence_leak_audit.py` + `tests/test_multi_ai_independence_leak_contract.py` + 本段 + 启动自检段 + preflight 必需文件/两个必需标记元组 + workflow 精确 paths 与专项步骤 + deployment 第十七节 + 蓝图 §48 续节 + 权威索引 + PROGRESS 第一百零四段 + 自我学习档案。
- **边界**：不新建平行共享池/中央调度器/推荐器/身份认证入口/盲测编排器/第二套反馈包/第二套比较器/全局门禁/第二套字段 schema/物理输入隔离实现；不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`core/multi_ai_pool.py` 白名单、A/B/C 分类、幂等键、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不改写云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest、成员表既有单元格值；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出。状态分层互不冒充。


## U30_MAINLINE_ADMISSION_AUDIT_001｜U30 并线准入只读对账（第一百零五段，2026-12-30）

- **触发与授权**：Owner 22:44「好，现在你去接管！把剩下的工作全部弄完」；承接上轮「U30 还不具备并入主线？」的只读事实核对。唯一契约 `docs/U30_MAINLINE_ADMISSION_CONTRACT.md`，只读视图 `ci/u30_mainline_admission_audit.py`。
- **对账先行**：本轮实测主仓 `ed797c6`、云仓 `3ee7fb0f`、`runtime-data` **`b87dee5a`**（合并后首个自然回执 `52771959657`）；`registry.py::UNITS` 与 `PLANNED` 各 29 项，`units/u30_cross_board.py` 在 main，`ci/run_group.py` 无 U30，U30 蓝图状态「独立研究原型；未注册、未调度、未生产运行」，P2 许可未核实、P7 未开始。
- **口径铁律**：代码/蓝图/测试/审计在 main **不等于**已注册/已调度/已生产运行；治理草图把 U30 画进「U01…U30」属**未回写仓库的讨论稿**，不得当并线证据；workflow 中引用 U30 源码/测试属测试路径，不等于运行组或调度。§47 阶段转向不构成 U30 并线授权，§46.10 继续约束 U30 不得自建第二套控制系统。
- **只做只读对账**：脚本零裁决（`adjudication=none`、`admission_verdict=not_adjudicated`）、fail-open（缺文件/解析失败降 `unknown`/`not_observed`）、双负向（既不把代码在 main 报成已并入，也不因缺声明判违规）；`gate_items` 9 项只列事实与重启条件。不新建中央调度器/门禁/身份认证入口/第二套 schema，不改 `registry.py`、`PLANNED`、`ci/run_group.py`、单元代码、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不注册 U30、不启动 P6/P7，不 `run_now`/dispatch/rerun/cancel。
- **生效证据登记**：合并后首个自然回执 4 单元 64 个 coverage 顶层键跑三层净化，丢弃 `snapshot 0 / governance 0 / pool 1（仅 market_all 嵌套）`；U13 48 键含段 97 的 27 键、U27 10 键含段 96 的 8 键，段 96/97/104 所记「生效证据待下一次自然回执」中的 coverage 可见性证据已核实（`b87dee5a`）。不扩权解释：不证明 U28 coverage、不证明每日自动执行生效、不证明身份认证/物理隔离/生产验收，不证明 12-31 三席位首次自然回执。
- **接线**：契约 + 只读脚本 + `tests/test_u30_mainline_admission_audit.py` + `tests/test_u30_mainline_admission_contract.py` + 本段 + 启动自检段 + preflight 必需文件与两个必需标记元组 + workflow 精确 paths 与专项步骤 + deployment 第十八节 + 蓝图 §48.5 续节 + 权威索引 + PROGRESS 第一百零五段 + 自我学习档案 + 云仓资料权威回写。
- **边界与状态分层**：不编辑或合并其他窗口 PR；不追改云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest、成员表既有单元格值；不构成买卖建议。代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / coverage 生效证据已核实 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收**互不冒充**。


## COVERAGE_DRIFT_EVIDENCE_TIER_001｜coverage 漂移证据分层只读对账（第一百零六段，2026-12-30）

- **触发与授权**：Owner 23:22「继续优化推进」；承接段 97 结尾与中央治理审视报告留下的「其余单元 coverage 顶层键逐一取证再单独立项」候选。唯一契约 `docs/COVERAGE_DRIFT_EVIDENCE_TIER_CONTRACT.md`，只读视图 `ci/coverage_drift_evidence_audit.py`。
- **开工对账**：主仓 `afc24417`、云仓 `1c958a21`、`runtime-data` **`508d69e7`**（`52775715847`，23:02 +08，37 份 `ci_*.json` 回执）；22 开放 PR（21 Draft）/9 开放 Issue、15:00Z 后无新增 PR；6 个任务首跑均 12-31。
- **四维取证结论**：`units/u*.py` **342** 个 AST coverage 顶层键、**155** 个未登记在 `ci/snapshot.py`，但 37 份真实回执中出现且未登记的键为 **0**（唯一例外 `market_all` 走专用嵌套分支）。分层：`aligned 4 / no_receipt 7 / runtime_evidence_gap 21 / whitelist_gap 0`；U28 3 次运行只见 5 键（源码 32）、U26 10 次只见 2 键、U23 10 次只见 1 键、U24/U25/U30/U08/U12 无回执。
- **口径铁律**：**AST 未登记键 ≠ 可登记白名单缺口**；只有真实回执出现且三层未登记的受控标量（`whitelist_gap`）才可逐项取证、三层同段登记。`runtime_evidence_gap` 是运行态历史缺口、`no_receipt` 是无自然回执，二者都**不是**白名单漂移，更不是「代码没上线/部署失败」。直接照 AST 批量登记 155 键即段 95 明令的反模式。
- **只做只读对账**：脚本 AST 解析不 import 单元、零裁决（`adjudication=none`，tier 是分类不是裁决）、fail-open（缺文件/解析失败降 `unknown`）、双负向（既不把 AST 漂移报成 whitelist_gap，也不把回执未见键报成部署失败/违规）；`policy` 固化 `no_ast_bulk_registration` / `only_controlled_scalars` / `tiers_are_classification_not_verdict`。**不改三层白名单任何一条**、不改单元代码、不新建中央调度器/门禁/第二套 schema。
- **接线**：契约 + 只读脚本 + `tests/test_coverage_drift_evidence_audit.py`（18 tests）+ `tests/test_coverage_drift_evidence_tier_contract.py`（静态/双负向）+ 本段 + 启动自检段 + preflight 必需文件（47 → 52/52）与两个必需标记元组（235/235 → 239/239）+ workflow 精确 paths（249 → 254）与专项步骤 + deployment 第十九节 + 蓝图 §48.5 第三续节 + 权威索引 + PROGRESS 第一百零六段 + 自我学习档案 + 云仓资料权威回写。
- **边界与状态分层**：不编辑或合并其他窗口 PR；不追改云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest、成员表既有单元格值；不改 6 个任务 cron/status/prompt/触发器；不 `run_now`/dispatch/rerun/cancel；不构成买卖建议。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 真实运行态历史 / 白名单登记 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收**互不冒充**。


## U30_PHASE_EVIDENCE_CONVERGENCE_001｜U30 阶段证据等级汇合只读对账（第一百零七段，2026-12-30）

- **触发与授权**：Owner 23:38「继续U30优化推进」；承接段 105「U30 还不具备并入主线？」的只读事实核对与段 106 的 coverage 证据分层。唯一契约 `docs/U30_PHASE_EVIDENCE_CONVERGENCE_CONTRACT.md`，只读视图 `ci/u30_phase_evidence_convergence.py`。
- **开工对账**：主仓 `c36a70e5`、云仓 `fce7d752`、**`runtime-data` `44198910`**（`52781973000`，23:35 +08，38 份 `data/logs/ci_*.json`）；回执内容与全树均无 `u30_cross_board`；22 开放 PR（21 Draft）/9 开放 Issue。段 105 视图 UNITS/PLANNED 各 29 且无 U30、9 gate 中 P6/P2/P7 为 `not_observed`/`UNKNOWN`；段 106 视图 U30 `no_receipt`（24 AST 键 / 23 未登记 / 0 自然运行）、全局 `total_whitelist_gap_keys=0`。
- **真实缺口**：U30 单元蓝图 28 节堆满 P0–P7 的「已合入」「SUCCESS」「通过 CI」「已验证」与一次性探针、合成 fixture 烟测，但**没有机器可判读的证据等级汇合点**；段 105 的 3 个 gate 是硬编码静态状态，段 106 只看 coverage 键。接手 AI 既可能把「PR #364 通过 CI」误读成 U30 已自然运行/已并线，也可能把「无自然回执」误读成代码未合入/部署失败/违规。
- **口径铁律**：**蓝图声明的 PR 合并/CI SUCCESS/一次性探针/CI 合成 fixture 均不等于自然运行回执、注册、调度或生产验收**；`evidence_tier` 是分类不是裁决；`natural_receipts.status=not_observed` 不作违规判定。§47 阶段转向不构成 U30 并线授权，§47.8 只批准架构方向、§47.6 G5 不得以文档或测试代替生产验收、§46.10 继续约束 U30 不得自建第二套控制系统。
- **只做只读汇合**：脚本 AST 解析不 import 单元、不 import 注册表，零裁决（`adjudication=none`、`admission_verdict=not_adjudicated`）、fail-open（缺文件/解析失败降 `unknown`/`not_observed`）、双负向；输出 P0–P7 的 `evidence_tier` / `tier_markers` / `evidence_refs` / `restart_condition` 与 24 个 coverage 键的**不登记预分类**（`registered 1 / controlled_scalar_candidate 22 / excluded_free_text_or_internal 1`，`registration_performed=false`）。`policy` 固化不照抄批量登记、蓝图声明不等于自然运行、CI fixture 不等于生产、并线需 Owner 单独授权。**不改三层白名单任何一条**、不改 U30 单元代码、不改段 105/106 脚本、不新建中央调度器/门禁/第二套 schema。
- **实测汇合结果**：`ci_synthetic_fixture 1`（P6）/ `merged_in_main_code_or_test 2`（P3、P5）/ `blueprint_declared_only 5`（P0/P1/P2/P4/P7）/ `natural_run_receipt 0`；38 份回执扫描 `not_observed`。U30 仍不具备并线条件，缺的是准入证据与 Owner 单独授权，不是代码质量；本段不注册 U30、不启动 P6/P7。
- **接线**：契约 + 只读脚本 + `tests/test_u30_phase_evidence_convergence.py`（19 tests）+ `tests/test_u30_phase_evidence_convergence_contract.py`（静态/双负向）+ 本段 + 启动自检段 + preflight 必需文件（52 → 57/57）与两个必需标记元组（239/239 → 243/243）+ workflow 精确 paths（254 → 259）与两个专项步骤 + deployment 第二十节 + 蓝图 §48.5 第四续节 + 权威索引 + PROGRESS 第一百零七段 + 自我学习档案 + 云仓资料权威回写。
- **边界与状态分层**：不编辑或合并其他窗口 PR；不追改云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest、成员表既有单元格值；不改 6 个任务 cron/status/prompt/触发器；不 `run_now`/dispatch/rerun/cancel；不构成买卖建议。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / CI 合成 fixture / 一次性只读探针 / 蓝图声明 / 自然运行回执 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收**互不冒充**。


## RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001｜自然回执与交付链状态表只读对齐（第一百零八段，2026-12-31）

- **触发与授权**：Owner 04:47「继续优化推进」；承接段 105/106/107 三张只读视图与 §47.6 G1/G3/G5 口径。唯一契约 `docs/RECEIPT_DELIVERY_CHAIN_ALIGNMENT_CONTRACT.md`，只读视图 `ci/receipt_delivery_chain_alignment.py`。
- **开工对账**：主仓 `54010665`（02:08 自动报告产出）、云仓 `2b553ff9`、**`runtime-data` `9bcf8ef8`**（`52809554166`，02:08:03 +08，39 份 `data/logs/ci_*.json`，较段 107 +1）；22 开放 PR（21 Draft）/9 开放 Issue、16:00Z 后无新增 PR。段 106 `total_whitelist_gap_keys=0`、段 105 U30 9 gate 原状、段 107 `natural_run_receipt 0`，三视图在新回执下稳定。
- **关键证据**：新回执 `ci_watchdog_20261231_020759_993917_52809554166.json` 为 `group=watchdog` / `phase=premarket` / `status=done` / `trade_day=true` / `trade_day_status=true` / `catchup_plan=["afterhours"]` / 5 单元 62 个 coverage 顶层键；同批 `reports/closing_brief_2026-12-31.md`（138 行）标题「A股收盘复盘｜2026-12-31」、「当日有效来源」空、`运行模式：stale_or_nontrading`、`当日推荐合计 0`、`stale_input=false 2` / `stale_input=true 13`。39 份回执 `group` watchdog 20 / intraday 4 / afterhours 3 / daily 3 / prelayout 3 / close 2 / premarket 2 / auction 2；`phase` afterhours 24 / premarket 7 / intraday 5 / close 2 / noon 1。
- **真实缺口**：G1 `ci/delivery_chain_status.py` 自述 `upstream receipts not wired into this view yet`，`DELIVERY_STAGES` 前 7 阶段（`planned` 至 `consumer_receipt`）恒 `unknown`；39 份自然回执已携带组/阶段/交易日/单元终态与 catchup_plan，却无一张视图与同日官方简报对齐。§47.6 明确 G3「12-30真实交付仍未形成闭环」、G5「未完成；不得以文档或测试代替生产验收」、「用户微信实收 ← 唯一不可降级验收锚点【G3】」。
- **口径铁律**：**简报存在 / G1 `report_generated=ok` / `provider accepted` 不等于 G3 交付闭环、微信实收或当日有效推荐证据**；`phase=premarket` 与「A股收盘复盘」标题只是语义落差（`premarket_vs_closing_title`），`stale_input=true` 与「当日有效来源」为空不等于生成失败、部署失败或违规；`workflow_run_id` / `catchup_plan` / `coverage_key_count` 只是只读线索，不验证 Run/SHA、不等于渠道回执。
- **只做只读对齐**：脚本 AST 提取 G1 阶段表（`Assign` 与 `AnnAssign` 均支持）、不 import/不修改 G1；零裁决（`adjudication=none`、`delivery_verdict=not_adjudicated`）、fail-open、双负向；输出 `g1` / `receipts` / `alignment`（四类 `phase_report_alignment`）/ `stage_evidence_gap`（前 7 阶段 + G3/G5 重启条件）。`policy` 固化 `no_g1_mutation` / `no_report_or_outbox_mutation` / `title_semantics_not_equal_delivery_verdict` / `stale_input_not_equal_failure` / `upstream_evidence_not_equal_g3_closure`。**不改 G1 脚本、reports/、outbox/、`core/notifications.py`、U27 通知链**，不新建中央门禁/第二套 schema。
- **接线**：契约 + 只读脚本 + `tests/test_receipt_delivery_chain_alignment.py`（20 tests）+ `tests/test_receipt_delivery_chain_alignment_contract.py`（静态/双负向）+ 本段 + 启动自检段 + preflight 必需文件（57 → 67/67）与两个必需标记元组（243/243 → 257/257）+ workflow 精确 paths（259 → 269）与两个专项步骤 + deployment 第二十一节 + 蓝图 §48.5 第五续节 + 权威索引 + PROGRESS 第一百零八段 + 自我学习档案 + 云仓资料权威回写。
- **边界与状态分层**：不编辑或合并其他窗口 PR；不追改云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest、成员表既有单元格值；不改 6 个任务 cron/status/prompt/触发器；不 `run_now`/dispatch/rerun/cancel；不构成买卖建议。代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然回执到达 / 报告已生成 / outbox queued / provider accepted / 微信实收 / G3 交付闭环 / 当日有效推荐证据 / G5 稳定性验收 / 生产验收**互不冒充**。


## MIGRATION_INTERFACE_CONTINUITY_001｜迁移前后全接口连续性强制规则

- **触发范围**：任何小艺Work/Agent/Runner/云主机/容器/账号/仓库/工作区/模型/工具运行环境迁移、重建、升级、切换或恢复。未发生迁移时不运行迁移CLI，不增加日常业务门禁。
- **迁移前必须完成12类接口基线；迁移后逐接口核验。** 必须先读取本规则档案 `docs/self_learning/2026-12-30-migration-interface-continuity.md` 与唯一接口合同 `ci/migration_interface_contract.json`；逐项核实仓库与分支、Workflow/CI、外部调度器、宿主与Runner、凭据元数据、API与连接器、状态与存储、调度与时区、通知送达、依赖与产物、身份与权限、可观测与恢复，共12类接口。记录源/目标环境、migration_id、脱敏观察值、证据引用、依赖影响、维护窗口与回滚点；关键接口未知/失败不得开始切换。
- **迁移后**：使用同一migration_id对比迁移前基线；每项差异必须有影响分析、修复/Owner批准变更/回滚决定及可回读证据。逐项复核数据连续性、授权scope、定时自然tick、通知生成/入队/worker/provider/设备收件、日志告警与恢复能力。未恢复的关键接口保持BLOCKED，不得用进程启动、仓库clone或CI绿色替代真实接口验收。
- **真实调用入口**：迁移前运行 `python ci/migration_interface_preflight.py --phase before --evidence <私有脱敏证据包>`；迁移后运行 `python ci/migration_interface_preflight.py --phase after --baseline <迁移前基线> --evidence <迁移后证据包>`。回归运行 `python -m unittest tests.test_migration_interface_preflight -v`。全模式启动门 `python ci/xiaoyi_full_mode_preflight.py --root .` 必须检查本规则及CLI/合同文件是否接入。
- **凭据安全**：PAT/Secret/AppSecret/密码/私钥只核对名称、存在性、scope、权限、到期/轮换元数据；不读取、不输出、不复制、不写入公开证据包，不要求用户粘贴到聊天。基线和证据包保存在受控私有工作区。
- **调度与通知安全**：不新增第二套调度器；不因迁移擅改生产cron、Runner权限、Secrets、通知收件人、双重opt-in、时间门禁、策略阈值或U08私有数据。恢复调度器必须从当前代码单一源读取规格，并取得手动dispatch与下一自然tick双回执；provider accepted不等于设备送达。
- **人工触发，不宣称平台自动Hook**：当前没有已验证的平台级迁移自动Hook；每次迁移由负责人在迁移工单/Runbook中人工触发before与after CLI。不得把规则文档、启动自检或CLI存在说成后台自动执行。
## XIAOYI_EVIDENCE_CHAIN_TROUBLESHOOTING_001｜小艺端到端故障排查与修复闭环
- **触发范围**：用户反馈报告未生成/未收到、定时任务异常、单元无回执、报告内容缺失、通知失败或交付链状态不一致时；跨单元、跨仓库和跨平台问题同样适用。
- **排查顺序**：从用户可见结果向内追踪第一个断点，依次核对：①用户实际看到/收到的内容与时间、预期交付物；②成功与失败实例的稳定 run_id/message_id/attempt_id 对照；③预期 schedule/dispatch/watchdog 触发与 workflow event；④Run 的实际 checkout SHA、Job steps 与原始日志；⑤分组/单元终态、receipt 与 runtime-data 原始事实；⑥报告生成及最终渲染文本；⑦outbox 是否入队；⑧worker 时间窗、授权门禁和通道尝试；⑨provider 响应/receipt；⑩用户设备实际收件确认。按任务适用范围逐层检查，不把无关层强行设为前置条件。
- **先证据后归因**：并排比较成功/失败案例，定位两者第一个可证实的分叉点；先读原始日志、实际 payload、回执和当前代码，再提出根因。区分数据生产、数据消费、展示渲染、调度、队列、worker、服务商与设备收件；历史故障只作线索，不能代替当前实例证据。
- **最小修复**：只修改已证实故障所在层，优先复用既有入口；保留默认行为、双重授权、隐私边界、fail-open 与单元独立性。时间窗豁免不得绕过授权门禁；内容渲染缺失不得误改上游选股/采集；数据日期兜底必须保留无日期时 UNKNOWN，并经 Owner 授权。
- **回归与回读**：使用真实 payload 形态增加正向和负向测试；核对目标分支/父分支/HEAD、Blob、diff；在最终精确 HEAD 运行专项测试、全量测试和 preflight，读取实际 Job steps/logs；合并后回读文件、commit、PR、回执及下一次适用自然运行证据。
- **状态分层**：代码已改、测试通过、已提交、已合并、生产运行、workflow触发、worker尝试、provider accepted、用户设备实收分别记录。provider accepted 不等于设备送达；CI 绿色不等于自然 schedule 恢复；文档/规则存在不等于平台自动 Hook。
- **当前案例锚点（历史事实）**：2026-12-30 U27 排查记录见 docs/self_learning/2026-12-30-xiaoyi-evidence-chain-troubleshooting.md；PR #455 修复正式报告时间窗独立门禁，补发时修复 workflow Secret 引用文本污染；PR #456 修复 U27 通用兜底渲染丢值；后续 Owner-authorized commit 增加记录级 data_date 兜底但无日期仍 UNKNOWN；PR #457 增加只读、零裁决、fail-open 交付链状态表。上述修复不证明 schedule 可靠性或用户设备实收已恢复。
- **禁止**：不得只凭 workflow conclusion 推断源码失败；steps/logs 缺失写 UNKNOWN；不得把报告生成等同入队、accepted 等同实收；不得因单点阻塞停掉无依赖工作；不得新建第二套调度器、消息总线或中央业务门禁。
- 精确状态标记：provider accepted 不等于用户设备实收；从用户可见结果向内追踪第一个断点。


## 段 108 证据驱动升级｜U30 投产准入核销（U30_PRODUCTION_ADMISSION_RECONCILIATION_001）

Owner 04:58「以上问题，你需要同时解决啊，不解决这个，U30还是无法实际投产啊」：段 105 的 3 个 gate 曾硬编码为 `not_observed` / `UNKNOWN` / `UNKNOWN`，段 106 只看 coverage 键，段 107 只补汇合视图，**判读链未闭环**。本段同时做两件事：① 在 `ci/u30_mainline_admission_audit.py` 内新增 `evidence_driven_phase_status`，把三项状态改为从 U30 蓝图文本标记判读（实测 `ci_synthetic_fixture_only` / `license_not_verified` / `not_started`），`static_status_eliminated=true`，段 105 守卫同步期望键集并新增 2 条禁止硬编码回归的静态守卫；② 新增 `ci/u30_production_admission_reconciliation.py`，把段 105/106/107/108 四张只读视图合成一张核销表，9 个 gate 各带 `evidence_source` / `evidence_tier` / `evidence_state` / `requires`。唯一契约 `docs/U30_PRODUCTION_ADMISSION_RECONCILIATION_CONTRACT.md`。

**证据驱动判读链已闭合，物理投产前置未到达**：`production_readiness.status=not_adjudicated`、`owner_authorization_required=true`，六项前置为 Owner 单独授权、P2 许可、P7 评审、U30 自然回执、G3 微信实收、G5 稳定性验收；不得以文档、契约、测试或只读视图代替生产验收（§47.6 G5 / §47.8）。`adjudication=none`、fail-open、双负向：既不把硬编码已消除/四视图已汇合报成 U30 已投产，也不因仍缺证据判代码未合入/部署失败/违规。不改 `registry.py`/`PLANNED`/`ci/run_group.py`/单元代码/三层白名单/调度/cron/Secret/Runner/通知/交易/U08/`runtime-data`，不注册 U30、不启动 P6/P7，不 `run_now`/dispatch/rerun/cancel。

- **规则标记**：U30 投产准入证据核销（段 108 证据驱动升级）


## TARGET_DAY_SAFE_RECEIPT_001｜跨日目标日期持久化

- 任何用于跨日调度/审计的非敏感业务日期（如 `target_day`），若存在于原始组回执，必须经严格 `YYYY-MM-DD` 校验后显式加入 `ci/snapshot.py::_sanitize_ci_receipt` 安全白名单。
- 缺失或非法日期写 `null`，不得猜测、回填系统日或从报告文件名反推；不得放宽其他回执字段白名单。
- 回归必须经过 `snapshot._stage` 验证最终 staged/runtime-data JSON，并覆盖有效、非法、缺失日期。
- 报告文件名、U27 coverage.day、outbox和组回执分别核验；任何一层都不得冒充另一层。
## SCHEDULE_GROUP_AWARE_WATCHDOG_001｜按目标Cron组识别自然调度活性

- GitHub `event=schedule` 只是自然调度来源证明，不代表它属于当前需要验收的业务槽位；必须解析workflow run-name中的原始Cron，并通过`ci.schedule_registry.SCHEDULE_MAP`识别组别。
- 北京时间15:05–16:10的盘后守卫，只能把`afterhours`或`watchdog`自然Cron作为新鲜活性；迟到的盘前/集合竞价/其他Cron不得掩盖盘后缺失。
- `workflow_dispatch`永远不算自然schedule；近期watchdog手动补跑使用独立30分钟冷却，活动运行状态`requested/pending/waiting/queued/in_progress`阻止重复派发。未知状态、无效时间或未来时间必须fail-closed。
- `scheduled-run.yml`的run-name必须显式记录Cron或`manual:<group>`，并用回归验证其可被API读回；workflow直接执行`python3 ci/schedule_guard.py`时必须通过隔离脚本入口导入测试。HTTP GET 200、dispatch 204及响应schema校验保持独立；204仅代表accepted。
- 不以本地CI代替真实自然运行；下一自然afterhours/watchdog需回读display_title、event、Cron组别和业务组终态回执。

## U14_INDEX_PROVIDER_RIGHTS_GATE_001｜五指数历史K线供应商许可与PIT隔离

- U14五指数历史日K线来源的endpoint覆盖、字段单位、发布时间语义和数据使用权必须逐项核验；AKShare是客户端封装，不是独立数据供应商，网页可见/免Key不等于允许自动采集、长期存储或再分发。
- 未取得覆盖具体endpoint、用途、频率、存储和展示范围的书面授权前，不得运行在线探针、启用重复采集、写生产facts/runtime-data或把候选来源接入U14生产collector。
- 离线规范化/比较器不得生成provider发布时间；只有真实provider timestamp才能填provider_reported_time。date-only数据只能用实际first_observed_at作为source availability上界，market close仅作下界；历史重建必须pit_eligible=false。
- 未知字段单位保持UNKNOWN；Sina未文档化的amount/turnover/volume单位不得推断，Tencent文档单位也不代表真实响应覆盖已验证。
- 跨源OHLC比较只比较实际共同日期的OHLC；零字段比较、空样本、缺失日期/字段一律incomplete，不得将空集判match。离线测试通过不代表供应商许可或真实样本一致。

## U30_BOARD_EVENT_SESSION_CONTINUITY_001｜板块观察差值必须验证交易日连续性

- U30板块事件时间线只消费`quality_status=ok`的已归档观察；degraded/unknown/missing质量不得驱动事件加速/减速。
- 两次观察只有在`core.calendar.is_trading_day`确认两端均为交易日，且闭区间交易日数量恰为2时，才可标记`daily_return_accelerating/decelerating/unchanged`。
- 跨过缺失交易日时保留两点原始差值，但状态必须为`observed_return_delta_nonconsecutive_sessions`，不得称为相邻交易日加速度。
- 日历UNKNOWN时状态为`observed_return_delta_calendar_unknown`；任一观察日非交易日时为`observed_date_not_trading_day`。
- 两条观察存在但涨跌幅缺失时为`observed_change_unavailable`；只有真实一条合格观察才为`observed_single_snapshot`。
- 本规则只约束U30研究时间线，不改变U01–U29策略评分、推荐、采集或调度；CI不证明生产连续数据。


- 在线探针不得由push/PR/pull_request_target/schedule/workflow_run/repository_dispatch/workflow_call自动触发；push/PR只运行离线单测；在线网络步骤必须独立为默认关闭的workflow_dispatch，并要求`confirm_provider_access=true`。该确认输入不能替代覆盖endpoint、用途、频率、存储和展示范围的书面数据权利核验。

## U31_FACT_LINEAGE_SCOPE_001 — fact_ref验证范围必须明确（2027-01-02）

- `ci/u31_fact_lineage.py` 仅验证公开 `fact_ref` 与本地已存储事实快照在读取时的SHA-256内容一致性。
- 输出必须保留 `verification_scope=local_stored_fact_snapshot_sha256_content_only` 和 `storage_immutability_state=not_verified`；供应商/采集器身份、原始来源真实性、存储层不可变性和供应商独立性均不得被推断为已验证。
- 禁止把该能力描述为raw-source lineage、供应商认证或不可变存储证明。所有单元业务分析/评分保持独立；U08 private数据不得进入U31。
