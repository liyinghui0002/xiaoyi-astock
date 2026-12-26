# 豆包MainAgent D3 / U26正式案例持久化生产回执（2026-12-26）

## 代码与测试核查
- PR #77已合并，merge `9daf4b56eee4495f8809d3a8d62ad3cdfa94f493`；snapshot白名单登记U26正式`cases.jsonl`，不复制test案例，U08仍排除。
- 精确HEAD `b0fada58141de0e8885860d07902ee103535a41c`；Run `51784604780` / Job `160091723886` SUCCESS，96 tests / OK。
- PR #108已合并，merge `3c5bcab681ed92ad4164d2e86a2c66d5ee2b689f`；同一unit/symbol/data_date跨history events只新增一次。精确HEAD `eb90fa32b2fa42f4576d85295a03544e7d5a7518`；Run `51819071530` / Job `160201518054` SUCCESS，191 tests / OK。

## 真实生产跨workflow回读
- 自然schedule Run `51870378540`，event=schedule，main HEAD `60fad9ab91aa405b1891e1dc9e2535cefdc8caed`，SUCCESS；Job `160365893259`执行snapshot save，日志显示中转237个文件。
- runtime-data commit `3ea366676e60128ca662c364b414e8e415007eba`对应该Run；正式路径`data/units/u26_learning/cases.jsonl`可读。
- 文件30行、30条JSON有效、0坏行、26个唯一key；3个重复key组、4条超额重复行；U01 9条、U02 4条、U03 17条，未包含U08。
- PR #108只阻止新增重复，不清理已有生产重复行。当前没有修改runtime-data或生产文件；清理需另行审批与备份/回滚方案。

## 验收结论
- D3“正式案例跨workflow持久化”已完成：代码白名单、隔离测试、自然schedule、runtime-data真实文件回读证据齐全。
- D3数据质量仍有历史重复key，作为独立待处理项保留；不能把它混成“持久化未完成”，也不能未经授权清理生产数据。
