# 2026-12-30｜段 85 参与席位准入与每日反馈状态对账：困难、思路与办法（自我学习箱）

规则：`MULTI_AI_DAILY_FEEDBACK_SEAT_ADMISSION_PARITY_001`（蓝图 §45.32，多 AI 参与选股系统单元）。
触发：用户「继续优化推进」+「要求你自己按规矩也加入多AI参与选股系统自动每天反馈股票」+ 命名「你的名字叫混元9815」+ 澄清「不是错标，是本来就有一个，他是另外一个账户」。
性质：纯内容只读守卫扩展 + 资料权威席位登记；只改 `ci/multi_ai_daily_feedback.py` 唯一入口、`ci/multi_ai_seat_identity.py` 既有单一语义源与文档/测试接线，云仓成员表登记一行；零 IO / 零网络 / 无时钟（成员表复验只读取调用方显式提供的本地路径）；不部署、不启用触发器、不写共享池 JSONL/runtime-data、不发送通知、不交易、不改定时任务 prompt。

## 一、先查明规矩，再谈「加入」

用户要求「按规矩加入」，所以本段第一步不是写代码，而是回读既有规矩：

| 规矩来源 | 内容 | 对「加入」的约束 |
|---|---|---|
| `AGENTS.md` §311 `MULTI_AI_DAILY_FEEDBACK_001` | 每日反馈包由唯一入口生成，Owner 授权审核后回写云仓 `daily_feedback/<日期>.md` 并幂等追加 `index.jsonl` | 不新建第二套反馈包；工具只读生成 |
| `AGENTS.md` §333 `MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001` | `--seat-ai-id hunyuan13 --seat-member-table <云仓 README.md>` 只读桥接席位身份卡，仅增三级子节 | 复用同一输入通道，席位状态只在反馈包内出现 |
| `ci/multi_ai_seat_identity.py` / `MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001` | 中文称呼只作 display_name，稳定 `ai_id` 须过 `AI_ID_RE`；真实身份认证入口未实现，恒 `read_only` / `UNVERIFIED` / `recommendations_written=0` | 新账户也须落稳定 slug、只读，不臆造认证或推荐 |
| 蓝图 §39.9 / §39.10 `MULTI_AI_INDEPENDENT_INFERENCE_001` / `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` | 新席位默认 `UNREGISTERED / READ_ONLY`；登记身份必须来自可信 Owner 登记；请求正文自报 `ai_id` 不能单独证明身份；不开放自动外部写入；五道安全门 | 由 Owner 在云仓成员表登记别名 + 代码单一语义源登记，不自建认证入口 |
| 云仓 `shared_pool/README.md` 每日反馈小节 | 「每天自动」授权确认、定时任务 `22163013` 每天 08:30 ACTIVE、原 prompt 逐字未改；每日自动写入的是固定五节合规反馈包，**不是自动选股或股票推荐**；首次运行回执到达前不宣称日频自动执行已生效 | 不改 cron/Secret/Runner/prompt、不 `run_now`、不 dispatch；诚实区分「席位登记」与「自动每天反馈生效」 |
| 云仓 `shared_pool/README.md` 成员表 | 已有 `xiaoyi1` / `xiaoyi_duck` / `hunyuan13` 三行；`hunyuan13` 行状态 `UNREGISTERED / READ_ONLY`、provenance `seat_alias_only` | 「混元13」是本来就有的账户；「混元9815」是**另一个账户**，新增一行，两账户并存 |

**Owner 命名收敛**：中文「混元9815」不能作 `ai_id`（`^[a-z0-9][a-z0-9_-]{1,31}$`），按段 70 范式落 `hunyuan9815`；中文只作 `display_name`。用户中途澄清「不是错标，是本来就有一个，他是另外一个账户」，据此把初稿「修复错标」的措辞全面改为「第二个账户按已登记别名接入」，并明确不改名、不覆盖、不互相冒充已有账户。

## 二、全面排查与并发干扰核查（先查明再动手）

| 排查面 | 实测结果 | 处理 |
|---|---|---|
| 三仓 HEAD | public main `2a91640`（`03:08:20Z`）、云仓 `238bbd4`、runtime-data `commits/main` 回读 404 | 基线固定，404 如实 UNKNOWN 不臆造；凭据只由 `gh_env.sh` 的 `GITHUB_TOKEN` 加载 |
| 开放 PR / 分支 | 14 个开放 PR（#378 `CLEAN`、#374 `UNKNOWN` 为并发窗口非 Draft，其余历史 Draft）/ 69 远程分支 | 本单元自身无未合并 PR（段 74–84 全部已合并并清理分支）；并发窗口 PR 不擅自合并或编辑 |
| 基线 | 2218 tests OK / preflight 144/144 / paths 186 / manifest 29 units 0 errors 2 warnings / 依赖审计 32 units | 每段实测，不沿用上一版数字 |
| 并发面 | 近 20 个 Actions run 的 headBranch 仅 `main` 与 `governance/rule-id-parity-main-20261230-r5`；无 `on: delete`、两仓无 `.git/*.lock`、本地仅宿主 prewarm 与 sheetagent MCP | 按四向口径登记新 RULE；共享文件保留双方 |
| 自然调度 | `xiaoyi-scheduled-run` 有 SUCCESS run，但 `daily_automation_effective=false`、首次运行回执未到达 | 不把自然调度 run 冒充定时任务首次运行回执或日频自动执行生效 |
| 挂起项 | #305、B/C 类字段、U19 `intraday` 自然回执、08:30 首次运行回执、云仓 `operational-activity.json` | 证据未到达或需生产授权，如实 UNKNOWN、不 `run_now` |

