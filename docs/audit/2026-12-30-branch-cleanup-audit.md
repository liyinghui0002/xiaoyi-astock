# 2026-12-30 远程分支复核清理台账（段 78，只读复核 + 授权清理）

> 规则ID：`BRANCH_CLEANUP_RECHECK_001`；层级 `repository_hygiene_read_only`；非门禁。本台账是「旧分支复核无用后删除或标记好」的唯一权威记录；**删除不等于删除提交**，所有被删分支的 HEAD SHA 在下方逐项登记，可用 `git push origin <sha>:refs/heads/<分支名>` 恢复。

## 一、复核方法与并发干扰核查

| 项 | 回执 |
|---|---|
| 复核时 public main | `c8a1e57d83e1c3cce8cdebc31b917ef8d4efd166`（复核结束后其他窗口合并 #362 使 main 到 `206bb13`，删除动作不依赖 main HEAD） |
| 数据源 | `git ls-remote --heads origin` 92 个分支；`gh api pulls?state=all` 全量 353 个 PR（13 open）；`git merge-base --is-ancestor <sha> <main>`；`git rev-list --count <main>..<sha>` |
| 判定口径 | 仅当「HEAD 是 main 祖先」+「有关联已合并 PR」+「无开放 PR」三条同时成立才列为无用；任一不满足即保留并标记 |
| 二次复核 | 候选集用独立的 `merge-base` 调用逐条重算，两次结果一致（37 条） |
| 并发窗口 | 另一 AI 窗口 00:53:30Z 创建并合并 #362（`docs/u30-p5-reuse-shared-engine-sync-20261230`，U30 P5 共享引擎复用），其分支不在删除集 |
| 活跃分支（近 20 个 Actions run 的 headBranch） | `main`、`docs/u30-p4-merge-status-sync-20261230`、`docs/u30-p5-reuse-shared-engine-sync-20261230`、`feat/multi-ai-daily-feedback-independence-bridge-20261230`；仅最后一个在删除集且其 PR #361 已合并、CI 已结束 |
| 工作流触发面 | 全仓 36 个 workflow 中无 `on: delete`；`push` 触发均带 branches/paths 过滤；删除分支不触发新的 CI run，不改动 main / runtime-data |
| 本地沙箱 | `ps` 无其他 agent 工作会话（仅平台 prewarm/keepalive 进程）；两仓 `.git/*.lock` 均无；未发现其他进程正在写同一工作树 |
| 分支保护 | main 无 protection、无 rules（`[]`）；删除对象仅为普通已合并功能分支 |

## 二、分类汇总

| 分类 | 数量 | 处置 |
|---|---|---|
| 受保护主干 | 2 | `main` / `runtime-data` 一律保留 |
| 确定无用（三条全中） | 37 | **删除**，HEAD SHA 逐项登记 |
| 保留标记 | 55 | 关联开放 PR / `archive/quarantine` 归档 / 含独有提交，逐项写明原因 |

保留原因分布（同一分支可命中多项，故合计大于保留数）：

- PROTECTED: 2
- no merged PR: 46
- open PR: 13
- quarantine archive: 2
- unique commits: 53

## 三、删除清单（分批 ≤10，逐批核对 SHA 后执行）

