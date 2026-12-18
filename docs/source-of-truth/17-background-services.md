# 17 · Background Services

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](16-frontend-ux.md) · [Next](18-security-privacy.md)

[Celery configuration](../../backend/core/core/jobs.py) registers a maintenance task with an allowlist. Beat schedules commands through Redis. The worker runs each command, then stores a cache marker for three times its interval.

```mermaid
flowchart LR
  B[Beat] --> R[(Redis broker)]
  R --> W[Worker]
  W --> E[Expire pending holds]
  W --> N[Dispatch notifications]
  W --> A[Purge auth data]
  W --> S[Clear sessions]
  W --> H[Cache heartbeat]
```

| Command | Interval | Impact of interruption |
|---|---:|---|
| expire_reservations | 60 s | Holds may remain pending until cleanup or another booking attempt on the slot |
| dispatch_notifications | 60 s | Delivery can lag behind recorded changes |
| purge_auth | 3,600 s | Temporary authentication records accumulate |
| clearsessions | 86,400 s | Expired session records accumulate |

The daily backup loop runs in a separate container. Catalog reconciliation is manual. At inspection both beat and worker had exited with 137. Check service state, queue depth, recent markers and one controlled end-to-end job before reporting recovery. A cache marker establishes completion of the command, not receipt by an external recipient.