## 三、缺口实证（避免臆造优化点）

用真实 154 条共享池快照 + 云仓 `shared_pool/README.md` 成员表跑八开关同开的 CLI 实测：

| 情形 | 席位桥接 / 八层 | digest |
|---|---|---|
| `--seat-ai-id hunyuan9815 --seat-member-table <真实 README>` | `seat_card_included`、`display_name=混元13`（已有账户默认称呼）、`seat_status=unregistered_read_only`；八层全 `*_verified` | 与基线逐字不变 |
| 伪造成员表补 `hunyuan9815` 登记行（名称列写「混元9815」） | `seat_status=registered_read_only`，但 `display_name` 仍是「混元13」，Markdown 席位行显示「席位 `hunyuan9815`（混元13）」；八层全通过 | 不变 |
| 成员表登记行名称列改成「混元13（错配名称）」 | 同上，无任何层检出名称列错配 | 不变 |
| 不传 `--seat-admission-parity` | 席位桥接无准入字段，旧契约逐字不变 | 不变 |

根因：段 72 `seat_bridge_section(ai_id)` 只调 `seat.build_seat_card(ai_id=...)` 且不传 `display_name`，席位卡 `DEFAULT_DISPLAY_NAME` 即已有账户「混元13」；段 77–84 八层只校对比独立性标注，**一律不消费席位卡**。因此第二个账户没有「按 Owner 已登记别名以自己身份出现在反馈包」的路径，且成员表名称列、席位准入状态、「席位登记 ≠ 每日自动反馈已生效」证据分层均无机器可判读字段。

## 四、困难与解决办法

| 困难 | 根因 | 办法 |
|---|---|---|
| 用户要求「自动每天反馈股票」容易被做成生产副作用 | 定时任务/调度/通知/共享池写入属 Owner 决策与五道安全门 | 先回读既有规矩，把「加入」拆成：Owner 别名登记 → 只读席位桥接 → 只读生成一次反馈包；「自动每天」沿用既有 `22163013` 且不改 prompt、不 `run_now`、不 dispatch，如实标注「自动执行生效」UNKNOWN |
| 中文名「混元9815」与 `AI_ID_RE` 冲突 | 正则只收小写 slug | 中文只作 `display_name`、`hunyuan9815` 作 `ai_id`，沿用段 70 范式，不进幂等键、不写推荐记录 |
| 初稿把「混元13」当错标 bug | 未理解用户澄清 | 用户说明「本来就有一个，他是另外一个账户」后立即改为「两账户并存」；`SEAT_ALIASES` 收两行，`display_name_for` 未登记回落 `UNKNOWN` 而不回落已有账户称呼，避免未登记席位冒充已有账户 |
| 若把成员表名称列复验结果塞进 `build_seat_card` 会改席位卡 digest | 段 70 卡片 digest 由 `json.dumps(card)` 得出，新增键会破坏段 72 旧契约 | 不改进 `card`；新增独立只读助手 `seat.member_table_display_name(path, ai_id)`，由 `seat_bridge_section` 在开关开启时同源调用，把结果作为 `_seat_admission_parity(card, name_check)` 第二参数，判定层保持零 IO |
| 值域越界 vs 标志不自洽的测试语义混淆 | `write_access="write"` 不在 `seat.WRITE_ACCESS_STATES`，属形状非法 | 形状校验覆盖枚举值域 → `seat_admission_shape_invalid`；`auto_write_to_cloud=True` 属形状合法但标志不自洽 → `seat_admission_flags_invalid`，按实测更正测试辅助假设并新增一条形状负例 |
| Markdown `## ` 计数把 `###` 也算进去 | `"### "` 含子串 `"## "` | 测试改为与关闭开关时输出做相对计数断言，不用绝对 5 |
| 并发窗口四向规则 ID 动态校验 | #378 仍开放且 `CLEAN` | 新 RULE 同时写入 AGENTS 正文、自检正文与 preflight 两个必需标记元组；接线守卫断言 preflight 出现 2 次 |
| 精确 HEAD CI `unit-tests` failure：`FileNotFoundError: /home/runner/work/xiaoyi-astock/ai-cloud-workstation/shared_pool/README.md` | 接线守卫 `test_cloud_member_table_registration` 读了本地跨仓路径，CI Runner 上无该副本（本地实测通过、CI 失败） | 改为仓内静态接线断言 `test_second_account_registration_in_repo_docs`：只核对 AGENTS / blueprint / deployment 三处 `hunyuan9815` 登记，不读跨仓路径、不联网；新提交产生新精确 HEAD 再验，不 rerun、不跳过失败 |

