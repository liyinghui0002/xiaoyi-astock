# 轻量协调与治理观测层：复核、认领与实施路线

- 日期：2026-12-24（北京时间）
- 仓库：liyinghui0002/xiaoyi-astock
- Issue：#68；父工单：#61
- 复核基准 main HEAD：76e69a40d9d3224a066ff68ab57cfed49f5ae602
- 分析：GPT MainAgent（基于云仓文件、Actions与PR只读回执复核）
- 状态：规划/任务认领与证据快照，不是代码上线声明。

## 1. 任务介绍
小艺已有独立业务单元、公共facts/outputs、分组启动器、watchdog、运行回执和runtime-data中转。当前主要问题不是缺少统一决策“大脑”，而是计划触发、实际启动、单元执行、事实消费版本、质量降级、状态持久化、学习案例和通知回执分散。需要轻量协调与治理观测层，让运行状态可读、缺口可见、故障可追踪，不改变各单元独立判断。

## 2. 复核范围与最新事实
已核对PROGRESS、blueprint、ERRORS、architecture、deployment、ci/run_group.py、scheduled-run.yml、Issue #61/#68、相关开放PR与schedule Actions日志。

- U01–U28代码/注册已有基础；U08持仓私有边界必须保持。
- ci/run_group.py负责分组启动、交易日/时段判定、隔离与watchdog补跑；workflow是外部闹钟和runtime-data状态中转，不是中央调度器。
- schedule恢复触发：Run 51547929347（16:44）与51549712541（16:53）均为schedule事件且workflow/job success。
- runtime-data分别save 147个文件/14.4MB与148个文件/14.6MB；CI receipt artifact分别为17751029865、17752833957。
- Run 51549712541的daily catch-up中U03失败：JSONDecodeError: Expecting value: line 1 column 1 (char 0)；U04/U05/U07/U10成功。workflow success不能代表所有单元成功。
- U05当轮fact_date=2026-12-24、symbols=5583。仍需核查不同消费者是否实际消费相同事实版本。
- Run 51547929347中U13写入25条watch、minute_ok=10，但缺少主力净流入/龙虎榜数据源；U18 replay=true，仅为盘后回放。
- 稳定fact_id/fact_version/schema/universe version、consumed_fact_ids和统一质量摘要尚未在main形成最小闭环。

## 3. 在途PR与依赖
| PR | 内容 | 分支验证摘要 | 依赖/缺口 |
|---|---|---|---|
| #62 | U26 cases.jsonl跨workflow持久化 | 53/53 | 缺真实案例生成后的下一轮restore回读 |
| #63 | U13/U14生产事实刷新 | 70/70 | 缺长期来源稳定性/生产覆盖验收 |
| #64 | watchdog生产者先行 | 76/76 | 依赖#63，需合并后schedule验收 |
| #65 | U26生命周期与60日结果 | 59/59 | 依赖#62 |
| #66 | U23–U25多阶段复盘 | 74/74 | 依赖#63，部分错误复发仍UNKNOWN |
| #67 | U27 opt-in异步outbox | 68/68 | 默认关闭；替代旧#59方向 |
| #59 | 旧通知候选 | Draft/Open | 与#67重叠，先去重，禁止双worker |

测试摘要来自PR正文；合并前必须重新核对精确HEAD、CI、依赖和生产回执。分支测试通过不等于main上线或生产验收。

## 4. 方案：先做最小只读闭环
### G1 Manifest
从registry、GROUPS、SCHEDULE_MAP和workflow配置派生单元/组/窗口/输入事实/输出类型登记。只做漂移检查，不控制执行。

### G2 Receipt Ledger
复用CI JSON、unit runs/events/selfcheck/coverage、snapshot save/restore结果，统一记录run_id、trigger、group、unit、mode、status、时间、fact_date、coverage、published、output refs、error type、snapshot/restore摘要。缺字段为UNKNOWN。

### G3 Fact Lineage
渐进增加稳定fact_id/fact_version/schema_version/universe_version，消费回执记录consumed_fact_ids。旧格式继续兼容；无ID标UNKNOWN，不要求所有单元一次性迁移。

### G4 Quality Summary
按source_available_at、collected_at、data_date、来源状态、覆盖率和消费者容忍度标fresh/stale/partial/insufficient_data/unknown。只提示，不代替单元决策。

