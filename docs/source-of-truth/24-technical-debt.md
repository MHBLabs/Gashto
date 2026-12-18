# 24 · Known Limitations & Technical Debt

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](23-development-roadmap.md) · [Next](25-metrics-observability.md)

Priorities here are recommendations for a pilot. Recheck mutable conditions before starting work.

| Priority | Observed gap or uncertainty | Consequence and closure evidence |
|---|---|---|
| P0 | [Worker and beat stopped](09-infrastructure.md) | Scheduled cleanup and delivery cannot be assumed. Diagnose exits and demonstrate current markers |
| P0 | [External delivery unverified](18-security-privacy.md) | Users may fail registration. Test every offered channel and recovery with a consenting recipient |
| P0 | [No verified flags](13-data-quality-provenance.md) | Public approval alone gives no field evidence. Audit the selected catalog and document corrections |
| P0 for booking | Zero slots and reservations locally | No current local inventory to exercise. Test isolated fixtures and secure operator commitments separately |
| P0 for deployment | Production TLS, proxy behavior, key rotation and rollback unverified | Run the target-environment checklist and record recovery evidence |
| P1 | Grafana exited and external alert receipt unconfirmed | Restore visibility and demonstrate an alert route before relying on it |
| P1 | Mutable image tags and dependency range | Rebuilds can diverge. Record resolved versions and image digests |
| P1 | Product outcomes unmeasured in this audit | Define event and privacy contracts before recruitment |
| P2 | Legacy events/events/ path | Renaming can break clients. Inventory consumers and add compatibility tests first |

The source ledger has 1,987 rows in review-related categories. Prioritize pilot relevance over processing the entire backlog before learning from users.
