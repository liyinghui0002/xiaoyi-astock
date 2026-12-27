# 2026-12-27｜通道假阴性、迟到回执与小文件同步：手册条目的实证与融合

> 性质：自我学习记录，融合《上传受限、内存/运存防爆与密钥脱敏处理手册》（仓内 `docs/ops-security.md`，2026-12-19）与 2026-12-27 小艺选股迭代中的实际困难与解决办法。
> 依据：main `ef64b1a7` 之前的本轮操作链（PR #180 → main `3cec4afb` → `ef64b1a7`）；run/Run/Job 见下文。
> 边界：本文不含任何真实凭证值；不构成对已暴露凭证继续使用的许可。

## 2026-12-28｜PushPlus邮件触发→微信真实设备收件回执

- **已验证的历史成功路线**：Gmail发出一封普通测试邮件 → 既有PushPlus邮件触发地址 → 微信服务号/公众号通知。12月20日已有一次成功案例；12月27日再次复测，Gmail发送记录时间`2026-12-27T20:50:50Z`，主题“【小艺微信通知复测】”，用户于北京时间`2026-12-28 04:50:55`确认微信设备实际收到。这是DEVICE_DELIVERY_CONFIRMED，不只是HTTP/API accepted。
- **保留原路由**：复测沿用原有邮件触发目标和原收件范围；文档不记录触发邮箱地址、Token、密码或其他凭证。用户已授权的单次固定测试已完成，不重复发送第二条测试消息。
- **不要混淆两个PushPlus接口**：Gmail→PushPlus邮件触发是已实际送达的路线；`core.notifications.send_pushplus`使用`PUSHPLUS_TOKEN`直接调用API，是另一条路线。公开Runner直接API烟测因该Runner没有渠道Token而`not_configured`，不能据此判定邮件触发路线失效。私仓Secret值未读取。
- **U27生产worker边界**：当前`scheduled-run.yml`仅在`U27_NOTIFICATIONS_ENABLED=true`且`U27_NOTIFICATIONS_APPROVED=true`时调用worker，并要求`is_market_notification_window`放行；worker渠道顺序QQ SMTP→PushPlus API→WeChat Official，任一渠道`accepted`即停止，属于失败回退，不是全渠道广播。单元测试使用mock provider；这次Gmail邮件触发的实收不能冒充U27 worker/PushPlus API/WeChat Official各自已恢复。
- **当前结论**：历史Gmail→PushPlus邮件触发→微信路线已恢复并有用户设备实收；U27定时worker仍default-off，真实生产外发未启用/未验收。未更改Secret、变量、收件人、生产Cron、通知开关或交易逻辑；没有再次外发。
## 任务介绍

本轮在 `liyinghui0002/xiaoyi-astock` 落地“调度覆盖只读审计”（PR #180，`SCHEDULE_COVERAGE_AUDIT_001`），过程中遇到三个与本手册主题直接相关的困难，全部按手册办法解决，并把经验回填到 `docs/ops-security.md` 第三章/第五章与 `fingerprints.md`。

## 困难与解决办法（按手册分类）

### 1. 凭证层：单通道 401/404 假阴性（对应手册 3.5 / E1–E5）

- **现象**：用某个客户端通道携带 GitHub 令牌调用 API，连续 401（读取仓库 404）；git push 报 `Invalid username or token`。一度误判“令牌已被撤销、云仓写入不可行”。
- **手册办法（实际执行）**：按 3.5 表新增的“同一 Token 不同客户端结果矛盾”条目处理——换用已授权的另一通道（curl）对同一接口复核：`GET /user` → 200，`GET /repos/liyinghui0002/xiaoyi-astock` → 200，创建 PR → 201，合并 → 200。
- **结论**：权限一直存在，问题出在客户端通道，不在凭证。教训：**单一通道的 401/404 不能作为“无权限/仓库不存在”的结论；必须换授权通道复核**。fingerprint：`client_channel_false_negative`。
- **E 级对应**：该误判跳过了 E4（认证成功）/E5（权限足够）的实测，用客户端表现冒充服务端结论；正确做法是官方接口最小只读验证后再判断。

### 2. 数据层：真实回执被严格文件名正则漏读（对应手册“没读到≠没有发生”）

- **现象**：runtime-data 的 `ci_global_collect_20261227_114448_564866_52052363091.json` 带额外后缀；严格正则 `ci_<group>_<date>_<time>.json` 匹配失败，导致审计把 12-27 周末 `global_collect` 误判为 `missing`。
- **解决**：文件名解析放宽为允许后缀，并新增回归测试（13 tests → 549 tests OK，Run `52054251198` / Job `160952207098`）。
- **教训**：审计工具的“缺失”结论必须先排除解析层漏读；输出中区分“持久化回执缺失”与“平台未触发”。

### 3. 时序层：迟到补跑回执的判读（对应手册“证据分级”）

- **现象**：12-27 `global_collect` 计划 08:00，实际回执 11:44 开始（`status=done`，`u15_global_review=partial`），是补跑。
- **解决**：审计结论从 `missing` 改判 ok（late 补跑），保留时点偏差供归因，不笼统记“失败/正常”。
- **同日对照**：12-25 的 `afterhours/close/daily/weekly` 为“直接成功 + watchdog catchup”双跑，审计明确标记 4 组 duplicate——“最新尝试为准、绿色回执不能掩盖重复执行”。

