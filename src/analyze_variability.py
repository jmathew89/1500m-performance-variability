"""Summarize within-season 1500m performance variability."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = PROJECT_ROOT / "data" / "processed" / "1500m_outdoor_results_2023_2026.csv"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

PRIMARY_MIN_RACES = 3
SENSITIVITY_THRESHOLDS = (2, 3, 4)


def read_processed_results(path: Path = INPUT_PATH) -> list[dict[str, Any]]:
    """Read prepared records and validate the fields needed for analysis."""
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path}. Run python src/prepare_data.py first."
        )

    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for line_number, row in enumerate(csv.DictReader(handle), start=2):
            try:
                meet_start_date = date.fromisoformat(row["meet_start_date"])
                meet_end_date = date.fromisoformat(row["meet_end_date"])
                time_seconds = float(row["time_seconds"])
                season = int(row["season"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid prepared record on CSV line {line_number}"
                ) from exc
            if not math.isfinite(time_seconds) or time_seconds <= 0:
                raise ValueError(
                    f"Invalid time_seconds on CSV line {line_number}"
                )
            if meet_end_date < meet_start_date:
                raise ValueError(
                    f"Meet end date precedes start date on CSV line {line_number}"
                )
            if season != meet_start_date.year:
                raise ValueError(
                    f"Season does not match meet_start_date on CSV line {line_number}"
                )
            if not row.get("athlete_id") or not row.get("meet_id"):
                raise ValueError(
                    f"Missing athlete_id or meet_id on CSV line {line_number}"
                )
            records.append({
                **row,
                "meet_start_date": meet_start_date,
                "meet_end_date": meet_end_date,
                "time_seconds": time_seconds,
                "season": season,
            })
    return records


def group_athlete_seasons(
    records: list[dict[str, Any]],
) -> dict[tuple[str, int], list[dict[str, Any]]]:
    """Group records by anonymized athlete ID and calendar-year season."""
    groups: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    seen_meets: set[tuple[str, int, str]] = set()
    for row in records:
        athlete_id = str(row["athlete_id"])
        season = int(row["season"])
        meet_id = str(row["meet_id"])
        key = (athlete_id, season)
        unique_key = (athlete_id, season, meet_id)
        if unique_key in seen_meets:
            raise ValueError(
                f"Duplicate athlete-meet record found: {athlete_id}, {meet_id}"
            )
        seen_meets.add(unique_key)
        groups[key].append(row)

    for rows in groups.values():
        rows.sort(key=lambda row: (row["meet_start_date"], str(row["meet_id"])))
    return dict(groups)


def summarize_athlete_season(
    athlete_id: str,
    season: int,
    rows: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Return one athlete-season summary and its successive-race comparisons."""
    ordered = sorted(
        rows, key=lambda row: (row["meet_start_date"], str(row["meet_id"]))
    )
    times = [float(row["time_seconds"]) for row in ordered]
    mean_time = statistics.mean(times)
    sd_time = statistics.stdev(times) if len(times) >= 2 else 0.0
    cv_percent = sd_time / mean_time * 100 if mean_time else 0.0

    # Linear fit against elapsed days separates steady progression from scatter.
    trend_slope: float | str = ""
    trend_residual_se: float | str = ""
    if len(ordered) >= 3:
        days = [(row["meet_start_date"] - ordered[0]["meet_start_date"]).days for row in ordered]
        mean_days = statistics.mean(days)
        denominator = sum((day - mean_days) ** 2 for day in days)
        if denominator > 0:
            slope = sum((day - mean_days) * (value - mean_time)
                        for day, value in zip(days, times)) / denominator
            intercept = mean_time - slope * mean_days
            residuals = [value - (intercept + slope * day)
                         for day, value in zip(days, times)]
            trend_slope = round(slope * 30, 3)
            trend_residual_se = round(
                math.sqrt(sum(value ** 2 for value in residuals) / (len(times) - 2)), 3
            )

    pairs: list[dict[str, Any]] = []
    for previous, current in zip(ordered, ordered[1:]):
        previous_time = float(previous["time_seconds"])
        current_time = float(current["time_seconds"])
        change = current_time - previous_time
        percent_change = change / previous_time * 100
        pairs.append({
            "athlete_id": athlete_id,
            "season": season,
            "gender": str(ordered[0].get("gender", "")),
            "previous_meet_start_date": previous["meet_start_date"].isoformat(),
            "previous_meet_end_date": previous["meet_end_date"].isoformat(),
            "previous_meet_id": previous["meet_id"],
            "previous_meet_name": previous.get("meet_name", ""),
            "previous_time_seconds": round(previous_time, 2),
            "current_meet_start_date": current["meet_start_date"].isoformat(),
            "current_meet_end_date": current["meet_end_date"].isoformat(),
            "days_between_meet_starts": (
                current["meet_start_date"] - previous["meet_start_date"]
            ).days,
            "minimum_possible_race_gap_days": (
                current["meet_start_date"] - previous["meet_end_date"]
            ).days,
            "maximum_possible_race_gap_days": (
                current["meet_end_date"] - previous["meet_start_date"]
            ).days,
            "current_meet_id": current["meet_id"],
            "current_meet_name": current.get("meet_name", ""),
            "current_time_seconds": round(current_time, 2),
            "change_seconds": round(change, 2),
            "absolute_change_seconds": round(abs(change), 2),
            "change_percent": round(percent_change, 4),
            "absolute_change_percent": round(abs(percent_change), 4),
        })

    abs_changes = [float(pair["absolute_change_seconds"]) for pair in pairs]
    abs_percent_changes = [
        float(pair["absolute_change_percent"]) for pair in pairs
    ]
    summary = {
        "athlete_id": athlete_id,
        "season": season,
        "gender": str(ordered[0].get("gender", "")),
        "race_count": len(ordered),
        "first_meet_start_date": ordered[0]["meet_start_date"].isoformat(),
        "last_meet_start_date": ordered[-1]["meet_start_date"].isoformat(),
        "mean_time_seconds": round(mean_time, 3),
        "sample_sd_seconds": round(sd_time, 3),
        "coefficient_of_variation_percent": round(cv_percent, 4),
        "linear_trend_seconds_per_30_days": trend_slope,
        "trend_residual_standard_error_seconds": trend_residual_se,
        "median_absolute_successive_change_seconds": (
            round(statistics.median(abs_changes), 3) if abs_changes else ""
        ),
        "median_absolute_successive_change_percent": (
            round(statistics.median(abs_percent_changes), 4)
            if abs_percent_changes else ""
        ),
        "successive_pair_count": len(pairs),
    }
    return summary, pairs



