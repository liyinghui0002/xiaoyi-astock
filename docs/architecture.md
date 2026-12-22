# 架构与契约（v2）

## 1. 分层

```
┌────────────────────────────────────────────┐
│ 业务单元 units/（27个，各自独立）              │
│  私有: data/units/<uid>/state[.test].sqlite │
└──────────────┬─────────────────────────────┘
               │ 只读 facts / 发布 outputs
┌──────────────▼─────────────────────────────┐
│ 共享信息数据池 data/shared_pool/            │
│  facts/<kind>/<date>/*.json  公共事实(可回放) │
│  outputs/<uid>/latest.json + events.jsonl   │
└──────────────┬─────────────────────────────┘
               │ 取数
┌──────────────▼─────────────────────────────┐
│ 公共基座 core/（零业务判断）                  │
│  clock/httputil/sources/features/facts/    │
│  pool/store/unit                            │
└────────────────────────────────────────────┘
```

## 2. 硬性契约

1. **单元独立性**：单元可单独运行；失败不影响他人；无中央调度；registry 仅用于命令行定位。
2. **池契约**（core/pool.py）：
   - `publish(unit_id, payload)` → `outputs/<uid>/latest.json` + `events.jsonl`（追加式）；
   - 选股单元可按需发布可选的 `recommend` / `candidate` / `watch` 列表；`watch` 是早期研究观察，不等于交易信号；消费者必须兼容旧输出中缺少可选字段的情况。
   - 任何单元/复盘/展示只允许 `read_output()/read_all_outputs()` 读取，禁止写别人的 outputs；
   - 发布失败不阻塞业务（返回 False 并记入回执）。
3. **事实契约**（core/facts.py）：
   - fact 必带 kind / data_date / collected_at / source_timestamp（缺失写 "missing"）/ quality；
   - 事实一旦写入不可修改（追加式），供回放与防未来函数；
   - evidence 里保存 fact_ref（kind+date+file），复盘按引用还原当时证据。
4. **事件契约**（core/store.py）：
   - box ∈ raw/pending/watch/candidate/recommend/track/risk/failed/exit/reentry/history（+系统箱 runlog/rulever）；
   - risk/history 为旁挂箱（status=sidecar，不参与升降级）；
   - 状态机：first_entry / stay / upgrade / downgrade / exit / reentry；raw 每个标的只记一次；
   - 唯一键 (run_id, unit_id, strategy_id, symbol, box)；
   - 禁止 UPDATE/DELETE events。
5. **运行契约**（core/unit.py）：
   - 单实例锁（flock）；expected_phases 时段校验（ignore_phase 可强制）；
   - analyze() 返回 status / boxes / coverage(必填) / publish(可选) / notes；
   - mode=normal|test：生产/测试完全隔离（库与池目录都分开）；
   - 回执与 selfcheck 全部落库。
6. **私有数据红线**：用户持仓（U08）、任何凭证，不进仓库、不进共享池。

## 3. 时间三分离

- `data_date`：数据归属交易日；
- `source_timestamp`：源时间（无则 "missing"，禁止编造）；
- `collected_at`：采集时间。
所有时间统一 Asia/Shanghai（core/clock.py）。

## 4. 命令行

见 README.md。`--test` 测试模式；`--force` 忽略时段。

## 5. 扩展单元的步骤

1. `units/uXX_name.py` 继承 UnitBase，写 analyze()；
2. registry.py 注册；
3. `python3 cli.py run uXX --test` 验证 → `--test` 通过后再生产运行；
4. selfcheck 通过 → 更新 PROGRESS.md → 提交推送。


## 7. 公开输出事实谱系（增量兼容）

- `UnitBase.run()`在`analyze()`期间分别追踪`facts.read_fact()`和`pool.read_output()/read_all_outputs()/read_output_history()`实际读取的对象。
- 新发布的`outputs/<uid>/latest.json`与`events.jsonl`增加`output_id`及`lineage`：`consumed_facts`保存事实`fact_id/fact_version/source_timestamp/collected_at/quality`等引用；`consumed_outputs`保存上游公开输出的`output_id/unit_id/run_id/published_at/data_date/rule_version`。
- 单元运行回执和CI分组回执同时保存`consumed_facts`、`consumed_outputs`及计数，可从消费者回执定位本轮实际读取的上游输出，再沿上游输出的lineage回溯事实来源。
- 只保存引用与元数据，不复制上游payload，不访问上游私有SQLite，不将U08持仓写入共享池。
- 旧版公开输出无`lineage`时仍按原结构读取，并在消费引用中标记`legacy_untracked`；旧文件不做批量改写。通过原有`pool.publish()`签名发布的非UnitBase调用仍兼容，缺少lineage时标记`untracked`。
- `data_date`继续表示业务日期；`source_timestamp`缺失继续保留`missing`。谱系用于追踪实际引用，不宣称不同事实天然属于同一快照。
- 发布失败仍返回False且不阻塞单元业务；新增谱系写入不得改变评分、排序、阈值、候选状态或单元调度。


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


