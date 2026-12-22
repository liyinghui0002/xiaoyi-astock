# xiaoyi-astock ｜ 小艺 A股选股＋做T 联合系统

> 全新重建版（v2.0 起步）。依据《A股选股＋做T联合系统｜纯业务构思大蓝图》建设。
> 仓库性质：**公共仓库**（私有运行额度受限，用公共仓库协作与中转）。
> **红线：本仓库不含任何密钥、Token、用户持仓等私有数据。运行数据全部在本地 `data/`（已被 .gitignore 排除）。**

## 核心原则（来自总蓝图）

1. **单元独立**：27 个小单元各自独立启动、独立周期、独立私有存储、独立回执、独立自检恢复；无中央调度器、无中央门禁。
2. **共享信息数据池**：公共事实（行情、资金、公告、题材、公司档案、历史快照）入池共享；**业务决定（评分、候选、观察状态、推荐、持仓）永不入池、永不互相改写**。
3. **双向参考、单向归属**：单元之间可以互相提供线索与证据；任何单元不得否决、覆盖、修改其他单元的业务结论。
4. **资金认可第一、多维共振、多周期观察**：见 `docs/blueprint.md`。
5. **风险只提示不否决**；**只给建议不自动下单**；**实盘与测试隔离**；**事件只追加不覆盖**；**不使用未来数据**。

## 目录结构

```
core/            公共基座（只提供公共事实能力与基础设施，不含任何业务判断）
  clock.py         统一上海时区时钟 / 交易日时段
  httputil.py      带重试、限速的 HTTP
  sources.py       数据源适配（新浪 / 腾讯，含数据日期标注）
  capital_flow.py  可选THS / Eastmoney供应商资金估算适配（默认关闭）
  facts.py         公共事实快照（写入共享池 facts/，可回放）
  pool.py          共享信息数据池读写契约（单元间唯一合法的信息通道）
  store.py         单元私有事件库（状态机 + 追加式事件 + 转移校验）
  unit.py          UnitBase：运行 / 回执 / 自检落库 / 恢复 / 单实例锁 / 测试隔离
  features.py      量价技术特征（纯计算，无策略语义）
units/           27 个业务单元（逐个建设，见 PROGRESS.md）
registry.py      单元注册表（仅命令行定位用，不是调度器）
cli.py           命令行入口
docs/            蓝图、架构契约、错误治理文档
PROGRESS.md      小艺选股做T 进度一览表（每完成一个大框架实时更新）
ERRORS.md        错误识别与错误治理处理方案（供接手 AI 避坑）
SUGGESTIONS.md   建议箱
data/            本地运行数据（不入库）
  units/<uid>/     各单元私有库 state.sqlite / state.test.sqlite / config.json
  shared_pool/     共享信息数据池（facts/ + outputs/）
```

## 快速开始

```bash
python3 -m cli list
python3 -m cli run u14_market_feed          # 先跑公共行情供给单元
python3 -m cli run u05_ecosystem
python3 -m cli run u05_ecosystem --test     # 测试模式：写 state.test.sqlite，不污染实盘库
python3 -m cli report u05_ecosystem
python3 -m cli selfcheck u05_ecosystem
python3 -m cli recover u05_ecosystem
```

## 状态

建设进度见 `PROGRESS.md`（实时更新）。已知问题与治理规则见 `ERRORS.md`。


## 当前增量试验（2026-12-22）

- U09 Candidate-T 已在隔离分支试验性增加1/3/6分钟tick间隔回看证据；只作为历史行情观察，不参与候选评分/排序/推荐，也不改变共享池精简发布边界。
- 专项CI Run 50986020167 / job 157405129431 Success；全市场真实行情隔离Runner 50986012568 / job 157405110949 Success：5,582只行情、56页成功、26个公开单元24 success/2职责性skipped/0 failed，生产状态库与生产共享输出为空。两套临时盘中schedule workflow虽active，但自然schedule事件查询仍为0，不能宣称自动触发已验证。详见 `PROGRESS.md`、`ERRORS.md` 和 `docs/blueprint.md`。

- U09分钟窗口新增全市场联合验收：Runner现回读私有events验证1/3/6窗口是否真实落库；专项CI `50988315931`与PR CI `50988325709` Success，全市场真实隔离复验 `50988315973`待最终回执。

- E-56已定位：腾讯分钟源时间字段为HHMM，U09原解析器只接受带冒号格式；隔离分支已补兼容并增加真实链路复验，提交 `be798469`，CI与修复后Runner待最终回执。


## 修复后真实行情复验（2026-12-22）

