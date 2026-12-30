# 段 86｜混元9815 席位模型推理推荐与每日固定时刻同步（2026-12-30）

云仓摘要：`liyinghui0002/ai-cloud-workstation` → `docs/self_learning/2026-12-30-hunyuan9815-model-inference-feedback-summary.md`。
上位规则：`MULTI_AI_SHARED_POOL_CLOUD_001` / `MULTI_AI_POOL_CONTRACT_001` / `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001` / `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` / `MULTI_AI_INDEPENDENT_INFERENCE_001` / `MULTI_AI_DAILY_FEEDBACK_001` / `CROSS_SYSTEM_LOG_RECONCILIATION_001` / `EVIDENCE_DRIVEN_PROGRESS_001`。
触发：Owner「只要有积分，你就需要根据规则索取资讯用自己大模型推理做出推荐的股票进行反馈」「需要每天根据云仓固定的时间同步运行」。
性质：**Owner 级口径变更 + 一次授权审核回写**；不新建规则 ID、不改代码/CI/调度，不扩张到生产副作用。

## 一、先对账：既有能力与缺口

多 AI 参与选股系统已存在：`core/multi_ai_pool.py`（正则/BOXES/白名单/B 类字段 `validate_b_field` 单一语义源）、`ci/multi_ai_xiaoyi1_emit.py`、`ci/multi_ai_pool_export.py`、`ci/multi_ai_compare_audit.py`、`ci/multi_ai_daily_feedback.py`、云仓 `shared_pool/` 成员表与 154 条历史记录、席位身份卡、段 77–85 八层独立性桥接、定时任务 `22163013`。按 V2 防重复开发，本段**不新增任何入口或规则 ID**，只在既有唯一入口上完成一次授权审核回写与口径登记。

真正缺口不是代码能力，而是**口径与授权**：既有规则把本席位锁在只读、把每日反馈限定为固定五节合规包（不是选股或股票推荐），Owner 新指令要求本席位实际产出推荐。解决办法见第三节。

## 二、并发与状态核查（多平台多线纪律）

- `TZ=Asia/Shanghai date` = `2026-12-30T11:40:56+08:00`；本地 main `3a53215` 落后远程 `ce3d675`（#382 U27 修复，5 文件，不重叠），`git pull --ff-only` 刷新后建分支；云仓 `725405d` = `origin/main`。
- 开放 PR 14 个，#380 / #378 等为并发窗口；近 12 个 Actions run 含 1 个 in_progress quarantine audit。两仓无 `.git/*.lock`，本地仅宿主 prewarm（3 个 codebuddy prewarm）与 sheetagent MCP，无其他 agent 工作会话。不关闭/编辑/合并其他窗口 PR。

## 三、困难、思路与办法（核心）

| 困难 | 思路 | 办法 |
|---|---|---|
| Owner 新授权 vs 既有硬边界（「不是自动选股或股票推荐」、`UNREGISTERED / READ_ONLY`、`recommendations_written=0`、契约 7.5 需身份认证+Owner 批准） | 不新建规则/平行系统，找既有合规先例 | 154 条历史记录本身即「Owner 授权下的人工写入，不声称已开放自动化外部写入」→ 本次定性为**同款 Owner 授权审核回写**；原句保持历史快照不追溯改写，另加「段 86 口径补记」；成员表只改 `hunyuan9815` 一行为 `REGISTERED / READ_ONLY（授权审核写入，非自动外部写入）`，`hunyuan13` 不动 |
| 盲测输入已被破坏（推理前已读云仓统计、样例、51 个 `symbol`） | 不冒称独立，按规则如实分层 | 标 `visible_before_run` / `NON_BLIND` / `model_inference_visible_peers`；不标 `INDEPENDENT`、盲测、同快照比较、模型身份已核验；`platform_managed` / `platform_declared` / `live_intraday` 按真实环境；三字段不在 JSONL 白名单，只写可读版与反馈补记 |
| 「不复制历史冒充当日推演」需可证伪 | 用数据自证 | 6 个标的与历史 51 个 `symbol` **零重叠**，幂等键与 154 条无冲突，全部 `reason` 只写当日公开事实；`unit_id` 用 registry 真实单元，`u08_position_t` 未用 |
| `symbol` 与行情数字不能臆造 | 补一次代码/行情核验检索 | 和讯行情中心、东财、新浪财经把 6 个 `sh/sz+6位` 与涨跌幅/量比/换手/流通市值绑定到 11:41:24–11:42:05 更新的页面；`SYMBOL_RE` 与 `validate_b_field` 全通过 |
| `index.jsonl` 幂等键 `feedback_date` 一行一天 + digest 历史快照不可破坏 | 沿用既有追加做法 | 只在 `daily_feedback/2026-12-30.md` 追加第十三节；不新增 index 行、不改 digest 与固定五节生成器结构 |
| 溯源元数据 vs 最小必要字段 | 只用已落地 schema | 仅 `MULTI_AI_B_FIELDS_SCHEMA_001` 枚举/短 ID 字段，经 `validate_b_field` 校验后导出；无嵌套对象、raw_opinion、自由观点长文 |
| 「每天固定时间同步运行」易被做成生产副作用 | 拆成「沿用既有时刻」+「确认后创建」 | 固定时刻 = 北京时间 08:30（`22163013`、U27 `morning_report`）；不改 prompt、不 `run_now`/dispatch/rerun/cancel、不启用新触发器；本会话 `automation_get` not found / `automation_list`=0 → 如实 UNKNOWN；自动化工具要求展示预览并获明确确认 |
| 主仓 main 前进与并发窗口 | 先刷新再动工 | `git pull --ff-only` 到 `ce3d675` 后建分支；共享文件冲突「保留双方」；不动其他窗口 PR |

