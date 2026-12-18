# 13 · Data Quality & Provenance

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](12-data-pipeline.md) · [Next](14-domain-business-rules.md)

## Local reconciliation on 2026-12-19

| Decision | Rows | Interpretation |
|---|---:|---|
| EXISTING | 120 | Retained target |
| MATCH | 3 | Corroborated link |
| REVIEW | 1,792 | Requires review |
| DUPLICATE | 383 | Repeated representation |
| SYNTHETIC | 192 | Test-like origin |
| INVALID | 3 | Failed classification |
| Total | 2,493 | All provenance rows |

No row had reviewed_at set. The importer defines its broader review queue as REVIEW + SYNTHETIC + INVALID, or **1,987** rows. Do not equate this with the 1,792 REVIEW decisions or with the number of unique places.

There were 125 location rows, 124 approved and one pending. All had both price bounds populated. None had is_verified set. Approval controls visibility. A false verification flag alone cannot establish whether anyone visited a venue. The [search predicate](../../backend/core/search/views.py) excludes three matched targets with approved canonical records, leaving **121** before optional filters.

## Reproduce without private fields

Alias suppression applies to the discovery list. Approved detail URLs remain addressable to preserve existing links. This count does not measure live venue availability.

```sql
BEGIN READ ONLY;
SELECT count(*) AS eligible_locations
FROM search_location AS l
WHERE l.moderation_status = 'APPROVED'
  AND NOT EXISTS (
    SELECT 1 FROM search_locationsource AS s
    JOIN search_location AS t ON t.id = s.canonical_id
    WHERE s.source_location_id = l.id AND s.decision = 'MATCH'
      AND t.moderation_status = 'APPROVED'
  );
SELECT decision, count(*), count(reviewed_at)
FROM search_locationsource GROUP BY decision;
SELECT moderation_status, count(*), count(*) FILTER (WHERE is_verified)
FROM search_location GROUP BY moderation_status;
ROLLBACK;
```

**Proposed correction policy.** Confirm address, operating hours, coordinates, price units and permission to use photos. Record reviewer, timestamp, evidence and correction in the restricted review system. Retain the origin link. Recount visible locations after merges and check existing events and plans.
