# U30 leader competition continuity and absence evidence (2026-12-31)

## Finding
The watch builder compared roles against the latest stored output without checking whether the previous and current observations represented distinct consecutive exchange sessions. Same-date reruns could appear as persistence. It also emitted/retired absence markers without proving that the upstream public sources that previously supplied the roles had produced valid same-date outputs; a missing or stale upstream record could look like disappearance. Same-date reruns could retire a one-cycle marker immediately.

## Correction
- Preserve previous observation date, inclusive exchange-session count, and continuity status.
- Distinguish same-date reruns, consecutive sessions, nonconsecutive sessions, non-trading observation dates, non-monotonic dates, and unknown calendar.
- Confirm absence only when every previously contributing U01/U02/U03 source has a valid same-date public output and the previously relevant role boxes are present as lists.
- Treat U30 membership-source absence as unknown because an empty overlap list does not prove complete member coverage.
- Keep an absence marker across reruns of the same data date; retire it only on a later distinct date with complete prior-source coverage.

## Boundaries
No upstream unit changes, score/rank/vote, strategy override, membership fetch, PIT promotion, runtime-data write, registration or scheduling. The continuity labels describe public-output observation intervals only.

## Regression
- Missing/stale upstream source cannot confirm absence.
- Valid same-date empty upstream role box can confirm absence from that public output.
- Same-date rerun preserves absence marker.
- Later distinct date with complete source coverage retires marker.
- Consecutive and nonconsecutive exchange-session intervals are distinguished.
