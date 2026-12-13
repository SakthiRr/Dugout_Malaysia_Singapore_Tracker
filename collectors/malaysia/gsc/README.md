# GSC (Golden Screen Cinemas) — integration research

Research status: **booking-flow facts confirmed; public data/API integration not yet verified**.

## Officially confirmed booking behavior

- GSC's official FAQ says customers can select individual seats on the website and mobile app, subject to availability.
- A GSC Rewards account is required to purchase through GSC E-Payment.
- The booking flow is movie → cinema → date → showtime → seat selection → ticket type → payment.
- Ticket types and prices are shown for the selected movie/cinema/date/showtime during the booking flow.
- Official FAQ states advance sales are usually available 1–2 days before a screening; selected major releases may open 7–14 days earlier.
- The FAQ states a limit of 12 tickets per website/app transaction.
- If a booking is cancelled or fails before payment, selected seats can remain locked for 15 minutes. A locked seat must not automatically be counted as a confirmed sale.
- Online booking fees in the current official FAQ: RM0.70 per GSCinemas ticket; RM1.00 per GSC Premiere/Prestige ticket; RM2.00 per Aurum Theatre/Velvet Cinemas ticket. Store face value and booking fee separately and verify the amount at the actual checkout flow.

## Official references

- Online ticket purchase FAQ: https://www.gsc.com.my/faq/online-ticket-purchase/
- Movies/showtimes/advance sales FAQ: https://www.gsc.com.my/faq/movies-in-gsc/
- Terms and conditions: https://www.gsc.com.my/terms-and-conditions/
- Main site: https://www.gsc.com.my/

## What the collector still needs to establish

1. Identify public movie, cinema, date and showtime data sources.
2. Follow the normal public booking flow for a test session and document the public requests needed to load its seat map.
3. Determine whether seat-state responses distinguish available, sold/occupied, blocked, accessible and temporarily locked seats.
4. Identify how ticket categories and face-value prices are returned, and whether booking fees are separate.
5. Check whether session identifiers are stable between repeated reads.
6. Confirm permitted request frequency and any terms/access restrictions before automation.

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
