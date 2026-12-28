# 旧分支与旧文档防误引用、50天隔离治理

日期：2026-12-28
规则：DOCUMENT_AUTHORITY_AND_FRESHNESS_001 / STALE_BRANCH_QUARANTINE_001

## 根因

旧PR、分支和文档在内容被替代后仍长期保留；部分PROGRESS/指纹/学习文档继续使用“当前/最新”措辞，且缺少统一的文档权威索引和自动隔离生命周期。接手时如果只看旧分支说明、旧HEAD测试或旧快照，容易把历史事实误判为当前状态，并重复实现已完成工作。

## 本轮逐项核实

- PR #32：关闭未合并。其独有的U03/U13/U16/U19回执、U10/U11覆盖缺口和量价交叉核验已迁入main案例档案；旧分支中龙虎榜期间口径和涨幅日期错误由main版本纠正。
- PR #226：关闭未合并。其安全文档已进入main，客户端通道经验在main中被扩展，后续微信设备实收证据已补入。
- PR #229：关闭未合并。其代码/测试与main相同，文档/进度/指纹状态由PR #232和PR #231的main内容替代。
- PR #231、#232、#233、#234：已合并，分支内容已在main；#233/#234的主线状态与指纹Blob绑定记录也已被后续main提交替代。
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
3. .github/workflows/branch-quarantine-retention.yml每天执行一次只读`--audit`；只对显式allowlist运行，audit job只有`contents: read`。
4. ref变更仅在workflow_dispatch且用户显式设置`confirm_ref_deletions=true`时执行；CLI还要求`--confirm-ref-deletions`。先创建并回读archive ref，再移除原分支；50天后还需另一次显式确认，才可删除archive ref。
5. 新增正反回归测试，并把规则接入AGENTS、启动自检和preflight。ChatGPT平台没有on-message自动Hook；每次对话仍须主动读取当前main和GitHub实时状态。

## 当前未验证

- PR #235候选最新HEAD `f1ebeb70ee5210975f0e63d89731c4ea0bc0b190`已通过642 tests / OK；workflow尚未进入main，尚无真实schedule自然运行回执。
- GitHub Actions token能否在该仓库当前策略下创建/删除非保护分支，只有用户明确dispatch确认后才会尝试；若失败则保留archive并标记权限阻塞，不绕过保护。
- 50天自然观察期尚未开始。不得提前声称任何候选分支已隔离或删除。
