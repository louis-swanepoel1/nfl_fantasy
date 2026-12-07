"""Studies behind own_model's teammate-absence and form inputs (offline; numpy).

    python scripts/own_model_study.py      # ~1 minute: writes reports/own_model_study.json

1. Teammate absences (2020-2026 nflverse weekly stats + snap counts, regular season).
   For each team-week, the team's WR1, WR2 and TE1 are ranked by season-to-date target
   share over the games before that week (point-in-time; at least 2 games with the team).
   A ranked player is "out" when he has no snap or stat line for the team that week and
   does not play for another team later that season (cuts and trades are not absences).
   For every other skill player on the team (TE1, the other WRs, RB1 by carries), the
   change is measured as a difference in differences:
       delta = this week's targets (receptions, PPR) - his mean in earlier games this
               season with the absent player on the field,
   averaged over absent weeks, minus the same delta averaged over the weeks the ranked
   player did play (the drift every player shows against his own earlier mean). SEs are
   clustered by team-season. By games out: the absence's 1st, 2nd, 3rd and 4th+ game.

2. Form persistence: the autocorrelation of a player's game-to-game residual (actual
   PPR minus his season-to-date mean before that game) at lags 1-8, by position, and the
   half-life it implies for an exponentially weighted form input.
"""
from __future__ import annotations

import csv
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "own_model_study.json"
SEASONS = range(2020, 2027)


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def norm(n: str) -> str:
    n = re.sub(r"[^a-z ]", "", (n or "").lower())
    return re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", n).strip()


