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



## 2026-12-25跨workflow恢复回归补充

- 新增端到端隔离测试：snapshot._stage将U26生产cases.jsonl写入临时runtime-data分支；在全新工作目录中执行snapshot.restore后，同一case内容恢复成功。
- 同一测试确认test/cases.jsonl和U08私有持仓目录不进入快照/恢复结果。
- Run `51710692340` / Job `159853895106` SUCCESS，61 tests OK，精确HEAD `8ccad20236950c916a5a47eded2502a11a50ebf5`。
- 此为临时Git仓库的保存/恢复测试，不等于真实runtime-data分支已有生产cases.jsonl，也不等于下一次生产workflow已读回；仍需自然workflow receipt验收。



## 2026-12-25生产cases.jsonl物化与测试隔离补充

- U26 normal模式现在即使没有新案例也会创建 `cases.jsonl`（可为空），保证snapshot allowlist有确定文件入口。
- test/replay模式改用 `cases.test.jsonl`，与生产案例文件隔离；snapshot白名单仅含生产cases.jsonl，不会将测试案例保存到runtime-data。
- PR77最新HEAD `de07c10dbdc2c383ae06f480295e3ef20762b045`，Run `51712033161` / Job `159858218475` SUCCESS，65 tests OK。
- 真实runtime-data的生产cases.jsonl与下一workflow恢复仍待自然运行回执，不能以临时Git测试替代生产验收。


## 空cases.jsonl快照回归

- 0字节生产cases.jsonl也会被snapshot._stage纳入runtime-data快照；test-mode cases.test.jsonl仍排除。
- Run `51712289999` / Job `159859057159` SUCCESS，66 tests OK，HEAD `72784b681bfaaee22eec4aa390c25faadf2422e5`。
