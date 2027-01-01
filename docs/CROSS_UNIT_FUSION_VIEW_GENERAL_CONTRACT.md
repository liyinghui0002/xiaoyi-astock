# 跨单元融合视图｜通用契约（U31 按需扩展至已注册公开单元）

- **优化标记**：M-18｜Owner 泛化授权：按需扩到任意已注册公开单元（署名：**混元英钊**）
- **性质**：**纪律契约与统一信封**，不是中央评分器、不是门禁、不是注册/调度/部署动作、不是任何单元的选票改写
- **触发与授权**：Owner 2027-01-01 09:34 +08「我只是一个比喻，他可以扩展到任何一个小单元！只要U31需要，不改变原小单元红线总框架红线。同步优化升级式升级」，澄清 08:57 +08 的「资金小单元」只是**举例**；叠加 08:51 +08「只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」
- **权威关系**：不新增章号、不改写 §47/§48 与 §48.5 既有续节、不替代 main 权威母版 `docs/blueprint.md`；不修改任何 `units/u*.py`、`core/*`、`registry.py`、调度组、cron、`runtime-data`；与 `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md` / `docs/U11_THEME_HEAT_FUSION_VIEW_CONTRACT.md` 是「通用纪律 → 单元实例」关系，实例契约不得与本契约冲突

## 一、泛化边界（三条红线不变）

| 红线 | 本契约如何遵守 |
|---|---|
| **M-00 唯一红线**：U31 只在自己**接到前 30 个小单元（U01–U30）已发布推荐票之后**再做综合评分/二次审核；不能控制、也不能参与其他独立单元的自我选票机制 | 融合视图只消费**已发布**输出/事实，产出在票之后；`ticket_arrival` 只读层与 `review_eligible` 不受任何融合视图影响；不等待、不催办、不阻塞、不凑数、不回流上游 |
| **M-13 GPT 设置原始要求**：每个单元独立、互相协同、互不干扰；综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛 | 每个融合视图按**该单元自身设定**做只读全盘融合；`not_a_u31_prerequisite=True`；视图缺省关闭，U31 是否消费属独立可选决策；不新增跨单元门禁 |
| **各原小单元自身红线 / 总框架红线** | 不改选票/评分/候选/推荐状态/策略参数/阈值/调度组/输出结构；不新造第二套语义源；用户 12-06 / v3.4「不合并总分、不排名」与 #519 Review 否决的 `resonance_score` / `top_symbols` 继续有效；§47.2/§47.4 禁止中央评分与推荐裁决继续有效 |

**适用范围**：通用融合视图不再固定U01–U30；每次按需从 `registry.py` 经 `ci.governance_manifest.build_manifest()` 动态发现已注册、公开、manifest一致性通过的单元前缀。私有单元、未注册单元、身份/角色/隐私状态UNKNOWN的单元均拒绝消费；U31自身不作为自己的融合来源。未来新单元只有实际注册且通过公开/身份核验后才会动态出现，不预设U32或其他编号。**M-00票箱到达观察仍严格固定U01–U30**，与通用fusion view scope完全分离。

### M-18 动态scope与M-00固定scope隔离（P0修订）

- M-00的 `DECLARED_TICKET_PREFIXES=U01–U30` 仅描述票箱到达观察，不是注册名单，也不能作为通用fusion view的范围。
- 通用fusion view的 `unit_prefix_roster` 每次按现有权威manifest动态生成，只纳入非私有、身份唯一、manifest一致性通过的注册单元；未来新增单元仅在实际注册并通过资格/公开核验后自然发现，不创建编号占位。
- 若manifest不可用、schema/一致性/隐私排除清单异常，所有fusion view输入均标记 `registry_unknown` 并fail-closed；不得回退到静态U01–U30。
- 每个视图的 `unit_scope` 必须精确等于manifest完整 `unit_id`，`data_date` 必须等于矩阵调用方声明日期；视图文件或父路径为符号链接时拒绝。
- 该动态scope只决定哪些公开视图可被并列读取，不构成正式票资格、评分、门禁、前置条件，也不改变任何上游单元逻辑。

