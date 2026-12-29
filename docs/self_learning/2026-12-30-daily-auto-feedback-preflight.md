# 自我学习箱｜段 73：Owner 明确要求「每天自动」的授权确认与首次运行前置自检

**规则ID**：`MULTI_AI_DAILY_FEEDBACK_001`（状态分层，不新增规则）｜**蓝图**：§45.20｜**日期**：2026-12-30

## 一、困难

1. **「已创建且已启用」容易说成「已经在自动跑」**：平台定时任务 `22163013` 已 ACTIVE、每天 08:30，但 `nextRunAt=2026-12-30T08:30:00+08:00`，首次运行回执尚未到达；若回答「是的，已经每天自动反馈」，就把配置事实冒充为运行事实与生产验收。
2. **「每天自动反馈信息」容易被扩大成「每天自动反馈股票」**：契约规定当日无新增结构化推荐即 `no_pool_data` / `feedback_no_new_records`，不臆造选股、不复制 154 条历史记录冒充当日推演；一时口快会越过硬边界。
3. **反向风险：把已给出的全部授权窄化**：用户说「如果不是我要求你每天自动」，而「每天自动」这一环此前已按全部授权落地；若回复"需要再确认一次/再授权一次"就是收回授权。正确动作是确认保持 ACTIVE + 原 prompt 逐字不变，不新建、不收回、不设二次门槛。
4. **自检动作本身也可能被误当证据**：本地跑一次只读生成、或做一次资料权威回写，都不能登记为「首次运行回执」；`index.jsonl` 首条 `daily_automation_effective=false` 是生成时历史快照，不得追溯改写。

## 二、解决办法

| 困难 | 办法 |
|---|---|
| 配置 ≠ 运行 ≠ 验收 | 三段式如实回答：已创建启用（ACTIVE/08:30）→ 首次运行回执未到达 → 不宣称日频自动执行已生效；`automation_get 22163013` 回读确认状态而非凭记忆 |
| 反馈信息 ≠ 推荐股票 | 明确写出每日自动写入的是固定五节合规反馈包（可附席位状态子节），恒 `auto_write_to_cloud=False`、`recommendations_written=0`；自动产出推荐须先实现真实身份认证入口并通过五道安全门 |
| 授权窄化 | 明确「无需新建、无需二次授权、不收回授权」，只做授权确认 + 前置自检 + 状态分层登记 |
| 自检冒充运行证据 | 只做零网络只读前置自检（日期命令、两仓 HEAD 回读、27 份回执导出、脚本参数、同款参数 `--format json` 生成、席位桥接），并显式标注「未写云仓、未触发调度、未 run_now / dispatch / rerun / cancel」；首次运行证据须在 08:30 后回读 `daily_feedback/<日期>.md` / `index.jsonl` / 云仓提交 SHA |

## 三、可复用调令

- 用户问「是不是已经自动了」：先分层（配置/运行/验收），再给授权动作，最后给下一步回读点；不把工具、文档或一次回写当作生效证据。
- 用户说「我要求你每天自动」：先查已有定时任务，若已满足就**确认保持**，不重复创建、不把既有授权降格为二次确认。
- 前置自检只验证「链路可用」，不产生回执、不接通调度；临时目录用完即清理。
- 私仓（中央云仓）无 Actions 运行额度，只作资料权威回写；业务执行由公共仓控制。

## 四、验证与边界

前置自检：`2026-12-30T07:00:45+0800`（shell 取日）；主仓 main `9edc260b8e` / 云仓 main `c0b6b95` 与 `origin/main` 一致、runtime-data `b9547da`；回执 27 份 / 121 条；只读生成得 `status=no_pool_data`、`records_today=0`、`cloud_records_total=154`、`digest_sha256=b97c3e0d3393bb19…`（与首条索引一致）、`writeback_state=owner_authorized_review_only`、`auto_write_to_cloud=false`、`produces_receipts=false`、`triggers_schedule=false`、`non_gate=true`；席位桥接 `seat_card_included` / `registered_read_only` / `unverified_no_auth_gateway` / `read_only` / `recommendations_written=0`。本段无新增接口/代码入口，`.github/workflows/test-pre-layout.yml` 精确 paths 174 不改动。

未改定时任务配置、cron/Secret/Runner 权限、任何单元代码、评分/阈值/推荐逻辑、coverage 键集合与双白名单、调度组、通知、交易、U08、runtime-data、`recommendations.jsonl` 或 `index.jsonl` 历史快照；未启用新触发器、未开放外部 AI 自动写入或身份认证、未新增推荐、未宣称独立推演/盲测/模型身份已核验。
