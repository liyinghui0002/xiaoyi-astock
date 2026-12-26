# G3/G4只读治理观测器与时间戳一致性｜2026-12-27

## 功能范围

- G3只读聚合分组/单元回执、消费事实引用、事实新鲜度、写入计数与错误复发键；不读取U08私有持仓、不导出事实payload/异常正文/案例正文/消息正文。
- G4周度视图仅统计当前公开仓库、base=main且近7日已合并PR的公开元数据；匿名GET、5秒超时、最多3页、窗口早停；失败降UNKNOWN，分页上限标partial。
- 周度PR API只在周五15:40 schedule或手动weekly+normal opt-in；治理步骤continue-on-error，不门禁、不影响单元执行。
- 外部PR标题按不可信文本处理，动态Markdown围栏防止摘要结构注入。

## 时间戳契约对齐

- data_date是日期字段，可保留严格YYYY-MM-DD。
- source_timestamp/collected_at/fetched_at必须是完整扩展ISO日期+时钟，必须含秒；可选最多6位小数和Z/±HH:MM。
- date-only降UNKNOWN，time-only统一为time_only；compact offset、缺秒、超精度小数、非法日期/时分秒、尾随垃圾均降UNKNOWN。
- 该规则与core.facts._safe_ref_timestamp保持一致，避免生产者回执与G3消费侧出现不同时间精度解释。

## 回归覆盖

- 消费事实混合合法引用与损坏引用时保留UNKNOWN占位，不能误报整体fresh。
- freshness严格拒绝日期后缀垃圾，区分fresh/stale/future/unknown/mixed。
- 时间戳覆盖date-only、time-only、缺秒、compact offset、超精度、非法日期时间、尾随垃圾及合法时区/小数秒。
- 周度PR API覆盖匿名请求、5秒超时、API失败降级、3页partial上限和旧页早停；Markdown围栏覆盖恶意反引号标题。
- 负计数和布尔值不进入facts/events/outputs总计。

## 整合来源与边界

- 基于当前main `1c00a897545a7540d65ad7ecf477f0510f216639`干净整合；依赖#150事实写入血缘和#151不可变事实快照已在main。
- 复用已审查PR #123的G3/G4实现和测试，并补齐与core.facts一致的完整ISO秒级格式约束。
- 精确新PR HEAD CI待运行；PR #123历史317 tests只作为来源证据，不替代本次整合验收。
- 不改变任何schedule表达式、Secret、Runner权限、真实通知、策略阈值或交易行为；未访问U08私有数据。生产周度schedule和真实GitHub API自然回执仍待实际观察。
