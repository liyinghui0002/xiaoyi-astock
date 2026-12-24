# 小单元回测机制与多PR集成协调图

- 日期：2026-12-23
- 目的：让接手的AI、模型、开发者和单元维护者先理解现有分支依赖与重叠，再决定从哪里继续；避免重复开发、错误合并、父子PR漂移和把CI误当生产验收。
- 本文是集成路线与状态快照，不替代各PR最新状态。每次接手必须重新读取GitHub PR head/base、文件清单、最新Actions和main的PROGRESS/ERRORS。

## 一、不可改变的业务分工与发现逻辑（所有AI必须遵循）

1. **首要目标**：尽可能提前发现龙头、妖股头部；不把事后确认当作提前发现。
2. **不预设主线与候补方向**：头部尚未明确时，系统并不知道最终谁胜出。不得先假定主方向、情绪延续、接力对象或候补名单。多个方向、个股和关系假设并行观察；启动、分化、扩散、切换、接力、退潮均是待验证的可能状态，不是先验结论。
3. **候补是动态发现的关系**：当新的证据逐渐显示某标的可能竞争头部、补涨、接力或替代时，才建立/更新候补关系；允许多个候选并存，允许关系随证据变化或被推翻。不能因“头部不确定”就把候补逻辑写成“已知头部之后的固定替补”。
4. **发现后持续跟踪**：情绪延续、分歧、接力、二波、切换和退潮研究用于验证头部及候补的生命周期、竞争关系和风险，不替代提前发现目标。
5. **U28是跨单元反向发现入口**：U28既自主扫描低位预布局、非传统题材、社会叙事和常规单元遗漏，也重点调用共享小单元回测机制，对龙头、妖股、补涨、接力以及其他选股方向做历史反向探索。U28可向其他单元提交漏检线索；其他单元也可向U28提供公共证据和独立研究结果。互通是证据与研究意见互通，不是私有数据库互读、指挥、审批或覆盖。U28保留独立观察轨迹。
6. **回测机制是全系统共享基础设施**：它为U28提供重点支持，但所有小单元可按各自数据契约和职责调用；全系统可用它做历史发现、负样本检查、规则验证、遗漏归因和版本对照。它不是选股单元，不新增U29，不成为中央评分器、否决器或生产交易决策者。
7. **U26是A股业务学习闭环**：负责案例、正负样本、漏检/误报归因、OutcomeLabel、实验版本、样本外复测和效果追踪；回测机制提供工具，U28提供重点反向发现，各业务单元独立复核适合自己的改进。GPT全局工作方法自学习与小艺A股业务学习保持独立。
8. **多AI意见必须进入系统升级**：保留所有获授权参与选股的AI/策略的原始候选、看好/看空理由、替换建议、证据、as_of、提交时间、模型/策略版本和后续结果。通过统一反馈入口比较同一时点不同意见的发现差异、漏选、误判、提前量与风险收益；不只保留融合结论，不以多数票覆盖少数意见或单元判断。
9. **独立原则**：单元独立观察、判断、状态、日志、候选和失败隔离；共享公共证据、回测设施和可追溯反馈，但不共享/覆盖私有业务判断，不设统一评分/否决门。

## 二、当前PR与依赖关系快照

| PR | 作用 | 当前关系/状态 | 主要重叠与协调要求 |
|---|---|---|---|
| #39 | 总蓝图、U26学习闭环、多单元研究职责文档 | Draft，base main | 与#42/#38在README、PROGRESS、ERRORS、blueprint等文档路径重叠；文档整合时必须保留双方新增内容 |
| #42 | PR #35主线恢复与独立单元基础，作为父线 | Draft，base main | 父线；包含U01–U27多个单元、registry、同步回放测试及U10等改动 |
| #49 | U13/U14旧恢复入口 | Closed，superseded by #51 | 保留历史分支/提交，不再作为合并目标；当前子线为#51 |
| #50 | Watchdog旧恢复入口 | Closed，superseded by #52 | 保留历史分支/提交，不再作为合并目标；当前子线为#52 |
| #38 | PIT点时回测引擎、ReplayContext、OutcomeLabel与现有单元适配 | Draft，base main | 与#42在U10–U13、U26、同步回放测试、README/PROGRESS/ERRORS/blueprint等路径有重叠；不可直接盲合并 |
| #51 | U13/U14刷新后的证据生产者子线 | Draft，base #42最新父线 | 当前有效U13/U14子线；135/135 exact-HEAD tests SUCCESS；父线合入后仍须改基main重验 |
| #52 | Watchdog刷新后的回执验证子线 | Draft，base #42最新父线 | 当前有效watchdog子线；116/116全套与5/5专项SUCCESS；父线合入后仍须改基main重验 |
| #34 | U06妖股叙事发现、资金承接规则与历史证据研究 | Draft，base main，曾报告mergeable=false | 与#42的U06代码和多单元文档有潜在重叠；刷新差异后再恢复，不重复做已完成的叙事规则和七股证据整理 |

