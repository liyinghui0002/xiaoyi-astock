# Seven-stock Qlib point-in-time input export

Date: 2026-12-23

## Purpose

Produce a compact, temporary research artifact from the Qlib/Tushare-derived archive so the seven-stock PIT replay can be compared with the existing QTrade proxy run. The workflow downloads and verifies the upstream archive in an isolated GitHub Actions runner, exports only target-specific daily bars and PIT summaries, and uploads the compact JSON artifact. It does not commit or upload the 883 MB source archive.

## Target windows

- 600611.SH — 2024-07-16
- 600839.SH — 2024-08-19
- 002261.SZ — 2024-08-23
- 000158.SZ — 2024-09-18
- 603366.SH — 2024-11-20
- 605199.SH — 2024-11-26
- 002242.SZ — 2025-11-13

Each target exports exactly 42 daily bars from T-20 through T+21, including OHLC, VWAP, volume (raw lots and converted shares), derived amount (VWAP × shares), total/circulating market value raw fields, adjustment factor, price limits, preclose and pct change. Missing source values remain null; no forward-fill is applied. Point-in-time financial summaries, historical all/ST membership, and industry membership at the target as-of are exported separately.

## Provenance and limits

- The archive is a 2026-10-03 public snapshot derived from Tushare; source publication/availability timestamps for daily bars are not established.
- All exported data is therefore labeled PROXY_RECONSTRUCTION. The next-session 09:30 availability convention is an explicit assumption for later replay, not a verified source timestamp.
- This does not prove Xiaoyi collected or consumed the facts at the historical dates.
- The archive does not extend beyond 2026-09-30 and cannot cover later market sessions.
- The Qlib PIT parser filters by publication date, but any use of revisions must preserve the archive's update/version semantics and must not silently infer same-day ordering from file order.
- Qlib/Tushare upstream redistribution and production-use rights are not independently confirmed. Internal research only; do not redistribute the source archive or derived files outside the authorized project.
- This export does not include historical announcement, social sentiment, L2/minute tape, or complete exchange-level money-flow evidence. It is not a complete multi-unit strategy replay.

## Acceptance

The run is accepted only if:
1. manifest and archive SHA256 plus archive size match the pinned values;
2. every target's daily feature files, universe/ST membership and PIT files pass manifest member SHA and internal checksum checks;
3. each target window has exactly 42 rows (T-20 through T+21) so delayed entry at D+1 close still leaves 20 forward sessions; actual row count and null coverage are reported;
4. the compact JSON artifact is uploaded and its SHA256 is recorded;
5. all seven target windows are present before any seven-stock comparison is claimed.

The artifact is temporary (7-day retention) and is not written to production state, shared_pool, or a validated OutcomeLabel ledger.


## Latest accepted export and cross-check (2026-12-23)

- Corrected workflow Run 51220086566 / Job 158207686166 SUCCESS; script SHA 69fa77ef64422d46a71fdac3ae62b4eb0cefa8a1.
- Artifact 17616250194, ZIP SHA256 3ae548fa13b810a0d186df6867968acfe7c21e9fb615ae3eacf3c99d8087bfa8; compact JSON SHA256 1b6a52142e5e28e033fe0cbcace90447ce1eacfdbdd4476392b3ce226683d26d.
- 7 targets × 42 sessions (T-20 through T+21) = 294 bars; all target windows passed the exact 42-row assertion.
- Compared against QTrade seven-stock replay Run 51208775853 / Artifact 17611770304. Across T+1/T+3/T+5/T+10/T+20 (35 stock-horizon cases), close return, MFE and MAE are identical after rounding to two decimal places. The three overlapping anchor-day cross-source checks (600611, 002261, 600839) match OHLC, volume, amount and preclose.
- The earlier 41-bar artifact 17616180553 is superseded for T+20; it is only sufficient for T+1/T+3/T+5/T+10.
- This validates price-path consistency between the two exported datasets, not upstream source independence or Xiaoyi historical collection/consumption. All results remain PROXY_RECONSTRUCTION.


## U06 turnover / float-market-cap field audit

