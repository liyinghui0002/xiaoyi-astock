# U31 跨单元精华提炼语义学习记录

日期：2027-01-01  
范围：U31 架构深化、正式单元触发与四周期解耦、观察票误计数纠偏。

## 一、问题与根因

早期 U31 方案容易把“两个周期正向共振”误当成所有基础特别推荐的唯一入口。这样会漏掉妖股雷达、市场生态、老龙头复活、遗漏扫描等不同专业单元之间真实的异构发现交集。

另一个实现风险是把矩阵的 unit_count 直接当作正式触发数。实际 unit_count/units 是所有带标的票箱的描述性覆盖数，其中包含 watch/pending/early_watch；若用它判定正式共振，会让“一个正式推荐单元 + 一个观察单元”误入多单元候选。

## 二、纠正规则

1. 基础特别推荐审核入口：同一股票至少两个不同合格业务单元正式触发。
2. 四周期保持并行解释/评分支线和增强层依据，不再是唯一基础入口。
3. 单元触发数、理由数量、证据来源数必须分开统计。
4. 同一单元多理由/多票箱/多输出只计一个单元；正式票与观察票严格分层。
5. 两个独立业务单元引用同一底层来源，仍记录两个策略发现，但事实独立性标记 shared，不得冒充两份独立事实。
6. 单元独立性、理由独特性、供应商独立性、raw-source lineage、时间独立性和结果非复制分别核验。
7. U31保留原始专业理由，只负责跨单元去重、互补提炼、冲突识别、风险审查和自己的综合结论；不得替代上游研究。

## 三、本轮落地

- 新增 docs/U31_CROSS_UNIT_SYNTHESIS_ARCHITECTURE.md。
- 新增 core/u31_unit_convergence_policy.py，提供独立纯函数策略。
- 新增 tests/test_u31_unit_convergence_policy.py，11项隔离测试。
- U31契约和单元蓝图追加语义深化。
- 矩阵新增 formal_unit_count / formal_unit_ids / observation_only_units；resonance_candidate_symbols 改为按 formal_unit_count >= 2，避免观察票误触发。
- 新增回归测试：一个正式推荐单元 + 一个仅watch单元不得构成正式共振候选。

## 四、边界和未完成

- unit-convergence 纯函数尚未接入矩阵真实输入/输出。
- 目前函数要求调用方先证明 eligible_business_unit 与 public_output_qualified；不能把任意目录中的 latest.json 自动当作合格注册单元。
- 动态注册发现、真实输出schema归一化、理由语义映射、supplier/raw-source lineage可信构建、冲突融合、综合评分、历史回放和样本外验证仍待完成。
- U31未注册、未调度、未部署、未生产验证。
- 既有四周期策略函数保留为周期支线；未来由决策编排层分别调用单元共振和周期分析，不能让其中一条覆盖另一条。

## 五、验证证据

- U31 unit-convergence 纯函数和11项测试已在 PR #532 的 HEAD 84e5968172c4cb2dc3345b5487e9df0a8c84a2f4 对应的 U28 unit-tests Run 53080192133 中执行；日志显示全量 3102 tests OK。
- 后续矩阵正式票计数纠偏与回归测试提交发生在该Run之后，当前最新 HEAD 尚无对应CI回执，不得把旧Run说成覆盖新提交。
- 最新PR #532 HEAD由远端PR元数据回读；所有新文件及更新文件须继续精确HEAD验收。

## 六、预防

今后U31任何共振判断必须先区分：谁正式触发、谁仅观察、理由是什么、底层事实是什么、证据是否独立、是否互补或冲突。不能用一个 unit_count、一个 cycle_count 或一个 source_count 替代全部判断。任何架构升级先更新契约和验收场景，再接线代码，最后按实际HEAD测试和回读。


## U31风险核验显式状态修正（2027-01-01）

