import unittest

from units.u13_fund_flow import _tracked_source_call


class FakeStore:
    def __init__(self, fail=False):
        self.rows = []
        self.fail = fail

    def record_source_health(self, *args):
        if self.fail:
            raise OSError("health database unavailable")
        self.rows.append(args)


class U13SourceHealthIntegrationTests(unittest.TestCase):
    def test_success_and_empty_results_are_recorded(self):
        store = FakeStore()
        self.assertEqual(_tracked_source_call(store, "eastmoney_lhb", lambda: [{"code": "600000"}]), [{"code": "600000"}])
        self.assertEqual(_tracked_source_call(store, "sina_moneyflow_rank", lambda: []), [])
        self.assertEqual([row[1] for row in store.rows], ["success", "empty"])
        self.assertEqual([row[3] for row in store.rows], [1, 0])

    def test_fetch_error_is_recorded_and_reraised(self):
        store = FakeStore()
        def fail():
            raise TimeoutError("do not persist this message")
        with self.assertRaisesRegex(TimeoutError, "do not persist"):
            _tracked_source_call(store, "tencent_minute", fail)
        self.assertEqual(store.rows[0][1], "error")
        self.assertEqual(store.rows[0][4], "TimeoutError")

    def test_health_write_failure_does_not_change_fetch_result(self):
        store = FakeStore(fail=True)
        self.assertEqual(_tracked_source_call(store, "eastmoney_lhb", lambda: [1, 2]), [1, 2])
        def fail():
            raise ConnectionError("source failure")
        with self.assertRaises(ConnectionError):
            _tracked_source_call(store, "tencent_minute", fail)


if __name__ == "__main__":
    unittest.main()
