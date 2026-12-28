# 2026-12-28 自我学习档案：U29 风险标注接入策略单元 + 健康度看板（阶段4 第8、9项）

**规则ID候选：** `RISK_FLAG_EVIDENCE_WHITELIST_001` / `HEALTH_DASHBOARD_STARTED_AT_FILTER_001`
**关联段落：** PROGRESS 第二十八段（PR #276，merge `55c6141`）、第二十九段（本 PR）
**适用范围：** xiaoyi-astock 的单元 evidence 字段扩展、共享池发布净化、只读审计工具设计。

## 困难一：evidence 新字段必须同步发布净化白名单

- **现象**：策略单元想按蓝图用独立键 `evidence["u29_risk_flag"]` 标注，但 `core/pool.py` 的 `_PUBLIC_EVIDENCE_FIELDS` 是共享池公开发布的**字段级白名单**，未列入的键会在净化时被静默剥掉——下游（共享池读者、U26、multi_ai_pool）将永远看不到该标注。
- **解法**：扩展白名单 + 用 `_safe_evidence` 的标量字符串路径（自动截断 500 字符）；新增守卫测试断言白名单包含该字段且净化后保留。
- **教训**：**任何 evidence/item 新字段都要先查净化白名单再设计字段形状**（标量直接加键；嵌套 dict 需要 `_safe_nested` 分支；list 需要 `_safe_string_list` 分支）。否则"写入了但发布不出去"的假阳性。

## 困难二：u01 局部变量 `pool` 与 `core.pool` 命名冲突

- **现象**：u01/u02 内部有局部变量 `pool`（板块成员池 dict），不能直接 `from core import pool` 读取 U29 公开输出。
- **解法**：在共享 helper（`core/risk_annotation.read_u29_record`）内部延迟 import `core.pool` 并封装 try/except——调用方只 import `risk_annotation`，完全不触碰命名冲突。
- **教训**：**跨单元共享 helper 应把"读取其他单元公开输出"的样板（try/except + 延迟 import）封装在单一源**，调用方一行调用，既避免命名冲突又统一"异常静默"语义。

## 困难三：标注必须"就地修改"而非"替换 evidence 对象"

- **现象**：策略单元把 item 追加到 `raw`（`{**item, "box": "raw"}` 浅拷贝）和其它箱（同一 item 引用）——`raw` 与 `recommend` 共享同一 evidence dict 引用。
- **解法**：标注函数只对已存在的 evidence dict **就地添加键**，不替换对象、不为缺失 evidence 的条目创建；跨箱重复命中按 `id(evidence)` 去重计数。
- **教训**：**共享池发布前的浅拷贝结构（raw 与晋级箱共享 evidence 引用）决定了任何"附加信息"类修改必须就地**，否则会出现 raw 有标注、recommend 没有（或反之）的漂移。

## 困难四：接入范围要有显式的"不接入"判断

- **现象**：候选清单说"策略单元接入"，若机械遍历 u01-u06 会把 u05（市场生态，symbol=ENV:MARKET）也接上。
- **解法**：u05 输出是市场级观察，无个股 symbol，命中 U29 个股风险池的概率恒为零——不接入，并用守卫测试固化（`test_u05_market_level_observation_stays_out`）。
- **教训**：**"对所有单元生效"的改动要显式列出排除对象与排除理由**，防止后人误以为漏接。

## 困难五：健康度看板的窗口过滤不能用文件名

- **现象**：2026-12-27 已实证过 `ci_<group>_<date>_<time>_<suffix>.json` 带后缀文件名会被严格正则漏读，导致审计误判 missing（fingerprint `client_channel_false_negative` 段落内的"回执文件名带后缀"教训）。
- **解法**：新看板的窗口过滤读回执**内容**中的 `started_at` 字段（文件名只做宽松的 `ci_*.json` 匹配），并有测试覆盖"带后缀文件名 + 损坏 JSON + 窗口外"三态。
- **教训**：**审计工具的时间窗口判断一律以数据内容字段为准，文件名只用于发现文件**；"没读到"≠"没有发生"。

## 困难六：测试预期与实现语义对齐（幂等与畸形输入）

- **现象**：初版测试把"重复调用 annotate"预期为第二次返回 0，实际实现每次调用都重统计（幂等体现在值不变、来源不重复追加）；畸形 fact_id（空日期）预期记录为 unknown，实际实现选择不记录该 kind。
- **解法**：两者都是实现语义合理，**修测试对齐实现**并在测试注释中写明语义（幂等=值不变+来源不重复；空日期 kind 不记录）。
- **教训**：先想清楚模块的幂等契约是"计数不变"还是"效果不变"，再写断言；畸形输入走"跳过+注释"比"猜测默认值"更安全。

## 复用检查清单（下次做 evidence/审计类改动时）

1. evidence 新字段 → 先查 `_PUBLIC_EVIDENCE_FIELDS`，设计标量/嵌套形状，白名单+守卫测试同步。
2. 读取其他单元公开输出 → 封装进共享 helper（延迟 import + try/except 静默），调用方一行。
3. 修改 item 附加信息 → 就地改 evidence，不替换对象，跨箱 id 去重。
4. "所有单元"类改动 → 显式列出排除对象+理由+守卫测试。
5. 审计工具时间过滤 → 用内容字段（started_at），文件名只做发现；覆盖后缀/损坏/窗口外三态测试。
