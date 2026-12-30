#!/bin/bash
# Derivation job 8: build the replay pad (research only). Usage: scripts/dev/smallbars/pad.sh <pad> <stage6 cuts dir> <dir with the 2023-25 league matchups>
# The shared .cache holds only the current league's matchups; the earlier seasons' files are linked in beside it.
set -e
P=$1; CUTS=$2; LG=$3
mkdir -p $P/cache $P/r2 $P/stage10 $P/stage5 $P/out
ln -sfn $CUTS $P/stage6
for f in .cache/*; do ln -sfn "$(readlink -f $f)" $P/cache/$(basename $f); done
for f in $LG/*; do [ -e $P/cache/$(basename $f) ] || ln -s $f $P/cache/$(basename $f); done
python3 scripts/dev/r2/seats_wide.py --cache $P/cache --out $P/r2/seats.json
cp $P/r2/seats.json $P/stage10/seats.json
python3 scripts/dev/stage5/bars.py prep $P/stage5