### U28现状

- U28已通过既有PR进入main，拥有独立运行组、私有状态、观察箱、候选箱、推荐箱和watchdog补跑。
- U28不属于正式U01–U27 PLANNED统计，也不新增U29。
- PR #38此前的PIT适配器覆盖U03/U06、U10–U13和U26，但尚未证明U28真实业务单元可经PIT adapter运行。
- 2026-12-23在PR #38分支新增tests/test_u28_pit_adapter.py，通过真实U28PreLayout、公共market_all历史事实、mode=test和独立临时状态目录验证适配器接入；随后同一adapter又由U01Leader、U02SecondLeader、U03OldLeader、U05Ecosystem和U06DemonRadar独立复用。
- 首轮测试失败是测试夹具没有创建临时目录，不是U28生产代码问题；修复后PIT CI Run 51228466088 SUCCESS、PR回归Run 51228472695 SUCCESS、U28 isolated tests Run 51228472701 SUCCESS（108/108）。随后U05/U06共享adapter复用新增测试通过：PIT Run 51229044135、PR Run 51229051618、U28 isolated Run 51229051537均SUCCESS（109/109）。再增加U01/U02板块成员与K线fixtures、U03历史K线fixtures：PIT Run 51229571944、PR Run 51229579144、U28 isolated Run 51229579179均SUCCESS（111/111）。这只证明该合成输入接入路径和隔离边界，不证明历史真实U28发现能力或生产连续运行。

## 三、文件重叠与正确集成顺序

### 1. 父线与子线
- 先稳定PR #42父线；当前有效子PR为#51/#52，#49/#50已关闭为superseded历史入口。
- PR #42父线有新提交后，#51/#52必须从最新父线重建或同步；保留#49/#50旧分支与失败回执，不强推覆盖。
- PR #42合并后，#51/#52分别改基最新main，核对文件差异只包含U13/U14或watchdog自身改动，再跑精确HEAD完整测试和专项测试。

### 2. PIT回测与父线交汇
- PR #38不能直接和#42并行合并后假设自然兼容。它们共同修改U10–U13、U26和tests/test_synchronized_unit_replay.py等接口。
- 先冻结#42最终父线版本，再把#38的core/replay.py、core/unit.py、core/pool.py和PIT引擎按文件逐项整合到最新父线；对U10–U13、U26采用“父线当前业务逻辑 + PIT证据消费适配”的内容级合并。
- 每个冲突文件必须检查原有生产逻辑、历史fact optional/required语义、UnitStore箱体契约、私有状态隔离和回放网络阻断；不能以整文件覆盖解决。
- 同步回放测试应保留父线原有单元覆盖，再增加PIT适配器和U28回归，不允许只保留某一分支的测试集。
- PIT核心和U28适配器可以继续在#38独立分支迭代，但合并前必须做父线集成分支的精确HEAD全套测试。

### 3. 蓝图与业务规则
- #39的蓝图文档变更与#42/#38的README、PROGRESS、ERRORS、blueprint变更需做内容级合并。
- U06的叙事研究以#34已完成的规则/证据矩阵为基础；后续代码增强应在现有U06量价路径上增加可选叙事证据，不得删除原策略或把缺源当负分。
- E编号必须以全局docs/error-id-registry.md为唯一分配入口。当前分支间ERRORS内容有不同进度，合并前必须先汇总并查重；不得从旧分支复制编号。


