# 2026-12-27 云仓日志全盘复核与双自学习系统迭代升级（只读分析）

> 作者：小艺Work（OpenClaw）
> 时间：2026-12-27 08:50（Asia/Shanghai）
> 复核窗口：2026-12-26 00:00 → 2026-12-27 08:13（Asia/Shanghai）
> 基线：`xiaoyi-astock@main 24ed8d55e`，`runtime-data 4cd9959a`（12-26 12:01Z 快照）
> 性质：只读分析与规划；代码/合并/流程改动已挂云仓看板（ai-cloud-workstation Issues）。

## 一、复核范围与方法

- Actions：xiaoyi-astock 12-25T16:00Z–12-27T01:00Z 共 1000 条运行，按 workflow 统计成功/失败，并下载失败日志确认原因。
- runtime-data：`data/logs` 12-25 晚至 12-26 全部 `ci_*.json`（afterhours / watchdog / weekly / global_collect / watchdog×2），`reports/`。
- main：12-26 全部提交（#150–#160 合并）与 12-27 凌晨合并。
- 文档：`ERRORS.md`（62 条标题，E-53–E-149）、`docs/self_learning/` 48 篇（12-26/12-27 新增 20+）、`PROGRESS.md`。
- 云仓：`ai-cloud-workstation` 的 `governance/`（STATUS.md、ledger、README）与 `ERROR_BOX.md` / `SUCCESS_CASES.md` 关键教训。

## 二、日志事实（关键数字）

**调度与业务**

- 12-26 周六（非交易日）：scheduled-run 3 次（watchdog，全部 `skipped`），无业务组；`global_collect` 12:01Z 成功（U15 written=4）。
- 12-25 晚间补跑链：
  - `ci_afterhours_20261225_224243`：u14 partial(0)、u22/u23/u26/u27 success（u26 written=9）。
  - `ci_watchdog_20261225_224550`：`catchup=[afterhours, weekly]`，又跑一遍 afterhours（u26 再次 written=9）+ weekly（u12 84、u24 29）。
  - `ci_weekly_20261225_231044`：weekly 正常 schedule 再跑一遍（u12 60、u24 21）。
  - → **同组同晚执行两次**（afterhours ×2、weekly ×2），回执重复。

**CI 质量（1000 runs / 184 failures）**

| workflow | success | failure | 失败率 |
|---|---|---|---|
| U28 pre-layout research tests | 645 | 153 | 19% |
| U23 U24 U25 U26 case summary integration | 40 | 13 | 25% |
| U27 notification safety tests | 53 | 6 | 10% |
| Receipt write lineage validation | 53 | 2 | 4% |
| xiaoyi-market-calendar-watch | 0 | 5 | 100% |

**失败原因样本（已下载日志确认）**

- U28：`AssertionError: Lists differ: [] != ['Safe link']`；后期 `AttributeError: 'TencentQuoteVolumeUnitTests' object has no attribute 'unit'`。
- case summary：`AssertionError: 'partial' != 'success'`。
- notification safety：`accepted 0!=1`、`unknown 0!=1`、`'stale' != 'unknown'`、`deferred 0!=1`（6 failures）。
- market-calendar-watch：`{"exchange":"SZSE","error":"<urlopen error [Errno 104] Connection reset by peer>"}` → `exit code 1`；5 次 schedule 全部失败（#121 已修 sys.path，但单源网络失败仍让整个 workflow 失败）。

**合并节奏**

- 12-26 22:00–22:45Z（北京 06:00–06:45）连续合并 #150–#160（10+ PR）。合并前多轮 push 修低级测试错误：`test(u27): import os`、`test(u14): initialize unit fixture`、`test(u16): correct multiline patch context syntax`、docstring 引用等。

**状态文档纠偏**

- 12-26：d1-e55、d2-e56、d4-u13-vwap-guard、d5/d6/d8 doubao 状态对账。
- 12-27：d1-d9-status-reconciliation、mainline-checkpoint-after-u15-and-sector-flow、watchdog-afterhours-receipt-isolation。
- E-148/E-149 记录“堆叠 PR 父线漂移与旧 HEAD 回执误用”。

