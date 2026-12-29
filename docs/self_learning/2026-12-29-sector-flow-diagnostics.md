# 自我学习箱｜G2 板块快照失败分类只读诊断（SECTOR_FLOW_DIAG_001，第五十七段，2026-12-29 19:25 +08）

- **交付范围**：`core/sector_fund_flow.py` 单一分类层、`units/u19_double_check.py` 三键可观测、`ci/governance_summary.py` + `ci/snapshot.py` 双白名单、`ci/sector_flow_diagnostics.py`、`tests/test_sector_flow_diagnostics.py`（19 tests）、`tests/test_fund_attitude.py`（+3）、`test-pre-layout.yml` paths（+5）、PROGRESS 第五十七段、蓝图 §45.5、`docs/deployment.md` 第十四节、核查报告决策记录/分段表顺延/续二、本档案；#314 合并（main → `58050c00`）。
- **触发**：用户「继续优化推进资金态度这个单元」（Owner 授权延续）；按断点续传读 PROGRESS 顶部段、报告决策记录与分段表。
- **验证基线**：全量 966 tests OK、preflight pass、依赖审计零漂移、manifest 29/0/1、paths 148；真实历史回执静态实证；一次真实只读探测。

## 一、困难与解决思路 / 解决办法汇总

| # | 困难 | 解决思路 | 解决办法 | 防复发 |
|---|---|---|---|---|
| 1 | 合并 #314 后容易把"已合入"误当成"005 上线有效" | 合入只是让自然调度有机会产生回执，不等于回执已产生 | 回读 `runtime-data`：最新仍 `638283b`（09:48:20Z）、含 `fund_flow_priority_targets` 的回执 0 条 → 明确记录"自然 schedule 回执尚未产生"，并把该检查点写进断点续传 | 层级纪律：沙箱测试 / 精确 HEAD CI / 静态回执观测 / 手动探测 / 自然 schedule / 生产验收互不冒充 |
| 2 | 原段 57（呼应加减分升格）与段 59（概念板块）都缺先决条件，硬做会重演"代码在、证据不在" | 按"只读观测先于评分与标注面扩张"排序，把 G2 诊断插到最前 | Owner 决策插入段 57（独立规则 ID `SECTOR_FLOW_DIAG_001`），原 57–60 顺延为 58–61，规则 ID 一并顺延；报告第四节、第五节决策表、PROGRESS、蓝图 §45.5 四处同步 | 分段表加"顺延记录"引注；不复用不重编号已落地段 |
| 3 | 新增蓝图章节会占用 #305 转正重编预留的 §46 | 章号是共享文件契约，续节比新章号更安全 | 本段用 `### 45.5` 续节登记，**不新增章号**；#305 仍按决策重编为 §46 | 决策表第 5 项更新为"段 57 不占用 §46" |
| 4 | U19 把 provider 异常直接吞掉，`sector_flow_available=false` 无法区分"快照源失败"与"个股行业匹配失败" | 失败分类必须落在**单一语义层**，且被回执观测到 | 核查 `core.sources` 与 `httputil.FetchError` 同源（排除"except 捕获不到"的伪根因）；`core/sector_fund_flow.py` 新增纯函数 `classify_sector_flow_failure` + 有限枚举；U19 记录失败分类、快照行数、逐目标行业查询失败数，评分/标注逻辑一行不动 | 三键双白名单 + 静态/行为双守卫；U19 集成用例覆盖"快照失败/行业失败/空快照"三态 |
| 5 | 分类若靠模糊关键词猜测会误判，且枚举会膨胀 | 基于 provider 已固化的消息常量分组，未知一律兜底 | 五组稳定标记（transport / response / pagination / field / industry_lookup）+ `invalid_argument` / `none` / `empty_net_map` / `unknown`，共 9 个有限值；`SECTOR_FLOW_FAILURE_CATEGORIES` 由测试断言有限稳定，未知文本返回 `unknown` 而非猜成具体故障 | `ClassifyFailureTests` 逐类守卫；"unknown" 分支不产生建议性结论 |
| 6 | 新增 coverage 键被两层白名单静默丢弃（U29 阶段5第2项同型坑，本线第三次） | 两处独立过滤必须同段登记 | `governance_summary.SAFE_COVERAGE_FIELDS` 与 `snapshot._safe_ci_coverage` 同段补 3 键；新增静态守卫（源码含键）+ 行为守卫（`_safe_coverage` / `_safe_ci_coverage` 保留短字符串与整数） | `WhitelistGuardTests` 两类守卫 |
| 7 | 诊断工具若默认发外部请求，CI 会引入不可控网络依赖；若默认写盘，会污染回执目录 | 只读观测默认零副作用 | `ci/sector_flow_diagnostics.py` 复用 `unit_health_dashboard.load_receipts` 单一回执源；`--probe` 才做**一次**真实只读探测（默认关闭）；默认 stdout 不写盘，仅显式 `--output` 写本地报告；`--format json\|markdown` | 测试断言 `probe.performed=False`、默认目录文件数不变、`--output` 才落盘 |
| 8 | 本段改动文件全不在既有 pull_request paths 里，PR 可能不触发 unit-tests（E-156 同型） | CI 路径过滤器是精确文件名白名单 | 精确登记 5 个本段文件（诊断脚本/新测试/core 适配器/U19/既有资金态度测试），YAML 解析校验 148 paths 且 5 项全在 | `WORKFLOW_PATH_FILTER_MATCH_001` 检查清单 + 精确 HEAD CI 回执 |
| 9 | 历史回执没有新键，诊断结果会被误读为"诊断无效" | 历史回执不会随新代码回溯变化 | `diagnosis.status=pre_diagnostics`、`separation=not_yet_observable` 两个独立字段；建议里明确"需等合入后新回执"；真实探测结果放独立 `probe` 字段，不混入回执聚合 | `test_real_legacy_receipt_reports_pre_diagnostics` 守卫 |

