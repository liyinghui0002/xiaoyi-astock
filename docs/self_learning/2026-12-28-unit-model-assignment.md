# 单元-模型适配分配表（因材施教，阶段4 第4项）

**日期**：2026-12-28（22:00–22:25 第二十三段）
**基线**：main `0484e27e`

## 一、先去私仓找证据（不凭感觉分配）

- 私仓 ai-cloud-workstation 的 main 已不含 benchmark 文件（12-15 `01c26dd6` retire）→ 从 **git 历史** 读回：`reports/independent-model-benchmark-latest.md`（commit `ab093e5b`）、`data/independent_model_benchmark.jsonl`、`data/model_capability_assessments.jsonl`、`docs/model-capability-benchmark-baseline-v1.0.md`（`1c90db46`）。
- 实测排名（UTC 2026-12-13）：sf-qwen3-8b 85、sf-glm-4-9b 71、zhipu-glm-4-flash 33（均 4/4 完整）；sf-glm-z1-9b partial（超时）。
- baseline v1.0 明确：旧评分器未验证 finish_reason/身份字段 → **分数只作历史初筛，不得正式排名**。分配表按此标注限定。
- free-ai-resource-hub registry v1.2.0（41 条，enabled 6）：sf-glm-z1-9b + NVIDIA 5（developer）。

## 二、核对 xiaoyi-astock 现状

- 全仓 grep：**无任何 LLM 调用**（31 单元确定性计算）。所以"模型分配"是**未来候选路由建议**，不是已接入事实——文档必须写明"未接入生产、默认关闭"。

## 三、分配结论（谁擅长什么用什么）

- 策略单元解释 / 情报证据边界 → sf-qwen3-8b（85，证据边界维度最好）
- 复盘归纳 / 案例归类 / 代码审查 → sf-glm-4-9b（71，结构化稳）
- 通知格式整理 → zhipu-glm-4-flash（格式最强、数学弱 → 不做计算）
- 长文本研报 → 待实测，不分配
- 算术/评分/回测/行情 → **不分配模型**；交易决策 → **禁止任何模型**

## 四、"用错位置"的发现

1. registry 唯一 enabled 的常规候选 sf-glm-z1-9b 实测只有 partial，而实测最高的两个 enabled=false → 将来启用应按实测排名选路。
2. NVIDIA 5 条 enabled 属 developer 资格，不能当生产候选。
3. 一次性额度模型（hy4-flash 94.9% A股理解、GLM-5.4 6/6）分数高但不可持续，不分配。

## 五、困难与解决

- **benchmark 文件不在 main**：ERROR_BOX 记载"main 已不含旧 benchmark 文件，可从历史 commit 读取" → 用 `git log --all -- '*benchmark*'` 定位、`git show <commit>:<path>` 读回（本地 clone 2918 commits 完整）。
- **找不到"排名记录"的路径**：free-ai-resource-hub 只有 13 文件（无 benchmark）；a-share-independent-system 只有 MODEL_ROUTING_ARCHITECTURE → 逐仓排除后确认在 ai-cloud-workstation 历史。
- **"模型分配"容易写成已接入**：明确先 grep 证明 xiaoyi-astock 无 LLM 调用，再把分配表定位为"候选路由建议/未接入/默认关闭"，避免夸大。

## 六、成功案例

- 741 tests OK；4 条静态守卫（文档条款、blueprint 引用、units 无模型调用路径、首选/备选列无一次性/Cloudflare 模型）。
- 可复用：**从 git 历史找回已归档的证据**（`git log --all -- <path>` + `git show`）；"分配表"必须绑定"准入过滤 + 边界 + 启用前置"，否则会变成变相启用。