### 4. 已回读的精确文件交集（GitHub PR changed-files清单）

- **#38 ∩ #39（4）**：ERRORS.md、PROGRESS.md、README.md、docs/blueprint.md。
- **#38 ∩ #42（10）**：上述4个文档 + tests/test_synchronized_unit_replay.py、units/u10_announcement.py、units/u11_theme_sentiment.py、units/u12_risk_profile.py、units/u13_fund_flow.py、units/u26_learning.py。
- **#39 ∩ #42（4）**：ERRORS.md、PROGRESS.md、README.md、docs/blueprint.md。
- **#38 ∩ #49（5）**：ERRORS.md、PROGRESS.md、README.md、docs/blueprint.md、units/u13_fund_flow.py。
- **#38 ∩ #50（2）**：ERRORS.md、PROGRESS.md。
- **#42 ∩ #49（11）**：父子线共享的workflow、ERRORS/PROGRESS/README/blueprint、U13/U14测试与实现文件；这是预期stacked依赖，不是可直接独立合并的差异。
- **#42 ∩ #50（2）**、**#49 ∩ #50（2）**：ERRORS.md、PROGRESS.md；合并时必须统一父线最新记录，不能后写覆盖先写。

因此，#38与#42的核心代码交集集中在U10/U11/U12/U13/U26及同步回放测试；整合策略是逐文件合并，不得用#38整文件覆盖#42。文档交集必须保留两个分支的完整新增段落，再做重复编号和状态去重。

## 四、逐步落地路线

### 业务逻辑与协同补充（2026-12-23）
- [x] 修正头部未明时的候补逻辑：开放多方向并行探索，候补关系由证据动态形成，不预设情绪延续或接力方向。
- [x] 明确U28跨单元反向发现职责：自主补漏并调用共享回测研究龙头、妖股、补涨、接力及其他方向；向其他单元反馈线索，保持私有判断独立。
- [x] 明确回测是全系统共享研究/升级基础设施，不设U29。
- [x] 明确多AI独立选股意见统一反馈、保留原始分歧并按同一as_of比较，纳入U26 A股业务学习闭环。
- [x] 第一阶段已实现多AI反馈入口结构化追加存储与原始回读：`core/ai_feedback.py`、`tests/test_ai_feedback.py`、U26 `submit_ai_feedback()` / `read_ai_feedback()`；PR #39 Run 51230515675 SUCCESS。相同反馈幂等、同ID冲突拒绝。
- [ ] 后续实现外部模型连接/自动采集、同as_of对照报表、差异归因、OutcomeLabel关联和版本效果追踪；当前不声称自动模型协作已接通。


### 阶段A：回测底座与U28先行接入
- [x] 建立PIT EvidenceRecord、StrategyVersion、manifest、OutcomeLabel和ReplayContext时间边界。
- [x] 建立UnitBase mode=test adapter，隔离生产state和shared_pool发布。
- [x] 新增U28真实单元的PIT adapter合成回归测试（PR #38分支，Run 51228466088 / 51228472695 SUCCESS）。
- [x] U05市场生态与U06妖股雷达独立复用同一adapter（Run 51229044135 / 51229051618 SUCCESS；U28 isolated 109/109）。
- [x] U01龙头、U02补涨龙、U03老龙头通过manifest adapter消费各自点时事实/来源fixture（Run 51229571944 / 51229579144 SUCCESS；U28 isolated 111/111）。
- [ ] 增加U28历史market_all、逐日K线、宽快照队列和观察箱轨迹的as-of证据包；严格区分归档、公开重建和代理重建。
- [ ] 用多个历史阶段和正负样本回放U28，记录首见日期、watch/candidate/recommend晋级、漏检与退出原因；不得只挑后来上涨的样本。

### 阶段B：各单元独立接入和协调

