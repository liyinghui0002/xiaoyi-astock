# 2026-12-30｜段 76 多 AI 对比独立性分层与揭盲时序（自我学习箱）

规则 ID：`MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001`｜唯一入口：扩展 `ci/multi_ai_compare_audit.py`

## 一、本轮起点与断点续传核对顺序

用户问「这个单元还有需要优化的吗？如果有就继续，如果没有你去多AI参与选股系统那个单元继续优化推进」。按私仓 `INTERRUPT_RESUME_CHECKLIST_001` 五步顺序：① 实时回读三仓 HEAD（主仓 `47e51ec`、云仓 `59d965c`、runtime-data `b9547da` 无新增）；② 开放 PR 15 个 / 最近 Actions；③ 在途 PR changed files（#350 U30 9 文件、#354 `core/pool.py`+测试、#305 PROGRESS/blueprint）；④ 读 PROGRESS 第七十五段、§45.22、段 75 报告决策卡与学习箱「待核验」清单；⑤ 云仓评审文档 / `shared_pool/README.md` / 公共仓唯一入口源码。**先判定「这个单元」是否还有真实缺口，再决定去留**，不因「继续」二字条件反射造新段。

## 二、遇到的困难、解决思路与解决办法（逐条）

### 困难 1：「这个单元」指代模糊，容易做错方向
- **思路**：最近一段是段 75 通知回执分层；用户用「这个单元」承接上轮结果，「多AI参与选股系统那个单元」则是明确的目的地。两者不能混。
- **办法**：以段 75 报告决策卡 + 学习箱「待核验」清单为判定依据，先核查通知单元剩余项，再按用户条件跳转；把判定过程写进 PROGRESS 段 76 与本报告，不猜测。

### 困难 2：剩余项容易误判成「还有可优化点」，诱发重复开发
- **思路**：通知单元剩余三项——云仓 `operational-activity.json` 未生成、设备送达证据、08:30 定时任务首次运行回执——全部是**证据未到达或需生产授权**，不是代码缺口。
- **办法**：按 V2 防重复开发与「不臆造缺口」纪律，如实判定「无可安全推进的只读缺口」，不新建平行观测器、不放宽断言、不追溯改写历史结论；转用户指定单元。这是「断点续传纪律」的一次实际防过度开发核对。