回看单元共振纯函数发现一个默认值歧义：major_risk=False / key_counterevidence=False 若未显式证明风险核验完成，可能把“尚未检查”误当成“确认无风险”。现新增 risk_review_verified：
- 两个正式合格单元触发但风险核验未完成/UNKNOWN：输出 special_pending_risk_review，保留共振事实，不误报最终特别推荐。
- 风险核验已完成且无重大风险/关键反证：输出 special。
- 已确认重大风险/关键反证：U31自身输出 not_recommended。
风险核验只是负向保护，不要求多凑周期、额外正向信号或全单元票齐。
新增1项测试，单元共振纯函数测试从11项增至12项；旧HEAD 84e596...上的11项/3102 tests记录仅为历史回执，不覆盖本次风险状态改动。


## 注册清单驱动的矩阵决策适配层（候选实现，2027-01-01）

新增 core/u31_matrix_decision_adapter.py 与 tests/test_u31_matrix_decision_adapter.py（14项测试）。适配层接收现有只读治理清单（由调用方提供）和U31矩阵快照，按注册unit_id、非私有状态、日期合格已加载输出及STRONG_BOXES正式票契约生成逐标的单元触发；watch/pending/early_watch不计正式触发；未注册输出拒绝；U08排除；清单中未来U32+自动识别。它只生成候选层结果，不修改原矩阵/上游、不生成综合分/排名、不注册/调度。

边界必须明确：
- raw-source lineage仍为UNKNOWN；matrix source_refs不能冒充raw-source lineage，独立事实来源不虚增。
- 未提供逐标的风险回执时，两个正式单元触发保留为special_pending_risk_review；风险回执必须有review_id、reviewer_id、匹配data_date和非空evidence_refs才通过结构检查。
- 当前回执仅做schema/date/evidence-reference结构检查，**不等于验证reviewer身份或实际读取核验引用证据**；生产级风险事实核验/来源认证仍未完成。
- 适配层尚未接入U31正式CLI/工作流/生产输出；治理清单由调用方传入，不触发registry、调度、运行时写入。


## U31 P0-01公开输出身份与隐私核验第一轮（2027-01-01）

### 发现与复用
- 回读PR #532矩阵原型后确认：`load_outputs()`此前只用目录名生成unit_id，没有核对JSON内部`unit_id`；固定U08排除虽有保护，但不能完整覆盖符号链接目录别名与未来隐私排除扩展。
- 复用既有`ci.snapshot.EXCLUDE_UNITS`作为隐私排除权威源，不另建第二份私有单元名单；复用矩阵既有只读输出目录，不引入调度器或新的数据池。
- 决策适配器原先把manifest缺失/非布尔`private`状态近似视为公开，存在UNKNOWN被误判为公开的风险。

### 实现
- `load_outputs()`现在拒绝符号链接输出根目录、符号链接单元目录/文件、越出输出根目录的路径和非直接子文件。
- 公开输出必须满足目录名与JSON内部`unit_id`严格相等；缺失/非法ID、目录/JSON错配均拒绝并记录`units_rejected_identity`。
- 私有排除动态复用`ci.snapshot.EXCLUDE_UNITS`并保留U08静态保护；排除清单不可读/结构不合法时fail-closed，不加载输出。
- `core/u31_matrix_decision_adapter.py`现在要求注册manifest行的`private`必须是字面布尔`False`；缺失、字符串`"false"`或其他类型均按UNKNOWN拒绝。
- 新增4项矩阵身份/隐私测试和2项适配器隐私状态测试。

### 测试失败、根因与预防
- 首轮CI在HEAD `de65724c1be5626b78ba860a96cb96a785d55447`出现1项新测试失败：符号链接夹具同时保留了一个合法真实目录，测试却错误断言“所有输出都应为空”。
- 根因是测试预期过严，不是实现允许符号链接别名；正确行为应是保留真实目录输出、拒绝别名目录。
- 修正断言后，精确代码/测试HEAD `85288798982b7c14c8bf64a22970817c4fa98576`：U28 Run `53084757368` / Job `164382448966` SUCCESS，日志显示 **3125 tests OK / 0 failures**，preflight通过且`expected_pr_head_sha`与该HEAD一致；U27 notification-safety Run `53084757326` / Job `164382448691` SUCCESS。
- 预防规则：符号链接负测必须分别断言真实目录保留、别名拒绝；不得把“拒绝别名”扩大成“拒绝合法目标目录”。

