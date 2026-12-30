# 2026-12-30｜段 84 规范形态对账：困难、思路与办法（自我学习箱）

规则：`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_NARRATIVE_PARITY_001`（蓝图 §45.31，多 AI 参与选股系统单元）。
触发：用户「继续优化推进」。
性质：纯内容只读守卫扩展，只改 `ci/multi_ai_daily_feedback.py` 唯一入口与文档/测试接线；零 IO / 零网络 / 无时钟；不部署、不启用触发器、不写运行数据、不发送通知、不交易。

## 一、全面排查的口径（先查明再动手）

| 排查面 | 实测结果 | 处理 |
|---|---|---|
| 三仓 HEAD | public main `cd550a4`、云仓 `5af421e`、runtime-data `commits/main` 回读 404 | 基线固定，404 如实标 UNKNOWN 不臆造；凭据只由 `gh_env.sh` 的 `GITHUB_TOKEN` 加载 |
| 开放 PR / 分支 | 15 个开放 PR（#378 `CLEAN`、#377 `UNKNOWN`、#374 `DIRTY`、#373 `UNKNOWN` 为并发窗口非 Draft，其余为历史 Draft）/ 68 远程分支 | 本单元自身无未合并 PR（段 74–83 全部已合并并清理分支）；并发窗口 PR 不擅自合并 |
| 并发窗口 | #373 / #377 / #378 均为「四向规则 ID 对账」系列，#378 已 `CLEAN`；#374 为 U30 P6 休眠规则审计 | 按四向口径把新 RULE 同时登记 AGENTS 正文、自检正文、preflight 两个必需标记元组；共享文件保留双方，不关闭或编辑其他窗口 PR |
| 基线 | 2120 tests / preflight 140/140 / paths 185 / manifest 29 units 0 errors 2 warnings / 依赖审计 32 units | 每段实测，不沿用上一版数字 |
| 契约清单 | 段 76 唯一分层语义源、段 77 七项白名单透传、段 78/79/80/81/82/83 七层对账 | 先去重再认领一个真实缺口 |
| 挂起项 | #305、B/C 类字段、U19 自然回执、08:30 首次运行回执、云仓 `operational-activity.json` | 证据未到达或需生产授权，如实 UNKNOWN、不 `run_now` |

近 20 个 Actions run 的 headBranch 仅 main、段 83 功能分支与并发功能分支 `governance/rule-id-parity-main-20261230-r5`；全仓无 `on: delete` 触发面、两仓无 `.git/*.lock`、本地 `ps` 仅宿主 prewarm 与 sheetagent MCP、无其他 agent 工作会话。

## 二、缺口实证（避免臆造优化点）

初判「说明文案只是展示文本，不是数据契约，是否真的还需要一层」。用真实 154 条共享池快照逐项跑七开关同开的 CLI 实测：段 77 `_validate_independence_annotation` 只透传 7 项白名单字段并对 `counts[*].ai_ids` 做 `sorted()` 归一化，段 78/79/80/81/82/83 一律用 set/sorted 折叠，**一律不检查「状态 → 说明文案/检查提示」的机械映射与透传列表的规范有序性**。

| 篡改（真实快照衍生的标注） | 七层状态 | 桥接输出 / digest |
|---|---|---|
| `notes.layering` 换成 `mixed_independence_classes` 的合法文案 | 全部 `*_verified` | 104 键逐字不变、`digest_sha256` 不变 |
| `notes.reveal` 换成 `reveal_shape_invalid` 的合法文案 | 全部 `*_verified` | 同上 |
| `notes.outcome` 换成 `outcome_data_declared_unverified` 的合法文案 | 全部 `*_verified` | 同上 |
| `next_check_hint` 换成 `independent_subset_declared` 的合法提示 | 全部 `*_verified` | 同上 |
| `notes` 削成单键 `{'layering': 'x'}` | 全部 `*_verified` | 同上 |
| `by_independence.COPIED_REFERENCE.ai_ids` 顺序打乱 | 全部 `*_verified` | 同上（段 77 归一化静默折叠） |
| `declared_ai_ids` 顺序打乱 | 全部 `*_verified` | 仅该透传字段变化，其余逐字不变 |

