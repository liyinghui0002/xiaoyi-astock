# U31 独立选票可核验证与注册准入证据链｜核查与计划报告（段 132，M-23）

**署名**：混元英钊　**时间**：2027-01-01 10:48–10:55 +08　**规则**：`U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_001` / `U31_REGISTRATION_READINESS_001`

## 一、开工四步对账

| 步 | 结果 |
|---|---|
| PROGRESS 顶部 | 段 131（段 130 精确 HEAD CI 全绿回执，`9294dcdb`） |
| 大蓝图 | `docs/blueprint.md` §48.6（Owner 最新架构决议、优先级最高）；§48.5 段 130 续节 |
| 关键词命中文件 | `ci/u31_resonance_evidence_matrix.py`（`GOVERNANCE` 33 键）、`docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md`、`docs/unit_blueprints/U31-cross-unit-resonance.md`、`ci/governance_manifest.py`（29 单元，无 U30/U31）、云仓 `data_interfaces/` |
| 唯一入口复跑 | 合并并发决议后复跑 `/tmp/u31_seg132.json`：`items`/`summary` 与段 123/125/127/130 基线逐字节一致；`ticket_arrival` 因 `STRONG_BOXES` 正式推荐票口径由 `11/30` → `10/30`、`review_eligible=False`（并发 Owner 决议，非本轮改动） |

## 二、真实缺口判定

Owner 要求「继续完成 U31，尽量让他验证通过注册并能进行独立选票」，并澄清「有31改U31」。核查发现三层现状：

1. **独立选票**：§48.6 已在文档层声明 U31 自身命名空间独立评分、U01–U30 独立出票、U31 不干预上游，且治理恒值已有 `upstream_vote_mechanism_participation=False` 等；但**没有机器可判读的取证链**，无法说「验证通过」。
2. **注册准入**：段 108 已为 U30 建立「证据驱动准入核销」模式（gate + evidence_source/tier/state/requires），U31 尚无对应闭合链。
3. **物理注册**：`governance_manifest` 29 单元、U30 停在 `not_adjudicated`、U31 `registry_entry_created=False`；§48.6 明确须经历史回放与样本外验证、架构审查后才另行申请注册/调度/部署，且「不得把文档决议写成代码或生产完成」。

**结论**：本轮可做且框架进度需要的最大合规增量＝① 独立选票 12 项取证链；② 注册准入 14 gate 证据链；③ 云仓注册准备层同步。**不做**物理注册、评分实现、调度/部署。

## 三、本轮交付与实测

| 交付 | 内容 |
|---|---|
| `ci/u31_independent_ballot_registration_verification.py` | 只读验证入口，`--matrix` / `--registry` 可选，`--format json/markdown`，缺省 stdout 不写盘；零裁决、fail-open、零网络/零时钟 |
| `docs/U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_CONTRACT.md` | 唯一契约：治理恒值、C01–C12、14 gates、重启条件、云仓同步件、状态分层 |
| `tests/test_u31_independent_ballot_registration_verification.py` | 16 项守卫（静态红线 5 + 功能 11），覆盖 fail-open 与双负向 |
| 云仓 `data_interfaces/u31_registration_readiness.json` | `U31_REGISTRATION_READINESS_001`，注册准备层只读登记 |
| 云仓 `U31_REGISTRATION_READINESS_SYNC_20270101.md` / 10 项守卫 / 摘要 | 人读权威件、守卫、资料权威回写摘要 |

**实测**：`independent_ballot_verification_passed` **12/12**、0 unknown、入口 AST 265 token 中 forbidden hits=none；14 gates＝`evidence_observed 2` / `evidence_absent 4` / `declared_only_not_implemented 4` / `not_observed 3` / `not_adjudicated 1`；`registration_verdict=not_adjudicated`、`registry_entry_created=False`。

**验收**：16 项新守卫 + 46+16+16+12 项既有守卫 OK；全量 **3078 tests OK / 0 failures**；preflight `pass`、missing 0/0；manifest 29/0/2；云仓 `node --test data_interfaces/*.test.mjs` **26/0**；唯一入口复跑 `items`/`summary` 与段 123/125/127/130 基线逐字节一致（并发 Owner 正式推荐票口径决议使 `ticket_arrival` 由 `11/30` → `10/30`，非本轮改动）。

## 四、待 Owner 决策清单（逐项给理由，不冒充核销）

| 项 | 状态 | 理由 |
|---|---|---|
| 物理注册 U31 到 registry/PLANNED | 未执行 | §48.6 须架构审查、历史回放与样本外验证后另行申请；本脚本 `no_registry_mutation=True` 永不代做 |
| 四周期 100 分制与特别推荐实现 | 未启动 | §48.6「不得把文档决议写成代码或生产完成」；须独立设计、独立测试、独立回测 |
| 动态单元发现 / U08 安全公共回执 | 未启动 | 同上，G04–G07 均 `declared_only_not_implemented` |
| 审核时点/调度组与 cron | 未执行 | `10/30` 且 2027-01-01~03 元旦休市，属非交易日候选分支验收 |
| main 母版/SYS-01、#519 处置、59-B 升格、四方接线 | 未执行 | 均为独立 Owner 决策，契约第五节清单不变 |
| M-03 四步准入核销 | `not_adjudicated` | 段 116/118 到达层不等于准入核销或综合评分实现 |
| 权威 PIT/成分映射 | 部分（仅口径） | 段 130 PIT 准入六条已立，权威数据未具备 |

## 五、红线与状态分层

M-00 / M-13 / 各原小单元与总框架红线不变；不写 main、不合并、不注册、不调度、不部署、不接线四方共享文件、不复活 #519 加权排序、不启用综合评分、不做真实 API 调用、不落地凭据；不改 `registry.py` / `PLANNED` / `run_group` / cron / `units/*` / `core/*` / `runtime-data` / U31 入口与 `GOVERNANCE` 恒值 / `ticket_arrival` / `summary`。

**双负向**：12/12 通过不等于 U31 已实现四周期评分、架构审查通过、注册/调度/部署或生产验收；`not_adjudicated` 与 `evidence_absent` 也不等于代码未合入候选分支、验证失败或违规。
