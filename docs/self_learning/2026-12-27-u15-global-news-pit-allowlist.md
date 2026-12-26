# U15全球宏观/能源新闻与周末跨日传递｜2026-12-27

## 功能边界

- 使用Fed、ECB、EIA官方免费RSS/Atom标题、短摘要、来源发布时间和HTTPS链接；不抓取/转载全文。
- 每个feed独立失败隔离；保留source_id/status/item_count/future_item_count/unknown_time_item_count/feed_error_type，不输出feed URL或原始错误正文。
- 新闻条目的pubDate/published/updated必须单独解析并与ReplayContext.as_of或采集时点比较；feed可访问时间不能替代条目发布时间。未来/缺失/非法/无时区发布时间隔离，不进入当日global_news；只有内部as_of可按上海本地时区解释，不能把feed条目的无时区时间擅自当作上海时间。
- 周末/闭市快照只在交易日状态明确为False时保存；calendar UNKNOWN不能伪装成闭市。下一A股交易日U15重新发布跨日offhours_context。
- U16只把当日U15记录中、且published_at为完整秒级时间的新闻（内部pool.write_output的YYYY-MM-DD HH:MM:SS按上海本地时区解释；外部T格式必须带Z/offset）视为当日新鲜快讯；date-only、T格式无时区、缺秒、compact offset、超精度和非法时间一律不刷新。旧latest不得冒充当日新闻。合法跨日offhours_context保留原始collected_at和历史日期。
- U27对标题、来源、时间和HTTPS链接进行Markdown安全渲染；不自动推断个股买卖影响。

## 公共池allowlist

- global_news父结构专属字段：title/link/summary/published_at/source_id/source_name/category。
- feed_statuses父结构专属字段：source_id/source_name/category/status/item_count/feed_error_type/future_item_count/unknown_time_item_count。
- feed_url、raw error、guid、任意note中的link/url/error/summary和未知字段不通过allowlist。
- feed_statuses父结构明确保留future_item_count/unknown_time_item_count两个安全诊断计数；不能只在内部计算却被共享池allowlist静默丢弃。
- future/unknown计数是安全诊断字段，必须能从公共feed_statuses读取；不因此放宽全局嵌套字段。

## 回归与整合

- RSS/Atom解析、HTTPS链接过滤、重复项、future/unknown时间隔离、ReplayContext.as_of、U15周末保存/下个交易日发布、U16过期latest拒绝、U27 Markdown转义均有mock回归。
- 本次基于当前main `08dcdddff86c7378efb06348d6df24063eb1ccba`干净整合；复用已审查PR #124代码/测试，不携带旧分支历史。
- 本次额外修复：公共feed_statuses allowlist显式保留future_item_count与unknown_time_item_count，同时继续过滤feed_url/raw error。
- 精确新PR HEAD CI待运行；旧PR #124的255/258 tests仅作历史来源，不替代本次整合验收。

## 安全与生产边界

- 不增加或修改cron，复用main既有global_collect周末调度。
- 不发送外部通知、不改变通知静默规则、不修改评分/策略/交易决策。
- 常规测试mock RSS，不要求真实网络/真实行情；真实RSS自然抓取、跨周末持久化和下一A股交易日自然回执仍待生产观察。
- 未改Secret、Runner权限、真实通知、策略阈值或U08私有数据。


## Final code-contract readback

- `core.pool.write_output()` sets `published_at` via `core.clock.now_iso()`, whose exact internal representation is `YYYY-MM-DD HH:MM:SS` in Asia/Shanghai. U16 accepts that one timezone-naive internal form as Shanghai local; external T-form timestamps require Z/explicit offset. Date-only, T-naive, missing seconds, compact offsets and invalid values remain UNKNOWN.
- RSS item publication timestamps are different: timezone-less item timestamps are quarantined as unknown; only date-only receives the conservative Shanghai end-of-day interpretation. A naive `as_of` may be interpreted as Shanghai because it is an internal replay cutoff.
