"""Derivation series job 6, task 2: the stash bars (reports/derived_keeper.md, "Stash bars").

Research only (numpy; never imported at runtime). Nothing live changes: keepers.stash_odds and keepers.stash_list
are called unchanged, with keepers.STASH_MIN_ADD / CONTENDER_P / STASH_SUGGEST_ADD passed by setting the module
constants for the call and restoring them. The replay is Stage 8's and the cut re-check's, imported, never copied:
scripts/dev/kproj/kproj_prep.py (strict refits before each origin), scripts/dev/carrygames/carry_score.py (the games
fix refitted before each origin), scripts/dev/stage7/bars_score.lineup (the six skill spots).

    python3 scripts/dev/keeperbars/stash.py prep  <scratch>    # kprep.pkl (offline), then stash_rows.pkl (the odds)
    python3 scripts/dev/keeperbars/stash.py score <scratch> [--record]   # stash.json (+ the registry's result lines)

<scratch>/lg holds the 2023-25 leagues' weekly matchups (public Sleeper data, not in the shared cache),
<scratch>/stats the Week 1 stat lines task 1 fetched, <scratch>/cuts the walk-forward RB/WR/TE frame
(cuts_POS.npz: season, week, pid, ref = the projection, y = the points; scripts/dev/stage6/cuts.py frame).
"""
from __future__ import annotations

import csv
import json
import math
import pickle
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
for d in ("scripts", "scripts/dev/stage7", "scripts/dev/stage8", "scripts/dev/kproj", "scripts/dev/carrygames"):
    sys.path.insert(0, str(ROOT / d))

import keepers as K  # noqa: E402
import keepers_fit as KF  # noqa: E402
import protocol as P  # noqa: E402
import sim_fit as SF  # noqa: E402
import research_rival_demand as R  # noqa: E402
import bars_score as B  # noqa: E402
import keeper_cut_score as SC  # noqa: E402
import kproj_prep as KP  # noqa: E402
import carry_score as CS  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_keeper_bars_20261229.jsonl"
ORIGINS = [2023, 2024, 2025]                 # the season the stash is made in; the keeper outcome is the next
WEEKS = [5, 8, 11, 14]
POS = ("QB", "RB", "WR", "TE")
CLAIM = 0.39                                 # a $1 claim in points (Stage 5/7/8's scale)
BOOT = 2000
THIN = 30                                    # team-seasons (reports/derivation_protocol.md section 2)
LATE, EARLY = ("team", 0.0, 4, False, False, None), ("team", 0.25, 4, False, False, None)   # the wired games fix
CTL = (K.STASH_MIN_ADD, K.CONTENDER_P)       # (0.5, 0.25)
CTL_S = K.STASH_SUGGEST_ADD                  # 3.0
MIN_GRID = [0, 0.25, 0.5, 1, 1.5, 2, 3, 4, 6]
CP_GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]
MIN_EXT = [8, 10, 15]                        # past the registered upper edge (0 is the floor: under it a row lowers my keepers)
CP_EXT = [0.0, 0.60, 0.80, 1.01]             # 0 = every row a contender; 1.01 = nobody (only the cheap rule shows rows)
SUG_GRID = [0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10]
SUG_EXT = [0.0, 0.25, 15, 20, 30, 40, 60, 1e9]   # past both edges; 1e9 = never suggest (the far end: no bar beyond it)
CHEAP_PTS = 0.5                              # the replay's stand-in for "no cost to my playoff odds" (see APPROX)
P_BINS = [(0, .02), (.02, .05), (.05, .10), (.10, .15), (.15, .20), (.20, .25), (.25, .30), (.30, .40), (.40, .50), (.50, 1.01)]
APPROX = {
    "drop": ("live: the cheapest drop candidate in DropCost's order (rest-of-season lineup loss over the free-agent floor "
             "plus keeper loss; a possible keeper is never a drop; none with an open spot). Replay: the roster's RB/WR/TE "
             "who did not start the week before W, not a possible keeper (keepers.possible on his replayed row), with the "
             "lowest cost = his projected loss to the six skill spots over weeks W-17 (walk-forward projections, Weeks "
             "15-17 at 1.5x, each week's own roster) + keepers.keeper_losses on the replayed rows, then lowest option; "
             "QB, K and DEF are never the drop; an open spot = fewer players than the league's roster_positions. No "
             "free-agent floor under the spots, no QB/K/DEF spots."),
    "cheap_gate": (f"live: a suggestion needs the drop to cost under half a point of playoff odds (stakes.week_values). "
                   f"Replay: the drop's projected six-spot lineup loss over weeks W-17 under {CHEAP_PTS} points (league "
                   "odds are not replayed)."),
    "picks_held": "owned picks next season are not checked (owned=None): a traded-away pick never blocks a keeper here.",
    "free_agents": ("QB/RB/WR/TE on no roster before W with a game that season or a rookie; the NFL-team test "
                    "(sleeper team not null) is dropped because Sleeper's team is today's, not point in time."),
    "rookie_inputs": "prospect rows read the off-season inputs at the fill, as live in season; the dynasty rank as Stage 8's replay had it.",
}


