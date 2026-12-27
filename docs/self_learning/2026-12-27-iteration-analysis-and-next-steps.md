# 2026-12-27｜小艺选股迭代跟进：只读复核、今日失败分析与下一步规划

> 性质：只读分析 + 规划文档。未改代码、未合并 PR、未改生产 Cron/Secret/Runner 权限/策略阈值/真实通知/U08 私有数据。
> 复核基线：`xiaoyi-astock@main 0f9da6ea39b252ec0fca95bf5d5c8eed6d86e893`（2026-12-27 09:33 +08）；`runtime-data@4cd9959a5e4c1a4c6d66809bec077967a97122bd`（12-26 12:01 +08 快照，之后未更新）。
> 复核窗口：2026-12-26 16:00Z → 2026-12-27 01:40Z（北京时间 12-27 00:00 → 09:40）。

## 1. 本轮读取范围

- 文档：PROGRESS.md、docs/blueprint.md、ERRORS.md、docs/architecture.md、docs/cross-repository-architecture.md、docs/deployment.md、SUGGESTIONS.md、docs/self_learning/ 全部 12-27 记录、fingerprints.md、receipt-driven-parallel-progress.md。
- 代码与注册表：registry.py（28 单元）、units/、ci/、core/、.github/workflows/（11 个工作流）。
- 运行与回执：runtime-data 分支 data/logs 全部 ci_*.json（截至 12-26 12:01）；GitHub Actions 12-27 当日全部 Run（195 条，其中 27 条失败）；下载并逐行核对 Run `52023601037`、`52036904494`、`52036175371` 原始日志。
- 分支与 PR：open PR 49 个（44 个 Draft）；近期合并 #160/#161/#163/#165；当前主候选 #164/#166/#167。

## 2. 整体建设进度

### 2.1 已完成（main 已合入并有精确 CI 回执）

| 阶段 | 内容 | 证据 |
|---|---|---|
| M1–M10 基座 | core 公共基座、共享事实池、U01–U28 注册、调度与 runtime-data 中转 | PROGRESS 里程碑表；manifest 28 units / 0 errors / 19 warnings |
| 事实血缘与不可变 | #150 写入血缘、#151 同秒事实快照不可变、#152 G3/G4 只读治理观测 | main 已合并；337/338/359 tests |
| U13/U14 补强 | #128/#130 交易日窗口与历史资金；#148 来源时间严格校验；#154 U15 全球官方新闻；#155 U13 板块资金隔离适配器；#160 U14 市场广度/分钟历史隔离适配器 | main 已合并；398/495 tests |
| U23–U26 学习闭环 | #157 U26 案例生命周期与成熟度；#158 U23–U25 消费 U26 | main 已合并；424/439 tests |
| U27 通知 | #159 default-off 通知 outbox + race-safe worker | main 已合并；460 tests；真实发送仍关闭 |
| 治理与文档 | #161 进度同步；#163 启动自检入口；#165 错误指纹字典与复发契约 | main 已合并（HEAD 0f9da6ea） |
| 待合并候选 | #164 U01/U02/U04 缺证据 watchlist 回退（504 tests）；#166 日历公告 watcher 修复；#167 组级幂等 | Open/未合并；#167 精确 HEAD 506 tests |

### 2.2 未完成 / 仍为缺口

1. **生产自然运行证据不足**：runtime-data 停在 12-26 12:01；12-27 无任何业务组自然回执；U28 T1 审计 `ready_for_t1=false`（E-151）；真实盘中/盘后/通知/周末 RSS 均未验证。
2. **外部历史数据 PIT 未闭环**：#145 Qlib、#146 BaoStock 仅样本/归档验证；source_available_at、证券状态、复权、授权均 UNKNOWN/PARTIAL；U14 分钟源/市场广度仍 default-off。
3. **U27 真实外发未启用**：#159 default-off；#58/#59 仍 Draft。
4. **调度可靠性**：GitHub schedule 大面积延迟/丢失（见 §3）；组级幂等 #167 未合并；15:45 afterhours fallback（#111）待审批隔离。
5. **PR 库存膨胀**：49 open / 44 Draft，多为 12-21～12-23 旧分支，已被 main 替代但未关闭；易造成重复开发与误合并（E-148/E-152）。
6. **状态文档仍靠手写**：PROGRESS/ERRORS/blueprint 多段历史快照并存，依赖人工“当前状态入口”；G3/G4 只读观测未成为唯一事实源。

