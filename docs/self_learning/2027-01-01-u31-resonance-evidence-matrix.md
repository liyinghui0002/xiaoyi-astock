# 自我学习箱｜U31 跨单元共振只读并列证据矩阵（段 112–114）

- **日期**：2027-01-01；关键词「继续」断点续传 + 「大蓝图已改、创造 U31」。
- **基线**：main `83003004`、`runtime-data` `7b2ee568`、云仓 `eab0b79f`、37 开放 PR（36 Draft）、registry 29 单元、preflight pass、manifest 29/0/2。
- **权威顺序**：AGENTS → 启动自检 → preflight → PROGRESS 顶部 → ERRORS → main `docs/blueprint.md` → PR #525 演进补充稿（候选，不替代母版）。

## 困难 1｜「大蓝图已经更改了」并不在 main 母版上
- **现场**：用户说大蓝图已按之前意思改了。直接 `git log 3cb6e9ff..origin/main` 只有 5 个 `reports: 自动运行产出` 提交，`docs/blueprint.md` 无任何 U31/共振字样，容易得出「用户记错了」的错误结论。
- **解决思路**：把「蓝图」按候选文档/分支/PR 三个层次找一遍，再按 README 的权威顺序判读。
- **解决办法**：定位 PR #525 的 `docs/blueprint-evolution/` 四份候选文档（演进补充稿 §2.5/§7、矩阵 SYS-12、审计稿、AI 接手 README），确认 §2.5 U31 定义与 §7「先只读证据矩阵原型、架构审查后再决定是否形成独立单元实现、不得先创建总分/总排名」；README §0/§9 明确不替代 main 权威母版。
- **防复发**：「蓝图改了」先问「哪个文件、哪个分支、是否已合并」，用 `git log`/`git grep`/PR files 回读，不把候选文档当成已生效规则。

## 困难 2｜上一轮自己的交付被 Owner Review 否决，容易路径依赖
- **现场**：#519 的 Review 复核用户 2026-12-06「不做六只股票内部排名，不输出综合总分」与 v3.4「不合并总分、不排名」，明确 `RESONANCE_WEIGHTS`/`resonance_score`/`top_symbols`/按 `(-resonance_score,...)` 排序冲突，要求保持 Draft、不合并/不部署；矩阵 225 行与 README §8 同口径。
- **解决思路**：把「继续」当作断点续传而非默认继承上一轮实现；先读 Review 再决定复用边界。
- **解决办法**：**不复活**加权总分/排序，只复用 #519 已获认可的只读数据接入与 `build_consensus`/`classify_fund_attitude` 单一语义源；原型静态禁止权重/总分/排名/投票，按 symbol 字典序稳定输出并声明非排名；报告与契约显式登记 #519 处置决策卡。
- **防复发**：每次断点续传先回读上一轮 PR 的 Review/Issue 评论；「当前对话的继续」不等于对显式历史约束的撤销。

## 困难 3｜静态红线守卫被 docstring 里的「被禁止项名称」误触发
- **现场**：`test_no_composite_score_or_ranking_tokens` 断言源码不含 `RESONANCE_WEIGHTS` 等，但 docstring 为说明否决历史而引用了这些名字，`assertNotIn(banned, SRC)` 失败。
- **解决思路**：守卫应检查**可执行代码 token**，而不是说明性字符串。
- **解决办法**：用 `tokenize.generate_tokens` 过滤 `COMMENT` 与 `STRING` 生成 `CODE = _code_only(SRC)`，守卫改查 `CODE`；真正写出来 `RESONANCE_WEIGHTS = {...}` 时 NAME token 仍会被抓到。
- **防复发**：静态禁令守卫一律先剥离注释与字符串；说明文档可以自由引用被禁名称。

## 困难 4｜`defaultdict` 会让 `doubted` 造出无推荐票的空标的组
- **现场**：段 111 已踩过一次（负面箱访问 `grouped[symbol]` 创建空组）。本轮若重复，会产生 `unit_count=0` 的观察行。
- **解决思路**：负面证据与正向票池分离，不对票池 map 隐式写入。
- **解决办法**：独立 `doubt_map`，只在组装 item 时 `.get(symbol, [])`；加守卫 `test_doubted_does_not_create_empty_symbol` 与 `assertTrue(all(i["unit_count"]>0))`。
- **防复发**：任何 defaultdict 只在明确写入路径使用；只读/负面路径用 `.get()`。

