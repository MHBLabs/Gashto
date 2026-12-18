# 12 · Data Pipeline

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](11-data-sources.md) · [Next](13-data-quality-provenance.md)

Reconciliation is operator-driven. Celery has no scheduled catalog ingestion in [jobs.py](../../backend/core/core/jobs.py).

```mermaid
flowchart TD
  A[Existing locations] --> C[Normalize identity keys]
  B[Read-only SQLite and XLSX] --> C
  C --> D[Classify and find candidates]
  D --> E{Decision}
  E --> F[Retain or link canonical]
  E --> G[Duplicate reference]
  E --> H[Review invalid or synthetic]
  F --> I[Inspect dry run]
  G --> I
  H --> I
  I --> J[Authorized atomic batch]
  J --> K[(Private provenance)]
  K --> L[Human review]
  L --> M[Approved catalog]
```

1. From the configured local backend with the expected sibling input tree, use `python manage.py import_locations --dry-run`. A container with only the application mounted may lack these inputs.
2. [Matching](../../backend/core/search/matching.py) indexes names, phones and nearby coordinate cells. It compares corroborating evidence such as address similarity. Multiple candidates require review.
3. [The command](../../backend/core/search/management/commands/import_locations.py) rejects changed values under an existing source identity. Inspect counts and exceptions before approving any write. Unverified exports do not automatically become public places or confer ownership.
4. An authorized `--apply` uses a transaction. Preserve the batch identifier privately, verify references and compare visibility counts. Selected synthetic targets can move to pending.
5. The `--rollback BATCH_UUID` path refuses reviewed or referenced rows under its guards. Reconcile those manually. No import or rollback ran in this audit.
