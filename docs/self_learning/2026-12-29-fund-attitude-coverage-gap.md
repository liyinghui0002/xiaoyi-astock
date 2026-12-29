# 自我学习档案：2026-12-29｜资金态度证据覆盖缺口核查与只读观测（FUND_ATTITUDE_004）

- **对应规则**：FUND_ATTITUDE_004（blueprint §44）；核查与迭代建议报告 `docs/audit/2026-12-29-fund-attitude-gap-check-and-iteration-plan.md`
- **交付范围**：`ci/fund_attitude_coverage_audit.py` + 15 个测试 + PROGRESS 第五十五段 + 蓝图 §44 + 接口清单登记 + 本档案；全量 931 tests OK、preflight pass、真实回执实证完成。
- **状态**：候选分支/Draft PR 阶段，未合并 main、未部署；只读观测层，非生产验收。

## 1. 任务定位与前情

用户关键词「继续」触发断点续传，并指定"先做资金态度这个单元"。核查确认资金态度前三段
（FUND_ATTITUDE_001/002/003，PR #302/#303/#304）已合入 main，`core/fund_attitude.py`
五态判定、U19 复核加减分、六策略单元只读标注、行业板块呼应四态标注齐全，测试 896 OK。
**照字面"再做一段资金态度"会变成重复开发**；本段先查真实运行实绩再决定落点。

## 2. 核查阶段的关键发现（决定设计的事实）

1. 首个携带 003 coverage 字段的真实回执只有 1 份：
   `runtime-data:data/logs/ci_intraday_20261229_172433_756552_52490623668.json`
   （17:24:33 +08，intraday/afterhours，done）。
2. U19：`fund_attitude_insufficient=10`，其余四态 0；`sector_flow_available=false`、
   `sector_alignment_annotated=0` → 三段能力在生产回执里**零有效证据输出**，
   §40 的加减分公式实际未被触发。
3. U13：symbols=44、`fund_flow_fact_available=true`；U14：market_all partial、
   data_date=null、date_basis=cross_source_sampled。
4. 根因线索（§40.4 已预警）：U13 `flow_fetch_limit=5` 轮转 + `watch_symbols=[]`，
   与 U19 `max_symbols=10`（各单元 recommend/candidate 前 10）不对齐；
   缺窗口按 16.4 铁律如实 insufficient_data，不补零、不用量价代理。
5. 私仓 `ERROR_BOX.md`/`SUCCESS_CASES.md`/`FAILURE_INDEX.md` 无
   `fund_attitude`/`资金态度`/`sector_flow` 条目：三段踩坑经验只留在公开仓自学习档案，
   跨平台经验尚未回流。

## 3. 困难与解决思路、解决办法（本段实录）

### 困难一：断点续传起点判断错（PROGRESS 倒序）

- **现象**：初次 `tail PROGRESS.md` 看到的是 12-27 旧段，差点把 12-27 状态当当前状态；
  而最新段插在**文件顶部**。
- **解决**：`grep -n '第五十[二三四]段\|FUND_ATTITUDE'` 定位段号 + 读文件头部 +
  用 GitHub API 回读 main `c3f49c23` 与最近 15 条提交交叉确认。
- **教训**：状态文档倒序时，"最后一行"是历史；起点必须以实时 main SHA + 顶部段 + as_of
  三重核对（DOCUMENT_AUTHORITY_INDEX 的 CURRENT_SNAPSHOT 规则）。

### 困难二：用户方向与已实现能力冲突，险些重复开发

- **现象**：用户说"先做资金态度"，但资金态度已做三段；§42.5 还有 5 项待办，
  随便挑一项（概念板块/盘中单元）都会继续扩"空标注面"。
- **解决**：先做现状缺口核查，用真实回执把"代码在、证据不在"钉死，把本段重新定位为
  "**覆盖缺口可观测化**"（只读审计），把"接通覆盖"作为需 Owner 决策的下一段。
- **教训**：断点续传先对账再认领；"继续做某单元"应翻译成"该单元当前最缺的证据/能力"，
  而不是"再加一段同类代码"。

### 困难三：真实运行效果不在主仓 clone 里

- **现象**：`sector_flow_available` 等值只存在于 `runtime-data` 分支的 `data/logs`，
  本地 clone 只有 main；直接搜主仓找不到 003 的运行效果。
- **解决**：`git fetch --depth 3 <remote> runtime-data:refs/remotes/origin/runtime-data`，
  `git grep -l '<字段名>' origin/runtime-data -- 'data/logs/*'` 精确定位到唯一回执，
  `git show` 读取并用 Python 解析 coverage；未复制整分支、未改 runtime-data。
- **教训**：跨分支状态要看精确 ref + 文件名模式（含后缀回执），别把主仓目录当全系统状态。

### 困难四：净化回执的"缺失"不等于"失败"

- **现象**：U13 回执只有 3–4 个 coverage 键，`fund_flow_fetch_succeeded_symbols`
  等 7 项 fetch/history 明细全无；若按"缺失=采集失败"会得出错误结论。
- **解决**：识别到 `ci/snapshot.py _safe_ci_coverage` 白名单净化（公开 runtime-data
  边界），审计输出 `observable_optional_fields` / `unobservable_optional_fields`，
  缺失值一律 None 并在建议里明写"不得据此推断采集成功/失败或历史覆盖"。
