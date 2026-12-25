# 全小艺运行规则与门禁复核登记（2026-12-25）

## 审计基准
仓库liyinghui0002/xiaoyi-astock；main基准SHA bba3062465d80ae52e9c2b90e598ab2eaf7146d3。回读AGENTS、PROGRESS、ERRORS、blueprint、architecture、deployment、ops-security、workflow、registry、28个unit实现、core/unit、calendar、clock、run_group、CLI和现有测试。此为代码/配置静态审计，不声称本轮已完成所有生产运行证据审计；未访问U08私有状态或Secret明文。

## A. 正确规则/机制（保留）
1. AGENTS禁止中央业务接管/新增全局门禁，要求先读进度、错误、蓝图、跨仓库架构和部署。
2. architecture规定单元独立、失败隔离、共享池只读、测试/生产库池隔离、U08私有数据不进入公共Runner。
3. UnitBase.expected_phases默认None，时段门禁是单元可选项，不是统一实时行情启动门禁。
4. U18/U20/U21存在非实时窗口复盘口径；U17竞价窗口限制是单元专属业务窗口。
5. U13缺失/不新鲜资金事实可降级或标insufficient_data，只影响该单元。
6. afterhours已有严格生产验收与catchup/watchdog观察；组回执、phase和单元输出必须分开判读。
7. ReplayContext限制未来事实和无fixture网络访问，保留点时完整性。
8. U08私有持仓、通知外发、Secret、真实交易和生产触发器保留授权边界。

## B. 问题/缺口登记
### GATE-001｜非交易日总入口错误拦截test（本分支已修候选）
原ci/run_group.py对normal/test共用非交易日拦截，导致周末/法定休市日test整组skipped。根因是交易日生产保护未区分运行模式。现改为仅normal受保护，test继续使用隔离库/池；新增周末test可进入run_units、normal仍skipped两项测试。状态：候选，待精确HEAD CI，未合并。

### GATE-002｜UnitBase未知mode可能落入生产库（已有候选，不重复造轮）
main的UnitBase只对mode=test选择测试库，其他任意mode可能落入state.sqlite。已有PR #93/E-103候选在创建目录/SQLite/lock前拒绝normal/test以外模式，报告143项CI通过但仍Open未合并。本轮不重复实现。

### GATE-003｜force可绕过非交易日与单元phase保护
run_group --force绕过交易日保护并写入ignore_phase；deployment称调试用，但手动workflow也暴露该输入。属于操作语义缺口。本轮不改生产workflow；后续需限定隔离测试或Owner批准诊断，并记录审计回执。

### GATE-004｜自然schedule可靠性缺口
main有afterhours/watchdog schedule；历史Artifact曾未观察到15:10 afterhours及后续watchdog回执。PR #89的同平台第二触发点只能降低单事件丢失风险，不能保证平台整体调度不丢。状态：待自然schedule证据；外部cron未授权不配置。

### GATE-005｜闭市/模式回归矩阵不完整
已有calendar、replay、afterhours、unit-specific tests，但缺少周末/法定假日×normal/test×group/单元×数据缺失×U08排除的完整组合。先补最直接入口回归，其余增量补齐，不能引入全局质量门禁。

### GATE-006｜文档状态漂移
PROGRESS/README/deployment包含不同日期的历史规则、自动schedule待验证记录和后续回执，容易把历史状态当现状。需要保留历史并明确标注当前状态，不能覆盖原始运行证据。

## C. 永久防复发规则
1. mode、trade_day、phase、freshness是四个独立维度，不得混成总启动门禁。
2. 开发/测试/历史回放在闭市、周末、法定休市日必须可启动；模拟/历史/缓存/fixture须标注并隔离生产库/池。
3. normal生产可按交易日/业务时段保护；限制仅作用于需要该时段/数据的单元，不阻断其他单元。
4. 单元缺事实只影响本单元coverage/status，不向上传播成整组/全系统停机。
5. force/debug override不得无审计绕过生产保护；生产触发器和外部副作用须Owner授权。
6. 每个门禁有正例、负例、边界测试；最终状态绑定精确SHA和Actions logs。
7. 分开记录文档规则、代码实现、自动测试、自然schedule、单元回执、数据质量、生产验收。
8. 用户纠正须同步总规则、启动调用口、项目错误档案、学习索引、进度板并逐文件回读；无平台hook时明确为会话级主动纪律。

## D. 仍需核查
28个单元缺facts是否仅局部降级；全部workflow的schedule/dispatch/job-if/checkout-ref/permissions/artifact/mode；cron动态路由边界；各单元expected_phases/uses_facts/网络/replay/事实日期映射；连续自然schedule与afterhours回执；registry aliases、snapshot allowlist和U08排除一致性。

## E. 本轮边界
仅修非交易日test入口、回归测试和登记文档；不改生产cron、Runner、Secret、外部通知、交易策略/阈值、U08私有状态。未合并；CI和生产回执待验证。


### PR #97 精确代码/测试HEAD回执
- 代码/测试HEAD b8673901174057a33d2e2cc6d846b167032f559b；GitHub Actions Run 51802518095，Job 160148775759，event=pull_request，unit-tests job及所有可见steps均SUCCESS。
- workflow执行python -m unittest discover -s tests -v；Run/Job元数据未返回测试数量明细，因此只记录job success，不编造测试总数。
- CI仅证明该PR精确HEAD的隔离单元/回放测试通过，不证明自然schedule、生产数据或afterhours运行成功；PR #97仍Open/未合并。


