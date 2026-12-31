# U30 transition label must not overstate persistence (2026-12-31)

## Finding
After adding interval metadata, an unchanged role set still retained the legacy `persisting` status for same-date reruns and nonconsecutive observations. That status could overstate temporal continuity even though the interval field separately showed a rerun or gap.

## Correction
- `persisting` is reserved for unchanged roles across exactly consecutive verified trading sessions.
- Same-date reruns use `same_date_rerun`.
- Unchanged roles after a verified session gap use `reobserved_after_gap`.
- Unknown calendar, missing prior date, and other unverified intervals receive explicit downgraded transition labels.

## Regression
Assert same-date rerun is not `persisting`; assert a three-session interval becomes `reobserved_after_gap`.