# ------------------------------------------------------------------ offline readers
def _patch(scratch: Path):
    def offline():
        def cached(path, name, max_age=0):
            for d in (SF.CACHE, scratch / "stats"):
                p = d / f"sim_{name}.json"
                if p.exists():
                    return json.loads(p.read_text())
            raise FileNotFoundError(name)

        def no_net(*a, **k):
            raise RuntimeError("offline: " + str(getattr(a[0], "full_url", a[0])))
        SF.sleeper_json = cached
        urllib.request.urlopen = no_net
    SC._offline = offline
    # Week 1 of 2020-25 is not in the shared cache: this job's own copies (scratch/stats), as task 1 read them.
    ws, rr = KF.week_stats, KF._raw_rows

    def own(season, week):
        f = scratch / "stats" / f"sim_stats_{season}_{week}.json"
        shared = KF.CACHE / f"sleeper_root_stats_nfl_{season}_{week}_season_type_regular.json"
        return json.loads(f.read_text()) if (not shared.exists() and f.exists()) else None

    def week_stats(season, week):
        rows = own(season, week)
        return ws(season, week) if rows is None else {r["player_id"]: r.get("stats") or {} for r in rows if r.get("player_id")}

    def raw_rows(season, week):
        rows = own(season, week)
        return rr(season, week) if rows is None else rows
    KF.week_stats, KF._raw_rows = week_stats, raw_rows

    def drafts():                                   # keepers_fit.drafts from the shared cache's draft files
        out = {}
        c = R.Cache(ROOT / ".cache")
        for f in sorted((ROOT / ".cache").glob("sleeper_draft_*_picks.json")):
            d, pk = c._read(f.name.replace("_picks", "")), c._read(f.name)
            out[int(d["season"])] = {"draft": d, "picks": pk}
        return out
    KF.drafts = drafts
    read0 = R.Cache._read

    def read(self, name):
        x = read0(self, name)
        if x is None and (scratch / "lg" / name).exists():
            x = json.loads((scratch / "lg" / name).read_text())
        return x
    R.Cache._read = read


def skill_pool(scratch: Path):
    g2s = {}
    with open(ROOT / ".cache" / "db_playerids.csv") as fh:
        for r in csv.DictReader(fh):
            if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA"):
                g2s[r["gsis_id"]] = r["sleeper_id"]
    skill = defaultdict(dict)
    for pos in ("RB", "WR", "TE"):
        z = np.load(scratch / "cuts" / f"cuts_{pos}.npz", allow_pickle=True)
        for s, w, pid, v, a in zip(z["season"], z["week"], z["pid"], z["ref"], z["y"]):
            sid = g2s.get(str(pid))
            if sid is not None:
                skill[(int(s), int(w))][sid] = (float(v), float(a), pos)
    return skill


# ------------------------------------------------------------------ prep: rows, drops, realised side, the odds
def _team_week(job):
    """One team-week's stash odds for every free agent stash_list would simulate at STASH_MIN_ADD 0."""
    mine, fas, drop = job
    return {x["id"]: K.stash_odds(mine, x, 2, drop) for x in fas}


