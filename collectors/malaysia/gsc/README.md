# GSC (Golden Screen Cinemas) — integration research

Research status: **public movie/cinema navigation links and booking-service configuration identified; live sessions, seat-map and price extraction not yet verified**.

## Public booking journey

The official GSC homepage publishes Now Showing, Advance Sales and Coming Soon sections. Its movie cards link to the separate public E-Payment web application. The E-Payment application also exposes public cinema/showtime pages. These are useful discovery surfaces for movie, venue and session data.

Examples:
- Official movie/showtime entry: https://www.gsc.com.my/
- Public E-Payment movie route: https://epaymentwebapp.gsc.com.my/showtime-by-movies?id=6380
- Public E-Payment cinema route: https://epaymentwebapp.gsc.com.my/cinemas/showtime-by-cinemas?location=213

The E-Payment site is a JavaScript application. A text-only fetch sees the app shell rather than rendered showtime data. Static inspection of its public main bundle confirms these configured origins: `https://epaymentapi.gsc.com.my/` (application API), `https://epaymentwebapp.gsc.com.my/api` (web-app proxy), and `https://epaymentwebapp.gsc.com.my/api/token` (proxy token route). These are configuration strings only; no API or token route has been invoked. The probe now also parses public movie booking links (movie IDs/slugs) and cinema booking links (location IDs) from the official homepage. It does not claim that showtimes, sessions or seats have been extracted.

## Officially confirmed booking behavior

- GSC's official FAQ says customers can select individual seats on the website and mobile app, subject to availability.
- A GSC Rewards account is required to make a purchase using E-Payment. This does not establish that every public listing or seat-map view requires login.
- The booking flow is movie → cinema → date → showtime → seat selection → ticket type → payment.
- Ticket types and prices are shown for the selected movie/cinema/date/showtime during the booking flow.
- The official FAQ states a limit of 12 tickets per website/app transaction.
- If a booking is cancelled or fails before payment, selected seats can remain locked for 15 minutes. A locked seat must not automatically be counted as a confirmed sale.
- Online booking fees in the current official FAQ: RM0.70 per GSCinemas ticket; RM1.00 per GSC Premiere/Prestige ticket; RM2.00 per Aurum Theatre/Velvet Cinemas ticket. Store face value and booking fee separately and verify the amount at the actual checkout flow.

## Official references

- Online ticket purchase FAQ: https://www.gsc.com.my/faq/online-ticket-purchase/
- Movies/showtimes/advance sales FAQ: https://www.gsc.com.my/faq/movies-in-gsc/
- Terms and conditions: https://www.gsc.com.my/terms-and-conditions/
- Main site: https://www.gsc.com.my/

## Discovery implementation

Run the read-only public page probe:

```bash
python -m collectors.malaysia.gsc.public_probe
```

It requests only the two public pages listed in the script, then inspects five exact static JavaScript bundle URLs discovered from the public booking page. It uses a three-second pause between HTML requests and a two-second pause between bundles; each response is capped at 2 MB. The report records page metadata, same-site links/scripts, bundle hashes and route-like string candidates in `reports/discovery/gsc_public_probe_latest.json`. Candidate strings are research leads only: the probe does not request any candidate API route. It does not sign in, submit forms, reserve seats, call payment endpoints or attempt to bypass access controls.

## What remains to establish

1. Whether the public showtime pages expose stable movie, cinema, date, showtime and session identifiers.
2. Whether the public JavaScript bundle or rendered page exposes a documented/permitted read-only data route.
3. Whether a seat-map view is accessible without authentication and what each seat state means.
4. Whether ticket categories and face-value prices can be read before payment.
5. Whether session identifiers are stable between repeated reads.
6. Permitted request frequency and any terms/access restrictions before automation.

## Implementation guardrails

- Do not log in, submit a purchase, reserve seats, or reach payment for data collection.
- Do not bypass authentication, CAPTCHA, access controls, bot protections or rate limits.
- Do not treat all unavailable/locked seats as sold. The documented 15-minute temporary lock makes that inference unsafe.
- Do not report gross until seat states and ticket prices support a defensible calculation.
- If required seat data is only available after authentication or through a restricted interface, pause and seek an authorized data route.

## Adapter acceptance criteria

The GSC adapter can be marked `adapter_ready` only after a repeatable, permitted read-only method can collect:
- movie and cinema listings,
- showtime/session identifiers,
- seat-map state and capacity,
- ticket categories and face-value prices,
- collection timestamp and source notes.

