"""Parse public GSC navigation links into a conservative movie/venue catalogue.

These records identify public booking entry points only. They are not screenings,
confirmed booking states, seat maps, or sales observations.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse


def extract_public_catalog(links: list[str], link_records: list[dict] | None = None) -> dict:
    movies = {}
    cinemas = {}
    labels_by_url = {item.get("href"): (item.get("next_heading") or item.get("text", "")).strip() for item in (link_records or [])}
    for link in links:
        parsed = urlparse(link)
        if parsed.scheme != "https" or parsed.hostname != "epaymentwebapp.gsc.com.my":
            continue

        movie_match = re.search(r"/showtime-by-movies/(\d+)/([^/?]+)", parsed.path)
        if movie_match:
            movie_id, slug = movie_match.groups()
            movies.setdefault(movie_id, {
                "movie_id": movie_id,
                "slug": slug,
                "booking_url": link,
                "discovery_status": "PUBLIC_BOOKING_LINK",
            })
        elif parsed.path == "/showtime-by-movies":
            movie_id = parse_qs(parsed.query).get("id", [None])[0]
            if movie_id and movie_id.isdigit():
                movies.setdefault(movie_id, {
                    "movie_id": movie_id,
                    "slug": None,
                    "booking_url": link,
                    "discovery_status": "PUBLIC_BOOKING_LINK",
                })

        if parsed.path == "/cinemas/showtime-by-cinemas":
            location_id = parse_qs(parsed.query).get("location", [None])[0]
            if location_id and location_id.isdigit():
                cinemas.setdefault(location_id, {
                    "location_id": location_id,
                    "booking_url": link,
                    "venue_name": labels_by_url.get(link) or None,
                    "discovery_status": "PUBLIC_CINEMA_BOOKING_LINK",
                })

    return {
        "movies": sorted(movies.values(), key=lambda item: int(item["movie_id"])),
        "cinemas": sorted(cinemas.values(), key=lambda item: int(item["location_id"])),
        "scope": "public navigation links and visible anchor labels only; venue names are unverified labels, not official normalized records; no showtime, seat, booking, or sales data",
    }
