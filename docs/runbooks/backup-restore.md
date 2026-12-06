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

Status: **blocked**.

The temporary site `supporter-registry-restore.localhost` was created, but the restore command requires MariaDB root credentials. This environment only provides the site database user, which cannot create a new database.

The failed temporary site directory was removed.

## Restore procedure for an approved environment

1. Confirm the target site and database are not production.
2. Create the temporary site with the approved MariaDB root credentials.
3. Restore the database:

```bash
bench --site supporter-registry-restore.localhost restore \
  sites/supporter-registry.localhost/private/backups/<database>.sql.gz \
  --with-public-files sites/supporter-registry.localhost/private/backups/<files>.tar \
  --with-private-files sites/supporter-registry.localhost/private/backups/<private-files>.tar \
  --force
```

4. Verify:
   - Row counts match the source.
   - Administrator login works.
   - Supporter list and dashboard load.
   - Export log and private file access work.
5. Drop the temporary site.
6. Remove temporary backup artifacts.

## Outstanding decision

MariaDB root credentials and the approved backup/retention policy are required before this drill can be completed. Frappe Cloud region and backup retention remain deferred.