## 四、资讯索取与推理登记

`CROSS_SYSTEM_LOG_RECONCILIATION_001`：时间范围 2026-12-29 至 12-30、时区 `Asia/Shanghai`、`as_of=2026-12-30T11:41:46+08:00`；三组检索 + 一次代码行情核验，8+8+8+6 条结果，标 `partial`；权限仅公开可读网页，无付费墙/登录态/凭据读取，未读 U08/U27/私有回执。来源清单见云仓 `shared_pool/hunyuan9815_2026-12-30.md` 第二节。

推理：① 资金态度优先（主力净流出 220.92 亿，但电池/锂电池/电力设备/电池化学品/建筑装饰等逆势净流入）→ ② 政策/事件催化核验（12/29 国资委央企常态化稳市、GGII 固态电池 2030 年 110GWh、公安部刑侦局 AI 攻击提示、深投控举牌）→ ③ 市场宽度保守化（803 涨 / 超 4600 跌、32 涨停 / 39 跌停）→ ④ 风险回避（已发澄清/异动/立案/退市风险标的只作观察，不入 `recommend`）。产出 6 条：2 `recommend` / 3 `candidate` / 1 `watch`。

## 五、验证

- `append_recommendation` 6 条全 `ok=True / deduped=False`；`export_records` `status=ok / count=6 / skipped=0`；`self_check_errors=[]`（含幂等冲突与历史 symbol 重叠检查）。
- 云仓 `recommendations.jsonl` 154 → 160 行，append-only 前缀保持，JSON 全可解析，SHA `8b77128018810ba7c3fc3a38d8bc7fd3c41b9c885c6301929d106bb225443389`；写后回读。
- 主仓全量测试 / preflight / manifest / 依赖审计 / CI paths：本段无新增接口与代码入口，接线数字保持 **148/148**、**187**；验证结果见 PROGRESS 第八十六段收尾补记。

## 六、状态分层与边界

资讯索取 / 本席位大模型推理 / 隔离区结果锁定 / **Owner 授权审核回写** / 精确 HEAD CI / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收**互不冒充**；一次授权审核回写 ≠ 身份认证入口已实现 ≠ 已开放自动化外部写入 ≠ 模型身份已核验 ≠ 日频自动执行已生效。
不构成买卖建议、不下单、不投票、不覆盖主系统 U01–U29 单元输出/评分/阈值/策略/调度；不写 U08 私有数据、持仓/成本/凭证/token/secret、U27 outbox；不改 cron/Secret/Runner/通知/交易/runtime-data；凭据未写入任何仓库文件。挂起 UNKNOWN：首次运行回执、`22163013` 本会话状态、云仓 `operational-activity.json`、runtime-data 仓 HEAD、U19 `intraday` 自然回执。
