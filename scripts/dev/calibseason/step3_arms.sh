#!/bin/bash
# The whole step-3 build: code trees, rows, arms V21/V22 (seeds 1-3 at WR, TE, RB), then WR3 and QBK6 (seed 1).
. "${STEP3_ENV:-$(dirname "$0")/step3_env.sh}"
set -euo pipefail
ts() { date -u +%T; }
code() {  # code NAME WR(0|1) QB(0|1) VERSION
  D=$C/code/$1; rm -rf $D; mkdir -p $D; (cd $TREE && git archive HEAD) | tar -x -C $D
  sed -i 's/OM\.RIDGE\.get(pos, 1\.0)/OM.ridge(pos)/' $D/scripts/train_blend.py $D/scripts/blend_model.py $D/scripts/dev/bakeoff/setup_champ.py
  [ $2 = 1 ] && sed -i 's/^    "own_model.RIDGE": ("QB", "DEF"),/    "own_model.RIDGE": ("QB", "WR", "DEF"),/' $D/scripts/derived_calib.py
  [ $3 = 1 ] && sed -i 's/^DERIVED_QB = False/DERIVED_QB = True/' $D/scripts/own_model.py
  sed -i "s/^FIELDS_VERSION = 21 /FIELDS_VERSION = $4 /" $D/scripts/own_model.py
  grep -n '"own_model.RIDGE": (' $D/scripts/derived_calib.py; grep -n "^DERIVED_QB =\|^FIELDS_VERSION =" $D/scripts/own_model.py
  grep -n "OM.ridge(pos)" $D/scripts/train_blend.py $D/scripts/blend_model.py $D/scripts/dev/bakeoff/setup_champ.py
}
rows() {  # rows NAME CODE: matrix rows 2020-2026 W15 from RAW
  D=$C/rows/$1; rm -rf $D; cp -a $C/code/$2 $D; mkdir -p $D/.cache
  tar -C $RAW --exclude='./matrix_rows_*' --exclude=./venv --exclude=./blend --exclude=./fstore --exclude=./bakeoff --exclude=./own_model_rows.json.gz --exclude=./boards --exclude=./guard -cf - . | tar -x -C $D/.cache
  find $D/.cache -type f -exec touch {} +
  (cd $D && $P scripts/dev/wrcarry/build_rows.py $LEAGUE $WEEK)
}
make() {  # make ARM CODE ROWS_KIND(21|22)
  A=$ARMS/$1; rm -rf $A; cp -a $C/code/$2 $A; mkdir -p $A/.cache
  tar -C $RAW --exclude=./venv --exclude='./matrix_rows_*' --exclude=./own_model_rows.json.gz --exclude=./blend/mat --exclude=./blend/ranks --exclude='./blend/wf_*' -cf - . | tar -x -C $A/.cache
  cp $OLDWF/*.json.gz $A/.cache/blend/wf/
  if [ $3 = 21 ]; then cp $C/rows/R21/.cache/matrix_rows_${SEASON}_*.json $A/.cache/
  else (cd $A && $P scripts/dev/splitr4/rows.py compose $C/rows/R21/.cache $C/rows/R22/.cache $A RB,WR,TE $C/packs0 RB,WR,TE); fi
}
store() {  # store ARM: as wrcarry_on/run_on.sh (head's 2026 labels installed after the labels step)
  cd $ARMS/$1
  for s in store labels; do $P scripts/dev/train_weekly.py _step $s $SEASON $WEEK; done
  cp $HEADLB .cache/fstore/lb_2026.jsonl.gz
}
champ() {  # champ ARM: the champion walk, then matrices
  cd $ARMS/$1
  $P - <<PY
import sys, runpy
sys.path.insert(0, "scripts/dev"); sys.path.insert(0, "scripts")
import train_weekly as T
T.pin_last_week($SEASON, $WEEK)
sys.argv = ["setup_champ.py"]
runpy.run_path("scripts/dev/bakeoff/setup_champ.py", run_name="__main__")
PY
  $P scripts/dev/train_weekly.py _step matrices $SEASON $WEEK
}
wf() { for s in $3; do echo "wf $1 $2 s$s $(ts)"; $ARMS/$1/scripts/dev/splitr4/arm.sh wf $1 $2 $s; done; echo "wfdone $1 $2 $(ts)"; }
arm() {  # arm NAME CODE ROWS SNAP(optional: copy after labels)
  echo "make $1 $(ts)"; make $1 $2 $3; echo "store $1 $(ts)"; store $1
  [ -n "${4:-}" ] && { rm -rf $ARMS/$4; cp -a $ARMS/$1 $ARMS/$4; echo "snap $4 $(ts)"; }
  echo "champ $1 $(ts)"; champ $1; echo "armready $1 $(ts)"
}
L=$C/logs
echo "setup $(ts)"
mkdir -p $C/ledger $C/bt_head $C/packs0
# NOTE: the ledger moved to the private repo louis-swanepoel1/nfl_fantasy_ledger (29 Dec 2026): fetch it as ledger/ledger (scripts/ledger.py fetch_command) and pass that ref for origin/ledger
(cd $TREE && git archive origin/ledger) | tar -x -C $C/ledger
(cd $TREE && git archive origin/blend-train) | tar -x -C $C/bt_head
cp $TREE/data/training/rows_20*.json.gz $C/packs0/
code V21 0 0 21; code V22 1 1 22; code WR3 1 0 21; code QBK6 0 1 22
echo "rows $(ts)"
rows R21 V21 > $L/rows_R21.log 2>&1 & rows R22 V22 > $L/rows_R22.log 2>&1 & wait
echo "arms $(ts)"
arm V21 V21 21 WR3s > $L/arm_V21.log 2>&1 & arm V22 V22 22 QBK6s > $L/arm_V22.log 2>&1 & wait
echo "wf $(ts)"
for a in V21 V22; do for p in WR TE RB; do wf $a $p "1 2 3" > $L/wf_${a}_$p.log 2>&1 & done; done; wait
echo "diag $(ts)"
# WR3 = V21 after labels with WR 3 on (version 21); QBK6 = V22 after labels with WR 1 (version 22): champ, matrices, seed 1
( rm -rf $ARMS/WR3; mv $ARMS/WR3s $ARMS/WR3; (cd $C/code/WR3 && tar -cf - .) | tar -x -C $ARMS/WR3; echo "champ WR3 $(ts)"; champ WR3; wf WR3 WR 1 ) > $L/arm_WR3.log 2>&1 &
( rm -rf $ARMS/QBK6; mv $ARMS/QBK6s $ARMS/QBK6; (cd $C/code/QBK6 && tar -cf - .) | tar -x -C $ARMS/QBK6; echo "champ QBK6 $(ts)"; champ QBK6; for p in WR TE RB; do wf QBK6 $p 1; done ) > $L/arm_QBK6.log 2>&1 &
wait
echo "ALLDONE $(ts)"
touch $C/ALLDONE
