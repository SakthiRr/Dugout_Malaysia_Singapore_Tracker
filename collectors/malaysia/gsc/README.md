# GSC (Golden Screen Cinemas) — integration research

Research status: **public movie/cinema navigation and venue catalogue identified; rendered showtime XML was observed in an earlier run, but the latest GitHub Actions browser run was blocked by Cloudflare (HTTP 403). Automated showtime collection from GitHub-hosted Playwright is currently blocked; seat-map and price extraction are not verified.**

## Public booking journey

The official GSC homepage publishes Now Showing, Advance Sales and Coming Soon sections. Its movie cards link to the separate public E-Payment web application. The E-Payment application also exposes public cinema/showtime pages. These are useful discovery surfaces for movie, venue and session data.

Examples:
- Official movie/showtime entry: https://www.gsc.com.my/
- Public E-Payment movie route: https://epaymentwebapp.gsc.com.my/showtime-by-movies?id=6380
- Public E-Payment cinema route: https://epaymentwebapp.gsc.com.my/cinemas/showtime-by-cinemas?location=213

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

The read-only public discovery collector identifies movie booking links, cinema location links and named venue records from the official GSC directory pages. It does not infer showtimes from navigation links.

The rendered observer, `collectors/malaysia/gsc/rendered_probe.py`, visits the public Godzilla Minus Zero booking page in a clean unauthenticated Chromium session. It observes only first-party GET responses that the page itself requests. It does not construct or invoke the observed XML resource directly.

## First rendered-page observation (14 December 2026)

A clean, unauthenticated Chromium session successfully rendered the public Godzilla Minus Zero movie page (movie ID 6288). The visible page showed 24 cinema groups and 101 showtime labels in its default view. The page displayed date choices for 14–16 December 2026.

During ordinary page rendering, the browser itself made successful GET requests to these first-party XML resources:

- `/showtimews/service.asmx/getEpaymentMovie_ParentChild`
- `/showtimews/service.asmx/getShowTimesByMovie_ParentChild_V2`

The observed showtime XML has a `locations` root with 24 `location` elements. Each location contains a movie `child` and one or more `show` elements. The observed attribute schema includes public cinema ID/name/region, movie code/title, session ID, date/display date, time, hall ID/name and experience type.

## Latest access result (14 December 2026)

The latest clean GitHub Actions Chromium run did not reach the booking application. The initial navigation was redirected and then returned HTTP 403; the visible page was Cloudflare's security-verification page. No date controls, visible sessions or XML showtime records were collected. The workflow itself completed its setup and artifact-upload steps, but the data collection result is **blocked**, not successful.

The rendered observer now reports an explicit `access_status` value of `BLOCKED_CLOUDFLARE_CHALLENGE` when it detects a Cloudflare challenge or access-denied response. A zero-record run must not be interpreted as a movie having no sessions.

Cloudflare's published documentation states that Playwright/Puppeteer/Selenium are not supported for solving production challenges. We will not add stealth plugins, CAPTCHA solvers, copied clearance cookies, proxy rotation or other challenge-evasion logic. Viable next routes are written permission/allowlisting from GSC, an approved partner/API feed, or a permitted data source that GSC explicitly authorizes.

GSC support contact: cs@gsc.com.my; +603-7713 7888 (Mon–Fri, 9:00–18:00 Malaysia time). Ask GSC to confirm whether a read-only integration is permitted and whether they can provide a documented API/feed or allowlist a fixed GitHub Actions egress IP (if they support that arrangement).

## Structured showtime extraction

`collectors/malaysia/gsc/schedule.py` parses only an allowlist of public schedule attributes from the XML response already received by the normal page load. It emits records containing:

- movie code/title and selected public metadata,
- cinema ID/name/region,
- session ID,
- screening date from the XML `date` or `display_date` attribute,
- session time,
- hall ID/name,
- experience type.

The observer records visible date controls and their selected-state attributes where exposed by the page. XML screening dates are taken from the response itself, not guessed from the visible date tabs. Repeated session records are deduplicated by venue, session ID, date and time.

The parser deliberately excludes other XML attributes, including seat/availability-related flags. A public session listing is not proof of seat inventory, booking activity, ticket sales or gross. The observer still does not click a date tab, select a showtime, open a seat map, sign in, reserve seats or pay.

## Implementation guardrails

- Do not log in, submit a purchase, reserve seats, or reach payment for data collection.
- Do not bypass authentication, CAPTCHA, access controls, bot protections or rate limits.
- Do not treat unavailable/locked seats as sold. GSC documents temporary seat locks after failed/cancelled bookings.
- Do not report gross until seat states and ticket prices support a defensible calculation.
- If required seat data is only available after authentication or through a restricted interface, pause and seek an authorized data route.

## What remains to establish

1. Confirm the XML date values and their correspondence with the visible date tabs.
2. Validate stable session IDs across repeat page loads.
3. Confirm that public showtime records match the visible cinema/time list for the same date.
4. Determine whether a seat-map view is publicly accessible and what each seat state means.
5. Determine whether ticket face values are publicly visible before payment.
6. Confirm permitted request frequency and any terms/access restrictions before scheduled automation.

## Adapter acceptance criteria

The GSC adapter can be marked `adapter_ready` only after a repeatable, permitted read-only method can collect movie/cinema/session identifiers and dates, and seat-map state/capacity and ticket face values are independently validated. The operator remains `research_pending` until those checks pass.
