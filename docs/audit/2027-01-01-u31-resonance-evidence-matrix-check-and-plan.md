# U31 跨单元共振｜大蓝图更改对账、优化建议与只读证据矩阵实施报告

- **日期**：2027-01-01（用户「现在你再看，大蓝图已经更改啦……继续去创造这个 U31」）
- **性质**：只读核查 + 分段实施 + 候选研究原型；**合并、注册、调度、部署由 Owner 决策**。
- **基线**：主仓 main `83003004076ce72e877394e88519aa2b8c2ac612`（相对上轮 `3cb6e9ff` 仅 5 个 `reports: 自动运行产出` 提交）；`runtime-data` `7b2ee568`（56 份 / 270 条回执，24 个 `latest.json` 公开输出、218 个 `market_kline_daily_*` 事实目录、U26 120 条案例）；云仓 `eab0b79f`；37 个开放 PR（36 Draft）；75 active workflows；registry 仍为 U01–U29 共 29 个注册单元，manifest 29/0/2，preflight pass。

## 一、大蓝图到底改在哪（不要误读成 main 母版已改）

用户「大蓝图已经更改啦，已经按之前我们的意思去做了」对应的是 **PR #525**（`docs/31-unit-system-evolution-audit-20270101-r2`，Draft/Open，HEAD `aa2d2a45d3`）新增的演进补充稿目录 `docs/blueprint-evolution/`，共四份候选文档：全系统审计候选、`31-unit-system-evolution-blueprint-proposal-2027-01-01.md`、`31-unit-system-evolution-matrix-2027-01-01.md`、AI 接手 README。**main 的 `docs/blueprint.md` 并未改动**（本轮 5 个提交均为 reports 自动产出），演进稿 README 第 0 节与第 9 节明确「不替代 main 权威母版、不修改 registry/workflow/cron/生产策略」。

### 1.1 演进稿对 U31 的权威定义（§2.5）

> U31 目标是**跨单元二次研究层**：只读接收各单元已经发布的结论、理由和证据引用；识别跨单元重复发现、观点分歧、**证据来源独立性**、资金态度、板块联动、题材热度、价格响应和风险缺口。输出应**并列展示**「哪些单元支持/反对、各自理由、证据是否独立、哪些事实仍未知」。

明确禁止五件事：① 修改上游单元评分/候选/推荐状态/策略参数；② **把相同来源的重复引用当作多份独立证据**；③ **用投票、简单多数、加权总分或统一排名代替研究**；④ 因缺少上游输出而阻塞上游或无依赖单元；⑤ 为凑数强行输出特别推荐。证据不足时可以输出「**无充分共振候选**」；未来若需二次研究等级，只能是独立的「证据完整度/共振结构描述」，不能改写成中央交易分数或总排名，且须单独评审授权。

### 1.2 准入顺序（§7 U31 / 矩阵 SYS-12）

「先建立**只读证据矩阵原型**，输入只允许读取已发布的公开单元输出和事实引用；先用历史快照/隔离测试验证**来源独立性、重复引用、观点分歧、证据缺失和输出稳定性**。完成架构审查后再决定是否形成独立单元实现；**不得先创建总分/总排名**。」矩阵把 U31 登记为 `补建（先只读原型）`、优先级 P1、边界「只读、无总分/排序/投票/上游写回；历史快照和负向测试」；`SYS-02` 要求已实现/研究/目标/生产运行四态分开，不虚报 31 个已上线。

### 1.3 上一轮 PR #519 已被 Owner Review 否决（关键纠偏）

