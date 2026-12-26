# U13行业/概念板块资金流源适配器｜2026-12-26

## 本轮范围

本轮先建立可独立测试的板块资金源适配器，不修改U13现有生产分析路径。这样避免与PR #128/#130同时改动的`units/u13_fund_flow.py`产生冲突；待两条U13修复按串行规则合并/刷新后，再单独接入U13轮转采集。

## 源接口核验

- 行业板块代码列表：Eastmoney `push2.eastmoney.com/api/qt/clist/get`，过滤 `m:90+t:2`。
- 概念板块代码列表：同一接口，过滤 `m:90+t:3`。
- 历史日级资金流：`push2his.eastmoney.com/api/qt/stock/fflow/daykline/get`，`secid=90.BKxxxx`，`klt=101`。
- AKShare当前源码中行业与概念历史资金函数均使用上述daykline路径及字段序列：f51为交易日期、f52为主力净额、f57为主力净占比；它提供了接口实现依据，但不是本项目实时连通/完整覆盖验收。
- AKShare接口更名记录显示旧`stock_sector_fund_flow_hist`、`stock_concept_fund_flow_hist`已分别更名为`stock_fund_flow_sector_hist_em`、`stock_fund_flow_concept_hist_em`。本项目不引入AKShare依赖，使用现有标准库HTTP适配层。

## 口径与保护

1. 行业、概念分开保存，按`kind + board_code + data_date`识别记录；不与个股资金流直接相加。
2. 主力/大单等是Eastmoney供应商分类估算，不代表可识别的真实主力账户。
3. 板块历史接口仅提供交易日期，没有可靠的历史公开可用时刻；`source_available_at=null`、`source_time_quality=trade_date_only`。不得将交易日期伪装成完整source_timestamp，也不得据此宣称PIT可回放。
4. 缺失、重复、畸形日期或不完整分页不静默填0；适配器抛出FetchError或保留UNKNOWN。
5. 历史日期晚于as_of的记录过滤；默认不把历史重建冒充系统当时已采集/消费。
6. 本轮不接入评分、权重、阈值、交易信号、cron、通知或U08私有数据。

## 当前实现状态

- 已新增`core/sector_fund_flow.py`：板块代码分页映射、行业/概念历史日资金解析、日期过滤、重复行/异常响应保护。
- 已新增`tests/test_sector_fund_flow.py`：分页去重、行业/概念filter、历史字段映射、未来日期过滤、source availability UNKNOWN、非法输入、异常响应和重复日期回归。
- 精确代码/测试HEAD `744bd3801d63babf2b39a756f21abee164d7640b` 对应 GitHub Actions Run `51881503921` / Job `160401665974` SUCCESS；`Ran 249 tests` / `OK`，新增6项 `test_sector_fund_flow` 回归均实际执行通过；manifest 28 units、0 errors、19 warnings。随后仅同步本学习记录与PROGRESS文档，代码/测试文件未变化。当前阶段是隔离沙箱测试通过，不等于真实API连通、全板块覆盖、U13生产接入、生产自然运行或真实股市验证。

## 后续最小接入顺序

1. PR #128/#130对U13同一文件串行收敛；任何一条合并后另一条刷新main并重新测试。
2. 在最新main上接入独立`boards_fund_flow_daily`事实：`kind`、`board_code`、`board_name`、`data_date`、vendor、flow_definition、amount_unit、source_time_quality、availability_status、collected_at。
3. 采用有限轮转，不在每轮抓取全部行业/概念历史；先验证板块列表分页总数和代码稳定性，再决定Top/观察板块采集范围。
4. 个股资金窗口与板块资金窗口分开计算；板块数据时间可用性UNKNOWN时，不纳入历史as-of策略证据，只作为当前/事后观察，直至取得可信source_available_at。
5. U13每股与板块资金方向、相对强度、持续性分别输出，不合成万能总分；先跑沙箱，再等自然盘后回执。



## 历史功能对账与接入边界（2026-12-26）

### 五态清单
- **已验证可复用**：v3.7的申万行业日线只用于5日行业相对收益；v4.4.2的申万一级/二级行业快照提供指数涨跌幅和成交额（活跃度代理）；v4.4.3已有Sina行业/概念即时资金排行及THS行业/概念即时资金排行，并在17:30报告和09:45/10:23精选涨停板块核验中消费。即时功能可迁移复用，但不可当作历史序列。
- **已实现待接线**：PR #131新增Eastmoney行业/概念日级资金历史适配器，区别于上述即时排行；当前独立分支，不进入main U13生产路径。
- **已实现待验证**：代码/测试HEAD `744bd3801d63babf2b39a756f21abee164d7640b` Run `51881503921` / Job `160401665974` SUCCESS，249 tests / OK；六项适配器回归通过。真实API连通、全板块覆盖、单位和响应稳定性未验证。
- **当前缺失**：main U13有个股`fund_flow_daily`和盘中个股资金榜；`core.sources.boards()`仅为Sina板块名单/成分入口；main无板块日级资金事实/轮转采集。
- **已废弃/被替代**：行业相对收益、申万成交额快照不是资金净流入；即时Sina/THS排行不能替代板块历史日序列。

