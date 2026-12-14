# Existing Project Review: Shaw Availability Scanner

Review date: 2026-12-14

Reference project: https://github.com/shubham93g/shaw-availability

Reference dashboard: https://shaw-availability.pages.dev/

## Purpose

This document records architectural lessons from a public Singapore cinema seat-availability project. It does not add Shaw as an enabled collector and does not authorize use of any undocumented cinema endpoints.

## What the reference project does

The reference project is a Python application focused on Shaw Theatres IMAX availability. Its documented workflow:

1. Collects upcoming showtime listings for a rolling date window.
2. Retrieves a seat layout for each listed performance.
3. Classifies seat states and calculates availability statistics.
4. Stores the latest scan and per-performance history.
5. Generates a static HTML report with movie and venue filters, booking links, and per-show trend charts.
6. Uses GitHub Actions for scans, report generation, and deployment. A separate scheduled trigger dispatches the scan workflow.

Its code is separated into API client, collector, models, seat geometry, statistics, history, persistence, reporting, and CLI modules. This separation is the most reusable architectural lesson.

## Important limitations and cautions

- The reference README explicitly describes its data routes as undocumented internal endpoints. We must not copy or call those routes as part of this project unless Shaw grants authorization or publishes an approved integration method.
- The reference repository metadata reports no declared open-source licence. Therefore, do not copy its source code, templates, fixtures, or substantial code fragments into this repository. Reimplement required ideas independently.
- Its scope is Shaw IMAX seat availability, not a unified multi-operator advance-sales system.
- Its seat-status interpretation is specific to observed Shaw responses. Status codes must never be assumed to mean the same thing at GSC, TGV, FST, Golden Village, or another operator.
- Its historical JSON files are a useful small-project approach. Our normalized SQLite database is a better fit for multiple operators, venues, screenings, prices, and long-running history.
- The reference project's seat-geometry ranking (preferred/back/center seats) is optional and not required for gross estimation.

## Architecture lessons to adopt independently

| Reference concern | Dugout implementation |
|---|---|
| API client separated from collection logic | Keep one source client per operator; do not share undocumented endpoints across chains. |
| Collector parses source payload into typed records | Each operator adapter returns the shared normalized observation contract. |
| Unknown seat states are retained | Preserve unknown raw status labels and counts; never silently map them to sold. |
| Per-show statistics | Calculate totals only from explicitly identified seat states. |
| Per-performance history | Store immutable timestamped screening snapshots in SQLite. |
| Failed-call tracking | Record run status, errors, and incomplete coverage; never prune history after a partial failed collection. |
| Static report generated from saved data | Build the unified dashboard from the central database, not directly from live operator calls. |
| Scheduled scan and separate report/deploy stages | Use GitHub Actions for permitted collection, database persistence, report generation, and deployment. |

## Data rules for Dugout

1. Preserve the distinctions LISTED, SHOWTIMES_AVAILABLE, BOOKING_ACTIVE, SEAT_DATA_CAPTURED, SALES_TRACKED, UNSUPPORTED, and BLOCKED.
2. Only mark a seat as sold when the operator's documented or validated response explicitly identifies it as sold/occupied.
3. Keep blocked, held, unavailable, companion, house, and unknown seats separate where the source supports those states.
4. Keep ticket face value separate from booking fees.
5. Calculate gross only when sold-seat counts and applicable ticket prices are both verified. Otherwise leave gross null and explain the missing evidence.
6. Record source URL, collection timestamp, operator, parser version where useful, and any coverage limitation.
7. Respect published terms, robots/access controls, authentication, CAPTCHA, rate limits, and operator instructions. No challenge evasion, token/cookie copying, login bypass, or payment-flow automation.

## Recommended implementation order

1. Continue the GSC investigation using permitted public pages and pursue written authorization for any partner feed.
2. Build TGV and FST adapters independently; do not block those operators on GSC.
3. Add Singapore Shaw only after checking its current public access conditions and any operator terms. Start with public movie/showtime listings where accessible; treat seat-level data as a separate capability requiring a verified permitted source.
4. Add Golden Village and other Singapore operators using the same adapter contract.
5. Extend the dashboard with per-operator coverage indicators so a missing seat map is clearly different from zero sales.

## Conclusion

The Shaw project validates the usefulness of automated per-show snapshots, explicit seat-state accounting, and historical availability charts. Dugout should independently implement those general design patterns within its existing shared adapter and SQLite architecture. No Shaw source code or undocumented endpoint implementation is being imported.
