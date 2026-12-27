# 2026-12-28｜历史能力误判与规律调用口闭环

## 规则

- `RULE_TO_CALLSITE_CLOSURE_001`：每条新增长期规律、故障教训或成功经验都必须有稳定ID、权威规则正文、真实调用入口、对应测试和精确HEAD回读；优先复用已有入口，禁止只归档不接线。
- `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`：当前连接器/首选通道缺动作或失败，不等于目标能力不存在。必须先恢复历史成功路径、核对当前环境差异、验证已授权替代路线，再作可用性结论。

## 本次纠偏事实

- GitHub仓库About/Description此前有成功修改记录，但当前连接器动作目录没有仓库元数据写入动作；正确状态是 `HISTORICAL_ROUTE_NOT_RECONSTRUCTED`，不能直接宣告目标能力不可用。
- 微信/通知链历史上有服务端accepted成功回执；accepted不等于手机实际收件。通道当前失败时应追查历史provider、调度链、权限/Secret读取边界与收件回执，不能直接宣告从未可用。
- 本次先前错误在于把“当前首选工具缺动作/失败”过早推断成“目标能力不可用”，未先完成历史路径重建。

## 防复发执行流程

1. 搜索历史聊天、Library、问题档案、成功案例、日志、旧配置、提交/PR。
2. 核对当前工具目录、连接器版本、权限范围、账号资源、运行环境、网络、配置与额度。
3. 列出已连接且获授权的替代路线，逐条验证；禁止要求用户重复授权或代做助手可执行步骤。
4. 输出事实/推断/假设/未验证项，并使用三个严格状态标签区分当前工具集缺动作、历史路径未找回、目标能力确实不可用。
5. 先恢复用户原任务，再完成归档；不绕过访问控制、不读取或暴露凭据、不擅改生产安全配置。

## 业务调用入口

- `AGENTS.md`：长期规则与接手约束。
- `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md`：对话/项目启动时执行的检查步骤。
- `ci/xiaoyi_full_mode_preflight.py`：检查两个权威入口是否含稳定规则标记。
- `tests/test_xiaoyi_full_mode_preflight.py`：验证缺失规则标记时preflight失败，完整规则集时通过。
- `.github/workflows/test-pre-layout.yml`：通过现有PR CI执行preflight与单测；本次复用PR #204已有路径过滤与工作流，不新增workflow。

## 验收边界

PR分支接线、CI成功、合并main、生产自然运行是不同状态。只有精确HEAD的preflight/测试/Job日志通过，才标记该分支调用入口已验证；PR未合并前main尚未生效。平台没有证据支持自动对话Hook时，明确保留人工触发“测试/项目续接”这一步，不把文档或CI说成平台自动Hook。


## SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001｜沙箱通过即合并，真实数据不作启动门槛

- **规则**：普通代码/文档/测试PR的最终精确HEAD必需CI全部成功、behind=0、GitHub可合并、无未解决阻断Review时直接合并；不等待真实生产数据、自然运行或手机收件回执。
- **边界**：合并只表示代码进入main，不代表生产运行/业务验收。生产Cron、Runner权限、Secrets、通知开关/收件人、策略阈值、U08私有数据仍需Owner单独授权。default-off通知安全代码可合并，真实外发继续关闭。
- **非交易日**：无A股实时数据、来源无新条目、部分Feed FetchError不得阻断系统启动或其他单元；按事实记NO_NEW_SOURCE_DATA/PARTIAL/WAITING_FOR_NEXT_SESSION，不伪造数据、不全局锁死。
- **U15验证案例**：Run `52052363091` / Job `160946183639` schedule SUCCESS；U15 partial，Fed/ECB三组Feed正常，ECB operations empty，EIA两源FetchError；`offhours_context_saved=2`、`offhours_context_published=0`。周末闭市上下文已持久化，下一A股交易日盘前消费仍待自然回执；这是局部partial和预约复查，不是阻塞。
- **U27验证案例**：PR #208 merge `1c55cb2388e39c3a8f7029593c15396fd647e1db`，最终HEAD `ad4ed810fca8787f41199ab6c3109899e14dc2af`，三项CI成功、586 tests / OK；default-off保持，未真实外发。
- **实际调用入口**：中央GPT启动S7.21与工作方法第34节；业务仓AGENTS、全模式启动自检、preflight两处必需标记、缺失即失败测试、workflow路径过滤及路径契约测试；业务仓PR #204 merge `bd86129c2dda44414317717eca94215cb9f3cb33`。
- **防复发**：不得以“等真实数据/手机送达”卡住普通代码合并；只将相应生产验收项记为WAITING，其他可运行工作继续。
