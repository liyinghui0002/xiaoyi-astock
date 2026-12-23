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
