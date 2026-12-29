#!/usr/bin/env python3
"""ledger_replay.py: diagnostic adopt_and_guard_build / guard_entries_ledger_replay (registered, no bar). The three
new guard kinds evaluated on the private ledger's graded 2026 rows through season_guard.ledger_pairs / ledger_update
(the same code the weekly grade runs), read from the LOCAL ledger ref (nothing new is fetched for it); Sleeper stat
lines through grade_ledger's own readers. Writes reports/adopt_and_guard_ledger_replay.json; the guard's state goes
to a scratch path, never .cache.

    python3 scripts/dev/adoptguard/ledger_replay.py [--git-ref origin/ledger] [--season 2026]
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import grade_ledger as G  # noqa: E402
import pairwise  # noqa: E402
import protocol as P  # noqa: E402
import season_guard as SG  # noqa: E402

REG = ROOT / "reports" / "registry" / "adopt_and_guard_20261225.jsonl"
OUT = ROOT / "reports" / "adopt_and_guard_ledger_replay.json"
IDS = ("qb_hurt_this_week", "qb_own_model", "mate_in_doubt_mix")


def main() -> int:
    ap = argparse.ArgumentParser()
    # NOTE: the ledger moved to the private repo louis-swanepoel1/nfl_fantasy_ledger (29 Dec 2026): fetch it as ledger/ledger (scripts/ledger.py fetch_command) and pass that ref for origin/ledger
    ap.add_argument("--git-ref", default="origin/ledger")
    ap.add_argument("--season", type=int, default=2026)
    a = ap.parse_args()
    reg = P.Registry(REG)
    ok = subprocess.run(["git", "rev-parse", "--verify", "-q", a.git_ref], cwd=ROOT, capture_output=True).returncode == 0
    if not ok:
        reg.record("adopt_and_guard_build", "guard_entries_ledger_replay",
                   {"summary": f"not run: {a.git_ref} is not present locally (nothing fetched)"})
        print("ledger ref absent")
        return 0
    from actuals import week_projections, week_stats
    from sources import Fetcher
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    scoring = league["scoring_settings"]
    now = datetime.now(timezone.utc)
    weeks = G.load_weeks(a.season, None, a.git_ref)
    rows, wide = [], []
    for w, rec in sorted(weeks.items()):
        st = week_stats(f, a.season, w, final=False)
        proj = week_projections(f, a.season, w)
        r, _ = G.player_rows(a.season, w, rec, st, scoring, now, proj)
        wr, _ = G.wide_rows(a.season, w, rec, st, scoring, now, proj)
        rows += r
        wide += wr
    graded = G.ledger_guard_rows(rows, wide)
    doc, _ = SG.load(SG.DEFAULT)
    entries = {e["id"]: e for e in doc["changes"] if e.get("id") in IDS}
    scratch = Path(tempfile.mkdtemp()) / "season_guard_ledger.json"
    SG.write_ledger_state(a.season, graded, path=scratch)
    state = {e["id"]: e for e in json.loads(scratch.read_text())["changes"]}
    out = {"season": a.season, "ledger_ref": a.git_ref, "weeks": sorted(weeks), "graded_rows": len(graded),
           "owner_rows": len(rows), "wide_rows": len(wide), "changes": {}}
    for gid, e in entries.items():
        pairs, missing = SG.ledger_pairs(e, graded)
        pos = SG._positions(e)
        eligible = [r for r in graded if r.get("pos") in pos]
        st = (state.get(gid) or {}).get("seasons", {}).get(str(a.season)) or {}
        res = {"positions": sorted(pos), "eligible_rows": len(eligible), "rows": len(pairs),
               "missing_off": {str(k): v for k, v in sorted(missing.items())}, "state": st.get("state"),
               "flag_after_week": st.get("flag_after_week"),
               "path": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
                        for r in st.get("path") or []],
               "applied_now": SG.applied(e)}
        if pairs:
            sq = SG.is_cases(e)
            loss = (lambda x: x * x) if sq else abs
            res["miss_off"] = round(statistics.mean(loss(p["off"] - p["actual"]) for p in pairs), 4)
            res["miss_on"] = round(statistics.mean(loss(p["on"] - p["actual"]) for p in pairs), 4)
            res["miss_kind"] = "Brier" if sq else "MAE"
            by_week = {}
            for p in pairs:
                by_week.setdefault(p["week"], []).append(p)
            res["by_week"] = {str(w): {"rows": len(ps),
                                       "miss_off": round(statistics.mean(loss(p["off"] - p["actual"]) for p in ps), 4),
                                       "miss_on": round(statistics.mean(loss(p["on"] - p["actual"]) for p in ps), 4)}
                              for w, ps in sorted(by_week.items())}
            if not sq:
                keyed = [r for r in graded if r.get("pos") in pos]
                # rebuild with the row's own key: week x position groups
                grp = []
                for r in keyed:
                    pp, _m = SG.ledger_pairs(dict(e, pos=r["pos"]), [r])
                    if pp:
                        grp.append(((r["week"], r["pos"]), pp[0]["on"], pp[0]["actual"], pp[0]["off"]))
                h = pairwise.hit_rate(grp, other=True)
                res["pick_right"] = {"close_pairs": h.get("close_pairs"), "on": h.get("close_hit"),
                                     "off": h.get("close_other_hit"), "all_pairs": h.get("pairs"),
                                     "on_all": h.get("hit"), "off_all": h.get("other_hit")}
        out["changes"][gid] = res
    OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    summ = {g: {k: v for k, v in r.items() if k in ("rows", "eligible_rows", "missing_off", "state", "miss_off",
                                                     "miss_on", "pick_right")} for g, r in out["changes"].items()}
    reg.record("adopt_and_guard_build", "guard_entries_ledger_replay",
               {"summary": summ, "file": str(OUT.relative_to(ROOT)), "season": a.season, "weeks": sorted(weeks)})
    print(json.dumps(summ, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
