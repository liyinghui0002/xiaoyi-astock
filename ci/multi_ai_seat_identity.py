#!/usr/bin/env python3
"""Read-only seat-identity card for the multi-AI shared pool (no write, no auth claim).

规则ID：MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001（第七十段，蓝图 §45.17）。
上位规则：MULTI_AI_SHARED_POOL_CLOUD_001 / MULTI_AI_POOL_CONTRACT_001 /
MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001 / MULTI_AI_PARTICIPANT_BOOTSTRAP_001 /
MULTI_AI_DAILY_FEEDBACK_001。

Owner 指定本席位称呼「混元13」用于识别区分。`ai_id` 必须是稳定 slug
（`core.multi_ai_pool.AI_ID_RE`），中文称呼只作 display_name，不进幂等键、
不作 ai_id、不写入 recommendations.jsonl。

复用单一语义源：`core/multi_ai_pool.py`（AI_ID_RE / MODEL_IDENTITY_STATUSES /
INFERENCE_MODES / DATA_MODES / NAME_MAX），不重实现正则或枚举。

零网络、不写云仓、不写推荐记录、不产生回执、不触发调度、非门禁；
默认 stdout，仅显式 --output 写本地报告。文档或工具存在不等于身份认证入口已实现。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from core import multi_ai_pool  # noqa: E402

RULE_ID = "MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001"
CLOUD_RULE_ID = "MULTI_AI_SHARED_POOL_CLOUD_001"
POOL_RULE_ID = "MULTI_AI_POOL_CONTRACT_001"
SAFETY_RULE_ID = "MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001"
BOOTSTRAP_RULE_ID = "MULTI_AI_PARTICIPANT_BOOTSTRAP_001"
FEEDBACK_RULE_ID = "MULTI_AI_DAILY_FEEDBACK_001"

DEFAULT_AI_ID = "hunyuan13"
DEFAULT_DISPLAY_NAME = "混元13"
MODEL_IDENTITY_CLAIM = "Tencent Hunyuan Hy（腾讯混元 Hy，平台声明）"

# 段 85：云仓 shared_pool/README.md 成员表**已登记账户别名**的唯一语义源。
# `hunyuan13` /「混元13」是本来就有的一个账户；`hunyuan9815` /「混元9815」是
# Owner 另指定的另一个账户，两者并存、互不替代、不改名、不互相冒充。
# 中文称呼只作 display_name，稳定 slug 才作 ai_id（AI_ID_RE）。
SEAT_ALIASES = {
    "hunyuan13": "混元13",
    "hunyuan9815": "混元9815",
    "hunyuan9828": "混元9828",
}
UNDECLARED_DISPLAY_NAME = "UNKNOWN"


def display_name_for(ai_id: Any) -> str:
    """按已登记账户别名解析 display_name；未登记席位不冒充已有账户称呼。"""
    if isinstance(ai_id, str) and ai_id in SEAT_ALIASES:
        return SEAT_ALIASES[ai_id]
    return UNDECLARED_DISPLAY_NAME

SEAT_STATUSES = frozenset({
    "registered_read_only", "unregistered_read_only", "invalid_ai_id", "unknown",
})
# 真实身份认证入口未实现（五道安全门第 1 门），故不存在 authenticated 态。
IDENTITY_AUTH_STATES = frozenset({"unverified_no_auth_gateway"})
# 对齐 MULTI_AI_SHARED_POOL_CLOUD_001 第 9 节独立性状态，未启用前恒 UNVERIFIED。
INDEPENDENCE_STATES = frozenset({"UNVERIFIED"})
WRITE_ACCESS_STATES = frozenset({"read_only"})
SEAT_ROLES = frozenset({"seat_alias_only"})

STATUS_NOTES = {
    "registered_read_only": "云仓成员表已登记且只读；写入仍须 Owner 授权审核",
    "unregistered_read_only": "新席位默认态：真实身份认证入口未实现，未登记即只读，不开放共享池写入",
    "invalid_ai_id": "ai_id 不符合 AI_ID_RE；中文/空格/大写/超长不得作为 ai_id",
    "unknown": "无法判定登记状态，不推断、不开放写入",
}

IDEMPOTENCY_KEY = ("ai_id", "unit_id", "data_date", "symbol", "box")
FORBIDDEN_UNITS = frozenset({"u08_position_t"})
LAYER = "static_read_only_observation"


def _valid_ai_id(value: Any) -> bool:
    return isinstance(value, str) and bool(multi_ai_pool.AI_ID_RE.match(value))


def _display_name_ok(value: Any) -> bool:
    return isinstance(value, str) and 0 < len(value) <= multi_ai_pool.NAME_MAX


def member_table_registration(path: Path | None, ai_id: str) -> dict[str, Any]:
    """只读核对云仓成员表是否已有该 ai_id 行；不解析语义、不改文件、零网络。"""
    if path is None or not path.exists():
        return {"supplied": False, "registered": False, "path": None}
    text = path.read_text(encoding="utf-8", errors="replace")
    marker = "| `" + ai_id + "` |"
    return {"supplied": True, "registered": marker in text,
            "path": str(path)}


def member_table_display_name(path: Path | None, ai_id: str) -> dict[str, Any]:
    """只读复验云仓成员表登记行的「名称」列；不解析语义、不改文件、零网络。

    段 85：供每日反馈席位准入对账使用，与 member_table_registration 同源同文件，
    不新增输入通道、不建第二套成员表解析。找不到行时 found=False，调用方一律
    fail closed 只记状态，不推断登记名称。
    """
    if path is None or not path.exists():
        return {"supplied": False, "found": False, "display_name": None, "path": None}
    text = path.read_text(encoding="utf-8", errors="replace")
    marker = "| `" + ai_id + "` |"
    for line in text.splitlines():
        if marker in line:
            cells = [c.strip() for c in line.split("|")]
            # cells[0] 为空串，cells[1] 为 ai_id 列，cells[2] 为名称列
            name = cells[2] if len(cells) > 2 else None
            return {"supplied": True, "found": True, "display_name": name,
                    "path": str(path)}
    return {"supplied": True, "found": False, "display_name": None, "path": str(path)}


def build_seat_card(ai_id: str = DEFAULT_AI_ID,
                    display_name: str | None = None,
                    member_table: Path | None = None,
                    as_of: str | None = None,
                    source_main_sha: str | None = None) -> dict[str, Any]:
    """生成只读席位身份卡；状态分层与不宣称项全部显式落字段。

    段 85：display_name 缺省时按 SEAT_ALIASES（已登记账户别名单一语义源）解析，
    使第二个账户可按自己身份接入；未登记 ai_id 回落 UNKNOWN，不冒充已有账户。
    默认 ai_id=hunyuan13 的既有输出与 digest 逐字不变。
    """
    if display_name is None:
        display_name = display_name_for(ai_id)
    valid = _valid_ai_id(ai_id)
    reg = member_table_registration(member_table, ai_id) if valid else {
        "supplied": member_table is not None, "registered": False,
        "path": str(member_table) if member_table is not None else None,
    }
    if not valid:
        status = "invalid_ai_id"
    elif reg["registered"]:
        status = "registered_read_only"
    elif reg["supplied"]:
        status = "unregistered_read_only"
    else:
        status = "unknown"

    card: dict[str, Any] = {
        "rule_id": RULE_ID,
        "layer": LAYER,
        "non_gate": True,
        "ai_id": ai_id,
        "display_name": display_name,
        "display_name_valid": _display_name_ok(display_name),
        "display_name_role": "显示名/席位称呼，不是 ai_id，不参与幂等键，不写入推荐记录",
        "ai_id_valid": valid,
        "ai_id_regex": multi_ai_pool.AI_ID_RE.pattern,
        "seat_status": status,
        "status_note": STATUS_NOTES[status],
        "seat_role": "seat_alias_only",
        "identity_auth_state": "unverified_no_auth_gateway",
        "identity_auth_verified": False,
        "identity_auth_note": "authenticated_ai_id 只是可信适配层身份声明，不是远端认证；真实身份认证入口未实现",
        "independence_state": "UNVERIFIED",
        "independent_inference_claimed": False,
        "blind_test_claimed": False,
        "independence_note": "无真实运行/盲输入/输出锁定证据；不从文风、评分或推荐差异反推独立推演",
        "model_identity_status": "platform_declared",
        "model_identity_claim": MODEL_IDENTITY_CLAIM,
        "model_identity_verified": False,
        "model_identity_note": "仅平台声明，非外部核验；不得据此宣称不同模型独立推演",
        "inference_mode": "unknown",
        "data_mode": "unknown",
        "write_access": "read_only",
        "recommendations_written": 0,
        "member_table": reg,
        "upstream_rules": (CLOUD_RULE_ID, POOL_RULE_ID, SAFETY_RULE_ID,
                           BOOTSTRAP_RULE_ID, FEEDBACK_RULE_ID),
        "safety_gate_1_identity_auth": "未实现",
        "idempotency_key": list(IDEMPOTENCY_KEY),
        "forbidden_units": sorted(FORBIDDEN_UNITS),
        "as_of": as_of or "UNKNOWN",
        "source_main_sha": source_main_sha or "UNKNOWN",
        "auto_write_to_cloud": False,
        "writes_recommendations": False,
        "produces_receipts": False,
        "triggers_schedule": False,
        "enables_new_trigger": False,
        "asserts_code_version": False,
        "member_independence_claimed": False,
    }
    payload = json.dumps(card, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    card["digest_sha256"] = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return card


def markdown_report(card: dict[str, Any]) -> str:
    reg = card["member_table"]
    lines = [
        "# 多 AI 共享池席位身份卡（MULTI_AI_SEAT_IDENTITY_HUNYUAN13_001，只读）", "",
        f"- 席位称呼 **{card['display_name']}**；稳定 ai_id `{card['ai_id']}`；"
        f"规则 `{card['rule_id']}`；层级 {card['layer']}；非门禁 {card['non_gate']}",
        f"- 登记状态 **{card['seat_status']}**（{card['status_note']}）；"
        f"身份核验 **{card['identity_auth_state']}**；独立性 **{card['independence_state']}**；"
        f"写入权限 **{card['write_access']}**",
        f"- 云仓成员表核对： supplied={reg['supplied']} / registered={reg['registered']}；"
        f"已写推荐记录 {card['recommendations_written']} 条；digest `{card['digest_sha256'][:16]}…`", "",
        "## 一、身份与合规", "",
        f"- `ai_id` 正则 `{card['ai_id_regex']}` → ai_id_valid={card['ai_id_valid']}；"
        f"中文「{card['display_name']}」只作 {card['display_name_role']}。",
        f"- 幂等键 `{' + '.join(card['idempotency_key'])}`；`u08_position_t` 一律拒绝。",
        f"- 席位角色 `{card['seat_role']}`：仅登记识别称呼，不产生、不复制、不冒充任何选股推荐。", "",
        "## 二、状态分层", "",
        f"- 身份核验：`{card['identity_auth_state']}`，`identity_auth_verified={card['identity_auth_verified']}`。"
        f"{card['identity_auth_note']}。",
        f"- 独立性：`{card['independence_state']}`，独立推演/盲测均未宣称。{card['independence_note']}。",
        f"- 模型身份：`{card['model_identity_status']}`（{card['model_identity_claim']}），"
        f"`model_identity_verified={card['model_identity_verified']}`；{card['model_identity_note']}。",
        f"- 推理/数据模式：`{card['inference_mode']}` / `{card['data_mode']}`（无运行证据不推断）。",
        f"- 写入权限：`{card['write_access']}`；五道安全门第 1 门「{card['safety_gate_1_identity_auth']}」；"
        "写入共享池仍须 Owner 授权审核。", "",
        "## 三、规矩对齐", "",
        f"- 上位规则：{' / '.join(card['upstream_rules'])}。",
        "- 新席位默认 `UNREGISTERED / READ_ONLY`；不得仅凭请求中自报的 ai_id 开放共享池写入。",
        "- 现有 154 条历史记录均为 `main_system_output_extraction`，不得作为 `INDEPENDENT` 独立性样本；"
        "本席位未新增任何记录。",
        "- 每日反馈入口为 `ci/multi_ai_daily_feedback.py`；席位登记不触发、不替代、不改写每日反馈回执。", "",
        "## 四、边界声明", "",
        f"- `auto_write_to_cloud={card['auto_write_to_cloud']}`、"
        f"`writes_recommendations={card['writes_recommendations']}`、"
        f"`produces_receipts={card['produces_receipts']}`、"
        f"`triggers_schedule={card['triggers_schedule']}`、"
        f"`enables_new_trigger={card['enables_new_trigger']}`、"
        f"`asserts_code_version={card['asserts_code_version']}`。",
        "- 不构成买卖建议、不下单、不投票、不覆盖主系统单元输出；不写 U08 私有数据、"
        "持仓/成本/凭证/token/secret、U27 通知 outbox、原始聊天文本或自由观点长文。",
        "- 零网络；`--member-table` 仅只读核对云仓成员表文本；`--as-of` / `--source-main-sha` "
        "仅透传已核实事实，缺省即 UNKNOWN，不臆造时间戳或 main SHA。",
        "- 状态分层：席位别名登记 / 只读身份卡 / 精确 HEAD CI / 真实自然 schedule 回执 / "
        "每日自动执行生效 / 生产验收互不冒充；文档或工具存在不等于身份认证入口已实现。", "",
        "## 五、后续前提", "",
        "- 如需本席位提交结构化推荐，须先实现真实身份认证入口并逐层通过五道安全门、"
        "字段 schema、DLP、U08 隔离、Owner 批准，且不得把历史输出抽取冒充独立推演。",
        "- 独立推演须有输入快照、规则版本、真实运行 ID、输出锁定与揭盲证据；"
        "当前无任何运行证据，保持 UNVERIFIED。", "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="只读多 AI 席位身份卡生成器")
    parser.add_argument("--ai-id", default=DEFAULT_AI_ID)
    parser.add_argument("--display-name", default=None,
                        help="缺省按 SEAT_ALIASES 已登记账户别名解析；未登记回落 UNKNOWN")
    parser.add_argument("--member-table", type=Path, default=None)
    parser.add_argument("--as-of", default=None, help="仅透传已核实时戳；缺省 UNKNOWN")
    parser.add_argument("--source-main-sha", default=None, help="仅透传已核实 SHA；缺省 UNKNOWN")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--output", type=Path, default=None,
                        help="Optional local report path; default is stdout only (no writes).")
    args = parser.parse_args(argv)
    card = build_seat_card(args.ai_id, args.display_name, args.member_table,
                           args.as_of, args.source_main_sha)
    text = json.dumps(card, ensure_ascii=False, indent=2) if args.format == "json" \
        else markdown_report(card)
    if args.output is not None:
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