**迁移状态（2026-12-23）**：PR #38分支的 `scripts/replay_seven_stock_pit_proxy.py` 中U03/U06已迁移为逐单元 `EvidenceRecord → PITBacktestEngine.prepare → run_unit_with_pit`，各自manifest绑定自身参数SHA，U03历史K线fixture纳入证据清单；新工作流正在验证。`scripts/replay_seven_stock_multiunit_anchor.py` 的U10–U13也已迁移为逐单元manifest adapter，历史公告/题材/公司/资金fact分别形成EvidenceRecord；修复后锚点回放workflow仍待精确HEAD结果。迁移的意义是统一manifest哈希、证据拒绝清单和运行回执，不会把代理重建升级成严格归档盲测。
- [ ] U04/U07建立自己的历史输入映射、PIT回放与漏斗回执；U01/U02/U03/U05/U06/U28已有adapter合成接入测试，仍需补各自历史证据与多阶段盲测。
- [ ] U10/U11/U12/U13/U14按各自数据源和可得时间补齐公告、题材/舆情、公司事实、资金、行情与universe证据；缺项单独降级。
- [ ] U08/U09及盘中单元按各自时间尺度和私有持仓隔离设计回测输入；不把日线回测冒充盘中回测。
- [ ] 各单元独立运行、独立状态、独立结果；共享的是证据和回测基础设施，不是私有判断。

### 阶段C：U26业务学习与系统升级闭环
- [ ] U26只消费成熟、证据等级合格且精确匹配case_id/symbol/signal_as_of的OutcomeLabel。
- [ ] 正样本、负样本、假启动、漏选、过早退出和未成熟样本都保留。
- [ ] 新信号先成为独立实验版本；旧版/新版同as_of对照，按时间切分并进行样本外/walk-forward复测。
- [ ] 通过复测后，由相关业务单元独立复核升级建议；不自动改写生产参数。
- [ ] 升级后继续用真实运行回执观察效果，检验是否真的提高提前发现能力、候补覆盖或风险收益。

### 阶段D：扩大证据与效果验证
- [ ] 补全点时universe（含退市、ST、停牌、历史板块成员）和字段覆盖矩阵。
- [ ] 逐步补分钟入场、交易成本、滑点、涨跌停可成交、停牌与容量模型。
- [ ] 建立purged walk-forward、最终留出集、负样本和市场阶段分层。
- [ ] 对比提前发现时间、覆盖率、头部命中、候补/补涨/接力命中、漏报误报、过早退出、最大回撤和扣费后增量价值。

## 五、每个AI接手必须执行的协调协议

1. 先刷新main、所有相关PR的head/base、文件清单、最新Actions、PROGRESS、ERRORS和蓝图；本文件的状态快照不可替代实时回读。
2. 建立“已完成/进行中/被依赖阻塞/尚未开始”清单，按路径和测试回执去重，避免重复开发。
3. 对每个任务标明所属单元、依赖PR、输入证据、输出回执、私有状态边界、是否触及生产。
4. 可独立的工作并行推进；等待CI时先处理其他独立单元/数据源/文档协调，再回查运行结果。
5. 失败时读日志定位根因、修复最小范围、增加回归测试；保留失败运行，不覆盖历史。
6. CI成功只证明对应测试；真实schedule、跨workflow持久化、实时来源可用性和策略有效性分别验收。
7. 任何AI不得声称未执行/未验证的工作已完成；不得因某一单元缺源而阻塞其他单元。



### 多AI反馈入口第一阶段实现与双分支协调（2026-12-23）

- PR #39与PR #38均已同步 `core/ai_feedback.py`、`tests/test_ai_feedback.py` 和U26私有 `submit_ai_feedback()` / `read_ai_feedback()` 接口；PR #38保留其PIT OutcomeLabel消费逻辑，反馈账本与OutcomeLabel账本分离。
- PR #39最新测试Run `51230515675` SUCCESS（unit-tests）。PR #38修复后同一HEAD `3c38bc0d174cab0229e207f9a4177e5b8d2937b5` 的PIT CI Run `51230682791` 与U28 isolated tests Run `51230682793` 均SUCCESS。
- PR #38与#39的 `units/u26_learning.py`、`PROGRESS.md`、`ERRORS.md`存在内容重叠；后续集成必须保留PIT标签消费与AI反馈接口两组能力，按文件内容级合并。错误转义问题已登记E-70并在两条开发线同步。
- 尚未完成：外部AI连接、自动采集、反馈对照报表、结果标签关联、差异/漏选归因和样本外效果评估。

