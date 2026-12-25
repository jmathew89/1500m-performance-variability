# How Much Do Collegiate Club Runners' 1500m Times Change Within a Season?

## Abstract

This study describes how recorded outdoor 1500m performances change between successive competitions for collegiate club runners. Using version 2.1.0 of the National Running Club Database (NRCD), I filtered the result tables to outdoor-track 1500m results at meets whose start dates fall from August 1, 2023 through July 31, 2026. I retained the fastest result for each athlete at each meet and grouped performances by athlete and calendar-year season. The primary analysis includes 233 athlete-season groups with at least three recorded races, representing 213 distinct athletes, 766 performances, and 533 successive-race comparisons.

In the primary cohort, pair-level median absolute change differed by source gender category: 7.40 seconds for F and 4.31 seconds for M. The pooled pair-level median was 4.98 seconds, but it is secondary because the dataset recommends gender-stratified analysis and the category sample sizes differ. The median athlete-season standard deviation and coefficient of variation across all groups were 5.226 seconds and 1.782%, respectively. A linear time trend was also fitted within each eligible athlete-season to separate steady progression from scatter around that trend. The median fitted trend was -3.615 seconds per 30 days, while the median residual standard error was 4.118 seconds. These results describe the performances recorded in this database extract. They do not represent complete seasons for every athlete or isolate changes in fitness.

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
- Meet start date: August 1, 2023 through July 31, 2026, inclusive.

The result, athlete, and meet tables were joined using their database identifiers. Result times were converted to seconds. The source has no individual event date in `result.csv`; `meet.csv` supplies meet start and end dates. Both dates are retained. If an athlete had multiple 1500m entries at the same meet, only the fastest entry was retained. This makes the unit of observation one athlete's performance at one meet, rather than multiple heat or event-type entries from the same meet.

The filtered source contained 3,488 rows. Removing the one extra athlete-meet entry left 3,487 athlete-meet performances from 1,897 distinct athletes. The preparation script checks these counts and stops if the pinned source does not reproduce them.

### Sample construction

The season is labeled by the calendar year of the meet start date. All selected 1500m outdoor results fall between February and May, so this year label does not split a year's observed outdoor season across the NRCD-recommended August 1 to July 31 school-year boundary. An athlete can contribute more than one athlete-season if they appear in multiple years.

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

Performances were ordered by meet start date, with meet ID as a deterministic tie-breaker. For each adjacent pair, the change was calculated as current time minus previous time, in seconds. The exact event date is unavailable in the source. All successive meet date ranges in the 2+, 3+, and 4+ cohorts are non-overlapping, so the chronological ordering is supported, but the exact calendar-day interval between races is not known. A positive value means the later time was slower. A negative value means the later time was faster. Absolute changes were used when summarizing the typical size of a change, regardless of direction. Percentage change was calculated relative to the previous time.

Two summaries are reported:
1. The median of each athlete-season's own median absolute successive change. This gives every athlete-season equal weight.
2. The median across all successive-race pairs. This gives more weight to athlete-seasons with more recorded races.

These statistics answer slightly different questions and should not be treated as interchangeable.

### Race spacing and absolute performance change

As an exploratory follow-up, I examined whether the number of calendar days between successive meet start dates was associated with the absolute time change. The analysis uses the primary cohort of athlete-seasons with at least three recorded performances. The meet-start gap is a proxy for race spacing, not the exact time between individual 1500m events.

The source supplies a meet start date and end date. For each pair, the possible event-date gap is bounded by (current meet start minus previous meet end) and (current meet end minus previous meet start). All 533 successive meet pairs have non-overlapping meet date ranges. The median meet-start gap is 13 days; the median lower and upper bounds for the possible event-date gap are 12 and 14 days. 397 pairs have at least one multi-day meet endpoint. Repeating the association calculation using meet end dates and meet-span midpoints provides a date-proxy sensitivity check.

I used Spearman's rank correlation rather than ordinary Pearson correlation because the relationship need not be linear and the change values may be affected by outliers. The 95% percentile interval uses 2,000 bootstrap resamples of distinct athlete IDs, retaining all eligible pairs from each sampled athlete together. The interval describes resampling uncertainty within the observed dataset, not uncertainty caused by missing races or non-random database coverage.

This is an observational association, not a test of a recovery-time intervention. Meet scheduling, training plans, competition level, season timing, and other factors may influence both variables. A correlation cannot establish that a longer interval caused a smaller or larger performance change.

### Adjustment for a linear time trend

For athlete-seasons with at least three races and more than one distinct race date, I fitted an ordinary least-squares line relating time in seconds to elapsed calendar days. The slope is reported as seconds per 30 days. I then calculated the residual standard error as the square root of the residual sum of squares divided by (n - 2). This measures the typical size of the deviations around the fitted linear trend, using the conventional residual degrees of freedom for a line with an intercept and slope. It is a descriptive adjustment, not a physiological model. With only three races, it is based on one residual degree of freedom and can be unstable. It is therefore a supplementary result rather than the primary measure.

