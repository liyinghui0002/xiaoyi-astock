# U30 并线准入只读对账契约（U30_MAINLINE_ADMISSION_AUDIT_001）

> 段 105｜2026-12-30 22:4x +08｜Owner「好，现在你去接管！把剩下的工作全部弄完」
> 唯一权威契约；工程入口 `ci/u30_mainline_admission_audit.py`；模式 `read_only_zero_adjudication_fail_open`（只读、零裁决、fail-open）。
> 本契约只做事实登记与口径固化，**不构成 U30 注册/调度/生产接线授权，也不构成合并授权**。

## 一、对账与实测（先对账再动手）

开工时按 `EVIDENCE_DRIVEN_PROGRESS_001` 同步双仓并逐项回读，不以段 104 回执冒充本轮实测：

| 核查项 | 本轮实测（2026-12-30 22:4x +08） |
|---|---|
| 主仓 main | `ed797c6`（`reports: 自动运行产出 2026-12-30T14:40Z`，22:40:51 +08） |
| 云仓 main | `3ee7fb0f`（段 104 资料权威回写） |
| `runtime-data` | **`b87dee5a`**（`runtime snapshot 52771959657`，14:40:48Z = 22:40:48 +08）——已不再是段 104 记录的 `be4e746c` |
| 合并后首个自然回执 | `data/logs/ci_close_20261230_223901_690969_52771959657.json`，22:39:01→22:40:43 +08，`group=close`、`status=done`、4 单元 |
| 注册表 | `registry.py::UNITS` **29** 项、`PLANNED` **29** 项，均无 `u30_cross_board`；`units/u30_cross_board.py` 在 main |
| 运行组/调度 | `ci/run_group.py::GROUPS` / `SCHEDULE_MAP` 无 U30；workflow 中 `u30_cross_board` 引用仅属**测试路径**（`test-pre-layout.yml`、`receipt-lineage-validation.yml`） |
| U30 单元蓝图 | `docs/unit_blueprints/U30-cross-board-discovery.md`：「独立研究原型；未注册、未调度、未生产运行」；P2 许可未核实、P6 仅合成 fixture `mode=test` 烟测、**P7 未开始** |
| 红线 | `docs/blueprint.md` §46.10 继续有效，§47.4「不授予 U30 或任何单元中央控制权」，§47.8「只批准架构方向，不批准生产行为变更」，§47.6 G5「不得以文档或测试代替生产验收」 |
| 开放对象 | 22 个开放 PR（21 Draft，唯一非 Draft 为 #462）、9 个开放 Issue |
| 自动化任务 | 6 个全 `ACTIVE`、`createdBy=9828`、首次 `nextRunAt` 均为 **2026-12-31**（本契约不触发任何运行） |
| 三层白名单 | `ci/snapshot.py::_safe_ci_coverage/allowed`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`（137）、`core/pool.py::_PUBLIC_NESTED_FIELDS`（394） |

## 二、实测缺口（为什么立项）

1. **U30 并线状态散落且易误判**：代码/蓝图/测试/审计已进 main（PR #357/#358/#359、#364、#391/#396/#399/#403 等），但注册、运行组、调度、自然回执、P2 许可、P7 评审分别落在 `registry.py`、`ci/run_group.py`、U30 蓝图、主蓝图红线与 `runtime-data` 中，没有一张「一次回读可查」的只读视图。上传的治理草图把 U30 画进「各业务单元独立运行层（U01…U30）」与「U30 跨单元研究单元」，**该草图未回写任何仓库**，属讨论稿；接手 AI 极易把「代码在 main」或「草图入图」误读为「已并入主线」。§46.11 同型风险。
2. **段 96/97/104 的生效证据已到达却无人登记**：段 96（U27/U28 32 键）、段 97（U13 27 键）、段 104 均写明「生效证据待下一次自然回执」，而 `runtime-data` 已前进到 `b87dee5a`。证据到达不登记，等于把已核实事实继续挂成 UNKNOWN。

## 三、逐项准入事实清单（G1–G9，只登记事实与重启条件）

脚本 `gate_items` 输出以下 9 项，每项只有 `key/title/status/evidence/requires`，**不产出总体裁决**：

| key | 事实 | 本轮 status | 重启条件 |
|---|---|---|---|
| `registered_in_units` | `registry.py::UNITS` 含 U30 类 | `absent`（29 项） | Owner 单独授权 + registry/PLANNED 变更 PR + 精确 HEAD CI + 授权合并 |
| `declared_in_planned` | `PLANNED` 含 `u30_cross_board` | `absent`（29 项） | 与 UNITS 同源同步（`UNIT_REGISTRY_SINGLE_SOURCE_SYNC_001`） |
| `in_run_group` | `ci/run_group.py` 运行组/调度表 | `absent` | Owner 授权 + 分组 Runner/调度组变更 + 调度覆盖只读审计 |
| `unit_source_in_main` | `units/u30_cross_board.py` | `present` | 已具备，**仅代码事实** |
| `mode_test_natural_run` | P6 独立 `mode=test` 可复核运行证据 | `not_observed` | P6 授权 + 合成 fixture 之外的可复核运行证据；不触发自然调度 |
| `natural_run_receipt` | `runtime-data` 中 U30 自然运行回执 | `not_observed` | 不触发任何人工运行，等自然回执到达再只读登记 |
| `p2_data_license` | P2 成员数据许可 | `UNKNOWN` | 明确数据产品/API、许可主体、允许用途、保存期限、调用频率与服务条款 + Owner 审批 |
| `p7_production_review` | P7 生产接线评审 | `UNKNOWN` | 增量价值 + 权限/隐私/数据质量 + CI + Owner 单独批准 |
| `redline_46_10` | §46.10/§47.4/§47.8 红线 | `declared` | 架构方向批准不等于生产行为变更 |

**口径铁律**：`present` 只表示该项文件/文字存在；`absent` / `not_observed` / `UNKNOWN` 都**不是**违规判定，也不是「禁止并入」的门禁裁决。§47 阶段转向（段 99–103 已把轻量中央协调写入权威蓝图）**不构成** U30 并线授权；即便未来并线，U30 也只是普通业务单元/跨单元研究单元，不获得中央控制权。

## 四、合并后首个自然回执：coverage 生效证据登记（本段真正结掉的 UNKNOWN）

对 `ci_close_20261230_223901_690969_52771959657.json` 的 4 个单元 coverage 顶层键逐一跑三层净化函数（`ci/snapshot.py::_safe_ci_coverage`、`ci/governance_summary.py::_safe_coverage`、`core/pool.py::_safe_nested`）：

| 单元 | 输入键 | 回执层 | 治理摘要层 | 公开池层 |
|---|---:|---:|---:|---:|
| `u14_market_feed` | 2 | 2 | 2 | 1（`market_all` 嵌套 dict 由 `_safe_public_tree` 处理，非缺陷） |
| `u13_fund_flow` | **48** | **48** | **48** | **48** |
| `u21_tail_watch` | 4 | 4 | 4 | 4 |
| `u27_display` | 10 | 10 | 10 | 10 |

**结论**：三层净化丢弃键合计 `snapshot 0 / governance 0 / pool 1（仅 market_all 嵌套）`。U13 48 键含段 92 的 17 键与段 97 登记的 27 键诊断余量（`fund_flow_time_evidence_*`、`fund_flow_history_*`、`complete_*_symbols`、`intraday_rank_*`、`run_mode`、`as_of` 等），U27 10 键含段 96 登记的 `units_in_brief`/`fresh_units`/`notification_report_outbox_status` 等 8 键。因此：

- 段 96（回执层 U27/U28 32 键）、段 97（U13 27 键）与段 104 所记「生效证据待下一次自然回执」中的 **coverage 可见性生效证据已到达并核实**，从 UNKNOWN 转为「已核实（证据 `b87dee5a` / `52771959657`）」。
- **不扩权解释**：这只证明三层白名单一登记键在真实自然回执中不再被净化丢弃，不证明 U28 coverage（本回执为 close 组，不含 `u28_pre_layout`）、不证明每日自动执行生效、不证明物理输入隔离/身份认证/生产验收、不证明 12-31 三席位首次自然回执。
- `runtime-data` 仍是**只读证据面**，本段未写、未改、未触发；`be4e746c` 属合并前运行，仅作历史缺口实证，与 `b87dee5a` 互不冒充。

## 五、行为与保护（零裁决 / fail-open / 双负向）

- **只读**：脚本只读取文本与 JSON，向 stdout 打印结果；不改 `registry.py`、`PLANNED`、`ci/run_group.py`、cron/Secret/Runner、通知、交易、U08、`runtime-data`；不写云仓资料。
- **零裁决**：`adjudication` 恒 `none`、`admission_verdict` 恒 `not_adjudicated`；无 eligible/approved/blocked 结论，无合并/重试/派发指令，无调度动作；`gate_items` 只列事实与重启条件。
- **fail-open**：文件缺失、AST 解析失败、JSON 损坏、`--runtime-tree` 未传一律降级为 `unknown` / `not_observed` / `absent`，绝不抛异常、绝不因缺证据判违规。
- **双负向守卫**：既不把「代码在 main」「草图入图」「workflow 测试路径引用」报成「已注册/已调度/已生产运行」，也不因缺声明或缺蓝图文字把 U30 判成「不存在/代码未合入/违规」；`workflow_reference_note` 明确测试路径 ≠ 运行组或调度。
- **不建第二套**：不新建中央调度器、门禁、身份认证入口、第二套 schema 或第二套反馈包；不复用/改写既有比较器语义。

## 六、硬边界与状态分层

未改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；未注册 U30、未启动 P6/P7；不 `run_now`/dispatch/rerun/cancel；未编辑或合并其他窗口 PR；未追改云仓 160 条推荐、154 条历史 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值；不构成买卖建议。

**状态分层互不冒充**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / coverage 生效证据已核实 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 物理输入隔离实现 / 身份认证实现 / 微信实收 / G5 稳定性验收 / 生产验收。

## 七、接手清单（下轮「继续」先读）

1. 读 `PROGRESS.md` 第一百零五段、本契约、`ci/u30_mainline_admission_audit.py`、§48.5 两个续节、`docs/MULTI_AI_INDEPENDENCE_LEAK_HARDENING_CONTRACT.md`。
2. 每次「继续」先重跑只读对账：`python ci/u30_mainline_admission_audit.py --root .`；如需 U30 回执证据，用 `--runtime-tree` 指向**只读**的 runtime-data 展开目录。
3. **12-31 08:30 后**按段 104 R3 清单只读核对三席位首次自然回执（各自出稿、`NON_BLIND` 如实标注、同日跨席位 symbol 重叠、154 条同源不得误当独立样本、阶段任务零追加），未到达一律 UNKNOWN，不提前宣告完成。
4. U30 若需并线：Owner 单独授权 → 逐项核销 G1–G9 → 单独立项走契约/测试/接线/精确 HEAD CI/回执 → 授权合并 → 云仓资料权威回写；证据不足处保持 `UNKNOWN`，不得以文档或测试代替生产验收。
5. 其余「挂着」的三类（等自然证据、需 Owner 单独授权、治理存量开放对象）按段 91 台账口径继续只读回读，不以本段收口冒充全部完成。

## 八、验证

| 项 | 结果 |
|---|---|
| 行为测试 | `tests/test_u30_mainline_admission_audit.py` |
| 静态/双负向守卫 | `tests/test_u30_mainline_admission_contract.py` |
| 四处接线 | `AGENTS.md` 规则段、启动自检段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记元组、`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 |
| 文档 | `docs/deployment.md` 第十八节、`docs/blueprint.md` §48.5 续节（不新增章号）、`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 105 条目、`PROGRESS.md` 第一百零五段、`docs/self_learning/2026-12-30-u30-mainline-admission-audit.md` |
| 云仓 | 资料权威回写（自我学习摘要 + README 指针 + 当日反馈 + 成功案例 + T4 板），不改推荐与 provenance |
| 真实冒烟 | 主仓实测：UNITS/PLANNED 各 29、U30 源码在 main、运行组 absent、P2/P7 UNKNOWN、红线 declared、`adjudication=none`；自然回执 64 键三层净化零丢弃（`market_all` 嵌套除外） |
