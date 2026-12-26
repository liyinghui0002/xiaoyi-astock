# AI 接手与贡献规则（先读）

> **最高优先级提醒：`xiaoyi-astock` 是小艺选股业务主仓，不因其为公开仓库就自动成为全系统公共控制仓。先核实控制/workflow仓、源码仓、实际Runner、状态/结果位置和当前额度，再行动。**

## 每次接手先读

1. `PROGRESS.md`：确认当前进度、未完成项和最近运行状态。
2. `ERRORS.md`：复用已知故障根因、避坑规则和成功处理办法。
3. `docs/blueprint.md`：遵守小艺原有业务方向与单元设计。
4. `docs/cross-repository-architecture.md`：确认跨仓库职责、阶段性额度安排及执行边界。
5. `docs/deployment.md`：确认本仓库现有 Actions、Runner、调度和 runtime-data 中转方式。

## 动手前必须确认

- 业务源码仓、workflow/控制仓、实际执行环境、状态/数据/结果位置分别是什么。
- 当前额度和权限是否支持计划中的路径；不得凭仓库名称、公开/私有属性或 Secret“存在”状态推断。
- 本次改动是否会影响小艺现有 workflow、cron、Runner、runtime-data、单元独立性、U08隐私边界或业务策略。

## 不得误操作

- 私仓额度限制是阶段性安排；额度或权限变化后重新评估，不得写成永久禁止私仓执行。
- 不得把小艺业务主仓直接等同于全系统公共控制仓，也不得把 workflow 所在仓库直接等同于实际 Runner。
- 不为跨仓库架构说明而迁移、重建或改造小艺现有正常运行机制；不另起炉灶、不新增全局门禁或中央业务接管。
- 未经明确授权，不修改生产 workflow、cron、Runner权限、Secret、策略阈值或运行数据；绝不读取、输出或索取密钥明文。
- 变更保持最小化；完成后回读文件、核对提交和受影响验证回执，并同步更新 `PROGRESS.md`。

**证据不足时标记待核实并继续核查，不猜测仓库职责；一个局部问题不得阻塞其他独立工作。**


## 闭市与测试模式规则（2026-12-26）
- `mode=test`：周末/节假日允许启动，不要求实时真实行情，不要求 `--force`；使用隔离测试状态/数据池，明确标注历史、缓存或模拟数据。
- `mode=normal`：闭市保持生产保护；禁止用 `--force`绕过。测试模式不得回写生产runtime-data或生产主报告。
- 不要把“真实生产数据验收”设为测试、修复、回放或独立开发的启动门槛；真实数据质量只影响相应生产结论，不阻断无依赖任务。


## 闭市测试与afterhours质量规则（2026-12-26）
- 闭市/节假日 `mode=test`直接允许启动，不要求实时行情或force；使用隔离测试状态/数据池，历史/缓存/模拟数据按实际来源标注。
- `mode=normal`闭市继续保护；normal+force拒绝；test dispatch不得回写生产runtime-data或生产主报告。
- UnitBase仅接受normal/test，未知mode在创建单元目录、SQLite、lock前拒绝。
- Afterhours交付完成与来源质量分开：当日可用market_all及同日receipt-bound输出仍是完成条件；partial/stale/unknown可带明确警告完成，不因来源不完美无限补跑；缺当日market_all、输出缺失/错日、run_id不一致或质量结构异常仍不能完成。
- 不以真实生产回执作为闭市test、回放、修复或独立开发的启动门槛。


