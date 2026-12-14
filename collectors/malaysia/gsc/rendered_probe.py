"""Observe the normal public GSC booking-page render without user interaction.

A clean, unauthenticated browser visits the known public Godzilla Minus Zero
booking URL. The collector records visible public page text and first-party
GET request/response metadata only. It never logs query values, cookies,
headers, tokens, response values, or submits forms/clicks/reserves seats.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "reports" / "discovery" / "gsc_godzilla_rendered_probe.json"
TARGET = "https://epaymentwebapp.gsc.com.my/showtime-by-movies/6288/godzilla-minus-zero?id=6288"
ALLOWED_HOSTS = {"epaymentwebapp.gsc.com.my", "epaymentapi.gsc.com.my", "gsc-api-wrapper.ascentis.com.sg"}
MAX_EVENTS = 250


def json_shape(value, depth=0):
    if depth >= 3:
        return type(value).__name__
    if isinstance(value, dict):
        return {str(k)[:80]: json_shape(v, depth + 1) for k, v in list(value.items())[:40]}
    if isinstance(value, list):
        return {"type": "list", "length": len(value), "sample_shape": json_shape(value[0], depth + 1) if value else None}
    return type(value).__name__


def xml_schema(element, depth=0):
    children = list(element)
    tag_counts = {}
    for child in children:
        name = child.tag.split("}")[-1]
        tag_counts[name] = tag_counts.get(name, 0) + 1
    return {
        "tag": element.tag.split("}")[-1],
        "attribute_names": sorted(element.attrib.keys()),
        "text_present": bool((element.text or "").strip()),
        "child_tag_counts": tag_counts,
        "sample_children": [xml_schema(child, depth + 1) for child in children[:12]] if depth < 4 else [],
    }


def main():
    events = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        def on_response(response):
            request = response.request
            parsed = urlparse(response.url)
            if parsed.hostname not in ALLOWED_HOSTS or request.method != "GET" or len(events) >= MAX_EVENTS:
                return
            item = {
                "host": parsed.hostname,
                "path": parsed.path,
                "method": request.method,
                "status": response.status,
                "content_type": response.headers.get("content-type", "").split(";")[0],
            }
            item["response_bytes"] = int(response.headers.get("content-length", "0") or 0)
            if "xml" in item["content_type"].lower() or "json" in item["content_type"].lower():
                try:
                    body = response.body()
                    item["response_bytes"] = len(body)
                    if "xml" in item["content_type"].lower():
                        try:
                            root = ET.fromstring(body)
                            children = [child.tag.split("}")[-1] for child in list(root)]
                            item["xml_shape"] = {"root": root.tag.split("}")[-1], "child_count": len(children), "child_tags": sorted(set(children))[:60], "repeated_child_tags": {tag: children.count(tag) for tag in sorted(set(children)) if children.count(tag) > 1}, "sample_schema": xml_schema(root)}
                        except Exception:
                            item["xml_shape"] = "unparseable_xml"
                    if "json" in item["content_type"].lower():
                        try:
                            item["json_shape"] = json_shape(json.loads(body.decode("utf-8", errors="replace")))
                        except Exception:
                            item["json_shape"] = "unparseable_json"
                except Exception as exc:
                    item["body_read_error"] = type(exc).__name__
            events.append(item)

        page.on("response", on_response)
        navigation_error = None
        try:
            page.goto(TARGET, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(15000)
        except Exception as exc:
            navigation_error = type(exc).__name__

        try:
            visible_text = page.locator("body").inner_text(timeout=10000)
        except Exception:
            visible_text = ""
        browser.close()

    # Parse the visible showtime list conservatively. Do not assign a date until
    # the selected date tab is positively identified.
    lines = [line.strip() for line in visible_text.splitlines() if line.strip()]
    city_prefixes = ("Kuala Lumpur", "Petaling Jaya", "Puchong", "Setia Alam", "Putrajaya", "Penang", "Alor Setar", "Melaka", "Johor Bahru", "Kluang", "Kuantan", "Kota Kinabalu", "Bintulu")
    time_re = re.compile(r"^\d{1,2}:\d{2}(?:AM|PM)\*?$")
    schedule = []
    current = None
    for index, line in enumerate(lines):
        if (line.startswith(city_prefixes) and " - " in line) or line.startswith("Petaling Jaya-"):
            current = {"venue_label": line, "showtimes": []}
            schedule.append(current)
        elif current and time_re.fullmatch(line):
            experience = lines[index + 1] if index + 1 < len(lines) and lines[index + 1] in {"2D", "3D", "IMAX", "STUDIO", "4DX", "D-BOX", "PLAY"} else None
            current["showtimes"].append({"time_label": line, "experience_label": experience})
    schedule = [item for item in schedule if item["showtimes"]]

    # Keep only public visible text; do not retain long minified/credential-like strings.
    visible_text = re.sub(r"(?i)(token|password|authorization|cookie)\s*[:=]\s*\S+", r"\1=[REDACTED]", visible_text)
    report = {
        "collector": "gsc_public_render_observer",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "target": TARGET,
        "navigation_error": navigation_error,
        "visible_text": visible_text[:12000],
        "visible_schedule": schedule,
        "visible_schedule_summary": {"venue_groups": len(schedule), "showtime_entries": sum(len(item["showtimes"]) for item in schedule), "date_assignment": "not assigned; active date selection not yet verified"},
        "first_party_get_events": events,
        "scope": "normal public page render in clean unauthenticated browser; GET metadata and JSON structure only; no clicks, forms, login, seat selection, reservation or payment",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"target": TARGET, "navigation_error": navigation_error, "visible_text_chars": len(visible_text), "visible_schedule_summary": {"venue_groups": len(schedule), "showtime_entries": sum(len(item["showtimes"]) for item in schedule)}, "first_party_get_events": events}, indent=2))


if __name__ == "__main__":
    main()
