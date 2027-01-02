# U02 补涨龙理由元数据试点（2027-01-02）

## 单元自有理由类型

U02独立从主线板块成员中寻找涨幅尚未充分表现、可能出现梯队扩散的补涨/替补机会。其判断依赖同日主线板块、成员关系、龙头引用、个股涨幅/成交额/换手与K线结构。

公开recommend/candidate摘要仅新增：
- `reason_type=mainline_member_laggard_candidate`
- `reason_id=u02.mainline_member_laggard_candidate.v1`

U02的类型独立于U01的`mainline_leader_evidence`；二者同属主线相关并不自动证明互补、因果或同源/异源。公开摘要不新增reason文本，避免改变原有正式票资格。

## 不变边界

- 不修改原有补涨预筛、评分、阈值、排序、分箱和数量上限。
- 不改变缺失主线/成员映射时的观察回退路径。
- reason_id是U02规则引用，不是事实ID或原始来源lineage。
- U31只读消费，不向U02回写；未知语义仍保持UNKNOWN。

## 验证

新增recommend/candidate隔离测试，核验元数据和原分数。CI通过不等于生产数据已更新；合并后需要自然运行和新runtime-data覆盖审计。
