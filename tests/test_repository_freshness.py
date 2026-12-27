from __future__ import annotations

import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from ci.repository_freshness import audit_open_prs, evaluate


class RepositoryFreshnessTests(unittest.TestCase):
    def _git(self, cwd: Path, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
        )
        return result.stdout.strip()

    def _repo(self, root: Path) -> tuple[Path, Path]:
        remote = root / "remote.git"
        work = root / "work"
        remote.mkdir()
        work.mkdir()
        self._git(root, "init", "--bare", str(remote))
        self._git(work, "init", "-b", "main")
        self._git(work, "config", "user.email", "test@example.invalid")
        self._git(work, "config", "user.name", "Freshness Test")
        (work / "state.txt").write_text("base\n", encoding="utf-8")
        self._git(work, "add", "state.txt")
        self._git(work, "commit", "-m", "initial main")
        self._git(work, "remote", "add", "origin", str(remote))
        self._git(work, "push", "-u", "origin", "main")
        return remote, work

    def _commit(self, work: Path, message: str, content: str) -> None:
        (work / "state.txt").write_text(content, encoding="utf-8")
        self._git(work, "add", "state.txt")
        self._git(work, "commit", "-m", message)

    def _event(self, base_ref: str = "main", head_ref: str = "feature") -> dict:
        return {
            "number": 7,
            "pull_request": {
                "number": 7,
                "base": {
                    "ref": base_ref,
                    "sha": None,
                    "repo": {"full_name": "owner/repo"},
                },
                "head": {
                    "ref": head_ref,
                    "sha": None,
                    "repo": {"full_name": "owner/repo"},
                },
            },
        }

    def test_passes_when_head_contains_current_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, work = self._repo(root)
            self._git(work, "checkout", "-b", "feature")
            self._commit(work, "feature work", "feature\n")
            self._git(work, "push", "-u", "origin", "feature")
            result = evaluate(work, self._event())
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["base_behind_main"], 0)
        self.assertEqual(result["head_behind_base"], 0)

    def test_fails_when_pr_head_is_behind_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, work = self._repo(root)
            self._git(work, "checkout", "-b", "feature")
            self._commit(work, "feature work", "feature\n")
            self._git(work, "push", "-u", "origin", "feature")
            self._git(work, "checkout", "main")
            self._commit(work, "main advances", "main advances\n")
            self._git(work, "push", "origin", "main")
            result = evaluate(work, self._event())
        self.assertEqual(result["status"], "fail")
        self.assertIn("pull_request_head_is_behind_or_diverged_from_target_base", result["reasons"])
        self.assertEqual(result["head_behind_base"], 1)

    def test_fails_when_stacked_target_branch_is_behind_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, work = self._repo(root)
            self._git(work, "checkout", "-b", "parent")
            self._commit(work, "parent work", "parent\n")
            self._git(work, "push", "-u", "origin", "parent")
            self._git(work, "checkout", "main")
            self._commit(work, "main advances", "main advances\n")
            self._git(work, "push", "origin", "main")
            self._git(work, "checkout", "-b", "child", "parent")
            self._commit(work, "child work", "child\n")
            self._git(work, "push", "-u", "origin", "child")
            result = evaluate(work, self._event("parent", "child"))
        self.assertEqual(result["status"], "fail")
        self.assertIn("target_base_branch_is_behind_or_diverged_from_main", result["reasons"])
        self.assertEqual(result["base_behind_main"], 1)

    def test_passes_when_event_base_sha_is_old_but_current_head_contains_current_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, work = self._repo(root)
            initial_main_sha = self._git(work, "rev-parse", "main")
            self._git(work, "checkout", "-b", "feature")
            (work / "feature.txt").write_text("feature\n", encoding="utf-8")
            self._git(work, "add", "feature.txt")
            self._git(work, "commit", "-m", "feature work")
            self._git(work, "push", "-u", "origin", "feature")
            event = self._event()
            event["pull_request"]["base"]["sha"] = initial_main_sha
            event["pull_request"]["head"]["sha"] = self._git(work, "rev-parse", "feature")

            self._git(work, "checkout", "main")
            (work / "main.txt").write_text("main advances\n", encoding="utf-8")
            self._git(work, "add", "main.txt")
            self._git(work, "commit", "-m", "main advances")
            self._git(work, "push", "origin", "main")
            self._git(work, "checkout", "feature")
            self._git(work, "merge", "--no-edit", "main")
            self._git(work, "push", "origin", "feature")
            event["pull_request"]["head"]["sha"] = self._git(work, "rev-parse", "feature")
            result = evaluate(work, event)

        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["event_base_sha_stale"])
        self.assertEqual(result["base_behind_main"], 0)
        self.assertEqual(result["head_behind_base"], 0)
        self.assertEqual(result["reasons"], [])

    def test_fails_when_event_base_sha_is_old_and_current_head_does_not_contain_current_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, work = self._repo(root)
            initial_main_sha = self._git(work, "rev-parse", "main")
            self._git(work, "checkout", "-b", "feature")
            self._commit(work, "feature work", "feature\n")
            self._git(work, "push", "-u", "origin", "feature")
            event = self._event()
            event["pull_request"]["base"]["sha"] = initial_main_sha
            event["pull_request"]["head"]["sha"] = self._git(work, "rev-parse", "feature")

            self._git(work, "checkout", "main")
            (work / "main.txt").write_text("main advances\n", encoding="utf-8")
            self._git(work, "add", "main.txt")
            self._git(work, "commit", "-m", "main advances")
            self._git(work, "push", "origin", "main")
            result = evaluate(work, event)

        self.assertEqual(result["status"], "fail")
        self.assertTrue(result["event_base_sha_stale"])
        self.assertIn("pull_request_head_is_behind_or_diverged_from_target_base", result["reasons"])
        self.assertEqual(result["head_behind_base"], 1)

    def test_fails_when_refs_advance_after_the_workflow_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, work = self._repo(root)
            self._git(work, "checkout", "-b", "feature")
            self._commit(work, "feature work", "feature\\n")
            self._git(work, "push", "-u", "origin", "feature")
            event = self._event()
            event["pull_request"]["head"]["sha"] = "old-event-head-sha"
            result = evaluate(work, event)
        self.assertEqual(result["status"], "fail")
        self.assertIn("pull_request_head_advanced_since_workflow_event", result["reasons"])

    @patch("ci.repository_freshness.evaluate")
    def test_mainline_audit_reports_stale_prs_without_blocking_main(self, mocked_evaluate):
        mocked_evaluate.side_effect = [
            {"status": "pass", "pr_number": 1},
            {
                "status": "fail",
                "pr_number": 2,
                "base_ref": "main",
                "head_ref": "old-branch",
                "base_behind_main": 0,
                "head_behind_base": 19,
                "reasons": ["pull_request_head_is_behind_or_diverged_from_target_base"],
            },
        ]
        result = audit_open_prs(
            Path("."),
            [
                {"number": 1, "base": {"ref": "main"}, "head": {"ref": "fresh"}},
                {"number": 2, "base": {"ref": "main"}, "head": {"ref": "old-branch"}},
            ],
        )
        self.assertEqual(result["status"], "audit_complete_with_stale_prs")
        self.assertEqual(result["checked_count"], 2)
        self.assertEqual(result["stale_pr_count"], 1)
        self.assertEqual(result["stale_prs"][0]["pr_number"], 2)

    def test_fails_closed_when_pr_event_is_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = evaluate(Path(tmp), {"pull_request": {}})
        self.assertEqual(result["status"], "fail")
        self.assertIn("pull_request_event_missing_ref_or_number", result["reasons"])

    def test_supports_fork_head_through_github_pull_ref(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, work = self._repo(root)
            self._git(work, "checkout", "-b", "feature")
            self._commit(work, "fork feature work", "feature\\n")
            self._git(work, "push", "-u", "origin", "feature")
            self._git(work, "push", "origin", "feature:refs/pull/7/head")
            event = self._event()
            event["pull_request"]["head"]["repo"]["full_name"] = "fork/repo"
            result = evaluate(work, event)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["head_source_ref"], "refs/pull/7/head")


    def test_freshness_workflow_has_hourly_fallback_and_manual_trigger(self):
        workflow = (
            Path(__file__).resolve().parents[1]
            / ".github"
            / "workflows"
            / "pr-branch-freshness.yml"
        ).read_text(encoding="utf-8")
        self.assertIn("schedule:", workflow)
        self.assertIn("cron: '17 * * * *'", workflow)
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("workflow_call:", workflow)
        self.assertIn("checker_ref:", workflow)
        self.assertIn("default: 75074e62b3e78451544595e0ec05c8abed4a1e5e", workflow)
        self.assertIn('fetch --depth 1 origin "${{ inputs.checker_ref }}"', workflow)
        self.assertIn("Fetch canonical checker for cross-repository callers", workflow)
        self.assertIn("pull_request:", workflow)
        self.assertIn("push:", workflow)
        self.assertIn("pull-requests: read", workflow)
        self.assertNotIn("pull-requests: write", workflow)


if __name__ == "__main__":
    unittest.main()
