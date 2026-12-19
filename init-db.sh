#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname scout --set=pwd="$SCOUT_PASSWORD" <<'SQL'
CREATE ROLE scout LOGIN PASSWORD :'pwd';
GRANT CONNECT ON DATABASE scout TO scout;
GRANT USAGE, CREATE ON SCHEMA public TO scout;
SQL
