# 当前工程状态快照｜2027-01-02（Asia/Shanghai）

- **source_main_sha**：`3822550a39805064c98ed1d8856257adc2b59637`（代码/运行事实对账基线）；**docs_sync_head**：`f79b2437b1cd99920364f39dc49d3f85a1d99b6e`（仅文档同步，不改业务代码或运行状态）。
- **U13/U19路径根因**：PR #588已合并，将push2 `clist/get` 与 `stock/get`切换到`/webguest/api/qt/...`；U13的push2his日级资金历史保持标准路径。U13/U19原本已复用`core.httputil`统一节流；本次修复的是路径，不是调高冷却时间。PR #589已合并，新增仅手动、双重确认、只读的两路探测workflow；本轮未dispatch，当前端点可达性及修复后的自然运行仍待验证。
- **U13多周期事实**（最新数据日2026-12-31）：49个历史资金目标、48个有历史、1个未覆盖；3/5/10/20日各窗口完整数均为28/49。公开Top10活动样本中：4个东财净额窗口完整、3个新浪历史虽满期但净额单位未验证、2个仅有19/20交易日、1个没有可用历史。全10个样本的成交额分母仍未获可信单位证据；`net_pct_of_turnover`保持UNKNOWN。全49个目标的逐股缺失原因尚未完整公开，不能用Top10拆分代替全体分布。
- **U13数据质量边界**：最新23:44 watchdog/afterhours-replay回执Run `52993070238`（unit run `u13_fund_flow-20261231234430-1c0476`），10322条资金记录、61个预期交易日；来源时间统计为完整时间戳0、日期型6600、未分类3722；同源内部一致性检查7442条、mismatch=0，但跨源符号核验0条。较早23:15 afterhours Run `52988526245`为23/49完整、日期型6360、未分类3962、内部检查7322条；23:44回执提升到28/49、日期型6600、未分类3722、内部检查7442条。该内部一致性不是独立供应商验证。
- **U14配合事实**：最新U14输出Run `u14_market_feed-20261231231400-550292`。market_all 5586条、数量对账gap=0、source=sina_rank、quality=ok，但source_timestamp=missing；indexes快照时间为`2026-12-31 15:35:58`；market_kline_daily为partial且source_timestamp=missing。U14成交额不能仅凭同一data_date视为与U13资金字段同一源时间截面。
- **U13因子现状**：已实现正/负/平日比例、连续正负天数、每日方向序列、净额斜率、前后半窗momentum_shift，以及3/5/10/20日两两方向horizon_alignment。方向/加速度/分歧的基础描述层已存在，不应重复新建；来源相关性折扣、市场层正流入占比/净流出集中度/离散度仍未形成可验证生产因子。
- **分钟数据边界**：U14现有可选分钟适配器是腾讯分钟OHLCV，默认关闭且PIT=false；它不是分钟级主动资金流。当前没有已验证的分钟主动资金流生产链路或五档盘口链路。
- **U31/U30**：U31基础矩阵/只读融合代码已在main，但未注册、未调度、未部署、未生产运行；动态WHAT评分、语义融合、可信reviewer与raw-source认证、历史回放/样本外验证仍未完成。U30研究代码在main，成员数据许可、严格PIT、P6/P7准入仍未齐，未注册/调度/生产运行。
- **验收回执**：PR #588精确HEAD U28全量3377 tests / OK；PR #589精确HEAD 3378 tests / OK；治理manifest 29 units / 0 errors / 2 warnings；错误指纹映射73 entries / 73 unique E IDs / 91 heading blocks。以上是CI验收，不等于实时供应商可达或生产恢复。
- **下一步优先级**：先执行手动只读路由探测并等待下一交易日U13/U19自然回执；再对49个目标逐股定位窗口缺日/零历史/供应商口径；成交额分母需正式字段定义或同股同日跨源对账且通过权限核验后才能登记；市场结构因子和分钟主动资金流研究后置。不得先加权重或把研究报告收益数字直接搬入生产评分。
- **安全边界**：未改生产cron/Secret/评分阈值/采集预算/单元注册与调度；未写runtime-data；未触发外部通知或在线探测。
- **U31理由元数据审计基线（本轮扩展口径）**：main HEAD `efc94f535db413aa8274a83d20a212aa1367377b`；runtime-data HEAD `5280270dad17e95f7c0b0f0e1f27c2c155f52d22`，数据日 `2026-12-31`；读取24个latest输出，严格同日匹配23个文件，U08排除，U31 PICK_BOXES内共235条带symbol行；显式reason_type/reason_id均为0。该结果来自逐文件只读复核，不是#595脚本的Runner正式执行回执；它扩大了此前184条抽样口径，不能把两者混作同一分母。
- **U31只读审计工具**：PR #595新增 `ci/u31_reason_type_coverage_audit.py`、7项测试与只读审计说明；精确HEAD `cfbabc99b8fd594960f2e7d0821d3920dcd028fa`，U28 Run `53281111552` / Job `165003830837` SUCCESS（3385 tests），freshness Run `53281111553` SUCCESS。PR仍Draft/Open，未合并；本轮未能通过已连接GitHub工具dispatch其手动审计workflow，故不声称脚本已在runtime-data Runner上正式运行。
- **U31公开证据链结构基线（2026-12-31同一235行快照）**：直接只读复核发现177/235行有非空source_ids及evidence.fact_ref对象（75.32%）；165/235行source_timestamp非空（70.21%），但部分仅为时分秒，不等于完整来源时间戳；84/235行的fact_ref同时具备fact_id和64位fact_version格式（35.74%，集中在U03/U06），仅为hash-ready，不代表已通过本地快照SHA验证。U13 active 10行与U19 confirmed 10行均无evidence/source_ids/fact_ref；U28 63行虽有fact_ref对象但不具备hash-ready字段。source_ids/fact_ref的字符串多样性不证明供应商独立；U31 fact-lineage工具只验证内部存储快照内容哈希，不认证供应商/采集器身份、存储不可变性或raw-source真实性。
- **U31上游理由元数据候选**：PR #593（U13中性多周期资金窗口评估，当前HEAD 103dafefa8b33f92e99a80532a91a0781f75658f，3385 tests）；#596（U01/U06，3382）；#597（U03，3380）；#598（U02，3380）；#599（U07，3380）；#600（U09，3380）；#601（U19，3380）；#602（U29，3380）；#603（U04，3380）；#605（U28三路径，3383）。各PR精确HEAD的U28测试与freshness均成功，新增专项测试在日志中明确执行；均Draft/Open未合并。11个单元各自保留reason_type/reason_id，不统一评分、阈值、排序、票箱或调度。U13类型不代表资金正向/单位可信；U19只给confirmed票加类型，doubted“存疑”不冒充明确反对；U29继续risk_only；U28按top80/broad-K线/provisional三条路径区分类型。
- **条件性覆盖预测（非生产实测）**：按2026-12-31旧快照行数，若#593、#596–#603、#605全部合并且11个单元在新输出中保留同一票箱行数并完整发布reason_type/reason_id，则预计覆盖235/235行（100%）。这是基于旧快照与候选代码映射的条件预测，不是生产实测；必须在新runtime-data快照重跑#595审计确认。
- **剩余上游缺口**：按旧快照235条symbol行，若上述11个单元候选全部合并并按预期发布元数据，则没有剩余的未类型化symbol行；但U13资金窗口完整性、成交额分母/单位、来源时间仍须保持UNKNOWN，U28 provisional观察仍不能等同K线确认。旧PR #34的U28文件仅181行，低于当前main的830行，不整支迁移或覆盖。
- **U31/U30准入不变**：U31仍未注册、未调度、未部署、未生产运行；动态WHAT评分、语义融合、来源/事实认证、历史回放与样本外验证仍未完成。U30仍缺成员数据许可、严格PIT、P6自然运行证据及P7准入评审；均不得因上述CI通过而提前注册。
- **共享文档写入边界**：本段由本PR单一写入 `PROGRESS.md`；PR #18/#34/#38/#592也有旧的进度文件改动，后续整合须以当前main和本段新基线做选择性协调。蓝图 `docs/blueprint.md` 同时被#34/#38触及，本轮不改蓝图或registry，避免并发覆盖；现有架构决议未改变。
- **状态边界**：#592–#605均未合并；本轮未修改main、runtime-data、生产cron/Secret/评分阈值/采集预算/注册调度，也未触发真实通知或供应商探测。代码候选、精确HEAD CI、只读快照复核、自然运行、生产验收分别记录，不互相替代。

---

## 历史状态快照｜原始完整记录（保留，不覆盖）

- 主仓main基线：0d381675ae9a9fc7479547599835a5ed5e3106a7。本段是当前快照，不替代GitHub实时PR/Run核验。
- **已合并的选择性迁移**：PR #580（CNINFO、NBS RSS/Atom、CSRC、MIIT可选官方资讯适配器）；未接入U10/U15、不自动请求、不调度。PR #581（U14 market_feed专用质量摘要白名单，保留source_timestamp=missing，不扩大其他单元字段面）。PR #583（U31显式reason_type互补/冲突候选，只读、默认关闭、未验证、不计分/排序）。
- **U31当前能力**：基础矩阵/身份资格/只读推荐入口及本轮显式关系候选代码已在main；但当前184条抽样生产输出reason_type仍为0，关系候选无真实输入。语义融合、reviewer身份/证据正文认证、raw-source lineage、动态WHAT评分、综合分、最终排名、历史回放/样本外验证仍未完成。U31未注册、未调度、未部署、未生产运行。
- **U30**：研究代码在main，板块成员许可、严格PIT、P6自然运行证据、P7生产评审仍未齐；未注册、未调度、未生产运行。
- **U13/U14/U26真实数据缺口**：U13受信成交额分母仍为0/10；U14逐股历史K线源时间和指数基准仍有缺口；U26成熟窗口仍未产生合格成熟结果。代码/测试不替代真实数据验收。
- **旧PR处置**：PR #575官方资讯适配器内容由#580选择性迁移；PR #579宽泛全局白名单方案由#581的U14专用白名单替代；PR #578/#582旧基线的U31关系候选由#583重基线迁移。旧PR历史保留，完成回执后关闭，不删除分支/审计历史。
- **云仓恢复候选**：中央云仓PR #198在当前main基线上重建恢复启动器，真实6项测试与非零测试数守卫已通过；尚未合并。平台自动hook、后台唤醒、用户设备同步均未实现。
- **安全边界**：本轮未改生产cron/Secret/策略阈值、未触发外部通知、未注册/调度/部署单元；官方来源许可/频控/稳定性仍需逐源核验。


## 2027-01-01｜第一百三十四段：U31公开输出身份/隐私核验第一轮与蓝图口径纠偏（`U31_IDENTITY_PRIVACY_OUTPUT_GUARD_001`，署名：混元英钊）

- **启动回看**：回读AGENTS/全模式启动自检、错误与学习档案、当前PR/HEAD/CI、U31唯一契约、跨单元架构、单元蓝图、系统总览、PR #525演进稿和PR #534接手矩阵；未按旧摘要直接行动。main当前SHA为`81bea79b9d1616872724a246094394453a6aea93`。
- **蓝图口径纠偏**：主蓝图PR #532分支`docs/blueprint.md §48.7`为当前目标权威：两个不同合格独立业务职责单元正式触发＝基础特别推荐入口；不要求两个周期不同、不要求四周期齐全、不要求底层来源不同。四周期只作并行解释/评分支线；3+单元仅强化候选，须理由互补、市场接受度、事实质量/资金响应。已修正U31唯一契约早期§7.3、U31单元蓝图早期两周期旧条款，以及PR #525演进提案旧“2/4周期”门槛。历史记录保留，不覆盖。
- **身份/隐私代码候选**：矩阵读取器新增目录名=JSON内部`unit_id`严格核验、根/单元/文件符号链接拒绝、路径越界拒绝、缺失/错配ID拒绝；隐私排除复用`ci.snapshot.EXCLUDE_UNITS`，无法读取则fail-closed。决策适配器要求manifest的`private`必须是字面布尔`False`，缺失/非bool按UNKNOWN拒绝。新增6项回归测试。
- **精确代码/测试回执**：代码/测试HEAD `85288798982b7c14c8bf64a22970817c4fa98576`；U28 Run `53084757368` / Job `164382448966` SUCCESS，日志核对`expected_pr_head_sha`匹配，**3125 tests OK / 0 failures**，preflight通过；U27 notification-safety Run `53084757326` / Job `164382448691` SUCCESS。首轮失败仅为符号链接测试夹具断言过严，修正为“真实目录保留、别名拒绝”后通过。
- **文档/分支现状**：PR #532当前HEAD为文档提交`c7c16be999b2e2169e47dcae430000f3ad506886`，其后相对代码/测试HEAD只有文档提交；PR #525提案旧门槛已纠正，当前HEAD `b0b1ee363263d3d683e8cc02e53e114477fd4976`。PR #533仍Draft且与#532共享README/SYSTEM_OVERVIEW/authority index/blueprint；其§49仍写旧2/4周期门槛和资金最低门槛，与§48.7冲突，不得按现状合并。其README中U31只读例外说明已吸收进#532 README；其余重复/冲突内容不复制。
- **未完成/风险**：P0-01只完成身份/隐私第一轮；manifest仍由调用方传入，尚未在唯一入口接入`ci.governance_manifest.build_manifest()`，业务职责/公开schema资格仍待P0-02；未来U32+真实动态发现尚未端到端验收。PR #535基于旧#532 HEAD `fe3d1d9`，当前相对#532 HEAD落后7个提交，仍未获得单测回执；不擅自合并/吸收。PR #532 Freshness Run `53084757353` FAIL：PR事件base仍为`1c00bf1c`，当前main为`81bea79b`，head落后3个提交；未改运行锁、未force-push、未合并main。
- **状态边界**：代码已改 / 精确HEAD测试通过 / 文档已同步到候选分支；PR均未合并，main未改变；U31未注册、未调度、未部署、未自然运行、未生产验收。后续先完成P0-02权威业务资格与manifest schema，再做风险回执认证和唯一矩阵输出接线。

## 2027-01-01｜第一百三十三段：段 132 精确 HEAD CI 回执与决策卡（`U31_SEG132_CI_RECEIPT_001`，署名：混元英钊）

- **性质**：纯回执补记段，记录段 132 的精确 HEAD CI、并发决议合并与 Owner 决策卡；本段提交自身不冒充已验收，不新增代码/接口/守卫、不改恒值。
- **实现段精确 HEAD**：`4ec85fc9`（段 132 首次实现与文档同步）→ `60173a96`（并发正式推荐票口径 `STRONG_BOXES`、C08 取证升级与记录校正）→ `dcc5c957`（合并并发二-of-四分层决议）；`dcc5c957` 的 `unit-tests` / `notification-safety` 均 `success`，`Compare PR base and head with current main` 曾因并发 main 前移 `failure`，随后 HEAD `502c983f` 三项 **全部 SUCCESS**（`Compare PR base and head with current main` / `notification-safety` / `unit-tests`）。如实登记，不冒充每个 HEAD 全绿。
- **PR #525 精确 HEAD `91b0c6b6`**（4 files，Draft/Open、`mergeable=MERGEABLE`）：`Compare PR base and head with current main` Run `53079280307` **pass**；四份演进稿已同步 M-23 与 O53–O56（M-00–M-23 / O1–O56）。
- **云仓 `6a910ffe`**：注册准备件 / 权威件 / 10 项守卫 / 摘要已推送；`node --test data_interfaces/*.test.mjs` **26/0**、脱敏复核零命中。
- **Owner 决策卡**：#532 评论 `8271657952`，登记 M-23 的 12/12 独立选票核验、14 gate 注册准入证据链、并发口径同步与待 Owner 决策清单。
- **并发提交合并**：段 132 期间 #532 远端 10:46–10:59 +08 的 Owner 并发提交（正式推荐票 `STRONG_BOXES` 与观察票分离、二-of-四共振特别推荐分层、资金门槛措辞调整）与 #525 4 个并发提交均以 `ort` merge / fast-forward 同步、双方记录保留；main 并发前移至 `1c00bf1c`，两分支按祖先判定同步、behind 回 0。
- **状态分层**：独立选票可核验证 / 注册准入证据链 / 契约与记录同步 / 决策卡 / 精确 HEAD CI / 已合并 / 架构审查 / M-03 准入核销 / 四周期评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充；全绿不等于已合并、已注册、已调度、已部署、架构审查通过或综合评分启用；不写 main、不复活 #519 加权排序，四方接线待办维持契约第五节清单不变。

## 2027-01-01｜第一百三十二段：U31 独立选票可核验证与注册准入证据链（`U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_001` / `U31_REGISTRATION_READINESS_001`，M-23，署名：混元英钊）

- **触发与口径澄清**：Owner 10:48 +08「继续完成有31小单元。尽量让他验证通过注册并能。进行。独立选票。」+ 追加「**有31改U31**」＝本轮主体为 **U31 单元本身**，非「31 个小单元」整体；U01–U30 与未来单元仍各自独立研究/评分/出票。
- **最高优先级依据**：`docs/blueprint.md` §48.6（Owner 最新架构决议）明确 U31 是最终跨单元综合审核与特别推荐单元、只消费上游已发布输出、在自身命名空间独立评分，且「当前候选分支代码仍是无综合分只读矩阵原型……**不得把文档决议写成代码或生产完成**」；注册/调度/部署须经历史回放与样本外验证、架构审查后另行申请。
- **最大合规增量**：把「独立选票/不干预上游」做成 **12/12 机器可核验通过**，把注册准入 **14 个 gate 证据链闭合**；`adjudication=none`、`registration_verdict=not_adjudicated`、`registry_entry_created=False`、`scheduled=False`、`deployed=False`。**不注册 U31、不启用综合评分、不干预任何上游选票机制**。
- **主仓交付**：新增 `ci/u31_independent_ballot_registration_verification.py`（只读、零裁决、fail-open、零网络/零时钟、缺省 stdout 不写盘；`--matrix` 可选 U31 入口产物、`--registry` 可选云仓准备件；C01–C12 取证来自 `GOVERNANCE` / 入口 AST / 契约 / §48.6 文本）、`docs/U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_CONTRACT.md`（唯一契约）、`tests/test_u31_independent_ballot_registration_verification.py`（**16 项守卫**）。
- **实测（`runtime-data` `7b2ee568` 只读快照）**：`independent_ballot_verification_passed` 12/12、0 unknown、forbidden token hits=none；14 gates＝`evidence_observed 2`（G01 架构方向 / G02 只读原型与守卫）、`evidence_absent 4`（G03 M-00 到达 `10/30`、G11 registry / G12 调度 cron / G13 部署）、`declared_only_not_implemented 4`（G04 四周期 / G05 特别推荐 / G06 动态发现 / G07 U08 公共回执）、`not_observed 3`、`not_adjudicated 1`（G10 M-03）。重启条件 7 条逐项登记。
- **云仓交付**：`data_interfaces/u31_registration_readiness.json`（`U31_REGISTRATION_READINESS_001`，注册准备层只读登记）、`U31_REGISTRATION_READINESS_SYNC_20270101.md`（人读权威件）、`data_interfaces/u31-registration-readiness-guards.test.mjs`（10 项守卫，受既有 `data-interface-guards-ci.yml` 的 `paths: data_interfaces/**` 覆盖）、`docs/self_learning/2027-01-01-u31-registration-readiness-summary.md`。
- **红线与双负向**：M-00 / M-13 / 各原小单元与总框架红线不变；不写 main、不合并、不注册、不调度、不部署、不接线四方共享文件、不复活 #519、不启用综合评分、不落地凭据、不做真实 API 调用；不改 `registry.py` / `PLANNED` / `run_group` / cron / `units/*` / `core/*` / `runtime-data` / U31 入口与 `GOVERNANCE` 恒值 / `ticket_arrival` / `summary`。验证通过不等于已实现四周期评分、架构审查通过、注册/调度/部署或生产验收；`not_adjudicated` 也不等于代码未合入候选分支或验证失败。
- **验证**：16 项新守卫 + 46 项 U31 + 16 项 U13 + 16 项 U11 + 12 项适配守卫 OK；云仓 `node --test data_interfaces/*.test.mjs` **26/0**；唯一入口复跑 `items`/`summary` 与段 123/125/127/130 基线逐字节一致（并发 Owner 正式推荐票口径决议使 `ticket_arrival` 由 `11/30` → `10/30`，非本轮改动）；`governance_manifest` 仍 29 单元（U30/U31 均未注册）。
- **状态分层**：架构方向已确认 / 只读原型与守卫 / **独立选票可核验证 12/12** / **注册准入证据链 14 gates** / 契约与记录同步 / 精确 HEAD CI / 已合并 / 架构审查 / M-03 准入核销 / 四周期评分实现 / 特别推荐 / 动态单元发现 / U08 安全公共回执 / 历史回放与样本外验证 / registry 注册 / 调度组与 cron / 部署 / 自然运行回执 / 真实行情验收 / 生产验收 **互不冒充**。

## 2027-01-01｜第一百三十一段：段 130 精确 HEAD CI 全绿回执与决策卡（`U13_FUSION_VIEW_ENVELOPE_ADAPTER_SEG130_CI_GREEN_001`，署名：混元英钊）

- **性质**：纯回执补记段，记录**段 130 精确 HEAD** 的 CI 全绿、并发架构决议合并与 Owner 决策卡评论；本段提交自身不冒充已验收，不新增代码、不新增接口、不改红线、不改口径。
- **PR #532 精确 HEAD `27c2f131`**（Draft/Open、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`）：`Compare PR base and head with current main` Run `53077392777` **pass**；`notification-safety` Run `53077392797` **pass**；`unit-tests` Run `53077392697` **pass**——**三项全绿**。本地 46 项 U31 + 16 项 U13 + 16 项 U11 + 12 项适配守卫 OK、全量 **3062 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2，唯一入口复跑与段 123/125/127 基线逐字节一致；云仓 `node --test data_interfaces/*.test.mjs` **16/0**。**全绿不等于已合并、已注册、已调度、已部署、云端 workflow 已运行、真实 API 数据已入池或架构审查通过**。
- **PR #525 精确 HEAD `414f606d`**（4 files，Draft/Open）：`Compare PR base and head with current main` Run `53077639268` **pass**；四份候选稿已同步 M-21/M-22 索引与 O45–O52 已核销优化，索引范围更新为 `M-00–M-22` / `O1–O52`。期间一次 freshness fail 由并发 main 前移 `09bbc60e` 导致 behind=1，按 `REPOSITORY_FRESHNESS_AND_STALE_BASE_001` 祖先判定以 `ort` merge 同步、behind 回 0 后恢复 pass，不 rebase、不 force push、不改 PR base。云仓 `ai-cloud-workstation` 分支 HEAD **`f023b97e`**，含 `API_MCP_READONLY_PROBE_PIT_GATE_AND_DISCRETION_RECEIPT_20270101.md`、`data_interfaces/PIT_INGESTION_GATE.md`、`verification_receipts/connector_readonly_probe_20270101.json`、`verification_receipt-guards.test.mjs`、`.github/workflows/data-interface-guards-ci.yml` 与摘要；候选未合并，不替代主仓权威进度。
- **Owner 决策卡评论**：#532 新增评论 `8271393443`，登记段 130 的 M-21 通用信封适配与多实例并列实测、M-22 三项授权核销、12 项 Owner 决策逐项核销清单、并发架构决议合并与段号顺延、验收、同步清单与后续边界。
- **并发提交合并**：#532 远端 12 个并发提交（10:27–10:40 +08，`2118df5c`…`bb203626`，含 §48.6「U31 最终综合审核与特别推荐职责定案」与动态输入范围措辞调整）与 #525 远端 4 个并发提交（`92be6df1`…`019bbe03`）均以 `ort` merge 合并、双方记录全部保留；一次 GitHub 502 网关错误经重试后推送成功，不影响结论。远端决议占用「第一百二十九段」，本轮顺延为**第一百三十段**。
- **状态分层**：开关已开且已核验 / 资料清单层 / 数据接口层 / 接口守卫 / 守卫纳入 workflow 文件 / 首次真实只读核查 / 核查回执 / PIT 准入口径 / 主仓与云仓记录 / 决策卡 / 精确 HEAD CI 全绿已完成；核查结果入池 / 权威 PIT 数据具备 / 云端 workflow 运行 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收以及第二次真实 API 调用均未发生，互不冒充。双负向：`enabled=true` + `connected` 不等于已实测调用或已接线，单次调用成功不等于全量能力已验收，`query_timestamp` 不等于 PIT 时间戳，核查结果不入池不等于核查失败，守卫纳入 workflow 文件不等于云端已运行，CI 全绿不等于已合并或架构审查通过。

## 2027-01-01｜第一百三十段：U13 通用信封适配、多实例并列实测与全权授权核销（`U13_FUSION_VIEW_ENVELOPE_ADAPTER_001` / `CONNECTOR_READONLY_PROBE_001`，M-21 + M-22，署名：混元英钊）

- **触发与授权**：Owner 10:31 +08「继续优化推进」，10:32 +08「仍待你决策：是否允许用某连接器做只读核查（数据域/日期/频控配额）、核查结果能否入事实池并确立 PIT 口径、是否扩展新单元实例、是否把接口守卫纳入云仓 workflow，以及原有 Owner 决策项①–⑧。**以上只要是框架需要，验证没问题的，你全权处理！**」；叠加 08:51 +08 全权决定授权、09:34 +08「同步优化升级式升级」与 M-18 六步纪律、08:47 +08 M-00 唯一红线、M-13 GPT 设置溯源。本段按「框架需要且验证没问题」自主核销，涉及到达条件未满足 / main 权威母版 / 合并部署 / 综合评分启用 / 架构审查的项逐项给出理由、不冒充核销。
- **四步对账实时回读**：① PROGRESS 顶部＝段 128（段 127 精确 HEAD CI 全绿回执，`cbf6146f`）；② 大蓝图＝PR #525 四份候选稿（`92b77898`、Draft/Open），main 权威母版 `docs/blueprint.md` §48.5 已登记段 127 续节；③ 关键词命中 `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md` §五 实例索引、`ci/u31_resonance_evidence_matrix.py` 的 `FUSION_VIEW_KIND` / `_view_redline_ok` / `_fusion_view_map`、`ci/u13_fund_attitude_fusion_view.py`、`ci/u11_theme_heat_fusion_view.py`、云仓 `data_interfaces/api_mcp_connectors.json` / `API_MCP_DATA_INTERFACE_REGISTRY_20270101.md`；④ 唯一入口复跑同 `7b2ee568` 快照与段 123/125/127 基线逐字节一致（24 单元 → 127 行、`11/30`、`review_eligible=False`、缺省 `fusion_views.state=not_provided`）。
- **发现的真实框架缺口（M-21）**：通用契约 §五 声明 U13 实例「亦可走 `--fusion-view u13=...`」，但段 121 前序实例缺 `view_kind` / `unit_prefix` 信封，实测被通用通道 bounded `view_kind_mismatch`——**契约声明与实现不一致**。按「叠加式、不改写前序实例」新增仅主仓 `ci/u13_fund_fusion_view_envelope_adapter.py`（`U13_FUSION_VIEW_ENVELOPE_ADAPTER_001`）：只读补齐 §三 信封键，`items`/`summary`/`inputs`/`limitations`/`data_date`/`tool`/`rule_id`/`status` **逐字段不变**；不改 U13 脚本/契约、不改 U31 入口 / `GOVERNANCE` 恒值、不重算资金态度、不改任何单元选票。新增 `tests/test_u13_fund_fusion_view_envelope_adapter.py` **12 项守卫**（静态红线、内容不变、新增键白名单、U31 `_view_redline_ok`/`_fusion_view_map` 交叉验证、原视图 bounded、并列证据按 `unit_prefix` 分组且二次过滤评分语义键、bounded 拒绝 fail-open、CLI 两态）。
- **多实例并列实测（M-21，同快照）**：双通用通道 `--fusion-view u11=... --fusion-view u13=<适配后>` → 两条 `observed`（127 / 87 行）、`matched_item_rows=65`、`summary` 与 `ticket_arrival` 逐字节一致、`items` 其它字段变化 **0 行**、127 行均获按 `u11`/`u13` 分组的 `fusion_evidence`；再加 `--fund-fusion` 三通道并用 → `fusion_views` 与双通道**完全一致**，`items` 差异精确定位为 `fund_support.fusion` 127 行（段 121 专用兼容通道自有效果），`summary`/`ticket_arrival`/`governance` 一致、无评分语义键。**两条通道互不干扰由声明变为可核事实**；原始段 121 视图仍由 `--fund-fusion` 消费，通用通道 bounded 拒绝不构成单元故障。
- **首次真实只读核查（M-22，授权核销 ①）**：`neodata` 的 `mcp__plugin_neodata_neodata__trade_calendar`（`code=SH`、20261228–20270103、`limit=30`，无凭据）成功，trace_id `b849a635a79b6a2cbdf13f44824fc730`、查询时间戳 `Fri Jan 01 10:33:39 CST 2027`、cost 3、version 1.0、7 条日期；回执云仓 `data_interfaces/verification_receipts/connector_readonly_probe_20270101.json`（`CONNECTOR_READONLY_PROBE_001`）。数据域＝交易日历（非个股行情/财务/公告/资金流）；12-28/29/30/31 开市、01-01/02/03 元旦休市（SH、GMT+8）；单次成功、无配额/限流错误，**不推断**配额上限或长期可用性。框架价值＝确认快照基准日 2026-12-31 为交易日、确认本轮工作日 2027-01-01 休市，故本轮全部工作属**非交易日的候选分支资料与验收**，不构成自然运行或生产回执。`trade_calendar` 未列于段 127 注册表 neodata 条目示例清单，正与 `tool_catalog_is_complete=False` 声明一致，只补证、**不改写段 127 权威件**。
- **事实池准入与 PIT 口径（M-22，授权核销 ②）**：云仓 `data_interfaces/PIT_INGESTION_GATE.md` 确立**准入六条**（时间戳须为 `publish_time`/`effective_date`/`pit_as_of` 而非 `query_timestamp`；PIT 可复现且 UNKNOWN 不补零；数据域对位重启条件 ④ 权威缺口；不污染 127 行基线；只写候选分支隔离目录且经守卫；复核后才可升格 `pit_eligible_claim`）。**本次判定不入池**（`not_ingested_pit_not_eligible`、`fact_pool_ingestion=not_performed`、`pit_eligible_claim=false`、`source_timestamp_state=missing`）：返回只有**查询时间戳**，交易日历属市场日历元数据、无个股 PIT 复现语义，准入第 1/2/3 条不满足。按「验证没问题的才做」，核查成功 ≠ 结果可入池；未写 `data/shared_pool/facts`、未写 `runtime-data`、未改 U31 入口 127 行基线、未动 `ticket_arrival` 与任何单元选票。
- **接口守卫纳入云仓 workflow（M-22，授权核销 ④）**：云仓 `.github/workflows/data-interface-guards-ci.yml`（`pull_request` 到 main、paths `data_interfaces/**` 与 workflow 自身、`workflow_dispatch`、`permissions: contents: read`、`node --test data_interfaces/*.test.mjs`）；本地按同一命令实跑 **16 tests / 16 pass / 0 fail**（段 127 的 8 项 + 本段 `verification-receipt-guards.test.mjs` 8 项）。期间修正一处歧义：回执顶层 `authorization` 键被凭据形状守卫误判，改名为 `owner_grant`（授权依据），不放宽守卫且保持零凭据形状键。`ci_wiring.status=file_added_to_candidate_branch`、`cloud_run_observed=false`——云端触发需 PR 到 main 或手工 dispatch，本轮不写 main、不合并、不手工触发，**不声称云端已运行**；workflow 只跑只读资料守卫，无凭据/cron/部署步骤，不是 U31 注册/调度/部署。
- **Owner 决策项全权核销清单（M-22）**：**已核销**＝① 只读核查（首次真实调用成功并落回执）、② PIT 准入口径（入池按验证判定为不做）、③ 新单元实例常设授权（本轮不新开，因 U13 资金与 U11 题材两实例已可经同一通用通道并列消费，余额属**权威数据缺口**而非单元融合缺口）、④ 接口守卫纳入 workflow。**不核销并给出理由**＝审核时点/cron（`11/30` 且今日休市，无生产调度证据）、main 母版/SYS-01（红线与架构审查，非验证可覆盖）、#519 处置（Review 否决加权排序，需 Owner 明确）、U31 独立实现/M-03 准入（M-00 到达条件未满足、准入四步未完成）、59-B 升格（无 `checkpoint_ready` 与 59-C 上界 >0 新证据）、`STRONG_BOXES` 收紧（影响 `ticket_arrival` 观测口径，无通过验证的必要）、默认启用 `--fund-fusion`/`--fusion-view`（会改变基线）；权威 PIT/成分映射仅**口径部分核销**、数据具备不核销。完整 12 行清单见云仓权威件 `API_MCP_READONLY_PROBE_PIT_GATE_AND_DISCRETION_RECEIPT_20270101.md` §五。
- **验收**：主仓新增 12 项适配守卫，46 项 U31 + 16 项 U13 + 16 项 U11 + 12 项适配守卫 OK；全量 `python3 -m unittest discover -s tests` **3062 tests OK / 0 failures**；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29/0/2；云仓 `node --test data_interfaces/*.test.mjs` **16/0**；唯一入口缺省输出与段 123/125/127 基线逐字节一致。本地验收不冒充精确 HEAD CI，回执另段补记。
- **同步**：大蓝图 §48.5 段 130 续节、通用契约 §五 信封适配补记、U31 唯一契约 §六⑩与 §七补记、`docs/deployment.md` 第二十二节、优化报告 `docs/audit/2027-01-01-u31-m21-m22-envelope-adapter-and-readonly-probe-check-and-plan.md`、自我学习箱 `docs/self_learning/2027-01-01-u31-m21-m22-envelope-adapter-and-discretion.md`、云仓权威件 / PIT 准入口径 / 核查回执 / workflow / 守卫 / 摘要、PR #525 §9 的 M-21/M-22 与 O45–O52、#532 决策卡。**不新增 U31 入口参数、不新增字段、不改 `GOVERNANCE` 恒值、不改 46 项 U31 守卫、不改四方接线待办**。
- **并发合并与段号顺延（段 130 补记，署名：混元英钊）**：本段推送时回读到 #532 远端 8 个并发提交（10:27–10:35 +08，`2118df5c`…`c7a0c6eb`，Owner 最新架构决议「U31 最终综合审核与特别推荐职责定案」，含 §48.6 续节、契约第七节与 `docs/audit/2027-01-01-u31-final-special-recommendation-architecture-resolution.md`），按 `ort` merge 合并、**双方记录全部保留**，不 rebase、不 force push、不改写远端决议。该决议为 Owner 最新明确口径、优先级最高：U31 最终目标可在自身命名空间做四周期 100 分制综合评分、排序与特别推荐，动态纳入所有已注册合格单元（不再固定 U01–U30）、U08 隐私排除、UNKNOWN 不补零、不复活 #519 旧加权排序、不得干预任何上游评分/出票/调度，并须经历史回放与样本外验证、架构审查后才另行申请注册/调度/部署；**当前候选分支代码仍是无综合分只读矩阵原型，文档决议不等于代码或生产完成**。远端决议已占用「第一百二十九段」（追加于 PROGRESS 末尾），本轮段号顺延为**第一百三十段**，M-21/M-22 标记与各规则 ID 不变；本段所有「不启用综合评分」表述均指**本轮工作边界与当前原型阶段**，不构成对 §48.6 最终目标的否定。
- **状态分层**：开关已开 / 账号已连接 / 资料清单层 / 数据接口层 / 接口守卫 / 守卫纳入 workflow 文件 / 首次真实只读核查 / 核查回执 / PIT 准入口径 / 核查结果入池 / 权威 PIT 数据具备 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。双负向：单次调用成功不等于全量能力或长期可用性已验收；`query_timestamp` 不等于 PIT 时间戳，核查结果不入池不等于核查失败；守卫纳入 workflow 文件不等于云端已运行或已被 CI 调度；「2026-12-31 开市」不等于本轮在真实交易日运行过 U31；授权核销清单的「不核销」不等于该决策项被否决，只是当前缺验证条件或属红线范围。**三条红线（M-00 / M-13 / 各原小单元与总框架红线）不变**，不写 main、不合并、不注册、不调度、不部署、不接线四方共享文件、不复活 #519 加权排序、不启用综合评分、不做第二次真实 API 调用。

## 2027-01-01｜第一百二十八段：段 127 精确 HEAD CI 全绿回执与决策卡（`API_MCP_DATA_INTERFACE_SEG127_CI_GREEN_001`，署名：混元英钊）

- **性质**：纯回执补记段，记录**段 127 精确 HEAD** 的 CI 全绿、云仓接口层交付与 Owner 决策卡评论；本段提交自身不冒充已验收，不新增代码、不新增接口、不改红线、不改口径。
- **PR #532 精确 HEAD `88acb560`**（Draft/Open、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`）：`Compare PR base and head with current main` Run `53075242935` **pass**；`notification-safety` Run `53075242890` **pass**；`unit-tests` Run `53075242846` **pass**——**三项全绿**。本地 46 项 U31 + 16 项 U13 + 16 项 U11 守卫 OK、全量 **3050 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2，且唯一入口复跑与段 123/125 基线逐字节一致；云仓 `node --test data_interfaces/registry-guards.test.mjs` **8/0**。**全绿不等于已合并、已注册、已调度、已部署或架构审查通过，也不等于云仓接口守卫已纳入既有 workflow**。
- **PR #525 精确 HEAD `92b77898`**（4 files，Draft/Open）：`Compare PR base and head with current main` Run `53075296470` **pass**；四份候选稿已同步 M-20 索引与 O41–O44 已核销优化。云仓 `ai-cloud-workstation` 分支 `docs/owner-u31-redline-optimization-marks-20270101` HEAD **`e38c3558`**，含 `API_MCP_DATA_INTERFACE_REGISTRY_20270101.md`、`data_interfaces/`（README / `api_mcp_connectors.json` / `registry-guards.test.mjs`）与摘要；候选未合并，不替代主仓权威进度。
- **Owner 决策卡评论**：#532 新增评论 `8271042068`，登记段 127 的开关核验四层结论、云仓接口层交付、边界、三条红线、验收、同步清单与后续可核销清单。
- **并发 main 前移**：本轮开工 main `8d37f333` 之后已并发前移至 `79845be7`（`reports` 自动产出，仅 `reports/notifications/outbox/.worker.lock`）；#532 与 #525 各以 `ort` merge 同步，behind 均回 0，不 rebase、不 force push、不改 PR base。开工基线数值属历史事实，不改写。
- **状态分层**：开关已开且已核验 / 资料清单层已同步 / 数据接口层已登记 / 接口守卫已验收 / 主仓与云仓记录已同步 / 决策卡评论 / **精确 HEAD CI 全绿（3 pass）** 已完成；只读核查授权 / 事实入池 / 已接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收，以及**用任一连接器做真实 API 调用或把本层守卫纳入云仓既有 workflow** 均未发生，互不冒充。双负向：`enabled=true` + `connected` 不等于已实测调用或已被接线，接口登记不等于已获核查授权或事实入池，接口守卫通过不等于已被云仓 CI 调度，CI 全绿不等于已合并或架构审查通过。

## 2027-01-01 10:17 +08｜第一百二十七段：连接器开关核验与云仓数据接口层同步（`API_MCP_DATA_INTERFACE_REGISTRY_001` / M-20，署名：混元英钊）

- **触发与授权**：Owner 10:17 +08「继续优化推进」「继续同步到云仓数据接口！（刚刚做的连接器之前没点开启开关是不是没同步？）」；叠加 08:51 +08 全权决定授权、09:34 +08「同步优化升级式升级」与 M-18 通用契约六步纪律、M-19 资料清单层。本段是**开关状态核验 + 云仓数据接口层资料同步**，不新增主仓代码/接口/守卫、不改 `GOVERNANCE` 恒值、不改红线与口径、不接线/注册/调度/部署。
- **四步对账实时回读**：① PROGRESS 顶部＝段 126（段 125 精确 HEAD CI 全绿回执）；② 大蓝图＝PR #525 四份候选稿（head `8b249007`、4 files、Draft/Open），main 权威母版 `docs/blueprint.md` §48.5 已登记段 125 续节；③ 关键词命中云仓 `API_MCP_CONNECTOR_SYNC_20270101.md` §二/§三、`cloud-vault/openapi/gpt-task-agent.yaml`、`cloud-vault/MCP_COMPATIBILITY.md`、`shared_pool/README.md`（`MULTI_AI_SHARED_POOL_CLOUD_001`）、`governance/task-index-sources.json`、`CREDENTIAL_AND_PROVIDER_INTEGRATION_AUDIT_20261221.md` / `TOOL_INTEGRATION_GUIDE.md`；④ 唯一入口复跑同 `7b2ee568` 快照与段 123/125 基线一致（24 单元 → 127 行 / 45 候选 / `11/30` / `review_eligible=False` / `fusion_views.state=not_provided`），本段不改变入口任何输出。
- **开关核验结论（直接回答 Owner 疑问）**：**开关是开的，资料清单也同步了；没同步的是「数据接口层」**。`mcp__sandbox_proxy__list_installed_plugins` 实时回读 10 组 `enabled=true`、各 1 个 `hasMCP=true` / `status=connected` 的连接器；`installed_plugins.json` 中 10 个 connector 插件齐全；本地插件配置无任何 `enabled=false` / `disabled=true` 项 → `disabled_or_unconnected=0`。段 125 已完成资料清单层（人读权威件 + 摘要），**缺的是机器可读的接口登记条目**；按六步纪律补齐第④层，不改写段 125 任何结论。
- **优化标记 M-20｜云仓数据接口层同步**：云仓新增 `data_interfaces/README.md`（接口层契约：字段规范、`governance` 恒值、与既有 6 份接口文档关系、红线、验收与复核）、`data_interfaces/api_mcp_connectors.json`（`schema_version=1`、`registry_id=API_MCP_DATA_INTERFACE_REGISTRY_001`、`layer=cloud_vault_data_interface_read_only`、`activation_switch_check`＝10/10 开启且 0 缺失、`governance` 恒值、**10 条 `interfaces`**）、`data_interfaces/registry-guards.test.mjs`（**8 项守卫**）；人读权威件 `API_MCP_DATA_INTERFACE_REGISTRY_20270101.md` 与摘要 `docs/self_learning/2027-01-01-api-mcp-data-interface-sync-summary.md`（5 条困难×解决思路×解决办法×防复发）。
- **接口条目结构**：每条含身份（connector_id / plugin_id / display_name / mcp_server / version）、开关与账号恒值、UTC/+08 双时间、能力域、工具族示例（`tool_catalog_is_complete=False`）、概念性 `invocation_route`（**不含凭据、Header 值或内部代理地址**）、`u31_gap_mapping`（仅 ①②③ 标签）、`credential_ref=platform_managed_none_in_vault`、`read_only=True` 与 `is_gate`/`registered`/`scheduled`/`deployed`=`False`、`verified_at`。顶层 `governance` 与 U31 口径同构（`composite_score`/`weighted_sum`/`ranking`/`vote`/`writes_upstream`/`writes_runtime`/`registry_entry_created`/`scheduled`/`deployed`/`pit_eligible_claim`=`False`，`non_gate`/`fail_open`/`not_a_u31_prerequisite`/`does_not_change_unit_selection`/`does_not_wire_four_way_shared_files`/`does_not_change_governance_constants`=`True`，`adjudication=none`、`ordering=connector_id_lexicographic_stable_not_ranking`）。`finenter`→`mcp-server-brm`、`ifind-mcp`→`iFinD-MCP` 路由差异照实登记。
- **边界**：`cloud-vault/openapi/gpt-task-agent.yaml` 协议与 paths 不变、`MCP_COMPATIBILITY.md`「MCP endpoint 未实现」结论不变、`shared_pool/README.md` 不写 `recommendations.jsonl` / `daily_feedback/index.jsonl`、`governance/task-index-sources.json` 不新增源且 `automatic_dispatch=false` 不变；沿用「不落地明文凭据」与账户/客户端/任务三层分离原则。`u31_gap_mapping` 只作能力标签映射，**不等于已授权、已核查、已入池、已接线或权威数据已具备**；接口守卫当前**未纳入云仓既有 workflow、未调度**。
- **三条红线核对**：M-00 / M-13 / 各原小单元自身红线与总框架红线均不变；不落地凭据、不做真实 API 调用/配额探测、不改主仓 U31 入口与守卫、不改 `GOVERNANCE` 恒值、不接线四方共享文件、不改 `runtime-data`、不写 main、不合并、不注册、不调度、不部署、不复活 #519 加权排序、不把接口登记变成 U31 前置条件或评分输入。
- **一览表、记录、接口与合并状态同步**：`PROGRESS.md` 本段；`docs/blueprint.md` §48.5 段 127 续节（M-20 索引）；U31 唯一契约 §六⑧补记（云仓数据接口注册表同为只读资料登记、不构成接口接线或核查授权）与 §七补记；`docs/deployment.md` 第二十二节补记；优化报告 `docs/audit/2027-01-01-u31-m20-api-mcp-data-interface-sync-check-and-plan.md`；自我学习箱 `docs/self_learning/2027-01-01-u31-m20-api-mcp-data-interface-sync.md`；云仓权威件/契约/注册表/守卫/摘要；PR #525 演进稿 §9 新增 M-20 索引行与 O41–O44 已核销优化；#532 Owner 决策卡评论。**不新增主仓接口、不新增调度入口**，四方规则接线待办维持契约第五节清单不变。
- **验证**：云仓 `node --test data_interfaces/registry-guards.test.mjs` **8 tests / 0 fail**（10 条与字典序、开关恒值、递归键名无凭据形状、`governance` 恒值、描述性行与缺口白名单、与段 125 权威件 10 个 `connector_id` 一致）；主仓侧纯文档段，46 项 U31 + 16 项 U13 + 16 项 U11 守卫、**3050 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2 基线不变，唯一入口输出与段 123/125 基线逐字节一致。精确 HEAD CI 回执另段补记，本地验收不冒充 CI。
- **后续可核销清单（须 Owner 决策或权威数据）**：① 是否允许用某一连接器做只读核查（数据域、日期、频控与配额边界）；② 核查结果能否作为已发布事实进入事实池并确立 PIT/时间戳口径；③ 是否据通用契约六步纪律扩展到新单元实例；④ **是否把本层守卫纳入云仓既有 workflow**（当前未纳入、未调度）；⑤ 原 Owner 决策项①–⑧ 全部不变。
- **层级**：开关已开且已核验 / 资料清单层已同步 / 数据接口层已登记 / 接口守卫已验收 / 主仓与云仓记录已同步 / 决策卡 / 精确 HEAD CI / 只读核查授权 / 事实入池 / 已接线 / 已注册 / 已调度 / 已部署 / 已被 U31 消费 / 生产验收互不冒充；**双负向**：`enabled=true` + `connected` 不等于已实测调用、数据可用/配额充足/具备 PIT 时间戳或已被 U31 与任何单元接线；接口条目与缺口标签不等于权威成分映射/消息发布时间/真实 PIT K 线已具备、M-00 到达条件已满足或综合评分已实现；未把凭据写入云仓不等于凭据不存在或连接失效；本层存在不等于 `MCP_COMPATIBILITY.md` 端点已实现或 `gpt-task-agent.yaml` 协议已变更；接口守卫通过不等于云仓现有 workflow 已运行该守卫或该层已被 CI 调度。

## 2027-01-01｜第一百二十六段：段 125 精确 HEAD CI 全绿回执与决策卡（`API_MCP_CONNECTOR_SYNC_SEG125_CI_GREEN_001`，署名：混元英钊）

- **性质**：纯回执补记段，记录**段 125 精确 HEAD** 的 CI 全绿、云仓同步件与 Owner 决策卡评论；本段提交自身不冒充已验收，不新增代码、不新增接口、不改红线、不改口径。
- **PR #532 精确 HEAD `85f6f12f`**（Draft/Open、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`）：`Compare PR base and head with current main` Run `53074083136` **pass**；`notification-safety` Run `53074083160` **pass**；`unit-tests` Run `53074083130` **pass**——**三项全绿**。本地 46 项 U31 + 16 项 U13 + 16 项 U11 守卫 OK、全量 **3050 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2，且唯一入口复跑与段 123 基线逐字节一致。**全绿不等于已合并、已注册、已调度、已部署或架构审查通过**。
- **PR #525 精确 HEAD `8b249007`**（4 files，Draft/Open）：`Compare PR base and head with current main` Run `53074169600` **pass**；四份候选稿已同步 M-19 索引与 O37–O40 已核销优化。云仓 `ai-cloud-workstation` 分支 `docs/owner-u31-redline-optimization-marks-20270101` HEAD **`a1545793`**，含权威件 `API_MCP_CONNECTOR_SYNC_20270101.md` 与摘要 `docs/self_learning/2027-01-01-connected-api-mcp-connector-sync-summary.md`；候选未合并，不替代主仓权威进度。
- **Owner 决策卡评论**：#532 新增评论 `8270872996`，登记段 125 的指令核验、10 个连接器、云仓权威件与凭据安全边界、能力映射边界、三条红线、验收、同步清单与后续可核销清单。
- **并发 main 前移**：本轮开工 main `3b10c8ea` 之后已并发前移至 `8d37f333`（`reports` 自动产出，仅 `reports/notifications/outbox/.worker.lock`）；#532 与 #525 各以 `ort` merge 同步，behind 均回 0，不 rebase、不 force push、不改 PR base。开工基线数值属历史事实，不改写。
- **状态分层**：只读核查 / 云仓清单 / 云仓摘要 / 主仓进度与大蓝图 / 契约与 deployment / 学习箱与报告 / PR #525 索引 / 决策卡评论 / **精确 HEAD CI 全绿（3 pass）** 已完成；已合并 / 四方接线执行 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收以及**用任一连接器做只读核查或事实入池**均未发生，互不冒充。双负向：`status=connected` 不等于已实测调用或已被接线，能力映射不等于权威数据已具备或评分已启用，CI 全绿不等于已合并或架构审查通过。

## 2027-01-01 10:07 +08｜第一百二十五段：刚连接的 API / MCP 连接器同步到云仓（`API_MCP_CONNECTOR_SYNC_20270101` / M-19，署名：混元英钊）

- **触发与授权**：Owner 10:07 +08「继续优化推进」「把刚刚连接的API MPC同步到云仓内」；叠加 08:51 +08 全权决定授权、09:34 +08「同步优化升级式升级」与 M-18 通用契约六步纪律。「MPC」按上下文核验为 **MCP（Model Context Protocol）连接器**，「刚刚连接」核验为本会话 09:45–10:07 +08 完成安装且 `status=connected` 的 **10 个金融数据类连接器插件**。本段是**纯资料同步段**，不新增代码、不新增接口、不新增守卫、不改任何 `GOVERNANCE` 恒值、不改红线与口径、不接线/注册/调度/部署。
- **四步对账实时回读**：① PROGRESS 顶部＝段 124（段 123 精确 HEAD CI 全绿回执）；② 大蓝图＝PR #525 四份候选稿（head `9d065201`、4 files、Draft/Open），main 权威母版 `docs/blueprint.md` §48.5 已登记段 123 续节；③ 关键词命中 `CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md` §二 六步纪律、U31 唯一契约 §六重启条件④（权威成分映射/消息发布时间/真实 PIT K 线具备后才可增强对应维度）、deployment 第二十二节、云仓既有 `CREDENTIAL_AND_PROVIDER_INTEGRATION_AUDIT_20261221.md` / `TOOL_INTEGRATION_GUIDE.md` / `cloud-vault/MCP_COMPATIBILITY.md` / `ASHARE_SHARED_DATA_POOL_ASHAREAPI_CONNECTOR_UPDATE_20261221.md`；④ 唯一入口复跑同 `7b2ee568` 快照与段 123 基线一致（24 单元 → 127 行 / 45 候选 / `11/30` / `review_eligible=False` / `fusion_views.state=not_provided`），本段不改变入口任何输出。
- **核验链**：`mcp__sandbox_proxy__list_installed_plugins` 实时回读 10 组 `enabled=true` / `hasMCP=true` / `status=connected`；`/root/.codebuddy/plugins/installed_plugins.json` 的 `installedAt` 落在 `2027-01-01T01:45:39Z`–`02:07:03Z`（＝09:45:39–10:07:03 +08）；各插件 `plugin.json` / `.mcp.json` / `SKILL.md` 提供 name、version、server 名与能力域。`finenter`→`mcp-server-brm`、`ifind-mcp`→`iFinD-MCP` 为 server 名差异，只影响路由、不影响连接状态。
- **优化标记 M-19｜连接器能力资料同步（云仓权威件）**：新增 `ai-cloud-workstation/API_MCP_CONNECTOR_SYNC_20270101.md`，登记安全边界（**不落地任何 API Key / Token / OAuth 凭据 / Header 值 / 内部代理地址**，凭据由平台连接器托管）、核验来源与 UTC/+08 双时间口径、10 个连接器清单（`neodata` / `wind-finance` / `mx-ds-mcp` / `finenter` / `ai-hive` / `caihui-mcp` / `kuaicha-search` / `morningstar` / `ifind-mcp` / `dzh-mcp`）、能力域与会话可见工具族示例（**非全集、非排名、非评分**）、能力分组、与段 123 后续清单的**仅能力映射**、会话内建 3 个 MCP server（`knowledge-search` / `scheduler-assistant` / `space-library`，属会话基础设施、不属本次同步对象）的区分、与 4 份既有云仓文档的关系索引、红线与状态分层、双负向与复核方式；配套云仓摘要 `docs/self_learning/2027-01-01-connected-api-mcp-connector-sync-summary.md`（5 条困难×解决思路×解决办法×防复发）。
- **能力映射与边界**：① 成分映射/板块资金恢复、② 公告媒体真实发布时间、③ 真实 PIT K 线、⑥ 其余单元按六步纪律扩展，分别对应上述连接器的指数板块/公告新闻舆情/行情 K 线/消息面与技术形态能力域；**只作为可核查能力登记，不等于已取得权威数据、已实测调用、已接入 `runtime-data`、已扩展新单元实例或已授权生产调用**。④ 59-B 升格、⑤ 默认启用 `--fusion-view`/`--fund-fusion`、⑦ Owner 决策项①–⑧ 无对应授权，纯 Owner 决策，不由连接能力推导。沿用 `source_timestamp_state=missing` / `pit_eligible_claim=False` / `knowledge_mode=public_history_reconstruction` 纪律；不改变 `cloud-vault/MCP_COMPATIBILITY.md`「MCP endpoint 未实现」结论。
- **三条红线核对**：M-00（只在**接到**前 30 个小单元已发布推荐票之后做综合评分、不控制/参与其他独立单元自我选票机制）＋ M-13（每个单元独立、互相协同、互不干扰；综合层只消费已产出结果、不反向成为前置门槛）＋ 各原小单元自身红线与总框架红线（12-06 / v3.4、#519 Review、§47.2/§47.4）**均不变**；不写 main、不合并、不注册、不调度、不部署、不接线四方共享文件、不复活 #519 加权排序、不把连接器能力变成 U31 前置条件或评分输入。
- **一览表、记录、接口与合并状态同步**：`PROGRESS.md` 本段；`docs/blueprint.md` §48.5 段 125 续节（M-19 索引）；U31 唯一契约 §六重启条件新增⑧（云仓连接器清单只作能力资料、任何接线/生产调用/新实例扩展须 Owner 决策）与 §七段 125 补记；`docs/deployment.md` 第二十二节补记；优化报告 `docs/audit/2027-01-01-u31-m19-api-mcp-connector-sync-check-and-plan.md`；自我学习箱 `docs/self_learning/2027-01-01-u31-m19-api-mcp-connector-sync.md`；云仓权威件与摘要；PR #525 演进稿 §9 新增 M-19 索引行与 O37–O40 已核销优化；#532 Owner 决策卡评论。**不新增接口、不新增调度入口**，四方规则接线待办维持契约第五节清单不变；不修改任何 `units/u*.py` / `core/*` / `registry.py` / `ci/run_group.py` / `ci/schedule_registry.py` / cron / `runtime-data` / `ci/u31_resonance_evidence_matrix.py` / 守卫文件。
- **验证**：纯文档段，U31 46 项 / U13 16 项 / U11 16 项守卫与全量 **3050 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2 基线不受影响（本段复验一次）；唯一入口输出与段 123 基线逐字节一致。精确 HEAD CI 回执另段补记，本地验收不冒充 CI。
- **后续可核销清单（须 Owner 决策或权威数据）**：① 是否允许用某一连接器做只读核查（数据域、日期、频控与配额边界）；② 核查结果能否作为已发布事实进入 `data/shared_pool/facts` 及 PIT/时间戳口径；③ 是否据通用契约六步纪律扩展到新单元实例；④ 原 Owner 决策项①–⑧ 全部不变（审核时点/cron、main 母版/SYS-01、#519 处置、U31 独立实现/M-03 准入、59-B 升格、权威 PIT/成分映射、`STRONG_BOXES` 口径、默认启用 `--fusion-view`）。
- **层级**：只读核验 / 云仓清单 / 云仓摘要 / 主仓进度与大蓝图 / 契约与 deployment / 自我学习箱与优化报告 / PR #525 索引 / 决策卡 / 精确 HEAD CI / 已合并 / 已注册 / 已调度 / 已部署 / 已被 U31 消费 / 生产验收互不冒充；**双负向**：`status=connected` 不等于已实测调用、数据可用/配额充足/具备 PIT 时间戳或已被 U31 与任何单元接线；能力映射不等于已取得权威成分映射、消息发布时间或真实 PIT K 线，也不等于 M-00 到达条件已满足、U31 已启用评分或综合评分已实现；未把凭据写入云仓不等于凭据不存在或连接失效；`MCP_COMPATIBILITY.md` 端点未实现结论不因本段改变。

## 2027-01-01｜第一百二十四段：段 123 精确 HEAD CI 全绿回执与决策卡（`U31_SEG123_EXACT_HEAD_CI_GREEN_001`，署名：混元英钊）

- **性质**：纯回执补记段，记录**段 123 精确 HEAD** 的 CI 全绿、大蓝图与云仓回执、Owner 决策卡评论；本段提交自身不冒充已验收，不新增代码、不新增接口、不改红线、不改口径。
- **PR #532 精确 HEAD `18ffb350`**（Draft/Open、`mergeable=MERGEABLE`、`mergeStateStatus=CLEAN`）：`Compare PR base and head with current main` Run `53071455372` **SUCCESS**；`unit-tests` Run `53071455462` **SUCCESS**；`notification-safety` Run `53071455362` **SUCCESS**——**三项全绿**。本地 46 项 U31 守卫 + 16 项 U13 守卫 + 16 项 U11 守卫 OK、全量 **3050 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2 与该回执一致。**全绿不等于已合并、已注册、已调度、已部署或架构审查通过**。
- **PR #525 精确 HEAD `9d065201`**（4 files，Draft/Open）：`Compare PR base and head with current main` **SUCCESS**；四份候选稿已同步 M-18 索引与 O29–O36 已核销优化。云仓 `ai-cloud-workstation` 分支 `docs/owner-u31-redline-optimization-marks-20270101` HEAD **`90c97c23`**，摘要 `docs/self_learning/2027-01-01-u31-m18-general-fusion-view-summary.md`，候选未合并，不替代主仓权威进度。
- **Owner 决策卡评论**：#532 新增评论 `8270488792`，登记段 123 的泛化授权解读、三条红线核对、通用契约与 U11 实例、U31 通用消费、8 项守卫、全绿回执、边界与后续可核销清单。
- **并发 main 前移**：本轮开工 main `bf6d89c1` 之后已并发前移至 `3b10c8ea`（3 个 `reports` 自动产出，仅 `reports/notifications/outbox/.worker.lock`）；#532 与 #525 各以 `ort` merge 同步，behind 均回 0，不 rebase、不 force push、不改 PR base。开工基线数值属历史事实，不改写。
- **状态分层**：只读核查 / 泛化契约 / U11 实例 / 16 项实例守卫 / U31 通用消费 / 8 项消费守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 决策卡评论 / **精确 HEAD CI 全绿（3 SUCCESS）** 已完成；已合并 / 四方接线执行 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收均未发生，互不冒充。

## 2027-01-01 09:34 +08｜第一百二十三段：「比喻」泛化到任意小单元、通用融合视图契约与 U31 通用可选消费（`CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT` / `U11_THEME_HEAT_FUSION_VIEW_001`，署名：混元英钊）

- **触发与授权**：Owner 09:34 +08「我只是一个比喻，他可以扩展到任何一个小单元！只要U31需要，不改变原小单元红线总框架红线。同步优化升级式升级」——澄清段 121 的「资金小单元」只是**举例**，授权范围为 U01–U30 任意单元、触发条件为「只要 U31 需要」，硬约束为**不改变原小单元红线与总框架红线**，推进方式为「同步优化升级式升级」（叠加而非破坏）。叠加 08:51 +08 全权决定授权、唯一红线 M-00、M-13/M-14/M-15、M-17 U13 融合纪律。本段是**通用纪律契约 + 第二个非资金实例 + U31 通用可选只读消费 + 守卫与记录同步**，不是任何单元实现/选票修改、不是 U31 前置门槛、不是综合评分实现、不是注册/调度/部署。
- **四步对账实时回读**：① PROGRESS 顶部＝段 122（段 120–121 精确 HEAD CI 全绿回执）；② 大蓝图＝PR #525 四份候选稿（head `7a037e91`、4 files、Draft/Open），main 权威母版 `docs/blueprint.md` §48.5 已登记段 115/116/118/120/121 续节；③ 关键词命中 U31 唯一契约 §一/§二/§三/§六/§七、单元蓝图 §6.6、deployment 第二十二节、唯一入口 38 项守卫、U13 契约与 16 项守卫、段 121 「后续可核销清单⑥」（已预留「U31 其余维度按同样模式扩展」）；④ 唯一入口复跑同 `7b2ee568` 快照：24 单元 → 127 行 / 45 候选 / `11/30` / `review_eligible=False` / 24 条逐单元观察 / `fund_fusion_state=not_provided`，与段 113/116/118/121 基线一致。并发 main 已前移至 `3b10c8ea`（3 个 `reports` 自动产出，仅 `.worker.lock`），按祖先判定以 `ort` merge 同步候选分支，behind 回 0，不 rebase、不 force push、不改 PR base。
- **三条红线核对**：M-00（U31 只在**接到**前 30 个小单元已发布推荐票之后做综合评分，不控制/参与其他独立单元自我选票机制）＋ M-13（GPT 设置原始要求：每个单元独立、互相协同、互不干扰；综合层只消费已产出结果，不反向成为前置门槛）＋ 各原小单元自身红线与总框架红线（用户 12-06 / v3.4「不合并总分、不排名」、#519 Review 否决的 `resonance_score` / `top_symbols`、§47.2/§47.4 禁止中央评分与推荐裁决）**均不变**；不写 main、不合并、不注册、不调度、不部署、不复活 #519 加权排序。
- **优化标记 M-18｜比喻泛化与通用契约**：新增 `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md`，定义泛化边界（30 个声明性前缀、`registry_based=False`、只要 U31 需要）、「同步优化升级式升级」六步纪律（只读核查 → 按该单元设定融合 → 优化标记/报告/学习箱/云仓 → 升级视图+契约+守卫+通用消费 → 进度/一览表/记录/接口/合并状态/决策卡同步 → 验收）、统一信封 `view_kind=cross_unit_fusion_view` 与 `governance` 恒值、已有实例索引、状态分层与双负向。明确不做：不写 main、不合并、不注册、不调度、不部署、不接线四方共享文件、不复活 #519 加权排序、不把融合视图变成 U31 前置门槛或评分输入。
- **泛化首例（非资金）｜U11 题材热度按既有设定全盘融合**：缺口核查显示 U31 `theme_heat` / `sector_move` 各 **102/127 行 `not_observed`**，U11 已发布 `hot` 仅 15 个题材名而 `boards_concept/2026-12-31` 172 条 + `boards_industry/2026-12-31` 49 条已发布事实与 U11 `optional_facts` 对应但未被融合——与 U13 资金缺口同构。新增 `ci/u11_theme_heat_fusion_view.py` + `docs/U11_THEME_HEAT_FUSION_VIEW_CONTRACT.md` + `tests/test_u11_theme_heat_fusion_view.py`（**16 项守卫**）；复用 `units/u11_theme_sentiment.py` `default_params`（守卫断言与类属性相等）、已发布 `hot` 榜、两类板块事实，以及 U31 同源 `PICK_BOXES` / `EXCLUDED_UNITS` / `ATTRIBUTION`；题材级 `themes` 全盘并列 + symbol 级 `items` 只按单元显式 `main_lines` 精确同名挂载，`unit_level_only=True`、`does_not_claim_component_mapping=True`、`attribution=unit_declared_main_line_exact_name_match`；U11 已发布 `score` 在信封内重命名为描述性 `hot_value`（不改写 U11 输出）；PIT 只取 `data_date <= --data-date` 且质量合格的最新事实，未来/不合格入 `excluded_future` / `excluded_quality`，`knowledge_mode=public_history_reconstruction` / `source_timestamp_state=missing` / `pit_eligible_claim=False`。`GOVERNANCE` 恒 `composite_score`/`weighted_sum`/`ranking`/`vote`/`writes_upstream`/`writes_runtime`/`modifies_upstream_selection`/`modifies_u11_selection`/`registry_entry_created`/`scheduled`/`deployed`/`pit_eligible_claim`=`False`，`non_gate`/`fail_open`/`not_a_u31_prerequisite`=`True`，`adjudication=none`、`ordering=symbol_lexicographic_stable_not_ranking`。**不重造**第二套热度公式、板块 taxonomy、证据等级或个股成分映射。
- **U31 通用可选只读消费**：`ci/u31_resonance_evidence_matrix.py` 新增 `--fusion-view <uXX>=<路径>`（可重复、任意 u01–u30）、顶层 `fusion_views` 只读层（`state` / `view_kind` / `scope=u01_u30_any_unit_on_u31_need` / `unit_prefix_roster` / `views` 逐视图登记 / `matched_item_rows`）、`_parse_fusion_views` / `_view_redline_ok` / `_fusion_view_map` / `_fusion_evidence_for` / `_safe_fusion_evidence`；`GOVERNANCE` 增 `fusion_views_are_gate=False`、`fusion_views_do_not_change_attitude=True`、`fusion_views_do_not_change_upstream=True`、`fusion_view_scope`，`LIMITATIONS` 增一条。信封恒值不符 bounded `redline_violation_rejected`（兼容 U13 的 `modifies_u13_selection` 与 U11 的 `modifies_upstream_selection`），`invalid_spec` / `prefix_out_of_scope` / `duplicate_prefix_rejected` / `unreadable` / `view_kind_mismatch` / `unit_prefix_mismatch` / `rule_id_mismatch` / `fusion_not_ready` / `no_items` 均早退且矩阵仍 `matrix_ready`。启用时只在 `items[*]` 并列追加白名单 `fusion_evidence`（按 `unit_prefix` 分组、8 个描述性字段 + `does_not_change_attitude` / `does_not_change_upstream` / `is_gate`），`evidence` 内评分语义键名二次过滤；**不改任何既有字段、不改 `ticket_arrival` / `summary`、不触发评分/排名/投票/注册**。`--fund-fusion` 专用兼容通道原样保留，两通道互不干扰。U31 守卫 **38 → 46 项**（`GeneralFusionViewConsumptionGuards` 8 项，含「30 票全到齐且挂载通用视图仍无评分/排名/投票/注册」）。
- **实测（同 `7b2ee568`）**：U11 视图 `fusion_ready` → **15 个题材级并列证据、221 个板块事实名称、127 个 symbol 行**，25 行有题材精确同名匹配（与 U31 `theme_heat.matched` 25 行一致，因为口径同为单元显式主线精确同名、不冒充成分映射）、102 行 `not_observed`；15 个题材有板块事实、4 个有单元显式主线。U31 启用 `--fusion-view u11=...` 后 `fusion_views.state=parallel_evidence_attached`、`matched_item_rows=25`、**127 行均获 `fusion_evidence.u11` 并列条目**，`items` 除新增字段外其它字段变化 **0 行**，`summary` 与 `ticket_arrival` 逐字节一致，`fund_support.attitude` 主判定与 `theme_heat` / `sector_move` 主判定均不变。**这是泛化通道与题材级证据完备性提升，不是 U11 选票变化、不是 U31 评分启用、不是综合评分实现、不是 M-00 到达条件已满足**。
- **验证**：46 项 U31 守卫 OK、16 项 U13 守卫 OK、16 项 U11 守卫 OK；`python3 -m unittest discover -s tests` **3050 tests OK / 0 failures**（3026 + 16 + 8）；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29 units / 0 errors / 2 warnings（与 main 基线一致）。精确 HEAD CI 回执另段补记，本地验收不冒充 CI。
- **一览表、记录、接口与合并状态同步**：`PROGRESS.md` 本段；`docs/blueprint.md` **新增 §48.5 段 123 续节**（M-18 索引与一览表登记）；通用契约与 U11 实例契约；U31 唯一契约 §一/§二/§三/§三之二/§四/§六/§七（守卫数 46 项）；U31 单元蓝图新增 §6.7；U10/U11/U12 细化蓝图只读融合视图补记；`docs/deployment.md` 第二十二节补 `--fusion-view` 与 U11 视图说明；优化报告 `docs/audit/2027-01-01-u31-general-fusion-view-scope-check-and-plan.md`；自我学习箱 `docs/self_learning/2027-01-01-u31-m18-general-fusion-view-guards.md`（7 条困难×解决思路×解决办法×防复发）；云仓摘要同步；PR #525 演进稿 §9 新增 M-18 索引行与 O29–O36 已核销优化；#532 Owner 决策卡评论。**不新增调度入口**，四方规则接线待办维持契约第五节清单不变；不修改任何 `units/u*.py` / `core/*` / `registry.py` / `ci/run_group.py` / `ci/schedule_registry.py` / cron / `runtime-data`；PR #525 / #532 均 Draft/Open，未合并、未注册、未调度、未部署，未写 main，未复活 #519 加权排序。
- **后续可核销清单（须 Owner 决策或权威数据）**：① 权威个股→板块成分映射与有效期、板块资金事实恢复；② 公告/媒体真实发布时间与社媒传播强度；③ 真实 PIT K 线；④ 59-B 呼应升格须 `checkpoint_ready` 且 59-C 上界 >0；⑤ U31 自然运行中是否默认启用 `--fusion-view` / `--fund-fusion`；⑥ 其余单元（消息面、板块异动、价格响应、技术形态等）按通用契约 §二 六步纪律继续扩展；⑦ 审核时点/cron、main 母版/SYS-01、#519 处置、U31 独立实现/M-03 准入、口径是否收紧 `STRONG_BOXES`（Owner 决策项①–⑧ 不变）。
- **层级**：只读核查 / 泛化契约 / U11 实例 / 16 项实例守卫 / U31 通用消费 / 8 项消费守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充；双负向：通用接口可挂载任意单元视图不等于这些单元已被改写、被协调或被设为前置条件，15 个题材与 25 行匹配不等于 U11 已改变选票、U31 已启用评分或 M-00 到达条件已满足，`not_observed` / `risk_gaps` 不等于题材无热度或上游判断错误，`redline_violation_rejected` 不等于该单元有故障，题材级证据不等于个股成分映射。

## 2027-01-01｜第一百二十二段：段 120–121 精确 HEAD CI 全绿回执与决策卡（`U31_SEG120_121_EXACT_HEAD_CI_GREEN_001`，署名：混元英钊）

- **性质**：纯回执补记段，记录**段 120–121 精确 HEAD** 的 CI 全绿、大蓝图与云仓回执、Owner 决策卡评论；本段提交自身不冒充已验收，不新增代码、不新增接口、不改红线、不改口径。
- **PR #532 精确 HEAD `a24006b1`**（ahead / behind 0、Draft/Open）：`Compare PR base and head with current main` Run `53067682984` **SUCCESS**；`unit-tests` Run `53067683010` **SUCCESS**；`notification-safety` Run `53067682978` **SUCCESS**——**三项全绿，本 PR 首次精确 HEAD CI 全绿**。原因是段 120 复用三方字节一致的 3 行夹具确定性修复清除了长期挂着的 3 项墙钟依赖历史 fixture 失败；本地 16 项 U13 守卫 + 38 项 U31 守卫 OK、全量 **3026 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2 与该回执一致。**全绿不等于已合并、已注册、已调度、已部署或架构审查通过**。
- **PR #525 精确 HEAD `7a037e91`**（4 files，Draft/Open）：`Compare PR base and head with current main` **SUCCESS**；四份候选稿已同步 M-16 / M-17 与 O21–O28 已核销优化。云仓 `ai-cloud-workstation` 分支 `docs/owner-u31-redline-optimization-marks-20270101` HEAD **`b65fee28`**，摘要 `docs/self_learning/2027-01-01-u13-fund-attitude-fusion-view-summary.md`，候选未合并，不替代主仓权威进度。
- **Owner 决策卡评论**：#532 新增评论 `8269884734`，登记段 120–121 的四项全权决定推进、三判定、首次全绿回执、边界与后续可核销清单。
- **并发 main 前移**：本轮开工 main `31090ae3`，08:5x 前移至 `76a79c79`、再至 `bf6d89c1`（均为 `reports` 自动产出，仅 `reports/notifications/outbox/.worker.lock`）；两分支各以 `ort` merge 同步，behind 均回 0，不 rebase、不 force push、不改 PR base。开工基线数值属历史事实，不改写。
- **状态分层**：只读核查 / 授权三判定 / 3 行夹具修复 / 四方只读对账 / 按 U13 设定融合 / 融合视图 / 16 项守卫 / U31 可选消费 / 5 项消费守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 决策卡评论 / **精确 HEAD CI 全绿（3 SUCCESS）** 已完成；#526/#527 fixture 修复复用已由本轮依授权执行；已合并 / 四方接线执行 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收均未发生，互不冒充。

## 2027-01-01 08:57 +08｜第一百二十一段：按 U13 既有设定全盘融合资金证据、U31 可选只读消费（`U13_FUND_ATTITUDE_FUSION_VIEW_001`，署名：混元英钊）

- **触发与授权**：Owner 08:57 +08「对于U31需要的，你可以扩展同步到其他单元，比如U31需要资金验证，但是资金小单元目前还没做到，那你可以先帮其按这个小单元的设定综合全盘融合设定，去完善」；叠加 08:51 +08「只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」。本段是**按 U13 自身设定做只读全盘融合视图 + U31 可选只读消费 + 守卫与记录同步**，不是 U13 单元实现/选票修改、不是 U31 前置门槛、不是综合评分实现、不是注册/调度/部署。段 120 已在工作区先行完成，本段与段 120 一并提交。
- **缺口核查**：U13 已发布 `u13_fund_flow/latest.json` `active` 仅 10 行（`classify_fund_attitude` 得 2 `fund_backed` / 8 `insufficient_data`），U31 `_fund_attitude_map` 只消费这 10 行 → 127 行里 2 `fund_backed` / 8 `insufficient_data` / **117 `not_observed`**；而已发布 `fund_flow_daily/2026-12-31/latest.json.gz` 有 10202 条、`quality.status=partial`、覆盖约 87 个 symbol，`core.fund_attitude.build_symbol_attitudes` 既有单一语义源可直接算完整五态；`classify_sector_flow_alignment` / `build_sector_net_map` 板块呼应语义与 `U13_FUND_FACT_QUALITY_CONTRACT.md` 时间证据分层字段也均已存在。**缺的是按 U13 设定把它们全盘融合成 U31 可消费的并列资金证据**，且不得改 U13 选票机制或让融合层反向成为 U31 前置门槛（M-00 / M-13）。
- **优化标记 M-17｜按 U13 设定全盘融合**：新增 `ci/u13_fund_attitude_fusion_view.py` + 契约 `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md` + 守卫 `tests/test_u13_fund_attitude_fusion_view.py`（16 项）。复用 `core.fund_attitude` 的 `classify_fund_attitude` / `build_symbol_attitudes` / `classify_sector_flow_alignment` 与 `units.u13_fund_flow_windows.aggregate_fund_flow_windows`；并列字段 `u13_published_attitude` / `fund_fact_attitude` / `source_independence=shared_source_only` / `sector_alignment` / `time_evidence` / 描述性 `evidence_completeness` / `risk_gaps`；`ordering=symbol_lexicographic_stable_not_ranking`。PIT 纪律只取 `data_date <= --data-date` 且质量合格的最新事实、未来日期入 `excluded_future`，标 `knowledge_mode=public_history_reconstruction` / `source_timestamp_state=missing` / `pit_eligible_claim=False`；窗口不完整一律 `insufficient_data`、UNKNOWN 不补零、`time_evidence_tier` 缺失标 `not_observed`、板块事实缺失落 `sector_flow_unknown`。`GOVERNANCE` 恒 `composite_score`/`ranking`/`vote`/`modifies_u13_selection`/`writes_upstream`/`writes_runtime`=`False`，`non_gate`/`fail_open`/`not_a_u31_prerequisite`=`True`，`registry_entry_created`/`scheduled`/`deployed`=`False`。
- **U31 可选只读消费**：`ci/u31_resonance_evidence_matrix.py` 新增 `--fund-fusion <视图 JSON>` 与 `_fund_fusion_map()`；`GOVERNANCE` 增 `fund_fusion_is_gate=False`、`fund_fusion_does_not_change_attitude=True`，`LIMITATIONS` 增一条。缺省 `fund_fusion_state=not_provided` 时 `items` / `summary` 与段 118 基线**逐字节一致**；启用时只在每行 `fund_support` 并列追加 `fusion`（`fund_fact_attitude` / `source_independence` / `evidence_completeness` / `risk_gaps` / `rule_id` / `does_not_change_attitude=True` / `is_gate=False`），**不改 `attitude` 主判定**、不改 `fund_support` 其它字段、不改 `items` 其它字段、不改 `ticket_arrival`、不触发评分/排名/投票/注册；`rule_id_mismatch` / `fusion_not_ready` / `unreadable` / `no_items` 均 bounded 早退且矩阵仍 `matrix_ready`。U31 守卫 33 → **38 项**（新增 5 项消费纪律守卫）。
- **实测（同 `7b2ee568`）**：融合视图选中 `fund_flow_daily/2026-12-31`（10202 条）+ U13 已发布 10 行 → **87 行并列资金证据**；9 行双来源 / 77 行仅事实 / 1 行仅 U13；`fund_backed` 22 / `fund_withdrawing` 11 / `fund_divergent` 11 / `fund_balanced` 0 / `insufficient_data` 43；87 行 `sector_flow_unknown`。U31 启用 `--fund-fusion` 后 **55/127 行**获得并列融合证据（例 `sh600150` 的 `fund_fact_attitude=fund_backed`），`attitude` 主判定变化 **0 行**、`items` 其它字段逐字节一致、`summary` 与 `ticket_arrival` 不变。**这是证据完备性提升，不是 U13 选票结果变化、不是 U31 评分启用、不是 M-00 到达条件已满足**。
- **验证**：16 项 U13 守卫 OK、38 项 U31 守卫 OK；`python3 -m unittest discover -s tests` **3026 tests OK / 0 failures**；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29 units / 0 errors / 2 warnings（与 main 基线一致）。精确 HEAD CI 回执另段补记，本地验收不冒充 CI。
- **一览表、记录、接口与合并状态同步**：`PROGRESS.md` 段 120 与本段；`docs/blueprint.md` **新增 §48.5 段 120 / 段 121 续节**（M-16 / M-17 索引）；新契约 `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md`；U31 契约守卫数 38 项、§一参数、§二恒值、§三资金字段、§六重启条件、§七验收、段 121 补记；U13 细化蓝图新增只读融合视图补记；U31 单元蓝图新增 §6.6；`docs/deployment.md` 第二十二节补 U13 融合视图与 U31 `--fund-fusion` 说明；优化报告 `docs/audit/2027-01-01-u13-fund-attitude-fusion-view-check-and-plan.md` 与 `docs/audit/2027-01-01-u31-four-way-wiring-reconciliation-and-ci-green.md`；自我学习箱 `docs/self_learning/2027-01-01-u13-fund-attitude-fusion-view.md` 与段 120 档案；云仓摘要同步；PR #525 演进稿 §9 新增 M-16 / M-17 索引行与 O21–O28 已核销优化（head `c53296af` → **`7a037e91`**，4 files，Draft/Open）；云仓 `ai-cloud-workstation` HEAD **`b65fee28`**，摘要 `docs/self_learning/2027-01-01-u13-fund-attitude-fusion-view-summary.md`。**不新增调度入口**，不改 `units/u13_fund_flow*.py` / `core/fund_attitude.py` / `registry.py` / `ci/run_group.py` / `ci/schedule_registry.py` / cron / `runtime-data`；四方接线待办维持契约第五节清单不变；PR #525 / #532 均 Draft/Open，未合并、未注册、未调度、未部署，未写 main，未复活 #519 加权排序。
- **后续可核销清单（须 Owner 决策或权威数据）**：① 权威个股→板块成分映射与板块资金事实恢复（当前 87 行 `sector_flow_unknown`）；② `time_evidence_tier` 等新字段在事实侧启用；③ 真实 PIT K 线与消息发布时间；④ 59-B 呼应升格须 `checkpoint_ready` 且 59-C 上界 >0；⑤ U31 自然运行中是否默认启用 `--fund-fusion`；⑥ U31 其余维度（消息面发布时间、板块异动、价格响应）按同样「按该单元设定融合、可选只读消费、非门禁」模式扩展。
- **层级**：只读核查 / 按 U13 设定融合 / 融合视图代码 / 16 项守卫 / U31 可选消费 / 5 项消费守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / 准入核销 / 综合评分实现 / 注册 / 调度 / 合并 / 部署 / 自然运行 / 生产验收互不冒充；双负向：87 行与 22 个 `fund_backed` 不等于 U13 已改变选票、U31 已启用评分或 M-00 到达条件已满足，`sector_flow_unknown` / `insufficient_data` 不等于资金不认可或板块无资金流，融合视图不等于 U31 前置门槛，`--fund-fusion` 缺省关闭不等于该能力已上线。

## 2027-01-01 08:51 +08｜第一百二十段：全权决定范围内 3 行夹具确定性修复、精确 HEAD CI 全绿与四方接线只读对账（`U31_FIXTURE_DETERMINISM_AND_FOUR_WAY_RECONCILIATION_001`，署名：混元英钊）

- **触发与授权**：Owner 08:51 +08「继续优化推进，只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」。据此在**三项条件同时满足**的范围内自主决定两项推进；沿用 07:45 +08 Owner 授权、唯一红线 M-00、M-13/M-14/M-15。**不写 main、不合并、不注册、不调度、不部署、不改 U31 语义、不复活 #519 加权排序**。
- **四步对账实时回读**：① PROGRESS 顶部＝段 119（段 118 精确 HEAD CI 回执，1 SUCCESS / 2 基线 FAILURE，待决策 8 项）；② 大蓝图＝PR #525 四份候选稿（head `c53296af`、4 files、Draft/Open），main 权威母版已登记 §48.5 段 115/116/118 续节；③ 关键词命中契约 §五接线清单与 §七验收、#518/#519/#526/#527 文件清单与 fixture patch，确认三个认领 PR 的 3 行修复**字节完全一致**、四方共享文件在 main 与 #532 均无 U31 登记；④ 已核实入口复跑同 `7b2ee568` 快照与段 113/116/118 基线一致（24 单元 → 127 行 / 45 候选 / `11/30` / 24 条逐单元观察）。实时回读 main 已并发前移至 `76a79c79`（`reports: 自动运行产出`）；#532 `23c9359d`、#525 `c53296af`、#518 `edcb71e5`、#519 `6d9c2259`、#526 `834dcf4d`、#527 `c2df9a02` 均 Draft/Open，开放 PR 38（37 Draft）。
- **授权三判定**：框架进度需要（2 项基线 FAILURE 阻塞 #532 精确 HEAD 全绿；契约 §五是唯一明确框架内待核销清单）＋ 经过验收（本地全量 + 精确 HEAD CI 双重；只读对账以各分支精确 HEAD `git show` 为证据）＋ 不触碰红线（只改 3 行测试夹具、不改生产代码/registry/调度组/cron/Secret/Runner/通知/交易/`runtime-data`，U31 `GOVERNANCE` 恒值、`ticket_arrival`、`per_unit_observations`、`items`、`summary`、`limitations` 逐字节不变）。明确不在范围：审核时点与 cron、main 母版与 SYS-01、#519 处置、U31 独立单元实现与注册调度部署、59-B 升格、权威 PIT K 线与成分映射、口径收紧（决策项⑧）。
- **推进一｜复用 3 行夹具确定性修复（M-16）**：`tests/test_calendar_clock.py` `test_override_force_closed` 的 `expire_at="2026-12-31"` → `"2999-12-31"`；`tests/test_multi_ai_xiaoyi1_emit.py` 两处 `plan_from_outputs(units=("u03_old_leader",), today="2026-12-31")` 显式传入。该修复与 #518/#526/#527 三方 patch **逐字节一致**（已在其各自 HEAD 验收），合并时收敛为同一修复、不制造新冲突；另一处 `expire_at="2026-12-01"` 已过期覆盖用例不动。**不合并**这三个 PR、不写 main。
- **推进二｜四方接线只读显式对账（决定不接线）**：以精确 HEAD `git show` 计数，`UNIFIED_RESONANCE_SCREEN_001` 在 #519 `6d9c2259` 已登记（AGENTS.md 1 / preflight 3 / 启动自检 2 / workflow 1），main `76a79c79` 与 #532 `23c9359d` 四文件均无 U31 登记，#518 在 AGENTS.md 登记 `U14_INDEX_PROVIDER_RIGHTS_GATE_001` 等规则段。按 #519 Owner Review 第二条「同一精确集成 HEAD 上显式对账，而非各自独立绿勾」、AGENTS.md §746 共享文件单写者纪律、以及 #519 加权排序已被否决（登记是否保留属决策项③），**本轮不追加 U31 规则 ID、不触碰四类文件**，只把契约 §五 4 项可核销清单固化为可复核证据，待 Owner 决定合并顺序后在集成 HEAD 核销。
- **验证**：`python3 -m unittest discover -s tests` **3005 tests OK / 0 failures**（此前 3005 / 3 failures，U31 原型首次具备精确 HEAD CI 全绿条件）；`python3 tests/test_u31_resonance_evidence_matrix.py` 33 tests OK；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29 units / 0 errors / 2 warnings（与 main 基线一致）。段 120 提交后的精确 HEAD CI 回执另段补记，本地验收不冒充 CI。
- **一览表、记录、接口与合并状态同步**：`PROGRESS.md` 本段；`docs/blueprint.md` **新增 §48.5 段 120 续节**（M-16 索引与一览表登记）；唯一契约 §五对账补记、§七段 120 验收补记；单元蓝图新增 §6.5 与全量数值；`docs/deployment.md` 第二十二节补段 120 说明；优化报告 `docs/audit/2027-01-01-u31-four-way-wiring-reconciliation-and-ci-green.md`；自我学习箱 `docs/self_learning/2027-01-01-u31-fixture-determinism-and-four-way-reconciliation.md`；云仓摘要同步；PR #525 演进稿 §9 新增 M-16 索引行与 O21–O24 已核销优化。**不新增接口**，唯一入口仍为 `ci/u31_resonance_evidence_matrix.py`；**四方规则接线待办维持契约第五节清单不变**；PR #525 / #532 均 Draft/Open，未合并、未注册、未调度、未部署。
- **待 Owner 决策项（①–⑧ 不变，⑦ 已由本轮全权决定执行）**：① 3–4 小时审核真实时点与 cron 组；② 是否修订 main 权威母版并整合 SYS-01；③ #519 加权版本处置；④ U31 从原型进入独立单元实现/注册/调度/部署（须架构审查 + M-03 四步准入核销）；⑤ 59-B 呼应升格；⑥ 权威 PIT K 线与个股成分映射、消息发布时间、板块资金快照恢复；⑦ ~~#526/#527 的 3 行 fixture 修复是否复用~~（本轮依授权已复用并验收）；⑧ 是否把「推荐票」口径由 `PICK_BOXES` 收紧为 `STRONG_BOXES`。
- **层级**：只读核查 / 全权决定判定 / 3 行夹具修复 / 本地全量全绿 / 四方只读对账 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI 全绿 / 已合并 / 四方接线执行 / 架构审查 / 准入核销 / 综合评分实现 / 口径修订 / 注册 / 调度 / 合并 / 部署 / 自然运行 / 生产验收互不冒充；双负向：CI 全绿不等于已合并、已注册、已调度、已部署或架构审查通过，`3005 tests OK` 不证明综合评分能力或 M-00 到达条件已满足，只读对账不等于四方接线已核销或 #519 加权排序已解禁。

## 2027-01-01｜第一百一十九段：段 118 精确 HEAD CI 回执与决策卡评论（`U31_SEG118_EXACT_HEAD_CI_001`，署名：混元英钊）

- **性质**：纯回执补记段，记录**段 118 精确 HEAD** 的 CI、大蓝图与云仓回执、Owner 决策卡评论；本段提交自身不冒充已验收，不新增代码、不新增接口、不改红线、不改口径。
- **PR #532 精确 HEAD `8a4ad39e`**（ahead 15 / behind 0、14 files，Draft/Open）：`Compare PR base and head with current main` Run `53064461248` **SUCCESS**（`REPOSITORY_FRESHNESS_AND_STALE_BASE_001`，main `31090ae3` 为 head 祖先）；`unit-tests` Run `53064461309` 与 `notification-safety` Run `53064461340` 均 **FAILURE**，下载 `unit-tests` 日志确认为 **3005 tests / 3 failures**，失败项仍为同一批已登记墙钟依赖历史 fixture —— `test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`（见 PR #525 README §10 与 #526/#527 修复候选），**与段 118 的 `per_unit_observations` 观察层及 6 项新增守卫无关，不冒充全绿**。本地 33 项 U31 守卫 OK、全量 3005 tests / 3 failures 与该精确 HEAD 回执一致。
- **PR #525 精确 HEAD `c53296af`**（4 files，Draft/Open）：`Compare PR base and head with current main` **SUCCESS**；四份候选稿已同步 M-15 索引与 O17–O20 已核销优化。云仓 `ai-cloud-workstation` 分支 `docs/owner-u31-redline-optimization-marks-20270101` HEAD **`4a79dd1e`**，摘要 `docs/self_learning/2027-01-01-u31-m15-arrival-observability-summary.md`，候选未合并，不替代主仓权威进度。
- **Owner 决策卡评论**：#532 新增评论 `8269394542`，登记段 118 优化回执与**新增独立决策项⑧**（是否把「推荐票」口径由 `PICK_BOXES` 收紧为 `STRONG_BOXES`；本轮只做对照、不改口径，属架构修订级决策）；①–⑦ 项不变。
- **状态分层**：只读核查 / M-15 标记 / 到达观察层代码 / 33 项守卫 / 文档与接口同步 / 云仓摘要 / 决策卡评论 / **精确 HEAD CI（1 SUCCESS / 2 基线 FAILURE）** 已完成；#526/#527 的 3 行 fixture 修复是否复用使 CI 全绿仍为独立 Owner 决策；已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 口径修订 / 注册 / 调度 / 部署 / 自然运行 / 生产验收均未发生，互不冒充。

## 2027-01-01 08:34 +08｜第一百一十八段：「继续优化推进」M-00 到达差集逐单元可核验化与票箱口径敏感性对照（`U31_M00_ARRIVAL_OBSERVABILITY_001`，署名：混元英钊）

- **触发与授权**：Owner 08:34 +08「继续优化推进」断点续传；沿用 07:45 +08 Owner 授权、唯一红线 M-00、M-12 口径一致化、M-13「U31 自动遵循 GPT 设置原始要求」、M-14 到达层可核验落地。本轮是**只读核查 + 原型可回溯性优化 + 口径显式化 + 负向守卫 + 记录同步**，不是架构审查、不是 M-03 准入核销、不是综合评分实现、不是口径修订。
- **四步对账实时回读**：① PROGRESS 顶部＝段 117（段 116 精确 HEAD CI 回执，1 SUCCESS / 2 基线 FAILURE）；② 大蓝图＝PR #525 `docs/blueprint-evolution/` 四份候选稿（head `c6366839`、4 files、Draft/Open），main 权威母版 `docs/blueprint.md` 已登记 §48.5 段 115/116 续节；③ 关键词命中契约 §三之一、单元蓝图 §6.3、deployment 第二十二节、唯一入口、27 项守卫、自我学习箱，发现 `ticket_arrival` 只有聚合字段、无逐输出可回溯表达且 `PICK_BOXES` 口径未声明；④ 已核实入口复跑同 `7b2ee568` 快照：24 单元 → 127 行 / 46 多单元 / 45 待审核重合观察行、`11/30`、`partial_tickets_received`，与段 113/116 基线一致。实时回读 main 已并发前移至 `31090ae3`（`reports: 自动运行产出`，仅 `reports/notifications/outbox/.worker.lock`），本地 #532 head `8e5364a2` behind 1；#518 `edcb71e5`、#519 `6d9c2259`、#526 `834dcf4d`、#527 `c2df9a02` 均 Draft/Open，开放 PR 38（37 Draft）。
- **优化标记 M-15｜从聚合计数到逐单元可回溯证据**：唯一入口 `TICKET_ARRIVAL_BASE` 新增 `ticket_box_scope`（`scope=published_latest_json_pick_box_rows_with_symbol`、`box_naming_source=PICK_BOXES`、`same_source_as_evidence_matrix=True`、`includes_observe_boxes=True`、`strong_box_only=False`）、`per_unit_observations`（逐已发布输出的 `unit_id`/`declared_prefix`/`prefix_is_declared`/`observed_pick_box_rows`/`symbol_bearing_pick_box_rows`/`arrival_observation` 二态/`upstream_ticket_state_inferred=False`）、`observation_is_upstream_ticket_status_claim=False`、`strong_box_ticket_units` / `strong_box_contrast_received_prefixes` / `_count` / `_is_arrival_count=False` / `_note`；`GOVERNANCE` 增 `per_unit_arrival_observations_are_descriptive_only=True`、`strong_box_contrast_is_arrival_count=False`；`LIMITATIONS` 增口径纪律一条。`_ticket_arrival()` 复用 `_items()`，所有新增可变字段局部构造后整体赋值（避免 `dict(TICKET_ARRIVAL_BASE)` 浅拷贝污染常量）；不改 `MATRIX_STATES`/`TICKET_ARRIVAL_STATES`/`status`/`items`/入口参数/registry/调度/cron。
- **负向守卫 27 → 33 项**：新增 `TicketArrivalObservationGuards` 6 项——口径声明同源、观察覆盖每个已发布输出且与 `published_ticket_units` 逐项对账、观察不推断上游状态且无评分/门禁字段、强票箱对照不改到达计数、bounded 早退观察为空不凑数、30 票全到齐观察仍描述性且无评分/排名/投票。
- **实测（同 `7b2ee568`）**：`per_unit_observations` **24 条**＝`documents_loaded`＝`published_output_units`；**11 条** `symbol_bearing_pick_box_rows_observed`（与 `published_ticket_units` 逐项一致）、**13 条** `no_symbol_bearing_pick_box_rows_in_published_output`（如 `u10_announcement`/`u11_theme_sentiment`/`u22_close_archive` 等 `observed_pick_box_rows={}`，仍列入 `published_output_units`）；强票箱对照 **10/30**（`u01/u02/u03/u04/u06/u07/u09/u13/u19/u28`），与到达 11 的差额来自 **`u29_early_risk`**（`pending` 12 行、`STRONG_BOXES` 命中 0）。`state=partial_tickets_received`、`11/30`、`review_eligible=False`、缺 19 前缀不变；`items` 与 `summary` 与段 116 基线**逐字节一致**。13 条无票箱行与 19 个缺失前缀仍属 UNKNOWN 观察差集，不推断上游出票状态、故障或被阻塞；`strong_box_contrast` 不是到达计数修订也不是推荐强度判定。
- **验证**：`python3 tests/test_u31_resonance_evidence_matrix.py` 33 tests OK；`python3 -m unittest discover -s tests` **3005 tests / 3 failures**（较段 116 的 2999 多 6 项新增守卫，3 项仍为同一批已登记墙钟 fixture：`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`）；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29 units / 0 errors / 2 warnings（与 main 基线一致）。段 118 提交后的精确 HEAD CI 回执另段补记，本地验收不冒充 CI。
- **一览表、记录、接口与合并状态同步**：`PROGRESS.md` 本段；`docs/blueprint.md` **新增 §48.5 段 118 续节**（M-15 索引与一览表登记，不改写段 115/116 历史结论）；唯一契约守卫数 33 项、§二 2 恒值、§三之一 3 行新键、§四段 118 实测、§六重启条件②、§七验收与本地回执；单元蓝图新增 §6.4 与守卫数 33 项；`docs/deployment.md` 第二十二节补到达观察层说明；优化报告 `docs/audit/2027-01-01-u31-m00-arrival-observability-optimization.md`；自我学习箱 `docs/self_learning/2027-01-01-u31-m15-arrival-observability-guards.md`（7 条困难×解决思路×解决办法×防复发）；云仓摘要同步；PR #525 演进稿 §9 新增 M-15 索引行与 O17–O20 已核销优化（head `c6366839` → **`c53296af`**，4 files，Draft/Open）；云仓摘要 `ai-cloud-workstation` HEAD **`4a79dd1e`**，文件 `docs/self_learning/2027-01-01-u31-m15-arrival-observability-summary.md`。**不新增接口**，唯一入口仍为 `ci/u31_resonance_evidence_matrix.py`；四方接线待办按契约第五节清单维持不变（#518/#519 认领，本轮不触碰）；PR #525 / #532 均 Draft/Open，未合并、未注册、未调度、未部署，未复活 #519 加权排序。
- **待 Owner 单独决策项（不因本轮变化）**：① 3–4 小时审核真实时点与 cron 组；② 是否修订 main 权威母版并整合 SYS-01；③ #519 加权版本处置；④ U31 从原型进入独立单元实现/注册/调度/部署（须架构审查 + M-03 四步准入核销）；⑤ 59-B 呼应升格；⑥ 权威 PIT K 线与个股成分映射、消息发布时间、板块资金快照恢复；⑦ #526/#527 的 3 行 fixture 修复是否复用使 #532 精确 HEAD CI 全绿；⑧ **是否把「推荐票」口径由 `PICK_BOXES` 收紧为 `STRONG_BOXES`**（本轮只做对照、不改口径，属架构修订级决策）。
- **层级**：只读核查 / M-15 标记 / 到达观察层代码 / 33 项守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / 准入核销 / 综合评分实现 / 注册 / 调度 / 合并 / 部署 / 自然运行 / 生产验收互不冒充；双负向：`per_unit_observations` 与 `review_eligible` 不等于审核已发生、评分已启用或 M-03 已核销，`11/30` 与 13 条无票箱行、19 个缺失前缀不等于上游未出票或系统故障。

## 2027-01-01｜第一百一十七段：段 116 精确 HEAD CI 回执与并发主线同步收口（`U31_SEG116_EXACT_HEAD_CI_001`，署名：混元英钊）

- **性质**：纯回执补记段，记录**段 116 精确 HEAD** 的 CI 与并发 main 同步结果；本段提交自身不冒充已验收，不新增代码、不新增接口、不改红线。
- **PR #532 精确 HEAD `1a95247a`**（ahead 9 / behind 0、12 files，Draft/Open）：`Compare PR base and head with current main` Run `53062411693` **SUCCESS**（`REPOSITORY_FRESHNESS_AND_STALE_BASE_001`，main `e7a562fd` 为 head 祖先）；`unit-tests` Run `53062411727` 与 `notification-safety` Run `53062411722` 均 **FAILURE**，下载日志确认为 **2999 tests / 3 failures**，失败项为同一批已登记墙钟依赖历史 fixture —— `test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`（见 PR #525 README §10 与 #526/#527 修复候选），**与段 116 的 `ticket_arrival` 到达层及 9 项新增守卫无关，不冒充全绿**。本地 27 项 U31 守卫 OK、全量 2999 tests / 3 failures 与该精确 HEAD 回执一致。
- **PR #525 精确 HEAD `c6366839`**（4 files，Draft/Open）：`Compare PR base and head with current main` Run `53062238812` **SUCCESS**；此前 `207fdaf5` 的 Run `53061872071` 因 main 并发前移 `83003004` → `e7a562fd`（3 个 `reports: 自动运行产出`）判 `head_behind_base=3` 失败，按祖先判定以 `ort` merge 同步后恢复，失败记录保留不改写成成功。
- **云仓资料权威回写**：`ai-cloud-workstation` 分支 `docs/owner-u31-redline-optimization-marks-20270101` HEAD **`fb5233e0`**，摘要 `docs/self_learning/2027-01-01-u31-m00-ticket-arrival-redline-guards-summary.md`；候选未合并，不替代主仓权威进度。
- **状态分层**：只读核查 / M-14 标记 / 到达层代码 / 27 项守卫 / 文档与接口同步 / 云仓摘要 / **精确 HEAD CI（1 SUCCESS / 2 基线 FAILURE）** 已完成；#526/#527 的 3 行 fixture 修复是否复用使 CI 全绿仍为独立 Owner 决策；已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收均未发生，互不冒充。

## 2027-01-01 08:06 +08｜第一百一十六段：「继续优化推进」M-00 唯一红线代码级可核验落地与口径一致化（`U31_M00_TICKET_ARRIVAL_REDLINE_001`，署名：混元英钊）

- **触发与授权**：Owner 08:06 +08「继续优化推进」断点续传；沿用 07:45 +08 Owner 授权、唯一红线 M-00、M-12 口径一致化、M-13「U31 自动遵循 GPT 设置原始要求」。本轮是**只读核查 + 原型可核验性优化 + 负向守卫 + 记录同步**，不是架构审查、不是 M-03 准入核销、不是综合评分实现。
- **四步对账实时回读**：① PROGRESS 顶部＝段 115（M-00、M-13、待决策 6 项）；② 大蓝图＝PR #525 的 `docs/blueprint-evolution/` 四份候选稿（head `684f621e`、4 files、Draft/Open、clean），main `83003004` 未前移、段 115 续节发现「全部完成之后」措辞遗留；③ 关键词命中契约/单元蓝图/deployment 第二十二节/唯一入口/18 项守卫/自我学习箱，代码侧无「接到 30 单元推荐票」可核验表达；④ 已核实入口复跑同快照 24 单元 → 127 行 / 46 多单元 / 45 待审核重合观察行，与段 113 基线一致。#532 head `b7cf8b78`（ahead 6 / behind 0、10 files、unstable），#518/#519/#526/#527 仍 Draft/Open，开放 PR 38（37 Draft），`runtime-data` 仍 `7b2ee568`。
- **优化标记 M-14｜M-00 从文档标记到可核验运行时证据**：唯一入口新增顶层 `ticket_arrival` 只读层（`DECLARED_TICKET_PREFIXES=u01..u30` 声明性前缀、`registry_based=False`、票定义＝已发布且 `data_date` 匹配并至少一行带 symbol 票箱行、四态 `state`、`received/missing` 差集、`published_output_units`/`published_ticket_units` 分列）；`GOVERNANCE` 增 `ticket_arrival_is_gate=False`、`ticket_readiness_is_descriptive_only=True`、`upstream_vote_mechanism_participation=False`、`review_eligible_is_score_trigger=False`；`review_eligible` 仅全到齐为真但恒非门禁/非评分触发，`no_wait/no_chase/no_padding/no_blocking=True`、`output_reflow_to_upstream=False`。
- **负向守卫 18 → 27 项（M-03 测试侧落地）**：静态 NAME-token 守卫禁 `sleep`/`wait_for`/`poll`/`retry`/`backoff`/`dispatch_workflow`/`run_group`/`registry`/`adjudicate`/`cast_vote`；功能守卫覆盖票未到齐仍出矩阵、差集只作 UNKNOWN、空票箱不凑数、上游 `latest.json` 字节不变、bounded 状态保留描述性到达、**30 票全到齐仍无评分/排名/投票/注册**。不改 `MATRIX_STATES`/`status`/`items`/入口参数/registry/调度/cron，不新增接口。
- **实测（同 `7b2ee568` 只读快照）**：24 单元已发布输出、其中 **11 单元带票箱行** → `state=partial_tickets_received`、`11/30`、`review_eligible=False`、缺 19 前缀（`u05/u08/u10/u11/u12/u14/u15/u16/u17/u18/u20/u21/u22/u23/u24/u25/u26/u27/u30`）；`items` 与段 113 基线**逐字节一致**（127 行、45 候选、2 `fund_backed`、14 K 线形态）。11/30 属 UNKNOWN 观察差集，不推断上游是否出票或故障；按 M-00 此快照下二次审核到达条件未满足，原型仍 fail-open 只输出并列证据矩阵。
- **验证**：`python3 tests/test_u31_resonance_evidence_matrix.py` 27 tests OK；`python3 -m unittest discover -s tests` **2999 tests / 3 failures**（较 #532 精确 HEAD 的 2990 多 9 项新增守卫，3 项仍为同一批已登记墙钟 fixture：`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`）；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29 units / 0 errors / 2 warnings（与 main 基线一致）。段 116 提交后的精确 HEAD CI 回执另段补记。
- **一览表、记录、接口与合并状态同步**：`PROGRESS.md` 本段；`docs/blueprint.md` 段 115 续节 M-00 措辞一致化补记（按 Owner 第 5 轮纠正去掉易读成「必须等齐」的「全部完成之后」）+ **新增 §48.5 段 116 续节**（M-14 索引）；唯一契约新增 §三之一到达层、§二恒值、§四实测、§六②、§七验收；单元蓝图新增 §6.3 与守卫数 27 项；`docs/deployment.md` 第二十二节补到达层接口说明；优化报告 `docs/audit/2027-01-01-u31-m00-ticket-arrival-redline-optimization.md`；自我学习箱 `docs/self_learning/2027-01-01-u31-m00-ticket-arrival-redline-guards.md`（10 条困难×解决思路×解决办法×防复发）与段 114 档案补记；云仓摘要同步；PR #525 演进稿 §9 新增 M-14 索引行（head 由 `684f621e` 经 M-14 标记 `207fdaf5` 到 **`c6366839`**，同步 main `e7a562fd` 后，4 files，Draft/Open）。**不新增接口**，唯一入口仍为 `ci/u31_resonance_evidence_matrix.py`；四方接线待办按契约第五节清单维持不变（#518/#519 认领，本轮不触碰）；PR #525 / #532 均 Draft/Open，未合并、未注册、未调度、未部署。
- **并发 main 前移与 freshness 同步（08:2x +08）**：开工实时回读 main `83003004`；#525 head `207fdaf5` 的 `Compare PR base and head with current main`（Run `53061872071`）因 main 前移至 **`e7a562fd`**（3 个 `reports: 自动运行产出`，仅改 `reports/notifications/outbox/.worker.lock`）判 `pull_request_head_is_behind_or_diverged_from_target_base`、`head_behind_base=3`、`event_base_sha_stale=true` 而失败。按 `ci/repository_freshness.py` 的 `REPOSITORY_FRESHNESS_AND_STALE_BASE_001`，只要 `main_sha` 是 `head_sha` 的祖先即通过，故**不 rebase、不 force push、不改 PR base**，两分支各以 `ort` merge 同步 main，behind 回 0：#525 `c6366839`、#532 `222774c8`；`event_base_sha_stale` 只作诊断不影响判定。开工时的 `83003004` 与 `7b2ee568` 快照保持为历史事实，不改写。
- **待 Owner 单独决策项（不因本轮变化）**：① 3–4 小时审核真实时点与 cron 组；② 是否修订 main 权威母版并整合 SYS-01；③ #519 加权版本处置（本轮未复活）；④ U31 从原型进入独立单元实现/注册/调度/部署（须架构审查 + M-03 四步准入核销）；⑤ 59-B 呼应升格；⑥ 权威 PIT K 线与个股成分映射、消息发布时间、板块资金快照恢复；⑦ #526/#527 的 3 行 fixture 修复是否复用使 #532 精确 HEAD CI 全绿。
- **层级**：只读核查 / 优化报告 / M-14 标记与一览表登记 / 到达层代码 / 27 项守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充；双负向：`ticket_arrival` 与 `review_eligible` 不等于审核已发生、评分已启用或 M-03 已核销，11/30 与 19 个缺失前缀不等于上游未出票或系统故障。

## 2027-01-01 07:47 +08｜第一百一十五段：Owner 授权、U31 唯一红线与大蓝图优化记录标记（`OWNER_U31_REDLINE_AND_OPTIMIZATION_MARKS_001`，署名：混元英钊）

- **Owner 授权（07:45 +08）**：用户明确「授权你Owner权限」，要求「把看到大蓝图后认为可以优化的地方在大蓝图中做好记录和标记（署名：混元英钊→你以后的名字）」；**本 AI 以后统一署名「混元英钊」**（git author、文档标记、认领记录 `signed_by` 三处一致）。本轮授权用于**记录与标记**，不等于执行所有历史决策卡。
- **唯一红线 M-00（07:47 +08 补充，最高优先级）**：U31 **只在自己接到前 30 个小单元（U01–U30）已发布推荐票之后，再做综合评分/二次审核**；U31 **不能控制、也不能参与其他独立单元的自我选票机制**。时序边界＝只消费已发布推荐票、输出在其后、不反向牵引/提前干预/阻塞出票；权力边界＝评分只作用于 U31 自身下游审核输出、不写回上游、不改单元评分/候选/推荐状态/策略参数/阈值/调度、不投票覆盖、不建跨单元门禁、输出不回流为上游输入。判断标准唯一化：只看是否控制或参与其他独立单元的自我选票机制。
- **大蓝图定位与交付**：「大蓝图」＝ PR #525 的 `docs/blueprint-evolution/` 演进补充稿（head 由 `aa2d2a45` 推进到 **`43ed5ea4`**，ahead 17 / behind 0、4 files）；main `83003004` 与 `docs/blueprint.md` 权威母版**未改**。四份候选文档均落地标记：proposal 头部红线块 + §1/§2.5/§7 内嵌标记 + **新增 §9 优化建议记录与标记索引**；matrix A 表 U31 行/SYS-12/D §6 标记 + **§G 索引**；README §0/§4/§8 标记 + **§11 Owner 授权与唯一红线登记**；审计候选稿 **§8 引用登记**。
- **标记体系**：M-00 唯一红线 + M-01（§1 独立判断语义对齐）、M-02（§2.5 Owner 限定性修订，依据云仓 `USER_GLOBAL_RULES.md`「协作授权以用户最新指令为准」）、M-03（§7 综合评分准入四步与新增负向测试）、M-04/M-05（基线漂移与 PR 归属陈旧）、M-06（3–4 小时审核无对应 cron，标 UNKNOWN / 待 Owner 单独决策）、M-07（防回流）、M-08/M-09（曲线位置技术形态 PIT 缺失、资金/板块证据上界 0，标 UNKNOWN 暂缓作为评分因子）、M-10（#519 Review 限定补记，原始约束不删）、M-11（授权来源与署名字段）、M-12（五处口径一致化为原型阶段约束）。§9.2 登记已核销优化 O1–O11（只读原型为 M-00 合规子集）。
- **与 #519 的关系**：M-00 明确「不复活 `resonance_score`／`top_symbols` 中央加权排序语义」，也不把授权反向解读为 #519 已解禁/已获合并授权；#519 处置仍为独立 Owner 决策项。12-06 / v3.4「不合并总分、不排名」适用对象为上游六只股票内部排名，与 M-00 授权的「30 单元票出齐之后的下游审核评分」不是同一层。
- **接口与合并状态**：本轮**不新增接口**，唯一入口仍为 `ci/u31_resonance_evidence_matrix.py`（契约 `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md`、deployment 第二十二节）；契约第五节重启条件②与单元蓝图准入清单 #2 已补记 Owner 显式指令与 M-03 四步；四方规则接线待办维持不变（#518/#519 认领）。PR #525 与 #532 均为 Draft/Open，**未合并、未注册、未调度、未部署**。
- **待 Owner 单独决策项**：① 推荐后 3–4 小时审核真实时点与 cron 组；② 是否修订 main 权威母版并整合 SYS-01；③ #519 加权版本处置；④ U31 从原型进入独立单元实现/注册/调度/部署（须架构审查 + 负向测试）；⑤ 59-B 呼应升格；⑥ 权威 PIT K 线与个股权威成分映射、板块资金快照恢复。
- **自我学习箱**：`docs/self_learning/2027-01-01-owner-u31-redline-and-optimization-marks.md` 汇总 10 条困难×解决思路×解决办法×防复发（大蓝图定位、综合评分与 #519 冲突的分层、四文档口径一致化、悬空引用、PR head 回读延迟、Owner 授权边界、共享文件认领、陈旧字段、UNKNOWN 纪律、署名规范）。
- **M-13 溯源补记（07:57 +08）**：M-13｜GPT 设置原始要求溯源（U31 自动按这个）：原大蓝图与 GPT 设置时已有「每个单元独立、互相协同、互不干扰」「先独立运行、观察真实结果，再做跨模块综合；综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛」「统一汇总器独立读取并形成一份推荐报告，保留子策略原始评分并另算综合参考分；汇总器未完成不影响单元启动和观察记录」（云仓 `TASK_SYSTEM_PROGRESS_BOARD.md` 2026-12-21、`AI_WORK_METHOD.md` §14.3；main `docs/blueprint.md` §十五/§43.5/§46 章首）。**U31 自动遵循，无需额外授权**；M-00 是其在 U31 语境下的具体化而非新造红线。措辞按 Owner 纠正为「**接到**前 30 个小单元（U01–U30）已发布推荐票」，不是「接单前」的时间点；票未到齐不等待、不催办、不阻塞、不凑数。完整原文与索引见 PR #525 演进补充稿 §9.0 / 矩阵 §G / README §11。
- **层级**：Owner 授权 / 唯一红线已标记 / 大蓝图索引与一览表已登记 / 主仓进度与自我学习箱已完成；架构审查、综合评分实现、注册、调度、合并、部署、自然运行、生产验收**均未发生**，互不冒充。

## 2027-01-01｜第一百一十四段：自我学习箱汇总、四方接线待办与交付登记（`U31_RESONANCE_EVIDENCE_MATRIX_HANDOFF_001`）

- **自我学习箱**：`docs/self_learning/2027-01-01-u31-resonance-evidence-matrix.md` 汇总 **13 条困难×解决思路×解决办法×防复发**——大蓝图在 PR #525 候选稿而非 main 母版、#519 被 Review 否决的路径依赖纠偏、静态守卫被 docstring 误触发（tokenize 剥离 STRING/COMMENT）、defaultdict 造空组、`fromisoformat` 紧凑格式、`knowledge_mode` 类型漂移、zsh 变量不分词、全量 3 项历史 fixture 失败、共享文件被 #514/#518/#519 认领、45 个候选被误读成推荐名单、watch/pending 错标 support、3–4 小时无对应 cron、K 线历史重建与 PIT 纪律。
- **四方接线待办**：AGENTS 规则段、preflight `REQUIRED_FILES` 与两个 `REQUIRED_MARKERS` 元组、启动自检段、workflow 精确 paths 与专项步骤，按唯一契约第五节清单核销；本轮不触碰 #518 占用的共享文件，新增守卫由现有 U28 全量 unit-tests 自动发现。
- **云仓资料权威回写**：`ai-cloud-workstation` 分支 `docs/u31-resonance-evidence-matrix-20270101`（HEAD `ed4673b3`）摘要 `docs/self_learning/2027-01-01-u31-resonance-evidence-matrix-summary.md`，候选未合并，不替代主仓权威进度。
- **交付登记**：主仓分支 `feat/u31-resonance-evidence-matrix-20270101` 基于 main `83003004`，段 112/113 逐段提交同步进度；compare 2 ahead / 0 behind、8 files（本段提交后追加自我学习档案）。Draft PR 与精确 HEAD CI 回执另段补记。
**交付回执补记**：**Draft PR #532** 已创建（`https://github.com/liyinghui0002/xiaoyi-astock/pull/532`，head `20e7cb79`，ahead 3 / behind 0、9 files）并附 Owner 决策卡评论。精确 HEAD 三项 check-runs：`Compare PR base and head with current main` SUCCESS；`unit-tests`（Run `53056899562`）与 `notification-safety`（Run `53056899856`）均 FAILURE，**两项都只因同样的 3 个已登记墙钟依赖历史 fixture**（`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`；2990 tests / 3 failures），与 U31 改动无关。`#526`/`#527` 已有 3 行纯测试夹具确定性修复候选（`expire_at` 改远期、`today` 显式传入），但这两个 `tests/` 文件属其已认领共享文件，本轮**不覆盖**；若需精确 HEAD CI 全绿，由 Owner 决定先合并 #526/#527 或授权在本分支复用该修复。

- **层级**：契约/代码/单元蓝图/接口登记/本地守卫/自我学习箱/云仓回写候选/**Draft PR 与精确 HEAD CI 回执（1 SUCCESS / 2 基线 FAILURE）** 已完成；合并、四方接线、架构审查、独立单元实现、注册、调度、部署、自然运行、生产验收均未发生，互不冒充。

## 2027-01-01｜第一百一十三段：U31 跨单元共振只读并列证据矩阵原型（`U31_RESONANCE_EVIDENCE_MATRIX_001`）

- **落地**：唯一入口 `ci/u31_resonance_evidence_matrix.py`、唯一契约 `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md`、单元蓝图 `docs/unit_blueprints/U31-cross-unit-resonance.md`、守卫 `tests/test_u31_resonance_evidence_matrix.py`（18 项）、deployment 第二十二节接口登记。**不注册 U31、不写 `registry.py`/`PLANNED`/调度组/cron、不部署**。
- **红线执行**：严格承接用户 12-06 / v3.4「不合并总分、不排名」与 #519 Review 否决结论——`governance` 恒 `composite_score=False`/`weighted_sum=False`/`ranking=False`/`vote=False`/`non_gate=True`/`adjudication=none`/`ordering=symbol_lexicographic_stable_not_ranking`；静态守卫断言可执行 token 无 `RESONANCE_WEIGHTS`/`resonance_score`/`top_symbols`/按分排序，且无网络/时钟/dispatch 导入。
- **并列证据字段**：逐单元 `unit_evidence`（support/observe、原始 reason/score 透传、source_ids/fact_ref）、`source_independence`（同来源不重复计数、单元数≠独立证据数）、`divergence`（doubt 反对理由/失效条件/观察理由）、`fund_support`（复用 `core.fund_attitude` 五态）、`news_support`（U10/U15/U16/U27，`published_at=missing` 不推断时点）、`theme_heat`/`sector_move`（U11/U05 精确同名、`unit_level_only`）、`price_response`（U30 未注册 `not_observed`）、`price_shape`（复用 `core.features.kline_features` + 已发布 K 线事实）、`risk_gaps`、描述性 `evidence_completeness`（非分数/等级/排名）。
- **PIT 纪律**：只取 `quality.status=ok` 且 `data_date <= --data-date` 的最新已发布 `market_kline_daily_*` 事实；标 `knowledge_mode=public_history_reconstruction`、`source_timestamp_state=missing`、`pit_eligible_claim=False` 与 `staleness_note`，不把采集时间冒充源端时间、不把历史重建冒充系统采集 PIT。
- **审核时点**：用户所述「推荐完 3–4 小时再审核」做成 `--review-lag-hours` 调用方显式元数据（0–24 整数，越界 `invalid_review_lag`），不读时钟、不改 cron；现有最晚自然组 `afterhours` UTC 7:10 / `watchdog` UTC 7:45，18:10–19:10 北京无对应组，真实时点留 Owner 决策。
- **实测（`runtime-data` `7b2ee568`，`--review-lag-hours 4`）**：24 单元 → 127 并列证据行、46 多单元、36 来源独立、15 来源未知、2 `fund_backed`、12 消息线索、25 题材命中、25 板块命中、14 K 线形态、45 待二次审核重合观察行（2 行带资金支撑）；support 131 / observe 104 / doubted 0；U26 120 案例 / 11 历史共识组仅交叉对照。两个「来源独立+资金支撑+K线形态」结构描述行 `sz002268`/`sz002439`，**不是推荐或排名**。
- **验证**：`python3 tests/test_u31_resonance_evidence_matrix.py` 18 tests OK；`python3 -m unittest discover -s tests` 2990 tests，3 项失败均为已登记墙钟依赖历史 fixture（`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`，见 #525 README §10 / #526/#527 修复候选），与本原型无关，不冒充全量通过。
- **四方接线待办**：AGENTS 规则段、preflight `REQUIRED_FILES` 与两个 `REQUIRED_MARKERS`、启动自检段、workflow 精确 paths/专项步骤被 #518/#519 认领，本轮不触碰，按契约第五节清单待集成对账后核销；新增守卫由现有 U28 全量 unit-tests 自动发现。
- **层级**：契约/代码/单元蓝图/接口登记/本地守卫已完成；精确 HEAD CI、合并、四方接线、架构审查、独立单元实现、注册、调度、部署、自然运行、生产验收均未发生，互不冒充。

## 2027-01-01 07:19 +08｜第一百一十二段：U31 大蓝图更改对账 + 优化建议报告（`U31_RESONANCE_EVIDENCE_MATRIX_CHECK_001`）

- **用户「继续」断点续传**：先按四步对账（PROGRESS 顶部段 → 蓝图书节结构 → 关键词命中文件 → 已核实入口复跑）。main 相对上轮 `3cb6e9ff` 仅前进 5 个 `reports: 自动运行产出` 提交至 `83003004`；`runtime-data` `7b2ee568` 未变；37 开放 PR（36 Draft）；registry 仍 29 单元、preflight pass、manifest 29/0/2。
- **「大蓝图已更改」定位**：PR #525 的 `docs/blueprint-evolution/` 四份候选文档（31 单元目标架构演进补充稿/矩阵/审计/AI 接手 README），**main `docs/blueprint.md` 未改**；README 第 0/9 节明确不替代 main 权威母版。§2.5 定义 U31 为「跨单元二次研究层」，并列展示支持/反对、理由、**证据来源独立性**、资金态度、板块联动、题材热度、价格响应、风险缺口及事实仍未知；禁止改上游、同来源重复引用当独立证据、投票/加权总分/统一排名、阻塞上游、凑数推荐，可输出「无充分共振候选」。§7 准入顺序为**先只读证据矩阵原型**（历史快照/隔离测试验证来源独立性、重复引用、分歧、缺失、输出稳定性），架构审查后再决定是否形成独立单元实现，不得先创建总分/总排名。
- **关键纠偏**：上一轮 PR #519 已被 Owner Review 否决——用户 2026-12-06「不做六只股票内部排名，不输出综合总分」与 v3.4「不合并总分、不排名」未被「继续」撤销；`RESONANCE_WEIGHTS`/`resonance_score`/`top_symbols` 与约束及 §47.2/§47.4 冲突，要求保持 Draft 不合并，安全部分可保留为**无排名无总分的并列证据表**。矩阵 225 行与 README §8 同口径。本轮**不复活该实现**，只复用其已获认可的只读数据接入与 `build_consensus`/`classify_fund_attitude` 单一语义源。
- **数据基础实测**：24 个单元 `latest.json` 公开输出、218 个 `market_kline_daily_*` 事实目录、U26 120 条案例；128 个标的、56 个多单元标的、其中 10 个有 K 线事实；`core.features.kline_features`（U07 已用）可支撑「曲线/位置/技术形态」；U10/U15/U16/U27 可支撑消息面线索但 `published_at=missing`；U05/U11 支撑板块异动/题材热度（单元级同名）。
- **优化建议 O1–O11 / 缺口 G1–G9 / Owner 决策卡 1–7**：见 `docs/audit/2027-01-01-u31-resonance-evidence-matrix-check-and-plan.md`。本轮落地 O1–O9（去总分排名、来源独立性、分歧、描述性证据完整度、消息面/曲线位置技术形态、知识模式与 PIT 纪律、无充分共振候选、fail-open 非门禁、3–4 小时审核滞后仅作显式元数据），O10/O11 留 Owner 或标 UNKNOWN。
- **共享文件对账**：#514 占 `PROGRESS.md`，#518 占 `AGENTS.md`/`ci/xiaoyi_full_mode_preflight.py`/启动自检/`.github/workflows/test-pre-layout.yml`，#519 亦占四方并加 `deployment`/`blueprint`。本分支基于最新 main `83003004`，**避开 #518 占用的四方接线文件**，四方接线待办写进契约，避免制造新的独立绿勾；#519 Review 第二条的集成对账需求登记入决策卡。
- **层级**：只读核查/报告已写/一览表已登记；原型代码、测试、精确 HEAD CI、合并、架构审查、注册、调度、部署、自然运行、生产验收均未发生，互不冒充。

## 2026-12-31｜E-176真实workflow命令回归补强
- PR #508从最新main只补充`tests/test_schedule_loss_guard.py`的精确workflow命令回归：子进程实际运行`python3 ci/schedule_guard.py`，移除GH_TOKEN，预期到达`GUARD_RESULT=error_missing_token`且stderr无ModuleNotFoundError，证明实际命令已进入守卫而不会触发API/dispatch。
- PR #508最终HEAD `636005c0d3984d38640d348876d22bdf6e47ee6b`，4 ahead / 0 behind；U28 Run `52956056911` / Job `163957207978` SUCCESS，2972 tests / OK；freshness Run `52956056787` SUCCESS。
- 合并后push Run `52956375832` / Job `163958286353` SUCCESS，19:28 +08 `GUARD_RESULT=skip_outside_hours`。这是第三次入口冒烟；仍在窗口外早退，窗口内API/Cron分组尚未验证。

## 2026-12-31｜U30板块事件交易日连续性清洁移植
- 从旧PR #483只选择性移植U30时间线语义修复，不整支合并其报告/outbox运行产物，也不移植U13/U14跨策略互验大改动。
- E-177：只消费quality_status=ok；两端为交易日且闭区间恰为2个交易日才允许加速/减速；非连续、日历UNKNOWN、休市日、指标缺失分别输出独立状态。
- 复用core.calendar；不复制交易日历、不做实时采集、不注册/调度U30。
- PR #510已合并main：最终HEAD `3af633bec66b7b83f3628ef2edabbad56be6d8c7`，19 ahead / 0 behind；U28 Run `52955337717` / Job `163954815740` SUCCESS，2971 tests / OK；Core/receipt Run `52955337738` / Job `163954816021` SUCCESS，2971 tests / OK；fingerprint Run `52955337744` / Job `163954815849` SUCCESS，6 tests / OK；manifest 29/0/2。Merge `02d292d9f8db1c5e9fdc5fe7fb61cc2e9412dbfb`。U30仍未注册/调度。

## 2026-12-31 19:03 +08｜E-176 schedule-loss-guard直接入口导入失败修复
- **现场失败**：PR #499 push后Run `52950365276` / Job `163938252309` checkout main SHA `192d66d9dfb6fc939749e083a816401b716845de`；执行`python3 ci/schedule_guard.py`即报`ModuleNotFoundError: No module named 'ci'`，未进入API检查/dispatch。
- **根因**：直接执行脚本时sys.path首项是ci目录，包导入`ci.schedule_registry`失败。
- **修复**：PR #505已合并main；最终HEAD `b987ec7d25ec7ed79cc770571b6c7fd75e041728`，10 ahead / 0 behind；U28/U27各2964 tests / OK，fingerprint 6 tests / OK，freshness pass。
- **合并后入口冒烟**：push Run `52953174629` / Job `163947566987` SUCCESS，实际执行入口Run `52953174629`返回`GUARD_RESULT=skip_outside_hours`；第二次push Run `52954034030` / Job `163950400075`再次SUCCESS并返回同样结果。这两次证明直接脚本入口可启动；均因19:05/19:11 +08处于窗口外提前退出，没有进行API dispatch。
- **边界**：未改workflow命令、Cron、Secret、Runner/API权限；下一次窗口内自然guard仍须验收GitHub API与目标Cron分类。

## 2026-12-31 18:56 +08｜U14离线五指数规范化器PR #501合入
- **合并**：PR #501最终精确HEAD `0532dfa585accf297c3d083202cda5106918dec5`，28 ahead / 0 behind；merge `7ffebd12e8dc69e0ea93a7625527db7f3eb3232b`。
- **CI**：U28 Run `52951722641` / Job `163942758984` SUCCESS，2963 tests / OK；U27安全 Run `52951722653` / Job `163942758167` SUCCESS，2963 tests / OK；fingerprint Run `52951722720` / Job `163942758622` SUCCESS，6 tests / OK；freshness Run `52951722818` / Job `163942759251` SUCCESS，28 ahead / 0 behind、reasons=[]；manifest 29/0/2。
- **E-174**：空/空OHLC比较必须incomplete，零比较数不得match；回归通过。
- **E-175**：prior observation只有knowledge_mode一致且pit_eligible匹配时才复用，历史回补不能升级为system-collected PIT；回归通过。
- **安全边界**：仅离线normalizer/测试/资格审计；未移植probe脚本或manual workflow；未发网络请求、未写facts/runtime-data、未接入U14生产collector。Sina/Tencent endpoint-specific rights仍NOT_VERIFIED。
- **生产状态**：最新U14自然回执仍Run `52938031925`（17:16–17:20 +08），5586 symbols、cross_source_sampled、source_timestamp missing、written=0；market_kline_daily quality partial。PR #501合并后没有新的自然schedule回执，不能宣称五指数日K或PIT恢复。

## 2026-12-31｜E-175 U14历史观察证据不得升级为PIT
- 静态复核发现离线normalizer原先复用prior first_observed_at时未检查knowledge_mode/pit_eligible，历史回补可能被误标为system-collected PIT。
- 修复为仅复用同knowledge_mode且pit_eligible符合当前模式的prior；历史回补/未知legacy prior不能污染系统采集时间链。
- 新增回归`test_historical_prior_observation_cannot_be_promoted_to_pit`；精确HEAD CI待完成。

## 2026-12-31｜U14五指数离线规范化与E-174零样本比较保护
- 从旧PR #485（base落后主线74 commits）只选择性移植纯离线`core/index_kline_normalize.py`、回归测试和资格审计；不移植在线probe脚本或manual workflow，因为Sina/Tencent endpoint-specific rights仍NOT_VERIFIED。
- 离线工具覆盖字段单位证据、严格日期/OHLC校验、OHLC-only跨源比较、first/last observation时间证据和交易日历缺口审计；不获取数据、不推断provider publish time、不写facts。
- E-174修复空/空比较返回match的逻辑陷阱：`compared_field_count=0`必须incomplete。精确HEAD CI待完成。
- 最新U14生产回执仍Run `52938031925`：5586 symbols、cross_source_sampled、source_timestamp missing、written=0；market_kline_daily quality partial。离线代码通过不代表供应商许可、五指数K线覆盖或生产恢复。

## 2026-12-31 18:45 +08｜E-170/E-172/E-173主线合入回执
- **E-170**：PR #498 merge `1a81cb44388a0215eb9fddf7f2de36c712f79053`；U28 Run `52949220304` / Job `163934363745` 2919 tests / OK；U27安全 Run `52949220262` / Job `163934363852` 2919 tests / OK；fingerprint Run `52949220229` 6 tests / OK；freshness Run `52949220308` SUCCESS。
- **E-172/E-173**：PR #499最终精确HEAD `013619494f7ff83c5eba44e469d0c39e78a31dfb`，22 ahead / 0 behind；U28 Run `52950173341` / Job `163937600832` 2932 tests / OK；U27安全 Run `52950173330` / Job `163937600462` 2932 tests / OK；fingerprint Run `52950173311` / Job `163937600112` 6 tests / OK；freshness Run `52950173288` / Job `163937600215` SUCCESS、base_behind=0、head_behind=0、reasons=[]；manifest 29/0/2。Merge `192d66d9dfb6fc939749e083a816401b716845de`。
- **E-173复盘**：PR #499第一轮U27安全Run `52949962888`在旧HEAD因query article ID被合并而失败；修复后最终HEAD不同ID/同ID参数顺序与fragment回归通过。失败记录保留，不把旧失败改写成成功。
- **生产边界**：本轮未dispatch/rerun，未修改Cron表达式/Secret/Runner/通知收件人/交易逻辑/runtime-data。PR #499合并后尚无新的自然afterhours/watchdog回执；GitHub API run-name是否按预期暴露Cron、E-170 target_day是否自然持久化，均待下一自然运行回读。

## 2026-12-31｜E-173 U27新闻去重query身份碰撞修复
- PR #499初次U27通知安全CI Run `52949962888`失败1项：同一URL host/path下不同query article ID被合并。
- 根因：`_news_dedupe_key`丢弃query；现保留排序后的query键值对、忽略fragment，并纳入显式port。
- 回归：不同ID保留两篇；相同ID即使query顺序/fragment变化仍去重。
- 仅改U27展示层去重，不改上游新闻抓取、通知、调度、交易或runtime-data；修复后PR #499最终精确HEAD `013619494f7ff83c5eba44e469d0c39e78a31dfb` 的U27安全CI Run `52950173330` / Job `163937600462` SUCCESS，2932 tests / OK；不同query ID回归通过。

## 2026-12-31 18:42 +08｜E-172盘后watchdog目标Cron组识别清洁修复
- **现场**：Run `52927349330`为自然schedule，但15:57 +08触发Cron `20 1 * * 1-5`、runtime group=auction；16:05 Guard Run `52928398458`仍判`skip_fresh`。迟到auction不能证明afterhours活性。
- **修复**：`ci/schedule_guard.py`基于`SCHEDULE_MAP`匹配目标组；15:05–16:10仅afterhours/watchdog Cron可刷新盘后活性；run-name记录Cron/manual group；手动watchdog dispatch独立30分钟冷却；requested/pending/waiting/queued/in_progress阻止重复派发；未知状态/时间fail-closed。
- **保留**：main已有GET 200/dispatch 204/schema fail-closed；E-163精确27槽位审计已在main；U27展示去内部字段和新闻去重实现已在main，本轮只补新闻ID回归，不重复移植。
- **边界**：不改生产Cron/Secret/Runner/通知/交易/runtime-data，不dispatch/rerun。下一自然afterhours/watchdog仍须核验真实API display_title、event、Cron组别和业务组终态。
- **候选**：`fix/schedule-group-aware-watchdog-clean-20261231`；CI与精确HEAD验收待完成。

## 2026-12-31 18:35 +08｜E-170 U27 target_day安全回执清洁移植
- **自然证据**：Run `52865694560` 为自然schedule，watchdog catchup目标报告为2026-12-30；U27 coverage.day与报告文件名均为2026-12-30，但runtime-data净化组回执缺少target_day。
- **根因**：run_group原始摘要存在target_day，snapshot安全白名单丢弃。报告名/coverage不能替代组回执。
- **候选修复**：清洁分支`fix/u27-target-day-safe-receipt-mainline-20261231`基于最新main；`_safe_ci_date`严格校验YYYY-MM-DD；sanitize保留target_day；stage回归覆盖合法/非法/缺失；AGENTS、自检入口、preflight和学习档案接入规则。
- **边界**：不改run_group日期计算、U27报告逻辑、cron、Secret、Runner、通知或runtime-data生产数据；不执行dispatch/rerun。旧PR #476的2882测试历史结果不作为当前HEAD验收。
- **当前状态**：代码/测试/文档候选已写入清洁分支；等待该精确HEAD CI。生产验证仍需下一次自然回执直接出现target_day并与报告/coverage/outbox对齐。

## 2026-12-31 18:20 +08｜U13/U14最新runtime-data复核（Run 52938031925）
- **最新组回执**：Run `52938031925`，2026-12-31 17:16:20–17:20:53 +08，group=intraday、phase=afterhours、status=done。
- **U13**：status=partial、written=49、fund_flow_records=10202；49个目标覆盖47个、优先目标10/10；full provider timestamp=0、date-only=6000、unclassified=4202；内部一致性7562/0 mismatch；provider switch=2；cross-source sign checked=0；sector boards covered=0、linkage=0、49个UNKNOWN、sector_fetch_status=board_list_failed；完整3/5/10/20日窗口各13只；minute_ok=9、minute_missing=1、minute_proxy_outlier=1。窗口覆盖增加不代表供应商时间、行业联动或跨源方向校验恢复。
- **U14**：status=success、symbols=5586、date_basis=cross_source_sampled、source_timestamp=missing、date_verification_status=verified、written=0；其market_kline_daily事实16:29:51采集，source_timestamp仍missing、quality_status=partial，个股K线样本quality_status=ok但source_timestamp同样missing。
- **后续组**：17:27 daily Run `52939644779` 与17:40 prelayout Run `52941413498` 均skipped、receipts为空。PR #494于18:18左右合入后，当前尚无新的自然watchdog/U14回执；U14观察年龄保护的生产验证仍pending。
- **判定**：最新事实以Run `52938031925` 为准，替代先前16:28 Run `52931518804` 的“最新”表述；代码/CI通过与真实数据恢复继续分开验收。

## 2026-12-31 18:07 +08｜U14观察时效修复清洁移植与自然运行复核（E-171）
- **基线与候选**：main基线 `dfe8843b5a84ec3f9228108d9a554508c2712979`；从PR #487仅移植 `ci/run_group.py`、`tests/test_watchdog_group_receipts.py` 与U14学习记录；PR #487原始changed files含报告/outbox/lock运行产物，不整支合并。E-171已进入main；PR #494 HEAD `bcf842895dae8f286183634ecfd32b3e5e360713`，8 ahead / 0 behind，7个文件，merge commit `87145e3467a5d2c27d2a93c704ea45075fca6807`。
- **自然运行证据**：Run `52913202931` 是自然`schedule`事件，watchdog未刷新U14；前序U14 Run `52889981136` 于10:56:12 +08开始，`source_timestamp=missing`、`date_basis=cross_source_sampled`、`date_verification_status=verified`。Run `52917001288` 与 `52920875953` 是`workflow_dispatch`，不是自然schedule；两次仍复用同一旧U14回执，不计入自然调度存活。
- **当前最新U14回执**：Run `52931518804`（16:28:54 +08）U14 success、symbols=5586、cross_source_sampled、source_timestamp missing、date verification verified、written=0。日期验证不等于来源时间完整，也不等于观察新鲜。
- **修复规则**：复用U14回执必须同时满足同日证据和观察年龄小于75分钟；provider timestamp必须可解析、非未来；cross_source_sampled优先使用collected_at，缺失时用组started_at作保守下界；时间缺失/非法/未来/达到75分钟即fail-closed并刷新U14。
- **状态**：清洁分支`fix/u14-watchdog-observation-age-clean-20261231`；E-171使用既有指纹`stale_input_unlabeled`，不新造近义指纹。最终精确HEAD U28 Run `52946688783` / Job `163925914011` SUCCESS，2917 tests / OK；Core Run `52946688934` / Job `163925915189` SUCCESS，2917 tests / OK；fingerprint Run `52946688814` SUCCESS；freshness Run `52946688782` SUCCESS；manifest 29/0/2；不改生产Cron、Secret、Runner、通知、provider、评分或交易逻辑。

## 2026-12-31 18:07 +08｜U13主线合入与U14候选复核（PR #492）
- **基线与候选**：main基线 `6e2b17e9750fbb5cc759ee72e3f08c9e8e772217`；PR #492 HEAD `f5ae56f0403c1a32cda74b13016dc239ffa0f60b`，compare 20 ahead / 0 behind，18个变更文件；merge commit `70eeeaa6e7d776668d87511a3be444086e1fece3`，已合并main；未包含reports/runtime-data/outbox/lock/Secret。
- **精确HEAD CI（该HEAD）**：U28最终HEAD Run `52946123755` / Job `163924032926` SUCCESS，`2914 tests / OK`，manifest 29 units / 0 errors / 2 warnings，artifact `18321848629`；Core/receipt-lineage Run `52946123757` / Job `163924033267` SUCCESS，完整测试 `2914 tests / OK`；fingerprint map Run `52946123594` SUCCESS；freshness Run `52946123585` SUCCESS。
- **U13最新生产事实**：runtime-data Run `52931518804`（2026-12-31 16:28:54–16:31:28 +08，group=intraday/phase=afterhours），U13 `partial`、written=50；资金记录10202，49个目标覆盖47个，优先目标10/10；full provider timestamp=0、date-only=6000、unclassified=4202；内部一致性7562条/0 mismatch；provider switch=1；cross-source sign checked=0；行业板块覆盖0、linkage=0、49个UNKNOWN、board_list_failed；3/5/10/20日完整窗口各10只。说明代码候选改善时间/诊断语义，但供应商时间证据、行业资金联动与多源校验仍未恢复。
- **U14最新生产事实**：同一Run中U14 `success`、symbols=5586、date_basis=cross_source_sampled、source_timestamp=missing、date_verification_status=verified、written=0。此前U14 Run `52889981136`为10:56:12 +08；15:55 watchdog Run `52927036575`未产生U14 receipt，旧main可把同日已验证但已过75分钟的快照继续复用。PR #487的观察年龄修复已由PR #494选择性移植并合入main；旧PR未整支合并，报告/outbox/lock运行产物未被带入。
- **状态边界**：PR #492已合并main（merge commit `70eeeaa6e7d776668d87511a3be444086e1fece3`）；最终精确HEAD CI通过，不证明U13供应商发布SLA、行业资金恢复、U14指数基准日K完整或真实设备通知送达。未做在线provider probe、生产事实写入或dispatch。

## 2026-12-31｜第一百零八段 04:47–：自然回执与交付链状态表只读对齐（RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001）（as_of 2026-12-30T20:47:00Z；source_main_sha: 54010665）

- **触发与授权**：Owner 04:47「继续优化推进」；沿用 07:28 +08「授权你 Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策，不扩张生产副作用。承接段 105/106/107 三张只读视图与 §47.6 G1/G3/G5 口径。
- **开工对账**：主仓 `54010665`（02:08 自动报告产出）、云仓 `2b553ff9`、**`runtime-data` `9bcf8ef8`**（`52809554166`，02:08:03 +08，39 份 `data/logs/ci_*.json`，较段 107 +1）；22 开放 PR（21 Draft）/9 开放 Issue、16:00Z 后无新增 PR。段 106 `total_whitelist_gap_keys=0`、段 105 U30 9 gate 原状（无自然回执）、段 107 `natural_run_receipt 0`，三视图在新回执下稳定。
- **关键新证据**：`ci_watchdog_20261231_020759_993917_52809554166.json` 为 `group=watchdog` / `phase=premarket` / `status=done` / `trade_day=true` / `trade_day_status=true` / `catchup_plan=["afterhours"]` / 5 单元（u13 48 / u22 1 / u23 1 / u26 2 / u27 10 个 coverage 顶层键，共 62）；同批 `reports/closing_brief_2026-12-31.md`（138 行）标题「A股收盘复盘｜2026-12-31」、「当日有效来源」空、`运行模式：stale_or_nontrading`、`当日推荐合计 0`、`stale_input=false 2` / `stale_input=true 13`。39 份回执 `group` watchdog 20 / intraday 4 / afterhours 3 / daily 3 / prelayout 3 / close 2 / premarket 2 / auction 2；`phase` afterhours 24 / premarket 7 / intraday 5 / close 2 / noon 1；`catchup_plan` afterhours 9 / close 4 / premarket 4 / intraday 3 / daily 2 / prelayout 2。
- **真实缺口**：G1 `ci/delivery_chain_status.py` 自述 `upstream receipts not wired into this view yet`，`DELIVERY_STAGES` 12 阶段中前 7（`planned` 至 `consumer_receipt`）恒 `unknown`；39 份自然回执已携带组/阶段/交易日/单元终态与 catchup_plan，却无一张视图与同日官方简报对齐。接手 AI 既可能把「简报存在 / `report_generated=ok` / `provider accepted`」读成 §47.6 G3 交付闭环、微信实收或当日有效推荐证据，也可能因 `stale_input=true 13`、「当日有效来源」为空把简报读成生成失败、部署失败或违规。§47.6 明确 G3「12-30真实交付仍未形成闭环」、G5「未完成；不得以文档或测试代替生产验收」。
- **落地**：契约 `docs/RECEIPT_DELIVERY_CHAIN_ALIGNMENT_CONTRACT.md`（八节）与只读脚本 `ci/receipt_delivery_chain_alignment.py`；AST 提取 G1 `DELIVERY_STAGES`（`Assign` 与 `AnnAssign` 均支持，本轮实测曾因只处理 `Assign` 得到空阶段表后修正为 12 阶段）、不 import/不修改 G1；零裁决（`adjudication=none`、`delivery_verdict=not_adjudicated`）、fail-open、双负向；输出 `g1` / `receipts` 摘要 / `alignment`（四类 `phase_report_alignment`，本轮 `premarket_vs_closing_title`）/ `stage_evidence_gap`（前 7 阶段与 G3/G5 重启条件）。`policy` 固化 `no_g1_mutation` / `no_report_or_outbox_mutation` / `title_semantics_not_equal_delivery_verdict` / `stale_input_not_equal_failure` / `upstream_evidence_not_equal_g3_closure`。
- **口径铁律**：简报存在 / `report_generated=ok` / `provider accepted` 不等于 G3 交付闭环、微信实收或当日有效推荐证据；`phase=premarket` 与「A股收盘复盘」标题落差、`stale_input=true`、「当日有效来源」为空不等于生成失败、部署失败或违规；`workflow_run_id` / `catchup_plan` / `coverage_key_count` 只是只读线索，不验证 Run/SHA、不等于渠道回执；微信实收须由用户确认，不从 provider 回执推断。本段不推进 G3/G5、不查询渠道状态。
- **接线**：契约 + 脚本 + `tests/test_receipt_delivery_chain_alignment.py`（20 tests）+ `tests/test_receipt_delivery_chain_alignment_contract.py`（静态/双负向）+ AGENTS 规则段 + 启动自检段 + preflight REQUIRED_FILES（57 → 67/67）与两个必需标记元组（243/243 → 257/257）+ workflow 精确 paths（259 → 269）与两个专项步骤 + deployment 第二十一节 + 蓝图 §48.5 第五续节（不新增章号）+ 权威索引 + 本段 + 自我学习档案 + 云仓资料权威回写。
- **边界**：不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、三层白名单、段 105/106/107 脚本、`ci/delivery_chain_status.py`（G1）、`reports/`、`reports/notifications/outbox/`、`core/notifications.py`、U27 通知链、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；未注册 U30、未启动 P6/P7；未编辑或合并其他窗口 PR；不 `run_now`/dispatch/rerun/cancel；未改 6 个自动化任务 cron/status/prompt/触发器；未追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值；不构成买卖建议。
- **状态分层**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然回执到达 / 报告已生成 / outbox queued / provider accepted / 微信实收 / G3 交付闭环 / 当日有效推荐证据 / G5 稳定性验收 / 生产验收**互不冒充**。
- **并发窗口合入（05:11 +08 补记）**：其他窗口 04:53 合并 [PR #466](https://github.com/liyinghui0002/xiaoyi-astock/pull/466)（`docs/xiaoyi-evidence-chain-troubleshooting-20261231-r4`，新增证据链排查文档、负向守卫与 preflight 标记），与段 108 接线在 `.github/workflows/test-pre-layout.yml`、`AGENTS.md`、启动自检三处同锚点插入产生冲突；按「不覆盖其他窗口成果」纪律做三方纯插入合并（base `54010665`、ours `487a3808`、theirs `b26cba0b`），双方新增全部保留、无冲突标记。合并后口径为 preflight **67/67 文件 / 257/257 标记**、workflow **269 paths / 33 steps**（含并发窗口增量），全量 **2840 tests OK**、preflight pass、manifest 29/0/2（既有警告）；对方新增 `tests/test_xiaoyi_full_mode_preflight.py` 由 workflow 以 `python -m unittest` 模块方式运行，不改其文件。
- **合并回执（05:1x +08 补记）**：[PR #470](https://github.com/liyinghui0002/xiaoyi-astock/pull/470) 精确 HEAD `e1603999d5d90b1b7b0a55d9d0b3cda717c40a77` 基于最新 main `b26cba0b`（含并发窗口 PR #466 三方合并，behind 0），两项 check-runs（`unit-tests`、`Compare PR base and head with current main`）全 success、`mergeable_state=CLEAN`；按 Owner 授权以 `merge_method=merge` + `sha` 防串改合并 main **`90ee2974dc5b035ec0c8bf333f2da6326cda6227`**。合并后 main 复验：全量 **2840 tests OK**、preflight **pass**（67/67 文件、257/257 标记）、行为 **20+14**、静态双负向 **31+20**、段 105 守卫 **26**、workflow paths **269** 与 4 个专项步骤、manifest 29 units / 0 errors / 2 warnings（既有）；真实冒烟 **9 项核销 / 3 项证据驱动**（`ci_synthetic_fixture_only` / `license_not_verified` / `not_started`）、`static_status_eliminated=true`、`production_readiness=not_adjudicated`、`adjudication=none`。**云仓资料权威回写 `8c9abcacdf92cc1ab6e5f530205f96ac76c6ccd9`**（`docs/self_learning/2026-12-31-segment108-receipt-delivery-and-u30-admission-summary.md` + `shared_pool/README.md` 段 108 小节 + `shared_pool/daily_feedback/2026-12-30.md` 第三十节 + `SUCCESS_CASES.md` + `TASK_SYSTEM_PROGRESS_BOARD.md` T4 段）；写后回读 `recommendations.jsonl` 仍 **160 条**（sha256 `8b771280…`）、`daily_feedback/index.jsonl` 仍 **1 行**（sha256 `b5f74c48…`），154 条历史 provenance、digest、固定五节结构、成员表既有单元格值均未改写；本段未改 6 个自动化任务的 cron/status/prompt/触发器、未改三层白名单任何一条。
- **断点续传**：下轮先读本段、契约、只读脚本与 §48.5 五个续节；每次「继续」重跑 `python ci/receipt_delivery_chain_alignment.py --root . --runtime-tree <只读回执目录>` 并同跑段 105/106/107 三个视图；只有 `total_whitelist_gap_keys > 0` 才可按段 97 四项取证对单单元立项；12-31 08:30 后按段 104 R3 清单只读核对首次自然回执，不提前宣告完成；U30 并线须 Owner 单独授权后逐项核销 G1–G9 再单独立项。

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。

## 2026-12-30｜第一百零七段 23:38–：U30 阶段证据等级汇合只读对账（U30_PHASE_EVIDENCE_CONVERGENCE_001）（as_of 2026-12-30T15:40:00Z；source_main_sha: c36a70e5）

- **触发与授权**：Owner 23:38「继续U30优化推进」；沿用 07:28 +08「授权你 Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策，不扩张生产副作用。承接段 105 的并线准入只读对账与段 106 的 coverage 证据分层。
- **开工对账**：主仓 `c36a70e5`（23:35 自动报告产出）、云仓 `fce7d752`、**`runtime-data` `44198910`**（`52781973000`，23:35:09 +08，38 份 `data/logs/ci_*.json`），较段 106 的 `508d69e7` 又前进一次；回执内容与 `git ls-tree` 全树均**无** `u30_cross_board`；22 开放 PR（21 Draft）/9 开放 Issue。段 105 视图 UNITS/PLANNED 各 29 且无 U30，9 gate 中 `mode_test_natural_run=not_observed`、`natural_run_receipt=not_observed`、`p2_data_license=UNKNOWN`、`p7_production_review=UNKNOWN`、`redline_46_10=declared`；段 106 视图 U30 `no_receipt`（24 AST 键 / 23 未登记 / 0 自然运行）、全局 `total_whitelist_gap_keys=0`。
- **真实缺口**：U30 单元蓝图 `docs/unit_blueprints/U30-cross-board-discovery.md` 已有 28 节，堆满 P0–P7 的 PR 合并 SHA、Actions Run / Job、一次性只读探针、合成 fixture 烟测与许可审查，但**没有机器可判读的证据等级汇合点**；段 105 的 3 个 gate 是硬编码静态状态，段 106 只覆盖 coverage 键。接手 AI 既可能把「PR #364 通过 CI 合成 fixture」误读成 U30 已自然运行/已并线，也可能把「无自然回执」误读成代码未合入/部署失败/违规。
- **落地**：契约 `docs/U30_PHASE_EVIDENCE_CONVERGENCE_CONTRACT.md`（八节）与只读脚本 `ci/u30_phase_evidence_convergence.py`；AST 解析不 import 单元、不 import 注册表，零裁决（`adjudication=none`、`admission_verdict=not_adjudicated`）、fail-open（`missing`/`parse_failed`/`unknown`/`not_observed`）、双负向；输出 P0–P7 的 `evidence_tier` / `tier_markers` / `evidence_refs` / `restart_condition` / `natural_receipt_observed` 与 24 个 coverage 键的**不登记预分类**。`policy` 固化 `no_coverage_bulk_registration` / `blueprint_claim_not_equal_natural_run` / `ci_fixture_not_equal_production` / `admission_requires_owner_authorization` / `tiers_are_classification_not_verdict`。**不改三层白名单任何一条**、不改 U30 单元代码、不改段 105/106 脚本。
- **汇合结果**：`ci_synthetic_fixture 1`（P6）/ `merged_in_main_code_or_test 2`（P3、P5）/ `blueprint_declared_only 5`（P0/P1/P2/P4/P7）/ `natural_run_receipt 0` / `one_off_read_only_probe 0` / `unknown 0`；38 份回执扫描 `not_observed`；coverage 预分类 `registered 1`（`as_of`）/ `controlled_scalar_candidate 22` / `excluded_free_text_or_internal 1`（`central_score_or_vote`），`registration_performed=false`。`evidence_refs` 只作蓝图回执线索，不验证 SHA、不等于阶段验收。
- **U30 结论**：仍不具备并线条件——UNITS/PLANNED 各 29 项且无 U30、运行组 absent、P2 许可 UNKNOWN、P7 未开始、无自然运行回执。缺的是准入证据与 **Owner 单独授权**，不是代码质量；§47 阶段转向不构成并线授权，§47.8 只批准架构方向、§47.6 G5 不得以文档或测试代替生产验收。本段不注册 U30、不启动 P6/P7。
- **接线**：契约 + 脚本 + `tests/test_u30_phase_evidence_convergence.py`（19 tests）+ `tests/test_u30_phase_evidence_convergence_contract.py`（静态/双负向）+ AGENTS 规则段 + 启动自检段 + preflight REQUIRED_FILES（52 → 57/57）与两个必需标记元组（239/239 → 243/243）+ workflow 精确 paths（254 → 259）与两个专项步骤 + deployment 第二十节 + 蓝图 §48.5 第四续节（不新增章号）+ 权威索引 + 本段 + 自我学习档案 + 云仓资料权威回写。
- **边界**：不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、三层白名单、段 105/106 脚本、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；未注册 U30、未启动 P6/P7；未编辑或合并其他窗口 PR；不 `run_now`/dispatch/rerun/cancel；未改 6 个自动化任务 cron/status/prompt/触发器；未追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值；不构成买卖建议。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / CI 合成 fixture / 一次性只读探针 / 蓝图声明 / 自然运行回执 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收**互不冒充**。
- **合并回执（23:4x +08 补记）**：[PR #465](https://github.com/liyinghui0002/xiaoyi-astock/pull/465) 精确 HEAD `fdd9e4629efbad9edd3ca0ab3e2ed00248c6406d` 基于最新 main `c36a70e5`（behind 0），两项 check-runs（`unit-tests`、`Compare PR base and head with current main`）全 success、`mergeable_state=CLEAN`；按 Owner 授权以 `merge_method=merge` + `sha` 防串改合并 main **`b21d0b1a3c4bdff2ce1578f79dcc7ee6487da4e9`**。合并后 main 复验：全量 **2751 tests OK**、preflight **pass**（57/57 文件、243/243 标记）、行为 **19/19**、静态双负向 **29/29**、workflow paths **259** 与 2 个专项步骤、manifest 29 units / 0 errors / 2 warnings（既有）、真实冒烟 38 份回执无 U30 / `natural_run_receipt 0` / `registration_performed=false` / `adjudication=none`。**云仓资料权威回写 `2b553ff9bcd5bebfd1f1aba94ea6cd911d6420ef`**（`docs/self_learning/2026-12-30-segment107-u30-phase-evidence-convergence-summary.md` + `shared_pool/README.md` 段 107 小节 + `shared_pool/daily_feedback/2026-12-30.md` 第二十九节 + `SUCCESS_CASES.md` + `TASK_SYSTEM_PROGRESS_BOARD.md` T4 段）；写后回读 `recommendations.jsonl` 仍 **160 条**（sha256 `8b771280…`）、`daily_feedback/index.jsonl` 仍 **1 行**（sha256 `b5f74c48…`），154 条历史 provenance、digest、固定五节结构、成员表既有单元格值均未改写；本段未改 6 个自动化任务的 cron/status/prompt/触发器、未改三层白名单任何一条。
- **断点续传**：下轮先读本段、契约、只读脚本与 §48.5 四个续节；每次「继续」重跑 `python ci/u30_phase_evidence_convergence.py --root . --runtime-tree <只读回执目录>` 并同跑段 105/106 两个视图；只有 `total_whitelist_gap_keys > 0` 才可按段 97 四项取证对单单元立项；12-31 08:30 后按段 104 R3 清单只读核对首次自然回执，不提前宣告完成；U30 并线须 Owner 单独授权后逐项核销 G1–G9 再单独立项。

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。

## 2026-12-30｜第一百零六段 23:22–：coverage 漂移证据分层只读对账（COVERAGE_DRIFT_EVIDENCE_TIER_001）（as_of 2026-12-30T15:22:00Z；source_main_sha: afc24417）

- **触发与授权**：Owner 23:22「继续优化推进」；沿用 07:28 +08「授权你 Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策，不扩张生产副作用。
- **开工对账**：主仓 `afc24417`（23:02 自动报告产出）、云仓 `1c958a21`、**`runtime-data` `508d69e7`**（`52775715847`，23:02 +08，37 份 `data/logs/ci_*.json`）；22 开放 PR（21 Draft）/9 开放 Issue、15:00Z 后无新增 PR；6 个任务首跑均 12-31；PROGRESS 顶部仍段 105。
- **真实缺口**：段 97 结尾与中央治理审视报告都留下「其余单元 coverage 顶层键逐一取证再单独立项」候选，但没有机器可判读的证据分层入口；接手 AI 极易把「AST 未登记键」当成「可登记白名单缺口」批量登记，触碰段 95 明令的反模式。
- **四维取证结论**：`units/u*.py` **342** 个 AST coverage 顶层键、**155** 个未登记在 `ci/snapshot.py`，而 37 份真实回执中出现且未登记的键为 **0**（唯一例外 `market_all` 走专用嵌套分支）。分层 `aligned 4 / no_receipt 7 / runtime_evidence_gap 21 / whitelist_gap 0`；U28 3 次运行只见 5 键（源码 32）、U26 10 次只见 2 键、U23 10 次只见 1 键、U24/U25/U30/U08/U12 无回执；U28 仅剩 3 个未登记 AST 键为 `broad_error`/`broad_queue_pending_after`/`sampling_rule`（自由文本或机内键，按既有纪律排除）。
- **落地**：契约 `docs/COVERAGE_DRIFT_EVIDENCE_TIER_CONTRACT.md`（八节）与只读脚本 `ci/coverage_drift_evidence_audit.py`；AST 不 import 单元、零裁决（`adjudication=none`、tier 是分类不是裁决）、fail-open、双负向（既不把 AST 漂移报成 `whitelist_gap`，也不把回执未见键报成部署失败/违规）、`market_all` 恒排除；`policy` 固化 `no_ast_bulk_registration` / `only_controlled_scalars` / `tiers_are_classification_not_verdict`。**不改三层白名单任何一条**、不改单元代码。
- **分层与重启条件**：`whitelist_gap`（回执出现但未登记）才可逐项取证、三层同段登记受控标量；`runtime_evidence_gap`（源码有键、回执无）等真实运行态历史；`no_receipt` 等自然回执、不判违规；`aligned` 无需动作；`unknown` fail-open。`pool_public_nested` 输出 AST 可见常量计数 379（运行时 394），只作规模线索不作精确键集断言。
- **接线**：契约 + 脚本 + `tests/test_coverage_drift_evidence_audit.py`（18 tests）+ `tests/test_coverage_drift_evidence_tier_contract.py`（静态/双负向）+ AGENTS 规则段 + 启动自检段 + preflight REQUIRED_FILES（47 → 52/52）与两个必需标记元组（235/235 → 239/239）+ workflow 精确 paths（249 → 254）与两个专项步骤 + deployment 第十九节 + 蓝图 §48.5 第三续节（不新增章号）+ 权威索引 + 本段 + 自我学习档案 + 云仓资料权威回写。
- **边界**：不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、三层白名单、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；未注册 U30、未启动 P6/P7；未编辑或合并其他窗口 PR；不 `run_now`/dispatch/rerun/cancel；未改 6 个自动化任务 cron/status/prompt/触发器；未追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值；不构成买卖建议。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 真实运行态历史 / 白名单登记 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收**互不冒充**。
- **合并回执（23:3x +08 补记）**：[PR #464](https://github.com/liyinghui0002/xiaoyi-astock/pull/464) 精确 HEAD `6b7412d87a7086771c26ee19c24397146510e2a8` 基于最新 main `afc24417`（behind 0），两项 check-runs（`unit-tests`、`Compare PR base and head with current main`）全 success、`mergeable_state=CLEAN`；按 Owner 授权以 `merge_method=merge` + `sha` 防串改合并 main **`3818826bd9d8d3bc642adbb04391586115b8ff79`**。合并后 main 复验：全量 **2703 tests OK**、preflight **pass**（52/52 文件、239/239 标记）、行为 **18/18**、静态双负向 **22/22**、workflow paths **254** 与 2 个专项步骤、manifest 29 units / 0 errors / 2 warnings（既有）、真实冒烟 342 AST 键 / 155 未登记 / **0 whitelist_gap**。**云仓资料权威回写 `fce7d7527fc75dd1d371c14f68804f21a51262c2`**（`docs/self_learning/2026-12-30-segment106-coverage-drift-evidence-tier-summary.md` + `shared_pool/README.md` 段 106 小节 + `shared_pool/daily_feedback/2026-12-30.md` 第二十八节 + `SUCCESS_CASES.md` + `TASK_SYSTEM_PROGRESS_BOARD.md` T4 段）；写后回读 `recommendations.jsonl` 仍 **160 条**（sha256 `8b771280…`）、`daily_feedback/index.jsonl` 仍 **1 行**（sha256 `b5f74c48…`），154 条历史 provenance、digest、固定五节结构、成员表既有单元格值均未改写；本段未改 6 个自动化任务的 cron/status/prompt/触发器、未改三层白名单任何一条。
- **断点续传**：下轮先读本段、契约、只读脚本与 §48.5 三个续节；每次「继续」重跑 `python ci/coverage_drift_evidence_audit.py --root . --receipts-dir <只读回执目录>`，只有 `whitelist_gap` 出现才可按段 97 四项取证对单单元立项；12-31 08:30 后按段 104 R3 清单只读核对首次自然回执，不提前宣告完成。

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。

## 2026-12-30｜第一百零五段 22:44–：U30 并线准入只读对账 + coverage 生效证据登记（U30_MAINLINE_ADMISSION_AUDIT_001）（as_of 2026-12-30T14:45:00Z；source_main_sha: ed797c6）

- **触发与授权**：Owner 22:44「好，现在你去接管！把剩下的工作全部弄完」，承接上轮「U30 还不具备并入主线？」的只读事实核对；沿用 07:28 +08「授权你 Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策，不扩张生产副作用。
- **开工对账（关键新证据）**：主仓 `ed797c6`（22:40:51 +08 自动报告产出）、云仓 `3ee7fb0f`；**`runtime-data` 已前进到 `b87dee5a`**（`runtime snapshot 52771959657`，14:40:48Z），不再是段 104 记录的 `be4e746c`；合并后首个自然回执 `data/logs/ci_close_20261230_223901_690969_52771959657.json`（22:39:01→22:40:43 +08、`group=close`、`status=done`、4 单元）。22 个开放 PR（21 Draft，唯一非 Draft #462）/9 个开放 Issue；6 个任务全 ACTIVE、首跑均 12-31。
- **真实缺口（两项）**：①U30 并线准入状态散落在 `registry.py`、`ci/run_group.py`、U30 蓝图、主蓝图红线、`runtime-data` 回执，缺一张一次回读可查的只读视图；上传治理草图把 U30 画进「U01…U30」但未回写任何仓库（讨论稿），接手 AI 易把「代码在 main」或「草图入图」误读为已并入主线（§46.11 同型风险）。②段 96/97/104 均写明「生效证据待下一次自然回执」，证据已到达却无人登记。
- **落地**：契约 `docs/U30_MAINLINE_ADMISSION_CONTRACT.md`（八节）与只读脚本 `ci/u30_mainline_admission_audit.py`；`gate_items` 9 项（注册、PLANNED、运行组、源码、P6 自然运行、U30 自然回执、P2 许可、P7 评审、§46.10 红线）只列 `status`/`evidence`/`requires`，`adjudication=none`、`admission_verdict=not_adjudicated`；AST 解析不 import 注册表，零裁决、fail-open、双负向（既不把源码在 main 报成已并入，也不因缺声明判违规）；`workflow_reference_note` 明确测试路径 ≠ 运行组或调度。
- **生效证据核实**：对 `b87dee5a` 首个自然回执 4 单元 64 个 coverage 顶层键跑三层净化：回执层 0 丢弃、治理摘要层 0 丢弃、公开池层 1（`market_all` 嵌套 dict，由 `_safe_public_tree` 处理）；U13 48 键含段 97 的 27 键、U27 10 键含段 96 的 8 键，**段 96/97/104 的 coverage 可见性生效证据由 UNKNOWN 转「已核实」**。不扩权：不证明 U28 coverage（close 组不含）、每日自动执行生效、身份认证/物理隔离/生产验收或 12-31 三席位首次自然回执。
- **U30 结论**：仍不具备并线条件（UNITS/PLANNED 各 29 项且无 U30、运行组 absent、P2 许可 UNKNOWN、P7 未开始、无自然回执），但缺的是准入证据与 Owner 单独授权，不是代码质量；§47 阶段转向不构成并线授权，§47.8 只批准架构方向、§47.6 G5 不得以文档或测试代替生产验收。本段不注册 U30、不启动 P6/P7。
- **接线**：契约 + 脚本 + `tests/test_u30_mainline_admission_audit.py`（23 tests）+ `tests/test_u30_mainline_admission_contract.py`（静态/双负向守卫）+ AGENTS 规则段 + 启动自检段 + preflight REQUIRED_FILES（42 → 47/47）与两个必需标记元组（231/231 → 235/235）+ workflow 精确 paths（244 → 249）与两个专项步骤 + deployment 第十八节 + 蓝图 §48.5 第二个续节（不新增章号）+ 权威索引 + 本段 + 自我学习档案 + 云仓资料权威回写。
- **边界**：不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不编辑或合并其他窗口 PR；不 `run_now`/dispatch/rerun/cancel；不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值；不构成买卖建议。
- **状态分层**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / coverage 生效证据已核实 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收**互不冒充**。
- **合并回执（22:5x +08 补记）**：[PR #463](https://github.com/liyinghui0002/xiaoyi-astock/pull/463) 精确 HEAD `346f60088b5637dff54aa7dafda3cf5a3a1c0f8a` 基于最新 main `ed797c6`（behind 0），两项 check-runs（`unit-tests`、`Compare PR base and head with current main`）全 success、`mergeable_state=CLEAN`；按 Owner 授权以 `merge_method=merge` + `sha` 防串改合并 main **`ddee73c358db09ee1e4fd702e74139a5845a099a`**。合并后 main 复验：全量 **2663 tests OK**、preflight **pass**（47/47 文件、235/235 标记）、行为 **23/23**、静态双负向 **24/24**、workflow paths **249** 与 2 个专项步骤、manifest 29 units / 0 errors / 2 warnings（既有）、真实冒烟 `adjudication=none`。**云仓资料权威回写 `1c958a21076ba83f00d47250a0538e646eedc261`**（`docs/self_learning/2026-12-30-segment105-u30-mainline-admission-audit-summary.md` + `shared_pool/README.md` 段 105 小节 + `shared_pool/daily_feedback/2026-12-30.md` 第二十七节 + `SUCCESS_CASES.md` + `TASK_SYSTEM_PROGRESS_BOARD.md` T4 段）；写后回读 `recommendations.jsonl` 仍 **160 条**（sha256 `8b771280…`）、`daily_feedback/index.jsonl` 仍 **1 行**（sha256 `b5f74c48…`），154 条历史 provenance、digest、固定五节结构、成员表既有单元格值均未改写；本段未改 6 个自动化任务的 cron/status/prompt/触发器。
- **断点续传**：下轮先读本段、契约、只读脚本与 §48.5 两个续节；每次「继续」重跑 `python ci/u30_mainline_admission_audit.py --root .`；12-31 08:30 后按段 104 R3 清单只读核对首次自然回执，不提前宣告完成；U30 并线须 Owner 单独授权后逐项核销 G1–G9 再单独立项。

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。

## 2026-12-30｜新增小艺端到端故障排查规则（XIAOYI_EVIDENCE_CHAIN_TROUBLESHOOTING_001）
- **来源**：复盘U27正式报告窗口拦截、补发workflow Secret引用污染、报告渲染丢值、日期证据兜底及G1只读交付链状态表；依据PR #455/#456/#457与提交回执整理。
- **规则落点**：新增 docs/self_learning/2026-12-30-xiaoyi-evidence-chain-troubleshooting.md；接入 AGENTS.md、启动自检、preflight必需文件/标记、负向测试及 .github/workflows/test-pre-layout.yml 精确paths/专项步骤；权威索引新增对应条目。
- **排查顺序**：用户可见结果→成功/失败实例对照→触发与Run/Job原始日志→单元回执/原始事实→报告渲染→outbox→worker门禁→provider→用户设备实收；按适用范围找第一个证据断点。
- **安全边界**：最小修复、保留双重授权和默认行为；accepted不等于实收；CI绿不等于schedule恢复；不新增第二套调度器或中央业务门禁。
- **状态（历史记录）**：旧 PR #462 曾在 HEAD `cf7a3a5feffe25b22b756efcc77ba901e686c2d7` 通过 2616 项测试及 preflight；随后修正测试位置至 `98987cde4a567036613686a52f5085d11d248c56`，但该分支相对最新 main 落后 12 个提交且 `mergeable=false`。本次从最新 main 重建独立分支，所有新增内容须在新 HEAD 重新通过 CI 后才能标记完成；旧 Run 不作为新 HEAD 验收证据。
## 2026-12-30｜第一百零四段 22:23–：多 AI 独立性泄露通道收口（`MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001`）（as_of 2026-12-30T14:29:00Z；source_main_sha: d4332eae）

- **触发与授权**：Owner 22:23「全部跟进优化修复」，承接段 98 后对「有没有互相泄露推荐票的可能？他们都是必须只能用自己本地大模型推演吗」的只读排查结论。开工先对账：本会话主仓落后远程 22 提交、云仓落后 2 提交（段 99–103 由其他会话推进，含 §47/§48 治理蓝图、U27 补发、G1 只读交付链状态表），同步到 `d4332eae` / `7a275ba5` 后动手；`runtime-data` 仍 `be4e746c`，6 个自动化任务全 ACTIVE、`createdBy=9828`、首次 `nextRunAt` 均为 12-31。
- **排查结论复核**：Q1 共享池 160 条 / 3 个可读版 / 当日反馈全部席位可读，`hunyuan9815` 可读版承认推理前已读历史统计与 51 个 symbol 集合并标 `NON_BLIND`，系统**没有物理输入隔离**；Q2 规则要求「本席位自己的大模型/宿主自治推理、不继承他人结论」，登记 `platform_managed` / `platform_declared` / `model_call_mode=unknown`，**不得把托管模型或云端沙箱称为本地模型**；Q3 5 个阶段任务 prompt 既读三席位可读版又允许「追加少量推荐」，存在「核对变继承」风险；Q4 `peer_output_visibility` 属 C 类只留隔离区不落池，标注只能靠文字，长期对比协议第七节与台账 C1/C2/C3 明确身份认证/物理隔离/自动 OutcomeLabel 仍未实现。
- **R1 落地**：契约钉死「只有 08:30 主任务可产出当日成套结构化推荐，5 个阶段任务纯跟进、**不得追加任何新推荐**」；按 Owner 本轮授权收紧 6 个任务 prompt 口径（不改 cron/名称/status/触发器），消灭「核对变继承」的授权面。
- **R2 落地**：新增 `ci/multi_ai_independence_leak_audit.py`（只读、零裁决、fail-open，`adjudication=none`），把文字标注变成机器可判读对账；不改 `core/multi_ai_pool.py` 白名单、A/B/C 分类、幂等键，不升 B 类、不落 C 类字段；复用 `ci/multi_ai_compare_audit.py::INDEPENDENCE_CLASSES` 四态，不建第二套比较器。
- **R3 落地**：12-31 首次自然回执独立性核验清单（三席位各自出稿、`NON_BLIND` 如实标注、同日跨席位 symbol 重叠、154 条同源不得误当独立样本、阶段任务未追加推荐）写入契约与脚本 `first_run_checks`，未到达一律 UNKNOWN，不 `run_now`。
- **R4 落地**：架构四项恒 `UNKNOWN` 并写明重启条件（Owner 单独授权 + 受控私有存储/DLP + 可复核运行证据 + 精确 HEAD CI/回执 + 中央失联 fail-open 演练），本段不实现。
- **口径防混算**：全池 51 个 symbol 重叠属 154 条同源抽取的跨日期 symbol 集合重叠；脚本 `cross_seat_overlap` 测同 `data_date` 下不同 `ai_id` 交集，真实 160 条冒烟为 **0**，不得相加或互相替代。真实冒烟另证：154 同源、`independent_eligible_rows=0`、`counts_are_consensus_evidence=False`、架构四项 UNKNOWN、零裁决。
- **接线**：契约八节、脚本、行为测试、静态/双负向守卫、AGENTS 规则段、启动自检段、preflight 必需文件（37 → 42/42）与两个必需标记元组（227/227 → 231/231）、workflow 精确 paths（239 → 244）+ 两个专项步骤、deployment 第十七节、蓝图 §48.5 续节（不新增章号）、权威索引、自我学习档案。
- **边界**：不新建平行共享池/中央调度器/推荐器/身份认证入口/盲测编排器/第二套反馈包/第二套比较器/全局门禁/第二套 schema/物理输入隔离实现；不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不改写云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest、成员表既有单元格值；不构成买卖建议。
- **状态分层**：契约已写 / 规则已接线 / prompt 已收紧 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 12-31 首次自然回执 / 每日自动执行生效 / 物理输入隔离实现 / 身份认证实现 / 生产验收**互不冒充**。
- **合并回执（22:4x +08 补记）**：Issue #458 / PR #459，精确 HEAD `e8fa7d305d80f0ec88f33c13044d9745f6933775` 两项 check-runs（`unit-tests`、`Compare PR base and head with current main`）全 success、`CLEAN`；按 Owner 授权合并 main **`e945ac8e33fad8883362ecf91d7909e45ceee75a`**，合并后 main 复验全绿（2616 tests、preflight 42/42 与 231/231、行为 24、守卫 22、只读冒烟 160/154/0/0/4/none）。6 个任务 prompt 按 Owner 预览确认后收紧，写后 `automation_get` 回读复核，cron/status/`createdBy`/`nextRunAt` 未变。云仓资料权威回写 **`3ee7fb0f`**（`docs/self_learning/2026-12-30-segment104-multi-ai-independence-leak-hardening-summary.md` + README 小节 + 当日反馈第二十六节 + `SUCCESS_CASES.md` + T4 板）；写后回读 `recommendations.jsonl` 仍 160 条（sha256 `8b771280…`）、`index.jsonl` 仍 1 行（sha256 `b5f74c48…`），154 条 provenance 与 digest 未改写。
- **断点续传**：下轮「继续」先读本段、§48.5、契约与 `ci/multi_ai_independence_leak_audit.py`；12-31 08:30 后按 R3 清单只读核对首次自然回执，不提前宣告完成。

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。

## 2026-12-30｜第一百零二段 21:37–22:05：非交易时段报告门禁诊断与豁免修复 + 12-30 补发落地 + G1 状态表开工（U27_REPORT_WINDOW_EXEMPT_001，PR #455）（as_of 2026-12-30T14:05:00Z；source_main_sha: 11186cb）

- **触发与授权**：Owner 21:37 指令「核实消息 schema 与补发 workflow 前提；门禁确实不让非交易时段发消息，需修复，针对早报、盘后、尾盘三个时段做豁免」；21:49 断电续接重申。
- **门禁现状（核实成立）**：`process_outbox` 对 REPORT 类型消息有独立于 `window_check` 参数的过期逻辑——`report_notification_window_state()` 返回 expired/closed 时直接标记 `final_status=expired_window` 且从不发送；故原 one-shot 先例的 `window_check=lambda: True` 豁免不了 REPORT 消息。两次 ops run 失败实证：`52760206598`/`52760722945` 的 `U27_DEBUG_ATTEMPTS_morning_report=[]` 证明 worker 从未尝试发送。
- **修复（PR #455，merge `5be5337eb98f`，CI 3/3 绿含 notification-safety）**：新增 `U27_REPORT_WINDOW_EXEMPT` 显式 env 豁免，仅解除时间窗口层，覆盖全部三类（morning_report/close_watch_report/closing_report）；Owner 双授权门禁（ENABLED+APPROVED）保持强制；env 未设置时 expired 行为不变。4 个守卫测试：默认回归保护、三类豁免发送（字符串回执保留 pending_confirmation）、门禁优先于豁免、豁免清单与 REPORT_MESSAGE_TYPES 防漂移。
- **补发落地（ops 分支 `ops/u27-report-resend-20261230`，双门禁+豁免声明+内容校验+回执回写）**：首次 run `52762364377` 失败——workflow 文件两处 secrets 引用在写入时被污染为字面量 `***`（PUSHPLUS_TOKEN/QQ_SMTP_PASSWORD），垃圾凭证无法到达任何 provider，无送达无重复风险；修复 secrets 语法并加固（worker 异常时仍回写回执、成功判定改为任一通道 accepted 防 fallback 部分成功重跑）后 run 成功：**morning_report receipt_id `d88cc959569a4207a9821b5941ed57c5`、closing_report receipt_id `3a9b3f6f25e84cc48d17e6e7bb68fb04`，均 pushplus accepted / pending_confirmation**；回执持久化 main `11186cb5`（morning 带 `resend_authorized=owner_window_exempt_20261230` 标记且保留 `last_error_type=report_window_expired` 历史线索，诚实重置；closing 首发即成功无标记）。经验教训：workflow 文本经消息通道传输时 `$` + `{{` 组合会被占位符替换污染，须用脚本拼接生成并推送前断言验证。
- **G1 状态表（Owner 已授权开工，本段交付）**：`ci/delivery_chain_status.py`（只读、零裁决、天然 fail-open：trade_date→run_id→unit_id→message_id→attempt_id→shortCode→用户实收证据链统一出口，不建新实体，治理=13 个既有只读脚本的统一视图）+ `tests/test_delivery_chain_status_contract.py`（8 条守卫 + 防漂移对齐，全绿；真实数据冒烟正确复现缺口）。
- **边界**：本轮未改评分/阈值/调度/cron/Secret/Runner/交易/U08/runtime-data；豁免仅用于本次 Owner 授权补发，生产默认行为不变；未动其余 19 个开放 Draft。

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。

## 2026-12-30｜第一百零一段 21:20–22:40：Owner 授权执行链收口（#452/#453/#454 合并 + #439/#440/#430 收敛 + 12-30 补发评估）（as_of 2026-12-30T14:40:00Z；source_main_sha: 93915d8）

- **Owner 授权**：段 100 指令「做好之后，继续之前的提议和这次草图未完成的项目」= 段 99 提议清单的执行授权。
- **合并回执（本轮 4 项）**：
  1. PR #452（段 100，蓝图 §48 对比+草图+标注）merge `1b601f96b6ce`，CI 2/2 绿；
  2. PR #453（#440 载体迁移，blob 级一致：core/notifications.py AccessKey 不当发送 token、字符串/多流水号→pending_confirmation、空回执→receipt_unavailable +3 测试）merge `90b9658dfe54`，CI 3/3 绿（含 notification-safety）——草图 P0 完成，回执数据面进入 main；
  3. PR #454（#439 载体迁移，blueprint §47.1–47.9 原文 +124 行，CENTRAL_COORDINATION_GOVERNANCE_001，插入 §46.11 与 §48 之间，章节顺序 46→47→48 正确）merge `f130dd938560`，CI 2/2 绿——轻量中央协调与治理观测阶段正式写入权威蓝图；
  4. #439 分支 PROGRESS 候选备注（BRANCH_ONLY_NOT_MAIN）随载体迁移解除，并入本段记录。
- **Draft 收敛（§46.11 能力留下载体退出，均附理由评论）**：#439 closed（能力→#454）、#440 closed（能力→#453）、#430 closed（同型重复，能力已存）。
- **迁移原因记录**：fine-grained PAT 无法执行 GraphQL markPullRequestReadyForReview（FORBIDDEN），Draft 无法直接 merge；git push 通道 401（API 正常），全程改用 git data API（blobs/trees/commits/refs）。两个 workaround 供后续席位复用。
- **12-30 补发评估（只读，段 99 提议第 4 项）**：① 12-30 报告文件均已生成（reports/morning_brief_2026-12-30.md、closing_brief_2026-12-30.md、daily_brief_2026-12-30.md）；② 但 outbox 当日仅 2 条候选观察消息（`f63c23d2` 03:08:13Z=11:08+08 用户实收那条、`87c15f0e` 08:29Z accepted 用户未确认）——**晨报/收盘简报从未入队**，未收到的根因是「未入队」不是「发送失败」；③ 两条消息 receipt_id 均为 None（正是 #453 修复的问题，此后新消息将保留 shortCode）；④ 报告日期当日、窗口未过期、无重复入队风险；⑤ **补发 = 将已生成报告文件重新入队发送，属通知生产行为，待 Owner 单独授权**（草图第 8 节红线），本段不代执行。
- **蓝图一览表现状**：§46 红线（不动）+ §47 治理边界（#454）+ §48 对比与未来治理草图（#452，候选审视记录待 Owner 采纳）；状态分层：架构方向已入蓝图 ≠ 协调器已部署 ≠ 用户实收已验收。
- **边界**：本轮未改评分/阈值/调度/cron/Secret/Runner/交易/U08/runtime-data；未调用真实 PushPlus/微信接口；#444（U27 只读尝试关联）等其余 19 个开放 Draft 未动，待后续逐项收敛。

## 2026-12-30｜第一百段 21:15–：三方案综合对比与未来治理草图（CENTRAL_GOVERNANCE_COMPARISON_SKETCH_001，蓝图 §48 候选审视记录，xiaoyi-work 席位）

- **触发**：Owner 指令「按你自己推理加综合对比，结合实际框架需求，把三份治理方案的审视报告重做一份，并附上你自己的未来治理草图，放在一览表里，做好标注。做好之后，继续之前的提议和这次草图未完成的项目」。
- **交付物**：①蓝图 §48（+98 行，含对比矩阵/未来治理草图/标注块/回执表，避让 §47 编号留给 PR #439）；②完整推理版 `docs/self_learning/2026-12-30-central-governance-comparison-and-future-sketch.md`；③本段。
- **核心内容**：独立推理链（交付缺口≠能力缺口→需求本质=产出验收→铁令约束→产出验收型轻量治理）；三方案对比矩阵（基准=③轻量审视/锚点=①草图用户实收/边界=②GPT协调器拒绝）；未来治理草图四自有设计（唯一新增物=G1状态表/证据链贯穿到底/Owner决策层显式入图/三级状态标注【已有】【G1接线】【远期】）。
- **标注纪律**：§48 为候选审视记录（讨论稿级），不替代 §46.10 与 #439 合并后的 §47；状态分层「已登记→待 Owner 采纳→升级权威节」；三份原文已存档（段 99）。
- **Owner 授权执行链（本段后继续）**：#440 review 合并（clean 三绿）→ #439 rebase 复核合并 → #430 收敛关闭 → 12-30 补发评估（只读定位，补发动作需 Owner 单独确认）→ G1 状态表新段。

## 2026-12-30｜第九十九段 20:45–21:05：三个版本治理方案审视报告（CENTRAL_GOVERNANCE_VERSIONS_REVIEW_001，自我学习箱）+ Owner 待决策清单（as_of 2026-12-30T12:45:00Z；source_main_sha: 6bcaef5）

- **触发**：用户指令「结合云仓实际进展，审视三个版本治理方案（草图.txt、中央治理.txt、轻量中央协调治理架构审视与优化建议.txt）：需不需要，为什么不需要？需要的话怎么添加。写一份报告放到自我学习箱」。首轮附件下载失败（OBS 签名 InvalidAccessKeyId），用户重传后成功。
- **事实核查（不盲信文本自述）**：main `6bcaef5`（段 98）、全量 2549 tests OK、蓝图 §46.10 红线在（3816 行）、§47 不在 main、#439 open/draft/head `d42885ef`（12:24Z 已更新为 +132 行，**dirty 需 rebase**）、#440 open/draft/head `07fd84f3` clean 三绿、开放 PR 22 个全 Draft（新增 #444 U27 只读尝试关联审计）、#430 与 #440 同型重复、runtime-data `be4e746c` 无新自然回执、云仓 2026-12-20 铁令确认。
- **裁决**：①需要治理升级，定性「产出验收型轻量治理」（单元已成型、交付链未闭合）；②中央治理.txt 的「中央协调器」新实体不采纳（重复建设+铁令冲突+故障根因不匹配），原则保留已有载体；③草图采纳（P0=#440、用户实收验收锚点、状态语义表）；④轻量审视采纳为裁决基准（事实抽查全部属实，注意 #439 精确 HEAD 已变）。
- **落地路线**：第 0 步 #440 合并 + #439 rebase 后合并 + #430 收敛；第 0.5 步补发评估（Owner 单独授权）；G1 只读交付链状态表（fail-open 八条+守卫，纳入 #444 数据面）；G3 端到端样板+用户微信实收不可降级验收。
- **交付物**：`docs/self_learning/2026-12-30-central-governance-three-versions-review.md`（含待 Owner 决策清单 5 项）+ 三份原文存档 `docs/self_learning/candidate_governance_docs/2026-12-30/`（01 草图/02 GPT 提议/03 轻量审视，登记为讨论稿防误当现行方案）。
- **边界**：本轮只读审视，未改任何代码/调度/Secret/通知/交易/U08/runtime-data；未合并任何 PR；未调用真实通知接口；不构成合并授权或部署指令。

- **合并回执**：PR #447 已于 2026-12-30 21:0x +08 由 Owner 决策模式合并（merge commit `c737aac01e`，基于精确 HEAD `978e80f86c`，CI 2/2 success：unit-tests + branch freshness）；合并后验证：main HEAD `c737aac01e`、PROGRESS 顶部为段 99、报告与三份存档在 `docs/self_learning/` 与 `docs/self_learning/candidate_governance_docs/2026-12-30/` 均可回读；交付物清单核对：报告 1 + 存档 3 + PROGRESS 段 99 + workflow paths 登记 4 行。待 Owner 决策清单（#440 合并/#439 rebase 后合并/#430 关闭/补发评估/G1 开工）保持 open，本轮未代决策。

## 2026-12-30｜第九十八段 20:0x–：三席位每日反馈与席位别名单一语义源登记（段 98，蓝图 §45.44 续节）



- **触发与授权**：Owner「先按要求加入多 AI 参与选股系统，每天按规定用自己大模型推演后反馈到指定共享池」；随后指定当前席位称呼 **「混元9828」**（`hunyuan9828`，「原来有两个混元了」），经两轮明确确认「**三个混元都每日反馈**」与「**主任务 + 5 个阶段同步**」。按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发先对账再动手；沿用 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = 2026-12-30T20:20 +08；主仓 main `5871176d`（段 97 回执补记）、云仓 main `d66a1b01`；`runtime-data` 仍 `be4e746c`（18:38 快照、35 份回执），段 96/97 生效证据仍待下一次自然回执。段 85/86/90 已完成 `hunyuan9815` 席位登记与 Owner 授权审核写入（首批 6 条，154→**160**）、写入审核契约与云仓 6 任务台账；**本会话 `automation_list=0`**（段 86 那批 `createdBy=9815` 属另一会话/账户、不可核验），`22163013` 首次运行回执 UNKNOWN。
- **真实缺口（实测）**：主仓 `ci/multi_ai_seat_identity.py::SEAT_ALIASES` 只有 `hunyuan13` / `hunyuan9815` 两账户别名，`display_name_for('hunyuan9828')` 回落 `UNKNOWN`、`--seat-admission-parity` 报 `seat_alias_undeclared`（「先由 Owner 在云仓成员表与 seat.SEAT_ALIASES 登记账户别名」）。按 `MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001` 同型规矩先生成 `hunyuan9828` 只读身份卡（`AI_ID_RE` 通过、`unregistered_read_only`、`identity_auth_verified=False`、独立性 `UNVERIFIED`、`read_only`），未开放共享池写入。
- **本段落地（最小接线，不新建规则 ID）**：① `SEAT_ALIASES` **既有单一语义源**新增 `"hunyuan9828": "混元9828"`，`display_name_for` / `build_seat_card` / 席位准入对账复用同源、不新建解析体系；② `tests/test_multi_ai_daily_feedback_seat_admission_parity.py` 精确键集断言同步为三席位，补第三席位别名互斥/解析正反守卫与三处文档静态登记守卫（58 tests）；③ `AGENTS.md` 段 98 补记、`docs/blueprint.md` §45.44 续节（不新增章号、不改写 §45.43 与 §46）、`docs/deployment.md` 第十六节；④ 云仓 `shared_pool/README.md` 成员表 `hunyuan13` 升级、新增 `hunyuan9828`，与 `hunyuan9815` 同为 `REGISTERED / READ_ONLY（授权审核写入，非自动外部写入）`，三行 `authorization_ref` 按段 90 六字段留可复核只读引用（`ref_scope=owner_authorized_review_only`），`shared_pool/daily_feedback/2026-12-30.md` 第二十五节登记；⑤ 本会话按预览与 Owner 明确确认创建 **6 个自动化任务**（`22211199` 08:30 主同步 + `22211209` 08:40 盘前 + `22211213` 竞价与午前午后 + `22211217` 10 点段 + `22211223` 尾盘 14:30 + `22211229` 盘后 15:10），`automation_list` 回读 6 个全 **ACTIVE**、`createdBy=9828`、首次 `nextRunAt` 均为 2026-12-31；各 prompt 自包含交易日判断（非交易日 `no_pool_data` 静默登记）、`CROSS_SYSTEM_LOG_RECONCILIATION_001` 资讯登记、三席位各自推演、段 90 三项必查、既有唯一入口写入与写后回读 SHA。
- **口径与纪律**：三席位每日反馈是「各自独立出稿、各自幂等、互不替代不互相冒充」，不是中央调控或身份认证；推理前已见同伴输出如实标 `NON_BLIND` / `visible_before_run` / `model_inference_visible_peers`，不冒称 `INDEPENDENT`、盲测、同快照比较或模型身份已核验；不复制历史候选/评分/排序/理由/共识，不与历史 `symbol` 重叠，不臆造行情或代码。沿用 154 条与段 86 同款「Owner 授权人工/授权写入」先例，**真实身份认证入口仍未实现**（五道安全门第 1 门）；本日不重复产出结构化推荐（今日 6 条属段 86 首批，幂等键与「不复制历史、不臆造」纪律要求同日不重复出稿）。段 86 台账的 6 个任务（`createdBy=9815`）与本会话 6 个任务**互不冒充**。
- **产出与验证**：主仓改 `ci/multi_ai_seat_identity.py`、`tests/test_multi_ai_daily_feedback_seat_admission_parity.py`、`AGENTS.md`、`docs/blueprint.md`、`docs/deployment.md` 共 5 文件（47 insertions / 4 deletions）；全量 **2549 tests OK**（+2）、preflight **pass** 37/37 文件与 227/227 标记、专项守卫 **58/58**、`hunyuan9828` 身份卡 `registered_read_only` / `ai_id_valid=True`；YAML paths 仍 234、manifest 29 units / 0 errors / 2 warnings（既有状态）。云仓写后回读 `recommendations.jsonl` 仍 **160 条**（`sha256=8b77128018810ba7c3fc3a38d8bc7fd3c41b9c885c6301929d106bb225443389`）、`daily_feedback/index.jsonl` 仍 **1 行**（`sha256=b5f74c4871eb38c4a580c6774d3bc7d03b3f300c47d36bf5600e159c81b722b3`），154 条历史 provenance 与 digest 逐字不变，固定五节生成器结构不变。
- **边界**：不新建规则 ID/平行共享池/中央调度器/推荐器/身份认证入口/第二套反馈包；不改评分/阈值/策略/推荐逻辑、调度组/`UNIT_DEPENDENCIES`/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不改 preflight 必需标记/workflow paths/定时任务 prompt；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 通知 outbox、原始聊天文本或自由观点长文；不构成买卖建议。
- **合并回执（Owner 授权代行决策）**：开工 main `5871176d`；分支提交 `5aabd8f5cff968d44f41fbba6c5c7765927caa80` 的 [PR #442](https://github.com/liyinghui0002/xiaoyi-astock/pull/442) 精确 HEAD 的 `unit-tests`（Run `52748512574` / Job `163259265646`）与 `Compare PR base and head with current main`（Run `52748512713` / Job `163259266751`）两项 check-runs 全 success、`mergeStateStatus=CLEAN`；以 REST `merge_method=merge` + `sha` 防串改合并 main **`b4462642274111af117c180436afb767dec1994c`**（未 force push / rerun）。合并后 main 复验：全量 **2549 tests OK**、preflight **pass**、专项守卫 **58/58**、`SEAT_ALIASES` 三席位回读一致。部署任务卡 Issue #441 已随 PR 的 `Closes #441` 关闭。云仓资料权威回写见下条补记。
- **状态分层**：成员表授权审核登记 / 6 个任务 ACTIVE / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收**互不冒充**；`22163013` 在本会话仍不可核验、首次运行回执 **UNKNOWN**；段 96/97 的生效证据仍待下一次自然回执。
- **断点续传**：下轮「继续」先读本段、§45.44、云仓 `shared_pool/README.md` 文末「三席位每日反馈」小节与 `daily_feedback/2026-12-30.md` 第二十五节；核对 12-31 08:30 首次自然回执是否到达（三席位各自出稿、`authorization_ref` 与写后回读 SHA 留证），以及 `runtime-data` 新快照中段 96/97 coverage 是否完整；若仍无回执，如实登记 UNKNOWN，不 `run_now`、不改单元判定、不放宽自由文本。

## 2026-12-30｜第九十七段 18:5x–：U13 资金事实诊断余量覆盖对齐（27 键·三层白名单，U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001，蓝图§45.43，回执层可见性线）

- **触发与授权边界**：Owner「继续优化推进」（断点续传）。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发先对账再动手。零新单元、零新调度、零新推荐、零评分改动。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = 2026-12-30T19:01 +08；主仓 main `445fdfb1`（段 96 回执补记），云仓 main `27efe775`；`runtime-data` 前移到 `be4e746c`（18:37:29 +08 watchdog `52732375996` 新自然回执，35 份 `data/logs/ci_*.json`）。段 96 结尾明确另立项：「其余单元（U13/U30/U26/U23/U24/U25 等）coverage 顶层键在 `ci/snapshot.py` 仍被丢弃，需逐一取证再单独立项」，本段**只收口 U13 一项**。
- **缺口核查（实测证据）**：用 AST 精确提取 `units/*.py` 里 coverage 的**顶层**字符串键：`units/u13_fund_flow.py` 共 52 键；对照 `runtime-data`（`be4e746c`）35 份回执、21 次 U13 运行，实际只见到 24 键。最新 `ci_watchdog_20261230_183729_368740_52732375996.json` 的 `u13_fund_flow partial` coverage 含段 92 的时间证据/内部一致性/板块联动 17 键（证明该分支代码已线上生效），但 `market_fact_current`/`minute_ok`/`complete_3d_symbols`/`fund_flow_history_status`/`intraday_rank_failure_type` 一个都没有。三层白名单对 27 键探针（登记前）：回执层 `ci/snapshot.py::_safe_ci_coverage` **0/27**、治理摘要 `ci/governance_summary.py::SAFE_COVERAGE_FIELDS` **0/27**、公开池 `core/pool.py::_PUBLIC_NESTED_FIELDS` **2/27**（`target_date`/`run_mode` 已登记）——与段 95/96 同型「白名单漂移」，**不是 U13 没产出、也不是代码没上线**。被剥掉的诊断：分钟线代理质量与离群值、资金抓取/日历/历史覆盖、盘中排名状态与失败类型、3/5/10/20 日完整窗口计数与运行口径。
- **本段落地（只增可见性，不改评分/判定）**：① 三层白名单**同段登记 27 个 U13 受控标量诊断键**——运行口径与基准 4（`target_date`/`market_fact_current`/`tracked_symbols`/`fund_flow_records`）、分钟线代理质量 4（`minute_ok`/`minute_fail`/`minute_missing`/`minute_proxy_outlier`）、资金抓取与日历/历史覆盖 10（`fund_flow_fetch_succeeded_symbols`/`fund_flow_fetch_failed_symbols`/`fund_flow_fetch_fallback_symbols`/`fund_flow_fetch_attempted`/`fund_flow_calendar_status`/`fund_flow_calendar_expected_trading_days`/`fund_flow_history_status`/`fund_flow_history_selected_symbols`/`fund_flow_history_covered_symbols`/`fund_flow_history_uncovered_symbols_count`）、盘中排名与完整窗口/运行口径 8（`intraday_rank_status`/`intraday_rank_symbols`/`intraday_rank_failure_type`/`complete_3d_symbols`/`complete_5d_symbols`/`complete_10d_symbols`/`complete_20d_symbols`/`run_mode`）、时点 1（`as_of`）；pool 只追加尚缺 25 键。② `fund_flow_provider_by_symbol`（机内 dict 逐票供应商映射）及 `sampling_rule`/`broad_error`/`error`/`error_frame`/`consumed_facts`/`u08_position_t`/`written`/`published_to_pool` 明确排除，仍被三层净化丢弃；不照抄 AST 全量、不扩到 U30 24 键 / U26 18 键 / U23 15 键 / U24 12 键 / U25 19 键等另一批漂移。③ 不新增净化分支、不改 `_safe_ci_text` 截断与 URL 主机化、`market_all` 嵌套白名单与 `limitation` 既有处理不变；④ **不改 `units/u13_fund_flow.py` 任何代码**（含 `status` 判定表达式与 coverage 计数来源），不改任何单元判定/计数/评分/阈值/调度/存储路径。
- **口径与纪律**：`U13 资金事实诊断余量覆盖对齐` 是「U13 已产出的受控标量诊断在回执/治理摘要/公开池三层可见」，不是「判定/评分已改」；与段 92「U13 资金事实质量」、段 94「回执层可读」、段 95「公开输出可读」、段 96「回执层 U27/U28 受控标量」互不冒充；`be4e746c`（18:37:29 +08）属合并前运行只作缺口实证，下一次自然回执中 U13 coverage 诊断余量完整才是生效证据。
- **产出与验证**：新增 `docs/U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_CONTRACT.md`（八节）；改动 `ci/snapshot.py`、`ci/governance_summary.py`、`core/pool.py`；新增 `tests/test_u13_diagnostic_coverage.py`（行为）与 `tests/test_u13_diagnostic_coverage_contract.py`（静态+双负向守卫）；规则 `U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001` 四处接线（`AGENTS.md`/启动自检/preflight 两个元组），preflight REQUIRED_FILES **36 → 37/37**、两个必需标记列表 **223/223 → 227/227**；workflow 精确 paths **231 → 234** 与专项步骤；蓝图 §45.43、`docs/deployment.md` 第十四节「U13 资金事实诊断余量覆盖对齐契约入口（只读文档）」行、`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 97 条目、`docs/self_learning/2026-12-30-u13-diagnostic-coverage.md`。
- **边界**：不改评分/阈值/策略/推荐逻辑、不改调度组与 `UNIT_DEPENDENCIES`、不改 cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不写 U08 私有数据；不构成买卖建议。状态分层：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / **下一次自然回执中 U13 coverage 完整** / 生产验收**互不冒充**。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `445fdfb1`；分支提交 `5d0a508fab9118a578d7c4201484735c4444a393` 的 [PR #438](https://github.com/liyinghui0002/xiaoyi-astock/pull/438) 精确 HEAD 的 `unit-tests`（Run `52736583900` / Job `163219122567`）、`receipt-lineage`（Run `52736583959` / Job `163219122787`）与 `Compare PR base and head with current main`（Run `52736583871` / Job `163219122849`）三项 check-runs 全 success、`mergeStateStatus=CLEAN`；以 REST `merge_method=merge` + `sha` 防串改合并，main **`45275de001ad4fafa11d21bf84f67fa2c23fd1e9`**（本段无并发 main 前移插曲，未 force push / rerun）。合并后 main 复验：全量 **2547 tests OK**、preflight **pass**（files **37/37**、标记 **227/227**）、行为 **13/13**、契约守卫 **13/13**、YAML OK、paths **234**、manifest **29 units / 0 errors / 2 warnings**（`SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW` 两项，与 main `445fdfb1` 一致，属既有状态、非本段引入）；27 键三层探针 27/27、35 份历史回执 U13 已见 24 键三层丢失键 0、排除键三层 kept=[]；契约页、行为测试、守卫测试、自我学习档案均在 main 回读存在。部署任务卡 Issue #437 已随 PR 的 `Closes #437` 关闭。云仓资料权威回写 `d66a1b01`（`27efe775..d66a1b01`）：`docs/self_learning/2026-12-30-segment97-u13-diagnostic-coverage-summary.md`、`shared_pool/README.md`「段 97 接手先读」、`shared_pool/daily_feedback/2026-12-30.md` 第二十四节、`SUCCESS_CASES.md` 成功案例、`TASK_SYSTEM_PROGRESS_BOARD.md` T4 段 97 回执；回读 `recommendations.jsonl` 仍 160 条、`daily_feedback/index.jsonl` 仍 1 行、154 条历史 provenance 未改写。19:0x 回读 `runtime-data` 仍 `be4e746c`（合并前运行），**无合并后新自然回执**，段 97 与段 96 的生效证据均待下一次自然回执。
- **断点续传**：下轮「继续」先读本段、§45.43、`docs/U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_CONTRACT.md`，回读 `runtime-data` 新快照核对 `u13_fund_flow.coverage` 是否含 `minute_ok`/`fund_flow_history_status`/`intraday_rank_failure_type`/`complete_3d_symbols` 等 27 键（`be4e746c` 之前的回执不算生效证据）；若仍缺键，先查三处白名单是否再次漂移，不改单元判定、不放宽自由文本。

## 2026-12-30｜第九十六段 18:3x–：回执层受控标量覆盖对齐（U27 简报·U28 盘前布局·三层白名单，RECEIPT_COVERAGE_ALIGNMENT_001，蓝图§45.42，回执层可见性线）

- **触发与授权边界**：Owner「好，继续」（断点续传）。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发先对账再动手。零新单元、零新调度、零新推荐、零评分改动。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = 2026-12-30T18:37 +08；主仓 main `9cf17ef4`（段 95 回执补记），云仓 main `96d9b16d`；`runtime-data` 仍 `29d9eef`（最新回执 17:39 prelayout，18:37 后无新自然回执，当日工作日已过）。段 95 结尾明确另立项：「回执层 U27/U28 其余 coverage 键在 `ci/snapshot.py` 也被丢弃」，本段只收口这一项。
- **缺口核查（实测证据）**：用 AST 精确提取 `units/*.py` 里 `coverage = {...}` / `"coverage": {...}` 的**顶层**字符串键（30 单元、262 键），对照 34 份 `data/logs/ci_*.json` 实际出现的 coverage 键：`u27_display` 源码 10 键、回执只见 2（`day`/`file`）；`u28_pre_layout` 源码 32 键、回执只见 5（`fact_date`/`kline_ok`/`kline_fail`/`broad_path_status`/`broad_snapshot_rows_written`）。典型 `ci_watchdog_20261230_110320_413872_52667749208.json` 的 `u27_display success {"day":"2026-12-30","file":"reports/morning_brief_2026-12-30.md"}`。三层白名单（回执 `ci/snapshot.py::_safe_ci_coverage`、治理摘要 `ci/governance_summary.py::SAFE_COVERAGE_FIELDS`、公开池 `core/pool.py::_PUBLIC_NESTED_FIELDS`）对 32 个受控标量键探针 **32/32 全丢**——与段 95「回执层已登记、公开层未登记」相反方向：本段是**回执层本身**就没登记。被剥掉的诊断：简报覆盖单元数、新鲜/陈旧/未知单元数、通知 outbox 状态与报告类型、全市场扫描完成率、K 线覆盖率、广域路径预算与复用数、输出箱计数、U29 上下文可用性。AST 全仓另有 193 个未登记键跨 30 单元，但多为复合对象/自由文本/机内键，**不照抄全量**（段 95 已明确此反模式）。
- **本段落地（只增可见性，不改评分/判定）**：① 三层白名单**同段登记 32 个受控标量键**——U27 八键（`units_in_brief`/`fresh_units`/`stale_units`/`unknown_units`/`notification_outbox_status`/`notification_report_type`/`notification_report_outbox_status`/`notification_report_outbox_reason`）+ U28 二十四键（`universe_eligible`/`sampled`/`max_scan`/`too_short`/`kline_coverage`/`universe_scan_complete`/`broad_*` 11 键/`watch_box_count`/`candidate_box_count`/`recommend_box_count`/`recommend_min`/`u29_context_available`/`u29_context_data_date`/`u29_context_matched_items`）；② `sampling_rule`（描述文本）、`broad_error`（异常消息）与 `error`/`error_frame`/`consumed_facts`/`u08_position_t`/`written`/`published_to_pool`/未知键明确排除，仍被三层净化丢弃；③ 不新增净化分支、不改 `_safe_ci_text` 截断与 URL 主机化、`market_all` 嵌套白名单不变；④ 不改任何单元 `status` 判定/计数/评分/阈值/调度/存储路径、不改 U27 双重 opt-in 与 U28 广域路径/top80 逻辑。
- **口径与纪律**：`回执层受控标量覆盖对齐` 是「单元已产出的受控标量在回执/治理摘要/公开池三层可见」，不是「判定/评分已改」；与段 94「回执层可读」、段 95「公开输出可读」互不冒充；本段不证明线上回执已显示，下一次自然回执中 U27/U28 coverage 完整才是生效证据。已知未做、下轮另立项：其余单元（U13 28 键、U30 24 键、U26 17 键、U23/U24/U25 等）coverage 顶层键在 `ci/snapshot.py` 仍被丢弃，需逐一取证再单独立项。
- **产出与验证**：新增 `docs/RECEIPT_COVERAGE_ALIGNMENT_CONTRACT.md`（八节）；改动 `ci/snapshot.py`、`ci/governance_summary.py`、`core/pool.py`；新增 `tests/test_receipt_coverage_alignment.py`（12 tests 行为）与 `tests/test_receipt_coverage_alignment_contract.py`（静态+双负向守卫）；规则 `RECEIPT_COVERAGE_ALIGNMENT_001` 四处接线（`AGENTS.md`/启动自检/preflight 两个元组），preflight REQUIRED_FILES **35 → 36/36**、两个必需标记列表 **219/219 → 223/223**；workflow 精确 paths **228 → 231** 与专项步骤；蓝图 §45.42、`docs/deployment.md` 第十四节「回执层受控标量覆盖对齐契约入口（只读文档）」行、`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 96 条目、本段顶部、`docs/self_learning/2026-12-30-receipt-coverage-alignment.md`。
- **边界**：不改评分/阈值/策略/推荐逻辑、不改调度组与 `UNIT_DEPENDENCIES`、不改 cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不写 U08 私有数据；不构成买卖建议。状态分层：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / **下一次自然回执中 U27/U28 coverage 完整** / 生产验收**互不冒充**。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `9cf17ef4`；首轮分支提交 `b5b2cfcc5ae85c013dc1828a020d185b026e27ac` 的 [PR #436](https://github.com/liyinghui0002/xiaoyi-astock/pull/436) 因并发窗口 `reports: 自动运行产出` 提交 `140217d3` 使 main 前移，`REPOSITORY_FRESHNESS_AND_STALE_BASE_001` 判定 `pull_request_head_is_behind_or_diverged_from_target_base`（`head_behind_base=1`）失败；以 `git merge origin/main`（不改写历史、不 force push）让分支追上 main，新 HEAD `db8668758616fd7fea903ef3baa18896ff5ae884`。该精确 HEAD 的 `unit-tests`（Run `52733801563` / Job `163209678910`）、`receipt-lineage`（Run `52733801713` / Job `163209679060`）与 `Compare PR base and head with current main`（Run `52733801590` / Job `163209678882`）三项 check-runs 全 pass、`mergeStateStatus=CLEAN`；以 REST `merge_method=merge` + `sha` 防串改合并，main **`de808082d9c66d8a2e19d22b3ec3d6c5d69c0ddd`**。合并后 main 复验：全量 **2521 tests OK**、preflight **pass**（files **36/36**、标记 **223/223**）、行为 **12/12**、契约守卫 **13/13**、YAML OK、paths **231**、manifest **29 units / 0 errors / 0 warnings**；34 份历史回执重扫三层丢失键 0；契约页、行为测试、守卫测试、自我学习档案均在 main 回读存在。部署任务卡 Issue #435 已随 PR 的 `Closes #435` 关闭。云仓资料权威回写 `27efe775`（`96d9b16d..27efe775`）：`docs/self_learning/2026-12-30-segment96-receipt-coverage-alignment-summary.md`、`shared_pool/README.md`「段 96 接手先读」、`shared_pool/daily_feedback/2026-12-30.md` 第二十三节、`SUCCESS_CASES.md` 成功案例、`TASK_SYSTEM_PROGRESS_BOARD.md` T4 段 96 回执；回读 `recommendations.jsonl` 仍 160 条、`daily_feedback/index.jsonl` 仍 1 行、154 条历史 provenance 未改写。
- **断点续传**：下轮「继续」先读本段、§45.42、`docs/RECEIPT_COVERAGE_ALIGNMENT_CONTRACT.md`，回读 `runtime-data` 新快照核对 `ci_watchdog_*`/`ci_prelayout_*` 里 `u27_display.coverage` 是否含 `units_in_brief` 等 8 键、`u28_pre_layout.coverage` 是否含 `universe_eligible`/`kline_coverage` 等 24 键；若仍缺键，先查三处白名单是否再次漂移，不改单元判定、不放宽自由文本。

## 2026-12-30｜第九十五段 18:0x–：公开输出覆盖对齐（池公开输出·治理摘要·受控标量清单，PUBLIC_COVERAGE_ALIGNMENT_001，蓝图§45.41，公开输出可见性线）

- **触发与授权边界**：Owner「继续优化推进」（断点续传）。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发先对账再动手。零新单元、零新调度、零新推荐、零评分改动。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = 2026-12-30T17:59 +08；主仓 main `d5c5c97e`（段 94 回执补记），云仓 main `1040d3a5`；`runtime-data` 更新到最新快照 `29d9eef`（新增 `ci_intraday_20261230_171359_790381_52718961211`、`ci_daily_20261230_172154_850974_52720238272`、`ci_prelayout_20261230_173940_258950_52723085895`）。17:13 intraday 仍是段 93 合入前的旧版（无 `sector_flow_failure_code`/`sector_snapshot_order`，`sector_flow_available=false`、`sector_flow_failure_category=snapshot_pagination`），属预期；`daily`/`prelayout` 两份整组 `skipped` 均为 `duplicate_skipped`（11:03 watchdog 已同幂等键完成），非缺口。
- **缺口核查（实测证据）**：扫描 34 份历史回执全部 receipts 的 coverage，过三层净化比对：**pool 公开输出层**剥掉 8 类单元共 **24 键**——`u19_double_check` 14 键只留 1（`fund_attitude_backed/withdrawing/divergent/balanced/insufficient`、`fund_flow_fact_available`、`fund_flow_fact_date`、`sector_flow_available`、`sector_flow_failure_category`、`sector_flow_snapshot_rows`、`sector_industry_lookup_failed`、`sector_alignment_annotated`、`minute_live_requests` 全丢）；`u13_fund_flow` 7 键只留 2（丢 `symbols`、`fund_flow_fact_available`、`fund_flow_priority_*` 3）；`u01/u02/u03/u07` 4 键只留 1（`kline_ok`/`kline_fail`/`fund_attitude_annotated`，u03 另 `scanned`）；`u04/u05/u06/u10/u18/u20/u21` 2 键只留 1（`fund_attitude_annotated` 或 `symbols`）；`u27_display` 丢 `file`；`u28_pre_layout` 4 键全丢。**治理摘要层**另缺 `limitation`（u10/u13）、`market_fact_date`（u13）、`broad_path_status`、`broad_snapshot_rows_written`（u28），以及 U29 六键。段 92 的 U13 17 键与段 93 的 U19 2 键尚未出现在回执（合并晚于 17:13），但在 pool 层同样缺登记，属可预见漂移。
- **本段落地（只增可见性，不改评分/判定）**：① `core/pool.py::_PUBLIC_NESTED_FIELDS` 登记实测缺失 24 键 + 段 92 U13 17 键 + 段 93 U19 2 键（`sector_flow_failure_code`、`sector_snapshot_order`）——全部为标量/受控枚举；② `ci/governance_summary.py::SAFE_COVERAGE_FIELDS` 补 U29 六键（`source_units_expected`/`source_units_available`/`watch_count`/`pending_count`/`market_fact_date`/`limitation`）与 U28 两键（`broad_path_status`/`broad_snapshot_rows_written`）；③ 不照抄回执 `allowed` 全量（`error_frame`/`consumed_facts`/`u08_position_t`/`written`/`published_to_pool` 等机内键仍不登记），`error`/`error_frame`/`raw_note` 等自由文本仍被丢弃、长串仍受 `_MAX_TEXT`（500）截断；④ 不改任何单元 `status` 判定/计数/评分/阈值/调度/存储路径。
- **口径与纪律**：`公开输出覆盖对齐` 是「回执已登记的受控标量在池公开输出与治理摘要可见」，不是「判定/评分已改」；与段 94「回执覆盖可见性」（回执层可读）独立、互不冒充；本段不证明线上公开输出已显示，下一次自然回执后的公开池 `latest.json` 才是生效证据。已知未做、下轮另立项：回执层 U27（`units_in_brief`/`fresh_units`/`stale_units`/`unknown_units` 等）与 U28（`universe_eligible`/`sampled`/`max_scan`/`kline_coverage` 等）coverage 键在 `ci/snapshot.py` 也被丢弃（段 96）。
- **产出与验证**：新增 `docs/PUBLIC_COVERAGE_ALIGNMENT_CONTRACT.md`（八节）；改动 `core/pool.py`、`ci/governance_summary.py`；新增 `tests/test_public_coverage_alignment.py`（12 tests 行为）与 `tests/test_public_coverage_alignment_contract.py`（静态+双负向守卫）；规则 `PUBLIC_COVERAGE_ALIGNMENT_001` 四处接线（`AGENTS.md`/启动自检/preflight 两个元组），preflight REQUIRED_FILES **34 → 35/35**、两个必需标记列表 **215/215 → 219/219**；workflow 精确 paths **225 → 228** 与专项步骤；蓝图 §45.41、`docs/deployment.md` 第十四节「公开输出覆盖对齐契约入口（只读文档）」行、`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 95 条目、本段顶部、`docs/self_learning/2026-12-30-public-coverage-alignment.md`。
- **边界**：不改评分/阈值/策略/推荐逻辑、不改调度组与 `UNIT_DEPENDENCIES`、不改 cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不写 U08 私有数据；不构成买卖建议。状态分层：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / **下一次自然回执后公开池 `latest.json` coverage 完整** / 生产验收**互不冒充**。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `d5c5c97e`；分支提交 `ab50c5200024285134c9c450708bf592e09e014a`：[PR #432](https://github.com/liyinghui0002/xiaoyi-astock/pull/432) 的 `unit-tests`（Run `52727040420` / Job `163186824716`）、`receipt-lineage`（Run `52727040395` / Job `163186824658`）与 `Compare PR base and head with current main`（Run `52727040368` / Job `163186824543`）三项 check-runs 全 pass、`mergeStateStatus=CLEAN`；以 REST `merge_method=merge` + `sha` 防串改合并，main **`9ec33c1be37a5fd0ad71754e05aa0e5d3e68a7b9`**。合并后 main 复验：全量 **2496 tests OK**、preflight **pass**（files **35/35**、标记 **219/219**）、行为 **12/12**、契约守卫 **11/11**、YAML OK、paths **228**；契约页、行为测试、守卫测试、自我学习档案均在 main 回读存在。部署任务卡 Issue #431 已关闭并留完成回执。云仓资料权威回写 `96d9b16d`（`1040d3a5..96d9b16d`）：本仓 `docs/self_learning/2026-12-30-segment95-public-coverage-alignment-summary.md`、`shared_pool/README.md`「段 95 接手先读」、`shared_pool/daily_feedback/2026-12-30.md` 第二十二节、`SUCCESS_CASES.md` 成功案例、`TASK_SYSTEM_PROGRESS_BOARD.md` T4 段 95 回执；回读 `recommendations.jsonl` 仍 160 条、`daily_feedback/index.jsonl` 仍 1 行、154 条历史 provenance 未改写。
- **断点续传**：下轮「继续」先读本段、§45.41、`docs/PUBLIC_COVERAGE_ALIGNMENT_CONTRACT.md`，核对新自然回执后的公开池 `latest.json` 里 `u19_double_check.coverage` 是否含 14 键（含 `sector_flow_failure_code`/`sector_snapshot_order`）；再决定是否做段 96「回执层 U27/U28 coverage 键在 `ci/snapshot.py` 亦被丢弃」。若公开池仍缺键，先查是否出现新键未登记，不改单元判定、不放宽自由文本。

## 2026-12-30｜第九十四段 17:5x–：回执覆盖可见性（三层白名单·跳过原因码·索引失败类型，CI_COVERAGE_VISIBILITY_001，蓝图§45.40，U17/U15 观测线）

- **触发与授权边界**：Owner「继续」（断点续传）。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发先对账再动手。零新单元、零新调度、零新推荐、零评分改动。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = 2026-12-30T17:45 +08；主仓 main `b29c89c1`（`reports` 自动产出 + 并发窗口 U27 one-shot resend `7d107120`/`a0e50adb`），云仓 main `bc0f5b3c`；`runtime-data` 浅克隆 `087667a`（12-30 日志最新仍为 16:26 intraday，无新回执）。12-30 回执扫描：`u17_auction skipped`（auction 组）、`u15_global_review partial`（watchdog 组）、`u13_fund_flow partial ×4`、`u01/u02 partial`、`premarket` 组 `duplicate_skipped`（11:03 watchdog 已同幂等键完成，非缺口）；段 92/93 17:16 后才合并，16:26 回执不含新键属正常。
- **缺口核查（实测证据）**：12-30 全部回执中 coverage 为空者恰为两处：① `ci_auction_20261230_155515_775774_52706990481.json` 的 `u17_auction status=skipped coverage={}`，而单元实际返回 `{"phase": "afterhours"}`（12-29 同形）；② `ci_watchdog_20261230_110320_413872_52667749208.json` 的 `u15_global_review status=partial coverage={}`，而单元实际返回 11 个受控标量（`indices`/`avg_chg_pct`/`tone`/`market_trade_day`/`index_fetch`/`index_error`/`global_news_items`/`global_news_feeds`/`global_news_feed_failures`/`offhours_context_saved`/`offhours_context_published`）。根因是三层 coverage 白名单（`core/pool.py::_PUBLIC_NESTED_FIELDS`、`ci/snapshot.py::_safe_ci_coverage`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`）未登记这些键——与 U29 阶段5 第2项同型的「白名单漂移 → 静默丢弃」，跳过/partial 原因不可归因。
- **本段落地（只增可见性，不改评分/判定）**：① U17 两个 skipped 分支写受控 `skip_reason_code`（`SKIP_REASON_PHASE = "phase_outside_auction_window"` / `SKIP_REASON_NO_SYMBOLS = "no_watch_symbols"`），保留 `phase`/`symbols`；② U15 新增 `index_failure_type = type(exc).__name__`（仅异常类名，成功为空串）进 coverage，`index_error` 等自由文本仍只留内存诊断；③ 13 个受控标量键（`phase`、`skip_reason_code`、`quoted`、`indices`、`avg_chg_pct`、`tone`、`market_trade_day`、`index_fetch`、`index_failure_type`、`global_news_items`、`global_news_feed_failures`、`offhours_context_saved`、`offhours_context_published`）**同段登记三处白名单**（含 pool 公开输出嵌套白名单，与 U29 先例一致）；④ `index_error`/`global_news_feeds`/未知键仍被净化丢弃，不放宽 `_safe_ci_text` 截断与 URL 主机化；⑤ 不改 U17/U15 的 `status` 判定与计数、不改 `tone`/`avg_chg_pct` 计算、不改 RSS 与闭市上下文逻辑。
- **口径与纪律**：`回执覆盖可见性` 是「跳过/partial 原因在回执可读」，不是「判定/评分已改」；`u17_auction skipped` 属竞价时段边界不是故障；`index_failure_type` 只是异常类名，不等于根因结论；本段不证明线上回执已显示，下一次自然回执的 `coverage` 非空才是生效证据。已知但不在本段范围：pool 公开输出仍不登记段 92/93 的 U19/U13 标量键（另立项，不在本段顺手改）。
- **产出与验证**：新增 `docs/CI_COVERAGE_VISIBILITY_CONTRACT.md`（八节）；改动 `units/u17_auction.py`、`units/u15_global_review.py`、`core/pool.py`、`ci/snapshot.py`、`ci/governance_summary.py`；新增 `tests/test_ci_coverage_visibility.py`（11 tests 行为）与 `tests/test_ci_coverage_visibility_contract.py`（静态+双负向守卫）；规则 `CI_COVERAGE_VISIBILITY_001` 四处接线（`AGENTS.md`/启动自检/preflight 两个元组），preflight REQUIRED_FILES **33 → 34/34**、两个必需标记列表 **211/211 → 215/215**；workflow 精确 paths **222 → 225** 与专项步骤；蓝图 §45.40、`docs/deployment.md` 第十四节「回执覆盖可见性契约入口（只读文档）」行、`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 94 条目、本段顶部、`docs/self_learning/2026-12-30-ci-coverage-visibility.md`。
- **边界**：不改评分/阈值/策略/推荐逻辑、不改调度组与 UNIT_DEPENDENCIES、不改 cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不写 U08 私有数据；不构成买卖建议。状态分层：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / **下一次自然回执 coverage 非空** / 生产验收**互不冒充**。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `b29c89c1`；分支提交 `f82e9044ff2252c397f897824cd3e9a696e5623c`：[PR #428](https://github.com/liyinghui0002/xiaoyi-astock/pull/428) 的 `unit-tests`（Run `52725371800` / Job `163181215006`）、`receipt-lineage`（Run `52725371783` / Job `163181215202`）与 `Compare PR base and head with current main`（Run `52725371803` / Job `163181215055`）三项 check-runs 全 pass、`mergeable_state=clean`；以 REST `merge_method=merge` + `sha` 防串改合并，main **`e8bc7a591fa7648253f2e6de14c89dfcf6d4684e`**。合并后 main 复验：全量 **2473 tests OK**、preflight **pass**（files **34/34**、标记 **215/215**）、行为 **11/11**、契约守卫 **12/12**、YAML OK、paths **225**、manifest **29 units / 0 errors / 0 warnings**；契约页、行为测试、守卫测试、自我学习档案均在 main 回读存在。部署任务卡 Issue #427 已关闭并留完成回执。云仓资料权威回写 `1040d3a5`（`bc0f5b3c..1040d3a5`）：本仓 `docs/self_learning/2026-12-30-segment94-ci-coverage-visibility-summary.md`、`shared_pool/README.md`「段 94 接手先读」、`shared_pool/daily_feedback/2026-12-30.md` 第二十一节、`SUCCESS_CASES.md` 成功案例、`TASK_SYSTEM_PROGRESS_BOARD.md` T4 段 94 回执；回读 `recommendations.jsonl` 仍 160 条、`daily_feedback/index.jsonl` 仍 1 行、154 条历史 provenance 未改写。
- **断点续传**：下轮「继续」先读本段、§45.40、`docs/CI_COVERAGE_VISIBILITY_CONTRACT.md`，核对下一次自然回执中 `ci_auction_*` 的 `u17_auction.coverage` 与 `ci_watchdog_*` 的 `u15_global_review.coverage` 是否非空；若仍空，先查三处白名单是否再次漂移（新增键未登记），不改评分、不放宽自由文本白名单。

## 2026-12-30｜第九十三段 17:2x–：板块资金快照可用性（稳定排序重试·原始失败码·排序口径，SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001，蓝图§45.39，U13/U19 板块资金线）

- **触发与授权边界**：Owner「继续优化推进」（断点续传）。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发先对账再动手。零新单元、零新调度、零新推荐、零评分改动。
- **断点续传实时回读（只读）**：主仓 main `7010594c`（并发窗口 U27 one-shot resend 与自动 reports，无冲突）、云仓 main `ea54658a`；`runtime-data` 浅克隆 `087667a`。
- **缺口核查（实测证据）**：在 `runtime-data` `data/logs` 里扫描全部 U19 回执共 **6 条**，`sector_flow_available` **从未 true**、`sector_alignment_annotated` **恒 0**：12-28 17:40 与 12-29 两条 watchdog 为早回收据（无诊断键）；12-29 17:24 intraday `sector_flow_available=false`；12-30 11:03:20 watchdog `failure_category=provider_transport`；12-30 16:26:19 intraday `failure_category=snapshot_pagination`，`sector_flow_snapshot_rows=0`、`sector_industry_lookup_failed=10`。该快照读取器同时是段 92 U13 板块联动的读取器；沙箱对东财只读探测被出口 502 拒绝，**未复现线上失败**、不猜根因。
- **本段落地（只增可用性，不改评分/判定）**：① `core/sector_fund_flow.py` 把快照主体抽为 `_sector_snapshot(kind, page_size, max_pages, order)`，默认仍 `fid=f62/po=1` 且 `pagination_order`/`coverage_status` 不变；新增 `stable_retry=False` 开关：仅当 `classify_sector_flow_failure` 判为 `snapshot_pagination` 时以 **`fid=f12`/`po=0` 板块代码升序**重试**一次**，页数上限 `min(6, max(max_pages, stable_retry_max_pages))`，仍不完整继续 fail closed，传输/字段/响应失败不重试；② 新增 `sector_snapshot_failure_code(exc)`（原样错误文本截断 80 字符）；③ U19/U13 调用均传 `stable_retry=True`；④ U19 回执新增 `sector_flow_failure_code`、`sector_snapshot_order` 两个标量键并同段登记 `ci/snapshot.py` + `ci/governance_summary.py` 双白名单；U13 只把排序口径写入板块事实 `quality.board_list_pagination_order`，不新增 coverage 键；⑤ 不改 `classify_sector_flow_failure` 值域、`sector_flow_available` 判定、`sector_alignment_annotated` 计数、`fund_score_delta`、THS 备用链与 `ci/sector_flow_diagnostics.py` 既有输出。
- **台账同步**：`runtime-data` 12-30 16:26 `ci_intraday` 回执（`group=intraday`/`mode=normal`/`trade_day=true`，receipts 含 `u19_double_check success`，幂等键 `intraday|2026-12-30|normal`）作为 `docs/MULTI_AI_OPEN_ITEMS_LEDGER.md` B4「U19 / `intraday` 下一交易日自然回执」的到达证据补记（只追加，不改历史表与计数口径）。
- **产出与验证**：新增 `docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md`（八节）；改动 `core/sector_fund_flow.py`、`units/u19_double_check.py`、`units/u13_fund_flow.py`、`ci/snapshot.py`、`ci/governance_summary.py`；新增 `tests/test_sector_snapshot_availability.py`（12 tests 行为）与 `tests/test_sector_snapshot_availability_contract.py`（静态+双负向守卫）；规则 `SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001` 四处接线（`AGENTS.md`/启动自检/preflight 两个元组），preflight REQUIRED_FILES **32 → 33/33**、两个必需标记列表 **207/207 → 211/211**；workflow 精确 paths **219 → 222** 与专项步骤；蓝图 §45.39、`docs/deployment.md` 第十四节「板块资金快照可用性契约入口（只读文档）」行、`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 93 条目、本段顶部、`docs/self_learning/2026-12-30-sector-snapshot-availability.md`。
- **边界**：不换源、不新增第二备用源、不启用 THS、不改 taxonomy 映射；不改 `eastmoney_sector_fund_flow_history`/个股行业读取器；不改评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不写 U08 私有数据；不构成买卖建议。状态分层：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / **下一次自然回执里快照是否恢复** / 生产验收**互不冒充**。
- **断点续传**：下轮「继续」先读本段、§45.39、`docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md`，比较 U19 自然回执 `sector_flow_failure_category` → `sector_flow_failure_code` → `sector_snapshot_order` 与 `sector_alignment_annotated`；若仍 false，按 failure_code 归一后再立项，不改评分、不启用备用源。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `7010594c`；分支提交 `9c2da8496662ad7a5b5b54f42a1bad3a86b9582b`：[PR #425](https://github.com/liyinghui0002/xiaoyi-astock/pull/425) 的 `unit-tests`（Run `52721690916` / Job `163168800214`）与 `Compare PR base and head with current main`（Run `52721690812` / Job `163168799649`）两项 check-runs 全 SUCCESS、`mergeable_state=clean`；`gh pr ready 425` 后以 REST `merge_method=merge` + `sha` 防串改合并，main **`3f0394d6602eac2bbdc6ed56ad3351aa9c517397`**。合并后 main 复验：全量 **2450 tests OK**、preflight **pass**（files **33/33**、标记 **211/211**）、契约守卫 **12/12**、YAML OK、paths **222**、manifest 29 units；契约页、行为测试、守卫测试、自我学习档案均在 main 回读存在。部署任务卡 Issue #424 已关闭并留完成回执。云仓资料权威回写 `bc0f5b3c`（`ea54658a..bc0f5b3c`）：本仓 `docs/self_learning/2026-12-30-segment93-sector-snapshot-availability-summary.md`、`shared_pool/README.md`「段 93 接手先读」、`shared_pool/daily_feedback/2026-12-30.md` 第二十节、`SUCCESS_CASES.md` 成功案例、`TASK_SYSTEM_PROGRESS_BOARD.md` T4 段 93 回执；回读 `recommendations.jsonl` 仍 160 条、`index.jsonl` 仍 1 行、154 条历史 provenance 未改写。
## 2026-12-30｜第九十二段 17:00–：U13 资金事实质量（时间证据分层·历史窗口质量·多源符号校验·板块资金联动，U13_FUND_FACT_QUALITY_001，蓝图§45.38，U13 资金线）

- **触发与授权边界**：Owner「P0-2 U13资金事实质量 解决UNKNOWN时间证据、历史资金窗口、多源校验、板块资金联动」「你负责这一条线，完全修改优化完善」。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发先对账再动手。本段是 Owner 明确点名的 U13 资金线**代码+契约**改动，零新单元、零新调度、零新推荐。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = 2026-12-30T17:01 +08；主仓 main `4b1cc95`（段 91 合并回执补记）、云仓 main `d25540c4`；开放 PR 全为并发窗口研究候选（#410/#415/#416 等，无 U13 冲突）；`runtime-data` 分支浅克隆 `087667a`（811 条树项）。
- **缺口核查（实测证据）**：`fund_flow_daily` 最新事实 7202 行**全部** `source_time_quality=observed_at_collection_upper_bound` / `availability_basis=first_observed_by_system_at`——东财/新浪日级只给 `trade_date`，被 `_has_full_source_datetime` 判为无完整时间戳，`source_available_at` 直接改成本次采集时刻；且每次刷新把该股 120 行历史 `collected_at` 全部重写为本次抓取（实测 sz000032 全部 120 行同为 `2026-12-30T11:04:13+08:00`），**首次观察证据被覆盖**；`freshness_counts` fresh 5 / stale 26 / missing 25；`main_net == large_net + super_net` 在 4682 行东财记录 100% 成立（可作内部一致性基线）；板块侧只有 U19 当日快照标注，无行业板块日级公共事实、无个股板块窗口联动。
- **四条线落地（全部只增字段，不改既有净额/方向判定）**：① **时间证据分层**——每行 `time_evidence_tier`（`provider_full_timestamp`/`provider_date_only`/`observed_only`）+ `availability_lower_bound`/`availability_upper_bound`（date-only 以交易日 15:00 收盘为下界、`first_observed_at` 为上界，不伪造发布时刻）；`first_observed_at` 刷新取 `min` 并以旧 `collected_at` 继承；date-only 的 `source_available_at` 取首次观察不再随刷新后移；`collected_at` 仍为最近采集。② **历史窗口质量**——complete 窗口新增 `window_start_date`/`window_end_date`/`net_amount_per_day`/`daily_net_slope`/`momentum_shift`（5% 带内 `flat`）/`momentum_shift_amount`/`turnover_coverage_ratio`，顶层新增 `horizon_alignment`（两两窗口方向 `aligned_*`/`divergent`/`insufficient`）。③ **多源校验**——`quality.internal_consistency`（东财 `main_net` 对 `large_net+super_net`，容差 `max(1 元, 1%)`）、`evidence.multi_source_check`（同股当日日级净额符号 vs 新浪榜单符号，`sign_only_no_arithmetic`，`amount_unit_verified=false`）、`quality.provider_switches`（换源=换口径，必须可见）。④ **板块资金联动**——U13 轮转生产 `sector_fund_flow_industry_daily`（industry，每块 30 行），复用 `eastmoney_sector_fund_flow_history`/`eastmoney_sector_fund_flow_snapshot`/`eastmoney_stock_industry_board`/`classify_sector_flow_alignment`；每股 `evidence.sector_linkage` 输出 `board_windows` 紧凑投影、`window_direction_alignment`、`latest_day_alignment`，**只比方向**；新增外呼受 `sector_history_fetch_limit=2`/`sector_industry_lookup_limit=2` 硬上限，仅 `mode=="normal"` 非回放发起，test/回放零外呼，板块/多源失败只降级 UNKNOWN 不阻断个股窗口。
- **口径与纪律**：date-only 区间是「收盘 ~ 首次观察」的可得性证据，不是精确发布时间；`sign_only` 是分歧提示不是对任一源的修正；板块净额与个股净额范围不同，绝不相加、不算占比、不分摊；`boards_covered < boards_known` 时 `sector_linkage_unknown` 非零属如实状态；新增 coverage 标量 17 个同段登记 `ci/snapshot.py` 与 `ci/governance_summary.py` 双白名单；`optional_facts` 增 `sector_fund_flow_industry_daily` 并同步 `tests/test_optional_facts.py`。困难、解决思路、解决办法汇总见 `docs/self_learning/2026-12-30-u13-fund-fact-quality.md`（D1–D8）。
- **产出与验证**：新增 `docs/U13_FUND_FACT_QUALITY_CONTRACT.md`（八节）；改动 `units/u13_fund_flow.py`、`units/u13_fund_flow_windows.py`、`ci/snapshot.py`、`ci/governance_summary.py`、`tests/test_optional_facts.py`；新增 `tests/test_u13_fund_fact_quality.py`（17 tests 行为）与 `tests/test_u13_fund_fact_quality_contract.py`（静态+双负向守卫）；规则 `U13_FUND_FACT_QUALITY_001` 四处接线（`AGENTS.md`/启动自检/preflight 两个元组），preflight REQUIRED_FILES **31 → 32/32**、两个必需标记列表 **203/203 → 207/207**；workflow 精确 paths **216 → 219** 与专项步骤；蓝图 §45.38、`docs/deployment.md` 第十四节「U13 资金事实质量契约入口（只读文档）」行、`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 92、U13 单元蓝图边界补记、本段顶部。
- **边界**：不改 `eastmoney_stock_moneyflow`/`sina_stock_moneyflow_history` 取数口径与上游字段；不改评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不写 U08 私有数据；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出。状态分层：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然运行回执 / 生产验收**互不冒充**；下一次自然 U13 运行前板块覆盖与多源样本为 0 属如实 UNKNOWN。
- **断点续传**：下轮「继续」先读本段、§45.38、`docs/U13_FUND_FACT_QUALITY_CONTRACT.md` 与 U13 单元蓝图；核对 `fund_flow_daily.quality` 的 `time_evidence_counts`/`internal_consistency`/`provider_switches` 与 `coverage` 的 `fund_flow_time_evidence_*`/`fund_flow_cross_source_sign_*`/`sector_*`；板块覆盖未满前不补 0、不猜行业；单测/回放不发板块外呼是设计。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `4b1cc95`；分支首个 HEAD `38199d8` 三项检查中 `Compare PR base and head with current main`（freshness）因并发窗口自动产出提交推进 main 至 `6b8f23f` 而 fail，按并发纪律 `git merge origin/main` 汇合（仅 `reports/*` 自动产出，无冲突、保留双方），得到精确 HEAD **`5d986f080d06744cf8b2d5c58827b93e84250608`**：`unit-tests`（Run `52719229057`）/ `receipt-lineage`（Run `52719229050`）/ `Compare PR base and head with current main`（Run `52719229026`）三项 check-runs 与三个 workflow run 全 SUCCESS；`mergeable_state=clean`、base `6b8f23f`；`gh pr ready 419` 后以 REST `merge_method=merge` + `sha` 防串改合并，main **`11577ecfc1e627536a9b8b13a9594316909a6a2f`**。合并后 main 复验：全量 **2426 tests OK**、preflight **pass**（files **32/32**、标记 **207/207**）、新契约守卫 **11/11**、YAML OK、paths **219**、manifest **29 units / 0 errors / 0 warnings**；契约页、行为测试、守卫测试、自我学习档案四个 Blob 均在 main 回读存在。部署任务卡 Issue #418 关闭并留完成回执。云仓资料权威回写 `ea54658a`（`d25540c4..ea54658a`）：本仓 `docs/self_learning/2026-12-30-segment92-u13-fund-fact-quality-summary.md`、`shared_pool/README.md`「段 92 接手先读」、`shared_pool/daily_feedback/2026-12-30.md` 第十九节、`SUCCESS_CASES.md` 成功案例、`TASK_SYSTEM_PROGRESS_BOARD.md` T4 段 92 状态回执；远端回读五个文件均在 main，`recommendations.jsonl` 仍 160 条、`index.jsonl` 仍 1 行、154 条历史 provenance 未改写。

## 2026-12-30｜第九十一段 14:46–：未完成项与下一检查点台账（先对账再答未完成·UNKNOWN 完成判据·不 run_now，MULTI_AI_OPEN_ITEMS_LEDGER_001，蓝图§45.37，多 AI 参与选股系统单元）

- **触发与授权边界**：Owner「还有多少未完成的？继续推进」（断点续传）。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发与 `BPO-001` **先对账再答未完成**。Owner 核心思维（段 87 一页纸）不变。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = 2026-12-30T14:46 +08；主仓 main `ed16e72`（段 90 合并回执补记），云仓 main `2e54dd73`；开放 PR **13 个全 Draft**（并发窗口新增 `#410 feat(pit)` + 历史 12 个研究候选），开放 Issue **8 个**；近 20 个 Actions run 以 freshness / quarantine 与段 90 专项为主、并发窗口安静；工程基线 preflight **pass**（30/30 文件、195/195 标记）、全量 **2388 tests OK**、workflow paths **213**、manifest 29/0/2。另实测 `runtime-data` 分支 HEAD **可读** `3a1b053070a0b568b0cfcd713eb22e562e77bff1`（811 条树项），历史 404 UNKNOWN **仅解除可读性**；`data/multi_ai_pool` 与 U26 比较账本仍不存在、12-30 无 `ci_intraday` 日志、`daily_automation_effective=false`、`automation_list`=0、云仓 `governance/operational-activity.json` 未生成。
- **缺口核查（多复核多回看大蓝图、云仓优化计划、休眠规则审计、任务板、开放对象）**：逐项对账云仓优化计划 10 项——**8 项已收口**（P0-2 段 51/65；P0-3 段 90 `authorization_ref` 列；P1-1 README 状态与来源；P1-2 段 76 + 段 89；P1-3 任务板 T4；P2-1 / P2-2 段 89；P2-3 段 90），**2 项边界外**（P0-1 中央 PR #190 平台 CI 复验、P1-4 历史 PR 去重）；阶段 2 schema 落地须 Owner 单独批准 + schema PR + DLP 审查，段 51/76–85 已反复声明不提前落地。**真实缺口不是新建功能，而是「未完成」分散在 PROGRESS 断点段、优化计划、休眠规则审计、任务板 T4、开放 PR/Issue 与双仓回执中，无一份接手先读的分层台账与完成判据**，接手 AI 容易把「等待自然回执」误判为「待开发功能」或把「已合并」说成「每日自动执行已生效」。
- **解决办法（口径与纪律）**：只在「收口与断点层」补一页台账，不改任何工程入口；A/B/C/D 四层分类 + 每项完成判据；三条口径铁律（先对账再答未完成 / 没有证据写 `UNKNOWN` / 不 `run_now` 不擅自合并）；数字随并发窗口以本轮实测为准、历史段不追溯改写；按 `RULE_TO_CALLSITE_CLOSURE_001` 新规则四处一致接线并加**双负向守卫**（删规则标记 / 删台账文档）。困难、解决思路、解决办法汇总见 `docs/self_learning/2026-12-30-open-items-ledger.md`（D1–D8）。
- **产出与验证**：新增 `docs/MULTI_AI_OPEN_ITEMS_LEDGER.md`（九节：一句话目的 / 实时核查快照 / A 类 10 项对账 / B 类 5 项等待自然证据含完成判据 / C 类 3 项未实现能力 / D 类 21 个开放仓库对象 / 计数口径 **11 项实质未完成** / 下一检查点顺序 / 硬边界与状态分层）；大蓝图 §45.37 续节；`AGENTS.md` 新规则段、启动自检新段；`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES **30 → 31/31** 与两个 REQUIRED_MARKERS（**195/195 → 203/203**）；`tests/test_multi_ai_open_items_ledger.py` 静态 + 双负向守卫；`.github/workflows/test-pre-layout.yml` 精确 paths **213 → 216** 与专项步骤；deployment 第十四节「未完成项与下一检查点台账入口」行、文档权威索引段 91 条目、本段顶部。
- **一览表与接口同步（本段逐项回执）**：蓝图一览表＝§45.37 续节（§14 U26 行既有指针不变，不新增章号、不改写 §39/§45.34/§45.35/§45.36/§46）；进度记录＝本段；小单元介绍＝U26 既有学习闭环口径不变；AI 接手说明＝台账第八节 + `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 既有入口；规则/启动入口＝四处一致 + REQUIRED_FILES + 静态/双负向守卫；接口唯一权威表＝deployment 第十四节新增行；文档权威索引＝段 91 条目；自我学习箱＝主仓 `docs/self_learning/2026-12-30-open-items-ledger.md` + 云仓 `*-summary.md`；云仓＝`shared_pool/daily_feedback/2026-12-30.md` 第十八节、`shared_pool/README.md` 段 91 接手先读、成功案例与任务板 T4 回执（不新增 `index.jsonl` 行、不改 digest 与固定五节生成器结构）；仓库中转＝部署任务卡 + 最小增量分支 + PR + 精确 HEAD CI + Owner 授权合并（回执见本段末）。
- **断点续传**：下轮「继续」先读本段、§45.37、`docs/MULTI_AI_OPEN_ITEMS_LEDGER.md`，**先重跑第二节实时核查快照**再答未完成；证据到达才登记 SHA/Run/Job 并改状态。仍未到达项如实 UNKNOWN、不 `run_now`：`22163013` 首次运行回执、云仓 `governance/operational-activity.json`、设备端送达证据、U19/`intraday` 下一交易日自然回执、多 AI 比较账本真实数据、真实身份认证入口、盲测/独立推演编排、自动 OutcomeLabel 能力画像；P0-1 / P1-4 与阶段 2 schema 只回读状态、不越权认领。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `ed16e72`；提交后 `git merge` 汇合 main 无新提交、无冲突（`Already up to date`），并发窗口本段期间未写入共享文件。[PR #412](https://github.com/liyinghui0002/xiaoyi-astock/pull/412) 精确 HEAD **`b626e4d0b241e322fb7daa3ae9cda641c9c85241`**：`unit-tests`（Run `52699428266` / Job `163094950216`）与 `Compare PR base and head with current main`（Run `52699428361` / Job `163094950618`）两项 check-runs，以及 `U28 pre-layout research tests` / `Pull request branch freshness` 两个 workflow run 全 SUCCESS；`mergeable_state=clean`、base `ed16e72`；`gh pr ready 412` 后以 REST `merge_method=merge` + `sha` 防串改合并，main **`1733d4a1d45af0792d19f3f11877b939e7b86853`**。合并后 main 复验：全量 **2398 tests OK**、preflight **pass**（files **31/31**、标记 **203/203**）、新守卫 **10/10**、YAML OK、paths **216**、manifest **29 units / 0 errors / 2 warnings**；台账页、守卫测试、自我学习档案三个 Blob 均在 main 回读存在。云仓资料权威回写：本仓 `docs/self_learning/2026-12-30-segment91-open-items-ledger-summary.md`、`shared_pool/README.md`「段 91 接手先读」、`shared_pool/daily_feedback/2026-12-30.md` 第十八节、`SUCCESS_CASES.md`、`TASK_SYSTEM_PROGRESS_BOARD.md` T4 当前状态回执；回读 `recommendations.jsonl` 仍 160 条、`index.jsonl` 仍 1 行、154 条历史 provenance 未改写。状态分层：台账已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 证据已到达 / 每日自动执行生效 / 身份认证实现 / 生产验收互不冒充；部署任务卡 Issue #411 关闭并留完成回执。

## 2026-12-30｜第九十段 14:10–：共享池写入授权审核契约（三项必查·authorization_ref·写后回读，MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001，蓝图§45.36，多 AI 参与选股系统单元）

- **触发与授权边界**：Owner「继续优化推进」（断点续传）。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发与 `BPO-001` 先对账再动手。Owner 核心思维（段 87 一页纸）不变。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = `2026-12-30T14:10:05+08:00`；主仓 main 本地与 remote 均 `42eca68ca2f4c4df09a353dfa1d980ab749ba6c8`（段 89 合并回执补记），云仓 main `10cbd0a7ce46d8284d5cc454ffdca050e6ca787c`；开放 PR **12 个全 Draft**（#146/#145/#38/#34/#25/#18/#15/#14/#13/#12/#11/#10，均为历史研究候选）；近 15 个 Actions run 以 freshness / quarantine 与段 88/89 专项为主、并发窗口安静；工程基线 preflight **pass**（29/29 文件、191/191 标记）、workflow paths **210**。结论：并发窗口暂静，共享文件仍按「保留双方」处理。
- **缺口核查（多复核多回看大蓝图与云仓优化计划）**：逐项对账云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` 的 P0/P1/P2 全部 10 项——**P0-2 已由段 51 `docs/multi_ai_schema_mapping.md`（`MULTI_AI_SCHEMA_MAPPING_001`）与段 65 `MULTI_AI_B_FIELDS_SCHEMA_001` 落地**（云仓无同名文档易误判为缺口，按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 回读主仓确认不重做）；**P1-1 已由 README「状态与来源（阶段 0 文档项）」的 154 条 `main_system_output_extraction` 标注落地**；P1-3 任务板 T4 已有 12-29 更新；P0-1/P1-4 属历史 PR 治理与本会话边界（不编辑其他窗口 PR、不 rerun）。**真实剩余缺口**：① P2-3 共享池写入「人工/授权审核」无 3 项必查 checklist、审核记录无 `authorization_ref` 留存；② P0-3 残余 成员表已补 `status`/`provenance` 两列、仍缺 `authorization_ref` 列。全仓核查 `authorization_ref` 此前仅见于该优化计划一处，无落地。二者正是段 89 运营契约的**上游写入前关卡层**，无需新建系统。
- **解决办法（口径与纪律）**：只在「写入前审核关卡」层补一页纸，不改任何工程入口；三项必查逐项给「查什么·依据·失败动作·谁验·存证位置」，失败动作为 `review_rejected_*` 且不写入、不事后补造；`authorization_ref` 定六字段最小充分集，明确只作只读引用、不自动拉取、不携带凭证、不冒充数字签名或身份核验，并与段 89 `consumer_refs` 划清「写入前依据 vs 比较时引用」；成员表只**新增一列**，既有单元格值不改写，不可核验写 `UNKNOWN（未留存引用）` 不臆造历史授权；按 `RULE_TO_CALLSITE_CLOSURE_001` 新规则四处一致接线并加**双负向守卫**（删规则标记 / 删契约文档）。另遇首轮 preflight `fail`（192/195）：`evaluate` 四处规则 ID 对等检查会扫描 `AGENTS.md` 全部 `_001` ID，本段对账表把已落地的 `MULTI_AI_SCHEMA_MAPPING_001` 当证据引用而被判「新规则未接线」；按最小修复只去掉该引用 ID 文本（保留文档路径与段号），不改 preflight 逻辑、不污染接线语义。困难、解决思路、解决办法汇总见 `docs/self_learning/2026-12-30-pool-write-review-protocol.md`（D1–D8）。
- **产出与验证**：新增 `docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md`（八节：一句话目的 / 先对账再动手含 P0-2·P1-1 已落地证据 / 三项必查 checklist / `authorization_ref` 六字段最小引用契约 / 写入流程四步第 3 步前审核关卡与写后回读 SHA / 与选最优·自我学习的关系 / 硬边界与状态分层 / 接手清单）；大蓝图 §45.36 续节、意图页段 90 补充；`AGENTS.md` 新规则段、启动自检新段；`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES **29 → 30/30** 与两个 REQUIRED_MARKERS（**191/191 → 195/195**）；`tests/test_multi_ai_pool_write_review_protocol.py` 静态 + 双负向守卫；`.github/workflows/test-pre-layout.yml` 精确 paths **210 → 213** 与专项步骤；deployment 第十四节「写入授权审核契约入口」行、文档权威索引段 90 条目、本段顶部。
- **一览表与接口同步（本段逐项回执）**：蓝图一览表＝§45.36 续节（§14 U26 行既有指针不变，不新增章号、不改写 §39/§45.34/§45.35/§46）；进度记录＝本段；小单元介绍＝U26 既有学习闭环口径不变；AI 接手说明＝契约文档第八节 + 意图页段 90 补充；规则/启动入口＝四处一致 + REQUIRED_FILES + 静态/双负向守卫；接口唯一权威表＝deployment 第十四节新增行；文档权威索引＝段 90 条目；自我学习箱＝主仓 `docs/self_learning/2026-12-30-pool-write-review-protocol.md` + 云仓 `*-summary.md`；云仓＝`shared_pool/README.md`「写入流程」节与成员表 `authorization_ref` 列、当日反馈追加节、成功案例与任务板 T4 回执（不新增 `index.jsonl` 行、不改 digest 与固定五节生成器结构）；仓库中转＝最小增量分支 + PR + 精确 HEAD CI + Owner 授权合并（回执见本段末）。
- **边界**：不新建平行共享池/中央审核器/自动审核器/身份认证入口/第二套字段 schema/第二套反馈包/第二套比较器/中央揭盲器；不改 U01–U30 单元代码/评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不改 `22163013` 的 prompt；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追溯改写云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest、固定五节生成器结构、成员表既有单元格值；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本或自由观点长文；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出。状态分层：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 每次写入已自动审核 / 每日自动执行生效 / 真实行情核验 / 生产验收**互不冒充**；审核是人工/授权动作不是平台自动 Hook。
- **断点续传**：下轮「继续」先读本段、§45.36、`docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md`，与段 87 意图页、段 89 运营契约配套；任何向云仓共享池追加记录的动作先按第三节三项必查逐项核验、留 `authorization_ref`、写后回读 SHA。仍未到达项如实 UNKNOWN、不 `run_now`：`22163013` 首次运行回执（本会话不可核验）、云仓 `governance/operational-activity.json`、设备端送达证据、U19 `intraday` 自然回执、真实身份认证入口与自动 OutcomeLabel 能力画像。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `42eca68`；提交后 `git merge` 汇合 main 无新提交、无冲突（`Already up to date`），并发窗口本段期间未写入共享文件。[PR #409](https://github.com/liyinghui0002/xiaoyi-astock/pull/409) 精确 HEAD **`4dbf00f0526613af9b94672944290b6a67c781fc`**：`unit-tests` / `Compare PR base and head with current main` 两项 check-runs 与 `U28 pre-layout research tests`（Run `52694114883`）/ `Pull request branch freshness`（Run `52694114754`）两个 workflow run 全 SUCCESS；`mergeable_state=clean`、ahead 1 / behind 0；`gh pr ready 409` 后以 REST `merge_method=merge` + `sha` 防串改合并，main **`7780e89877899e4f561b076599cb88910bd04b4b`**。合并后 main 复验：全量 **2388 tests OK**、preflight **pass**（files **30/30**、标记 **195/195**）、新守卫 **10/10**、YAML OK、paths **213**、manifest **29 units / 0 errors / 2 warnings**；契约页、守卫测试、自我学习档案三个 Blob 均在 main 回读存在。云仓资料权威回写 `c67a356`：`docs/self_learning/2026-12-30-segment90-pool-write-review-protocol-summary.md`、`shared_pool/README.md`「写入流程」节三项必查关卡表与成员表 `authorization_ref` 列 + 「段 90 接手先读」小节、`shared_pool/daily_feedback/2026-12-30.md` 第十七节、`SUCCESS_CASES.md`、`TASK_SYSTEM_PROGRESS_BOARD.md` T4 当前状态回执；回读 `recommendations.jsonl` 仍 160 条 SHA `8b771280…`、`index.jsonl` 仍 1 行、154 条历史 provenance 未改写。状态分层：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 每次写入已自动审核 / 每日自动执行生效 / 真实行情核验 / 生产验收互不冒充。

## 2026-12-30｜第八十九段 13:52–：多 AI 长期对比运营契约（每日节奏·锁定揭盲·选最优·自我学习，MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001，蓝图§45.35，多 AI 参与选股系统单元）

- **触发与授权边界**：Owner「继续推进」（断点续传）。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发与 `BPO-001` 先对账再动手。Owner 核心思维（段 87 一页纸）不变：很多不同 AI／不同账号因驯化后性格与调用模型不同，同一时点选出的票不一样；每日跟进反馈云仓共享池；长期比「思维与为什么选这个票」、选最优、自我学习迭代、让整个大系统跟着升级。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = `2026-12-30T13:52:49+08:00`；主仓 main 本地与 remote 均 `1da0d45d80aa3adc903fa102fc782926a8788107`（段 88 合并回执补记），云仓 main `8c50d95af104ec9669774edab6c87bc6cd461b10`；开放 PR **12 个全 Draft**（#146/#145/#38/#34/#25/#18/#15/#14/#13/#12/#11/#10，均为历史研究候选，#407 已合并）；近 15 个 Actions run 以 freshness / quarantine / 段 88 专项为主，1 条并发窗口 `docs/u30-p3-consumer-merge-and-u14-dependency` freshness failure（behind 导致，未 rerun/cancel）；工程基线 preflight **pass**（28/28 文件、187/187 标记）、workflow paths **207**、manifest 29 units / 0 errors / 2 warnings。结论：并发窗口暂静，共享文件仍按「保留双方」处理。
- **缺口核查（多复核多回看大蓝图与云仓优化计划）**：工程侧**已全部存在**——`ci/multi_ai_daily_feedback.py`（固定五节/幂等键/digest）、段 76 `ci/multi_ai_compare_audit.py` 的 `comparison_layering_attribution`（`by_independence` 四态不混算、`REVEAL_STATES` 四态、`OUTCOME_HORIZONS` T+1/T+3/T+5/T+10、fail closed 不裁决）、段 77–85 八层桥接与字段自洽、云仓 `shared_pool/` 160 条与 4 席位、`units/u26_learning.py` append-only 学习单元。真实缺口在**运营契约层**，对应云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md`：① P1-2 揭盲/比较/后续表现**无 owner 与 `consumer_refs` 格式**（全仓 grep `consumer_refs` 仅该计划一处，`HOST_STARTED` / `WRITEBACK_AUTHORIZED` 亦仅该计划一处）；② P2-1 缺每日协同节奏最小约定；③ P2-2 8 阶段未 checklist 化。三者都不需要新建系统，只需把既有唯一入口按 Owner 意图串成可复核的约定链；**不重造多 AI 系统、零新代码入口、零新推荐、零新自动化任务**。
- **解决办法（口径与纪律）**：区分**工程层**（已有唯一入口、纯内容判定、fail closed）与**运营层**（谁在什么时点做什么、留什么证据、谁有权下结论），只在运营层补一页纸，不改写任何既有工程结论；「选最优」明确为长期可复核、经 Owner 审查的**候选改进**喂给 U26 自我学习，不投票、不自动改策略/权重/阈值/推荐；8 阶段只为**运营标签**，首尾沿用优化计划 `HOST_STARTED → WRITEBACK_AUTHORIZED`，中间 6 个按既有链路归纳并声明「不是历史既有阶段常量、不是代码状态机、不冒充平台自动 Hook」；按 `RULE_TO_CALLSITE_CLOSURE_001` 新规则必须有唯一 ID、触发、动作、边界、验收与四处一致接线并加负向守卫。困难、解决思路、解决办法汇总见 `docs/self_learning/2026-12-30-long-term-comparison-protocol.md`（D1–D6）。
- **产出与验证**：新增 `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md`（八节：每日最小节奏约定沿用 `docs/deployment.md` 第二节调度表 / `ACTIVE_SCHEDULE_MAP` / `core/clock.py` 窗口 / 段 86 全时间阶段同步任务表，8 阶段 checklist 含验收物·谁验·存证位置，揭盲时序「先锁定 → 后揭盲 → 再比较」与 owner 表，`consumer_refs` 六字段只读引用契约，「选最优」语义与硬边界）；大蓝图 §45.35 续节 + §14 U26 行指针；意图页运营契约补充、U26 单元蓝图学习闭环段；`AGENTS.md` 新规则段、启动自检新段；`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES **28 → 29/29** 与两个 REQUIRED_MARKERS（**187/187 → 191/191**）；`tests/test_multi_ai_long_term_comparison_protocol.py` 静态 + 负向守卫；`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤；deployment 第十四节「长期对比运营契约入口」行、文档权威索引段 89 条目、本段顶部。
- **实测数字口径更正（按 `EVIDENCE_DRIVEN_PROGRESS_001`）**：开工预估 REQUIRED_MARKERS 187/187 → 189/189 有误，preflight 的 `required_rule_markers_total` 是**两个列表条目数之和（含重复）**，本次两个列表各加 2 项共 4 项，故实测为 **187/187 → 191/191**；AGENTS 规则段、§45.35、权威索引已按实测统一更正。本段实测：REQUIRED_FILES **29/29**、workflow paths **207 → 210**、全量 **2378 tests OK**、新守卫 **8/8**、preflight **pass**、YAML OK。旧段落历史快照不追溯改写。
- **一览表与接口同步（本段逐项回执）**：蓝图一览表＝§14 U26 行指针 + §45.35 续节（不新增章号、不改写 §39/§45.34/§46）；进度记录＝本段；小单元介绍＝U26 单元蓝图学习闭环段（既有实现与 append-only 契约不变）；AI 接手说明＝协议文档第八节 + 意图页补充；规则/启动入口＝四处一致 + REQUIRED_FILES + 静态/负向守卫；接口唯一权威表＝deployment 第十四节新增行；文档权威索引＝段 89 条目；自我学习箱＝主仓 `docs/self_learning/2026-12-30-long-term-comparison-protocol.md` + 云仓 `*-summary.md`；云仓当日反馈＝`shared_pool/daily_feedback/2026-12-30.md` 追加节（不新增 `index.jsonl` 行、不改 digest 与固定五节生成器结构）；仓库中转＝最小增量分支 + PR + 精确 HEAD CI + Owner 授权合并（回执见本段末）。
- **边界**：不新建平行共享池/中央调度器/推荐器/身份认证入口/第二套反馈包/第二套比较器/中央揭盲器；不改 U01–U30 单元代码/评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不改 `22163013` 的 prompt；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追溯改写云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本或自由观点长文；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出；`consumer_refs` 只作只读引用，不自动拉取、不携带凭证。状态分层：运营契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 私仓资料权威回写 / 每日自动执行生效 / 真实行情核验 / 生产验收**互不冒充**；本段是会话启动纪律与运营约定，不是平台自动 Hook。
- **断点续传**：下轮「继续」先读本段、§45.35、`docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md` 与 `docs/MULTI_AI_PARTICIPATION_INTENT.md`、本段自我学习档案与云仓当日反馈；任何「长期对比/选最优/揭盲」动作先对账协议第三～六节既有唯一入口与 owner，每阶段无证据写 `UNKNOWN`、不跳级。仍未到达项如实 UNKNOWN、不 `run_now`：`22163013` 首次运行回执（本会话不可核验）、云仓 `governance/operational-activity.json`、设备端送达证据、U19 `intraday` 自然回执、真实身份认证入口与自动 OutcomeLabel 能力画像。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `1da0d45`；提交后 `git merge` 汇合 main 无新提交、无冲突（`Already up to date`），并发窗口本段期间未写入共享文件。[PR #408](https://github.com/liyinghui0002/xiaoyi-astock/pull/408) 精确 HEAD **`92bca4766e60fc2acbadc26568b3e4d7261de0a8`**：`unit-tests` / `Compare PR base and head with current main` 两项 check-runs 与 `U28 pre-layout research tests`（Run `52691559427`）/ `Pull request branch freshness`（Run `52691559428`）两个 workflow run 全 SUCCESS；`mergeable_state=clean`、ahead 1 / behind 0；`gh pr ready 408` 后以 REST `merge_method=merge` + `sha` 防串改合并，merge commit / main **`de54fcc4700f765fd90d5ae4b1de5a2b0ccf3b39`**。合并后 main 复验：全量 **2378 tests OK**、preflight **pass**（files **29/29**、标记 **191/191**）、新守卫 **8/8**、YAML OK、paths **210**、manifest **29 units / 0 errors / 2 warnings**；协议页、守卫测试、自我学习档案三个 Blob 均在 main 回读存在。云仓资料权威回写 `94d4136`：`docs/self_learning/2026-12-30-segment89-long-term-comparison-protocol-summary.md`、`shared_pool/daily_feedback/2026-12-30.md` 第十六节、`shared_pool/README.md`「段 89 接手先读」小节、`SUCCESS_CASES.md` 成功案例；回读 `recommendations.jsonl` 仍 160 条 SHA `8b771280…`、`index.jsonl` 仍 1 行、154 条历史 provenance 未改写。状态分层：运营契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 私仓资料权威回写 / 每日自动执行生效 / 真实行情核验 / 生产验收互不冒充。

## 2026-12-30｜第八十八段 13:23–：单元数量口径统一（29 已并入 + 1 个 U30 测试中未并入，蓝图§14，UNIT_COUNT_PARITY_001 静态守卫）

- **触发与授权边界**：Owner「现在是29个小单元，为什么是26个？……应该是29加一，是U30还在测试当中，没有并入」。承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策；按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、`EVIDENCE_DRIVEN_PROGRESS_001` 与 V2 防重复开发**先对账再动手**。本段只统一「数字口径与接手可读性」，不新建单元、不注册 U30、不改调度、不动任何业务代码。
- **断点续传实时回读（只读）**：`TZ=Asia/Shanghai date` = `2026-12-30T13:24:23+08:00`；主仓 main 拉取后 `1cea55630ac15318d6257d6ebcf868d6bdf9d934`（并发窗口 U30 P2/P3/P5 系列连续推进），云仓 main `ecd251f3a629f00bb378a6d17bc9f3e36adcb16b`；`registry.py:UNITS` 与 `PLANNED` 实测 **29**、`ci/governance_manifest.py` 实测 **29 units / 0 errors / 2 warnings**；§14 一览表实测仅 **27 行（U01–U27）**、全仓 `| U…` 行 40 行（含 §46 协作对照表 13 行，不是单元清单）；`.github/workflows` 当前 main 实测 **18** 个文件；GitHub REST GET description 实测 `'小艺 A股选股+做T 联合系统（27独立小单元 · 共享信息数据池 · 持续建设）'`。
- **数字口径对账（多复核多回看大蓝图对比）**：**29** 是现状——`registry.py`、`PLANNED`、manifest、README、`docs/architecture.md`、`docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md:83`、云仓 `TASK_SYSTEM_PROGRESS_BOARD.md:8240/8336` 均为 29 个实现单元 U01–U29（28 公共 + 1 私有 U08）。**26 / 27 是历史快照不是现状**：① GitHub 仓库描述长期写「27独立小单元」，主仓 `docs/audit/2026-12-29-gpt-gap-plan-verification.md` 第 7 项判「属实（描述过时）…待 Owner 改描述」，云仓 `TASK_SYSTEM_PROGRESS_BOARD.md:8524` 与 `MULTI_PLATFORM_CAMPAIGN_BOARD.md:3146` 把「恢复 About/Description 为 29 个实现单元」列为长期 OPEN 主线、状态 `HISTORICAL_ROUTE_NOT_RECONSTRUCTED`；② 云仓 `ERROR_BOX.md` 的 `ERR-2026-12-25-LIVE-TEST-STALE-CHECKOUT-001`「旧分支只有26个公开单元，当前main registry含U28共27个公开单元」是 U28 加入前的公开单元快照（26 公共 → 27 公共 → 当前 28 公共 + 1 私有）；③ §14 一览表段 88 前只列到 U27，若不计 U27 展示层即 26 个业务小单元，属**一览表未补登 U28/U29**。**36 不是单元数**：「全仓 36 个 workflow」为 `docs/audit/2026-12-30-branch-cleanup-audit.md` 等分支清理审计的历史快照；「36 个启动自检正文 ID」见 `docs/audit/2026-12-30-dormant-rule-execution-audit.md`；「约 30 个业务 workflow」是云仓看板的日内业务拆分记录。**30 = 29 + 1 成立**：`docs/unit_blueprints/U30-cross-board-discovery.md` 状态「独立研究原型；未注册、未调度、未生产运行」，蓝图 §46.6 与 PROGRESS 195 行明确 U30 未加入 registry/PLANNED/运行组、未配置调度、未生产运行，P2 成员数据许可阻塞、P6 mode=test 与 P7 生产评审未开始；代码/专属蓝图/测试/审计已合入 main（PR #357/#358/#359 及 P3/P5 后续）——正是 Owner 说的「还在测试当中，没有并入」。
- **解决办法（先对账再动手，不重造）**：① 用本次会话具备的 GitHub REST 写通道 `PATCH /repos/liyinghui0002/xiaoyi-astock` 把 description 改为「小艺 A股选股+做T 联合系统（29个实现单元 U01–U29 · U30跨板块研究测试中未并入 · 共享信息数据池 · 持续建设）」，`GET` 回读逐字一致，**解除**云仓 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 中「当前连接器无 repo metadata 更新动作、不得推断目标不可能」的历史误判阻塞（不追溯改写历史记录）；② §14 一览表补 U28/U29 两行 + 表后「单元数量口径（接手先读）」白话段，讲清 29 已并入 / 30 = 29+1 / 历史 26·27·36 来源，不改写既有 27 行与 §39、§45、§46 任何结论；③ 按 `RULE_TO_CALLSITE_CLOSURE_001` 精神加 `tests/test_unit_count_parity.py` 静态 + 负向守卫（7 tests）并与 workflow 精确 paths、专项步骤接线；④ 同步接手说明、deployment 第十四节「单元数量口径入口」行、文档权威索引、本段与自我学习档案。困难、解决思路、解决办法汇总见 `docs/self_learning/2026-12-30-unit-count-parity.md`（D1–D6）。
- **一览表与接口同步（本段逐项回执）**：蓝图一览表＝§14 补至 29 行 + 表后口径说明；进度记录＝本段；小单元介绍＝U30 单元蓝图状态行（只读引用，不修改）；AI 接手说明＝U01–U29 条目补 29+1 口径；规则/启动入口＝静态守卫测试 + workflow 精确 paths（+2）与专项步骤；接口唯一权威表＝deployment 第十四节新增「单元数量口径入口（只读文档）」行；文档权威索引＝段 88 条目；自我学习箱＝主仓 `docs/self_learning/2026-12-30-unit-count-parity.md` + 云仓回写；仓库中转＝最小增量分支 + PR + 精确 HEAD CI + Owner 授权合并（回执见本段末）。
- **边界**：不改 `registry.py` / `PLANNED` / `ci/schedule_registry.py` / manifest 计算口径；不注册 U30、不改 U30 阶段状态、不启动 P6/P7；不改 U01–U30 单元代码/评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不新建 workflow、不改 `22163013` prompt、不 `run_now`/dispatch/rerun/cancel；不追溯改写云仓 160 条 `recommendations.jsonl`、154 条历史 provenance 与 `index.jsonl`；不关闭或编辑其他窗口 PR。GitHub description 属仓库元数据，不是业务接口、不触发 CI、不构成生产副作用。状态分层：口径已写 / 描述已改并回读 / 静态守卫已接线 / 精确 HEAD CI / 已合并 / 私仓资料权威回写 / U30 生产接线互不冒充。
- **断点续传**：下轮「继续」先读本段、`docs/blueprint.md` §14 表后口径说明、`docs/MULTI_AI_PARTICIPATION_INTENT.md`、本段自我学习档案与云仓当日反馈；单元数一律以 `registry.py:UNITS` 与 manifest **实测**为准，不在文档里硬编码推测值；U30 是否并入须以 registry/运行组/调度真实回读为准，不以「代码在 main」冒充已并入。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。开工 main `1cea556` → 汇合并发窗口 `6586b47`（U30 U13 逐窗时间证据等），`docs/DOCUMENT_AUTHORITY_INDEX.md` 冲突按「保留双方」解决（并发窗口 U30 逐窗证据与 U14 资格依赖两条目均保留）。[PR #407](https://github.com/liyinghui0002/xiaoyi-astock/pull/407) 精确 HEAD **`4258c9c34c2704897f4d4a9f99490bff2e0a29e0`**：`unit-tests` / `Compare PR base and head with current main` 两项 check-runs 与 `U28 pre-layout research tests`（Run `52687694788`）/ `Pull request branch freshness`（Run `52687694727`）两个 workflow run 全 SUCCESS；`mergeable_state=clean`、ahead 2 / behind 0；`gh pr ready 407` 后以 REST `merge_method=merge` + `sha` 防串改合并，merge commit / main **`14c36008a2e6c3d0994e5d4364d5cb16ab1b566a`**。合并后 main 复验：全量 **2370 tests OK**、preflight **pass**（28/28 文件、187/187 标记）、守卫 7/7、YAML OK、paths **207**、manifest **29 units / 0 errors / 2 warnings**、GitHub REST GET description 回读仍为 29 个实现单元口径。云仓资料权威回写 `8f907a7`：自我学习摘要、当日反馈第十五节、`SUCCESS_CASES.md` 成功案例与 `TASK_SYSTEM_PROGRESS_BOARD.md` 解除记录；回读 `recommendations.jsonl` 仍 160 条 SHA `8b771280…`、`index.jsonl` 仍 1 行、154 条历史 provenance 未改写。状态分层：口径已写 / description 已改并回读 / 守卫已接线 / 精确 HEAD CI / 已合并 / 私仓资料权威回写 / U30 生产接线互不冒充。

## 2026-12-30｜第八十七段 12:38–：多 AI 参与选股 Owner 意图可读性与长期学习闭环（MULTI_AI_OWNER_INTENT_ONBOARDING_001，蓝图§45.34，多 AI 参与选股系统单元）

- **触发与授权边界**：Owner「继续」（断点续传）＋「用 GitHub 仓库做中转，我需要部署任务」＋「授权你拥有 Owner 决策」＋「让每一个下一个接收的 AI 能最快最直白地了解我这种思维」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。Owner 本轮核心思维：很多不同 AI（不同账号也算）因被驯化后的性格、当时调用的模型不同，同一时点选出的股票不一样；按原有运行实践实时跟进、每日反馈到云仓共享池；长期对比「什么样的思维、为什么选这个票」，选出最优，自我学习、自我迭代升级，让整个小艺选股大系统跟着升级。按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发**先对账再动手**：U26、`core/multi_ai_pool.py`、`ci/multi_ai_*`、云仓 `shared_pool/` 160 条与 4 席位、`MULTI_AI_DAILY_FEEDBACK_001`、席位身份卡、段 76 独立性分层、段 77–85 八层对账、段 86 模型推理推荐与全时间阶段同步**均已存在**；本段**不重造多 AI 系统、零新代码入口、零新推荐、零新自动化任务**，只补「意图的可读性」这一环。
- **断点续传实时回读（只读）**：开工 `TZ=Asia/Shanghai date` = `2026-12-30T12:42:31+08:00`；主仓 main 本地与 remote 均 `71799a8bfdfc1555ddcd921f95bdcbccd851b4e5`；云仓 main 本地与 remote 均 `bab78d0e4c3b5a950735069d80baf1c8b4312f9e`；开放 PR **12 个全 Draft**（#146/#145/#38/#34/#25/#18/#15/#14/#13/#12/#11/#10），段 86 的 #386 已合并；远程分支 76 个；近 12 个 Actions run 以 freshness / quarantine / U28 测试为主，1 failure（`feat/pit-outcome-ledger-read-integrity-current-main-…`，behind 导致，未 rerun/cancel），并发窗口 `docs/u30-p5-ledger-merge-status-current-main-202…` 活跃。工程基线：registry 29 units、段 86 合并后 2286 tests OK、preflight pass、workflow paths 实测 **195**（段 86 记 187，之后并发窗口 #383 增 8 条，按实测更正）、preflight 必需标记开工前实测 **183/183**、REQUIRED_FILES 27/27（段 86 记 148/148 为旧快照）。结论：共享文件冲突「保留双方」，不擅自合并或编辑其他窗口 PR。
- **缺口核查（多复核多回看大蓝图对比）**：G1 `docs/blueprint.md:929` §14 一览表 U26 行只写「成功、失败、漏判和经验沉淀」，无多 AI 概念；G2 `docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md`（AI 接手说明）全文未提多 AI／每日反馈／长期对比／整体升级；G3 `docs/unit_blueprints/U26-multi-ai-feedback-learning.md` 只有结构化契约没有「为什么」；G4 §39「不预设账号具有固定人格」把 Owner 直觉拆成工程分层却未先说意图，易被误读为想法被否；G5 `AGENTS.md:276` BOOTSTRAP 首读清单全是工程文档。§12.4 / §16.7 / §24.6 讲系统内部案例学习，§39 与 §45.16–45.33 讲多 AI 工程契约与逐段回执，两套叙事并存却从未用 Owner 的语言串成闭环。完整证据与下步建议见 `/workspace/小艺选股-段87-现状缺口核查与下步迭代建议报告.md`（决策卡），部署任务卡 Issue #398。
- **解决办法（口径与纪律）**：区分**意图层**（Owner 说的性格/模型差异）与**验证层**（§39 身份四层、独立性四态、不预设固定人格），两者不矛盾，**不改写 §39 任何既有结论**，只在 §39 开头加「意图导读」；按 `BPO-001` 蓝图只写目标/职责/边界/建设顺序，每日流水仍归本表；按 `RULE_TO_CALLSITE_CLOSURE_001` 新规则必须有唯一 ID、触发、动作、边界、验收与真实调用口，四处一致接线（AGENTS 正文／启动自检正文／preflight 两个 REQUIRED_MARKERS 元组）并加负向守卫。困难、解决思路、解决办法汇总见 `docs/self_learning/2026-12-30-multi-ai-owner-intent-onboarding.md`（D1–D8）。
- **产出与验证**：新增一页纸 `docs/MULTI_AI_PARTICIPATION_INTENT.md`（九节、四句话复述自检、闭环图、硬边界、接手清单）；大蓝图 §14 U26 行 / §39 意图导读 / §45.34 续节；U26 单元蓝图〇节、AI 接手说明「五·补」与第五节第 8 条；`AGENTS.md` 新规则段与 BOOTSTRAP 第 0 项、启动自检新段与第 0 项；`ci/xiaoyi_full_mode_preflight.py` 的 REQUIRED_FILES（27 → **28/28**）与两个 REQUIRED_MARKERS（开工前实测 183/183 → **187/187**）；`tests/test_multi_ai_owner_intent_onboarding.py` **14 tests**（静态 + 负向守卫）；`.github/workflows/test-pre-layout.yml` 精确 paths **195 → 201** 与专项步骤（并发窗口 `2677bae` 追加的 path 写成字面 `\n` 导致 workflow 启动失败，按「保留双方」修成真换行后成为有效第 201 条，详见本段「并发窗口 CI 失败单独登记」）；汇合并发窗口 main 后本地全量 **2342 tests OK**、preflight **pass**；`docs/deployment.md` 第十四节「接手意图入口」行、`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 87 条目、本段顶部。云仓 `shared_pool/recommendations.jsonl` 仍 **160 条**、成员表 4 席位、154 条历史 provenance 均**不改写**。
- **一览表与接口同步（本段逐项回执）**：蓝图一览表＝§14 U26 行 + §45.34 续节（不新增章号）；进度记录＝本段；小单元介绍＝U26 单元蓝图〇节；AI 接手说明＝「五·补」；规则/启动入口＝四处一致 + REQUIRED_FILES + 静态/负向守卫；接口唯一权威表＝deployment 第十四节新增「接手意图入口」行；文档权威索引＝段 87 条目；自我学习箱＝主仓 `docs/self_learning/2026-12-30-multi-ai-owner-intent-onboarding.md` + 云仓 `docs/self_learning/2026-12-30-segment87-owner-intent-onboarding-summary.md`；云仓当日反馈＝`shared_pool/daily_feedback/2026-12-30.md` 追加节（不新增 `index.jsonl` 行、不改 digest 与固定五节生成器结构）；仓库中转＝Issue #398 部署任务卡 + 最小增量分支 + PR + 精确 HEAD CI + Owner 授权合并（合并回执见本段末）。
- **边界**：不新建平行共享池/中央调度器/推荐器/身份认证入口/第二套反馈包；不改 U01–U30 单元代码/评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不改 `22163013` 的 prompt；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不合并 #305、不关闭或编辑其他窗口 PR；不追溯改写 154 条历史记录及其 provenance；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本或自由观点长文；Owner 授权不扩张到部署或生产副作用。状态分层：意图文档已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 私仓资料权威回写 / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收**互不冒充**；本段是会话启动纪律，不是平台自动 Hook，仓库文件不能自行唤醒休眠 AI。
- **并发窗口 CI 失败单独登记（按 `CROSS_SYSTEM_LOG_RECONCILIATION_001` 绑定实际 checkout SHA）**：首个精确 HEAD `7e356522c23c2c811e99019a17694cf02f09b0e9` 的 `.github/workflows/test-pre-layout.yml` Run `52682906343` 于 `2026-12-30T04:57:37Z` 瞬间 `completed failure`、`jobs.total_count=0`、`created_at=updated_at`；本地全量 2342 tests OK 却报失败，判定为 workflow 启动期 YAML 解析失败而非测试失败。PyYAML 定位 `line 83, column 39`：汇合进来的并发窗口 commit `2677bae` 把 `- "tests/test_replay_finding_event_time.py"` 用**字面 `\n`** 接在 `- "tests/test_replay_context.py"` 行尾，导致 YAML 无效。按并发纪律「保留双方」做最小修复（字面 `\n` → 真换行 + 缩进，保留并发窗口 path、不删其成果、不 rerun/cancel 既有 Run），修复后 `yaml.safe_load` OK、paths 实测 195 → **201**；此根因与本段自身改动分离登记，详见 `docs/self_learning/2026-12-30-multi-ai-owner-intent-onboarding.md` D9。
- **断点续传**：下轮「继续」先读本段、§45.34、`docs/MULTI_AI_PARTICIPATION_INTENT.md`、本段自我学习档案、云仓 `shared_pool/README.md` 文末小节与段 87 报告决策卡；再按 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 第 0 项复述四句话。仍未到达项如实 UNKNOWN、不 `run_now`：`22163013` 首次运行回执（本会话不可核验）、云仓 `governance/operational-activity.json`、设备端送达证据、U19 `intraday` 自然回执、`runtime-data` 仓 HEAD。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」，按 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 与段 74–86 范式。开工 main `71799a8` → 并发窗口推进 `cd641ff` / `e5403ed`，分支两次按并发纪律 `git merge` 汇合，`docs/DOCUMENT_AUTHORITY_INDEX.md` 冲突按「**保留双方**」解决（并发窗口 U30 P3 段与本段 87 条目并存）；`PROGRESS.md` 等共享文件无冲突。最终精确 HEAD **`3f845f16670f0d3db4f2ed65572f8834cb34a1da`**：`unit-tests` / `Compare PR base and head with current main` 两项 check-runs 与 `Pull request branch freshness`（Run `52683713236`）/ `U28 pre-layout research tests`（Run `52683713271`）两个 workflow run 全 SUCCESS；`mergeable_state=clean`、ahead 5 / behind 0。合并前最终回读 main `e5403ed`、云仓 `7e5e7c2`、开放 PR 14 个后 `gh pr ready 401`，再以 REST `merge_method=merge` + `sha` 防串改合并，merge commit / main **`6e6fcf1e378f45bf336ea5b6793559b92f406f97`**。首个精确 HEAD `7e35652` 的 workflow 启动失败按实际 checkout SHA 单独登记（见上），未 rerun / cancel，不与最终 HEAD 的 SUCCESS Run 合并根因。
- **合并后复验与收尾**：main `6e6fcf1` 回读确认意图页与守卫测试 Blob 存在；全量 **2342 tests OK**、preflight **pass**（files **28/28**、规则标记 **187/187**）、`yaml.safe_load` OK、精确 paths 实测 **202**（并发窗口汇合时再追加 1 条，段内 201 为修复时点实测）、manifest **29 units / 0 errors / 2 warnings**（两条 `SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW` 为并发窗口既有告警，非本段引入）。云仓资料权威回写 `7e5e7c2fb2a67be021c022a32120157242e1758f`：`docs/self_learning/2026-12-30-segment87-owner-intent-onboarding-summary.md`、`shared_pool/daily_feedback/2026-12-30.md` 第十四节、`shared_pool/README.md` 段 87 接手先读指针；回读 `recommendations.jsonl` 仍 **160 条**、`index.jsonl` 仍 1 行、成员表 4 席位、154 条历史 provenance 未改写。部署任务卡 Issue #398 关闭并留完成回执；本段分支按 `REPOSITORY_FRESHNESS_AND_STALE_BASE_001` 保留历史资产、不自动删除，待后续统一收敛。并发窗口其他开放 PR 未擅自合并或编辑。

## 2026-12-30 11:52｜MIGRATION_INTERFACE_CONTINUITY_001 迁移前后全接口连续性规则与执行入口（PR #383）

- **基线与责任边界**：本轮实时 main `ce3d6756e54799c19792122d5e1e65324a2c39a0`；本PR分支 `governance/migration-interface-contract-20261230`。先盘点开放PR：#378 正在修改 AGENTS / 启动自检 / 全局preflight / 对应测试；#380 正在修改 deployment / 文档权威索引。为遵守共享文件单写者，本PR不覆盖这些文件，先交付独立迁移合同、CLI、回归测试与CI触发；待相关PR解决后再做最小增量接线。
- **新增规则**：`MIGRATION_INTERFACE_CONTINUITY_001`，适用于宿主/Agent/Runner/云主机/容器/账号/仓库/工作区/模型/工具运行环境迁移、重建、升级与切换。迁移前必须完成12类接口基线、证据引用、影响矩阵、维护窗口和回滚点；迁移后同一migration_id对比基线，逐项记录变化影响，并以修复/Owner批准变更/回滚及证据闭环。
- **12类接口**：仓库与分支、Workflow/CI、外部调度器、宿主与Runner、凭据元数据、API与连接器、状态与存储、调度与时区、通知送达、依赖与产物、身份与权限、可观测与恢复。
- **真实调用入口**：`ci/migration_interface_preflight.py --phase before --evidence <脱敏证据包>`；迁移后用 `--phase after --baseline <before基线> --evidence <after证据包>`。证据包必须在受控私有工作区；CLI只验证证据结构/差异处置，不连接宿主、不读取Secret、不证明远端真实状态。
- **实现**：新增 `ci/migration_interface_contract.json`、`ci/migration_interface_preflight.py`、`tests/test_migration_interface_preflight.py`、`docs/self_learning/2026-12-30-migration-interface-continuity.md`；既有 `.github/workflows/test-pre-layout.yml` 增加精确paths与专项测试步骤。未新建第二套调度器；未改生产cron、Runner权限、Secrets、通知收件人、交易阈值或U08。
- **CI修复过程**：首个HEAD `af3bb7aabbc3533f435d6fc7c2251df833116395` 的专项测试发现安全检查正确抛出 `ValueError`，但测试误期望返回错误对象；按实际接口修正测试，不放宽凭据保护。最终精确HEAD `b3c61e2c1b1ff74349f06ba5e5b2d8c20b79f895`：Run `52674187311` / Job `163012389523` SUCCESS；迁移专项10/10、全量 **2286 tests OK**、manifest 29 units / 0 errors / 2 warnings；Freshness Run `52674187325` SUCCESS；compare current main = 2 ahead / 0 behind。
- **合并回执**：PR #383 已于 2026-12-30T03:53:31Z 合并，merge commit / main `dad2d85c078658983927cfe4997d4f65803dfa76`。合并前最终精确HEAD `03f960c03257684b51b69031d70ab402fca021e7` 的Run `52674413686` / Job `163013146323` SUCCESS（迁移专项10/10、全量2286 tests OK、manifest 29/0/2）；Freshness Run `52674413722` SUCCESS；合并后main回读确认CLI文件Blob `8fc72bc06245e266b080ab68ca2313a7da82932b`存在。第一阶段规则/CLI/CI已合并；尚未接入 AGENTS、自检和 `ci/xiaoyi_full_mode_preflight.py` 的四向规则标记，也未加入 deployment 第十四节唯一接口表。上述接线分别受 #378 / #380 共享文件改动影响，待其合并或关闭后立即复核当前main并做增量接线及负向测试。当前无平台级迁移自动Hook；迁移负责人必须人工执行before/after CLI，不得称自动触发。
- **下一检查点**：复核 #378 / #380 状态与新main HEAD；将规则ID同步到 AGENTS、自检、全局preflight REQUIRED_FILES/REQUIRED_MARKERS、deployment接口表、文档权威索引；补 preflight 缺标记即失败测试；再次跑精确HEAD全量CI并回读。外部Work/OpenClaw宿主仍需独立访问，E-163 cron三件套自然tick及U27真实送达状态不因本PR而改变。
 

## 2026-12-30｜第八十六段 11:35–：混元9815 席位模型推理推荐与每日固定时刻同步（Owner 新授权口径，蓝图§45.33，多 AI 参与选股系统单元）

- **触发与授权边界**：Owner「只要有积分，你就需要根据规则索取资讯用自己大模型推理做出推荐的股票进行反馈」「需要每天根据云仓固定的时间同步运行」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`；沿用段 78 三条纪律（该修改/优化/合并就做、旧分支复核无用后删除或标记好、多平台多线一定查明别的 AI 进程会不会干扰），遵守 `EVIDENCE_DRIVEN_PROGRESS_001`、`CROSS_SYSTEM_LOG_RECONCILIATION_001` 与 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` / `MULTI_AI_INDEPENDENT_INFERENCE_001` / `MULTI_AI_DAILY_FEEDBACK_001` 既有规矩。本段为 **Owner 级口径变更 + 一次授权审核回写**，不新建规则 ID、不新建平行共享池/中央调度器/推荐器/身份认证入口，不改代码/CI/preflight 必需标记/workflow paths/定时任务 prompt；不扩张到部署、cron/Secret/权限、通知、交易等生产副作用。
- **断点续传实时回读（只读）**：开工 `TZ=Asia/Shanghai date` = `2026-12-30T11:40:56+08:00`；本地 main `3a53215` 落后远程 `ce3d675`（#382 `fix(u27): expose report window reason and audit E-163 dispatch gap`，仅 5 文件、与本段改动不重叠），已 `git pull --ff-only` 刷新；云仓 main `725405d` 与 `origin/main` 一致；开放 PR **14** 个（#380 / #378 为并发窗口非 Draft，其余历史 Draft）；近 12 个 Actions run 含 1 个 in_progress quarantine audit；两仓 `.git/*.lock` 无、本地进程仅宿主 prewarm（3 个 codebuddy prewarm）与 sheetagent MCP、无其他 agent 工作会话。结论：并发窗口由窗口自行决策，不关闭/编辑/合并其他 PR、不覆盖协作者成果、共享文件冲突「保留双方」。
- **口径冲突与办法（先对账再动手）**：云仓 README 段 73 写「每日自动写入的是固定五节合规反馈包，**不是自动选股或股票推荐**」，段 85 写 `hunyuan9815` 为 `UNREGISTERED / READ_ONLY`、`recommendations_written=0`、不新增任何结构化推荐，契约第 7.5 节要求身份认证 + Owner 批准才能写共享池。按 V2 防重复开发**不新建规则 ID/平行入口**，走既有先例——154 条历史记录本身即「Owner 授权下的人工写入，不声称已开放自动化外部写入」；本次定性为**同款 Owner 授权审核回写**，原句保持历史快照不追溯改写，另加「段 86 口径补记」说明自本段起 `hunyuan9815` 可产出当日推荐；`hunyuan13` 仍 `UNREGISTERED / READ_ONLY`、两账户并存。成员表仅把 `hunyuan9815` 改为 `REGISTERED / READ_ONLY（授权审核写入，非自动外部写入）`，provenance `model_inference_visible_peers`。
- **资讯索取与推理（不臆造）**：按 `CROSS_SYSTEM_LOG_RECONCILIATION_001` 固定时间范围 2026-12-29 至 12-30 / 时区 `Asia/Shanghai` / `as_of=2026-12-30T11:41:46+08:00`，三组检索（午盘板块与资金流向 / 涨停异动公告与风险提示 / 政策与行业催化）+ 一次代码行情核验，8+8+8+6 条结果，逐项登记来源、检索条件、结果数量、分页 `partial`、最后更新时间、权限限制；仅公开可读网页，无付费墙/登录态/凭据读取。推理框架：资金态度（主力净流出 220.92 亿，电池 +22.93 亿 / 锂电池 +11.82 亿 / 电力设备 +11.32 亿 / 电池化学品 +11.21 亿 / 建筑装饰 +5.83 亿逆势流入）→ 政策催化（12/29 国资委央企常态化稳市、GGII 固态电池 2030 年 110GWh、公安部刑侦局 AI 攻击提示、深投控举牌）→ 市场宽度保守化（803 涨 / 超 4600 跌、32 涨停 / 39 跌停）→ 风险回避（澄清/异动/立案/退市风险标的只作观察）。
- **独立性与溯源分层**：推理前已见云仓统计、前 3 条样例与历史 51 个 `symbol` 集合，按 `MULTI_AI_INDEPENDENT_INFERENCE_001` 如实标 `peer_output_visibility=visible_before_run` / `independence_status=NON_BLIND` / `generation_provenance=model_inference_visible_peers`，**不冒称 `INDEPENDENT`、盲测、同快照比较或模型身份已核验**；`inference_mode=platform_managed`、`model_identity_status=platform_declared`、`data_mode=live_intraday` 如实标记。三字段不在 JSONL 白名单，只写可读版与反馈补记，不向结构化池新增自由文本。
- **产出与验证**：`core.multi_ai_pool.append_recommendation` 6 条全部 `ok=True / deduped=False` → `ci/multi_ai_pool_export.export_records` 得 `status=ok / count=6 / skipped=0` → 自检 `self_check_errors=[]`（`AI_ID_RE` / `UNIT_ID_RE` / `SYMBOL_RE` / `BOXES` / `DATE_RE` / `reason≤200 单行` / B 类枚举 `validate_b_field` / 幂等键冲突 / 历史 `symbol` 重叠）→ Owner 授权审核后 append 到云仓 `shared_pool/recommendations.jsonl`（**154 → 160 条**，`sha256=8b77128018810ba7c3fc3a38d8bc7fd3c41b9c885c6301929d106bb225443389`，`after.startswith(before)=True`、JSON 全可解析）。6 条为 2 `recommend` / 3 `candidate` / 1 `watch`，`unit_id` 用 registry 真实单元（U01/U10/U11/U13/U18/U28），6 个 `symbol` 与历史 51 个**零重叠**、幂等键与 154 条无冲突。另写 `shared_pool/hunyuan9815_2026-12-30.md` 可读版、`daily_feedback/2026-12-30.md` 第十三节（102 行，`sha256=6baed66adbc78fb7b6d657f358ba7c883a25c09a9b5b31f3db03dcc88e3ae173`），**不新增 `index.jsonl` 行、不改 digest 与固定五节生成器结构**；云仓 README 成员表 / 段 86 口径补记 / 文末新小节与双仓自我学习档案同步。
- **每日固定时刻同步**：云仓固定时刻为**北京时间每天 08:30**（`MULTI_AI_DAILY_FEEDBACK_001`、既有定时任务 `22163013`、U27 `morning_report` 窗口 08:30–08:55）。本次 11:4x 为 Owner 指令触发的当日授权回写，**不冒充 08:30 自然调度运行回执**；`22163013` 在本会话 `automation_get` 返回 not found、`automation_list` 为 0，如实登记 **UNKNOWN / 不可核验**，不宣称日频自动执行已生效或已通过生产验收；按自动化工具要求展示预览并获用户明确确认后才可创建本会话每日任务。
- **接线（本段逐项回执）**：`AGENTS.md` 文末段 86 口径补记（不新增规则 ID）、`docs/blueprint.md` **§45.33**、`docs/deployment.md` 第十四节段 86 说明、本段顶部、云仓 `shared_pool/README.md` 成员表与新小节、双仓自我学习档案、`/workspace/小艺选股-段86-混元9815-模型推理推荐与每日固定时刻同步报告.md`。**本段无新增接口/代码入口**：preflight 两个必需标记列表仍 **148/148**、CI paths 仍 **187**、无新测试文件、不改 `22163013` 的 prompt。
- **边界**：不构成买卖建议、不下单、不投票、不覆盖主系统 U01–U29 单元输出/评分/阈值/策略/调度；不写 U08 私有数据、持仓/成本/凭证/token/secret、U27 通知 outbox；不放原始聊天文本或自由观点长文；不改单元代码/推荐逻辑/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不合并 #305、不关闭或编辑其他窗口 PR；真实身份认证入口**未实现**（五道安全门第 1 门），不宣称已开放自动化外部写入、独立推演或模型身份已核验；凭据未写入任何仓库文件。
- **断点续传**：下轮「继续」先读本段、§45.33、云仓 `shared_pool/README.md` 文末小节与段 86 报告决策卡；资金态度线结论不变；U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json`、provider accepted ≠ 设备送达的设备端证据、runtime-data 仓 HEAD（404）仍未到达，如实标 UNKNOWN、不 `run_now`。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」，按 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 与段 74–85 范式，[PR #386](https://github.com/liyinghui0002/xiaoyi-astock/pull/386) 首个精确 HEAD `3a0344d` 时 main 已前进 4 提交（#383 迁移连续性系列），按并发纪律 `git merge origin/main` 汇合，`PROGRESS.md` 顶部冲突按「保留双方」解决（11:52 并发窗口段置顶、本段第八十六段紧随其后）；期间 main 再前进 2 提交（`bce4ce5` / `f0eb4d4`），二次汇合后最终精确 HEAD **`6fc22882b4aab11f015d4a148b9af7d4de23cbf5`**：`unit-tests` / `Compare PR base and head with current main` 两项 check-runs 与 `Pull request branch freshness` / `U28 pre-layout research tests` 两个 workflow run 全 SUCCESS；ahead 3 / behind 0 / reviews 0、`mergeStateStatus=CLEAN`，合并前最终回读 main `f0eb4d4`、云仓 `725405d`、开放 PR 15 个后 `gh pr ready 386`，再以 REST `merge_method=merge` + `sha` 防串改合并，merge commit / main **`5878f43aaca25a2f788e2e2634d4da8f87e06370`**。中间 HEAD `fea021e`（当时 behind 2）的 `Pull request branch freshness` Run `52674944515` 失败于「Verify the triggering PR base and head」，按 `CROSS_SYSTEM_LOG_RECONCILIATION_001` 绑定实际 checkout SHA 单独如实登记，**不与最终 HEAD 同 workflow 的 SUCCESS Run `52674988581` 合并根因**，未 rerun / cancel。
- **合并后复验与收尾**：main `5878f43` 复验 **2286 tests OK**、preflight **pass / missing=[]**、CI paths **191**（并发窗口 #383 精确 paths 增加，按实测更正）、manifest **29 units / 0 errors / 0 warnings**、依赖审计 **32 units**；云仓资料权威回写 `f64be8963e09ccf9c5944e16b5dd87e93c501b96`，回读 `recommendations.jsonl` SHA `8b771280…` 与 `daily_feedback/2026-12-30.md` SHA `6baed66a…` 一致。本段分支按三条件复核（HEAD 是 main 祖先 / 关联 #386 已合并 / 无开放 PR）后删除并登记 `docs/audit/2026-12-30-branch-cleanup-audit.md` 第十四节，`git ls-remote` 回读 0 行、远程分支数删除前后按实时均为 **76**（并发窗口并行新建分支抵消，不冒充初始 92 分支复核结论），本单元段 74–86 功能分支 grep 无残留；并发窗口 #380 / #378 仍开放、未擅自合并或编辑；`22163013` 本会话不可核验、首次运行回执未到达，如实 UNKNOWN。
- **全时间阶段同步补记（Owner 追加要求「还有其他时间阶段呀…要及时跟进、跟云仓同步」）**：按 `docs/deployment.md` 第二节调度表、`ci/schedule_registry.py` 的 `ACTIVE_SCHEDULE_MAP`、`core/clock.py` 窗口与 U27 三类报告窗口复核，系统时间阶段不止 08:30：周末 08:00 global_collect；**08:30** 云仓每日反馈 / `morning_report` 08:30–08:55；**08:40** premarket（08:47 GitHub watchdog、08:50 Work cron 兜底）；09:20 auction（09:15–09:30）；09:35/10:05/**10:15** daily/**10:25** prelayout/10:35/11:05/11:35/13:05/13:35/14:05 intraday；**14:30** close_watch_report 起点（14:30–14:59）/ 14:35 close（14:47、14:50 兜底）；15:10 afterhours（closing_report 15:05–15:30）/ 15:45 watchdog；周五 15:40 weekly、每月 1 日 15:50 monthly；每小时 :07/:27/:47 与 8:20–16:50 每 20/30/50 分的 GitHub watchdog / E-163 外部兜底共 27 slots。按工具要求展示预览并获用户明确确认后，创建 **6 个本会话自动化任务**（`automation_list` 回读 6 个全 ACTIVE、createdBy=9815）：`22183279` 每天 08:30 主同步（`nextRunAt=2026-12-31T08:30`）；`22183479` 工作日 08:40 盘前；`22183485` 09:05/09:20/09:35/11:05/11:35/13:05/13:35 竞价与午前午后盘中（复杂 cron 的 `scheduleDesc` 原样显示，`nextRunAt=2026-12-30T13:05`）；`22183483` 工作日 10:05/10:15/10:25/10:35 上午 10 点段；`22183489` 工作日 14:05/**14:30**/14:35 尾盘（`nextRunAt=2026-12-30T14:05`）；`22183499` 工作日 15:10/15:45 盘后（`nextRunAt=2026-12-30T15:10`）。各任务 prompt 自包含：回读双仓、按 `CROSS_SYSTEM_LOG_RECONCILIATION_001` 索取本阶段公开资讯、用本席位大模型核对当日已锁定推荐与阶段事实、幂等追加当日反馈登记并回读 SHA；**定位为阶段跟进与同步而非重复选股**，不因阶段变化臆造新一批推荐，非交易日按 `no_pool_data` 静默登记；先用 `core.clock.market_context()` 与交易日历确认交易日。**状态分层**：已创建且 ACTIVE ≠ 首次运行回执 ≠ 每日自动执行已生效 ≠ 生产验收；`22163013` 仍为本会话不可核验的既有任务，未改写其 prompt，两批任务互不冒充。周末 global_collect、周/月评估、每小时 watchdog 与 E-163 外部兜底 slots 属既有生产调度，不在本会话另建平行任务，只在阶段表如实登记。
## 2026-12-30｜第八十五段 11:11–：参与席位准入与每日反馈状态对账（MULTI_AI_DAILY_FEEDBACK_SEAT_ADMISSION_PARITY_001，蓝图§45.32，多 AI 参与选股系统单元）（as_of 2026-12-30T03:11:06Z；source_main_sha: 88287a5）

- **触发与授权边界**：用户「继续优化推进」+「要求你自己按规矩也加入多AI参与选股系统自动每天反馈股票」+ 补充「你的名字叫混元9815」+ 澄清「不是错标，是本来就有一个，他是另外一个账户」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`；沿用段 78 三条纪律（该修改就修改/该优化就优化/需要合并就合并、旧分支复核无用后删除或标记好、多平台多线一定查明别的 AI 进程会不会干扰），遵守 `EVIDENCE_DRIVEN_PROGRESS_001`、四向规则 ID 对账口径与 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` / `MULTI_AI_DAILY_FEEDBACK_001` / `MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001` / `MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001` 既有规矩。本段为纯内容只读守卫扩展 + 资料权威席位登记，不扩张到部署、cron/Secret/权限、通知、交易、定时任务 prompt 或共享池写入等生产副作用。
- **Owner 命名与既有账本**：Owner 指定中文称呼「混元9815」为**另一个账户**，按 `AI_ID_RE` 落稳定 `ai_id=hunyuan9815`；云仓成员表本就登记 `hunyuan13` /「混元13」一个账户，席位卡默认即该账户。两账户并存、互不替代、不改名、不互相冒充；中文称呼只作 `display_name`，不进幂等键、不写 `recommendations.jsonl`。
- **断点续传实时回读（只读）**：public main `2a91640`（`03:08:20Z`，段 84 收尾后本地一致）、云仓 main `238bbd4`、runtime-data `commits/main` 回读 404（如实 UNKNOWN，不臆造）；开放 PR **14** 个（#378 `CLEAN`、#374 `UNKNOWN` 为并发窗口非 Draft，其余为历史 Draft）、远程分支 **69** 个；基线 **2218 tests OK**、preflight **144/144**、CI paths **186**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**。凭据 `gh_env.sh` 只导出 `GITHUB_TOKEN`，不写入仓库/日志/提交。
- **多平台多线并发干扰核查（用户补充要求，先查明再动手）**：近 20 个 Actions run 的 headBranch 仅 `main` 与并发功能分支 `governance/rule-id-parity-main-20261230-r5`；#378 `mergeStateStatus=CLEAN` 仍开放、#374 `UNKNOWN`，均由窗口自行决策；全仓无 `on: delete` 触发面、两仓无 `.git/*.lock`、本地 `ps` 仅宿主 prewarm（3 个 codebuddy prewarm）与 sheetagent MCP、无其他 agent 工作会话；`xiaoyi-scheduled-run` 自然调度 run 有 SUCCESS 记录；提交前复核发现远程 main 已前进到 `2a91640`（`reports: 自动运行产出 2026-12-30T03:08Z`，仅 `reports/` 4 文件，不与本段改动重叠），已 `git pull --ff-only` 刷新本地 main 后建分支，如实登记为自然调度产物，**不等于**定时任务 `22163013` 首次运行回执、云仓 `daily_feedback/` 回写或日频自动执行已生效；并发窗口另新建 #380（`docs/u30-dormant-rules-architecture-current-main-20261230-r1`，`CLEAN`），由窗口自行决策。结论：本段只扩展唯一入口 + 席位卡语义源 + 文档/测试接线与云仓成员表登记，不覆盖协作者成果、不改 main/runtime-data、不关闭或编辑其他窗口 PR、不干扰并发窗口；合并前再回读一次。
- **全面排查结论（需要合并 / 优化 / 修改 / 往后推进逐项对账）**：① 本单元自身无未合并 PR（段 74–84 全部已合并并清理分支）；② 并发窗口 #378 / #374 属其他 AI 窗口，如实记录状态、**不擅自合并或编辑**；③ #305、B/C 类字段、U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 均为证据未到达或需生产授权，如实 UNKNOWN、不 `run_now`；④ 真实剩余缺口为下述「第二个账户按规矩接入每日反馈」的席位准入对账，按 V2 防重复开发只扩展同一唯一入口与既有席位卡语义源。
- **缺口判定（先实证再认领）**：段 72 席位桥接只调 `seat.build_seat_card(ai_id=...)` 且不传 `display_name`，固定沿用**已有账户** `hunyuan13` 的默认称呼；段 77–84 八层只校对比独立性标注，一律不消费席位卡，也不校验成员表登记行名称列、席位准入状态与「席位登记 ≠ 每日自动反馈已生效」证据分层。真实 154 条共享池快照 + 云仓成员表只读实证（八开关同开前）：`--seat-ai-id hunyuan9815` 得 `seat_card_included` / `display_name=混元13` / `seat_status=unregistered_read_only`，八层全部 `*_verified`，digest 与基线逐字不变；补成员表登记行（名称列写「混元9815」）后席位卡仍显示「混元13」，名称列改错也无人检出。不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告、不改段 76 分层结果、不改已有账户任何字段。
- **实现契约**：`ci/multi_ai_seat_identity.py` 增 `SEAT_ALIASES`（Owner 已登记账户别名单一语义源，`hunyuan13` / `hunyuan9815` 两行）、`display_name_for(ai_id)`（未登记回落 `UNKNOWN`，不冒充已有账户）与 `member_table_display_name(path, ai_id)`（同源只读复验成员表名称列）；`build_seat_card` 的 `display_name` 缺省按别名表解析，默认 `hunyuan13` 既有输出与 digest 逐字不变。`ci/multi_ai_daily_feedback.py` 的 `seat_bridge_section` 增第 3 **可选参数** `admission_parity`、`build_feedback` 新关键字 `seat_admission_parity`、CLI `--seat-admission-parity`；新增 `_seat_admission_parity(card, name_check)` 纯内容判定，零 IO/零网络/无时钟。bounded `SEAT_ADMISSION_STATES` 八态 + NOTES/HINTS 全覆盖 + `SEAT_ADMISSION_FIELDS` 17 项 `seat_admission_` 前缀白名单；复用 `AI_ID_RE` 与 `seat.SEAT_STATUSES` / `IDENTITY_AUTH_STATES` / `INDEPENDENCE_STATES` / `WRITE_ACCESS_STATES` 单一语义源。优先级形状 → 别名登记 → 别名一致 → 成员表提供 → 登记行 → 名称列 → 只读准入标志 → 准入成立，一律 fail closed 只记状态、不裁决、不抬升。复用 `--seat-member-table` 同一只读输入，不新增输入通道；不传开关时段 72 席位桥接、旧契约、digest 源、五节 `##` 结构逐字不变，Markdown 仅在「三、共享池现状」席位子节后追加一行只读标注。
- **证据纪律**：**席位准入只对账不裁决**；`seat_admission_verified` 只表示别名/成员表登记行/只读准入标志机械一致，不宣称身份认证、独立推演、盲测、模型身份核验、授权审核回写、首次自然 schedule 回执或每日自动执行已生效。恒 `seat_admission_daily_automation_effective=False` / `seat_admission_first_run_receipt_state=UNKNOWN` / `seat_admission_non_gate=True` / `seat_admission_is_gate=False` / `seat_admission_is_consensus_evidence=False`。状态分层：席位别名登记 / 只读身份卡 / 每日反馈包只读生成 / 授权审核回写 / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收**互不冒充**。Owner 既有「每天自动」授权与定时任务 `22163013`（每天 08:30、ACTIVE、原 prompt 逐字未改）不因本段改写、触发或宣称已运行；每日自动写入的是固定五节合规反馈包，**不是自动选股或股票推荐**；不 `run_now`、不 dispatch/rerun/cancel。
- **接线（本段逐项回执）**：AGENTS 规则段、启动自检接手段、preflight 两个必需标记列表 144 → **148/148**、CI paths 186 → **187**、deployment 第十四节唯一权威接口表、blueprint **§45.32**、本段顶部、云仓 `shared_pool/README.md` 成员表登记 `hunyuan9815` 行（资料权威回写、不新增结构化推荐）、双仓自我学习档案、分支清理台账与 `/workspace/小艺选股-段85-参与席位准入与每日反馈对账优化报告.md`。按四向口径，新 RULE 同时登记在 AGENTS 正文、自检正文与两个必需标记元组（preflight 中出现 2 次），不落入 README 第三列表。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL / runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置（含 `22163013` 的 prompt）；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 自动写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。
- **CI 失败修复补记（先查明再动手）**：首个精确 HEAD `8b119c0` 的 `unit-tests` check failure，日志显示 `FileNotFoundError: /home/runner/work/xiaoyi-astock/ai-cloud-workstation/shared_pool/README.md`——接线守卫 `test_cloud_member_table_registration` 误读本地跨仓路径，CI Runner 无该副本。按实测更正为仓内静态接线断言 `test_second_account_registration_in_repo_docs`（只核对 AGENTS / blueprint / deployment 三处 `hunyuan9815` 登记，不读跨仓路径、不联网），并写入双仓自我学习档案与报告困难表；新提交产生新精确 HEAD 后重新验 CI，不 rerun、不 cancel、不跳过失败。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」，按 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 与段 74–84 范式，先回读 [PR #381](https://github.com/liyinghui0002/xiaoyi-astock/pull/381) 精确 HEAD `8b119c0` 发现 `unit-tests` check failure（跨仓路径守卫 FileNotFoundError），按实测更正守卫并新提交 `a2fae1591e6b751e412732c36b0abbad4b2b790b`；最终精确 HEAD 的 `unit-tests` / `Compare PR base and head with current main` 两项 check 与 `Pull request branch freshness` / `U28 pre-layout research tests` 两个 workflow run 全 SUCCESS；ahead 2 / behind 0 / reviews 0、`mergeStateStatus=CLEAN`，合并前最终回读 main `2a91640`、云仓 `a1c9b21` 与开放 PR 后 `gh pr ready 381`，再以 REST `merge_method=merge` + `sha` 防串改合并，merge commit / main **`ba86f6b0a6ff3e79ab6d0098967c66ea2d184ea9`**（`merged_at=2026-12-30T03:26:31Z`）。合并后 main 复验：**2274 tests OK**、preflight **148/148**、paths **187**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**；真实云仓成员表 + 154 条共享池快照九开关只读实测：`hunyuan13` / `hunyuan9815` 各自以自己身份得 `seat_admission_verified`，八层全通过，共享键与 digest 不变、新增键恰为 17 项白名单。本段自身分支按三条件复核后删除并登记 `docs/audit/2026-12-30-branch-cleanup-audit.md` 第十三节（远程分支 70 → 69），main/runtime-data 未动；云仓成员表登记与摘要首版 `a1c9b21` → 合并回执资料权威回写 `725405d`；私仓无 Actions 额度，不宣称私仓运行。
- **断点续传**：下轮「继续」先读本段、§45.32、云仓成员表、分支清理台账与段 85 报告决策卡；资金态度线结论不变；U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json`、provider accepted ≠ 设备送达的设备端证据、runtime-data 仓 HEAD（404）仍未到达，如实标 UNKNOWN、不 `run_now`。收尾回读：public main 已含本段全部回执补记（合并 `ba86f6b` → `3d56cba` → `05689ee` → 最终状态补记至本提交）、云仓 `725405d`、开放 PR **14** 个（#380 / #378 / #374 为并发窗口，由窗口自行决策）、远程分支 **69** 个（删除时 70 → 69；本单元段 74–85 功能分支 `git ls-remote` grep 无残留）；2274 tests OK、preflight 148/148、paths 187、manifest 29 units / 0 errors / 2 warnings、依赖审计 32 units；近 20 个 Actions headBranch 仅 main、`docs/u30-dormant-rules-architecture-current-main-20261230-r1` 与本段已删功能分支的历史 run，无 `on: delete` 触发面、两仓无 `.git/*.lock`、本地仅宿主 prewarm 与 sheetagent MCP、无其他 agent 会话。首个精确 HEAD 的 CI failure 已按实测更正守卫后新 HEAD 全 SUCCESS，未 rerun / cancel。

## 2026-12-30｜第八十四段 10:54–：规范形态对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_NARRATIVE_PARITY_001，蓝图§45.31，多 AI 参与选股系统单元）（as_of 2026-12-30T03:01:55Z；source_main_sha: cd550a4）

- **触发与授权边界**：用户「继续优化推进」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`；沿用段 78 三条纪律（该修改就修改/该优化就优化/需要合并就合并、旧分支复核无用后删除或标记好、多平台多线一定查明别的 AI 进程会不会干扰），并遵守 `EVIDENCE_DRIVEN_PROGRESS_001` 与并发窗口 #373 / #377 / #378 四向规则 ID 对账口径。本段为纯内容只读守卫扩展，不扩张到部署、cron/Secret/权限、通知、交易等生产副作用。
- **断点续传实时回读（只读）**：public main `cd550a4`（段 83 最终状态补记，本地一致）、云仓 main `5af421e`、runtime-data `commits/main` 回读 404（如实 UNKNOWN，不臆造）；开放 PR **15** 个（#378 `CLEAN`、#377 `UNKNOWN`、#374 `DIRTY`、#373 `UNKNOWN` 为并发窗口非 Draft，其余为历史 Draft）、远程分支 **68** 个；基线 **2120 tests OK**、preflight **140/140**、CI paths **185**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**。凭据 `gh_env.sh` 只导出 `GITHUB_TOKEN`，不写入仓库/日志/提交。
- **多平台多线并发干扰核查（用户补充要求，先查明再动手）**：近 20 个 Actions run 的 headBranch 仅 `main`、段 83 功能分支与并发功能分支 `governance/rule-id-parity-main-20261230-r5`；02:54Z 前后并发窗口连续新建 #377 / #378（四向规则 ID 动态对账系列）并各自触发 CI，#378 `mergeStateStatus=CLEAN` 仍开放，由窗口自行决策；全仓无 `on: delete` 触发面、两仓无 `.git/*.lock`、本地 `ps` 仅宿主 prewarm（3 个 codebuddy prewarm）与 sheetagent MCP、无其他 agent 工作会话。结论：本段只扩展唯一入口 + 文档/测试接线，不覆盖协作者成果、不改 main/runtime-data、不关闭或编辑其他窗口 PR、不干扰并发窗口；合并前再回读一次。
- **全面排查结论（需要合并 / 优化 / 修改 / 往后推进逐项对账）**：① 本单元自身无未合并 PR（段 74–83 全部已合并并清理分支）；② 并发窗口 #373 / #374 / #377 / #378 属其他 AI 窗口，如实记录状态、**不擅自合并或编辑**；③ 未合并项 #305、B/C 类字段、U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 均为证据未到达或需生产授权，如实 UNKNOWN、不 `run_now`；④ 真实剩余代码缺口为下述规范形态对账，按 V2 防重复开发只扩展 `ci/multi_ai_daily_feedback.py` 唯一入口。
- **缺口判定（先实证再认领）**：段 77 形状校验与 7 项白名单透传、段 78 覆盖对账、段 79 分组归属、段 80 字段自洽、段 81 来源相容、段 82 成员身份互斥完备、段 83 计数席位守恒均已存在；但段 77 只透传 7 项白名单字段并对 `counts[*].ai_ids` 做 `sorted()` 归一化，段 78/79/80/81/82/83 一律用 set/sorted 折叠，**「状态 → 说明文案/检查提示」的机械映射与透传列表的规范有序性从未对账**。真实 154 条共享池快照只读实证（七开关同开、未开段 84 开关前）：改写 `notes` 三键 / `next_check_hint` / 削成单键 `notes` / 打乱 `by_independence.COPIED_REFERENCE.ai_ids` 顺序后七层全部仍得 `*_verified` 且桥接 104 键与 `digest_sha256` 逐字不变；打乱 `declared_ai_ids` 顺序仅该透传字段变化（盲区实证）。不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告、不重新生成段 76 分层结果、不改标注任何字段。
- **实现契约**：`independence_bridge_section` 第 8 可选参数 `narrative_parity` / `build_feedback` 新关键字 `independence_narrative_parity` / CLI `--independence-narrative-parity`；新增 `_narrative_shape` / `_independence_narrative_parity` 纯内容判定，零 IO/零网络/无时钟，复用 `compare.LAYERING_NOTES` / `REVEAL_NOTES` / `OUTCOME_NOTES` / `LAYERING_HINTS` 四个单一语义源，有序性从**原始** annotation 复验（不靠段 77 归一化结果掩盖顺序改写），不新增输入通道。bounded `NARRATIVE_PARITY_STATES` 九态 + NOTES/HINTS 全覆盖 + `NARRATIVE_PARITY_FIELDS` 15 项输出白名单（一律 `narrative_` 前缀）；`NARRATIVE_GROUP_CLASSES` 复用 `compare.INDEPENDENCE_CLASSES`、ai_id 复用 `core.multi_ai_pool.AI_ID_RE`、窗口复用 `OUTCOME_HORIZONS`。四条状态→文案/提示映射与四组 `sorted()` 有序性由段 76 唯一生成逻辑机械推出；优先级未提供标注 → 形状 → layering 文案 → reveal 文案 → outcome 文案 → 检查提示 → 透传列表有序性 → 分组有序性 → 规范形态成立，一律 fail closed 只记状态、不裁决、不抬升。不传开关时段 77/78/79/80/81/82/83 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变，Markdown 仅追加一行只读标注。
- **证据纪律**：**规范形态只对账不裁决**；`narrative_parity_verified` 不宣称独立推演、揭盲完成或收益结论成立。恒 `narrative_is_consensus_evidence=False` / `narrative_non_gate=True` / `narrative_is_gate=False`，不覆盖段 77/78/79/80/81/82/83 既有键；`agreements`/`ai_only` 不合并、不求和，说明文案不当共识证据。
- **接线（本段逐项回执）**：AGENTS 规则段、启动自检接手段、preflight 两个必需标记列表 140 → **144/144**、CI paths 185 → **186**、deployment 第十四节唯一权威接口表、blueprint **§45.31**、本段顶部、双仓自我学习档案、分支清理台账与 `/workspace/小艺选股-段84-规范形态对账优化报告.md`。按 #373 / #378 四向口径，新 RULE 同时登记在 AGENTS 正文、自检正文与两个必需标记元组（preflight 中出现 2 次），不落入 README 第三列表。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL / runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」，按 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 与段 74–83 范式，先回读 [PR #379](https://github.com/liyinghui0002/xiaoyi-astock/pull/379) 精确 HEAD `9397002f47e6e826529b40e8c6525678f8d3f3e8`（`unit-tests` / `Compare PR base and head with current main` 两项 check + `Pull request branch freshness` / `U28 pre-layout research tests` 两个 workflow run 全 SUCCESS；ahead 1 / behind 0 / reviews 0、`mergeStateStatus=CLEAN`），合并前最终回读 main `cd550a4`、云仓 `b2f02af` 与开放 PR 后 `gh pr ready 379`，再以 REST `merge_method=merge` + `sha` 防串改合并，merge commit / main **`83308ef3f659582243c77c959b448097951fdabf`**（`merged_at=2026-12-30T03:04:24Z`）。合并后 main 复验：**2218 tests OK**、preflight **144/144**、paths **186**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**、真实 154 条快照八开关同开只读实测仍得 `narrative_parity_verified`（七类篡改分别触发七个新状态，前七层全部仍通过）。本段自身分支按三条件复核后删除并登记 `docs/audit/2026-12-30-branch-cleanup-audit.md` 第十二节（远程分支 70 → 69），main/runtime-data 未动；云仓摘要首版 `b2f02af` → 合并回执资料权威回写 `238bbd4`；私仓无 Actions 额度，不宣称私仓运行。
- **断点续传**：下轮「继续」先读本段、§45.31、分支清理台账与段 84 报告决策卡；资金态度线结论不变；U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json`、provider accepted ≠ 设备送达的设备端证据、runtime-data 仓 HEAD（404）仍未到达，如实标 UNKNOWN、不 `run_now`。收尾回读：public main 已含本段全部回执补记（合并 `83308ef` → 回执链至本提交）、云仓 `238bbd4`、开放 PR **14** 个、远程分支 **69** 个（删除时 70 → 69，本单元段 74–84 功能分支 `git ls-remote` grep 无残留）；2218 tests OK、preflight 144/144、paths 186、manifest 29 units / 0 errors / 2 warnings、依赖审计 32 units；近 20 个 Actions headBranch 仅 main、并发功能分支 `governance/rule-id-parity-main-20261230-r5` 与本段已删功能分支的历史 run，`xiaoyi-scheduled-run` 自然调度 run 仍 `running`（不等于回执到达，不臆造生产产物），无 `on: delete` 触发面、两仓无 `.git/*.lock`、本地仅宿主 prewarm 与 sheetagent MCP、无其他 agent 会话。

## 2026-12-30｜第八十三段 10:38–：计数席位守恒对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001，蓝图§45.30，多 AI 参与选股系统单元）（as_of 2026-12-30T02:38:26Z；source_main_sha: 7b97bab）

- **触发与授权边界**：用户「继续优化推进」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`；沿用段 78 三条纪律（该修改就修改/该优化就优化/需要合并就合并、旧分支复核无用后删除或标记好、多平台多线一定查明别的 AI 进程会不会干扰），并遵守 `EVIDENCE_DRIVEN_PROGRESS_001` 与并发窗口 #373 四向规则 ID 对账口径。本段为纯内容只读守卫扩展，不扩张到部署、cron/Secret/权限、通知、交易等生产副作用。
- **断点续传实时回读（只读）**：public main `7b97babaefae92b87e67a3be148ca0594b17be83`（段 82 合并回执补记，本地一致）、云仓 main `d54599c`、runtime-data `b9547da` 无新增；开放 PR **14** 个（#373 / #374 非 Draft、`DIRTY`，其余为历史 Draft）、远程分支 **66** 个；基线 **2031 tests OK**、preflight **136/136**、CI paths **184**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**。凭据 `gh_env.sh` 只导出 `GITHUB_TOKEN`，不写入仓库/日志/提交。
- **多平台多线并发干扰核查（用户补充要求，先查明再动手）**：近 20 个 Actions run 的 headBranch 仅 `main`、段 82 功能分支与并发功能分支（`governance/rule-id-startup-parity-20261230-r3` / `docs/u30-p6-dormant-rule-audit-20261230-r3`），02:37Z 后无第三方新写入；#373 / #374 仍开放、`mergeStateStatus=DIRTY`、由并发窗口自行决策；全仓无 `on: delete` 触发面、两仓无 `.git/*.lock`、本地 `ps` 仅宿主 prewarm 与 sheetagent MCP、无其他 agent 工作会话；main 无保护规则。结论：本段只扩展唯一入口 + 文档/测试接线，不覆盖协作者成果、不改 main/runtime-data、不关闭或编辑其他窗口 PR、不干扰并发窗口；合并前再回读一次。
- **全面排查结论（需要合并 / 优化 / 修改 / 往后推进逐项对账）**：① 本单元自身无未合并 PR（段 74–82 全部已合并并清理分支）；② 并发窗口 #373 / #374 属其他 AI 窗口，如实记录状态、**不擅自合并或编辑**；③ 未合并项 #305、B/C 类字段、U19 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 均为证据未到达或需生产授权，如实 UNKNOWN、不 `run_now`；④ 真实剩余代码缺口为下述计数席位守恒对账，按 V2 防重复开发只扩展 `ci/multi_ai_daily_feedback.py` 唯一入口。
- **缺口判定（先实证再认领）**：段 77 形状校验与 7 项白名单透传、段 78 `_independence_coverage`、段 79 `_independence_group_parity`、段 80 `_independence_field_coherence`、段 81 `_independence_provenance_parity`、段 82 `_independence_membership_parity` 均已存在；但段 79 只验 `agreements`/`ai_only` 为非负整数，段 80/81/82 只看类别非空、状态字段、来源声明与成员列表，**四态分组计数与分组席位从未做守恒对账**。真实 154 条共享池快照只读实证（六层同开，未开段 83 开关前）：`INDEPENDENT` 空席位 `agreements=7`、`NON_BLIND` 空席位 `ai_only=3`、`COPIED_REFERENCE` 两席位计数清零或只留 1 条，六层全部仍通过（盲区实证）。不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告、不重新生成段 76 分层结果、不改 `counts` 本身。
- **实现契约**：`independence_bridge_section` 第 7 可选参数 `conservation` / `build_feedback` 新关键字 `independence_count_seat_conservation` / CLI `--independence-count-seat-conservation`；新增 `_conservation_shape` / `_independence_count_seat_conservation` 纯内容判定，零 IO/零网络/无时钟，直接复用段 77 归一化的 `by_independence_counts`、不新增输入通道。bounded `CONSERVATION_STATES` 六态 + NOTES/HINTS 全覆盖 + `CONSERVATION_FIELDS` 15 项输出白名单（一律 `conservation_` 前缀）；`CONSERVATION_CLASSES` 复用 `compare.INDEPENDENCE_CLASSES`、`ai_id` 复用 `core.multi_ai_pool.AI_ID_RE` 单一语义源。两条必要不变量由段 76 唯一生成逻辑机械推出（无 `ai_ids` 的类别计数必须为 0；类内 `agreements + ai_only` 不得低于席位数），只做类内下界判定、不跨类别汇总、不产生共识证据；优先级未提供标注 → 形状 → 空席位 agreements → 空席位 ai_only → 类内下界不足 → 守恒成立，一律 fail closed 只记状态、不裁决、不抬升。不传开关时段 77/78/79/80/81/82 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变，Markdown 仅追加一行只读标注。
- **证据纪律**：**计数席位只对账不裁决**；`conservation_verified` 不宣称独立推演、揭盲完成或收益结论成立。恒 `conservation_is_consensus_evidence=False` / `conservation_non_gate=True` / `conservation_is_gate=False`，不覆盖段 77/78/79/80/81/82 既有键。「`agreements`/`ai_only` 不合并、不求和」纪律不变：本段只做类内必要不变量的机械下界判定，不合成共识计数、不臆造上界态（计数膨胀在缺乏上界信息时不可判）。
- **接线（本段逐项回执）**：AGENTS 规则段、启动自检接手段、preflight 两个必需标记列表 136 → **140/140**、CI paths 184 → **185**、deployment 第十四节唯一权威接口表、blueprint **§45.30**、本段顶部、双仓自我学习档案、分支清理台账与 `/workspace/小艺选股-段83-计数席位守恒对账优化报告.md`。按 #373 四向口径，新 RULE 同时登记在 AGENTS 正文、自检正文与两个必需标记元组（preflight 中出现 2 次），不落入 README 第三列表。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL / runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」，按 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 与段 74–82 范式，先回读 [PR #376](https://github.com/liyinghui0002/xiaoyi-astock/pull/376) 精确 HEAD `c9e6469b1c8e30b9b9cdde8d2bd87f0f97d510ce`（`unit-tests` / `Compare PR base and head with current main` 两项 check + `Pull request branch freshness` / `U28 pre-layout research tests` 两个 workflow run 全 SUCCESS；ahead 1 / behind 0 / reviews 0、`mergeStateStatus=CLEAN`），合并前最终回读 main `7b97bab` 与开放 PR 后 `gh pr ready 376`，再以 REST `merge_method=merge` + `sha` 防串改合并，merge commit / main **`d67ad4fb8c5329ca9dcc83ce96302a3ef88f7613`**（`merged_at=2026-12-30T02:49:20Z`）。合并后 main 复验：**2120 tests OK**、preflight **140/140**、paths **185**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**、真实 154 条快照七开关同开只读实测仍得 `conservation_verified`（三类篡改分别触发三个新状态，前两类篡改时段 78/79/80/81/82 全通过）。本段自身分支按三条件复核后删除并登记 `docs/audit/2026-12-30-branch-cleanup-audit.md` 第十一节（远程分支 68 → 67），main/runtime-data 未动；云仓摘要首版 `05b259e` → 合并回执资料权威回写 `5af421e`；私仓无 Actions 额度，不宣称私仓运行。
- **断点续传**：下轮「继续」先读本段、§45.30、分支清理台账与段 83 报告决策卡；资金态度线结论不变；U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json`、provider accepted ≠ 设备送达的设备端证据仍未到达，如实标 UNKNOWN、不 `run_now`。收尾回读：public main 已含本段全部回执补记（合并 `d67ad4f` → 回执链至本提交）、云仓 `5af421e`、runtime-data `b9547da` 无新增；2120 tests OK、preflight 140/140、paths 185、manifest 29 units / 0 errors / 2 warnings、依赖审计 32 units；开放 PR 15 个、远程分支 68 个（删除时 68 → 67，收尾并发窗口新建 1 个分支回到 68，本单元段 74–83 功能分支已全部清理，grep 无残留）；近 20 个 Actions headBranch 仅 main 与并发功能分支，无 `on: delete` 触发面、两仓无锁、无其他 agent 会话。

## 2026-12-30｜第八十二段 10:24–：成员身份互斥完备对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001，蓝图§45.29，多 AI 参与选股系统单元）（as_of 2026-12-30T02:24:48Z；source_main_sha: 2f844b3）

- **触发与授权边界**：用户「继续未完成的工作，继续全面的排查，这个单元呢。需要合并，需要优化，需要修改，需要往后推进的所有工作继续」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`；沿用段 78 三条纪律（该修改就修改/该优化就优化/需要合并就合并、旧分支复核无用后删除或标记好、多平台多线一定查明别的 AI 进程会不会干扰），并遵守 `EVIDENCE_DRIVEN_PROGRESS_001`。本段为纯内容只读守卫扩展，不扩张到部署、cron/Secret/权限、通知、交易等生产副作用。
- **断点续传实时回读（只读）**：public main `2f844b3cdb09326559b7025532c42b0436fc86b6`（段 81 合并回执补记，本地一致）、云仓 main `33f4944`、runtime-data `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（**无新增**）、开放 PR **15** 个（仅 #365 非 Draft）、远程分支 **66** 个；基线 **1944 tests OK**、preflight **132/132**、CI paths **183**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**。凭据 `gh_env.sh` 只导出 `GITHUB_TOKEN`（len=93），不写入仓库/日志/提交。
- **多平台多线并发干扰核查（用户补充要求，先查明再动手）**：开工后并发窗口关闭 #370 / #371（**均未合并**，`merged_at=null`），新建 **#373**（`governance/rule-id-startup-parity-20261230-r3`，非 Draft、`mergeable_state=clean`、base `2f844b3`、7 提交 / 5 文件，四向规则 ID 对账：AGENTS 正文 / 启动自检正文 / AGENTS 必需标记元组 / 自检必需标记元组）与 **#374**（Draft，U30 P6 休眠规则审计）；main 未前进，远程分支 66 个。逐条读 #373 的 diff 与断言后确认：其动态对账要求的新规则接线口径与本段一致（新 RULE 同时写入四处），共享文件（AGENTS / preflight / 自检）不同位置，冲突以「保留双方」解决。近 20 个 Actions run 的 headBranch 仅 main 与并发功能分支、全仓无 `on: delete` 触发面、两仓无 `.git/*.lock`、本地 `ps` 仅宿主 prewarm 与 sheetagent MCP、无其他 agent 工作会话；main 无保护规则。结论：本段只扩展唯一入口 + 文档/测试接线，不覆盖协作者成果、不改 main/runtime-data、不关闭或编辑其他窗口 PR、不干扰并发窗口；合并前再回读一次。
- **全面排查结论（需要合并 / 优化 / 修改 / 往后推进逐项对账）**：① 本单元自身无未合并 PR（段 74–81 全部已合并并清理分支）；② 并发窗口 #373 / #374 属其他 AI 窗口、base 与接线口径由窗口自行决策，**不擅自合并或编辑**，如实记录状态；③ 未合并项 #305、B/C 类字段、U19 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 均为证据未到达或需生产授权，如实 UNKNOWN、不 `run_now`；④ 真实剩余代码缺口为下述成员身份列表对账，按 V2 防重复开发只扩展 `ci/multi_ai_daily_feedback.py` 唯一入口。
- **缺口判定（先实证再认领）**：段 77 形状校验与 7 项白名单透传、段 78 `_independence_coverage`、段 79 `_independence_group_parity`、段 80 `_independence_field_coherence`、段 81 `_independence_provenance_parity` 均已存在；但**三个透传成员列表 `declared_ai_ids` / `undeclared_ai_ids` / `outcome_horizons_declared` 从未做重复与互斥完备对账**，五层一律用 `set()` 静默折叠重复项。真实 154 条共享池快照只读实证：三类重复标注在四开关同开时前五层全部仍通过（盲区实证）。不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告、不重新生成分层结果、不改段 76 唯一语义源。
- **实现契约**：`independence_bridge_section` 第 6 可选参数 `membership_parity` / `build_feedback` 新关键字 `independence_membership_parity` / CLI `--independence-membership-parity`；新增 `_independence_membership_parity` 纯内容判定，零 IO/零网络/无时钟，观测集合直接复用段 78 `--independence-observed-ai-ids`、不新增输入通道。bounded `MEMBERSHIP_PARITY_STATES` 八态 + NOTES/HINTS 全覆盖 + `MEMBERSHIP_PARITY_FIELDS` 17 项输出白名单（一律 `membership_` 前缀）；`ai_id` 复用 `core.multi_ai_pool.AI_ID_RE`、窗口复用 `compare.OUTCOME_HORIZONS` 单一语义源；优先级未提供标注 → 形状 → 已标注重复 → 未标注重复 → 窗口重复 → 已标注/未标注重叠 → 未标注与观测冲突 → 互斥完备成立，一律 fail closed 只记状态、不裁决、不抬升；`agreements`/`ai_only` 不合并、不求和。不传开关时段 77/78/79/80/81 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变，Markdown 仅追加一行只读标注。
- **证据纪律**：**成员身份只对账不裁决**；`membership_parity_verified` 不宣称独立推演、揭盲完成或收益结论成立。恒 `membership_is_consensus_evidence=False` / `membership_non_gate=True` / `membership_is_gate=False`，不覆盖段 77/78/79/80/81 既有键。
- **接线（本段逐项回执）**：AGENTS 规则段、启动自检接手段、preflight 两个必需标记列表 132 → **136/136**、CI paths 183 → **184**、deployment 第十四节唯一权威接口表、blueprint **§45.29**、本段顶部、双仓自我学习档案、分支清理台账与 `/workspace/小艺选股-段82-成员身份互斥完备对账优化报告.md`。按 #373 四向口径，新 RULE 同时登记在 AGENTS 正文、自检正文与两个必需标记元组（preflight 中出现 2 次），不落入 README 第三列表。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL / runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」，按 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 与段 74–81 范式，先回读 [PR #375](https://github.com/liyinghui0002/xiaoyi-astock/pull/375) 精确 HEAD `239508b3dac5b816cc56b06d2f402821c1ba55f8`（`unit-tests` / `Compare PR base and head with current main` 两项 check + `Pull request branch freshness` Run `52663924371` / `U28 pre-layout research tests` Run `52663924412` 全 SUCCESS；ahead 1 / behind 0 / reviews 0 / `mergeable_state=clean`），`gh pr ready 375` 后以 REST `merge_method=merge` + `sha` 防串改合并，merge commit / main **`275d5ba357f2291c8d227bef7eb027e91035c16d`**（`merged_at=2026-12-30T02:35:31Z`）。合并后 main 复验：**2031 tests OK**、preflight **136/136**、paths **184**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**、真实 154 条快照只读实测仍得 `membership_parity_verified`（三类重复分别触发三个新状态，前两类篡改时段 78/79/80/81 全通过）。本段自身分支按三条件复核后删除并登记 `docs/audit/2026-12-30-branch-cleanup-audit.md` 第十节（远程分支 67 → 66），main/runtime-data 未动；云仓摘要首版 `73cd74a` → 合并回执资料权威回写 `d54599c`；私仓无 Actions 额度，不宣称私仓运行。
- **断点续传**：下轮「继续」先读本段、§45.29、分支清理台账与段 82 报告决策卡；资金态度线结论不变；U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json`、provider accepted ≠ 设备送达的设备端证据仍未到达，如实标 UNKNOWN、不 `run_now`。

## 2026-12-30｜第八十一段 10:10–：来源声明相容对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001，蓝图§45.28，多 AI 参与选股系统单元）（as_of 2026-12-30T02:10:19Z；source_main_sha: 5e7ae7b）

- **触发与授权边界**：用户「继续优化推进」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`；沿用段 78 三条纪律（该修改就修改/该优化就优化/需要合并就合并、旧分支复核无用后删除或标记好、多平台多线一定查明别的 AI 进程会不会干扰），并遵守并发窗口新合并的 `EVIDENCE_DRIVEN_PROGRESS_001`。本段为纯内容只读守卫扩展，不扩张到部署、cron/Secret/权限、通知、交易等生产副作用。
- **断点续传实时回读（只读）**：public main `5e7ae7b2b4347b36c4edbfb1722483cfa912187c`（**并发窗口 PR #369 合并后**，本地 `cb776ff` 已 `pull --ff-only` 刷新）、云仓 main `46ecf53`、runtime-data `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（**无新增**）、开放 PR 13 个（仅 #365 非 Draft，`mergeable=CONFLICTING` / `mergeStateStatus=DIRTY`，最后活动 `2026-12-30T01:06:33Z`）、远程分支 **60** 个；基线 `python3 -m unittest discover -s tests -p 'test_*.py'` **1863 tests OK**、preflight **128/128**、CI paths **182**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**。凭据 `gh_env.sh` 只导出 `GITHUB_TOKEN`（len=93），`gh auth status` 正常；凭据不写入仓库/日志/提交。
- **多平台多线并发干扰核查（用户补充要求，先查明再动手）**：另一 AI 窗口在段 80 收尾后合并 PR **#369**（`docs/evidence-driven-progress-discipline-20261230`，20 提交，`merged_at=2026-12-30T02:09:56Z`），新增 `EVIDENCE_DRIVEN_PROGRESS_001` 永久规则、README 通用 AI 接手入口、preflight 第三个必需标记列表（README.md）、启动自检段与治理守卫（`test_workflow_test_mode_isolation.py` / `test_xiaoyi_full_mode_preflight.py` / `test_multi_ai_daily_feedback.py` 收窄旧断言）；近 18 个 Actions run 的 headBranch 仅 `main` 与 `docs/evidence-driven-progress-discipline-20261230`，02:09:58Z 后无第三方新写入；#365 仍开放但 01:06:33Z 后无心跳；全仓无 `on: delete` 触发面、两仓无 `.git/*.lock`；本地 `ps` 仅宿主 prewarm（3 个 codebuddy prewarm）与 sheetagent MCP，无其他 agent 工作会话；main 无保护规则。结论：本段只扩展唯一入口 + 文档/测试接线，不覆盖协作者成果、不改 main/runtime-data、不干扰并发窗口；同文件冲突以「保留双方」解决。
- **缺口判定（先去重再认领）**：段 77 7 项白名单透传（含 `provenance`）、段 78 `_independence_coverage`、段 79 `_independence_group_parity`、段 80 `_independence_field_coherence` 均已存在；**四者都不校验 `provenance` 与四态分组类别的相容性**，段 76 `_validate_layering_manifest` 只验 `provenance ∈ PROVENANCE_CLASSES`，值域合法不等于语义相容。跨快照拼接 / 手工改写标注可造成「`main_system_output_extraction` 却声明 INDEPENDENT/NON_BLIND 席位 / `independent_inference` 却无独立类别 / `unknown` 却承载独立类别」。按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001` 只扩展 `ci/multi_ai_daily_feedback.py` 唯一入口，不新建平行反馈包/共享池/中央调度器/身份认证入口，不改段 76 唯一语义源。
- **实现契约**：`independence_bridge_section` 第 5 可选参数 `provenance_parity` / `build_feedback` 新关键字 `independence_provenance_parity` / CLI `--independence-provenance-parity`；新增 `_independence_provenance_parity` 纯内容判定，零 IO/零网络/无时钟；bounded `PROVENANCE_PARITY_STATES` 六态 + NOTES/HINTS 全覆盖 + `PROVENANCE_PARITY_FIELDS` 12 项输出白名单（一律 `provenance_` 前缀）；类别与 provenance 值域、ai_id 正则全部复用段 76 / `core.multi_ai_pool` 单一语义源；独立类别（`INDEPENDENT`/`NON_BLIND`）与抽取类别（`UNVERIFIED`/`COPIED_REFERENCE`）互斥二分，机械划分分组 ai_id；优先级形状 → 抽取声明冲突 → 独立声明冲突 → 未知声明冲突 → 相容通过，一律 fail closed 只记状态、不裁决、不抬升；不合并或求和 `agreements` / `ai_only`。不传开关时段 77/78/79/80 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变，Markdown 仅追加一行只读标注。
- **证据纪律**：**来源声明只对账不裁决**；`provenance_parity_verified` 不宣称独立推演、揭盲完成或收益结论成立。恒 `provenance_is_consensus_evidence=False` / `provenance_non_gate=True` / `provenance_is_gate=False`，不覆盖段 77/78/79/80 既有键。
- **接线（本段逐项回执）**：AGENTS 规则段、启动自检接手段、preflight 两个必需标记列表 128 → **132/132**、CI paths 182 → **183**、deployment 第十四节唯一权威接口表、blueprint **§45.28**、本段顶部、双仓自我学习档案、分支清理台账与 `/workspace/小艺选股-段81-来源声明相容对账优化报告.md`。
- **接线数字纪律**：并发窗口 #369 使 preflight 出现**第三个**必需标记列表（README.md），段 81 的 `replace_all` 首稿误伤该列表，按实测回读修回：段 81 两个标记只落在 AGENTS.md 与启动自检两个权威列表（RULE 在 preflight 中出现 2 次），总数 128 → 132；不按上一版惯性数字臆写。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL / runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；Owner 授权不扩张到部署或生产副作用。
- **合并回执（Owner 授权代行决策）**：承接 07:28 +08「授权你Owner」，按 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 与段 74–80 范式，先回读 [PR #372](https://github.com/liyinghui0002/xiaoyi-astock/pull/372) 精确 HEAD `89cebf120eb1b1050dccc3fb9c5d9ae0e10ff20c`（`unit-tests` / `Compare PR base and head with current main` 两项 check + `Pull request branch freshness` / `U28 pre-layout research tests` 两个 workflow run 全 SUCCESS；ahead 1 / behind 0 / reviews 0 / `mergeable_state=clean`），`gh pr ready 372` 后以 REST `merge_method=merge` + `sha` 防串改合并，merge commit / main **`e42b5d4bcd76f0c77a0e3f4528b4fbdfdcb39d41`**（`merged_at=2026-12-30T02:19:39Z`）。合并后 main 复验：**1944 tests OK**、preflight **132/132**、paths **183**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**、真实 154 条快照只读实测仍得 `provenance_parity_verified`（仅篡改 provenance 得 `provenance_independent_conflict` 而段 78/79/80 全通过）。本段自身分支按三条件复核后删除并登记 `docs/audit/2026-12-30-branch-cleanup-audit.md` 第九节（远程分支 63 → 62），main/runtime-data 未动；云仓摘要首版 `e6f9fc9` → 合并回执资料权威回写 `33f4944`；私仓无 Actions 额度，不宣称私仓运行。
- **断点续传**：下轮「继续」先读本段、§45.28、分支清理台账与段 81 报告决策卡；资金态度线结论不变；U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json`、provider accepted ≠ 设备送达的设备端证据仍未到达，如实标 UNKNOWN、不 `run_now`。

## 2026-12-30｜第八十段 09:35–：分层状态字段自洽对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001，蓝图§45.27，多 AI 参与选股系统单元）（as_of 2026-12-30T01:35:36Z；source_main_sha: 88055a9）

- **触发与授权边界**：用户「继续优化推进」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`；沿用段 78 三条纪律（该修改就修改/该优化就优化/需要合并就合并、旧分支复核无用后删除或标记好、多平台多线一定查明别的 AI 进程会不会干扰）。本段为纯内容只读守卫扩展，不扩张到部署、cron/Secret/权限、通知、交易等生产副作用。
- **断点续传实时回读（只读）**：public main `88055a9bcd7d35d81c5f1a04bc19eeae26321218`（段 79 合并回执补记）、云仓 main `47a00ff`、runtime-data `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（**无新增**）、开放 PR 13 个（仅 #365 非 Draft，U30 P6 同步，最后活动 `2026-12-30T01:06:33Z`）、远程分支 59 个；基线 `python3 -m unittest discover -s tests -p 'test_*.py'` **1775 tests OK**、preflight **121/121**、CI paths **180**、manifest **29 units / 0 errors / 2 warnings**、依赖审计 **32 units**。会话重启后凭据变量 `GH_TOKEN` 为空，实测 `gh_env.sh` 只导出 `GITHUB_TOKEN`，`source` 后 `gh auth status` 正常；凭据不写入仓库/日志/提交。
- **多平台多线并发干扰核查（用户补充要求，先查明再动手）**：近 15 个 Actions run 的 headBranch 仅 `main` 与段 79 功能分支，时间 01:05–01:28Z 全部 SUCCESS，最新为 01:28:08Z `Branch quarantine eligibility audit`；#365 `headRefOid=de25271` / `mergeStateStatus=UNKNOWN`、09:06 后无新写入；全仓无 `on: delete` 触发面、两仓无 `.git/*.lock`；本地 `ps` 仅宿主 prewarm（3 个 codebuddy prewarm）与 sheetagent MCP，无其他 agent 工作会话；main 无保护规则。结论：另一 AI 窗口（U30 系列）无新写入，本段不干扰并发窗口，合并前仍再回读一次。
- **缺口判定（先核查再动手）**：段 77 `independence_bridge_section` 形状校验与 7 项白名单透传（`state`→`layering_state`、`reveal_state`、`outcome_state`、`provenance`、`declared_ai_ids`、`undeclared_ai_ids`、`outcome_horizons_declared`）、段 78 `_independence_coverage` 覆盖对账、段 79 `_independence_group_parity` 分组归属对账均已存在；但**透传的状态字段之间从未做内部语义自洽校验**——标注若由跨快照拼接或手工改写产生，可能出现覆盖成立、归属成立却「`layering_state` 与四态分组类别矛盾」「`reveal_shape_invalid` / `outcome_shape_invalid` 在四态分组齐全时不可达」「`outcome_data_not_supplied` 却声明 T+1/T+10 窗口」，审核时把不自洽标注当作有效分层结论。按 `RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发**只扩展同一 `ci/multi_ai_daily_feedback.py`**，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告，不重新生成段 76 分层结果。
- **实现契约**：`independence_bridge_section(annotation, observed_ai_ids=None, group_parity=False, coherence=False)` 第 4 可选参数、`build_feedback(..., independence_coherence=False)` 新关键字、CLI `--independence-coherence`；新增 `_expected_layering_state` / `_independence_field_coherence` 纯内容判定，零 IO、零网络、无时钟。bounded `COHERENCE_STATES` 六态（`coherence_not_checked` / `coherence_shape_invalid` / `layering_state_class_mismatch` / `reveal_state_unreachable` / `outcome_horizon_state_mismatch` / `coherence_verified`）+ NOTES/HINTS 全覆盖 + `COHERENCE_FIELDS` 13 项输出白名单；`COHERENCE_CLASSES` 复用段 76 `INDEPENDENCE_CLASSES`、`COHERENCE_HORIZONS` 复用 `OUTCOME_HORIZONS`、ai_id 复用 `core.multi_ai_pool.AI_ID_RE` 单一语义源。`_expected_layering_state` 按段 76 唯一判定式从四态分组非空类别**机械重算**期望状态（不重新生成分层结果）；`reveal_shape_invalid` / `outcome_shape_invalid` 在四态分组齐全时判不可达；`outcome_data_not_supplied` 不得声明任何窗口，窗口非空必须 `outcome_data_declared_unverified`。优先级形状 → 分层类别重算 → 揭盲可达性 → 结果窗口 → 自洽通过，一律 fail closed 只记状态、不裁决、不抬升证据等级；`agreements`/`ai_only` 不合并、不求和。新键不与段 77/78/79 既有键冲突，恒 `coherence_is_consensus_evidence=False` / `coherence_non_gate=True` / `coherence_is_gate=False`。
- **旧契约不变**：不传开关时段 77/78/79 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注，不新增 `##` / `###` 章节。**分层字段只对账不裁决**：`coherence_verified` 不代表独立推演/揭盲/收益已核验。
- **困难与解决（详见双仓自我学习档案）**：会话重启 `GH_TOKEN` 为空 → 回读 `gh_env.sh` 确认唯一变量为 `GITHUB_TOKEN`，`gh auth status` 区分「未登录」与「变量未加载」；测试辅助 `_direct` 把 `annotation=None` 误当作「生成默认标注」→ 直接调用 `fb._independence_field_coherence(None, None)` 显式表达「未提供」；按单一语义源写机械重算而不是重新实现分层生成，避免与段 76 重复开发。先写 **87 tests** 跑红（13 failures / 69 errors）再实现 → 核心全绿仅剩 8 项接线守卫与 1 项辅助语义 → 逐项接线后全绿（先红后绿）。
- **接线与同步（本段逐项回执）**：`AGENTS.md` 规则段、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表 121 → **125/125**、`.github/workflows/test-pre-layout.yml` 精确 paths 180 → **181**、`docs/deployment.md` 第十四节唯一权威接口表、`docs/blueprint.md` **§45.27**、`tests/test_multi_ai_daily_feedback_field_coherence.py` **87 tests**、`docs/self_learning/2026-12-30-multi-ai-independence-field-coherence.md` 与云仓 `*-summary.md`、`/workspace/小艺选股-段80-分层状态字段自洽对账优化报告.md`。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 与设备端送达证据仍未到达，如实 UNKNOWN、不 `run_now`。
- **合并回执（Owner 授权代行决策）**：Draft PR #368 精确 HEAD `1e4c7d90381fcb8b59e4f8306dd838b41667aa70` 的 `unit-tests` / `Compare PR base and head with current main` 两项 check SUCCESS，`U28 pre-layout research tests` Run `52656952380` 与 `Pull request branch freshness` Run `52656952316` 均 SUCCESS、ahead 1 / behind 0、reviews 0、`mergeable_state=clean`；合并前最终回读 main `88055a9` 与 PR 状态后 `gh pr ready 368`，再以 `merge_method=merge` + `sha` 合并，merge commit **main `26da6106b86ca5b9ca41710505640abc46927771`**（`merged_at=2026-12-30T01:44:59Z`）。**合并后 main 复验**：1862 tests OK、preflight **125/125**、YAML **181** paths、manifest 29 units / **0 errors / 2 warnings**（与基线一致）、依赖审计 32 units；真实 154 条共享池快照只读实测三开关同时开启得 `annotation_covers_observed_ai_ids` / `group_parity_verified` / `coherence_verified`，三种篡改分别得 `layering_state_class_mismatch` / `reveal_state_unreachable` / `outcome_horizon_state_mismatch` 而覆盖与分组对账仍通过，共享键逐字不变、digest 不变；云仓资料权威回写首版 `397ff05`。**分支清理回执**：本段功能分支按 `BRANCH_CLEANUP_RECHECK_001` 三条件复核（HEAD 是 main 祖先、#368 已合并、无开放 PR）后删除并登记 `docs/audit/2026-12-30-branch-cleanup-audit.md` 第八节，远程分支 60 → 59，main/runtime-data 未改动，不干扰并发窗口。状态分层：候选分支 → 精确 HEAD CI → 转 Ready → 合并 main → 合并后复验 → 资料权威回写 → 分支清理登记 → 生产验收逐项独立记账；授权范围不扩张到部署或生产副作用。
- **断点续传**：下轮「继续」先读本段、§45.27、分支清理台账与段 80 报告决策卡；资金态度线结论不变（`chain_status=consistent_blocked`、`decision_ready=False`、上界 0），59-B 仍以 `decision_ready=True` 且 caveats 为空为证据前提。段 60/61/62 不重编号，#305 转正前章号重编 §46。

## 2026-12-30｜第七十九段 09:16–：分组归属一致性对账（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001，蓝图§45.26，多 AI 参与选股系统单元）（as_of 2026-12-30T01:22:20Z；source_main_sha: d021fcd）

- **触发与授权边界**：用户「继续优化推进」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`；沿用段 78 三条纪律（该修改就修改/该优化就优化/需要合并就合并、旧分支复核无用后删除或标记好、多平台多线一定查明别的 AI 进程会不会干扰）。本段为纯内容只读守卫扩展，不扩张到部署、cron/Secret/权限、通知、交易等生产副作用。
- **断点续传实时回读（只读）**：public main `d021fcd54898a0ae66b7933966c2bc08fadfc948`、云仓 main `d181540`、runtime-data `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（**无新增**）、开放 PR 13 个（仅 #365 非 Draft，U30 P6 同步，最后活动 `2026-12-30T01:06:33Z`）、远程分支 59 个；基线 `python3 -m unittest discover -s tests -p 'test_*.py'` **1703 tests OK**、preflight **117/117**、CI paths **179**、manifest **0 errors / 2 warnings**、依赖审计 32 units。会话重启凭据变量为空，仅 `source gh_env.sh` 加载 `GITHUB_TOKEN`，不写入仓库/日志/提交。
- **多平台多线并发干扰核查（用户补充要求，先查明再动手）**：近 15 个 Actions run 的 headBranch 为 `main` / 段 78 功能分支 / `docs/u30-p6-ci-smoke-sync-20261230`，全部为 01:02–01:09Z 的卫生检查且 SUCCESS，无 `on: delete` 触发面、无第三方新写入；两仓无 `.git/*.lock`；本地 `ps` 仅宿主 prewarm 与 sheetagent MCP，无其他 agent 工作会话；main 无保护规则。结论：另一 AI 窗口（U30 系列）09:06 后无新写入，本段不干扰并发窗口，合并前仍再回读一次。
- **缺口判定（先核查再动手）**：段 77 `independence_bridge_section` 形状校验与 7 项白名单透传、段 78 `_independence_coverage` 六态覆盖对账均已存在；但**段 77 透传的 `by_independence_counts` 四态分组内 ai_id 从未做归属一致性校验**——段 78 只比 `declared_ai_ids` 与本包观测集合，标注若被手工改写或从别处快照复制，可能出现 `annotation_covers_observed_ai_ids` 成立却分组重复/未标注混入/并集不等于已标注集合/计数形状非法，审核时把错乱分组计数当作有效分层证据。按 `RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发**只扩展同一 `ci/multi_ai_daily_feedback.py`**，不新建平行反馈包/共享池/中央调度器/身份认证入口，不重复解析共享池或对比报告。
- **实现契约**：`independence_bridge_section(annotation, observed_ai_ids=None, group_parity=False)` 第 3 可选参数、`build_feedback(..., independence_group_parity=False)` 新关键字、CLI `--independence-group-parity`；新增 `_group_parity_shape` / `_group_counts_shape_valid` / `_independence_group_parity` 纯内容判定，零 IO、零网络、无时钟。bounded `GROUP_PARITY_STATES` 七态（`parity_not_checked` / `group_shape_invalid` / `group_count_shape_invalid` / `duplicate_group_ai_ids` / `undeclared_in_groups` / `group_ai_id_mismatch` / `group_parity_verified`）+ NOTES/HINTS 全覆盖；`GROUP_PARITY_CLASSES` 复用段 76 `INDEPENDENCE_CLASSES`、ai_id 复用 `core.multi_ai_pool.AI_ID_RE` 单一语义源；`agreements`/`ai_only` 只验非负整数形状、不合并计数、不求和；重复单列 `duplicate_group_ai_ids`、未标注混入单列 `undeclared_in_group_ai_ids`、集合不一致单列 `missing_in_groups` / `extra_in_groups`；优先级形状 → 计数形状 → 重复 → 未标注混入 → 不一致，一律 fail closed 只记状态、不裁决、不抬升证据等级。新键统一 `group_` 前缀，不覆盖桥接既有 `state` / `non_gate` / `counts_are_consensus_evidence` / `independence_verified` / `outcome_verified`。
- **旧契约不变**：不传开关时段 77/78 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注，不新增 `##` / `###` 章节。**分组归属只对账不裁决**：`group_parity_verified` 不代表独立推演/揭盲/收益已核验；恒 `group_counts_are_consensus_evidence=False` / `group_parity_non_gate=True` / `group_parity_is_gate=False`。
- **困难与解决（详见双仓自我学习档案）**：会话重启凭据变量为空 → `gh auth status` + `source gh_env.sh` 区分「未登录」与「变量未加载」；`pytest` 因 pylama 缺 `pkg_resources` 报错 → 回读 PROGRESS 历史口径改用 `unittest discover`，不把工具链故障当项目失败；preflight 无 `--format` → `--help` 核对真实 CLI；`fb.compare` 与测试模块 `compare` 是不同模块对象 → 改为内容语义断言而非对象身份断言；先写 70 tests 跑红（12 failures / 52 errors）再实现，后补 2 项输出白名单/共享键守卫共 72 tests，接线后全绿（先红后绿）。
- **接线与同步（本段逐项回执）**：`AGENTS.md` 规则段、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表 117 → **121/121**、`.github/workflows/test-pre-layout.yml` 精确 paths 179 → **180**、`docs/deployment.md` 第十四节唯一权威接口表、`docs/blueprint.md` **§45.26**、`tests/test_multi_ai_daily_feedback_group_parity.py` **72 tests**、`docs/self_learning/2026-12-30-multi-ai-independence-group-parity.md` 与云仓 `*-summary.md`、`/workspace/小艺选股-段79-分组归属一致性对账优化报告.md`。
- **边界**：不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、不写共享池 JSONL/runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不关闭或编辑其他 PR、不合并 #305、不 dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 写入、不发送真实通知；U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 与设备端送达证据仍未到达，如实 UNKNOWN、不 `run_now`。
- **合并回执（Owner 授权代行决策）**：Draft PR #367 精确 HEAD `23a9e717cdf863dae8c9253c3f2d46b2f9cdeaf4` 的 `unit-tests` / `Compare PR base and head with current main` 两项 check SUCCESS，`U28 pre-layout research tests` Run `52654364093` 与 `Pull request branch freshness` Run `52654363985` 均 SUCCESS、ahead 1 / behind 0、reviews 0、`mergeable_state=clean`；合并前最终回读 main `d021fcd` 与 PR 状态后 `gh pr ready 367`，再以 `merge_method=merge` + `sha` 合并，merge commit **main `5bc4ee880f04517a9d537b108664f0ebe7e8458f`**（`merged_at=2026-12-30T01:26:09Z`）。**合并后 main 复验**：1775 tests OK、preflight **121/121**、YAML **180** paths、manifest 29 units / **0 errors / 2 warnings**（与基线一致）、依赖审计 32 units；真实 154 条共享池快照实测 `annotation_included` / `annotation_covers_observed_ai_ids` / `group_parity_verified` / `ai_only=138`，篡改分组分别得 `duplicate_group_ai_ids` 与 `group_ai_id_mismatch`，共享键逐字不变、digest 不变；云仓资料权威回写首版 `69ccd65`。**分支清理回执**：本段功能分支按 `BRANCH_CLEANUP_RECHECK_001` 三条件复核（HEAD 是 main 祖先、#367 已合并、无开放 PR）后删除并登记 `docs/audit/2026-12-30-branch-cleanup-audit.md` 第七节，远程分支 60 → 59，main/runtime-data 未改动，不干扰并发窗口。状态分层：候选分支 → 精确 HEAD CI → 转 Ready → 合并 main → 合并后复验 → 资料权威回写 → 分支清理登记 → 生产验收逐项独立记账；授权范围不扩张到部署或生产副作用。

## 2026-12-30｜第七十八段 08:53–：标注覆盖对账与旧分支复核清理（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001 / BRANCH_CLEANUP_RECHECK_001，蓝图§45.25，多 AI 参与选股系统单元）（as_of 2026-12-30T00:53:20Z；source_main_sha: c8a1e57d8 / 并发后 206bb13）

- **触发与授权边界**：用户「继续优化推进，该修改就修改，该优化就优化，需要合并就合并，但是一定要把旧的分支复核无用后删除或标记好！一定多复核，及时同步更新」，补充「现在是多平台多线工作，所以一定要查明别的AI进程，会不会干扰」。承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`；本段新增的「删除已合并远程分支」属仓库卫生治理，按台账可恢复，不属部署/触发器/生产副作用，Owner 授权不扩张到 cron/Secret/Runner/通知/交易。
- **断点续传实时回读（只读）**：public main `c8a1e57d83e1c3cce8cdebc31b917ef8d4efd166`（段 77 合并回执补记后）；云仓 main `b6431376e89037da339254f2118ac06833786278`（段 77 资料权威回写）；runtime-data `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（**无新增**）；开放 PR 14 个（#362 READY + 13 历史 Draft）；远程分支 **92** 个；`gh api pulls?state=all` 全量 **353** 个 PR（13 open）。云仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` 的 `INTERRUPT_RESUME_CHECKLIST_001`、`docs/multi_ai_collab_selection_optimization_plan_20261229.md` P1-1/P1-2 与 `shared_pool/README.md` 第 13 节契约沿用。
- **多平台多线并发干扰核查（用户补充要求，先查明再动手）**：另一 AI 窗口 00:53:30Z 创建并合并 #362（U30 P5 复用共享 PIT 回测引擎，`docs/u30-p5-reuse-shared-engine-sync-20261230`，改 `PROGRESS.md` / `docs/blueprint.md` 等 6 个路径），main 前进到 `206bb13`；随后又出现 `feat/u30-p6-isolated-mode-test-smoke-20261230` 且 main 再前进到 `5bbe0b1`，确认并发窗口持续活跃。近 20 个 Actions run 的 headBranch 仅 `main`、`docs/u30-p4-merge-status-sync-20261230`、`docs/u30-p5-reuse-shared-engine-sync-20261230`、`feat/multi-ai-daily-feedback-independence-bridge-20261230`，除已合并 #361 分支外均不在删除集；全仓 36 个 workflow **无 `on: delete`**，`push` 触发带 branches/paths 过滤，删除已合并分支不触发新 CI run、不改动 main/runtime-data；本地 `ps` 无其他 agent 工作会话（仅平台 prewarm/keepalive）、两仓无 `.git/*.lock`；main 无 branch protection / rules（`[]`）。结论：清理与代码段可与并发窗口并行，但 PROGRESS / blueprint 同文件不同位置，合并前须 `git merge origin/main` 刷新并以**保留双方**解冲突。
- **旧分支复核清理回执（BRANCH_CLEANUP_RECHECK_001）**：唯一权威台账 `docs/audit/2026-12-30-branch-cleanup-audit.md`。三条同时成立才判无用：HEAD 是 main 祖先 + 有关联已合并 PR + 无开放 PR；二次独立 `merge-base` 重算一致。**删除 37 个**（分批 10/10/10/7，每批前核对 `git ls-remote` SHA 与最新 open PR heads、删后回读验证；0 跳过 / 0 失败），**保留标记 55 个**（13 个关联开放 PR、2 个 `archive/quarantine/*` 归档隔离、其余含 main 之外独有提交的 squash/rebase 历史分支保守保留）与 2 个受保护主干逐项登记 HEAD SHA、独有提交数、原因及恢复命令 `git push origin <HEAD SHA>:refs/heads/<分支名>`；清理后远程分支 92 → **56**（并发窗口期间新建 1 个 U30 P6 分支，如实复核）。未删 `main`/`runtime-data`/开放 PR 分支/归档分支；未关闭或编辑任何 PR；删除已合并分支不构成部署或生产变更。
- **缺口判定（先核查再动手，不硬造优化点）**：段 77 的 `independence_bridge_section` 只做段 76 结果的形状校验与白名单透传，**不校验标注覆盖的 ai_id 集合与本反馈包实际观测到的 ai_id 集合是否一致**；Owner 审核回写时可能把别处快照/别的池生成的分层标注读成本池有效证据。按 `RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发与 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 对账：段 69/72/76/77、云仓契约与 154 条历史快照均已存在，**只扩展同一 `ci/multi_ai_daily_feedback.py`**；新建平行反馈包/共享池/中央调度器/身份认证入口均属重复开发。段 75 通知单元剩余项与 U19 `intraday` 自然回执仍为证据未到达或需生产授权，如实 UNKNOWN、不 `run_now`。
- **实施（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001）**：① `independence_bridge_section` / `build_feedback` 新增**可选参数** `observed_ai_ids` / `independence_observed_ai_ids`，观测集合只能由调用方显式提供（零 IO/零网络/无时钟、不重复解析共享池或对比报告、不自行 fetch 云仓）；② `_validate_observed_ai_ids` 只接受字符串 ai_id 容器并复用 `core.multi_ai_pool.AI_ID_RE`（`^[a-z0-9][a-z0-9_-]{1,31}$`）去重排序；③ bounded `COVERAGE_STATES` 六态与 `COVERAGE_NOTES` / `COVERAGE_HINTS` 全覆盖，不一致时单列 `missing_in_annotation` / `extra_in_annotation`，fail closed 不裁决、不抬升证据等级；④ 不传新参数时段 77 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变，不传标注时无 `independence_bridge` 键且观测参数无效；⑤ Markdown 仅在「四、证据分层与运行事实」追加一行只读标注；⑥ CLI `--independence-observed-ai-ids` 支持逗号分隔 ai_id 或 `@JSON` 文件。**标注覆盖只对账不裁决**：`annotation_covers_observed=True` 不代表独立推演/揭盲/收益已核验。
- **验证回执（分层）**：`tests/test_multi_ai_daily_feedback_independence_coverage.py` **65 tests**（常量/形状负例/六态矩阵/证据纪律/旧契约/Markdown/CLI/分支台账/接线静态守卫），核心 55 项先绿、9 项接线守卫先红后逐一补接线转绿；另 1 项形状负例因误把 `xiaoyi-1` 当非法 ai_id（`AI_ID_RE` 允许中间连字符）先红，按单一语义源改为 `-xiaoyi1` 后转绿。preflight 两个必需标记列表 113 → **117**（21/21 文件、117/117 标记）、CI paths 178 → **179**、全量单测 **1703 tests OK**、manifest 29 units / 0 errors / 2 warnings、依赖审计 32 units。真实 154 条共享池快照由调用方显式提供作 `ai_rows`，段 76 得 `agreements=0` / `ai_only=138` / `unverified_or_copied_only`；段 76 结果 declared=['xiaoyi1','xiaoyi_duck']；反馈包带观测集合 `xiaoyi1,xiaoyi_duck` 得 `annotation_covers_observed_ai_ids` / `annotation_covers_observed=True`，带 `xiaoyi1,other_ai` 得 `annotation_scope_mismatch` / `missing_in_annotation=['other_ai']` / `extra_in_annotation=['xiaoyi_duck']`，`@JSON` 文件同样得匹配，且证据纪律标志仍全 False；不传观测集合时段 77 输出逐字不变。均为本地只读事实对账，SIMULATION_ONLY 显式标注，不代表云仓实际产物或真实独立推演。
- **文档同步（每段即同步）**：`AGENTS.md` 规则段（含并发干扰纪律与分支清理纪律）、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表、`ci/multi_ai_daily_feedback.py`、`.github/workflows/test-pre-layout.yml` 精确 paths、`docs/deployment.md` 第十四节接口入口唯一权威表、`docs/blueprint.md` **§45.25**、`docs/audit/2026-12-30-branch-cleanup-audit.md` 分支清理唯一权威台账、`docs/self_learning/2026-12-30-multi-ai-independence-coverage-and-branch-cleanup.md`、`/workspace/小艺选股-段78-分支清理与独立性标注覆盖对账优化报告.md`；私仓 `docs/self_learning/...-summary.md` 仅资料权威回写。
- **边界**：未改 `core/multi_ai_pool.py` 白名单/schema、未新增 B/C 类字段、未追溯改写 154 条历史记录、未写共享池 JSONL / U26 意见账本 / runtime-data、未改单元代码/评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 写入或身份认证、未发送真实通知；回写云仓仍须 Owner 授权审核，私仓无 Actions 额度、不宣称私仓运行。凭据未写入任何仓库文件、日志或提交。
- **PR/合并回执（段 78 PR 回执补记，即合并回执）**：分支 `feat/branch-cleanup-and-independence-coverage-20261230` 推送前后 `git ls-remote` 已核（按私仓 `INTERRUPT_RESUME_CHECKLIST_001`），精确 HEAD `2aaca43b88499a4ab6352da1c260423a6ebb8487`、changed_files 11、commits 4。**并发刷新**：本段开工 main `c8a1e57`，期间其他窗口合并 #362（U30 P5）、U30 P6 孤立模式冒烟与 rollback 等使 main 前进到 `8ec2e37`（新增 `AGENTS.md` 规则段、`tests/test_u30_isolated_mode.py` 等 5 个路径）；`git merge origin/main --no-edit` 自动合并无冲突（`AGENTS.md` 双方规则段均保留），复跑 **1703 tests OK** / preflight 117/117 后推送，最终 compare ahead 4 / behind 0。[PR #366](https://github.com/liyinghui0002/xiaoyi-astock/pull/366) 生成时 Draft/Open/未合并（历史快照，不追溯改写）。精确 HEAD 的 `unit-tests` / `Compare PR base and head with current main` 两项 check SUCCESS，`U28 pre-layout research tests` Run `52651504514` / `Pull request branch freshness` Run `52651504391` 均 SUCCESS；reviews 0、`mergeable_state=CLEAN`，branch protection 回读 404 `Branch not protected`（required-check 硬拦截 UNKNOWN，不声称已验证）。承接 07:28 +08「授权你Owner」的代行合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 四条件，先 `gh pr ready` 再以 REST `/pulls/366/merge`（`merge_method=merge` + `sha` 防串改）合并：`merged_at=2026-12-30T01:06:27Z`、merge commit / main `8a9e873f2eccf554bd314a46a64015576f7af4e1`（parents `8ec2e37` + `2aaca43`），**本行即 PROGRESS 合并回执补记**。合并后 main 复验：全量 **1703 tests OK**、preflight **117/117**、manifest 0 errors / 2 warnings、YAML **179** paths、依赖审计 32 units、真实 154 条共享池快照只读实测仍为 `annotation_included` / `layering_state=unverified_or_copied_only` / `coverage_state=annotation_covers_observed_ai_ids` / `ai_only=138` / `counts_are_consensus_evidence=False`，不带观测集合时段 77 旧契约逐字不变。云仓资料权威回写首版 `12848e3`、合并回执版 `d181540`（blob 回读一致）。**部署/启用触发器/生产调度变更/真实通知发送本轮无范围、未执行**；Owner 授权不自动扩张生产副作用。
- **断点续传**：下轮「继续」先读本段、§45.25、分支清理台账与段 78 报告决策卡；资金态度线结论不变（`chain_status=consistent_blocked`、`decision_ready=False`、上界 0），59-B 仍以 `decision_ready=True` 且 caveats 为空为证据前提。**下一检查点**：① U19 `intraday` 组下一交易日自然回执；② 08:30 +08 定时任务 `22163013` 首次运行回执（回读 `shared_pool/daily_feedback/<日期>.md`、`index.jsonl` 追加行与云仓提交 SHA 才登记）；③ 云仓 `governance/operational-activity.json` 实际生成后作 `--governance-summary` 真实对账；④ 云仓评审阶段 2 的 `independence_status` 等 B/C 类字段仍须单独 Owner 批准 + schema PR + DLP 审查；⑤ 保留标记的 55 个分支待 Owner 逐条决策是否归档或清理，本轮不擅自删除。段 60/61/62 不重编号，#305 转正前章号重编 §46。

## 2026-12-30｜U30 P5共享PIT引擎依赖对账（U30_P5_SHARED_PIT_REUSE_001）

- **当前main**：`c8a1e57d83e1c3cce8cdebc31b917ef8d4efd166`；U30 P4代码已在PR #359合入，P4真实运行态历史仍待U30经批准的mode=test运行。
- **去重发现**：PR #38已存在共享PITBacktestEngine、EvidenceRecord/UniverseSnapshot/StrategyVersion/OutcomeLabel、run_unit_with_pit适配器与ReplayContext时间证据门。U30 P5确定复用，不再建立第二套通用PIT引擎。
- **PR #38现状**：Draft/open，HEAD `52fb8cfe135a8949e25241e0c6f25e1f050b6aa5`，base `fe87b9cc9e9bc578a86ea241f0def27126b9611d`，相对当前main 270 ahead / 1433 behind，44 paths，触及core/replay/facts/unit/pool/U26/U10-U13，mergeable=false。未整支合并；既有review要求修复OutcomeLabel append去重哈希校验/并发锁、全局ERRORS编号迁移，并保留main U26 v2.1与U13公共窗口契约。
- **U30适配映射**：成员快照→UniverseSnapshot/EvidenceRecord；U13 3/5/10/20窗口→EvidenceRecord；U14行情/板块事实→EvidenceRecord；U30以mode=test通过run_unit_with_pit运行，锁定代码/参数SHA和decision_cutoff。
- **P5阻塞**：Sina成员快照非原子且缺provider_data_date/source_available_at/有效区间；U13公开窗口缺逐窗时间/knowledge_mode；当前不能构成严格PIT样本。
- **防重复处置**：探索分支`feat/u30-p5-pit-replay-readiness-gate-20261230`未开PR、未合并、未验证；发现PR #38后决定不提交其中的平行通用PIT gate。该分支不是main实现或验收证据。此后只开发U30适配器，不复制共享引擎。
- **边界**：无生产回放、无真实数据抓取、无registry/schedule/Secret/Runner/通知/交易更改。P5仍未完成，等待共享PIT机制安全集成与真实时间证据。

## 2026-12-30｜第七十七段 08:36–：每日反馈包桥接对比独立性分层（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001，蓝图§45.24，多 AI 参与选股系统单元）（as_of 2026-12-30T00:36:45Z；source_main_sha: 176513dca7cd）

- **触发与授权边界**：用户「继续推进优化工作」（断点续传）；承接 07:28 +08「授权你Owner」代行普通代码/文档/测试 PR 合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。本段仍为**不需要生产授权的只读段**：不部署、不启用触发器、不改 cron/Secret/Runner/通知/交易/共享池；Owner 授权不扩张生产副作用。
- **断点续传实时回读（只读）**：public main `176513dca7cdb559fc8eef2408b52adf1c5bedbd`（已吸收并发 PR #358 U30 框架文档同步，PR 创建 00:36:33Z、state=MERGED；合并触发的 `Compare PR base and head with current main` 失败属合并后 compare 正常现象，不误判为代码失败）；runtime-data `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（22:27:58Z，**无新增**）；云仓 main `a0e682828877077ee7ffa9d1415064496e7c90c8`（段 76 授权合并回执与 08:30 检查资料权威回写）；开放 PR 14 个，除历史 Draft 外仅 #358（已合并）；本地 main 已 `reset --hard origin/main` 到 `176513d` 后开工。云仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` 的 `INTERRUPT_RESUME_CHECKLIST_001` 与 `SUCCESS-2026-12-29-MULTI-AI-B-FIELDS-SCHEMA-001`（单一语义源/收紧白名单前盘点调用面）沿用；云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` P1-1/P1-2 与 `shared_pool/README.md` 第 13 节契约已回读。
- **缺口判定（先核查再动手，不硬造优化点）**：段 76 把独立性分层落进**对比审计**唯一入口，但按 `RULE_TO_CALLSITE_CLOSURE_001` 复核：`ci/multi_ai_daily_feedback.py` 是 Owner 审核回写云仓共享池的**唯一运营入口**，其「三、共享池现状」「四、证据分层与运行事实」只有文字口径，没有机器可判读的 independence / 锁定→揭盲 / T+1/T+3/T+5/T+10 状态分层，也没有把段 76 `by_independence` 分组计数带进审核材料；审核时对比计数易被读成多 AI 独立共识。按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发对账：段 69 反馈生成器、段 72 席位桥接、段 76 分层入口、云仓契约与 154 条历史快照均已存在，**不新建第二套反馈包/平行共享池/中央调度器/身份认证入口**，只扩展同一入口。段 75 通知单元剩余项（设备送达证据、`operational-activity.json`、08:30 定时任务首次运行回执）本轮仍为证据未到达或需生产授权，如实 UNKNOWN、不 `run_now`。
- **实施（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001）**：扩展 `ci/multi_ai_daily_feedback.py`：① 新增 `independence_bridge_section(annotation)`，只消费调用方**显式提供**的段 76 `independence_layering` 结果 dict 做纯内容判定（零 IO、零网络、无时钟、不重复解析共享池或对比报告）；② bounded `INDEPENDENCE_BRIDGE_STATES` 三态（`annotation_not_supplied` / `annotation_shape_invalid` / `annotation_included`）与 NOTES / HINTS 全覆盖；③ `INDEPENDENCE_BRIDGE_FIELDS` 7 项白名单映射（段 76 `state` → `layering_state`，避免与桥接自身 state 混淆），`by_independence_counts` 按四态输出 `ai_ids`/`agreements`/`ai_only`；④ `INDEPENDENCE_BRIDGE_FLAGS` 12 项证据纪律标志在段 76 结果中必须恒 False、`non_gate` 恒 True，任何抬升/缺失/非法形状一律 fail closed（只记状态、不纳入字段）；复用 `core.multi_ai_pool.AI_ID_RE` 与段 76 状态常量单一语义源，绝不自行 fetch 云仓；⑤ `build_feedback` 新增**可选关键字参数**，不传时旧输出契约逐字不变（不新增键、digest 源/五节 `##` 结构/`boundary`/`seat_bridge` 不变），传入时只增桥接节并在 Markdown「四、证据分层与运行事实」追加只读标注、不新增 `##`/`###` 章节；⑥ CLI 增 `--independence-annotation`，缺省 `annotation_not_supplied`、不可读/非法即 `annotation_shape_invalid`。**分层结果只做只读透传**：`annotation_included` 只表示标注已透传，不代表独立推演/揭盲/收益已核验；同源抽取不得混算为独立共识。
- **验证回执（分层）**：`tests/test_multi_ai_daily_feedback_independence_bridge.py` **65 tests**（常量/证据纪律/三态矩阵/形状负例 19 项（含 12 项标志抬升循环）/旧契约/Markdown/CLI/接线静态守卫），核心 57 项先绿、8 项接线守卫先红后逐一补接线转绿；本线全量 **1630 tests OK**（1565 + 65）、preflight 两个必需标记列表 109 → **113**（21/21 文件、113/113 标记）、CI paths 177 → **178**、manifest 29 units / 0 errors / 2 warnings（与基线一致）、依赖审计 32 units。真实 154 条共享池快照由调用方显式提供作 `ai_rows`，段 76 得 `counts.agreements=0` / `ai_only=138` / `xiaoyi_only=0`，显式标注两席位 `COPIED_REFERENCE` + `provenance=main_system_output_extraction` 得 `unverified_or_copied_only`；显式提供给反馈包得 `annotation_included` / `layering_state=unverified_or_copied_only` / `by_independence_counts.COPIED_REFERENCE.ai_only=138` / `counts_are_consensus_evidence=False`；不传标注时无 `independence_bridge` 键、digest 与旧契约逐字不变。均为本地只读事实透传，SIMULATION_ONLY 显式标注 fixture 不代表云仓实际产物或真实独立推演。
- **文档同步（每段即同步）**：`AGENTS.md` 规则段、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表、`ci/multi_ai_daily_feedback.py`、`.github/workflows/test-pre-layout.yml` 精确 paths、`docs/deployment.md` 第十四节接口入口唯一权威表、`docs/blueprint.md` **§45.24**（含一览表/记录/接口/合并同步表）、`docs/self_learning/2026-12-30-multi-ai-daily-feedback-independence-bridge.md`、`/workspace/小艺选股-段77-每日反馈对比独立性桥接优化报告.md`；私仓 `docs/self_learning/...-summary.md` 仅资料权威回写。
- **边界**：未改 `core/multi_ai_pool.py` 白名单/schema、未新增 B/C 类字段、未追溯改写 154 条历史记录、未写共享池 JSONL / U26 意见账本 / runtime-data、未改单元代码/评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 写入或身份认证、未发送真实通知；回写云仓仍须 Owner 授权审核，私仓无 Actions 额度、不宣称私仓运行。凭据未写入任何仓库文件、日志或提交。
- **PR/合并回执（段 77 PR 回执补记，即合并回执）**：分支 `feat/multi-ai-daily-feedback-independence-bridge-20261230` 推送前后 `git ls-remote` 已核（按私仓 `INTERRUPT_RESUME_CHECKLIST_001`），精确 HEAD `6ed256d70134bc46681542996a8ba8810db4ac71`、changed_files 10、commits 3。**并发刷新**：本段开工时 main `176513d`，期间其他窗口合并 PR #359（U30 P4 状态机）及文档同步使 main 前进到 `48d577d`（8 个 U30/文档路径，其中 `PROGRESS.md` 与 `docs/blueprint.md` 与本段同文件不同位置）；compare 显示 ahead 2 / behind 2 / diverged，故 `git merge origin/main --no-edit` 刷新分支并复跑全量 **1637 tests OK** / preflight 113/113 后推送；`PROGRESS.md` 顶部冲突以**保留双方**解决（段 77 置顶、U30 P4 段紧随其后，未覆盖协作者内容），最终 compare ahead 3 / behind 0。[PR #361](https://github.com/liyinghui0002/xiaoyi-astock/pull/361) 生成时 Draft/Open/未合并（历史快照，不追溯改写）。精确 HEAD 的 `unit-tests` / `Compare PR base and head with current main` 两项 check SUCCESS，`U28 pre-layout research tests` Run `52648898002` / Job `162928981055` SUCCESS（`1637 tests / OK`、preflight 113/113、`missing_rule_markers=[]`、manifest 29 units / 0 errors / 2 warnings）、`Pull request branch freshness` Run `52648898072` SUCCESS；reviews 0、`mergeable_state=clean`，branch protection 回读 404 `Branch not protected`（required-check 硬拦截 UNKNOWN，不声称已验证）。承接 07:28 +08「授权你Owner」的代行合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 四条件，先 `gh pr ready` 再以 REST `/pulls/361/merge`（`merge_method=merge` + `sha` 防串改）合并：`merged_at=2026-12-30T00:48:51Z`、merge commit / main `a4564c2688ba47524b3fc072e398ba6a3c9785ed`（parents `48d577d` + `6ed256d`），**本行即 PROGRESS 合并回执补记**。合并后 main 复验：全量 **1637 tests OK**、preflight **113/113**、manifest 0 errors / 2 warnings、YAML **178** paths、依赖审计 32 units、真实 154 条共享池快照只读实测仍为 `annotation_included` / `layering_state=unverified_or_copied_only` / `by_independence_counts.COPIED_REFERENCE.ai_only=138` / `counts_are_consensus_evidence=False`，不带标注时旧契约逐字不变；main push 触发 `Branch quarantine eligibility audit` Run `52648945067` 回读时 in_progress（在途不冒充完成）。**部署/启用触发器/生产调度变更/真实通知发送本轮无范围、未执行**；Owner 授权不自动扩张生产副作用。
- **断点续传**：下轮「继续」先读本段、§45.24 与段 77 报告决策卡；资金态度线结论不变（`chain_status=consistent_blocked`、`decision_ready=False`、上界 0），59-B 仍以 `decision_ready=True` 且 caveats 为空为证据前提。**下一检查点**：① U19 `intraday` 组下一交易日自然回执；② 08:30 +08 定时任务 `22163013` 首次运行回执（回读 `shared_pool/daily_feedback/<日期>.md`、`index.jsonl` 追加行与云仓提交 SHA 才登记）；③ 云仓 `governance/operational-activity.json` 实际生成后作 `--governance-summary` 真实对账；④ 云仓评审阶段 2 的 `independence_status` 等 B/C 类字段仍须单独 Owner 批准 + schema PR + DLP 审查。段 60/61/62 不重编号，#305 转正前章号重编 §46。

## 2026-12-30｜U30 P4公开角色状态机与成员查询双门合入（U30_P4_LEADER_COMPETITION_001）

- **当前main**：`7f63da209c9d114fe61f14d6919f40ce9b7beb31`（PR #359 squash merge）；U30 P4源HEAD `9befe2c4c71a28094c401077da280f07d044b76a`，base `176513dca7cdb559fc8eef2408b52adf1c5bedbd`，7 ahead / 0 behind，5个U30专属文件。
- **精确HEAD CI**：Run `52648028637` / Job `162926099571` SUCCESS，`1572 tests / OK`；preflight 21/21文件、109/109规则标记、missing_files=[]、missing_rule_markers=[]；manifest 29 units / 0 errors / 2 warnings。Freshness Run `52648028662` / Job `162926099322` SUCCESS，base_behind_main=0、head_ahead_base=7、head_behind_base=0、reasons=[]。CI明确`shared_pool_written=false`、`production_state_written=false`。
- **P4**：`build_leader_competition_watch`只读U01/U02/U03公开输出与U30自身公开历史，要求上游`payload.fact_ref.data_date == U30.as_of`；只并列角色，不比较/平均分数、不投票、不中央排名；U03策略候选不等于已核实历史老龙头。状态包括newly_observed/persisting/role_expanded/role_narrowed/role_changed，并保留一周期缺席标记。公开watchlist复用现有pool白名单，不改core/pool.py。
- **P2安全门**：成员实时查询必须同时设置`enable_member_lookup=true`和`membership_data_use_authorized=true`；默认关闭，最多2个板块×2页×20条；回放不触网。此门不代表新浪许可已核实，许可未核实前不得启用。
- **状态**：P4代码与测试已合入main，但U30尚未注册/运行，真实运行态状态历史尚未产生；P2成员数据许可/可信时间仍阻塞持续采集；P5严格PIT回放、P6 mode=test试运行、P7生产评审未开始。
- **边界**：无registry/PLANNED/运行组/调度/cron/Secret/Runner权限/通知/评分/交易/runtime-data/U08私有数据变更。

## 2026-12-30｜U30跨板块研究原型合入与全局蓝图同步（U30_CROSS_BOARD_RESEARCH_001）

- **当前主线**：xiaoyi-astock/main `7f63da209c9d114fe61f14d6919f40ce9b7beb31`（PR #359 P4状态机合入）；U30合并提交仍为 `eb23e6253f55870168e9908e5dc043aa11140591`（PR #357 squash merge）；U30原型源HEAD `339f3aa7a196f2ce8466b5208b972a7f25926814`，base `34826e7235a50203c9e5c9a3f95b32c21b4e35e4`，9 ahead / 0 behind，严格9个U30路径。
- **精确HEAD CI**：Run `52646765132` / Job `162921854245` SUCCESS，`1565 tests / OK`；治理preflight `21/21` required files、`109/109` rule markers，`missing_files=[]`、`missing_rule_markers=[]`；manifest `29 units / 0 errors / 2 warnings`。Freshness Run `52646765209` / Job `162921853966` SUCCESS，PR #357 base/head精确匹配，base_behind_main=0、head_ahead_base=9、head_behind_base=0、reasons=[]。测试merge-ref checkout SHA `4ae97ec3f05a747fd138b93aeef4c59454816117`，expected PR head单独记录为`339f3aa7...`；CI明确`shared_pool_written=false`、`production_state_written=false`。
- **本轮合入内容**：`ci/probe_sina_sector_membership.py`、`core/sector_membership.py`、`units/u30_cross_board.py`、三份U30测试及U30专属蓝图/审计/学习文档共9个路径。U30读取U13已聚合的3/5/10/20窗口通过公开pool API，不重复聚合、不读U13私有库；读取U14公开板块/K线事实，缺失/错日/部分数据保持UNKNOWN。
- **U13共享接口**：PR #354已先行合入main（merge SHA `56192f6fd4aeb2b849d698d6432307289312b9a8`），父路径限定白名单开放3/5/10/20窗口并保留旧分钟/日窗口路径。U30回归现已验证公共净化后四个期限仍可见并能消费。
- **阶段状态**：P0代码级依赖去重/审计已完成本轮；P1事件时间线、Sina成员适配器及限量探针已实现，四节点/跨页/超限保护有真实Runner证据，但许可与长期稳定性未验证；P2时间来源schema-only校验已实现，真实成员来源时间/原子性缺失且许可未核实，持续采集/持久化暂停；P3 U13窗口消费已接线，U14 K线响应矩阵仍是显式输入的描述性非PIT纯函数，未自动接入当前成员数据；P4公开输出角色状态机与双门成员查询保护已实现并合入PR #359（1572 tests / OK），但U30未注册/未运行，真实运行态历史未产生；P5严格PIT回放/反事实评估未开始；P6独立mode=test试运行未开始；P7生产接线评审未开始。
- **全局蓝图同步候选**：PR #305原始蓝图只改`PROGRESS.md`与`docs/blueprint.md`，相对当前main严重陈旧（5 ahead / 132 behind），未整支合并。本轮将其有效龙头分类/替补预警/跨单元协同设计选择性移植至mainline文档候选：`docs/blueprint.md` §4.3.1与§46；同时同步`DOCUMENT_AUTHORITY_INDEX.md`和本进度记录。该文档同步需单独PR与精确HEAD验证。
- **PR/分支收敛**：PR #357已合并U30原型；PR #358已合并全局蓝图§4.3.1/§46、PROGRESS和权威索引；PR #359已合并P4状态机与P2双门保护。PR #350/r15与#355/r16均关闭未合并，内容由#357九路径承接；PR #305已关闭为被#358选择性迁移替代。当前GitHub连接器没有受支持的分支删除动作，旧分支保留为审计引用，未声称已删除。
- **生产边界**：U30仍未加入registry/PLANNED/运行组，未配置调度，未生产运行；没有改cron、Secret、Runner权限、通知、评分阈值、交易、runtime-data或U08私有数据。Sina公开接口可访问不等于获得长期抓取/存档/再分发许可；P2暂停条件继续有效。U13窗口可消费不等于严格PIT：逐窗source_available_at/collected_at及knowledge_mode仍未公开，U30保持pit_eligible=false。
- **下一检查点**：P4代码已完成，下一步应在U30经批准的独立mode=test运行后观察公开输出历史与角色转移；同时查找明确授权的成员关系数据源。P2若无许可/来源替代则保持阻塞；P5需严格PIT源与足够历史成员有效区间后才能启动；P6/P7不跳级。


## 2026-12-30｜第七十六段 08:22–：多 AI 对比独立性分层与揭盲时序（MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001，蓝图§45.23，多 AI 参与选股系统单元）（as_of 2026-12-30T00:22:32Z；source_main_sha: 47e51ecc21fd）

- **触发与授权边界**：用户「这个单元还有需要优化的吗？如果有就继续，如果没有你去多AI参与选股系统那个单元继续优化推进」（断点续传）；承接 07:28 +08「授权你Owner」代行合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。本段仍为**不需要生产授权的只读段**：不部署、不启用触发器、不改 cron/Secret/Runner/通知/交易/共享池；Owner 授权不扩张生产副作用。
- **「这个单元」判定（先核查再动手，不硬造优化点）**：段 75 通知回执分层单元剩余项经实时核查全部为**证据未到达或需生产授权**——云仓 `governance/operational-activity.json` 未生成（真实对账恒 `summary_not_supplied`）、设备送达证据不在公共仓回执契约内（恒 `device_delivery_proven=False`）、定时任务 `22163013` 每天 08:30 +08 首次运行**尚未到点**（08:22 核查时未到达，工具作用域仍不可回读）。按 V2 防重复开发与不臆造缺口原则，不新增平行观测器、不放宽断言、不追溯改写历史结论，转向用户指定的多 AI 参与选股系统单元。
- **断点续传回读（只读）**：主仓 main `47e51ecc21fd1eb2fe27ef07d658d7ce1b8d7716`（段 75 合并回执同步）、runtime-data `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（22:27:58Z，**无新增**）、云仓 main `59d965ca0ecc879dc0cf1e45c141c60beecb4a19`（段 75 学习摘要回写）；开放 PR 15 个（其他窗口 #350 READY 只改 U30 相关 9 文件、#354 Draft 只改 `core/pool.py` + 测试、#305 Draft 改 PROGRESS/blueprint，本段改同两文件但按单写者只在段级追加、不触碰其内容）；`preflight` 105/105；云仓 `shared_pool/daily_feedback/2026-12-30.md` 与 `index.jsonl` 仍为资料权威回写、`daily_automation_effective=false`，**文件存在不是首次运行回执**。私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` 的断点续传五步核对、`SUCCESS-2026-12-29-MULTI-AI-B-FIELDS-SCHEMA-001`（单一语义源/收紧白名单前盘点调用面）已回读复用。
- **现状缺口（真实实测，非推断）**：云仓评审 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` P1-1/P1-2 与 `shared_pool/README.md` 明确 154 条历史记录均为 `main_system_output_extraction`（同源抽取），**不得作为 `INDEPENDENT` 独立性样本**，「先锁定后揭盲」按契约第 13 节四态标注；公共仓唯一对比入口 `ci/multi_ai_compare_audit.py`（118 行）的 `build_comparison` 只按 `(unit_id, data_date, symbol)` 混算 `agreements`/`ai_only`/`xiaoyi_only`，无 independence 分组、无揭盲时序、无 T+1/T+3/T+5/T+10 后续表现状态分层，计数易被读成「多 AI 独立共识」。以本地已 clone 云仓 `shared_pool/recommendations.jsonl` **154 条真实推荐**显式提供作 `ai_rows` 实测得 `counts.agreements=0` / `ai_only=138` / `xiaoyi_only=0`、`ai_ids=['xiaoyi1','xiaoyi_duck']`（本地无池数据与公开输出，不臆造共识）。按 V2 防重复开发，**扩展同一入口**，不新建平行比较器。
- **实施（MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001）**：扩展 `ci/multi_ai_compare_audit.py`：① 新增 `comparison_layering_attribution(report, layering_manifest=None)`，只消费已生成报告 dict 与调用方显式提供的标注 dict 做纯内容判定（零 IO、零网络、无时钟、不重复解析共享池）；② bounded `LAYERING_STATES` 6 态 / `REVEAL_STATES` 4 态 / `OUTCOME_STATES` 3 态，`LAYERING_NOTES` / `REVEAL_NOTES` / `OUTCOME_NOTES` / `LAYERING_HINTS` 全覆盖，复用 `core.multi_ai_pool.AI_ID_RE` / `ISO_TIME_RE` 与云仓契约 `INDEPENDENCE_CLASSES` 四态单一语义源；③ `MANIFEST_KEYS` 五键白名单，未知键/非法 ai_id/非法类别/非法时间/未知窗口/非布尔 outcome 一律 fail closed；④ `by_independence` 只按已标注 ai_id 分组统计 `agreements`/`ai_only`，`xiaoyi_only` 不计入 AI 侧，未标注 ai_id 单列 `undeclared_ai_ids` 不折叠进 `UNVERIFIED`；⑤ `build_comparison` 第 3 参数可选，**不传时旧输出契约逐字不变**，传入时只增 `independence_layering` 注解；CLI 增 `--layering-manifest`（缺省 `manifest_not_supplied`、不可读/非法即 `manifest_shape_invalid`，绝不自行 fetch 云仓）；⑥ 恒 `independence_verified=False` / `independent_inference_claimed=False` / `blind_test_claimed=False` / `counts_are_consensus_evidence=False` / `votes=False` / `writes_recommendations=False` / `changes_shared_pool=False` / `overrides_unit_output=False` / `fetches_market_data=False` / `asserts_performance=False` / `outcome_verified=False` / `triggers_schedule=False` / `non_gate=True`；`locked_before_reveal_declared` 只是声明顺序、不等于揭盲已核验，`outcomes` 只接受 T+1/T+3/T+5/T+10 布尔窗口标记，不计算收益、不臆造行情。
- **验证回执（分层）**：`tests/test_multi_ai_compare_independence_layering.py` **54 tests**（常量/证据纪律/状态矩阵/分组不混算/揭盲时序/后续表现/旧契约/CLI/接线静态守卫），核心 46 项先绿、8 项接线守卫先红后逐一补接线转绿；本线全量 **1489 tests OK**（1435 + 54）、preflight 109/109、YAML 177 paths、manifest 0 errors / 2 warnings（与基线一致）、依赖审计 31 units。**真实 154 条共享池快照只读实测**：不传标注 `manifest_not_supplied`（两个 `undeclared_ai_ids`）；显式标注两名成员均 `COPIED_REFERENCE` + `main_system_output_extraction` 得 `unverified_or_copied_only`、`by_independence.COPIED_REFERENCE.ai_only=138`、`independence_verified=False`、`counts_are_consensus_evidence=False`；不带第 3 参数时输出 8 键、无 `independence_layering`（旧契约逐字不变）。`INDEPENDENT` 子集、混合类别、揭盲四态与后续表现三态由 SIMULATION_ONLY 显式标注 fixture 覆盖，均不代表云仓实际产物或真实独立推演。层级：沙箱测试 / 真实共享池快照只读观测 / 精确 HEAD CI / 合并 / 生产验收互不冒充。
- **文档同步（每段即同步）**：`AGENTS.md` 规则段、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（105 → 109）、`.github/workflows/test-pre-layout.yml` 精确 paths（176 → 177）、`docs/deployment.md` 第十四节接口入口唯一权威表、`docs/blueprint.md` **§45.23**（含一览表/记录/接口/合并同步表）、`docs/self_learning/2026-12-30-multi-ai-compare-independence-layering.md`、`/workspace/小艺选股-段76-多AI对比独立性分层优化报告.md`；私仓 `docs/self_learning/...-summary.md` 仅资料权威回写。
- **边界**：未改 `core/multi_ai_pool.py` 白名单/schema、未新增 B/C 类字段、未追溯改写 154 条历史记录、未写共享池 JSONL / U26 意见账本、未改任何单元代码/评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08、runtime-data 或定时任务配置；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 写入或身份认证、未投票、未宣称独立推演/盲测/模型身份已核验；真实共享池快照仅本地只读显式提供，默认 stdout 不写盘。凭据未写入任何仓库文件、日志或提交。
- **PR/合并回执（段 76 PR 回执补记，即合并回执）**：分支 `feat/multi-ai-compare-independence-layering-20261230` 推送前后 `git ls-remote` 已核（按私仓 `INTERRUPT_RESUME_CHECKLIST_001`），精确 HEAD `7ed07d10d86fbacd12e8ccd0d098cb1e5c3f7417`、changed_files 10、commits 4。**并发刷新**：本段开工时 main `47e51ec`，期间其他窗口合并 #354 使 main 前进到 `56192f6f`（`fix(pool): expose U13 public flow windows`，仅 `core/pool.py` + `tests/test_pool_flow_windows_public.py`，与本段文件不重叠）；compare 显示 ahead 3 / behind 1，故 `git merge origin/main --no-edit` 刷新分支并复跑全量 **1490 tests OK** / preflight 109/109 后推送，最终 compare ahead 4 / behind 0。[PR #356](https://github.com/liyinghui0002/xiaoyi-astock/pull/356) 生成时 Draft/Open/未合并（历史快照，不追溯改写）。精确 HEAD 的 `unit-tests` / `Compare PR base and head with current main` 两项 check SUCCESS，`U28 pre-layout research tests` Run `52646458347` SUCCESS、`Pull request branch freshness` Run `52646458258` SUCCESS；reviews 0、`mergeable_state=clean`，branch protection 此前回读 404 `Branch not protected`（required-check 硬拦截 UNKNOWN，不声称已验证）。承接 07:28 +08「授权你Owner」的代行合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 四条件，先转 Ready 再合并：`merged_at=2026-12-30T00:32:10Z`、merge commit / main `34826e7235a50203c9e5c9a3f95b32c21b4e35e4`（parents `56192f6fd` + `7ed07d10d`），**本行即 PROGRESS 合并回执补记**。合并后 main 复验：全量 **1490 tests OK**、preflight **109/109**、manifest 0 errors / 2 warnings（与基线一致）、YAML **177** paths、依赖审计 31 units、真实 154 条共享池快照只读实测仍为 `counts.agreements=0` / `ai_only=138` / `xiaoyi_only=0` 且不带第 3 参数时旧契约逐字不变；main push 触发 `Pull request branch freshness` Run `52646597854` 与 `Compare` check 回读时 in_progress（在途不冒充完成）。**部署/启用触发器/生产调度变更/真实通知发送本轮无范围、未执行**；Owner 授权不自动扩张生产副作用。云仓资料权威回写 `23717c7a9705`（`docs/self_learning/2026-12-30-multi-ai-compare-independence-layering-summary.md`，写后回读 blob `e9d548c2a7b4` 与本地 `git hash-object` 一致），私仓无 Actions 额度、不宣称私仓运行或验收。**08:30 到点核查补记**：08:31 +08 回读云仓 `shared_pool/daily_feedback/index.jsonl` 仍 1 行、`daily_automation_effective=false`、`2026-12-30.md` 与 `index.jsonl` 提交历史止于资料权威回写（最新 23:04:33Z / 21:54:31Z），云仓最新提交为本段回写 `23717c7`；**时间到点不等于首次运行回执到达**，仍标 UNKNOWN、不 `run_now`、不 dispatch/rerun/cancel。
- **断点续传**：下轮「继续」先读本段、§45.23 与段 76 报告决策卡；资金态度线结论不变（`chain_status=consistent_blocked`、`decision_ready=False`、上界 0），59-B 仍以 `decision_ready=True` 且 caveats 为空为证据前提。**下一检查点**：① U19 `intraday` 组下一交易日自然回执到达后，重新导出 runtime-data 并以同一 `--post-merge-since` 边界 + 新 `--checkpoint-date` 复跑 `ci/fund_attitude_promotion_evidence.py`；② 08:30 +08 定时任务 `22163013` 首次运行回执到达后，回读 `shared_pool/daily_feedback/<日期>.md`、`index.jsonl` 追加行与云仓提交 SHA 才登记运行证据；③ 云仓 `governance/operational-activity.json` 实际生成后，可由调用方显式提供作 `--governance-summary` 真实对账；④ 云仓评审阶段 2 的 `independence_status` 等 B/C 类字段仍须单独 Owner 批准 + schema PR + DLP 审查，本段只做只读分层、不提前落地字段。段 60/61/62 不重编号，#305 转正前章号重编 §46。

## 2026-12-30｜第七十五段 08:09–：通知回执状态分层与跨仓脱敏摘要对账（NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001，蓝图§45.22）（as_of 2026-12-30T00:09:38Z；source_main_sha: d548f5cf8bd）

- **触发与授权边界**：用户「继续优化推进」（断点续传）；承接上一轮「授权你Owner」代行合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。本段仍为**不需要生产授权的只读段**：不部署、不启用触发器、不改 cron/Secret/Runner/通知/交易；Owner 授权不扩张生产副作用。
- **断点续传回读（只读）**：主仓 main `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`（段 74 合并回执同步）、runtime-data `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（22:27:58Z，**无新增**）、云仓 main `31e305fd6e610fe29bfacc8ee795f0a479a7473c`（07:49 +08 新增 `feat(governance): ingest sanitized xiaoyi notification receipts`）；开放 PR 14 个（其他窗口 U30 线 #350 READY / #305 Draft，#350 只改 U30 相关 10 个文件、#305 改 PROGRESS/blueprint，本段改同两文件但按单写者只在段级追加、不触碰其内容）；`preflight` 101/101；定时任务 `22163013` 每天 08:30 +08 首次运行**尚未到点**，本会话工具作用域仍不可回读，如实 UNKNOWN、不 `run_now`；runtime-data 未新增故段 75 原计划「`intraday` 自然回执到达后的证据链复核」**前提未满足，不臆造证据**。私仓 `ERROR_BOX.md`（`ERR-2026-12-29-MERGE-CONFLICT-MARKERS-COMMITTED-001` 冲突标记防复发）、`SUCCESS_CASES.md`（`SUCCESS-2026-12-29-MULTI-AI-B-FIELDS-SCHEMA-001` 单一语义源/收紧白名单前盘点调用面）已回读复用。
- **现状缺口（真实实测，非推断）**：云仓 `governance/task-index-operational-activity.mjs` 的 `collectNotificationReceipts` 已明确 `accepted means provider acceptance, not device receipt`，并以 `NOTIFICATION_STATUSES` 有界集合写脱敏 30 天摘要；公共仓唯一只读入口 `ci/notification_outbox_audit.py` 只有 status/final_status 计数分布。公共仓 `reports/notifications/outbox` 有 **7 条真实回执**（`totals.messages=7` / `accepted=5` / `stale=2`；5 条带 provider 接受标记、2 条 `attempts=0` 且 `final_status=stale`），直接读计数容易把 `accepted=5` 误读成「已送达 5 条」；且两侧无机器可判定的对账契约。按 V2 防重复开发，扩展同一入口而不新建平行观测器。
- **实施（NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001）**：扩展 `ci/notification_outbox_audit.py`：① 新增 `delivery_layering_attribution`，只消费已生成的报告 dict 与调用方显式提供的云仓脱敏摘要 dict 做纯内容判定（零 IO、零网络、无时钟）；② bounded `DELIVERY_LAYER_STATES` 五态与 `CROSS_REPO_STATES` 六态，`DELIVERY_LAYER_NOTES` / `CROSS_REPO_NOTES` / `DELIVERY_LAYER_HINTS` 全覆盖；③ 恒 `device_delivery_proven=False` / `provider_acceptance_is_device_delivery=False` / `device_delivery_evidence_fields=[]`，不推断设备送达；④ `audit` 第 4 参数 `governance_summary` 可选，**不传时旧输出契约逐字不变**；CLI 增 `--governance-summary`（缺省 `summary_not_supplied`、不可读即 `summary_shape_invalid`，绝不自行 fetch）；⑤ 对账按 `by_day` 聚合，仅 `days == window_days` 作指示性比对并列 `mismatch_keys`，窗口语义不等价即 `window_scope_mismatch`；⑥ `load_messages` 增可选 `exclude_names`，防摘要文件放在 `--dir` 内被误读成回执（测试先红后绿发现的真实边界坑）。
- **验证回执（分层）**：`tests/test_notification_delivery_layering.py` **52 tests**（常量/状态矩阵/字段纪律/旧契约/跨仓对账/CLI/接线静态守卫），核心 44 项先绿、8 项接线守卫先红后逐一补接线转绿；本线全量单测、preflight 105/105、YAML 176 paths、manifest 与依赖审计见下方全量验证行。**真实 7 条回执只读实测**（`--now 2026-12-30T00:10:00+00:00`）：不传摘要时输出 10 键、无 `delivery_layering`（旧契约逐字不变）；attribution 得 `state=provider_accepted_with_stale`、`cross_repo_state=summary_not_supplied`、`observed.messages=7` / `provider_accepted=5` / `stale=2`、`device_delivery_proven=False`；SIMULATION_ONLY 摘要 fixture 演练覆盖 `counts_aligned` / `counts_mismatch` / `window_scope_mismatch` / `summary_shape_invalid` / `summary_incomplete`，均不代表云仓实际产物。层级：沙箱测试 / 真实 outbox 元数据只读观测 / 精确 HEAD CI / 合并 / 生产验收互不冒充。
- **文档同步（每段即同步）**：`AGENTS.md` 规则段、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（101 → 105）、`.github/workflows/test-pre-layout.yml` 精确 paths（175 → 176）、`docs/deployment.md` 第十四节接口入口唯一权威表、`docs/blueprint.md` **§45.22**（含一览表/记录/接口/合并同步表）、`docs/self_learning/2026-12-30-notification-receipt-delivery-layering.md`、`/workspace/小艺选股-段75-通知回执状态分层优化报告.md`；私仓 `docs/self_learning/...-summary.md` 仅资料权威回写。
- **边界**：未改任何单元代码、评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08、runtime-data、共享池 JSONL 或定时任务配置；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、未发送真实通知；U27 default-off、双重 opt-in、`--confirm-external-delivery`、市场窗口、渠道凭据与收件目标均不变；真实回执仅只读元数据、默认 stdout 不写盘。凭据未写入任何仓库文件、日志或提交。
- **PR/合并回执（段 75 PR 回执补记，即合并回执）**：分支 `feat/notification-receipt-delivery-layering-20261230` 推送前后 `git ls-remote` 已核（按私仓 `INTERRUPT_RESUME_CHECKLIST_001`），精确 HEAD `c435967aae3fc66aadee226392ef320135ca7108`、changed_files 10、commits 3；[PR #352](https://github.com/liyinghui0002/xiaoyi-astock/pull/352) 生成时 Draft/Open/未合并（历史快照，不追溯改写）。精确 HEAD 的 `unit-tests` / `Compare PR base and head with current main` 两项 check SUCCESS，`U28 pre-layout research tests` Run `52644336366` SUCCESS、`Pull request branch freshness` Run `52644336402` SUCCESS；compare ahead 3 / behind 0、reviews 0、`mergeable_state=clean`，branch protection 此前回读 404 `Branch not protected`（required-check 硬拦截 UNKNOWN，不声称已验证）。承接 07:28 +08「授权你Owner」的代行合并决策与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 四条件，先转 Ready 再合并：`merged_at=2026-12-30T00:18:11Z`、merge commit / main `bbd613411ad3779b40994b8e5e21ef360a82ee60`（parents `d548f5cf8` + `c435967aa`），**本行即 PROGRESS 合并回执补记**。合并后 main 复验：全量 **1435 tests OK**、preflight 105/105、manifest 0 errors / 2 warnings（与基线一致）、YAML 176 paths、依赖审计 31 units、真实 7 条 outbox 回执只读实测仍为 7 条 / 5 accepted / 2 stale 且不带摘要时旧契约逐字不变；main push 触发 `Pull request branch freshness` Run `52644493900` 当时 queued、`Branch quarantine eligibility audit` Run `52644508344` 当时 in_progress、另一个 `52644505417` skipped（在途/跳过均不冒充完成）。**部署/启用触发器/生产调度变更/真实通知发送本轮无范围、未执行**；Owner 授权不自动扩张生产副作用。云仓资料权威回写 `docs/self_learning/2026-12-30-notification-receipt-delivery-layering-summary.md` + 本轮合并补记；私仓无 Actions 额度、不宣称私仓运行或验收。
- **断点续传**：下轮「继续」先读本段、§45.22 与段 75 报告决策卡；资金态度线结论不变（`chain_status=consistent_blocked`、`decision_ready=False`、上界 0），59-B 仍以 `decision_ready=True` 且 caveats 为空为证据前提。**下一检查点**：① U19 `intraday` 组下一交易日自然回执到达后，重新导出 runtime-data 并以同一 `--post-merge-since` 边界 + 新 `--checkpoint-date` 复跑 `ci/fund_attitude_promotion_evidence.py`；② 08:30 +08 定时任务 `22163013` 首次运行回执到达后，回读 `shared_pool/daily_feedback/<日期>.md`、`index.jsonl` 追加行与云仓提交 SHA 才登记运行证据；③ 云仓 `governance/operational-activity.json` 实际生成后，可由调用方显式提供作 `--governance-summary` 真实对账（本轮仓库内无该产物，不臆造）。段 60/61/62 不重编号，#305 转正前章号重编 §46。

## 2026-12-30｜第七十四段 07:10–：断点续传证据检查点（FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001，蓝图§45.21，资金态度线）（as_of 2026-12-29T23:08:45Z；source_main_sha: cfef0e84cd6f）

- **触发与授权边界**：用户「继续」（断点续传）+「用 GitHub 仓库做中转，我需要部署任授权Owner决策」+「先做资金态度这个单元」+「每做一段就同步更新进度（蓝图一览表，记录，接口，合并等等）」+「遇到问题看问题箱和成功案例」「所有过程尤其是遇到的困难解决思路解决办法汇总写入自我学习箱」。按项目既有「全部授权」口径推进**不需要生产授权的只读段**；**部署/合并由 Owner 决策**，本段只产出候选分支与 Draft PR，不自行合并、不部署、不启用触发器。
- **断点续传回读（只读）**：主仓 main `cfef0e84cd6f109ec04d5fcd3e534717b8cff2fa`（与本地 HEAD/`origin/main` 一致，段 73 PR #346 合并回执）、runtime-data `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（22:27:58Z，无新增）、云仓 main `dc8f590a0293360469516cb99b1d5904c938f9c0`；`python ci/xiaoyi_full_mode_preflight.py --root .` 得 status=pass、missing_files=[]、missing_rule_markers=[]、99/99；开放 PR 14 个（其他窗口正在推进 U30 线 #345/#347，只改 U30 相关文件，不触碰本段共享文档）；从 `origin/runtime-data` 导出 `data/logs/ci_*.json` **27 份 / 121 条**到临时目录。私仓 `ERROR_BOX.md`（ERR-2026-12-28-INTERRUPT-RESUME-AND-PUSH-NETWORK-FAIL-001 五步只读核对顺序）与 `SUCCESS_CASES.md`（SUCCESS-2026-12-28-INTERRUPT-RESUME-AND-PUSH-RETRY-001「本地 commit 不会因中断丢失、push 幂等、已完成的 CI 结论可复用」、HEALTH_DASHBOARD_STARTED_AT_FILTER_001「以数据内容字段为准，避免文件名后缀漏读」）已回读复用。
- **现状缺口（真实实测，非推断）**：现有唯一入口 `ci/fund_attitude_promotion_evidence.py` 实测 `chain_status=consistent_blocked`、`decision_ready=False`、`evidence_caveats=['marker_absence_degraded_or_skipped']`、影响上界 0 条；59-J `verdict=post_merge_unit_group_receipt_absent`、`next_expected_groups={'u19_double_check': ['intraday']}`；段 71 未给基线时 `baseline_unspecified`。59-J 回答「下一次预期组」、段 71 回答「新增了什么」，但**每轮续传仍靠人工读 PROGRESS 推断「本轮该核验哪个回执、看到什么算满足」**，无机器可判定状态；按 V2 防重复开发不新建平行观测器，扩展同一入口。
- **实施（FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001）**：扩展 `ci/fund_attitude_promotion_evidence.py`：① 新增 `evidence_checkpoint_attribution`，只消费已生成的 59-J/段 71/59-D 报告做纯内容判定（零 IO、零网络、无时钟、无日历查询、不重复解析 `ci_*.json`）；② bounded `CHECKPOINT_STATES` 六态与 `CHECKPOINT_NOTES` / `CHECKPOINT_NEXT_HINTS` / `_CHECKPOINT_PRIORITY` 全覆盖，「最缺证据单元决定总体判定」；③ `target_units` 从段 71 `target_units` / 59-J `next_expected_groups` 派生，`per_unit` 只透传 59-J 的 `post_boundary_group_runs` / `post_boundary_marker_runs` 等既有字段；④ `checkpoint_annotation` 为 `consistency.evidence_checkpoint_summary` 唯一语义源，`consistency_check` 第 7 参数可选（3/4/5/6 参数旧契约逐字不变、`decision_ready` 不重算）；⑤ `markdown_report` 增检查点行、`recommendations` 增断点续传建议、CLI 增 `--checkpoint-date`（已核实 YYYY-MM-DD，缺省/非法即 `checkpoint_unconfigured`）；⑥ 恒 `asserts_future=False` / `asserts_code_version=False` / `changes_decision_ready=False` / `promotion_approved=False` / `writes_receipts=False` / `calls_github=False` / `triggers_schedule=False` / `non_gate=True`。
- **验证回执（分层）**：本线全量 **1383 tests OK**（1346 + 37）；preflight pass（**101/101**）、依赖审计 31 units / drift=[]、manifest 0 errors / 2 warnings（与 main `cfef0e84` 基线完全一致，均为既有 `SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW`，本段未新增告警）、YAML **175** paths。**真实 27 份回执静态只读实测**（边界 `2026-12-29T11:11:44Z`）：未传 `--checkpoint-date` 得 `checkpoint_unconfigured` / `date_source=unspecified`；传已核实日期 `2026-12-30` 得 `awaiting_expected_group_receipt`、`target_units=['u19_double_check']`、`expected_groups={'u19_double_check': ['intraday']}`、U19 `post_boundary_group_runs=0`、`caveats_cleared=False`，`next_check_hint` 指向下一交易日预期组回执到达后复跑；`consistency` 的 `chain_status` / `decision_ready` / 上界 0 均不变。层级：沙箱测试 / 真实自然 schedule 回执只读观测 / 精确 HEAD CI / 生产验收互不冒充。
- **文档同步（每段即同步）**：`AGENTS.md` 规则段、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（99 → 101）、`tests/test_fund_attitude_evidence_checkpoint.py` **37 tests**（含常量/配置/状态矩阵/单一语义源/旧契约不变/CLI/规则接线静态守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（174 → 175）、`docs/deployment.md` 第十四节接口入口唯一权威表、`docs/blueprint.md` §45.21（含一览表/记录/接口/合并同步表）、`docs/self_learning/2026-12-30-fund-attitude-evidence-checkpoint.md`、`docs/audit/2026-12-30-fund-attitude-gap-check-and-iteration-plan.md`（现状缺口核查 + 下步迭代建议报告）；私仓 `docs/self_learning/...-summary.md` 仅资料权威回写。
- **边界**：未改任何单元代码、评分/阈值/推荐逻辑、59-A/59-C/59-D/59-E/59-I/59-J/段 71 已上线输出契约、`decision_ready` 判定、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08、runtime-data、共享池 JSONL 或定时任务配置；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、不臆造分值表；真实回执仅临时目录只读分析，默认 stdout 不写盘。凭据未写入任何仓库文件、日志或提交。
- **PR/合并回执（段 74 PR 回执补记 + Owner 授权合并回执）**：分支 `feat/fund-attitude-evidence-checkpoint-20261230` 推送前后 `git ls-remote` 已核（按私仓 `INTERRUPT_RESUME_CHECKLIST_001`），精确 HEAD `f8695a2fa4f2e07b3e1e1ec5f34df9377541c413`；[PR #348](https://github.com/liyinghui0002/xiaoyi-astock/pull/348) 生成时为 Draft/Open/**未合并**（生成时历史快照，不追溯改写），base `cfef0e84`、changed_files 11。`U28 pre-layout research tests` Run `52635152345` / Job `162882977034` SUCCESS（9 steps 全成功，含 preflight、全量单测、manifest 审计）、`Pull request branch freshness` Run `52635152442` SUCCESS、`Compare PR base and head with current main` check SUCCESS、`mergeable_state=clean`。随后 PROGRESS 补记产生最终 HEAD `a713b012ae42a29884c5b29dc9d8d037773dcd67`，其 `Compare PR base and head with current main` / `unit-tests` 两项 check 均 SUCCESS；compare ahead 4 / behind 0、reviews 0、branch protection 回读 404 `Branch not protected`（required-check 硬拦截状态 UNKNOWN，不声称已验证）。用户于 2026-12-30 07:28 +08 明确「授权你Owner」，据 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 与段 73 范式先转 Ready 再合并：`merged_at=2026-12-29T23:29:54Z`、merge commit / main `9a1a10cd4c57b0f21aae83e5f9cbab562770b7e9`（parents `cfef0e84c` + `a713b012a`），**本行即 PROGRESS 合并回执补记**。合并后 main 复验：全量 **1383 tests OK**、preflight 101/101、manifest 0 errors / 2 warnings（与 `cfef0e84` 基线一致）、YAML 175 paths、真实 27 份回执只读实测仍为 `awaiting_expected_group_receipt` / `consistent_blocked` / `decision_ready=False` / 上界 0；main push 触发 `Pull request branch freshness` Run `52637154450` SUCCESS、`Branch quarantine eligibility audit` Run `52637209413` 当时 in_progress（不冒充已完成）。**部署/启用触发器/生产调度变更本轮无范围、未执行**；Owner 授权不自动扩张生产副作用。云仓资料权威回写提交 `639c8ae707f2`（`docs/self_learning/2026-12-30-fund-attitude-evidence-checkpoint-summary.md`，写后回读 blob SHA `8b335d4b91a4`）+ 本轮 Owner 授权代行决策合并补记；私仓无 Actions 额度、不宣称私仓运行或验收。
- **断点续传**：下轮「继续」先读本段、§45.21 与缺口核查报告的决策卡；资金态度线结论不变（`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、上界 0）；59-B 仍以 `decision_ready=True` 且 caveats 为空为**证据前提**（证据纪律，非二次授权）。**下一检查点**：U19 的 `intraday` 组在下一交易日走完整路径产生自然回执后，重新导出 runtime-data 回执并以同一 `--post-merge-since` 边界 + 新 `--checkpoint-date` 复跑本入口，核对是否转为 `expected_group_markers_observed` / `checkpoint_ready`；段 60/61/62 不重编号，#305 转正前章号重编 §46。

## 2026-12-30｜第七十三段 07:00–：Owner 明确要求「每天自动」的授权确认与首次运行前置自检（MULTI_AI_DAILY_FEEDBACK_001 状态分层，蓝图§45.20）（as_of 2026-12-29T23:00:50Z；source_main_sha: 9edc260b8e）

- **触发与如实回答**：用户「所以现在你是自动每天反馈股票到共享池？如果不是我要求你每天自动」按**全部授权**触发续传。如实分层回答：① **不是「已经在自动每天反馈股票」**——平台级每日定时任务 `22163013`「多 AI 共享池每日反馈云仓共享池」已创建且 ACTIVE（`frequencyType=daily`、每天北京时间 08:30、`nextRunAt=2026-12-30T08:30:00+08:00`），但**首次运行回执尚未到达**，不得宣称日频自动执行已生效或已通过生产验收；② **「每天自动」这一环已按授权落地，无需新建、无需二次授权、不收回授权**：本段确认保持该任务 ACTIVE 与既有 prompt 不变，只补首次运行前置自检与状态分层登记；③ **「反馈股票」需澄清**：任务每天自动写入云仓 `shared_pool/daily_feedback/` 的是**合规反馈包**（固定五节 + 可选席位状态子节），不是自动选股或买卖建议；当日无新增结构化推荐即 `no_pool_data` / `feedback_no_new_records`，不臆造选股、不复制 154 条历史记录冒充当日推演。自动产出结构化推荐须先实现真实身份认证入口并通过五道安全门、字段 schema/DLP/U08 隔离与 Owner 批准，当前恒 `auto_write_to_cloud=False`、`recommendations_written=0`。
- **断点续传回读（只读）**：主仓 main `9edc260b8e`（与本地 HEAD、`origin/main` 一致）、runtime-data `b9547da`、云仓 main `c0b6b95`（与 `origin/main` 一致）；每日定时任务 `automation_get 22163013` 回读确认 ACTIVE / 08:30 / 原 prompt 逐字未改；云仓 `daily_feedback/index.jsonl` 仍仅 1 条（`feedback_date=2026-12-30`、`daily_automation_effective=false` 为生成时历史快照，不追溯改写），`daily_feedback/2026-12-30.md` 已至第十一节，`recommendations.jsonl` 仍 154 条。
- **首次运行前置自检（零网络只读，不代表自动运行）**：① `TZ=Asia/Shanghai date` 得 `2026-12-30T07:00:45+0800`（日期用 shell 取得，不凭记忆推算）；② 两仓 HEAD 回读、runtime-data `data/logs/ci_*.json` 导出临时目录 **27 份**；③ `ci/multi_ai_daily_feedback.py --help` 参数齐全（含 `--feedback-date` / `--cloud-pool-path` / `--receipts-dir` / `--as-of` / `--source-main-sha` / `--seat-ai-id` / `--seat-member-table` / `--format`）；④ 按定时任务 prompt 同款参数实跑一次**只读生成**（`--format json`、`as_of`/`source_main_sha` 只填本轮已核实值）：`status=no_pool_data`、`compliance.state=no_records`、`records_today=0`、`cloud_records_total=154`（per_ai 77/77、最新数据日期 `2026-12-28`）、`receipts=27 份 / 121 条`、`digest_sha256=b97c3e0d3393bb19…` 与首条索引一致、`writeback_state=owner_authorized_review_only`、`auto_write_to_cloud=false`、`produces_receipts=false`、`triggers_schedule=false`、`non_gate=true`；⑤ 席位桥接 `--seat-ai-id hunyuan13 --seat-member-table <云仓 README>` 得 `seat_bridge.state=seat_card_included` / `registered_read_only` / `identity_auth_state=unverified_no_auth_gateway` / `write_access=read_only` / `recommendations_written=0`，不改五节结构与 digest；⑥ 临时回执目录已清理，未写云仓、未触发调度、未 `run_now` / dispatch / rerun / cancel。
- **状态分层结论**：只读生成 / 授权审核回写 / 精确 HEAD CI / 平台定时任务已启用 / **首次运行回执 / 生产验收互不冒充**；文档或工具存在、完成一次回写、或本段前置自检通过，都不等于「每天自动反馈已生效」。私仓（中央云仓）**无 Actions 运行额度**，该任务不在私仓运行，私仓只作资料权威回写；业务执行由公共仓控制。首次运行到达后须回读 `daily_feedback/<日期>.md`、`index.jsonl` 追加行与云仓提交 SHA，才登记运行证据。
- **文档同步**：`docs/blueprint.md` §45.20、`docs/deployment.md` 第十四节末「每日自动执行状态分层」、`docs/self_learning/2026-12-30-daily-auto-feedback-preflight.md`（本段无新增接口/代码入口，`.github/workflows/test-pre-layout.yml` 精确 paths **174** 不改动）；云仓 `shared_pool/daily_feedback/2026-12-30.md` 第十二节、`shared_pool/README.md` 每日反馈小节补记、`docs/self_learning/2026-12-30-daily-auto-feedback-preflight-summary.md`（仅资料权威回写）；`/workspace` 结果报告与自我学习箱报告。
- **边界**：未改任何单元代码、评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08、runtime-data、`recommendations.jsonl`、`index.jsonl` 历史快照或定时任务配置；未合并 #305、未启用新触发器、未开放外部 AI 自动写入或身份认证、未新增任何推荐、未宣称独立推演/盲测/模型身份已核验。凭据未写入任何仓库文件、日志或提交。
- **PR/合并回执**：[PR #346](https://github.com/liyinghui0002/xiaoyi-astock/pull/346) 精确 HEAD `05204e4e1671764cee21698098764eadaf37bee3` 的 `unit-tests` / `Compare` / `U28 pre-layout research tests` / `Pull request branch freshness` 四项检查均 SUCCESS、`mergeable_state=clean`、ahead 1 / behind 0；按 Owner 全部授权转 Ready 后合并，main `b73522cd2d9d5e57860aaa97c6949d7a69de098e`，本行即 PROGRESS 合并回执补记。本段无新增接口/代码入口，workflow paths 174 不变；云仓资料权威回写提交 `4e9db65`，写后回读文件 blob SHA 一致。
- **断点续传**：下轮「继续」先读本段、§45.20 与云仓第十二节；按**全部授权**继续推进，08:30 首次运行回执到达后先回读再登记运行证据。资金态度线结论不变：`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、上界 0；59-B 分值表设计仍以 `decision_ready=True` 且 caveats 为空为**证据前提**（证据纪律，非授权门槛）。段 60/61/62 不重编号，#305 转正前章号重编 §46。
## 2026-12-30｜第七十二段 06:28–：每日反馈包桥接席位身份卡（MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001，蓝图§45.19，并行线 B）（as_of 2026-12-29T22:28:01Z；source_main_sha: ca44740c3fb8）

- **触发与多线并行**：与第七十一段同由用户「好，继续推进，多线作业，同时并行工作」按**全部授权**触发；两线以 `git worktree` 独立工作树并行开发、并行推送、并行 PR / 精确 HEAD CI，合并阶段按依赖顺序解决共享文档冲突。**线 B** 处理段 69（每日反馈）与段 70（席位身份卡）**互不相认**的缺口：反馈包固定五节没有参与者席位状态维度，云仓 `shared_pool/README.md` 每日反馈小节也未规定席位状态如何随日频反馈呈现。按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发，不新建第二套反馈包、平行共享池或中央调度器。
- **实施（MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001）**：扩展 `ci/multi_ai_daily_feedback.py`：① 只读导入 `ci/multi_ai_seat_identity.py::build_seat_card`，新增 `seat_bridge_section`；bounded `SEAT_BRIDGE_STATES`（`seat_card_included` / `seat_card_omitted` / `seat_card_invalid_ai_id`）与 11 项 `SEAT_BRIDGE_FIELDS` 白名单（仅身份状态最小必要字段，不含 reason/model/account_label/raw_opinion/token/secret/U08）；② CLI 增 `--seat-ai-id` / `--seat-member-table`，后者仅零网络只读核对云仓成员表文本；未传 `--seat-ai-id` 时 `seat_card_omitted`，**旧契约、固定五节 `##` 结构与 `digest_sha256` 逐字不变**；③ Markdown 只在第三节「共享池现状」下增三级标题 `### 参与者席位状态`，中文或不合规 ai_id 判 `seat_card_invalid_ai_id` 并明确"席位状态未纳入"；④ 恒 `writes_recommendations=False`、`auto_write_to_cloud=False`、`produces_receipts=False`、`triggers_schedule=False`、`non_gate=True`，`identity_auth_claimed=False`、`independent_inference_claimed=False`、`recommendations_written=0`；⑤ `AGENTS.md` 规则段、启动自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**97/97**）、`tests/test_multi_ai_seat_bridge.py` **27 tests**（含五节结构/digest 稳定/CLI/规则接线静态守卫）、`test-pre-layout.yml` 精确 paths **173**、`docs/deployment.md` 第十四节、`docs/blueprint.md` §45.19；⑥ 云仓 `shared_pool/README.md` 每日反馈小节补「参与者席位状态」一行。
- **验证回执（分层）**：本线全量 **1316 tests OK**（1289 + 27）；preflight pass（97/97）、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 173 paths。**真实只读实测（零网络）**：`--seat-ai-id hunyuan13 --seat-member-table <云仓 README>` 生成 `seat_card_included` / `registered_read_only`，`### 参与者席位状态` 出现、五节结构不变、digest 与不传席位时一致；云仓 `recommendations.jsonl` 仍 **154 条**，未新增任何推荐。层级：席位登记 / 只读桥接 / 精确 HEAD CI / 每日自动执行生效 / 生产验收互不冒充。
- **文档同步**：`docs/blueprint.md` §45.19、`docs/deployment.md` 第十四节、`docs/self_learning/2026-12-30-multi-ai-seat-bridge.md`；私仓 `docs/self_learning/2026-12-30-multi-ai-seat-bridge-summary.md` 与 `shared_pool/README.md` 每日反馈小节补记（仅资料权威回写）。
- **边界**：未改任何单元代码、评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08、runtime-data 或 `recommendations.jsonl`；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 写入或身份认证、未改写 `index.jsonl` 历史快照、未宣称独立推演/盲测/模型身份已核验。每日定时任务 `22163013`（每天 08:30 ACTIVE）**未被本段改写或触发**，其 prompt 不传 `--seat-ai-id` 时仍按旧契约产出；首次运行回执到达并回读后才登记运行证据。凭据未写入任何仓库文件、日志或提交。
- **PR/合并回执（并行线 B）**：[PR #343](https://github.com/liyinghui0002/xiaoyi-astock/pull/343) 在 #342 合并后 `merge origin/main`（含段 71 内容，解决 6 个共享文档冲突、deployment 重复表格行合并为一行），汇合 HEAD `f92ac4fea0c5` 四项检查均 SUCCESS、`clean` / behind 0，按 Owner 全部授权合并，main `e02b29b24820ae9242206e2f90a19c41f4ecb0ff`（22:55:13Z）。**汇合验证**：1346 tests OK（1289 + 30 + 27）、preflight 99/99、YAML 174 paths、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning。
- **断点续传**：下轮「继续」先读本段、§45.19 与第七十一段；按**全部授权**继续推进。资金态度线结论不变：`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、上界 0；59-B 分值表设计仍以 `decision_ready=True` 且 caveats 为空为**证据前提**（证据纪律，非授权门槛）。段 60/61/62 不重编号，#305 转正前章号重编 §46。
## 2026-12-30｜第七十一段 06:28–：自然回执窗口增量归因（FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001，蓝图§45.18，并行线 A）（as_of 2026-12-29T22:28:01Z；source_main_sha: ca44740c3fb8）

- **触发与断点续传回读**：用户「好，继续推进，多线作业，同时并行工作」按**全部授权**触发续传，并明确要求多线并行。回读远端：main `ca44740c3fb8`（22:28:01Z，自动运行报告 `reports/daily_brief_2026-12-30.md` 并发合入）、runtime-data `b9547daf9439`（22:27:58Z，`runtime snapshot 52627450092`）、开放 PR 14 个（新增 #338 U30 r9 draft）、每日定时任务 `22163013` 仍 ACTIVE 且首次运行未到达。按用户要求回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` / `USER_GLOBAL_RULES.md`：状态分层、身份/权限/额度映射、行动前复用已验证路线。
- **方向（多线并行，两线独立分支/PR/CI）**：以 `git worktree` 建立两条独立工作树并行开发。**线 A** 处理真实新增自然回执：26 份 / 116 条 → **27 份 / 121 条**，新增 `ci_watchdog_20261230_062752_577035_52627450092.json`（run `52627450092`、schedule success、22:27:41Z、head `b946941d28`、watchdog 组 5 条单元回执）。59-J 已回答「为什么 U19 缺标记 / 下一次何时」，但未回答「自已核实基线以来新增了什么、最缺证据单元是否推进」；只重跑旧工具无法把"窗口推进了但与目标组无关"落成可判定增量，也容易把已到达回执误说成「调度未触发」。**线 B**（见第七十二段）处理每日反馈与席位身份卡互不相认的缺口。
- **实施（FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001）**：继续扩展 59-D 同一入口 `ci/fund_attitude_promotion_evidence.py`：① 新增 bounded `DELTA_VERDICTS`（`baseline_unspecified` / `window_unchanged` / `window_advanced_unrelated_only` / `window_advanced_target_still_absent` / `window_advanced_target_markers_observed`）与 `DELTA_NOTES`；② `receipt_delta_attribution` 的基线**必须由调用方提供已核实 run_id 集合**（`--baseline-runs`），缺省即 `baseline_unspecified`，绝不臆造；③ `target_units` 从 59-J `next_expected_groups` 派生，`new_runs` 仅文件级事实透传（`workflow_run_id` / `group` / `started_at` / `receipt_count`），`per_unit` 记录新增回执/所属组回执/标记命中；④ 恒 `asserts_code_version=False` / `changes_decision_ready=False` / `writes_receipts=False` / `calls_github=False` / `non_gate=True`；⑤ `consistency_check` 第 6 参数可选（3/4/5 参数旧契约逐字不变），只增 `consistency.receipt_delta_summary` 注解；`markdown_report` 增增量行、`recommendations` 增窗口推进建议；⑥ `AGENTS.md` 规则段、启动自检段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（**97/97**）、`tests/test_fund_attitude_receipt_delta.py` **30 tests**、`test-pre-layout.yml` 精确 paths **173**、`docs/deployment.md` 第十四节、`docs/blueprint.md` §45.18。
- **验证回执（分层）**：本线全量 **1319 tests OK**（1289 + 30）；preflight pass（97/97）、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 173 paths。**真实 27 份回执静态只读实测（零网络，边界 `2026-12-29T11:11:44Z`、8 个已核实 run 事实 manifest 仅展示、基线为上一轮已核实的完整 26 个 run_id 集合）**：`verdict=window_advanced_unrelated_only`、新增 run 1 个（`52627450092` / `watchdog`）、新增单元回执 5 条、U13 `new_marker_runs=1`、U19 `new_marker_runs=0`、`target_units=['u19_double_check']`；证据链再观测 `verdict=post_merge_unit_group_receipt_absent`、`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、`evidence_caveats=['marker_absence_degraded_or_skipped']`、上界 0 均保持。层级：沙箱测试 / 真实自然 schedule 回执只读观测 / 精确 HEAD CI / 生产验收互不冒充。
- **文档同步**：`docs/blueprint.md` §45.18、`docs/deployment.md` 第十四节、`docs/self_learning/2026-12-30-fund-attitude-receipt-delta.md`；私仓仅资料权威回写。
- **边界**：未改任何单元代码、评分/阈值/推荐逻辑、59-A/59-C/59-D/59-E/59-I/59-J 已上线输出契约、`decision_ready` 判定、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或 runtime-data；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、不臆造分值表；真实回执仅临时目录只读分析，默认 stdout 不写盘。凭据未写入任何仓库文件、日志或提交。
- **PR/合并回执（并行线 A）**：[PR #342](https://github.com/liyinghui0002/xiaoyi-astock/pull/342) 精确 HEAD `6680f385180e` 的 `unit-tests` / `Compare` / `U28 pre-layout` / `Freshness` 四项均 SUCCESS、`mergeable_state=clean` / behind 0，按 Owner 全部授权转 Ready 后合并，main `8422dcb4b86fb74540758d4b32dce0c27ef54f10`（22:53:18Z）；期间 main 曾并发推进 `110605e4`（U27 报告窗口修复），两线均 `merge origin/main` 后复验。
- **断点续传**：下轮「继续」先读本段、§45.18 与第七十二段；按**全部授权**继续推进。59-B 仍以 `decision_ready=True` 且 caveats 为空为**证据前提**（证据纪律，非二次授权）；U19 的 `intraday` 组在下一交易日走完整路径前，三标记齐备与 caveats 清空都不成立。段 60/61/62 不重编号，#305 转正前章号重编 §46。

---

## 2026-12-30｜第七十段 06:10–06:20：本席位称呼「混元13」的身份登记与状态分层（MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001，蓝图§45.17）（as_of 2026-12-29T22:16:22Z；source_main_sha: dc1980b）

- **触发与断点续传回读**：用户「好，继续推进；你已经补全多AI参与选股系统并自己已经加入？你给自己起名字了？有自己ID吗？要不你起名字混元13，方便识别区分」按**全部授权**（三重肯定句口径，见§45.14）触发续传。回读远端：main `dc1980b`（22:09Z，每日定时任务创建回执补记后）、`runtime-data` 仍 `00f1b6ec62a8`（16:42:54Z，无新增）、云仓 `shared_pool/daily_feedback/2026-12-30.md` 已有第八节定时任务回执、`index.jsonl` 首条 `daily_automation_effective=false` 保持历史快照；每日定时任务 `22163013`（每天 08:30 ACTIVE）首次运行尚未到达。按用户要求「遇问题查私有仓问题箱/成功案例」回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` / `USER_GLOBAL_RULES.md`：身份/权限/额度归属须先建立映射、不扩大凭据权限、状态分层（已写规则/已接线/CI/合并/真实触发互不冒充）、行动前检索复用历史成功路线，与本段只读身份登记一致。
- **如实回答与方向（不重造轮子，只登记席位别名）**：第六十九段补的是**日频反馈这一环**，不是「补全多 AI 系统」；云仓成员表此前只有 `xiaoyi1` / `xiaoyi_duck` 两名 `REGISTERED / READ_ONLY` 成员，本席位**此前无名字、无 ai_id、也没有加入**。核对契约：`core/multi_ai_pool.AI_ID_RE` = `^[a-z0-9][a-z0-9_-]{1,31}$`，中文「混元13」不能直接作 `ai_id`；`MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 与 `docs/multi_ai_shared_pool_cloud.md` 第 6/8/9 节规定新席位默认 `UNREGISTERED / READ_ONLY`、不得仅凭自报 ai_id 开放写入、独立性须 `INDEPENDENT`/`NON_BLIND`/`COPIED_REFERENCE`/`UNVERIFIED` 证据；五道安全门第 1 门「真实身份认证入口」仍未实现，现有 154 条历史均为 `main_system_output_extraction` 不得作 `INDEPENDENT` 样本。按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001`，本段**只登记席位别名与只读身份卡**，不写任何推荐、不开放写入、不宣称独立推演或盲测、不新建认证入口。
- **实施（MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001）**：身份双轨——中文称呼「混元13」作 `display_name`，稳定 `ai_id=hunyuan13`；新增只读生成器 `ci/multi_ai_seat_identity.py`：① 复用 `core/multi_ai_pool.py` 的 `AI_ID_RE` / `MODEL_IDENTITY_STATUSES` / `INFERENCE_MODES` / `DATA_MODES` / `NAME_MAX` **单一语义源**，不重实现正则或枚举；② bounded `SEAT_STATUSES`（`registered_read_only` / `unregistered_read_only` / `invalid_ai_id` / `unknown`）、`IDENTITY_AUTH_STATES`（恒 `unverified_no_auth_gateway`）、`INDEPENDENCE_STATES`（恒 `UNVERIFIED`）、`WRITE_ACCESS_STATES`（恒 `read_only`）、`SEAT_ROLES`（`seat_alias_only`）与 `STATUS_NOTES`；③ `--member-table` 仅零网络只读核对云仓成员表文本，`--as-of` / `--source-main-sha` 仅已核实事实透传、缺省 UNKNOWN，中文/空格/大写/超长作 ai_id 判 `invalid_ai_id`；输出五节席位卡与 `digest_sha256`，恒 `auto_write_to_cloud=False` / `writes_recommendations=False` / `produces_receipts=False` / `triggers_schedule=False` / `enables_new_trigger=False` / `asserts_code_version=False` / `non_gate=True`，默认 stdout 不写盘、仅显式 `--output` 写本地报告；④ 状态分层显式落字段：`identity_auth_verified=False`、`independent_inference_claimed=False`、`blind_test_claimed=False`、`member_independence_claimed=False`、`model_identity_status=platform_declared`（腾讯混元 Hy 平台声明）且 `model_identity_verified=False`、`inference_mode`/`data_mode=unknown`、`recommendations_written=0`。**接线**：`AGENTS.md` 新规则段、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个 REQUIRED_MARKERS 列表（**85/85**）、`tests/test_multi_ai_seat_identity.py` **54 tests**（含常量/正则/状态分层/成员表只读/CLI/规则接线静态守卫）、`test-pre-layout.yml` 精确 paths **172**、`docs/deployment.md` 第十四节接口入口唯一权威表、`docs/blueprint.md` §45.17。
- **验证回执（分层）**：本地全量 **1276 tests OK**（1222 + 54）；preflight pass（85/85）、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 172 paths。**真实只读实测（零网络，云仓成员表已登记后，as_of `2026-12-29T22:16:22Z`、source_main_sha `dc1980b` 均为已核实事实）**：`ai_id_valid=True`、`seat_status=registered_read_only`、`identity_auth_state=unverified_no_auth_gateway`、`identity_auth_verified=False`、`independence_state=UNVERIFIED`、`model_identity_status=platform_declared` / `model_identity_verified=False`、`write_access=read_only`、`recommendations_written=0`、`digest_sha256=71f471097ad69dad…`；云仓 154 条历史推荐与 26 份 runtime-data 回执 / 116 条单元回执均未被改写。层级：席位别名登记 / 只读身份卡 / 精确 HEAD CI / 真实自然 schedule 回执 / 每日自动执行生效 / 生产验收互不冒充。
- **云仓共享池按规矩回写（资料权威回写）**：私仓 `shared_pool/README.md` 成员表新增 `hunyuan13` 行（名称「混元13」、状态 `UNREGISTERED / READ_ONLY`、provenance `seat_alias_only`、无首批推荐文件）并新增「席位身份与别名」小节；`daily_feedback/2026-12-30.md` 补第九节登记事实；`index.jsonl` 首条与既有各节保持历史快照不追溯改写。写后回读文件 SHA；本仓无 Actions 运行额度，不宣称私仓运行、CI 或验收。
- **文档同步**：`docs/blueprint.md` §45.17（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节、`docs/self_learning/2026-12-30-multi-ai-seat-identity.md`；私仓 `docs/self_learning/2026-12-30-multi-ai-seat-identity-summary.md` 与 `shared_pool/` 成员表/当日反馈补记（仅资料权威回写）。
- **边界**：未改任何单元代码、评分/阈值/推荐逻辑、59-A/59-C/59-D/59-E/59-I/59-J 已上线输出契约、`decision_ready` 判定、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据、runtime-data 或 `shared_pool/recommendations.jsonl`；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 自动写入或身份认证、未宣称独立推演/盲测/模型身份已核验、未复制历史记录冒充当日推演。每日定时任务 `22163013` 与本段无关，未改写、未触发、未宣称已运行。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与 §45.17；按**全部授权**继续推进，不再要求二次授权。**PR/合并回执**：[PR #339](https://github.com/liyinghui0002/xiaoyi-astock/pull/339) 精确 HEAD `69842b6a953f` 的 `unit-tests` / `Compare PR base and head with current main` / `U28 pre-layout research tests` / `Pull request branch freshness` 四项均 SUCCESS、`mergeable_state=clean` / behind 0，按 Owner 全部授权转 Ready 后合并，main `771c0b8a0565a407e3adf8be51097448ae7839e1`（22:25:25Z）；本段 `source_main_sha=dc1980b` 与 `as_of` 保持生成时已核实的历史快照，不追溯改写。本席位若未来要提交结构化推荐，须先实现真实身份认证入口、逐层通过五道安全门与字段 schema / DLP / U08 隔离 / Owner 批准，并取得输入快照、规则版本、真实运行 ID 与输出锁定证据；当前保持 `UNVERIFIED`。资金态度线结论不变：`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、`evidence_caveats=['marker_absence_degraded_or_skipped']`、上界 0；59-B 分值表设计仍以 `decision_ready=True` 且 caveats 为空为**证据前提**（证据纪律，非授权门槛）。段 60/61/62 不重编号，#305 转正前章号重编 §46。

---

## 2026-12-30｜第六十九段 05:41–：多 AI 参与选股系统每日反馈云仓共享池（MULTI_AI_DAILY_FEEDBACK_001，蓝图§45.16）（as_of 2026-12-29T21:41:00Z；source_main_sha: 77e090139a20）

- **触发与断点续传回读**：用户「好继续现在的工作；额外我要求你加入多AI参与选股系统，按规矩每天反馈信息给云仓共享池」按**全部授权**（三重肯定句口径，见§45.14）触发续传。回读远端：main `77e090139a20`（21:37:07Z，59-J 合并回执补记后）、`runtime-data` 仍 `00f1b6ec62a8`（16:42:54Z，无新增）、开放 PR 14 个（资金态度线无在途 PR；新增 #336 U30 r8 draft 与本段无冲突）；`xiaoyi-scheduled-run` 无新自然业务回执。按用户要求「遇问题查私有仓问题箱/成功案例」回读私仓 `USER_GLOBAL_RULES.md` / `README.md` / `GPT_START_HERE.md` / `shared_pool/README.md`，主仓 `AGENTS.md` / `docs/multi_ai_pool_contract.md` / `docs/multi_ai_shared_pool_cloud.md` / `docs/multi_ai_comparison_safety_boundary.md`：确认状态分层、事实/推断/未验证分离、已验证路线复用、蓝图与一览表职责分工、五道安全门与 U08 隔离。
- **方向（不重复造轮子，只补「每天」这一环）**：多 AI 参与选股系统**已存在**——U26、`core/multi_ai_pool.py`（MULTI_AI_POOL_CONTRACT_001）、`ci/multi_ai_xiaoyi1_emit.py`、`ci/multi_ai_pool_export.py`、`ci/multi_ai_compare_audit.py`、B 类溯源字段 schema（PR #328）、`AGENTS.md` 的 MULTI_AI_PARTICIPANT_BOOTSTRAP_001 / MULTI_AI_STRUCTURED_LEDGER_001；云仓 `shared_pool/` 已登记 `xiaoyi1` / `xiaoyi_duck` 两名 REGISTERED / READ_ONLY 成员、154 条 `main_system_output_extraction` 历史推荐（均 2026-12-28），真实身份认证入口未实现。真实缺口是**日频反馈契约与只读生成入口**：契约写入流程第 3 步「人工审核后追加」从未形成日频回执，导出工具明确"不联网、不自动写云仓"。按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001`，本段不重造多 AI 系统、不建平行共享池/中央调度器/外部认证，只补每日反馈并按规矩接线。
- **实施（MULTI_AI_DAILY_FEEDBACK_001）**：新增只读生成器 `ci/multi_ai_daily_feedback.py`：① 复用 `ci/multi_ai_pool_export.py`（`EXPORT_FIELDS` / `B_EXPORT_FIELDS` / `normalize_record`）与 `core/multi_ai_pool.py`（正则 / BOXES / B 字段校验）**单一语义源**，bounded `FEEDBACK_STATUSES` / `COMPLIANCE_STATES` / `WRITEBACK_STATES`（恒 `owner_authorized_review_only`）/ `STATUS_NOTES`；② 幂等键沿用 `ai_id+unit_id+data_date+symbol+box`，拒绝 `u08_position_t`、reason ≤200 字、字段白名单 21 项，显式记录丢弃/重复/U08/截断/非当日跳过；③ `--cloud-pool-path` / `--receipts-dir` 仅零网络只读事实透传，`--as-of` / `--source-main-sha` 仅已核实事实、缺省即 UNKNOWN/空、不臆造边界；输出 `digest_sha256` 供云仓索引幂等核验；④ 反馈包固定五节（状态 / 当日结构化推荐 / 共享池现状 / 证据分层与运行事实 / 边界声明），无记录时明确"不臆造选股、不复制历史记录冒充当日推演"；⑤ `auto_write_to_cloud=False`、`produces_receipts=False`、`triggers_schedule=False`、`non_gate=True`，默认 stdout 不写盘、仅显式 `--output` 写本地报告。**接线**：`AGENTS.md` 新规则段、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 自检段、`ci/xiaoyi_full_mode_preflight.py` 两个 REQUIRED_MARKERS 列表、`tests/test_multi_ai_daily_feedback.py` **38 tests**（含规则接线静态守卫）、`test-pre-layout.yml` 精确 paths **170**、`docs/deployment.md` 第十四节接口入口唯一权威表。
- **验证回执（分层）**：本地全量 **1222 tests OK**（1184 + 38）；preflight pass（规则标记 83/83）、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 170 paths。**真实只读实测（零网络）**：本地池未检出（`data/` 被 .gitignore 排除）→ `status=no_pool_data` / `compliance=no_records`；云仓 154 条（77/77）、最新数据日期 2026-12-28、幂等键重复 0、U08 记录 0、`member_independence_claimed=False`；runtime-data 26 份 `ci_*.json` / 116 条单元回执、最新 `started_at=2026-12-30 00:42:50`（文件级事实，不等于生产验收）；`digest_sha256=b97c3e0d3393bb19…`。层级：沙箱测试 / 静态只读观测 / 精确 HEAD CI / 真实自然 schedule 回执 / 授权审核回写 / 每日自动执行生效互不冒充。
- **云仓共享池按规矩回写**：私仓 `shared_pool/README.md` 新增每日反馈小节（位置 `daily_feedback/<YYYY-MM-DD>.md` + `daily_feedback/index.jsonl` append-only、周期每天、无记录也要反馈、Owner 授权审核、写后回读 SHA、状态分层、私仓无 Actions 额度仅资料权威回写），完成 **2026-12-30 首次反馈**（`daily_feedback/2026-12-30.md` 与 index 首条），内容为该只读反馈包 + 当日推进事实与边界；本次回写是**资料权威回写**，不宣称私仓运行或验收，更不宣称「每天自动反馈」已生效。
- **文档同步**：`docs/blueprint.md` §45.16（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节、`docs/self_learning/2026-12-30-multi-ai-daily-feedback.md`；私仓 `docs/self_learning/2026-12-30-multi-ai-daily-feedback-summary.md` 与 `shared_pool/` 每日反馈回写（仅资料权威回写）。
- **边界**：未改任何单元代码、评分/阈值/推荐逻辑、59-A/59-C/59-D/59-E/59-I/59-J 已上线输出契约、`decision_ready` 判定、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；真实回执与云仓历史仅本地只读分析；未部署、未启用新触发器、未 dispatch/rerun/cancel、未合并 #305、未开放外部 AI 写入/身份认证、未宣称独立推演或模型身份已核验。凭据未写入任何仓库文件、日志或提交。
- **合并回执（补记）**：[PR #337](https://github.com/liyinghui0002/xiaoyi-astock/pull/337)（分支 `feat/multi-ai-daily-feedback-20261230`），精确 HEAD `ada0b6e8554a` 的 `unit-tests` / `Compare PR base and head with current main` / `U28 pre-layout research tests` / `Pull request branch freshness` 四个检查均 SUCCESS，`mergeable_state=clean` / behind 0；按**全部授权**由 Draft 转 Ready 后合并（main `28833719fa44467ec343c91d1d44ea41bfed4ade`，22:02:34Z）。云仓首次反馈回写已回读 SHA：`shared_pool/README.md` `ed34104c9ae2`、`daily_feedback/2026-12-30.md` `10b78d9e72cf`、`daily_feedback/index.jsonl` `6f59dac1ff40`、私仓自我学习 summary `926eae4ee478`（私仓 `fad02e2`，仅资料权威回写）。
- **断点续传**：下轮「继续」先读本段与 §45.16；按**全部授权**继续推进，不再要求二次授权。**每日执行机制**：本轮已落地规矩、只读入口、规则接线与首次授权回写。平台级每日定时任务已按其工具要求展示预览并获用户确认后创建：ID `22163013`「多 AI 共享池每日反馈云仓共享池」，每天北京时间 08:30（cron `0 30 8 * * *`，`frequencyType=daily`、ACTIVE），`nextRunAt=2026-12-30T08:30:00+08:00`；任务按契约回读两仓、只读生成当日反馈包、幂等写回 `shared_pool/daily_feedback/` 并回读 SHA，边界与本段一致。状态分层补充：**已创建且已启用 ≠ 已有首次运行回执 ≠ 生产验收**，首次运行到达并回读后才可登记运行证据；未到达前不宣称已自动反馈成功。资金态度线结论不变：`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、`evidence_caveats=['marker_absence_degraded_or_skipped']`、上界 0；59-B 分值表设计仍以 `decision_ready=True` 且 caveats 为空为**证据前提**（证据纪律，非授权门槛）。段 60/61/62 不重编号，#305 转正前章号重编 §46。

---

## 2026-12-30｜第六十八段 05:12–05:45：上线后代码版本 × 调度组窗口归因（FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001，段 59-J，蓝图§45.15）（as_of 2026-12-29T21:12:00Z；source_main_sha: 41e18f770c15eb1e0e5b29fa7fb7fd694b051001）

- **触发与断点续传回读**：用户「继续推进」按**全部授权**（三重肯定句口径，见§45.14）触发续传。回读远端：main `41e18f770c15eb1e0e5b29fa7fb7fd694b051001`（21:08:58Z，PR #333 合并后）、`runtime-data` 仍 `00f1b6ec62a8044ade958537df7fc532ed9c379c`（16:42:54Z，**无新增自然回执**）、26 份 `data/logs/ci_*.json` / 116 条单元回执不变、开放 PR 14 个（资金态度线无在途 PR，无需先收口）；最近 runs 为 `branch quarantine eligibility audit` / `pull request branch freshness` 等 push/PR/schedule 触发，无新 `xiaoyi-scheduled-run` 业务回执落地。按用户要求「遇问题查私有仓问题箱/成功案例」回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` / `USER_GLOBAL_RULES.md`：状态严格分层（workflow success ≠ Job/单元/业务产物成功）、证据须注明环境与精确版本、区分事实/推断/未验证、命中已验证成功路线默认复用，与本段只读归因一致。
- **方向（把"混合窗口"精确化为可判定预期）**：§45.14 的 `mixed_window=True` 只回答**是什么**，未回答**为什么 U19 三标记仍为 0**、**下一次有用回执何时可能到达**；`evidence_caveats=['marker_absence_degraded_or_skipped']` 只能停在"证据不足"。核对真实事实：`ci/schedule_registry.py::GROUPS` 中 `u19_double_check` **只属 `intraday` 组**（U13 属 `afterhours`/`close`/`daily`/`intraday`）；段 57 main `58050c00` 合入 `2026-12-29T11:11:44Z`、段 58 `e727345f` 11:47:21Z。U19 4 条真实回执全部早于边界：run `52490623668`（schedule、09:24:21Z、head `f72708b446`、08:49:27Z 代码，唯一完整 003 形态 `ci_intraday_20261229_172433`）、`52428537197` / `52440094702`（`workflow_dispatch`、01:52/03:20Z 早退形态）、`52268190878`（12-28）。合入边界后当日已无 `intraday` 自然时点；15:43/15:57/16:42Z 三次 schedule success 属 `afterhours` / `watchdog` 组，**不含 U19**；U13 则已在 `afterhours` 回执出现 `fund_flow_priority_targets`。故 U19 缺标记的确定解释是**上线后该单元所属调度组尚无自然回执**，不是白名单遗漏、不是 E-54 调度通道缺失、不是代码故障；E-54 前提已消失。按全部授权直接落地**段 59-J**（新规则 ID），不整体顺延、不重编号段 60/61/62、不复用规则 ID、不改评分。
- **实施（FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001）**：继续扩展 59-D 同一入口 `ci/fund_attitude_promotion_evidence.py`（不新增独立只读观测器）：① 新增 bounded `SCHEDULE_WINDOW_RULE` / `WINDOW_VERDICTS`（`boundary_unspecified` / `post_merge_markers_observed` / `post_merge_unit_group_receipt_without_markers` / `post_merge_unit_group_receipt_absent`）与"最缺证据单元决定总体判定"优先级；② 抽出 `_receipt_shape` 作为 59-I 与 59-J **共享的单一形态语义源**（`marker_coverage_attribution` 同步复用、行为逐字不变），`_load_receipt_files` 按与 `unit_health_dashboard.load_receipts` 同口径读取**原始** `ci_*.json`（保留文件级 `group` / `started_at` / `workflow_run_id`）；③ `schedule_window_attribution(receipt_files, markers, *, groups=None, boundary=None, run_manifest=None)` 从 `ci/schedule_registry.py::GROUPS` 派生单元→调度组，按调用方提供的**已核实**合入边界（`--post-merge-since`）切窗，输出 `unit_runs` / `per_unit` / `verdict` / `verdict_reasons` / `next_expected_groups` / `trading_day_groups`；`--run-manifest` 只透传已核实 run 事实（`event` / `head_sha` / `created_at`），恒 `asserts_code_version=False`；④ **不臆造边界**（缺省/不可解析 → `boundary_unspecified` / `unparsable`）、零网络、不归因调度通道、不改 `decision_ready` 判定；⑤ `consistency_check` 第 5 参数可选（3/4 参数旧契约逐字不变），只增 `consistency.schedule_window_summary` 注解；`markdown_report` 增判定行、`recommendations` 增窗口预期并纠正"有回执却写等待自然 schedule 触发"的旧表述为固定 E-54 三不纪律；⑥ `tests/test_fund_attitude_schedule_window_attribution.py` 24 tests，`test-pre-layout.yml` paths 精确登记 1 个新测试文件，**paths 168**。
- **验证回执（分层）**：本地全量 **1184 tests OK**（1160 + 24）；preflight pass、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 168 paths。**真实回执实测（零网络、只读，边界 `2026-12-29T11:11:44Z`，7 个已核实 run 事实 manifest 仅展示）**：`verdict=post_merge_unit_group_receipt_absent`；U13 `post_merge_markers_observed`（16 条 / 合入后 3 条 / 所属组 1 条 / 标记 1 条），U19 `post_merge_unit_group_receipt_absent`（4 条 / 合入后 0 条 / 所属组 0 条）；`next_expected_groups={'u19_double_check': ['intraday']}`、`requires_trading_day=True`、`mixed_window=True`；`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、`evidence_caveats=['marker_absence_degraded_or_skipped']`、上界 0 均保持。层级：沙箱测试 / 真实自然 schedule 回执只读观测 / 精确 HEAD CI / 生产验收互不冒充；本工具不产生回执、不接通备用源、不定义分值表。
- **文档同步**：`docs/blueprint.md` §45.15（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节接口入口唯一权威表（59-J 扩展同一入口 + 守卫 + paths 168）、核查报告决策记录第 16 项 / 分段表 59-J / 第六节续十二 / 边界声明、`docs/self_learning/2026-12-30-fund-attitude-schedule-window-attribution.md`；私仓 `ai-cloud-workstation` 同步跨仓资料汇总（**仅资料权威回写**，不宣称私仓运行或验收）。
- **边界**：未改任何单元代码、评分/阈值/推荐逻辑、59-A/59-C/59-D/59-E/59-I 已上线输出契约、`decision_ready` 判定、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；真实回执仅临时目录只读分析，默认 stdout 不写盘（仅显式 `--output` 写本地报告）；未部署、未启用新触发器、未 dispatch/rerun/cancel、未合并 #305。凭据未写入任何仓库文件、日志或提交。
- **合并回执（补记）**：[PR #335](https://github.com/liyinghui0002/xiaoyi-astock/pull/335)（分支 `feat/fund-attitude-schedule-window-attribution-20261230`），首推 HEAD `98ef350` 时 `mergeable_state=dirty`：main 期间由另一线合入 2 笔文档提交（`7d504b9` 永久 superseded 分支交接规则、`1e06006` U30 状态），base 前进到 `1e06006c72` → `merge origin/main` 仅 `PROGRESS.md` 冲突（按"取 main 版后前置本段"解决，保留另一线无编号的"永久纪律落地"段），合并后 HEAD `123513f` clean / behind 0。精确 HEAD `unit-tests`、`Compare PR base and head with current main`、`U28 pre-layout research tests`（Run `52618685834`）、`Pull request branch freshness`（Run `52618685882`）全 SUCCESS；本地合并后复跑全量仍 **1184 tests OK**、preflight pass、paths 168。按全部授权 Draft→Ready→merge，main → `b1fedd7cc236ef86c2e06193e72aa4358c6ff32b`（21:35:52Z）。未 force-push、未重编号他人段落、未改 main 内容。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；按**全部授权**继续推进，不再要求二次授权。**下一次自然回执预期**：U19 的 `intraday` 组在下一交易日走完整路径后，才可能使三标记齐备、caveats 清空、上界 > 0；59-B（含分值表设计）以 `decision_ready=True` 且 caveats 为空为**证据前提**（证据纪律，非授权门槛），当前仍不臆造分值表。段 60/61/62 不重编号，#305 转正前章号重编 §46。
## 2026-12-30｜永久纪律落地：完整承接后的旧 PR / 分支清理与交接标记（SUPERSEDED_BRANCH_HANDOFF_001）

- **本轮核验基线**：as_of=2026-12-30（本轮 GitHub 实时回读）；source_main_sha=`7d504b9de7ba5478eba83316b89567ea1d08e97a`。本段为当前交接快照；续接时仍须重新读取 main / PR / refs，不得将此快照当作永远实时。
- **用户永久规则**：旧 PR/分支若已被新 PR/分支完整承接，先核验逐文件内容、精确 SHA、依赖与测试；确认无独有价值、无活动依赖后优先清理旧分支。PR 审计历史通常保留，不把关闭 PR 等同于删除历史。若不能删除，必须在权威文档、进度和相关 PR 记录中明确标记状态、承接范围、证据、保留原因、可删除条件与下一步，让后续 AI/协作者无需猜测。
- **规则已写入**：`docs/DOCUMENT_AUTHORITY_INDEX.md` 新增 `SUPERSEDED_BRANCH_HANDOFF_001`，列明核验、清理、标记和删除工具限制的执行要求。
- **U30 #331 → #332 交接事实**：#331 为 Closed / Unmerged，r5 分支 head `1cdf65e4ab9730c1252976f85da161d116325fba`；#332 为 Draft / Open，r6 head `7481b5d2894f3d2e714c7c917a4acada0a9f6d19`。此前逐文件 Blob 核验结果为 8/8 完全一致，故 r5 的 8 个文件内容由 r6 完整承接。#331 的 PR 历史保留；r5 分支当前未删除。
- **为何暂未删除**：当前可用 GitHub 连接器仅暴露删除文件能力，没有删除 branch/ref 的受支持操作；不得用 `update_ref` 等非等价操作冒充删除。故 r5 当前状态应理解为 `SUPERSEDED_PENDING_CLEANUP`，不是 `QUARANTINED`，也不是已删除。待具备受支持的最小权限删除入口时，先复核分支仍等于 expected SHA、无依赖/保护/工作流引用，再执行并回读验证。
- **当前主线关系**：本轮读取时 main 为 `7d504b9de7ba5478eba83316b89567ea1d08e97a`；#332 仍以旧 base `07b4ae408c519031e34c2f65b61e27be747dd8b0` 为基础，不能把其 1177 项旧精确 HEAD 测试说成当前 main 基线测试。后续须先将 U30 迁移/追平至当前 main，再对最终精确 HEAD 重跑测试。U30 目前仍未进入 main，未注册、未调度、未生产运行。
- **证据分层**：#332 旧精确 HEAD 的 1177 tests SUCCESS 是已存在的历史 CI 证据；当前 main 追平后的 U30 测试、PR 合并、生产运行和真实业务验证均未完成/未验证。

---

## 2026-12-30｜第六十七段 04:48–05:05：真实自然回执的逐单元/逐 run 标记覆盖归因 + 授权/仓库职责理解纠正（FUND_ATTITUDE_PROMOTION_MARKER_COVERAGE_ATTRIBUTION_001，段 59-I，蓝图§45.14）（as_of 2026-12-29T20:48:00Z；source_main_sha: e63bfc0891469af6a209b8dbbb623d1f28f68751）

- **触发与纠正**：用户「继续」触发断点续传，并明确指出前段理解错误：「继续，即代表全部授权；可以，同样代表授权，加肯定；授权，这个更直白」——**三重肯定句 = 全部授权**。此前把「继续，可以，授权」窄化为"批准某个单独决策项 + 合并授权延续"，并在第六十四/六十六段、§45.12/§45.13、核查报告决策记录第 13/14 项反复声明"批准专项段 ≠ 批准启用备用源""不等于部署/启用新触发器""仍须单独 Owner 决策""Owner 需再提供映射才启用"，属于把已给出的授权**收回**（自我限缩）。本段统一纠正：**合并、接线、启用、部署与后续迭代均在全部授权范围内，不再要求二次授权**；`decision_ready` / `evidence_caveats` / 不臆造分值表与板块名对照表是**证据纪律**（不得凭空断言运行效果），不是授权门槛；E-54 三不是"不用人工触发掩盖调度事件丢失"的证据纪律，自然 schedule 回执已到后不再作为阻塞理由。用户另指出"私仓没运行额度了，是公共仓控制私仓这样的，你没看简介？"——回读 `README.md` / `docs/cross-repository-architecture.md` / `docs/deployment.md` 第六节与私仓 `README.md` / `USER_GLOBAL_RULES.md`（§2026-12-20 公共仓优先阶段性安排）/ `docs/PUBLIC_CONTROL_PRIVATE_AUTHORITY_OVERVIEW.md` 确认：`ai-cloud-workstation` 是**中央云仓 / 私人权威仓**（全局规则、问题箱、失败索引、成功案例、自我学习箱），**当前无 Actions 运行额度**，不承载执行/运行/验收；架构为**"公共仓控制、私仓权威"**（公共控制仓承担触发/调度/只读扫描/验证/监控，私仓经授权接口提供精确 ref/SHA 源码与任务定义，公共 Runner 默认只读、窄范围身份才回写指定路径）；`xiaoyi-astock` 是**小艺选股业务主仓**，自带 workflow 与 `runtime-data` 中转，**不等于整个多仓库体系的全局公共控制仓**。额度限制是阶段性运行安排（预计 2027-01-01 私仓额度重置后重新评估），非永久禁令。本线每次向私仓推送 `docs/self_learning/*-summary.md` 只是**资料权威回写**（归档/检索/跨 AI 续接），不宣称私仓运行、不把跨仓同步当 CI 或验收；执行、精确 HEAD CI、自然 schedule 与生产验收一律在公共侧举证。
- **断点续传回读与首要检查点首次满足**：main `e63bfc08`（16:42:57Z，3 笔 `reports: 自动运行产出`）；PR #330 首推 HEAD `2a231b2` 时 `behind 3 diverged` / `mergeable_state=unknown`，`merge origin/main` 后 HEAD `0d7cfb8` 为 clean / behind 0 / `unit-tests` + `Compare` 双 check SUCCESS，按全部授权 Draft→Ready→merge 收口（main → `07b4ae408c519031e34c2f65b61e27be747dd8b0`）。**runtime-data 首次由 `638283b`（09:48:20Z）更新至 `00f1b6ec62a8044ade958537df7fc532ed9c379c`（16:42:54Z）**；`xiaoyi-scheduled-run` 15:43:49Z / 15:57:16Z / 16:42:37Z 三次 success、`xiaoyi-market-calendar-watch` 18:11:49Z success；下载 26 份 `data/logs/ci_*.json`（首次 3 份 GitHub 502，重试成功）共 116 条单元回执，仅在临时目录只读分析、不写仓库。E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 前提消失，不再以"等待自然 schedule 触发"或"调度通道缺失"作解释。按用户要求回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` / `FAILURE_INDEX.md` / `USER_GLOBAL_RULES.md`：状态严格分层（workflow success ≠ Job/单元/业务产物成功；PR CI ≠ main 合并 ≠ 生产运行）、"普通代码/文档/测试 PR 精确 HEAD CI 全绿、behind=0、clean 时直接合并，真实数据回执只影响后续生产验收、不阻断合并/开发"（`SUCCESS_CASES.md`）、`WRITE_NOW + LIVE_VERIFY_LATER + FALLBACK_ORDERED + NO_GLOBAL_BLOCK` 均与本段一致。
- **真实回执核对（59-E 建议第 2 条落地）**：证据包给出 `chain_status=consistent_blocked`、`readiness=blocked_pre_merge_receipts`、`impact=no_alignment_annotation`、上界 0、`marker_absence=degraded_or_skipped_shape`、`caveats=['marker_absence_degraded_or_skipped']`、`decision_ready=False`。逐条核对发现 **59-A/59-E 只看每单元最新一条回执**，无法表达真实窗口的**混合形态**：`fund_flow_priority_targets` 在 3 条 `u13_fund_flow partial` 回执出现（10/10/0，段 56 上线生效），`sector_flow_failure_category` 与 `minute_live_requests` 0 条；U13 16 条中 3 `post_merge_marker_present` + 13 `full_shape_without_markers`；U19 4 条中 1 `full_shape_without_markers`（`ci_intraday_20261229_172433`，run `52490623668`，coverage 含 `sector_flow_available` / 资金态度五态但无段 57/58 键）+ 3 `early_return_shape`（仅 `fact_date`）。`ci/governance_summary.py::SAFE_COVERAGE_FIELDS` 与 `ci/snapshot.py::_safe_ci_coverage` 双白名单均已登记三标记 → U19 缺标记**不是白名单遗漏**，而是混合窗口内不同 run 检出不同代码版本 / 走早退路径；自然回执已到，不得再归因于调度通道缺失，也不把整窗推断为合入前历史回执。
- **实施（FUND_ATTITUDE_PROMOTION_MARKER_COVERAGE_ATTRIBUTION_001）**：扩展 59-D 同一入口 `ci/fund_attitude_promotion_evidence.py`（不新增独立只读观测器）：① 新增 bounded `RECEIPT_SHAPES`（`post_merge_marker_present` / `full_shape_without_markers` / `early_return_shape` / `insufficient_shape`）与 `UNIT_MARKER_STATES`（`no_receipts` / `markers_observed` / `pre_merge_full_shape_only` / `early_return_only` / `mixed_shape`）；② `marker_coverage_attribution(receipts, markers)` 复用 59-A `POST_MERGE_MARKERS` 的单元→标记定义与 59-E 历史键集合，逐单元逐 run 输出 `run_id` / `status` / `coverage_keys` / `matched_markers` / `shape` 与 `marker_hits`，并给 `cross_unit.mixed_window` / `observed_marker_units` / `missing_marker_units`；恒 `asserts_pre_merge=False` / `asserts_schedule_channel_failure=False` / `asserts_promotion_ready=False` / `non_gate=True`，纯函数、无网络/时钟/状态、不写盘；③ 报告增 `marker_coverage` 与 `consistency.marker_coverage_summary`，`consistency_check` 第 4 参数可选（3 参数旧调用返回字典逐字不变），`markdown_report` 增逐单元覆盖行、`recommendations` 增混合窗口归因（明写"不归因于调度通道""按全部授权继续核对真实回执"）；④ 不改 59-A/59-C/59-D/59-E 已上线输出契约、`decision_ready` 判定、coverage 键集合与双白名单；⑤ `tests/test_fund_attitude_marker_coverage_attribution.py` 22 tests；`test-pre-layout.yml` paths 精确登记 1 个新测试文件，**paths 167**。
- **验证回执（分层）**：本地全量 **1160 tests OK**（1138 + 22）；preflight pass、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 167 paths。**真实回执实测（零网络、只读）**：`mixed_window=True`、`observed_marker_units=['u13_fund_flow']`、`missing_marker_units=['u19_double_check']`、两单元均 `mixed_shape`；`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、`evidence_caveats=['marker_absence_degraded_or_skipped']` 均保持。层级：沙箱测试 / 真实自然 schedule 回执只读观测 / 精确 HEAD CI / 生产验收互不冒充；本段不产生回执、不接通备用源、不定义分值表。
- **文档同步**：`docs/blueprint.md` §45.14（续节，含授权理解纠正与仓库职责/额度纠正；§45.13 与 §45.12 加纠正补记）、`docs/deployment.md` 第十四节接口入口唯一权威表（59-I 扩展同一入口 + 守卫）、核查报告决策记录第 15 项 / 分段表 59-I / 第六节续十一 / 授权与规则对齐补记 / 边界声明、`docs/self_learning/2026-12-29-fund-attitude-marker-coverage-attribution.md`；私仓 `ai-cloud-workstation` 同步跨仓资料汇总（仅资料回写，不宣称私仓运行或验收）。
- **边界**：未改评分公式/阈值/推荐逻辑、板块呼应是否加减分（仍只标注）、`core/fund_attitude.py::build_sector_net_map` 与 `classify_sector_flow_alignment`、`fund_flow_daily` 事实语义、U13 轮转与东财/新浪降级链、U19 回放 PIT 门禁与血缘、59-A/59-C/59-D/59-E/59-G/59-H 已上线输出契约、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未接通备用源、未部署、未启用新触发器、未 dispatch/rerun/cancel、未合并 #305。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；按**全部授权**继续推进，不再要求二次授权。59-B（含分值表设计）以真实 U19 上线后回执（三标记齐备、`evidence_caveats` 为空、上界 > 0、`decision_ready=True`）为**证据前提**（证据纪律，非授权门槛）；当前 U19 两标记仍 0 条、上界 0 条、caveats 非空，故不臆造分值表。段 60/61/62 不重编号，#305 转正前章号重编 §46。

---

## 2026-12-29｜第六十六段 20:58–21:10：有序成对降级链接线（FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001，段 59-H，蓝图§45.13）+ Owner 批准启用（as_of 2026-12-29T12:58:00Z；source_main_sha: 9226eee3）

- **触发与决策**：用户「继续，可以，授权」= 批准段 59-G 留下的**单独 Owner 决策项**"启用 THS 快照并接入同 taxonomy 个股行业归属适配器"，并延续合并授权。按断点续传回读 PROGRESS 第六十四段、核查报告决策记录/分段表与远端：main `9226eee3`（12:48:46Z）、PR #327 仍 Draft/Open/Unmerged/clean（HEAD `ae16b693`，精确 HEAD `unit-tests` 与 `Compare` 双 check SUCCESS）、runtime-data 仍 `638283b`（09:48:20Z）、`xiaoyi-scheduled-run` 自 09:48:06Z 起约 3 小时 10 分无 schedule 事件（当前 12:58Z）、三上线标记回执 0 条 → E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 判定延续，不 dispatch/rerun/cancel。按用户要求"遇问题查私有仓问题箱与成功案例"回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` / `FAILURE_INDEX.md` / `USER_GLOBAL_RULES.md`：`WRITE_NOW + LIVE_VERIFY_LATER + FALLBACK_ORDERED + NO_GLOBAL_BLOCK`（写入不依赖盘中验证/完整 CI、单源失败不全局阻断）、"不得把 provider smoke 降级误判为 Runner/token 故障、不得把空数据解释为 0 资金"、THS 即时 flow rank 因缺来源时间戳仍 unverified 且不得 relabel 为已验证东财日线、U13 东财优先新浪回退与 `tests/test_provider_failover.py` 成功案例。**授权边界**：批准启用备用源专项段 ≠ 批准默认切换生产源 ≠ 部署 ≠ 启用新触发器；§16.4 口径分层铁律与 E-54 三不仍生效。按 Owner 既有合并授权先收口 #327（Draft→Ready→merge，main → `72c608cec8d1f09310d3363f0613cffa360e426e`），再从新 main 起 `feat/fund-attitude-paired-fallback-20261229` 落地**段 59-H**（新规则 ID `FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001`），不整体顺延、不重编号段 60/61/62、不复用规则 ID、不改评分。
- **方向依据**：59-G 已把 U19 两处依赖绑成成对门禁并给出显式映射验证契约，但 `backup_provider_enabled` 恒 False、生产代码未接通备用源；此前连续多段为只读评估，自我学习箱明确记载"再造同构工具属原地打转"。按 `WRITE_NOW` 现在写入接线、不因真实端点尚未验证而暂停；按 `FALLBACK_ORDERED` 东财仍优先、THS 只在东财快照不可用时启用；按 `NO_GLOBAL_BLOCK` 单源失败只局部降级、不阻断复核主流程；按 `LIVE_VERIFY_LATER` 真实端点产出留待自然 schedule 回执验收，不在本段宣称已验收。不再新增独立只读观测器，扩展 59-G 同一入口。
- **实施（FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001）**：① `core/sector_flow_taxonomy.py` 新增 bounded `FALLBACK_STATUSES`（`fallback_applied` / `fallback_blocked_unverified_mapping` / `fallback_empty_snapshot` / `fallback_disabled` / `unknown`）；`exact_name_overlap` 只给"文本归一后字面相等"的可审计证据（`evidence_kind=normalized_label_equality_only`、`semantic_equivalence_claimed=False`），**不臆造板块名对照表**；② `build_paired_net_map` 单一语义层（纯函数、无网络/时钟/状态、不写盘）：复用 `providers.normalize_ths_snapshot_rows` 与 `fund_attitude.build_sector_net_map`，THS 板块只经**显式映射条目**或**精确同名交集**进入 net_map，键统一为 U19 查找 taxonomy（东财个股行业名），使两处依赖同口径相遇；未映射板块只报告 `unmapped_boards`，不猜、不合并重复目标、不改输入；③ 由 `resolve_paired_sector_context(snapshot_provider="ths", mapping_verified=...)` 做成对门禁，`mapping_verified` 仅由 `validate_mapping(...).valid` 或精确同名交集全覆盖推出；阻断即返回空 net_map 与 `fallback_blocked_unverified_mapping`，局部降级而非静默全 miss；每行保留 `vendor` / `flow_definition` / `pit_eligible=False` / `quality=partial` / `source_timestamp=missing`，`equivalence_to_eastmoney` 恒 False，恒 `score_formula_unchanged=True` / `flow_definition_layer_unchanged=True` / `promotion_approved=False` / `non_gate=True`；④ **U19 生产接线**：`default_params` 增 `sector_flow_fallback_provider="ths"` 与 `sector_flow_taxonomy_mapping={}`（缺省空、不臆造），新增 `_read_paired_fallback_net_map` 调用 `ths_sector_fund_flow_snapshot("industry")` 并委托上述单一语义层；触发条件同时要求 `replay is None`、东财快照不可用、fallback provider 为 ths、**Owner 提供非空显式映射**、默认配对未阻断；生效时 `sector_net_map` 由降级结果提供、`sector_flow_failure_category` 回到既有 `none`，证据不足或备用源失败保留东财失败类别（既有 bounded 类别），不新增 coverage 键、不改评分、不阻断复核主流程；⑤ `ci/sector_flow_taxonomy_validation.py` 扩展 `fallback_demo`（SIMULATION_ONLY，合成 THS 行/东财行业名/显式映射，调用真实 `build_paired_net_map` 与 `classify_sector_flow_alignment`），实证三态；`assessment` 增 `paired_fallback_wired=True` / `fallback_status_set`，决策卡仍恒不批准升格；零网络、无 `--probe`、默认不写盘；⑥ `tests/test_sector_flow_paired_fallback.py` 26 tests（含 U19 真实 `analyze()` 行为用例：东财失败+映射 → THS 调用一次、`sector_flow_resonant`；无映射 → 不发 THS 请求、`empty_net_map`；东财成功 → 不触发降级；评分不变）；⑦ `test-pre-layout.yml` paths 精确登记 1 个新测试文件，**paths 166**（core/ci/U19 本已登记）；⑧ 修复 59-G 静态守卫 `test_u19_guards_both_coupled_dependencies_with_one_gate` 的计数断言（新增第 3 处降级前置门禁，由 2 改 3 并注释），未放松守卫。
- **验证回执（分层）**：本地全量 **1138 tests OK**（1112 + 26）；preflight pass、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 166 paths。**工具实测（零网络）**：演练无证据 `fallback_blocked_unverified_mapping` / `sector_flow_unknown`（net_map 0 条）、显式映射 `fallback_applied` / `sector_flow_resonant`（投影 1 条、标注齐全）、精确同名交集同效且 `semantic_equivalence_claimed=False`；`paired_fallback_wired=True`、`fallback_status_set` bounded、决策卡恒不批准升格。层级：沙箱测试 / 静态映射验证 / 内存契约演练（SIMULATION_ONLY）/ 精确 HEAD CI / 自然 schedule / 生产验收互不冒充；**本段不宣称真实端点已验收**、不产生自然回执。
- **文档同步**：`docs/blueprint.md` §45.13（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节接口入口唯一权威表（59-H 接线 + `fallback_demo` + 共享单一源）、核查报告决策记录第 14 项 / 分段表新增 59-H / 第六节续十 / 边界声明、`docs/self_learning/2026-12-29-fund-attitude-paired-fallback.md`；私仓 `ai-cloud-workstation` 同步跨仓汇总。
- **边界**：未改评分公式/阈值/推荐逻辑、板块呼应是否加减分（仍只标注）、`core/fund_attitude.py::build_sector_net_map` 与 `classify_sector_flow_alignment`、`fund_flow_daily` 事实语义、U13 轮转与东财/新浪降级链、U19 回放 PIT 门禁与血缘、59-A/59-C/59-D/59-G 已上线输出契约、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；U19 默认快照源仍为东财、映射缺省时生产路径逐字不变且不发备用源请求；未部署、未启用新触发器、未 dispatch/rerun/cancel、未合并 #305。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；**首要检查点仍是 005 / 诊断字段 / `minute_live_requests` 上线后的自然 schedule 回执**，运行 `ci/fund_attitude_promotion_evidence.py` 拿含 `marker_absence` 形态归因的完整证据包；仅当 `consistency.decision_ready=True` 且 `evidence_caveats` 为空时才把 59-B（含分值表设计）提交 Owner 决策。**Owner 若要在生产实际启用 THS 备用数据**，仍需提供可审计的两侧真实板块名映射（或经覆盖率验证的精确同名证据）；本段不宣称真实端点已验收。段 60/61/62 不重编号，#305 转正前章号重编 §46。

- **并发主线回执（补记）**：首推 HEAD `4aebac7` 时 `mergeable_state=dirty` / compare `ahead 1 behind 4 diverged`、check-runs 与 PR runs 均 0：main 期间由另一线合入 PR #328（MULTI_AI_B_FIELDS_SCHEMA_001，main → `13757c9a`），并已占用"第六十五段"（其合并回执亦记载 PR #327 段 59-G 占第六十四段、按"不重编号已落地段"顺延为 65）。按同一契约把**本段顺延为第六十六段**（7 个自改文件段号统一改、不重编号已落地段），`merge origin/main` 仅 `PROGRESS.md` 冲突（取 main 版后前置本段）。合并后本地全量 **1138 tests OK**（1112 + 26）、preflight pass、drift=[]、YAML **166 paths**（含 main 新增 3 条多 AI 路径）。未 force-push、未重编号他人段落、未改 main 内容。

---
## 2026-12-29｜第六十五段 20:45–21:15：多AI参与系统更新迭代——B 类溯源字段 schema 落地（MULTI_AI_B_FIELDS_SCHEMA_001，蓝图§39.13）（as_of 2026-12-29T13:15:00Z；source_main_sha: 9bb4cd6）

- **触发与方向**：用户「继续」（Owner 授权延续），本轮明确改做**多AI参与系统更新迭代**（暂不做资金态度）。现状核查：main `9bb4cd6`；段 51 映射表（MULTI_AI_SCHEMA_MAPPING_001）把契约设计字段分 A/B/C 三类，B 类 10 字段「需 schema PR 新增」但未实现；开放 PR #324（Draft，段 59-F 板块 provider 矩阵）/ #322 / #305（U30）均为其他方向无冲突；私仓 `multi_ai_collab_selection_optimization_plan_20261229.md` 阶段 2「schema 落地」正对应本段。
- **实施（仅字段 schema，不改评分/调度/通知）**：① `core/multi_ai_pool.py` 新增 B 类 10 字段常量与唯一校验源 `validate_b_field`（枚举有限集；account_label ≤32 禁 @/敏感子串；as_of/collected_at 经 `datetime.fromisoformat` 真实解析；run_id/snapshot_id 短 ID ≤64 禁路径/URL）；extra key 白名单收窄为 reason/risk_note/consensus_units + B 类（未知 key 拒 `unsafe_extra_key`）；B 类 key 豁免 _reject_nested 的 account 子串检查（值仍校验）；幂等键不变、U08 仍拒。② `ci/multi_ai_pool_export.py` B_EXPORT_FIELDS 引用单一源，normalize_record 校验通过才导出。③ `ci/snapshot.py` MULTI_AI_SNAPSHOT_FIELDS 增 platform/data_mode（仅映射表约定两个进中转），非法值置 None。④ 映射表 docs/multi_ai_schema_mapping.md：已落地 10 字段 B→A（守卫测试要求白名单字段必须 A 类），account_alias 仍 B。⑤ `.github/workflows/test-pre-layout.yml` paths 精确登记新测试+改动文件。
- **测试**：`tests/test_multi_ai_b_fields_schema.py` 17 tests；全量 **1046 tests OK**（1029+17）；preflight pass；现有 6 个多AI相关测试文件全绿（零回归）。
- **边界**：未改任何单元代码、评分/阈值/加减分、调度/cron/Secret/Runner、通知、交易、U08、runtime-data、幂等键、历史 154 条记录；C 类字段仍不落池；未部署；PAT 仅本次 API/推送使用，未入仓库/日志。
- **待办（不本段）**：①emit 脚本传 provenance 启用新字段回填；②成员表状态列（P0-3）；③揭盲/后续表现流程（P1-2）；④同快照盲测字段基础已就位，独立性验证待后续段。
- **断点续传**：下轮「继续」先读本段与蓝图 §39.13；资金态度线 59-B 仍 blocked（chain_status=consistent_blocked，自然回执仍无，E-54 持续），不擅自升格。
- **合并回执（补记）**：PR #328（分支 feat/multi-ai-b-fields-schema-20261229，Draft→Ready→merge，merged_by liyinghui0002）。首推 HEAD `228669a` 时 mergeable_state=dirty：main 前进到 `72c608c`（PR #327 段 59-G 也占了“第六十四段”）→ 按“不重编号已落地段”顺延为**第六十五段**，7 个自改文件段号统一改；merge origin/main 仅 PROGRESS.md 冲突（取 main 版后前置本段）。合并后 HEAD `1367b30`；CI：unit-tests Run `162508475848` SUCCESS + Compare Run `162508474492` SUCCESS；mergeable_state clean；merge 方式 merge，合并后 main HEAD `a711be309389`，merged_at 2026-12-29T13:04:26Z。合并后全量 **1112 tests OK**（1095+17）、preflight pass。

## 2026-12-29｜第六十四段 20:46–21:00：THS 归一化 + taxonomy 映射 + 同口径个股行业归属（FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001，段 59-G，蓝图§45.12）+ Owner 批准专项段（as_of 2026-12-29T12:46:00Z；source_main_sha: 7285f74e）

- **触发与决策**：用户「可以」= 批准段 59-F 登记的**新增 Owner 决策项**："THS 归一化 + taxonomy 映射 + 同口径个股行业归属"专项段（上一轮明确说明涉及 U19 生产数据语义与 §16.4 口径分层、须单独授权）。按断点续传回读 PROGRESS 第六十三段、核查报告决策记录/分段表与远端：main `7285f74e`（12:43:47Z）、PR #324 仍 Draft/Open/Unmerged/clean（HEAD `294c1eef`，精确 HEAD `unit-tests` 与 `Compare` 双 check SUCCESS、`Pull request branch freshness` SUCCESS）、runtime-data 仍 `638283b`（09:48:20Z）、`xiaoyi-scheduled-run` 自 09:48:06Z 起约 2 小时 58 分无 schedule 事件（当前 12:46Z）、三上线标记回执 0 条 → E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 判定延续，不 dispatch/rerun/cancel。按用户要求"遇问题查私有仓问题箱与成功案例"回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` / `FAILURE_INDEX.md` / `USER_GLOBAL_RULES.md`：口径分层与"不得把历史/模拟数据身份直接映射为生产结论"、能力事实来源、`tests/test_provider_failover.py` 降级成功案例均与本段设计一致。**授权边界**：批准专项段 ≠ 批准启用备用源；段 59-A 的"不引入备用板块源"范围约束与 §16.4 口径分层铁律仍生效。按 Owner 既有合并授权先收口 #324（Draft→Ready→merge，main → `9226eee376f660a98196163604d74caa286bda95`），再从新 main 起 `feat/fund-attitude-sector-taxonomy-mapping-20261229` 落地**段 59-G**（新规则 ID `FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001`），不整体顺延、不重编号段 60/61/62、不复用规则 ID、不改评分。
- **方向依据**：59-F 得 `no_drop_in_replacement` 的根因是 U19 **成对耦合依赖**的 taxonomy 不一致：`normalize_ths_snapshot_rows` 只把 `net_amount` 投影为 `main_net_cny`（修键契约），修不了 `sector_net_map.get(sector_board)` 的板块名（东财个股行业名 vs THS 板块名）。THS 无个股行业归属适配器，故"同口径个股行业归属"以**成对绑定门禁 + 显式映射验证**落地，而不是静默混用两套 taxonomy，也不是臆造板块名对照表。
- **实施（FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001）**：① 新增 `core/sector_flow_taxonomy.py` 单一语义层（纯函数、无网络/时钟/状态、不写盘），复用 `core.sector_flow_providers.capability` 与 `core.fund_attitude.build_sector_net_map` 为唯一语义源，不重复能力表或状态机；② `normalize_sector_label` 只做文本归一（全角空格→空格、折叠空白、trim），**不做语义/同义词改写**；`validate_mapping` 接受显式提供的 dict / 键值对序列，去重、查一对多冲突、丢坏项并返回可审计条目，不内置任何板块名对照表；③ `verify_taxonomy_mapping` 用两侧真实板块名验证，输出 coverage、`mapped_boards`/`unmapped_ths_boards`/`unknown_lookup_targets` 与 bounded `MAPPING_VERDICTS`（`mapping_verified`/`partial_mapping`/`no_mapping`/`unverifiable`），仅全覆盖、无冲突、无未知目标且两侧非空才 `mapping_verified=True`；④ `resolve_paired_sector_context` 把 U19 两处依赖绑定为**成对门禁**，bounded `PAIRING_STATUSES`（`native_aligned`/`mapping_verified_pairing`/`taxonomy_mismatch`/`unknown`），仅换快照源一律 `taxonomy_mismatch` + `blocked=True`，明写禁止回落到另一套个股行业名造成静默全 miss，即使映射验证通过也恒 `backup_provider_enabled=False`；⑤ `project_mapped_net_map` 用真实 `build_sector_net_map` 建原生映射后仅经显式映射投影，未映射板块只报告不猜测、两个板块投同一键不合并，每行保留 `vendor`/`flow_definition`/`pit_eligible=False`/`quality=partial`，`equivalence_to_eastmoney` 恒 False；⑥ **U19 生产语义接入**：`units/u19_double_check.py` 以同一 `sector_pairing` 守卫两处东财调用，默认 eastmoney/eastmoney 为 `native_aligned`、既有生产路径逐字不变，阻断时仅用既有 bounded `unknown` 类别标注，不新增 coverage 键、不扩类别集合、不改评分；⑦ 新增 `ci/sector_flow_taxonomy_validation.py` 只读入口：`--mapping-file` 只接受显式映射，`--assume-mapping` 仅提供 SIMULATION_ONLY 合成情景，`contract_demo` 直接调用真实 `classify_sector_flow_alignment` 实证归一后仍全 miss、显式映射后才命中；bounded `assessment.status`（`mapping_not_defined`/`mapping_unverified`/`paired_binding_blocked`/`verified_not_enabled`/`unknown`）；零网络、无 `--probe`、默认 stdout 不写盘、显式 `--output` 才写；决策卡恒 `owner_decision_required=True`/`promotion_approved=False`/`backup_provider_enabled=False`/`score_formula_unchanged=True`/`flow_definition_layer_unchanged=True`/`non_gate=True`；建议明写 §16.4 / §1256 口径分层、E-54 三不与"启用备用源仍属单独 Owner 决策"；⑧ `tests/test_sector_flow_taxonomy_mapping.py` 26 tests（契约落地/单一语义源/U19 两处门禁/双白名单无新键、文本归一、映射冲突与坏项、全覆盖/部分/未知目标/不可验证、配对阻断与 59-F 门禁一致性、投影不猜不合并不改输入、工具默认状态/演练/情景/建议/CLI/无网络）；⑨ `test-pre-layout.yml` paths 精确登记 3 个新文件，**paths 162**（`units/u19_double_check.py` 本已登记）。
- **验证回执（分层）**：本地全量 **1095 tests OK**（1069 + 26）；preflight pass、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 162 paths。**工具实测（零网络）**：`assessment.status=mapping_not_defined`、`no_mapping`、coverage 0.0、`network_calls=0`；当前配对 `native_aligned`（blocked False）、仅换 THS 快照 `taxonomy_mismatch`（blocked True）；演练归一后 `sector_flow_unknown`（命中 False）→ `--assume-mapping` 情景 `sector_flow_resonant`（投影 1 条）、状态 `verified_not_enabled` 且 `simulation_only=True`、决策卡仍不批准。层级：沙箱测试 / 静态映射验证 / 内存契约演练（SIMULATION_ONLY）/ 精确 HEAD CI / 自然 schedule / 生产验收互不冒充；本工具**不产生**自然回执、**不接通**备用源。
- **文档同步**：`docs/blueprint.md` §45.12（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节接口入口唯一权威表（新只读入口 + 共享单一源 + U19 成对门禁说明）、核查报告决策记录第 13 项 / 分段表新增 59-G / 第六节续九 / 边界声明、`docs/self_learning/2026-12-29-fund-attitude-sector-taxonomy-mapping.md`；私仓 `ai-cloud-workstation` 同步跨仓汇总。
- **边界**：未改评分公式/阈值/推荐逻辑、板块呼应是否加减分（仍只标注）、`core/fund_attitude.py::build_sector_net_map` 与 `classify_sector_flow_alignment`、`fund_flow_daily` 事实语义、U13 轮转与东财/新浪降级链、U19 回放 PIT 门禁与血缘、59-A/59-C/59-D 已上线输出契约、coverage 键集合与双白名单、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；U19 默认快照源与个股行业归属仍均为东财、生产路径逐字不变；**未启用备用板块源、未臆造板块名对照表、未因映射验证情景而批准接线**；未 dispatch/rerun/cancel、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交（本轮 API 首次回读偶发超时返回空，重试以正确 `x-access-token:` 前缀解析后 200，未改动任何凭据）。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；**首要检查点仍是 005 / 诊断字段 / `minute_live_requests` 上线后的自然 schedule 回执**，运行 `ci/fund_attitude_promotion_evidence.py` 拿含 `marker_absence` 形态归因的完整证据包；仅当 `consistency.decision_ready=True` 且 `evidence_caveats` 为空时才把 59-B（含分值表设计）提交 Owner 决策。**仍待 Owner 单独决策**：是否启用 THS 快照并接入同 taxonomy 个股行业归属适配器（需可审计的两侧真实板块名映射与覆盖率证据）；本段默认 `mapping_verified=False`。段 60/61/62 不重编号，#305 转正前章号重编 §46。

---

## 2026-12-29｜第六十三段 20:35–20:50：板块资金流备用源替代性只读评估（FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001，段 59-F，蓝图§45.11）+ Owner 方向输入（as_of 2026-12-29T12:41:00Z；source_main_sha: 9bb4cd61）

- **触发与决策**：用户提出方向性意见「东财可以被腾讯替代啊，咱们还有很多接口，同花顺大智慧新浪等」。按断点续传回读 PROGRESS 第六十二段、核查报告决策记录/分段表与远端：main `9bb4cd61`（12:22:31Z）、PR #323 仍 Draft/Open/Unmerged/clean（HEAD `1c510da8d`）、runtime-data 仍 `638283b`（09:48:20Z）、最近 `xiaoyi-scheduled-run` schedule 仍 09:48:06Z（当前 12:41Z，约 2 小时 53 分无 schedule 事件）、三上线标记回执仍 0 条 → E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 判定延续，不 dispatch/rerun/cancel。按用户要求回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` / `TASK_SYSTEM_PROGRESS_BOARD.md`：记载腾讯旧 ff_ 资金端点已退役、东财 Push2 在 Hosted runner 因 IP 限流停用不应反复重试、THS/10jqka 资金流经 AKShare、大智慧官方 MCP 只读适配器在**另一仓**且需 `key`、U13 已有"东财优先、新浪回退"降级范式与 `tests/test_provider_failover.py` 成功案例。**Owner 输入按方向性建议处理，不擅自解释为"批准引入备用板块源"**：段 59-A 的"不引入备用板块源"范围约束与 §16.4 口径分层铁律仍生效，故本段只把替代性做成可机器判定的只读评估，不改 U19 生产调用、不启用备用源。
- **核查结论（决定本段方向）**：本仓**确有多条适配器**，但"有适配器"≠"可 drop-in 替换"。U19 有**两处同口径耦合的东财依赖**：`eastmoney_sector_fund_flow_snapshot("industry")` 产板块净额行，由 `core.fund_attitude.build_sector_net_map` 按字面契约 `board_name` + `main_net_cny` 读；`eastmoney_stock_industry_board(sym)` 产个股行业名，用于 `sector_net_map.get(sector_board)`。两者同属东财 taxonomy 与 `f62` 订单规模估算。腾讯只有 `tencent_quotes`（S-01 行情备用源，U14 全市场快照降级链已落地）与 `tencent_minute`，**无板块净额适配器**；同花顺 `ths_sector_fund_flow_snapshot`（AKShare 行业/概念、即时/3/5/10/20 日）是唯一已有板块当日净额快照的备用源，但 `net_amount`（非 `main_net_cny`）、`taxonomy=ths`、依赖 akshare 可选包、`pit_eligible=False` / `quality=partial`，且无个股行业归属适配器；新浪有板块名单与个股资金流但无板块当日净额快照、榜单单位/方法未验证；大智慧本仓未接入。只换前者会让 THS 板块名与东财个股行业名全 miss，表面"换源成功"、实际呼应全部降级 `sector_flow_unknown`。故 Owner 决定落地**段 59-F**（新规则 ID `FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001`）：把"能不能替、替了会坏在哪"变成可复现的只读证据；不整体顺延、不重编号段 60/61/62、不复用规则 ID、不改评分。
- **实施（FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001）**：① 新增 `core/sector_flow_providers.py` 单一语义层（纯函数、无网络/时钟/状态、不写盘）：`PROVIDERS`（5 源）× `CAPABILITIES`（板块当日净额 / 个股行业 taxonomy / 批量行情 / 分钟线 / 个股资金流历史）静态能力事实矩阵、`SECTOR_SNAPSHOT_CONTRACT_KEYS` 字面契约、`normalize_ths_snapshot_rows`（THS `net_amount` → `main_net_cny`，保留 `provider_taxonomy` / `flow_definition` / `pit_eligible` / `quality`，`normalized_for=assessment_only`，不两次换算单位、不改输入、坏行丢弃不补零）；② `assess_substitution` 输出 bounded `SUBSTITUTION_REASONS`（`incumbent` / `contract_incompatible` / `taxonomy_mismatch` / `optional_dependency` / `no_endpoint` / `retired_endpoint` / `requires_authorization` / `eligible_with_mapping`），taxonomy 对齐只在原生一致或 `mapping_verified=True`（须 Owner 批准的显式映射，本段不实现、不臆造）时成立，恒 `owner_decision_required=True` / `promotion_approved=False` / `non_gate=True`；③ 新增 `ci/sector_flow_provider_matrix.py` 只读入口：复用上述唯一语义源（不重实现状态机），`contract_demo` **直接调用真实** `build_sector_net_map` 做 SIMULATION_ONLY 内存演练（原生 THS 行 0 条 → 归一后 1 条），bounded `assessment.status`（`no_drop_in_replacement` / `eligible_with_mapping` / `unknown`）；`--assume-mapping-verified` 仅为内存情景假设（`simulation_only=True`），**零网络请求、无 `--probe`**，默认 stdout 不写盘、显式 `--output` 才写，决策卡恒 `backup_provider_enabled=False` / `taxonomy_mapping_defined=False` / `score_formula_unchanged=True` / `flow_definition_layer_unchanged=True` / `non_gate=True`；④ 建议明写腾讯仅行情层可替代、THS 归一不修 taxonomy、新浪/大智慧限制、口径分层铁律与 E-54 三不，并给出 Owner 决策项；⑤ `tests/test_sector_flow_provider_matrix.py` 25 tests（契约字面守卫、矩阵完整性、五源能力事实、归一/去重/不改输入/坏行、契约演练、taxonomy 门禁、原因码 bounded、默认与情景状态、决策卡恒不批准、E-54 与口径分层文案、CLI 默认不写盘/显式输出唯一写入/无网络助手）；⑥ `test-pre-layout.yml` paths 精确登记 3 个新文件，**paths 159**。
- **验证回执（分层）**：本地全量 **1069 tests OK**（1044 + 25）；preflight pass（`missing_files=[]` / `missing_rule_markers=[]`）、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 159 paths。**工具实测（零网络）**：`assessment.status=no_drop_in_replacement`、`drop_in_replacement=False`、`network_calls=0`；五源原因码 `incumbent` / `no_endpoint` / `taxonomy_mismatch` / `no_endpoint` / `requires_authorization`；契约演练 0 → 1 条；`--assume-mapping-verified` 得 `eligible_with_mapping` 且 `simulation_only=True`、决策卡仍不批准。层级：沙箱测试 / 静态能力评估 / 内存契约演练（SIMULATION_ONLY）/ 精确 HEAD CI / 自然 schedule / 生产验收互不冒充；本工具**不产生**自然回执、**不接通**备用源。
- **文档同步**：`docs/blueprint.md` §45.11（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节接口入口唯一权威表（新只读入口 + 共享单一源）、核查报告决策记录第 12 项 / 分段表新增 59-F / 第六节续八 / 边界声明、`docs/self_learning/2026-12-29-fund-attitude-sector-provider-matrix.md`；私仓 `ai-cloud-workstation` 同步跨仓汇总。
- **边界**：未改任何单元代码、U19 双东财调用、`core/fund_attitude.py::build_sector_net_map`、评分公式/阈值/推荐逻辑、板块呼应是否加减分（仍只标注）、59-A/59-C/59-D 已上线输出契约、`fund_flow_daily` 事实语义、U13 轮转与东财/新浪降级链、U19 回放 PIT 门禁与血缘、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未新增 coverage 键（故无需双白名单登记）、**未引入备用板块源**、未 dispatch/rerun/cancel、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交（本轮 API 回读曾因凭据格式 `x-access-token:` 前缀导致 401，已按冒号后 PAT 正确解析，未改动任何凭据）。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；**首要检查点仍是 005 / 诊断字段 / `minute_live_requests` 上线后的自然 schedule 回执**，运行 `ci/fund_attitude_promotion_evidence.py` 拿完整证据包（含 `marker_absence` 形态归因）；仅当 `consistency.decision_ready=True` 且 `evidence_caveats` 为空时才把 59-B（含分值表设计）提交 Owner 决策。**新增 Owner 决策项**：是否批准"THS 归一化 + taxonomy 映射 + 同口径个股行业归属"专项段（涉及 U19 生产数据语义与口径分层，须单独授权）；未批准前板块快照源仍按 G2 只读诊断与 E-54 治理处置。段 60/61/62 不重编号，#305 转正前章号重编 §46。

---

## 2026-12-29｜第六十二段 20:22–20:35：§42.5 上线标记法假阴性收口（FUND_ATTITUDE_PROMOTION_MARKER_ROBUSTNESS_001，段 59-E，蓝图§45.10）+ Owner 决策（as_of 2026-12-29T12:22:00Z；source_main_sha: 9bb4cd61）

- **触发与决策**：用户「继续」（Owner 授权延续）。按断点续传回读 PROGRESS 第六十一段、核查报告决策记录/分段表与远端：main `2f91af26`、PR #321 仍 Draft/Open/clean、精确 HEAD `6d2e186a7` 双 check SUCCESS（Run `52518919088` unit-tests、Compare `162483079180`）+ Freshness `52518919202` SUCCESS → **Owner 批准 #321 Draft→Ready→merge**（main → `9bb4cd61e27d14754d953a397377770d55b5fe8e`），证据链收口层上线；不部署、不新启用触发器。
- **首要检查点结论**：`runtime-data` 最新仍 `638283b`（09:48:20Z），窗口内仅 2 个 `ci_intraday_*` 回执，三个上线标记字段回执 **0 条**；`xiaoyi-scheduled-run` 最后一次 schedule 仍 09:48:06Z，其后 **2 小时 34 分无任何 schedule 事件**（当前 12:22Z），`xiaoyi-market-calendar-watch` 最后 10:18:59Z。延续 E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 已登记调度通道风险判定，非代码故障，不 dispatch/rerun/cancel，不擅自配置外部触发器。
- **方向（治理核查 + 契约一致性演练，不改评分）**：先做全链路治理核查确认无漂移——deployment 第十四节已登记 5 个资金态度只读工具、blueprint §45.1–§45.9 续节连续且未占 #305 预留 §46、workflow 155 paths 覆盖全部 5 个 ci 脚本与对应测试、`governance_summary.py` / `snapshot.py` 双白名单 10 个资金态度标量键完全一致。随后核查**上线标记法的健壮性**，发现真实缺口：59-A 以"三上线标记键齐全"判定上线后自然回执，但 U19 在"池中无初筛结果可复核"时早退返回 `status="skipped"`、`coverage={"targets": 0}`，U13 亦有降级路径——**上线后真实回执同样可能不含任何标记键**；此时 59-A 无条件返回 `blocked_pre_merge_receipts` 并断言"属合入前的历史回执"，59-D 判 `consistent_blocked` 且 `inconsistencies=[]`，建议仍写"等待自然 schedule 触发"，把已到达的上线后回执误归因为调度通道缺失。合成回执实证（SIMULATION_ONLY，仅 /tmp）复现：skipped 形态 → 59-A `blocked_pre_merge_receipts`、59-D `consistent_blocked`/无矛盾/无歧义提示。故 Owner 决定落地**段 59-E**（新规则 ID `FUND_ATTITUDE_PROMOTION_MARKER_ROBUSTNESS_001`）：在 59-D 收口层增补**标记缺失形态归因**，不改 59-A / 59-C 已上线输出契约、不新增第四个独立观测器、不改评分、不整体顺延或重编号段 60/61/62。
- **实施（FUND_ATTITUDE_PROMOTION_MARKER_ROBUSTNESS_001）**：① `ci/fund_attitude_promotion_evidence.py` 新增 `marker_absence_analysis(receipts, markers)`：复用 `unit_health_dashboard.load_receipts` 唯一回执源与 59-A 报告内 `checks.markers` 的标记判定结果（不重实现状态机、不新增 coverage 键、不依赖外部时钟或 GitHub API），按回执自身 `status` 与 coverage 键集合做纯内容归因；② bounded `MARKER_ABSENCE_CLASSES` 四类——`markers_present`（标记齐全）、`pre_merge_shape`（U19/U13 含 003 时代键且缺 005/诊断/PIT 标记，可安全断言合入前）、`degraded_or_skipped_shape`（早退/降级/极简 coverage，**不得断言合入前**）、`ambiguous`（归因证据不足）；`asserts_pre_merge` 仅 `pre_merge_shape` 为真；③ 新增 `consistency.evidence_caveats`（bounded `EVIDENCE_CAVEATS`：`marker_absence_degraded_or_skipped` / `marker_absence_ambiguous`）与 `marker_absence_classification`，`decision_ready` 增列"evidence_caveats 为空"条件；④ `recommendations` 对 degraded 形态明确写出"59-A 在此属上线标记法**假阴性**，不能据此断言为合入前历史回执、也不能继续归因于调度通道缺失，须人工核对 run_id 与自然 schedule 产物"，并在 caveats 非空时停用"等待自然 schedule 触发"的推断（仍保留 E-54 不 dispatch/rerun/cancel）；⑤ `markdown_report` 增列形态与证据不足项；⑥ 决策卡恒 `owner_decision_required=True` / `promotion_approved=False` / `score_delta_table_defined=False` / `non_gate=True`；⑦ 新增 `tests/test_fund_attitude_marker_robustness.py` 15 tests（真实 003 形态安全归因、skipped 假阴性暴露、仅 U13 降级、空/非 dict coverage、歧义形态不武断、标记齐全无 caveat、caveat 即使其他条件成立仍阻断 decision_ready、条件清单含 caveats、59-A/59-C 输出契约不变、单一语义源与回执源复用、双白名单无新键、E-54 治理与无等待推断、markdown 显示、CLI 默认不写盘、演练不落库）；⑧ `test-pre-layout.yml` paths 精确登记 1 个新测试文件（ci 脚本与 59-D 测试本已登记），**paths 156**。
- **验证回执（分层）**：本地全量 **1044 tests OK**（1029 + 15）；preflight pass（`missing_files=[]` / `missing_rule_markers=[]`）、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 156 paths。**形态矩阵实证**（真实回执静态只读 + 合成回执 SIMULATION_ONLY）：真实 003 回执 `pre_merge_shape`/caveats []/`consistent_blocked`/上界 0；skipped 形态 `degraded_or_skipped_shape`/caveat/`consistent_blocked`/上界 0；上线后完整形态 `markers_present`/`consistent_ready`/上界 8/decision_ready True；歧义形态 `ambiguous`/caveat/ready False。层级：沙箱测试 / 静态只读回执观测 / 内存合成演练 / 精确 HEAD CI / 自然 schedule / 生产验收互不冒充；本工具**不产生**自然回执。
- **文档同步**：`docs/blueprint.md` §45.10（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节接口入口唯一权威表、核查报告决策记录第 11 项 / 分段表新增 59-E / 顺延记录 / 第六节续七 / 边界声明、`docs/self_learning/2026-12-29-fund-attitude-marker-robustness.md`；私仓 `ai-cloud-workstation` 同步跨仓汇总。
- **边界**：未改任何单元代码、评分公式/阈值/推荐逻辑、五态资金态度与 U19 加减分、板块呼应是否加减分（仍只标注）、`core/fund_attitude.py` 四态判定、`fund_flow_daily` 事实语义、U13 轮转、U19 回放 PIT 门禁与血缘、59-A/59-C 已上线输出契约（59-D 收口层仅增量字段，既有字段语义不变）、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未新增 coverage 键（故无需双白名单登记）、未引入备用板块源、未 dispatch/rerun/cancel、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；**首要检查点仍是 005 / 诊断字段 / `minute_live_requests` 上线后的自然 schedule 回执**，运行 `ci/fund_attitude_promotion_evidence.py` 一次拿完整证据包（现含 `marker_absence` 形态归因）；仅当 `consistency.decision_ready=True` 且 `evidence_caveats` 为空时才把 59-B（含分值表设计）提交 Owner 决策；若出现 `degraded_or_skipped_shape` 须先核对 run_id 与自然 schedule 产物，不得误归因于调度通道。段 60/61/62 不重编号，#305 转正前章号重编 §46。

---

## 2026-12-29｜第六十一段 20:10–20:20：§42.5 升格证据链一致性收口（FUND_ATTITUDE_PROMOTION_EVIDENCE_001，段 59-D，蓝图§45.9）+ Owner 决策（as_of 2026-12-29T12:13:00Z；source_main_sha: 2f91af26）

- **触发与决策**：用户「继续」（Owner 授权延续）。按断点续传回读 PROGRESS 第六十段、核查报告决策记录/分段表与远端：main `6e056d9c`、PR #320 仍 Draft/Open/clean、精确 HEAD `10f052a65` 双 check SUCCESS（Run `52516715764` unit-tests、Compare `162475652845`）+ Freshness Run `52516715471` SUCCESS → **Owner 批准 #320 Draft→Ready→merge**（main → `2f91af26952be38f61dd7116bdec16f1c5d9b83e`），使影响上界观测工具上线；不部署、不新启用触发器。
- **首要检查点结论**：`runtime-data` 最新仍 `638283b`（09:48:20Z），窗口内仅 2 个 `ci_intraday_*` 回执，三个上线标记字段回执 **0 条**；`xiaoyi-scheduled-run` 最后一次 schedule 仍为 09:48:06Z，其后 **2 小时 25 分无任何 schedule 事件**（当前 12:13Z），`xiaoyi-market-calendar-watch` 最后 10:18:59Z。按用户要求"遇问题查私有仓问题箱与成功案例"回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` 与主仓 `ERRORS.md` E-54 原文：12-23 全日计划时点大面积丢失、watchdog 亦被丢弃、根因 `probable` GitHub 平台 schedule 投递丢失且 `ROOT_CAUSE_UNKNOWN`、治理已把 watchdog 加密为 `7,27,47 * * * 1-5` 而"外部触发器方案需用户另行授权配置"；`docs/self_learning/2026-12-29-schedule-gap-now.md` 记载实时"应跑未跑"只读视图。故判定仍为 **E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 同类调度通道风险而非代码故障**，不 dispatch/rerun/cancel，59-B 与段 61 先决条件仍不满足。
- **方向（证据链收口，不改评分）**：不再新增第三个独立观测器，改对已上线的 59-A/59-C 做**端到端一致性演练**。用合成回执（SIMULATION_ONLY，仅 /tmp）两形态发现真实缺口：① 上线后形态 → 59-A `eligible_for_owner_review`、59-C `impact_estimable`（上界 8 条），一致；② **"历史回执但数字好看"形态**（三上线标记缺失、但快照可用/五态 partial/呼应标注 8 条）→ 59-A `blocked_pre_merge_receipts`，59-C 却仍 `impact_estimable` 且上界 8 条——**59-C 的 `impact.status` 与 59-A 门槛未联动**，`readiness_cross_check` 只是注解，单独看影响报告易误读为"8 条复核可拿新加减分"，而该上界根本不能证明上线后运行效果。另发现 59-A 允许 float 标注、59-C 只收整数的降级差异会造出反向矛盾。故 Owner 决定落地**段 59-D**（新规则 ID `FUND_ATTITUDE_PROMOTION_EVIDENCE_001`）：单一只读证据包入口把两者收口、显式暴露矛盾态；**不修改已上线 59-A/59-C 的输出契约**（避免回归与文档漂移），不整体顺延、不重编号段 60/61/62、不复用规则 ID。至此 59-A（门槛）→ 59-C（影响上界）→ 59-D（一致性收口）→ 59-B（决策与实施）成链。
- **实施（FUND_ATTITUDE_PROMOTION_EVIDENCE_001）**：① 新增 `ci/fund_attitude_promotion_evidence.py`：复用 `build_readiness_report` / `build_impact_report` 为唯一语义源（不重实现状态机、不新增 coverage 键），一次调用内嵌两份**完整**报告，Owner 不必再跑两个工具比对；② 新增 `consistency` 块：bounded `chain_status`（no_data / consistent_ready / consistent_blocked / inconsistent）+ `inconsistencies` 码集（source_mismatch、cross_check_mismatch、`impact_estimable_but_review_blocked`、`review_eligible_but_impact_blocked`），把"影响可估计但审阅被阻塞"变成机器可见；③ `decision_ready` 仅在无矛盾 + `eligible_for_owner_review` + `impact_estimable` + 上界 > 0 时为真，并列出四项条件；④ `owner_decision_card` 恒 `owner_decision_required=True`、`promotion_approved=False`、`score_delta_table_defined=False`、`non_gate=True`，建议显式写入 E-54 治理；⑤ 默认 stdout 不写盘，仅显式 `--output` 写本地报告，`--format json|markdown`；⑥ 测试 `tests/test_fund_attitude_promotion_evidence.py` 16 tests（真实 003 回执形态 consistent_blocked、上线后演练 consistent_ready、历史数字好看暴露矛盾、float 标注反向矛盾、决策卡恒不批准、状态集 bounded、单一语义源 patch 计数、完整报告内嵌、source/cross_check 人为篡改检测、双白名单静态守卫、E-54 治理、演练只写临时目录、CLI 默认不写盘）；⑦ `test-pre-layout.yml` paths 精确登记 2 个新文件。
- **验证回执（分层）**：本地全量 **1029 tests OK**（1013 + 16）；preflight pass、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 155 paths。**真实 runtime-data 历史回执静态实证**：`receipts_scanned=11`、`chain_status=consistent_blocked`、`inconsistencies=[]`、readiness `blocked_pre_merge_receipts`、impact `snapshot_unavailable`、上界 **0 条**、`decision_ready=False`。**合成演练对照**：A 上线后形态 `consistent_ready`/上界 8/ready True；B 历史数字好看 `inconsistent`/码 `impact_estimable_but_review_blocked`/上界 8/ready **False**（矛盾被收口层拦截）。层级：沙箱测试 / 静态只读回执观测 / 内存合成演练（SIMULATION_ONLY）/ 精确 HEAD CI / 自然 schedule / 生产验收互不冒充；本工具**不产生**自然回执。
- **文档同步**：`docs/blueprint.md` §45.9（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节接口入口唯一权威表、核查报告决策记录第 10 项 / 分段表新增 59-D / 第六节续六、`docs/self_learning/2026-12-29-fund-attitude-promotion-evidence.md`；私仓 `ai-cloud-workstation` 同步跨仓汇总。
- **边界**：未改任何单元代码、评分公式/阈值/推荐逻辑、五态资金态度与 U19 加减分、板块呼应是否加减分（仍只标注）、`core/fund_attitude.py` 四态判定、`fund_flow_daily` 事实语义、U13 轮转、U19 回放 PIT 门禁与血缘、59-A/59-C 已上线工具输出契约、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未新增 coverage 键（故无需双白名单登记）、未引入备用板块源、未 dispatch/rerun/cancel、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；**首要检查点仍是 005 / 诊断字段 / `minute_live_requests` 上线后的自然 schedule 回执**，可直接运行 `ci/fund_attitude_promotion_evidence.py` 一次拿到完整证据包（内嵌 59-A/59-C 报告）；仅当 `consistency.decision_ready=True`（链 `consistent_ready`）时才把 59-B（呼应升格加减分，含分值表设计）提交 Owner 决策，段 61 概念板块另需 G2 快照源恢复。共享文件写入前回读远端 Blob SHA 与开放 PR 清单，#305 转正前章号重编 §46。

---

## 2026-12-29｜第六十段 19:57–20:10：§42.5 呼应升格影响上界只读观测（FUND_ATTITUDE_PROMOTION_IMPACT_001，段 59-C，蓝图§45.8）+ Owner 决策（as_of 2026-12-29T12:00:00Z；source_main_sha: 6e056d9c）

- **触发与决策**：用户「继续」（Owner 授权延续）。按断点续传回读 PROGRESS 第五十九段、核查报告决策记录/分段表与远端：main `e727345`、PR #319 仍 Draft/Open/clean、精确 HEAD `2a38de719` 双 check SUCCESS（Run `52514849020` unit-tests、Compare `162469356892`）+ Freshness Run `52514849024` SUCCESS → **Owner 批准 #319 Draft→Ready→merge**（main → `6e056d9cc2af5bf9db1a9d76f6fac7e4fa60b683`），使就绪度观测工具上线；不部署、不新启用触发器。
- **首要检查点结论**：`runtime-data` 最新仍 `638283b`（09:48:20Z），窗口内仅 2 个 `ci_intraday_*` 回执，三个上线标记字段回执 **0 条**；`xiaoyi-scheduled-run` 最后一次 schedule 仍为 09:48:06Z，其后 **2 小时 9 分无任何 schedule 事件**（当前 11:57Z），`xiaoyi-market-calendar-watch` 最后 10:18:59Z → E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 同类调度通道风险持续，判为**非代码故障**，不 dispatch/rerun/cancel；59-B 升格、61 概念板块的先决条件仍不满足。
- **方向（59 链条补齐，不改评分）**：59-A 只回答"能否提交 Owner 审阅"，尚未回答 Owner 真正需要的"**若现在批准升格，最多影响多少条 U19 复核**"。核查现有测试与工具（`test_fund_attitude.py` 五态/加减分/呼应标注守卫、`unit_fact_dependency_audit`、`governance_manifest`、59-A 就绪度）确认无"影响面上界"层，故 Owner 决定为 59-B 补**只读量化前置段 59-C**（新规则 ID `FUND_ATTITUDE_PROMOTION_IMPACT_001`），不整体顺延、不重编号段 60/61/62、不复用规则 ID；**不改评分公式、不定义分值表、不启用升格**。至此 59-A（门槛）→ 59-C（影响上界）→ 59-B（决策与实施）构成完整证据链。
- **实施（FUND_ATTITUDE_PROMOTION_IMPACT_001）**：① 新增 `ci/fund_attitude_promotion_impact.py`：复用 `load_receipts` 单一回执源、`fund_attitude_coverage_audit` 的 `summarize_u19`/`gap_status` 单一覆盖语义源，并**直接调用 59-A 的 `readiness_status` 做 `readiness_cross_check`**（不重复实现状态机）；② 以 U19 `sector_alignment_annotated`（非 `SECTOR_FLOW_UNKNOWN` 的条目数，§42 契约）为**升格后可能受影响复核条数的上界**——公开回执不区分 resonant/counter/mixed，故只给上界、不推断各态条数或分值；③ 有序 `blocking_reasons`（snapshot_unavailable / all_insufficient / no_alignment_annotation）与 bounded `impact.status`（no_data / snapshot_unavailable / all_insufficient / no_alignment_annotation / impact_estimable）；④ `--assume-aligned N` 为纯内存 `SIMULATION_ONLY` 情景推演，恒不改变观测状态、不写回执、不计算分数变动；⑤ `score_delta_table_defined` 恒 False（分值表未经 Owner 决策，不臆造）、`score_formula_unchanged` 恒 True、`promotion_approved` 恒 False、`owner_decision_required` 恒 True、`non_gate` 恒 True；⑥ 建议显式写入 E-54 治理；⑦ 默认 stdout 不写盘，仅显式 `--output` 写本地报告；⑧ 测试 `tests/test_fund_attitude_promotion_impact.py` 18 tests（真实 003 回执形态、阻塞原因优先级、上界只给总数、ready 交叉核对、布尔/负数/非整数降级、两读键双白名单守卫、恒不批准、情景推演隔离、CLI 默认不写盘）；⑨ `test-pre-layout.yml` paths 精确登记 2 个新文件。
- **验证回执（分层）**：本地全量 **1013 tests OK**（995 + 18）；preflight pass、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 153 paths。**真实 runtime-data 历史回执静态实证**：`receipts_scanned=11`、`impact.status=snapshot_unavailable`、`readiness_cross_check=blocked_pre_merge_receipts`、影响上界 **0 条**、阻塞原因三项齐、分值表未定义；结论"即使现在批准升格也无任何复核条目会拿到新加减分，属空跑"，为 59-B 继续挂起提供**量化依据**而非印象。`--assume-aligned 8` 情景推演得 `SIMULATION_ONLY` 上界 8 条且观测状态不变。层级：沙箱测试 / 静态只读回执观测 / 内存情景推演 / 精确 HEAD CI / 自然 schedule / 生产验收互不冒充；本工具**不产生**自然回执。
- **文档同步**：`docs/blueprint.md` §45.8（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节接口入口唯一权威表、核查报告决策记录第 9 项 / 分段表新增 59-C / 第六节续五、`docs/self_learning/2026-12-29-fund-attitude-promotion-impact.md`；私仓 `ai-cloud-workstation` 同步跨仓汇总。
- **边界**：未改任何单元代码、评分公式/阈值/推荐逻辑、五态资金态度与 U19 加减分、板块呼应是否加减分（仍只标注）、`core/fund_attitude.py` 四态判定、`fund_flow_daily` 事实语义、U13 轮转、U19 回放 PIT 门禁与血缘、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未新增 coverage 键（故无需双白名单登记）、未引入备用板块源、未 dispatch/rerun/cancel、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；**首要检查点仍是 005 / 诊断字段 / `minute_live_requests` 上线后的自然 schedule 回执**，可依次运行 `fund_attitude_promotion_readiness.py`（门槛）与 `fund_attitude_promotion_impact.py`（影响上界）；仅当就绪度 `eligible_for_owner_review` 且影响上界 > 0 时，才把 59-B（呼应升格加减分，含分值表设计）提交 Owner 决策，段 61 概念板块另需 G2 快照源恢复。共享文件写入前回读远端 Blob SHA 与开放 PR 清单，#305 转正前章号重编 §46。

---

## 2026-12-29｜第五十九段 19:44–19:55：§42.5 呼应升格就绪度只读观测（FUND_ATTITUDE_PROMOTION_READINESS_001，段 59-A，蓝图§45.7）+ Owner 决策（as_of 2026-12-29T11:50:00Z；source_main_sha: e727345f）

- **触发与决策**：用户「继续」（Owner 授权延续）。按断点续传回读 PROGRESS 第五十八段、核查报告决策记录/分段表与远端：#318 仍 Draft/Open/clean、精确 HEAD `882c2462` 双 check SUCCESS（Run `52511996211` unit-tests、Run `52511996169` Compare）→ **Owner 批准 #318 Draft→Ready→merge**（main `6f741bb` → `e727345f7276072b729428fb18372ec1b4d991a3`），使 `minute_live_requests` 进入自然调度产物；不部署、不新启用触发器。
- **首要检查点结论（决定本段方向）**：`runtime-data` 最新仍 `638283b`（09:48:20Z），窗口内仅 2 个 `ci_intraday_*` 回执，含 `fund_flow_priority_targets` / `sector_flow_failure_category` / `minute_live_requests` 的回执 **0 条**；`xiaoyi-scheduled-run` 最后一次 schedule 仍为 `52494496985`（09:48:06Z），其后近 2 小时**无任何 schedule 事件**（`xiaoyi-market-calendar-watch` 最后 10:18:59Z），当前 11:49Z → 合并后自然调度产物缺失已不仅是"触发点未到"，更符合 E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 的"GitHub schedule 事件延迟/丢失"已登记风险；判为**调度通道风险而非代码故障**，不得 dispatch/rerun/cancel 绕过。并发活动核查：11:42–11:45Z 的密集 `pull_request` 事件全部来自另一席位的 `feat/u30-cross-board-p0-prototype-20261229-r2`（#317），与本线无关。
- **方向（不整体顺延）**：段 59（呼应升格加减分）明文的先决条件是"先看上线后自然 schedule 回执"，仍不满足；段 61 概念板块仍受 G2 快照源 `provider_transport`/HTTP 502 阻塞。为避免第三次整体顺延、同时让段 59 真正开工，Owner 决定把**段 59 拆为 59-A / 59-B**：本段落地 59-A「把升格先决条件变成可机器判定的只读就绪度观测」，59-B「呼应升格加减分」保持原位、规则 ID `FUND_ATTITUDE_006` 不变、仍待回执与 Owner 决策；段 60/61/62 不重编号、不复用规则 ID。
- **实施（FUND_ATTITUDE_PROMOTION_READINESS_001）**：① 新增 `ci/fund_attitude_promotion_readiness.py`：复用 `unit_health_dashboard.load_receipts` 单一回执加载源与 `fund_attitude_coverage_audit` 的 `summarize_u19`/`summarize_u13`/`gap_status` 单一覆盖语义源；② **上线标记法**（本段核心）：把 `fund_flow_priority_targets`（005/#314）、`sector_flow_failure_category`（诊断/#316）、`minute_live_requests`（PIT/#318）三个仅合入后才可能出现的 coverage 标量键当作版本标记，判定最新 U19/U13 回执是否为"上线后自然 schedule 产物"——无需外部时钟、合入时间戳或 GitHub API，也不回溯改写历史回执；③ 有序先决条件输出 bounded `readiness.status`（no_data / blocked_pre_merge_receipts / blocked_all_insufficient / blocked_no_sector_evidence / eligible_for_owner_review / unknown）：上线后回执 → 五态脱离全 insufficient → 快照可用 + 失败分类 none + 呼应标注 > 0 → **仅"可供 Owner 审阅"**；`owner_decision_required` 恒 True、`promotion_approved` 恒 False、`non_gate` 恒 True，状态集不含任何 approved/promote 字样，绝不冒充批准或生产门禁；④ 建议显式写入 E-54 治理"不 dispatch、不 rerun、不 cancel"；⑤ 默认 stdout 不写盘，仅显式 `--output` 写本地报告，`--format json|markdown`；⑥ 测试 `tests/test_fund_attitude_promotion_readiness.py` 19 tests（真实 003 回执形态复现、逐标记必填、五态/板块证据各阻塞态、布尔标注不算证据、状态集 bounded、单一语义源复用、三键双白名单静态守卫 + 两 sanitizer 保留、坏 JSON/非 dict coverage 容错、最新回执优先、调度绕过禁令、CLI 默认不写盘）；⑦ `test-pre-layout.yml` paths 精确登记 2 个新文件。
- **验证回执（分层）**：本地新测试 19 tests OK；**真实 runtime-data 历史回执静态实证**（`ci_intraday_20261229_172433_756552_52490623668.json`，`--days 3650`）：`receipts_scanned=11`、`readiness.status=blocked_pre_merge_receipts`、三个标记全缺、`attitude_gap_status=all_insufficient`、`insufficient_ratio=1.0`、板块 `snapshot_available=false`/`annotated=0`，建议按 E-54 等待自然 schedule。层级：沙箱测试 / 静态只读回执观测 / 精确 HEAD CI / 自然 schedule / 生产验收互不冒充；本工具本身**不产生**自然回执。
- **文档同步**：`docs/blueprint.md` §45.7（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节接口入口唯一权威表、核查报告决策记录第 8 项 / 分段表 59-A/59-B 拆分 / 第六节续四、`docs/self_learning/2026-12-29-fund-attitude-promotion-readiness.md`；私仓 `ai-cloud-workstation` 同步跨仓汇总。
- **边界**：未改任何单元评分/阈值/推荐逻辑、五态资金态度与加减分、板块呼应是否加减分（仍只标注）、`fund_flow_daily` 事实语义、U13 采集与轮转、U19 回放 PIT 门禁与 source_ids、`core/sector_fund_flow.py`、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未新增 coverage 键（故无需双白名单登记）、未引入备用板块源、未 dispatch/rerun/cancel、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；**首要检查点仍是 005 / 诊断字段 / `minute_live_requests` 上线后的自然 schedule 回执**，并可直接运行 `python3 ci/fund_attitude_promotion_readiness.py --logs-dir <runtime-data/data/logs>` 得到 `readiness.status`；仅当 `eligible_for_owner_review` 时才把 59-B（呼应升格加减分）提交 Owner 决策，段 61 概念板块另需 G2 快照源恢复。共享文件写入前回读远端 Blob SHA 与开放 PR 清单，#305 转正前章号重编 §46。

---

## 2026-12-29｜第五十八段 19:26–19:35：U19 回放 PIT 时序修复（U19_REPLAY_PIT_001，蓝图§45.6）+ Owner 决策（as_of 2026-12-29T11:30:00Z；source_main_sha: 6f741bb）

- **触发与决策**：用户「继续」（Owner 授权延续）。按断点续传回读 main `c8df04cb`、PR #316（Draft/Open/clean、精确 HEAD `c00728c0` 双 check SUCCESS）、开放 PR 清单与核查报告决策记录/分段表；**Owner 批准 #316 由 Draft→Ready→merge**（main → `6f741bb22e4e7b4d17cf7226c2e03e996b0ecdbc`），让诊断字段进入自然调度产物，不部署、不新启用触发器。
- **首要检查点结论（决定本段方向）**：`runtime-data` 最新仍 `638283b`（09:48:20Z），含 `fund_flow_priority_targets` / `sector_flow_failure_category` 的回执 **0 条**。查 schedule 事件：最近 `xiaoyi-scheduled-run` 为 `52494496985`（09:48:06Z，正是最后一次 runtime snapshot），其后仅 `xiaoyi-market-calendar-watch`（10:18:59Z）；当前 11:28Z，而 005 合入在 11:12Z、诊断段合入在 11:28Z → **合并后的首个 watchdog 触发点尚未到达，且历史上已留档 "GitHub schedule 事件可能延迟/丢失"（E-54 同类，SCHEDULE_EVENT_NOT_OBSERVED）**，故"无新回执"不能判定为代码故障，也不得靠 dispatch/rerun 绕过调度限制。原段 58（呼应升格）明文须先看上线后真实回执、段 60（概念板块）须先解决 G2 快照可用性，均缺先决条件；按"先决条件优先 + 可确定性验证"把**独立小修升格为正规段 58：U19 回放时序 PIT 修复**，原 58–61 顺延为 59–62。
- **实施（U19_REPLAY_PIT_001）**：修复 `docs/self_learning/2026-12-29-sector-flow-alignment.md` 困难三留档的既有违规——`units/u19_double_check.py` 中 `tencent_minute` 在 replay 下仍无条件实时调用（拿到"现在"分时、引入未来数据）。① 分时请求置于 `if replay is None` 门禁内，回放时 `ticks=[]`、`half_day_rising=None`；② `source_ids` 改为真实血缘：仅实时模式追加 `tencent_minute` 与 `eastmoney_sector_flow`，回放不再谎报未消费源；③ coverage 新增标量键 `minute_live_requests`（本次实时分时请求数，回放恒 0），`ci/governance_summary.py` SAFE_COVERAGE_FIELDS 与 `ci/snapshot.py` `_safe_ci_coverage` **双白名单同段登记**；④ 测试：`tests/test_u19_replay_pit.py` 7 个静态/净化守卫（含 AST 守卫"分时调用唯一且必在 replay 门禁内"、计数器不被硬编码 0 冒充）+ `tests/test_fund_attitude.py` U19 类 3 个行为用例（回放零调用 / 实时仍调用且声明血缘 / PIT 边界不改资金态度结论）；⑤ `test-pre-layout.yml` paths 精确登记新测试。
- **验证回执（分层）**：本地全量 **976 tests OK**（966 + 7 + 3）；preflight pass、missing_files=[]、missing_rule_markers=[]；依赖审计 31 units / drift=[]；manifest 29 units / 0 errors / 1 warning；YAML paths 149 且新测试已登记。**新旧版本对照实证**（内存 facts/provider，SIMULATION_ONLY）：main `6f741bb` 回放发起 **2 次**实时分时请求且 `source_ids` 谎报 `tencent_minute`；候选版回放 **0 次**、`minute_live_requests=0`、血缘仅三条事实/池引用；实时模式两版均 2 次（零回归）。**真实历史回执静态观测**：§44 审计仍 `all_insufficient`、诊断 CLI 仍 `pre_diagnostics` / `not_yet_observable`（历史回执不回溯）。层级：沙箱测试 / 静态只读观测 / 模拟链路 / 精确 HEAD CI / 自然 schedule / 生产验收互不冒充。
- **文档同步**：`docs/blueprint.md` §45.6（续节，不占用 #305 预留的 §46）、`docs/deployment.md` 第十四节 coverage 双白名单登记、核查报告决策记录第 7 项/分段表顺延/第六节续三、`docs/self_learning/2026-12-29-u19-replay-pit.md`；私仓 `ai-cloud-workstation` 同步跨仓汇总。
- **边界**：未改评分公式/阈值/推荐逻辑、五态资金态度与加减分、板块呼应是否加减分（仍只标注）、`fund_flow_daily` 事实语义、U13 采集与轮转、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未 dispatch/rerun/cancel、未引入备用板块源、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；**首要检查点仍是 005、诊断字段与 `minute_live_requests` 上线后的自然 schedule 回执**（U19 五态是否脱离全 insufficient、U13 `fund_flow_priority_*`、`sector_flow_failure_category`），再认领顺延后的段 59（呼应升格加减分）；共享文件写入前回读远端 Blob SHA 与开放 PR 清单，并注意 #305 转正前章号重编 §46。

---

## 2026-12-29｜第五十七段 19:10–19:30：G2 板块快照失败分类只读诊断（SECTOR_FLOW_DIAG_001，蓝图§45.5）（as_of 2026-12-29T11:20:00Z；source_main_sha: 58050c00）

- **触发与决策**：用户「继续优化推进资金态度这个单元」（Owner 授权延续）。按断点续传先读 PROGRESS 顶部第五十六段、核查报告决策记录与分段表，并回读远端：#314 仍 Draft/Open/clean、精确 HEAD `98bc92a2` CI 944 tests SUCCESS → **Owner 批准 #314 合入 main**（`7bee0bbb` → `58050c0057d214746545be3791c7c1f8eb4cddf6`），不部署、不新启用触发器，合入后 005 才可能产生自然 schedule 回执。
- **核查结论（决定本段方向）**：`runtime-data` 最新仍是 `638283b`（2026-12-29T09:48:20Z），含 `fund_flow_priority_targets` 的回执 **0 条** → 005 上线后的自然 schedule 回执尚未产生；且 `sector_flow_available=false` 的历史事实说明板块快照源仍不可用。故原段 57（呼应升格加减分）与段 59（概念板块）都缺先决条件，**按"只读观测先于评分/标注面扩张"把 G2 只读失败分类诊断插到最前**，原分段表 57–60 顺延为 58–61（报告第四节已同步）。
- **实施（SECTOR_FLOW_DIAG_001）**：① `core/sector_fund_flow.py` 新增单一失败分类层 `classify_sector_flow_failure(error)` + 有限枚举 `SECTOR_FLOW_FAILURE_CATEGORIES`（none / empty_net_map / provider_transport / snapshot_response / snapshot_pagination / snapshot_field / industry_lookup / invalid_argument / unknown）：纯函数、无网络、无状态、不抛异常，按 provider 稳定消息常量分类，与 `sources.FetchError`（= `httputil.FetchError`）同源；② `units/u19_double_check.py` 不再吞掉异常：快照失败记录分类、成功但净额映射为空标 `empty_net_map`、记录快照行数、逐目标个股行业查询失败计数；coverage 新增 3 个标量键 `sector_flow_failure_category` / `sector_flow_snapshot_rows` / `sector_industry_lookup_failed`，**governance_summary + snapshot 双白名单同段登记**；③ 新增 `ci/sector_flow_diagnostics.py` 只读诊断入口：复用 `unit_health_dashboard.load_receipts`，聚合分类分布与 bounded `diagnosis.status`（no_data / pre_diagnostics / snapshot_source_failed / industry_lookup_failed / mixed_failure / available_no_annotation / alignment_observed / unknown），显式分离两类失败、给只读建议；`--probe` 才做一次真实只读探测（默认关闭，CI 不发外部请求），默认 stdout 不写盘、显式 `--output` 才写；④ 测试：`tests/test_sector_flow_diagnostics.py` 19 tests + `tests/test_fund_attitude.py` U19 类新增 3 个诊断键用例；⑤ `test-pre-layout.yml` paths 精确登记 5 个本段文件（E-156 / WORKFLOW_PATH_FILTER_MATCH_001）。
- **验证回执（分层）**：本地全量 **966 tests OK**（944 + 19 + 3）；preflight pass；依赖审计 `--drift-only` 31 units / drift=[]；manifest 29 units / 0 errors / 1 warning；YAML paths 148 且 5 个新条目已登记。**真实历史回执静态实证**：诊断 CLI 对 `ci_intraday_20261229_172433_756552_52490623668.json` 报 `pre_diagnostics`、`separation=not_yet_observable`（历史回执不回溯变化）。**真实只读探测（--probe，本沙箱一次）**：`provider_transport`、`FetchError: HTTP Error 502: Bad Gateway`（东财 push2 快照网关层失败），为"快照源失败"提供直接证据；不等于 Runner 环境或生产可用。层级：沙箱测试 / 静态只读回执观测 / 一次手动只读探测，均不等于自然 schedule 或生产验收。
- **推送期事件与最终精确 HEAD**：首推 HEAD `2ef8a17b` 的 Freshness Run `52509480361` / Job `162451331475` 在"Verify the triggering PR base and head"失败，checker 显示 `head_behind_base=1`、`reasons=["pull_request_head_is_behind_or_diverged_from_target_base"]`——创建 PR 期间 main 前进 `c8df04cb`（另一席位补记 PR #304 段 54 合并回执，仅改 PROGRESS.md），**基线竞争而非代码失败**（同 HEAD unit-tests SUCCESS；PR #304 合并回执记载同型历史）。处理：fetch + rebase 到最新 main（PROGRESS.md 两处改动自动合并、回读确认对方内容仍在）、补仓库级 git identity、显式 lease 强推；最终 HEAD **`52e595e`**（ahead=1 / behind=0），CI Run `52509839960` / Job `162452553841` SUCCESS（`Ran 966 tests / OK`、preflight `missing_rule_markers=[]`、manifest 29/0/1）、Freshness Run `52509841017` SUCCESS，PR #316 mergeable_state=clean。详见自我学习档案第四节。
- **文档同步**：`docs/blueprint.md` §45.5（不新增章号，避免与 #305 转正重编 §46 方案冲突）、`docs/deployment.md` 第十四节接口入口唯一权威表登记诊断入口与 3 键双白名单、核查报告决策记录与分段表顺延/第六节续二、`docs/self_learning/2026-12-29-sector-flow-diagnostics.md`；私仓 `ai-cloud-workstation` 同步跨仓汇总。
- **边界**：未改评分/阈值/推荐逻辑、呼应是否加减分（仍只标注）、`fund_flow_daily` 事实语义、U13/U19 调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未引入备用板块源、未合并 #305、未部署；`--probe` 默认关闭。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与报告更新后的决策记录/分段表；**首要检查点是 005 与诊断字段上线后的自然 schedule 回执**（看 `fund_flow_priority_*` 与 `sector_flow_failure_category` 是否出现、U19 五态是否脱离全 insufficient），再认领顺延后的段 58（呼应升格加减分，需运行效果支撑）或按诊断结果决定先处置快照源；共享文件写入前回读远端 Blob SHA 与开放 PR 清单。

---

## 2026-12-29｜第五十六段 18:54–19:10：Owner 授权决策 + FUND_ATTITUDE_005 覆盖对齐（蓝图§45）（as_of 2026-12-29T11:00:00Z；source_main_sha: 7bee0bbb）

- **触发与授权**：用户消息「我授权你Owner」→ 由被授权方按 `EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001` 与核查报告第五节决策卡行使 Owner 决策；关键词「继续」的断点续传读 PROGRESS 顶部第五十五段、`docs/audit/2026-12-29-fund-attitude-gap-check-and-iteration-plan.md` 决策卡与第四节分段表，认领段 56。GitHub 仍为中转，凭据只用于本轮 API/推送。
- **Owner 决策记录（5 项，全部落痕）**：① **批准合并** Draft PR #313 → Ready → merge，main 由 `c3f49c23` 前进到 `7bee0bbb06a2abd601376557f276ea963c1a2d94`；依据：精确 HEAD `6e4d67de` 的 `unit-tests` SUCCESS（931 tests）、Compare base/head SUCCESS、mergeable_state=clean、纯只读审计无生产行为变更；不部署、不启用新触发器（main 既有 workflow 的自动触发属仓库既有链路，非本轮新增）。② **覆盖接通选第三方案**：既不提高 `flow_fetch_limit`、也不硬写 `watch_symbols`，改为 U13 内部**只读池对齐 + 优先级轮转**——外部请求密度零增加（默认仍 5），仅改变轮转槽优先顺序；理由：提密度使外部请求 ×N 不可控，硬写配置引入跨单元静态耦合，二者均不如"按 U19 已发布公开输出的同序只读对齐"符合 §42.5 分段原则。③ **G2 快照源**：批准后续只读失败分类诊断段，不引入备用板块源（真实行情质量未验证）。④ **§42.5 待办优先级**：沿用报告分段表 56→57→58→59→60，呼应加减分升格（段 57）须先看真实运行效果，本轮不批准升格。⑤ **#305 合并次序与章号**：#313 先合；#305 保持 Draft 不动其分支，转正前须重编章号（本段占用 §45，#305 的"第四十二章"应重编为 §46），共享文件 PROGRESS/blueprint 由 #305 转正时 rebase 对齐。
- **实施（FUND_ATTITUDE_005）**：① `units/u13_fund_flow.py` 新增 `_priority_symbols_from_pool(units, limit, mode)`，以 `core.pool.read_output` 按 U19 `from_units` 顺序、recommend→candidate 顺序只读采集已发布输出并去重取前 N；任何池故障降级空列表，不改另一单元事实/状态/调度；② `default_params` 新增 `flow_priority_units`（= U19 `from_units`）与 `flow_priority_max_symbols`（= U19 `max_symbols`=10），**`flow_fetch_limit` 保持 5**；③ 优先级 symbol 并入 `selected` → 进入 `all_flow_targets`；轮转改为"先填未覆盖优先目标、再按原 cursor 补足"，`next_symbol_cursor` 在空优先级时与旧语义完全一致（零回归）；④ coverage 新增 3 个标量键 `fund_flow_priority_targets` / `fund_flow_priority_covered` / `fund_flow_priority_fetched_this_run`，`ci/governance_summary.py` SAFE_COVERAGE_FIELDS 与 `ci/snapshot.py` `_safe_ci_coverage` **双白名单同段登记**（防 U29 阶段5第2项同型静默丢弃）。
- **验证回执（分层）**：本地全量 **944 tests OK**（931 + 新 `tests/test_fund_attitude_coverage_alignment.py` 13 tests）；preflight status=pass、missing_files=[]、missing_rule_markers=[]；`ci/unit_fact_dependency_audit.py --drift-only` units=[]（零漂移）、`ci/governance_manifest.py --check` units=29 / errors=0 / warnings=1；workflow YAML 解析 143 paths 且新测试已登记；`ci/fund_attitude_coverage_audit.py` 对真实 runtime-data 历史回执仍报 `all_insufficient`（历史回执不因新代码改变，静态只读观测）。**模拟链路实证**（内存 facts/provider，非真实运行）：35 个 selected、每轮严格 5 次 provider 调用，第 1 轮优先目标覆盖 5/10、第 2 轮 10/10、第 3 轮优先目标不再占槽，证明在相同请求密度下 U19 复核目标由"轮转末尾"提前到"前两轮覆盖"。层级：沙箱测试 + 静态审计 + 模拟链路，不等于自然 schedule、真实行情质量或生产验收。
- **文档同步**：`docs/blueprint.md` 新增第四十五章、`docs/deployment.md` 第十四节接口入口唯一权威表补记 005 对齐可观测键与双白名单、`.github/workflows/test-pre-layout.yml` paths 精确登记新测试、核查报告决策卡改为"已授权执行"并补段 56 结果、`docs/self_learning/2026-12-29-fund-attitude-coverage-alignment.md`；私仓 `ai-cloud-workstation` 同步跨仓 Owner 决策与困难/解决办法汇总。
- **边界**：未改任何评分/阈值/推荐逻辑、U19 加减分、`fund_flow_daily` 事实语义、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、真实通知、交易、U08 私有数据或 runtime-data；未提高外部请求密度、未写死生产 `watch_symbols`、未引入备用板块源、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与核查报告（已更新决策记录），按第四节分段表认领段 57（呼应升格加减分，需先看 005 上线后的真实回执）；共享文件写入前回读远端 Blob SHA 与开放 PR 清单，并注意 #305 章号重编。

---

## 2026-12-29｜第五十五段 18:27–18:50：资金态度证据覆盖缺口只读审计（FUND_ATTITUDE_004，蓝图§44）+ 现状缺口核查与迭代建议报告（as_of 2026-12-29T10:45:00Z；source_main_sha: c3f49c23）

- **触发与方向**：用户关键词「继续」（断点续传），指定"先做资金态度这个单元"；用 GitHub 仓库做中转，部署/合并等由 Owner 决策。核查依据：PROGRESS/blueprint/ERRORS/registry.py/单元细化蓝图/self_learning/调度链（schedule_registry+run_group）/data 与 reports 快照/runtime-data 回执/分支与开放 PR/过往 AI 交付/私仓 ERROR_BOX 与 SUCCESS_CASES。
- **关键发现（决定本段方向）**：资金态度三段（PR #302/#303/#304，§40/§41/§42）代码与 CI 均已落地（896 tests OK），但首个含 003 字段的真实回执 `runtime-data:data/logs/ci_intraday_20261229_172433_756552_52490623668.json` 显示 U19 `fund_attitude_insufficient=10`、其余五态全 0、`sector_flow_available=false`、`sector_alignment_annotated=0`；U13 symbols=44、`fund_flow_fact_available=true`、U14 market_all partial（date_basis=cross_source_sampled）。**代码在、证据不在**：继续加概念板块/盘中标注面只会放大零产出，应先接通 U19 targets 与 U13 per-symbol 资金事实覆盖，并把缺口变成可观测。
- **实施**：① 新增 `ci/fund_attitude_coverage_audit.py`（规则 FUND_ATTITUDE_004）——复用 `unit_health_dashboard.load_receipts`（单一回执读取源），聚合窗口内 U19 五态分布/insufficient 比率/板块呼应率与 U13 事实覆盖，输出 `gap.status`（no_data / no_attitude_fields / no_attitude_evidence / all_insufficient / partial / ok / unknown）+ 只读建议；默认不写盘，仅显式 `--output` 时写本地报告；② 新增 `tests/test_fund_attitude_coverage_audit.py`（15 tests：真实 003 回执形态复现、比率/布尔守卫、U13 明细可观测性、最新回执与运行数、坏 JSON 跳过、默认不写盘、CLI markdown/output）。
- **验证回执**：本地 `python3 -m unittest discover -s tests -p 'test_*.py'` → **931 tests OK**（main 916 + 15）；`python3 ci/xiaoyi_full_mode_preflight.py --root .` → status=pass、missing_files=[]、missing_rule_markers=[]；**真实回执实证**：以 runtime-data 该回执为输入运行 CLI → receipts_scanned=11、gap.status=all_insufficient、insufficient_ratio=1.0、sector_flow_status=unavailable、U13 公开回执不可观测字段 7 项。层级为静态只读回执观测，不是单元运行/自然 schedule/生产验收。
- **报告与文档同步**：`docs/audit/2026-12-29-fund-attitude-gap-check-and-iteration-plan.md`（8 项缺口 G1–G8、分段路线 55–60、Owner 决策卡 5 项、断点续传信息）；`docs/blueprint.md` 新增第四十四章；`docs/deployment.md` 第十四节接口入口唯一权威表登记本审计入口；`.github/workflows/test-pre-layout.yml` pull_request paths 精确登记新脚本与新测试（候选接线，合入才生效，未新增自动 workflow）；`docs/self_learning/2026-12-29-fund-attitude-coverage-gap.md`（困难与解决思路汇总）。
- **缺口/风险登记**：PR #305（Draft）在 blueprint 新增"第四十二章"，与 main §42（板块资金呼应）章号冲突（G5）；#305 同时改 PROGRESS 末尾与 blueprint 中部/末尾，本段的 PROGRESS 顶部插入与 blueprint §43 前插入为降低共享文件冲突的位置选择，合并顺序仍待 Owner 确认（G6）。私仓问题箱/成功案例无资金态度直接条目（G8）。
- **Owner 决策项（本段不执行）**：①候选分支/Draft PR 是否合入 main 及部署；②U19 targets 回灌 U13 watch_symbols 或提高 flow_fetch_limit；③板块快照不可用是否允许只读诊断段/备用源；④§42.5 五项待办优先级与呼应加减分升格；⑤#305 与资金态度线合并次序及章号重编。
- **边界**：未改任何单元评分/阈值/推荐逻辑、U13 生产与调度组/UNIT_DEPENDENCIES、workflow/cron/Secret/Runner 权限、真实通知、交易、U08 私有数据或 runtime-data；未新增回执 coverage 键（故无需双白名单登记）；未合并 PR、未部署、未启用外部触发器；PAT 仅用于本次 API/推送，未写入仓库文件、日志或提交。
- **断点续传**：下轮「继续」先读本段与上述报告的 Owner 决策卡，按报告第四节分段表认领下一段（建议 56 需 Owner 授权）；共享文件写入前回读远端 Blob SHA 与开放 PR 清单。

---

## 2026-12-29｜PR #39/#57旧分支隔离已执行（main merge 4895a7287ae0368b31543c7953705990e2364fd8）

- PR #306已合并main：`40f84ac39cdc9a8f73d173bf470a19fbdedcc204`；PR #306最终HEAD `3a9d102b4b5e7e3a8d1338c960b1bdf0ad32a846`，916/916测试和freshness检查通过。
- PR #57先关闭、PR #39后关闭，均标记superseded；PR #38仍独立开放。
- 原分支 `gpt/company-multiunit-blueprint-20261223` 与 `gpt/u26-ai-unit-comparison-20261223` 已通过仓库quarantine apply入口删除；两条原ref回读均为404。
- 原始SHA已精确归档：`archive/quarantine/pr-39-gpt-company-multiunit-blueprint-20261223-bc306ca4` → `bc306ca446707fa356c6c34b7980ee334f3682da`；`archive/quarantine/pr-57-gpt-u26-ai-unit-comparison-20261223-2f08d9b2` → `2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb`。
- 隔离时间：2026-12-29T10:26:42Z；归档保留50天，预计2027-02-17T10:26:42Z后才可按策略清除。
- apply工作流只处理PR #39/#57两个精确manifest条目；其他manifest条目、PR #38及其他分支均未触碰。执行workflow Run `52500804546`成功，两个条目result/status均为quarantined。
- **已收尾**：quarantine manifest和回执已合入main（PR #309，merge 5c4511d51c37bf4c31d4553e0852afe073c9b708）；一次性apply workflow已在PR #310移除。当前仅保留只读quarantine audit。外部AI真实认证、远程接入和生产运行仍未实现。

---

## 2026-12-29｜PR #39/#57 U26选择性融合记录（已合并main，源基线515dff2f…）

- **目标**：把PR #39/#57仍有价值的U26独立AI结果记录与逐单元对照能力适配当前main；不整支合并旧分支。
- **基线核验**：main SHA `515dff2f153179302e43a0d0fc789938a40a4e56`；PR #39 head `bc306ca446707fa356c6c34b7980ee334f3682da`；PR #57 head `2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb`，#57以#39为base。当前main U26 v2.1.0约47.9k字符，旧分支U26 v2.0.0约8.1k字符，禁止整文件覆盖。
- **本分支变更**：新增严格结构化AI回执/对照模块；增量接入main U26，不替换案例成熟度和点时评估；生产snapshot只持久化白名单JSONL；新增隐私、完整性、对齐、幂等、快照隔离测试；workflow路径已纳入新测试。
- **安全修正**：不接收raw_opinion/自由文本/任意嵌套字段；ai_id固定标记`self_asserted_unverified`，不是认证；U08/凭据/持仓/买卖指令拒绝。runtime-data公开可读，不能称私有意见库。
- **文档融合补充**：选择性迁移PR #39的公司全景/资产关系/多单元生命周期研究章节为蓝图§43；新增U10/U11/U12、U13/U08/U09、多单元生命周期和U26四份细化蓝图。旧PR的2026-12-23状态快照已移除，改为当前main核对边界。PR #39本地E-102历史教训（读取/去重须验证hash）已扩展为每次读取还要重新验证schema，防止重新计算hash后注入未批准字段。
- **状态**：PR #306已合并main（merge 40f84ac39cdc9a8f73d173bf470a19fbdedcc204）；最终PR HEAD 3a9d102b… 的916/916测试与freshness检查通过。生产运行、外部AI认证和自动接入仍未验证/未实现。
- **载体收敛**：PR #57/#39已关闭；原分支ref已删除，精确SHA归档50天；执行证据见本文件顶部的隔离回执及manifest。

---

## 2026-12-29｜第五十四段 16:25–16:55：板块资金呼应只读标注（FUND_ATTITUDE_003，蓝图§42，§40待办②第一段落地）（as_of 2026-12-29T08:55:00Z；source_main_sha: 5625168）

- **背景**：资金态度单元第三段。§40/§41（PR #302/#303）已让 U19 复核带个股五态资金态度加减分、六个策略单元 evidence 只读标注；本段落地蓝图 2.1/§40待办②“个股资金与板块资金相互呼应”：每条 U19 复核条目追加“个股资金态度 × 当日行业板块主力净额”四态呼应标注（resonant 同向 / counter 相逆 / mixed 中性 / unknown 缺证据）。
- **数据边界**：沿用 PR #155 板块适配器既有限制——东财行业板块 f62 主力净额为供应商分类估算（provider_estimate），source_available_at=None、PIT 不合格、动态 f62 排名分页覆盖未证明；因此本段**只标注不加减分**（是否进入复核分待 Owner 审阅运行效果后决策），回放（replay）模式下不发起任何实时板块网络调用，全部降级 unknown。
- **实施**：① `core/sector_fund_flow.py` 新增两个 fail-closed 适配器：`eastmoney_sector_fund_flow_snapshot(kind)`（当日板块主力净额+净占比快照，f62 缺失/非数值/分页总分漂移一律拒绝，不补零）、`eastmoney_stock_industry_board(code)`（push2 f100 个股所属东财行业板块）；**不改既有 boards/history/ths_* 函数**（现有测试 mock 不含 f62，新函数零回归，见自我学习档案困难一）。② `core/fund_attitude.py` 新增 `classify_sector_flow_alignment`（四态+reason_code，恒带 evidence_tier/limitation）、`sector_flow_alignment_reason_phrase`、`build_sector_net_map`（容错映射）。③ U19 接入：非 replay 时一次快照 + 逐目标行业查询（全 try/except 降级），`evidence["fund_attitude"]["sector_flow_alignment"]` 就地标注，reason 追加短语；**score/加减分公式不变**；source_ids 追加 `eastmoney_sector_flow`（replay 不追加）。④ coverage 新增 `sector_flow_available`/`sector_alignment_annotated`，governance_summary + snapshot 双白名单同段登记（U29 阶段5同型坑第三次预防）。
- **测试**：`tests/test_sector_fund_flow.py` +9（快照归一化/f62 fail-closed×2/总分漂移/分页参数前置/概念板块 fs/个股行业返回/缺失失败×2）；`tests/test_fund_attitude.py` +13（四态判定/reason 短语/build_net_map 容错×2/U19 集成×4：resonant 标注且 score 与 001 基线一致97.0、counter 不动分、快照源失败整体降级且复核照常、replay 零实时调用）；全量 **896 tests OK**（874+22）；本地 preflight status=pass。
- **边界**：未改任何单元评分/阈值/推荐逻辑、U13 生产、调度、Secret、通知、交易、U08 私有数据；板块资金不进入生产评分；U19 既有 tencent_minute 回放时序问题本段不动（已留档，见自我学习档案第5节）。
- **待办**（均待 Owner 审阅本段真实运行效果）：①呼应是否进入 U19 复核加减分；②概念板块快照接入；③板块资金事实化（U13 生产 sector_fund_flow_industry_daily 公共事实，当前快照仅实时标注不落事实）；④U18/U20/U21 盘中单元是否同样标注；⑤U19 targets 回灌 U13 watch_symbols。详见蓝图 §42.5。
- **合并回执（补记）**：PR #304 分支 gpt/fund-attitude-sector-flow-20261229，PR HEAD `6cdb069`（首推 `1822a3d` 因 main 新增自动 reports 提交 `b22cd86` 触发 freshness 失败，rebase 同步后重推；rebase 中途 git identity 缺失失败一次，补配仓库级 user.name/email 后重做——见自我学习档案）。CI：Run `52484698687`（U28 pre-layout tests，含全量单测）SUCCESS + Run `52484698698`（freshness）SUCCESS。合并方式 merge，合并后 main HEAD `98887eba88e61dd525baf44906b15daf59a8a8c1`，merged_at 2026-12-29T08:48:17Z。

## 2026-12-29｜第五十三段 16:00–16:25：策略单元资金态度只读标注（FUND_ATTITUDE_002，蓝图§41，§40待办①落地）+ U01 U29标注数补记（as_of 2026-12-29T08:25:00Z；source_main_sha: 0311d0b）

- **背景**：上一段（PR #302，main `0311d0b`）让 U19 复核层带资金态度加减分；本段把资金态度可见性下沉到策略单元本体——各单元推荐条目直接携带"市场资金认可态度"证据标注。
- **范围修正**：§40 待办①原文"U01–U05"——核查发现 U05 是市场生态单元（ENV:MARKET，无个股标的），不适用；实际落地 U01/U02/U03/U04/U06/U07（全部有个股生命周期箱的策略单元）。
- **实施**：① `core/fund_attitude.py` 新增共享函数 `build_symbol_attitudes`（容错构建 symbol→态度，缺日历/缺事实/重复记录均降级不阻断）、`annotate_fund_attitude`（就地标注+id去重计数）、`annotate_boxes_with_fund_attitude`（one-shot 封装）；② 六个策略单元产箱后调用标注：`optional_facts += fund_flow_daily`，`evidence["fund_attitude"]`（五态+持续性+净额+evidence_tier+limitation）、`source_ids` 追加 `fact:fund_flow_daily`；**score/分箱/risks/invalid_conditions 一概不动**（单元独立性 §9）；as_of 统一 replay-aware；③ **依赖审计契约**：单元文件内显式字面 `facts.read_fact("fund_flow_daily")`（helper 内读取会被审计判 declared_not_read 漂移——实测踩坑，见自我学习档案）；④ coverage 新增 `fund_attitude_annotated` 标量键（governance_summary + snapshot 双白名单登记）；⑤ 顺手修复：U01 主 return coverage 漏记 `u29_risk_flag_matched_items`（上游遗留，partial 分支有、主分支无）。
- **测试**：`tests/test_fund_attitude.py` 新增 8 tests（builder 容错×4/annotate 就地标注×3/U07 端到端集成×1——真实分箱路径每条条目携带态度且 score 不变），全文件 22 tests；test_optional_facts 登记 6 单元；依赖审计零漂移；全量 **874 tests OK**（866+8）。
- **文档**：蓝图§41（范围修正/只读标注设计/实现要点/边界）；`docs/self_learning/2026-12-29-fund-attitude-strategy-units.md`（四条困难：U05 职责核查/审计字面读取契约/批量插桩缩进陷阱/U29 计数对称性）。
- **边界**：策略单元层只标注不评分，U19 仍是资金态度加减分唯一位置；未改任何单元的评分逻辑/阈值/分箱规则、U13 生产、调度、Secret、通知、交易。
- **待办**：①板块资金呼应判定（§40待办②）；②U18 盘中扫描等单元是否接入（待 Owner 决策）；③U01–U07 标注效果实盘观察后评估是否升格为证据项。

---

## 2026-12-29｜第五十二段 15:45–16:15：资金态度统一判定层 + U19 复核接入（FUND_ATTITUDE_001，蓝图第40节）+ 交易日历语义上移（as_of 2026-12-29T08:15:00Z；source_main_sha: 959ed4f）

- **背景**：Owner 优先级——各单元有推荐理由，但最终要看市场资金认可态度（蓝图 2.1）。依赖矩阵核查（`ci/unit_fact_dependency_audit.py`）证实：U13 持续生产 `fund_flow_daily` 公共事实，但**此前无任何下游单元消费**——U01–U07 只用 market_all 量价代理，资金认可维度整体缺失。
- **实施**：① 新建 `core/fund_attitude.py`（单一语义层，S-08② 模式）——`classify_fund_attitude` 五态判定（fund_backed/fund_withdrawing/fund_divergent/fund_balanced/insufficient_data；5日过60%天数净流入记 sustained），输入复用 U13 `aggregate_fund_flow_windows` 窗口聚合（不改），输出恒带 `evidence_tier=provider_estimate_net_flow` + limitation（供应商估算是分类估算非真实主力资金，16.4 铁律；缺日窗口不补零）；② U13 私有的 as_of 已完成交易日计算上移 `core.calendar.expected_completed_trading_days`，U13 留薄转发（调用点/测试 patch 零改动）；③ U19 二次复核接入：`optional_facts+=fund_flow_daily`，复核分纳入资金态度（持续认可+12/脉冲+6/撤退-12/分歧-5/均衡与证据不足0），reason 短语 + evidence.fund_attitude + coverage 五个标量计数 + publish.fund_attitude_summary；**只复核不否决原单元结论**；④ 回执 coverage 白名单双登记（governance_summary SAFE_COVERAGE_FIELDS + snapshot _safe_ci_coverage，防嵌套键静默丢弃——U29 阶段5第2项同型坑预防）。
- **测试**：新增 `tests/test_fund_attitude.py` 14 tests（五态分类/缺日不补零/日历不可用保持 UNKNOWN/加减分映射/reason 短语/U19 集成：加分路径、无记录降级、事实缺失单元照常运行、撤退减分）；`tests/test_optional_facts.py` 登记 U19；全量 **866 tests OK**（852+14）。
- **文档**：蓝图新增第四十节（设计原则/实现/边界）；`docs/self_learning/2026-12-29-fund-attitude-u19.md`（含五条困难与解决思路：缺口先查矩阵/共享语义放 core/嵌套 coverage 键白名单/测试期望分逐维度核算/PAT 分段受控拼接）。
- **边界**：未改 U01–U05 评分阈值与推荐逻辑、U13 生产 ranking、调度组/UNIT_DEPENDENCIES（U19 依赖 U13/U14 本已登记）、Secret、通知、交易；资金态度为 U19 复核证据维度，不覆盖任何单元正式结论。
- **已知约束**：U13 每轮 fetch 5 只轮转 → U19 部分标的资金证据不足如实标 insufficient_data，随 intraday tick 逐步补齐。
- **待办**：①U01–U05 各自 evidence 的资金态度标注（下一段，先看本段运行效果）；②个股态度与板块资金（sector_fund_flow）呼应判定；③评估 U19 targets 回灌 U13 watch_symbols 或提高 fetch 密度。

---

## 2026-12-29｜第五十一段 15:15–15:40：多AI契约字段↔现有 schema 映射表（P0-2，MULTI_AI_SCHEMA_MAPPING_001）+ 静态守卫（as_of 2026-12-29T07:40:00Z；source_main_sha: 071db4b6）

- **背景**：云仓多AI协作优化方案（`docs/multi_ai_collab_selection_optimization_plan_20261229.md`，云仓 `f290b742`）P0-2——契约第六节 30+ 设计字段与现有 shared_pool schema（11 字段）无映射表。P0-1（PR #190 CI）阻塞于私仓额度（2027-01-01 重置）；P0-3/P1-3 已在阶段 0 完成。
- **实施**：新建 `docs/multi_ai_schema_mapping.md`（规则ID `MULTI_AI_SCHEMA_MAPPING_001`）——① 现有生产 schema 三层单一源登记（池写入层 `append_recommendation` / 云仓导出层 `EXPORT_FIELDS` / snapshot 中转层 `MULTI_AI_SNAPSHOT_FIELDS`）；② 契约第六节 25 个设计字段逐一映射，三分类：**A 类沿用**（11 顶层字段 + extra reason，已验收）、**B 类需 schema PR 新增**（11 项：account_label/platform/model_call_mode/model_identity_status/inference_mode/data_mode/as_of/collected_at/run_id/snapshot_id/account_alias，各登记新增位置/Owner/验收）、**C 类只留隔离区不落池**（11 项：model 三件套/session 三件套/task 四件套/source_refs/peer_output_visibility，登记隐私/DLP 约束）；③ B 类统一验收流程（提案→PR 三处白名单同步→隐私/DLP+U08+幂等键不变审查→Owner 批准）。
- **静态守卫**：新增 `tests/test_multi_ai_schema_mapping.py`（5 tests）——生产白名单字段必须全部 A 类；契约第六节 25 字段无遗漏覆盖；U08/幂等键边界声明保留。全量 **852 tests OK**。
- **CI 登记**：`test-pre-layout.yml` paths 精确登记新测试与映射文档（WORKFLOW_PATH_FILTER_MATCH_001）。
- **编号说明**：段号从四十八跳至五十（四十九空缺）系实例迁移交接断点所致，特此留痕不回改历史。
- **边界**：纯文档+静态测试；不改任何现有 JSONL 记录/幂等键/写入器/导出器/中转白名单行为；B 类字段未批准前不实现；C 类字段五道门全过前不进公开层。
- **待办**：P1-2 揭盲/后续表现流程（compare_audit 按 independence_status 分组统计）；云仓 PR #190 待 Runner 恢复后重跑转正。

---
## 2026-12-29｜第五十段 14:35–15:00：E-163 第三次实例迁移复现恢复（8 tick 丢失→五步闭环）+ 兜底规格文档单一源同步（as_of 2026-12-29T07:00:00Z；source_main_sha: fd608a2）

- **复现**：旧实例 11:50 最后回执后停摆；本实例全新迁移（repo 空/~/bin 空/cron 无 job）→ 12:20–14:30 共 **8 tick 丢失**（含新规格 :30 槽位 2 个），其中 14:20 属 close 组正常时点→今日 close 组缺失。GitHub runs 断崖（04:39Z 后 dispatch 事件归零）+ 本地 cron 空 + ~/bin 缺，三信号确认 E-163。
- **五步核对清单恢复（全部通过）**：① cron job `xiaoyi-astock-external-watchdog-dispatch`（`20,30,50 8-16 * * 1-5` Asia/Shanghai，isolated 静默，id `5bead22e`）；② `~/bin/xiaoyi_watchdog_dispatch.sh`（可执行；日志行格式与 `external_watchdog_health.py` LOG_LINE_RE 兼容；curl 失败落 dispatch_http=000）；③ `~/bin/.gh_pat_dispatch`（600）；④ 手动验证 14:40 dispatch_http=204 → Run `52466252148` success，catchup_plan=["close"] 同时补回丢失的 close 组；⑤ 14:50 自然 tick 双回执（dispatch.log 204 + Run `52467606276` success）。
- **发现并修复文档缺口（本 PR）**：PR #299 改了 cron 表达式与 EXPECTED_SLOTS（18→27）但 deployment.md 四处仍写旧规格 `20,50 8-15`（入口表 L23、实现段 L103、核对清单① L106、十四节 L126）——若迁移时照旧清单核对会重建错误规格。修复：四处同步为 `20,30,50 8-16`，核对清单①改为引用单一源（`ci/external_watchdog_health.py` EXPECTED_SLOTS/SLOT_HOURS），防未来调频再漂移。
- **防复发接线（RULE_TO_CALLSITE_CLOSURE_001）**：启动自检清单（xiaoyi-full-mode-startup-selfcheck.md 第 3 节）新增"外部兜底"行（三件套存活核对，实例迁移后必查），不新建平行入口。
- **学习档案**：`docs/self_learning/2026-12-29-e163-third-migration-recovery.md`（含五条可复用教训：清单不写死会变的参数/先读单一源再重建/幂等 catchup 一次补齐/三信号确认法/agentTurn cron 需显式静默）。
- **待办**：15:45 watchdog fallback 与 15:50/16:20/16:50 tick 自然观察（今日 GitHub schedule 通道仍断崖，全部依赖外部兜底）；明日验证 :30 槽位补 auction；PAT 建议撤销轮换（轮换时同步更新 ~/bin/.gh_pat_dispatch）。

---
## 2026-12-29｜第四十八段 11:35–11:55：兜底 tick 加密 20,30,50（覆盖 auction 单 tick 窗口）+ dispatch 失败落 log（as_of 2026-12-29T03:55:00Z；source_main_sha: 601c9099）

- **今日缺口观察（12-29）**：dispatch.log 缺 08:50（DNS exit 6）与 09:20（tick 未发出）→ 12-29 `auction` 组 missing（窗口 09:20–09:40 仅 1 个 tick）。premarket 09:04/09:52/10:20 反复补跑（10:20 后 complete）；daily 10:20、prelayout 10:50、intraday 11:20 均补上。
- **tick 加密**：OpenClaw cron `cab7be5e` expr `20,50 8-16` → `20,30,50 8-16`（27 slots/日）；`ci/external_watchdog_health.py` EXPECTED_SLOTS_PER_WORKING_DAY 18→27；测试同步。
- **dispatch 脚本**：curl 失败也落 log 行（`dispatch_http=000`），此前 set -e 直接退出无记录。
- **待办**：观察 09:30 tick 是否补上 auction；2 交易日 normal 观察。

---
## 2026-12-29｜第四十七段 11:40–12:05：PR #293 合并 + #111 取代关闭 + 云仓阶段 0 文档项 + test mode 演练验证（as_of 2026-12-29T04:05:00Z；source_main_sha: d12b6d94）

- **PR #293 已合并**（`7856952d`）：解决 PROGRESS 冲突（保留双方段）后转 ready 合并；内容=AGENTS 多AI席位规则 + blueprint 39 节 + 共享池 6-9 节 + preflight 标记 + 2 负向测试；合并后 844 tests OK。
- **PR #111 已关闭（superseded）**：15:45 watchdog cron 已在 PR #296 等价实现（SCHEDULE_MAP 已迁至 `ci/schedule_registry.py`，原 PR dirty 无法 rebase）；已在 #111 留言说明。
- **云仓阶段 0 文档项**（云仓 `fdeee666`）：`shared_pool/README.md` 成员表加 状态 列（REGISTERED / READ_ONLY）+ provenance 列（`main_system_output_extraction`，非独立推演）+ 「状态与来源」说明；`TASK_SYSTEM_PROGRESS_BOARD.md` T4 行更新（评审已出/PR #29#54 归档/#57 不得整支合并/#190 待转正）。
- **test mode 演练（Owner 授权）**：dispatch `group=watchdog mode=test target_day=2026-12-28` → run 52440562225 success；回执 `target_day: "2026-12-28"`、`catchup_plan: ["afterhours"]`（跨日补跑仅 afterhours ✓）。
- **待办**：2 个交易日 normal 观察（跨日归属 + 15:45 fallback + 16:20 窗口）；U28 broad_baseline warming_up 观察；云仓 PR #190 待转正。

---
## 2026-12-29｜第四十六段 11:15–11:40：U28 窗口疑点归因 + runtime-data restore 冷启动根因与修复（as_of 2026-12-29T03:40:00Z；source_main_sha: 7856952d）

- **U28 重审计（12-28）复跑**：ready_for_t1=false。唯一真实业务阻塞=`broad_baseline_ready_count=0`（broad_path_status=warming_up，快照已写 5584 行）；其余 3 项为证据链缺口——prelayout 回执 18:03（原定 10:25，schedule 延迟）出窗、10:07/10:27/10:47 三 watchdog 窗口回执缺失（回执丢失所致）。`sqlite_row_matches_receipt` 已 true（PR #248 生效）。
- **restore 冷启动根因（已定位）**：12-28 16:48 run save 保留 **36 份**回执（runtime-data@d9779e26）；17:40 run restore 报 `fatal: couldn't find remote ref runtime-data`（瞬时失败被误判为分支不存在）→ 冷启动 → save 只带 1 份 force 覆盖 → 36 份丢失；此后 17:50=2、18:03=3、12-29 01:40=5 份。
- **修复**：`ci/snapshot.py` restore 重试 3 次（5s）+ `ls-remote` 区分"确认不存在/无法确认"；无法确认时不冷启动并设 `XIAOYI_SNAPSHOT_RESTORE_FAILED=1`，save() 见标记跳过覆盖；新增 `tests/test_snapshot_restore_safety.py`（3 tests）；全量 **847 tests OK**。
- **文档**：`docs/audit/2026-12-29-u28-window-and-runtime-restore-root-cause.md`。

---
## 2026-12-29｜第四十五段 10:40–10:55：Owner 授权 P0 落地——target_day 归属 + 15:45 afterhours fallback + 兜底窗口 16:20（as_of 2026-12-29T02:55:00Z；source_main_sha: d5779d0b）

- **Owner 决策（10:40）**：4 个决策点按最优方案裁定 → **C'**（A target_day 治本 + 15:45 afterhours fallback + 兜底窗口延 16:20；不采纳 14:50 提前触发）；授权改 workflow/外部脚本/日期语义；同意 test mode 演练；**渠道顺序维持原样（Owner 明确不变）**。
- **代码**：`ci/run_group.py` 新增 `resolve_target_day()`（CST 08:30 分界：08:30 前归上一交易日）、`_prev_trading_day()`、`_receipt_day()`（target_day 优先，旧回执按 started_at 回推）；`--target-day` 参数；idempotency/catchup 用 target_day；回执新增 `target_day` 字段；跨日补跑仅 afterhours。
- **workflow**：`scheduled-run.yml` 加 `target_day` input + `IN_TARGET_DAY` 传参 + cron `45 7 * * 1-5`（15:45 watchdog）；`ci/schedule_registry.py` 登记该 cron；`ci/external_watchdog_health.py` slot 16→18。
- **外部 cron**：`cab7be5e` expr `20,50 8-15` → `20,50 8-16`（窗口 16:20）。
- **测试**：新增 `tests/test_target_day.py`（11）+ `tests/test_afterhours_watchdog_fallback.py`（2）；更新 `test_external_watchdog_health.py`；全量 **841 tests OK**。
- **文档**：`docs/audit/2026-12-29-p0-schedule-delay-and-day-attribution-plan.md` 第 7 节（决策裁定 + 实施清单 + 效果 + 回滚）。

---
## 2026-12-29｜第四十四段 10:15–10:45：小艺Work 启动排查入错误箱 + 多AI协同选股契约缺口评审 + runtime-data 机制修正（as_of 2026-12-29T02:45:00Z；source_main_sha: 4173ffbe）

- **小艺Work 无法启动排查**（用户反馈；已排除儿童模式）→ 云仓 `ERROR_BOX.md` `ERR-2026-12-29-XIAOYIWORK-STARTUP-FAIL-001`（云仓 `487ae448`）。证据：①模型域名 `celia-claw-drcn.ai.dbankcloud.cn` ENOTFOUND 今日 7 次（08:12/08:20/09:20/09:50×2/09:51/09:52；昨天 0 次）→ FailoverError surface_error；②08:15:50 `SessionWriteLockTimeoutError`（60s，锁 age 131s）→ Embedded agent failed before reply（诱因：08:05–08:13 主会话被长阻塞 turn 占用 → 08:13:37 SIGTERM → 锁未释放）；③网关存活、cgroup 内存 1090MB 无上限、无 OOM。10:14 复测 DNS/会话正常。教训：主会话禁止 while-sleep 长阻塞（改用 cron/短等待）。
- **多AI协同选股契约缺口评审** → 云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md`（云仓 `f290b742`）：10 项缺口 + 4 阶段方案。P0：PR #190 无 CI 回执（PRE_RUNNER）、设计字段↔现有 schema 无映射表、成员表无状态列；P1：154 条历史无 provenance 标注（同源抽取，非独立推演）、揭盲/后续表现无流程、T4 状态滞后、#187 与 #190 重叠；P2：每日节奏/8 阶段 checklist/写入审核 checklist。
- **runtime-data 机制修正**：`ci/snapshot.py` 设计即"单根提交 force 更新"（483–484 行注释），非事故；快照内 data/logs 仅剩 5 份回执（12-28 17:40Z 起）→ 12-28 上午 premarket 回执确不可回溯；restore 冷启动原因待查。
- **今日运行状态**：08:20 / 09:52 / 10:20 兜底 dispatch 204 + run success（52415967412 / 52428537197 / 52432217940）；01:04Z schedule run success（52422130538）；09:20、09:50 DNS 抖动致 cron agentTurn 失败，09:52 已补跑成功。
- **下步工作安排**：①P0 调度方案 4 决策点待 Owner；②PR #293（多AI席位启动接线）待 Owner 审阅；③#111（15:45 afterhours fallback）ready 待审；④U28 窗口疑点归因；⑤runtime-data restore 冷启动归因；⑥渠道顺序调整待 Owner 决定；⑦多AI 阶段 0 文档项（成员表状态列 / T4 更新，待 #190 合并后统一做）。

---
## 2026-12-29｜多AI候选去重与现行主线校准（PR #29/#54归档；PR #57保留选择性移植）

- **本次核对基线**：xiaoyi-astock/main `3cbc7588911b6718181c21afdf8c54bb408413a5`；本条写入PR #293候选分支，不代表main已同步。
- **唯一正式轻量共享池**：继续复用 `core/multi_ai_pool.py`、`ci/multi_ai_compare_audit.py`、`ci/multi_ai_xiaoyi1_emit.py` 与云仓 `MULTI_AI_SHARED_POOL_CLOUD_001`。保持结构化白名单、无自由文本、U08排除、不投票、不覆盖单元结论；不建立第二个正式推荐/反馈池。
- **PR #29**：已关闭为历史归档（未合并）；旧 `core/ai_feedback.py` / `config/ai_feedback_contract.json` / 独立workflow不进入当前main。原分支与提交历史保留，后续如需独有能力只可逐项比较后选择性移植，不整支恢复。
- **PR #54**：已关闭为被PR #293替代的文档候选（未合并）；分支/历史保留。外部AI只读快照授权、research sandbox、U26自动归档等仍未全部实现，不视为可运行外部AI执行器。
- **PR #57**：仍Open/Draft，U26逐AI×unit比较候选；当前仍堆叠在旧PR #39蓝图父线，父线严重落后main。历史23项专项测试只绑定旧测试SHA，不代表当前HEAD或main。保留其可能有价值的比较/安全实现，后续从当前main选择性移植并重新验证。
- **PR #293**：本分支新增的是现有多AI参与体系的账号/模型/会话/输入独立性与来源追溯设计，不创建第二个共享池；仍为DESIGN_DRAFT，未实现真实身份认证、盲测隔离、schema迁移、自动写回或外部模型调用。其826 tests回执检出的是合成merge SHA，不是精确PR HEAD。
- **PR #294独立变化**：U16旧公告categories兼容与U27 outbox诊断修复已于2026-12-29 02:01:57Z合并main（merge SHA b5fdb2ea8ac4ade9927e63ebdee01286958618fb）；与多AI架构无关。合并后push workflow在最后回读仍in_progress，自然生产回归待验证。
- **本次边界**：只归档PR #29/#54并更新本候选进度说明；未改main、业务策略、评分/阈值、生产调度、Secret、通知、交易或U08。分支删除未执行，历史证据保留。

---

## 2026-12-29｜MAI-ACCOUNT-004 多 AI 意见发布、来源追溯与后续表现（设计补强，未实现）

- **规则ID**：`MULTI_AI_OPINION_PROVENANCE_001`；权威设计见 `docs/blueprint.md` 第39.11节及 `docs/multi_ai_shared_pool_cloud.md` 第九节。
- **本轮采纳**：采纳豆包审查中可验证的五项缺口，并补充参与资格阶段、盲测揭盲顺序与结果表现追踪。所有参与席位可提出候选、风险质疑、证据补充、替代假设、复核报告和回应；意见并存，不自动投票或覆盖单元结论。
- **身份维度**：统一建议 `account_label`、`session_scope`、`prompt_version`、`policy_version`；与 `ai_id`、provider/model_id/model_version、上下文配置分开记录。只保存非敏感标签/版本，不保存邮箱、凭据、原始私聊或完整记忆。
- **推演环境纠正**：不强制本地模型。实际本地模型、hosted API、平台托管模型均可参与；必须记录真实推理模式、模型身份状态、run_id和输入快照。没有运行证据或模型身份未披露时标记unknown，不得冒称本地或不同模型。
- **独立性分类**：`INDEPENDENT` / `NON_BLIND` / `COPIED_REFERENCE` / `UNVERIFIED`；仅有AI自述、措辞改写或账号差异不构成独立性证据。提前看到同伴结论则NON_BLIND；搬运他人名单/评分/理由则COPIED_REFERENCE。
- **权限与来源**：新席位仍为 `UNREGISTERED / READ_ONLY`；代码读取、公共事实读取、隔离区意见生成、共享池追加、单元正式输出、生产通知/交易分层授权。每条记录拟关联contribution_id、身份/模型/配置、run_id、snapshot_id、事实版本/SHA、规则版本、来源引用、锁定时间、授权与消费引用。
- **后续表现**：按预先声明的基准、目标、观察窗口与数据源跟踪T+1/T+3/T+5/T+10或适用周期；按模型、账号、任务配置分层，未成熟/缺失/不可比保持pending/unknown；不按账号数投票，不以单次结果自动改变策略。
- **单元边界**：协同层只补充证据、交叉质疑、核验来源和比较表现；单元正式结论归属单元。不得覆盖U01–U29正式判断、修改策略/评分/阈值、触碰U08私有持仓或触发U27通知/自动交易。
- **本轮实际写入**：仅更新蓝图第39节与共享池契约第九节的设计文档；未改JSONL、schema实现、写入器、导出器、认证/编排代码、生产权限、调度、Secret、通知或业务策略。
- **验收状态**：`DESIGN_DRAFT`。未实现账号/会话认证、schema迁移、物理输入输出隔离、真实AI运行回执、盲测锁定、共享池自动写回或后续表现统计；PR #293仍Draft/Open/未合并。需要Owner审阅及后续单独批准后再分阶段实现。

---
## 2026-12-29｜MAI-ACCOUNT-003 新AI席位自动识别与启动接入（设计候选，未接线）

- **规则ID**：`MULTI_AI_PARTICIPANT_BOOTSTRAP_001`；蓝图 `docs/blueprint.md` 第39.10节；共享池契约第八节。
- **目标**：新AI由自己的宿主启动并接入小艺项目后，沿现有 `AGENTS.md` → 全模式启动自检 → 本地preflight识别项目规则、席位身份、权限、当前任务快照与U01–U29规则；未登记席位默认只读；独立结果先锁定再揭盲。
- **复用现有入口**：不新建平行Agent入口；后续应按 `RULE_TO_CALLSITE_CLOSURE_001` 接入现有AGENTS/自检/preflight和任务领取路径。若跨AI bootstrap服务未来验收可用，复用版本化manifest/Blob SHA核验；当前Cloud Vault bootstrap尚未生产验收，不视为已部署依赖。
- **自动化边界**：仓库可在宿主启动且加载入口后自动提示/检查文件版本、身份声明、任务快照和规则元数据；仓库不能自行唤醒休眠AI。真实身份、模型本地运行证明、私有数据授权、跨账号隔离和生产写入仍需宿主/认证服务/安全审查。
- **当前状态**：仅完成蓝图与共享池契约设计候选；尚未修改 `AGENTS.md`、启动自检、preflight、测试、任务领取/编排、认证写入代码；没有证据证明任何新账号会自动读取或执行。
- **下一步**：先审阅设计；再按既定五阶段路线，优先对现有启动入口做最小接线和缺失标记负向测试；随后逐层验证任务领取的snapshot/rule metadata、盲输入隔离、独立运行与结果锁定。不得预建中央调度器或业务总门禁。

---

## 2026-12-29｜MAI-ACCOUNT-002 多AI独立推演与推荐来源隔离（文档设计候选，未实现）

- **规则ID**：`MULTI_AI_INDEPENDENT_INFERENCE_001`；权威设计见 `docs/blueprint.md` 第39.9节及 `docs/multi_ai_shared_pool_cloud.md` 第七节。
- **用户新增要求**：允许各小艺 Work 从云仓克隆代码到各自隔离沙箱，但不得沿用云仓/其他账号既有推荐作为自己的新推荐；必须基于共享池公共事实快照与U01–U29（29个单元）的规则要求，在各自实际可用的推理环境中独立分析，再提交自己的结果。
- **关键分层**：共享输入仅含公共事实、数据快照、来源/时间/质量标记和29单元规则包；共享输出保存各席位独立候选。其他AI推荐、理由、排序和共识结果不得进入盲测前输入；先锁定本席位输出，再揭盲比较。
- **77条历史记录边界**：现有记录为盘后历史公开输出整理/候选资料，不能因其位于云仓或被克隆到沙箱就认定为云仓自行推演或参与账号独立模型结果。保留原始来源；来源不清标记 `provenance_unknown`，不追溯改写。历史输出抽取/人工导入与独立推演分开统计。
- **模型边界（已纠正）**：本地部署不是参与资格的必要条件；本地模型、hosted API、平台托管模型均可参与。只有本地真实部署运行并有可复核证据时才标 `local_verified`；云端/平台托管按实际模式记录，Auto-Model未披露时标unknown，不得冒称本地或不同模型。
- **状态**：仅完成文档设计提案；未实现事实/推荐物理隔离、29单元编排、模型本地运行证明、结果锁定/揭盲、自动来源追踪或schema迁移；未改现有JSONL、业务代码、生产权限、调度、Secret、通知或U08。
- **下一步验收**：Owner审阅后，另行批准字段schema与输入包白名单；设计隔离测试和同快照双账号盲测协议；验证前不得宣称独立推演已上线。未向任何小艺账号派任务。

---

## 2026-12-29｜MAI-ACCOUNT-001 多AI多账号参与架构初稿（文档设计，待审阅）

- **能力映射**：`CAP-MAI-ACCOUNT-DIVERSITY`；权威设计见 `docs/blueprint.md` 第三十九节；沿用 `MULTI_AI_POOL_CONTRACT_001`、`MULTI_AI_SHARED_POOL_CLOUD_001` 与 `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`，不新建第二套共享池/反馈入口。
- **本轮基线**：xiaoyi-astock/main = `3cbc7588911b6718181c21afdf8c54bb408413a5`；文档候选分支 `gpt/multi-ai-account-pool-blueprint-20261229`。本条记录设计初稿，不代表已合并或已实现。
- **设计结论**：未来每个小艺 Work 账号作为独立账号席位登记；账号身份、平台身份、实际底层模型身份、上下文/个性化配置、任务配置和运行身份分别记录。不同账号不自动等于不同模型；Auto-Model 未披露实际模型时标记 UNKNOWN，不凭回答风格推断模型。
- **当前数据边界**：xiaoyi1 与 xiaoyi_duck 当前均登记为小艺 Work（Auto-Model）；首批两组均为 2026-12-28 盘后历史公开输出整理，不是盘中监控或实时资金/盘口验证。当前可确认多账号席位，模型独立性未验证。
- **设计新增**：同快照/同任务盲测、账号上下文隔离标记、基准分析/反向证据/风险审查等可轮换任务角色；分别评估共识、分歧、独有证据与T+1/T+3/T+5/T+10后续表现。禁止按账号数量投票或自动改变主系统评分、策略和阈值。
- **阶段状态**：`DESIGN_DRAFT`（文档候选）；未实现账号注册自动化、模型身份探测、独立编排、盲测流水线或预测质量统计。真实外部AI自动接入仍受既有五道安全门和Owner授权约束。
- **本轮续进展**：已在 `docs/multi_ai_shared_pool_cloud.md` 增补第六节“多账号身份与比较元数据（契约提案，尚未启用）”，明确账号/平台/模型/上下文/任务/运行与数据身份字段建议、模型身份未知枚举、同快照与盲测可比性、盘后/盘中/回放分层及不按账号数投票；明确不改现有 JSONL schema、写入器、导出器、幂等键和历史记录。该节为文档提案，不代表字段已实现或已进入生产。
- **下一步验收**：先审阅蓝图与元数据契约提案；若获准，再单独制定字段级 schema 迁移和兼容测试计划；随后才安排同一盘后快照的双账号盲测，并对账号差异、模型差异、上下文差异分别出具证据。
- **去重与边界**：历史PR #39/#54/#57已有多AI研究设计/代码候选，均未在本轮修改或合并；后续须以当前main逐项比较后选择性复用。未改业务代码、生产调度、阈值、Secret、外部调用、runtime-data或U08私有数据。

---

## 2026-12-29｜小艺鸭子加入多AI参与系统 + P0 调度方案评估 + runtime-data 重置发现（as_of 2026-12-29T00:20:00Z；source_main_sha: 477f6cde）

- **小艺鸭子（xiaoyi_duck）加入多 AI 参与系统**（Owner 指定）：云仓 `shared_pool/README.md` 成员表已登记（云仓 main `becdef8d`）；小艺仓 `docs/multi_ai_shared_pool_cloud.md` 成员表同步；**首批 2026-12-28 推荐 77 条已写入云仓**（`bae3f609`，`xiaoyi_duck_2026-12-28.md`，rule_version `xiaoyi_duck-outputs-v1`，同规格公开输出抽取）。
- **P0 调度方案评估**：方向正确（方案 A target_day 治本、C 推荐路径）；修正三点——①target_day 需覆盖 schedule 延迟直接触发路径（无 target_day 时按 CST 时刻推断上一交易日）；②方案 B 的 14:50 提前触发有数据时效缺陷（15:00 才收盘）；③验收"12-28 无 missing"不可达（见下条）。
- **runtime-data 被重置为单提交**（77dbb664）：12-28 上午 catchup 回执丢失 → P0 文档 12-28 missing=premarket 系审计假阴性（09:59 watchdog catchup 当日真实跑过）；auction/close/afterhours 为真实 missing。教训：回执历史勿依赖单分支、snapshot 写入禁 force。
- **08:20 外部兜底 tick 待验**（cron job 存活，昨天 15:50 最后 tick 正常）。

---
## 2026-12-29｜07:39–08:00 第四十三段：小艺1 12-28 全量推荐写入共享池（66 条）+ P0 调度方案（待 Owner 决策）（as_of 2026-12-29T00:00:00Z；source_main_sha: d57ddaa2）

- **第 4 项（多AI）**：用修复后的 `ci/multi_ai_xiaoyi1_emit.py --source outputs`（fresh_days=3、risk_note/reason 分离）读 12-28 的 13 个策略/研究单元公开输出 → 77 条（51 只标的）；写入共享池新增 66 条（11 条为首批同键去重），云仓 `shared_pool/recommendations.jsonl` 共 77 条；`xiaoyi1_2026-12-28.md` 追加第二批分布与明细。
- **第 1 项（P0 方案）**：`docs/audit/2026-12-29-p0-schedule-delay-and-day-attribution-plan.md`——现象/根因/方案 A(target_day 显式归属)/B(加 cron+延兜底)/C(组合)/验收指标/4 个待 Owner 决策点；本轮不改 cron/workflow/dispatch/日期语义。
- **边界**：共享池只追加结构化白名单（reason/risk_note ≤200 字）；不推通知、不改单元/阈值/调度。

---

## 2026-12-29｜07:24–07:40 第四十二段：GPT 8 项说法第三轮复核（对照 main 4cbc41f7）（as_of 2026-12-28T23:40:00Z；source_main_sha: 4cbc41f7）

- **云仓先行核对**：ai-cloud-workstation main 已含本轮 ERROR_BOX 冲突标记事故档案 + self_learning（local 待重推，网络抖动）。
- **复核结论**：属实 6（U13 25 只 / U14 data_date=null+collection_date_unverified / afterhours 01:40 跨时段跨日 / runtime-data 5 份回执 / 开放 PR 17 / 描述 27 vs 注册表 29）；不属实 1（PROGRESS 停在 12-28 且 #283/#284/#285 未登记——当前首行已是 12-29 第41段，三 PR 各出现 3/5/6 次）；已修复 1（PR #285 新鲜度 + risks/reason，已在 #287 修复）。
- **落盘**：`docs/audit/2026-12-29-gpt-gap-plan-verification.md` 追加「第三轮复核」表。
- **待 Owner**：仓库描述 27→29；cron/跨日归属调整；17 个存量 Draft PR 清理策略。
- **边界**：只读复核，不改 cron/阈值/Secret/通知。

---

## 2026-12-29｜06:56–07:10 第四十一段：修复 main PROGRESS.md 冲突标记残留（PR #287 事故）+ 防复发测试（as_of 2026-12-28T23:10:00Z；source_main_sha: 6db6ecc3）

- **事故**：PR #287 合并时 `PROGRESS.md` 顶部残留 git 冲突标记（7 个小于号 + HEAD / 等号分隔行 / 7 个大于号 + origin/main），main 第一行即冲突起始行；`docs/blueprint.md` 已手工解冲突，但 PROGRESS 冲突未解就被 `git add -A` 提交。
- **修复**：保留第40段 + 第39段两块，去标记；全仓 grep 无残留；新增 `tests/test_no_conflict_markers.py`（扫描根目录 md / docs / ci，防复发）；全量 825 tests OK。
- **教训**：合并冲突后必须全仓 grep 冲突起始标记复核再提交；不要用 `git add -A` 在未确认冲突已解时提交。

---

## 2026-12-29｜06:44–07:05 第四十段：GPT 8 项点名说法补充核查 + 小艺1 输出推荐新鲜度/语义修复（as_of 2026-12-28T23:05:00Z；source_main_sha: 5d8140c2）

- **第三十九段回执**：PR #286 已合并（merge `5d8140c2`）；源分支已删；CI 双绿。
- **补充核查（8 项）**：属实 6（U13 25 只宇宙、U14 data_date=null、afterhours 01:40 跨时段跨日、runtime-data 仅 5 份回执、开放 PR 17、描述 27 vs 注册表 29）；不属实 1（PROGRESS.md 停在 12-28——实际已到 12-29 第39段）；属实且本轮修复 1（PR #285 新鲜度 + risks/reason 语义）。
- **修复（PR #285 遗留）**：`ci/multi_ai_xiaoyi1_emit.py` 新增 `fresh_days`（默认 3 天，未来日期/超龄跳过）+ `extra.risk_note` 存 risks、`extra.reason` 只取 item.reason；测试 9 个；全量 **824 tests OK**；deployment/blueprint 同步。
- **待 Owner**：仓库描述 27→29（28 公共 + 1 私有 U08）；调度延迟/跨日归属调整。

---

## 2026-12-29｜06:32–06:55 第三十九段：GPT《框架缺口与优化方案》逐条核查（属实/部分属实/不属实/已修复）（as_of 2026-12-28T22:55:00Z；source_main_sha: d48faad）

- **第三十八段回执**：PR #285 已合并（merge `d48faad`）；源分支已删；CI 双绿；main 已同步。
- **核查方法**：只读——读 runtime-data 5 份回执、facts（fund_flow_daily / market_all）、21 个单元 outputs latest、u26 cases.jsonl；跑 schedule_coverage_audit / schedule_gap_now / unit_consensus_audit；查 Actions runs 与 issues。
- **结论（9 项）**：属实 4（U13 覆盖、U14 时间质量、调度稳定性、U26 样本）；部分属实 3（U28/U29、多AI协作、选股偏差）；不属实 1（稳定性专项检查已存在，但只读不告警）；优先级可调 1。
- **最重发现（P0）**：scheduled-run 实际触发比 cron 晚数小时（17:40Z vs 01:35Z）；afterhours 于 12-29 01:40 CST 才跑并记入 12-29 账 → 12-28 afterhours 永久 missing、12-29 afterhours 提前记账（跨日归属错位）。
- **已修复项**：共识审计字段（#284）、U29 coverage 白名单（#279）、共享池持久化（#282）、应跑未跑观察（#283）、小艺1 推荐生成（#284/#285）。
- **落盘**：`docs/audit/2026-12-29-gpt-gap-plan-verification.md`；PROGRESS 进度一览表新增核查结论表 + 阶段5 状态更新；blueprint 第三十七节。
- **边界**：只读核查；不改 cron/阈值/Secret/通知，不触发生产运行。

---

## 2026-12-29｜05:18–05:40 第三十八段：阶段5 第7项——小艺1 公开输出自动生成推荐（带公开理由）（as_of 2026-12-28T21:40:00Z；source_main_sha: 93efc1f9）

- **第三十七段回执**：PR #284 已合并（merge `93efc1f9`）；源分支已删；CI 双绿；main 已同步；云仓 SUCCESS_CASES + self_learning 已同步。
- **阶段5 第7项（实施）**：`ci/multi_ai_xiaoyi1_emit.py` 新增 `--source outputs`——读 13 个策略/研究单元最新公开输出，抽 recommend/candidate 强箱生成小艺1 推荐（rule_version=xiaoyi1-outputs-v1，extra.reason 取单元公开 risks ≤200 字）；排除 u08/u27/u29；默认 dry-run。
- **测试**：`tests/test_multi_ai_xiaoyi1_emit.py` 7 tests；全量 **822 tests OK**；deployment 第十四节入口表、blueprint 第三十六节同步。
- **实测**：12-28 的 u03/u06/u09 公开输出 → 37 条（u03 12 / u06 15 / u09 10）。
- **边界**：结构化推荐 + 公开理由短文本；runtime-data 中转仍不含 reason（reason 仅云仓导出）；不推通知、不改单元/阈值/调度。

---

## 2026-12-29｜05:10–05:30 第三十七段：阶段5 第6项——小艺1 共识推荐自动生成 + 共识审计字段兼容修复（as_of 2026-12-28T21:30:00Z；source_main_sha: 10fdc4ea）

- **第三十六段回执**：PR #283 已合并（merge `10fdc4ea`）；源分支已删；CI 双绿；main 已同步；云仓 SUCCESS_CASES + self_learning 已同步（含 stale base 处理）。
- **修复**：`ci/unit_consensus_audit.py` 只认 `unit_id` 而 U26 cases 用 `unit` → 生产 15 条 cases 恒 0 共识；改为两者都认，实测 groups 0 → 15。
- **阶段5 第6项（实施）**：新增 `ci/multi_ai_xiaoyi1_emit.py`（默认 dry-run，`--apply` 才写）——复用 consensus + `core.multi_ai_pool.append_recommendation`（白名单/幂等/U08 拒绝）；`tests/test_multi_ai_xiaoyi1_emit.py` 5 tests；全量 **820 tests OK**；deployment 第十四节入口表、blueprint 第三十五节同步。
- **实测**：12-28 生产 cases（u29×12 pending + u28×3 watch）→ planned=0（无重叠标的）；watch/pending 非强箱也不产出。
- **运行观察**：12-29 01:40 CST afterhours 组已运行（u22 success / u23 partial / u26 partial new_cases=15 / u27 success），U26 cases 恢复增长。
- **边界**：只追加结构化推荐，无自由文本；不改单元/阈值/调度/通知。

---

## 2026-12-29｜04:59–05:15 第三十六段：阶段5 第5项实施——调度“应跑未跑”实时只读观察（ci/schedule_gap_now.py）（as_of 2026-12-28T21:15:00Z；source_main_sha: 72cb930c）

- **第三十五段回执**：PR #282 已合并（merge `72cb930c`）；源分支已删；CI 双绿；main 已同步；云仓 SUCCESS_CASES + self_learning 已同步（首次 push 网络失败，重试成功并 ls-remote 校验）。
- **阶段5 第5项（实施）**：新增 `ci/schedule_gap_now.py`（只读）——解析 ACTIVE_SCHEDULE_MAP cron，按给定北京日期算每组到期时刻；done（含 watchdog 补跑）/ pending / overdue（到期+grace 20 分钟）；复用 schedule_coverage_audit 的 load_receipts/_watchdog_covers/expected_groups；`tests/test_schedule_gap_now.py` 6 tests；全量 **815 tests OK**；deployment 第十四节审计入口、blueprint 第三十四节同步。
- **实测**：12-28 三份回执 + now=2026-12-28T14:40Z → overdue=[premarket, auction, afterhours]；intraday/daily/prelayout=done（close 组无独立 cron，不在到期表）。
- **边界**：只读观察，不调 GitHub/不改调度/不触发运行/不告警。

---

## 2026-12-28｜22:35–22:55 第三十五段：阶段5 第4项实施——多AI共享池跨 workflow 持久化（snapshot 白名单中转）+ 对比闭环实测（as_of 2026-12-28T14:55:00Z；source_main_sha: eb6d1943）

- **第三十四段回执**：PR #281 已合并（merge `eb6d1943`）；源分支已删；CI 双绿；main 已同步。
- **阶段5 第4项（实施）**：`ci/snapshot.py` 新增 `_stage_multi_ai_pool()`——save 时把 `data/multi_ai_pool/recommendations.jsonl` 按结构化白名单中转（仅 ai_id/unit_id/data_date/symbol/name/box/score/model/rule_version/created_at，**丢弃 reason/extra 自由文本**，拒绝 U08）；restore 沿用 `git checkout FETCH_HEAD -- data` 自动带回；`tests/test_snapshot_multi_ai_pool.py` 4 tests；全量 **809 tests OK**；deployment 第三节、blueprint 第三十三节同步。
- **对比闭环实测（只读）**：云仓小艺1 11 条 + runtime-data 12-28 u01/u03/u06/u09 公开输出 → `ci/multi_ai_compare_audit.py`：agreements=11、ai_only=0、xiaoyi_only=92（只读对比不裁决）。
- **边界**：公开中转仅结构化字段，无自由文本/无 U08/凭证；不改单元行为/评分/阈值/cron/Secret/通知。

---

## 2026-12-28｜22:20–22:35 第三十四段：12-28 调度覆盖只读审计实测（afterhours 缺失确认）+ 第三十三段回执（as_of 2026-12-28T14:35:00Z；source_main_sha: 273ad231）

- **第三十三段回执**：PR #280 已合并（merge `273ad231`）；源分支已删；CI unit-tests + Compare 双绿；main 已同步。
- **实测**：用 12-28 runtime-data 三份回执（intraday 17:40 / daily 17:50 / prelayout 18:03）跑 `ci/schedule_coverage_audit.py --logs-dir /tmp/rt_logs --date 2026-12-28`：trading_day=True；ok=daily/intraday/prelayout；**missing=afterhours/auction/close/premarket**（duplicate 0）。
- **判定**：afterhours（15:10）确认无回执 → u22/u23/u26/u27(afterhours) 未运行、U26 cases 未增长；premarket/auction/close 无回执（由外部 watchdog dispatch 补跑或未落回执）。属 P0 观察项，是否手动 dispatch afterhours 需 Owner 决策（本轮未擅自触发）。
- **下一步候选**：① 多AI共享池跨 workflow 持久化（白名单、不含 reason）；② 共享池对比闭环实测；③ 调度"应跑未跑"实时提醒；④ 明日观察 afterhours 是否补跑。

---

## 2026-12-28｜22:15–22:30 第三十三段：阶段5 第3项实施——U27 通知 outbox 只读审计（ci/notification_outbox_audit.py）（as_of 2026-12-28T14:30:00Z；source_main_sha: 85ce299d）

- **第三十二段回执**：PR #279 已合并（merge `85ce299d`）；源分支已删；CI unit-tests + Compare 双绿；main 已同步。
- **阶段5 第3项（实施）**：新增 `ci/notification_outbox_audit.py`（只读）——按 day 汇总 outbox 消息数 / status / final_status / 通道 attempts 分布 / queued 列表与最老 queued 等待时长；不发送、不改回执、不联网、不输出正文（只输出元数据）；`tests/test_notification_outbox_audit.py` 6 tests；deployment 第十四节审计入口、blueprint 第三十二节同步。
- **真实数据实测**：12-28 outbox 4 条 → 3 accepted（qq_email）+ 1 queued（created 09:42Z，age 4.6h，窗口外 defer，待明日窗口判 stale/accepted）。
- **边界**：只读观测非门禁；不改通知开关/窗口/通道优先级/发送行为；不读 U08。

---

## 2026-12-28｜22:00–22:15 第三十二段：阶段5 第2项实施——U29 coverage 两层白名单补登记（partial 可归因）（as_of 2026-12-28T14:15:00Z；source_main_sha: a4349619）

- **第三十一段回执**：PR #278 已合并（merge `a4349619`）；源分支已删；CI unit-tests + Compare PR base/head 双绿；main 已 ff 同步（shallow depth=1，`git reset --hard origin/main`）。
- **阶段5 第2项（实施）**：`u29_early_risk` 的 coverage 被两层白名单剥空（回执 coverage={} / 公开输出 coverage={}）→ 补登记 6 键（source_units_expected / source_units_available / watch_count / pending_count / market_fact_date / limitation）到 `core/pool.py` `_PUBLIC_NESTED_FIELDS` 与 `ci/snapshot.py` `_safe_ci_coverage`；新增 `tests/test_u29_coverage_visibility.py` 4 tests；全量 **799 tests OK**；blueprint 第三十一节同步。
- **真实依据**：12-28 daily 回执 u29_early_risk status=partial written=12 coverage={}；`shared_pool/outputs/u29_early_risk/latest.json` payload.coverage={}（watch 0 / pending 12）。
- **文档**：`docs/self_learning/2026-12-28-u29-coverage-whitelist-fix.md`；deployment 第十四节共享单一源补注。
- **边界**：只补可见性，不改 U29 逻辑/评分/阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜21:20–21:50 第三十一段：阶段5 第1项实施——多 AI 共享池云仓落地 + 小艺1 加入（MULTI_AI_SHARED_POOL_CLOUD_001）（as_of 2026-12-28T13:50:00Z；source_main_sha: 7dd55cc4）

- **第三十段回执**：本轮为断点续作（上一轮在读取 notifications 代码时中断）；确认无未提交改动后继续，未重复已完成工作。
- **阶段5 第1项（实施）**：新建 `docs/multi_ai_shared_pool_cloud.md`（规则ID `MULTI_AI_SHARED_POOL_CLOUD_001`）——云仓 `ai-cloud-workstation/shared_pool/` 共享池位置/字段/边界；新建 `ci/multi_ai_pool_export.py`（只读导出：读本地 `data/multi_ai_pool/recommendations.jsonl`，白名单归一化，拒绝 U08/非法 ai_id/symbol/box/未知字段，`reason`≤200字，输出 JSONL + Markdown；**不联网、不写云仓、不 mkdir**）；`tests/test_multi_ai_pool_export.py` 9 tests；全量 **795 tests OK**。
- **小艺1 加入**：ai_id `xiaoyi1`（小艺1，小艺Work），首批 2026-12-28 推荐写入云仓 `shared_pool/recommendations.jsonl` + 可读版 `shared_pool/xiaoyi1_2026-12-28.md`（来源 runtime-data 12-28 公开输出 u01/u03/u06/u09；理由为公开事实描述，不构成买卖建议）。
- **文档同步**：blueprint 新增第三十节；deployment 第十四节审计入口加 `ci/multi_ai_pool_export.py`；self_learning 新增 `2026-12-28-gap-check-v2-and-multi-ai-cloud-pool.md`。
- **边界**：未改单元行为/阈值/cron/Secret/通知/U08；安全五道门状态不变（真实身份认证未实现，本批为 Owner 授权下人工写入，不声称开放自动化外部写入）。

---

## 2026-12-28｜21:20–21:40 第三十段：现状缺口核查（v2）与下步迭代建议报告（as_of 2026-12-28T13:40:00Z；source_main_sha: 7dd55cc4）

- **基线**：main `7dd55cc4`（PR #277 后）；runtime-data `b0dffbb7`；open PR 17（16 Draft + #111）；远程分支 22；`registry.UNITS=29/PLANNED=29`；全量 786→795 tests OK。
- **核查结论**：阶段4 第1–9项全部完成；12-28 回执仅 3 份（intraday 17:40 / daily 17:50 / prelayout 18:03）。
- **P0 缺口**：① afterhours 组（15:10）今日未运行（无 `ci_afterhours_*.json`、runtime-data 无 `u26_learning` 目录 → U26 cases 未增长）；② schedule 事件仍延迟/缺失（今日 7 次 schedule 事件，早盘靠外部 watchdog dispatch 16 次补跑；prelayout 实际 18:03 窗口外）；③ U28 T1 仍待复核（`broad_path_status=warming_up`）。
- **P1 缺口**：u13/u04/u29 partial 归因；u14 `market_all` `date_basis=cross_source_sampled`/`source_timestamp=missing`；U27 outbox 今日 4 条（3 accepted qq_email，1 queued 17:42 待明日窗口）；多AI共享池无持久层（本轮已部分解决）；指纹回灌/周报自动化未验证。
- **下步候选（阶段5）**：① 多AI共享池云仓落地（本轮已做）；② 共享池跨 workflow 持久化评估；③ U27 outbox 只读审计；④ 调度覆盖"应跑未跑"实时观测；⑤ U29 partial 归因；⑥ E-163 根因继续观察。
- **详细报告**：`docs/self_learning/2026-12-28-gap-check-v2-and-multi-ai-cloud-pool.md`。

---

## 2026-12-28｜21:05–21:20 第二十九段：阶段4 第9项实施——单元产出健康度只读看板 ci/unit_health_dashboard.py（as_of 2026-12-28T13:20:00Z；source_main_sha: 55c6141）

- **第二十八段回执**：PR #276 已合并（merge `55c6141`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR；CI unit-tests + branch freshness 双绿；远程 main HEAD 已回读校验（`55c614155a99`）。
- **阶段4 第9项（实施，蓝图第十九段候选第5项）**：新增 `ci/unit_health_dashboard.py`（只读）——聚合 `data/logs/ci_*.json` 单元运行回执：每单元 status 分布 / last_seen / last_status / fact_freshness（kind→data_date+三态 same_day/stale/unknown，参照最近交易日，日历未知整体 unknown）；`uses_facts_drift_units` 复用 `ci/unit_fact_dependency_audit.py` 静态扫描单一源；窗口过滤按回执内 `started_at` 字段而非文件名（**文件名后缀容忍**，吸收 12-27"回执文件名带后缀被漏读"教训）；无回执 `status: no_data`。+11 tests（fact_id 解析 / 状态聚合 / 三态新鲜度 / 窗口+后缀+损坏文件 / 漂移视图 / 看板形态），全量 **786 tests OK**；deployment 第十四节审计入口、blueprint 第二十九节同步。
- **真实数据实测**：runtime-data 分支 12-28 三份回执 → 20 单元回执聚合：u01-u03 success、u04 partial、facts 全 same_day、漂移 0。
- **边界**：只读观察不裁决；未改单元行为/阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜21:00–21:25 第二十八段：阶段4 第8项实施——U29 风险线索只读标注接入个股策略单元（U29_RISK_FLAG_ANNOTATION_001）（as_of 2026-12-28T13:25:00Z；source_main_sha: 5d8c8ee）

- **第二十七段回执**：PR #275 已合并（merge `5d8c8ee`）；远程分支 22 = main + runtime-data + 20 open PR。
- **阶段4 第8项（实施，蓝图第十九段候选第4项）**：新建 `core/risk_annotation.py` 共享单一源——`read_u29_record()`（只读 U29 公开输出、异常静默）、`build_u29_flags()`（symbol→box/data_date/freshness，watch 优先 pending，三态新鲜度与 U28 语义一致）、`annotate_u29_risk()`（就地修改已存在 evidence dict 写 `u29_risk_flag` + source_ids 追加来源；score/box/risks/invalid_conditions 一概不动）；`core/pool.py` `_PUBLIC_EVIDENCE_FIELDS` 白名单新增 `u29_risk_flag`。
- **接入单元**：u01/u02/u03/u04/u06（含各 fallback 路径），coverage 新增 `u29_risk_flag_matched_items`；u05 市场级观察（symbol=ENV:MARKET）无个股命中可能，不接入。U28 既有 `_attach_u29_context` 不回改（行为已有测试固化，差异有意保留，见 blueprint 28.3）。
- **测试**：新增 `tests/test_u29_risk_annotation.py` 18 tests（纯函数 12 / 白名单 2 / 静态守卫 3 / u03 行为级 2），全量 **775 tests OK**；deployment 第十四节共享单一源行、blueprint 第二十八节同步。
- **边界**：只读标注不阻断；未改评分/阈值/cron/Secret/通知/U08；不构成风险认定或买卖建议。

---

## 2026-12-28｜23:35–23:50 第二十七段：分支-主干一致性审计接入 CI 自动运行（branch-parity-audit.yml）（as_of 2026-12-28T15:50:00Z；source_main_sha: 0cef2f9e）

- **第二十六段回执**：PR #274 已合并（merge `0cef2f9e`）；源分支已删；远程分支 22；实测 branch_parity status=pass（own 0 漂移、工作区干净、legacy_diverged 21）；私仓 SUCCESS_CASES 已追加（`05344bb6`）。
- **CI 接入**：新增 `.github/workflows/branch-parity-audit.yml`（main push + workflow_dispatch，fetch-depth 0，只读，上传 JSON artifact，不写 runtime-data、不改分支）。
- **边界**：未改行为/阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜23:15–23:35 第二十六段：阶段4 第7项——分支-主干一致性只读审计 ci/branch_parity_audit.py（as_of 2026-12-28T15:35:00Z；source_main_sha: 84a71dc3）

- **第二十五段回执**：PR #273 已合并（merge `84a71dc3`）；源分支已删；远程分支 22。push 网络失败重试成功（经验已入 self_learning）。
- **阶段4 第7项（实施）**：新增 `ci/branch_parity_audit.py`（只读）——local main vs origin/main、工作区干净度、每分支 ahead/behind；own 分支 diverged 告警，legacy（origin/gpt/*、runtime-data）只记录不告警；不 rebase/不 merge/不 force-push/不删分支。+5 tests，全量 **757 tests OK**；deployment 第十四节审计入口同步。
- **实测**：own 分支 0 diverged；21 个 legacy 记入 legacy_diverged。
- **边界**：只读审计；未改行为/阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜22:55–23:15 第二十五段：阶段4 第6项实施——多 AI 推荐 vs 小艺单元输出对比只读审计（as_of 2026-12-28T15:15:00Z；source_main_sha: a738b5f7）

- **第二十四段回执**：PR #272 已合并（merge `a738b5f7`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **阶段4 第6项（实施）**：新增 `ci/multi_ai_compare_audit.py`——读 multi_ai_pool 推荐与 shared_pool 公开输出，按 (unit_id, data_date, symbol) 比较 box 集合，输出 agreements / ai_only / xiaoyi_only；只读、不裁决优劣、不改策略/阈值、不下单、不推通知；无数据时 `status: no_data`。+3 tests，全量 **752 tests OK**；deployment 第十四节审计入口同步。
- **意义**：多模型推演结果对比 → 自我升级参考的只读入口已就位（不自动改策略）。
- **边界**：只读审计；未接入外部 AI；未改行为/阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜22:25–22:55 第二十四段：阶段4 第5项实施——多 AI 共享池（core/multi_ai_pool.py，安全边界内最小实现）（as_of 2026-12-28T14:55:00Z；source_main_sha: 5734549d）

- **第二十三段回执**：PR #271 已合并（merge `5734549d`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **多 AI 共享池（实施）**：新增 `core/multi_ai_pool.py` + `docs/multi_ai_pool_contract.md`（MULTI_AI_POOL_CONTRACT_001）——存储 `data/multi_ai_pool/recommendations.jsonl`；只读 `read_public_digest()`（U10/U12/U13/U15 公开摘要白名单）+ `read_u29_observations()`；只写 `append_recommendation()`（扁平白名单、幂等、拒绝 U08/嵌套/自由文本/凭证）；**不 import notifications、不写 U27 outbox**；blueprint 新增第二十七节；+8 tests，全量 **749 tests OK**。
- **边界**：未接入外部 AI 写入入口（无真实 AI 调用/无外部认证）；未改行为/阈值/cron/Secret/通知/U08；不产生买卖建议、不覆盖主单元输出。
- **历史渊源**：PR #54/#29/#57 open draft（raw_opinion/自由文本/身份认证不满足安全边界）→ 本实现为无自由文本最小版。

---

## 2026-12-28｜22:00–22:25 第二十三段：阶段4 第4项实施——单元-模型适配分配表（因材施教，基于私仓实测排名）（as_of 2026-12-28T14:25:00Z；source_main_sha: 0484e27e）

- **第二十二段回执**：PR #270 已合并（merge `0484e27e`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **模型台账核查（私仓）**：ai-cloud-workstation 历史实测（UTC 2026-12-13，commit `ab093e5b`）——sf-qwen3-8b 85/100（4/4 完整）、sf-glm-4-9b 71/100（4/4）、zhipu-glm-4-flash 33/100（4/4）；sf-glm-z1-9b 仅 partial（超时）；NVIDIA 5 条 developer 仅隔离开发测试；混元 hy4-flash/GLM-5.4 为一次性额度不可用；Cloudflare 用户已排除。baseline v1.0 明确旧分数仅历史初筛、不得正式排名。
- **registry 现状**（free-ai-resource-hub v1.2.0，41 条）：enabled 6 = sf-glm-z1-9b（permanent）+ NVIDIA 5 条（developer）；实测最高的 sf-qwen3-8b / sf-glm-4-9b / zhipu-glm-4-flash 均 enabled=false。
- **阶段4 第4项（实施）**：新建 `docs/model_assignment.md`（规则ID `UNIT_MODEL_ASSIGNMENT_001`）——实测依据+限定、准入过滤（permanent/periodic 且 mainland 已验证）、分配表（策略解释/情报证据→sf-qwen3-8b；复盘/案例归类/代码审查→sf-glm-4-9b；通知格式→zhipu-glm-4-flash；长文本待实测；算术/评分/回测不分配模型；交易决策禁止任何模型）、用错位置发现、启用前置条件；blueprint 新增第二十六节指向该表；+4 tests（文档条款/blueprint 引用/units 无模型调用路径/首选备选列无排除项），全量 **741 tests OK**。
- **关键事实**：xiaoyi-astock 当前**无任何 LLM 调用**（31 单元均确定性计算）——本表为候选路由建议，未接入生产、默认关闭。
- **边界**：纯文档+静态守卫；未改行为/阈值/cron/Secret/通知/U08；未调用任何模型 API。

---

## 2026-12-28｜21:40–22:00 第二十二段：阶段4 第3项实施——跨单元共识度只读审计 ci/unit_consensus_audit.py（as_of 2026-12-28T14:00:00Z；source_main_sha: 62234e5b）

- **第二十一段回执**：PR #269 已合并（merge `62234e5b`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **阶段4 第3项（实施）**：新增 `ci/unit_consensus_audit.py`——读 U26 cases.jsonl，按 (symbol, pick_date) 聚合单元数与 boxes，输出 `consensus`（>=2 单元同标的同日）、`strong_units`（recommend/candidate）；缺失文件优雅输出 `status: no_data`；**只读观察：不产生信号、不投票、不覆盖任何单元**；`--min-units` 可调。+4 tests，全量 **737 tests OK**；deployment 第十四节审计入口同步。
- **设计说明**：本地无生产 cases.jsonl（仅 test），工具支持 `--cases` + 合成数据测试；未改 U26 行为/账本格式。
- **边界**：只读审计；未改行为/阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜21:15–21:40 第二十一段：阶段4 第2项实施——optional_facts 语义 + uses_facts 漂移收口（as_of 2026-12-28T13:40:00Z；source_main_sha: 373cf770）

- **第二十段回执**：PR #268 已合并（merge `373cf770`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **阶段4 第2项（实施）**：`core/unit.py` 新增 `optional_facts`（可选依赖：selfcheck 只记录 `fact_x_optional_available` 不置 ok=False；`uses_facts` 硬检查行为不变）；5 单元补声明（u05: indexes；u11: boards_concept/boards_industry；u13: fund_flow_daily；u14: market_all/market_kline_daily/market_kline_minute_index；u17: market_all）——依据：这 5 处 read 均为 `or {}` 容错读取；audit 改为声明集 = uses_facts ∪ optional_facts，漂移归零；governance_manifest 输出 optional_facts。+6 tests，全量 **733 tests OK**。
- **验证**：`unit_fact_dependency_audit.py --drift-only` → drifted units: 0；selfcheck 语义测试（optional 缺不失败 / uses 缺仍失败 / optional 存在报 data_date）。
- **边界**：未改任何单元运行行为/阈值/cron/Secret/通知/U08；仅声明语义与审计。

---

## 2026-12-28｜20:55–21:15 第二十段：阶段4 第1项实施——评估阈值单一源 core/eval_thresholds.py（as_of 2026-12-28T13:15:00Z；source_main_sha: 89259993）

- **第十九段回执**：PR #267 已合并（merge `89259993`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **阶段4 第1项（实施）**：新建 `core/eval_thresholds.py`（`WIN_THRESHOLD=3.0`、`LOSE_THRESHOLD=-3.0`）；u24/u26 的 `default_params` 与 `p.get` 默认值改引用常量（u25 无阈值参数不加 import）；+3 tests（值/默认参数/无硬编码 3.0）；deployment 第十四节单一源行同步。全量 **727 tests OK**。
- **行为**：数值不变（3.0/-3.0），仅单一源化；params 仍可覆盖。
- **边界**：未改阈值数值/行为/cron/Secret/通知/U08。

---

## 2026-12-28｜20:35–20:55 第十九段：阶段3 全部完成回执 + 中断续传案例记录 + 阶段4 构思（小单元协同）（as_of 2026-12-28T12:55:00Z；source_main_sha: 26fcb8a8）

- **第十八段回执**：PR #266 已合并（merge `26fcb8a8`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **阶段3 三条全部完成**：第10条 U15/U29 PIT 边界（PR #264 `4911afa4`）、第11条 U26 多 AI 安全边界（PR #265 `302b9b05`）、第12条 120/240 长周期评估（PR #266 `26fcb8a8`）；全量 724 tests OK。
- **特殊情况记录**：新增 `docs/self_learning/2026-12-28-interrupt-resume-and-push-retry.md`（规则 INTERRUPT_RESUME_CHECKLIST_001）——五步只读核对（本地 commit 不丢 / ls-remote 验分支 / PR+check-runs 结论 / ff-only 同步 / 分支数=22）；同步写入私仓 ai-cloud-workstation `ERROR_BOX.md` + `SUCCESS_CASES.md`（main `51aec89a`）。
- **下一步构思（阶段4 候选：小单元协同优化）**：
  1. **评估阈值单一源**：`win_threshold=3.0 / lose_threshold=-3.0` 在 u24/u25/u26 重复硬编码（8 处引用）——抽 `core/horizons.py` 同级常量或 `core/eval_thresholds.py`，与 HORIZONS 同一套单一源模式。
  2. **uses_facts 漂移评估修正**：S-08① 发现 5 单元声明漂移（u05/u11/u13/u14/u17）——先评估 selfcheck 硬检查影响（可引入 `required_facts` 子集语义），评估后再改。
  3. **跨单元共识度观察（只提示不下单）**：同一 symbol 同时进入多个策略单元的 recommend/candidate 时，在 U26 案例账本/公开摘要里标 `consensus_units` 计数；不新增投票/覆盖语义。
  4. **U29 风险标注接入策略单元 evidence**：策略单元输出中若 symbol 命中 U29 watch/pending，只在 evidence 标注 `u29_risk_flag`（只标注不阻断、不改评分）。
  5. **单元产出健康度看板（只读）**：每单元 success/partial/failed 率 + facts 新鲜度 + uses_facts 漂移，汇总为一份只读审计入口（复用 run receipts）。
- **边界**：本段仅记录案例+构思；未改代码/生产。

---

## 2026-12-28｜20:10–20:35 第十八段：阶段3 第12条实施——120/240 日长周期评估扩展（共享单一源 core/horizons.py）（as_of 2026-12-28T12:35:00Z；source_main_sha: 302b9b05）

- **第十七段回执**：PR #265 已合并（merge `302b9b05`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **阶段3 第12条（实施）**：新建 `core/horizons.py`（单一源 `HORIZONS = (3,5,10,20,60,120,240)`、`MATURITY_HORIZON = 60`）；u24_weekly_review / u25_monthly_review / u26_learning 三单元改为 import（删除本地重复定义）；清除硬编码 `["60"]`/`.get("60")` 改 `MATURITY_HORIZON`；u24 白名单 `{"3","5","10","20","60"}` 改动态 `{str(h) for h in HORIZONS}`（否则 120/240 被静默过滤）。+4 tests（值/同对象/无硬编码60/长周期 pending），全量 **724 tests OK**。
- **行为边界**：`matured`/`case_status` 仍按 60 日口径（不随扩展改变门控语义）；120/240 在交易日不足时保持 `pending`（`insufficient_future_trading_days`），不补造；缺失日/重复日/日历 unknown 处理不变。
- **文档同步**：blueprint U24/U26 评估窗口、PROGRESS U26 行、deployment 第十四节新增“共享单一源（core/ci）”一行。
- **边界**：未改阈值/cron/Secret/通知/U08；未改 matured 口径。

---

## 2026-12-28｜19:55–20:10 第十七段：阶段3 第11条实施——U26 多 AI 比较安全边界权威文档 + 静态守卫（as_of 2026-12-28T12:10:00Z；source_main_sha: 4911afa4）

- **第十六段回执**：PR #264 已合并（merge `4911afa4`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **阶段3 第11条（实施）**：新建 `docs/multi_ai_comparison_safety_boundary.md`（规则ID `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`）——五道安全门（真实身份认证/来源授权+字段级schema/文本DLP+大小限制/U08隔离/隔离测试）、允许与禁止清单、当前状态表（前置条件均未实现→不开放外部 AI 生产接入；多 AI 候选 PR #39/#54/#57/#29 保持 open draft 未移植不得整支合并）；配套 `tests/test_multi_ai_comparison_safety.py`（4 tests 静态守卫：文档条款、上位规则入口、生产单元无 raw_opinion 裸写路径、U26 不自动改写策略）。全量 **720 tests OK**。
- **调研结论**：上位规则 `RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001` 已在 AGENTS.md + preflight 标记 + 测试中；当前 main 生产单元无 raw_opinion 持久化路径；u26_learning 保持“No strategy rules are rewritten automatically”。无代码缺口——本条为边界文档化+静态固化。
- **边界**：纯文档+静态守卫；未改行为/阈值/cron/Secret/通知/U08；未移植任何多 AI 候选代码。

---

## 2026-12-28｜19:35–19:55 第十六段：阶段3 第10条实施——U15/U29 PIT 与数据资格边界权威文档 + 静态守卫（as_of 2026-12-28T11:55:00Z；source_main_sha: ced7a10a）

- **第十五段回执**：PR #263 已合并（merge `ced7a10a`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **阶段3 第10条（实施）**：新建 `docs/pit_data_qualification.md`（规则ID `PIT_DATA_QUALIFICATION_BOUNDARY_001`）——三时间概念（source_available_at/collected_at/消费回执）、通用红线、U15 边界（源白名单/字段最小化/as_of 截断/future与unknown时间条目隔离/naive 拒绝/逐源状态）、U29 边界（research_only_not_pit_complete/事件时间证据 UNKNOWN/三轴分离/只读共享池不读私有库）、数据资格词表、守卫清单；配套 `tests/test_pit_data_qualification.py`（8 tests 静态守卫，防未来回归悄悄放宽）。全量 **716 tests OK**。
- **调研结论（先验代码再写文档）**：U15 PIT 守卫已完整（`core/sources.py::global_news`：as_of cutoff、future_item_count/unknown_time_item_count 隔离、`_news_datetime` 默认拒 naive、date-only=上海当日 EOD）；U29 数据集 `data/research/u29_st_lifecycle_events.json` 保持 `research_only_not_pit_complete`、事件 first_public_at/collected_at/system_discovered_at/system_consumed_at 均为 UNKNOWN。**未发现需改代码的缺口**——本条为边界文档化+静态固化，未改行为。
- **边界**：纯文档+静态守卫测试；未改行为/阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜19:25–19:35 第十五段：P5 前三项完成回执 + 下一步构思（阶段3 候选拆解）（as_of 2026-12-28T11:35:00Z；source_main_sha: 4cdd1afd）

- **第十四段回执**：PR #262 已合并（merge `4cdd1afd`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **P5 前三项全部完成**：S-08② 共享判定函数（PR #260 `95679ad4`）、S-08③④ 白名单单一源+quality 契约（PR #261 `2a99c57d`）、S-08① 依赖矩阵审计（PR #262 `4cdd1afd`）；全量 708 tests OK。
- **下一步构思（阶段3 候选拆解，待逐条调研后实施）**：
  1. **第10条 U15/U29 PIT 边界**：先调研——U15 全球新闻的发布时间约束（as_of 隔离现状）、U29 风险研究的数据资格标注；产出边界文档 + 必要守卫（若发现无 PIT 约束的路径）。
  2. **第11条 U26 多 AI 比较安全边界**：历史遗留——多 AI 比较输出的安全边界（只提示不下单/不误导/数据资格标注）梳理与补齐。
  3. **第12条 120/240 日长周期评估**：评估窗口从 3/5/10/20/60 日扩展至 120/240 日（历史数据长度/日历覆盖/缺失日处理前置条件核实）。
  4. **待评估**：S-08① 发现的 5 单元 uses_facts 声明漂移（改声明=改变 selfcheck 硬检查行为，需单独评估）。
- **明日（12-29）阶段0 观察清单（不变）**：① u14 盘中 cross_source_sampled 自然回执与下游生效；② PushPlus-first 首条真实通知 attempt channel；③ 兑底 cron 自然 tick 双回执 + `ci/external_watchdog_health.py --days 2` 首日数据；④ 12-31 前确认私仓额度。
- **边界**：纯构思记录；未改代码/生产。

---

## 2026-12-28｜19:10–19:25 第十四段：P5 第3项实施——S-08① 单元-事实依赖矩阵只读审计（as_of 2026-12-28T11:25:00Z；source_main_sha: 2a99c57d）

- **第十三段回执**：PR #261 已合并（merge `2a99c57d`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **S-08① 依赖矩阵审计（实施）**：新增 `ci/unit_fact_dependency_audit.py`——静态扫描 units/*.py 的 `facts.read_fact` 调用（字面量 + f-string 动态模板），输出“单元→事实种类”矩阵与 `uses_facts` 声明漂移（声明未读/读了未声明）；`--drift-only` 仅输出漂移；只读、退出码恒 0。+6 tests，全量 **708 tests OK**。
- **审计首次运行发现（只报告未擅改）**：31 个单元中 **5 个存在声明漂移**（read_not_declared）：u05_ecosystem（indexes）、u11_theme_sentiment（boards_concept/boards_industry）、u13_fund_flow（fund_flow_daily）、u14_market_feed（market_all/market_kline_daily/market_kline_minute_index）、u17_auction（market_all）。**未改声明的原因**：`uses_facts` 被 `core/unit.py::selfcheck()` 用作新鲜度硬检查（声明了就要求 fact 存在），补全声明会改变自检行为，属行为调整需单独评估（记入待评估）。
- **用途**：上游 fact quality 字段变更时一条命令定位受影响消费方（替代本轮人工 grep）；deployment.md 第十四节审计入口已同步。
- **边界**：只读审计工具+测试+文档；未改 units 声明/行为/阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜18:50–19:10 第十三段：P5 第2项实施——S-08③ 回执白名单单一源 + S-08④ quality 字段契约登记（as_of 2026-12-28T11:10:00Z；source_main_sha: 95679ad4）

- **第十二段回执**：PR #260 已合并（merge `95679ad4`）；源分支已删；远程分支 22 = main + runtime-data + 20 open PR。
- **S-08③ 回执白名单单一源**：新建 `ci/receipt_fields.py`——`MARKET_ALL_SUMMARY_FIELDS`（治理摘要）/`MARKET_ALL_SNAPSHOT_FIELDS`（snapshot = summary + quality_status）唯一源；governance_summary.py 与 snapshot.py 改为 import 复用（均带直跑/测试双路径 import 兼容）。
- **S-08④ quality 字段契约登记**：新建 `docs/quality_field_contract.md`（9 字段登记表：字段/类型/含义/引入/消费方）+ `tests/test_quality_field_contract.py`（4 tests：白名单 ⊆ 契约表、snapshot ⊇ summary 等）——防白名单静默丢弃（本轮 date_verification 嵌套 dict 踩坑的直接守卫）。
- **验证**：全量 **702 tests OK**（698+4）；两脚本直跑路径验证（governance_summary --help exit 0；snapshot 打用法 exit 1 为原有行为）；preflight pass。
- **边界**：纯重构+契约文档/静态测试；未改行为/阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜18:35–18:50 第十二段：P5 第1项实施——S-08② 共享市场证据判定函数 + 大蓝图构思优化（as_of 2026-12-28T10:50:00Z；source_main_sha: 5bbae1c6）

- **第十一段回执**：PR #259 已合并（merge `5bbae1c6`）；源分支已删；远程分支统一 22 = main + runtime-data + 20 open PR。
- **S-08② 共享市场证据判定（实施）**：新增 `core/market_evidence.py`——`has_current_date_evidence()` 单一实现承载“当日市场快照日期证据”语义（两条合法路径：原生 source_timestamp / cross_source_sampled+verified）；u13 `market_fact_current` 与 run_group `_market_feed_observation_complete` 改为同源调用（各保留自己的额外门：u13 的 market 存在；run_group 的 basis 白名单、len≥19、未来时间防护、symbols/status）。+10 tests（`test_market_evidence.py`），全量 **698 tests OK**（原有 u13/run_group 回归全绿）。
- **大蓝图构思优化（写入一览表）**：
  - **双共享原则**：共享事实池（facts）之外，跨单元判定语义也应收敛到 core 共享模块（证据判定/质量门槛/日期口径）——「事实共享 + 判定共享」，同一语义只写一次（本轮 S-08② 起步）。
  - **契约化演进**：quality 字段契约表 + 回执白名单单一源（S-08③④）——新增字段有登记、有静态守卫，防静默丢失。
  - **依赖可见**：单元-事实依赖矩阵（S-08①）——上游 quality 变更自动定位消费方，替代人工 grep。
  - **观察闭环**：只读审计工具（schedule_coverage_audit / external_watchdog_health / 后续依赖矩阵）→ 数据驱动降频/调参决策，而非拍脑袋。
  - **阶段3 待推**：U15/U29 PIT 边界、U26 多 AI 安全边界、120/240 日长周期评估。
- **边界**：纯重构+测试（行为等价，原有回归全绿）；未改阈值/cron/Secret/通知/U08。

---

## 2026-12-28｜18:20–18:35 第十一段：下一步迭代构思（P5 候选清单）+ 分支统一标准确立（as_of 2026-12-28T10:35:00Z；source_main_sha: 9251f4fe）

- **第十段回执**：PR #258 已合并（merge `af50f89d`，main 含自动产出 commit `9251f4fe`）；CI 两绿。合并后分支已删，远程分支最终 **21 个 = main + runtime-data + 20 个 open PR 分支**。**分支统一标准（新常规）**：PR 合并后即删源分支，不再保留（与分支治理一致）。
- **下一步迭代构思（P5 候选，待逐条实施）**：
  1. **S-08② 共享市场证据判定函数**（低风险重构，首推）：`core/market_evidence.py` 纯函数承载“当日市场快照可用”语义，u13 `market_fact_current` 与 run_group `_market_feed_observation_complete` 同源调用（本轮 cross_source_sampled 两处分别改的摩擦从此消除）。
  2. **S-08③ 回执白名单单一源**：governance_summary/snapshot 两处 market_all 子键白名单抽共享常量（本轮改两处）。
  3. **S-08④ quality 字段契约登记**：新建质量字段契约表 + 静态测试（白名单键 ⊆ 契约表），防嵌套 dict 被白名单静默丢弃（本轮踩坑）。
  4. **S-08① 单元-事实依赖矩阵**（只读审计）：静态扫描 units 的 `facts.read_fact` 调用，生成“单元→消费 fact kinds”矩阵，并与 `uses_facts` 声明核对；上游 quality 变更时自动定位受影响消费方。
  5. **阶段3 第10条**：U15 全球新闻、U29 风险研究 PIT/数据资格边界；**第11条**：U26 多 AI 比较安全边界（历史遗留）；**第12条**：120/240 日长周期评估扩展。
- **明日（12-29）阶段0 观察清单**：① u14 盘中 `date_basis=cross_source_sampled` 自然回执与 u13/run_group 下游生效；② PushPlus-first 首条真实通知 attempt channel；③ 外部兑底 cron 自然 tick 双回执 + `ci/external_watchdog_health.py --days 2` 首日数据；④ 12-31 前确认私仓额度。
- **边界**：纯构思记录（已写入 SUGGESTIONS S-08 与 PROGRESS 本段）；未改代码/生产。

---

## 2026-12-28｜18:00–18:20 第十段：远程分支治理统一（285→21）+ P4 阶段2 全部完成 + 下一步协作构思（as_of 2026-12-28T10:20:00Z；source_main_sha: 68c33358）

- **第九段回执**：PR #257 已合并（merge `68c33358`，PR HEAD `210ba397`），CI 两绿。**至此 P4 阶段2（第7/8/9条）全部完成**，仅剩阶段0 观察项（明日）与阶段3（大工程）。
- **分支治理统一（Owner 要求）**：远程分支 285 → 21。删除 265 个：63 个 ahead=0 已完全合入 + 202 个对应 PR 已关闭/被取代的旧草稿（抽查确认：p0-fact-lineage→PR31 closed、pr56-refresh→PR81 closed、u27-outbox-races→PR143 closed、u10-event-lifecycle 无 PR）；保留 20 个 open PR 分支不动。归档文档 `docs/branch_archive_20261228.md`（265 条 branch→tip SHA→ahead/behind→分类，可按 SHA 重建恢复）。删除 API 全部 204，0 失败。
- **下一步协作构思（写入 SUGGESTIONS S-08）**：本轮 cross_source_sampled 改动暴露四处单元协作摩擦——①单元-事实依赖矩阵（上游字段变更自动定位消费方）；②共享市场证据判定函数（u13/run_group 语义重复各自实现）；③回执白名单单一源（governance_summary/snapshot 两处各自维护）；④quality 字段契约登记（防白名单静默过滤）。
- **边界**：仅删已合入/已关闭分支（归档可恢复）；未动 open PR 分支与 main；未改生产 cron/Secret/权限/阈值/通知/U08。

---

## 2026-12-28｜17:45–18:00 第九段：P4 阶段2 第9条——接口入口单一清单同源化（as_of 2026-12-28T10:00:00Z；source_main_sha: 888253e5）

- **第八段回执**：PR #256 已合并（merge `888253e5`，PR HEAD `8f2c617b`），CI 两绿。
- **接口入口单一清单（阶段2 第9条）**：确立 **`docs/deployment.md` 第十四节为唯一权威源**——七项入口表（定时调度/手动触发/外部兑底/通知入口/状态中转/审计入口/命令行），每项标注对应章节详述；README 目录树与 blueprint 25.4 摘要均改为指向该节，不另存副本（避免多文档漂移）。审计入口纳入新工具 `ci/external_watchdog_health.py`。
- **同步发现的文档偏差修正**：deployment.md 第十三节渠道顺序原写“QQ SMTP → PushPlus → WeChat Official”，实际代码 `816c69e4` 已改 **PushPlus 优先**——本轮修正并注明凌晨三封通知为旧顺序发送事实；同时删除已过时的“渠道优先级变更待 Owner 决定”标注（已落地）。
- **历史段处理原则**：PROGRESS P4 段（as_of 03:35Z）的旧入口表作为历史快照保留不动，最新权威指向以本段为准。
- **边界**：纯文档同步（deployment/blueprint/README）+ 无代码变更；未改入口行为本身。

---

## 2026-12-28｜17:20–17:40 第八段：P4 阶段2 第8条——E-163 兑底健康度只读审计工具（as_of 2026-12-28T09:40:00Z；source_main_sha: 9eb0edc5）

- **断点续传确认**：上轮为“完成大部分、收尾验证被中断”——PR #254（`95a20b1a`）与 PR #255（`9eb0edc5`）均已在 GitHub 合并有回执；本轮补齐 main 拉取验证（HEAD=`9eb0edc5`，全量 671 tests OK）后无重做。
- **兜底健康度只读审计（阶段2 第8条）**：新增 `ci/external_watchdog_health.py`（+17 tests `test_external_watchdog_health.py`，全量 688 OK）。只读审计：对齐本地 `~/bin/dispatch.log`（cron 触发 HTTP 回执）与 GitHub `scheduled-run.yml` workflow_dispatch runs，按北京日报告预期槽位（工作日 16 次）/实际触发/2xx/失败/窗口外/GitHub run 结论，输出健康度标签（healthy/partial_observation/degraded/runs_missing/all_dispatches_failed/no_local_receipts/non_working_day_not_expected）。
- **设计要点**：审计窗口中当天可能只过半（`partial_observation` 不误判为 degraded）；预期槽位按 cron 语义（工作日）计而非 A 股日历（非交易日 watchdog 幂等秒退无害）；GitHub API 匿名可读（公开仓）但支持 `--token`；`--no-github` 仅本地审计；退出码恒 0（只读观测非门禁）；损坏行计数不崩溃。
- **真实验证**：对今日数据运行——本地 1 条手动验证回执（08:26Z，窗口外标记正确）+ GitHub 16 个 dispatch runs 全 success（今日验证期产生）→ health=partial_observation（符合预期，cron 明日 08:20 起才自然触发）。
- **用途（阶段0 第2条）**：连续 2 个交易日（12-29、12-30）用 `python3 ci/external_watchdog_health.py --days 2` 观察自然触发覆盖率，作为 12-31 评估是否降频的依据。deployment.md 第十二节已同步审计命令与说明。
- **边界**：只读新增工具+测试+文档；未改生产 cron/Secret/Runner 权限/阈值/通知/U08；GitHub PAT 本轮再次在用户聊天通道明文出现（第 6 次），继续强烈建议 Owner 撤销轮换。

---

## 2026-12-28｜17:00–17:15 第七段：Owner 授权推进——通知渠道顺序确认已落地 + cross_source_sampled 下游接受全链（as_of 2026-12-28T09:15:00Z；source_main_sha: 95a20b1a）

- **PR #254 已合并**：merge commit `95a20b1a`，PR HEAD `450703d7`。CI 两绿（unit-tests + Compare），mergeable clean。
- **通知渠道顺序决策项闭环（核查确认无需新改动）**：`816c69e4`（12-28 14:11）已实现 `CHANNELS = ("pushplus", "qq_email", "wechat_official")` PushPlus 优先；凌晨三封通知（outbox 03:00/04:29/05:52 UTC）的 `attempts[0]=qq_email|primary_channel` 是旧顺序时代的发送事实，非新代码缺陷；`send_pushplus` 兼容读 `PUSHPLUSTOKEN`（与已配 secret 匹配）。首次新顺序真实通知待下交易日自然验证（观察 attempt channel 是否 pushplus）。
- **cross_source_sampled 下游接受（Owner 授权后实施）**：① u13 `market_fact_current` 新增 `sampled_date_verified` 双条件分支（date_basis==cross_source_sampled 且 date_verification.status==verified → 接受为当日 live 基线，不伪造时间戳语义不变）；② run_group `_market_feed_observation_complete` 新增 cross_source_sampled 分支（data_date==today + market.status==ok + date_verification_status==verified + symbols>0），置于 source_timestamp 解析前；③ 回执传递链：u14 market_quality 新增扁平标量 `date_verification_status`，governance_summary/snapshot 两处 market_all 白名单加键（白名单只传标量，嵌套 dict 会被静默过滤——传递链必经扁平化）。
- **测试与验证**：+4 测试（watchdog 回执 2 + u13 两个正反例）；全量 **671 tests OK**；preflight pass；**真实通道端到端**（test 库，max_pages=2）：真实 sina_rank 2 页 + 真实 hq 抽样 20 只 → sample_dates=['2026-12-28'] 全当日、date_basis=cross_source_sampled、verified、source_timestamp=missing ✓。
- **效果预期（下交易日盘中自然验证）**：u14 market_all 有望 partial→ok → run_group 当日观察快照判定通过 → u13 market_fact_current 可用，三处 partial 连锁消除。观察项：盘中 u14 回执新字段、PushPlus-first 首条真实通知、东财批次性失败是否再现。
- **边界**：未改评分/阈值/生产 cron/Secret/Runner 权限/真实通知；未改 pushplus 发送实现（已核对兼容）；判定分支保持原语义宽容度。

---

## 2026-12-28｜16:35–16:55 第六段：阶段1 u14 日期抽样交叉核验（P4 阶段1第4条）+ u13 覆盖自愈归因（as_of 2026-12-28T08:55:00Z；source_main_sha: 474d2b72）

- **u14 日期可核验（目标 partial→success 路径打通）**：sina_rank 榜单接口实测（只读探测）仅返回 `ticktime`（time_only，如 `15:35:45`），无任何日期字段，无带日期的接口变体；故采用**同供应商行情通道抽样交叉核验**：新增 `_cross_verify_date()`，当无供应商完整时间戳时，从 market_all 全量集合等距抽样（≤20只，确定性规则）调 `sources.sina_quotes`（hq.sinajs.cn，同供应商、每行带完整日期时间），仅当全部样本日期 == 采集日且样本无缺失时建立新 `date_basis=cross_source_sampled`（与原生 source_timestamp 区分，不伪造榜单时间戳，`source_timestamp` 保持 missing）；任何不一致/样本缺失/通道不可达均保持 `collection_date_unverified` 降级 partial。新增 quality 字段 `date_verification`（method/sample_size/expected_date/status/reason 供审计）。u14 自身 status 判定与 `market_partial` 均接受新 basis。+9 回归测试（单元函数 7 + 端到端 2）。本地全量 667 tests OK；preflight pass。
- **下游接受点为 Owner 决策项（未擅改，本轮未动）**：① `units/u13_fund_flow.py` L221–229 `market_fact_current` 仍要求供应商完整 source_timestamp（注释明确“采集日 fallback 不是当日快照证明”，属 live 基线语义红线）；② `ci/run_group.py` L488–496 当日快照新鲜判定同样写死 `source_timestamp`。两处是否接受 `cross_source_sampled` 需 Owner 对“抽样日期证据能否作为当日基线”决策后另行 PR。
- **u13 资金流覆盖归因修正（阶段1第5条）**：16:27 catchup 回执实证：`symbols_with_history=25/25`、`uncovered_count=0`——覆盖已收盘后自愈（东财 5 只 cursor 批次失败由新浪 fallback 兜住，机制按设计工作）。档案口径修正：旧档“5 只仅 fallback”实为 `fallback_symbols_this_run`（本轮批次），而 `provider_by_symbol` 是累积标记（存量 16 只标 sina，含历史轮次），两者不可混读（同“没读到≠没发生”教训）。沙箱无法直连东财（HTTP 000）无法复现生产失败模式，东财批次性失败限流/超时假说待明日盘中观察。u13 本轮**无需代码修改**；分钟级 3 missing + 3 proxy outlier 为盘中观察项。
- **边界**：未改评分/阈值/生产 cron/Secret/Runner 权限/真实通知/U08；未改 u13/run_group 判定语义；新增采样请求 1 次批量（≤20只）成本可忽略；非交易日/日历未知日样本日期不匹配自动保持 unverified（保守正确）。

---


## 2026-12-28｜16:20–16:40 第五段补充回执：PR #252 合并 + 外部兑底触发器实例迁移重建完成（as_of 2026-12-28T08:40:00Z；source_main_sha: 41458625）

- **PR #252 已合并**：merge commit `41458625`，PR HEAD `02c1e0b7`（分支保留未删）。CI 三绿：PR freshness Run `52256509444`、全量测试 Run `52256509282`（test-pre-layout，658 tests）、Compare check success。error-fingerprint-map workflow 未触发：本轮未改 ERRORS.md/fingerprints/error-fingerprint-map.json，符合 AGENTS.md 触发条件。合并后 main push Freshness Run `52257173643` success；Branch quarantine 只读审计已排队（Run `52257233554`）。
- **外部兑底触发器重建（E-163 实例迁移核对清单全项，deployment.md 第十二节）**：本轮实例重建后 `~/bin` 三件套再次丢失，已按原授权规格全部恢复：① cron job `xiaoyi-astock-external-watchdog-dispatch`（id `5decc6f0`，`20,50 8-15 * * 1-5` Asia/Shanghai，静默模式，下次 2026-12-29 08:20）；② `~/bin/xiaoyi_watchdog_dispatch.sh` 存在且可执行；③ `~/bin/.gh_pat_dispatch`（600）；④ 交易时段手动验证 dispatch_http=204 → watchdog Run `52256565707` SUCCESS（当日回执已齐，幂等秒退）；⑤ 明日 08:20 观察自然 tick 双回执（dispatch.log + GitHub Run）。
- **E-163 复现登记建议**：这是外部兑底触发器因实例迁移丢失的第 2 次复现（首次 12:19 实例重建）；核对清单验证有效（发现及时、恢复未超时窗口）。暂不新建 E 条目（根因同 E-163，无新故障模式），由本条回执留痕。
- **边界**：重建动作未改 GitHub 侧生产 cron/Secret/Runner 权限/阈值/U08；watchdog 幂等语义未动；凭证仅存本地受保护文件，未入仓/日志/提交。GitHub PAT 本轮第 6 次在用户聊天通道明文出现，继续强烈建议 Owner 撤销轮换（轮换时同步更新 `~/.git-credentials`、`~/bin/.gh_pat_dispatch`）。

---
## 2026-12-28｜16:18–16:30 第五段：E-165 遗留统一（u23 计数字段改 *_count 后缀）+ E-164 防复发静态检查（as_of 2026-12-28T08:30:00Z；source_main_sha: e96edb1e）

- **E-165 遗留项落地（第四段残留 Owner 决策项）**：u23_daily_review publish payload 的 `confirmed`/`doubted`（int 计数）改名为 `confirmed_count`/`doubted_count`，消除与 u19 列表语义的同键异型（E-165 根因）；`core/pool.py` `_PUBLIC_PAYLOAD_FIELDS` 同步新增两个键。u22 `_counted_items()` 防御保留不撤（历史池数据中仍存在旧 int 键记录，read_all_outputs 会读到）；u19 的 `confirmed`=列表语义不动；u25 嵌套 `u19_monthly` 条目的 int 计数字段本轮不改（无 len 消费方，见边界）。
- **E-164 防复发静态检查（阶段 2 第 7 条）**：新增 `tests/test_scheduled_run_u27_vars.py`（3 tests，纯文本解析不依赖 PyYAML）：「分组运行单元」与「处理U27通知outbox」两个 step 的 env 必须同时携带 `U27_NOTIFICATIONS_ENABLED`/`U27_NOTIFICATIONS_APPROVED`（且必须从 `vars.` 注入、禁止硬编码）；防止未来改 workflow 时只改一边（E-164 根因）。
- **验证**：本地全量 658 tests OK（main 基线 654 + 本轮 4）；`ci/xiaoyi_full_mode_preflight.py` status=pass、missing_files=[]、missing_rule_markers=[]；`test-pre-layout.yml` paths 过滤已同步新增测试文件。
- **测试要点**：test_u23_daily_review 新增契约断言（publish 必须用 *_count 后缀且不含裸 confirmed/doubted）；test_u22_close_archive_payload_guard 新增改名后键名的归档场景（int *_count 字段不崩溃、不计入条目数）。
- **外部部署事项（另行执行）**：本轮实例重建后 `~/bin/xiaoyi_watchdog_dispatch.sh` 与 `~/bin/.gh_pat_dispatch` 再次丢失（E-163 外部兑底触发器）；今日窗口（8:20–15:20）已过且 16:04 catchup afterhours 已成功，本轮恢复脚本+cron（规格不变：`20,50 8-15 * * 1-5` Asia/Shanghai → dispatch watchdog）供明日生效，见段末记录。
- **边界**：未改生产 cron、Secret、Runner 权限、策略阈值、真实通知开关或 U08 私有数据；未动 u19/u25 业务语义；未新增 ERRORS 条目（本轮为防复发收尾而非新故障）。

---
## 2026-12-28｜15:57–16:15 第四段：E-165 收盘归档崩溃发现与修复（PR #250）+ 真实回执验证（as_of 2026-12-28T08:15:00Z；source_main_sha: 82c3f1f1）

- **收盘时段健康检查发现新故障**：15:50 afterhours 补跑 tick（Run `52251166042`）中 `u22_close_archive` failed（TypeError，analyze L48），而 15:20 同型 tick（Run `52246875259`）u22 success；外部兜底链路本身正常（14:20–15:50 连续 tick，14:51 catchup close done）。
- **根因（E-165）**：u23_daily_review v2（12-26/27 复盘闭环分支合入，周末未跑）在 12-28 15:20:47 首次发布 `confirmed: 16, doubted: N`（int 计数，U19 复核统计）进池；u22 的 `n_obs = len(or 链首真值)` 遇 int 即 TypeError。时序：15:20 tick u22 先于 u23 运行读到 12-25 旧输出 success，15:20 的 u23 发布 int 键，15:50 的 u22 读到新输出即崩溃。池字段白名单只约束键名不约束类型（`confirmed` 在 u19=列表、u23=int 语义分裂）为深层原因；u26/u27 已有类型防御不受影响。
- **PR #250 已合并**（CI 三绿：unit-tests + Compare + validate-fingerprint-map）：u22 新增 `_counted_items()` 仅对非空 list/tuple/dict/str 字段计数（保留首真值语义，int 计数字段跳过）；+6 回归测试（本地全量 654 OK）；ERRORS.md 登记 E-165；error-fingerprint-map 58/76；fingerprints.md 新增 `payload_count_field_type_mismatch` 指纹。
- **真实回执验证（修复生效）**：合并后 dispatch watchdog（Run `52253197274`，16:04:37，main `82c3f1f1`）catchup afterhours：`u22_close_archive -> success`（run_id `u22_close_archive-20261228160540-4a2ae5`），u23 success、u27 success；u22 在读着 u23 int confirmed 池输出的真实环境下成功归档。
- **残留 Owner 决策项**：u23 payload int 键（confirmed/doubted）与其他单元列表约定冲突，建议后续统一（改名 `confirmed_count` 或池白名单引入类型标注）；当前所有消费方已类型安全。
- **学习档案**：`docs/self_learning/2026-12-28-u22-archive-int-count-payload-guard.md`（含四条可复用教训：无类型契约开放通道必须先 isinstance 再 len/迭代；同 tick 单元顺序会制造先成功后失败的假象；计数字段命名带 _count 后缀；健康检查要下钻单元级而非只看组级 done）。
- **安全**：PAT 仍在聊天通道暴露未轮换（建议尽快撤销）；本轮仅改 u22 消费方代码+测试+文档，未改 u23/池 schema，未动生产 cron/Secret/阈值/U08，未删分支 ref。

---
## 2026-12-28｜13:42–15:55 第三段：U28 审计证据通道修复（PR #248）+ 三项归因闭环（as_of 2026-12-28T07:55:00Z；source_main_sha: d19896c4）

- **PR #248 已合并**（merge `d19896c4`，head `e01a63ac`）：`audit_u28_runtime_db.py` 接受 watchdog catchup 作为 prelayout 等价证据 + `_match_sqlite_run` 改为按回执存在的 COVERAGE_KEYS 交集比较；新增 `prelayout_evidence_source` 字段；+7 单测（本地全量 648 OK）；首次 push 因 main 自动产出推进触发 `REPOSITORY_FRESHNESS_AND_STALE_BASE_001`（head_behind_base=1），rebase 后 CI 全绿（unit-tests + Compare success）。
- **根因（上段遗留的 prelayout 窗口判 false）**：审计只认独立组回执（`ci_prelayout_*` 且 group=prelayout），而 12-28 prelayout 实际经 watchdog catchup 执行（Run `52210732617`，`ci_watchdog_*`，group=watchdog）→ receipt=None → 五项依赖回执的 check 全 false，尽管 sqlite 有当日成功行（`u28_pre_layout-20261228103938-6d3665`，10:39:38，窗口 10:25–10:45 内）。非时间窗口数学错误，是证据通道不匹配。
- **附带发现**：独立组回执（12-25 `ci_prelayout_20261225_171808`）的 u28 coverage 也是精简版，全键 COVERAGE_KEYS 比较在真实回执上从未匹配成功过（`sqlite_row_matches_receipt` 先在缺陷）。
- **CI 验证（Run `52251764388`，dispatch main `d19896c4`，runtime-data `869aa001`）**：`prelayont_evidence_source=watchdog_catchup`，`prelayout_complete=true`，11 项 check 中 9 绿；转绿：normal_mode/run_success/receipt_is_same_day/prelayout_within_1025_window/sqlite_row_matches_receipt。
- **剩余两项 false 均为真实缺口（非脚本缺陷）**：① `broad_baseline_ready_count_positive`：broad 路径 warming_up（broad_baseline_ready_count=0，broad_kline_fetched=0），需多日同时间槽积累；② `three_watchdog_windows_present`：10:47 窗口匹配到 10:51:49 外部兜底 tick（Run `52212376878`）但该次幂等 skipped，既有测试 `test_skipped_watchdog_is_not_counted_as_a_successful_window` 语义明确 skipped 不算成功——是否将「tick 到达但幂等 skipped」视为窗口存活证据属 Owner 决策项，未擅改。
- **auction missing 归因闭环**：`run_group.py` `catchup_plan()` 竞价组只在 09:20–09:40 窗口内补（出窗不补，注释明确 u17 按设计 skip）；12-28 断崖期间该窗口无 tick（外部兜底 12:27 重建，首 tick 09:59:56 已出窗）→ 设计行为，非白名单遗漏，无需代码动作。
- **学习档案**：`docs/self_learning/2026-12-28-u28-audit-watchdog-catchup-evidence.md`（含四条可复用教训：审计谓词须覆盖全部调度通道、等价比较取键交集但保留非空底线、证据锚点优先单元真实运行时间、「没读到≠没发生」同源案例）。
- **安全**：GitHub PAT 第四次在聊天通道明文出现（用户本轮重发），继续强烈建议 Owner 撤销轮换；本轮仅改只读审计脚本+测试+文档，未写 runtime-data，未改生产 cron/Secret/阈值/U08，未删分支 ref，未动 watchdog skipped 语义。

---
## 2026-12-28｜13:05–13:35 第二段：断点续作 + PR #246 合并 + 微信通知归因 + U28 重审计（as_of 2026-12-28T05:35:00Z；source_main_sha: 745a071c）

- **PR #246 已合并**（merge `2995548e`）：实例迁移恢复档案 + PR 五态对照 + deployment.md 迁移清单 + audit-request 刷新至 12-28；CI 全绿后合并。
- **外部兜底连续自然 tick**：12:50（Run `52227031403`）/13:20（Run `52230706544`）双 tick SUCCESS；13:20 步骤全 success（watchdog 幂等 skipped + U27 通知处理 + 回执回传 `745a071c`）。
- **微信通知归因（用户问询）**：12:29 P1 通知（9 事件）在午休窗口入队未发（设计如此）；13:20 于下午会话经 **QQ 邮箱 accepted 发出**（processed=1/accepted=1，outbox `dfcc8ff6…` complete）；**未走微信是因为渠道顺序 QQ SMTP→PushPlus→WeChat，首渠道 accepted 即停止**——渠道顺序调整为 Owner 决策项，未擅动。
- **U28 重审计（12-28 请求，Run `52230732232`）**：ready_for_t1 仍 false；same_day_fact_date/catchup_consistent 转绿；prelayout 10:39 实际在 10:25–10:45 窗口内却仍判 false——待读 audit 脚本窗口逻辑归因；broad_baseline_ready_count=0 为真实缺口（warming_up 需多日积累）。
- **安全**：GitHub PAT 已三次在聊天通道明文出现，强烈建议 Owner 立即撤销轮换；本地两处受保护文件（`~/bin/.gh_pat_dispatch`、`~/.git-credentials`）轮换时同步更新即可。

---
## 2026-12-28｜实例迁移后外部兜底断链恢复 + 会话中断断点续作 + 缺口复核（as_of 2026-12-28T05:10:00Z；source_main_sha: a0cdea3c）

- **P0 恢复**：OpenClaw 实例约 12:19 重建导致外部兜底触发器丢失（cron job + `~/bin/xiaoyi_watchdog_dispatch.sh`），11:50/12:20 tick 缺失；12:27 按原规范重建（脚本+受保护 PAT+cron job `cab7be5e`，规格与 02:45 授权一致），手动补跑 12:20 tick（dispatch 204 → Run `52224289803` catchup=[intraday] 11 单元 done）；12:50 自然 tick 验证成功（本地 `dispatch.log` 04:50:07Z 204 + Run `52227031403` SUCCESS，幂等 skipped 正确）。E-163 外部兜底链路恢复闭环。
- **会话中断归因**：12:36 工具返回结果在会话通道丢失致回合中断（非业务/权限错误）；13:05 用户唤醒断点续作，已完成段落零重做；预防=每段落盘+PROGRESS 顶部入口即断点清单。详见 `docs/self_learning/2026-12-28-instance-migration-fallback-recovery-and-gap-update.md`。
- **12-28 盘中覆盖审计（本地只读）**：premarket/daily/prelayout/intraday ok（watchdog catchup+direct）；auction missing（09:20 短窗口组未入 catchup，初判时效豁免设计，待读 run_group.py 白名单归因）；close/afterhours 未到时点。
- **PR 五态复核**：剩余 20 open PR 中 10 条独有增量确认保留；10 条旧 Draft 中仅 #11 近似被替代（需最后核对指数资金流覆盖）、#3/#34 部分被替代、其余 7 条未实现蓝图增量，**不构成批量关闭条件**。详见 `docs/self_learning/2026-12-28-open-pr-five-state-review.md`。
- **gap-check 报告复核更新**：P1-7（derive-status.yml）已落地；P0-1 盘中段达成；P0-2 幂等生产验证达成；P0-3 U28 审计已 dispatch（204）待回读；P0-4 平台 schedule 断崖仍未恢复。
- **安全**：PAT 两次在聊天通道明文出现，建议 Owner 尽快撤销轮换；未改生产 cron/Secret/阈值/U08；未关闭/合并 PR；未动分支 ref。

---
## 2026-12-28｜自学系统补全：困难与解决报告 + P3 u14/u13 partial 归因；U27 确认开启（as_of 2026-12-28T03:20:00Z；source_main_sha: 97c1b705）

- **U27 确认开启**：用户明确确认开启 U27 通知；vars 双重 opt-in 与 6 项 secrets 已就位，链路已验证（Run `52213343253`，processed=1/accepted=1）。
- **自学系统补全**：新增 `docs/self_learning/2026-12-28-difficulties-and-resolutions.md`（本轮 11 条困难/解决/原因 + 可复用教训）。
- **P3 归因**：新增 `docs/self_learning/2026-12-28-u14-u13-partial-attribution.md`；u14 partial 因 sina_rank ticktime 仅时分秒→日期不可核验；u13 partial 因 market_fact_current=false + 资金流覆盖 20/25 + 分钟级缺失。
- **下步建议状态**：P1 完成（U27 三要素+外部兜底）；P2 完成（E-163/E-164 登记）；P3 完成（归因）；P4 私仓额度待用户决策（A/B/C）。
- **安全边界**：未改阈值/Secret/权限/U08；未删分支。

---
## 2026-12-28｜U27 通知链路已打通验证 + 外部兜底定时任务自然回执（as_of 2026-12-28T03:05:00Z；source_main_sha: 078a0a31）

- **E-164 修复已合并**：PR #241 合并（merge e0ceb37d）；scheduled-run.yml 单元运行步骤补传 U27 vars。
- **验证 dispatch**：Run `52213343253`（intraday, mode=normal）SUCCESS；U27 `notification_outbox_status=queued`，`U27_NOTIFICATION_RECEIPTS={processed:1, accepted:1}`。
- **outbox 回执**：`reports/notifications/outbox/d65d5705....json` status=complete / final_status=accepted；attempt channel=`qq_email` accepted（标题「[P1] A股新增候选观察｜2026-12-28」，76 events）。渠道顺序 QQ SMTP→PushPlus→WeChat Official，首个 accepted 即停止，本轮走 QQ 邮箱，未尝试 PushPlus/微信。
- **外部兜底自然回执**：小艺Work侧 cron 于 10:50 自然触发，dispatch 成功（Run `52212376878` SUCCESS）。
- **待用户决定**：如需 PushPlus/微信作为首选渠道，需调整渠道顺序或移除 SMTP Secret。
- **安全边界**：凭证未入仓；未改策略阈值/U08。

---
## 2026-12-28｜外部兜底触发器 + U27 通知双重 opt-in 落地（as_of 2026-12-28T02:45:00Z；source_main_sha: 774b17c8；后续行动必须重新读取远端）

- **用户授权**：用户指示“先处理启动项和微信渠道的通知，再继续 1-3 项的决定”，并授权本轮同步更新上传处理过程。
- **启动项（外部兜底触发器）**：在小艺Work侧创建交易时段定时任务（OpenClaw cron，`20,50 8-15 * * 1-5` Asia/Shanghai），isolated 执行 `~/bin/xiaoyi_watchdog_dispatch.sh` → GitHub API workflow_dispatch（scheduled-run.yml，group=watchdog，mode=normal）。手动验证 dispatch_http=204。独立于 GitHub schedule 通道，watchdog 幂等。
- **微信通知（U27 双重 opt-in）**：经授权通过 GitHub API 设置仓库 variables `U27_NOTIFICATIONS_ENABLED=true`、`U27_NOTIFICATIONS_APPROVED=true`（此前 total_count=0），回读 total_count=2。仓库 secrets 仍为空（total_count=0），渠道凭证（PushPlus/SMTP/公众号）须 Owner 在 GitHub 网页端添加；本轮未写入任何凭证值。
- **渠道 Secret 已配齐**：经 Owner 提供，已配置仓库 Actions secrets 6 项（SMTPHOST/SMTPPORT/SMTPUSER/SMTPPASS/MAILTO/PUSHPLUSTOKEN），回读 total_count=6；凭证值未入仓/日志。
- **E-164（已修复待合并验证）**：vars+secrets 配齐后 dispatch intraday（Run `52212202760`）仍 processed=0、notification_outbox_status=disabled；根因为 `scheduled-run.yml` 只在 worker step 传入 U27 vars、未在「分组运行单元」step 传入，U27 enqueue 永远 default-off。已在单元 step 补传 vars；default-off 语义不变。
- **仍未完成**：修复合并后需重新 dispatch 验证 outbox 产生与真实送达；私仓额度 1-3 项决策待用户确认。
- **文档同步**：ERRORS.md 新增 E-163/E-164；error-fingerprint-map.json 新增 E-163/E-164（57 unique E IDs / 75 heading blocks）；fingerprints.md 回填；docs/deployment.md 新增第十二节；新增学习档案 docs/self_learning/2026-12-28-external-fallback-and-u27-enable.md。
- **安全边界**：未删除/移动分支；未改生产 cron、Runner 权限、策略阈值、U08；凭证未入仓；PAT 存于本地受保护文件。

---
## 2026-12-28｜schedule投递断崖三重根因核查 + 人工watchdog补跑成功（as_of 2026-12-28T02:05:00Z；source_main_sha: fef152188e1a3493d9e217837ad9cad0aea1bc8a；后续行动必须重新读取远端）

- **核查方法**：小艺Work只读核查（GitHub API runs/workflows/variables/secrets/trees + 本地clone HEAD `fef1521`）；未读取任何Secret值，未修改生产cron、Secrets、通知开关、Runner权限或U08私有数据。配套学习档案：`docs/self_learning/2026-12-28-schedule-collapse-root-cause-and-dispatch-recovery.md`。
- **结论一（单元为何没启动）**：平台schedule事件自12-26起整仓断崖式丢失，非单元代码问题。证据：`xiaoyi-scheduled-run`的schedule触发从12-25全天12次降至12-26两次、12-27一次（迟到3h44m补跑）、12-28截至10:00零次（预期00:40盘前/01:07/01:20/01:27 watchdog四个时点全部缺失）；`market-calendar-watch`（*/30）12-27仅4次；`temporary-intraday-live-observation`同日归零；`a-share-cloud-runner-test` schedule亦12-26后静默。全部workflow active、无queued/in_progress积压、文件有效；同workflow的`workflow_dispatch`验证成功（Run `52206138139`，01:59:44Z启动、02:02:57Z SUCCESS）。判定：`scheduler_platform_delivery_loss`残余风险全面复发（watchdog兜底cron同走schedule通道，无法免疫整仓级投递丢失）；平台侧归因无官方事件公告佐证，保持probable边界。
- **结论二（私人仓额度）**：中央私仓`ai-cloud-workstation`最后成功Run为2026-12-15T08:08:47Z，此后全部Run失败（jobs steps=0、日志BlobNotFound，PRE_RUNNER特征）；`a-share-independent-system`近期Run全部失败（12-27 16:54 cloud-ci等）。符合Free额度耗尽+支出上限0的表现；billing API因凭证权限不足403未能读余量（不影响判定）。Free私仓额度按自然月重置，下次为2027-01-01。
- **结论三（为何无微信通知）**：U27通知三重阻断：① 12-26起schedule丢失→单元未被叫醒→outbox无产出（本轮补跑后已恢复）；② 仓库variables为空（total_count=0），`U27_NOTIFICATIONS_ENABLED`/`U27_NOTIFICATIONS_APPROVED`未设置，双重opt-in默认关闭（worker default-off为设计红线）；③ 仓库secrets为空（total_count=0），SMTP/PushPlus/WeChat Official凭证未配置。2026-12-28 04:50:55用户实收的Gmail→PushPlus为仓库外独立链路，与U27无关。
- **本轮动作**：经用户请求人工dispatch `watchdog`（mode=normal，Run `52206138139`）：交易日盘中phase，`catchup_plan=[premarket, intraday]`，13单元全部执行：u06/u09/u11/u18/u19/u20/u27/u16 success，u14/u13/u15/u01/u02 partial（公共数据源覆盖不全的终态观察）；回执`data/logs/ci_watchdog_20261228_095956_306967_52206138139.json`已中转runtime-data。证明dispatch路径完全可用，schedule丢失仅影响"到点叫醒"。
- **待用户决策（未擅自执行）**：① 私仓额度方案：等2027-01-01自然重置 / 升级Pro / 迁移可公开负载至公共仓；② U27通知开通：需显式授权开启双vars，且SMTP/PushPlus/WeChat凭证须经安全途径配置到repo secrets（聊天通道不适合传明文）；③ 外部兜底触发器：按`scheduler_platform_delivery_loss`治理规则"外部触发器须单独授权"，可建非GitHub通道的dispatch兜底时钟（如小艺Work侧定时触发），待授权；④ 本轮所用GitHub PAT已在用户聊天通道暴露全文，按ops-security 3.6应撤销轮换。
- **下步建议（按优先级）**：P1 U27三要素授权配置+外部兜底触发器；P2 正式登记E-163（schedule断崖复发）进ERRORS.md+指纹map（本轮为避免单边blob SHA链断裂未动ERRORS.md）；P3 u14/u13 partial覆盖归因（12-25 intraday u14曾failed一次）；P4 私仓额度决策执行。
- **安全边界**：本轮只读核查+一次经用户请求的watchdog dispatch补跑；未删除/移动任何分支ref；未改生产cron、Secrets、通知开关、Runner权限、交易策略或U08私有数据；凭证未写入任何仓库文件、日志或提交。

---
## 2026-12-28｜实时主线与研究系统状态（as_of 2026-12-28T00:55:28Z；source_main_sha: 9633386a98e8c5121b78603ca9156b46e121cd95；后续行动必须重新读取远端）

- **xiaoyi-astock main**：`9633386a98e8c5121b78603ca9156b46e121cd95`；PR #235/#236/#237/#238均已合并。文档权威索引、E-162防陈旧引用规则、只读分支候选审计和成功Freshness事件联动均已进入main。
- **PR #239**：候选当前HEAD `37807d2f587944a26141ae99acf5183c0b15cae1`，相对main 24 ahead / 0 behind，9个文件；Freshness Run `52198299058` SUCCESS；全量测试Run `52198299048` SUCCESS，642 tests / OK，manifest29/0/1，artifact `18011057209`；fingerprint Run `52198299079` SUCCESS，55/55/73。
- **PR事件自动审计已验证**：PR #239最新HEAD的Freshness PR事件Run `52198299058`成功后，workflow_run审计Run `52198367777` / Job `161414153538` SUCCESS，实际检查main当前10条manifest候选，全部`would_create_archive` / `eligible`，未修改ref。PR事件触发路径已真实验证。
- **main-push自动审计**：PR #238合并后的main-push Freshness Run `52197150718`成功触发audit Run `52197195574` / Job `161410319675` SUCCESS；10条manifest候选全部eligible、无archive/source ref写入。
- **旧分支候选**：PR #32/#226/#227/#229/#231/#232/#233/#234/#235/#237/#238共11条逐项核实并登记在PR #239候选manifest。main当前仍有10条；PR #238分支是候选新增第11条，PR #239合并后由main push审计。
- **Freshness小时自然触发**：截至`2026-12-28T00:55:28Z`，GitHub API仍未返回`.github/workflows/pr-branch-freshness.yml`的`event=schedule`运行；本仓库最近可见schedule事件为market-calendar-watch Run `52172362598`（21:13:23Z），00:17Z Freshness预期tick仍无回执。PR和main-push事件路径均有真实成功Run，schedule交付仍待验证。
- **中央治理PR #184**：仍Open，中央私仓三项Actions最新尝试仍PRE_RUNNER失败（steps/logs为空），不归因源代码测试。中央任务索引PR #185已合并，index库存仍为手工快照、`inventory_complete=false`。
- **安全边界**：本轮未删除、移动或强推任何分支ref；未改现有生产cron、Secrets、通知开关、Runner权限、交易策略或U08私有数据。自动化仅只读；实际隔离/删除另需明确授权。

---
## HISTORICAL_ONLY｜旧主线快照（as_of 2026-12-28T00:39:55Z；source_main_sha: f8db788e62c2ee847ca680554801911a5deb6408）

- **xiaoyi-astock main**：`f8db788e62c2ee847ca680554801911a5deb6408`；PR #235/#236/#237均已合并。文档权威索引、E-162防陈旧引用规则、只读分支候选审计及事件触发器均已进入main。
- **PR #237**：merge `f8db788e62c2ee847ca680554801911a5deb6408`；候选HEAD `d21803e33d4638c9d2df990db19879a9eb0b0046`，10 ahead / 0 behind；Freshness Run `52196262406` SUCCESS；642 tests / OK Run `52196262313`，manifest29/0/1，artifact `18009748438`；fingerprint Run `52196262337` SUCCESS，55/55/73。
- **PR #236**：merge `9f62c9e13e50a8e88d9867a907d044610861acb8`；候选HEAD `438caac780bf15fbe66ca65a29dcab2813df29c5`，12 ahead / 0 behind；Freshness Run `52195547621` SUCCESS；642 tests / OK Run `52195547617`；fingerprint Run `52195547642` SUCCESS。
- **只读自动审计已真实运行**：PR #236合并后的main-push Freshness Run `52195694308`成功触发audit Run `52195741780` / Job `161405654848` SUCCESS；当时manifest 9条全部`would_create_archive` / `eligible`。PR #237合并后的main-push Freshness Run `52196423708`成功触发audit Run `52196473951` / Job `161408027592` SUCCESS；同样9条全部eligible、无ref变更。PR #237分支作为第10条已登记，待下一次审计执行。
- **审计事件覆盖**：当前workflow_run入口仍通过branches:[main]过滤，只在main push/schedule运行后审计。PR事件本身也会触发Freshness；为及时捕捉新PR对allowlist分支的依赖，PR #238将移除branches过滤，让所有成功的PR/main push/schedule Freshness事件都执行只读审计。
- **旧分支候选**：PR #32/#226/#227/#229/#231/#232/#233/#234/#235/#237共10条逐项核实并登记manifest。eligible只表示替代证据完整，不表示已隔离。含独有研究/代码的#24/#25/#29/#38/#39/#54/#57/#111/#145/#146仍保留。
- **Freshness小时自然触发**：截至`2026-12-28T00:39:55Z`，GitHub API仍未返回`.github/workflows/pr-branch-freshness.yml`的`event=schedule`运行；本仓库最近可见schedule事件为market-calendar-watch Run `52172362598`（21:13:23Z），00:17Z Freshness预期tick仍无回执。多个workflow schedule均有延迟/缺失迹象；main push与PR事件可运行，schedule仍待验证。
- **中央治理PR #184**：仍Open，中央私仓三项Actions最新尝试仍PRE_RUNNER失败（steps/logs为空），不归因源代码测试。中央任务索引PR #185已合并，index库存仍为手工快照、`inventory_complete=false`。
- **安全边界**：本轮未删除、移动或强推任何分支ref；未改现有生产cron、Secrets、通知开关、Runner权限、交易策略或U08私有数据。自动化仅只读；实际隔离/删除另需明确授权。

---
## HISTORICAL_ONLY｜旧主线快照（as_of 2026-12-28T00:33:52Z；source_main_sha: 9f62c9e13e50a8e88d9867a907d044610861acb8）

- **xiaoyi-astock main**：`9f62c9e13e50a8e88d9867a907d044610861acb8`；PR #235与PR #236均已合并。文档权威索引、E-162防陈旧引用规则、只读分支候选审计和main分支事件过滤均已进入main。
- **PR #235**：merge `99167eb96140a00debf073be47c0bdcbddfbc9f0`；候选HEAD `c4655ca50c74ff0622f834b1e822b64db45969c3`，57 ahead / 0 behind；Freshness Run `52194941436` SUCCESS；642 tests / OK Run `52194941394`，manifest29/0/1，artifact `18008644007`；fingerprint Run `52194941426` SUCCESS，55/55/73。
- **PR #236**：merge `9f62c9e13e50a8e88d9867a907d044610861acb8`；候选HEAD `438caac780bf15fbe66ca65a29dcab2813df29c5`，12 ahead / 0 behind；Freshness Run `52195547621` SUCCESS；642 tests / OK Run `52195547617`，manifest29/0/1，artifact `18010247252`；fingerprint Run `52195547642` SUCCESS。workflow_run触发器现在在入口层限制`branches: [main]`，减少PR事件空Skipped job。
- **只读自动审计已真实运行**：PR #236合并后的main-push Freshness Run `52195694308` / Job成功；workflow_run audit Run `52195741780` / Job `161405654848` SUCCESS。执行`ci/branch_quarantine.py --audit`，9条manifest候选全部`would_create_archive` / `eligible`；无archive ref创建、无source ref移动/删除、无manifest写入。
- **旧分支候选**：PR #32/#226/#227/#229/#231/#232/#233/#234/#235共9条逐项核实并登记manifest。eligible只表示替代证据完整，不表示已隔离。含独有研究/代码的#24/#25/#29/#38/#39/#54/#57/#111/#145/#146仍保留。
- **Freshness小时自然触发**：截至`2026-12-28T00:33:52Z`，GitHub API仍未返回`.github/workflows/pr-branch-freshness.yml`的`event=schedule`运行；00:17Z预期tick无自然回执，状态`WAITING_FOR_SCHEDULE_RECEIPT`。main push联动审计已通过，但不能替代小时schedule验收。
- **中央治理PR #184**：仍Open，中央私仓三项Actions最新尝试仍PRE_RUNNER失败（steps/logs为空），不归因源代码测试。中央任务索引PR #185已合并，index库存仍为手工快照、`inventory_complete=false`。
- **安全边界**：本轮未删除、移动或强推任何分支ref；未改现有生产cron、Secrets、通知开关、Runner权限、交易策略或U08私有数据。自动化仅只读；实际隔离/删除另需明确授权。

---
## HISTORICAL_ONLY｜旧主线快照（as_of 2026-12-28T00:28:24Z；source_main_sha: 99167eb96140a00debf073be47c0bdcbddfbc9f0）

- **xiaoyi-astock main**：`99167eb96140a00debf073be47c0bdcbddfbc9f0`；PR #235已合并，文档权威索引、E-162防陈旧引用规则、只读分支候选审计已进入main。
- **PR #235**：merge commit `99167eb96140a00debf073be47c0bdcbddfbc9f0`；候选HEAD `c4655ca50c74ff0622f834b1e822b64db45969c3`，57 ahead / 0 behind；Freshness Run `52194941436` / Job `161403096404` SUCCESS；全量测试Run `52194941394` / Job `161403096279` SUCCESS，642 tests / OK，manifest29/0/1，artifact `18008644007`；fingerprint Run `52194941426` / Job `161403096287` SUCCESS，55/55/73。
- **PR #227**：已合并main `37b1e37e3ce923c9e43a1cdb21beef26f8497c3f`，7 ahead / 0 behind；Freshness Run `52193016367`成功，621 tests / OK Run `52189774647`。其branch ref protected=false、无开放PR依赖，已登记为eligible候选。
- **旧分支候选**：PR #32/#226/#227/#229/#231/#232/#233/#234/#235共9条已逐项审查并登记manifest；eligible仅表示已证明完整替代，不表示已隔离。含独有研究/代码的#24/#25/#29/#38/#39/#54/#57/#111/#145/#146仍保留。
- **只读审计触发修复**：PR #235合并后，Freshness main-push Run `52195105070` / Job成功，触发branch-quarantine-retention Run `52195117594`，但其Job `161403716981`被条件表达式跳过（steps=null）。观察到的是触发已到、审计步骤未运行；PR #236正在将过滤移至workflow_run的branches:[main]并简化成功条件。不得将该Skipped Run写成审计成功。
- **Freshness小时自然触发**：截至`2026-12-28T00:28:24Z`，GitHub API尚未返回`.github/workflows/pr-branch-freshness.yml`的`event=schedule`运行；00:17Z预期tick仍无自然回执，状态`WAITING_FOR_SCHEDULE_RECEIPT`。PR和main-push事件路径均有真实成功Run，不能替代schedule验收。
- **PR库存审计**：PR #235合并前最新main push Run `52194078065`检查21个开放PR、21个陈旧；PR #235合并后新main push库存Run待完成/回读。库存数字是时点快照，不代替逐项compare。
- **中央治理PR #184**：仍Open，head `dc8716e0d319e19f4954b94acd076d1e69fd9a1f`；中央main `7b46d9664ee93fe9b5f2b44a95183ce6aebee7bd`。三项中央Actions最新尝试仍PRE_RUNNER失败（steps/logs为空），不归因源代码测试。中央任务索引PR #185已合并，index库存仍是手工快照、`inventory_complete=false`。
- **安全边界**：本轮未删除、移动或强推任何分支ref；未改现有生产cron、Secrets、通知开关、Runner权限、交易策略或U08私有数据。自动化仅只读；实际隔离/删除另需明确授权。

---
## HISTORICAL_ONLY｜旧主线快照（as_of 2026-12-28T00:20:10Z；source_main_sha: 37b1e37e3ce923c9e43a1cdb21beef26f8497c3f）

- **xiaoyi-astock main**：`37b1e37e3ce923c9e43a1cdb21beef26f8497c3f`；PR #227 exact-checker-pinning已合并。
- **PR #227**：merge commit `37b1e37e3ce923c9e43a1cdb21beef26f8497c3f`；合并前head `a44d7e5d3b7bfaa25f3a24177eb3c4f63f2a7bd0`，7 ahead / 0 behind；Freshness Run `52193016367` / Job `161396937708` SUCCESS；全量测试Run `52189774647` / Job `161386494272` SUCCESS，621 tests / OK。合并后main push库存审计Run `52194078065` / Job `161400343742` SUCCESS，检查21个开放PR、21个陈旧。分支ref protected=false、无开放PR head/base依赖，已补入branch-quarantine manifest第8条，仅eligible、未隔离。
- **PR #235**：文档权威/旧分支治理候选仍Open；旧head `4b50a2d9d4abc9a892103afdf9165788a2f2782e`相对旧main 42 ahead / 0 behind，PR #227合并后必须以最新head/base重新compare。历史候选CI Run `52192848948` / Job `161396415238` 642 tests / OK、fingerprint `52192848881`、freshness `52192848929`均为旧HEAD证据。当前正在收紧为只读审计：复用现有Freshness成功push/schedule运行后的workflow_run事件，不新增cron、不含contents:write/apply job；新HEAD CI待跑。
- **旧分支审计**：原7条候选（#32/#226/#229/#231/#232/#233/#234）逐项证据保留；PR #227作为第8条补入manifest。其他含独有研究/代码的#24/#25/#29/#38/#39/#54/#57/#111/#145/#146保留，不因behind多而隔离。
- **Freshness小时自然触发**：截至`2026-12-28T00:20:10Z`，GitHub API尚未返回`.github/workflows/pr-branch-freshness.yml`的`event=schedule`运行；00:17Z预期tick尚无自然回执，状态`WAITING_FOR_SCHEDULE_RECEIPT`。同一workflow在PR事件和main push均能实际运行；main push Run `52194078065`成功不替代schedule验收。
- **PR库存审计**：Run `52194078065`成功检查21个开放PR，21个报告为陈旧；只读，不阻断main。具体PR必须重新compare，不能用该计数代替逐项审查。
- **中央治理PR #184**：仍Open，head `dc8716e0d319e19f4954b94acd076d1e69fd9a1f`；中央main `7b46d9664ee93fe9b5f2b44a95183ce6aebee7bd`。三项中央Actions最新尝试仍PRE_RUNNER失败（steps/logs为空），不归因源代码测试。中央任务索引PR #185已合并，index库存仍是手工快照、`inventory_complete=false`，不宣称跨队列完整。
- **安全边界**：本轮未删除、移动或强推任何分支ref；未改现有生产cron、Secrets、通知开关、Runner权限、交易策略或U08私有数据。PR #235审计候选不含写权限；实际隔离/删除另需明确授权。

---
## HISTORICAL_ONLY｜旧主线快照（as_of 2026-12-28T00:07:00Z；source_main_sha: 52ae5d00c6a8e6cfe5bd1a633954330ee98dc716）

- **xiaoyi-astock main**：本轮审计基线 52ae5d00c6a8e6cfe5bd1a633954330ee98dc716（PR #234合并提交）；本治理候选已非force合并此main。
- **旧分支逐项审计（as_of 2026-12-28T00:07:00Z）**：当前264个分支ref、21个开放PR。首批7条已逐项核对：#32、#226、#229已关闭未合并且独有内容已迁入main；#231、#232、#233、#234已合并且分支HEAD均在main历史中。七条分支当前ref SHA与PR head一致、protected=false、无开放PR head/base依赖；均只登记为隔离候选，原始分支尚未移除。
- **保留未替代分支**：PR #24/#25仍含main未完整具备的日历/官方资讯/数据源目录和运行语义；#39/#54/#57/#29含U26多AI反馈/比较/共享摄取独有实现；#38含PIT回测和多单元回放；#111的15:45 afterhours watchdog fallback在main workflow/SCHEDULE_MAP尚未出现；#145/#146含Qlib/BaoStock资格验证。上述分支不列入隔离清单。
- **隔离机制候选**：PR #235 分支 `governance/branch-quarantine-and-document-authority-20261228` 最新HEAD `f1ebeb70ee5210975f0e63d89731c4ea0bc0b190`，37 ahead / 0 behind；包含文档权威索引、7条精确SHA候选清单、每日只读审计、人工确认的隔离/50天保留workflow和正反测试。Freshness Run `52192424882` / Job `161395047102` SUCCESS；全量 Run `52192424844` / Job `161395046858` SUCCESS，642 tests / OK，manifest29/0/1，artifact `18008398142`；fingerprint Run `52192424887` / Job `161395047093` SUCCESS。PR仍Open，未合并，未触发实际隔离。
- **自动清理边界**：每日schedule只运行`--audit`，`contents: read`，不改ref/不写manifest；创建archive、移除原分支或50天后删除archive，必须workflow_dispatch显式勾选`confirm_ref_deletions=true`，且CLI同时要求`--confirm-ref-deletions`。未列入manifest的264个分支永远不处理；本轮没有修改/删除任何分支ref。
- **main push库存审计**：Run 52188033164 / Job 161380922596 SUCCESS；检查21个开放PR，21个陈旧。该报告只读，不自动rebase/merge/删除。
- **PR #227**：exact-checker-pinning仍Open，最新HEAD `a44d7e5d3b7bfaa25f3a24177eb3c4f63f2a7bd0`，相对main `52ae5d00...`为7 ahead / 0 behind；Freshness Run `52190132071` SUCCESS，已刷新到当前main后通过。PR仍未合并。
- **PR #220**：单元数量单一来源同步修复已合入，merge `01c1a4b5a30bd4f4664efe060075f2f46ee90d1d`；`registry.py:UNITS`唯一派生数量，活动文档不再写死总数。
- **PR #221**：新鲜度检查PR事件/main push/每小时UTC第17分钟/workflow_dispatch已合入，merge `cb918610578b0cf909b4a228990d8b40b10983f0`；workflow active；截至`2026-12-28T00:07Z`未发现该workflow的自然schedule Run，下一tick为`00:17Z`（北京时间08:17），仍待自然回执。
- **PR #224**：同一Freshness workflow开放`workflow_call`并合入，merge `62b09296b9c37686d314006228c6b121d5d8842a`。
- **PR #223**：新鲜度/错误档案同步已合入，merge `4e3641b4825796761e6513c4052878a7e1d4f1f8`；精确HEAD `71910776019956b1681a7b24bbf29f0ae9a67fe4`的U28测试619/OK、fingerprint map validator SUCCESS（71 heading blocks/53 unique IDs/E-160×5）、freshness SUCCESS。
- **PR #228**：U29摘帽后风险复发增量已合入，merge `9ad73afef4bf9ee7986c77a8283b34188ada2205`；精确HEAD `40de2049c401826a19e52dc6e2c64c372ef5372e`，619 tests / OK，preflight14/14文件、49/49标记，manifest29/0/1，freshness 0 behind，merge-ref tree与HEAD tree相同。当前main研究池8家公司/19事件，状态仍为`research_only_not_pit_complete`，不是生产状态机/完整PIT。
- **PR #231**：事件payload历史base SHA误判已修复并合入，merge `75074e62b3e78451544595e0ec05c8abed4a1e5e`；精确HEAD `7df530d532b1f353ede93b302cd983e6a4d97008`，freshness SUCCESS，621 tests / OK，manifest29/0/1。现在以远端refs/ancestry判定，旧事件base SHA仅作为诊断字段。
- **PR #232**：Contents API恢复、客户端通知误判经验、E-159/E-160/E-161和U27/U29当前回执已合并，merge/main `b9acf2e0a81e4bff500f0f90ae56dc6bcc1d640d`；精确HEAD `a8c126937d5c9d6d832d77f7bbcb84e13725adbf`，11 ahead/0 behind，621 tests / OK，manifest29/0/1，fingerprint map54 entries/54 unique IDs/72 heading blocks，freshness `base_behind_main=0/head_behind_base=0/reasons=[]`；merge-ref tree与候选HEAD tree完全一致。
- **PR #233**：PR #232合并后的主线状态、E160/E161历史绿灯转陈旧、PR229/#226关闭、中央PR185任务索引和未触发schedule回执已同步；PR #233已合并，merge/main `0112aff185f58aff392a154d53f2d3d348922210`。精确HEAD `635b509584529df089da43e3bd1b3f58a4eb8e92`，621 tests/OK，manifest29/0/1，fingerprint54/54/72，freshness `base_behind_main=0/head_behind_base=0/reasons=[]`，merge-ref tree一致。
- **主线库存审计**：PR #232合并触发main push Run `52186344550` / Job `161375473764` SUCCESS；该时点检查24个开放PR、24个陈旧。随后PR #229/#226关闭（未合并、分支保留）；该时点开放PR清单22项；PR #32关闭后当前实时清单21项，最新库存Run为52188033164。
- **中央PR #184**：分支已非force合并中央main `7b46d9664ee93fe9b5f2b44a95183ce6aebee7bd`，候选HEAD `dc8716e0d319e19f4954b94acd076d1e69fd9a1f`，10 ahead / 0 behind；六份中央规则文件已回读。最新三个中央Actions Run `52192563372`、`52192563377`、`52192563666`均PRE_RUNNER失败（steps/logs为空），不是测试失败；PR仍Open。没有替它rebase或关闭。
- **旧文档候选清理**：PR #229/#226均已关闭未合并，分支未删除。PR #232已保留其独有Contents API经验；PR #229中的Freshness代码/测试与main相同，旧PROGRESS/指纹快照不再作为当前事实。
- **跨仓复用真实烟测**：公共Runner测试PR #91已关闭（未合并）；Run `52182803200` / Job `161364005771` SUCCESS，7个调用工作流步骤全部执行；公共调用仓PR #91精确结果`base_behind_main=0`、`head_behind_base=0`、`reasons=[]`、`status=pass`。这证明小艺公开仓Reusable Workflow可由其他公共仓调用并实际执行。
- **中央私仓调用故障**：中央PR #181已合入`ai-cloud-workstation`；PR事件与main push的Reusable Workflow、governance-ledger、active-task-index jobs均PRE_RUNNER失败（steps空、日志BlobNotFound）。诊断PR #183将runner image改为`ubuntu-24.04`后仍在Runner步骤前失败并关闭未合并；中央私仓Actions分配/执行可用性或仓库/账户策略根因仍UNKNOWN，未改权限/账单。
- **中央任务索引独立修复**：PR #185已合并为中央main `7b46d9664ee93fe9b5f2b44a95183ce6aebee7bd`。从实时GitHub API核对三仓21 open/6 closed/27 issues/277 PRs excluded，新增5个缺失Issue卡片为parked，30卡/6 active/20 parked/4 terminal；测试改为动态一致性断言。公共Runner exact-ref Run `52186232207` / Job `161375103086` SUCCESS：governance123/123、Cloud Vault95/95。中央PR #184当前9 ahead/6 behind并持有`TASK_SYSTEM_PROGRESS_BOARD.md`，已提醒刷新，未并发修改共享板。
- **U27真实通知边界**：Gmail→PushPlus邮件触发→微信路线已于2026-12-28 04:50:55得到用户设备实收确认；该回执不等于U27 worker/直接API恢复。U27 worker仍default-off，QQ SMTP→PushPlus API→WeChat Official为fallback非广播，双重opt-in+市场窗口才外发；单元测试使用mock provider。没有读取Secret值、修改生产变量或重复发送测试消息。
- **定时与自动化**：`pr-branch-freshness.yml`workflow状态active，cron每小时UTC第17分钟；截至北京时间07:24:54，首个自然schedule run仍未出现，push/PR事件不能替代schedule证明，根因UNKNOWN，下一tick为UTC00:17（北京时间08:17）。中央`task-index-refresh.yml`状态active、每15分钟cron，但尚无schedule event回执，私仓PR/main触发仍PRE_RUNNER失败。ChatGPT Automations当前3/3活动任务槽（U15/U13/U26原预约保留），没有创建新的每日任务，也未找到已启用的08:00每日A股报告automation。GitHub `scheduled-run.yml`工作日08:40、周末08:00；08:40不在U27通知窗口，09:20集合竞价任务才可能触发通知。
- **仓库About/Description**：仍显示27；这是独立仓库元数据写入问题。当前连接器没有metadata PATCH动作，未宣称已更新。
- **安全边界**：本轮未修改生产Cron/Secret/Runner权限/真实通知开关/交易策略/U08私有数据；库存审计只报告，不阻塞业务单元。

---
## 历史快照｜此前主干快照（as_of 2026-12-27T22:32:17Z；由顶部62b状态替代）

## 历史快照｜PR #221合并后、PR #224合并前的状态

- **xiaoyi-astock main**：`cb918610578b0cf909b4a228990d8b40b10983f0`（PR #221合并提交）。
- **真实触发器**：`.github/workflows/pr-branch-freshness.yml` 已部署 `pull_request(opened/synchronize/reopened/edited)`、`push(main)`、`schedule(每小时UTC第17分钟)`、`workflow_dispatch`。PR事件检查目标base/head/当前main祖先关系；main push和定时事件复用同一只读开放PR库存审计。
- **PR #221**：HEAD `172934dbed17bc0e8acd9d740bff1a08923e1898`，已合并，merge commit `cb918610578b0cf909b4a228990d8b40b10983f0`。
- **PR #221精确HEAD CI**：Run `52181575439` / Job `161360072905` SUCCESS，preflight `missing_rule_markers=[]`，619 tests / OK，manifest 29 units / 0 errors / 1 warning，artifact `18004657722`；Run `52181575412` / Job `161360072521` SUCCESS。
- **合并后真实push触发**：Run `52181666511` / Job `161360359513` SUCCESS；自动枚举23个开放PR，23个均被判陈旧，完整原因见该Run日志/Actions Summary。这证明main push事件已真实触发，而不只是workflow文件存在。
- **定时Hook状态**：每小时UTC第17分钟已配置并进入main；本快照时刻首个schedule tick尚未发生，因此定时触发的实际运行回执待首轮自然tick核验。手动入口已配置。
- **硬合并保护边界**：`GET /branches/main/protection` 返回403（当前连接无管理读取权限）；`GET /rulesets` 返回空数组。未配置/未验证required-check硬性拦截，不能声称PR失败检查必然阻止手工合并。
- **旧PR处理**：自动库存只读报告，不自动rebase/merge/force-push/delete；陈旧分支须逐个比较main替代实现、patch/Blob和测试后选择性迁移。不得将旧CI绿灯当作当前有效证据。
- **对话新想法同步缺口**：ChatGPT没有可用的全局on-message webhook。已创建云仓Issue #180，要求每个新想法在同一轮先核对主干并更新/创建规范Issue/PR，使后续仓库事件Hook自动运行。尝试创建每日对话同步任务失败：当前计划3/3自动化任务槽已占满，hourly不受支持；未停用U15/U13/U26现有预约。
- **状态边界**：仓库事件Hook已真实触发并成功盘点；每小时schedule自然触发待验证；对话→GitHub同轮写入仍由助手执行；ChatGPT全局消息Hook未实现。

## 历史快照｜此前主干库存快照（as_of 2026-12-27T22:09:59Z；由顶部cb918状态替代）

## 历史快照｜PR #214/#217合并后的主干库存（旧快照）

- **xiaoyi-astock main**：8984170aafb3e6df3feaed6dbb17f030ce01c6ed。
- **PR #214**：已合并，merge commit e9fe3e4963df612eef19f992dcbd9d014ee5353e；第一层PR事件base/head freshness检查进入main。
- **PR #217**：已合并，merge commit 8984170aafb3e6df3feaed6dbb17f030ce01c6ed；第二层main push开放PR库存审计进入main。
- **PR #217最终HEAD验证**：a457083811b9adb464b96130972e8b79305338a9；609 tests / OK（Run 52178923440 / Job 161351456859）；manifest 29 units / 0 errors / 1 warning，artifact 18002488520；fingerprint 53 entries / 53 unique IDs / 68 headings（Run 52178923379 / Job 161351457343）。
- **合并后自动回执**：main push Run 52179022553 / Job 161351782809 SUCCESS；读取24个开放PR，24个全部陈旧。代表：#216 head落后44、#213落后55、#211落后134；#57目标父线落后887；#29/#25/#24/#18/#15/#14/#13/#12/#11/#10/#9目标父线落后930。完整清单和原因见该Run Actions summary。
- **状态判断**：旧PR/旧分支可能包含独有历史能力，但不能当当前主线能力或直接整体合并。先查main替代实现、patch/Blob和测试，再决定选择性移植/关闭/保留。24个陈旧PR不阻断其他READY任务。
- **治理边界**：branch protection读取403，required-check是否硬性拦截merge按钮为UNKNOWN；不声称已设置。CI库存审计只报告，不阻断main；PR自身freshness检查严格。
- **当前待处理**：24个陈旧PR按依赖树和业务价值逐项去重，未批量rebase/merge/删除；U01–U29、报告、调度、微信通道继续独立推进。
- **时效边界**：本节是带as_of的历史快照，不是动态状态。任何新一轮行动必须重新读取main、所有相关PR base/head、compare、CI和合并状态；本节SHA/behind数字不得跨轮直接当成当前值。


## 历史快照｜实时仓库状态快照（as_of e9fe3e4；已由顶部8984170快照替代）

- 快照时间：2026-12-27T22:08:02Z；主仓：liyinghui0002/xiaoyi-astock。
- main HEAD：e9fe3e4963df612eef19f992dcbd9d014ee5353e。
- PR #214：已合并，merge commit=e9fe3e4963df612eef19f992dcbd9d014ee5353e。
- PR #217：候选HEAD 1585e67eb7e3ea51f9994c727a49ee332a1519c2；对main 23 ahead / 0 behind；PR专属新鲜度通过。
- PR #217验证：Run 52178781233 / Job 161350995765 freshness与库存审计SUCCESS；Run 52178781238 / Job 161350995741 609 tests / OK、preflight missing_rule_markers=[]、manifest 29/0/1、artifact 18003158482；Run 52178781220 / Job 161350995849 fingerprint map 53 unique IDs / 68 heading blocks SUCCESS。
- 开放PR库存：25个检查、23个陈旧、2个新鲜（#216、#217）；陈旧项详见Run 52178781233 Actions summary。PR #213落后19、#211落后30；旧U26堆叠父线落后862，2026-12-22多条父线落后905。
- **时效边界**：本节是带时间戳的历史快照，不是动态状态。任何新一轮行动必须重新读取main、所有相关PR base/head、compare、CI和合并状态；本节SHA/behind数字不得跨轮直接当成当前值。

---

## 历史快照｜REPOSITORY_FRESHNESS_AND_STALE_BASE_001第二层候选阶段（PR #217合并前；现由顶部快照替代）

- **当前main基线**：e9fe3e4963df612eef19f992dcbd9d014ee5353e；PR #214已合并。
- **第一层已生效**：PR #214 merge commit e9fe3e4963df612eef19f992dcbd9d014ee5353e。最终PR HEAD 75f33d1b865e1b01508ca3329dd5b9d6120a8a54；freshness Run 52177636395 / Job 161347373967 SUCCESS；607 tests / OK（Run 52177636361 / Job 161347373725）；fingerprint map 53/53 E IDs、67 heading blocks（Run 52177636282 / Job 161347373358）。main回读确认规则、脚本、workflow、测试、E-160和map均存在。
- **第二层实测证据**：PR #217候选HEAD 281c8307001c4f3fe66d12c73c5a7471961b4c75；PR专属base/head检查通过；开放PR库存Run 52178619086 / Job 161350475075成功完成。只读GitHub API读取25个开放PR，**23个陈旧、2个新鲜**；新鲜的是PR #216（unit-registry-sync替代分支）与PR #217（本整改分支）。陈旧PR包括#213（head落后19）、#211（落后30）、#146/#145（各落后109）、#111（落后341），以及U26旧堆叠PR #57/#54父分支落后862、#39落后862、#38落后862；多条2026-12-22堆叠父线落后905。清单完整见PR #217 Actions summary。
- **主干推进后为何会复发**：PR opened/synchronize/reopened/edited不保证在base main推进时为所有现存PR重新触发。PR #214合并后，#213由初始6/0变成6/19，#215旧分支由14/0变成17/19；#215已关闭未合并，后续替代PR #216当前新鲜。不能沿用旧PR绿灯。
- **第二层实现**：同一workflow在PR事件和main push时均读取开放PR库存并逐项检查base/head。PR自身检查失败会明确阻止把该PR误判新鲜；库存审计对25个PR逐项出报告，发现陈旧只写Actions summary并exit 0，不阻断main、单元、报告、调度或生产。
- **回归与档案**：新增mainline inventory正向/负向测试、preflight调用口缺失测试；E-160已补充第二层根因，fingerprint map 53 unique IDs / 68 heading blocks（含E-160补充标题）。
- **验证**：当前候选HEAD 281c830...的全量测试Run 52178619030 / Job 161350474856 SUCCESS，609 tests / OK，manifest 29 units / 0 errors / 1 warning，artifact 18003710707；fingerprint map Run 52178619027 / Job 161350474898 SUCCESS，53 entries / 53 IDs / 68 headings；PR freshness Run 52178619086 / Job 161350475075 SUCCESS，inventory 25/23/2。
- **合并状态**：PR #217仍Open、未合并；本条第二层未进入main。GitHub branch-protection读取403，required-check硬性拦截状态UNKNOWN。
- **安全边界**：不自动rebase/merge/push/删除旧分支；不因陈旧PR阻断其他工作。旧分支保留，后续按patch/Blob去重后选择性提取独有实现。

---


## 历史快照｜REPOSITORY_FRESHNESS_AND_STALE_BASE_001初始审计（基线789eb36；当前状态见顶部第二层补强）

- **本轮实查基线**：xiaoyi-astock main HEAD 789eb36c76825ef16285969f04f6bb41a33e6122（2026-12-27T21:38:21Z）。
- **已证实的陈旧状态**：旧U26蓝图分支87 ahead/843 behind；U26 AI比较分支123/843；U26共享采集分支115/843；U14 Baostock 17/90；U14 Qlib 9/90；旧Watchdog 9/322；PR #211 6/11 diverged。PR #213初始为6/0；PR #214合并后main推进至e9fe3e4963df612eef19f992dcbd9d014ee5353e，PR #213变为6/19，PR #215变为17/19，证明主干推进后必须重新盘点开放PR。以上比较均相对本轮main，不能把旧分支直接视为当前实现。
- **根因**：虽已有RUN_PR_EVIDENCE_RECONCILIATION_001要求实时compare，但本地preflight明确不联网；PR workflow无覆盖所有PR的轻量freshness check。规则存在未转成实际远端分支新鲜度回执。已按E-160登记，fingerprint=stale_evidence_sha_mismatch；ERRORS/map同步至53个唯一E ID、67个标题块。
- **候选整改**：新增只读ci/repository_freshness.py、全PR触发.github/workflows/pr-branch-freshness.yml、正负回归tests/test_repository_freshness.py；检查目标base是否包含main、PR head是否包含目标base。陈旧只影响对应PR集成资格，不阻塞其他工作；不自动rebase/merge/push/删分支。
- **接线**：本候选同步更新AGENTS、本启动自检、preflight required files/markers及负向测试、学习档案。preflight本身仍是本地文件/规则检查，不谎称联网。
- **初始接线验证**：PR #214首轮HEAD 4803e1d189ea3a0ad2c5464d7d3a9f125d632417；freshness Run 52177349169 / Job 161346428451 SUCCESS，日志status=pass、base_behind_main=0、head_behind_base=0；全套Run 52177349122 / Job 161346428427 SUCCESS，607 tests / OK、manifest 29/0/1、artifact 18003590352。随后补入E-160及fingerprint map，导致候选HEAD继续推进；最终HEAD必须重新跑CI，首轮绿色只作历史证据。
- **历史分支处置**：仅做库存和freshness诊断；不批量删除、不自动合并、不直接刷新可能含独有工作的旧分支。后续按PR父子关系和patch/Blob选择性提取。
- **治理边界**：GitHub分支保护设置读取返回403（当前连接器无admin权限）；自动检查已运行，但required-check硬性拦截状态UNKNOWN，不宣称已配置分支保护。

---

## 2026-12-28｜SYSTEM_LIVENESS_NONBLOCKING_001（防止局部问题拖停全系统）

- **旧规核查**：main原有AGENTS已规定“一个局部问题不得阻塞其他独立工作”、硬依赖等待、单任务失败隔离；并已有SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001、RULE_TO_CALLSITE_CLOSURE_001、NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001等相关规则。不是没有规矩，而是本轮助手未按接手入口执行，且preflight只查文档标记存在，不能证明对话执行行为。
- **新规则**：SYSTEM_LIVENESS_NONBLOCKING_001明确核查不是审批；局部故障只阻塞直接依赖；报告、业务运行/调度、通知外发、设备送达分层推进；有局部阻塞时必须实际推进无依赖工作。
- **接线**：更新AGENTS、全模式启动自检、既有preflight必需标记与负向回归测试；新增学习档案。沿用现有test-pre-layout workflow，未新增workflow/cron/门禁。
- **自动化边界**：preflight/CI验证规则接线，不是ChatGPT逐消息自动Hook；每次“测试/继续/推进”仍须由对话触发并实际执行启动检查和续进协议。不能宣称平台自动运行。
- **首次精确HEAD验证**：候选HEAD bd8c5f7a4605a92fbc3ee356f9acfdc825e830c3；Run 52172703828 / Job 161331317625 SUCCESS，preflight步骤成功、599 tests / OK，manifest 29 units / 0 errors / 1 warning。该HEAD的测试通过；本次PROGRESS回执同步会产生新HEAD，必须在最终PR HEAD再次验证。

---
## 2026-12-28｜通知历史成功路线恢复与分层验收（PR #209 已合并）

- 用户设备回执：用户确认2026-12-28 04:50:55在微信收到“A股系统微信推送通道复测”；本次Gmail→PushPlus邮件触发→微信历史路线端到端送达。
- 根因纠偏：公开Runner Run 52118107353无私有通道Secret，属于发送前环境/凭据作用域缺失；主仓直连API Run 52153037394的PUSHPLUS_TOKEN_NOT_CONFIGURED_IN_XIAOYI_REPO也只说明该仓库Secret不可用，不是服务商拒绝。两者均不能否定独立的历史邮件触发路线。
- 规则：NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001已进入AGENTS、全模式启动自检及preflight required markers；学习档案和缺失规则/档案负向回归测试已合并。
- 合并：PR #209已合并，merge commit `ceb947df599ffdc1ce0b4a24b482e43948aea005`；随后本条进度同步提交为 `40aacec95e402cca7367ac7cc59d7bfef3210dd8`。8个文件，150 additions / 5 deletions。PR review threads为空。
- 精确验证：PR候选HEAD `42a1553807df8313025c1fa6b6199e404277f921` 的Run `52170496095` / Job `161324271525` SUCCESS，PR merge checkout SHA `ac66701406217aa0d2cd1f03468750923bd242fd`，preflight pass、missing_rule_markers=[]、597 tests / OK、manifest 29 units / 0 errors / 1 warning；Run `52170496097` fingerprint-map CI SUCCESS（52 entries / 52 unique E IDs / 66 heading blocks）。
- 合并后验证：main merge commit `ceb947df599ffdc1ce0b4a24b482e43948aea005` 的fingerprint-map check `161325540690` / Run `52170903641` 已SUCCESS；错误档案Blob SHA与fingerprint map绑定一致，heading_blocks=66。主仓AGENTS、新学习档案、preflight标记已从main回读确认存在。597 tests / OK来自合并前精确PR HEAD验证，未将其误称为merge commit push CI。
- 初次CI纠偏：旧候选HEAD因E-159新增补充标题后map仍记录65个heading、旧ERRORS blob SHA而失败；已同步inventory与errors_blob_sha，并在更新HEAD重新通过。保留真实失败记录。
- 边界：U27仍default-off；未改Secret/变量/收件人/workflow/cron/Runner权限，未创建重复定时任务。本次只验证历史邮件触发路线一次端到端送达，不代表U27 worker接入或生产定时推送已恢复；这两项仍NOT_VERIFIED。


## 2026-12-28｜PR #205/#206/#207研究文档与数据口径纠偏

- **PR #207 U29来源公开日期**：已合并main，merge `419be6032bd71fc35ecc8fca183e67fac22248d4`；最终HEAD `dd26e8f0083a18f34c925cedab19a8201ae1e491` Run `52151749259` / Job `161264041142` SUCCESS，595 tests / OK，manifest 29/0/1。聆达股份事件日期2025-11-18与首次公开日期2025-11-19分开；深交所PDF确认11-18收到裁定、11-19开市起叠加风险警示，系统发现/消费时间仍UNKNOWN。
- **PR #206指纹字典**：已合并main，merge `f5665a639ab18e82665e23caf9cb39a79cbde202`；最终HEAD `827416ace1d54383c91ce1816f788f32ef50771a`，Run `52151905600` / Job `161264550048` SUCCESS（6 tests / OK，52 entries cover 52 unique E IDs / 65 heading blocks）；Run `52151905601` / Job `161264550255` SUCCESS（595 tests / OK，manifest 29/0/1）。指纹字典计数已与当前main校准，map source_head_sha旧值仍透明披露。
- **PR #205二六三研究案例**：已合并main，merge `5539fe9b330cfb98e49062b554d98e9162f778f7`；最终HEAD `64e157c0ed56c8ef331109fece80d8cb2bf7f10b`，单文件Markdown；12-15当日涨幅更正为+6.22%，12-16为+10.08%。龙虎榜“次日涨跌”列与历史行情已交叉核对。该文档路径未触发PR workflow，明确记录DOC_ONLY_NO_CI，不冒充CI通过。
- 以上均为研究/文档/测试变更；U29仍research-only，不表示PIT完整，不改变生产评分、交易策略或阈值。

## 2026-12-28｜PR #201/#202安全合同修复并按沙箱规则合并

- **PR #202 afterhours U13 optional contract**：已合并main，merge `da58429a2feaf8b8c529c7478ed1f74e6eada6e5`；最终HEAD `5886547f56e2b7804094c24a0de37bcd4014d5de`三项CI全绿：594 tests / OK，receipt-lineage 9 tests + fingerprint 6 tests，derived STATUS 5 tests。Review所要求的“缺失U13 receipt仍不阻断”测试已在main的`tests/test_afterhours_completion_quality.py`与`tests/test_afterhours_liveness.py`存在；未重复造测试。
- **PR #201 public output lineage persistence**：已合并main，merge `e9607d4deee4223c017f5a38eabe065748a99a7f`；最终HEAD `94ee08870f7b38642c80716c55caa0edd7040253`两条CI全绿：595 tests / OK，receipt-lineage专用9+6测试通过。新增SQLite持久化断言，验证公开单元`consumed_output_refs`写入`runs.detail`与`events.evidence_snapshot`；U08在返回receipt、runs.detail和runlog evidence_snapshot三处均不包含该字段。
- **合并原则**：以上均在精确HEAD沙箱CI全绿、behind=0、可合并且无阻断Review后合并；没有等待真实生产数据，不涉及生产Cron/Secret/通知启用或策略变更。

## 2026-12-28｜沙箱通过即合并与非交易日不自锁（已合并生效）

- **规则ID**：`SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`。已进入业务仓main（PR #204 merge commit `bd86129c2dda44414317717eca94215cb9f3cb33`），并接入`AGENTS.md`、全模式启动自检、preflight两处required marker、缺失即失败测试、workflow路径过滤与路径契约测试。中央云仓同步USER_GLOBAL_RULES、AI_SELF_GOVERNANCE、GPT_START_HERE S7.21、AI_WORK_METHOD第34节和学习索引。
- **精确验证**：PR #204最终HEAD `f1bfb7369345d717b7312ffef80d554a4cf413e1`；Run `52149397847` / Job `161256527692` SUCCESS，preflight `missing_rule_markers=[]`，全套`594 tests / OK`，manifest `units=29 errors=0 warnings=1`；Run `52149397891` / Job `161256527524` SUCCESS，fingerprint validator `6 tests / OK`。PR已合并，main已生效。
- **合并规则**：代码/文档/测试PR最终精确HEAD必需CI全绿、behind=0、GitHub可合并且无未解决阻断Review时直接合并；不等待真实生产数据/自然回执。合并不等于生产验收。生产Cron、Runner权限、Secrets、通知启用/收件人、策略阈值和U08仍单独授权。
- **U27**：PR #208已合并main，merge commit `1c55cb2388e39c3a8f7029593c15396fd647e1db`。最终HEAD `ad4ed810fca8787f41199ab6c3109899e14dc2af`三项CI全绿（unit-tests、derive、notification-safety）；586 tests / OK，新增scheduled workflow contract test。main push后的Schedule coverage audit Run `52148318807`与G2G3 STATUS Run `52148318724`均SUCCESS。U27真实外发仍default-off，未配置Secret/变量，未发真实邮件/微信。
- **U29**：PR #203已合并main，merge commit `3b1bff9f2cfc1adc805a3ba0d62815a76df52753`；最终HEAD `6629c57dec14984b0597f32c5902412b8ed48642` Run `52149077428` / Job `161255504821` SUCCESS，587 tests / OK，manifest 29/0/1。移除重复的数据集契约测试，改为扩展既有主测试验证`collected_at=UNKNOWN`。
- **U15周末自然运行**：Run `52052363091`（2026-12-27 schedule）/ Job `160946183639` SUCCESS；组`global_collect`完成并回传runtime-data，单元`u15_global_review`状态`partial`，不是失败。下一A股交易日盘前自然组为2026-12-28 08:40 Asia/Shanghai；已预约08:50复查（现有Automation `Automation_77071fde12588191a1094f6b56bc6031`），只读核对U15闭市上下文消费，不手动dispatch。来源：Fed press 8、Fed monetary 8、ECB press 8；ECB operations empty；EIA两源FetchError。日志显示`offhours_context_saved=2`、`offhours_context_published=0`；周日休市时保存2份闭市上下文，下一A股交易日盘前才消费。runtime-data latest Run ID `u15_global_review-20261227114448-4a4781`，事件日志9条。下一个A股交易日盘前组尚未自然触发/回读，状态`WAITING_FOR_NEXT_SESSION`，不阻断系统和其他单元。
- **仍未完成**：GitHub Repository Description仍显示27，历史写入路径仍为`HISTORICAL_ROUTE_NOT_RECONSTRUCTED`；PR #201/#202已按规则合并；认领账本重复ID、ERRORS历史缺项及U15下一交易日消费回执继续独立跟进。
- **主线快照**：本次规则合并后main HEAD为`bd86129c2dda44414317717eca94215cb9f3cb33`；本段随后写回main作为状态同步提交。


## 历史检查点｜2026-12-28统一故障、陈旧状态与PR基线对账（已被上方最终回执取代）

> 以下内容保留当时证据快照；PR #203/#208/#204的当前状态以本文件顶部最终回执为准，不得把本节旧的Open/Draft/候选状态当作现状。

- **权威main基线**：`59011f248ca448520c7a58e3f7afd634e516c2ef`；`registry.py`已注册U01–U29共29个实现单元。README与`docs/architecture.md`为29单元口径；GitHub Repository Description仍显示27，状态`HISTORICAL_ROUTE_NOT_RECONSTRUCTED`，不得宣告目标能力不可用。
- **PR #204治理调用口**：已把main纳入分支，behind=0；候选HEAD `eb6b6110292b7d4adc43b7e939d596a4f0dda2df`。Run `52148704724` / Job `161254342723` SUCCESS：preflight pass、593 tests / OK、manifest 29 units / 0 errors / 1 warning；Run `52148704731` / Job `161254342876` SUCCESS：fingerprint validator 6 tests / OK，52 entries / 52 unique E IDs / 65 heading blocks，errors_blob_sha一致。PR仍Draft/Open/未合并，main尚未生效。
- **PR #208 U27通知桥**：已把main纳入分支，behind=0；新HEAD `3d348cd1e0ab35ebf0b72d42e6918e84accbdeb9`。Runs `52146779394`（notification-safety）、`52146779404`（full unit tests）、`52146779418`（derived STATUS）均SUCCESS；全量586 tests / OK，derived status 5 tests / OK。PR仍Open/未合并；U27继续default-off，真实通知未启用/未发送/未验证手机收件。
- **PR库存**：本轮API返回30个Open PR、8个Open Issue；数字是库存，不等于有效待开发任务。#201已刷新至main（behind=0），HEAD `91543a88...`两条Run均SUCCESS，584 tests / OK，manifest 29/0/1；#202已刷新至main（behind=0），HEAD `174fd027...`，Run `52147386707` / Job `161250107051` SUCCESS，583 tests / OK，manifest 29/0/1，另有receipt-lineage 9 tests与derived STATUS 5 tests通过；#205文档案例已刷新至main（behind=0），文档专用、无代码测试路径；#206指纹字典刷新至main（behind=0），validator 50/50、583 tests / OK、manifest 29/0/1；#207 U29来源日期修正已刷新至main（behind=0），583 tests / OK、manifest 29/0/1；#208已刷新至main（behind=0），HEAD `6b49239d...`，通知安全mock、586 tests / OK、derived STATUS 5 tests均SUCCESS。#203仍保留旧base/临时workflow路径变更，待#204合并后去掉重复workflow文件再刷新；#190及更老父线仍需内容级去重，不批量合并/关闭。
- **共享workflow单写者**：#204是`.github/workflows/test-pre-layout.yml`唯一主写分支，已补入#202/#203/#208所需精确路径；#202/#208已从各自PR diff移除该共享workflow文件。#203暂保留workflow路径改动以保证其测试触发，待#204合并后移除并刷新；不得并行继续编辑该文件。
- **数据与生产状态**：U13板块资金、U14 BaoStock/Qlib候选的source_available_at/PIT/授权/覆盖率边界仍保留，不进入生产评分；U29 ST生命周期数据保持research-only，系统发现/消费时间UNKNOWN。U15最新可读自然scheduled global_collect为Run `52052363091` / Job `160946183639`，runtime-data HEAD `68e1c2c2ff9ea29479423102959e5150b0da447b`，回执published_at `2026-12-27 11:44:51`、data_date `2026-12-27`、24条global_news；Fed press/monetary与ECB press共24条OK，ECB operations empty，EIA Today in Energy与EIA press均FetchError。该次为迟到补跑且partial，根因UNKNOWN；新错误记录 `ERR-2026-12-28-U15-EIA-FEED-PARTIAL-001`，下一自然调度只读复核。
- **通知验证状态**：公开Runner烟测Run `52118107353` / Job `161156358415`因Runner环境内PushPlus/SMTP变量全部为空，结果`channels=none`、`accepted=False`、`no_notification_channel_configured`；这是执行环境无Secret，不是服务商拒绝，且没有消息发出。记录 `ERR-2026-12-28-NOTIFICATION-SMOKE-PUBLIC-RUNNER-SECRET-SCOPE-001`。禁止把私有Secret迁入公开Runner；私有执行环境不可用时标记BLOCKED_ENVIRONMENT，不把该结果当真实通道测试。
- **治理未闭环项**：中央云仓PR #177已复用既有实现解决legacy claim_id续租归一化候选，原始JSONL Blob未变；公共只读Runner精确HEAD测试待本轮最终文档同步后回执，PR未合并，main仍未修复。业务仓新增E-158/E-159并同步fingerprint map（52/52 IDs、65 headings），validator已通过；历史更早ERRORS正文缺项仍需按原始证据逐条恢复。错误指纹map/ERRORS/周报自动回灌尚不能宣称自动运行。
- **合并纪律（旧口径已废止）**：旧快照中的`EXPLICIT_MERGE_AUTHORIZATION_REQUIRED_001`不再用于阻止符合条件的普通代码/文档/测试PR合并；以`SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`为准。生产Cron/Secret/权限/通知启用/策略阈值/U08仍需单独Owner授权。
- **保护边界**：未合并PR；未修改生产Cron、Runner权限、Secrets、通知开关、交易策略/阈值或U08私有数据；未执行真实外发或交易。
- **唯一协调入口**：GitHub Issue #170（2026-12-28统一故障/陈旧状态对账评论ID `8126466590`）。此检查点为候选分支状态，合并前不代表main的PROGRESS已更新。

---

## 2026-12-28｜规则调用口闭环与历史能力误判防复发（PR #204候选）

- 新增稳定规则 `RULE_TO_CALLSITE_CLOSURE_001`：所有新增长期规律必须有稳定ID、权威规则、现有调用入口、负向/正向测试、精确HEAD验证和回读；优先复用既有入口。
- 新增 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`：先恢复历史成功路径、核对当前环境差异、验证已授权替代路线，再判断能力是否不可用；强制区分三个状态标签。
- 已增量接入PR #204既有 `AGENTS.md`、全模式启动自检、preflight必需标记和负向回归测试，并新增自学习档案；未新增平行入口或workflow。
- 当前状态：PR分支已写入，等待本轮新HEAD CI；PR未合并，main尚未生效；未验证平台自动Hook或生产运行。

## 2026-12-27 16:35 +08｜小艺架构追溯、U29生命周期与全模式安全边界并行迭代

- **main基线**：bbbc8e353745852009a72d6ac92b13ac1b58e26e；本节仅记录候选PR状态，不代表已合并。
- **PR #201｜正常运行公共输出消费追溯**：HEAD 87da6c7ecdf70f72e466d952eead75522d933bc3；Run 52081419172 / Job 161038837965 SUCCESS，584 tests / OK，manifest 29/0/1；Run 52081419176 / Job 161038838323 SUCCESS，receipt-lineage回归及全量584 tests通过。U08隔离夹具证明U08回执结构不新增字段；仅临时测试目录。PR Open/Draft，未合并。
- **PR #202｜afterhours描述合同修正**：HEAD 7e0f4c8effe41ee4fea1bcb5b9c105f429bf64d7；Run 52080924212 / Job 161037219171 SUCCESS，583 tests / OK，manifest 29/0/1；专用receipt-lineage Run 52080924182 / Job 161037219278 SUCCESS；只读状态派生Run 52080924231 / Job 161037219200 SUCCESS，5 tests / OK。仅把U13描述为optional enrichment，不改运行判断。Open/Draft，未合并。
- **PR #203｜U29研究事件数据契约**：HEAD a8f307ab4f00704de539540dea1476eafdafbd9d；Run 52081547598 / Job 161039293363 SUCCESS，584 tests / OK，manifest 29/0/1；18条研究种子均通过纯Schema验证，仍保留research_only_not_pit_complete及UNKNOWN时间。Open/Draft，未合并。
- **U29设计边界**：风险警示法律状态、企业整改履约、经营质量三轴分离；历史事件没有系统发现/消费时间证据时不得进入生产PIT状态机。
- **U26多AI候选**：PR #39/#57不整支合并。main仓库与runtime-data均为公开；#57拟持久化raw_opinion和任意嵌套文本的快照白名单未满足身份认证/DLP/字段schema，故暂缓移植/外部写入。新增规则RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001并接入全模式preflight。
- **边界**：以上均为PR/CI/沙箱证据；无PR合并、无生产自然运行验收。未改评分、阈值、生产Cron/Runner/Secret/真实通知/U08私有数据。

## 2026-12-27｜U29首期已合入main（PR #187）

- **合并回执**：PR #187 已 squash 合并，merge commit `53a3c7df5d13ccce97455060aa772c76742afed1`；Issue #186 已关闭。
- **首期实现**：新增独立单元 `units/u29_early_risk.py`，注册表与总览同步；复用U10/U12/U13公开摘要和U14 market_all，形成U29自己的pending/watch观察池；加入现有daily group并排在U10之后，没有新增cron、中央门禁或全局调度控制。
- **自我学习**：U26将U29登记为研究型来源，沿既有公开输出历史入口收集watch/pending案例，进入3/5/10/20/60交易日成熟度评估。
- **精确验证**：代码/测试HEAD `43d294181b3bbe6f8912792aeb89069c02221cbe`，Run `52071938470` / Job `161008562652` SUCCESS，566 tests / OK；治理manifest artifact `17960584106`，29 units / 0 errors / 1 warning。合并后文件已从main回读确认。
- **未验证**：CI/沙箱通过不等于生产自然运行。首个交易日U29自然运行回执、真实公开数据覆盖与观察池跨workflow恢复仍待验收。
- **后续迭代**：财务报表质量、应收/现金流背离、债务诉讼与股东行为历史结构化接入；卓朗科技等风险型案例PIT回放及正常经营困难/风险修复对照组；误报漏报和提前量验证。

## 2026-12-27｜U29早期风险观察单元设计与首期任务（Issue #186）

- **基线**：main `a93f0fa35605a3ee268d30fe58940497a7997897`；从该精确HEAD创建独立分支，去重检查未发现既有U29分支/任务。
- **目标**：上市公司异常经营与重大风险早期发现，不局限退市公告；八维长期范围为财务质量、经营真实性、债务融资、诉讼担保、股东治理、估值背离、资金与经营背离、外部交叉验证。
- **首期设计**：复用U10/U12/U13公开摘要与U14 market_all，聚合为U29独立pending/watch；U26沿既有历史输出账本收集案例。
- **独立性**：不直读其他单元私有SQLite，不读取U08；不否决其他单元结论，不增加中央门禁、强制依赖、调度拦截、通知或交易行为。
- **完整设计**：单元蓝图 `docs/unit_blueprints/U29-early-risk-watch.md`；大蓝图第24章。

## 2026-12-27｜E-157 指纹登记 + P1-9 方向起步（#185，当前状态入口）

- **PR #185 已合并**（squash，main `10cddb95`）：`ERRORS.md` 登记 **E-157｜跨轮上下文脱敏导致写回凭证不可重构**（fingerprint `context_redacted_credential_unavailable`，关联 `client_channel_false_negative`）；`fingerprints.md` 新字典行；`error-fingerprint-map.json` entries 49→50、heading_blocks 62→63、unique E IDs 49→50，ERRORS Blob SHA + inventory as_of 重算（绑定 main `0c38b07e` 基线）。
- **双 CI 回执**：Run `52065094671`（test-pre-layout 全套）+ Run `52065094701`（error-fingerprint-map CI）均 SUCCESS，绑定精确 HEAD `f38a2897`；本地 validate OK（50 entries / 50 E IDs / 63 blocks）+ 指纹测试 6/6 OK。
- **意义**：P1-9（错误指纹复发榜回灌 ERRORS）方向第一步——新错误即时登记入字典，而非事后回灌；E-157 同类事件下次可直接按 fingerprint 聚合。历史 E-37–E-147 条目的 recurrence 回灌仍待做。
- **边界**：无业务代码/生产 Cron/Secret/阈值变更；不含任何真实凭证值；regression_test=pending（流程性规则，候选补测：凭证占位串检测 helper）。

## 2026-12-27｜G2G3 状态单一来源自动化落地（#184，当前状态入口）

- **PR #184 已合并**（squash，main `39ee4408`）：新增只读 workflow `.github/workflows/derive-status.yml`，与 schedule-coverage-audit 同构（workflow_dispatch + pull_request + push paths 触发，**无 cron、不改生产调度**；contents:read；runtime-data 只读 fetch+archive；产出 `derived-status-{run_id}` artifact，rule `G2G3_STATUS_DERIVE_001`）。此后组级运行状态以派生 artifact 为单一来源，PROGRESS/ERRORS 手写状态表逐步改为引用派生结果（E-148/E-152 根治轨道，P1-7 完成）。
- **双重回执实证**：PR 首跑 Run `52064659498`（绑定精确 HEAD `5017ac3a`）SUCCESS；合并后 main 管道首跑 Run `52064803126`（main `39ee4408`）SUCCESS，`derived-status-52064803126` artifact 已产出（首次完整链路：push main → 自动派生 → artifact 留存）。本地全套 559 tests OK；真实回执冒烟（12-25 全组 8/8 ok、12-26/27 周末 global_collect ok(late)）。
- **自我学习沉淀**：`docs/self_learning/2026-12-27-credential-context-redaction-blocker.md`（fingerprint 候选 `context_redacted_credential_unavailable`：分段凭证只在完整可见当轮有效，跨轮断点续作须重新获取；降级路径=patch 导出+匿名只读监控）。
- **边界**：只读观测，不写 runtime-data、不 push、不触发补跑、不改生产 Cron/Secret/Runner 权限/策略阈值/真实通知/U08 私有数据。

## 2026-12-27｜#7 缺口落地：U08 持仓输入 fail-closed 校验（当前状态入口）

- **PR #183 已合并**：main HEAD `5e2ed306`（squash merge）。PR #7 独有增量在当前 main 干净重放（原 base 为旧 integration 分支，落后 800+ commits 不可整体合并）：`_validate_positions` 显式校验——非数组顶层/缺 symbol/symbol 重复/cost-qty 缺失或非数字/非有限或负数/available 非数字或越出 0..qty → ValueError，不再静默伪装成空持仓；损坏 JSON 报错不吞；文件缺失仍为合法“未提供持仓”→skipped；空数组仍合法；数值规范化 float、symbol 小写、available 缺省为 qty。CI Run `52061059470`（pull_request 事件，精确 HEAD `9b49c55d`）SUCCESS；本地全套 559 tests OK（原 554 + 新 5，tests/test_u08_position_input.py）；治理自检 28 units 0 errors。
- **CI 路径过滤器补全**：test-pre-layout.yml PR paths 新增 `units/u08_position_t.py` 与 `tests/test_u08_position_input.py`（E-156 同模式修复，#165 先例；纯测试 workflow，无生产 cron 改动）。否则 u08 改动不触发 CI 回执。
- **PR #7 已关闭**：superseded（reason comment 已附，分支保留历史，可 reopen）；PR 库存治理文档 §4-1 完成，open PR 降至 21。
- **边界**：positions.json 仍为本地私有数据（不入 Git/runtime-data/共享池/公共 Runner/简报）；U08 行情/计算/评分与做T逻辑、生产 Cron、Secret、Runner 权限、策略阈值、真实通知均未改。生产自然回执仍待 12-28 验证（见上段 P0）。

## 2026-12-27｜PR 库存五态治理执行 + G2/G3 状态单一来源 PoC（当前状态入口）

- **PR 库存治理已执行**：依据 #181 缺口报告 P1 任务，对 45 个 open PR 做五态对照后关闭 23 个（superseded 16 + duplicate_candidate 7，全部附 reason comment，可 reopen）：#2/#5/#6/#8/#16/#17/#19/#20/#21/#22/#23/#26/#27/#28/#30/#31/#42/#51/#52/#55/#56/#58/#59。依据与保留清单（22 个真实缺口）见 `docs/self_learning/2026-12-27-pr-inventory-governance-and-issue111-approval-card.md`；main 未实现的适配器族（#9–#15/#18）与跨 AI 协作族（#24/#25/#29/#39/#54/#57）均保留为真实缺口。#111 审批卡同文档落盘：待 12-28 #167 幂等生产首验后再评估合并。
- **G2/G3 状态单一来源 PoC 已合并**：`ci/derive_status.py` + `tests/test_derive_status.py`（新增 5 tests，全套 554 tests OK）。从 runtime-data 回执只读派生 STATUS（rule `G2G3_STATUS_DERIVE_001`），latest-attempt-wins 契约（later failure 不被早前 success 遮蔽）；真实回执冒烟验证 12-25 全组/12-26/27 周末 global_collect 输出正确。仅 stdout/--out 输出，不 push、不写 runtime-data、不做门禁。
- **边界**：未改生产 Cron、Secret、Runner 权限、策略阈值、真实通知或 U08 私有数据；未 force-push、未删除分支。

## 2026-12-27｜现状缺口核查与下步迭代建议报告（当前状态入口）

- **核查基线**：main HEAD `21feab55`；runtime-data `68e1c2c2`（snapshot 52052363091）；远端 open PR 实时回读 45 条；schedule-coverage-audit Run `52054251198` SUCCESS（12-25~12-27 覆盖 0 missing）。
- **12-27 上午迭代报告 P0 全部完成合并并实证**：#164 U01/U02/U04 watchlist 回退（merge `2084dea6`，504 tests）、#166 calendar-watch 持久化修复（`e4c4386d`，498 tests）、#167 组级幂等（`af884cea`，506 tests）、#165 指纹字典（`5e7c518b`）、schedule-coverage-audit（`3cec4afb`）；周末 global_collect 迟到补跑 ok(late)。
- **当前真实缺口（P0）**：12-28 周一首个交易日全组自然调度回执、#167 幂等生产首验、U28 T1 就绪证据（仍 ready_for_t1=false）、#166 修复后首个自然 schedule。P1：45 open PR（44 Draft）五态对照清理、#111 afterhours fallback 待 Owner 审批、G2/G3 状态单一来源自动化、#145/#146 数据资格 UNKNOWN 项。P2：U27 真实通知启用（需授权）、已合并分支清理。
- **完整报告**：`docs/self_learning/2026-12-27-gap-check-and-iteration-recommendations.md`（核查依据十项逐条对照、缺口清单、12-28~12-30 执行顺序建议）。
- **边界**：本轮只读核查 + 文档落盘；未改代码、workflow、生产 Cron、Secret、Runner 权限、策略阈值、真实通知或 U08 私有数据。已暴露 PAT 建议尽快轮换。

## 2026-12-27｜台账对称性回读核对（远端 API 实时状态为准；当前状态入口）

- **核对基准**：main HEAD `22b6a63`；远端 PR 共 173：已合并 49、Open 45、关闭未合并 79。本段为远端回读的当前状态入口；下方历史流水保留当时记录，不再逐条回改。
- **状态更正（远端已 closed 未合并，旧快照仍标 Open）**：
  - #60 U28 只读 SQLite 审计：closed 未合并（分支末 HEAD `317ac0b28d`）。审计结论 ready_for_t1=false：baseline_ready_count=0、broad_path_status=warming_up、receipt run_id=UNKNOWN、实际 17:17 超出 10:25–10:45、watchdog 三窗口缺失；继续等待下一交易日自然回执，不凭绿色 workflow 判 T1 就绪。
  - #126 全模式启动自检文档：closed 未合并（HEAD `e063586645`）；等价启动自检规则已由 #176 / #179 合入 main，`ci/xiaoyi_full_mode_preflight.py` 已接入可调用入口。
  - #164 U01/U02/U04 证据缺失回退：closed 未合并（HEAD `e28441f200`）；该功能已由 #173 合入 main（merge `2084dea6`），旧 PR 不再作为状态依据。
- **补登主账：15 个此前未纳入 PROGRESS 的 Open PR**（早期堆叠/重复候选为主，待逐条判定被 main 替代或保留为真实缺口；当前不影响 main 运行）：
  - 数据源健康度留痕重复候选：#18 `6dccce0da1`、#19 `0b9d052f43`、#20 `752ceeb9d1`、#21 `d7067959f6`、#22 `01a99dd9fd`、#23 `6f29e3bfad`。
  - 治理/生命周期隔离/跨 AI 交接草稿：#24 `1f0162f8ba`、#25 `08ccb03ecb`、#26 `5086345ac3`、#27 `a78cd875f0`、#28 `a955163409`、#30 `0a91d2ba35`、#31 `3da7ff0232`（Draft）。
  - 研究/规则候选：#32 `b982d418f7`（二六三消息催化与资金态度复盘案例）、#34 `aab092ad0b`（U06 妖股叙事与资金承接闭环规则）。
- **已修正**：注册表 UNITS 与 PLANNED 的 9 对单元 id 错位已对齐到代码 unit_id（u15_global_review / u16_prewarm / u19_double_check / u20_afternoon_watch / u21_tail_watch / u22_close_archive / u24_weekly_review / u26_learning / u27_display），PROGRESS 状态表同步；cli list 28/28 全部识别，治理自检 0 issue，536 tests OK。跨仓接口对接（ai-cloud-workstation、cloudops-control）代码层尚未落地，仅文档约定。
- **边界**：本次仅回读远端状态并同步台账文字；未改代码、workflow、cron、Secret、Runner 权限、策略阈值、真实通知或 U08 私有数据。

## 2026-12-27｜U14全市场数据源探针实证补充（研究隔离，不接生产）

- **Qlib归档**：Run `52011819502` / Job `160815734655` SUCCESS；883,089,271-byte归档SHA正确，71,487/71,487文件manifest逐项校验通过。证券主表5,557唯一代码、333条退市标记；64只不在all.txt（退市年份1999–2009）；all.txt中3只缺日线（000787.SZ、000805.SZ、600003.SH），daily close无all.txt外代码。四只目标股票与QTrade样本匹配。当前PR #145脚本Blob `3000c4217f31245f9d3b74d96a0b9ecde30d38d1`与该Run受测脚本一致；刷新到当前main后的HEAD无新Run。
- **BaoStock API**：客户端0.9.4。证券主数据9,088条，其中股票5,570只、带退市日期/状态345只；退市样本600003.SH有2,547条历史日线、245条ST记录、296条停牌记录，复权因子7条。Run `51962173445`定向补查Qlib缺失三只：000787.SZ 3,785条、000805.SZ 3,590条、600003.SH 2,547条；均在末日历史证券池中。
- **四日全市场样本**：Run `51960625911` / Job `160652821445` SUCCESS，2024-07-16/2024-08-19/2024-08-23/2026-09-16全A股分别5,111/5,103/5,102/5,220行；ST分别143/130/129/201；停牌分别17/14/14/14；状态字段异常0、复权因子异常0；四只目标股票批量与逐股接口逐字段一致。
- **停牌空值更正**：Run `52011613378` / Job `160815250564` SUCCESS；2024-07-16全A股5,111行、停牌17行，OHLC价格形态异常0、停牌量额缺失17、非零成交量额0。供应商对停牌量额返回空字符串时必须记UNKNOWN，不能填0；显式数值0与空字符串必须区分。
- **资格边界**：Qlib归档验证仅覆盖该归档和所抽截面；BaoStock四个历史日截面和样本API验证不证明全历史连续覆盖。BaoStock底层行情数据再分发/生产使用权未知；source_available_at/provider发布时间缺失；Qlib历史PIT未认证；复权口径差异需单独映射。#145/#146刷新到当前main后无新PR/Push Run，受测脚本/工作流Blob保持一致；不标ASOF_READY、不接生产、不公开分发原始数据。
## 2026-12-27｜U01/U02/U04独立watchlist缺证据回退（最新增量）

- 旧PR #42父分支相对当前main落后720 commits，不能整体合并。#51/#52/#55/#56中的U13/U14、Watchdog receipt/order、unsupported mode guard均已有当前main替代；PR42的time_context/performance/fund_flow_windows helper也分别被core.clock+core.facts、U24/U26、U13窗口实现替代。已向相关PR写入去重审查评论。
- 仍未覆盖的真实缺口是U01/U02/U04：同日板块/成员/K线证据缺失时，用户配置watch_symbols与各unit自身active符号会被直接丢弃。已选择性移植到PR #164，当前HEAD `e28441f200305ade6b0c71d183f3d8a2340bea47`，base当前main `24ed8d5`，8 files，Open/Ready for review，未合并。Run `52023320899`、`52023640868`、`52023798020`依次发现U01/U02/U04缺少显式pending空箱；三者均已修复并新增缺市场快照测试。精确当前HEAD Run `52023990659` / Job `160854626754` SUCCESS，504 tests / OK，manifest 28 units、0 errors、19 warnings。
- 回退只保留unscored/pending并标注unverified，不进入candidate/recommend、不发布为已验证事实；只读取各unit自己的store，不跨unit共享watchlist。U08代码和私有数据完全排除，不改策略阈值或生产调度。
- 活动认领：`gpt-xiaoyi-u01-u02-u04-watchlist-fallback-20261227`，写入中央治理PR #162分支，租约至2026-12-27T00:14:54Z；尚未合入中央main。测试完成后释放。
- PR #42及#51/#52/#55/#56保持历史分支，不整支合并；其余fallback测试需逐项对照当前main后再决定是否移植，不阻塞其他READY任务。

## 2026-12-27｜最新main实时续接与多窗口去重（本节为当前状态入口）

- 当前main HEAD：`24ed8d55eb4daf684818823914f8f654d7fe1cf0`；本节按最新远端回读更新，下面旧快照均保留为历史。
- 已合入main并有精确CI回执：
  - #157 U26案例生命周期/成熟度账本：merge `1720417e7ac1bb0082fe2011426783d835971b8d`；Run `52018297327` / Job `160836456083` SUCCESS，424 tests / OK。
  - #158 U23–U25复盘消费者接入U26：merge `df1aedc7fee4a4dafd7b6f5714d865b9614ea861`；Run `52018726609` / Job `160837788140` SUCCESS，439 tests / OK。
  - #159 U27 default-off通知outbox/race-safe worker：merge `1f482d25354b3f2f4ec63398e8535b74f9992d5c`；Run `52019280837` / Job `160839582124` SUCCESS，460 tests / OK。provider全mock、双opt-in、CLI二次确认和市场窗口限制保留，真实发送关闭。
  - #160 U14隔离市场广度/分钟历史适配器：merge即当前main `24ed8d55eb4daf684818823914f8f654d7fe1cf0`；功能HEAD `b53a2cdad24deee1cea15bacbb6b07d10ee56fdc`；Run `52020127092` / Job `160842300384` SUCCESS，495 tests / OK，manifest 28 units、0 errors、19 warnings。适配器仍default-off；source_available_at、分钟交易日期/时区、量额单位、第二同语义源及完整证券状态仍UNKNOWN/PARTIAL，不进入ASOF_READY或生产评分。
- 已替代/关闭的旧候选：
  - #133/#143 closed且未合并，由#159替代；#137/#140 closed且未合并，由#157/#158替代。
  - #144 closed且未合并；其U14实现由#160整合合入。旧PR的492-test修复回执保留为历史，当前main验收以#160的495 tests为准。
  - #131由#155替代；#138 closed未合并。旧分支保留历史，不再重复开发。
- 当前开放候选（不互相阻塞）：
  - #126小艺全模式启动自检文档：HEAD `e063586645c11101628014432a86d3478c9ecbbc`，base当前main；差异仅AGENTS.md与启动自检文档，Open/非Draft/Ready for review。Run `52019522231` / Job `160840373580`的460 tests / OK绑定此前HEAD `98835587943ccfb377331634271fe69cde1760c3`；当前HEAD是文档刷新，无新PR Run。仓库入口文档不是平台自动hook。
  - #145 Qlib全量档案资格研究：已刷新到当前main；HEAD `8b8b86f6bf16f1d3743f5ae8b025789b3dfb03d8`，仍Draft/Open。脚本Blob `3000c4217f31245f9d3b74d96a0b9ecde30d38d1`与先前Run `52011819502`受测脚本一致，但当前HEAD无新PR/Push Run；不宣称当前HEAD完整CI通过。Tushare授权、系统PIT和退市覆盖仍UNKNOWN/PARTIAL。
  - #146 BaoStock资格研究：已刷新到当前main；HEAD `52d0a7f05d4c0621671b8c7497786e78de439888`，仍Draft/Open。Run `51962173445`与`52011613378`是有限历史样本/停牌形态探针，不等于完整证券状态、数据授权、PIT或复权认证。
  - #60 U28只读SQLite审计：HEAD `864e8b3dd4cf4e1f49e3bd05cad1c2f337832f35`，base当前main；Audit Run `52021399980` / Job `160846382134` SUCCESS，16谓词测试；Unit-tests Job `160846396321` SUCCESS，502 tests / OK，manifest 28/0/19。真实runtime artifact明确`ready_for_t1=false`：SQLite integrity=ok、U28 normal/success、fact_date=2026-12-25、broad_snapshot_rows_written=5584；但baseline_ready_count=0、broad_path_status=warming_up、receipt run_id=UNKNOWN、实际17:17超出10:25–10:45、10:07/10:27/10:47 watchdog窗口缺失且无prelayout catchup。绿色workflow不等于T1就绪；只读等待下一交易日自然回执。
  - #111 15:45 afterhours fallback的独有增量是生产Cron触发，已评论需Owner专项批准；本轮不改Cron、不合并，且不阻塞其他READY任务。
- 跨窗口去重：小艺仓库重复PROGRESS PR #162已closed/unmerged并指向#161；当前#161仅同步PROGRESS/ERRORS。中央云仓另有独立PR #162，涉及两个中央治理看板和claim ledger，不与小艺仓库PR #162混淆。
- 认领与库存：中央claim ledger主线当前仍无未过期lease；PR #60的短期claim仅写在中央云仓PR #162分支，未合入主线，不能宣称已进入正式ledger。active-task-index仍为`2026-12-25T23:46:40.299Z`旧快照、`inventory_complete=false`，不得把旧计数当作当前完整任务总数。
- 外部AI：本轮未取得Doubao宿主新鲜heartbeat/accepted/started/terminal receipt，未调用第二模型；外部AI状态UNKNOWN，不阻塞小艺独立READY任务。
- 生产/真实环境未验证：自然周末RSS、真实市场数据PIT、完整上市退市/ST/停牌覆盖、自然盘后/盘中回执、真实通知送达。未自动合并PR，未改生产Cron、Secret、Runner权限、真实通知开关、策略阈值、U08私有数据或交易行为。
- 下一步：等待#60下一交易日自然运行补证据；并行推进#126独立Review、#145/#146资格研究及#111审批隔离；任何一个等待项不得冻结其他READY任务。

## 2026-12-27｜U15全球情报与U13板块资金适配器整合后检查点（本节优先；下方旧快照均为历史）

- 当前main：`b11a4c7188ea8bb98c7c8cc6d720822bffa6e1a2`。
- 新增已合并：
  - #154 U15全球官方RSS/Atom新闻、周末闭市上下文、U16跨日新鲜度校验、U27安全展示：`ac8c48f0b4ab7bb857cec681f84bab8ee9888439`；376 tests / OK，manifest 28 units、0 errors、19 warnings。
  - #155 U13行业/概念资金源隔离适配器：`b11a4c7188ea8bb98c7c8cc6d720822bffa6e1a2`；398 tests / OK，manifest 28 units、0 errors、19 warnings。Eastmoney动态f62分页覆盖UNKNOWN；THS快照无PIT时间；适配器未接U13生产评分，live probe手动触发。
- 前序已合并：#128/#130 U13个股资金窗口与历史资金修复；#147日历公告脚本入口；#148 U14来源时间严格校验；#149 Watchdog/POOL_TEST隔离；#150事实写入血缘；#151同秒快照不可变；#152 G3/G4只读治理观测；#132 PROGRESS；#153 D1-D9文档状态纠偏。
- 已关闭为superseded：#121、#123、#124、#125、#129、#131、#136、#139、#142。对应功能已由#149/#150/#151/#152/#153/#154/#155干净整合替代；旧分支保留历史，不再作为当前mainline入口。
- 当前开放/待复核候选：
  - #137→#140：U26案例成熟度及U23-U25消费链；先与#138去重，再在当前main基线上整合。
  - #133→#143：U27通知outbox/并发锁；继续default-off/mock-only，禁止启用真实发送或配置Secret。
  - #144：U14市场广度/分钟线；source_available_at、时间/单位未闭环，不进ASOF_READY或生产评分。
  - #145/#146：Qlib/BaoStock资格研究；PIT、证券状态、复权、数据授权未全部验证。
  - #126：启动自检文档，原base已随#132合并失效，需干净重放并核对权威入口。
  - #111：15:45 afterhours fallback需与#149 Watchdog契约去重；不得重复增加生产调度。
  - #60：U28只读SQLite审计工具，需核验只读边界和是否已有等价实现。
  - #138仍标注Superseded candidate，待核对与#137差异后关闭或记录独有部分。
- 旧#58/#59等真实微信/邮件通知草案不自动启用；无Secret、无真实发送授权，不与#133 default-off outbox混淆。
- **共享文件责任**：本次PR156同步PROGRESS/ERRORS/blueprint；合并后以main为唯一状态入口。后续修改共享文档前先回读Blob，避免并行覆盖。
- **验收分层**：#154/#155为沙箱/公共Runner测试通过；真实RSS自然周末采集、真实Eastmoney稳定可用、THS PIT时间、自然盘后及实盘均未验证。runtime-data本轮未读取。
- **安全边界**：未改生产Cron、Secret、Runner权限、真实通知、策略阈值、U08私有数据或交易行为。#154复用现有global_collect；#155的真实探针仅workflow_dispatch手动触发。

# 小艺选股做T · 进度一览表（实时更新）

## 2026-12-30｜第一百零三段 21:57–22:20：补发早报内容异常归因与渲染修复（U27_RENDER_VALUE_FIX_001）（as_of 2026-12-30T14:20:00Z；source_main_sha: 11186cb）

- **触发**：Owner 21:57 排查补发早报异常（多单元推荐 0、摘要只出字段名、fact_date=UNKNOWN）。
- **归因（三层）**：①**A类·模板渲染缺陷（主因）**——u05/u07/u09/u10/u13 在 u27_display 走 else 兜底分支只打印前 3 个字段名不打印值；对照 runtime-data 仓库真实 latest.json 逐单元核实：数据全部完整（u05 弱势/退潮冰点/5584家/36.3分+领涨板块、u07 推荐 3 只、u09 做 T 推荐 8 只天融信 100 分、u10 公告 12 只、u13 活跃 10 只宁德时代 132.88 亿），丢失纯因渲染；②**B类·防伪原则副作用**——u13/u15/u23 payload 无 fact_ref，顶层 data_date 按既有原则（test_u27_stale_date_priority 锁定）只能证旧不能证新→归未知来源区，非数据问题；③**C类·真实时序现象**——u01/u02/u04 早报时点（11:06 盘中快照）推荐 0 属实，17:15 盘后版 u01 推荐 2 只、u09 推荐 8 只，非 bug。
- **修复（只动渲染，不动分类原则）**：u07/u09 并入 recommend 型渲染分支；u05 新增市场阶段/情绪阶段/宽度/生态分/领涨板块行；u10 新增公告标的清单；u13 新增目标日期/运行模式/活跃资金明细；u23 增加「复盘日」标注消除歧义。全量 2569 tests OK + preflight pass；4 个新守卫测试用生产真实 payload 形态锁定（值必须渲染，不得退化为字段名）。
- **B类待 Owner 决策**（不擅改安全语义）：选项 a）生产单元 u13/u15/u23 写入 payload 级 fact_ref（源头修复，需单元重跑生效）；选项 b）修改「顶层 data_date 不作新鲜证据」原则（放宽防伪，需改锁定测试）。维持现状=三个单元继续在未知来源区展示。
- **边界**：未改 stale 分类原则/评分/调度/交易/U08/runtime-data；渲染修复影响后续所有简报（早报/尾盘/盘后/日简报）。

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。

## 2026-12-29｜GPT《框架缺口与优化方案》逐条核查（当前状态入口，as_of 2026-12-28T22:40:00Z；source_main_sha: d48faad）

> 证据与细节见 `docs/audit/2026-12-29-gpt-gap-plan-verification.md`；本表只记结论。

| # | GPT 缺口项 | 核查结论 | 一句话依据 |
|---|---|---|---|
| 1 | U13 资金数据覆盖 | **属实** | fund_flow_daily partial：25 只宇宙/10 有历史/15 未覆盖、records=1082、cursor=10 未跑完 |
| 2 | U14 行情时间质量 | **属实** | market_all partial：source_timestamp=missing、date_verification=unverified（sample_date_mismatch） |
| 3 | 自动调度稳定性 | **属实（P0）** | 12-28 missing=premarket/auction/close/afterhours；scheduled-run 延迟数小时；afterhours 跨日记到 12-29 |
| 4 | U26 学习样本 | **属实** | library_total=15、matured=0、horizon_complete 全 0、learning_candidates=0 |
| 5 | U28/U29 研究能力 | **部分属实** | U28 有产出（8/19/32）；U29 watch=0、pending=12、coverage={} |
| 6 | 多 AI 协作质量 | **部分属实** | 池内仅 xiaoyi1 1 个 AI；compare agreements=11/xiaoyi_only=92；共识字段 bug 已修复（#284） |
| 7 | 选股结果偏差 | **部分属实（不可量化）** | 无成熟样本；6/13 单元空转、u09 全 recommend、风格集中 |
| 8 | 稳定性专项检查 | **不属实（已存在）**；告警化属实 | 12 项只读审计已存在；但只读不告警 + 两个 workflow 高频失败 |
| 9 | 整改优先级 | **可调** | P0 应为调度延迟/跨日归属；P1 数据可核验+告警化；P2 U29/空转单元/多AI多样性；P3 U26 样本 |

### 补充核查（2026-12-29 第二轮，用户点名 8 项）

| # | GPT 说法 | 结论 | 一句话证据 |
|---|---|---|---|
| 1 | U13 覆盖 25 只 | **属实** | 宇宙 25 / 有历史 10 / 未覆盖 15 / records 1082 / cursor=10（分页未跑完） |
| 2 | U14 data_date=null | **属实（回执层）** | 5 份回执 u14.coverage.market_all.data_date 均 null；fact 层 data_date=采集日且 unverified |
| 3 | afterhours 01:40 跨时段 | **属实** | group=afterhours / phase=premarket / 01:40 CST / 记 12-29 账 |
| 4 | runtime-data 仅 5 份回执 | **属实** | data/logs 5 个 ci_*.json |
| 5 | PROGRESS.md 停在 12-28 | **不属实（已更新）** | 顶部已是 12-29 第36–40段 + 一览表核查表 |
| 6 | 开放 PR 17 个 | **属实** | 存量 17（Draft 为主），本轮后 18+ |
| 7 | 描述 27 vs 注册表 29 | **属实（描述过时）** | repo description 27；registry.UNITS=29；GROUPS["all"]=28（不含 u08） |
| 8 | PR #285 新鲜度/risks 语义 | **属实，已修复** | 加 fresh_days + risk_note/reason 分离；824 tests OK |

### 阶段 5 状态更新（截至 12-29）

1. ✅ 多 AI 共享池云仓落地 + 小艺1 加入（#278）
2. ✅ 共享池 snapshot 白名单中转 + 对比闭环（#282）
3. ✅ U27 outbox 只读审计（#280）
4. ✅ 调度“应跑未跑”实时只读观察（#283）
5. ✅ 小艺1 共识推荐生成 + 共识审计字段修复（#284）
6. ✅ 小艺1 公开输出推荐生成（带公开理由）（#285）
7. ⏳ 调度延迟根因（GitHub cron 队列延迟 + 跨日归属）——待 Owner 决策是否调整 cron/兜底
8. ⏳ 多 AI 第二成员加入（需 Owner 决策）


## 2026-12-28｜P4 决策：公共仓与私仓并存、暂以公共仓为主 + 大框架下一步优化规划 + 接口入口同步（当前状态入口，as_of 2026-12-28T03:35:00Z；source_main_sha: 0fb2c71b）

### P4 决策（用户确认）

- **不是迁移**：公共仓与私仓（`ai-cloud-workstation`）**两边都保留**。
- **现阶段（12-28～12-31）以公共仓为主**：私仓 Free 额度耗尽（自然月 2027-01-01 重置），这几天用公共仓保证调度与通知可见。
- **2027-01-01 自动切回私仓**：额度恢复后自动切回私仓为主；切回并验收通过后，再删除公共仓。
- **待办**：12-31 前确认私仓额度恢复与 runner 可用；1/1 切换后跑一轮验收；验收后再决定公共仓删除时机（需单独确认）。

### 接口入口清单（本轮同步）

| 入口 | 路径 / 方式 | 说明 |
|---|---|---|
| 定时调度 | `.github/workflows/scheduled-run.yml`（schedule） | 各时段分组，见 `docs/deployment.md` 调度表 |
| 手动触发 | workflow_dispatch（group / mode） | 网页 Actions 或 `gh workflow run scheduled-run.yml -f group=... -f mode=normal` |
| 外部兜底 | 小艺Work cron `20,50 8-15 * * 1-5` → `~/bin/xiaoyi_watchdog_dispatch.sh` → dispatch watchdog | 独立于 GitHub schedule 通道（E-163） |
| 通知入口 | U27 outbox → `ci/process_notifications.py --confirm-external-delivery` | vars 双开关 + 6 项 secrets；市场窗口内发送 |
| 状态中转 | `runtime-data` 分支（`ci/snapshot.py restore/save`） | 每轮 restore→run→save |
| 审计入口 | `ci/schedule_coverage_audit.py`、`ci/validate_error_fingerprint_map.py`、freshness workflow | 只读观测 |
| 命令行 | `python3 -m cli list/run/report/selfcheck/recover/replay` | 单单元运行/自检/回放 |

### 大框架下一步优化规划

**阶段 0：本周（12-28～12-31，公共仓运行期）**
1. 通知连续性：连续 2-3 个交易日观察 U27 自然送达回执；确认 PushPlus 是否需设为优先渠道（待 Owner 决定）。
2. 外部兜底回执：观察每交易日 8:20～15:20 每 30 分钟的 dispatch 回执，2 天后评估是否降频。
3. 私仓切换预案：12-31 前确认私仓额度与 runner；1/1 切回私仓并验收，再决定公共仓删除时机。

**阶段 1：数据质量（P3 归因后的跟进）**
4. u14 日期可核验：评估为 sina_rank 补日期或改用带完整时间戳的备用源，目标 partial→success（不改阈值）。
5. u13 资金流覆盖：核查 25 只中 5 只仅 fallback 的覆盖缺口。
6. 盘中分钟数据：观察 3 只缺失 + 3 只 proxy outlier。

**阶段 2：防复发与治理**
7. E-164 防复发：给 `scheduled-run.yml` 加静态检查，确保 unit step 与 worker step 都传 U27 vars。
8. E-163 外部兜底：入口/频率/幂等边界已写入 deployment；后续可加“兜底健康度”只读审计。
9. 接口入口单一清单：README / deployment / blueprint / PROGRESS 同源维护。

**阶段 3：能力推进**
10. U15 全球新闻、U29 风险研究的 PIT/数据资格边界。
11. U26 多 AI 比较能力的安全边界补齐（历史遗留）。
12. 120/240 日长周期评估扩展。

**阶段 4：小单元协同优化（2026-12-28 全部完成，第20–29段，PR #268–#277）**
1. 评估阈值单一源 core/eval_thresholds.py。
2. optional_facts 语义 + uses_facts 漂移收口。
3. 跨单元共识度只读审计 ci/unit_consensus_audit.py。
4. 单元-模型适配分配表 docs/model_assignment.md。
5. 多 AI 共享池 core/multi_ai_pool.py。
6. 多 AI 推荐对比只读审计 ci/multi_ai_compare_audit.py。
7. 分支-主干一致性只读审计 ci/branch_parity_audit.py + CI 接入。
8. U29 风险线索只读标注 core/risk_annotation.py。
9. 单元产出健康度只读看板 ci/unit_health_dashboard.py。

**阶段 5：多 AI 系统完善（2026-12-28 起）**
1. ✅ 多 AI 共享池云仓落地 + 小艺1 加入（MULTI_AI_SHARED_POOL_CLOUD_001，第31段）。
2. 多 AI 共享池跨 workflow 持久化评估（snapshot 白名单同步）。
3. U27 outbox 只读审计（queued/accepted/stale/通道分布）。
4. 调度覆盖“应跑未跑”实时只读观测。
5. U29 partial 归因（coverage 为空）。
6. E-163 调度延迟根因继续观察（不重复建触发器）。

---
## 2026-12-26｜Issue #141全框架修复续接检查点（优先于下方历史状态）

- **本轮代码基准（文档同步前）**：`1b108351339ef4b52a1b93522eb598a95d9d11cc`。本轮已重新回顾 `AGENTS.md`、`docs/blueprint.md`、`ERRORS.md`、跨仓库架构、部署说明、Issue #141、关键PR patch/review/Actions。runtime-data分支本轮未重新读取，仍不得把旧快照写成最新生产回执。
- **蓝图约束**：业务单元独立判断、失败隔离、共享事实池只读消费、U08私有隔离、只提示不下单；G1–G4只读观测，不做中央否决/统一评分/自动改策略。闭市test允许运行，calendar unknown不升级为全局休市门禁。
- **PR当前回读（均Open/未合并；CI仅绑定所列精确HEAD）**：

| PR | 当前HEAD / 代码测试证据 | 当前结论与依赖 |
|---|---|---|
| #121 | `c92254597bcfa5419ca1d5ec0a670071baffd647`；Run `51913290390` / Job `160503301530` SUCCESS，244 tests / OK | 已同步最终文档检查点；在当时main `3bce76be4fb62cf41184600a1fe077b16ac7cbd2`上ahead 4 / behind 0、mergeable clean；差异仍仅日历脚本与测试。最终HEAD独立COMMENT复核完成。main后续仅有文档更新，合并前仍须核对最新base。待Owner决策；合并后自然schedule验收。 |
| #125 | `b5a18a000c6e772e949d414a4fd8222f0715d98c`；Push/PR双事件Run `51912420065`、`51912423858`均SUCCESS，270 tests / OK | POOL_TEST日期路径与symlink逃逸已修复；相对其原base曾为mergeable clean；main后续文档已更新，整合前需刷新/解决文档差异。待Owner独立Review/决策，不自动合并；生产未验证。 |
| #128 | `e14fc65801978b442c6c03e671993ade6e46d147`；Run `51889146455` / Job `160426223001` SUCCESS，250 tests / OK | U13交易日窗口缺日隔离、as_of当日排除、calendar override已补；GPT独立COMMENT复核无新阻断项（Review 6513042955）；待Owner决策，先于#130。 |
| #130 | 最终PR HEAD `5b8badb5ad07bd6bc5ea0e2fd303786e86059a3f`；代码/测试HEAD `f1d5e802dd1af277dab488466c21fed0c4285b9c`，Run `51914310385` / Job `160506531741` SUCCESS，246 tests / OK | afterhours fetched_at与E-146重复供应商日期入口已修复；最终HEAD之后仅3份文档变化。等#128整合后刷新/重测。 |
| #139 | `757d9d65915dabce74f7d8e858c1cdf405af4032`；Run `51909800513` / Job `160492213066`、Run `51909803603` / Job `160492223195`均SUCCESS，248 tests / OK | facts/events/outputs写入血缘字段已实现；GPT独立COMMENT复核无新阻断项（Review 6513081150）；共享`ci/run_group.py`，必须等#125整合后刷新；#123再消费。 |
| #123 | `d3d36621df2dd67f6270981da15f6464d290ec00`；历史精确HEAD双Run均259 tests / OK | G3/G4只读视图；依赖#139字段，且共享test-pre-layout workflow，待上游整合后刷新重测。 |
| #124 | `d7ae724ee51f38a61f85840ed261d64ddf3b2732`；Run `51913806130` / Job `160504940225` SUCCESS，258 tests / OK | RSS RFC2822/Atom ISO发布时间已受as_of约束；future/unknown条目隔离计数保留；新负例通过。最终HEAD独立COMMENT复核完成；PR Open/未合并。 |
| #137 | `6b927e69d541e1ff1655aab798c284079d848209`；Run `51913914667` / Job `160505282874` SUCCESS，268 tests / OK | U26按交易所预期交易日核验3/5/10/20/60日；缺日/重复日/日历unknown不再误成熟；data_quality_flags合并覆盖问题已修复。最终HEAD独立COMMENT复核完成；PR Draft/Open。 |
| #140 | `12894277e528a03fb2364c306a8cee1a237223e2`；Push/PR双Run `51912281274`、`51912287038` SUCCESS，274 tests / OK | U23/U24/U25消费者与U26摘要接口；stacked在#137，等待#137审查修复与基线更新后再刷新。 |

- **依赖顺序**：#121独立；#125 → #139 → #123；#128 → #130；#137 → #140；#123/#124/#125共享test-pre-layout workflow，集成时按序刷新和精确HEAD重测。共享文件不并行覆盖。
- **本轮新发现已修复候选**：#124未来发布时间PIT、#137逐股日K交易日完整性/重复日期均已修复并在最终HEAD CI通过；仍未合并，不能写成main/生产已完成。
- **本轮已执行**：#121分支已同步最终文档检查点并在精确HEAD `c92254597bcfa5419ca1d5ec0a670071baffd647`重新跑244 tests / OK；已对#121、#124、#137提交独立COMMENT复核；Issue #141同步#121/#124/#137/#130/#139状态。
- **本轮未执行**：未合并任何PR，未运行生产单元/自然schedule，未改cron、Secret、Runner权限、策略阈值、通知或U08私有数据。候选沙箱通过不等于生产验收。

> 最后更新：2026-12-26（Asia/Shanghai；代码基准 `1b108351339ef4b52a1b93522eb598a95d9d11cc`；Issue #141全框架续接；#121最终HEAD `c92254597bcfa5419ca1d5ec0a670071baffd647` 244 tests / OK；#124 `d7ae724ee51f38a61f85840ed261d64ddf3b2732` 258 tests / OK；#130 `f1d5e802dd1af277dab488466c21fed0c4285b9c` 246 tests / OK；#137 `6b927e69d541e1ff1655aab798c284079d848209` 268 tests / OK；#125 270 tests / OK；#139 248 tests / OK）｜版本：v2.1.2及后续架构补强
---

## 接手前最高优先级提醒（跨仓库架构）

- `xiaoyi-astock` 是小艺选股业务主仓；**公开仓库不等于全系统公共控制仓**。控制/workflow仓、业务源码仓、实际Runner、状态/结果位置必须按具体任务分别核实。
- 私仓额度约束是阶段性的：额度受限时按已核实的公共执行路径安排；额度恢复后重新评估，不得写成永久禁令。
- 不为跨仓库架构调整改动小艺现有正常 workflow、cron、Runner、`runtime-data`、单元独立机制、业务策略或私有数据边界。
- AI 接手必读：`docs/cross-repository-architecture.md`；详细运行关系见 `docs/deployment.md`。本次仅更新文档提醒，不代表生产运行配置已改变。

## 一、总体状态

- **仓库**：公共仓库 `xiaoyi-astock`（私有运行额度受限，改用公共仓库协作中转）
- **重建依据**：《A股选股＋做T联合系统｜纯业务构思大蓝图》（见 `docs/blueprint.md`）
- **架构阶段**：✅ v2 公共基座 + 共享信息数据池契约建成，示范单元跑通
- **单元进度**：U01–U27为正式单元；U28为独立研究观察单元（不计入正式27单元生产调度）——今日（12-23）schedule 全天大面积丢失，全部计划组由 11:16 watchdog 补跑一次覆盖（Run 51236032767）；午后盘中组缺失已由手动 dispatch watchdog 补跑（Run 51265375568）；watchdog 已加密为每小时三次（E-54），下交易日验证恢复情况。
- **当前系统结论（示例输出）**：市场阶段=震荡，情绪周期=高潮，涨停154家（详见池中 outputs/u05_ecosystem）

## 二、里程碑

| 里程碑 | 状态 | 完成时间 | 说明 |
|---|---|---|---|
| M1 公共基座 core/（时钟/HTTP/数据源/特征/私有库/单元基座） | ✅ 完成 | 2026-12-21 | 含状态机、单实例锁、测试隔离、自检落库 |
| M2 共享信息数据池契约（facts + outputs） | ✅ 完成 | 2026-12-21 | 公共事实可回放；单元间唯一合法信息通道 |
| M3 供给单元 U14（公共行情采集） | ✅ 完成 | 2026-12-21 | 全市场去重对账、指数、板块，写 facts |
| M4 示范策略单元 U05（市场生态） | ✅ 完成 | 2026-12-21 | 只读 facts，独立结论，发布池 |
| M5 选股策略单元 U01–U04、U06、U07 | ✅ 完成 | 2026-12-21 | 六个策略全部只读共享池 facts，独立评分并发布到池；分数不够→pending 箱（不再污染 failed） |
| M6 做T双路径 U08 / U09 | ✅ 完成 | 2026-12-21 | U08 持仓私有不入池（无持仓时 skipped 并提示）；U09 订阅池中选股公开候选（subscribe_units 参数化） |
| M7 情报单元 U10–U13 | ✅ 完成 | 2026-12-21 | U10 公告抓取（对象=池中候选优先）；U11 板块题材热度；U12 风险档案（只提示）；U13 资金代理口径（局限已标注） |
| M8 时段观察单元 U15–U22 | ✅ 完成 | 2026-12-21 | 各时段独立（见 21:50 验证记录） |
| M9 复盘/学习/通知 U23–U27 | ✅ 完成 | 2026-12-21 | 复盘只读共享池 outputs，不直连私有库（见 22:05 验证记录） |
| M10 部署调度层（外部闹钟+状态中转） | ✅ 完成 | 2026-12-21 | GitHub Actions 按时段分组触发；runtime-data 分支中转状态；U08 永不上公共 Runner；见 docs/deployment.md |

## 三、实现单元状态与逻辑责任域映射表（数量以 `registry.py:UNITS` 为准）

> 本表是唯一主映射与进度表；单元数量由 `registry.py:UNITS` 唯一派生，CI manifest动态输出当前数量和编号。新增、改名或退役单元时同步维护本表行及对应蓝图。六个责任域仅用于理解职责，不代表物理合并运行器；各单元入口、状态库、评分/推荐逻辑和调度保持独立，U08继续私有隔离。

| 编号 | 逻辑责任域 | unit_id | 名称 | 状态 | 备注 |
|---|---|---|---|---|---|
| U01 | 策略与机会发现 | u01_leader | 龙头选股策略 | ✅ v2完成；缺证据回退已合入 | PR #173合入U01/U02/U04 pending fallback（524 tests / OK）；同日板块/成员/K线证据缺失时只保留pending/unverified，不评分、不晋升、不发布为已验证推荐 |
| U02 | 策略与机会发现 | u02_second_leader | 补涨龙/替补龙策略 | ✅ v2完成；缺证据回退已合入 | PR #173；仅保留本单元可验证的pending/unverified，不继承其他单元评分或推荐 |
| U03 | 策略与机会发现 | u03_old_leader | 老龙头复活策略 | ✅ v2完成 | 保留独立历史识别、评分与观察结论 |
| U04 | 策略与机会发现 | u04_ambush | 潜伏机会策略 | ✅ v2完成；缺证据回退已合入 | PR #173；缺证据只降级本单元观察状态，不晋升为候选/推荐 |
| U05 | 策略与机会发现 | u05_ecosystem | 市场生态策略 | ✅ v2完成 | 只读公共事实/公开输出，保留本单元独立判断 |
| U06 | 策略与机会发现 | u06_demon_radar | 妖股情报雷达 | ✅ v2完成 | 叙事/传播/资金承接历史研究仍需完整逐日盲测；代理回放不等于历史真实系统输出 |
| U07 | 策略与机会发现 | u07_omission_scan | 遗漏对照体/曲线美扫描 | ✅ v2完成 | 保留独立遗漏对照与扫描判断 |
| U08 | 策略与机会发现 | u08_position_t | Position-T 持仓做T | ✅ v2完成；输入校验补强已合入 | PR #183；损坏持仓输入fail-closed，559 tests / OK；持仓、SQLite及回执继续私有，不进入公共池/公共Runner |
| U09 | 策略与机会发现 | u09_candidate_t | Candidate-T 非持仓做T | ✅ v2完成 | 候选来源为各单元公开输出；不读取U08私有持仓 |
| U10 | 公司/产业情报与风险证据 | u10_announcement | 公告/公司事件/政策情报 | ✅ v2完成 | 复用公告与事件索引；公开事实供各单元独立判断 |
| U11 | 公司/产业情报与风险证据 | u11_theme_sentiment | 题材/产业链/社会舆情 | ✅ v2完成 | 板块热度可用；社媒/传播链来源仍待补齐，传闻与事实分层 |
| U12 | 公司/产业情报与风险证据 | u12_risk_profile | 公司历史与风险档案 | ✅ v2完成 | 提供公司背景/风险事实，不覆盖其他单元评分或推荐 |
| U13 | 市场与资金事实 | u13_fund_flow | 资金行为与市场资金数据 | ✅ 适配器已进入main；数据资格受限 | Eastmoney/THS供应商口径不等价；source_available_at UNKNOWN、PIT=false；不与个股资金流相加，不进入生产评分，不等同真实主力账户资金 |
| U14 | 市场与资金事实 | u14_market_feed | 公共行情采集与快照 | ✅ 基础行情已运行；扩展适配器隔离 | 市场广度/分钟历史适配器default-off、pit_eligible=false；分钟源时间/单位仍UNKNOWN；未实现五档盘口解析或自动绑定评分Top10 |
| U15 | 交易时段观察流程 | u15_global_review | 盘前外部市场回顾 | ✅ 基础能力已合入 | 官方RSS/Atom精选来源已接入；不代表全球全量覆盖，发布时间缺失/未来/非法条目隔离 |
| U16 | 交易时段观察流程 | u16_prewarm | 交易日预热 | ✅ v2完成 | 保留盘前独立运行与输出 |
| U17 | 交易时段观察流程 | u17_auction | 集合竞价观察 | ✅ v2完成 | 按自身竞价窗口判断；非窗口按设计skipped |
| U18 | 交易时段观察流程 | u18_intraday_scan | 盘中动态扫描 | ✅ v2完成 | 盘中行情缺字段修复已进入main；仍按自身时段和数据质量运行 |
| U19 | 交易时段观察流程 | u19_double_check | 二次扫描与复核 | ✅ v2完成 | 只追加独立复核意见，不删除或覆盖原候选 |
| U20 | 交易时段观察流程 | u20_afternoon_watch | 午后动态观察 | ✅ v2完成 | 独立午后观察阶段 |
| U21 | 交易时段观察流程 | u21_tail_watch | 尾盘观察 | ✅ v2完成 | 独立尾盘观察阶段 |
| U22 | 交易时段观察流程 | u22_close_archive | 收盘归档与当日复盘 | ✅ v2完成 | 归档事实和当日公开输出索引 |
| U23 | 复盘与自我学习 | u23_daily_review | 每日策略复盘 | ✅ PR #158已合并 | 已接入U26案例生命周期/成熟度消费者；不读取U08、不覆盖策略结论 |
| U24 | 复盘与自我学习 | u24_weekly_review | 每周策略效果评估 | ✅ PR #158已合并 | 按既有案例与公共行情事实评估；历史重建/非PIT证据继续显式标记 |
| U25 | 复盘与自我学习 | u25_monthly_review | 每月复盘与升级研究 | ✅ PR #158已合并 | 汇总月度规则版本与成熟案例；样本不足只观察，不自动调权 |
| U26 | 复盘与自我学习 | u26_learning | 自我学习与案例知识 | ✅ v2基座完成；U29已纳入研究来源；多AI候选待安全边界补齐 | U26沿用现有历史输出入口收集U29 watch/pending；评估窗口已扩展为3/5/10/20/60/120/240交易日（单一源 core/horizons.py；MATURITY_HORIZON=60 保持 matured 口径，120/240 不足交易日保持 pending）；PR #39/#57的多AI比较能力尚未移植，公开runtime-data中的自由文本/DLP/身份认证未满足安全条件；正式cases.jsonl跨workflow生产恢复仍待验 |
| U27 | 展示与交付 | u27_display | 推荐展示与用户通知 | ✅ 2026-12-28 已开启：vars 双开关 + 6 项 secrets 已配齐，端到端验证 accepted（QQ 邮箱） | 2026-12-28：vars `U27_NOTIFICATIONS_ENABLED=true`、`U27_NOTIFICATIONS_APPROVED=true`，6 项 secrets（SMTPHOST/SMTPPORT/SMTPUSER/SMTPPASS/MAILTO/PUSHPLUSTOKEN）已配置；Run `52213343253` processed=1/accepted=1；outbox 回执 `final_status=accepted`、attempt channel=`qq_email`。渠道顺序 QQ SMTP→PushPlus→WeChat Official，首个 accepted 即停止（是否改 PushPlus 优先待 Owner 决定）。E-164 已修复（unit step 补传 vars）。`tests/test_u27_notification_pipeline.py` 使用 mock provider |
| U28 | 策略与机会发现 | u28_pre_layout | 低位反复异动与资金预布局观察 | 🧪 独立研究观察（自动入口已启用；U29只读上下文已合入） | PR #37已合并；U29→U28只读风险旁注由PR #192合入（568 tests / OK）；跨单元正常运行输出消费追溯由PR #201候选增加（584 tests / OK，未合并）；只附来源/日期/新鲜度/原因，不改变U28分数、watch/candidate/recommend晋级或扫描范围；daily U29 10:15→prelayout U28 10:25已有同日顺序、未新增cron；生产自然运行与跨workflow SQLite回读仍待验收 |
| U29 | 公司/产业情报与风险证据 | u29_early_risk | 上市公司异常经营与重大风险早期观察 | ✅ 首期PR #187、接入PR #192、生命周期schema PR #196、案例PR #193、事件底稿PR #198、研究数据Schema PR #203、8案官方时间线PR #204、聆达来源日期PR #207均已合入；PR #228已合入main `9ad73af` | 复用U10/U12/U13公开摘要与U14 market_all；U29→U26沿用既有案例账本；U29→U28只读上下文已接入；当前main研究池8家公司/19事件；新增豆神教育2024完整摘帽后于2026-05-06重新实施其他风险警示事件，风险范围仅为other；8案2026前三季度未经审计营收、归母、扣非、经营现金流同截面横向跟踪，区分债务重组等非经常性收益；system_discovered_at/system_consumed_at/collected_at仍UNKNOWN；生命周期工具仍为纯Schema校验，运行时未调用、未消费研究事件JSON；法院/交易所完整原始审核链、整改履约、摘帽后3/5/10/20/60/120/240交易日行情资金跟踪、research-only消费入口及生产自然回执仍待验证；状态`research_only_not_pit_complete` |

## 四、v2 相比 v1（repo/astock）的关键修复

见 `ERRORS.md` E-01～E-15：状态机、raw 只记一次、旁挂箱、唯一键含 strategy_id、
共享池契约替代直连私有库、测试隔离、自检落库、coverage 必填、参数锁死修复、单实例锁、
全市场去重对账、时钟统一上海时区等。

## 五、验证记录

- 2026-12-21 22:20：E-16 修复——发现并修复"raw 二次写入"缺陷（record_finding 增加只记一次保护；清洗 445 条脏事件并修复 supersedes 链）；修复后全系统重跑 24 success + 3 合理 skipped（u17 非竞价窗口 / u08 无持仓 / u26 无新案例），自检 27/27 通过。缺陷与防错规则已登记 ERRORS.md E-16。
- 2026-12-21 22:05：M9 完成，27/27 全部建成。U23 统计 6 策略当日产出+风险重叠（u01 与 U12 高风险标记重叠已告警）；U24 首次效果评估 19 条（u01_leader 均收益居首，样本极小已标注）；U25 月度框架就绪（accumulating=true）；U26 沉淀 12 个推荐案例（success/fail/pending 分级）；U27 生成首份当日简报 reports/daily_brief_2026-12-21.md。全系统 27 单元终跑通过、自检 27/27。
- 2026-12-21 21:50：M8 完成。U15 外盘快照（道指+1.23%/纳指+1.92%/标普+1.46%/恒指+0.95%，情绪偏暖）；U16 预热清单 51 只（候选+关键价位+公告要点）；U17 竞价单元在非竞价时段正确 skipped（严格窗口设计）；U18/U20/U21 盘中/午后/尾盘三单元全部以复盘模式跑通当日数据（replay=true 标注）；U19 复核 19 条（确认/存疑分级，不改写原结论）；U22 归档当日 facts 3 类 + 22 份单元输出索引。全 22 单元自检通过。
- 2026-12-21 21:35：M6/M7 完成。U09 订阅 6 个选股单元公开候选 51 只、评估 10 只入箱；U10 对池中候选抓公告 12 只 96 条；U11 覆盖 221 个板块题材热度；U12 全市场扫描 5582 只标记风险 60 条；U13 资金代理口径（10 只分时均价偏离核验）全部发布到池；U08 无持仓正确 skipped（私有数据不入池）。全 14 单元自检通过。
- 2026-12-21 21:20：选股组 U01/U02/U03/U04/U06/U07 全部完成并实跑（written 24/16/42/16/40/17，kline 覆盖率 0.98–1.0，结论全部发布到池）；U07 已实现"遗漏判定"（对照池中其他单元公开候选）；未达门槛样本进 pending 箱不污染 failed；全单元自检通过、raw 零重复。
- 2026-12-21：u14 全市场采集 5582 只（去重后与官方总数对账 gap=0），facts+池发布成功；u05 只读 facts 产出生态结论并发布；二次运行状态机 `watch: first_entry → stay`；`--test` 模式写入独立测试库/测试池，未污染生产库；自检全部通过。

---

## 六、小艺修复记录（2026-12-22 上午，北京时间）

> 独立接手诊断三大问题（定时不启动 / 盘中单元进不去 / 行情不完整），根因、证据与修复详情见
> `docs/self_learning/2026-12-22-fix-schedule-intraday-marketfeed.md`（自我学习箱）。

- **E-22 修复**：u18 盘中真实模式 KeyError('change_pct')（sina_quotes 无该字段，夜间 replay 掩盖）。本地修复前后对照：10:19 failed → 10:25 success（replay=false 真实盘中，alerts=5）。
- **E-23 修复**：u14 改按 symbol 稳定排序分页。前后对照：5203 只/gap=379/partial → 5582 只/gap=0/dup=0/success。双环境（本地 + GitHub Runner 50952729370）复现同一根因。
- **E-24 落地**：新增 watchdog 兑底（每小时 cron 7 * * * 1-5 + ci/run_group.py catchup_plan + snapshot 中转当日回执）；顺带抽取 run_units 外围异常隔离（同 gpt 分支 E-19 方向）。GitHub Runner 真实验证与 schedule 恢复观察待后续交易日确认。
- **行情源事实修正**：新浪/腾讯八项探针双环境 8/8 通过；Runner 上 u01/u02/u06/u09/u11/u13/u19/u20 均 success、kline 覆盖 0.98–1.0。“不能获取行情”的真实表现是 u14 盘中漂移漏股（E-23）+ u18 崩溃（E-22），非数据源不可达。

### 修复后继续推进（同日上午）

- **S-03 交易日历落地**：core/calendar.py——交易所官方 2026 休市日历 + 周末规则 + 未登记年份动态探测降级；ci/run_group 接入真实交易日判定；6 项单测通过（今天/周末/7 个节假日/7 个节后首日）。
- **S-06 复盘回放落地**：cli.py replay <run_id>——只读生产库还原当时结论、证据快照、引用 facts（超出保留窗口标注 unavailable）；本地端到端验证：u18 run 8 events + market_all 快照（gap=0）完整还原。
- **S-01 行情源冗余落地**：core/sources.tencent_quotes 批量快照备用源（涨跌幅一致性校验通过）；u14 增加 sina 排行不可达→按最近全市场名单用腾讯快照重建的降级链（模拟故障验证 5582/5582 只全量重建，quality 正确标注）。
- **E-25 治理**：main 两个泄漏测试文件（import 未合并分支模块）移除，unittest 恢复全绿。

## 七、GPT 独立核验补充（2026-12-22 00:00，北京时间）

> 本节为对 GitHub 代码、Actions 运行记录、runtime-data 状态快照及当日简报的交叉核验；保留上文小艺原始建设记录，不覆盖历史结论。

### 已核实的实际进展

- **27 个单元代码均已存在**：units/ 下可见 U01–U27 对应实现文件；注册表与执行入口已纳入仓库。
- **生产运行状态确有持久化**：runtime-data 分支包含 26 个非私有单元的 state.sqlite、共享池 outputs 事件流及 2026-12-21 行情/板块 facts；U08 持仓做T未上传，符合“私有持仓不进入公共 Runner/仓库”的设计。
- **实际产出可回读**：reports/daily_brief_2026-12-21.md 已生成，含主线龙头、补涨替补、老龙头、妖股雷达、公告、复核、每日复盘等单元输出；共享池对应 outputs/events.jsonl 存在。
- **部署工作流已存在且启用**：.github/workflows/scheduled-run.yml 已配置交易日 cron 与手动触发；工作流状态为 active。
- **手动运行有成功证据**：当前可见的两次 Actions 运行均为 workflow_dispatch，状态 success；最近一次运行的 restore、分组运行、runtime-data 回传、简报提交、回执上传步骤均成功。简报时间为北京时间 23:34–23:37。

### 需要修正的状态口径（避免把配置当成实跑）

- **总体定时自动触发已有历史证据**：main既有schedule事件Run 51088419018、51088593849成功触发；Run 51123534306虽为schedule事件，但其单元组skipped，不能算单元运行成功。**U28专属10:25 cron是在PR #33合入后才进入main**，以上旧run均早于U28 cron，因此U28自身仍待首个10:25 schedule回执。
- **主分支版本**：main 当前为 v2.1.2。PR #1（dev/registry-align-and-feed-order）仍 open、未合并；其描述包含注册表/执行顺序/测试隔离与交易日历修复（v2.1.3），并报告 14 项单测通过、全量测试 25 success + 2 skipped、自检 27/27。以上属于 PR 分支报告，不应记为 main 已上线。
- **数据源边界仍存在**：主力资金净流入、龙虎榜、社媒舆情尚无可用公开源；U13/U11/U06 相关字段需继续明确代理口径或缺失，不能按真实主力资金/全量舆情能力宣传。
- **时间口径提醒**：本次观察到的运行产出集中于 2026-12-21；它证明该日的运行与持久化，不代表之后每个交易日已自动持续运行。

### 当前核验结论

**代码建设：27/27 已有实现；运行产出：有真实运行和持久化证据；手动 Actions 链路：已验证成功；自动定时：配置已启用但尚无 schedule 事件证据；PR #1 的 v2.1.3：未合并、未进入 main。**

下一次交易日应优先核对 Actions 是否出现 event=schedule 的成功运行，并检查对应分组回执与 runtime-data 时间戳，再把自动运行状态升级为“已验证”。


---

## 八、2026-12-22 10:42（北京时间）最新Runner核验与现状同步

> 核验基准：main HEAD `60b889b8c135cd9031353c291f36fd7ca5fa1f2b`；Runner run `50955919479` / job `157306492473`。本节只记录可回读证据，不把规划写成已完成。

### 8.1 本轮实际运行结果

- 触发类型：`workflow_dispatch`，watchdog分组；本次Job success。
- 本轮执行17个单元，日志中17个单元均为success；这不是27个单元同轮全量运行证明。
- U14：5582只，unique_symbols=5582，market_count_reported=5582，gap=0。
- U18：真实盘中模式 `phase=intraday`、`replay=false`；扫描12只，quote_fail=0、minute_fail=0、alerts=10，success。
- snapshot save成功：102个文件、5.4MB，写入runtime-data提交 `5f9ff087`；CI回执artifact上传成功。
- E-26（snapshot.py直接运行导入路径）修复后的Runner保存闭环已通过；此前首次Runner失败不再是当前状态。

### 8.2 新发现：同轮事实截面不一致

- watchdog顺序中U05先于U14。
- U05回执消费到 `symbols=5130`；随后U14才产出 `symbols=5582`、`unique_symbols=5582`、`gap=0`。
- 说明单元各自success并不代表消费同一事实版本。此项列为蓝图P0：增加fact版本/时间/来源质量与consumed_fact_ids追踪；后续通过可观测事实版本和单元局部降级解决，不增加中央调度或全局阻塞门禁。

### 8.3 自动调度状态必须如实区分

- 最近读取的96条Actions运行：workflow_dispatch 5、pull_request 78、push 13、schedule 0。
- 因此watchdog手动dispatch已验证；schedule自动触发仍未验证。E-24继续观察，待出现真实event=schedule运行并核对分组回执、状态回传与远端读回。
- 不能用workflow active、cron配置存在或手动dispatch成功替代自动调度证据。

### 8.4 27个单元的建设状态与业务能力边界

- 代码/注册层：U01–U27均已有实现；本轮只执行17个单元，U08真实持仓数据仍按私有数据边界不上公共Runner。
- U13当前资金观察以成交活跃度/分时均价偏离等代理指标为主，尚不能等同主力真实净流入、龙虎榜和席位变化的完整证据体系。
- U06/U11已有行情与板块热度雷达，但动态社媒、热梗、传播链与传闻核验仍需补源。
- U08/U09已有分钟数据做T观察基础；标准5分钟K线聚合、结构识别与历史证据链仍需专项核实/建设。
- U10公告实际披露时间解析、U12公司历史事件档案仍需深化；U26需补漏选、误报、失败归因、市场环境分层和策略版本效果评估。
- 以上是能力边界/待深化项，不代表相关单元不存在或当前全部不可用。

### 8.5 大蓝图新增与后续优先级

已在 `docs/blueprint.md` 新增第十六章，补充事实版本追踪、生产者/消费者时间关系、5分钟做T、资金证据分层、社会热点情报、公告与公司历史、U26学习深化、schedule验收口径和分阶段路线图。

| 优先级 | 后续工作 | 状态 |
|---|---|---|
| P0 | 共享事实版本/时间/来源质量/单元消费引用 | 新增规划，未实现 |
| P0 | schedule真实触发与远端回执闭环 | watchdog手动链路已验证；schedule待观察 |
| P1 | 标准5分钟K线与做T结构 | 待专项建设 |
| P1 | 资金证据分层及龙虎榜等可用源 | 待扩展 |
| P2 | 社会热点/舆情/热梗与传闻核验 | 待扩展 |
| P2 | 公告实际披露时间与公司历史档案 | 待扩展 |
| P2 | U26漏选/误报/环境分类/版本效果学习 | 待深化 |

### 8.6 避雷避坑规则补充

1. 盘后replay通过不能代替真实盘中运行；回执必须明确 `replay`。
2. 动态排序分页必须使用稳定键并做全市场对账；去重不等于无漏采。
3. watchdog必须有跨运行持久化回执；同时区分dispatch与schedule。
4. 每个单元必须记录所消费事实的版本与时间，避免同轮新旧数据混用。
5. 数据源降级必须记录备用名单基准日和质量局限。
6. Job success必须逐单元拆解；snapshot/restore/upload/远端回读也要纳入验收。
7. 任何未完成蓝图能力都标记为规划/待建设，不因代码文件存在就写成业务能力完整。

**当前总状态**：原有U01–U27单元实现文件存在；新增U28研究原型已注册并通过合成数据单测，但尚未纳入生产定时分组、尚未完成真实历史回放；本轮watchdog 17/17成功；U14全市场5582/5582对账通过；U18真实盘中模式成功；snapshot 102文件回传成功；schedule自动触发仍待真实事件验证；其他P0/P1/P2能力按规划状态管理。


---

## 九、2026-12-23 U28低位反复异动与资金预布局观察原型

- **新增独立单元**：units/u28_pre_layout.py，注册为u28_pre_layout；不改动U03/U04/U06/U07既有策略代码和评分。
- **观察逻辑**：500根日K（约两年）滚动位置、近60日多轮量价异动、异动间隔、量能相对自身20日均量、异动后回撤承接、最近异动时间。
- **数据边界**：输入为market_all与新浪日K；默认最多扫描80只并按当日成交额降序抽样，coverage明确报告抽样范围；可能漏掉成交额较低的最早期信号。日K默认请求500根，若源返回不足则显式暴露。
- **独立性**：有自己的UnitBase状态、测试/生产隔离、回执、自检和共享池摘要；不读取其他单元私有库。暂不加入ci/run_group.py生产定时分组，避免未经验证改变既有运行链。
- **评分边界**：研究排序分不进入现有选股评分，不输出买入信号；只能称“疑似资金关注增强/预布局观察”，不能称已确认主力吸筹。
- **测试**：新增tests/test_pre_layout_signal.py，覆盖多轮异动、单次异动不足、历史截断和数据不足。500日（约两年）窗口修订后的全仓GitHub Actions运行 `51139036470` / Job `157929494876` 成功，11项测试全部通过（U28 5项 + 交易日历既有测试6项）；初版测试语法错误已登记并修复于 ERRORS.md E-27。
- **学习文档**：docs/self_learning/2026-12-23-pre-layout-radar.md，记录规则、验证计划及至少20个成功+20个失败样本要求。
- **未完成**：尚未做常山北明2024/2026、大众交通和失败案例的真实历史逐日回放；尚未证明提前识别能力；未加入定时调度。


---

## 十、2026-12-23 常山北明000158一年期point-in-time回放

- **运行证据**：最终复跑 GitHub Actions run `51140798946` / Job `157935676539` 成功；报告artifact `changshan-000158-point-in-time-replay`（artifact ID `17580813941`）。
- **数据覆盖**：新浪日K 1,023根，2022-09-30至2026-12-22；评估期2025-12-23至2026-12-22；每个交易日仅使用截至当日的500根日K。
- **结果**：首次watch 2026-01-12（44.9分，后续60日-21.43%，误报/过早预警）；首次candidate 2026-09-01（61.5分，早于11-18下一次+10%异动约50个交易日，但60日最大不利波动-26.08%）；2026-11-18再次candidate（65分），早于11-26连续强势阶段约6个交易日。
- **统计**：评估期61个信号日，分布在5段；连续信号日不可当作独立样本。
- **边界**：这是U28单股定点回放，不是完整全市场扫描；runtime-data仅有12-21/22两日market_all事实，没有历史全市场每日快照，故无法复原历史Top80抽样及U03/U04/U06/U07完整排名。K线由当前历史接口下载，仍可能有供应商修订/复权口径影响。
- **下一步**：至少20成功+20失败案例，补齐历史全市场数据后再回放其他单元；不因单票调整阈值，不接生产调度。


---

## 十一、2026-12-23 多单元协同预布局历史回放审计

- **用户新增协同维度**：公司背景/资产/主营与股权关系、附加概念/所属板块、做T系统3/5/10/20日资金流出比例与资金态度、价格位置、历史筹码集中度、官方公告/政策、公开网络消息/传闻；所有单元必须在同一as-of截面独立提供证据。
- **已执行审计**：回读main、U28研究分支、runtime-data递归树、U01/U03/U04/U07/U09/U10/U11/U12/U13/U22/U26输出事件及关键代码。
- **硬缺口**：runtime-data仅有2026-12-21/22的market_all和boards facts；U13仅当日Top25成交额+前10分时VWAP代理，无3/5/10/20日资金序列；U10公告列表时间戳当前使用采集日；U11社媒/传闻未接入；U12缺历史资产/公司关系点时档案；历史筹码分布facts不存在；facts/pool与UnitBase尚无完整历史as-of消费接口。
- **公开点时样例**：已在审计文档记录大众交通2024-07-17/29/30资金结构变化、拓维信息2024-08-07/21/23资金/龙虎榜节点、四川长虹2024-08-19/23封单/龙虎榜节点、常山北明2026-09资金流向节点；均明确供应商估算口径和时间边界。
- **状态**：仓库/代码/运行归档审计完成；少量公开证据抽查完成；四股完整多单元point-in-time回放未执行。原因是缺历史全市场facts、历史资金序列、筹码数据、消息首次可得时间和ReplayContext；不能用当前数据补成历史。
- **下一步P0**：建设只读ReplayContext（as_of、fact_id、output_id、来源首次可得时间、单元消费receipt）；U13补3/5/10/20日可追溯资金序列；补公告/新闻/政策首次可得时间；历史筹码无源时标UNKNOWN；再让U01/U03/U04/U07/U09/U10/U11/U12/U13/U22/U26按日独立并行运行。
- 研究报告：`docs/self_learning/2026-12-23-multiunit-point-in-time-replay-audit.md`。本轮没有修改生产策略、生产调度或main。


---

## 十二、2026-12-23 单元专属历史证据回查与ReplayContext第一阶段

- **新增只读回放底座**：`core/replay.py`，支持单元ID绑定、精确as_of、事实/公开输出时点过滤、消费引用回执、来源fixture白名单。
- **防未来数据**：历史模式拦截实时HTTP回源；仅接受带 `source_available_at` 和 `collected_at` 的精确来源fixture；默认要求事实在as_of前已被系统归档，公开发布时间和系统采集时间分开校验。
- **执行隔离**：`UnitBase.run(replay_context=...)` 仅允许 `mode="test"` 且ReplayContext.unit_id与被运行单元一致；各单元仍各自写入自己的test sqlite，不写生产库。
- **单元专属证据包**：新增U10公告、U11题材、U12公司档案、U13资金四份来源索引；`scripts/stage_unit_replay_evidence.py` 将各包分别写入 `data/units/<unit_id>/replay/evidence.json`，不写shared_pool。
- **四股初步回查**：大众交通600611、拓维信息002261、四川长虹600839、常山北明000158；当前证据为点状公开资料，资金仍不足3/5/10/20日完整序列，筹码历史分布缺档。
- **重要时点纠偏**：常山北明2026-09-16互动记录在2026-09-17 18:27公开，必须从9月16日截面排除；四川长虹2024年年报2025-04-26公开，不得回填2024-08，使用2023年年报2024-04-26版本。
- **未完成**：U01/U02/U03/U04/U06/U07/U09的全市场历史输入和当时输出链仍缺；U22缺历史日归档；U26缺完整发现—观察—候选—推荐—淘汰历史链。四股完整多单元逐日盲测未执行。
- **CI**：Actions run `51148153411` / Job `157961210142` 成功，19/19通过；后续run `51148878435` / Job `157963760746` 成功，20/20通过；扩展run `51149022421` / Job `157964278561` 再次成功，20/20通过。同步冒烟覆盖U06妖股雷达、U10公告、U11题材、U12公司档案、U13资金、U22收盘归档六个真实单元，统一as_of=`2024-08-23T15:05:00+08:00`，各自私有test库保存结论与消费回执，回放不向shared_pool发布；U10缺原始披露时间标missing，U22使用as_of而非系统当前日期。E-32、E-33已按日志修复并回读验证。


### 十二-A. 2026-12-23 全单元消费者未来数据拒绝测试

- 新增测试：`test_all_consumer_units_reject_future_facts_outputs_and_sources`。
- 对注册表中26个历史回放消费者单元逐个以同一 `as_of=2024-08-23T15:05:00+08:00` 运行；注入2024-08-24的未来facts、未来outputs，且不提供实时源fixture。
- 验收：26/26均未消费任何未来fact/output；历史HTTP请求无fixture时被阻断；未向shared_pool发布；每个单元保留自己的test数据库和ReplayContext回执。
- 明确排除：U08 Position-T（私有持仓输入不得在公共Runner合成）和U14 MarketFeed（实时事实生产者，不是历史回放消费者；历史回放应读取已归档facts）。
- Actions run `51149544696` / Job `157966150066` SUCCESS；全套21/21通过。
- 该测试是全注册表消费者的“未来数据拒绝/隔离”验证，不代表26个单元已用真实四股历史数据成功重建当时判断。


### 十二-B. 历史证据包时间审计与U13纠错

- 反向审计发现U13大众交通case（as_of=2024-07-17）误放入2024-07-29资金记录，属于明确未来数据泄漏；已移至as_of=2024-07-30的独立case，不再污染7月17日截面。
- 新增大众交通2024-07-19、07-25资金/龙虎榜公开点观察；证券时报页面显示07-19 17:21、07-25 17:42发布时间，记录了换手、成交额、营业部龙虎榜净额及供应商主力资金估算，严格区分两种口径。
- U10/U11/U12/U13四个私有证据包补齐 `collected_at=2026-12-23`；这些资料可用于“当时市场公开信息”的重建，但由于系统在2024年没有采集回执，不能声称小艺当时已消费。
- 新增 `scripts/validate_replay_evidence.py` 与 `tests/test_replay_evidence_temporal_integrity.py`：检查source_available_at、collected_at及case as_of顺序；明确排除的后续披露保留为排除证据。
- CI已加入证据包变更与校验器变更触发路径；Actions push run `51151659648` / Job `157973500478` SUCCESS，22/22；PR run `51151680067` / Job `157973576966` SUCCESS，日志确认22/22。


### 十二-C. U13资金窗口研究计算器与数据源能力审计

- 新增U13专属研究 helper：`units/u13_fund_flow_windows.py`，不改现有U13生产排序、参数或调度。
- 按完整交易日记录计算3/5/10/20日净额、净额/成交额加权比例、正负天数与方向；缺任意交易日返回insufficient_data，不用0填补。
- 双模式：`system_collected_by_asof`要求source_available_at与collected_at都不晚于as_of；`public_history_reconstruction`仅用于事后公开历史信息重建，不能证明系统当时已消费。
- 数据源审计：AKShare东方财富个股资金流单次近100交易日；同花顺iFinD get_money_flow_step支持1d/30m/5m历史区间但需授权；Fuyao资金流接口当前文档注明仅限同花顺AI客户端，未开放端外调用；上交所Level-2历史产品是逐笔/委托行情，不等于“主力资金”分类。
- 数据源能力与字段契约记录在`docs/self_learning/2026-12-23-u13-fund-flow-data-source-review.md`。
- Actions run `51152345221` / Job `157975894885` SUCCESS，29/29通过；后续强化时间精度与fixture后，run `51153045852` / Job `157978317274` SUCCESS，31/31通过。新增日期级source timestamp按当日收盘后处理、collection不得早于publication的校验。
- 尚未取得四票目标期完整逐日资金源数据或确认iFinD授权；3/5/10/20真实历史序列仍未构建。


### 十二-D. U10/U12公司公告与历史资产关系补充

- U12大众交通：补入2023年年报披露的交通汽服、金融投资、房产酒店、大数据四产业，以及大众汽车租赁、客运/出租、小贷、酒店、上海数讯等控股参股主体；上海数讯的数据中心/数据专线等业务作为独立公司资产与业务关系证据。
- U12四川长虹：补入2023年年报已公开的长虹美菱、长虹华意、长虹佳华等主要控股参股公司与业务分部，并登记2023年集团收入、归母净利润和经营现金流；没有使用2024年年报后见数据。
- U10/U12常山北明：补入2024-04-29资产置换预案，拟置出常山恒新纺织，拟置入能源投资、交投新能源、城控数科、智慧产业股权；2024-08-23截面只标记“筹划中、待审批、结果不确定”，不误写为交易完成。2024年11月完成交割属于未来信息。
- 以上证据均补source_available_at与collected_at；当前采集时间为2026-12-23，仅能用于公开历史信息重建，不能证明系统2024年已采集。
- 证据包时间校验与全套CI已通过：Actions run `51153518037` / Job `157979981074` SUCCESS，31/31。


## 八、2026-12-23 U11/U14历史回放证据审计补充

- U11：已回读实现并补充历史题材证据边界。当前概念成分名单不能回填历史；公司年报合作关系与市场概念成员资格分开记录；社媒/传闻原始发布时间和核验链缺失则UNKNOWN。
- U14：已核实上交所官方历史行情产品包含Level-1快照、日K/分钟K及Level-2逐笔数据；深交所官网存在历史行情入口。尚未取得授权数据文件、复权因子版本及沪深全市场每日快照，不能宣称全市场历史回放完成。
- 证据包：`units/replay_evidence/u11_theme_sentiment.json`、`units/replay_evidence/u14_market_feed.json`；审计报告：`docs/self_learning/2026-12-23-u11-u14-historical-data-source-audit.md`。
- 状态：研究证据补齐/数据源能力核验完成；四股完整多单元as-of回放仍未执行；生产策略、参数、调度和main均未改动。


## 2026-12-23：U11 / U14 历史证据补充

- U11：新增大众交通2024-07-16、拓维信息2024-08-15、四川长虹2024-08-19的点时主题线索；常山北明2024-08-23只保留已公开的资产置换预案线索。二手市场题材、公司互动、官方公告分级；盘中/盘后截断；历史板块成分和社媒首发仍UNKNOWN。
- U14：扩充历史行情来源能力与复权风险说明；东方财富/新浪/腾讯历史日线接口可作为候选源，上交所历史数据需申请且覆盖有限。未下载固定哈希原始行情文件，未恢复全市场每日快照。
- 证据均为2026-12-23事后回收，不证明系统当时已采集。完整多单元全市场盲测仍未执行。
- 详细审计：`docs/self_learning/2026-12-23-u11-u14-evidence-gap-review.md`。


- **E-38已修复并验证**：首次CI Run 51155170847 / Job 157985719388因测试仍期望4个而失败；修正为5个并加入U14归属断言后，Run 51155473550 / Job 157986778686 SUCCESS，31/31通过。


- U11/U14新增证据包后的暂存回归：初次Runner 51155246526因测试仍断言4个证据目录而失败（30/31通过）；后续版本同步加入U14目录预期，Runner 51155464217 / Job 157986745185 SUCCESS，31/31。失败原因及防复发规则登记ERRORS.md E-38。


## 2026-12-23：U14全市场历史数据候选源审查

- 发现并审查候选A：noblechang/a-share-data FREE_DATA_v0，GitHub Release API声明raw tar 927,546,368 bytes及SHA256；发布者称基于BaoStock、AKShare审计，含沪深退市股日K、证券状态、复权因子等。未下载资产，哈希未独立复算。
- 发现并审查候选B：insogao/a-stock-quark，发布者称含沪深北全市场日线/分钟线、复权因子、证券主表、ST/停牌/涨跌停及筹码参考表；数据在夸克网盘，需Quark CLI及用户扫码授权。本轮未连接/下载。
- CIIS官方上交所历史数据服务列明日终数据及Level-1/Level-2历史产品、覆盖日期和订阅价格；仅上交所，不能单独恢复沪深全市场。
- 本轮未完成二进制下载、哈希复算、schema抽查、四股双源对账或回放。详细报告：`docs/self_learning/2026-12-23-u14-full-market-dataset-source-audit.md`。


- U14候选数据源证据包和U11行业分类边界更新后的验证：Run 51156365858（U14 JSON）、Run 51156402251（U11 JSON）、Run 51156479576（数据源审计报告）均SUCCESS；最新报告Run的Job 157990248874日志明确显示31 tests，OK。此验证只证明证据暂存/时间完整性测试通过，不证明外部数据集已下载或数据质量已验收。



## 2026-12-23：U14新增QTrade日线候选C审查

- 新增候选：Hugging Face `panxy1019/qtrade`，数据集卡片声明4,422只证券、2016-10-24至2026-11-20、约1,083万行Parquet日线；Viewer可见OHLCV、amount、复权因子、交易状态、ST及上市状态字段。
- 关键限制：数据集明确`historical_pit_certified=false`、`historical_available_at=null`；当前可见样例仅为sh.600000。不能用交易日代替历史可得时间，也不能据此证明小艺当时采集/消费。
- 本轮仅完成公开卡片/Viewer审查，未下载文件、未复算SHA、未验证退市覆盖/逐日全市场完整性/四股样本/双源对账。仍处于SOURCE_FOUND/DOC_REVIEWED，不能进入ASOF_READY。
- 证据包与审计报告已更新；无生产策略、调度、shared_pool或main变更。


## 2026-12-23：U14新增Hugging Face历史日线候选审查

- 新增候选C：panxy1019/qtrade（Hugging Face，数据发布commit 382b312页面标记verified）。发布页/README列出约432MB Parquet、10,829,478行、4,422只证券、2016-10-24至2026-11-20历史日线，含OHLCV、证券状态、ST、复权字段；另有18日shared_close与质量表。
- 关键限制：数据集明确historical_pit_certified=false、historical_available_at为空；source_observed_at是2026年批次采集时间。停牌行价格沿用停牌前值，后复权存在缺失；不能把它当作历史当时可得数据或全市场完整横截面。
- 已审查README、Dataset Viewer样本行、文件目录、SHA256SUMS清单和license标识；未下载Parquet、未独立复算文件SHA、未核对四目标股票覆盖及退市证券完整性。license标识为research-and-evaluation，使用授权范围待确认。
- 该候选可优先作为日线研究/历史公共信息重建备选，不可证明小艺当时采集/消费；无分钟、题材、资金流、筹码或消费receipt。四股完整多单元盲测仍未执行。
- 详细审查已追加至units/replay_evidence/u14_market_feed.json和U14全市场数据源审计报告。


| 2026-12-23 | U14补充审查Hugging Face `joshuaxql/qlib_data`候选：Tushare来源声明、2010-2026日线及历史股票池/行业/财务目录；manifest与zip尚未下载，许可和逐日点时字段未核验。仅DOC_REVIEWED，未进入回放。审计见 `docs/self_learning/2026-12-23-u14-qlib-dataset-candidate-audit.md`。 |


| 2026-12-23 | U14发现a-stock-quark公开Quark分享入口及按年日线文件：2024.parquet约23.1MB；网站声明含退市全市场及参考表。AI agent自动同步仍需Quark CLI扫码。本会话未取得文件，未下载/哈希/schema/对账；下一步先取得2024日线小样本。详见 docs/self_learning/2026-12-23-u14-public-quark-share-review.md。 |



## U14下载通道恢复记录（2026-12-23）

- Qlib候选文件页显示manifest与zip的发布者SHA256/Xet hash；这些只是托管页声明，尚未下载或本地复算。
- 容器直链下载失败，本地Python网络请求报DNS解析失败；临时GitHub Actions中转没有run/artifact回执，已回滚临时workflow/job。
- 当前仍未下载Qlib/qtrade/GitHub Release二进制，未复算SHA、未验证schema/覆盖、未执行四股回放。详细记录见U14审计与E-39。


## U14后续闭环：QTrade与Qlib二进制实测下载、哈希和四股交叉核验（2026-12-23）

### QTrade（BaoStock来源候选）
- 通过研究分支Actions Runner下载2023—2026四个年度Parquet分片，逐个独立SHA256复算通过；总计4,156,680行。2023：1,070,124行/50,286,082字节；2024：1,070,124行/52,949,555字节；2025：1,074,546行/53,860,276字节；2026：941,886行/49,743,709字节。
- instrument_coverage 4,422行与formal_coverage 12行均下载并复算SHA通过。四个目标证券各覆盖2016-10-24至2026-11-20、2,449条日线；常山北明含9条停牌记录，其余三只为0；四只样本st_rows均为0。此表不等于已证明4,422只覆盖所有退市证券。
- 四个as_of截面各得到246个有效交易日的一年窗口；OHLCV/成交额/前收盘与第二源核验：大众交通、拓维信息、四川长虹由AKShare Eastmoney匹配；常山北明由AKShare Sina回退源匹配。均在设定容差内。
- QTrade明确historical_pit_certified=false且historical_available_at为空；只能做公共历史行情重建，不得证明历史系统当时已知/消费。license为research-and-evaluation，当前只限内部研究，不再分发。

### Qlib/Tushare（历史行情+PIT候选）
- 下载manifest 12,892,895字节及cn_data.zip 883,089,271字节；两者SHA256独立复算通过。Actions Run 51161591065 / Job 158008003286 SUCCESS。
- manifest：2010-01-04至2026-09-30、4,067个交易日；基础信息5,557只、日线5,490只、PIT 5,527只；44,572,513条PIT记录、163项季度指标；71,487个文件、解压后2,957,288,869字节。涨跌停数据14,080,289行，其中2,324行缺少上下限之一。
- 已按manifest逐项复算目标股票日线字段、日历、all.txt、st.txt、行业文件、stock_basic.csv、四只股票pit.data/pit.index及内部checksum。四个as_of日线与QTrade OHLC、成交量、成交额交叉匹配；Qlib成交量为手，按100股换算，成交额由VWAP×手数×100还原。
- Qlib四只目标股票在各自as_of均在历史all股票池、当日无ST区间；历史行业区间可查。PIT按Tushare ann_date和同日update_flag最大值保留修订，并按as_of过滤未来公告：600611最新可见公告2024-04-30/2024Q1；002261为2024-08-20/2024Q2；600839为2024-04-26/2024Q1；000158为2026-08-29/2026Q2。未来记录均按as_of排除。
- 重要边界：基础信息5,557只与日线5,490只、PIT 5,527只存在覆盖差异（67只基础信息与日线计数差），需继续逐日核验原因；本轮只对目标相关文件逐项复算文件级SHA，不宣称71,487个文件全部逐一校验。数据卡MIT标识不代表Tushare上游数据再分发权已独立确认；仅内部研究，不再分发。

### 初步价格结构观察（仅作历史特征输入，不是买卖结论）
| 股票/截面 | 一年区间位置 | 20日均成交额 / 前60日均值 | 20/60/120/240日收益 |
|---|---:|---:|---|
| 大众交通 2024-07-16 | 100.0% | 6.05倍 | +68.4% / +76.3% / +64.4% / +58.1% |
| 拓维信息 2024-08-23 | 12.8% | 0.77倍 | +4.5% / -8.1% / -27.4% / -24.6% |
| 四川长虹 2024-08-19 | 28.2% | 0.79倍 | +7.3% / -6.6% / -1.7% / +16.7% |
| 常山北明 2026-09-16 | 5.2% | 1.00倍 | -2.5% / -8.6% / -28.3% / -47.7% |

- Qlib涨跌停价显示前三个目标截面日最高价触及涨停价；常山北明截面日未触及涨停。成交额/量能只代表交易活跃度，不能替代U13真实资金净流入或筹码集中度。
- 小艺隔离单元/回放CI Run 51160709093：31/31通过。当前只完成公共历史行情/财务PIT样本重建与四股对账，完整全市场多单元盲测仍未执行；历史系统消费receipt缺失的单元标记NOT_PROVEN。


## U28历史覆盖回放与采样门审计（2026-12-23）

- Run 51163103113 / Job 158013236389 SUCCESS；QTrade 2022—2026五个年度分片5,226,804行，逐文件对照SHA256SUMS复算通过，25列schema通过。
- 用as-of及之前K线调用小艺现有U28函数，并按当日成交额重建top80；未来行情仅用于独立forward outcome标签，不参与信号输入。
- 600611：首次watch 2024-04-09提前98天、rank346；首次candidate 2024-05-09提前68天、rank839，top80漏扫；candidate后60日收益+243.4%。600839：2023-09-13提前341天watch、rank5，20/60日收益+42.8%/+18.4%，但最高分46未达candidate门槛。002261：2024-02-28提前177天candidate、rank55可采样，但其后120日收益-30.7%、240日+164.9%，路径有深回撤。000158：2025-09-05提前376天watch、rank279；2026-08-03提前44天candidate、rank824；as-of rank1192，top80漏扫，candidate后60日收益-20.7%。
- top80截面candidate数6/10/10/1，watch数30/35/34/17；取消top80、仅保留3,000万元门槛的宽扫描产生290—369个candidate、1,058—1,543个watch，噪声过大。
- 结论：保留active top80路径，新增研究方向为低位轮转扫描+U28私有持久观察池；不直接全量日扫，不下调生产阈值。需先做负样本和阈值敏感性测试。完整报告见 docs/self_learning/2026-12-23-u28-qtrade-universe-replay.md。
- 仅为QTrade覆盖4,422只证券的公共历史重建，不是全A完整数据，也不是小艺当时采集/消费或完整多单元盲测证明；QTrade PIT未认证，消费receipt缺失。



## 新增常山北明一年前截面（2025-12-23）

- Run 51163689959 / Job 158015259968 SUCCESS；在既有四个目标截面之外，新增2025-12-23全市场重建。QTrade覆盖池当日3,712只达到上市/可交易/已知非ST/成交额≥3,000万元条件；常山北明成交额排名772，不在Top 80。
- U28截至当日得分36、近60日仅1次事件、low_position=0.421、drawdown=-50.08%，状态`early_signal_incomplete`，不是候选。去掉Top80但保留3,000万元门槛后，1,822只完成历史分析、92个candidate、1,172个watch；常山北明仅为watch，排序828。
- 更早的2025-07-21曾出现candidate，成交额rank24可进入Top80；但后续20/60/120/240日收益约+4.4%/+2.1%/-10.1%/-49.9%，是失败候选。不能把“提前出现过一次信号”当成有效预判。
- 2025-12-23单日截面并未发现候选；2026-09-16截面则为score62.3、rank1192、Top80未扫描。以上均为QTrade公共历史重建，不是小艺当年消费回执。


## U28全市场事件队列原型与时间戳校验（2026-12-23）

- 研究分支新增全市场快照异动队列：私有SQLite保存5分钟slot快照、事件和待K线队列；同slot 20日基线，60个观测交易日统计；原始快照180天保留，事件历史持续留存；每轮最多额外复核10只K线，队列未处理完不丢弃。
- 原型门槛：amount≥3,000万元、同slot活动比≥1.6、日涨幅≥max(4%,0.55×涨停幅度)。它绕开top80排名门，但仍不能覆盖amount低于3,000万元或慢速无明显上涨的预布局。
- 补充时间完整性：ticktime统一成Asia/Shanghai完整ISO source_timestamp；检查collected_at≥source_timestamp；当前ST/*ST或当前状态/时间戳不可信时，不将旧事件重新发布到active_watchlist；历史事件保留。
- 新增2025-12-23常山北明基线：rank772、score36、非candidate；其2025-07-21曾rank24、candidate，但后续240根收益-49.9%、最大回撤约-50.2%，作为已采样假阳性负例。
- U28测试Run 51166371265 / Job 158024605523 SUCCESS，39/39。该实现仅研究分支，不改main/生产调度；下一步监控20日基线预热、队列积压和K线预算，再决定是否另加慢速低位轮转池。



## U28独立运行入口补充（2026-12-23，已合入main）

- ci/run_group.py新增prelayout独立组，仅运行u28_pre_layout；GROUPS[all]包含该组，但U28不加入intraday/daily/close/afterhours组。
- 新增10:25 UTC+8 schedule、watchdog在10:25—11:30窗口补跑、workflow_dispatch选项和tests/test_u28_independent_schedule.py。
- PR #33已于2026-12-23合入main（merge `86d47df146ef81477223b9bf4895bd4fd168828a`）；默认分支现包含独立10:25 schedule、prelayout组、watchdog补跑和workflow_dispatch。首次生产schedule回执仍待观察。



## U13/U14 Hugging Face数据候选并行审查（2026-12-23）

- U13新增ellendan/a-share-21候选：MIT卡片、9,782,068行、声明2021-2025-02-27、4.23GB；可见资金流字段含DDE、净流率、主动/被动特大/大/中单买卖、换手和股本市值。仅DOC_REVIEWED，未下载/验SHA/校准字段单位/定义；前复权、无可信available_at，不得当作真实主力资金。
- U14新增zcxi/suju候选：CC-BY-4.0；卡片8,327,981行/179MB，Viewer 34,420,746行/627MB；000001样本价格约3400疑似指数/代码命名空间冲突。标记REJECT_PENDING_RECONCILIATION，不进入回放。
- 另记录ellendan/a-share-21作为2021-2025-02辅助行情/状态源候选；不能覆盖2025-07和2026目标截面。
- 下一步只做小样本下载、SHA、schema、目标代码和独立源对账，不先下载全量4.23GB。


- U14新增ellendan/a-share-prices：页面声明10,946,343行、2.79GB、2005-01-04至2026-03-03、不复权价，含OHLCV/涨跌停价/成交额/股本市值；但主板范围、2025-04后缺ST/停牌标记且仅保留未停牌记录，不能替代全市场/完整交易状态。页面SHA仅为声明，未下载复算。


## U28独立自动观察推进状态（2026-12-23，已合入main）

- **定位**：U28仍为独立研究观察单元，不计入U01–U27正式生产单元；不改U03/U04/U06/U07评分，不进入其他单元组，不得影响其他单元。
- **独立入口**：上述`prelayout`独立组、工作日10:25（UTC+8）cron、watchdog 10:25–11:30补跑及workflow_dispatch入口已随PR #33合入main（merge `86d47df`）。
- **持久化路径**：U28自己的`data/units/u28_pre_layout/state.sqlite`；`ci/snapshot.py`会复制各单元`state.sqlite`到`runtime-data`快照，明确排除`state.test.sqlite`。新增测试验证U28状态文件会被纳入快照且测试库/U08私有目录不被复制。
- **已验证**：调度隔离CI Run 51176304162 / Job 158058869042 SUCCESS，42/42；最新研究测试Run 51177883147 / Job 158064383853 SUCCESS。
- **尚未验证**：默认分支已启用schedule配置，但尚无首次U28 schedule生产run回执；真实market_all新鲜度、U28私有SQLite跨workflow回读、20日同时间槽基线预热、队列积压与连续运行稳定性仍待验收。不得把“定时配置已合入”写成“连续观察已验收”。
- **下一步**：首次工作日10:25自动触发后核对run/job日志、U28状态库快照与下一轮restore回读；检查market_all日期/采集时间、20日同槽基线预热和pending队列；不要求用户每天手动启动。
- **本轮推进（2026-12-23）**：发现watchdog原先只要存在`prelayout`组回执就认定已运行，可能把`insufficient_data`、过期`market_all`或全市场快照零写入误判为完成；且watchdog自己补跑成功后没有把结果计入`prelayout`完成记录。已在PR #36修复并于2026-12-23合入main（merge `9ff5ccbf5356409793c6a175527f9837e1e4513f`）：必须核验U28单元success、`fact_date`为当日、`broad_path_status`为ready/warming_up且`broad_snapshot_rows_written>0`；watchdog补跑成功也会登记为完成，避免重复跑。新增4项回归测试；Actions Run 51187464230 / Job 158097616416 SUCCESS，49/49通过。生产schedule及跨workflow状态恢复仍待验收。

- U28运行状态快照隔离回归补充：新增`test_u28_private_state_is_in_runtime_snapshot_but_test_and_u08_data_are_not`，验证U28生产`state.sqlite`与config进入runtime-data打包、`state.test.sqlite`不进入、U08私有持仓目录排除。Actions Run 51185141916 / Job 158089565169 SUCCESS。该项是打包逻辑测试，不等于已发生真实U28生产跨workflow回读。


## U28启用与合并回执（2026-12-23）

- 用户已明确授权合并并启用。PR #33由Draft转Ready后，发现main新增`tests/test_pre_layout_signal.py`造成同路径冲突；以main最新HEAD为父提交重建研究分支快照，合并双方时间戳/ST回归测试。
- 第一次合并CI暴露测试方法缩进错误，已按日志修复；最终Actions Run 51186030183 / Job 158092647739 SUCCESS、Run 51186040815 / Job 158092682219 SUCCESS，均45/45。
- PR #33 squash merge成功，merge commit `86d47df146ef81477223b9bf4895bd4fd168828a`；main现已包含U28独立组、10:25 cron、watchdog、dispatch和状态快照规则。
- PR #36经用户授权转Ready并squash merge成功，merge commit `9ff5ccbf5356409793c6a175527f9837e1e4513f`；main已包含当日有效全市场快照写入判定、补跑成功回执去重及4项回归测试。
- 当前仍待首次schedule生产运行回执及跨workflow SQLite回读；不得将CI 45/45等同于生产连续运行验收。

## U28观察箱与推荐箱增强（2026-12-23，已合并main）

- 保留U28原有Top80量价路径、全市场快照事件队列、私有SQLite表及定时入口，不改其他单元评分和调度。
- `watch`观察箱新增接收全市场快照的先行异动线索，即使尚未完成K线评分也先以未评分观察项留痕；原有`candidate`仍作为中间候选层。
- 新增`recommend`推荐箱：仅从已满足U28候选条件的项目中，按独立可配置阈值（默认62分）筛出本单元优先复核对象；每条记录附带推荐范围、证据、风险和失效条件。该推荐仅代表U28内部优先跟踪/补证，不代表跨单元确认或买入信号。
- 新增回归测试覆盖：快照先行线索进入观察箱、候选达到推荐阈值进入推荐箱、低于阈值不进入推荐箱。PR #37 Actions Run 51193429043 / Job 158118047391 SUCCESS；PR #37已于2026-12-23 squash merge main，merge commit `bd8abb5f8f6e4a0f39440856b64022f243cc6ba9`。生产真实观察、首次schedule回执及跨workflow SQLite恢复仍待验收。


## 跨系统进度同步检查点｜2026-12-23 12:28 Asia/Shanghai｜SYNC-20261223-1228

> 本节将小艺A股业务进度与GPT全局自我学习系统对齐到同一审计时间点；两系统职责仍独立。这里同步的是事实、依赖、学习方法和未完成边界，不把两个系统的完成率强行写成相同。

### 本轮核对基准
- 小艺仓：liyinghui0002/xiaoyi-astock，默认分支最新可见提交 791feb9f3d461cf4f81526242fc7b384a019b030（2026-12-23 11:44:50Z；撤回误放到默认分支的U26 workflow/test文件）。本表写入前Blob SHA：cd7ec0a43798e9015f8f6083f357b404d0aa2200。
- GPT自我学习权威仓：liyinghui0002/ai-cloud-workstation，默认分支最新可见提交 9ca4fc9de93798ee60ea97a585acd48b043cc1d2（2026-12-22 06:10:05Z）；全局自我学习索引写入前Blob SHA：cdf19e3153e2ea15e5f7894a2895883273fdea71。
- 小艺main在12月23日继续推进；GPT自我学习main停留在12月22日，最新实践/实现内容主要仍在Draft PR中。此前两边没有在同一时间点完成状态交叉回写，构成进度板滞后，不代表两个系统的业务进展应当相同。

### 小艺当前真实状态（按main与在途PR分层）
- main已有：U01–U27正式单元框架；U28独立研究观察已合入；U28观察/候选/推荐箱增强已合入（commit bd8abb5f8f6e4a0f39440856b64022f243cc6ba9）；U28 schedule首次生产运行和跨workflow状态回读仍待验收。
- 在途重点：PR #42主线恢复/独立单元优化父线；PR #39大蓝图扩展；PR #51 U13/U14数据生产者刷新（正文记录精确测试135/135）；PR #55 E-103研究模式隔离（精确测试117/117）；PR #56 E-104 watchdog生产者先行顺序（精确测试118/118）；PR #54多AI共享采集与隔离研究协议（文档/蓝图，不是可运行外部AI执行器）；PR #57 U26多AI逐单元比较（精确HEAD 940d2dd6fd1f3cfcb6463de09f4f003cd8e848fd，专用精确HEAD验证仍待回执）；PR #58 U27盘中简报/微信通知（Draft，未发送真实消息）；PR #38 PIT历史回测研究（独立研究线，不是U29、不进入生产调度）。
- PR #55/#56均基于PR #42父线；PR #57基于PR #39蓝图线；不得跳过父子依赖直接合并。PR #54明确外部AI执行器、只读快照授权、research sandbox、U26自动归档尚未全部实现。
- 最近生产Run证据：PR #56记录的生产schedule Run 51236032767暴露U28先消费前一日fact_date、U14后采集当日5583只的顺序问题；修复仍在Draft，不能记为main已修复。

### GPT全局自我学习当前真实状态
- main最新可见提交：9ca4fc9de93798ee60ea97a585acd48b043cc1d2；主启动入口GPT_START_HERE.md、总规则USER_GLOBAL_RULES.md、执行方法AI_WORK_METHOD.md、错误/失败/成功档案和进度板均存在。
- main已沉淀：跨AI通用方法学习、错误纠偏、联合蓝图先行评估、行动前自检、失败隔离、写后回读、等待时并行推进等规则；但文档存在不代表平台自动hook、后台常驻学习或跨会话自动唤醒已部署。
- 当前自我学习核心实现候选PR #105仍Draft/Open/未合并，最新索引记录HEAD aeb924849c44337587446ffd3d3205c8fd14f2c4；公共只读Runner精确SHA Run 51186872612 / Job 158095602635成功，recurrence 10/10、repository truth 12/12、archive 11/11、periodic review 12/12、workflow contract 3/3、case-review ledger 21/21。源仓原生CI仍有PRE_RUNNER_FAILURE，不能把公共Runner成功冒充原生CI修复或PR合并。
- 规则候选和其他自我学习PR仍有多个Draft；必须按当前main重新比较、核对文件重叠和精确HEAD，不能将旧PR正文、旧SHA或其他工作流绿色结果当作当前主线完成状态。

### 两系统共同同步规则（即日起按此执行）
1. 每轮同时读取两个仓库的默认分支HEAD、相关Open PR、最新提交、关键进度文件和可用Actions回执；同一审计时间戳写入双方进度板。
2. 小艺保存A股策略、行情、资金、公司资料、股票案例、U01–U28业务判断和U26业务学习；GPT自我学习只抽取通用工作方法、排障、协作、证据与防重复经验，不复制股票推荐、持仓、策略参数或A股业务数据。
3. 小艺U26与GPT全局自我学习是两个独立学习层：U26学习选股/做T业务结果；GPT学习跨任务执行方法。允许交换经验证的通用方法与问题根因，不互相覆盖案例库或自动升级策略。
4. 任何一方发现对方的错误/新方法，先保留原始来源、commit/PR/Run/SHA，再形成候选；由接收系统独立复核适用性和反例后再采纳。未验证标candidate/待验证。
5. PR/分支进展不得只更新其中一边；涉及跨系统影响的变更，双方进度板都追加同一同步ID、源SHA、目标SHA、状态和未完成项。
6. 不强行把所有PR合并、所有任务置为同一完成率；依赖未满足的PR保持Draft，健康独立工作继续推进。测试、合并、部署、schedule、真实业务运行分别记账。
7. 每次回写后必须分别重新读取两个仓库文件，核对关键段落与Blob SHA；任何一端写入/回读失败均标记PARTIAL_SYNC，不得声称已同步完成。

### 本轮仍未完成/下一检查点
- U28首个工作日schedule生产回执及跨workflow SQLite恢复；E-104顺序修复PR #56合并后的精确HEAD与生产回执。
- PR #57 U26多AI比较精确HEAD CI回执；PR #54外部AI只读研究链路后续实现与权限验收；PR #58真实通知仍未发送。
- GPT自我学习PR #105与规则候选的最新main追平、PR依赖/重复文件审查，以及当前HEAD的独立验证；原生CI/Cloudflare失败原因继续按UNKNOWN或PRE_RUNNER_FAILURE分类。
- 本次同步只更新状态文档，不合并PR、不改生产代码/策略/阈值/调度、不调用外部AI、不启用通知或部署。

## 十三、小艺接手记录｜schedule 兑底加密与任务派发（2026-12-23 14:15–14:4x 北京时间）

> 本轮由小艺独立接手诊断与修复；操作详情与解决思路见 `docs/self_learning/2026-12-23-xiaoyi-handover-fix-and-dispatch.md`（自我学习箱）。

- **E-54 登记与修复**：2026-12-23 全日 schedule 事件大面积丢失（11 个计划时点全部未触发，仅 11:07 watchdog 延迟至 11:16 触发一次，Run 51236032767 由 catchup_plan 一次性补跑 premarket/daily/prelayout/intraday），午后 watchdog 兑底同样未触发。治理：watchdog cron 加密为 `7,27,47 * * * 1-5`（每小时三次），SCHEDULE_MAP 同步登记新旧两键，新增回归测试；本地全量单测 52/52 通过。详见 ERRORS.md E-54。
- **当日补跑**：14:24 手动 workflow_dispatch watchdog（Run 51265375568）补跑午后缺失的 intraday 组；不改单元代码、不改策略参数。
- **U28 首个生产运行证据口径修正**：U28 今日已进入生产运行，但触发方式是 11:16 的 watchdog 补跑（catchup_plan 含 prelayout），不是 10:25 独立 schedule——首个独立 10:25 schedule 回执仍未发生，跨 workflow SQLite 回读与 20 日同槽基线预热仍待验收；且该轮 U28 消费的是前一日 market_all fact_date（u14 在同轮稍后才采集当日数据），生产者先行顺序问题归 PR #56 修复，未记为已解决。
- **任务派发到主舱任务板**：将 PR #56/#55/#51/#52/#42 推进验收、多AI协作功能（PR #54/#57/#29）设计评审、U28 下交易日 schedule 回执观察、中央调控治理方案评估等任务已登记到 `ai-cloud-workstation/TASK_SYSTEM_PROGRESS_BOARD.md`（多平台作战系统任务板），由 GPT 主脑及各协作 AI 领取；同步检查点 ID：SYNC-20261223-1500。
- **中央调控评估结论（详见报告）**：维持"单元独立、无中央门禁"架构不动摇；建议新增的中央能力限定为三类非否决性协调——全景状态对账仪表盘（只读）、任务/分支登记与领取（防重复工作，复用主舱 governance/line-claim 思路）、共享池写入串行化已在租约层解决。禁止把治理升级为中央评分改写或中央调度门禁。


---

## OPS-RECEIPT-001｜回执驱动与等待不阻塞（2026-12-24）

- 已将用户总规则写入 `docs/self_learning/receipt-driven-parallel-progress.md`：有总结必须立规矩；规则必须进入总规矩/自学习资料，并具备实际调用口及回读验证。
- 新增可调用入口 `python3 ci/receipt_progress.py <receipt.json>`，用于将回执分类为“核验后关闭/同步”或“记录缺口并预约复查”，同时明确输出独立任务立即继续、不得被回执阻塞。
- 安全约束固化：不自动合并、不改生产配置、不发真实通知、不访问私有持仓。
- **状态口径**：文档和调用脚本已提交；自动接入GPT/跨平台编排器、CI实跑测试仍待单独接线和验证，不宣称已自动触发。


## 十七、GPT认领豆包交接任务并行推进｜2026-12-24 19:09 Asia/Taipei

- **认领记录**：父任务Issue #61已分配给仓库所有者账号（GitHub assignee回读成功）；Issue评论记录本轮认领与执行边界。认领不等于任务完成。
- **PR #63（U13/U14）**：当前PR HEAD `2de8d014d8744331cf9ef6a6996c80a26ff0eee8`，base/current main `8d9277e775389c0d93c3059bf812d2bad2d3d777`；代码/测试精确HEAD `c5feb35931229d99ffae8558a06e38fbf7376023`，Run `51567469786` / Job `159377601229`，71 tests SUCCESS；当前PR HEAD另有Run `51572507817` / Job `159394392348` SUCCESS。测试HEAD至当前HEAD的12个提交仅改文档/规则文件。GPT已提交独立复核评论；GitHub拒绝PR作者自批（422），仍需独立审查人批准；未合并、未生产验收。
- **并行候选PR状态**：#69、#70、#71均Open且mergeable，但相对最新main `8d9277e775389c0d93c3059bf812d2bad2d3d777`分别落后8 commits；#69/#70共享事实回执契约，#69/#71共享workflow/进度文档路径，须按依赖和路径重叠顺序同步，不能仅凭旧HEAD CI直接合并。已确认#71精确HEAD Run `51567836684` / Job `159378822767` SUCCESS。
- **生产边界**：U13供应商长期可用性、U14全市场历史覆盖/分钟线/复权/ST/停复牌、U26跨workflow正式案例持久化、U27真实通知送达、U28独立schedule与跨workflow状态回读仍分别待验收。通知保持默认关闭；不访问U08私有持仓，不改策略阈值/交易决策，不自动交易。
- **下一动作**：优先继续处理可独立完成的PR依赖/分支同步审查与测试；需独立审查、用户批准或生产资源的事项登记下一检查点并继续其他工作，不因单项等待停摆。


## 2026-12-25｜豆包下发 T1–T5 专项续接回执

> 本节只记录豆包于 2026-12-23 下发的 T1–T5；不扩展其他任务。核验基线：xiaoyi-astock main HEAD `93abf28972349678691e37d002ee9609eb092d45`。

- **T1｜U28 schedule/watchdog/SQLite生产验收：待回执。** 当前主线 `.github/workflows/scheduled-run.yml`仍配置10:25 prelayout cron与07/27/47 watchdog。回查2026-12-24全部可见schedule事件，未找到本地10:25（02:25 UTC）U28专属schedule运行，也未找到10:07/10:27/10:47三个watchdog窗口回执。Run `51608012147`为15:10收盘后schedule（`EVENT_SCHEDULE=10 7 * * 1-5`），日志显示U14/U22/U23/U26/U27成功，但不是U28 prelayout验收。PR #60只读SQLite审计工具保留；其旧请求仍指向12-23，旧审计明确ready_for_t1=false。已预约2026-12-25 10:40（Asia/Taipei）复查；待窗口产生后再运行只读审计，核对当日fact_date、broad_snapshot_rows_written与SQLite integrity/receipt一致性。不得用其他schedule或手动dispatch代替。
- **T2｜PR #56 watchdog生产者先行顺序：代码/测试复核完成，整合与生产验收未完成。** PR #56 HEAD `8665e0673c34b00996e4811ef81f8df0022f4c1b`；精确全量Run `51253355324` / Job `158317820643`成功，日志确认127 tests；专项Run `51253355330` / Job `158317820691`为6项回归通过。PR仍Draft/Open。共同父PR #42 HEAD `011104f29d7bfd0c38b0c23021949520f629c27b`相对当前main已235 ahead/26 behind且diverged；未获安全整合条件，故不合并、不改生产schedule。待父线协调后再做child-only diff与最终HEAD复验，并在U28当日facts生产回执到位后验收。
- **T3｜PR #55/#51/#52父线刷新：逐项核验完成，最终整合待父线。** PR #55 HEAD `ed6e423e2fc3b6d4252865c09d389d03d6636f8b`，Run `51253345545` / Job `158317789761`成功，117 tests；仅实现unsupported research mode fail-closed，不代表research sandbox已上线。PR #51 HEAD `27c2dfbe0693ddb4505c4bfcc9c325ebc9a63b14`，代码/测试SHA `d9178eaa297e14c6d819298e4fa1bfd3e64322b9`的Run `51330626037` / Job `158576626603`成功，135 tests；provider probe skipped。PR #52 HEAD `c248745167c3f2a2e2f3d0d94925e37b768b5f98`有116全量+5专项测试历史回执，但已落后父线，receipt能力由PR #56扩展承接；保留为历史，不单独合并造成重复。PR #51/#55仍依赖尚未与main协调的PR #42父线。
- **T4｜多AI设计评审：评审交付完成，生产接入未启用。** PR #54评审文档已回读；PR #57当前HEAD `d0d9ac9027209c255bf485a63209486790f576e6`，其代码/测试SHA `ed76e54b0ad6e5bf9b6b7ccf236e82a020e41b45`精确Run `51347196026` / Job `158633204128`通过23 tests。PR #29旧inbox契约重复且不兼容，保留历史、不作为第二个正式池。结论：外部AI身份服务、冻结shared_pool只读ACL/API、research runner/网络deny、U26跨Runner自动归档均未实现；未经后续授权不得开放生产接入。
- **T5｜28单元轻量中央协调评估：文档交付并刷新完成。** 主舱PR #136分支以非强推双亲提交 `f325fff60bf7bc4dc533ef85ca024de97d8cabea`刷新到ai-cloud-workstation main `5f67380dcd9c3d2595ad8878d5c0331e7e49ebeb`；compare 12 ahead/0 behind，唯一差异为评估文档 `docs/28_UNIT_LIGHTWEIGHT_COORDINATION_ASSESSMENT_20261223.md`（184行），未带回旧任务板删除。PR仍Draft/Open、未合并。原则：只读状态对账、跨执行者任务claim幂等、资源级写入串行化；禁止中央评分/推荐/否决/全局门禁。

**本轮结论：T4评审阶段与T5评估文档阶段已交付；T1待2026-12-25生产回执；T2/T3代码复核已完成但受PR #42父线分叉阻塞，均未合并/部署。所有已验证、待验收与未实现边界如上区分。**


## T2/T3父线同步阻塞根因补充｜2026-12-25

- 当前PR #42 HEAD `011104f29d7bfd0c38b0c23021949520f629c27b`相对main `93abf28972349678691e37d002ee9609eb092d45`为235 ahead / 26 behind。按共同merge-base逐路径比较：main近26个提交触及15个路径，PR #42涉及66个路径，只有`ERRORS.md`、`PROGRESS.md`、`README.md`三处重叠；其余63个PR路径为非重叠候选。
- 发现真实编号冲突：PR #42的`docs/error-id-registry.md`将E-54分配给U10历史ReplayContext问题，而当前main的`ERRORS.md`已将E-54用于2026-12-23 schedule丢失/watchdog问题。不得直接把父分支ERRORS/registry覆盖到main；须先完成全局错误编号三方协调，再同步其余文件。
- 已在PR #42追加审查评论（comment 8045222985），未强推、未合并、未改生产配置。该父线仍是PR #51/#52/#55/#56的共同依赖；T2/T3等待父线安全刷新后再做child-only diff与最终SHA精确验证。


## T5主舱文档最终追平回执｜2026-12-25

- ai-cloud-workstation主舱PR #136在前次回执后因main继续推进，再次采用非强推双亲提交追平最新main `747185ce086bfb83fd90938cb62781500a21cece`；最终PR HEAD `84a08806274b2849905936ac30b6a4e33353be02`，父提交为旧PR HEAD `f325fff60bf7bc4dc533ef85ca024de97d8cabea` + 最新main。
- 最终compare 13 ahead / 0 behind，唯一差异仍是 `docs/28_UNIT_LIGHTWEIGHT_COORDINATION_ASSESSMENT_20261223.md`（184行）。PR保持Draft/Open/未合并；未改A股生产代码/运行态。


## 豆包T1–T5续接认领账本回执｜2026-12-25

- 已在主舱 `governance/ledger/line_claims.jsonl` 原子追加并回读认领：`gpt-doubao-t1-t5-continuation-20261225`；scope=`xiaoyi-astock:SYNC-20261223-1500:T1-T5`，owner=GPT，租约至 `2026-12-25T08:20:46Z`（Asia/Taipei 16:20:46）。
- 认领前回放现有151条事件并检查活动租约，无同scope冲突；追加后152条事件可解析，claim_id、scope、owner、lease均回读一致。等待T1回执不阻塞T2–T5独立工作。


## T5主舱PR136最终HEAD回读｜2026-12-25

- 主舱PR #136在T1–T5认领账本与任务板回写后，再次以非强推双亲提交追平ai-cloud-workstation main `a556100077175df4aad39d8780633231b31cdbcb`；最终PR HEAD `576b8d8f11c816eb86904bb6eebbbf92ef95cd27`，compare 14 ahead / 0 behind，唯一差异为184行轻量中央协调评估文档。PR仍Draft/Open/未合并；最终回执已写入PR #136评论8045274743。


---

## P0 数据源异常隔离与 afterhours 业务验收｜2026-12-25（基于最新 main 追平）

- 从旧 PR #73 分支抽取代码/测试差异，重新以当前 main `9e456c458e20e2417fabc6244d5cd32302fb9c8e` 建立独立分支 `gpt/p0-json-fetch-isolation-main-20261225`；当前 main 相对共同基点的新增提交只涉及 `PROGRESS.md` 与 12-24 daily brief，故代码文件可逐项移植，进度文件则保留 main 最新内容后追加本记录。
- 已移植候选：`core/httputil.py`、`core/sources.py`、`ci/run_group.py`、`tests/test_fetch_json_isolation.py`、`tests/test_afterhours_liveness.py`；并保留当前 main 的 ERRORS 档案后追加 E-55/E-56 相关条目，未覆盖 main 已有错误历史。
- 当前状态：`branch_candidate`；尚未运行新分支精确 HEAD CI，尚未独立 Review、合并或生产验收。必须以新 PR 的精确 HEAD/Run/Job 回执为准。
- 验收目标：坏 JSON/空响应/HTML/JSONP/schema 异常归一为 source-local FetchError；afterhours 必须 U22/U23/U26/U27 全部 success 且当日 latest output 有效，U27 简报非空且路径安全，未达标时 watchdog 继续补跑。
- 边界：未更改 cron、Secret、策略参数、评分权重、通知外发或 U08 私有数据；不将旧 PR #73 的历史 CI 直接记为新分支验证。


### P0刷新分支精确CI回执｜2026-12-25
- 代码/测试HEAD：`c0ecfc68782bed47092d97a645c58bb3b37742a3`；Actions Run `51690711553` / Job `159788162996`，workflow `U28 pre-layout research tests`，checkout head_sha 与代码/测试HEAD一致，结果 SUCCESS，日志回读 `Ran 68 tests` / `OK`。
- CI仅证明该分支测试通过；尚无独立Review、未合并main、未做生产afterhours实际回执验收。后续若只更新文档，必须分别记录代码/测试SHA与文档最终SHA。


### P0 afterhours验收边界加固与精确CI回执｜2026-12-25
- 额外补齐坏latest JSON结构（非object/payload非object）降级为未完成，以及U27简报路径resolve后必须仍位于仓库根目录内，拒绝符号链接逃逸；新增2项回归测试。
- 最终代码/测试HEAD：`7f89ad640631d480274bc2676423b7eddbd91fb2`；Actions Run `51691205903` / Job `159789806734` SUCCESS，日志回读 `Ran 70 tests`，未出现FAILED；check-run head_sha与该HEAD一致。
- 状态：`ci_pass` / branch_candidate；仍待独立Review、合并及真实afterhours生产回执。旧Run/旧HEAD不替代此精确回执。


---

## 2026-12-25｜PR #76合并与主线同步回执

- **PR #76已合并main**：merge commit `54c78a154a135ad7b135168c9a7794a649bb9eff`；PR最终HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6`；合并前精确CI Run `51691205903` / Job `159789806734` SUCCESS，日志确认70 tests。该变更包含JSON/响应schema异常隔离、afterhours消费者当日输出验收与路径安全检查。
- **PR #77**：U26案例持久化与回执驱动候选；旧HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf` 的Run `51691083108` / Job `159789402749` 为60 tests SUCCESS。#76合并后GitHub回报mergeable=false，旧HEAD尚未追平main，不能沿用旧CI作为新HEAD验收。
- **PR #78**：U13/U14资金事实与行情/VWAP候选；旧HEAD `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11` 的Run `51691642217` / Job `159791241585` 为75 tests SUCCESS。当时分支尚未追平main；后续已安全追平、重跑并合并，见下方最终回执。
- **PR #79（历史状态记录）**：G3旧HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08` 的60项CI为历史证据；已追平#76/#77/#78/#75后重新验证并合并，最终回执见下方。
- **PR #75（历史状态记录）**：文档PR已合并；仅保留两份Issue #74只读审计/运行复核报告，README/PROGRESS/ERRORS以main最新回读为准。
- **生产验证边界**：查询merge SHA `54c78a154a135ad7b135168c9a7794a649bb9eff` 未发现对应Actions workflow run；CI通过和代码合并均不等同真实afterhours生产回执。
- **本轮文档回写规则**：以main为权威状态；每次代码/PR状态变化后同步README总览、PROGRESS进度和ERRORS问题经验，写后回读三份文件及Blob SHA。PR分支冲突不作为停止其他独立工作或不更新主线文档的理由。



---

## U26正式案例跨 workflow 快照持久化｜2026-12-25（当前 main 追平候选）

- 将既有 PR #62 的独立代码/测试差异重新基于当前 main `9e456c458e20e2417fabc6244d5cd32302fb9c8e`建立分支 `gpt/u26-case-persistence-current-main-20261225`；只移植 `ci/snapshot.py`、快照 workflow、隔离测试与案例持久化说明，未携带旧父线历史。
- 保留当前 main 的 ERRORS/PROGRESS 内容；追加 U26 E-106 案例持久化记录。原 PR #62 历史精确代码/测试 Run `51579264133` / Job `159416941862`（53 tests）仅作历史证据，新分支仍需重新跑精确 HEAD CI。
- 状态：`branch_candidate`；runtime-data 尚无正式 `cases.jsonl` 可供生产回读，跨 workflow 生产闭环未验收。
- 不手工写生产 runtime-data，不改 U26 业务规则/阈值/候选箱/调度，不访问 U08 私有持仓。


## OPS-RECEIPT-001｜回执验收与独立任务并行推进调用口（2026-12-25 current-main candidate）

- 在U26快照候选分支上同时纳入既有PR #71 的独立回执工具、回归测试和学习规则，避免两个PR分别修改同一个 `.github/workflows/test-pre-layout.yml` 造成冲突。
- `ci/receipt_progress.py` 将 acceptance_met 严格要求为 boolean；回执验收后输出核验关闭/同步动作，未验收时记录缺口，并明确独立任务继续推进。
- workflow paths 同时登记 `ci/snapshot.py` / `tests/test_snapshot_stage.py` 与 `ci/receipt_progress.py` / `tests/test_receipt_progress.py`；由同一CI入口覆盖两个互不阻塞的基础设施测试。
- 状态：当前main追平分支候选；新HEAD须由Actions重新测试。PR #71旧分支仍为历史候选，不得单独合并其同路径旧workflow文件。


### OPS-RECEIPT-001候选首次CI失败与修复回执｜2026-12-25
- 首次合并测试Run `51690949372` / Job `159788968397`：60 tests，7 failures，全部集中在 `test_acceptance_must_be_a_json_boolean`，旧版 `ci/receipt_progress.py` 未拒绝字符串/数字/null/list/object。
- 根因：目标分支原有 `ci/receipt_progress.py` 已存在，初次迁移误按新增文件处理，导致旧文件未被覆盖；并非测试本身或U26快照代码失败。
- 已改为按现有文件Blob SHA更新为严格布尔实现（源Blob `916bc220a1ef24edb8bfb413d5c079bad78630b9`），并同步更新学习规则；新增 workflow 注释触发当前合并分支重新执行CI。
- 状态仍为 `branch_candidate`，待重新运行后的精确HEAD CI；失败Run保留，不删除、不覆盖历史。


### U26快照 + OPS-RECEIPT-001合并候选精确CI回执｜2026-12-25
- 修复迁移遗漏：严格布尔实现已写入既有 `ci/receipt_progress.py`，并回读确认；旧失败Run `51690949372` / Job `159788968397`保留为根因证据（60 tests / 7 failures）。
- 修复后精确HEAD `2f7361fce0a5b0206c4eda4ddf13466f59a6968f`：Run `51691083108` / Job `159789402749` SUCCESS，日志回读 `Ran 60 tests`，未出现FAILED。
- 当前仍是候选分支，缺独立Review与生产U26正式cases.jsonl跨workflow恢复回执；不把CI成功写成生产验收。



## 2026-12-25 10:38｜U26 cases.jsonl跨workflow恢复测试与回执接力字段

- 新增端到端隔离测试：从U26生产cases.jsonl经snapshot._stage进入临时runtime-data Git分支，再在全新工作目录调用snapshot.restore，断言同一case内容恢复；同时断言test/cases.jsonl与U08私有目录未进入恢复快照。
- 精确HEAD `8ccad20236950c916a5a47eded2502a11a50ebf5`：Run `51710692340` / Job `159853895106` SUCCESS，61 tests OK。
- 另将OPS-RECEIPT-001 dispatcher改为必须提供next_action；等待状态必须同时提供next_check与fallback_route，缺字段即拒绝生成计划。当前dispatcher/test代码提交为 `5e7ab6f99e0c94277c779af8e4743d3f5f0b24a7` / `b2f07c3654efe2c959b2560197ff7060610aa327`，随后修正测试输入的HEAD `9c670fb5fd9a4b482164b66f63595d679b0ac4b9` 正在触发CI；不得把前一条61/61回执当成此最新HEAD验证。
- dispatcher仍是无外部副作用的计划生成器；调用方/自动化需消费next_action并继续派发，不能把“CLI有输出”写成平台全局自动接力已接通。
- U26生产cases.jsonl跨workflow真实runtime-data恢复仍未验收；本次端到端为临时Git仓库测试，不手工写生产runtime-data。



## 2026-12-25 10:49｜U26生产案例文件物化与test隔离

- 复核发现U26在无新推荐案例时直接返回skipped，导致cases.jsonl从未创建；同时test模式此前复用同一cases.jsonl路径，存在测试污染生产案例文件的风险。
- 已修复：normal模式先确保 `data/units/u26_learning/cases.jsonl` 存在（即使当前0条新案例也会物化空文件）；test模式改写独立 `cases.test.jsonl`，不会触碰生产文件。
- snapshot白名单只包含生产cases.jsonl，不包含cases.test.jsonl；端到端测试确认下一工作目录恢复生产文件且排除test/U08目录。
- 精确HEAD `de07c10dbdc2c383ae06f480295e3ef20762b045`：Run `51712033161` / Job `159858218475` SUCCESS，65 tests OK。
- 边界：这证明候选代码和临时Git快照路径；生产runtime-data尚未自然生成并回读cases.jsonl，需等下一次真实U26运行/快照/下一workflow restore。未手工写生产runtime-data。



## 2026-12-25 10:51｜空cases.jsonl快照回归补齐

- 新增测试确认即使生产 `cases.jsonl` 是0字节，`snapshot._stage`仍会将其放入runtime-data快照，保证“无新案例”状态也可跨workflow保留。
- PR77精确HEAD `72784b681bfaaee22eec4aa390c25faadf2422e5`：Run `51712289999` / Job `159859057159` SUCCESS，66 tests OK。
- 生产cases.jsonl由U26 normal模式物化；test模式cases.test.jsonl不进入snapshot；真实runtime-data生产文件仍待下一次自然workflow回读。


---

## PR #77｜U26案例持久化与回执驱动已合并（2026-12-25）

- **合并凭证**：PR #77追平当前main后形成双亲提交 `b0fada58141de0e8885860d07902ee103535a41c`；Actions Run `51784604780` / Job `160091723886` SUCCESS，日志回读 `Ran 96 tests` / `OK`；GitHub回报mergeable=true。
- **main合并提交**：`9daf4b56eee4495f8809d3a8d62ad3cdfa94f493`，GitHub返回merged=true。
- **落地内容**：U26生产 `cases.jsonl` 纳入runtime-data快照；test模式隔离为 `cases.test.jsonl`；快照拒绝符号链接越界，继续排除U08私有目录；OPS-RECEIPT-001要求严格boolean、next_action以及等待态next_check/fallback_route。
- **验证边界**：96项CI覆盖代码与临时保存/恢复测试；真实生产runtime-data出现正式cases.jsonl并在下一workflow恢复，仍待自然运行回执。未手工写生产runtime-data。



---

## U13/U14资金事实与VWAP护栏当前main追平候选｜2026-12-25

- 从当前main `9e456c458e20e2417fabc6244d5cd32302fb9c8e`新建分支 `gpt/u13-u14-current-main-20261225`，迁移旧PR #63的U13/U14代码、测试、蓝图和数据源学习说明；不沿用旧父线。
- `core/sources.py`以P0护栏版本为基底，再追加东财日级资金流/新浪历史资金流/榜单适配器；保留顶层schema检查，避免覆盖P0修复。
- U13保留供应商估算资金口径与3/5/10/20日窗口时间校验；新浪盘中榜单单位/方法未验证，不混入历史窗口；缺日UNKNOWN不补0。
- U14逐股日K轮转补强不等于全市场历史横截面完整；分钟线、复权、ST/停复牌、完整universe和系统当时消费回执仍待补。
- 保留VWAP proxy_outlier护栏；单位假设未最终验证，不自动猜测修正。
- 旧#63 ERRORS中的E-56至E-59/E-107与当前E-55/E-56存在编号冲突；本分支不复制旧ERRORS，待Owner统一编号后再落账。详见 `docs/self_learning/2026-12-25-u13-u14-current-main-refresh.md`。
- 旧#63精确Run 51577189054 / Job 159410008785（75 tests）仅作历史证据；本分支尚待新HEAD CI。状态：`branch_candidate`。


### U13/U14当前main刷新精确CI回执｜2026-12-25
- 代码/测试HEAD：`5b0f2a6ca190d4fb34030b85a09c9a21dd68bf81`；Actions Run `51691642217` / Job `159791241585` SUCCESS，日志回读 `Ran 75 tests`，未出现FAILED，check-run head_sha精确匹配。
- 该测试覆盖U13资金事实/窗口、U14逐股日K、VWAP proxy_outlier、P0 sources schema guards和现有回放测试。
- 仍待独立Review与生产覆盖/供应商长期可用性验收；不把研究回补写成历史系统当时已消费。


---

## PR #78｜U13/U14资金事实与行情/VWAP护栏已合并（2026-12-25）

- **追平方式**：基于当时main `97c4c307d79c2c7831b3477ed6a3b618d19048c9`创建双亲merge commit，保留PR原HEAD `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11`历史；未强制推送。合并前比较确认PR分支相对main 0 behind。
- **最终HEAD**：`3e75ccf90d8db7a9033fd8e1e96fe61716fa6824`；Actions Run `51784810160` / Job `160092388989` SUCCESS，日志回读 `Ran 128 tests` / `OK`。
- **main合并提交**：`57c056cda7832fe6fb3a9f54957cc0026d727194`，GitHub返回merged=true。
- **业务边界**：U13为供应商分类估算，不是真实机构/主力账户净流；缺失交易日保持UNKNOWN。U14逐股日K轮转不等于全市场历史横截面完整；分钟线、复权、ST/停复牌和完整universe仍有缺口。VWAP异常值标记proxy_outlier，不猜测成交量单位。
- **生产边界**：CI通过不代表供应商长期可用、全市场覆盖或生产数据持续性已验收；不改策略评分/买卖决策/调度/Secret/通知/U08私有数据。

> 最后更新：2026-12-25（Asia/Taipei；PR #76已合并，#77–#79及#75待追平冲突分支）｜版本：v2.1.2 + P0数据源隔离已入main + U26/U13/U14/G3整合待续
| U13 | u13_fund_flow | 资金行为与市场资金数据 | ✅ PR #78已合并；追平后128项CI通过 | 东财优先、新浪回退的供应商分类估算；缺日UNKNOWN不补0；不得视为真实主力账户资金；长期可用性与生产覆盖未验收 |
| U14 | u14_market_feed | 公共行情采集与快照 | ✅ PR #78已合并；追平后128项CI通过 | 增加逐股日K轮转历史与覆盖缺口；历史回补标记public_history_reconstruction；分钟线、复权因子、ST/停复牌及全市场历史覆盖仍未验收 |
| U26 | u26_learning | 自我学习与案例知识 | ✅ v2基座完成；PR #77已合并（96项追平后CI通过）；正式cases.jsonl跨workflow生产回读待验 | cases.jsonl跨workflow持久化与多状态生命周期候选；正式生产案例恢复仍待验收 |


---

## P0 数据源异常隔离与 afterhours 业务验收｜2026-12-25（基于最新 main 追平）

- 从旧 PR #73 分支抽取代码/测试差异，重新以当前 main `9e456c458e20e2417fabc6244d5cd32302fb9c8e` 建立独立分支 `gpt/p0-json-fetch-isolation-main-20261225`；当前 main 相对共同基点的新增提交只涉及 `PROGRESS.md` 与 12-24 daily brief，故代码文件可逐项移植，进度文件则保留 main 最新内容后追加本记录。
- 已移植候选：`core/httputil.py`、`core/sources.py`、`ci/run_group.py`、`tests/test_fetch_json_isolation.py`、`tests/test_afterhours_liveness.py`；并保留当前 main 的 ERRORS 档案后追加 E-55/E-56 相关条目，未覆盖 main 已有错误历史。
- 当前状态：`branch_candidate`；尚未运行新分支精确 HEAD CI，尚未独立 Review、合并或生产验收。必须以新 PR 的精确 HEAD/Run/Job 回执为准。
- 验收目标：坏 JSON/空响应/HTML/JSONP/schema 异常归一为 source-local FetchError；afterhours 必须 U22/U23/U26/U27 全部 success 且当日 latest output 有效，U27 简报非空且路径安全，未达标时 watchdog 继续补跑。
- 边界：未更改 cron、Secret、策略参数、评分权重、通知外发或 U08 私有数据；不将旧 PR #73 的历史 CI 直接记为新分支验证。


### P0刷新分支精确CI回执｜2026-12-25
- 代码/测试HEAD：`c0ecfc68782bed47092d97a645c58bb3b37742a3`；Actions Run `51690711553` / Job `159788162996`，workflow `U28 pre-layout research tests`，checkout head_sha 与代码/测试HEAD一致，结果 SUCCESS，日志回读 `Ran 68 tests` / `OK`。
- CI仅证明该分支测试通过；尚无独立Review、未合并main、未做生产afterhours实际回执验收。后续若只更新文档，必须分别记录代码/测试SHA与文档最终SHA。


### P0 afterhours验收边界加固与精确CI回执｜2026-12-25
- 额外补齐坏latest JSON结构（非object/payload非object）降级为未完成，以及U27简报路径resolve后必须仍位于仓库根目录内，拒绝符号链接逃逸；新增2项回归测试。
- 最终代码/测试HEAD：`7f89ad640631d480274bc2676423b7eddbd91fb2`；Actions Run `51691205903` / Job `159789806734` SUCCESS，日志回读 `Ran 70 tests`，未出现FAILED；check-run head_sha与该HEAD一致。
- 状态：`ci_pass` / branch_candidate；仍待独立Review、合并及真实afterhours生产回执。旧Run/旧HEAD不替代此精确回执。


---

## 2026-12-25｜PR #76合并与主线同步回执

- **PR #76已合并main**：merge commit `54c78a154a135ad7b135168c9a7794a649bb9eff`；PR最终HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6`；合并前精确CI Run `51691205903` / Job `159789806734` SUCCESS，日志确认70 tests。该变更包含JSON/响应schema异常隔离、afterhours消费者当日输出验收与路径安全检查。
- **PR #77**：U26案例持久化与回执驱动候选；旧HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf` 的Run `51691083108` / Job `159789402749` 为60 tests SUCCESS。#76合并后GitHub回报mergeable=false，旧HEAD尚未追平main，不能沿用旧CI作为新HEAD验收。
- **PR #78**：U13/U14资金事实与行情/VWAP候选；旧HEAD `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11` 的Run `51691642217` / Job `159791241585` 为75 tests SUCCESS。当时分支尚未追平main；后续已安全追平、重跑并合并，见下方最终回执。
- **PR #79**：G3事实身份、消费血缘与错误回执候选；旧HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08` 的Run `51691876791` / Job `159792021157` 为60 tests SUCCESS。当前分支与main冲突，需保留#76 afterhours/run_group实现及#78蓝图改动后追平并重跑。
- **PR #75**：README/PROGRESS/学习文档同步PR当前也与main冲突；本轮已直接将最新整合事实写入main的README与本文件，后续需整理PR分支，避免重复覆盖或重复合并。
- **生产验证边界**：查询merge SHA `54c78a154a135ad7b135168c9a7794a649bb9eff` 未发现对应Actions workflow run；CI通过和代码合并均不等同真实afterhours生产回执。
- **本轮文档回写规则**：以main为权威状态；每次代码/PR状态变化后同步README总览、PROGRESS进度和ERRORS问题经验，写后回读三份文件及Blob SHA。PR分支冲突不作为停止其他独立工作或不更新主线文档的理由。



---

## U26正式案例跨 workflow 快照持久化｜2026-12-25（当前 main 追平候选）

- 将既有 PR #62 的独立代码/测试差异重新基于当前 main `9e456c458e20e2417fabc6244d5cd32302fb9c8e`建立分支 `gpt/u26-case-persistence-current-main-20261225`；只移植 `ci/snapshot.py`、快照 workflow、隔离测试与案例持久化说明，未携带旧父线历史。
- 保留当前 main 的 ERRORS/PROGRESS 内容；追加 U26 E-106 案例持久化记录。原 PR #62 历史精确代码/测试 Run `51579264133` / Job `159416941862`（53 tests）仅作历史证据，新分支仍需重新跑精确 HEAD CI。
- 状态：`branch_candidate`；runtime-data 尚无正式 `cases.jsonl` 可供生产回读，跨 workflow 生产闭环未验收。
- 不手工写生产 runtime-data，不改 U26 业务规则/阈值/候选箱/调度，不访问 U08 私有持仓。


## OPS-RECEIPT-001｜回执验收与独立任务并行推进调用口（2026-12-25 current-main candidate）

- 在U26快照候选分支上同时纳入既有PR #71 的独立回执工具、回归测试和学习规则，避免两个PR分别修改同一个 `.github/workflows/test-pre-layout.yml` 造成冲突。
- `ci/receipt_progress.py` 将 acceptance_met 严格要求为 boolean；回执验收后输出核验关闭/同步动作，未验收时记录缺口，并明确独立任务继续推进。
- workflow paths 同时登记 `ci/snapshot.py` / `tests/test_snapshot_stage.py` 与 `ci/receipt_progress.py` / `tests/test_receipt_progress.py`；由同一CI入口覆盖两个互不阻塞的基础设施测试。
- 状态：当前main追平分支候选；新HEAD须由Actions重新测试。PR #71旧分支仍为历史候选，不得单独合并其同路径旧workflow文件。


### OPS-RECEIPT-001候选首次CI失败与修复回执｜2026-12-25
- 首次合并测试Run `51690949372` / Job `159788968397`：60 tests，7 failures，全部集中在 `test_acceptance_must_be_a_json_boolean`，旧版 `ci/receipt_progress.py` 未拒绝字符串/数字/null/list/object。
- 根因：目标分支原有 `ci/receipt_progress.py` 已存在，初次迁移误按新增文件处理，导致旧文件未被覆盖；并非测试本身或U26快照代码失败。
- 已改为按现有文件Blob SHA更新为严格布尔实现（源Blob `916bc220a1ef24edb8bfb413d5c079bad78630b9`），并同步更新学习规则；新增 workflow 注释触发当前合并分支重新执行CI。
- 状态仍为 `branch_candidate`，待重新运行后的精确HEAD CI；失败Run保留，不删除、不覆盖历史。


### U26快照 + OPS-RECEIPT-001合并候选精确CI回执｜2026-12-25
- 修复迁移遗漏：严格布尔实现已写入既有 `ci/receipt_progress.py`，并回读确认；旧失败Run `51690949372` / Job `159788968397`保留为根因证据（60 tests / 7 failures）。
- 修复后精确HEAD `2f7361fce0a5b0206c4eda4ddf13466f59a6968f`：Run `51691083108` / Job `159789402749` SUCCESS，日志回读 `Ran 60 tests`，未出现FAILED。
- 当前仍是候选分支，缺独立Review与生产U26正式cases.jsonl跨workflow恢复回执；不把CI成功写成生产验收。



## 2026-12-25 10:38｜U26 cases.jsonl跨workflow恢复测试与回执接力字段

- 新增端到端隔离测试：从U26生产cases.jsonl经snapshot._stage进入临时runtime-data Git分支，再在全新工作目录调用snapshot.restore，断言同一case内容恢复；同时断言test/cases.jsonl与U08私有目录未进入恢复快照。
- 精确HEAD `8ccad20236950c916a5a47eded2502a11a50ebf5`：Run `51710692340` / Job `159853895106` SUCCESS，61 tests OK。
- 另将OPS-RECEIPT-001 dispatcher改为必须提供next_action；等待状态必须同时提供next_check与fallback_route，缺字段即拒绝生成计划。当前dispatcher/test代码提交为 `5e7ab6f99e0c94277c779af8e4743d3f5f0b24a7` / `b2f07c3654efe2c959b2560197ff7060610aa327`，随后修正测试输入的HEAD `9c670fb5fd9a4b482164b66f63595d679b0ac4b9` 正在触发CI；不得把前一条61/61回执当成此最新HEAD验证。
- dispatcher仍是无外部副作用的计划生成器；调用方/自动化需消费next_action并继续派发，不能把“CLI有输出”写成平台全局自动接力已接通。
- U26生产cases.jsonl跨workflow真实runtime-data恢复仍未验收；本次端到端为临时Git仓库测试，不手工写生产runtime-data。



## 2026-12-25 10:49｜U26生产案例文件物化与test隔离

- 复核发现U26在无新推荐案例时直接返回skipped，导致cases.jsonl从未创建；同时test模式此前复用同一cases.jsonl路径，存在测试污染生产案例文件的风险。
- 已修复：normal模式先确保 `data/units/u26_learning/cases.jsonl` 存在（即使当前0条新案例也会物化空文件）；test模式改写独立 `cases.test.jsonl`，不会触碰生产文件。
- snapshot白名单只包含生产cases.jsonl，不包含cases.test.jsonl；端到端测试确认下一工作目录恢复生产文件且排除test/U08目录。
- 精确HEAD `de07c10dbdc2c383ae06f480295e3ef20762b045`：Run `51712033161` / Job `159858218475` SUCCESS，65 tests OK。
- 边界：这证明候选代码和临时Git快照路径；生产runtime-data尚未自然生成并回读cases.jsonl，需等下一次真实U26运行/快照/下一workflow restore。未手工写生产runtime-data。



## 2026-12-25 10:51｜空cases.jsonl快照回归补齐

- 新增测试确认即使生产 `cases.jsonl` 是0字节，`snapshot._stage`仍会将其放入runtime-data快照，保证“无新案例”状态也可跨workflow保留。
- PR77精确HEAD `72784b681bfaaee22eec4aa390c25faadf2422e5`：Run `51712289999` / Job `159859057159` SUCCESS，66 tests OK。
- 生产cases.jsonl由U26 normal模式物化；test模式cases.test.jsonl不进入snapshot；真实runtime-data生产文件仍待下一次自然workflow回读。


---

## PR #77｜U26案例持久化与回执驱动已合并（2026-12-25）

- **合并凭证**：PR #77追平当前main后形成双亲提交 `b0fada58141de0e8885860d07902ee103535a41c`；Actions Run `51784604780` / Job `160091723886` SUCCESS，日志回读 `Ran 96 tests` / `OK`；GitHub回报mergeable=true。
- **main合并提交**：`9daf4b56eee4495f8809d3a8d62ad3cdfa94f493`，GitHub返回merged=true。
- **落地内容**：U26生产 `cases.jsonl` 纳入runtime-data快照；test模式隔离为 `cases.test.jsonl`；快照拒绝符号链接越界，继续排除U08私有目录；OPS-RECEIPT-001要求严格boolean、next_action以及等待态next_check/fallback_route。
- **验证边界**：96项CI覆盖代码与临时保存/恢复测试；真实生产runtime-data出现正式cases.jsonl并在下一workflow恢复，仍待自然运行回执。未手工写生产runtime-data。



---

## U13/U14资金事实与VWAP护栏当前main追平候选｜2026-12-25

- 从当前main `9e456c458e20e2417fabc6244d5cd32302fb9c8e`新建分支 `gpt/u13-u14-current-main-20261225`，迁移旧PR #63的U13/U14代码、测试、蓝图和数据源学习说明；不沿用旧父线。
- `core/sources.py`以P0护栏版本为基底，再追加东财日级资金流/新浪历史资金流/榜单适配器；保留顶层schema检查，避免覆盖P0修复。
- U13保留供应商估算资金口径与3/5/10/20日窗口时间校验；新浪盘中榜单单位/方法未验证，不混入历史窗口；缺日UNKNOWN不补0。
- U14逐股日K轮转补强不等于全市场历史横截面完整；分钟线、复权、ST/停复牌、完整universe和系统当时消费回执仍待补。
- 保留VWAP proxy_outlier护栏；单位假设未最终验证，不自动猜测修正。
- 旧#63 ERRORS中的E-56至E-59/E-107与当前E-55/E-56存在编号冲突；本分支不复制旧ERRORS，待Owner统一编号后再落账。详见 `docs/self_learning/2026-12-25-u13-u14-current-main-refresh.md`。
- 旧#63精确Run 51577189054 / Job 159410008785（75 tests）仅作历史证据；本分支尚待新HEAD CI。状态：`branch_candidate`。


### U13/U14当前main刷新精确CI回执｜2026-12-25
- 代码/测试HEAD：`5b0f2a6ca190d4fb34030b85a09c9a21dd68bf81`；Actions Run `51691642217` / Job `159791241585` SUCCESS，日志回读 `Ran 75 tests`，未出现FAILED，check-run head_sha精确匹配。
- 该测试覆盖U13资金事实/窗口、U14逐股日K、VWAP proxy_outlier、P0 sources schema guards和现有回放测试。
- 仍待独立Review与生产覆盖/供应商长期可用性验收；不把研究回补写成历史系统当时已消费。


---

## PR #78｜U13/U14资金事实与行情/VWAP护栏已合并（2026-12-25）

- **追平方式**：基于当时main `97c4c307d79c2c7831b3477ed6a3b618d19048c9`创建双亲merge commit，保留PR原HEAD `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11`历史；未强制推送。合并前比较确认PR分支相对main 0 behind。
- **最终HEAD**：`3e75ccf90d8db7a9033fd8e1e96fe61716fa6824`；Actions Run `51784810160` / Job `160092388989` SUCCESS，日志回读 `Ran 128 tests` / `OK`。
- **main合并提交**：`57c056cda7832fe6fb3a9f54957cc0026d727194`，GitHub返回merged=true。
- **业务边界**：U13为供应商分类估算，不是真实机构/主力账户净流；缺失交易日保持UNKNOWN。U14逐股日K轮转不等于全市场历史横截面完整；分钟线、复权、ST/停复牌和完整universe仍有缺口。VWAP异常值标记proxy_outlier，不猜测成交量单位。
- **生产边界**：CI通过不代表供应商长期可用、全市场覆盖或生产数据持续性已验收；不改策略评分/买卖决策/调度/Secret/通知/U08私有数据。



---

## G3事实身份/消费血缘当前main追平候选｜2026-12-25

- 从当前main `9e456c458e20e2417fabc6244d5cd32302fb9c8e`新建分支 `gpt/g3-fact-lineage-current-main-20261225`，移植旧#70的fact_id/fact_version、消费追踪、UnitBase回执和错误帧元数据；`ci/run_group.py`以P0 #76代码为基底，合并consumed_facts/error_type/error_frame字段。
- 保留ReplayContext as-of消费追踪；历史旧事实仅内存派生身份，不批量改写；回执不含事实payload/私有状态；观测缺口不升级中央门禁。
- 旧#70的精确Run 51583339740 / Job 159430558816（60 tests）仅作历史证据，新分支待精确HEAD CI。
- `docs/blueprint.md`与U13/U14候选#78存在同文件更新，先不覆盖，后续统一合并G3契约，避免并行文档丢失。
- 状态：`branch_candidate`；未合并、未生产验收。详见 `docs/self_learning/2026-12-25-g3-current-main-refresh.md`。


### G3事实身份/消费回执精确CI回执｜2026-12-25
- 代码/测试HEAD：`87ae96cdb76c0111391cb10bd0e9538d59a1c623`；Actions Run `51691876791` / Job `159792021157` SUCCESS，日志回读 `Ran 60 tests`，无FAILED，check-run head_sha精确匹配。
- 此CI覆盖fact_id/fact_version、重复读取去重、ReplayContext消费追踪、UnitBase/run_group回执、错误帧脱敏及P0 afterhours检查。
- 仍待独立Review、与U13/U14蓝图文档合并、生产facts/consumed_facts回执验证；不把分支CI等同生产血缘闭环。


---

## PR #79｜G3事实身份与消费血缘已合并（2026-12-25）

- **最终代码/测试HEAD**：`6ef522c4f8955ca4ffb453e62a564d5205cff4d4`；Actions Run `51784988500` / Job `160092969288` SUCCESS，日志回读 `Ran 139 tests` / `OK`。
- 最终PR分支HEAD `b32cfd6be58629a9b24914c354d6ba8b57dc0a97`相对前一代码/测试HEAD只增加PROGRESS与Issue #74审计文档；compare确认代码/测试文件未变化，故139项CI仍对应相同代码/测试Blob。
- PR #79在compare 0 behind且GitHub返回mergeable=true/clean后合并；main merge commit `460ad3807472bce374ba8ac04a8ac066a0bf00fd`。
- 落地：fact_id/fact_version稳定身份、单元实际消费事实引用、ReplayContext消费追踪、UnitBase/run_group回执透传、结构化error_type/error_frame；保留P0 afterhours验收和U27简报来源新鲜度字段。
- 边界：未批量改写旧facts；回执不含事实payload/私有状态；生产所有单元实际生成消费血缘回执仍需自然运行验证。

## PR #75｜Issue #74只读审计资料归档合并（2026-12-25）

- main merge commit：`9b5f76cfd6bc4e86d75e793510f10f6df7148934`。
- 保留两份历史审计报告：`docs/self_learning/2026-12-25-issue74-readonly-audit-and-parallel-repair.md`、`docs/self_learning/2026-12-25-readonly-runtime-recheck-and-governance-deepening.md`。
- 旧报告中的main SHA、PR状态、runtime-data和生产观察均按报告时间理解；不覆盖本进度表当前状态，不把历史审计冒充最新回执。


---

## 2026-12-25 20:22｜盘后真实行情 test-isolation 演练回执（非生产）

- **Run**：GitHub Actions `51784398273` / Job `160091053076`，workflow `temporary-intraday-live-observation`，event=schedule，Run SUCCESS。
- **代码归属核验**：事件head_sha为PR #76 merge `54c78a154a135ad7b135168c9a7794a649bb9eff`，但job实际checkout固定为 `gpt/p0-fact-lineage-20261222`，分支HEAD `3da7ff0232f31030d0d81514fb4f26e900fe0235`；不是当前main。按E-110隔离，不归因到当前main或PR #77–#79。
- **运行结果**：真实行情事实进入test隔离，日志显示无failed_units、missing_units或unexpected_units；U27生成当日测试简报并纳入15个公开单元输出；U13使用当日market_all事实，10/10分钟采集成功，25个watch项写入测试池。
- **重要限制**：U13 `vendor_flow.enabled=false`、`status=disabled_by_default`、`records=0`，本轮没有供应商资金流实测；仍以市场行为代理为主。U26本轮新增11个测试案例，全部pending；test模式不写生产cases.jsonl。U27输出显示U10来源不新鲜、U12不可用，故不能将简报覆盖等同所有上游信息完整。
- **隔离证明**：日志明确 `production_state_dbs=[]`、`production_shared_outputs=[]`、`test_shared_pool_exists=true`。运行成功只证明隔离演练链路，不证明main生产代码已运行、生产runtime-data已更新或跨workflow持久化闭环。
- **下一步**：保留E-110检查点；需先将临时观察workflow的checkout ref纳入受控更新流程，再对目标main SHA重复test隔离运行。未改schedule、cron、Secret或生产配置。


### 20:17预约复核回执｜自然afterhours schedule仍未观察到（2026-12-25）

- Automation `6b2e592d344c8191a2ff978f92898897`于 `2026-12-25T12:17:04Z`启动、`12:19:26Z`完成；回读结果检查北京时间19:55–20:30的 `xiaoyi-scheduled-run` 自然schedule，未发现该workflow的Run，状态 `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。没有对应Run，因此没有Jobs/Steps/Logs可判定。
- 20:22出现的Run `51784398273`属于另一个 `temporary-intraday-live-observation` workflow，且固定checkout旧隔离分支、全程mode=test；不能替代afterhours生产schedule。
- 20:37预约复核 `Automation_da14722562ec8191b967937b0e2d8eba` 当前仍active、尚无last_run/latest_result；待其真实回执到达后再核验。等待期间不阻塞其他独立工作。

---

## 2026-12-25 20:44｜全框架复核与中央治理推进构想（小艺Work，只读分析）

- **复核基准**：`xiaoyi-astock@main 29c4238e15`，`runtime-data 930048a9`，`ai-cloud-workstation@main 5e66e58e51`。
- **结论**：业务骨架符合蓝图（单元独立/共享事实池/无中央门禁/U08 隔离/不下单）；主要缺口在“可验证性”——调度丢失（E-54）、完成验收只看回执不看新鲜输出（E-56/D2）、回执只留当日（N3）、U27 陈旧输入无标注（N2）、事实血缘未在生产回执回读。
- **今日端到端断点**：12-25 premarket/auction/close/intraday/daily/prelayout 回执齐全，但 **afterhours 组未观察到自然 schedule、无当日 `daily_brief_2026-12-25.md`**（watchdog 补跑窗口判断偏早，15:10 组未被覆盖）。
- **中央调控/治理方向**：继续按 Issue #68 的 G1–G4 做**只读协调观测层**（manifest / 回执账本 / 事实血缘与新鲜度 / 学习变更通知视图），不做中央门禁、不做中央评分、不做交易决策；推进顺序 #73 → #62 → #63 → #70 → #69 → #64/#65/#66 → #67。
- **点对点/端到端不符合清单**：afterhours 断裂、回执保留窗口、E-110 隔离 workflow 固定旧分支、U27 陈旧输入、完成判定缺新鲜 output、血缘/案例生产回读、PR 旧父线堆积、状态分层混写、U13 vendor_flow disabled、时区口径。
- **需 Owner 决策**：① 是否授权外部 cron 调 workflow_dispatch 以根治 E-54；② 私有仓额度处置（Billing/重置/self-hosted runner）。
- **详细文档**：`docs/self_learning/2026-12-25-full-framework-review-and-central-governance-plan.md`。
- **执行项**：代码/合并/PR 收敛任务已挂主仓任务看板（ai-cloud-workstation Issues）。
- 本次未修改任何代码、workflow、cron、Secret 或配置。


### 2026-12-25 20:40 +08 隔离运行最终回读

- 20:32–20:36期间仍运行的三个隔离schedule现均已完成：Run `51785618099` / Job `160094941172`、Run `51786011089` / Job `160096178477`、Run `51786104717` / Job `160096480237`全部SUCCESS。
- 三个Job均实际checkout `gpt/p0-fact-lineage-20261222` / SHA `3da7ff0232f31030d0d81514fb4f26e900fe0235`，均为`mode=test`，恢复2026-12-25 market_all快照5584 symbols；U14/U22/U23/U26/U27均success。
- U26每轮处理11个案例且全部pending。`written.total=0`统计的是UnitStore新增事件，不是cases.jsonl行数。根因是首次raw输入先插入raw，随后又尝试插入相同唯一键，导致首次插入成功但返回None；最小修复及回归测试见PR #85。
- 这三轮是隔离测试成功证据，不是afterhours生产workflow自然触发或U26生产案例跨workflow持久化证据。生产持久化仍待自然生产回执；不得用该缺口阻塞其他独立开发任务。


## 2026-12-25 原始发现箱回执计数修正（PR #85）

- 首次业务发现本身处于`raw`箱时，旧逻辑会先插入raw，再重复插入同一唯一键；数据库实际保留首次事件，但函数返回第二次插入的None，导致`written.total`少计。
- 最小修复为首次raw写入后直接返回事件ID；重复raw仍不重复写入。新增两项回归测试，覆盖首次写入计数和重复抑制。
- 不改评分、策略、生产调度、runtime-data或U08私有数据。验证状态以PR #85精确HEAD的Actions回执为准。


### 2026-12-25｜E-103不支持运行模式防护候选（PR #87）精确HEAD CI回执纠偏
- PR #87当前main父线HEAD `cd1ee16a81aed5f3e361345341d59d8d9ceab35d`；Actions Run `51790831273` / Job `160111557667`，event=push且run关联PR #87，实际checkout SHA一致。
- Job全部步骤SUCCESS，日志确认143/143 tests OK；新增unsupported mode拒绝负例及normal/test正例均执行通过。
- 状态：IMPLEMENTED / EXACT_HEAD_CI_PASS / OPEN_NOT_MERGED / WAITING_INDEPENDENT_REVIEW；#80保留历史，不带入其AGENTS.md删除与文档回退。生产运行和部署未发生。


## 2026-12-25｜全局运行门禁二次审计与闭市测试修复候选
- 审计基准main bba3062465d80ae52e9c2b90e598ab2eaf7146d3；复核AGENTS、PROGRESS、ERRORS、蓝图、架构、部署、安全、workflow、registry、28单元、core运行层、CLI和测试。
- GATE-001：run_group原先非交易日无条件拦截normal/test；现候选修复为仅normal受交易日保护，test闭市可运行；新增两项回归。
- GATE-002未知mode风险已有PR #93/E-103候选，不重复造轮；GATE-003 force语义、GATE-004自然schedule回执、GATE-005回归矩阵、GATE-006文档状态漂移登记于docs/self_learning/2026-12-25-full-gate-audit-and-repair.md。
- 当前分支候选，未合并；待精确HEAD CI。未改生产cron/Secret/外部触发器/策略阈值，未触碰U08。


### PR #97 精确代码/测试HEAD回执
- 代码/测试HEAD b8673901174057a33d2e2cc6d846b167032f559b；GitHub Actions Run 51802518095，Job 160148775759，event=pull_request，unit-tests job及所有可见steps均SUCCESS。
- workflow执行python -m unittest discover -s tests -v；Run/Job元数据未返回测试数量明细，因此只记录job success，不编造测试总数。
- CI仅证明该PR精确HEAD的隔离单元/回放测试通过，不证明自然schedule、生产数据或afterhours运行成功；PR #97仍Open/未合并。


- GATE-007：两个临时盘中真实行情观察workflow固定checkout旧分支，已有PR #96提出按github.ref_name检出当前代码；本轮不重复实现。
- GATE-008：scheduled-run.yml原watchdog注释错误宣称对GitHub schedule整体丢失免疫；已更正为仅降低单个事件丢失风险，不改cron。
- GATE-009：workflow_dispatch的mode=test此前仍无条件restore/save runtime-data并提交reports；因snapshot.save会写runtime-data、U27测试简报写入reports，可能污染生产中转/报告。候选修复为test dispatch跳过restore/save/report commit，新增三项静态回归。


### 2026-12-25 PR #97 最新验证回执
- 最终代码/测试/工作流HEAD：15a85455b795b74f2533d64fb348279c1212806a。
- Actions Run 51803421903 / Job 160151680235，event=pull_request，unit-tests SUCCESS；checkout、历史证据staging、unittest discover步骤均SUCCESS。
- 此后仅同步本段进度文字，不改代码/测试/工作流；若后续再改上述文件，必须重新绑定新HEAD验证。
- PR #97 Open、未合并；CI通过不代表生产schedule/真实行情/afterhours验收通过。


- GATE-003已在PR #97追加修复候选：拒绝normal + --force组合，force仅允许test；在创建运行目录前报错，避免调试参数绕过生产交易日/时段保护。新增回归测试，待新HEAD CI。


### 2026-12-25 GATE-001/003/009最终代码与测试回执
- 代码/测试/工作流HEAD dcf1d2075af34ec9d6db210226746bec95e63b77；Actions Run 51803967585 / Job 160153384347，event=pull_request，unit-tests SUCCESS，所有可见steps SUCCESS。
- 覆盖改动：非交易日test继续执行；normal闭市仍保护；normal+force在ensure_dirs前拒绝；workflow_dispatch test跳过runtime-data restore/save与main报告提交；watchdog注释纠正同平台残余风险。
- unittest discover执行成功；API未暴露测试数量，故不编造总数。
- PR #97仍Open/未合并；本回执只证明该HEAD的自动测试，不证明生产自然schedule、真实行情或afterhours成功。


### 文档同步与审计边界更新
- docs/deployment.md已同步normal/test/force语义：test闭市可运行，test dispatch跳过生产runtime-data restore/save与reports提交，normal+force拒绝；生产cron与Runner未改。
- 本轮已逐份回读全部7个workflow文件；静态workflow入口/checkout/mode/权限核对已完成。仍待动态cron路由边界测试、28单元所有缺事实降级路径逐项负例、生产自然schedule回执。


- GATE-010：确认U17仅在竞价窗口运行属于合理单元专属业务边界，不是全局门禁；闭市test组中可返回本单元skipped，不得阻断其他单元。新增不调用实时行情的闭市局部skip回归测试。


### 2026-12-25 GATE-010补充测试精确HEAD回执
- 代码/测试/工作流HEAD 160f766a1558ae4633f0f18cddc610ee9c653a55；Actions Run 51804828197 / Job 160156144851，event=pull_request，unit-tests SUCCESS，所有可见steps SUCCESS。
- 新增U17闭市局部skip边界测试，确认它不调用实时行情；U17仍按业务职责只在竞价窗口运行，闭市skip不阻断其他单元。
- 该回执仅证明隔离单元/回放测试通过，不证明生产自然schedule或真实行情生产运行成功；PR #97仍Open/未合并。


---

## 2026-12-25｜28单元闭市/缺数据静态复核矩阵（GATE-005推进）

- 已逐个读取registry与27个公开单元实现，U08仅核对公共Runner排除规则，不访问私有代码状态/持仓数据。
- 28个registry条目中，27个公开单元由GROUPS[all]覆盖，U08被PRIVATE_NEVER_CI排除；公开单元`expected_phases=None`，无全局时段门禁。U17只在自身业务函数中保留竞价窗口skip。
- market_all缺失时，依赖该事实的U01–U07/U09/U12/U16/U18–U21/U28在本单元返回insufficient_data；U13/U14/U15按自身源状态返回insufficient_data/partial；U22缺事实索引时insufficient_data；U23–U27分别按输出/历史/案例缺失局部skipped或coverage处理。缺数据不向全局传播。
- `run_group.run_units`逐个运行并捕获构造/执行/关闭异常，失败回执不阻断同组后续单元。
- 静态矩阵：`docs/self_learning/2026-12-25-closed-market-28-unit-matrix.md`。动态闭市全量27单元mode=test、节假日/数据陈旧组合和自然schedule仍待真实回执；不得把静态审查写成动态测试通过。


## 2026-12-26｜闭市测试放行修复已合入main

- **已合并**：PR #97，squash merge commit `64438501f4ab244f559fd6c1fe3a7e756a29c1aa`；父提交为原main `cedb956882df00c804315010747bc35c149584c4`。
- **当前规则**：非交易日仅阻止 `mode=normal` 生产运行；`mode=test` 在周末/节假日可直接启动，不要求实时行情，也不要求 `--force`。测试可使用历史/缓存/模拟数据并按既有数据口径标注。
- **生产保护**：`normal` 闭市仍受保护；`normal + --force` 在目录/单元启动前拒绝；test dispatch不恢复/保存生产runtime-data、不提交生产主报告。
- **精确验证**：PR代码/测试/工作流HEAD `160f766a1558ae4633f0f18cddc610ee9c653a55` 对应Run `51804828197` / Job `160156144851`成功；三项闭市/force回归及test dispatch副作用隔离均通过。另一个精确HEAD `dcf1d2075af34ec9d6db210226746bec95e63b77`的Run `51803967585` / Job `160153384347`为147 tests / OK。PR最终head后续仅有文档提交。
- **证据边界**：PR已合入main；PR合并前CI成功，但合并提交 `6443850`本身尚无独立push CI回执。尚未证明真实生产schedule或真实行情生产运行，不能将测试通过等同生产回执。
- **后续并行**：PR #93未知mode保护需追平main后重验；PR #101 afterhours来源新鲜度处理单独修复，不得阻塞闭市test运行。


## 2026-12-26｜运行模式白名单保护合入main（PR #102）
- PR #102已squash合并，merge commit `b3e939c795e0b93d0a6071a1bda04e2f8d08f0f0`。
- main基线 `b857a54f2ab6567251de5477846213eae6a062a7` 上的UnitBase现只接受normal/test；research/unknown/shadow等在unit_dir、SQLite和lock创建前拒绝。
- 精确PR HEAD `edd3fc8badb833d8812e03446e6f754e7c5ec721`，Run `51813088913` / Job `160182402395` SUCCESS，日志 `Ran 150 tests` / OK；新增两项模式正负例通过。
- 该修复不增加闭市/实时行情门禁；test仍可闭市运行。PR #93为同一E-103旧父线候选，后续标记为被PR #102替代。
- 合并后main提交尚待push workflow独立回执；本次无生产运行、无cron/Secret/Runner/策略变更。


## 2026-12-26｜afterhours完成判定轻量修复候选（PR #101）
- 已补充 `quality_summary` 类型防护：非dict不再触发AttributeError向watchdog外层传播；新增malformed list回归，保持afterhours判定返回不完成。
- 最新分支HEAD `5ae81c2cf33439847de80aec2fc0035df271b863`，Run `51813142139` / Job `160182572511` SUCCESS，日志 `Ran 157 tests` / OK。
- 业务口径：同日market_all可用事实和当日交付输出完成后，来源partial/stale/unknown作为质量提示，不要求所有来源完美才停止重复补跑；缺少market_all、输出缺失/错日、receipt与output run_id不匹配仍不完成。
- 当前PR #101仍Draft、mergeable=false，base仍为旧main `cedb956...`；尚未合入。下一步先在最新main上做最小整合/精确CI，不让该项阻塞闭市test。


## 2026-12-26｜闭市测试与afterhours轻量门禁连续修复已合入main

- **PR #97**：闭市 `mode=test` 放行；normal闭市保护、normal+force前置拒绝、test dispatch生产副作用隔离。merge `64438501f4ab244f559fd6c1fe3a7e756a29c1aa`。
- **PR #102**：UnitBase仅接受normal/test，未知模式在创建目录/SQLite/lock前拒绝。精确HEAD `edd3fc8badb833d8812e03446e6f754e7c5ec721` Run `51813088913` / Job `160182402395`，150 tests OK；merge `b3e939c795e0b93d0a6071a1bda04e2f8d08f0f0`。
- **PR #103**：afterhours完成判定轻量化；当日可用market_all仍必需，partial可用事实可完成并提示质量；partial消费者、明确标注的stale/unknown来源不再导致无限重试；缺失/错日事实或输出、run_id不匹配、错误标fresh、坏quality_summary仍不完成。U27已修正已知旧日期优先标stale。
- PR #103精确HEAD `8b0f8a0f9d943263b075062eaeac22057c7e09ae` Run `51813529482` / Job `160183811270`，日志确认160 tests / OK；squash merge `1a7f7233de20aa7ea6a4f15c4a7a7c1098f57423`。
- 旧PR #93由#102替代并关闭；旧PR #101由#103替代并关闭。PR #96实时行情test隔离烟测入口仍是独立候选，旧基线落后，尚未合入/未执行本轮全量实盘观察。
- **证据边界**：本轮完成闭市测试CI与afterhours判定修复，不代表真实生产afterhours自然schedule已触发，也不代表生产实时行情已验收。未改cron/Secret/Runner权限/策略参数，未访问U08私有数据。


## 2026-12-26｜统一时间入口与三方面独立执行（本PR候选）
- 复核基准main：`d01a8ac5d6ba56bd3319ee3833c2309d043a68cb`；复用PR #2的本地年度日历/时段/override设计，不合并PR #2的其他无关变更。
- 新增统一 `core.clock.market_context()`，底层复用 `core.calendar`；修正带时区datetime先转Asia/Shanghai再取日期，避免UTC跨日错判。
- 新增2027交易日历：上交所、北交所使用2026-12-23官方公告直链；深交所文号深证会〔2026〕492号及休市日期已由证券时报转载内容交叉核对，深交所官方详情页本轮尚未单独解析。日历含243个交易日、18个工作日节假日，无重复日期、无周末交易日、无休市日误列为交易日。
- 新增 `is_market_notification_window()` 查询接口，非交易日、午休、盘前/盘后返回false；当前main的U27仍只生成简报、不主动外发，未启用通知。
- 新增U15周末 `global_collect` 组（周六/周日北京时间08:00），周末快照存入U15自己的SQLite，下一交易日盘前随U15输出并由U27展示；当前采集内容仅为海外主要指数快照。
- 新增独立交易所公告轮询工作流（每30分钟尽力触发），只记录公告候选，不自动应用到日历/override、不发通知、不成为任何单元门禁。
- 精确HEAD `33493f0b9048fd459ccc4f7d36ff9e9263f95303`；Actions Run `51816672899` / Job `160193874683` SUCCESS，完整运行182 tests / OK。首轮CI在旧测试patch入口与calendar兼容API处失败，已按旧调用契约修复并重跑通过。
- PR #104已创建，当前open/未合并；生产周末schedule与公告监测workflow在合并前尚未生效。


### PR #104 最新精确HEAD回执（2026-12-26）
- 最新代码/文档/测试HEAD：`c3ee56e58a8d773d6a951e24a67460c4226b5d0b`。
- GitHub Actions Run `51816797607` / Job `160194263081`：SUCCESS，`Ran 184 tests` / `OK`。
- 新增验证：09:25–09:30竞价间隔、14:57收盘竞价、15:00后通知静默，以及UTC跨日转换为北京时间后仍使用正确交易日。
- PR #104仍未合并；日历公告监测和周末U15生产调度只有合并后才会生效。


### PR #104｜U15离市快照生命周期修复与最新验证（2026-12-26）

- 发现并修复：日历未知不能被U15误标成休市；周末快照只在其后的第一个A股交易日展示，之后不重复进入U27简报，历史仍保留在U15私有SQLite。
- 同步更新 AGENTS.md 与 ERRORS.md（E-115），并扩展 test-pre-layout.yml 的路径过滤，使U15、市场日历监测和相关测试变更会触发完整单测。
- 精确代码/测试HEAD：`ba8cc0174a07807fc2c8ba703a8893ff75bac553`；Actions Run `51817071158` / Job `160195145183` SUCCESS，`Ran 187 tests` / `OK`。
- 后续仅有错误档案编号/回执同步提交；代码与测试内容未再变化。该条目记录当时PR #104尚未合并的阶段状态；后续已合并，见本文末尾回执。


### PR #104｜未知日历不触发全局闭市保护（2026-12-26）

- 统一门禁改为仅当 `trade_day_status is False`（明确休市）才保护交易组normal运行；`None`（日历未知）不作为全局闭市事实，各单元继续按自己的数据/时段职责处理。`global_collect`仍是独立外部市场采集组。
- 新增正常模式下unknown calendar仍能进入daily分组的回归测试；首轮失败是测试把daily组错误写成仅U03，实际分组正常包含5个单元，已修正为按完整GROUPS清单断言。
- 精确代码/测试HEAD：`247b9f56500d374f36a2ce913d61ab40c1a7d8bc`；Run `51817244631` / Job `160195705149` SUCCESS，188 tests / OK。
- 后续提交仅为错误档案、进度及文档同步；该条目记录当时PR #104尚未合并的阶段状态；后续已合并，见本文末尾回执。


### PR #104｜2027日历来源交叉核对与最新全量验证（2026-12-26）

- 2027日历来源字段已补齐：SSE/BSE官方公告链接；SZSE公告文号与日期通过证券时报转载交叉核对，官网详情页仍未独立解析，保持明确来源限制。
- 机器核对日历数据：243个交易日、18个工作日节假日；0重复日期、0周末交易日、0个workday_closed日期误入trading_days。
- 最新精确代码/测试/日历HEAD：`21916d0fae0d44d13ab72b3db58c7aff3223c96e`；Actions Run `51817350812` / Job `160196035002` SUCCESS，188 tests / OK。
- 该条目记录当时PR #104尚未合并的阶段状态；后续已合并，见本文末尾回执。


## 2026-12-26｜PR #104 已合并并回读验证
- PR #104 已合并至main，merge commit：`918bfff35f4e942ac54b4b72c2cd5100e1326909`；合并后文档同步回读HEAD：`98dd383a5729c5eeb4f0851448eba9d24f8a5c3c`。
- 最终功能/数据HEAD `21916d0fae0d44d13ab72b3db58c7aff3223c96e`，Run `51817350812` / Job `160196035002` SUCCESS，188 tests / OK；合并前最新PR HEAD `df2fade8caf956ef797a5392a5726511bc1ec6a5` 的Run `51817460325` / Job `160196384187` SUCCESS，188 tests / OK。
- 已回读main确认：统一时间接口、U15周末global_collect、公告监测workflow、2027日历和unknown不触发全局闭市保护均已进入main。
- 周末U15 cron与30分钟公告监测已进入默认分支；首次生产schedule/monitor运行回执尚待实际触发，不把配置存在等同运行成功。


## 2026-12-26｜U27陈旧/未知来源分区修复已合入main（PR #105）
- PR #105已squash合并，merge commit `0faaca7319400d21ffa2e3a41d4fdad78d21396d`；main当前功能HEAD以GitHub回读为准。
- 代码/测试：`units/u27_display.py`增加事实日期回退顺序 `payload.fact_date → payload.fact_ref.data_date → payload.data_date`；已知过期事实优先判定stale，即使published_at/data_date/run_id其他字段UNKNOWN，也不把已知过期伪装成unknown/fresh。
- 展示：当日有效来源与陈旧/未知来源分区；保留原始来源结论，不删来源、不改评分/阈值/推荐结论；coverage增加fresh/stale/unknown单元计数。
- 回归验证：PR HEAD `34f2a6531a233c729dba6a4ab16ebe46433b8963` 对应Run `51818493691` / Job `160199707120` SUCCESS，`Ran 190 tests` / OK；两项U27新回归均实际执行通过。
- 旧PR #90已关闭为duplicate，保留历史；其代码/测试旧版本不再重复认领。PR #105的刷新版本已合入main。
- 边界：U27仍只生成简报；PR #67真实外发候选保持default-off，未配置Secret、未启用渠道。非交易时间静默规则未被本次改动放宽。


## 2026-12-26｜U26同轮重复案例key修复已合入main（PR #108）
- 原PR #98旧父线相对当前main diverged（22 commits behind），不直接合并；本轮只移植最小U26代码/测试差异，基于main `4e0e286c81bccdcb5b7ac672b59af67d843b0bf5`新建PR #108。
- 修复：历史持久化集合`done`保持不变，增加本轮`seen=set(done)`；每次接收新案例后立即`seen.add(key)`，防止同一unit/symbol/data_date在多个history events中重复写入。
- 回归：同一symbol/date在两个history events出现，断言JSONL仅一行、new_cases=1、library_total=1、raw finding=1；test/production案例文件隔离不变。
- workflow path filter增加U26代码与测试文件，确保修改触发单测；没有修改生产调度。
- 精确PR HEAD `eb90fa32b2fa42f4576d85295a03544e7d5a7518` 对应Run `51819071530` / Job `160201518054` SUCCESS，`Ran 191 tests` / OK，新回归实际执行通过。
- 合并：PR #108 squash merge `3c5bcab681ed92ad4164d2e86a2c66d5ee2b689f`；旧PR #98已duplicate关闭。生产已有4条重复历史行不在本轮清理范围；只阻止新增重复。下一次normal U26运行仍待观察。


## 2026-12-26｜Runner单元失败隔离专项回归已合入main（PR #112）
- 复核现有`ci.run_group.run_units`逐单元异常隔离实现已在main；旧PR #99仅新增专项回归测试，不重复修改Runner产品代码。
- 新测试覆盖：insufficient_data本地返回、构造异常、close异常、未注册单元；四种情况均断言后续单元继续执行。
- 本轮以main `3c5bcab681ed92ad4164d2e86a2c66d5ee2b689f`为父线刷新，增加测试工作流路径触发；不改生产调度、Runner、业务单元、策略或数据。
- 精确PR HEAD `ae8e8abbcb1c82e98fefd5843a72fe5efbddb6db` 对应Run `51819382704` / Job `160202504350` SUCCESS，195 tests / OK；PR #112 squash merge `9f75404fd7400184a22222dd63ce7e0123ca9467`。旧PR #99已duplicate关闭。只补回归，不改Runner实现或生产调度。


## 2026-12-26｜U26去重与Runner隔离两条独立修复线合入
- U26 PR #108 merge `3c5bcab681ed92ad4164d2e86a2c66d5ee2b689f`；功能/测试HEAD `eb90fa32b2fa42f4576d85295a03544e7d5a7518`，Run `51819071530` / Job `160201518054`，191 tests / OK。
- Runner回归PR #112 merge `9f75404fd7400184a22222dd63ce7e0123ca9467`；功能/测试HEAD `ae8e8abbcb1c82e98fefd5843a72fe5efbddb6db`，Run `51819382704` / Job `160202504350`，195 tests / OK。
- 旧PR #98/#99分别关闭为duplicate；没有删除历史记录。U26现有生产重复案例不回写清理，等待下一次normal运行验证新增重复已停止。
- Runner测试只验证逐单元失败隔离契约，不声称27个单元生产全量烟测已经完成。


## 2026-12-26｜全小艺模式多线并行复核快照
- 本次复核基线main：`a6ce189899a508691faf309bfcbce2e216a9f53b`；执行前已回读AGENTS、PROGRESS、ERRORS、蓝图、跨仓库架构、部署、开放PR、Actions与canonical claim ledger。
- 已合入并验证：PR #104时间/日历/周末采集；PR #105 U27 stale分区；PR #108 U26同轮去重；PR #112 Runner逐单元失败隔离回归。详细SHA/Run/Job/测试数见`docs/self_learning/2026-12-26-current-main-parallel-workstream-ledger.md`。
- 旧PR #90/#98/#99/#109分别由刷新版本替代并duplicate关闭；避免同一任务多个分支重复改。
- 当前待处理：G1/G2 PR #110（需非阻塞观察+刷新main）；watchdog/live-test #89/#96（共享入口合并审查，#96隔离路径需修正）；public-pool递归净化已由PR #115合入；U23-U25已由PR #114合入；notification #67（发送时段保护缺失，default-off）；15:45 cron候选#89/#111未经用户明确批准不得合并。
- 继续保持：不新增中央业务门禁；闭市test不要求实时行情；未知日历不全局锁；单元独立；U08私有数据排除；不擅改生产cron/Secret/Runner权限/策略。


## 2026-12-26｜U23-U25多阶段复盘/评估已合入main（PR #114）
- 从旧PR #95只移植U23/U24/U25及专项测试；PR #95自身文件仅含U23-U25与测试，曾合入PR #94分支但未进入main。PR #94自身仅含public_boxes helper和测试，未接入publish；现由PR #115替代。U24复用main现有U14历史K线事实接口。
- U23按recommend/candidate/watch/pending生命周期箱统计策略单元、U09 T候选、U28研究观察；U19确认/存疑按published_at最新记录计算；U12风险重叠只提示，不覆盖其他单元结论。
- U24按pick_date对齐U14公共日K事实，评估3/5/10/20/60交易日收益/回撤/相对指数；明确标注public_history_reconstruction，不伪装成当时系统已知；缺事实/历史窗口不足保持pending/unavailable。
- U25按月汇总规则版本、U19复核与U24成熟案例；样本不足只标accumulating，不自动调权、不修改策略。
- 新增乱序U19回归，确保published_at较旧的confirmed不会覆盖较新的doubted；U23前序日基线按data_date/published_at取最大记录。
- 合并：PR #114 squash merge `1777fd78a565d1d2b9c95dfa98ebc8154b29cfef`；精确功能HEAD `ef3372f856fb7e7d563d046ea40f8dc835e2b517`，Run `51820808272` / Job `160207079493` SUCCESS，201 tests / OK。生产回读、真实市场历史事实覆盖率与跨workflow持久化仍待验收。


## 2026-12-26｜U23-U25复盘层合入回执同步
- PR #114已合并，merge `1777fd78a565d1d2b9c95dfa98ebc8154b29cfef`。
- 精确功能HEAD `ef3372f856fb7e7d563d046ea40f8dc835e2b517`，Run `51820808272` / Job `160207079493` SUCCESS，201 tests / OK。
- 仅完成代码/测试层；U23真实normal回读、U24真实U14历史K线覆盖率、U25跨月成熟样本仍待运行证据；不自动调权，不构成中央门禁。


## 2026-12-26｜公共共享池lifecycle box真实发布路径递归净化已合入main（PR #115）
- 旧PR #94只新增`public_boxes()` helper，未接入`core.unit.UnitBase.run()`实际调用的`core.pool.publish()`；此前测试只测helper，不能证明latest/events写盘已净化。
- PR #115已刷新到最新main `a73662a9203a57a8eaf1cb517843c8038db88104`，在canonical publish边界调用`safe_public_payload()`。
- `recommend/candidate/watch/pending`四类生命周期箱按字段/嵌套白名单过滤；非box公共摘要也按递归键白名单过滤；未知顶层字段/嵌套对象不写入；保留U23-U25复盘字段、U28的discovery_path/recommendation_scope。
- U08 Position-T明确禁止写入shared_pool，但不影响U08自身运行/私有SQLite；NaN/Infinity拒绝，JSON序列化使用`allow_nan=False`。
- 新增端到端测试：真实调用pool.publish后回读latest.json/events.jsonl；并覆盖嵌套private_position/token/raw_payload、U08排除、U23-U25字段保留、NaN/Infinity。
- 验证：功能/测试HEAD `e38a19159d4138c65b90dd73078a412327963791`，Run `51822756648` / Job `160213292244` SUCCESS，208 tests / OK；之后仅同步文档。PR #115待合并；PR #94旧helper-only分支与PR #116已关闭刷新分支不作为合并候选。


## 2026-12-26｜公共共享池发布净化合入回执
- PR #115已合并main：`cdb30804e736980d880ec0965a7b033d80d5a39b`。
- 功能/测试HEAD `e38a19159d4138c65b90dd73078a412327963791`，Run `51822756648` / Job `160213292244` SUCCESS，208 tests / OK；后续只同步文档。
- 旧PR #94 helper-only分支已关闭superseded；PR #116已关闭，不再推进。U23-U25复盘字段、U28发现元数据经端到端测试确认保留。
- 本次只改变共享池发布净化，不改变策略/评分/单元调度/生产cron/通知/Secret/Runner权限；U08共享池发布明确拒绝，U08自身运行不受影响。


## 2026-12-26｜N3跨日CI回执保留与watchdog分组窗口回归已合入main（override-aware）
- 原snapshot._stage仅把当天ci_*.json写入runtime-data，跨天审计回执会丢失。候选改为保留最近14个A股交易日及其间周末/节假日的normal-mode回执；按calendar.status()逐日判定，尊重人工override。
- 若任一日期交易日状态unknown、年度日历缺失，或工作日被判休市但不在workday_closed且无override解释，则保守回退30个自然日，避免错误提前剪枝。
- 显式排除test/replay回执、符号链接和路径越界文件；U08私有目录排除规则不变。
- 新增回归：14交易日+周末保留、过期回执剪枝、test/replay与symlink拒绝、calendar override force_open、unknown calendar及unexplained weekday fallback。
- 另新增watchdog现有分组窗口边界测试：afterhours 15:10、weekly周五15:40、monthly每月1日15:50；已完成afterhours不重复补跑。此项锁定既有窗口，不改cron、不改生产schedule。
- 前一版HEAD 42934c30的211 tests通过，但未覆盖calendar override；override-aware代码/测试HEAD `e378aa0c1ad3d2030c4919a9ce6b5b3d82c16b0a`，Run `51823848233` / Job `160216779112` SUCCESS，217 tests / OK。已由PR #118合并main（merge `9fe93d02fa8c2c34e2ad773f29f2f5aa7766befd`）；PR #117旧候选已关闭；PR #118为实际合并PR。自然runtime-data跨日保留回读待下一个自然save/restore周期验证。


## 2026-12-26｜G1/G2只读治理观测与跨日回执账本已合入main（非阻断）
- G1从registry、GROUPS、SCHEDULE_MAP、workflow、snapshot白名单和文档派生只读manifest并检查一致性；所有审计步骤continue-on-error，告警不阻断任何单元。
- G2治理摘要读取runtime-data中最近14个A股交易日的normal-mode回执及期间周末/节假日回执，输出统一状态、按日/分组统计、错误类别、错误帧和recurrence_key；每个workflow artifact是该滚动窗口的只读快照。
- 公开runtime-data快照在写入前净化CI回执：保留watchdog必需的group/mode/status/time、unit/run_id、coverage、consumed_fact_ids、error_present/type/frame；删除原始error/cleanup_error正文、绝对路径、任意嵌套payload和U08记录。scheduled-run artifact仅上传治理摘要，不上传raw ci_*.json。
- U08私有持仓不进入manifest、receipt ledger或runtime-data；U26仅输出案例成熟度计数，不导出案例正文；U27 outbox保持default-off。
- scheduled-run治理观察与test workflow manifest audit均为continue-on-error；不增加cron、不改变生产schedule、不发送通知。
- 功能/测试HEAD `eba10d975498c54f98a4a8c686f904005e0db26e`：Run `51826455677` / Job `160225050842` SUCCESS，243 tests / OK；重复Run `51826484457` / Job `160225142573`同样SUCCESS，243 tests / OK。manifest回执：28 units、0 errors、19 warnings（兼容/别名提示，不是阻断项）。自然生产runtime-data save/restore回读待下个周期验证；既有runtime-data分支历史未做破坏性改写，未来自然save将写入净化快照。


## 2026-12-26｜最新全框架实时状态快照（PR #132 PROGRESS唯一写入owner）

本次回读main精确基线：`f483972cfb245479c52f57bbfd94934cf91f61f8`。以下是候选状态，不将CI成功等同main已合入或生产已运行。

| 责任线 | 当前候选 | 精确验证 | 当前状态/依赖 |
|---|---|---|---|
| 日历公告入口 | #121 `836c0eeb616305ec12a74990197265446e15709a` | PR Run `51928546538`：244 tests / OK | base main；Open未合并；自然公告源观察待交易日 |
| U14 ticktime诊断 | #129 `0853a6e1d194cb5a128ea681335c0375cc9b8911` | Run `51929236326`：245 tests / OK | main ahead12/behind0；只诊断原始ticktime，不推断源日期；Open未合并 |
| Watchdog | #125 `01cd1e9a5cccad3ed118c28897d021e0a2713b03` | 精确HEAD PR Run `51935082778` / Push Run `51935077339`：273 tests / OK | base main；main...HEAD ahead62/behind0；U14损坏coverage及JSON根节点隔离已修复；Open未合并，生产未验证 |
| D7写入血缘 | #139 `a31b579dbdae6981e2549ef757d8a976ad5ede02` | PR Run `51936043986` / Push Run `51936038086`：专项7+6、全仓278 tests / OK | base #125 `01cd1e9...`；ahead8/behind0；Watchdog坏回执隔离与facts写入血缘共存 |
| 同秒事实快照 | #142 `68c5493146dbb5b763742c7681202cae59d1894e` | PR Run `51936170995`：专项8+6、全仓279 tests / OK | base #139 `a31b579...`；ahead3/behind0；Draft/Open |
| G3/G4 | #123 `47e666c15e9a8f603838e10ea7a9aad6c297d44d` | PR Run `51936232265` / Push Run `51936226321`：294 tests / OK | base #139 `a31b579...`；ahead4/behind0；只读治理摘要 |
| U15/U16全球情报 | #124 `aeac1d455abdecfc7f3c1c06b6f33a5b2c87bb23` | PR Run `51936752872` / Push Run `51936747807`：309 tests / OK | base #123 `47e666c...`；ahead9/behind0；U15/U16与U27展示安全渲染已整合 |
| U26生命周期 | #137 `609214893e21d982400fc816a57f975cd6cea936` | PR Run `51931766066`：269 tests / OK | base main当前HEAD；ahead1/behind0；#140前置；Draft/Open |
| U23-U25消费 | #140 `bd648ba366050eabfe10aff5f8519ad49774373e` | PR Run `51931797121`：281 tests / OK | base #137当前HEAD；ahead1/behind0；Draft/Open |
| U13重复历史/交易日历 | #128 `2309944c18dc9083f1132ce6ef166bec686aef8b` | 公共runner `51928883072`：主测试14、窗口18、全仓252 / OK | main ahead1/behind0；#130前置；Open未合并 |
| U13盘后独立资金历史 | #130 `c1b4347cc596b9b1ecc9ac73d0f63f2f4097629e` | Run `51929041098`：257 tests / OK | base #128，ahead1/behind0；Open未合并 |
| U15板块历史适配器候选 | #131 `a26a076d80620a953198fa06ecd497d6b5b06927` | Run `51929980149` / Job `160556552456`：253 tests / OK | main ahead11/behind0；严格日期/板块total fail-closed；source_available_at UNKNOWN，真实API/覆盖/生产接线未验证；Open未合并 |
| U27通知基础 | #133 `6c0a8d741eaaab445202708f0e88862ea8279cd1` | PR Run `51936869117` / Push Run `51936865014`：325 tests / OK | base #124 `aeac1d4...`；ahead6/behind0；真实PR目标base过滤已补齐；Draft/Open，真实发送关闭 |
| U27并发硬化 | #143 `9f4434456c6b4916a07bad6200f3abdb25deb0af` | 精确HEAD PR Run `51936938862`：328 tests / OK | base #133 `6c0a8d7...`；ahead3/behind0；含多进程Worker锁回归；Draft/Open，真实通知关闭；当前HEAD无Push事件回执 |
| 全模式启动自检文档 | #126当前HEAD以PR元数据为准 | 文档静态回读；无精确HEAD PR事件Run | Draft/Open；base=#132当前HEAD；ahead2/behind0；仅AGENTS/启动自检；PROGRESS由#132独占 |
| 全框架/错误/蓝图文档 | #132当前HEAD以PR元数据为准 / #136当前HEAD以PR元数据为准 | #132上一已验HEAD `300a4e47...` PR Run `51935343110`：243 tests / OK；#136文档静态复核，无PR事件CI | #132独占PROGRESS；#136 base=#132当前HEAD、ahead9/behind0；均Open未合并 |

### 当前串行依赖与写入owner
- #125→#139已完成重基线，#139精确HEAD双事件278 tests / OK；#142/#123分别刷新并通过279/294 tests；#124→#133→#143已依次刷新，分别取得309、325双事件及328 PR事件测试回执。
- #128 → #130；#137 → #140；#132 → #126/#136已追平。#133 HEAD `6c0a8d7...`的PR/Push双事件均325 tests / OK，workflow目标base过滤已修复；#143 HEAD `9f44344...`精确PR事件328 tests / OK，当前HEAD无Push事件回执。
- 历史说明：#143旧261 tests Push-only及旧326 tests双事件均已由新HEAD `9f44344...`的328 tests PR事件回执取代；#133旧Push-only缺口已由新HEAD双事件325 tests关闭。#137/#140仍按各自当前HEAD与base单独验收。
- #121、#129、#131是相对独立候选；#131真实来源时间和全板块覆盖尚未验证，不能写成生产接线完成。
- #132独占`PROGRESS.md`；#136负责`ERRORS.md`、`docs/blueprint.md`与D1-D9学习记录；#133与#136共享文档，必须等#132/#136按序整合后刷新。
- #126启动自检规则文档已堆叠在#132之后；#132独占PROGRESS，#126负责AGENTS.md与启动自检学习文件，#136负责ERRORS/blueprint/D1-D9。

### 统一验收与安全边界
- 闭市期间，精确HEAD沙箱测试通过即满足本轮开发/迭代验收，可继续下一项；生产运行未验证、真实股市数据待自然观察，不作为当前迭代门禁。
- CI通过不等于PR合并；所有PR均由Owner决定，不自动合并。
- 不改生产Cron/Secret/Runner权限/策略阈值/真实通知，不触碰U08私有数据。
- 公共runner只读检出公开小艺源代码，未使用私仓Actions；临时验证工作流仅在公共runner分支，未改公共runner main。


## 2026-12-27｜全模式续接：当前main、PR父线与多窗口去重快照

- 本轮执行前已回读 `AGENTS.md`、`PROGRESS.md`、`ERRORS.md`、`docs/blueprint.md`、`docs/cross-repository-architecture.md`、`docs/deployment.md`、开放PR、Issue #61/#68/#74及精确HEAD检查。当前main：`d810583ee42e29bfe7bc24710670941704ff9e7a`。
- **main最近提交异常记录**：main HEAD的最后提交为 `revert: remove test file accidentally added to main`，删除了 `tests/test_watchdog_group_receipts.py`（296行）。当前main的 `test-pre-layout.yml` 未列入该测试文件；PR #125的当前diff包含该文件，作为Watchdog receipt专项测试的唯一现有恢复/整合候选。不得另建重复测试PR，也不得在#125整合前私自补回main。

### 当前候选和验收层级
| 责任线 | 当前HEAD / 回执 | 状态与限制 |
|---|---|---|
| 日历公告入口 #121 | HEAD `03c2940bdbbd7c7c0a071f3b566a86ad880d1094`；当前HEAD check SUCCESS | 独立修复直接脚本入口的sys.path；不改schedule。官方公告源自然schedule访问仍待验。 |
| Watchdog / live smoke #125 | HEAD `2317003472f9877dfdb0d9095f1d5d142510c65c`；当前PR/Push检查均SUCCESS | 当前main→HEAD ahead82/behind0；包含Watchdog receipt测试恢复及隔离修复；Open未合并。 |
| U13窗口 #128 → 盘后历史 #130 | #128 HEAD `ea825b690578a8c53806909e95573f68a19086a4`；#130 HEAD `185569de45e2ef3941d62131ddbe193429bd18da`；公共Runner Run `52009532692` / Job `160808400295` SUCCESS，275 tests / OK | E-150供应商来源时间晚于观察时刻保护已精确验证；#130仍以#128为前置，未合并、未生产验证。 |
| U14 ticktime #129 / 扩展 #144 | #129 HEAD `3a27dd09c3f40b6523a42c406eb4a17fe4b9abf9`；#144 HEAD `a3c77b8fd1d66c961aab94c9b288da94572c0b98`，Run `52009353468` / Job `160807815965` SUCCESS，269 tests / OK | #144已吸收#129的日期/时间格式诊断实现；两者均Open。不要把#129与#144作为两份独立实现重复合并；#129等待Owner处置superseded。 |
| U13板块资金 #131 | HEAD `f8d3cd0b7d11d0778c4e993994732440b4662ba6`；Run `52010302531` / Job `160810863020` SUCCESS，264 tests / OK | 新增Eastmoney/THS NaN、Infinity、非法数值fail-closed回归已执行通过。THS仅当前/滚动快照；Eastmoney来源可用时刻UNKNOWN，保持隔离候选，不进入PIT/生产评分。 |
| 写入血缘 #139 → #142 / #123 | #139 HEAD `944e28a2599e969c6065a9a443b96a2a5dc59adb`；#142 `f3efe4f4857dcb981b6bfb6f23dcc7633f21d8f3`；#123 `c36142a6fc18738c4a5a94f23c63f5d34b8afecd` | #125→#139 compare diverged（ahead11/behind10），共享 `ci/run_group.py` 与Watchdog测试。#139旧父线CI成功不等于刷新#125后的最终验收；#142/#123虽在#139当前HEAD之后，但都依赖#139，待父线串行刷新。 |
| U15全球情报 #124 → U27通知 #133 → 并发硬化 #143 | #124 `9f598546e6596a48df0c03bdfc6e20a12c9c3dcc`；#133 `fa031c4ac23c49f3c23762cb7f19c71f55efd3b0`；#143 `f22b12ed8a7e721917d01d40a0a1c9539b5d308b` | #123→#124 compare diverged（ahead11/behind3），#124旧父线CI不能代表最新G3字段整合；#124→#133 ahead8/behind0，#133→#143 ahead5/behind0。真实通知保持default-off，provider均mock。 |
| U26生命周期 #137 → U23-U25消费 #140 | #137 `ce9cf885b499f8dec3ff355913e98b7ec985d576`；#140 `96f23dc8585f2a617fd63558c01136805dc61c72` | 父子compare ahead8/behind0，当前父线关系完整；两条精确HEAD check均SUCCESS。仍待Owner决策与真实运行证据。 |
| 全框架文档 #132 → D1-D9文档 #136 | #132 `7d462f3396c690585cd04d3884e3791584fc9e2f`；#136 `c6edf12aa4be32b65e8ed4fef1d3f6b0c9cc7059` | #132为PROGRESS唯一写入owner；#136相对#132 ahead25/behind0。当前回执在#132分支同步，#136随后须保留父线关系并回读文档。 |
| U14数据源研究 #145/#146 | #145 `8e66f292702bfc304476c7bdeff05773e74c67fa`；#146 `76dd46a251b700d53d4f6f74304685fc3ddd3844` | Qlib历史归档与BaoStock证券状态/复权接口为不同研究线；Draft/Open，不视为生产接线或PIT验收。 |

### 去重、串行与全局安全结论
- 已确认的父子关系：#137→#140 ahead8/0；#133→#143 ahead5/0；#139→#142 ahead5/0、#139→#123 ahead12/0；#132→#136 ahead25/0。需刷新父线的只有#125→#139、#123→#124；不得把旧父线绿色CI当最终整合回执。
- #121、#131、#144、#145、#146是可独立审查线；等待#139/#124不阻塞这些任务。#129与#144存在已确认的实现重叠，不重复合并。
- Issue #61为主账；#68仅轻量治理交叉引用；#74为D1-D9复核追踪，三者不重复计数。PR评论已分别记录#124/#139父线差异，Issue #61已同步本轮总账。
- 云仓 `ai-cloud-workstation` PR #161 HEAD `ceb70d28aafd244b24eb3c624e0370a13ac6eb09`仍Open未合并；只完成文档去重与审计回执，Worker/后台Hook未部署。
- 本轮未合并PR，未改生产策略/评分阈值/Cron/Secret/Runner权限，未启用真实通知，未触碰U08。CI成功仅为候选代码/测试回执；生产自然运行、跨workflow恢复、真实行情与通知送达分别待验。


## 2026-12-27｜U14研究线精确回执增量（覆盖本节较早研究快照）

- PR #121当前HEAD `03c2940bdbbd7c7c0a071f3b566a86ad880d1094`：Run `51947302358` / Job `160611047743` SUCCESS，244 tests / OK；只修复日历公告脚本直接入口导入，不改schedule，合并后仍需自然公告源观察。
- PR #125当前HEAD `2317003472f9877dfdb0d9095f1d5d142510c65c`：PR Run `52007842889` / Job `160802947411`与Push Run `52007837930` / Job `160802930059`均SUCCESS，分别290 tests / OK；包含Watchdog receipt专项测试文件恢复候选。main当前缺少该测试文件，不另建重复测试PR。
- PR #145当前代码HEAD `9b6f9603690ba8ce2a48450ba8d84f7dd4ff0179`：Run `52011819502` / Job `160815734655` SUCCESS。883,089,271-byte Qlib归档SHA正确，71,487/71,487 manifest文件逐项通过；stock_basic 5,557唯一代码、333条退市标记，64只basic不在all.txt均为2010年前退市；all.txt 3只缺日线（000787.SZ、000805.SZ、600003.SH），daily close无all.txt外代码。四只目标股票与QTrade样本匹配。退市历史覆盖PARTIAL，Tushare上游授权与系统PIT UNKNOWN，不标ASOF_READY。
- PR #146当前源码/工作流已验证：停牌探针Run `52011613378` / Job `160815250564` SUCCESS；5,111行、17条停牌样本，价格形态异常0、量额缺失17、非零量额0。workflow push.paths误指向B4文件的问题已修正；当前文档HEAD `92a86a05d6ae1aefcd6159a6fd71801c942a9980`仅文档同步，源码/工作流Blob仍与受测版本一致。BaoStock底层行情授权与系统PIT UNKNOWN。
- PR #130 E-150最终文档HEAD `fb02d7445f672fac7a1240aaa074d6f6a6319c4f`已回读，四个U13业务源码/测试Blob与受测HEAD完全一致；275 tests / OK。PR #131最终文档HEAD `5673417ff37a13b9e0a0a501b648f03305e87590`已回读，源码/测试Blob与精确264 tests / OK回执一致；THS仍仅非PIT快照、Eastmoney来源可用时间UNKNOWN。
- 上述研究均为隔离候选；未接生产事实、评分或策略。数据授权、来源可用时刻与系统历史消费receipt未满足时，不得声称ASOF_READY。


## 2026-12-27｜豆包父线分叉解除：#125→#139→#142/#123→#124→#133→#143

本节更正本文件前文“#125→#139 diverged、#123→#124 diverged”的暂存状态。已在原PR分支上按父线重建/双父刷新，逐一回读compare与精确PR事件CI：

| 父子线 | 当前父/子关系 | 精确PR回执 |
|---|---|---|
| #125 → #139 | ahead1 / behind0；#139仅8个receipt-lineage文件 | Run 52012324092 / Job 160817353015：295 tests / OK；专项7+6 tests |
| #139 → #142 | ahead17 / behind0；#142仅facts不可变写入、回归及学习档案 | Run 52012530638 / Job 160818027355：296 tests / OK；专项8+6 tests |
| #139 → #123 | ahead24 / behind0；#123仅G3/G4 workflow、summary和测试 | Run 52012582139 / Job 160818190606：316 tests / OK；manifest 28/0/19 |
| #123 → #124 | ahead12 / behind0；#124仅全球RSS、U15/U16/U27消费与测试 | Run 52012732226 / Job 160818653936：331 tests / OK；manifest 28/0/19 |
| #124 → #133 | ahead9 / behind0；#133仅U27通知outbox/worker/展示及mock测试 | Run 52012827242 / Job 160818953748：347 tests / OK |
| #133 → #143 | ahead6 / behind0；#143仅通知并发锁、并发回归与学习档案 | Run 52012880489 / Job 160819121525：350 tests / OK；线程扩展批次和跨进程锁测试均通过 |

- 上述刷新保留各PR唯一功能差异，不重复复制父线实现；每个分支当前HEAD与base compare均为ahead/behind=正数/0，mergeable=true。未自动合并任何PR。
- #124的test-pre-layout workflow已合并G3与U15/U16路径；#139的run_group receipt字段在最新#125 schedule/watchdog代码上重新整合；#142/#123保留各自facts与G3独有变化；#133/#143保留通知outbox与flock锁的分层实现。
- U27真实通知仍双重opt-in默认关闭，全部CI provider mock；无Secret/生产schedule/收件范围变更。事实写入与治理观测均只完成沙箱验证，生产自然运行待验。
- 其他依赖：#137→#140 ahead8/0；#132→#136由本PR最新提交继续保持双父刷新。#125自身当前HEAD Run PR/Push双事件各290 tests / OK。


## 2026-12-27｜U13 E-152盘后交易日窗口验收与PR父线恢复

- PR #130新增E-152：当as_of为完整时间戳、上海本地时间达到15:00收盘且交易日历明确该日为交易日时，才把as_of当日纳入资金窗口；盘中、date-only、非交易日及日历UNKNOWN仍不纳入/不猜测。分钟行情cutoff仍严格15:00，缺market_all时整体状态仍partial。
- 精确代码/测试HEAD `aa8399a46067e8ce57e1d07759c10cc77b57adb1`：Run `52013283228` / Job `160820400499` SUCCESS，278 tests / OK；manifest 28 units、0 errors、19 warnings。覆盖14:59:59排除、15:00纳入、date-only排除及UTC/上海等价盘后时刻。
- 为触发公共Runner曾临时将#130 base改为main；验收完成后已恢复base到#128分支`fix/u13-duplicate-flow-history-isolation-final-20261226`。当前#128→#130 ahead42/behind0、mergeable=true，PR只包含U13独有5个文件。
- 当前PR #130文档同步HEAD `63d4887b8fda0df36aa8663ecdb11cf95ccd5e85`，仅文档变化；业务源码/测试Blob分别为`82b6ab7caa5b6fe57af02efd6dab1f7c84e5f75b`与`16bb606c1bd6706f202bd1cf9a898bbe57021e33`，均由上述精确Run覆盖。生产自然盘后与真实市场数据未验证，不阻塞后续开发。


## 2026-12-27｜主线合并与当前PR状态更正（当前main e197ce9）

- 当前main HEAD：`e197ce9ed6703a9431d9f82a509090d68649aec8`。PR #128已于2026-12-26 21:49:05合并，merge commit `4e66349ac0c872be1ec022d684627e5ccd5ac2ff`；PR #130随后于21:49:22合并，merge commit `e197ce9ed6703a9431d9f82a509090d68649aec8`，其第一父即#128 merge commit，形成正确的#128→#130顺序。该合并由其他窗口/仓库操作完成，不是本轮执行；本轮只回读验证。
- main当前U13源码/测试Blob与PR #130已通过278 tests的最终代码/测试HEAD完全一致：units/u13_fund_flow.py `82b6ab7caa5b6fe57af02efd6dab1f7c84e5f75b`、tests/test_u13_fund_flow.py `16bb606c1bd6706f202bd1cf9a898bbe57021e33`、tests/test_u13_fund_flow_windows.py `09265c62649b2455aa4f4030f11f41f14e0b906f`、units/u13_fund_flow_windows.py `9b05b0aad38f2ec462a619b0b5d8acdf645ab4f7`；因此E-152及E-150已进入main。生产自然盘后与真实市场数据质量仍待验证。
- PR #121已关闭但未合并（merged=false），244 tests/OK仅为候选分支沙箱证据，日历脚本修复未进入main；不得把它写成生产修复完成，不擅自重开。
- PR #125仍Open、mergeable clean；当前HEAD `2317003472f9877dfdb0d9095f1d5d142510c65c`，PR/Push双Run分别290 tests/OK，责任文件仅Watchdog/调度治理11个文件。PR #139以#125为父线，当前HEAD `55f82ca10a7bba61d24ce060568e97fe4904d511`，compare ahead3/behind0；严格完整ISO来源时间校验Run 52013689903精确296 tests/OK。
- 当前豆包依赖链已刷新：#139→#142（#142 HEAD `4e875d8d0c59086c590224b7bf27e6fa489feecc`，ahead20/0，当前PR回执297 tests/OK；其核心/测试Blob与先前332 tests单测回执一致）、#139→#123（#123 HEAD `551ba9819e69f6d3a7d1d37696d4fa71d884c808`，ahead27/0，317 tests/OK）、#123→#124（#124 HEAD `6ed7fa7e9fe70959d118154b38968919a307707d`，ahead13/0，332 tests/OK）、#124→#133（#133 HEAD `d2fe19f287410324605771c262a58a1a7220c7cd`，ahead10/0，348 tests/OK）、#133→#143（#143 HEAD `4514c5242b260b1cc40bf82c074312d562f2a87e`，ahead7/0，351 tests/OK）。全部仍Open，真实通知双重opt-in默认关闭、provider mock。
- U13板块资金候选#131 HEAD `5673417ff37a13b9e0a0a501b648f03305e87590`，264 tests/OK；U14 #144当前HEAD `5b69645dffafd1b712a9ee20d6ab2549650404be`，源码/测试Blob与Run 52013434278的271 tests/OK相同，但GitHub当前mergeable_state仍为dirty；已刷新到main e197的双父merge commit，compare ahead25/behind0，需继续查清dirty状态并回读新PR事件CI，不得声称已clean。
- U14研究#145 Qlib全量71,487/71,487文件精确复测通过；#146 BaoStock停牌探针17条样本精确复测通过。授权/PIT仍UNKNOWN，隔离研究，不接生产。
- 本PR #132当前HEAD `a5cab7cfe6512d2be2db23cc0403a79f66eb93e5`，Run `52015208440` / Job `160826541883` SUCCESS，331 tests/OK，manifest 28/0/19。PROGRESS由本PR唯一维护；下游#136已刷新到HEAD `030ef56a8a3b91061b7a79ae580cdf0f17d2487e`，compare ahead31/behind0，changed-files仅ERRORS/blueprint/D1-D9/U26文档。


## 2026-12-27 08:10 +08｜跨系统自学习复盘与当前状态校正（本节覆盖旧快照）

### 审计范围与证据边界
- 检索时间：2026-12-26 00:00至2026-12-27 08:10（Asia/Shanghai）。
- 已核对可访问的Library规则/状态文件、相关历史上下文摘要、xiaoyi-astock与ai-cloud-workstation的GitHub实时main/PR/Issue/changed files/精确CI Job步骤，以及本轮相关日志回执。
- 平台当前可用接口未提供昨天至今所有GPT聊天的完整原始逐条导出；因此聊天部分只能标为“可访问上下文/摘要”，不能宣称完整聊天原文全量读取。Library检索与GitHub仓库状态分开记录。
- 历史VERSION_MAP v1.8.6及2026-12-26 14:49状态快照早于PR #160合并，相关旧HEAD/PR状态仅作历史，不再作为当前main状态。

### 当前主线与在途工作
- xiaoyi-astock当前main：24ed8d55eb4daf684818823914f8f654d7fe1cf0；该提交是PR #160合并提交，U14市场广度与分钟历史隔离适配器已进入main。
- U14可选适配器仍default-off；来源可用时间、分钟数据交易日期及量额单位仍有UNKNOWN/PARTIAL，不能进入PIT_READY或生产评分；生产自然运行未验证。
- PR #164：HEAD e28441f200305ade6b0c71d183f3d8a2340bea47；Run 52023990659 / Job 160854626754 SUCCESS，504 tests / OK，manifest 28 units / 0 errors / 19 warnings；Open、未合并。U01/U02/U04缺证据时仅保留pending/unverified，不晋升、不发布，U08排除。
- 本PR #161维护PROGRESS/ERRORS/blueprint与本轮学习档案；当前基于main 24ed8d55...，尚未合并，不得将候选文档写成main已更新。
- 云仓PR #161是GPT全局规则/自学习入口更新；云仓PR #162是任务板/认领账本同步；均Open未合并，分别与小艺PR #161同号但属于不同仓库，禁止混淆。

### 本次重复错误与根因总结
1. **旧状态覆盖新事实**：Library版本映射仍记录PR #160未合并，而实时main已合并。根因是快照未绑定明确as_of且未在main推进后强制刷新。防复发：每条状态必须绑定时间、仓库、ref、SHA；主线推进后重查所有依赖PR。
2. **历史成果遗漏/重复开发**：PR #42旧父线约落后720 commits，但其中仍有少量未被新main覆盖的行为。根因是按PR/文件整体判断，而不是按功能、Blob、字段、测试拆分。防复发：先逐功能对照，只选择性提取真实缺口，不整体合并陈旧父线。
3. **局部修复后未覆盖全部返回路径**：PR #164先后在U01、U02、U04发现pending契约缺口。根因是只测试了新增fallback分支，没有覆盖所有正常/partial/insufficient_data/空数据返回路径。防复发：生命周期box契约测试覆盖所有返回路径，最终HEAD跑完整套件。
4. **测试状态容易被误读**：Runner启动失败、SHA校验失败、fixture失败、源码失败和生产自然运行不是同一层。防复发：先定位失败层，核对实际checkout SHA和Job steps；不得把多轮局部通过相加成最终验收。
5. **跨系统同步容易被夸大**：GPT规则、Library、主仓、云仓、runtime-data各自有独立状态。防复发：每端独立回读；文档候选不等于合并，CI不等于生产，人工对账不等于自动索引刷新。

### 双系统自学习升级
- 云仓PR #161分支已新增CROSS_SYSTEM_LOG_RECONCILIATION_001，写入AI_SELF_GOVERNANCE、GPT_SELF_LEARNING_INDEX、ERROR_BOX、FAILURE_INDEX、SUCCESS_CASES、AI_WORK_METHOD、USER_GLOBAL_RULES和GPT_START_HERE S7.13。
- 规则要求逐源登记检索范围/数量/分页耗尽/权限限制；状态绑定as_of+SHA；按功能/Blob/测试去重；最终修复在最终精确HEAD完整复测；不可访问的聊天全文明确标partial。
- 该规则当前仅为云仓PR分支候选，尚未合并；文档回读后仍需后续实际任务轨迹验证是否被调用。没有平台自动hook或后台常驻执行器证据。

### 当前状态分类
- 已验证可复用：main 24ed8d55中的既有U14能力；PR #164最终HEAD的504项沙箱测试结果仅对该SHA有效。
- 已实现待验证：U14 default-off适配器的真实数据源/生产自然运行；PR #164合并后的main行为。
- 当前候选：小艺PR #161文档同步、PR #164选择性回退；云仓PR #161全局学习规则、PR #162任务板同步。
- 仍未知：完整GPT聊天原文全量访问；云仓active-task-index自动刷新及自然D1/Worker运行；U08以外真实生产运行与真实市场数据质量。
- 安全边界不变：不自动合并；不改生产Cron/Secret/Runner权限/策略阈值；不启用真实通知；不读取U08私有数据；不交易。

- 本次详细学习档案：docs/self_learning/2026-12-27-cross-system-log-reconciliation-and-recurrence-audit.md（与本节同一审计范围；聊天全文访问限制、重复错误根因和可机械预防项见该档案）。

---

## 2026-12-27 08:50｜云仓日志全盘复核与双自学习系统迭代升级（小艺Work，只读分析）

- **复核窗口**：2026-12-26 00:00 → 2026-12-27 08:13（Asia/Shanghai）；基线 `main 24ed8d55e`、`runtime-data 4cd9959a`。
- **日志事实**：12-26 周六非交易日（scheduled-run 3 次 watchdog skipped，global_collect 成功）；12-25 晚间 afterhours 与 weekly 各被执行两次（afterhours 22:42 + watchdog 22:45；weekly 22:45 + 23:10），回执重复；CI 1000 runs / 184 failures（U28 tests 645/153、case summary 40/13、notification safety 53/6、market-calendar-watch 0/5）；12-26 22:00–22:45Z 连续合并 #150–#160，合并前多轮 push 修低级测试错误；D1–D9 状态表两天内反复纠偏。
- **执行环节不到位**：高频 push 试错、多窗口抢共享文档、旧父线重复开发、组级幂等缺失、外源故障当整体失败、结论缺时效窗、单通道 401/404 误判、证据口径松、artifact 未脱敏。
- **重复错误 fingerprint**：assertion_contract_mismatch / missing_import_or_fixture / duplicate_execution / external_source_unclassified / stale_status_doc / superseded_pr_duplication / stale_input_unlabeled / receipt_semantics / client_channel_false_negative。
- **永久避免（机制）**：提交前 compileall+受影响单测、状态单一来源自动生成、单写者+blob SHA 回读、组级幂等键 (group, trade_date, mode)、source_unavailable 分类隔离、PR task_id + superseded 检测、ERRORS 必带 fingerprint、回执三件套 run_id+head_sha+fact_date、凭证与访问容错、结论带时效窗。
- **迭代升级**：fingerprint 字典 + 自学习周报自动生成 + ledger 打通（recurrence_key=fingerprint）+ task-loop 预提交门 + 看板 stale 容错 + 自学习模板 6 必填字段 + permanent-guards.md。
- **详细文档**：`docs/self_learning/2026-12-27-cloud-log-review-and-self-learning-iteration.md`。
- **任务下发**：云仓看板（ai-cloud-workstation Issues）4 张卡，见该仓库 Issues。
- 本轮只读分析：未改代码、workflow、cron、Secret、策略阈值、通知与交易行为。


---

## 2026-12-27 10:25 +08｜最新main与全模式调用入口治理（候选PR分支）

- 当前main：`2084dea604903b8ec1bf09db2d1454802ff68d28`。
- PR #166已合入（`e4c4386d`），PR #167已合入（`af884cea`）；PR #173已合入（`2084dea6`），U01/U02/U04在同日证据缺失时保留独立watchlist为pending/unverified，不评分、不晋升、不发布为已验证推荐，U08排除。
- PR #173精确HEAD `c82d2de2` Run `52043867541` / Job `160918715465` SUCCESS，524 tests / OK，manifest 28/0/19。此为CI/沙箱，不是生产自然运行。
- 旧PR #171、#164已关闭未合并，标记被#173替代。PR #169文档候选旧线diverged 18 ahead / 4 behind，不再作为当前main状态依据。
- 新增治理规则候选：`RUN_PR_EVIDENCE_RECONCILIATION_001`、`XIAOYI_FULL_MODE_PREFLIGHT_001`。候选分支增加`ci/xiaoyi_full_mode_preflight.py`、对应单测，并更新AGENTS/启动自检/跨系统学习档案；下一步接入只读CI调用。尚未合并，不得称main已生效。
- runtime-data本轮未重新读取；生产自然运行、周末global_collect业务回执继续UNKNOWN。未修改生产cron、Secret、Runner权限、策略阈值、真实通知、U08私有数据或交易行为。



## 2026-12-27 10:30 +08｜全模式规则已接入可调用入口并通过精确HEAD CI

- 当前main：`7bb81f5761437f34154cb35393774dd1c4b1423b`，PR #176已合并。
- 规则ID：`RUN_PR_EVIDENCE_RECONCILIATION_001`、`XIAOYI_FULL_MODE_PREFLIGHT_001`。AGENTS与启动自检已明确要求在本地checkout/Python可用时先运行`python ci/xiaoyi_full_mode_preflight.py --root .`，随后仍需实时核验GitHub PR/Issue/Actions与生产证据。
- 实际入口：`ci/xiaoyi_full_mode_preflight.py`；自动测试：`tests/test_xiaoyi_full_mode_preflight.py`；CI调用：`.github/workflows/test-pre-layout.yml`先执行CLI再执行全量单测。
- 精确验证：PR #176 HEAD `10739c097ad5df0af0919d9139b16d27dc31504e`，Run `52044400030` / Job `160920466749` SUCCESS；CLI输出status=pass、missing_files=[]、missing_rule_markers=[]；expected_pr_head_sha与PR HEAD一致；528 tests / OK；manifest 28 units / 0 errors / 19 warnings。
- GitHub Actions为detached merge checkout，CLI如实报告branch=null、checkout_sha与expected_pr_head_sha分开；没有把合成merge SHA冒充PR HEAD。
- 旧PR #169已关闭未合并，其分析/学习内容转入#176并合入main。#164/#171关闭未合并；#166/#167/#173均已合入。
- **边界**：CLI只验证本地治理文件/标记和Git元数据，不访问GitHub、不读runtime-data、不证明生产自然运行。当前ChatGPT会话没有本地仓库checkout，故本轮通过Actions日志回读验证CLI，不声称本会话本地执行CLI；没有平台自动Hook证据，未来无checkout时仍由助手通过GitHub工具核验。
- runtime-data本轮未重新读取；生产自然运行、周末global_collect业务回执保持UNKNOWN。未改生产cron、Secret、Runner权限、策略阈值、真实通知、U08私有数据或交易行为。


## 2026-12-27 10:56｜E-156路径过滤器防复发与U28审计回执

- 发现并修正U28审计workflow路径过滤器错误：`audit-trigger-*`不匹配实际文件`audit-trigger.txt`；main已改为精确路径，Run `52046288865` / Job `160926564828` SUCCESS，Artifact `17950541489`。
- 审计结果：runtime-data commit `4cd9959a5e4c1a4c6d66809bec077967a97122bd`；SQLite integrity=ok、run_success=true、same_day_fact_date=true、broad_snapshot_rows_written=5584；但broad_baseline_ready_count=0、prelayout实际17:17不在10:25窗口、group receipt run_id=UNKNOWN、三个目标watchdog窗口缺失，故ready_for_t1=false。
- 同一U28运行时根因的第二次审计观察回填E-151，不新建重复E；路径过滤器根因新增E-156 / fingerprint `workflow_path_filter_mismatch`，并新增实际文件名回归测试及AGENTS/启动自检规则。
- 本PR只做错误档案、指纹映射、启动规则和测试；不改生产Cron、runtime-data、U08、Secret或Runner权限。


## 2026-12-27 10:58｜E-156完整闭环回执

- PR #179精确HEAD `1b8e677c26587bd3b86b0edfb39750e50b069764`：Run `52046835399` / Job `160928331780` SUCCESS，536 tests / OK；新增的workflow路径过滤器精确文件名回归测试通过，full-mode preflight expected HEAD匹配、missing_files=[]、missing_rule_markers=[]，manifest artifact `17949948798`已上传。
- Error fingerprint map CI Run `52046835400` SUCCESS；E-156已登记到指纹字典，ERRORS.md Blob绑定正确，49个唯一E编号/62个标题块完整。
- E-156根因、修复、调用入口、回归测试和精确HEAD验证已闭环；E-151第二次U28审计观察保持原编号，ready_for_t1仍为false。


## 2026-12-27 11:10｜调度覆盖只读审计（中央调控观测层）

- 新增 `ci/schedule_coverage_audit.py`（规则 `SCHEDULE_COVERAGE_AUDIT_001`）+ `tests/test_schedule_coverage_audit.py`（13 tests）+ `.github/workflows/schedule-coverage-audit.yml`；同步更新 `docs/blueprint.md`、`docs/deployment.md` 与本学习记录 `docs/self_learning/2026-12-27-schedule-coverage-audit.md`。
- 口径：从 `ci/schedule_registry.py` + `core/calendar.py` 派生预期分组；交易日为 premarket/auction/intraday/daily/prelayout/close/afterhours（周五加 weekly、1日加 monthly），休市日仅 global_collect；日历未知标 `certainty=unknown`，不伪装休市。
- 输出：每组 `ok/incomplete/missing`、`duplicates`（同组同日直接成功>1，或直接成功+watchdog catchup）、`unexpected`、`schedule_missed`；只读，不调用 GitHub API、不写 runtime-data、不作门禁。
- 真实回执复核（runtime-data `4cd9959a` → `68e1c2c2`）：2026-12-25 交易日全部预期组有回执，但 afterhours/close/daily/weekly 被 watchdog catchup 重复执行（4 组 duplicate）；2026-12-26 global_collect ok；2026-12-27 在 `68e1c2c2` 新增 `ci_global_collect_20261227_114448_564866_52052363091.json`（done / u15_global_review=partial，11:44 开始），为计划 08:00 后的 late 补跑，不再是 missing。
- 回执文件名允许后缀（`ci_<group>_<date>_<time>_<suffix>.json`）；否则 12-27 真实补跑回执会被正则漏读。
- 自动运行：workflow 在 main push 精确路径触发，只读拉取 runtime-data 并上传 `schedule-coverage-audit.json/.md` artifact；路径过滤器使用精确文件名（遵循 E-156）。
- **边界**：未改生产 Cron、Secret、Runner 权限、真实通知、策略阈值或 U08 私有数据；审计只证明持久化回执有无，不单独证明平台触发。


## 2026-12-27 12:05｜调度覆盖审计已合入 main 并完成自动回执

- PR #180 已合并，main HEAD `3cec4afb888aba4db443a3a64bb2819cb12e654f`（squash）；PR 精确 HEAD `63bec70474a5f6f91ae0d420e6da17bcf969a6cf`，CI `unit-tests` SUCCESS（549 tests）。
- 合并后 main push 自动触发 `schedule-coverage-audit`：Run `52054251198` / Job `160952207098` SUCCESS，Artifact `17953093226`。
- Artifact 实测：dates=3、dates_with_missing=0、missing_groups=0、duplicate_groups=4；2026-12-25 afterhours/close/daily/weekly 各 duplicate=2；2026-12-26、2026-12-27 global_collect ok（12-27 为 11:44 late 补跑）。
- 经验回填：`client_channel_false_negative`（单通道 401/404 不代表无权限）已在 `docs/self_learning/fingerprints.md`；本轮改用 curl/授权通道读写成功，未把凭据写入仓库或日志。
- **边界**：未改生产 Cron、Secret、Runner 权限、真实通知、策略阈值或 U08 私有数据。


## 2026-12-27 12:12｜通道假阴性实证融合进手册与自我学习箱

- 手册 `docs/ops-security.md`：3.5 状态码排查表新增“同一 Token 不同客户端结果矛盾 → 换授权通道复核（`client_channel_false_negative`）”；第五章新增 5.4，记录 12-27 实证（curl 200/201/200 vs 原通道 401/404、后缀回执文件名漏读、迟到补回执判读、小文件写入回读 SHA/Run/Job）。
- 自我学习箱新增 `docs/self_learning/2026-12-27-client-channel-false-negative-and-receipt-lessons.md`：按“凭证层/数据层/时序层/上传层”归纳困难与解决办法，并给出 5 条防复发规则。
- 验收回执：本轮写入均为 < 1 MB 文本，推送后回读远程 HEAD 与 CI Run/Job；凭证未写入任何仓库文件、日志或提交。
- **边界**：单日单仓实证，不推广为平台保证；已暴露于聊天的完整凭证仍应撤销轮换。


## 2026-12-28｜PR #190架构审查意见与跨仓状态更新

- U29发布风险/修复公开摘要，U28只读订阅；方向为U29→U28，不再写成U28→U29。
- 六个责任域仅为逻辑归类与责任边界；U01–U29稳定ID、目录、状态库、调度与入口保持，不以减少单元数为目标。
- PR #39相对当前A股main `f14d331c2bf283a0eb2f797c0a38065ec9cd85b9`：87 ahead / 813 behind；PR #136相对当前ai-cloud-workstation main `d49752c68c08ec447274386342dfb298c152aff0`：28 ahead / 284 behind。两条旧父线只选择性移植独有能力，不整支合并。
- PR #205/#206/#207已分别合并；PR #205为002467研究案例，12-15当日+6.22%与12-16当日+10.08%已分开；PR #206指纹字典已披露历史快照；PR #207首发日期已按深交所公告纠正。
- 中央云仓PR #177候选HEAD `ae6fa4999be32089acbfc057b4e66b01a36f5017`，公共只读Runner精确SHA Governance 129/129、Cloud Vault 95/95；原始ledger Blob不变；PR仍Draft/Open，main未修复。
- PR #190仅文档/索引/交接，不修改业务代码或生产配置；此记录关闭旧Review中的陈旧方向与ahead/behind数字问题。


## 2026-12-28｜U27 通知通道优先级调整、文案分级美化与单元中文名展示

- 通道优先级按可达额度排序：PushPlus 优先（实名 200 次/天），QQ 邮箱备用（普通约 50–100 封/天，另有 IP/频率限制），微信公众号最后兜底；`CHANNELS = ("pushplus", "qq_email", "wechat_official")`，主通道 accepted 即停止后续 fallback。
- 推送模板由 txt 改为 markdown；文案按箱型分组（⭐推荐箱 / ⚡盘中异动 / 📋候选箱），优先级符号 🔴/🟡，标题按整体优先级标“重点关注/候选观察”；邮件备用通道做纯文本降级，去掉加粗标记、保留 emoji 与分组符号。
- 外发通知只展示单元中文名（与 registry.PLANNED 对齐），不暴露内部 unit_id；简报存档与内部溯源仍保留 uid。
- 验证：通知链路 25 tests、全量 642 tests OK；治理自检 0 error / 1 warning（既有 schedule map 提示）。
- 边界：未改生产 Cron、Secret、Runner 权限、策略阈值、真实通知开关或 U08 私有数据；通道 opt-in、Owner 批准与交易时段静默门禁保持不变。

## 2026-12-29｜MAI-ACCOUNT-001–004 候选分支同步主线与集成测试回执（10:05 Asia/Shanghai）

- **当前主线基线**：xiaoyi-astock/main `b5fdb2ea8ac4ade9927e63ebdee01286958618fb`（PR #294合并后）。PR #293分支 `gpt/multi-ai-account-pool-blueprint-20261229` 已同步该main；当前HEAD `802ad2c8a0b93c6e3bac9bdcf5e141da1347f91e`，merge-base=main，compare 24 ahead / 0 behind。
- **并发协作保护**：同步过程中发现该分支已由另一条提交 `52ef07d58e7a2a6ce446a1c7473359f5619936f5` 更新PROGRESS；保留该提交，再把main的10个变更文件并入，没有覆盖协作者提交。当前PR文件清单仍为7份设计/启动/测试文件。
- **集成测试**：Run `52430297530` / Job `162187782232` SUCCESS；PR merge-ref checkout SHA `8a76de911433e86149de39f24fe4da2e1f49b8eb`（包含PR HEAD `802ad2c8` 与main `b5fdb2e`），preflight status=pass，`Ran 829 tests` / `OK`，manifest `units=29 errors=0 warnings=1`，Artifact ID `18105924948`。该回执属于当前PR merge-context集成测试，不伪称checkout SHA等于PR head SHA。
- **新鲜度**：Run `52430297571` / Job `162187783009` SUCCESS；base_behind_main=0、head_ahead_base=24、head_behind_base=0，事件head SHA与PR HEAD一致。
- **当前状态**：设计与启动入口候选已通过当前main合并上下文的829项测试和freshness检查；PR #293仍Draft/Open，尚未合并。未实现真实身份认证、物理输入隔离、盲测执行流水线、schema迁移、自动写回或后续表现统计；这些仍是后续分阶段工程任务。
- **边界**：未修改main、现有共享池JSONL/schema、业务策略/评分/阈值、生产调度、Secret、通知、交易、U08私有持仓；未向其他AI账号派发任务。

## 2026-12-29｜MAI-ACCOUNT-005 U26意见账本复用与数据暴露边界审查（10:06 Asia/Shanghai）

- **复核对象**：小艺PR #57（U26逐AI×逐单元比较候选）HEAD `2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb`；相对当前main `b5fdb2ea8ac4ade9927e63ebdee01286958618fb` 为123 ahead / 1223 behind，merge-base `fe87b9cc9e9bc578a86ea241f0def27126b9611d`。保留选择性复用，不整支合并。
- **可复用能力**：`core/ai_feedback.py` 的append-only、幂等/冲突拒绝、ai_id校验、U08拒绝、snapshot/fact对齐和U26逐单元比较；历史代码SHA `ed76e54b0ad6e5bf9b6b7ccf236e82a020e41b45` 的Run `51347196026` / Job `158633204128` SUCCESS。该历史回执不代表当前PR #57 HEAD或main已验证。
- **关键安全发现**：PR #57把 `multi_ai_selection_pool.jsonl` 与 `multi_ai_comparisons.jsonl` 加入U26 runtime-data快照；但当前xiaoyi-astock仓库visibility=public，runtime-data是同仓库分支，不能视为私有存储。其 `raw_opinion` 是最长20,000字符自由文本，现有结构化字段名拒绝检查不构成语义DLP；`authenticated_ai_id` 只是可信适配器输入，不是真实远端认证。
- **当前main对照**：`ci/snapshot.py` 的U26额外文件白名单仅为 `cases.jsonl`，没有AI意见账本；main也没有 `core/ai_feedback.py`。未把PR #57的快照改动移入main或PR #293。
- **设计落点**：PR #293新增蓝图39.12与共享池契约第十节，明确公共事实输入、结构化共享推荐和U26逐单元研究意见三层分开；原始长意见不得进入公开runtime-data，后续复用须先解决私有存储、DLP、真实认证、保留/访问控制和当前main选择性测试。
- **边界**：本轮仅更新PR #293文档/进度候选；未改main、runtime-data、共享池JSONL、PR #57、外部AI账号、生产权限/调度/Secret/通知或U08。所有新席位仍须独立身份认证与授权，当前未向其他AI派发任务。

## 2026-12-29｜preflight marker文字不一致的恢复记录（10:09 Asia/Shanghai）

- 失败证据：PR #293 HEAD `ff890bc25ca953bc72dd253579159f33c39c2884`；Run `52430857854` / Job `162189692352` FAILURE。Job已分配Runner并完成checkout；失败发生在 `Run Xiaoyi full-mode governance preflight`，后续单元测试/manifest步骤SKIPPED。
- 根因：preflight要求4个精确文本marker；AGENTS与启动自检已写入同义规则，但句式与marker不完全相同。不是代码运行错误，也不是全量单测失败。
- 纠正：在两个实际启动入口补齐明确的稳定句式；保留preflight marker检查。后来发现新负向测试位于main guard之后，未被unittest discovery加载；已另行移入测试类，待新HEAD重跑。自学习档案已补记两次恢复。
- **待验证**：修复后的新HEAD必须重新通过preflight、全量测试和freshness；此前Run不能作为修复后通过证据。

## 2026-12-29｜preflight负向测试发现/位置修复（10:13 Asia/Shanghai）

- PR #293 HEAD `b3fea038a08ff6d0f0935847ff1483b9cbb9120c`：Run `52431188145` / Job `162190807535` SUCCESS，PR merge-ref checkout `c85445f9f1086d84dd4e3a9e8243dc7d431e101b`，preflight pass，829 tests / OK，manifest 29/0/1；Freshness Run `52431188164` / Job `162190807845` SUCCESS，28 ahead / 0 behind。
- **复核纠偏**：新增两个负向测试虽存在于文件，但被放在 `if __name__ == "__main__"` 保护块之后，unittest discovery不会加载；因此829项通过不包含这两个新测试。已将它们移入测试类、main guard之前。
- **待验证**：修复后新HEAD应重新执行preflight、全量测试和freshness；需确认测试数上升至831并且新负例实际执行。旧829项回执只作历史证据。

## 2026-12-29｜MAI-ACCOUNT-003/004/005候选设计当前验证回执（10:15 Asia/Shanghai）

- **当前PR #293 HEAD快照**：`6117e82b4ebd836c35e5b3fe9aa43a49265e6c15`；base main `b5fdb2ea8ac4ade9927e63ebdee01286958618fb`；compare 29 ahead / 0 behind；Draft/Open/Unmerged。
- **验证**：Run `52431417541` / Job `162191595678` SUCCESS；PR merge-context checkout SHA `e719219fc3e2b68d106418588ca78fdb497873e9`，expected PR head匹配；preflight pass、missing_rule_markers=[]、831 tests / OK、manifest 29 units / 0 errors / 1 warning。Run `52431417537` / Job `162191595208` Freshness SUCCESS，base_behind_main=0、head_ahead_base=29、head_behind_base=0。
- **测试覆盖纠正**：两个多AI隐私边界负向测试已从main guard之后移入测试类；831项计数比前一HEAD的829项增加2，证明测试发现路径已修正。
- **本轮设计成果**：新席位启动读取范围扩展到蓝图39.9–39.12、共享池契约6–10及隐私审查档案；PR #57只作为选择性复用参考；raw_opinion不得进入公开runtime-data；新增preflight必需文件/marker和负向测试。
- **状态边界**：PR仍Draft/Open/Unmerged；这是PR merge-context沙箱测试，不是main合并、生产运行或外部AI执行。真实身份认证、私有持久化、物理输入隔离、盲测编排、自动收集和后续表现追踪仍未实现。
- **保护范围**：未改main、runtime-data、共享池JSONL、PR #57、外部AI账号、生产调度/Secret/通知/交易或U08；未向其他AI派发任务。

## 2026-12-29｜PR #39/#57原分支隔离执行回执
- 执行时间：2026-12-29T10:26:54Z
- gpt/company-multiunit-blueprint-20261223: result=quarantined, status=quarantined, archive_ref=archive/quarantine/pr-39-gpt-company-multiunit-blueprint-20261223-bc306ca4, archived_sha=bc306ca446707fa356c6c34b7980ee334f3682da, quarantined_at=2026-12-29T10:26:42Z
- gpt/u26-ai-unit-comparison-20261223: result=quarantined, status=quarantined, archive_ref=archive/quarantine/pr-57-gpt-u26-ai-unit-comparison-20261223-2f08d9b2, archived_sha=2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb, quarantined_at=2026-12-29T10:26:42Z
- 只处理PR #39/#57两个精确allowlist条目；其他manifest条目未触碰。
- 原分支ref在精确SHA归档并回读确认后删除；archive/quarantine副本保留50天。

## 2026-12-29｜一次性分支删除写入口已撤除
- PR #39/#57 quarantine执行成功，原ref 404，归档SHA一致，50天保留。
- 一次性workflow `.github/workflows/branch-quarantine-apply-pr39-pr57.yml`在PR #310删除；常驻quarantine workflow仍只读。
- 不保留通用contents:write删除入口；未来删除需重新授权、重新审计和临时单独部署。


## 段 108 证据驱动升级｜U30 投产准入核销（U30_PRODUCTION_ADMISSION_RECONCILIATION_001）

Owner 04:58「以上问题，你需要同时解决啊，不解决这个，U30还是无法实际投产啊」：段 105 的 3 个 gate 曾硬编码为 `not_observed` / `UNKNOWN` / `UNKNOWN`，段 106 只看 coverage 键，段 107 只补汇合视图，**判读链未闭环**。本段同时做两件事：① 在 `ci/u30_mainline_admission_audit.py` 内新增 `evidence_driven_phase_status`，把三项状态改为从 U30 蓝图文本标记判读（实测 `ci_synthetic_fixture_only` / `license_not_verified` / `not_started`），`static_status_eliminated=true`，段 105 守卫同步期望键集并新增 2 条禁止硬编码回归的静态守卫；② 新增 `ci/u30_production_admission_reconciliation.py`，把段 105/106/107/108 四张只读视图合成一张核销表，9 个 gate 各带 `evidence_source` / `evidence_tier` / `evidence_state` / `requires`。唯一契约 `docs/U30_PRODUCTION_ADMISSION_RECONCILIATION_CONTRACT.md`。

**证据驱动判读链已闭合，物理投产前置未到达**：`production_readiness.status=not_adjudicated`、`owner_authorization_required=true`，六项前置为 Owner 单独授权、P2 许可、P7 评审、U30 自然回执、G3 微信实收、G5 稳定性验收；不得以文档、契约、测试或只读视图代替生产验收（§47.6 G5 / §47.8）。`adjudication=none`、fail-open、双负向：既不把硬编码已消除/四视图已汇合报成 U30 已投产，也不因仍缺证据判代码未合入/部署失败/违规。不改 `registry.py`/`PLANNED`/`ci/run_group.py`/单元代码/三层白名单/调度/cron/Secret/Runner/通知/交易/U08/`runtime-data`，不注册 U30、不启动 P6/P7，不 `run_now`/dispatch/rerun/cancel。



## 2026-12-31 04:56 +08｜U30 P3 U14日K响应矩阵只读接线（PR #473）

- **当前main基线**：`7d7f465339495583eeaab7cba7e6b0ccefb52711`（已含PR #470投产准入/交付链对齐、PR #449通知回执相关性审计）。
- **复核结论**：main已有K线诊断纯函数，但此前没有从U14 manifest读取个股/基准K线，也未在 `analyze_u30_inputs` 输出矩阵；旧PR #422含多文件继承变更且落后主线，不整支合并。只移植唯一缺口到当前main。
- **增量实现**：只在U30既有入口增加manifest白名单读取、矩阵覆盖状态和非PIT诊断输出；只读现有事实，不请求、不回填、不写入；回放跳过当前成员K线；矩阵不进入watch/评分/排名/推荐。
- **历史验证**：早期代码HEAD `6a460b3b4a64fb4f0ecde07398c90a9503255ccc` 曾有2756 tests / OK；本次基于新main重建，需以PR #473最终精确HEAD重新跑全量CI，不复用旧绿灯。
- **真实数据缺口**：runtime-data HEAD `9bcf8ef81c5325523a483092b2a91892baf74265`（递归树1051项）有177种个股K线fact路径，无 `market_kline_daily_sh000001`；U14当前K线universe仅由market_all股票列表组成，不含指数基准。当前矩阵基准状态必须为 `benchmark_fact_missing`，所有窗口UNKNOWN；不使用indexes实时快照伪造日K。
- **边界**：EOD 15:00仅为保守日期代理，不是供应商真实发布时间；`pit_eligible=false`；P2成员许可/原子快照、U14指数K线来源与单位/时间资格、P5严格PIT、P7生产评审仍未完成。U30仍未注册、未调度、未生产运行。

## 2026-12-31 04:56 +08｜E-163跨日afterhours补跑目标日错位（PR #475）

- **实证**：Run `52809554166` / Job `163467477528`（12/31 02:08 +08，GitHub schedule，SUCCESS），`group=watchdog`、`target_day=2026-12-30`、`phase=premarket`、`catchup_plan=[afterhours]`；U27生成`reports/closing_brief_2026-12-31.md`，但目标日应为12/30。
- **安全边界**：`notification_report_outbox_status=not_queued`、reason=`report_window_before`，凌晨报告未入队；这不是provider accepted、设备实收或外部Work dispatch。未改cron/Secret/Runner/收件人/通知窗口。
- **根因**：`run_group.catchup_plan`按target_day选前一交易日，`run_units`没有传target_day，`u27_display.analyze`直接`today_str()`，导致报告日期漂移。
- **状态更新（2026-12-31）**：上述PR #475候选已合并main（merge commit `68ead3e1166cf04bbfbf650fca8c91b1b2689bbf`），精确main树全量2868 tests / OK；自然跨日生产回执仍待观察。

## 2026-12-31｜第一阶段报告与通知：PR合并及main回归

- **已合并**：PR #474（E-163本地日志不可用状态与27-slot审计修正），merge commit `afdc850d1ec6ac1571f6980434c07c2c2ab2f9ac`；PR #475（watchdog跨日target_day仅传U27），merge commit `68ead3e1166cf04bbfbf650fca8c91b1b2689bbf`；PR #477（U27底层事实日期、完整source_timestamp与quality_status新鲜度校验），merge commit `753608fdc3c3e71cee6c0b2055f3227bd3f31823`。
- **最终main**：`753608fdc3c3e71cee6c0b2055f3227bd3f31823`；最终main tree `0215ffb51bf6fd44462c0cc979a0fc136baeeb8b` 与 PR #477 精确HEAD全量测试tree相同。
- **沙箱验证**：unit-tests 2868 tests / OK；notification-safety SUCCESS；receipt-lineage SUCCESS；branch freshness SUCCESS；main push只读audit SUCCESS。PR #474测试日期夹具相关测试包含在最终2868项回归内。
- **代码行为**：U27优先使用runner传入的target_day；来源新鲜度必须核对输出data_date、底层fact_ref.data_date、完整source_timestamp和显式quality_status=ok；日期越窗为stale，缺失/非ok为unknown；盘前上一交易日仅由本地交易日历确认后接受。
- **未改生产边界**：未改Cron、外部触发器、Runner权限、Secrets、收件人、双重opt-in、报告窗口或发送策略；没有人工dispatch或手动发送。
- **生产待验证**：下一次自然08:40盘前报告及自然跨日watchdog补跑，核对报告日期、有效来源、outbox和provider最终回执；设备实收仍UNKNOWN。自然运行前不得将代码合并/CI通过写成生产验收完成。
- **复查入口**：`docs/self_learning/2026-12-30-u27-report-window-delivery.md`、`docs/audit/2026-12-30-u27-report-and-external-dispatch-gap.md`、`docs/DOCUMENT_AUTHORITY_INDEX.md`。


## 2026-12-31 11:30 +08｜schedule 整仓投递丢失定位、四组补跑与早报豁免补发（E-166）

- **Owner 反馈**：昨日修复的早盘/尾盘/盘后推送今晨仍未收到，含集合竞价；授权继续迭代并授权 Owner 决策。
- **定位（证据链）**：今日 388 次 Actions 运行全部为 pull_request/workflow_run 事件，`xiaoyi-scheduled-run` schedule 运行为零（08:40 premarket、09:20 auction、09:35/10:05/10:35 intraday、10:15 daily、10:25 prelayout、07/27/47 watchdog 全部未触发）；`market-calendar-watch`（*/30）全天仅 00:47:53Z 迟到一次；全部 workflow active、无积压；07:53 自然 watchdog Run `52865694560` SUCCESS 证明昨日合并代码（`753608fd`，2868 tests）运行路径正常。结论：GitHub 平台 schedule 事件整仓投递丢失（`scheduler_platform_delivery_loss`，E-163 同指纹更大规模），报告从未生成，通知层（vars 双开/secrets 齐全）无异常。
- **补救回执（Owner 授权）**：
  1. 11:02 dispatch watchdog Run `52889981136` SUCCESS：`catchup_plan=["premarket","daily","prelayout","intraday"]`，20 单元执行（15 success / 5 partial），生成 `reports/morning_brief_2026-12-31.md`。
  2. 11:06 盘中候选观察推送 PushPlus accepted（outbox `f884fb6b…`，api_code=200）。
  3. 早报窗口（08:30–08:55）已过：按 12-30 Owner 豁免先例建 `ops/u27-report-resend-20261231`（Run `52891770722` SUCCESS），PushPlus api_code=200 / `final_status=accepted` / receipt_id `124227e00f8b4506b730c559296960f1`，回执已持久化 main。
  4. auction 组出窗不补（09:20–09:40），当日集合竞价观察为唯一不可恢复项，已如实告知 Owner。
- **当日兜底**：小艺Work 侧重建六个一次性兜底时点（11:36/13:06/13:36/14:06/14:37/15:12，Asia/Shanghai），dispatch group=watchdog；尾盘 close_watch（14:30–14:59）与盘后 closing（15:05–15:30）报告均在窗口内。
- **缺口与迭代**：E-163 所建外部兜底触发器随实例重置静默丢失（`external_fallback_not_durable` 新指纹）→ 固化 `docs/ops/external-alarm-runbook.md`（新实例 5 分钟重部署 + 兜底存在性自检）；错误条目 E-166、指纹与自我学习档案 `docs/self_learning/2026-12-31-schedule-outage-remediation.md` 已同步。
- **证据边界**：provider accepted ≠ 设备实收；设备实收待 Owner 确认；尾盘/盘后回执与 GitHub schedule 通道恢复情况待观察。未改生产 Cron/Secret/Runner/收件人/通知开关/策略阈值/U08。

## 2026-12-31 12:05 +08｜E-166 根治：自愈守卫 + 报告窗口放宽 + 报告编号排序（Owner 授权第二轮）

- **Owner 反馈**：补发早报手机已收到（设备实收确认）；但"为啥每次都要手动补发？你应该找到原因"；报告"来源单元都是乱的"。
- **根因**：① 旧报告窗口过窄（morning 08:55 截止），平台 schedule 延迟即过窗，补跑报告系统性 expired_window，必须人工豁免——结构性放大平台投递丢失；② 旧 ORDER 为编辑顺序、单元编号跳跃，观感"乱"（PR #456 修的是数值渲染，排序从未修过）。
- **修复（分支 fix/schedule-self-heal-and-render-order-20261231）**：
  1. 新增 `ci/schedule_guard.py`（纯函数 guard_reason + 8 回归测试）与 `.github/workflows/schedule-loss-guard.yml`：由 workflow_run（Branch quarantine eligibility audit）与 push(main) 触发的工作日 08:25–16:10 活性检查，scheduled-run 失活 >30 分钟即用 GITHUB_TOKEN 自动 dispatch watchdog——平台 schedule 断崖时由 PR 活动心跳自动补跑，人工退出链路。
  2. `core/notifications.py` 报告窗口放宽：morning 08:30–09:40、close_watch 14:30–15:10、closing 15:05–16:00（仍仅当日/交易日），配合守卫 30 分钟阈值实现迟到补跑自动送达，不再人工豁免。
  3. `units/u27_display.py` ORDER 改单元编号升序（u01→u23）。
  4. 指纹 map 登记 E-166（`scheduler_platform_delivery_loss` + 新指纹 `external_fallback_not_durable`）。
- **验证**：本地全量 2876 tests / OK；PR 精确 HEAD CI 后合并。生产验收待 2027-01-04 交易日自然/模拟断崖回执。
- **边界**：不改生产 Cron 表达式、Secret、Runner、收件人、通知开关、U08；GITHUB_TOKEN 为 workflow 内置短期 token，无新增凭证。

## 2026-12-31 18:00 +08｜E-163/E-166守卫HTTP失败关闭与27槽位精确审计（PR #490）

- **基线**：main `77e5ce032acddeb827a26be5d0861b9357988455`；PR #490从当前main独立建立，未继承PR #484的runtime report/outbox/lock变更。
- **缺陷**：当前main的`ci/schedule_guard.py`只检查curl退出码，不校验HTTP状态与响应schema；GET 403/5xx可能被误当作空运行列表，POST错误可能被误报为dispatch成功（Issue #481）。
- **增量修复候选**：自然活性只认`event=schedule`；GET HTTP 200 + workflow_runs list；dispatch HTTP 204；不确定性fail-closed；外部兜底审计按27个精确北京时间槽位输出missing/duplicate/unexpected；runbook区分持久cron与一次性恢复位、移除聊天PAT与/tmp凭据指示，并与main实际报告窗口一致。
- **调用接线**：schedule guard、两组回归测试、runbook与学习档案已加入`.github/workflows/test-pre-layout.yml`精确paths；AGENTS/README统一到`20,30,50 8-16 * * 1-5`。
- **生产证据**：Run `52941413498`为迟到的自然`schedule`事件，实际group=`prelayout`、status=`skipped`（已有完整终态回执）、U27 outbox `deferred=1`；不代表尾盘报告新生成/推送。小艺Work宿主cron/脚本/凭据元数据仍不可读，持久外部cron状态UNKNOWN。
- **合并回执**：PR #490 已合并（2026-12-31 18:07 +08）；精确 HEAD `6a462654825bcceacb0609b64f1f3d9219c093cf`，merge commit `49934a57949d9297d5ee358dc4b243e524f8ab24`。合并前 main 与 PR 比较 `ahead=2 / behind=0`；U28 pre-layout Run `52943987010` SUCCESS（Job `163916927665` 全部步骤 SUCCESS；PR 描述记录 2902 tests OK、manifest 29/0/2），U27 notification safety Run `52943987029` SUCCESS，branch freshness Run `52944300691` SUCCESS。11个变更文件已回读；无 reports/runtime-data/outbox/lock/secret 变更。
- **状态边界**：代码、测试、运维手册与学习记录已合入 main；不改生产cron、Secret、Runner权限、通知配置、runtime-data、报告outbox或交易策略。宿主27槽位cron/脚本/凭据元数据仍 UNKNOWN；需自然槽位本地日志+GitHub Run双回执，且下一次自然U27 close报告分别验收；provider accepted仍不等于设备实收。

## 2027-01-01｜第一百二十九段：U31 最终综合审核与特别推荐职责定案（U31_FINAL_RESONANCE_SPECIAL_RECOMMENDATION_001，署名：混元英钊）

- **Owner 最新指令**：U31 是最终综合审核与特别推荐单元；它结合所有小单元，无论未来增加多少；只对每个单元已经发布的输出做事后综合评分，综合分只属于 U31 自身。
- **永久架构边界**：U01–U30 及未来 U32+ 均独立研究、独立评分、独立出票。U31 不参与、不修改、不控制任何上游评分机制、候选、票箱、阈值、策略、调度；不写回、不门禁、不等待、不催办、不阻塞、不回流。U31 可在自身结果中评分、排序和输出特别推荐，但不替代上游原始分数。
- **动态范围**：废止“永久固定 U01–U30”的目标口径，改为动态发现所有已注册、独立业务单元的合格公开输出；U31 自身及纯治理/工具组件排除。新单元无需修改固定前缀常量即可纳入。
- **U08 隐私**：不得读取任何私有持仓/账户/成本/数量/交易计划；只有经明确公开并白名单净化的最小公共回执可被消费，否则排除并标 UNKNOWN。
- **评分目标**：四周期 100 分制，宏观政策、产业景气、资金流动、市场技术各 25 分；资金周期另设特别推荐准入条件以体现资金优先。来源独立性、跨单元重合和反证用于置信度/风险，不以单元数量冒充独立证据；UNKNOWN 不当零、不以缺失维度归一化虚增总分。
- **特别推荐**：正式推荐证据、来源独立性、四周期可评分完整度、资金条件和风险约束同时满足才可输出；不设数量配额。初始阈值必须历史回放/样本外验证，未验证前标 experimental。
- **现状对账**：PR #532 当前分支仍含只读矩阵原型及旧的固定 U01–U30 到达口径；本段是最新目标决议，不表示代码已实现。代码仍需重构动态发现、正式票/观察票分层、U08 公共回执净化、四周期评分与特别推荐守卫。未核实最新精确 HEAD CI 前不宣称通过；未注册、未调度、未部署、未生产验收。
- **实施顺序**：先契约/蓝图一致化，再按新目标改代码与守卫；历史回放及样本外验证通过后，再单独申请注册/调度/部署。不得复活 PR #519 旧中央加权实现。


## 2027-01-01 10:48 +08｜U31 正式推荐票与观察票分层纠偏（PR #532）

- **复核发现**：架构决议与契约要求观察票（watch/pending/early_watch）不得冒充正式推荐票，但原型 `_ticket_arrival()` 仍按全部 `PICK_BOXES` 统计到达；此前 `STRONG_BOXES` 仅作敏感性对照。这会把观察票误报为正式票到达。
- **增量修复**：正式推荐票到达改为仅统计 `STRONG_BOXES`（recommend/candidate/confirmed/active）；观察票仍保留在矩阵中，并新增逐单元 `formal_recommendation_symbol_rows` / `observation_symbol_rows` 与三态观察结果。未改上游输出、策略、票箱、阈值或调度。
- **回归守卫**：新增/调整测试，明确 U03 只有 watch 时仍显示为观察证据，但不进入 `published_ticket_units` / `received_declared_prefixes`；同步更新契约历史口径说明。
- **远端证据**：PR #532 精确 HEAD `1111c92ef195c9bb6597ba89d62f50480b365fe6`；U28 pre-layout tests Run `53078050020` SUCCESS；U27 notification safety Run `53078049957` SUCCESS；branch freshness Run `53078050028` SUCCESS。三项均对应上述精确 HEAD。
- **范围/状态**：只读矩阵票种口径修复已提交并通过上述 CI；PR #532 仍 Draft、未合并。U31 四周期评分、特别推荐、动态注册发现与来源 lineage 仍未实现；未注册、未调度、未部署、未生产验证。


## 2027-01-01 11:06 +08｜U31特别推荐门槛修订：任意2/4周期即可基础特别推荐

- **Owner最新决议**：U31不是要求四周期全部共振才推荐。上游候选已由多个独立业务单元预筛，U31基础特别推荐门槛调整为四周期任意2/4个不同周期具备可核验、方向明确的正向共振。
- **层级**：3/4周期正向且资金正向、来源独立与市场接受度较强 →「特别推荐·强化」；4/4周期正向且资金认可强、技术响应和风险验证均优 →「特别推荐·最高层」。四周期全满足只作为最高层条件。
- **资金原则**：基础2/4不强制必须包含资金周期；资金正向提高置信度/层级；明确强负向资金、重大风险或关键反证可否决/降级；资金UNKNOWN不等于不认可，但需披露并限制最高层级。
- **证据约束**：两周期必须是不同周期、不同有效证据链；观察票不计正式推荐支持；同一消息或底层来源不能拆分凑数。UNKNOWN不填零、不归一化虚增总分；两周期可判层级，但不得伪造完整四周期总分。
- **文档已更新并回读**：PR #532 分支契约和U31单元蓝图；PR #525 分支31单元演进蓝图和一览表；PR #533 分支 docs/blueprint.md §49。三PR均未合并。
- **实现状态**：代码与测试仍明确守护当前只读矩阵原型不输出评分/排名；本轮没有伪造评分实现。原因是现有矩阵对宏观政策、产业景气、来源lineage的可核验结构尚不完整，贸然给出两周期判断会把新闻线索/板块同名匹配当成正式周期证据。下一步先补四周期证据映射与反例测试，再实现纯函数决策器和回测。
- **未完成**：代码决策器、四周期事实映射、动态注册单元发现、供应商/raw-source lineage、历史回放与样本外验证仍未完成；U31未注册、未调度、未部署、未生产验证。


## 2027-01-01 11:18 +08｜U31两周期推荐纯函数策略已实现并通过CI
- **实现**：新增 core/u31_recommendation_policy.py，纯函数 classify_u31_recommendation()；输入为已经规范化、可核验的四周期评估，不抓取数据、不推断周期归属、不计算总分、不写上游。
- **规则**：2个不同周期的正式支持、已验证独立供应商和raw-source lineage即可基础特别推荐；同供应商或同lineage不能重复计数。3/4+资金正向+市场接受度可强化；4/4+强资金+市场接受度+技术响应可最高层。强负向资金、重大风险、关键反证否决。UNKNOWN不当正负、不计算分数。
- **测试**：新增13项隔离测试，覆盖2/4、3/4、4/4、1/4、同供应商重复、同lineage重复、观察票、强负向资金、重大风险、关键反证、UNKNOWN、无效lineage、上游不变。
- **精确HEAD**：PR #532 HEAD b23e8d1735eabd5ef2b410f9851ff54a79b8baaa；unit-tests Run 53079481122 SUCCESS（日志全量 3091 tests / OK，含13项新测试）；notification-safety Run 53079481188 SUCCESS；freshness Run 53079481133 SUCCESS。
- **边界**：这是已验收的纯策略判定器，不代表已接入 U31 当前矩阵输出。四周期事实映射、动态注册发现、lineage可信输入构建、历史回放/样本外验证仍待完成。未注册、未调度、未部署、未生产验证。


## 2027-01-01｜U31跨单元异构理由融合深化与正式触发纠偏

- **Owner最新澄清**：U31基础特别推荐入口不应只按两个四周期判断；同一股票至少两个不同合格业务单元正式触发，即进入基础特别推荐审核。妖股雷达+市场生态、老龙头复活+资金、遗漏扫描+技术等异构组合不要求先映射到两个不同周期。
- **职责分离**：单元共振主线负责识别不同专业单元的正式发现；四周期（各25分）作为并行解释/评分和层级增强支线。单元触发数、理由数量、事实来源数分别核验。
- **U31独有能力**：保留原始专业理由；跨单元去重、互补提炼、冲突识别、风险审查、最终综合解释/评分/排序/特别推荐。不得复制上游选股模型或回写控制上游。
- **实现增量**：新增 docs/U31_CROSS_UNIT_SYNTHESIS_ARCHITECTURE.md、core/u31_unit_convergence_policy.py、tests/test_u31_unit_convergence_policy.py（11项测试），并同步U31契约、单元蓝图和自我学习记录。
- **矩阵纠偏**：新增 formal_unit_count / formal_unit_ids / observation_only_units；正式共振候选按正式单元数>=2，不再把含观察票的总 unit_count 当正式触发数。新增一个正式单元+一个watch单元不得形成正式共振候选的回归测试。
- **验证**：unit-convergence纯函数和11项测试在PR #532 HEAD 84e5968172c4cb2dc3345b5487e9df0a8c84a2f4 对应Run 53080192133 全量 3102 tests OK；后续矩阵计数纠偏提交在该Run之后，当前最新HEAD 575759664ce0c51c927a2d128a08221c4434e981 尚无对应CI回执。
- **状态**：PR #532保持Draft、未合并；单元共振纯函数尚未接入矩阵真实输入/输出；动态注册发现、真实schema归一化、lineage builder、理由融合引擎、综合评分与历史回放/样本外验证未完成；U31未注册/调度/部署/生产验收。


## 2027-01-01｜U31跨单元异构理由融合：全局口径统一（Owner最新确认）

- **最终定位**：U31是全系统跨单元精华再提炼层，不是另一个专业选股器，也不是简单投票器。上游单元独立研究/评分/出票；U31保留原始理由，跨单元去重、互补提炼、冲突识别、风险审查，形成U31自身综合解释/评分/排序/特别推荐。
- **基础特别推荐唯一入口**：同一股票至少两个不同、合格、独立业务职责单元正式触发，且无重大风险/关键反证否决，即输出基础特别推荐。妖股雷达+市场生态等异构组合成立；不要求两个周期、不要求四周期齐全、不要求不同底层事实来源。
- **票型与独立性**：watch/pending/early_watch不计正式触发；同一单元多理由/多票箱/多文件只计一个单元。单元身份/职责独立性与事实来源独立性分轴；两个单元共享底层来源仍是两个策略发现，但必须标记shared，不得虚增独立事实或置信度。
- **四周期**：宏观政策、产业景气、资金流动、市场技术各25分，保留为并行解释/评分/风险与强化支线；不能成为基础特别推荐唯一门槛。UNKNOWN不补零、不缩小分母虚增总分。
- **层级**：2个合格单元正式触发＝基础特别推荐；3+单元仅为强化候选，仍须理由互补、市场接受度和事实质量/资金响应支持；最高层须资金认可、技术响应、风险验证及历史回放/样本外验证。验证前标experimental/unvalidated。
- **权力/隐私边界**：仅影响U31自身输出；不写回/覆盖/命令/门禁/阻塞/回流上游。动态发现未来U32+合格单元；U08私有数据不读取。
- **文档统一**：已更新 docs/blueprint.md §48.7、SYSTEM_OVERVIEW.md §8、U31契约、U31单元蓝图；PR #525候选蓝图补充稿§10、改造矩阵§H、接手README和全系统审计稿同步同一口径。
- **代码状态**：PR #532已有单元共振纯函数、四周期纯函数、正式票计数纠偏和测试；纯函数仍未完整接入真实矩阵决策编排，动态注册发现、理由融合引擎、lineage builder、历史回放/样本外验证、注册/调度/部署/生产验收未完成。
- **验收边界**：本轮之前PR #532 HEAD 83619654374ba311056c4ed7d4f6778b01571156 的U28全量3103 tests通过，U27通知安全全量3103 tests通过，freshness通过；本轮文档提交后HEAD会变化，以上Run不覆盖后续文档提交，必须重新按最新HEAD验收。PR #532仍Draft/未合并。


## 2027-01-01｜U31最终口径核验补记：全单元票齐不是推荐门槛

- 回读发现独立选票注册准入核验器的旧G03把“全部声明性前缀票到齐”写成准入要求，与Owner最新“无需所有单元票齐、不等待不阻塞”的规则冲突。
- 已修正 G03：ticket_arrival 仅报告覆盖率；部分到达也标记为 evidence_observed；requires 明确“不要求所有单元票齐，不是特别推荐/注册前置条件”；basis 明确 never gates U31 special recommendation/registration。
- 新增第17项回归测试 test_17_partial_ticket_coverage_is_descriptive_not_a_gate；修正票覆盖测试名为10/30，与实际夹具一致。
- 独立选票注册准入契约同步：G03由旧的“需全部到齐”改为只读覆盖描述。M-00 ticket_arrival原型字段仍保留历史描述性范围，不再作为推荐/注册门槛。
- 精确HEAD 6286971b6e4cc26e3041b1a326951a17ea184360：U28 unit-tests Run 53081361689 SUCCESS，日志 Ran 3104 tests in 9.556s；U27 notification-safety Run 53081361760 SUCCESS；freshness Run 53081361725 SUCCESS。该Run覆盖本轮G03修正与17项独立选票守卫；之后仅测试名称和本段进度记录若再提交，必须按新HEAD重新验收。


## 最新精确HEAD验收与基线漂移（2027-01-01）

- 当前PR #532 HEAD：2365cd2f16bbd974729b87781d074a3f451b6b73。
- U28 unit-tests Run 53081528780 / Job 164372157006：SUCCESS，日志确认expected_pr_head_sha=2365cd2f16bbd974729b87781d074a3f451b6b73，3104 tests；新增 test_17_partial_ticket_coverage_is_descriptive_not_a_gate 与 test_12_ticket_coverage_basis_reports_10_of_30 均通过。
- U27 notification-safety Run 53081528749 / Job 164372156824：SUCCESS，3104 tests。
- Freshness Run 53081528757 / Job 164372157042：FAIL，原因是main在PR事件基线后新增提交 b08537819df447d9e58ed2a20bb848d28126f04e（仅reports/notifications/outbox/.worker.lock运行锁快照），PR #532 base仍为1c00bf1c24186d89a49ce28fbf1c2ea7f3b0a7a8，head相对main落后1；日志 event_base_sha_stale=true。不是U31单元测试失败。
- 全仓freshness audit同时观察到37个旧PR分支落后/分叉（包括PR #533等），不是本PR单独造成。未强制更新、未改写runtime-data/运行锁、未force-push；保持Draft，等待安全集成基线方案。
- PR #525当前HEAD d4ea0bf0626cd91b0da8d55964a74c6f0c8aff7e，main比较ahead54/behind1；其Freshness同样因main新增b085运行锁快照而基线过时。候选蓝图/矩阵文档已远端回读。


## 最新HEAD复验（2027-01-01 03:24Z）

- PR #532 HEAD：a94c2c1bd8f19e5a57ee4c4fcd99e0db6f4f0aba。
- U28 unit-tests Run 53081775930 / Job 164372966101：SUCCESS；expected_pr_head_sha精确匹配a94c2c1；3104 tests；新增G03非门禁测试与10/30覆盖fixture测试通过。
- U27 notification-safety Run 53081775900 / Job 164372966313：SUCCESS；3104 tests。
- Freshness Run 53081775899、53081780345：FAIL；PR事件base 1c00bf1c...落后live main b0853781...一个提交，新增提交仅改reports/notifications/outbox/.worker.lock运行锁快照；全仓stale PR审计也观察到37个旧PR。未改运行锁、未强制同步、未force-push。
- PR #532代码/测试状态为通过；分支基线状态为落后1；仍Draft/未合并。U31未注册/未调度/未部署/未生产验收。


## U31风险核验显式状态修正（2027-01-01）

回看单元共振纯函数发现一个默认值歧义：major_risk=False / key_counterevidence=False 若未显式证明风险核验完成，可能把“尚未检查”误当成“确认无风险”。现新增 risk_review_verified：
- 两个正式合格单元触发但风险核验未完成/UNKNOWN：输出 special_pending_risk_review，保留共振事实，不误报最终特别推荐。
- 风险核验已完成且无重大风险/关键反证：输出 special。
- 已确认重大风险/关键反证：U31自身输出 not_recommended。
风险核验只是负向保护，不要求多凑周期、额外正向信号或全单元票齐。
新增1项测试，单元共振纯函数测试从11项增至12项；旧HEAD 84e596...上的11项/3102 tests记录仅为历史回执，不覆盖本次风险状态改动。


## U31风险核验显式状态精确HEAD验收（2027-01-01 03:28Z）

- 当前PR #532 HEAD：b5020b62791d74f658740269467e253c4f8861c1。
- U28 unit-tests Run 53082238372 / Job 164374475660：SUCCESS；expected_pr_head_sha精确匹配b5020b6；3105 tests；新增 test_two_units_wait_for_explicit_risk_review_not_cycle_completion 通过。
- U27 notification-safety Run 53082238355 / Job 164374475695：SUCCESS；3105 tests；新增风险状态测试通过。
- Freshness Run 53082268883 / Job 164374573405：FAIL；PR事件head精确匹配b5020b6，但PR事件base 1c00bf1c...已落后live main b0853781...，event_base_sha_stale=true。仅运行锁快照提交造成behind=1；未强制同步/force-push/修改运行锁。
- 风险核验的规则代码已测试通过；动态注册/输出归一化/理由融合/lineage/真实决策编排仍待完成；U31仍未注册、调度、部署或生产验收。


## 注册清单驱动的矩阵决策适配层（候选实现，2027-01-01）

新增 core/u31_matrix_decision_adapter.py 与 tests/test_u31_matrix_decision_adapter.py（14项测试）。适配层接收现有只读治理清单（由调用方提供）和U31矩阵快照，按注册unit_id、非私有状态、日期合格已加载输出及STRONG_BOXES正式票契约生成逐标的单元触发；watch/pending/early_watch不计正式触发；未注册输出拒绝；U08排除；清单中未来U32+自动识别。它只生成候选层结果，不修改原矩阵/上游、不生成综合分/排名、不注册/调度。

边界必须明确：
- raw-source lineage仍为UNKNOWN；matrix source_refs不能冒充raw-source lineage，独立事实来源不虚增。
- 未提供逐标的风险回执时，两个正式单元触发保留为special_pending_risk_review；风险回执必须有review_id、reviewer_id、匹配data_date和非空evidence_refs才通过结构检查。
- 当前回执仅做schema/date/evidence-reference结构检查，**不等于验证reviewer身份或实际读取核验引用证据**；生产级风险事实核验/来源认证仍未完成。
- 适配层尚未接入U31正式CLI/工作流/生产输出；治理清单由调用方传入，不触发registry、调度、运行时写入。


## U31矩阵决策适配层精确HEAD验收（2027-01-01 03:36Z）

- 适配层：core/u31_matrix_decision_adapter.py；测试：tests/test_u31_matrix_decision_adapter.py（14项）。
- 功能：消费调用方提供的只读治理manifest与矩阵快照；正式票按STRONG_BOXES；观察票不计；未注册输出拒绝；U08排除；未来U32+可由manifest动态发现；同一单元多票箱只计一次。
- 风险：未提供逐标的风险回执时pending；回执须具备review_id、reviewer_id、data_date、evidence_refs结构字段，但当前仅结构/日期校验，不代表reviewer身份或证据内容已认证。
- 来源：source_refs不冒充raw-source lineage，原始来源链继续UNKNOWN；未接U31正式CLI/工作流/生产输出，不注册/不调度。
- 精确HEAD c52ac7ca3520faea187d2ee2f154127dc4adf546：U28 Run 53083072578 / Job 164377111861 SUCCESS，3119 tests；U27 Run 53083072589 / Job 164377111493 SUCCESS，3119 tests。新适配层14项测试全部通过。
- Freshness Run 53083072574 / Job 164377111640 FAIL：PR事件head精确匹配，但live main在base之后推进到89a553a6343a919fc9a9cb0e00b86fe46e9fa2ff，新增提交仅改reports/notifications/outbox/.worker.lock；PR base 1c00bf1c...落后2。未修改运行锁、未强制更新/force-push。


## U31 P0-02职责资格与公开票行schema第一轮（2027-01-01，最新覆盖）

### 已实现的候选代码
- 各注册单元类显式声明 `u31_eligibility_class`；`UnitBase`默认`unknown`。治理manifest动态读取`registry.UNITS`并派生`u31_formal_ticket_eligible`，不使用U01–U30静态ID资格白名单。
- 当前U01–U29角色审计结果：`independent_business`为U01/U02/U03/U04/U06/U07/U09；`independent_research`为U28；U05为`context_only`、U13为`evidence_only`、U08为`private`；其余按主题/公告/风险/数据/支持/观察/复核职责分类。U05当前只发布市场级`ENV:MARKET`，U13当前为资金证据/观察输出，二者不能被U31改解释成个股正式票。
- 新增`U31_PUBLIC_UNIT_TICKET_ROW_001`结构schema：正向正式票和负向`doubted`行均须合法symbol和非空reason；观察票可无reason但须合法symbol；可选字段按类型校验。无效负向行不进入doubt_map，不得错误否决。
- 矩阵的`formal_unit_count`只统计结构合格强票箱，明确标记尚未应用角色资格；最终正式单元计数由`core/u31_matrix_decision_adapter.py`按权威manifest角色、隐私、日期、票箱和stance计算。
- 矩阵source-independence/风险字段仅使用结构合格正向行；负向doubted行单独校验理由；观察票不计正式触发。

### 精确HEAD验收
- PR #532：Draft/Open/未合并；HEAD `064cfba77e72dabfcbb24650dccf35a0c776ad36`；base事件SHA `1c00bf1c24186d89a49ce28fbf1c2ea7f3b0a7a8`。
- U28 Run `53089055796` / Job `164396103939`：SUCCESS，**3157 tests OK**。
- U27 Run `53089055822` / Job `164396103979`：SUCCESS，**3157 tests OK**。
- Core/receipt/public-contract Run `53089055793` / Job `164396103553`：SUCCESS，**3157 tests OK**。
- 治理manifest命令成功，输出29个注册单元、0 errors、2 warnings；artifact `18381481575`回读确认正式票来源候选8个、unknown 0个；两个warnings是既有cron映射告警（U01、U03），不是U31资格错误。
- Freshness Run `53089055802` / Job `164396103823`：FAIL。main已从PR事件base推进5个提交，五个提交均为自动报告运行提交，文件清单仅`reports/notifications/outbox/.worker.lock`。未覆盖运行锁、未force-push、未合并main。

### 未完成与下一步
- 已完成候选层职责分类、manifest资格派生、公开票行结构校验、适配器准入校验；**尚未**把`ci.governance_manifest.build_manifest()`接入U31唯一矩阵CLI/工作流，当前manifest仍由调用方传入。
- 尚未完成风险回执审核者身份认证及引用证据实际读取；raw-source lineage可信构建、理由语义互补/冲突融合、四周期4×25解释/增强层、历史回放/样本外、隔离负测和架构审查仍待完成。
- U31未注册、未调度、未部署、未生产运行/验收；main未改变，所有PR未合并。
- 下一步优先：接通权威manifest到唯一矩阵CLI（只读、无副作用），端到端验证实际输出身份/日期/公开schema；再做风险回执身份与证据读取、raw-source lineage；最后进行历史验证与架构审查。


## U31四周期并行证据层与严格布尔治理（2027-01-01）

### 复用既有并行修复，避免重复开发
- 回读PR #535的四文件独立补丁后，确认它解决两个真实问题：四周期策略不应返回最终`special`；风险/市场接受度/技术响应等标志不能用字符串/整数truthiness冒充布尔核验。
- 将PR #535已有实现复用到PR #532，不另造第二套策略；提交：`d675a357dc417edb995e3d887bdb12b28cd3baf7`。
- `core/u31_recommendation_policy.py`现在只输出`cycle_tier`（cycle_insufficient/support/enhanced/top/vetoed），恒定`recommendation_decision=False`；四周期是并行证据质量层，不再输出最终特别推荐层级。
- `core/u31_unit_convergence_policy.py`现在严格校验风险/增强标志为字面bool；非法值转UNKNOWN/不升级；隐私字段必须严格为`False`；同一单元重复票只计一次，并披露重复行及理由/lineage冲突。
- 测试夹具把正式触发示例从U05（context_only）改为U03（independent_business）；U05只保留观察用途，避免文档/测试示例与角色治理冲突。
- PR #535的代码已被PR #532候选分支复用，但PR #535仍Draft/Open、未合并；为避免重复合并，不得再把#535作为独立功能重复合入，是否关闭/保留由Owner决定。

### 精确HEAD验收
- 代码/测试精确HEAD：`d675a357dc417edb995e3d887bdb12b28cd3baf7`。
- Core/receipt Run `53089963118` / Job `164398987815`：SUCCESS，**3162 tests OK**。
- U28 Run `53089963094` / Job `164398988007`：SUCCESS，**3162 tests OK**；治理manifest命令仍输出29 units、0 errors、2 warnings。
- U27 Run `53089963154` / Job `164398988149`：SUCCESS，**3162 tests OK**。
- d675之后的PR #532提交仅追加契约、单元蓝图、PROGRESS与自学习文档；compare核验无代码文件变化，因此3162项测试证据仍对应完整代码/测试HEAD `d675a357dc417edb995e3d887bdb12b28cd3baf7`。
- Freshness Run `53089963137` / Job `164398988223`：FAIL；仍是PR事件base落后main，main新增5个自动报告提交，唯一变化文件`reports/notifications/outbox/.worker.lock`。未覆盖锁、未force-push、未合并main。

### 当前总边界
- 已完成候选层：U01–U29职责角色元数据、权威manifest角色派生、公开正/负票行结构schema、矩阵与适配器正式票准入、严格bool与重复票冲突披露、四周期并行证据层。
- 未完成：权威manifest尚未由U31唯一矩阵CLI直接构建；风险回执reviewer身份/证据实际读取、raw-source lineage、理由互补/冲突语义映射、4×25真实评分、历史回放/样本外、隔离负测与架构审查。
- PR #532仍Draft/Open，未合并；U31未注册、未调度、未部署、未生产运行/验收。


## U31矩阵CLI直连权威manifest（2027-01-01）

### 本轮推进
- 在`ci/u31_resonance_evidence_matrix.py`新增显式CLI参数`--evaluate-convergence`。启用后直接调用`ci.governance_manifest.build_manifest()`读取当前`registry.py:UNITS`与各单元职责声明，再调用`core.u31_matrix_decision_adapter.evaluate_u31_matrix_candidates()`逐标的评估；不再要求调用者手工提供静态单元名单/manifest。
- JSON输出新增`u31_convergence`及治理摘要；Markdown输出同步展示正式触发单元数、单元ID和U31状态。仍是只读候选评估，不产生总分/排名、不运行上游单元、不触发workflow/cron、不写runtime-data、不修改上游。
- 无风险身份认证时保留`special_pending_risk_review`；raw-source lineage保留`unknown_not_inferred`。这两项暂时越过为UNKNOWN/pending，不阻塞矩阵CLI主链；保留独立后续任务。

### 精确代码/测试HEAD验收
- PR #532代码/测试HEAD：`82e2d51b893d189b37226639936a6c98d16af851`。
- Core/receipt Run `53101162029` / Job `164434254619`：SUCCESS，**3164 tests OK**。
- U27 Run `53101162014` / Job `164434254628`：SUCCESS，**3164 tests OK**。
- U28 Run `53101162017` / Job `164434254858`：SUCCESS，**3164 tests OK**；治理manifest回执`units=29 errors=0 warnings=2`。
- 新增`tests/test_u31_matrix_cli_integration.py`端到端CLI接线测试：实际调用治理manifest builder，隔离矩阵夹具两张合格正式票输出`special_pending_risk_review`，验证无评分/排名/上游写入。
- Freshness Run `53101162016` / Job `164434254845`：FAIL，PR事件base旧于main，head落后3个提交；截至main `b34bb613fac4b11a43eaa8021d99052fdbae1029`，比较base到main的11个提交只改`reports/notifications/outbox/.worker.lock`。这是运行锁快照漂移，不是代码测试失败；未覆盖锁、未force-push、未合并。

### 下一步（不阻塞）
1. 接入U31自己的只读报告/输出目录和候选解释，不接生产调度。
2. 理由语义互补/重复/冲突结构化，缺证据保留UNKNOWN。
3. 风险回执认证与raw-source lineage独立研发；未完成不阻塞前两项。
4. 四周期4×25评分、历史回放/样本外作为增强支线并行，不替代两单元正式触发入口。
5. 处理PR #525/#533/#534共享文档与分支整合；不擅自合并。

PR #532仍Draft/Open，未合并；U31未注册、未调度、未部署、未生产运行/验收。main未改变。


## U31后续主链复用与分层推进（2027-01-01）

- PR #532在代码HEAD`82e2d51b893d189b37226639936a6c98d16af851`完成的`--evaluate-convergence`是过渡接线，不作为最终第二入口。后续PR #545提供唯一入口`ci/u31_recommendation_entry.py`，内部构建权威manifest，替代临时CLI flag；不重复维护两套入口。
- PR #545 HEAD`44aca2f26120f07e45d6932a4149776a5fbebe35`：U28 Run`53096239316`/Job`164418773739` SUCCESS，3186 tests OK；Freshness当时SUCCESS。
- 回归复核发现#545纯函数较#535版本丢失严格bool/隐私UNKNOWN拒绝/重复票冲突披露；PR #546复用#535既有实现修复，HEAD`7df13d0daaf346b86a00deaf8ea5f7b4bf2a2c9b`：U28 Run`53102234651`/Job`164437568869` SUCCESS，3190 tests OK。
- PR #547新增独立理由融合模块并接入唯一入口：保留原始理由，仅精确归一化文本去重；不同理由的语义互补、语义冲突与reason_type仍UNKNOWN，不冒充语义理解。HEAD`99233175880aa04713150f919f663f4716f4efa4`，CI待回读。
- 暂时越过并单独追踪：风险reviewer身份认证、证据实际读取、可信raw-source lineage、理由语义类型/互补模型、历史回放/样本外。上述项不阻塞唯一入口、矩阵输出、严格准入和精确文本理由融合。
- #545/#546/#547均Draft/Open，未合并；U31未注册、未调度、未部署、未生产启用。main未被本轮修改。


## PR #547最终验收回读（2027-01-01）

- PR #547代码/测试HEAD`710503548af7a86f5da32974a75412d7ae353e0b`：U28 Run`53103061710` / Job`164440125032` SUCCESS，3198 tests OK；治理manifest 29 units、0 errors、2 warnings。
- 最终修正：未匹配反对理由仅为`unmatched_reason_not_classified`，语义冲突保持`unknown_not_inferred`；仅精确规范化文本匹配才报告精确文本对立。
- PR #547后续HEAD`af93b9464f79e242c446a7b850781d2156d79900`仅追加PROGRESS/架构/契约/学习文档，未改变代码/测试。
- Freshness失败原因仍为PR base落后main 3个运行锁快照提交；未改锁、未强推。PR #547仍Draft/Open。

## 2027-01-01｜U31统一融合主干候选（本次对账）

- **基线**：从main `01ccac1e0eeb407e2895a7a583da3eaf7284d9ec` 建立集成分支 `integration/u31-unified-self-learning-20270101`；分支先快进到当时最新main，未覆盖运行锁文件。
- **来源融合**：按文件/能力移植PR #551的单入口、理由融合、U11/U13融合视图、资格/隐私/manifest/测试能力；补入PR #532动态维度validator/seed/tests；移植PR #525四份系统演进蓝图/一览表/审计/接手入口；吸收PR #533 README有效边界说明。
- **失败修正**：PR #551精确HEAD `83afaa22d07b14a7441b790b09434ae2065e092a` 的U28 Run `53106500991`失败，12项U31 adapter测试失败/错误，根因是adapter与测试版本错配（例如测试传入`trusted_risk_review_verified`而函数签名未接受）；本集成线改用PR #546已通过测试的adapter+test配对，不沿用失败配对。
- **旧口径处理**：两周期/四周期作为基础特别推荐门槛、永久固定4×25维度、U31禁止自身评分排序等历史语句均标记为历史/兼容或原型阶段约束；现行基础入口为两个不同合格业务单元正式触发，U31未来评分使用可演化维度，不影响上游。
- **自我学习关系**：新增U31只读资料接口契约。U31研究档案只向全局自我学习系统开放；学习系统可按需只读索取；不向其他业务单元分享、不写回、不控制。学习系统纵贯当前与未来所有小单元。
- **状态**：这是基于GitHub文件/Blob的候选分支移植；本地全量测试未执行；最新候选HEAD `dc3ff2d11db6d772cf4ead60afa6f447276d4fa3` 已完成远端四条精确HEAD workflow验证，全部SUCCESS；全仓3220项测试通过；U31仍未注册/调度/部署/生产验收。历史PR的测试回执不冒充本集成HEAD验收。

### PR #554 首个集成HEAD精确CI回执（2027-01-01）

- PR：#554；首个集成HEAD `eb37317ccda91b8feda5922aec01482b23955195`，base `01ccac1e0eeb407e2895a7a583da3eaf7284d9ec`。
- 四条workflow均SUCCESS：Run `53122124967`（U28 pre-layout research tests）/ Job `164499566067`；Run `53122124992`（U27 notification safety）/ Job `164499565971`；Run `53122124995`（Core, receipt and public-contract regression）/ Job `164499566068`；Run `53122125006`（PR branch freshness）/ Job `164499566157`。
- 全仓回归：`Ran 3213 tests`，workflow SUCCESS；治理manifest `units=29 errors=0 warnings=2`。
- U31专项：动态维度契约27项通过；决策适配器26项及推荐入口/风险回执/公开票结构相关测试通过。U31相关CI步骤全部SUCCESS。
- 这只证明首个集成HEAD代码/测试通过；不代表U31已注册/调度/部署/生产运行，也不代表动态维度正式评分或跨仓学习拉取器已上线。
- 本记录是文档回执更新；更新后产生的新HEAD必须重新触发并验证CI，不能沿用旧HEAD测试结果。

## 最新候选HEAD状态（2027-01-01）

- PR #554在首个代码集成HEAD `eb37317ccda91b8feda5922aec01482b23955195`已完成四条workflow及3213项全仓测试；其后新增统一规则文档测试、CI路径过滤和本接口措辞修正。
- 修正前的候选HEAD `635eecac6b8ba19ed823019f6045c341bb64f263`及后续合并当前main的merge commit尚无新的Actions回执；不能沿用`eb37317...`结果宣称最新HEAD通过。
- 当前main从`01ccac1e0eeb407e2895a7a583da3eaf7284d9ec`前进至`1eb70f438d957e741997c30ec8d4829f4fd083bb`，差异仅为`reports/notifications/outbox/.worker.lock`。本次将其原样纳入候选树，未修改运行锁内容。
- 最新HEAD的文档断言已回读修正；CI重验仍为PENDING。PR保持Draft；不合并、不注册、不调度、不部署。

## 最新HEAD CI失败定位与测试修正（2027-01-01）

- HEAD `37e6a57d8ee9e7c160d9bc3bc090342c130a9ee1`触发Run `53122675195`（U27 notification safety）失败；日志定位到新增的`test_u31_learning_materials_have_only_global_learning_destination`。
- 根因：接口文档已明确“U31不向任何其他业务小单元提供或分发内部研究资料”，回归测试仍断言旧短语“ 不向其他业务小单元分发 ”，属于新增测试断言与已收紧规则措辞不一致，不是业务代码/通知实现故障。
- 已将测试断言改为与唯一接收方规则一致；修复提交：`56b287767aa169046a57a565ae69211c9d33a0bd`。接口更严格的只读边界保持不变。
- 修复后的最新HEAD仍需重新触发CI；此前3213项成功回执只绑定`eb37317...`，不得移用于后续HEAD。

## 最新修正HEAD精确CI回执（2027-01-01）

- 精确HEAD：`e59e502494503814dce51c32159c2af5569167b0`。
- 四条workflow全部SUCCESS：U28 Run `53122847955` / Job `164501796637`；U27 Run `53122847892` / Job `164501796349`；Core/receipt Run `53122847863` / Job `164501796220`；branch freshness Run `53122847904` / Job `164501796330`。
- 全仓测试：`Ran 3220 tests`，SUCCESS；动态维度契约27项通过；新增U31统一规则文档回归7项通过；治理manifest `units=29 errors=0 warnings=2`。
- 之前Run `53122675195`的唯一失败是新文档测试对资料边界使用旧措辞；已修正为“U31不向任何其他业务小单元提供或分发”，随后本HEAD四条workflow全部成功。
- 本条是精确HEAD `e59e502...` 的测试回执。后续若仅追加进度文档，须明确区分文档提交HEAD与已验证代码/测试HEAD；不把本回执伪装为未改动后的新HEAD测试。
- U31仍未注册、未调度、未部署、未生产运行；动态维度正式评分/历史回放和跨仓自动拉取器尚未实现。

## 当前候选HEAD最终精确CI回执（2027-01-01）

- 精确HEAD：`dc3ff2d11db6d772cf4ead60afa6f447276d4fa3`。
- 四条workflow全部SUCCESS：Core/receipt/public-contract Run `53125354160` / Job `164509645647`；U27 notification safety Run `53125354206` / Job `164509645538`；U28 pre-layout research Run `53125354138` / Job `164509645531`；branch freshness Run `53125354248` / Job `164509645999`。
- 全仓测试 `Ran 3220 tests`；U31动态维度27项、统一规则文档7项通过；治理manifest `units=29 errors=0 warnings=2`。
- 该HEAD对应PR #554当前Draft候选；CI证明代码/契约在该SHA通过，不代表U31已注册、调度、部署或生产运行。动态维度评分与历史回放、跨仓自动拉取器仍未实现。


## U31统一融合候选线最新检查点（2027-01-01 10:45 UTC）

- **唯一集成入口**：PR #554（Draft/Open，未合并），分支 `integration/u31-unified-self-learning-20270101`；当前HEAD `b23a7fd2038d6b11930de24ad14d099825e390bf`，base/main `1eb70f438d957e741997c30ec8d4829f4fd083bb`，compare 24 ahead / 0 behind。历史PR #532/#534/#535/#546/#547/#548/#550/#551等保留为来源和演进记录；当前候选实现以#554逐文件融合结果为准，不把历史分支当并列现行架构。
- **精确HEAD工作流**：Core/receipt/public-contract Run `53124464118` / Job `164506886960` SUCCESS；U27 notification safety Run `53124464119` / Job `164506886959` SUCCESS；U28 pre-layout research Run `53124464015` / Job `164506886382` SUCCESS；branch freshness Run `53124671505` / Job `164507532204` SUCCESS。Core全仓回归 `Ran 3220 tests` / OK。当前动态维度测试文件有25个测试方法；统一规则文档守卫7项通过；manifest 29 units / 0 errors / 2 warnings。此前历史回执中27项动态维度测试对应较早版本，不作为当前文件测试数量。
- **当前候选代码实际具备**：唯一只读入口 `ci/u31_recommendation_entry.py` 内部构建权威manifest，不接受调用方注入名单；矩阵适配器按注册身份/职责/隐私/日期/正式票契约生成候选；理由融合仅做NFKC/空白/casefold后的精确文本去重，语义互补/冲突不作推断；风险回执仍是结构检查；动态维度模块只做结构/资格校验，不计算分数。报告明确 `score_calculated=false`、`ranking=false`、`registered=false`、`scheduled=false`、`deployed=false`。
- **跨仓候选登记**：全局自我学习仓PR #196 Draft/Open，当前HEAD `fed6a3aa0e95ce33fe1698f98d2a972b88a21801`；Run `53126896334` / Job `164514448195` SUCCESS，PR merge ref `986db75583f62e2753675a6534027f11f6486585` 上启动/U31契约测试6/6通过。另三个既有测试发现步骤各运行0 tests，不计入覆盖。此为候选登记和PR合并视图测试，不是跨仓自动拉取/运行时接通。
- **未完成**：raw-source lineage可信构建/认证；风险reviewer身份认证及实际读取证据内容；语义互补/冲突识别；动态维度正式评分、权重/交互增量验证、历史回放和样本外；U31正式注册、调度、部署与真实业务运行。以上未完成项不得被文档、结构validator或候选CI通过替代。
- **边界**：U31仅单向读取合格上游公开成果，不写回/控制上游；U31内部资料只向全局自我学习系统开放，学习系统只读按需索取；U31业务推荐仍走正常报告路径。无跨仓puller/自动hook/后台同步运行证据；任何学习系统故障不得阻断业务单元。


## U31并行增量后的最新验收（2027-01-01 10:49 UTC）

- **当前唯一候选**：PR #554 Draft/Open，分支 `integration/u31-unified-self-learning-20270101`；精确HEAD `f4dcd6e4a49716d9c2306b26cb9c583d0e76ab7e`，base/main `1eb70f438d957e741997c30ec8d4829f4fd083bb`，28 ahead / 0 behind。当前集成线包含多AI并行增量，旧PR继续作为来源历史，不是并列现行架构。
- **精确HEAD工作流**：Core/receipt/public-contract Run `53127363845` / Job `164515908052` SUCCESS；U27 safety Run `53127363759` / Job `164515907710` SUCCESS；U28 research Run `53127363816` / Job `164515908079` SUCCESS；branch freshness Run `53127363815` / Job `164515908258` SUCCESS。四条workflow的PR merge ref为 `b1a62b4686573da3ea2f727dacb5166c1c68e70a`，包含本PR精确HEAD。全仓 `Ran 3221 tests` / OK；动态维度25项、统一规则文档守卫7项通过；manifest 29 units / 0 errors / 2 warnings。
- **本次并行增量**：风险回执对未经认证的自报 `major_risk/key_counterevidence=True` 不再直接生成U31 veto，而是保留 `unverified_risk_signals` 并保持 `special_pending_risk_review`；只有未来可信reviewer身份与证据验证完成后才可进入确认风险裁决。相应回归测试通过。分支融合对账图及文档守卫同时纠正#519的准确描述：段109–111资金态度复核/独立只读候选研究视图，不是U31评分器。
- **候选实现边界**：唯一只读入口内部构建权威manifest；矩阵资格适配已接入；理由融合仍只做精确文本去重，不推断语义互补/冲突；风险回执仍未认证身份/证据；动态维度validator只校验结构与资格，不计算评分。
- **未完成**：可信raw-source lineage、风险reviewer身份与证据正文核验、语义互补/冲突、动态维度正式评分与交互增量价值、历史回放/样本外、正式注册/调度/部署/生产运行。
- **边界**：PR #554保持Draft/未合并；U31未注册/调度/部署。中央PR #196仍为Draft候选，虽其当前merge-ref契约测试通过，但没有跨仓自动拉取器/自动hook/后台同步运行证据。不得把候选CI或文档登记描述为生产接通。


## U31动态维度评分资格防误报修正与精确HEAD验收（2027-01-01）

- 结构validator原先会把“验证回执字段完整 + lineage ID非空”误报为 `formal_scoring_eligible=True`，但它没有验证回执签名/身份、事实真实性或raw-source lineage。这是结构完整与正式评分准入混淆。
- 已在 `core/u31_dynamic_dimension_contract.py` 修正：定义、交互、assessment分别输出结构状态和正式评分状态；`formal_scoring_eligible`在可信验证器缺失时恒False；新增validation receipt authentication、fact authenticity、source lineage blockers；调用方自填认证布尔值不能解锁；结构完整数量单独统计。
- 新增回归 `test_self_asserted_auth_flags_cannot_enable_formal_scoring`，验证自我声明的三个认证布尔值不能开启评分；交互来源状态为referenced_not_authenticated。动态维度测试当前26项。
- 当前代码HEAD `6055f697299278319a83adab079b73e0d213394c`：Core Run `53128933773` / Job `164520812667` SUCCESS；U27 Run `53128933782` / Job `164520812791` SUCCESS；U28 Run `53128933811` / Job `164520812938` SUCCESS；freshness Run `53128933810` / Job `164520812739` SUCCESS。PR merge ref `d3db07c128e0c16ce15c3f86b44cdcd959666d19`；全仓3222 tests / OK；动态维度26项、统一规则文档7项通过；manifest 29/0/2。
- PR #554仍Draft/Open，当前base/main `1eb70f438d957e741997c30ec8d4829f4fd083bb`，35 ahead / 0 behind；U31仍未注册/调度/部署/生产运行。
- 下一步仍需真实可信验证回执/身份、事实与raw-source lineage认证，再做动态评分和历史回放/样本外；不得把本次fail-closed修复称为评分引擎完成。


### U31动态维度跨文档统一与分支新鲜度复核（2027-01-02）

- 现行评分口径已统一：开放WHAT研究维度；WHEN/WHERE/WHY为上下文元信息；旧四周期/25分制仅历史兼容，不是当前评分支线、固定权重或两单元基础特别推荐门槛。矩阵契约与架构文档已加当前优先级澄清，历史回读保留。
- M-23当前状态复核：G03票到达10/30为描述性 `evidence_observed`，不是全员出票门槛；G04 `G04_dynamic_dimension_scoring` 为 `declared_only_not_implemented`。动态维度validator只做结构/回执完整性检查，不认证事实/身份/raw-source lineage，不计算分数。
- 新增3项跨文档回归守卫：矩阵契约不得恢复固定4×25当前评分措辞；架构文档必须明确旧四周期仅兼容；M-23 G03/G04状态必须与当前口径一致。第一次守卫误把“历史措辞被标记为历史”的解释句也当成现行冲突，已收窄断言，未删除历史记录。
- 分支新鲜度根因：main相对旧base新增5个仅更新 `reports/notifications/outbox/.worker.lock` 的自动运行快照提交。未强推、未重写历史；通过非强制merge commit `b58bca4b3841ed60d2ef39b154b014782f0ea7f2` 同步main，之后compare为0 behind。该操作只更新候选分支祖先/锁文件快照，不改main生产状态。
- 精确代码/测试HEAD `95de2badedc3848d3dc545789ed3ba81987a7055`：Core Run `53173515597` / Job `164660803590` SUCCESS；U27 Run `53173515555` / Job `164660803829` SUCCESS；U28 Run `53173515511` / Job `164660803491` SUCCESS；Freshness Run `53173515532` / Job `164660803812` SUCCESS。全仓 `Ran 3225 tests` / OK；动态维度26项、统一规则文档守卫10项；manifest 29 units / 0 errors / 2 warnings。
- 上述测试HEAD之后的蓝图/总览/单元蓝图/进度/审计文档同步未改代码或测试逻辑；代码/测试基线与文档HEAD分开记录。合并前必须以最终分支HEAD的CI回执验收，不能把95de回执冒充后续文档HEAD验证。
- 边界不变：PR #554仍Draft/Open，U31未注册/未调度/未部署/未生产运行；可信reviewer身份、证据正文、raw-source lineage、动态评分/历史回放/样本外仍待实现。中央仓PR #196仍独立候选，不得称跨仓自动同步已上线。


### U31风险审核底层布尔绕过修复（2027-01-02）

- 复核发现：上层 `_risk_review_receipt()` 即使收到结构完整且自报 `verified=True` 的回执也保持pending，但底层 `build_u31_unit_assessments()` 仍暴露 `risk_review_verified` / `major_risk` / `key_counterevidence` 参数，直接调用可绕过上层身份/证据认证。
- 修复：底层适配器移除上述三个调用方参数，内部始终将风险状态作为未验证输入；只有未来接入可信reviewer身份注册与证据正文验证器后，才可通过独立认证路径放行。已确认风险的纯策略分类函数仍保留其输入语义，但候选适配器不允许外部布尔值直接喂入。
- 回归：原先“直接传True即可输出special/confirmed veto”的两项适配器测试改为要求TypeError；新增跨文档守卫检查适配器签名不再暴露三个布尔参数。两单元正式触发入口不变，风险未认证继续pending，未认证风险线索不直接否决。
- 最新代码/测试改动HEAD：`1cc4266828195136e8e216c3055ede29a7a4a847`；之后蓝图/总览/单元蓝图/进度/审计为文档同步，最终精确HEAD CI以PR #554当前正文为准。
- 未完成：可信reviewer身份注册、证据引用实际读取/内容校验、raw-source lineage builder与供应商独立性认证；动态WHAT正式评分、历史回放/样本外仍未实现。U31未注册/调度/部署/生产运行。


### U31当前分支与精确HEAD验收回执（2027-01-02 +08）

- 当前PR #554分支HEAD：`114db318ece39fe9e830624be0b555023bc7e873`；base/main：`00af6a274ae45fbcc3dd6da7914ecffe1d8cbdd5`；compare **66 ahead / 0 behind**。
- 与上一代码/测试HEAD `1cc4266828195136e8e216c3055ede29a7a4a847` 比较，后续7个提交仅改动PROGRESS、SYSTEM_OVERVIEW、U31架构/矩阵/蓝图、U31单元蓝图和分支融合对账图等文档；没有新增代码或测试逻辑。故明确区分：最后代码-bearing HEAD为1cc426；当前分支/最终精确CI HEAD为114db。
- 四条绑定当前精确HEAD的PR workflow全部SUCCESS：Core Run `53174802991` / Job `164664855453`（全仓测试步骤SUCCESS）；U27通知安全 Run `53174802814` / Job `164664854462`；U28研究 Run `53174802939` / Job `164664854939`；Freshness Run `53174802815` / Job `164664855546`。
- 全仓测试 `3226 tests`；动态维度契约26项、统一规则文档守卫11项、矩阵适配器27项通过；治理manifest 29 units / 0 errors / 2 warnings。
- 当前评分口径为开放WHAT维度，旧四周期/25分制仅历史兼容；G03 10/30为描述性`evidence_observed`，G04动态评分仍`declared_only_not_implemented`。两个合格独立业务单元基础特别推荐入口未变；未认证风险线索不自动否决，风险审核未认证仍pending。
- 未完成：动态评分计算、历史回放/样本外验证、可信reviewer身份与证据正文认证、raw-source lineage认证、语义互补/冲突识别、跨仓自动拉取器/后台同步。
- 状态：PR #554仍Draft/Open；U31未注册、未调度、未部署、未生产运行。本回执仅证明候选分支CI，不代表生产验收。保留之前所有HEAD与回执作为历史，不覆盖。


### U31最新主线候选精确HEAD回执（2027-01-02 +08）

- 当前干净主线候选PR #557 HEAD：`dfe6347a952874f9ab992791a9b60bd9a6b6d24f`；base/main：`9b68f49daa5b396427fc0c688032e733234c1f95`；compare **1 ahead / 0 behind**，110个变更文件。该分支由原#554的110个变更blob选择性移植到最新main；唯一主线新增的outbox `.worker.lock`保留main版本，不覆盖。
- 四条精确HEAD PR workflow全部SUCCESS：Core Run `53176540630` / Job `164670356086`，全仓 `3227 tests / OK`；U27通知安全 Run `53176540635` / Job `164670355961` SUCCESS；U28研究 Run `53176540654` / Job `164670356270`，全仓 `3227 tests / OK`、治理manifest 29 units / 0 errors / 2 warnings；Freshness Run `53176540632` / Job `164670356126` SUCCESS。
- 这是新移植HEAD自身的验证；旧源PR #554的114db/3226回执只保留为历史，不能替代本HEAD验收。
- 评分与准入口径保持：两个不同合格独立业务单元正式触发是基础特别推荐入口；不要求固定四周期或资金正向额外门槛。开放WHAT维度为未来评分对象，旧四周期/25分制仅历史兼容；G04动态评分仍未实现。未经认证的风险审核仍pending；raw-source lineage、历史回放、样本外验证和语义互补/冲突识别仍待实现。
- PR #557仍Draft/Open；U31未注册、未调度、未部署、未生产运行；无跨仓自动拉取器/后台同步。本回执不代表生产验收。原PR #554保留为来源历史，避免重复合并。


### U31主线候选文档同步后的精确HEAD回执（2027-01-02 +08）

- 在首轮主线移植HEAD `dfe6347a952874f9ab992791a9b60bd9a6b6d24f`通过四条CI后，仅对PROGRESS、分支融合对账图、SYSTEM_OVERVIEW追加本节回执；当前文档同步HEAD为 `a4884be5fecebb189f2ef3bbc028592ae060ff54`，相对main `9b68f49daa5b396427fc0c688032e733234c1f95` 为4 ahead / 0 behind，代码和测试逻辑未变。
- 该文档同步HEAD的四条PR workflow全部SUCCESS：Core Run `53176731580` / Job `164670960036`，全仓 `3227 tests / OK`；U27 Run `53176731523` / Job `164670959737` SUCCESS；U28 Run `53176731489` / Job `164670959553`，全仓 `3227 tests / OK`、manifest 29 units / 0 errors / 2 warnings；Freshness Run `53176731486` / Job `164670959922` SUCCESS。
- 本节记录的是 `a4884be5...` 的历史精确HEAD回执；后续若再次追加文档，必须以GitHub PR #557实时HEAD和该HEAD的CI为当前事实，不能沿用本回执冒充后续HEAD验收。PR正文是最新分支HEAD与精确CI的当前交接入口。
- U31仍为Draft候选，未注册、未调度、未部署、未生产运行；动态评分、历史回放、样本外验证、可信reviewer身份/证据正文认证、raw-source lineage和跨仓自动同步仍未完成。


### 2027-01-02 当前主线候选复核：U31 #557 与 U13 #559

**U31 #557 精确HEAD验收**
- 实时PR回读确认：Draft/Open，HEAD `52e6772b8913fb8675a392888b2dfe00d47f0301`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，8 ahead / 0 behind，111 changed files。原#554保留为历史来源，不重复合并。
- 精确HEAD四条PR工作流全部SUCCESS：Core `53177086926` / Job `164672107901`；U27 `53177086979` / Job `164672108367`；U28 `53177086945` / Job `164672108242`；Freshness `53177086913` / Job `164672107839`。
- Core与U28日志均回读到 `Ran 3227 tests` / OK；U28治理manifest 29 units / 0 errors / 2 warnings。Freshness另有三次同HEAD审计运行成功（`53177481318`、`53177497317`、`53177508483`），不改变四条主验收口径。
- 本候选通过代码/测试/分支新鲜度CI，不代表生产验收。动态评分、历史回放、样本外验证、可信reviewer身份与证据正文认证、raw-source lineage、语义互补/冲突识别、跨仓自动同步仍未完成；U31未注册/调度/部署/生产运行。

**U13 #559 精确HEAD验收**
- Draft/Open，HEAD `03b31dd23345dea61602fc0f764c8cace65d54a5`，base/main同为 `9b68f49daa5b396427fc0c688032e733234c1f95`，1 ahead / 0 behind，9 changed files。
- Core `53177881282` / Job `164674595338`、U28 `53177881209` / Job `164674594885`、Freshness `53177881165` / Job `164674595277` 均SUCCESS；Core与U28全仓测试日志均为 `Ran 2980 tests` / OK；U28 manifest 29/0/2。该路径没有触发U27，不得写成四条CI全绿。
- U13分母可信证据ID登记表默认空；任意非空自报字符串不能授权分母比例，故当前生产净额/成交额比仍UNKNOWN。净额窗口、方向、交易日完整性独立保留；未进行生产数据探测、写入或分母升级。

以上是候选分支精确HEAD证据；保留此前历史回执，不把CI通过等同于合并、部署或真实数据验收。


### U31事实血缘能力移植到当前mainline PR #557（2027-01-02）

- 协作去重核验：全局学习索引已将PR #557（分支`integration/u31-unified-self-learning-mainline-20270102-r2`）登记为当前mainline候选，PR #554保留历史。PR #557以main `9b68f49daa5b396427fc0c688032e733234c1f95`为base，当前Draft/Open；其原始transplant和3227 tests精确HEAD成功回执属于移植前HEAD，不可外推到本轮增量。
- 已把PR #554后续新增的事实血缘能力移植到PR #557当前候选，不另开第三条架构线：新增`ci/u31_fact_lineage.py`及`tests/test_u31_fact_lineage.py`；更新`ci/u31_resonance_evidence_matrix.py`和矩阵集成测试；同步唯一矩阵契约、跨单元架构、单元蓝图、总蓝图和SYSTEM_OVERVIEW。
- 新逻辑仅核验公开fact_ref与本地已存储事实快照（存储层不可变性未验证）的SHA-256内容一致性；缺身份/版本、事实仓不可用、文件缺失或hash不符保持UNKNOWN。供应商/采集器身份和raw-source真实性仍未认证。
- 来源独立性口径统一：source_ids/fact_ref字符串差异只保留为declared_reference_state；source_independence.state在供应商身份未认证前恒UNKNOWN。两个业务单元独立性与底层事实/供应商独立性继续分轴，不改变两单元正式触发基础特别推荐入口。
- PR #557原精确HEAD `da48b126aa8be839b53f6fa7cb49e987a19396cd`的Core/U27/U28/Freshness均SUCCESS，Core与U28各3227 tests通过；本轮移植后HEAD已变化，必须等待新HEAD四条workflow重新验收。当前未把移植前3227 tests计为本轮通过。
- PR #554分支保留历史，不继续在旧线堆叠；不关闭、不合并PR #554，也不改变PR #557 Draft状态。下一步只在PR #557当前mainline候选继续完成精确HEAD CI和文档/代码回读。


### U31内部事实引用内容完整性验证器：最新精确HEAD回执（2027-01-02 +08）

- PR #557当前HEAD `c6168f48b09f06d0fb394d1ce6f068d967a710d5`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，24 ahead / 0 behind。
- 新增 `ci/u31_fact_lineage.py` 与7项回归测试，并接入 `ci/u31_resonance_evidence_matrix.py`。它将公开 `fact_ref` 与本地已存储facts快照（存储层不可变性未验证）按SHA-256内容哈希核对；覆盖payload篡改、旧版引用、事实库缺失、非法kind/date、gzip快照和引用元数据不一致。
- 重要边界：这只证明内部fact_ref与本地快照内容一致；不认证供应商/采集器身份、原始来源真实性、数据授权或供应商独立性。返回字段仍明确为 `source_origin_authentication=not_connected`、`supplier_independence_state=unknown_not_authenticated`、`source_identity_state=declared_unverified，storage_immutability_state=not_verified`。不得把它写成raw-source lineage已完成。
- 单元元数据分类只声明U31准入角色，不改上游业务评分/分析逻辑：例如U01为independent_business、U08为private、U13为evidence_only；U08私有资料仍排除。
- 精确HEAD四条工作流全部SUCCESS：Core Run `53179952085` / Job `164681163284`；U27 `53179952076` / Job `164681163651`；U28 `53179952041` / Job `164681163089`；Freshness `53179952023` / Job `164681163101`。Core/U28均为 **3236 tests / OK**；U28 manifest 29 units / 0 errors / 2 warnings。
- U31仍为Draft候选，未注册、未调度、未部署、未生产运行。动态评分计算、历史回放、样本外验证、可信reviewer身份/证据正文认证、供应商独立性和语义互补/冲突融合仍未完成。


### U31 fact-lineage范围误报修复与最新精确HEAD（2027-01-02 +08）

- 当前PR #557 HEAD `8f4fce48e99aeac03189e577c096965b4ed76a3a`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，28 ahead / 0 behind。
- Core `53182139849` / Job `164688067484`、U27 `53182139880` / Job `164688067420`、U28 `53182139871` / Job `164688067370`、Freshness `53182140044` / Job `164688068363` 全部SUCCESS；Core/U28各3236 tests / OK；manifest 29/0/2。
- Fact-lineage只验证本地已存储快照在读取时的SHA-256内容一致性；`verification_scope=local_stored_fact_snapshot_sha256_content_only`，`storage_immutability_state=not_verified`；不证明存储不可变、供应商/采集器身份、raw-source真实性或供应商独立性。
- fd673旧HEAD的唯一失败是合同测试仍断言旧“不可变事实快照”文案；更新为语义字段断言后，8f4fce全绿。根因和预防已写入ERRORS.md、SUGGESTIONS.md及AGENTS.md。


### U31主线治理闭环最终回执（2027-01-02 +08）

- 当前PR #557 HEAD `abd04a5bae1f24591e84e1631ce89b76af92c4d2`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，30 ahead / 0 behind。
- 五条精确HEAD工作流全部SUCCESS：Core `53182604090` / Job `164689552369`（3237 tests / OK）；U27 `53182604099` / Job `164689552159`；U28 `53182604082` / Job `164689552057`（preflight + manifest成功）；Freshness `53182604240` / Job `164689553871`；Error fingerprint map `53182604086` / Job `164689551968`。U28 manifest 29 units / 0 errors / 2 warnings。
- E-178：旧文案测试断言已修复；E-179：ERRORS blob SHA、fingerprint map、AGENTS/selfcheck/preflight marker闭环已修复；两项错误均有最终精确HEAD验证记录。
- Fact-lineage仍仅为本地已存储快照内容SHA-256核对；存储层不可变性未验证，供应商/采集器/raw-source真实性及供应商独立性未认证。
- PR #557保持Draft/Open；U31未注册、调度、部署或生产运行。动态评分、历史回放、样本外验证、可信风险审核、语义理由融合仍未完成。


## 2027-01-02｜U31主线候选与多AI协作规则续接回执

- **当前主线基线**：main `9b68f49daa5b396427fc0c688032e733234c1f95`；U31候选PR #557分支 `integration/u31-unified-self-learning-mainline-20270102-r2`，HEAD `195861a49a3ac3c041da679ba442d4c053490731`，compare 32 ahead / 0 behind，120 changed files；PR Draft/Open，未合并。
- **精确HEAD CI**：unit-tests Run `53208920822` / Job `164772978379`，3,237 tests / OK；receipt-lineage Run `53208920823` / Job `164772978491`；notification-safety Run `53208920820` / Job `164772978378`；fingerprint-map Run `53208920833` / Job `164772978638`；freshness/PR inventory Run `53208920931` / Job `164772978600`。五项均SUCCESS；manifest 29 units / 0 errors / 2 warnings。
- **治理规则续接**：最新提交 `195861a49a3ac3c041da679ba442d4c053490731` 新增 `MULTI_AI_OPEN_COLLABORATION_WRITE_SCOPE_001`，已接入AGENTS、启动自检、preflight必需标记与负向测试。多AI/多平台/多窗口/多线并行开放；仅同一共享文件或不可分割写入范围设单一协调写入责任人，不得将文件级冲突扩大成任务级单AI限制。
- **PR #549去重状态**：#549的四文件治理贡献与#557最新规则功能重叠，但#549分支相对当前main为diverged（审查时4 ahead / 13 behind），另包含生成文件 `reports/notifications/outbox/.worker.lock`。不整支合并、不批量关闭；保留PR历史，待逐文件Blob/语义/依赖审查确认独有增量后再决定交接。
- **独立并行候选**：#558 U14 provider-probe manual gate：13 files，精确HEAD相关CI成功，2,979 tests / OK；#559 U13 denominator evidence gate：9 files，Core/U28/Freshness成功，2,980 tests / OK；#560 U14 index-series identity normalizer：6 files，unit-tests/Freshness成功，2,975 tests / OK。三项职责独立，不因U31整合而丢弃；共享fixture文件需按Blob SHA和base同步，避免重复覆盖。
- **未完成边界**：U31仍未注册、未调度、未部署、未生产运行。动态WHAT评分、历史回放/样本外验证、可信reviewer身份与证据正文验证、供应商/采集器/raw-source真实性、语义互补/冲突识别、跨仓自动拉取/后台同步仍未完成或UNKNOWN。没有改main、没有合并PR、没有dispatch/rerun、没有改生产cron/Secret/Runner/通知/交易策略/U08私有数据。


## 2027-01-02｜分支隔离归档引用恢复与只读复核

- 当前manifest的13条候选均有确定的`archive/quarantine/*`引用；本轮重新读取GitHub远端refs并逐条比对`expected_sha`，结果 **13/13精确匹配**。
- 11条仍为`eligible`，无`quarantined_at`，50天保留时钟未启动；PR #39/#57两条仍为`quarantined`，原始`quarantined_at=2026-12-29T10:26:42Z`保持不变。
- 将11条既有归档引用和恢复事件登记到manifest，并补充本次只读检查时间/回执；不更改状态、不启动保留期。
- 新增两项回归：缺少source与archive refs时进入人工复核；恢复的精确archive ref只表示可供后续确认，不自动隔离、不删除任何源分支。
- 本轮未创建、移动、强推或删除任何Git ref；未触发apply workflow；未更改cron、Secret、Runner或通知。


## 2027-01-02｜当前main实现状态（权威刷新）

- 当前main（PR #576合并后）：`aa54e829e891e72b5b22af1a43ed54504795833d`。
- 已合并：PR #568（U30跨板块研究实现）；PR #570（PIT outcome-only前向结果标签）；PR #571（U31跨单元整合候选实现）；PR #572（分支隔离归档引用恢复与只读复核）；另有PR #562（U13/U14数据可信修复）、PR #564（U26短周期学习候选）。
- 最新精确HEAD Core：**3,328 tests / OK**；治理manifest：**29 units / 0 errors / 2 warnings**。U31专项测试文件共223个test methods；分支隔离专项21个test methods。
- U30代码已合入，但仍未注册、未调度、未部署、未生产运行；P2成员数据许可/来源权利仍UNKNOWN，`pit_eligible=false`。PR #570标签为outcome-only研究工具，不证明真实成交，也不回流策略。
- U31代码已合入，但仍未注册、未调度、未部署、未生产运行。已具备单元共振基础决策、动态manifest资格发现、公开票行schema/box-stance二次校验、只读矩阵适配与唯一候选入口、typed reason元数据/精确文本去重、本地事实快照SHA-256内容核对、权威registry/schedule只读观察。风险审核在可信reviewer身份与证据正文认证前保持pending。
- U31未完成项：动态WHAT评分与样本外验证；理由语义互补/冲突识别；可信reviewer身份/证据正文验证；供应商/采集器/raw-source真实性认证；历史回放与市场状态分层；跨仓运行时自动同步；自然市场运行验收。
- 分支隔离：13/13 archive refs与expected SHA精确匹配；11条eligible无quarantined_at，不启动50天时钟；2条既有quarantined时间戳不变；未执行任何Git ref删除/移动/强推。
- 当前开放PR **12个**：#146/#145（BaoStock/Qlib来源资格）、#38（PIT七股票研究栈）、#34（U06叙事资金闭环研究）、#18（数据源健康度事件留痕）、#15/#13/#12（MIIT/CSRC/NBS官方新闻源）、#11（Eastmoney资金流历史源）、#10（CNInfo公告适配器）、#14（LLM目录探测）、#575（官方公告/政策适配器选择性整合）。除明确标注的研究/权利候选外，不得将其视为已接线能力或生产数据源。


## 2027-01-02｜PIT回归测试迁移合入与当前开放候选刷新

- PR #574已合入main，merge commit `0911748809c004373b970199293296687f1a7ece`；只迁移1份与当前main API一致的forward_outcomes边界测试，旧U26/U28内部API测试已排除。
- PR #574精确HEAD `b45ec110bd16c19c1ceb9df36d4404f593e87f2b`：Core Run `53223765898` / Job `164820380312`，**3,328 tests / OK**；Freshness Run `53223765920` SUCCESS。合并后main内容即该已验收树；不代表真实PIT或样本外验证。
- 当前开放PR 15个：原13个历史候选 + #575官方公告/政策适配器候选 + #576本次重建的当前主线状态同步；旧PR #573旧分支已关闭；PR #576已合入main。
- PR #575精确HEAD `2c6f2f10f66201ac8ac8a21a8f364f6a14ef3ca0`：Core Run `53223591680` / Job `164819826646`，**3,343 tests / OK**；Freshness Run `53223591701` SUCCESS。PR仍Draft，来源许可/频控/真实稳定性未验证，适配器不接入业务单元。


## 2027-01-02｜历史PR治理去重回执

- PR #519按Owner最新U31职责边界关闭：独立旁路view-level resonance_score/加权排序不进入main；其公开输出只读消费能力由U31 #571主线承担。
- PR #528按内容已吸收/过期关闭：离线指数K线归一化器与权利UNKNOWN审计已在main；旧U13/U26快照及worker.lock不迁移。
- PR #573旧状态同步分支因base落后关闭；其有效文档/测试已在PR #576按最新main重建。
- 上述PR均保留原分支与提交历史，不删除Git refs。


## 2027-01-02｜PR #576当前主线状态同步合入回执

- PR #576已合入main，merge commit `aa54e829e891e72b5b22af1a43ed54504795833d`；合入内容为U30/U31状态、主线架构地图、权威索引、多AI待办清单与回归测试同步。
- PR #576精确HEAD `dabccc20f4482e31d43e54b212d8502fd33074b8`：U28 Run `53224540700` / Job `164822882548`，**3,328 tests / OK**；U27 Run `53224540681` / Job `164822882329` SUCCESS；Freshness Run `53224541244` SUCCESS；manifest 29 units / 0 errors / 2 warnings。
- 当前main为`aa54e829e891e72b5b22af1a43ed54504795833d`；当前开放PR 12个：#575、#146、#145、#38、#34、#18、#15、#14、#13、#12、#11、#10。
- PR #519/#528/#573按superseded关闭，历史分支与提交保留；PR #574/#576已合入。

- **资格边界与最终HEAD纠偏（2027-01-02）**：reason_type/reason_id覆盖只表示字段存在，不等于正式票资格、stance、事实可信、来源独立或推荐有效。对原本没有reason文本的U01 candidate、U02/U04/U09摘要、U13 active、U19 confirmed，仅增加类型元数据、不补reason正文；专项测试确认这些记录不会仅因元数据升级为public_output_qualified。U19的doubted“存疑”不标成明确反对；U29仍为risk_only；U28 provisional early_watch不升级为K线确认。
- **上游候选最新精确HEAD补充**：#593 U13 `103dafefa8b33f92e99a80532a91a0781f75658f`（U28 Run 53286229757，3385 tests / OK）；#596 U01/U06 `6af81ca5a0dca7aaad9b2eecab26c6bc679cb3b1`（Run 53286481630，3382 tests / OK）；#598 U02 `cbaf05bbe60b3e8ddfb7aa45a7e26b4f8d221250`（Run 53286488261，3380 tests / OK）；#600 U09 `1c155918d513a9f1d8c0e1dcc7f2e7f3c61e4ada`（Run 53286498871，3380 tests / OK）；#601 U19 `03963b22ff587130bf3b6867a48eebfbd88a5126`（Run 53286512786，3380 tests / OK）；#603 U04 `92a604dabd03f204a4c975b8700915aff21fce1a`（Run 53286493294，3380 tests / OK）。各项对应freshness均成功；均为候选分支精确HEAD CI，不是main合并或生产自然运行。其余候选HEAD仍以各PR最新回读为准，不能沿用旧回执冒充新HEAD。
- **共享进度分支回执**：#604新增资格边界与精确HEAD记录后，分支已推进至HEAD `7a7029c644b191f556cafb9b7ad26ce58abdaa30`；文件回读确认新增内容存在。此前HEAD `ae4c682f144862651ad4e255d5f85f15674ee57e` 的U28 Run `53287026815` / Job `165022704040`（3378 tests）与freshness Run `53287026855`仅验证旧HEAD；新HEAD的CI尚未返回，不能沿用旧回执。当前实时main代码HEAD为`efc94f535db413aa8274a83d20a212aa1367377b`；本PR仍以该SHA为base，未合并。
