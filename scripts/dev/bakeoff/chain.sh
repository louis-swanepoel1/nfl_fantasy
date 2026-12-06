#!/bin/sh
# chain.sh POS "V1 V2 ..." [WAIT_FILE] [FLAG]: one position's variants in turn, after WAIT_FILE exists (an earlier
# batch's last unit; "" for none). FLAG: --weekly. Restartable: units on disk are skipped.
cd "$(dirname "$0")/../../.." || exit 1
mkdir -p .cache/bakeoff/logs
if [ -n "$3" ]; then until [ -f "$3" ]; do sleep 30; done; fi
for v in $2; do
  .cache/venv/bin/python scripts/dev/bakeoff/run.py "$v" --pos "$1" $4 >> ".cache/bakeoff/logs/${v}_$1.log" 2>&1 || echo "FAILED $v $1" >> .cache/bakeoff/logs/failed.log
done
echo "chain $1 done: $2" >> .cache/bakeoff/logs/chains.log
