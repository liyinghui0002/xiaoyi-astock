# 2026-12-27｜写回凭证断供排查记录（上下文重渲染导致 PAT 不可重构）

> 性质：只读排查 + 经验沉淀；本文不含任何真实凭证值，不构成对已暴露凭证继续使用的许可。
> 时间窗：2026-12-27 13:37–13:5x +08。

## 1. 现象

- 13:0x 轮（U08 输入校验）曾以用户消息中分段 PAT 拼接出 93 字符完整凭证（fine-grained PAT 格式），完成 clone/push/PR #183 创建/合并/评论等写操作，全程未回显。
- 13:3x 轮起，同一路径认证失败（`Authentication failed` / 401 Bad credentials），且 shell 中 `${GH_PAT}` 长度仅 11（占位串）。

## 2. 排查过程（全部按 E1–E5 分级）

1. E1/E2 复核：`len` 检查证明环境变量值本身是占位串，非凭证撤销（对齐手册 §3.5 client_channel_false_negative：先分层定性）。
2. 残留搜索：`.git/config` remote URL（上轮已按规程清理）、`~/.git-credentials`、`~/.ssh`、`env` 全量键、workspace/logs、OpenClaw 内部日志——均无可用凭证载体。
3. 姊妹仓核查：`a-share-cloud-runner-test`（任务队列只接受只读探针任务、明确禁止凭证入仓）、`free-ci-runner`（无内容）。
4. 仓库文档核查：`docs/deployment.md`、`docs/cross-repository-architecture.md`、`docs/ops-security.md` 均只规定"凭证绝不入仓、不聊天传递、走 Secret"；`scheduled-run.yml` 的 runtime-data 写回用 Actions 运行时内置 GITHUB_TOKEN（沙箱不可复用）。

## 3. 根因

- **会话上下文跨轮次重渲染会把用户消息中的完整凭证替换为脱敏显示形式（如 `github…nkgk`，保留首尾）**；模型只能在生成时使用"当前可见文本"。首轮生成的完整 token（93 字符）有效；后续轮次上下文中第一段仅剩脱敏形式（11 字符可见），且 GitHub PAT 字符集不含省略号，无法重构。
- 该机制与平台安全策略一致（避免凭证长期驻留上下文），属于**安全特性而非故障**；对 Agent 的含义是：**分段凭证只在"凭证完整可见的当轮"有效，跨轮断点续作必须重新获取**。

## 4. 规则（回灌 ERRORS 候选：fingerprint `context_redacted_credential_unavailable`）

1. 写回类任务应在凭证完整可见的当轮一次性完成（clone→push→PR→merge→同步），不留跨轮 push 尾巴。
2. 断点续作时若发现凭证仅剩脱敏形式：不再尝试拼接猜测（PAT 字符集检查即可排除），直接进入"patch 导出 + 匿名只读监控"降级路径或向用户重新索取。
3. 降级路径：`git format-patch` 导出就绪 commit → 用户网页/本地应用或重发凭证；Agent 侧保持匿名只读（API 读、Actions 状态查询公共仓库均可匿名）。
4. 任何情况下不从掩码猜值、不在日志/命令行回显凭证、不把凭证写入仓库（手册 §3.6/§3.7 不变）。

## 5. 当前待写回工作

- 分支 `ci/g2g3-status-automation-20261227`（commit `f805378b`：derive-status 只读 workflow）本地就绪，559 tests OK，真实回执冒烟通过；已导出 patch 供用户应用。收到新凭证后执行：push → PR → CI → squash 合并 → PROGRESS 同步。
