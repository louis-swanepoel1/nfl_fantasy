"""Grade what the site published (the prediction ledger) against what happened.

The ledger (scripts/ledger.py, branch `ledger`, <season>/week_WW.json) holds each rostered player's
projection as published before his kickoff, his 10-90% range and chance of playing, and the
decisions frozen at the first lock. This script scores them on actual points (league scoring on
Sleeper's weekly stat lines, scripts/actuals.py):

  * accuracy per position, per week and overall: MAE, bias (actual - projected) +- SE clustered by
    team-game, the share who played and scored under the projection (a median: about 50% at
    QB/RB/WR/TE), 10-90% range coverage (80%), chance-of-playing Brier against "everyone plays";
  * the same rows against Sleeper's projection (the benchmark): the ledger's own `sleeper_pts`
    where it holds one (recorded from 1 Dec 2026), otherwise Sleeper's projection file as fetched
    now, which is NOT point-in-time (Sleeper edits it after the games, e.g. a player ruled out
    later drops to no projection) and is labelled so;
  * before and after each position moved to our own model (own_model.py): the ledger's `own_model`
    flag where recorded, otherwise the time the switch reached main (SWITCHES);
  * the published number just before and just after each switch for the same player, from the
    ledger's git history (--git-ref): the level shift the switch itself introduced;
  * decisions: the lineup the owner started, the board's calls at each lock, the best possible;
    late swaps; waiver targets' points; K/DEF hold/stream advice against the free agents;
  * every player the ledger holds (from Week 15 of 2026: all rosters and the free agents the boards show,
    the ledger's "league"), by roster group (owner, other teams, free agents), and every game's frozen win
    and median-game chance against the result (reports/ledger_wide.md). The owner tables keep their meaning.

    git fetch https://github.com/louis-swanepoel1/nfl_fantasy_ledger ledger:refs/remotes/ledger/ledger   # the private repo
    python scripts/grade_ledger.py                  # reads ledger.ledger_ref() (env LEDGER_REF, else ledger/ledger)
    python scripts/grade_ledger.py --git-ref ledger/ledger          # the same ref, named
    python scripts/grade_ledger.py --ledger ../ledger               # a checked-out ledger

Standard library only. Games not yet final are listed as pending and left out.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bracket as BR  # noqa: E402
import gameclock as GC  # noqa: E402
import lineup as LU  # noqa: E402
import stats as ST  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
MEDIAN_POS = ("QB", "RB", "WR", "TE")
# A game is graded once it is final: gameclock.game_over (kickoff + GAME_LENGTH, 4 h).

# When each position's own_model switch (data/own_switch.json) reached main, UTC. A build
# published after this time ran on our own model at that position. From 1 Dec 2026 the ledger
# records the flag per player (`own_model`), which takes precedence.
SWITCHES = {"QB": "2026-11-26T11:59:58Z", "DEF": "2026-11-26T11:59:58Z", "TE": "2026-11-26T12:22:36Z",
            "WR": "2026-11-29T06:37:09Z", "RB": "2026-11-30T01:50:39Z", "K": "2026-11-30T01:50:39Z"}


def ts(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def on_own_model(entry: dict) -> bool | None:
    """Was this published number from our own model? The ledger's flag, else the switch time."""
    if entry.get("own_model") is not None:
        return bool(entry["own_model"])
    sw, pub = ts(SWITCHES.get(entry.get("pos"))), ts(entry.get("published_at"))
    return None if not (sw and pub) else pub >= sw


# ---------------------------------------------------------------------------
# Reading the ledger
# ---------------------------------------------------------------------------
def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True, cwd=ROOT).stdout


def load_weeks(season: int, ledger_dir: Path | None = None, git_ref: str | None = None) -> dict[int, dict]:
    """{week: ledger record} for every week the ledger holds."""
    out = {}
    if ledger_dir:
        for p in sorted((Path(ledger_dir) / str(season)).glob("week_*.json")):
            out[int(p.stem.split("_")[1])] = json.loads(p.read_text())
    elif git_ref:
        for name in _git("ls-tree", "--name-only", f"{git_ref}:{season}").split():
            if name.startswith("week_") and name.endswith(".json"):
                out[int(name[5:7])] = json.loads(_git("show", f"{git_ref}:{season}/{name}"))
    return out


def history(season: int, week: int, git_ref: str) -> list[dict]:
    """Every committed version of a week's ledger, oldest first (the builds between kickoffs)."""
    path = f"{season}/week_{week:02d}.json"
    shas = _git("log", "--reverse", "--format=%H", git_ref, "--", path).split()
    return [json.loads(_git("show", f"{sha}:{path}")) for sha in shas]


# ---------------------------------------------------------------------------
# Grading rows (pure)
# ---------------------------------------------------------------------------
def _score(stats: dict, scoring: dict) -> float:
    return round(sum(v * scoring[k] for k, v in stats.items() if k in scoring and isinstance(v, (int, float))), 2)


def _played(stats: dict | None, pos: str) -> bool:
    if not stats:
        return False
    if pos == "DEF":
        return True
    return bool(stats.get("gp") or stats.get("off_snp"))


def sleeper_projection(proj_stats: dict | None, scoring: dict) -> float | None:
    """Sleeper's projection in league scoring; None when the file holds no projection for him."""
    if not proj_stats or not any(k in proj_stats for k in ("pts_ppr", "pts_std", "pts_half_ppr")):
        return None
    return _score(proj_stats, scoring)


def last_build_before(rec: dict, ko: datetime | None) -> str | None:
    """The time of the week's last build before this kickoff (the ledger's "builds"; for an older record
    without them, its last build when that was before the kickoff), or None when unknown."""
    if ko is None:
        return None
    builds = [b for b in (rec.get("builds") or []) if ts(b) and ts(b) < ko]
    if builds:
        return max(builds, key=ts)
    if rec.get("builds"):
        return None
    lb = ts(rec.get("last_build"))
    return rec["last_build"] if lb and lb < ko else None


def left_before_kickoff(rec: dict, e: dict) -> bool:
    """Had he left the board before his game? Frozen (seen on the board after kickoff): no. Otherwise he
    stayed if his entry is from the last build before his kickoff (a Monday-night game with no build between
    Sunday's last and its kickoff never freezes, but he never left); he left if a later pre-kickoff build no
    longer had him. Unknown (an old record whose last build came after the kickoff): not frozen = left."""
    if e.get("frozen"):
        return False
    lb = last_build_before(rec, ts(e.get("kickoff_utc")))
    if lb is None:
        return True                        # unknown: as before, not frozen = left
    pub = ts(e.get("published_at"))
    return not (pub and pub >= ts(lb))


