# U14 BaoStock 指数日线来源资格审查（2026-12-30）

> 当前判定：技术样本曾通过；供应商访问稳定性未通过；数据许可 UNKNOWN；生产采集契约未批准；source_available_at 必须沿用 U13 时间证据分层；生产资格 NOT_QUALIFIED。
> 本文只审查 U14 指数日线来源，不涉及其他单元生产改动。

## 1. 历史与当前基线

- 当前main基线：`b29c89c13175a1320abf44827f0cf304c25cee5d`。
- 当前续接分支：`research/u14-baostock-index-kline-probe-20261230-r5`，从上述main SHA创建，避免沿用过期父线。
- 当前PR #426（Draft）最新HEAD `cb3eee425a1f04d8f8c1b9143bf53917bef79363`，base main `b29c89c13175a1320abf44827f0cf304c25cee5d`，20 ahead / 0 behind。通过merge commit `1fd750a9cf8a028ce1c943f5193fce3578fb00a3`纳入main的通知outbox锁文件更新，保留r5全部内容。
- 旧PR #416（base `6b8f23fb...`）与#421（base `a0e50ad...`）均已关闭未合并。PR #423（base `7010594...`）因main继续前进到`7e07b718...`而过期，现已关闭未合并，由PR #426（r5）替代。旧分支保留作审计记录，当前工具未提供删除远端分支的能力。
- 原PR #414已关闭未合并；#416是其后继研究PR。历史PR #146的BaoStock范围是证券状态/个股日线/复权接口，不是指数日线，不能替代本次指数资格审查。
- 最近一次成功在线探针：Run `52718839447` / Job `163159209342`，代码/测试HEAD `dfb3cf101e5fcbbc796d482f44d9db921008e23f`，BaoStock client 0.9.4，六项探针单测通过。
- 该次成功样本：`sh.000001`、`sz.399001`、`sz.399006`、`sh.000300`、`sh.000905` 各59条有效唯一日线，日期范围2026-10-08至2026-12-29；重复/无效行0；未持久化原始行情。
- 请求窗口为2026-10-01至2026-12-30；北京时间17:09发起时，尽管end_date为12-30，五个指数最新仍为12-29。该样本没有证明12-30当日日线在17:09前已可用。
- 代码/测试Blob：脚本`911b7a5a9234836be3174ac5d47c87b10dd41e35`，测试`e49e8d674238116c8d8586623ada9ba2e8735449`。后续代码改动仅将BaoStock导入移入`main()`，避免可选包在全局测试发现阶段成为依赖。
- 旧分支完整测试：Run `52719053703` / Job `163159918311`，2404 tests / OK，manifest 29 units / 0 errors / 2 warnings；该回执只对其精确HEAD有效，当前main已继续前进，r5分支需重新验证。

## 2. 数据许可审查

### 2.1 已查官方材料

