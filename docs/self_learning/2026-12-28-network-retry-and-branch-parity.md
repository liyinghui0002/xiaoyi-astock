# 网络失败重试 + 分支-主干一致性（提交一致性校验机制）

**日期**：2026-12-28（23:15–23:35 第二十六段）
**基线**：main `84a71dc3`

## 一、网络失败重试经验（复述 + 固化）

- `git push` 报 `Failure when receiving data from the peer`：**commit 已在本地，重推即可**，不重建分支、不重做改动、不 force-push。
- 重推后必须验证：`git ls-remote origin <branch>` 或 `git branch -r` 确认分支已建、再建 PR。
- 轮询 CI 时进程被中断（SIGTERM/aborted）：**已完成的 check 结论可复用**，只需重新查询 `commits/<sha>/check-runs`，不必等待重跑。
- 合并前必查：`pulls/<n>` 的 `state/mergeable/merged` + check-runs 全部 success。

## 二、分支-主干一致性校验机制（本轮新增）

`ci/branch_parity_audit.py`（只读）：
- `local_main` vs `origin/main` 是否同 SHA；
- 工作区是否干净（`git status --porcelain`）；
- 每个远程分支 `git rev-list --left-right --count origin/main...<branch>` → ahead/behind；
- 区分 **own 分支**（`feat/*`、`docs/*` 等我们建的）与 **legacy 分支**（`origin/gpt/*` 旧 draft、`origin/runtime-data`）：
  - own 分支 diverged/ahead/behind → 进 `issues`，`status: attention`；
  - legacy 分支落后属预期 → `legacy_diverged` 只报告，不告警，不 rebase/不删除。
- 只读：不 rebase、不 merge、不 force-push、不删分支（测试断言 git 调用参数不含这些）。

## 三、困难与解决

- **legacy 分支全被判 diverged 导致永远 attention**：20 个 gpt draft + runtime-data 既 ahead 又 behind → 加入 `LEGACY_PREFIXES` 分类，own 分支才是告警对象。
- **"dirty" 误报**：审计时新文件尚未提交 → 属正常；提交后复查应 pass。

## 四、成功案例

- 5 tests OK；全量测试通过；实测输出：own 分支 0 个 diverged，21 个 legacy 记录在 `legacy_diverged`。
- 可复用：**"一致性"要分"我的分支"与"历史遗留分支"**，否则告警噪声会淹没真实漂移。