### 未完成边界
- 当前矩阵层仍可把未注册目录作为描述性到达观察；正式决策适配层通过manifest成员匹配拒绝未注册ID。描述性到达与正式推荐计票必须保持分离。
- manifest仍由调用方传入，尚未接入唯一矩阵CLI中的`ci.governance_manifest.build_manifest()`；业务职责资格、公开输出schema资格和manifest来源真实性仍待P0-02。
- 未来U32+只有在权威manifest真实动态生成并传入后才能纳入；当前不能宣称完整动态发现已验收。
- 风险回执身份认证/证据读取、raw-source lineage、唯一输出接线、历史回放/样本外、隔离负测、M-03审查仍未完成。
- PR #532当前文档HEAD `c7c16be999b2e2169e47dcae430000f3ad506886`是上述代码/测试HEAD之后的文档提交；此后未再改代码。PR #532仍Draft/Open，未合并；U31未注册、未调度、未部署、未生产验收。
- Freshness Run `53084757353` FAIL只因PR事件base仍为旧SHA `1c00bf1c24186d89a49ce28fbf1c2ea7f3b0a7a8`，当前main为`81bea79b9d1616872724a246094394453a6aea93`，head落后3个提交；没有改运行锁、没有force-push或合并main。


## 七、P0-02职责资格与公开票行schema落地（2027-01-01）

### 规则
1. “已注册且非私有”不等于“独立业务单元”。单元类必须显式声明`u31_eligibility_class`；基类默认UNKNOWN；只有`independent_business`和`independent_research`能成为正式票来源候选。
2. U05当前是市场级`ENV:MARKET`上下文，不是个股正式票；U13当前是资金证据/观察输出，不是个股正式票；U28是独立研究来源，不是买入指令；U08私有排除。
3. 未来U32+由权威manifest动态发现，但默认UNKNOWN；必须在自身类元数据显式声明资格，禁止静态ID白名单。
4. 正向正式票和负向`doubted`证据行都必须有合法symbol和非空reason；普通观察票可以无reason，但必须有合法symbol。可选字段类型异常则标记不合格。
5. 结构schema不等于事实认证：不证明来源权威、raw-source lineage、事实真实性或审核者身份。
6. 矩阵内的`formal_unit_count`只是结构合格强票箱计数，不应用角色资格；最终正式计数只能由适配器结合权威manifest计算。
7. 不合格负向行不得进入doubt_map，否则可能用畸形/空理由错误否决；source independence和正向风险字段也只使用结构合格行。

### 本轮实现
- 新增`core/u31_unit_eligibility.py`与`core/u31_public_output_schema.py`。
- `core/unit.py`增加只读默认角色字段；U01–U29各自声明角色。
- `ci/governance_manifest.build_manifest()`动态输出角色、派生资格与汇总；`audit_consistency`检查非法角色、未知角色、私有角色不一致和未注册角色引用。
- `ci/u31_resonance_evidence_matrix.py`对正向票、观察票、负向doubted行进行结构校验；不合格行不参与正式计数/来源独立性/负向否决。
- `core/u31_matrix_decision_adapter.py`同时要求manifest根schema、consistency.ok、privacy bool、角色派生资格、矩阵根schema与逐行结构资格；强票箱必须support，观察箱必须observe；unknown box/stance mismatch/source_refs malformed拒绝。
- 新增角色纯函数、manifest CLI subprocess、公开schema、矩阵和适配器回归测试。

