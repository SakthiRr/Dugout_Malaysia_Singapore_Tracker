import sqlite3
import unittest
from pathlib import Path

from collectors.common.coverage import build_coverage_report
from collectors.common.models import ScreeningObservation
from collectors.common.storage import record_collection

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "database" / "schema.sql"


class CoverageReportTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript(SCHEMA.read_text(encoding="utf-8"))
        self.operators = [
            {"country_code": "MY", "id": "gsc", "name": "Golden Screen Cinemas", "status": "research_pending"},
            {"country_code": "MY", "id": "tgv", "name": "TGV Cinemas", "status": "research_pending"},
        ]

    def tearDown(self):
        self.db.close()

    def record(self, *, status="SUCCESS", capacity=None, available=None, sold=None, sales_basis=None):
        obs = ScreeningObservation(
            country_code="MY", operator_id="gsc", cinema_name="GSC Mid Valley",
            movie_title="Example Film", show_datetime="2026-12-20T19:30:00+08:00",
            session_id="S-1", capacity=capacity, available_seats=available,
            sold_seats=sold, collected_at="2026-12-14T10:00:00+08:00",
        )
        record_collection(
            self.db, country_code="MY", operator_id="gsc",
            operator_name="Golden Screen Cinemas", observations=[obs],
            started_at="2026-12-14T10:00:00+08:00",
            finished_at="2026-12-14T10:00:05+08:00", status=status,
        )
        if sales_basis:
            self.db.execute(
                "UPDATE screening_snapshots SET sales_basis = ?",
                (sales_basis,),
            )
            self.db.commit()

    def test_uncollected_operator_is_not_misreported_as_zero_sales(self):
        rows = build_coverage_report(self.db, self.operators)
        self.assertEqual(rows[0]["run_status"], "NOT_COLLECTED")
        self.assertEqual(rows[0]["data_level"], "NO_OBSERVATIONS")
        self.assertEqual(rows[1]["run_status"], "NOT_COLLECTED")

    def test_showtime_only_data_level(self):
        self.record()
        rows = build_coverage_report(self.db, self.operators)
        self.assertEqual(rows[0]["data_level"], "SHOWTIME_OBSERVATIONS_ONLY")
        self.assertEqual(rows[0]["snapshot_count"], 1)

    def test_seat_data_is_distinguished_from_verified_sales(self):
        self.record(capacity=120, available=90)
        rows = build_coverage_report(self.db, self.operators)
        self.assertEqual(rows[0]["data_level"], "SEAT_DATA_CAPTURED")
        self.assertEqual(rows[0]["verified_sales_snapshot_count"], 0)

    def test_sales_requires_explicit_basis(self):
        self.record(capacity=120, available=90, sold=30)
        rows = build_coverage_report(self.db, self.operators)
        self.assertEqual(rows[0]["data_level"], "SEAT_DATA_CAPTURED")
        self.record(capacity=120, available=90, sold=30, sales_basis="operator_explicit_sold_state")
        rows = build_coverage_report(self.db, self.operators)
        self.assertEqual(rows[0]["data_level"], "VERIFIED_SALES_DATA")


if __name__ == "__main__":
    unittest.main()
