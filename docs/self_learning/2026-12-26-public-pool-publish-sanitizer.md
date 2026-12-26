# 共享池公开发布递归净化案例｜2026-12-26

## 根因
helper单测通过不等于生产写盘路径使用helper。必须覆盖UnitBase.run()→pool.publish()→latest.json/events.jsonl。

## 规则
1. 在canonical publish边界执行净化。
2. 生命周期box和非box公共摘要的嵌套dict/list都必须递归白名单，未知字段默认drop。
3. 保留U23-U25复盘输出字段、U24 pick_date/sector基准字段、U28 discovery_path/recommendation_scope。
4. U08 Position-T私有数据禁止写入shared_pool；publish拒绝不阻断U08自身运行。
5. NaN/Infinity不得写入JSON，使用math.isfinite过滤并设置allow_nan=False。
6. 测试真实调用pool.publish并回读latest.json/events.jsonl，不只测helper。
7. 不为净化新增中央业务门禁，不改策略/评分/交易决策。

## 验证
PR #115已合并：`cdb30804e736980d880ec0965a7b033d80d5a39b`；功能/测试HEAD `e38a19159d4138c65b90dd73078a412327963791`，Run `51822756648` / Job `160213292244` SUCCESS，208 tests / OK；后续只有文档同步。
