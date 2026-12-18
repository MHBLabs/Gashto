# 04 · Core Principles

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](03-scope-boundaries.md) · [Next](05-current-state.md)

These principles distinguish rules enforced today from proposed standards for future changes.

| Principle | Current evidence | Review question |
|---|---|---|
| Authorize at the server | [Business queries](../../backend/core/businesses/views.py) scope records by user | Can a second account access the same object by ID? |
| Preserve capacity under retries | [Reservation service](../../backend/core/reservations/services.py) uses conditional writes and transactions | Does a retry consume seats twice? |
| Preserve uncertainty | [Plan estimates](../../backend/core/plans/views.py) propagate missing price bounds | Can the UI distinguish free from unknown? |
| Keep evidence traceable | [LocationSource](../../backend/core/search/models.py) records origin, decision and review metadata | Can a reviewer trace a correction without exposing the source? |

**Proposed research standard.** State the population, time window, denominator, environment and exclusions with every metric. Keep observations separate from forecasts. Reproduce benchmark conditions before comparing results.

**Financial boundary.** Display estimates in toman. Never infer a payment, revenue or commission from a confirmed booking. Reconcile currency and units before using imported prices. Require a separate decision and ledger design before processing money.
