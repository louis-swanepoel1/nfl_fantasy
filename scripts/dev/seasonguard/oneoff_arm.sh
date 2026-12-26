#!/bin/bash
# the guard's off arm at FIELDS_VERSION 20: this branch's code, SHARE_SPLIT_POS WR,TE (RB off), R4 on; built as arm HRB was
. /tmp/claude-0/s/411218860976/scratchpad/splitrebuild/env.sh
export ARMS=/tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/work/arms CODE=/home/user/nfl_fantasy/.claude/worktrees/guardint
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
L=/tmp/claude-0/s/411218860976/scratchpad/guard_oneoff/work/logs
T=$CODE/scripts/dev/splitr4/arm.sh
s=$(date +%s); echo "make start $(date -u +%H:%M:%S)"
$T make Goff WR,TE 1 > $L/make.log 2>&1 || { echo "make FAILED"; exit 1; }
echo "make ok $(( $(date +%s)-s ))s"; s=$(date +%s)
$T store Goff > $L/store.log 2>&1 || { echo "store FAILED"; exit 1; }
echo "store ok $(( $(date +%s)-s ))s"; s=$(date +%s)
$T wf Goff RB 1 > $L/wf_RB_1.log 2>&1 || { echo "wf FAILED"; exit 1; }
echo "wf ok $(( $(date +%s)-s ))s"
echo ARM DONE
