# 自我学习箱｜「比喻泛化到任意小单元」与 M-18 通用融合消费守卫（2027-01-01）

> **署名：混元英钊**。触发：Owner 09:34 +08「我只是一个比喻，他可以扩展到任何一个小单元！只要U31需要，不改变原小单元红线总框架红线。同步优化升级式升级」。
> 本档案汇总段 123 的困难 × 解决思路 × 解决办法 × 防复发；只做只读核查、可验收优化与记录，不改生产行为、不替代 main 权威母版。

## 一、本轮交付

| 对象 | 内容 | 状态 |
|---|---|---|
| 通用纪律契约 | `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md`：三条红线不变、六步「同步优化升级式升级」纪律、统一信封、U31 通用消费接口、实例索引 | 已产出 |
| U11 泛化首例 | `ci/u11_theme_heat_fusion_view.py` + `docs/U11_THEME_HEAT_FUSION_VIEW_CONTRACT.md` + 16 项守卫 | 15 题材 / 221 板块名称 / 127 symbol 行 |
| U31 通用可选消费 | `--fusion-view <uXX>=<路径>`、顶层 `fusion_views`、`_view_redline_ok` 等、4 个 `GOVERNANCE` 键、1 条 `LIMITATIONS` | 缺省关闭，启用后 127 行并列挂载、25 行有观察 |
| U31 守卫 | `GeneralFusionViewConsumptionGuards` 8 项（38 → 46 项） | 46 项 OK |
| 验收 | 46 + 16 + 16 守卫 OK；全量 **3050 tests OK / 0 failures**；preflight `pass`；manifest 29/0/2 | 本地验收，不冒充 CI |
| 一览表/记录/接口 | PROGRESS 段 123、`docs/blueprint.md` §48.5 续节、U31 契约 §三之二、单元蓝图 §6.7、U10/U11/U12 细化蓝图补记、deployment 第二十二节、优化报告、云仓摘要、PR #525 §9 M-18 + O29–O36、#532 决策卡 | 已同步 |
| 合并 / 注册 / 调度 / 部署 / 生产验收 | 均未由本档案宣称完成 | 待 Owner 决策 |

## 二、困难 × 解决思路 × 解决办法 × 防复发

### 困难 1｜把「资金小单元」误读成授权边界
- **现场**：段 121 触发语用「比如 U31 需要资金验证，但是资金小单元目前还没做到」，容易被固化成「只允许扩资金线」。
- **解决思路**：回读 Owner 09:34 澄清原文，把「只是比喻」作为最高优先口径；同时不推翻段 121 既有结论（叠加而非改写）。
- **解决办法**：通用契约 §一明确适用范围＝`u01`–`u30` 30 个声明性前缀、触发＝「只要 U31 需要」，并把段 121 的 U13 与段 123 的 U11 并列登记为「通用纪律 → 单元实例」的两个实例。
- **防复发**：授权解读先记原文，再把「举例 / 边界」显式分开；实例索引表追加而非替换前序实例。

### 困难 2｜泛化容易滑向「中央协调各单元」而触碰 M-13
- **现场**：「扩展到任何一个小单元」若实现成 U31 反向要求各单元产出视图、或把视图设为前置条件，就违反「每个单元独立、互相协同、互不干扰」与 M-00 权力边界。
- **解决思路**：把方向固定为**下游只读融合**：每个视图只按该单元自身既有设定与已发布事实融合，U31 只做可选并列消费。
- **解决办法**：信封恒值 `not_a_u31_prerequisite=True` / `non_gate=True` / `fail_open=True` / `modifies_upstream_selection=False`；顶层 `fusion_views` 恒 `no_wait/no_chase/no_padding/no_blocking=True`；`GOVERNANCE` 增 `fusion_views_are_gate=False`、`fusion_views_do_not_change_upstream=True`；守卫含「30 票全到齐且挂载通用视图仍无评分/排名/投票/注册」。
- **防复发**：任何新实例契约必须复述三条红线并给出负向守卫；`ticket_arrival` 与 `review_eligible` 在启用前后逐字节对账。

### 困难 3｜既有 U13 实例不带通用信封，retrofit 会改写前序结论
- **现场**：U13 视图（段 121）顶层无 `view_kind` / `unit_prefix`，`governance` 用的是 `modifies_u13_selection` 而非通用键 `modifies_upstream_selection`。
- **解决思路**：坚持「同步优化升级式升级」＝叠加，不 retrofit 已验收实例；专用 `--fund-fusion` 兼容通道原样保留。
- **解决办法**：通用通道只接受带 `view_kind=cross_unit_fusion_view` 的新信封；`_view_redline_ok()` 对 `modifies_*_selection` 采用「至少一个且全为 False」的兼容规则，使 U13 与 U11 都不被误判；`--fusion-view u13=<U13 视图>` 会诚实登记 `view_kind_mismatch`（bounded），不是故障。
- **防复发**：新纪律上线时给旧实例留兼容通道，并在契约 §五 实例索引里注明各实例的消费方式。

