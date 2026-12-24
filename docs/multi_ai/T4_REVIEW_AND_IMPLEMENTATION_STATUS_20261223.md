# T4多AI只读授权、research沙箱与U26归档评审
日期：2026-12-23
评审执行者：GPT
授权范围：用户已明确授权继续T4完整工作包；本文件记录代码/协议审查与安全边界。此授权不等于允许读取/创建秘密、调用外部模型、打开生产访问或部署资源。

## 1. 结论摘要

**结论：架构方向成立，当前只能进入隔离开发/测试，不具备外部AI生产接入条件。**

- 主云仓统一采集、shared_pool冻结公共事实快照、AI逐unit独立研究、U26统一追加归档/比较，方向符合用户要求。
- 外部AI不得直连行情/公告/舆情供应商，不得读取U08持仓，不得写生产单元状态/推荐池/通知。
- 现有UnitBase仅支持normal/test；test仍可能触发实时provider请求。E-103未完成前，禁止把现有UnitBase直接开放给外部AI。
- 外部AI原始反馈命名空间默认相互隔离；如需跨AI学习，只能由U26发布经过字段白名单处理的脱敏摘要，并单独授权、限时和审计。
- PR #54是协议/蓝图；PR #57是U26比较器与本地追加账本；PR #29是旧版独立反馈箱。不得把三者作为三个并行生产入口合并。

## 2. 三个PR的当前事实

### PR #54 — 统一采集与隔离研究协议
- 分支HEAD（评审后需以PR元数据回读为准）：原始评审HEAD为080b730d2c4f6cd9055730f2c5bcdd2a7a1d8c4a。
- 内容：主云仓统一采集、shared_pool只读快照、AI×unit_id独立研究、U08/U27边界、U26研究池、执行协议。
- 已补充默认拒绝跨AI原始inbox读取；跨AI参考仅允许经U26脱敏摘要视图，并需独立限定ai_id/unit_id/字段/时间窗/用途/到期时间和审计。
- 未实现：冻结快照只读API/ACL、外部AI身份认证、研究Runner、网络出口禁用、资源预算、自动逐单元编排、外部追加API。
- Review comment：6480386873。

### PR #57 — U26逐AI×unit比较器
- 当前代码/测试分支HEAD：ed76e54b0ad6e5bf9b6b7ccf236e82a020e41b45。
- 原始比较逻辑支持同snapshot_id或同fact_id集合严格对齐；仅同日为date_only_unverified，不计胜负；追加记录带SHA-256、幂等和冲突拒绝。
- 本次修复：ai_id成为必填；append必须接收可信适配层提供的authenticated_ai_id并与记录匹配；拒绝U08及别名；递归拒绝凭证/私有持仓字段；读取支持ai_id筛选；比较记录保留ai_id。
- 敏感字段检查针对结构化键；raw_opinion仍是受限长度的自由文本，不能单靠键名扫描证明其内容绝无秘密。因此外部输入仍必须来自无私有数据权限的研究环境，且不得把此函数误当完整DLP或认证服务。
- 精确HEAD验证：Run 51347196026 / Job 158633204128 SUCCESS；日志1项snapshot测试 + 15项U26比较/安全测试 + 7项既有反馈回归 = 23项全部OK。
- 测试还验证U08别名、身份不匹配、危险namespace、嵌套凭证/持仓字段拒绝，同时允许holding_period_days/accounting_metrics等普通公开研究元数据。
- Review comment：6480412542。
- 仍未实现：外部HTTP/MCP写入端点、token→ai_id身份绑定、外部AI共享池只读授权、冻结快照验证、research sandbox、真实跨Runner归档验收。

### PR #29 — 旧版反馈信息箱
- 原始HEAD：ade13481fab547cc00b904416529fdd0040f2028；旧schema使用event_id/symbols并单独写入data/ai_feedback。
- 与当前U26统一multi_ai_selection_pool的feedback_id/selection_output契约重复且不兼容；不得与PR #54/#57整PR叠加。
- 已发现append_feedback在重复event_id时仍覆盖latest.json，且raw snapshot同路径可被重写；register_ai读改写缺少跨进程锁。
- 历史测试Run 50946783142 / Job 157276101306为6/6通过，但未覆盖上述冲突与并发场景。
- Review comment：6480387468。
- 建议保留为历史参考，不合并；需要的安全字段校验已选择性加入PR #57规范。

## 3. 外部AI生产接入的必备分层

1. **身份与授权**：外部AI凭证由独立服务端验证；服务端从认证结果映射ai_id，不信任请求体自报身份。每个AI只可追加自己的namespace；权限可撤销、限时、审计。不得把GitHub PAT或模型API key写进代码/反馈档案。
2. **只读事实**：主云仓发布不可变snapshot manifest，至少绑定snapshot_id、as_of、source_available_at、collected_at、published_at、fact_ids、字段/标的覆盖、内容摘要和代码/数据版本。外部AI只读获授权快照；不得挂载生产目录或供应商凭证。
3. **研究沙箱**：独立research runner；代码快照只读、临时目录、路径allowlist、无生产DB/锁、网络出口默认deny、CPU/内存/超时预算、无任意shell/秘密访问。不得使用mode=test替代。
4. **提交与归档**：只允许结构化unit_research_only结果；服务端注入authenticated_ai_id；U08和凭证/私有字段拒绝；append-only、幂等、冲突拒绝、内容哈希、明确receipt；失败按AI×unit_id隔离。
5. **U26比较**：只用同一unit_id、同一as_of和经验证的snapshot/fact identity做严格比较；弱对齐只保留观察，不进入胜负/能力画像；保留各AI独立意见和差异，不投票、不覆盖生产策略。
6. **持久化验收**：先用合成fixture验证写入、重启、快照stage、远端读回和幂等恢复；之后由Owner授权在非生产环境验证跨Runner持久化。只有完整端到端receipt通过，才考虑生产外部AI接入。

## 4. 推荐实施顺序

- A：完成U26 schema/身份/隐私边界（PR #57本轮已完成第一轮本地adapter约束）。
- B：实现只读snapshot manifest/ACL及字段级投影；先做离线fixture，不开放生产目录。
- C：实现research sandbox和网络deny，测试不能触达provider/生产DB/U08。
- D：实现服务端身份映射和每AI append-only API；认证身份由服务端注入，不从payload信任。
- E：实现U26自动读取/归档/比较/receipt与跨Runner持久化验证。
- F：用合成数据完成断线恢复、重复提交、租约过期、越权读写、U08/凭证泄露、部分失败隔离测试；之后再由Owner单独批准任何外部模型或生产接入。

## 5. 当前不得宣称的事项

- 不能宣称外部AI已连接、已获shared_pool权限、已能运行U01–U28或已自动提交U26。
- 不能宣称PR #57的authenticated_ai_id参数本身完成了远程认证。
- 不能宣称U26生产自动归档/跨Runner持久化端到端已验证；当前仅有本地append/comparison逻辑和snapshot staging单测。
- 不能把PR #29旧inbox当作第二个正式池。
- PR #54/#57依赖的PR #39父线尚未与main同步；当前仍Draft，未合并。

## 6. 未触碰范围
未读取/创建/修改Secrets；未调用外部模型；未开放shared_pool或U08数据权限；未启用外部Runner/生产调度；未改任何选股评分、策略、持仓、推荐或通知。
