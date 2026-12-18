# Production Checklist

## Blocking

- [ ] Real-agent UAT signed off.
- [ ] Production changes committed and pushed to `origin/main`.
- [ ] Frappe Cloud production site provisioned and fresh data verified.
- [ ] Official reference data validated against `reference_data/manifest.json`.
- [ ] Backup retention configured and restore drill completed on Frappe Cloud.

## Security

- [ ] `developer_mode` off.
- [ ] `allow_tests` off.
- [ ] Debug and live reload off.
- [ ] Production admin accounts created.
- [ ] TLS and trusted hosts configured.
- [ ] Active production consent text verified; draft/demo wording absent.
- [ ] Registry Audit Log reviewed; no development users or synthetic data.
- [ ] Worker count sized for the target hardware.
- [ ] Session expiry configured (`12:00` idle timeout).

## Operations

- [ ] Pre-deploy backup completed.
- [ ] Migrate and build run.
- [ ] Error Log, Scheduled Job Log, and slow query monitoring checked.
- [ ] Rollback runbook rehearsed.
- [ ] Data breach contact list current.
- [ ] Training delivered to agents and coordinators.
- [ ] Pilot issues closed or accepted.
