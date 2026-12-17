#!/bin/sh
set -eu
umask 077
dir=$(mktemp -d "/backups/$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
pg_dump -Fc -f "$dir/db.dump"
pg_restore -l "$dir/db.dump" >/dev/null
tar czf "$dir/media.tar.gz" -C /media .
cd "$dir"
sha256sum db.dump media.tar.gz > SHA256SUMS
touch READY
if [ -d /status ]; then touch /status/last_success; fi
echo "Backup complete"
