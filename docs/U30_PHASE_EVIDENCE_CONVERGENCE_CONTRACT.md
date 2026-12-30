# U30 阶段证据等级汇合只读对账契约（U30_PHASE_EVIDENCE_CONVERGENCE_001）

> 唯一权威契约；工程入口 `ci/u30_phase_evidence_convergence.py`；模式 `read_only_zero_adjudication_fail_open`（只读、零裁决、fail-open）。
> 第一百零七段，2026-12-30。Owner 23:38「继续U30优化推进」；沿用 07:28 +08「授权你 Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策，不扩张生产副作用。

## 一、对账与实测

开工只读对账（23:38–23:4x +08）：

| 对象 | 实测 |
|---|---|
| 主仓 main | `c36a70e5`（`reports: 自动运行产出 2026-12-30T15:35Z`），PROGRESS 顶部段 106 |
| 云仓 main | `fce7d752`（段 106 资料权威回写） |
| `runtime-data` | **`44198910`**（`52781973000`，23:35:09 +08），较段 106 的 `508d69e7` 又前进一次；`data/logs/ci_*.json` **38 份** |
| U30 回执 | `data/logs` 全树与 38 份回执内容中**均无** `u30_cross_board`；`git ls-tree` 无 U30 产出目录 |
| 开放对象 | 22 个开放 PR（21 Draft）/ 9 个开放 Issue |
| 段 105 视图 | `registry` UNITS 29 / PLANNED 29、`u30_registered=false`、`u30_planned=false`；9 个 gate 中 `mode_test_natural_run=not_observed`、`natural_run_receipt=not_observed`、`p2_data_license=UNKNOWN`、`p7_production_review=UNKNOWN`、`redline_46_10=declared` |
| 段 106 视图 | U30 `tier=no_receipt`、`ast_key_count=24`、`unregistered_ast_key_count=23`、`natural_runs=0`；全局 `total_whitelist_gap_keys=0` |

U30 单元蓝图 `docs/unit_blueprints/U30-cross-board-discovery.md` 已有 **28 节**，逐节记录 P0–P7 的 PR 合并 SHA、Actions Run / Job、一次性只读探针、合成 fixture 烟测与许可审查。

## 二、真实缺口

段 105 把「注册/PLANNED/运行组」做成 9 个只读 gate，但其中 `mode_test_natural_run`、`p2_data_license`、`p7_production_review` 是**硬编码的静态状态**；段 106 只覆盖 coverage 键的证据分层。U30 蓝图 28 节的 P0–P7 证据散文里大量出现「已合入」「SUCCESS」「通过 CI」「已验证」，却**没有机器可判读的证据等级汇合点**。

后果是双重的：接手 AI 既可能把「PR #364 通过 CI 合成 fixture」误读成 U30 已自然运行或已并入主线，也可能把「无自然回执」误读成「代码未合入/部署失败/违规」。段 95 明令的「不照抄 AST 批量登记」与 §46.10/§47.4/§47.8 红线并不会自动救回这种误读。本段补齐的是**证据等级语义**，不是新的准入裁决，也不是新的挂项。

## 三、P0–P7 阶段证据等级定义与重启条件

`ci/u30_phase_evidence_convergence.py` 对每个阶段输出 `evidence_tier`、`tier_markers`、`evidence_refs`、`restart_condition`、`natural_receipt_observed`。六类等级是**分类不是裁决**：

| 等级 | 含义 | 本轮实测阶段 |
|---|---|---|
| `ci_synthetic_fixture` | CI 中合成输入/临时 POOL_TEST 的隔离生命周期烟测 | P6 |
| `one_off_read_only_probe` | 一次性、限量、临时 workflow 的真实接口探测 | 阶段表行未直接命中（探针证据在 §10–13 散文） |
| `merged_in_main_code_or_test` | 代码/测试/共享引擎已合入 main 并过精确 HEAD CI | P3、P5 |
| `blueprint_declared_only` | 仅蓝图声明状态（暂停/未开始/未核实/尚未产生） | P0、P1、P2、P4、P7 |
| `natural_run_receipt` | `runtime-data` 中出现 U30 自然运行回执 | **0 个阶段** |
| `unknown` | 缺文件/解析失败的 fail-open 降级 | 0 个阶段 |

本轮实测 `evidence_tier_counts`：`ci_synthetic_fixture 1 / merged_in_main_code_or_test 2 / blueprint_declared_only 5 / natural_run_receipt 0 / one_off_read_only_probe 0 / unknown 0`；`natural_receipts` 扫描 38 份回执、`status=not_observed`。

重启条件按阶段固化在脚本 `RESTART_CONDITIONS`，与段 105 的 G1–G9 `requires`、U30 蓝图 §7/§15/§16 一致：

- P2 需明确数据产品/API、许可主体、允许用途、保存期限、调用频率与服务条款 + Owner 审批；许可核验门前不启用定时采集/长期快照。
- P5 需 STRICT_ARCHIVED / PIT 资格，共享引擎已合入但 U30 adapter 未接线。
- P6 只有 CI 合成 fixture 生命周期，需 P2 许可 + 可复核运行证据；**不触发自然调度**。
- P7 需增量价值 + 权限/隐私/数据质量 + CI + Owner 单独批准。
- P0/P1/P3/P4 分别对应持续核对、长期稳定性/历史 PIT、逐窗来源时间证据与真实运行态历史。

### coverage 键预分类（不登记）

U30 源码 `coverage` 顶层键 **24** 个：`registered 1`（`as_of`）、`controlled_scalar_candidate 22`、`excluded_free_text_or_internal 1`（`central_score_or_vote`）。预分类只按 AST 键名与 `ci/snapshot.py::allowed` 登记态做**不登记的候选划分**，`registration_performed=false`、`ast_key_count` 与段 106 完全一致。

