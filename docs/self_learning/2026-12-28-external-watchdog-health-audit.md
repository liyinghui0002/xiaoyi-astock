# E-163 兜底健康度只读审计工具（P4 阶段2 第8条）

**日期**：2026-12-28（17:20–17:40 第八段）
**基线**：main `9eb0edc5`（PR #255 合并后）

## 一、目标与背景

- 阶段 0 第 2 条要求"观察每交易日 8:20~15:20 每 30 分钟 dispatch 回执，2 天后评估是否降频"——需要结构化的观察工具而非人肉翻日志。
- 阶段 2 第 8 条：E-163 入口/频率/幂等边界已写入 deployment，后续加"兜底健康度"只读审计。

## 二、实现（ci/external_watchdog_health.py）

- **双源对齐**：本地 `~/bin/dispatch.log`（cron 触发 HTTP 回执，`[UTC ISO] dispatch_http=CODE` 行格式）× GitHub API `scheduled-run.yml` 的 workflow_dispatch runs（公开仓匿名可读，支持 --token/--no-github）。
- **按北京日报告**：expected_slots（工作日 8:20–15:50 每 30 分钟共 16 次，按 cron 语义而非 A 股日历——非交易日 watchdog 幂等秒退无害，仍属预期触发）、log_ok/log_fail/in_window_hours/outside_window_hours、gh_dispatch_runs/gh_success/gh_nonsuccess、health 标签。
- **健康度标签语义**（关键设计决策）：
  - `healthy`：全部槽位触发且 2xx 且都有对应 run；
  - `partial_observation`：**审计窗口中当天只过半**（ok==lines<expected 且 runs>=ok）——不把"审计跑在中午"误判为故障；
  - `degraded`：有失败或缺失；
  - `runs_missing`：HTTP 204 但 GitHub run 未出现（dispatch 后 run 创建失败）；
  - `non_working_day_not_expected`：周末（cron 1-5 不触发）。
- 退出码恒 0（只读观测非门禁）；损坏日志行计数不崩溃；API 不可达降级本地审计并输出 warning。

## 三、验证

- +17 tests（解析/分组/预期槽位/健康度判定/报告汇总）；全量 **688 tests OK**。
- 真实运行（今日数据）：本地 1 条手动回执（窗口外标记正确）+ GitHub 16 dispatch runs 全 success → partial_observation ✓（cron 明日自然触发后数据才完整）。

## 四、使用与下一步

- 12-29、12-30 连续两日 `python3 ci/external_watchdog_health.py --days 2`，12-31 据此评估降频（阶段0 第2条）。
- deployment.md 第十二节已同步命令说明。

## 五、踩坑与可复用结论

- 测试时间戳设计：UTC 16:01 写"窗口外"用例时误判为北京窗口内时刻（北京 00:01 次日）——**健康度类工具的时间用例必须显式换算时区并注释**，否则用例自己就是错的。
- "审计跑在观察窗口中间"是健康度工具的固有状态，必须显式建模（partial_observation），否则天天误报 degraded（狼来了效应会让真实降级被忽视）。
