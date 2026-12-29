# 自我学习箱｜FUND_ATTITUDE_005 覆盖对齐 + Owner 授权决策（2026-12-29 19:05 +08）

- **交付范围**：`units/u13_fund_flow.py` 只读池对齐与优先级轮转、`ci/governance_summary.py` 与 `ci/snapshot.py` 双白名单、`tests/test_fund_attitude_coverage_alignment.py`（13 tests）、`test-pre-layout.yml` paths 登记、PROGRESS 第五十六段、蓝图 §45、`docs/deployment.md` 第十四节、核查报告决策记录、本档案；PR #313 合并（main → `7bee0bbb`）。
- **触发**：用户「我授权你Owner」，按断点续传认领段 56；方向「先做资金态度这个单元」。
- **验证基线**：全量 944 tests OK、preflight pass、依赖审计零漂移、manifest 29/0/1、模拟链路三轮实证、真实历史回执静态复跑。

## 一、困难与解决思路 / 解决办法汇总

| # | 困难 | 解决思路 | 解决办法 | 防复发 |
|---|---|---|---|---|
| 1 | 重建凭据后 API 全部 401 `Bad credentials`，而 git 认证路径却成功 | 同一 PAT 在两条认证路径表现不同，说明不是"令牌整体失效"，而是**拼接值与上一轮实际使用值不一致** | 从本地 `.git/config` 的 remote URL 提取上一轮成功凭据，与当前拼接值做前后缀对比，定位到前缀第 43 位少一个 `x`；恢复有效凭据后再开始核查；全程不把完整令牌打印到对话/日志/仓库 | 断点续传时优先复用已验证的本地凭据载体，401 先做字符级比对而非反复重试同一串 |
| 2 | Draft PR #313 调 merge 接口返回 405 `Pull Request is still a draft` | REST merge 不接受 Draft 状态；REST update PR 又不支持 `draft` 字段 | 先取 PR `node_id`，用 GraphQL `markPullRequestReadyForReview` 转 Ready，再用 REST merge（merge commit 写明 Owner 决策依据），合并后回读 main HEAD 确认 | 合并动作前置检查 `draft/mergeable_state/check-runs`，把"转 Ready"作为显式决策步骤留痕 |
| 3 | 覆盖接通陷入两难：提高 `flow_fetch_limit` 会让外部请求 ×N；硬写 `watch_symbols` 引入跨单元静态耦合 | 分段原则要求"只读观测先于生产写入"；真正缺的是**轮转顺序**而非请求额度 | 选第三方案：U13 用 `pool.read_output` 只读消费 U19 `from_units` 已发布公开输出（recommend→candidate 同序），把复核目标优先填入**既有** `flow_fetch_limit` 槽位；请求密度不变、无配置写入 | 新参数 `flow_priority_units`/`flow_priority_max_symbols` 与 U19 默认值对齐，并由测试断言 `flow_fetch_limit` 恒为 5 |
| 4 | 改动轮转顺序容易破坏既有 34 个 U13 测试与 cursor 语义 | 优先级为空时新逻辑必须与旧公式逐字等价 | 新轮转用"先填优先目标、再按 `flow_cursor` 扫描补足并去重"，`next_symbol_cursor=(flow_cursor+scanned)%len`；优先级为空时 `scanned==flow_limit`，与旧 `(flow_cursor+flow_limit)%len` 一致；先跑 U13 34 tests 与全量 931 tests 确认零回归，再加新测试 | `test_no_pool_outputs_keeps_legacy_rotation_and_cursor` 长期守卫 |
| 5 | `pool.read_output` 会被 `core/unit.py` 的 `track_consumed_outputs` 记入回执 `consumed_outputs`，担心违反单元独立性 | 区分"读已发布公开输出"与"依赖同批单元实时执行" | 确认 U19/U28/U24 等已有同构消费；`_priority_symbols_from_pool` 只读取不写池、不改 `uses_facts`/`optional_facts`、不改 UNIT_DEPENDENCIES 与调度组；池异常降级空列表；跑 `unit_fact_dependency_audit.py --drift-only` 得 units=[] 零漂移、manifest 29/0/1 | 在 coverage 增加 3 个标量键让消费后的对齐效果可观测，不靠隐式依赖 |
| 6 | 新增 coverage 键可能被两层白名单静默丢弃（U29 阶段5第2项同型坑） | 白名单是"回执/公开输出"两处独立过滤 | 同段登记 `ci/governance_summary.py` SAFE_COVERAGE_FIELDS 与 `ci/snapshot.py` `_safe_ci_coverage`；新增静态守卫测试检查源码含键，另加行为守卫分别调用 `_safe_coverage` / `_safe_ci_coverage` 断言标量键保留 | `test_new_coverage_keys_are_registered_in_both_whitelists` + `test_both_coverage_sanitizers_keep_the_new_scalar_keys` |
| 7 | 真实历史回执复跑审计脚本仍是 `all_insufficient`，容易被误读为"005 没生效" | 历史回执是已固化的事实，不会因新代码回溯改变 | 明确标注层级：该复跑只是"静态只读观测/审计脚本回归"；另做**内存模拟链路实证**（35 个 selected、每轮严格 5 次 provider 调用，优先目标覆盖 5/10→10/10→10/10，第 3 轮起不再占槽）并标 `SIMULATION_ONLY`；005 真实效果须待合入后自然 schedule 回执核验 | 所有结论按"沙箱测试 / 静态审计 / 模拟链路 / 精确 HEAD CI / 自然 schedule / 真实行情质量 / 生产验收"分层书写 |
| 8 | #305 的"第四十二章"与 main §42 撞号，本段又要新增章节 | 章号是共享文件的排序契约，不能靠合并时临时处理 | 本段按序追加 §45；Owner 决策 #305 保持 Draft 且转正前重编为 §46，#313 先合以固定基线；共享文件写入前回读远端 Blob SHA 与开放 PR 清单 | 决策表第 5 项、PROGRESS 第五十六段、报告第五节三处登记 |
| 9 | 初版在 replay / 非交易时段也调用 `pool.read_output`，而这两个时段根本不采集 `fund_flow_daily` | 无采集则不消费：既减少无意义 `consumed_outputs` 回执，也避免回放 PIT 边界争议 | 把 `_priority_symbols_from_pool` 调用收紧到 `replay is None and run_mode != "stale_or_nontrading"`（run_mode 在 selected 构造前已确定），补 `test_nontrading_run_does_not_consume_pool_outputs` 断言池读取未被调用，新测试数 12→13、全量 943→944 | PIT 边界守卫测试 + 档案本条 |

