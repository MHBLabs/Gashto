# 20 · Operations & Recovery

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](19-testing-validation.md) · [Next](21-architecture-decisions.md)

Use the [README](../../README.md) for a new installation. Run these commands from the repository root in an authorized local environment. Startup may apply migrations and launch scheduled tasks. Check the target and backup first.

```powershell
docker compose config -q
docker compose up -d --build --wait --wait-timeout 240
docker compose ps -a
docker compose -f compose.yaml -f compose.monitor.yaml ps -a
```

Check the web root and /api/search/locations/ on loopback 8088. Use `docker compose stop` for the base stack or include the same monitoring files used at startup to stop the combined stack. Preserve volumes.

```mermaid
flowchart LR
  DB[(PostgreSQL)] --> D[Custom dump]
  Media --> T[Media archive]
  D --> H[Checksums and READY marker]
  T --> H
  H --> V[Verify checksum and archive listing]
  V --> R[Temporary database restore]
  R --> C[Count checks and cleanup]
```

[Backup](../../infrastructure/backup.sh) runs at service start and then after 86,400-second sleeps. The health check looks for a recent READY marker. In an authorized environment, [verify-backup.ps1](../../scripts/verify-backup.ps1) runs [a restore rehearsal](../../infrastructure/restore-test.sh) using a temporary database. It lists the media archive without restoring an active media directory.

**Incident recovery.** Pause writers, preserve the current state, verify the chosen backup, restore database and media into an isolated target, reconcile references and smoke-test before cutover. Keep the prior target available for rollback. Confirm job execution and operator approval before reopening writes. Recovery time and off-host durability are unverified. See [Docker](../DOCKER.md), [deployment](../DEPLOYMENT.md) and [transfer](../DATA_MIGRATION.md).
