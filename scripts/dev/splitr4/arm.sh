#!/bin/bash
# arm.sh: one arm of the share-split + R4 rebuild (reports/share_split_r4_rebuild.md). Offline after the raw cache
# is filled. Nothing is written outside ARMS/<name>.
#   arm.sh make  NAME SPLIT_POS R4 [PACK_POS]   # SPLIT_POS: none | WR,TE | WR,TE,RB ; R4: 0 | 1 ; code copy + cache copy
#                                               # + rows; PACK_POS (or env PACK_POS; default SPLIT_POS): the positions
#                                               # still to move in PACKS (rows.py compose's 6th argument)
#   arm.sh store NAME                # feature store (legacy, and the player group under R4), labels, champion walk, matrices
#   arm.sh wf    NAME POS [SEED]     # the walk-forward file rebuilt week by week (WR, TE: train_blend.extend; RB: rebuild_rb)
# PACKS: data/training packs in which PACK_POS have not been moved yet (the move is applied once per position).
# Env: BASE (the worktree with the raw cache and the venv), CODE (default BASE: the checkout whose HEAD is the arm's
# code), ARMS, OFF (cache of off rows), ON (cache of on rows),
# OLDWF (the published walk-forward files: the frozen grid choices), SEASON, WEEK.
set -euo pipefail
export LEDGER_DIR=${LEDGER_DIR:?} OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
P=$BASE/.cache/venv/bin/python
CODE=${CODE:-$BASE}
cmd=$1; name=$2; A=$ARMS/$name
case $cmd in
make)
  split=$3; r4=$4; pack_pos=${5:-${PACK_POS:-$split}}
  mkdir -p "$A"; (cd "$CODE" && git archive HEAD) | tar -x -C "$A"
  if [ "$split" != none ]; then
    tup=$(echo "$split" | sed 's/[A-Z]*/"&"/g'); 
    sed -i "s/^SHARE_SPLIT_TUNED = .*/SHARE_SPLIT_TUNED = True/; s/^SHARE_SPLIT_POS = ([^)]*)/SHARE_SPLIT_POS = ($tup,)/" "$A/scripts/model.py"
  else
    sed -i "s/^SHARE_SPLIT_TUNED = .*/SHARE_SPLIT_TUNED = False/" "$A/scripts/model.py"
  fi
  if [ "$r4" = 1 ]; then v=True; else v=False; fi
  sed -i "s/^DERIVED_R4 = .*/DERIVED_R4 = $v/" "$A/scripts/own_model.py"
  grep -n "^SHARE_SPLIT_TUNED\|^SHARE_SPLIT_POS\|^DERIVED_R4" "$A/scripts/model.py" "$A/scripts/own_model.py"
  mkdir -p "$A/.cache"; tar -C "$BASE/.cache" --exclude=./venv --exclude='./matrix_rows_*' --exclude=./own_model_rows.json.gz --exclude=./blend/mat --exclude=./blend/ranks -cf - . | tar -x -C "$A/.cache"
  if [ "$split" != none ]; then
    (cd "$A" && $P scripts/dev/splitr4/rows.py compose "$OFF" "$ON" "$A" "$split" "${PACKS:?the packs in which PACK_POS have not been moved}" "$pack_pos")
  else
    cp "$OFF"/matrix_rows_${SEASON}_*.json "$A/.cache/"
  fi
  if [ "$r4" = 1 ]; then rm -f "$A"/.cache/fstore/pw_*__player.jsonl.gz ; fi
  ;;
store)
  cd "$A"
  for s in store labels; do $P scripts/dev/train_weekly.py _step $s $SEASON $WEEK; done
  $P - <<PY
import sys, runpy
sys.path.insert(0, "scripts/dev"); sys.path.insert(0, "scripts")
import train_weekly as T
T.pin_last_week($SEASON, $WEEK)
sys.argv = ["setup_champ.py"]
runpy.run_path("scripts/dev/bakeoff/setup_champ.py", run_name="__main__")
PY
  $P scripts/dev/train_weekly.py _step matrices $SEASON $WEEK
  ;;
wf)
  pos=$3; seed=${4:-1}; cd "$A"
  out=.cache/blend/wf_new; [ "$seed" != 1 ] && out=.cache/blend/wf_seed$seed
  if [ "$seed" != 1 ]; then    # the seed check starts from the arm's own seed-1 file and refits the tree member only
    SPLITR4_SEED=$seed SPLITR4_REFIT=L2,A4,M1 $P scripts/dev/splitr4/rebuild.py $pos .cache/blend/mat $out .cache/blend/wf_new/$pos.json.gz $SEASON $WEEK
  else
    SPLITR4_SEED=$seed $P scripts/dev/splitr4/rebuild.py $pos .cache/blend/mat $out "$OLDWF/$pos.json.gz" $SEASON $WEEK
  fi
  ;;
esac
