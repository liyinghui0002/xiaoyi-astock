> **状态更新（2026-12-23）**：Quark公开分享页仍未取得Parquet文件；但本文中关于qlib_data“未下载”的初审状态已被后续验证覆盖：Actions Run 51161591065已下载并SHA256核验883MB Qlib archive。QTrade 2022—2026年度分片也已通过SHA256SUMS复算。请以最新U14数据源审计及U28回放报告为准。

# U14公开Quark分享入口与数据文件可获取性复核（2026-12-23）

## 新确认：a-stock-quark公开分享入口

- 数据门户：https://insogao.github.io/a-stock-quark/en/datasets/index.html
- AI agent说明：https://insogao.github.io/a-stock-quark/en/ai-agents.html
- 公开分享页：https://pan.quark.cn/s/363de4ac7e04?pwd=D7f8
- 网站声明免费、无需注册，数据版本v2.20261221.170352，覆盖至2026-12-18；全市场沪深北A股含退市，5,957只证券。
- 日线文件按年保存：stock/1d/2024.parquet，1,313,795行、23.1MB，覆盖2024-01-02至2024-12-31。全量日线16文件、14,405,427行、254MB。
- 日线字段：ts, symbol, open, high, low, close, volume, amount；原始未复权价，volume为股、amount为人民币元；日线ts为该交易日00:00 UTC毫秒时间戳。
- 参考表包括证券主表、交易日历、涨跌停、ST区间、停牌、股本/市值、申万行业、筹码分布、解禁和股东增减持。ST区间表字段含ann_date、start/end及边界不确定天数；申万行业表含in_date/out_date。动态概念成分仍不在其范围内。
- 发布者声称每个文件有SHA256/行数/日期范围，并声称110只股票独立tick抽样日线OHLC和换手100%吻合、分钟收盘99.97%吻合。以上为发布者声明，本项目尚未独立复算。

## 获取路线边界

- 网站主页和数据页称公开分享免费、无需注册；分享链接可直接从页面打开。
- 但AI agent操作说明明确要求官方Quark Drive skill登录并由用户扫码，再调用同步脚本；脚本支持按路径前缀下载并在本地按manifest复核SHA256。
- 本轮已尝试网页打开分享链接及容器下载，均未取得文件；当前会话无Quark连接器/CLI，容器网络也无法解析GitHub主机。故状态是“公开分享入口已找到、文件未下载”，不是ACCESS_AUTHORIZED或BINARY_DOWNLOADED。

## 推荐的最小获取范围

先取2024年日线23.1MB做样本；通过哈希、schema、四股覆盖和双源对账后，再分批取2023、2025、2026年日线（合计约93MB），用于四个as-of案例的一年期价格/量能结构和全市场横截面研究。参考表按需选择，不下载41.48GB全量分钟包。

后续优先参考表：证券主表、交易日历、ST区间、涨跌停、每日股本市值、历史行业、筹码分布。筹码分布虽列有2018-2026覆盖，但字段口径、可得时间、历史是否修订必须下载后核验；无可靠时间字段的筹码值不得进入历史决策输入。

## qlib_data文件声明哈希补充

Hugging Face joshuaxql/qlib_data文件页现可见：
- cn_data.zip约883MB，页面声明SHA256：50d6fbb35634eb858f0e665e4811cbcbdcaccfba1d1e0084e8b7227deae17757。
- manifest.json约12.9MB，页面声明SHA256：ec3c450ce17555a89cb657d3b80c5af12e196a75430864917b2cc63ae6965eba。

本环境直接下载两者仍失败，未对本地文件复算哈希。声明SHA只作为后续下载验收基准，不代表HASH_VERIFIED。

## 明确未完成

没有下载Quark Parquet；qlib_data cn_data.zip已在Actions Run 51161591065下载并SHA256核验，QTrade 2022—2026分片也已完成manifest哈希验证和四股双源对账。仍未取得小艺当时逐条collected_at/consumption receipt，故不能证明历史系统消费。
