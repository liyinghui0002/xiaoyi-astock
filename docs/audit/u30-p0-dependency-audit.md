# U30 P0依赖与证据缺口审计

- task_id: U30-P0-CROSS-BOARD-RESEARCH-20261229
- module_id: U30_CROSS_BOARD_RESEARCH
- capability_id: CAP_U30_CROSS_BOARD_RESEARCH
- executor_ai_id: chatgpt-u30-implementation（临时执行标签，尚未写入项目AI身份注册表）
- model_id: GPT-6
- 审计日期：2026-12-29
- 业务仓：liyinghui0002/xiaoyi-astock
- 当前main基线：9bb4cd61e27d14754d953a397377770d55b5fe8e
- 范围：只读代码/文档/PR/runtime-data核验及独立分支实现；不代表U30生产实现或真实数据源验收。

## 一、权威入口、任务和并行分支核验

- 已回读私有工作站仓库GPT_START_HERE、全局规则、自我学习索引、恢复规则、非阻塞修复标准、任务进度板、蓝图进度契约、错误档案和成功案例。
- 私有active-task-index最近生成时间为2026-12-27，inventory_complete=false；它是过期/不完整快照，未发现可作为本次U30当前认领依据的任务条目。用户在当前对话明确指派ChatGPT独立承担U30；本PR以task_id/module_id/capability_id记录，不擅自建立中央调度或中央治理。
- 当前main注册U01–U29，U30未注册、未进入运行组、未配置调度。
- 旧PR #305（U30跨板块轮动蓝图）仍Draft/Open，实际head为0276e9864dd072f5b6a6df72bc77f36ec401e285；相对2026-12-29 20:24读取的main基线，旧分支明显陈旧；需以本轮实时compare重新核验。它只修改PROGRESS.md和docs/blueprint.md，没有U30业务代码。PR分支内PROGRESS曾记载的143e0f94不是当前远端branch ref，必须以实际ref为准。不能整支合并，也不能用旧蓝图覆盖当前main。
- 本实现选择性吸收PR #305仍有价值的职责设计（板块事件时序、完整成员交集、真实业务关系、跨板块响应、新老龙头竞争、独立协作和分阶段验收），并修正数据源假设；专用细化蓝图作为本实现契约，不整体合并PR #305。
- PR #38（fail-closed PIT backtest research）仍Draft/Open，head 52fb8cfe135a8949e25241e0c6f25e1f050b6aa5；相对当前main为270 ahead / 1351 behind，45个文件，改动core/replay.py、core/facts.py、core/unit.py等多个共享接口。它不是U30依赖，不复制其陈旧分支代码。U30严格PIT回放仍未验证；未来若主线形成稳定PIT接口，再按接口复用。
- 当前main的§45.5/sector-flow diagnostics已增加资金源失败诊断与观测能力；U30复用公共行情/板块事实，不重复建设资金采集或诊断器。

## 二、现有能力与U30真实缺口

| 范围 | 当前可复用能力 | U30缺口 |
|---|---|---|
| U11 | 读取U14 boards_concept/boards_industry，计算板块热度代理 | 不重复热度评分；缺板块事件跨日时序 |
| U14 | 写入market_all、boards_concept、boards_industry | 板块事实是汇总快照，不含完整成分股 |
| U13 | 个股资金日历史/窗口聚合，保留供应商、日期、单位、定义 | 每轮采集对象受限，不等于全市场个股资金覆盖 |
| U01/U02/U03/U04 | 当前领涨、补涨替补、历史老龙头复活、低位潜伏 | 缺少跨板块成员交集及同股多事件窗口响应 |
| U05/U06/U07/U18/U28 | 市场生态、妖股叙事/遗漏、盘中异动和低位预布局 | U30不重复这些扫描，只交换公开线索 |
| U10/U12/U29 | 公告、订单、政策、公司背景与风险 | 复用原始业务关系和风险证据，不建第二套公司档案 |
| core.facts/core.pool | 公共事实和单元公开摘要引用 | 可复用，不新建总线或共享业务数据库 |
| U08 | 私有持仓状态 | U30完全禁止读取或导出 |
| U19/U23-U27 | 独立复核、复盘、结果评估和展示 | U30只提交自己的证据和结论，不建立中央审批/投票 |

## 三、板块成员数据源核验与实现纠错

- U14的boards_industry/boards_concept来自Sina板块汇总接口，字段包含provider node、板块名、涨跌幅、成交额、成分数量和领涨股；成分数量不等于已取得完整成员。
- main的core/sector_fund_flow.py提供Eastmoney行业/概念板块资金榜单、资金历史和个股行业板块名查询，但没有与U14 provider node直接等价的完整成员列表接口。
- 初稿曾误把U14的Sina board_code当成Eastmoney BK代码；回读core/sources.py、U14调用链和board_members后发现不兼容。该初稿在PR分支内修正，没有进入main，也没有触发生产请求。
- 最终core/sector_membership.py复用core.sources.market_count(node)与market_page(node=...)，保留Sina node原始大小写，按股票代码排序分页；采集前后总数一致、页数覆盖完整、唯一代码与名称校验通过才标记count-reconciled complete；异常fail-closed。
- coverage_status=complete仅表示页数/总数/去重校验通过，不代表原子快照；snapshot_atomic=false。provider data_date未知时data_date=null，仅写snapshot_date=collected_at日期，避免把采集日期伪装成行情数据日。source_timestamp/source_available_at缺失，pit_eligible=false。
- 真实Sina成员接口稳定性、限流、返回字段、使用条款和连续多轮成员集合稳定性尚未实测；本轮可读取Sina板块目录并确认new_blhy（玻璃行业）显示19只成分，但通过当前只读浏览器尝试member count/data端点失败，容器网络DNS也不可用。故这只是目录级可达证据，不是成员接口探测成功；适配器仍只有隔离mock测试，不能标为真实数据源已验证。

## 四、历史覆盖与PIT边界

- runtime-data分支当前可见boards_industry与boards_concept日期为2026-12-28、2026-12-29。
- 两个交易日的板块汇总快照不足以支持稳定的3/5/10/20交易日事件窗口或统计性轮动结论。
- U30普通观察模式按market_all的as_of日期回读归档板块事实，并排除collected_at晚于as_of的回执；这只是系统历史观察序列，不等于严格PIT回测。
- replay模式只消费ReplayContext允许的as_of事实；来源可用时间缺失时应被拒绝，不绕过时间校验。当前U14板块事实缺可信source_available_at/source_timestamp，严格PIT回放不能证明当时可用。
- 当前Sina成员查询没有历史有效区间和可信source_available_at，且分页非原子；当前成员不能回填历史成员。
- U13资金事实仅作可选补充，必须逐条保留vendor、flow_definition、amount_unit、data_date、source_available_at；不同来源净额不得相加或表述为真实主力账户。

## 五、本实现变更与保护边界

- 新增core/sector_membership.py、units/u30_cross_board.py、专项测试、专用U30细化蓝图和本审计文件。
- U30类有稳定unit_id/module_id/capability_id，但尚未加入registry.py或PLANNED。
- 不修改registry.py、PLANNED、GROUPS、ci/schedule_registry.py、ci/run_group.py、scheduled-run.yml、snapshot.py、PROGRESS.md或docs/blueprint.md。
- 不修改现有单元评分、阈值、推荐、资金态度、共享池schema、真实通知、交易、runtime-data或U08私有数据。
- 默认enable_member_lookup=false；只有显式打开才进行有上限的成员请求；replay模式强制跳过实时成员请求。
- 不加入cron、生产运行组、workflow_dispatch或新的中央调度器。

## 六、分阶段验收清单

1. P0静态审查：已核对U01–U29、registry、core.facts/core.pool、U14数据结构、开放PR和runtime-data。
2. P1隔离mock测试：旧基线代码HEAD 2489f6865d4ae8c4cd21f0806be5f9c4baa1beda对应Run 52513421986，996 tests OK；该回执只证明旧基线。新鲜main基线9bb4cd61e27d14754d953a397377770d55b5fe8e上新增两项fail-closed守卫：纯函数拒绝重复symbol的成员快照；跨板块相对响应只接受与行情as_of同日的板块涨跌幅。新鲜main分支可执行代码/测试HEAD 757778e2222ec1bc82b0c70cbddcb0afcf9771ad对应Run 52521044174，1062 tests OK；分支新鲜度Run 52521044224 SUCCESS（base/head均已核验）。随后仅本审计文件作文档状态同步，未改变源代码或测试内容。
3. P2：持续留存成员快照并记录first_seen/last_seen/valid_from/valid_to；没有历史快照前不做历史成员回填。
4. P3：取得足够多交易日的板块事实后，再实现3/5/10/20交易日事件顺序和同股多窗口响应。
5. P4：复用U10/U11/U12/U29公开公司关系证据，避免把概念成员关系误写成主营/订单关系。
6. P5：与U01/U02/U03/U04/U28原版本做严格as_of对照，评估提前量、误报/漏报、关系准确率、最大不利波动和样本外表现。
7. P6：独立mode=test试运行，验证独立状态目录、来源质量、运行连续性和回执完整。
8. P7：Owner另行批准是否接入生产运行组；生产调度、阈值、通知和交易均不在本次授权内。

状态：PR #322 Draft/Open，可执行代码/测试HEAD 757778e2222ec1bc82b0c70cbddcb0afcf9771ad，base/main 9bb4cd61e27d14754d953a397377770d55b5fe8e；Actions Run 52521044174为1062 tests OK，Freshness Run 52521044224 SUCCESS；manifest 29 registered units / 0 errors / 1 existing warning（SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW: 7 * * * 1-5）。旧PR #317已关闭为superseded。U30代码与研究原型仍未注册、未调度、未生产运行；真实Sina成员接口、历史成员PIT和策略增量价值均未验证。


## 七、增量代码审查：多板块相对响应的完整性约束（2026-12-29）