- E-56已修复并通过专项CI与真实全市场隔离Runner 50989248046 / job 157415601844。5,582只市场快照、56页成功、26个公开单元24 success/2职责或输入条件skipped/0 failed。
- U09 10条watch的1/3/6分钟窗口各10条全部observed，data_quality_failures=0、minute_fail=0、证据缺失0；U18 12条观察，行情失败0。
- 生产state DB和生产shared outputs为空，test shared pool存在。定时schedule自然触发仍需单独核验，不能用push Runner替代。详见PROGRESS/ERRORS/blueprint。


- E-57已登记：U11实际读取market_all、boards_concept、boards_industry，但uses_facts只声明market_all；这是自检依赖覆盖不完整，不是本轮U11运行失败。后续仅补依赖声明和负向测试，不改策略逻辑。


## 配套单元联合链路（2026-12-22）

- 已接通U14→U11→U06→U10→U27：U11发布热点板块领涨股信息，U06按代码匹配并记录题材上下文；不改变U06评分。U10继续读取U06公开候选/推荐，U27汇总公开结果。
- 已接通U13→U19→U23→U27：U19可选读取U13成交额/分时均价代理证据，只作旁证，不改变复核评分；缺失、跨日或无匹配时U19独立运行。
- 全市场Runner 50992769055 Success；U11本轮无hot主题，U06匹配数0属于未触发正向匹配，不是失败。U10抓取12个标的96条公告，U27覆盖14个单元。U19独立真实Runner 50993434910 Success，缺少U13输出时仍完成2个候选复核。
- 全市场Runner 50993434926已Success：U13 active输出新鲜但与本轮U19的10个复核标的无代码重合，fund_flow_matches=0，正向匹配not_exercised；U19仍完成8确认/2存疑，U23汇总确认8条。详见PROGRESS/ERRORS/blueprint。


## 2026-12-22 14:50｜两条配套链路全市场真实联合复验通过

- 精确Runner：50993434926 / job 157429143969，head SHA 6d60227d0ab9e2ac64108048c4122b1baec7dd03，run/job均completed/success。
- U14真实market_all：5,582行，source=sina_rank，quality_status=ok，采集时间14:46:57。
- 26个公开单元：24 success、2职责/条件skipped、0 failed；missing/unexpected均为空；U08私有持仓单元未运行；生产state DB与生产shared outputs均为空，test shared pool存在。
- 题材链路：U11 success，板块221（172概念/49行业）；U06 success、预筛36只，读取到同日U11输出（u11_output_available=true），但hot_themes=0、theme_context_matched=0。本轮真实正向匹配not_exercised；合成CLI正向匹配测试已覆盖，不判定功能失败。
- 公告/展示链路：U10 success，12个标的fetch_ok=12、fetch_fail=0、96条公告；U27 success，简报覆盖14个公开单元。
- 资金/复核/复盘链路：U13 success，top_n=25，minute_ok=10、minute_fail=0；U19 success，targets=10、confirmed=8、doubted=2、minute_fail=0，读取到同日新鲜U13输出（fund_flow_output_available=true、fund_flow_output_fresh=true），但本轮10个复核对象与U13 active名单没有代码重合（fund_flow_matches=0）。因此真实资金旁证匹配本轮not_exercised，不判定功能失败；合成CLI测试已覆盖匹配路径。U23 success，confirmed_by_u19=8；U27已将每日复核纳入简报。
- 结论：U11→U06→U10→U27与U13→U19→U23→U27两条共享池联合链路的真实全市场执行、依赖新鲜度与下游消费均通过；本轮没有正向匹配输入的两条边明确记为not_exercised。此结果仅覆盖本次隔离Runner与采集时段，不替代生产盘中自然schedule验收。


## 复盘与学习结果联合展示（2026-12-22）

- U25月度复盘读取同月U24周评、U19二次复核、U26案例学习的公开历史摘要；只读共享池、不访问其他单元私有数据库，也不自动改写策略。
- U27新增每周评估、每月复盘、案例学习展示区块；对应输出不存在时自动略过，不阻断日报。U27真实展示Runner 50994711445 Success，简报覆盖7个当时可用的真实公开输出；合成CLI测试覆盖9类输出同时存在。
- U25专项fact-lineage Run 50994711575 / PR Run 50994718728 Success。全市场隔离Runner 50994711482仍待最终回执。


## 2026-12-22 15:31｜U06妖股雷达补齐公告与风险配套证据（隔离分支）

