# PR #96真实行情隔离烟测：入口必须实际执行（2026-12-25）

## 事实
PR #96旧HEAD `da6fef00b1658333d173d10e0e5450a8e045c758` 的Run `51799616210` / Job `160139532787`通过144 tests，但静态复核发现`ci/run_all_market_live_test.py::main`先读取`len(expected)`，后定义`expected`，实际workflow入口会UnboundLocalError。

## 根因
CI只导入脚本并运行辅助函数测试，没有实际调用main，因此模块导入成功掩盖了入口执行错误。

## 修复与规则
- 在main入口先定义公开单元集合，再输出数量和调用runner。
- 新增main入口回归：mock恢复和runner失败回执，确认程序进入明确错误返回，而不是UnboundLocalError。
- 关键脚本不能只测import/helper；必须覆盖main真实入口至少一条成功或失败路径。
- 对真实行情烟测保持mode=test、U08排除、生产库和正式shared outputs隔离；不因缺行情阻断独立单元执行。

## 状态
候选修复已写入PR #96分支；新HEAD精确CI待验证，PR仍Open/未合并。旧144 tests只证明旧HEAD的测试通过，不证明旧烟测入口可运行。

## 修复验证回执
修正后代码/测试HEAD `a2e7297349f9f190e1ab49d9778f5bad5e8ef065`：Run `51809717766` / Job `160171644021` SUCCESS，日志确认`Ran 145 tests` / `OK`，main入口失败分支回归通过。PR #96仍Open/未合并，且相对main落后2 commits；该CI不代表实际真实行情全单元烟测已执行。


## 2026-12-26补充：恢复目标必须绑定test pool
- live-test恢复runtime-data中的market_all只允许写`POOL_TEST`，不能因入口运行mode=test就默认写production shared_pool。
- restore函数默认POOL_TEST，调用入口显式传POOL_TEST；测试回读文件确认production shared_pool不存在/未修改。
- PR #96 HEAD `4b51059166373ddaf2275bddc7659c95722e7399` Run `51826372068` / Job `160224790716` SUCCESS，146 tests / OK。
- workflow schedule/permissions仍待Owner批准；当前PR旧基线，不合并。
