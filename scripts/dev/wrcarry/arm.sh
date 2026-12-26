#!/bin/bash
# arm.sh: the WR carry-over share's stage-2 arm ON (reports/wr_carryover_share.md, Stage 2). Offline after the raw
# cache is filled; nothing is written outside ARMS/<name>. Mirrors scripts/dev/splitr4/arm.sh `make` (that one's
# make rewrites SHARE_SPLIT_*, so it is not called) and calls its `store` and `wf` as they are.
#   arm.sh rows  DIR ON|OFF          # a code copy of this tree's HEAD (ON: model.WR_CARRY_ON = True and
#                                    # own_model.FIELDS_VERSION = 21) with RAW's cache, and matrix rows 2020-2026 W$WEEK
#   arm.sh make  NAME                # the ON arm: HEAD with the switch on at FIELDS_VERSION 21, BASE's cache, rows
#                                    # composed by splitr4/rows.py: OFF_ROWS elsewhere, ON_ROWS at WR (2026), packs
#                                    # moved by (on - off) at WR only (PACKS: packs that do not carry this change)
#   arm.sh store NAME | wf NAME POS [SEED]     # splitr4/arm.sh store / wf, unchanged
# Env: BASE, ARMS, OLDWF, LEDGER_DIR, SEASON, WEEK (as splitr4/arm.sh), RAW (a cache of raw files), LEAGUE (the
# league's JSON, so the rows build makes no call), OFF_ROWS, ON_ROWS (caches holding matrix_rows_*), PACKS.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); TREE=$(cd "$HERE/../../.." && pwd)
P=${BASE:?}/.cache/venv/bin/python
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
switch_on() {
  sed -i 's/^WR_CARRY_ON = False/WR_CARRY_ON = True/' "$1/scripts/model.py"
  sed -i 's/^FIELDS_VERSION = 20 /FIELDS_VERSION = 21 /' "$1/scripts/own_model.py"
  grep -n "^WR_CARRY_ON\|^FIELDS_VERSION =" "$1/scripts/model.py" "$1/scripts/own_model.py"
}
cmd=$1
case $cmd in
rows)
  D=$2; mkdir -p "$D"; (cd "$TREE" && git archive HEAD) | tar -x -C "$D"
  [ "$3" = ON ] && switch_on "$D"
  mkdir -p "$D/.cache"; tar -C "${RAW:?}" --exclude='./matrix_rows_*' --exclude=./venv -cf - . | tar -x -C "$D/.cache"
  find "$D/.cache" -type f -exec touch {} +          # the copied raw files read as fresh: no source is refetched
  (cd "$D" && HTTPS_PROXY=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 $P "$HERE/build_rows.py" "${LEAGUE:?}" "${WEEK:?}")
  ;;
make)
  A=${ARMS:?}/$2; mkdir -p "$A"; (cd "$TREE" && git archive HEAD) | tar -x -C "$A"
  switch_on "$A"
  mkdir -p "$A/.cache"; tar -C "$BASE/.cache" --exclude=./venv --exclude='./matrix_rows_*' --exclude=./own_model_rows.json.gz --exclude=./blend/mat --exclude=./blend/ranks -cf - . | tar -x -C "$A/.cache"
  (cd "$A" && $P scripts/dev/splitr4/rows.py compose "${OFF_ROWS:?}" "${ON_ROWS:?}" "$A" WR "${PACKS:?}" WR)
  ;;
store|wf)
  shift; exec "$TREE/scripts/dev/splitr4/arm.sh" "$cmd" "$@"
  ;;
esac
