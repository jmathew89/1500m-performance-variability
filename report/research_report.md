# How Much Do Collegiate Club Runners' 1500m Times Change Within a Season?

## Abstract

This study describes how recorded outdoor 1500m performances change between successive competitions for collegiate club runners. Using version 2.1.0 of the National Running Club Database (NRCD), I filtered the result tables to outdoor-track 1500m races dated August 1, 2023 through July 31, 2026. I retained the fastest result for each athlete at each meet and grouped performances by athlete and calendar-year season. The primary analysis includes 233 athlete-season groups with at least three recorded races, representing 213 distinct athletes, 766 performances, and 533 successive-race comparisons.

Across the primary cohort, the median athlete-season sample standard deviation was 5.226 seconds, and the median coefficient of variation was 1.782%. The median absolute change across all successive-race pairs was 4.98 seconds. A linear time trend was also fitted within each eligible athlete-season to separate steady progression from scatter around that trend. The median fitted trend was -3.615 seconds per 30 days, while the median residual standard error was 4.118 seconds. These results describe the performances recorded in this database extract. They do not represent complete seasons for every athlete or isolate changes in fitness.

## 1. Research question

**How much do collegiate club runners' 1500m performances change between successive competitions within an outdoor track season?**

The goal is to quantify the size of observed changes, rather than predict future performances or explain why an athlete ran faster or slower. A race time is affected by more than fitness, so this study treats the recorded time as an outcome influenced by training, tactics, competition, weather, track conditions, and other factors.

## 2. Data

### Source

The data come from the National Running Club Database (NRCD) Public Anonymized Dataset, version 2.1.0. The dataset is distributed under the Creative Commons Attribution 4.0 International license.

- Dataset repository: https://github.com/National-Running-Club-Database/national_running_club_database_public_dataset
- Version 2.1.0 record: https://zenodo.org/records/17917357
- Dataset documentation: https://github.com/National-Running-Club-Database/national_running_club_database_public_dataset/blob/v2.1.0/DATASHEET.md
- License: https://creativecommons.org/licenses/by/4.0/

The preparation script downloads the source tables from a fixed repository commit, rather than the moving default branch. The source version and commit are recorded in `src/prepare_data.py` and `DATA_SOURCE.md`.

### Filters and preparation

I selected records meeting all of the following conditions:

- Sport: Outdoor Track (`sport_id = 3`).
- Event: 1500m (`running_event_id = 11`).
- Meet date: August 1, 2023 through July 31, 2026, inclusive.

The result, athlete, and meet tables were joined using their database identifiers. Result times were converted to seconds. If an athlete had multiple 1500m entries at the same meet, only the fastest entry was retained. This makes the unit of observation one athlete's performance at one meet, rather than multiple heat or event-type entries from the same meet.

The filtered source contained 3,488 rows. Removing the one extra athlete-meet entry left 3,487 athlete-meet performances from 1,897 distinct athletes. The preparation script checks these counts and stops if the pinned source does not reproduce them.

### Sample construction

The season is defined as the calendar year of the meet date. An athlete can therefore contribute more than one athlete-season if they appear in multiple years.

The analysis uses three minimum-race thresholds:

| Cohort | Athlete-season groups | Distinct athletes | Successive pairs |
|---|---:|---:|---:|
| At least 2 races | 775 | 659 | 1,075 |
| At least 3 races (primary) | 233 | 213 | 533 |
| At least 4 races | 56 | 55 | 179 |

The primary cohort requires at least three recorded races because two observations provide only one successive comparison and do not support a useful within-season variability summary. The two-race and four-race thresholds are retained as sensitivity checks.

The observed 1500m results in this extract range from February 24, 2024 through May 8, 2026. In particular, 2026 is only partially represented, even though the selected date window extends through July 2026.

## 3. Statistical methods

### Unit of analysis

The main unit is the athlete-season. This gives each athlete-season equal weight in group-level medians, rather than allowing athletes with many recorded races to dominate those summaries.

