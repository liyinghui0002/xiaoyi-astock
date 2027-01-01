# U14指数日线基准缺口与来源准入阻塞（2027-01-01）

## 事实

runtime-data分支当前HEAD为`8e3b9ddb54940695aa8e3f4463091c66cd259f12`。U26最新143条案例中：
- 78个不同标的；
- 121条3日结果原因为`missing_u14_history_fact`；
- 13条为`pick_date_not_in_fact_window`；
- 9条为`insufficient_future_trading_days`；
- 143/143条带`index_benchmark_missing`。

主仓U14的`_collect_history()`只对股票市场Universe、配置优先标的和轮转批次采集日线；`INDEX_SYMBOLS`用于指数行情快照，不代表指数日K线事实。主仓已有`core/index_kline_normalize.py`，它是离线纯归一化器，不负责抓取、持久化、来源权利或PIT认证。

## 来源准入边界

PR #522最新审查回执（2026-12-31 20:32:58Z）明确：
- 现有研究分支中的Sina/Tencent指数K线provider探测不得直接移植；
- PR #518的rights gate仍未合并，供应商授权/使用权限尚未验证；
- 未完成单独来源权利审查和明确授权前，不得发起provider请求、source probe或workflow dispatch；
- U14的基准事实必须保持UNKNOWN；指数报价快照不得伪装成日线K线。

## 本轮纠偏

本分支曾尝试添加默认Sina上证指数日线采集，但在回读PR #522最新权利审查后确认该实现越过了未完成的来源准入前提。**已将U14生产源文件和测试文件恢复为main原样**；本PR不再包含采集器或provider请求代码，仅保留本记录。没有执行真实provider请求、source probe、workflow dispatch或runtime-data写入，也没有任何生产运行。

## 后续合规路线

1. 保留现有`core/index_kline_normalize.py`作为唯一离线归一化器，不另建重复normalizer。
2. 等待PR #518来源权利门禁和Owner授权证据；未授权前维持UNKNOWN。
3. 来源合规后再设计最小U14事实写入：准确fact_id/version/data_date/source/collected_at/time_evidence/knowledge_mode/PIT状态；历史回补必须保持`public_history_reconstruction`、`pit_eligible=false`。
4. 先离线测试和隔离mode=test回读，再做精确HEAD CI；生产自然运行与U26后续消费分别验收。
5. U26的短周期学习候选可以继续开发，但在股票历史和指数基准事实不足时，不得把缺失当作零或将样本晋升为成熟。

## 状态

- U14基准采集：BLOCKED，等待来源权利审查和明确授权。
- 现有离线归一化器：已存在，可复用。
- 本轮采集代码：已撤回，未合并、未运行。
- 当前PR：仅记录根因与安全边界，Draft/Open。
