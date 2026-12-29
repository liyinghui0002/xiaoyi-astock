# 自我学习档案：2026-12-29｜板块资金呼应只读标注（FUND_ATTITUDE_003）实施实录

- **对应规则**：FUND_ATTITUDE_003（blueprint §42；§40.4 待办②第一段）
- **交付范围**：core/sector_fund_flow.py 两新适配器、core/fund_attitude.py 呼应判定层、U19 只读标注接入、coverage 双白名单、22 个新测试；全量 896 tests OK。
- **状态**：本档案在 PR 交付时随代码同段提交；实现与测试均已本地验证（preflight pass + 全量 unittest OK）。

## 1. 任务定位与前情

资金态度单元前两段（FUND_ATTITUDE_001/002，PR #302/#303）已完成：U19 复核层
五态资金态度加减分、六个策略单元 evidence 只读标注。蓝图 §40.4 待办②"板块资金
与个股态度的呼应判定"是第三段。本段目标：给 U19 复核条目追加"个股资金 × 板块
资金"呼应标注，且不动任何分数（Owner 决策后再考虑加减分）。

## 2. 核查阶段的关键发现（决定设计的事实）

1. **板块资金适配器已存在但未被任何单元消费**：PR #155 的隔离适配器
   （eastmoney_sector_fund_flow_boards/history + THS snapshot）只有
   probe 脚本和手动 workflow 调用，无事实生产、无单元消费。
2. **个股→板块映射不存在**：market_all/个股资金流记录均无行业字段；
   U14 的 boards_* 事实是新浪涨幅榜（不同分类体系），无成员列表。
3. **板块数据的边界仍未解除**：source_available_at UNKNOWN、PIT false、
   Eastmoney 动态分页覆盖未证明——蓝图明文"不得混入个股资金流或生产评分"。
4. **现有测试 mock 不含 f62 字段**：`eastmoney_sector_fund_flow_boards`
   的测试 diff 行只有 f12/f14；若在既有函数里补解析 f62 并 fail-closed，
   现有测试全部崩溃。

## 3. 困难与解决思路（本段踩坑与决策）

### 困难一：改旧函数还是加新函数？

- **现象**：boards() 请求 fields 里其实已带 f62/f184 但没解析进输出；最省事的
  路径是直接在既有函数里加解析。但既有测试的 mock 行没有这两个字段值，
  fail-closed 解析会让 12+ 个现有测试红。
- **解决**：**新增独立函数** `eastmoney_sector_fund_flow_snapshot()`，不动
  任何既有函数签名与行为，零回归风险；新函数按既有 boards 的校验风格
  （total 校验/漂移拒绝/重名冲突拒绝）重写并补 f62 fail-closed。
- **教训**：对已有充分测试覆盖的适配器，"就地扩展"的隐性成本是整个测试
  基线的 mock 重写；新增语义独立函数 + 保持旧函数不动，是更小侵入的路径。
  函数语义本来就不同（列表映射 vs 当日净额快照），拆分反而更清晰。

### 困难二：U19 直接网络采集 vs 事实化生产？

- **现象**：呼应判定需要板块净额数据。两条路：A) U13 生产
  `sector_fund_flow_industry_daily` 公共事实（回放/审计可复现）；B) U19
  运行时直接调快照适配器（一次快照 + N 次个股行业查询）。
- **分析**：U13 采集面（watch 轮转+minute+rank）已很重，加板块事实生产会
  扩大其失败面与测试面；而 U19 已有逐 symbol 调 tencent_minute 的先例，
  快照单次调用成本极低。第一段先做 B（只读标注，不落事实），把"是否
  事实化/由 U13 生产"列为待 Owner 决策项——本段标注不进分数，事实化的
  紧迫性不高。
- **教训**：分段交付时，把"证据采集形态"（实时 vs 事实化）与"证据用途"
  （只标注 vs 加减分）解耦决策，先给最轻的实现路径，让 Owner 看到真实
  运行效果再定形态。

### 困难三：实时网络调用与回放（replay）时序

- **现象**：U19 现有 tencent_minute 是无条件实时调用——回放时会拿到"现在"
  的分时（时序违规隐患，属既有行为）。新板块调用若照抄该模式，会引入
  新的时序违规。
- **解决**：新代码显式 `if replay is None` 才发起采集；replay 时全部降级
  `sector_flow_unknown`（source_ids 也不追加 eastmoney_sector_flow）。
  既有 tencent_minute 行为本段不动（非本段范围，留档观察）。
- **教训**：复用单元的"既有网络调用模式"时要先审计它的回放语义，新代码
  至少不能比既有模式更差；新旧行为差异在测试里用独立断言钉死
  （test_replay_mode_does_not_fetch_sector_flow）。

### 困难四：coverage 标量键的静默丢弃（U29 同型坑预防）

- **现象**：新增 `sector_flow_available` / `sector_alignment_annotated`
  两个标量键。回执链路的 governance_summary 与 snapshot 各有白名单，
  只登记一边就会被静默丢弃（U29 阶段5第2项已发生过）。
- **解决**：提交前一次性双登记 `ci/governance_summary.py`
  SAFE_COVERAGE_FIELDS 与 `ci/snapshot.py` _safe_ci_coverage；本次预先
  写入测试断言读 coverage，防止后续漂移。
- **教训**：该坑已两犯（FUND_ATTITUDE_001 时预防过一次），必须固化为
  checklist：**新增任何回执 coverage 键 → 双白名单同步登记**。

## 4. 可复用结论

1. 板块资金（东财 f62 体系）与个股资金（fund_flow_daily）同为
   provider_estimate 证据层；两层证据组合的判定只做标注输出时，
   语义层纯函数（classify_*）+ 容错 builder + one-shot 标注的模式
   （S-08② 单一语义层）可第三次复用。
2. "个股→行业板块"用同供应商（东财）分类体系字面匹配，可避免跨体系
   映射（新浪板块名 ≠ 东财板块名）的对齐噪声；跨体系匹配宁可 unknown。
3. 分段策略：标注先于评分、实时先于事实化、单单元先于多单元——每段
   都为下一段留出"观察真实运行效果再升级"的决策点，与 Owner 决策边界
   一致（§42.5）。

## 5. 未解决/移交后续

- 板块呼应是否进入 U19 复核加减分（待 Owner 审阅本段运行效果）。
- 概念板块快照接入；板块资金事实化（U13 生产公共事实）；U18/U20/U21
  盘中单元标注；U19 targets 回灌 U13 watch_symbols（蓝图 §42.5 完整清单）。
- 既有 tencent_minute 回放时序违规的修复（独立小修段，避免与本段混淆）。
