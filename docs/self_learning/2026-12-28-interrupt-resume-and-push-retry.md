# 中断续传与 Push 网络失败重试手册（INTERRUPT_RESUME_CHECKLIST_001）

**日期**：2026-12-28（第十九段）
**触发**：长会话多次 SIGTERM 中断、`git push` 报 `Failure when receiving data from the peer`、pull 中断导致本地 main 落后。

## 一、现象

1. exec/process 多次被 SIGTERM 中断（长轮询 `sleep 100 + curl check-runs` 是高发点）。
2. `git push` 偶发 `fatal: unable to access ... Failure when receiving data from the peer`（本轮出现 2 次：xiaoyi-astock PR #266 分支、ai-cloud-workstation main）。
3. 中断后本地 `main` 落后 `origin/main`，编辑 PROGRESS 时 `oldText` 锚点匹配失败。

## 二、断点续传五步只读核对（每次"断点继续"先做，再动文件）

1. `git branch --show-current` + `git log --oneline -1`：本地是否有已 commit 未推送的提交（**本地 commit 不会因中断丢失**）。
2. `git ls-remote origin refs/heads/<branch>`：分支是否真推上去（**无输出=未推** → 直接重试 `git push`，push 幂等）。
3. GitHub API：`pulls/<n>` 看 `state / mergeable_state / merged`；`commits/<sha>/check-runs` 看 CI 结论（**已完成的 CI 可复用，不重复等待**）。
4. 已 merged → `git checkout main && git fetch origin main && git merge --ff-only origin/main`；未 merged 且 CI 绿 → merge API + 删源分支。
5. `git fetch --prune origin` 后远程分支数应回到 **22**（main + runtime-data + 20 open PR）。

## 三、关键教训

- **中断后不能假设上一步完成**：以远程 API 为权威（分支在不在、PR 合没合、CI 什么结论）。
- **本地 main 落后 → edit 锚点失败**：先 `merge --ff-only` 再编辑；不要重建文件。
- **push 网络失败 → 重试一次 + ls-remote 验证**，不重做提交、不重建分支。
- **不因中断 rebase / force push / 改写已合并历史**。

## 四、实证

- PR #264/#265/#266 均以"中断→核查→续做→合并"闭环。
- #265：中断时本地已 commit 未 push，ls-remote 确认后重推，未重做改动。
- #266：首次 push 网络失败，重试成功。
- ai-cloud-workstation main 推送首次失败，重试成功（`765a0a91..51aec89a`）。
- 私有仓问题箱/成功案例已同步：ERROR_BOX.md `ERR-2026-12-28-INTERRUPT-RESUME-AND-PUSH-NETWORK-FAIL-001`、SUCCESS_CASES.md `SUCCESS-2026-12-28-INTERRUPT-RESUME-AND-PUSH-RETRY-001`。
