# Deployment Runbook

## Status

Frappe Cloud is the deployment target. Legal approval is completed. Production rollout remains gated by real-agent UAT, backup restore verification, and final release sign-off.

## Preconditions

1. Real-agent UAT signed off on target phones.
2. Production changes committed and pushed to `origin/main`.
3. Frappe Cloud production site provisioned.
4. Reference data manifest validates on the production site.
5. Approved production consent text is active; draft/demo wording is absent.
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

- All tests pass.
- Studio app builds.
- Reference data manifest validates (`validate_reference_data`).
- No synthetic performance or demo data remains.
- Browser smoke passes for field agent, coordinator, principal, analyst, admin, and campaign manager.

## Production deploy sequence

1. Confirm the approved commit hash on `origin/main`.
2. Take a pre-deploy database and files backup.
3. Deploy the commit to the Frappe Cloud production site.
4. Run `bench --site <site> migrate`.
5. Run `bench build --app supporter_registry`.
6. Clear caches.
7. Confirm `developer_mode` is off and `allow_tests` is off.
8. Validate production reference data and active production consent text.
9. Smoke test login, field home, capture, review, dashboard, withdrawal, anonymisation, audit logging, and role restrictions.
10. Record deploy time, commit, operator, and backup path.

## Rollback

1. Stop background workers or place the site in maintenance mode.
2. Restore the pre-deploy database and files backup.
3. Check out the previous commit.
4. Run migrate and build if required.
5. Clear caches and restore workers.
6. Smoke test login, field home, and supporter reads.

## Open items

- Complete the restore drill on a temporary Frappe Cloud site.
- Refresh the polling station fixture from the official EC 2026 gazette when available; the current fixture is the official EC 2021 list.
