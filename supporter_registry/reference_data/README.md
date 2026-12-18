# Reference data

Production reference data is stored as standard app fixtures and synced on migrate:

- `fixtures/admin_area.json` — 445 admin areas for Nakasongola District (1 district, 2 counties, 15 sub-counties/town councils, 68 parishes, 359 villages).
- `fixtures/polling_station.json` — 193 polling stations from the official Electoral Commission 2021 station dataset. The EC 2025/2026 General Elections Report records 277 stations after reorganisation and splitting; refresh this fixture from the official EC 2026 gazette when available.
- `fixtures/issue.json` — 9 active campaign issue labels derived from Nakasongola District Development Plan IV priority sectors.
- `fixtures/consent_text.json` — active production consent wording (`nakasongola-production-v1`).

## Sources

- Uganda Electoral Commission, *Uganda's Verified Administrative Units* (July 2022), District 44 Nakasongola.
- Nakasongola District Development Plan IV (2026), Table 5 and local government priority sectors: https://npa.go.ug/wp-content/uploads/2026/05/Nakasongola-District-DP-IV.pdf
- Uganda Electoral Commission 2021 General Election polling station results for District 44 Nakasongola.
- EC General Elections Report 2025/2026, Appendix IX (reports 247 polling stations before splitting and 277 after splitting): https://www.ec.or.ug/sites/default/files/docs/EC%20_General_Elections_Report_2025_2026.pdf

## Validate

```bash
bench --site supporter-registry.localhost execute supporter_registry.setup.reference_data.rebuild_admin_area_nested_set
bench --site supporter-registry.localhost execute supporter_registry.setup.reference_data.validate_reference_data
```

`validate_reference_data` checks the counts and fixture checksums in `reference_data/manifest.json`, then verifies the nested set.

## Manual upload

Desk Data Import remains available for System Manager and Registry Admin:

1. Import `Admin Area` first.
2. Import `Polling Station` second.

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
