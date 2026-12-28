# 单元-模型适配分配表（因材施教）

**规则ID**：UNIT_MODEL_ASSIGNMENT_001
**建立日期**：2026-12-28（阶段4 第4项）
**依据来源**：私仓 `liyinghui0002/ai-cloud-workstation` 历史模型实测记录 + `liyinghui0002/free-ai-resource-hub` registry v1.2.0
**静态守卫**：`tests/test_model_assignment.py`

## 一、当前状态（先看边界）

- **xiaoyi-astock 当前无任何 LLM 调用**：全部 31 个单元为确定性计算（行情/资金/评分/回测/公告解析），无模型 API 调用路径。
- 模型只允许做**解释、归纳、检索审查、异常辅助**；不得参与评分、阈值、下单、投票或覆盖单元结论。
- 本表是**候选路由建议**：未接入生产、默认关闭；真实启用需 Owner 单独批准 + 复测。

## 二、实测依据（历史初筛，非正式排名）

来源：ai-cloud-workstation 历史 commit（`ab093e5b` `reports/independent-model-benchmark-latest.md`，UTC 2026-12-13T14:27）。

| 名次 | 模型 | 平台 | 免费类型 | 得分 | 完整答题 | 备注 |
|---:|---|---|---|---:|---|---|
| 1 | sf-qwen3-8b | 硅基流动 | permanent | 85/100 | 4/4 | 大陆已验证；registry enabled=false |
| 2 | sf-glm-4-9b | 硅基流动 | permanent | 71/100 | 4/4 | 大陆已验证；enabled=false |
| 3 | zhipu-glm-4-flash | 智谱 | permanent | 33/100 | 4/4 | 格式维度强、数学弱；enabled=false |
| — | sf-glm-z1-9b | 硅基流动 | permanent | 57（partial） | 否（超时） | registry 唯一 enabled 的常规候选 |
| — | NVIDIA 5 条 | NVIDIA NIM | developer | — | 否（503/超时） | 仅限隔离开发测试，不做生产 |

**重要限定**：`docs/model-capability-benchmark-baseline-v1.0.md`（ai-cloud-workstation）明确：旧版评分器未验证 finish_reason、题面与评分契约不一致、响应身份字段不完整，旧分数**只作历史初筛，不得用于正式排名**。本表据此仅作"倾向性参考"，不作能力定论。

## 三、准入过滤（本表只列可用候选）

| 条件 | 处理 |
|---|---|
| permanent / periodic 且 mainland 已验证 | 可列入候选 |
| 一次性额度（one_time，如混元 hy4-flash、GLM-5.4） | 排除 |
| Cloudflare Workers AI | 排除（用户明确排除） |
| mainland unverified（Groq / OpenRouter / ModelScope / 讯飞 / Gemini 等） | 暂不列入 |
| NVIDIA developer 5 条 | 仅隔离开发测试，不作生产分配 |

## 四、分配表（谁擅长什么就用它做什么）

| 小单元 / 任务 | 能力需求 | 首选 | 备选 | 依据 | 边界 |
|---|---|---|---|---|---|
| U01–U07 策略单元解释文本（理由/风险/失效条件） | 中文指令遵循、A股语境 | sf-qwen3-8b | sf-glm-4-9b | 实测 85 第一、4/4 完整 | 只写解释，不参与打分/排序 |
| U10/U12 情报摘要与证据边界 | 证据边界、来源引用 | sf-qwen3-8b | sf-glm-4-9b | 证据边界维度表现最好 | 不得编造来源；未知保持 UNKNOWN |
| U24/U25 复盘归纳（周/月） | 长文本、结构化输出 | sf-glm-4-9b | sf-qwen3-8b | 实测 71 第二、结构化稳 | 不改阈值/权重 |
| U26 案例归类辅助 | 结构化 JSON 稳定 | sf-glm-4-9b | — | 结构化输出稳定 | 不自动改写策略 |
| U27 通知/简报格式整理 | 格式整理、JSON schema | zhipu-glm-4-flash | sf-glm-4-9b | 格式维度最强、数学弱 | 不做任何数值计算 |
| U29 风险观察归纳 | 审慎、证据边界 | sf-qwen3-8b | — | 证据边界维度 | 观察信号 ≠ 财务造假认定 |
| 代码审查 / CI 辅助 | 代码理解 | sf-glm-4-9b | nvidia-nemotron-3-ultra-550b（仅开发测试） | 待复测 | 不自动合并、不改安全规则 |
| 长文本研报/年报归纳 | 长上下文 | 待实测（N/A） | — | 无实测数据 | 不分配 |
| 算术/评分/回测/行情/资金计算 | — | **不分配模型** | — | 架构原则：程序负责确定性计算 | — |
| 交易决策/下单/投票/覆盖单元结论 | — | **禁止任何模型** | — | 只提示不下单 | — |

## 五、"用错了位置"的当前发现

1. **唯一 enabled 的常规候选 sf-glm-z1-9b 实测只有 partial（超时）**，而实测 4/4 完整且分数最高的 sf-qwen3-8b / sf-glm-4-9b 在 registry 中 `enabled=false`——**若将来启用模型顾问，应按实测排名选路，而不是沿用旧的 enabled 标记**。
2. NVIDIA 5 条 enabled 但属 developer 资格（仅隔离开发测试），**不应被当作生产候选**——已在 TASK_SYSTEM_PROGRESS_BOARD 登记，本表再次明确。
3. 一次性额度模型（混元 hy4-flash A股理解 94.9%、GLM-5.4 通用 6/6）历史备注分数高，但**额度不可持续，不得作为长期分配**。

## 六、启用前置条件（缺一不可）

1. Owner 明确批准启用模型顾问 + 指定 provider/route；
2. 复测（同题、同参数、含 finish_reason/响应身份核验）；
3. 只传公开市场摘要，不传 U08 持仓/私有数据/凭证；
4. 失败 warning-only，不阻断单元运行；
5. 输出标注"模型辅助，非交易建议"。

## 七、守卫

| 守卫 | 位置 |
|---|---|
| 本表存在 + 关键条款 | `tests/test_model_assignment.py` |
| 无 LLM 调用路径（当前架构） | 同上（断言 units/ 无 model/llm provider 调用） |
| 分配表不出现一次性/Cloudflare 模型 | 同上 |
