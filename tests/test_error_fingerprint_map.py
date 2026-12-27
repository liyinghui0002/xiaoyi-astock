import json
import unittest
from pathlib import Path

from ci.validate_error_fingerprint_map import git_blob_sha, validate_map


class FingerprintMapValidatorTests(unittest.TestCase):
    def fixture(self):
        errors = "## E-1 sample one\n\n## E-1验证补充\n\n## E-2 sample two\n"
        fingerprints = "| `duplicate_execution` | duplicate run | test |\n| `receipt_semantics` | receipt contract | test |\n"
        entries = [
            {"error_id": "E-1", "fingerprint": "duplicate_execution", "related_fingerprints": [], "root_cause_status": "confirmed", "recurrence_count": None, "observation_count": 2, "regression_test_status": "pending"},
            {"error_id": "E-2", "fingerprint": "receipt_semantics", "related_fingerprints": ["duplicate_execution"], "root_cause_status": "unknown", "recurrence_count": None, "observation_count": None, "regression_test_status": "pending"},
        ]
        data = {
            "source_ref": "refs/heads/main",
            "source_head_sha": "a" * 40,
            "errors_blob_sha": git_blob_sha(errors.encode("utf-8")),
            "inventory": {"heading_blocks": 3, "unique_error_ids": 2, "duplicate_heading_ids": {"E-1": 2}},
            "entries": entries,
        }
        return errors, fingerprints, data

    def test_valid_map_accepts_supplemental_duplicate_headings(self):
        errors, fingerprints, data = self.fixture()
        self.assertEqual(validate_map(errors, data, fingerprints, errors.encode("utf-8")), [])

    def test_missing_error_id_is_rejected(self):
        errors, fingerprints, data = self.fixture()
        data["entries"] = data["entries"][:1]
        problems = validate_map(errors, data, fingerprints, errors.encode("utf-8"))
        self.assertTrue(any("missing E IDs: E-2" in x for x in problems))

    def test_duplicate_map_entries_are_rejected(self):
        errors, fingerprints, data = self.fixture()
        data["entries"].append(dict(data["entries"][0]))
        problems = validate_map(errors, data, fingerprints, errors.encode("utf-8"))
        self.assertTrue(any("duplicate error_id" in x for x in problems))

    def test_stale_blob_sha_is_rejected(self):
        errors, fingerprints, data = self.fixture()
        data["errors_blob_sha"] = "0" * 40
        problems = validate_map(errors, data, fingerprints, errors.encode("utf-8"))
        self.assertTrue(any("errors_blob_sha mismatch" in x for x in problems))

    def test_unknown_fingerprint_is_rejected(self):
        errors, fingerprints, data = self.fixture()
        data["entries"][0]["fingerprint"] = "not_in_dictionary"
        problems = validate_map(errors, data, fingerprints, errors.encode("utf-8"))
        self.assertTrue(any("unknown fingerprint" in x for x in problems))

    def test_current_repository_map_is_complete_and_blob_bound(self):
        root = Path(__file__).resolve().parents[1]
        errors_bytes = (root / "ERRORS.md").read_bytes()
        map_data = json.loads((root / "docs/self_learning/error-fingerprint-map.json").read_text(encoding="utf-8"))
        fingerprints_text = (root / "docs/self_learning/fingerprints.md").read_text(encoding="utf-8")
        problems = validate_map(errors_bytes.decode("utf-8"), map_data, fingerprints_text, errors_bytes)
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