def prep(scratch: Path):
    _patch(scratch)
    if not (scratch / "kprep.pkl").exists():
        KP.prep(scratch)
    SC._offline()
    D = pickle.load(open(scratch / "kprep.pkl", "rb"))
    players = SF.sleeper_players()
    params = K.load_params()
    pv_of = {rd: K.pick_value((rd - 1) * 12 + 6.5, params)[0] for rd in range(1, 30)}
    rows = defaultdict(dict)
    for r in D["rows"]:
        if r["s"] in ORIGINS and r["W"] in WEEKS:
            rows[(r["s"], r["W"])][r["pid"]] = r
    fits = {(f, s): CS.fit(D["train"], s, f, POS) for f in (LATE, EARLY) for s in ORIGINS}
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(R.Cache(ROOT / ".cache"), str(cfg["league_id"]))
    picks = {s: d["picks"] for s, d in KF.drafts().items()}
    kept = K.kept_by_season(picks)
    skill = skill_pool(scratch)
    saved = dict(K._PROSPECT)
    out, jobs = [], []
    try:
        for s in ORIGINS:
            mu, tx_all = H[s]["matchups"], [t for w in H[s]["tx"].values() for t in w]
            size = len(H[s]["league"].get("roster_positions") or [])
            kb = {k: v for k, v in kept.items() if k <= s}
            for W in WEEKS:
                tg = K.team_games(KF.CACHE / "games.csv", s, W - 1)
                K._PROSPECT["team_games"] = tg            # season_played(): the in-season spread reads it, as live
                tmax = max(tg.values())
                pj = rows[(s, W)]
                tx = [t for t in tx_all if (t.get("leg") or 0) < W]
                rosters = {m["roster_id"]: [p for p in (m.get("players") or []) if p] for m in mu[W - 1]}
                starters = {m["roster_id"]: set(m.get("starters") or []) for m in mu[W - 1]}
                held = set().union(*map(set, rosters.values()))

                def krow(pid, rid):
                    r = pj[pid]
                    pos = r["pos"]
                    st = K.keep_status(pid, rid, picks[s], tx, s, kept=kb, pos=pos)
                    if st.get("round") is None:
                        return None
                    proj, sd = r["proj"], r["sd"]
                    if r["model"] == "carryover":               # keepers.DERIVED_CARRY, refitted before s
                        f = EARLY if tmax <= K.CARRY_EARLY_GAMES else LATE
                        m = fits[(f, s)][pos]
                        proj, sd = CS.project(m, pos, r["ppg"], r["games"], r["age"], r["tg"] or tmax, f), m["sd"]
                    repl = D["repl_pred"][s][pos]
                    proj = K.kproj(pos, proj, repl)             # keepers.DERIVED_KPROJ
                    pv = pv_of[st["round"]]
                    par = K.expected_par(proj - repl, sd)
                    x = {"id": pid, "name": (players.get(pid) or {}).get("full_name") or pid, "pos": pos, "team": None,
                         "keep_round": st["round"], "cost_round": st["round"] if st["keepable"] else None,
                         "keepable": bool(st["keepable"]), "cost_why": st.get("why"), "proj_pts": round(proj, 1),
                         "ppg": round(r["ppg"], 1), "games": r["games"], "sd_proj": round(sd, 1), "pick_value": round(pv, 1),
                         "value": round(par - pv, 1) if st["keepable"] else None,
                         **K.option_fields(proj - repl - pv, sd)}      # keepers.DERIVED_R3 inside (spread_sd)
                    if r["model"] == "prospect":
                        x["basis"] = "Prospect model"
                    x["possible"] = K.possible(x)
                    x["S"] = max((r["y"] or 0.0) - D["repl"][s + 1][pos], 0.0) - pv
                    x["kept_next"] = pid in kept.get(s + 1, set())
                    return x
                fas = []
                for pid, r in sorted(pj.items()):
                    if pid in held or not (r["games"] or r["exp"] == 0):
                        continue
                    x = krow(pid, None)
                    if x is not None and x["keepable"] and x.get("option") is not None:
                        fas.append(x)
                pool = skill.get((s, W)) or {}
                for rid in sorted(rosters):
                    mine = [x for x in (krow(p, rid) for p in sorted(rosters[rid]) if p in pj) if x is not None]
                    byid = {x["id"]: x for x in mine}
                    open_spot = len(rosters[rid]) < size
                    kl = K.keeper_losses(mine)

                    def spot(d):
                        """(DropCost-weighted projected loss, projected loss, realised loss) of the six skill
                        spots without d, weeks W-17, each week's own roster while he was still on it."""
                        wl = pl = rl = 0.0
                        for w in range(W, 18):
                            pw, m = skill.get((s, w)), {x["roster_id"]: x for x in (mu.get(w) or [])}.get(rid)
                            if not pw or not m or d not in (m.get("players") or []):
                                continue
                            mr = B.rows_of(m["players"], pw)
                            V1, A1, _, _ = B.lineup(mr)
                            V0, A0, _, _ = B.lineup([p for p in mr if p[3] != d])
                            rl += A1 - A0
                            pl += V1 - V0
                            wl += (V1 - V0) * (1.5 if w >= 15 else 1.0)
                        return wl, pl, rl
                    cand = sorted((spot(p)[0] + kl.get(p, 0.0), (byid.get(p) or {}).get("option") or 0.0, p)
                                  for p in rosters[rid] if p not in starters[rid]
                                  and (players.get(p) or {}).get("position") in ("RB", "WR", "TE")
                                  and not (byid.get(p) or {}).get("possible"))
                    drop = None if open_spot or not cand else cand[0][2]
                    _, projl, real = spot(drop) if drop is not None else (0.0, 0.0, 0.0)
                    out.append({"s": s, "W": W, "rid": rid, "mine": mine, "drop": drop, "open": open_spot,
                                "no_drop": drop is None and not open_spot, "drop_real": max(real, 0.0),
                                "drop_proj": projl, "n_fa": len(fas)})
                    jobs.append((mine, fas, drop))
                    out[-1]["fas"] = fas
    finally:
        K._PROSPECT.clear()
        K._PROSPECT.update(saved)
    print(len(out), "team-weeks;", sum(len(j[1]) for j in jobs), "stash_odds calls", flush=True)
    from multiprocessing import Pool
    with Pool(3) as pool_:
        odds = pool_.map(_team_week, jobs, chunksize=4)
    for t, o in zip(out, odds):
        t["odds"] = o
    pickle.dump(out, open(scratch / "stash_rows.pkl", "wb"))
    print("wrote", scratch / "stash_rows.pkl")


# ------------------------------------------------------------------ the replayed decision
class Replay:
    def __init__(self, T):
        self.T = T
        self.ts = sorted({(t["s"], t["rid"]) for t in T})
        self.tix = {k: i for i, k in enumerate(self.ts)}
        self.seas = np.array([k[0] for k in self.ts])
        self.memo = {}
        rng = np.random.default_rng(62)
        n = len(self.ts)
        self.bw = np.stack([np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(BOOT)]).astype(float)
        for t in T:
            base = {x["id"]: max(x["S"], 0.0) for x in t["mine"] if x["keepable"]}
            base_k = {x["id"]: (max(x["S"], 0.0) if x["kept_next"] else 0.0) for x in t["mine"] if x["keepable"]}

            def best2(d, skip=None, plus=None):
                v = [val for i, val in d.items() if i != skip] + ([plus] if plus is not None else [])
                return sum(sorted(v, reverse=True)[:2])
            t["radd"] = {x["id"]: best2(base, t["drop"], max(x["S"], 0.0)) - best2(base) for x in t["fas"]}
            t["radd_k"] = {x["id"]: best2(base_k, t["drop"], max(x["S"], 0.0) if x["kept_next"] else 0.0) - best2(base_k)
                           for x in t["fas"]}
            after = sorted([v for i, v in base.items() if i != t["drop"]], reverse=True)
            t["in2"] = {x["id"]: bool(x["S"] > 0 and (len(after) < 2 or x["S"] > after[1])) for x in t["fas"]}

    def lists(self, cell):
        """stash_list (unchanged) per team-week at (STASH_MIN_ADD, CONTENDER_P) = cell."""
        if cell not in self.memo:
            keep = (K.STASH_MIN_ADD, K.CONTENDER_P, K.stash_odds)
            out = []
            try:
                K.STASH_MIN_ADD, K.CONTENDER_P = cell
                for t in self.T:
                    od = t["odds"]
                    K.stash_odds = lambda mine, row, keep=2, drop_id=None, od=od: od[row["id"]]
                    out.append(K.stash_list(t["mine"], t["fas"], 2, None, t["drop"])["rows"])
            finally:
                K.STASH_MIN_ADD, K.CONTENDER_P, K.stash_odds = keep
            self.memo[cell] = out
        return self.memo[cell]

    def list_obj(self, cell, key="radd"):
        """Per team-season: the shown rows' sum of (realised add - a claim), mean of the four weeks."""
        v = np.zeros(len(self.ts))
        for t, rows in zip(self.T, self.lists(cell)):
            v[self.tix[(t["s"], t["rid"])]] += sum(t[key][r["id"]] - CLAIM for r in rows) / len(WEEKS)
        return v

    def suggestion(self, t, rows, bar):
        """waivers.price_stashes' gates on the list's rows: the first contender adding `bar` or more, with the
        games behind a carryover row, and an open spot or a drop that costs this season nothing (APPROX)."""
        if t["no_drop"]:
            return None
        for r in rows:
            if (r.get("kind") == "contender" and (r.get("adds") or 0.0) >= bar
                    and (r.get("basis") or (r.get("games") or 0) >= K.CARRY_MIN_GAMES)
                    and (t["open"] or t["drop_proj"] < CHEAP_PTS)):
                return r["id"]
        return None

    def sug_obj(self, cell_of, bar_of):
        """Per team-season net of the one suggestion a team-week; also the suggestion ids (one per team-week)."""
        v, ids = np.zeros(len(self.ts)), []
        for i, t in enumerate(self.T):
            sid = self.suggestion(t, self.lists(cell_of(t["s"]))[i], bar_of(t["s"]))
            ids.append(sid)
            if sid is not None:
                v[self.tix[(t["s"], t["rid"])]] += (t["radd"][sid] - CLAIM - (0.0 if t["open"] else t["drop_real"])) / len(WEEKS)
        return v, ids

    def stat(self, d, mask=None):
        m = np.ones(len(d), bool) if mask is None else mask
        if not m.any():
            return {"gain": 0.0, "se": None, "z": None, "n": 0, "pct": None}
        g = float(d[m].mean())
        b = (self.bw[:, m] @ d[m]) / np.maximum(self.bw[:, m].sum(1), 1e-9)
        se = float(np.std(b))
        z = g / se if se > 0 else (0.0 if g == 0 else None)
        return {"gain": round(g, 4), "se": round(se, 4), "z": None if z is None else round(z, 2), "n": int(m.sum()), "pct": None}


