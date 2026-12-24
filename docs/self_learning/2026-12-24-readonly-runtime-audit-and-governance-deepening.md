# 2026-12-24 运行缺口复核与治理深化执行记录

- 日期：2026-12-24（Asia/Shanghai）
- 初始审计来源：豆包 MainAgent；本轮执行与独立复核：GPT
- 主仓：liyinghui0002/xiaoyi-astock
- 关联：Issue #72（复查报告/P0-P1追踪）、#61（业务补强）、#68（轻量治理观测）
- 审计基准：main 7b2f7ab75f738eb579b4a881b3fdb80794db387e；runtime-data 30c2f307d2df48c1d25dedd763d3786508bf52a4
- 实施分支：gpt/p0-json-fetch-isolation-20261224

## 1. 任务目标与边界

将豆包复查中可独立实施的缺口转成可验证修复；保留小艺27个正式单元+U28研究单元的独立运行方式。协调层只负责登记、对账、提醒与证据回溯，不做中央门禁、中央评分或交易决策。U08私有持仓、Secret、生产通知和生产调度均不在本轮读写范围。

## 2. 复核方法与当前基线

重新读取main与runtime-data分支精确HEAD，并回读Issue #72/#61/#68、PR #62-#71、PROGRESS.md、ERRORS.md、AGENTS.md、core/httputil.py、core/sources.py、U01/U02/U03、ci/run_group.py及scheduled-run workflow。Actions历史run、PR HEAD测试和runtime-data生产回执分层记录；分支CI绿色不等于main已上线。

## 3. 问题与处置状态

### D1 / E-55：JSON解析异常未隔离（P0）

- 证据：U01/U02盘中、U03日频回执出现JSONDecodeError；主线fetch_json只直接调用json.loads，调用方捕获的是FetchError。
- 根因：空响应、HTML错误页、非法JSON未归一为FetchError，异常越过数据源适配层。
- 本轮候选修复：fetch_json对空正文、var包装异常、JSON解析异常统一抛FetchError；market_page/boards/tencent_minute增加顶层schema检查；新增tests/test_fetch_json_isolation.py覆盖7类正常/异常输入。
- 状态：已写入实施分支，尚待PR精确HEAD的Actions测试回执；未合并main，未生产验收。
- 预防：解析/格式异常统一在适配层归一；单元只处理FetchError并局部降级；诊断只保留有界摘要，不打印完整响应/请求头。

### D2：收盘后U22/U23/U26/U27链路缺少有效当日回执（P0）

- 证据：Issue #72记录2026-12-24无afterhours回执，输出停在2026-12-23；scheduled workflow已有15:10后watchdog cron每小时三次，catchup_plan已有afterhours窗口。
- 根因边界：不能简单断言“代码没有watchdog”；现存代码已有兑底逻辑。实际缺口是schedule事件本身可能被GitHub延迟/丢弃（E-54同类），且必须进一步验证afterhours组级有效性是否仅凭分组回执判定，而非逐单元有效当日输出。
- 状态：待独立处理；不通过未经授权的外部Webhook/Secret绕过GitHub调度限制。先检查最新Actions schedule事件、watchdog run/job日志及当日四单元输出日期，再设计可测的liveness判定。

### D3-D9：其余缺口及既有PR状态

- D3 U26案例跨workflow持久化：由#62先行，#65依赖#62；PR未合并，待runtime-data save/restore实证。
- D4 U13 VWAP极端偏离：#63有生产事实补强候选；当前main仍需将无效分母/单位不明/异常偏离标UNKNOWN并排除排序影响。独立修复待实施。
- D5依赖集成：#62→#65、#63→#64/#66、#70→#69；#71独立；#67隔离等待Owner明确授权。
- D6旧PR去重：先建立归并映射，不未经Review直接关闭旧PR。
- D7事实血缘与回执：#70候选先于#69消费；回执必须区分facts/events/outputs、freshness、coverage、错误分类与消费引用。
- D8 U28宽基观察：market_history有累积而broad_events/queue为0，当前先标warming_up/insufficient_history，不以零事件直接判失败。
- D9文档时区：当前代码统一Asia/Shanghai；本轮后续新增文档统一该口径，历史旧记录不追溯性改写。

### D2 / E-56：afterhours有效回执判定（P0，候选修复）

- 现有catchup_plan已有15:10–23:59 afterhours窗口，但旧逻辑对普通afterhours回执采用“存在即算完成”，不足以证明U22/U23/U26/U27当日输出有效。
- 新增_afterhours_observation_complete，要求normal模式、四个单元均success，并且各自latest.json的data_date/day与当日一致；watchdog补跑和afterhours直跑共用。
- 新增8项回归测试覆盖单元失败、陈旧输出、test模式、陈旧回执继续补跑、有效回执抑制重复补跑，以及U27简报文件缺失/路径穿越拒绝。U27的brief_file必须存在、非空且为仓库内相对路径。
- 当前仍为PR候选，精确HEAD Actions尚待回执；GitHub schedule事件本身可能丢失，未授权外部触发器，不擅改cron/Secret。

