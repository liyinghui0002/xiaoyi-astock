# U31 显式理由关系登记表契约

- Contract ID: `U31_REASON_RELATION_REGISTRY_V1`
- Consumer: U31 唯一只读推荐入口
- 状态：候选研究能力；默认关闭，不构成生产级语义认证。

## 1. 目的

现有 `core/u31_reason_fusion.py` 负责原始理由保真、规范化精确文本去重和显式 reason_type 多样性统计。它不把不同 reason_type 自动解释为互补，也不从自然语言相似度推断语义。

本契约增加一个可选登记表，显式声明两个 reason_type 之间的候选关系。它只将声明映射应用到当前标的的公开理由行，不修改上游输出。

## 2. 登记表结构

```json
{
  "contract": "U31_REASON_RELATION_REGISTRY_V1",
  "version": "candidate-v1",
  "relations": [{
    "relation_id": "capital-price-candidate",
    "relation_kind": "complementary",
    "reason_types": ["capital_flow", "price_response"],
    "rationale": "研究者声明的候选关系说明",
    "evidence_refs": ["docs/evidence-or-review-record.md"],
    "status": "candidate"
  }]
}
```

- `relation_kind` 仅允许 `complementary` 或 `conflicting`。
- 每条关系必须有两个不同的 reason_type、非空 rationale 和非空 evidence_refs。
- 同一 relation_id 或同一关系对不得重复登记。
- 目前只接受 `status=candidate`。自报 `reviewed/validated` 会被拒绝，避免把登记者自我声明当作可信审查。

## 3. 匹配规则

- 必须由上游公开输出显式提供 `reason_type`，且状态为 `provided`。
- 每条参与关系匹配的票行必须满足 `public_output_qualified=true`；字段缺失或为false均排除，并在结果中计数。只带reason_type/reason_id但缺正式理由、或未通过公开票行schema资格的元数据观察，不能形成支持/反对关系候选。
- 必须来自两个不同的 unit_id；同一单元多条理由不能形成跨单元关系。
- 互补候选：登记的两个 reason_type 都以显式 `stance=support` 出现。
- 冲突候选：登记的两个 reason_type 分别以显式 `support` 与 `oppose` 出现。
- 没有登记映射、理由类型缺失、stance不合或结构无效时，不推断关系。

## 4. 绝对不代表

关系匹配仅表示“登记表声明的候选关系在当前公开理由行中同时出现”。它不证明：
- 自然语言语义相似、真正互补或真正冲突；
- 两个 unit_id 是合格、独立的业务单元；
- reason_id 是事实ID，或两个理由引用独立事实；
- 供应商、采集器、原始来源或底层事实相互独立；
- 登记人身份可信、引用证据已读取或证据正文真实；
- 关系已通过历史回放、样本外验证或漂移检验。

所有输出恒定保留 `semantic_*_verified=false`、`source_independence_verified=false`、`reviewer_identity_verified=false`、`evidence_body_verified=false`、`score_calculated=false`、`ranking=false`。

## 5. 接入与安全边界

- 唯一入口仅在调用方显式提供 `--reason-relation-registry-json` 时附加 `declared_reason_relations`。
- 未提供时，原有报告结构与推荐候选决策保持不变。
- JSON/契约无效时返回 `invalid_registry`，不阻断基础两单元触发判断，也不改变风险审核状态。
- 不写回上游、不参与正式票数、不更改U31综合分/排序、不注册/调度/部署。
- U08私有数据仍由现有矩阵读取边界排除；本模块不增加任何私有输入路径。

## 6. 验收

- 独立纯函数测试覆盖缺省、显式互补候选、显式冲突候选、同单元去重、缺失reason_type、非法/重复登记表、伪造reviewed状态拒绝、确定性和无上游写入标记。
- 唯一入口集成测试覆盖缺省兼容、候选关系只读附加和损坏JSON fail-closed。
- 精确HEAD Core/U27/U28/Freshness CI必须重新运行；旧HEAD测试回执不得复用。