### Within-season standard deviation

For each athlete-season, I calculated the sample standard deviation of its recorded 1500m times. This measures the spread of the times around that athlete-season's mean. I also calculated the coefficient of variation, defined as the sample standard deviation divided by the mean time and multiplied by 100. This expresses the spread relative to the athlete-season's average time.

Standard deviation does not distinguish between irregular fluctuation and a steady improvement or decline over the season. It is therefore not treated as the only measure of variability.

### Successive-race changes

Performances were ordered by meet date. For each adjacent pair, the change was calculated as current time minus previous time, in seconds. A positive value means the later time was slower. A negative value means the later time was faster. Absolute changes were used when summarizing the typical size of a change, regardless of direction. Percentage change was calculated relative to the previous time.

Two summaries are reported:
1. The median of each athlete-season's own median absolute successive change. This gives every athlete-season equal weight.
2. The median across all successive-race pairs. This gives more weight to athlete-seasons with more recorded races.

These statistics answer slightly different questions and should not be treated as interchangeable.

### Race spacing and absolute performance change

As an exploratory follow-up, I calculated the calendar-day interval between each pair of successive recorded races and examined whether longer intervals were associated with larger absolute time changes. The analysis uses the same primary cohort of athlete-seasons with at least three recorded races. The outcome is the absolute difference, in seconds, between the two adjacent performances. The interval is the number of calendar days between their meet dates.

I used Spearman's rank correlation rather than ordinary Pearson correlation because the relationship need not be linear and the change values may be affected by outliers. To account for repeated observations from the same runner, I calculated a percentile confidence interval using 2,000 bootstrap resamples of distinct athlete IDs. All eligible pairs from a selected athlete were retained together in each resample. This interval describes resampling uncertainty within the observed dataset, not uncertainty caused by missing races or non-random database coverage.

This is an association analysis, not a test of a recovery-time intervention. Race spacing may be related to meet scheduling, training plans, competition level, season timing, or other factors. A correlation cannot establish that a longer interval caused a smaller or larger performance change.

### Adjustment for a linear time trend

For athlete-seasons with at least three races and more than one distinct race date, I fitted an ordinary least-squares line relating time in seconds to elapsed calendar days. The slope is reported as seconds per 30 days. I then calculated the residual standard error as the square root of the residual sum of squares divided by (n - 2). This measures the typical size of the deviations around the fitted linear trend, using the conventional residual degrees of freedom for a line with an intercept and slope. It is a descriptive adjustment, not a physiological model. With only three races, it is based on one residual degree of freedom and can be unstable. It is therefore a supplementary result rather than the primary measure.

### Athlete-cluster bootstrap intervals

To quantify resampling uncertainty, I used 2,000 percentile bootstrap resamples of distinct athlete IDs in the primary cohort. When an athlete was selected, all of that athlete's qualifying athlete-seasons were included together. This preserves the dependence between multiple seasons contributed by the same athlete. The interval endpoints are the 2.5th and 97.5th percentiles of the bootstrap estimates.

These intervals describe how the estimates vary under resampling of athletes represented in this dataset. They do not correct for missing races, non-random database coverage, or other sources of selection bias. They should not be interpreted as a guarantee that the true value for all collegiate club runners lies within the interval.

## 4. Results

### Primary cohort

The primary cohort contains 233 athlete-season groups, representing 213 distinct athletes. Those groups include 766 recorded performances and 533 successive-race comparisons.

| Measure | Result |
|---|---:|
| Median within-season sample standard deviation | 5.226 seconds |
| Median within-season coefficient of variation | 1.782% |
| Median fitted linear trend | -3.615 seconds per 30 days |
| Median trend residual standard error | 4.118 seconds |
| Median athlete-season median absolute successive change | 6.26 seconds |
| Median absolute change across all successive pairs | 4.98 seconds |
| Median absolute percentage change across all successive pairs | 1.742% |

