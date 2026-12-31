# 2026-12-31｜GitHub schedule 整仓投递丢失的定位、补救与兜底重建

**规则**：XIAOYI_SCHEDULE_OUTAGE_REMEDIATION_001
**as_of**：2026-12-31（Asia/Shanghai）
**关联错误**：E-166（`scheduler_platform_delivery_loss` + `external_fallback_not_durable`）；E-163/E-24/E-54 同族复发
**触发场景**：Owner 反馈"昨天已修复早盘/尾盘/盘后三个点的推送，今天仍没收到，包括集合竞价的"，授权继续迭代并授权 Owner 决策。

## 一、问题定位过程（先证据后结论）

1. **排除修复代码问题**：昨日 PR #474/#475/#477 已合并 main（`753608fd`），2868 tests / OK；今晨 07:53 自然 watchdog（Run `52865694560`）SUCCESS，证明代码路径正常。
2. **查当天 Actions 运行分布**：今日 388 次运行全部为 pull_request/workflow_run 事件；`xiaoyi-scheduled-run` 的 schedule 运行为零次。08:40 premarket、09:20 auction、09:35/10:05/10:35 intraday、10:15 daily、10:25 prelayout、每小时 07/27/47 watchdog 全部未触发。
3. **反证调度器不是整仓禁用**：`market-calendar-watch`（*/30）在 00:47:53Z 迟到运行一次并 SUCCESS，workflow 全部 active、无 queued 积压；同 workflow 的 workflow_dispatch 正常 → 判定为平台 schedule 事件投递丢失（跨年高峰期），与 E-163 同指纹，规模更大。
4. **查 runtime-data 回执**：当日仅有 `ci_watchdog_20261231_020759`（跨日补 12-30 afterhours）与 `ci_watchdog_20261231_075328` 两条，08:07 后无任何回执——"没跑"先于"没推送"，通知层（vars 双开、secrets 齐全、PushPlus 通道）无异常。

**结论**：推送缺失的直接原因是上游触发事件整仓丢失，报告从未生成；不是昨日修复无效。

## 二、遇到的困难与解决思路

- **困难一：watchdog 自身也被丢**。兜底 cron（07/27/47）与业务 cron 同走 GitHub schedule 通道，无法免疫整仓级投递丢失。→ 解决：从 GitHub 通道之外（小艺Work 会话侧）手动 dispatch watchdog；watchdog 的 `catchup_plan` 自动补齐 premarket/daily/prelayout/intraday 四组（Run `52889981136`，20 单元 15 success / 5 partial）。
- **困难二：早报通知窗口已过**。morning_report 窗口 08:30–08:55，补跑时 11:06，`notification_report_outbox_reason=report_window_expired`，报告生成了但不会自动外发。→ 解决：按 12-30 Owner 豁免先例建一次性分支 workflow `ops/u27-report-resend-20261231`（Run `52891770722`），`U27_REPORT_WINDOW_EXEMPT=true` + `window_check=lambda: True`，PushPlus api_code=200 / `final_status=accepted` / receipt_id `124227e00f8b4506b730c559296960f1`，回执持久化 main。豁免只提升时间窗层，双重 opt-in 与 provider 门禁不变。
- **困难三：集合竞价不可恢复**。auction 补跑窗口 09:20–09:40，出窗按设计不补（u17 skip），数据时效已失。→ 处理：如实告知 Owner 当日唯一不可恢复项，不伪造补跑。
- **困难四（核心新教训）：12-28 建的外部兜底触发器随实例重置静默消失**。E-163 记录的"小艺Work侧定时任务"只存在于当时的会话环境，没有仓库内持久载体，新实例不知道也不具备该兜底。→ 解决：① 当日重建六个一次性兜底时点（11:36/13:06/13:36/14:06/14:37/15:12，dispatch group=watchdog，先查 in_progress/queued 防并发排队）；② 固化 `docs/ops/external-alarm-runbook.md`，任何新实例可 5 分钟重部署；③ 提出兜底存在性自检机制（交易日 08:35 前确认兜底存在，缺失即告警）。
- **困难五：凭证通道小坑**。git credential-store 在本环境用 URL 单行格式而非 stanza 键值格式，手写 stanza 文件导致 lookup 静默失败、push 报"could not read Username"。→ 解决：用 `git credential-store store` 让 git 自己写文件；教训：**让工具自己生成它要读的格式**，与 `client_channel_false_negative` 的"用已授权通道复核"同向。

## 三、验证与证据边界

