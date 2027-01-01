# U31 跨单元共振｜只读并列证据矩阵唯一契约

- **规则 ID**：`U31_RESONANCE_EVIDENCE_MATRIX_001`
- **性质**：PR #525 演进补充稿 §2.5 / §7 与矩阵 SYS-12 指定的**先只读原型**；U31 单元研究候选，**未注册、未调度、未部署**。
- **权威关系**：演进稿 `docs/blueprint-evolution/` 是候选文档，不替代 main `docs/blueprint.md`；本契约不修改 §47.2/§47.4/§46.10 或用户 2026-12-06 / v3.4 的「不合并总分、不排名」约束。
- **Owner 唯一红线 M-00 补记（2027-01-01 07:47 +08，署名：混元英钊）**：Owner 已显式授权 U31 **只在自己接到前 30 个小单元（U01–U30）已发布推荐票之后再做综合评分/二次审核**，且**不能控制、也不能参与其他独立单元的自我选票机制**（时序边界 + 权力边界，完整口径见演进补充稿头部红线块与 §9、矩阵 §G、README §11）。据此：本原型无总分/无排名是**原型阶段**合规实现，属 M-00 的合规前置；综合评分能力属架构审查通过后的独立单元实现阶段，评分对象限 30 单元已发布推荐票，且仍不得干预上游选票机制；修订「不合并总分、不排名」的 Owner 显式指令已收到，但**文档化架构修订与实现准入尚未完成**，不得据此直接改原型或复活 PR #519 的中央加权排序语义。
- **与 PR #519 的关系**：#519 的 `RESONANCE_WEIGHTS` / `resonance_score` / `top_symbols` 已被 Owner Review 否决并要求不合并；本契约**不复活**该实现，只复用其已获认可的只读数据接入与 `ci.unit_consensus_audit.build_consensus` / `core.fund_attitude.classify_fund_attitude` 单一语义源。

## 一、唯一入口

```
python ci/u31_resonance_evidence_matrix.py \
  --outputs-dir <只读公开输出池> \
  --data-date <调用方已核实 YYYY-MM-DD> \
  [--facts-dir <只读事实池>] \
  [--cases <U26 cases.jsonl>] \
  [--review-lag-hours N] \
  [--format json|markdown] \
  [--output <本地报告>]
```

守卫：`tests/test_u31_resonance_evidence_matrix.py`（18 项，含静态红线守卫）。报告：`docs/audit/2027-01-01-u31-resonance-evidence-matrix-check-and-plan.md`。单元蓝图：`docs/unit_blueprints/U31-cross-unit-resonance.md`。接口登记：`docs/deployment.md` 第二十二节。

| 参数 | 语义 | 缺省行为 |
|---|---|---|
| `--outputs-dir` | 只读取 `*/latest.json`，按 `data_date` 严格过滤，排除 `u08_position_t` | `data/shared_pool/outputs` |
| `--data-date` | 调用方已核实日期，**绝不读时钟推断今天** | 缺省 `date_unspecified`，非法形状 `invalid_date` |
| `--facts-dir` | 只读取 `market_kline_daily_<symbol>/<YYYY-MM-DD>/latest.json.gz` 等已发布事实 | 缺省则 `price_shape.state=not_observed` |
| `--cases` | U26 历史案例共识，仅交叉对照不与当日混算 | 缺省 `state=not_provided` |
| `--review-lag-hours` | 调用方声明的「推荐后 3–4 小时审核」滞后，**仅元数据** | 缺省 `review_lag_note` 声明不臆造时点；越界 `invalid_review_lag` |

**bounded 状态**：`date_unspecified` / `invalid_date` / `invalid_review_lag` / `no_outputs` / `date_mismatch_only` / `matrix_ready`。零网络、零时钟、零日历、不读 GitHub、默认 stdout 不写盘。

> **【混元英钊｜M-13 溯源补记】** M-13｜GPT 设置原始要求溯源（U31 自动按这个）：原大蓝图与 GPT 设置时已有「每个单元独立、互相协同、互不干扰」「先独立运行、观察真实结果，再做跨模块综合；综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛」「统一汇总器独立读取并形成一份推荐报告，保留子策略原始评分并另算综合参考分；汇总器未完成不影响单元启动和观察记录」（云仓 `TASK_SYSTEM_PROGRESS_BOARD.md` 2026-12-21、`AI_WORK_METHOD.md` §14.3；main `docs/blueprint.md` §十五/§43.5/§46 章首）。**U31 自动遵循，无需额外授权**；M-00 是其在 U31 语境下的具体化而非新造红线。措辞按 Owner 纠正为「**接到**前 30 个小单元（U01–U30）已发布推荐票」，不是「接单前」的时间点；票未到齐不等待、不催办、不阻塞、不凑数。完整原文与索引见 PR #525 演进补充稿 §9.0 / 矩阵 §G / README §11。

