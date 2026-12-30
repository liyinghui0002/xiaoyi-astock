import json
import tempfile
import unittest
from pathlib import Path

from ci import migration_interface_preflight as migration


class MigrationInterfacePreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "ci").mkdir()
        source_contract = Path(__file__).resolve().parents[1] / "ci/migration_interface_contract.json"
        (self.root / "ci/migration_interface_contract.json").write_text(
            source_contract.read_text(encoding="utf-8"), encoding="utf-8"
        )
        self.ids = [item["id"] for item in migration._load_contract(self.root)]
        self.before = {
            "migration_id": "mig-20261230-test",
            "phase": "before",
            "captured_at": "2026-12-30T10:00:00+08:00",
            "source_environment": "host-old",
            "target_environment": "host-new",
            "interfaces": {
                key: {"status": "verified", "observed": f"baseline-{key}", "evidence_ref": f"run:{100+i}"}
                for i, key in enumerate(self.ids)
            },
        }
        self.after = {
            **self.before,
            "phase": "after",
            "captured_at": "2026-12-30T12:00:00+08:00",
        }

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path

    def test_before_passes_with_complete_verified_inventory(self):
        packet = self._write("before.json", self.before)
        result = migration.evaluate(self.root, "before", packet)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["interfaces_required"], 12)

    def test_before_fails_if_an_interface_is_missing(self):
        packet_data = {**self.before, "interfaces": dict(self.before["interfaces"])}
        packet_data["interfaces"].pop("external_scheduler")
        result = migration.evaluate(self.root, "before", self._write("before.json", packet_data))
        self.assertEqual(result["status"], "fail")
        self.assertIn("missing_interface:external_scheduler", result["errors"])

    def test_before_fails_if_status_is_not_verified(self):
        packet_data = json.loads(json.dumps(self.before))
        packet_data["interfaces"]["credentials_metadata"]["status"] = "unknown"
        result = migration.evaluate(self.root, "before", self._write("before.json", packet_data))
        self.assertEqual(result["status"], "fail")
        self.assertIn("invalid_or_unverified_status:credentials_metadata", result["errors"])

    def test_timestamp_must_include_timezone(self):
        packet_data = {**self.before, "captured_at": "2026-12-30T10:00:00"}
        result = migration.evaluate(self.root, "before", self._write("before.json", packet_data))
        self.assertIn("captured_at_must_be_timezone_aware_iso8601", result["errors"])

    def test_after_passes_when_interfaces_are_unchanged(self):
        before_path = self._write("before.json", self.before)
        after_path = self._write("after.json", self.after)
        result = migration.evaluate(self.root, "after", after_path, before_path)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["differences"], [])

    def test_after_fails_when_changed_interface_has_no_impact_resolution(self):
        after = json.loads(json.dumps(self.after))
        after["interfaces"]["external_scheduler"]["observed"] = "missing-after-migration"
        after["interfaces"]["external_scheduler"]["status"] = "not_applicable"
        before_path = self._write("before.json", self.before)
        after_path = self._write("after.json", after)
        result = migration.evaluate(self.root, "after", after_path, before_path)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("changed_interface_requires_resolution" in item for item in result["errors"]))

    def test_after_passes_only_when_drift_is_repaired_and_evidenced(self):
        after = json.loads(json.dumps(self.after))
        after["interfaces"]["external_scheduler"].update({
            "observed": "restored-cron-job-and-next-tick",
            "impact_assessment": "迁移后cron丢失，已按权威规格重建并核验下一自然tick。",
            "resolution": "repaired",
            "resolution_evidence": "dispatch-log:204;github-run:12345",
        })
        before_path = self._write("before.json", self.before)
        after_path = self._write("after.json", after)
        result = migration.evaluate(self.root, "after", after_path, before_path)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["differences"][0]["interface_id"], "external_scheduler")

    def test_approved_change_requires_owner_approval_reference(self):
        after = json.loads(json.dumps(self.after))
        after["interfaces"]["api_and_connectors"].update({
            "observed": "new-approved-endpoint",
            "impact_assessment": "provider endpoint intentionally changed",
            "resolution": "approved_change",
            "resolution_evidence": "smoke-test:abc",
        })
        before_path = self._write("before.json", self.before)
        after_path = self._write("after.json", after)
        result = migration.evaluate(self.root, "after", after_path, before_path)
        self.assertIn("approved_change_requires_owner_approval_ref:api_and_connectors", result["errors"])

    def test_secret_material_is_rejected(self):
        packet = json.loads(json.dumps(self.before))
        packet["interfaces"]["credentials_metadata"]["token_value"] = "never-store-this"
        result = migration.evaluate(self.root, "before", self._write("before.json", packet))
        self.assertTrue(any("secret_material_key_forbidden" in item for item in result["errors"]))

    def test_after_requires_same_migration_and_source_target(self):
        before_path = self._write("before.json", self.before)
        after = {**self.after, "migration_id": "other"}
        result = migration.evaluate(self.root, "after", self._write("after.json", after), before_path)
        self.assertIn("migration_id_mismatch", result["errors"])


if __name__ == "__main__":
    unittest.main()
