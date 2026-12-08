#!/usr/bin/env bash
# Week-timing audit (reports/week_timing_audit.md): render and scan saved boards at five moments of a week.
#   scripts/dev/timing_audit/run_moments.sh BOARDS_DIR OUT_DIR
# BOARDS_DIR holds the saved Week 13 boards named below (copies of the scratch boards the report lists);
# each is rendered by index.html at a frozen page clock and scanned for played players spoken of as still to play.
set -euo pipefail
B=${1:?boards dir}; O=${2:?out dir}; mkdir -p "$O"
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../../.." && pwd)
export NODE_PATH=${NODE_PATH:-$(npm root -g)}
run() {  # name board-path clock
  node "$here/render_views.mjs" "$root/index.html" "$2" "$3" "$O/$1.json" >/dev/null
  python3 "$here/scan.py" "$2" "$O/$1.json" > "$O/$1.scan.txt"
  echo "$1: $(tail -1 "$O/$1.scan.txt")"
}
run m1_sat_after_tnf      "$B/sat_0914.json"      build                  # 1 before my matchup's first kickoff (TNF teams played)
run m1_stale_sun_night    "$B/sat_0914.json"      2026-12-07T02:00:00Z   # the same board read Sunday night (other teams' boards)
run m2_sun_midslate       "$B/sun_2119.json"      build                  # 2 mid-slate: early games live
run m3_mon_opp_done       "$B/mon_2338.json"      build                  # 3 the opponent's starters all played, Pickens (MNF) to come
python3 "$here/fixture_after_last_game.py" "$B/mon_2338.json" "$O/after_last.json" 2026-12-08T04:50:00Z >/dev/null
run m4_after_last_game    "$O/after_last.json" build   # 4 after the week's last game, before the roll (fixture)
run m5_after_roll_stale   "$B/mon_2338.json"      2026-12-09T12:00:00Z   # 5 after the roll, Week 13 board still served