def load(season: int):
    games = {}   # (team, week) -> {gsis: game}
    with (CACHE / f"stats_player_week_{season}.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["season_type"] != "REG" or r["position"] not in ("WR", "TE", "RB"):
                continue
            w = int(r["week"])
            games.setdefault((r["team"], w), {})[r["player_id"]] = {
                "pos": r["position"], "name": norm(r["player_display_name"]),
                "tgt": _num(r["targets"]), "rec": _num(r["receptions"]), "car": _num(r["carries"]),
                "ppr": _num(r["fantasy_points_ppr"])}
    snaps = set()
    p = CACHE / f"snap_counts_{season}.csv"
    if p.exists():
        with p.open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r["game_type"] == "REG" and _num(r["offense_pct"]) > 0:
                    snaps.add((norm(r["player"]), r["team"], int(r["week"])))
    team_weeks = defaultdict(list)
    for (t, w) in games:
        team_weeks[t].append(w)
    for t in team_weeks:
        team_weeks[t].sort()
    return games, snaps, team_weeks


def absence_study():
    rows = []   # one per (team-week, ranked player role, beneficiary)
    for s in SEASONS:
        games, snaps, team_weeks = load(s)
        # every week each player appeared for each team
        appear = defaultdict(set)     # gsis -> {(team, week)}
        names = {}
        for (t, w), ps in games.items():
            for g, x in ps.items():
                appear[g].add((t, w))
                names[g] = (x["name"], x["pos"])
        for t, weeks in team_weeks.items():
            team_tgt = {w: sum(x["tgt"] for x in games[(t, w)].values()) for w in weeks}
            team_car = {w: sum(x["car"] for x in games[(t, w)].values() if x["pos"] == "RB") for w in weeks}
            for i, w in enumerate(weeks):
                prior = weeks[:i]
                if len(prior) < 3:
                    continue
                # season-to-date target share over the games each player played for t
                sh, ng, csh = defaultdict(float), defaultdict(int), defaultdict(float)
                for pw in prior:
                    for g, x in games[(t, pw)].items():
                        if team_tgt[pw]:
                            sh[g] += x["tgt"] / team_tgt[pw]
                        if x["pos"] == "RB" and team_car[pw]:
                            csh[g] += x["car"] / team_car[pw]
                        ng[g] += 1
                elig = [g for g in ng if ng[g] >= 2]
                avg = {g: sh[g] / ng[g] for g in elig}
                wrs = sorted([g for g in elig if names[g][1] == "WR"], key=lambda g: -avg[g])
                tes = sorted([g for g in elig if names[g][1] == "TE"], key=lambda g: -avg[g])
                rbs = sorted([g for g in elig if names[g][1] == "RB"], key=lambda g: -csh[g] / ng[g])
                ranked = {"WR1": wrs[0] if wrs else None, "WR2": wrs[1] if len(wrs) > 1 else None,
                          "TE1": tes[0] if tes else None, "RB1": rbs[0] if rbs else None}

                def played(g, wk):
                    return g in games[(t, wk)] or (names[g][0], t, wk) in snaps

                def out(g):
                    if played(g, w):
                        return False
                    # elsewhere later this season = traded or cut, not an absence
                    return not any(tt != t and ww >= prior[-1] for tt, ww in appear[g])

                for role in ("WR1", "WR2", "TE1", "RB1"):
                    a = ranked[role]
                    if a is None:
                        continue
                    is_out = out(a)
                    # games out in a row (this one included)
                    k = 0
                    if is_out:
                        k = 1
                        for pw in reversed(prior):
                            if played(a, pw):
                                break
                            k += 1
                    with_a = [pw for pw in prior if played(a, pw)]
                    for brole, b in ranked.items():
                        if b is None or b == a or brole == role or b not in games[(t, w)]:
                            continue
                        base = [games[(t, pw)][b] for pw in with_a if b in games[(t, pw)]]
                        if len(base) < 2:
                            continue
                        x = games[(t, w)][b]
                        rows.append({
                            "season": s, "team": t, "week": w, "absent": role, "ben": brole, "out": is_out,
                            "k": k, "d_tgt": x["tgt"] - np.mean([g["tgt"] for g in base]),
                            "d_rec": x["rec"] - np.mean([g["rec"] for g in base]),
                            "d_ppr": x["ppr"] - np.mean([g["ppr"] for g in base]),
                            "d_shr": (x["tgt"] / team_tgt[w] if team_tgt[w] else 0)
                                     - np.mean([g["tgt"] / team_tgt[pw] for pw in with_a if b in games[(t, pw)]
                                                for g in [games[(t, pw)][b]] if team_tgt[pw]] or [0]),
                            "base_tgt": float(np.mean([g["tgt"] for g in base])),
                            "base_ppr": float(np.mean([g["ppr"] for g in base])),
                        })
    return rows


def _clustered(vals: np.ndarray, cl: np.ndarray):
    if len(vals) == 0:
        return None, None
    m = vals.mean()
    sums = defaultdict(float)
    for v, c in zip(vals - m, cl):
        sums[c] += v
    se = math.sqrt(sum(x * x for x in sums.values())) / len(vals)
    return float(m), float(se)


def summarise(rows):
    out = {}
    for role in ("WR1", "WR2", "TE1", "RB1"):
        for ben in ("WR1", "WR2", "TE1", "RB1"):
            if ben == role:
                continue
            sel = [r for r in rows if r["absent"] == role and r["ben"] == ben]
            if not sel:
                continue
            res = {}
            ctl = [r for r in sel if not r["out"]]
            for kname, kf in (("all", lambda r: r["out"]), ("game1", lambda r: r["out"] and r["k"] == 1),
                              ("game2", lambda r: r["out"] and r["k"] == 2), ("game3", lambda r: r["out"] and r["k"] == 3),
                              ("game4+", lambda r: r["out"] and r["k"] >= 4)):
                o = [r for r in sel if kf(r)]
                if len(o) < 20:
                    continue
                d = {"n": len(o)}
                for f in ("d_tgt", "d_rec", "d_ppr", "d_shr"):
                    v = np.array([r[f] for r in o]) - np.mean([r[f] for r in ctl])
                    cl = np.array([f"{r['season']}{r['team']}" for r in o])
                    m, se = _clustered(v, cl)
                    d[f[2:]] = round(m, 3)
                    d[f[2:] + "_se"] = round(se, 3)
                bt = np.mean([r["base_tgt"] for r in o])
                bp = np.mean([r["base_ppr"] for r in o])
                d["base_tgt"], d["base_ppr"] = round(float(bt), 2), round(float(bp), 2)
                d["tgt_pct"] = round(100 * d["tgt"] / bt, 1) if bt else None
                d["ppr_pct"] = round(100 * d["ppr"] / bp, 1) if bp else None
                res[kname] = d
            res["control_n"] = len(ctl)
            out[f"{role} out -> {ben}"] = res
    return out


def form_study():
    """Autocorrelation of the game residual vs season-to-date mean, by position and lag."""
    res = {}
    seqs = defaultdict(list)    # (pos) -> list of residual sequences
    for s in SEASONS:
        per = defaultdict(list)
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r["season_type"] == "REG" and r["position"] in ("QB", "RB", "WR", "TE"):
                    per[(r["player_id"], r["position"])].append((int(r["week"]), _num(r["fantasy_points_ppr"]),
                                                                 _num(r["targets"]) + _num(r["carries"])))
        for (g, pos), gs in per.items():
            gs.sort()
            if len(gs) < 8:
                continue
            pts = np.array([x[1] for x in gs])
            opp = np.array([x[2] for x in gs])
            if pts.mean() < 5:
                continue
            resid, oresid = [], []
            for i in range(3, len(gs)):
                resid.append(pts[i] - pts[:i].mean())
                oresid.append(opp[i] - opp[:i].mean())
            seqs[pos].append((np.array(resid), np.array(oresid)))
    for pos, ss in seqs.items():
        d = {}
        for name, j in (("points", 0), ("opportunities", 1)):
            ac = {}
            for lag in range(1, 9):
                a, b = [], []
                for sq in ss:
                    x = sq[j]
                    if len(x) > lag:
                        a.extend(x[:-lag]); b.extend(x[lag:])
                ac[lag] = round(float(np.corrcoef(a, b)[0, 1]), 3) if len(a) > 50 else None
            d[name] = ac
        d["players"] = len(ss)
        res[pos] = d
    return res


RULE3_CACHE = CACHE / "own_model_rule3.json"


def rule3_deltas(log=print) -> dict:
    """Rule 3, conditional (model.NOISE_IF_BACK_ONLY): for every skill row 2020-2026 on a team
    with a teammate expected out (p_play_roles < 0.5 in that week's rows: Out, Doubtful or an
    off-report absence), the role recomputed with out_now = those teammates, against the role as
    the rows were built (out_now unknown = every inflated game is noise). Returns
    {"season|week|gsis": {"dvol": change in the volume model's points, "share": [old, new],
    "carry_share": [old, new]}} for rows whose role changed; cached in RULE3_CACHE."""
    import time
    import own_model_eval as OE
    import matrix as M
    import model
    from model import Ctx, SKILL
    from sources import Fetcher
    rows = OE.augmented_rows(log)
    ids = OE.sleeper_to_gsis()
    gs = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "")  # noqa: E731
    by_sw = defaultdict(list)
    for r in rows:
        if r.get("pos") in SKILL:
            by_sw[(r["season"], r["week"])].append(r)
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, 2026, league)
    out, t, n_out = {}, time.time(), 0
    for (s, w), rs in sorted(by_sw.items()):
        gone = defaultdict(set)
        for r in rs:
            # Teammates' roles read the pooled chance (p_play_roles; p_play may read the line's
            # reason, reports/research_noninjury_reasons.md), as live rule 3 does.
            if r.get("p_play") is not None and float(r.get("p_play_roles", r["p_play"])) < 0.5 and gs(r):
                gone[r["team"]].add(gs(r))
        if not gone:
            continue
        ctx = Ctx(U.inputs(s, w), cache=U.cache)
        d = ctx.cur
        for r in rs:
            g = gs(r)
            team = r["team"]
            if not g or team not in gone or g not in d.rows:
                continue
            last = d.rows[g][max(d.rows[g])]
            sp = {"player_id": "gsis:" + g, "gsis_id": g, "full_name": last["player_display_name"],
                  "position": last["position"], "team": last["team"]}
            prof = ctx.profile("gsis:" + g, sp)
            if not prof or not prof["role"]["window"]:
                continue
            a = prof["role"]
            flag, model.NOISE_IF_BACK_ONLY = model.NOISE_IF_BACK_ONLY, True   # the variant (off as merged)
            try:
                b = model.role(d, g, last["player_display_name"], prof["team"], prev=ctx.prev, out_now=gone[team] - {g})
            finally:
                model.NOISE_IF_BACK_ONLY = flag
            if abs(b["share"] - a["share"]) < 1e-9 and abs(b["carry_share"] - a["carry_share"]) < 1e-9:
                continue
            x = ctx.skill_week(prof, w)
            if not x or "matchup" not in x:
                continue
            proj = ctx.tm.project(prof["team"], w)
            dv = ((b["share"] - a["share"]) * (proj["tgt"] or 0.0) * x["matchup"] * prof["ppt"]
                  + (b["carry_share"] - a["carry_share"]) * (proj["car"] or 0.0) * prof["ppc"])
            out[f"{s}|{w}|{g}"] = {"dvol": round(dv, 4), "vol": x["exp_pts"],
                                   "share": [round(a["share"], 4), round(b["share"], 4)],
                                   "carry_share": [round(a["carry_share"], 4), round(b["carry_share"], 4)],
                                   "counted": b.get("counted", [])}
            n_out += 1
        log(f"rule3 {s} W{w}: {n_out} changed so far ({time.time() - t:.0f}s)")
    RULE3_CACHE.write_text(json.dumps(out))
    return out


def main():
    if "rule3" in sys.argv[1:]:
        rule3_deltas()
        return
    rows = absence_study()
    out = {"absences": summarise(rows), "form_autocorrelation": form_study(),
           "notes": __doc__}
    OUT.write_text(json.dumps(out, indent=1))
    for k, v in out["absences"].items():
        a = v.get("all")
        if not a:
            continue
        line = f"{k:18s} n {a['n']:4d}: tgt {a['tgt']:+.2f} ({a['tgt_pct']:+.0f}%, se {a['tgt_se']:.2f}) rec {a['rec']:+.2f} " \
               f"ppr {a['ppr']:+.2f} ({a['ppr_pct']:+.0f}%) share {100 * a['shr']:+.1f}pt |"
        for g in ("game1", "game2", "game3", "game4+"):
            if g in v:
                line += f" {g} {v[g]['tgt']:+.2f}/{v[g]['ppr']:+.1f}"
        print(line)
    for pos, d in out["form_autocorrelation"].items():
        print(pos, d["players"], "pts", d["points"], "opp", d["opportunities"])


if __name__ == "__main__":
    main()