- 复核 build_cross_board_responses 时发现：当同一股票属于多个板块、但仅部分板块汇总事实日期与market as_of一致时，旧逻辑会用已对齐的子集计算均值，可能让部分上下文被误读为完整的“所属板块均值”。
- 已在U30独立分支增量修正：只有该股票成员快照中的**所有所属板块**均有与market as_of同日且有效的涨跌幅，才计算相对均值差；任一板块日期错位或涨跌幅缺失，差值保持UNKNOWN，不借其他板块补算。
- 新增两项回归测试：test_relative_change_is_unknown_when_only_some_member_boards_are_same_day 与 test_relative_change_is_unknown_when_any_aligned_board_change_is_missing；并同步细化蓝图中的同日完整性契约。
- 原始PR #322分支历史快照HEAD：bf531bd497cc286fae7095325e964d3fde7b3fcd；该分支随后因PR #323合并导致主线推进而被替代，当前最新main与U30验收状态以PR #325的Validation节为准。
- 旧HEAD 9255ae736aee996ce1761eb4415f1d0607cc6c4b 的1062 tests与freshness SUCCESS只适用于旧HEAD。后续PR merge-ref Run 52522691238 / Job 162495852850 对当前PR head bf531bd497cc286fae7095325e964d3fde7b3fcd执行完整验证：checkout merge-ref f041dfd（PR head bf531bd + base 9bb4cd6），日志明确记录 XIAOYI_EXPECTED_PR_HEAD_SHA=bf531bd；全量 1064 tests OK，manifest 29 units / 0 errors / 1 warning。Freshness Run 52522691145 / Job 162495850411 SUCCESS：base/main 9bb4cd61e27d14754d953a397377770d55b5fe8e，head bf531bd497cc286fae7095325e964d3fde7b3fcd，head_ahead_base=19、head_behind_base=0、base_behind_main=0、reasons=[]。前一轮 bbbc6be 的Run 52522472252/52522487350仍保留为历史验证。
- PR #322保持Draft/Open/Unmerged。真实Sina成员count/data端点仍未验证；本增量不改变来源探测、请求上限、注册、调度或生产边界。


## 八、最新主线迁移与一次性Sina探针准备（2026-12-29）

- PR #323合并后main前进至7285f74；原PR #322分支相对main落后2个提交。检查main增量文件清单，确认与U30的8个文件没有路径重叠；未使用force update。
- 新分支 feat/u30-cross-board-p0-fresh-main-r2-20261229 从main 7285f74建立，8个U30文件逐一移植，回读Blob SHA与原分支一致；PR #325 Draft/Open，初始compare 8 ahead / 0 behind。原PR #322保留为历史审计分支，待PR #325最终验证后再标记superseded。
- 新增 ci/probe_sina_sector_membership.py：只允许固定Sina node new_blhy（玻璃行业），page_size=20、max_pages=2、最多4次逻辑请求/12次底层传输尝试；必须显式提供 --confirm-read-only-sina-probe 才会调用现有适配器。默认不请求网络；只向stdout输出脱敏JSON摘要，不输出成员代码/名称，不写文件或runtime-data。新增4项mock测试覆盖确认门、固定范围、脱敏错误和请求预算。
- 当前最新主线分支初次CI（HEAD 46a9c291458ef646e4a108602891a369fba33e0d）：Run 52523838544 / Job 162499750319 SUCCESS，merge-ref ef22db7（候选head 46a9c29 + base 7285f74），日志明确expected_pr_head_sha=46a9；全量1083 tests OK，manifest 29 units / 0 errors / 1 warning。Freshness Run 52523838539 / Job 162499749961 SUCCESS：base_behind_main=0、head_ahead_base=8、head_behind_base=0、reasons=[]。
- 上述CI回执适用于HEAD 46a9；本审计文件本次追加属于文档同步，随后必须对最终HEAD重新跑精确PR CI。该一次性Sina探针脚本尚未执行，不能把mock测试或目录级19只成员信息表述为真实成员接口已验证。
- PR #324资金态度板块供应商矩阵随后独立合并进main（merge commit 9226eee）；其职责和文件仍与U30分离，没有把供应商矩阵代码并入U30。U30仍未注册、未调度、未生产运行。


## 九、PR生命周期回读（2026-12-29）

- PR #324已独立合并到main，当前基线为9226eee；它的资金态度供应商矩阵仍是独立能力，不与U30共享实现。
- PR #322与PR #325因主线先后推进而关闭为superseded，均未合并；两个原分支保留为审计痕迹，不删除。
- 当前U30候选只保留PR #326（Draft/Open/Unmerged），基于合并#324后的main；其最终精确HEAD与CI证据以PR #326 Validation节为准。

## 十、真实Sina成员接口探测回执（2026-12-29）

- 通过PR分支专用、只读、单次push触发的临时GitHub Actions runner执行，随后已从PR分支删除临时workflow文件；运行记录仍保留。没有修改main工作流、cron、生产注册或runtime-data。
- 成功运行：Actions Run 52525614553，Job 162505847548，SUCCESS；执行HEAD a9be4e0bb69538125e458e791a3428acb5d3bc38。
- 真实请求结果：固定node new_blhy；供应商报告总数19；成功抓取19；1页；coverage_status=complete；consistency_status=count_reconciled_non_atomic（适配器前后数量核对一致）；status=complete。
- 源数据日期仍为null；采集时间 2026-12-29T20:58:41.164060+08:00；采集日期 2026-12-29。snapshot_atomic=false、pit_eligible=false、source_time_quality=unknown。这是当前成员快照，不是历史有效成员关系，不具备PIT回放资格。
- 请求边界：page_size=20、max_pages=2、最多4次逻辑请求/12次底层传输尝试；本次只需1页。只输出脱敏摘要，不输出成员代码/名称，不写文件、不写runtime-data。
- 恢复记录：首次workflow版本因YAML条件标量未正确整体引用，GitHub未生成可用job；修正引用后，首次实际job因Python从ci目录启动未设置PYTHONPATH，在导入core前退出，未发出新浪请求。补充 PYTHONPATH=. 后第三次运行成功。前两次失败均未执行成员接口请求。
- 运行后已删除临时workflow文件 .github/workflows/u30-sina-membership-probe-once.yml；PR中不保留一次性执行入口，Actions历史保留为审计证据。
- 真实成员接口当前探测已通过，但只验证一个板块、一个时点、当前成员覆盖；尚未验证接口长期稳定性、其他行业/概念板块覆盖、历史成员PIT、服务条款/长期生产可用性，也未建立持久化快照。
- 下一阶段只可先做来源稳定性与多板块覆盖评估、快照模型设计；在明确数据许可、历史时间语义和独立测试后，再考虑P2历史成员快照。U30仍未注册、未调度、未生产运行。

## 十一、最新主线迁移记录（2026-12-29）

- PR #327（U19资金态度 taxonomy 显式映射与成对依赖门禁）已独立合并，main 从 9226eee 推进至 72c608c。其改动涉及 U19、sector_flow_taxonomy、资金态度蓝图/进度/工作流测试路径；与U30八个文件无路径重叠。PR #328 多AI共享池 B 类 provenance schema 仍为独立 Draft，未混入U30。
- 原PR #326基于9226eee，之后main推进2个提交而落后；其1108测试和freshness证据仍是当时有效，不替代最新main验收。为避免把过期基线作为当前验收，新建r4分支从main 72c608c起步，选择性移植U30八个文件，不合并资金态度代码、不改共享PROGRESS/blueprint/deployment/registry/workflow。
- 新浪真实接口探测证据仍为Run 52525614553 / Job 162505847548：new_blhy总数19、抓取19、1页、数量前后核对一致；data_date=null、snapshot_atomic=false、pit_eligible=false。临时workflow已删除。
- r4仍是研究PR，不注册、不调度、不生产运行；PR #326待r4验证后关闭为superseded，保留分支审计痕迹。

## 十二、行业与概念目录扩展探测（2026-12-29）

- 为验证不止一个板块节点，使用两个独立临时、只读、限量 runner 任务扩展测试；任务完成后均删除临时workflow，保留Actions运行记录，不保留任何自动运行入口。
- 行业目录探测：Run 52526552192 / Job 162508994526，SUCCESS。行业目录49个板块可读；选择第二个小型行业节点 new_mtc，目录报告6只，成员接口抓取6只、1页、coverage complete、count_reconciled_non_atomic。
- 概念目录探测：Run 52526669080 / Job 162509381457，SUCCESS。概念目录172个板块可读；选择小型概念节点 gn_sqrl，目录报告7只，成员接口抓取7只、1页、coverage complete、count_reconciled_non_atomic。
- 三个真实板块节点合计：new_blhy（行业19/19）、new_mtc（行业6/6）、gn_sqrl（概念7/7），均完成供应商前后数量核对。所有探测都只输出汇总，不输出成员代码/名称，不写文件或runtime-data。
- 三个快照共同限制：data_date=null、snapshot_atomic=false、pit_eligible=false、source_time_quality=unknown；均是2026-12-29当前成员观测，不能当作历史有效成员区间或PIT回放数据。
- 行业目录49个、概念目录172个均可读，且至少一个行业节点和一个概念节点的成员分页接口已真实成功。未验证所有节点、超大板块分页（>20）、跨页一致性、长期频控稳定性和历史PIT。
- 两个临时workflow .github/workflows/u30-sina-secondary-board-probe-once.yml 与 .github/workflows/u30-sina-concept-probe-once.yml 均在执行后删除；无生产workflow/cron变更。

## 十三、最新主线迁移：多AI B类字段已独立合并（2026-12-29）

- PR #328（MULTI_AI_B_FIELDS_SCHEMA_001）已独立合并，main推进至 a711be3093895b37a6b1fef4377fea86ff1f4fa1。改动覆盖 core/multi_ai_pool.py、ci/multi_ai_pool_export.py、ci/snapshot.py、共享池映射表/蓝图/进度/测试路径；不与U30八个实现/测试/蓝图/审计文件重叠。
- PR #328的B类溯源字段schema属于多AI共享池独立能力，不将其代码、模型身份结论或推荐结果混入U30。U30只依赖公共板块/成员事实，不读取多AI共享池。
- r4分支基于72c608c，因PR #328合并已落后main 3个提交；r4上的1134测试和此前探测记录仍保留为历史证据，但不替代最新main验收。新建r5分支从最新main 13757c9起步（a711be之后仅追加PR #328合并回执到PROGRESS.md，与U30无文件重叠），只移植U30八个文件，保留与多AI共享池的路径和职责隔离。
- 真实接口证据扩展为三个节点：new_blhy行业19/19（Run 52525614553）、new_mtc行业6/6（Run 52526552192）、gn_sqrl概念7/7（Run 52526669080）；三个节点均1页、数量核对一致、complete。均data_date=null、非原子、非PIT。

## 十四、跨页成员分页真实验证（2026-12-29）