## 二、可复用模式

1. **"先决条件优先"排程**：当多个候选段都依赖同一个未满足的前提，先做只读诊断把前提变成可观测，再按诊断结果决定下一段，而不是按原编号硬推。
2. **单一分类语义层 + 回执可观测**：同一失败在单元、诊断工具、回执里用同一有限枚举描述；分类层纯函数、无网络、兜底 unknown，避免"每处各猜一次"。
3. **吞异常改造**：把 `except: flag=False` 升级为 `except as exc: flag=False; category=classify(exc)`，只增可观测性、不改业务分支，是低风险接入诊断的标准手法。
4. **诊断工具三默认**：默认不发外部请求、默认不写盘、默认不构成门禁；探测/落盘都需显式开关，并给独立字段标注层级。

## 三、待办核对清单

- [x] 双白名单同段登记（3 键）+ 静态/行为双守卫
- [x] CI pull_request paths 精确登记 5 个文件并 YAML 校验
- [x] 分类枚举有限性、兜底 unknown、同源 FetchError 核查
- [x] 真实历史回执静态实证与真实只读探测留痕（`provider_transport` / HTTP 502）
- [x] 分段表顺延与决策记录四处同步、不占用 §46
- [ ] 005 与诊断字段上线后的自然 schedule 回执核验：`fund_flow_priority_*`、`sector_flow_failure_category`、U19 五态是否脱离全 insufficient
- [ ] 依诊断结果决定段 58（呼应升格）或先处置快照源 / 备用源授权
- [ ] #305 转正前章号重编 §46（已决策，未执行）

## 四、推送期事件补记：Freshness 失败与基线竞争（2026-12-29 19:22 +08）

按 AGENTS 规则独立读取 Job steps 与原始日志，不按 workflow conclusion 合并根因：

- **失败 Run**：`52509480361`（pull_request，head `2ef8a17b`，run_attempt=1）/ Job `162451331475`（Compare PR base and head with current main）；失败步骤 5 "Verify the triggering PR base and head"，步骤 6/7/13 跳过、步骤 14/15 成功。
- **checker 原始 JSON**：`base_sha=main_sha=c8df04cb`、`head_ahead_base=1`、`head_behind_base=1`、`reasons=["pull_request_head_is_behind_or_diverged_from_target_base"]`、`event_base_sha_stale=false`、规则 `REPOSITORY_FRESHNESS_AND_STALE_BASE_001`。
- **根因**：创建 PR 期间 main 前进了一笔 `c8df04cb`（另一席位/流程合入 `docs(progress): add PR #304 merge receipt to segment 54`，仅改 `PROGRESS.md`），候选分支仍基于 `58050c00` → 落后 base 一笔。**不是本段代码或测试失败**（同一 HEAD 的 unit-tests Run `52509480356` SUCCESS）。
- **历史同型**：对方合入回执里已记载"首推因 main 新增自动 reports 提交触发 freshness 失败，rebase 同步后重推；rebase 中途 git identity 缺失失败一次"——本轮为同类复发，说明这是流程级坑而非新问题。
- **解决**：① `git fetch main` + `git rebase origin/main`，PROGRESS.md 两处不同位置改动自动合并，回读确认对方"合并回执（补记）"行仍在（第 71 行）；② rebase 因 git identity 未配置失败一次 → 用 `git -c user.name=... -c user.email=...` 完成 commit 与 `rebase --continue`；③ `--force-with-lease` 首次报 `stale info`（本地无对应 remote-tracking ref）→ 改为显式 lease `=refs/heads/<branch>:<远端精确 HEAD>` 强推，既成功又不会覆盖他人提交；④ 新 HEAD `52e595e`，ahead=1 / behind=0，CI 自动重跑。
- **最终回执**：unit-tests Run `52509839960` / Job `162452553841` SUCCESS（`Ran 966 tests / OK`、preflight `missing_rule_markers=[]`、manifest 29/0/1）；Freshness Run `52509841017` SUCCESS；PR #316 `mergeable_state=clean`、base `c8df04cb`。
- **防复发清单**：创建 PR 前后各回读一次 main / base / head 与 freshness 结论；候选分支操作预设仓库级 git identity；强推一律用显式 lease；把"freshness failure 只代表基线竞争，不代表代码失败"写入分层判断；共享文件 rebase 后必须回读对方内容仍在。
