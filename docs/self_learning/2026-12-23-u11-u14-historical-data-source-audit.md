# U11/U14历史题材与行情证据补齐审计（2026-12-23）

## 本轮实际完成
- 回读研究分支上的U11、U14实现和ReplayContext，以及既有U10/U12/U13证据包。
- 为U11、U14分别建立单元归属的历史证据包：`units/replay_evidence/u11_theme_sentiment.json`、`units/replay_evidence/u14_market_feed.json`。
- 核对公开数据源能力与边界；未将当前概念成分名单当作历史成分，未将个股K线当作全市场历史快照。
- 本轮未下载四票完整历史行情文件，也未执行全市场回放；缺口继续明确标记UNKNOWN。

## U11：历史题材、产业链和社会舆情
当前U11实现主要按当日板块涨幅、成交额、成分数量计算热度代理；代码中的`source_timestamp`为missing，社媒/传闻原始数据源尚未接入。
AKShare文档将`stock_board_concept_cons_em`描述为当前时刻概念成分股，`stock_board_concept_hist_em`提供概念指数历史行情。后者不能证明某股票在历史日期属于该概念，也不能提供历史成员首次纳入日期。
- 大众交通：历史概念成分与社媒传播档案UNKNOWN；公司“智能网联业务仍处实验阶段、基本不产生收入”的反向证据应由U10并列供U11参考。
- 拓维信息：2023年报公开的华为云、鲲鹏/昇腾、盘古、开源鸿蒙合作是公司关系事实，不等于历史板块成分或订单。
- 四川长虹：跨境支付/CIPS、华为海思、星闪等二手题材线索未取得历史成分名单/公司原始确认，标为待核验。
- 常山北明：2024-04-29资产置换是拟议交易，不等于交易完成或历史概念成分确认。

## U14：历史行情与全市场快照
上交所官方历史数据产品说明提供Level-1历史快照、日K、分钟K，Level-2还提供逐笔成交/委托等；该服务需按官方渠道申请。深交所官网行情页面有分时、日线、周线、月线入口，但本轮没有验证批量下载接口、授权和完整历史文件。
个股日K可以支持价格位置/阶段高低点等研究；但不能替代当日全市场market_all、历史证券名单/状态及扫描排名。U28单股回放也不能代替U14全市场归档。
四个样本截面的全市场快照、原始K线文件、复权因子版本、采集回执均未在本轮取得，故不宣称已完成历史行情回放。

## 数据契约补充
U14历史行情归档至少保存：symbol、data_date、OHLCV、amount、adjustment_mode、adjustment_factor_version、security_status、source_available_at、collected_at、vendor、raw_hash。
U11历史题材证据至少保存：board_id、symbol、membership_valid_from/to、first_published_at、source_available_at、collected_at、source_url、raw_hash、credibility、verification_status。社媒线索还需原文快照和传播时间；无记录输出UNKNOWN。
所有历史来源均需区分source_available_at与collected_at；2026年收集的公开历史资料只能用于public-history reconstruction，不能证明系统当时已采集/消费。

## 结论与下一步
1. U11需要历史板块成分快照和舆情首次发布时间/原文归档；当前成分API不满足历史复原。
2. U14需要沪深全市场每日横截面、历史证券状态、原始K线/复权因子及原始哈希；交易所官方历史产品是可验证的正式数据路线，但需授权。
3. 在历史事实和消费receipt补齐前，不执行或宣称四票完整多单元盲测。
4. 不修改U11/U14生产策略、排序、参数或调度；只增加研究证据和数据源审计。