### Athlete-cluster bootstrap intervals

Bootstrap percentile endpoints are calculated using linear interpolation between ordered resample estimates (Hyndman-Fan type 7). The same method is used for the pooled and gender-specific intervals.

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

The athlete-cluster bootstrap produced the following 95% percentile intervals. Endpoints use linear interpolation between ordered bootstrap estimates:

| Estimate | 95% bootstrap interval |
|---|---:|
| Median within-season standard deviation | 4.683 to 5.9634 seconds |
| Median within-season coefficient of variation | 1.6206% to 2.0822% |
| Median athlete-season median absolute successive change | 5.285 to 6.84 seconds |
| Median pooled pair absolute change | 4.5097 to 5.75 seconds |

The interval for the pooled pair-level median is wider in scope than a calculation that treats all 533 pairs as independent. Resampling athletes keeps each athlete's seasons and race-pair observations together. However, the interval still reflects only the observed sample and cannot account for unrecorded performances or selection into the database.

The overall median within-season standard deviation of 5.226 seconds and coefficient of variation of 1.782% are secondary summaries across source gender categories. The NRCD datasheet recommends stratifying by gender, so category-specific pair results are emphasized below.

The pooled median absolute change was 4.98 seconds. Put another way, half of the adjacent comparisons in the primary cohort had an absolute time change no greater than approximately 4.98 seconds, and half had a change at least that large. This is a pair-level median, not the median of the athlete-season medians. The latter was 6.26 seconds.

The median fitted trend was negative, meaning that the typical fitted line showed faster times later in the season. The median slope was -3.615 seconds per 30 days. The median residual standard error around those fitted lines was 4.118 seconds. The trend result suggests that progression can contribute to the spread measured by an ordinary standard deviation, but the residual measure remains a simple and potentially unstable adjustment.

### Race spacing and absolute performance change

The primary cohort contains 533 successive recorded-meet comparisons from 213 distinct athletes. The median meet-start gap is 13 days. The Spearman rank correlation between meet-start gap and absolute time change is **0.0803**, a very weak positive association.

The athlete-cluster bootstrap 95% interval is **-0.0076 to 0.1658**. It includes zero, so the data do not provide a clear indication of a monotonic association. Using meet end dates and meet-span midpoints yields similarly small correlations (**0.0788** and **0.0772**). The median lower and upper bounds for the possible event-date gap are **12 and 14 days**, respectively. No successive meet date ranges overlap, but 397 of the 533 pairs have a multi-day meet at one or both endpoints.

This should not be interpreted as evidence that time between races has no effect on performance. The source does not provide individual event dates and may omit competitions. The analysis is observational and cannot identify a causal effect.

### Distribution of pair-level changes and outlier sensitivity

The 533 absolute successive-recorded-meet changes are right-skewed. Their mean is 7.1667 seconds, compared with a median of 4.98 seconds. The interquartile range is 2.08 to 10.05 seconds. The 95th percentile is 21.222 seconds, and the maximum is 50.04 seconds. There are 135 pairs above 10 seconds, 63 above 15 seconds, 32 above 20 seconds, and 6 above 30 seconds.

The primary analysis retains all pairs. As a sensitivity check, excluding the 32 pairs above 20 seconds changes the median absolute change from 4.98 to 4.66 seconds. The meet-start-gap Spearman correlation changes from 0.0803 to 0.0778. Winsorizing absolute changes at the 95th percentile leaves the correlation at 0.0803. These checks suggest that the very weak spacing association is not being driven by the largest observed changes. The 20-second cut point is only a sensitivity threshold; the large changes are not treated as errors.

### Sensitivity to the minimum number of races

| Minimum races | Athlete-season groups | Distinct athletes | Successive pairs | Median absolute pair change |
|---|---:|---:|---:|---:|
| 2+ | 775 | 659 | 1,075 | 5.19 seconds |
| 3+ | 233 | 213 | 533 | 4.98 seconds |
| 4+ | 56 | 55 | 179 | 4.75 seconds |

The pooled median absolute pair change is similar across the three thresholds, ranging from 4.75 to 5.19 seconds. This suggests that the central pair-level result is not highly sensitive to the choice of a two-, three-, or four-race minimum in this dataset. The four-race cohort is much smaller, however, so it should not be treated as equally representative.

### Results by gender

The NRCD datasheet recommends gender-stratified analysis. Pair-level changes are therefore shown separately below; the pooled 4.98-second median is secondary and is affected by the greater number of recorded M-category comparisons.

| Gender category in source | Athlete-season groups | Distinct athletes | Pairs | Median pair absolute change | Median pair absolute percentage change |
|---|---:|---:|---:|---:|---:|
| F | 66 | 62 | 152 | 7.395 seconds | 2.1968% |
| M | 167 | 151 | 381 | 4.31 seconds | 1.5195% |

