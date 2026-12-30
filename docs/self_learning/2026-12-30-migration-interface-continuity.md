# MIGRATION_INTERFACE_CONTINUITY_001｜迁移前全接口盘点、迁移影响评估与迁移后恢复闭环

**状态**：已合并 main；规则ID `MIGRATION_INTERFACE_CONTINUITY_001` 与独立迁移CLI已进入主线。当前仍须在迁移工单/Runbook中人工触发，平台自动Hook尚未实现。  
**适用范围**：小艺Work/Agent/Runner/云主机/容器/账号/仓库/工作区/模型或工具运行环境迁移、重建、升级、切换、恢复；包括实例重建和凭据/连接器授权上下文迁移。  
**目的**：避免“代码和文档迁过去了，但cron、脚本、凭据元数据、API授权、状态存储、通知链路或运行回执没有迁过去”。

## 1. 永久规则

任何迁移必须按 **迁移前盘点 → 影响评估 → 有控制切换 → 迁移后逐接口核验 → 差异修复 → 回读与复验** 执行。不得先迁移、后猜测丢了什么。

- 迁移前必须保存源环境接口基线和证据；关键接口未核实，不开始切换。
- 迁移前要列出迁移范围、依赖关系、数据/权限边界、不可迁移项、维护窗口、回滚点、负责人和验收条件。
- 迁移后逐项对比源基线与目标环境；每个变化必须有影响分析、修复/批准变更/回滚决定和证据。
- 未恢复的关键接口标记BLOCKED，不得用“服务进程启动成功”“仓库已clone”“CI绿色”替代接口可用或业务送达。
- 任何Secret、PAT、AppSecret、密码、私钥只核对名称、存在性、权限scope、到期/轮换状态；绝不读取、复制到报告、输出、提交或要求用户发到聊天。
- 生产cron、Runner权限、Secret、外部触发器、通知收件人、业务阈值及U08私有数据仍遵守各自授权边界；本规则不是扩大授权。
- 不新增第二套调度器或中央业务门禁；本规则只约束迁移操作及其验收。

## 2. 迁移接口盘点范围（12类）

唯一结构化清单：`ci/migration_interface_contract.json`。任何项目可按实际环境把某接口标为 `not_applicable`，但必须写明原因和证据，不能漏项。

| 接口类别 | 迁移前检查 | 迁移后检查 |
|---|---|---|
| 仓库与分支 | 控制仓/业务仓、HEAD、分支、权限、PR依赖 | checkout SHA、分支保护、读写权限、差异/遗漏 |
| Workflow与CI | YAML、触发事件、权限、并发、变量名、步骤 | 实际触发、Job steps、权限、artifact、精确HEAD |
| 外部调度器 | cron job、表达式、时区、状态、下一次触发 | job仍存在/启用、表达式一致、自然tick回执 |
| 宿主与Runner | OS/架构、运行时、工作目录、脚本、文件权限 | 环境版本、可执行性、路径、进程与权限 |
| 凭据元数据 | Secret名称、存在性、scope、到期状态 | 名称/授权仍可用；只做安全连通性，不读明文 |
| API与连接器 | 端点、连接器、账号授权、scope、限额、网络 | 授权状态、最小读操作/安全探测、限额与错误分类 |
| 状态与存储 | runtime-data、数据库、文件、schema、checkpoint、备份 | 数据连续性、schema兼容、读写路径、幂等/恢复 |
| 调度与时间 | 时区、日历、窗口、补跑、过期、幂等语义 | 当前时间/日历、下一触发、门禁、补跑边界 |
| 通知送达 | 生成→outbox→worker→provider→设备的路径 | 分层回执；provider accepted不等于设备送达 |
| 依赖与产物 | lockfile、包/模型/工具版本、镜像、缓存 | 版本一致/兼容、构建产物校验、回归测试 |
| 身份与权限 | 服务账号、OAuth、IAM、工具白名单 | 最小权限、账号归属、授权scope、访问审计 |
| 可观测与恢复 | 日志、指标、告警、run_id、回滚/灾备方案 | 日志可查、Run/Job可关联、告警生效、回滚可用 |

## 3. 标准执行阶段

### A. 迁移前（必须先做）

1. 冻结迁移范围，记录 `migration_id`、源/目标环境、维护窗口、负责人。
2. 读取当前权威入口：`AGENTS.md`、`docs/deployment.md`、本规则、相关单元/连接器配置说明；读取main最新HEAD、开放PR、workflow、最近自然Run/Job。
3. 运行现有健康审计：适用时包括 `ci/external_watchdog_health.py`、`ci/schedule_coverage_audit.py`、通知outbox审计及各连接器健康检查。
4. 按12类清单逐项记录 `status`、`observed`、`evidence_ref`。每个接口都必须有证据；不适用必须写原因。记录状态只能是 `verified` 或 `not_applicable`；未知/失败不允许通过迁移前检查。
5. 保存基线文件在受控私有工作区，不得提交公开仓库；基线只允许保存脱敏元数据、状态摘要、SHA、Run ID和证据引用。
6. 生成影响矩阵：接口依赖、可能中断、数据损失/重复风险、最长恢复时间、回滚条件。关键接口不满足时推迟迁移。

