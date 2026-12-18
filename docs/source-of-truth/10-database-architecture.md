# 10 · Database Architecture

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](09-infrastructure.md) · [Next](11-data-sources.md)

**VERIFIED locally on 2026-12-19.** PostgreSQL 17.12 reported 38 base tables in the current schema and 34 Django migration records. The running backend reported no pending migrations and no model changes. Four named catalog constraints were present. Other relationships below reflect model declarations.

```mermaid
erDiagram
  USER ||--o| BUSINESS : submits
  BUSINESS ||--o{ CLAIM : files
  LOCATION ||--o{ CLAIM : concerns
  LOCATION o|--o{ LOCATION_SOURCE : canonical
  LOCATION ||--o{ EVENT : hosts
  EVENT ||--o{ RATING : receives
  PLAN ||--o{ PLAN_LOCATION : orders
  LOCATION ||--o{ PLAN_LOCATION : anchors
  LOCATION ||--o| RESERVATION_SETTINGS : configures
  LOCATION ||--o{ SLOT : offers
  EVENT o|--o{ SLOT : scopes
  SLOT ||--o{ RESERVATION : allocates
  USER ||--o{ RESERVATION : requests
  RESERVATION ||--o{ STATUS_HISTORY : records
  RESERVATION ||--o{ MESSAGE : contains
```

The diagram shows selected domain relationships. Slot means ReservationTimeSlot. [Catalog models](../../backend/core/search/models.py) enforce location_price_order, valid_location_coords, location_known_status and unique_location_origin. LocationSource has a separate optional one-to-one source_location and a many-to-one canonical link.

[Booking models](../../backend/core/reservations/models.py) enforce unique location/date/start, a per-user retry key, one history entry per reservation and status, and a message retry key scoped to reservation and sender. Indexes support expiry and customer history. [Account models](../../backend/core/accounts/models.py) separate verified contacts, challenges, profiles and sessions.

For a schema change, review the generated migration, run migrate --plan against the target, test forward and recovery paths on a copy, then compare counts, foreign keys and sequences. See [database](../DATABASE.md) and [migration](../DATA_MIGRATION.md). The historical 37 transferred tables and current 38 base tables use different counting scopes.
