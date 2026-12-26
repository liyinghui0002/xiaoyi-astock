# G3公共事实身份与消费回执：最小实现复盘

日期：2026-12-24（北京时间）  
关联认领：小艺选股 Issue #68；父线 #61  
实现分支：`gpt/g3-fact-lineage-minimal-20261224`  
基线：main `76e69a40d9d3224a066ff68ab57cfed49f5ae602`

## 1. 为什么做

Issue #68的复核确认：公共facts已有kind/data_date/collected_at/source_timestamp/quality，但没有稳定的事实身份和内容版本；UnitBase回执也没有记录本轮实际消费的事实。旧PR #31包含可复用实现，但它相对当前main严重分叉（ahead 923 / behind 39，约115个变更文件），同时混入调度顺序、单元业务和workflow改动，不能整条合并。

## 2. 本次只抽取最小契约

- `fact_id`：逻辑身份，由kind、data_date、quality.source生成；同一逻辑事实在同一日期/来源下保持ID。
- `fact_version`：对完整事实记录做规范化JSON和SHA-256，反映具体内容版本。payload变化时版本变化。
- `track_consumed()`：基于contextvars，在当前单元分析上下文中收集事实引用，按fact_id+fact_version去重。
- `read_fact()`：普通文件读取和ReplayContext读取都补齐身份并记录消费；legacy文件只在内存补充，不回写历史快照。
- `UnitBase.run()`：只包围analyze过程，消费引用进入unit receipt；异常路径也保留已经读取的事实引用。
- `ci.run_group.run_units()`：把consumed_facts透传到公开组回执。
- 回执只存ID、版本、类别、日期、时间戳、来源和质量状态，不复制事实payload。

## 3. 复用旧PR #31时发现的边界

旧PR #31可借鉴fact identity与消费追踪，但其差异范围远大于G3：修改了GROUPS顺序、watchdog运行逻辑、多个单元、数据源、多个workflow和大量文档。不能整PR cherry-pick或合并。

移植时必须保留当前main已有的ReplayContext：
- 继续调用`active_replay().read_fact(kind, date)`；
- ReplayContext激活范围不变；
- 事实消费收集嵌套在ReplayContext激活上下文内部；
- 不允许普通文件读取绕过as-of注入数据。

身份与版本也必须分开：逻辑ID稳定，内容版本可变；不能把一次采集时间当作永恒逻辑身份。当前最小实现将source作为身份分区，版本指纹包含事实完整内容（包括采集时间和payload）。

## 4. 测试与待验证

新增本地单测：
1. 相同逻辑身份保持fact_id，payload变化更新fact_version；
2. 同一轮重复读取只记录一次消费引用，且不含payload；
3. legacy facts读取时可补身份，磁盘原文件不被改写；
4. ReplayContext读取也被追踪；
5. UnitBase把消费引用写入单元回执；
6. run_group把消费引用透传到组回执。

当前仅完成分支写入和文件回读；GitHub Actions尚待该PR触发并通过。即使CI通过，也不代表main已合入或生产所有单元已实际生成消费回执。

## 5. 安全与架构边界

- 不改策略、评分、选股/做T结论。
- 不改GROUPS、SCHEDULE_MAP、cron、watchdog顺序。
- 不改真实通知或Secret。
- 不读写U08私有持仓。
- 不回写旧事实，不将历史重建标记为当时已消费。
- 单元消费引用是观察证据，不是中央门禁；缺少引用只能标UNKNOWN，不阻止无依赖单元运行。

## 6. 后续并行路线

- 本PR：完成CI、审查失败路径、核对生产回执字段长度和序列化。
- PR #69：保持只读治理摘要，等待Review；不要因它等待而暂停G3。
- U03：单独补脱敏异常定位信息和测试，不能用猜测修复JSONDecodeError。
- #62/#63：分别继续父线审查；#64/#66等待#63，#65等待#62；#67与旧#59继续去重。

## 7. 本次形成的可执行规则

1. 每次读取事实都必须能回答“读到哪一版”，不只记录kind/date。
2. 逻辑身份和内容版本分开；版本变化不伪造为新来源。
3. 消费追踪只围绕真实读取行为，按上下文隔离，失败时保留已读引用。
4. ReplayContext读取必须经过同一消费追踪层，且不能突破as-of边界。
5. legacy读取兼容补充元数据，但不批量改写历史文件。
6. 回执只保留元数据引用，不复制payload或私有状态。
7. 分支测试通过、合并main、生产实际运行、跨workflow恢复是四个独立验收状态。


