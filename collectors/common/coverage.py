"""Operator coverage and data-quality summaries derived from SQLite."""
from __future__ import annotations

import sqlite3
from typing import Iterable


def build_coverage_report(
    connection: sqlite3.Connection,
    operators: Iterable[dict],
) -> list[dict]:
    """Return one honest coverage row for every configured operator."""
    report = []
    for operator in operators:
        country = operator["country_code"]
        operator_id = operator["id"]
        latest_run = connection.execute(
            """SELECT run_id, started_at, finished_at, status, screenings_seen,
                      error_message, source_notes
               FROM collection_runs
               WHERE country_code = ? AND operator_id = ?
               ORDER BY started_at DESC, run_id DESC LIMIT 1""",
            (country, operator_id),
        ).fetchone()

        snapshot_stats = connection.execute(
            """SELECT COUNT(ss.snapshot_id),
                      SUM(CASE WHEN ss.capacity IS NOT NULL
                                OR ss.available_seats IS NOT NULL THEN 1 ELSE 0 END),
                      SUM(CASE WHEN ss.sold_seats IS NOT NULL
                                AND ss.sales_basis IS NOT NULL THEN 1 ELSE 0 END)
               FROM screening_snapshots ss
               JOIN collection_runs cr ON cr.run_id = ss.run_id
               WHERE cr.country_code = ? AND cr.operator_id = ?""",
            (country, operator_id),
        ).fetchone()
        snapshot_count = snapshot_stats[0] or 0
        seat_data_count = snapshot_stats[1] or 0
        verified_sales_count = snapshot_stats[2] or 0

        if latest_run is None:
            run_status = "NOT_COLLECTED"
            latest = None
        else:
            run_status = latest_run[3]
            latest = {
                "run_id": latest_run[0],
                "started_at": latest_run[1],
                "finished_at": latest_run[2],
                "status": latest_run[3],
                "screenings_seen": latest_run[4],
                "error_message": latest_run[5],
                "source_notes": latest_run[6],
            }

        if verified_sales_count:
            data_level = "VERIFIED_SALES_DATA"
        elif seat_data_count:
            data_level = "SEAT_DATA_CAPTURED"
        elif snapshot_count:
            data_level = "SHOWTIME_OBSERVATIONS_ONLY"
        else:
            data_level = "NO_OBSERVATIONS"

        report.append({
            "country_code": country,
            "operator_id": operator_id,
            "operator_name": operator["name"],
            "configured_status": operator.get("status", "unknown"),
            "run_status": run_status,
            "data_level": data_level,
            "snapshot_count": snapshot_count,
            "seat_data_snapshot_count": seat_data_count,
            "verified_sales_snapshot_count": verified_sales_count,
            "latest_run": latest,
        })

    return report
