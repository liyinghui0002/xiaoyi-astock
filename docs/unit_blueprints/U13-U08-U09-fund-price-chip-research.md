> **主线融合说明（2026-12-29）**：本细化蓝图选择性移植自PR #39，保留研究职责与数据契约；本文不是代码验收证明。原分支中的状态快照已移除，当前实现状态以main最新代码、registry和PROGRESS为准（本次审计基线：515dff2f153179302e43a0d0fc789938a40a4e56）。\n\n# U13 / U08 / U09细化蓝图：多周期资金态度、价格位置、筹码结构与做T

## U13：资金行为与市场资金数据
从单日资金快照扩展为连续、多周期、可解释的资金态度研究：
- 3/5/10/20交易日净流入/流出金额、占成交额比例、连续性和变化斜率。
- 主动买卖、成交额、换手、量价响应、分歧日承接、上涨/下跌/横盘时资金行为。
- 个股与行业/概念板块资金同步、背离和扩散。
- 龙虎榜公开席位、融资变化及其他可获得补充证据。
- 资金先行、价格先行、题材先行、资金回流和撤退等路径。

证据分层保存：可核验原始数据、供应商算法估算、龙虎榜公开信息、成交额/换手/VWAP等代理指标、模型推断。保留来源、供应商、字段口径、算法、单位、时间范围、覆盖率和采集时间；不同口径不混算、不把供应商分类冒充真实主力账户。缺少一种资金源时，继续研究其他可得维度。

资料箱：原始资金快照、3/5/10/20窗口、流入流出比例、主动成交、龙虎榜席位、板块资金、资金背离、承接/抛压、资金周期案例和缺源记录。

## 价格位置与筹码结构：由各策略单元独立解释
U01–U07可分别研究长/中/短周期位置、距历史高低点和平台位置、回撤深度、平台整理、均线结构、曲线平滑度、量价变化、成交密集区、历史筹码成本区、集中度、获利盘、股东人数和流通股本变化。各策略保留自己的特征、评分和解释，不统一成一个分数。

历史筹码来自供应商时记录供应商和计算口径；用股东户数、成交密集区、换手等做代理时标明代理性质。普通OHLCV不等于真实历史筹码分布。

## U08：Position-T持仓做T
围绕用户真实持仓，结合成本、数量、可卖数量、仓位、日内价格和资金态度，观察支撑压力、波动区间、5分钟结构、承接与抛压。持仓资料保持本单元私有，不发布到公共共享池。

## U09：Candidate-T非持仓做T
围绕非持仓候选和潜在领涨股，持续跟踪价格位置、流动性、振幅、资金态度、5分钟/30分钟结构及原选股假设变化。候选失败、失去流动性、观察中断和重新走强均保留历史，不因用户未持有而停止跟踪。

## 时段单元协作
U17集合竞价、U18盘中、U20午后、U21尾盘提供各自时段观察；U13保留资金维度；U08/U09分别结合持仓和非持仓场景形成做T研究。各单元输出互相参考但不覆盖。

## 当前实现边界（以2026-12-29 main核对为准）
- U13已有多窗口资金态度计算/代理观察及资金证据标注；不同供应商估算、公开席位数据与量价代理必须保留各自口径。
- 完整连续历史资金序列、严格PIT资金事实、历史筹码快照仍未完整；OHLCV、换手、VWAP不能冒充真实主力账户或历史筹码。
- U08持仓与用户私有状态继续严格隔离；任何U08信息不得进入公开runtime-data或共享池。

