# Shared collection storage

The shared persistence helper is `collectors.common.storage.record_collection`.

- One collection run is recorded per operator and execution.
- Every verified observation is stored as a screening snapshot.
- Repeated scans reuse the same screening record and append a new snapshot.
- Partial results are retained when a later request fails; the run must be marked `PARTIAL` with an error explanation.
- Empty runs can be recorded as `NO_DATA`, while access restrictions should be recorded as `BLOCKED`.
- Unknown seat counts remain null. The storage layer never derives sold seats from unavailable seats.
- A venue name is used as a provisional source key until the operator adapter supplies a stable public venue identifier.

This module is persistence only. It does not perform network requests or enable any live operator collector.