| # | 分支 | HEAD SHA | 关联已合并 PR |
|---|---|---|---|
| 1 | `chore/watchdog-tick-density-20261229` | `95756d096bd53f50fbecd361861df7f1ed642a14` | #299 |
| 2 | `docs/daily-auto-feedback-confirm-20261230` | `05204e4e1671764cee21698098764eadaf37bee3` | #346 |
| 3 | `docs/finalize-pr39-pr57-authority-index-20261229` | `b299734722e62f34129e237c2a8e704c1eb57404` | #311 |
| 4 | `docs/quarantine-recovery-lessons-20261229` | `e26bc3e10028e2f244b3cac4fd3483853c56d34a` | #312 |
| 5 | `docs/segment47-20261229` | `1ad9419bff796f3688905ad2f33f9b9168e89f34` | #298 |
| 6 | `feat/fund-attitude-004-coverage-gap-20261229` | `6e4d67de4c0df889bc06998c8b4067b196ba7abe` | #313 |
| 7 | `feat/fund-attitude-005-coverage-alignment-20261229` | `98bc92a28c588af6844d59b7635263356bf56b15` | #314 |
| 8 | `feat/fund-attitude-evidence-checkpoint-20261230` | `a713b012ae42a29884c5b29dc9d8d037773dcd67` | #348 |
| 9 | `feat/fund-attitude-marker-coverage-attribution-20261229` | `f827969daeea42794e8845776561ba5ff15abe58` | #333 |
| 10 | `feat/fund-attitude-marker-robustness-20261229` | `1c510da8d94d43919c72e033b6d554cba4eb4c14` | #323 |
| 11 | `feat/fund-attitude-paired-fallback-20261229` | `0d7cfb8e74ed81507aafe8a1e736a62d04e82ea7` | #330 |
| 12 | `feat/fund-attitude-promotion-evidence-20261229` | `6d2e186a7438bd241c060d7e2f90a908953f3da9` | #321 |
| 13 | `feat/fund-attitude-promotion-impact-20261229` | `10f052a657d935eefb19e4f44a31673b9a734292` | #320 |
| 14 | `feat/fund-attitude-promotion-readiness-20261229` | `2a38de719d922ddc09465461400d56c40627b56c` | #319 |
| 15 | `feat/fund-attitude-receipt-delta-20261230` | `6680f385180e22a4d16bdf702a155e70af1bbb58` | #342 |
| 16 | `feat/fund-attitude-schedule-window-attribution-20261230` | `123513f53c152f725bc335db3ebe03cb6ed1601c` | #335 |
| 17 | `feat/fund-attitude-sector-provider-matrix-20261229` | `294c1eefc61288ecae1a2030d293c0e248b77329` | #324 |
| 18 | `feat/fund-attitude-sector-taxonomy-mapping-20261229` | `ae16b69340e0a5ec7d8fa40c87503cc8edc3c7cf` | #327 |
| 19 | `feat/multi-ai-b-fields-schema-20261229` | `1367b30b11b6fad1e2c61e3c4b42c1d9a8c90a31` | #328 |
| 20 | `feat/multi-ai-compare-independence-layering-20261230` | `7ed07d10d86fbacd12e8ccd0d098cb1e5c3f7417` | #356 |
| 21 | `feat/multi-ai-daily-feedback-20261230` | `ada0b6e8554a64a3ba8cc0900ff2f3db7c46628e` | #337 |
| 22 | `feat/multi-ai-daily-feedback-independence-bridge-20261230` | `6ed256d70134bc46681542996a8ba8810db4ac71` | #361 |
| 23 | `feat/multi-ai-feedback-seat-bridge-20261230` | `f92ac4fea0c57f24630e12788c7d1378a4996de7` | #343 |
| 24 | `feat/multi-ai-seat-identity-hunyuan13-20261230` | `69842b6a953f7e7f3c79f0789aeaea6a838ff8f8` | #339 |
| 25 | `feat/notification-receipt-delivery-layering-20261230` | `c435967aae3fc66aadee226392ef320135ca7108` | #352 |
| 26 | `feat/p0-target-day-20261229` | `40c1e84dfe8c9472fb9b125dd76dbc16213ea9d5` | #296 |
| 27 | `feat/sector-flow-diagnostics-20261229` | `c00728c0dca508da162943bcff460b0e407281fc` | #316 |
| 28 | `feat/u19-replay-pit-20261229` | `882c2462eee824c14139652457be8c63ac8493ba` | #318 |
| 29 | `fix/snapshot-restore-guard-20261229` | `b15390b4cc8d434ff181a573f3b5869502629146` | #297 |
| 30 | `gpt/fund-attitude-sector-flow-20261229` | `6cdb069965a88980514e6edba4730540f3dae709` | #304 |
| 31 | `gpt/fund-attitude-u19-20261229` | `6f29c371c821888f083915928ce2ad85d9942e51` | #302 |
| 32 | `gpt/fund-attitude-units-20261229` | `b210c51a4e1791d7d4cde9426ab560f42d781088` | #303 |
| 33 | `gpt/multi-ai-account-pool-blueprint-20261229` | `15bf851db24324c3fff657de64b7c0b9be7df976` | #293 |
| 34 | `integrate/u26-multi-ai-safe-ledger-20261229` | `3a9d102b4b5e7e3a8d1338c960b1bdf0ad32a846` | #306 |
| 35 | `ops/branch-quarantine-apply-pr39-pr57-20261229` | `c84d67db007a74ddfcaca658723e496cc98f0d7e` | #308 |
| 36 | `ops/quarantine-pr39-pr57-20261229` | `650cf7d233e91b885931b8947c3c83cdbe31c994` | #309, #307 |
| 37 | `ops/remove-one-time-quarantine-workflow-20261229` | `e734806a85b5ca76aa0ce6656d2f668c1b7fd3a0` | #310 |

## 四、保留标记清单（不删，写明原因）