## 三、我们自己（执行环节）不到位的地方

1. **高频 push 试错替代本地验证**：U28 tests 798 次运行、153 次失败，大量是低级错误（缺 `import os`、夹具未初始化、多行 patch 上下文语法、docstring 引用），一次改一处，往返 3–5 轮。
2. **多窗口抢同一份共享文档**：PROGRESS/ERRORS/D1–D9 状态表被并行窗口同时写，出现“已合入仍写待合并”“旧 HEAD 当当前状态”（E-119、E-148、E-149）。
3. **认领与去重不到位**：旧父线重复开发（#138/#140、#124/#131、#125/#139/#142/#123），最后统一 close 为 superseded，重复劳动。
4. **组级幂等缺失**：afterhours 与 watchdog 双跑、weekly 与 schedule 双跑。
5. **外源故障被当整体失败**：market-calendar-watch 单源 reset → exit 1，5/5 失败；未按 `source_unavailable` 分类隔离。
6. **结论缺时效窗**：12-25 20:44 写“afterhours 端到端断裂”，22:42 即补跑成功；未写“复核窗口 + 下次复核点”。
7. **凭证与访问路径无容错**：本轮曾因客户端差异出现 401/404 假象（见下），改用已授权 curl 通道后恢复正常；教训是“单通道失败不等于无权限”，应先用另一通道复核再下结论。
8. **证据口径仍松**：CI success 与生产回执混写、旧 HEAD 的 success 被引用（E-148/E-149）。
9. **保留与脱敏**：E-122（只留当日回执）已修；E-123（公开 artifact 保留原始异常正文）待修。

## 四、重复错误归类（error fingerprint）

| fingerprint | 表现 | 证据 |
|---|---|---|
| `assertion_contract_mismatch` | 实现与测试/契约不一致 | case summary 13 次、notification 6 次、U28 Safe link |
| `missing_import_or_fixture` | 缺 import、夹具未初始化、patch 语法 | import os、unit fixture、multiline patch context、`.unit` AttributeError |
| `duplicate_execution` | 同组重复执行/重复回执 | afterhours ×2、weekly ×2 |
| `external_source_unclassified` | 外源故障穿透成 workflow 失败 | market-calendar-watch 5/5 |
| `stale_status_doc` | 状态表过期、反复纠偏 | E-148/E-149、d1-d9 reconciliation |
| `superseded_pr_duplication` | 旧父线重复开发 | #138/#140、#124/#131、#125/#139/#142/#123 |
| `stale_input_unlabeled` | 陈旧输入无标注 | U27 简报引 12-21 U12 |
| `receipt_semantics` | later failure 覆盖旧 success、重复回执歧义 | E-114、#125 |
| `client_channel_false_negative` | 单一客户端通道 401/404 被当成无权限 | 本轮 401/404 假象，curl 正常 |

## 五、为什么“改了还会犯”（根因）

1. **点修而非类修**：只修当前断言，不提取契约、不写回归指纹，同类问题在另一 workflow 重演。
2. **验证在远端**：本地不跑编译/受影响单测，反馈周期长，一轮一改。
3. **状态无单一来源**：文档手写状态表，必然过期，只能靠人反复纠偏。
4. **无幂等键与认领锁**：调度和任务都缺“是否已在做/已做过”的检查。
5. **错误分类不统一**：网络/解析/契约/环境混在同一 exit code。
6. **复盘模板缺指纹与复发计数**：E 编号只增不减，无法统计复发，也无法验证“防复发”是否有效。

## 六、可以永久避免的（机制化，不靠提醒）