def average_ranks(values: list[float]) -> list[float]:
    """Return one-based average ranks, assigning mean ranks to ties."""
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start + 1
        while end < len(order) and values[order[end]] == values[order[start]]:
            end += 1
        average_rank = ((start + 1) + end) / 2
        for position in range(start, end):
            ranks[order[position]] = average_rank
        start = end
    return ranks


def spearman_correlation(x_values: list[float], y_values: list[float]) -> float | None:
    """Calculate Spearman's rank correlation, including average ranks for ties."""
    if len(x_values) != len(y_values) or len(x_values) < 2:
        return None
    x_ranks = average_ranks(x_values)
    y_ranks = average_ranks(y_values)
    x_mean = statistics.mean(x_ranks)
    y_mean = statistics.mean(y_ranks)
    numerator = sum((x - x_mean) * (y - y_mean)
                    for x, y in zip(x_ranks, y_ranks))
    x_ss = sum((x - x_mean) ** 2 for x in x_ranks)
    y_ss = sum((y - y_mean) ** 2 for y in y_ranks)
    denominator = math.sqrt(x_ss * y_ss)
    return numerator / denominator if denominator else None


def race_spacing_analysis(
    pairs: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
    repetitions: int = 2000,
    seed: int = 20261225,
) -> dict[str, Any]:
    """Explore association using meet-start gaps and check meet-date ranges."""
    if repetitions < 100:
        raise ValueError("Use at least 100 bootstrap repetitions.")

    eligible_keys = {
        (str(row["athlete_id"]), int(row["season"]))
        for row in summaries if row["race_count"] >= PRIMARY_MIN_RACES
    }
    primary_pairs = [
        pair for pair in pairs
        if (str(pair["athlete_id"]), int(pair["season"])) in eligible_keys
    ]
    if len(primary_pairs) < 2:
        return {
            "pair_count": len(primary_pairs),
            "spearman_rho_meet_start_gap": None,
            "bootstrap_95_percent_interval": None,
        }

    gaps = [float(pair["days_between_meet_starts"]) for pair in primary_pairs]
    absolute_changes = [
        float(pair["absolute_change_seconds"]) for pair in primary_pairs
    ]
    rho = spearman_correlation(gaps, absolute_changes)

    end_gaps = [
        (date.fromisoformat(pair["current_meet_end_date"])
         - date.fromisoformat(pair["previous_meet_end_date"])).days
        for pair in primary_pairs
    ]
    midpoint_gaps = [
        (
            (date.fromisoformat(pair["current_meet_start_date"]).toordinal()
             + date.fromisoformat(pair["current_meet_end_date"]).toordinal()) / 2
            - (date.fromisoformat(pair["previous_meet_start_date"]).toordinal()
               + date.fromisoformat(pair["previous_meet_end_date"]).toordinal()) / 2
        )
        for pair in primary_pairs
    ]
    minimum_gaps = [
        float(pair["minimum_possible_race_gap_days"]) for pair in primary_pairs
    ]
    maximum_gaps = [
        float(pair["maximum_possible_race_gap_days"]) for pair in primary_pairs
    ]

    by_athlete: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for pair in primary_pairs:
        by_athlete[str(pair["athlete_id"])].append(pair)
    athlete_ids = sorted(by_athlete)
    rng = random.Random(seed)
    bootstrap_estimates: list[float] = []
    for _ in range(repetitions):
        sampled_ids = [rng.choice(athlete_ids) for _ in athlete_ids]
        sampled_pairs = [
            pair for athlete_id in sampled_ids for pair in by_athlete[athlete_id]
        ]
        estimate = spearman_correlation(
            [float(pair["days_between_meet_starts"]) for pair in sampled_pairs],
            [float(pair["absolute_change_seconds"]) for pair in sampled_pairs],
        )
        if estimate is not None:
            bootstrap_estimates.append(estimate)

    interval = None
    if bootstrap_estimates:
        interval = {
            "lower_95_percent": round(percentile(bootstrap_estimates, 0.025), 4),
            "upper_95_percent": round(percentile(bootstrap_estimates, 0.975), 4),
            "valid_resamples": len(bootstrap_estimates),
        }

    over_20_pairs = [
        pair for pair in primary_pairs
        if float(pair["absolute_change_seconds"]) > 20
    ]
    filtered_pairs = [
        pair for pair in primary_pairs
        if float(pair["absolute_change_seconds"]) <= 20
    ]
    filtered_rho = spearman_correlation(
        [float(pair["days_between_meet_starts"]) for pair in filtered_pairs],
        [float(pair["absolute_change_seconds"]) for pair in filtered_pairs],
    )
    winsor_limit = percentile(absolute_changes, 0.95)
    winsorized_rho = spearman_correlation(
        gaps,
        [min(change, winsor_limit) for change in absolute_changes],
    )
    multi_day_endpoints = sum(
        pair["previous_meet_start_date"] != pair["previous_meet_end_date"]
        or pair["current_meet_start_date"] != pair["current_meet_end_date"]
        for pair in primary_pairs
    )

    return {
        "cohort": "athlete-seasons with at least three recorded races",
        "pair_count": len(primary_pairs),
        "distinct_athletes": len(athlete_ids),
        "median_meet_start_gap_days": round(statistics.median(gaps), 3),
        "minimum_meet_start_gap_days": min(gaps),
        "maximum_meet_start_gap_days": max(gaps),
        "median_minimum_possible_race_gap_days": round(
            statistics.median(minimum_gaps), 3
        ),
        "median_maximum_possible_race_gap_days": round(
            statistics.median(maximum_gaps), 3
        ),
        "minimum_possible_race_gap_days": min(minimum_gaps),
        "maximum_possible_race_gap_days": max(maximum_gaps),
        "pairs_with_nonpositive_minimum_possible_gap": sum(
            gap <= 0 for gap in minimum_gaps
        ),
        "pairs_with_multiday_meet_endpoint": multi_day_endpoints,
        "spearman_rho_meet_start_gap": (
            round(rho, 4) if rho is not None else None
        ),
        "date_proxy_sensitivity": {
            "meet_end_date_rho": round(
                spearman_correlation(end_gaps, absolute_changes), 4
            ),
            "meet_span_midpoint_rho": round(
                spearman_correlation(midpoint_gaps, absolute_changes), 4
            ),
        },
        "outlier_sensitivity": {
            "mean_absolute_change_seconds": round(
                statistics.mean(absolute_changes), 4
            ),
            "median_absolute_change_seconds": round(
                statistics.median(absolute_changes), 4
            ),
            "first_quartile_absolute_change_seconds": round(
                percentile(absolute_changes, 0.25), 4
            ),
            "third_quartile_absolute_change_seconds": round(
                percentile(absolute_changes, 0.75), 4
            ),
            "ninety_fifth_percentile_absolute_change_seconds": round(
                winsor_limit, 4
            ),
            "maximum_absolute_change_seconds": round(max(absolute_changes), 4),
            "pairs_over_10_seconds": sum(value > 10 for value in absolute_changes),
            "pairs_over_15_seconds": sum(value > 15 for value in absolute_changes),
            "pairs_over_20_seconds": len(over_20_pairs),
            "pairs_over_30_seconds": sum(value > 30 for value in absolute_changes),
            "median_after_excluding_over_20_seconds": round(
                statistics.median([
                    float(pair["absolute_change_seconds"])
                    for pair in filtered_pairs
                ]), 4
            ),
            "spearman_rho_after_excluding_over_20_seconds": (
                round(filtered_rho, 4) if filtered_rho is not None else None
            ),
            "spearman_rho_after_winsorizing_at_p95": (
                round(winsorized_rho, 4) if winsorized_rho is not None else None
            ),
        },
        "bootstrap_95_percent_interval": interval,
        "bootstrap_method": (
            f"{repetitions:,} percentile resamples of distinct athlete IDs; "
            "all eligible pairs for each sampled athlete are retained together."
        ),
    }


