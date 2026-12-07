"""League points history in the Base model (own_model): rolling-origin quick check (offline; numpy).
reports/research_league_points.md.

    python scripts/dev/lpts/base_exp.py [--positions RB,WR,TE]

own_model.History reads each game's points from nflverse's `fantasy_points_ppr` (`_game`), so every points-history
input (om_ppg, om_ppg_prev, om_shr, om_l2, om_ntd; RB om_b_kal, om_b_eff; WR om_t_form_hot(_x); nw_r_inj_shr via
om_shr) lacks return yards and the 40+ / 200-yard bonuses. The variants re-run own_model.add_fields on copies of the
rows with a History whose games carry league points (own_model_exp.refields' method), then walk exactly as
own_model_exp.Runner (each week fitted on earlier weeks; paired, clustered by team-game; seasons pooled equally).

Variants (registered here before any was scored, 7 Dec 2026):
  LC_refields  _game as is, history rebuilt by this script (must score exactly 0 against the control)
  LA_league    _game's points = model.total_points on the league's scoring_settings (the swap)
  LAB_both     LA_league and LB_ret's om_ret together (registered after LA and LB were scored: a diagnostic, not a
               primary)
  LB_ret       _game as is + om_ret beside: return points a game (kick/punt return yards and return TDs on league
               scoring), this season and last at PREV_W, one game of 0 as prior
Targeted rows: returners (20+ return yards a game this season before the row) and bonus-heavy players (0.25+ 40-yard
plays a game this season or last). Writes .cache/lpts/base_exp.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE))

import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_model_exp as X  # noqa: E402
import protocol as P  # noqa: E402
import sources  # noqa: E402
import lpts_common as L  # noqa: E402
from sources import CACHE, PLAYER_POSITIONS  # noqa: E402

OUT = ROOT / ".cache" / "lpts" / "base_exp.json"
EXTRA = ("receiving_2pt_conversions rushing_2pt_conversions kickoff_return_yards punt_return_yards special_teams_tds "
         "receiving_40 rushing_40 passing_40 passing_yards passing_interceptions passing_2pt_conversions "
         "fumbles_lost_total").split()
_orig_game = OM._game


def history(mode):
    """own_model_eval.history_from_cache with the extra columns the league points need; _game patched by mode."""
    keep = ("player_id", "position", "season", "week", "season_type", "team", "carries", "rushing_yards",
            "rushing_tds", "targets", "receptions", "receiving_yards", "receiving_tds", "fantasy_points_ppr",
            "passing_tds", "attempts", "completions", "sacks_suffered", "air_yards_share", "wopr",
            "player_display_name", "fg_made_list", "fg_missed_list", "fg_blocked_list") + tuple(EXTRA)
    seasons = {}
    for s in E.SEASONS:
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            seasons[s] = [{k: r.get(k, "") for k in keep} for r in csv.DictReader(fh)
                          if r["position"] in PLAYER_POSITIONS]
    with (CACHE / "games.csv").open(newline="") as fh:
        sched = [g for g in csv.DictReader(fh) if g["game_type"] == "REG" and int(g["season"]) >= P.FIRST_SEASON]
    snaps = {}
    for s in E.SEASONS:
        p = CACHE / f"snap_counts_{s}.csv"
        if p.exists():
            with p.open(newline="") as fh:
                snaps[s] = [{k: r.get(k) for k in ("player", "team", "week", "game_type", "offense_pct")}
                            for r in csv.DictReader(fh) if sources.snap_label_kept(r.get("position"))]
    sc = L.scoring()

    def game(r):
        g = _orig_game(r)
        g["ret"] = L.return_points(r, sc)
        g["ry"] = OM._num(r.get("kickoff_return_yards")) + OM._num(r.get("punt_return_yards"))
        g["b40"] = OM._num(r.get("receiving_40")) + OM._num(r.get("rushing_40"))
        if mode == "league":
            pts = L.league_points(r, sc, r.get("position"))
            g["ntd"] += pts - g["pts"]
            g["pts"] = pts
        return g

    OM._game = game
    try:
        h = OM.History(seasons, sched, OM.load_draft(CACHE / "db_playerids.csv"), snaps)
    finally:
        OM._game = _orig_game
    import news
    h.news = news.News.from_cache(CACHE, E.SEASONS)
    return h


def refields(R, mode, log=print):
    """{field: column} after add_fields on copies of the rows (own_model_exp.refields), plus om_ret and the
    targeted-row columns (ret_ypg_s, b40_pg)."""
    t = time.time()
    hist = history(mode)
    ids = E.sleeper_to_gsis()
    rows = [dict(r) for r in R.rows]
    by = defaultdict(list)
    for r in rows:
        by[(r["season"], r["week"])].append(r)
    for rs in by.values():
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    extra = {"om_ret": [], "ret_ypg_s": [], "b40_pg": []}
    for r in rows:
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")   # add_fields pops its own "_g"
        past = hist.before(g, r["season"], r["week"]) if g else []
        cur = [x for (s, _), x in past if s == r["season"]]
        prev = [x for (s, _), x in past if s == r["season"] - 1]
        ret = (sum(x["ret"] for x in cur) + OM.PREV_W * sum(x["ret"] for x in prev)) / \
            (len(cur) + OM.PREV_W * len(prev) + 1.0)
        extra["om_ret"].append(ret if r.get("pos") in OM.SKILL else None)
        extra["ret_ypg_s"].append(sum(x["ry"] for x in cur) / len(cur) if cur else 0.0)
        b_s = sum(x["b40"] for x in cur) / len(cur) if cur else 0.0
        b_p = sum(x["b40"] for x in prev) / len(prev) if prev else 0.0
        extra["b40_pg"].append(max(b_s, b_p))
    names = list(dict.fromkeys(OM.NEW_FIELDS))
    clean = [OM.clean_row(r) for r in rows]
    out = {n: np.array([OM.value(r, n) for r in clean], float) for n in names}
    for k, v in extra.items():
        out[k] = np.array([np.nan if x is None else x for x in v], float)
    log(f"refields {mode}: {time.time() - t:.0f}s")
    return out


def tab(D, a, b, positions, mask=None):
    t = E.by_pos_season(D, a, b, positions=positions, mask=mask)
    res = {}
    for p in positions + ("ALL",):
        pl = t[p]["pooled"]
        seas = {Y: (d.get("pct"), P._z(d), d.get("n")) for Y, d in t[p]["seasons"].items()}
        res[p] = {"pct": pl.get("pct"), "z": pl.get("z"), "mae_a": pl.get("mae_a"), "mae_b": pl.get("mae_b"),
                  "n": int(sum(d.get("n", 0) for d in t[p]["seasons"].values())), "seasons": seas,
                  "adopt": P.adopt(t[p]["seasons"])["adopt"] if mask is None else None,
                  "wins_or_ties": P.adopt(t[p]["seasons"])["wins_or_ties"]}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--positions", default="RB,WR,TE")
    a = ap.parse_args()
    positions = tuple(a.positions.split(","))
    R = X.Runner()
    D = R.D
    results = {}
    cols = {m: refields(R, m) for m in ("ppr", "league")}
    ret_ok = np.nan_to_num(cols["ppr"]["ret_ypg_s"]) >= 20
    bonus = np.nan_to_num(cols["ppr"]["b40_pg"]) >= 0.25
    masks = {"returners (20+ return yd/g)": ret_ok, "bonus-heavy (0.25+ 40-yd plays/g)": bonus}
    for name, mode, fn in (("LC_refields", "ppr", None), ("LA_league", "league", None),
                           ("LB_ret", "ppr", X.add(["om_ret"], positions)),
                           ("LAB_both", "league", X.add(["om_ret"], positions))):
        ov = {k: v for k, v in cols[mode].items() if k in OM.NEW_FIELDS or k == "om_ret"}
        pred, _ = R.run(name, fn, override=ov, positions=positions)
        results[name] = {"all": tab(D, R.base, pred, positions)}
        for mn, m in masks.items():
            results[name][mn] = tab(D, R.base, pred, positions, mask=m)
        np.save(OUT.parent / f"base_{name}.npy", pred)
        if name == "LC_refields":
            lc = pred
        else:   # against the rebuilt control as well (identical history code path; differs only by the variant)
            results[name]["vs_LC"] = {"all": tab(D, lc, pred, positions)}
            for mn, m in masks.items():
                results[name]["vs_LC"][mn] = tab(D, lc, pred, positions, mask=m)
    np.save(OUT.parent / "base_control.npy", R.base)
    np.save(OUT.parent / "base_masks.npy", np.vstack([ret_ok, bonus]))
    OUT.write_text(json.dumps(results, indent=1, default=float))
    def show(name, r):
        for mn, t in r.items():
            if mn == "vs_LC":
                show(name + " vs LC", t)
                continue
            print(name, mn, " | ".join(f"{p} n {d['n']} {100 * (d['pct'] or 0):+.2f}% z {d['z']}" for p, d in t.items()))
    for name, r in results.items():
        show(name, r)


if __name__ == "__main__":
    main()
