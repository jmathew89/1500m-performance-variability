# 1500m Performance Variability

A reproducible descriptive study of how collegiate club runners' outdoor 1500m performances change between successive competitions within the same track season.

## Research report

The complete research report, including methods, results, athlete-cluster bootstrap intervals, sensitivity checks, figures, and limitations, is available in [`report/research_report.md`](report/research_report.md).

## Research question

**How much do collegiate club runners' 1500m performances change between successive competitions within an outdoor track season?**

This project studies recorded race performances. It does not treat race times as direct measurements of fitness, and it does not attempt to predict future results.

## Dataset

The project uses the National Running Club Database (NRCD) Public Anonymized Dataset, version **2.1.0**, licensed under **Creative Commons Attribution 4.0 International (CC BY 4.0)**.

- [Dataset repository](https://github.com/National-Running-Club-Database/national_running_club_database_public_dataset)
- [Version 2.1.0 Zenodo record](https://zenodo.org/records/17917357)
- [Dataset datasheet](https://github.com/National-Running-Club-Database/national_running_club_database_public_dataset/blob/v2.1.0/DATASHEET.md)
- [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/)

The preparation script downloads three source tables from the fixed v2.1.0 release commit. It filters to outdoor track, 1500m, and meet dates from August 1, 2023 through July 31, 2026.

If an athlete has more than one 1500m entry at the same meet, the script keeps the fastest entry. The research unit is one athlete's result at one meet, not each heat or event-type entry.

## Quick start

Requires Python 3.10 or newer. Preparation, analysis, and tests use only the Python standard library.

```bash
python src/prepare_data.py
python src/analyze_variability.py
python -m pip install -r requirements.txt
python src/create_figures.py
python -m unittest discover -s tests -v
```

On the first run, preparation downloads the source tables into `data/raw/nrcd_v2.1.0/`. The scripts then create:

- `data/processed/1500m_outdoor_results_2023_2026.csv`
- `outputs/data_audit.json`
- `data/processed/athlete_season_summaries.csv`
- `data/processed/successive_race_comparisons.csv`
- `outputs/analysis_summary.json`
- `outputs/analysis_summary.md`
- `outputs/figures/successive_change_distribution.png` and `.svg`
- `outputs/figures/within_season_sd_by_year.png` and `.svg`\n- `outputs/figures/race_gap_vs_absolute_change.png` and `.svg`

Use `python src/prepare_data.py --refresh` to download the pinned source files again. To rerun analysis without downloading data, run only `python src/analyze_variability.py`.

## Initial audit targets

The v2.1.0 source tables were audited before this project was started. The prepared dataset should reproduce these counts:

| Measure | Expected count |
|---|---:|
| Filtered source result rows before duplicate resolution | 3,488 |
| Unique athlete-meet performances after duplicate resolution | 3,487 |
| Distinct athletes | 1,897 |
| Athlete-season groups with 2+ races | 775 |
| Athlete-season groups with 3+ races | 233 |
| Athlete-season groups with 4+ races | 56 |

These are validation targets, not conclusions about performance variability. The preparation script checks the counts and stops if they do not match.

## Analysis design

The unit of analysis is an **athlete-season**. The primary cohort includes athlete-seasons with at least three recorded races. Cohorts with at least two and at least four races are included as sensitivity checks.

For each athlete-season, the analysis calculates:
- Number of recorded races and the season's mean 1500m time.
- Sample standard deviation and coefficient of variation.
- Median absolute change between successive race times.
- Median absolute percentage change between successive race times.
- Linear trend across race dates and residual standard error around that trend, for eligible athlete-seasons.
- 95% percentile bootstrap intervals using resampling of distinct athlete IDs, keeping all qualifying seasons for a selected athlete together.

A successive change is calculated as the later time minus the earlier time. A positive change means the later performance was slower. Percentage change is relative to the earlier time.

The analysis reports two different summaries of successive changes. Athlete-season medians give each athlete-season equal weight. Pair-level medians pool all successive comparisons, so athlete-seasons with more recorded races contribute more pairs. Both are reported rather than conflated.

Men's and women's results are summarized separately. Comparisons between groups are descriptive and must be interpreted cautiously because the available sample sizes differ. The report also discusses the trend-adjusted measure and its limitations. An exploratory Spearman rank correlation tests whether the number of days between successive races is associated with the absolute time change. Its confidence interval resamples distinct athletes as clusters; the result is not interpreted causally.

## Scope and limitations

- The NRCD is centered on U.S. collegiate club running. It is not a census of all collegiate track athletes.
- The available 1500m results in this extract are concentrated in February through May of each year. This is not a complete record of every race an athlete ran.
- The database anonymizes athletes. Its athlete IDs support repeat-result matching within the dataset, but do not identify people outside it.
- Changes in race times can reflect fitness, training phase, race tactics, competition, weather, track conditions, and other factors. This project does not separate those causes.
- The 2026 observations end in early May in the audited data, so 2026 is a partial season.
- Some athletes appear in multiple seasons. Athlete-season groups therefore are not all independent.
- Race-to-race changes are descriptive. They should not be interpreted as direct measurements of fitness or as causal effects.

## Project structure

```text
1500m-performance-variability/
├── .github/workflows/tests.yml
├── data/
│   ├── raw/
│   └── processed/
├── outputs/
├── report/
├── src/
│   ├── analyze_variability.py
│   └── prepare_data.py
├── tests/
│   ├── test_analyze_variability.py
│   └── test_prepare_data.py
├── CITATION.cff
├── DATA_SOURCE.md
├── README.md
└── requirements.txt
```

## Generated figures and analysis outputs

The automated workflow generates the three figures, processed CSV tables, and machine-readable summaries. Download them from the `1500m-analysis-outputs` artifact on the [latest successful workflow run](https://github.com/jmathew89/1500m-performance-variability/actions/runs/51723650130). The artifact is temporary and expires after the retention period shown by GitHub Actions.

## Reproducibility

The source version and commit are pinned in `src/prepare_data.py`. Source files are retained locally after downloading, and all processed tables and analysis summaries are generated from those files. No external Python packages are required.
