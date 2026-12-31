import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from ci import schedule_guard


class _FrozenDateTime(datetime):
    @classmethod
    def now(cls, tz=None):
        value = datetime(2026, 12, 31, 10, 0, tzinfo=timezone(timedelta(hours=8)))
        return value if tz is None else value.astimezone(tz)


class ScheduleGuardApiTests(unittest.TestCase):
    def _run_main(self, api_results):
        output = io.StringIO()
        with (
            patch.dict("os.environ", {"GH_TOKEN": "test-token"}),
            patch.object(schedule_guard, "datetime", _FrozenDateTime),
            patch.object(schedule_guard, "_api", side_effect=api_results) as api,
            redirect_stdout(output),
        ):
            result = schedule_guard.main()
        return result, output.getvalue(), api

    def test_get_403_fails_closed_without_dispatch(self):
        result, output, api = self._run_main([(0, '{"message":"forbidden"}', 403)])
        self.assertEqual(result, 1)
        self.assertIn("error_runs_http status=403", output)
        self.assertEqual(api.call_count, 1)

    def test_get_500_fails_closed_without_dispatch(self):
        result, output, api = self._run_main([(0, '{"message":"server error"}', 500)])
        self.assertEqual(result, 1)
        self.assertIn("error_runs_http status=500", output)
        self.assertEqual(api.call_count, 1)

    def test_malformed_json_fails_closed_without_dispatch(self):
        result, output, api = self._run_main([(0, "{not-json", 200)])
        self.assertEqual(result, 1)
        self.assertIn("error_runs_schema malformed_json", output)
        self.assertEqual(api.call_count, 1)

    def test_missing_workflow_runs_fails_closed_without_dispatch(self):
        result, output, api = self._run_main([(0, json.dumps({"message": "unexpected"}), 200)])
        self.assertEqual(result, 1)
        self.assertIn("error_runs_schema missing_workflow_runs", output)
        self.assertEqual(api.call_count, 1)

    def test_invalid_run_started_at_fails_closed_without_dispatch(self):
        payload = {"workflow_runs": [{"status": "completed", "run_started_at": None}]}
        result, output, api = self._run_main([(0, json.dumps(payload), 200)])
        self.assertEqual(result, 1)
        self.assertIn("error_runs_schema invalid_run_started_at", output)
        self.assertEqual(api.call_count, 1)

    def test_dispatch_403_is_not_reported_as_success(self):
        results = [
            (0, json.dumps({"workflow_runs": []}), 200),
            (0, '{"message":"forbidden"}', 403),
        ]
        result, output, api = self._run_main(results)
        self.assertEqual(result, 1)
        self.assertIn("error_dispatch_http status=403", output)
        self.assertNotIn("GUARD_DISPATCHED_WATCHDOG=1", output)
        self.assertEqual(api.call_count, 2)

    def test_dispatch_500_is_not_reported_as_success(self):
        results = [
            (0, json.dumps({"workflow_runs": []}), 200),
            (0, '{"message":"server error"}', 500),
        ]
        result, output, api = self._run_main(results)
        self.assertEqual(result, 1)
        self.assertIn("error_dispatch_http status=500", output)
        self.assertNotIn("GUARD_DISPATCHED_WATCHDOG=1", output)
        self.assertEqual(api.call_count, 2)

    def test_dispatch_204_is_reported_as_success(self):
        results = [(0, json.dumps({"workflow_runs": []}), 200), (0, "", 204)]
        result, output, api = self._run_main(results)
        self.assertEqual(result, 0)
        self.assertIn("GUARD_DISPATCHED_WATCHDOG=1", output)
        self.assertEqual(api.call_count, 2)

    def test_api_extracts_http_status_and_sends_json_content_type(self):
        completed = type(
            "Completed",
            (),
            {"returncode": 0, "stdout": '{"ok":true}\\n__XIAOYI_HTTP_STATUS__:204', "stderr": ""},
        )()
        with patch.object(schedule_guard.subprocess, "run", return_value=completed) as run:
            rc, body, status = schedule_guard._api(
                "test-token", "/dispatches", method="POST", body={"ref": "main"}
            )
        self.assertEqual((rc, body, status), (0, '{"ok":true}', 204))
        command = run.call_args.args[0]
        self.assertIn("Content-Type: application/json", command)
        self.assertIn("-w", command)


if __name__ == "__main__":
    unittest.main()
