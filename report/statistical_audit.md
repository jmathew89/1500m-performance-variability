# Data and Statistical Audit

## Purpose

This audit reviews the data extraction, sample construction, descriptive statistics, bootstrap procedures, exploratory race-spacing analysis, and reproducibility controls used in this project. It is a methodological review of the available public data, not an independent validation of the NRCD's original result entries.

## Source and reproducibility

The analysis uses NRCD Public Anonymized Dataset v2.1.0, pinned to source commit `d275327dba49d9f0afd5a614515b74ae949bbcd6`. The source files used are `result.csv`, `athlete.csv`, and `meet.csv`.

| Source file | Git blob SHA-1 |
|---|---|
| `result.csv` | `41f5facbc8d11e91c9023497713d3a5d98115710` |
| `athlete.csv` | `4ee8d27d58e470b8430ccc28742426ba8393773a` |
| `meet.csv` | `e27035d34633c3a3624464243dc225a523cb5160` |

The preparation script checks each downloaded or cached file against its exact Git blob SHA-1 identifier before processing it. This detects a mismatched or damaged local input and prevents an unpinned source update from silently changing the analysis.

The source datasheet identifies `running_event_id = 11` as the 1500m event and `sport_id = 3` as Outdoor Track. It also states that the public dataset contains approved NRCD results, is NIRCA-centric rather than a census of collegiate running, and recommends gender-stratified analysis.

## Independent reconstruction of the sample

The audit independently re-applied the event, sport, and date filters to the pinned source tables, joined athlete and meet metadata, converted times, and resolved duplicate athlete-meet entries.

| Audit item | Reproduced count |
|---|---:|
| Filtered source rows | 3,488 |
| Athlete-meet records after duplicate resolution | 3,487 |
| Distinct athletes in the prepared extract | 1,897 |
| Athlete-seasons with at least 2 recorded meets | 775 |
| Athlete-seasons with at least 3 recorded meets | 233 |
| Athlete-seasons with at least 4 recorded meets | 56 |
| Primary-cohort distinct athletes | 213 |
| Primary-cohort performances | 766 |
| Primary-cohort adjacent recorded-meet comparisons | 533 |

The single duplicate athlete-meet group is athlete ID 5825 at meet ID 1092. Its two 1500m entries are 4:13.50 and 4:17.89; the faster 4:13.50 entry is retained. All 3,488 filtered source rows joined to an athlete record. No malformed time strings were found in the filtered source sample.

The date filter is applied to the meet start date. The resulting records fall between February 24, 2024 and May 8, 2026. The 2026 observations are partial. The calendar-year label is equivalent to the NRCD-recommended August-to-July season block for these observed February-to-May performances, because the extract contains no August-to-December or January results that would cross the grouping boundary.

## Data-date limitation

The source result table does not contain the individual date on which an athlete ran the 1500m. The meet table supplies a start and end date. Both are retained in the prepared data, and successive recorded meets are ordered by meet start date.

For the primary cohort, none of the 533 successive meet date ranges overlap. Thus, the order of the adjacent recorded meets is unambiguous. However, the exact interval between the two 1500m performances cannot be known from this source alone.

| Date-range audit | Result |
|---|---:|
| Median gap between meet start dates | 13 days |
| Median lower bound for the actual event-date gap | 12 days |
| Median upper bound for the actual event-date gap | 14 days |
| Minimum lower bound across all primary pairs | 4 days |
| Maximum upper bound across all primary pairs | 57 days |
| Primary pairs with a multi-day meet at either endpoint | 397 of 533 |
| Successive pairs with overlapping or touching meet-date boundaries | 0 |

Using meet end dates or meet-span midpoints instead of meet start dates gives similarly small Spearman correlations with absolute time change, approximately 0.0788 and 0.0772, compared with 0.0803 using meet start dates. The correlation should therefore be described as an association with a meet-date spacing proxy, not an exact race-recovery interval.

## Statistical-method review

### Successive changes

For each athlete-season, records are ordered by meet start date. The signed change is current time minus previous time; positive values mean the later recorded time was slower. Absolute changes are used to summarize the size of a change without direction. Percentage changes use the previous time as the denominator.

The primary cohort contains athlete-seasons with at least three recorded results. Results are summarized both at the athlete-season level and at the pooled pair level. These answer different questions: the former gives each athlete-season equal weight, while the latter gives more weight to athlete-seasons with more recorded meets.

### Within-season spread and trend

The sample standard deviation uses the usual (n-1) denominator. The coefficient of variation is the sample standard deviation divided by the mean time, multiplied by 100. A separate ordinary least-squares line relates time to elapsed meet-start days for each eligible athlete-season. The reported slope is scaled to 30 days, and the residual standard error uses the residual degrees of freedom (n-2).

The trend adjustment is supplementary. In a three-race athlete-season it has only one residual degree of freedom, and a straight line may not describe an athlete's progression. Neither the standard deviation nor the trend residual standard error isolates physiological fitness.