The athlete-cluster bootstrap produced the following 95% percentile intervals:

| Estimate | 95% bootstrap interval |
|---|---:|
| Median within-season standard deviation | 4.683 to 5.963 seconds |
| Median within-season coefficient of variation | 1.6206% to 2.0822% |
| Median athlete-season median absolute successive change | 5.285 to 6.84 seconds |
| Median pooled pair absolute change | 4.51 to 5.75 seconds |

The interval for the pooled pair-level median is wider in scope than a calculation that treats all 533 pairs as independent. Resampling athletes keeps each athlete's seasons and race-pair observations together. However, the interval still reflects only the observed sample and cannot account for unrecorded performances or selection into the database.

The median within-season standard deviation of 5.226 seconds indicates that the recorded times in a typical athlete-season were spread by several seconds around that athlete-season's mean. The median coefficient of variation was 1.782%.

The pooled median absolute change was 4.98 seconds. Put another way, half of the adjacent comparisons in the primary cohort had an absolute time change no greater than approximately 4.98 seconds, and half had a change at least that large. This is a pair-level median, not the median of the athlete-season medians. The latter was 6.26 seconds.

The median fitted trend was negative, meaning that the typical fitted line showed faster times later in the season. The median slope was -3.615 seconds per 30 days. The median residual standard error around those fitted lines was 4.118 seconds. The trend result suggests that progression can contribute to the spread measured by an ordinary standard deviation, but the residual measure remains a simple and potentially unstable adjustment.

### Race spacing and absolute performance change

The primary cohort contains 533 successive-race pairs from 213 distinct athletes. The median interval between recorded races was 13 days. The Spearman rank correlation between the interval in days and the absolute time change was **0.0803**, indicating a very weak positive association in this sample.

The athlete-cluster bootstrap 95% interval was **-0.0076 to 0.1658**. Because the interval includes zero, the data do not provide a clear indication of a monotonic association between the time between recorded races and the size of the next time change. The point estimate is small, and the interval is compatible with little or no association.

This should not be interpreted as evidence that race spacing has no effect on performance. The interval measures resampling uncertainty among the athletes represented in this dataset, and the database may omit races. The observed interval between two recorded meets may therefore differ from the athlete's actual time since their previous competition. Training plans, race schedules, competition conditions, and season timing may also affect both variables. The analysis is observational and cannot identify a causal effect.

### Sensitivity to the minimum number of races

| Minimum races | Athlete-season groups | Distinct athletes | Successive pairs | Median absolute pair change |
|---|---:|---:|---:|---:|
| 2+ | 775 | 659 | 1,075 | 5.19 seconds |
| 3+ | 233 | 213 | 533 | 4.98 seconds |
| 4+ | 56 | 55 | 179 | 4.75 seconds |

The pooled median absolute pair change is similar across the three thresholds, ranging from 4.75 to 5.19 seconds. This suggests that the central pair-level result is not highly sensitive to the choice of a two-, three-, or four-race minimum in this dataset. The four-race cohort is much smaller, however, so it should not be treated as equally representative.

### Results by gender

| Gender category in source | Athlete-season groups | Distinct athletes | Median within-season SD | Median CV | Median athlete-season absolute change |
|---|---:|---:|---:|---:|---:|
| F | 66 | 62 | 8.1755 seconds | 2.3975% | 8.36 seconds |
| M | 167 | 151 | 4.582 seconds | 1.6516% | 4.98 seconds |

The recorded female and male categories have different sample sizes. These descriptive differences should not be interpreted as evidence that one group is inherently more or less consistent. The dataset does not control for differences in athlete composition, race schedules, performance levels, or the completeness of recorded results.

### Results by season

| Season | Athlete-season groups | Distinct athletes | Performances | Median within-season SD | Median CV | Median athlete-season absolute change |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 128 | 128 | 437 | 5.241 seconds | 1.7498% | 6.34 seconds |
| 2025 | 39 | 39 | 122 | 4.059 seconds | 1.6516% | 5.285 seconds |
| 2026 | 66 | 66 | 207 | 6.0775 seconds | 2.1041% | 6.85 seconds |

