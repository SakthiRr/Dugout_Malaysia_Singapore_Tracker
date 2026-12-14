# Dugout Malaysia & Singapore Tracker

A free-first, multi-operator cinema **advance-sales tracker** for Malaysia and Singapore. Independent operator adapters feed one normalized database and combined dashboard.

## Initial operator rollout

### Malaysia
1. GSC (Golden Screen Cinemas)
2. TGV Cinemas
3. FST Cinemas

Later research queue: Paragon, AE, Blockbuster, Womei, Superstar and other independent operators.

### Singapore
Separate collector and operator adapters will be added after the Malaysia foundation. Initial research queue: Golden Village, Shaw Theatres, and other currently operating cinemas.

## What the tracker records

For each movie and screening, where publicly accessible and verifiable:

- Country, operator, cinema, location and screen/auditorium
- Movie title, show date/time, session identifier and format
- Listing, showtime publication and booking-active status
- Seat-map capacity, available seats and occupied/sold seats
- Ticket categories, face-value prices and booking fees separately
- Gross only when supported by observed seat sales and applicable ticket prices
- Collection timestamp and source/calculation notes

**Important status distinctions**
- `LISTED`: movie appears in a cinema listing.
- `SHOWTIMES_AVAILABLE`: one or more sessions are published.
- `BOOKING_ACTIVE`: a public booking flow is available.
- `SEAT_DATA_CAPTURED`: seat-level states were successfully read.
- `SALES_TRACKED`: sales can be calculated from verified seat states.
- `UNSUPPORTED` / `BLOCKED`: no reliable public data was obtained.

A listing or showtime is not proof of a ticket sale. Unknown values stay null; they are never replaced with guesses. Ticket face value and booking fees remain separate. Gross calculations must document their basis.

## Repository layout

```
collectors/
  common/                 Shared models, adapter contract, storage and runner
  malaysia/gsc/           GSC adapter (research/implementation)
  malaysia/tgv/           TGV adapter (research/implementation)
  malaysia/fst/           FST adapter (research/implementation)
  singapore/              Singapore operator adapters
config/
  operators.json          Operator registry and rollout status
database/
  schema.sql              Normalized SQLite schema
docs/research/            Existing-project and source research
reports/                  Generated reports (not committed by default)
tests/                    Automated tests
.github/workflows/        Scheduled collection and validation
```

## Current implementation status

The shared foundation includes normalized observation models, an operator adapter contract, SQLite schema initialization, transactional historical snapshot persistence, and per-operator coverage/data-quality reporting. The storage layer records one run per operator execution, reuses screening records across repeated scans, and appends immutable snapshots. Partial results are retained with an explicit run status and error message. Coverage distinguishes operators never collected, showtime-only observations, captured seat data, and sales supported by an explicit documented basis.

No live GSC, TGV or FST collector is enabled yet. Each booking flow must be investigated independently before collection is enabled. The Shaw project review is documented under `docs/research/`; it informed architecture only and no third-party source code or undocumented endpoint implementation was imported.

Development order: GSC → TGV → FST → Singapore. The UK tracker is out of scope and remains separate.

## Run locally

Python 3.11+:

```bash
python -m pip install -r requirements.txt
python -m collectors.common.runner --validate
python -m collectors.common.runner --init-db
python -m unittest discover -s tests -v
```

The persistence helper is `collectors.common.storage.record_collection`. See [storage documentation](collectors/common/STORAGE.md) for its inputs and data-handling rules.

No paid API key is assumed. The first implementation target is publicly accessible booking information, respecting site terms, robots/access controls, authentication, CAPTCHA and rate limits. No access-control bypassing.

## Environment and automation

GitHub Actions currently validates the project and its database schema. Operator collection must only be enabled after that operator's public data source and permitted request pattern have been verified. Store any future credentials as GitHub Actions secrets; never commit them.

## Data principles

- Store source observations with collection timestamps.
- Keep raw observations separate from derived sales/gross.
- Preserve historical snapshots; do not overwrite prior observations.
- Retain useful observations from partial runs and label their coverage accurately.
- Use MYR for Malaysia and SGD for Singapore, with currency recorded per price.
- Do not infer sold seats from unavailable seats unless the source explicitly identifies them as sold/occupied.
- Do not infer ticket prices or gross from averages unless a report explicitly labels the estimate and its basis.
