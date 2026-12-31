# 31单元目标架构演进｜AI接手入口

> 本目录内容属于PR #521候选文档，不是main已采纳的权威规则。读取本入口后，仍必须遵循main中的权威入口和安全边界。

## 0. 接手前必读（权威顺序）

1. 仓库根目录 `AGENTS.md`。
2. `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md`。
3. 在有本地checkout与Python的环境中执行 `python ci/xiaoyi_full_mode_preflight.py --root .`。本次对话没有本地仓库checkout，因此**未执行本地CLI**；GitHub文件回读不能替代该步骤。
4. `PROGRESS.md` 顶部最新快照，并核对其 `as_of` / `source_main_sha`。
5. `ERRORS.md`。
6. `docs/blueprint.md`（业务方向权威母版）。
7. `docs/DOCUMENT_AUTHORITY_INDEX.md`、`docs/cross-repository-architecture.md`、`docs/deployment.md`。
8. 全局架构讨论再读 `docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md`、`docs/architecture-convergence-plan.md`。
9. 最后读本目录两份演进稿和 `docs/audit/2027-01-01-full-system-evolution-audit-candidate.md`。

根目录 `README.md` 明确指定的接手入口是 `AGENTS.md` + 上述全模式启动自检；仓库根目录不存在 `GPT_START_HERE.md`，不要假定存在或以它替代真实入口。

## 1. 本PR候选资料

- [31单元目标架构演进蓝图补充稿](31-unit-system-evolution-blueprint-proposal-2027-01-01.md)
- [逐单元改造一览表与系统任务台账](31-unit-system-evolution-matrix-2027-01-01.md)
- [全系统现状审计候选稿](../audit/2027-01-01-full-system-evolution-audit-candidate.md)

三份资料互相配套：审计稿记录证据边界；蓝图稿记录目标与架构原则；矩阵记录单元差异、依赖和改造顺序。它们目前均为候选稿，不覆盖main上的权威母版。

## 2. 当前远端基线与本PR状态

本入口最近核验时间：2027-01-01（Asia/Shanghai）。

