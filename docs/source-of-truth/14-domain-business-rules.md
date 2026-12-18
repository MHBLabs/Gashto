# 14 · Domain Model & Business Rules

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](13-data-quality-provenance.md) · [Next](15-api-reference.md)

A Location represents a venue. A Business is an application associated with a user. A Claim requests control over an existing location. Ordinary managers need an approved business and ownership of an approved location. Staff have a separate path in [manager_locations](../../backend/core/reservations/services.py).

[Plans](../../backend/core/plans/views.py) contain 2–30 ordered stops of 1–1,440 minutes each for 1–200 people. Each cost bound sums the corresponding location prices and multiplies by party size. A missing bound makes that estimate unknown. A plan or event join allocates no seats. [Travelogues](../../backend/core/travelogues/views.py) target one location or event and disallow future experience dates.

```mermaid
stateDiagram-v2
  [*] --> PENDING : manual
  [*] --> CONFIRMED : automatic
  PENDING --> CONFIRMED
  PENDING --> CANCELLED
  PENDING --> REJECTED
  PENDING --> EXPIRED
  CONFIRMED --> COMPLETED
  CONFIRMED --> NO_SHOW
  CONFIRMED --> CANCELLED
```

```mermaid
sequenceDiagram
  participant C as Customer
  participant A as API
  participant D as PostgreSQL
  C->>A: Slot, guests, target and retry key
  A->>D: Lock customer and look up retry key
  alt Same request already stored
    D-->>A: Existing reservation
  else New request
    A->>D: Lock venue and slot, validate and expire holds
    alt Capacity available
      A->>D: Allocate guests and record status atomically
      A-->>C: New reservation
    else Capacity unavailable
      A-->>C: Conflict
    end
  end
```

The [reservation service](../../backend/core/reservations/services.py) rejects reuse of a key with a different slot, guest count, note or target. It validates operating hours, closed dates, blocked slots, advance limits and party size before allocation. The slot update requires enough remaining capacity. Managers cannot reduce capacity below occupancy.

A pending booking occupies capacity immediately. The hold ends at the earlier of slot start and the configured deadline (default 15 minutes). Confirmation does not charge capacity twice. Only rejection, cancellation and expiry release capacity. Customers must cancel before both applicable cutoffs. Managers give a reason for rejection or cancellation. Completion and no-show require the start time to have arrived. See [reservation design](../RESERVATION_DESIGN.md).
