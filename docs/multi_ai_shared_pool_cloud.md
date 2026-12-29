# 多 AI 共享池 · 云仓落地契约（阶段5 第1项）

**规则ID**：MULTI_AI_SHARED_POOL_CLOUD_001
**建立日期**：2026-12-28
**上位规则**：`MULTI_AI_POOL_CONTRACT_001`（`docs/multi_ai_pool_contract.md`）、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`（`docs/multi_ai_comparison_safety_boundary.md`）
**导出工具**：`ci/multi_ai_pool_export.py`；**测试**：`tests/test_multi_ai_pool_export.py`

## 一、为什么需要云仓落地

- 本地共享池 `data/multi_ai_pool/recommendations.jsonl` 在 `data/` 下（`.gitignore` 排除），`ci/snapshot.py` 只同步 `data/units` 与 `data/shared_pool`，**不跨 workflow 持久化**，其它 AI 无法读到。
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
| 账号席位 | `ai_id`（现有）、`account_alias`（可选） | `ai_id` 是共享池稳定席位ID；别名仅用非敏感称呼，不记录邮箱、登录名、用户ID或凭据。 |
| 平台 | `platform` | 例如 `xiaoyi_work`；平台相同不代表底层模型相同或不同。 |
| 模型 | `model_provider`、`model_name`、`model_version`、`model_call_mode`、`model_identity_status` | 仅填平台明确披露或可核验的信息；Auto-Model 未披露实际模型时，身份状态写 `auto_unresolved` / `unknown`，不得从文风、评分或推荐差异反推。 |
| 上下文配置 | `context_profile_id`、`context_profile_version`、`context_isolation` | 只记录非敏感配置版本和隔离状态；不得写入完整记忆、原始自定义指令、私聊或个人资料。 |
| 任务配置 | `task_profile_id`、`task_profile_version`、`prompt_template_version` | 区分基准同题对照、反向挑战、风险审查等任务角色；角色不同不代表模型不同。 |
| 运行与数据 | `run_id`、`snapshot_id`、`data_mode`、`as_of`、`collected_at`、`source_refs` | 保留分析运行、数据快照、数据模式、信息截止时间、采集时间和可复核来源引用。 |

建议枚举：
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
