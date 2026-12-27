# 2026-12-27｜正常输出消费追溯、U29研究数据边界与公开AI文本安全

## 1. 本轮基线与证据边界

- main基线：bbbc8e353745852009a72d6ac92b13ac1b58e26e。
- PR #201（正常模式输出消费追溯）CI通过：HEAD 87da6c7ecdf70f72e466d952eead75522d933bc3，Run 52081419172 / Job 161038837965及Run 52081419176 / Job 161038838323，584 tests / OK，manifest 29/0/1。Open/Draft，未合并。
- PR #202（afterhours U13可选语义）CI通过：HEAD 7e0f4c8effe41ee4fea1bcb5b9c105f429bf64d7，Run 52080924212 / Job 161037219171，583 tests / OK，manifest 29/0/1；receipt-lineage和只读STATUS派生任务也通过。Open/Draft，未合并。
- PR #203（U29 18条研究事件Schema回归）CI通过：HEAD a8f307ab4f00704de539540dea1476eafdafbd9d，Run 52081547598 / Job 161039293363，584 tests / OK，manifest 29/0/1。Open/Draft，未合并。
- CI仅为精确HEAD沙箱验证，不是生产自然运行或真实数据验收。

## 2. 正常运行的公共输出消费追溯

- 历史回放ReplayContext原本已有consumed_output_refs；此前审计应明确区分回放和正常模式。
- 正常模式core.pool.read_output/read_all_outputs/read_output_history此前没有把实际读取的来源版本记录到UnitBase回执。
- PR #201在既有core.pool上增加上下文追踪；记录unit_id、run_id、published_at、data_date、rule_version和完整公开输出记录SHA-256，不复制payload；同一输出多次读取去重。
- UnitBase将引用放入正常回执和runlog evidence_snapshot。U08通过显式排除保持原回执结构；回归测试仅在临时目录模拟U08标识，不读取真实U08私有SQLite/持仓。
- 不新增消息总线、共享业务数据库、全局门禁或业务评分逻辑。

## 3. afterhours描述合同纠偏

- 现有完成谓词实际核验同日U14 market_all及U22/U23/U26/U27 receipt-bound输出；U13是可选资金背景增强。
- 原RECEIPT_RULES和函数docstring仍写U13必需，和实际谓词/既有缺U13回归测试冲突。
- PR #202只修正文案、合同断言和测试路径，不改变运行判断、分组、cron或生产配置。

## 4. U29生命周期研究边界

- 18条事件均可通过纯Schema校验；PR #203已将该事实固化为测试。
- 数据集仍为research_only_not_pit_complete；system_discovered_at、system_consumed_at、collected_at均UNKNOWN。
- 风险警示法律状态、企业整改履约、经营质量必须分轴记录；申请、补材料、交易所批准、生效、部分摘星、完整摘帽和重新实施是不同事件。
- 摘帽只说明对应交易所风险警示状态变化，不等于主营盈利、现金流、偿债和经营质量恢复。
- 不具备PIT公开/采集/系统消费时间证据的历史案例只用于事后研究，不得进入当时可得信息回测或当前生产风险状态机。
- U29仍复用U10/U12/U13/U14，不新增U30，不把修复状态自动传成其他单元加分/减分/否决。

## 5. U26多AI候选的公开数据安全阻断

- GitHub API确认xiaoyi-astock为public仓库；runtime-data分支属于公开发布边界。
- PR #57拟将multi_ai_selection_pool.jsonl和multi_ai_comparisons.jsonl加入runtime-data快照。当前候选代码的raw_opinion为自由文本，selection_output/market_context/result_linkage可包含任意嵌套文本；仅递归检查字段名无法证明文本内容安全。
- authenticated_ai_id只是可信适配层提供的参数，不构成远程身份认证。
- 因此不直接移植#57快照白名单、不开放外部写入。需要先完成真实来源身份认证、严格字段级schema、文本DLP/拒绝策略、U08/凭证/私有数据拒绝、隔离Runner和私有持久化路径审查。
- 安全规则ID：RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001，已写入AGENTS和启动自检，并接入ci/xiaoyi_full_mode_preflight.py必需标记及测试。preflight通过只证明规则入口存在，不代表外部AI生产接入完成。

## 6. 预防与复查

1. 正常模式与ReplayContext的消费追踪必须分开测试；不得用回放回执证明正常模式有追溯。
2. 共享core.UnitBase变更必须显式验证U08字段/数据隔离。
3. 调度合同文字必须由真实完成谓词和缺来源回归测试共同证明。
4. 公开runtime-data中不得写入未经审查的自由文本或任意嵌套外部AI数据。
5. 历史研究数据必须保留UNKNOWN时间，不得用当前整理时间伪装PIT。
6. PR未合并前，PROGRESS只记录候选与精确CI状态；合并后再回读main、更新同一U01–U29主表并验证生产自然回执。