def rd(x, n=3):
    return None if x is None else round(float(x), n)


def lab(v):
    return "never" if v >= 1e8 else v


def analyse(RP: Replay, name, grid, ext, ctl, obj, shown, dist, week_obj, steps=None, loo=None):
    """The three readings and the verdict for one value (or pair). obj(v) -> per team-season objective;
    shown(v) -> per team-week frozenset of what the page shows; week_obj(v) -> per team-week objective."""
    seas, ts = RP.seas, RP.ts
    allv = list(grid) + [v for v in ext if v not in grid]
    O = {v: obj(v) for v in allv}
    base = O[ctl]

    def pick(train, cands, O_=None):
        O_ = O if O_ is None else O_
        m = np.isin(seas, train)
        return max(cands, key=lambda v: (round(float(O_[v][m].mean()), 9), -dist(v, ctl), [-x for x in (v if isinstance(v, tuple) else (v,))]))
    out = {"control": ctl, "control_scores": float(np.abs(O[ctl] - base).max()), "grid": [lab(v) if not isinstance(v, tuple) else v for v in grid],
           "extended": [lab(v) if not isinstance(v, tuple) else v for v in ext if v not in grid], "team_seasons": len(ts),
           "control_points_a_team_season": {"pooled": rd(base.mean()), **{str(s + 1): rd(base[seas == s].mean()) for s in ORIGINS}}}
    reg_opt = pick(ORIGINS, list(grid))
    out["registered_grid_optimum"] = reg_opt
    opt = pick(ORIGINS, allv)
    out["pooled_optimum"] = opt
    out["pooled_optimum_vs_control"] = RP.stat(O[opt] - base)
    # half-step refinement happens in the caller's ext (midpoints listed there); the bootstrap interval:
    A = np.stack([O[v] for v in allv])                       # cells x team-seasons
    idx = (RP.bw @ A.T).argmax(1)
    comp = (lambda v, k: v[k]) if isinstance(ctl, tuple) else (lambda v, k: v)
    out["interval95"], out["interval68"] = [], []
    for k in range(len(ctl) if isinstance(ctl, tuple) else 1):
        vals = np.array([comp(allv[i], k) for i in idx])
        out["interval95"].append([lab(float(np.percentile(vals, 2.5))), lab(float(np.percentile(vals, 97.5)))])
        out["interval68"].append([lab(float(np.percentile(vals, 16))), lab(float(np.percentile(vals, 84)))])
    cnt = np.bincount(idx, minlength=len(allv))
    out["bootstrap_mode"] = {"value": allv[int(cnt.argmax())], "share": rd(cnt.max() / BOOT)}
    out["bootstrap_share_control"] = rd(cnt[allv.index(ctl)] / BOOT)
    within = [v for v in allv if (lambda st: st["se"] is None or st["se"] == 0 or (O[opt] - O[v]).mean() <= st["se"])(RP.stat(O[opt] - O[v]))]
    out["plateau_n"] = len(within)
    out["plateau_centre"] = [lab(float(np.median([comp(v, k) for v in within]))) for k in range(len(ctl) if isinstance(ctl, tuple) else 1)]
    out["control_in_plateau"] = ctl in within
    # nested walk-forward
    # each step's own objective (the suggestion bar is scored at the list values that step picked); default: obj
    train_of = {2024: [2023], 2025: [2023, 2024]}
    fn = {s: (steps or {}).get(s, (obj, shown, week_obj)) for s in train_of}
    Os = {s: (O if s not in (steps or {}) else {v: fn[s][0](v) for v in allv}) for s in train_of}
    picks = {s: pick(train_of[s], allv, Os[s]) for s in train_of}
    out["nested_picks"] = {str(s + 1): picks[s] for s in picks}
    out["proposed"] = opt                                         # the value 2023-25 pick
    Ol = O if loo is None else {v: loo[0](v) for v in allv}
    out["loo_2023"] = pick([2024, 2025], allv, Ol)
    d = np.zeros(len(ts))
    for s, v in picks.items():
        d[seas == s] = (Os[s][v] - Os[s][ctl])[seas == s]
    nm = np.isin(seas, list(picks))
    ps = {s + 1: RP.stat(d, seas == s) for s in picks}
    for s in picks:      # protocol.pooled reads an error scale: the control's mean absolute net points (a scale only)
        sc = float(np.abs(Os[s][ctl][seas == s]).mean()) or 1.0
        ps[s + 1].update(mae_a=round(sc, 4), mae_b=round(sc - ps[s + 1]["gain"], 4), pct=round(ps[s + 1]["gain"] / sc, 4))
    out["nested_control_points"] = {str(s + 1): rd(Os[s][ctl][seas == s].mean()) for s in picks}
    out["nested"] = {"pooled": RP.stat(d, nm), "per_season": {str(k): v for k, v in ps.items()},
                     "team_seasons": int(nm.sum()), "thin": bool(nm.sum() < THIN)}
    dl = Ol[out["loo_2023"]] - Ol[ctl]
    out["nested"]["loo_2023"] = RP.stat(dl, seas == 2023)
    # targeted rows: the team-weeks whose shown set differs from the control's
    dw, cl = [], []
    for s, v in picks.items():
        sh, w1, sh0, w0 = fn[s][1](v), fn[s][2](v), fn[s][1](ctl), fn[s][2](ctl)
        for i, t in enumerate(RP.T):
            if t["s"] == s and sh[i] != sh0[i]:
                dw.append(w1[i] - w0[i]); cl.append(RP.tix[(t["s"], t["rid"])])
    if dw:
        dw, cl = np.array(dw), np.array(cl)
        tot = np.bincount(cl, dw, minlength=len(ts)); n = np.bincount(cl, minlength=len(ts)).astype(float)
        b = (RP.bw @ tot) / np.maximum(RP.bw @ n, 1e-9)
        se = float(np.std(b)); g = float(dw.mean())
        sub = {"gain": round(g, 4), "se": round(se, 4), "z": round(g / se, 2) if se > 0 else None, "n": int(len(dw)),
               "team_seasons": int((n > 0).sum())}
    else:
        sub = None
    out["nested"]["subset"] = sub
    # the fixed proposed value against today's, all three seasons (in sample: a reading, never the verdict)
    df = O[opt] - base
    out["fixed_proposed"] = {"pooled": RP.stat(df), "per_season": {str(s + 1): RP.stat(df, seas == s) for s in ORIGINS}}
    ch_ts = set()
    sh0 = shown(ctl)
    shp = shown(opt)
    out["changed_team_weeks_proposed"] = int(sum(shp[i] != sh0[i] for i in range(len(RP.T))))
    for i, t in enumerate(RP.T):
        if shp[i] != sh0[i]:
            ch_ts.add((t["s"], t["rid"]))
    out["changed_team_seasons_proposed"] = len(ch_ts)
    out["curve"] = {str(lab(v) if not isinstance(v, tuple) else v): {"pooled": rd(O[v].mean()), "vs_control": RP.stat(O[v] - base)["z"],
                                                                      **{str(s + 1): rd(O[v][seas == s].mean()) for s in ORIGINS}} for v in allv}
    return out, ps, sub


