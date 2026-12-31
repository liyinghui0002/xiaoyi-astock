# U27报告展示与E-172目标Cron组感知watchdog（2026-12-31）

## 现场证据

1. **E-172自然调度组误判**：自然schedule Run `52927349330` 于2026-12-31 15:57 +08到达，但其Cron为`20 1 * * 1-5`（auction）。runtime receipt显示`group=auction`，不是afterhours。16:05 Guard Run `52928398458`仍输出`skip_fresh`，旧守卫把任意新鲜schedule当成当前盘后活性，可能掩盖15:10 afterhours缺失。
2. **dispatch/业务/通知分层**：Guard Run `52907499171`触发watchdog后，scheduled-run Run `52907522406`为`workflow_dispatch`，业务回执`status=skipped`、`receipts=[]`；同一run通知步骤PushPlus accepted，但用户设备实收仍UNKNOWN。平台接受dispatch不等于业务组成功；provider accepted不等于设备送达。
3. **U27展示**：主线已有后台`source_sections`完整保留事实血缘、用户Markdown只显示业务语义/中文时效标签，并已有跨单元全球新闻去重实现。本轮只补齐query参数区分文章ID的回归测试，不重复移植已有实现。

## 修复与规则

- `scheduled-run.yml` run-name显式记录原始Cron，手动运行记录`manual:<group>`。
- 守卫使用`ci.schedule_registry.SCHEDULE_MAP`识别自然schedule组；15:05–16:10只接受afterhours/watchdog Cron作为盘后新鲜活性。
- 迟到premarket/auction不再掩盖afterhours缺失；workflow_dispatch不算自然schedule，近期watchdog手动dispatch走独立30分钟冷却。
- `requested/pending/waiting/queued/in_progress`均阻止重复dispatch；未知状态、无效/未来时间fail-closed。
- 保留main已有HTTP transport/HTTP status/schema校验：GET必须200，dispatch必须204；204只表示accepted。

## 回归

- afterhours窗口忽略迟到premarket/auction Cron。
- afterhours/watchdog正确Cron可以阻止重复补跑。
- 手动watchdog dispatch只触发独立冷却，手动其他组不冒充自然活性。
- 未知/缺失Cron标签不算新鲜；run-name包含Cron或manual group。
- U27新闻去重保留query参数中的不同article ID，同时合并同ID参数顺序/fragment变化。
- 学习测试持续区分workflow_dispatch、业务skipped、provider accepted与设备实收UNKNOWN。

## 边界与验收

本候选不修改生产Cron表达式、Secret、Runner权限、通知开关/收件人、交易逻辑或runtime-data，不执行dispatch/rerun，不发送真实通知。E-163精确27槽位健康审计已在main，U27用户展示/新闻去重实现也已在main，本次不重复移植。

CI只能验证守卫决策和代码契约。合并后下一次自然afterhours/watchdog必须回读GitHub API的event、display_title、Cron映射组别、runtime-data业务组终态和通知分层回执；设备实收仍需可信设备回执或用户确认。

## E-173｜query article ID身份修正

PR #499第一轮U27通知安全CI暴露：`_news_dedupe_key`只保留host/path，导致同路径不同query ID误合并。现保留排序后的query参数、忽略fragment并包含显式端口；回归验证不同ID保留、同ID参数顺序/fragment变化仍去重。第一轮Run `52949962888`为失败证据，不得写成通过；修复后的新HEAD需重新运行全量CI。

## PR #499最终合并回执（2026-12-31）

- PR #499最终HEAD `013619494f7ff83c5eba44e469d0c39e78a31dfb`，22 ahead / 0 behind；merge commit `192d66d9dfb6fc939749e083a816401b716845de`。
- U28 Run `52950173341` / Job `163937600832`：2932 tests / OK；U27通知安全 Run `52950173330` / Job `163937600462`：2932 tests / OK；fingerprint Run `52950173311` / Job `163937600112`：6 tests / OK；freshness Run `52950173288` / Job `163937600215`：SUCCESS，22 ahead / 0 behind，reasons=[]；manifest 29 units / 0 errors / 2 warnings。
- 第一轮U27安全Run `52949962888`曾因query身份碰撞失败；修复后最终HEAD回归通过。保留失败证据与修复链，不将其伪装成一次全绿。
- 合并后尚无新的自然afterhours/watchdog回执；run-name真实API呈现、Cron映射组别、业务组终态与通知实收仍待下一自然运行分别验收。

## E-176｜workflow直接脚本执行的导入上下文

PR #499 merge后push触发Run `52950365276` / Job `163938252309`，checkout main SHA `192d66d9dfb6fc939749e083a816401b716845de`；`python3 ci/schedule_guard.py`在守卫开始前报`ModuleNotFoundError: No module named 'ci'`。该Run没有执行GitHub API检查或dispatch。根因是脚本直接执行时sys.path首项为ci目录，包导入路径无效。现采用包导入优先、仅在缺少顶层ci包时回退同目录schedule_registry，并添加隔离子进程入口回归。下一次真实guard入口仍待验证。

## PR #505合入与真实入口冒烟回读（2026-12-31）

- PR #505最终HEAD `b987ec7d25ec7ed79cc770571b6c7fd75e041728`，10 ahead / 0 behind；merge `ce6d3955e084ad3f118ca8d988180b15f242e12a`。
- U28 Run `52952983743` / Job `163946941142`：2964 tests / OK；U27安全 Run `52952983747` / Job `163946940845`：2964 tests / OK；fingerprint Run `52952983742` / Job `163946940567`：6 tests / OK；freshness Run `52952983807` / Job `163946941184`：SUCCESS，10 ahead / 0 behind，reasons=[]；manifest 29/0/2。
- 合并后真实push触发Run `52953174629` / Job `163947566987` SUCCESS，直接执行`python3 ci/schedule_guard.py`并返回`GUARD_RESULT=skip_outside_hours`。这证明直接脚本入口已能启动；由于当前19:05 +08在守卫窗口外，尚未验证窗口内GitHub API/目标Cron判定，也没有dispatch。

- **第二次合并后入口回读**：PR #507合并后push Run `52954034030` / Job `163950400075` SUCCESS，19:11 +08返回`GUARD_RESULT=skip_outside_hours`。同样是窗口外早退，没有进行API dispatch；两次push冒烟均证明直接入口启动正常，但目标Cron API分组/窗口内行为仍待自然运行。

## PR #508｜精确workflow命令回归

- PR #508只改`tests/test_schedule_loss_guard.py`，最终HEAD `636005c0d3984d38640d348876d22bdf6e47ee6b`，4 ahead / 0 behind；U28 Run `52956056911` / Job `163957207978` 2972 tests / OK；freshness Run `52956056787` SUCCESS。
- 新测试实际运行`python3 ci/schedule_guard.py`，移除GH_TOKEN，断言输出`GUARD_RESULT=error_missing_token`且无ModuleNotFoundError；这比单纯import测试更贴近workflow入口，且不会发API请求或dispatch。
- 合并后push Run `52956375832` / Job `163958286353` SUCCESS，19:28 +08返回`GUARD_RESULT=skip_outside_hours`。入口已多次冒烟通过，窗口内API/Cron分组仍待自然运行。
