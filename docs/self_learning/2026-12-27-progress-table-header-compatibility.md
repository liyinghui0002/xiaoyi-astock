# PROGRESS 表头兼容性回归（2026-12-27）

## 根因
为在既有U01–U29唯一进度表中增加“逻辑责任域”列，表头从五列变为六列。只读治理清单 ci/governance_manifest.py 原先固定读取每行第二列作为 unit_id，没有按表头名称定位字段，因而把“策略与机会发现”等责任域误读为unit_id，造成29单元状态映射出现大量误报warning（CI显示0 errors、27 warnings）。

## 修复
- 保留原有PROGRESS主表，不回退责任域列，不另建第二张表。
- 新增 _progress_unit_rows，先按表头名称定位 unit_id 列；支持旧版无表头片段和新版带逻辑责任域列。
- 增加回归测试，使用六列样例验证U01/U08/U26/U28映射无alias或coverage warning。
- 该修复只影响只读治理观测，不改变单元注册、业务评分、调度、门禁或运行行为。

## 证据与预防
- 触发回执：Run 52077756691 / Job 161026995891；全套582 tests / OK，但治理manifest报0 errors / 27 warnings。
- 预防原则：对维护中的Markdown状态表，解析字段必须按命名表头定位，不依赖固定列序；新增/调整表列时同步保留解析回归测试。
- 最终验收以本修复PR的精确HEAD CI和治理manifest回执为准。
