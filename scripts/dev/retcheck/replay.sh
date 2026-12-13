#!/usr/bin/env bash
# Return lean, independent full check: one offline live replay per side (reports/return_lean_full_check.md, section 3).
#
#   replay.sh WORK TREE SNAP MODELS LEDGER NOW off|on
#
# WORK: a scratch folder. TREE: the checkout under test. SNAP: a copy of the data cache (never written: each run gets
# its own copy). MODELS: the training branch's models/ folder (the exports a build would overlay). LEDGER: a copy of
# the ledger branch. NOW: the frozen clock (ISO, UTC). Side "on" patches blend_model.RET_LEAN_POS = ("WR",) in the
# scratch copy only. Runs scripts/dev/boards.py's _run (network blocked, clock frozen) twice on the same cache copy:
# a full build of all 12 boards (FAST_BUILD=0), then a fast build of the owner's board (FAST_BUILD=1), and records the
# owner's board into an empty scratch ledger. Outputs: WORK/out/{full,fast}_<side>/ (board.json, boards/,
# blend_live copy, ledger entry, build.log). TOUCH=1 stamps the cache copy just before NOW (for a clock after the
# snapshot's last live build); KINDS="full" and OTHERS=0 run the owner's full build alone.
set -euo pipefail
WORK=$1; TREE=$2; SNAP=$3; MODELS=$4; LEDGER=$5; NOW=$6; SIDE=$7
PY=${PY:-python3}
RUN=$WORK/run
rm -rf "$RUN" && mkdir -p "$RUN" "$WORK/out"
cp -a "$SNAP" "$RUN/cache"
if [ "${TOUCH:-0}" = 1 ]; then      # a clock later than the snapshot's last live build: every file reads as just fetched
  find "$RUN/cache" -type f -exec touch -d "$(date -u -d "$NOW - 2 minutes" +%Y-%m-%dT%H:%M:%SZ)" {} +
fi
mkdir "$RUN/tree"
(cd "$TREE" && tar -c --exclude=./.git --exclude=./.cache --exclude=./.claude --exclude=__pycache__ --exclude=node_modules .) | tar -x -C "$RUN/tree"
for p in RB WR TE; do rm -rf "$RUN/tree/data/models/blend_$p"; cp -r "$MODELS/blend_$p" "$RUN/tree/data/models/"; done
if [ "$SIDE" = on ]; then
  grep -q '^RET_LEAN_POS = ()' "$RUN/tree/scripts/blend_model.py"
  sed -i 's/^RET_LEAN_POS = ()/RET_LEAN_POS = ("WR",)/' "$RUN/tree/scripts/blend_model.py"
fi
grep -n '^RET_LEAN_POS' "$RUN/tree/scripts/blend_model.py"
ln -s "$RUN/cache" "$RUN/tree/.cache"
cp -r "$LEDGER" "$RUN/ledger"
NOWF=$($PY -c "from datetime import datetime; import sys; print(repr(datetime.fromisoformat(sys.argv[1].replace('Z','+00:00')).timestamp()))" "$NOW")
cd "$RUN/tree"
for kind in ${KINDS:-full fast}; do
  OUT=$WORK/out/${kind}_$SIDE
  rm -rf "$OUT" && mkdir -p "$OUT"
  if [ $kind = full ]; then FB=0; OTH=${OTHERS:-1500}; else FB=1; OTH=0; fi
  env -u http_proxy -u https_proxy -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY PYTHONDONTWRITEBYTECODE=1 \
    FAST_BUILD=$FB LEDGER_DIR="$RUN/ledger" $PY scripts/dev/boards.py _run "$RUN/tree" "$OUT" "$NOWF" $OTH > "$OUT/build.log" 2>&1 \
    || echo "build $kind $SIDE exited $?"
  cp "$RUN"/cache/blend_live_2026_*.json "$OUT/" 2>/dev/null || true
  ls "$OUT" | tr '\n' ' '; echo; grep -c . "$OUT/build.log"; grep "^DEVSTATUS" "$OUT/build.log" | cut -c1-400
done
# the ledger step, as CI runs it after the build, into an empty scratch ledger
L2=$RUN/ledger_rec; mkdir -p "$L2"      # an empty ledger: every entry is written by this build
for kind in full; do
  OUT=$WORK/out/${kind}_$SIDE
  B=$OUT/ledger_board.json; [ -f "$B" ] || B=$RUN/tree/data/ledger_board.json
  $PY scripts/ledger.py update "$B" "$L2" > "$OUT/ledger.log" 2>&1 || echo "ledger update exited $?"
  cp "$L2"/2026/week_14.json "$OUT/ledger_week_14.json" 2>/dev/null || true
done
rm -rf "$RUN"