### G5 Run/Recovery View
串联计划触发、实际schedule/dispatch、组执行、单元回执、快照保存和下一轮恢复。失败定位到对应组/单元，不阻断无依赖单元。

### G6 Learning/Notification Audit
在#62/#65/#66/#67合入并取得生产回执后，展示案例成熟度、版本、复盘结果及通知queued/attempted/accepted/delivered/failed/unknown。accepted不等于delivered。

## 5. 分期路线
### 阶段0：在途PR收敛（当前优先）
重新比较#62/#63/#64/#65/#66/#67与当前main；按依赖拆开审查，不因一个PR卡住其他独立PR。#62先处理持久化；#63提供事实生产者能力；#64基于#63处理watchdog顺序；#65依赖#62；#66依赖#63；#67取代#59旧方向。每个PR核对HEAD、改动文件、冲突、CI、main是否已包含、runtime-data和真实消费回执。

### 阶段1：治理最小可运行骨架（首版已在PR分支实现）
已新增 `ci/governance_summary.py` 只读CLI/JSON：从现有registry/GROUPS/SCHEDULE_MAP派生manifest，汇总当日CI组回执到单元级，并盘点shared_pool facts元数据；不读取单元SQLite、不读取U08目录、不导出facts payload。缺失的fact_id/fact_version/consumed_fact_ids标UNKNOWN。新增3项测试覆盖单元级失败可见、U08排除、当日日期不冒充已验证新鲜度。初始HEAD `19e20e3d61484cfa07d549e988c6eb4347eb62ca` 的Run `51551991378` / Job `159326040901`全量55项成功；修正CLI末尾换行后的最终HEAD `b03be64802a82455817c1a0bbe5b644e997ac14d` 的Run `51552201829` / Job `159326732509`再次全量55项成功，3项治理测试全部执行通过。随后将只读CLI接入scheduled-run的always()+continue-on-error观测步骤，输出GitHub Step Summary并附加到既有CI receipt artifact；观测失败不会阻断单元或runtime-data保存。该接入仍在PR分支，尚未合入main。代码/工作流精确HEAD `460b7f32433d429c81efb0033807fb93adbdbebd` 的Run `51552618445` / Job `159328094395`全量56/56成功，4项治理测试全部执行通过；其后仅文档回写，当前PR HEAD为 `75a9e76d1e0f40c550ca14f4df770a2f91f6ae38`。生产观测仍待合并后首次真实schedule回执。

### 阶段2：事实血缘和质量标签
facts渐进补fact_id/version；消费者逐步记录consumed_fact_ids。旧格式继续可读，缺字段UNKNOWN；生产者best-effort前置，失败不阻断无依赖消费者。

### 阶段3：治理摘要、学习和通知对账
加入案例生命周期、错误复发、通知outbox状态；展示证据和样本量，不自动调整策略。通知先mock验收；真实发送另行授权并配置Secret。

### 阶段4：持续运行与历史观察
持续核对schedule、watchdog、runtime-data save/restore、案例持久化和故障复发。历史回放区分公开历史重建与系统当时真实消费记录，禁止未来信息泄漏。

## 6. 任务认领
GPT接手#68的只读治理观测层规划与阶段推进，不另开重复任务，不把Issue挂单当作完成。优先完成阶段0依赖复核，并行搭建只读治理摘要，再逐步补事实引用和质量标签。每次回写后回读PROGRESS、本文、HEAD、CI和运行回执。

## 7. 防漂移规则
- 治理层不是中央门禁、评分器、决策器或中央数据库。
- 不覆盖U01–U28结论，不更改策略阈值/权重，不自动下单。
- U08私有持仓不进入公共Runner、shared_pool、runtime-data公共快照、案例共享箱或通知outbox。
- workflow/job success ≠ 所有unit success；unit success ≠ 有效候选；发布成功 ≠ 数据真实完整。
- schedule ≠ workflow_dispatch；normal ≠ replay；CI通过 ≠ main合并 ≠ 生产连续运行验收。
- source_available_at、collected_at、data_date、consumed receipt分开；事后重建不能冒充当时系统已采集/消费。
- accepted ≠ delivered；没有回执标UNKNOWN。
- 失败后定位根因、保留失败证据；不因一个细节阻塞整体可运行进度。

