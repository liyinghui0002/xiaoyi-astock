# U31分支与PR融合对账图（2027-01-01）

## 当前融合原则

以当前main为唯一父线；不把任何落后/分叉PR整支合并。按能力和精确文件差异移植，保留有价值的历史文档与原始来源；同一能力只保留一个当前实现入口。历史版本保留为演进证据，不再作为并列现行规则。

## 来源与处理

| 来源 | 价值/增量 | 本次处理 |
|---|---|---|
| PR #521 | 31单元整体演进审计早期候选 | 作为#525重建前的历史来源保留；#525是从较新main重建的当前蓝图/一览表/接手文档入口，不把#521旧快照当当前事实 |
| PR #525 | 全系统演进审计、整体蓝图补充、31单元一览表、AI接手入口 | 移植四份候选文档；保留候选状态和历史基线，不冒充main已采纳 |
| PR #532 | 只读矩阵、正式票/观察票分层、资格/隐私/动态发现适配、动态市场维度契约 | 复用矩阵主链；补入动态维度validator、seed registry与测试；同步动态维度最新口径 |
| PR #533 | README、系统总览、权威索引统一 | 仅吸收README有价值的U31边界补充；不采用其旧“四周期资金最低门槛”及错误§49引用 |
| PR #535 | 收敛标志严格bool、隐私UNKNOWN、四周期仅作证据层 | 其保守语义由后续PR #546及PR #551/#554整合；不把旧四周期判定恢复为基础推荐门槛 |
| PR #546 | 严格收敛标志、隐私fail-closed及adapter/test修复 | 采用其精确测试通过的adapter+test成对版本，替换PR #551中的不匹配组合 |
| PR #541 | 权威注册manifest身份/资格核验 | 通过整合分支现有verifier与治理manifest能力移植 |
| PR #542 | 正式票按公开输出契约核验 | formal-ticket资格判定与adapter契约进入#551/#554统一入口；当前以#546通过测试的adapter+test配对为准 |
| PR #543 | 从权威注册表动态发现公开融合视图范围 | 纳入U11/U13融合视图动态scope、公开单元manifest、日期/路径/隐私边界；融合视图仍是旁证，不替代正式票 |
| PR #544 | 风险回执与公开输出契约的fail-closed适配 | 风险状态保守处理并入后续adapter；未知/缺失不得自动视为通过 |
| PR #545 | 唯一只读推荐入口、内部新鲜manifest | 复用`ci/u31_recommendation_entry.py`及对应测试；不保留第二个长期推荐CLI |
| PR #547 / PR #548 | 精确文本理由去重、保留typed reason_type/reason_id元数据 | 复用reason fusion实现、输入schema和测试；语义互补/冲突未有证据时仍UNKNOWN |
| PR #550 / PR #551 | 单入口、理由融合、CI栈测试接线的整合尝试 | 以#551代码集合作为移植来源，但不照搬其失败的adapter/test组合；重新基于当前main建集成线 |
| PR #534 | 独立一页handoff | 与#525的演进README/蓝图/矩阵有内容重叠；本轮不重复增加第二份平行接手入口 |
| PR #519 | 段109–111资金态度断点续传复核与统一共振候选研究视图 | **独立研究视图，不是U31实现**。其`resonance_score`是视图级证据计数加权排序，不是业务策略评分/推荐裁决；本次不把该分数或排序移植进U31，也不将该PR误记为Owner否决。保留其独立只读候选研究范围和自身验收/Owner决策，不与U31综合器合并成同一评分器 |
| 历史2/4周期方案 | 早期四周期门槛演进记录 | 保留历史，不再作为基础特别推荐入口；当前入口是两个不同合格业务单元正式触发 |
| 旧固定四周期4×25方案 | 历史评分草案 | 保留兼容标签，不作为未来动态维度模型的固定数量/固定权重/基础门槛 |

## 当前唯一规则口径

