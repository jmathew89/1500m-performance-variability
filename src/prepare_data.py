"""Download and prepare the NRCD 1500m outdoor-track dataset.

The inputs are pinned to the NRCD v2.1.0 release commit. Only the Python
standard library is required.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "nrcd_v2.1.0"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

SOURCE_REPOSITORY = (
    "https://raw.githubusercontent.com/"
    "National-Running-Club-Database/"
    "national_running_club_database_public_dataset/"
    "d275327dba49d9f0afd5a614515b74ae949bbcd6/"
)
SOURCE_FILES = ("result.csv", "athlete.csv", "meet.csv")
SOURCE_FILE_BLOB_SHAS = {
    "result.csv": "41f5facbc8d11e91c9023497713d3a5d98115710",
    "athlete.csv": "4ee8d27d58e470b8430ccc28742426ba8393773a",
    "meet.csv": "e27035d34633c3a3624464243dc225a523cb5160",
}
SOURCE_VERSION = "2.1.0"
SOURCE_COMMIT = "d275327dba49d9f0afd5a614515b74ae949bbcd6"

START_DATE = date(2023, 8, 1)
END_DATE = date(2026, 7, 31)
OUTDOOR_TRACK_SPORT_ID = "3"
EVENT_1500M_ID = "11"

EXPECTED_COUNTS = {
    "filtered_source_rows": 3488,
    "unique_athlete_meet_results": 3487,
    "distinct_athletes": 1897,
    "athlete_seasons_2_plus": 775,
    "athlete_seasons_3_plus": 233,
    "athlete_seasons_4_plus": 56,
}

OUTPUT_COLUMNS = [
    "result_id",
    "athlete_id",
    "gender",
    "meet_id",
    "meet_start_date",
    "meet_end_date",
    "season",
    "meet_name",
    "meet_city",
    "meet_state",
    "event_type",
    "result_time",
    "time_seconds",
]


def parse_time_seconds(value: str) -> float:
    """Convert a time such as '4:13.50' or '1:02:03.20' to seconds."""
    if not value or not value.strip():
        raise ValueError("Result time is empty")

    parts = value.strip().split(":")
    try:
        numbers = [float(part) for part in parts]
    except ValueError as exc:
        raise ValueError(f"Invalid result time: {value!r}") from exc

    if any(not math.isfinite(number) or number < 0 for number in numbers):
        raise ValueError(f"Invalid result time: {value!r}")

    if len(numbers) == 2:
        minutes, seconds = numbers
        if not minutes.is_integer() or seconds >= 60:
            raise ValueError(f"Invalid result time: {value!r}")
        total = minutes * 60 + seconds
    elif len(numbers) == 3:
        hours, minutes, seconds = numbers
        if (not hours.is_integer() or not minutes.is_integer()
                or minutes >= 60 or seconds >= 60):
            raise ValueError(f"Invalid result time: {value!r}")
        total = hours * 3600 + minutes * 60 + seconds
    elif len(numbers) == 1:
        total = numbers[0]
    else:
        raise ValueError(f"Invalid result time: {value!r}")

    if not math.isfinite(total) or total <= 0:
        raise ValueError(f"Invalid result time: {value!r}")
    return total


def download_source_files(refresh: bool = False) -> None:
    """Download the exact source files, retrying transient network failures."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for filename in SOURCE_FILES:
        destination = RAW_DIR / filename
        if destination.exists() and not refresh:
            continue

        url = SOURCE_REPOSITORY + filename
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "1500m-performance-variability/1.0"},
        )
        last_error: Exception | None = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    data = response.read()
                if not data:
                    raise RuntimeError(f"Downloaded source file is empty: {filename}")
                destination.write_bytes(data)
                print(f"Downloaded {filename} ({len(data):,} bytes)")
                break
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code != 429 and exc.code < 500:
                    raise RuntimeError(
                        f"Could not download {filename} from {url}"
                    ) from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = exc

            if attempt < 3:
                time.sleep(2 ** attempt)
        else:
            raise RuntimeError(
                f"Could not download {filename} from {url} after four attempts"
            ) from last_error


def git_blob_sha1(data: bytes) -> str:
    """Return the SHA-1 used by Git for a blob's exact byte content."""
    header = b"blob " + str(len(data)).encode("ascii") + bytes([0])
    return hashlib.sha1(header + data).hexdigest()


