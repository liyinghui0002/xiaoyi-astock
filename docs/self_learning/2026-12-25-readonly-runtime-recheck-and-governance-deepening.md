# 2026-12-25 只读运行复核与治理深化学习记录

## 1. 任务与复核基线

- 目标：独立复核 Issue #74 的 D1–D9、N1–N6；继续豆包T1–T5交接；先认领、分线执行、回执后继续，不让单个CI/审批/市场时段等待冻结其他工作。
- 业务仓：liyinghui0002/xiaoyi-astock。
- 本轮main基线：d144bfd71369099460d3bd0bdf15070fc773aac2。
- Issue #74原复核基线：9e456c458e20e2417fabc6244d5cd32302fb9c8e；main仅前进2个提交，树SHA未变化，但Issue正文与PROGRESS仍须按当前main复核。
- 运行态边界：本轮未运行生产代码、未触发真实schedule/dispatch、未修改Secret/策略/阈值/通知/持仓；T1预约在2026-12-25 10:40 Asia/Taipei进行只读回读。

## 2. D1–D9现状复核

| 项目 | 当前判断 | 下一动作 |
|---|---|---|
| D1 坏JSON/空响应 | main的fetch_json异常归一化仍未闭合；不能把供应商坏响应穿透成单元失败 | 复核PR #73当前HEAD；统一空响应、HTML/JSONP、Unicode/JSON错误为FetchError；schema错误单独分类 |
| D2 afterhours完成验收 | 有当日输出刷新证据，但main catchup不能只按group曾执行判定完成 | 逐项核对U22/U23/U26/U27当日published_at/data_date；U27简报非空且路径安全；旧输出标stale_input |
| D3 U26案例跨workflow持久化 | main未闭合，cases.jsonl尚未证明跨workflow保存/恢复 | 先PR #62快照持久化，再处理依赖它的PR #65生命周期；做stage→restore→读回→幂等测试 |
| D4 U13 VWAP护栏 | main未闭合；异常单位/分母可能产生极端代理值 | 对单位、分母、价格范围、离群值做校验；不合格标UNKNOWN/proxy_outlier，不参与排序增强 |
| D5 在途PR闭环 | 多个PR处于Open/Draft，CI绿不等于main或生产闭合 | 逐个记录精确HEAD、父线、review、CI、main merge和生产receipt五态 |
| D6 重复/陈旧PR | PR #29旧反馈箱与PR #57 U26统一比较器路径/契约重叠且不兼容 | PR #29保留历史参考，不建立第二个生产池；其余按依赖图与路径重叠归并，未经授权不关闭 |
| D7 事实血缘 | main缺少完整fact身份与消费者引用 | 先建立fact_id/fact_version/source_timestamp/collected_at/data_date/quality；消费receipt记录consumed_fact_ids |
| D8 U28 broad_events=0 | 现有20日基线未成熟，当前归为warming_up/insufficient_history，不判失败 | 满20个有效交易日后仍为0，再检查阈值、数据覆盖和持久化 |
| D9 时区文档 | Asia/Taipei与Asia/Shanghai口径混用，低优先级 | 统一文档、日志和cron显示口径；存储仍保留带offset时间戳 |

以上状态以main源码/当前PR及已回读证据为准。没有在本轮重新运行的生产输出，继续标UNKNOWN/待验收，不把Issue旧证据冒充本轮运行。

## 3. N1–N6与根因

- N1 状态阶段混用：文档交付、分支候选、CI通过、生产回执、main合并被混写为“完成”。
- N2 简报陈旧输入：U27聚合时没有强制标注每个单元输入的published_at/data_date/fact_date。
- N3 回执保留不足：只保留当日CI回执，跨workflow事后审计容易丢失证据。
- N4 周五weekly窗口：U12/U24应按周五15:40窗口判断；窗口前不得判失败。
- N5 父子PR堆叠：PR #55/#56/#51依赖PR #42；PR #57依赖PR #39；合并前必须先追父线并审查路径重叠。
- N6 运行身份混淆：workflow head_sha、实际checkout SHA、业务代码SHA是不同证据层，不能互相替代。

共同根因：业务完成判断偏重“任务是否启动/状态是否success”，而不是“当日有效输出、事实版本、消费者实际使用、下游读回是否完成”；分支开发并行度高于main集成与生产回执闭环能力。