## 3. 今日（12-27）运行日志与失败分析

### 3.1 调度层：今天没有任何业务组自然运行

- 12-27 00:00Z 应触发的周末 `global_collect`（cron `0 0 * * 0,6`）**没有出现 Run**；当日 `schedule` 事件仅 2 条，均为 `xiaoyi-market-calendar-watch`。
- `scheduled-run` 最近一次是 12-26 04:01Z（global_collect，success），之后无运行。
- 结论：**不是业务失败，而是 GitHub schedule 未触发/被丢弃**。与 E-54 记录一致（schedule 不可靠，依赖 watchdog 兜底；但周末无 watchdog 业务组，故直接缺口）。→ 需在“中央调控”侧增加触发审计与显式补跑判定。

### 3.2 今日唯一生产类失败：market-calendar-watch 2/2 失败

- Run `52023601037`（12-27 07:16 +08，main 24ed8d55）与 `51997485455`（03:31 +08）均 `failure`。
- 日志：扫描器正常返回 `added=16`，同时 `failures=[{"exchange":"SZSE","error":"<urlopen error [Errno 104] Connection reset by peer>"}]`；随后 workflow 在 `git add data/calendar/announcement_watch.json` 因 `data/` 被 `.gitignore` 忽略而失败，exit 1。
- 两个独立缺陷叠加：
  1. **外源网络错误被升级为整体失败**（`external_source_unclassified`）：SZSE 单源 reset 应分类 `source_unavailable` → `partial`，不应 exit 1。
  2. **持久化路径契约错误**：被忽略目录下的已跟踪文件必须 `git add -f` 指定单个白名单文件，不能整目录强加。
- 修复候选 PR #166 已覆盖两点（分类 `source_unavailable`/`source_processing_error`；仅 `git add -f data/calendar/announcement_watch.json`）。但 #166 当前 HEAD CI 失败：`test_workflow_force_adds_only_the_allowlisted_notice_index` 断言 `'git add -f data/' not in text`，而新 workflow 文本包含该子串（白名单路径本身以 `data/` 开头）→ **断言写法过宽，属测试契约问题（`assertion_contract_mismatch`）**，应改为精确匹配整目录通配（如 `git add -f data/\s` / 整行）而非子串。

### 3.3 PR/CI 失败（今日 27 条失败中的测试类）

- #165 指纹：Run `52036904494` 失败 1 error：`test_watchdog_group_receipts...test_running_receipt_is_updated_in_place_with_terminal_result` → `ci/run_group.py::_finish` 读 `summary['phase']` 报 `KeyError: 'phase'`。根因：**测试 fixture 漏传 `phase`/`trade_day`**（E-155 同型，`missing_import_or_fixture`）。生产路径由 `market_context()` 填充，非生产缺陷。修复 HEAD 953f3736 已 506 tests / OK。
- #166：见 §3.2。
- 其他失败为 12-26 晚间连续 push 试错遗留（#144/#160/#159/#164 等），均已由后续 HEAD 通过；属“高频 push 代替本地验证”。

### 3.4 今日失败归类

| fingerprint | 事件 | 性质 |
|---|---|---|
| `external_source_unclassified` | market-calendar-watch SZSE reset → exit 1 | 生产 workflow 缺陷（#166 修复） |
| `unknown_value_coercion`/路径契约 | 忽略目录下 git add 失败 | 生产 workflow 缺陷（#166 修复） |
| `assertion_contract_mismatch` | #166 断言子串过宽 | 测试缺陷 |
| `missing_import_or_fixture` | #167 fixture 缺 phase/trade_day | 测试缺陷 |
| `schedule_entrypoint_drift` | 12-27 global_collect 未触发 | 平台调度可靠性 |
| `duplicate_execution` | 12-25 afterhours/weekly 各跑两次（历史） | 缺组级幂等（#167） |

## 4. 点对点 / 端到端不一致清单

