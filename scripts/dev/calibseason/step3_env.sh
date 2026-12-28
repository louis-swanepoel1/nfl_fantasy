# Step 3 arms (reports/calib_season_on.md "Step 3"). Offline; nothing written outside this folder.
export C=/tmp/claude-0/s/411218860976/scratchpad/calibon
export TREE=/home/user/nfl_fantasy/.claude/worktrees/calibseason
export BASE=/home/user/nfl_fantasy/.claude/worktrees/splitrebuild     # the venv (numpy, scikit-learn, LightGBM)
export P=$BASE/.cache/venv/bin/python
export RAW=/tmp/claude-0/s/411218860976/scratchpad/wrcarry_on/arms/WRC21/.cache   # raw files to 2026 W15 (version-21 arm)
export LEAGUE=/tmp/claude-0/s/411218860976/scratchpad/wrcarry/stage2/league.json
export ARMS=$C/arms OLDWF=$C/bt_head/wf HEADLB=$C/bt_head/fstore/lb_2026.jsonl.gz LEDGER_DIR=$C/ledger
export SEASON=2026 WEEK=15
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
export HTTPS_PROXY=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 http_proxy=http://127.0.0.1:9
