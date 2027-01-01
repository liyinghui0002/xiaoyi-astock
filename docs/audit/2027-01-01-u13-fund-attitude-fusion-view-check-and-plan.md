# U13 资金态度｜按既有设定综合全盘融合、完善 U31 所需资金验证（检查与落地报告）

- **段号**：第一百二十一段（`U13_FUND_ATTITUDE_FUSION_VIEW_001`）
- **触发与授权**：Owner 2027-01-01 08:57 +08「对于U31需要的，你可以扩展同步到其他单元，比如U31需要资金验证，但是资金小单元目前还没做到，那你可以先帮其按这个小单元的设定综合全盘融合设定，去完善」；叠加 08:51 +08「只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」。
- **署名**：**混元英钊**
- **性质**：按 U13 **既有设定**做只读全盘融合视图 + U31 **可选只读消费** + 守卫与记录同步；**不是** U13 单元实现/选票修改、不是 U31 前置门槛、不是综合评分实现、不是注册/调度/部署

## 一、缺口核查（用户所指「资金小单元目前还没做到」）

| 证据来源 | 现状 | U31 消费情况 |
|---|---|---|
| U13 已发布 `u13_fund_flow/latest.json` `active` | 10 行，`flow_windows` 多为 `insufficient_data`；`classify_fund_attitude` 得 2 行 `fund_backed`、8 行 `insufficient_data` | U31 `_fund_attitude_map` **只**消费这 10 行 → 127 行里 2 `fund_backed` / 8 `insufficient_data` / **117 `not_observed`** |
| 已发布 `fund_flow_daily/2026-12-31/latest.json.gz` | `quality.status=partial`、**10202 条**历史资金记录、覆盖约 87 个 symbol，含 `net_amount` / `source_available_at` / `collected_at` / `source_time_quality` | **完全未消费** |
| `core.fund_attitude.build_symbol_attitudes` | 既有单一语义源，复用 `units.u13_fund_flow_windows.aggregate_fund_flow_windows` 与 `core.calendar.expected_completed_trading_days` | U31 未调用 |
| `core.fund_attitude.classify_sector_flow_alignment` / `build_sector_net_map` | 既有板块-态度呼应语义（标注用） | U31 未调用；`sector_fund_flow_industry_daily` 事实在快照中缺失 |
| `U13_FUND_FACT_QUALITY_CONTRACT.md` 时间证据分层 | 契约已定义 `time_evidence_tier` / `availability_*_bound` / `first_observed_at`；该事实形态下这些新字段为 `None`，只有 `source_time_quality` | 未融合 |

**结论**：资金事实与单一语义源**都已存在**，缺的是「按 U13 设定把它们全盘融合成 U31 可消费的并列资金证据」，且不能改 U13 选票机制或让融合层反向成为 U31 前置门槛（M-00 / M-13）。

## 二、按 U13 既有设定的全盘融合设计

新增 `ci/u13_fund_attitude_fusion_view.py`（只读）+ 契约 `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md` + 守卫 `tests/test_u13_fund_attitude_fusion_view.py`（16 项）：

1. **同源不重造**：两个来源（U13 已发布 `active` 行、`fund_flow_daily` 公共事实）都经 `core.fund_attitude` 的 `classify_fund_attitude` / `build_symbol_attitudes` 分类，不新造第二套窗口聚合、板块 taxonomy 或证据等级；
2. **PIT 纪律**：只取 `data_date <= --data-date` 且 `quality.status in (ok, partial)` 的最新事实，未来日期入 `excluded_future`，标 `knowledge_mode=public_history_reconstruction`、`source_timestamp_state=missing`、`pit_eligible_claim=False`；
3. **UNKNOWN 不补零**：窗口不完整一律 `insufficient_data`，净额不用量价/换手/VWAP 代理补齐；板块资金事实缺失由 `classify_sector_flow_alignment` 落 `sector_flow_unknown`；`time_evidence_tier` 缺失标 `not_observed`；
4. **并列证据**：`u13_published_attitude` / `fund_fact_attitude` / `source_independence=shared_source_only` / `sector_alignment` / `time_evidence` / 描述性 `evidence_completeness` / `risk_gaps`；按 symbol 字典序稳定排列，`ordering=symbol_lexicographic_stable_not_ranking`；
5. **红线恒值**：`composite_score` / `ranking` / `vote` / `modifies_u13_selection` / `writes_upstream` / `writes_runtime` 恒 `False`；`non_gate` / `fail_open` / `not_a_u31_prerequisite` 恒 `True`；`registry_entry_created` / `scheduled` / `deployed` 恒 `False`。

## 三、U31 可选只读消费（不成为前置门槛）

`ci/u31_resonance_evidence_matrix.py` 新增 `--fund-fusion <视图 JSON>` 与 `_fund_fusion_map()`：

