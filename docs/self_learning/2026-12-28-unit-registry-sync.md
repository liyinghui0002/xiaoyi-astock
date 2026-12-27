# 单元登记与展示同步：复发根因及防复发方案

- 日期：2026-12-28（Asia/Shanghai）
- 规则ID：UNIT_REGISTRY_SINGLE_SOURCE_SYNC_001
- 类型：登记/文档一致性与自动核验缺口；不是业务单元故障。

## 根因

当前实现清单以`registry.py:UNITS`为准，`ci/governance_manifest.py`已经从中动态计算`unit_count`，并检查`PLANNED`、`PROGRESS.md`、`docs/blueprint.md`及运行组/调度的一致性。但历史实现存在三个缺口：

1. 计划/进度/蓝图缺项和名称别名只产生warning，`--check`只在error时返回非零。
2. `.github/workflows/test-pre-layout.yml`的manifest audit步骤设置了`continue-on-error: true`，因此即使出现error也不会阻止PR检查通过。
3. manifest artifact有动态数量，但README与GitHub About/Description仍存在固定数量文案；两者并非同一写入接口，仓库Contents写入成功不代表About元数据可写。

## 修复动作

- 把计划、进度、蓝图覆盖缺口和别名升级为error。
- 增加反向检查，识别PROGRESS/PLANNED中已不再注册的旧单元，以及U编号重复。
- 校验PROGRESS当前映射表标题中的数量与最大编号，防止表格行已更新但标题仍停留在旧总数。
- 将已有manifest审计改为必需PR步骤。它只审查代码/文档一致性，不控制生产单元执行、调度、通知或交易。
- 将规则接入AGENTS、全模式启动自检、CLI preflight required markers、正反回归测试和现有PR workflow。
- 以`registry.UNITS`作为唯一实现数量来源；README移除固定总数/编号范围，CI artifact继续动态输出manifest。

## 单元新增时的同步清单

同一PR核对registry、PLANNED、所属运行组、是否需要独立schedule、snapshot隔离规则、PROGRESS行、大蓝图和单元细化蓝图。调度属于单元职责决定，不因新增单元而默认把新单元塞入所有运行组。完成后运行：

```bash
python ci/governance_manifest.py --check
python -m unittest tests.test_governance_manifest tests.test_xiaoyi_full_mode_preflight -v
```

PR CI必须在精确HEAD运行manifest审计与全量单测；审计错误不得被continue-on-error吞掉。

## 当前验证边界

候选PR：#215的刷新版本（r2分支）。当前main的最新HEAD需在每次验证时重新读取。规则与调用口仍待PR精确HEAD CI通过及合并；不得提前宣称main已生效。

GitHub About/Description元数据更新仍单独待解决：当前连接器Contents API不能更新该字段，需具备已授权的repository metadata PATCH/Administration:write或网页设置执行入口。不得索取用户凭据或将README/Contents写入冒充About更新。