### 困难 3：多 AI 参与选股系统早已存在，容易重造轮子
- **思路**：`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 `AGENTS.md` 的 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 已列明链路（U26 / `core/multi_ai_pool.py` / emit / export / compare_audit / daily_feedback / seat_identity / 云仓共享池契约）。
- **办法**：`RULE_TO_CALLSITE_CLOSURE_001` 只扩展唯一对比入口 `ci/multi_ai_compare_audit.py`，不新建平行比较器、共享池、中央调度器或身份认证入口；缺口从云仓评审 P1-1/P1-2 现成结论中取，不自己编需求。

### 困难 4：同源抽取的 154 条历史记录被混算成「多 AI 独立共识」
- **思路**：云仓 `shared_pool/README.md` 明写 154 条均为 `main_system_output_extraction`、不得作为 `INDEPENDENT` 样本；而 `build_comparison` 只按 `(unit_id, data_date, symbol)` 混算 `agreements`/`ai_only`/`xiaoyi_only`。
- **办法**：新增 `by_independence` 按调用方**显式标注**的四态分组统计，`xiaoyi_only` 不计入 AI 侧，未标注 ai_id 单列 `undeclared_ai_ids`、绝不折叠进 `UNVERIFIED`；恒 `counts_are_consensus_evidence=False`，不从文风/评分/推荐差异反推独立性。

### 困难 5：「声明 INDEPENDENT」容易被当成「已核验独立推演」
- **思路**：`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001` 五道门第 1 门真实身份认证入口未实现；契约第 13 节四态只是标注，不是核验。
- **办法**：`independent_subset_declared` 状态命名即「declared」而非「verified」；恒 `independence_verified=False` / `independent_inference_claimed=False` / `blind_test_claimed=False`，并在 NOTES/HINTS 中写明「声明不等于已核验独立推演或盲测」。

### 困难 6：跨仓标注容易变成「自行 fetch 云仓」或臆造字段
- **思路**：`independence_status` 等契约设计字段属阶段 2 的 B/C 类，须 Owner 批准 + schema PR + DLP 审查；本段不能提前落地。
- **办法**：`--layering-manifest` 只接受调用方显式提供的只读标注 JSON，`MANIFEST_KEYS` 五键白名单 + `AI_ID_RE` / `ISO_TIME_RE` 单一语义源，未知键/非法值 fail closed；缺省 `manifest_not_supplied`、不可读即 `manifest_shape_invalid`，零网络、绝不 fetch 云仓、不动 schema/白名单、不追溯改写历史记录。

### 困难 7：揭盲时序与后续表现容易滑向「宣称揭盲完成 / 计算收益」
- **思路**：P1-2 要求「先锁定→后揭盲→再比较」与 T+1/T+3/T+5/T+10 跟踪，但公共仓没有行情/收益语义源，不能造。
- **办法**：`REVEAL_STATES` 四态中 `locked_before_reveal_declared` 只表示显式时间顺序成立（用 `datetime.fromisoformat` 纯解析已核实时间，无时钟），NOTES 明确「不代表揭盲已核验」；`outcomes` 只接受四窗口布尔标记并列 `outcome_horizons_declared`，恒 `outcome_verified=False` / `asserts_performance=False` / `fetches_market_data=False`，不计算收益、不臆造行情。

### 困难 8：扩展入口时旧输出契约极易被破坏
- **思路**：`build_comparison` 是阶段 4 上线的对比语义，`tests/test_multi_ai_compare_audit.py` 与 deployment 接口表均依赖其 8 键结构。
- **办法**：第 3 参数 `layering_manifest=None` 可选，不传时返回 dict 逐字不变，传入时只增 `independence_layering` 注解不改 `counts`；测试用 `test_third_arg_only_adds_annotation` 逐键比对，CLI 无标注时断言无注解键。

### 困难 9：测试先红后绿暴露「测试构造」而非代码缺陷
- **思路**：`test_mixed_independence_classes` 用空报告期望混合类别，但无 AI 行时 `declared_ids` 为空，代码正确判为 `unverified_or_copied_only`。
- **办法**：修测试构造（补两名 ai_id 的真实行），不放宽代码状态逻辑、不改断言口径；8 项接线守卫保持先红，逐一补接线后转绿。

### 困难 10：其他窗口并发写共享文档
- **思路**：#350 READY（U30 9 文件）、#354 Draft（`core/pool.py`）、#305 Draft（PROGRESS/blueprint）在途，PROGRESS/blueprint 与本段共享。
- **办法**：核 changed files 后按单写者纪律只在段级追加（PROGRESS 顶部插第七十六段、blueprint 末尾加 §45.23），不触碰 #305 / 段 75 既有正文；推送前后 `git ls-remote` 回读，提交前 `fetch` + ff-only。

### 困难 11：凭据与跨仓边界
- **思路**：GitHub PAT 需用于 API/推送，但绝不能写入仓库文件或日志；云仓仅资料权威回写。
- **办法**：临时 `gh_env.sh`（chmod 600）、命令不回显 token、私仓只写 `docs/self_learning/...-summary.md`，写后回读 blob SHA 与本地 `git hash-object` 对齐；不发送真实通知、不 dispatch/rerun/cancel。

## 三、可复用防复发清单

1. 用户问「还有需要优化的吗」时，先按决策卡 + 学习箱「待核验」清单判定剩余项是**证据未到达 / 需生产授权 / 真实代码缺口**中的哪一类，再决定继续或跳单元。
2. 多 AI 线动手前先 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 对账：链路是否已存在、缺口是否已在云仓评审中登记，避免重造轮子或编需求。
3. 同源抽取记录与独立推演样本**永不混算**；未标注不等于 `UNVERIFIED` 已核实，标注 `INDEPENDENT` 不等于已核验。
4. 跨仓事实一律「调用方显式提供 + 白名单 + fail closed」，不自行 fetch、不提前落地 B/C 类 schema 字段。
5. 揭盲时序与后续表现只做**声明/状态分层**，不计算收益、不臆造行情、不宣称揭盲或盲测完成。
6. 扩展旧入口用「可选参数 + annotation only + 逐键比对测试」，旧契约逐字不变。
7. 分层标注：沙箱测试 / 真实共享池快照只读观测 / 精确 HEAD CI / 合并 / 生产验收 / 真实行情核验互不冒充；合并决策按已授权 Owner 决策卡处理。

## 四、本段结果（分层）

- **已落地**：`comparison_layering_attribution` + 13 个 bounded 状态 + NOTES/HINTS 全覆盖 + `by_independence` 分组 + 54 tests + 规则/自检/preflight/CI paths/接口表/蓝图/进度/学习箱全接线。
- **候选**：分支 / Draft PR / 精确 HEAD CI（合并回执在 PROGRESS「段 76 PR 回执补记」按实际到达登记）。
- **待核验**：U19 `intraday` 自然回执；08:30 定时任务 `22163013` 首次运行回执；云仓 `governance/operational-activity.json` 实际产物；云仓评审阶段 2 B/C 类字段（须单独 Owner 批准 + schema PR + DLP 审查）。
- **未执行**：部署、启用触发器、真实通知发送、共享池写入、身份认证入口、#305 转正、dispatch/rerun/cancel、任何生产调度或渠道凭据变更。
