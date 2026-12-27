# 系统持续运行与局部故障隔离：复发纠偏记录

- 日期：2026-12-28（Asia/Shanghai）
- 规则ID：SYSTEM_LIVENESS_NONBLOCKING_001
- 类型：工作流程/执行纪律缺陷，不是单一业务单元源码故障；不分配ERRORS E编号，避免把助手流程失误伪装成生产代码缺陷。
- 关联既有规则：RULE_TO_CALLSITE_CLOSURE_001、SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001、HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001、NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001。

## 1. 已有规则核查：不是第一次立规矩

当前main的AGENTS.md早已明确：一个局部问题不得阻塞其他独立工作；只有硬依赖任务等待；单任务失败只隔离该任务；不得因一个CI、平台、单元或Agent等待而让总进度停摆；通知、运行/测试、市场日历监测是独立消费方；U27简报生成/数据采集/测试与通知发送分离；治理观察失败不得升级成全系统停机。

同时，SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001明确真实生产数据不阻断代码验收和独立工作；RULE_TO_CALLSITE_CLOSURE_001要求长期规则接入AGENTS、启动自检、preflight和回归测试；NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001要求通道路线分层诊断，不把一条路线失败外推为其他路线不可用。

## 2. 为什么仍然犯错

- **规则已存在，但本轮执行没有遵守入口**：助手前一轮承认原则时，没有先按AGENTS要求完成启动自检和任务拆分；把通知配置/外发边界放大成了总体推进停顿。
- **preflight的能力边界**：当前ci/xiaoyi_full_mode_preflight.py只验证规则文件和字符串标记存在，并明确不检查GitHub/生产状态；它能防止规则文档被删，却不能证明助手每次都按规则拆分任务、继续无依赖工作。
- **启动自检缺少硬性续进输出契约**：原清单要求核查并行推进，但没有把“局部阻塞时必须列出并实际执行无依赖事项”作为每次续接的明确动作和可审计回执。
- **工作流错误**：核查、外发、生产验收被混成一条线；没有先分解“报告/业务运行/通知外发/设备送达”，因此一个局部问题污染了总进度。

## 3. 纠正原则

核查是取证，不是审批。局部故障只阻塞直接依赖任务。报告生成、业务单元运行/调度、通知外发和设备实际送达分层推进、分层验收。任何局部失败或等待期间，继续所有无依赖、已授权、安全可做的任务；等待项设置回执点，不让等待吞掉总进度。不新增中央业务门禁或重复调度器。

## 4. 真实调用入口与测试

- AGENTS.md：每次接手/动手前的最高优先级规则。
- docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md：测试、继续、推进时的启动自检与强制续进协议。
- ci/xiaoyi_full_mode_preflight.py：检查AGENTS和启动自检中的规则ID及关键执行契约标记；缺失即失败。
- tests/test_xiaoyi_full_mode_preflight.py：正向fixture通过；逐一删除规则ID/关键执行契约标记时必须失败；学习档案缺失时必须失败。
- .github/workflows/test-pre-layout.yml沿用既有CLI+全量单测入口，不新增workflow、不新增schedule。

## 5. 自动化边界与防复发验收

preflight/CI验证的是规则接线和文档契约，不是ChatGPT对话运行时自动Hook。当前平台没有本项目专用的每消息自动仓库读取Hook；每次“测试/继续/推进”由对话触发并实际执行可用的读取/CLI/远端核查。助手若仅检查后停止，仍属于流程违例，必须在同一轮继续无依赖任务或提供具体依赖证据。

验收分层：规则已归档、已写入AGENTS/启动自检、已接入preflight、负向/正向测试通过、PR精确HEAD CI通过、已合并main、后续真实对话按规则执行。前一层不得冒充后一层。
