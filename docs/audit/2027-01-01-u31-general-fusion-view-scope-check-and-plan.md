# 段 123｜U31 融合视图「比喻泛化到任意小单元」核查与优化计划回执（M-18，署名：混元英钊）

> **性质**：只读核查 + 通用纪律契约 + 第二个单元实例 + U31 通用可选消费 + 守卫与同步回执。不是架构审查、不是 M-03 准入核销、不是综合评分实现、不是注册/调度/部署、不是任何单元选票改写。

## 一、触发与授权解读

Owner 2027-01-01 09:34 +08：「我只是一个比喻，他可以扩展到任何一个小单元！只要U31需要，不改变原小单元红线总框架红线。同步优化升级式升级」。

- 段 121 的触发语「比如 U31 需要资金验证，但是资金小单元目前还没做到」中的**资金小单元只是举例（比喻）**，不是授权边界；
- 授权范围＝**U01–U30 任意单元**，触发条件＝**只要 U31 需要**；
- 硬约束＝**不改变原小单元红线、不改变总框架红线**；
- 推进方式＝**同步优化升级式升级**：按既有分段纪律（进度 / 一览表 / 记录 / 接口 / 合并状态同步 + 优化标记 + 守卫 + 云仓摘要 + 决策卡）叠加扩展，不破坏既有实例与结论。

叠加 08:51 +08「只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」。

## 二、四步断点续传对账（实时回读）

| 步 | 回读结果 |
|---|---|
| ① PROGRESS 顶部 | 段 122（段 120–121 精确 HEAD CI 全绿回执与决策卡，`U31_SEG120_121_EXACT_HEAD_CI_GREEN_001`） |
| ② 大蓝图 | PR #525 四份候选稿（head `7a037e91`、4 files、Draft/Open）；main 权威母版 `docs/blueprint.md` §48.5 已登记段 115/116/118/120/121 续节 |
| ③ 关键词命中 | U31 唯一契约 §一/§二/§三/§六/§七、单元蓝图 §6.6、`docs/deployment.md` 第二十二节、唯一入口 38 项守卫、U13 契约与 16 项守卫、自我学习箱与云仓摘要；段 121 「后续可核销清单⑥」已预留「U31 其余维度按同样模式扩展」 |
| ④ 唯一入口复跑 | 同 `7b2ee568` 只读快照：24 单元 → 127 行 / 45 候选 / `11/30` / `review_eligible=False` / 24 条逐单元观察 / `fund_fusion_state=not_provided`，与段 113/116/118/121 基线一致 |

并发 main 实时回读已前移至 `3b10c8ea`（3 个 `reports: 自动运行产出`，仅 `reports/notifications/outbox/.worker.lock`）；按祖先判定以 `ort` merge 同步到候选分支，不 rebase、不 force push、不改 PR base。#532 `ef6c6bd6`、#525 `7a037e91` 均 Draft/Open。

## 三、三条红线核对（不变）

| 红线 | 核对结论 |
|---|---|
| M-00 唯一红线：U31 只在**接到** U01–U30 已发布推荐票之后做综合评分，不控制/参与其他独立单元自我选票机制 | 通用消费只读已发布输出/事实，`ticket_arrival` 与 `review_eligible` 不受任何视图影响；`no_wait/no_chase/no_padding/no_blocking=True`；不回流上游、不建跨单元门禁 |
| M-13 GPT 设置原始要求：每个单元独立、互相协同、互不干扰；综合层只消费已产出结果，不反向成为前置门槛 | 每个视图按**该单元自身设定**融合；`not_a_u31_prerequisite=True`；视图缺省关闭，U31 是否消费属独立可选决策 |
| 各原小单元自身红线与总框架红线 | 不改任何 `units/u*.py` / `core/*` / registry / 调度组 / cron / 输出结构；不新造第二套语义源；用户 12-06 / v3.4「不合并总分、不排名」、#519 Review 否决的 `resonance_score` / `top_symbols`、§47.2/§47.4 禁止中央评分与推荐裁决继续有效 |

## 四、缺口核查：为什么选 U11 作为泛化首个实例

U31 段 121 基线中，除资金外的维度仍有大面积 UNKNOWN：`theme_heat` / `sector_move` 各 **102/127 行 `not_observed`**；`news_support` 的 `published_at=missing` 不推断消息时点；`price_response` 恒 `not_observed`（U30 未注册）。

U11 具备与 U13 同构的「U31 需要但证据未全盘融合」缺口：U11 已发布 `hot` 仅 15 个题材名（自身 `score`），U31 `theme_heat` 只做单元 `main_lines` × `hot` 精确同名匹配（无板块事实数值、无来源与时间分层）；而 `boards_concept/2026-12-31` 172 条、`boards_industry/2026-12-31` 49 条已发布事实与 U11 的 `optional_facts` 完全对应，且 U11 `default_params` / 热度公式 / 细化蓝图职责均已存在。**缺的是按 U11 自身设定把它们全盘融合成 U31 可并列消费的题材证据**，且不得改 U11 选票或让融合层反向成为 U31 前置门槛。选 U11 可证明泛化不是「资金专用」。

## 五、本轮落地（叠加式，不改写前序实例）

