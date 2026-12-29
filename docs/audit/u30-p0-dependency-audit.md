# U30 P0依赖与证据缺口审计

审计日期：2026-12-29  
业务仓：liyinghui0002/xiaoyi-astock  
审计基线main：58050c0057d214746545be3791c7c1f8eb4cddf6  
范围：只读代码/文档/PR/runtime-data核验；不代表U30生产实现或真实数据源验收。

## 一、已有任务与分支去重

- PR #305（U30跨板块轮动与事件驱动协作蓝图）仍为Draft/Open，head 0276e9864dd072f5b6a6df72bc77f36ec401e285，base 515dff2f153179302e43a0d0fc789938a40a4e56。
- 与当前main比较为5 commits ahead / 56 behind，状态diverged；只包含PROGRESS.md和docs/blueprint.md两个文件，没有U30业务代码。
- 因主线已经新增资金态度§42、公司全景协同§43、资金态度覆盖审计§44，PR #305原来的第四十二章发生章号冲突；不能整支合并或直接覆盖共享文档。
- 本原型从当前main新建独立分支，复用#305中仍有效的U30职责思想，不在陈旧分支上继续堆叠，也不关闭/删除#305。

## 二、主线能力核验

| 范围 | 当前可复用能力 | U30真实缺口 |
|---|---|---|
| U11 | 读取U14 boards_concept/boards_industry，计算板块热度代理并输出watch | 不重复热度评分；缺板块事件跨日时序研究 |
| U14 | 写入market_all、boards_concept、boards_industry等公共事实 | 板块事实是汇总快照，不含完整成分股 |
| U13 | 个股资金日历史与窗口聚合，带供应商、日期、单位和定义 | 每轮采集对象受限；不等于全市场个股资金覆盖 |
| U01/U02/U03 | 当前领涨、补涨替补、历史老龙头复活分别独立研究 | 缺少跨板块成员交集及同股多事件窗口响应的独立研究 |
| core.facts/core.pool | 公共事实和单元公开输出的只读引用通道 | 可复用，不新建总线或共享业务数据库 |
| U08 | 私有持仓状态 | U30完全禁止读取或导出 |

## 三、板块成员数据源缺口

- main的core/sector_fund_flow.py提供Eastmoney行业/概念板块榜单、板块资金历史和个股所属行业名称查询；没有返回完整板块成员列表的现成函数。
- U14的boards_industry/boards_concept来自Sina板块汇总接口，字段为板块代码/名称、涨跌幅、成交额、成分数量和领涨股等，不是成分股明细。
- 因此“成分数量”不能被误当作“已取得完整成分股名单”；只按板块概念名匹配个股也不构成成员交集。
- U14的Sina board_code本身是Sina market node，不是Eastmoney BK代码。初稿误将两者混用，代码审查时通过回读core/sources.py与U14调用链发现并撤回该实现，没有进入main。
- 当前core/sources.py已有market_count(node)与market_page(node=...)，以及简单board_members封装；本原型复用同一Sina node，新建core/sector_membership.py增强分页、前后总数、去重和字段完整性校验。
- 该适配器目前只有隔离mock测试设计；真实Sina成员接口稳定性、限流、返回字段和使用条款仍待独立实测，不能标为已验证数据源。

## 四、历史覆盖与PIT边界

- 本轮读取runtime-data分支公开事实目录；boards_industry与boards_concept当前可见日期为2026-12-28、2026-12-29。
- 只有两个交易日的板块汇总快照，不支持3/5/10/20交易日完整事件窗口，也不支持统计稳定的轮动先后。U30正常模式按market_all的as_of日期回读历史事实，并排除collected_at晚于as_of的回执；严格Replay仍受缺失source_available_at/source_timestamp约束，当前U14板块事实不能据此完成严格PIT回放。
- 当前Sina成员查询不提供历史有效区间和可信source_available_at；分页也不是原子快照，其输出只能表示当前成员快照，pit_eligible=false。
- 现有U14历史日K是个股行情事实，不等于历史板块成分股；不得用今天成员回填历史。
- U13资金事实仅作可选补充，必须逐条保留vendor、flow_definition、amount_unit、data_date和source_available_at，不把不同来源净额相加或表述为真实主力账户。

## 五、本原型变更边界

- 新增独立Sina成员查询适配器、U30研究函数/单元类、专项测试和细化蓝图。
- 不修改registry.py、PLANNED、ci/schedule_registry.py、ci/run_group.py、scheduled-run.yml、snapshot.py、PROGRESS.md或docs/blueprint.md。
- U30未注册、未进入任何运行组、未新增cron/workflow、未启用外部采集；类代码仅作为独立候选实现，尚不能通过CLI按unit_id调用。
- 不修改任何现有单元评分、阈值、推荐、资金态度、共享池schema、真实通知、交易或U08私有数据。

## 六、后续验收清单

1. 对U14相同的Sina行业/概念board node做真实只读探测，验证market_count与market_page一致性、完整页数、请求密度和连续多轮成员集合稳定性。
2. 证明供应商当前成员快照可以安全留存；若进入runtime-data，先审查公开持久化字段、权限与保留策略。
3. 持续采集成员快照并记录first_seen/last_seen/valid_from/valid_to；没有历史快照前不做历史成分回填。
4. 取得足够多交易日的板块事实后，再实现3/5/10/20交易日事件顺序和同股多窗口响应。
5. 复用U10/U11/U12公开公司关系证据，避免把概念成员关系误写成主营/订单关系。
6. 完成与U01/U02/U03原版本的独立对照，再讨论U30注册/手动test运行；生产运行组和调度另行授权。

状态：P0静态审查完成；P1隔离mock测试通过。PR #315代码HEAD 22b6233361b0278f96565df6e011470402988fd6对应Actions Run 52510298779，969 tests OK；治理manifest为29个已注册单元、0 errors、1 warning。该warning为既有SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW（7 * * * 1-5），本PR未改调度。真实Sina成员接口、历史PIT、U30注册和生产运行仍未验证/未执行。
