# 2026-12-31｜schedule-guard直接脚本入口导入失败

## 现场证据

main HEAD `f0aba2dad086932bbb29298c15358f4c883b44d5` 的 schedule-loss-guard 连续失败：
- Run `52950365276` / Job `163938252309`
- Run `52950799613` / Job `163939693019`
- Run `52950944212` / Job `163940172524`

三次均在执行 `python3 ci/schedule_guard.py` 时失败，日志明确为：
`ModuleNotFoundError: No module named 'ci'`。

## 根因

脚本被按文件路径直接执行时，Python将脚本所在的 `ci/` 目录放在 `sys.path[0]`；仓库根目录并不保证作为可导入的包根路径。仓库没有 `ci/__init__.py`。因此脚本内的 `from ci.schedule_registry import SCHEDULE_MAP` 在workflow直接执行入口失败。

此前单元测试从仓库根目录导入 `ci.schedule_guard`，导入环境与Actions执行命令不同，所以测试通过并未覆盖真实脚本入口。

## 最小修复

- 保留测试/包导入路径 `from ci.schedule_registry import SCHEDULE_MAP`。
- 仅当异常明确为缺少顶层 `ci` 模块时，回退到同目录兄弟模块 `from schedule_registry import SCHEDULE_MAP`。
- 其他 `ModuleNotFoundError` 继续抛出，不吞掉真实依赖缺失。
- 新增子进程回归：从仓库根目录执行与workflow完全相同的脚本路径，移除 `GH_TOKEN`，预期进入正常的 `error_missing_token` 分支而不是导入异常。测试没有token，不能请求GitHub API或dispatch。

## 防复发

对所有由Actions以 `python path/to/script.py` 运行的入口，至少增加一条与workflow命令一致的子进程测试；不能用 `python -m` 或从仓库根目录import成功替代直接脚本执行验收。

## 状态与边界

修复候选PR #502，基于main `f0aba2dad086932bbb29298c15358f4c883b44d5`。当前候选U28精确HEAD CI已跑2933 tests / OK，含新子进程回归；Freshness检查待回执。PR仍Draft/Open，尚未合并。main生产守卫在合并前仍未修复。

本修复不改变workflow、Cron、GITHUB_TOKEN权限、API请求/dispatch决策、通知、runtime-data、评分或交易逻辑。