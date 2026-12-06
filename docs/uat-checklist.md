# UAT Checklist

Status: not executed. Requires real agents, target phones, legal sign-off, and an approved test area.

## Access

- [ ] Field Agent signs in with phone and password.
- [ ] First-login password change works.
- [ ] Agent sees only assigned villages.
- [ ] Coordinator sees assigned area.
- [ ] Principal sees dashboards only.
- [ ] Analyst sees aggregates only.
- [ ] Unauthorised role cannot open exports or anonymisation.

## Capture

- [ ] Consent is captured before other fields.
- [ ] Required fields validate.
- [ ] Duplicate phone returns the existing record.
- [ ] Fuzzy duplicate appears in the review queue.
- [ ] Paper capture is recorded.
- [ ] No data is retained in browser storage after reload.

## Review

- [ ] Verify works within scope.
- [ ] Mark duplicate and merge work.
- [ ] Merge moves interactions.
- [ ] Withdrawal hides the record.
- [ ] Anonymisation clears identity data and keeps aggregate fields.

## Dashboards and exports

- [ ] Summary, trend, mix, coverage, quality, and activity match source queries.
- [ ] Small groups are suppressed.
- [ ] Excel export works.
- [ ] PDF export works.
- [ ] Export purpose is required.
- [ ] Export history records every export.
- [ ] Unauthorised export is blocked.

## Devices and network

- [ ] Android Chrome on target phone.
- [ ] Low-signal paper workflow.
- [ ] Reconnect and retry.
- [ ] Table and desktop review.
