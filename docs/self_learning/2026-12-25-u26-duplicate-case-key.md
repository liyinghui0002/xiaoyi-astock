# U26同轮重复案例键：经验与防复发规则（2026-12-26）

## 事实
正式生产U26运行Run `51801668178` / Job `160146071301`成功，runtime-data已保存U26正式cases.jsonl。回读Blob `d40d5e6cd4917ec481561a13e196911159ce23fd`：30行、26个唯一key、3种重复key、4条重复行，JSON解析错误0。

## 根因
U26从旧cases.jsonl加载key到`done`，但在同一轮扫描多个history events时，发现一个新key后append到`new_cases`，没有立即将它加入本轮去重集合。因此同一unit/symbol/data_date若在多个历史输出中重复出现，会在同一轮被重复收集并写入。

## 修复原则
1. 历史持久化集合`done`与本轮去重集合`seen=set(done)`分离；新key append成功后立即加入`seen`，不能改写`done`的历史语义。
2. 保留同一unit历史输出顺序中的首次出现；不改变key格式和案例身份语义。
3. 不回写/删除已有生产案例；只防止后续新增重复。
4. 单元test模式继续使用独立cases.test.jsonl，生产文件与U08私有数据隔离不变。

## 必测
- 同一key在旧文件已存在：不新增。
- 同一key在本轮两个history events重复：只新增一条。
- 不同unit或不同pick_date：仍可分别新增。
- `new_cases`、`library_total`、实际JSONL行数与唯一key数的关系可核验。
- test模式不触碰正式cases.jsonl。

## 调用规则
凡是按key去重的批处理，必须区分持久化集合与本轮seen集合；每次本轮新增后必须同步更新seen set。修复必须同步代码、回归测试、ERRORS、PROGRESS、README/学习记录，逐文件回读并以精确HEAD CI绑定验证。

## CI失败与修正
首次CI Run `51809152194` / Job `160169866169`运行142项测试，新增回归发现`library_total`为2而预期1。原因是把本轮key直接写入`done`，与`len(done)+len(new_cases)`重复计数。修正为独立`seen=set(done)`：只更新seen，done仍表示持久化历史。新HEAD `eb90fa32b2fa42f4576d85295a03544e7d5a7518`待重新CI。失败记录保留，不覆盖历史。

## 修复验证回执
修正后代码/测试HEAD `5fe79145a636074692f71337ee472ecb1f8ab7ba`：Actions Run `51819071530` / Job `160201518054` SUCCESS，日志确认`Ran 191 tests` / `OK`，新增重复history回归通过。PR #108 Open、未合并；生产既有重复行不回写，需合并后观察下一次正常U26运行是否停止新增重复。

PR #98文档同步后的验证：HEAD `8bb487cc8c4fdb9cfc0d3e13e0d597fa67e09aa0`，Run `51809485348` / Job `160170899294` SUCCESS，日志再次确认142 tests / OK。