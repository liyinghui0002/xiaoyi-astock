# 2026-12-26 Issue #141全框架排查后的整合复核与修复续接

## 复核基准与边界

- 仓库：`liyinghui0002/xiaoyi-astock`
- main基准：`60fad9ab91aa405b1891e1dc9e2535cefdc8caed`
- Issue：[#141](https://github.com/liyinghui0002/xiaoyi-astock/issues/141)
- runtime-data基准：`4cd9959`（引用Issue #141中记录；本次未重新读取runtime-data分支）
- 复核时间：2026-12-26，Asia/Shanghai
- 本次实际回读：`AGENTS.md`、`PROGRESS.md`、`ERRORS.md`、`docs/blueprint.md`、`docs/cross-repository-architecture.md`、`docs/deployment.md`、既有并行工作台账、Issue #141及关键PR元数据/评论/patch。
- 本次不改生产代码、不合并PR、不触发Actions或生产任务，不修改cron、Secret、Runner权限、策略阈值、通知或U08私有数据。

## 蓝图与当前架构判定

保留单元独立判断、单元失败隔离、共享事实池契约、U08私有隔离、只提示不下单。闭市test允许运行，日历unknown不升级为全局休市门禁。G1/G2已在main的只读观测基础上继续演进；G3/G4仍按只读血缘、新鲜度、案例成熟度、变更与outbox视图推进。治理观察失败不得阻断业务单元。

Issue #141指出的关键缺口仍按其依赖图处理：U13盘后独立资金历史（#128→#130）、watchdog最新attempt/重复回执语义（#125）、回执写入血缘（#139）、G3/G4消费视图（#123）、U26生命周期与下游消费（#137→#140）、日历脚本入口（#121）。U24/U25/U28样本不足的pending/insufficient/warming是保护状态，不是故障。

## 当前PR回读快照

以下是本次GitHub元数据回读时的HEAD，不表示合并或生产上线：

| PR | HEAD | 当前base | 状态/依赖 |
|---|---|---|---|
| #121 | `cc6b877a8c52e36e863a47bbe6a1df835609d588` | main | Open；独立入口修复 |
| #123 | `d3d36621df2dd67f6270981da15f6464d290ec00` | main | Open；消费#139字段，需后续刷新 |
| #125 | `74832ff9a43b824354de6e7f0867f6456ec9ef3c` | main | Open；先完成安全复核/修复 |
| #128 | `e14fc65801978b442c6c03e671993ade6e46d147` | main | Open；先于#130 |
| #130 | `197c27731386a1586d14e1fd81daa2379db39c5f` | main | Open；共享U13主文件，等待#128 |
| #137 | `b35e592c875ff56a9388cd9289083d537afd8904` | main | Open/Draft |
| #139 | `757d9d65915dabce74f7d8e858c1cdf405af4032` | main | Open；等待#125整合 |
| #140 | `f625f3306275772e4f1b50140bc804eee502224e` | #137分支 | Open/Draft；等待#137 |

## 本轮独立审查结果

### PR #121

- 代码范围仅为`ci/watch_market_calendar.py`导入路径初始化和直接入口测试。
- ROOT_DIR从脚本路径推导，并在导入core前加入sys.path；测试用runpy模拟直接执行，网络异常被隔离。
- 已向PR提交GPT审查COMMENT，未发现该补丁范围内阻断问题。
- 历史精确HEAD CI回执：Run `51856085673`、`51856734799`，各244 tests / OK。PR仍未合并；合并后仍需自然schedule验证公告源。

### PR #125

- watchdog最新attempt、afterhours重复回执拒绝、U14来源时间校验、POOL_TEST callee边界的总体方向符合Issue #141。
- 发现新增`ci/restore_market_universe.py`存在路径逃逸风险：第116行直接把runtime-data事实中的`data_date`拼接为目标目录。绝对路径或`../`可使目标逃出POOL_TEST。
- 已向PR提交GPT审查COMMENT及行内意见。要求先校验真实规范日期（`date.fromisoformat(raw).isoformat() == raw`），并断言最终resolved destination位于resolved POOL_TEST之下；补绝对路径、路径穿越、非法日期负例，确认任何测试池外/生产路径都未创建或修改。
- 在该缺口修复并对最终HEAD重测前，不应将#125视为审查完成。未请求或执行合并。

## 整合依赖与写入锁

1. #121独立Review/决策；合并后自然schedule回读真实公告源。
2. #128先审查并确定整合；随后刷新#130到最新main、解决共享`units/u13_fund_flow.py`冲突、最终HEAD重测。
3. #125先完成安全问题修复和Review；随后刷新#139到最新main，解决共享`ci/run_group.py`变更并重测。
4. #139整合后刷新#123，核对G3/G4消费字段及严格新鲜度语义。
5. #137先独立审查/决策；#140保持stacked，待#137基线变化后刷新与复测。
6. 无硬依赖任务可并行做只读审查；同一共享文件与PROGRESS/ERRORS/蓝图/测试workflow写入必须串行。

## 防复发规则

- 动手前回读蓝图、进度、错误档案、跨仓库架构、部署说明和当前并行台账。
- 先回读开放PR、分支HEAD、base SHA、文件清单、评论、精确CI回执；先找已有成果，不重复造轮子。
- 一个共享文件同一时段只允许一个主写入分支；下游PR必须刷新上游整合后的main。
- 代码完成、精确HEAD CI、main合并、自然schedule、生产数据真实性、生产验收分别记录。
- 不以旧HEAD CI、workflow active、PR可合并或人工dispatch替代最新代码和自然生产回执。
- 测试/闭市运行不得依赖真实市场烟测；live smoke只在POOL_TEST，不成为普通开发前置。
- U08私有数据始终排除；通知保持default-off；未经Owner明确批准不改cron/Secret/Runner权限/真实外发。
- 修复验收条件满足后关闭对应待办；未满足时记录具体缺口和下一回读点，不因等待阻塞其他独立任务。

## 当前未完成项

- [ ] #125修复data_date路径逃逸并补负例，最终HEAD CI回读。
- [ ] #121按Owner流程完成PR决策；合并后等待自然schedule。
- [ ] #128→#130串行整合与最终HEAD复测。
- [ ] #125→#139→#123串行整合与最终HEAD复测。
- [ ] #137→#140串行整合与最终HEAD复测。
- [ ] 对照Issue #141逐项同步PROGRESS/ERRORS/蓝图和runtime-data自然回执；不把候选状态写成已完成。

## 2026-12-26｜PR #125 POOL_TEST路径逃逸缺口修复（候选分支回执）

- 独立审查发现runtime-data事实中的`data_date`未校验即用于目标路径拼接，可能通过绝对路径或`../`逃逸POOL_TEST。
- PR #125候选分支已修复：日期必须是规范有效YYYY-MM-DD；写入前及建目录后均解析最终destination并验证位于resolved POOL_TEST根目录内；symlink逃逸拒绝。
- 新增回归覆盖绝对路径、`../../../`、非法日期和POOL_TEST内部symlink指向外部目录；断言测试池外与生产池不被写入。
- 最终候选HEAD `eb6d68bd2726b00ad4703119cead32eab36164f7`；PR Run `51912261426` / Job `160500036528` SUCCESS，270 tests / OK；push Run `51912256089`亦SUCCESS。
- **状态分层**：候选分支沙箱CI通过；PR仍Open、未合并；生产/真实行情未验证。该修复不改变生产cron、权限、Secret、策略、通知或U08边界。待PR合并进入main后，再将该工程缺陷按规则登记E编号并做自然环境回读。

