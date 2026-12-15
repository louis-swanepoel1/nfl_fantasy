#!/usr/bin/env bash
# Red-zone window fix (reports/research_rz_window.md): the Blend's training-branch stores rebuilt for own_model
# FIELDS_VERSION 16. The same sequence as scripts/dev/lpts/rebuild_blend.sh (FIELDS_VERSION 14 and 15), plus the
# refresh step, the ledger's rank scrapes (LEDGER_DIR, read only) and WR's rank-member series.
#
#   LEDGER_DIR=<ledger signals copy> scripts/dev/rzfix/rebuild_blend.sh BRANCH_DIR SEASON WEEK
#
# BRANCH_DIR: `git archive origin/blend-train`, as it is before the rebuild. WEEK: the last graded week (exports as
# of WEEK + 1). Writes .cache (bakeoff/champ.json.gz, fstore, blend/mat, blend/wf) and data/models; the rebuilt
# walk-forward files are built in .cache/rz/wf_new first. Nothing is committed or pushed.
set -euo pipefail
cd "$(dirname "$0")/../../.."
BR=${1:?branch dir}; S=${2:?season}; W=${3:?last graded week}
PY=${PY:-.cache/venv/bin/python}
: "${LEDGER_DIR:?LEDGER_DIR: the ledger signals files, training ranks read them}"
export LEDGER_DIR OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
NEW=.cache/rz/wf_new
log() { echo "$(date -u +%H:%M:%S) $*"; }

log "0. the branch's stores into .cache"
$PY scripts/dev/train_weekly.py restore-store "$BR"
if [ "${SKIP_REFRESH:-0}" != 1 ]; then
  log "0b. refresh"
  $PY scripts/dev/train_weekly.py _step refresh "$S" "$W"
fi

log "1. the champion's walk-forward numbers and the benchmarks (setup_champ)"
$PY scripts/dev/bakeoff/setup_champ.py

for step in store labels matrices; do
  log "2. $step"
  $PY scripts/dev/train_weekly.py _step "$step" "$S" "$W"
done

log "3. walk-forward files from scratch into $NEW"
rm -rf "$NEW" && mkdir -p "$NEW"
$PY scripts/dev/blendfix/rebuild_wf.py WR .cache/blend/mat "$NEW" "$BR/wf/WR.json.gz" "$S" "$W" > "$NEW/WR.log" 2>&1 & a=$!
$PY scripts/dev/blendfix/rebuild_wf.py TE .cache/blend/mat "$NEW" "$BR/wf/TE.json.gz" "$S" "$W" > "$NEW/TE.log" 2>&1 & b=$!
# RB to the week before W: rebuild_rb reads the champion from the matrix (setup_champ's walk, which stops at
# calibrate.LAST_WEEK); the job's own extend step then adds the last week(s), as on a Tuesday.
$PY scripts/dev/blendrb/rebuild_rb.py .cache/blend/mat "$NEW" "$BR/wf/RB.json.gz" "$S" "$((W - 1))" > "$NEW/RB.log" 2>&1 & c=$!
wait $a; wait $b; wait $c
cp "$NEW"/RB.json.gz "$NEW"/WR.json.gz "$NEW"/TE.json.gz .cache/blend/wf/
log "3b. extend (RB's last week) and WR's rank-member series (a no-op where extend already wrote them)"
$PY scripts/dev/train_weekly.py _step extend "$S" "$W"
$PY scripts/dev/wrrank/backfill.py WR --root .cache/blend/mat > "$NEW/WR_backfill.log" 2>&1

log "4. exports as of week $((W + 1)) and the live loader's check"
$PY scripts/dev/train_weekly.py _step current "$S" "$W"
$PY scripts/dev/train_weekly.py _step verify "$S" "$W"
log "done"
