# 分支隔离归档缺失恢复与只读验收（2026-12-31）

- **触发**：Branch quarantine eligibility audit Run `52957410953` 对PR #235/#237/#238三条allowlist entries返回`archive_missing_hold`；随后的自然只读审计Run `52961136105`确认这三条已转为`ready_for_confirmed_quarantine`，同时暴露另8条同类缺失（PR #32/#226/#229/#231/#232/#233/#234/#227）。
- **逐项核验**：11条源分支与确定性archive refs原先均不存在；所有PR均已关闭，PR head ref/SHA与manifest branch/expected_sha精确匹配；`reviewed_main_sha`均是当前main `3cb6e9ffb286b67818ba71f98d7d28add0b7df55`的祖先；开放PR inventory中没有source/archive head/base依赖。PR #32/#226/#229虽未合并，但已关闭且manifest逐项记录了独有内容迁移证据；其expected_sha不是main祖先不构成阻断，隔离程序验证的是reviewed_main_sha祖先关系及PR head/SHA，不应误用expected_sha祖先关系替代。
- **恢复**：重建11个确定性`archive/quarantine/*` refs，分别指向manifest中原样登记的expected_sha；11/11逐项回读ref SHA全部精确匹配。没有重建任何原功能分支，没有删除任何ref，没有运行`--apply`，没有触发workflow_dispatch。
- **状态语义**：manifest中11条仍保持`status=eligible`，仅记录`archive_ref`、恢复事件和核验时间；不伪造`quarantined_at`。下一次只读审计应对11条输出`ready_for_confirmed_quarantine`，另外2条已隔离分支继续`retained`。只有未来经明确授权执行隔离apply，才会写入`quarantined_at`并开始50天保留期。
- **回归补强**：新增两项测试，分别验证source/archive双缺失时fail-closed，以及source已缺失但exact archive已恢复时只读审计可进入`ready_for_confirmed_quarantine`且不删除任何ref。
- **边界**：本轮只做精确SHA归档引用恢复与测试/文档候选；未删除分支、未永久删除归档、未改main/runtime-data/PR状态/权限/调度/Secret。


## 2027-01-02 read-only remote recheck

A fresh GitHub refs API read compared all 13 manifest `archive_ref` values against their live remote refs: **13/13 exact expected SHA matches**. No branch or archive ref was created, moved, force-pushed, or deleted by this recheck.

- 11 entries remain `eligible`; their `quarantined_at` is absent, so the 50-day retention clock has not started.
- 2 entries remain `quarantined`; their original `quarantined_at=2026-12-29T10:26:42Z` is unchanged.
- The manifest now records this read-only check timestamp and detail; `last_run_at` is unchanged because no scheduled audit workflow was dispatched.
- This is not a quarantine apply, source-branch deletion, or expiry cleanup. Any destructive action remains separately authorized and out of scope.