**只有真实回执中出现且三层未登记的受控标量（即段 106 的 `whitelist_gap`）才可逐项取证、三层同段登记**；本段 `total_whitelist_gap_keys=0`，因此不登记任何键、不改三层白名单任何一条。排除自由文本与机内键沿用段 95/97 纪律（`sampling_rule`、`broad_error`、`central_score_or_vote` 等）。

## 四、为什么只做只读汇合

- **不并线**：U30 仍不具备并入主线条件（UNITS/PLANNED 各 29 项且无 U30、运行组 absent、P2 许可 UNKNOWN、P7 未开始、无自然运行回执）。缺的是准入证据与 **Owner 单独授权**，不是代码质量；§47 阶段转向不构成并线授权，§47.8 只批准架构方向、§47.6 G5 不得以文档或测试代替生产验收。
- **不改权威入口**：`registry.py`、`PLANNED`、`ci/run_group.py`、U30 单元代码、三层白名单、段 105/106 的只读脚本输出都不改。本段新增的是第四个只读视图（`python ci/u30_phase_evidence_convergence.py --root . [--runtime-tree <只读 runtime-data 展开目录>]`）。
- **三个视图互补、互不裁决**：段 105 给 9 个准入 gate 状态，段 106 给 coverage 键证据分层，本段给 P0–P7 阶段证据等级；`complementary_views` 字段只记录两者存在与否。
- **不新建中央能力**：不新建中央调度器/门禁/身份认证入口/第二套 schema，不注册 U30、不启动 P6/P7，`adjudication=none`、`admission_verdict=not_adjudicated`。

## 五、行为与保护

- **AST 不 import 单元**：U30 coverage 键、`ci/snapshot.py::allowed` 均用 `ast.parse` 提取顶层常量；`_text` 与 `_json_files` 只读，任何 `OSError`/`UnicodeError`/`SyntaxError` 降级为 `missing`/`parse_failed`/`unknown`/`not_observed`，不抛异常。
- **零裁决**：`evidence_tier` 是证据等级分类，不是准入裁决、不是验收结论；`policy` 固化 `no_coverage_bulk_registration`、`blueprint_claim_not_equal_natural_run`、`ci_fixture_not_equal_production`、`admission_requires_owner_authorization`、`tiers_are_classification_not_verdict`。
- **双负向守卫**：既不把蓝图中的「已合入 / SUCCESS / 通过 CI / 已验证」报成 U30 已注册、已调度或已生产运行；也不因缺自然回执把 U30 判成代码未合入、部署失败或违规。`natural_receipts.status=not_observed` 恒附「不判违规、不触发任何运行」说明。
- **证据引用只作线索**：`evidence_refs` 从阶段表行/校准行用正则提取 `PR #N` 与短/长 SHA，去重截断到 20 条；它是「蓝图里记载了哪些回执」的线索，不验证 SHA 真实性，不等于阶段验收。
- **fail-open**：`--runtime-tree` 缺省时 `scanned_files=0`、`status=not_observed`；`redline_markers_present` 从主蓝图文本查 `46.10`/`47.4`/`47.8`，缺文本返回空列表，不作为红线违规判定。

## 六、硬边界与状态分层

不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、三层白名单、段 105/106 脚本、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；未注册 U30、未启动 P6/P7；未编辑或合并其他窗口 PR；不 `run_now`/dispatch/rerun/cancel；未改 6 个自动化任务 cron/status/prompt/触发器；未追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值；不构成买卖建议。

**状态分层**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / CI 合成 fixture / 一次性只读探针 / 蓝图声明 / 自然运行回执 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收 **互不冒充**。

## 七、接手清单

1. 每次「继续」先重跑 `python ci/u30_phase_evidence_convergence.py --root . --runtime-tree <只读 runtime-data 展开目录>`，并同时重跑段 105/106 的两个只读视图；`runtime-data` HEAD 可能在十分钟内前进，不得沿用旧结论。
2. 先看 `natural_receipts.status` 与 `evidence_tier_counts.natural_run_receipt`；二者仍 `not_observed`/`0` 时，不得宣称 U30 已自然运行、已并线或已生产验收。
3. 只有段 106 的 `summary.total_whitelist_gap_keys > 0` 才可按段 97 四项取证对单单元立项，且只登记受控标量、排除自由文本与机内键。
4. U30 并线须 Owner 单独授权后逐项核销段 105 的 G1–G9，再单独立项走精确 HEAD CI 与授权合并；本段不构成该授权。
5. 12-31 08:30 后按段 104 R3 清单只读核对首次自然回执，不提前宣告完成。

## 八、验证

- `tests/test_u30_phase_evidence_convergence.py`：行为测试（阶段等级、回执扫描、coverage 预分类、fail-open、零裁决、双负向、JSON 可序列化）。
- `tests/test_u30_phase_evidence_convergence_contract.py`：契约静态守卫与双负向守卫（脚本不得出现注册/改白名单/触发运行的动作，契约必须声明模式、零裁决、fail-open、状态分层、硬边界）。
- `ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记元组、`.github/workflows/test-pre-layout.yml` 精确 paths 与两个专项步骤、AGENTS 规则段、启动自检段、`docs/deployment.md` 第二十节、`docs/blueprint.md` §48.5 第四续节、`docs/DOCUMENT_AUTHORITY_INDEX.md`、`PROGRESS.md` 第一百零七段、自我学习档案、云仓资料权威回写。
- 全量单测 + preflight + manifest + 精确 HEAD CI（两项 check-runs 全 success）+ 授权合并 + 合并后 main 复验 + PROGRESS 回执 + 云仓写后回读。
