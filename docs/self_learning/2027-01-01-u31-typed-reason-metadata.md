> 历史学习记录：可选 reason_type/reason_id 已进入当前U31整合候选。字段只表示上游自报的类型/引用，不证明跨单元语义互补、事实关联、来源独立性或raw-source真实性。当前实现与验收状态以最新主线蓝图及PR #566为准。

# U31类型化理由元数据接入记录（2027-01-01）

## 目标
让上游单元可以可选发布理由类型和稳定理由ID，为后续理由互补分析提供结构化输入；不要求所有单元都改造，不让元数据缺失阻塞基础两单元共振。

## 实现
- `core/pool.py`公共item allowlist增加`reason_type`和`reason_id`，仍通过现有安全净化器处理；未知/private字段不开放。
- `ci/u31_resonance_evidence_matrix.py`只接受非空reason_type≤64字符、reason_id≤128字符，分别标记provided/not_provided/invalid。
- `core/u31_reason_fusion.py`按显式reason_type统计类型组与类型多样性；不设固定枚举、不自动认定互补。
- 单元没有提供字段时，基础票数、单元触发数和U31候选状态不变。

## 设计边界
- reason_type是上游单元自定义类型；相同字符串不保证跨单元语义相同。
- 不同类型只说明显式分类多样性，不能证明互补。
- reason_id只是来源单元引用，不等于跨单元事实ID或raw-source lineage。
- 语义相似、互补、冲突、事实关联、来源独立性继续UNKNOWN，等后续可信证据契约。

## 验收
- PR #548代码/测试HEAD：`67d89152ec61b977bdf1151ca622d6d53d57744a`。
- U28 Run`53104237066` / Job`164443716789` SUCCESS，3202 tests OK；manifest 29 units、0 errors、2 warnings。
- Freshness因base落后main 4个提交失败；比较差异仅运行锁快照`reports/notifications/outbox/.worker.lock`。未修改锁、未强推。
- PR #548 Draft/Open；未合并、未部署、未生产启用。
