# U16 公告旧载荷兼容修复与 U27 静默窗口诊断

日期：2026-12-29（Asia/Shanghai）
关联：U16 盘前预热；U27 通知 outbox
基线：xiaoyi-astock main 3cbc7588911b6718181c21afdf8c54bb408413a5
规则：局部单元故障隔离；旧版公开输出向后兼容；通知静默窗口与外发失败分层

## 1. 已证实的 U16 故障

自然运行 Run 52422130538 / Job 162160432816 的 U16 日志报：

KeyError: 'categories'

调用位置为 units/u16_prewarm.py：U16 读取 U10 公告输出的 payload.symbols 时，直接用 a["categories"] 访问字段。

当前 U10 新输出会写入 categories，但 U16 消费的 latest 输出可能来自较早版本/不完整记录。消费者把一个可选展示字段当成必填字段，导致整个 U16 失败。

## 2. 最小修复

- 将公告 symbols 记录中的 symbol / categories 按可选字段读取；非 dict 记录跳过。
- categories 缺失或为空时按空列表处理；字符串形式规范化为单元素列表。
- 不改U10产出契约、不改选股策略、不改调度、不改生产阈值。
- 在 tests/test_u16_prewarm_global_context.py 增加旧载荷缺少 categories 的回归测试。

验收以该修复分支最终HEAD的CI为准；未有精确HEAD CI回执前不得标记测试通过或生产修复完成。

## 3. U27 未发送通知的独立原因

同一自然运行的通知Worker回执为 deferred=1, accepted=0, failed=0, processed=0。Worker先执行统一市场通知窗口保护；当时处于盘前窗口之外，因而没有调用任何渠道provider。

这是静默保护生效，不是PushPlus/SMTP返回拒绝。原Worker在检查outbox目录/队列之前先执行市场窗口保护，因此即使没有任何待发消息也会返回deferred=1；该计数不能单独证明存在待发消息。修复后先检查队列并在非交易窗口清理过期消息，仅对真实的同日queued消息计deferred；同日消息仍等待后续市场窗口内的Worker运行。应分别核对：
1. 是否存在当日queued outbox；
2. 后续市场窗口内是否出现自然worker运行；
3. 是否有provider accepted回执；
4. 是否有用户设备实际收件确认。

当前不修改通知策略、双重opt-in、Secret、收件人、Cron或外部触发器。历史已验证的Gmail邮件触发PushPlus路线与U27 worker直连路线是不同通道，不得混为一谈。

### U27 worker 计数修正（同一候选PR）

- 原因：市场窗口保护早于outbox扫描，空目录也会得到 deferred=1；过期消息也会被静默窗口挡住，无法及时记为stale。
- 修复：先在锁内扫描消息并校验日期；过期/无日期消息可在任何时段标记stale（不调用provider）；仅同日queued消息在窗口外计入deferred。
- 回归：空outbox窗口外deferred=0；过期消息窗口外stale=1且provider调用数为0；同日queued消息原有deferred测试继续保留。
- 该修复不改变双重opt-in、通道优先级、市场窗口外禁止发送或任何Secret/收件人。

## 4. 防复发与状态边界

- U16消费者对跨版本公开payload中的可选字段采用容错读取；核心身份字段缺失时仍应显式跳过或标记无效，不能静默伪造数据。
- 回归测试验证缺少categories时U16仍可生成观察项，且公告分类为空。
- 代码/测试PR通过不等于自然运行成功；自然运行成功不等于微信设备送达。
- 未经Owner单独授权，不改变U27生产发送配置和调度。
