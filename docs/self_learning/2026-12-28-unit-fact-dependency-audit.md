# S-08① 单元-事实依赖矩阵只读审计（ci/unit_fact_dependency_audit.py）

**日期**：2026-12-28（19:10–19:25 第十四段）
**基线**：main `2a99c57d`（PR #261 合并后）

## 一、问题

2026-12-28 cross_source_sampled 改动需要人工 grep 定位消费方（u13、run_group）。S-08① 将"单元→共享事实"依赖图变成一条命令。

## 二、实现

- 静态扫描 `units/*.py`：`facts.read_fact("kind")` 字面量 + `facts.read_fact(f"prefix_{var}")` 动态模板；提取 `uses_facts` 声明。
- 输出：`consumers_by_kind`（事实种类 → 消费单元列表）+ 每单元 drift（declared_not_read / read_not_declared）。
- `--drift-only` 只列漂移；只读、退出码恒 0、动态模板单独列不计漂移。

## 三、首次运行发现（有价值）

31 单元中 5 个存在 read_not_declared 漂移：u05_ecosystem（indexes）、u11_theme_sentiment（boards_*）、u13_fund_flow（fund_flow_daily）、u14_market_feed（market_all/market_kline_daily/market_kline_minute_index）、u17_auction（market_all）。

**决策：只报告不擅改声明**——`uses_facts` 被 `core/unit.py::selfcheck()` 用作新鲜度硬检查（声明即要求 fact 存在，否则 selfcheck ok=False），补全声明会改变自检行为。修声明属行为调整，需单独评估。

## 四、困难与解决

1. **动态 f-string 调用的静态提取**：`f"boards_{kind}"` 无法静态展开成具体 kind——**解决**：单独列为 dynamic_kinds（`boards_{kind}`），不混入字面量、不计漂移（避免误报）。
2. **声明修正的副作用**：发现 drift 后"顺手修"会改 selfcheck 行为（声明即硬检查）——**解决**：只报告 + 记录待评估，改动留待单独评估。

## 五、成功案例

- 708 tests OK；首次运行即暴露 5 单元声明漂移（工具价值实证）。
- 可复用结论：**审计工具发现的问题不一定要顺手修**——先判断修复是否改变行为（本例 uses_facts→selfcheck 硬检查），行为调整另开议题。