def percentile(values: list[float], probability: float) -> float:
    """Calculate a linearly interpolated percentile (Hyndman-Fan type 7)."""
    if not values:
        raise ValueError("Cannot calculate a percentile from an empty sample.")
    if not 0 <= probability <= 1:
        raise ValueError("Percentile probability must be between 0 and 1.")
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def median_or_none(values: list[float]) -> float | None:
    return round(statistics.median(values), 4) if values else None


def describe_cohort(
    summaries: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
    minimum_races: int,
) -> dict[str, Any]:
    """Summarize an athlete-season cohort, weighting each group equally."""
    cohort = [row for row in summaries if row["race_count"] >= minimum_races]
    cohort_keys = {(row["athlete_id"], row["season"]) for row in cohort}
    cohort_pairs = [
        pair for pair in pairs
        if (pair["athlete_id"], pair["season"]) in cohort_keys
    ]
    genders: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seasons: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in cohort:
        genders[row["gender"] or "Unknown"].append(row)
        seasons[str(row["season"])].append(row)

    def group_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "athlete_season_groups": len(rows),
            "distinct_athletes": len({row["athlete_id"] for row in rows}),
            "performances": sum(int(row["race_count"]) for row in rows),
            "successive_pairs": sum(int(row["successive_pair_count"]) for row in rows),
            "median_races_per_athlete_season": median_or_none(
                [float(row["race_count"]) for row in rows]
            ),
            "median_within_season_sd_seconds": median_or_none(
                [float(row["sample_sd_seconds"]) for row in rows]
            ),
            "median_within_season_cv_percent": median_or_none(
                [float(row["coefficient_of_variation_percent"]) for row in rows]
            ),
            "median_linear_trend_seconds_per_30_days": median_or_none(
                [float(row["linear_trend_seconds_per_30_days"]) for row in rows
                 if row["linear_trend_seconds_per_30_days"] != ""]
            ),
            "median_trend_residual_standard_error_seconds": median_or_none(
                [float(row["trend_residual_standard_error_seconds"]) for row in rows
                 if row["trend_residual_standard_error_seconds"] != ""]
            ),
            "median_athlete_season_absolute_change_seconds": median_or_none(
                [float(row["median_absolute_successive_change_seconds"])
                 for row in rows]
            ),
            "median_athlete_season_absolute_change_percent": median_or_none(
                [float(row["median_absolute_successive_change_percent"])
                 for row in rows]
            ),
        }

    result = group_summary(cohort)
    result["minimum_races"] = minimum_races
    result["pair_level_median_absolute_change_seconds"] = median_or_none(
        [float(pair["absolute_change_seconds"]) for pair in cohort_pairs]
    )
    result["pair_level_median_absolute_change_percent"] = median_or_none(
        [float(pair["absolute_change_percent"]) for pair in cohort_pairs]
    )
    result["pair_level_median_signed_change_seconds"] = median_or_none(
        [float(pair["change_seconds"]) for pair in cohort_pairs]
    )
    result["by_gender"] = {
        gender: group_summary(rows) for gender, rows in sorted(genders.items())
    }
    result["by_gender_pair_changes"] = {}
    for gender, rows in sorted(genders.items()):
        keys = {(str(row["athlete_id"]), int(row["season"])) for row in rows}
        gender_pairs = [
            pair for pair in cohort_pairs
            if (str(pair["athlete_id"]), int(pair["season"])) in keys
        ]
        absolute_changes = [
            float(pair["absolute_change_seconds"]) for pair in gender_pairs
        ]
        percentage_changes = [
            float(pair["absolute_change_percent"]) for pair in gender_pairs
        ]
        result["by_gender_pair_changes"][gender] = {
            "athlete_season_groups": len(rows),
            "distinct_athletes": len({row["athlete_id"] for row in rows}),
            "successive_pairs": len(gender_pairs),
            "median_absolute_change_seconds": median_or_none(absolute_changes),
            "median_absolute_change_percent": median_or_none(percentage_changes),
            "first_quartile_absolute_change_seconds": (
                round(percentile(absolute_changes, 0.25), 4)
                if absolute_changes else None
            ),
            "third_quartile_absolute_change_seconds": (
                round(percentile(absolute_changes, 0.75), 4)
                if absolute_changes else None
            ),
        }
    result["by_season"] = {
        season: group_summary(rows) for season, rows in sorted(seasons.items())
    }
    return result


