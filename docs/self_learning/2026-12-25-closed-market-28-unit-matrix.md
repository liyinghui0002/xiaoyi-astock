# 28单元闭市/缺数据静态复核矩阵（2026-12-25）

## 审计边界
- 基于main与PR #97所审计的registry、`ci/run_group.py`和27个公开Unit实现逐文件读取；U08只核对registry/Runner排除名单，不读取其私有代码状态库、持仓、配置或任何私有数据。
- 28个registry条目中，U01–U27为正式单元，U28为独立研究单元；公共Runner `GROUPS[all]`包含27个公开单元并排除U08。
- 所有公开单元`expected_phases=None`，即UnitBase没有全局时段门禁；U17在自身业务函数中保留竞价窗口判断。此处是静态代码审查，不冒充27单元真实行情/闭市动态运行验收。

## 单元级数据依赖与缺失处理
| 单元 | 主要公共事实/输入 | 缺失或闭市时的本地处理 | 是否全局阻塞 |
|---|---|---|---|
| U01 龙头 | market_all | 缺事实/无主线候选返回insufficient_data | 否 |
| U02 补涨龙 | market_all | 缺事实/无主线候选返回insufficient_data | 否 |
| U03 老龙头 | market_all | 缺事实返回insufficient_data | 否 |
| U04 潜伏 | market_all | 缺事实返回insufficient_data | 否 |
| U05 生态 | market_all | 缺事实返回insufficient_data | 否 |
| U06 妖股雷达 | market_all | 缺事实返回insufficient_data | 否 |
| U07 遗漏/曲线美 | market_all | 缺事实返回insufficient_data | 否 |
| U08 持仓T | 私有持仓与私有状态 | 公共CI/Runner永久排除；本次不读取私有内容 | 不进入公共Runner |
| U09 候选T | market_all、分钟/窗口代理 | 缺事实insufficient_data；无候选skipped；窗口证据局部缺失按coverage报告 | 否 |
| U10 公告/公司事件 | market_all作关注证券回退；公告源 | 无公告源/结果返回partial或空摘要，不拦截其他单元 | 否 |
| U11 题材舆情 | market_all、boards_concept/industry | 无可用板块返回insufficient_data | 否 |
| U12 风险档案 | market_all | 缺事实返回insufficient_data | 否 |
| U13 资金行为 | market_all、供应商资金/分钟/历史窗口 | 缺当前事实insufficient_data；窗口/供应商不完整返回partial或明确skipped | 否 |
| U14 公共行情 | 外部行情源（事实生产者） | 无证券列表insufficient_data；源时间缺失/板块指数部分失败返回partial | 否 |
| U15 全球回顾 | 外盘指数/公开资讯源 | 拉取失败partial；无指数insufficient_data | 否 |
| U16 盘前预热 | market_all | 缺事实insufficient_data；无候选skipped | 否 |
| U17 集合竞价 | 竞价实时行情 | 非竞价窗口局部skipped；源失败partial；不把日线开盘价伪装成竞价盘口 | 否 |
| U18 盘中扫描 | market_all、K线/快照 | 缺事实insufficient_data；无关注证券skipped | 否 |
| U19 二次复核 | market_all、boards_concept | 缺事实insufficient_data；无目标skipped | 否 |
| U20 午后观察 | market_all、历史/快照 | 缺事实insufficient_data；无关注证券skipped | 否 |
| U21 尾盘观察 | market_all | 缺事实insufficient_data；无关注证券skipped | 否 |
| U22 收盘归档 | 当日共享事实索引 | 无事实索引insufficient_data | 否 |
| U23 每日复盘 | 各单元shared_pool公开输出 | 读取不到输出时按本地coverage/输出规则处理；不强制其他单元成功 | 否 |
| U24 周评估 | 已有推荐/结果历史 | 无pick历史skipped | 否 |
| U25 月评估 | 月度历史/版本记录 | 无历史skipped | 否 |
| U26 自我学习 | 策略单元公开输出历史、cases.jsonl | 无新案例skipped；案例文件与test/production隔离 | 否 |
| U27 展示简报 | 各单元公开输出 | 无输出skipped；不因缺某一输出使单元全局停机 | 否 |
| U28 低位预布局 | market_all、来源时间、快照/K线 | 缺事实insufficient_data；快照时间/数据不合格局部partial或warming_up | 否 |

## 分组入口
- premarket：U15/U16。
- auction：U14/U17。
- intraday：U14/U01/U02/U06/U09/U11/U13/U18/U19/U20。
- daily：U03/U04/U05/U07/U10。
- close：U14/U21。
- afterhours：U14/U22/U23/U26/U27。
- weekly：U12/U24；monthly：U25；prelayout：U28。
- all：按现有组去重后覆盖全部公开单元；U08由`PRIVATE_NEVER_CI`排除。PR #96候选进一步要求`--group all`只能在mode=test运行。

## 已确认的架构结论
1. mode、trade_day、phase、freshness是不同维度；不能合成一个实时行情总门禁。
2. 缺失market_all时，依赖它的单元在自己的analyze入口返回insufficient_data；其他不依赖它的单元仍可启动。
3. U22/U23/U26/U27有各自输入与本地输出契约；U17的竞价skip是合理的单元业务边界，不是全局启动拒绝。
4. `run_group.run_units`逐个构造/运行/关闭单元并捕获外围异常；单元失败回执不阻断同组后续单元。
5. U08不在公共Runner、公共快照或本次动态测试范围内；不能把“排除”误写成“已运行测试通过”。

## 仍待动态验证
- 闭市、周末、法定节假日：normal/test × group/all × 缺失/陈旧/部分market_all的回归组合。
- 27个公开单元实际闭市mode=test全量运行回执，逐单元核对success/partial/insufficient_data/skipped及数据日期；PR #96的全量烟测入口修复已过145项单测，但尚未执行真实全量烟测。
- 自然schedule与watchdog是否持续触发、afterhours U14 partial时的重试次数/退避策略、U26正式案例下一workflow恢复后的去重行为。

## 验证边界
本文件记录的是逐文件静态审计与现有代码分支行为，不代表闭市全量27单元动态测试已通过，也不代表生产实时行情/资金源质量达标。
