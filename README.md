# xiaoyi-astock ｜ 小艺 A股选股＋做T 联合系统

> 全新重建版（v2.0 起步）。依据《A股选股＋做T联合系统｜纯业务构思大蓝图》建设。
> 仓库性质：**公共仓库**（私有运行额度受限，用公共仓库协作与中转）。
> **红线：本仓库不含任何密钥、Token、用户持仓等私有数据。运行数据全部在本地 `data/`（已被 .gitignore 排除）。**

## 核心原则（来自总蓝图）

1. **单元独立**：27 个小单元各自独立启动、独立周期、独立私有存储、独立回执、独立自检恢复；无中央调度器、无中央门禁。
2. **共享信息数据池**：公共事实（行情、资金、公告、题材、公司档案、历史快照）入池共享；**业务决定（评分、候选、观察状态、推荐、持仓）永不入池、永不互相改写**。
3. **双向参考、单向归属**：单元之间可以互相提供线索与证据；任何单元不得否决、覆盖、修改其他单元的业务结论。
4. **资金认可第一、多维共振、多周期观察**：见 `docs/blueprint.md`。
5. **风险只提示不否决**；**只给建议不自动下单**；**实盘与测试隔离**；**事件只追加不覆盖**；**不使用未来数据**。

## 目录结构

```
core/            公共基座（只提供公共事实能力与基础设施，不含任何业务判断）
  clock.py         统一上海时区时钟 / 交易日时段
  httputil.py      带重试、限速的 HTTP
  sources.py       数据源适配（新浪 / 腾讯，含数据日期标注）
  facts.py         公共事实快照（写入共享池 facts/，可回放）
  pool.py          共享信息数据池读写契约（单元间唯一合法的信息通道）
  store.py         单元私有事件库（状态机 + 追加式事件 + 转移校验）
  unit.py          UnitBase：运行 / 回执 / 自检落库 / 恢复 / 单实例锁 / 测试隔离
  features.py      量价技术特征（纯计算，无策略语义）
units/           27 个业务单元（逐个建设，见 PROGRESS.md）
registry.py      单元注册表（仅命令行定位用，不是调度器）
cli.py           命令行入口
docs/            蓝图、架构契约、错误治理文档
PROGRESS.md      小艺选股做T 进度一览表（每完成一个大框架实时更新）
ERRORS.md        错误识别与错误治理处理方案（供接手 AI 避坑）
SUGGESTIONS.md   建议箱
data/            本地运行数据（不入库）
  units/<uid>/     各单元私有库 state.sqlite / state.test.sqlite / config.json
  shared_pool/     共享信息数据池（facts/ + outputs/）
```

## 快速开始

```bash
python3 -m cli list
python3 -m cli run u14_market_feed          # 先跑公共行情供给单元
python3 -m cli run u05_ecosystem
python3 -m cli run u05_ecosystem --test     # 测试模式：写 state.test.sqlite，不污染实盘库
python3 -m cli report u05_ecosystem
python3 -m cli selfcheck u05_ecosystem
python3 -m cli recover u05_ecosystem
```

## 状态

建设进度见 `PROGRESS.md`（实时更新）。已知问题与治理规则见 `ERRORS.md`。


## 全体小单元独立优化

U01-U28逐单元独立优化路线见 `docs/self_learning/2026-12-23-independent-unit-optimization-roadmap.md`。保留各单元自己的使命、入口、周期、状态、历史和失败隔离；不以中央协调器审批为前提。当前已完成审计和路线图，代码整改按单元逐步实施、测试和回读，不代表所有单元已完成优化。


- U23历史回放日期锚点已在独立整改分支修复：历史模式使用ReplayContext.as_of，配套测试待CI验收；详见全单元整改路线图。


- U23每日复盘已完成首个独立修复：历史日期锚点使用注入的as_of；Actions run `51158123367` 7/7通过（单元逻辑测试，ReplayContext端到端集成待基线具备该模块后验证）。


## 第一批独立单元整改回执

U18、U22、U23、U24、U26、U27已完成首批独立代码调整与合成测试；Actions run `51160881838` 24/24通过。U22按目标日归档、U23按as_of复盘、U24/U26按精确推荐日验证、U27过滤过期简报、U18区分实时/盘后/历史分钟数据。具体边界和未完成项见PROGRESS与独立整改路线图；不代表所有单元已整改完成。
