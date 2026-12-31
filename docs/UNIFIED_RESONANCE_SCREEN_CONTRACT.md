# 集中筛选候选研究视图契约（UNIFIED_RESONANCE_SCREEN_001）

> 唯一权威契约；工程入口 `ci/unified_resonance_screen.py`；模式 `candidate_read_only_resonance_view_fail_open`（只读、零裁决、fail-open、非门禁）。
> 第一百一十一段，2026-12-31。Owner 新诉求「统一做一个集中筛选，把每个小单元每天推荐票做综合评分（多单元共振，尤其是有资金支撑、话题热度、板块异动）」；**部署/合并/红线修订由 Owner 决策**，本段只交付候选研究视图。

## 一、为什么是「候选研究视图」而不是中央评分器

用户诉求与既有红线的对账（详见 `docs/audit/2026-12-31-fund-attitude-gap-check-and-unified-screen-plan.md` 第三节）：

| 依据 | 约束 |
|---|---|
| `docs/blueprint.md` §47.2 | 中央治理观测层不做中央评分、投票、推荐裁决、交易决策、策略自动改参或全局否决 |
| §47.4 | 不建立中央业务门禁、中央评分、中央投票、中央龙头裁决或强制推荐；原规则确需调整须另行提出明确修订、说明历史防锁死目的与影响范围，并经 **Owner 决策** |
| §46 章首 / §46.10 | 「多个单元各自选股、最后汇总名单」是被升级的旧模式；不建中央调度/中央治理门禁 |
| §47.9 | 合法边界=只读观测先行、有界协调后续、fail-open、任务级最小作用域；只有现有摘要/审计无法表达关键关联时才增加**最小只读汇总** |
| `AGENTS.md` | 不另起炉灶、不新增全局门禁或中央业务接管 |

已有基座：`ci/unit_consensus_audit.py`（U26 案例库按 (symbol,pick_date) 的 ≥2 单元只读共识，`strong_units`）、24 个 `data/shared_pool/outputs/<unit>/latest.json` 公开输出、`core/fund_attitude.py` 五态判定、U11 `hot`、U05 `top_boards`、U26 `cases.jsonl`。缺的不是共识能力，而是**把当日各单元公开推荐票与四维证据并列表达**的最小只读汇总。因此本段落在 §47.9 允许范围；**升级为正式集中筛选/展示层或中央综合评分，须 Owner 明确修订 §47.4/§46.10 后单独授权**。

## 二、工程契约

**唯一入口**：`python ci/unified_resonance_screen.py --outputs-dir <公开输出池目录> --data-date <已核实 YYYY-MM-DD> [--cases <U26 cases.jsonl>] [--min-units 2] [--top 20] [--format json|markdown] [--output <本地报告>]`

- `--data-date` 必须由调用方提供**已核实**日期；缺省/非法 → `date_unspecified` / `invalid_date`，**绝不臆造今天**；严格 YYYY-MM-DD（不接纳 Python 3.11 `fromisoformat` 的紧凑格式）。
- 默认 stdout 不写盘；仅显式 `--output` 写本地报告文件。零网络、零时钟、零日历查询、不读 GitHub、不读 runtime-data 写路径、不读单元私有 SQLite。
- 只读取 `--outputs-dir` 下 `*/latest.json`，按 `data_date` 严格过滤；`u08_position_t` 显式排除；不可读文件与跨日期单元分别登记到 `outputs_scan`，不阻断其它单元。

**箱白名单**：`PICK_BOXES = recommend / candidate / confirmed / watch / pending / active / early_watch`，仅接纳含 `symbol` 的 dict 条目；`STRONG_BOXES = recommend / candidate / confirmed / active`；`doubted` 只作负面证据（不改 unit_count、不产生空标的组）。`hot` / `top_boards` / `main_lines` 为非股票型榜单，走维度匹配，不当 symbol 计入共识。

**四维证据（并列，不裁决）**：

| 维度 | 单一语义源 / 判据 | 局限标注 |
|---|---|---|
| 多单元共振 | 同日同 symbol 被 ≥2 独立单元放入 `PICK_BOXES`；复用 `ci/unit_consensus_audit.build_consensus` 的共识语义作历史交叉对照 | U26 `case_consensus` 仅交叉对照，**不与当日输出混算** |
| 资金支撑 | U13 `active` 项 `flow_windows` 经 `core.fund_attitude.classify_fund_attitude` 得五态 | 供应商估算口径；窗口不完整→`insufficient_data`，不用成交额/换手/量价代理补齐；无 U13 输出→`not_observed` |
| 话题热度 | 单元显式 `main_lines` 与 U11 `hot` 精确同名匹配 | `attribution=unit_declared_main_line_exact_name_match`、`unit_level_only=True`；无个股权威成分映射；同一单元下所有标的共享同一匹配结果，不具个股区分度 |
| 板块异动 | 单元显式 `main_lines` 与 U05 `top_boards` 精确同名匹配 | 同上，只用 `chg_pct` 作线索，不推断个股归属 |

