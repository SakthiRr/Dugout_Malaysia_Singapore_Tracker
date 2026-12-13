"""Shared, conservative data models for all operator adapters."""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class ScreeningObservation:
    country_code: str
    operator_id: str
    cinema_name: str
    movie_title: str
    show_datetime: str
    session_id: Optional[str] = None
    screen_name: Optional[str] = None
    format_name: Optional[str] = None
    listing_status: str = "unknown"
    booking_status: str = "unknown"
    capacity: Optional[int] = None
    available_seats: Optional[int] = None
    sold_seats: Optional[int] = None
    currency: Optional[str] = None
    source_url: Optional[str] = None
    notes: Optional[str] = None
    collected_at: str = ""

    def __post_init__(self):
        if not self.collected_at:
            self.collected_at = datetime.now(timezone.utc).isoformat()
        if self.country_code not in {"MY", "SG"}:
            raise ValueError("country_code must be MY or SG")
        for field in ("capacity", "available_seats", "sold_seats"):
            value = getattr(self, field)
            if value is not None and value < 0:
                raise ValueError(f"{field} cannot be negative")
        if self.capacity is not None and self.available_seats is not None:
            if self.available_seats > self.capacity:
                raise ValueError("available_seats cannot exceed capacity")