The gender-specific athlete-cluster bootstrap 95% intervals for the pair-level medians are:

| Gender category | Absolute change interval (seconds) | Absolute percentage change interval |
|---|---:|---:|
| F | 6.0836 to 9.74 | 1.8218% to 2.7605% |
| M | 3.6896 to 4.86 | 1.307% to 1.7899% |

These intervals account for repeat seasons and multiple pairs from the same athlete. They do not adjust for sample composition, race scheduling, or missing results.

The corresponding athlete-season summaries are:

| Gender category | Median within-season SD | Median CV | Median athlete-season median absolute change |
|---|---:|---:|---:|
| F | 8.1755 seconds | 2.3975% | 8.36 seconds |
| M | 4.582 seconds | 1.6516% | 4.98 seconds |

Gender-specific athlete-cluster bootstrap intervals for the pair-level medians are included in the generated JSON and Markdown summaries. These descriptive differences should not be interpreted as evidence that one group is inherently more or less consistent. The dataset does not control for differences in athlete composition, race schedules, performance levels, or completeness of recorded results.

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
2. **Within-season variability by year:** boxplots of athlete-season sample standard deviations for 2024, 2025, and 2026. The 2026 group is explicitly marked as partial.
3. **Meet-start gap and absolute change:** a scatter plot of the number of days between successive meet start dates (a proxy for race spacing) against the absolute difference in their 1500m times.

The PNG and SVG versions, along with the generated CSV tables and JSON summary, are available as the `1500m-analysis-outputs` artifact from the [successful analysis workflow](https://github.com/jmathew89/1500m-performance-variability/actions/workflows/tests.yml). Open the run and download the artifact in its Artifacts section.

## 5. Limitations

1. **Incomplete coverage.** The NRCD is centered on collegiate club running and does not include every collegiate track athlete or every race. An athlete's recorded sequence may omit competitions that occurred outside the database.
2. **Partial 2026 season.** The extracted 2026 results end on May 8. The 2026 summary is not a full-season estimate.
3. **Repeated athletes.** Some athletes appear in more than one calendar-year season. Athlete-season groups are therefore not all statistically independent.
4. **Unequal observation counts.** Athlete-seasons have different numbers of recorded races. Pair-level summaries give more weight to athlete-seasons with more races, while athlete-season-level summaries give each group equal weight.
5. **No causal interpretation.** Race times are influenced by training, tactics, competition, weather, track conditions, and other circumstances. This analysis cannot isolate fitness or explain the cause of a change.
6. **Simple trend model.** A straight line may not describe an athlete's actual progression. Training and racing patterns can be nonlinear, and the residual standard error is especially uncertain for athlete-seasons with only three races.
7. **No event-specific dates.** The source provides meet start and end dates, not the exact date of each athlete's 1500m. The date range is retained and used to bound possible intervals; the meet-start gap is only a proxy.
8. **Race spacing is observational.** The interval between recorded meets may differ from time since an athlete last raced, and the database may omit competitions. Any association with the next time change may reflect scheduling, training, competition, or other factors rather than the interval itself.
9. **Same-day meets.** If an athlete has results at separate meets on the same date, the chronological ordering uses meet ID to break the date tie. The order of those same-day results may not represent the actual sequence.

## 6. Conclusion

In the recorded NRCD sample, collegiate club runners' successive outdoor 1500m times commonly differed by several seconds. For athlete-seasons with at least three recorded races, the median absolute difference across adjacent performances was 4.98 seconds. At the athlete-season level, the median within-season standard deviation was 5.226 seconds, corresponding to a median coefficient of variation of 1.782%.

A linear adjustment produced a median fitted trend of -3.615 seconds per 30 days and a median residual standard error of 4.118 seconds. The exploratory association between race spacing and absolute change was very weak (Spearman rho = 0.0803), with an athlete-cluster bootstrap interval from -0.0076 to 0.1658. The interval includes zero, so the data do not show a clear monotonic relationship. This reinforces the importance of distinguishing season-long progression from deviations around a trend, although the simple model is not sufficient to identify underlying fitness changes.

The most defensible conclusion is limited to the available records: adjacent recorded outdoor 1500m performances in this collegiate club dataset commonly differed by several seconds. Pair-level changes differ between the two source gender categories, so the category-specific results are more informative than the pooled median. The central pair-level result changes only modestly across the tested minimum-race thresholds. A broader claim about all collegiate runners, or about physiological consistency, would require more complete race histories and additional contextual data.

## Data attribution

Karr, J., Darden, B., & Pell, N. (2026). *National Running Club Database: Public Anonymized Dataset* (Version 2.1.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17917357

This project is an independent analysis of an adapted extract and is not affiliated with or endorsed by the NRCD or its authors.
