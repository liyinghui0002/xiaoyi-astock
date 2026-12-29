"""runtime-data restore 安全（2026-12-29）：瞬时 fetch 失败不得冷启动覆盖既有快照。

教训：12-28 17:40 CST restore 报 "couldn't find remote ref runtime-data"（16:48 刚成功
push 过 d9779e26），被当作"分支不存在"冷启动 → save 只带 1 份回执 force 覆盖，
36 份历史回执丢失。
"""
import os
import unittest
from unittest.mock import patch

from ci import snapshot as snap


class _R:
    def __init__(self, rc, out="", err=""):
        self.returncode = rc
        self.stdout = out
        self.stderr = err


class RestoreSafetyTests(unittest.TestCase):
    def setUp(self):
        os.environ.pop("XIAOYI_SNAPSHOT_RESTORE_FAILED", None)

    def tearDown(self):
        os.environ.pop("XIAOYI_SNAPSHOT_RESTORE_FAILED", None)

    def test_fetch_fail_confirmed_missing_branch_cold_starts(self):
        calls = [_R(1, "", "couldn't find remote ref"), _R(1, "", "x"),
                 _R(1, "", "x"), _R(0, "", "")]  # 3 fetch + ls-remote(empty=missing)
        with patch.object(snap, "git", side_effect=calls), \
             patch.object(snap.time, "sleep"):
            snap.restore()
        self.assertNotEqual(os.environ.get("XIAOYI_SNAPSHOT_RESTORE_FAILED"), "1")

    def test_fetch_fail_unconfirmable_blocks_save(self):
        calls = [_R(1, "", "couldn't find remote ref"), _R(1, "", "x"),
                 _R(1, "", "x"), _R(1, "", "network error")]  # ls-remote also fails
        with patch.object(snap, "git", side_effect=calls), \
             patch.object(snap.time, "sleep"):
            snap.restore()
        self.assertEqual(os.environ.get("XIAOYI_SNAPSHOT_RESTORE_FAILED"), "1")
        with patch.object(snap, "_stage") as stage:
            snap.save()
        stage.assert_not_called()

    def test_fetch_success_after_retry_does_not_block(self):
        calls = [_R(1, "", "transient"), _R(0, "", "")]
        with patch.object(snap, "git", side_effect=calls) as g, \
             patch.object(snap.time, "sleep"):
            # fetch 成功后进入 checkout/reset 等；用 side_effect 不足会报错，故仅验证不设 flag
            try:
                snap.restore()
            except StopIteration:
                pass
        self.assertNotEqual(os.environ.get("XIAOYI_SNAPSHOT_RESTORE_FAILED"), "1")


if __name__ == "__main__":
    unittest.main()
