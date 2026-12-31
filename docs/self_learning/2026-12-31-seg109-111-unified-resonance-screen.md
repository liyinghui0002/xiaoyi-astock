# 自我学习箱｜段 109–111：断点续传核查、资金态度检查点、集中筛选候选视图（2026-12-31）

> 用户要求「所有过程尤其是遇到的困难、解决思路、解决办法汇总写入自我学习箱」。本档案按段追加，逐条为「困难 → 解决思路 → 解决办法 → 防复发」，并标注证据层级。私仓对应资料权威回写：`ai-cloud-workstation/docs/self_learning/2026-12-31-seg109-111-unified-resonance-screen-summary.md`。

## 段 109｜现状缺口核查 + 下步迭代建议报告

### 困难 1｜GitHub OAuth 网关返回 404，技能自带 token 获取失败
- **现场**：`source get_token.sh github` 输出「请求失败 (HTTP 404)」，无 `GITHUB_TOKEN`，仓库无法克隆。
- **解决思路**：用户已在指令中分三段提供 PAT，可改用 PAT；但技能安全规则禁止明文 token 出现在命令中，也禁止打印 token。
- **解决办法**：把三段拼接后的 PAT 写入 scratchpad 文件并 `chmod 600`，所有命令只用 `export GITHUB_TOKEN=$(cat <path>)` 引用；克隆用 `https://oauth2:${GITHUB_TOKEN}@github.com/...`，克隆后立即 `git remote set-url origin https://github.com/...` 去掉凭据，推送时再用带 token 的显式 URL。
- **防复发**：任何仓库内文件、日志、提交信息均不含 token；remote URL 落盘前先脱敏。交接时只写「使用环境变量引用」，不写凭据内容。

### 困难 2｜不能写 main，但用户要求「每做一段同步进度」
- **现场**：`AGENTS.md` 硬规则「GitHub Contents API 写入分支必须显式传 branch；除非项目权威规则和 Owner 明确授权，不直接写默认分支」；用户本轮写明「部署任授权 Owner 决策」。
- **解决思路**：把「同步进度」理解为**在当前工作分支立即写入**并逐段提交，而不是推 main；合并作为 Owner 决策卡单独登记。
- **解决办法**：从最新 main `3cb6e9ff` 建 `feat/unified-resonance-screen-seg109-111-20261231`，段 109/110/111 各一次提交，每段同时更新 PROGRESS 顶部、blueprint 一览表、自我学习箱与（有接口时）deployment/preflight/workflow；最后开 Draft PR 交 Owner。
- **防复发**：写前回读 main 与分支 HEAD；写后回读文件与 SHA；共享文件单写者，不整支合并旧 PR。

### 困难 3｜PROGRESS.md 830KB / blueprint 4117 行 / ERRORS.md 153KB，无法顺序读
- **解决思路**：项目规则已写明 PROGRESS **倒序**（最新段在顶部第 1 行），blueprint 用章节标题定位，单元注册表用 `registry.py`。
- **解决办法**：`Read PROGRESS.md limit=75` 取最新段、`grep -n '^## 2026-12-31' PROGRESS.md` 取段编号、`grep -n '^## \|^### ' docs/blueprint.md | tail -100` 取章节结构、`grep -n` 精确检索「资金态度/共振/集中筛选」；不把大文件整体塞进上下文。
- **防复发**：每次「继续」先按「顶部段 → 章节结构 → 关键词命中文件 → 唯一入口」四步对账，避免照抄历史断点段（私仓 `SUCCESS_CASES.md` 的「还有多少未完成的」案例）。

### 困难 4｜用户新诉求「统一集中筛选 + 综合评分」与蓝图红线直接冲突
- **现场**：§47.2「不做中央评分、投票、推荐裁决」、§47.4「不建立中央业务门禁、中央评分……若原规则确需调整，必须另行提出明确修订、说明历史防锁死目的与影响范围，并经 Owner 决策」；§46 章首还把「最后汇总名单」列为被升级的旧模式。若直接实现"中央综合评分"，就是越权改写红线。
- **解决思路**：先找已有基座与合法边界，再判断可否用「最小只读汇总」满足探索需求；红线修订归 Owner。
- **解决办法**：核查出 `ci/unit_consensus_audit.py`（只读共识）、24 个 `latest.json` 公开输出、`core/fund_attitude.py`、U11/U05 榜单、U26 cases 等基座；定位 §47.9「只有现有摘要/审计无法表达关键关联时，才增加最小只读汇总」为合法切口。报告第三节如实登记冲突，Owner 决策卡 #3 列为独立决策项；本轮只交付**候选研究视图**（fail-open、零裁决、非门禁、不写回）。
- **防复发**：任何「统一/中央/评分/裁决」类需求，先 grep §47/§46.10/AGENTS 红线再动手；不靠新增解释性章节间接改写红线。