- U06现可选读取同日U10公告摘要、U11板块题材、U12风险档案。三路数据都只读共享池，按market_all.data_date与输出data_date一致才使用；缺失、过期、无代码匹配分别留状态，不阻断U06。
- U10公开摘要新增每只股票最多5条公告标题/链接/分类；U12沿用high_risk股票与flags摘要；U11向U06同时提供top板块与hot板块，避免只发布达到热点阈值的板块而漏掉一般排名板块。
- U06把公告、题材、风险分别放入evidence子字段和source_ids，不把风险当作否决，不修改U06评分公式、排序、阈值、候选分箱。
- 新增合成CLI集成测试：U10+U12同时命中与无可选输出独立运行两条路径，核验上下文、来源ID、同分数；U11普通排名但未达到hot阈值的路径也有单测。
- 提交 `969c92414470f7965fadf8ef98d6152c5d1e7c49`；专项CI与全市场Runner已排队，尚未取得结果。当前不得宣称代码测试或真实全市场联合验收通过。真实盘中样本非本轮代码接通的前置条件。


## 2026-12-22 15:36｜U06配套链路专项CI已通过

- fact-lineage push Run `51001666824` / job `157456000055` Success，日志明确执行`test_demon_theme_integration.py`的3项集成测试，3/3通过：U10公告+U12风险正向匹配、U11题材匹配、U11 top-only匹配；均验证U06分数不变，缺少可选输出时仍独立运行。
- 该测试之前未列入专项workflow，本轮已补入`.github/workflows/fact-lineage-tests.yml`的PR paths与执行命令；Run `51001666824`为包含该测试的实际回执。
- 全市场真实隔离Runner `51001269289`仍在执行，尚未取得U06真实输入匹配回执。


## 定时触发时效补充（2026-12-22 15:34）

- 主调度自然schedule Run `51001463829` 已出现，但原定北京时间09:20的cron在15:34才创建/启动，迟到约6小时14分；U17因盘后时段正确skipped，U14完成5,582只盘后快照。该事件不代表盘中准时触发或实时盘中验证通过。


## 2026-12-22 15:40｜U12周度风险档案与U06盘中消费衔接

- 发现U12按周运行（周五15:40），U06盘中运行却只接受同日风险输出；按原时序，周度风险证据无法在后续交易日被U06使用。
- U12新增persistent_risk摘要，排除仅适用于当日的“跌停/接近跌停”动态标记；U06允许读取7个自然日内的周度持久风险flags，并记录snapshot_date/age_days/matched_prior_snapshot。超过7日、未来日期或无匹配均不使用。
- 新增测试覆盖周五快照在周一被读取（4日龄）、来源标注和评分不变；不改U12周度启动时间，不改U06评分/排序/阈值。
- 专项CI Run `51002373181` / job `157458323573` Success，U06配套集成测试4/4通过。真实全市场Runner `51002373151`与U27展示Runner `51002373106`仍在执行，待最终回执。


## 2026-12-22 15:43｜U06资金行为旁证接入

- U06现可选读取同日U13公开资金代理榜，按symbol关联成交额与价格相对分时均价偏离；只作资金行为旁证，不把代理口径冒充主力净流入。
- U13在盘中组位于U06之后，因此U06下一次同日盘中刷新可读取前一轮U13输出；缺失、跨日或无代码匹配均记录状态，不阻断U06。
- 不改U06评分/排序/阈值/分箱。专项CI Run `51002895667` Success；包含5项U06联合测试及U12 persistent_risk发布断言。全市场Runner `51002895602`仍待回执。


### 2026-12-22｜Candidate-T宽入口补强（GPT隔离分支）

U09将策略watch作为早期研究观察入口：尚未达到当日做T涨幅/成交额/振幅条件的样本仍保留在独立watch历史与精简共享摘要中，不会被当成做T信号；分钟评估仅对达到条件的样本执行。跨单元输出按data_date隔离，防止旧交易日输出混入当前行情。该增量在GPT隔离分支PR #31中；专项CI已通过，全市场Runner仍待最终回执，不代表已进入main。


U09宽入口的CI复验曾发现旧测试夹具与共享池日期/事件唯一键契约不一致，已按原有契约修正测试数据，未放宽生产数据校验或事件去重规则；最新验证等待PR Runner。


### 2026-12-22｜U07遗漏归因与U27早期观察展示

U07只比较五套选股策略的recommend/candidate/watch，避免把已被策略watch的股票误报为遗漏，也避免U09/U18下游输出掩盖策略遗漏。U27增加Candidate-T早期研究观察展示，明确区分“研究观察”与“已进入日内T评估”。均在隔离分支，专项CI已通过；全市场Runner仍待最终回执。


### 2026-12-22｜U07点时遗漏归因与U09早期观察联合验证

U07现在只比较五套选股策略当日新鲜的recommend/candidate/watch，过期输出不会掩盖当日遗漏；U09将早期watch保留为研究观察，U27在简报中明确展示其状态。专项CI：51010941948、51010949824 Success；U27展示隔离Runner：51010630362 Success。全市场Runner仍待最终回执。


### 2026-12-22｜U09跨组订阅源后置刷新修复（隔离分支）

