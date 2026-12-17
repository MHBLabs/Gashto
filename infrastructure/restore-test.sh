#!/bin/sh
set -eu
dir=$(find /backups -name READY | sort | tail -1)
test -n "$dir"
cd "$(dirname "$dir")"
sha256sum -c SHA256SUMS
tar tzf media.tar.gz >/dev/null
db="restore_$(date +%s)_$$"
createdb -O gashto "$db"
trap 'dropdb "$db"' EXIT
pg_restore --exit-on-error --single-transaction --role=gashto --no-owner --dbname="$db" db.dump
psql -d "$db" -Atc 'SELECT count(*) FROM search_location; SELECT count(*) FROM search_locationsource; SELECT count(*) FROM auth_user;'
