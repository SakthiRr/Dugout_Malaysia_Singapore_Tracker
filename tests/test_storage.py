import sqlite3
import unittest
from pathlib import Path

from collectors.common.models import ScreeningObservation
from collectors.common.storage import record_collection

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "database" / "schema.sql"


class CollectionStorageTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript(SCHEMA.read_text(encoding="utf-8"))

    def tearDown(self):
        self.db.close()

    def observation(self, collected_at):
        return ScreeningObservation(
            country_code="MY",
            operator_id="gsc",
            cinema_name="GSC Mid Valley",
            movie_title="Godzilla Minus Zero",
            show_datetime="2026-12-20T19:30:00+08:00",
            session_id="SESSION-1",
            listing_status="SHOWTIMES_AVAILABLE",
            booking_status="BOOKING_ACTIVE",
            capacity=100,
            available_seats=70,
            sold_seats=None,
            source_url="https://example.invalid/public-showtime",
            collected_at=collected_at,
        )

    def save(self, observation, status="SUCCESS", error=None):
        return record_collection(
            self.db,
            country_code="MY",
            operator_id="gsc",
            operator_name="Golden Screen Cinemas",
            observations=[observation],
            started_at="2026-12-14T10:00:00+08:00",
            finished_at="2026-12-14T10:00:05+08:00",
            status=status,
            error_message=error,
        )

    def test_repeated_scans_reuse_screening_and_append_snapshots(self):
        self.save(self.observation("2026-12-14T10:00:00+08:00"))
        self.save(self.observation("2026-12-14T11:00:00+08:00"))

        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM screenings").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM screening_snapshots").fetchone()[0], 2)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM collection_runs").fetchone()[0], 2)

    def test_partial_run_keeps_observations_and_failure_reason(self):
        self.save(
            self.observation("2026-12-14T10:00:00+08:00"),
            status="PARTIAL",
            error="One venue request timed out",
        )
        run = self.db.execute(
            "SELECT status, screenings_seen, error_message FROM collection_runs"
        ).fetchone()
        self.assertEqual(run, ("PARTIAL", 1, "One venue request timed out"))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM screening_snapshots").fetchone()[0], 1)

    def test_rejects_observation_for_different_operator(self):
        wrong_operator = self.observation("2026-12-14T10:00:00+08:00")
        wrong_operator.operator_id = "tgv"
        with self.assertRaises(ValueError):
            self.save(wrong_operator)

    def test_rejects_invalid_run_status(self):
        with self.assertRaises(ValueError):
            record_collection(
                self.db, country_code="MY", operator_id="gsc",
                operator_name="Golden Screen Cinemas", observations=[],
                started_at="2026-12-14T10:00:00+08:00",
                finished_at="2026-12-14T10:00:05+08:00", status="UNKNOWN",
            )


if __name__ == "__main__":
    unittest.main()
