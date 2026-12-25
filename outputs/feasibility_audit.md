# Initial data feasibility audit

This audit records the source-data counts used to approve the project's descriptive scope. The counts were calculated from the NRCD v2.1.0 source tables, using the same event, sport, and date filters recorded in `DATA_SOURCE.md`.

## Filters

- Sport: Outdoor Track (`sport_id = 3`)
- Event: 1500m (`running_event_id = 11`)
- Meet dates: August 1, 2023 through July 31, 2026
- Research unit: one athlete's fastest 1500m result at one meet
- Season: calendar year of the meet date

## Counts

| Measure | Count |
|---|---:|
| Filtered source rows before duplicate resolution | 3,488 |
| Unique athlete-meet performances | 3,487 |
| Distinct athletes | 1,897 |
| Athlete-season groups with 2+ races | 775 |
| Athlete-season groups with 3+ races | 233 |
| Athlete-season groups with 4+ races | 56 |
| Distinct athletes represented among 3+ race athlete-seasons | 213 |

## By year

| Season | Performances after duplicate resolution | Athletes | Athlete-seasons with 2+ races | With 3+ races | With 4+ races |
|---|---:|---:|---:|---:|---:|
| 2024 | 1,461 | 917 | 363 | 128 | 43 |
| 2025 | 888 | 690 | 154 | 39 | 4 |
| 2026 | 1,138 | 805 | 258 | 66 | 9 |

The observed 1500m result dates range from February 24, 2024 through May 8, 2026. Although the source release includes data through July 2026, the extracted 1500m outdoor-track rows do not extend through the full 2026 season.

## Date-range and duplicate audit

The source `result.csv` identifies the meet but does not contain an individual event date. The linked `meet.csv` file supplies both `start_date` and `end_date`; the preparation script retains both. Within the primary 3+ cohort, all 533 successive meet date ranges are non-overlapping. The median meet-start gap is 13 days, while the median lower and upper bounds for the possible event-date interval are 12 and 14 days. 397 pairs have at least one multi-day meet endpoint. The start-date, end-date, and meet-span-midpoint Spearman correlations with absolute change are all very small and similar (approximately 0.0803, 0.0788, and 0.0772).

There is one duplicate athlete-meet group in the filtered source: athlete 5825 at meet 1092, with entries of 4:13.50 and 4:17.89. The faster 4:13.50 entry is retained. All 3,488 filtered rows joined to an athlete record, and no malformed time strings were found in the extracted 1500m outdoor sample.

## Interpretation and limits

The sample is sufficient for a descriptive study of within-season changes. The primary cohort of 233 athlete-season groups has at least three distinct-meet observations; a stricter four-race cohort has 56 groups. These groups are not all independent because some athletes appear in more than one season.

The dataset is centered on U.S. collegiate club running and includes approved results in the NRCD database, not every collegiate track competition. The data also do not identify every race an athlete ran. The study must therefore describe variation in the available recorded results, not claim to measure an athlete's complete season or underlying fitness.

The preparation script checks that the source tables reproduce the counts above. If the pinned source does not reproduce them, the script stops rather than silently updating the baseline.
