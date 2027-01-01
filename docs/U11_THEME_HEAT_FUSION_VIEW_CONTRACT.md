# U11 题材热度｜只读全盘融合视图唯一契约（M-18 泛化首例）

- **规则 ID**：`U11_THEME_HEAT_FUSION_VIEW_001`
- **性质**：`docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md` 通用信封的**第一个非资金实例**；按 U11 既有设定做的只读全盘融合视图，不是 U11 单元实现、不是选票结果、不是 U31 前置门槛；**未注册、未调度、未部署**
- **触发与授权**：Owner 2027-01-01 09:34 +08「我只是一个比喻，他可以扩展到任何一个小单元！只要U31需要，不改变原小单元红线总框架红线。同步优化升级式升级」（澄清 08:57 +08 的「资金小单元」只是举例）；叠加 08:51 +08 全权决定授权
- **署名**：**混元英钊**
- **权威关系**：不修改 `units/u11_theme_sentiment.py`、`docs/unit_blueprints/U10-U11-U12-company-intelligence.md`、`ci/u31_resonance_evidence_matrix.py` 语义、`core/*`、registry / 调度组 / cron / `runtime-data`；不替代 main `docs/blueprint.md` 权威母版；与 U13 实例契约并列、互不覆盖

## 一、唯一入口

```
python ci/u11_theme_heat_fusion_view.py \
  --outputs-dir <只读公开输出池> \
  --facts-dir <只读事实池> \
  --data-date <调用方已核实 YYYY-MM-DD> \
  [--format json|markdown] \
  [--output <本地报告>]
```

守卫：`tests/test_u11_theme_heat_fusion_view.py`（**16 项**，含静态红线守卫与「字节级复用 U11/U31 既有设定」守卫）。报告：`docs/audit/2027-01-01-u31-general-fusion-view-scope-check-and-plan.md`。U31 侧可选消费：`ci/u31_resonance_evidence_matrix.py --fusion-view u11=<本视图 JSON>`（缺省关闭）。

| 参数 | 语义 | 缺省行为 |
|---|---|---|
| `--outputs-dir` | 只读取 `u11_theme_sentiment/latest.json` 的 `hot` / `fact_ref`，以及各已发布输出的 `main_lines` 与带 symbol 票箱行 | `data/shared_pool/outputs` |
| `--facts-dir` | 只读取 `boards_concept` / `boards_industry` 的 `<YYYY-MM-DD>/latest.json.gz` 已发布公共事实 | `data/shared_pool/facts` |
| `--data-date` | 调用方已核实日期，**绝不读时钟推断今天** | 缺省 `date_unspecified`，非法形状 `invalid_date` |

**bounded 状态**：`date_unspecified` / `invalid_date` / `no_board_fact` / `no_u11_output` / `fusion_ready`。零网络、零时钟、零日历、不读 GitHub、默认 stdout 不写盘。

## 二、治理恒值（`governance`）

| 键 | 恒值 | 依据 |
|---|---|---|
| `view_kind` / `unit_prefix` / `unit_scope` | `cross_unit_fusion_view` / `u11` / `u11_theme_sentiment` | 通用契约统一信封 |
| `composite_score` / `weighted_sum` / `ranking` / `vote` | `False` | 用户 12-06 / v3.4；#519 Review；U10/U11/U12 细化蓝图「三者保持独立输入、独立档案和独立结论」 |
| `non_gate` / `fail_open` / `not_a_u31_prerequisite` | `True` | M-13「综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛」 |
| `modifies_upstream_selection` / `modifies_u11_selection` / `writes_upstream` / `writes_runtime` | `False` | M-00 权力边界：不控制、不参与其他独立单元的自我选票机制 |
| `adjudication` | `none` | 不做业务评分/投票/否决 |
| `ordering` | `symbol_lexicographic_stable_not_ranking` | 可复核的稳定排列，**非排序** |
| `registry_entry_created` / `scheduled` / `deployed` / `pit_eligible_claim` | `False` | 未注册、未调度、未部署；历史重建不等于系统采集 PIT |

## 三、按 U11 既有设定综合全盘（不重造）

