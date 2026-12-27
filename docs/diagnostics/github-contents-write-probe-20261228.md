# GitHub Contents API write-route probe

- Purpose: verify the connected GitHub integration can write UTF-8 repository contents without touching `main`.
- Repository: `liyinghui0002/xiaoyi-astock`.
- Base ref: `main` at `924b8634d6dfe6403c7b7997060424a25b457a8b`.
- Branch: `diagnostics/github-contents-write-recovery-20261228`.
- Scope: isolated diagnostic branch only; no workflow, schedule, Secret, Runner permission, trading logic, or U08 data changes.
- Result is recorded by the GitHub commit and subsequent file read-back, not by this text alone.
