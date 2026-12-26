# U13行业/概念资金源适配器：隔离研究边界｜2026-12-27

## 功能定位

- 独立采集Eastmoney行业/概念板块代码与日级资金分类估算；THS提供即时及3/5/10/20日当前排行快照。
- 仅供U13未来板块资金维度的研究与方向交叉观察；本PR不接入U13生产轮转、不写生产facts、不参与评分/排序/交易信号。
- Eastmoney订单规模分类估算不是可识别的真实主力账户资金；THS榜单是供应商当前滚动窗口快照，不等于历史逐日事实。

## 时间与PIT保护

- Eastmoney历史行只有trade_date，没有可靠source_available_at：source_available_at=null、source_time_quality=trade_date_only、availability_status=unknown。
- THS即时及多周期排行没有可验证data_date/source_available_at：data_date=null、date_basis=collection_date_unverified、pit_eligible=false。
- 所有历史as_of与供应商trade_date必须严格YYYY-MM-DD往返校验；缺失/非法total、total漂移、重复代码名称冲突、坏金额和非有限数fail-closed。
- Eastmoney板块列表按动态f62主力净额排序；分页过程中板块可能移动。total/去重检查能发现部分明显异常，但不能证明跨页全量快照稳定。每行明确标记pagination_order=dynamic_f62_main_net_flow、coverage_status=unverified_dynamic_rank_pagination；探针只比较前十样本，不声称全板块覆盖。
- 金额单位分别保留：Eastmoney CNY；THS原生CNY_100M并换算CNY，同时保留net_amount_native。两供应商定义不等价，不相加、不合并。

## 工作流与安全

- 真实供应商探针改为workflow_dispatch手动触发，不在push/PR/cron自动访问Eastmoney/THS，避免无意请求和供应商限流。
- 工作流只读权限contents:read；探针只打印JSON，不写facts、不改文件、不发通知。
- 本次不修改生产Cron、Secret、Runner权限、真实通知、评分权重/阈值、U08私有数据或交易行为。
- 真实Eastmoney接口曾在历史探针中返回HTTP 502；THS多周期快照曾可访问，但没有source_available_at。新PR只重测mock单元契约；真实API可用性、跨源方向一致性和全板块覆盖仍未验证。

## 验收来源

- 原PR #131 HEAD `5673417ff37a13b9e0a0a501b648f03305e87590` Run `52011289685` / Job `160814058203` SUCCESS，264 tests / OK，manifest 28 units、0 errors、19 warnings。
- 本次clean-main整合以当前main为父线，新增动态分页覆盖标记、total=0但含行的拒绝测试，并将探针改为手动触发；精确新PR HEAD CI待运行。