**`resonance_score`**：`RESONANCE_WEIGHTS` 中公开声明的**视图级证据计数加权和**（每单元 10、每强箱单元 5、fund_backed +15 / withdrawing −15 / divergent −6、题材命中 +6、板块命中 +6；单元计数上限 4），仅用于观察行排序；`score_formula=bounded_evidence_count_weighted_sum_view_only`、`score_is_research_view_only=True`。**不是策略评分，不是 §42.5/59-B 的 U19 复核加减分表**（`score_table_defined=False`），不写回任何单元评分。

**有界状态**：`SCREEN_STATES` 5 态（`date_unspecified` / `invalid_date` / `no_outputs` / `date_mismatch_only` / `observation_ready`）、`RESONANCE_BANDS` 4 态（`multi_unit_with_fund` / `multi_unit` / `single_unit` / `insufficient_evidence`）、`ATTITUDE_STATES` 6 态。每项输出 `symbol` / `units` / `boxes_by_unit` / `strong_units` / `doubt_units` / `fund_support` / `theme_heat` / `sector_move` / `resonance_score` / `resonance_band` / `evidence_refs`（unit_id + box + run_id + data_date + rule_version）。

**governance 恒值**：`owner_decision_required=True`、`non_gate=True`、`is_central_gate=False`、`constitutes_recommendation=False`、`produces_signal=False`、`votes_or_overrides_units=False`、`writes_runtime=False`、`writes_receipts=False`、`triggers_schedule=False`、`registers_unit=False`、`score_table_defined=False`、`score_is_research_view_only=True`、`adjudication=none`、`blueprint_redline` 指向 §47.2/§47.4。

## 三、实测（2026-12-31 21:31 +08，只读导出 `runtime-data` `7b2ee568`）

```
python ci/unified_resonance_screen.py \
  --outputs-dir <runtime>/data/shared_pool/outputs --data-date 2026-12-31 \
  --cases <runtime>/data/units/u26_learning/cases.jsonl
status=observation_ready   units_loaded=24   total_symbols=127
multi_unit_symbols=46      multi_unit_with_fund_symbols=2
strong_unit_symbols=70     theme_matched_symbols=25   sector_matched_symbols=25
attitude_counts: fund_backed 2 / insufficient_data 8 / not_observed 117
case_consensus: total_cases=120 / consensus_groups=11（仅交叉对照）
观察排序前二：sz002268 电科网安（8 单元 / fund_backed / 87.0）、sz002439 启明星辰（6 单元 / fund_backed / 87.0）
```

> 双负向：不得把「127 标的 / 46 组共振 / 视图排序」报成"中央集中筛选已上线、已部署、已生产验收"；也不得把「117 个 `not_observed`、8 个 `insufficient_data`」报成"这些标的资金不认可"。资金态度只反映 U13 当日公开输出窗口的覆盖情况；`fund_backed` 是供应商估算口径的完整窗口判定，不等于交易所逐笔真实资金。

**单元线回归**：`python3 tests/test_unified_resonance_screen.py -v` 29 tests OK；`python ci/xiaoyi_full_mode_preflight.py --root .` pass；`python ci/governance_manifest.py --check` 29/0/2（与基线一致）。

## 四、接线（每段同步）

| 同步项 | 内容 |
|---|---|
| 蓝图一览表 | `docs/blueprint.md` §48.5 续节（段 109/110/111） |
| PROGRESS | 第一百零九 / 一百一十 / 一百一十一段，逐段单独提交 |
| 记录 | 本契约、`docs/audit/2026-12-31-fund-attitude-gap-check-and-unified-screen-plan.md` |
| 接口 | `docs/deployment.md` 第二十二节接口入口唯一权威表；`AGENTS.md` 规则段；`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 接手自检段；`ci/xiaoyi_full_mode_preflight.py` 必需文件与两个必需标记元组（四方规则 ID 一致）；`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤 |
| 自我学习箱 | `docs/self_learning/2026-12-31-seg109-111-unified-resonance-screen.md`（困难 × 思路 × 办法） |
| 云仓资料权威回写 | `ai-cloud-workstation/docs/self_learning/2026-12-31-seg109-111-unified-resonance-screen-summary.md` |
| 合并 | 候选，未合并；Draft PR 交 Owner 决策 |

## 五、边界与状态分层

不改 `registry.py`/`PLANNED`/`ci/run_group.py`/`ci/schedule_registry.py`/单元代码、评分/阈值/调度组/三层白名单/cron/Secret/Runner/通知/交易/U08/`runtime-data`/共享池 JSONL/定时任务配置；不注册单元、不 dispatch/rerun/cancel、不启用外部触发器、不部署；不修订 §47.4/§46.10 红线。

状态分层：只读核查 / 契约已写 / 代码存在 / 规则已接线 / 本地测试 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / Owner 红线修订 / 展示层升级 / 部署 / 自然运行 / 真实行情验收 / 生产验收互不冒充；无证据标 `UNKNOWN`。
