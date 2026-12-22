# 架构与契约（v2）

## 1. 分层

```
┌────────────────────────────────────────────┐
│ 业务单元 units/（27个，各自独立）              │
│  私有: data/units/<uid>/state.sqlite       │
│  自有: data/units/<uid>/exports/            │
└──────────────┬─────────────────────────────┘
               │ 按需直接读取其他单元 exports
┌──────────────▼─────────────────────────────┐
│ 共享采集池 data/shared_pool/                │
│  facts/<kind>/<date>/*.json 公共原始事实     │
└──────────────┬─────────────────────────────┘
               │ 按需读取；miss 时各自补采
┌──────────────▼─────────────────────────────┐
│ 公共基座 core/（零业务判断）                  │
│  clock/calendar/httputil/sources/features/  │
│  facts/unit_exchange/store/unit              │
└────────────────────────────────────────────┘
```

## 2. 硬性契约

1. **单元独立性**：单元可单独运行；失败不影响他人；无中央调度；registry 仅用于命令行定位。
2. **共享采集池契约**（core/facts.py）：只保存市场实时/历史行情、资金、公告、政策、行业、题材等公共原始采集事实；不保存各单元整理后的研究结论、候选、观察或推荐汇总。
3. **单元直连契约**（core/unit_exchange.py）：每个单元把主动开放给其他单元的整理成果保存在自己的 `data/units/<uid>/exports/`；接收单元按提供方 unit_id 直接读取，不经过 shared_pool。每个单元仍保有完整私有资料与业务状态；未导出的资料不对其他单元开放。U08 不导出持仓或私有结果。发布失败不阻塞业务。
4. **事实契约**（core/facts.py）：
   - fact 必带 kind / data_date / collected_at / source_timestamp（缺失写 "missing"）/ quality；
   - 事实一旦写入不可修改（追加式），供回放与防未来函数；
   - evidence 里保存 fact_ref（kind+date+file），复盘按引用还原当时证据。
5. **事件契约**（core/store.py）：
   - box ∈ raw/pending/watch/candidate/recommend/track/risk/failed/exit/reentry/history（+系统箱 runlog/rulever）；
   - risk/history 为旁挂箱（status=sidecar，不参与升降级）；
   - 状态机：first_entry / stay / upgrade / downgrade / exit / reentry；raw 每个标的只记一次；
   - 唯一键 (run_id, unit_id, strategy_id, symbol, box)；
   - 禁止 UPDATE/DELETE events。
6. **运行契约**（core/unit.py）：
   - 单实例锁（flock）；expected_phases 时段校验（ignore_phase 可强制）；
   - analyze() 返回 status / boxes / coverage(必填) / publish(可选，写入本单元 exports) / notes；
   - mode=normal|test：生产/测试完全隔离（库、共享 facts、单元 exports 分开）；
   - 回执与 selfcheck 全部落库。
6. **私有数据红线**：用户持仓（U08）、任何凭证，不进仓库、不进共享池。

## 3. 时间三分离

- `data_date`：数据归属交易日；
- `source_timestamp`：源时间（无则 "missing"，禁止编造）；
- `collected_at`：采集时间。
所有时间统一 Asia/Shanghai（core/clock.py）。交易日与时段判定走 `core/calendar.py`：本地缓存日历（data/calendar/，随仓入库）+ 人工 override，覆盖法定节假日、调休与周末；日历缺年份时保守休市，不猜测开市。

## 4. 命令行

见 README.md。`--test` 测试模式；`--force` 忽略时段。

## 5. 扩展单元的步骤

1. `units/uXX_name.py` 继承 UnitBase，写 analyze()；
2. registry.py 注册；
3. `python3 cli.py run uXX --test` 验证 → `--test` 通过后再生产运行；
4. selfcheck 通过 → 更新 PROGRESS.md → 提交推送。


## 7. 共享采集池与单元独立资料库：双层并存契约

### 7.1 共享池是公共数据服务，不是业务入口或审批门

- 共享池集中沉淀可公开、可复用的公共原始事实（行情、指数、板块、资金、公告、政策、行业资料等），统一记录 source、source_timestamp、data_date、collected_at、quality 和 fact_ref。
- 各单元可优先读取共享池的新鲜事实以减少重复采集；共享池未命中、过期、缺字段或来源不适合该单元时，单元可以直接调用自己的数据源、模型/研究接口或专用采集流程，自行补采并继续工作。
- 共享池不得拒绝单元的特殊数据需求，不得要求先运行某个供给单元，不得成为单元启动、分析、评分或保存的前置门槛。
- 单元自行采集到适合公共复用的事实时，可以选择写入共享池；不适合公开或仅对本单元有用的资料，留在本单元私有资料区。写入共享池不是强制动作。
- 单源失败、共享池不可用或发布失败，只能影响对应数据覆盖率/质量提示，不得阻塞单元其他数据源、独立判断或私有保存。

