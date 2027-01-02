# U13/U19 东财板块接口路径根因与最小修复

日期：2027-01-02
适用主仓：liyinghui0002/xiaoyi-astock

## 已核实的本仓路径

- U19 的板块快照调用 core.sector_fund_flow.eastmoney_sector_fund_flow_snapshot，最终进入 fetch_json；当前失败回执原文指向 https://push2.eastmoney.com/api/qt/clist/get。
- U13 的行业板块列表和个股行业归属也复用 core/sector_fund_flow.py 中的同一组 push2 入口，因此受同一路径问题影响。
- core.httputil.fetch 具备统一线程节流（MIN_INTERVAL=0.12）与重试；上述入口通过 fetch_json -> fetch -> _throttle 实际复用它。U13/U19 的板块快照调用本身设 retries=1，不是无限重试。
- U13 个股日级资金历史使用另一主机 push2his.eastmoney.com/api/qt/stock/fflow/daykline/get。第三方路由审计指出 push2his 没有 /webguest 路由，故本次不改该入口。

## 外部公开路由证据（线索，不替代本仓实时验证）

公开仓库 LuQTest/Big-A-chovy 的 docs/东财请求频率与限流.md（Blob 78b497e5f2fd8ce6dc1c614b00b13f6555926498）记录按“主机+路径”分组的实测：push2 的 /api/qt/clist、stock/get、trends2、fflow 曾返回 502，而同主机 /webguest/* 正常；其 tools/verify_em_webguest.py（Blob 61e1d59d522b937357b5b3f66ca15d86126e1879）分别探测标准路由与 /webguest 路由。该仓库特别区分 push2 与 push2his：不能把 /webguest 机械套到 push2his。

上述实测日期为2026-09，属于公开第三方环境证据；本仓当前 GitHub Runner 的实时端点可用性仍待单独只读探测。

## 本次最小改动

- push2 板块列表 clist/get 切换到 /webguest/api/qt/clist/get。
- push2 个股行业查询 stock/get 切换到 /webguest/api/qt/stock/get。
- push2his 日级资金历史保持原标准路径。
- 不改请求预算、节流间隔、重试次数、分页、字段、金额口径、PIT、评分、U13/U19调度或运行开关。

## 验收边界

单测只证明本仓 URL 组装路径正确，不证明 GitHub Runner 当前网络可达。只有后续经授权的一次只读探针返回有效业务数据，且自然运行回执显示快照成功/行业匹配成功，才可分别标记“当前端点可达”和“生产自然运行恢复”。不以 CI 绿灯替代真实供应商验收。