def entry_row(season: int, week: int, pid: str, e: dict, stats: dict, scoring: dict, now: datetime,
              sleeper_file: dict | None = None) -> tuple[str, dict] | None:
    """("row", graded row) or ("pending", row) for one ledger entry; None when it isn't gradable (no
    projection, IR at 0)."""
    if e.get("exp_pts") is None or e.get("pos") not in POSITIONS:
        return None
    ko = ts(e.get("kickoff_utc"))
    pub = ts(e.get("published_at"))
    if e.get("slot") == "IR" and not e.get("p_play"):
        return None                        # on IR, published as 0 with no chance of playing
    base = {"season": season, "week": week, "id": pid, "name": e.get("name"), "pos": e["pos"],
            "team": e.get("team"), "opp": e.get("opp"), "kickoff_utc": e.get("kickoff_utc")}
    if ko is None or not GC.game_over(ko, now):
        return "pending", {**base, "projection": e["exp_pts"], "why": "game not final"}
    if pub and ko and pub > ko:
        return "pending", {**base, "projection": e["exp_pts"], "why": "published after kickoff"}
    st = stats.get(pid)
    played = _played(st, e["pos"])
    actual = _score(st, scoring) if (st and played) else 0.0
    rng = e.get("range") or {}
    if e.get("sleeper_pts") is not None:
        slp, slp_src = e["sleeper_pts"], "ledger"
    else:
        slp = sleeper_projection((sleeper_file or {}).get(pid), scoring)
        slp_src = None if slp is None else "file_after_kickoff"
    return "row", {**base, "projection": e["exp_pts"], "actual": actual, "played": played,
                   "p_play": e.get("p_play"), "p10": rng.get("p10"), "p90": rng.get("p90"),
                   "healthy_pts": e.get("healthy_pts"), "sleeper": slp, "sleeper_src": slp_src,
                   "own_pts": e.get("own_pts"), "mean_pts": e.get("mean_pts"),
                   "own_model": on_own_model(e), "own_fit": e.get("own_fit"), "published_at": e.get("published_at"),
                   "blend": e.get("own_model") == "blend", "recipe": e.get("recipe"),
                   "lean": e.get("lean"), "median_raw": e.get("median_raw"),
                   "slot": e.get("slot"), "suggested": e.get("suggested"), "frozen": bool(e.get("frozen")),
                   "cluster": ST.game_cluster(season, week, e.get("team"), e.get("opp")),
                   # the season guard's ledger kinds (season_guard.ledger_pairs): the chance's basis, the matrix
                   # design's number (own_switch_pos) and the mix's factor line (mate_mix_pos; None: no table kept)
                   "p_basis": e.get("p_basis"), "bench_pts": e.get("bench_pts"), "mate_doubt": _mate_doubt(e),
                   # the rest-of-season guard (season_guard.ledger_ros_pairs, later_delivery): his frozen later weeks
                   "ros_weekly": e.get("ros_weekly"), "ros_if_plays": e.get("ros_if_plays"),
                   "ros_delivery": e.get("ros_delivery")}


def _mate_doubt(e: dict):
    """The points of the frozen factor table's mate_doubt line (with_without.MIX_FACTOR); 0.0 when the table has no
    such line (the mix moved nothing), None when the entry kept no table."""
    fac = (e.get("matrix") or {}).get("factors")
    if not isinstance(fac, list):
        return None
    import with_without as WW
    return math.fsum(float(f.get("points") or 0.0) for f in fac
                     if isinstance(f, dict) and f.get("factor") == WW.MIX_FACTOR)


def player_rows(season: int, week: int, rec: dict, stats: dict, scoring: dict, now: datetime,
                sleeper_file: dict | None = None) -> tuple[list[dict], list[dict]]:
    """(graded rows, pending rows) for one ledger week: the owner's board players ("players"). stats:
    {Sleeper id: stat line} (Sleeper's weekly file); sleeper_file: {Sleeper id: projected stat line}
    (Sleeper's projection file, fallback benchmark when the ledger has no sleeper_pts)."""
    rows, pending = [], []
    for pid, e in sorted((rec.get("players") or {}).items()):
        got = entry_row(season, week, pid, e, stats, scoring, now, sleeper_file)
        if got is None:
            continue
        kind, row = got
        if kind == "pending":
            pending.append(row)
            continue
        # He had left the board (dropped) before his game (left_before_kickoff: not just unfrozen).
        row["left_roster"] = left_before_kickoff(rec, e)
        rows.append(row)
    return rows, pending


ROSTER_GROUPS = ("owner", "other", "fa")


def wide_entries(rec: dict) -> dict[str, tuple[str, dict]]:
    """{player id: (roster group, entry)} over the owner's board ("players") and the wide rows ("league"): the
    later version published before his kickoff where both exist. Group: "owner" (on the owner's board or his
    roster), "other" (another team's roster), "fa" (a free agent a board showed)."""
    owner = rec.get("owner_roster_id")
    out = {}

    def pre(e):
        pub, ko = ts(e.get("published_at")), ts(e.get("kickoff_utc"))
        return bool(pub and ko and pub < ko)

    for src in ("league", "players"):
        for pid, e in (rec.get(src) or {}).items():
            have = out.get(pid)
            if have and pre(have[1]) and (not pre(e) or (e.get("published_at") or "") < (have[1].get("published_at") or "")):
                continue
            r = e.get("roster")
            grp = "owner" if (src == "players" and r is None) or (owner is not None and r == owner) \
                else "fa" if r == "fa" else "other"
            out[pid] = (grp, e)
    return out


def wide_rows(season: int, week: int, rec: dict, stats: dict, scoring: dict, now: datetime,
              sleeper_file: dict | None = None) -> tuple[list[dict], list[dict]]:
    """(graded rows, pending rows) over every player the ledger holds this week, each with "group"."""
    rows, pending = [], []
    for pid, (grp, e) in sorted(wide_entries(rec).items()):
        got = entry_row(season, week, pid, e, stats, scoring, now, sleeper_file)
        if got is None:
            continue
        kind, row = got
        row["group"] = grp
        (pending if kind == "pending" else rows).append(row)
    return rows, pending


def grade_wide(rows: list[dict]) -> dict:
    """Accuracy by roster group, and by position within all the rows."""
    groups = {g: summarize([r for r in rows if r.get("group") == g]) for g in ROSTER_GROUPS
              if any(r.get("group") == g for r in rows)}
    return {"all": summarize(rows), "groups": groups,
            "positions": {p: summarize([r for r in rows if r["pos"] == p]) for p in POSITIONS
                          if any(r["pos"] == p for r in rows)},
            "median_positions": summarize([r for r in rows if r["pos"] in MEDIAN_POS])}