## 二、「同步优化升级式升级」纪律

每次扩展到新单元，必须沿用既有分段纪律，**叠加**而非破坏：

1. **只读核查**：先查该单元既有设定（细化蓝图 / 契约 / 单一语义源）与已发布事实，确认「U31 需要但证据未全盘融合」的缺口；
2. **按该单元设定融合**：复用其既有语义源与事实口径，不重造分类、taxonomy、窗口、证据等级；
3. **优化**：大蓝图 §48.5 续节登记优化标记（M-xx）、PR #525 演进稿 §9 索引与 O 项已核销优化、优化报告、自我学习箱、云仓摘要；
4. **升级**：新增独立只读视图脚本 + 契约 + 负向守卫，U31 侧通过**同一个通用可选消费接口**并列挂载，不改既有字段；
5. **同步**：PROGRESS 段、一览表、记录、接口（`docs/deployment.md` 第二十二节）、合并状态、决策卡评论逐项回执；
6. **验收**：单元实例守卫 + U31 通用消费守卫 + 全量 `unittest` + preflight + manifest + 精确 HEAD CI 回执。

**明确不做**：不写 main、不合并、不注册、不调度、不部署、不接线四方共享文件、不复活 #519 加权排序、不把融合视图变成 U31 前置门槛或评分输入。

## 三、统一信封（`view_kind=cross_unit_fusion_view`）

任何单元实例视图 JSON 必须可机器判读，且恒满足：

| 键 | 要求 |
|---|---|
| `view_kind` | 恒 `cross_unit_fusion_view` |
| `unit_prefix` | 当前权威manifest中已注册公开单元的动态前缀，与视图所属单元一致 |
| `unit_scope` | 必须与权威manifest中的完整 `unit_id` 精确相等 |
| `rule_id` | 该实例唯一规则 ID（如 `U13_FUND_ATTITUDE_FUSION_VIEW_001` / `U11_THEME_HEAT_FUSION_VIEW_001`） |
| `status` | 仅 `fusion_ready` 可被 U31 消费；其余为 bounded 状态 |
| `data_date` | 调用方已核实日期，视图绝不读时钟推断 |
| `governance` | 恒 `composite_score`/`weighted_sum`/`ranking`/`vote`/`writes_upstream`/`writes_runtime`/`modifies_upstream_selection`/`pit_eligible_claim`/`registry_entry_created`/`scheduled`/`deployed`=`False`；`non_gate`/`fail_open`/`not_a_u31_prerequisite`=`True`；`adjudication=none`；`ordering=symbol_lexicographic_stable_not_ranking` |
| `items` | 列表；每行至少有 `symbol`（可空串表示题材级），描述性字段优先放在 `evidence` 内 |
| `summary` | 描述性计数，不是评分表、不是排名表 |

`evidence` 内不得出现 `score` / `rank` / `vote` / `weight` / `total_score` 等评分语义键名（描述性数值应命名为其业务含义，如 `chg_pct` / `hot_value` / `count`）。U31 侧再做一次白名单过滤，双保险。

## 四、U31 通用可选消费接口

```
python ci/u31_resonance_evidence_matrix.py \
  --outputs-dir <只读公开输出池> --data-date <已核实日期> \
  [--fusion-view <uXX>=<该单元融合视图 JSON>] ...    # 可重复，任意单元
  [--fund-fusion <U13 视图 JSON>]                     # 段 121 兼容通道，不变
```