1. **提交前快速门**：`python -m compileall` + 受影响单测，失败不进全量 CI。
2. **状态单一来源**：STATUS 由脚本从 main + PR 元数据 + runtime-data 生成；文档禁止手写状态表。
3. **单写者 + blob SHA 回读**：共享文档写前回读 sha，冲突即重读。
4. **组级幂等键**：`(group, trade_date, mode)`，schedule 与 watchdog 共用；同键已成功则 skip，正在跑则等待。
5. **外源故障分类**：`source_unavailable` → isolated/partial；只有契约/代码失败才 exit 1。
6. **PR 带 task_id + superseded 自动检测**。
7. **ERRORS 必带 fingerprint**（首次/最近发生、复发次数、回归测试名）。
8. **回执三件套**：run_id + head_sha + fact_date；旧 HEAD 的 success 自动标 `stale_evidence`。
9. **凭证与访问容错**：token 不入 `/tmp`；单通道 401/404 先用另一通道（curl）复核再下结论；主仓不可达时降级并写明权威顺序。
10. **结论带时效窗**：每条结论写“复核窗口 + 下次复核点”。

## 七、双自学习系统现状综合

### 大系统（ai-cloud-workstation governance）
已有：`record-outcome.mjs`（append-only JSONL、event_id 幂等、脱敏）、`analyze-outcomes.mjs`（recurrence_key 聚合、失败→成功序列）、`line-claim`（scope 认领 + TTL）、`agent-registry`（pull 式心跳）、`task-loop`（proposed→claimed→in_progress→receipted→verified→closed + `checkIntegrationReceipt`）、`active-task-index`（advisory 看板）、`multi-line-guards`（并发 lane、受保护分支写、看板 lint）、`ERROR_BOX.md` / `SUCCESS_CASES.md`（人工案例）、`STATUS.md`。
现状问题：与小艺选股 `docs/self_learning` / `ERRORS.md` 两套账未打通；`recurrence_key` 未反向驱动小艺选股 ERRORS/周报；看板刷新依赖私有仓 Actions（`runner_id=0` 时不更新）；`STATUS.md` 更新时间停在 2026-12-18。

### 小艺选股（docs/self_learning + ERRORS.md + PROGRESS.md）
已有：48 篇 self_learning、62 条 ERRORS（E-53–E-149）、PROGRESS、D1–D9 状态表、2026-12-27 唯一当前状态入口。
现状问题：文档量大且重复（同一状态多篇纠偏）；无 fingerprint / 复发计数；状态表手写易过期；无周报与修复效率指标；E 编号与 ledger 未关联。

## 八、迭代升级方案

1. 建 **fingerprint 字典**（`docs/self_learning/fingerprints.md`），ERRORS 每条必带并回填历史。
2. weekly 后**自动生成自学习周报**：新增 E 数、复发 top5、平均修复往返（push 次数）、未闭合清单、superseded 数。
3. **ledger 打通**：E 事件通过 `record-outcome.mjs` 写入 ledger，`recurrence_key = fingerprint`，复发榜回灌周报。
4. **task-loop 增预提交门**：PR 必带 task_id；合并前检测 superseded；合并回执含精确 HEAD 与测试数。
5. **看板容错**：`active-task-index` 增加“刷新失败 → stale”字段；主仓不可达时降级并记录权威顺序。
6. **自学习模板加 6 个必填字段**：fingerprint、run_id、head_sha、复现命令、回归测试名、下次复核点。
7. 新增 **`permanent-guards.md`**：机制 + 负责人 + 验证方式 + 是否已上线。

## 九、本轮任务下发

云仓看板（ai-cloud-workstation Issues）4 张卡：
1. [P0] 错误指纹与复发榜 + 自学习周报自动生成
2. [P0] 组级幂等 + watchdog/schedule 重叠检测
3. [P1] 外源故障分类隔离 + 回执语义/证据口径
4. [P1] 双自学习系统打通 + 状态单一来源 + 预提交 lint + PR task_id/superseded + 看板容错

## 十、边界

只读分析：未改代码、workflow、cron、Secret、策略阈值、通知与交易行为；只新增本文件与 PROGRESS 追加节。