U09保留原intraday运行点，同时在daily组U03/U04/U07完成后增加一次独立刷新；不改变任何既定cron时间、不把可选来源变成启动硬依赖、不引入中央调度。具体原因、回归测试和验收边界见PROGRESS.md、ERRORS.md与docs/blueprint.md。


### 共享输出证据链

单元通过 `UnitBase` 发布共享输出时，会自动附带本轮消费的公共事实版本和其他单元公开输出引用；共享池读取接口会在单元运行期间登记被读取的输出引用。旧版输出仍可读取，并标记为 `legacy_untracked`，不要求迁移历史文件。该机制只记录公开数据来源，不包含其他单元私有数据库或持仓信息。


### 2026-12-22｜共享输出谱系专项验证回执

- 最新代码/测试提交：`99608b18517da78022240015ac7ec48431455e93`；fact-lineage CI Run `51014997086`、`51014989049`均completed/success。编译、导入和全部工作流内runtime测试成功；`test_pool_lineage.py` 3/3通过，`test_display_runtime.py` 2/2通过，U06→U13真实合成消费测试新增断言通过。
- 首轮CI Run `51014455932`/`51014465928`曾失败，根因是测试错误地断言U27不应读取U08公开输出引用；测试夹具将哨兵内容写入共享公开池，U27读取公开输出列表，但谱系只保存U08输出的元数据引用、不复制payload。已修正为检查lineage引用不包含哨兵/私有payload，后续CI通过。不是发现U08真实持仓泄露。
- 全市场真实行情隔离Runner `51014732756`，head `c0fde5732d3fb587f15b0e5e842401b7b7ad0a3a`，初次回查时仍in_progress，随后于16:52:33完成success；机器摘要与U09六源消费回执见下方后续验证记录。该head包含core/pool.py、core/unit.py和run_group.py谱系实现及U09全量后置顺序，但早于逐输出lineage_audit脚本。
- 发现原all-market workflow push path未包含`core/unit.py`，已补入触发路径，确保UnitBase基座变化会触发全市场隔离Runner。


### 2026-12-22｜全市场消费谱系审计增强与稳定回执字段

- `ci/run_all_market_live_test.py`新增`output_lineage_audit`：对本轮每个公开单元回执检查`consumed_outputs`字段；对每个成功发布的输出核对latest记录run_id与本轮回执一致、lineage.status=tracked、事实/输出引用结构有效，拒绝payload被复制进消费引用。回归测试覆盖tracked正向与untracked/run_id错配反向。
- 真实隔离Runner `51014732756` completed/success：5,582只、56/56页、26/26公开单元、24 success、2职责/时段skipped、0 failed；U09六源全部fresh，消费引用6条，U07后置运行顺序正确；U06实际读取U11/U13，U13匹配1只。该Runner回执已验证实际消费者引用，但早于机器审计脚本。
- 发现早期phase skip在进入analyze前返回，原先不带consumed_facts/consumed_outputs字段；为保证回执契约稳定，UnitBase初始回执现在固定包含两类空数组。新增`test_unit_lineage_receipt.py`覆盖该路径，fact-lineage Run `51015736517` completed/success。
- 带机器谱系审计的全市场Runner `51015640290`（head `9f11b9902080fcfc744672d6612563660b42cb8e`）截至本次回查仍in_progress；更早的`51015374667`也仍在执行。不得把前一轮成功替代最新机器审计结果。


### 2026-12-22｜全量验收同一行情事实版本约束

- 运行Run `51015640290`的回执显示：U16预热单元消费`market_all` fact_version `ea691b...`；U14重复采集阶段关联`c653c5...`；后续策略/盘中单元消费`b7fe9c...`。这些事实业务日期都为2026-12-22，但版本不同，证实全量Runner因U14重复运行而出现同日不同快照。
- 修复仅作用于`GROUPS[all]`与全市场隔离Runner：U14在全量组首位且仅运行一次；移除Runner单独预热U14的第二入口；U09仍只在U07之后执行一次。生产各组和cron触发时间不变。
- 新增`market_fact_version_audit`：除U14生产者自身可能读取旧事实外，所有消费`market_all`的单元必须引用全量Runner当前U14生成的同一`fact_version`；即使data_date相同，版本不一致也失败。
- 新增正反向测试：单一版本通过，同一data_date但两个fact_version拒绝；新增全量组顺序断言U14首位且唯一、U09在U07之后。
- 专项CI `51016882741`、`51016892906` completed/success；带单一快照版本审计的全市场Runner `51016828692`截至本次回查仍in_progress。
- 限制仍在：新浪`sina_rank`未提供源端时间戳，`source_timestamp=missing`继续如实保留；fact_version只能识别本系统采集的事实内容版本，不能替代源端行情时间。