## 4. T2/T3并行续接回执

本轮在确认main相对旧merge-base只有两个无树变化提交后，对PR #42/#56/#55/#51逐条创建以PR旧HEAD为第一父、当前main为第二父的非强推同步提交；分支树内容保持不变，compare均0 behind。

- PR #42 HEAD 3fc383c562bbb8eaf1b3f91dfa294328e18f391f：Run 51700411455 / Job 159820183547，117 tests；U28研究Run 51700411483 / Job 159820183614，117 tests。
- PR #56 HEAD bddbca24b2628cb5535b9714595222e2b60adc47：Run 51700465513 / Job 159820365486，128 tests；专项Run 51700465516 / Job 159820366081，6/6。
- PR #55 HEAD fd47ea384dafae72609e900c3fffbb2c3f13c465：Run 51700485154 / Job 159820430224，118 tests。
- PR #51 HEAD b772c15c7faec0b272e48b68bd3193616bfade7e：Run 51700496759 / Job 159820468860，136 tests；provider probe skipped，不能记为供应商生产可用性验证。
- 这些PR仍Draft/Open/未合并；测试通过不等于main上线或生产验收。

## 5. T4多AI评审边界

- PR #54是目标协议和蓝图，不是已上线的外部AI执行器。
- PR #57 U26比较器精确HEAD 2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb，Run 51677131245 / Job 159743332717通过23项；严格比较依赖相同snapshot_id或fact_id集合，弱对齐不计胜负。
- PR #57仍依赖PR #39；PR #39相对main 87 ahead / 33 behind，mergeable=false；main与PR39重叠ERRORS.md、PROGRESS.md、README.md，且错误编号登记存在冲突，不能仅用双亲提交假装完成内容合并。
- PR #29旧反馈箱与PR #57共享代码/测试路径，契约不兼容且缺少覆盖写/并发锁回归；保留历史，不作为第二个生产池。
- 外部AI生产接入仍缺：服务端身份认证与ai_id绑定、shared_pool冻结只读ACL/API、隔离research runner、网络deny、跨Runner归档/读回。不得用mode=test代替research，不开放U08，不让外部AI直连供应商。

## 6. T5轻量中央协调

主舱PR #136评估文档当前候选HEAD e4f612e7716352d36961832e3105c9454456f4f2，compare 25 ahead / 0 behind，PR diff仅一份评估文档；PR仍Draft/Open，仅COMMENTED review。方向限定为只读状态对账、任务/分支幂等claim、共享资源写入串行化；不得增加中央评分、推荐、否决或全局业务门禁。

## 7. 新增执行规则

1. 先认领明确任务，再按依赖拆成独立工作流；认领账本与Issue回执双向写后回读。
2. 每个等待项必须有唯一依赖、owner、next_action、next_check_at和超期处理；等待某项CI/市场窗口/人工审查时，立即转向无依赖任务。
3. 每次续接先回读main、PR head、changed-files、merge-base、workflow run/job/log；旧聊天、旧Issue正文和旧SHA只作线索。
4. 非强推双亲同步前必须比较merge-base、main tree和PR tree。若main tree与merge-base tree相同，保留PR tree可安全同步；若main tree有变化，必须以main tree为base并显式重新应用PR独有路径、三方合并重叠文件，不能只把main设为第二父而沿用旧PR tree。
5. 任何同步后回读compare和changed-files；若主线文档/账本意外出现在PR diff，立即停止，重建正确树并验证唯一目标路径。
6. 任何CI绿灯仅证明对应精确SHA/测试范围；生产schedule、数据新鲜度、跨workflow恢复、通知送达分别需要独立receipt。
7. 不因一个阻塞扩大全局暂停；不为追求完成率越过PR依赖、权限、安全和用户审批边界。

## 8. 下一检查点

- T1：2026-12-25 10:40 Asia/Taipei，回读10:25 U28 schedule、watchdog、当日facts和SQLite/restore。
- PR #39：对ERRORS/PROGRESS/README做内容级三方合并与E编号冲突检查；其他无依赖工作继续。
- PR #73：复核坏JSON/afterhours修复当前HEAD与精确测试。
- PR #62：复核U26 cases.jsonl快照持久化的stage/restore路径。
- 所有外部AI、通知和生产写权限保持关闭，直到各自独立审批与端到端验收完成。
