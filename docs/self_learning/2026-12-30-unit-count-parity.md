# 段 88 自我学习箱｜单元数量口径统一：29 已并入 + 1 个 U30 测试中未并入

> 2026-12-30 13:23 +08。Owner 提问「现在是29个小单元，为什么是26个？……应该是29加一，是U30还在测试当中，没有并入」。
> 本档案只记录**遇到的困难、解决思路、解决办法**，供下一个接手的 AI 多复核、多验证、多回看大蓝图时复用；不替代 `PROGRESS.md` 第八十八段的正式回执。

## 一、一句话结论

**29 是现状**（`registry.py` / `PLANNED` / manifest 实测 U01–U29，28 公共 + 1 私有 U08）；**26 / 27 是历史快照与过时文案**；**36 是工作流／规则计数不是单元数**；**30 = 29 + 1**，其中 U30 是已合入代码与文档、但**未注册、未调度、未生产运行**的测试中原型的第 30 个职责，Owner 的「还在测试当中，没有并入」与仓库事实完全一致。

## 二、困难与解决办法（D1–D6）

| # | 困难 | 解决思路 | 解决办法（可复用） |
|---|---|---|---|
| D1 | Owner 口述含语音识别噪声：「26个」「36个」「29家加一」「由山师还在测试当中」难以逐字映射 | 不猜字面，先把owner意图拆成「现状 vs 目标」再对账：现状单元数、目标口径、哪个编号在测试未并入 | 「由山师」按 U30（U三十）理解并以仓库事实验证：`docs/unit_blueprints/U30-cross-board-discovery.md` 状态行「未注册、未调度、未生产运行」、PROGRESS 195 行「U30仍未加入registry/PLANNED/运行组」、蓝图 §46.6 P4 行「U30未注册/未运行」三源一致后才下结论；不把口述当成新需求去注册 U30 |
| D2 | 同一个「单元数」在不同文档出现 26 / 27 / 29 / 30 / 36，容易被误判成系统不一致 | 先区分**计数对象**（注册单元 / 公共单元 / 业务小单元 / workflow / 规则 ID / 章节号），再区分**时点**（旧分支快照 / 当前 main 实测） | 逐项列出证据：29=`registry.py:UNITS`+`PLANNED`+manifest；27=GitHub description 旧文案（主仓 `docs/audit/2026-12-29-gpt-gap-plan-verification.md` 第 7 项判「描述过时」）；26=云仓 `ERROR_BOX.md ERR-2026-12-25-LIVE-TEST-STALE-CHECKOUT-001` 旧分支公开单元；36=`docs/audit/2026-12-30-branch-cleanup-audit.md` 历史 workflow 数 / `dormant-rule-execution-audit.md` 自检正文 ID；30=29+U30 |
| D3 | 大蓝图 §14 标题叫「完整独立小单元清单」却只列到 U27，U28/U29 有独立章节（§25、§24）但没补进一览表，接手者数表必然数错 | 一览表是接手第一眼，必须与实际注册表一一对应；补登采用**只增不改写** | §14 表追加 U28「低位反复异动与资金预布局观察」、U29「上市公司异常经营与重大风险早期观察」两行，并在表后加「单元数量口径（接手先读）」白话段；既有 27 行、§39 意图导读、§45.34、§46 一字不改 |
| D4 | 云仓 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 记录：过去连接器**无 repository metadata 写入动作**，把「改不了 About/Description」过早判为目标能力不可用，状态 `HISTORICAL_ROUTE_NOT_RECONSTRUCTED`，主线长期 OPEN | 按规则本身「不得推断目标不可能」，先检查**本次会话实际具备的授权与写通道**，而不是复用历史工具边界结论 | 本会话有 PAT 与 REST 能力，先 `GET /repos/liyinghui0002/xiaoyi-astock` 确认旧值，再 `PATCH` 同一端点改 description，`GET` 回读逐字一致；首次尝试因 shell 环境变量顺序写错产生空 body（`Body should be a JSON object`），改用 `DESC="$DESC" python3 -c` 生成 JSON 文件 + `-H "Content-Type: application/json" -d @file` 成功。历史记录不追溯改写，只在回写里解除阻塞 |
| D5 | 并发窗口持续推进（本段开工 main 已到 `1cea556`，连续 U30 P2/P3/P5 提交），共享文档 `PROGRESS.md` / `blueprint.md` / `DOCUMENT_AUTHORITY_INDEX.md` / workflow 易冲突 | 沿用段 78 三条纪律与 `CROSS_SYSTEM_LOG_RECONCILIATION_001`：先刷新、只在段级/行级追加、冲突「保留双方」、绑定实际 HEAD | 分支从最新 main 切出、提交前 `git merge origin/main` 刷新；不编辑/关闭/合并其他窗口 PR，不 rerun/cancel 既有 Run；数字一律以本轮实测回读为准，旧段落保持历史快照不追溯改写 |
| D6 | 口径写进文档后仍可能随时间漂移（下次新增单元或 U30 并入） | 按 `RULE_TO_CALLSITE_CLOSURE_001` 的「规则必须接真实调用口」精神，把口径变成 CI 静态守卫而非纯文字 | `tests/test_unit_count_parity.py` 7 tests：§14 表编号严格等于 U01–U29、与 `registry.UNITS` 集合一致、U30 不得出现在已并入表、口径段与 U30 状态行关键句在、接手说明/接口表/权威索引/PROGRESS 已登记、workflow 已接线；并有负向守卫（删 U28/U29 行后对账必须报差异）；workflow 精确 paths + 专项步骤。CI 不联网、不测 GitHub 元数据（Runner 无 token），description 由 REST 回读单独记账 |

## 三、状态分层（互不冒充）

| 层 | 本段状态 |
|---|---|
| 口径已写 / 一览表已补登 | 已完成（§14 29 行 + 表后说明、接手说明、接口表、权威索引、PROGRESS 段 88） |
| GitHub description 已改并回读 | 已完成（REST PATCH + GET 逐字一致） |
| 静态守卫已接线 | 已完成（本地 7 tests + workflow paths/步骤） |
| 精确 HEAD CI / Owner 授权合并 | 已完成：PR #407 精确 HEAD `4258c9c3` 四项检查全 SUCCESS、`clean`、ahead 2 / behind 0；Owner 授权合并 main `14c36008`；合并后 2370 tests OK、preflight pass、paths 207、manifest 29/0/2、description 回读一致（详见 `PROGRESS.md` 第八十八段末） |
| U30 注册 / 调度 / 生产运行 | **未发生**（P2 许可阻塞、P6/P7 未开始），本段只统一口径 |
| 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收 | 本会话不可核验，如实 UNKNOWN |

## 四、接手清单（下轮「继续」先读）

1. `PROGRESS.md` 第八十八段（正式回执与断点续传检查点）。
2. `docs/blueprint.md` §14 表后「单元数量口径（接手先读）」。
3. `docs/MULTI_AI_PARTICIPATION_INTENT.md`（段 87 一页纸 Owner 意图，与单元口径互补）。
4. 单元数永远以 `registry.py:UNITS` 与 `ci/governance_manifest.py --check` **实测**为准；U30 是否并入以 registry/运行组/调度真实回读为准，不以「代码在 main」冒充。
5. 遇到「历史上说做不了」的能力，先按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 复核本会话实际授权与通道，不要复用旧工具边界结论。