### GATE-007｜临时盘中真实行情观察workflow固定检出旧分支（已有PR候选，不重复）
- 两个temporary-intraday-live-observation workflow固定checkout gpt/p0-fact-lineage-20261222，可能与当前main代码不一致。
- PR #96已提出checkout github.ref_name、补齐当前main脚本、mode=test、U08排除和生产状态零写入断言；本轮不重复实现。PR #96仍Open，需按精确checkout SHA审查。

### GATE-008｜watchdog注释错误宣称对GitHub schedule丢失免疫（本分支更正）
- scheduled-run.yml原注释称对GitHub schedule延迟/丢失“免疫”，但watchdog本身也依赖同一GitHub schedule平台。
- 已更正为“降低单个触发事件丢失风险；不能免疫平台整体延迟/丢失”，不改cron和执行逻辑。

### GATE-009｜workflow_dispatch test模式仍restore/save生产runtime-data并提交报告（本分支修复候选）
- scheduled-run.yml允许mode=test且描述为测试库/不中转，但restore、save和reports提交步骤此前无条件执行。snapshot.save会push runtime-data；U27会把test pool结果写入同日reports文件，报告提交步骤可能将测试简报推回main。
- 修复候选：仅workflow_dispatch + mode=test跳过runtime-data restore/save和reports提交；schedule与normal dispatch保持原行为。Artifact回执步骤保留。
- 新增三项workflow隔离测试，分别验证test dispatch跳过restore、save和main报告提交；待精确HEAD CI。


### 2026-12-25 PR #97 最新验证回执
- 最终代码/测试/工作流HEAD：15a85455b795b74f2533d64fb348279c1212806a。
- Actions Run 51803421903 / Job 160151680235，event=pull_request，unit-tests SUCCESS；checkout、历史证据staging、unittest discover步骤均SUCCESS。
- 此后仅同步本段进度文字，不改代码/测试/工作流；若后续再改上述文件，必须重新绑定新HEAD验证。
- PR #97 Open、未合并；CI通过不代表生产schedule/真实行情/afterhours验收通过。


### GATE-003｜force可绕过normal生产保护（本分支新增修复候选）
- 证据：run_group的--force可绕过交易日总入口并向每个单元设置ignore_phase；workflow_dispatch允许mode=normal与force=true组合，可能在闭市写入生产库。
- 修复：参数解析后、ensure_dirs/任何单元启动前，拒绝normal + --force；force仅允许mode=test。normal生产日历与单元时段保护不可被调试参数绕过。
- 回归：新增normal+force在创建目录前被拒绝的测试；现有test闭市可运行、normal闭市保护继续保留。
- 状态：PR #97候选，待新精确HEAD CI；未合并。


### 2026-12-25 GATE-001/003/009最终代码与测试回执
- 代码/测试/工作流HEAD dcf1d2075af34ec9d6db210226746bec95e63b77；Actions Run 51803967585 / Job 160153384347，event=pull_request，unit-tests SUCCESS，所有可见steps SUCCESS。
- 覆盖改动：非交易日test继续执行；normal闭市仍保护；normal+force在ensure_dirs前拒绝；workflow_dispatch test跳过runtime-data restore/save与main报告提交；watchdog注释纠正同平台残余风险。
- unittest discover执行成功；API未暴露测试数量，故不编造总数。
- PR #97仍Open/未合并；本回执只证明该HEAD的自动测试，不证明生产自然schedule、真实行情或afterhours成功。


### 文档同步与审计边界更新
- docs/deployment.md已同步normal/test/force语义：test闭市可运行，test dispatch跳过生产runtime-data restore/save与reports提交，normal+force拒绝；生产cron与Runner未改。
- 本轮已逐份回读全部7个workflow文件；静态workflow入口/checkout/mode/权限核对已完成。仍待动态cron路由边界测试、28单元所有缺事实降级路径逐项负例、生产自然schedule回执。


### GATE-010｜U17集合竞价窗口限制（合理的单元专属边界，保留）
- 证据：U17在非auction/premarket时返回skipped，且只在9:15–9:30窗口使用实时行情；U17的职责是竞价观察，不能把盘后日线open-gap代理冒充真实竞价盘口。
- 分类：不是全局启动门禁，也不是本轮缺陷；属于合理的单元业务时段边界。
- 闭市全量test group启动时，U17可产生单元级skipped receipt，不得因此阻断同组其他单元。若未来要历史竞价复盘，应新增明确的历史竞价数据源/fixture并标注replay，不得拿普通日线开盘价伪装竞价快照。


### 2026-12-25 GATE-010补充测试精确HEAD回执
- 代码/测试/工作流HEAD 160f766a1558ae4633f0f18cddc610ee9c653a55；Actions Run 51804828197 / Job 160156144851，event=pull_request，unit-tests SUCCESS，所有可见steps SUCCESS。
- 新增U17闭市局部skip边界测试，确认它不调用实时行情；U17仍按业务职责只在竞价窗口运行，闭市skip不阻断其他单元。
- 该回执仅证明隔离单元/回放测试通过，不证明生产自然schedule或真实行情生产运行成功；PR #97仍Open/未合并。


## GATE-005逐单元静态复核补充
- 27个公开单元缺失依赖事实时按本地insufficient_data/partial/skipped降级；U08仅核对公共Runner排除，不访问私有数据。
- 具体输入依赖、分组映射和动态验证缺口见`docs/self_learning/2026-12-25-closed-market-28-unit-matrix.md`。
- 本次为静态逐文件审计，不声称27单元闭市动态全量运行已通过。
