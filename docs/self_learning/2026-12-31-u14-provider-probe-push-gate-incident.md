# U14 BaoStock push-triggered在线探测门禁事件（2026-12-31）

- **规则**：既有`U14_INDEX_PROVIDER_RIGHTS_GATE_001`要求具体endpoint、用途、频率、存储与展示范围的书面数据权利未核实前，不运行在线探针、不重复采集、不写生产facts/runtime-data、不接入生产collector。
- **实际运行**：完整分支Actions历史发现Run `52728826361` / Job `163192859040`，event=`push`，branch=`research/u14-baostock-index-kline-probe-20261230-r5`，head=`af0aaee8d4158fbc1f4e7856a6e155d142730d8a`，2026-12-30 18:15 +08。该运行不是本轮触发；本轮未重跑。
- **触发根因**：`.github/workflows/u14-baostock-index-kline-probe.yml`把在线脚本放在push触发的job中，并用`if: github.event_name == 'push' || inputs.confirm_provider_access == true`放行push，绕过了手动确认输入；这是调用入口缺陷，不是测试误报。
- **真实请求结果**：BaoStock 0.9.4登录成功，查询五指数历史日K并退出；上证/深证/创业板各60条有效唯一日K（2026-10-08至2026-12-30），科创50返回0行，北证50失败；整体`FAIL_OR_PARTIAL_FIVE_INDEX_COVERAGE`。
- **数据与权限边界**：日志明确`raw_data_persisted=false`、`production_integration=false`、`rights=underlying_market_data_license_not_verified`、`source_available_at=not_provided_by_this_probe`、`knowledge_mode=public_history_reconstruction_only`。因此只能证明发生过在线请求和部分技术样本返回；不能证明授权、源端发布时间、严格PIT或生产可用。没有原始行情持久化证据。
- **修复方向**：push/PR只运行离线单测；在线网络步骤必须独立、默认不触发，仅在独立`workflow_dispatch`且`confirm_provider_access=true`时才允许进入；该输入仍不能替代书面权利核验。对所有U14五指数历史K线探针工作流增加静态回归，防止push/PR/schedule/workflow_run自动触发。
- **调用入口接线**：更新AGENTS与启动自检中的既有U14 rights gate；将明确触发边界加入`ci/xiaoyi_full_mode_preflight.py`必需标记；新增`tests/test_u14_provider_probe_workflow_gate.py`并接入`.github/workflows/test-pre-layout.yml`。真实PR #426仍保持Draft并已收到修复意见；未修改其分支、未触发probe。
- **安全边界**：本轮不请求BaoStock、不dispatch、不rerun、不push PR #426分支、不写生产facts/runtime-data、不更改U14 collector/cron/Secret/Runner/通知/评分。


## 2027-01-01 follow-up：扩大U14在线探针门禁清单

- Main工作流清单发现Qlib archive和QTrade年度分片两个外部下载工作流，原来只允许push到gpt/pre-layout-radar-u28-20261223；该远端分支当前不存在，因此它们是休眠潜在入口，不记录为当前可触发运行。
- PR #426的BaoStock工作流分支仍存在，且仍有push绕过，属于当前实际待修复入口。
- 原测试只扫描u14-*-index-kline-probe.yml，main匹配0个文件，存在空集合通过。现在要求三个已知U14外部探针工作流全部存在并通过门禁，增加pull_request_target/repository_dispatch/workflow_call触发拒绝测试。
- 所有三个工作流改为仅workflow_dispatch，confirm_provider_access必填且默认false；这只是触发门禁，不代表数据权利已核实。没有运行任何外部请求。
