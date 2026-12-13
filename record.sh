#!/usr/bin/env bash
# Records every terminal the video shows, three times (run-4 to run-6), on a quiet machine.
# Each take is a util-linux `script` recording: <take>.out is the output exactly as printed,
# <take>.tm the time of each chunk of it. Usage: bash record.sh 4 5 6
set -euo pipefail
cd "$(dirname "$0")"
take() {  # take <run dir> <name> <command>
  echo "\$ $3" >"$1/$2.cmd"
  script -q -e --log-timing "$1/$2.tm" --log-out "$1/$2.out" -c "$3" </dev/null >/dev/null
}
for n in "$@"; do
  d="run-$n"
  rm -rf "$d" out && mkdir -p "$d" out
  { date -Is; uptime; } >"$d/when.txt"
  take "$d" build "python3 -I models.py out 100000"
  cp out/log.txt "$d/log.txt" && cp out/results.json "$d/results.json"
  python3 -I ask.py all reset >"$d/reset.txt" </dev/null
  for q in profile worked_at near_rust; do
    for m in rel doc graph; do take "$d" "$q-$m" "python3 -I ask.py $m $q"; done
  done
  take "$d" index "python3 -I ask.py graph index"
  take "$d" worked_at-graph-indexed "python3 -I ask.py graph worked_at"
  take "$d" rename "python3 -I ask.py all rename"
  { date -Is; uptime; } >>"$d/when.txt"
done
rm -rf out
