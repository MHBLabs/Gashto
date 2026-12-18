# 21 · Architecture Decisions

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](20-operations-recovery.md) · [Next](22-development-history.md)

This retrospective distinguishes documented design from inferred benefits. Git identifiers are local history references.

| Decision | Evidence | Reason and trade-off |
|---|---|---|
| Cookie sessions and CSRF | 21d76c2, [API changes](../API.md) | Removes the former public token-pair workflow. Browser clients must handle CSRF and rotation |
| Canonical place with origin ledger | 7ad6e1f, [models](../../backend/core/search/models.py) | Preserves historical references while suppressing aliases. Queries must apply visibility consistently |
| Slot-based capacity | a2084cc, [design comparison](../RESERVATION_DESIGN.md) | Earlier prototypes booked places or venues directly. One shared slot serializes conflicting allocations and requires expiry handling |
| PostgreSQL with transfer rehearsal | 6435552, [migration report](../DATA_MIGRATION.md) | Enables row-level locking and reproducible transfer checks. Requires backup and operational ownership |
| Compose and separate scheduling | c78f16a, [stack](../../compose.yaml) | Services can be observed independently. A healthy API can coexist with stopped jobs |
| Connection reuse and monitoring | 9f523e7, 66b595e, [measurements](../MONITORING.md) | Reduces repeated connection setup under measured conditions. Recheck connection budgets as worker counts change |

Except where the linked guides document alternatives, these trade-offs are engineering interpretations. For a new decision record context, candidate options, evidence, approval status, consequences, migration cost and reversal conditions.