def matchup_rows(week: int, rec: dict, matchups: list[dict], grade_median: bool = True) -> list[dict]:
    """The frozen pre-lock win and median-game chances (the ledger's "matchups", last version before the
    first lock) against the week's results (Sleeper /matchups: points). A game whose teams have no points
    yet is left out."""
    snap = ((rec.get("matchups") or {}).get("last") or {})
    pts = {m.get("roster_id"): m.get("points") for m in matchups or [] if m.get("roster_id") is not None}
    scored = [v for v in pts.values() if v]
    med = None
    if grade_median and len(scored) >= 4:
        col = sorted(pts.get(r) or 0.0 for r in pts)
        k = len(col)
        med = (col[(k - 1) // 2] + col[k // 2]) / 2
    out = []
    for g in snap.get("league_games") or []:
        a, b = g.get("a"), g.get("b")
        if not pts.get(a) or not pts.get(b):
            continue
        row = {"week": week, "a": a, "b": b, "p_win": g.get("a_win_prob"),
               "won": 1.0 if pts[a] > pts[b] else 0.5 if pts[a] == pts[b] else 0.0,
               "a_points": pts[a], "b_points": pts[b]}
        if med is not None:
            row["median"] = [(g.get("a_beat_median_prob"), 1.0 if pts[a] > med else 0.0),
                             (g.get("b_beat_median_prob"), 1.0 if pts[b] > med else 0.0)]
        out.append(row)
    return out


def matchup_calibration(rows: list[dict]) -> dict:
    """Brier score of the frozen win chances (and median-game chances) against a coin flip (0.25)."""
    win = [(r["p_win"], r["won"]) for r in rows if r.get("p_win") is not None]
    med = [x for r in rows for x in r.get("median") or [] if x[0] is not None]

    def brier(pairs):
        return round(sum((p - y) ** 2 for p, y in pairs) / len(pairs), 4) if pairs else None

    def bins(pairs):
        out = []
        for lo, hi in ((0, .3), (.3, .45), (.45, .55), (.55, .7), (.7, 1.01)):
            sub = [(p, y) for p, y in pairs if lo <= p < hi]
            if sub:
                out.append({"bin": f"{lo:.2f}–{min(hi, 1):.2f}", "n": len(sub),
                            "mean_p": round(sum(p for p, _ in sub) / len(sub), 3),
                            "share": round(sum(y for _, y in sub) / len(sub), 3)})
        return out

    return {"games": len(win), "brier_win": brier(win), "win_bins": bins(win),
            "median_n": len(med), "brier_median": brier(med), "median_bins": bins(med), "coin_flip": 0.25}


def summarize(rows: list[dict]) -> dict:
    """Our accuracy and calibration on these rows, with Sleeper's on the same rows."""
    if not rows:
        return {"n": 0}
    s = ST._summary(rows, [r["cluster"] for r in rows])
    out = {"n": s["n"], "n_clusters": s["n_clusters"], "mae": s["mae"], "bias": s["bias"], "bias_se": s["bias_se"],
           "bias_z": s["bias_z"], "under": (s.get("under") or {}).get("share"),
           "under_se": (s.get("under") or {}).get("se")}
    if s.get("ranged_n"):
        lo, hi = s["below_p10"]["share"], s["above_p90"]["share"]
        out.update(coverage=round(1 - lo - hi, 3), below_p10=lo, above_p90=hi)
    if s.get("brier"):
        out["brier"] = s["brier"]["model"]
        out["brier_everyone_plays"] = s["brier"]["everyone_plays"]
    paired = [r for r in rows if r.get("sleeper") is not None]
    if paired:
        ours = [r["projection"] - r["actual"] for r in paired]
        slp = [r["sleeper"] - r["actual"] for r in paired]
        d = ST.paired_diff(slp, ours, [r["cluster"] for r in paired])       # + = ours more accurate
        played = [r for r in paired if r["played"]]
        out["sleeper"] = {
            "n": len(paired), "mae_ours": round(d["loss_b"], 2), "mae_sleeper": round(d["loss_a"], 2),
            "gain": round(d["mean"], 2), "gain_pct": round(100 * d["mean"] / d["loss_a"], 1) if d["loss_a"] else None,
            "se": None if d["se"] is None else round(d["se"], 2), "z": None if d["z"] is None else round(d["z"], 2),
            "bias_sleeper": round(-sum(slp) / len(slp), 2),
            "under_sleeper": round(sum(r["actual"] < r["sleeper"] for r in played) / len(played), 3) if played else None,
            "source": sorted({r["sleeper_src"] for r in paired})}
    return out


def blend_vs_own(rows: list[dict]) -> dict:
    """The blend against own_model on the same rows: the blend's published value if he plays (healthy_pts) and
    own_model's (own_pts, recorded beside it), on rows the blend published that played. MAE each, the difference
    (own - blend: + = the blend more accurate) and its SE clustered by team-game (stats.paired_diff)."""
    pr = [r for r in rows if r.get("blend") and r.get("played") and r.get("own_pts") is not None
          and r.get("healthy_pts") is not None]
    if not pr:
        return {"n": 0}
    cl = [r["cluster"] for r in pr]
    d = ST.paired_diff([r["own_pts"] - r["actual"] for r in pr], [r["healthy_pts"] - r["actual"] for r in pr], cl)
    return {"n": len(pr), "n_clusters": len(set(cl)), "mae_blend": round(d["loss_b"], 2),
            "mae_own": round(d["loss_a"], 2), "diff": round(d["mean"], 3),
            "se": None if d.get("se") is None else round(d["se"], 3),
            "z": None if d.get("z") is None else round(d["z"], 2)}


def lean_vs_raw(rows: list[dict]) -> dict:
    """The line lean on its own: the blend's published value if he plays (healthy_pts, leaned) against its median
    before the lean (median_raw), on blend rows that played with a lean weight over 0. Entries without the fields
    (before they were recorded) are left out. Difference = the unleaned error − the leaned (+ = the lean helped)."""
    pr = [r for r in rows if r.get("blend") and r.get("played") and (r.get("lean") or 0) > 0
          and r.get("median_raw") is not None and r.get("healthy_pts") is not None]
    if not pr:
        return {"n": 0}
    cl = [r["cluster"] for r in pr]
    d = ST.paired_diff([r["median_raw"] - r["actual"] for r in pr], [r["healthy_pts"] - r["actual"] for r in pr], cl)
    return {"n": len(pr), "n_clusters": len(set(cl)), "mae_leaned": round(d["loss_b"], 2),
            "mae_raw": round(d["loss_a"], 2), "diff": round(d["mean"], 3),
            "se": None if d.get("se") is None else round(d["se"], 3),
            "z": None if d.get("z") is None else round(d["z"], 2)}


def grade(rows: list[dict]) -> dict:
    """Overall, per position, per week, per position x model (matrix / own_model)."""
    by = lambda key: {k: summarize([r for r in rows if key(r) == k])  # noqa: E731
                      for k in sorted({key(r) for r in rows}, key=str)}
    pos_order = lambda d: {p: d[p] for p in POSITIONS if p in d}  # noqa: E731
    model = {}
    for pos in POSITIONS:
        sub = [r for r in rows if r["pos"] == pos]
        if sub:
            model[pos] = {lab: summarize([r for r in sub if r["own_model"] is flag and not r.get("blend")])
                          for lab, flag in (("matrix", False), ("own_model", True))
                          if any(r["own_model"] is flag and not r.get("blend") for r in sub)}
            if any(r.get("blend") for r in sub):     # the model blend's numbers (ledger own_model "blend")
                model[pos]["blend"] = summarize([r for r in sub if r.get("blend")])
            # our model's rows by how the number was fitted (ledger own_fit; own_model.FIT_MODE); the blend's
            # rows are its own bucket above, never an own_model fit's
            own = [r for r in sub if r["own_model"] and not r.get("blend")]
            for f in sorted({r.get("own_fit") for r in own if r.get("own_fit")}):
                model[pos][f"own_model ({f})"] = summarize([r for r in own if r.get("own_fit") == f])
    bvo = {pos: blend_vs_own([r for r in rows if r["pos"] == pos]) for pos in POSITIONS
           if any(r.get("blend") and r["pos"] == pos for r in rows)}
    if bvo:
        bvo["all"] = blend_vs_own(rows)
    lean = {pos: lean_vs_raw([r for r in rows if r["pos"] == pos]) for pos in POSITIONS
            if any((r.get("lean") or 0) > 0 and r["pos"] == pos for r in rows)}
    return {"overall": summarize(rows), "positions": pos_order(by(lambda r: r["pos"])),
            "weeks": by(lambda r: r["week"]), "by_model": model, "blend_vs_own": bvo, "lean_vs_raw": lean,
            "median_positions": summarize([r for r in rows if r["pos"] in MEDIAN_POS]),
            "weeks_graded": sorted({r["week"] for r in rows})}


# ---------------------------------------------------------------------------
# The switch's own level shift: the same player just before and after it
# ---------------------------------------------------------------------------
def switch_jumps(versions: list[dict], switches: dict = SWITCHES) -> list[dict]:
    """For each player and each switch at his position: his last published number before the
    switch reached main and his first after it, both before his kickoff. versions: the week's
    ledger records oldest first (history())."""
    out = []
    series: dict[str, list[tuple[datetime, dict]]] = {}
    for v in versions:
        for pid, e in (v.get("players") or {}).items():
            pub, ko = ts(e.get("published_at")), ts(e.get("kickoff_utc"))
            if pub is None or e.get("exp_pts") is None or (ko and pub > ko):
                continue
            s = series.setdefault(pid, [])
            if not s or s[-1][0] != pub:
                s.append((pub, e))
    for pid, s in series.items():
        pos = s[-1][1].get("pos")
        sw = ts(switches.get(pos))
        if not sw:
            continue
        before = [x for x in s if x[0] < sw]
        after = [x for x in s if x[0] >= sw]
        if not before or not after:
            continue
        (tb, eb), (ta, ea) = before[-1], after[0]
        hb, ha = eb.get("healthy_pts") or eb["exp_pts"], ea.get("healthy_pts") or ea["exp_pts"]
        if not hb:
            continue                       # nothing published (IR): no level to compare
        out.append({"id": pid, "name": ea.get("name"), "pos": pos, "before": eb["exp_pts"], "after": ea["exp_pts"],
                    "healthy_before": hb, "healthy_after": ha,
                    "pct": round(100 * (ha / hb - 1), 1),
                    "hours_apart": round((ta - tb).total_seconds() / 3600, 1),
                    "published_before": eb.get("published_at"), "published_after": ea.get("published_at")})
    return sorted(out, key=lambda j: (POSITIONS.index(j["pos"]), j["name"] or ""))


# ---------------------------------------------------------------------------
# Decisions
# ---------------------------------------------------------------------------
def _feasible(players: list[tuple[str, str]], slots: list[str]) -> bool:
    """Can these (id, pos) all start in these slots? Bipartite matching (tiny)."""
    return LU.feasible([pos for _, pos in players], slots)


def best_lineup(pool: dict[str, tuple[str, float]], slots: list[str]) -> list[str]:
    """Highest-scoring legal lineup (lineup.py), the players in slot order.
    Ties: the same players the old greedy (best first, each kept if all chosen can still start)
    picked from the same pool order, as both take the player listed first. lineup_grade builds the
    pool from a set of ids, so between runs two players with equal points can swap, as before;
    only best["points"] is read (tests/test_switch_views.py)."""
    ids = LU.best_lineup(slots, list(pool), {k: v[1] for k, v in pool.items()}, pos={k: v[0] for k, v in pool.items()})
    return [i for i in ids if i is not None]


def board_followed(entries: dict[str, dict], slots: list[str]) -> list[str]:
    """The lineup had the owner followed the board at every lock: players in kickoff order, each
    started if his last pre-kickoff suggestion was "start" and a slot is still free. (A later
    "start" can be conditional on the owner having ignored an earlier call; it then finds no room.)"""
    chosen: list[tuple[str, str]] = []
    for pid, e in sorted(entries.items(), key=lambda kv: (kv[1].get("kickoff_utc") or "", kv[0])):
        if e.get("suggested") == "start" and e.get("pos") in POSITIONS and \
                _feasible(chosen + [(pid, e["pos"])], slots):
            chosen.append((pid, e["pos"]))
    return [pid for pid, _ in chosen]


def lineup_grade(rec: dict, actual: dict[str, float], pending: set, my_matchup: dict | None,
                 slots: list[str]) -> dict:
    """Owner's lineup (Sleeper), the board followed at each lock, the board's pre-lock lineup and
    the best possible from the week's roster. actual: {id: points} (0 if he didn't play)."""
    entries = {pid: e for pid, e in (rec.get("players") or {}).items()}
    starting = LU.starting_slots(slots)
    roster = set((my_matchup or {}).get("players") or entries)
    pool = {pid: (entries[pid]["pos"], actual.get(pid, 0.0)) for pid in roster
            if pid in entries and entries[pid].get("slot") != "IR" and entries[pid].get("pos") in POSITIONS}
    total = lambda ids: round(sum(actual.get(i, 0.0) for i in ids if i), 2)  # noqa: E731
    owner = [s for s in ((my_matchup or {}).get("starters") or []) if s and s != "0"]
    follow = board_followed({p: entries[p] for p in pool}, starting)
    best = best_lineup(pool, starting)
    prelock = [x["player_id"] for x in ((rec.get("decisions") or {}).get("lineup") or [])]
    name = lambda i: (entries.get(i) or {}).get("name") or i  # noqa: E731
    calls = []
    for pid in sorted(set(follow) ^ set(owner), key=lambda i: (entries.get(i, {}).get("kickoff_utc") or "", i)):
        calls.append({"id": pid, "name": name(pid), "board": "start" if pid in follow else "bench",
                      "owner": "start" if pid in owner else "bench", "points": actual.get(pid, 0.0),
                      "pending": pid in pending})
    return {"owner": {"ids": owner, "points": total(owner)},
            "board_followed": {"ids": follow, "points": total(follow)},
            "board_prelock": {"ids": prelock, "points": total(prelock),
                              "published_at": (rec.get("decisions") or {}).get("published_at")},
            "best": {"ids": best, "points": total(best)},
            "disagreements": calls, "pending": sorted(name(p) for p in pending if p in roster),
            "sleeper_points": (my_matchup or {}).get("points")}


def rostered_at(rosters: list[dict], transactions: list[dict], when: datetime) -> set[str]:
    """Every player on a roster at `when`: today's rosters with later completed moves undone."""
    on = {p for r in rosters for p in (r.get("players") or [])}
    later = [t for t in transactions if t.get("status") == "complete"
             and (t.get("status_updated") or t.get("created") or 0) / 1000 > when.timestamp()]
    for t in sorted(later, key=lambda t: -(t.get("status_updated") or t.get("created") or 0)):
        on -= set(t.get("adds") or {})
        on |= set(t.get("drops") or {})
    return on


def kdef_grade(rec: dict, actual_all: dict[str, tuple[str, float]], rostered: set[str]) -> list[dict]:
    """The frozen K/DEF advice against how the free agents at the position actually scored.
    actual_all: {id: (pos, points, name)} for every K and DEF who played this week."""
    out = []
    adv = (rec.get("decisions") or {}).get("kdef_advice") or {}
    lineup = {x["slot"]: x["player_id"] for x in ((rec.get("decisions") or {}).get("lineup") or [])}
    for key, pos in (("kicker", "K"), ("defense", "DEF")):
        kept = lineup.get(pos)
        fa = sorted(((nm, v) for p, (ps, v, nm) in actual_all.items() if ps == pos and p not in rostered),
                    key=lambda kv: -kv[1])
        if kept is None or kept not in actual_all:
            continue
        kept_pts = actual_all[kept][1]
        beat = sum(1 for _, v in fa if v > kept_pts)
        out.append({"pos": pos, "advice": [a.get("kind") for a in (adv.get(key) or [])],
                    "text": [a.get("text") for a in (adv.get(key) or [])], "kept": kept, "kept_points": kept_pts,
                    "free_agents": len(fa), "fa_beat_kept": beat,
                    "fa_median": round(sorted(v for _, v in fa)[len(fa) // 2], 1) if fa else None,
                    "fa_best": fa[0] if fa else None})
    return out


def waiver_grade(rec: dict, actual: dict[str, float]) -> list[dict]:
    out = []
    for t in ((rec.get("decisions") or {}).get("waiver_targets") or []):
        pid = t.get("player_id")
        out.append({"name": t.get("name"), "pos": t.get("pos"), "this_week": t.get("this_week"),
                    "points": actual.get(pid), "gain": t.get("gain"), "bid": t.get("bid"), "drop": t.get("drop")})
    return out


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
def _f(x, k=1, sign=False):
    if x is None:
        return "–"
    return f"{x:+.{k}f}" if sign else f"{x:.{k}f}"


def _pm(m, se, k=1):
    return f"{_f(m, k, True)} ± {_f(se, k)}" if se is not None else f"{_f(m, k, True)} (SE n/a)"


def _pct(x):
    return "–" if x is None else f"{100 * x:.0f}%"


def table(groups: dict, label: str) -> list[str]:
    lines = [f"| {label} | n | MAE | bias ± SE | under | 10–90% coverage | MAE ours / Sleeper (paired n) | ours vs Sleeper |",
             "|---|---|---|---|---|---|---|---|"]
    for k, s in groups.items():
        if not s.get("n"):
            continue
        sl = s.get("sleeper") or {}
        vs = "–" if not sl else (f"{_f(sl['gain'], 2, True)} pts ({_f(sl['gain_pct'], 1, True)}%)"
                                 + (f", z {_f(sl['z'], 1)}" if sl.get("z") is not None else ""))
        lines.append(f"| {k} | {s['n']} | {_f(s['mae'])} | {_pm(s['bias'], s['bias_se'])} | {_pct(s.get('under'))} | "
                     f"{_pct(s.get('coverage'))} | {_f(sl.get('mae_ours'))} / {_f(sl.get('mae_sleeper'))} ({sl.get('n', 0)}) | {vs} |")
    return lines


def markdown(res: dict) -> str:
    g = res["grade"]
    L = [f"# Scorecard {res['season']}: what the site published, graded",
         "",
         f"Built {res['built_at']} by `scripts/grade_ledger.py` from the prediction ledger ({res['ledger_source']}). "
         "Actual points: league scoring on Sleeper's weekly stat lines. Bias = actual − published (positive: we ran low). "
         "Under = share of those who played who scored under the projection (median target 50% at QB/RB/WR/TE). "
         "Coverage = share inside the published 10–90% range (target 80%). SEs are clustered by team-game and "
         f"withheld with fewer than {ST.MIN_CLUSTERS} games.",
         "",
         "## How much evidence there is",
         ""]
    L += [f"- {x}" for x in res["evidence"]]
    L += ["", "## Accuracy by position", ""] + table(g["positions"], "Position") + ["", "Overall:", ""] + \
        table({"All": g["overall"], "QB/RB/WR/TE": g["median_positions"]}, "") + [""]
    if g["overall"].get("brier") is not None:
        o = g["overall"]
        L += [f"Chance of playing: Brier {o['brier']:.3f} against {o['brier_everyone_plays']:.3f} for \"everyone plays\".", ""]
    L += ["## By week", ""] + table(g["weeks"], "Week") + [""]
    L += ["## Before and after the switch to our own model", "",
          "Rows split by which model published the frozen number (the switch reached main: "
          + ", ".join(f"{p} {SWITCHES[p][5:16].replace('T', ' ')} UTC" for p in POSITIONS) + ").", ""]
    rows = []
    for pos, d in g["by_model"].items():
        for lab, s in d.items():
            rows.append((f"{pos} · {lab}", s))
    L += table(dict(rows), "Position · model") + [""]
    if g.get("blend_vs_own"):
        L += ["### The blend against our own model (same rows)", "",
              "Value if he plays, on rows the blend published that played: the blend's number against own_model's "
              "recorded beside it. Difference = own_model's error − the blend's (+ = the blend more accurate); SE "
              "clustered by team-game.", "",
              "| Position | rows | games | blend MAE | own MAE | difference | SE | z |", "|---|---|---|---|---|---|---|---|"]
        for pos, b in g["blend_vs_own"].items():
            if b.get("n"):
                L.append(f"| {pos} | {b['n']} | {b['n_clusters']} | {_f(b['mae_blend'], 2)} | {_f(b['mae_own'], 2)} | "
                         f"{_f(b['diff'], 2, True)} | {_f(b['se'], 2)} | {_f(b['z'], 1)} |")
        L.append("")
    if g.get("lean_vs_raw"):
        L += ["### The line lean on its own (same rows)", "",
              "Blend rows that played with a lean weight over 0: the published value if he plays against the blend's "
              "median before the lean. Difference = the unleaned error − the leaned (+ = the lean helped); SE "
              "clustered by team-game.", "",
              "| Position | rows | games | leaned MAE | unleaned MAE | difference | SE | z |",
              "|---|---|---|---|---|---|---|---|"]
        for pos, b in g["lean_vs_raw"].items():
            if b.get("n"):
                L.append(f"| {pos} | {b['n']} | {b['n_clusters']} | {_f(b['mae_leaned'], 2)} | {_f(b['mae_raw'], 2)} | "
                         f"{_f(b['diff'], 2, True)} | {_f(b['se'], 2)} | {_f(b['z'], 1)} |")
        L.append("")
    if res.get("season_guard") is not None:
        sg = res["season_guard"]
        L += ["### Season guard", "",
              "Each guarded change's season so far against the same rows without it (z clustered by team-game; "
              "negative = it misses by more). It flags below z -2 after 6 graded weeks and only tells: no number "
              f"changes until the owner says the word. State read from `{sg.get('source')}`.", ""]
        L += [f"- {x}" for x in sg.get("lines") or []] + [""]
    if res.get("jumps"):
        L += ["### The switch's own level shift (same player, same week)", "",
              "Last number published before the switch reached main against the first after it, both before his kickoff "
              "(value if he plays). Other inputs moved too in between (news, lines), so this is an upper bound on "
              "what the switch alone did.", "",
              "| Player | Pos | before | after | change | hours apart |", "|---|---|---|---|---|---|"]
        for j in res["jumps"]:
            L.append(f"| {j['name']} | {j['pos']} | {_f(j['healthy_before'])} | {_f(j['healthy_after'])} | "
                     f"{_f(j['pct'], 0, True)}% | {_f(j['hours_apart'])} |")
        L.append("")
    L += ["## Players", "", "| Week | Player | Pos | model | published | range | p(play) | actual | Sleeper* |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(res["rows"], key=lambda r: (r["week"], POSITIONS.index(r["pos"]), r["name"] or "")):
        L.append(f"| {r['week']} | {r['name']} | {r['pos']} | {'blend' if r.get('blend') else 'own' if r['own_model'] else 'matrix'} | "
                 f"{_f(r['projection'])}{' (dropped before kickoff)' if r.get('left_roster') else ''} | "
                 f"{_f(r['p10'])}–{_f(r['p90'])} | {_f(r['p_play'], 2)} | {_f(r['actual'])}"
                 f"{'' if r['played'] else ' (DNP)'} | {_f(r['sleeper'])} |")
    L += ["", "*Sleeper: " + res["sleeper_note"], ""]
    if res["pending"]:
        L += ["Not graded: " + "; ".join(f"{p['name']} (week {p['week']}, {p['why']})" for p in res["pending"]), ""]
    L += ["## Decisions", ""]
    for w, d in sorted(res["decisions"].items()):
        lg = d["lineup"]
        L += [f"### Week {w}", "",
              f"- **Lineup:** owner started {_f(lg['owner']['points'])} (Sleeper: {_f(lg['sleeper_points'], 2)}); "
              f"the board followed at every lock {_f(lg['board_followed']['points'])}; the board's lineup at the first lock "
              f"({lg['board_prelock']['published_at']}) {_f(lg['board_prelock']['points'])}; best possible "
              f"{_f(lg['best']['points'])}."
              + (f" Pending: {', '.join(lg['pending'])}." if lg["pending"] else "")]
        for c in lg["disagreements"]:
            L.append(f"  - {c['name']}: board {c['board']}, owner {c['owner']}, scored {_f(c['points'])}"
                     + (" (pending)" if c["pending"] else ""))
        L.append(f"- **Late swaps:** {len(d['late_swap'])} published." + ("" if not d["late_swap"] else " "
                 + "; ".join(s.get("text") or s.get("name") or "" for s in d["late_swap"])))
        if d["waivers"]:
            L.append("- **Waiver targets:** " + "; ".join(
                f"{t['name']} ({t['pos'] or ''}) scored {_f(t['points'])}" + (f" vs {_f(t['this_week'])} projected" if t.get('this_week') is not None else "")
                for t in d["waivers"]))
        else:
            L.append("- **Waiver targets:** none published at the first lock.")
        for k in d["kdef"]:
            best = k["fa_best"]
            L.append(f"- **{k['pos']} advice ({', '.join(k['advice']) or 'none'}):** kept scored {_f(k['kept_points'])}; "
                     f"{k['fa_beat_kept']} of {k['free_agents']} free agents scored more (median {_f(k['fa_median'])}, "
                     f"best {best[0] if best else '–'} {_f(best[1] if best else None)}).")
        m = d.get("matchup") or {}
        if m:
            L.append(f"- **Matchup:** published win chance {_pct(m.get('win_prob'))}, my mean {_f(m.get('my_mean'))} vs "
                     f"{_f(m.get('their_mean'))}; result {m.get('result')} {_f(m.get('my_points'), 2)}–{_f(m.get('their_points'), 2)}"
                     + (" (my side has games pending)" if m.get("partial") else "") + ".")
        L.append("")
    L += ["## Findings", ""] + [f"- {x}" for x in res["findings"]] + [""]
    L += wide_markdown(res)
    return "\n".join(L)


def wide_markdown(res: dict) -> list[str]:
    """Every player the ledger holds, by roster, and the frozen matchup odds' calibration (the sections above
    stay the owner's board only)."""
    wd, mc = res.get("wide") or {}, (res.get("matchups") or {}).get("calibration") or {}
    L = []
    if wd.get("n"):
        g = wd["grade"]
        L += ["## Every player the boards showed", "",
              f"All {wd['n']} graded player-weeks the ledger holds (weeks {', '.join(map(str, wd['weeks']))}): the "
              "owner's board, every other roster, and the free agents any board showed. The tables above are the "
              f"owner's board only. {wd['pending']} not graded.", ""]
        L += table({{"owner": "Owner's roster", "other": "Other rosters", "fa": "Free agents shown"}[k]: v
                    for k, v in g["groups"].items()} | {"All": g["all"], "QB/RB/WR/TE": g["median_positions"]},
                   "Roster") + [""]
        L += table(g["positions"], "Position") + [""]
    if mc.get("games"):
        L += ["## Matchup odds, calibrated", "",
              f"Every game's win chance frozen before the week's first lock: {mc['games']} games, Brier "
              f"{_f(mc['brier_win'], 3)} (a coin flip scores 0.250)."
              + (f" Median game: {mc['median_n']} team-weeks, Brier {_f(mc['brier_median'], 3)}."
                 if mc.get("median_n") else ""), "",
              "| Win chance | games | mean chance | share won |", "|---|---|---|---|"]
        L += [f"| {b['bin']} | {b['n']} | {_pct(b['mean_p'])} | {_pct(b['share'])} |" for b in mc["win_bins"]]
        L.append("")
    return L


# ---------------------------------------------------------------------------
# Main (network: Sleeper's stats, projections, league)
# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--ledger", default=None, help="a checked-out ledger directory")
    ap.add_argument("--git-ref", default=None, help="read the ledger from this git ref (default: ledger.ledger_ref(), "
                                                    "the private repo's branch fetched as ledger/ledger)")
    ap.add_argument("--out", default=str(ROOT / "reports" / "scorecard_{season}"))
    ap.add_argument("--guard", default=None,
                    help="the season guard's state file (default: $SEASON_GUARD_STATE, else .cache/season_guard.json "
                         "if present, else data/season_guard.json), merged with data/season_guard.json's entries")
    a = ap.parse_args()
    if not a.ledger and not a.git_ref:
        import ledger as LG
        a.git_ref = LG.ledger_ref()
        if subprocess.run(["git", "rev-parse", "--verify", "-q", a.git_ref], capture_output=True, cwd=ROOT).returncode:
            raise SystemExit(LG.missing_ref_message(a.git_ref))
    from actuals import _proj_files, week_projections, week_stats
    from sources import Fetcher
    now = datetime.now(timezone.utc)
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    scoring, slots = league["scoring_settings"], league["roster_positions"]
    weeks = load_weeks(a.season, Path(a.ledger) if a.ledger else None, a.git_ref)
    rosters = f.sleeper(f"/league/{cfg['league_id']}/rosters")
    all_rows, all_pending, decisions, jumps = [], [], {}, []
    wide_all, wide_pend, game_rows = [], [], []
    po_start = (league.get("settings") or {}).get("playoff_week_start") or 99
    stats_by_week = {}
    for w, rec in sorted(weeks.items()):
        st = week_stats(f, a.season, w, final=False)
        stats_by_week[w] = st
        proj = week_projections(f, a.season, w)
        rows, pending = player_rows(a.season, w, rec, st, scoring, now, proj)
        all_rows += rows
        all_pending += pending
        wr, wp = wide_rows(a.season, w, rec, st, scoring, now, proj)
        wide_all += wr
        wide_pend += wp
        if a.git_ref:
            jumps += [dict(j, week=w) for j in switch_jumps(history(a.season, w, a.git_ref))]
        actual = {r["id"]: r["actual"] for r in rows}
        matchups = f.sleeper(f"/league/{cfg['league_id']}/matchups/{w}") or []
        game_rows += matchup_rows(w, rec, matchups, grade_median=w < po_start)
        mine = next((m for m in matchups if m.get("roster_id") == cfg["roster_id"]), None)
        theirs = BR.opponent(matchups, cfg["roster_id"])     # a bye (null matchup_id) has no opponent
        pend_ids = {p["id"] for p in pending}
        dec = rec.get("decisions") or {}
        tx = []
        for tw in (w, w + 1):
            tx += f.sleeper(f"/league/{cfg['league_id']}/transactions/{tw}") or []
        when = ts(dec.get("published_at")) or now
        kd_actual = {}
        for r in _proj_files(f, a.season, w, 30 * 86400):
            pl = r.get("player") or {}
            pid, pos = r.get("player_id"), pl.get("position")
            if pos in ("K", "DEF") and _played(st.get(pid), pos):
                nm = pid if pos == "DEF" else f"{pl.get('first_name', '')} {pl.get('last_name', '')}".strip()
                kd_actual[pid] = (pos, _score(st[pid], scoring), nm)
        m_out = None
        if mine and dec.get("matchup"):
            mm = dec["matchup"]
            mine_pending = any(p in pend_ids for p in (mine.get("starters") or []))
            res = "win" if (mine.get("points") or 0) > (theirs or {}).get("points", 0) else "loss"
            m_out = {**mm, "my_points": mine.get("points"), "their_points": (theirs or {}).get("points"),
                     "result": res, "partial": mine_pending}
        decisions[w] = {"lineup": lineup_grade(rec, actual, pend_ids, mine, slots),
                        "late_swap": dec.get("late_swap") or [], "waivers": waiver_grade(rec, actual),
                        "kdef": kdef_grade(rec, kd_actual, rostered_at(rosters, tx, when)), "matchup": m_out}
    g = grade(all_rows)
    n_own = sum(1 for r in all_rows if r["own_model"] and not r.get("blend"))
    n_blend = sum(1 for r in all_rows if r.get("blend"))
    first = min(weeks) if weeks else None
    evidence = [f"The ledger covers week(s) {', '.join(map(str, sorted(weeks))) or 'none'} of {a.season}"
                + (f": it started recording in Week {first}, so earlier weeks have no published record." if first and first > 1
                   else "."),
                f"The sections up to Findings hold only the owner's board: {len(all_rows)} graded player-weeks "
                f"({n_own} published by our own model" + (f", {n_blend} by the blend" if n_blend else "") + f"), "
                f"{len(all_pending)} not graded.",
                "With one week the warnings' bar (2+ SE over 3+ graded weeks) cannot be reached; no SE exists below "
                f"{ST.MIN_CLUSTERS} team-games in a group. Read every number below as a description, not a test."]
    sl_src = sorted({r["sleeper_src"] for r in all_rows if r.get("sleeper_src")})
    sleeper_note = ("the ledger's sleeper_pts (published beside ours)" if sl_src == ["ledger"] else
                    "Sleeper's projection file as fetched after the games, not point-in-time (Sleeper edits it after "
                    "kickoff: a player later ruled out loses his projection and is left out of the comparison). "
                    "The ledger records Sleeper's published number from 1 Dec 2026.")
    res = {"season": a.season, "built_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "ledger_source": a.ledger or f"git {a.git_ref}", "grade": g, "rows": all_rows, "pending": all_pending,
           "jumps": jumps, "decisions": decisions, "evidence": evidence, "sleeper_note": sleeper_note,
           "findings": findings(g, jumps, decisions),
           # Every player the ledger holds (owner's board, other rosters, shown free agents) and every game's odds.
           "wide": {"grade": grade_wide(wide_all), "n": len(wide_all), "pending": len(wide_pend),
                    "weeks": sorted({r["week"] for r in wide_all})},
           "matchups": {"rows": game_rows, "calibration": matchup_calibration(game_rows)}}
    # The season guard's ledger kinds (QB hurt chance, QB own model, teammate-in-doubt mix): their seasons are
    # evaluated here from the graded rows, the owner's board and the wide rows (no second model, 0 training minutes).
    try:
        import season_guard as SG
        _, sg_notes = SG.write_ledger_state(a.season, ledger_guard_rows(all_rows, wide_all),
                                            actual_of=actual_lookup(stats_by_week, scoring),
                                            graded_weeks=graded_weeks(all_rows + wide_all, all_pending + wide_pend))
    except Exception as ex:  # noqa: BLE001  (never a failed grade)
        sg_notes = [f"season guard (ledger): failed softly ({type(ex).__name__})"]
    for n in sg_notes:
        print(n)
    res["season_guard"] = season_guard_block(a.guard, a.season)
    out = Path(a.out.format(season=a.season))
    out.with_suffix(".json").write_text(json.dumps(res, indent=1, default=str))
    out.with_suffix(".md").write_text(markdown(res))
    print(markdown(res))


def ledger_guard_rows(rows: list[dict], wide: list[dict]) -> list[dict]:
    """Pure: one graded row per player-week for the season guard's ledger kinds: the owner's board row where both
    hold him (the same entry), else the wide row."""
    seen = {(r["week"], r["id"]) for r in rows}
    return list(rows) + [r for r in wide if (r["week"], r["id"]) not in seen]


def actual_lookup(stats_by_week: dict, scoring: dict):
    """Pure: (player id, week, pos) -> Sleeper's scored points under league scoring for that week (0.0 when he
    did not play, as entry_row), or None when the week's stat lines were not read (no week, an empty file): the
    rest-of-season guard counts those as missing (season_guard.ledger_ros_pairs), never filled in."""
    def actual_of(pid, week, pos=None):
        st = stats_by_week.get(int(week))
        if not st:
            return None
        line = st.get(str(pid))
        return _score(line, scoring) if (line and _played(line, pos or "")) else 0.0
    return actual_of


def graded_weeks(rows: list[dict], pending: list[dict]) -> set:
    """Pure: the weeks graded so far: a graded row and no row still waiting for its game ("game not final")."""
    waiting = {r["week"] for r in pending if r.get("why") == "game not final"}
    return {r["week"] for r in rows} - waiting


def season_guard_block(path: str | None, season: int) -> dict:
    """{source, lines, warnings}: the guard's state (merged with data/season_guard.json) read softly."""
    try:
        import season_guard as SG
        src = Path(path) if path else SG.state_path()
        doc, warns = SG.load_merged(src)
        return {"source": str(src.relative_to(ROOT) if src.is_absolute() and src.is_relative_to(ROOT) else src),
                "lines": season_guard_lines(doc, season), "warnings": warns}
    except Exception as e:  # noqa: BLE001  (the scorecard stands without it)
        return {"source": str(path), "lines": [f"Not evaluated ({type(e).__name__})."], "warnings": []}


def season_guard_lines(doc: dict | None, season: int) -> list[str]:
    """Pure (no network): the scorecard's Season guard lines. One per guarded change (season_guard.wrap_line);
    for a fire, the week, z, rows and points; for a change or file not evaluated, the reason."""
    import season_guard as SG
    if not isinstance(doc, dict) or doc.get("state") == SG.NOT_EVALUATED:
        why = doc.get("why") if isinstance(doc, dict) else None
        return [f"Not evaluated{f' ({why})' if why else ''}: no guarded change was read."]
    out = []
    for e in doc.get("changes") or []:
        if not isinstance(e, dict):
            continue
        lab = SG._label(e)
        if e.get("state") == SG.NOT_EVALUATED:
            out.append(f"{lab}: not evaluated" + (f" ({e['why']})." if e.get("why") else "."))
            continue
        line = SG.wrap_line(e, season)
        if not line:
            out.append(f"{lab}: no graded week of {season} yet; watching.")
            continue
        out.append(line)
        r = SG._fire_row(e, season)
        if r is not None:
            out.append(f"{lab}: flagged after Week {r['week']}: z {SG._fz(r.get('z'))}, {r.get('rows')} rows, "
                       f"{_f(r.get('points'), 1, True)} points season to date (negative = more miss with it).")
        st = SG.season_state(e, season) or {}
        if isinstance(st.get("owner"), dict) and st["owner"].get("word"):
            out.append(f"{lab}: owner's word \"{st['owner']['word']}\" ({st['owner'].get('at', '')}).")
    return out or ["No guarded change."]


def findings(g: dict, jumps: list[dict], decisions: dict) -> list[str]:
    """Plain-English findings the numbers support (and no more)."""
    out = []
    o = g["overall"]
    if o.get("n"):
        out.append(f"Overall bias {_pm(o['bias'], o['bias_se'])} over {o['n']} player-weeks; "
                   f"{_pct(o.get('under'))} of those who played scored under our number.")
    for pos, s in g["positions"].items():
        z = s.get("bias_z")
        if z is not None and abs(z) >= ST.WARN_SE and len(g["weeks_graded"]) >= ST.WARN_MIN_WEEKS:
            out.append(f"{pos}: bias {_pm(s['bias'], s['bias_se'])}, past the 2 SE bar over 3+ weeks: investigate.")
    m = g.get("median_positions") or {}
    if m.get("n"):
        out.append(f"QB/RB/WR/TE (median projections): {_pct(m.get('under'))} of {m['n']} scored under (target 50%); "
                   f"10–90% coverage {_pct(m.get('coverage'))} (target 80%).")
    sl = o.get("sleeper") or {}
    if sl:
        out.append(f"Against Sleeper on the same {sl['n']} rows: MAE {_f(sl['mae_ours'])} vs {_f(sl['mae_sleeper'])} "
                   f"({_f(sl['gain_pct'], 1, True)}%" + (f", z {_f(sl['z'], 1)}" if sl.get('z') is not None else "")
                   + ("; Sleeper's file was fetched after the games" if "file_after_kickoff" in sl["source"] else "")
                   + ").")
    own = {p: d.get("own_model", {}).get("n", 0) for p, d in g["by_model"].items()}
    out.append("Rows published by our own model, per position: " + ", ".join(
        f"{p} {own.get(p, 0)}" for p in POSITIONS) + ". Too few to judge the switch on outcomes.")
    if jumps:
        by_pos = {}
        for j in jumps:
            by_pos.setdefault(j["pos"], []).append(j["pct"])
        out.append("Level shift at the switch (same player): " + "; ".join(
            f"{p} {', '.join(f'{x:+.0f}%' for x in v)}" for p, v in by_pos.items()) + ".")
    for w, d in sorted(decisions.items()):
        lg = d["lineup"]
        out.append(f"Week {w} lineup: following the board at each lock would have scored "
                   f"{_f(lg['board_followed']['points'] - lg['owner']['points'], 1, True)} vs the owner's lineup; "
                   f"best possible was {_f(lg['best']['points'] - lg['owner']['points'], 1, True)}.")
    return out


if __name__ == "__main__":
    main()
