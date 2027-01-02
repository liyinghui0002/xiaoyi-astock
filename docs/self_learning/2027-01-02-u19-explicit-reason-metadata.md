# U19 二次复核理由元数据（2027-01-02）

## 单元自有理由类型

U19是verification_only复核单元，不替代原单元决策。它独立检查订阅候选的分时结构、量价一致性、板块呼应、资金态度和板块资金呼应。

仅对明确达到U19自身确认阈值的公开`confirmed`票新增：
- `reason_type=independent_second_opinion_review`
- `reason_id=u19.independent_second_opinion_review.v1`
- 同时保留原有资金态度标签；不新增reason文本，以免改变U19 confirmed票的既有正式资格。

## 对“存疑”状态的保守处理

当前`doubted`公开箱只收录verdict=`存疑`，并非明确的`不看好`结论。U31矩阵将`doubted`作为负向票箱处理，因此本试点**不**给doubted票添加reason_type，避免把“存疑”误标为明确反对理由。后续若要表达反对意见，应先单独审查并修正票箱/stance语义契约，不能用元数据掩盖该差异。

## 不变边界

- 不修改U19评分、确认/存疑阈值、目标数量、分时逻辑或资金态度逻辑。
- 不修改被复核单元的任何票箱或结论。
- reason_id是U19规则引用，不是事实ID或raw-source lineage。
- U31只读消费，不将U19复核升级为上游控制门禁。

## 验证

新增公开confirmed映射隔离测试，并验证元数据不会单独提升正式票资格；精确HEAD U28 CI通过仅证明测试回归。合并后需自然运行并核对confirmed输出与U31矩阵新快照。
