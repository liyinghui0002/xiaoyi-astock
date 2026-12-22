"""Unit evidence staging tests; writes only into a temporary per-unit directory."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.stage_unit_replay_evidence import stage_evidence


class UnitEvidenceStagingTests(unittest.TestCase):
    def test_evidence_is_copied_to_owning_unit_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = stage_evidence(root)
            self.assertEqual(len(paths), 6)
            self.assertEqual({p.parent.parent.name for p in paths},
                             {"u10_announcement", "u11_theme_sentiment",
                              "u12_risk_profile", "u13_fund_flow", "u14_market_feed",
                              "u28_pre_layout"})
            for path in paths:
                payload = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(path.parent.parent.name, payload["unit_id"])
            self.assertFalse((root / "shared_pool").exists())


if __name__ == "__main__":
    unittest.main()