## 2026-12-30 补记（U13_FUND_FACT_QUALITY_001，蓝图 §45.38）
- **时间证据分层**：每行 `time_evidence_tier`（`provider_full_timestamp` / `provider_date_only` / `observed_only`）+ `availability_lower_bound` / `availability_upper_bound`；date-only 源以交易日 15:00 收盘为下界、`first_observed_at` 为上界，**不伪造发布时刻**；`first_observed_at` 刷新取最早不被覆盖，`collected_at` 仍为最近采集。
- **历史窗口质量**：3/5/10/20 日 complete 窗口新增首尾日、日均、线性斜率、前后半段位移（5% 带内 `flat`）、成交额覆盖；顶层 `horizon_alignment` 比较窗口间方向。不改 `net_amount`/`direction`。
- **多源校验**：东财 `main_net` 对 `large_net + super_net` 内部一致性计数；同股当日「日级净额符号 vs 新浪榜单符号」只比符号（`sign_only_no_arithmetic`）；`provider_switches` 记录换源。都是分歧提示，不是对任一源的修正。
- **板块资金联动**：U13 轮转生产 `sector_fund_flow_industry_daily` 公共事实（复用 `core.sector_fund_flow` 读取器），每股 `evidence.sector_linkage` 只做方向联动（不相加、不算占比）；外呼受参数硬上限且仅 `normal` 模式非回放发起。
- **仍未实现**：真实主力账户资金、历史筹码快照、板块 taxonomy 的跨供应商全量映射、板块成分股横截面历史；板块轮转覆盖未满时保持 UNKNOWN，不补 0。

## 只读全盘融合视图补记（段 121，`U13_FUND_ATTITUDE_FUSION_VIEW_001`，署名：混元英钊）

Owner 2027-01-01 08:57 +08 授权「对于 U31 需要的，可以扩展同步到其他单元；U31 需要资金验证，但资金小单元目前还没做到，先帮其按这个小单元的设定综合全盘融合设定去完善」。本补记**只登记只读融合视图**，不改变上文 U13 的研究职责、数据契约、当前实现边界与 `U13_FUND_FACT_QUALITY_CONTRACT.md`。

- **唯一入口**：`ci/u13_fund_attitude_fusion_view.py`（契约 `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md`、守卫 `tests/test_u13_fund_attitude_fusion_view.py` 16 项）；只读取 `u13_fund_flow/latest.json` 的 `active` 行与 `fund_flow_daily/<date>/latest.json.gz` 已发布事实，零网络、零时钟、默认 stdout 不写盘。
- **按既有设定全盘融合**：复用 `core.fund_attitude` 的 `classify_fund_attitude` / `build_symbol_attitudes` / `classify_sector_flow_alignment` 与 `units.u13_fund_flow_windows` 窗口聚合单一语义源；并列展示 U13 已发布五态、事实五态、`source_independence=shared_source_only`、板块-态度呼应标注、`time_evidence` 时间分层字段、描述性 `evidence_completeness` 与 `risk_gaps`。**不新造**第二套资金源/窗口聚合/板块 taxonomy/证据等级/中央门禁。
- **纪律**：只取 `data_date <= --data-date` 且质量合格的最新事实，`knowledge_mode=public_history_reconstruction`、`source_timestamp_state=missing`、`pit_eligible_claim=False`；窗口不完整一律 `insufficient_data`，不用量价/换手/VWAP 代理补齐，UNKNOWN 不补零；`time_evidence_tier` 缺失标 `not_observed`，板块资金事实缺失落 `sector_flow_unknown`。
- **实测（`runtime-data` `7b2ee568`）**：选中 `fund_flow_daily/2026-12-31`（10202 条）+ U13 已发布 10 行 → **87 行并列资金证据**，9 行双来源 / 77 行仅事实 / 1 行仅 U13；`fund_backed` 22 / `fund_withdrawing` 11 / `fund_divergent` 11 / `insufficient_data` 43；87 行 `sector_flow_unknown`。
- **与 U31 的关系**：U31 可用 `--fund-fusion` **可选只读消费**，缺省关闭时输出逐字节不变；启用时只在 `fund_support` 并列追加描述性证据、不改主判定。**本视图不是 U31 前置门槛、不写回 U13、不改 U13 选票/评分/候选/推荐状态/策略参数/阈值/调度，不注册、不部署**（M-00 / M-13）。
- **验收**：16 项守卫 OK；全量 3026 tests OK / 0 failures；preflight `pass`；manifest 29/0/2。完整检查与后续清单见 `docs/audit/2027-01-01-u13-fund-attitude-fusion-view-check-and-plan.md`。
