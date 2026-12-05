#!/bin/sh
# go.sh "V1 V2 ..." [extra args]: every listed variant, the four positions in parallel (one process a position),
# logs in .cache/bakeoff/logs/. Restartable: units on disk are skipped.
cd "$(dirname "$0")/../../.." || exit 1
mkdir -p .cache/bakeoff/logs
V="$1"; shift
for p in ${POSITIONS:-QB RB WR TE}; do
  ( for v in $V; do .cache/venv/bin/python scripts/dev/bakeoff/run.py "$v" --pos "$p" "$@" >> ".cache/bakeoff/logs/${v}_${p}.log" 2>&1 || echo "FAILED $v $p" >> .cache/bakeoff/logs/failed.log; done ) &
done
wait