- 补跑 Run `52889981136` SUCCESS：`catchup_plan=["premarket","daily","prelayout","intraday"]`，`reports/morning_brief_2026-12-31.md` 已提交 main。
- 盘中普通事件推送：outbox `f884fb6b…`，PushPlus accepted（api_code=200），标题《A股新增候选观察｜2026-12-31》。
- 早报豁免补发：Run `52891770722` SUCCESS，PushPlus accepted，receipt_id `124227e00f8b4506b730c559296960f1`。
- **证据边界**：provider accepted ≠ 设备实收；设备实收仍 UNKNOWN，需 Owner 手机确认。尾盘（14:35）/盘后（15:10）回执待当日自然或兜底运行后核对。
- 未改生产 Cron、Secret、Runner、收件人、通知开关、策略阈值；U08 私有数据未触碰。

## 四、防复发规则（可复用）

1. 平台 schedule 事件丢失时，先查"当天该 workflow 的 event=schedule 运行数"与"dispatch 是否正常"这对反证，再下结论；不要先怀疑昨天的修复代码。
2. 外部兜底必须可持久重部署：部署步骤写进仓库 runbook，不依赖单一实例存活；每交易日开盘前做兜底存在性自检。
3. 报告过窗补发只走 Owner 豁免的一次性 workflow，豁免不扩大到普通事件消息。
4. 出窗数据不伪造：auction 类时效型观察丢失就如实登记，不用旧数据冒充。
5. 让工具自己生成它要读的文件格式（credential store、lock、manifest 同理）。

## 五、后续

- 当日 14:37/15:12 兜底运行后核对 close_watch/closing 报告与 outbox 回执。
- 下个交易日（2027-01-04）观察 GitHub schedule 通道是否恢复；未恢复则按 runbook 继续兜底并考虑加密度。
- 兜底存在性自检的落地形式（实例 heartbeat 文件 + 交易日晨检）待 Owner 评审。

## 六、根治实施（同日 Owner 授权："为啥每次都需要手动补发？你应该找到原因"）

Owner 确认补发早报手机已收到（设备实收从 UNKNOWN 转确认），并提出两点根因要求：
1. **手动补发不可持续**：旧窗口（morning 08:30–08:55 / close 14:30–14:59 / closing 15:05–15:30）过窄，schedule 延迟 15 分钟即过窗，补跑报告系统性落入 expired_window，只能走人工豁免——结构性放大了平台投递丢失的影响。
2. **报告 section 顺序乱**：旧 ORDER 是编辑顺序（u15,u16,u11,u05,u13,u01…），单元编号跳跃，Owner 阅读时无法直观对应；昨天的 PR #456 修的是数值渲染与 fact_date 回退，排序问题一直存在，不是回归。

### 已实施（分支 fix/schedule-self-heal-and-render-order-20261231）
1. `ci/schedule_guard.py` + `.github/workflows/schedule-loss-guard.yml`：仓库内自愈守卫。由 workflow_run（Branch quarantine eligibility audit，当日 30 次）与 push(main) 触发，工作日 08:25–16:10 检查 scheduled-run 活性；无 in_progress/queued 且最新运行 >30 分钟即用 GITHUB_TOKEN 自动 dispatch watchdog。GITHUB_TOKEN 内置，无凭证管理负担；watchdog 幂等，重复触发无害。纯函数 `guard_reason()` + 8 项回归测试。
2. `core/notifications.py` 窗口放宽：morning 08:30–09:40、close_watch 14:30–15:10、closing 15:05–16:00。仍仅当日、仅交易日、不跨日。守卫 30 分钟阈值 + 30 分钟宽窗 → 补跑报告自动入队发送，不再需要人工豁免。
3. `units/u27_display.py` ORDER 改为单元编号升序（u01→u23），与注册表/蓝图编号一致。
4. 指纹 map 登记 E-166（机器可读 map + fingerprints.md 字典 `external_fallback_not_durable`）。

### 推理链（为什么这套组合根治）
平台 schedule 丢失无法修复（GitHub 侧），但可让"叫醒"不依赖 schedule 通道：PR/push 活动在断崖日依然健康（当日 388 次）。守卫把这些活动变成持续心跳 → watchdog 被自动叫醒 → catchup_plan 补齐缺失组 → 宽窗口内报告自动入队 → worker 自动发送。人工从链路中移除。残余单点：全仓库完全静默的断崖日（无任何 push/PR），由守卫自身的 schedule cron 与外部 runbook 兜底。

### 验证
本地全量 2876 tests / OK（含 guard 8 项、窗口边界、ORDER 相关断言）；合并走 PR + 精确 HEAD CI。生产验收：下个交易日（2027-01-04）自然断崖或人为模拟下，观察守卫自动 dispatch 与报告自动送达回执。
