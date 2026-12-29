# 多 AI 共享池字段映射表（MULTI_AI_SCHEMA_MAPPING_001）

**规则 ID**：`MULTI_AI_SCHEMA_MAPPING_001`
**as_of**：2026-12-29（P0-2，源自云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md`）
**目的**：将 `docs/multi_ai_shared_pool_cloud.md` 第六节（契约提案，尚未启用）的 30+ 设计字段与现有生产 schema 对齐，消除"设计字段 vs 生产 schema 无映射"缺口（P0-2）。
**重要边界**：本表是映射与分类登记；B 类字段须按各自"验收"列走 Owner 批准 + 字段级 schema PR + 隐私/DLP 审查后才实现。
**段 65 落地更新（2026-12-29，`MULTI_AI_B_FIELDS_SCHEMA_001`）**：10 个 B 类溯源字段（account_label/platform/model_call_mode/model_identity_status/inference_mode/data_mode/as_of/collected_at/run_id/snapshot_id）已按本表流程落地——池 extra 白名单 + 导出（全部 10 项）+ snapshot 中转（仅 platform/data_mode），校验单一语义源 `core/multi_ai_pool.validate_b_field`；已落地字段在本表改标 A 类（现有落点列注明），`account_alias` 仍为 B 类（契约 6.1 已注，不单独实现）。

## 一、现有生产 schema（三个白名单单一源）

| 层 | 权威源 | 字段 | 说明 |
|---|---|---|---|
| 池写入层 | `core/multi_ai_pool.py::append_recommendation` | `ai_id`/`unit_id`/`data_date`/`symbol`/`name`/`box`/`score`/`model`/`rule_version`/`created_at` + `extra`（扁平标量，拒绝嵌套/超长/违禁词） | 幂等键：`ai_id+unit_id+data_date+symbol+box`；直接拒绝 `u08_position_t` |
| 云仓导出层 | `ci/multi_ai_pool_export.py::EXPORT_FIELDS` | 上述 10 字段 + `reason`（extra 内，≤200 字清洗） | 导出 JSONL/Markdown 供云仓 `shared_pool/` |
| snapshot 中转层 | `ci/snapshot.py::MULTI_AI_SNAPSHOT_FIELDS` | 上述 10 字段（**丢弃 reason/extra 自由文本**） | runtime-data 公开边界，拒绝 U08 |

## 二、契约第六节设计字段 → 三分类映射

**A 类（沿用现有）**：字段已存在于生产 schema，直接使用，无需变更。

**B 类（需 schema PR 新增）**：有明确生产价值，须新增到白名单；每项须 Owner 批准 + 静态守卫测试 + 对应层（写入/导出/中转）同步 PR 后才生效。

**C 类（只留隔离区不落池）**：隐私/DLP/安全风险或暂无生产消费方；仅保存在各席位自己的隔离区，不进入公开共享池/runtime-data。

| 契约设计字段 | 分类 | 现有落点 | 新增位置（B 类） | 隐私/安全约束 | Owner | 验收 |
|---|---|---|---|---|---|---|
| ai_id | A | 三层均有，幂等键成员 | - | 席位登记制，非敏感 | - | 已验收 |
| unit_id | A | 三层均有，幂等键成员 | - | U08 直接拒绝 | - | 已验收 |
| data_date | A | 三层均有，幂等键成员 | - | 交易日格式校验 | - | 已验收 |
| symbol | A | 三层均有，幂等键成员 | - | 正则白名单 | - | 已验收 |
| name | A | 三层均有 | - | ≤120 字清洗 | - | 已验收 |
| box | A | 三层均有，幂等键成员 | - | 枚举白名单 | - | 已验收 |
| score | A | 三层均有 | - | 数值或空 | - | 已验收 |
| model | A | 三层均有 | - | 仅声明标签；契约 6.4 明确"不视为已核验底层模型身份" | - | 已验收 |
| rule_version | A | 三层均有 | - | ≤原清洗上限 | - | 已验收 |
| created_at | A | 三层均有 | - | 系统时间戳 | - | 已验收 |
| reason | A | 池 extra + 导出 reason | - | ≤200 字清洗；risk_note 同 extra 白名单；snapshot 中转层丢弃（公开边界） | - | 已验收 |
| account_label | A（段 65 落地） | 池 extra 白名单 + 导出（校验：非敏感称呼，≤32，禁邮箱@/敏感子串） | - | 非敏感称呼；禁止邮箱/登录名/用户ID | 小艺仓 | 已验收（段 65，MULTI_AI_B_FIELDS_SCHEMA_001） |
| platform | A（段 65 落地） | 池 extra 白名单 + 导出 + 中转（枚举 xiaoyi_work/other/unknown） | - | 平台枚举（如 xiaoyi_work）；非身份证明 | 小艺仓 | 已验收（段 65） |
| model_call_mode | A（段 65 落地） | 池 extra 白名单 + 导出（枚举 fixed/auto/unknown） | - | 枚举 fixed/auto/unknown | 小艺仓 | 已验收（段 65） |
| model_identity_status | A（段 65 落地） | 池 extra 白名单 + 导出（枚举 verified/platform_declared/auto_unresolved/unknown） | - | 枚举；不从文风反推 | 小艺仓 | 已验收（段 65） |
| inference_mode | A（段 65 落地） | 池 extra 白名单 + 导出（枚举 local_verified/hosted_api/platform_managed/auto_unresolved/unknown） | - | 枚举，如实记录推理环境 | 小艺仓 | 已验收（段 65） |
| data_mode | A（段 65 落地） | 池 extra 白名单 + 导出 + 中转（枚举 post_close_historical/live_intraday/replay/unknown） | - | 分层统计前提 | 小艺仓 | 已验收（段 65） |
| as_of | A（段 65 落地） | 池 extra 白名单 + 导出（ISO 时间，≤32） | - | 信息截止时间；非采集时间 | 小艺仓 | 已验收（段 65） |
| collected_at | A（段 65 落地） | 池 extra 白名单 + 导出（ISO 时间，≤32） | - | 采集时间；与 as_of 分列不混用 | 小艺仓 | 已验收（段 65） |
| run_id | A（段 65 落地） | 池 extra 白名单 + 导出（短 ID ≤64，禁路径/URL） | - | 仅系统生成 run_id；禁止路径/URL | 小艺仓 | 已验收（段 65） |
| snapshot_id | A（段 65 落地） | 池 extra 白名单 + 导出（短 ID ≤64，禁路径/URL） | - | 数据快照可比性锚点；同快照盲测前提 | 小艺仓 | 已验收（段 65） |
| account_alias | B | 无 | 历史兼容名；仅作为 account_label 别名在契约层说明，不迁移不实现 | - | - | 契约 6.1 已注，不单独实现 |
| model_provider | C | 无 | -（不落池） | 模型商/名称/版本组合可构成用户画像与 DLP 风险；Auto-Model 场景大多 unknown | 各席位隔离区 | 五道门（身份认证/来源授权/字段 schema/DLP+大小限制/U08 隔离）全过前不进公开层 |
| model_name | C | 无 | -（不落池） | 同上 | 各席位隔离区 | 同上 |
| model_version | C | 无 | -（不落池） | 同上 | 各席位隔离区 | 同上 |
| session_scope | C | 无 | -（不落池） | 会话/上下文信息含隐私与指令泄露风险 | 各席位隔离区 | 同上 |
| context_profile_id | C | 无 | -（不落池） | 同上 | 各席位隔离区 | 同上 |
| context_profile_version | C | 无 | -（不落池） | 同上 | 各席位隔离区 | 同上 |
| context_isolation | C（候选 B 待评估） | 无 | -（先隔离区） | 枚举 isolated/shared/unknown 本身非敏感，但与上下文字段强关联；待独立审查 | 各席位隔离区 | 单字段隐私审查通过后可评估升 B |
| task_profile_id | C | 无 | -（不落池） | 指令/策略版本可能暴露提示词内容与内部策略；需脱敏版式（纯哈希/短标签）后才可评估 | 各席位隔离区 | 脱敏版式 + Owner 批准 |
| task_profile_version | C | 无 | -（不落池） | 同上 | 各席位隔离区 | 同上 |
| prompt_version | C | 无 | -（不落池） | 同上 | 各席位隔离区 | 同上 |
| policy_version | C | 无 | -（不落池） | 同上 | 各席位隔离区 | 同上 |
| source_refs | C | 无 | -（不落池） | 原始引用可能含 URL/token/路径；结构化短引用（如既有 fact_id）替代后可评估 | 各席位隔离区 | DLP 审查；fact_id 形式替代 |
| peer_output_visibility | C | 无 | -（不落池） | 盲测元数据；揭盲前泄露会污染盲测 | 各席位隔离区/审计层 | 揭盲流程（P1-2）定义后统一评估 |

## 三、新增字段的统一验收流程（B 类）

1. **提案**：在契约文档（`multi_ai_shared_pool_cloud.md`）登记字段语义与枚举；
2. **PR**：小艺仓 `core/multi_ai_pool.py` extra 白名单 + `ci/multi_ai_pool_export.py`（+ 如需 `ci/snapshot.py` 中转白名单）三处同步 + 静态守卫测试（本表登记 + 白名单覆盖）；
3. **审查**：隐私/DLP（C 类约束清单）+ U08 排除 + 幂等键不变原则确认；
4. **批准**：Owner 批准后合并；未批准前只允许 dry-run/隔离区。

## 四、边界

- 本表不改变任何现有 JSONL 记录、幂等键、写入器、导出器或中转白名单行为。
- 154 条历史记录（xiaoyi1 77 + xiaoyi_duck 77）不追溯改写；provenance 标注按 P1-1 在 md/README 层先行。
- 本表登记不等于 B 类字段已实现；C 类字段在五道门全过并获 Owner 单独批准前，永不进入公开 runtime-data。
- 段 65（MULTI_AI_B_FIELDS_SCHEMA_001）：B 类 10 字段已落地（池 extra 白名单 + 导出 + 仅 platform/data_mode 中转）；**未知 extra key 改为拒绝**（`unsafe_extra_key`），幂等键 `ai_id+unit_id+data_date+symbol+box` 不变，U08 仍直接拒绝。
- 关联：`MULTI_AI_POOL_CONTRACT_001`（docs/multi_ai_pool_contract.md）、`MULTI_AI_SHARED_POOL_CLOUD_001`（第六节）、`RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001`、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`（五道门）。