The exporter now checks for optional Qlib daily features: turnover_rate, turnover_rate_f, float_share and free_share. When present, it exports the raw fields and computes transparent cross-check ratios from volume shares:
- volume_shares / (float_share × 10,000) × 100 → derived turnover_rate against circulating shares;
- volume_shares / (free_share × 10,000) × 100 → derived free-float turnover_rate_f.

The official [Tushare daily_basic documentation](https://tushare.pro/document/2?doc_id=32) states that daily_basic updates during 15:00–17:00; turnover_rate is based on unlimited circulating shares, turnover_rate_f on free float, float_share/free_share are in 10,000 shares, and circ_mv is in 10,000 CNY. This supports field units and definitions, but not the exact historical availability of the retrospective Qlib snapshot. The exporter therefore keeps the evidence mode PROXY_RECONSTRUCTION and does not silently upgrade source availability.

U06 can consume a direct turnover_rate or a validated float_share-derived equivalent, and circ_mv in 10,000 CNY as nmc. It must not substitute turnover_rate_f for turnover_rate without an explicit policy decision. If the optional fields are absent or fail consistency checks, U06 keeps the corresponding fields unavailable and does not invent a score.


## Optional U06 daily-basic field result (Run 51220692028)

- Latest optional-field export Run 51220692028 SUCCESS; Artifact 17616346297; ZIP digest sha256:697729a4192ab6ad1e5dbafd92de748c601f31d859eec0471dcce41edc009e3b; compact JSON SHA256 db2e3164fb4177dbf5eebb650c1efc482cebc37da7c9551503211bfa8d2f4ef3.
- All seven targets have circ_mv and total_mv, but turnover_rate, turnover_rate_f, float_share and free_share are null for 7/7 targets. The archive therefore cannot supply a reliable U06 turnover rate.
- U06 may receive circ_mv as nmc in 10,000 CNY units after verifying its unit mapping; turnover remains UNKNOWN. Do not derive turnover from volume/circ_mv or use zero as a complete score. See xiaoyi ERRORS.md E-65.


## 002467 U13换手率与成交额外部核验（AkShare Run 51221922052）

- AkShare stock_zh_a_hist_em对2026-12-21返回换手率38.04%、成交额4,109,484,129.03元、涨幅6.47%。
- U13私有回执记录换手率38.04068%、成交额4,109,484,129.00元、涨幅6.468%；换手率差0.00068个百分点、成交额差0.03元、涨幅差0.002个百分点（AkShare展示精度为两位小数）。
- 这支持U13当日量价字段与Eastmoney日线记录高度一致，但不证明主力净流入或龙虎榜资金；U13评分仍为null，数据口径仍是量价代理。
- 同一AkShare运行的七股历史窗口比较因E-68的未使用字典查找报错，0/35组执行；已修复，待新run验证。


## AkShare historical turnover and U06 conditional score (2026-12-23)

### Turnover and price-path cross-check

- AkShare Run 51222117371 SUCCESS; Artifact 17616512749; 7 targets × 42 sessions = 294 rows; turnover present for all 294.
- Qlib/AkShare windows aligned 42/42 for all seven targets; OHLC, raw volume ×100, and amount matched. AkShare vs QTrade T+1/T+3/T+5/T+10/T+20: 35/35 close-return/MFE/MAE groups match to 2 decimals.
- 002467 on 2026-12-21: AkShare turnover 38.04% vs U13 runtime record 38.04068% (0.00068 percentage-point difference); amount difference 0.03 CNY; pct-change 6.47% vs 6.468%.

### U06 conditional target scores

- Run 51222872409 SUCCESS; Artifact 17616557279.
- U06DemonRadar.analyze was called in test mode, without UnitBase.run or state writes. The diagnostic respected the QTrade 4,422-security proxy full-universe Top40 gate before scoring.
- 6/7 eligible targets: 大众交通79.9 recommend; 拓维信息49.6 watch; 四川长虹47.1 watch; 常山北明71.6 recommend; 葫芦娃43.0 watch; 九阳股份39.7 pending. 日出东方 rank74, excluded with no score.
- The first isolated-only 日出东方 score 76.2 was downgraded because it bypassed the full-market Top40 gate (E-71).
- This is a conditional target-level score diagnostic, not a full-market U06 score ranking. All data remain PROXY_RECONSTRUCTION; seven targets do not provide full-market turnover coverage.