- 通过PR分支临时只读workflow执行，后已删除临时workflow文件。Run 52527427660 / Job 162511944028，SUCCESS。
- 行业目录49个、概念目录172个均可读；选择概念节点 gn_hssl，目录报告21只。
- 成员接口使用 page_size=20、max_pages=2，实际抓取21只、2页；reported_total=21、fetched_count=21、coverage_status=complete、consistency_status=count_reconciled_non_atomic。
- 这是首次真实验证跨页分页路径成功，不只是单页返回。仍然 data_date=null、snapshot_atomic=false、pit_eligible=false、source_time_quality=unknown。
- 该次探测最多4次逻辑请求/18次底层传输尝试，只输出汇总、不输出成员详情、不写runtime-data。临时workflow .github/workflows/u30-sina-pagination-probe-once.yml 已删除。
- 至此已验证4个当前成员节点：new_blhy行业19/19（1页）、new_mtc行业6/6（1页）、gn_sqrl概念7/7（1页）、gn_hssl概念21/21（2页）。这仍不是全部板块覆盖，也不提供历史有效区间/PIT。

## 十五、大板块超限保护真实验证（2026-12-29）

- 通过临时只读runner执行超限保护验证，后删除临时workflow。Run 52527819787 / Job 162513277643，SUCCESS。
- 行业目录49个、概念目录172个可读；选择概念节点 gn_hnzm，目录报告41只。
- 在 page_size=20、max_pages=2 条件下，适配器只发出1次成员总数查询，返回 error_code=sina_sector_members_page_limit_insufficient；成员分页调用数=0。即在发现所需页数超过上限时立即拒绝，不返回部分成员、不伪装coverage complete。
- 本次未请求任何成员分页，未输出成员详情，未写文件或runtime-data；临时workflow .github/workflows/u30-sina-large-board-guard-once.yml 已删除。
- 至此真实源验证覆盖：单页完整（3个小板块）、两页完整（21只 gn_hssl）、超出两页安全拒绝（41只 gn_hnzm）。更大板块如需完整抓取，须另行审查更高页数上限、请求频率与供应商许可，不能直接放宽当前上限。


## 十六、数据源许可与P2暂停边界（2026-12-30）

- 新浪财经公开《用户协议》数据使用规范第6.1、6.2节（https://finance.sina.com.cn/roll/2021-05-12/doc-ikmxzfmm2033220.shtml；https://finance.sina.cn/2021-05-12/detail-ikmxzfmm2033220.d.html）对未经书面许可的内容读取/采用、商业用途、站外整理展示及其他非法获取行为设有限制；许可后仍需遵守许可范围、展示与转发限制。记录该条款风险不等于作出法律意见，也不据此判断个人自用的最终法律结论。
- 新浪智研平台帮助页（https://zyhub.finance.sina.cn/help）介绍通过API Key接入REST/JSON数据服务；新浪财经官方MCP Server说明（https://github.com/sinafinance/mcpserver）明确其MCP/API不支持商用。正式API产品的接入与授权条件不能由网页端点可访问性替代。
- 2026-12-29的四节点探测（new_blhy 19/19、new_mtc 6/6、gn_sqrl 7/7、gn_hssl 21/21两页）及gn_hnzm 41只超限拒绝，仅证明当时端点响应和适配器边界行为；不证明长期稳定、许可、历史成员、PIT或再分发权。
- 决策：P2长期快照/定时抓取暂停，不增加调度、不扩大请求预算、不写runtime-data或生产状态。保留只读探测日志和非原子、非PIT限制。
- 可继续纯schema设计，但必须分离 collected_at、provider_data_date、snapshot_date、source_timestamp、source_available_at、first_seen_at、last_seen_at、valid_from、valid_to；任何缺失保持UNKNOWN，不从采集时间推断成员有效时间，不将当前成员回填历史。
- 恢复P2前需明确具体数据产品、授权主体、个人/非商业使用范围、保存期限、展示/导出/再分发限制、调用频率和服务条款；若无法确认，采用明确授权的其他数据源或不进行自动采集。


## 十七、最新main并行整合与U13/U14复用接口复核（2026-12-30）

- **当前整合基线**：main 1e06006c72f884278a961c7e97ca862334605bc3；r7初始HEAD c29915498bf4d84f42cabb28e2c2a5fe82f3edff，从该main直接创建。PR #334仅新增本审计文件、U30蓝图/实现/测试及Sina探针共8个U30文件；与main上的资金态度证据、共享蓝图、PROGRESS、部署文档和治理规则没有路径重叠。r6基于旧main 07b4ae4，主线已推进4个提交；没有把r6整体合入或强推覆盖其他AI工作。
- **r7精确验证**：PR #334 Run 52617082333 / Job 162821774394 SUCCESS，merge-ref checkout 282475c包含r7 head与main base，XIAOYI_EXPECTED_PR_HEAD_SHA精确匹配r7；全仓 1199 tests / OK，manifest 29 units / 0 errors / 1 warning，artifact 18184966865。Freshness Run 52617082415 / Job 162821774459 SUCCESS：PR #334 base/head与事件SHA匹配，head ahead=1 / behind=0，status=pass。此为PR沙箱验收，不是main合并或生产运行。
- **U13资金窗口复用**：main units/u13_fund_flow.py 已调用 units/u13_fund_flow_windows.py::aggregate_fund_flow_windows，按完整交易日历计算3/5/10/20日窗口并严格检查来源/采集时间、供应商定义、金额单位和缺日。U30不得复制该聚合逻辑、不得读取U13私有SQLite。
- **发现共享池公开字段缺口**：main core/pool.py::_dynamic_public_key() 在 parent_key == flow_windows 时只允许 1m/5m/15m/30m/60m/1d/5d/intraday/daily，未允许数字键3/5/10/20；U13发布的3/5/10/20窗口因此无法经共享池合法公开复用。已在Issue #61新增接口协作评论（comment 8200514070），交由U13/共享池责任人评估白名单和回归测试。U30当前PR不修改core/pool.py或U13文件，避免与并行AI共享文件责任冲突。
- **U14价格历史复用**：main units/u14_market_feed.py::_collect_history维护market_kline_daily索引和逐票market_kline_daily_<symbol>公共facts，单票最多120根；默认每轮优先5只并轮转10只，覆盖是有界/不完整的。数据标注public_history_reconstruction，不能证明历史时点系统已知。U30只读消费已存在的公共facts，未扩大U14请求预算或重复采集。
- **U14板块事实边界**：行业/概念板块按日写公共facts，可供U30读取；source_timestamp缺失，不能单凭归档快照宣称严格PIT。
- **P2/P3状态**：P2历史成员快照仍因新浪成员源缺可信发布时间、分页非原子、历史有效区间缺失及数据使用许可范围未核实而暂停；不定时抓取、不长期归档、不站外展示。P3当前仅有同日成员交集和描述性差值原型；完整3/5/10/20跨板块响应矩阵需等待成员关系来源/许可与有效时间契约，以及U13资金窗口经公共池可见。缺少的成员/行情/资金窗口保持UNKNOWN，不做排名或交易信号。
- **旧分支链**：r5 PR #331 → r6 PR #332 → 当前r7 PR #334。#331/#332均closed/unmerged，PR历史保留；r5 ref仍为1cdf65e4...，r6 ref仍为7481b5d...，两者unprotected且当前开放PR head/base清单无依赖。状态均为SUPERSEDED_PENDING_CLEANUP，不是已删除/QUARANTINED。当前连接器无受支持删除branch/ref操作，待最小权限删除入口可用后再按expected SHA、保护、PR/workflow依赖复核执行。
- **持续纪律**：后续任何main推进都视为正常并行差异；U30继续从最新main做精确增量整合，不回滚其他单元、不把旧HEAD测试套用到新HEAD、不把PR测试写成生产验收。


## 十八、r8追平并行主线与板块事件状态语义修正（2026-12-30）

- **主线追平原因**：r7基于main 1e06006c72f884278a961c7e97ca862334605bc3。随后PR #335（FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001）已合并；main继续出现进度回执提交。r7对最新main 77e090139a20202888844e87bc27db8c459385d1为ahead 3 / behind 4、diverged。r8从精确main 77e090139a20202888844e87bc27db8c459385d1创建，不回滚PR #335或其他AI改动。
- **并行PR复核**：PR #335已closed/merged，8个变更文件属于资金态度证据、共享蓝图/部署/进度和测试；与U30 8个文件路径不重叠。PR #305仍Draft/Open，包含共享docs/blueprint.md与PROGRESS.md两处文档改动，是U30业务蓝图候选；r8不整体合并、不覆盖这两个共享文件。U30技术细化蓝图继续保留在独立文件，等待PR #305及Owner按共享文档责任合并。
- **P1语义审查发现**：原build_board_event_timeline将最近两次已观察日涨跌幅的差值命名为strengthening/weakening。该值实际是“日涨跌幅加速度”（单位百分点），不是板块累计收益、持续趋势或资金强弱。例如前日+5%、当日+1%时，差值为-4个百分点，但板块当日仍上涨1%；称作weakening容易误导。修正为daily_return_accelerating、daily_return_decelerating、daily_return_unchanged，并保留observed_single_snapshot；新增daily_return_delta_pp、delta_basis、previous_observed_date、observation_interval_calendar_days及明确state_semantics。原change_delta_pct与first_positive_date保留为兼容字段。
- **观察间隔**：只对最近两次可用观测比较，明确列出自然日间隔，不假设是连续交易日；缺失观察日不补造。
- **回归测试**：新增“正涨幅减速但仍为正”与“观测间隔跨5自然日”两项测试；更新原加速度测试，确认不把日收益变化命名成板块强弱。
- **边界**：未改U13/U14共享实现、资金计算、数据采集、P2成员历史持久化、生产调度、registry、评分/阈值、交易/通知/U08；不把描述性时间线升级为PIT或交易信号。


## 十九、PR #336/r8当前交接与最终验证回执（2026-12-30）

