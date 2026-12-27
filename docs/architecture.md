# 架构与契约（v2）

## 1. 分层

```
┌────────────────────────────────────────────┐
│ 业务实现 units/（29个稳定ID，归属6个逻辑责任域） │
│  私有: data/units/<uid>/state[.test].sqlite │
└──────────────┬─────────────────────────────┘
               │ 只读 facts / 发布 outputs
┌──────────────▼─────────────────────────────┐
│ 共享信息数据池 data/shared_pool/            │
│  facts/<kind>/<date>/*.json  公共事实(可回放) │
│  outputs/<uid>/latest.json + events.jsonl   │
└──────────────┬─────────────────────────────┘
               │ 取数
┌──────────────▼─────────────────────────────┐
│ 公共基座 core/（零业务判断）                  │
│  clock/httputil/sources/features/facts/    │
│  pool/store/unit                            │
└────────────────────────────────────────────┘
```

## 2. 硬性契约

- **最短协作路径**：公共事实只走`core.facts`，单元公开摘要只走`core.pool`；消费者只读，禁止写回其他单元的业务决定。缺失/过期事实只影响本单元对应证据质量和局部降级，不阻塞其他单元。

1. **单元独立性**：单元可单独运行、独立评分与发布；失败不影响他人。schedule registry只编排运行阶段/执行顺序，不拥有业务评分、否决或推荐权；不设置中央业务门禁。registry.py仅用于命令行定位。
2. **池契约**（core/pool.py）：
   - `publish(unit_id, payload)` → `outputs/<uid>/latest.json` + `events.jsonl`（追加式）；
   - 任何单元/复盘/展示只允许 `read_output()/read_all_outputs()` 读取，禁止写别人的 outputs；
   - 发布失败不阻塞业务（返回 False 并记入回执）。
3. **事实契约**（core/facts.py）：
   - fact 必带 kind / data_date / collected_at / source_timestamp（缺失写 "missing"）/ quality；
   - 事实一旦写入不可修改（追加式），供回放与防未来函数；
   - evidence 里保存 fact_ref（kind+date+file），复盘按引用还原当时证据。
4. **事件契约**（core/store.py）：
   - box ∈ raw/pending/watch/candidate/recommend/track/risk/failed/exit/reentry/history（+系统箱 runlog/rulever）；
   - risk/history 为旁挂箱（status=sidecar，不参与升降级）；
   - 状态机：first_entry / stay / upgrade / downgrade / exit / reentry；raw 每个标的只记一次；
   - 唯一键 (run_id, unit_id, strategy_id, symbol, box)；
   - 禁止 UPDATE/DELETE events。
5. **运行契约**（core/unit.py）：
   - 单实例锁（flock）；expected_phases 时段校验（ignore_phase 可强制）；
   - analyze() 返回 status / boxes / coverage(必填) / publish(可选) / notes；
   - mode=normal|test：生产/测试完全隔离（库与池目录都分开）；
   - 回执与 selfcheck 全部落库。
6. **私有数据红线**：用户持仓（U08）、任何凭证，不进仓库、不进共享池。

## 3. 时间三分离

- `data_date`：数据归属交易日；
- `source_timestamp`：源时间（无则 "missing"，禁止编造）；
- `collected_at`：采集时间。
所有时间统一 Asia/Shanghai（core/clock.py）。

## 4. 命令行

见 README.md。`--test` 测试模式；`--force` 忽略时段。

## 5. 扩展单元的步骤

1. `units/uXX_name.py` 继承 UnitBase，写 analyze()；
2. registry.py 注册；
3. `python3 cli.py run uXX --test` 验证 → `--test` 通过后再生产运行；
4. selfcheck 通过 → 更新 PROGRESS.md → 提交推送。


## 7. U28 研究单元边界

U28 使用自己的私有状态库和输出，不读取其他单元私有库；输入仅为公共 market_all 事实与日K源。当前作为研究版单元注册并可独立运行，但暂不加入 ci/run_group.py 的生产分组。其扫描上限、日K覆盖和数据缺口必须在 coverage 中报告；信号仅表示量价行为观察，不代表真实主力账户或确认吸筹。


## 8. 跨仓库职责识别（AI 接手必读）

- `xiaoyi-astock` 是小艺选股业务主仓；仓库公开属性不代表它自动承担整个系统的公共控制职责。
- 每项跨仓库任务必须分别核实：业务/源码仓、workflow/控制仓、实际 Runner、状态/数据/结果位置。workflow 所在仓库不必然等于实际执行环境。
- 当前私仓额度限制属于阶段性安排；额度、权限或部署条件变化后重新评估，不得写成永久禁止私仓执行。
- 不因跨仓库架构说明而迁移或改造小艺现有 workflow、调度、Runner、单元周期、业务策略或数据边界；保持单元独立，无新增全局门禁/中央业务接管。
- AI 接手前的核对顺序、操作清单和权限边界见 `docs/cross-repository-architecture.md`。


## 9. 逻辑责任域收敛（2026-12-27规划）

当前`registry.py`实际注册U01–U29，共29个实现单元。为减少协调复杂度，先将其逻辑归并为六个责任域：策略与机会发现（U01–U09、U28）、公司/产业情报与风险证据（U10–U12、U29）、市场与资金事实（U13–U14）、交易时段观察流程（U15–U22）、复盘与自我学习（U23–U26）、展示与交付（U27）。

这六个责任域是架构分组，不代表已删除或物理合并任何unit_id。每个策略单元继续独立评分、候选、观察和推荐；情报/风险/行情/资金域只提供事实与证据，不替其他单元打分或否决。公共治理、registry、schedule、watchdog不拥有业务决策权。

继续复用`core.facts`与`core.pool`作为唯一公共事实和公开输出通道。事实可共享、决定不共享；消费方只读，不写回发布者的评分/推荐/持仓；数据缺失只作局部降级，不设置中央业务门禁。U08私有边界、U27真实外发default-off保持不变。

完整责任域映射、最短接口契约、ST摘帽研究嵌入方式、调整一览表和物理合并准入条件见[架构收敛方案](architecture-convergence-plan.md)。跨仓库既有的只读状态对账、工程任务claim与资源级写入串行化评估见ai-cloud-workstation PR #136；它仍为旧版28单元Draft文档，必须刷新至当前29个实现单元后再评审，原则复用但不在业务仓重复造轮子。该方案当前为候选，待Review后并入总蓝图；在共享蓝图PR #39完成去重/基线刷新前，不并发覆盖`docs/blueprint.md`。