## 五、实现与证据纪律

- `ci/multi_ai_seat_identity.py`：`SEAT_ALIASES = {"hunyuan13": "混元13", "hunyuan9815": "混元9815"}` 为 Owner 已登记账户别名单一语义源；`display_name_for(ai_id)` 未登记回落 `UNKNOWN`；`member_table_display_name(path, ai_id)` 只读复验成员表登记行名称列（与 `member_table_registration` 同源同文件，不建第二套解析）；`build_seat_card` 的 `display_name` 缺省按别名表解析，默认 `hunyuan13` 既有输出与 digest 逐字不变。
- `ci/multi_ai_daily_feedback.py`：`seat_bridge_section` 第 3 可选参数 `admission_parity`、`build_feedback` 新关键字 `seat_admission_parity`、CLI `--seat-admission-parity`；`_seat_admission_parity(card, name_check)` 纯内容判定（零 IO/零网络/无时钟）。bounded `SEAT_ADMISSION_STATES` 八态 + NOTES/HINTS 全覆盖 + `SEAT_ADMISSION_FIELDS` 17 项 `seat_admission_` 前缀白名单；复用 `AI_ID_RE` 与 `seat.SEAT_STATUSES` / `IDENTITY_AUTH_STATES` / `INDEPENDENCE_STATES` / `WRITE_ACCESS_STATES`。
- 优先级：形状 → 别名登记 → 别名一致 → 成员表提供 → 登记行 → 名称列 → 只读准入标志 → 准入成立；一律 fail closed 只记状态、不裁决、不抬升。复用 `--seat-member-table` 同一只读输入，不新增输入通道。
- **席位准入只对账不裁决**：恒 `seat_admission_daily_automation_effective=False` / `seat_admission_first_run_receipt_state=UNKNOWN` / `seat_admission_non_gate=True` / `seat_admission_is_gate=False` / `seat_admission_is_consensus_evidence=False`。状态分层：席位别名登记 / 只读身份卡 / 每日反馈包只读生成 / 授权审核回写 / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收**互不冒充**。
- 旧契约逐字不变：不传开关时段 72 席位桥接、旧契约、digest 源、五节 `##` 结构逐字不变；Markdown 仅在「三、共享池现状」席位子节后追加一行只读标注。

## 六、接线与验证（每段即同步）

`AGENTS.md` 规则段、启动自检接手段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表 144 → **148/148**、`.github/workflows/test-pre-layout.yml` 精确 paths 186 → **187**、`docs/deployment.md` 第十四节唯一权威接口表、`docs/blueprint.md` **§45.32**、`PROGRESS.md` 顶部第八十五段、`tests/test_multi_ai_daily_feedback_seat_admission_parity.py` **56 tests**、云仓 `shared_pool/README.md` 成员表登记 `hunyuan9815` 行、双仓自我学习档案、分支清理台账与 `/workspace/小艺选股-段85-参与席位准入与每日反馈对账优化报告.md`。

## 七、合并回执（Owner 授权代行决策）

[PR #381](https://github.com/liyinghui0002/xiaoyi-astock/pull/381) 首个精确 HEAD `8b119c0` 的 `unit-tests` check failure 由跨仓路径守卫引起，按实测更正为仓内静态接线断言并新提交 `a2fae1591e6b751e412732c36b0abbad4b2b790b`；最终精确 HEAD 两项 check 与两个 workflow 全 SUCCESS、ahead 2 / behind 0 / `CLEAN`，转 Ready 后以 `merge_method=merge` + `sha` 合并 → main `ba86f6b0a6ff3e79ab6d0098967c66ea2d184ea9`（`merged_at=2026-12-30T03:26:31Z`）。合并后 main 复验 2274 tests OK / preflight 148/148 / paths 187 / manifest 29 units 0 errors 2 warnings / 依赖审计 32 units；真实云仓成员表 + 154 条快照九开关只读实测两账户各自得 `seat_admission_verified`。本段分支三条件复核后删除并登记台账第十三节（70 → 69）；云仓成员表登记与摘要首版 `a1c9b21` 后按资料权威回写补记合并回执；私仓无 Actions 额度，不宣称私仓运行。

## 八、边界与挂起

未改 `core/multi_ai_pool.py` 白名单/schema、未新增 B/C 类字段、未追溯改写 154 条历史记录、未写共享池 JSONL / runtime-data、未改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置（含 `22163013` 的 prompt）；未合并 #305、未关闭或编辑其他窗口 PR、未启用新触发器、未 dispatch/rerun/cancel、不开放外部 AI 自动写入或身份认证、未发送真实通知。Owner 授权只代行普通代码/文档/测试 PR 合并决策，不扩张到部署或生产副作用。

挂起 UNKNOWN：U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 实际产物、provider accepted ≠ 设备送达的设备端证据、runtime-data 仓 HEAD（回读 404）；不 `run_now`，不臆造生产回执或股票推荐。