1. [BaoStock Python API文档](https://www.baostock.com/mainContent?file=pythonAPI.md)：说明历史K线接口、日期字段与频率/复权参数；指数没有分钟线；公开接口说明未提供指数日线数据的独立再利用许可条款。
2. [BaoStock免责声明](https://www.baostock.com/disclaimer)：网站内容的知识产权及未经书面许可复制、传播或商业使用限制，不能把“可访问”理解成“可任意复制/传播”。该公开文本没有清楚界定底层API行情数据、衍生数据和个人内部研究的许可边界。
3. [BaoStock平台入口](https://www.baostock.com/xampp/)列有平台访问规则/受限IP查询入口；本轮没有取得生产调用频率、并发、IP限制和封禁规则的完整书面确认。

### 2.2 许可结论

**DATA_RIGHTS_UNKNOWN，不满足生产接入门槛。**

客户端软件包许可不等于底层行情数据许可；免费登录/可查询也不等于允许自动采集、长期存储、展示或再分发。本仓库公开，`runtime-data`同样是公开可读边界。

尚无书面确认覆盖以下用途：
- 个人非商业定时自动调用及其频率/并发/IP限制；
- 原始指数日线长期持久化；
- 个人研究、图表展示及衍生指标；
- 本人手机端/私人应用展示；
- 原始或规范化数据、衍生数据写入公开GitHub/runtime-data并对外传播；
- 缓存期限、署名、删除要求和条款版本。

需向BaoStock官方（公开联系邮箱`baostock@163.com`）取得可归档的书面答复。未取得前，不向公开runtime-data写入任何BaoStock原始行情或衍生行情事实。

## 3. 指数覆盖核对

当前main的`units/u14_market_feed.py`指数快照集合：
- `sh000001` 上证指数
- `sz399001` 深证成指
- `sz399006` 创业板指
- `sh000688` 科创50
- `bj899050` 北证50

成功探针集合：
- `sh.000001` 上证综指
- `sz.399001` 深证成指
- `sz.399006` 创业板指
- `sh.000300` 沪深300
- `sh.000905` 中证500

前三项重合，沪深300/中证500是新增基准；**科创50与北证50没有测试**。因此本次仅证明五个指定代码在一次Runner中返回了有限样本，不代表U14现有五指数完整历史覆盖通过。

另未完成：逐交易日历缺口对账、第二独立来源核验、preclose/pctChg/volume/amount字段级完整性与单位验证。样本数59不等于预期交易日全覆盖。

## 4. source_available_at：沿用U13既有时间证据契约

权威依据：`docs/U13_FUND_FACT_QUALITY_CONTRACT.md` §2.1–2.2。不得另造一套U14时间口径。

BaoStock日线返回`date`是交易所行情日期，不是供应商发布时间；探针未取得原生发布时间字段，故`provider_reported_available_at`/供应商原生source timestamp必须标`missing`。

对只返回交易日的指数日线，沿用U13的`provider_date_only`：
- `availability_lower_bound`：`data_date`当日15:00:00+08:00（交易所收盘下界，不是供应商已发布的证明）。
- `first_observed_at`：本系统首次成功读取并校验该行/版本的真实带时区时间；刷新取`min(旧first_observed_at, 本次)`，不得被后续刷新覆盖。
- `availability_upper_bound`：`first_observed_at`。
- date-only的`source_available_at`：取`first_observed_at`，不伪造固定15:00发布时间。
- `last_observed_at`：本次刷新时间；`collected_at`仍表示最近一次采集。
- 供应商修订同一交易日数据时，追加新版本/哈希并记录新版本首次观察时间，不覆盖旧版本。

历史回补时，`first_observed_at`只能是本次系统实际看到它的时间；必须标`knowledge_mode=public_history_reconstruction`、`pit_eligible=false`，不能回填成历史交易日当时已知。真实逐日采集只有在首次观察回执存在且不晚于as_of时，才可按`system_collected_by_asof`评估；仍须经消费端测试。不得把15:00收盘下界冒充source_available_at。

本次17:09请求截止12-30仍只返回12-29，进一步说明固定15:00发布时间假设不成立；单次样本不能推断每日固定延迟。

## 5. 与当前main U30消费者的source-time契约冲突

### 5.1 当前main真实实现（不是旧PR快照）

- 当前main `units/u30_cross_board.py` Blob `1c63f330bb4b87f1d1b209a2ca11f5aa73546563`中的`_u30_kline_close_map`强制要求：
  - `source_available_at == data_dateT15:00:00+08:00`
  - `availability_precision == trade_date_only_conservative_eod`
  - `knowledge_mode == public_history_reconstruction`
- 当前main `tests/test_u30_cross_board.py` Blob `f203223ebe4fa74db3d7b20fdf6805e845e30ac2`的测试明确验证该EOD代理，并把输出标为`source_time_quality=conservative_eod_proxy_not_verified_publication_time`、`pit_eligible=false`。
- 这说明当前U30路径把15:00当作历史描述性计算的保守EOD代理，并明确声明它不是已验证的供应商发布时间；它不是BaoStock的source_available_at证据。
- 旧PR #415已关闭未合并。它的`read_u14_kline_facts_for_members`/manifest读取设计不在当前main文件中，不能把旧PR的`market_kline_daily`读取器当作当前生产事实契约。当前main的纯计算函数接收已准备好的facts参数；数据事实类型仍需在接线前确定。

### 5.2 与U13及BaoStock的冲突

- U13权威契约对date-only数据要求`availability_lower_bound=data_dateT15:00`、`availability_upper_bound=first_observed_at`、`source_available_at=first_observed_at`。
- BaoStock没有返回原生发布时间。把实际`first_observed_at`写入`source_available_at`，会被当前U30的15:00相等校验拒绝；反过来把15:00写进`source_available_at`，又会把市场收盘下界冒充源可用时间。
- 当前U30虽把该值标为未验证EOD代理且PIT=false，但字段名仍与U13真实观察时间语义冲突。不能静默改写BaoStock事实以迁就消费者，也不能将代理说成供应商发布时间。

### 5.3 接线前必须统一的方案

- 建议保留真实`source_available_at=first_observed_at`，另设`market_close_at`或明确命名的`data_date_eod_proxy`用于非PIT历史描述；U30历史窗口可按`data_date`组织并保持`pit_eligible=false`，不能把EOD代理当成as-of可知时间。
- 真实as-of消费必须要求`first_observed_at/source_available_at <= as_of`且`knowledge_mode=system_collected_by_asof`；历史回补只能是`public_history_reconstruction` / PIT=false。
- 事实类型仍需在接线前选择：A) 共用`market_kline_daily`并增加`instrument_type=index`，同时让股票覆盖率统计排除指数；B) 独立`market_index_kline_daily`并给U30增加明确读取路径。旧PR #415的manifest方案不作为既定决定。
- PR #415已关闭未合并；本线不修改U30代码或其他窗口PR。必须由U30 Owner确认时间字段迁移与测试，再接入BaoStock。缺事实/不合格时继续UNKNOWN。

## 6. 生产采集契约草案（未批准、未实现）

- 范围仅指数日线；不承诺指数分钟线/实时行情；不替换U14现有新浪/腾讯盘中快照。
- BaoStock client固定版本0.9.4；API`query_history_k_data_plus`；frequency=d；adjustflag=3；代码映射显式维护。
- 每行保存provider、provider_code、规范化symbol、data_date、OHLC、请求参数、版本哈希、quality与U13时间证据字段。
- volume/amount/pctChg/preclose在单位和字段语义未核验前标UNKNOWN，不参与计算；空值不填0。
- 逐指数对交易日历核验缺日/重复/无效行；失败、空响应、登录失败、源时间不明、许可不明分别记录；不以旧快照冒充当日数据。
- 仅复用现有U14 afterhours入口；不新增cron、不盘中轮询。若当日未发布，标pending/partial，不写成功新鲜事实；请求频率/重试必须服从BaoStock书面访问规则。
- 许可未确认前不写生产facts或公开runtime-data；若仅允许内部使用，先实现获准的私有持久化路径。
- 写入前先解决第5节事实类型与U30消费端契约；不直接把样本写进现有生产清单。

## 7. 当前资格状态

| 审查项 | 状态 | 说明 |
|---|---|---|
| 五个指定代码API样本 | PASS（有限样本） | 一次成功Runner；5×59 |
| 完整字段/交易日连续性 | UNKNOWN | 未做日历缺口及单位核验 |
| BaoStock数据许可 | UNKNOWN | 无书面授权 |
| U14当前五指数覆盖 | PARTIAL | 科创50、北证50未测 |
| 供应商原生source_available_at | NOT_PROVIDED | 只有交易日字段 |
| U13时间证据字段契约 | 可复用 | 需消费端适配和测试 |
| BaoStock登录稳定性 | NOT_QUALIFIED | 两次有界尝试均3次登录失败，错误10002007 |
| U30事实类型/时间兼容 | BLOCKED | PR #415候选消费者仍要求15:00代理 |
| 生产采集契约 | DRAFT | 未写生产采集代码 |
| 生产资格 | **NOT_QUALIFIED** | 不得生产接入 |

## 8. 探针依赖隔离与访问稳定性回执

- 首次全模式测试发现探针模块顶层导入可选BaoStock包，导致`ModuleNotFoundError`；Run `52718656887` / Job `163158590030`为2399 tests、1项导入错误。
- 修复：提交`1b722d89c468aa53a992cbff378987c921d0bfdd`将BaoStock导入移入`main()`；全局测试不依赖可选包，专用研究workflow固定安装0.9.4。
- 修复后全模式Run `52719053703` / Job `163159918311`：2404 tests / OK；manifest 29 units / 0 errors / 2 warnings。
- 后续在线探针Run `52719374391`首次Job `163161076177`与一次有界重跑Job `163161407388`均在登录阶段3次返回`10002007`；未进入指数查询、未写入数据。停止进一步重试，避免未知访问规则下扩大IP限制风险。
- 旧研究workflow曾因PR同步/文档更新造成重复在线请求风险；r5分支将workflow改为仅手动触发（workflow_dispatch），在数据许可与访问规则未确认前不自动请求供应商。

## 9. 下一步顺序

1. 取得BaoStock关于个人自动采集、存储、内部展示、公开runtime-data及衍生数据的书面许可。
2. 在访问规则明确后，补测科创50/北证50，并核对交易日历、完整字段与单位；不通过则明确unsupported。
3. 与PR #415负责人对齐U13时间证据契约、事实类型和U30读取器；先做mock/负向测试，再谈接入。
4. 许可、覆盖、字段、时间、存储边界全部有证据后，再提生产接入PR；生产调度/部署仍需独立授权与生产回执。

**最终原则：BaoStock目前只是可继续研究的指数日线技术候选，不是已获许可、时间可信且稳定可用的生产数据源。P0-3保持未完成。**

## 10. 当前main精确HEAD验证回执

- PR #426 HEAD `cb3eee425a1f04d8f8c1b9143bf53917bef79363`，base main `b29c89c13175a1320abf44827f0cf304c25cee5d`，20 ahead / 0 behind。
- Full-mode Run `52723839593` / Job `163176037424`：`Ran 2456 tests / OK`；manifest 29 units / 0 errors / 2 warnings。
- Freshness Run `52723838731` / Job `163176034358`：`status=pass`、`reasons=[]`，base/head如上。
- 这是研究分支测试与仓库新鲜度证据，不是生产采集、自然运行或设备送达证据；PR仍保持Draft。


## 11. 修正为U14真实五指数后的在线复测（2026-12-30）

### 11.1 代码映射纠正

- 旧探针曾使用沪深300（sh.000300）和中证500（sh.000905）替代U14实际指数，故旧的“5×59”只能作为历史样本，不是U14五指数覆盖证据。
- 本次将`INDEXES`改为直接对应U14五指数：`sh.000001`上证、`sz.399001`深证成指、`sz.399006`创业板、`sh.000688`科创50、`bj.899050`北证50；`MIN_REQUIRED_ROWS`从21提高到60，并增加测试锁定该映射。
- 研究workflow仅在本研究分支相关文件push时触发；仍为contents:read、一次性低频、无原始数据持久化，不增加生产调度。

### 11.2 最新在线结果

- 精确HEAD：`af0aaee8d4158fbc1f4e7856a6e155d142730d8a`。
- Run `52728826361` / Job `163192859040`：workflow失败，原因是五指数全覆盖门槛未满足，不是Runner安装或登录前置失败。
- BaoStock登录本次一次成功（login_attempts=1）；查询返回：
  - 上证指数：60根有效唯一日线，2026-10-08至12-30，重复/无效0。
  - 深证成指：60根有效唯一日线，2026-10-08至12-30，重复/无效0。
  - 创业板指：60根有效唯一日线，2026-10-08至12-30，重复/无效0。
  - 科创50：0行。
  - 北证50：查询失败（探针仅记录RuntimeError类型，尚未提取供应商错误码）。
- 因而BaoStock对U14真实五指数目前仅3/5，未达到五指数资格门槛。登录一次成功只说明本次连接成功，不能推翻之前多次`10002007`失败或证明长期稳定。
- 本次无原始行情持久化，`source_available_at`仍未提供，rights仍为UNKNOWN；不得生产接入。

### 11.3 CI与当前结论

- 同HEAD U28 pre-layout Run `52728829394` / Job `163192869838`：2503 tests / OK；manifest 29 units / 0 errors / 2 warnings。
- Freshness Run `52728829532` / Job `163192869915`：失败，明确原因`pull_request_head_is_behind_or_diverged_from_target_base`；该失败与供应商探针无关，需先同步main再对最终HEAD复测。
- BaoStock状态更新为：`TECHNICALLY_PARTIAL_3_OF_5`、`LOGIN_INTERMITTENT_NOT_STABLE`、`DATA_RIGHTS_UNKNOWN`、`PRODUCTION_NOT_QUALIFIED`。
- 结论：当前新浪/腾讯两源已完成五指数一次性技术覆盖；BaoStock只能补充前三个常见指数，科创50/北证50未覆盖，暂不作为完整五指数备用源。若后续再探测，先提取并审查供应商错误码，避免盲目重试。


## 12. 同步最新main后的精确HEAD回执

- 当前main：`9cf17ef41d8e85b2717076b7816560ba4519eeaa`。
- 当前研究分支HEAD：`584a69f3ec704ccd8f697a34b73b9ca628461dcb`；compare 28 ahead / 0 behind。
- U28 pre-layout Run `52729466178` / Job `163195033026`：2503 tests / OK；manifest 29 units / 0 errors / 2 warnings。
- Freshness Run `52729466183` / Job `163195033315`：SUCCESS，reasons=[]。
- 以上只证明研究分支精确HEAD的全量CI和仓库新鲜度；不改变BaoStock 3/5覆盖、访问稳定性未证明、许可UNKNOWN和生产NOT_QUALIFIED结论。


## 13. 最终文档回执HEAD（2026-12-30）

- 文档回执更新后的最终研究HEAD：`d26fb18666e8ed15829e52b17596c5d9a8b97a79`；main `9cf17ef41d8e85b2717076b7816560ba4519eeaa`；29 ahead / 0 behind。
- Full-mode Run `52729615698` / Job `163195535131`：2503 tests / OK；manifest 29 / 0 / 2。
- Freshness Run `52729615699` / Job `163195534845`：SUCCESS，reasons=[]。
- 本次只更新审计文档，供应商资格结论不变：BaoStock 3/5、访问稳定性未证明、许可UNKNOWN、生产NOT_QUALIFIED。
