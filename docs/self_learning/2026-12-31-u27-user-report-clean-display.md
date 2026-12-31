# U27用户报告展示清理（2026-12-31）

## 发现
盘前与尾盘报告把内部单元ID、run_id、原始source_timestamp、quality_status、freshness_reason等诊断字段直接打印给用户。此类信息适合后台审计，不适合业务报告。U15全球新闻与U16继承内容还会重复出现。

## 修复
- 用户版仅展示中文单元标题与可读时效说明：当日有效、已过期、待核验。
- 完整来源血缘仍保存在publish.source_sections，不删除、不弱化后台证据。
- 全球新闻按URL（无URL时按标题）跨U15/U16及闭市上下文去重。
- 增加回归：用户Markdown不出现内部ID/run_id/原因码；后台source_sections仍保留unit_id和freshness_reason；新闻只出现一次。

## 验收边界
本候选基于main `97add09295cae70bd182f2c70a763d6fce2c8996`，尚未合并；CI通过前不声称生产报告已更新。未修改通知开关、收件人、生产定时、runtime-data或交易策略。
