"""E-164 防复发静态检查：scheduled-run.yml 的单元 step 与通知 step 都必须传 U27 双 vars。

背景：PR #241 修复的 E-164 中，`分组运行单元` step 只在 worker step（`处理U27通知outbox`）
传了 U27 vars，导致 U27 enqueue 永远 default-off。本测试用纯文本解析（不依赖 PyYAML），
对两个关键 step 做静态契约检查，防止未来改 workflow 时只改一边。
"""
import re
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "scheduled-run.yml"

# 必须同时携带 U27 双 vars 的 step 名前缀（完整 step 名可能带后缀，如「处理U27通知outbox（双重opt-in…）」）
REQUIRED_STEPS = ("分组运行单元", "处理U27通知outbox")
# 必须从仓库 variables 注入，不允许硬编码字面量
REQUIRED_ENV = (
    "U27_NOTIFICATIONS_ENABLED: ${{ vars.U27_NOTIFICATIONS_ENABLED }}",
    "U27_NOTIFICATIONS_APPROVED: ${{ vars.U27_NOTIFICATIONS_APPROVED }}",
)

_STEP_HEADER = re.compile(r"^(\s*)-\s+name:\s*(.+?)\s*$")


def _split_steps(text: str) -> dict[str, str]:
    """把 workflow 文本按 step 粗分为 {step_name: step_body}。

    仅识别形如 `      - name: xxx` 的列表项头；块结束于下一个同/浅缩进的
    `- name:` 头，或任一非缩进行（job 顶层键）。这是防复发检查所需的最小解析，
    不追求完整 YAML 语义。
    """
    steps: dict[str, list[tuple[str, str]]] = {}
    current_name: str | None = None
    current_indent: str = ""
    for line in text.splitlines():
        m = _STEP_HEADER.match(line)
        if m:
            indent, name = m.group(1), m.group(2)
            if current_name is not None and len(indent) < len(current_indent):
                # 缩进变浅：当前 job 的 step 列表结束
                current_name = None
                current_indent = ""
                continue
            current_name, current_indent = name, indent
            steps.setdefault(name, [])
            continue
        if current_name is None:
            continue
        if line and not line.startswith((" ", "\t", "#")):
            # job/顶层键出现，step 列表结束
            current_name = None
            current_indent = ""
            continue
        steps[current_name].append((current_indent, line))
    return {name: "\n".join(line for _, line in body) for name, body in steps.items()}


class ScheduledRunU27VarsStaticGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding="utf-8")
        cls.steps = _split_steps(cls.text)

    def _matching_steps(self, prefix: str) -> list[tuple[str, str]]:
        return [(name, body) for name, body in self.steps.items() if name.startswith(prefix)]

    def test_required_steps_exist(self):
        for prefix in REQUIRED_STEPS:
            self.assertTrue(
                self._matching_steps(prefix),
                f"缺少必需 step（前缀匹配）：{prefix}",
            )

    def test_both_steps_carry_u27_vars_from_repo_variables(self):
        for prefix in REQUIRED_STEPS:
            matches = self._matching_steps(prefix)
            self.assertTrue(matches, f"缺少 step：{prefix}")
            for name, body in matches:
                self.assertTrue(body, f"step「{name}」内容为空")
                for required in REQUIRED_ENV:
                    self.assertIn(
                        required, body,
                        f"step「{name}」的 env 必须包含 `{required}`（E-164：单元 step 与通知 step 都要传）",
                    )

    def test_u27_vars_not_hardcoded(self):
        # 双重 opt-in 语义：值必须来自 vars 注入，不允许在 workflow 里写死 true/false
        for line in self.text.splitlines():
            stripped = line.strip()
            if stripped.startswith(("U27_NOTIFICATIONS_ENABLED:", "U27_NOTIFICATIONS_APPROVED:")):
                self.assertIn(
                    "${{ vars.", stripped,
                    f"U27 开关必须从 vars 注入而非硬编码：{stripped}",
                )


if __name__ == "__main__":
    unittest.main()
