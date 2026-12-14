"""Read-only discovery of GSC public booking HTML and its public app bundles.

Only fetches allowlisted public pages and same-site static JavaScript assets.
It does not call API routes, authenticate, submit forms, reserve seats, or pay.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from collectors.malaysia.gsc.catalog import extract_public_catalog

ROOT = Path(__file__).resolve().parents[3]
REPORT_DIR = ROOT / "reports" / "discovery"
VENUE_DIR = ROOT / "reports" / "venues"
START_URLS = [
    "https://www.gsc.com.my/",
    "https://epaymentwebapp.gsc.com.my/showtime-by-movies/6288/godzilla-minus-zero?id=6288",
    "https://epaymentwebapp.gsc.com.my/cinemas",
    "https://www.gsc.com.my/cinemas/gsc",
    "https://www.gsc.com.my/cinemas/aurum-theatre",
]
ALLOWED_HOSTS = {"www.gsc.com.my", "epaymentwebapp.gsc.com.my"}
MAX_HTML_BYTES = 2_000_000
MAX_JS_BYTES = 2_000_000
JS_DELAY_SECONDS = 2
MAX_CANDIDATES = 300

# These exact static asset paths are discovered from the public booking page.
# No other URL/path is fetched by the bundle-inspection stage.
BOOKING_BUNDLES = [
    "https://epaymentwebapp.gsc.com.my/main.0fef714bb9c8861a.js",
    "https://epaymentwebapp.gsc.com.my/polyfills.ba7166d7dadf6547.js",
    "https://epaymentwebapp.gsc.com.my/runtime.eae16ef31f81a8f0.js",
    "https://epaymentwebapp.gsc.com.my/vendor.a16c75cdd7e1e793.js",
    "https://epaymentwebapp.gsc.com.my/assets/external/bridge.js",
]

class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.scripts, self.title = set(), set(), []
        self.link_records = []
        self.events = []
        self.current_href = None
        self.current_link_text = []
        self.in_heading = False
        self.heading_text = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.add(attrs["href"])
            self.current_href = attrs["href"]
            self.current_link_text = []
        if tag == "h3":
            self.in_heading = True
            self.heading_text = []
        if tag == "script" and attrs.get("src"):
            self.scripts.add(attrs["src"])
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.current_href:
            self.events.append({"type": "link", "href": self.current_href, "text": " ".join(" ".join(self.current_link_text).split())})
            self.current_href = None
            self.current_link_text = []
        if tag == "h3" and self.in_heading:
            self.events.append({"type": "heading", "text": " ".join(" ".join(self.heading_text).split())})
            self.in_heading = False
            self.heading_text = []

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data.strip())
        if self.current_href and data.strip():
            self.current_link_text.append(data.strip())
        if self.in_heading and data.strip():
            self.heading_text.append(data.strip())


def public_get(url: str, accept: str, limit: int) -> tuple[dict, bytes]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"URL outside HTTPS host allowlist: {url}")
    request = Request(url, headers={
        "User-Agent": "DugoutCinemaTracker/0.1 (public-page research)",
        "Accept": accept,
    })
    try:
        with urlopen(request, timeout=25) as response:
            body = response.read(limit)
            return ({
                "requested_url": url,
                "final_url": response.geturl(),
                "http_status": response.status,
                "content_type": response.headers.get("Content-Type"),
                "bytes_read": len(body),
                "truncated_at_limit": len(body) == limit,
                "error": None,
            }, body)
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        return ({"requested_url": url, "error": f"{type(exc).__name__}: {exc}"}, b"")


def fetch_public_page(url: str) -> tuple[dict, list[str]]:
    result, body = public_get(url, "text/html,application/xhtml+xml", MAX_HTML_BYTES)
    if result.get("error"):
        return result, []
    parser = PageLinks()
    parser.feed(body.decode("utf-8", errors="replace"))
    for i, event in enumerate(parser.events):
        if event["type"] == "link":
            next_heading = next((e["text"] for e in parser.events[i + 1:] if e["type"] == "heading" and e["text"]), None)
            parser.link_records.append({**event, "next_heading": next_heading})
    result["title"] = " ".join(parser.title)
    result["same_site_link_records"] = [
        {"href": urljoin(url, item["href"]), "source_url": url, "text": item["text"], "next_heading": item.get("next_heading")}
        for item in parser.link_records
        if urlparse(urljoin(url, item["href"])).hostname in ALLOWED_HOSTS
    ][:500]
    result["same_site_links"] = sorted({
        urljoin(url, item) for item in parser.links
        if urlparse(urljoin(url, item)).hostname in ALLOWED_HOSTS
    })[:250]
    result["same_site_scripts"] = sorted({
        urljoin(url, item) for item in parser.scripts
        if urlparse(urljoin(url, item)).hostname in ALLOWED_HOSTS
    })[:100]
    # Parse public navigation only; never treat it as session or sales data.
    catalog = extract_public_catalog(result["same_site_links"], result["same_site_link_records"])
    result["public_movie_booking_links"] = catalog["movies"]
    result["public_cinema_booking_links"] = catalog["cinemas"]
    result["public_catalog_scope"] = catalog["scope"]
    return result, result["same_site_scripts"]


def inspect_bundle(url: str) -> dict:
    result, body = public_get(url, "application/javascript,text/javascript,*/*", MAX_JS_BYTES)
    if result.get("error"):
        return result
    source = body.decode("utf-8", errors="replace")
    # Search static source text only. Do not execute JavaScript or request discovered routes.
    literals = re.findall(r"""["']([^"'\\\\]{1,300})["']""", source)
    relevant = set()
    for value in literals:
        low = value.lower()
        if any(term in low for term in (
            "/api", "graphql", "showtime", "seatmap", "seat-map",
            "seatstatus", "cinema", "movie", "ticketprice", "ticket-price",
            "baseurl", "apiurl",
        )):
            if not re.search(r"token|secret|password|authorization|bearer|cookie", low):
                if not value.startswith(("data:", "javascript:")):
                    relevant.add(value)

    # URLs and nearby source context help identify whether the app embeds a public
    # service origin or constructs routes from constants. Values are not invoked.
    urls = sorted(set(re.findall(r"https?://[^\s<>]{1,300}", source)))
    contexts = []
    context_terms = (
        "epaymentapi.gsc.com.my", "proxyUrl", "proxyToken",
        "initSalesTransactionVersion", "showtimesApiModel",
        "getShowtimeInUnix", "seatSelectionData", "ticketPrice",
        "showtime-by-movies", "showtime-by-cinemas",
        "__webpack_require__.u", "jsonpScriptSrc", "publicPath",
        "chunkFilename", "lazy", "HttpClient", "apiServer",
    )
    for term in context_terms:
        for match in re.finditer(re.escape(term), source, re.IGNORECASE):
            start, end = max(0, match.start() - 450), min(len(source), match.end() + 700)
            snippet = source[start:end]
            # Do not publish credential-bearing contexts or token values.
            if not re.search(r"(?i)(password|authorization|bearer|cookie|secret)", snippet):
                contexts.append({"term": term, "context": snippet})
            if len(contexts) >= 40:
                break
        if len(contexts) >= 40:
            break

    # Webpack runtime clues are recorded for review; discovered chunk URLs are
    # not fetched automatically. This keeps collection limited to approved assets.
    chunk_refs = sorted(set(re.findall(
        r"""["']([A-Za-z0-9_./-]{1,160}\\.js(?:\?[A-Za-z0-9_=&.-]+)?)["']""",
        source,
    )))
    result.update({
        "sha256": hashlib.sha256(body).hexdigest(),
        "candidate_static_js_refs": chunk_refs[:100],
        "candidate_route_strings": sorted(relevant)[:MAX_CANDIDATES],
        "candidate_count": len(relevant),
        "embedded_http_urls": urls[:100],
        "relevant_source_context": contexts,
        "scope": "static public JavaScript string/context inspection only; no candidate route was requested",
    })
    return result