| 分支 | HEAD SHA | 独有提交 | 保留原因 |
|---|---|---|---|
| `archive/quarantine/pr-39-gpt-company-multiunit-blueprint-20261223-bc306ca4` | `bc306ca446707fa356c6c34b7980ee334f3682da` | 87 | unique commits=87; no merged PR; explicit quarantine archive |
| `archive/quarantine/pr-57-gpt-u26-ai-unit-comparison-20261223-2f08d9b2` | `2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb` | 123 | unique commits=123; no merged PR; explicit quarantine archive |
| `docs/u30-early-leader-discovery-blueprint-20261229` | `0276e9864dd072f5b6a6df72bc77f36ec401e285` | 5 | unique commits=5; no merged PR |
| `docs/u30-framework-sync-current-main-20261230` | `19c2def11720082085bff510ff9020d0baff990e` | 3 | unique commits=3; no merged PR |
| `docs/u30-framework-sync-current-main-r2-20261230` | `f910da5e0ec6ef62abf2e8224aa34c18b9010c15` | 3 | unique commits=3 |
| `docs/u30-p4-merge-status-sync-20261230` | `e71acd83b06bc0c46d824a5156a87dd542f77e37` | 6 | unique commits=6 |
| `docs/u30-p5-reuse-shared-engine-sync-20261230` | `9867dd58e8e2c4c3b00bc29d336a30452ad229f4` | 6 | open PR #362; unique commits=6; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-20261229` | `c1f18700d7890cdd5a2bbe50bd257626abd2457b` | 26 | unique commits=26; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r10-20261230` | `9e409ef4901890d94d0c43a1f0875bbded208dea` | 13 | unique commits=13; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r11-20261230` | `3437e8da1b0bfcf7def3c8a91078dd823e9001fd` | 9 | unique commits=9; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r12-20261230` | `93ef93f766debd22c85ee97844b43b2438661d20` | 17 | unique commits=17; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r13-20261230` | `abbbad6a7ae3a819b4759d58f4f50c1a510ecfc3` | 12 | unique commits=12; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r14-20261230` | `9affc86ef43dbfbb47ea1b958493daa858859c5d` | 9 | unique commits=9; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r15-20261230` | `505bfe51242f42b5f2ae20249c15b4da2bf69ba1` | 29 | unique commits=29; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r16-20261230` | `db3d6fb0af24d5d3ed28db60697a593ab6cd940d` | 13 | unique commits=13; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r17-20261230` | `339f3aa7a196f2ce8466b5208b972a7f25926814` | 9 | unique commits=9 |
| `feat/u30-cross-board-p0-fresh-main-r2-20261229` | `3572534d519b06cc99784366eeda35f9168e7c59` | 10 | unique commits=10; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r3-20261229` | `395d512e66406b98fcdfda32f5ec0a920530eadf` | 15 | unique commits=15; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r4-20261229` | `af3dcc2dda1b7b00ae1d74e2ef5dea69967f2d3c` | 15 | unique commits=15; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r5-20261229` | `1cdf65e4ab9730c1252976f85da161d116325fba` | 19 | unique commits=19; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r6-20261230` | `7481b5d2894f3d2e714c7c917a4acada0a9f6d19` | 8 | unique commits=8; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r7-20261230` | `b105ef38f7fa40fd5d0023a757e2ec84161a9299` | 3 | unique commits=3; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r8-20261230` | `b663b56e174617238bc80cb5c9a557399b994644` | 7 | unique commits=7; no merged PR |
| `feat/u30-cross-board-p0-fresh-main-r9-20261230` | `24e06e8edd468070355304a6fc572352de954e45` | 23 | unique commits=23; no merged PR |
| `feat/u30-cross-board-p0-prototype-20261229` | `89391ba7396f3f4d47afde3b6bdfa50fddd12614` | 6 | unique commits=6; no merged PR |
| `feat/u30-cross-board-p0-prototype-20261229-r1` | `1e2adbb1523c3818985eb063df8366e71451fd42` | 43 | unique commits=43; no merged PR |
| `feat/u30-cross-board-p0-prototype-20261229-r2` | `cffd6f5b2d36e2cc8a07200240848961369a78d3` | 30 | unique commits=30; no merged PR |
| `feat/u30-p4-leader-competition-observation-20261230` | `9befe2c4c71a28094c401077da280f07d044b76a` | 7 | unique commits=7 |
| `feat/u30-p5-pit-replay-readiness-gate-20261230` | `247a80a92c09b30a2403936ebf39d4fc712e5d22` | 6 | unique commits=6; no merged PR |
| `fix/pool-u13-flow-windows-public-allowlist-20261230` | `195491ddf025b192ae079adfc55850b5df203ffe` | 6 | unique commits=6; no merged PR |
| `fix/pool-u13-flow-windows-public-allowlist-r2-20261230` | `78551bde1cb435f04f18980f035e03982352bf02` | 2 | unique commits=2; no merged PR |
| `fix/pool-u13-flow-windows-public-allowlist-r3-20261230` | `d3b89ce451e6e5a2008fef43bad0df20c1929b76` | 2 | unique commits=2 |
| `fix/u16-legacy-announcement-categories-20261229` | `37c08dae160b2d9060c155ded0b6bb13f4b1dc42` | 8 | unique commits=8 |
| `fix/u27-report-windows-and-close-watch-20261230` | `f639b9b926a9bc03d0dbfc15f1873dacad1fbd03` | 50 | unique commits=50; no merged PR |
| `fix/u27-report-windows-and-close-watch-20261230-r2` | `062ff678e8b9826c8d9829fc4c131590295d8a36` | 33 | unique commits=33 |
| `gpt/afterhours-watchdog-1545-mainline-20261226` | `d3872595540f75f71559bcb1a56b7c843a1e9b76` | 9 | unique commits=9; no merged PR |
| `gpt/ai-handoff-continuity-20261222` | `1f0162f8babafeb2a5e20d72092c3af32c6b1459` | 81 | unique commits=81; no merged PR |
| `gpt/cninfo-source-on-providers-20261222` | `92f685ea593b02fa09fe14237c5a1cd67c2d1986` | 28 | open PR #10; unique commits=28; no merged PR |
| `gpt/csrc-official-news-20261222` | `f7dde0c15f6241c313076fe8fed3d157111754cb` | 47 | open PR #13; unique commits=47; no merged PR |
| `gpt/eastmoney-capital-flow-20261222` | `2e7b2140bf3f4a4c415f7ce43cf503a4b003084b` | 35 | open PR #11; unique commits=35; no merged PR |
| `gpt/llm-model-discovery-20261222` | `de5665683d3a4c64fadbe6b48759569aa68a04e8` | 54 | open PR #14; unique commits=54; no merged PR |
| `gpt/miit-official-news-20261222` | `576f7a41e3f2544f1dadf7e156fac7a7ef7ac183` | 58 | open PR #15; unique commits=58; no merged PR |
| `gpt/multi-ai-feedback-inbox-20261222` | `ade13481fab547cc00b904416529fdd0040f2028` | 42 | unique commits=42; no merged PR |
| `gpt/multi-ai-shared-ingestion-20261223` | `f4e3536ec5b84a9054d30118966786c6c44dab53` | 115 | unique commits=115; no merged PR |
| `gpt/nbs-official-rss-20261222` | `78acbf73445181300d6b98d4bf5f8572b5a42d0c` | 39 | open PR #12; unique commits=39; no merged PR |
| `gpt/pit-backtest-mechanism-20261223` | `52fb8cfe135a8949e25241e0c6f25e1f050b6aa5` | 270 | open PR #38; unique commits=270; no merged PR |
| `gpt/runtime-contract-audit-20261222` | `08ccb03ecbf4ae698c92e72ba808ba34d8f6115f` | 83 | open PR #25; unique commits=83; no merged PR |
| `gpt/source-catalog-ntp-20261222` | `a9116b5573007926b221a2496b63cefb164717ea` | 20 | unique commits=20; no merged PR |
| `gpt/source-health-ledger-20261222` | `6dccce0da1ada73a30490a2fa46f41552d12461b` | 61 | open PR #18; unique commits=61; no merged PR |
| `gpt/strategy-history-isolation-20261222` | `475e37505f098d4d6133d3181cfaaa6c55a2e6e0` | 90 | unique commits=90; no merged PR |
| `gpt/u06-narrative-fund-loop-20261223` | `aab092ad0bce0ff2b636db1ff7048824e5ef67b7` | 202 | open PR #34; unique commits=202; no merged PR |
| `gpt/u14-baostock-b4-source-probe-20261226` | `52d0a7f05d4c0621671b8c7497786e78de439888` | 17 | open PR #146; unique commits=17; no merged PR |
| `gpt/u14-qlib-full-manifest-audit-20261226` | `8b8b86f6bf16f1d3743f5ae8b025789b3dfb03d8` | 9 | open PR #145; unique commits=9; no merged PR |
| `main` | `c8a1e57d83e1c3cce8cdebc31b917ef8d4efd166` | - | PROTECTED main/runtime-data |
| `runtime-data` | `b9547daf9439f0389362ec3d42d9317d7ea7d1d7` | - | PROTECTED main/runtime-data |

