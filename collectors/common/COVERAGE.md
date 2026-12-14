# Coverage and data-quality reporting

Use `collectors.common.coverage.build_coverage_report(connection, operators)` to create a coverage row for every configured operator, including operators that have never been collected.

The report deliberately separates:
- `NOT_COLLECTED`: no collection run exists. This is not zero sales.
- Run status: `SUCCESS`, `PARTIAL`, `NO_DATA`, `FAILED`, or `BLOCKED`.
- `NO_OBSERVATIONS`: no screening snapshots have been saved.
- `SHOWTIME_OBSERVATIONS_ONLY`: screening/showtime records exist, but no seat counts were captured.
- `SEAT_DATA_CAPTURED`: at least one snapshot has capacity or availability data.
- `VERIFIED_SALES_DATA`: at least one snapshot has an explicit sold-seat count and a non-empty documented `sales_basis`.

The report is derived from persisted observations; it does not make network requests or infer missing data.
