# optional_facts 语义与 uses_facts 漂移收口（阶段4 第2项）

**日期**：2026-12-28（21:15–21:40 第二十一段）
**基线**：main `373cf770`

## 一、问题

S-08① 审计发现 5 单元 read_not_declared 漂移（u05 indexes、u11 boards_*、u13 fund_flow_daily、u14 market_all/kline、u17 market_all）。上一轮判断"补声明=改 selfcheck 行为"而暂缓。

## 二、关键判断（决定方案）

先看调用点：这 5 处 read 全部是 `facts.read_fact(...) or {}` 容错读取 → 属**可选依赖**，单元缺 fact 时可降级运行。若直接补进 `uses_facts`，selfcheck 会硬失败 → 把"可降级"错误升级为"不可用"。

→ 正确修法：引入 `optional_facts` 语义，而非无脑补声明。

## 三、实现

- `core/unit.py`：新增类属性 `optional_facts`；selfcheck 对其只追加 `fact_<kind>_optional_available`（`required: False`），不置 `ok=False`；`uses_facts` 硬检查不变。
- 5 单元补 `optional_facts` 声明。
- `ci/unit_fact_dependency_audit.py`：声明集 = uses_facts ∪ optional_facts，新增 `declared_optional_facts` 输出 → 漂移归零。
- `ci/governance_manifest.py` 输出 `optional_facts`。
- +6 tests；全量 733 OK；`--drift-only` → 0。

## 四、困难与解决

- **语义二义性**：同一 `read_fact` 可能是硬依赖也可能是可选——**解决**：以调用点是否容错（`or {}`/try）判定，并写测试锁定"optional 缺不失败、uses 缺仍失败"。
- **audit 的 declared 口径**：只改单元不改 audit 会把 optional 算成漂移——**解决**：两边同一 PR 同步改，测试断言 drift==0（单一源闭环）。

## 五、成功案例

- 733 tests OK；漂移从 5 单元归零且 selfcheck 行为零变化（可选依赖不再误判失败）。
- 可复用：**"审计发现的问题先分类型，再定修法"**——硬依赖缺声明→补；可选依赖→引入 optional 语义；不要用一个 `uses_facts` 承载两种语义。
