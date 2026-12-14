# TGV Cinemas Malaysia: source and permission assessment

Assessment date: 2026-12-14

Operator: TGV Cinemas Sdn Bhd
Official website: https://www.tgv.com.my/
Help centre: https://help.tgv.com.my/
Support contact published by TGV: feedback@tgv.com.my

## Confirmed from official TGV materials

1. TGV's help centre says it usually publishes the next seven days of movie sessions gradually, with updates happening every Wednesday:
   https://help.tgv.com.my/portal/en/kb/articles/general-enquiries-20-2-2025-1
2. TGV's website booking guide describes the flow as movie/location/date/showtime, seat selection, ticket type, cart, and payment. The purchase guide starts with a signed-in MovieClub account:
   https://help.tgv.com.my/portal/en/kb/articles/tgv-new-website-29-3-2024
3. TGV's terms state that website/app ticket purchases carry a RM0.50 booking fee per ticket, with an exception for ticket-kiosk purchases. Zero-value transactions may carry a minimum RM1.00 fee:
   https://www.tgv.com.my/s/terms-conditions
4. TGV's terms also state that its sales-channel content and intellectual property are owned by TGV, affiliates, suppliers or licensors. Without prior written consent, the terms restrict copying, modifying, republishing, transmitting, making content public, and using content in a third-party product or service. They also restrict reverse engineering and disassembly.
5. The TGV app listing advertises showtime viewing, favourite cinemas and booking features, but does not provide a public developer API specification:
   https://play.google.com/store/apps/details?id=my.com.tgv.newapp

## Collection decision

**Status: RESEARCH ONLY — WRITTEN PERMISSION REQUIRED BEFORE AUTOMATED OR THIRD-PARTY REUSE.**

Do not build or run a scraper, browser collector, API client, endpoint probe, reverse-engineering workflow, or seat-map collector against TGV's website/app while permission is unresolved. Do not sign in, use member credentials, automate booking flows, or attempt to access private endpoints.

The terms are broader than ordinary public-page viewing and specifically address reuse in third-party products. Our independent tracker is a third-party project. The safe next step is to request written permission and an approved read-only feed or integration method.

## Information to request from TGV

Ask whether TGV can provide written authorization and an approved read-only data source for:
- Public movie catalogue and movie identifiers
- Cinema/venue directory and stable venue identifiers
- Published show dates, showtimes, session identifiers, hall names and formats
- Booking-active state
- Seat-map capacity and seat states, including exact meanings of sold, held, blocked, house and unavailable
- Ticket categories, face values, surcharges and booking fees
- Permitted polling frequency, retention period, attribution requirements and redistribution/display conditions

Ask TGV to confirm whether data can be retained historically and displayed in an independent public-facing advance-sales tracker.

## Verified operational notes

- The weekly schedule publication pattern is useful for planning a future permitted collector, but it is not permission to automate collection.
- RM0.50 is the published online/app booking fee per ticket. Keep it separate from ticket face value.
- The booking flow's account requirement means we must not assume that seat selection or seat maps are publicly accessible without authentication.
- No public TGV developer API documentation was identified during this review. This does not rule out private partner integrations.

## Current implementation state

No TGV collector code is enabled. The operator remains in the research queue until written permission or an official public data interface with suitable reuse terms is established.

## Source references

- TGV New Website help article: https://help.tgv.com.my/portal/en/kb/articles/tgv-new-website-29-3-2024
- TGV General Enquiries: https://help.tgv.com.my/portal/en/kb/articles/general-enquiries-20-2-2025-1
- TGV Terms & Conditions: https://www.tgv.com.my/s/terms-conditions
- TGV app listing: https://play.google.com/store/apps/details?id=my.com.tgv.newapp