def bootstrap_confidence_intervals(
    summaries: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
    repetitions: int = 2000,
    seed: int = 20261224,
) -> dict[str, dict[str, float]]:
    """Cluster-bootstrap primary-cohort medians by distinct athlete ID.

    All athlete-seasons belonging to a sampled athlete travel together.
    Percentile intervals describe resampling uncertainty within this dataset;
    they do not correct for incomplete or non-random database coverage.
    """
    if repetitions < 100:
        raise ValueError("Use at least 100 bootstrap repetitions.")

    eligible = [row for row in summaries if row["race_count"] >= PRIMARY_MIN_RACES]
    by_athlete: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in eligible:
        by_athlete[str(row["athlete_id"])].append(row)
    athlete_ids = sorted(by_athlete)
    if len(athlete_ids) < 2:
        return {}

    eligible_keys = {
        (str(row["athlete_id"]), int(row["season"])) for row in eligible
    }
    pair_by_athlete: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for pair in pairs:
        key = (str(pair["athlete_id"]), int(pair["season"]))
        if key in eligible_keys:
            pair_by_athlete[str(pair["athlete_id"])].append(pair)

    rng = random.Random(seed)
    samples: dict[str, list[float]] = {
        "median_within_season_sd_seconds": [],
        "median_within_season_cv_percent": [],
        "median_athlete_season_absolute_change_seconds": [],
        "pair_level_median_absolute_change_seconds": [],
    }

    for _ in range(repetitions):
        sampled_ids = [rng.choice(athlete_ids) for _ in athlete_ids]
        sampled_summaries = [
            row for athlete_id in sampled_ids for row in by_athlete[athlete_id]
        ]
        sampled_pairs = [
            pair for athlete_id in sampled_ids for pair in pair_by_athlete[athlete_id]
        ]
        values = {
            "median_within_season_sd_seconds": [
                float(row["sample_sd_seconds"]) for row in sampled_summaries
            ],
            "median_within_season_cv_percent": [
                float(row["coefficient_of_variation_percent"])
                for row in sampled_summaries
            ],
            "median_athlete_season_absolute_change_seconds": [
                float(row["median_absolute_successive_change_seconds"])
                for row in sampled_summaries
                if row["median_absolute_successive_change_seconds"] != ""
            ],
            "pair_level_median_absolute_change_seconds": [
                float(pair["absolute_change_seconds"]) for pair in sampled_pairs
            ],
        }
        for name, observations in values.items():
            if observations:
                samples[name].append(statistics.median(observations))

    intervals: dict[str, dict[str, float]] = {}
    for name, observations in samples.items():
        ordered = sorted(observations)
        if ordered:
            intervals[name] = {
                "lower_95_percent": round(percentile(ordered, 0.025), 4),
                "upper_95_percent": round(percentile(ordered, 0.975), 4),
            }
    return intervals


