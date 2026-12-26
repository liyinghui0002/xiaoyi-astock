import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ci.restore_market_universe as restore_module
from ci.restore_market_universe import is_complete_market_fact, restore_market_universe
from ci import run_all_market_live_test as live_test
from ci.run_group import GROUPS, PRIVATE_NEVER_CI, main as run_group_main
from registry import UNITS
from ci.run_all_market_live_test import PRIVATE


class LiveMarketTestIsolationTests(unittest.TestCase):
    def test_market_universe_requires_complete_quality_contract(self):
        fact = {
            "quality": {"status": "ok", "market_count_reported": 2, "reconciliation_gap": 0},
            "payload": [{"symbol": "sh600000"}, {"symbol": "sz000001"}],
        }
        self.assertTrue(is_complete_market_fact(fact))
        fact["quality"]["status"] = "partial"
        self.assertFalse(is_complete_market_fact(fact))

    def test_market_universe_rejects_non_string_blank_and_duplicate_symbols(self):
        base = {
            "quality": {"status": "ok", "market_count_reported": 2, "reconciliation_gap": 0},
            "payload": [{"symbol": "sh600000"}, {"symbol": "sz000001"}],
        }
        malformed_symbols = ([{"symbol": []}, {"symbol": "sz000001"}],
                             [{"symbol": {"code": "sh600000"}}, {"symbol": "sz000001"}],
                             [{"symbol": 600000}, {"symbol": "sz000001"}],
                             [{"symbol": " "}, {"symbol": "sz000001"}],
                             [{"symbol": "sh600000"}, {"symbol": "sh600000"}])
        for payload in malformed_symbols:
            with self.subTest(payload=payload):
                self.assertFalse(is_complete_market_fact({**base, "payload": payload}))

    def test_market_universe_rejects_non_positive_reported_market_count(self):
        base = {
            "quality": {"status": "ok", "market_count_reported": 2, "reconciliation_gap": 0},
            "payload": [{"symbol": "sh600000"}, {"symbol": "sz000001"}],
        }
        for reported in (0, -1, True, 2.5):
            with self.subTest(reported=reported):
                quality = {**base["quality"], "market_count_reported": reported}
                self.assertFalse(is_complete_market_fact({**base, "quality": quality}))

    def test_all_group_covers_registry_but_private_u08_is_excluded_at_runner(self):
        self.assertEqual(set(GROUPS["all"]), set(UNITS) - PRIVATE)
        self.assertEqual(PRIVATE, {"u08_position_t"})
        self.assertTrue(PRIVATE.issubset(UNITS))
        self.assertTrue(PRIVATE.issubset(PRIVATE_NEVER_CI))

    def test_all_group_refuses_normal_mode_before_creating_state(self):
        with patch.object(sys, "argv", ["run_group.py", "--group", "all", "--mode", "normal"]), \
             patch("ci.run_group.ensure_dirs") as ensure:
            result = run_group_main()
        self.assertEqual(result, 2)
        ensure.assert_not_called()


    def test_main_reports_public_unit_count_before_runner_failure_check(self):
        failed = subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="synthetic runner failure")
        with patch.object(live_test, "restore_market_universe") as restore:
            with patch.object(live_test, "run", return_value=failed):
                self.assertEqual(live_test.main(), 4)
            restore.assert_called_once_with(live_test.POOL_TEST)

    def test_restore_rejects_explicit_production_pool_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            test_pool = root / "data" / "shared_pool-test"
            production_pool = root / "data" / "shared_pool"
            with patch.object(restore_module, "POOL_TEST", test_pool):
                with self.assertRaisesRegex(ValueError, "only permits the isolated POOL_TEST"):
                    restore_market_universe(production_pool)
            self.assertFalse(production_pool.exists())
            self.assertFalse(test_pool.exists())

    def test_restore_cli_rejects_production_target_before_git_fetch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            production_pool = root / "data" / "shared_pool"
            test_pool = root / "data" / "shared_pool-test"
            argv = ["restore_market_universe.py", "--target-pool", str(production_pool)]
            with patch.object(restore_module, "POOL", production_pool), \
                 patch.object(restore_module, "POOL_TEST", test_pool), \
                 patch.object(sys, "argv", argv), \
                 patch.object(restore_module.subprocess, "run") as git_run:
                with self.assertRaisesRegex(ValueError, "only permits the isolated POOL_TEST"):
                    restore_module.main()
                git_run.assert_not_called()
            self.assertFalse(production_pool.exists())
            self.assertFalse(test_pool.exists())

    def test_restore_rejects_test_pool_aliasing_production_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            production_pool = Path(tmp) / "shared_pool"
            with patch.object(restore_module, "POOL", production_pool), \
                 patch.object(restore_module, "POOL_TEST", production_pool):
                with self.assertRaisesRegex(RuntimeError, "POOL_TEST resolves to the production POOL"):
                    restore_market_universe()
            self.assertFalse(production_pool.exists())

    def test_restore_rejects_untrusted_market_fact_dates_before_writing(self):
        for bad_date in ("/tmp/xiaoyi-escape", "../../../xiaoyi-escape", "2026-02-30", "20261225"):
            with self.subTest(data_date=bad_date), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                test_pool = root / "data" / "shared_pool-test"
                production_pool = root / "data" / "shared_pool"
                fact = {
                    "data_date": bad_date,
                    "quality": {"status": "ok", "market_count_reported": 1, "reconciliation_gap": 0},
                    "payload": [{"symbol": "sh600000"}],
                }
                compressed = gzip.compress(json.dumps(fact).encode("utf-8"))

                def fake_git_run(args, **kwargs):
                    if args[1] == "fetch":
                        return subprocess.CompletedProcess(args, 0, "", "")
                    if args[1] == "ls-tree":
                        path = "data/shared_pool/facts/market_all/2026-12-25/latest.json.gz"
                        return subprocess.CompletedProcess(args, 0, path + "\n", "")
                    raise AssertionError(f"unexpected git command: {args}")

                with patch.object(restore_module, "ROOT", root):
                    with patch.object(restore_module, "POOL_TEST", test_pool):
                        with patch.object(restore_module, "POOL", production_pool):
                            with patch.object(restore_module.subprocess, "run", side_effect=fake_git_run):
                                with patch.object(restore_module, "git_bytes", return_value=compressed):
                                    result = restore_market_universe()

                self.assertEqual(result["reason"], "invalid_market_fact_data_date")
                self.assertFalse(test_pool.exists())
                self.assertFalse(production_pool.exists())

    def test_restore_rejects_symlink_escape_from_test_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            test_pool = root / "data" / "shared_pool-test"
            production_pool = root / "data" / "shared_pool"
            outside = root / "outside"
            outside.mkdir()
            (test_pool / "facts").mkdir(parents=True)
            (test_pool / "facts" / "market_all").symlink_to(outside, target_is_directory=True)
            fact = {
                "data_date": "2026-12-25",
                "quality": {"status": "ok", "market_count_reported": 1, "reconciliation_gap": 0},
                "payload": [{"symbol": "sh600000"}],
            }
            compressed = gzip.compress(json.dumps(fact).encode("utf-8"))

            def fake_git_run(args, **kwargs):
                if args[1] == "fetch":
                    return subprocess.CompletedProcess(args, 0, "", "")
                if args[1] == "ls-tree":
                    path = "data/shared_pool/facts/market_all/2026-12-25/latest.json.gz"
                    return subprocess.CompletedProcess(args, 0, path + "\n", "")
                raise AssertionError(f"unexpected git command: {args}")

            with patch.object(restore_module, "ROOT", root):
                with patch.object(restore_module, "POOL_TEST", test_pool):
                    with patch.object(restore_module, "POOL", production_pool):
                        with patch.object(restore_module.subprocess, "run", side_effect=fake_git_run):
                            with patch.object(restore_module, "git_bytes", return_value=compressed):
                                result = restore_market_universe()

            self.assertEqual(result["reason"], "market_fact_destination_escapes_pool_test")
            self.assertEqual(list(outside.iterdir()), [])
            self.assertFalse(production_pool.exists())

    def test_restore_defaults_to_test_pool_and_leaves_production_pool_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            test_pool = root / "data" / "shared_pool-test"
            production_pool = root / "data" / "shared_pool"
            fact = {
                "data_date": "2026-12-25",
                "quality": {"status": "ok", "market_count_reported": 1, "reconciliation_gap": 0},
                "payload": [{"symbol": "sh600000"}],
            }
            compressed = gzip.compress(json.dumps(fact).encode("utf-8"))

            def fake_git_run(args, **kwargs):
                if args[1] == "fetch":
                    return subprocess.CompletedProcess(args, 0, "", "")
                if args[1] == "ls-tree":
                    return subprocess.CompletedProcess(
                        args, 0,
                        "data/shared_pool/facts/market_all/2026-12-25/latest.json.gz\n", "",
                    )
                raise AssertionError(f"unexpected git command: {args}")

            with patch.object(restore_module, "ROOT", root), \
                 patch.object(restore_module, "POOL_TEST", test_pool), \
                 patch.object(restore_module.subprocess, "run", side_effect=fake_git_run), \
                 patch.object(restore_module, "git_bytes", return_value=compressed):
                result = restore_market_universe()

            restored = test_pool / "facts" / "market_all" / "2026-12-25" / "latest.json"
            self.assertEqual(result["status"], "restored")
            self.assertTrue(restored.is_file())
            self.assertFalse(production_pool.exists())


    def test_restore_skips_corrupt_or_malformed_newer_candidates_and_uses_older_complete_snapshot(self):
        older_path = "data/shared_pool/facts/market_all/2026-12-25/latest.json.gz"
        newer_path = "data/shared_pool/facts/market_all/2026-12-26/latest.json.gz"
        older_fact = {
            "data_date": "2026-12-25",
            "quality": {"status": "ok", "market_count_reported": 1, "reconciliation_gap": 0},
            "payload": [{"symbol": "sh600000"}],
        }
        malformed_candidates = {
            "truncated_gzip": gzip.compress(json.dumps({
                "data_date": "2026-12-26",
                "quality": {"status": "ok", "market_count_reported": 1, "reconciliation_gap": 0},
                "payload": [{"symbol": "sz000001"}],
            }).encode("utf-8"))[:-8],
            "corrupt_gzip": b"\x1f\x8b\x08\x00corrupt-stream",
            "json_list": gzip.compress(b"[]"),
            "json_null": gzip.compress(b"null"),
            "malformed_quality": gzip.compress(json.dumps({
                "data_date": "2026-12-26", "quality": [],
                "payload": [{"symbol": "sz000001"}],
            }).encode("utf-8")),
        }
        for label, newer_bytes in malformed_candidates.items():
            with self.subTest(candidate=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                test_pool = root / "data" / "shared_pool-test"
                production_pool = root / "data" / "shared_pool"
                compressed_by_path = {
                    older_path: gzip.compress(json.dumps(older_fact).encode("utf-8")),
                    newer_path: newer_bytes,
                }

                def fake_git_run(args, **kwargs):
                    if args[1] == "fetch":
                        return subprocess.CompletedProcess(args, 0, "", "")
                    if args[1] == "ls-tree":
                        return subprocess.CompletedProcess(
                            args, 0, older_path + "\n" + newer_path + "\n", "",
                        )
                    raise AssertionError(f"unexpected git command: {args}")

                def fake_git_bytes(*args):
                    path = args[1].removeprefix("FETCH_HEAD:")
                    return compressed_by_path[path]

                with (
                    patch.object(restore_module, "ROOT", root),
                    patch.object(restore_module, "POOL_TEST", test_pool),
                    patch.object(restore_module, "POOL", production_pool),
                    patch.object(restore_module.subprocess, "run", side_effect=fake_git_run),
                    patch.object(restore_module, "git_bytes", side_effect=fake_git_bytes),
                ):
                    result = restore_market_universe()

                restored = test_pool / "facts" / "market_all" / "2026-12-25" / "latest.json"
                self.assertEqual(result["status"], "restored")
                self.assertEqual(result["source_path"], older_path)
                self.assertEqual(result["rejected_newer_candidates"], 1)
                self.assertTrue(restored.is_file())
                self.assertEqual(json.loads(restored.read_text(encoding="utf-8")), older_fact)
                self.assertFalse(production_pool.exists())


if __name__ == "__main__":
    unittest.main()
