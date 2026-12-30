# 2026-12-30｜第八十段：分层状态字段自洽对账（自我学习档案）

规则 ID：`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001`
蓝图：§45.27；入口：`ci/multi_ai_daily_feedback.py`（唯一反馈入口，不新增独立脚本）
守卫：`tests/test_multi_ai_daily_feedback_field_coherence.py` 87 tests

## 1. 本段要解决什么（缺口，先核查再动手）

段 74–79 把资金态度检查点、通知回执分层、多 AI 对比独立性分层依次落到各自唯一入口，
并在每日反馈包里层层加护栏：段 77 白名单透传段 76 分层结果、段 78 对账「已标注 ai_id ↔
本包观测 ai_id」、段 79 对账「四态分组内 ai_id ↔ declared/undeclared」。

复核后发现共同盲区：这三层都在校验**集合/归属**，没有任何一层校验**透传状态字段之间的
内部语义自洽**。段 77 的 7 项白名单字段（`layering_state` / `reveal_state` / `outcome_state` /
`provenance` / `declared_ai_ids` / `undeclared_ai_ids` / `outcome_horizons_declared`）是逐项
形状校验后原样透传的；如果标注被跨快照拼接（A 快照的 state + B 快照的 horizons）或手工
改写，完全可能出现：

- `annotation_covers_observed_ai_ids` 成立、`group_parity_verified` 成立，但 `layering_state`
  与四态分组的非空类别推出的状态矛盾；
- `reveal_shape_invalid` / `outcome_shape_invalid` 出现在四态分组齐全的标注里（段 76 只在
  `manifest_shape_invalid` 分支产生这两个状态，而该分支 `by_independence={}`，通不过段 77
  形状校验，因此组合不可达）；
- `outcome_state=outcome_data_not_supplied` 却声明 `T+1` / `T+10` 窗口。

审核时若不校验，会把不自洽标注当作有效分层结论。按 `RULE_TO_CALLSITE_CLOSURE_001` 与
V2 防重复开发，段 69 反馈入口、段 76 分层语义源、段 77/78/79 三层护栏都已存在，
**只扩展同一入口**，不新建平行反馈包/共享池/中央调度器/身份认证入口。

## 2. 思路与办法（可复用）

1. **机械重算而非重新生成**：`_expected_layering_state(counts)` 逐字复用段 76
   `comparison_layering_attribution` 的判定式，从 `by_independence` 四态分组的**非空类别集合**
   重算期望 `layering_state`（空或 ≤{UNVERIFIED, COPIED_REFERENCE} → `unverified_or_copied_only`；
   ≤{INDEPENDENT, NON_BLIND} → `independent_subset_declared`；否则 `mixed_independence_classes`）。
   这是消费侧对账，不重新解析共享池、不重新跑对比报告、不改段 76 任何输出。
   测试里用 4 组真实段 76 输出做「重算态 == 生成态」交叉验证，证明单一语义源未漂移。
2. **可达性对账**：把「段 76 哪些状态只在 `by_independence={}` 的分支产生」这一生成侧事实
   转成消费侧可判定规则：`reveal_shape_invalid` → `reveal_state_unreachable`；
   `outcome_shape_invalid` 与「无后续表现数据却声明窗口」→ `outcome_horizon_state_mismatch`。
   不引入任何语义推断（例如不从 `provenance` 推断独立推演是否成立），避免臆造。
3. **bounded 状态 + NOTES/HINTS + 白名单**：六态全覆盖、`COHERENCE_FIELDS` 13 项输出白名单，
   状态优先级形状 → 分层类别重算 → 揭盲可达性 → 结果窗口 → 自洽通过，fail closed 只记状态；
   `agreements` / `ai_only` 不合并、不求和，不把计数当共识证据。
4. **可选开关保证旧契约逐字不变**：`independence_bridge_section` 第 4 参数、`build_feedback`
   新关键字、CLI `--independence-coherence` 全部缺省关闭；无标注时桥接节本身不生成，
   开关无效。新键统一 `coherence_` 前缀或显式归属语义，不覆盖段 77/78/79 既有键。
5. **先红后绿**：先写 87 tests 跑出 13 failures / 69 errors，再实现 → 核心全绿仅剩
   8 项接线守卫与 1 项测试辅助语义问题 → 逐项接线后全绿。

