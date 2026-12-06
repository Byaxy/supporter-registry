# Operational Drills

## Duplicate merge

- Verified through the review queue and merge dialog.
- Source marked `Duplicate`; interactions move to the master.
- Source remains hidden as an audit record.

## Withdrawal

- Field Agent withdrew their own record with method and reason.
- Record became `Withdrawn`; consent flag became `0`; phone key cleared.
- Record disappeared from the supporter list and could not be read by the agent.
- Repeat withdrawal was rejected.
- Coordinator withdrawal also removes the row from the review queue.

## Anonymisation

- Registry Admin withdrew a record, then anonymised it.
- Name, phone, address note, occupation, community role, GPS, device, and interaction notes were cleared.
- Area, sex, age bracket, support level, and consent audit fields remained.
- `anonymized_at` and an audit comment were recorded.
- Second anonymisation was rejected.
- Field Agent was blocked.

## Export

- Campaign Manager created an Excel export with a required purpose.
- Export succeeded, produced a private file, and appeared in History.
- Purpose omission is rejected.
- Field Agent cannot open `/exports` or call export APIs.
- The 10k row cap is tested in the automated suite.

## Performance

- Loaded 100k synthetic supporters and 30k synthetic interactions on the dev site.
- Ran the benchmark suite and query plans.
- Verified coordinator review, supporter list, and dashboard in the browser at that scale.
- Removed all synthetic users, areas, supporters, interactions, consent text, export logs, and files afterward.