命令：
```bash
python ci/migration_interface_preflight.py --phase before --evidence /secure/path/migration-before.json --output /secure/path/migration-before-result.json
```

### B. 切换期间

- 优先保留源环境只读可回滚；一次只切换一个责任域，记录开始/结束时间与变更。
- 先恢复身份、网络、仓库只读访问，再恢复运行时/依赖、状态存储、工作流/调度器、外部连接器、通知路径。
- 禁止同时对同一业务队列双写；切换时使用幂等键和单一活动消费者。
- 不在切换过程中放宽交易时段门禁、静默窗口、双重opt-in或U08隔离。

### C. 迁移后（必须逐接口核验）

1. 使用同一 `migration_id`、源/目标环境和12类清单生成 after evidence。
2. 对照 before baseline；任何观察值变化都要填写影响评估、处置方式和证据。
3. 变化处置只能是：
   - `repaired`：已修复并有新的验证证据；
   - `approved_change`：经Owner批准的预期变化，必须有审批引用；
   - `rollback`：已回滚到基线，并有回滚证据。
4. 所有关键接口最终必须是 `verified` 或有证据的 `not_applicable`；未修复、未知、只做静态检查的项目不能通过。
5. 运行接口特定的安全烟雾测试和回归；对定时任务至少取得“手动dispatch回执 + 下一自然tick回执”；对通知至少分开核验生成、入队、worker、provider accepted、设备实际收件。
6. 核对数据连续性、重复/漏执行、时区和日历边界；检查日志/告警/回滚可用。
7. 将基线、after packet、报告、Run/Job/测试ID与实际差异回写迁移记录；证据回读后才关闭迁移。

命令：
```bash
python ci/migration_interface_preflight.py --phase after --baseline /secure/path/migration-before.json --evidence /secure/path/migration-after.json --output /secure/path/migration-after-result.json
```

## 4. 失败与恢复决策

- **缺失接口**：暂停相关流量/任务，按单一权威源恢复配置，不复制旧文档中的陈旧参数。
- **凭据或授权缺失**：通过受保护的官方连接器/Secret管理流程重新授权；不从聊天、日志或旧实例明文恢复。
- **调度器缺失**：先核对代码单一源的时区/表达式/slot，再恢复唯一现有调度器；验证手动回执与下一自然tick双回执。
- **状态/数据断裂**：先备份并核对checkpoint/schema/幂等键，再恢复；禁止覆盖未知状态或盲目重放。
- **通知不达**：按生成、入队、worker、渠道接受、设备收件逐层定位；不通过重复群发、绕过时间窗或放宽opt-in“验证”。
- **接口行为改变**：评估所有下游消费者、权限和兼容性；需要Owner批准的变化不得由迁移执行者自行接受。
- **关键接口无法恢复**：按预先定义条件回滚；保留故障证据，不宣布迁移完成。

## 5. 自动检查入口与边界

- 执行入口：`ci/migration_interface_preflight.py`；它校验完整的12类脱敏证据包、迁移前后基线一致性、差异处置和凭据泄露风险。
- 回归入口：`python -m unittest tests.test_migration_interface_preflight -v`；CI也必须执行。
- 此CLI是**证据包校验器**，不是远程宿主控制器：不会自行读取Work cron、主机文件、GitHub Secrets、OAuth令牌、连接器或设备收件。每个 `evidence_ref` 必须可由审查者独立回读。
- ChatGPT当前没有项目专用的“每次宿主迁移自动Hook”；因此迁移负责人必须在迁移工单/执行Runbook中手动先运行before，再运行after。将来只有真实平台Hook/自动化回执接通并通过验证，才能改称自动触发。
- 在当前小艺Work迁移案例中，外部兜底三件套（cron `xiaoyi-astock-external-watchdog-dispatch`、`~/bin/xiaoyi_watchdog_dispatch.sh`、`~/bin/.gh_pat_dispatch`）必须逐项盘点；PAT只核对文件存在与600权限，不读取明文。详见E-163恢复档案。

## 6. 验收标准

- 迁移前：12/12接口均有脱敏证据，CLI before PASS，影响矩阵与回滚条件已记录。
- 迁移后：12/12逐项核验；所有变化均有影响分析与修复/批准/回滚证据；CLI after PASS。
- 定时与通知接口取得真实运行回执，不以静态配置替代。
- 迁移记录、基线、after结果、精确HEAD、测试与生产证据可回读。
- 未达到上述标准只能标记 `MIGRATION_IN_PROGRESS` / `MIGRATION_BLOCKED`，不能标记完成。
