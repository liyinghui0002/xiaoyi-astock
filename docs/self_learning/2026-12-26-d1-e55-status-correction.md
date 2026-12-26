# 豆包MainAgent D1 / E-55状态纠偏（2026-12-26）

## 全盘核查结论
- 原Issue #74的D1表格仍写“main未闭合”，ERRORS.md的E-55也仍写候选/PENDING；这是旧状态未随后续合并接口同步，不是当前代码仍缺失。
- 当前main `core/httputil.py` 已将空JSON响应、JSON/Unicode/类型解析异常归一为FetchError，并保留有界Content-Type/长度/短摘要诊断。
- 当前main `core/sources.py` 对market page、boards、minute payload做顶层schema校验；`tests/test_fetch_json_isolation.py`覆盖8项坏响应/有效JSON/JSONP/schema/Content-Type边界。
- PR #78已合并，merge `57c056cda7832fe6fb3a9f54957cc0026d727194`；功能HEAD `3e75ccf90d8db7a9033fd8e1e96fe61716fa6824`。
- 精确CI：Run `51784810160` / Job `160092388989` SUCCESS；日志确认128 tests / OK，8项FetchJsonIsolationTests均执行通过。
- 当前main HEAD `60fad9ab91aa405b1891e1dc9e2535cefdc8caed`回读确认仍包含上述实现和测试。

## 状态分层
- D1解析隔离：main已合入，代码测试通过，可关闭该代码缺陷。
- 真实供应商长期可用性、生产网络覆盖、各provider异常分布：不由本次CI证明，作为独立运行观察，不得继续把D1代码缺陷标记为PENDING。
- PR #73旧候选/早期候选回执不得替代PR #78最终合并证据。

## 防复发
- 父工单和ERRORS记录每次变更后必须按当前main HEAD重新核对；旧“候选/PENDING”状态被合并回执取代时，追加精确merge/HEAD/Run/Job，不删除历史失败或旧阶段记录。
- 不重复实现已在main的FetchError与schema护栏；下一次如发现新的provider问题，应以具体source adapter/失败样本为新缺口。