- **活动线**：PR #336 / r8，分支feat/u30-cross-board-p0-fresh-main-r8-20261230，精确HEAD d013b6cdda2758b11c165d7350396df89df1f914，base main 77e090139a20202888844e87bc27db8c459385d1。当前比较ahead=2 / behind=0。
- **最终精确HEAD测试**：Run 52620343222 / Job 162832971916 SUCCESS；实际merge-ref checkout a9897c0（r8 head + main base），XIAOYI_EXPECTED_PR_HEAD_SHA精确匹配；全仓1227 tests / OK；manifest 29 units / 0 errors / 1 warning；artifact 18184959055。
- **最终Freshness**：Run 52620343283 / Job 162832972374 SUCCESS；PR #336 base/head事件SHA一致，head ahead=2 / behind=0，event_base_sha_stale=false。
- **后续P3消费守卫**：U30只选取不晚于market_all.data_date的最新资金事实，并输出same_market_date、alignment_status、age_calendar_days、source_time_quality和pit_eligible；旧日期资金事实标为stale_prior_market_date，不冒充当日资金态度；同日source_available_at缺失时保持unknown/PIT=false。U13窗口聚合仍完全复用，不复制。
- **PR交接链**：#331/r5 → #332/r6 → #334/r7 → #336/r8。#331/#332/#334均closed/unmerged，PR历史保留；#336 Draft/Open/Unmerged，是唯一活动U30代码PR。r5/r6/r7三个源分支仍存在、unprotected、开放PR依赖清单未见引用；状态SUPERSEDED_PENDING_CLEANUP，并非已删除或QUARANTINED。当前连接器无受支持删除branch/ref操作，故保留分支并在各PR评论标记承接链；待有最小权限删除入口时再按expected SHA复核。
- **其他并行工作**：PR #335已合并main；PR #305仍是单独Draft/Open共享业务蓝图候选，包含docs/blueprint.md与PROGRESS.md，不整支合并、不由U30分支覆盖。PR #38/#34仍是陈旧开放研究分支并触及core/pool或U13文件，本轮未改动共享资金/池接口。Issue #61中已向U13/共享池责任人报告数字窗口白名单缺口，目前尚未见后续回执。
- **进度快照偏差**：本轮实时main为77e090139a20202888844e87bc27db8c459385d1；main的PROGRESS顶部快照仍引用source_main_sha=41e18f770c15eb1e0e5b29fa7fb7fd694b051001，明显落后。PROGRESS为共享文件且PR #305也在修改，本轮不直接覆盖；后续由其唯一责任人刷新。
- **状态边界**：PR沙箱/CI通过；未合并main、未注册U30、未调度、未生产运行、未做真实市场验证。P2仍暂停，P3完整3/5/10/20响应矩阵仍等待成员有效时间/许可与U13公共窗口可见性。


## 二十、P3当前成员K线响应诊断增量（2026-12-30）

- 在U30独立分支新增纯函数 build_current_member_kline_response_matrix，复用U14逐股 market_kline_daily_<symbol> 的数据结构，不改U14采集、轮转、请求预算或事实写入。
- 输入为调用方显式提供的当前成员交集、逐股K线事实、基准K线事实及as_of；输出3/5/10/20个基准已观察交易日间隔的个股收益、基准收益和超额收益百分点。
- 窗口使用N+1个收盘价；要求个股覆盖基准窗口全部相同观察日期。缺日、重复日期、无效/非正收盘价、来源可用时间缺失/未来、未标注公开历史重建或时间精度不符合契约时，窗口保持UNKNOWN/不足，不补造数据。
- U14 source_available_at 是按交易日15:00生成的保守日终代理，availability_precision=trade_date_only_conservative_eod；不是经验证的供应商真实发布时间。函数将 source_time_quality 标为 conservative_eod_proxy_not_verified_publication_time。
- 输出强制 membership_basis=current_snapshot_only、historical_membership_verified=false、pit_eligible=false。当前成员不能反推其在3/5/10/20日窗口起点或期间也属于该板块；因此这是当前成员回顾性价格诊断，不是历史板块成员响应回测。
- 窗口交易日计数仅基于基准事实实际观察到的日期，未独立验证交易日历完整性；超额收益不等于资金承接、板块因果关系、龙头确认或交易信号。
- 本函数尚未接入U30自动分析/事实读取，也没有新增U14抓取、成员源调用、持久化、调度、注册或生产状态写入。没有显式提供的当前成员快照时，不产生个股窗口结论。
- 初始r9精确HEAD的PR CI已通过：Run 52623877110 / Job 162844960703，1270 tests / OK；manifest 29 units / 0 errors / 1 warning。五项新增窗口测试均在日志中逐项显示ok。Freshness Run 52623877053 / Job 162844960630 SUCCESS，base a26eba9d631fdfe1c451681051b0820428ba9d89，head a5dc521d10580663da965d0df3566f751ab1c42b，ahead=8 / behind=0，reasons=[]。该回执适用于当时HEAD；随后补充负向测试后需对最终HEAD复测。


## 二十一、PR #337主线推进后的U30选择性迁移与r8退役（2026-12-30）

- PR #337（MULTI_AI_DAILY_FEEDBACK_001）已于2026-12-29T22:02:34Z合并，merge commit 28833719fa44467ec343c91d1d44ea41bfed4ade；main推进至 a26eba9d631fdfe1c451681051b0820428ba9d89。变更涉及AGENTS、preflight、共享蓝图/进度/部署和多AI每日反馈，不与U30八个文件路径重叠。
- r8 PR #336在新main上出现Freshness失败：Run 52623548125 / Job 162843870908，event base 77e090139a20202888844e87bc27db8c459385d1已过期，实际main为a26eba9d631fdfe1c451681051b0820428ba9d89，r8 head behind=3。其同一merge-context测试Run 52623548052 / Job 162843870696 SUCCESS，1270 tests / OK，checkout merge ref 371a9a4（r8 head b663b56 + latest main a26eba9）；测试通过不能替代Freshness。
- 新建r9分支 feat/u30-cross-board-p0-fresh-main-r9-20261230，直接从main a26eba9起步；选择性承接r8的8个U30文件。8个文件逐一回读，Blob SHA全部与r8源文件完全一致；main新增的PR #337文件未覆盖或混入U30。
- PR #338 Draft/Open，base main a26eba9；初始HEAD a5dc521d10580663da965d0df3566f751ab1c42b。该HEAD全仓1270 tests通过，manifest 29 units / 0 errors / 1 warning；Freshness通过，ahead=8 / behind=0，reasons=[]。最终HEAD需以追加回归测试后的新CI回执为准。
- PR #336已于2026-12-29T22:06Z关闭为closed/unmerged，PR历史保留；已在#336和#338评论写明承接链及验证。r8分支仍存在且未受保护，状态SUPERSEDED_PENDING_CLEANUP；当前连接器没有受支持的分支删除操作，因此未删除、未隔离，待可用的最小权限删除入口后按精确expected SHA复核。
- PR #338只包含U30八个文件；未改共享AGENTS/PROGRESS/blueprint/deployment、U13/U14、core/pool、registry、workflow、cron、runtime-data或U08。


## 二十二、P3成员日期与K线来源时间双重对齐守卫（2026-12-30）

- 复核r9原型发现两处可导致“数据看似齐全但时间错配”的边界：成员快照日期没有强制等于研究as_of；K线source_available_at只比较日期，未验证U14保守日终代理的完整字符串。
- U14 main units/u14_market_feed.py 对每根重建日K明确写入 source_available_at=f"{day}T15:00:00+08:00" 与 availability_precision=trade_date_only_conservative_eod。U30现在要求source_available_at逐字等于该交易日的15:00 +08:00代理值；晚于as_of仍先标记future，其他不匹配值标记 source_available_at_not_matching_conservative_eod_proxy。这只是验证U14字段契约，不证明供应商真实发布时间。
- 当前成员响应窗口要求 membership_snapshot_date == as_of。缺失/无效、早于as_of、晚于as_of分别标记 membership_snapshot_date_missing_or_invalid、stale_membership_snapshot_date、future_membership_snapshot_date，所有窗口保持UNKNOWN且不计算超额收益。
- 新增 membership_alignment_status；当股票或基准K线来源守卫失败时，source_time_quality=unknown_or_unverified，只有两组K线事实均通过代理契约时才标记 conservative_eod_proxy_not_verified_publication_time。
- 新增两项回归测试方法：非规范日终时间戳拒绝；成员日期缺失/过期/未来三种错配全部拒绝。P3 K线诊断回归测试总数由7项增至9项。
- 该修正只影响未接线的纯函数，不读取/写入U14/U13私有状态，不增加采集请求，不修改U14/U13/core/pool、registry、workflow、cron、runtime-data或生产参数。
- 本次变更已写入U30技术蓝图、本审计和自我学习案例；调用点为U30纯函数及其单元测试。每次新增提交均须重新执行精确HEAD全仓CI/Freshness，当前有效Run/Job/HEAD以PR #338最新validation receipt为准，不沿用任何旧HEAD回执。此前1272项测试回执不适用于本次新HEAD。


## 二十三、PR #339主线推进后的U30 r10新鲜基线迁移（2026-12-30）

- 本轮启动审计发现PR #339（MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001）已合入main，merge commit 771c0b8a0565a407e3adf8be51097448ae7839e1，父提交为dc1980baba7bca4868945f2e473d1796207236a1与69842b6a953f7e7f3c79f0789aeaea6a838ff8f8。
- PR #338/r9的原base为dc1980b，晚于其最后一次CI后main又前进2个提交。由于Pull request base SHA是创建时的事件基线，继续沿用#338会产生stale-base Freshness风险；不以旧HEAD测试代替新main验证。
- 新建分支 feat/u30-cross-board-p0-fresh-main-r10-20261230，直接从main 771c0b8起步；选择性承接r9的9个U30文件。逐文件对照Git tree Blob SHA，9/9完全一致。随后main产生报告提交ca44740（仅PROGRESS.md、reports/daily_brief_2026-12-30.md与reports/notifications/outbox/.worker.lock），已以正常双父merge commit 248111a85fd7147428bb13ea729223e6bbd8d653同步到r10，未强推、未改main。
- 新main中PR #339改动10个路径（AGENTS、PROGRESS、蓝图、部署、preflight、workflow和席位身份实现/测试等）；与U30的9个文件路径无交集。r10保留main所有PR #339成果，不覆盖共享文件。main中的第七十段身份登记与本段U30无冲突。
- r10相对基线main ahead=9 / behind=0，PR diff仅含9个U30文件；没有改AGENTS、PROGRESS、docs/blueprint.md、docs/deployment.md、core/pool.py、U13/U14、registry、workflow、cron、runtime-data、U08或生产参数。
- 已创建PR #340（Draft/Open/Unmerged），基线ca44740，分支ahead=12 / behind=0，PR diff 9个U30文件。首个精确HEAD 89b95b371dcc27843935660b6e8b19eae17f4358的Run 52627730025 / Job 162858043196通过1328 tests / OK，manifest 29 units / 0 errors / 1 warning；Freshness Run 52627730044 / Job 162858043470通过，base ca44740、ahead=12 / behind=0、reasons=[]。本审计/学习文档随后补录会改变HEAD，最终提交仍须重新验证；最终Run/Job以PR #340最新Conversation回执为准。PR #338在#340最终HEAD验证后关闭为unmerged superseded，保留历史。r9分支保留为superseded pending cleanup；没有可用的受支持branch delete动作，不伪称已删除。


