# U13 多周期资金窗口理由元数据（2027-01-02）

## 单元自有类型

U13负责资金行为与3/5/10/20日资金窗口评估，并把成交额、换手、分时VWAP、供应商资金历史、跨源符号校验和板块联动作为不同证据层展示。

公开`active`摘要新增：
- `reason_type=multi_horizon_fund_flow_window_assessment`
- `reason_id=u13.multi_horizon_fund_flow_window_assessment.v1`
- 保留U13已有reason文本与各窗口原始状态。

该类型只表示“资金窗口评估”这一研究职责，不代表净流入、资金认可、窗口完整、单位可信或成交额分母可用。active摘要仍不增加reason文本，因此不会单靠元数据把原先不合格的active行升级为正式票。

## 数据可信边界

- 3/5/10/20日窗口仍逐窗口保留complete/missing_days/insufficient_data/unit_unverified等状态。
- 成交额分母未获得可信单位证据时，`net_pct_of_turnover`继续UNKNOWN。
- 来源日期不等于来源完整时间戳；新浪榜单/分钟VWAP等代理不得替代资金净额账本。
- reason_type不提升事实质量、不填补缺日、不把供应商估算包装成真实主力账户行为。

## 不变边界

- 本次仅给公开active摘要增加reason/reason_type/reason_id映射；不改资金采集目标、轮转游标、fetch预算、窗口算法、评分、阈值或排序。
- U31只读消费，不回写U13、不把U13当作自动推荐门禁。

## 验证

新增2项公开映射测试，检查不完整窗口仍保持UNKNOWN。与同分支的优先目标轮转修复共同接受精确HEAD U28 CI；合并后仍需自然运行和新runtime-data覆盖审计。
