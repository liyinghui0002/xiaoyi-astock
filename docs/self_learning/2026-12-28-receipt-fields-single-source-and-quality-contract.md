# S-08③ 回执白名单单一源 + S-08④ quality 字段契约登记

**日期**：2026-12-28（18:50–19:10 第十三段）
**基线**：main `95679ad4`（PR #260 合并后）

## 一、问题（为什么做）

- S-08③：governance_summary.py 与 snapshot.py 各自维护 market_all 子键白名单（2026-12-28 加 date_verification_status 要改两处，漏一处就静默丢字段）。
- S-08④：quality 字段演进无登记处——本轮 date_verification（嵌套 dict）被白名单静默过滤的踩坑，根因是"字段存在但传递链不认"。

## 二、实现

- `ci/receipt_fields.py`：`MARKET_ALL_SUMMARY_FIELDS`（7 键）与 `MARKET_ALL_SNAPSHOT_FIELDS`（+quality_status）唯一源；两处 import 复用（try/except 双路径兼容 script 直跑与测试导入）。
- `docs/quality_field_contract.md`：9 字段登记表（字段/类型/含义/引入/消费方）。
- `tests/test_quality_field_contract.py`（4 tests）：白名单 ⊆ 契约表、snapshot ⊇ summary、契约文档可解析。

## 三、困难与解决

1. **两处白名单本来就不完全一致**（snapshot 多 quality_status、类型过滤规则不同）——**解决**：不强行合并成同一集合，而是定义 summary 为基集 + snapshot 扩展集（超集关系断言），保留各自用途差异同时单一登记。
2. **script 直跑 vs 测试导入路径不同**：ci/*.py 直接运行与 `import ci.xxx` 的模块路径不一致——**解决**：沿用仓内既有 try/except ImportError 双路径 import 模式。
3. **契约表解析的脆弱性**：用 markdown 表格首列正则 `[a-z][a-z0-9_]*` 提取字段名，表头"字段"不匹配、说明行不匹配——简单稳健。

## 四、成功案例

- 702 tests OK；governance_summary --help exit 0；snapshot --help exit 1 为原有用法行为（非回归，已核实）。
- 可复用模式：**"字段登记三件套"**——白名单单一源（代码）+ 契约表（文档）+ 静态测试（守卫），任何新字段三步走，杜绝静默丢失。
