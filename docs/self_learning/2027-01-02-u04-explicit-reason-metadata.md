# U04 潜伏机会理由元数据（2027-01-02）

## 单元自有理由类型

U04独立寻找尚未明显启动、具备低位箱体和波动收敛特征的早期机会。当前评分使用20日振幅、波动率、5/20日量比、换手、均线结构和20日收益；催化明确标为待验证。

公开recommend/candidate摘要仅新增：
- `reason_type=low_position_volatility_contraction`
- `reason_id=u04.low_position_volatility_contraction.v1`

此类型不把低位本身当作买入理由，也不把待验证催化提升为事实；摘要不新增reason文本，保持原有正式票资格边界。

## 不变边界

- 不修改原预筛、评分、阈值、排序、分箱、数量上限、K线来源或观察回退。
- 不引入新闻/政策推断，不将reason_id当作事实ID或raw-source lineage。
- U31只读消费，不回写U04，不改变U04独立策略资格。

## 验证

新增recommend/candidate两项隔离测试，检查理由字段与原分数不变。CI通过不代表生产输出已刷新；合并后须自然运行并重审U31覆盖审计。