## 五、边界与恢复

- 未删除 `main` / `runtime-data`；未删除任何关联开放 PR 的分支；未删除 `archive/quarantine/*` 两个明确归档隔离分支；未删除含 `main` 之外独有提交的分支（squash/rebase 合并的历史分支一律保守保留）。
- 未关闭/编辑任何 PR、未改 workflow / cron / Secret / Runner / 通知 / 交易 / 调度；未 dispatch / rerun / cancel；未写 runtime-data 或云仓治理产物。
- 恢复方式：`git push origin <HEAD SHA>:refs/heads/<分支名>`；已合并 PR 的 diff 与 commit 仍可由 PR 页面与 main 历史追溯。
- 状态分层：分支复核 / 删除执行 / 台账登记 / 精确 HEAD CI / 合并 main / 资料权威回写互不冒充；删除已合并分支不构成部署、生产变更或验收结论。

## 六、段 78 自身功能分支清理补记

按同一三条件复核本段新建、已合并的功能分支后清理，避免「要求清理旧分支却留下自己的分支」：

| 分支 | HEAD SHA | 关联已合并 PR | 三条件复核 | 处置 |
|---|---|---|---|---|
| `feat/branch-cleanup-and-independence-coverage-20261230` | `2aaca43b88499a4ab6352da1c260423a6ebb8487` | #366（`merged_at=2026-12-30T01:06:27Z`） | HEAD 是 main `fc5addd` 祖先；无开放 PR | **删除并登记**，恢复方式同上 |

该分支是第三节 92 分支复核**之后**由本段新建的，故不回填第三节的 37 条清单，单独在此补记；清理后远程分支数量按实时 `git ls-remote` 回读为准，不把本节补记冒充为初始复核结论。

## 七、段 79 自身功能分支清理补记

按同一三条件复核本段新建、已合并的功能分支后清理，避免「要求清理旧分支却留下自己的分支」：

