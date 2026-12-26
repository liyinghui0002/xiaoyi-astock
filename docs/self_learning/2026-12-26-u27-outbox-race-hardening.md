# U27通知Outbox并发安全复盘｜2026-12-26

## 缺陷一：并发入队的跨批次重复事件

**现象**：两个并发调用可同时读取旧Outbox，均认为相同事件键尚未入队。完全相同批次虽由相同message_id和O_EXCL挡住，但扩展批次与旧批次message_id不同，重叠事件可能分别写入两个消息文件。

**根因**：去重扫描与消息文件创建之间没有共同互斥区；单文件O_EXCL只能保护同名文件，不能保护跨批次事件键集合。

**修复**：使用独立`.enqueue.lock`内核互斥锁，将读取已有event_keys、过滤、计算message_id及写入新消息放在同一临界区。Worker锁与Enqueue锁分离，避免发送处理期间阻塞新事件入队。

**回归**：两个线程通过Barrier同时进入入队流程，分别提交原始批次与扩展批次；断言所有事件键只出现一次、最终累计唯一事件数为4。

## 缺陷二：过期锁文件回收与释放竞态

**现象**：旧实现先stat判断锁文件过期，再unlink并重建；另一个worker可能在stat和unlink之间创建新锁。旧worker释放时也无条件unlink锁路径，可能删除新worker的锁。

**根因**：文件路径/mtime不是锁所有权凭证，stat与unlink不是原子比较删除；旧worker没有确认当前路径仍指向自己创建的锁对象。

**修复**：改用POSIX内核`fcntl.flock`排他锁。Worker非阻塞获取，入队锁阻塞获取；持有打开的文件描述符直至临界区结束。进程异常退出由内核释放锁，不再按mtime删除/重建锁文件；释放时只解锁并关闭自身FD，不删除共享锁路径。锁文件保留为稳定inode。

## 安全与验证边界

- Outbox仅写本地队列；所有供应商在测试中mock。
- 未启用真实发送，未读取或修改任何通知凭据。
- PR #143仅堆叠在PR #133候选分支；PR #133原分支未被覆盖。
- 精确HEAD沙箱测试覆盖并发扩展批次去重、worker锁占用与释放；生产通知投递尚未验证，真实发送仍保持关闭。


## 多进程锁竞争回归补充（2026-12-26）

- 在原线程并发入队回归之外，新增 `test_worker_lock_is_exclusive_across_processes`：父进程持有 `_worker_lock` 时启动独立Python子进程尝试获取同一锁，子进程必须输出BUSY而不得输出ACQUIRED；父进程释放后再次获取成功。
- 该测试直接验证独立进程共享同一锁文件时的POSIX `flock`互斥，而不是仅由线程测试间接覆盖。
- 测试实现位于 `tests/test_u27_notification_pipeline.py`，本次提交HEAD `dafdfdc11396951728aa1bbebbe5be81ecbba891`；CI回执以该HEAD及后续文档提交后的最新PR事件Run为准，未通过前不宣称测试验收完成。
- 边界不变：provider mock、真实通知default-off，不触碰Secret、生产调度、收件范围或U08。

## 最新精确HEAD CI回执补充（2026-12-26）

- 当前PR #143 HEAD：`2b04ba869e1b1b94844115853ccdd76e95415181`；父PR #133 HEAD：`b7fd914aa25c42fe7be3553e9a8fc2bae879fab3`；compare ahead1/behind0。
- 父线#133的workflow过滤更新允许#143 stacked PR目标分支：Push Run `51932071800` / Job `160563123013` SUCCESS，323 tests。
- #143精确HEAD Push Run `51932099776` / Job `160563209165` SUCCESS，326 tests / OK。
- **#143同一精确HEAD的pull_request事件Run `51932106346` / Job `160563230518` SUCCESS，326 tests / OK。** 日志明确显示 `test_worker_lock_is_exclusive_across_processes ... ok`。这是实际PR事件CI回执，不再是此前“只有push、没有PR事件”的状态。
- 所有provider仍为mock；真实通知default-off；未修改Secret、生产调度、收件范围或U08。PR仍Draft/Open/未合并；生产渠道送达未验证。


## 最新文档HEAD精确双事件回执（2026-12-26 18:xx +08）

