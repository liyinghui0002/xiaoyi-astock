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