1. 每个业务小单元独立研究、独立评分、独立候选/正式票/观察票与失效条件；可按需互相借用公开资料和接口，但不得相互控制、覆盖或干预。
2. U31是最终下游综合单元：动态读取所有合格独立业务单元的公开成果；同一标的至少两个不同合格业务单元正式触发，进入基础特别推荐决策；观察票不计，同单元重复票只计一次。
3. U31保留各单元原始理由，识别重复、互补、冲突、来源共享、时效、风险和未知项，形成U31自己的综合判断；不简单数票、不简单加总上游分数。
4. 动态市场研究维度开放演化；WHAT是可注册的研究对象/现象维度，WHEN/WHERE/WHY是时间/来源/解释元信息，不把四者混成四个同类计分维度。旧四周期仅兼容映射，不固定维度数量或权重。
5. U31业务结果按业务输出交付；其研究档案/内部知识只向全局自我学习系统开放，不向其他业务单元分发。自我学习系统可只读索取资料，但不得写回/控制/门禁U31或其他单元。
6. 全局自我学习系统贯穿现有和未来所有小单元，持续了解整体架构、接口、依赖、证据和演进，提出系统级优化建议；每个单元保留自主决策权。
7. 自我学习系统故障不得阻断业务；A股专属策略/标的/交易知识不复制进全局通用学习库，源记录留在业务域并通过脱敏元数据/来源引用关联。

## 当前代码与验收边界

- 当前集成线只代表候选移植，不代表已注册、已调度、已部署或生产运行。
- 动态维度validator只做结构校验，不认证事实、不计算分数、不决定推荐；评分资格要求历史回放、样本外、分市场状态验证、基线对比、漂移分析、失败分析等回执。
- 风险回执结构合格不等于审核者身份已认证或证据内容已读取。
- raw-source lineage未认证时保持UNKNOWN；不得从source_refs猜测。
- 当前候选HEAD `dc3ff2d11db6d772cf4ead60afa6f447276d4fa3` 的四条精确HEAD workflow已全部SUCCESS，全仓3220 tests通过；U31动态维度27项及统一规则文档7项通过，治理manifest 29 units / 0 errors / 2 warnings。旧PR测试回执仍不代替本集成HEAD验收。

## 首个集成HEAD精确CI回读（2027-01-01）

PR #554首个集成HEAD `eb37317ccda91b8feda5922aec01482b23955195`：四条workflow全部SUCCESS；全仓3213 tests通过；U31动态维度27项、adapter 26项及单入口/风险/公开输出相关步骤通过；治理manifest 29 units、0 errors、2 warnings。该回执只绑定上述HEAD；文档同步后新HEAD需重新验证。U31仍未注册/调度/部署/生产运行。

## 当前候选HEAD精确CI回执（2027-01-01）

PR #554 HEAD `dc3ff2d11db6d772cf4ead60afa6f447276d4fa3`：四条workflow全部SUCCESS（Core/receipt `53125354160`；U27安全 `53125354206`；U28研究 `53125354138`；branch freshness `53125354248`）；全仓3220 tests、U31动态维度27项、统一规则文档7项通过；治理manifest 29 units / 0 errors / 2 warnings。U31仍未注册/调度/部署/生产运行。


## 当前集成线最新回读（2027-01-01）

- 当前唯一候选PR #554 HEAD：`f4dcd6e4a49716d9c2306b26cb9c583d0e76ab7e`；28 ahead / 0 behind；四条workflow全部SUCCESS，全仓3221 tests通过。
- 并行增量已复核：风险回执中的未认证自报True标志只保留为unverified signal，不直接成为U31 veto；新增回归测试通过。#519统一记为段109–111资金态度断点续传复核/独立只读候选研究视图，不作为U31评分来源。
- 动态维度validator仍只校验结构/资格，不计算评分；raw-source lineage和风险reviewer身份/证据内容未认证；动态评分、历史回放/样本外仍待完成。
- PR #554保持Draft/Open；U31未注册、未调度、未部署、未生产运行。该回读不改变任何历史来源PR状态。


## 动态维度评分资格防误报修正（2027-01-01）

- 结构validator曾将完整的自报验证回执和非空lineage ID直接转成 `formal_scoring_eligible=True`，但没有验证回执身份/签名、事实真实性或raw-source lineage；这是结构状态越权表达评分资格。
- 现已改为结构状态与正式评分资格分轴；缺少可信验证器时 `formal_scoring_eligible=False`，调用方自填认证字段不能解锁。新增防绕过测试。
- 精确代码HEAD `6055f697299278319a83adab079b73e0d213394c` 四条workflow SUCCESS，全仓3222 tests通过；动态维度26项、统一规则文档7项通过，manifest 29/0/2。
- 此修复不提供评分引擎；正式评分、可信lineage、历史回放/样本外仍待完成。PR #554 Draft/Open，U31未注册/调度/部署。


## 2027-01-02 当前统一口径与精确测试回执

