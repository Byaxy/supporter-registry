# UAT Checklist

Status: not executed. Requires real agents, target phones, and an approved test area.

## Access

- [ ] Field Agent signs in with phone and password.
- [ ] First-login password change works.
- [ ] Agent sees only assigned villages.
- [ ] Coordinator sees assigned area.
- [ ] Principal browses supporters read-only in assigned scope, plus dashboards and agents.
- [ ] Analyst sees aggregates only.
- [ ] Unauthorised role cannot open anonymisation or review actions.
- [ ] Self-service password reset is unavailable; administrator reset works.

## Capture

- [ ] Consent is captured before other fields.
- [ ] Required fields validate.
- [ ] Duplicate phone returns the existing record.
- [ ] Fuzzy duplicate appears in the review queue.
- [ ] Paper capture is recorded.
- [ ] Agent cannot change phone or consent fields through update.
- [ ] No data is retained in browser storage after reload.

## Review

- [ ] Verify works within scope.
- [ ] Mark duplicate and merge work.
- [ ] Merge moves interactions.
- [ ] Withdrawal hides the record.
- [ ] Anonymisation clears identity data and keeps aggregate fields.

## Dashboards and audit

- [ ] Summary, trend, verified share, registered-voter share, breakdown, overdue follow-ups, coverage, quality, and activity match source queries.
- [ ] Small groups are suppressed.
- [ ] Bulk supporter list and review reads appear in Registry Audit Log.
- [ ] Phone updates by Registry Admin are audit logged.

## Devices and network

- [ ] Android Chrome on target phone.
- [ ] Low-signal paper workflow.
- [ ] Reconnect and retry.
- [ ] Table and desktop review.
