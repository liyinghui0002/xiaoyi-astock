import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from ci.u31_fact_lineage import verify_public_fact_ref


def _fact():
    fact = {
        "kind": "market_all",
        "data_date": "2026-12-31",
        "collected_at": "2026-12-31T10:00:00+08:00",
        "source_timestamp": "2026-12-31T09:59:58+08:00",
        "quality": {"source": "https://quotes.example.test/api", "status": "ok"},
        "payload": [{"symbol": "sz000001", "close": 10.2}],
    }
    source = fact["quality"]["source"]
    identity = hashlib.sha256(
        f'{fact["kind"]}|{fact["data_date"]}|{source}'.encode("utf-8")
    ).hexdigest()[:16]
    fact["fact_id"] = f'{fact["kind"]}:{fact["data_date"]}:{identity}'
    body = {k: v for k, v in fact.items() if k not in ("fact_id", "fact_version")}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), default=str)
    fact["fact_version"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return fact


def _ref(fact):
    return {
        "fact_id": fact["fact_id"],
        "fact_version": fact["fact_version"],
        "kind": fact["kind"],
        "data_date": fact["data_date"],
        "collected_at": fact["collected_at"],
        "source_timestamp": fact["source_timestamp"],
        "source": "quotes.example.test",
        "quality_status": "ok",
    }


class U31FactLineageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.fact = _fact()
        self.folder = self.root / self.fact["kind"] / self.fact["data_date"]
        self.folder.mkdir(parents=True)
        self.path = self.folder / "snapshot.json"
        self.path.write_text(json.dumps(self.fact, ensure_ascii=False), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_fact_content_hash_is_verified_but_provider_is_not_authenticated(self):
        result = verify_public_fact_ref(_ref(self.fact), [self.root])
        self.assertEqual(result["state"], "verified_internal_fact_content")
        self.assertEqual(result["fact_content_integrity"], "sha256_match")
        self.assertEqual(result["verification_scope"], "local_stored_fact_snapshot_sha256_content_only")
        self.assertEqual(result["storage_immutability_state"], "not_verified")
        self.assertEqual(result["source"], "quotes.example.test")
        self.assertEqual(result["source_identity_state"], "declared_unverified")
        self.assertEqual(result["source_origin_authentication"], "not_connected")
        self.assertEqual(result["supplier_independence_state"], "unknown_not_authenticated")
        self.assertEqual(result["reference_metadata_state"], "consistent_or_not_supplied")
        self.assertNotIn("payload", result)

    def test_modified_payload_cannot_keep_old_fact_version(self):
        changed = dict(self.fact)
        changed["payload"] = [{"symbol": "sz000001", "close": 999.0}]
        self.path.write_text(json.dumps(changed, ensure_ascii=False), encoding="utf-8")
        result = verify_public_fact_ref(_ref(self.fact), [self.root])
        self.assertEqual(result["state"], "fact_version_mismatch")
        self.assertEqual(result["fact_content_integrity"], "unknown")

    def test_legacy_fact_ref_without_id_and_version_remains_unverifiable(self):
        result = verify_public_fact_ref(
            {"kind": "market_all", "data_date": "2026-12-31",
             "collected_at": self.fact["collected_at"]},
            [self.root],
        )
        self.assertEqual(result["state"], "legacy_reference_unverifiable")

    def test_missing_fact_store_remains_unknown(self):
        result = verify_public_fact_ref(_ref(self.fact), [self.root / "missing"])
        self.assertEqual(result["state"], "facts_store_unavailable")
        self.assertEqual(result["storage_immutability_state"], "not_verified")

    def test_invalid_kind_and_date_are_rejected_before_path_resolution(self):
        bad_kind = _ref(self.fact)
        bad_kind["kind"] = "../outside"
        self.assertEqual(
            verify_public_fact_ref(bad_kind, [self.root])["state"],
            "legacy_reference_unverifiable",
        )
        bad_date = _ref(self.fact)
        bad_date["data_date"] = "../2026-12-31"
        self.assertEqual(
            verify_public_fact_ref(bad_date, [self.root])["state"],
            "reference_date_invalid",
        )

    def test_gzip_fact_snapshot_is_supported(self):
        self.path.unlink()
        gz = self.folder / "snapshot.json.gz"
        with gzip.open(gz, "wt", encoding="utf-8") as handle:
            json.dump(self.fact, handle, ensure_ascii=False)
        result = verify_public_fact_ref(_ref(self.fact), [self.root])
        self.assertEqual(result["state"], "verified_internal_fact_content")

    def test_reference_metadata_mismatch_is_reported_without_hiding_hash_match(self):
        ref = _ref(self.fact)
        ref["source"] = "different.example"
        result = verify_public_fact_ref(ref, [self.root])
        self.assertEqual(result["state"], "verified_internal_fact_content")
        self.assertEqual(result["reference_metadata_state"], "mismatch")
        self.assertEqual(result["source_origin_authentication"], "not_connected")


if __name__ == "__main__":
    unittest.main()