| 分支 | HEAD SHA | 关联已合并 PR | 三条件复核 | 处置 |
|---|---|---|---|---|
| `feat/multi-ai-daily-feedback-group-parity-20261230` | `23a9e717cdf863dae8c9253c3f2d46b2f9cdeaf4` | #367（`merged_at=2026-12-30T01:26:09Z`，merge commit `5bc4ee880f04517a9d537b108664f0ebe7e8458f`） | HEAD 是 main `5bc4ee8` 祖先（`git merge-base --is-ancestor` 通过）；#367 已合并；开放 PR 中该 head 无条目 | **删除并登记**，恢复方式 `git push origin 23a9e717cdf863dae8c9253c3f2d46b2f9cdeaf4:refs/heads/feat/multi-ai-daily-feedback-group-parity-20261230` |

删除前后回读：远程分支 60 → **59**（`git ls-remote origin refs/heads/<分支>` 返回 0 行）；main `5bc4ee8`、runtime-data `b9547da` 未改动；未关闭/编辑任何 PR、未改 workflow / cron / Secret / Runner / 通知 / 交易 / 调度，未 dispatch / rerun / cancel。开工与删除前均按段 78 并发纪律回读近 20 个 Actions run 的 headBranch、workflow 触发面（无 `on: delete`）、两仓 `.git/*.lock` 与本地进程，确认另一 AI 窗口（U30 系列，#365 仍开放）无新写入，删除动作不干扰并发窗口。

## 八、段 80 自身功能分支清理补记

按同一三条件复核本段新建、已合并的功能分支后清理：

| 分支 | HEAD SHA | 关联已合并 PR | 三条件复核 | 处置 |
|---|---|---|---|---|
| `feat/multi-ai-daily-feedback-field-coherence-20261230` | `1e4c7d90381fcb8b59e4f8306dd838b41667aa70` | #368（`merged_at=2026-12-30T01:44:59Z`，merge commit `26da6106b86ca5b9ca41710505640abc46927771`） | HEAD 是 main `26da610` 祖先（`git merge-base --is-ancestor` 通过）；#368 已合并；开放 PR 中该 head 无条目 | **删除并登记**，恢复方式 `git push origin 1e4c7d90381fcb8b59e4f8306dd838b41667aa70:refs/heads/feat/multi-ai-daily-feedback-field-coherence-20261230` |

删除前后回读：远程分支 60 → **59**（`git ls-remote origin refs/heads/<分支>` 返回 0 行）；main `26da610`、runtime-data `b9547da` 未改动；未关闭/编辑任何 PR、未改 workflow / cron / Secret / Runner / 通知 / 交易 / 调度，未 dispatch / rerun / cancel。开工、合并前与删除前均按段 78 并发纪律回读三仓 HEAD、开放 PR、近 15 个 Actions run 的 headBranch、workflow 触发面（无 `on: delete`）、两仓 `.git/*.lock` 与本地进程，确认另一 AI 窗口（U30 系列，#365 仍开放，最后活动 01:06:33Z）无新写入，删除动作不干扰并发窗口。

## 九、段 81 自身功能分支清理补记

按同一三条件复核本段新建、已合并的功能分支后清理：

| 分支 | HEAD SHA | 关联已合并 PR | 三条件复核 | 处置 |
|---|---|---|---|---|
| `feat/multi-ai-daily-feedback-provenance-parity-20261230` | `89cebf120eb1b1050dccc3fb9c5d9ae0e10ff20c` | #372（`merged_at=2026-12-30T02:19:39Z`，merge commit `e42b5d4bcd76f0c77a0e3f4528b4fbdfdcb39d41`） | HEAD 是 main `e42b5d4` 祖先（`git merge-base --is-ancestor` 通过）；#372 已合并；开放 PR 中该 head 无条目 | **删除并登记**，恢复方式 `git push origin 89cebf120eb1b1050dccc3fb9c5d9ae0e10ff20c:refs/heads/feat/multi-ai-daily-feedback-provenance-parity-20261230` |

删除前后回读：远程分支 **63 → 62**（`git ls-remote origin refs/heads/<分支>` 返回 0 行）；main `e42b5d4`、runtime-data `b9547da` 未改动；未关闭/编辑任何 PR、未改 workflow / cron / Secret / Runner / 通知 / 交易 / 调度，未 dispatch / rerun / cancel。开工、合并前与删除前均按段 78 并发纪律与 `EVIDENCE_DRIVEN_PROGRESS_001` 回读三仓 HEAD、全量开放 PR、近 18 个 Actions run 的 headBranch、workflow 触发面（无 `on: delete`）、两仓 `.git/*.lock` 与本地进程；本轮并发窗口先合并 #369（20 提交），后又新增 #370 / #371 等 Draft 与多个功能分支，远程分支数因此上升到 63，本节补记不冒充初始 92 分支复核结论，数量按实时 `git ls-remote` 回读为准；删除只作用于本段已合并分支，不干扰并发窗口。

## 十、段 82 自身功能分支清理补记

按同一三条件复核本段新建、已合并的功能分支后清理：

| 分支 | HEAD SHA | 关联已合并 PR | 三条件复核 | 处置 |
|---|---|---|---|---|
| `feat/multi-ai-daily-feedback-membership-parity-20261230` | `239508b3dac5b816cc56b06d2f402821c1ba55f8` | #375（`merged_at=2026-12-30T02:35:31Z`，merge commit `275d5ba357f2291c8d227bef7eb027e91035c16d`） | HEAD 是 main `275d5ba` 祖先（`git merge-base --is-ancestor` 通过）；#375 已合并；开放 PR 中该 head 无条目 | **删除并登记**，恢复方式 `git push origin 239508b3dac5b816cc56b06d2f402821c1ba55f8:refs/heads/feat/multi-ai-daily-feedback-membership-parity-20261230` |

