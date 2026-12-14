"""Transactional persistence for normalized operator observations."""
from __future__ import annotations

import sqlite3
from typing import Iterable, Optional

from collectors.common.models import ScreeningObservation

RUN_STATUSES = {"SUCCESS", "PARTIAL", "NO_DATA", "FAILED", "BLOCKED"}


def record_collection(
    connection: sqlite3.Connection,
    *,
    country_code: str,
    operator_id: str,
    operator_name: str,
    observations: Iterable[ScreeningObservation],
    started_at: str,
    finished_at: str,
    status: str,
    error_message: Optional[str] = None,
    source_notes: Optional[str] = None,
) -> int:
    """Persist one operator run and append immutable screening snapshots.

    Observations are retained even for PARTIAL/FAILED runs: callers may have
    collected useful records before a later request failed. The run status
    makes incomplete coverage explicit.
    """
    if country_code not in {"MY", "SG"}:
        raise ValueError("country_code must be MY or SG")
    if status not in RUN_STATUSES:
        raise ValueError(f"status must be one of {sorted(RUN_STATUSES)}")

    rows = list(observations)
    for row in rows:
        if row.country_code != country_code or row.operator_id != operator_id:
            raise ValueError("Every observation must match the collection operator")
        if row.capacity is not None and row.available_seats is not None:
            if row.available_seats > row.capacity:
                raise ValueError("available_seats cannot exceed capacity")
        if row.sold_seats is not None and row.capacity is not None:
            if row.sold_seats > row.capacity:
                raise ValueError("sold_seats cannot exceed capacity")

    with connection:
        connection.execute(
            """INSERT OR IGNORE INTO operators(operator_id, country_code, operator_name)
               VALUES (?, ?, ?)""",
            (operator_id, country_code, operator_name),
        )
        connection.execute(
            """INSERT INTO collection_runs
               (country_code, operator_id, started_at, finished_at, status,
                screenings_seen, error_message, source_notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (country_code, operator_id, started_at, finished_at, status,
             len(rows), error_message, source_notes),
        )
        run_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]

        for row in rows:
            connection.execute(
                "INSERT OR IGNORE INTO movies(title, normalized_title) VALUES (?, ?)",
                (row.movie_title, row.movie_title.casefold().strip()),
            )
            movie_id = connection.execute(
                "SELECT movie_id FROM movies WHERE title = ?", (row.movie_title,)
            ).fetchone()[0]

            # Venue names are the fallback source key until an operator adapter
            # supplies a stable public venue identifier.
            connection.execute(
                """INSERT OR IGNORE INTO venues
                   (country_code, operator_id, venue_name, source_venue_id)
                   VALUES (?, ?, ?, ?)""",
                (country_code, operator_id, row.cinema_name, row.cinema_name),
            )
            venue_id = connection.execute(
                """SELECT venue_id FROM venues
                   WHERE country_code = ? AND operator_id = ? AND venue_name = ?""",
                (country_code, operator_id, row.cinema_name),
            ).fetchone()[0]

            screening = connection.execute(
                """SELECT screening_id FROM screenings
                   WHERE venue_id = ? AND movie_id = ?
                     AND source_session_id IS ? AND show_datetime = ?""",
                (venue_id, movie_id, row.session_id, row.show_datetime),
            ).fetchone()
            if screening:
                screening_id = screening[0]
            else:
                cursor = connection.execute(
                    """INSERT INTO screenings
                       (venue_id, movie_id, source_session_id, show_datetime,
                        screen_name, format_name, source_url)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (venue_id, movie_id, row.session_id, row.show_datetime,
                     row.screen_name, row.format_name, row.source_url),
                )
                screening_id = cursor.lastrowid

            connection.execute(
                """INSERT INTO screening_snapshots
                   (screening_id, run_id, collected_at, listing_status,
                    booking_status, capacity, available_seats, sold_seats,
                    raw_source_reference, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (screening_id, run_id, row.collected_at, row.listing_status,
                 row.booking_status, row.capacity, row.available_seats,
                 row.sold_seats, row.source_url, row.notes),
            )

    return int(run_id)
