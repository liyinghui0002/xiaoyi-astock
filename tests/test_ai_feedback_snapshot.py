"""AI feedback runtime snapshot privacy and persistence tests."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci import snapshot


class AIFeedbackSnapshotTests(unittest.TestCase):
    def test_copies_public_json_and_excludes_u08(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "data" / "ai_feedback"
            public = root / "inbox" / "doubao" / "u01_leader" / "events.jsonl"
            private = root / "inbox" / "local" / "u08_position_t" / "latest.json"
            raw = root / "raw" / "qwen" / "u02_second_leader" / "evt-1.json"
            ignored = root / "raw" / "qwen" / "u02_second_leader" / "notes.txt"
            for path in (public, private, raw, ignored):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("{}", encoding="utf-8")
            staging = Path(td) / "stage"
            with patch.object(snapshot, "DATA", Path(td) / "data"):
                copied = snapshot._copy_ai_feedback(staging)
            self.assertEqual(copied, 2)
            self.assertTrue((staging / "data/ai_feedback/inbox/doubao/u01_leader/events.jsonl").exists())
            self.assertTrue((staging / "data/ai_feedback/raw/qwen/u02_second_leader/evt-1.json").exists())
            self.assertFalse((staging / "data/ai_feedback/inbox/local/u08_position_t/latest.json").exists())
            self.assertFalse((staging / "data/ai_feedback/raw/qwen/u02_second_leader/notes.txt").exists())


if __name__ == "__main__":
    unittest.main()
