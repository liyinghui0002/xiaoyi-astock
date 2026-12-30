# 部署与运行中转说明（v2.1.2 起）

> 定位：GitHub Actions 是**外部闹钟 + 运行状态中转**，不是中央调度器/中央门禁。
> 单元独立性契约不变：每个单元自带单实例锁、时段校验、异常隔离、独立回执与自检。

## 一、为什么之前"不会自动启动"（E-17）

v2 仓库只有代码与文档，**没有任何部署调度层**（无 `.github/workflows/`、无 cron）。
"无中央调度器"是系统内部架构原则（单元互不制约），但外部仍需要一个启动器。
缺了启动器，自动运行和手动触发入口都不存在。本目录与工作流即补上这一层。

## 二、调度表（北京时间；cron 用 UTC）

| 北京时间 | 分组 | 单元 |
|---|---|---|
| 周六/周日 08:00 | global_collect | U15 外部市场快照（独立于A股交易日） |
| 交易日 08:40 | premarket | u15 外盘回顾、u16 预热、U27 盘前早报 |
| 交易日 09:20 | auction | u14 行情、u17 竞价（内置 9:15–9:30 窗口） |
| 交易日 09:35/10:05/10:35/11:05/11:35/13:05/13:35/14:05 | intraday | u14、u01、u02、u06、u09、u11、u13、u18、u19、u20 |
| 交易日 10:15 | daily | u03、u04、u05、u07、u10 |
| 交易日 14:35 | close | u14、u13、u21 尾盘观察、U27 尾盘观察推送 |
| 交易日每小时 :07/:27/:47 | watchdog | GitHub schedule按当日回执补跑缺失组（E-24/E-54兜底；无缺失则秒退） |
| 交易日 8:20/8:30/8:50…16:50（每小时 3 次，共 27 slots/日） | 外部兜底（小艺Work cron） | dispatch watchdog（独立于 GitHub schedule 通道，E-163） |
| 交易日 15:10 | afterhours | u14、u13、u22 归档、u23 日复盘、u26 学习、U27 收盘复盘推送 |
| 交易日 15:45 | watchdog | 独立复核并补跑未完成afterhours（过报告窗口后只补归档，不补发过期报告） |
| 周五 15:40 | weekly | u12 风险档案、u24 周评估 |
| 每月 1 日 15:50 | monthly | u25 月度复盘 |

- 交易日/时段事实统一由 `core.clock.market_context()` 提供，底层读取 `core/calendar.py` 的年度日历与临时覆盖；未知日历不伪造开市。周末U15的global_collect只采集外部市场快照，不依赖A股开市。
- **watchdog 兜底（E-24/E-54）**：工作日 cron `7,27,47 * * * 1-5`（每小时 07/27/47 分，北京时间）触发 watchdog 分组，`ci/run_group.catchup_plan` 按"当日已跑回执"补跑该跑未跑的组（盘中组 75 分钟节流；竞价组出窗不补）。当日回执随 runtime-data 中转（ci/snapshot.py）。手动补跑：Run workflow 选 group=watchdog。
- GitHub 定时在高峰期可能延迟 5–30 分钟甚至丢弃个别触发：竞价组若延迟出窗，u17 会按设计 skipped，属预期行为。
- **14:35独立cron**：UTC `35 6 * * 1-5` 单独映射 `close`；盘中09:35/10:35/11:35/13:35使用 `35 1,2,3,5 * * 1-5` 映射 `intraday`。旧合并表达式仅保留兼容解析。
- GitHub watchdog的08:47/14:47/15:27与独立Work cron的08:50/14:50/15:20是不同触发源；14:35案例本次由14:50 `workflow_dispatch` 补跑，不能标记为GitHub schedule。15:45 watchdog超出closing_report窗口后只补归档，不补发过期报告。
- **新增 cron 必须同步登记 `ci/run_group.py` 的 `SCHEDULE_MAP`**，否则该次触发会报错退出（防呆）。
- 仓库 60 天无提交 GitHub 会自动停用 schedule；本系统每交易日自动提交报告/快照，正常不会触发。

## 三、运行状态中转（runtime-data 分支）

- 每次运行：`ci/snapshot.py restore` 取回上次状态 → 分组运行 → `ci/snapshot.py save` 回传。
- 分支永远是**单个根提交**（force 更新），历史不膨胀；追加式历史保存在文件内部
  （各单元 state.sqlite 事件表、outputs/events.jsonl）。
- 中转内容：各单元 `state.sqlite`/`config.json`、共享池 `outputs/` 全量、
  `facts/` 每 kind/date 最新 4 份快照（gzip，保留 7 天）、
  多 AI 共享池推荐 `data/multi_ai_pool/recommendations.jsonl`（仅结构化白名单字段，**不含 reason/extra 自由文本**；拒绝 U08，阶段5 第4项）。
- **永不中转**：`u08_position_t`（用户持仓私有，且该单元永不在公共 Runner 运行）、
  测试库/测试池、日志、锁文件。