`https://github.com/liyinghui0002/xiaoyi-astock/pull/519` 的 Review 复核了用户原始指令：**2026-12-06「不做六只股票内部排名，不输出综合总分」**、v3.4「不合并总分、不排名」，并认定 `ci/unified_resonance_screen.py` 的 `RESONANCE_WEIGHTS`、加权 `resonance_score`、按 `(-resonance_score, -unit_count, symbol)` 排序与 `top_symbols` **与用户显式约束及 §47.2/§47.4 红线冲突**，要求「保持 Draft，不合并/不部署该加权版本」；安全部分可保留为**无排名、无总分的并列证据表**（逐单元推荐存在、资金态度状态、题材/板块归属、缺失状态、来源引用分别成字段）。矩阵第 225 行同样记录「#519 加权共振分数/排序不得作为已授权方向；不得合并该实现」，README 第 8 节补记「不得因 PR 自称 Owner request 而忽略已记录的原始约束」。

> **本轮立场**：不复活 #519 的加权总分/排序，不把其实现当作 U31 基线；只复用其**已获认可**的只读数据接入与单一语义源（`ci.unit_consensus_audit.build_consensus`、`core.fund_attitude.classify_fund_attitude`），按演进稿补齐来源独立性、分歧、消息面、曲线/位置/技术形态、风险缺口与「无充分共振候选」。

## 二、现状缺口核查（G1–G9）

| 编号 | 缺口 | 事实依据 | 本轮处理 |
|---|---|---|---|
| G1 | U31 未注册、未实现、无分支、无文件、无 issue | `registry.py` 29 单元；`git grep U31 origin/main` 为空；100 个分支无 u31/resonance 命名；开放 issue 无 U31 | 交付**只读证据矩阵原型**，不写 `registry.py`/`PLANNED`/调度组 |
| G2 | 加权总分/排序与用户原始约束冲突且已被 Review 否决 | #519 Review、矩阵 225 行、README §8 | 原型静态禁止权重/总分/排名/投票，按 symbol 字典序稳定输出并声明非排名 |
| G3 | 来源独立性从未被表达 | 现有 `unit_consensus_audit` 只看 U26 案例 `unit`+`source_boxes`；#519 只收集 `evidence_refs` 不去重 | 新增 `source_independence`：规范化 `source_ids`/`fact_ref`/`source_timestamp`，标 `shared_source_only` / `unknown`，同来源不重复计数 |
| G4 | 观点分歧与风险缺口未并列 | U19 `doubted` 仅作负面箱；U29 `watch/pending`、`risks`、`invalid_conditions` 未进跨单元视图 | 新增 `divergence` 与 `risk_gaps`，保留反对理由、失效条件、UNKNOWN 状态 |
| G5 | 消息面支撑无权威表达 | U10 `symbols`（`published_at=missing`）、U15/U16 `global_news`、U27 `source_sections` 均在公开输出中，但跨单元视图未消费 | 新增 `news_support` 三路并列线索，**明确 `published_at=missing` 不等于消息已验证** |
| G6 | 曲线/位置/技术形态有权威数据源却未复用 | `core.features.kline_features`（纯计算，U07 已用）+ 事实池 218 个 `market_kline_daily_*` 目录；56 个多单元标的中 10 个有 K 线事实 | 新增 `price_shape`，复用 `kline_features`；强制标注 `knowledge_mode=public_history_reconstruction`、`source_timestamp=missing`、不冒充 PIT 已知 |
| G7 | 板块/题材匹配只有单元级同名，无个股区分度 | U05 `top_boards`、U11 `hot`、单元 `main_lines`；#519 已标 `unit_level_only` | 保留 `unit_level_only=True`、`attribution=unit_declared_main_line_exact_name_match`，不臆造个股成分映射 |
| G8 | 「推荐完 3–4 小时再审核」无对应调度通道 | `ci/schedule_registry.py` 最晚自然组 `afterhours` UTC 7:10（北京 15:10）、`watchdog` UTC 7:45（北京 15:45）；18:10–19:10 北京无 cron 组 | 原型提供 `--review-lag-hours` **仅作调用方声明的元数据**，不读时钟、不改 cron/调度；真实时点须 Owner 单独决策 |
| G9 | 共享文件被多个活跃 Draft 认领 | #514 占 `PROGRESS.md`；#518 占 `AGENTS.md`、`ci/xiaoyi_full_mode_preflight.py`、启动自检、`.github/workflows/test-pre-layout.yml`；#519 也占前四者并加 `PROGRESS`/`deployment`/`blueprint` | 本分支基于最新 main `83003004`；避开 #518 占用的四方接线文件，接线待办写进契约；#519 Review 第二条要求的集成对账以 PR 决策卡登记 |