SOUND = {"stash_list": "the keeper-stash list should show a free agent only when taking him is worth more than the claim: "
                       "the realised add to the team's best two keepers, less a $1 claim, on this league's own rosters",
         "stash_suggest": "the one suggested stash should be worth more than its claim and the drop's cost to this season"}



def _prepared(scratch: Path, name: str):
    """<scratch>/<name> when it is there, else the committed copy (reports/runs/derive-keeper-bars/inputs)."""
    import gzip
    f = scratch / name
    if f.exists():
        return pickle.loads(f.read_bytes())
    kept = Path(__file__).resolve().parents[3] / "reports" / "runs" / "derive-keeper-bars" / "inputs" / (name + ".gz")
    return pickle.loads(gzip.decompress(kept.read_bytes()))


def score(scratch: Path, record: bool):
    scratch.mkdir(parents=True, exist_ok=True)
    T = _prepared(scratch, "stash_rows.pkl")
    RP = Replay(T)
    reg = P.Registry(REG)
    out = {"registry": str(REG.relative_to(ROOT)), "seeds": 1, "approximations": APPROX,
           "switches": {"DERIVED_R3": K.DERIVED_R3, "DERIVED_KPROJ": K.DERIVED_KPROJ, "DERIVED_CARRY": K.DERIVED_CARRY,
                        "POSSIBLE_P": K.POSSIBLE_P, "DERIVED_R3_CUT": K.DERIVED_R3_CUT, "KEEPER_L6_POS": getattr(K, "KEEPER_L6_POS", None)}}
    grid = [(a, c) for a in MIN_GRID for c in CP_GRID]
    ext = [(a, c) for a in MIN_GRID + MIN_EXT for c in CP_EXT + CP_GRID if (a, c) not in grid]
    dist = lambda v, c: abs(math.log1p(v[0]) - math.log1p(c[0])) + abs(v[1] - c[1])   # noqa: E731

    def shown_l(v):
        return [frozenset(r["id"] for r in rows) for rows in RP.lists(v)]

    def week_l(key):
        return lambda v: [sum(t[key][r["id"]] - CLAIM for r in rows) for t, rows in zip(T, RP.lists(v))]
    # coarse pass, then the half-step refinement around the pooled optimum (never a grid edge left standing)
    A0, _, _ = analyse(RP, "stash_list", grid, ext, CTL, RP.list_obj, shown_l, dist, week_l("radd"))
    oa, oc = A0["pooled_optimum"]
    ma, mc = sorted(set(MIN_GRID + MIN_EXT)), sorted(set(CP_GRID + CP_EXT))

    def mids(xs, x):
        i = xs.index(x)
        return [round((xs[j] + x) / 2, 4) for j in (i - 1, i + 1) if 0 <= j < len(xs)]
    half = [(a, c) for a in [oa] + mids(ma, oa) for c in [oc] + mids(mc, oc) if (a, c) not in grid and (a, c) not in ext]
    L, ps, sub = analyse(RP, "stash_list", grid, ext + half, CTL, RP.list_obj, shown_l, dist, week_l("radd"))
    L["half_step"] = half
    L["edge"] = {"STASH_MIN_ADD": L["pooled_optimum"][0] in (min(ma), max(ma)), "CONTENDER_P": L["pooled_optimum"][1] in (min(mc), max(mc))}
    entry = reg.entry("stash_list", "nested_net_points")
    L["verdict"] = P.verdict(ps, sub, sound=SOUND["stash_list"], current=2026, seasons=tuple(sorted(ps)), pooling="equal",
                             registry_entry=entry)
    # the decision's size, pick-right, miss size
    def facts(cell):
        rows_ = RP.lists(cell)
        n = sum(len(r) for r in rows_)
        good = sum(t["radd"][r["id"]] > CLAIM for t, rs in zip(T, rows_) for r in rs)
        worth = sum(v > CLAIM for t in T for v in t["radd"].values())
        err = [abs(r["adds"] - t["radd"][r["id"]]) for t, rs in zip(T, rows_) for r in rs]
        by = {}
        for s in ORIGINS:
            ns = sum(len(r) for t, r in zip(T, rows_) if t["s"] == s)
            gs = sum(t["radd"][r["id"]] > CLAIM for t, rs in zip(T, rows_) if t["s"] == s for r in rs)
            by[str(s + 1)] = {"rows": ns, "pick_right": rd(gs / ns) if ns else None,
                              "mae": rd(np.mean([abs(r["adds"] - t["radd"][r["id"]]) for t, rs in zip(T, rows_) if t["s"] == s for r in rs]) if ns else None)}
        return {"rows_shown": n, "team_weeks_with_a_list": sum(bool(r) for r in rows_),
                "team_seasons_with_a_list": len({(t["s"], t["rid"]) for t, r in zip(T, rows_) if r}),
                "pick_right": rd(good / n) if n else None, "worth_taking_in_pool": int(worth),
                "recall": rd(good / worth) if worth else None,
                "mae_adds_vs_realised": rd(np.mean(err)) if err else None,
                "mean_said_adds": rd(np.mean([r["adds"] for rs in rows_ for r in rs])) if n else None,
                "mean_realised_add": rd(np.mean([t["radd"][r["id"]] for t, rs in zip(T, rows_) for r in rs])) if n else None,
                "kinds": {k: sum(r["kind"] == k for rs in rows_ for r in rs) for k in ("contender", "cheap")}, "by_season": by}
    L["facts"] = {"control": facts(CTL), "proposed": facts(L["pooled_optimum"]),
                  **{f"nested_{s}": facts(tuple(v)) for s, v in L["nested_picks"].items()}}
    bands = {}
    wk = {v: np.array(week_l("radd")(v)) for v in grid + [L["pooled_optimum"]]}
    Wt = np.array([t["W"] for t in T]); tcl = np.array([RP.tix[(t["s"], t["rid"])] for t in T])
    for nm_, ws in (("weeks 5, 8", (5, 8)), ("weeks 11, 14", (11, 14))):
        m = np.isin(Wt, ws)
        agg = lambda x: np.bincount(tcl[m], x[m], minlength=len(RP.ts)) / 2.0      # noqa: E731
        bo = max(grid, key=lambda v: (round(float(agg(wk[v]).mean()), 9), -dist(v, CTL)))
        bands[nm_] = {"control": rd(agg(wk[CTL]).mean()), "optimum": bo, "optimum_vs_control": RP.stat(agg(wk[bo]) - agg(wk[CTL])),
                      "pooled_optimum_vs_control": RP.stat(agg(wk[L["pooled_optimum"]]) - agg(wk[CTL]))}
    e, l = (np.isin(Wt, ws) for ws in ((5, 8), (11, 14)))
    po = L["pooled_optimum"]
    dd = (np.bincount(tcl[l], (wk[po] - wk[CTL])[l], minlength=len(RP.ts)) - np.bincount(tcl[e], (wk[po] - wk[CTL])[e], minlength=len(RP.ts))) / 2.0
    bands["interaction_late_minus_early"] = RP.stat(dd)
    L["week_bands"] = bands
    L["team_weeks"] = len(T)
    L["free_agents_a_team_week"] = rd(np.mean([len(t["fas"]) for t in T]), 1)
    L["open_spot_team_weeks"] = sum(t["open"] for t in T)
    L["no_drop_team_weeks"] = sum(t["no_drop"] for t in T)
    # p_in calibration (every free agent stash_odds prices; clustered by team-season)
    rows_c = [(t["odds"][x["id"]]["p_in"], t["in2"][x["id"]], t["odds"][x["id"]]["adds"], t["radd"][x["id"]], RP.tix[(t["s"], t["rid"])])
              for t in T for x in t["fas"]]
    pin, hit, adds, radd, cl = (np.array(c, float) for c in zip(*rows_c))
    cal = []
    for lo, hi in P_BINS:
        m = (pin >= lo) & (pin < hi)
        if m.sum():
            cal.append({"bin": f"{round(lo * 100)}-{min(round(hi * 100), 100)}%", "n": int(m.sum()), "mean_p_in": rd(pin[m].mean()),
                        "realised_in_best_two": rd(hit[m].mean()), "said_adds": rd(adds[m].mean(), 2), "realised_add": rd(radd[m].mean(), 2)})
    L["p_in_calibration"] = {"bins": cal, "n": int(len(pin)), "mean_p_in": rd(pin.mean()), "realised": rd(hit.mean()),
                             "slope": rd(np.cov(pin, hit)[0, 1] / np.var(pin, ddof=1))}
    # diagnostic: CONTENDER_P as a cost-ratio cut on rows adding STASH_MIN_ADD or more (no list length, no cheap rule)
    m0 = adds >= CTL[0]
    cuts = [round(0.01 * i, 2) for i in range(0, 81)]
    net = np.zeros((len(cuts), len(RP.ts)))
    for k, c in enumerate(cuts):
        mk = m0 & (pin >= c)
        net[k] = np.bincount(cl[mk].astype(int), radd[mk] - CLAIM, minlength=len(RP.ts)) / len(WEEKS)
    bi = (RP.bw @ net.T).argmax(1)
    bc = np.array([cuts[i] for i in bi])
    best = int(net.sum(1).argmax())
    binned = []
    for lo, hi in P_BINS:
        mk = m0 & (pin >= lo) & (pin < hi)
        if mk.sum():
            binned.append({"bin": f"{round(lo * 100)}-{min(round(hi * 100), 100)}%", "n": int(mk.sum()), "realised_add": rd(radd[mk].mean(), 2),
                           "share_over_claim": rd((radd[mk] > CLAIM).mean())})
    cross = next((b["bin"] for b in binned if b["realised_add"] > CLAIM), None)
    Cc = {"rows": int(m0.sum()), "cut": cuts[best], "interval68": [float(np.percentile(bc, 16)), float(np.percentile(bc, 84))],
          "interval95": [float(np.percentile(bc, 2.5)), float(np.percentile(bc, 97.5))], "by_bin": binned,
          "first_bin_over_claim": cross, "today": CTL[1],
          "net_at_today": rd(net[cuts.index(CTL[1])].mean()), "net_at_cut": rd(net[best].mean()),
          "note": "every free agent adding STASH_MIN_ADD 0.5 or more by the model, counted as taken when p_in >= cut; "
                  "net = realised add - 0.39, points a team-season; the cut maximises it (the cost-ratio reading). seeds 1"}
    # diagnostic: the league's own keepers as the realised side (lower bound)
    Lk, psk, subk = analyse(RP, "stash_list_kept", grid, ext + half, CTL, lambda v: RP.list_obj(v, "radd_k"), shown_l, dist, week_l("radd_k"))
    Lk["note"] = ("the realised add counts a player only if the league kept him the next season (kept_by_season); a "
                  "lower bound: nobody stashed these free agents, so almost none could be kept")
    Lk["kept_free_agents"] = int(sum(x["kept_next"] for t in T for x in t["fas"]))
    Lk["verdict"] = P.verdict(psk, subk, sound=SOUND["stash_list"], current=2026, seasons=tuple(sorted(psk)), pooling="equal",
                              registry_entry=reg.entry("stash_list", "league_keepers_bound"))
    # ---------------------------------------------------------------- the suggestion bar
    np_ = {int(s) - 1: tuple(v) for s, v in L["nested_picks"].items()}
    cell_prop = lambda s: L["pooled_optimum"]                                              # noqa: E731
    cell_today = lambda s: CTL                                                             # noqa: E731

    def fns(cell_of):
        cache = {}

        def run(v):
            if v not in cache:
                cache[v] = RP.sug_obj(cell_of, lambda s: v)
            return cache[v]

        def week(v):
            return [0.0 if sid is None else t["radd"][sid] - CLAIM - (0.0 if t["open"] else t["drop_real"]) for t, sid in zip(T, run(v)[1])]
        return (lambda v: run(v)[0]), (lambda v: run(v)[1]), week, run

    def sug(cell_of, tag, steps=None, loo=None):
        sg = SUG_GRID
        obj, shown, week, run = fns(cell_of)
        d1 = lambda v, c: abs(math.log1p(min(v, 50)) - math.log1p(c))                      # noqa: E731
        A1, _, _ = analyse(RP, tag, sg, SUG_EXT, CTL_S, obj, shown, d1, week, steps, loo)
        allv = sorted(set(sg + SUG_EXT))
        o = A1["pooled_optimum"]
        i = allv.index(o)
        half_s = [round((allv[j] + o) / 2, 3) for j in (i - 1, i + 1) if 0 <= j < len(allv) and allv[j] < 1e8 and o < 1e8]
        half_s = [h for h in half_s if h not in allv]
        A, ps_, sub_ = analyse(RP, tag, sg, SUG_EXT + half_s, CTL_S, obj, shown, d1, week, steps, loo)
        A["half_step"] = half_s
        A["edge"] = A["pooled_optimum"] in (0.0,)

        def facts_s(v):
            sid = run(v)[1]
            nets = [t["radd"][i_] - CLAIM - (0.0 if t["open"] else t["drop_real"]) for t, i_ in zip(T, sid) if i_ is not None]
            return {"suggestions": len(nets), "team_seasons_with_one": len({(t["s"], t["rid"]) for t, i_ in zip(T, sid) if i_ is not None}),
                    "pick_right": rd(np.mean([n > 0 for n in nets])) if nets else None, "mean_net": rd(np.mean(nets)) if nets else None,
                    "mean_realised_add": rd(np.mean([t["radd"][i_] for t, i_ in zip(T, sid) if i_ is not None])) if nets else None,
                    "mean_drop_cost": rd(np.mean([0.0 if t["open"] else t["drop_real"] for t, i_ in zip(T, sid) if i_ is not None])) if nets else None,
                    "by_season": {str(s + 1): sum(1 for t, i_ in zip(T, sid) if i_ is not None and t["s"] == s) for s in ORIGINS}}
        A["facts"] = {str(lab(v)): facts_s(v) for v in sorted(set([CTL_S, A["pooled_optimum"], 0.0, 0.5, 1e9] + list(A["nested_picks"].values())))}
        A["gates"] = {"blocked_by_drop_cost": int(sum(1 for t, rows in zip(T, [RP.lists(cell_of(t["s"]))[i] for i, t in enumerate(T)])
                                                      if not t["open"] and not t["no_drop"] and t["drop_proj"] >= CHEAP_PTS
                                                      and any(r["kind"] == "contender" for r in rows))),
                      "contender_rows_shown": int(sum(r["kind"] == "contender" for i, t in enumerate(T) for r in RP.lists(cell_of(t["s"]))[i]))}
        return A, ps_, sub_
    const = lambda c: (lambda s: c)                                                        # noqa: E731
    S, pss, subs = sug(cell_prop, "stash_suggest", steps={s: fns(const(np_[s]))[:3] for s in np_}, loo=fns(const(L["loo_2023"]))[:3])
    S["list_values"] = {"pooled readings (the 2023-25 pick)": L["pooled_optimum"], "2024 (loo)": L["loo_2023"],
                        **{k: v for k, v in L["nested_picks"].items()}}
    S["verdict"] = P.verdict(pss, subs, sound=SOUND["stash_suggest"], current=2026, seasons=tuple(sorted(pss)), pooling="equal",
                             registry_entry=reg.entry("stash_suggest", "nested_net_points"))
    St, pst, subt = sug(cell_today, "stash_suggest_today_list")
    St["verdict"] = P.verdict(pst, subt, sound=SOUND["stash_suggest"], current=2026, seasons=tuple(sorted(pst)), pooling="equal")
    S["at_todays_list_values"] = {k: St[k] for k in ("pooled_optimum", "interval95", "plateau_centre", "nested_picks", "nested", "facts",
                                                     "curve", "control_scores", "gates", "bootstrap_share_control", "control_in_plateau")}
    S["at_todays_list_values"]["verdict"] = St["verdict"]
    for r in (L, Lk, S, St):
        assert r["control_scores"] == 0.0, r["control_scores"]
    out.update({"stash_list/nested_net_points": L, "stash_list/league_keepers_bound": Lk,
                "stash_list/contender_calibration_cut": Cc, "stash_suggest/nested_net_points": S})
    js = lambda o: o.item() if hasattr(o, "item") else (list(o) if isinstance(o, (set, frozenset, tuple)) else str(o))   # noqa: E731
    (scratch / "stash.json").write_text(json.dumps(out, indent=1, default=js))
    if record:
        def slim(r):
            r = {k: v for k, v in r.items() if k != "curve"}
            return json.loads(json.dumps(r, default=js))
        reg.record("stash_list", "nested_net_points", slim(L))
        reg.record("stash_list", "league_keepers_bound", slim(Lk))
        reg.record("stash_list", "contender_calibration_cut", slim(Cc))
        reg.record("stash_suggest", "nested_net_points", slim(S))
    show(out)