def verify_source_files() -> None:
    """Verify cached source files against Git's immutable blob identifiers."""
    for filename, expected_sha in SOURCE_FILE_BLOB_SHAS.items():
        path = RAW_DIR / filename
        if not path.exists():
            raise FileNotFoundError(
                f"Missing pinned source file: {path}. Run the preparation download first."
            )
        actual_sha = git_blob_sha1(path.read_bytes())
        if actual_sha != expected_sha:
            raise RuntimeError(
                f"Source file integrity check failed for {filename}: "
                f"expected {expected_sha}, got {actual_sha}"
            )


def read_csv(path: Path) -> list[dict[str, str]]:
    """Read a UTF-8 CSV file into dictionaries."""
    if not path.exists():
        raise FileNotFoundError(
            f"Missing source file: {path}. Run the script without --no-download."
        )
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def build_clean_records(
    result_rows: Iterable[dict[str, str]],
    athlete_rows: Iterable[dict[str, str]],
    meet_rows: Iterable[dict[str, str]],
) -> tuple[list[dict[str, object]], dict[str, int]]:
    """Filter the source tables and keep one fastest result per athlete-meet."""
    athletes = {row["athlete_id"]: row for row in athlete_rows}
    meets = {row["meet_id"]: row for row in meet_rows}

    selected: dict[tuple[str, str], dict[str, object]] = {}
    filtered_source_rows = 0
    skipped_invalid_time = 0
    skipped_missing_join = 0
    duplicate_extra_rows = 0

    for result in result_rows:
        if result.get("running_event_id") != EVENT_1500M_ID:
            continue

        meet = meets.get(result.get("meet_id", ""))
        if not meet or meet.get("sport_id") != OUTDOOR_TRACK_SPORT_ID:
            continue

        try:
            meet_date = date.fromisoformat(meet.get("start_date", ""))
            meet_end_date = date.fromisoformat(
                meet.get("end_date") or meet_date.isoformat()
            )
        except ValueError:
            skipped_missing_join += 1
            continue
        if meet_end_date < meet_date:
            skipped_missing_join += 1
            continue

        if not START_DATE <= meet_date <= END_DATE:
            continue

        filtered_source_rows += 1
        athlete_id = result.get("athlete_id", "")
        athlete = athletes.get(athlete_id)
        if not athlete or not athlete_id:
            skipped_missing_join += 1
            continue

        try:
            seconds = parse_time_seconds(result.get("result_time", ""))
        except ValueError:
            skipped_invalid_time += 1
            continue

        record: dict[str, object] = {
            "result_id": result.get("result_id", ""),
            "athlete_id": athlete_id,
            "gender": athlete.get("gender", ""),
            "meet_id": meet.get("meet_id", ""),
            "meet_start_date": meet_date.isoformat(),
            "meet_end_date": meet_end_date.isoformat(),
            "season": meet_date.year,
            "meet_name": meet.get("meet_name", ""),
            "meet_city": meet.get("meet_city", ""),
            "meet_state": meet.get("meet_state", ""),
            "event_type": result.get("event_type", ""),
            "result_time": result.get("result_time", ""),
            "time_seconds": round(seconds, 2),
        }

        key = (athlete_id, meet.get("meet_id", ""))
        existing = selected.get(key)
        if existing is None:
            selected[key] = record
        else:
            duplicate_extra_rows += 1
            if float(record["time_seconds"]) < float(existing["time_seconds"]):
                selected[key] = record

    records = sorted(
        selected.values(),
        key=lambda row: (
            str(row["meet_start_date"]),
            str(row["athlete_id"]),
            str(row["meet_id"]),
        ),
    )
    counters = {
        "filtered_source_rows": filtered_source_rows,
        "skipped_invalid_time": skipped_invalid_time,
        "skipped_missing_join": skipped_missing_join,
        "duplicate_extra_rows": duplicate_extra_rows,
    }
    return records, counters


def count_audit_metrics(records: list[dict[str, object]]) -> dict[str, object]:
    """Calculate the counts used to validate the prepared dataset."""
    athlete_results: dict[str, int] = Counter()
    athlete_seasons: dict[tuple[str, int], int] = Counter()
    by_year: dict[int, int] = Counter()
    by_gender: dict[str, int] = Counter()

    for row in records:
        athlete_id = str(row["athlete_id"])
        season = int(row["season"])
        athlete_results[athlete_id] += 1
        athlete_seasons[(athlete_id, season)] += 1
        by_year[season] += 1
        by_gender[str(row["gender"])] += 1

    season_counts = list(athlete_seasons.values())
    return {
        "unique_athlete_meet_results": len(records),
        "distinct_athletes": len(athlete_results),
        "athletes_with_2_plus_results_overall": sum(
            n >= 2 for n in athlete_results.values()
        ),
        "athlete_seasons_2_plus": sum(n >= 2 for n in season_counts),
        "athlete_seasons_3_plus": sum(n >= 3 for n in season_counts),
        "athlete_seasons_4_plus": sum(n >= 4 for n in season_counts),
        "by_year_performances": {str(k): by_year[k] for k in sorted(by_year)},
        "by_gender_performances": dict(sorted(by_gender.items())),
    }