- 旧四周期/25分制从当前评分规则降为历史兼容；开放WHAT维度是未来正式评分对象，WHEN/WHERE/WHY是上下文元信息。矩阵契约§现行规则澄清、架构现行评分澄清、蓝图§48.8与M-23 G04状态统一。历史§7.4/早期快照保留并标记为非当前口径。
- M-23：G03票到达10/30为描述性 `evidence_observed`；G04动态维度评分为 `declared_only_not_implemented`。不把10/30误作基础特别推荐门槛。
- 新增3项跨文档守卫，防止固定4×25当前措辞、M-23 G03/G04状态冲突回归。测试初次误将历史解释句判为冲突，已收窄为只守护现行评分断言。
- 分支在旧base之后落后main 5个提交，逐项核实均为自动运行更新 `.worker.lock`；通过非强制merge commit `b58bca4b3841ed60d2ef39b154b014782f0ea7f2`同步，不强推、不改main。
- 精确代码/测试HEAD `95de2badedc3848d3dc545789ed3ba81987a7055`：四条workflow SUCCESS（Core `53173515597`、U27 `53173515555`、U28 `53173515511`、Freshness `53173515532`），全仓3225 tests；动态维度26项、文档守卫10项；manifest 29/0/2。
- 95de之后的蓝图/总览/单元蓝图/进度/审计文件同步属于文档增量；最终HEAD必须另行精确CI验收。PR #554仍Draft/Open；U31未注册/调度/部署/生产运行。


## 2027-01-02 风险审核底层布尔绕过复核与修复

- 上层风险回执校验始终返回pending，但底层 `build_u31_unit_assessments()` 之前允许调用方直接传入 `risk_review_verified=True` 等布尔参数，存在绕过可信身份/证据验证的入口不一致。
- 已移除底层适配器的三个自报风险布尔参数；适配器内部固定传入未验证状态。可信reviewer身份注册和证据内容验证器未接入前，所有结构合格回执仍pending。
- 两项原绕过测试改为要求直接传参抛出TypeError；跨文档守卫新增签名检查。纯策略分类函数仍支持由未来可信验证器提供的明确布尔输入，但候选适配器当前不暴露该通道。
- 两单元基础特别推荐入口未改变；风险未核验仍special_pending_risk_review；未认证风险True只作unverified warning，不直接否决。上游单元不受影响。
- 最新代码/测试改动HEAD `1cc4266828195136e8e216c3055ede29a7a4a847`；最终完整CI以PR #554最新HEAD回执为准。PR保持Draft/Open，U31未注册/调度/部署/生产运行。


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


## 2027-01-02 当前主线候选增补（保留历史回执）

### U31 #557
- 实时PR回读：HEAD `52e6772b8913fb8675a392888b2dfe00d47f0301`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，8 ahead / 0 behind，111 changed files；Draft/Open。
- 四条精确HEAD工作流全部SUCCESS：Core `53177086926`、U27 `53177086979`、U28 `53177086945`、Freshness `53177086913`。Core/U28日志均为3227 tests / OK，manifest 29/0/2。
- 这是从#554来源能力移植到最新main的候选；#554保留历史。仍未注册/调度/部署/生产运行。

### U13 #559
- 实时PR回读：HEAD `03b31dd23345dea61602fc0f764c8cace65d54a5`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，1 ahead / 0 behind，9 changed files；Draft/Open。
- Core `53177881282`、U28 `53177881209`、Freshness `53177881165` 均SUCCESS；Core/U28日志均为2980 tests / OK，manifest 29/0/2；此路径未触发U27。U13 flow-window专项35项以PR正文回执为准，日志待独立复核。
- 证据ID受控登记表默认空；未经审核的单位证据不能授权成交额分母。当前分母比值仍UNKNOWN，净额窗口不被连带否决。

### 当前融合边界
- 两个不同合格独立业务单元正式触发仍是U31基础特别推荐入口；不恢复固定四周期门槛，也不加资金正向硬门槛。
- 代码/CI通过不等于合并、注册、部署、生产运行或真实数据验收。动态评分、历史回放、样本外验证、reviewer身份/证据正文认证、raw-source lineage、语义互补/冲突识别和跨仓自动同步继续列为未完成项。


## 2027-01-02 U31 fact-lineage enhancement ported to current-mainline PR #557

