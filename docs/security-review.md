# Security and Permission Review

## Evidence

- Full app suite: 126 tests passing on the dev site.
- Permission, review, export, withdrawal, and anonymisation tests cover role gates and area scope.
- Browser smoke tests cover coordinator, principal, analyst, field agent, registry admin, and campaign manager access.

## Role matrix

| Role | Supporter records | Review | Agents | Exports | Anonymise |
| --- | --- | --- | --- | --- | --- |
| Registry Admin | Full | Yes | Yes | Yes | Yes |
| System Manager | Full | Yes | Yes | Yes | Yes |
| Principal | Read, scoped | No | Assign within scope | No | No |
| Campaign Manager | Read/write, scoped | Yes | Manage within scope | Yes | No |
| Area Coordinator | Read/write, assigned area | Yes | Manage within area | No | No |
| Field Agent | Own records, assigned villages | No | No | No | No |
| Analyst | None | No | No | No | No |

## Controls checked

- Field Agent reads and writes are restricted by owner and village scope.
- Withdrawn records are hidden from normal non-privileged reads.
- Duplicate records are hidden from Field Agents.
- Review fields are permlevel 1 and only review roles can write them.
- Review queue, possible duplicates, and paper queues respect area scope.
- Exports require `can_export`; every export writes an `Export Log` and a private file.
- Export purpose is required and the 10k row cap is enforced.
- Manual anonymisation requires Registry Admin/System Manager and a withdrawn record.
- Anonymisation clears identity/contact/notes/interaction notes and records an audit comment.
- Analyst cannot read individual supporter records.
- Guest access is not enabled on the Studio app.
- Placeholder email login is rejected; phone/username login is required for synthetic users.
- No personal data is persisted in browser storage by the Studio app.
- Export files are private and served through authenticated file access.

## Residual risks and open decisions

- Legal sign-off for consent wording, controller registration, and hosting is pending.
- Real-agent UAT on target phones has not run.
- Frappe Cloud region and backup retention are not decided.
- MariaDB root credentials are not available in this environment, so the restore half of the backup drill is blocked.
- SMS provider data-processing review remains in Plan 11.
- Search uses `%term%` and remains a deliberate full-scan trade-off at the measured 100k scale.

## Production settings checklist

- `developer_mode = 0`
- `allow_tests = false`
- Debug and live reload disabled.
- Production admin accounts created separately; no shared development passwords.
- TLS and trusted host configuration verified.
- Worker count sized to production hardware.
- Backups encrypted and retained under the approved policy.
- Error Log, Scheduled Job Log, and slow query monitoring reviewed.
