# 2026-12-23 六条并行迭代工作台

状态依据：本文件建立在小艺 gpt/multi-ai-shared-ingestion-20261223 分支；不代表PR已合并main或生产能力已上线。

## 总原则
- 六条工作线同时推进：A U27交付、B U14数据、C U26学习、D U28预布局、E U13/U11证据、F轻量中央运行协调。
- 先保护main生产运行。每条线使用独立变更批次；只有共享文件/父分支/真实数据依赖需要串行。
- 中央层只做时钟、采集、回执、审计、补跑、隔离、恢复；不统一选股、不投票、不否决、不覆盖单元结论。
- U08真实持仓与私有状态不出公共Runner；外部AI只读授权公共facts；不写生产状态。
- 文档、配置、代码、CI、生产运行、微信API接受、手机实际送达分别验收。

## A｜U27用户交付
现状：main U27只生成Markdown简报；afterhours 15:10调度；盘中没有U27汇总/微信发送。已有PR #8仅是SMTP邮件适配器Draft。
行动：复用既有PushPlus/Server酱通道配置所在的授权Runner；将盘中brief与收盘brief分开；outbox幂等键包含trade_date、brief_kind、snapshot_id、recipient/channel；记录queued/sent/accepted/failed/unknown，重试退避且不重复发送。
验收：先测试模式和假发送器；真实外发需在已有授权通道上做单次明确测试；API accepted不得写成手机已送达。

## B｜U14公共事实
现状：2026-12-23 main schedule run 51236032767 / watchdog 11:16:37，U14采集5583只、56页、0页失败、0对账差并发布facts；source_timestamp仍missing。
行动：优先复用PR #31的fact_id/fact_version/消费receipt与PR #51 U14生产者增强；增加source_available_at/collected_at/as_of/snapshot_id/coverage并追踪每个消费单元实际读到的fact版本。
验收：多源时间语义分开、缺失如实标记；消费receipt与运行回执关联；不能用采集时间冒充源时间。

## C｜U26 A股学习
现状：multi_ai_selection_pool结构化追加账本已存在；自动AI运行、同as_of比较、OutcomeLabel联动、样本外追踪未接通。
行动：先实现逐unit比较和差异案例，再做能力画像与实验提案；PIT回测复用PR #38，不另造回测引擎。整合时必须保留main/PR #42现有精确推荐日forward_window、pending案例重验与原case key；合入PR #38 OutcomeLabel前先做身份映射，叠加PR #39 AI收件箱而不是用任一分支的U26Learning整文件覆盖另一分支；正式策略变更保留单元独立复核、回滚。
验收：同unit_id、同snapshot_id/as_of、同事实可用范围；保留所有原始意见和分歧；不投票、不自动覆盖。

## D｜U28早期发现
现状：11:16 watchdog回执写入5582条全市场快照，但U28的fact_date为2026-12-22；U14当日5583只行情采集在U28之后才执行。baseline_ready_count=0、broad_path_status=warming_up，不能把快照写入量当成当日有效发现。
行动：积累连续交易日同时间槽快照；验证Top80外独立发现、异常队列、缺失/过期/乱序数据、回放可复现性。
验收：快照数量不等于发现质量；报告覆盖、候选、提前量、误报、后续OutcomeLabel；禁止未来数据。

## E｜U13/U11证据增强
现状：U13本轮25条观察但缺主力净流/龙虎榜证据；U11覆盖221板块但社媒/传闻源未接入。
行动：复用PR #51 U13/U14父线和provider审计；补来源质量、数据口径、来源退役标记、题材传播证据。
验收：供应商估算资金、代理字段、未核验舆情分层标记；不伪装为交易所真实资金或已核验事实。

## F｜轻量中央运行协调
现状：main已有分组cron/watchdog；生产Run 51236032767证实多组补跑顺序使U28/日频消费者先于U14生产者；PR #52改进终态回执仍Draft，PR #56修复watchdog依赖顺序并已118/118测试通过，仍Draft。
行动：复用PR #52；按组/单元输出started/finished/status、fact refs、数据日期、失败原因、重试次数、通知状态；建立非阻塞运行健康视图。
验收：partial/failed/not_implemented/无receipt不可误判为完成；一个单元失败不阻断其他单元；不引入业务总控门禁。

## 当前PR依赖（不得重复造轮子）
- PR #8：SMTP邮件适配器，非微信推送。
- PR #31：fact身份/消费回执。
- PR #51：U13/U14生产者增强，依赖PR #42。
- PR #52：watchdog终态回执，依赖PR #42。
- PR #55：research模式fail-closed，依赖PR #42；外部AI研究沙箱仍未完成。
- PR #38/#39/#54：PIT、总体蓝图、多AI统一采集均为Draft。


## E-104｜watchdog数据生产者/消费者顺序（2026-12-23）
生产Run 51236032767的真实日志证明：catchup_plan为premarket/daily/prelayout/intraday，组展开后U28先读取12月22日facts，U14随后才采集12月23日5583只行情；U03/U04/U05/U07/U10与U16也存在先消费旧快照的可能。PR #56新增watchdog_unit_order，U14优先、U28在生产者后、U16预热延后到策略输出后；失败仍逐单元隔离、不设中央成功门禁。Actions Run 51240029378 / Job 158273946420，118/118测试SUCCESS。PR #56仍Draft、未合并main。


## 2026-12-23 最新CI与PR冲突回查

### 已通过的隔离代码批次
- U26 PR #57：head a0f07f89ba2360f1240bc75ad61e312df2e283bd；Run 51240703110 SUCCESS。6个新比较测试与7个旧AI反馈回归测试通过。
- U27 PR #58：head 03ce41b5f774f5ba81526242fc7b384a019b030；Run 51241275678 SUCCESS，10项通知/简报测试通过；U28预布局专项Run 51241275667 SUCCESS。
- U27 secrets probe：PUSHPLUS_TOKEN、PUSHPLUSTOKEN、SERVERCHAN_SENDKEY均为空。未发送真实微信测试消息；真实发送需在xiaoyi仓库配置其中一个Actions secret。

### PR冲突矩阵
- PR31（base旧main d73a7afa）与PR42有33个文件重叠、与PR51有7个、与PR52有3个、与PR55有3个；是宽分支，不是可直接合并的窄事实血缘补丁。
- PR42（base当前main fe87b9c）是PR51/52/55的共同父线；这三条先在PR42父线上协调。
- PR31事实身份与消费追踪可抽取最小子集，但其UnitBase版本没有PR38 replay_context接口；必须与PIT及PR55 research隔离进行三方兼容审查。
- PR38与PR39有7个文件重叠，PR54/PR57基于PR39；U27 PR58独立基于main，并与PR31 U27展示文件重叠。
- 不合并Draft，不把PR31全量叠到PR42，不重复造fact_id/consumer receipt。
