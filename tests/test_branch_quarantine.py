import unittest
from datetime import datetime, timezone, timedelta

from ci.branch_quarantine import process_entry, archive_ref_for


NOW = datetime(2026, 12, 27, 23, 30, tzinfo=timezone.utc)
BRANCH = "docs/old-candidate"
SHA = "a" * 40
MAIN = "b" * 40
PR = 77


def entry(status="eligible"):
    return {
        "source_pr": PR,
        "branch": BRANCH,
        "expected_sha": SHA,
        "reviewed_main_sha": MAIN,
        "status": status,
        "proof": {
            "fully_superseded": True,
            "unique_content_migrated": True,
            "dependencies_checked": True,
            "evidence": ["main contains migrated content", "no open PR head/base references this branch"],
        },
    }


class FakeAPI:
    def __init__(self):
        self.main = MAIN
        self.branches = {BRANCH: {"commit": {"sha": SHA}, "protected": False}}
        self.refs = {}
        self.open_prs = []
        self.pr = {"state": "closed", "head": {"ref": BRANCH, "sha": SHA}, "merged_at": None}
        self.runs = {}
        self.deleted = []

    def main_sha(self):
        return self.main

    def compare(self, base, head):
        return {"behind_by": 0}

    def get_pr(self, number):
        return self.pr

    def list_open_prs(self):
        return self.open_prs

    def get_branch(self, branch):
        return self.branches.get(branch)

    def get_ref(self, ref):
        sha = self.refs.get(ref)
        return {"object": {"sha": sha}} if sha else None

    def create_ref(self, ref, sha):
        self.refs[ref] = sha

    def delete_ref(self, ref):
        self.deleted.append(ref)
        self.refs.pop(ref, None)
        self.branches.pop(ref, None)

    def list_runs(self, branch):
        return self.runs.get(branch, [])


