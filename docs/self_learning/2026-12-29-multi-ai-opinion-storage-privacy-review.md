# MULTI_AI_OPINION_STORAGE_PRIVACY_001｜多AI完整意见存储与公开数据边界审查

**日期**：2026-12-29  
**范围**：xiaoyi-astock 多AI参与体系、U26逐单元研究意见候选、runtime-data快照边界。  
**状态**：规则与启动接线候选；未启用外部AI自动写入，未迁移生产数据。

## 1. 发现

历史PR #57提出 `core/ai_feedback.py`，保存逐AI×逐U01–U29单元研究输出，包含 `selection_output` 与 `raw_opinion`；同时在 `ci/snapshot.py` 中把 `multi_ai_selection_pool.jsonl` 和 `multi_ai_comparisons.jsonl` 加入U26快照白名单。

当前 `xiaoyi-astock` 仓库visibility为public，`runtime-data`是同一仓库分支，因而不能把该分支当成私有数据库。当前main的U26额外文件白名单仅包含 `cases.jsonl`，没有AI意见账本。

## 2. 代码与身份边界

- PR #57当前HEAD：`2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb`；相对main 123 ahead / 1223 behind，merge-base `fe87b9cc9e9bc578a86ea241f0def27126b9611d`。不得整支合并。
- 历史代码SHA：`ed76e54b0ad6e5bf9b6b7ccf236e82a020e41b45`；Run `51347196026` / Job `158633204128` SUCCESS。此回执只属于历史SHA，不证明当前PR HEAD或main。
- `authenticated_ai_id` 是可信适配器传入参数并与记录ai_id比较；代码未提供远端账号认证、token验证或账号到席位的可信绑定。
- `raw_opinion`允许最多20,000字符自由文本。递归拒绝部分敏感字段名，不等于对自由文本完成语义DLP、凭据/个人信息检测或脱敏。

## 3. 根因与风险

把“U26目录”误认为私有存储，忽略了snapshot.py会将特定文件写入runtime-data；仓库公开可见性使原始意见和比较账本暴露给公众。把可信适配器参数当成远端身份认证，也会导致身份来源与写入权限无法独立证明。

## 4. 处理决定

1. 不整支合并PR #57，不把其U26 AI意见账本加入公开runtime-data白名单。
2. 公共事实输入、结构化共享推荐、U26逐单元完整意见三层分开；现有共享池继续只存最小化结构化字段，不新增raw_opinion。
3. 未有经验证的私有持久化路径时，完整意见仅保留在各席位自己的隔离区；公开共享只提交审核后的结构化证据。
4. 后续若选择性复用PR #57，先完成真实身份认证、自由文本DLP/脱敏、私有存储访问控制/保留策略、schema/幂等、U08排除和快照对齐测试；再从当前main移植并精确HEAD验证。
5. 本规则接入AGENTS.md、全模式启动自检、preflight必需文件/标记和负向测试。入口检查通过只证明规则存在，不证明认证/私有存储已实现。

## 5. 验收边界

本审查未读取或输出凭据、未写runtime-data、未改main/PR #57、未启用外部AI账号、未写共享池、未改生产调度/Secret/通知/交易或U08。真实身份认证、隔离存储、外部AI运行及后续表现追踪仍未实现。

## 6. 本轮preflight负例与纠正（2026-12-29）

- Run `52430857854` / Job `162189692352` 在preflight步骤失败，checkout为PR merge-ref `1b418c2d298c3e07786c4fadedde8c8dc1e0f447`，expected PR head `ff890bc25ca953bc72dd253579159f33c39c2884`。
- 失败不是业务源码测试失败：preflight的81个marker中77个匹配，4个缺失均为新增规则文字与要求的精确marker字符串不一致；单元测试步骤随后被skip，不能写成829/831 tests失败。
- 已在AGENTS与启动自检中补齐明确的稳定句式，并保留preflight必需marker。负向测试虽已编写，但首次放在 `if __name__ == "__main__" ` 保护块之后，未被unittest discovery加载；后续检查已发现，需移入测试类并重跑。

## 7. 负向测试未被发现的第二个问题（2026-12-29）

- Run `52431188145` / Job `162190807535` 对PR HEAD `b3fea038a08ff6d0f0935847ff1483b9cbb9120c`的PR merge-ref checkout `c85445f9f1086d84dd4e3a9e8243dc7d431e101b`执行成功：preflight pass、829 tests / OK、manifest 29/0/1；Freshness Run `52431188164` / Job `162190807845` SUCCESS，28 ahead / 0 behind。
- 回读测试文件后发现：新增两个负向测试被放在 `if __name__ == "__main__": unittest.main()` 之后的保护块内，`unittest discover`导入模块时不会定义它们；因此829测试成功不包含这两个新负例。
- 已将两个测试移动到 `XiaoyiFullModePreflightTests` 类内、main guard之前。修复后应看到测试数增加并通过；在新Run回执前不称负向覆盖已验收。

## 8. 修复后最终回归证据（2026-12-29）

- PR #293 HEAD `6117e82b4ebd836c35e5b3fe9aa43a49265e6c15`；Run `52431417541` / Job `162191595678` SUCCESS。checkout为PR merge-ref `e719219fc3e2b68d106418588ca78fdb497873e9`，expected_pr_head_sha与PR HEAD一致。
- preflight：`status=pass`、`missing_rule_markers=[]`；完整测试 `Ran 831 tests` / `OK`；治理manifest `units=29 errors=0 warnings=1`。
- Freshness Run `52431417537` / Job `162191595208` SUCCESS：base_behind_main=0、head_ahead_base=29、head_behind_base=0。
- 831项计数较此前829项增加2，确认两个新增负向测试已被unittest discovery加载。该回执属于PR merge-context沙箱验证，不是生产或外部AI运行验收。