1. **通用契约** `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md`：泛化边界（三条红线不变）、「同步优化升级式升级」六步纪律、统一信封 `view_kind=cross_unit_fusion_view` 与 `governance` 恒值、U31 通用消费接口、已有实例索引、状态分层与双负向。
2. **U11 实例** `ci/u11_theme_heat_fusion_view.py` + `docs/U11_THEME_HEAT_FUSION_VIEW_CONTRACT.md` + `tests/test_u11_theme_heat_fusion_view.py`（16 项守卫）：复用 `units/u11_theme_sentiment.py` 的 `default_params`（守卫断言与类属性字节级相等）、已发布 `hot` 榜、`boards_concept` / `boards_industry` 事实、U31 同源 `PICK_BOXES` / `EXCLUDED_UNITS` / `ATTRIBUTION`；题材级 `themes` 全盘并列 + symbol 级 `items` 按单元显式 `main_lines` 精确同名挂载，`unit_level_only=True`、`does_not_claim_component_mapping=True`；U11 已发布 `score` 在信封内重命名为描述性 `hot_value`（不改写 U11 输出）；PIT 只取 `data_date <= --data-date` 且质量合格的最新事实，未来/不合格入排除清单。
3. **U31 通用可选消费** `ci/u31_resonance_evidence_matrix.py`：新增 `--fusion-view <uXX>=<路径>`（可重复、任意 u01–u30）、`FUSION_VIEW_BASE` 顶层 `fusion_views` 只读层、`_parse_fusion_views` / `_view_redline_ok` / `_fusion_view_map` / `_fusion_evidence_for` / `_safe_fusion_evidence`，`GOVERNANCE` 增 4 键、`LIMITATIONS` 增 1 条；缺省关闭、信封恒值不符 bounded 拒绝、只在 `items[*]` 并列追加白名单 `fusion_evidence`，`evidence` 内评分语义键名二次过滤。`--fund-fusion` 专用兼容通道**原样保留**，两通道互不干扰。
4. **U31 守卫 38 → 46 项**：`GeneralFusionViewConsumptionGuards` 8 项（范围与恒值、缺省逐字节一致、信封 bounded、非法规格 bounded、并列证据不改既有字段、描述性白名单无评分键、多单元并列不混算、30 票全到齐且挂载通用视图仍无评分/排名/投票/注册）。

## 六、实测与验收（同 `7b2ee568` 只读快照）

- U11 视图：`fusion_ready`；15 题材级并列证据、221 个板块事实名称、127 个 symbol 行；25 行有题材精确同名匹配（与 U31 `theme_heat.matched` 25 行一致，因口径同为单元显式主线精确同名）、102 行 `not_observed`；15 个题材有板块事实、4 个有单元显式主线；未来事实与质量不合格事实入排除清单。
- U31 启用 `--fusion-view u11=...`：`fusion_views.state=parallel_evidence_attached`、`matched_item_rows=25`、127 行均获 `fusion_evidence.u11` 并列条目；`items` 除新增字段外**其它字段变化 0 行**，`summary` / `ticket_arrival` 逐字节一致，`fund_support.attitude` 与 `theme_heat` / `sector_move` 主判定均不变。
- 验收：**46 项 U31 守卫 + 16 项 U13 守卫 + 16 项 U11 守卫 OK**；`python3 -m unittest discover -s tests` **3050 tests OK / 0 failures**；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29 units / 0 errors / 2 warnings（与 main 基线一致）。**精确 HEAD CI 回执（段 124 补记）**：#532 `18ffb350` 三项 check-runs 全部 SUCCESS、`mergeStateStatus=CLEAN`；#525 `9d065201` freshness SUCCESS；云仓 `90c97c23`；决策卡评论 `8270488792`。详见 PROGRESS 第一百二十四段。全绿不等于已合并、已注册、已调度、已部署或架构审查通过，本地验收不冒充 CI。

## 七、一览表、记录、接口与合并状态同步

`PROGRESS.md` 第一百二十三段；`docs/blueprint.md` §48.5 段 123 续节（M-18 索引与一览表登记）；通用契约与 U11 实例契约；U31 唯一契约 §一/§二/§三/§三之二/§四/§六/§七；U31 单元蓝图 §6.7；U10/U11/U12 细化蓝图只读融合视图补记；`docs/deployment.md` 第二十二节；本优化报告；自我学习箱 `docs/self_learning/2027-01-01-u31-m18-general-fusion-view-guards.md`；云仓摘要；PR #525 演进稿 §9 新增 M-18 索引行与 O29–O36 已核销优化；#532 Owner 决策卡评论。**不新增调度入口**，四方规则接线待办维持契约第五节清单不变；PR #525 / #532 均 Draft/Open，未合并、未注册、未调度、未部署，未写 main，未复活 #519 加权排序。

## 八、状态分层与双负向

只读核查 / 泛化契约 / U11 实例 / 16 项实例守卫 / U31 通用消费 / 8 项消费守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**双负向**：通用接口可挂载任意单元视图，不等于这些单元已被改写、被协调或被设为前置条件；15 个题材、221 个板块名称与 25 行匹配不等于 U11 已改变选票、U31 已启用评分或 M-00 到达条件已满足；`not_observed` / `risk_gaps` 不等于题材无热度或上游判断错误；`redline_violation_rejected` 不等于该单元有故障，只是信封恒值不符被 bounded 拒绝；题材级证据不等于个股成分映射。

## 九、后续可核销清单（须 Owner 决策或权威数据）

① 权威个股→板块成分映射与有效期、板块资金事实恢复；② 公告/媒体真实发布时间与社媒传播强度；③ 真实 PIT K 线；④ 59-B 呼应升格须 `checkpoint_ready` 且 59-C 上界 >0；⑤ U31 自然运行中是否默认启用 `--fusion-view` / `--fund-fusion`；⑥ 其余单元（消息面、板块异动、价格响应、技术形态等）按通用契约 §二 六步纪律继续扩展；⑦ 审核时点/cron、main 母版/SYS-01、#519 处置、U31 独立实现/M-03 准入、口径是否收紧 `STRONG_BOXES`（Owner 决策项①–⑧ 不变）。
