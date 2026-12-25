"""Regression tests for production runtime snapshot allowlisting."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci import snapshot


class SnapshotStageTests(unittest.TestCase):
    def test_u26_cases_survive_runtime_data_save_and_next_workflow_restore(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            staging = root / "staging"
            cases = data / "units" / "u26_learning" / "cases.jsonl"
            cases.parent.mkdir(parents=True, exist_ok=True)
            cases.write_text('{"case_id":"u01:000001:2026-12-25","status":"pending"}\\n', encoding="utf-8")
            (cases.parent / "test").mkdir()
            (cases.parent / "test" / "cases.jsonl").write_text('{"case_id":"test-only"}\\n', encoding="utf-8")
            (cases.parent / "cases.test.jsonl").write_text('{"case_id":"test-mode"}\\n', encoding="utf-8")
            private = data / "units" / "u08_position_t" / "state.sqlite"
            private.parent.mkdir(parents=True, exist_ok=True)
            private.write_text("private holdings", encoding="utf-8")

            with patch.object(snapshot, "DATA", data):
                snapshot._stage(staging)

            remote = root / "runtime-data.git"
            work = root / "save-worktree"
            fresh = root / "next-workflow"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            subprocess.run(["git", "init", str(work)], check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=work, check=True)
            subprocess.run(["git", "config", "user.name", "Snapshot Test"], cwd=work, check=True)
            shutil.copytree(staging / "data", work / "data")
            subprocess.run(["git", "add", "data"], cwd=work, check=True)
            subprocess.run(["git", "commit", "-m", "runtime snapshot test"], cwd=work, check=True, capture_output=True)
            subprocess.run(["git", "branch", "-M", "runtime-data"], cwd=work, check=True)
            subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=work, check=True)
            subprocess.run(["git", "push", "-u", "origin", "runtime-data"], cwd=work, check=True, capture_output=True)
            subprocess.run(["git", "clone", "--branch", "runtime-data", str(remote), str(fresh)],
                           check=True, capture_output=True)
            shutil.rmtree(fresh / "data")

            with patch.object(snapshot, "ROOT", fresh), patch.object(snapshot, "DATA", fresh / "data"):
                snapshot.restore()

            restored = fresh / "data" / "units" / "u26_learning" / "cases.jsonl"
            self.assertTrue(restored.is_file())
            self.assertEqual(restored.read_text(encoding="utf-8"), cases.read_text(encoding="utf-8"))
            self.assertFalse((fresh / "data" / "units" / "u26_learning" / "test" / "cases.jsonl").exists())
            self.assertFalse((fresh / "data" / "units" / "u26_learning" / "cases.test.jsonl").exists())
            self.assertFalse((fresh / "data" / "units" / "u08_position_t").exists())

    def test_empty_production_cases_jsonl_is_staged_for_runtime_restore(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            cases = data / "units" / "u26_learning" / "cases.jsonl"
            cases.parent.mkdir(parents=True, exist_ok=True)
            cases.write_text("", encoding="utf-8")
            staging = root / "staging"
            with patch.object(snapshot, "DATA", data):
                snapshot._stage(staging)
            staged = staging / "data" / "units" / "u26_learning" / "cases.jsonl"
            self.assertTrue(staged.is_file())
            self.assertEqual(staged.stat().st_size, 0)

    def test_u26_production_cases_are_staged_but_private_and_test_data_are_not(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            staging = root / "staging"

            def put(relative: str, value: str = "x") -> None:
                path = data / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value, encoding="utf-8")

            put("units/u26_learning/state.sqlite")
            put("units/u26_learning/config.json", "{}")
            put("units/u26_learning/cases.jsonl", '{"key":"u01:000001:2026-12-22"}')
            put("units/u26_learning/test/cases.jsonl", '{"key":"test-only"}')
            put("units/u08_position_t/state.sqlite", "private holdings")
            put("units/u01_leader/state.sqlite")

            with patch.object(snapshot, "DATA", data):
                snapshot._stage(staging)

            staged = staging / "data" / "units"
            self.assertTrue((staged / "u26_learning" / "cases.jsonl").is_file())
            self.assertTrue((staged / "u26_learning" / "state.sqlite").is_file())
            self.assertTrue((staged / "u26_learning" / "config.json").is_file())
            self.assertFalse((staged / "u26_learning" / "test" / "cases.jsonl").exists())
            self.assertFalse((staged / "u08_position_t").exists())
            self.assertTrue((staged / "u01_leader" / "state.sqlite").is_file())

    def test_u26_cases_symlink_to_private_u08_file_is_not_staged(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            staging = root / "staging"
            private = data / "units" / "u08_position_t" / "private.jsonl"
            private.parent.mkdir(parents=True, exist_ok=True)
            private.write_text('{"holding":"private"}\\n', encoding="utf-8")
            cases = data / "units" / "u26_learning" / "cases.jsonl"
            cases.parent.mkdir(parents=True, exist_ok=True)
            cases.symlink_to(private)

            with patch.object(snapshot, "DATA", data):
                snapshot._stage(staging)

            self.assertFalse((staging / "data" / "units" / "u26_learning" / "cases.jsonl").exists())

    def test_symlinked_unit_directory_cannot_bypass_private_unit_exclusion(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = root / "data"
            staging = root / "staging"
            private = data / "units" / "u08_position_t"
            private.mkdir(parents=True)
            (private / "state.sqlite").write_text("private holdings", encoding="utf-8")
            units = data / "units"
            (units / "u26_learning").symlink_to(private, target_is_directory=True)

            with patch.object(snapshot, "DATA", data):
                snapshot._stage(staging)

            self.assertFalse((staging / "data" / "units" / "u26_learning").exists())
            self.assertFalse((staging / "data" / "units" / "u08_position_t").exists())


if __name__ == "__main__":
    unittest.main()
