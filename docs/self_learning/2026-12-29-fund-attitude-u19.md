# 2026-12-29｜资金态度统一判定与 U19 复核接入（FUND_ATTITUDE_001）

- **能力映射**：蓝图 2.1（资金认可第一）+ 16.4（资金行为证据分层）+ 第四十节（本段新增）。
- **基线**：xiaoyi-astock/main `959ed4f`（本轮 branch `gpt/fund-attitude-u19-20261229`）。
- **触发**：Owner 提出优先级——"很多单元有各自推荐理由，但最后还要看市场资金认可态度"。

## 一、遇到的困难与解决思路

### 困难1：缺口核查——"生产了但没人消费"
用 `ci/unit_fact_dependency_audit.py` 依赖矩阵（S-08① 产物）对 `fund_flow_daily` 做
consumers_by_kind 反查：除 U13 自产外无任何单元消费。结论先行于编码：缺口不在 U13
（数据齐全），而在下游判定层缺失。**教训：先查矩阵再动手，避免重复生产第二套资金数据。**

### 困难2：跨单元共享判定逻辑放哪一层
资金态度判定需要被 U19（现）与 U01–U05（后续）共用。若放在 units/ 某单元内会让
"复核单元"反向成为策略依赖，违反单元独立性。参照 market_evidence 先例
（S-08②：同一判断两处实现=语义漂移隐患），判定放 `core/fund_attitude.py` 单一实现；
同时 U13 私有的"as_of 已完成交易日"计算若复制进 U19 会产生第二份日历语义，
故上移 `core.calendar.expected_completed_trading_days`，U13 只留薄转发
（保留原函数名与测试 patch 兼容，调用点零改动）。

### 困难3：回执 coverage 嵌套键被白名单静默丢弃（已知坑复现预防）
初版 U19 coverage 用了嵌套 dict `fund_attitude_counts`。自查 governance_summary/
snapshot 的 `_safe_coverage*` 只放行标量值——正是 U29 阶段5第2项踩过的同型坑
（嵌套 dict 未登记 → 回执 coverage={}）。修正为五个标量计数字段
（fund_attitude_backed/withdrawing/divergent/balanced/insufficient），
并同步登记两处白名单。**规则：新增 coverage 键先读白名单，嵌套结构一律拒绝。**

### 困难4：测试期望值与板块共振的隐式耦合
U19 集成测试首跑 3 处失败：① mock 的 tencent_minute 抛了通用 Exception，
而 U19 只捕获 FetchError（改为抛 sources.FetchError）；② 构造"分歧"窗口时
3日净额算错（3日=最近3个交易日，不是任意3天——净额窗口必须按日历倒推）；
③ 期望分忘了 mock 的板块名"银行"会命中板块共振 +20。**教训：写期望分先列
每个证据维度的贡献，再逐项相加；板块匹配是子串宽松匹配，mock 数据命名要避开。**

### 困难5：PAT 分段传递与通道复核
本轮 PAT 分三段经聊天传递。按手册 3.3/3.5：拼接在受控环境（/tmp/.gh_tok，
chmod 600）完成，验证走 `/user` + `/repos` 只读请求（200/200），全程未把完整值
写入命令文本、日志、仓库或文档。若出现 401/404 矛盾，按 `client_channel_false_negative`
fingerprint 处理：换 curl 通道复核后再下结论。

## 二、可复用规则

1. 新增"共享判断语义"时：先查依赖矩阵确认没有既有消费方，再决定放 core/ 还是单元内；
   两处实现即视为缺陷。
2. 新增单元 coverage 键：只用标量；同步登记 governance_summary 与 snapshot 两处白名单，
   并在测试中至少断言一个键出现在 U19 输出（防静默过滤回归）。
3. 资金态度判定必须永远携带 evidence_tier + limitation；窗口不完整输出
   insufficient_data，禁止用量价代理补齐（16.4 铁律）。
4. 上移共享函数时保留原模块级薄转发，保住历史调用点与测试 patch 面，
   diff 最小化（u13 模式，可复用）。

## 三、验证证据

- 单元测试：`tests/test_fund_attitude.py` 14 tests（五态分类/缺日不补零/
  日历不可用 UNKNOWN/加减分/reason 短语/U19 集成 4 例）。
- 全量：866 tests OK（852 存量 + 14 新增，0 失败）。
- U13 存量测试全部通过（转发重构无回归，含 expected-days 行为测试与
  duplicate-history fallback）。
- CI/合并回执：PR 号与合并 SHA 由本段 PR 描述与下一段 PROGRESS 登记照惯例回填。

## 四、边界

- 本段未改 U01–U05 评分逻辑、U13 生产 ranking、调度与 Secret；
  资金态度是 U19 复核证据维度之一，不否决原单元结论。
- per-symbol 资金覆盖受 U13 fetch 轮转约束，证据不足如实标 insufficient_data，
  不因覆盖率低而放宽窗口要求。