### 7.2 每个单元拥有自己的永久资料与研究历史

每个 `data/units/<uid>/` 是该单元自己的持久工作区，包含但不限于：
- `state.sqlite`：本单元独立的观察、候选、推荐、风险、状态转移、运行回执与来源健康历史；
- 单元专用案例库、研究笔记、原始采集资料、模型研究结果、配置和其他长期文件；
- 本单元专用的来源清单/采集参数/证据索引（不得把其他单元的私有数据库当作捷径）。

这些资料由所属单元创建、维护和读取。其他单元不能覆盖或删除。公共原始事实可进入 shared_pool/facts；整理后的研究成果若需供其他单元使用，由所属单元主动放入自己的 exports，接收方直接读取，不经过共享池。

### 7.3 公开输出与私有资料严格分开

- `facts`：公共原始事实，供所有单元按需复用。
- `data/units/<uid>/exports`：所属单元主动开放的整理成果，其他单元按需直读；不属于共享池。
- `data/units/<uid>` 其余资料：所属单元自己的完整业务状态和私有研究资料；其他单元不得越权直读。
- U08 Position-T 的真实持仓、成本、数量及其私有配置/状态永不进入公共 Runner、共享池或 runtime-data。

### 7.4 云端持久化要求

GitHub Actions runner 是临时环境，单元自己的资料不能只留在 runner 本地。非 U08 的长期私有研究文件必须通过显式审查的 `PRIVATE_ARTIFACTS` 清单进入 runtime-data 中转，并在下一次运行 restore；不做任意目录全量上传，避免凭证、测试文件或未审查内容泄漏。每增加一种单元专用持久文件，必须同时增加清单项和快照回归测试。测试目录、测试库、日志、锁文件与 U08 全部排除。

### 7.5 无共享依赖的降级规则

单元可把共享池作为首选缓存，但不能把“共享池没有数据”直接等同于“本单元不能运行”。正确流程是：读新鲜共享事实 → 缺失/过期时由本单元专用来源补采 → 补采成功后按需发布公共事实 → 补采失败时记录 coverage/原因并以 partial 或 insufficient_data 结束本单元自己的任务。不得等待 U14 或任何其他业务单元。


## 8. 共享采集池与单元直连成果的边界修正（2026-12-22）

- `data/shared_pool/facts/` 只保存前期采集的公共原始信息与证据快照，不保存各业务单元整理后的候选/观察/推荐/研究报告汇总。
- 每个单元自己的整理成果留在 `data/units/<uid>/`；其中 `exports/` 是该单元主动开放的跨单元接口，不是共享池。接收方通过 `core.unit_exchange` 直接指定提供方读取。
- U07、U09、U10、U16–U27 中需要跨单元资料的消费者按需直连相关来源单元；不需要先把所有成果搬到共享池。
- U08 Position-T 不发布 exports，也不允许其他单元读取其 exports；真实持仓、成本和数量仍然私有。
- runtime-data 分别保存各单元的 state.sqlite、生产 exports、经审查的私有长期文件，以及共享采集池 facts；不再保存 shared_pool/outputs。


## 9. 共享池双份资料与多 AI 长期协作（2026-12-22，最新业务蓝图）

- 各单元自己的 data/units/<uid>/ 是整理成果主存储；共享池 facts/ 保存公共原始事实。
- 对单元主动开放的正式 exports，除保存在提供方 exports 外，还复制一份到 shared_pool/outputs/<uid>/ 作为第二信息来源、故障备用和未来外部 AI 只读资料入口。共享副本不转移资料所有权，不是单元间直连的强制中转。
- 旧 shared_pool/outputs 资料恢复时复制到各自 exports，原共享池文件继续保留；snapshot 同时中转单元主副本和共享池备份副本。U08 与测试产物始终排除。
- 外部 AI 后续只读取获准共享资料；不同 AI 的逻辑、候选、入选/排除依据和实际结果分开归档，不自动覆盖小艺单元结论。
- 当前仅明确长期目标并实现公开 exports 的双份保存基础；外部 AI 只读视图、独立研究提交/收件、完整自我学习与自动修复尚未实现。
- 当前优先让独立业务单元运行，不引入中央调度、中央调控、统一决策、全局治理或全局门禁。