- U10–U13锚点脚本迁移首轮因字面量换行转义失败（E-72），已修复；最终锚点回放Run `51231598054` SUCCESS。

- E-73：两个七股回放入口初次adapter迁移暴露fact_id/collected_at被重生成；已改为沿用原始fact元数据，未放宽adapter校验。U10–U13 Run `51231598054`、U03/U06 Run `51231598152`均SUCCESS。E-74的旧变量引用也由Run `51231598152`成功验证关闭。


## 最新PR依赖状态回读（2026-12-23 10:00后续刷新）

- PR #42仍为Draft/open，base=main，当前父线HEAD `8749185af4411542e040d0e98e57448c39131158`；尚未授权合并。
- PR #51（U13/U14）base=PR #42父分支，HEAD `1889f91e65d633aa9db8422efbb666be83f299e7`，Run `51231621436` / Job `158246144754` 135/135 SUCCESS。
- PR #52（watchdog）base=PR #42父分支，HEAD `c248745167c3f2a2e2f3d0d94925e37b768b5f98`，Run `51231556594` 116/116 SUCCESS，专项Run `51231556600` 5/5 SUCCESS。
- 原PR #49/#50已关闭为superseded，旧分支/提交保留；后续协调只围绕#51/#52，不再向已关闭入口追加改动。
- PR #38与#39仍分别Draft/open、base=main；二者与父线#42在PROGRESS/ERRORS/README/blueprint有重叠，#38还与#42在U10–U13/U26和回放测试有代码交集。必须先统一全局编号登记、按内容合并、核对依赖，再考虑合并；本轮未合并任何PR。
- PR #42的 `docs/error-id-registry.md` 已补充登记E-64/E-65/E-69/E-70/E-71/E-72/E-73/E-74；E-66至E-68暂不复用，待历史分支扫描。


## 进一步回执核对（2026-12-23）

- PR #38最新进度HEAD `028963f793975196f8dc250c269d1d7dfc86753b`：PIT CI Run `51232236526` SUCCESS；U28 isolated tests Run `51232236658` SUCCESS。U10–U13锚点回放Run `51231598054` SUCCESS；U03/U06七股代理回放Run `51231598152` SUCCESS，170个唯一as_of、各单元170次mode=test全部success，Artifact `17620486512`，含1,435条独立proxy OutcomeLabel。结果仍是PROXY_RECONSTRUCTION，不证明严格归档历史系统记忆或策略有效。
- PR #39最新进度HEAD `abd78e5e3ddcb51099c3b7b35c9cb294dd4d09fc`：U28 unit tests Run `51232228245` SUCCESS。U26反馈入口测试已覆盖原始意见保留、相同内容幂等、同ID冲突拒绝、读回重提及test/normal文件隔离；反馈账本仍是人工/授权调用入口，外部模型自动连接与采集尚未接通。
- PR #42父线最新文档/编号登记HEAD `baae760576ae4c47da09aacd5870cc187b516feb`：独立单元测试与U28研究workflow正在运行；上一提交 `8fa3d4fcf0f734dbd98da76f17720c074b3b81b7`的两项CI均SUCCESS。父线仍Draft，尚未授权合并。
- PR #51/#52保持Draft并依赖PR #42；#49/#50已关闭为superseded，不能再作为活跃子PR使用。
- 编号协调：父线 `docs/error-id-registry.md`已登记E-64/E-65/E-69/E-70/E-71/E-72/E-73/E-74；PR #38/#39 `ERRORS.md`已回填对应详细记录。E-66至E-68暂不复用，等待历史分支扫描。


### U28跨单元研究入口最新回执

