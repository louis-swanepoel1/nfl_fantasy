#!/usr/bin/env bash
# League points history, phase 2: the Blend's training-branch stores rebuilt for own_model FIELDS_VERSION 14
# (reports/league_points_build.md, "Training"). Offline (the training venv: numpy, scikit-learn, LightGBM).
#
#   scripts/dev/lpts/rebuild_blend.sh BRANCH_DIR SEASON WEEK
#
# BRANCH_DIR: a copy of the blend-train branch as it is before the rebuild (its stores are restored into .cache
# first; its walk-forward files give the frozen grid choices). WEEK: the last graded week (exports as of WEEK + 1).
# Writes .cache (bakeoff/champ.json.gz, fstore bm/lb and the legacy group, blend/mat, blend/wf) and data/models; the
# rebuilt walk-forward files are built in .cache/lpts/wf_new first. Nothing is committed or pushed.
set -euo pipefail
cd "$(dirname "$0")/../../.."
BR=${1:?branch dir}; S=${2:?season}; W=${3:?last graded week}
PY=${PY:-.cache/venv/bin/python}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
NEW=.cache/lpts/wf_new
log() { echo "$(date -u +%H:%M:%S) $*"; }

log "0. the branch's stores into .cache"
$PY scripts/dev/train_weekly.py restore-store "$BR"

log "1. the champion's walk-forward numbers and the benchmarks (setup_champ, FIELDS_VERSION $($PY -c 'import sys; sys.path.insert(0, "scripts"); import own_model; print(own_model.FIELDS_VERSION)'))"
$PY scripts/dev/bakeoff/setup_champ.py

for step in store labels matrices; do
  log "2. $step (LAST_WEEK pinned to {$S: $W})"
  $PY scripts/dev/train_weekly.py _step "$step" "$S" "$W"
done

log "3. walk-forward files from scratch into $NEW (WR, TE: train_blend.extend week by week; RB: rebuild_rb)"
rm -rf "$NEW" && mkdir -p "$NEW"
$PY scripts/dev/blendfix/rebuild_wf.py WR .cache/blend/mat "$NEW" "$BR/wf/WR.json.gz" "$S" "$W" > "$NEW/WR.log" 2>&1 & a=$!
$PY scripts/dev/blendfix/rebuild_wf.py TE .cache/blend/mat "$NEW" "$BR/wf/TE.json.gz" "$S" "$W" > "$NEW/TE.log" 2>&1 & b=$!
$PY scripts/dev/blendrb/rebuild_rb.py .cache/blend/mat "$NEW" "$BR/wf/RB.json.gz" "$S" "$W" > "$NEW/RB.log" 2>&1 & c=$!
wait $a; wait $b; wait $c
cp "$NEW"/RB.json.gz "$NEW"/WR.json.gz "$NEW"/TE.json.gz .cache/blend/wf/

log "4. exports as of week $((W + 1)) and the live loader's check"
$PY scripts/dev/train_weekly.py _step current "$S" "$W"
$PY scripts/dev/train_weekly.py _step verify "$S" "$W"
log "done"
