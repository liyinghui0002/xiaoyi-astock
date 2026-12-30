# 多 AI 共享池 · 云仓落地契约（阶段5 第1项）

**规则ID**：MULTI_AI_SHARED_POOL_CLOUD_001
**建立日期**：2026-12-28
**上位规则**：`MULTI_AI_POOL_CONTRACT_001`（`docs/multi_ai_pool_contract.md`）、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`（`docs/multi_ai_comparison_safety_boundary.md`）
**导出工具**：`ci/multi_ai_pool_export.py`；**测试**：`tests/test_multi_ai_pool_export.py`

## 一、为什么需要云仓落地

- 本地共享池 `data/multi_ai_pool/recommendations.jsonl` 在 `data/` 下（`.gitignore` 排除）。当前 `ci/snapshot.py` 已有可选 `_stage_multi_ai_pool` 中转逻辑，但它只在本地源文件存在且通过校验时才会写入 `runtime-data/data/multi_ai_pool/`；截至2026-12-30当前runtime-data HEAD `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`，该目录不存在，**尚无非零记录同步回执**。该同仓runtime-data中转也不等于向外部 `ai-cloud-workstation` 自动写入。
- 云仓 `ai-cloud-workstation` 是多 AI 共同可读的长期资料仓：把推荐记录落到 `shared_pool/`，多模型结果对比才有真实数据源。
- 本契约只规定**共享池文件位置、字段与边界**；不改变主系统任何单元行为、评分、阈值或通知。

## 二、云仓共享池位置与格式

| 路径（ai-cloud-workstation） | 内容 |
|---|---|
| `shared_pool/README.md` | 共享池契约（成员、字段、边界、写入方式） |
| `shared_pool/recommendations.jsonl` | 结构化推荐（一行一条，append-only，幂等键 ai_id+unit_id+data_date+symbol+box） |
| `shared_pool/<ai_id>_<data_date>.md` | 该 AI 当日推荐可读版（含理由、风险、边界声明） |

JSONL 字段（与 `core/multi_ai_pool.py` 一致，另加 `reason`）：

`ai_id` / `unit_id` / `data_date` / `symbol` / `name` / `box` / `score` / `model` / `rule_version` / `created_at` / `reason`

- `ai_id`：`^[a-z0-9][a-z0-9_-]{1,31}$`；首批成员 `xiaoyi1`（小艺1，小艺Work）。
- `unit_id`：`^u\d{2}_[a-z0-9_]+$`，**`u08_position_t` 一律拒绝**。
- `symbol`：`^(sh|sz|bj)\d{6}$`；`box` ∈ recommend/candidate/watch/pending。
- `reason`：≤200 字，单行；描述公开事实依据，不得写买卖指令/收益承诺。

## 三、硬边界

1. **不构成买卖建议**：全部记录只作多模型对比与自我升级参考。
2. **不写 U08 私有数据**、不写持仓/成本/凭证/token/secret 等字段（导出工具白名单已过滤）。
3. **不投票、不覆盖**主系统单元输出或评分/阈值；不写 U27 outbox、不推通知。
4. **不联网、不自动写云仓**：`ci/multi_ai_pool_export.py` 只读导出文本，云仓写入由人工/授权流程完成。
5. 云仓是**私有仓**，但仍按"最小必要字段"落盘；不放原始聊天文本、不放自由观点长文。

## 四、写入流程

1. 本地（或经 `core.multi_ai_pool.append_recommendation`）产生记录：`data/multi_ai_pool/recommendations.jsonl`。
2. 只读导出：`python3 ci/multi_ai_pool_export.py --ai-id xiaoyi1 --format jsonl`（或 `--format md`）。
3. 人工审核后追加到云仓 `shared_pool/recommendations.jsonl`，并写当日可读版 `shared_pool/xiaoyi1_<date>.md`。
4. 对比：`ci/multi_ai_compare_audit.py` 读本地池与主系统公开输出做一致性对比（只读）。

## 五、当前成员与状态（as_of 2026-12-29）

| ai_id | 名称 | 模型 | 状态 |
|---|---|---|---|
| `xiaoyi1` | 小艺1（小艺Work） | 小艺 Work（Auto-Model） | 已加入：首批 2026-12-28 推荐已写入云仓 `shared_pool/` |
| `xiaoyi_duck` | 小艺鸭子（小艺Work） | 小艺 Work（Auto-Model） | 已加入（2026-12-29，Owner 指定）：云仓成员表已登记（`becdef8d`），首批 2026-12-28 推荐 77 条已写入云仓（`bae3f609`，`xiaoyi_duck_2026-12-28.md`） |

- 真实身份认证入口仍未实现（沿用 `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001` 五道安全门）；本批为 Owner 授权下的人工写入，不声称已开放自动化外部写入。

## 六、多账号身份与比较元数据（契约提案，尚未启用）

本节承接 `CAP-MAI-ACCOUNT-DIVERSITY` / `MAI-ACCOUNT-001`。目标是支持未来增加多个小艺 Work 账号及其他平台参与席位；**本节只定义后续可选元数据，不代表当前 JSONL 写入器、导出器、校验器或云仓记录已经支持这些字段。** 现有字段与幂等键保持兼容，不追溯改写首批历史记录。

### 6.1 身份分层

| 层级 | 建议字段 | 语义与约束 |
|---|---|---|
| 账号席位 | `ai_id`（现有）、`account_label`（建议统一字段名） | `ai_id` 是共享池稳定席位ID；`account_label` 仅用非敏感称呼，不记录邮箱、登录名、用户ID或凭据。旧 `account_alias` 可作为历史兼容别名，不要求立即迁移。 |
| 平台 | `platform` | 例如 `xiaoyi_work`；平台相同不代表底层模型相同或不同。 |
| 模型 | `model_provider`、`model_name`、`model_version`、`model_call_mode`、`model_identity_status` | 仅填平台明确披露或可核验的信息；Auto-Model 未披露实际模型时，身份状态写 `auto_unresolved` / `unknown`，不得从文风、评分或推荐差异反推。 |
| 上下文配置 | `session_scope`、`context_profile_id/version`、`context_isolation` | 记录非敏感会话/上下文范围及版本；不得写入完整记忆、原始自定义指令、私聊或个人资料。 |
| 任务配置 | `task_profile_id/version`、`prompt_version`、`policy_version` | 区分基准同题对照、反向挑战、风险审查等任务角色及指令/策略版本；角色不同不代表模型不同。 |
| 运行与数据 | `run_id`、`snapshot_id`、`data_mode`、`as_of`、`collected_at`、`source_refs` | 保留分析运行、数据快照、数据模式、信息截止时间、采集时间和可复核来源引用。 |

建议枚举：
- `inference_mode`: `local_verified` / `hosted_api` / `platform_managed` / `auto_unresolved` / `unknown`；本地部署不是参与资格的必要条件，云端/平台托管模型只要真实调用和运行证据可核验，也可参与。
- `model_call_mode`: `fixed` / `auto` / `unknown`。
- `model_identity_status`: `verified` / `platform_declared` / `auto_unresolved` / `unknown`。
- `context_isolation`: `isolated` / `shared` / `unknown`。
- `data_mode`: `post_close_historical` / `live_intraday` / `replay` / `unknown`。
- `peer_output_visibility`: `blind` / `visible_before_run` / `unknown`（如未来加入该字段，用于确认是否提前看过其他席位结论）。

### 6.2 可比性与独立性判定

每批比较至少区分：
1. **账号席位不同**：由不同 `ai_id` 证明，只说明提交账号不同。
2. **模型身份不同**：仅在模型提供方/名称/版本有可靠证据时成立；否则为 `unknown`。
3. **上下文独立**：需记录上下文是否隔离、是否提前可见其他席位输出；未知时不宣称盲测。
4. **任务可比**：基准对照应尽量使用相同任务模板版本；角色挑战任务另组统计。
5. **数据可比**：优先同一 `snapshot_id`；否则需证明股票池、字段、数据截止时间和来源口径已对齐。
6. **时间模式**：盘后历史、盘中实时和历史回放必须分层统计，不得混为同一种能力证据。

仅当证据满足对应条件时，报告才可使用“同模型不同账号”“不同模型独立推演”“同快照盲测”等表述。否则应写“多账号结果比较；模型/上下文/盲测条件未验证”。

### 6.3 质量评估，不按账号数投票

- 对每个席位分别统计共识、分歧、独有候选、反向证据、风险发现、来源质量和后续表现。
- 对候选按可用交易日跟踪 T+1/T+3/T+5/T+10；样本未成熟、行情缺失或数据口径不一致时标记 pending/unknown。
- 按市场环境、数据模式、任务配置和模型身份状态分层，避免盘后历史样本与盘中实时样本混算。
- 不以多数票裁决，不因账号数量增加席位权重；评估结果不自动修改主系统单元评分、策略、阈值、调度或通知。

### 6.4 兼容迁移与当前状态

- 当前基础 JSONL 字段、导出工具和幂等键维持不变；旧记录的 `model` 仅保留原始声明标签，不视为已核验的底层模型身份。
- 上述字段须先经字段级 schema、白名单、隐私/DLP、U08隔离、只读/写入权限和隔离测试审查，再另行批准实现；未完成前不向生产或公开 runtime-data 接入。
- `xiaoyi1` 与 `xiaoyi_duck` 当前均登记为小艺 Work（Auto-Model）；可确认是两个账号席位，实际底层模型身份未知。首批记录为盘后历史公开输出整理，不能证明盘中实时监控或实时资金/盘口能力。
- 本节是未来元数据契约提案，不代表当前历史记录已补齐模型身份、上下文隔离、盲测或后续预测表现字段。




## 七、独立推演与推荐来源隔离（硬规则提案，尚未启用）

**规则ID**：`MULTI_AI_INDEPENDENT_INFERENCE_001`；关联 `MAI-ACCOUNT-002`。本节是目标契约，不代表现有共享池已具备输入/输出隔离或本地模型编排能力。

### 7.1 两类数据分层

- **共享输入（facts / rule pack）**：只放经批准的公共事实和数据快照、来源引用、时间戳/数据日期、质量标记，以及U01–U29（29个单元）的规则定义、适用条件和版本。
- **共享输出（recommendations）**：只放各参与席位完成独立分析后提交的结构化候选与证据摘要。
- 其他AI的候选名单、排序、评分、理由、共识结果属于输出，不得进入独立推演的输入包。席位先锁定自己的结果，之后才能揭盲比较。

### 7.2 每个参与席位的强制流程

1. 在自己的隔离沙箱克隆代码/规则；克隆只为代码协作，不代表继承云仓推荐。
2. 从共享输入层读取同一 `snapshot_id`、数据截止时间和规则版本；缺失或过期数据必须显式标记。
3. 按U01–U29各单元职责与适用条件，调用该席位实际可用的模型/推理服务独立分析。适用性不满足的单元标记 not_applicable，不得伪造运行。
4. 生成本席位独立结果，保留输入快照、来源、模型/推理环境、运行ID、规则版本和生成路径。
5. 先锁定/提交自己的输出，再开放其他席位结果进行共识、分歧、反向证据和后续表现比较。

禁止把云仓已有77条历史推荐直接作为新一轮输入或候选答案；禁止只运行把主系统输出转写成参与账号ID的emit流程，就标记为独立模型推演。历史输出抽取可以保留为单独的基准/导入来源类别，但不得混入独立推演样本。

### 7.3 模型与推理环境如实标记

建议增加 `inference_mode`：`local_verified` / `hosted_api` / `platform_managed` / `auto_unresolved` / `unknown`；增加 `generation_provenance`：`independent_inference` / `main_system_output_extraction` / `manual_import` / `peer_derived` / `unknown`。只有沙箱内真实部署运行且有可复核模型标识、版本、run_id与运行证据，才能标记 `local_verified`。账号不同不等于本地模型不同；小艺 Work Auto-Model 不可擅自标成本地模型。

### 7.4 历史77条记录和盘后/盘中边界

当前77条历史记录保留原始生成来源与日期，定位为盘后历史公开输出整理/候选资料；不能因为其存放于云仓或被各沙箱克隆，就认定为云仓自行选股或参与账号独立推演。来源无法确认时标记 `provenance_unknown`，不得追溯伪装为独立结果。盘后历史、盘中实时、历史回放分别统计。

### 7.5 权限和验收

代码克隆、共享事实读取、推荐输出写入是三种不同权限；克隆不自动授予全部共享数据或生产写入权限。沿用现有白名单、append-only、幂等、U08隔离、隐私/DLP和人工/授权写入安全门。实现验收至少要证明：输入包不含同批他人推荐；29单元规则版本与适用性有回执；每席位有独立run_id和数据快照；推理环境/模型身份不夸大；输出在揭盲前锁定；历史导入与独立推演分类统计。未经另行批准，不自动接入生产或更改现有JSONL。


## 八、新AI席位接入与启动识别（bootstrap契约提案，尚未接线）

**规则ID**：`MULTI_AI_PARTICIPANT_BOOTSTRAP_001`；关联 `MAI-ACCOUNT-003`。

1. **唯一发现入口**：新席位沿用小艺仓根目录 `AGENTS.md` → `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` → `ci/xiaoyi_full_mode_preflight.py` 现有启动链；不得新建平行入口。启动链应定位本契约、独立推演规则、共享池规则、安全边界、蓝图、一览表和U01–U29职责。
2. **身份先登记、默认只读**：新席位使用稳定 `ai_id`。未登记或无法通过可信身份核验时标记 `UNREGISTERED / READ_ONLY`；不得仅凭请求中自报的ai_id开放共享池写入。
3. **任务级新鲜度**：每次领取任务时读取当前 `snapshot_id`、`data_mode`、`as_of`、29单元规则版本、适用单元范围和来源清单；不能永久复用启动时的旧数据快照。
4. **盲输入**：启动/任务输入包只含获准公共事实与规则；排除77条历史推荐及其他席位当批候选、评分、理由、排序和共识结果。历史样本只用于明确标注的回放/对照任务。
5. **独立执行与先锁定**：席位在自己的隔离环境调用实际模型；先锁定自己的结果，再允许揭盲比较。没有模型运行证据时如实标记unknown，不得声称本地模型。
6. **写入按权限分层**：代码克隆、事实读取、推荐写入是不同权限。未通过既有身份认证、字段schema、DLP、U08隔离和Owner批准时，只能保留隔离结果，不得写生产/公开共享池。
7. **复用跨AI bootstrap而非重复造轮子**：中央云仓的 `cloud-vault/AI_AGENT_BOOTSTRAP.md` 可作为未来版本化文档清单/Blob核验模式的参考；其当前状态是生产部署和真实AI连接尚未验收，不是本项目已经可调用的服务，也不能唤醒休眠AI。

**当前接线状态**：业务仓已有 `AGENTS.md`、全模式启动自检和本地preflight，但本条 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 尚未接入这些真实调用入口；也未接入任务领取、席位身份认证或自动写入。文档存在不等于自动生效。后续按 `MAI-ACCOUNT-003` 逐层接线并在最终HEAD验证。


## 九、多 AI 意见记录与可追溯扩展（设计提案，未启用）

本节把“所有AI都能发表意见”落实为安全的贡献类型与来源字段设计。它不代表当前JSONL、写入器、导出器、身份认证或自动写回已支持这些字段。

### 9.1 贡献类型与独立性状态

- `contribution_type`：`candidate` / `recommendation` / `risk_challenge` / `evidence_addendum` / `alternative_hypothesis` / `validation_report` / `review_response`。
- `generation_provenance`：`independent_inference` / `main_system_output_extraction` / `manual_import` / `peer_derived` / `unknown`。
- `independence_status`：`INDEPENDENT` / `NON_BLIND` / `COPIED_REFERENCE` / `UNVERIFIED`。
- `peer_output_visibility`：`blind` / `visible_before_run` / `unknown`。
- 运行来源字段：`contribution_id`、`account_label`、`session_scope`、`provider`、`model_id/version`、`prompt_version`、`policy_version`、`run_id`、`snapshot_id`、事实版本/SHA、规则版本、来源引用、锁定时间、写入授权和消费引用。

`INDEPENDENT` 必须由真实运行、盲输入、事实/规则版本、来源引用和输出锁定证据共同支持；AI自述、改写措辞或仅有账号差异都不够。原样搬运其他席位名单/评分/理由必须标记 `COPIED_REFERENCE`，不能冒充独立推演。模型调用可以是本地、hosted API或平台托管；必须按真实运行环境记录，不强制本地模型。

### 9.2 意见并存与后续评价

- 同一标的/单元允许不同席位的意见并存；append-only，不静默覆盖，不自动投票或形成系统定论。
- 对比层展示共识、分歧、独有证据、反向质疑和未知项；协同意见不替代U01–U29单元正式结论。
- 对候选和风险提示按事先声明的基准、观察窗口和来源跟踪T+1/T+3/T+5/T+10或适用期限；未成熟/缺失/不可比样本保持pending/unknown。模型、账号和任务配置分层评价，不因单次结果自动改策略。

### 9.3 权限与启动阶段

代码读取、公共事实读取、隔离区意见生成、共享池追加、单元正式输出、生产通知/交易分别授权。未登记席位可在自己的隔离区形成意见，但保持 `UNREGISTERED / READ_ONLY`；通过真实身份认证且获准范围后，才可按字段白名单追加结构化记录。启动链需分别回执：宿主启动、规则加载、身份验证、任务领取、快照注入、独立推演、结果锁定、授权写回。仓库文档、静态注册、PR/Issue均不能唤醒AI或证明AI已运行。

### 9.4 业务边界

协同层可以补充证据、提出不同意见、反向质疑和跟踪后续表现；不能覆盖单元正式结论、修改业务评分/阈值/策略、写U08私有持仓、触发U27通知或自动交易。现有公开文本边界和五道安全门继续有效；本节不放宽写入权限。

## 十、U26逐单元意见账本与共享池分层（PR #57复核后补充）

| 数据层 | 现行/候选位置 | 可承载内容 | 当前状态与边界 |
|---|---|---|---|
| 公共事实输入 | 已授权事实/快照与U01–U29规则 | 公共事实、来源、时间、质量和规则版本 | 只读；排除同批其他AI输出 |
| 结构化共享结果 | 私有云仓 `shared_pool/recommendations.jsonl` | 白名单候选/推荐摘要、有限理由码/来源 | 现有契约；不存原始长篇意见或聊天 |
| U26逐单元研究意见 | PR #57候选 `data/units/u26_learning/multi_ai_selection_pool.jsonl` | AI×unit研究输出、反向意见、证据和比较关联 | 未进入当前main；不得把它误称为已部署的私有云账本 |

**PR #57选择性复用审查（非合并）：** PR #57的历史候选包含 `core/ai_feedback.py`、U26逐单元比较和测试；其历史代码SHA `ed76e54b0ad6e5bf9b6b7ccf236e82a020e41b45` 的 Run `51347196026` / Job `158633204128` 为SUCCESS，但当前PR HEAD `2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb` 相对main 123 ahead / 1223 behind，不能整支合并。当前main的U26快照白名单仅含 `cases.jsonl`；PR #57曾增加两份AI意见账本到runtime-data快照，而xiaoyi-astock仓库为public，runtime-data分支同样公开可读，因此不得原样移植该快照白名单。

此外，PR #57中的 `authenticated_ai_id` 只是可信适配器传入参数，不是远端身份认证；`raw_opinion` 虽限制长度并检查部分结构化敏感字段名，但没有证明自由文本已通过语义DLP/凭据检测。故不得把该候选称为已认证、已隔离或可直接生产复用。

**后续约束：** 完整AI意见先保留在各席位自身隔离区；如需跨席位持久化，必须先建立真实受控的私有存储与访问授权，完成自由文本DLP/脱敏、身份认证、schema/幂等/U08隔离和快照对齐验证。云仓结构化推荐池继续保持最小字段，不新增raw_opinion自由文本。此节是架构审查与复用约束，不代表已经实现或批准任何写入/部署。


## 十一、2026-12-30｜自动化与真实运行回执复核

- **同仓runtime-data中转**：`ci/snapshot.py`包含可选`_stage_multi_ai_pool`，`.github/workflows/scheduled-run.yml`会在分组运行后执行snapshot save；但当前runtime-data HEAD `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`的目录树没有`data/multi_ai_pool/`，故没有非零共享池中转证据。该功能不等于外部云仓自动写入。
- **外部云仓实际数据**：`ai-cloud-workstation`当前`shared_pool/recommendations.jsonl`共154条（xiaoyi1 77、xiaoyi_duck 77）；README将其来源标记为`main_system_output_extraction`，只能视作主系统输出抽取，不是独立推演。
- **每日反馈**：2026-12-30反馈文件在计划08:30(+08)首个调度窗口前已提交，状态`no_pool_data`；index仍为`daily_automation_effective=false`、`records_today=0`。任务ID 22163013在当前Automations连接范围不可访问，故自动首跑保持UNKNOWN，不把手工写回当自动执行。
- **U26账本边界**：U26案例学习已有afterhours/watchdog自然运行和cases.jsonl持久化；但当前runtime-data U26目录没有`multi_ai_selection_pool.jsonl`/`multi_ai_comparisons.jsonl`，不能据此宣称多AI比较账本已运行。
- **工具边界**：`ci/multi_ai_pool_export.py`只读；`ci/multi_ai_xiaoyi1_emit.py`默认dry-run；每日反馈/比较审计没有仓库定时workflow调用。云仓写入仍是单独授权动作。