## 8. 本轮未执行
未合并PR，未修改main生产代码/策略/阈值/cron/Secret；未启用真实通知；未触碰U08私有持仓。


### 入口路径经验补充
将脚本接入Actions时，必须按实际命令（直接脚本执行/模块执行）验证sys.path与工作目录；测试模块可导入不代表CLI入口可导入。治理CLI已显式注入仓库ROOT，并增加从仓库外目录启动的子进程回归测试。


## 阶段0并行PR回执快照（2026-12-24）
- #62 HEAD 7db01d0，53/53 SUCCESS；#63 HEAD 10c745d，70/70 SUCCESS；两者均基于当前main独立分支，生产验收缺口仍在。
- #64 HEAD 49845ca，76/76 SUCCESS，依赖#63；#65 HEAD 8f18564，60/60 SUCCESS，依赖#62；#66 HEAD 1aa61f7，74/74 SUCCESS，依赖#63。
- #67 HEAD 866bc04，68/68 SUCCESS，默认关闭，取代旧#59方向。
- #69治理观测首版代码/工作流HEAD 460b7f3，56/56 SUCCESS，Ready/mergeable但未合并。
- CI通过只证明对应分支测试通过；生产运行、runtime-data跨workflow回读和通知送达仍分别验收。

## 2026-12-24 续接复核：精确PR HEAD、CI、Review与认领状态

本次重新读取7个PR元数据、各自精确head SHA、对应workflow run/job、review列表及Issue #68评论。

| PR | 精确HEAD | Run / Job | 测试结果 | 当前状态 |
|---|---|---|---|---|
| #69 | `8c76e2f06b50a37ec73961dbe19553cae66f5c70`（本次复核起始HEAD；后续文档回写后的最新HEAD以PR元数据/Issue #68最新回执为准） | 51552946599 / 159329171717 | 56/56 SUCCESS，job日志确认 | Ready；main base；mergeable；未合并 |
| #62 | `7db01d098774ab424ace29c62648199ec2586dd5` | 51536906806 / 159276252825 | 53/53 SUCCESS | Draft；独立main分支 |
| #63 | `10c745dd0d7b9b88ac0e2cd221346293ced09e9d` | 51536933371 / 159276340559 | 70/70 SUCCESS | Draft；独立main分支 |
| #64 | `49845ca4792739ccbed05bc162e4a5621c743e62` | 51537279692 / 159277461693 | 76/76 SUCCESS | Draft；依赖#63 |
| #65 | `8f18564bdcd7fc7baa4d925846056e8a36231c7e` | 51538752291 / 159282273478 | 60/60 SUCCESS | Draft；依赖#62 |
| #66 | `1aa61f789b4ca293f764aed6b90667386d91477a` | 51538827774 / 159282511415 | 74/74 SUCCESS | Draft；依赖#63 |
| #67 | `866bc04fd4c75b492c9d3ce7474aef1a18651a59` | 51538398851 / 159281127278 | 68/68 SUCCESS | Draft；独立main分支；默认关闭，替代#59方向 |

### 本次复核结论与经验
- 七个PR当前均open、merged=false、mergeable=true；#69 Ready，其余六个仍Draft。七个PR的review submissions均为空且未请求reviewer。mergeable不是review批准。
- #68仍open、assignees为空；认领依据是评论#8027484080的明确认领记录。报告时必须区分“评论认领”和“正式assignee指派”。
- 对#69当前HEAD另取对应CI Run 51552946599 / Job 159329171717并读取job日志，确认Ran 56 tests / OK。#65/#66的最新HEAD回执属于push事件，不应因pull_request事件查询为空就误判为没有CI。
- 没有失败回执，无需重跑或修代码。历史U03 JSONDecodeError仍是单独待定位项。
- 新增执行规则：查询某SHA的CI时，按PR元数据确认head SHA后，同时核对pull_request与push事件；若无run，不能直接判定未测试。对当前HEAD优先找精确SHA对应run，再读取job步骤/日志核实测试数量。
- 新增状态规则：PR状态至少拆分为open/merged、draft/ready、mergeable、review、CI、生产运行、跨workflow恢复七个维度；任何一个维度成功都不能代替其他维度。
- #62/#63是独立父线；#64/#66依赖#63，#65依赖#62；#67独立但必须与旧#59去重。等待父PR review时，继续其他无依赖任务，不空等。
- 本轮未合并任何PR，未改生产策略/阈值/cron/Secret，未启用真实通知，未触碰U08私有持仓。#69生产schedule观测和其他PR各自生产验收仍未完成。


