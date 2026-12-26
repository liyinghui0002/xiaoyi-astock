# U15/U13后续mainline检查点｜2026-12-27

## 根因与同步

#154和#155合并后，PROGRESS.md、ERRORS.md和docs/blueprint.md仍保留#124/#131为开放候选的旧快照。旧PR已被clean-main新PR替代，必须同步主线状态，避免旧分支再次成为错误合并入口。

## 本轮状态

- 当前main：`b11a4c7188ea8bb98c7c8cc6d720822bffa6e1a2`。
- #154 U15全球官方RSS/Atom新闻与周末跨日传递已合并，376 tests / OK。
- #155 U13行业/概念资金源隔离适配器已合并，398 tests / OK。
- #124/#131已关闭为superseded；旧分支仅供历史回溯。
- 当前开放候选：#137/#140、#133/#143、#144、#145/#146、#126、#111、#60；#138需与#137去重。

## 持续约束

- U13板块资金源不等于真实主力账户；source_available_at UNKNOWN、PIT false、Eastmoney动态分页覆盖未证明，不进生产评分。
- U15全球新闻必须有可信发布时间；future、invalid、timezone-less来源条目隔离。内部as_of与外部新闻发布时间使用不同解释规则。
- U27通知outbox保持default-off/mock-only；不得配置Secret或启用真实发送。
- U14分钟线、Qlib、BaoStock仍需PIT、证券状态、复权、单位及授权验证。
- #111不得与#149重复增加afterhours调度；#126文档必须接入权威启动入口后才算完成。
- 生产Cron、Secret、Runner权限、真实通知、策略阈值、U08私有数据与交易行为未修改。
- 沙箱/公共Runner通过不等于生产自然运行或真实市场验收；runtime-data本轮未读取。
