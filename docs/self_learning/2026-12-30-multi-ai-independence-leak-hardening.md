# 自我学习档案：多 AI 独立性泄露通道收口（段 104）

- **规则**：`MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001`
- **日期**：2026-12-30 22:23–22:3x +08
- **触发**：Owner「全部跟进优化修复」，承接段 98 后对「互相泄露推荐票 / 是否必须只能用自己本地大模型推演」的只读排查。

## 一、困难（先对账才发现的前提变化）

开工时本地主仓 `main...origin/main [behind 22]`、云仓 `[behind 2]`。若直接基于本地 HEAD 建分支，会与段 99–103 的并发成果冲突。回读远程后确认：其他会话已推进 §47 轻量中央协调治理、§48 三方案对比草图、U27 报告窗口豁免与 12-30 补发、G1 只读交付链状态表 `ci/delivery_chain_status.py`。**先同步到 `d4332eae` / `7a275ba5` 再动手**，并确认 G1 已实现「只读状态表」这一形态，因此本段不重复造治理视图。

## 二、解决思路：把 4 条排查结论拆成 4 种不同性质的处置

排查结论不是 4 个「待开发功能」，混在一起做必然越界：

| 结论 | 性质 | 处置 |
|---|---|---|
| Q1 共享池全席位可读、无物理输入隔离 | 设计现实 + 架构能力缺口 | 不宣称隔离；架构四项 UNKNOWN（R4） |
| Q2 不是本地大模型、不要求身份已核验 | 口径问题 | 契约固化 `platform_managed` 口径，禁止称本地（第三节） |
| Q3 阶段任务「核对变继承」 | 授权面过大，可定点收紧 | R1 阶段任务纯跟进、不追加推荐 |
| Q4 可见性标注只在文字里、C 类不落池 | 可观测性缺口，但 schema 变更越界 | R2 只读对账视图 + R3 首跑清单，不动 schema |

关键判断：**Q3 是唯一能靠改 prompt 真正修掉的缺陷**；Q1/Q4 的根因（物理隔离、C 类落池）都需要 Owner 单独授权 + 五道门，不能用文档或 prompt 假装已解决。所以本段把「全部跟进」落实为「能修的修掉，不能修的如实钉成 UNKNOWN 与重启条件」，而不是把所有项都包装成已完成。

## 三、解决办法（可复用做法）

1. **只读 fail-open 审计脚本**：`ci/multi_ai_independence_leak_audit.py` 复用 `ci/multi_ai_compare_audit.py::INDEPENDENCE_CLASSES` 四态单一语义源，纯函数 `build_audit(rows, docs=, data_date=)` + 只读 loader，缺文件/坏 JSON 降级 `missing`/`unknown`，`adjudication` 恒 `none`。与段 102 G1 同风格，避免第二套比较器。
2. **双负向守卫**：既不伪造成功（不得把 `NON_BLIND` 报成 `INDEPENDENT`、不得把同源抽取当共识证据、不得把声明顺序说成揭盲已核验），也不伪造失败（缺声明只记 `partial`/`missing`、不判违规、不崩溃）；静态守卫同时断言脚本无写操作、无 `run_now`/dispatch、C 类不落池文本与架构 UNKNOWN。
3. **口径防混算**：排查结论里「51 个 symbol 完全重叠」是 154 条同源抽取的跨日期 symbol 集合重叠；脚本 `cross_seat_overlap` 测同 `data_date` 下不同 `ai_id` 交集，真实冒烟为 0。若不写清这一点，下一轮很容易把两个口径相加得出错误泄露结论。
4. **六任务 prompt 口径收紧**：按 Owner 授权只改 prompt 文本，不改 cron/名称/status/触发器/`createdBy`；写后用 `automation_get` 回读复核。

## 四、验证与状态分层

- 真实 160 条冒烟：154 同源、51 symbols、`independent_eligible_rows=0`、`counts_are_consensus_evidence=False`、同日跨席位重叠 0、可见性声明 `partial`、架构四项 UNKNOWN、`adjudication=none`。
- 全量单测、preflight、workflow paths、manifest、精确 HEAD CI、合并回执、云仓资料权威回写逐项验收（数字见 PROGRESS 第一百零四段）。
- **状态分层**：契约已写 / 规则已接线 / prompt 已收紧 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 12-31 首次自然回执 / 每日自动执行生效 / 物理输入隔离实现 / 身份认证实现 / 生产验收互不冒充。任务 ACTIVE 不等于首次运行回执。

## 五、边界

不新建平行共享池/中央调度器/推荐器/身份认证入口/盲测编排器/第二套反馈包/第二套比较器/全局门禁/第二套 schema/物理输入隔离实现；不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`core/multi_ai_pool.py` 白名单、A/B/C 分类、幂等键、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不改写云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest、成员表既有单元格值；不 `run_now`/dispatch/rerun/cancel；不构成买卖建议。
