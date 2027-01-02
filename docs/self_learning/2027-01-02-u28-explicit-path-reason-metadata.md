# U28 三路径理由元数据（2027-01-02）

## 为什么不能使用单一reason_type

U28当前有三种不同证据成熟度/发现路径，不能把它们混成一个“预布局信号”：

1. `top80_liquidity`：成交额前80的高流动性样本，历史K线验证重复量价异动。
2. `broad_event_queue`：不受前80名限制的全市场同时间槽快照队列，随后经过长期K线确认。
3. `broad_event_queue_watch`：只有重复快照异动、尚未完成充分K线评分的临时观察。

对应公开元数据：
- `top80_repeated_volume_price_impulse` / `u28.top80_repeated_volume_price_impulse.v1`
- `broad_snapshot_event_kline_confirmed` / `u28.broad_snapshot_event_kline_confirmed.v1`
- `broad_snapshot_event_provisional_watch` / `u28.broad_snapshot_event_provisional_watch.v1`

## 不变边界

- 仅按代码内显式`discovery_path`映射类型，不从reason文本推断。
- 不改变top80样本、全市场队列、K线预算、队列持久化、评分、阈值、分箱、排序或调度。
- provisional early_watch必须继续标记为未完成K线确认，不能提升为推荐或买入信号。
- 不扩大公共字段白名单，不暴露私有SQLite原始队列；early_watch仅沿用现有公开字段过滤。
- U31只读消费，不回写U28；类型不同不自动代表语义互补。

## 验证

新增5项隔离测试，覆盖三条发现路径、early_watch保守语义与未知路径不推断。精确HEAD CI通过后仍需自然运行和U31新快照覆盖审计。