- 业务主仓：`liyinghui0002/xiaoyi-astock`；默认分支：`main`。
- 本轮最新读取到的main HEAD：`83003004076ce72e877394e88519aa2b8c2ac612`（2026-12-31T21:06Z自动报告提交）；前一轮基线为`310e863b8c1a225caddb9a4dbf4054f322925a10`。
- 本PR：[#521](https://github.com/liyinghui0002/xiaoyi-astock/pull/521)，分支 `docs/31-unit-system-evolution-audit-20270101`。
- 此前已验收HEAD `553ae45d072f8d9d615f2b55442e4ccba2aab094`；后续候选HEAD `9fc2dda8a336a18d59c70d255271445321a5e943`在main仍为`310e...`时Freshness通过。main随后前进到`83003004076ce72e877394e88519aa2b8c2ac612`，本轮compare显示候选分支20 ahead / 1 behind。当前文档补充会再次推进分支HEAD；接手时以PR实时metadata为准。
- PR #521 changed files本轮回读为四份文件（三份候选资料 + 本接手README）；无Review提交、无inline review thread。Freshness Run `53038170478` / Job `164230805059` SUCCESS精确对应旧HEAD `9fc2dda8a336a18d59c70d255271445321a5e943`，当时19 ahead / 0 behind、reasons=[]。main随后推进至`83003004076ce72e877394e88519aa2b8c2ac612`，当前候选HEAD已落后1个主线提交；该Run不再代表当前分支新鲜度。当前候选HEAD在本次README更新前为`969190c3a1bdcc8e3d89d6ecd5827a54393af929`，本次提交后须再次核验。该CI只验证分支新鲜度，不等于业务测试、蓝图采纳或生产验收。
- 本分支新增本接手入口后，必须重新读取PR head、compare、changed files及该新HEAD的Freshness Run，再更新PR说明。

## 3. 同期关键候选与去重状态

| PR | 本轮已知状态 | 接手动作 / 禁区 |
|---|---|---|
| [#522 U30整合](https://github.com/liyinghui0002/xiaoyi-astock/pull/522) | Draft/Open；本轮compare为13 ahead / 0 behind；Run `53033611193` Core/receipt、`53033611178` U28、`53033611331` U27 safety及`53033611236` Freshness均SUCCESS；Freshness Run `53033583367`的失败是旧PR事件SHA `618b21c...`触发时分支已前进到`17f1822a...`导致的stale-event检测，不是业务测试失败 | 复用现有整合，不重复开发；继续审查源文件与共享池schema。未合并、未注册、未调度、未生产运行；数据来源权利/PIT/Owner准入仍独立阻塞。 |
| [#523 U26短周期学习](https://github.com/liyinghui0002/xiaoyi-astock/pull/523) | Draft/Open；compare为6 ahead / 0 behind；CI Run `53033522803`的checkout预期HEAD为`6eccef31de6e6fb8484ca2858b1ec6a4c75cbde4`；U26专项26项通过（含短周期候选回归），但全量2973项有3个已知fixture失败（calendar force_closed、两个multi_ai emit），须单独修复/重测 | 保留旧60日成熟语义；3/5/10/20日候选仅review-only，不自动改策略。需重新核验最新HEAD和CI。 |
| [#524 U14指数基准来源权利阻塞](https://github.com/liyinghui0002/xiaoyi-astock/pull/524) | Draft/Open；仅记录阻塞的文档候选 | 不执行provider请求、probe或workflow dispatch；未经来源权利审查及Owner明确授权，指数基准事实保持UNKNOWN。复用已有 `core/index_kline_normalize.py`。 |

上述状态是2027-01-01本轮已读取的快照，不替代下一位AI的实时回读。其他开放PR、Issue、分支和协作者任务也必须按AGENTS启动自检逐项复核；不要只看#521–524。

## 4. 目标架构事实边界

- main的 `registry.py` 当前注册U01–U29，共29个实现单元。
- U30有整合候选PR #522，但仍未合并、未注册、未调度、未生产运行。
- U31当前未注册、未实现；属于目标架构研究候选。
- “31单元”是演进目标，不是当前上线数量。
- U08私有持仓与做T数据不得进入公共池、跨单元视图或U31。
- U31只读并列证据与分歧；不得生成中央总分、排名、投票、统一推荐或写回上游单元。
- 复用既有 `core.facts`、`core.pool`、U23–U26学习链、多AI共享池和已有事实采集器；先证明缺口再增量扩展。
- 业务原则：资金行为/市场认可优先，多维共振为基础，政策为催化，新闻信息为辅助；不得把供应商估算伪装为真实账户资金。

## 5. 任务状态定义与认领

所有任务必须标记为以下一种或多种状态，不能跨级宣称：

- `NOT_STARTED`：未开始。
- `IN_PROGRESS`：已有明确owner、分支和实际工作证据。
- `WAITING`：仅等待直接依赖，须注明下一复查条件。
- `BLOCKED`：存在权限、来源权利、Owner审批或不可绕过的外部前置条件。
- `CODE_READY`：代码已写入候选分支。
- `TESTED`：精确HEAD对应测试通过。
- `MERGED`：main已包含合并提交。
- `NATURAL_RUN_VERIFIED`：生产自然运行有可核验Run/Job/receipt。
- `PRODUCTION_ACCEPTED`：真实业务环境验收证据完整。

认领新任务前：查Issue/PR/branch/claim ledger与changed files，先去重；每个共享文件只能有一个写入owner。认领记录至少写明 `task_id`、owner、repo、branch、base_sha、head_sha、paths、依赖、验收命令、Run/Job、回滚点、下一复查条件。未收到协作者实际accepted/started回执，不得声称其已接单。

## 6. 下一步顺序（不构成全局门禁）

1. 更新本PR候选文档的实时状态字段；本矩阵中旧PR快照必须随本轮实际回读纠正。
2. 审查PR #522的精确HEAD、源代码、测试与共享池白名单；不重复其已有实现，不因CI通过推断来源权利。
3. 复核PR #523的短周期候选兼容性及精确HEAD测试，保留60日旧逻辑。
4. 复核U13/U14最新runtime-data事实；不得以代码具备替代真实源时间、单位、覆盖和PIT证据。
5. 复用现有多AI审计结构，补齐盲测、身份核验和T+1/T+3/T+5/T+10结果追踪，不把NON_BLIND样本算独立共识。
6. 先做U31只读离线原型与负向测试，证明增量价值后再讨论注册。
7. 与其他PR协调后，才将候选条款同步到main的 `docs/blueprint.md`、`PROGRESS.md`、AGENTS或启动入口；不得覆盖其他分支已认领的共享文件。

## 7. 变更与验收红线

不得擅自合并PR；不得改生产workflow/cron、Runner权限、Secret、通知收件人、交易策略/阈值或runtime-data；不得做未经授权的供应商网络请求；不得读取或传播凭据；不得触碰U08私有数据。测试使用隔离模式。每次改动后回读文件、Blob、branch HEAD、compare、CI checkout SHA与Job日志。

本入口本身只是候选文档，不是平台自动Hook。没有本地checkout时，人工启动仍需按第0节操作；GitHub Freshness CI不代表ChatGPT自动加载此入口。


## 8. 本轮补充的跨仓阻塞事实

- U30候选的成员查询默认关闭；只有 `enable_member_lookup=true` 且 `membership_data_use_authorized=true` 两个参数同时为真才调用 `sina_sector_board_members`。这两个配置值不是供应商授权/Owner许可的外部证明；未执行任何probe，请继续保持默认关闭。
- PR #519 的Review已明确反对 `resonance_score` 加权总分和排序；其代码与用户已明确的“不合并总分、不排名”方向冲突。不得因PR自称Owner request而忽略已记录的原始约束。
- 云仓 `daily_feedback/2026-12-31.md`已有9条授权审核推荐，但 `daily_feedback/index.jsonl`仍只有12-30一行。日反馈生成器的digest是对结构化反馈报告输入计算的SHA256；12-31日档只留16位摘要前缀，不能从当前云仓recommendations文件的SHA替代。未取得完整报告digest前不追加index行、不改历史记录。
- 云仓active-task-index快照时间仍为2026-12-27，inventory_complete=false；文件记录active=6、READY=0、外部队列UNKNOWN。它不是当前完整任务库存，也不能证明云端Agent在线/接单。