### 困难 5｜main 分支看不到真实运行数据，无法核查「真实回执」
- **现场**：main 的 `data/` 只有日历与研究文件，`python3 ci/unit_consensus_audit.py` 返回 `no_data`、`total_cases=0`；若据此下结论会严重误判。
- **解决思路**：项目规则明确 runtime-data 分支是状态/结果中转，doc 与 PROGRESS 都引用它。
- **解决办法**：`git fetch ... runtime-data:refs/remotes/origin/runtime-data`，`git archive origin/runtime-data | tar -x -C <scratchpad>` 只读导出 754 文件（50M）；得到 56 份 `ci_*.json`、24 单元 `latest.json`、facts 池与 U26 `cases.jsonl` 120 条。
- **防复发**：核查结论必须标注数据来源分支与 SHA；main 的空数据不得当作「系统无产出」。

### 困难 6｜资金态度历史结论是「代码在、证据不在」，直接照抄会误判当前状态
- **解决思路**：断点续传纪律要求以本轮实测为准，不复用旧报告的结论文字。
- **解决办法**：用 `--logs-dir` 指向导出的 56 份回执复跑 `ci/fund_attitude_promotion_evidence.py` 与 `fund_attitude_promotion_readiness.py`，实测 `caveats=[]`、三标记命中、U19 12 次自然回执（12-30 是 `marker_absence_degraded_or_skipped`），但 `sector_alignment_annotated=0`、上界 0。结论更新为「标记证据在、板块呼应证据仍不在」。
- **防复发**：每轮「继续」重新跑唯一入口；历史报告只作替代关系声明，不作当前状态依据。

### 困难 7｜24 个单元输出的"推荐票"字段形态不统一
- **现场**：U01/U02 用 `recommend`/`candidate`，U03/U06/U07 还有 `watch`/`pending`，U19 用 `confirmed`/`doubted`，U13 用 `active`，U28 有 `early_watch`/`broad_queue_pending`，U11 是 `hot`（板块名不是股票），U05 是 `top_boards`。
- **解决思路**：不修改单元输出，只在视图层定义**箱白名单**并只接纳含 `symbol` 的条目；非股票型榜单单独走维度证据。
- **解决办法**：`PICK_BOXES` / `STRONG_BOXES` 常量集中定义，`_iter_pick_items` 只取 dict 且有 `symbol` 的条目，`u08_position_t` 显式排除；`hot`/`top_boards`/`main_lines` 走 `theme_heat`/`sector_move` 维度匹配。
- **防复发**：新增箱的接入只改常量并补测试；不把板块名当 symbol 计入共识。

### 困难 8｜没有「个股 → 题材/板块」权威映射，也没有获批的资金支撑分值表
- **现场**：`boards_concept`/`boards_industry` facts 只有板块级 `chg_pct` 与 `lead_symbol`；59-C 明确 `score_delta_table_defined=False`，59-B 升格分值表仍待 Owner 决策。
- **解决思路**：宁可标注 `insufficient_data`，不用成交额/换手/量价代理补齐，也不臆造归属或分值（蓝图 2.1、§42.5、core/fund_attitude 三条边界）。
- **解决办法**：视图只对**单元显式声明的 `main_lines`** 与 `hot`/`top_boards` 做精确同名匹配，标注 `attribution=unit_declared_main_line_exact_name_match` 且声明不代表个股直接归属；资金维度复用 `core.fund_attitude.classify_fund_attitude` 五态，只计数，不调用 `attitude_score_delta`、不定义新分值表，`score_table_defined=False`。
- **防复发**：任何「资金支撑加分」「板块热度归属个股」的提议，先看 59-B/59-C 证据前提与 Owner 决策卡；未获批前只做证据并列。

## 段 110｜资金态度断点续传检查点复核

