"""Read-only discovery probe for GSC's publicly accessible booking pages.

This intentionally does not sign in, submit forms, reserve seats, or call undocumented
booking APIs. It records public page metadata and links for manual review.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPORT_DIR = ROOT / "reports" / "discovery"
START_URLS = [
    "https://www.gsc.com.my/",
    "https://epaymentwebapp.gsc.com.my/showtime-by-movies?id=6380",
]
ALLOWED_HOSTS = {"www.gsc.com.my", "epaymentwebapp.gsc.com.my"}


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.scripts = set()
        self.title = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.add(attrs["href"])
        if tag == "script" and attrs.get("src"):
            self.scripts.add(attrs["src"])
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data.strip())


def fetch_public_page(url: str) -> dict:
    host = urlparse(url).hostname
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"Host not on allowlist: {host}")
    request = Request(
        url,
        headers={
            "User-Agent": "DugoutCinemaTracker/0.1 (public-page research; contact via repository)",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with urlopen(request, timeout=25) as response:
            body = response.read(2_000_000)
            parser = PageLinks()
            parser.feed(body.decode(response.headers.get_content_charset() or "utf-8", errors="replace"))
            links = sorted({
                urljoin(url, item) for item in parser.links
                if urlparse(urljoin(url, item)).hostname in ALLOWED_HOSTS
            })
            scripts = sorted({
                urljoin(url, item) for item in parser.scripts
                if urlparse(urljoin(url, item)).hostname in ALLOWED_HOSTS
            })
            return {
                "requested_url": url,
                "final_url": response.geturl(),
                "http_status": response.status,
                "content_type": response.headers.get("Content-Type"),
                "title": " ".join(parser.title),
                "bytes_read": len(body),
                "same_site_links": links[:250],
                "same_site_scripts": scripts[:100],
                "error": None,
            }
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        return {"requested_url": url, "error": f"{type(exc).__name__}: {exc}"}


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for index, url in enumerate(START_URLS):
        results.append(fetch_public_page(url))
        if index + 1 < len(START_URLS):
            time.sleep(3)
    report = {
        "collector": "gsc_public_page_probe",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "scope": "public HTML metadata and same-site links only",
        "results": results,
    }
    output = REPORT_DIR / "gsc_public_probe_latest.json"
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if any(item.get("error") for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
