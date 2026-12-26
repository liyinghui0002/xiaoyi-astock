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

