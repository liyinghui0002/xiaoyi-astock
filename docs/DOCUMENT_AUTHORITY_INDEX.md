# 文档权威索引与防陈旧引用规则

规则ID：DOCUMENT_AUTHORITY_AND_FRESHNESS_001

本文件规定“哪个资料回答哪个问题”。历史文档可以保留，但不得因仍在仓库、旧分支或聊天摘要中可见，就被当作当前事实。

## 当前事实的权威来源

| 要回答的问题 | 权威来源 | 不得替代它的资料 |
|---|---|---|
| 当前main、开放PR、分支HEAD、ahead/behind、PR是否合并 | GitHub实时API：当前main commit、PR元数据、compare、branch refs | PROGRESS旧快照、聊天摘要、旧PR描述 |
| 当前业务目标和单元职责 | main的docs/blueprint.md；单元实现清单以main的registry.py的UNITS为准 | README中的历史单元数量、旧蓝图分支 |
| 当前进度和待办 | main的PROGRESS.md顶部最新快照，必须核对as_of与source_main_sha；再用GitHub实时状态复核 | PROGRESS中“历史快照”段、旧分支中的PROGRESS |
| 当前工作流触发与执行语义 | main的.github/workflows/*.yml、ci/run_group.py及对应最新Run/Job/steps | 旧部署说明、旧workflow分支、仅有cron文本的截图 |
| 当前缺陷状态 | main的ERRORS.md、error-fingerprint-map.json及精确HEAD测试/Run | 旧PR中的错误状态、未刷新的指纹快照 |
| 历史案例与研究过程 | docs/self_learning/中的案例正文；必须区分历史事实、推断和待验证项 | 旧分支的PROGRESS片段或未核实的聊天转述 |
| 哪些旧分支可隔离/删除 | docs/branch-quarantine-manifest.json + 本轮GitHub分支/PR依赖回读 | “behind很多”“PR很旧”或分支名看起来像临时分支 |

## 文档状态标记

- CURRENT_SNAPSHOT：必须带as_of和source_main_sha；每次续接仍须回读GitHub，不因标记存在而自动视为最新。
- HISTORICAL_ONLY：只说明某个历史时点发生过什么，不代表当前main、当前PR、当前运行或当前权限。
- SUPERSEDED：已被main上的明确路径/提交替代；需列出替代路径和证据。
- QUARANTINED：原分支已移入archive/quarantine命名空间，50天观察期内保留。
- HOLD_USED：隔离后发现新PR引用、分支重建、SHA变化或workflow使用；停止自动删除，转人工复核。

任何文档若使用“当前/最新/实时/已完成”等状态性措辞，必须注明as_of、main SHA或具体Run/Job；否则应改为历史描述，不能作为当前状态依据。

## 旧分支处置流程

1. 逐项审计：读取PR body、changed files、完整patch、分支SHA、当前main对应文件Blob/语义、开放PR head/base依赖、分支保护状态及相关workflow调用。
2. 证明完整替代：必须证明所有有价值的独有内容已进入main或明确不再需要；仅文件同名、PR落后或代码路径相似不构成证明。
3. 先处理PR：仅在完整替代且无活动依赖后关闭重复/过时PR；未合并的研究价值必须先迁移并回读。
4. 显式登记：在branch-quarantine-manifest.json写入精确expected_sha、source_pr、reviewed_main_sha、替代位置、内容迁移证明和依赖检查结果。未列入manifest的分支永远不会被自动删除。
5. 当前自动化只做只读审计：只读取显式allowlist、分支/PR依赖和Actions使用记录，输出每条候选的可处理状态；不创建archive ref、不删除原分支、不写manifest。eligible仅代表内容替代证据已审查，不代表已隔离。
6. 实际隔离尚未启用：创建archive ref、删除原分支或启动50天保留期，必须另行取得Owner明确授权，并单独审查/部署具备最小写权限的操作入口；当前workflow不含contents: write，也没有apply路径。
7. 期满删除尚未启用：50天自然观察期只有在未来经授权实际隔离并回读archive SHA后才开始；期满仍需独立授权和最终依赖/SHA/使用检查。任何未知/权限错误都保留，不推断已删除。

当前只读审计由既有Pull request branch freshness workflow的所有成功PR/main-push/小时schedule运行完成后触发，另提供手动只读dispatch；不新增cron、不申请写权限。它是GitHub仓库事件联动，不是ChatGPT平台消息Hook；每次对话仍需由助手主动读取本索引和实时GitHub状态。

## 本轮审计边界

首批登记十一条已逐项核实的分支：PR #32、#226、#227、#229、#231、#232、#233、#234、#235、#237、#238。PR #238于2026-12-28合并，分支head b01487e72211e055871d0945772f4fe471c642c9包含于main merge commit 9633386a98e8c5121b78603ca9156b46e121cd95，protected=false且无开放PR head/base依赖；已补入manifest，等待下一次自动审计回执。PR #237于2026-12-28合并，分支head d21803e33d4638c9d2df990db19879a9eb0b0046包含于main merge commit f8db788e62c2ee847ca680554801911a5deb6408，protected=false且无开放PR head/base依赖；已补入manifest，等待下一次自动审计回执。PR #235于2026-12-28合并，分支head c4655ca50c74ff0622f834b1e822b64db45969c3包含于main merge commit 99167eb96140a00debf073be47c0bdcbddfbc9f0，protected=false且无开放PR head/base依赖；已补入manifest，尚未隔离。PR #227于2026-12-28合并，分支head a44d7e5d3b7bfaa25f3a24177eb3c4f63f2a7bd0包含于main merge commit 37b1e37e3ce923c9e43a1cdb21beef26f8497c3f，protected=false且无开放PR head/base依赖；已补入manifest，尚未隔离。其余开放/历史分支未因陈旧而自动加入名单。PR #24/#25、#54、#29、#38、#111、#145/#146等仍有未完全替代的独有实现或研究内容，当前保留；PR #39/#57已由PR #306选择性融合并关闭，原分支ref已隔离删除，原SHA保存在50天归档中。

## 2026-12-29｜PR #39/#57选择性融合结果（已合并main）
- `docs/blueprint.md` §43：公司全景研究与跨单元生命周期协同的当前业务蓝图。
- `docs/unit_blueprints/U10-U11-U12-company-intelligence.md`：U10/U11/U12职责与证据契约。
- `docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md`：资金、价格/筹码、Position-T/Candidate-T边界。
- `docs/unit_blueprints/multiunit-company-case-and-lifecycle.md`：同标的独立调查、生命周期、反向漏斗和点时回测。
- `docs/unit_blueprints/U26-multi-ai-feedback-learning.md`：严格结构化AI回执与逐单元对照；原始自由文本不得进入公开runtime-data。
- 状态：PR #306已合并至main（merge 40f84ac39cdc9a8f73d173bf470a19fbdedcc204）；以上文档和U26安全结构化账本已成为当前main权威内容。

## 2026-12-29｜PR #39/#57旧分支隔离状态
- `docs/branch-quarantine-manifest.json`：PR #39/#57均为`quarantined`；原分支ref已删除，原SHA已归档并回读，保留期从2026-12-29T10:26:42Z起算50天。
- PR #39/#57原ref回读404，archive refs精确匹配源SHA；PR #57先关闭、PR #39后关闭。PR #38仍是独立PIT分支，不在本次隔离范围。

## 2026-12-29｜PR #39/#57分支隔离最终状态
- `docs/branch-quarantine-manifest.json`：PR #39/#57均为`quarantined`，精确SHA归档回读通过，原分支ref已删除，50天保留期从2026-12-29T10:26:42Z开始。
- Apply Run `52500804546`成功；不代表其他manifest条目已处理。
- 一次性apply workflow只用于本次明确授权的两条分支，执行完成后应移除写权限入口。

## 2026-12-29｜一次性写入口撤除
- PR #39/#57隔离执行后，专用apply workflow已在PR #310删除。
- 常驻 `.github/workflows/branch-quarantine-retention.yml`继续只读；未来删除操作需重新授权和单独部署写入口。
