# Reference data import

Geography data lives in `Admin Area`. Polling stations live in `Polling Station`.

## Upload

Use Desk Data Import as System Manager or Registry Admin.

1. Import `Admin Area` first.
2. Import `Polling Station` second.
3. Rebuild the tree and validate counts.

Required `Admin Area` columns:

```csv
code,area_name,parent_admin_area,unit_type,status,valid_from,valid_to
```

Required `Polling Station` columns:

```csv
code,station_name,parish,village,status
```

`level` and `is_group` are derived. `parent_admin_area`, `parish`, and `village`
use the target area `code`.

## Validate

```bash
bench --site supporter-registry.localhost execute supporter_registry.setup.reference_data.rebuild_admin_area_nested_set
bench --site supporter-registry.localhost execute supporter_registry.setup.reference_data.validate_reference_data
```

`validate_reference_data` reads `supporter_registry/reference_data/manifest.json`.
Set `"status": "ready"` and add expected counts and fixture checksums only after
the supplied sample data is loaded.

## Fixtures

Initial data is exported to `supporter_registry/fixtures/admin_area.json` and
`supporter_registry/fixtures/polling_station.json`:

```bash
bench --site supporter-registry.localhost export-fixtures --app supporter_registry
```

Fixtures seed initial data on migrate. Admin-created leaves are not deleted.
Retired areas keep their retired status when a fixture is re-imported.

After pilot, freeze or remove geography fixtures so daily retirement changes are
not overwritten by seed data.
