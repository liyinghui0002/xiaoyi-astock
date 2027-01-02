# U09 非持仓日内做T理由元数据（2027-01-02）

## 单元自有理由类型

U09从订阅单元公开候选与用户指定对象中选取非持仓标的，结合当日涨幅、振幅、成交额、换手及分时高低点/VWAP，评估是否适合继续观察其日内做T结构。

公开recommend/candidate摘要仅新增：
- `reason_type=nonholding_intraday_t_adaptability`
- `reason_id=u09.nonholding_intraday_t_adaptability.v1`

此类型描述U09自己的非持仓日内做T适配研究；不表示持仓状态、买入意图或自动交易指令，也不替代T+1与隔夜风险提示。摘要不新增reason文本，以保持原有正式票资格边界。

## 不变边界

- 不修改订阅范围、候选来源、预筛、评分、阈值、排序或数量上限。
- 不读取或修改U08私有持仓，不向其他单元写回。
- 不把分时均价/量价代理当成真实主力资金，不把reason_id当作事实ID或raw-source lineage。
- U31只读消费；不因类型出现而自动形成跨单元互补关系。

## 验证

新增recommend/candidate两项隔离测试，核验理由字段与原分数。CI通过不代表生产输出已刷新；合并后须自然运行并重跑U31覆盖审计。
