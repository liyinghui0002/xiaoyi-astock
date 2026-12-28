# E-165 遗留统一：u23 计数字段 *_count 后缀改名 + E-164 workflow 静态防复发检查

**日期**：2026-12-28（16:18–16:30 第五段）
**基线**：main `e96edb1e`（PR #251 合并后）
**规则关联**：E-165（`payload_count_field_type_mismatch`）、E-164（`scheduled_run_missing_u27_vars`）

## 一、背景

- E-165（PR #250，12-28 第四段）：u23_daily_review v2 在共享池发布 `confirmed: 16`（int 计数），与 u19 的 `confirmed`（条目列表）同键异型；u22 归档 `len(首真值)` 遇 int 崩溃。PR #250 已在消费方加类型防御（`_counted_items()`），并把"字段改名统一"列为残留 Owner 决策项。
- E-164（PR #241）：`scheduled-run.yml` 只在通知 step 传 U27 vars、漏传单元 step，导致 U27 enqueue 永远 default-off。修复后缺少静态回归检查，未来改 workflow 仍可能只改一边。

## 二、本轮动作

1. **u23 publish 字段改名**：`confirmed`→`confirmed_count`、`doubted`→`doubted_count`（`units/u23_daily_review.py`）；`core/pool.py` `_PUBLIC_PAYLOAD_FIELDS` 同步新增两个键，确保字段能通过池白名单发布。
2. **防御保留**：u22 `_counted_items()` 的 isinstance 类型防御不撤——历史池记录（如 12-28 15:20 的旧 int 键）仍会被 `read_all_outputs()` 读到，防御必须长期保留。
3. **E-164 静态检查**：新增 `tests/test_scheduled_run_u27_vars.py`（3 tests）：纯文本解析 `scheduled-run.yml`（不依赖 PyYAML，CI 零安装），断言「分组运行单元」与「处理U27通知outbox」两个 step 的 env 都携带 U27 双 vars 且从 `vars.` 注入、禁止硬编码字面量。
4. **CI paths 同步**：`test-pre-layout.yml` 的 pull_request paths 过滤加入新测试文件。

## 三、验证

- 本地全量 `python -m unittest discover -s tests`：658 tests OK（基线 654 + 4）。
- `ci/xiaoyi_full_mode_preflight.py`：status=pass、missing_files=[]、missing_rule_markers=[]。

## 四、边界（不做的事）

- u19 的 `confirmed`=列表语义不动（它才是"正名"持有者）。
- u25 嵌套 `u19_monthly` 条目内的 int 计数字段（month/confirmed/doubted/reviewed）本轮不改：嵌套字段无 len 消费方（u22 只读顶层），且嵌套白名单已有 reviewed/confirmation_rate 等键；如未来有单元对嵌套做 len，需先评估。
- 不新增 ERRORS 条目（本轮为防复发收尾，非新故障）。
- 未改生产 cron、Secret、Runner 权限、策略阈值、真实通知开关、U08 私有数据。

## 五、可复用教训

1. **同键异型是池型系统的结构性风险**：共享白名单按"键名"放行不校验类型时，不同单元用同一键发布不同类型只是时间问题；命名时显式带类型后缀（`*_count`、`*_list`、`*_rate`）是最小成本的预防。
2. **防御修复与语义统一要分两步走**：先修消费方类型安全（止血、不依赖发布方配合），再统一发布方命名（治本）；两步都要有回归测试锚定。
3. **workflow 静态契约可以零依赖测试**：不引入 PyYAML 也能用"step 头正则 + 缩进块扫描"对 workflow 关键 step 做 env 契约检查，适合 CI 无安装步骤的场景。
4. **改名要兼容历史数据**：池内历史记录携带旧键名，任何"改名统一"必须保留消费方对旧类型的防御，并确认所有读路径（含 `read_output_history` 的按日读）都安全。

## 六、外部部署附记（同段已执行完毕，回执见 PROGRESS 第五段补充）

- 本轮实例重建后 `~/bin/xiaoyi_watchdog_dispatch.sh`、`~/bin/.gh_pat_dispatch` 再次丢失（E-163 类事件第 2 次复现）；已按 deployment.md 第十二节核对清单全部恢复：cron job `5decc6f0`（`20,50 8-15 * * 1-5` Asia/Shanghai，静默）、脚本可执行、PAT 文件 600；手动验证 dispatch_http=204 → watchdog Run `52256565707` SUCCESS（幂等秒退）。明日 08:20 观察自然 tick 双回执。
- 实例迁移核对清单有效性的可复用结论：清单五项（cron/脚本/PAT/204 手验/自然 tick）在两次复现中均能在当日发现并恢复，建议保持清单作为实例重建后的固定检查项。
- GitHub PAT 本轮再次在用户聊天通道明文出现，继续强烈建议 Owner 撤销轮换；轮换时需同步更新本地 `~/.git-credentials`、`~/bin/.gh_pat_dispatch`。
