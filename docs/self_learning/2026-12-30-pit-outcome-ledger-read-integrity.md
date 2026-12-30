# PIT OutcomeLedger读取完整性与并发保护（2026-12-30）

## 背景与复核纠偏

- PR #38旧分支 `gpt/pit-backtest-mechanism-20261223` 的E-101追加侧修复已存在：append时逐行重算label_id/record_sha256，损坏行fail-closed，并用fcntl LOCK_EX保护read/dedupe/append；测试 `test_tampered_existing_row_cannot_suppress_valid_append` 已存在。
- 旧分支最新文档HEAD为 `52fb8cfe135a8949e25241e0c6f25e1f050b6aa5`，记录PIT 73项与U28 117项历史成功回执；但该分支相对当前main严重陈旧，不整支合并。
- 复核发现旧 `load_available_outcomes()` 没有共享读锁，并对损坏JSON/哈希不匹配行静默continue，可能与append并发读取到部分行，或在数据损坏时静默学习部分账本。

## 本轮修复设计

- 只选择性移植共享 `research/pit_backtest/outcome_ledger.py`，不移植旧U26实现、旧case identity、`core/unit.py`、`core/replay.py`或生产接线。
- 读取时使用 `fcntl.LOCK_SH`；追加继续使用 `LOCK_EX`，形成同一文件锁协议。
- 读取时复用既有label_id与record_sha256校验；任一行JSON/结构/哈希不合法，整次读取返回 `status=invalid_ledger`、空 `by_case_id`，不静默忽略损坏行。
- 对外返回状态/无效行计数；未成熟标签仍不进入可用结果；冲突case_id不选任一条；proxy reconstruction不晋升学习标签。
- 新增独立专项测试，覆盖append幂等、tampered append fail-closed、有效/未成熟标签、tampered/malformed read fail-closed、共享锁、proxy拒绝、case冲突。

## 边界

- 这是共享研究账本模块，不是U26生产集成；不改变U26 v2.1的 `unit:symbol:pick_date` 身份键、pending历史、状态目录或调度。
- record_sha256是内容校验和，不是HMAC/数字签名；不能抵抗有权同时修改数据与重算哈希的恶意写入者。访问控制/私有存储仍是独立要求。
- Linux/CI通过fcntl提供进程间锁；跨平台/网络文件系统语义未验证。
- 当前主线承接候选分支 `feat/pit-outcome-ledger-read-integrity-current-main-r2-20261230`，当前主线基线为 `e383b5f6b7cb6b21ba001e04b2887eb4f8894584`；新分支精确HEAD CI待执行；未合并、未接U30、未生产运行。


## 追加边界：末行缺少JSONL换行符

代码复核发现：append侧虽然校验每行JSON和哈希，但若最后一条有效JSON记录缺少终止换行符，直接追加新记录会把两条JSON拼接。修复是在持有LOCK_EX并完成现有行校验后，仅当确有新记录要追加且文件末尾不是\n时，先追加一个换行分隔符，再写新记录；不回写旧字节。专项测试验证原有字节保持前缀、两行均可独立解析。


## 合并回执与U30 adapter后续边界（2026-12-30）

- PR #396已合入main，merge `d8b63aa0246b23a4d33de4e4891731a387e37327`，源HEAD `a2fed350d60f02f6c685a28f2efcd06747913bd6`。
- 精确HEAD Full-mode Run `52679920476` / Job `163031258066`：2324 tests / OK；专项ledger 10 tests / OK；manifest 29 units / 0 errors / 2 warnings。Freshness Run `52679920465` / Job `163031257982` SUCCESS。
- 模块现在位于main，但仍是共享研究账本；没有接入U26或U30生产流程。
- 旧PR #38的adapter不兼容当前main：ReplayContext缺少旧adapter传入的evidence_mode；UnitStore.record_finding使用墙钟now_iso且UnitBase不传replay as_of。后续需单独评审replay事件时间的增量传递，不能删除历史时间断言来掩盖偏差。
