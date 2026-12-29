# 自我学习箱｜段 72（并行线 B）：每日反馈包桥接席位身份卡

**规则ID**：`MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001`｜**蓝图**：§45.19｜**日期**：2026-12-30

## 一、困难

1. **两个已落地能力互不相认**：段 69 的每日反馈包固定五节没有参与者席位状态维度，段 70 的 `hunyuan13` 席位身份卡也没有日频呈现路径；容易误做成"再建一套反馈包"。
2. **加字段容易破坏旧契约**：反馈包有 `digest_sha256`、固定五节 Markdown、38 个既有守卫与云仓 `index.jsonl` 历史快照；若把席位状态塞进 digest 或新增 `##` 级章节，会让已上线输出契约漂移。
3. **席位状态容易越界成推荐或身份宣称**：桥接层若透传 reason/model/account_label 等字段，或宣称"已认证/独立推演"，就违反五道安全门与契约第 6/9 节。

## 二、解决办法

| 困难 | 办法 |
|---|---|
| 互不相认 | `seat_bridge_section` 只读复用 `ci/multi_ai_seat_identity.py::build_seat_card`，扩展同一生成器，不新建第二套反馈包 |
| 旧契约漂移 | 未传 `--seat-ai-id` 时 `seat_card_omitted`；**digest 不含席位桥接**、固定五节 `##` 结构不变，只在第三节下增三级子节 `### 参与者席位状态`；27 个守卫含"五节结构/digest 稳定"断言 |
| 越界宣称 | bounded 11 项 `SEAT_BRIDGE_FIELDS` 白名单；恒 `writes_recommendations=False`、`recommendations_written=0`、`identity_auth_claimed=False`、`independent_inference_claimed=False`；不合规 ai_id 判 `seat_card_invalid_ai_id` |

## 三、可复用调令

- 两个已存在能力要打通时，优先"扩展同一入口 + 只读调用另一入口"，不新建平行系统。
- 给已上线输出契约加维度：**默认关闭、可选开启、digest 不变、章节级别不升格**，并用守卫固定。
- 状态分层：席位登记 / 只读桥接 / 精确 HEAD CI / 每日自动执行生效 / 生产验收互不冒充；定时任务不因本段改写或触发。

## 四、验证与边界

本线全量 **1303 tests OK**（1276 + 27）；preflight 87/87、drift=[]、manifest 0 errors / 1 warning、YAML 173 paths。真实实测 `seat_card_included` / `registered_read_only`、五节结构不变、digest 稳定、云仓 `recommendations.jsonl` 仍 154 条。

未改单元代码/评分/阈值/coverage 键/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data/`recommendations.jsonl`；未启用新触发器、未 dispatch/rerun/cancel、未开放外部 AI 写入或身份认证、未改写 `index.jsonl` 历史快照。