- **教训**：公开持久化回执是**净化后视图**；新增审计必须先声明可观测性边界，
  与 U29 阶段5 "coverage 标量键静默丢弃" 是同型坑的镜像面。

### 困难五：回执加载口径差点出现第二套实现

- **现象**：审计需要按窗口读 `ci_*.json`，易顺手重写一套（文件名后缀、started_at 窗口、
  坏 JSON 跳过），与 `unit_health_dashboard` 已有实现语义漂移。
- **解决**：直接 `from unit_health_dashboard import load_receipts`，
  复用单一回执读取源（S-08② 单一语义层原则），新脚本只做汇总与缺口判定。
- **教训**：只读审计也要复用既有加载器；"只读"不构成复制解析逻辑的理由。

### 困难六：共享文件并发写入与章号冲突（PR #305）

- **现象**：Draft PR #305 同时改 `PROGRESS.md`（末尾追加）与 `docs/blueprint.md`
  （194 行后插入 + 末尾追加），且其新增"第四十二章"与 main 已有
  「四十二、板块资金呼应只读标注」**撞号**；本段新章节先插在 §43 之前，
  出现 42→44→43 的章序倒挂。
- **解决**：本段 PROGRESS 插顶部、blueprint 章节移到文件末尾（42→43→44 顺序正确），
  在新章开头显式注明 #305 撞号与重编要求，并把合并顺序/G5/G6 登记进报告与 Owner 决策卡，
  不擅自改 #305 或合并任何 PR。
- **教训**：共享文档"单写者"要靠位置选择 + 显性冲突登记；章号/一览表属权威索引，
  新增章节前必须回读开放 PR 的文件清单与 patch（E-156 精确路径过滤器同源思路）。

### 困难七：PAT 分段凭据与仓库中转的安全处理

- **现象**：用户分三段给出 GitHub PAT，若明文拼接进命令回显、日志或仓库文件即泄露。
- **解决**：三段用 shell 变量拼接后写入受保护的本地临时文件，后续命令只引用变量/文件；
  clone/push 用 `https://x-access-token:$TOKEN@...`，不回显 token；
  全部成果写入候选分支，不写入任何仓库文件、日志或提交。
- **教训**：延续 `2026-12-29-fund-attitude-u19.md` 的"PAT 分段受控拼接"经验，
  并在自学习档案中重复强化：凭证不进仓库、不进日志、不进提交。

### 困难八：回执层级混淆风险

- **现象**：931 tests OK、preflight pass、真实回执实证都在本段出现，
  容易被写成"资金态度已上线/已验证有效"。
- **解决**：所有结论带层级标签——本地沙箱单测 / 本地治理自检 / 静态只读回执观测；
  明确不等于单元动态运行、自然 schedule、真实行情质量或生产验收。
- **教训**：沿用 AGENTS 回执分层规则，报告与 PROGRESS 段同步标注，避免"CI 成功=生产运行"。

## 4. 可复用结论

1. **先证据后功能**：能力上线后若真实回执显示零产出，下一段应做"缺口可观测化"，
   而不是扩标注面或升格评分；"只读观测 → 接通覆盖 → 复核运行效果 → 再升格"
   是可固定的分段次序。
2. **审计三件套**：复用单一加载器、声明可观测性边界、输出分级 gap 状态与只读建议；
   默认不写盘，显式 `--output` 才写本地报告。
3. **双仓留痕**：业务仓 `docs/self_learning/` 存实施实录，私仓问题箱/成功案例
   用于跨平台经验回流；当前私仓无资金态度条目，后续需按
   `LEARNING_CAPTURE_TEMPLATE.md` 的最小字段补索引，不复制业务专属内容。
4. **Owner 决策边界**：任何改生产采集面、加减分、通知、调度、Secret 或合并部署的动作
   都写成决策卡，候选代码/Draft PR 与"已授权执行"严格分开。

## 5. 防复发 checklist（提交前）

- [ ] 状态起点：实时 main SHA + PROGRESS 顶部段 + as_of 三重核对。
- [ ] 缺口认定：先查真实回执实绩，再决定"加功能 / 接通覆盖 / 只观测"。
- [ ] 新增 coverage 键 → `governance_summary` + `snapshot` 双白名单（本段未新增，故免）。
- [ ] 新增只读审计 → 复用 `load_receipts`；缺失字段登记 unobservable，不猜测。
- [ ] 共享文件：回读开放 PR 文件清单/patch，选择低冲突插入位置，登记合并顺序与章号冲突。
- [ ] 每段同步 PROGRESS、蓝图、接口清单、自我学习档案；结论标注回执层级。
- [ ] 凭证：不进仓库/日志/提交；合并与部署留给 Owner 明确授权。

## 6. 未解决/移交后续

- Owner 决策卡 5 项（合并部署、覆盖接通方式、快照诊断/备用源、§42.5 优先级、
  #305 合并次序与章号重编）见核查报告第五节。
- 段 56–60 分段表见报告第四节；建议下一轮「继续」先取 Owner 对段 56 的授权。
- 私仓 `ERROR_BOX.md`/`SUCCESS_CASES.md` 的资金态度经验回流尚未完成（G8）。
- 既有 U19 `tencent_minute` 回放时序违规修复（§42 学习档案第 5 节遗留项）保持独立小修段。