def bootstrap_gender_pair_intervals(
    summaries: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
    repetitions: int = 2000,
    seed: int = 20261226,
) -> dict[str, dict[str, dict[str, float]]]:
    """Bootstrap gender-specific pair medians by distinct athlete ID."""
    if repetitions < 100:
        raise ValueError("Use at least 100 bootstrap repetitions.")

    eligible = [
        row for row in summaries
        if row["race_count"] >= PRIMARY_MIN_RACES
    ]
    by_gender_athlete: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for row in eligible:
        by_gender_athlete[str(row.get("gender") or "Unknown")][
            str(row["athlete_id"])
        ].append(row)

    eligible_keys = {
        (str(row["athlete_id"]), int(row["season"])) for row in eligible
    }
    pairs_by_gender_athlete: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for pair in pairs:
        key = (str(pair["athlete_id"]), int(pair["season"]))
        if key not in eligible_keys:
            continue
        pairs_by_gender_athlete[str(pair.get("gender") or "Unknown")][
            str(pair["athlete_id"])
        ].append(pair)

    result: dict[str, dict[str, dict[str, float]]] = {}
    for gender_index, gender in enumerate(sorted(by_gender_athlete)):
        by_athlete = by_gender_athlete[gender]
        athlete_ids = sorted(by_athlete)
        if len(athlete_ids) < 2:
            continue
        rng = random.Random(seed + gender_index)
        samples_seconds: list[float] = []
        samples_percent: list[float] = []
        for _ in range(repetitions):
            sampled_ids = [rng.choice(athlete_ids) for _ in athlete_ids]
            sampled_pairs = [
                pair
                for athlete_id in sampled_ids
                for pair in pairs_by_gender_athlete[gender][athlete_id]
            ]
            if not sampled_pairs:
                continue
            samples_seconds.append(statistics.median(
                float(pair["absolute_change_seconds"])
                for pair in sampled_pairs
            ))
            samples_percent.append(statistics.median(
                float(pair["absolute_change_percent"])
                for pair in sampled_pairs
            ))

        if samples_seconds and samples_percent:
            result[gender] = {
                "median_absolute_change_seconds": {
                    "lower_95_percent": round(percentile(samples_seconds, 0.025), 4),
                    "upper_95_percent": round(percentile(samples_seconds, 0.975), 4),
                },
                "median_absolute_change_percent": {
                    "lower_95_percent": round(percentile(samples_percent, 0.025), 4),
                    "upper_95_percent": round(percentile(samples_percent, 0.975), 4),
                },
            }
    return result