## 困难 5｜`date.fromisoformat` 在 Python 3.11 接受紧凑格式
- **现场**：段 111 已发现 `fromisoformat("20261231")` 合法；契约要求调用方已核实 `YYYY-MM-DD`。
- **解决思路/办法**：沿用严格形状校验（长度 10、第 5/8 位连字符）+ `fromisoformat` 结果 `isoformat()` 回比；`date_unspecified`/`invalid_date` 均 bounded。
- **防复发**：形状校验与库解析二次比对；不把「能解析」等同「符合契约」。

## 困难 6｜`knowledge_mode` 单模式返回字符串、多模式返回列表，类型漂移
- **现场**：`price_shape.knowledge_mode` 初版 `modes[0] if len(modes)==1 else modes`，消费方要分情况处理。
- **解决思路**：输出字段类型恒定，避免下游按类型分支。
- **解决办法**：统一 `modes or ["unknown"]`（恒 list）；守卫断言 `== ["public_history_reconstruction"]`。
- **防复发**：契约字段先定类型再写实现；合成 fixture 覆盖多/单/空三种模式。

## 困难 7｜zsh 变量展开不做单词分割，bounded 状态冒烟命令误报
- **现场**：`for a in "--data-date 20261231" ...; do python ... $a --format json; done` 在 zsh 下 `$a` 被当作**单个参数**，报 `unrecognized arguments`，看起来像 CLI 有 bug。
- **解决思路**：区分 shell 语义与程序行为，逐条独立命令复测。
- **解决办法**：改用四条独立命令，得到 `invalid_date` / `invalid_review_lag` / `no_outputs` / `date_mismatch_only` 四个 bounded 状态。
- **防复发**：zsh 下用数组或 `${=a}`，冒烟脚本不依赖隐式单词分割；失败先复现最小命令。

## 困难 8｜全量 2990 项里 3 项失败，容易误报成「本轮全绿」
- **现场**：`python3 -m unittest discover -s tests` 有 3 项失败：`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`。
- **解决思路**：与 PR #525 README §10、#526/#527 body 的已知基线对账，确认是否引入。
- **解决办法**：确认 3 项为已登记的墙钟依赖历史 fixture 失败（#526/#527 带修复候选但未合并），与本轮无关；在契约、报告、PROGRESS、PR body 中明确登记，**不冒充全量通过**。
- **防复发**：全量测试结果必须写明总数、失败数、失败名与已知基线出处；不静默略过。

## 困难 9｜共享文件被多个活跃 Draft 认领，独立绿勾会造成集成幻觉
- **现场**：#514 占 `PROGRESS.md`；#518 占 `AGENTS.md`/`ci/xiaoyi_full_mode_preflight.py`/启动自检/`.github/workflows/test-pre-layout.yml`；#519 亦占并加 `deployment`/`blueprint`；#519 Review 第二条明确要求「在同一精确集成 HEAD 上显式对账」。
- **解决思路**：把接线视为四方契约，但先判断是否值得制造新冲突。
- **解决办法**：本分支基于最新 main `83003004`；**不触碰** #518 占用的四类文件，把四方接线清单写进契约第五节；进度/一览表/接口分别写入 PROGRESS、blueprint 续节与 deployment 第二十二节，并在 PR 决策卡登记合并顺序与集成对账需求。新增守卫位于 `tests/`，由现有 U28 全量 unit-tests 自动发现，无需改 workflow 也能拿精确 HEAD CI。
- **防复发**：改共享文件前先查活跃 PR 的 changed files；宁可先给「待办清单 + 决策卡」，不制造独立绿勾。

## 困难 10｜「45 个候选」容易被读成推荐名单
- **现场**：初版 `resonance_candidate_symbols` 有 45 行，虽已写「非排名」，但名字仍像筛选结果。
- **解决思路**：用户要的是「二次审核」而非「集中推荐」，命名与语义必须回到并列证据。
- **解决办法**：改为「待二次审核的跨单元重合观察行」并列枚举，`summary.note` 与 `LIMITATIONS` 显式写「不是筛选结果、不是推荐名单、不构成买卖建议」；另给描述性 `fund_backed_resonance_rows=2` 供聚焦但不排序。
- **防复发**：任何候选列表先问「是审核输入还是推荐输出」；审核输入只做并列枚举。

