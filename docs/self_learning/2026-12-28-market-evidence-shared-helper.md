# S-08② 共享市场证据判定函数（core/market_evidence.py）

**日期**：2026-12-28（18:35–18:50 第十二段）
**基线**：main `5bbae1c6`（PR #259 合并后）

## 一、问题（为什么做）

u13 `market_fact_current` 与 ci/run_group `_market_feed_observation_complete` 各自实现"当日市场快照可用"语义。2026-12-28 的 cross_source_sampled 改动不得不在两处分别改（第七段），两处实现细节已现分歧风险（u13 宽容 date_basis 缺失、run_group 严格要求 basis=="source_timestamp"）。S-08② 将核心判定抽到共享模块。

## 二、实现

- `core/market_evidence.py::has_current_date_evidence(data_date, target_date, source_timestamp, date_basis, date_verification_status)`：
  - data_date 前 10 位必须等于 target_date；
  - cross_source_sampled 路径 → 仅 date_verification_status=="verified"；
  - 原生路径 → source_timestamp 前 10 位 == target_date 且非 missing/unknown 且 basis != collection_date_unverified。
- 调用方各自保留额外门（共享函数只管"日期证据"，不越权）：
  - u13：market 存在 + 嵌套 date_verification dict / 扁平 date_verification_status 兼容提取；
  - run_group：basis 白名单（只认 source_timestamp/cross_source_sampled）+ len(source_timestamp)>=19 + source_dt<=current 未来时间防护 + market.status==ok + symbols>0。

## 三、困难与解决（本轮实录）

1. **行为等价陷阱（严格度漂移）**：共享函数对 basis 缺失宽容（u13 原语义），但 run_group 原来严格要求 basis=="source_timestamp"。若直接替换，run_group 会变宽松（basis="" 也能过）。**解决**：run_group 保留独立白名单门 `basis in ("source_timestamp","cross_source_sampled")`，共享函数不越权。
2. **len<19 门的位置**：共享函数只看日期前缀（"2026-12-28 10:00" 也算同日前缀），run_group 原来要求 len>=19 完整格式。**解决**：该门留在 run_group 的 source_timestamp 路径内，共享函数注释说明"完整格式门由调用方自守"。
3. **输入形态差异**：u13 读 facts 完整 quality（嵌套 date_verification dict），run_group 读回执白名单（扁平 date_verification_status 标量）。**解决**：u13 侧做兼容提取（dict 优先，缺失回退扁平字段）；共享函数接口统一收标量。

## 四、验证与成功案例

- +10 tests（`tests/test_market_evidence.py`：两条路径正反例 + 边界 + None 不崩）；全量 **698 tests OK**——原有 u13/run_group 测试零修改全绿，证明行为等价。
- **成功模式**：抽取共享判定时先列"两处原有语义的差异清单"（宽容度/额外门/输入形态），共享函数只收"公共核心"，差异留在调用方——这样抽取才是行为等价的，而不是隐式放宽。

## 五、后续

- S-08③ 回执白名单单一源、S-08④ quality 字段契约登记、S-08① 单元-事实依赖矩阵（P5 第 2-4 项）。