### 失败与恢复记录
- 首次运行治理manifest脚本时，`python ci/governance_manifest.py`报`ModuleNotFoundError: core`。根因是新导入放在仓库根目录加入`sys.path`之前；将导入移到路径初始化之后，并新增真实子进程CLI测试，随后manifest CLI通过。
- 公开票行状态名从旧`observation_only_no_formal_ticket`改为`schema_qualified_observation_only_no_formal_ticket`后，测试允许列表未同步，出现1项测试失败；修正契约枚举断言后，精确HEAD测试全绿。预防：变更输出枚举时必须同步更新所有消费者/断言。
- 回读矩阵实现时发现`qualified_evidence`先于`evidence`赋值；在新CI前修正排序/过滤顺序，确保先构建证据列表再筛选。
- 主线Freshness失败不是代码测试失败：main新增5个自动报告提交，唯一改动文件为`reports/notifications/outbox/.worker.lock`。不覆盖、不强推、不为通过Freshness擅改运行时锁。

### 验收证据与边界
- PR #532精确HEAD`064cfba77e72dabfcbb24650dccf35a0c776ad36`：U28 Run`53089055796`、U27 Run`53089055822`、Core Run`53089055793`全部SUCCESS，各3157 tests OK。
- manifest artifact`18381481575`回读：29个单元，正式资格候选8个，unknown 0；U05 context_only、U13 evidence_only、U08 private、U28 independent_research符合预期；2个warning为既有U01/U03 cron映射告警。
- 代码仍是候选适配层：manifest尚未从唯一矩阵CLI直接构建；风险回执身份/证据内容未认证；raw-source lineage未建立；未注册、未调度、未部署、未生产验收。


## 八、四周期证据层与最终推荐决策分离；严格布尔与重复票治理（2027-01-01）

### 复用与修正规则
- 回读PR #535的4文件补丁，确认已有实现可直接复用；将其逻辑复用到PR #532，不再重写一套策略。PR #535仍未合并，且基于旧#532 HEAD；避免将同一功能重复合并。
- 四周期策略只能描述证据质量：`cycle_tier`取`cycle_insufficient/cycle_support/cycle_enhanced/cycle_top/cycle_vetoed`，并恒定`recommendation_decision=False`。基础特别推荐唯一由不同合格业务/研究单元正式触发的共振决策负责；不要求先满足2/4周期。
- 风险、关键反证、风险核验完成、理由互补、事实来源独立、市场接受度、强资金、技术响应、历史验证均必须是字面bool；`"false"`、`"true"`、整数`1`不能通过。
- 隐私状态必须严格为`private_data_present is False`；缺失、None、字符串或True均拒绝。
- 同一单元多个票箱/理由只计一个单元；重复行必须披露；若同一单元的理由类型或raw-source lineage冲突，单独记录冲突，不虚增票数。
- 测试样例中U05是`context_only`，不能再作为正式业务单元示例；正式两票示例改用U06+U03等确实有独立业务职责的单元。

### 实现与验收
- 复用PR #535的`core/u31_recommendation_policy.py`、`core/u31_unit_convergence_policy.py`及对应测试，进入PR #532提交`d675a357dc417edb995e3d887bdb12b28cd3baf7`。
- 四周期层不再产生最终special；单元共振层严格bool、隐私fail-closed、重复行披露。
- 精确HEAD `d675a357dc417edb995e3d887bdb12b28cd3baf7`：Core Run`53089963118` / Job`164398987815`、U28 Run`53089963094` / Job`164398988007`、U27 Run`53089963154` / Job`164398988149`均SUCCESS，各`3162 tests OK`。
- d675之后的PR #532提交仅追加契约、单元蓝图、PROGRESS与自学习文档；compare确认无代码文件变化，3162项测试证据仍对应完整代码/测试HEAD `d675a357dc417edb995e3d887bdb12b28cd3baf7`。

