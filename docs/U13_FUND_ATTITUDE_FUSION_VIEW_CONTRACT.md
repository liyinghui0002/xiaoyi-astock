# U13 资金态度｜只读全盘融合视图唯一契约

- **规则 ID**：`U13_FUND_ATTITUDE_FUSION_VIEW_001`
- **性质**：按 U13 既有设定做的**只读全盘融合视图**，不是 U13 单元实现、不是选票结果、不是 U31 前置门槛；**未注册、未调度、未部署**
- **触发与授权**：Owner 2027-01-01 08:57 +08「对于U31需要的，你可以扩展同步到其他单元，比如U31需要资金验证，但是资金小单元目前还没做到，那你可以先帮其按这个小单元的设定综合全盘融合设定，去完善」；叠加 08:51 +08「只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」
- **署名**：**混元英钊**
- **权威关系**：本契约不修改 `docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md`、`docs/U13_FUND_FACT_QUALITY_CONTRACT.md`、`core/fund_attitude.py` 与 `units/u13_fund_flow*.py`；不替代 main `docs/blueprint.md` 权威母版

## 一、唯一入口

```
python ci/u13_fund_attitude_fusion_view.py \
  --outputs-dir <只读公开输出池> \
  --facts-dir <只读事实池> \
  --data-date <调用方已核实 YYYY-MM-DD> \
  [--format json|markdown] \
  [--output <本地报告>]
```

守卫：`tests/test_u13_fund_attitude_fusion_view.py`（**16 项**，含静态红线守卫）。报告：`docs/audit/2027-01-01-u13-fund-attitude-fusion-view-check-and-plan.md`。U31 侧可选消费：`ci/u31_resonance_evidence_matrix.py --fund-fusion <本视图 JSON>`（缺省关闭）。

| 参数 | 语义 | 缺省行为 |
|---|---|---|
| `--outputs-dir` | 只读取 `u13_fund_flow/latest.json` 的 `active` 行与 `flow_windows` | `data/shared_pool/outputs` |
| `--facts-dir` | 只读取 `fund_flow_daily/<YYYY-MM-DD>/latest.json.gz` 已发布公共事实 | `data/shared_pool/facts` |
| `--data-date` | 调用方已核实日期，**绝不读时钟推断今天** | 缺省 `date_unspecified`，非法形状 `invalid_date` |

**bounded 状态**：`date_unspecified` / `invalid_date` / `no_fund_fact` / `fusion_ready`。零网络、零时钟、零日历、不读 GitHub、默认 stdout 不写盘。

## 二、治理恒值（`governance`）

| 键 | 恒值 | 依据 |
|---|---|---|
| `composite_score` / `weighted_sum` / `ranking` / `vote` | `False` | 用户 12-06 / v3.4；#519 Review；U13 细化蓝图「各策略保留自己的特征、评分和解释，不统一成一个分数」 |
| `non_gate` / `fail_open` | `True` | 融合视图不得成为任何单元的前置门槛 |
| `not_a_u31_prerequisite` | `True` | M-13「综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛」 |
| `modifies_u13_selection` / `writes_upstream` / `writes_runtime` | `False` | M-00 权力边界：不控制、不参与其他独立单元的自我选票机制 |
| `adjudication` | `none` | 不做业务评分/投票/否决 |
| `ordering` | `symbol_lexicographic_stable_not_ranking` | 可复核的稳定排列，**非排序** |
| `registry_entry_created` / `scheduled` / `deployed` | `False` | 未注册、未调度、未部署 |
| `pit_eligible_claim` | `False` | 历史重建不等于系统采集 PIT |
| `unit_scope` | `u13_fund_flow` | 只按 U13 自身设定融合，不跨单元改写 |

## 三、按 U13 既有设定综合全盘（不重造）

