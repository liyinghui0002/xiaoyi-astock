# U26正式案例跨workflow持久化修复

日期：2026-12-24  
分析人：GPT MainAgent  
基准main：7b2f7ab75f738eb579b4a881b3fdb80794db387e  
关联：Issue #61 / PR #62 / PR #65  
故障：E-106

## 根因
U26将正式案例追加写入 data/units/u26_learning/cases.jsonl，但生产快照 ci/snapshot.py 只复制各单元 state.sqlite 与 config.json。Actions临时运行环境结束后，正式案例JSONL未进入runtime-data，下一次workflow无法保证恢复同一案例。

## 最小修复
- 仅给u26_learning增加cases.jsonl文件白名单。
- 不递归复制test/cases.jsonl。
- 继续整体排除u08_position_t私有目录。
- 保持既有restore/save快照机制，不改U26业务逻辑、评分、策略、调度和通知。
- 为快照代码与测试路径增加现有pre-layout CI过滤。

## 回归验证
- 隔离测试验证U26正式案例被stage、test案例不stage、U08目录不stage、其他单元状态库照常stage。
- 原代码/测试HEAD 10db473e535816ef71a481b9f67df8122eba1619：Run 51561503718 / Job 159357613285，53 tests SUCCESS。
- 同步当前main后的代码HEAD d80fa4634137d05e0d17d3f457d61f96b2ab0a08：Run 51579264133 / Job 159416941862，53 tests SUCCESS。
- 文档同步HEAD b08ceff04879680e0a85993a03f5415cfea8048b：Run 51579473764 / Job 159417650459，53 tests SUCCESS；日志确认新增U26快照隔离测试通过。
- 本文档不把CI通过等同生产持久化完成。

## 生产验收标准
1. 正式U26运行产生cases.jsonl。
2. snapshot save后runtime-data出现data/units/u26_learning/cases.jsonl。
3. 下一次workflow restore后读取到同一case key/revision。
4. 验证过程中不得手工写入runtime-data；U08私有持仓始终排除。

## 防漂移规则
新增任何单元生产侧状态文件，必须同时检查snapshot allowlist、测试/私有数据排除、save/restore两端及跨workflow真实回读。只验证单次文件存在不构成持久化闭环。


## PR #65同步最新U26案例持久化父线回执（2026-12-24）
- #65双父提交 `53d57edb5712078c839195be1b6561302414cdd5`已纳入#62最新文档HEAD `da7ed943c51d362e225178e5ea2a0ce89e85dc39`。
- 精确同步HEAD Run `51585106119` / Job `159436471196` SUCCESS，60 tests OK。
- 仍需真实U26案例写入runtime-data，并由下一workflow恢复同一case key/revision，才算生产闭环；不得手工写runtime-data。