### 与现有PIT契约的隔离
PR #131行记录包含`data_date/net_amount/vendor/source/amount_unit/flow_definition/collected_at`，但明确`source_available_at=null`、`source_time_quality=trade_date_only`、`availability_status=unknown`。现有`aggregate_fund_flow_windows`要求可信`source_available_at`，因此这些历史行不能直接用于系统当时已知的PIT窗口，也不能混入个股`fund_flow_daily`。未来接入应使用独立`boards_fund_flow_daily`事实，行业/概念分别标识，和个股窗口独立计算；如做历史重建，必须标注public_history_reconstruction/UNKNOWN，不伪装成当时实时可见。

### 当前决定
PR #131不是旧版即时板块资金功能的重复实现，但保持Open/未合并、暂停生产接线，等待Owner决定是否以独立板块历史事实接入。当前不继续扩展API调查，不修改评分/权重/阈值/Cron/通知/U08。


## 输入契约复核与防复发记录（2026-12-26）

### 根因

1. Python `datetime.strptime(value, "%Y-%m-%d")`会接受部分非规范日期（例如`2026-1-2`）。若随后直接按原始字符串比较/排序，会造成as_of过滤和日期顺序不可靠。
2. 板块列表接口的`total`是分页完整性判断的必要字段。旧实现用`int(data.get("total") or 0)`，缺失/空值被误解释为0，第一页即可能提前结束并返回空列表，形成静默漏板块。

### 修复与测试

- `as_of`和provider `trade_date`都要求解析后往返格式严格等于`YYYY-MM-DD`；as_of非规范值在HTTP前拒绝，provider历史行非规范值按FetchError隔离。
- 列表响应缺失/空total明确报missing_total；布尔、负数、小数和非数字total报invalid_total；不再用0兜底。
- 新增4项回归：total缺失/空、total非法、非规范as_of预检、非规范provider日期fail-closed。
- 精确代码/测试树对应HEAD `00633bd8226c0679d0d812c10a5838a968247206`，PR Run `51929772824` / Job `160555907998` SUCCESS，253 tests / OK；manifest审计和artifact上传通过。

### 状态边界

该修复只增强独立适配器输入契约；不接入U13生产轮转，不改变评分/权重/阈值。供应商金额分类仍为估算；板块历史`source_available_at`仍UNKNOWN，不得作为已知PIT事实。真实API连通、全板块覆盖、生产接线和真实市场运行仍未验证。

PROGRESS.md由PR #132独占维护；本PR不再携带PROGRESS快照改动，状态数据已单独交接给#132。ERRORS.md与业务蓝图由PR #136按既定顺序同步。


## 增量边界复核：分页快照一致性与严格参数类型（2026-12-26）

复核分页映射后发现，若供应商在分页过程中改变total，旧逻辑可能按较小的旧total提前停止；同一板块代码若跨页返回不同名称，也可能被后值静默覆盖。另有page_size/max_pages/limit通过int()隐式转换，bool/浮点/数字字符串可能被误当作合法参数。

本次修复：
- 分页过程中total必须保持一致，否则以FetchError拒绝本轮板块列表。
- 同一BK代码跨页名称冲突时fail-closed，不静默覆盖。
- page_size/max_pages/limit只接受范围内的严格整数；拒绝bool、浮点和字符串隐式转换。
- 新增分页total漂移、重复代码名称冲突和参数类型负例。

此修复仍只属于独立适配器，不接入U13生产轮转；行业/概念与个股资金流继续分开。source_available_at仍为UNKNOWN，供应商分类仍是估算，不得作为已知PIT真实主力资金证据。


## THS独立板块资金源实测｜2026-12-26

- Live probe HEAD `056806b7eac55048e0175e2dc07daf430dc915f7`；Run `51956894745` / Job `160641149211` SUCCESS。
- AKShare `1.20.88` 的同花顺行业资金流返回90行，概念资金流返回387行；字段含板块名称、行业指数/涨跌幅、流入、流出、净额、公司家数等。
- 本次Eastmoney行业/概念板块字典接口连续3次HTTP 502，无法完成同名板块方向对账；不报告一致率、不把两个供应商数据合并。
- THS接口的行业/概念榜单是当前快照，不含可验证的source_available_at；未证明可回溯的历史逐日序列，也未证明PIT发布时间。
- THS资金定义与Eastmoney订单规模分类估算不是等价口径；当前只认定为独立实时方向候选，不进入历史窗口或生产评分。
- 源码依据：AKShare官方实现 `https://github.com/akfamily/akshare/blob/main/akshare/stock/flow/stock_fund_flow.py`，接口说明 `https://data.10jqka.com.cn/funds/hyzjl/` 与 `https://data.10jqka.com.cn/funds/gnzjl/`。