## 二十四、PR #341合并后的最新main迁移与U30范围复核（2026-12-30）

- PR #341（U27定时报告窗口与14:35尾盘观察恢复）已合并，merge commit `110605e480649162656f6e3eb65c959e8622b5f4`，北京时间约2026-12-30 06:45:58。与r10原基线 `ca44740c3fb8758ada0ec3061e4a0f2a24be9230` 比较，main仅前进1个提交、改动19个路径；包括U27报告窗口、14:35独立close cron、调度映射及治理规则。
- 逐项比较19个main新增/修改路径与U30九个专属路径：**无路径交集**。U27修复完整保留在r11基线，不复制、不覆盖，也不把U27变更混入U30。
- r10 PR #340精确HEAD `9e409ef4901890d94d0c43a1f0875bbded208dea` 相对最新main为13 ahead / 1 behind。为满足“最新main整合、只迁移U30变更”，新建r11分支直接从main `110605e480649162656f6e3eb65c959e8622b5f4`起步，仅选择性承接r10的九个U30文件；不修改AGENTS、PROGRESS、共享蓝图、部署、U13/U14、core/pool、registry、workflow、cron、runtime-data、U08或生产参数。
- U30 P3资金—价格对齐曾受U13发布摘要数字horizon和嵌套字段白名单限制；PR #400已合入main，3/5/10/20及逐日时间元数据现经`core/pool.py`精确白名单公开。当前后续缺口转为U30只读消费端对逐窗knowledge_mode/source_available_at/collected_at的再验证，PR #405已合入main补齐；U30仍不重写窗口算法、不读取U13私有SQLite。
- P2成员历史快照继续暂停：新浪成员源仍缺可信provider data_date/source_available_at与历史有效区间，分页非原子，许可范围未核实；不增加定时抓取、持久化、站外展示或再分发。P3 K线响应纯函数仍为显式输入诊断，未接入自动分析；U14 K线属于public_history_reconstruction，不能宣称严格PIT。
- 本节是分支迁移与依赖现状回执，不代表r11已通过测试、PR已创建/合并、U30已注册/调度或生产运行。r11必须对最终精确HEAD重新执行全量测试、preflight/manifest与branch freshness；旧r10 Run不能替代。


## 二十五、PR #342/#343并行合并后的最新main迁移（2026-12-30）

- r11建立后，段71 PR #342（FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001）与段72 PR #343（MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001）先后合并；#343合并提交为`e02b29b24820ae9242206e2f90a19c41f4ecb0ff`，随后主线回执提交`9edc260b8e30b65387f0f117a7624862b9b536da`同步两条并行线的进度记录。当前最新main以`9edc260b8e30b65387f0f117a7624862b9b536da`为准。
- 比较`110605e480649162656f6e3eb65c959e8622b5f4...``9edc260b8e30b65387f0f117a7624862b9b536da`：主线前进10个提交、改动13个路径；涉及资金态度证据增量、每日反馈席位桥接、AGENTS/PROGRESS/蓝图/部署/preflight/测试路径与学习记录。与U30九个专属路径无交集。
- r11 PR #344在创建时已捕获新base `9edc260`，但其分支实际仍从`110605e`起步，故相对最新main落后10个提交；不沿用r11的测试结果。
- 新建r12分支直接从最新main `9edc260b8e30b65387f0f117a7624862b9b536da`起步，仅选择性迁移r11的九个U30路径。保留PR #342/#343所有主线成果，不整支合并旧分支，不改任何共享文件、U13/U14、core/pool、registry、workflow、cron、runtime-data、U08或生产参数。
- U30 P3阶段变化：PR #400已使U13数字窗口和逐日时间字段可公开消费；PR #405（Draft）进一步在U30读端验证时区、source_available_at<=as_of、collected_at>=source_available_at，以及system/public两种knowledge_mode。P2成员许可/历史有效时间与U14来源覆盖仍暂停，因此完整资金—价格矩阵和严格PIT资格仍未成立。
- 本节为分支迁移记录。r12必须对最终精确HEAD重新执行全量测试、治理preflight/manifest与Freshness；r10/r11的CI结果均不适用于r12。


## 二十六、r10/r11旧PR关闭与分支保留回执（2026-12-30）

- U30最新候选为PR #345/r12，分支`feat/u30-cross-board-p0-fresh-main-r12-20261230`，基于main `9edc260b8e30b65387f0f117a7624862b9b536da`；九个U30路径、9 ahead / 0 behind。PR #345全量单测与Freshness回执见PR正文。
- 旧PR #340/r10（原HEAD `9e409ef4901890d94d0c43a1f0875bbded208dea`）和PR #344/r11（原HEAD `3437e8da1b0bfcf7def3c8a91078dd823e9001fd`）的全部九个U30路径已由r12承接；八个代码/测试/蓝图/学习文件Blob保持一致，审计文档只增加主线迁移和状态回执。两旧PR已关闭为superseded/not planned，未合并。
- r10/r11分支引用目前仍存在，已在各自PR正文和评论标记替代关系、承接范围和关闭状态。当前连接器工具目录未提供GitHub branch/ref删除动作，因此本轮**未删除**这两个分支；保留用于审计，不作为后续开发基线。没有声称旧分支已清理。
- 更早r1–r9/prototype分支仅在只读分支列表中发现；本轮未逐一核对其PR依赖、Blob承接范围和测试，因此未关闭或删除，也不声称它们已被全部替代。后续如需清理，必须逐分支核对PR/依赖/文件SHA/测试后再处理。
- 前一r12 HEAD `d6da18dedd03c73dc7ecb3c48d8ac998c54da7d1`曾取得Run `52632243940` / Job `162873281907` SUCCESS（1398 tests / OK、preflight 21/21文件和99/99规则标记、manifest 29 units / 0 errors / 2 warnings）及Run `52632243913` / Job `162873281451` SUCCESS（base `9edc260` / head `d6da18d` / ahead9 / behind0）；单测执行的是GitHub PR merge-ref `251909b8b6bd0889dfe7f2e3bcd722991ad54ad0`，不是独立branch-only checkout。随后审计回执又作了修正；前述Run只绑定当时的旧HEAD，不转移为后续HEAD通过。最终状态必须以PR #345实时head SHA为准，并对该最终HEAD重新触发、核验测试与Freshness。
- 本节更新仅为U30审计记录；不触及PROGRESS共享写入Owner，不改变U13/U14、core/pool、registry、workflow、cron、runtime-data、U08或生产配置。PR #345保持Draft/Open、未合并，U30仍未注册/调度/生产运行。


## 二十七、P2时间来源schema-only校验增量（2026-12-30）

- 新增`core.sector_membership.evaluate_membership_temporal_provenance`纯函数；当前Sina适配器在输出中调用并附带`temporal_provenance`，显式列出缺失/无效/倒置原因。没有新增网络调用、持久化、runtime-data写入或定时任务。
- 严格要求完整带时区ISO时间；校验provider_data_date、source_timestamp、source_available_at、collected_at、as_of顺序；要求snapshot_atomic=true、source_time_verified=true、provider valid_from，以及valid_to或显式valid_to_open_ended=true。first_seen_at/last_seen_at仅是系统观察时间，不可代替provider有效区间。
- tests/test_sector_membership.py新增12项schema回归，覆盖完整合成记录、未知/缺失、date-only/naive、未来时间、时间倒置、非原子快照、有效区间和观察边界。
- 当前Sina适配器仍返回provider_data_date/source_timestamp/source_available_at/valid_from缺失、snapshot_atomic=false、source_time_verified=false，实际状态继续UNKNOWN/NON_PIT；合成fixture通过不代表真实来源具备PIT，也不代表获得使用许可。
- P2持续采集、历史快照持久化、站外展示和再分发仍暂停；许可核验与Owner批准仍是独立前置条件。本增量仅完成schema与测试，不改变U30注册/调度/生产状态。


## 二十八、PR #346并行合并后的r13最新main迁移（2026-12-30）

- PR #346已合并：merge commit `b73522cd2d9d5e57860aaa97c6949d7a69de098e`；随后main进度回执为`cfef0e84cd6f109ec04d5fcd3e534717b8cff2fa`。与r12基线`9edc260b8e30b65387f0f117a7624862b9b536da`比较，main前进3个提交、改动4个路径：`PROGRESS.md`、`docs/blueprint.md`、`docs/deployment.md`及每日自动反馈学习记录；与U30九个专属路径无交集。
- PR #345/r12在r13迁移前相对最新main落后3个提交。新建r13直接从最新main`cfef0e84cd6f109ec04d5fcd3e534717b8cff2fa`起步，仅迁移九个U30路径，保留PR #346的所有文档/进度成果；不修改共享PROGRESS/blueprint/deployment或其他单元。
- r13承接P2 schema-only validator及12项测试，并增加3项边界回归：空provider_data_date时回退显式data_date；unverified与proxy/estimated来源质量保持UNKNOWN，即使source_time_verified被误设为true。无真实采集、无持久化、无许可推断。
- r12已有测试回执不适用于r13；必须对r13最终HEAD重新触发全量测试、治理preflight/manifest与Freshness。PR #345/r12在r13验收前保持未合并，验收后再关闭为superseded；不擅自合并。


## 二十九、r12候选关闭与r13验收状态（2026-12-30）

- PR #345/r12已在PR #347/r13取得全量测试与Freshness成功后关闭为superseded/not planned，未合并。其九个U30路径已由r13承接；r12分支因当前连接器无branch/ref删除动作而保留为审计引用，不作为开发基线。
- PR #347/r13基于main `cfef0e84cd6f109ec04d5fcd3e534717b8cff2fa`，九个U30路径，11 ahead / 0 behind。关闭r12后，本节审计更新本身会形成新的r13 HEAD；此前Run `52634098766` / `52634098713`仅绑定审计更新前HEAD `655e3c68626af450044fd9bd4be9795f03b80c30`，不转移为新HEAD通过。
- 上述旧HEAD的验证事实：full suite 1414 tests / OK；preflight 21/21文件、99/99规则标记；manifest 29 units / 0 errors / 2 warnings（现有cron映射警告）；Freshness exact base/head pass。单测使用PR merge-ref `e3ef698a172ed17734c949ca8206371aed8a1f51`，非独立branch-only checkout。
- 最终状态以PR #347实时HEAD为准；审计更新后必须重新触发并回读全量单测、preflight/manifest与Freshness。PR #347仍为Draft/Open，不合并；U30仍未注册、未调度、未生产运行。


