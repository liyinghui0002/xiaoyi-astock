import unittest

from scripts.validate_replay_evidence import validate_all


class ReplayEvidenceTemporalIntegrityTests(unittest.TestCase):
    def test_all_unit_evidence_has_valid_publication_and_collection_chronology(self):
        self.assertEqual(validate_all(), [])


if __name__ == "__main__":
    unittest.main()
