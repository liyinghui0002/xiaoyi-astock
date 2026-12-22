"""Isolated CLI lifecycle and watch-publication checks for six stock strategies."""
import contextlib, io, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import cli
import core.config as config
import core.facts as facts
import core.pool as pool
from core import sources

UNITS=("u01_leader","u02_second_leader","u03_old_leader","u04_ambush","u06_demon_radar","u07_omission_scan")

def market_row(uid):
    r={"symbol":"sh600001","code":"600001","name":"测试科技","change_pct":2.0,"amount":300_000_000,"turnover":8.0,"nmc":1_000_000,"high":11.0,"low":10.0,"prev_close":10.0,"price":10.5,"ticktime":"2026-12-22 10:00:00"}
    if uid in ("u01_leader","u02_second_leader"): r.update(change_pct=5.0,amount=900_000_000,turnover=12.0,nmc=2_000_000)
    if uid=="u06_demon_radar": r.update(change_pct=8.0,amount=500_000_000,turnover=8.0,nmc=1_000_000)
    return r

def fake_kline(): return [{"close":10.0+i/5,"volume":1000+i} for i in range(60)]

FEATURES={
"u03_old_leader":{"missing":False,"from_high60_pct":-20.0,"from_low60_pct":20.0,"consec_limit_up":0,"zt_count_10":0,"above_ma20":True,"ma5_gt_ma10":False,"vol_ratio5_20":0.2,"breakout20":False,"ret5":1.0,"ret20":0.0,"smoothness":2.0},
"u04_ambush":{"missing":False,"range20_pct":5.0,"volatility20":1.0,"vol_ratio5_20":1.0,"above_ma20":False,"ma5_gt_ma10":False,"ret20":20.0,"ret5":0.0,"from_high60_pct":-5.0,"smoothness":2.0},
"u07_omission_scan":{"missing":False,"smoothness":2.0,"up_days_20":0.6,"above_ma20":False,"above_ma60":False,"ret20":10.0,"ret60":0.0,"from_high60_pct":-5.0,"vol_ratio5_20":0.5,"volatility20":1.0},
}

class StrategyWatchRuntimeTests(unittest.TestCase):
    def run_isolated(self, uid):
        with tempfile.TemporaryDirectory(prefix="xiaoyi-"+uid+"-") as tmp:
            root=Path(tmp); data=root/"data"; units_data=data/"units"; shared=data/"shared_pool"; shared_test=data/"shared_pool-test"; logs=data/"logs"
            with patch.object(config,"ROOT",root), patch.object(config,"DATA",data), patch.object(config,"UNITS_DATA",units_data), patch.object(config,"POOL",shared), patch.object(config,"POOL_TEST",shared_test), patch.object(config,"LOGS",logs), patch.object(facts,"POOL_TEST",shared_test), patch.object(pool,"POOL_TEST",shared_test):
                config.ensure_dirs()
                facts.write_fact("market_all",[market_row(uid)],quality={"source":"isolated-test-fixture","status":"complete"},source_timestamp="2026-12-22 10:00:00",data_date="2026-12-22",mode="test")
                if uid in ("u01_leader","u02_second_leader"):
                    board=[{"name":"测试主线","board_code":"BK001","chg_pct":4.0,"lead_name":"测试龙头"}]
                    for kind in ("concept","industry"):
                        facts.write_fact("boards_"+kind,board,quality={"source":"isolated-test-fixture","status":"complete"},source_timestamp="2026-12-22 10:00:00",data_date="2026-12-22",mode="test")
                unit_cfg=units_data/uid/"config.json"
                unit_cfg.parent.mkdir(parents=True, exist_ok=True)
                unit_cfg.write_text(json.dumps({"params":{"recommend_min":101.0,"candidate_min":100.0,"watch_min":0.0}}),encoding="utf-8")
                member={"symbol":"sh600001","code":"600001","name":"测试科技","change_pct":5.0,"amount":900_000_000,"turnover":12.0,"nmc":2_000_000,"price":10.5}
                stack=contextlib.ExitStack()
                try:
                    if uid in ("u01_leader","u02_second_leader"):
                        stack.enter_context(patch.object(sources,"board_members",return_value=[dict(member)]))
                        stack.enter_context(patch.object(sources,"sina_kline",side_effect=sources.FetchError("isolated kline unavailable")))
                    elif uid in FEATURES:
                        mod=__import__("units."+uid,fromlist=["kline_features"])
                        stack.enter_context(patch.object(sources,"sina_kline",return_value=fake_kline()))
                        stack.enter_context(patch.object(mod,"kline_features",return_value=FEATURES[uid]))
                    stdout=io.StringIO()
                    with stack, contextlib.redirect_stdout(stdout): code=cli.main(["run",uid,"--test"])
                    self.assertEqual(code,0)
                    receipt=json.loads(stdout.getvalue())
                    self.assertEqual(receipt["status"],"success",receipt)
                    self.assertTrue(receipt["published_to_pool"],receipt)
                    self.assertTrue(receipt["selfcheck"]["ok"],receipt)
                    out=shared_test/"outputs"/uid/"latest.json"
                    self.assertTrue(out.exists())
                    self.assertFalse((shared/"outputs"/uid/"latest.json").exists())
                    payload=json.loads(out.read_text(encoding="utf-8"))["payload"]
                    self.assertTrue(any(x["symbol"]=="sh600001" for x in payload["watch"]),uid+" watch sample missing")
                    self.assertTrue((units_data/uid/"state.test.sqlite").exists())
                    self.assertFalse((units_data/uid/"state.sqlite").exists())
                finally: stack.close()

    def test_six_strategy_units_run_in_test_mode_and_publish_watch(self):
        for uid in UNITS:
            with self.subTest(unit_id=uid): self.run_isolated(uid)

if __name__=="__main__": unittest.main()
