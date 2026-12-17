#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname gashto <<'SQL'
\getenv appkey DB_APP_KEY
CREATE ROLE gashto LOGIN PASSWORD :'appkey';
ALTER DATABASE gashto OWNER TO gashto;
SQL