class BranchQuarantineTests(unittest.TestCase):
    def test_archive_is_verified_before_original_branch_is_removed(self):
        api = FakeAPI()
        item = entry()
        result = process_entry(item, api, NOW)
        archive = archive_ref_for(item)
        self.assertEqual(result, "quarantined")
        self.assertEqual(api.refs[archive], SHA)
        self.assertNotIn(BRANCH, api.branches)
        self.assertEqual(item["status"], "quarantined")
        self.assertEqual(item["archived_sha"], SHA)

    def test_open_pr_head_dependency_prevents_quarantine(self):
        api = FakeAPI()
        api.open_prs = [{"head": {"ref": BRANCH}, "base": {"ref": "main"}}]
        item = entry()
        result = process_entry(item, api, NOW)
        self.assertEqual(result, "waiting_for_dependency")
        self.assertIn(BRANCH, api.branches)
        self.assertFalse(api.refs)

    def test_open_pr_base_dependency_prevents_quarantine(self):
        api = FakeAPI()
        api.open_prs = [{"head": {"ref": "feature"}, "base": {"ref": BRANCH}}]
        item = entry()
        self.assertEqual(process_entry(item, api, NOW), "waiting_for_dependency")
        self.assertIn(BRANCH, api.branches)

    def test_changed_source_sha_requires_manual_review(self):
        api = FakeAPI()
        api.branches[BRANCH]["commit"]["sha"] = "c" * 40
        item = entry()
        self.assertEqual(process_entry(item, api, NOW), "hold_review")
        self.assertIn(BRANCH, api.branches)
        self.assertFalse(api.refs)

    def test_protected_branch_is_never_quarantined(self):
        api = FakeAPI()
        api.branches[BRANCH]["protected"] = True
        item = entry()
        self.assertEqual(process_entry(item, api, NOW), "protected")
        self.assertIn(BRANCH, api.branches)

    def test_incomplete_supersession_proof_is_held(self):
        api = FakeAPI()
        item = entry()
        item["proof"]["unique_content_migrated"] = False
        self.assertEqual(process_entry(item, api, NOW), "hold_review")
        self.assertIn(BRANCH, api.branches)

    def test_reviewed_main_must_be_ancestor_of_current_main(self):
        api = FakeAPI()
        api.compare = lambda base, head: {"behind_by": 1}
        item = entry()
        self.assertEqual(process_entry(item, api, NOW), "waiting_for_mainline")
        self.assertIn(BRANCH, api.branches)

    def test_no_permanent_delete_before_50_days(self):
        api = FakeAPI()
        item = entry("quarantined")
        item.update({
            "archive_ref": "archive/quarantine/test",
            "archived_sha": SHA,
            "quarantined_at": (NOW - timedelta(days=49)).isoformat(),
        })
        api.branches.pop(BRANCH)
        api.refs[item["archive_ref"]] = SHA
        self.assertEqual(process_entry(item, api, NOW), "retained")
        self.assertIn(item["archive_ref"], api.refs)

    def test_permanent_delete_after_50_unused_days(self):
        api = FakeAPI()
        item = entry("quarantined")
        item.update({
            "archive_ref": "archive/quarantine/test",
            "archived_sha": SHA,
            "quarantined_at": (NOW - timedelta(days=50, seconds=1)).isoformat(),
        })
        api.branches.pop(BRANCH)
        api.refs[item["archive_ref"]] = SHA
        self.assertEqual(process_entry(item, api, NOW), "deleted")
        self.assertNotIn(item["archive_ref"], api.refs)
        self.assertEqual(item["status"], "deleted")

    def test_new_workflow_run_after_quarantine_blocks_deletion(self):
        api = FakeAPI()
        item = entry("quarantined")
        quarantine_time = NOW - timedelta(days=60)
        item.update({
            "archive_ref": "archive/quarantine/test",
            "archived_sha": SHA,
            "quarantined_at": quarantine_time.isoformat(),
        })
        api.branches.pop(BRANCH)
        api.refs[item["archive_ref"]] = SHA
        api.runs[item["archive_ref"]] = [{"created_at": (NOW - timedelta(days=1)).isoformat()}]
        self.assertEqual(process_entry(item, api, NOW), "hold_used")
        self.assertIn(item["archive_ref"], api.refs)

    def test_recreated_original_branch_blocks_deletion(self):
        api = FakeAPI()
        item = entry("quarantined")
        item.update({
            "archive_ref": "archive/quarantine/test",
            "archived_sha": SHA,
            "quarantined_at": (NOW - timedelta(days=60)).isoformat(),
        })
        api.refs[item["archive_ref"]] = SHA
        self.assertEqual(process_entry(item, api, NOW), "hold_used")
        self.assertIn(item["archive_ref"], api.refs)

    def test_changed_quarantine_sha_blocks_deletion(self):
        api = FakeAPI()
        item = entry("quarantined")
        item.update({
            "archive_ref": "archive/quarantine/test",
            "archived_sha": SHA,
            "quarantined_at": (NOW - timedelta(days=60)).isoformat(),
        })
        api.branches.pop(BRANCH)
        api.refs[item["archive_ref"]] = "d" * 40
        self.assertEqual(process_entry(item, api, NOW), "hold_used")
        self.assertIn(item["archive_ref"], api.refs)

    def test_open_pr_use_of_quarantine_ref_blocks_deletion(self):
        api = FakeAPI()
        item = entry("quarantined")
        item.update({
            "archive_ref": "archive/quarantine/test",
            "archived_sha": SHA,
            "quarantined_at": (NOW - timedelta(days=60)).isoformat(),
        })
        api.branches.pop(BRANCH)
        api.refs[item["archive_ref"]] = SHA
        api.open_prs = [{"head": {"ref": item["archive_ref"]}, "base": {"ref": "main"}}]
        self.assertEqual(process_entry(item, api, NOW), "hold_used")
        self.assertIn(item["archive_ref"], api.refs)



    def test_open_pr_use_of_preexisting_archive_ref_prevents_quarantine(self):
        api = FakeAPI()
        archive = archive_ref_for(entry())
        api.refs[archive] = SHA
        api.open_prs = [{"head": {"ref": "feature"}, "base": {"ref": archive}}]
        item = entry()
        self.assertEqual(process_entry(item, api, NOW), "waiting_for_dependency")
        self.assertIn(BRANCH, api.branches)
        self.assertEqual(api.refs[archive], SHA)


    def test_repeated_no_use_sweep_does_not_create_daily_manifest_churn(self):
        import json
        api = FakeAPI()
        item = entry("quarantined")
        item.update({
            "archive_ref": "archive/quarantine/test",
            "archived_sha": SHA,
            "quarantined_at": (NOW - timedelta(days=10)).isoformat(),
        })
        api.branches.pop(BRANCH)
        api.refs[item["archive_ref"]] = SHA
        self.assertEqual(process_entry(item, api, NOW), "retained")
        first = json.dumps(item, sort_keys=True)
        self.assertEqual(process_entry(item, api, NOW + timedelta(days=1)), "retained")
        second = json.dumps(item, sort_keys=True)
        self.assertEqual(first, second)


    def test_missing_source_and_archive_refs_are_held_for_manual_review(self):
        api = FakeAPI()
        api.branches.pop(BRANCH)
        item = entry()
        result = process_entry(item, api, NOW, allow_mutations=False)
        self.assertEqual(result, "archive_missing_hold")
        self.assertNotIn(BRANCH, api.branches)
        self.assertFalse(api.refs)
        self.assertFalse(api.deleted)
        self.assertEqual(item["status"], "archive_missing_hold")

    def test_restored_exact_archive_ref_is_ready_without_deleting_anything(self):
        api = FakeAPI()
        api.branches.pop(BRANCH)
        item = entry()
        archive = archive_ref_for(item)
        api.refs[archive] = SHA
        result = process_entry(item, api, NOW, allow_mutations=False)
        self.assertEqual(result, "ready_for_confirmed_quarantine")
        self.assertNotIn(BRANCH, api.branches)
        self.assertEqual(api.refs[archive], SHA)
        self.assertFalse(api.deleted)
        self.assertEqual(item["status"], "eligible")
        self.assertNotIn("archive_ref", item)
        self.assertNotIn("quarantined_at", item)

    def test_main_branch_can_never_be_quarantined(self):
        api = FakeAPI()
        item = entry()
        item["branch"] = "main"
        self.assertEqual(process_entry(item, api, NOW), "hold_review")
        self.assertFalse(api.refs)


    def test_read_only_audit_does_not_create_or_remove_source_refs(self):
        api = FakeAPI()
        item = entry()
        result = process_entry(item, api, NOW, allow_mutations=False)
        self.assertEqual(result, "would_create_archive")
        self.assertIn(BRANCH, api.branches)
        self.assertFalse(api.refs)
        self.assertFalse(api.deleted)

    def test_read_only_audit_does_not_delete_expired_archive_ref(self):
        api = FakeAPI()
        item = entry("quarantined")
        item.update({
            "archive_ref": "archive/quarantine/test",
            "archived_sha": SHA,
            "quarantined_at": (NOW - timedelta(days=60)).isoformat(),
        })
        api.branches.pop(BRANCH)
        api.refs[item["archive_ref"]] = SHA
        result = process_entry(item, api, NOW, allow_mutations=False)
        self.assertEqual(result, "retention_elapsed_pending_confirmation")
        self.assertIn(item["archive_ref"], api.refs)
        self.assertFalse(api.deleted)

    def test_audit_workflow_is_read_only_and_reuses_existing_freshness_schedule(self):
        from pathlib import Path
        workflow = Path(".github/workflows/branch-quarantine-retention.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_run:", workflow)
        self.assertIn('workflows: ["Pull request branch freshness"]', workflow)
        self.assertIn("types: [completed]", workflow)
        self.assertNotIn("branches: [main]", workflow)
        self.assertNotIn("github.event.workflow_run.event", workflow)
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("github.event.workflow_run.conclusion == 'success'", workflow)
        self.assertIn("contents: read", workflow)
        self.assertIn("pull-requests: read", workflow)
        self.assertIn("actions: read", workflow)
        self.assertIn("--audit", workflow)
        self.assertNotIn("schedule:", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertNotIn("--apply", workflow)
        self.assertNotIn("confirm_ref_deletions", workflow)


if __name__ == "__main__":
    unittest.main()