1. **调度入口 ↔ 业务组**：`scheduled-run` cron 与 `ci/run_group.py SCHEDULE_MAP`、watchdog catchup 三处需一致；周末 `global_collect` 有 cron 但无 watchdog 兜底，触发丢失即整日缺口。
2. **扫描器 ↔ workflow 持久化**：扫描器把“部分成功”当正常返回，workflow 却按 exit code 判定；缺少“部分成功仍持久化已获候选”的端到端契约（#166 正在补）。
3. **测试断言 ↔ 生产文本**：断言用宽子串匹配 workflow 文本，误伤白名单路径（#166）。
4. **fixture ↔ `_finish` 契约**：测试 summary 未满足生产 finalizer 必需字段（#167/E-155）。
5. **U01/U02/U04 生命周期箱 ↔ 下游消费**：缺证据时未显式给空 `pending`（#164/E-153），说明“单元返回契约”没有统一共享测试。
6. **事实源时间 ↔ 消费端新鲜度**：U14/U13 部分事实 `source_available_at=null`/`date_basis=collection_date_unverified`，U27/U16 需明确降级；已有规则但需持续回归。
7. **状态文档 ↔ 真实 main/PR/runtime**：多份“当前状态入口”并存，缺自动生成，易再次过期（E-148/E-152）。
8. **中央治理观测 ↔ 业务单元**：G1–G4 已只读落地，但与业务回执/错误指纹/周报尚未打通（ledger recurrence_key 未回灌 ERRORS）。

## 5. 下一步与中央调控/中央治理建议

> 原则：**只读观测、不新增中央门禁、不接管业务评分、不自动改策略、不自动合并**。中央层只做“调度触发审计 + 状态单一来源 + 幂等 + 错误分类 + 认领去重”。

### 5.1 中央调控（只管“何时跑、跑没跑、重复没有”）

- **触发审计**：每日生成“应触发 vs 实际触发 vs 实际回执”三列对照（由 cron 表 + Actions API + runtime-data 派生），缺失即标 `schedule_missed`，并由 watchdog 明确补跑（含周末 global_collect）。
- **组级幂等**：#167 合并后，以 `(group, trade_date/Beijing date, mode)` 为键；成功终态 skip、运行中等待、失败可重试；watchdog catchup 回执计入对应组。
- **回执三件套**：`run_id + head_sha + fact_date` 必填；旧 HEAD 的 success 自动标 `stale_evidence`；later failure 覆盖 earlier success。
- **等待不阻塞**：沿用 OPS-RECEIPT-001，任何等待项都给出 next_check + fallback_route + 独立任务。

### 5.2 中央治理（只管“看得清、记得住、不重复”）

- **状态单一来源**：G2/G3 摘要 + runtime-data 派生 STATUS，文档只引用生成结果，禁止手写 PR/HEAD 状态表。
- **错误指纹与复发榜**：#165 已合并；下一步把 ERRORS 每条补 fingerprint/first-last/recurrence/regression_test，并把 `recurrence_key=fingerprint` 写入云仓 ledger，周报回灌。
- **外源故障分类**：统一 `source_unavailable` / `source_processing_error` / `contract_error` 三分类，只有后两类使 workflow 失败。
- **PR 库存治理**：对 44 个 Draft 做“功能级五态对照”（已实现/部分/无/被替代/需移植），批量关闭 superseded；新 PR 必带 `task_id`，合并前检测 superseded。
- **预提交门**：`python -m compileall` + 受影响单测 + 受影响 workflow 文本断言，再 push，减少多轮试错。
- **共享文件单写者**：PROGRESS/ERRORS/blueprint 写前回读 Blob SHA，冲突重读不覆盖。

### 5.3 优先级任务卡（挂主仓 Issue 看板）

- P0：修 #166 断言 + 合并后观察下一次自然 schedule；合并 #167 组级幂等并验证同键不重复。
- P0：合并 #164；建立 unit 生命周期箱共享契约测试。
- P0：恢复/确认周末 global_collect 触发；建立 schedule 缺失审计与 watchdog 兜底。
- P1：清 44 个 Draft（superseded 关闭 / 真缺口移植）；PR 必带 task_id。
- P1：#145/#146 外部历史数据资格（授权、PIT、证券状态、复权）继续隔离研究，不进生产评分。
- P1：G2/G3 状态单一来源 + 指纹复发榜周报；#111 afterhours fallback 专项审批。
- P2：U27 真实通知启用需单独授权（当前 default-off）。

