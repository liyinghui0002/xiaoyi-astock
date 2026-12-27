# U27 intraday notification bridge — 2026-12-27

## Root cause confirmed from current main

The earlier standalone notification implementation and the current `xiaoyi-astock` implementation use different environment-variable names and execution paths.

- The historical standalone route used `SMTPHOST`, `SMTPPORT`, `SMTPUSER`, `SMTPPASS`, `MAILTO`, and `PUSHPLUSTOKEN`. A live QQ SMTP_SSL send and PushPlus API acceptance were recorded on 2026-12-16.
- Current `core/notifications.py` originally expected `QQ_SMTP_HOST/PORT/USER/PASSWORD/TO` and `PUSHPLUS_TOKEN`; the historical names were not aliases.
- Current U27 is intentionally default-off. It requires both `U27_NOTIFICATIONS_ENABLED=true` and `U27_NOTIFICATIONS_APPROVED=true`; the worker CLI also requires `--confirm-external-delivery`.
- Before this bridge, `scheduled-run.yml` did not call `ci/process_notifications.py`, and U27 was only in the afterhours group. Therefore an intraday run could not create and deliver a same-session U27 notification.

## Minimal bridge on this branch

1. Keep the existing U27 outbox, idempotency, concurrency locks, stale-message handling, receipt-aware fallback, and market-window checks.
2. Accept the legacy secret names as backward-compatible aliases; do not log or store credential values.
3. Append U27 after the intraday consumer units so it can enqueue only newly published same-day public events.
4. Invoke the existing worker from the existing scheduled workflow after a successful normal-mode group run. It remains test-mode excluded and default-off.
5. Map existing secret names to the current provider variable names. Optional official-account credentials are mapped separately.

## Required repository configuration after review/merge

Create or rotate these GitHub Actions Secrets in the `xiaoyi-astock` repository:

- `SMTPHOST`, `SMTPPORT`, `SMTPUSER`, `SMTPPASS`, `MAILTO`
- `PUSHPLUSTOKEN`
- Optional official-account fallback: `WECHAT_OFFICIAL_APPID`, `WECHAT_OFFICIAL_APPSECRET`, `WECHAT_OFFICIAL_OPENID`, `WECHAT_OFFICIAL_TEMPLATE_ID`

Create these repository Variables only after explicit owner approval:

- `U27_NOTIFICATIONS_ENABLED=true`
- `U27_NOTIFICATIONS_APPROVED=true`
- Optional official-account enable: `WECHAT_OFFICIAL_ENABLED=1`

Secrets are repository-scoped; credentials in a different historical repository do not automatically reach `xiaoyi-astock`. Never paste replacement credentials into chat or commit them to files.

## Verification boundary

- Mock tests prove adapter behavior only.
- SMTP `accepted` means the server accepted the message; PushPlus `accepted` means the API accepted the request. Neither alone proves final inbox/WeChat device delivery.
- The existing intraday schedule is best-effort and runs at its existing cadence; this bridge does not create a 5-minute or tick-level feed and must not be described as guaranteed real-time.
- A first normal-mode intraday run must verify current-day market facts, U27 outbox creation, worker receipt, and then final email/WeChat delivery separately.
- No production Secret or repository Variable is read or changed by this branch. No live provider call is made by CI.
