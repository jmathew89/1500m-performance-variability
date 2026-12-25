import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from prepare_data import (  # noqa: E402
    build_clean_records,
    count_audit_metrics,
    git_blob_sha1,
    parse_time_seconds,
)


class ParseTimeTests(unittest.TestCase):
    def test_minutes_and_seconds(self):
        self.assertAlmostEqual(parse_time_seconds("4:13.50"), 253.5)

    def test_hours_minutes_and_seconds(self):
        self.assertAlmostEqual(parse_time_seconds("1:02:03.20"), 3723.2)

    def test_git_blob_sha1_matches_git_object_hash(self):
        self.assertEqual(
            git_blob_sha1(b"test\\n"),
            "9daeafb9864cf43055ae93beb0afd6c7d144bfa4",
        )

    def test_seconds_only(self):
        self.assertAlmostEqual(parse_time_seconds("59.80"), 59.8)

    def test_rejects_invalid_time(self):
        for value in ("", "DNF", "4:xx", "0:00", "4:60", "1:60:00",
                      "1:00:60", "4:-2", "1.5:20"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_time_seconds(value)


class PrepareDataTests(unittest.TestCase):
    def setUp(self):
        self.athletes = [
            {"athlete_id": "A", "gender": "M"},
            {"athlete_id": "B", "gender": "F"},
        ]
        self.meets = [
            {
                "meet_id": "M1",
                "sport_id": "3",
                "start_date": "2024-03-10",
                "meet_name": "Meet 1",
                "meet_city": "City",
                "meet_state": "State",
            },
            {
                "meet_id": "M2",
                "sport_id": "3",
                "start_date": "2024-04-10",
                "meet_name": "Meet 2",
                "meet_city": "City",
                "meet_state": "State",
            },
            {
                "meet_id": "M3",
                "sport_id": "2",
                "start_date": "2024-04-15",
                "meet_name": "Indoor Meet",
                "meet_city": "City",
                "meet_state": "State",
            },
            {
                "meet_id": "M4",
                "sport_id": "3",
                "start_date": "2023-07-30",
                "meet_name": "Outside Window",
                "meet_city": "City",
                "meet_state": "State",
            },
        ]
        self.results = [
            {
                "result_id": "1",
                "athlete_id": "A",
                "meet_id": "M1",
                "running_event_id": "11",
                "result_time": "4:15.00",
                "event_type": "Open",
            },
            {
                "result_id": "2",
                "athlete_id": "A",
                "meet_id": "M1",
                "running_event_id": "11",
                "result_time": "4:12.00",
                "event_type": "Invitational",
            },
            {
                "result_id": "3",
                "athlete_id": "A",
                "meet_id": "M2",
                "running_event_id": "11",
                "result_time": "4:10.00",
                "event_type": "Open",
            },
            {
                "result_id": "4",
                "athlete_id": "B",
                "meet_id": "M2",
                "running_event_id": "11",
                "result_time": "5:10.00",
                "event_type": "Open",
            },
            {
                "result_id": "5",
                "athlete_id": "A",
                "meet_id": "M3",
                "running_event_id": "11",
                "result_time": "4:00.00",
                "event_type": "Indoor",
            },
            {
                "result_id": "6",
                "athlete_id": "A",
                "meet_id": "M4",
                "running_event_id": "11",
                "result_time": "4:00.00",
                "event_type": "Open",
            },
            {
                "result_id": "7",
                "athlete_id": "A",
                "meet_id": "M2",
                "running_event_id": "13",
                "result_time": "4:10.00",
                "event_type": "Mile",
            },
        ]

    def test_filters_and_keeps_fastest_athlete_meet_result(self):
        records, counters = build_clean_records(
            self.results, self.athletes, self.meets
        )
        self.assertEqual(len(records), 3)
        self.assertEqual(counters["filtered_source_rows"], 4)
        self.assertEqual(counters["duplicate_extra_rows"], 1)
        first = next(row for row in records if row["meet_id"] == "M1")
        self.assertEqual(first["result_id"], "2")
        self.assertEqual(first["time_seconds"], 252.0)

    def test_keeps_meet_date_range(self):
        records, _ = build_clean_records(
            self.results, self.athletes, self.meets
        )
        first = next(row for row in records if row["meet_id"] == "M1")
        self.assertEqual(first["meet_start_date"], "2024-03-10")
        self.assertEqual(first["meet_end_date"], "2024-03-10")

    def test_counts_athlete_seasons(self):
        records, _ = build_clean_records(
            self.results, self.athletes, self.meets
        )
        metrics = count_audit_metrics(records)
        self.assertEqual(metrics["unique_athlete_meet_results"], 3)
        self.assertEqual(metrics["distinct_athletes"], 2)
        self.assertEqual(metrics["athlete_seasons_2_plus"], 1)
        self.assertEqual(metrics["athlete_seasons_3_plus"], 0)


if __name__ == "__main__":
    unittest.main()
