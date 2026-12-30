# 段 90 自我学习箱｜共享池写入授权审核契约

> 2026-12-30 14:10 +08。Owner「继续优化推进」（断点续传）。本档案只记录**遇到的困难、解决思路、解决办法**，供下一个接手的 AI 多复核、多验证、多回看大蓝图时复用；正式回执见 `PROGRESS.md` 第九十段。

## 一、一句话结论

云仓优化计划 P0/P1/P2 十项里，工程侧**绝大多数已落地**；真实剩余空白是**「写入前审核关卡层」**——P2-3 三项必查 checklist 与 `authorization_ref` 留存、P0-3 残余成员表授权引用列。段 90 只补这一层可读性约定，不重造系统、不新建代码入口、不新建自动审核器、不新建自动化任务。

## 二、困难与解决办法（D1–D6）

| # | 困难 | 解决思路 | 解决办法（可复用） |
|---|---|---|---|
| D1 | 「继续优化推进」极简，容易随手挑一个看起来像缺口的东西做；优化计划 P0-2 建议的 `docs/multi_ai_schema_mapping.md` 在**云仓**确实不存在，几乎被误判为真空白 | 按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` **跨仓回读**再判缺口：建议文档写在云仓不等于实现在云仓，实现可能在主仓 | grep 主仓 `MULTI_AI_SCHEMA_MAPPING_001` → 命中 `docs/multi_ai_schema_mapping.md`（段 51 A/B/C 三分类 25 设计字段）、`tests/test_multi_ai_schema_mapping.py`、`core/multi_ai_pool.py` B 类 10 字段（段 65 `MULTI_AI_B_FIELDS_SCHEMA_001` 已落地）；判定 **P0-2 已完成，不重复开发**，并写进契约第二节对账表与权威索引，防止下轮再误判 |
| D2 | 优化计划十项混杂「文档缺口 / 历史 PR 治理 / CI 复验 / 运营约定」，若一把抓会越过本会话边界（编辑其他窗口 PR、rerun） | 按**可在本会话安全收口**分层：文档/运营层可做；历史 PR 治理与平台 CI 复验只回读状态、不动 | 逐项对账：P0-1（#190 CI 回执）、P1-4（#187/#190 去重）属历史 PR 治理，只核查不触碰；P1-3 任务板 T4 已有 12-29 更新，仅补当前状态回执；P1-1 已由 README「状态与来源（阶段 0 文档项）」落地；最终只做 P2-3 + P0-3 残余 |
| D3 | `authorization_ref` 全仓此前仅出现于优化计划 P0-3 一处，完全未定义；定义过强会变成第二套接口/自动拉取入口，过弱又无法追溯 | 用「最小充分集 + 显式禁止项」定位为**只读引用**，并与段 89 `consumer_refs` 划清职责 | 六字段 `ref_kind`/`ref_text`/`ref_location`/`ref_ai_id`/`ref_scope`/`ref_verified`；`ref_kind` 有限集、`ref_text` ≤80 字且不含凭据、`ref_scope` 默认 `owner_authorized_review_only` 且禁 `automatic_external_write`/`identity_verified`；明确**只作只读引用、不自动拉取、不携带凭证、不是数字签名或身份核验结论**；与 `consumer_refs`（比较时只读引用）互不替代 |
| D4 | 三项必查若只写「查什么」，极易退化为口号；且成员表加列容易被读成「追溯改写历史授权」 | 每项给「查什么·依据·失败动作·谁验·存证位置」，并把历史不确定性**如实留白** | checklist 三行各带 `review_rejected_*` 失败动作、任一项未通过即不写入并在当日反馈登记、不事后补造；成员表**只新增一列**，既有单元格值不改写，`xiaoyi1`/`xiaoyi_duck` 首批未留存独立工单引用写 `UNKNOWN（未留存引用）`，`hunyuan9815` 只填有据的「段 86 Owner 授权审核」，不臆造历史授权 |
| D5 | 「审核」二字容易被实现成自动审核器、身份认证入口或定时触发，触碰「真实身份认证入口未实现」硬边界 | 把审核定位为**人工/授权动作 + 会话启动纪律**，明确不是平台自动 Hook | 契约第七节与 AGENTS 规则段双重写明：不是中央审核器/自动审核器/身份认证入口/新触发器；沿用段 86 Owner 授权审核写入先例；`authorization_ref` 不是身份核验结论；状态分层「契约已写 ≠ 每次写入已自动审核 ≠ 身份认证已实现 ≠ 每日自动执行已生效 ≠ 生产验收」 |
| D6 | 文档写完可能与工程接线脱节，下次又被当成「没做」；且静态守卫容易写成恒真断言 | 按 `RULE_TO_CALLSITE_CLOSURE_001` 接四处真实调用口，并做**双负向守卫**证明接线生效 | `MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001` 接 AGENTS 正文 / 启动自检正文 / preflight 两个 REQUIRED_MARKERS 元组 + REQUIRED_FILES（29→30）；`tests/test_multi_ai_pool_write_review_protocol.py` 覆盖八节、三项必查、六字段、已有能力对账、四处接线、接口表/索引/进度/workflow；两个负向守卫分别删 AGENTS 规则标记与删契约文档，断言 `preflight.evaluate` 必须 fail 且列出对应缺项 |
| D7 | 预估数字易漂移（开工预估标记 191→195、paths 210→213） | 每项数字以**本轮实测回读**为准，旧段落保持历史快照不追溯改写 | 提交前跑 preflight / YAML paths / 全量测试取实测值；本轮实测 preflight pass（30/30 文件、195/195 标记）、新守卫 10/10、全量 2388 tests OK、paths 213，与预估一致无需更正；并发窗口若再推进，按实测更正并在回执注明 |
| D8 | 首轮本地验证 preflight `fail`（192/195），缺 `MULTI_AI_SCHEMA_MAPPING_001` 三处，但**该规则并非本段新增** | 读 `ci/xiaoyi_full_mode_preflight.py::evaluate` 找根因，而不是把缺失 ID 硬塞进接线列表 | `evaluate` 有四处规则 ID 对等检查：正则扫 `AGENTS.md` 所有 `[A-Z][A-Z0-9_]{3,}_001`，要求每个 ID 同时出现在启动自检与两个 REQUIRED_MARKERS 元组。本段 AGENTS「先对账再动手」把**已落地规则 ID 当证据引用**写进正文，被误判为"新规则未接线"。最小修复：去掉该引用 ID 文本、保留 `docs/multi_ai_schema_mapping.md` 路径与段号；**不改 preflight 逻辑、不污染接线语义**。可复用经验：`AGENTS.md` 新规则段的对账表里引用既有规则时只写文档路径/段号，不写完整 `_001` 规则 ID |

## 三、状态分层（互不冒充）

| 层 | 本段状态 |
|---|---|
| 契约已写 / 意图页段 90 补充 / 蓝图 §45.36 | 已完成 |
| 规则四处接线 / 静态与双负向守卫 / workflow paths 与专项步骤 | 已完成 |
| 云仓 README「写入流程」节与成员表 `authorization_ref` 列 / 当日反馈 / 成功案例 / 任务板 T4 | 已完成（资料权威回写，见云仓 `*-summary.md`） |
| 精确 HEAD CI / Owner 授权合并 | 已完成：PR #409 精确 HEAD `4dbf00f0` 四项检查全 SUCCESS、`clean`、ahead 1 / behind 0；Owner 授权合并 main `7780e898`；合并后 2388 tests OK、preflight pass（30/30、195/195）、守卫 10/10、paths 213、manifest 29/0/2（详见 `PROGRESS.md` 第九十段末） |
| 每次写入已自动审核 / 每日自动执行生效 / 真实行情核验 / 生产验收 | 本会话不可核验，如实 UNKNOWN、不 `run_now` |
| 真实身份认证入口 / 独立推演 / 盲测 / 自动 OutcomeLabel 能力画像 | 仍未实现，本段不构成实现 |

## 四、接手清单（下轮「继续」先读）

1. `PROGRESS.md` 第九十段（正式回执与断点续传检查点）、`docs/blueprint.md` §45.36。
2. `docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md`（写入前关卡层）与 `docs/MULTI_AI_PARTICIPATION_INTENT.md`（意图层）、`docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md`（运营节奏层）配套读。
3. 任何向云仓 `shared_pool/recommendations.jsonl` 追加记录的动作，先按第三节三项必查逐项核验、留 `authorization_ref`、写后回读 SHA；工程层结论一律以 `core/multi_ai_pool.py`、`ci/multi_ai_pool_export.py` 与 `docs/multi_ai_schema_mapping.md` 实测为准。
4. 写后回读 SHA，困难、解决思路、解决办法写入双仓自我学习箱；问题查云仓 `ERROR_BOX.md`、办法查 `SUCCESS_CASES.md`。