- 新报告（reports/*.md）自动提交回 main，供用户直接阅读。
- 并发保护：workflow 级 concurrency 串行 + 单元级 flock 双保险。

## 四、手动触发

GitHub 网页 → Actions → xiaoyi-scheduled-run → Run workflow：
选分组（all=全部）、模式（normal/test）。normal为生产模式，受交易日/单元时段保护；test使用隔离测试库/测试池，在闭市/周末/节假日也可运行，不需要force。
- workflow_dispatch选择mode=test时，跳过runtime-data生产状态restore/save与reports提交；测试回执仍可作为Actions Artifact留存。
- --force仅允许mode=test，用于隔离测试时忽略单元时段限制；normal + --force会在创建目录/数据库/锁之前被拒绝。生产诊断例外须单独Owner批准，不使用普通force开关。
命令行：`gh workflow run scheduled-run.yml -f group=afterhours -f mode=normal`。

## 五、已知边界

1. 公共仓库：一切入仓内容均为公共信息；持仓、凭证绝不入仓（README 红线）。
2. facts 中转只保留每日最新 4 份快照：盘中早期快照的逐份回放能力受限，
   完整归档依赖 u22 的当日归档索引；如需全量逐份留存，改 `FACT_KEEP_PER_DAY`。
3. Runner 出口 IP 访问行情源偶发限流：单元自带重试/降级/coverage 标注，失败局部隔离。
4. 本仓库为纯规则引擎（零第三方依赖、无 LLM 调用）；零积分模型池接入属
   ai-cloud-workstation 主仓的编排层工作，不在本工作流内。


## 六、与全系统公共控制/执行架构的关系（避免误判）

- 本文描述的是 `xiaoyi-astock` 自身的 GitHub Actions 调度和 `runtime-data` 状态中转；不能仅凭本仓库公开或拥有 Actions，就认定它是整个多仓库体系的全局公共控制仓。
- 对每个跨仓库任务，必须查看实际 workflow 文件、触发来源、Runner 类型、源码检出 ref/SHA 和结果写回位置，分别确认控制位置与执行位置。
- 私仓额度受限时，按当时实际额度优先选择经核实可用且获授权的执行路径；额度恢复或权限变化后重新评估。此安排不构成永久禁止私仓执行。
- 本次仅增加U15周末外部快照分组/cron，以及独立交易所公告监测workflow；不改变 `runtime-data` 中转、U08隔离、交易策略和其他单元周期。公告监测不接管交易日历、不设置中央启动门禁。需要进行跨仓库操作前，先读 `docs/cross-repository-architecture.md`。


## 七、独立交易所公告监测
- `.github/workflows/market-calendar-watch.yml` 每30分钟尝试读取上交所、深交所、北交所公开公告入口，记录新增休市/停市/交易时间公告候选。
- 监测工作流独立运行，不依赖A股交易日，不修改交易单元调度，也不阻断任何业务单元。
- 新公告先进入 `data/calendar/announcement_watch.json`，状态为 `pending_review`；不自动改变交易日历/override，不发送外部通知。核验后再由维护者更新正式日历或临时覆盖。
- GitHub Actions schedule属于尽力触发，可能延迟或丢失；该监测是近实时轮询，不承诺绝对实时。任一交易所页面暂时不可用时，其余来源继续检查并在日志记录失败。


## 九、CI回执保留窗口的日历口径

- 保留最近14个A股交易日及其间周末/节假日的normal-mode CI回执；逐日调用calendar.status()并尊重临时override。
- 任一日期日历状态unknown、年度文件缺失或工作日闭市未被workday_closed/override解释时，回退30个自然日，避免基于不完整日历删除证据。
- test/replay、symlink、越界路径及U08私有目录不进入runtime-data。

## 十、G1/G2治理观测运行边界

- scheduled-run在单元组运行后生成read-only治理摘要；摘要和artifact步骤均continue-on-error，不影响独立单元执行或runtime-data回传。
- 摘要聚合runtime-data最近14个A股交易日的回执；当日watchdog仍只用当天回执判定，历史成功不冒充当日完成。
- runtime-data只存净化回执；Actions artifact只上传governance-observation.json，不上传原始ci_*.json。
- manifest一致性审计只报告差异，不自动改注册表、调度、单元参数或业务结论。

## 十一、调度覆盖只读审计（SCHEDULE_COVERAGE_AUDIT_001）

- 工作流：`.github/workflows/schedule-coverage-audit.yml`，main push 精确路径触发；只读拉取 runtime-data 的 `data/logs` 并上传 `schedule-coverage-audit.json/.md` artifact。
- 入口：`python3 ci/schedule_coverage_audit.py --logs-dir <runtime-data/data/logs> [--date YYYY-MM-DD] [--json]`。
- 预期分组来自 `ci/schedule_registry.py` + `core/calendar.py`；输出 `ok/incomplete/missing/duplicates/unexpected/schedule_missed`。
- 该审计是只读观测，不调用 GitHub API、不写 runtime-data、不阻断单元、不改 Cron/Secret/Runner 权限/通知/策略阈值/U08。

## 十二、外部兜底触发器（E-163，2026-12-28 已授权建立）

- **背景**：2026-12-26 起 GitHub Actions schedule 事件整仓断崖丢失（E-163），watchdog 兜底 cron 同走 schedule 通道无法免疫。
- **实现**：经 Owner 单独授权，在小艺Work侧建立交易时段定时任务（`20,30,50 8-16 * * 1-5` Asia/Shanghai，PR #299 起 27 slots/日；spec 见 `ci/external_watchdog_health.py` EXPECTED_SLOTS_PER_WORKING_DAY），调用 GitHub API `workflow_dispatch`（`scheduled-run.yml`，group=watchdog，mode=normal），独立于 GitHub schedule 通道兜底补跑。
- **凭证**：GitHub PAT 仅存于小艺Work本地受保护文件，不写入仓库、日志或提交。
- **边界**：watchdog 自身幂等（按当日回执补跑，无缺失则秒退）；外部触发器不改生产 cron、Secret、Runner 权限、策略阈值或 U08。真实通知发送另需渠道 Secret。
- **⚠ 实例迁移风险（2026-12-28 实证）**：本触发器寄居于小艺Work实例（cron job + 本地脚本 + 本地 PAT 文件），**实例重建/迁移后不会自动随迁**。任何实例重建后必须执行核对清单：① cron job 存在（名称 `xiaoyi-astock-external-watchdog-dispatch`，表达式以 `ci/external_watchdog_health.py` 的 EXPECTED_SLOTS/SLOT_HOURS 为准，当前 `20,30,50 8-16 * * 1-5` Asia/Shanghai）；② `~/bin/xiaoyi_watchdog_dispatch.sh` 存在且可执行；③ `~/bin/.gh_pat_dispatch` 存在（600）；④ 交易时段手动验证 dispatch_http=204；⑤ 观察下一自然 tick 双回执（本地 dispatch.log + GitHub Run）。当日实证：11:50/12:20 tick 因此丢失，12:27 重建后 12:50 tick 恢复（Run `52227031403`）。2026-12-29 三次复现：12:20–14:30 共 8 tick 丢失，14:40 重建后 14:50 自然 tick 恢复（Run `52467606276`）。详见 `docs/self_learning/2026-12-28-instance-migration-fallback-recovery-and-gap-update.md` 与 `docs/self_learning/2026-12-29-e163-third-migration-recovery.md`。
- **验证**：手动执行 dispatch 返回 HTTP 204；自然时点 10:50 触发成功（Run `52212376878` SUCCESS）。
- **健康度只读审计（P4 阶段2 第8条，2026-12-28 新增）**：`python3 ci/external_watchdog_health.py [--days N] [--no-github]`——对齐本地 `~/bin/dispatch.log`（cron 每次触发的 HTTP 回执）与 GitHub `scheduled-run.yml` 的 workflow_dispatch runs，按北京日报告：预期槽位（工作日 8:20–15:50 每 30 分钟共 16 次）、实际触发/成功/失败、窗口外触发、GitHub run 结论、健康度标签（`healthy`/`partial_observation`/`degraded`/`runs_missing`/…）。只读审计不写 runtime、不改 cron/Secret/阈值，为阶段0第2条“2 天后评估降频”提供数据。

## 十三、U27 通知入口（2026-12-28 已开启）

- **开关**：仓库 vars `U27_NOTIFICATIONS_ENABLED=true`、`U27_NOTIFICATIONS_APPROVED=true`；scheduled-run.yml 的“分组运行单元”与“处理U27通知outbox”两个步骤均传入（E-164 修复）。
- **渠道**：PushPlus → QQ SMTP → WeChat Official，任一 accepted 即停止（`816c69e4` 起 PushPlus 优先；2026-12-28 凌晨三封通知为旧顺序时代的发送事实）。secrets：`SMTPHOST/SMTPPORT/SMTPUSER/SMTPPASS/MAILTO/PUSHPLUSTOKEN`。
- **入口**：`ci/process_notifications.py --confirm-external-delivery`（workflow 内自动执行，仅市场通知窗口内发送）。
- **验证**：Run `52213343253` → outbox queued → processed=1 / accepted=1 / channel=qq_email；outbox 回执 `final_status=accepted`。
- **边界**：凭证不入仓；未改阈值/U08。

## 十四、接口入口清单（唯一权威源，P4 阶段2 第9条）

> 本表是全系统接口入口的**唯一权威源**：README / blueprint / PROGRESS 均指向此处，不另行维护副本（避免多文档漂移）。变更入口时只改本表，并在 PR 中同步受影响的调用方。

| 入口 | 路径 / 方式 | 说明 |
|---|---|---|
| 定时调度 | `.github/workflows/scheduled-run.yml`（schedule） | 各时段分组，见本文调度表（第二节） |
| 手动触发 | workflow_dispatch（group / mode） | 网页 Actions 或 `gh workflow run scheduled-run.yml -f group=... -f mode=normal` |
| 外部兑底 | 小艺Work cron `20,30,50 8-16 * * 1-5`（Asia/Shanghai）→ `~/bin/xiaoyi_watchdog_dispatch.sh` → dispatch watchdog | 独立于 GitHub schedule 通道（E-163；实例迁移核对清单见第十二节） |
| 通知入口 | U27 outbox → `ci/process_notifications.py --confirm-external-delivery` | vars 双开关 + 6 项 secrets；普通消息市场窗口、类型化报告窗口（第十三/十五节） |
| 状态中转 | `runtime-data` 分支（`ci/snapshot.py restore/save`） | 每轮 restore→run→save（第三节） |
| 审计入口（只读） | `ci/schedule_coverage_audit.py`、`ci/validate_error_fingerprint_map.py`、`ci/external_watchdog_health.py`、`ci/unit_fact_dependency_audit.py`、`ci/unit_consensus_audit.py`、`ci/multi_ai_compare_audit.py`、`ci/branch_parity_audit.py`、`ci/unit_health_dashboard.py`、`ci/multi_ai_pool_export.py`、`ci/multi_ai_daily_feedback.py`、`ci/multi_ai_seat_identity.py`、`ci/notification_outbox_audit.py`、`ci/schedule_gap_now.py`、`ci/fund_attitude_coverage_audit.py`、`ci/sector_flow_diagnostics.py`、`ci/fund_attitude_promotion_readiness.py`、`ci/fund_attitude_promotion_impact.py`、`ci/fund_attitude_promotion_evidence.py`、freshness workflow | 调度覆盖 / 错误指纹 / 兑底健康度 / 单元-事实依赖矩阵（含 optional_facts）/ 跨单元共识度 / 多 AI 推荐对比 / 分支-主干一致性 / 单元产出健康度看板（状态分布+事实新鲜度+声明漂移）/ 多 AI 共享池云仓只读导出 / U27 通知 outbox 回执概览 / 调度“应跑未跑”实时只读观察 / 资金态度证据覆盖缺口只读观测（FUND_ATTITUDE_004，五态分布+insufficient 比率+板块呼应率+U13 事实覆盖，默认不写盘；FUND_ATTITUDE_005 对齐后可从 U13 回执 coverage 的 `fund_flow_priority_targets`/`fund_flow_priority_covered`/`fund_flow_priority_fetched_this_run` 三个标量键观测覆盖接通效果，非新入口）；板块快照失败分类只读诊断（SECTOR_FLOW_DIAG_001，G2：分类分布+两类失败分离+bounded 诊断状态，默认不写盘、`--probe` 才做一次真实只读探测）；U19_REPLAY_PIT_001 回放零实时请求可从 U19 回执 coverage 的 `minute_live_requests` 观测（回放恒 0、非新入口）；§42.5 呼应升格就绪度只读观测（FUND_ATTITUDE_PROMOTION_READINESS_001，段 59-A：以 `fund_flow_priority_targets`/`sector_flow_failure_category`/`minute_live_requests` 三个上线后 coverage 标量键作版本标记，判定上线后自然 schedule 回执并按有序先决条件输出 bounded `readiness.status`，最高仅 `eligible_for_owner_review`，`owner_decision_required` 恒 True、`promotion_approved` 恒 False、`non_gate` 恒 True，默认不写盘，不产生回执、不触发调度）；§42.5 呼应升格影响上界只读观测（FUND_ATTITUDE_PROMOTION_IMPACT_001，段 59-C：以 U19 `sector_alignment_annotated` 为升格后可能受影响复核条数上界，有序 `blocking_reasons` + bounded `impact.status`，直接复用 59-A `readiness_status` 作 `readiness_cross_check`，`--assume-aligned` 为 SIMULATION_ONLY 情景推演；`score_delta_table_defined` 恒 False、`score_formula_unchanged` 恒 True、`promotion_approved` 恒 False，不臆造分值表、不改评分公式，默认不写盘）；§42.5 升格证据链一致性收口（FUND_ATTITUDE_PROMOTION_EVIDENCE_001，段 59-D：单一只读入口内嵌完整 59-A/59-C 报告，复用 `build_readiness_report`/`build_impact_report` 唯一语义源，输出 bounded `chain_status` 与 `inconsistencies` 矛盾码集，显式拦截"影响可估计但审阅被阻塞"等脱节态；`decision_ready` 仅在无矛盾 + `eligible_for_owner_review` + `impact_estimable` + 上界 > 0 时为真，`owner_decision_card` 恒 `owner_decision_required=True`/`promotion_approved=False`/`score_delta_table_defined=False`/`non_gate=True`；不改已上线 59-A/59-C 输出契约，合成回执演练为 SIMULATION_ONLY，默认不写盘、不产生回执、不触发调度）；**段 59-E 增量扩展同一入口**（FUND_ATTITUDE_PROMOTION_MARKER_ROBUSTNESS_001：新增 `marker_absence` 标记缺失形态归因，bounded `pre_merge_shape`/`degraded_or_skipped_shape`/`ambiguous`/`markers_present` 与 `consistency.evidence_caveats`，显式暴露"上线后早退回执被 59-A 误判为合入前历史回执"的假阴性；不改 59-A/59-C 输出契约、不新增 coverage 键、不依赖时钟或 GitHub API、非门禁、非批准；守卫 `tests/test_fund_attitude_marker_robustness.py`）；**新增只读入口** `ci/sector_flow_provider_matrix.py`（FUND_ATTITUDE_SECTOR_PROVIDER_MATRIX_001，段 59-F：板块资金流备用源能力矩阵与替代性评估——5 源 × 5 能力静态事实矩阵、bounded `assessment.status`（`no_drop_in_replacement`/`eligible_with_mapping`/`unknown`）+ `SUBSTITUTION_REASONS` 原因码（`incumbent`/`contract_incompatible`/`taxonomy_mismatch`/`optional_dependency`/`no_endpoint`/`retired_endpoint`/`requires_authorization`/`eligible_with_mapping`）；以真实 `core.fund_attitude.build_sector_net_map` 做 SIMULATION_ONLY 契约演练，实证 THS 原生 `net_amount` 行得 0 条、归一到 `main_net_cny` 得 1 条，但 THS taxonomy 与 U19 东财个股行业归属不同口径，默认结论 `no_drop_in_replacement`；`--assume-mapping-verified` 仅为内存情景假设（SIMULATION_ONLY），决策卡恒 `owner_decision_required=True`/`backup_provider_enabled=False`/`taxonomy_mapping_defined=False`/`promotion_approved=False`/`non_gate=True`；零网络请求、无 `--probe`、默认 stdout 不写盘、显式 `--output` 才写，守卫 `tests/test_sector_flow_provider_matrix.py`）；**新增只读入口** `ci/sector_flow_taxonomy_validation.py`（FUND_ATTITUDE_SECTOR_TAXONOMY_MAPPING_001，段 59-G：THS 归一化 + taxonomy 显式映射验证 + U19 成对依赖绑定门禁；`--mapping-file` 只接受显式提供的映射、`validate_mapping` 去重查冲突、`verify_taxonomy_mapping` 用两侧真实板块名算覆盖度、`resolve_paired_sector_context` 阻断"只换快照源"的静默全 miss；以真实 `classify_sector_flow_alignment` 做 SIMULATION_ONLY 演练，实证归一后仍 `sector_flow_unknown`、显式映射后 `sector_flow_resonant`；bounded `assessment.status` / `MAPPING_VERDICTS` / `PAIRING_STATUSES`，`equivalence_to_eastmoney` 恒 False、保留 vendor/flow_definition/pit_eligible/quality；零网络、无 `--probe`、默认不写盘，决策卡恒 `backup_provider_enabled=False`/`promotion_approved=False`/`non_gate=True`，守卫 `tests/test_sector_flow_taxonomy_mapping.py`）；**段 59-H 扩展同一入口** `ci/sector_flow_taxonomy_validation.py` 的 `fallback_demo`（FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001：有序成对降级链演练，SIMULATION_ONLY，实证无证据 `fallback_blocked_unverified_mapping`/`sector_flow_unknown`、显式映射与精确同名交集分别 `fallback_applied`/`sector_flow_resonant`，`fallback_status_set` bounded，不新增独立观测器，守卫 `tests/test_sector_flow_paired_fallback.py`）；`units/u19_double_check.py` 两处东财依赖由同一 `sector_pairing` 门禁守卫，默认 eastmoney/eastmoney 原生一致、生产路径逐字不变，阻断时仅用既有 bounded `unknown` 类别标注、不新增 coverage 键；**59-H 接线**：`default_params` 增 `sector_flow_fallback_provider='ths'` / `sector_flow_taxonomy_mapping={}`，新增 `_read_paired_fallback_net_map` 调用 `ths_sector_fund_flow_snapshot('industry')` 并把归一/显式映射/精确同名交集/成对门禁交给 `core.sector_flow_taxonomy.build_paired_net_map` 单一语义层；东财仍优先，仅东财快照不可用且 Owner 提供非空显式映射时启用 THS 备用快照，任何失败只局部降级（保留既有 bounded 类别）、不静默全 miss、不把空数据解释为 0 资金、不阻断复核主流程；保留 vendor/flow_definition/pit_eligible/quality/source_timestamp 标注，`equivalence_to_eastmoney` 恒 False，未改评分、coverage 键集合或双白名单；**段 59-I 扩展同一入口** `ci/fund_attitude_promotion_evidence.py` 的 `marker_coverage_attribution`（FUND_ATTITUDE_PROMOTION_MARKER_COVERAGE_ATTRIBUTION_001：复用 59-A `POST_MERGE_MARKERS` 与 59-E 历史键集合，逐单元逐 run 归因真实自然 schedule 回执的上线标记覆盖，bounded `RECEIPT_SHAPES` / `UNIT_MARKER_STATES`，报告增 `marker_coverage` 与 `consistency.marker_coverage_summary`，`consistency_check` 第 4 参数可选、3 参数旧调用契约逐字不变；实测 U13 三标记命中 3/16、U19 两标记 0/4、`mixed_window=True`，不归因调度通道、不推断整窗合入前、不改 `decision_ready` 判定或 59-A/59-C/59-D/59-E 输出契约；守卫 `tests/test_fund_attitude_marker_coverage_attribution.py`）；**段 59-J 扩展同一入口** `ci/fund_attitude_promotion_evidence.py` 的 `schedule_window_attribution`（FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001：从 `ci/schedule_registry.py::GROUPS` 派生标记单元所属调度组，按调用方提供的**已核实**合入边界 `--post-merge-since` 切分窗口，读取**原始** `ci_*.json` 文件级 `group`/`started_at`/`workflow_run_id`；`--run-manifest` 只透传已核实 run 事实（`event`/`head_sha`/`created_at`），不据此断言代码版本；bounded `WINDOW_VERDICTS`（`boundary_unspecified`/`post_merge_markers_observed`/`post_merge_unit_group_receipt_without_markers`/`post_merge_unit_group_receipt_absent`）+ `unit_runs`/`per_unit`/`next_expected_groups`/`trading_day_groups`；抽出 `_receipt_shape` 为 59-I 与 59-J 共享单一形态语义源；不臆造边界（缺省/不可解析即 `boundary_unspecified`/`unparsable`）、零网络、不归因调度通道、不改 `decision_ready`；`consistency_check` 第 5 参数可选、3/4 参数旧契约逐字不变，只增 `consistency.schedule_window_summary` 注解；`recommendations` 增窗口预期并纠正"有回执却写等待自然 schedule 触发"的旧表述为固定 E-54 三不纪律；实测 `verdict=post_merge_unit_group_receipt_absent`、U19 仅属 `intraday` 且合入后 0 条所属组回执、`next_expected_groups={'u19_double_check': ['intraday']}`；守卫 `tests/test_fund_attitude_schedule_window_attribution.py`，workflow paths 168）；**多 AI 每日反馈只读生成器** `ci/multi_ai_daily_feedback.py`（MULTI_AI_DAILY_FEEDBACK_001，第六十九段：复用 `ci/multi_ai_pool_export.py` 白名单与 `core/multi_ai_pool.py` 正则/BOXES 单一语义源，按 `--feedback-date` 生成当日「参与状态 + 结构化推荐 + 契约合规 + 证据分层」反馈包；bounded `FEEDBACK_STATUSES`（`feedback_with_records`/`feedback_no_new_records`/`date_unspecified`/`invalid_date`/`no_pool_data`）、`COMPLIANCE_STATES` 与 `owner_authorized_review_only` 写回策略；幂等键 `ai_id+unit_id+data_date+symbol+box`，拒绝 `u08_position_t`，reason ≤200 字；`--cloud-pool-path` 与 `--receipts-dir` 仅做零网络只读事实透传，`--as-of`/`--source-main-sha` 仅已核实事实透传、缺省即 UNKNOWN/空、不臆造边界；`auto_write_to_cloud=False`、`produces_receipts=False`、`triggers_schedule=False`、`non_gate=True`；输出 digest_sha256 供云仓 `daily_feedback/index.jsonl` 幂等核验；默认 stdout 不写盘、仅显式 `--output` 写本地报告；回写云仓须 Owner 授权审核，私仓无 Actions 额度、不宣称私仓运行；守卫 `tests/test_multi_ai_daily_feedback.py`，workflow paths 170）；**多 AI 席位身份只读卡** `ci/multi_ai_seat_identity.py`（MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001，第七十段：Owner 指定席位称呼「混元13」作 `display_name`，稳定 `ai_id=hunyuan13` 复用 `core.multi_ai_pool.AI_ID_RE` 单一语义源；bounded `SEAT_STATUSES` / `IDENTITY_AUTH_STATES` / `INDEPENDENCE_STATES` / `WRITE_ACCESS_STATES` / `SEAT_ROLES`，恒 `unverified_no_auth_gateway` / `UNVERIFIED` / `read_only` / `recommendations_written=0`；`--member-table` 仅零网络只读核对云仓成员表，`--as-of` / `--source-main-sha` 仅已核实事实透传、缺省 UNKNOWN；输出五节席位卡与 `digest_sha256`，`auto_write_to_cloud=False`、`non_gate=True`；默认 stdout 不写盘、仅显式 `--output` 写本地报告；中文或其他不合规字符串作 ai_id 判 `invalid_ai_id`；守卫 `tests/test_multi_ai_seat_identity.py`，workflow paths 172）；**自然回执窗口增量归因** `ci/fund_attitude_promotion_evidence.py` 扩展（FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001，第七十一段·并行线 A：新增 `receipt_delta_attribution`，bounded `DELTA_VERDICTS` / `DELTA_NOTES`，`--baseline-runs` 仅调用方已核实 run_id 集合、缺省 `baseline_unspecified`；`target_units` 从 59-J `next_expected_groups` 派生，`new_runs` 仅文件级事实透传，`per_unit` 记录新增回执/所属组/标记命中；`consistency_check` 第 6 参数可选、3/4/5 参数旧契约逐字不变，只增 `receipt_delta_summary` 注解，不改 `decision_ready`；零网络、不以 head_sha 断言代码版本、不归因调度通道；守卫 `tests/test_fund_attitude_receipt_delta.py` 30 tests，workflow paths 173）；**每日反馈席位桥接** `ci/multi_ai_daily_feedback.py` 扩展（MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001，第七十二段·并行线 B：`seat_bridge_section` 只读复用 `ci/multi_ai_seat_identity.py` 席位身份卡，bounded `SEAT_BRIDGE_STATES` / 11 项 `SEAT_BRIDGE_FIELDS` 白名单；`--seat-ai-id` / `--seat-member-table` 可选，未传即 `seat_card_omitted` 且旧契约、五节 `##` 结构、digest 逐字不变；Markdown 仅增三级子节 `### 参与者席位状态`；`writes_recommendations=False`、`recommendations_written=0`、不宣称身份认证/独立推演/模型身份已核验；守卫 `tests/test_multi_ai_seat_bridge.py` 27 tests，workflow paths 173）；**断点续传证据检查点** `ci/fund_attitude_promotion_evidence.py` 扩展（FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001，第七十四段·资金态度线：新增 `evidence_checkpoint_attribution`，只消费已生成的 59-J/段 71/59-D 报告做纯内容判定，零 IO/零网络/无时钟/无日历查询；bounded `CHECKPOINT_STATES` 六态（`checkpoint_unconfigured`/`awaiting_expected_group_receipt`/`expected_group_receipt_without_markers`/`expected_group_markers_observed`/`evidence_chain_still_blocked`/`checkpoint_ready`）+ `CHECKPOINT_NOTES` / `CHECKPOINT_NEXT_HINTS` 全覆盖，`target_units` 从段 71 `target_units` 与 59-J `next_expected_groups` 派生，`per_unit` 只透传 59-J 的 `post_boundary_group_runs`/`post_boundary_marker_runs`；`checkpoint_annotation` 为 `consistency.evidence_checkpoint_summary` 唯一语义源，`consistency_check` 第 7 参数可选、3/4/5/6 参数旧契约逐字不变；CLI 增 `--checkpoint-date`，必须由调用方提供已核实 YYYY-MM-DD，缺省/非法即 `checkpoint_unconfigured`，绝不臆造「今天」，不以 head_sha 断言代码版本；`markdown_report` 增检查点行、`recommendations` 增断点续传检查点建议；恒 `asserts_future=False`/`changes_decision_ready=False`/`promotion_approved=False`/`writes_receipts=False`/`calls_github=False`/`triggers_schedule=False`/`non_gate=True`；真实回执实测 `awaiting_expected_group_receipt`、目标 `u19_double_check`→`intraday`，检查点到达不等于升格批准；守卫 `tests/test_fund_attitude_evidence_checkpoint.py` 37 tests，workflow paths 175；PR #348 已按 Owner 授权转 Ready 并合并（main `9a1a10c`，`merged_at=2026-12-29T23:29:54Z`，合并后 main 复验 1383 tests / preflight 101/101）；**段 75 通知回执状态分层** `ci/notification_outbox_audit.py` 扩展（NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001：新增 `delivery_layering_attribution` 纯内容判定，零 IO/零网络/无时钟；bounded `DELIVERY_LAYER_STATES` 五态送达分层 + `CROSS_REPO_STATES` 六态跨仓对账；provider 接受不等于设备送达恒假标志 `device_delivery_proven=False`；调用方显式 `--governance-summary` 才对账、缺省 `summary_not_supplied`，`days == window_days` 才作指示性比对并列 `mismatch_keys`；`audit` 第 4 参数可选、旧输出契约逐字不变，`load_messages(exclude_names)` 防摘要文件误读成回执；真实 7 条 outbox 回执只读实测 `provider_accepted_with_stale`（5 accepted / 2 stale）；守卫 `tests/test_notification_delivery_layering.py` 52 tests，workflow paths 176；PR #352 已按 Owner 授权代行转 Ready 并合并（main `bbd6134`，`merged_at=2026-12-30T00:18:11Z`，合并后 main 复验 1435 tests / preflight 105/105）；**段 76 多 AI 对比独立性分层** `ci/multi_ai_compare_audit.py` 扩展（MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001：新增 `comparison_layering_attribution` 纯内容判定，零 IO/零网络/无时钟；bounded `LAYERING_STATES` 6 态 / `REVEAL_STATES` 4 态 / `OUTCOME_STATES` 3 态 + NOTES / HINTS 全覆盖；`MANIFEST_KEYS` 五键白名单 + `AI_ID_RE`/`ISO_TIME_RE` 单一语义源，非法标注 fail closed；`by_independence` 按显式标注分组统计、`undeclared_ai_ids` 单列不折叠，同源抽取不得混算为独立共识；`build_comparison` 第 3 参数可选、旧输出契约逐字不变，CLI `--layering-manifest` 缺省 `manifest_not_supplied`、绝不自行 fetch；恒 `independence_verified=False`/`independent_inference_claimed=False`/`blind_test_claimed=False`/`counts_are_consensus_evidence=False`/`outcome_verified=False`/`asserts_performance=False`/`non_gate=True`，`locked_before_reveal_declared` 只是声明顺序、T+1/T+3/T+5/T+10 仅布尔窗口标记、不臆造收益；守卫 `tests/test_multi_ai_compare_independence_layering.py` 54 tests，workflow paths 177；PR #356 已按 Owner 授权代行转 Ready 并合并（main `34826e7`，`merged_at=2026-12-30T00:32:10Z`，合并后 main 复验 1490 tests / preflight 109/109）；**段 77 每日反馈对比独立性桥接** `ci/multi_ai_daily_feedback.py` 扩展（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001：新增 `independence_bridge_section` 纯内容判定，零 IO/零网络/无时钟、不重复解析共享池或对比报告，只消费调用方显式提供的段 76 `independence_layering` 结果；bounded `INDEPENDENCE_BRIDGE_STATES` 三态（`annotation_not_supplied` / `annotation_shape_invalid` / `annotation_included`）+ NOTES / HINTS 全覆盖；7 项 `INDEPENDENCE_BRIDGE_FIELDS` 白名单映射（段 76 `state` → `layering_state`）、`by_independence_counts` 四态分组计数、12 项 `INDEPENDENCE_BRIDGE_FLAGS` 证据纪律恒假与 `non_gate` 恒真，任何抬升/缺失/非法形状 fail closed；`build_feedback` 可选关键字参数、不传时旧输出契约与 digest 逐字不变，Markdown 仅在「四、证据分层与运行事实」追加只读标注、不新增 `##`/`###` 章节；CLI `--independence-annotation` 缺省 `annotation_not_supplied`、不可读/非法即 `annotation_shape_invalid`，绝不自行 fetch 云仓或反推独立性；**分层结果只做只读透传**，同源抽取不得混算为独立共识，`annotation_included` 不代表独立推演/揭盲/收益已核验；守卫 `tests/test_multi_ai_daily_feedback_independence_bridge.py` 65 tests，workflow paths 178）；**段 78 标注覆盖对账与分支清理** `ci/multi_ai_daily_feedback.py` 再扩展（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_COVERAGE_001：`independence_bridge_section` / `build_feedback` 新增可选参数 `observed_ai_ids` / `independence_observed_ai_ids`，只消费调用方显式提供的本包观测 ai_id 集合，零 IO/零网络/无时钟、不重复解析共享池或对比报告；bounded `COVERAGE_STATES` 六态 + NOTES/HINTS 全覆盖，复用 `core.multi_ai_pool.AI_ID_RE` 去重排序，形状非法即 `coverage_shape_invalid`、集合不一致即 `annotation_scope_mismatch` 并单列 `missing_in_annotation` / `extra_in_annotation`，fail closed 不裁决、不抬升证据等级；不传新参数时段 77 桥接输出、旧契约、digest 源与五节 `##` 结构逐字不变，Markdown 仅在「四、证据分层与运行事实」追加一行只读标注；CLI `--independence-observed-ai-ids` 支持逗号分隔或 `@JSON` 文件，未提供标注时参数无效；**标注覆盖只对账不裁决**，`annotation_covers_observed=True` 不代表独立推演/揭盲/收益已核验；守卫 `tests/test_multi_ai_daily_feedback_independence_coverage.py` 65 tests，workflow paths 179）；**旧分支复核清理** `docs/audit/2026-12-30-branch-cleanup-audit.md`（BRANCH_CLEANUP_RECHECK_001：92 分支逐条复核，删除 37 个「HEAD 是 main 祖先 + 关联已合并 PR + 无开放 PR」无用分支，保留标记 55 个并登记 HEAD SHA 与恢复命令；不删 main/runtime-data/开放 PR 分支/归档分支，无 `on: delete` 触发面、不干扰并发窗口）；**段 79 分组归属一致性对账** `ci/multi_ai_daily_feedback.py` 再扩展（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_GROUP_PARITY_001：`independence_bridge_section` 第 3 参数 `group_parity` / `build_feedback` 新关键字 `independence_group_parity` 均为可选，CLI `--independence-group-parity` 显式开启；新增 `_independence_group_parity` 纯内容判定，零 IO/零网络/无时钟、不重复解析共享池或对比报告；bounded `GROUP_PARITY_STATES` 七态 + NOTES/HINTS 全覆盖，`GROUP_PARITY_CLASSES` 复用段 76 `INDEPENDENCE_CLASSES`、`AI_ID_RE` 复用 `core.multi_ai_pool` 单一语义源；`agreements` / `ai_only` 只验非负整数形状、不合并计数、不求和；重复 ai_id 单列 `duplicate_group_ai_ids`、未标注混入单列 `undeclared_in_group_ai_ids`、并集与已标注集合不一致单列 `missing_in_groups` / `extra_in_groups`，fail closed 只记状态不裁决；不传开关时段 77/78 桥接输出、旧契约、digest 源与五节 `##` 结构逐字不变，Markdown 仅追加一行只读标注；**分组归属只对账不裁决**，`group_parity_verified` 不代表独立推演/揭盲/收益已核验，恒 `group_counts_are_consensus_evidence=False` / `group_parity_non_gate=True` / `group_parity_is_gate=False`，不覆盖桥接既有证据纪律键；守卫 `tests/test_multi_ai_daily_feedback_group_parity.py` 72 tests，workflow paths 180）；**段 80 分层状态字段自洽对账** `ci/multi_ai_daily_feedback.py` 再扩展（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_FIELD_COHERENCE_001：`independence_bridge_section` 第 4 参数 `coherence` / `build_feedback` 新关键字 `independence_coherence` 均为可选，CLI `--independence-coherence` 显式开启；新增 `_expected_layering_state` / `_independence_field_coherence` 纯内容判定，零 IO/零网络/无时钟、不重复解析共享池或对比报告；bounded `COHERENCE_STATES` 六态 + NOTES/HINTS 全覆盖，`COHERENCE_CLASSES` 复用段 76 `INDEPENDENCE_CLASSES`、`COHERENCE_HORIZONS` 复用 `OUTCOME_HORIZONS`、`AI_ID_RE` 复用 `core.multi_ai_pool` 单一语义源；按段 76 唯一判定式从四态分组非空类别机械重算期望 `layering_state`，显式拦截不可达的 `reveal_shape_invalid` / `outcome_shape_invalid` 与「`outcome_data_not_supplied` 却声明窗口」，优先级形状 → 分层类别重算 → 揭盲可达性 → 结果窗口 → 自洽通过，一律 fail closed 只记状态不裁决；不合并或求和 `agreements` / `ai_only`，不重新生成分层结果；不传开关时段 77/78/79 桥接输出、旧契约、digest 源与五节 `##` 结构逐字不变，Markdown 仅追加一行只读标注；**分层字段只对账不裁决**，`coherence_verified` 不代表独立推演/揭盲/收益已核验，恒 `coherence_is_consensus_evidence=False` / `coherence_non_gate=True` / `coherence_is_gate=False`，不覆盖桥接既有证据纪律键；守卫 `tests/test_multi_ai_daily_feedback_field_coherence.py` 87 tests，workflow paths 181）；**段 81 来源声明相容对账** `ci/multi_ai_daily_feedback.py` 再扩展（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_PROVENANCE_PARITY_001：`independence_bridge_section` 第 5 参数 `provenance_parity` / `build_feedback` 新关键字 `independence_provenance_parity` 均为可选，CLI `--independence-provenance-parity` 显式开启；新增 `_independence_provenance_parity` 纯内容判定，零 IO/零网络/无时钟、不重复解析共享池或对比报告、不重新生成分层结果；bounded `PROVENANCE_PARITY_STATES` 六态 + NOTES/HINTS 全覆盖，`PROVENANCE_PARITY_CLASSES` 复用段 76 `INDEPENDENCE_CLASSES`、`provenance` 值域复用 `PROVENANCE_CLASSES`、`AI_ID_RE` 复用 `core.multi_ai_pool` 单一语义源；独立类别 `INDEPENDENT`/`NON_BLIND` 与抽取类别 `UNVERIFIED`/`COPIED_REFERENCE` 互斥二分，机械划分分组 ai_id 并单列 `provenance_independent_ai_ids` / `provenance_extraction_ai_ids` / `provenance_nonempty_classes`；显式拦截「`main_system_output_extraction` 却声明独立类别 / `independent_inference` 却无独立类别 / `unknown` 却承载独立类别」，优先级形状 → 抽取声明冲突 → 独立声明冲突 → 未知声明冲突 → 相容通过，一律 fail closed 只记状态不裁决；不合并或求和 `agreements` / `ai_only`；不传开关时段 77/78/79/80 桥接输出、旧契约、digest 源与五节 `##` 结构逐字不变，Markdown 仅追加一行只读标注；**来源声明只对账不裁决**，`provenance_parity_verified` 不宣称独立推演、揭盲或收益结论成立，恒 `provenance_is_consensus_evidence=False` / `provenance_non_gate=True` / `provenance_is_gate=False`，新键一律 `provenance_` 前缀不覆盖段 77/78/79/80 既有键；守卫 `tests/test_multi_ai_daily_feedback_provenance_parity.py` 81 tests，workflow paths 183）；**段 82 成员身份互斥完备对账** `ci/multi_ai_daily_feedback.py` 再扩展（MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_MEMBERSHIP_PARITY_001：`independence_bridge_section` 第 6 参数 `membership_parity` / `build_feedback` 新关键字 `independence_membership_parity` 均为可选，CLI `--independence-membership-parity` 显式开启；新增 `_independence_membership_parity` 纯内容判定，零 IO/零网络/无时钟、不重复解析共享池或对比报告、不重新生成分层结果，观测集合直接复用段 78 `--independence-observed-ai-ids`；bounded `MEMBERSHIP_PARITY_STATES` 八态 + NOTES/HINTS 全覆盖，`MEMBERSHIP_PARITY_FIELDS` 17 项输出白名单（一律 `membership_` 前缀），`ai_id` 复用 `core.multi_ai_pool.AI_ID_RE`、窗口复用 `OUTCOME_HORIZONS` 单一语义源；显式拦截 `declared_ai_ids` / `undeclared_ai_ids` / `outcome_horizons_declared` 三列表重复、已标注与未标注重叠、观测到的 ai_id 却被列为未标注，优先级未提供标注 → 形状 → 三类重复 → 重叠 → 观测冲突 → 互斥完备成立，一律 fail closed 只记状态不裁决；不合并或求和 `agreements` / `ai_only`；不传开关时段 77/78/79/80/81 桥接输出、旧契约、digest 源与五节 `##` 结构逐字不变，Markdown 仅追加一行只读标注；**成员身份只对账不裁决**，`membership_parity_verified` 不宣称独立推演、揭盲或收益结论成立，恒 `membership_is_consensus_evidence=False` / `membership_non_gate=True` / `membership_is_gate=False`；守卫 `tests/test_multi_ai_daily_feedback_membership_parity.py` 87 tests，workflow paths 184）；只读观测非门禁 |
| 多AI推荐生成（默认 dry-run） | `ci/multi_ai_xiaoyi1_emit.py [--source consensus|outputs] [--fresh-days 3] [--apply]` | 小艺1 共识/公开输出推荐 → 共享池（阶段5 第6-7项；输出源校验 data_date 新鲜度，risks→extra.risk_note、reason→extra.reason；默认不写盘） |
| 命令行 | `python3 -m cli list/run/report/selfcheck/recover/replay` | 单单元运行/自检/回放 |
| 共享单一源（core/ci） | `core/horizons.py`（评估窗口 HORIZONS）、`core/eval_thresholds.py`（评估胜/负阈值）、`core/market_evidence.py`（共享市场证据判定）、`core/risk_annotation.py`（U29 风险线索只读标注）、`core/sector_flow_providers.py`（板块资金流备用源能力矩阵/替代性门禁，段 59-F，纯静态无网络）、`core/sector_flow_taxonomy.py`（taxonomy 显式映射验证与 U19 成对依赖绑定门禁，段 59-G，纯静态无网络、复用 `sector_flow_providers.capability` 与 `fund_attitude.build_sector_net_map` 为唯一语义源，不臆造板块名对照表；段 59-H 扩展 `exact_name_overlap` 字面交集证据与 `build_paired_net_map` 有序成对降级投影，复用同一能力事实源）、`ci/receipt_fields.py`（回执白名单） | 多处调用的口径/白名单只在此定义，调用方 import，不复制常量（U29 coverage 字段白名单在 `core/pool.py` `_PUBLIC_NESTED_FIELDS` 与 `ci/snapshot.py` `_safe_ci_coverage` 两处同步登记，守卫 `tests/test_u29_coverage_visibility.py`；回执 coverage 标量键在 `ci/governance_summary.py` SAFE_COVERAGE_FIELDS 与 `ci/snapshot.py` `_safe_ci_coverage` 双登记，FUND_ATTITUDE_005 三键由 `tests/test_fund_attitude_coverage_alignment.py` 静态守卫；SECTOR_FLOW_DIAG_001 三键由 `tests/test_sector_flow_diagnostics.py` 静态+行为双守卫；U19_REPLAY_PIT_001 的 `minute_live_requests` 由 `tests/test_u19_replay_pit.py` 静态+净化行为双守卫，回放恒 0、实时为实际请求数） |
| 事实依赖语义 | `core/unit.py` 的 `uses_facts`（硬依赖，selfcheck 缺则失败）与 `optional_facts`（可选依赖，selfcheck 只记录不失败） | 单元读取共享事实时必须归入其一；`ci/unit_fact_dependency_audit.py` 校验声明与读取无漂移 |


**每日自动执行状态分层（第七十三段，2026-12-30）**：`MULTI_AI_DAILY_FEEDBACK_001` 的每日反馈由**平台级定时任务** `22163013`「多 AI 共享池每日反馈云仓共享池」承担（`frequencyType=daily`、每天北京时间 08:30、ACTIVE），执行入口仍为本节上表已登记的 `ci/multi_ai_daily_feedback.py`（**本段无新增接口、无新增代码入口、未改 path 清单**）。定时任务回读两仓、只读取回执与云仓历史、按 `--feedback-date` 只读生成反馈包，经 Owner 授权的资料权威回写落到中央云仓 `shared_pool/daily_feedback/<日期>.md` 与 `index.jsonl`（append-only，幂等键 `feedback_date`），写后回读文件 SHA。**状态分层**：只读生成 / 授权审核回写 / 精确 HEAD CI / 定时任务已启用 / **首次运行回执** / 生产验收互不冒充；任务已创建且 ACTIVE（`nextRunAt=2026-12-30T08:30:00+08:00`）不等于首次运行回执到达，不宣称日频自动执行已生效。中央云仓无 Actions 运行额度，任务不在私仓运行，私仓仅保管权威资料；业务执行由公共仓控制。每日反馈包**不构成买卖建议**，当日无新增结构化推荐即 `no_pool_data` / `feedback_no_new_records`，不臆造选股、不复制历史记录冒充当日推演。

## 十五、U27报告通知窗口（U27_REPORT_WINDOW_DELIVERY_001）

U27继续使用第十三节既有双重opt-in、worker CLI `--confirm-external-delivery`、渠道凭据和provider二次门禁；本节只增加报告消息类型与独立发送窗口，不修改仓库变量、Secret、收件人或外部Work cron。

| 消息类型 | 生成分组 | 北京时间发送窗口 | 输出文件 |
|---|---|---|---|
| `morning_report` 盘前早报 | 08:40 premarket | 08:30–08:55 | `reports/morning_brief_YYYY-MM-DD.md` |
| `close_watch_report` 尾盘观察 | 14:35 close；14:50 Work cron可补跑 | 14:30–14:59 | `reports/close_watch_brief_YYYY-MM-DD.md` |
| `closing_report` 收盘复盘 | 15:10 afterhours；15:20 Work cron/15:27 GitHub watchdog可补跑 | 15:05–15:30 | `reports/closing_brief_YYYY-MM-DD.md` |

- 三种报告均要求`core.clock.market_context()`明确确认交易日；日历unknown按静默处理。
- 只有显式类型的报告事件可以使用对应窗口；普通盘中事件、推荐和异动仍只使用`is_market_notification_window()`。
- U27先生成报告文件，再按类型写入同日outbox；报告不在窗口内时不入队，已入队报告过窗后标记`expired_window`，绝不跨日补发。
- 14:35 close与15:10 afterhours是不同任务：前者尾盘观察，后者收盘复盘；一个任务成功不代表另一任务已运行或已送达。
- provider返回`accepted`只证明服务商接受请求，不证明微信设备/邮箱实际收到；渠道仍按PushPlus→QQ邮箱→微信公众号顺序fallback，首个accepted后停止。
