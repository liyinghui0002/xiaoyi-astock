# xiaoyi-astock ｜ 小艺 A股选股＋做T 联合系统

> 全新重建版（v2.0 起步）。依据《A股选股＋做T联合系统｜纯业务构思大蓝图》建设。
> 仓库性质：**公共仓库**（私有运行额度受限，用公共仓库协作与中转）。
> **红线：本仓库不含任何密钥、Token、用户持仓等私有数据。运行数据全部在本地 `data/`（已被 .gitignore 排除）。**

## 核心原则（来自总蓝图）

1. **单元独立**：27 个小单元各自独立启动、独立周期、独立私有存储、独立回执、独立自检恢复；无中央调度器、无中央门禁。
2. **共享池双层资料**：`shared_pool/facts/` 保存公共原始事实；`shared_pool/outputs/<uid>/` 保存单元主动开放的正式成果第二副本。各单元自己的 `data/units/<uid>/` 仍是主存储；共享副本用于备用和未来外部 AI 只读协作，不是强制中转。
3. **单元成果按需直连**：每个单元独立整理、永久保存自己的资料；需要跨单元使用时，接收单元直接读取提供方 `data/units/<uid>/exports/`，不经过共享采集池；任何单元不得否决、覆盖、修改其他单元的业务结论。
4. **资金认可第一、多维共振、多周期观察**：见 `docs/blueprint.md`。
5. **风险只提示不否决**；**只给建议不自动下单**；**实盘与测试隔离**；**事件只追加不覆盖**；**不使用未来数据**。

## 目录结构

```
core/            公共基座（只提供公共事实能力与基础设施，不含任何业务判断）
  clock.py         统一上海时区时钟 / 交易日时段
  httputil.py      带重试、限速的 HTTP
  sources.py       数据源适配（新浪 / 腾讯，含数据日期标注）
  facts.py         公共事实快照（写入共享池 facts/，可回放）
  unit_exchange.py 单元间直连成果接口（成果归属各自单元 exports）
  pool.py          旧接口兼容层，内部转向 unit_exchange（不代表共享采集池）
  store.py         单元私有事件库（状态机 + 追加式事件 + 转移校验）
  unit.py          UnitBase：运行 / 回执 / 自检落库 / 恢复 / 单实例锁 / 测试隔离
  features.py      量价技术特征（纯计算，无策略语义）
units/           27 个业务单元（逐个建设，见 PROGRESS.md）
registry.py      单元注册表（仅命令行定位用，不是调度器）
cli.py           命令行入口
docs/            蓝图、架构契约、错误治理文档
SYSTEM_OVERVIEW.md 系统全景总览（27 单元、分层、接口和边界）
PROGRESS.md      小艺选股做T 进度总览与过程记录（每次实质推进更新）
docs/AI_HANDOFF.md 跨 AI 连续协作与交接契约（GPT/豆包/千问/小艺共用）
ERRORS.md        错误识别与错误治理处理方案（供接手 AI 避坑）
SUGGESTIONS.md   建议箱
data/            本地运行数据（不入库）
  units/<uid>/     各单元私有库 state.sqlite / state.test.sqlite / config.json
  shared_pool/     公共原始 facts + 获准开放成果的第二备份 outputs/
  units/<uid>/exports/ 各单元主动开放的主成果，供其他单元按需直连；共享池保留备份副本
```

## 跨 AI 唯一接手入口（GPT / 豆包 / 千问 / 小艺）

**所有 AI 必须从本 README 开始接手同一个仓库，不以聊天记录或个人记忆作为最新状态。**

固定读取顺序：本 README → [跨 AI 连续协作与交接契约](docs/AI_HANDOFF.md) → [业务大蓝图](docs/blueprint.md) → [技术架构契约](docs/architecture.md) → [系统全景总览](SYSTEM_OVERVIEW.md) → [进度总览与过程记录](PROGRESS.md) → [错误与防复发档案](ERRORS.md)；需要时再读 [建议箱](SUGGESTIONS.md) 和具体代码/测试。

- **唯一工程事实源**：本仓库 GitHub 已提交内容；所有 AI 的代码改动、测试证据、PR 依赖和交接回执都回到这里。
- **系统全景总览**：`SYSTEM_OVERVIEW.md`；说明 27 单元、架构层次、依赖和不可破坏边界。
- **唯一进度总览**：`PROGRESS.md`；记录当前状态、PR、验证证据和过程历史。两者职责不同，必须同步维护；禁止另建 GPT/豆包/千问/小艺平行版本。
- **缺陷档案**：`ERRORS.md`；**待研究建议**：`SUGGESTIONS.md`，建议不等于已批准实施。
- 每次接手先核对 branch / HEAD SHA / PR base 与 head SHA / Actions run；每次实质改动后更新进度并回读验证。
- GitHub 共享仓库不会自动注入每个 AI 的上下文；每个接手者必须主动按上述顺序读取，不能宣称平台间自动同步。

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


## 共享池采集节奏（北京时间）

现有 Actions 工作流配置 09:20 竞价采集、09:35 开盘后第一轮公共数据刷新，并在 10:05、10:35、11:05、11:35、13:05、13:35、14:05、14:35 等窗口继续唤醒相关分组。GitHub Actions 可能延迟，09:35 是当前开盘后第一轮计划刷新，不承诺秒级 09:30 准点。单元按需复用共享 facts；缺失/过期时自行补采，不等待共享池。详细需求清单见 `docs/blueprint.md` 第十八节。