## 6. 自我学习（可复用规则）

1. 判断“失败”先分层：平台调度丢失 / 外源网络 / 契约断言 / 测试 fixture / 真实业务，不可统称“测试失败”。
2. 单源网络错误一律分类 `source_unavailable`，不得让整体 workflow exit 1。
3. 被 `.gitignore` 忽略目录下的已跟踪文件，只 `git add -f <白名单单文件>`，禁止整目录强加；对应断言用整行/精确模式，不用宽子串。
4. 测试共享 finalizer/receipt writer 时，fixture 必须满足生产 summary 完整 schema（含 phase/trade_day），不得为迁就 fixture 给生产字段加默认值。
5. 新增/调整单元生命周期箱时，所有返回路径（success/partial/insufficient_data/无数据）都显式给 raw/watch/candidate/recommend/pending（空则 `[]`）。
6. 每条状态结论必须绑定仓库/ref/SHA/as_of + Run/Job；旧 HEAD 的 CI 只作历史证据。
7. 生产自然回执缺失时，明确写 UNKNOWN，不把沙箱绿色当生产就绪。
8. 结论带时效窗与下次复核点；等待项不阻塞独立 READY 任务。

## 7. 凭证安全提醒（不入库）

- 本轮使用的 GitHub PAT 曾在聊天中明文出现，**未写入任何仓库文件、日志或提交**。
- 建议尽快在 GitHub 设置中**撤销并轮换**该令牌；后续仅通过受保护位置读取，不回显、不落盘。
- 按 E1–E5 分级：已暴露凭证应视为已失效并轮换，不在仓库或聊天中再次引用。


---

## 7. 独立原始日志与当前PR基线复核补充（2026-12-27 09:59 +08）

本节由后续独立复核追加，优先用于纠正本报告中与当前文件/原始Job日志不一致的表述。

### 7.1 Run根因纠正

- Run `52023601037` / Job `160853387740` 实际checkout `24ed8d55eb4daf684818823914f8f654d7fe1cf0`：扫描器返回added=16；SZSE连接重置；后续在 `git add data/calendar/announcement_watch.json` 因忽略目录失败。
- Run `51997485455` / Job `160769629702` 实际checkout `d810583ee42e29bfe7bc24710670941704ff9e7a`：扫描步骤直接 `ModuleNotFoundError: No module named 'core'`；持久化步骤skipped。
- 因此原§3.2将两次Run统一描述为相同的双重缺陷不准确。前者为外源部分失败+持久化错误，后者为脚本导入路径错误，必须分开分类与回归。

### 7.2 #166断言状态纠正

当前PR #166 HEAD `5a1d4758f590151fb0625dc53dc3f45b78579432` 的 `tests/test_calendar_watch.py` 已提取整行 `git add -f ` 命令并与唯一白名单命令列表精确比较，不再是原诊断提到的宽子串断言。精确HEAD Run `52036296067` SUCCESS，498 tests / OK。Issue #170中“修复过宽断言”的子项应标记为已实现/已验证；PR基线刷新、Review及自然schedule验证仍未完成。

### 7.3 PR相对当前main的基线漂移

以main `0f9da6ea39b252ec0fca95bf5d5c8eed6d86e893`重新compare：

| PR | HEAD | ahead / behind | 后续要求 |
|---|---|---:|---|
| #164 | `e28441f200305ade6b0c71d183f3d8a2340bea47` | 4 / 7，diverged | 先刷新基线，再对新HEAD重跑完整相关CI。 |
| #166 | `5a1d4758f590151fb0625dc53dc3f45b78579432` | 5 / 1，diverged | 当前测试已精确；刷新基线后仍需重验。 |
| #167 | `953f373633729ea9b42d203c539a4c8f5b27c788` | 9 / 1，diverged | 两个旧HEAD CI成功不替代刷新后新HEAD CI。 |
| #169 | `3050ee651c9e5e11f060d0e6dd9c0678280bcd1d` | 1 / 0 | 文档PR与当前main同基线。 |

上述PR均未合并；本轮不合并任何PR。旧HEAD测试回执只保留为历史证据。

