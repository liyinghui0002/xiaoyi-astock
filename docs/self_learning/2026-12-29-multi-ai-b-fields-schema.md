# 自我学习档案：2026-12-29｜多AI共享池 B 类溯源字段 schema 落地（MULTI_AI_B_FIELDS_SCHEMA_001，段 65）

- **对应规则**：MULTI_AI_B_FIELDS_SCHEMA_001（blueprint §39.13；依据 `docs/multi_ai_schema_mapping.md` B 类验收流程）
- **交付范围**：core/multi_ai_pool.py B 类 10 字段白名单+校验、ci/multi_ai_pool_export.py 导出、ci/snapshot.py 中转（platform/data_mode）、映射表 B→A 同步、17 个新测试；全量 1046 tests OK。
- **方向背景**：本轮用户明确"先不做资金态度单元，改做多AI参与系统更新迭代"。资金态度线 59-B 仍 blocked（自然回执未产生，E-54 持续），本轮不做。

## 1. 现状核查要点（决定本段范围）

1. 段 51 的映射表（MULTI_AI_SCHEMA_MAPPING_001）已把契约第六节字段分 A/B/C 三类，B 类 10 字段"需 schema PR 新增"但**未实现**——这是阶段 2「schema 落地」最明确的下一步。
2. 三处生产白名单现状：池写入层（append_recommendation，extra 无 key 白名单）、导出层 EXPORT_FIELDS（10 字段）、snapshot 中转 MULTI_AI_SNAPSHOT_FIELDS（10 字段）。
3. 开放 PR：#324（段 59-F 板块 provider 矩阵，Draft）/ #322 / #305（U30）——均非多AI B 字段方向，无并发冲突。
4. 段号占用：main 顶部段 61，#324 声明第六十三段 → 本段用**第六十四段**；章号 main 最新 §45，#305 转正后预留 §46 → 本段用 **§39.13 续节**规避。

## 2. 困难与解决思路

### 困难一：`account_label` 这个 key 会被现有安全过滤器拒绝

- **现象**：`_reject_nested` 用 `FORBIDDEN_SUBSTRINGS`（含 `"account"`）检查 extra 的**key 名**；`account_label` 的 key 本身含 "account" → 即使值完全合法也会被 `unsafe_extra` 拒掉。
- **解决**：`_reject_nested` 对 `B_EXTRA_FIELDS` 白名单 key 豁免子串检查；豁免不等于放松——这些 key 的值仍走 `validate_b_field`（account_label 值禁 `@` 邮箱、禁敏感子串、≤32 字）。
- **教训**：给安全过滤器加白名单字段时，要先看**字段名本身**是否会被已有黑名单子串命中；豁免 key 必须配等价的字段级值校验，否则就是安全洞。

### 困难二：段 51 的守卫测试会因落地而变红

- **现象**：`test_all_production_whitelist_fields_are_class_a` 断言 `EXPORT_FIELDS` 与 `MULTI_AI_SNAPSHOT_FIELDS` 里每个字段在映射表都是 A 类。把 platform/data_mode 加进中转白名单后，映射表里它们还是 B 类 → 测试红。
- **解决**：落地后同步把已落地 10 字段从 B 类改标 A 类（"现有落点"列注明段 65），`account_alias` 仍 B（不单独实现）。守卫测试语义仍是"白名单字段必须映射表有登记且分类一致"，不需要放宽测试。
- **教训**：**文档分类表 + 静态守卫测试是一套契约**——落地字段时两者必须同 PR 同步，不能只改代码不改表；测试不用改，改表就行。

### 困难三：`as_of` 正则通过但不是合法时间

- **现象**：初版只做正则 `^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}...)?$`，`"2026-12-29T99:99"` 正则通过 → 写进池，测试暴露。
- **解决**：正则之后再 `datetime.fromisoformat(value.replace("Z","+00:00"))` 真实解析，失败即 `*_invalid_format`。
- **教训**：日期/时间字段的"格式校验"要分两层——正则挡形状、解析挡语义（99:99/2月30日这类）。只靠正则等于假校验。

### 困难四：extra 白名单收窄的回归风险

- **现象**：映射表说 B 类走"池 extra 白名单"，但现有 `extra` 是**任意标量 key 都收**（无 key 白名单）。直接收窄会拒绝既有合法调用。
- **解决**：先 grep 全部现有 `extra=` 用法（ci/multi_ai_xiaoyi1_emit.py 的 `_row_extra` 只用 reason/risk_note/consensus_units；tests 用 reason），确认白名单 = 这三个 + B 类 10 字段能覆盖全部现有调用；收窄后 6 个多AI相关测试文件全绿（零回归）。
- **教训**：收紧白名单前先盘点真实调用面（源码 + 测试），用"既有合法 key 全量枚举"保证零回归；未知 key 拒绝本身是安全收益（防任意自由字段入池）。

### 困难五：snapshot 中转只放两个字段的保守选择

- **现象**：B 类 10 字段全部导出，但映射表"中转"列只有 `platform` 和 `data_mode`。
- **解决**：`MULTI_AI_SNAPSHOT_FIELDS` 只加这两个；中转层从 record.extra 取（顶层可能没有），无论来源都经 `validate_b_field`，非法值置 None（不丢弃整条记录）。其余 8 字段（account_label/run_id/as_of 等）不进公开 runtime-data。
- **教训**：公开中转层字段要严格按映射表约定逐字段加，不因"导出有"就默认"中转也要有"——runtime-data 是公开分支，边界更严。

## 3. 可复用结论

1. **单一语义源**：B 类字段的枚举与校验只在 `core/multi_ai_pool.validate_b_field` 一处实现，导出/中转 import 复用；静态守卫测试断言导出/中转源码含 `validate_b_field` 且不重定义枚举（`post_close_historical` 不出现在两层源码）。
2. **B 类字段落点**：池 extra 白名单（10 项）→ 导出（10 项）→ 中转（仅 platform/data_mode）。后续新增字段按同一流程：映射表登记 → 三处白名单同步 → 隐私/DLP 审查 → 测试 → Owner 批准。
3. 幂等键、U08 排除、嵌套拒绝、历史 154 条记录均不变；未开放自动外部写入。

## 4. 未解决/移交后续

- emit 脚本（`ci/multi_ai_xiaoyi1_emit.py`）尚未传 B 字段（provenance 回填可后续段做）。
- 成员表状态列（P0-3）、揭盲/后续表现流程（P1-2）仍待；#305 转正前章号重编 §46。
- 同快照盲测的字段基础已就位，但独立性验证仍待后续阶段。
- 资金态度线 59-B 仍 blocked（`chain_status=consistent_blocked`，自然回执未产生，E-54 持续）。
