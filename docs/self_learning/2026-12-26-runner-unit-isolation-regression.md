# Runner单元级失败隔离回归案例｜2026-12-26

## 目标
确保一个单元的数据不足、构造异常、关闭异常或未注册，不会阻断同组后续单元。

## 复核结论
- main已有 `ci.run_group.run_units()` 逐单元异常隔离实现。
- 闭市mode=test放行、28单元静态缺数据矩阵及实时行情test隔离烟测入口属于其他任务，不在本案例重复实现。
- 本案例只补充运行契约的专项回归，不改变Runner产品代码。

## 测试
`tests/test_run_group_unit_isolation.py`覆盖：
1. insufficient_data作为本单元结果，后续单元继续；
2. 构造异常记为本单元failed，后续单元继续；
3. close异常只影响本单元最终状态，后续单元继续；
4. 未注册单元记为not_implemented，后续单元继续。

## 失败经验
旧候选首轮测试误把run成功后close失败期待为cleanup_error_type；现有契约将最终状态改为failed并将异常写入error_type。修正测试断言，不改变产品行为。

## 验证
当前main刷新分支的精确HEAD CI待回执。旧PR #99的145 tests成功仅作历史证据，不替代本轮验证。