## 三、优化建议（看完大蓝图后还能优化什么）

| # | 优化项 | 依据 | 本轮是否落地 |
|---|---|---|---|
| O1 | **去掉总分与排名，改并列证据矩阵** | 用户 12-06 / v3.4 约束、#519 Review、§2.5 禁止③ | 落地（原型 `governance` 恒值 + 静态守卫） |
| O2 | **来源独立性去重**，同来源不算多份独立证据 | §2.5 禁止②、§7 验证项 | 落地（`source_independence`） |
| O3 | **观点分歧与反证并列**，不覆盖上游 | §2.5 输出要求、U19 `doubted`、U29 `watch/pending` | 落地（`divergence`） |
| O4 | **证据完整度/共振结构描述**替代等级分 | §2.5「如未来确需二次研究等级」 | 落地为**描述性** `evidence_completeness`，非分数非排名 |
| O5 | **消息面、板块异动、资金支撑、曲线位置技术形态**四维补齐 | 用户本轮列举维度；G5/G6 | 落地（四路独立字段，各自标状态与局限） |
| O6 | **K 线事实的知识模式与 PIT 纪律** | §2.3 公共层「区分供应商估算/历史重建/系统采集/交易所确认；未知就是 UNKNOWN」 | 落地（`knowledge_mode`、`source_timestamp_state`、`pit_eligible_claim=false`） |
| O7 | **无充分共振候选**显式状态，不凑数 | §2.5 禁止⑤ | 落地（`no_sufficient_resonance` + 声明） |
| O8 | **fail-open、非门禁、零写回、不注册** | §2.5 禁止①④、§7 准入顺序、README §4 | 落地（恒值 `governance`） |
| O9 | **审核滞后 3–4 小时**做成显式元数据而非隐式时钟 | 用户本轮描述、G8、`core.clock` 纪律 | 落地（`--review-lag-hours`，不改 cron） |
| O10 | 真实调度时点/cron 组、正式注册、展示层升级、59-B 呼应升格、#519 处置 | §7「完成架构审查后再决定是否形成独立单元实现」；Owner 权限 | **留 Owner 决策**（决策卡 #2–#5） |
| O11 | 个股权威成分映射表、权威消息发布时间、真实 PIT K 线 | 无权威来源；PR #528 指数基准来源权利阻塞 | **不臆造**，标 UNKNOWN 并列入重启条件 |

## 四、Owner 决策卡

| # | 决策项 | 当前状态 | 需要的动作 |
|---|---|---|---|
| 1 | 是否合并本轮 **Draft PR** | 三段均在独立分支 `feat/u31-resonance-evidence-matrix-20270101`，逐段提交同步进度；未写 main | Owner 决定转 Ready 并合并；本轮不自行合并 |
| 2 | 是否修订「不合并总分、不排名」原始约束 | #519 Review 已明确需**单独显式 Owner 指令 + 文档化架构修订** | 未获书面修订前，任何加权总分/排名实现保持禁止 |
| 3 | 是否批准 U31 从**只读原型**进入独立单元实现/注册 | §7：先历史快照/隔离测试验证来源独立性、重复引用、分歧、缺失、输出稳定性，完成架构审查 | Owner 依据本轮负向测试与精确 HEAD CI 单独评审 |
| 4 | 审核时点与调度组（用户所述推荐后 3–4 小时） | 现有 cron 无对应组；原型只有元数据参数 | Owner 指定时点/组，另行修订 `ci/schedule_registry.py` 与 workflow |
| 5 | #519 加权版本处置 | Draft/Open、4 ahead / 5 behind、Review 要求不合并 | Owner 决定关闭或按「无排名并列证据表」重建；本轮不改动其分支 |
| 6 | 59-B 板块呼应升格 | 段 110 检查点 `evidence_chain_still_blocked`、59-C 上界 0 | 板块快照恢复后复跑 `ci/fund_attitude_promotion_evidence.py` 到 `checkpoint_ready` 且上界 >0 |
| 7 | 部署/自然运行/生产验收 | 均未发生 | 本轮无部署需求 |

