# U30 P5 current-main adapter and DataMode contract

Date: 2026-12-30
Rule: do not pass a legacy `evidence_mode` keyword to current ReplayContext. Revalidate manifest evidence first, then map DataMode to the existing collection cutoff gate.

## Current-main adapter contract

- The adapter accepts only a hash-valid PIT manifest with non-empty accepted features, a valid StrategyVersion receipt, explicit DataMode, outcome labels excluded, live network disabled, and actual historical consumption not claimed.
- Each accepted feature is reconstructed as an EvidenceRecord and revalidated for value hash, source availability, availability basis, publication time, effective interval, collection time, first-seen time, timestamp precision, and proxy assumption reference.
- Universe receipts, when present, are revalidated from their nested EvidenceRecord; member count and full-market coverage claims must agree with the validated member list.
- `STRICT_ARCHIVED` maps to `ReplayContext.require_collected_by_asof=True`.
- `PUBLIC_RECONSTRUCTION` and `PROXY_RECONSTRUCTION` map to `False` only after the engine's EvidenceRecord mode-specific validation passes. Source availability remains required by ReplayContext in every mode.
- The adapter carries `data_mode` and the mapped gate in its wrapper receipt; it does not add a new field to ReplayContext.
- Unit execution is restricted to `mode=test`, runtime code SHA and parameter SHA must match the manifest, and socket/network calls are blocked for the entire run.
- PR #399's event-time correction ensures findings use replay `as_of`; actual `collected_at` remains the real write time.

## Receipt schema

EvidenceRecord receipts now include `value_sha256`, `effective_from`, `effective_to`, `assumption_ref`, and `version_id`, so the adapter can revalidate the same policy fields that the engine used before building the manifest. Older manifests that lack these receipt fields fail closed and must be regenerated. This is integrity checking, not a digital signature: payload hashes and access control remain separate trust requirements.

## Explicit limits

- This is a test-mode adapter, not U30 registration, scheduling, production or live trading.
- `actual_historical_consumption_proven` remains false even when historical input was archived by as_of.
- P2 licensing, atomic membership snapshots and U14/P3 source coverage remain independent blockers; no adapter can upgrade `pit_eligible` by itself.
- The adapter does not add live data fetching, persistent archive writes, or a second PIT engine/ledger.