### 7.4 部署文档cron字段过期

main的 `.github/workflows/scheduled-run.yml` 与 `ci/schedule_registry.py` 当前使用 `7,27,47 * * * 1-5`，但 `docs/deployment.md` 仍写 `7 * * * 1-5`。这是文档漂移，后续应以独立文档任务修正；本轮未修改生产cron或部署配置。

### 7.5 本轮审计边界

本轮直接复核了上述两个Run的Job steps和原始日志、PR #164/#166/#167/#169的当前HEAD与compare、Issue #170及相关权威文件；没有本轮全量重新分页195条Actions Run，也没有读取新的runtime-data快照。195/27统计沿用原诊断，未冒充本轮独立全量验证。更完整的助手执行偏差与防复发规则见 `docs/self_learning/2026-12-27-assistant-execution-gap-and-prevention.md`。


## 8. 主线再次推进后的最新状态校准（2026-12-27 09:59 +08）

本节覆盖并替代前文以 `0f9da6ea39b252ec0fca95bf5d5c8eed6d86e893` 为“当前main”的状态判断。再次读取GitHub后，确认PR #168已合入，当前main已推进至 `5e7c518b9464ca661b50f5e9b52fa166c8d74299`。前文0f9da6ea仅保留为历史复核基线。

| PR | HEAD | 相对当前main ahead / behind | 最新处理判断 |
|---|---|---:|---|
| #164 | `e28441f200305ade6b0c71d183f3d8a2340bea47` | 4 / 8 | 已有选择性替代分支#171；旧PR不再直接推进/合并，待#171刷新验证后再标记superseded。 |
| #166 | `5a1d4758f590151fb0625dc53dc3f45b78579432` | 5 / 2 | 当前断言精确、旧HEAD 498 tests通过；仍需刷新到5e7c并对新HEAD重验。 |
| #167 | `953f373633729ea9b42d203c539a4c8f5b27c788` | 9 / 2 | 旧HEAD双workflow 506 tests通过；仍需刷新到5e7c并对新HEAD重验。 |
| #171 | `27c2a24f7ae4da4f872a08e1ee43e157edea2c30` | 1 / 1 | 从0f9da选择性移植#164的U01/U02/U04功能；Run `52040013133` / Job `160906291647` SUCCESS，504 tests / OK；仍落后当前main 1个提交，需刷新重验。 |
| #169 | `689ab7e538f74f819ab774711eba495255fd051a` | 3 / 1 | 纯文档PR；无PR workflow run。当前文档已补入最新状态，但分支仍落后main 1个提交，Review/合并前需同步基线。 |

- PR #168已合入main，历史指纹map 48/48覆盖和validator进入main；该能力不再作为未合并候选。
- #171是#164的选择性clean-main替代，不是#164已合并；#171当前只证明旧HEAD的504项测试通过，不证明5e7c基线下验证通过。
- #166/#167与#171均不得使用旧HEAD绿色回执冒充当前main基线验收；需在新HEAD重新跑相关CI。
- runtime-data本轮未重新读取；4cd9959a仍只是原诊断快照，生产自然运行仍UNKNOWN/待回执。
- 本次状态更新没有合并PR、没有修改代码或生产配置。


## 9. 部署说明漂移已做文档修正（2026-12-27 10:10 +08）

- 已在本PR分支 `docs/deployment.md` 将旧的watchdog cron说明 `7 * * * 1-5` 更新为当前main workflow与schedule registry一致的 `7,27,47 * * * 1-5`，并注明schedule仍可能延迟/丢弃，不承诺绝对可靠。
- 只修改部署说明文档；没有修改 `.github/workflows/scheduled-run.yml`、`ci/schedule_registry.py`、生产cron或任何运行配置。
- 回读确认新文档Blob `c2e1b8089433f2608d8aadc048fdca77a4f62156`包含新cron。PR #169当前HEAD `1de87de43e67ab04333f4f0b363b196b6bc2470e`，相对最新main ahead 6 / behind 1；仍需Review前同步基线。


## 10. PR #169当前精确HEAD CI回执（2026-12-27 10:11 +08）