- PR #38在U28中新增 `run_cross_unit_pit_study()`，U28可在双方mode=test下指定任意目标单元，按目标单元独立manifest调用PIT adapter；只读取manifest批准的公共证据，不读取目标单元私有DB。
- 研究记录只追加到U28自己的 `cross_unit_studies.test.jsonl`；失败会被记录并返回，不阻断后续目标。测试已验证U28→U05/U06、一次故意失败后的继续执行，以及多行JSONL回读。
- 精确HEAD `1c29514fa8a980f932adbcc8973783f102127124`：U28 isolated Run `51232917695` SUCCESS（116 tests），PIT CI Run `51232917719` SUCCESS。该入口尚未进入main，也不接生产调度。


## 当前最新HEAD与CI状态复核（2026-12-23）

- PR #38：HEAD `1f1ada394863ddc2767e20f3040ca9f7f2bd92a5`，PIT CI Run `51233136597` SUCCESS；U28 isolated Run `51233136612` SUCCESS（116 tests）。同分支U03/U06代理回放Run `51231598152`、U10–U13锚点回放Run `51231598054`均SUCCESS。
- PR #39：HEAD `e3f3deeb670b209e2de6b7d4380d01ab2db5af6e`，U28 unit tests Run `51233185164` SUCCESS；该分支以文档协调为主，代码能力以PR #38实现和验证为准。
- PR #42：HEAD `2a26296ed6ffd7b3569fa0d558818d492249cf63`，独立单元测试Run `51233171510` SUCCESS，U28研究Run `51233171517` SUCCESS；全局E编号登记E-64/E-65/E-69/E-70/E-71/E-72/E-73/E-74/E-75已纳入父线。
- PR #51/#52仍为有效stacked children，依赖PR #42；#49/#50已关闭并保留历史。PR #38/#39/#42/#51/#52全部仍为Draft，均未合并main。
- main回读确认：`core/ai_feedback.py`和`docs/error-id-registry.md`在main尚不存在；main中的U28文件也不含`run_cross_unit_pit_study`。本轮变更只在PR分支，未进入main或生产。


### 用户补充后的多AI参与选股定义（2026-12-23，优先执行）

- 外部AI应从授权的shared_pool自行选取公共资料，分别执行各个选股小单元的逻辑，而非只评论小艺已有候选，也不是把所有单元混成一个模型。
- 外部AI不做面向用户的推荐/买卖指令；每个unit_id下只提交独立研究发现、候选和观察、关联关系、理由、证据、不确定性、观察与失效条件。
- 每个AI×每个小单元形成独立记录，可进入该单元AI研究分区，或进入统一multi_ai_selection_pool按unit_id/provider/model/version/as_of索引。保留原始输出和分歧。
- U26逐单元对照小艺各单元与外部AI同单元逻辑结果，研究新增发现、漏选、误报、提前量和结果；外部AI记录不直接写业务单元私有状态，不投票、不融合、不覆盖。
- 当前代码已有的U26私有账本只是第一阶段存储原型。它尚未实现shared_pool读取授权/快照、外部AI运行调度、正式统一结果池和自动逐单元对照。下一步应先实现共享池只读快照接口和每AI×unit的运行契约，再接自动编排。


### 用户补充：多AI按全套小单元逻辑独立运行（2026-12-23）

- 外部AI不是只给小艺结论写评论；它们从shared_pool只读取公共资料，按U01–U28相同单元逻辑分别运行，逐单元产出独立选股研究结果。
- 严禁AI参与者向用户做买卖推荐；它们只提供系统内部候选/观察/排序/替换假设和证据。每条输出绑定AI、unit_id、unit_run_id、as_of、策略版本和证据引用。
- 输出允许放各单元AI分区或统一池；当前代码实现U26私有 `multi_ai_selection_pool.jsonl`，按unit_id分区。它不属于shared_pool，不是推荐池，不具备中央控制权。
- 学习单元负责同as_of对照各AI与小艺相同单元输出；不以多数票代替验证，不自动覆盖任何单元判断。自动拉取shared_pool、执行全部单元、采集AI输出和生成差异/结果报告仍未接通。
## 2026-12-23 多AI统一采集/调用/归档架构增量

