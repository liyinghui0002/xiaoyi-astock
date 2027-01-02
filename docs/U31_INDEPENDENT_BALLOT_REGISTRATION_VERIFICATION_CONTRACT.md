# U31 独立选票与注册准入验证契约（段 132，M-23）

**规则 ID**：`U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_001`　**署名**：混元英钊
**唯一入口**：`ci/u31_independent_ballot_registration_verification.py`　**守卫**：`tests/test_u31_independent_ballot_registration_verification.py`

## 一、触发与授权边界

Owner 10:48 +08「继续完成有31小单元。尽量让他验证通过注册并能。进行。独立选票。」并追加澄清「有31改U31」＝**本轮主体是 U31 单元本身**，不是「31 个小单元」整体；U01–U30 及未来新增单元仍各自独立研究、独立评分、独立出票。

**最高优先级依据**：`docs/blueprint.md` §48.6 确立 U31 的独立综合职责和上游权力边界；其后 §48.7 是 Owner 最新特别推荐语义修订，明确同一股票至少两个不同合格业务单元正式触发即基础特别推荐，旧四周期仅作兼容映射，不固定4×25权重或作为评分/准入门槛。§48.7 覆盖 §48.6 中旧的四周期完整度/资金最低门槛作为基础特别推荐入口的表述。§48.6/§48.7 均明确当前候选代码和文档不等于生产完成；强化层级和评分仍须历史回放、样本外验证及架构审查后，才可另行申请注册/调度/部署。

因此「尽量验证通过注册 + 独立选票」的合规落地为：**把「独立选票/不干预上游」做成 12 项机器可核验并通过的事实**，并**把注册准入 14 个 gate 的证据链逐项闭合**；`adjudication=none`、`registration_verdict=not_adjudicated`、`registry_entry_created=False`、`scheduled=False`、`deployed=False`。**本契约不注册 U31、不启用综合评分、不改任何上游单元选票机制**。

## 二、治理恒值（与 U31 唯一契约同构）

| 键 | 恒值 |
|---|---|
| `adjudication` | `none`（零裁决） |
| `fail_open` / `double_negative` / `zero_network` / `zero_clock` / `default_stdout_never_writes_disk` | `True` |
| `no_registry_mutation` / `no_schedule_mutation` / `no_deployment` / `no_upstream_interference` / `no_composite_scoring_enablement` | `True` |
| `registry_entry_created` / `scheduled` / `deployed` | `False` |

只读、零网络、零时钟、零日历、不读 GitHub、缺省 stdout 不写盘；缺文件/解析失败一律 fail-open 降 `unknown`，不抛异常、不凑数、不裁决。

## 三、独立选票核验层（`independent_ballot`）

`property=u31_publishes_independently_in_own_namespace_never_upstream`；12 项检查各带 `check_id` / `title` / `evidence_source` / `evidence_state` / `verified` / `basis`，证据状态是分类不是裁决：

| 检查 | 取证来源 | 核验内容 |
|---|---|---|
| C01 | `GOVERNANCE` | `upstream_vote_mechanism_participation=False`（M-00 唯一红线） |
| C02 | `GOVERNANCE` | `writes_upstream` / `writes_runtime` / `blocks_upstream` 均 `False` |
| C03 | `GOVERNANCE` | 到达层非门禁、非评分触发器、`non_gate`/`fail_open` 为真 |
| C04 | `GOVERNANCE` | 当前原型 `vote=False`、`adjudication=none`、无综合分/排名 |
| C05 | 入口源码 AST NAME/Attribute | 无等待/催办/派发/注册/网络/时钟 forbidden token |
| C06 | `GOVERNANCE` | `ordering=symbol_lexicographic_stable_not_ranking`（自身命名空间稳定顺序） |
| C07 | 入口源码文本 | 不 import `units`，只消费已发布输出/事实 |
| C08 | U31 契约 §三 | 票定义只读 `latest.json`；正式推荐票按 `STRONG_BOXES`（并发决议已收紧口径）、观察票独立计数；逐单元观察描述性 |
| C09 | 大蓝图 §48.6 | 权力边界「不干预上游任何评分机制、候选、票箱、策略、阈值、运行或调度」 |
| C10 | 大蓝图 / U31 契约 §二 | M-00「接到」与 M-13「每个单元独立、互相协同、互不干扰」 |
| C11 | `GOVERNANCE` | 注册/调度/部署恒为未发生、`owner_architecture_amendment_required=True` |
| C12 | 大蓝图 §48.6 | 双向语义：上游独立出票 + U31 自身命名空间独立评分 |