| U11 既有设定 | 复用位置 | 本视图如何处理 |
|---|---|---|
| `default_params = {top_n:15, hot_min:3.0, fade_max:-2.0}` | `units/u11_theme_sentiment.py`；守卫断言 `U11_DEFAULT_PARAMS` 与类属性**完全相等** | 只作口径声明与只读参照，不重算、不改阈值 |
| 已发布 `publish.hot`（`name` / `score`）+ `fact_ref` | `u11_theme_sentiment/latest.json` | hot 榜直接并列消费；`score` 在信封内重命名为描述性 `hot_value`，不改写 U11 原始输出 |
| `optional_facts = (boards_concept, boards_industry)` | `units/u11_theme_sentiment.py` | 两类已发布板块事实按**精确同名**全盘并列，不新造第二套板块 taxonomy |
| 题材热度公式与热度/退潮阈值 | `units/u11_theme_sentiment.py analyze()` | **不重造第二套公式**：热度值只取 U11 已发布 hot 榜，板块数值取已发布事实原始字段 |
| 「公司真实主营/资产关系与市场附加概念分开维护」「不用今天的成分名单回填过去」 | U10/U11/U12 细化蓝图 U11 节与「当前实现边界」 | `unit_level_only=True`、`does_not_claim_component_mapping=True`、`attribution=unit_declared_main_line_exact_name_match` |
| 票箱行与 `u08` 私有排除口径 | `ci/u31_resonance_evidence_matrix.py` `PICK_BOXES` / `EXCLUDED_UNITS` / `ATTRIBUTION`；守卫断言字节级一致 | symbol 级行与 U31 矩阵同源，不另造一套 |

**不重造**：第二套热度公式、第二套板块 taxonomy、第二套证据等级、个股成分映射、中央门禁、U31 评分能力。

## 四、并列题材证据字段

| 字段 | 内容 | 关键边界 |
|---|---|---|
| 顶层 `themes` | 15 个 U11 已发布 hot 题材 × 板块事实精确同名的题材级并列证据（`u11_hot_value` / `board_fact` / `unit_main_lines`） | 题材级全盘融合**不依赖**单元显式主线；`unit_level_only=True` |
| `items[*]` | symbol 级并列证据：`state` / `attribution` / `unit_level_only` / `does_not_claim_component_mapping` / `evidence` / `source_independence` / `evidence_completeness` / `risk_gaps` | 只按单元显式 `main_lines` 精确同名挂到 symbol 行；不冒充个股成分映射、不凑数 |
| `evidence.theme_evidence` | 题材事实描述性字段（`theme` / `hot_value` / `board_code` / `board_kind` / `chg_pct` / `count` / `amount` / `lead_name` / `fact_id` / `data_date` / `collected_at` / `source_timestamp_state` / `knowledge_mode` / `pit_eligible_claim`） | 无 `score` / `rank` / `vote` / `weight` / `total` 键名；采集时间不冒充源端时间 |
| `source_independence` | `shared_source_only`、`observed_sources`、`distinct_source_count<=1` | U11 hot 榜与板块事实同属一套板块事实体系，单元数 ≠ 独立证据数 |
| `evidence_completeness` | 四态描述性结构标签 | 不是分数、等级、排名或阈值 |
| `risk_gaps` | 无精确同名主线 / 板块事实缺同名 / 社媒与公告发布时间未接入 | UNKNOWN 不降级为零、不伪造消息时点 |

`summary` 全部是**描述性计数**；`evidence_completeness_counts` 是结构标签计数，不是评分表。

## 五、PIT 与 UNKNOWN 纪律

对每类 `boards_*` 只取 `data_date <= --data-date` 且 `quality.status in (ok, partial)` 的**最新** `<kind>/<date>/latest.json.gz`；未来日期事实记入 `excluded_future`、质量不合格记入 `excluded_quality`，不混用。`knowledge_mode=public_history_reconstruction`、`source_timestamp_state=missing`、`pit_eligible_claim=False`。题材名称与板块事实、单元 `main_lines` 一律**精确同名**匹配；不把概念标签写成主营事实、不用今天的成分名单回填过去、不臆造个股成分映射。公告/媒体发布时间、社媒与传闻核验数据源未接入即标 `not_observed`。

## 六、U31 侧可选消费（缺省关闭、非门禁）

`ci/u31_resonance_evidence_matrix.py --fusion-view u11=<本视图 JSON>`：

