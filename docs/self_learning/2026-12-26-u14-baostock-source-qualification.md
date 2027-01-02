# U14 B4 BaoStock来源资格审查｜2026-12-26

## 范围

只验证BaoStock公开API是否具备证券主数据、历史证券池、ST/停牌日状态、日线OHLCV和复权因子能力。此研究探针不写入小艺生产事实、不接评分、不保存/分发完整行情档案。

## API能力与官方说明

- `query_stock_basic()`：证券代码/名称、IPO日期、退市日期、证券类型、上市状态。
- `query_all_stock(day)`：指定历史交易日证券池与tradeStatus；包含A股和指数。
- `query_daily_history_k_AStock(date)`：指定日全A股日线，字段含OHLC、前收、成交量/额、adjustflag、tradestatus、isST等。
- `query_adjust_factor(code,start_date,end_date)`：证券历史复权因子；另有按日复权因子接口。
- 官方说明停牌日的日线OHLC等于前收、成交量和成交额为0、换手率为空；复权使用BaoStock涨跌幅复权法，与同花顺/通达信口径可能不同。

参考：
- API文档：`https://www.baostock.com/mainContent?file=pythonAPI.md`
- A股K线字段与复权说明：`https://www.baostock.com/mainContent?file=stockKData.md`
- 本地数据与每日增量/复权因子示例：`https://www.baostock.com/mainContent?file=localdatafactorInfo.md`
- PyPI BaoStock 0.9.4：`https://pypi.org/project/baostock/`
- BaoStock免责声明：`https://www.baostock.com/disclaimer`

## 实测回执

- BaoStock客户端版本：0.9.4；PyPI包标注BSD License，但该许可只针对客户端包，不自动授予底层行情数据的再分发/商业使用权。
- Run `51956471753`：基础证券主数据和四只目标股票历史行情/复权因子探针SUCCESS。
- Run `51957212873` / Job `160642146724`：退市、ST与停牌样本探针SUCCESS。
- 样本规范化payload SHA256：`5fbfda3e5ad52880b0ed5449623c658edcf6a103b699860512812b0b44c8c550`。这是本次API样本报告摘要的hash，不是全量行情数据集hash。

### 证券主数据/退市

- `query_stock_basic`返回9,088条证券记录，其中股票类型5,570条；具有退市日期或退市状态345条。
- 退市样本：`sh.600003`（ST东北高），IPO `1999-08-10`，outDate `2010-02-26`；退市前最近交易日 `2010-02-25`仍出现在历史证券池。

### ST/停牌历史样本

- 对退市样本向前365个自然日查询到245条日线记录。
- 245/245条记录 `isST=1`。
- 233/245条记录 `tradestatus=0`；样本行同时显示成交量/额为0，价格等于前收。
- 退市样本复权因子事件7条，均通过正数/有限值校验。

### 与QTrade四只目标样本对账

| BaoStock code | 日期 | OHLC/成交量/成交额 |
|---|---|---|
| sh.600611 | 2024-07-16 | 与QTrade逐项精确一致 |
| sz.002261 | 2024-08-23 | 与QTrade逐项精确一致 |
| sh.600839 | 2024-08-19 | 与QTrade逐项精确一致 |
| sz.000158 | 2026-09-16 | 与QTrade逐项精确一致 |

四只目标均在对应历史证券池中；单股adjust_factor事件数分别14、9、12、5，抽样因子均为有限正值。

## 最新全市场探针

代码HEAD `4c28abeeb95cf1470e9c4405e235dad454326aac`已增加`query_daily_history_k_AStock(date)`与`query_daily_adjust_factor(date)`全市场样本：统计每日A股总量、ST数量、停牌数量、状态异常行、停牌OHLC/量额形态与当日复权事件。Run `51958421020`排队中，结果尚未验收。

## 接受边界

- 当前已验证：客户端API可访问；四只目标样本双源一致；一个退市ST样本有历史ST/停牌日记录；复权因子可返回且样本数值有效。
- 尚未验证：全历史全市场覆盖率、全部退市证券连续历史、所有交易日状态完整性、全市场复权因子历史完整性、与Qlib/QTrade因子口径全量一致。
- source_available_at/供应商发布时间未提供；历史API回查不能证明小艺在历史as-of当时已采集/消费，不能认证系统PIT。
- PyPI包BSD许可不等于行情数据许可。BaoStock免责声明未明确授予底层行情数据的再分发/商业使用权；在获得明确数据授权前，仅限隔离研究/内部验证，不接生产、不公开分发原始数据。
- BaoStock复权采用涨跌幅复权法，与同花顺/通达信可能不同；需单独定义复权基准与转换验证，不可混用因子。

当前候选状态：`API_SAMPLE_VERIFIED`、`TARGET_SAMPLE_RECONCILED`、`DELISTED_ST_SAMPLE_VERIFIED`；全市场状态/复权快照待运行；数据授权与系统PIT为`UNKNOWN`。不标记`ASOF_READY`。


## 四个历史交易日全市场日线状态/复权快照｜2026-12-26

- Run `51958421020` / Job `160645918618` SUCCESS；代码HEAD `4c28abeeb95cf1470e9c4405e235dad454326aac`。
- 样本payload SHA256：`12f959c9a8271c3660b7364db967d881e5c097cd11bb468e216bc2acf8bcc04d`。
- 四个目标交易日的全A股日线批量行数、ST数、停牌数、当日复权事件数：