def show(out):
    for k in ("stash_list/nested_net_points", "stash_list/league_keepers_bound", "stash_suggest/nested_net_points"):
        r = out[k]
        print("==", k)
        for f in ("control_points_a_team_season", "registered_grid_optimum", "pooled_optimum", "pooled_optimum_vs_control", "interval95",
                  "interval68", "bootstrap_mode", "bootstrap_share_control", "plateau_centre", "plateau_n", "control_in_plateau",
                  "nested_picks", "loo_2023", "half_step", "edge", "changed_team_weeks_proposed", "changed_team_seasons_proposed"):
            print("  ", f, r.get(f))
        print("   nested", json.dumps(r["nested"]))
        print("   fixed", json.dumps(r["fixed_proposed"]))
        v = r["verdict"]
        print("   verdict", v["verdict"], v["path"], v["reasons"], v.get("guard"), v.get("expected_realised"), v.get("registry"))
        print("   facts", json.dumps(r.get("facts")))
    r = out["stash_list/nested_net_points"]
    print("calibration", json.dumps(r["p_in_calibration"]))
    print("team-weeks", r["team_weeks"], "fa/tw", r["free_agents_a_team_week"], "open", r["open_spot_team_weeks"], "no drop", r["no_drop_team_weeks"])
    print("cut", json.dumps(out["stash_list/contender_calibration_cut"]))
    s = out["stash_suggest/nested_net_points"]
    print("suggest gates", s["gates"], "today-list", json.dumps({k: s["at_todays_list_values"][k] for k in ("pooled_optimum", "interval95", "plateau_centre", "nested_picks", "nested", "facts", "gates")}))
    print("suggest curve", json.dumps(s["curve"]))
    print("week bands", json.dumps(r["week_bands"]))


if __name__ == "__main__":
    cmd, scratch = sys.argv[1], Path(sys.argv[2])
    if cmd == "prep":
        prep(scratch)
    elif cmd == "score":
        score(scratch, "--record" in sys.argv)
    elif cmd == "show":
        show(json.loads((scratch / "stash.json").read_text()))