## U03失败诊断经验补充（Run 51549712541）

- 生产schedule Run 51549712541 / Job 159318481401日志确认：U03失败为JSONDecodeError: Expecting value: line 1 column 1 (char 0)；同组其他单元继续成功，workflow/job成功并保存runtime-data，说明局部失败隔离有效，但不能将组级成功视为U03成功。
- 排查代码发现诊断链路丢失：UnitBase.run()曾生成traceback，但持久化时排除traceback；ci/run_group.py::run_units()生成公开group receipt时再次只选固定字段，因此Actions日志只有异常摘要。
- JSONDecodeError候选路径包括market_all事实JSON读取，以及Sina K线fetch_json()解析；由于没有stack frame，二者无法区分。根因必须保持UNKNOWN。
- 新增经验规则：异常定位至少保留脱敏的最后异常帧（repo相对路径、函数、行号）和异常类型；不输出完整请求头、凭据或不必要的原始payload。异常观测字段应有回归测试，并确保单元隔离不受影响。
- 本轮仅完成日志和代码路径审计，未修复U03、未重跑生产单元。后续先修诊断可见性，再用隔离fixture复现，不做猜测性吞异常。


## 通知PR去重经验补充：#67 vs #59
- 实际读取两个PR改动路径后，#67与#59有9个共同文件路径；#59相对当前main diverged（ahead 24 / behind 3）且mergeable=false，#67基于当前main、68/68 CI成功、Draft、默认关闭。
- 不因文件名相同就机械合并，也不同时部署两个worker。当前优先审查#67的当前mainline移植实现；#59保持旧候选状态，除非明确确认替换和审计完成，不自动关闭/合并。
- PR去重至少比较base SHA、ahead/behind、改动文件交集、实际实现差异、CI和生产安全开关；同名功能不代表代码等价。


## 2026-12-24 17:26 续接回执与CI精确性规则
- 每次复核必须先刷新PR元数据，再按当前head SHA读取check-runs；不能把PR最新状态和旧run混为一谈。
- CI查询需兼顾pull_request与push事件；某些子PR（如#65/#66）当前HEAD的有效run由push触发。事件查询空结果不是无CI证据，应改查该SHA的check-runs。
- 历史失败必须绑定其head SHA。#66旧提交 `8349f1582aba8ef90030774be7df7c351ce16ece` 的Run `51538669374`失败，不影响当前HEAD `1aa61f789b4ca293f764aed6b90667386d91477a`的Run `51538827774`成功结论。
- #64/#67存在同SHA重复unit-tests回执，应同时保留run ID，不只取列表第一条；状态统计按SHA、事件、run尝试分别记录。
- 依赖关系以PR base.ref/base SHA实证：#64/#66依赖#63，#65依赖#62；等待父PR时继续独立任务。Review、mergeability、CI、生产运行、跨workflow恢复分别记账，不能相互替代。
- 本轮当前HEAD CI全通过，无需重跑；未合并PR，未触碰生产策略、阈值、cron、Secret、真实通知或U08。


## 历史CI失败复盘：U24 pending与unavailable状态边界
- 读取PR #66旧HEAD `8349f1582aba8ef90030774be7df7c351ce16ece` 的Run `51538669374` / Job `159282003376`日志，失败测试 `test_missing_pick_date_history_remains_pending`断言期望`pending`，实际为`unavailable`；74项中仅此1项失败。
- 后续当前HEAD `1aa61f789b4ca293f764aed6b90667386d91477a`对应Run `51538827774`为74/74 SUCCESS，且中间提交标题为“distinguish expired U24 history from pending cases”。因此旧失败已在后续HEAD测试通过，但不能只凭提交标题断言代码审查完成。
- 新规则：缺少pick-date历史、观察窗口尚未成熟应保持pending；只有明确超过可用期/确认不可恢复时才归为unavailable/expired。测试应分别覆盖两类生命周期，避免把“尚无证据”压成终态。
- 本次只读日志并核验当前HEAD CI；未重跑旧提交、未改业务策略或生产运行参数。


## 2026-12-24 17:50：G3事实消费回执与G2治理视图契约对齐

