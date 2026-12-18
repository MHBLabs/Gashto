# Gashto · Source of Truth v2

**English project reference · 2026-12-19 · application baseline `55aa5d4`**

Gashto is a Persian RTL web app for finding places and events, planning group outings, saving ideas, booking available capacity and sharing experiences. Approved operators manage venues, time slots and requests. This edition describes the local repository and a dated local Compose inspection. Production status is **UNKNOWN**.

## Start here

- **Continuing development?** Read [repository structure](docs/source-of-truth/08-repository-structure.md), [governance](docs/source-of-truth/26-development-governance.md) and [agent guidance](docs/source-of-truth/27-ai-development-guidelines.md). Use the [README](README.md) for setup.
- **Planning a pilot?** Choose the audience and catalog first. Treat operator fulfillment as a separate readiness decision. See the [roadmap](docs/source-of-truth/23-development-roadmap.md).
- **Investigating reliability?** Recheck worker, beat and Grafana before changing domain logic. Follow [operations](docs/source-of-truth/20-operations-recovery.md) and [next steps](docs/source-of-truth/28-next-development-steps.md).

## Decision snapshot

| Area | Evidence on 2026-12-19 | What it means |
|---|---|---|
| Product | IMPLEMENTED in code | Search, manual plans, public events, private saves, reservations, business applications, travelogues and notifications have executable paths |
| Catalog | VERIFIED in local PostgreSQL | 125 places, 124 approved, 121 eligible after alias suppression, zero marked verified. Select and validate a pilot subset |
| Provenance | VERIFIED locally | 2,493 origins. 1,792 REVIEW rows, or 1,987 including synthetic and invalid records |
| Booking | VERIFIED locally | Zero slots and reservations. Joining an event or making a plan does not reserve capacity |
| Runtime | VERIFIED locally | Web, API, database, cache and backup were healthy. Worker and beat exited 137 and Grafana exited 128. Cause unknown |
| Validation | VERIFIED locally | Django system and migration checks passed. Full regression results come from earlier reports |
| Launch | PARTIAL | External OTP delivery, target recovery, monitoring and real operator fulfillment still need evidence |

## Architecture and data flow

React 19.2.9 and TypeScript 5.9.3 use a same-origin API. Nginx serves the client and forwards requests to Gunicorn, Django 5.2.20 and DRF 3.18.3. PostgreSQL 17.12 holds business data. Celery 5.7.0 uses Redis 7.4.9 for scheduled work. These are local observations from different layers. See [stack evidence](docs/source-of-truth/07-technology-stack.md) for their scope.

```mermaid
flowchart LR
  Client[React browser] --> Web[Nginx]
  Web --> API[Django API]
  API --> DB[(PostgreSQL)]
  API --> Cache[(Redis)]
  Scheduler[Celery beat] --> Cache
  Cache --> Worker[Celery worker]
  Worker --> DB
  Sources[Legacy inputs] --> Import[Reconciliation]
  Import --> Ledger[Private provenance]
  Ledger --> Review[Human review]
  Review --> DB
```

The diagram shows configured dependencies. The [infrastructure snapshot](docs/source-of-truth/09-infrastructure.md) distinguishes running and stopped services.

## Contents


### Project and scope

- [01 · Project Identity](docs/source-of-truth/01-project-identity.md)
- [02 · Vision & Mission](docs/source-of-truth/02-vision-mission.md)
- [03 · Scope & Boundaries](docs/source-of-truth/03-scope-boundaries.md)
- [04 · Core Principles](docs/source-of-truth/04-core-principles.md)
- [05 · Current State](docs/source-of-truth/05-current-state.md)

### Engineering foundation

- [06 · System Architecture](docs/source-of-truth/06-system-architecture.md)
- [07 · Technology Stack](docs/source-of-truth/07-technology-stack.md)
- [08 · Repository Structure](docs/source-of-truth/08-repository-structure.md)
- [09 · Infrastructure](docs/source-of-truth/09-infrastructure.md)
- [10 · Database Architecture](docs/source-of-truth/10-database-architecture.md)

### Data and domain

- [11 · Data Sources](docs/source-of-truth/11-data-sources.md)
- [12 · Data Pipeline](docs/source-of-truth/12-data-pipeline.md)
- [13 · Data Quality & Provenance](docs/source-of-truth/13-data-quality-provenance.md)
- [14 · Domain Model & Business Rules](docs/source-of-truth/14-domain-business-rules.md)

### Interfaces and operations

- [15 · API Reference](docs/source-of-truth/15-api-reference.md)
- [16 · Frontend & UX](docs/source-of-truth/16-frontend-ux.md)
- [17 · Background Services](docs/source-of-truth/17-background-services.md)
- [18 · Security & Privacy](docs/source-of-truth/18-security-privacy.md)
- [19 · Testing & Validation](docs/source-of-truth/19-testing-validation.md)
- [20 · Operations & Recovery](docs/source-of-truth/20-operations-recovery.md)

### Decisions and direction

- [21 · Architecture Decisions](docs/source-of-truth/21-architecture-decisions.md)
- [22 · Development History](docs/source-of-truth/22-development-history.md)
- [23 · Development Roadmap](docs/source-of-truth/23-development-roadmap.md)
- [24 · Known Limitations & Technical Debt](docs/source-of-truth/24-technical-debt.md)
- [25 · Metrics & Observability](docs/source-of-truth/25-metrics-observability.md)

### Development and handoff

- [26 · Development Governance](docs/source-of-truth/26-development-governance.md)
- [27 · AI Development Guidelines](docs/source-of-truth/27-ai-development-guidelines.md)
- [28 · Next Development Steps](docs/source-of-truth/28-next-development-steps.md)
- [29 · Document Maintenance](docs/source-of-truth/29-document-maintenance.md)

## Specialized references

These existing guides retain their original language and detailed procedures.

| Topic | Guides |
|---|---|
| System and contracts | [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Reservation design](docs/RESERVATION_DESIGN.md) |
| Persistence | [Database](docs/DATABASE.md) · [Data migration](docs/DATA_MIGRATION.md) |
| Operations | [Docker](docs/DOCKER.md) · [Deployment](docs/DEPLOYMENT.md) · [Monitoring](docs/MONITORING.md) |
| Assurance | [Security](docs/SECURITY.md) · [Testing](docs/TESTING.md) |
| History | [Changelog](docs/CHANGELOG.md) · [Progress](docs/PROGRESS.md) |

## How to resolve differences

Check the target environment for runtime facts, repository code and tests for implementation, and recorded decisions for intent. Preserve dates when sources disagree. Local image tags alone do not prove source revision. Proposed pilot stages carry no release commitment. Refresh the affected chapters and this snapshot using the [maintenance rules](docs/source-of-truth/29-document-maintenance.md).
