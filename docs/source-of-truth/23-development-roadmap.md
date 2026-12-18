# 23 · Development Roadmap

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](22-development-history.md) · [Next](24-technical-debt.md)

## Baseline and dependencies

[History](22-development-history.md) records the delivered phases. Engineering progressed from Django and React to identity, catalog reconciliation, transactional reservations, PostgreSQL transfer, Compose, CI and monitoring. Data ingestion exists but review is PARTIAL. The product supports manual planning. Field validation and production readiness remain UNKNOWN.

```mermaid
flowchart TD
  E1[Restore local jobs] --> E2[Validate target deployment]
  D1[Audit origins] --> D2[Curate pilot inventory]
  P1[Select audience and city] --> D2
  P1 --> P2[Observe discovery and planning]
  D2 --> P2
  E2 --> P2
  D2 --> O[Onboard operators]
  O --> B[Booking trial]
  E2 --> B
  P2 --> G[Review pilot evidence]
  B --> G
  G --> S[Decide expansion]
```

All phases below are PROPOSED. No dates, budgets or approvals are implied. The booking branch applies only when bookings are in pilot scope. For each phase, attach its eventual commit and evidence to the change record.

## Engineering

| Phase and objective | Dependency and deliverable | Acceptance evidence and risk |
|---|---|---|
| E1 Recover recurring work | [Local state](09-infrastructure.md). Diagnose worker, beat and Grafana exits | Two successive scheduled runs, queue progress and a working dashboard. Repeated exits block confidence |
| E2 Establish deployment readiness | E1, host, delivery provider and test recipients. Configure HTTPS, secrets, backups and alerts | Verify account recovery, real delivery, restore, rollback and alert receipt. Local tests alone miss provider failures |
| E3 Validate capacity | E2 and expected traffic profile. Exercise concurrent booking and search | Record latency, errors and database connections under repeatable load. Size resources from measurements |
| E4 Scale selectively | E3 and pilot evidence. Address the observed bottleneck | Compare the same workload before and after the change and retain a rollback path |

## Data

| Phase and objective | Dependency and deliverable | Acceptance evidence and risk |
|---|---|---|
| D1 Inventory and classification | [Source ledger](11-data-sources.md). Review rights, duplicates and origin counts | Reconcile totals and isolate test data. Avoid merging distinct branches of a venue |
| D2 Curate and enrich | D1 and P1. Check location, hours, prices, photos and ownership | Each pilot entry has review evidence, known units and an accountable reviewer |
| D3 Maintain freshness | D2. Define recheck dates, correction flow and feed contracts | Demonstrate a corrected record, stale-data report and reversible dry run before automating updates |

## Product

| Phase and objective | Dependency and deliverable | Acceptance evidence and risk |
|---|---|---|
| P1 Define pilot | Agree audience, city, categories and booking scope | Written inclusion criteria, support owner and success measures |
| P2 Validate discovery | E2, D2 and [measurement plan](25-metrics-observability.md). Test mobile search, saves, planning and sharing | Participants complete the journey unaided. Record failures and accessibility issues |
| P3 Validate fulfillment | E2, D2 and participating operators. Provide real inventory and response rules | Trace confirmation, cancellation, expiry and outcome with correct capacity |
| P4 Decide limited launch | P2, applicable P3 and E3. Review feedback, reliability and repeat use | Record release or deferral decision with unresolved risks and rollback criteria |
| P5 Evaluate expansion | P4 and evidence of unmet needs | Test personalization, new cities or monetization independently before committing engineering effort |