## 三十、PR #348合并后的r14最新main承接（2026-12-30）

- 最新main已由PR #348合入资金态度断点续传检查点，main HEAD为`9a1a10cd4c57b0f21aae83e5f9cbab562770b7e9`；相对旧基线`cfef0e84cd6f109ec04d5fcd3e534717b8cff2fa`新增5个提交、11个路径。变更涉及`.github/workflows/test-pre-layout.yml`、`AGENTS.md`、`PROGRESS.md`、资金态度检查脚本、预检、蓝图、部署和自学习文件；与U30九个专属路径无交集。
- PR #347/r13 HEAD `abbbad6a7ae3a819b4759d58f4f50c1a510ecfc3`相对新main为12 ahead / 5 behind，内容diff仍只有九个U30路径。为保留PR #348全部成果且不整支合并旧分支，新建r14直接基于最新main，只迁移这九个U30文件；未触碰共享AGENTS/PROGRESS/blueprint/deployment、U13/U14、core/pool、registry、workflow、cron、runtime-data、U08或生产配置。
- r14仅承接既有实现：P1受限Sina成员探针、P2 schema-only时间证据校验（15项回归）、P3显式当前成员K线描述性诊断（非PIT、未自动接线）。未复制U13窗口聚合；仍应复用U13的`aggregate_fund_flow_windows`既有实现和其发布摘要，当前公共池父路径白名单尚未放行3/5/10/20及嵌套provider/continuity字段。
- Issue #61仍由Owner分配，已存在评论`8200514070`给出父路径限定的窄白名单字段契约；截至本次检查，未找到U13/共享池责任方的接受或实现回执。不得在U30中另建聚合，也不得从U13私有SQLite绕过。U13公开接口阻塞仍保留。
- r14精确HEAD的全量测试、预检/manifest与Freshness必须重新运行；r13旧回执不转移。r13 PR #347保持开放，待r14精确HEAD验证成功后再关闭为superseded；不自动合并。


## 三十一、r14 freshness失败根因与r15纠偏（2026-12-30）

- PR #349/r14 HEAD `9affc86ef43dbfbb47ea1b958493daa858859c5d`全量测试Run `52638363065` / Job `162893636645` SUCCESS：1451 tests / OK，manifest 29 units / 0 errors / 2 warnings。Freshness Run `52638362969` / Job `162893637252`失败，日志明确base/main已推进到`d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`，r14 head相对base behind=1，reason=`pull_request_head_is_behind_or_diverged_from_target_base`。
- 根因是r14分支从main `9a1a10cd4c57b0f21aae83e5f9cbab562770b7e9`创建后，另一条Owner进度同步提交`d548f5c`先进入main（仅PROGRESS.md），发生在PR #349 Freshness事件核验前。不是U30文件冲突或测试失败；不能把Freshness失败隐藏或继续引用旧比较结果。
- r15直接从最新main `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`起步，选择性复用r14的九个U30文件Blob（未重写算法/测试），当前compare 9 ahead / 0 behind，文件范围仍精确九个U30路径。main的PROGRESS变更完整保留。
- r15必须在PR创建后再回读实时main/base/head；全量单测、preflight/manifest和Freshness均须绑定最终HEAD。r14的1451 tests仅是旧head历史证据，不转移到r15。r14 PR #349待r15最终验证通过后关闭为superseded，不合并；r14分支保留审计引用。


- **PR #350回执补记**：PR #350已创建并Ready/Open，分支`feat/u30-cross-board-p0-fresh-main-r15-20261230`，base main `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`；创建时head `74427d0758d21661196b8d9e7b6a153ab5c1e934`，11 ahead / 0 behind、9个U30路径。PR创建后仍须以实时Actions回读最终Head/base，不沿用创建时比较。


## 三十二、r15精确HEAD验证与r13/r14交接（2026-12-30）

- PR #350/r15当前测试HEAD `9f24b20a1c8bb61316121c7f1f7f82a4f6be3546`，base/main `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`，13 ahead / 0 behind，changed paths严格9个U30文件。
- Full-mode tests Run `52638901839` / Job `162895476198` SUCCESS：1451 tests / OK；preflight 21/21 required files、101/101 required rule markers，missing_files=[]、missing_rule_markers=[]、status=pass；manifest 29 units / 0 errors / 2 warnings。
- Freshness Run `52638901894` / Job `162895476226` SUCCESS：PR #350、base/head与事件SHA精确匹配；base_behind_main=0、head_ahead_base=13、head_behind_base=0、event_base_stale=false、reasons=[]。
- 测试checkout为PR merge-ref `a0451b5873cc18bfdac67838eaf57a8f98cb2f2a`，日志同时记录expected_pr_head_sha=`9f24b20a1c8bb61316121c7f1f7f82a4f6be3546`；不是branch-only checkout。
- PR #347/r13与PR #349/r14在r15成功后均由PR #350替代，关闭为superseded/not planned、未合并；r13/r14分支仍保留为审计引用，因为当前GitHub工具集无branch-delete动作。r14 Freshness失败仍保留原始事实，不抹除。
- PR #350仍Open、未合并；本记录只证明当前r15精确HEAD的CI/Freshness，不代表U30注册、调度、生产运行、PIT或真实市场验收。


## 三十三、PR #347/#349关闭回执与r15再次验证（2026-12-30）

- PR #347/r13已关闭为not_planned，comment `8203712829`说明由PR #350替代；PR #349/r14已关闭为not_planned，comment `8203714952`说明由PR #350替代。两者均未合并。r13/r14分支仍保留审计引用，当前工具集没有删除分支动作。
- r15文档交接更新前HEAD `2ff46810b9077cd3ec2b3397f529a37792272320`的再次验证：Run `52639135268` / Job `162896261696` SUCCESS，1451 tests / OK；preflight 21/21文件、101/101标记、missing_files=[]、missing_rule_markers=[]；manifest 29 units / 0 errors / 2 warnings。Freshness Run `52639135262` / Job `162896261810` SUCCESS，base `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`、head `2ff46810b9077cd3ec2b3397f529a37792272320`、15 ahead / 0 behind、event_base_stale=false、reasons=[]。
- 单测checkout merge-ref `2103aca67a203b1f40dcd8dd822eb3bd5b633f42`，expected PR head为`2ff46810b9077cd3ec2b3397f529a37792272320`；明确区分merge-ref与PR head。
- 本节提交会产生新的r15 HEAD；上述Run只验证`2ff46810`，不自动转移到新HEAD。最终HEAD必须重新回读CI/Freshness。PR #350仍Open、未合并，U30仍未注册、未调度、未生产运行。


## 三十四、U30 P3复用U13公开窗口消费端（2026-12-30）

- PR #400合入后复核main `core/pool.py`：`flow_windows`容器、数字期限键`3/5/10/20`以及窗口内knowledge_mode/逐日source_available_at/collected_at均通过精确白名单；未放行任意未知嵌套字段。
- U13的`publish.active[:10]`确实将已有`aggregate_fund_flow_windows`的`windows`摘要发布为`flow_windows`；U30不重写聚合。新增只读消费端`read_u13_flow_window_summary`，由`U30CrossBoard.analyze`通过`ctx["pool"].read_output("u13_fund_flow")`读取并自动记录consumed_output_refs。
- 消费端对齐payload.target_date与U30 as_of；校验3/5/10/20、required/available trading days、provider_contract及CNY单位、positive/negative/flat计数、continuity ratios/streaks/daily_direction_sequence和方向一致性。缺失、被净化、日期错配、嵌套字段不完整、非前10股票均保留明确UNKNOWN状态；绝不回退重算或读私有SQLite。
- PR #400后当前main净化形状已保留3/5/10/20窗口和逐日时间元数据；PR #405已合入main让U30读端逐窗复核时间证据，并将system_collected_by_asof/public_history_reconstruction分别标注。即使system模式通过，U30仍强制`pit_eligible=false`，因为成员快照许可/原子性与U14来源资格仍未解决。
- 新增7项测试（完整窗口、净化后空容器、日期错配、嵌套字段缺失、response附加、非前10、Unit实际经pool API读取）。不修改共享`core/pool.py`或U13，Issue #61原父路径限定白名单交接仍由共享责任方处理。
- 该增量只改U30自身代码/测试/蓝图/审计，不注册、不调度、不启用P2采集或生产行为；r15最终HEAD必须重跑完整CI/preflight/manifest/Freshness。


## 三十五、U30 U13公共输出消费端精确验证（2026-12-30）

- 当前r15候选HEAD `aea07063749d53794c9a7139c5a1e187e3506976`：PR #350 base `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`，24 ahead / 0 behind，仍仅9个U30专属路径。
- Full-mode Run `52640782381` / Job `162901754538` SUCCESS：1458 tests / OK；新增7项U13窗口消费测试全部通过（完整合成窗口、过滤后空容器、日期错配、嵌套合同缺失、非前10股票、response附加、Unit经pool API读取）。
- Preflight：21/21 required files、101/101 rule markers、missing_files=[]、missing_rule_markers=[]、status=pass。Manifest：29 units / 0 errors / 2 warnings，artifact `18194357896`。
- Freshness Run `52640782394` / Job `162901754772` SUCCESS：base/main `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`、head `aea07063749d53794c9a7139c5a1e187e3506976`、24 ahead / 0 behind、event_base_stale=false、reasons=[]。
- 单测checkout merge-ref `3ef1993e7093148af86eb816f0e2217aeb0b53c4`，expected_pr_head_sha为`aea07063749d53794c9a7139c5a1e187e3506976`。测试workflow staged 6份历史fixture，但日志明确`shared_pool_written=false`、`production_state_written=false`；不是生产运行。
- 本节提交会改变r15 HEAD；上述回执只绑定`aea07063`，新HEAD仍需重跑全量测试、preflight/manifest与Freshness。


- 补强回归：`test_current_shared_pool_filter_preserves_numeric_u13_horizons_and_reader_consumes`直接调用`core.pool.safe_public_payload`，断言3/5/10/20及knowledge_mode/source_available_at/collected_at保留；PR #405新增U30读端对时间戳和知识模式的校验。
 
