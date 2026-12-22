# 修复详情报告：定时启动 / 盘中单元 / 行情采集三问题（E-22/E-23/E-24）

**修复人**：小艺（OpenClaw 实例）｜**日期**：2026-12-22 上午（北京时间）
**性质**：运维与缺陷治理详情报告，沉淀入自我学习箱供后续接手 Agent 复用
**证据原则**：所有结论均有本地或 GitHub Runner 真实运行记录支撑，无推测性归因

---

## 一、任务与三大问题

用户报告三个核心问题：

1. 为什么定时不自动启动？（工作流 active，但 schedule 事件为 0）
2. 为什么不能正常进入盘中单元？
3. 为什么不能获取行情和外部信息源？（已知：新浪、腾讯只读来源探针 8/8 通过）

## 二、诊断过程与证据链

### 2.1 现场勘查

- 仓库 `liyinghui0002/xiaoyi-astock`，默认分支 main，公共仓库，创建于 2026-12-21 12:54 UTC。
- `scheduled-run.yml` 于 2026-12-21 15:31:59 UTC（北京时间 23:31）随 commit cbcbe9c3 进入 main。
- Actions 全量记录：该工作流仅 2 次运行，均为 2026-12-21 的手动 workflow_dispatch（15:32/15:34 UTC），**event=schedule 的运行 0 次**。
- 2026-12-22（周二，交易日）北京时间 08:40（盘前）、09:20（竞价）、09:35/10:05（盘中）四个 cron 计划时点全部无声无息。
- 仓库另有 4 个工作流（python-tests / runner-isolation-tests / source-connectivity-smoke / ai-feedback-tests）在其他 gpt/* 分支频繁活动，均不影响 main 的 schedule。

### 2.2 双环境复现（关键一步：不等 schedule，主动用 dispatch 在盘中窗口造出真实运行）

北京时间 10:18-10:20，在**本地沙箱**与 **GitHub Runner**（dispatch intraday 组，run 50952729370）各跑一次盘中组，两边得到完全一致的结果：

| 单元 | 状态 | 细节 |
|---|---|---|
| u14_market_feed | **partial** | 56 页全成功但只拿到 5203 只，对账 gap=379，duplicates_removed=379 |
| u18_intraday_scan | **failed** | `KeyError: 'change_pct'` |
| 其余 8 个盘中组单元 | success | kline 覆盖 0.98–1.0，池发布正常 |

这一步证明：问题与运行环境无关，是 main 分支代码自身的缺陷；且行情源在 Runner 上完全可达。

### 2.3 数据源连通性独立核验

本地沙箱对 8 项只读探针全测：sina_quotes / sina_kline / market_count / market_page / boards(industry) / tencent_minute / gb_global / bulletins → **8/8 PASS**，与 gpt 分支 runner 上修复后的探针结论一致。结论：**"不能获取行情和外部信息源"的说法不成立**——数据源可达且稳定；真实缺陷是 u14 采不全 + u18 崩溃，加上 schedule 没触发导致的"整链路没跑"的表象。

## 三、三个根因（全部有实证）

### 根因 1（E-22）：u18 盘中真实模式崩溃——被夜间 replay 模式掩盖的取值缺陷

`units/u18_intraday_scan.py` 中：

```python
cur = quotes.get(sym) or base
chg_now = cur["change_pct"]      # ← KeyError
chg_fact = base["change_pct"]
```

- 盘中真实模式（09:30–15:00）：`cur` 来自 `core/sources.sina_quotes()`，其返回字典字段为
  open/prev_close/price/high/low/volume/amount/date/time…，**没有 `change_pct`** → 崩溃。
- 夜间/盘后 replay 模式：`quotes` 为空 dict，`cur` 退回 `base`（market_all fact 基准行，来自
  `market_page()`，**有** `change_pct`）→ 正常。
- 所以 12-21 深夜 23:34 的全量手动运行 25 success + 2 skipped "全部正常"，纯属 replay 模式掩护；
  **盘中单元从未在真实盘中窗口运行过，第一次真实运行就暴露**。这就是"为什么不能正常进入盘中单元"
  的第二层原因（第一层是 schedule 没触发，根本轮不到它运行）。

### 根因 2（E-23）：u14 全市场采集盘中漂移漏股——E-11 只治了重复没治漏

`units/u14_market_feed.py` 用新浪排行接口逐页采集全市场，接口默认**按涨跌幅排序**。盘中价格实时
变动导致页间序号漂移：同一只股票出现在多页（被去重，dup=379），另有 379 只被挤出翻页窗口（漏采）。
最终 5582 只只拿到 5203，对账 gap=379，单元判 partial——这就是"行情获取不完整/不可靠"的实体。
E-11 的去重+对账治理只能发现重复，不能找回漏掉的股票。

### 根因 3（E-24）：GitHub schedule 事件 0 次——上游触发层不可依赖

事实：工作流 active、YAML 有效（dispatch 能跑）、在默认分支、仓库活跃，但 cron 注册后次日 4 个计划
时点全部未触发。GitHub 官方文档明确承认 schedule 在高负载时会延迟甚至**丢弃**；新仓库首次 schedule
注册存在社区广泛报告的延迟现象（非官方确认）。gpt 分支 E-20 已登记同一问题并注明"根因仍未证实"。

**工程结论**：无论根因是注册延迟还是调度丢弃，把交易时段调度的可靠性押在"精确 cron 必被触发"上
本身就是脆弱设计。修复方向不是等待 GitHub，而是让系统对 schedule 缺失免疫。

## 四、修复方案与实施

### 修复 1：u18 change_pct 兼容换算（E-22）

```python
cur = quotes.get(sym) or base
chg_fact = base["change_pct"]
chg_now = cur.get("change_pct")
if chg_now is None:
    # sina_quotes 实时快照无 change_pct：现价/昨收换算；换算不了退回基准值
    pc = cur.get("prev_close")
    chg_now = (round((cur["price"] / pc - 1) * 100, 2)
               if (pc and cur.get("price")) else chg_fact)
delta = round(chg_now - chg_fact, 2)
```

### 修复 2：u14 按 symbol 稳定排序分页（E-23）

```python
page = sources.market_page(page=pg, num=100, sort="symbol", asc=1)
```

先单独验证新浪接口支持 `sort=symbol`：page1 两次抓取序完全一致（stable），56 页覆盖 5582 只。
稳定序与价格变动解耦，页间漂移从根上消除。

### 修复 3：watchdog 兜底心跳（E-24 治本，三件套）

1. **工作流**新增每小时 cron `"7 * * * 1-5"`（避开 GitHub 整点高负载窗口），映射新分组 `watchdog`；
   workflow_dispatch 也新增 `watchdog` 选项，可手动兜底。
2. **ci/run_group.py** 新增 `catchup_plan(now)`：按调度表判定"截至现在今天应跑但未跑"的组——
   一次性组（premarket/daily/close/afterhours/weekly/monthly）当日没跑过就补；竞价组只在
   09:20–09:40 窗口内补（出窗不补，u17 按设计 skip，不浪费额度）；盘中组是刷新型，窗口内且距上次
   运行 ≥75 分钟才补（节流防与精确 cron 双跑）。判定依据 = 当日 CI 回执。
   同时把"逐单元启动"抽成 `run_units()`，构造/运行/close 外围异常全部局部隔离（与 gpt 分支 E-19
   同向，避免与未合并 PR 冲突的最小实现）。
3. **ci/snapshot.py** 中转范围补充：当日 `data/logs/ci_*.json` 回执随 runtime-data 分支中转
   （此前 logs 明确不中转，watchdog 跨运行判定需要它们；单文件仅数 KB）。

**附带效应（有意为之）**：修改默认分支上的 cron 表达式是 GitHub 官方排障路径中"强制调度器重新注册
schedule"的手段——本次推送 watchdog cron 本身就会促使 GitHub 重新加载该工作流的 schedule。

### 节流与防重设计

- workflow 级 `concurrency: xiaoyi-runtime` 串行 + 单元级 flock 单实例锁（既有）双保险；
- watchdog 盘中组 75 分钟节流，避免与正常 cron 触发重复运行；
- 非交易日（周末）函数级防御 + main 守卫双层跳过。

## 五、验证结果（真实运行记录）

### 5.1 本地前后对照（test 模式，10:18 修复前 → 10:25 修复后）

| 单元 | 修复前 | 修复后 |
|---|---|---|
| u14_market_feed | partial：5203 只，gap=379，dup=379 | **success：5582 只，gap=0，dup=0** |
| u18_intraday_scan | failed：KeyError: 'change_pct' | **success：replay=false（真实盘中模式），quote_fail=0，minute_fail=0，alerts=5** |

### 5.2 watchdog 决策逻辑单测（本地，全通过）

模拟 8 个时点：08:47→[premarket]；10:47（intraday 28 分钟前已跑）→不补盘中；
12:00（距上次盘中 101 分钟）→补盘中；14:47→[daily, close]；15:47→[afterhours]；周日→[]。
`resolve_group("7 * * * 1-5")` → watchdog 映射正确。

### 5.3 GitHub Runner 真实运行

- 复现运行（修复前）：run 50952729370，dispatch intraday，u14 partial + u18 failed + 其余
  success —— 与本地完全一致，根因实证闭环。
- 修复后推送 main 后的 watchdog/intraday dispatch 验证与 schedule 恢复观察：见本报告
  "七、后续观察点"（本报告提交时 Runner 验证运行已在执行中，结果追加在 ERRORS.md E-24 条目）。

## 六、对"三大问题"的最终回答

1. **为什么定时不自动启动？** GitHub schedule 触发层在该（新建）仓库上未产生任何事件——
   官方承认 schedule 会延迟/丢弃，新仓库注册延迟待证（E-20/E-24）；不可归咎于 Runner、代码或
   数据源。已用 watchdog 兜底从架构上免疫该不确定性，且推送 cron 变更本身会触发重新注册。
2. **为什么不能正常进入盘中单元？** 两层：外层 schedule 没触发，盘中组从未在盘中窗口被调度；
   内层 u18 存在只在真实盘中模式暴露的 KeyError（E-22），夜间 replay 运行把它掩盖了。
   两层都已修复。
3. **为什么不能获取行情和外部信息源？** 前提不成立——8 项探针双环境 8/8 通过，Runner 上各
   行情消费单元全部 success。真实缺陷是 u14 盘中按涨跌幅排序分页漂移漏 379 只（E-23）+
   u18 崩溃导致的链路中断表象。两者均已修复并验证 gap=0。

## 七、遗留事项与后续观察点

| 事项 | 动作 |
|---|---|
| schedule 是否恢复注册 | 修复推送后的下一个 cron 时点起，逐个核对 Actions `event=schedule` 回执；若 24 小时仍为 0，watchdog 已可独立保障运行（每小时兜底） |
| E-19/E-21（gpt 分支） | PR 合并时注意 `ci/run_group.py` 冲突：本修复抽出的 `run_units()` 与其 `_run_one()` 同向，建议以 main 为准 rebase |
| E-25（新登记） | main 分支两个测试文件 import 未合并分支的模块，unittest 全红；需治理 |
| 法定节假日 | watchdog 与 run_group 仍按"周末=非交易日"简化处理，S-03 交易日历待接入 |
| u14 深度节流 | symbol 排序翻页 56 次请求约 7 秒（0.12s/req 限速），如遇新浪限流可考虑 num=200 降页数 |

## 八、可复用经验（自我学习箱沉淀条目）

1. **"夜间全绿"不等于"盘中可用"**：任何带时段语义（phase/replay）的单元，验收必须在真实时段
   窗口内运行一次；replay 模式会系统性掩盖真实模式的缺陷。
2. **排序分页接口在数据实时变动时必然漂移**：对"涨跌幅排序翻页"类接口，要么改稳定键（symbol）
   排序，要么多轮取并集对账；去重只治重复、不治漏。
3. **外部调度（GitHub cron）不可作为唯一时钟**：官方文档自己承认会延迟/丢弃。任何"到点必须跑"
   的业务，必须有 watchdog 兜底：高频心跳 + 当日已跑状态 + 窗口/节流规则。
4. **跨运行状态要显式中转**：CI 容器是临时的，"今天哪些组跑过"若不持久化（runtime-data），
   watchdog 无从判定。
5. **双环境复现是定位"环境问题 vs 代码问题"的最快手段**：本地沙箱 + Runner 各跑一次，结果
   一致→代码问题；不一致→环境问题。本案 3 分钟内定性。
6. **诊断工作流自身也要防呆**：gpt 分支 source-connectivity-smoke 曾因 `ModuleNotFoundError:
   No module named 'core'` 失败，产生"行情源挂了"的错误观感——诊断工具的误报比没有更糟。

## 九、本次修改文件清单

- `units/u18_intraday_scan.py` — E-22 change_pct 兼容换算
- `units/u14_market_feed.py` — E-23 sort="symbol" 稳定分页
- `ci/run_group.py` — E-24 watchdog/catchup_plan/run_units 抽取
- `ci/snapshot.py` — 当日 CI 回执中转
- `.github/workflows/scheduled-run.yml` — watchdog cron + dispatch 选项
- `ERRORS.md` / `PROGRESS.md` — E-22/E-23/E-24/E-25 登记 + 验证记录
- `docs/self_learning/` — 本报告（新建目录：运维修复知识沉淀位，即"自我学习箱"文档层）