### 困难 9｜段 74 检查点需要「已核实合入边界」，历史报告文字与 API 差 1 秒
- **现场**：12-30 报告写段 57 合入边界 `2026-12-29T11:11:44Z`，API 回读 PR #314 `merged_at=2026-12-29T11:11:45Z`；59-A 三标记实际来自 #314/#316/#318 三个 PR，最晚 `11:47:22Z`；段 74 工具 #348 又合入于 `23:29:54Z`。若随手挑一个边界，59-J 的窗口判读就不可复核。
- **解决思路**：边界必须由调用方独立核实并显式传入（工具本身缺省即 `boundary_unspecified`），且要选与"标记上线"语义匹配的边界。
- **解决办法**：API 回读四个 PR 的 `merged_at` 并登记；采用三标记起点 #314 `2026-12-29T11:11:45Z` 作 `--post-merge-since`，`--checkpoint-date 2026-12-31`；报告写明 `boundary_source=caller_supplied` 与各 PR 时间，不臆造代码版本。
- **防复发**：每轮换日期时先回读 API 再复跑；把边界与来源写进回执，不用"上次那个时间"口头传递。

### 困难 10｜容易把「检查点状态推进」误读成「资金态度升格已批准」
- **现场**：本轮实测检查点由 `awaiting_expected_group_receipt` 连推两态到 `evidence_chain_still_blocked`、59-J 变 `post_merge_markers_observed`、caveats 清空，看起来像"证据齐了"；但 `decision_ready=False`、`may_submit_59b=False`、59-C 上界 0。
- **解决思路**：把状态按 §47.8 分层，检查点只回答「本轮该核验哪个回执、看到什么算满足」，不回答「能否升格」。
- **解决办法**：PROGRESS 与蓝图同步登记"卡点转移"——真实缺口从等 `intraday` 自然回执变为板块资金快照可用性（`provider_transport`）与板块呼应标注；59-B 保持挂起，`score_delta_table_defined=False`；`next_check_hint` 原文写入回执。
- **防复发**：任何"状态变好"的结论必须同时列出仍为 False 的决策标志与上界数值；不把 `caveats_cleared=True` 说成 `decision_ready=True`。

## 段 111｜集中筛选候选研究视图

### 困难 11｜Python 3.11 的 `date.fromisoformat` 接受紧凑格式，`--data-date` 校验漏口
- **现场**：守卫 `test_valid_date_strict` 期望 `20261231` 判非法，实测 `fromisoformat("20261231")` 在 3.11 返回合法日期，29 tests 中 1 项失败。
- **解决思路**：契约要求「调用方已核实 YYYY-MM-DD」，形状必须比库函数更严格，且不能用当前时间兜底。
- **解决办法**：`_valid_date` 先校验长度 10 与第 5/8 位连字符，再 `fromisoformat` 并回比 `isoformat()`；`date_unspecified`/`invalid_date` 均为 bounded 状态。
- **防复发**：形状校验与库解析结果二次比对；不把「能解析」等同于「符合契约」。

### 困难 12｜`defaultdict` 让 `doubted` 创造出无推荐票的空标的组
- **现场**：负面箱单独遍历时访问 `grouped[symbol]` 会创建空组，产生 `unit_count=0` 的观察行，容易被人误读为"某单元无看法但被汇总"。
- **解决思路**：负面证据与正向票池分离，不对票池 map 做隐式写入。
- **解决办法**：改用独立 `doubt_map`，只在组装 item 时读取 `doubt_map.get(symbol, [])`；补守卫 `assertTrue(all(i["unit_count"] > 0 ...))`，真实数据复跑 `zero-unit items: 0`。
- **防复发**：任何 defaultdict 只在明确的写入路径使用；只读/负面路径用 `.get()`。

### 困难 13｜题材热度/板块异动命中缺乏个股区分度
- **现场**：`main_lines` 是单元级字段，同一单元下所有标的共享同一批精确同名命中，实测 25 个标的都带 4 个相同主线名；若当成"个股题材热度"就是臆造成分映射。
- **解决思路**：宁可标注局限，不引入无权威来源的个股→板块映射表（蓝图 2.1 与 §42.5 同型纪律）。
- **解决办法**：`unit_level_only=True`、`attribution=unit_declared_main_line_exact_name_match` 写进每个 item；`LIMITATIONS` 增加「同一单元下所有标的共享同一主线匹配结果，不具个股区分度」；`hot_scores`/`board_chg_pct` 只透传榜单数值，不计入个股直接证据。
- **防复发**：任何"热度归属个股"的增强，先要求权威成分映射与 Owner 评审；未获批前只做单元级线索。

