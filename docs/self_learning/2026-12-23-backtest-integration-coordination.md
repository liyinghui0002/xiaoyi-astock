# 小单元回测机制与多PR集成协调图

- 日期：2026-12-23
- 目的：让接手的AI、模型、开发者和单元维护者先理解现有分支依赖与重叠，再决定从哪里继续；避免重复开发、错误合并、父子PR漂移和把CI误当生产验收。
- 本文是集成路线与状态快照，不替代各PR最新状态。每次接手必须重新读取GitHub PR head/base、文件清单、最新Actions和main的PROGRESS/ERRORS。

## 一、不可改变的业务分工

1. 首要目标：尽可能提前发现龙头、妖股头部。
2. 头部暂不明确时：尽早发现候补龙、补涨龙、潜在接力者。
3. 发现后持续跟踪生命周期；分歧、情绪延续、接力、二波、退潮是辅助研究，不替代提前发现。
4. U28是独立反向发现、低位预布局和遗漏补漏单元，重点使用小单元回测机制；不是事后复盘单元。
5. 小单元回测机制是共享研究基础设施，U01–U27均可独立调用，不新增U29，不建立中央评分/否决器。
6. U26承接小艺A股业务案例、归因、OutcomeLabel、实验版本和效果学习；GPT全局工作方法学习保持独立。
7. 所有历史输入按as_of和证据等级管理；未来结果只能进入独立OutcomeLabel。缺失数据标UNKNOWN/PARTIAL，不阻塞其他独立任务。

## 二、当前PR与依赖关系快照

| PR | 作用 | 当前关系/状态 | 主要重叠与协调要求 |
|---|---|---|---|
| #39 | 总蓝图、U26学习闭环、多单元研究职责文档 | Draft，base main | 与#42/#38在README、PROGRESS、ERRORS、blueprint等文档路径重叠；文档整合时必须保留双方新增内容 |
| #42 | PR #35主线恢复与独立单元基础，作为父线 | Draft，base main | 父线；包含U01–U27多个单元、registry、同步回放测试及U10等改动 |
| #49 | U13/U14资金流与历史行情证据生产者 | Draft，base #42父分支 | 子PR；不得先于#42直接合入main；父线合并后必须改基最新main、核对只剩自身改动并重跑精确HEAD CI |
| #50 | Watchdog回执完整性修复 | Draft，base #42父分支 | 子PR；不得先于#42直接合入main；父线合并后必须改基最新main、核对只剩自身改动并重跑精确HEAD CI |
| #38 | PIT点时回测引擎、ReplayContext、OutcomeLabel与现有单元适配 | Draft，base main | 与#42在U10–U13、U26、同步回放测试、README/PROGRESS/ERRORS/blueprint等路径有重叠；不可直接盲合并 |
| #34 | U06妖股叙事发现、资金承接规则与历史证据研究 | Draft，base main，曾报告mergeable=false | 与#42的U06代码和多单元文档有潜在重叠；刷新差异后再恢复，不重复做已完成的叙事规则和七股证据整理 |

### U28现状

- U28已通过既有PR进入main，拥有独立运行组、私有状态、观察箱、候选箱、推荐箱和watchdog补跑。
- U28不属于正式U01–U27 PLANNED统计，也不新增U29。
- PR #38此前的PIT适配器覆盖U03/U06、U10–U13和U26，但尚未证明U28真实业务单元可经PIT adapter运行。
- 2026-12-23在PR #38分支新增tests/test_u28_pit_adapter.py，通过真实U28PreLayout、公共market_all历史事实、mode=test和独立临时状态目录验证适配器接入；随后同一adapter又由U01Leader、U02SecondLeader、U03OldLeader、U05Ecosystem和U06DemonRadar独立复用。
- 首轮测试失败是测试夹具没有创建临时目录，不是U28生产代码问题；修复后PIT CI Run 51228466088 SUCCESS、PR回归Run 51228472695 SUCCESS、U28 isolated tests Run 51228472701 SUCCESS（108/108）。随后U05/U06共享adapter复用新增测试通过：PIT Run 51229044135、PR Run 51229051618、U28 isolated Run 51229051537均SUCCESS（109/109）。再增加U01/U02板块成员与K线fixtures、U03历史K线fixtures：PIT Run 51229571944、PR Run 51229579144、U28 isolated Run 51229579179均SUCCESS（111/111）。这只证明该合成输入接入路径和隔离边界，不证明历史真实U28发现能力或生产连续运行。