| 日期 | 全A股行数 | isST=1 | tradestatus=0 | 当日复权事件 | 状态字段异常 | 复权因子异常 |
|---|---:|---:|---:|---:|---:|---:|
| 2024-07-16 | 5,111 | 143 | 17 | 44 | 0 | 0 |
| 2024-08-19 | 5,103 | 130 | 14 | 5 | 0 | 0 |
| 2024-08-23 | 5,102 | 129 | 14 | 15 | 0 | 0 |
| 2026-09-16 | 5,220 | 201 | 14 | 31 | 0 | 0 |

- 四只目标股票的全市场批量日线行与逐股历史接口行逐字段一致；四只目标均在对应历史证券池中。
- 全市场停牌记录中有14—17条不符合本探针的`OHLC全部等于preclose`形态检查；状态字段本身均有效。单独停牌样本Run `51960675533` / Job `160653352238` SUCCESS：2024-07-16共17条停牌行，17/17条OHLC均等于preclose，volume/amount为空字符串、非数字0，非零成交量额0；首条sh.600277逐股历史接口返回相同空值。
- 本探针仅验证四个历史日截面，不证明所有交易日或所有证券的连续历史覆盖；source_available_at仍未提供，系统PIT仍未认证。


## 停牌字段空值与价格形态复核更正｜2026-12-26

前一版全市场探针把停牌行的`volume/amount`空字符串当作非零异常，导致`invalid_suspension_shape_count`被误命名为价格形态异常。该判断不准确，现已拆分为价格形态、成交量额缺失、非零成交量额三个独立指标。

- 单日异常复核Run `51959788768` / Job `160650193416`成功：2024-07-16全A股5,111行、停牌17行；17/17行的OHLC均等于preclose，`tradestatus=0`；volume与amount均为空字符串，不是数字0。首条样本`sh.600277`的逐股历史接口返回相同空值。
- 因此：停牌状态由`tradestatus=0`确认；OHLC=preclose形态在该17行样本中全部通过；成交量/额必须保留UNKNOWN/缺失，不得填0或宣称真实零成交。
- 全市场探针代码已修正为分别统计`suspension_price_shape_invalid`、`suspension_turnover_missing`、`suspension_turnover_nonzero`；最新复测Run `51960625911`正在执行。
- 异常样本复测Run `51960675533`正在执行。上一版14—17条“invalid suspension shape”计数已作废，等待新分类回执。

该更正不影响`isST`与`tradestatus`状态字段的有效性结论；但停牌成交量/额字段缺失是供应商数据质量限制，必须作为UNKNOWN留痕。


## 停牌空值全市场复测最终回执｜2026-12-26

Run `51960625911` / Job `160652821445` SUCCESS，代码HEAD `4bd8d6d6468bacfed4a3b788625757e5e23cc275`，报告SHA256 `d5546d5484ba973e811372dab7685514cb7ff173c236a3de2d27987d37c4adf3`。

| 日期 | 全A股行数 | ST数 | 停牌数 | 停牌价格形态异常 | 停牌量额缺失 | 停牌量额非零 | 状态字段异常 | 当日复权事件 | 因子异常 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2024-07-16 | 5,111 | 143 | 17 | 0 | 17 | 0 | 0 | 44 | 0 |
| 2024-08-19 | 5,103 | 130 | 14 | 0 | 14 | 0 | 0 | 5 | 0 |
| 2024-08-23 | 5,102 | 129 | 14 | 0 | 14 | 0 | 0 | 15 | 0 |
| 2026-09-16 | 5,220 | 201 | 14 | 0 | 14 | 0 | 0 | 31 | 0 |

- 全市场批量日线中的停牌行OHLC均等于preclose；volume/amount为空字符串，不是数字0；不能把空值补0。
- 同一日单股历史接口样本sh.600277也返回相同空值；退市样本sh.600003的历史单股接口则返回显式`0.0000`。因此必须保留原始数值状态：显式0可记0，空字符串必须记UNKNOWN。
- 四只目标股票的全市场批量日线与单股历史行逐字段一致；全市场`isST`/`tradestatus`状态字段均有效，日复权因子均通过有限正值检查。
- 该验证仅覆盖四个历史日截面，不证明全历史连续覆盖或系统PIT；数据授权仍UNKNOWN。


## 2026-12-27｜停牌探针workflow路径修正与精确回执

- 发现`u14-baostock-suspension-anomaly-probe.yml`的push.paths误指向`u14-baostock-b4-probe.yml`，导致单独修改停牌探针workflow文件本身不会触发该workflow。已修正为引用自身路径。
- 同时在停牌样本脚本中明确注释：供应商返回空volume/amount是UNKNOWN，不是数值0；缺失计数与非零成交量额异常分开。
- 最新停牌探针源码Blob：`b4cf414eb1a795fcfbc55472867f9c08a3e56395`；workflow Blob：`2d2bd008cf4dfc99fa90a02b7b95e5164549e963`。
- 精确Push Run `52011613378` / Job `160815250564` SUCCESS。报告：2024-07-16全A股5,111行、停牌17行；价格形态异常0、停牌量额缺失17、非零成交量额0；首个逐股历史接口样本sh.600277同样volume/amount为空字符串。
- BaoStock B4主探针当前脚本Blob `dca0b37bfe29efab015dbe7e750bccab576f38c8`与Run `51960625911`受测HEAD脚本一致；Qlib日线缺口探针在当前HEAD `76dd46a251b700d53d4d6f74304685fc3ddd3844`由Run `51962173445` SUCCESS。
- 当前HEAD文档同步不改变上述已测脚本/工作流Blob。结论仍限四个历史截面和样本：BaoStock底层行情授权、source_available_at及系统PIT均UNKNOWN；不接生产，不公开分发原始数据，不标记ASOF_READY。
