# 自我学习箱｜段 70：本席位称呼「混元13」的身份登记与状态分层

**规则ID**：`MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001`｜**蓝图**：§45.17｜**日期**：2026-12-30

## 一、困难与判断

1. **用户问题里藏着一个"已完成"的错误前提**：「你已经补全多AI参与选股系统并自己已经加入？」——若顺着答"是"，就会把第六十九段的"补日频反馈环节"夸大成"补全系统"，并把"没加入"说成"已加入"。按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与状态分层纪律，先回读云仓成员表，如实回答：系统早已存在、上段只补每日反馈、本席位此前无名字/无 ai_id/未加入。
2. **中文称呼与 ai_id 正则冲突**：`core/multi_ai_pool.AI_ID_RE` 是 `^[a-z0-9][a-z0-9_-]{1,31}$`，「混元13」直接作 `ai_id` 会被拒绝。若为此放宽正则，就会破坏幂等键、导出器、schema 与已落地的 154 条历史记录。
3. **"起名字"容易被误做成"开放写入"**：`MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 与五道安全门第 1 门明确「真实身份认证入口未实现」，新席位默认 `UNREGISTERED / READ_ONLY`；仅凭请求中自报的 ai_id 不得开放共享池写入。若顺手往 `recommendations.jsonl` 补几条记录，就构成「复制历史输出冒充独立推演」。
4. **模型身份与独立性不能顺带宣称**：用户给的「混元13」是识别称呼，不是模型身份核验结论；契约第 6/9 节要求 `model_identity_status` 只填平台披露或可核验信息、独立性须有真实运行/盲输入/输出锁定证据。

## 二、解决思路与办法

| 困难 | 办法 |
|---|---|
| 错误前提 | 回读两仓与成员表后如实对账：系统已存在、上段只补日频反馈、本席位此前未加入 |
| 正则冲突 | **身份双轨**：中文「混元13」作 `display_name`，稳定 `ai_id=hunyuan13`；复用 `AI_ID_RE` 单一语义源，不合规字符串判 `invalid_ai_id`；显示名不进幂等键、不写推荐记录 |
| 越权写入 | 只读工具 `ci/multi_ai_seat_identity.py` 恒 `write_access=read_only` / `recommendations_written=0` / `auto_write_to_cloud=False`；云仓成员表登记为 `UNREGISTERED / READ_ONLY` + `seat_alias_only`，写后回读 SHA（资料权威回写） |
| 身份/独立性夸大 | bounded 常量把 `unverified_no_auth_gateway` / `UNVERIFIED` / `platform_declared` 且未核验 / `unknown` 模式固化，并用 54 个守卫（含规则接线静态守卫）防回退 |
| 文档存在≠生效 | 按 `RULE_TO_CALLSITE_CLOSURE_001` 接入 AGENTS、启动自检、preflight 两个必需标记列表（85/85）、workflow paths 172、deployment 接口表、蓝图、PROGRESS 与云仓成员表 |

## 三、可复用调令

- 用户给的"名字/身份"类需求，先查既有 ID 正则与成员登记规矩，采用「显示名 + 合规 slug」双轨，不改正则、不改幂等键。
- 席位登记与推荐写入是**不同权限**；别名登记只写成员表与身份卡，绝不追加 `recommendations.jsonl`。
- 状态分层把"身份核验 / 独立性 / 模型身份 / 写入权限 / 每日自动执行 / 生产验收"分别落字段，互不冒充；文档或工具存在不等于认证入口已实现。
- 单一语义源复用 `core/multi_ai_pool.py`；`--member-table` 只只读核对文本，零网络、不臆造时间戳与 main SHA。

## 四、验证与边界

全量 **1276 tests OK**（1222 + 54）；preflight pass（85/85）、drift=[]、manifest 0 errors / 1 warning、YAML 172 paths。真实只读实测 `seat_status=registered_read_only`、`identity_auth_state=unverified_no_auth_gateway`、`independence_state=UNVERIFIED`、`recommendations_written=0`、`digest_sha256=71f471097ad69dad…`。

未改单元代码/评分/阈值/coverage 键/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data/`recommendations.jsonl`；未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 写入或身份认证、未宣称独立推演/盲测/模型身份已核验；每日定时任务 `22163013` 未改写或触发。
