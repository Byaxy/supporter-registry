# Production Checklist

## Blocking

- [ ] External legal sign-off recorded.
- [ ] Real-agent UAT signed off.
- [ ] Deployment target and Git remote configured.
- [ ] Frappe Cloud region or equivalent hosting decision approved.
- [ ] Backup retention and restore policy approved.
- [ ] MariaDB root credentials available for the restore drill.
- [ ] Plan 7, Plan 8, and Plan 9 changes committed.

## Security

- [ ] `developer_mode` off.
- [ ] `allow_tests` off.
- [ ] Debug and live reload off.
- [ ] Production admin accounts created.
- [ ] TLS and trusted hosts configured.
- [ ] Private export files verified.
- [ ] No development users, synthetic data, or test consent text.
- [ ] Worker count sized for the target hardware.

## Operations

- [ ] Pre-deploy backup completed.
- [ ] Migrate and build run.
- [ ] Error Log, Scheduled Job Log, and slow query monitoring checked.
- [ ] Rollback runbook rehearsed.
- [ ] Data breach contact list current.
- [ ] Training delivered to agents and coordinators.
- [ ] Pilot issues closed or accepted.

## Deferred

- SMS OTP.
- Offline client/PWA.
- Automated retention and anonymisation.
- SMS provider review.
