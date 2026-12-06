#!/bin/bash
# Ranks test: the whole run, resumable (units on disk are skipped). One fit at a time.
#   nohup scripts/dev/bakeoff/ranks/go.sh > .cache/bakeoff_ranks/logs/go.log 2>&1 &
cd "$(dirname "$0")/../../../.." || exit 1
PY=.cache/venv/bin/python
H=scripts/dev/bakeoff/ranks/harness.py
$PY scripts/dev/bakeoff/ranks/feats.py build
$PY $H control RB TE
$PY $H members TE RB
$PY $H variants TE RB
$PY scripts/dev/bakeoff/ranks/report.py
