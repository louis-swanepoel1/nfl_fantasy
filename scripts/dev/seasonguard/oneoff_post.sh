#!/bin/bash
# after arm_off.sh: export, tag, assemble the blend-train files, then the scored runs
set -euo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
O=/tmp/claude-0/s/411218860976/scratchpad/guard_oneoff; W=$O/work; A=$W/arms/Goff; C=/home/user/nfl_fantasy/.claude/worktrees/guardint
VP=/home/user/nfl_fantasy/.claude/worktrees/splitrebuild/.cache/venv/bin/python; NONP=/tmp/claude-0/s/411218860976/scratchpad/nonp
HRB=/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/arms/HRB; GD=$W/gd/guard/rb_share_split; BT=$O/blend-train/guard/rb_share_split
t=$(date +%s)
cd $A; [ -d .cache/blend/wf_pub ] || mv .cache/blend/wf .cache/blend/wf_pub; rm -rf .cache/blend/wf; cp -r .cache/blend/wf_new .cache/blend/wf
rm -rf $W/gd; mkdir -p $GD/wf $GD/models $GD/bakeoff $GD/fstore
cp .cache/blend/wf_new/RB.json.gz $GD/wf/RB.json.gz
$VP -c "
import sys; from pathlib import Path; sys.path[:0]=['scripts','scripts/dev']
import train_blend as T; print(T.current(2026, 16, ['RB'], out=Path('$GD/models'), root=Path('.cache/blend/mat')))"
echo "export $(( $(date +%s)-t ))s"
cd $C; python3 -c "
import sys; sys.path[:0]=['scripts','scripts/dev']; import train_weekly as T; print(T.guard_tag_files(T.Path('$GD'), 'rb_share_split'))"
cp $A/.cache/bakeoff/champ.json.gz $GD/bakeoff/champ.json.gz; cp $A/.cache/fstore/bm_*.jsonl.gz $GD/fstore/
mkdir -p $BT; cp -r $GD/wf $GD/bakeoff $GD/fstore $GD/models $BT/
mkdir -p $W/res/Goff; ln -sfn $A/.cache/blend/mat $W/res/Goff/mat; ln -sfn $A/.cache/blend/wf_new $W/res/Goff/wf
t=$(date +%s)
PYTHONPATH=$NONP python3 scripts/dev/seasonguard/integrate_eval.py primary $BT/wf/RB.json.gz $A/.cache/blend/mat $HRB/.cache/blend/wf_new/RB.json.gz $HRB/.cache/blend/mat $W/primary > $W/primary.json
echo "primary eval $(( $(date +%s)-t ))s"; t=$(date +%s)
PYTHONPATH=$NONP python3 scripts/dev/seasonguard/integrate_eval.py control $BT/wf/RB.json.gz $A/.cache/blend/mat $W/control > $W/control.json
echo "control eval $(( $(date +%s)-t ))s"; t=$(date +%s)
GUARD_OFF_WF=$BT/wf/RB.json.gz GUARD_OFF_MAT=$A/.cache/blend/mat $VP scripts/dev/seasonguard/integrate_parity.py primary $W/primary.json $W/control.json > $W/parity.json
echo "parity $(( $(date +%s)-t ))s"; t=$(date +%s)
SPLITR4_REG=reports/registry/rb_split_on_20261225.jsonl $VP scripts/dev/splitr4/score.py pair RB $W/res/Goff /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res/HRB H_to_HRB_seed1 > $W/score_Goff_HRB.log 2>&1
echo "score $(( $(date +%s)-t ))s"
echo POST DONE
