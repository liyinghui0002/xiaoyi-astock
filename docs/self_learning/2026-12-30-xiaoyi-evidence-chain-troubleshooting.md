# 小艺端到端故障排查与修复闭环（2026-12-30）

规则ID：XIAOYI_EVIDENCE_CHAIN_TROUBLESHOOTING_001
状态：历史案例复盘 + 通用规则登记；本次 PR 精确 HEAD CI/合并/生产自然运行需分别验收。

## 一、从用户结果向内追踪

小艺本次处理通知和报告异常的有效做法，不是先猜某个单元或服务商坏了，而是沿最终交付链逐层核对，寻找成功与失败实例的第一个分叉点：

1. **用户可见现象**：确认用户实际收到的内容、时间、报告类型和预期内容；区分正式晨报/盘后报告与普通事件消息。
2. **实例对照**：用稳定 run_id、message_id、attempt_id、receipt_id 对照成功与失败实例，不能把同一天所有失败混成一个根因。
3. **触发层**：检查预期 schedule、workflow_dispatch、外部 watchdog 的触发来源与实际 event；不能只看 cron 文本。
4. **执行层**：读取 workflow Run、Job steps、原始日志、实际 checkout SHA；steps 为空或日志不可用时记 UNKNOWN。
5. **业务产出层**：核对分组/单元终态、单元 receipt、runtime-data 原始事实及 data_date，判断数据是否真正生成。
6. **报告层**：对照源 payload 与最终报告文本，区分上游无数据和下游渲染丢值。
7. **队列层**：核对报告是否入 outbox；报告文件存在不等于已入队。
8. **Worker层**：核对窗口、授权开关、worker执行记录和实际通道尝试；未出现 attempt 不能归咎于服务商拒绝。
9. **服务商层**：核对请求、响应、accepted/receipt/短码；服务商接受只证明请求被接受。
10. **用户设备层**：只有用户实际设备收件证据才可标记端到端送达。

按任务范围检查适用环节；不得把每一层机械设成所有任务的硬前置条件，也不得让单点故障阻断无依赖工作。

## 二、2026-12-30案例：事实与修复

### 1. 正式报告时间窗独立门禁
- 两次补发运行 52760206598、52760722945 的 U27_DEBUG_ATTEMPTS_morning_report=[]，证明 worker 没有尝试调用服务商。
- 根因是 REPORT 消息另有 report_notification_window_state() 过期判断；普通 window_check 豁免不能解除该独立门禁。
- PR #455 增加显式 U27_REPORT_WINDOW_EXEMPT，仅对 morning_report、close_watch_report、closing_report 解除时间窗限制；U27_NOTIFICATIONS_ENABLED 与 U27_NOTIFICATIONS_APPROVED 双重授权仍强制。默认关闭行为保持不变。
- PR #455 已合并，merge commit：5be5337eb98fc19e725c0dc69331e1c4a17670e5。记录的通知专项测试、全量测试和 preflight 通过。

### 2. 补发 workflow 的 Secret 引用文本污染
- 首次补发 Run 52762364377 失败；生成的 workflow 文本中 PUSHPLUS_TOKEN 与 QQ_SMTP_PASSWORD 两处引用被污染成字面量 ***，不是服务商拒绝。
- 修复方式是重新核对生成后的 workflow 原文、恢复 Secret 引用语法并加断言；同时让 worker 异常仍尽可能写回 receipt，并以任一通道 accepted 防止部分成功后重跑造成重复发送。
- 补发回执：morning d88cc959569a4207a9821b5941ed57c5、closing 3a9b3f6f25e84cc48d17e6e7bb68fb04，均为 PushPlus accepted / pending_confirmation；回执持久化 commit 11186cb5eb174d986447eb179df0e8a7168da83a。
- **边界**：accepted 不等于微信设备实收，不能据此宣告端到端送达。

