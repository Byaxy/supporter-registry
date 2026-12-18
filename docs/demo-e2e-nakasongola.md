# Nakasongola End-to-End Demo

Status: demo runbook for the current dev site. All people and supporters in this document are fictional.

Do not use real voter data. Use a disposable site for repeatable test runs when possible.

## Reference data only

The seed script creates reference data only:

- 1 demo consent version
- 25 Admin Areas
- 5 Polling Stations
- 8 Issues
- 10 demo users
- 9 Area Assignments

Seed does not create supporter records. Capture supporters through the five-step form so the demo exercises the real capture path.

## Prerequisites

- Bench is running. Use `bench start` from the bench root.
- Site: `supporter-registry.localhost`
- URL: `http://supporter-registry.localhost:8005`
- Registry Settings:

| Setting | Value |
| --- | --- |
| Minimum Aggregate Count | 5 |
| Duplicate Name Threshold | 0.85 |

Only one consent version can be active. Deactivate any other active consent before seeding.

## Seed reference data

```bash
cd /home/byaxy/frappe/supporter_registry
bench --site supporter-registry.localhost execute supporter_registry.scripts.demo_seed.run --kwargs '{"action": "reference"}'
```

Expected result:

```json
{
  "consent": {"name": "demo-nakasongola-v1", "created": true},
  "areas": {"total": 25, "created": 25},
  "stations": {"total": 5, "created": 5},
  "issues": {"total": 8, "created": 8},
  "users": {"total": 10, "created": 10},
  "assignments": {"total": 9, "created": 9}
}
```

The script is idempotent. Re-running it skips existing demo records and does not reset passwords.

Demo consent text:

```text
DEMO ONLY. I agree that the Nakasongola County campaign may record my name,
phone number, village, polling station, support level, and priority issues
for supporter mobilisation and follow-up. I understand that I can withdraw
consent at any time.
```

This is demo-only wording. Production uses the active `nakasongola-production-v1` consent fixture.

## Demo users

Temporary password: `Nakaso-Temp-2026!`

Final password after first-login change: `Nakaso-Demo-2026!`

| Role | Person | Phone | Scope |
| --- | --- | --- | --- |
| Principal | Demo Candidate | +256770100001 | Nakasongola County |
| Campaign Manager | Demo Campaign Manager | +256770100002 | Nakasongola County |
| Area Coordinator | Demo Coordinator Kakooge | +256770100003 | Kakooge |
| Area Coordinator | Demo Coordinator Wabinyonyi | +256770100004 | Wabinyonyi |
| Analyst | Demo Analyst | +256770100005 | Nakasongola County |
| Registry Admin | Demo Registry Admin | +256770100006 | Global |
| Field Agent | Demo Agent Kyambogo | +256770100011 | Kyambogo Parish |
| Field Agent | Demo Agent Kyabutaika | +256770100012 | Kyabutaika Parish |
| Field Agent | Demo Agent Wabigalo | +256770100013 | Wabigalo Parish |
| Field Agent | Demo Agent Kyamuyingo | +256770100014 | Kyamuyingo Parish |

First login forces a password change. After the change:

| Role | Home |
| --- | --- |
| Field Agent | Field Home |
| Coordinator / Campaign Manager | Review Home |
| Principal / Analyst | Dashboard |
| Registry Admin | Dashboard with admin navigation |

## Demo geography

| Level | Name | Parent |
| --- | --- | --- |
| District | Nakasongola | — |
| County | Nakasongola County | Nakasongola |
| Sub-county | Kakooge | Nakasongola County |
| Parish | Kyambogo | Kakooge |
| Village | Kyambogo | Kyambogo |
| Village | Kyanika | Kyambogo |
| Village | Kamuwanula | Kyambogo |
| Parish | Kyabutaika | Kakooge |
| Village | Kyampisi | Kyabutaika |
| Village | Kyanaka | Kyabutaika |
| Village | Wakasimba | Kyabutaika |
| Sub-county | Wabinyonyi | Nakasongola County |
| Parish | Wabigalo | Wabinyonyi |
| Village | Wabigalo | Wabigalo |
| Village | Namayonjo | Wabigalo |
| Village | Kibatiko | Wabigalo |
| Parish | Kyamuyingo | Wabinyonyi |
| Village | Kyamuyingo | Kyamuyingo |
| Village | Kyabaganga | Kyamuyingo |
| Village | Isegero | Kyamuyingo |
| Sub-county | Kalongo | Nakasongola County |
| Parish | Kiwambya | Kalongo |
| Village | Kiwambya | Kiwambya |
| Village | Nalukonge | Kiwambya |
| Village | Budengedde | Kiwambya |

