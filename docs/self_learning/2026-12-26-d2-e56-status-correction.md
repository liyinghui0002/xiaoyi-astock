# 豆包MainAgent D2 / E-56状态纠偏（2026-12-26）

## 全盘核查
- 原Issue #74的D2状态是“部分证据好转、代码契约未闭合”；ERRORS.md E-56仍保留PR #73候选文字。
- 当前main `ci/run_group.py::_afterhours_observation_complete()`已要求U14生产者receipt/latest/fact当日一致、U22/U23/U26/U27消费者receipt-bound outputs同日且run_id匹配。
- U27简报路径必须相对仓库根、安全解析、存在且非空；source_sections字段与源latest run_id需可核对。
- partial可用market_all事实允许带质量提示完成；消费者partial和明确标注的stale/unknown来源不再单独触发无限补跑；缺失/错日/receipt-output run_id不匹配/坏结构仍保持不完成。
- PR #103已合并，merge `1a7f7233de20aa7ea6a4f15c4a7a7c1098f57423`。
- 精确功能HEAD `8b0f8a0f9d943263b075062eaeac22057c7e09ae`；Run `51813529482` / Job `160183811270` SUCCESS，日志确认160 tests / OK。

## 状态分层
- D2 afterhours代码完成谓词：main已合入，代码测试通过。
- 自然afterhours schedule是否触发、当日生产receipt是否产生、runtime-data是否跨workflow回读：仍需实际自然运行证据；不把CI success、watchdog skipped或其他组运行当作afterhours生产完成。
- PR #73旧候选不再作为当前main状态依据；以PR #103 merge与main文件回读为准。

## 防复发
- 组完成判定必须同时核对producer receipt、consumer receipt、latest output日期、run_id和关键文件；“workflow success/组曾运行”不等于业务交付完成。
- 对可用partial数据和stale/unknown来源采取可解释降级，不无限补跑；对缺失事实、错误日期、错误run_id、路径穿越和畸形结构fail-closed。
- 父工单和ERRORS旧候选状态需随main合并证据同步，不重复开发已合入能力。