### 预防
- 不能把周期证据层级和单元共振决策层级共用一个`tier=special`字段；必须使用`cycle_tier`并显式`recommendation_decision=False`。
- 任何布尔输入都不得直接`if value`或`bool(value)`接受外部值；必须严格类型验证，未知/非法输入保持UNKNOWN。
- 正式触发测试夹具必须遵循权威角色表；不能用U05上下文票模拟独立业务票。
- 复制/吸收并行PR前，先核对精确diff和测试；已复用的PR不得再次独立合并造成重复实现。


## 八、权威manifest到唯一矩阵CLI的只读接线（2027-01-01）

### 本轮规则与实现
- 矩阵CLI增加显式`--evaluate-convergence`。不传参数时保留原矩阵行为；传入后由CLI直接调用`ci.governance_manifest.build_manifest()`，实时读取注册表、角色声明、隐私和一致性，再调用U31矩阵决策适配层。
- 结果放入`u31_convergence`；摘要包含注册数、正式资格候选、逐标的正式触发数、pending/special/否决数量、治理一致性和UNKNOWN边界。
- Markdown输出同步显示U31状态。矩阵原始描述字段不被覆盖；输出无综合分、无排名、无投票、无上游写回。
- 该接线只读取manifest源码与公开输出目录，不调用单元run、不调用调度器、不触发GitHub Actions、不写runtime-data。U08仍由manifest private状态和适配器双重排除。

### 暂时越过项
- 风险审核者身份认证/证据读取：`not_connected_pending`，两票基础事实保留但状态为`special_pending_risk_review`。
- raw-source lineage：`unknown_not_inferred`，不从`source_refs`猜测。
- 四周期真实4×25评分、理由语义模型、历史回放/样本外：保留独立增强任务，不阻塞矩阵和CLI接线。

### 验收
- 精确代码/测试HEAD：`82e2d51b893d189b37226639936a6c98d16af851`。
- Core Run`53101162029`/Job`164434254619`、U27 Run`53101162014`/Job`164434254628`、U28 Run`53101162017`/Job`164434254858`全部SUCCESS，各`3164 tests OK`；U28治理manifest输出29 units、0 errors、2 warnings。
- Freshness仅因PR base相对main落后3个运行锁快照提交失败，未改锁/未强推。


## 九、后续主链收敛与防重复（2027-01-01）

- PR #532的`--evaluate-convergence`只作为过渡接线；最终唯一只读入口由PR #545的`ci/u31_recommendation_entry.py`承担，内部新鲜构建权威manifest。后续不要再造第二个CLI/manifest入口。
- PR #545后续栈把注册身份/隐私/公开envelope、动态公开融合范围、风险回执fail-closed和单入口收敛到一条线。U28精确HEAD CI 3186 tests OK。
- PR #545复核发现严格bool与privacy UNKNOWN保护回退；PR #546复用PR #535既有纯函数/测试恢复，U28精确HEAD 3190 tests OK。
- PR #547把理由融合拆成独立保守阶段：只做NFKC+空白+casefold后的精确文本去重，保留原始理由；不删除标点、不推断同义、不自动判定互补。理由类型、语义冲突和来源lineage仍UNKNOWN。
- 根本规则：有证据的部分继续运行；未知项显式UNKNOWN/pending并登记后续，不作为全局进度硬门槛。不得因某一层未完成而暂停矩阵、单入口、回归和文档同步。


## PR #547最终验收回读（2027-01-01）

- PR #547代码/测试HEAD`710503548af7a86f5da32974a75412d7ae353e0b`：U28 Run`53103061710` / Job`164440125032` SUCCESS，3198 tests OK；治理manifest 29 units、0 errors、2 warnings。
- 最终修正：未匹配反对理由仅为`unmatched_reason_not_classified`，语义冲突保持`unknown_not_inferred`；仅精确规范化文本匹配才报告精确文本对立。
- PR #547后续HEAD`af93b9464f79e242c446a7b850781d2156d79900`仅追加PROGRESS/架构/契约/学习文档，未改变代码/测试。
- Freshness失败原因仍为PR base落后main 3个运行锁快照提交；未改锁、未强推。PR #547仍Draft/Open。