- `--fusion-view` 解析为 `unit_prefix` → 视图路径；每次按权威manifest动态校验前缀、公开/私有状态与完整unit_id，不固定U01–U30；可同时提供多个不同单元，彼此**并列**、不混算、不合并成一列；
- 信封校验 bounded 状态：`registry_unknown` / `prefix_out_of_scope` / `path_symlink_rejected` / `unreadable` / `view_kind_mismatch` / `unit_prefix_mismatch` / `unit_scope_mismatch` / `data_date_mismatch` / `rule_id_mismatch` / `fusion_not_ready` / `redline_violation_rejected` / `no_items` / `observed`；任何异常都只是登记状态，矩阵仍 `matrix_ready`，不抛异常、不凑数；
- 顶层新增 `fusion_views` 只读层（状态、逐视图登记、匹配行数），**不改 `ticket_arrival` / `summary` / `status` / `governance` 恒值语义**；
- 仅在有 `observed` 视图时，每行 `items[*]` 并列追加 `fusion_evidence`：按 `unit_prefix` 分组的白名单描述性字段（`state` / `unit_scope` / `rule_id` / `attribution` / `unit_level_only` / `evidence_completeness` / `risk_gaps` / `source_independence` / `evidence`），恒带 `does_not_change_attitude=True`、`is_gate=False`、`does_not_change_upstream=True`；
- **不改** `fund_support.attitude` 主判定、不改 `theme_heat` / `sector_move` / `news_support` / `price_shape` 等任何既有字段、不改 `items` 其它字段、不改 `ticket_arrival`、不触发评分/排名/投票/裁决/注册；
- 缺省（无 `--fusion-view`）时 `items` 与段 118/121 基线**逐字节一致**；`--fusion-view` 与 `--fund-fusion` 两条通道互不干扰，可同时使用。

## 五、已有实例索引

| 实例 | 规则 ID | 按该单元设定融合的内容 | U31 侧消费 |
|---|---|---|---|
| U13 资金态度（段 121，M-17） | `U13_FUND_ATTITUDE_FUSION_VIEW_001` | `core.fund_attitude` 五态 + `fund_flow_daily` 事实 + `units.u13_fund_flow_windows` 窗口 + 板块呼应标注 | `--fund-fusion`（专用兼容通道）；段 130 起经只读信封适配后亦可走 `--fusion-view u13=...` |
| U11 题材热度（段 123，M-18 首例泛化） | `U11_THEME_HEAT_FUSION_VIEW_001` | `units/u11_theme_sentiment.py` 的 `top_n` / `hot_min` / `fade_max` / 热度公式 + `boards_concept` / `boards_industry` 已发布事实 + 单元显式 `main_lines` 精确同名 | `--fusion-view u11=...` |

后续任意单元实例按 §二 纪律追加到此表，不改前序实例结论。

**段 130 信封适配补记（M-21，署名：混元英钊）**：上表 U13 行原写「亦可走 `--fusion-view u13=...`」，但段 121 实例产出时本契约尚未存在，缺 `view_kind`/`unit_prefix`，实测被通用通道 bounded `view_kind_mismatch`——**声明与实现不一致**。按「叠加式、不改写前序实例」新增 `ci/u13_fund_fusion_view_envelope_adapter.py`（`U13_FUSION_VIEW_ENVELOPE_ADAPTER_001`，12 项守卫）：只读补齐 §三 信封白名单键，业务字段逐字段不变，`items`/`summary`/`inputs`/`limitations`/`data_date`/`tool`/`rule_id`/`status` 均与源视图相等；不改 U13 脚本/契约、不改 U31 入口/恒值、不重算资金态度、不改任何单元选票。原始段 121 视图仍由 `--fund-fusion` 消费；通用通道对其 bounded 拒绝**不构成单元故障**。适配后实测：u11+u13 两条 `observed`、`matched_item_rows=65`、`fusion_evidence` 按 `unit_prefix` 并列分组、`items` 其它字段变化 0 行；再加 `--fund-fusion` 三通道并用时 `fusion_views` 完全一致、差异仅在 `fund_support.fusion`（段 121 自有效果）。纪律要求：新增统一信封时须对**每个既有实例**做一次「能否被通用通道 observed」实测，而非只在文档里声明。


## 六、状态分层与双负向

只读核查 / 泛化契约 / 单元实例 / 实例守卫 / U31 通用消费 / 消费守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**双负向**：通用接口可挂载任意单元视图，不等于这些单元已被改写、被协调或被设为前置条件；并列融合证据行数增加，不等于 U31 已启用综合评分、排名、投票，也不等于 M-00 到达条件已满足；`redline_violation_rejected` 不等于该单元有故障，只表示该视图不满足信封恒值而被 bounded 拒绝。