## 三、文件重叠与正确集成顺序

### 1. 父线与子线
- 先稳定PR #42父线；PR #49/#50依赖其父分支。
- PR #42父线有新提交后，子线必须从最新父线重建或同步；保留旧分支与失败回执，不强推覆盖。
- PR #42合并后，#49/#50分别改基最新main，核对文件差异只包含U13/U14或watchdog自身改动，再跑精确HEAD完整测试和专项测试。

### 2. PIT回测与父线交汇
- PR #38不能直接和#42并行合并后假设自然兼容。它们共同修改U10–U13、U26和tests/test_synchronized_unit_replay.py等接口。
- 先冻结#42最终父线版本，再把#38的core/replay.py、core/unit.py、core/pool.py和PIT引擎按文件逐项整合到最新父线；对U10–U13、U26采用“父线当前业务逻辑 + PIT证据消费适配”的内容级合并。
- 每个冲突文件必须检查原有生产逻辑、历史fact optional/required语义、UnitStore箱体契约、私有状态隔离和回放网络阻断；不能以整文件覆盖解决。
- 同步回放测试应保留父线原有单元覆盖，再增加PIT适配器和U28回归，不允许只保留某一分支的测试集。
- PIT核心和U28适配器可以继续在#38独立分支迭代，但合并前必须做父线集成分支的精确HEAD全套测试。

### 3. 蓝图与业务规则
- #39的蓝图文档变更与#42/#38的README、PROGRESS、ERRORS、blueprint变更需做内容级合并。
- U06的叙事研究以#34已完成的规则/证据矩阵为基础；后续代码增强应在现有U06量价路径上增加可选叙事证据，不得删除原策略或把缺源当负分。
- E编号必须以全局docs/error-id-registry.md为唯一分配入口。当前分支间ERRORS内容有不同进度，合并前必须先汇总并查重；不得从旧分支复制编号。


### 4. 已回读的精确文件交集（GitHub PR changed-files清单）

- **#38 ∩ #39（4）**：ERRORS.md、PROGRESS.md、README.md、docs/blueprint.md。
- **#38 ∩ #42（10）**：上述4个文档 + tests/test_synchronized_unit_replay.py、units/u10_announcement.py、units/u11_theme_sentiment.py、units/u12_risk_profile.py、units/u13_fund_flow.py、units/u26_learning.py。
- **#39 ∩ #42（4）**：ERRORS.md、PROGRESS.md、README.md、docs/blueprint.md。
- **#38 ∩ #49（5）**：ERRORS.md、PROGRESS.md、README.md、docs/blueprint.md、units/u13_fund_flow.py。
- **#38 ∩ #50（2）**：ERRORS.md、PROGRESS.md。
- **#42 ∩ #49（11）**：父子线共享的workflow、ERRORS/PROGRESS/README/blueprint、U13/U14测试与实现文件；这是预期stacked依赖，不是可直接独立合并的差异。
- **#42 ∩ #50（2）**、**#49 ∩ #50（2）**：ERRORS.md、PROGRESS.md；合并时必须统一父线最新记录，不能后写覆盖先写。

因此，#38与#42的核心代码交集集中在U10/U11/U12/U13/U26及同步回放测试；整合策略是逐文件合并，不得用#38整文件覆盖#42。文档交集必须保留两个分支的完整新增段落，再做重复编号和状态去重。

## 四、逐步落地路线