## 九、动态WHAT维度与交互项schema落地（2027-01-01）

### 规则
1. U31不预设4/6/8个固定市场维度，也不固定权重。只有WHAT是维度本体；WHEN时间尺度、WHERE证据来源/lineage、WHY策略视角为正交描述轴。
2. 维度必须版本化，状态仅research_candidate/experimental/validated/deprecated；同一dimension_id允许保留多个版本，(dimension_id, version)唯一，不能覆盖历史。
3. 每个维度记录definition、boundary、regime_applicability、time_horizon、evidence_contract、source_lineage_policy、missing_state、interaction_ids、validation_receipt、activation_reason、deactivation_reason。
4. missing_state严格区分unknown/insufficient/not_applicable；不得填0、不得缩小分母制造虚高。
5. 交互项绑定两个维度的精确版本、两端证据引用、fact lineage、时间对齐状态、关联/因果边界、baseline/candidate模型与增量价值验证。相关性不得冒充因果，共享事实不得重复计分。
6. 只有历史回放、时间外/样本外、分市场状态、基准对照、漂移/稳定性、失败样本分析全部通过且增量价值为正，才可validated并申请正式评分。
7. schema通过只表示结构合格，不表示事实真实、供应商身份认证、reviewer身份认证或raw-source lineage已认证。
8. 旧四周期降为legacy_current_candidate_model；保留兼容解释，不作为固定4×25/100分模型、不要求完整度、不设置资金周期最低准入。
9. 两个不同合格业务单元正式触发仍是基础特别推荐入口；动态维度仅用于U31自身解释和经验证的强化/评分，不得成为基础入口门槛。

### 实现与验收
- 新增`core/u31_dynamic_dimension_contract.py`与25项测试；覆盖开放数量、候选/实验/验证状态、验证回执、弃用原因、交互证据、因果边界、UNKNOWN及版本历史。
- 精确HEAD `0a634fa17b5b79fd7466e1860fa11bcfafeb802a`：Core/U27/U28三组CI均SUCCESS，各3185 tests OK。
- 注册准入审计G04曾因依赖旧四周期文案失败；改用`U31_DYNAMIC_DIMENSION_REGISTRY_V1`契约标识后通过。此类架构迁移必须同步更新依赖文案的审计器/断言。
- Freshness仍因PR base落后main 10个运行锁快照提交失败，唯一文件为`reports/notifications/outbox/.worker.lock`；未改锁、未强推。

### 失败预防
- 新模型必须有稳定schema/version标识；审计器不能以某句自然语言是否出现作为唯一判据。
- 版本化注册表必须允许历史版本并存，唯一键为(id, version)，交互项也须绑定两端精确版本。
- 未验证维度只作研究/解释；风险身份、事实真实性和raw-source lineage未接入时明确DEFERRED/UNKNOWN，不阻塞主链。


## 十、动态维度初始研究目录与正交轴补强（2027-01-01）

- 新增`docs/examples/u31_dynamic_dimension_registry.seed.json`，初始列出8个WHAT候选与5个交互假设；全部为research_candidate、没有已验证证据、validated计数0，不是runtime registry。
- research_candidate交互项可在没有真实证据/lineage时保留为假设，但输出必须是evidence_state=unknown且不可评分；experimental必须补齐两端证据和fact lineage；validated必须完成历史回放、时间外/样本外、分市场、基准、漂移、失败分析和正向增量价值。
- 评估记录WHAT之外的正交轴：WHEN窗口、WHERE来源类别/lineage、WHY策略/研究视角；三轴未齐时保持valid结构但formal_scoring_eligible=False，不把缺失伪装成负向或0分。
- 当前样例目录是研究起点而非最终维度清单；未来可新增、合并、版本升级或deprecated，不固定数量或权重。