def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    page_results = []
    for index, url in enumerate(START_URLS):
        result, _ = fetch_public_page(url)
        page_results.append(result)
        if index + 1 < len(START_URLS):
            time.sleep(3)

    bundle_results = []
    for index, url in enumerate(BOOKING_BUNDLES):
        bundle_results.append(inspect_bundle(url))
        if index + 1 < len(BOOKING_BUNDLES):
            time.sleep(JS_DELAY_SECONDS)

    all_public_links = sorted({
        link for page in page_results for link in page.get("same_site_links", [])
    })
    all_link_records = [record for page in page_results for record in page.get("same_site_link_records", [])]
    public_catalog = extract_public_catalog(all_public_links, all_link_records)

    report = {
        "collector": "gsc_public_booking_app_inspection",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "scope": "allowlisted public HTML and static JavaScript bundles; no API routes called",
        "page_results": page_results,
        "public_catalog": public_catalog,
        "bundle_results": bundle_results,
        "guardrails": [
            "No login, form submission, seat reservation, or payment",
            "No API route invocation or access-control bypass",
            "Only exact allowlisted public pages and static bundle URLs are fetched",
            "Static route strings are leads for manual review, not proof of a usable endpoint",
        ],
    }
    output = REPORT_DIR / "gsc_public_probe_latest.json"
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    VENUE_DIR.mkdir(parents=True, exist_ok=True)
    venue_master = {
        "operator": "GSC",
        "country": "MY",
        "currency": "MYR",
        "collected_at": report["collected_at"],
        "source_url": "https://www.gsc.com.my/cinemas/gsc",
        "record_count": len(public_catalog["cinemas"]),
        "records": [
            {
                "venue_name": item.get("venue_name"),
                "city": None,
                "booking_location_id": item["location_id"],
                "public_booking_url": item["booking_url"],
                "discovery_status": "PUBLIC_DIRECTORY_LINK_VERIFIED",
                "source_url": "https://www.gsc.com.my/cinemas/gsc",
            }
            for item in public_catalog["cinemas"]
        ],
        "scope": "official GSC cinema-directory links; city not populated unless separately verified; no showtime or sales data",
    }
    (VENUE_DIR / "gsc_venue_master.json").write_text(
        json.dumps(venue_master, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if any(item.get("error") for item in page_results + bundle_results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
