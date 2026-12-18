# 07 · Technology Stack

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](06-system-architecture.md) · [Next](08-repository-structure.md)

Versions observed on 2026-12-19. Python packages were queried in the running backend. Client packages were compared between the lockfile and the host installation. The installed frontend dependency tree does not identify a deployed bundle.

| Layer | Declared | Observed | Responsibility |
|---|---|---|---|
| Python | 3.13-slim | 3.13.18 | Backend runtime |
| Django / DRF | 5.2.20 / 3.18.3 | Same | ORM, admin and HTTP API |
| Gunicorn | >=23, <30 | 27.0.1 | WSGI server |
| psycopg | 3.3.10 | 3.3.10 | PostgreSQL driver |
| Celery | 5.7.0 | 5.7.0 in backend | Maintenance tasks |
| PostgreSQL | 17-alpine | 17.12 | Relational storage |
| Redis | 7.4-alpine | 7.4.9 server, 8.2.1 Python client | Queue and cache |
| Node | 24-bookworm-slim | Build runtime unverified | Frontend build |
| React / Router | ^19.2.9 / ^7.18.8 | 19.2.9 / 7.18.8 | UI and routing |
| TypeScript / Vite | `~5.9.3` / ^7.3.8 | 5.9.3 / 7.3.8 | Type checks and bundling |
| Vitest | ^4.1.12 | 4.1.12 | UI tests |
| Nginx | stable-alpine | 1.30.9 | Static serving and proxy |

[Base pins](../../backend/requirements.txt) include SimpleJWT 5.5.1, PyJWT 2.15.1, drf-spectacular 0.30.0, Pillow 13.0.0 and openpyxl 3.1.5. [PostgreSQL](../../backend/requirements-postgres.txt), [container](../../backend/requirements-container.txt) and [audit tools](../../backend/requirements-dev.txt) extend them. [Playwright](../../e2e/package.json) declares ^1.66.0.

Check [backend](../../backend/Dockerfile) and [frontend](../../frontend/Dockerfile) images, [client manifest](../../frontend/package.json), [lock](../../frontend/package-lock.json), [Compose](../../compose.yaml) and [monitoring tags](09-infrastructure.md) together during upgrades. Floating image tags and the Gunicorn range allow rebuild drift.
