#!/bin/sh
# Run only on a provisioned deployment host, with an approved revision.
set -eu
cd "$(dirname "$0")/.."
test -s .private/tls/fullchain.pem && test -s .private/tls/privkey.pem || exit 1
echo "${REVISION:?}" | grep -Eq '^[0-9a-f]{40}$'
stack() {
    docker compose -f compose.yaml -f compose.prod.yaml -f compose.release.yaml "$@"
}
stack config -q
stack pull backend frontend
if test -n "$(stack ps -q postgres)"; then
    stack run --no-deps --rm -T --entrypoint sh backup /backup.sh
fi
stack up -d --no-build --wait --wait-timeout 240
