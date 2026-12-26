# U14源时间缺失与ticktime格式诊断｜2026-12-26

## 生产事实

- 2026-12-25 22:42:43 afterhours首轮回执：U14 partial，market_all覆盖1300只，`source_timestamp=missing`，`date_basis=collection_date_unverified`。
- 2026-12-25 22:45:50 watchdog重跑afterhours+weekly：U14覆盖升至5584只，仍为partial且`source_timestamp=missing`；U22/U23/U26/U27均有本轮成功回执。
- 因此必须把“覆盖率”和“源时间可验证性”分开。不能因5584只覆盖就标fresh，也不能把`collected_at`或采集日期当成行情源时间。

## 代码路径与待证事实

- `core.sources.market_page()`将新浪原始`ticktime`透传；U14仅接受包含完整日期与时间的字段作为`source_timestamp`。
- 目前已确认生产事实是源时间缺失，但runtime-data回执没有保留原始ticktime值；尚不能断言实际值一定是HH:MM:SS，也不能排除缺失/其他格式。
- PR #129只增加`ticktime_format_counts`与最多两个截断样例，分类full_datetime/date_only/time_only/missing/other；不改变时间推断、source_timestamp或新鲜度判断。

## 永久规则

1. 原始源时间、公开发布时间、系统采集时间分开保存；不互相代替。
2. 只有完整且可验证的源日期时间才能建立source_timestamp；time-only/date-only保持UNKNOWN。
3. 覆盖充分但源时间缺失，质量仍为partial；不能仅凭coverage把事实标fresh。
4. 先收集格式诊断证据，再决定是否调整供应商解析；不根据猜测拼接日期。

## 实施与验证

- PR #129 branch：`fix/u14-ticktime-shape-diagnostics-20261226`。
- 功能/测试HEAD `a6e1a02b7426b26367f96c7a4534491bb27d8120`；Run `51870848191` / Job `160367447425` SUCCESS，244 tests / OK；manifest 28 units、0 errors、19 warnings。
- 该Run为pull_request merge-result CI，checkout merge ref `e513c4a`，不是裸分支HEAD测试。
- PR仍Open、未合并；本次只验证诊断逻辑，不代表已经取得下一次真实行情的ticktime样本。

## 后续验收

下一个A股交易日U14自然运行后，读取market_all.quality中的ticktime格式计数与样例，确认真实原始格式；随后再决定是否增加可靠源时间来源或保留UNKNOWN。不得用mock测试替代自然生产回执。


## 2026-12-26｜E-139诊断类型健壮性补充
- 复核PR #129 patch时发现原始ticktime样例留存对raw_ticktime直接调用len()，分类虽已转str仍不能保护非字符串输入。
- 已改为None安全的raw_text规范化，分类和样例截断使用同一文本；新增整数150000回归，要求U14不中断、source_timestamp仍missing、other计数和样例正确。
- 该修复不改变source_timestamp推断、不拼接采集日期、不改变数据源和新鲜度语义。CI待新HEAD回执。


## E-139最终复核与验收回执（2026-12-26）
- 当前PR HEAD `67741d4d71b03681f5f74372b6808f5f2e476c03`，代码/测试差异包含U14诊断与非字符串输入修复；精确HEAD Run `51884967626` / Job `160412892730` SUCCESS。
- 日志逐项确认time-only与integer ticktime回归执行通过；245 tests / OK；manifest 28 units、0 errors、19 warnings；artifact `xiaoyi-unit-manifest-51884967626`已上传。
- 独立COMMENT Review `6513409078`已提交；未发现阻断性问题。非阻断边界：格式分类是原始形态诊断，不等于日期/时区语义校验；后续若要改变source_timestamp/freshness解析，需另行设计严格测试。
- PR仍Open / 未合并。沙箱已通过；生产环境/真实行情源未验证。下一交易日自然回执用于确认真实ticktime分布，不作为当前迭代门槛。