## 8. 同步的生产失败观察与异常帧可见性
- 另行读取main上的最近schedule回执：Run `51547929347`中U14/U13成功、U01/U02失败（JSONDecodeError）；Run `51549712541`中U03失败（同类JSONDecodeError）；较早Run `51527598398`中U03成功。workflow级success不代表所有单元成功；三个失败单元不能仅凭相同异常摘要就断言同一根因。
- 为避免下一次失败仍丢失定位信息，UnitBase新增脱敏`error_type`和`error_frame`（仓库相对path/function/line），run_group回执只透传这两个字段，不透传完整traceback。
- 该诊断代码仅在PR #70分支，当前尚未合并main；U01/U02/U03根因仍UNKNOWN，未声称修复。
- 新增`tests/test_unit_error_frame.py`与run_group透传测试，CI待最新HEAD回执。


## 9. 当前精确HEAD与父线同步（2026-12-24 17:37）
- PR #70当前HEAD `8cbb83f1729ed5bf6b37f982af2e185dbf2765b5`的Run `51556746538` / Job `159341721744`确认60/60 SUCCESS，已转Ready for review。该回执覆盖新增fact identity、ReplayContext consumption、UnitBase/run_group回执及脱敏error_frame测试。
- PR #69当前HEAD `7fd82a41e3748ba02a2573023d2bb15a460eb741`的Run `51555637731`确认56/56 SUCCESS。
- PR #62转Ready，HEAD `7db01d0` 53/53；PR #63转Ready，HEAD `10c745d` 70/70。#64/#66仍依赖#63，#65依赖#62，#67独立且与#59去重。Ready不等于批准或合并。
- main schedule观察：U14/U13曾成功，U01/U02在Run `51547929347`失败；U03在Run `51549712541`失败但较早Run `51527598398`成功。均为JSONDecodeError摘要，根因未知。PR #70只补安全error_frame，未声称生产修复。
- 所有状态仍区分CI、Review、merge、生产运行、跨workflow恢复；未自动合并或改生产配置。


## 9. JSONDecodeError异常帧必须定位仓库调用点

### 发现
只保留traceback最后一帧对JSONDecodeError不够：异常最终在Python标准库`json.decoder.raw_decode`抛出，公开回执只会留下`decoder.py`，看不到小艺代码中哪个provider/facts调用触发了解析。

### 修复与验证
- 从异常traceback尾部向前扫描，选择最深的仓库内frame（repo相对路径、函数、行号）；如果整条traceback都不在仓库内，才回退到外部basename。
- 测试改为真实执行`json.loads("{")`，验证error_type为JSONDecodeError且error_frame指向仓库内调用函数，而不是stdlib decoder。
- PR #70精确HEAD `8f2c4635497f2dc2aefa2434d850f375c0cf8264` Run `51559512109` / Job `159350968351`：60 tests SUCCESS。

### 可执行规则
1. 异常栈定位不应机械保存最后一帧；先过滤到仓库内调用点，避免stdlib/第三方库抹掉业务根因。
2. 诊断字段只保留相对路径、函数、行号和异常类型，不输出绝对路径、请求头、凭据或原始payload。
3. 测试必须用真实JSON解析异常验证，而不是只用自定义ValueError替代。
4. 新诊断字段合并main并在生产新回执中出现之前，历史故障根因仍标UNKNOWN。



## 10. 追平当前main后的精确HEAD复验（2026-12-24）
- 为避免只保留旧PR树覆盖主线文档，先读取main与PR #70完整Git tree；对`PROGRESS.md`和`docs/blueprint.md`做内容合并，其余PR改动文件按PR tree逐项叠加到当前main tree。
- 双父同步commit：`65f7a18b992bb0d3f500ba4d26eeb145eddb21c9`；父提交分别为旧PR HEAD `a417741bc687865faa901f9d4ae57829a51bbe94`与main `7b2f7ab75f738eb579b4a881b3fdb80794db387e`。
- Git compare确认main为祖先（ahead 24 / behind 0）；Actions Run `51583188884` / Job `159430060992`对精确HEAD执行60项测试，日志为`Ran 60 tests`、`OK`。
- 经验：文档路径重叠时不能直接选PR版本或main版本；应以当前main tree为底，逐路径叠加代码改动，对共享文档做内容级合并，并用双父commit保留历史关系。
- 状态边界：PR仍Open、未合并、无独立Review；CI通过不等于生产验证。U01/U02/U03历史JSONDecodeError仍UNKNOWN，待修复进入main后取得新生产回执。
