# 自我学习｜官方资讯、公告与可选研究适配器的依赖链整合（2027-01-02）

## 历史依赖发现

PR #10–#15并非独立分支：它们沿用PR #9（已关闭但未合并）的父线 a9116b5573007926b221a2496b63cefb164717ea。PR #9提供了core/llm.py、core/research_sources.py、core/source_catalog.py等基础依赖；直接挑取后续PR会遗漏依赖或留下不可导入模块。

## 选择性整合范围

本候选从完整链的末端PR #15提取当前main缺少的可选适配器与测试：
- core/cninfo.py：巨潮公告索引元数据，不下载公告全文。
- core/official_feeds.py：国家统计局RSS、证监会/工信部官网新闻列表。
- core/llm.py：OpenAI兼容API，显式调用，凭据仅由调用方环境提供。
- core/research_sources.py：东方财富研报列表元数据，不绕过付费墙。
- core/source_catalog.py：只读来源能力目录，不参与评分/门禁。
- core/time_sync.py：NTP偏差测量，不修改系统时钟。
- 对应隔离测试；无外部网络请求，均使用mock/fake响应。

没有复制旧PR11的core/sources.py整文件，因为当前main已有更完整的新浪/腾讯/东方财富实现；其指数资金流适配器仍留在候选/未验证状态，不假称已接入。

## 质量与权利边界

- 所有新增适配器均为可选工具；没有单元调用点、自动调度、生产数据写入或策略接线。
- CNINFO、东方财富资金/研报接口的使用许可、频控、稳定性及再分发权利未完成独立核验；来源目录明确保留adapter_ready_unverified或candidate_unverified，不得直接进入生产评分。
- NBS/CSRC/MIIT仅提取官方标题/摘要/原文链接和页面日期；RSS/页面可用性、分页覆盖和许可仍需持续核验。
- 模型API仅在显式调用且提供合法凭据时使用；本候选不读取或记录任何密钥，不调用模型。
- NTP只测量偏差，不修改时钟，不作为业务门禁。

## 防重复与回滚

- 不改core/sources.py现有主线逻辑；不改U10/U11/U13/U14评分、阈值、策略或调度。
- 目录中的Eastmoney指数资金流状态由adapter_ready_unverified降为candidate_unverified，因为当前main没有对应指数资金流函数。
- 如任一来源权利/频控未核实，保留适配器隔离，不接入业务单元；无需回退其他已通过的官方资讯适配器。
