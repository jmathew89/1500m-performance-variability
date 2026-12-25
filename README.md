# 1500m Performance Variability

A small, reproducible study of how collegiate club runners' outdoor 1500m performances change between competitions within the same track season.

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

Requires Python 3.10 or newer. Data preparation and tests use only the Python standard library.

```bash
python src/prepare_data.py
python -m unittest discover -s tests -v
```

On the first run, the script downloads the source tables into `data/raw/nrcd_v2.1.0/`. It then creates:

- `data/processed/1500m_outdoor_results_2023_2026.csv`
- `outputs/data_audit.json`

Use `--refresh` to download the pinned source files again.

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

## Planned analysis

The primary analysis will summarize successive-race time changes within each athlete-season. It will report absolute changes in seconds and relative changes as percentages. Each athlete-season will contribute one summary to group-level summaries, so athletes with more races do not automatically receive more weight.

Men's and women's results will be summarized separately. Comparisons between groups will be cautious because the available sample sizes differ.

## Scope and limitations

- The NRCD is centered on U.S. collegiate club running. It is not a census of all collegiate track athletes.
- The available 1500m results in this extract are concentrated in February through May of each year. This is not a complete record of every race an athlete ran.
- The database anonymizes athletes. Its athlete IDs support repeat-result matching within the dataset, but do not identify people outside it.
- Changes in race times can reflect fitness, training phase, race tactics, competition, weather, track conditions, and other factors. This project does not separate those causes.
- The 2026 observations end in early May in the audited data, so 2026 is a partial season.

## Project structure

```text
1500m-performance-variability/
├── .github/workflows/tests.yml
├── data/
│   ├── raw/
│   └── processed/
├── outputs/
├── report/
├── src/prepare_data.py
├── tests/test_prepare_data.py
├── CITATION.cff
├── DATA_SOURCE.md
├── README.md
└── requirements.txt
```

## Reproducibility

The source version and commit are pinned in `src/prepare_data.py`. Source files are retained locally after downloading, and the processed output and audit are generated from those files. The preparation script uses no external Python packages.
