# U15/U29 PIT 与数据资格边界文档化 + 静态守卫（阶段3 第10条）

**日期**：2026-12-28（19:35–19:55 第十六段）
**基线**：main `ced7a10a`（PR #263 合并后）

## 一、做法

先验代码、再写文档：逐一核对 U15/U29 现有 PIT 守卫实现，确认无代码缺口后，把边界固化为权威文档 `docs/pit_data_qualification.md`（规则ID `PIT_DATA_QUALIFICATION_BOUNDARY_001`）+ 静态守卫测试 8 条。

## 二、调研结论（事实）

- U15 PIT 守卫已完整：`core/sources.py::global_news` — as_of cutoff、future_item_count / unknown_time_item_count 隔离、`_news_datetime` 默认拒 naive（allow_naive=False）、date-only 按上海当日 23:59:59 EOD、逐源状态（ok/temporal_filtered/empty/failed/invalid_feed）、字段最小化。
- U29：`data/research/u29_st_lifecycle_events.json` 状态 `research_only_not_pit_complete`；事件 first_public_at/collected_at/system_discovered_at/system_consumed_at 均 UNKNOWN；三轴分离（法律状态/整改履约/经营质量）；只复用共享事实池与其他单元公开摘要。
- **无代码缺口**——本条是文档化 + 静态固化（防未来回归悄悄放宽）。

## 三、困难与解决

1. **本地 main 落后导致 PROGRESS edit 锚点失败**：git pull 被中断后本地 HEAD 仍停在 4cdd1afd，而 PR #263 已在远程合并 → edit oldText 匹配不上。**解决**：先 `git merge --ff-only origin/main` 同步本地再编辑——"断点续传"后要先核对本地 HEAD 与 origin/main 一致。
2. **时区断言错误**：`_news_datetime` 返回 tzinfo 是 `UTC+08:00`（固定 offset timezone）而非 `Asia/Shanghai`（ZoneInfo）——**解决**：断言用 `UTC+08:00`；教训：写断言前先实测值，不要假设时区对象类型。

## 四、成功案例

- 716 tests OK；静态守卫把 5 类守卫固定住：文档关键节存在、白名单存在、as_of 参数存在、naive 拒绝、date-only EOD、U15 传 replay.as_of、U29 数据集状态、事件 UNKNOWN 标注。
- 可复用：**"边界文档 + 静态守卫测试"双件套**——文档说清语义，测试防回归；两者同 PR 落地。
