# U23/U24/U25案例消费与复盘指标｜2026-12-27

## 功能定位

- U23每日回顾汇总U26案例库覆盖、成熟、待处理和数据质量状态。
- U24每周复盘优先消费U26 canonical case_summaries，不重复计算已有结果；只有U26案例账本尚无记录时，才用公开U01-U07历史输出与U14日K做兼容回补。
- U25每月复盘聚合U24按策略/规则版本/案例类别的收益、回撤和学习候选状态。
- 三个单元只生成复盘指标和人工复核候选，不下单、不改策略、不改权重/阈值/调度。

## 成熟度与fallback保护

- U24 fallback复用交易所日历逐日预期交易日；缺少交易日K、重复日K、日历unknown或非法OHLC均不得标为complete/matured。
- U24最大回撤使用每日high-before-low的保守峰谷回撤，和U26定义一致；不是tick级回撤。
- U24 legacy fallback标记knowledge_mode=public_history_reconstruction、case_source=legacy_source_reconstruction；非PIT，不能用于真实当时决策回测。
- U26 canonical可用时直接消费其outcomes/revision，不再重复重算；U26未生成案例时fallback仅用于公开历史重建并明确标记来源。
- U25对pick_date执行严格YYYY-MM-DD校验；收益/回撤/相对指数字段必须是有限数值，非法核心指标计数并隔离，不将空串伪造成0、不让NaN/Infinity污染聚合。
- 学习候选保留approval_status/validation_status/strategy_change_applied等显式状态；不得自动批准或应用。

## 公共池与验收

- public pool仅放行U23/U24/U25所需统计、case_source、learning_case_summary、learning_candidates和明确的案例指标字段；fact_ref保留fact_id/fact_version；未知/私有字段继续剔除。
- main现有test-pre-layout已覆盖U23/U24/U25路径；不额外复制专用workflow，避免重复全仓CI。
- 本次clean-main整合新增U24峰谷回撤回归；精确新PR HEAD CI待运行。
- 不修改Cron、Secret、Runner权限、真实通知、策略阈值、U08私有数据或交易行为；生产自然日/周/月回执仍待观察。
