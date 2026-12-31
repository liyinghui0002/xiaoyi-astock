# U30 leader competition role inherits membership integrity (2026-12-31)

## Finding
The leader-competition builder assigned `u30_same_date_cross_board_member_watch` based only on same-date membership and at least two boards. It did not carry forward the newly explicit non-atomic/unknown membership-integrity state. This could make a non-atomic intersection look like an ordinary cross-board membership role at the next layer.

## Correction
- Non-atomic current snapshots map to `u30_non_atomic_cross_board_membership_candidate`.
- Missing/invalid atomicity maps to `u30_cross_board_membership_integrity_unknown`.
- Only explicit joint cross-board atomicity plus all individual-board atomicity maps to `u30_same_date_atomic_cross_board_member_watch`.
- Expose `membership_evidence_status` on the competition watch item.

## Boundaries
This is a research-role label only. It does not assert historical validity, PIT eligibility, formal leader identity, causality or trading signal. No upstream U01-U29 roles or scores are changed.

## Regression
- Same-day but unknown integrity remains unknown.
- Explicit non-atomic membership remains a candidate.
- Atomic role requires explicit joint atomicity.
