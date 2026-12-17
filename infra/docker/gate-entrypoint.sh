#!/bin/sh
# DB_HOST: the database address.  S3_HOSTS: space-separated host names the proxy may reach.
# DB_PORT, DB_LISTEN and PROXY_PORT default to 5432, 5432 and 8888 (they exist so the script can be tested).
set -eu
: "${DB_HOST:?DB_HOST is required}"
: "${S3_HOSTS:?S3_HOSTS is required}"

conf=/tmp/tinyproxy.conf
allow=/tmp/allowed-hosts
: > "$allow"
for host in $S3_HOSTS; do
  # An exact host name, as an anchored pattern with its dots escaped.
  printf '^%s$\n' "$(printf '%s' "$host" | sed 's/\./\\./g')" >> "$allow"
done
cat > "$conf" <<CONF
Port ${PROXY_PORT:-8888}
Listen 0.0.0.0
Timeout 60
PidFile "/tmp/tinyproxy-${PROXY_PORT:-8888}.pid"
Syslog Off
MaxClients 20
ConnectPort 443
Filter "$allow"
FilterExtended Yes
FilterDefaultDeny Yes
DisableViaHeader Yes
CONF

socat "TCP-LISTEN:${DB_LISTEN:-5432},fork,reuseaddr" "TCP:$DB_HOST:${DB_PORT:-5432}" &
exec tinyproxy -d -c "$conf"
