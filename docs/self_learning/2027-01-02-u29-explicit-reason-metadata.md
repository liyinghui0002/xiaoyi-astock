# U29 风险观察理由元数据（2027-01-02）

## 单元自有类型

U29是`risk_only`单元，只汇总U10公告、U12风险画像和U13资金公开摘要，按同事实日期来源数决定watch/pending观察优先级。它不做财务造假或违法认定，不否决其他单元。

公开watch/pending观察项新增：
- `reason_type=cross_unit_early_risk_observation`
- `reason_id=u29.cross_unit_early_risk_observation.v1`

该类型表示跨单元早期风险线索聚合，不代表任何具体风险类别已核实，也不是策略支持票或反对票。其`risk_only`身份保持不变。

## 不变边界

- 不改来源集合、同日/过期分类、来源计数、watch/pending分箱或排序。
- 不读取其他单元私有库，不引入新的数据源。
- 不把风险线索表述为欺诈/违法认定，不将reason_id当作事实ID或raw-source lineage。
- U31只读消费，不能把U29升级为推荐投票单元。

## 验证

新增watch/pending两项隔离测试，检查元数据与原观察分箱。CI通过不等于生产输出已刷新；合并后须自然运行并重审U31矩阵中的risk_only处理。
