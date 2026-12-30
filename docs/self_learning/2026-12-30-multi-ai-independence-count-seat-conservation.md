# 2026-12-30｜段 83 计数席位守恒对账：困难、思路与办法（自我学习箱）

规则：`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COUNT_SEAT_CONSERVATION_001`（蓝图 §45.30，多 AI 参与选股系统单元）。
触发：用户「继续优化推进」。
性质：纯内容只读守卫扩展，只改 `ci/multi_ai_daily_feedback.py` 唯一入口与文档/测试接线；零 IO / 零网络 / 无时钟；不部署、不启用触发器、不写运行数据、不发送通知、不交易。

## 一、全面排查的口径（先查明再动手）

| 排查面 | 实测结果 | 处理 |
|---|---|---|
| 三仓 HEAD | public main `7b97bab`、云仓 `d54599c`、runtime-data `b9547da` 无新增 | 基线固定，凭据只由 `gh_env.sh` 的 `GITHUB_TOKEN` 加载 |
| 开放 PR / 分支 | 14 个开放 PR（#373 / #374 非 Draft、`DIRTY`，其余为历史 Draft）/ 66 远程分支 | 本单元自身无未合并 PR（段 74–82 全部已合并并清理分支）；并发窗口 PR 不擅自合并 |
| 并发窗口 | #373（四向规则 ID 对账）与 #374（U30 P6 休眠规则审计）仍开放，均 `mergeStateStatus=DIRTY` | 按四向口径接线；共享文件保留双方，不关闭或编辑其他窗口 PR |
| 基线 | 2031 tests / preflight 136/136 / paths 184 / manifest 29 units 0 errors 2 warnings / 依赖审计 32 units | 每段实测，不沿用上一版数字 |
| 契约清单 | 段 76 唯一分层语义源、段 77 七项白名单透传、段 78/79/80/81/82 六层对账 | 先去重再认领一个真实缺口 |
| 挂起项 | #305、B/C 类字段、U19 自然回执、08:30 首次运行回执、云仓 `operational-activity.json` | 证据未到达或需生产授权，如实 UNKNOWN、不 `run_now` |

近 20 个 Actions run 的 headBranch 仅 main、段 82 功能分支与并发功能分支；全仓无 `on: delete` 触发面、两仓无 `.git/*.lock`、本地 `ps` 仅宿主 prewarm 与 sheetagent MCP、无其他 agent 工作会话；main 无保护规则。

## 二、缺口实证（避免臆造优化点）

初判「`agreements`/`ai_only` 计数形状已由段 79 校验，是否真的还需要一层」。用真实 154 条共享池快照逐项跑六开关同开的 CLI 实测：段 79 `_group_counts_shape_valid` 只验非负整数形状，段 80 `_expected_layering_state` 只看 `ai_ids` 非空类别，段 81 只看 provenance 与类别，段 82 只看三个成员列表与观测集合，**一律不检查分组计数与分组席位的守恒关系**。

| 篡改（真实快照衍生的标注） | 段 78 | 段 79 | 段 80 | 段 81 | 段 82 |
|---|---|---|---|---|---|
| `INDEPENDENT` 空席位 `agreements=7` | `annotation_covers_observed_ai_ids` | `group_parity_verified` | `coherence_verified` | `provenance_parity_verified` | `membership_parity_verified` |
| `NON_BLIND` 空席位 `ai_only=3` | 同 | 同 | 同 | 同 | 同 |
| `COPIED_REFERENCE` 两席位 `agreements=0, ai_only=0` | 同 | 同 | 同 | 同 | 同 |
| `COPIED_REFERENCE` 两席位 `agreements=1, ai_only=0` | 同 | 同 | 同 | 同 | 同 |
| `COPIED_REFERENCE` `agreements=999`（上界不可判） | 同 | 同 | 同 | 同 | 同 |

