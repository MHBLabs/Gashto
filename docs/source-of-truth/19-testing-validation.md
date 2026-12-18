# 19 · Testing & Validation

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](18-security-privacy.md) · [Next](20-operations-recovery.md)

| Evidence | Scope | Result |
|---|---|---|
| VERIFIED 2026-12-19 | Local running backend | manage.py check reported zero issues |
| VERIFIED 2026-12-19 | Backend against local PostgreSQL | migrate --check exited 0 and makemigrations --check --dry-run found no changes |
| VERIFIED 2026-12-19 | Read-only aggregates and metadata | [Database](10-database-architecture.md) and [catalog](13-data-quality-provenance.md) |
| TESTED previously | [Docker report](../TESTING.md) | 45 PostgreSQL tests, 14 frontend tests and two browser runs passed |
| UNKNOWN | Current release and production | No fresh complete suite, load run, restore rehearsal or real OTP delivery in this documentation audit |

## Reproduce for a code change

Follow [CI](../../.github/workflows/ci.yml) in a disposable checkout with test settings. Run Django checks and tests from backend/core. In frontend run npm ci, npm run lint, npm run typecheck, npm test, npm run build and npm audit --audit-level=high. Use [test Compose](../../compose.test.yaml) for isolated integration coverage.

Review [concurrent reservations](../../backend/core/reservations/tests.py), [identity](../../backend/core/accounts/tests.py), [client retries](../../frontend/src/services/api.test.ts) and [browser journeys](../../e2e/journeys.spec.cjs) when changing their contracts. Record the revision, environment, commands, totals and failures. Recheck failures before upgrading evidence status.
