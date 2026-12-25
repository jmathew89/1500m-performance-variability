"""Generate publication-ready exploratory figures for the 1500m analysis."""

from __future__ import annotations

import csv
from collections import defaultdict
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SUMMARY_PATH = ROOT / "data" / "processed" / "athlete_season_summaries.csv"
PAIRS_PATH = ROOT / "data" / "processed" / "successive_race_comparisons.csv"
FIGURE_DIR = ROOT / "outputs" / "figures"


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run the preparation and analysis scripts first.")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    summaries = read_csv(SUMMARY_PATH)
    pairs = read_csv(PAIRS_PATH)
    primary_keys = {
        (row["athlete_id"], int(row["season"]))
        for row in summaries if int(row["race_count"]) >= 3
    }
    primary_pairs = [
        row for row in pairs
        if (row["athlete_id"], int(row["season"])) in primary_keys
    ]
    if not primary_pairs:
        raise ValueError("No successive-race pairs found for the primary cohort.")

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    # Figure 1: pooled distribution of absolute adjacent-race changes.
    changes = [float(row["absolute_change_seconds"]) for row in primary_pairs]
    median_change = sorted(changes)[len(changes) // 2]
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    ax.hist(changes, bins=24, edgecolor="white", linewidth=0.7)
    ax.axvline(
        median_change, linestyle="--", linewidth=2,
        label=f"Median = {median_change:.2f} s",
    )
    ax.set_title("Absolute change between successive 1500m performances")
    ax.set_xlabel("Absolute time change (seconds)")
    ax.set_ylabel("Number of successive-race pairs")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "successive_change_distribution.png", dpi=200)
    fig.savefig(FIGURE_DIR / "successive_change_distribution.svg")
    plt.close(fig)

    # Figure 2: athlete-season SD distributions by calendar year.
    by_season: dict[int, list[float]] = defaultdict(list)
    for row in summaries:
        if int(row["race_count"]) >= 3:
            by_season[int(row["season"])].append(float(row["sample_sd_seconds"]))
    seasons = sorted(by_season)
    if not seasons:
        raise ValueError("No eligible athlete-seasons available for the season plot.")

    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    box_data = [by_season[season] for season in seasons]
    ax.boxplot(
        box_data,
        tick_labels=[f"{season}\n(n={len(by_season[season])})" for season in seasons],
        showfliers=False,
        patch_artist=False,
    )
    ax.set_title("Within-season 1500m time variability by season")
    ax.set_xlabel("Calendar-year season")
    ax.set_ylabel("Athlete-season sample standard deviation (seconds)")
    ax.grid(axis="y", alpha=0.2)
    ax.text(
        0.99, 0.98,
        "2026 is a partial season",
        transform=ax.transAxes,
        ha="right", va="top", fontsize=9,
    )
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "within_season_sd_by_year.png", dpi=200)
    fig.savefig(FIGURE_DIR / "within_season_sd_by_year.svg")
    plt.close(fig)

    # Figure 3: race spacing against the absolute change in performance.
    gaps = [float(row["days_between_meet_starts"]) for row in primary_pairs]
    abs_changes = [float(row["absolute_change_seconds"]) for row in primary_pairs]
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    ax.scatter(gaps, abs_changes, alpha=0.55, s=24, edgecolors="none")
    ax.set_title("Meet-start gap and absolute change in 1500m time")
    ax.set_xlabel("Days between meet start dates (proxy for race spacing)")
    ax.set_ylabel("Absolute time change (seconds)")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "race_gap_vs_absolute_change.png", dpi=200)
    fig.savefig(FIGURE_DIR / "race_gap_vs_absolute_change.svg")
    plt.close(fig)

    # Figure 4: compare pair-level absolute changes by source gender category.
    # The source recommends stratified analysis; the pooled distribution is secondary.
    from statistics import median

    gender_changes: dict[str, list[float]] = {"F": [], "M": []}
    for row in primary_pairs:
        category = row["gender"]
        if category in gender_changes:
            gender_changes[category].append(float(row["absolute_change_seconds"]))

    categories = ["F", "M"]
    if any(not gender_changes[category] for category in categories):
        raise ValueError("Both F and M source categories are required for the gender comparison figure.")

    labels = [
        f"{category} (n={len(gender_changes[category])}, median={median(gender_changes[category]):.2f} s)"
        for category in categories
    ]
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    box_data = [gender_changes[category] for category in categories]
    ax.boxplot(
        box_data,
        vert=False,
        tick_labels=labels,
        showfliers=False,
        widths=0.5,
    )
    # Deterministic vertical jitter displays the individual pair values without
    # changing the underlying data or adding a random dependency.
    for position, category in enumerate(categories, start=1):
        values = gender_changes[category]
        offsets = [(((index * 37) % 101) / 100.0 - 0.5) * 0.34 for index in range(len(values))]
        ax.scatter(
            values,
            [position + offset for offset in offsets],
            alpha=0.28,
            s=16,
            edgecolors="none",
        )
    ax.set_title("Absolute change by source gender category")
    ax.set_xlabel("Absolute time change (seconds)")
    ax.set_ylabel("Source gender category")
    ax.set_xlim(left=0)
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "gender_pair_change_distribution.png", dpi=200)
    fig.savefig(FIGURE_DIR / "gender_pair_change_distribution.svg")
    plt.close(fig)

    print(f"Generated four figures from {len(primary_pairs)} primary-cohort pairs.")
    print(f"Figures saved to {FIGURE_DIR}")


if __name__ == "__main__":
    main()
