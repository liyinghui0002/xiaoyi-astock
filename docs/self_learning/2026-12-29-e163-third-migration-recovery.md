# 2026-12-29 E-163 第三次实例迁移复现：外部兜底链路中断 8 tick + 五步核对清单恢复闭环

**as_of**: 2026-12-29T06:55:00Z（14:55 CST）
**source_main_sha**: `fd608a2`（本档案在分支 `chore/e163-spec-sync-and-recovery-20261229` 上撰写，未合并）
**关联规则**: E-163（`scheduler_platform_delivery_loss`）、`docs/deployment.md` 第十二节、`SYSTEM_LIVENESS_NONBLOCKING_001`、`RULE_TO_CALLSITE_CLOSURE_001`

## 一、困难（Difficulties）

1. **第三次复现（时间线）**：
   - 旧实例最后回执：11:50 CST tick（Run `52443997627`，PROGRESS 第四十八段 11:55 结束后实例停摆）。
   - 本实例为全新迁移环境（repo 目录为空、`~/bin` 不存在、OpenClaw cron 列表无该 job）。
   - 缺失窗口：12:20 / 12:30 / 12:50 / 13:20 / 13:30 / 13:50 / 14:20 / 14:30 共 **8 个 tick**（含新规格 `:30` 槽位 2 个）。
   - 其中 14:20 属 close 组正常时点 → 今日 close 组缺失（14:40 补跑 catchup 恢复）。
2. **documentation 缺口（本档案主修复项）**：PR #299（第四十八段）将外部 cron 从 `20,50 8-15` 加密为 `20,30,50 8-16`（27 slots/日），并同步了 `ci/external_watchdog_health.py` 的 `EXPECTED_SLOTS_PER_WORKING_DAY`；但 `docs/deployment.md` 第十二节核对清单①、实现段、第 23 行入口表和第 126 行十四节入口表仍写旧表达式 `20,50 8-15`。**若迁移恢复时照旧清单核对，会重建出错误的旧规格**（每 30 分钟一次、且 16 点不覆盖，auction 窗口保护失效）。
3. **网络抖动叠加**：本日 git fetch/clone 多次 `Failure when receiving data from the peer`；与 12-29 上午 DNS 抖动（E-163 观察项）模式一致，重试均恢复。

## 二、解决（Solutions）

按 deployment.md 十二节核对清单（修正规格后）五步全过：

1. **cron job 重建**：OpenClaw cron `xiaoyi-astock-external-watchdog-dispatch`，`20,30,50 8-16 * * 1-5` Asia/Shanghai，isolated agentTurn，静默（delivery none），job id `5bead22e`，下次触发 14:50。
2. **脚本重建**：`~/bin/xiaoyi_watchdog_dispatch.sh`（可执行；读受保护 PAT 文件；curl POST `scheduled-run.yml` dispatch `group=watchdog mode=normal`；按第四十八段规格 curl 失败也落 log `dispatch_http=000`；日志行格式与 `external_watchdog_health.py` 的 `LOG_LINE_RE`（`[UTC ISO] dispatch_http=CODE`）兼容）。
3. **凭证文件**：`~/bin/.gh_pat_dispatch`（600，token 不入仓/不回显/不入日志）。
4. **手动验证**：14:40 dispatch_http=204 → Run `52466252148` success，phase=close，catchup_plan=`["close"]`——同时补回迁移期间丢失的 close 组。
5. **自然 tick 双回执**：14:50 本地 `dispatch.log` `[2026-12-29T06:50:05Z] dispatch_http=204` + GitHub Run `52467606276` success。

配套文档修复（本 PR）：
- `deployment.md` 四处旧规格同步为 `20,30,50 8-16`，并将核对清单①的表达式改为**引用单一源**（`ci/external_watchdog_health.py` 的 EXPECTED_SLOTS/SLOT_HOURS），避免未来调频时再产生文档漂移。
- 启动自检清单（`xiaoyi-full-mode-startup-selfcheck.md` 第 3 节）新增"外部兜底"行——三件套存活核对正式接入既有自检入口（`RULE_TO_CALLSITE_CLOSURE_001` 接线，不新建平行入口）。

## 三、原因（Root Causes）

- **直接原因**：外部兜底触发器三件套（cron job + 本地脚本 + 本地 PAT 文件）寄居于小艺Work实例，实例重建后不随迁（deployment.md 十二节已登记的风险，第三次实证）。
- **深层原因**：核对清单中的 cron 表达式写死了旧规格快照（PR #299 改代码未同步文档）——"改规格时清单里写死的值"是文档漂移的经典模式。

## 四、可复用教训（Lessons）

1. **核对清单不要写死会变化的参数值**：凡随 PR 演进的参数（cron 表达式、slot 数、阈值），文档清单应引用代码单一源（如 `EXPECTED_SLOTS_PER_WORKING_DAY`）而非复制数值快照。
2. **迁移恢复要先读单一源规格再动手**：本次先读了 `external_watchdog_health.py` 的 `LOG_LINE_RE` 和 `EXPECTED_SLOTS_PER_WORKING_DAY` 确认新规格与日志格式，再重建脚本，避免按旧文档建错。
3. **恢复 tick 时优先看 catchup 语义**：手动补跑一次 watchdog（group=watchdog mode=normal）即可，run_group 幂等 catchup 会自动补齐缺失组（本次一次补回 close），不需要按组手动逐个 dispatch。
4. **实例迁移的检测信号**：GitHub runs 断崖（dispatch 事件消失）+ 本地 cron job 列表为空 + `~/bin` 缺失三信号同现即可确认 E-163 复现，先恢复再归因。
5. **agentTurn 型 cron 的静默配置**：OpenClaw cron 创建后默认 delivery=announce，必须显式 update 为 none，否则 27 slots/日会在聊天通道刷屏。

## 五、边界

- 恢复动作按既有 Owner 授权（2026-12-28 建立 + PR #299 规格更新）执行，未新增授权范围。
- 未改 GitHub 侧生产 cron/Secret/Runner 权限/阈值/U08；未改 watchdog 幂等语义；未动 runtime-data 写入机制。
- 本轮 GitHub PAT 又一次在用户聊天通道明文出现（历史上第 7+ 次），继续强烈建议 Owner 撤销轮换；轮换时需同步更新 `~/bin/.gh_pat_dispatch`。