- 缺省 `fusion_views.state=not_provided`，`items` 与段 118/121 基线**逐字节一致**；
- 启用时只在每行并列追加 `fusion_evidence.u11` 白名单描述性字段（`state` / `attribution` / `unit_level_only` / `evidence_completeness` / `risk_gaps` / `source_independence` / `evidence`），恒带 `does_not_change_attitude=True` / `does_not_change_upstream=True` / `is_gate=False`；
- **不改** `fund_support.attitude`、`theme_heat`、`sector_move`、`news_support`、`price_shape`、其它 `items` 字段、`ticket_arrival`、`summary`，不触发评分/排名/投票/注册；
- 信封恒值不符（含 `composite_score=True` 等）一律 bounded `redline_violation_rejected`，矩阵仍 `matrix_ready`；
- `GOVERNANCE` 增 `fusion_views_are_gate=False` 等 4 键；U31 守卫 38 → **46 项**（新增 8 项通用消费守卫）。

## 七、实测（`runtime-data` `7b2ee568` 只读导出，2026-12-31）

`python ci/u11_theme_heat_fusion_view.py --outputs-dir <只读输出池> --facts-dir <只读事实池> --data-date 2026-12-31 --format json`：选中 `boards_concept/2026-12-31`（172 条、`quality.status=ok`）与 `boards_industry/2026-12-31`（49 条、`ok`），与 U11 已发布 `hot` 15 条融合 → **15 个题材级并列证据、221 个板块事实名称、127 个 symbol 行**，其中 **25 行**有题材精确同名匹配、102 行 `not_observed`；4 个题材有单元显式主线、15 个题材有板块事实。未来事实（2027-01-05）与质量不合格事实均入排除清单。

对比 U31 段 118/121 基线：`theme_heat` 命中 25 行，本视图按同一 `unit_declared_main_line_exact_name_match` 口径同样只命中 25 行——**融合提升的是题材级证据完备性（hot 榜对应板块事实数值、来源与时间分层），不是把 102 行 UNKNOWN 变成匹配，也不是放宽 U31 题材口径**。U31 启用 `--fusion-view u11=...` 后 127 行均获 `fusion_evidence.u11` 并列条目、`matched_item_rows=25`，`items` 其它字段变化 0 行、`summary` 与 `ticket_arrival` 逐字节不变。**不是 U11 选票变化、不是 U31 评分启用、不是综合评分实现、不是 M-00 到达条件已满足**。

## 八、验收命令

```
python3 tests/test_u11_theme_heat_fusion_view.py -v   # 16 项
python3 tests/test_u31_resonance_evidence_matrix.py -v   # 46 项
python3 ci/u11_theme_heat_fusion_view.py --outputs-dir <只读输出池> --facts-dir <只读事实池> --data-date <已核实日期> --format markdown
python3 ci/u31_resonance_evidence_matrix.py --outputs-dir <只读输出池> --data-date <已核实日期> [--fusion-view u11=<视图 JSON>] --format json
python3 -m unittest discover -s tests
python3 ci/xiaoyi_full_mode_preflight.py --root .
python3 ci/governance_manifest.py --check
```

本地验收：16 项 U11 守卫 + 46 项 U31 守卫 + 16 项 U13 守卫 OK；全量 **3050 tests OK / 0 failures**；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29/0/2。精确 HEAD CI 回执另段补记，本地验收不冒充 CI。

## 九、状态分层与重启条件

契约已写 / 泛化契约 / U11 实例代码 / 16 项实例守卫 / U31 通用消费 / 8 项消费守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**重启条件**：① 权威个股→板块成分映射与有效期的历史板块成员恢复（当前 `unit_level_only=True`，不冒充成分映射）；② 公告/媒体真实发布时间与社媒传播强度数据源接入；③ 真实 PIT K 线与消息发布时间；④ 59-B 呼应升格须 `checkpoint_ready` 且 59-C 上界 >0；⑤ U31 自然运行中是否默认启用 `--fusion-view` 属独立 Owner 决策，本轮**只提供可选只读消费**。

**双负向**：15 个题材、221 个板块名称与 25 行匹配不等于 U11 已改变选票、U31 已启用评分或 M-00 到达条件已满足；102 行 `not_observed` 与 `risk_gaps` 不等于题材无热度、板块无资金流或上游单元判断错误；题材级证据不等于个股成分映射，融合视图不等于 U31 前置门槛。
