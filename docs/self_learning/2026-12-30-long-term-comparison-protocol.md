# 段 89 自我学习箱｜多 AI 长期对比运营契约

> 2026-12-30 13:52 +08。Owner「继续推进」（断点续传）。本档案只记录**遇到的困难、解决思路、解决办法**，供下一个接手的 AI 多复核、多验证、多回看大蓝图时复用；正式回执见 `PROGRESS.md` 第八十九段。

## 一、一句话结论

工程侧（每日反馈、独立性四态分组、揭盲四态、T+1/T+3/T+5/T+10 窗口状态分层、U26 append-only 学习）**全部已存在**；真实缺口是**运营契约层**：谁揭盲、谁记录对比、`consumer_refs` 格式、每日最小节奏、8 阶段 checklist。段 89 只补这一层可读性约定，不重造系统、不新建代码入口、不新建自动化任务。

## 二、困难与解决办法（D1–D6）

| # | 困难 | 解决思路 | 解决办法（可复用） |
|---|---|---|---|
| D1 | 「继续推进」极简，容易随手挑一个看起来像缺口的东西做，落入 V2 重复开发 | 先做**能力对账表**再选段：把云仓优化计划 P0/P1/P2 每一项与主仓唯一入口逐项比对 | 建「已有能力 → 唯一入口」表（每日反馈生成器、段 76 `comparison_layering_attribution`、段 77–85 桥接、云仓 160 条、U26 append-only），确认 P1-2 的「按 independence_status 分组统计」在段 76 已实现，只剩 owner/`consumer_refs`；P2-1/P2-2 全仓 grep 仅在优化计划出现，判定为真空白 |
| D2 | 工程文档里「揭盲」「后续表现」「选最优」关键词极多，容易被误判为已闭环 | 区分**工程层**（纯内容判定、fail closed、不裁决、不计算收益）与**运营层**（谁何时做什么、留什么证据、谁有权下结论） | 用两栏写清：工程层一律引用既有常量/入口且**不改写**；运营层只新增一页纸约定。避免把 `coherence_verified`、`reveal_state` 等字段对账误读成「揭盲已核验」或「收益结论成立」 |
| D3 | 优化计划只给出 8 阶段首尾 `HOST_STARTED → WRITEBACK_AUTHORIZED`，中间 6 个阶段名无历史依据，凭空定义会冒充既有状态机 | 明确标注「本段归纳的运营标签」，并给出归纳依据（既有运行链路） | 8 阶段表逐行给「阶段·验收物·谁验·存证位置」，首尾沿用优化计划、中间 6 个按顺序归纳（ENTRY_LOADED / SNAPSHOT_LOCKED / INDEPENDENT_DRAFT / OUTPUT_LOCKED / AUTHORIZED_WRITEBACK / REVEALED_AND_COMPARED），并在表前声明**不是历史既有阶段常量、不是代码状态机、不冒充平台自动 Hook**，每阶段无证据写 `UNKNOWN`、不跳级 |
| D4 | `consumer_refs` 只在云仓优化计划 P1-2 出现一次，格式完全未定义；定义过强会变成第二套接口/自动拉取入口，定义过弱又无法追溯 | 按「只读引用数组」定位，六字段最小充分集 + 显式禁止项 | `ref_type` 有限集、`ref_path` 禁 URL/绝对路径/穿越、`ref_digest` SHA256 或 `UNKNOWN`、`as_of` ISO 或 `UNKNOWN`、`consumer_unit` 固定 `u26_learning`、`verified` 缺省 false；明确**只读引用、不是外键、不自动拉取、不写共享池、不携带凭证/私有数据、不覆盖单元结论** |
| D5 | 「选最优」极易被实现成按席位数量投票或单次命中贴标签，触碰 Owner 硬边界 | 用「长期可复核 + 人工/Owner 审查 + 候选改进」三限定词锁死 | 协议第六节：长期比思维与理由质量（提前量、误报漏报、风险回撤、证据质量、样本外分层），产物是**候选改进**进 U26 与双仓自我学习箱；不投票、不自动改策略/权重/阈值/推荐、不覆盖单元输出；154 条 `main_system_output_extraction` 不得作为 `INDEPENDENT` 样本、`counts_are_consensus_evidence=False` 恒真 |
| D6 | 运营约定写进文档后可能与工程接线脱节，下次又被当成「没做」 | 按 `RULE_TO_CALLSITE_CLOSURE_001` 把新规则接四处真实调用口并做负向守卫 | `MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001` 接 AGENTS 正文 / 启动自检正文 / preflight 两个 REQUIRED_MARKERS 元组 + REQUIRED_FILES（28→29）；`tests/test_multi_ai_long_term_comparison_protocol.py` 静态守卫覆盖八节、8 阶段名、关键契约短语、四处接线、接口表/索引/进度/workflow；负向守卫删 AGENTS 规则标记后 `preflight.evaluate` 必须 fail 且列出该缺标记（证明真接线，不是恒真断言） |

## 三、状态分层（互不冒充）

| 层 | 本段状态 |
|---|---|
| 运营契约已写 / 意图页与 U26 单元蓝图已补指针 | 已完成 |
| 规则四处接线 / 静态与负向守卫 / workflow paths 与专项步骤 | 已完成 |
| 精确 HEAD CI / Owner 授权合并 | 已完成：PR #408 精确 HEAD `92bca476` 四项检查全 SUCCESS、`clean`、ahead 1 / behind 0；Owner 授权合并 main `de54fcc4`；合并后 2378 tests OK、preflight pass（29/29、191/191）、守卫 8/8、paths 210、manifest 29/0/2（详见 `PROGRESS.md` 第八十九段末） |
| 每日自动执行生效 / 真实行情核验 / 生产验收 | 本会话不可核验，如实 UNKNOWN、不 `run_now` |
| 真实身份认证入口 / 独立推演 / 盲测 / 自动 OutcomeLabel 能力画像 | 仍未实现，本段不构成实现 |

## 四、接手清单（下轮「继续」先读）

1. `PROGRESS.md` 第八十九段（正式回执与断点续传检查点）、`docs/blueprint.md` §45.35 与 §14 U26 行。
2. `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md`（运营约定）与 `docs/MULTI_AI_PARTICIPATION_INTENT.md`（Owner 意图）配套读。
3. 任何「长期对比/选最优/揭盲」动作先对账协议第三～六节既有唯一入口与 owner；工程层结论一律以 `ci/multi_ai_compare_audit.py` 与 `ci/multi_ai_daily_feedback.py` 实测为准。
4. 写后回读 SHA，困难、解决思路、解决办法写入双仓自我学习箱；问题查云仓 `ERROR_BOX.md`、办法查 `SUCCESS_CASES.md`。