**思路**：不新建平行观测器，按 `RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发，只给 `independence_bridge_section` 加第 8 个可选参数与 `build_feedback` 新关键字、CLI `--independence-narrative-parity`；复用 `compare.LAYERING_NOTES` / `REVEAL_NOTES` / `OUTCOME_NOTES` / `LAYERING_HINTS` 四个单一语义源，不新增输入通道、不新增说明文案字典。

**关键判断**：段 76 唯一入口对每个状态写入四个机械映射（`notes` 三键 + `next_check_hint`），且所有透传列表与分组 `ai_ids` 均为 `sorted()` 结果。因此「映射一致 + 规范有序」是**只接受唯一入口原样产物**的必要不变量，而非对文案内容做语义裁决；本段只判形态、不改文案、不重新生成分层结果、不产生共识证据。有序性必须从**原始** annotation 复验，用段 77 归一化结果会得到假阴性（段 83 实测中 `ann84_group_unsorted.json` 的 `bridge_same=True` 正是这个静默折叠的证据）。

## 三、困难与解决办法

| 困难 | 根因 | 办法 |
|---|---|---|
| 候选缺口担心「文案只是展示文本」不构成数据缺口 | 段 77 白名单不含 notes/hint，七层不读这些字段 | 明确限定为「唯一入口产物的机械映射完整性 + 规范有序性」形态对账；只判 `==`，不改文案、不裁决语义、不抬升证据等级 |
| 有序性判定若用 `normalized["counts"]` 会假阴性 | `_validate_independence_annotation` 已把 `counts[*].ai_ids` 赋为 `sorted(ids)` | `_narrative_shape` 从**原始** annotation 读取 `by_independence` 与三个透传列表，注释写明「不靠段 77 归一化结果掩盖顺序改写」 |
| 测试 `test_note_sources_reuse_compare` 的 `assertIs` 跨实例失败 | 测试顶层 `import multi_ai_compare_audit` 与 fb 内部 `from ci import multi_ai_compare_audit` 是两个模块实例对象 | 沿用段 79 教训：改为 `assertIs(getattr(fb, name), getattr(fb.compare, source))` 验证同模块内同一对象 + `assertEqual` 验证内容一致，不做跨实例 is 断言 |
| `test_all_eight_layers_verified` 得 `coverage_shape_invalid` | 直接调用 `independence_bridge_section` 传了逗号字符串，逗号解析只在 CLI `main` 做 | 直接调用改传 `["xiaoyi1","xiaoyi_duck"]` 容器；CLI 测试仍用逗号字符串，两条通道各自按真实语义校验 |
| `replace_all` 误伤风险（段 81 教训） | preflight 存在第三个 README 必需标记列表 | 用带 `计数席位只对账不裁决` 的唯一相邻两行作精确锚点，只命中两个权威列表；接线守卫断言 RULE 在 preflight 恰好出现 2 次 |
| 并发窗口 #377 / #378 动态四向规则 ID 对账 | 新增 RULE 若不四向登记会被并发窗口的动态校验判失败 | 新 RULE 同时写入 AGENTS 正文、启动自检正文、preflight 两个必需标记元组；不擅自合并或编辑 #373 / #374 / #377 / #378 |

## 四、实现与证据纪律

- 九态 bounded `NARRATIVE_PARITY_STATES`：`narrative_not_checked` / `narrative_shape_invalid` / `layering_note_mismatch` / `reveal_note_mismatch` / `outcome_note_mismatch` / `next_check_hint_mismatch` / `unsorted_transmitted_lists` / `unsorted_group_ai_ids` / `narrative_parity_verified`；`NARRATIVE_PARITY_NOTES` / `NARRATIVE_PARITY_HINTS` 全覆盖；`NARRATIVE_PARITY_FIELDS` 15 项输出白名单（一律 `narrative_` 前缀）。
- 单一语义源：`NARRATIVE_GROUP_CLASSES = compare.INDEPENDENCE_CLASSES`、ai_id 复用 `core.multi_ai_pool.AI_ID_RE`、窗口复用 `OUTCOME_HORIZONS`、四组字典直接引用 `compare` 常量；`_narrative_shape` 独立复验形状（notes 键集 / 文案为 str / hint 为 str / 四类别 / 列表与正则），绝不因上游已校验而省略 fail closed。
- 优先级：未提供标注 → 形状 → layering 文案 → reveal 文案 → outcome 文案 → 检查提示 → 透传列表有序性 → 分组有序性 → 规范形态成立；只记状态、不裁决、不抬升；`narrative_mismatched_fields` / `narrative_unsorted_transmitted_lists` / `narrative_unsorted_group_classes` 单列证据，不合并或求和 `agreements` / `ai_only`。
- **规范形态只对账不裁决**：`narrative_parity_verified` 不宣称独立推演、揭盲完成或收益结论成立；恒 `narrative_is_consensus_evidence=False` / `narrative_non_gate=True` / `narrative_is_gate=False`，不覆盖段 77/78/79/80/81/82/83 既有键。
- 旧契约逐字不变：不传开关时段 77/78/79/80/81/82/83 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注。

## 五、接线与验证（每段即同步）

`AGENTS.md` 规则段、启动自检接手段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表 140 → **144/144**、`.github/workflows/test-pre-layout.yml` 精确 paths 185 → **186**、`docs/deployment.md` 第十四节唯一权威接口表、`docs/blueprint.md` **§45.31**、`PROGRESS.md` 顶部第八十四段、`tests/test_multi_ai_daily_feedback_narrative_parity.py` **98 tests**、双仓自我学习档案、分支清理台账与 `/workspace/小艺选股-段84-规范形态对账优化报告.md`。

## 六、边界与挂起

未改 `core/multi_ai_pool.py` 白名单/schema、未新增 B/C 类字段、未追溯改写 154 条历史记录、未写共享池 JSONL / runtime-data、未改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；未合并 #305、未关闭或编辑其他窗口 PR、未启用新触发器、未 dispatch/rerun/cancel、不开放外部 AI 写入或身份认证、未发送真实通知。Owner 授权只代行普通代码/文档/测试 PR 合并决策，不扩张到部署或生产副作用。

挂起 UNKNOWN：U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 实际产物、provider accepted ≠ 设备送达的设备端证据、runtime-data 仓 HEAD（回读 404）；不 `run_now`，不臆造生产回执。
