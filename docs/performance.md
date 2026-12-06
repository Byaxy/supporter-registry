# Performance Record

## Environment

- Site: `supporter-registry.localhost`
- Frappe: v16.62.2
- Database: MariaDB
- Synthetic dataset: 100,000 supporters, 30,000 interactions, 118 admin areas, 13 synthetic users, 13 area assignments.
- Seed time: 27.31 seconds.
- Benchmark rounds: 3; values below are medians.

## Indexes added

DocType field indexes:

- `Supporter.captured_at`
- `Supporter.duplicate_score`
- `Interaction.occurred_at`
- `Export Log.timestamp`

Composite indexes:

- `Supporter(village, status)`
- `Supporter(status, captured_at)`
- `Interaction(owner, occurred_at)`
- `Interaction(supporter, status)`

## Benchmark results

| Operation | Median |
| --- | ---: |
| Supporter list, page 1 | 2.57 ms |
| Supporter search, `%term%` | 294.42 ms |
| Supporter area filter | 3.47 ms |
| Review queue, unverified | 134.87 ms |
| Review queue, possible duplicates | 120.31 ms |
| Dashboard summary | 95.46 ms |
| Dashboard trend | 38.85 ms |
| Dashboard breakdown | 236.66 ms |
| Dashboard coverage | 8.99 ms |
| Dashboard quality | 78.60 ms |
| Dashboard activity | 73.94 ms |
| Field home | 32.56 ms |
| Follow-up list | 3.26 ms |
| Interaction list | 1.94 ms |
| Excel export, about 5k rows | 412.93 ms |

## Query plans

- Supporter list uses `village` and a filesort for `modified desc`.
- Possible duplicates uses `duplicate_score_index`.
- Trend uses `captured_at_index`.
- Activity capture still uses a full scan and temporary grouping. At 100k rows this measured about 74 ms, so no further index change was justified.
- Search uses `%term%`, so it cannot use the name/phone indexes. It measured about 294 ms at 100k rows. Revisit only if production search latency becomes a problem.

## Decision

No query required an additional code change after measurement. The search pattern and activity grouping are accepted for Phase 1 at the measured scale.

## Cleanup

All synthetic users, areas, supporters, interactions, consent text, export logs, and files were removed after the benchmark. Verified counts returned to zero.