## 4. 治理深化路线（非中央业务门禁）

1. 调度清单：unit/group/cycle/cron/事实输入/输出/隐私标记/预期窗口可机器读取，并检查workflow与SCHEDULE_MAP漂移。
2. 回执liveness：计划窗口、最后有效回执、逾期、陈旧输出、partial/insufficient_data、单元级事实日期和补跑记录。
3. 事实血缘：fact_id/version、来源时间、采集时间、数据归属日、消费单元与派生指标质量标记。
4. 学习/变更/通知：案例成熟度、规则版本、错误复发、PR/HEAD/Run留痕；学习建议只进入候选，不能自动修改策略；通知accepted不等于delivered。

## 5. 防漂移规则

- 任务认领、开始、完成、CI通过、合并、部署、生产回执是不同状态，不得混用。
- 每项任务唯一scope；等待CI/Review时继续其他无依赖任务；预约下一回执点，不反复空转。
- 只在精确HEAD上认定CI有效；代码/测试变更后回读文件与SHA。
- 不把历史重建冒充当时采集；缺失数据保留UNKNOWN，不补0。
- 不访问U08私有持仓；不读取/写入Secret；不擅改生产cron、阈值或通知外发。
- PR #67的schedule/afterhours/contents:write拓扑变更须Owner明确批准；mergeable/CI绿色不等于授权。
- 所有治理输出只观测、协调、提示和追溯，不否决单元、不统一评分、不自动交易。

## 6. 验证记录

- 分支由main精确SHA 7b2f7ab75f738eb579b4a881b3fdb80794db387e创建。
- 新增7项回归测试；本地未运行。待PR创建后读取精确HEAD、Actions Run/Job和测试日志，再更新本节与PROGRESS/ERRORS。
- runtime-data仍以审计基准30c2f307d2df48c1d25dedd763d3786508bf52a4为本次只读对账点；未改运行数据。


## 8. PR #73最新精确HEAD回归验证

- 最新HEAD：5024ba85aba73036a6a915fe914b0ff3cdb6c98a。
- Actions Run 51577452616 / Job 159410886398：unit-tests SUCCESS；日志显示Ran 67 tests，OK。
- D1解析/schema 7项与D2 afterhours 8项均逐项ok；D2还验证U27简报文件缺失和路径穿越拒绝。
- PR仍Draft/Open，未合并main；未触发生产补跑。生产有效回执仍待合并后验收。


## 9. D1诊断信息补全与最终代码回执

- fetch()新增可选return_metadata=True，fetch_json可以记录响应Content-Type；普通fetch默认返回str，历史Replay路径不回源且保持兼容。
- JSON异常摘要包含Content-Type、响应长度、截断80字符预览和异常类型；不打印完整响应或请求头。
- 新增Content-Type回归测试；D1解析/schema测试共8项，D2 afterhours liveness测试共8项。
- 代码/测试精确HEAD：eb9f17c5bf8a817589cac127056afce2c6684fca；Actions Run 51577927235 / Job 159412476758 SUCCESS，68 tests OK。
- PR #73仍Open/Ready for review/未合并，生产回执待验收。


## 10. 最终状态复核
- 当前PR #73代码/测试HEAD `eb9f17c5bf8a817589cac127056afce2c6684fca`，Run `51577927235` / Job `159412476758` SUCCESS，68 tests OK；日志确认D1解析/Schema 8项、D2 afterhours 8项全部通过。
- PR最新分支HEAD `d0d4c85ef8c28168d5258f841f0a3a16e239590b`仅有PROGRESS/ERRORS/学习文档更新；PR Open/Ready for review、未合并。
- 生产schedule/afterhours回执与runtime-data输出仍待真实主线运行验收；未触发生产补跑、未修改cron/Secret/策略。


## 经验规则：定时workflow事件HEAD不等于实际checkout代码
- 必须同时读取workflow run的event head_sha、workflow文件中的checkout ref、job日志实际checkout SHA。
- 若workflow固定checkout另一个分支，必须比较该分支与当前main/目标PR的ahead/behind；不能用schedule run成功证明当前main/PR代码已验证。
- 旧分支隔离实盘测试只能作为该分支的诊断证据；生产验收必须核验实际checkout SHA、运行模式、生产状态库/共享输出是否写入及runtime-data后续回读。
- 本次Run 51586407187由main schedule触发，但实际checkout gpt/p0-fact-lineage-20261222 HEAD 3da7ff0232f31030d0d81514fb4f26e900fe0235，相对main 923 ahead/54 behind；已标记E-110，未擅自修改workflow。
