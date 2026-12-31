# coverage 漂移证据分层只读对账契约（COVERAGE_DRIFT_EVIDENCE_TIER_001）

> 段 106｜2026-12-30 23:2x +08｜Owner「继续优化推进」
> 唯一权威契约；工程入口 `ci/coverage_drift_evidence_audit.py`；模式 `read_only_zero_adjudication_fail_open`（只读、零裁决、fail-open）。
> 本契约只做证据分层与纪律固化，**不构成白名单批量登记、单元注册/调度或生产接线授权**。

## 一、对账与实测（先对账再动手）

开工时同步最新 main 并逐项回读，不以段 105 回执冒充本轮实测：

| 核查项 | 本轮实测（2026-12-30 23:2x +08） |
|---|---|
| 主仓 main | `afc24417`（`reports: 自动运行产出 2026-12-30T15:02Z`，23:02 +08）；PROGRESS 顶部仍第一百零五段 |
| 云仓 main | `1c958a21`（段 105 资料权威回写） |
| `runtime-data` | **`508d69e7`**（`runtime snapshot 52775715847`，15:02:26Z = 23:02 +08），37 份 `data/logs/ci_*.json` 回执 |
| 开放对象 | 22 个开放 PR（21 Draft）、9 个开放 Issue；15:00Z 后无新增 PR |
| 自动化任务 | 6 个全 ACTIVE、首跑均 **2026-12-31**（本契约不触发任何运行） |
| 三层白名单 | `ci/snapshot.py::_safe_ci_coverage/allowed` **136**、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS` **137**、`core/pool.py::_PUBLIC_NESTED_FIELDS` 394（AST 可见常量计数 379，见下文口径） |

**四维取证结果**：`units/u*.py` 共 **342** 个 AST coverage 顶层键，其中 **155** 个未登记在 `ci/snapshot.py`；37 份真实回执中出现但**未在回执层登记**的键为 **0**（唯一例外 `market_all`，由 `_safe_ci_coverage` 专用嵌套分支与 `_safe_public_tree` 处理，非缺陷）。分层计数：`aligned` 4、`no_receipt` 7、`runtime_evidence_gap` 21、`whitelist_gap` **0**。

典型单元素材：U28（`u28_pre_layout`）3 次运行只见 5 键（源码 32 键），段 96 登记的广域路径诊断键尚未在真实回执出现；U28 仅剩 3 个未登记 AST 键为 `broad_error` / `broad_queue_pending_after` / `sampling_rule`（自由文本或机内键，按段 95/96 纪律排除）；U26 10 次运行只见 `library_total` / `new_cases` 2 键（AST 20 键）；U23 10 次运行只见 `day` 1 键（AST 16 键）；U24/U25/U30/U08/U12 无自然回执。

## 二、真实缺口（为什么立项）

段 97 结尾「下轮候选（另立项）：U30 24 键、U26 18 键、U23 15 键、U24 12 键、U25 19 键等复盘/学习诊断键，逐项取证后再决定是否登记受控标量」与治理审视报告「coverage 漂移 177 键，逐单元取证、只登记受控标量，不照抄 AST 全量」都把**证据分层**留给了接手者，但没有任何机器可判读的入口区分：

- **可登记的缺口**＝真实回执出现、且三层白名单未登记的受控标量（`whitelist_gap`）；
- **不可登记的缺口**＝源码有键、回执从未产出（`runtime_evidence_gap`）或单元根本没有回执（`no_receipt`）。

若下一段 AI 直接按 AST 批量登记 155 键，就是段 95 已明令的**反模式**：照抄 AST 全量、放宽自由文本/机内键白名单、把「未产生运行态历史」误修成「白名单漂移」。同理，也不能反向把「回执未见键」误判成「代码没上线/部署失败」——段 97 已证明要靠前序键是否可见来区分。

## 三、四维分层定义与重启条件

脚本以 `--root` 只读解析 `units/u*.py`（AST 只取 `coverage = {...}` 与 `coverage["k"] = ...` 的顶层键，不 import 单元）、`ci/snapshot.py` 的 `allowed` 集合；以 `--receipts-dir` 只读扫描 `ci_*.json` 的 `receipts` 取每单元运行次数与 coverage 键集；输出每单元 `ast_key_count` / `receipt_key_count` / `natural_runs` / `unregistered_ast_key_count` / `whitelist_gap_keys` / `tier` / `requires`。

| tier | 定义 | 重启条件 |
|---|---|---|
| `whitelist_gap` | 真实回执出现但回执层白名单未登记的键 | 逐项取证（源码键集/运行次数/回执键集/三层探针）后只登记受控标量，三层同段登记 + 精确 HEAD CI + 授权合并 |
| `runtime_evidence_gap` | 源码有键、白名单未登记，真实回执从未产出 | 等真实运行态历史自然产出该类键；**不照抄 AST 全量、不放宽自由文本白名单** |
| `no_receipt` | 该单元无自然运行回执 | 等自然回执；单元未注册/未调度不作违规判定，不触发人工运行 |
| `aligned` | 回执键已登记且无未登记 AST 键 | 无需动作，保持只读回读与状态分层 |
| `unknown` | 白名单或回执证据不可读 | 检查文件可读性，fail-open 不判违规 |

**口径说明**：`market_all` 恒从 `whitelist_gap` 排除（专用嵌套分支）；`pool_public_nested` 输出的是 AST 可见常量计数（379），与运行时真实集合大小（394）不同，只作登记规模线索、不作裁决或精确键集断言；`tier` 是**分类不是裁决**，`requires` 是重启条件不是执行指令。

## 四、为什么只做只读对账（不批量登记）

本轮四维取证已证明 **真实回执中 `whitelist_gap` 为 0**，即段 95/96/97 之后三层白名单对「真实出现过的键」已经完整；155 个未登记 AST 键全部属于运行态证据缺口或无回执单元。此时任何批量登记都既无实证收益、又会破坏「自由文本/机内键不进白名单」的红线，还违反 `RULE_TO_CALLSITE_CLOSURE_001` 要求的「能力已存在但未接线则补最小接线、已有实现但缺真实证据则优先补审计」。

因此本段**唯一新增物是一张只读证据分层视图 + 契约 + 守卫**，不改 `ci/snapshot.py`、`ci/governance_summary.py`、`core/pool.py` 任何白名单，不改单元代码，不新增规则外的调用入口。

## 五、行为与保护（零裁决 / fail-open / 双负向）

- **只读**：脚本只读取文本与 JSON，向 stdout 打印；不改白名单、单元、回执、调度/cron/Secret/Runner、通知、交易、U08、`runtime-data`；不写云仓资料。
- **零裁决**：`adjudication` 恒 `none`；无 blocked/approved/eligible 结论，无注册/合并/派发指令；`policy` 固化 `no_ast_bulk_registration` / `only_controlled_scalars` / `tiers_are_classification_not_verdict`。
- **fail-open**：文件缺失、AST 解析失败、JSON 损坏、`--receipts-dir` 未传一律降级为 `unknown` 或空证据，绝不抛异常、绝不因缺证据判违规。
- **双负向守卫**：既不把「AST 未登记键」报成 `whitelist_gap` 或可登记缺口，也不把「回执未见键」报成「代码未上线/部署失败/违规」；不把 `market_all` 计为漂移。
- **不建第二套**：不新建中央调度器、门禁、身份认证入口、第二套 schema、第二套反馈包或第二套比较器。

## 六、硬边界与状态分层

未改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、三层白名单、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；未注册 U30、未启动 P6/P7；未编辑或合并其他窗口 PR；不 `run_now`/dispatch/rerun/cancel；未改 6 个自动化任务 cron/status/prompt/触发器；未追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值；不构成买卖建议。

**状态分层互不冒充**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 真实运行态历史 / 白名单登记 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收。

## 七、接手清单（下轮「继续」先读）

1. 读 `PROGRESS.md` 第一百零六段、本契约、`ci/coverage_drift_evidence_audit.py`、§48.5 三个续节、段 105 契约与段 97 契约。
2. 每次「继续」先重跑：`python ci/coverage_drift_evidence_audit.py --root . --receipts-dir <只读 runtime-data data/logs 展开目录>`；重点看 `summary.total_whitelist_gap_keys` 与 `tier_counts`，**只有 `whitelist_gap` 出现时才可立项登记受控标量**。
3. 若某单元从 `runtime_evidence_gap` 转为 `whitelist_gap`，按段 97 四项取证（源码键集/运行次数/回执键集/三层探针）单独立项，三层同段登记、排除自由文本与机内键，再走精确 HEAD CI 与授权合并；不得跨单元批量扩项。
4. 12-31 08:30 后按段 104 R3 清单只读核对三席位首次自然回执，未到达一律 UNKNOWN，不提前宣告完成。
5. U30 并线、P2 许可、P7 评审、阶段 2 schema 与 R4 架构能力仍需 Owner 单独授权；讨论稿/草图入图不作权威记录。

## 八、验证

| 项 | 结果 |
|---|---|
| 行为测试 | `tests/test_coverage_drift_evidence_audit.py` |
| 静态/双负向守卫 | `tests/test_coverage_drift_evidence_tier_contract.py` |
| 四处接线 | `AGENTS.md` 规则段、启动自检段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记元组、`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 |
| 文档 | `docs/deployment.md` 第十九节、`docs/blueprint.md` §48.5 第三个续节（不新增章号）、`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 106 条目、`PROGRESS.md` 第一百零六段、`docs/self_learning/2026-12-30-coverage-drift-evidence-tier.md` |
| 云仓 | 资料权威回写（自我学习摘要 + README 指针 + 当日反馈 + 成功案例 + T4 板），不改推荐与 provenance |
| 真实冒烟 | 37 份回执 / 32 个单元文件：342 AST 键、155 未登记、**0 whitelist_gap**、`aligned 4 / no_receipt 7 / runtime_evidence_gap 21`、`adjudication=none`、白名单计数 136/137/379（AST 可见常量） |


## 2026-12-31 续接说明

本文件上方的 136 / 137 是 2026-12-30 形成的历史基线，不代表后续主线白名单永久固定。U13诊断候选PR #486新增6个受控coverage标量后，候选分支的当前计数为 snapshot=142、governance=143；对应行为测试与本契约测试均同步更新。该候选基于最新main `db6ec5262fa6b3f6ea16efddc862f896fa45ed03`，尚未合并，主线计数以合并后的实际HEAD为准。
