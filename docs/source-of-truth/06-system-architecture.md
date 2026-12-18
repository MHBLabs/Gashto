# 06 · System Architecture

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](05-current-state.md) · [Next](07-technology-stack.md)

The browser uses one public origin. Nginx serves the compiled client and forwards API traffic. Django handles identity, authorization and domain writes. PostgreSQL owns durable business state. Redis supports caching and the Celery broker.

```mermaid
flowchart LR
  V[Visitor] --> G[Gashto]
  C[Customer] --> G
  M[Venue operator] --> G
  S[Reviewer] --> G
  G -. Configured delivery .-> P[Email or SMS provider]
  L[Legacy datasets] --> I[Operator import]
  I --> G
```

```mermaid
flowchart TB
  Browser --> N[Nginx]
  N --> SPA[React assets]
  N --> API[Gunicorn and Django REST Framework]
  API --> Auth[CookieJWT and permissions]
  Auth --> Domain[Views and domain services]
  Domain --> PG[(PostgreSQL)]
  Domain --> Media[Controlled media]
  API --> Redis[(Redis)]
  Beat --> Redis
  Redis --> Worker
  Worker --> PG
```

## Request and data flow

```mermaid
flowchart LR
  Q[Search filters] --> V[Validate query]
  V --> A[Approved records]
  A --> D[Suppress matched aliases]
  D --> F[Filter and paginate]
  F --> R[Public representation]
  R --> B[Browser]
  B --> W[Authenticated save]
  W --> U[(User-scoped saved items)]
```

Follow [URL wiring](../../backend/core/core/urls.py), [search filters](../../backend/core/search/views.py) and [private saved targets](../../backend/core/saved/views.py). The [architecture guide](../ARCHITECTURE.md) retains the original design context. The diagrams describe intended paths, including services that were stopped locally.