Kalongo has no agent and no supporters. Use it to test coverage gaps.

## Polling stations

| Station | Code | Parish |
| --- | --- | --- |
| Kyambogo P/S | DEMO-PS-001 | Kyambogo |
| Kyabutaika P/S | DEMO-PS-002 | Kyabutaika |
| Wabigalo P/S | DEMO-PS-003 | Wabigalo |
| Kyamuyingo Chance School | DEMO-PS-004 | Kyamuyingo |
| Kiwambya P/S | DEMO-PS-005 | Kiwambya |

## Issues

Roads, Water, Health, Education, Youth jobs, Land, Security, Agriculture.

## Demo supporters

Capture these manually through the form. Do not import them.

Use Verbal consent, Registered voter = Yes for most, and vary preferred channel and volunteer willingness.

### Agent 01 — Kyambogo Parish

| Name | Phone | Sex | Age | Village | Station | Support | Issues |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Nakato Sarah | +256770200001 | F | 25-34 | Kyambogo | Kyambogo P/S | Strong | Roads, Water |
| Kato Moses | +256770200002 | M | 35-44 | Kyambogo | Kyambogo P/S | Leaning | Health, Education |
| Namusoke Betty | +256770200003 | F | 45-54 | Kyanika | Kyambogo P/S | Strong | Water, Youth jobs |
| Ssemanda John | +256770200004 | M | 18-24 | Kamuwanula | Kyambogo P/S | Undecided | Youth jobs, Land |
| Nakato Sarah | +256770200005 | F | 25-34 | Kyambogo | Kyambogo P/S | Strong | Roads, Water |
| Namubiru Aisha | +256770200006 | F | 55-64 | Kyanika | Kyambogo P/S | Unknown | Health, Security |

Use the second Nakato Sarah to exercise fuzzy duplicate review.

### Agent 02 — Kyabutaika Parish

| Name | Phone | Sex | Age | Village | Station | Support |
| --- | --- | --- | --- | --- | --- | --- |
| Kiyingi Paul | +256770200007 | M | 35-44 | Kyampisi | Kyabutaika P/S | Strong |
| Nabirye Joyce | +256770200008 | F | 25-34 | Kyanaka | Kyabutaika P/S | Leaning |
| Mugisha Robert | +256770200009 | M | 45-54 | Wakasimba | Kyabutaika P/S | Undecided |
| Nakamya Ruth | +256770200010 | F | 65+ | Wakasimba | Kyabutaika P/S | Unknown |

Mark Mugisha Robert and Nakamya Ruth as Paper entry.

### Agent 03 — Wabigalo Parish

| Name | Phone | Sex | Age | Village | Station | Support |
| --- | --- | --- | --- | --- | --- | --- |
| Ssentongo David | +256770200011 | M | 25-34 | Wabigalo | Wabigalo P/S | Strong |
| Nalubega Grace | +256770200012 | F | 35-44 | Namayonjo | Wabigalo P/S | Leaning |
| Kaggwa Peter | +256770200013 | M | 18-24 | Kibatiko | Wabigalo P/S | Undecided |
| Nakabuye Sylvia | +256770200014 | F | 45-54 | Namayonjo | Wabigalo P/S | Strong |

### Agent 04 — Kyamuyingo Parish

| Name | Phone | Sex | Age | Village | Station | Support |
| --- | --- | --- | --- | --- | --- | --- |
| Byaruhanga Emmanuel | +256770200015 | M | 35-44 | Kyamuyingo | Kyamuyingo Chance School | Strong |
| Nansubuga Aisha | +256770200016 | F | 25-34 | Kyabaganga | Kyamuyingo Chance School | Leaning |
| Tumusiime Innocent | +256770200017 | M | 55-64 | Isegero | Kyamuyingo Chance School | Undecided |
| Nabukenya Esther | +256770200018 | F | 18-24 | Kyamuyingo | Kyamuyingo Chance School | Unknown |

## End-to-end test

### A. Field Agent capture