- 缺省 `fund_fusion_state=not_provided`，`items` / `summary` 与段 118 基线**逐字节一致**；
- 启用时只在 `fund_support` 并列追加 `fusion` 字段，**不改 `attitude` 主判定**、不改 `fund_support` 其它字段、不改 `items` 其它字段、不改 `ticket_arrival`、不触发评分/排名/投票/注册；
- `rule_id_mismatch` / `fusion_not_ready` / `unreadable` / `no_items` 均 bounded 早退，矩阵仍 `matrix_ready`；
- `GOVERNANCE` 增 `fund_fusion_is_gate=False`、`fund_fusion_does_not_change_attitude=True`；`LIMITATIONS` 增一条；U31 守卫 33 → **38 项**（新增 5 项消费纪律守卫）。

这符合 M-13「综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛」与 M-00 权力边界；U31 是否**默认启用**该参数属独立 Owner 决策，本轮只提供可选能力。

## 四、实测与验收

- **融合视图（同 `7b2ee568`）**：选中 `fund_flow_daily/2026-12-31/latest.json.gz`（10202 条）→ **87 行**并列资金证据；9 行双来源、77 行仅事实、1 行仅 U13；`fund_backed` 22 / `fund_withdrawing` 11 / `fund_divergent` 11 / `fund_balanced` 0 / `insufficient_data` 43；87 行 `sector_flow_unknown`。
- **U31 启用消费**：**55/127 行**获得并列融合资金证据（例 `sh600150` 的 `fund_fact_attitude=fund_backed`），`attitude` 主判定变化 0 行、`items` 其它字段逐字节一致、`summary` 与 `ticket_arrival` 不变。
- **验收**：16 项 U13 守卫 OK、38 项 U31 守卫 OK；`python3 -m unittest discover -s tests` **3026 tests OK / 0 failures**；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29 units / 0 errors / 2 warnings（与 main 基线一致）。精确 HEAD CI 回执另段补记。

## 五、一览表、记录、接口与合并状态同步

| 位置 | 变更 |
|---|---|
| `PROGRESS.md` | 第一百二十段（全权决定推进）与**第一百二十一段**（本需求：U13 融合视图 + U31 可选消费） |
| `docs/blueprint.md` | 新增 §48.5 段 120 / 段 121 续节（M-16 / M-17 索引） |
| 新契约 | `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md` |
| `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` | 守卫 38 项、§一新增 `--fund-fusion`、§二恒值、§三资金字段、§七验收、§六重启条件 |
| `docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md` | 新增「只读全盘融合视图补记」 |
| `docs/unit_blueprints/U31-cross-unit-resonance.md` | 新增 §6.6、守卫数 38 项 |
| `docs/deployment.md` 第二十二节 | 新增 U13 融合视图与 U31 `--fund-fusion` 接口说明 |
| 本报告 | `docs/audit/2027-01-01-u13-fund-attitude-fusion-view-check-and-plan.md` |
| 自我学习箱 | `docs/self_learning/2027-01-01-u13-fund-attitude-fusion-view.md` |
| 大蓝图标记 | PR #525 演进稿 §9 新增 **M-17** 索引行与 O25–O28；矩阵 §G、README §11、审计稿 §8 同步 |
| 云仓摘要 | `ai-cloud-workstation` 分支 `docs/owner-u31-redline-optimization-marks-20270101` |

**不改** `units/u13_fund_flow*.py`、`core/fund_attitude.py`、`registry.py`、`ci/run_group.py`、`ci/schedule_registry.py`、三层白名单、cron、Secret、Runner、通知、交易、U08 私有数据、`runtime-data`；不写 main、不合并、不注册、不调度、不部署；四方接线待办维持契约第五节清单不变。

## 六、状态分层与后续

只读核查 / 按 U13 设定融合 / 融合视图代码 / 16 项守卫 / U31 可选消费 / 5 项消费守卫 / 本地全量验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**双负向**：87 行与 22 个 `fund_backed` 不等于 U13 已改变选票、U31 已启用评分或 M-00 到达条件已满足；`sector_flow_unknown` / `insufficient_data` 不等于资金不认可或板块无资金流；融合视图不等于 U31 前置门槛，`--fund-fusion` 缺省关闭不等于该能力已上线。

**后续可核销清单（须 Owner 决策或权威数据）**：① 权威个股→板块成分映射与板块资金事实恢复；② `time_evidence_tier` 等新字段在事实侧启用；③ 真实 PIT K 线与消息发布时间；④ 59-B 呼应升格（`checkpoint_ready` 且 59-C 上界 >0）；⑤ U31 自然运行中是否默认启用 `--fund-fusion`；⑥ U31 其余维度（消息面发布时间、板块异动、价格响应）按同样「按该单元设定融合、可选只读消费、非门禁」模式扩展。


**精确 HEAD CI 全绿回执补记**：#532 `a24006b1` 三项 check-runs 全部 SUCCESS（本 PR 首次全绿），#525 `7a037e91` freshness SUCCESS，云仓 `b65fee28`；详见 PROGRESS 第一百二十二段。全绿不等于已合并、已注册、已调度、已部署或架构审查通过，本地验收不冒充 CI。