| U13 既有设定 | 复用位置 | 本视图如何处理 |
|---|---|---|
| 3/5/10/20 交易日完整窗口、缺日不补零 | `units/u13_fund_flow_windows.aggregate_fund_flow_windows`（由 `build_symbol_attitudes` 内部调用） | 保留，不新造第二套窗口聚合 |
| 资金态度五态单一语义源 | `core.fund_attitude.classify_fund_attitude` / `build_symbol_attitudes` | 两个来源都用同一语义源分类，并列展示 |
| 板块-态度呼应语义 | `core.fund_attitude.classify_sector_flow_alignment` | 只做标注；板块事实缺失落 `sector_flow_unknown` |
| 时间证据分层 / 首次观察 / 采集时间 | `U13_FUND_FACT_QUALITY_CONTRACT.md` 字段与 `quality.freshness_counts` | 只读提取，字段缺失标 `not_observed`，不伪造发布时刻 |
| 多源校验与口径不混算 | `quality.flow_definition` / `provider_by_symbol` | 标 `shared_source_only`，不重复计为独立证据 |

**不重造**：第二套资金源、第二套窗口聚合、第二套板块 taxonomy、第二套证据等级、中央门禁、U31 评分能力。

## 四、并列资金证据字段

| 字段 | 内容 | 关键边界 |
|---|---|---|
| `u13_published_attitude` | U13 已发布 `active` 行 `flow_windows` 经 `classify_fund_attitude` 的五态（精简字段） | 只消费已发布输出，不写回 |
| `fund_fact_attitude` | 最新已发布 `fund_flow_daily` 事实经 `build_symbol_attitudes` 的五态 | 与 U13 输出同源，**并列不覆盖**、不重复计数 |
| `source_independence` | `shared_source_only`、`observed_sources`、`distinct_source_count<=1` | 单元数 ≠ 独立证据数 |
| `sector_alignment` | `classify_sector_flow_alignment` 的 `alignment` / `reason_code`，`annotation_only=True` | 板块资金事实缺失一律 `sector_flow_unknown`，不臆造成分映射或净额 |
| `time_evidence` | `time_evidence_tier`、`availability_*_bound`、`source_time_quality`、`source_available_at`、`collected_at`、`freshness_counts` | `knowledge_mode=public_history_reconstruction`、`source_timestamp_state=missing`、`pit_eligible_claim=False`；采集时间不冒充源端时间 |
| `evidence_completeness` | 四态描述性结构标签 | 不是分数、等级、排名或阈值 |
| `risk_gaps` | U13 行缺失 / 事实缺 symbol / 窗口不完整 / 板块事实缺失 | UNKNOWN 不降级为零 |

`summary` 全部是**描述性计数**；`attitude_counts` 为五态计数，不是评分表。

## 五、PIT 与 UNKNOWN 纪律

只取 `data_date <= --data-date` 且 `quality.status in (ok, partial)` 的**最新** `fund_flow_daily/<date>/latest.json.gz`；未来日期事实记入 `excluded_future`、质量不合格记入 `excluded_quality`，不混用。窗口不完整一律 `insufficient_data`，不用量价/换手/VWAP 代理补齐净额窗口，UNKNOWN 不补零。`time_evidence_tier` 等 `U13_FUND_FACT_QUALITY_001` 新字段在该事实形态下缺失即标 `not_observed`，不伪造发布时刻。

### 五点一、可选窗口覆盖诊断（2027-01-02增补）

- CLI参数 `--window-diagnostics` 默认关闭；未启用时原有融合视图结构不变。
- 诊断复用 `units.u13_fund_flow_windows.aggregate_fund_flow_windows` 与 `core.calendar.expected_completed_trading_days`，只读取请求data_date对应的本地版本化交易日历，不另造窗口算法、不读取当前时钟。
- 输出事实池每个symbol的3/5/10/20日status、缺失交易日、provider_contract、成交额分母缺失/单位未验证天数，并与U13已发布active样本状态并列核对。
- 事实池symbol集合不等于U13本轮49个selected targets；U13公开输出只暴露active样本，未发布且无fact的target不能被该只读审计命名。报告必须保留该限制。
- 仅描述数据覆盖，不打分、不排序、不投票、不修改U13选股/候选/评分/调度，不写runtime-data；`pit_eligible_claim=False`。
- 可由 `.github/workflows/u13-u19-webguest-route-probe.yml` 的 `run_window_audit` 手动触发，单独于外部路由探测job；只读checkout runtime-data。

## 六、U31 侧可选消费（缺省关闭、非门禁）

`ci/u31_resonance_evidence_matrix.py --fund-fusion <本视图 JSON>`：

