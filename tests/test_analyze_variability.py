import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analyze_variability import (  # noqa: E402
    analyze_records,
    average_ranks,
    race_spacing_analysis,
    bootstrap_gender_pair_intervals,
    spearman_correlation,
    percentile,
    bootstrap_confidence_intervals,
    group_athlete_seasons,
    read_processed_results,
    summarize_athlete_season,
)


def make_row(athlete, season, meet, day, seconds, gender="M"):
    return {
        "athlete_id": athlete,
        "season": season,
        "meet_id": meet,
        "meet_start_date": date.fromisoformat(day),
        "meet_end_date": date.fromisoformat(day),
        "time_seconds": seconds,
        "gender": gender,
        "meet_name": f"Meet {meet}",
    }


class AthleteSeasonTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            make_row("A", 2025, "1", "2025-03-01", 250.0),
            make_row("A", 2025, "2", "2025-03-15", 255.0),
            make_row("A", 2025, "3", "2025-04-01", 245.0),
            make_row("B", 2025, "4", "2025-03-02", 300.0, "F"),
            make_row("B", 2025, "5", "2025-03-20", 303.0, "F"),
            make_row("A", 2026, "6", "2026-03-01", 248.0),
        ]

    def test_groups_by_athlete_and_season(self):
        groups = group_athlete_seasons(self.rows)
        self.assertEqual(len(groups[("A", 2025)]), 3)
        self.assertEqual(len(groups[("A", 2026)]), 1)

    def test_rejects_duplicate_athlete_meet(self):
        with self.assertRaises(ValueError):
            group_athlete_seasons(self.rows + [self.rows[0]])

    def test_successive_changes_are_chronological_and_signed(self):
        summary, pairs = summarize_athlete_season("A", 2025, self.rows[:3])
        self.assertEqual(summary["race_count"], 3)
        self.assertEqual(len(pairs), 2)
        self.assertEqual(pairs[0]["change_seconds"], 5.0)
        self.assertEqual(pairs[1]["change_seconds"], -10.0)
        self.assertAlmostEqual(pairs[0]["change_percent"], 2.0)

    def test_linear_trend_adjustment(self):
        rows = [
            make_row("C", 2025, "1", "2025-03-01", 250.0),
            make_row("C", 2025, "2", "2025-03-11", 248.0),
            make_row("C", 2025, "3", "2025-03-21", 246.0),
        ]
        summary, _ = summarize_athlete_season("C", 2025, rows)
        self.assertEqual(summary["linear_trend_seconds_per_30_days"], -6.0)
        self.assertEqual(summary["trend_residual_standard_error_seconds"], 0.0)

    def test_trend_adjustment_unavailable_with_two_races(self):
        summary, _ = summarize_athlete_season("B", 2025, self.rows[3:5])
        self.assertEqual(summary["linear_trend_seconds_per_30_days"], "")
        self.assertEqual(summary["trend_residual_standard_error_seconds"], "")

    def test_cohort_counts_and_pair_counts(self):
        result, summaries, pairs = analyze_records(self.rows)
        self.assertEqual(len(summaries), 3)
        self.assertEqual(len(pairs), 3)
        primary = result["cohorts"]["3_plus_races"]
        self.assertEqual(primary["athlete_season_groups"], 1)
        self.assertEqual(primary["distinct_athletes"], 1)
        self.assertEqual(primary["successive_pairs"], 2)
        two_plus = result["cohorts"]["2_plus_races"]
        self.assertEqual(two_plus["athlete_season_groups"], 2)
        self.assertEqual(two_plus["successive_pairs"], 3)

    def test_cluster_bootstrap_is_reproducible_and_returns_intervals(self):
        rows = self.rows[:3] + [
            make_row("D", 2025, "7", "2025-03-03", 270.0),
            make_row("D", 2025, "8", "2025-03-13", 268.0),
            make_row("D", 2025, "9", "2025-03-23", 267.0),
        ]
        _, summaries, pairs = analyze_records(rows)
        first = bootstrap_confidence_intervals(summaries, pairs, repetitions=200, seed=7)
        second = bootstrap_confidence_intervals(summaries, pairs, repetitions=200, seed=7)
        self.assertEqual(first, second)
        self.assertIn("median_within_season_sd_seconds", first)
        for interval in first.values():
            self.assertLessEqual(
                interval["lower_95_percent"], interval["upper_95_percent"]
            )

    def test_days_between_successive_races(self):
        _, pairs = summarize_athlete_season("A", 2025, self.rows[:3])
        self.assertEqual(pairs[0]["days_between_meet_starts"], 14)
        self.assertEqual(pairs[1]["days_between_meet_starts"], 17)

    def test_multiday_meet_produces_gap_bounds(self):
        rows = [dict(row) for row in self.rows[:3]]
        rows[0]["meet_end_date"] = date(2025, 3, 3)
        _, pairs = summarize_athlete_season("A", 2025, rows)
        self.assertEqual(pairs[0]["days_between_meet_starts"], 14)
        self.assertEqual(pairs[0]["minimum_possible_race_gap_days"], 12)
        self.assertEqual(pairs[0]["maximum_possible_race_gap_days"], 14)

    def test_meet_end_date_is_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            path.write_text(
                "athlete_id,season,meet_id,meet_start_date,meet_end_date,time_seconds\n"
                "A,2025,1,2025-03-02,2025-03-01,250.0\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                read_processed_results(path)

    def test_percentile_uses_linear_interpolation(self):
        self.assertAlmostEqual(percentile([1.0, 2.0, 3.0, 4.0], 0.25), 1.75)
        self.assertEqual(percentile([1.0, 2.0, 3.0], 0.5), 2.0)

    def test_spearman_correlation_handles_order_and_ties(self):
        self.assertAlmostEqual(spearman_correlation([1, 2, 3], [10, 20, 30]), 1.0)
        self.assertAlmostEqual(spearman_correlation([1, 2, 2, 4], [4, 3, 3, 1]), -1.0)
        self.assertIsNone(spearman_correlation([1, 1, 1], [2, 3, 4]))

    def test_gender_pair_bootstrap_is_reproducible(self):
        rows = self.rows[:3] + [
            make_row("D", 2025, "7", "2025-03-03", 270.0),
            make_row("D", 2025, "8", "2025-03-13", 268.0),
            make_row("D", 2025, "9", "2025-03-23", 267.0),
            make_row("E", 2025, "10", "2025-03-04", 310.0, "F"),
            make_row("E", 2025, "11", "2025-03-14", 308.0, "F"),
            make_row("E", 2025, "12", "2025-03-24", 309.0, "F"),
            make_row("C", 2025, "13", "2025-03-05", 315.0, "F"),
            make_row("C", 2025, "14", "2025-03-15", 313.0, "F"),
            make_row("C", 2025, "15", "2025-03-25", 314.0, "F"),
        ]
        _, summaries, pairs = analyze_records(rows)
        first = bootstrap_gender_pair_intervals(
            summaries, pairs, repetitions=200, seed=37
        )
        second = bootstrap_gender_pair_intervals(
            summaries, pairs, repetitions=200, seed=37
        )
        self.assertEqual(first, second)
        self.assertEqual(set(first), {"F", "M"})
        self.assertLessEqual(
            first["F"]["median_absolute_change_seconds"]["lower_95_percent"],
            first["F"]["median_absolute_change_seconds"]["upper_95_percent"],
        )

    def test_race_spacing_analysis_is_reproducible(self):
        rows = self.rows[:3] + [
            make_row("D", 2025, "7", "2025-03-03", 270.0),
            make_row("D", 2025, "8", "2025-03-13", 268.0),
            make_row("D", 2025, "9", "2025-03-23", 267.0),
        ]
        _, summaries, pairs = analyze_records(rows)
        first = race_spacing_analysis(pairs, summaries, repetitions=200, seed=19)
        second = race_spacing_analysis(pairs, summaries, repetitions=200, seed=19)
        self.assertEqual(first, second)
        self.assertEqual(first["pair_count"], 4)
        self.assertIn("bootstrap_95_percent_interval", first)
        self.assertIn("median_meet_start_gap_days", first)
        self.assertEqual(first["pairs_with_nonpositive_minimum_possible_gap"], 0)

    def test_reads_csv_and_validates_season(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            path.write_text(
                "athlete_id,season,meet_id,meet_start_date,meet_end_date,time_seconds\n"
                "A,2025,1,2025-03-01,2025-03-02,250.0\n",
                encoding="utf-8",
            )
            rows = read_processed_results(path)
            self.assertEqual(rows[0]["time_seconds"], 250.0)
            self.assertEqual(rows[0]["meet_end_date"], date(2025, 3, 2))
            path.write_text(
                "athlete_id,season,meet_id,meet_start_date,meet_end_date,time_seconds\n"
                "A,2024,1,2025-03-01,2025-03-01,250.0\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                read_processed_results(path)


if __name__ == "__main__":
    unittest.main()
