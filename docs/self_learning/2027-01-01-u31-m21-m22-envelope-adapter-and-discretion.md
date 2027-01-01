# 自我学习箱｜通用信封适配、多实例并列实测与全权授权核销（2027-01-01，段 129，M-21 + M-22）

> **署名：混元英钊**。触发：Owner 10:31 +08「继续优化推进」、10:32 +08「以上只要是框架需要，验证没问题的，你全权处理！」。性质：过程记录与防复发经验，不替代主仓 `PROGRESS.md`、大蓝图与 U31 唯一契约的权威口径。

## 一、本轮学到什么

1. **文档声明不等于可核事实**：通用契约 §五 写「U13 亦可走 `--fusion-view u13=...`」，实测却是 bounded `view_kind_mismatch`。今后凡是「亦可/支持/兼容」类声明，必须配一次「通用通道 observed」实测，否则只能写成待核验。
2. **叠加式升级的正确姿势**：前序实例不动、统一入口不动、恒值不动，只新增一层只读适配并证明业务字段逐字段不变，就能把旧实例纳入新纪律；比改写旧实例安全得多。
3. **多通道验收要看差异定位，不只看变化计数**：三通道并用时 `items` 变化 127 行，逐字段 diff 后才确认全部来自 `fund_support.fusion`（专用通道自有效果），`fusion_views` 与双通道完全一致，因此不是冲突。
4. **真实调用成功 ≠ 数据可入池**：只有 `query_timestamp`、且属市场日历元数据时，无法满足 PIT 复现与权威缺口对位，正确动作是确立准入口径并判定不入池，而不是把回执塞进事实池。
5. **「全权处理」也要有核销边界**：授权条件是「框架需要 + 验证没问题」；涉及 M-00 到达条件（`11/30`）、main 母版、合并部署、综合评分启用、架构审查的项逐项写理由不核销，比无脑执行或全部挂着更可核。

## 二、困难 × 解决思路 × 解决办法 × 防复发（5 条）

1. **契约声明与实现长期不一致**：不改写前序实例、不改 U31 入口 → 叠加只读信封适配器，只补白名单键 → 12 项守卫断言业务字段不变并用 U31 `_fusion_view_map` 交叉验证；防复发：新增统一信封时对每个既有实例做一次 observed 实测。
2. **「互不干扰」只有声明没有实测**：三通道并用易误判为字段冲突 → 逐字段 diff 定位 `fund_support.fusion` 并对比 `fusion_views` 是否完全一致 → 结论「专用通道自有效果、通用通道零干扰」；防复发：多通道验收必报差异字段定位与通道内状态一致性。
3. **首次真实调用易被写成能力已验收/可入池**：回执拆成数据域/日期/频控/PIT 四段分别给结论 → 发现只有查询时间戳，确立准入六条并判定不入池 → 守卫断言 `pit_eligible_claim=false`/`fact_pool_ingestion=not_performed`；防复发：真实调用必带「查询时间戳 ≠ 发布/生效时间」显式字段与入池判定。
4. **授权键名被凭据守卫误判**：`authorization` 命中凭据形状正则 → 不放宽守卫，改名 `owner_grant`（授权依据） → 16/16 通过且仍零凭据形状键；防复发：资料层键名避开凭据语义词，宁可改名也不放宽静态守卫。
5. **workflow 文件新增易被读成已被 CI 调度**：显式 `ci_wiring.status=file_added_to_candidate_branch` 与 `cloud_run_observed=false`，守卫断言 workflow 无 cron/secrets/deploy → 本地 16/16 与云端运行分开表述；防复发：新增 workflow 必带「是否已云端运行」字段与触发条件说明。

## 三、索引

- 主仓适配与守卫：`ci/u13_fund_fusion_view_envelope_adapter.py`、`tests/test_u13_fund_fusion_view_envelope_adapter.py`
- 主仓报告：`docs/audit/2027-01-01-u31-m21-m22-envelope-adapter-and-readonly-probe-check-and-plan.md`
- 契约：`docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md` §五 信封适配补记、`docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` §六⑩
- 云仓：`API_MCP_READONLY_PROBE_PIT_GATE_AND_DISCRETION_RECEIPT_20270101.md`、`data_interfaces/PIT_INGESTION_GATE.md`、`data_interfaces/verification_receipts/connector_readonly_probe_20270101.json`、`.github/workflows/data-interface-guards-ci.yml`、守卫与摘要

## 四、验收与边界

46+16+16+12 项守卫 OK、全量 **3062 tests OK / 0 failures**、preflight `pass`、manifest 29/0/2；云仓 16/0；唯一入口缺省输出与段 123/125/127 基线逐字节一致。三条红线（M-00 / M-13 / 各原小单元与总框架红线）不变；不写 main、不合并、不注册、不调度、不部署、不接线四方共享文件、不复活 #519 加权排序、不启用综合评分、不落地凭据、不做第二次真实 API 调用；云端 workflow 运行、权威 PIT 数据具备、架构审查与 M-03 准入核销均未发生。