删除前后回读：远程分支 **67 → 66**（`git ls-remote origin refs/heads/<分支>` 返回 0 行）；main `275d5ba`、runtime-data `b9547da` 未改动；未关闭/编辑任何 PR、未改 workflow / cron / Secret / Runner / 通知 / 交易 / 调度，未 dispatch / rerun / cancel。开工、合并前与删除前均按段 78 并发纪律与 `EVIDENCE_DRIVEN_PROGRESS_001` 回读三仓 HEAD、全量开放 PR、近 20 个 Actions run 的 headBranch、workflow 触发面（无 `on: delete`）、两仓 `.git/*.lock` 与本地进程；本轮并发窗口关闭 #370 / #371（均未合并）并新建 #373（四向规则 ID 对账，非 Draft、`clean`）与 #374（Draft），远程分支数因此上升，本节补记不冒充初始 92 分支复核结论，数量按实时 `git ls-remote` 回读为准；删除只作用于本段已合并分支，不干扰并发窗口。

## 十一、段 83 自身功能分支清理补记

按同一三条件复核本段新建、已合并的功能分支后清理：

| 分支 | HEAD SHA | 关联已合并 PR | 三条件复核 | 处置 |
|---|---|---|---|---|
| `feat/multi-ai-daily-feedback-count-seat-conservation-20261230` | `c9e6469b1c8e30b9b9cdde8d2bd87f0f97d510ce` | #376（`merged_at=2026-12-30T02:49:20Z`，merge commit `d67ad4fb8c5329ca9dcc83ce96302a3ef88f7613`） | HEAD 是 main `d67ad4f` 祖先（`git merge-base --is-ancestor` 通过）；#376 已合并（`state=MERGED`）；开放 PR 中该 head 无条目（0 条） | **删除并登记**，恢复方式 `git push origin c9e6469b1c8e30b9b9cdde8d2bd87f0f97d510ce:refs/heads/feat/multi-ai-daily-feedback-count-seat-conservation-20261230` |

删除前后回读：远程分支 **68 → 67**（`git ls-remote origin refs/heads/<分支>` 返回 0 行）；main `d67ad4f`、runtime-data `b9547da` 未改动；未关闭/编辑任何 PR、未改 workflow / cron / Secret / Runner / 通知 / 交易 / 调度，未 dispatch / rerun / cancel。开工、合并前与删除前均按段 78 并发纪律与 `EVIDENCE_DRIVEN_PROGRESS_001` 回读三仓 HEAD、全量开放 PR、近 20 个 Actions run 的 headBranch、workflow 触发面（无 `on: delete`）、两仓 `.git/*.lock` 与本地进程；本轮并发窗口 #373（四向规则 ID 对账）与 #374（U30 P6 休眠规则审计）仍开放且 `mergeStateStatus=DIRTY`，远程分支数因并发窗口新建分支上升到 68，本节补记不冒充初始 92 分支复核结论，数量按实时 `git ls-remote` 回读为准；删除只作用于本段已合并分支，不干扰并发窗口。

## 十二、段 84 自身功能分支清理补记

按同一三条件复核本段新建、已合并的功能分支后清理：

| 分支 | HEAD SHA | 关联已合并 PR | 三条件复核 | 处置 |
|---|---|---|---|---|
| `feat/multi-ai-daily-feedback-narrative-parity-20261230` | `9397002f47e6e826529b40e8c6525678f8d3f3e8` | #379（`merged_at=2026-12-30T03:04:24Z`，merge commit `83308ef3f659582243c77c959b448097951fdabf`） | HEAD 是 main `83308ef` 祖先（`git merge-base --is-ancestor` 通过）；#379 已合并（`state=MERGED`）；开放 PR 中该 head 无条目（0 条） | **删除并登记**，恢复方式 `git push origin 9397002f47e6e826529b40e8c6525678f8d3f3e8:refs/heads/feat/multi-ai-daily-feedback-narrative-parity-20261230` |

删除前后回读（段 84）：远程分支 **70 → 69**（`git ls-remote origin refs/heads/<分支>` 返回 0 行）；main `83308ef`、runtime-data 仓 `commits/main` 回读 404（如实 UNKNOWN）、云仓 `b2f02af` 未因删除改动；未关闭/编辑任何 PR、未改 workflow / cron / Secret / Runner / 通知 / 交易 / 调度，未 dispatch / rerun / cancel。开工、合并前与删除前均按段 78 并发纪律与 `EVIDENCE_DRIVEN_PROGRESS_001` 回读三仓 HEAD、全量开放 PR、近 20 个 Actions run 的 headBranch、workflow 触发面（无 `on: delete`）、两仓 `.git/*.lock` 与本地进程；本轮并发窗口先关闭 #373 / #377（均未合并）并新建 #378（四向规则 ID 动态对账，`CLEAN`）等分支，另有 `xiaoyi-scheduled-run` 自然调度 run 在 main 上执行，远程分支数因此上升到 70，本节补记不冒充初始 92 分支复核结论，数量按实时 `git ls-remote` 回读为准；删除只作用于本段已合并分支，不干扰并发窗口或自然调度。

