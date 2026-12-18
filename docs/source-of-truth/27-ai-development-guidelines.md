# 27 · AI Development Guidelines

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](26-development-governance.md) · [Next](28-next-development-steps.md)

## Start a task

1. Read [AGENTS.md](../../AGENTS.md), the [main reference](../../SOURCE_OF_TRUTH.md) and applicable local instructions. Check `git status -sb` and `git log -1 --oneline`. Preserve unrelated changes.
2. Identify the target environment and user goal. Treat proposals as proposals. Verify drift in code, tests and safe runtime observations.
3. Trace the relevant [module](08-repository-structure.md), API consumer, permissions, model constraints and dependent jobs. For example, changing a hold affects creation, expiry, cancellation, notifications, UI and concurrency tests.

## Work safely

Use isolated test records. Keep secrets, identifiers, private logs, database dumps and raw exports out of prompts and patches. Use selected configuration keys and aggregate queries. Do not seed, flush, migrate, restart or deploy a shared environment as a side effect of reading documentation.

## Hand off

Update [affected documents](29-document-maintenance.md). Report the branch, base and resulting commit, changed behavior, tests run and skipped, risks, rollback and next dependency. Distinguish a local commit from a pushed or merged revision. Follow the user's approval boundary for publishing changes.