- 本文档提交后的PR #143最新HEAD：`f4d1d6dc907944fde91c38e890819ca8461bdbf6`；父PR #133当前HEAD/base：`b7fd914aa25c42fe7be3553e9a8fc2bae879fab3`；compare ahead1/behind0。
- 精确HEAD Push Run `51932266731` / Job `160563740620` SUCCESS，日志实测 `Ran 326 tests` / `OK`。
- 同一精确HEAD Pull Request Run `51932272730` / Job `160563759522` SUCCESS，日志实测 `Ran 326 tests` / `OK`。
- 两份Job日志均明确执行并通过 `test_worker_lock_is_exclusive_across_processes ... ok`；本次回读的真实日志已核对，不再沿用前一HEAD的Run作为当前回执。
- 当前PR仍Draft/Open/未合并；provider保持mock，真实通知default-off；真实渠道送达、生产环境行为尚未验证。未改Secret、Cron/生产调度、收件范围、策略阈值或U08私有数据。


## 最新文档检查点与双事件精确回执（2026-12-26）

- 本文档此前仅记录到PR HEAD `f4d1d6dc907944fde91c38e890819ca8461bdbf6`；其后文档提交 `015a5f2d019323dfcaeec8dbc811c7b2201383e6` 的说明遗漏了新HEAD与Run编号，现补正。
- 当前PR #143代码/测试/Workflow内容与f4d1d6检查点完全相同：`core/notifications.py` blob `3a01fd3abacc855a1c765512e03ba72b93699766`、测试blob `be4b3653a0e0dfc7e0e30f3c61b4ecb38343fe42`、workflow blob `ca4caabab6f9b745ba0cd3808c8d7fef91990855`；本次后续变更为文档同步。
- 当前PR #143精确HEAD `015a5f2d019323dfcaeec8dbc811c7b2201383e6`，父PR #133 HEAD/base `b7fd914aa25c42fe7be3553e9a8fc2bae879fab3`，compare ahead3/behind0。
- 精确HEAD Push Run `51932491392` / Job `160564452023` SUCCESS，日志实测326 tests / OK。
- 同一精确HEAD Pull Request Run `51932496680` / Job `160564469310` SUCCESS，日志实测326 tests / OK；线程重叠批次回归与独立子进程 `test_worker_lock_is_exclusive_across_processes` 均实际通过。
- PR仍Draft/Open/未合并；所有provider仍mock，真实通知default-off；真实渠道送达和生产环境行为未验证。未改Secret、Cron/生产调度、收件范围、策略阈值或U08私有数据。


## 当前HEAD再次推进后的精确双事件回执（2026-12-26）

- 本轮复核发现并行窗口已将PR #143从 `015a5f2d019323dfcaeec8dbc811c7b2201383e6` 推进到 `7ea8419feba025b40b2cf79d3b9bd3120c2c0dc4`；当前base仍为#133 HEAD `b7fd914aa25c42fe7be3553e9a8fc2bae879fab3`，compare ahead **4** / behind **0**。
- 精确HEAD Push Run `51932727570` / Job `160565203779` SUCCESS。
- 同一精确HEAD Pull Request Run `51932732846` / Job `160565219933` SUCCESS；回读日志实测 `Ran 326 tests` / `OK`，`test_worker_lock_is_exclusive_across_processes`实际通过。
- 本次HEAD代码/测试仍为同一并发硬化实现；文档追加是为使最新精确HEAD与CI回执有可追溯落账。当前PR仍Draft/Open/未合并；provider mock，真实通知default-off；真实渠道送达/生产行为未验证。未改Secret、Cron/生产调度、收件范围、策略阈值或U08私有数据。



### Latest parent refresh and exact-head race receipt｜2026-12-27
- Parent #133 refreshed HEAD `7afd1113fdfb79ce6a650f19a612557426d4b12c`; this PR is stacked directly on that exact head.
- Current code/test HEAD `f2a9a5de030b90652a0029887a5d712901a2566e`; Pull-request Run `52016835266` / Job `160831745343` SUCCESS, **393 tests / OK**.
- Logs explicitly confirm the worker lock is exclusive across processes, not unlinked after release, and prevents duplicate processing. All providers mocked; both notification opt-ins false. No real send, Secret or schedule/cron change.
