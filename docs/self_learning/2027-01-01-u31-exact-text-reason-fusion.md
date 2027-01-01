> 历史学习记录：本文描述的是类型化理由元数据接入前的阶段。后续PR #548增加可选reason_type/reason_id；精确文本去重仍不等于语义互补或冲突识别。当前状态以最新主线蓝图及PR #566为准。

# U31精确文本理由融合v1（2027-01-01）

## 设计原则
- 原始理由必须保留，不以归一化文本覆盖上游内容。
- 只识别保守的精确文本重复：Unicode NFKC、空白折叠、casefold；标点保留。
- 同单元多个票箱/重复理由不增加单元数；跨单元同文本只标记文本重复，不证明业务发现相同或来源同源。
- 只有正向理由与反对理由精确规范化匹配时，才报告精确文本对立；其他不匹配的反对理由保持语义UNKNOWN。
- 当前公开矩阵没有可信reason_type/reason_id/typed evidence link；语义互补、语义相似、非精确冲突、事实关联全部不推断。

## 实现
- `core/u31_reason_fusion.py`：纯函数、确定性排序、不修改输入。
- `ci/u31_recommendation_entry.py`：对每个标的添加`reason_fusion`，不改上游单元输出。
- `tests/test_u31_reason_fusion.py`：8项测试；入口集成测试验证两单元相同文本被识别但互补状态仍UNKNOWN。

## 失败修正
首次设计把“存在未匹配反对理由”写成`unclassified_opposition_present`，可能让调用者误读成已判定冲突。复核后改为`opposing_reason_state=unmatched_reason_not_classified`及`semantic_conflict_state=unknown_not_inferred`，避免过度宣称。

## 验收
- 精确代码/测试HEAD：`710503548af7a86f5da32974a75412d7ae353e0b`。
- U28 Run`53103061710` / Job`164440125032` SUCCESS，3198 tests OK。
- Freshness因base落后main 3个运行锁快照提交失败；head与PR事件base匹配、head_behind_base=0。未改锁、未force-push。
- PR #547仍Draft/Open；未合并、未生产启用。