The operator can be marked `enabled` only after test snapshots pass validation and historical comparisons.


## Latest verified static-app findings

- The official homepage itself links to the Godzilla Minus Zero booking route with movie ID `6288`.
- The public booking page for that route returned HTTP 200 in the read-only probe.
- The public main JavaScript bundle configures the API and proxy origins listed above and identifies the application booking version as `4.0.0`.
- These findings do **not** establish that the API is anonymous, documented for third-party use, or permitted for automated collection. Do not call the proxy token route or infer endpoint paths from bundle strings. Obtain an authorized/public read-only data method before implementing session/seat collection.
- The discovery report now emits structured `public_movie_booking_links` and `public_cinema_booking_links` arrays. These represent public navigation only.


## Public catalogue parser

The read-only probe now uses `collectors/malaysia/gsc/catalog.py` to normalize and deduplicate public movie booking links and cinema location links. The report contains a top-level `public_catalog` with:

- `movies[]`: GSC movie ID, public booking URL, optional URL slug, and discovery status `PUBLIC_BOOKING_LINK`.
- `cinemas[]`: GSC location ID, public booking URL, and discovery status `PUBLIC_CINEMA_BOOKING_LINK`.

A successful discovery artifact from 14 December 2026 contained 82 distinct movie IDs and 2 distinct cinema location IDs on the homepage. This is a homepage-link sample, not a complete cinema directory and not a count of available sessions. Godzilla Minus Zero appeared as movie ID `6288`.

Unit tests cover deduplication, malformed/untrusted host exclusion, and the explicit public-navigation-only scope. The operator remains `research_pending`; no screening, booking, seat, or sales observations are created from catalogue links.


## Cinema directory discovery extension

The public probe now also fetches the public E-Payment cinema directory (`https://epaymentwebapp.gsc.com.my/cinemas`) as a read-only HTML page. It parses same-site navigation links from that directory and feeds them through the existing conservative catalogue parser to identify public cinema location IDs. This is a directory-discovery step only: it does not fetch cinema detail pages or infer showtimes, sessions, seat states, prices or sales. Directory results will be measured from the next successful discovery artifact; do not assume the full official directory maps one-to-one to E-Payment location IDs.


The discovery probe also checks the official GSC category pages `/cinemas/gsc` and `/cinemas/aurum-theatre`. These pages are being evaluated for publicly linked venue records. A successful page response alone does not establish a complete venue list; the next artifact must be inspected for named venue links and matching E-Payment location IDs.


### Venue master output

The probe now restricts venue records to links found on the official GSC cinema directory pages (`/cinemas/gsc` and `/cinemas/aurum-theatre`). It writes `reports/venues/gsc_venue_master.json` with the venue name, E-Payment booking location ID, public booking URL, source page, and discovery status. City is intentionally null until independently verified. Movie-page links are excluded from the venue master even if they happen to use the cinema-showtime route pattern.


## First rendered-page observation (14 December 2026)

A clean, unauthenticated Chromium session successfully rendered the public Godzilla Minus Zero movie page (movie ID 6288). The visible page showed 24 cinema groups and 101 showtime labels in its default view. The page displayed date choices for 14–16 December 2026, but the collector has not yet confirmed which date tab is active, so these times are retained as an undated page-view observation rather than assigned to a screening date.

During ordinary page rendering, the browser itself made successful GET requests to these first-party XML resources:

- `/showtimews/service.asmx/getEpaymentMovie_ParentChild`
- `/showtimews/service.asmx/getShowTimesByMovie_ParentChild_V2`

Both returned HTTP 200 with XML content. These paths were observed from the page's own network activity; the tracker did not construct or call them directly. The rendered observer records response structure and visible text only, without storing XML values, cookies, request headers, query values or tokens. This is a promising public showtime discovery route, but the active date, stable session identifiers, seat states and ticket prices still need validation.

The new `rendered_probe.py` collector performs a normal page load in a clean browser, does not click controls or submit forms, and uploads `gsc_godzilla_rendered_probe.json`. Its parsed schedule is a page-view snapshot only and is not yet suitable for sales calculations.

A follow-up inspection of the public XML response structure found a `films` root with 81 repeated `parent` nodes in the movie catalogue response, and a `locations` root with 24 `location` nodes plus a `filters` node in the showtime response. This matches the 24 venue groups rendered in the page. The observer now records XML element/attribute-name structure only; values are not copied into the diagnostic schema report.
