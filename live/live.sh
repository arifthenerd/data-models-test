#!/usr/bin/env bash
# Records the live SQLite shell sessions the V12 video shows (each a util-linux `script`
# recording like record.sh's takes): the sqlite3 command line on the same seeded data set.
# <take>.cmd is the command, <take>.out the output exactly as printed, <take>.tm its timing.
# Usage: bash live.sh   (from this folder; builds ../out, records, removes ../out)
set -euo pipefail
cd "$(dirname "$0")"
L=$PWD
take() {  # take <name> <command>, run inside the data folder
  echo "\$ $2" >"$L/$1.cmd"
  (cd ../out && script -q -e --log-timing "$L/$1.tm" --log-out "$L/$1.out" -c "$2" </dev/null >/dev/null)
}
rm -rf ../out && mkdir -p ../out
{ date -Is; uptime; sqlite3 --version; } >when.txt
(cd .. && python3 -I models.py out 100000 >/dev/null)
(cd .. && python3 -I ask.py all reset --db out) >reset.txt </dev/null
cp sql/*.sql ../out/
take people "sqlite3 -echo -header -column rel.db < people.sql"
take dana-rel "sqlite3 -echo -header -column rel.db < dana-rel.sql"
take dana-doc "sqlite3 doc.db < dana-doc.sql | python3 -m json.tool"
take dana-graph "sqlite3 -echo -header -column graph.db < dana-graph.sql"
take names "sqlite3 -echo -column rel.db < names.sql"
take plan-rel "sqlite3 -echo rel.db < plan-rel.sql"
take plan-doc "sqlite3 -echo doc.db < plan-doc.sql"
take plan-graph "sqlite3 -echo graph.db < plan-graph.sql"
take hops "sqlite3 -echo -header -column rel.db < hops.sql"
take rename-rel "sqlite3 -echo -column rel.db < rename-rel.sql"
take rename-graph "sqlite3 -echo -column graph.db < rename-graph.sql"
take rename-doc "sqlite3 -echo -column doc.db < rename-doc.sql"
{ date -Is; uptime; } >>when.txt
rm -rf ../out