### 2026-12-22｜单一market_all事实版本全市场复验通过

- 最新全市场隔离Runner `51016828692` completed/success，head `967202cdb755f56ada114189aa68c22ea127bad5`。全量组先运行U14一次，U16及后续消费者均读取同一个`market_all` fact_version：`06894ba70f180204b96b06403a0e9da8e2c3758538fea92ac49d94b1f791d3d7`；`market_fact_version_audit.ok=true`，唯一消费版本数=1。
- 市场事实：5582行、56/56页、0失败、重复0、对账差0；26/26公开单元有回执，24 success、2按职责/时段skipped、0 failed，U08私有持仓仍排除。
- 输出谱系：25/25本轮发布输出通过run_id和lineage核对；110条消费引用；缺失、错配、untracked、malformed均为0。
- U09：六个订阅策略来源全部fresh，missing/stale=0；26条watch事件，其中10条T eligible、16条研究观察；1/3/6窗口各10条observed，minute_fail=0。
- 隔离：production_state_dbs=[]、production_shared_outputs=[]、test_shared_pool_exists=true。
- 结论：E-66跨组U09后置刷新、E-67共享输出谱系、E-68全量重复U14导致同日快照分叉，均已在隔离全市场Runner中得到对应验证。生产自然schedule长期稳定性与源端source_timestamp仍未验证/解决。

### 2026-12-22｜源时间精度与Candidate-T多周期bar增量（隔离分支）

- 新浪全市场排行保留源端time-only字段与精度标签；不把它升级为完整source_timestamp。
- U14回执增加源时间覆盖计数，缺失仍显式计数。
- U09对候选分钟tick聚合5分钟/30分钟OHLC与累计量额观察bar；bar日期仍由同日market_all.data_date提供，源端只有时分时不伪造日期。
- 代码与专项回归已提交隔离分支，等待CI回执；尚未宣称真实全市场运行验证。

- 源时间精度与Candidate-T 5m/30m bar增量已通过fact-lineage专项CI Run 51019580661（head ba0276f）；真实全市场候选bar覆盖与跨运行结果回标仍待后续验证。

### 2026-12-22｜真实全市场行情隔离Runner补充验证（代码head 92b1664）

- all-market-live-test Run `51019173559` completed/success，job `157514517185`，运行head `92b166490a9fcf25a8918fc6611f6c079672a4a8`。该head已包含源时间精度与U09候选5m/30m聚合代码。
- U14采集5,582只，56页成功、0页失败；source_time_rows=5,582、source_time_missing=0、精度为time_only；完整source_timestamp仍missing，符合不伪造源端日期的规则。
- 全量26个公开单元均有回执：24 success、2 skipped；U08私有Position-T排除；production_state_dbs=[]、production_shared_outputs=[]。
- market_fact_version_audit.ok=true，所有下游消费者使用同一market_all fact_version；谱系机器审计未发现mismatched output run_id、untracked published outputs或malformed lineage。
- U09本轮success：82个输入候选、10个进入日内T评估、16个研究观察；六个策略来源全部fresh，missing/stale=0；minute_fail=0。此回执证明候选与分钟数据链路实际运行，但Runner日志没有输出bar条数，因此5m/30m bar具体数量仍待增加机器审计后确认。
- 本次是17:13–17:15北京时间的真实行情输入、test隔离运行，不代表生产库写入、自然schedule准时触发或长期运行稳定性。

### 2026-12-22｜Candidate-T多周期bar机器覆盖计数

- U09 coverage新增`bar_profile_symbols`、`bars_5m_count`、`bars_30m_count`和`bar_time_precision`，将候选级bar实际形成数量带入Runner回执，避免只凭minute_fail=0推断bar已经形成。
- fact-lineage Run `51020362223`已在head `83ab96fb0315c9404f6d7f0dcb4516c4b264caf7` completed/success。
- all-market-live-test Run `51020362399`同head仍在运行；待回执后才能写入真实候选bar数量。

### 2026-12-22｜U09前瞻回标与U07跨日遗漏复盘（试运行接入）

- U09开始从前次同日观察事件读取基准分钟与价格，仅当后续分钟tick实际达到1/3/6分钟目标时，向history旁挂箱追加回报；原watch观察不覆盖，乱序/跨日/源缺失不生成标签。
- U07开始复核此前被五套策略遗漏的原始样本；跨日后记录当前价格变化及五套策略是否补发现，作为history旁挂事件，不改原始遗漏事件。
- fact-lineage Run 51022776455 completed/success，新增前瞻回标、乱序保护和跨日复盘测试通过。
- all-market-live-test Run 51022776401（head 660abdc）仍在执行；隔离全市场真实运行回执待完成。前瞻标签真实成熟需要后续盘中跨运行积累，不能由本轮合成测试代替。