### E-68状态回读修正

全量验收重复U14造成的同日不同market_all事实版本已修复并由Run `51016828692`验证：U14只运行一次置于全量组首位，所有下游消费者唯一fact_version与U14最终事实一致；生产组及cron不变。


## 8. Candidate-T共享日内bar事实契约

- U09实际采集到的候选5m/30m OHLC写入facts/intraday_bars/<data_date>，追加式事实身份由facts.write_fact生成。
- payload包含symbol、data_date、source、time precision、5m/30m bars及对应market_all fact_id/fact_version；quality记录来源、区间、标的数和时间精度。
- 当前只覆盖U09候选与历史待回标标的，不是全市场分钟数据。消费者可按data_date读取facts.read_fact("intraday_bars")。
- volume/amount源字段是供应商session累计值；仅相邻观察桶且累计值单调时输出delta。首桶、缺口、午休、重置、缺失基线输出null及原因状态。未确认供应商单位前保留provider units语义。
- bar timestamp维持time-only；业务日期从market_all事实继承，不把collected_at提升为source_timestamp。

## 9. 行情源时间精度审计

- source_time_evidence(row)返回full_datetime/time_only/missing之一；只有完整日期时间可进入source_timestamp。
- U14质量回执增加总量及逐source分组计数；旧source_time_rows字段保留兼容，不再作为完整源时间覆盖率解释。
- U07跨日复盘对无效价格或无效日期保留pending，不消费原始遗漏事件的复盘资格。


### 8.1 共享bar事实全市场回执与质量审计

- all-market Runner读取U09本轮回执的bar_profile_symbols，并回读共享intraday_bars事实；核对标的数、唯一symbol、data_date、market_all fact_version、time-only精度和5m/30m数组结构。
- 0候选bar时标记not_exercised，不作为单元失败；有候选bar但共享事实缺失或版本错配则全市场验收失败。
- U14 source_time_audit核对full_datetime/time_only/missing总计及逐source总计必须等于market_all行数；缺时间不是默认失败，分类计数不一致才失败。
- 最新机器审计代码已提交，Run 51033233779正在运行；专项测试Run 51032721966 completed/success。


### 8.2 共享bar与源时间精度审计最终回执

- Run 51033233779 completed/success：source_time_audit.ok=true；逐source统计总数与行情行数相符。
- u09_shared_bar_fact_audit.ok=true：预期10只、实际10只、唯一10只；bar事实日期和market_all一致，market_fact_version匹配，malformed为空；5m 100条、30m 60条。
- 全市场其他硬审计同时通过：26公开单元24 success/2 skipped/0 failed；单一market_all fact_version；25份输出谱系核验通过、110条消费引用；生产状态库/共享输出均为空。


### 8.3 U18共享bar复用与降级

- U18的intraday_bars为可选事实，不进入必需依赖列表。
- 复用要求bar事实与market_all同data_date、同fact_version，并再次校验symbol行的market_fact_ref版本。
- profile有效时不请求该symbol的Tencent minute；无效时按symbol fallback，其他symbol独立继续。
- 回执分别统计共享bar使用数与分钟源fallback数；lineage记录实际读取的intraday_bars事实。
- 全量Runner U18早于U09，故该路径通常是fallback；生产intraday组U09早于U18，具备复用条件。两条路径分别测试，不调整生产调度。


### 8.4 U18 fallback路径运行证据

- Run 51034993596 completed/success：shared_bar_fact_usable=false、shared_bar_symbols_used=0、minute_fetch_symbols=2、minute_fail=0；证明无共享bar时按原分钟源独立运行。
- 生产DB/output不存在；本Runner仅为test隔离模式。