## 统一时间入口与三方面独立决策（2026-12-26）
- 统一时间事实入口为 `core.clock.market_context()`，时区固定 `Asia/Shanghai`；`core.calendar`提供年度日历、临时覆盖和交易时段事实。不得在其他模块另写周末/节假日判定口径。
- 通知、运行/测试、市场日历监测是三个独立消费方：共用时间事实，不共享业务开关，不互相阻断。
- 非交易时间不发送盘中行情通知；通知单元独立调用 `is_market_notification_window()`。当前main的U27只生成简报、不主动外发；未合并的通知候选不得视为已启用。
- 闭市仍允许代码开发、隔离测试、历史/缓存/模拟数据回放；不得要求真实实时行情作为测试启动条件。
- U15周末外部市场快照使用独立 `global_collect` 组，保存于U15自己的生产状态库，并在下一交易日盘前输出给U27展示；它只代表当前已实现的海外指数快照，不得冒充完整全球新闻情报。
- U15离市快照仅在日历明确返回休市时保存；日历状态未知不得伪装成休市。历史快照只在采集日之后的第一个A股交易日展示，不在后续交易日重复推送；历史留存不因展示而删除。
- `market-calendar-watch` 独立轮询交易所公告列表，新增公告只记为待复核候选；不得自动写入交易日历/override，不发送通知，也不成为其他单元的启动门槛。
- 不新增中央业务门禁。已明确的休市日仍保持现有交易组normal保护；日历状态unknown不作为全局闭市事实，不得因此锁住所有单元，交由各单元按自身数据与时段职责处理。U15的global_collect独立运行。test闭市放行规则不变。


## 断点续接与多线任务认领规则（2026-12-26补充）

- 接手大任务时，先读取PROGRESS、ERRORS、业务蓝图、跨仓库架构、部署说明、Issue/PR/Actions和已登记成功/失败案例；先对账再认领，不重复造轮。
- 将任务按责任域/仓库/文件/运行环境拆分；每项明确唯一owner、唯一写入scope、依赖、验收标准和证据回执。动手前检查所有开放PR、分支HEAD、最近提交和正式claim ledger，避免多个窗口重复认领或共享文件冲突。
- 多窗口发现同一任务时，只保留一个主写入分支；其他分支只读审查或标记duplicate。共享文件（如run_group、测试workflow、PROGRESS/ERRORS/README）按依赖顺序串行整合，不并行覆盖。
- 只有硬依赖任务等待；等待时登记下一检查时间/预约回执，并继续其他无依赖任务。不得因一个CI、平台、单元或Agent等待而让总进度停摆。
- 单任务失败只隔离该任务；修复失败后分析根因、尝试备用路线，其他独立线继续。
- 回执分层：静态审查、代码修改、精确HEAD CI、单元动态运行、自然schedule、生产数据真实性、生产验收不得混写。
- 同步文档时保留历史记录，不覆盖原始回执；每次更新后回读文件内容与SHA。未实际收到其他Agent accepted/started回执，不得宣称对方已接单；静态claim/Issue评论不等于Agent心跳。
- 不因推进速度越权修改生产workflow/cron、Runner权限、Secret、外部触发器、通知或交易策略；U08私有数据保持排除。未获授权的生产调度变更先保留候选，不合并、不启用。


## CI回执保留必须尊重日历状态（2026-12-26）

- 14交易日回执保留窗口必须逐日调用calendar.status()，尊重force_open/force_closed override；不得只用静态list_trading_days忽略override。
- 任一日期状态unknown、年度日历缺失、或工作日休市未由workday_closed/override解释时，回退30自然日，不得提前剪枝。
- test/replay、symlink、越界路径和U08私有数据不进入runtime-data。

## 通知静默窗口执行细则（2026-12-26）
- 当前main的U27只生成简报，不主动外发；任何未来通知worker/provider实现都必须先保持default-off。
- 真正外发前，worker和每个QQ SMTP/PushPlus/公众号provider入口都必须复核`core.clock.is_market_notification_window()`；非交易日、盘前、午休、盘后、日历unknown或时间接口异常均静默。
- worker运行期间若窗口关闭，当前消息必须退回queued、不写失败attempt、不切换fallback；不能在15:00后继续发送下一条。
- U27简报生成/数据采集/测试与通知发送分离；静默窗口不能阻断简报或其他单元运行。
- 任何真实通知schedule、Secret、仓库变量、收件范围或外部触发器均须Owner单独批准；default-off不等于已获准合并生产cron。


