# 旧分支与旧文档防误引用、50天隔离治理

日期：2026-12-28
规则：DOCUMENT_AUTHORITY_AND_FRESHNESS_001 / STALE_BRANCH_QUARANTINE_001

## 根因

旧PR、分支和文档在内容被替代后仍长期保留；部分PROGRESS/指纹/学习文档继续使用“当前/最新”措辞，且缺少统一的文档权威索引和明确的候选生命周期。接手时如果只看旧分支说明、旧HEAD测试或旧快照，容易把历史事实误判为当前状态，并重复实现已完成工作。

## 本轮逐项核实

- PR #32：关闭未合并。其独有的U03/U13/U16/U19回执、U10/U11覆盖缺口和量价交叉核验已迁入main案例档案；旧分支中龙虎榜期间口径和涨幅日期错误由main版本纠正。
- PR #226：关闭未合并。其安全文档已进入main，客户端通道经验在main中被扩展，后续微信设备实收证据已补入。
- PR #229：关闭未合并。其代码/测试与main相同，文档/进度/指纹状态由PR #232和PR #231的main内容替代。
- PR #227、#231、#232、#233、#234、#235：已合并，分支内容已在main；PR #235候选head `c4655ca50c74ff0622f834b1e822b64db45969c3`由merge commit `99167eb96140a00debf073be47c0bdcbddfbc9f0`纳入main，protected=false、无开放PR依赖，已补入manifest第9条；PR #227分支head `a44d7e5d3b7bfaa25f3a24177eb3c4f63f2a7bd0`由merge commit `37b1e37e3ce923c9e43a1cdb21beef26f8497c3f`纳入main，protected=false、无开放PR依赖，已补入manifest第8条。#233/#234的主线状态与指纹Blob绑定记录也已被后续main提交替代。
- 以上七条分支仅登记为隔离候选；原分支ref尚未删除，隔离流程须等治理PR合并并由自然schedule执行。

## 不得误删的保留样本

- PR #24/#25：含main尚未完全替代的日历、官方资讯、数据源目录和运行语义代码。
- PR #39/#54/#57/#29：含U26多AI反馈/比较/共享摄取的独有实现、测试和蓝图；main当前未包含完整实现。
- PR #38：含PIT回测、七股多单元回放与证据时间完整性研究代码，不能按陈旧分支处理。
- PR #111：15:45 afterhours watchdog fallback在当前main工作流和SCHEDULE_MAP中尚未发现对应实现。
- PR #145/#146：Qlib与BaoStock数据源资格验证，仍有独立研究价值。

## 防复发机制

1. docs/DOCUMENT_AUTHORITY_INDEX.md规定当前main、实时PR/compare、业务蓝图、注册表、工作流、错误档案和历史案例的权威来源。
2. docs/branch-quarantine-manifest.json是唯一自动处置allowlist；每条记录必须含精确SHA、PR状态、内容迁移证明、依赖检查和被替代位置。
3. .github/workflows/branch-quarantine-retention.yml只在既有Freshness workflow成功push/schedule后由`workflow_run`触发，也可手动dispatch；只对显式allowlist运行，权限为contents/pull-requests/actions read。
4. 当前自动化没有ref写权限、apply job或新增cron。实际创建archive、移除原分支、启动50天保留期及期满删除均未启用；必须另行获得Owner明确授权并单独审查部署。
5. 新增正反回归测试，并把规则接入AGENTS、启动自检和preflight。ChatGPT平台没有on-message自动Hook；每次对话仍须主动读取当前main和GitHub实时状态。

## 当前未验证

- PR #235最终HEAD `c4655ca50c74ff0622f834b1e822b64db45969c3`已通过642 tests / OK并合入main。合并后main-push Freshness Run `52195105070`成功触发workflow_run `52195145901` / Job `161403763950` SUCCESS；8条候选均`would_create_archive` / `eligible`，未修改ref。PR事件对应的workflow_run `52195117594`被Skipped属预期。PR #236已合并main `9f62c9e13e50a8e88d9867a907d044610861acb8`，Freshness main-push Run `52195694308`成功触发branch audit Run `52195741780` / Job `161405654848` SUCCESS；9条候选全部`would_create_archive` / `eligible`，未改动任何ref。
- 当前没有任何自动或手动ref变更入口；未创建archive、未删除原分支。未来如需启用写操作，必须另行授权、单独审查和精确测试。
- 50天自然观察期尚未开始。不得提前声称任何候选分支已隔离或删除。