### 4. 上传层：小文件写入规范的实际应用（对应手册 2.2 / 回读校验）

- 本轮全部写入均为 < 1 MB 文本，按分档走 Git push / PR / squash 合并常规通道；未构造超大单请求，未把文件内容贴进聊天正文。
- 每次写入后回读远程 HEAD SHA（`3cec4afb`、`ef64b1a7`）与 CI Run/Job 作为回执，等价于“上传后回读校验 SHA-256”的精神。
- 凭证只在受控通道内存中使用，未写入仓库/文档/日志/提交；任务结束即清理临时载体。

## 防复发规则（可复用）

1. 凭证异常先分层：客户端通道 → 请求是否实际发出 → 服务端状态码 → 权限范围（E1–E5），单通道失败禁止直接定性。
2. 审计/解析工具输出“缺失”前，先构造“存在但格式不同”的反例测试（如带后缀文件名）。
3. 迟到回执单列 `late`，不与 `ok`/`missing` 混同；重复执行单列 `duplicate`，不让绿色回执掩盖。
4. 云仓同步的最小回执：PR 号、精确 HEAD SHA、Run/Job ID、artifact ID、时间戳；不贴正文、不贴凭证。
5. 已暴露于聊天的完整凭证仍应撤销轮换；本文经验不构成对旧凭证继续使用的许可。

## 关联证据

- PR #180：https://github.com/liyinghui0002/xiaoyi-astock/pull/180（合并后 main `3cec4afb`）
- CI：PR HEAD `63bec704` `unit-tests` SUCCESS；合并后 Run `52054251198` / Job `160952207098` SUCCESS，Artifact `17953093226`
- 回执更新闭环：main `ef64b1a7`
- 手册融合：`docs/ops-security.md` 3.5 表新增“同一 Token 不同客户端结果矛盾”条目；5.4 新增本轮实证


## 2026-12-28｜当前GitHub连接器Contents API写入复核

### 本轮复核过程

- 历史档案已证明：2026-12-27曾发生客户端通道401/404假阴性；同一授权凭证改用curl后，`GET /user`与目标仓库读取成功，并成功创建PR、合并。权限当时并未丢失。
- 本轮重新检查当前GitHub工具目录，确认存在 `create_file`、`update_file`、`fetch_file` 等文件Contents API动作；此前对话没有先盘点这些动作，是“没有权限”误判的重要流程原因。
- 为避免碰生产主线，从main HEAD `924b8634d6dfe6403c7b7997060424a25b457a8b`建立隔离分支 `diagnostics/github-contents-write-recovery-20261228`，通过 `create_file` 成功写入临时探针。GitHub返回commit `bb60c1f2c6affa927e8507bd7437c50703a91cd9`；随后通过 `fetch_file`回读，Blob SHA `64009b793a2c1b3cd552b3192a5741a6403c8932`，正文逐字一致。之后删除临时探针文件；隔离分支保留提交历史，main没有被修改。

### 根因与纠偏

1. 把“某次客户端/连接器调用失败”错误扩大成“GitHub账号没有仓库写权限”。
2. 没有按历史规则先查成功案例、当前动作目录和替代写入接口；尤其遗漏Contents API文件写入动作。
3. 把仓库可读、文件可写、Actions写权限、Secret可见性、Runner权限混为一谈。它们必须按目标动作分别实测。

### 当前结论与边界

- `liyinghui0002/xiaoyi-astock`：本轮GitHub连接器Contents API在隔离分支的写入与回读已验证成功。
- 这不自动证明其他私有仓库、Actions权限、Secret读取、Runner权限或生产调度权限；每个目标动作按需单独验证。
- 不要求用户重复授权、不索取PAT、不回显任何凭据；不在main做权限探针。

### 防复发操作顺序

1. 读取AGENTS/启动自检/进度和相关成功案例，确认正确仓库、分支与当前HEAD。
2. 盘点已连接GitHub动作目录，明确本次需要Contents API、Git refs、PR还是Actions权限。
3. 先查历史curl/官方连接器成功路线；401/404只作为当前通道的失败证据，不直接推断账号无权。
4. 选择无生产影响的隔离分支做最小写入；更新既有文件前先读取Blob SHA。
5. 写入后回读正文、Blob SHA、commit SHA；再核对compare、PR、Review和精确HEAD CI。
6. 仅在证据覆盖的仓库/动作范围内标记权限已验证；其余权限继续保持UNKNOWN。

### 证据

- 基线main HEAD：`924b8634d6dfe6403c7b7997060424a25b457a8b`
- 探针分支：`diagnostics/github-contents-write-recovery-20261228`
- 探针commit：`bb60c1f2c6affa927e8507bd7437c50703a91cd9`
- 探针Blob SHA：`64009b793a2c1b3cd552b3192a5741a6403c8932`
- 临时文件已删除；隔离分支提交历史保留；main未修改。
