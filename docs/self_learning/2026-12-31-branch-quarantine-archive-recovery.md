# 分支隔离归档缺失恢复与只读验收（2026-12-31）

- **触发**：Branch quarantine eligibility audit Run `52957410953` 对 PR #235/#237/#238 对应的三个 allowlist entries 返回 `archive_missing_hold`；精确检查发现 source branch 与确定性 archive ref 均不存在，但 expected commit objects 仍可读取。
- **核验**：三个源 PR 均已合并关闭；expected SHA 均是当前 main `3cb6e9ffb286b67818ba71f98d7d28add0b7df55` 的祖先（compare `behind_by=0`）；source/archive refs 均无开放 PR head/base 依赖；archive refs 初始确实为404。
- **恢复**：仅重建三个确定性 `archive/quarantine/*` refs，分别指向 manifest 中原样登记的 expected SHA；逐项回读ref SHA，三项全部精确匹配。没有重建原功能分支，没有删除任何ref，没有运行 `--apply`，没有触发workflow_dispatch。
- **状态语义**：恢复后manifest仍保持 `status=eligible`，显式记录 `archive_ref` 与恢复事件；只读审计下一次应从 `archive_missing_hold` 转为 `ready_for_confirmed_quarantine`。只有未来经明确授权执行隔离apply，才会写入 `quarantined_at` 并开始50天保留期；不把ref恢复冒充为隔离apply完成。
- **回归补强**：新增两项测试，分别验证 source/archive 双缺失时 fail-closed，以及 source已缺失但exact archive已恢复时只读审计可进入 `ready_for_confirmed_quarantine` 且不删除任何ref。
- **边界**：本轮只做精确SHA归档引用恢复与测试/文档候选；未删除分支、未永久删除归档、未改main/runtime-data/PR状态/权限/调度/Secret。