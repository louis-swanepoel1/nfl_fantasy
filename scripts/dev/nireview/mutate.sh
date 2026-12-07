#!/bin/bash
# Reviewer scratch: copy scripts/tests to a temp dir, break one role reader at a time (back to p_play),
# run the offline suites that cover the change, and report whether any test fails.
SRC=/home/user/nfl_fantasy/.claude/worktrees/gap-r2
W=${MUT_DIR:-/tmp/nimut}
run() {  # $1 label, $2 file, $3 line, $4 sed expr
  rm -rf $W; mkdir -p $W; cp -r $SRC/scripts $SRC/tests $SRC/data $SRC/config.json $SRC/reports $W/ 2>/dev/null
  find $W -name __pycache__ -prune -exec rm -rf {} +
  [ "$3" = "0" ] || sed -i "$3s/$4" $W/$2
  if [ "$3" != "0" ] && diff -q $SRC/$2 $W/$2 >/dev/null; then echo "$1: MUTATION DID NOT APPLY"; return; fi
  out=$(cd $W && timeout 900 python3 -m unittest tests.test_matrix tests.test_own_model tests.test_switch_inputs tests.test_hurt_this_week 2>&1 | tail -3 | tr '\n' ' ')
  echo "$1: $out"
}
run "own_model 936-937 QB starter" scripts/own_model.py 936,937 '_p_roles(r)/_num(r.get("p_play"), 1.0)/g'
run "own_model 944 car_den" scripts/own_model.py 944 '_p_roles(m)/_num(m.get("p_play"), 1.0)/'
run "own_model 945 tgt_den" scripts/own_model.py 945 '_p_roles(m)/_num(m.get("p_play"), 1.0)/'
run "own_model 946 best_c" scripts/own_model.py 946 '_p_roles(m)/_num(m.get("p_play"), 1.0)/'
run "own_model 949 best_t" scripts/own_model.py 949 '_p_roles(m)/_num(m.get("p_play"), 1.0)/'
run "own_model 955 pp" scripts/own_model.py 955 '_p_roles(m)/_num(m.get("p_play"), 1.0)/'
run "own_model 973 out_now" scripts/own_model.py 973 '_p_roles(o)/_num(o.get("p_play"), 1.0)/'
run "own_model 1012 mate_out" scripts/own_model.py 1012 '_p_roles(o)/_num(o.get("p_play"), 1.0)/'
run "matrix 650 rule3 p" scripts/matrix.py 650 'pplay.p_roles(st, pr)/pplay.p(st, pr)/'
run "matrix 851 QB roles field" scripts/matrix.py 851 'row\["p_play_roles"\]) if capped else pf/row["p_play"]) if capped else pf/'
run "features p_roles reads reason" scripts/features.py 215 'return self.p(status, practice)/return self.p(status, practice, "Hamstring")/'
run "SPLIT off" scripts/features.py 151 'SPLIT = True /SPLIT = False/'
run "control (no mutation)" scripts/features.py 0 x