恒值：`upstream_vote_mechanism_participation=False`、`does_not_interfere_upstream=True`、`independent_namespace=u31_cross_unit_resonance_read_only_parallel_evidence_matrix`、`current_ballot_form=read_only_parallel_evidence_matrix_no_composite_score`、`final_ballot_form_implemented=False`。实测 **12/12 → `independent_ballot_verification_passed`**（`runtime-data` `7b2ee568` 只读快照、`/tmp/u31_seg129.json` 唯一入口产物）。

> **双负向**：验证通过的是「U31 独立出票、不干预上游」属性与注册准入证据链，**不等于** U31 已实现动态WHAT正式评分/特别推荐、已通过架构审查、已注册、已调度、已部署或已生产验收；反过来，`registration_verdict=not_adjudicated` 也不等于代码未合入候选分支、验证失败或违规。

## 四、注册准入证据链（`registration_readiness`）

14 个 gate 按 `gate_id` 字典序稳定输出（不是排名），各带 `evidence_source` / `evidence_tier` / `evidence_state` / `requires` / `basis`。证据状态取值：`evidence_observed` / `evidence_absent` / `declared_only_not_implemented` / `not_observed` / `not_adjudicated` / `unknown`（fail-open）。

| Gate | 实测状态 | 重启条件 |
|---|---|---|
| G01_architecture_direction | `evidence_observed` | §48.6确立独立职责/权力边界，§48.7确立两单元正式触发基础特别推荐 |
| G02_readonly_prototype_guards | `evidence_observed` | 只读原型 + 46 项守卫 + 全量测试 + 精确 HEAD CI |
| G03_m00_ticket_arrival | `evidence_observed` | 只读覆盖描述（实测 `10/30`）；不要求所有单元票齐，不是特别推荐/注册前置条件 |
| G04_dynamic_dimension_scoring | `declared_only_not_implemented` | §48.7 开放WHAT维度正式评分/资格验证、历史回放与样本外增量价值验收；旧四周期仅兼容映射 |
| G05_special_recommendation | `declared_only_not_implemented` | §48.7 两个不同合格业务单元正式触发即基础特别推荐；3+强化须理由互补/市场接受度/事实质量支持 |
| G06_dynamic_unit_discovery | `declared_only_not_implemented` | §48.7 动态纳入所有已注册合格单元（含 U32+） |
| G07_u08_safe_public_receipt | `declared_only_not_implemented` | §48.7 U08 白名单净化最小公共输出 |
| G08_replay_and_oos_validation | `not_observed` | 首版阈值历史回放与样本外验证 |
| G09_architecture_review | `not_observed` | §48.6 架构审查通过 |
| G10_m03_admission | `not_adjudicated` | M-03 四步准入核销（演进稿 §7） |
| G11_registry_entry | `evidence_absent` | Owner 单独批准注册后写 registry/PLANNED（本脚本永不代做） |
| G12_schedule_and_cron | `evidence_absent` | Owner 指定审核时点/调度组与 cron |
| G13_deployment | `evidence_absent` | 架构审查、注册与调度完成后的独立部署决策 |
| G14_natural_run_and_production | `not_observed` | 自然运行回执、真实行情验收与生产验收 |

**重启条件**：④ Owner 批准进入独立单元实现并指定审核时点/调度组；⑤ 文档化架构修订与 M-03 四步准入核销；⑥ 按§48.7独立实现“两单元正式触发基础特别推荐”、动态WHAT维度正式评分/验证、动态发现和U08安全公共回执；⑦ 强化层级/评分首版历史回放与样本外验证；⑧ 架构审查；⑨ 权威成分映射/消息发布时间/真实PIT K线；⑩ 四方规则接线、main母版/SYS-01、cron均为独立Owner决策。

## 五、云仓同步件

