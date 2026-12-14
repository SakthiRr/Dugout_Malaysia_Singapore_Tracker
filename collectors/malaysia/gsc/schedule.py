"""Normalize public GSC movie-showtime XML observed during normal page rendering.

Only allowlisted public schedule attributes are retained. This module does not
make network requests and does not infer seat sales from hall/availability flags.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import date, datetime
from typing import Any

LOCATION_FIELDS = ("id", "name", "epayment_name", "region", "hallgroup")
MOVIE_FIELDS = ("code", "title", "duration", "lang", "genre", "rating")
SHOW_FIELDS = ("id", "date", "display_date", "time", "timestr", "hid", "hname", "type", "type_desc")


def _pick(element: ET.Element, fields: tuple[str, ...]) -> dict[str, str]:
    return {field: element.attrib[field].strip() for field in fields if element.attrib.get(field, "").strip()}


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    candidate = value.strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(candidate, fmt).date().isoformat()
        except (ValueError, AttributeError):
            pass
    # Some services return a date-time string; accept its ISO date prefix only.
    if len(candidate) >= 10:
        try:
            return date.fromisoformat(candidate[:10]).isoformat()
        except ValueError:
            return None
    return None


def parse_public_showtimes(xml_payload: bytes | str) -> list[dict[str, Any]]:
    """Return normalized cinema/session records from a public locations XML response."""
    root = ET.fromstring(xml_payload)
    if root.tag.split("}")[-1].lower() != "locations":
        return []

    parent = _pick(root, ("parent_code", "parent_title"))
    records: list[dict[str, Any]] = []
    for location in root:
        if location.tag.split("}")[-1].lower() != "location":
            continue
        venue = _pick(location, LOCATION_FIELDS)
        for movie in location:
            if movie.tag.split("}")[-1].lower() != "child":
                continue
            movie_fields = _pick(movie, MOVIE_FIELDS)
            for show in movie:
                if show.tag.split("}")[-1].lower() != "show":
                    continue
                session = _pick(show, SHOW_FIELDS)
                if not session:
                    continue
                record = {
                    "movie": {**parent, **movie_fields},
                    "venue": venue,
                    "session": session,
                    "screening_date": _iso_date(session.get("date")) or _iso_date(session.get("display_date")),
                    "session_id": session.get("id"),
                    "hall_id": session.get("hid"),
                    "hall_name": session.get("hname"),
                    "time": session.get("timestr") or session.get("time"),
                    "experience": session.get("type_desc") or session.get("type"),
                    "data_status": "PUBLIC_SESSION_LISTING",
                }
                records.append(record)
    return records