### 发现
PR #70 的 UnitBase 回执使用 `consumed_facts`（对象数组，含fact_id/fact_version/质量与时间元数据），而PR #69首版治理摘要只查找旧提案字段 `consumed_fact_ids`。如果不对齐，生产单元即使真实记录了事实消费，治理视图仍会显示UNKNOWN，形成“底层已记账、上层看不见”的假缺口。

### 修复
- 治理摘要同时兼容新`consumed_facts`和旧`consumed_fact_ids`。
- 对新格式只投影白名单元数据：fact_id、fact_version、kind、data_date、collected_at、source_timestamp、source、quality_status。
- 不复制事实payload；不从缺失字段推断空列表；显式空数组表示本轮没有记录到消费事实，缺失字段继续UNKNOWN。
- 同步暴露脱敏error_type/error_frame，供后续失败观察使用。
- 新增两项测试：新字段消费、payload排除、异常帧；旧字段兼容、缺失UNKNOWN。

### 验证
- PR #69代码HEAD `9214547ec8df09827abdc96f9f103af05f42a966`，Run `51558932795` / Job `159349031726`：58 tests成功。
- PR #70 HEAD `ddeebdc4956417292640dc247f0c668f189246d8`，Run `51558529830` / Job `159347677817`：60 tests成功。
- 上述仍是PR分支CI；未合并、未生产验证。

### 可执行经验规则
1. 跨PR契约不能只按设计文档对齐，必须读取生产代码实际写出的字段名和类型。
2. 数据生产者与治理消费者应使用同一真实字段契约；若兼容旧字段，必须有正反例测试。
3. “字段缺失”与“显式空列表”语义不同：缺失=UNKNOWN，空列表=本轮无消费记录。
4. 汇总层只投影白名单元数据，绝不复制原始事实payload。
5. PR文件交集和base SHA必须纳入集成计划；单PR mergeable不代表多PR合并顺序安全。


## 18:36 经验规则：PR dirty状态必须刷新后再深挖
- `mergeable_state=dirty`是某一时刻的集成快照，不可直接当作持续阻塞。先刷新PR head/base，再compare当前base...head。
- 若compare为ahead、behind=0且mergeable_state=clean，立即关闭“落后/冲突”诊断分支，不再围绕旧dirty快照反复追查。
- 多PR集成状态应批量并行核对：base SHA、head SHA、ahead/behind、文件交集、依赖关系、精确HEAD check-runs、Review和生产验证分别记账。
- CI通过只证明该HEAD的测试通过；不代表Review、合并、生产运行或跨workflow恢复完成。
- 一个PR等待Review时，继续其他独立PR与诊断任务；预约回执仅是补充，不得成为推进主路径。


## 2026-12-24｜PR #69与G3父分支集成复验
- #69不是独立于#70的平行实现：治理摘要消费UnitBase实际输出的`consumed_facts`和脱敏`error_frame`，因此先将已通过60项测试的#70分支作为第二父提交，再叠加#69专属治理代码与workflow观测步骤。
- 同步commit：`cb0d142404dab04d3ba07794564bc780c45a2373`；父提交为#69原HEAD `2ee2276a6feee321d1843c7bdcc69ba59c3c22af`和#70 HEAD `b742e4765e80972b07087ff1680cbc46c04ca4ab`。当前main是该提交祖先（ahead 77 / behind 0）。
- 对共享文档做内容级合并：PROGRESS保留双方历史与最新#70回执；blueprint同时保留G3事实契约和只读治理边界；receipt规则补入公开摘要异常文本脱敏经验。工作流文件只叠加PR新增观测步骤/测试路径，不覆盖main已有cron和schedule配置。
- 精确HEAD Run `51583659827` / Job `159431644868`：67 tests SUCCESS。覆盖新/旧事实消费字段、UNKNOWN与空列表语义、payload排除、原始异常URL/token不进入治理摘要。
- 经验：下游治理PR应堆叠在已验证的数据生产者契约之上；生产workflow的变更必须逐行对比当前main，避免旧分支覆盖新的cron/schedule；治理步骤必须continue-on-error，不能阻断业务单元与runtime-data保存。
- 状态边界：#69仍Open/mergeable、未合并、无独立Review；真实schedule回执与runtime-data观察产物尚未验收。
