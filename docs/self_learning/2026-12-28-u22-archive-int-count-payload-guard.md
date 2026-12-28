# E-165：u22 收盘归档对 u23 int 计数字段崩溃——根因、修复与时间线

**日期：** 2026-12-28（15:57–16:20 第四段）
**触发：** 第四段收盘时段健康检查发现 15:50 afterhours 补跑 tick（Run `52251166042`）中 `u22_close_archive` failed（TypeError），而 15:20 同型 tick（Run `52246875259`）u22 success。

## 一、故障时间线（为何同型 tick 一成一败）

| 时刻 | 事件 |
|---|---|
| 15:20:16 | watchdog catchup afterhours：单元顺序 u14→u13→**u22(success)**→u23(success)→u26→u27。u22 此刻读到的 u23 最新输出还是 12-25 旧版（无 int confirmed 键） |
| 15:20:47 | **u23_daily_review v2 首次发布** `confirmed: 16, doubted: N`（int 计数，U19 复核统计）进池 |
| 15:50:16 | watchdog 再补 afterhours：u22 读到 15:20 的 u23 新输出，`n_obs = len(... or payload.get("confirmed") or ...)` 取首个真值 confirmed=16 → `len(int)` → **TypeError，u22 failed** |

12-26/27 周末 u23 未运行，故 v2 重构（`feat(review): add U23-U25 daily weekly monthly review loop`）引入的 int 键在 12-28 盘后首次真实产出。15:20 的 u22「侥幸」成功纯粹因为执行顺序在 u23 之前。

## 二、根因

1. **直接根因**：u22 的 or 链计数把「首个真值」直接 `len()`，int 计数字段即崩溃。
2. **深层原因**：池 payload 白名单（`_PUBLIC_PAYLOAD_FIELDS`）只约束键名、不约束类型。`confirmed` 在不同单元语义分裂：u19 发布列表、u23 发布 int，无 schema 类型契约。
3. **为何其他单元幸免**：u26 有 `isinstance(box_items, list)` 防御；u27 对 u23 用 `confirmed_by_u19`（int 语义）、对 u19 的 confirmed 用 `len(... or [])`（列表语义，正确）。

## 三、修复（PR 本轮）

- u22 新增 `_counted_items()`：仅对 list/tuple/dict/str 且非空的字段计数，保留「首个非空序列字段」旧语义；int 计数字段跳过（“确认 N 只”不是条目列表，不计入 other_items 是正确语义而非掩盖）。
- +6 回归测试（`tests/test_u22_close_archive_payload_guard.py`）：int 字段不崩溃、列表照常计数、空值不炸、首个真值语义保持、u23 真实 payload 复现场景。
- ERRORS.md 登记 E-165；error-fingerprint-map.json 58/76；fingerprints.md 新增 `payload_count_field_type_mismatch` 指纹与 E-165 映射行。

## 四、残留 Owner 决策项

u23 payload 的 int `confirmed/doubted` 与其他单元把该键当列表的约定冲突。当前所有消费方已安全，但建议后续统一 schema：u23 键改名 `confirmed_count`，或池白名单引入类型标注。未擅动。

## 五、可复用教训

1. **无类型契约的开放通道（池 payload）上，消费方必须先类型防御再 len()/迭代**——u26 的 isinstance 模式是标杆，u22 已对齐。
2. **同 tick 内单元执行顺序会制造「先成功后失败」的假象**：发布方在消费者之后运行时，故障在下一个 tick 才显现。评审发布型单元的新 payload 键时，要全局搜该键的所有消费方。
3. **计数型字段命名带 `_count` 后缀**（或 `_by_xx`）可从根上消除歧义。
4. 健康检查应覆盖当日全部 tick 的单元级状态，而不是只看组级 status=done（15:50 tick 组级 done，u22 单元 failed 藏在里面）。

## 六、安全边界

仅修改 u22 消费方代码 + 测试 + 文档；未改 u23/池 schema（Owner 决策项）；未动生产 cron/Secret/阈值/U08；未删分支 ref。
