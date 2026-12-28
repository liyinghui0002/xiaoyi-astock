# 2026-12-28｜schedule 投递断崖核查与 dispatch 恢复实证

**as_of**：2026-12-28T02:05:00Z（北京 10:05）
**source_main_sha**：`fef152188e1a3493d9e217837ad9cad0aea1bc8a`（后续行动必须重新读取远端）
**核查方法**：只读 GitHub API（runs/workflows/variables/secrets/trees）+ 本地 clone；未读取任何 Secret 值。

---

## 一、现象

- 交易日 2026-12-28（周一）08:40 盘前、09:20 竞价、每小时 07/27/47 分 watchdog 共 4 个预期 schedule 时点全部无 Run。
- `xiaoyi-scheduled-run` 的 schedule 触发自 12-26 起断崖式减少：12-25 全天 12 次 → 12-26 两次 → 12-27 一次（且为迟到 3h44m 的补跑）→ 12-28 截至 10:00 零次。
- 同仓 `market-calendar-watch`（`*/30`，预期每日 48 次）12-27 实际仅 4 次；`temporary-intraday-live-observation` 12-26 起归零。另一公共仓 `a-share-cloud-runner-test` 的 schedule 亦在 12-26 后静默。

## 二、证据

| 检查项 | 结果 | 判定 |
|---|---|---|
| workflow 状态（全部 49 个） | 全部 active | 排除"被自动禁用" |
| queued/in_progress 积压 | 无 | 排除并发锁死 |
| `scheduled-run.yml` 在 main 上的有效性 | 正常（HEAD fef1521 可读、此前正常触发） | 排除文件/语法问题 |
| 同 workflow 的 `workflow_dispatch` | Run `52206138139` 01:59:44Z 启动、02:02:57Z SUCCESS | **平台 push/PR/dispatch 通道正常，仅 schedule 投递丢失** |
| 私仓 `ai-cloud-workstation` | 最后成功 Run 2026-12-15T08:08:47Z；此后全部 failure，jobs steps=0、日志 BlobNotFound | Free 额度耗尽（PRE_RUNNER） |
| 私仓 `a-share-independent-system` | 近期全部 Run failure（12-27 16:54 cloud-ci 等） | 同上 |
| billing API | 403（凭证权限不足），未取得余量数值 | 不影响判定，留边界 |
| 仓库 variables / secrets | 均为 total_count=0 | U27 双重 opt-in 未开、通知凭证未配置 |

## 三、根因判定

1. **单元无法启动 = 平台 schedule 事件整仓级丢失**（fingerprint `scheduler_platform_delivery_loss` 残余风险全面复发：watchdog 兜底 cron 本身也走 schedule 通道，无法免疫整仓级投递丢失）。GitHub 官方文档承认高负载时 schedule 会延迟甚至丢弃；本次为连续 3 天、跨多个公共仓的系统性丢弃，未见平台级事件公告，归因保留"unknown/plausible platform-side"边界。
2. **私人仓额度耗尽**：Free 计划私仓分钟数耗尽且支出上限为 0 时，Run 对象可创建但 Runner 分配前失败（steps=0），与全部失败现象一致；自然月重置时间为 2027-01-01。
3. **无微信通知 = 三重阻断**：① schedule 丢失 → 单元未被叫醒 → outbox 无产出；② vars 空 → `U27_NOTIFICATIONS_ENABLED`/`U27_NOTIFICATIONS_APPROVED` 未设置（worker default-off 是设计红线）；③ secrets 空 → SMTP/PushPlus/WeChat Official 凭证未配置。2026-12-28 04:50:55 用户实收走的是仓库外 Gmail→PushPlus 独立链路，与 U27 无关。

## 四、恢复动作与验证

- 经用户请求，人工 dispatch `watchdog`（mode=normal，Run `52206138139`）：交易日盘中 phase，`catchup_plan=[premarket, intraday]`；13 单元全部执行（u06/u09/u11/u18/u19/u20/u27/u16 success；u14/u13/u15/u01/u02 partial，均为公共数据源覆盖不全的终态观察）；回执 `data/logs/ci_watchdog_20261228_095956_306967_52206138139.json` 已中转 runtime-data。
- 验证结论：**dispatch 路径完全可用；schedule 丢失只影响"到点叫醒"，不影响执行能力**。人工/外部 dispatch 可作为兜底，但按 `scheduler_platform_delivery_loss` 治理规则"外部触发器须单独授权"，常态化外部时钟需用户明确授权后另行实施。

## 五、教训

1. "没看到 Run"要区分：`平台未投递事件` vs `Run 被创建但 Runner 前失败` vs `单元自身失败`——三者证据不同，本次用 dispatch 反证法一次闭环。
2. watchdog 兜底若与被兜底的触发器同通道（同为 GitHub schedule），对通道级丢失免疫无效；跨通道兜底才有效（外部 dispatch）。
3. 通知类验收必须核对三要素：触发（outbox 有产出）→ 开关（vars opt-in）→ 凭证（secrets 存在且程序读到）；任一断链即静默无通知，与"系统坏了"是不同故障层。
4. 修复验证后仍要持续观察：本次恢复依赖单次人工 dispatch，schedule 投递是否自行恢复待每个交易日核对 `event=schedule` 回执。

## 六、边界

- schedule 丢失的平台侧归因无官方事件公告佐证，保持 `root_cause_status=probable`（平台侧投递策略）而非 confirmed；不排除账户级限流。
- billing 余量未直接读取（凭证权限 403），"额度耗尽"由 Run 行为特征推断；精确余量以账户 Settings→Billing 页面为准。
- 本档案不包含任何密钥/Token 值；本轮使用的 PAT 曾在用户聊天通道暴露过全文，按 ops-security 3.6 建议用户撤销轮换。
- E-163 正式登记（ERRORS.md + 指纹 map 同步）留待下一轮文档同步，避免单边修改破坏 blob SHA 一致性链。
