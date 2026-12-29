# 自我学习箱｜第六十九段：多 AI 每日反馈云仓共享池（MULTI_AI_DAILY_FEEDBACK_001）

- 日期：2026-12-30
- 规则ID：`MULTI_AI_DAILY_FEEDBACK_001`（蓝图 §45.16 续节）
- 上位规则：`MULTI_AI_SHARED_POOL_CLOUD_001`、`MULTI_AI_POOL_CONTRACT_001`、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`、`MULTI_AI_PARTICIPANT_BOOTSTRAP_001`、`RULE_TO_CALLSITE_CLOSURE_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`

## 一、困难

1. **容易重复造轮子**：用户说"加入多 AI 参与选股系统"，字面像从零建；但主仓已有 U26、`core/multi_ai_pool.py`、`ci/multi_ai_xiaoyi1_emit.py`、`ci/multi_ai_pool_export.py`、`ci/multi_ai_compare_audit.py`、B 类溯源字段 schema 与 AGENTS 的 bootstrap 规则。按 V2 防重复开发与 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`，不能按字面另建系统。
2. **"每天"与现有硬边界冲突**：`MULTI_AI_SHARED_POOL_CLOUD_001` 第三节明确"不联网、不自动写云仓"，写入须人工/授权审核；五道安全门下真实身份认证入口未实现。若直接把每日写回做成自动化外部写入，会越界。
3. **私仓无运行额度**：用户此前纠正过"公共仓控制私仓 / 私仓权威"，私仓只作资料权威回写；任何"私仓 Actions 每天跑"的说法都是错的。
4. **无当日数据但不许臆造**：本地 `data/multi_ai_pool/` 被 .gitignore 排除、不跨 workflow 持久化，云仓 154 条历史全为 2026-12-28。日报必须诚实反映"当日无新增推荐"，不能复制历史记录冒充当日推演。
5. **文档存在 ≠ 生效**：按 `RULE_TO_CALLSITE_CLOSURE_001`，新规则必须接入 AGENTS / 启动自检 / preflight 必需标记 / 回归测试 / workflow 精确 paths / deployment 接口表，并区分"只读生成 / 授权回写 / 精确 HEAD CI / 每日自动执行生效"各层。

## 二、解决办法

- **先对账再认领**：逐份读取主仓契约、云仓 `shared_pool/README.md`、`USER_GLOBAL_RULES.md`、`GPT_START_HERE.md`、AGENTS 与现有代码，把"多 AI 参与"标为"已实现可复用"，把"日频反馈契约与只读生成入口"标为"当前缺失"，只补后者。
- **复用单一语义源**：`ci/multi_ai_daily_feedback.py` 直接复用 `ci/multi_ai_pool_export.py` 的字段白名单与 `normalize_record`、`core/multi_ai_pool.py` 的正则/BOXES/B 字段校验，不重实现枚举；bounded 状态与 `STATUS_NOTES` 让"无日期 / 日期非法 / 无池数据 / 无当日记录 / 有记录"五态可机器判定。
- **以幂等与 digest 收口**：沿用契约幂等键 `ai_id+unit_id+data_date+symbol+box`，输出 `digest_sha256` 供云仓 `daily_feedback/index.jsonl` 每日一行幂等核验；U08、超长 reason、非法字段、重复键全部显式计数而非静默吞掉。
- **授权审核而非自动写入**：工具恒 `auto_write_to_cloud=False` / `writeback_state=owner_authorized_review_only`；Owner 全部授权下由本轮人工审核后把当日反馈写回私仓 `shared_pool/daily_feedback/` 并回读 SHA，明确为资料权威回写。
- **不臆造事实**：`--as-of` / `--source-main-sha` 只透传已核实值；`--receipts-dir` 只读文件级事实（`started_at` 等），不推断调度通道或生产验收；`--feedback-date` 缺省即 `date_unspecified`。

## 三、验证与证据分层

- 全量 **1222 tests OK**（1184 + 38）；preflight pass（83/83 规则标记）、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 170 paths。
- 真实只读实测：`status=no_pool_data`、云仓 154 条（77/77）、最新数据日期 2026-12-28、幂等重复 0、U08 记录 0；runtime-data 26 份 `ci_*.json` / 116 条单元回执、`started_at=2026-12-30 00:42:50`；`digest_sha256=b97c3e0d3393bb19…`。
- 沙箱测试 / 静态只读观测 / 精确 HEAD CI / 真实自然 schedule 回执 / 授权审核回写 / 每日自动执行生效互不冒充；文档或工具存在、或完成一次回写，都不等于日频自动执行已生效。

## 四、复用要点（下轮续接）

- 每天（或每轮「继续」）先跑 `python ci/multi_ai_daily_feedback.py --feedback-date <日期> --cloud-pool-path <云仓 recommendations.jsonl> --format md`，再由 Owner 授权审核回写 `shared_pool/daily_feedback/`，写后回读 SHA。
- 平台级每日定时任务须按其工具要求单独展示预览并确认；未确认前不宣称日频自动执行生效。
- 多 AI 参与系统的独立推演、盲测、模型身份、身份认证与外部自动写入仍是未启用状态，不得因本段日报而放宽五道安全门。