## 公共CI回执持久化安全规则（2026-12-26）

- runtime-data为公开持久化边界；CI回执必须先按字段白名单净化，再写入快照。禁止原样复制error/cleanup_error正文、URL query/token、绝对路径、任意嵌套payload或U08 receipt。
- 仅保留watchdog和审计需要的状态、时间、组/单元/run_id、coverage、consumed_fact_ids、error_present/type/frame等字段。
- scheduled-run artifact只上传净化后的治理摘要，不上传raw ci_*.json；治理观察步骤必须continue-on-error。
- G2跨日账本必须消费滚动14交易日窗口；历史run_id未知时写UNKNOWN，不得用当前workflow id填充历史记录。

## Watchdog验收与可选全单元烟测（2026-12-26候选）
- watchdog不能仅凭某组存在一份workflow回执就认定该组完成；按该组预期公开单元核对success/partial/skipped终态回执，缺失/failed/partial可在原补跑窗口内best-effort重试，不构成其他单元启动门禁。
- daily/prelayout需要当日市场事实且无可信U14同日来源时间回执时，watchdog先尽力运行U14，再继续所有独立消费者；U14失败不得阻断后续单元。
- U15若下个交易日已读到有效`offhours_context`，即使当日指数/RSS暂时为空，也必须按已有情报返回`partial`终态，不得标`insufficient_data`造成重复补跑；历史回放中的RSS必须通过ReplayContext时间戳fixture，禁止live网络或晚于as_of的来源。
- `--group all`仅允许`mode=test`，必须在创建状态目录前拒绝normal；U08永远排除公共Runner。
- 可选真实行情全公开单元烟测只在test模式、POOL_TEST和隔离工作区运行；只恢复已验证market_all事实，不恢复生产SQLite/共享业务输出，不含U08。该烟测失败/缺真实数据不得阻断普通闭市测试、代码开发或其他单元。
- `ci.restore_market_universe.restore_market_universe()`必须在函数内部强制目标等于独立`POOL_TEST`，并确认`POOL_TEST`解析后不等于生产`POOL`；不得仅依赖调用方传入POOL_TEST或CLI默认值。显式传入生产池、其他路径或配置别名必须在任何网络/写盘前拒绝，并有负例测试。
- Watchdog必须以每个分组的**最新一次尝试**判定完成；后续不完整/失败回执必须覆盖较早的成功回执，不能让旧green掩盖后续部分写入。组内重复unit_id回执一律判不完整；partial/skipped仍按既定终态口径处理，质量warning不升级为全局门禁。
- `core.clock.is_market_notification_window()`目前只是时间查询接口；main的U27只生成简报，没有通知sender/worker和provider调用方，因此该接口当前无生产调用点属于`NOT_CONNECTED_BY_DESIGN`，不得声称通知链已接通。未来任何sender必须在每次provider发送前调用该接口；非交易日、盘前、午休、盘后、日历unknown或时间接口异常一律静默；default-off和Owner授权边界继续有效。
- 不新增/调整生产cron；15:45 afterhours触发点未获单独批准不得合并。

## 已有定时workflow的checkout ref保护（2026-12-26）
- 对已有schedule的workflow，修改checkout ref本身就是执行代码版本/生产行为变更，即使cron、permissions、Secret均未改变。
- 不得把固定隔离测试分支改成GitHub workflow ref或main，除非Owner明确批准该执行上下文切换。
- 这类workflow变更必须与普通代码/单测PR拆分；普通代码PR不得顺带切换其checkout ref。
- 任何live-market smoke保持可选，不作为普通CI、开发、修复、闭市测试或单元运行前置。

- PR分支刷新/改名后必须同步核对CI workflow的push.branches allowlist与实际head.ref一致；pull_request能触发不代表push触发路径也正确。

- Watchdog复用U14同日market_all回执前必须完整解析source_timestamp、核对来源日期和当前北京时间，拒绝格式损坏/未来时间；不得仅凭日期字符串前缀判定fresh。