### 2026-12-22｜前瞻/跨日复盘回归与边界补强

- 最新fact-lineage Run 51023573665（head b7d0ebe）completed/success；前瞻1/3/6分钟标签、无新候选时仍保留待回标标的、乱序拒绝、午休长间隔拒绝、U07跨日复盘测试全部通过。
- 另一次CI失败根因是测试替身缺少查询返回行的symbol字段，已补全测试夹具；不是生产逻辑缺陷。此前漏导入json也已修复。
- U09增加午休/长数据间隔保护：目标分钟与实际取样tick相差超过目标+1分钟时不生成标签，避免把午休后首条tick误记为1/3/6分钟回报。
- 当前all-market-live-test Run 51023547716（head cc023b5）仍在执行；真实盘中跨运行前瞻标签及真实跨日遗漏复盘尚无成熟样本，继续保持trial。

### 2026-12-22｜全市场反馈链隔离Runner与HTTP坏JSON边界修复

- all-market-live-test Run 51023547716（head cc023b5）completed/success：26个公开单元24 success/2 skipped/0 failed；U09 82候选、10只T评估、10只均形成bar profile、5m 100条、30m 60条；U07当前遗漏9只，K线覆盖率1.0。
- U09本轮forward_label_events=0，U07 cross_day_reviewed=0：这是隔离test DB没有历史运行/前一交易日样本的预期结果，不代表真实前瞻或跨日样本已经成熟。
- 一次Runner失败发现U26新浪K线收到空/非JSON响应时，JSONDecodeError越过FetchError边界。core.httputil.fetch_json现统一转为FetchError；单测覆盖空响应、坏JSON、合法JSON保持兼容。
- 修复后的最新head all-market-live-test Run 51024416247正在运行，待最终回执确认U26来源异常隔离。

### 2026-12-22｜HTTP坏JSON修复后真实全市场隔离Runner通过

- all-market-live-test Run 51024416247，head 6eac5616ae650dae86229c5f0bd0f3b40aa7791a，completed/success；26/26公开单元有回执，24 success、2 skipped、0 failed；U08私有路径排除；生产state DB/共享输出均为空。
- U14覆盖5,582只，quality_status=ok、reconciliation_gap=0；新浪55页成功、1页失败（第28页），腾讯fallback两批均成功补齐100只，最终5582行。源时间字段5482行time-only、100行fallback无time字段；完整source_timestamp仍missing。
- U09 10只评估候选均形成bar profile，5m 100条、30m 60条，minute_fail=0；六个策略来源fresh。前瞻标签0、U07跨日复盘0是隔离新数据库没有前序运行/交易日历史的预期结果。
- U26坏JSON来源边界修复后，此Runner没有任何failed unit，证明该异常不会再穿透单元隔离；本次是test隔离真实行情运行，不代表生产自然schedule长期稳定。


### 2026-12-22｜Candidate-T共享bar事实、源时间精度分层与遗漏复盘保护

- U09将已采集的5m/30m候选bar独立写入共享事实intraday_bars，附带market_all fact_version、data_date、time-only精度；只写分钟源实际返回的候选，不宣称全市场bar覆盖。
- bar增加tick覆盖状态、重复时间戳去重、累计量额增量状态。首根bar、非相邻桶、午休/长缺口、累计值重置或缺少基线时不产生伪增量；非有限价格也不参与计算。
- U14新增逐源时间证据分类：完整源端日期时间、time-only、完全缺失，并按provider分组统计；source_timestamp仍只接受完整源端时间，不用采集时间补齐。
- U07跨日遗漏复盘新增可比价格校验；当前价格缺失、非正数或日期无效时保持pending，不将样本标记为已复盘。
- 代码/测试已提交隔离分支；最新fact-lineage与全市场Runner回执待最终head完成后确认。


### 2026-12-22｜共享bar与源时间分类全市场隔离实测

- all-market-live-test Run 51032478751（head ad94ecd2）completed/success：26/26公开单元有回执，24 success、2 skipped、0 failed；生产状态库与生产共享输出均为空。
- U14采集5,582行，本轮5,582行均识别为time_only、full_datetime=0、missing=0；market_all整体source_timestamp仍missing，符合源端未提供日期的真实情况。
- U09 10/10评估候选写入intraday_bars共享事实；5m 100条、30m 60条；共享事实绑定本轮market_all fact_version，time-only精度保留。
- fact-lineage Run 51032721966（head 96cc8fa3）completed/success；bar累计量额/午休缺口/重复时间戳/NaN、源时间三类分类、U07无效价格pending及共享bar事实审计单测通过。
- 新增全市场机器审计（source_time_audit与u09_shared_bar_fact_audit）Run 51033233779仍在执行；最终机器审计通过前不把其标为完成。


