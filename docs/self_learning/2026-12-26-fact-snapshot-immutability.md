# 公共事实快照同秒不可变写入规则｜2026-12-26

## 缺陷现象

公共事实写入器原先仅使用采集时间生成快照文件名。两个不同payload若在同一秒内、同一kind和data_date下写入，会得到相同路径；后一次write_text覆盖前一次快照，但两次写入回执仍可能分别被记录，造成回执与实际文件内容不一致。

## 根因

文件名只编码时间，不编码事实内容版本；同秒内时间戳不具备唯一性。latest.json是可更新指针，但历史快照文件本身必须不可变，不能与latest指针共用同一覆盖语义。

## 修复规则

1. 快照文件名保留可排序的时间前缀，并追加`fact_version`内容摘要前缀，形成同秒不同内容的唯一文件名。
2. 内容版本由规范化事实内容计算；相同内容可得到相同版本，不同payload必须得到不同版本。
3. 每次写入保留独立历史快照；`latest.json`只作为指向最后一次成功写入的可更新指针。
4. 写入回执中的`fact_version`必须与对应快照内容摘要一致。
5. 不以sleep、毫秒时钟或随机时间延迟替代内容身份；测试必须固定时钟，直接制造同秒冲突。

## 回归验收

`test_same_second_different_payloads_are_preserved_as_distinct_facts`固定`now_iso`，对同一kind/data_date/秒连续写入两个不同payload，断言：
- 两次返回的file路径不同；
- 两个快照文件均存在且各自payload未被覆盖；
- 两个fact_version分别匹配对应快照内容摘要；
- latest.json指向第二次写入。

## 当前整合状态

- 修复位于PR #142，堆叠在PR #139之上；依赖顺序为#125→#139→#142。
- 当前沙箱精确HEAD在添加本说明前为`1b52067e9706d2b2042f89c784216c8e9e8bf995`，Run `51928286388` / Job `160551249502` SUCCESS，专项8+6 tests、全仓276 tests / OK。
- 本说明仅记录实现规则和测试证据；生产写入环境、真实市场数据接入仍未验证，不阻塞闭市期间继续迭代。
- 不自动合并；不修改生产Cron/Secret/Runner权限/真实通知/U08私有数据。



### Parent refresh validation record｜2026-12-27
- 已将#139最新父HEAD `55f82ca10a7bba61d24ce060568e97fe4904d511`纳入本分支第二父；本分支保留同秒快照唯一版本文件名修复，并同时包含父线严格ISO时间戳净化器。
- 为触发仅监听main目标分支的公共PR测试workflow，暂时将PR #142 base指向main；完成精确沙箱验证后恢复base到#139父分支。不合并、不改生产配置。
- 当前代码/测试验证等待中；不把#139的296项测试回执替代本PR的组合验证。



### Exact combined-parent validation receipt｜2026-12-27
- Parent #139 HEAD `55f82ca10a7bba61d24ce060568e97fe4904d511` is included as the second parent; this branch preserves the immutable same-second snapshot filename fix and strict fact-ref timestamp contract.
- During validation the PR temporarily targeted current main `e197ce9ed6703a9431d9f82a509090d68649aec8`; both PR workflows completed successfully before base was restored to parent #139.
- PR Run `52013854297` / Job `160822229763` SUCCESS; full repository **332 tests / OK**. Receipt-lineage Run `52013854289` / Job `160822229524` SUCCESS; targeted fact-lineage **9 tests**, run-group **6 tests**, full repository **332 tests / OK**.
- Logs explicitly confirm both `test_same_second_different_payloads_are_preserved_as_distinct_facts` and `test_safe_ref_timestamp_requires_canonical_full_iso_datetime` passed.
- PR base restored to #139 branch at exact HEAD `55f82ca10a7bba61d24ce060568e97fe4904d511`; compare was ahead18/behind0 before documentation receipt.
- Sandbox passed; PR remains Open/unmerged; production fact persistence and natural workflow receipt behavior remain unverified.



### Latest parent refresh｜2026-12-27
- Parent chain has advanced: #125 current mainline refresh HEAD `b42d89b77e97c4d1d6863131764d4c7686ecd014`; #139 current refreshed HEAD `beb8b76fbf678ea2a021d064ad8ce10200009c28`.
- This branch now includes #139 HEAD `beb8b76fbf678ea2a021d064ad8ce10200009c28` as second parent and retains both immutable snapshot versioning and strict ISO timestamp validation.
- Previous 332-test run belongs to the prior parent snapshot `55f82ca10a7bba61d24ce060568e97fe4904d511`; it is historical only. New combined HEAD requires its own CI result.



### Latest parent exact-head sandbox receipt｜2026-12-27
- Parent #139 refreshed to `beb8b76fbf678ea2a021d064ad8ce10200009c28` after #125 was rebased onto current main; this PR base is that exact parent HEAD.
- Combined PR #142 head tested: `930c083a9b91c219b7c8aef6759d09d7a4c770f5`. Source blob `898edbf0d0e3c9b12c016e309cc8c5e0b3f59828`; test blob `c846038e3155bbc492c005e07113061a8efbe941`.
- Receipt-lineage Run `52015260956` / Job `160826711844` SUCCESS. Targeted fact-lineage **9 tests**, run-group **6 tests**, full repository **337 tests / OK**. Logs explicitly confirm both strict ISO timestamp and same-second immutable snapshot regressions.
- PR #142 remains Open/unmerged; compare parent→child ahead22/behind0 before this documentation-only receipt. Production persistence and natural workflow receipt remain unverified.
