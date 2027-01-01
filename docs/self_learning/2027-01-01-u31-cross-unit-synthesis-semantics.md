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
