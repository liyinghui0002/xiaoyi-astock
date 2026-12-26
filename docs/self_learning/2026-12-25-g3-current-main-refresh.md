# 2026-12-25 G3事实血缘当前main追平记录

- 当前main基准：`9e456c458e20e2417fabc6244d5cd32302fb9c8e`。
- 新分支：`gpt/g3-fact-lineage-current-main-20261225`，从当前main新建。
- 移植旧PR #70的 `core/facts.py`、`core/unit.py`、四组回归测试和学习说明；`ci/run_group.py` 以P0 #76版本为基底，额外加入 `consumed_facts`、`error_type`、`error_frame` 回执字段，避免覆盖afterhours新鲜度验收。
- 事实身份使用逻辑 `fact_id` 与内容 `fact_version`；实际消费引用记录在单元回执；历史旧事实只在内存派生身份，不批量改写历史文件；回执仅含元数据，不含事实payload或私有状态。
- 继续保留ReplayContext as-of消费追踪；缺少消费引用是观测缺口，不是中央门禁。
- 旧#70历史HEAD `b742e4765e80972b07087ff1680cbc46c04ca4ab`，Run 51583339740 / Job 159430558816（60 tests）仅作来源证据；新分支等待精确HEAD CI。
- `docs/blueprint.md` 与U13/U14分支#78存在同文件修改，暂不覆盖；G3契约已由学习说明记录，待两支稳定后做一次合并更新。
- 不改策略、评分、GROUPS/SCHEDULE_MAP/cron、通知/Secret，不访问U08私有持仓；不声称生产血缘已闭环。