- Cross-AI/source-index review found PR #557 is the current-mainline candidate at latest main; PR #554 remains historical. No parallel third integration line was created.
- Selectively ported the new internal fact-reference verifier from the later PR #554 branch: `ci/u31_fact_lineage.py`, its unit tests, matrix integration and matrix regression tests, plus current contract/architecture/blueprint/overview updates.
- The verifier checks exact public `fact_id`/`fact_version` against immutable local snapshots with SHA-256. It proves internal content linkage only, not supplier/collector identity or raw-source authenticity. Missing/legacy/mismatched refs remain UNKNOWN.
- Declared string diversity is no longer presented as authenticated supplier independence: `source_independence.state=unknown` until trusted source identity is available; `declared_reference_state` is descriptive only.
- PR #557 pre-port exact HEAD `da48b126aa8be839b53f6fa7cb49e987a19396cd` had four successful workflows and 3227 full-suite tests in Core/U28. These receipts do not validate the post-port HEAD; new exact-head CI is required.
- PR #554 is preserved; no force push, close, merge, registration, schedule, deployment or production change.


## 2027-01-02 U31内部事实引用内容完整性精确验收

- 当前PR #557 HEAD `c6168f48b09f06d0fb394d1ce6f068d967a710d5`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，24 ahead / 0 behind。
- 事实引用验证器 `ci/u31_fact_lineage.py` 已接入U31证据矩阵；7项专项测试覆盖哈希匹配、payload变更、legacy引用、facts库缺失、非法日期/kind、gzip和元数据差异。
- 其能力严格限定为公开fact_ref对本地已存储facts快照（存储层不可变性未验证）的SHA-256内容核对；不证明供应商身份、采集器身份、raw-source真实性、数据授权或独立供应商。相关状态继续为UNKNOWN/NOT_CONNECTED。
- 精确HEAD四条CI全部SUCCESS：Core `53179952085`、U27 `53179952076`、U28 `53179952041`、Freshness `53179952023`；Core/U28各3236 tests / OK；manifest 29/0/2。
- 动态评分、历史回放、样本外验证、可信reviewer认证、raw-source真实性和语义理由融合仍未完成；PR保持Draft，U31未注册/调度/部署/生产运行。


## 2027-01-02 U31事实引用范围与失败闭环

- 当前整合PR #557 HEAD `8f4fce48e99aeac03189e577c096965b4ed76a3a`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，28 ahead / 0 behind；Core/U27/U28/Freshness四条精确HEAD工作流全部SUCCESS，Core/U28各3236 tests / OK，manifest 29/0/2。
- fact_ref验证器范围仅为本地已存储快照在读取时的SHA-256内容一致性；存储层不可变性未验证，供应商/采集器身份、raw-source真实性和供应商独立性仍UNKNOWN。
- fd673旧HEAD因文档契约测试仍硬编码“不可变事实快照”而失败；更新测试为验证 `verification_scope` 与 `storage_immutability_state` 后，8f4fce全绿。
- #532/#541/#542/#544/#545/#546/#547/#548/#550/#551的关键实现已在当前#557候选中有更新版本；逐项评论已同步，旧分支保留历史，不直接叠加合并。


### U31主线治理闭环最终回执（2027-01-02 +08）

- 当前PR #557 HEAD `abd04a5bae1f24591e84e1631ce89b76af92c4d2`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，30 ahead / 0 behind。
- 五条精确HEAD工作流全部SUCCESS：Core `53182604090` / Job `164689552369`（3237 tests / OK）；U27 `53182604099` / Job `164689552159`；U28 `53182604082` / Job `164689552057`（preflight + manifest成功）；Freshness `53182604240` / Job `164689553871`；Error fingerprint map `53182604086` / Job `164689551968`。U28 manifest 29 units / 0 errors / 2 warnings。
- E-178：旧文案测试断言已修复；E-179：ERRORS blob SHA、fingerprint map、AGENTS/selfcheck/preflight marker闭环已修复；两项错误均有最终精确HEAD验证记录。
- Fact-lineage仍仅为本地已存储快照内容SHA-256核对；存储层不可变性未验证，供应商/采集器/raw-source真实性及供应商独立性未认证。
- PR #557保持Draft/Open；U31未注册、调度、部署或生产运行。动态评分、历史回放、样本外验证、可信风险审核、语义理由融合仍未完成。


## 2027-01-02续接：多AI规则与U31主线最新状态