### 3. 报告数据已生成但 U27 渲染丢值
- 对照 runtime-data 的原始 latest.json 与 U27 最终文本，发现数据存在而通用 else 分支只输出字段名、不输出值。
- PR #456 只修展示层：将 U07/U09并入推荐型渲染，补齐 U05市场阶段/情绪/宽度/生态分、U10公告、U13活跃资金和U23复盘日期；没有改上游单元选股或数据生产逻辑。
- PR #456 已合并，merge commit：a21937175b901c897c50b58e62bc33de0bb3abb3；记录为 2569 tests / OK、preflight pass。

### 4. 日期证据兜底独立处理
- 后续 Owner-authorized commit 0559ec5b4d6acd802954e2af90b3d6aec2239464 允许 payload 无日期时使用记录级顶层 data_date 作为 fact_date。
- 记录任何位置都没有日期时仍为 UNKNOWN，并增加负向测试。日期可信度规则与单纯渲染修复分开，避免为显示完整而伪造日期。
- 注意：PR #456 原正文与后续独立提交的描述可能不同步；后续接手者应以当前 main 文件/commit 为准，不照搬旧 PR 文案。

### 5. 只读交付链状态表
- PR #457 新增 ci/delivery_chain_status.py，按 planned → trigger_observed → run_started → unit_terminal → facts/output_published → consumer_receipt → report_generated → outbox_queued → provider_accepted → provider_delivery_status → user_delivery_confirmed 观察交付链。
- 定位是只读、零裁决、fail-open；不是第二套调度器、消息总线、中央门禁或业务接管。
- PR #457 已合并，merge commit：d4332eaebc2b8750a54f6d26ead9e228341116a2，包含 8 项守卫测试。

## 三、可复用的排障原则

1. 从用户实际结果反查，不以程序内部成功状态替代业务结果。
2. 成功与失败实例并排比较，寻找第一个可证实的分叉点。
3. 先看原始日志、真实 payload、回执和当前代码，再形成根因判断。
4. 分离数据生产、消费、展示、调度、队列、worker、服务商和设备收件故障域。
5. 只在证据支持的层做最小修复，保留授权、安全门禁和默认行为。
6. 用真实 payload 形态补正向与负向测试；精确 HEAD 测试后再回读合并和运行证据。
7. 状态分层：代码已改≠测试通过≠已合并≠生产运行≠provider accepted≠用户实收。
8. schedule可靠性必须有自然 schedule 与外部 watchdog 双回执证据；手动 dispatch 成功不能替代自然 tick。

## 四、尚未由本案例证明的事项

- 本轮PR #455/#456/#457及补发提交不证明 GitHub schedule 丢失/延迟问题已恢复。
- 未读取 OpenClaw Gateway 宿主 cron 列表、完整运行历史和 dispatch.log，因此外部 watchdog 宿主侧根因仍需独立验证。
- PushPlus accepted 不能证明微信设备实际收到；需要用户侧收件证据。
- 不得把历史DNS故障直接归因为本次故障。

## 五、真实调用入口与状态

- 权威规则入口：AGENTS.md 与 docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md。
- 程序守卫：ci/xiaoyi_full_mode_preflight.py 检查本档案存在及规则标记一致；tests/test_xiaoyi_full_mode_preflight.py 验证缺失时失败。
- CI入口：.github/workflows/test-pre-layout.yml 在受影响路径变化时执行 preflight 和专项测试，再运行全量单测。
- 本次提交仅为文档与规则调用口接线；本会话没有本地 checkout/Python 环境执行 CLI。PR #462 的代码 HEAD `f299e95e6ee98a41489a9334ae81923b8d6de626` 已由 Run `52772913937` / Job `163341997003` 完成 preflight、专项守卫和 2616 项全量测试；分支新鲜度 Run `52772914057` 通过。后续仅更新进度/案例状态的提交仍须按精确 HEAD 复验。没有已验证的 ChatGPT 对话自动 Hook，需每次项目续接人工触发本启动自检。