### 阶段A：回测底座与U28先行接入
- [x] 建立PIT EvidenceRecord、StrategyVersion、manifest、OutcomeLabel和ReplayContext时间边界。
- [x] 建立UnitBase mode=test adapter，隔离生产state和shared_pool发布。
- [x] 新增U28真实单元的PIT adapter合成回归测试（PR #38分支，Run 51228466088 / 51228472695 SUCCESS）。
- [x] U05市场生态与U06妖股雷达独立复用同一adapter（Run 51229044135 / 51229051618 SUCCESS；U28 isolated 109/109）。
- [x] U01龙头、U02补涨龙、U03老龙头通过manifest adapter消费各自点时事实/来源fixture（Run 51229571944 / 51229579144 SUCCESS；U28 isolated 111/111）。
- [ ] 增加U28历史market_all、逐日K线、宽快照队列和观察箱轨迹的as-of证据包；严格区分归档、公开重建和代理重建。
- [ ] 用多个历史阶段和正负样本回放U28，记录首见日期、watch/candidate/recommend晋级、漏检与退出原因；不得只挑后来上涨的样本。

### 阶段B：各单元独立接入和协调

**额外迁移提醒**：U03/U06现有七股历史回放脚本仍直接构造ReplayContext；虽已证明两个单元可由manifest adapter运行，但脚本本身尚未迁移。下一步应统一脚本入口为EvidenceRecord → PITBacktestEngine.prepare → run_unit_with_pit，避免手工ReplayContext绕过manifest哈希、证据拒绝清单和统一运行回执。
- [ ] U04/U07建立自己的历史输入映射、PIT回放与漏斗回执；U01/U02/U03/U05/U06/U28已有adapter合成接入测试，仍需补各自历史证据与多阶段盲测。
- [ ] U10/U11/U12/U13/U14按各自数据源和可得时间补齐公告、题材/舆情、公司事实、资金、行情与universe证据；缺项单独降级。
- [ ] U08/U09及盘中单元按各自时间尺度和私有持仓隔离设计回测输入；不把日线回测冒充盘中回测。
- [ ] 各单元独立运行、独立状态、独立结果；共享的是证据和回测基础设施，不是私有判断。

### 阶段C：U26业务学习与系统升级闭环
- [ ] U26只消费成熟、证据等级合格且精确匹配case_id/symbol/signal_as_of的OutcomeLabel。
- [ ] 正样本、负样本、假启动、漏选、过早退出和未成熟样本都保留。
- [ ] 新信号先成为独立实验版本；旧版/新版同as_of对照，按时间切分并进行样本外/walk-forward复测。
- [ ] 通过复测后，由相关业务单元独立复核升级建议；不自动改写生产参数。
- [ ] 升级后继续用真实运行回执观察效果，检验是否真的提高提前发现能力、候补覆盖或风险收益。

### 阶段D：扩大证据与效果验证
- [ ] 补全点时universe（含退市、ST、停牌、历史板块成员）和字段覆盖矩阵。
- [ ] 逐步补分钟入场、交易成本、滑点、涨跌停可成交、停牌与容量模型。
- [ ] 建立purged walk-forward、最终留出集、负样本和市场阶段分层。
- [ ] 对比提前发现时间、覆盖率、头部命中、候补/补涨/接力命中、漏报误报、过早退出、最大回撤和扣费后增量价值。

## 五、每个AI接手必须执行的协调协议

1. 先刷新main、所有相关PR的head/base、文件清单、最新Actions、PROGRESS、ERRORS和蓝图；本文件的状态快照不可替代实时回读。
2. 建立“已完成/进行中/被依赖阻塞/尚未开始”清单，按路径和测试回执去重，避免重复开发。
3. 对每个任务标明所属单元、依赖PR、输入证据、输出回执、私有状态边界、是否触及生产。
4. 可独立的工作并行推进；等待CI时先处理其他独立单元/数据源/文档协调，再回查运行结果。
5. 失败时读日志定位根因、修复最小范围、增加回归测试；保留失败运行，不覆盖历史。
6. CI成功只证明对应测试；真实schedule、跨workflow持久化、实时来源可用性和策略有效性分别验收。
7. 任何AI不得声称未执行/未验证的工作已完成；不得因某一单元缺源而阻塞其他单元。