### Rank correlation

Spearman correlation is calculated as the Pearson correlation of average ranks, including average ranks for tied values. This is appropriate for an exploratory monotonic association when a linear relationship is not assumed. It does not adjust for training, meet quality, race tactics, track conditions, weather, or missing competitions.

### Cluster bootstrap

The pooled confidence intervals use 2,000 percentile bootstrap resamples of distinct athlete IDs. When an athlete is sampled, all of that athlete's qualifying athlete-seasons and pairs are retained together. Gender-specific pair-median intervals resample athlete IDs within the source gender category. The race-spacing interval is also resampled by athlete ID.

Percentile endpoints use linear interpolation between ordered bootstrap estimates (Hyndman-Fan type 7). These intervals represent resampling uncertainty for the athletes and recorded results in this dataset. They do not correct selection bias or incomplete database coverage.

## Robustness findings from the independent data audit

The primary cohort's absolute pair changes are right-skewed. The median is approximately 4.98 seconds, while the mean is approximately 7.17 seconds. The interquartile range is approximately 2.08 to 10.05 seconds. The 95th percentile is approximately 21.22 seconds, and the largest observed change is 50.04 seconds.

Thirty-two of 533 pairs have an absolute change greater than 20 seconds. Removing those pairs as a sensitivity check changes the median absolute difference from 4.98 to 4.66 seconds. The meet-start-gap Spearman correlation changes from 0.0803 to 0.0778. Winsorizing absolute changes at the 95th percentile leaves the correlation at 0.0803. The mean pair absolute change is 7.1667 seconds; the interquartile range is 2.08 to 10.05 seconds, the 95th percentile is 21.222 seconds, and the maximum is 50.04 seconds. These checks indicate that the weak spacing association is not being created by the largest changes. The large changes are retained in the primary analysis because the source provides no evidence that they are data errors.

The pair-level medians also differ by source gender category. The F category contains 152 primary-cohort pairs from 62 athletes, with a median absolute change of 7.395 seconds and a median absolute percentage change of 2.1968%. Its athlete-cluster 95% intervals are 6.0836 to 9.74 seconds and 1.8218% to 2.7605%, respectively. The M category contains 381 pairs from 151 athletes, with a median absolute change of 4.31 seconds and a median absolute percentage change of 1.5195%. Its intervals are 3.6896 to 4.86 seconds and 1.307% to 1.7899%. The pooled median of 4.98 seconds is secondary because the category sample sizes differ and the NRCD datasheet recommends gender-stratified analysis. These are descriptive differences and do not establish inherent differences in consistency.

## Verification status

The updated GitHub Actions pipeline completed successfully with all **23 unit tests passing**. The workflow also downloaded and verified the pinned source-file hashes, regenerated the prepared data, analysis tables, JSON and Markdown summaries, and all four figures.

## Corrections made during the audit

1. Retained meet start and end dates rather than treating meet start dates as exact individual race dates.
2. Renamed the race-spacing measure to identify it as a meet-start-date gap and added bounds for the possible event-date interval.
3. Added sensitivity calculations using meet end dates and meet-span midpoints.
4. Added pair-level gender summaries and athlete-cluster bootstrap intervals within each gender category.
5. Added absolute-change distribution summaries, exclusion sensitivity above 20 seconds, and winsorization sensitivity at the 95th percentile.
6. Tightened the time parser so malformed component values such as 4:60 or 1:60:00 are rejected. No such malformed values were present in the audited source extract.
7. Added Git blob integrity checks for the three pinned source files and retries for transient source-download errors.
8. Changed bootstrap percentile calculations to linearly interpolated percentile endpoints.
9. Expanded unit tests for date ranges, time parsing, tied ranks, percentile interpolation, reproducible cluster bootstraps, and source-file hashing.
10. Corrected the report and README's line breaks, figure descriptions, artifact links, and dependency statement.

## Interpretation limits

The sample represents approved results in the NRCD public extract, not all collegiate runners or every race an included athlete ran. Consecutive records in the database may not be consecutive races in an athlete's actual schedule. Meet dates do not identify the exact day of the event. The dataset also does not provide enough context to separate fitness changes from training phase, competition, tactics, venue, weather, or other conditions.

The defensible conclusion is limited to the recorded sample: adjacent recorded outdoor 1500m performances often differ by several seconds, the size of the observed changes varies by source gender category, and meet-start spacing has a very weak monotonic association with absolute time change. None of these findings establishes a causal effect or directly measures physiological consistency.

## Data attribution

Karr, J., Darden, B., & Pell, N. (2026). *National Running Club Database: Public Anonymized Dataset* (Version 2.1.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17917357

The dataset is licensed under Creative Commons Attribution 4.0 International (CC BY 4.0). This project is an independent analysis and is not affiliated with or endorsed by the NRCD or its authors.