因此A4当前状态：THS实时行业/概念快照已可访问；跨源同日对账、历史资金序列、源发布时间及供应商口径等价性仍未完成。


## THS快照适配器实现与回归｜2026-12-26

- 新增`ths_sector_fund_flow_snapshot(kind)`独立适配器，支持industry/concept两种当前快照；lazy import AKShare，不增加U13默认网络调用。
- THS“净额(亿)”按100,000,000 CNY转换，保留原始`net_amount_native`和`provider_native_unit=CNY_100M`。
- THS未返回可验证交易日期和source_available_at，故`data_date=null`、`date_basis=collection_date_unverified`、`source_timestamp=missing`、`source_available_at=null`、`pit_eligible=false`；不进入3/5/10/20日历史窗口，不与Eastmoney订单规模分类估算合并。
- 最新代码HEAD `9c9e7147205adb6cda451a52a4295244640fec98`；U28全仓Run `51957588062` SUCCESS，259 tests/OK；只读manifest审计通过并上传artifact `17915946839`。


## THS多周期板块资金快照候选｜2026-12-26

- THS行业/概念接口支持`即时`、`3日排行`、`5日排行`、`10日排行`、`20日排行`五种当前周期榜单。
- `ths_sector_fund_flow_snapshot(kind, period)`已扩展period白名单和`window_days`字段；仍保留`data_date=null`、`source_available_at=null`、`source_timestamp=missing`、`pit_eligible=false`，不得当作可回放的历史日线。
- 代码HEAD `643987765f13dc15f7dd44f1707a9fc937d92ca9`；U28 Run `51958770670` / Job `160647003836` SUCCESS，261 tests/OK；只读manifest审计通过，artifact `17914884937`。
- 全周期THS live adapter probe Run `51959397811` / Job `160648962293` SUCCESS；行业即时/3/5/10/20日均90行，概念即时/3/5/10/20日均387行；每个周期均验证`data_date=null`、`source_available_at=null`、`pit_eligible=false`、`pit_guard_verified=true`、`provider_snapshot_only=true`。
- 即使3/5/10/20日榜单可访问，它们也只是当前滚动窗口快照，没有历史逐日数据和源发布时间；只可作实时独立方向诊断，不可替代历史资金事实或系统PIT。


## 多周期live adapter最终回执更正｜2026-12-26

- 最新THS live adapter Run `51959397811` / Job `160648962293` SUCCESS；AKShare `1.20.88`。
- industry：即时/3日/5日/10日/20日各90行；concept：五个周期各387行。
- 实际通过`ths_sector_fund_flow_snapshot`归一化适配器请求，原生`CNY_100M`值保留并换算CNY；每组都回读到`data_date=null`、`source_available_at=null`、`pit_eligible=false`、`pit_guard_verified=true`、`provider_snapshot_only=true`。
- Eastmoney行业/概念字典在本次live probe均三次失败（HTTP/provider FetchError）；因此`direction_agreement_rate=null`，不得声称跨源方向一致。
- 上一版探针把“所有行pit_eligible均为False”写成了`pit_eligible=true`，已修正字段为`pit_guard_verified=true`且`pit_eligible=false`，本次精确HEAD复测通过。


## 2026-12-27｜非有限资金金额回归与精确HEAD复核

- 在Eastmoney历史净额解析和THS快照净额解析中新增fail-closed回归：NaN、正/负Infinity及非法数字文本均拒绝，不允许污染排序/方向计算。
- 最新测试文件Blob：`3d654fb399601904cb782ef5cc58e6106281cd12`；PR HEAD `f8d3cd0b7d11d0778c4e993994732440b4662ba6`。
- 精确PR Run `52010302531` / Job `160810863020` SUCCESS，264 tests / OK；日志确认Eastmoney与THS两项新增测试均执行通过，manifest审计步骤成功。
- 独立live probe Run `51959397811` / Job `160648962293` SUCCESS，运行HEAD `1c50c05dd24dfeecb645e4658d1a2b3d78b6ff7e`，AKShare 1.20.88：THS行业90行、概念387行；即时/3/5/10/20日均可取样，但全部`data_date=null`、`source_available_at=null`、`pit_eligible=false`、`provider_snapshot_only=true`。Eastmoney行业/概念字典探针均不可用，direction_agreement_rate=null；没有跨源一致性结论。
- 因此当前只验证THS当前快照可访问和PIT保护生效；不证明THS历史逐日序列、源发布时间、Eastmoney稳定可用或供应商口径等价。适配器仍不接入U13生产轮转/评分，不与个股资金流合并，不改变策略/权重/阈值/Cron/通知/U08。