`API_MCP` 系列之外的独立注册准备层：`ai-cloud-workstation/data_interfaces/u31_registration_readiness.json`（`U31_REGISTRATION_READINESS_001`，`layer=cloud_vault_u31_registration_readiness_read_only`）、`U31_REGISTRATION_READINESS_SYNC_20270101.md`（人读权威件）、`data_interfaces/u31-registration-readiness-guards.test.mjs`（守卫，受既有 `data-interface-guards-ci.yml` 的 `paths: data_interfaces/**` 覆盖）、`docs/self_learning/2027-01-01-u31-registration-readiness-summary.md`。**云仓件不落地任何凭据、Header 值或内部代理地址，且 `registry_entry_created=false` 恒值不变**。

## 六、状态分层与不冒充

架构方向已确认 / 只读原型与守卫 / **独立选票可核验证（12/12）** / **注册准入证据链（14 gates）** / 契约与记录同步 / 精确 HEAD CI / 已合并 / 架构审查 / M-03 准入核销 / 动态WHAT维度评分实现 / 特别推荐 / 动态单元发现 / U08 安全公共回执 / 历史回放与样本外验证 / registry 注册 / 调度组与 cron / 部署 / 自然运行回执 / 真实行情验收 / 生产验收 **互不冒充**。

三条红线（M-00 / M-13 / 各原小单元与总框架红线）不变；U31运行时/适配器不得写入、控制或覆盖任何上游 `units/*` / `core/*` / `runtime-data`。跨单元集成PR可在对应单元责任人/协作约定下增加单元自有的只读声明元数据（如 `u31_eligibility_class`），但不得改变该单元评分、推荐、采集、发布或运行逻辑；该字段由单元声明、U31只读消费。不得改 `registry.py` / `PLANNED` / `run_group` / cron / U31入口与 `GOVERNANCE`恒值 / `ticket_arrival` / `summary`；不注册、不调度、不部署、不接线四方共享文件、不复活 #519 加权排序、不启用综合评分、不做真实API调用、不落地凭据。

## 七、验收命令

```bash
python3 ci/u31_independent_ballot_registration_verification.py --matrix <U31 入口 JSON> \
  --registry <云仓注册准备件 JSON> --format markdown
python3 tests/test_u31_independent_ballot_registration_verification.py -v   # current suite includes authoritative manifest tests
node --test data_interfaces/*.test.mjs                                      # 云仓
python3 -m unittest discover -s tests
python3 ci/xiaoyi_full_mode_preflight.py --root .
python3 ci/governance_manifest.py --check
```


## 八、权威注册表与调度快照（2027-01-02补充）

G11/G12不再仅依据治理声明中的 `registry_entry_created` / `scheduled` 布尔值。验证器只读调用 `ci.governance_manifest.build_manifest(root)`，从实际 `registry.py`、`ci/run_group.py`、`ci/snapshot.py` 等权威源构建快照，并核验：

- 单元ID唯一、清单数量与实际注册集合一致；
- `private` 必须为严格布尔值，私有单元与快照排除策略一致；
- U31是否存在于真实registry，以及其是否具有真实schedule映射；
- 源文件集合、manifest schema、consistency错误/警告和角色映射完整性。

权威manifest缺失、读取失败、重复ID、隐私字段类型错误或一致性校验失败时，G11/G12保持 `unknown`，不得回退到调用方声明或外部JSON。传入的 `--registry` readiness文档仅标记为 `provided_unverified_not_authoritative`，不能证明真实注册或调度。

即使权威快照观察到U31已注册，也只记录 `evidence_observed`；不创建/修改registry，不写PLANNED，不添加schedule/cron，不触发部署，不作准入裁决。验证通过、注册存在、调度存在、部署完成、自然运行和生产验收仍是彼此独立的状态。


## 2027-01-02当前main实现状态

U31的只读权威registry/schedule快照验证已由PR #571合入main，并通过当前main Core 3,328 tests / OK；治理manifest 29 units / 0 errors / 2 warnings。该验证仅观察真实注册/调度证据，不创建registry项、不写PLANNED、不添加cron、不部署。U31自身仍未注册、未调度、未部署、未生产运行。