## 二、可复用模式

1. **"缺口→可观测→对齐→评分"四步**：段 55 只读审计把缺口量化，段 56 用最小行为变更接通证据，段 57 才考虑加减分升格；不跳级。
2. **优先级重排而非额度扩张**：当"覆盖不足"表现为轮转顺序问题时，优先重排既有槽位，保持外部请求密度与生产配置不变。
3. **同序只读对齐**：消费方与生产方共用同一顺序契约（units 列表 + box 顺序 + 上限），比近似猜测更可核对；所有读取失败降级为空而非阻断。
4. **决策留痕三件套**：Owner 决策表（决策/依据/执行回执）+ PROGRESS 顶部段 + 报告决策卡状态更新，避免下轮把已决事项当未决。

## 三、待办核对清单

- [x] 双白名单同段登记（3 键）
- [x] CI pull_request paths 精确登记新测试（E-156 / WORKFLOW_PATH_FILTER_MATCH_001）
- [x] 默认 `flow_fetch_limit` 与 U19 参数对齐的静态断言
- [x] 单元事实依赖审计与 manifest 零漂移
- [x] 模拟链路实证与层级标注
- [ ] 合入后自然 schedule 回执核验：U19 五态分布、`fund_flow_priority_*` 三键（决定段 57 是否升格）
- [ ] G2 板块快照只读失败分类诊断段（已批准，未执行）
- [ ] #305 转正前章号重编 §46（已决策，未执行）
