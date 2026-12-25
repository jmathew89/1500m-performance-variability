# Data source and attribution

This project uses a filtered extract of the **National Running Club Database (NRCD) Public Anonymized Dataset, version 2.1.0**.

## Required attribution

Karr, J., Darden, B., & Pell, N. (2026). *National Running Club Database: Public Anonymized Dataset* (Version 2.1.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17917357

The dataset is licensed under the **Creative Commons Attribution 4.0 International License (CC BY 4.0)**: https://creativecommons.org/licenses/by/4.0/.

## Changes made in this project

The project filters the source tables to outdoor-track 1500m results at meets whose start dates fall from August 1, 2023 through July 31, 2026. It joins athlete gender and meet metadata, converts result times to seconds, and retains only the fastest 1500m entry for an athlete at a given meet if multiple entries exist. Both meet start and end dates are retained because the source does not provide the individual event date for each 1500m result. The cleaned file is an adapted extract, not the full NRCD dataset.

## Pinned source

- Release: `v2.1.0`
- Repository: https://github.com/National-Running-Club-Database/national_running_club_database_public_dataset
- Commit: `d275327dba49d9f0afd5a614515b74ae949bbcd6`
- Source files: `result.csv`, `athlete.csv`, and `meet.csv`
- Season label: calendar year of meet start date. All selected result dates fall February through May, so this label does not split the observed annual outdoor season across the August 1 to July 31 boundary.
- Dataset record: https://zenodo.org/records/17917357

The source files are downloaded from raw GitHub URLs that include the pinned commit hash. The downloaded or cached bytes are also checked against the exact Git blob SHA-1 values for `result.csv`, `athlete.csv`, and `meet.csv`. This detects truncated, corrupted, or mismatched files and prevents the input data from silently changing if the source repository's default branch is updated later.

## Attribution note

The NRCD authors created and maintain the source dataset. This project is an independent analysis and is not affiliated with or endorsed by the NRCD or its authors.
