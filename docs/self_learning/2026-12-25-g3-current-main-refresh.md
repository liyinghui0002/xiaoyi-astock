# 2026-12-25 G3事实血缘当前main追平记录

- 当前main基准：`9e456c458e20e2417fabc6244d5cd32302fb9c8e`。
- 新分支：`gpt/g3-fact-lineage-current-main-20261225`，从当前main新建。
- 移植旧PR #70的 `core/facts.py`、`core/unit.py`、四组回归测试和学习说明；`ci/run_group.py` 以P0 #76版本为基底，额外加入 `consumed_facts`、`error_type`、`error_frame` 回执字段，避免覆盖afterhours新鲜度验收。
- 事实身份使用逻辑 `fact_id` 与内容 `fact_version`；实际消费引用记录在单元回执；历史旧事实只在内存派生身份，不批量改写历史文件；回执仅含元数据，不含事实payload或私有状态。
- 继续保留ReplayContext as-of消费追踪；缺少消费引用是观测缺口，不是中央门禁。
- 旧#70历史HEAD `b742e4765e80972b07087ff1680cbc46c04ca4ab`，Run 51583339740 / Job 159430558816（60 tests）仅作来源证据；新分支等待精确HEAD CI。
- `docs/blueprint.md` 与U13/U14分支#78存在同文件修改，暂不覆盖；G3契约已由学习说明记录，待两支稳定后做一次合并更新。
- 不改策略、评分、GROUPS/SCHEDULE_MAP/cron、通知/Secret，不访问U08私有持仓；不声称生产血缘已闭环。


## 2026-12-26｜G3/G4观测元数据规范化与计数/分页边界补强

- time-only源时间统一规范化为time_only，与core.facts写入回执的事实引用格式保持一致，避免同一事实在生产者/治理观察层呈现不同标记。
- facts_written_count、events_written、outputs_published及其聚合输入拒绝负计数；负数、布尔值或非法值降为UNKNOWN，不进入总计，防止损坏回执污染治理计数。
- 周度PR API继续匿名只读、最多3页、每页100条、5秒超时；新增回归确认第3页仍满页时status=partial且停止翻页，并确认当一页最旧updated_at早于观察窗口时立即停止后续请求。
- 这些是只读治理观测层数据质量增强，不改变单元执行、评分、策略、交易、通知或门禁；API失败仍UNKNOWN/partial且continue-on-error。
- 新增回归需在公共Runner精确SHA全量测试后才标记沙箱通过；生产周度schedule/真实GitHub API自然回执仍待观察，不阻断闭市期间继续迭代。



## D7父线刷新后精确验证触发记录｜2026-12-27
- 已将#139最新父HEAD `55f82ca10a7bba61d24ce060568e97fe4904d511`纳入本分支第二父；本PR独有差异仍限治理摘要代码、workflow契约与对应测试/学习文档。
- `test-pre-layout.yml`的pull_request目标包含#139父分支，且paths覆盖`ci/governance_summary.py`与`tests/test_governance_summary.py`；通过本分支文档同步触发该PR沙箱检查，不切换base、不触发生产schedule。
- #139父线严格ISO事实回执修复已在其自身精确HEAD通过296项测试；本PR仍需独立验证治理层对新字段的组合消费，不继承父线测试结论。



## E-153 parent refresh exact-head receipt｜2026-12-27
- Parent #139 HEAD `55f82ca10a7bba61d24ce060568e97fe4904d511` is included as the second parent; PR #123 base remains the #139 branch at that exact SHA. Compare #139→#123 ahead26/behind0.
- Code/test HEAD `49176f4806c9d1562f13ef8afe731a7c2f23e30c`; governance summary blob `ba2a4e5e60b886f8b1fc239153ff11179caafccd`; test blob `9e5210c1c0546809b8efda8c8caea301f750c820`.
- Push Run `52014052611` / Job `160822859819` SUCCESS; full workflow test suite **317 tests / OK**; manifest 28 units, 0 errors, 19 warnings. Logs explicitly show the weekly merge-window, 3-page cap, and stop-on-old-page tests passing.
- Parent fact timestamp strictness is included in this combined tree; the parent’s separate 296-test result is not used as a substitute for this branch’s own 317-test run.
- PR remains Open/unmerged; G3/G4 is read-only and continue-on-error. Production weekly schedule, live GitHub API observation, and post-merge artifact receipt remain unverified. No schedule expression, Secret, notification, U08 or strategy change.



### Latest parent refresh｜2026-12-27
- Parent chain has advanced: #125 current mainline refresh HEAD `b42d89b77e97c4d1d6863131764d4c7686ecd014` → #139 refreshed HEAD `beb8b76fbf678ea2a021d064ad8ce10200009c28`.
- This branch is being refreshed onto #139 `beb8b76fbf678ea2a021d064ad8ce10200009c28`; the previous 317-test run belongs to parent `55f82ca10a7bba61d24ce060568e97fe4904d511` and is historical only.
- Governance summary remains read-only; weekly PR API remains bounded and continue-on-error. No schedule expression, Secret, notification or U08 change.