### 困难 4｜题材级证据容易被当成个股成分映射
- **现场**：U11 职责是行业/板块/产业链与社会舆情，U31 `theme_heat` 明确 `unit_level_only=True`；若把 15 个题材直接摊到 127 个 symbol，就会「用今天的成分名单回填过去」，违反 U11 设定与 §2.3。
- **解决思路**：区分「题材级全盘融合」与「symbol 级归属」：题材级 `themes` 不受单元主线限制，symbol 级 `items` 只按单元**显式 `main_lines` 精确同名**挂载。
- **解决办法**：`attribution=unit_declared_main_line_exact_name_match`、`unit_level_only=True`、`does_not_claim_component_mapping=True`；实测 25 行匹配与 U31 `theme_heat.matched` 25 行一致，102 行仍 `not_observed` 不凑数；`risk_gaps` 记录无同名主线 / 板块事实缺同名 / 社媒与公告时间未接入。
- **防复发**：题材与个股两层分开输出并各自标注归因；守卫断言 `u08` 私有排除、无同名主线时 `state=not_observed`。

### 困难 5｜「按该单元设定融合」容易变成新造第二套热度公式
- **现场**：U11 已有 `default_params`、热度公式与 `optional_facts`，若在视图里另算热度会形成第二语义源。
- **解决思路**：复用既有设定而非重算；热度值只取 U11 已发布 `hot` 榜，板块数值取已发布事实原始字段。
- **解决办法**：`U11_DEFAULT_PARAMS` 静态守卫断言与 `U11ThemeSentiment.default_params` **完全相等**；`PICK_BOXES` / `EXCLUDED_UNITS` / `ATTRIBUTION` 断言与 U31 入口一致；`score` 在信封内重命名为描述性 `hot_value`（不改写 U11 输出），`evidence` 内禁 `score` / `rank` / `vote` / `weight` / `total` 键名，U31 侧再过滤一次。
- **防复发**：实例守卫里加「字节级复用既有设定」检查；数值字段一律用业务含义命名，不用评分语义键名。

### 困难 6｜任意单元视图都可能夹带评分/门禁语义
- **现场**：通用接口一旦开放给 30 个单元，某个视图若在 `governance` 里放 `composite_score=True` 或在 `evidence` 里放 `rank`，U31 会变成变相中央评分器。
- **解决思路**：信封层面做恒值校验 + 行层面做白名单，双保险且全部 bounded。
- **解决办法**：`_view_redline_ok()` 校验 10 个 `False` 键、3 个 `True` 键、`adjudication` / `ordering` 与选择修改键；`_fusion_evidence_for()` 只取 8 个白名单描述性字段并恒带 `does_not_change_attitude` / `does_not_change_upstream` / `is_gate`；`_safe_fusion_evidence()` 再过滤评分语义键名。状态 `redline_violation_rejected` 只登记不改矩阵。
- **防复发**：每新增一个单元实例都跑同一套信封守卫；`redline_violation_rejected` 明确解释为「信封不符」而非「单元故障」。

### 困难 7｜并发 main 前移与多通道并行易造成基线漂移
- **现场**：本轮开工 main 已由 `bf6d89c1` 前移至 `3b10c8ea`（3 个 reports 自动产出），且 U31 同时存在 `--fund-fusion` 与 `--fusion-view` 两条通道。
- **解决思路**：按 `REPOSITORY_FRESHNESS_AND_STALE_BASE_001` 祖先判定同步分支，并对「缺省关闭 / 单通道 / 双通道」分别做逐字节对比。
- **解决办法**：`ort` merge 同步 main 恢复 behind=0，不 rebase / force push / 改 PR base；实测缺省关闭时 `items` / `summary` / `ticket_arrival` 与段 118/121 基线逐字节一致，启用 `--fusion-view` 后 `items` 其它字段变化 0 行，两条通道互不干扰。
- **防复发**：每轮先做四步对账与基线复跑，再动代码；验收同时给出「新增顶层字段」与「既有字段不变」两组证据。

## 三、层级与双负向

只读核查 / 泛化契约 / U11 实例 / 16 项实例守卫 / U31 通用消费 / 8 项消费守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**双负向**：通用接口可挂载任意单元视图，不等于这些单元已被改写、被协调或被设为前置条件；15 个题材、221 个板块名称与 25 行匹配不等于 U11 已改变选票、U31 已启用评分或 M-00 到达条件已满足；`not_observed` / `risk_gaps` 不等于题材无热度或上游判断错误；`redline_violation_rejected` 不等于该单元有故障。