**思路**：不新建平行观测器，按 `RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发，只给 `independence_bridge_section` 加第 7 个可选参数与 `build_feedback` 新关键字、CLI `--independence-count-seat-conservation`；直接复用段 77 归一化的 `by_independence_counts`，不新增输入通道。

**关键判断**：既有纪律写「`agreements`/`ai_only` 不合并、不求和」，本段不是把两者相加充当共识证据，而是按段 76 唯一生成逻辑（`_comparison_ai_counts` 只从 agreements/ai_only 行收集 ai_id）机械推出两条**类内必要不变量**：① 无 `ai_ids` 的类别计数必须为 0；② 类内行计数不得低于席位数。只做类内下界判定、不跨类别汇总、不改 `counts`、不产生共识证据；「计数膨胀」在缺乏上界信息时不可判，故不臆造上界态。

## 三、困难与解决办法

| 困难 | 根因 | 办法 |
|---|---|---|
| 候选缺口担心违反「不合并、不求和」纪律 | 类内下界判定需要 `agreements + ai_only` | 明确限定为「类内必要不变量机械判定」，输出不产生跨类别 total、不合成共识计数；文档/规则/自检三处一致写明 |
| 首稿用 `git ls-remote` 与 `gh pr list` 在 `/workspace` 执行失败 | 工作目录不是 git 仓库 | 命令前显式 `cd /workspace/xiaoyi-astock`，基线数字重新实测，不沿用惯性值 |
| preflight / CI paths 计数方式首稿误用 | `grep -c "^\s*- '"` 与 YAML 实际引号/缩进不匹配 | 用 `python3` 精确读取 preflight 的 `required_rule_markers` 输出与 workflow paths 条目数；标注 136/136 与 184 基线 |
| 先红 89 tests（14 failures / 69 errors） | 新常量/函数/CLI/接线均未实现 | 按「先红后绿」：核心实现后仅剩 8 项接线守卫，再逐项接线 |
| 测试辅助 `_bridge(annotation=None)` 语义 | 段 80/82 同类教训：`None` 会被换成默认有效标注 | `test_switch_on_without_annotation` 直接调用 `fb.independence_bridge_section(None, None, False, False, False, False, True)` 显式表达「未提供」 |
| Markdown 章节索引 | 五节 `##` 标题，第四节为 heads[3]、第五节 heads[4] | 按真实行号断言 `target > heads[3]` 且 `target < heads[4]`，不改实现 |
| 并发窗口共享文件 | 多平台多线 | 新 RULE 同时登记 AGENTS 正文、自检正文、preflight 两个必需标记元组（共出现 2 次），不落入 README 第三列表 |

## 四、实现与证据纪律

- 六态 bounded `CONSERVATION_STATES`：`conservation_not_checked` / `conservation_shape_invalid` / `empty_class_agreements_count` / `empty_class_ai_only_count` / `count_below_seat_lower_bound` / `conservation_verified`；`CONSERVATION_NOTES` / `CONSERVATION_HINTS` 全覆盖；`CONSERVATION_FIELDS` 15 项输出白名单（一律 `conservation_` 前缀）。
- 单一语义源：`CONSERVATION_CLASSES = compare.INDEPENDENCE_CLASSES`、`ai_id` 复用 `core.multi_ai_pool.AI_ID_RE`；`_conservation_shape` 独立复验形状（键集 / 容器 / 正则 / 非负整数非 bool），绝不因上游 `_validate_independence_annotation` 已校验而省略 fail closed。
- 优先级：未提供标注 → 形状 → 空席位 agreements → 空席位 ai_only → 类内下界不足 → 守恒成立；只记状态、不裁决、不抬升；`agreements`/`ai_only` 不合并成共识计数。
- **计数席位只对账不裁决**：`conservation_verified` 不宣称独立推演、揭盲完成或收益结论成立；恒 `conservation_is_consensus_evidence=False` / `conservation_non_gate=True` / `conservation_is_gate=False`，不覆盖段 77/78/79/80/81/82 既有键。
- 旧契约逐字不变：不传开关时段 77/78/79/80/81/82 桥接输出、旧契约、digest 源、五节 `##` 结构逐字不变；不传标注时反馈包无 `independence_bridge` 键、开关无效；Markdown 仅在「四、证据分层与运行事实」追加一行只读标注。

## 五、接线与验证（每段即同步）

`AGENTS.md` 规则段、启动自检接手段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表 136 → **140/140**、`.github/workflows/test-pre-layout.yml` 精确 paths 184 → **185**、`docs/deployment.md` 第十四节唯一权威接口表、`docs/blueprint.md` **§45.30**、`PROGRESS.md` 顶部第八十三段、`tests/test_multi_ai_daily_feedback_count_seat_conservation.py` **89 tests**、双仓自我学习档案、分支清理台账与 `/workspace/小艺选股-段83-计数席位守恒对账优化报告.md`。

## 六、边界与挂起

未改 `core/multi_ai_pool.py` 白名单/schema、未新增 B/C 类字段、未追溯改写 154 条历史记录、未写共享池 JSONL / runtime-data、未改单元代码/评分/阈值/推荐逻辑、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner、通知、交易、U08 或定时任务配置；未合并 #305、未关闭或编辑其他窗口 PR、未启用新触发器、未 dispatch/rerun/cancel、不开放外部 AI 写入或身份认证、未发送真实通知。Owner 授权只代行普通代码/文档/测试 PR 合并决策，不扩张到部署或生产副作用。

挂起 UNKNOWN：U19 `intraday` 自然回执、08:30 定时任务首次运行回执、云仓 `operational-activity.json` 实际产物、provider accepted ≠ 设备送达的设备端证据；不 `run_now`，不臆造生产回执。