## 十三、段 85 自身功能分支清理补记

按同一三条件复核本段新建、已合并的功能分支后清理：

| 分支 | HEAD SHA | 关联已合并 PR | 三条件复核 | 处置 |
|---|---|---|---|---|
| `feat/multi-ai-daily-feedback-seat-admission-parity-20261230` | `a2fae1591e6b751e412732c36b0abbad4b2b790b` | #381（`merged_at=2026-12-30T03:26:31Z`，merge commit `ba86f6b0a6ff3e79ab6d0098967c66ea2d184ea9`） | HEAD 是 main `ba86f6b` 祖先（`git merge-base --is-ancestor` 通过）；#381 已合并（`state=MERGED`）；开放 PR 中该 head 无条目（0 条） | **删除并登记**，恢复方式 `git push origin a2fae1591e6b751e412732c36b0abbad4b2b790b:refs/heads/feat/multi-ai-daily-feedback-seat-admission-parity-20261230` |

删除前后回读：远程分支 **70 → 69**（`git ls-remote origin refs/heads/<分支>` 返回 0 行）；main `ba86f6b`、runtime-data 仓 `commits/main` 回读 404（如实 UNKNOWN）、云仓 `a1c9b21` 未因删除改动；未关闭/编辑任何 PR、未改 workflow / cron / Secret / Runner / 通知 / 交易 / 调度，未 dispatch / rerun / cancel。开工、合并前与删除前均按段 78 并发纪律与 `EVIDENCE_DRIVEN_PROGRESS_001` 回读三仓 HEAD、全量开放 PR、近 20 个 Actions run 的 headBranch、workflow 触发面（无 `on: delete`）、两仓 `.git/*.lock` 与本地进程；本轮并发窗口新建 #380（U30 休眠规则架构，`CLEAN`），#378 / #374 仍开放，远程分支数因此上升到 70；另有 `xiaoyi-scheduled-run` 自然调度产物 `2a91640`（仅 `reports/` 4 文件）使 main 前进，本段已 `git pull --ff-only` 刷新后再建分支，如实登记为自然调度产物、不冒充定时任务首次运行回执。首个精确 HEAD `8b119c0` 的 `unit-tests` check failure 由 CI 跨仓路径守卫引起，按实测更正守卫后新 HEAD `a2fae15` 两项 check 与两个 workflow 全 SUCCESS，未 rerun / cancel。本节补记不冒充初始 92 分支复核结论，数量按实时 `git ls-remote` 回读为准；删除只作用于本段已合并分支，不干扰并发窗口或自然调度。


## 十四、2026-12-30｜U30休眠规则与跨窗口候选状态

| 项目 | 当前状态 | 处置 |
|---|---|---|
| PR #378 四向规则ID守卫 | 旧HEAD `2cf107328c6aef6ae57ded84383c2a7418cf113e`，2219 tests / OK，但main已前进6 commits | 需基于最新main重建，重新核对新增规则ID，旧绿灯不作为当前验收 |
| PR #380 U30休眠规则/架构审计 | 分支 `docs/u30-dormant-rules-architecture-current-main-20261230-r1`，原HEAD `ddd8cc1284199d74519340146eeb5ad7e0c83567`；2274 tests / OK；Freshness因base过期/behind 3失败 | 本轮以最新main `3a53215d3a51113c3e3ac1a80b0f2db896ae39eb`重建，待精确HEAD CI与Freshness |
| PR #374旧U30审计 | 已关闭、未合并 | 替代关系已记录；旧ref待核验后清理，关闭不等于删除 |
| PR #379多AI叙事一致性 | 已合并，merge SHA `83308ef3f659582243c77c959b448097951fdabf` | 与本轮U30文档PR无关 |
| PR #38/#34/#25 | 270/1495/45；202/1516/47；83/1538/43 | 不整支合并，选择性复用；共享文件单写者 |

分支ref清理仍需逐项满足：目标HEAD已由main完整承接、无开放PR/Issue依赖、无其他窗口认领；当前连接器无受支持的branch-delete动作，不把“已关闭”描述为“已删除”。


## 十五、2026-12-30 03:55Z｜并行PR与U30 P6最新回读（覆盖前述历史状态）