def write_outputs(
    records: list[dict[str, object]],
    counters: dict[str, int],
) -> dict[str, object]:
    """Write the cleaned CSV and a JSON audit file."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    processed_path = PROCESSED_DIR / "1500m_outdoor_results_2023_2026.csv"
    with processed_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(records)

    metrics = count_audit_metrics(records)
    audit = {
        "source": {
            "dataset": "National Running Club Database Public Anonymized Dataset",
            "version": SOURCE_VERSION,
            "commit": SOURCE_COMMIT,
            "license": "CC BY 4.0",
            "repository": "https://github.com/National-Running-Club-Database/national_running_club_database_public_dataset",
            "zenodo_record": "https://zenodo.org/records/17917357",
        },
        "filters": {
            "sport_id": OUTDOOR_TRACK_SPORT_ID,
            "sport": "Outdoor Track",
            "running_event_id": EVENT_1500M_ID,
            "event": "1500m",
            "start_date_inclusive": START_DATE.isoformat(),
            "end_date_inclusive": END_DATE.isoformat(),
            "season_definition": "Calendar year of meet_start_date.",
            "date_note": (
                "The source provides meet start_date and end_date, not the "
                "individual event date. Both meet dates are retained."
            ),
            "duplicate_rule": (
                "Keep the fastest 1500m result for each athlete at each meet."
            ),
        },
        "source_row_handling": counters,
        "metrics": {
            "filtered_source_rows": counters["filtered_source_rows"],
            **metrics,
        },
        "expected_metrics": EXPECTED_COUNTS,
    }

    audit_path = OUTPUT_DIR / "data_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit


def verify_expected_counts(audit: dict[str, object]) -> None:
    """Fail loudly if the pinned source does not reproduce the initial audit."""
    metrics = audit["metrics"]
    assert isinstance(metrics, dict)
    mismatches = {
        key: {"expected": expected, "actual": metrics.get(key)}
        for key, expected in EXPECTED_COUNTS.items()
        if metrics.get(key) != expected
    }
    if mismatches:
        raise RuntimeError(
            "Prepared data did not reproduce the audited counts: "
            + json.dumps(mismatches, sort_keys=True)
        )

    source_handling = audit["source_row_handling"]
    assert isinstance(source_handling, dict)
    if source_handling["skipped_invalid_time"] != 0:
        raise RuntimeError("Unexpected invalid 1500m result times were found.")
    if source_handling["skipped_missing_join"] != 0:
        raise RuntimeError("Unexpected missing athlete or meet joins were found.")


def prepare(refresh: bool = False, download: bool = True) -> dict[str, object]:
    if download:
        download_source_files(refresh=refresh)
    verify_source_files()

    result_rows = read_csv(RAW_DIR / "result.csv")
    athlete_rows = read_csv(RAW_DIR / "athlete.csv")
    meet_rows = read_csv(RAW_DIR / "meet.csv")

    records, counters = build_clean_records(result_rows, athlete_rows, meet_rows)
    audit = write_outputs(records, counters)
    verify_expected_counts(audit)
    return audit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Download the pinned source files again, replacing local copies.",
    )
    parser.add_argument(
        "--no-download",
        action="store_true",
        help="Use source files already present in data/raw/nrcd_v2.1.0/.",
    )
    args = parser.parse_args()

    audit = prepare(refresh=args.refresh, download=not args.no_download)
    metrics = audit["metrics"]
    assert isinstance(metrics, dict)
    print("Data preparation passed.")
    print(f"Filtered source rows: {metrics['filtered_source_rows']:,}")
    print(f"Unique athlete-meet results: {metrics['unique_athlete_meet_results']:,}")
    print(f"Distinct athletes: {metrics['distinct_athletes']:,}")
    print(f"Athlete-seasons with 2+ races: {metrics['athlete_seasons_2_plus']:,}")
    print(f"Athlete-seasons with 3+ races: {metrics['athlete_seasons_3_plus']:,}")
    print(f"Athlete-seasons with 4+ races: {metrics['athlete_seasons_4_plus']:,}")
    print("Wrote data/processed/1500m_outdoor_results_2023_2026.csv")
    print("Wrote outputs/data_audit.json")


if __name__ == "__main__":
    main()