### 2026-12-22｜共享bar与源时间精度机器审计最终通过

- all-market-live-test Run 51033233779（代码head 665ba70f）completed/success。
- U14：5,582只、56/56页、0失败、0重复、对账差0；source_time_audit按source统计5,582条time_only、0条full_datetime、0条missing。market_all的source_timestamp仍missing。
- U09：共享bar事实审计ok=true，10/10标的唯一，data_date与market_all一致，market_fact_version完全匹配；5m 100条、30m 60条，无malformed记录。
- 全市场：26/26公开单元回执，24 success、2 skipped、0 failed；26条U09分钟窗口事件全部通过；共享输出谱系25/25通过、110条消费引用；所有下游market_all消费者只使用一个fact_version。
- 生产状态数据库与生产共享输出均为空。U09真实前瞻成熟标签、U07真实跨日复盘仍为0，因为隔离库没有前序观察/前一交易日历史。


### 2026-12-22｜U18复用U09共享bar（专项CI通过，实时回归待回执）

- U18现在可优先复用U09写入的intraday_bars，但必须同时匹配data_date、market_all fact_version及单标的market_fact_ref版本。
- 共享bar缺失、过期、版本不一致、缺少有效VWAP/高低价时，U18自动回退原腾讯分钟源；不把U09设为U18硬依赖。
- 生产intraday组原有顺序是U09在U18之前，具备共享bar复用条件；全量隔离组中U18在U09之前，仍走分钟源fallback，不改生产调度。
- fact-lineage Run 51034993533 completed/success：U18共享bar新测试、旧实时模式测试、旧复盘模式测试均通过。真实U18独立运行Run 51034993596、全市场Runner Run 51034993592仍在执行。
- 首轮失败根因是新证据字段引用fact_ref但初始化漏加；修复提交54958323后专项CI通过，详见E-77。


### U18独立真实行情回退路径验证

- intraday-live-test Run 51034993596 completed/success：U14采集5,582行；U18 afterhours replay=true，扫描2只，quote_fail=0、minute_fail=0。
- 本轮无可复用intraday_bars事实，coverage显示shared_bar_fact_usable=false、shared_bar_symbols_used=0、minute_fetch_symbols=2；两只标的均按原腾讯分钟源成功回退。
- isolation确认U14/U18 test DB与test输出存在，生产DB和生产输出不存在。
- 该Runner验证了共享bar缺失时的独立fallback；共享bar复用路径由fact-lineage Run 51034993533中的CLI测试验证。全市场Runner Run 51034993592仍在执行。

### 2026-12-22｜bar完整度按分钟去重与源时间统计口径修正（专项CI通过）

- 5m/30m bar完整度改为按不同分钟数判断，避免同一分钟多个秒级tick把不完整bar误标为完整。
- 不完整bar的volume/amount delta不再标记为observed；明确为partial_bar。只有当前与前一桶均完整、桶连续且累计值单调时才给出增量。
- U09共享bar全市场审计增加结构检查：周期、bucket_start、分钟覆盖、完整度、增量状态及相邻桶约束；拒绝不完整bar却携带有效增量的输出。
- U14源时间行数与缺失数改为直接由full_datetime/time_only/missing精度分类计算，避免只检查source_time字段而漏掉source_timestamp完整日期时间的来源。
- 最新fact-lineage Run 51037930353（head a53ebeda）completed/success；新增分钟去重、partial_bar、共享bar审计反例、Tencent full timestamp统计测试通过。全市场Runner Run 51037873816仍在运行，待最终回执。


### 2026-12-22｜bar分钟覆盖与源时间统计修正：全市场机器审计最终通过

- all-market-live-test Run 51037873816，代码head 1d9ffc2114309b59db845740074aba3975372400，completed/success。
- 26/26公开单元回执齐全：24 success、2 skipped、0 failed；U08私有路径排除；production_state_dbs=[]、production_shared_outputs=[]。
- U09共享bar审计ok=true，10/10唯一标的，data_date与market_all fact_version一致，malformed=[]；5m 100条、30m 60条。
- U14 5,582行，56/56页成功、失败0、重复0、对账差0；source_time_rows=5,582、source_time_missing=0；逐源精度5,582条time_only、full_datetime=0、missing=0，来源为Sina rank。
- U09 forward_label_events=0、U07 cross_day_reviewed=0：隔离测试库没有此前运行/前一交易日历史样本，不能据此报告真实前瞻收益或跨日复盘效果。
- fact-lineage Run 51037930353（head a53ebeda）completed/success，bar完整度、delta审计、时间证据混合源统计测试通过。


## U13 optional vendor capital-flow evidence

