# 2026-12-30｜段 81 来源声明相容对账：困难、思路与解决办法

规则：`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001`（蓝图 §45.28，PROGRESS 第八十一段）。
范围：只扩展 `ci/multi_ai_daily_feedback.py` 唯一反馈入口；纯内容、零 IO / 零网络 / 无时钟、非门禁、fail closed。

## 一、为什么做这一段的思路

按 `EVIDENCE_DRIVEN_PROGRESS_001` 第 2 条「先去重再认领」，先盘点段 77–80 已实现的四层对账：

| 已有层 | 校验对象 | 是否看 provenance |
|---|---|---|
| 段 77 桥接 | 形状 + 7 项白名单透传（`state`→`layering_state`、`reveal_state`、`outcome_state`、`provenance`、`declared_ai_ids`、`undeclared_ai_ids`、`outcome_horizons_declared`）+ 12 项恒 False 证据纪律 | 只透传，不校验语义 |
| 段 78 覆盖 | `declared_ai_ids` ↔ 本包观测 ai_id 集合 | 否 |
| 段 79 分组归属 | `by_independence_counts` 四态 ai_id 并集 ↔ 已标注集合，重复/未标注混入 | 否 |
| 段 80 字段自洽 | 从四态分组非空类别机械重算期望 `layering_state`，查揭盲/结果窗口矛盾 | 否 |

真实缺口：段 76 `_validate_layering_manifest` 只校验 `provenance ∈ PROVENANCE_CLASSES` 的**值域**，值域合法不等于**语义相容**。跨快照拼接或手工改写标注可出现「覆盖成立、归属成立、状态自洽成立，但来源声明与分组类别矛盾」，审核者孤立看 `provenance` 会把同源抽取记录标成独立推演来源，或把 `independent_inference` 声明当成已核验独立推演。

## 二、办法（不新建平行设施）

- 只给 `independence_bridge_section` 加第 5 个可选参数、`build_feedback` 加一个可选关键字、CLI 加 `--independence-provenance-parity`；不新建反馈包、共享池、调度器或身份认证入口，不改段 76 唯一语义源。
- 新增 `_independence_provenance_parity(annotation, normalized)`：独立复验形状（即使上游 `_validate_independence_annotation` 已校验也不省略 fail closed），把四态类别按「独立类别 `INDEPENDENT`/`NON_BLIND`」与「抽取类别 `UNVERIFIED`/`COPIED_REFERENCE`」互斥二分，机械划分分组 ai_id，再按固定优先级出六态之一。
- 状态优先级：形状非法 → `main_system_output_extraction` 且有独立类别 → `independent_inference` 且无独立类别 → `unknown` 且有独立类别 → 相容通过。冲突态单列 `provenance_independent_ai_ids` / `provenance_extraction_ai_ids` / `provenance_nonempty_classes`，可回读、可复核。
- 输出字段一律 `provenance_` 前缀（12 项白名单），避免与段 80 的 `nonempty_independence_classes`、段 79 的 `group_ai_ids_*` 串台；恒 `provenance_is_consensus_evidence=False` / `provenance_non_gate=True` / `provenance_is_gate=False`。
- 不传开关时段 77/78/79/80 桥接输出、旧契约、digest 源与五节 `##` 结构逐字不变，Markdown 仅在「四、证据分层与运行事实」追加一行只读标注。

## 三、遇到的困难与解决办法

| 困难 | 根因 | 解决办法 |
|---|---|---|
| 开工发现 main 从 `cb776ff` 前进到 `5e7ae7b`、分支数 59→60 | 另一 AI 窗口合并 PR #369（20 提交），新增 `EVIDENCE_DRIVEN_PROGRESS_001` 永久规则、README 通用入口、preflight **第三个**必需标记列表与治理守卫，基线整体变动 | 先 `git pull --ff-only` 刷新，重跑全量基线（1863 tests / preflight 128/128 / paths 182），逐条读懂 #369 的 diff 与新增断言后再动手；按新规则第 8/10 条做精确 HEAD 与闭环记录，冲突「保留双方」不覆盖协作者成果 |
| `replace_all` 接线误伤 README.md 标记列表 | preflight 现有三处 `"EVIDENCE_DRIVEN_PROGRESS_001",\n    ),` 结构，批量替换把段 81 的两个标记也写进并发窗口新建的 README 列表，preflight 立即 `fail 128/134` | 按实测回读把 README 列表修回只含 `EVIDENCE_DRIVEN_PROGRESS_001`，段 81 两个标记只落在 AGENTS.md 与启动自检两个权威列表（RULE 在 preflight 中出现 2 次），总数 128→132；不沿用惯性数字 |
| 测试辅助 `_valid(provenance=...)` 报 TypeError | `_valid` 把 `provenance` 放在 `**kwargs` 里又向 `_annotation` 硬编码传一次，调用方覆盖时形成同名关键字重复 | 把 `provenance` 提升为 `_valid` 的显式默认形参，调用方覆盖不再进 kwargs；7 个相关 ERROR 全绿 |
| NOTES 文案触发「不宣称已核验」负向断言 | 否定语境「不把声明当作已核验独立推演」「不代表…收益已核验」仍包含被测字面短语，断言按字面匹配 | 改为「不把声明当作独立推演证据」「不宣称独立推演、揭盲或收益结论成立」，语义不变且不出现易误读的肯定式短语；同时保留 `provenance_is_consensus_evidence=False` 等恒假键 |
| 接线数字易错 | 并发窗口使 preflight 列表从「两个」变成「三个」、paths 从 181 变 182 | 一律以实测为准：preflight 128 → **132/132**、CI paths 182 → **183**、全量 1863 → **1944 tests**；先写守卫跑红再逐项接线 |

## 四、验证与证据分层

- 先红后绿：先写 81 tests 跑出 **14 failures / 64 errors**，实现核心后只剩 8 项接线守卫红，逐项接线后全绿。
- 全量 `python3 -m unittest discover -s tests -p 'test_*.py'` **1944 tests OK**；preflight **132/132**；YAML **183** paths；`governance_manifest.py --check` **29 units / 0 errors / 2 warnings**；`unit_fact_dependency_audit.py` **32 units**。
- 真实 154 条共享池快照只读实测：三/四开关同开得 `annotation_covers_observed_ai_ids` / `group_parity_verified` / `coherence_verified` / `provenance_parity_verified`；把 `provenance` 篡改为 `independent_inference` 得 `provenance_independent_conflict`，而段 78/79/80 仍全部通过（**盲区实证**）；共享键逐字不变、digest 不变。
- 状态严格分层：沙箱测试 / 静态只读观测 / 精确 HEAD CI / Owner 授权合并 / 资料权威回写 / 部署与调度 / 自然运行 / 生产验收互不冒充；`provenance_parity_verified` 不代表独立推演、揭盲完成或收益结论成立。

## 五、边界与挂起

未改 `core/multi_ai_pool.py` 白名单/schema、未新增 B/C 类字段、未追溯改写 154 条历史记录、未写共享池 JSONL / runtime-data、未改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；未合并 #305、未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 写入或身份认证、未发送真实通知。

挂起 UNKNOWN：U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 实际产物、provider accepted ≠ 设备送达的设备端证据；不 `run_now`，不臆造生产回执。
