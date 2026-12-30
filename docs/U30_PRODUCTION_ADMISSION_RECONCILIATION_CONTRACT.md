# U30 投产准入证据核销契约（U30_PRODUCTION_ADMISSION_RECONCILIATION_001）

> 唯一权威契约；工程入口 `ci/u30_production_admission_reconciliation.py`；模式 `read_only_zero_adjudication_fail_open`（只读、零裁决、fail-open）。
> 第一百零八段扩展，2026-12-31。Owner 04:58「以上问题，你需要同时解决啊，不解决这个，U30还是无法实际投产啊」；沿用 07:28 +08「授权你 Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策，不扩张生产副作用。

## 一、Owner 指出的具体问题与根因

Owner 引用段 107 报告的描述要求**同时解决**：U30 蓝图 28 节堆满 P0–P7 的 PR 合并 SHA、Actions Run、一次性探针、合成 fixture 烟测，到处是「已合入」「SUCCESS」「通过 CI」「已验证」；但段 105 的 9 个准入 gate 里有 3 个是硬编码静态状态，段 106 只看 coverage 键，接手 AI 既可能把「PR #364 通过 CI」误读成已并线，也可能把「无自然回执」误读成部署失败。

**段 107 只补了一张证据等级汇合视图，没有修根因**：`ci/u30_mainline_admission_audit.py::build_audit` 的 `statuses` 字典仍写死

```python
"mode_test_natural_run": "not_observed",
"p2_data_license": "UNKNOWN",
"p7_production_review": "UNKNOWN",
```

`PHASE_MARKERS` 虽已定义但 `blueprint_signals` 只产出 `text_signal_only`。也就是说 U30 的判读链有四张互不联通的视图，且最关键的三项准入状态不是从证据来的。**判读链不闭环，授权到来时无法逐项核销 G1–G9，U30 自然无法实际投产**。

## 二、本段同时解决的两件事

1. **根因修复（改段 105 脚本，只读脚本内）**：新增 `EVIDENCE_DRIVEN_GATES`、`PHASE_EVIDENCE_RULES` 与 `evidence_driven_phase_status(root)`，把 3 个状态改为从 `docs/unit_blueprints/U30-cross-board-discovery.md` 文本标记判读；`gate_items` 形状保持不变（仍为 `key/title/status/evidence/requires`），顶层新增 `evidence_driven_statuses`（含 `status` / `evidence` / `markers_present` / `observation_only` / `requires` / `note`）、`static_status_eliminated=true` 与 `evidence_driven_note`。`adjudication=none`、fail-open、双负向全部不变；同步 `tests/test_u30_mainline_admission_contract.py` 的精确键集期望，并新增两条静态守卫 `test_phase_gate_statuses_are_evidence_driven` / `test_evidence_driven_statuses_are_observation_only`，**禁止三个字面硬编码回归**。
2. **判读链闭环（新增核销视图）**：`ci/u30_production_admission_reconciliation.py` 把段 105 gate / 段 106 coverage 分层 / 段 107 阶段证据等级 / 段 108 回执-交付链对齐四张只读视图合成一张机器可判读的核销表，让每个 G1–G9 gate 都带 `evidence_source`、`evidence_tier`、`evidence_state`、`markers_present`、`requires`。

**实测（39 份回执 / `9bcf8ef8` 下）**：

| gate | 升级前 | 升级后（证据驱动） | 命中标记 |
|---|---|---|---|
| `mode_test_natural_run` | `not_observed`（硬编码） | `ci_synthetic_fixture_only` | `合成fixture`、`mode=test` |
| `p2_data_license` | `UNKNOWN`（硬编码） | `license_not_verified` | `许可未核实`、`许可核验门外`、`暂停` |
| `p7_production_review` | `UNKNOWN`（硬编码） | `not_started` | `未开始` |

其余 6 项保持事实状态：`registered_in_units=absent`、`declared_in_planned=absent`、`in_run_group=absent`、`unit_source_in_main=present`、`natural_run_receipt=not_observed`、`redline_46_10=declared`。

## 三、四视图核销项与证据分层

| 来源视图 | 汇入核销表的字段 |
|---|---|
| 段 105 `U30_MAINLINE_ADMISSION_AUDIT_001` | `reconciliation_items` 9 项（status / evidence / evidence_tier / evidence_state / evidence_driven / requires）、`static_status_eliminated`、`evidence_driven_gate_count` |
| 段 106 `COVERAGE_DRIFT_EVIDENCE_TIER_001` | `coverage.u30_tier`（`no_receipt`）、`ast_key_count=24`、`total_whitelist_gap_keys=0` |
| 段 107 `U30_PHASE_EVIDENCE_CONVERGENCE_001` | `phase_evidence_tiers`（`ci_synthetic_fixture 1` / `merged_in_main_code_or_test 2` / `blueprint_declared_only 5` / `natural_run_receipt 0`）、`coverage.registration_performed=false` |
| 段 108 `RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001` | `delivery_chain.upstream_receipts_wired=false`、`upstream_stage_count=7`、`phase_report_alignment=premarket_vs_closing_title`、G3 重启条件 |