U13 keeps its existing market-activity proxies (amount, turnover, price-vs-VWAP) as the always-available path. Optional THS and Eastmoney vendor estimates are additive evidence only:

- Install the optional adapter dependency only in a runtime that intends to enable these requests: `python -m pip install -r requirements-optional-capital-flow.txt`.
- Enable it in that runtime's `data/units/u13_fund_flow/config.json`:
  ```json
{
  "params": {
    "vendor_flow_enabled": true,
    "vendor_flow_eastmoney_sample": 1
  }
}
```
- Default is disabled. When enabled, THS is requested once per U13 run; Eastmoney is queried for one rotating candidate by default, using U13's own private-state cursor. Increase the sample only after observing provider rate limits and run cadence.
- Provider estimates are never promoted to verified exchange-level/main-force flow. Each record preserves provider family, exact source field, normalized CNY amount, explicit source date/time precision, same-date/stale/unknown status and upstream-independence uncertainty. Date-only values remain trading-date precision; retrieval time is never substituted.
- Provider failure, missing optional package, stale rows or unmatched symbols cannot stop the existing proxy path. No scoring, ranking, recommendation threshold or other unit is changed by this optional evidence.
- Optional adapter dependency is pinned to AkShare 1.20.88 (PyPI release verified 2026-12-21); each vendor evidence row and coverage audit records the installed adapter version. The API exports the source-specific stock_fund_flow_individual_ths and stock_fund_flow_individual_hist_em names.
- THS instantaneous ranking has a documented history of occasional 13-column/schema mismatches; the adapter isolates request/schema exceptions and keeps U13 proxy output alive. See AKShare issues #5130 and #5777.
- Fixture tests do not call live THS/Eastmoney endpoints. A successful fixture/CI run validates mapping and isolation, not current provider availability or field semantics.


### U13 validation receipt (2026-12-23)

- fact-lineage CI Runs 51123365541 (push) and 51123382158 (PR): both success; 119 tests across 28 groups, including U13 source adapter tests and CLI fallback tests.
- all-market isolated Runner 51123739414: 26 public units seen, 24 success, 2 duty/phase skipped, 0 failed. U13 v2.1.0 published 25 watch rows and 10/10 minute requests succeeded; vendor estimates were disabled by default. U09 1/3/6-minute windows each observed 10 rows; 5m/30m shared bars 100/60; U14 5,582 rows across 56 pages.
- Isolation receipt: production_state_dbs=[] and production_shared_outputs=[]. This is real-market-fact test mode, not production schedule execution.
- Live THS/Eastmoney requests were not made. Fixture CI and all-market baseline do not attest current provider availability, source field semantics, latency or independence.

- Follow-up all-market Run 51125259195 at runtime SHA bedcb7b54ba40cb175b94f544bb42e66d601088c also completed/success: 26 public units, 24 success / 2 skipped / 0 failed; U13 published 25 rows, 10/10 minute requests succeeded, optional vendor flow stayed disabled; no production DB/output writes.

### U13 single-symbol live read-only probe

- Run 51127037325 / Job 157887453020 and corrected Run 51127684943 / Job 157889725333 completed/success. AkShare 1.20.88; one THS rank request and one Eastmoney history request for 600000 per run, retries=0, writes=[].
- THS returned 5,215 rank rows and one matching valid record: field 净额, raw 1.42亿, normalized 142,000,000 CNY; source date/time missing.
- Eastmoney returned one valid history record: field 主力净流入-净额, raw -36,066,679.0, normalized -36,066,679 CNY, data_date 2026-12-22. After the E-87 fix, midnight-serialized date is trading_date precision and source_timestamp=missing.
- The two vendor fields have different semantics and opposite signs; they must not be summed, averaged or treated as corroborating truth. Both remain unverified and upstream independence is unconfirmed.
- The probe wrote no U13 state, shared_pool or production output. This single-symbol smoke test does not establish broad coverage, stable availability, field correctness or main-force capital-flow truth.
- After the midnight-date precision fix, all-market Run 51127497594 / Job 157889080393 also completed/success at runtime SHA a55e332794a909e6cc481a0480fd7510881e3a0f: 26 public units, 24 success / 2 skipped / 0 failed; U13 25 watch rows and 10/10 minute requests, vendor flow disabled; U09 1/3/6-minute windows and 5m/30m shared bars passed; U14 5,582 rows / 56 pages; no production DB/output writes. Fact-lineage Run 51127684969 and corrected live probe Run 51127684943 both succeeded.
- Latest precision regression fact-lineage Runs 51128936970 (push) and 51128949072 (PR) both completed/success: 119 tests across 28 groups; U13 source adapter tests 12/12, including midnight-serialized daily date remains trading_date and explicit non-midnight source time remains full_datetime.