- 用户确认目标：小艺主云仓统一采集公共资料，所有AI共同只读shared_pool；AI使用各自大模型逐个运行适用的U01–U28研究逻辑；每个AI×unit_id输出统一进入U26私有multi_ai_selection_pool，不向用户直接推荐，不写U27通知。
- 文档增量：docs/blueprint.md 27.12、docs/unit_blueprints/U26-multi-ai-feedback-learning.md补充、docs/multi_ai/agent_execution_protocol.md执行话术、PROGRESS.md状态说明。
- 统一采集设计：复用U14/主云仓采集器；来源级并发/速率限制、规范化请求去重、缓存、统一快照、data_need_request队列；外部AI不得自行直连供应商，避免模型数增加导致请求洪峰。
- 隔离调用设计：正式逻辑由主仓维护；优先受控只读接口，备用为指定commit的临时隔离副本；AI×unit_id独立run_id；research/test状态隔离，不占生产锁、不写生产state/shared_pool/runtime-data/schedule；U08持仓和U27通知明确排除。
- 三池边界：shared_pool/facts=统一公共输入；U26 multi_ai_selection_pool=统一AI研究输出；各单元私有库=本单元自己的业务判断。cross_unit_research_reuse为跨单元借用追踪账本方向。
- 当前仅完成文档与执行协议设计；尚未实现采集队列/快照权限、单元调用适配器、AI自动编排、自动归档和跨AI学习接口。后续逐阶段接入并分别验证，不以文档完成冒充生产完成。

## 2026-12-23 最新跨PR分支重叠与回测结果复核

- PR #34（U06叙事/资金闭环与历史回放研究）HEAD aab092ad0bce0ff2b636db1ff7048824e5ef67b7，相对main ahead 202 / behind 25；PR #42（主线独立单元优化）HEAD a964c2143306c9d8aa10ffc7753990a0f0132cc1，相对main ahead 227 / behind 4。两者分叉较大且共享core/replay、facts、pool、unit、U10/U13/U22/U28、PROGRESS/ERRORS/blueprint等路径，不能直接串联或双重合并。
- PR #34七股QTrade反事实回放Run 51196297580 / Job 158127801157 SUCCESS，Artifact 17606200856；七个目标日期的universe_rows为4,117–4,176，U03/U06均成功。U03进入Top60为5/7，U06进入Top40为6/7，七只目标至少被一个单元纳入各自阈值观察范围。该结果是当前代码在历史公开数据上的COUNTERFACTUAL_REPLAY，不是当年真实系统输出，也不是策略收益有效性证明。
- 具体结果（U03/U06排名）：大众交通23/10；四川长虹11/15；拓维信息22/20；常山北明2/14；日出东方57/74；葫芦娃274/39；九阳股份606/35。全市场重建行数约4.1k，不能表述为完整历史全A股5k+覆盖。
- PR #32（二六三案例）仅更新研究文档和PROGRESS，不改策略代码；案例证据指出U03/U13已有独立观察，U16继续预热，U19反向复核，U10/U11直接匹配仍未证实；不得把U13量价代理误报为主力资金确认。
- PR #57 U26对照器精确HEAD 0cf031b1a22ca3da6c190c71c32c09a0071a6836，Run 51244081893 SUCCESS（snapshot 1/1、comparison 10/10、feedback 7/7）。已补同日多次运行精确快照优先、strict身份规则和A股代码归一化。
- 集成建议：以更接近main的PR #42作为主线整合候选；从PR #34只挑选经验证且不重复的回放脚本、证据报告与U06设计文档，按文件内容审查迁入；PR #38/#57与PR #39/#54之间继续按父子依赖和PIT/多AI接口契约逐批整合。此为集成方案，不代表已合并或代码已迁移。


## 全局ERRORS编号交叉复核（2026-12-23）

- 再次扫描在途分支发现：E-103已由PR #55用于research模式fail-closed防护；E-104已由PR #56用于watchdog依赖顺序问题。U26对照器问题原拟使用E-103，发现冲突后未保留重复编号，已更正为E-105。
- PR #42父线的docs/error-id-registry.md已统一登记E-103（PR #55）、E-104（PR #56）、E-105（PR #57）。PR #57 ERRORS.md同步更正为E-105。
- 后续新增ERRORS编号必须先扫描main、父线、所有在途/替代PR分支和历史编号映射；不能只检查当前分支。