## 3. 遇到的困难与解决

| 困难 | 根因 | 解决办法 |
|---|---|---|
| 会话重启后 `GH_TOKEN` 为空，一度以为凭据丢失 | `gh_env.sh` 只导出 `GITHUB_TOKEN`，首个核查命令查错变量名 | 回读 `gh_env.sh`（脱敏）确认唯一变量，`gh auth status` 显示 `Logged in ... (GITHUB_TOKEN)`；区分「变量未加载」与「未登录」，不重复索取凭据 |
| `test_no_annotation_is_not_checked` 误得 `coherence_verified` | 测试辅助 `_direct(annotation=None)` 把 `None` 当作「生成默认合法标注」 | 改为直接调用 `fb._independence_field_coherence(None, None)`，显式表达「未提供标注」，不改实现去迁就测试 |
| 期望态判定容易被写成第二套分层生成器 | 段 76 判定式若复制变形，会造成双重语义源 | 只做「从 counts 非空类别重算期望态」的单向纯函数，并用 4 组真实段 76 输出验证 `expected == ann["state"]`；所有常量复用 `compare.*` |
| 接线数字易错（preflight/paths） | 两个必需标记列表**各加 2 项**（规则 ID + 描述标记），paths 只加 1 行；首稿按「各加 1 项」预写 123 属误算 | 以实测为准：preflight 121 → **125/125**、paths 180 → **181**，并把 AGENTS / PROGRESS / §45.27 / 本档案中首稿 123 全部按实测更正为 125；历史段中的 `governance123/123` 等无关数字不动 |
| 并发窗口干扰 | 另一 AI 窗口（U30 系列，#365 仍开放）与段 79 收尾期间 main 多次前进 | 开工/合并前实时回读三仓 HEAD、开放 PR、近 15 个 Actions headBranch、无 `on: delete` 触发面、两仓无锁、本地无其他 agent 会话；同文件冲突以「保留双方」解决 |

## 4. 验证与状态分层

- 核心：`tests/test_multi_ai_daily_feedback_field_coherence.py` **87 tests**（常量/形状负例/
  期望态重算/分层错配/揭盲可达性/结果窗口/六态矩阵/证据纪律/桥接集成/旧契约/Markdown/CLI/
  接线守卫），先红（13 failures / 69 errors）后绿。
- 全量：`python3 -m unittest discover -s tests -p 'test_*.py' -q`；preflight 两个必需标记列表
  **125/125**；CI paths **181**；`governance_manifest.py --check` 29 units / 0 errors / 2 warnings；
  `unit_fact_dependency_audit.py` 32 units。
- 真实快照只读实测：154 条共享池历史快照经段 76 生成 `independence_layering` 后喂入反馈包，
  段 78/79/80 三层开关同时开启应分别得 `annotation_covers_observed_ai_ids` /
  `group_parity_verified` / `coherence_verified`；篡改 `state`、`reveal_state`、
  `outcome_horizons_declared` 应分别得 `layering_state_class_mismatch` /
  `reveal_state_unreachable` / `outcome_horizon_state_mismatch`。均为本地只读事实对账，
  SIMULATION_ONLY 标注不代表云仓实际产物或真实独立推演。
- 状态分层：候选分支 → 精确 HEAD CI → 转 Ready → 合并 main → 合并后 main 复验 →
  资料权威回写 → 分支清理登记 → 生产验收逐项独立记账；不跨级宣称。

## 5. 边界（本段未做）

不改 `core/multi_ai_pool.py` 白名单/schema、不新增 B/C 类字段、不追溯改写 154 条历史记录、
不写共享池 JSONL / runtime-data、不改单元代码/评分/阈值/推荐逻辑、调度组与
UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；不合并 #305、
不启用新触发器、不 dispatch/rerun/cancel、不开放外部 AI 写入或身份认证、不发送真实通知。
`coherence_verified` 只表示三条机械规则自洽，**不代表独立推演、揭盲完成或收益已核验**；
恒 `coherence_is_consensus_evidence=False` / `coherence_non_gate=True` / `coherence_is_gate=False`。
Owner 授权仅覆盖代码/文档/测试 PR 合并决策与仓库卫生治理，不扩张到部署或生产副作用。