1. Log in as Agent 01.
2. Confirm only Kyambogo Parish villages appear in the village picker.
3. Capture the six Agent 01 records.
4. Try to select a Wabigalo village. It must not be available.
5. Try a new capture using `+256770200001` again. The app must report the existing supporter.
6. Optionally save the entry as a duplicate for review.
7. Log in as Agent 02 and capture four records. Mark two as Paper entry.
8. Log in as Agent 03 and Agent 04 and capture their records.
9. Confirm Agent 03 cannot see Agent 01's Kyambogo records.

### B. Coordinator review

1. Log in as Coordinator Kakooge.
2. Open Review.
3. Confirm Wabinyonyi and Kalongo records are absent.
4. Verify Kato Moses with a note.
5. Open Possible duplicates and confirm the second Nakato Sarah appears.
6. Merge it into the first Nakato Sarah.
7. Open Duplicates and merge the duplicate-phone record if you saved one.
8. Open Paper entries and verify the two paper records.
9. Open Agents and confirm Kakooge coverage and activity.
10. Open Reports and confirm aggregates are visible.

### C. Withdrawal and anonymisation

1. Log in as Agent 01.
2. Open Ssemanda John.
3. Choose Withdraw consent, select Written, reason `Demo erasure request`.
4. Confirm the record disappears from the agent list.
5. Log in as Registry Admin.
6. Open My supporters, filter Withdrawn.
7. Open Ssemanda John and choose Anonymise.
8. Enter `Erasure request verified for demo`.
9. Confirm:
   - Name becomes `Anonymized Supporter`
   - Phone becomes `+256700000000`
   - Identity/contact notes and GPS/device fields are cleared
   - Interaction notes are cleared
   - Village, sex, age bracket, and support level remain
   - Anonymised date appears
   - A second anonymisation is blocked

### D. Principal and analyst views

1. Log in as Demo Candidate (Principal).
2. Confirm the home page is Dashboard.
3. Confirm My supporters and Follow-ups are in the navigation.
4. Open My supporters and open a supporter in Nakasongola County.
5. Confirm the detail shows interaction history.
6. Confirm there is no interaction composer.
7. Confirm there is no Verify, Merge, Withdraw, or Anonymise action.
8. Confirm Review is absent and redirects to No Access.
9. Confirm Agents is available for assignment work.
10. Log in as Demo Analyst.
11. Confirm only aggregate reports and dashboard are available.
12. Try `/registry/supporters` directly. It must redirect to No Access.

Principal can browse individual supporters read-only in assigned scope. Principal cannot create, update, withdraw, review, or add interactions.

### E. Campaign Manager

1. Log in as Demo Campaign Manager.
2. Review the county-wide queue.
3. Confirm the Campaign Manager can review and manage assignments.
4. Confirm there is no `/registry/exports` page and export APIs are absent.

### F. Negative permission tests

- Field Agent cannot open Review.
- Principal cannot review, withdraw, anonymise, or add interactions.
- Analyst cannot open individual supporter records.
- Coordinator cannot see another sub-county.
- Agent cannot see another parish.
- Withdrawn records are hidden from non-privileged users.
- Only Registry Admin and System Manager can anonymise.

## Pass criteria

The demo passes when:

- Agents capture only in assigned areas.
- Consent is required before save.
- Duplicate phone and fuzzy duplicate paths work.
- Coordinator review, verify, merge, paper, and withdrawal work.
- Principal browses supporters read-only, with interactions visible and no composer.
- Principal has no Review, withdraw, merge, verify, or anonymise actions.
- Analyst sees aggregate-only surfaces.
- Campaign Manager can review and manage assignments.
- Withdrawal hides the record.
- Anonymisation clears identity data, keeps aggregate fields, and is audited.
- Small groups are suppressed on dashboards.
- No role can access a screen outside its intended scope.

## Reset

Delete only demo data:

```bash
bench --site supporter-registry.localhost execute supporter_registry.scripts.demo_seed.run --kwargs '{"action": "cleanup"}'
```

Cleanup removes:

- Demo supporters with phone prefix `+2567702000` and their interactions
- Demo users by exact phone list
- Demo area assignments and user permissions
- Demo polling stations with code prefix `DEMO-PS-`
- Demo areas with code prefix `DEMO-NAKA-`
- Demo issues when unreferenced
- Consent `demo-nakasongola-v1` when unreferenced

Do not leave demo users or an active demo consent on a production site.