- 缺省 `fund_fusion_state=not_provided`，`items` 与 `summary` 与段 118 基线**逐字节一致**；
- 启用时只在每行 `fund_support` 并列追加 `fusion` 字段（`fund_fact_attitude` / `source_independence` / `evidence_completeness` / `risk_gaps` / `rule_id` / `does_not_change_attitude=True` / `is_gate=False`）；
- **不改 `attitude` 主判定**、不改 `fund_support` 其它字段、不改 `items` 其它字段、不改 `ticket_arrival`、不触发评分/排名/投票/注册；
- `rule_id_mismatch` / `fusion_not_ready` / `unreadable` / `no_items` 均为 bounded 早退，矩阵仍 `matrix_ready`；
- `GOVERNANCE` 增 `fund_fusion_is_gate=False`、`fund_fusion_does_not_change_attitude=True`；守卫 33 → **38 项**。

## 七、实测（`runtime-data` `7b2ee568` 只读导出，2026-12-31）

`python ci/u13_fund_attitude_fusion_view.py --outputs-dir <只读输出池> --facts-dir <只读事实池> --data-date 2026-12-31 --format json`：选中 `fund_flow_daily/2026-12-31/latest.json.gz`（`quality.status=partial`、10202 条记录），U13 已发布 `active` 10 行 → **87 个并列资金证据行**；9 行 U13 与事实双来源、77 行仅事实、1 行仅 U13；`attitude_counts` = `fund_backed` 22 / `fund_withdrawing` 11 / `fund_divergent` 11 / `fund_balanced` 0 / `insufficient_data` 43；87 行 `sector_flow_unknown`（板块资金事实缺失，诚实标注）。

对比 U31 段 118 基线：U31 原来只消费 U13 的 10 行 → 127 行里 2 行 `fund_backed`、8 行 `insufficient_data`、117 行 `not_observed`。启用 `--fund-fusion` 后 **55/127 行**获得并列融合资金证据（例 `sh600150` 的 `fund_fact_attitude=fund_backed`），`attitude` 主判定与 `items` 其它字段逐字节不变。**这是证据完备性提升，不是 U13 选票结果变化、不是 U31 评分启用、不是综合评分实现**。

## 八、验收命令

```
python3 tests/test_u13_fund_attitude_fusion_view.py -v   # 16 项
python3 tests/test_u31_resonance_evidence_matrix.py -v   # 38 项
python3 ci/u13_fund_attitude_fusion_view.py --outputs-dir <只读输出池> --facts-dir <只读事实池> --data-date <已核实日期> --format markdown
python3 ci/u31_resonance_evidence_matrix.py --outputs-dir <只读输出池> --facts-dir <只读事实池> --data-date <已核实日期> [--fund-fusion <视图 JSON>] --format json
python3 -m unittest discover -s tests
python3 ci/xiaoyi_full_mode_preflight.py --root .
python3 ci/governance_manifest.py --check
```

本地验收：16 项 U13 守卫 OK、38 项 U31 守卫 OK、全量 **3026 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2。精确 HEAD CI 回执另段补记，本地验收不冒充 CI。

## 九、状态分层与重启条件

契约已写 / 融合视图代码 / 16 项守卫 / U31 可选消费 / 5 项消费守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**重启条件**：① 权威个股→板块成分映射与板块资金事实恢复（当前 `sector_flow_unknown`）；② `time_evidence_tier` 等新字段在事实侧启用；③ 真实 PIT K 线与消息发布时间；④ 59-B 呼应升格须 `checkpoint_ready` 且 59-C 上界 >0；⑤ U31 是否在自然运行中默认启用 `--fund-fusion` 属独立 Owner 决策，本轮**只提供可选只读消费**。

**双负向**：87 行与 22 个 `fund_backed` 不等于 U13 已改变选票、U31 已启用评分或 M-00 到达条件已满足；`sector_flow_unknown` 与 `insufficient_data` 不等于资金不认可或板块无资金流；融合视图不等于 U31 前置门槛。


**精确 HEAD CI 全绿回执补记**：#532 `a24006b1` 三项 check-runs 全部 SUCCESS（本 PR 首次全绿），#525 `7a037e91` freshness SUCCESS，云仓 `b65fee28`；详见 PROGRESS 第一百二十二段。全绿不等于已合并、已注册、已调度、已部署或架构审查通过，本地验收不冒充 CI。
