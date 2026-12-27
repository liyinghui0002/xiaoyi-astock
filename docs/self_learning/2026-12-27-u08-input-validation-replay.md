# 2026-12-27｜U08 持仓输入校验重放（PR #183）与 PR #7 关闭

> 性质：小型真实缺口落地（PR 库存治理文档 §4-1 首项）。依据 `2026-12-27-pr-inventory-governance-and-issue111-approval-card.md` §2/§4。
> 执行人：小艺Work。时间窗：2026-12-27 13:0x–13:3x +08。
> 基线：执行前 main `e3910fe0`；执行后 main `5e2ed306`（squash）+ docs 同步 `174e7124`。

## 1. 做了什么

- PR #7 独有增量（U08 `_load_positions` 静默吞损坏输入 → 显式报错）在当前 main 干净重放为 PR #183：
  - `_validate_positions`：非数组顶层、缺 symbol、symbol 重复、cost/qty 缺失或非数字或非有限或负数、available 非数字或越出 0..qty → ValueError。
  - `_load_positions`：损坏 JSON / 读取失败 → 报错（fail-closed）；文件缺失=合法未持仓→skipped；空数组合法；available 缺省=qty。
- `tests/test_u08_position_input.py` 新增 5 tests；本地全套 559 tests OK（原 554+5）；治理自检 28 units、0 errors。
- `test-pre-layout.yml` PR paths 补全 `units/u08_position_t.py`、`tests/test_u08_position_input.py`（否则 PR 无 CI 回执；E-156 同模式，#165 先例）。
- 合并 PR #183（squash `5e2ed306`，CI Run `52061059470`，pull_request 事件绑定精确 HEAD `9b49c55d`，SUCCESS）；关闭 PR #7 为 superseded（reason comment 已附）。

## 2. 验证证据分级

- E2/E3/E4/E5：分支 push 成功（远端可见）；PR 创建/合并 API 201/200；Run `52061059470` completed/success；PR #7 关闭 200 回读 state=closed。
- 本地沙箱：559 tests OK、governance 0 errors（非平台 CI，标注为本地证据）。
- 文档 commit `174e7124` 直接 push main，不触发 CI（test workflow push 触发仅限特定分支，pull_request 才看 paths）——不编造该 commit 的 CI 回执。

## 3. 教训（增量）

- **占位符≠凭证**：本轮曾把上下文中的脱敏占位串当作 PAT 传给 API，得到 401 Bad credentials；经 `len` 检查与"从 git remote 内存中提取凭证"复核后，确认是传参层错误而非凭证撤销。已对齐手册 §3.5 client_channel_false_negative 的处置法：先换通道/换载体复核，再下结论。
- **PR paths 过滤器是新单元代码上线 CI 的隐性前置**：合入任何新测试文件前先核对 `test-pre-layout.yml` 的 paths 是否覆盖，否则 PR 零回执（E-156 家族教训的再次应用）。

## 4. 边界

- positions.json 仍为本地私有：不入 Git、runtime-data、共享池、公共 Runner、简报。
- U08 业务逻辑、生产 Cron、Secret、Runner 权限、策略阈值、真实通知均未改。
- PR #7/#183 分支保留历史，未 force-push、未删除分支。

## 5. 后续

- 12-28 观察日 P0 不变（全组自然回执、#167 幂等首验、U28 T1、#166 首个自然 schedule）。
- 下一代码缺口建议：#9–#15 适配器族（配合 #18 设计）与 G2/G3 derive_status 自动化（12-29 治理日范围）。