## 二、治理恒值（`governance`）

| 键 | 恒值 | 依据 |
|---|---|---|
| `composite_score` / `weighted_sum` / `ranking` / `vote` | `False` | 用户 12-06 / v3.4；#519 Review；§2.5 禁止③ |
| `writes_upstream` / `writes_runtime` / `blocks_upstream` | `False` | §2.5 禁止①④ |
| `non_gate` / `fail_open` / `u08_excluded` | `True` | §2.5、README §4 |
| `adjudication` | `none` | §2.4 治理层不做业务评分/投票/否决 |
| `ordering` | `symbol_lexicographic_stable_not_ranking` | 可复核的稳定排列，**非排序** |
| `registry_entry_created` / `scheduled` / `deployed` | `False` | §7「完成架构审查后再决定是否形成独立单元实现」 |
| `evidence_completeness_is_score_like` | `False` | §2.5「二次研究等级只能是独立描述，不能改写成中央交易分数或总排名」 |
| `owner_architecture_amendment_required` | `True` | #519 Review 要求单独显式 Owner 指令 + 文档化架构修订 |

静态守卫断言源码可执行 token 中不存在 `RESONANCE_WEIGHTS` / `resonance_score` / `top_symbols` / 按分数排序等，且不存在 `requests.get` / `datetime.now` / `now_sh` / `subprocess` / `GITHUB_TOKEN` / `run_group` / `dispatch_workflow`。

## 三、并列证据矩阵字段

每行按 `symbol` 字典序稳定输出，字段**并列、无合并分**：

| 字段 | 内容 | 关键边界 |
|---|---|---|
| `unit_evidence` | 逐单元 `unit_id` / `box` / `stance`（support/observe）/ 原始 `reason` / 原始 `score` 透传 / `source_ids` / `fact_ref` / `source_timestamp` / `risks` / `invalid_conditions` | 不加工、不覆盖、不否决上游 |
| `source_independence` | `state`（`independent_with_some_shared` / `partial_independence` / `shared_source_only` / `unknown`）、`distinct_source_refs`、`shared_source_refs`、`distinct_source_ref_count` | **单元数 ≠ 独立证据数**；同来源重复引用不重复计数；字段缺失一律 unknown（§2.5 禁止②） |
| `divergence` | `doubt_units`、`opposing_reasons`、`observe_only_units`、`observe_reasons`、`risks`、`invalid_conditions` | 保留反对意见与失效条件（§2.5 输出要求） |
| `fund_support` | `core.fund_attitude` 五态（`fund_backed` / `fund_balanced` / `fund_withdrawing` / `fund_divergent` / `insufficient_data` / `not_observed`）+ `evidence_tier` / `window_status` | 窗口不完整不代理补齐，不用量价/换手补齐 |
| `news_support` | U10 个股公告线索、U15/U16 全局新闻线索、U27 展示分区、`published_at_state` | `published_at=missing` 不等于消息不存在或已验证；全局新闻不归因个股 |
| `theme_heat` / `sector_move` | 单元 `main_lines` × U11 `hot` / U05 `top_boards` 精确同名 | `unit_level_only=True`、`attribution=unit_declared_main_line_exact_name_match`，不臆造个股成分映射 |
| `price_response` | `not_observed` | U30 未注册 / 无公开输出，不臆造价格响应矩阵 |
| `price_shape` | `core.features.kline_features` 曲线/位置/技术形态（`ma5/10/20/60`、`ret5/20`、`from_high60_pct`、`from_low60_pct`、`smoothness`、`above_ma20`、`breakout20` 等） | 仅取 `quality.status=ok`、`data_date <= --data-date` 的最新已发布事实；`knowledge_mode=public_history_reconstruction`、`source_timestamp_state=missing`、`pit_eligible_claim=False`；事实日期落后时标 `staleness_note` |
| `risk_gaps` | 逐条列出来源缺失 / 资金窗口缺失 / 公告时间缺失 / K 线缺失 / 题材板块未同名 | UNKNOWN 不降级为零 |
| `evidence_completeness` | 描述性结构标签（`COMPLETENESS_LABELS` 六态） | 不是分数、等级、排名或阈值；`evidence_completeness_note` 显式声明 |

`summary` 全部是**描述性计数**；`resonance_candidate_symbols` 是「待二次审核的跨单元重合观察行」按 symbol 字典序的并列枚举，**不是筛选结果、不是推荐名单**；`no_sufficient_resonance=True` 时输出「无充分共振候选」声明，不凑数、不强行输出特别推荐（§2.5 禁止⑤）。

