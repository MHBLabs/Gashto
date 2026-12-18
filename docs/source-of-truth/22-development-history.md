# 22 · Development History

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](21-architecture-decisions.md) · [Next](23-development-roadmap.md)

The sequence follows Git author dates in the local repository. Commits establish when code entered history. They cannot establish production deployment.

| Date | Milestone | Commits |
|---|---|---|
| 2025-09-08 | Initial Django structure and location approval | c3ec600, 1556017 |
| 2025-10-22 | Early application and frontend work | adf24e9, 1ba76e1, 6fbf6f8 |
| 2026-07-02 | Dependencies, migrations, API permissions and React integration | 2b6985d, 530a89c, 9c46da3 |
| 2026-12-17 | Local data safeguards, authentication and contact verification | 44ad3bf, 21d76c2 |
| 2026-12-17 | Catalog consolidation, claims and slot reservations | 7ad6e1f, a2084cc |
| 2026-12-17 | Domain API integration, Persian UI and browser tests | c1e3a29, 1561d4b, c66ea7c |
| 2026-12-17 | Transactional transfer, Compose and release packaging | 6435552, c78f16a, a019a32 |
| 2026-12-17 | Technical guides, connection reuse, monitoring and benchmarks | 1b97e19, 9f523e7, 66b595e, 6d80432 |
| 2026-12-19 | Initial modular reference | 55aa5d4 |

For a specific decision, use `git show --stat <commit>` and compare [changelog](../CHANGELOG.md), [progress](../PROGRESS.md) and [decision notes](21-architecture-decisions.md). Legacy MVP briefs described automatic suggestions and swiping. The current [plan serializer](../../backend/core/plans/views.py) implements user-selected stops.