- 最新代码-bearing提交为 `195861a49a3ac3c041da679ba442d4c053490731`；其新增 `MULTI_AI_OPEN_COLLABORATION_WRITE_SCOPE_001`，覆盖多AI并行贡献、任务拆分、共享文件单写协调和全局规则变更协商。该规则已进入AGENTS、启动自检、preflight必需标记与负向测试。
- 该代码-bearing HEAD的五项精确CI全部SUCCESS：unit-tests `53208920822` / Job `164772978379`（3,237 tests / OK）；receipt-lineage `53208920823` / Job `164772978491`；notification-safety `53208920820` / Job `164772978378`；fingerprint-map `53208920833` / Job `164772978638`；freshness `53208920931` / Job `164772978600`。治理manifest 29 units / 0 errors / 2 warnings。
- #557随后只追加本进度与本融合图的交接记录；本文件更新前分支HEAD为 `d5f16bbf7fbeb3e6285c88037f31080e0b4f95b1`。这两份文档更新后的新HEAD仍须等待新一轮精确HEAD CI；不得把代码-bearing HEAD的旧CI冒充文档更新后HEAD验收。
- PR #549的四文件治理贡献与#557规则功能重叠，但#549仍为独立Draft/Open分支，审查时相对main diverged 4 ahead / 13 behind，另含生成的 `reports/notifications/outbox/.worker.lock`。不整支合并、不关闭；待逐文件Blob/语义/依赖审查确认独有价值后再处理。
- #558/#559/#560是U14 provider-probe权限门、U13成交额分母证据门、U14指数序列身份规范化三个独立候选，分别保留各自PR和验收，不被U31吸收。其精确HEAD历史测试回执已写入PROGRESS。
- U31仍未注册、未调度、未部署、未生产运行；动态WHAT评分、历史回放/样本外、可信reviewer身份/证据正文认证、raw-source供应商/采集器真实性、语义互补/冲突识别、跨仓自动拉取同步均未完成或UNKNOWN。


## 2027-01-02 主线推进后分支融合状态更新

### 最新主线
- main=`84ed668df1f23ae5822bd5db1376c7d32eef4064`；PR #562已合并U13/U14 data-trust与provider gate；PR #564已合并U26短周期review候选。原#559/#560/#558能力已通过集成进入main，#530/#526旧候选不再并行维护。
- U13/U14/U26的已合并代码不再从历史PR分支重复移植；U13来源授权与U14来源授权仍分轴管理，U14手动probe gate不授予U13端点使用权。

### 当前U31唯一候选
- PR #557 HEAD=`2cefa7be94b1a404c2a5d1b8ee8e0d094a13ff7a`；相对当前main 35 ahead / 0 behind，117个净变更路径；五条精确HEAD workflow SUCCESS，Core/U28各3256 tests / OK，manifest 29/0/2。
- 已将U13/U14/U26主线新提交与U31独立元数据合并：U13 evidence_only、U26 support_only；已合并U14 provider-rights规则与多AI开放协作规则，保留U31事实血缘范围声明。上游业务逻辑、评分与推荐结论不被U31覆盖。
- PR #549开放协作规则已选择性移植至#557并关闭为superseded/unmerged；保留原分支历史。多AI并行开发不受限制，仅同一共享文件/不可分割写入范围设单一协调写入者。

### U30共享文件待办
- U30唯一综合候选仍为PR #527，HEAD=`c2df9a02b1b0ce3174a23b265abb2c3a6d464906`；相对当前main 19 ahead / 60 behind。其U30专用schema与U31理由元数据都修改`core/pool.py`，由单一写入者做最小字段合并和Blob回读后，再刷新U30候选。U30旧HEAD测试回执不能代替刷新后验证。
- 其他U30子PR #512/#515/#517/#522已关闭为superseded/unmerged；保留分支与提交历史，不再并行叠加。

### 其他独立候选与数据边界
- U14历史指数基准权利hold文档PR #528：HEAD `44bb2833eb9d458fce521bd759a50ff1dffc2086`，2 ahead / 0 behind，仍为文档候选；书面授权前不发起在线probe。
- runtime-data最新有效自然数据截至2026-12-31；U13、U14与U26的最新覆盖和数据缺口以PROGRESS当前章节为准。2027-01-01/02非交易日skipped记录不构成新市场事实。
- U31未注册/调度/部署/生产运行；动态评分、历史回放/样本外、可信reviewer/证据正文、raw-source身份/真实性、语义理由融合仍未完成。中央学习仓PR #197仍未部署Cloudflare Preview，也没有跨仓自动拉取/后台同步证据。