`evidence_state` 分类：`evidence_observed` / `evidence_absent` / `evidence_classification` / `unknown`；`evidence_tier` 分类：`registry_ast` / `run_group_ast` / `file_present` / `blueprint_phase_evidence` / `receipt_scan` / `main_blueprint_redline`。**二者都是分类不是裁决**，`requires` 是重启条件不是批准。

## 四、投产的物理前置（如实保留，不冒充完成）

`production_readiness.status` 恒为 `not_adjudicated`、`admission_verdict=not_adjudicated`、`owner_authorization_required = true`，六项物理前置：

1. **Owner 单独授权并线**（§47.8 只批准架构方向，不批准生产行为变更）。
2. **P2 成员数据许可核验**（数据产品/API、许可主体、允许用途、保存期限、调用频率与服务条款）。
3. **P7 生产接线评审**（增量价值 + 权限/隐私/数据质量 + CI + Owner 单独批准）。
4. **U30 自然运行回执到达**（不触发人工运行、不 `run_now`/dispatch）。
5. **§47.6 G3 交付闭环与微信实收**（唯一不可降级验收锚点）。
6. **§47.6 G5 多交易日稳定性验收**（不得以文档或测试代替生产验收）。

本段消除的是**判读链上的硬编码与视图割裂**，使这六项一旦到达即可逐项核销 G1–G9；**不得以文档、契约、测试或只读视图代替生产验收**。U30 仍不具备并线条件（UNITS/PLANNED 各 29 且无 U30、运行组 absent、P2/P7 未到、无自然回执），缺的是准入证据与 Owner 单独授权，不是代码质量。

## 五、行为与保护

- **只读**：四张视图均以 `_safe` 包装调用，任一异常降级为空映射；脚本只 print JSON，不写文件、不改注册表/调度/通知/报告/outbox/`runtime-data`。
- **零裁决**：`adjudication=none`、`admission_verdict=not_adjudicated`；`policy` 固化 `static_gate_status_eliminated`、`four_views_converged`、`owner_authorization_still_required`、`no_registry_or_schedule_mutation`、`evidence_state_is_not_admission_verdict`。
- **双负向**：既不把「硬编码已消除 / 四视图已汇合 / coverage 生效证据已核实」报成 U30 已注册、已调度、已自然运行或已投产；也不因仍缺 P2 许可、P7 评审与自然回执把 U30 判成代码未合入、部署失败或违规。
- **fail-open**：`--runtime-tree` 缺省时段 106 的 receipts_dir 为 None、段 108 的回执扫描为 0，全部降级不抛异常。
- **状态分层**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 硬编码静态状态已消除 / 四视图已汇合 / 证据驱动判读 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 自然运行回执 / 微信实收 / G3 闭环 / G5 验收 / 生产验收 **互不冒充**。

## 六、硬边界

不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、三层白名单、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不注册 U30、不启动 P6/P7；未编辑或合并其他窗口 PR；不 `run_now`/dispatch/rerun/cancel；未改 6 个自动化任务 cron/status/prompt/触发器；未追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值；不构成买卖建议。段 105 脚本的改动严格限于**只读脚本内的状态判读方式**，不触碰其裁决、fail-open 与双负向保证。

## 七、接手清单

1. 每次「继续」先重跑 `python ci/u30_production_admission_reconciliation.py --root . --runtime-tree <只读 runtime-data 展开目录>`，并同跑四张来源视图；先看 `static_status_eliminated`、`evidence_driven_gate_count`、`natural_run_receipt.status`、`production_readiness.status`。
2. 只有段 106 的 `total_whitelist_gap_keys > 0` 才可按段 97 四项取证对单单元立项，且只登记受控标量、排除自由文本与机内键。
3. U30 并线须 Owner 单独授权后逐项核销 G1–G9，再单独立项走契约/测试/接线/精确 HEAD CI/回执/授权合并/云仓回写；证据不足处保持 `UNKNOWN`，不得以文档或测试代替生产验收。
4. 12-31 08:30 后按段 104 R3 清单只读核对首次自然回执；微信实收须由用户确认，不从 provider 回执推断。

## 八、验证

- `tests/test_u30_production_admission_reconciliation.py`：行为测试（四视图汇合、9 项核销形状、3 项证据驱动、物理前置、fail-open、零裁决、双负向、JSON 可序列化、CLI）。
- `tests/test_u30_production_admission_reconciliation_contract.py`：契约静态守卫与双负向守卫（脚本不得注册/改调度/触发运行，契约必须声明硬编码消除、物理前置与状态分层）。
- 段 105 守卫同步：`EXPECTED_OUTPUT_KEYS` 增加 3 个升级键，新增 2 条禁止硬编码回归的守卫（26 tests）。
- 接线：preflight REQUIRED_FILES（62 → 67/67）、workflow 精确 paths（264 → 269）与两个专项步骤、AGENTS/启动自检/deployment/blueprint §48.5 续节/权威索引/PROGRESS/自我学习档案补记、云仓资料权威回写。
- 全量单测 + preflight + manifest + 精确 HEAD CI（两项 check-runs 全 success）+ 授权合并 + 合并后 main 复验 + PROGRESS 回执 + 云仓写后回读。
