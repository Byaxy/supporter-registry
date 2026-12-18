# Backup and Restore Runbook

## Backup drill

Executed on 2026-12-06 with the 100k synthetic dataset loaded.

Command:

```bash
bench --site supporter-registry.localhost backup --with-files
```

Result:

- Config backup: 351 B
- Database backup: 6.7 MiB
- Public files: 10.0 KiB
- Private files: 2.0 MiB
- Status: completed successfully

Backup location:

```text
sites/supporter-registry.localhost/private/backups/20261206_125900-*
```

The synthetic backup artifacts were removed after the seed data cleanup.

## Restore drill

Status: **pending Frappe Cloud verification**.

The local restore requires MariaDB root credentials not available in this environment. Complete the restore drill on a temporary Frappe Cloud site before production cutover.

## Restore procedure

1. Confirm the target site and database are not production.
2. Restore the database and files on a temporary Frappe Cloud site.
3. Verify:
   - Row counts match the source.
   - Administrator login works.
   - Supporter list and dashboard load.
   - Registry Audit Log and private file access work.
4. Remove the temporary site.
5. Remove temporary backup artifacts.

## Production requirement

Configure scheduled backups and retention on Frappe Cloud, then record the completed restore drill result.
