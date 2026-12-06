# Deployment Runbook

## Status

Not ready for production deployment.

Blocked by:

- External legal sign-off.
- Real-agent UAT on target phones.
- No configured Git remote or deployment target.
- Frappe Cloud region, backup retention, and retention rule not decided.
- Plan 7 and Plan 8 changes are not yet committed.

## Preconditions

1. Legal sign-off recorded.
2. UAT signed off.
3. Production region and backup policy approved.
4. Deployment target and credentials available.
5. All app changes reviewed and committed from `apps/supporter_registry`.
6. No real supporter data is present in development or test sites.

## Build and verify

Run from the bench root:

```bash
bench --site supporter-registry.localhost migrate
bench --site supporter-registry.localhost run-tests --app supporter_registry
bench build --app supporter_registry
cd apps/supporter_registry && pre-commit run --all-files
```

Expected local state:

- 126 tests pass.
- Studio app builds.
- No synthetic performance data remains.
- Browser smoke passes for field agent, coordinator, principal, analyst, admin, and campaign manager.

## Production deploy sequence

1. Confirm the approved commit hash.
2. Take a pre-deploy database and files backup.
3. Deploy the commit to the target bench.
4. Run `bench --site <site> migrate`.
5. Run `bench build --app supporter_registry`.
6. Clear caches.
7. Confirm `developer_mode` is off and `allow_tests` is off.
8. Smoke test login, field home, capture, review, dashboard, export, withdrawal, and anonymisation.
9. Record deploy time, commit, operator, and backup path.

## Rollback

1. Stop background workers or place the site in maintenance mode.
2. Restore the pre-deploy database and files backup.
3. Check out the previous commit.
4. Run migrate and build if required.
5. Clear caches and restore workers.
6. Smoke test login, field home, and supporter reads.

## Open items

- Deployment target and remote are not configured.
- Frappe Cloud region and backup retention remain deferred.
- Legal sign-off remains external.