### 困难 14｜视图排序权重易与 59-B 未获批的 U19 加减分表混淆
- **现场**：59-C 明确 `score_delta_table_defined=False`、59-B 分值表待 Owner 决策；若新视图叫"综合评分"并自带权重，容易被解读为"已经把资金支撑写进评分公式"。
- **解决思路**：在命名、字段与契约三层明确区分「视图级证据计数排序」与「单元评分公式」。
- **解决办法**：`resonance_score` 明确为 `bounded_evidence_count_weighted_sum_view_only`、`RESONANCE_WEIGHTS` 公开常量、`score_is_research_view_only=True`、`score_table_defined=False`；`governance` 恒 `votes_or_overrides_units=False`、`writes_runtime=False`；契约与报告写明「不是 §42.5/59-B 的 U19 复核加减分表」。
- **防复发**：任何新权重先查 59-C/59-B 决策状态；未获批只能在视图层排序，且必须公开声明。

### 困难 15｜AGENTS 新增规则 ID 后 preflight 因「四方规则 ID 一致」失败
- **现场**：`ci/xiaoyi_full_mode_preflight.py` 会正则提取 AGENTS.md 中所有 `*_001`，要求同时出现在启动自检文件与两个 `REQUIRED_MARKERS` 元组；只改 AGENTS 会让自检 fail（缺少 2 项 marker）。
- **解决思路**：把规则接线视为四方契约，而不是单文件追加。
- **解决办法**：同一提交内补齐 AGENTS 规则段、启动自检段、preflight 两个元组与必需文件（77/77）、workflow 精确 paths（283→288）与专项步骤；复跑 preflight `pass` / `missing_rule_markers=[]`、manifest 29/0/2。
- **防复发**：新增规则 ID 时按「AGENTS → selfcheck → preflight 两元组 → workflow paths/steps → 复跑自检」清单逐项核销，避免规则休眠。

### 困难 16｜「复用现有入口」与「不重复造轮」需要可验证证据
- **现场**：项目 V2 防重复开发纪律与 `RULE_TO_CALLSITE_CLOSURE_001` 要求复用，否则会被判为另起炉灶。
- **解决思路**：把复用写成源码级可检查事实并加静态守卫。
- **解决办法**：视图源码含 `from core.fund_attitude import classify_fund_attitude` 与 `from ci.unit_consensus_audit import ...`；`tests/test_unified_resonance_screen.py` 静态守卫断言这两条存在，并断言无 `requests.get`/`datetime.now`/`run_group`/`subprocess`/`GITHUB_TOKEN` 等越权导入；真实数据复跑 127 标的、11 个历史案例共识组但明确「不与当日输出混算」。
- **防复发**：新只读视图先列出可复用入口清单，再用静态守卫固化，避免下一窗口重建平行观测器。

### 困难 17｜私仓资料回写首次 push 返回 HTTP 502
- **现场**：`git push https://oauth2:${GITHUB_TOKEN}@github.com/liyinghui0002/ai-cloud-workstation.git HEAD:refs/heads/...` 返回 `fatal: unable to access ... 502`，30 秒后失败；主仓同一方式推送成功。
- **解决思路**：私仓问题箱 `ERR-2026-12-28-INTERRUPT-RESUME-AND-PUSH-NETWORK-FAIL-001` 的断点续传五步核对顺序适用——先确认本地 commit 已生成、分支 HEAD 正确，再换推送通道重试，不重做内容、不改写已提交文件。
- **解决办法**：`git remote set-url origin https://oauth2:${GITHUB_TOKEN}@github.com/liyinghui0002/ai-cloud-workstation.git` 后用 `git push origin HEAD:refs/heads/<branch>` 重试成功；随后立即把 remote 改回不带凭据的 URL；API 回读远程分支 SHA `36047c9c` 与 commit message 核对。
- **防复发**：推送失败先回读本地 HEAD 与远程分支 SHA 再决定重试方式；不把一次网络 502 报成"资料回写失败"或"权限不足"；凭据不留在 remote 配置。

## 分层结果登记

| 层 | 段 109 | 段 110 | 段 111 |
|---|---|---|---|
| 静态审查 / 只读核查 | 完成 | 完成（56 份 / 270 条回执实测） | 完成（24 单元公开输出实测） |
| 代码修改 | 无（仅文档） | 无（仅文档） | 新增只读视图 + 29 项守卫测试 + 契约 |
| 本地测试 / 精确 HEAD CI | 无 | 无（唯一入口复跑） | 29 tests OK + 全量 3001 tests OK；preflight 77/77、278/278；manifest 29/0/2；**PR #519 精确 HEAD 三项 check-runs 全 SUCCESS** |
| 已合并 / 部署 / 自然运行 / 生产验收 | 均未发生 | 均未发生 | 均未发生（Draft PR #519 交 Owner 决策） |

**纪律**：以上各层互不冒充；只读工具通过不等于单元上线，CI 绿色不等于自然 schedule 回执，Draft PR 不等于 Owner 已批准合并。
