# 自我学习箱｜段 59-C 呼应升格影响上界只读观测：困难、解决思路与办法（2026-12-29）

规则：`FUND_ATTITUDE_PROMOTION_IMPACT_001`；基线 main `6e056d9c`（#319 已合并）；候选分支 `feat/fund-attitude-promotion-impact-20261229`。

## 一、59-A 之后还缺什么（决策依据问题）

- **困难**：59-A 的 `readiness.status` 回答的是"能否提交 Owner 审阅"，但 §42.5 的升格是**改评分公式**的高风险动作，Owner 真正会问的是"**若现在批准，最多影响多少条 U19 复核**"。只有状态、没有影响面数字，决策仍可能凭"运行效果看起来好了"的印象作出。
- **解决思路**：把决策依据拆成两个正交量——**门槛**（是否具备审阅条件）与**影响面上界**（批准后的最大作用范围），两者都做成可复现的只读观测。
- **办法**：补段 59-C（新规则 ID），以 U19 `sector_alignment_annotated` 为上界；59-A（门槛）→ 59-C（影响上界）→ 59-B（决策与实施）构成完整证据链，段 60/61/62 不整体顺延、不重编号。

## 二、先核查重复，再造新工具

- **困难**：资金态度线已积累 6 个测试文件与多个 `ci/` 审计入口，再加一个工具很容易与既有能力重叠（例如 `test_fund_attitude.py` 已钉死五态分类、加减分映射、呼应标注"score unchanged"；`unit_fact_dependency_audit` / `governance_manifest` 已覆盖依赖与清单；59-A 已覆盖门槛）。
- **解决思路**：动手前逐项列出"已有层回答什么问题"，确认**没有任何层回答影响面上界**才新建。
- **办法**：核查 `tests/test_fund_attitude*.py`、`tests/test_u19_replay_pit.py`、`tests/test_sector_flow_diagnostics.py` 的守卫清单与 `ci/` 脚本清单，确认互补而非重复；新工具只做上界估计 + 阻塞原因 + 交叉核对，不复制五态/加减分/白名单语义。

## 三、复用状态机而不是重写第二套

- **困难**：新工具若自己也实现一套"就绪度"判断，两份状态机会逐渐漂移，与"共享单一源"原则冲突。
- **解决思路**：跨 `ci/` 模块直接调用已上线的 59-A 纯函数，把结果作为**交叉核对字段**输出。
- **办法**：`build_impact_report()` 调用 `marker_checks` / `sector_checks` / `readiness_status`，产出 `impact.readiness_cross_check`；测试 `test_readiness_cross_check_is_reused_not_reimplemented` 断言真实回执下为 `blocked_pre_merge_receipts`，并与 `gap_status(summarize_u19(...))` 对账。

## 四、只给上界，绝不臆造分值表

- **困难**：`sector_alignment_annotated` 的契约是"非 `SECTOR_FLOW_UNKNOWN` 的条目数"，内含 `mixed`（中性）态；公开回执不区分 `resonant`/`counter`/`mixed`，且 §42.5 的呼应加减分**分值表从未由 Owner 决策**。若工具输出"预计加 N 分/减 M 分"，就是在替 Owner 定评分规则。
- **解决思路**：把"不定义评分规则"做成结构不变量 + 明确的语义说明。
- **办法**：`score_delta_table_defined` 恒 False、`score_formula_unchanged` 恒 True、`promotion_approved` 恒 False；`observed.note` 写明只给上界、不推断各态条数或分值；`impact_estimable` 状态的建议仍写"须 Owner 决策分值表与启用时点"。

## 五、情景推演必须与观测严格隔离

- **困难**：为了给未来回执提供前瞻量化，需要 `--assume-aligned N` 这类合成输入；一旦与真实观测混在一起，容易被误读为"已经有 N 条呼应标注"。
- **解决思路**：观测与情景在报告里分层独立，情景恒带 `SIMULATION_ONLY` 标记且不回写任何字段。
- **办法**：`estimate_scenario()` 返回独立 dict（默认 `{"performed": False}`）；`impact.status` 只由 `observed.status` 决定；测试 `test_scenario_is_simulation_only_and_never_changes_observed` 断言加情景前后 `observed` 字典与 `impact.status` 完全相等。

## 六、字段语义凭名字想当然的第二次教训

- **困难**：延续段 59-A `summarize_u19` 不含失败分类键的教训，本段若不核对 `sector_alignment_annotated` 的生成逻辑（`units/u19_double_check.py` 第 232–236 行：统计 `alignment != SECTOR_FLOW_UNKNOWN`），很容易把它写成"会拿到加减分的条数"。
- **解决思路**：**读生产代码里的计数表达式**再定语义，不按字段名推断。
- **办法**：报告措辞统一为"可能受影响的复核条目上界"；`_as_count` 拒绝布尔/负数/非整数/文本，畸形值降级为 0 并给出 `no_alignment_annotation` 阻塞原因，测试 `test_as_count_rejects_*` 与 `test_malformed_annotated_field_degrades_to_zero_not_exception` 钉死。

## 七、共享表格编辑残留重复文本（本轮实际踩到并修正）

- **困难**：向 `docs/audit/...` 决策记录表插入第 9 项时，编辑只匹配了第 8 行的**行首片段**，替换后原行剩余内容被粘到新行末尾，形成一行 7 个 `|` 的畸形表格；若直接提交，文档一览表会被破坏且不易肉眼发现。
- **解决思路**：对 Markdown 表格类共享文件，编辑后必须做**结构校验**而不是只看 diff。
- **办法**：写后用脚本检查决策记录区每一行 `|` 数是否为 5（4 列），发现第 9 行残留立即精确删除；后续所有共享表格编辑沿用"写入前后回读 + 列数/行数校验"清单。

## 八、调度治理与分层纪律

首要检查点复核：`runtime-data` 仍 `638283b`，三上线标记字段回执 0 条；`xiaoyi-scheduled-run` 自 09:48:06Z 起 2 小时 9 分无 schedule 事件 → E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 同类调度通道风险持续，判为**非代码故障**；建议由测试钉死"不 dispatch、不 rerun、不 cancel"。

沙箱测试（18 tests + 全量 1013）／真实 runtime-data 历史回执**静态只读观测**（影响上界 0 条、三项阻塞原因齐）／内存情景推演（SIMULATION_ONLY）／精确 HEAD CI／自然 schedule／真实行情质量／生产验收逐层分开；本工具**不产生**自然回执。

## 九、边界

未改任何单元代码、评分公式/阈值/推荐逻辑、五态资金态度与 U19 加减分、板块呼应是否加减分（仍只标注）、`core/fund_attitude.py` 四态判定、`fund_flow_daily` 事实语义、U13 轮转、U19 回放 PIT 门禁与血缘、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未新增 coverage 键（故无需双白名单登记）、未引入备用板块源、未 dispatch/rerun/cancel、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交。