## 四之二、交付与接线登记（段 114 补记）

| 对象 | 状态 | 回读证据 |
|---|---|---|
| 主仓功能分支 | 已推送 | `feat/u31-resonance-evidence-matrix-20270101`，基于 main `83003004` |
| 逐段提交 | 段 112 `af8132be`（核查+优化建议）、段 113 `42eec055`（原型+契约+蓝图+守卫+接口）、段 114（自我学习箱+交付登记） | 每段同步 PROGRESS / 蓝图一览表 / 记录 / 接口 |
| 云仓资料权威回写 | 候选分支，未合并 | `docs/u31-resonance-evidence-matrix-20270101` HEAD `ed4673b3` |
| 自我学习箱 | 13 条困难×思路×办法 | `docs/self_learning/2027-01-01-u31-resonance-evidence-matrix.md` |
| 四方规则接线 | **待办**，不制造独立绿勾 | 契约第五节清单；共享文件被 #518/#519 认领 |
| 本地验证 | 18 项守卫 OK；全量 2990 项中 3 项已登记历史 fixture 失败；preflight pass、manifest 29/0/2 | 契约第七节验收命令 |
| Draft PR | **#532**，交 Owner 决策 | `https://github.com/liyinghui0002/xiaoyi-astock/pull/532`；head `20e7cb79`，ahead 3 / behind 0、9 files；附决策卡评论 |
| 精确 HEAD CI | 1 SUCCESS / 2 基线 FAILURE | `Compare PR base and head with current main` SUCCESS；`unit-tests` Run `53056899562`、`notification-safety` Run `53056899856` 均只因同样 3 个已登记墙钟 fixture 失败（2990 tests / 3 failures），与 U31 无关 |
| CI 全绿路径 | 待 Owner 决策 | #526/#527 的 3 行纯测试夹具修复候选已验证；两个 `tests/` 文件属其已认领共享文件，本轮不覆盖 |
| 合并 / 注册 / 调度 / 部署 / 生产验收 | **均未发生** | Owner 决策卡 #1/#3/#4 |

## 五、边界声明

不改 `registry.py`/`PLANNED`/`ci/run_group.py`/`ci/schedule_registry.py`/单元代码/评分/阈值/调度组/三层白名单/cron/Secret/Runner/通知/交易/U08/`runtime-data`/共享池 JSONL；不注册 U31、不部署、不 `run_now`/dispatch/rerun/cancel；零网络、零时钟、零日历、不读 GitHub，默认 stdout 不写盘；U08 私有输出排除。原型只消费调用方指定的只读输出池、事实池与可选 U26 案例库，`--data-date` 必须由调用方提供已核实的 `YYYY-MM-DD`，缺省/非法即 bounded 状态，绝不臆造今天。

**状态分层**：大蓝图演进稿候选 / 主仓 main 权威母版 / 只读核查 / 契约已写 / 原型代码存在 / 本地测试 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 架构审查 / 独立单元实现 / 注册 / 调度 / 部署 / 自然运行 / 真实行情验收 / 生产验收互不冒充。**双负向**：并列证据矩阵不等于推荐或买卖建议；`unknown` / `insufficient_data` / `无充分共振候选` 不等于资金不认可、消息不存在或单元判断错误。