These season summaries are not directly comparable as complete annual samples. The 2026 records end on May 8, and the number of qualifying athlete-season groups varies substantially by year. The observed differences may reflect coverage and sample composition rather than real changes in performance variability between years.

### Figures and reproducible outputs

The workflow generates three figures from the prepared data:

1. **Successive-race change distribution:** a histogram of absolute time differences across the 533 adjacent-race pairs in the primary cohort, with the pooled median marked.
2. **Within-season variability by year:** boxplots of athlete-season sample standard deviations for 2024, 2025, and 2026. The 2026 group is explicitly marked as partial.\n3. **Race spacing and absolute change:** a scatter plot of the number of days between successive recorded races against the absolute difference in their 1500m times.

The PNG and SVG versions, along with the generated CSV tables and JSON summary, are available as the `1500m-analysis-outputs` artifact from the [successful analysis workflow](https://github.com/jmathew89/1500m-performance-variability/actions/runs/51723650130). Open the run and download the artifact in its Artifacts section.

## 5. Limitations

1. **Incomplete coverage.** The NRCD is centered on collegiate club running and does not include every collegiate track athlete or every race. An athlete's recorded sequence may omit competitions that occurred outside the database.
2. **Partial 2026 season.** The extracted 2026 results end on May 8. The 2026 summary is not a full-season estimate.
3. **Repeated athletes.** Some athletes appear in more than one calendar-year season. Athlete-season groups are therefore not all statistically independent.
4. **Unequal observation counts.** Athlete-seasons have different numbers of recorded races. Pair-level summaries give more weight to athlete-seasons with more races, while athlete-season-level summaries give each group equal weight.
5. **No causal interpretation.** Race times are influenced by training, tactics, competition, weather, track conditions, and other circumstances. This analysis cannot isolate fitness or explain the cause of a change.
6. **Simple trend model.** A straight line may not describe an athlete's actual progression. Training and racing patterns can be nonlinear, and the residual standard error is especially uncertain for athlete-seasons with only three races.
7. **Race spacing is observational.** The interval between recorded meets does not necessarily equal time since an athlete last raced, because the dataset may omit competitions. Any association with the next time change may reflect scheduling, training, competition, or other factors rather than the interval itself.\n8. **Same-day meets.** If an athlete has results at separate meets on the same date, the chronological ordering uses meet ID to break the date tie. The order of those same-day results may not represent the actual sequence.

## 6. Conclusion

In the recorded NRCD sample, collegiate club runners' successive outdoor 1500m times commonly differed by several seconds. For athlete-seasons with at least three recorded races, the median absolute difference across adjacent performances was 4.98 seconds. At the athlete-season level, the median within-season standard deviation was 5.226 seconds, corresponding to a median coefficient of variation of 1.782%.

A linear adjustment produced a median fitted trend of -3.615 seconds per 30 days and a median residual standard error of 4.118 seconds. The exploratory association between race spacing and absolute change was very weak (Spearman rho = 0.0803), with an athlete-cluster bootstrap interval from -0.0076 to 0.1658. The interval includes zero, so the data do not show a clear monotonic relationship. This reinforces the importance of distinguishing season-long progression from deviations around a trend, although the simple model is not sufficient to identify underlying fitness changes.

The most defensible conclusion is limited to the available records: successive 1500m performances in this collegiate club dataset often varied by a few seconds, and the typical size of that variation was broadly similar across the tested minimum-race thresholds. A broader claim about all collegiate runners, or about physiological consistency, would require more complete race histories and additional contextual data.

## Data attribution

Karr, J., Darden, B., & Pell, N. (2026). *National Running Club Database: Public Anonymized Dataset* (Version 2.1.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17917357

This project is an independent analysis of an adapted extract and is not affiliated with or endorsed by the NRCD or its authors.
