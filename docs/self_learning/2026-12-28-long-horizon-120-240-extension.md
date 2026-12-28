# 120/240 日长周期评估扩展（阶段3 第12条）

**日期**：2026-12-28（20:10–20:35 第十八段）
**基线**：main `302b9b05`（PR #265 合并后）

## 一、做法

评估窗口原为三处重复常量 `HORIZONS = (3,5,10,20,60)`（u24/u25/u26）。改为单一源 `core/horizons.py`（`HORIZONS=(3,5,10,20,60,120,240)`、`MATURITY_HORIZON=60`），三单元 import，并清理硬编码 `"60"` 查找。

## 二、关键设计决策（保行为）

1. **matured 口径不变**：`case_status`/`matured` 仍按 60 日 complete 判定（`MATURITY_HORIZON`）——扩展 horizon 不应改变既有门控语义，否则下游 matured 计数/筛选会突变。
2. **长周期默认 pending**：`_evaluate_case` 用 `expected_days[:horizon]`，长度不足即 `pending/insufficient_future_trading_days`——120/240 在数据积累到位前自然 pending，不补造。
3. **u24 白名单必须动态化**：u24 有一处 `if str(horizon) in {"3","5","10","20","60"}` 过滤，不改会把 120/240 静默丢掉（写了却看不到）——改为 `{str(h) for h in HORIZONS}`。

## 三、困难与解决

- **隐藏的硬编码点**：`outcomes["60"]` / `.get("60")` 共 6 处（u24 2 处、u26 4 处），grep 才找得到——**解决**：用 MATURITY_HORIZON 替换后加守卫测试断言源码不含 `["60"]`/`.get("60")`，防再硬编码。
- **日历/年份覆盖**：`_expected_trading_days_after` 只算到 `as_of`（今天），不会因 240 日跨年去读未来年份日历——确认无风险。

## 四、成功案例

- 724 tests OK；4 条新测试（窗口值/三单元同一对象/无硬编码 60/61 bars 时 120+240 pending 且 matured 仍为 matured）。
- 可复用：**扩展共享常量时，先找"语义边界点"（matured 口径）和"白名单过滤点"**——前者固定不随扩展改，后者必须跟着扩展，否则静默丢数据。