- 当前main：`ce3d6756e54799c19792122d5d1e65324a2c39a0`。
- PR #378旧规则守卫分支已关闭、未合并；其功能由当前main重建的PR #384承接。PR #384 HEAD `80846892562f8880cbaf0b337bce5c261c1550a4`，44/44/44/44，Full-mode Run `52674032312` / Job `163011891828` **2277 tests / OK**，manifest 29/0/2；Freshness Run `52674032337` / Job `163011891940`成功，精确base/head、behind=0。
- PR #380 U30文档候选最新HEAD `9625fbaa2528e8e46c142bd9c89460497e454b30`，4 ahead / 0 behind、9 paths；Full-mode Run `52674426214` / Job `163013186179` **2276 tests / OK**，manifest 29/0/2；Freshness Run `52674426138` / Job `163013186051`成功，base/head精确匹配、behind=0、event_base_sha_stale=false、reasons=[]。PR仍开放未合并。
- PR #374已关闭为superseded；远程旧ref仍待独立清理核验，不能把关闭等同删除。PR #379是已合并的多AI叙事规范，不是U30文档PR。
- P6证据已更正：main测试`tests/test_u30_isolated_mode.py`直接实例化`U30CrossBoard(mode="test")`，使用合成U13/U01/U02/U03与市场/板块输入，连续运行两次，观察`newly_observed`→`role_expanded`，只写`state.test.sqlite`与`shared_pool-test`。这是U30类的合成CI烟测，不是自然数据运行、注册、调度或生产验收。
- 高层`docs/blueprint.md` P6摘要行仍旧标“未开始”；因PR #34/#38也修改该共享文件，本PR不覆盖该行，留待共享写入者协调后同步。PR #38/#34/#25当前陈旧度分别270/1495/45、202/1516/47、83/1538/43；不整支合并。

## 十四、段 86 自身功能分支清理补记

按同一三条件复核本段新建、已合并的功能分支后清理：

| 分支 | HEAD SHA | 关联已合并 PR | 三条件复核 | 处置 |
|---|---|---|---|---|
| `feat/hunyuan9815-model-inference-feedback-20261230` | `6fc22882b4aab11f015d4a148b9af7d4de23cbf5` | #386（merge commit `5878f43aaca25a2f788e2e2634d4da8f87e06370`） | HEAD 是 main `5878f43` 祖先（`git merge-base --is-ancestor` 通过）；#386 已合并（`state=MERGED`）；开放 PR 中该 head 无条目（0 条） | **删除并登记**，恢复方式 `git push origin 6fc22882b4aab11f015d4a148b9af7d4de23cbf5:refs/heads/feat/hunyuan9815-model-inference-feedback-20261230` |

删除前后回读：`git ls-remote origin refs/heads/<分支>` 返回 **0** 行；远程分支数删除前后按实时回读均为 **76**（本轮并发窗口并行新建分支抵消，不冒充初始 92 分支复核结论），本单元段 74–86 功能分支 `git ls-remote` grep **无残留**；main `5878f43`、云仓 `f64be89`、runtime-data 仓 `commits/main` 回读 404（如实 UNKNOWN）；未关闭/编辑任何 PR、未改 workflow / cron / Secret / Runner / 通知 / 交易 / 调度，未 dispatch / rerun / cancel。开工、合并前与删除前均按段 78 并发纪律与 `EVIDENCE_DRIVEN_PROGRESS_001` 回读三仓 HEAD、全量开放 PR（15 个）、近 20 个 Actions run 的 headBranch、workflow 触发面（无 `on: delete`）、两仓 `.git/*.lock` 与本地进程。

本轮并发事实：main 在本段建分支后连续前进 `#382`（U27 修复）、#383 迁移连续性系列 4 提交 + 2 个状态补记提交，两次 `git merge origin/main` 汇合，`PROGRESS.md` 顶部冲突按「保留双方」解决；中间 HEAD `fea021e` 的 `Pull request branch freshness` Run `52674944515` 因 behind 2 失败，最终 HEAD `6fc2288` 同 workflow Run `52674988581` SUCCESS，按实测分开登记、未 rerun / cancel。`xiaoyi-scheduled-run` 自然调度产物不冒充定时任务 `22163013` 首次运行回执或日频自动执行已生效。


## 2026-12-30 04:22Z｜U30与共享PIT分支承接状态

- PR #391的共享PIT engine core已合入main（merge `e795b879ac3de91a6a6de917ce78c52a124cd208`）；PR #387已closed/unmerged，旧分支保留，不删除。
- PR #392原文档候选基于旧main `ba074a429f4f14ce0114f7f62aafa0176a6595e6`，在#391合入后compare为11 ahead / 6 behind；其九文件有效内容正迁移到当前main successor，不直接合并旧分支。
- 旧U30文档工作分支（framework-sync、P4/P5/P6 sync/evidence refresh）均无对应Open PR；相对当前main分别behind 38–84 commits，或无独有ahead提交。它们的可用P4/P5/P6证据已选择性汇入当前U30专属文档；不整支合并，不删除分支。
- README、PROGRESS、docs/blueprint.md仍是其他工作线的共享文件，未在本候选改动；后续需由对应单写者按当前main刷新。


## 2026-12-30｜P5 OutcomeLedger分支收敛

- PR #396已合入main（merge `d8b63aa0246b23a4d33de4e4891731a387e37327`）；PR #394关闭为superseded/unmerged。旧PR #394分支保留，不删除。
- PR #38仍Open/Draft，但其共享PIT engine core已由PR #391合入、OutcomeLedger模块已由PR #396合入；#38后续只应处理尚未移植的ReplayContext/adapter/UnitBase/UnitStore差异，避免重复提交engine/ledger文件。
- 适配器当前main兼容性检查发现ReplayContext字段与UnitStore事件时间语义差异，尚未开始代码迁移；没有生产接线。
