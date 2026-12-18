# Security and Permission Review

## Evidence

- Full app suite passes on the dev site after the production changes.
- Permission, review, withdrawal, anonymisation, dashboard, and authentication tests cover role gates and area scope.
- Browser smoke tests cover coordinator, principal, analyst, field agent, registry admin, and campaign manager access.

## Role matrix

| Role | Supporter records | Review | Agents | Anonymise |
| --- | --- | --- | --- | --- |
| Registry Admin | Full | Yes | Yes | Yes |
| System Manager | Full | Yes | Yes | Yes |
| Principal | Read, scoped | No | Assign within scope | No |
| Campaign Manager | Read/write, scoped | Yes | Manage within scope | No |
| Area Coordinator | Read/write, assigned area | Yes | Manage within area | No |
| Field Agent | Own records, assigned villages | No | No | No |
| Analyst | None | No | No | No |

## Controls checked

- Field Agent reads and writes are restricted by owner and village scope.
- Withdrawn records are hidden from normal non-privileged reads.
- Duplicate records are hidden from Field Agents.
- Review fields are permlevel 1 and only review roles can write them.
- Server-owned fields (`captured_by`, `captured_at`, consent timestamps, status, review fields) ignore client values.
- Field Agents cannot change phone numbers or consent fields through update; phone changes are Registry Admin-only and audit logged.
- Self-service password reset is disabled; password reset is administrator-controlled.
- Review queue, possible duplicates, paper, supporter list, and dashboard aggregates respect area scope.
- Bulk supporter list and review reads write `Registry Audit Log` entries.
- Manual anonymisation requires Registry Admin/System Manager and a withdrawn record.
- Anonymisation clears identity/contact/notes/interaction notes and records an audit comment.
- Analyst cannot read individual supporter records.
- Guest access is not enabled on the Studio app.
- Placeholder email login is rejected; phone/username login is required for synthetic users.
- No personal data is persisted in browser storage by the Studio app.
- No Excel/PDF export surface or API is shipped.

## Residual risks and follow-ups

- Real-agent UAT on target phones has not run.
- Restore drill must be completed on the Frappe Cloud production site.
- Search uses `%term%` and remains a deliberate full-scan trade-off at the measured 100k scale.
- Polling station fixture is based on the official EC 2021 station dataset (193 stations); refresh from the official EC 2026 gazette list when available.

## Production settings checklist

- `developer_mode = 0`
- `allow_tests = false`
- Debug and live reload disabled.
- Production admin accounts created separately; no shared development passwords.
- TLS and trusted host configuration verified.
- Worker count sized to production hardware.
- Session expiry `12:00`.
- Backups encrypted and retained under the approved policy.
- Error Log, Scheduled Job Log, and slow query monitoring reviewed.