## 困难 11｜`watch`/`pending` 被错标为 support，掩盖观点分歧
- **现场**：初版 `SUPPORT_BOXES = frozenset(PICK_BOXES)` 让所有票箱都成了 `stance=support`。
- **解决思路**：§2.5 要求并列「哪些单元支持/反对」，观察与强推必须区分。
- **解决办法**：`stance = "support" if box in STRONG_BOXES else "observe"`；`divergence` 增加 `observe_only_units` 与 `observe_reasons`；实测 support 131 / observe 104。
- **防复发**：语义枚举先与蓝图措辞对齐，再写映射；用守卫断言 stance 取值集合。

## 困难 12｜「推荐后 3–4 小时审核」无对应调度通道，容易擅自加 cron
- **现场**：用户提到 3–4 小时；`ci/schedule_registry.py` 最晚自然组 `afterhours` UTC 7:10（北京 15:10）与 `watchdog` UTC 7:45（北京 15:45），18:10–19:10 北京无 cron 组；项目严禁擅自改 cron/Secret/Runner。
- **解决思路**：把时点从「执行触发」降格为「调用方声明的元数据」，不读时钟。
- **解决办法**：`--review-lag-hours` 仅 0–24 整数元数据、越界 `invalid_review_lag`；`review_lag_note` 写明不读时钟、不改 cron；报告 G8 与决策卡 #4 把真实时点交 Owner。
- **防复发**：任何「几小时后跑」的诉求先查现有调度组；未获授权只做元数据，不碰 `core.clock`/cron/workflow。

## 困难 13｜K 线事实既有历史重建口径又有 PIT 风险，且不能选未来事实
- **现场**：`market_kline_daily_*` 事实 `knowledge_mode=public_history_reconstruction`、`source_timestamp=missing`、`source_available_at_precision=trade_date_only_conservative_eod`；目录按日期分层，存在多个 `latest.json.gz`；U14 指数基准来源权利阻塞（#528）。
- **解决思路**：只读已发布事实、按调用方日期做上界过滤、把知识模式显式透出，不新增 provider 请求。
- **解决办法**：`_find_kline_fact` 只选 `YYYY-MM-DD <= data_date` 的最新目录且 `quality.status=ok`；`price_shape` 标 `pit_eligible_claim=False`、`source_timestamp_state`、`staleness_note`；不足 21 根返回 `insufficient_bars`，不用量价代理补齐。
- **防复发**：任何历史数据先查 `knowledge_mode`/`source_timestamp`/`quality.status` 三件套；不把采集时间冒充源端时间、不把 UNKNOWN 当零。

## 分层结果登记

| 层级 | 段 112 | 段 113 | 段 114 |
|---|---|---|---|
| 只读核查 / 静态审查 | 完成（大蓝图定位、#519 Review、G1–G9） | 完成（24 单元/218 K 线事实/U26 120 案例） | 完成（PR 与 CI 回执回读） |
| 代码修改 | 无（仅文档） | 新增只读原型 763 行、18 项守卫、契约、单元蓝图 | 无（仅文档/回执） |
| 本地测试 / 精确 HEAD CI | 无 | 18 tests OK；全量 2990 项中 3 项已知基线失败；preflight pass、manifest 29/0/2 | Draft PR #532；精确 HEAD CI 1 SUCCESS / 2 基线 FAILURE（同一 3 fixture） |
| 已合并 / 注册 / 调度 / 部署 / 自然运行 / 生产验收 | 均未发生 | 均未发生 | 均未发生（Draft PR 交 Owner） |

> **段 116 后续补记（署名：混元英钊）**：上述 18 项守卫 / 2990 tests 为段 113–114 当时的历史数值，不作改写。2027-01-01 08:06 +08「继续优化推进」在唯一入口新增 M-00 只读推荐票到达证据层 `ticket_arrival` 与 9 项负向守卫，当前为 **27 项守卫 / 全量 2999 tests**（3 项仍为同一批已登记墙钟 fixture）；新增档案见 `docs/self_learning/2027-01-01-u31-m00-ticket-arrival-redline-guards.md`，优化报告见 `docs/audit/2027-01-01-u31-m00-ticket-arrival-redline-optimization.md`。