## 四、实测（`runtime-data` `7b2ee568` 只读导出，2026-12-31）

`--review-lag-hours 4`：24 个单元公开输出 → **127 个并列证据行**、46 个多单元标的、36 个来源独立、15 个来源未知、2 个 `fund_backed`、12 个消息线索、25 个题材命中、25 个板块命中、14 个 K 线形态可用、45 个待二次审核重合观察行（其中 2 行带资金支撑）；`support` 131 条 / `observe` 104 条 / `doubted` 0 条。U26 120 条案例 → 11 个历史共识组（仅交叉对照）。

两个「来源独立 + 资金支撑 + K 线形态」结构标签行：`sz002268` 电科网安（8 单元）、`sz002439` 启明星辰（6 单元）——是**结构描述**，不是推荐或排名。

## 五、四方接线待办（本轮不执行）

`AGENTS.md` 规则段、`ci/xiaoyi_full_mode_preflight.py` 的 `REQUIRED_FILES` 与两个 `REQUIRED_MARKERS` 元组、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 接手段、`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤——这四类共享文件当前被 Draft PR #518（及 #519）认领，#519 Review 第二条要求「在同一精确集成 HEAD 上显式对账，而非各自独立绿勾」。本轮基于最新 main `83003004` 且**不触碰**这四类文件，避免制造新的冲突；待 Owner 决定 #514/#518/#519 与本 PR 的合并顺序后，按以下清单逐项核销：

1. `REQUIRED_FILES` 追加 `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md`、`ci/u31_resonance_evidence_matrix.py`、`tests/test_u31_resonance_evidence_matrix.py`、`docs/unit_blueprints/U31-cross-unit-resonance.md`、`docs/audit/2027-01-01-u31-resonance-evidence-matrix-check-and-plan.md`、自我学习档案；
2. 两个 `REQUIRED_MARKERS` 元组与 AGENTS 规则 ID 追加 `U31_RESONANCE_EVIDENCE_MATRIX_001`，四方一致；
3. workflow 精确 paths 追加上述文件并加 `Run U31 resonance evidence matrix guards` 步骤；
4. 复跑 `python ci/xiaoyi_full_mode_preflight.py --root .` 与 `python ci/governance_manifest.py --check`。

新增守卫测试位于 `tests/` 下，会被现有 U28 `unit-tests` 全量发现，故本轮即使不改 workflow 也能获得精确 HEAD CI 覆盖。

## 六、状态分层与重启条件

契约已写 / 原型代码存在 / 本地守卫测试 / 精确 HEAD CI / 已合并 / 规则四方接线 / 架构审查 / 独立单元实现 / registry 注册 / 调度组与 cron / 部署 / 自然运行回执 / 真实行情验收 / 生产验收互不冒充。

**重启条件**：① 来源独立性、重复引用、观点分歧、证据缺失、输出稳定性在历史快照与隔离测试中复核通过；② Owner 显式指令已收到（2027-01-01 07:47 +08，M-00 限定授权事后综合评分），仍须完成文档化架构修订与准入核销（演进稿 §7 / M-03 四步）；③ Owner 批准 U31 从只读原型进入独立单元实现并指定审核时点/调度组；④ 权威个股成分映射、消息发布时间、真实 PIT K 线具备后才可增强对应维度；⑤ 59-B 呼应升格仍须 `checkpoint_ready` 且 59-C 上界 >0。

## 七、验收命令

```
python3 tests/test_u31_resonance_evidence_matrix.py -v
python3 ci/u31_resonance_evidence_matrix.py --outputs-dir <只读输出池> --facts-dir <只读事实池> \
  --data-date <已核实日期> --cases <U26 cases.jsonl> --review-lag-hours 4 --format markdown
python3 -m unittest discover -s tests
python3 ci/xiaoyi_full_mode_preflight.py --root .
python3 ci/governance_manifest.py --check
```

main 基线全量测试存在 3 项已登记的历史墙钟依赖 fixture 失败（`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`，见 PR #525 README §10 与 #526/#527 的 fixture 修复候选），与本契约无关，不得冒充「全量通过」。Draft PR #532 精确 HEAD 回执：freshness SUCCESS，`unit-tests` / `notification-safety` 均只因同样 3 项 FAILURE（2990 tests / 3 failures）。#526/#527 的 3 行纯测试夹具修复（`expire_at="2999-12-31"`、`today="2026-12-31"` 显式传入）已在其 HEAD 验证，但两个 `tests/` 文件属其已认领共享文件，本轮不覆盖；是否复用使 CI 全绿由 Owner 决策。