def analyze_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute athlete-season summaries, pair comparisons, and cohort metrics."""
    groups = group_athlete_seasons(records)
    summaries: list[dict[str, Any]] = []
    all_pairs: list[dict[str, Any]] = []
    for (athlete_id, season), rows in sorted(groups.items()):
        summary, pairs = summarize_athlete_season(athlete_id, season, rows)
        summaries.append(summary)
        all_pairs.extend(pairs)

    cohorts = {
        f"{threshold}_plus_races": describe_cohort(
            summaries, all_pairs, threshold
        )
        for threshold in SENSITIVITY_THRESHOLDS
    }
    bootstrap_intervals = bootstrap_confidence_intervals(summaries, all_pairs)
    gender_bootstrap_intervals = bootstrap_gender_pair_intervals(
        summaries, all_pairs
    )
    spacing = race_spacing_analysis(all_pairs, summaries)
    return {
        "research_question": (
            "How much do collegiate club runners' 1500m performances change "
            "between successive competitions within an outdoor track season?"
        ),
        "primary_cohort": "3_plus_races",
        "unit_of_analysis": "athlete-season",
        "season_definition": "Calendar year of meet_start_date.",
        "date_definition": (
            "The source provides meet start and end dates, not event-specific "
            "race dates. Meet start dates are used for ordering and spacing; "
            "the possible race-day gap is bounded by the two meet date ranges."
        ),
        "successive_change_definition": (
            "Current race time minus previous race time, in chronological order. "
            "Positive values mean the later time was slower."
        ),
        "relative_change_definition": (
            "Successive time change divided by the previous race time, multiplied "
            "by 100. Absolute relative changes are used for variability summaries."
        ),
        "athlete_season_groups_with_2_plus_races": sum(
            row["race_count"] >= 2 for row in summaries
        ),
        "all_athlete_season_groups": len(summaries),
        "cohorts": cohorts,
        "primary_cohort_bootstrap_95_percent_intervals": bootstrap_intervals,
        "primary_gender_pair_bootstrap_95_percent_intervals": (
            gender_bootstrap_intervals
        ),
        "race_spacing_analysis": spacing,
        "bootstrap_method": (
            "2,000 percentile bootstrap resamples of distinct athlete IDs; all "
            "athlete-seasons for a sampled athlete are retained together."
        ),
    }, summaries, all_pairs


def write_analysis_outputs(
    result: dict[str, Any],
    summaries: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
) -> None:
    """Write machine-readable analysis tables and a concise Markdown summary."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary_path = PROCESSED_DIR / "athlete_season_summaries.csv"
    if summaries:
        with summary_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(summaries[0]))
            writer.writeheader()
            writer.writerows(summaries)

    pair_path = PROCESSED_DIR / "successive_race_comparisons.csv"
    pair_fields = list(pairs[0]) if pairs else [
        "athlete_id", "season", "gender", "previous_meet_start_date",
        "previous_meet_end_date", "previous_meet_id", "previous_meet_name",
        "previous_time_seconds", "current_meet_start_date", "current_meet_end_date",
        "current_meet_id", "current_meet_name", "current_time_seconds",
        "days_between_meet_starts", "minimum_possible_race_gap_days",
        "maximum_possible_race_gap_days", "change_seconds", "absolute_change_seconds",
        "change_percent", "absolute_change_percent",
    ]
    with pair_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=pair_fields)
        writer.writeheader()
        writer.writerows(pairs)

    json_path = OUTPUT_DIR / "analysis_summary.json"
    json_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    primary = result["cohorts"]["3_plus_races"]
    lines = [
        "# 1500m performance variability: analysis results",
        "",
        "## Primary cohort: athlete-seasons with at least three races",
        "",
        f"- Athlete-season groups: {primary['athlete_season_groups']:,}",
        f"- Distinct athletes: {primary['distinct_athletes']:,}",
        f"- Performances: {primary['performances']:,}",
        f"- Successive-race comparisons: {primary['successive_pairs']:,}",
        f"- Median within-season sample SD: "
        f"{primary['median_within_season_sd_seconds']} seconds",
        f"- Median within-season coefficient of variation: "
        f"{primary['median_within_season_cv_percent']}%",
        f"- Median linear trend: {primary['median_linear_trend_seconds_per_30_days']} seconds per 30 days",
        f"- Median trend residual standard error: {primary['median_trend_residual_standard_error_seconds']} seconds",
        f"- Median athlete-season median absolute successive change: "
        f"{primary['median_athlete_season_absolute_change_seconds']} seconds",
        f"- Median absolute change across all successive pairs: "
        f"{primary['pair_level_median_absolute_change_seconds']} seconds",
        f"- Median absolute successive percentage change across all pairs: "
        f"{primary['pair_level_median_absolute_change_percent']}%",
        "",
        "## Athlete-cluster bootstrap intervals",
        "",
        "Percentile 95% intervals from 2,000 resamples of distinct athlete IDs. "
        "All seasons for a sampled athlete are kept together.",
        "",
        "| Estimate | 95% bootstrap interval |",
        "|---|---:|",
    ]
    interval_labels = {
        "median_within_season_sd_seconds": "Median within-season SD (seconds)",
        "median_within_season_cv_percent": "Median within-season CV (%)",
        "median_athlete_season_absolute_change_seconds": "Median athlete-season absolute change (seconds)",
        "pair_level_median_absolute_change_seconds": "Median pair absolute change (seconds)",
    }
    for key, label in interval_labels.items():
        interval = result["primary_cohort_bootstrap_95_percent_intervals"].get(key)
        if interval:
            lines.append(
                f"| {label} | {interval['lower_95_percent']} to "
                f"{interval['upper_95_percent']} |"
            )
    spacing = result["race_spacing_analysis"]
    lines.extend([
        "",
        "## Race spacing and absolute performance change",
        "",
        f"- Eligible successive-race pairs: {spacing['pair_count']:,}",
        f"- Distinct athletes: {spacing['distinct_athletes']:,}",
        f"- Median meet-start gap: {spacing['median_meet_start_gap_days']} days",
        f"- Spearman correlation using meet start dates: {spacing['spearman_rho_meet_start_gap']}",
        f"- Athlete-cluster bootstrap 95% interval: "
        f"{spacing['bootstrap_95_percent_interval']['lower_95_percent']} to "
        f"{spacing['bootstrap_95_percent_interval']['upper_95_percent']}",
        f"- Correlation using meet end dates: {spacing['date_proxy_sensitivity']['meet_end_date_rho']}",
        f"- Correlation using meet-span midpoints: {spacing['date_proxy_sensitivity']['meet_span_midpoint_rho']}",
        f"- Median possible race-gap range: {spacing['median_minimum_possible_race_gap_days']} to {spacing['median_maximum_possible_race_gap_days']} days",
        f"- Pairs with nonpositive minimum possible gap: {spacing['pairs_with_nonpositive_minimum_possible_gap']}",
        f"- Pairs with a multi-day meet at either endpoint: {spacing['pairs_with_multiday_meet_endpoint']}",
        "",
        "The source does not provide individual event dates, so meet-start spacing is a proxy. This exploratory association does not show that race spacing causes a performance change.",
        "",
        "## Outlier sensitivity",
        "",
        f"- Mean and median absolute change: {spacing['outlier_sensitivity']['mean_absolute_change_seconds']} and {spacing['outlier_sensitivity']['median_absolute_change_seconds']} seconds",
        f"- Interquartile range: {spacing['outlier_sensitivity']['first_quartile_absolute_change_seconds']} to {spacing['outlier_sensitivity']['third_quartile_absolute_change_seconds']} seconds",
        f"- 95th percentile and maximum: {spacing['outlier_sensitivity']['ninety_fifth_percentile_absolute_change_seconds']} and {spacing['outlier_sensitivity']['maximum_absolute_change_seconds']} seconds",
        f"- Pairs above 10, 15, 20, and 30 seconds: {spacing['outlier_sensitivity']['pairs_over_10_seconds']}, {spacing['outlier_sensitivity']['pairs_over_15_seconds']}, {spacing['outlier_sensitivity']['pairs_over_20_seconds']}, and {spacing['outlier_sensitivity']['pairs_over_30_seconds']}",
        f"- Median after excluding changes over 20 seconds: {spacing['outlier_sensitivity']['median_after_excluding_over_20_seconds']} seconds",
        f"- Spearman correlation after excluding those pairs: {spacing['outlier_sensitivity']['spearman_rho_after_excluding_over_20_seconds']}",
        f"- Spearman correlation after winsorizing at the 95th percentile: {spacing['outlier_sensitivity']['spearman_rho_after_winsorizing_at_p95']}",
    ])
    lines.extend([
        "",
        "## Pair-level changes by gender",
        "",
        "| Gender category | Athlete-season groups | Distinct athletes | Pairs | Median absolute change (seconds) | Median absolute change (%) |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for gender, stats in primary["by_gender_pair_changes"].items():
        lines.append(
            f"| {gender} | {stats['athlete_season_groups']} | "
            f"{stats['distinct_athletes']} | {stats['successive_pairs']} | "
            f"{stats['median_absolute_change_seconds']} | "
            f"{stats['median_absolute_change_percent']} |"
        )
    gender_intervals = result["primary_gender_pair_bootstrap_95_percent_intervals"]
    lines.extend([
        "",
        "## Gender-specific athlete-cluster bootstrap intervals",
        "",
        "| Gender category | Median absolute change 95% interval (seconds) | Median absolute change 95% interval (%) |",
        "|---|---:|---:|",
    ])
    for gender, intervals in gender_intervals.items():
        seconds = intervals["median_absolute_change_seconds"]
        percent = intervals["median_absolute_change_percent"]
        lines.append(
            f"| {gender} | {seconds['lower_95_percent']} to "
            f"{seconds['upper_95_percent']} | "
            f"{percent['lower_95_percent']} to {percent['upper_95_percent']} |"
        )
    lines.extend([
        "",
        "Bootstrap resampling is clustered by athlete ID within each source gender category.",
    ])
    lines.extend([
        "",
        "## Cohort sensitivity checks",
        "",
        "| Minimum races | Athlete-season groups | Distinct athletes | Successive pairs | "
        "Median absolute pair change (seconds) |",
        "|---:|---:|---:|---:|---:|",
    ])
    for threshold in SENSITIVITY_THRESHOLDS:
        cohort = result["cohorts"][f"{threshold}_plus_races"]
        lines.append(
            f"| {threshold}+ | {cohort['athlete_season_groups']} | "
            f"{cohort['distinct_athletes']} | {cohort['successive_pairs']} | "
            f"{cohort['pair_level_median_absolute_change_seconds']} |"
        )
    lines.extend([
        "",
        "## Results by gender",
        "",
        "| Gender | Athlete-season groups | Distinct athletes | Median within-season SD (seconds) | Median within-season CV (%) | Median athlete-season absolute change (seconds) |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for gender, stats in primary["by_gender"].items():
        lines.append(
            f"| {gender} | {stats['athlete_season_groups']} | "
            f"{stats['distinct_athletes']} | "
            f"{stats['median_within_season_sd_seconds']} | "
            f"{stats['median_within_season_cv_percent']} | "
            f"{stats['median_athlete_season_absolute_change_seconds']} |"
        )
    lines.extend([
        "",
        "## Results by season",
        "",
        "| Season | Athlete-season groups | Distinct athletes | Performances | Median within-season SD (seconds) | Median within-season CV (%) | Median athlete-season absolute change (seconds) |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for season, stats in primary["by_season"].items():
        lines.append(
            f"| {season} | {stats['athlete_season_groups']} | "
            f"{stats['distinct_athletes']} | {stats['performances']} | "
            f"{stats['median_within_season_sd_seconds']} | "
            f"{stats['median_within_season_cv_percent']} | "
            f"{stats['median_athlete_season_absolute_change_seconds']} |"
        )
    lines.extend([
        "",
        "## Interpretation cautions",
        "",
        "These are descriptive summaries of the recorded results in the NRCD extract. "
        "They do not measure complete athlete seasons or isolate changes in fitness. "
        "Race times can vary with training phase, tactics, competition, weather, "
        "track conditions, and other factors. Some athletes appear in more than one "
        "season, so athlete-season groups are not all independent.",
        "",
        "Bootstrap intervals resample distinct athlete IDs and retain all seasons for each sampled athlete. They quantify resampling uncertainty within this observed dataset; they do not correct for incomplete or non-random database coverage. Repeated bootstrap draws of the same athlete are treated as repeated clusters.",
        "",
        "Trend residual standard error is calculated from an ordinary least-squares fit of time against elapsed calendar days, using residual sum of squares divided by n minus 2. It is available only for athlete-seasons with at least three races. The linear model is a simple descriptive adjustment, not a model of training or fitness.",
        "",
        "The primary cohort gives each athlete-season one observation in the "
        "group-level median summaries. Pair-level medians instead summarize all "
        "successive comparisons and therefore give more weight to athlete-seasons "
        "with more races.",
        "",
    ])
    (OUTPUT_DIR / "analysis_summary.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, default=INPUT_PATH,
        help="Path to the prepared 1500m results CSV.",
    )
    args = parser.parse_args()
    records = read_processed_results(args.input)
    result, summaries, pairs = analyze_records(records)
    write_analysis_outputs(result, summaries, pairs)

    primary = result["cohorts"]["3_plus_races"]
    print("Analysis complete.")
    print(
        f"Primary cohort: {primary['athlete_season_groups']:,} "
        f"athlete-seasons, {primary['successive_pairs']:,} successive pairs"
    )
    print(
        "Median absolute change across pairs: "
        f"{primary['pair_level_median_absolute_change_seconds']} seconds"
    )
    print("Wrote data/processed/athlete_season_summaries.csv")
    print("Wrote data/processed/successive_race_comparisons.csv")
    print("Wrote outputs/analysis_summary.json and outputs/analysis_summary.md")


if __name__ == "__main__":
    main()