## 三十六、r16最新主线迁移与共享U13窗口消费恢复（2026-12-30）

- 当前main已包含PR #354，合并提交 `56192f6fd4aeb2b849d698d6432307289312b9a8`；该提交新增父路径限定的3/5/10/20窗口公开白名单，同时保留旧分钟/日窗口路径并过滤未授权嵌套字段。
- 旧PR #350/r15 HEAD `505bfe51242f42b5f2ae20249c15b4da2bf69ba1` 对当前main比较为29 ahead / 6 behind；main增量路径含`core/pool.py`和`tests/test_pool_flow_windows_public.py`，与旧PR存在共享文件重叠。为避免覆盖已合入修复，未直接合并#350。
- r16从main `56192f6fd4aeb2b849d698d6432307289312b9a8`建立，选择性迁移九个U30专属路径；初始compare 9 ahead / 0 behind，文件清单为：`ci/probe_sina_sector_membership.py`、`core/sector_membership.py`、本审计、P3学习记录、U30蓝图、两个成员测试、U30跨板块测试、`units/u30_cross_board.py`。
- 已修正过时的共享池过滤回归：现在直接调用`core.pool.safe_public_payload`后断言3/5/10/20期限仍可见，U30消费端状态为available、窗口为complete_descriptive；同时保留`pit_eligible=false`与来源时间质量UNKNOWN。Unit级公共池读取测试也改用净化后的输出。
- PR #355为r16当前候选；分支迁移/测试修改后需以最终HEAD重新执行完整测试、治理preflight、manifest和Freshness。旧r15的1458 tests及历史Freshness不能作为r16验收。
- 不改变registry、PLANNED、GROUPS、schedule_registry、scheduled-run workflow、runtime-data、Secret、真实通知、评分阈值、交易行为或U08私有数据。U30仍未注册、未调度、未生产运行。
- P2持续成员采集/持久化仍暂停：Sina使用许可范围未核实，当前成员快照非原子且provider_data_date/source_available_at缺失。P3当前成员K线矩阵仍为显式输入的描述性非PIT诊断，不自动接线。PR #400已公开U13逐窗时间字段，PR #405已合入main在U30读端验证；即使通过仍不宣称严格PIT。


## 三十七、P4跨单元公开候选角色观察与成员查询双门（2026-12-30）

- U30新增`build_leader_competition_watch`纯函数，读取范围严格限于U01/U02/U03公开输出与U30上一版公开输出历史；上游source日期必须由`payload.fact_ref.data_date`提供且与U30 as_of完全相同。
- 输出只保存source_units/source_boxes/unit_role/first_seen/last_seen/status/evidence_refs，不保存或比较各策略score。状态仅描述角色变化，不是龙头状态：newly_observed/persisting/role_expanded/role_narrowed/role_changed；缺席对象最多保留一周期标记。
- U03角色明确标注not_verified_identity；多单元同时出现不代表独立AI共识，不授予龙头身份，不修改U01/U02/U03决策。
- U30公开watchlist复用main既有pool白名单字段，不修改core/pool.py；previous state只从pool.read_output_history("u30_cross_board")读取，不读私有事件库。
- P2实时成员查询新增双门：enable_member_lookup与membership_data_use_authorized必须同时为true；默认关闭，最多2个板块、每板块20条/2页；回放不发实时请求。该门不等于许可核验通过，许可未核实仍不得启用。
- PR #357已合并U30原型，PR #358已合并全局蓝图/进度/权威索引同步；当前P4候选分支尚未完成精确HEAD CI，不得标记P4完成。无生产调度、数据写入、Secret或真实通知改动。


## 三十八、P4精确HEAD测试与合并回执（2026-12-30）

- PR #359已合入main，merge SHA `7f63da209c9d114fe61f14d6919f40ce9b7beb31`；P4 source HEAD `9befe2c4c71a28094c401077da280f07d044b76a`，仅5个U30文件。
- Full-mode Run `52648028637` / Job `162926099571` SUCCESS：1572 tests / OK；preflight 21/21 required files、109/109 rule markers、无缺失；manifest 29 units / 0 errors / 2 warnings。
- Freshness Run `52648028662` / Job `162926099322` SUCCESS：base `176513dca7cdb559fc8eef2408b52adf1c5bedbd`、head `9befe2c4c71a28094c401077da280f07d044b76a`、7 ahead / 0 behind、reasons=[]。
- P4实现只读U01/U02/U03公开输出和U30自身公开历史，来源必须同日；输出角色变化，不比较跨单元score。P2实时成员请求新增双门授权和2×2×20上限，默认关闭。
- CI明确shared_pool_written=false、production_state_written=false。U30仍未注册、未调度、未生产运行，故真实运行态历史尚未产生；P2许可/PIT阻塞，P5/P7未完成；P6的U30CrossBoard合成fixture mode=test烟测已通过CI，但自然数据运行与真实运行态历史仍待验证。


## 四十、P5既有共享PIT引擎发现与防重复决策（2026-12-30）

- 发现PR #38（Draft）已提供PITBacktestEngine、EvidenceRecord/UniverseSnapshot/StrategyVersion/OutcomeLabel、run_unit_with_pit适配器与ReplayContext时间证据门。U30 P5应复用，不应另造独立回测引擎。
- PR #38 HEAD `52fb8cfe135a8949e25241e0c6f25e1f050b6aa5`，base `fe87b9cc9e9bc578a86ea241f0def27126b9611d`，相对当前main `c8a1e57d83e1c3cce8cdebc31b917ef8d4efd166` 为270 ahead / 1433 behind，44 paths，涉及core/replay/facts/unit/pool/U26/U10-U13，且mergeable=false。不能整支合并。
- PR #38已有未解决回执：OutcomeLabel append去重需验证已有行的label_id/record_sha256/ledger_status并加锁；历史本地ERRORS编号需迁移到全局registry；不得覆盖当前main U26 v2.1 case identity与U13公共窗口白名单。
- U30未来只做适配：成员快照→UniverseSnapshot/EvidenceRecord；U13窗口→EvidenceRecord；U14事实→EvidenceRecord；U30以mode=test通过run_unit_with_pit运行，锁定代码/参数SHA和decision_cutoff。
- 当前Sina成员快照非原子、缺provider_data_date/source_available_at/有效区间；U13逐窗source/collection时间和knowledge_mode已由PR #400公开；P5当前仍无可用真实PIT样本，adapter/test-mode尚待CI。
- 探索分支`feat/u30-p5-pit-replay-readiness-gate-20261230`未开PR、未合并、未验证；发现PR #38后决定不提交其中的U30本地通用PIT gate，避免平行权威。该分支不是main实现或验收证据。


## 四十二、GitHub Contents API默认分支误写纠正与P6重做（2026-12-30）

- 创建P6测试文件时一次`create_file`调用遗漏`branch`参数，导致test-only文件直接进入main，commit `5bbe0b19215c4029ee82ff30e4769cd63503d525`。该提交只增加一个测试文件，不修改运行代码/生产状态，但未按PR审查流程执行，且没有Actions Run。
- 立即停止后续写入；创建revert分支并通过PR #363删除该文件，PR merge SHA `27556dc67d6ae8cb925e962425a2bdecfff1f417`。该PR为单文件删除，Freshness Run `52650505589` / Job `162934354646`通过；删除-only路径未触发完整测试workflow。
- 重新从revert后的main创建P6 r2分支，并显式传入branch参数重建`tests/test_u30_isolated_mode.py`；同时更新AGENTS.md，规定GitHub Contents API create/update/delete必须显式branch，写入前后核对HEAD/commit/compare。
- P6 r2测试已由PR #364合入main并通过精确HEAD CI（1638 tests / OK）；此次误写已通过PR #363纠正，未改生产runtime-data、调度、Secret、通知或交易策略。


## 四十三、P6 U30CrossBoard mode=test烟测精确HEAD验收（2026-12-30）

- PR #364 source HEAD `212c5f9da45a33c2f82a7991593de300d59b00e7`已合入main，merge SHA `8ec2e37cfdac54ac87db188b01281edfb3cb239a`。
- Full-mode Run `52650898999` / Job `162935614909` SUCCESS：1638 tests / OK；manifest 29 units / 0 errors / 2 warnings。
- Freshness Run `52650899076` / Job `162935615233` SUCCESS：base_behind_main=0、head_ahead_base=5、head_behind_base=0、reasons=[]。
- 测试实际实例化`U30CrossBoard(mode="test")`并运行两次：第一次`newly_observed`，第二次读取上次U30公开输出历史后`role_expanded`；仅临时`state.test.sqlite`和`shared_pool-test`，没有normal `state.sqlite`或normal shared_pool。
- 合成fixture、不触网、不启用成员查询；不代表真实数据源或生产运行。P2许可/P5 PIT仍阻塞，U30未注册/未调度，P7未开始。


## 本轮P2许可与P3/P5并行状态复核（2026-12-30）

### P2：新浪成员数据许可边界（保守暂停）

- 已回读新浪财经官方《用户协议》：第2.5条要求未经事先书面授权不得进行未授权访问/使用；第2.7条许可个人、不可转让、非独占、非商业使用；第6.1条限制将信息内容用于商业目的、擅自整理后在源页面外展示及其他未经授权使用；第6.2条对分享/转发提出书面许可条件；第10.1条明确未经许可不得通过机器人/蜘蛛等程序监视、复制或传播内容。
- 新浪财经官方MCP仓库README列出板块成分接口 `cnSectorComponentsRanking`，并明确新浪财经MCP/API不支持商用；具体API产品、费用、非商业个人使用范围与保存/导出条款仍需按服务平台单独确认。
- 来源：https://finance.sina.cn/2021-05-12/detail-ikmxzfmm2033220.d.html ；https://github.com/sinafinance/mcpserver
- **处置**：网页可访问、接口可返回或SDK可调用均不等于获得长期自动抓取、归档、站外展示或再分发许可。P2自动采集/长期快照继续暂停；只有确认具体产品、授权主体、非商业个人使用范围、频率、保存期限、展示/导出限制并取得必要书面许可后，才可重新评估。官方API/MCP可列为待核验候选，不代表已接入或免费。
- 即使许可门解决，当前来源仍缺可信provider_data_date、source_available_at、valid_from/valid_to，分页快照非原子；不得把P2标记为PIT可用。

### P3：当前已接线与未接线边界