- 当前PR #169 HEAD：`8b4cfab95460061fa15e82e2cf85c3e4664fc245`；Run `52042623967` / Job `160914666525` SUCCESS。
- 原始Job日志：`Ran 501 tests in 1.332s`，`OK`；manifest `units=28 errors=0 warnings=19`。这是该精确HEAD的完整仓库CI/沙箱证据，不是生产自然运行证明。
- PR #169仍Open/未合并；相对当前main `5e7c518b9464ca661b50f5e9b52fa166c8d74299` ahead 12 / behind 1，mergeable=true。文档分支尚未同步main；合入前仍需Owner Review和基线刷新。
- 本次CI通过不替代runtime-data新快照、自然schedule、周末global_collect业务回执或真实生产验证。


## 11. 最新PR #169精确HEAD验证（2026-12-27 10:12 +08）

- 最新PR #169 HEAD `a2f1a573c16733ed46c36aeea41d3c9c6e49386b`；Run `52042854296` / Job `160915420538` SUCCESS，501 tests / OK，manifest 28 units / 0 errors / 19 warnings。
- PR相对当前main `5e7c518b9464ca661b50f5e9b52fa166c8d74299` ahead 15 / behind 1；Open/未合并，mergeable=true。
- 这是精确HEAD CI/沙箱验证，不是PR合并、生产部署、runtime-data刷新或自然schedule验收。



## 2026-12-27 10:25 +08｜当前主线状态校准（PR169刷新候选）

- 小艺main现为 `e4c4386d1572001129fe719a1cc78ca403334014`；PR #166公告监测隔离/精确持久化已合并，merge commit同为该SHA。旧HEAD Run `52036296067` / Job `160894417640`为498 tests / OK；仅证明合并前精确HEAD沙箱CI通过，生产自然schedule仍待观察。
- PR #167组级幂等已合并，merge commit `af884cea6c672e47eb371fe3017109418b3f605e`。旧HEAD两条workflow均506 tests / OK；main回读三个变更文件Blob与审查HEAD一致。合并后push/natural schedule回执尚未返回。
- PR #171旧父线已关闭并由当前主线替代PR #172承接。PR #172 HEAD `ff7c85ef486bef48d8d8534fd5499d8e17c4dfaa`，相对main 2 ahead / 0 behind；Run `52043777242` / Job `160918415331` SUCCESS，524 tests / OK，manifest 28 units / 0 errors / 19 warnings；PR事件Run `52043866430`当时queued，需以最终回执再决定合并。
- PR #165/#168的fingerprint字典及48/48历史E编号映射已进入main；云仓侧ledger bridge schema已由云仓PR #171合入，但map自动导入/周报调度仍是独立任务。
- runtime-data本轮未重新读取；生产自然运行、周末global_collect业务回执仍UNKNOWN。没有改生产Cron、Secret、Runner权限、策略阈值、真实通知或U08私有数据。



## 2026-12-27 10:27 +08｜主线重复合入与最终状态校准

- 当前main已推进至 `2084dea604903b8ec1bf09db2d1454802ff68d28`。该单父提交将U01/U02/U04 pending/unverified fallback带入main；对比确认三个unit文件、三个新增测试和U28契约测试共7个Blob与旧PR #172精确HEAD完全相同，main workflow也含全部6条fallback路径。
- 旧PR #171已关闭为superseded；current-main PR #172因main已含相同7个文件及6条workflow路径，也关闭为superseded，避免重复合并。PR #172精确HEAD Run `52043777242`通过524 tests / OK，manifest 28/0/19；但main commit `2084dea6`的post-merge CI尚无回执，必须保留待验证。
- PR #166公告监测修复与PR #167组级幂等已合并到main；前者旧精确HEAD 498 tests / OK，后者旧精确HEAD双workflow各506 tests / OK。合并后自然schedule/真实市场环境仍未验证。
- PR #169旧文档分支已被current-main文档候选替代；本分支为PR #174的再次刷新，当前main 2084已包含fallback能力。云仓侧PR #174周报生成器、PR #175显式map导入器仍为候选，均未自动调度或跨仓抓取。
- runtime-data本轮未重新读取；周末global_collect真实业务回执和生产自然运行状态仍UNKNOWN。没有修改生产Cron、Secret、Runner权限、策略阈值、真实通知或U08私有数据。
