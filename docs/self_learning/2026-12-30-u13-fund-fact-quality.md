# 2026-12-30 段 92：U13 资金事实质量（时间证据分层·历史窗口·多源校验·板块联动）

规则：`U13_FUND_FACT_QUALITY_001`　蓝图：§45.38　契约：`docs/U13_FUND_FACT_QUALITY_CONTRACT.md`

## 背景与目标

Owner 直接点名「P0-2 U13资金事实质量：解决 UNKNOWN 时间证据、历史资金窗口、多源校验、板块资金联动」并要求「完全修改优化完善」。这不是文档段，是 U13 的代码+契约改动；仍须先对账、只增不改既有判定、有界外呼。

## D1 先对账：四件事各自的真实缺口在哪

- 对账读：`units/u13_fund_flow.py`、`units/u13_fund_flow_windows.py`、`core/sources.py`（资金流函数）、`core/sector_fund_flow.py`、`core/fund_attitude.py`、`ci/snapshot.py`、`ci/governance_summary.py`、`tests/test_u13_fund_flow*.py`、`tests/test_optional_facts.py`、U13 单元蓝图、`docs/audit/2026-12-30-fund-attitude-gap-check-and-iteration-plan.md`（板块资金事实化长期挂起）。
- 结论：窗口聚合、严格时间顺序、双源回退、行业映射/taxonomy 已经存在，**不能重造**；真实缺口是 ①date-only 源被压成单一 UNKNOWN 且刷新覆盖首次观察；②窗口只有金额/方向，无区间与强度质量；③两个源从不互检；④板块只有 U19 当日快照标注，没有日级事实与个股窗口联动。

## D2 「UNKNOWN 时间证据」不能靠编时间解决

- 东财/新浪日级接口只返回 `trade_date`（`source_available_at` 就是日期串），不可能拿到真实发布时刻；硬编 `T15:00`/`T18:00` 都是伪造 PIT。
- 采用「分层 + 区间」：`provider_date_only` 时下界=当日 15:00 交易所收盘（数据不可能在收盘前完成），上界=首次观察时刻；`observed_only`（板块日级无任何时间）两界都是首次观察；`provider_full_timestamp` 才给精确时刻。
- 既有 `source_time_quality` / `availability_basis` 字符串**保持不变**，新 tier 并存，避免破坏 `test_live_mode_collects_...` 等旧断言。

## D3 刷新把首次观察覆盖了（实测发现）

- 从 `runtime-data` 读 `fund_flow_daily`：被本轮刷新的 sz000032 全部 120 行历史 `collected_at` 都是 `2026-12-30T11:04:13+08:00`，包括 2026-07-07 的数据；`source_available_at` 同样被写成该时刻。
- 原因：刷新 symbol 时整段替换该 symbol 历史，`collected_at`/`source_available_at` 一律用本次 `now`。
- 修复：刷新前按 `data_date` 收集旧行最早观察（`first_observed_at` 或旧 `collected_at`），新行 `first_observed_at = min(旧, 本次)`，`last_observed_at = 本次`，`collected_at` 仍为最近采集；date-only 的 `source_available_at` 取 `first_observed_at`。旧行没有 `first_observed_at` 时以旧 `collected_at` 继承，不追改历史数值。

## D4 窗口质量只做描述统计，不碰判定

- 既有 `status`/`net_amount`/`direction`/`net_pct_of_turnover` 是多处消费方（U19、U26、窗口测试）的既定口径，绝不可动。
- 新增字段都从同一批 `sample` 计算：首尾日、日均、OLS 斜率、前后半段日均差（阈值 = 窗口日均绝对净额 5%，防数字噪声被说成「加速」）、成交额覆盖。`horizon_alignment` 只做两两 `direction` 比较。
- 教训：`{str(n) for n in windows}` 排序会把 `"10"` 排到 `"3"` 前面，标签变 `10d_vs_3d` 丢了 `3d_vs_10d`；改为按 `int` 排序（新增测试抓到）。

## D5 多源校验的边界：只比符号与同源字段

- 两个源单位不同（东财 CNY vs 新浪 `provider_native_unverified`），任何加减除都是错的；因此 `sign_only_no_arithmetic`，且 `amount_unit_verified=false`。
- 内部一致性用东财自带三字段 `main_net` 对 `large_net + super_net`（真实数据 4682 行 100% 相等），只计数不改行。
- 换源检测：`provider_by_symbol` 与上轮比对写入 `provider_switches`——换源等于换口径，窗口数值不可跨源比较，必须可见。

## D6 板块联动：复用读取器 + 硬上限 + 只比方向

- 不新写板块抓取器：复用 `eastmoney_sector_fund_flow_snapshot`（块名→代码）、`eastmoney_sector_fund_flow_history`（日级）、`eastmoney_stock_industry_board`（个股行业）、`classify_sector_flow_alignment`（最新日呼应）。
- 请求预算：`sector_history_fetch_limit=2`、`sector_industry_lookup_limit=2`，另 1 次板块列表，全部有界；每块只留 30 行，避免事实文件膨胀（fund_flow_daily 7202 行已 ~680KB gz）。
- **测试怕联网**：既有 U13 测试会真调 `analyze`，新外呼若在 test 模式发起会让 CI 依赖外网。定为仅 `mode=="normal"` 且非回放发起，test/回放只读缓存；用 `normal_mode=True` + 打桩测试覆盖真实抓取路径。
- 只比方向：板块净额是整块合计、个股净额是单股，量纲不可混；输出 `window_direction_alignment` 与 `latest_day_alignment`，不产量化占比。

## D7 接线时踩的两个小坑

- `optional_facts` 加新 kind 后 `tests/test_optional_facts.py` 的期望元组要同步（既有测试硬编码）。
- 漂移审计 `tests/test_unit_health_dashboard.py` 用正则找 `facts.read_fact("kind"` 字面量；用常量 `SECTOR_FACT_KIND` 传入会报 `declared_not_read`。改为字面量调用即可，不改审计器。

## D8 状态分层与遗留

- 已落地 ≠ 自然运行已产出：下一次自然 U13 前 `sector_boards_covered=0`、`boards_known` 未满、多源符号样本极少均为如实 UNKNOWN，不补 0。
- 仍未实现：真实主力账户资金、历史筹码、板块 taxonomy 跨供应商全量映射、板块成分股横截面历史。
- 回滚点：本段只新增字段与 1 个新 fact kind；如新 fact 体积或请求时长异常，可将 `sector_linkage_enabled` 置 false 关闭外呼，个股资金事实与窗口不受影响。