- 已有U30只读消费端复用U13 `aggregate_fund_flow_windows` 的公开输出，并通过 `ctx["pool"].read_output("u13_fund_flow")`读取；不重算、不读U13私有SQLite。#354已合入main并放行3/5/10/20窗口字段。
- PR #400已合入main：U13 3/5/10/20窗口每窗公开既有`knowledge_mode`，逐日方向序列公开已验证`source_available_at`/`collected_at`，由core/pool.py精确白名单放行；无新增采集或归档。U30继续强制`pit_eligible=false`，因为P2成员源许可/有效区间与U14历史覆盖仍未解决。P3 K线响应矩阵仍是显式输入描述性诊断，尚未接入自动分析；完整资金—价格矩阵不成立。

### P4/P5/P6/P7状态

- P4代码/测试已由PR #359合入；仅证明公开候选角色状态逻辑通过CI，未形成U30真实运行历史。
- P5只复用共享PIT机制。共享PIT引擎核心由PR #391合入main；共享OutcomeLedger由PR #396合入main，具备追加LOCK_EX、读取LOCK_SH、逐行哈希校验、损坏行整本fail-closed和JSONL末行分隔符恢复。PR #399进一步修复历史finding事件时间：`event_time`/`first_entry_time`使用ReplayContext.as_of，`collected_at`保持实际写入时间，普通运行与runlog仍使用墙钟时间；精确HEAD `d7654d102e326e319c0feeab235c0a7b36b39023` Full-mode Run `52681726063` / Job `163037167241`：2328 tests / OK，Freshness Run `52681726020` / Job `163037167098` SUCCESS。上述均不代表U30 adapter/生产回放已接线；U26旧身份键不移植。
- P6 U30CrossBoard(mode=test)隔离生命周期烟测已由PR #364合入，合成输入下两次运行成功；不代表自然数据、生产注册或调度。
- P7生产接线评审未开始；U30仍未注册、未调度、未生产运行。


## P5 adapter当前main兼容性状态（2026-12-30）

- 当前main `core/replay.py::ReplayContext`接受`require_collected_by_asof`，但没有旧adapter传入的`evidence_mode`字段；旧`build_replay_context()`直接传入该字段仍会触发TypeError。不得把旧adapter原样复制到main。
- 原finding事件时间缺陷已由PR #399合入修复：replay findings使用`as_of`，实际`collected_at`独立使用写入时墙钟；正常运行不变。Run `52681726063` / Job `163037167241`：2328 tests / OK；Freshness Run `52681726020` / Job `163037167098` SUCCESS。
- PR #403已合入main，实现DataMode适配：重验manifest SHA、StrategyVersion、每条EvidenceRecord及universe receipt；将STRICT_ARCHIVED映射为`require_collected_by_asof=True`，PUBLIC/PROXY映射为False但必须先通过各自EvidenceRecord模式验证；保留source_available_at门禁，且运行仅限mode=test并阻断网络。EvidenceRecord receipt增加value_sha256/effective区间/assumption_ref/version_id；旧清单缺字段时fail-closed并要求重新生成。PR #403已合入main（merge `cb954a56ebb1ae24190b7a036235820a7fc6732f`，源HEAD `60c91476b91361db38423db3f5d5b8fac62ce912`）。PIT engine 25 tests、adapter 14 tests、U13 26 tests、pool 1 test、receipt 9+6+2 tests、全量2356 tests均通过；U28 pre-layout全量2356 tests通过，manifest 29 units / 0 errors / 2 warnings；Freshness Run `52684875837` 与复核Run `52684960205` SUCCESS。
- U30仍受P2来源许可/成员快照有效区间和P3逐日时间证据约束；本轮不把`pit_eligible`提升为true，不注册、不调度、不生产运行。


## 2026-12-30｜P3 U13逐窗时间证据候选与P5事件时间修复

- PR #400已合入main，从U13既有eligible rows公开逐日`source_available_at`/`collected_at`，每个3/5/10/20窗口携带现有`knowledge_mode`；pool sanitizer只放行精确字段。没有新增取数/归档。
- PR #399已合入main（merge `cd641ff510577b11817886951a23c5ec18a17de9`），修复replay finding event_time与实际collected_at混淆。该修复不解决adapter的DataMode/evidence_mode兼容，也不代表严格PIT来源资格成立。


## 2026-12-30｜P5 DataMode适配器合并回执

- PR #403已从当前main选择性合并；PR #402已关闭为superseded/unmerged，PR #38仍保留Draft以供其他未移植改动审查。
- adapter不再向ReplayContext传入旧`evidence_mode`参数，而是先重验manifest与EvidenceRecord，再映射当前`require_collected_by_asof`；STRICT_ARCHIVED=True，PUBLIC/PROXY=False。
- 运行限定mode=test，核对代码/参数SHA，并在整个unit.run期间禁用网络；finding事件时间复用PR #399的as_of/collected_at分离。
- 这只是P5 test-mode adapter，不是U30注册、调度或生产运行；P2/P3资格未满足时U30仍保持`pit_eligible=false`。


## 2026-12-30｜P2新浪官方许可与API产品边界复核

- 新浪财经官方用户协议页面当前展示的协议版本发布日期/生效日期为2020-09-23（官方账号于2021-05-12发布）。第2.5条要求未经事先书面授权不得对服务进行未授权访问/使用；第2.7条仅明示个人、不可转让、非独占、非商业使用，并保留未明示授权权利；第6.1条对商业复制/读取及在源页面外整理展示设书面许可条件；第6.2条进一步限制获许可后的分享/转发；第10.1条明确未经许可不得通过机器人/蜘蛛监视、复制、传播或展示内容。
- 新浪财经官方MCP仓库README列出`cnSectorComponentsRanking`（A股指数和行业板块成分股）接口，并明确MCP/API不支持商用。官方智研平台帮助页说明APIKey申请、接口调用权限与配额机制；“可免费申请APIKey”不等于所有具体API免费，也不等于自动授予长期存储、历史归档、站外展示或再分发权。
- 本次只核验公开官方条款/产品说明，没有调用API、没有申请/保存APIKey、没有触发成员查询。当前没有取得针对本项目自动抓取、长期保存和输出展示的书面授权，也未找到该成员接口提供可验证provider_data_date、source_available_at、valid_from/valid_to及原子分页快照的公开承诺。
- **结论与处置不变**：`enable_member_lookup=false`、`membership_data_use_authorized=false`保持默认；P2持续采集/历史快照/站外展示/再分发继续暂停。即使取得非商业API访问权限，仍须单独验证时间字段、快照原子性和保存/展示边界，才能重新评估PIT资格。
- 官方来源：
  - 新浪财经用户协议：https://finance.sina.cn/2021-05-12/detail-ikmxzfmm2033220.d.html
  - 新浪财经MCP仓库README：https://github.com/sinafinance/mcpserver
  - 新浪财经智研平台帮助：https://zyhub.finance.sina.cn/help
  - 新浪财经MCP接口目录：https://zyhub.finance.sina.cn/mcp


## 2026-12-30｜U30消费U13逐窗时间证据（PR #405已合入main）

- U30只读复用U13发布窗口，不重算资金聚合；每个完整窗口要求明确`knowledge_mode`，逐日source/collection时间必须为带时区ISO时间。
- 所有模式均要求`source_available_at <= as_of`且`collected_at >= source_available_at`；`system_collected_by_asof`额外要求`collected_at <= as_of`；`public_history_reconstruction`允许事后采集，但单独标识，不等同于系统当时已知。
- 不同窗口知识模式混杂时，整只股票的窗口摘要标记`mixed_knowledge_mode`，不报告available；缺失/错误时间证据则该窗口fail-closed。
- U30在窗口级、股票级和coverage级公开knowledge_mode/source_time_quality，但`pit_eligible`仍固定false；P2成员快照许可/原子性与U14历史来源覆盖是独立门槛。


## 2026-12-30｜P3 U30消费端合并回执与U14依赖复核

- PR #405已合入main，merge `805f844b997d70aba8b8fc621d3e5180316ca87b`，源HEAD `626d35ec6b1a4dde47f68ed1a40b61ecb351a2ca`。
- 精确HEAD全量 `2363 tests / OK`；U30专项58 tests / OK；U13聚合26、pool 1、PIT engine 25、adapter 14、receipt 9+6+2专项均通过。U28 pre-layout 10 + 14 + 2363 tests / OK，manifest 29 units / 0 errors / 2 warnings；Freshness SUCCESS。
- U30现在消费PR #400公开的逐窗knowledge_mode/source_available_at/collected_at，并在window/symbol/coverage层级输出source_time_quality；pit_eligible仍固定false。
- U14依赖PR #145（Qlib archive probe）和PR #146（BaoStock source qualification）截至本次回读仍Open/Draft，base均为旧提交`24ed8d5`；相对当前main `805f844` 均behind 863 commits，当前HEAD workflow run列表为空。旧的有限样本/脚本Blob回执不等于当前HEAD CI，也不构成Tushare/BaoStock数据授权或严格PIT资格。U30不整支合并、不把两项标记为ASOF_READY。

## 四十四、U30 P3 U14日K响应矩阵接线与基准缺口（2026-12-31）

- 当前主线基线 `b26cba0be3ce1d003827814a76c5434aa7ffadcc`；PR #467仅对 `units/u30_cross_board.py` 与 `tests/test_u30_cross_board.py` 增量接线。
- U30读取U14 `market_kline_daily` manifest，只读加载当前交集成员的已索引个股K线，并按精确 `fact_kind` 查找 `market_kline_daily_sh000001`；不发请求、不回填、不写runtime-data。
- runtime-data只读回读：HEAD `9bcf8ef81c5325523a483092b2a91892baf74265`，递归树1051项；存在 `market_kline_daily` manifest 与177种个股K线fact路径，但不存在任何 `market_kline_daily_sh000001`。U14当前历史K线universe源自 `market_all` 股票列表，不包含指数基准。
- 因此读端必须返回 `benchmark_fact_missing`，所有窗口UNKNOWN；不得用 `indexes` 实时快照或虚构日K替代。矩阵仅诊断，不进watch/评分/推荐；回放时跳过当前成员K线读取。
- U14当前EOD 15:00为保守日期代理，不是provider真实发布时间；公开历史重建仍 `pit_eligible=false`。缺少指数基准来源、供应商时间字段、许可/单位合同前，不升级PIT或生产资格。
- PR #467为当前main上的候选接线，精确HEAD CI状态以PR最新check runs为准；U30仍未注册、未调度、未生产运行，P2成员查询双门保持关闭。
