"""Fit and evaluate return timelines and post-return roles (offline).

    python scripts/returns_fit.py rows        # build state rows + return events, 2020-2026 (cached)
    python scripts/returns_fit.py calibrate   # walk-forward Brier/log loss on 2025 (select) and 2026 (confirm)
    python scripts/returns_fit.py ros         # rest-of-season accuracy before/after, 2025 and 2026
    python scripts/returns_fit.py params      # write data/returns_params.json (everything known now)
    python scripts/returns_fit.py params --add-families   # keep the 1+ games missed cells and lam as they are;
                                              # add or refresh only the no-game-missed and reserve cells
    python scripts/returns_fit.py case        # case studies
    python scripts/returns_fit.py zero        # the no-game-missed state, rolling origin by season 2021-26
    python scripts/returns_fit.py zero --report           # ... and write it into reports/returns.json
    python scripts/returns_fit.py hurt-rows   # hurt in the game just played: the stand-in rows (cached)
    python scripts/returns_fit.py hurt        # ... its curve and its points, rolling origin by season 2021-26
    python scripts/returns_fit.py hurt-now    # ... this week's chance graded as a probability, every injury
                                              # group and position, and the served table (no refit)
    python scripts/returns_fit.py hurt-served # ... and write that table into data/returns_params.json
                                              # ("hurt_served": who reads the family; no cell moves).
                                              # --later-by-rule: the later-weeks set becomes what the points
                                              # rule passes (default: the set already served is kept)

Reads the shared .cache read-only; writes its own caches as .cache/ret_* (or under $RET_CACHE).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402
import returns as R  # noqa: E402
from model import SKILL, Ctx, Data, Inputs, player_games, total_points  # noqa: E402
from sources import CACHE, FIRST_SEASON, ROOT, Fetcher  # noqa: E402
from stats import game_cluster, paired_diff  # noqa: E402

CURRENT = 2026
SELECT, CONFIRM = 2025, 2026
LAST_DATA_WEEK = {2026: 11}
OUT = ROOT / "reports"
OWN = Path(os.environ.get("RET_CACHE") or CACHE)   # this script's own caches (ret_*)
# nflverse weekly rosters: status RES with code R01 is reserve/injured (IR). The other reserve
# codes are not an injury placement a player can get right after a game (R59 reserve/COVID, back
# the next game 67% of the time in 2020-21; R04 PUP and R27 NFI start before the season).
RESERVE = ("RES", "R01")


class CacheOnly(Fetcher):
    """Never refresh: the shared cache is read-only for this script."""

    def _csv(self, label, url, max_age=0, keep=None, where=None):
        return super()._csv(label, url, max_age=1e12, keep=keep, where=where)


def league() -> dict:
    return json.loads((CACHE / "sleeper_league_1180793812712361984.json").read_text())


class Loader:
    def __init__(self):
        self.f = CacheOnly()
        self.schedule = self.f.schedule_all()
        self.raw = {}
        for s in range(FIRST_SEASON, CURRENT + 1):
            self.raw[s] = {"player_weeks": self.f.player_weeks(s, CURRENT), "team_weeks": self.f.team_weeks(s, CURRENT),
                           "snaps": self.f.snaps(s, CURRENT), "injuries": self.f.injuries(s, CURRENT),
                           "rosters": self.f.weekly_rosters(s, CURRENT),
                           "listings": injury_listings(self.f, s)}
        self.full = {}

    def data(self, s: int) -> Data:
        if s not in self.full:
            r = self.raw[s]
            self.full[s] = Data(s, 99, r["player_weeks"], r["team_weeks"], r["snaps"], r["injuries"], self.schedule)
        return self.full[s]


def injury_listings(f, s: int) -> list[dict]:
    """Week by week injury report rows with the game type too (sources.INJURY_COLS, which carries
    practice_primary_injury: the hurt-in-the-game stand-in reads it, listings)."""
    from sources import INJURY_COLS, PLAYER_POSITIONS
    return f._season_csv("nflverse injury reports", "injuries/injuries", s, CURRENT,
                         keep=INJURY_COLS + ("game_type",),
                         where=lambda r: r["position"] in PLAYER_POSITIONS)


def last_week(s: int) -> int:
    return LAST_DATA_WEEK.get(s, 17 if s == 2020 else 18)


# ---------------------------------------------------------------------------
# Rows: absence states with outcomes, and return events for lam
# ---------------------------------------------------------------------------
def reserve_weeks(rosters: list[dict]) -> dict:
    """gsis -> the weeks he was on injured reserve (nflverse weekly rosters). A placement is public
    before the game it rules him out of, so the state going into week W may read week W's own
    roster status for this (never INA, the game-day inactives)."""
    out = defaultdict(set)
    for r in rosters:
        if ((r.get("game_type") or "REG") == "REG" and r.get("gsis_id")
                and (r.get("status"), r.get("status_description_abbr")) == RESERVE):
            out[r["gsis_id"]].add(int(r["week"]))
    return out


def season_rows(L: Loader, s: int, ruled_out: tuple = R.RULED_OUT) -> tuple[list[dict], list[dict]]:
    """Absence states with their outcomes, one row per player and week he went in absent:
    - after a missed game (1+ games missed), as before;
    - with no game missed yet (he played his team's last game): ruled out on week W's own report
      (Out or Doubtful, published before the game), else placed on a reserve list before week W's
      game (weekly rosters). Everything read is dated before the game; the outcome is the index
      of his team's first game he played from W on (0 = W itself).
    A player listed Out or Doubtful AND placed on a reserve list that same week (1 in 6 Out rows)
    stays an Out or Doubtful row, marked "placed". A live board reads him as on a reserve list
    (Sleeper's reserve status wins over the report), and fitting him that way was tested on 1 Dec
    2026 (placement_rows): better on the chance of being back for the players left in the Out
    rows (Brier +0.0025, z 2.0), worse on their rest-of-season points (raw MAE -5.0%, z -6.8,
    every season), so it is not adopted (reports/returns.md, "No game missed yet")."""
    d = L.data(s)
    rep = R.Reports(L.raw[s]["injuries"])
    res = reserve_weeks(L.raw[s].get("rosters") or [])
    pos_of, name_of, teams_of = {}, {}, defaultdict(set)
    for r in d.pw:
        pos_of[r["player_id"]] = r["position"]
        name_of[r["player_id"]] = r["player_display_name"]
        teams_of[r["player_id"]].add(r["team"])
    tweeks = defaultdict(list)
    for (t, w) in d.team:
        tweeks[t].append(w)
    for t in tweeks:
        tweeks[t].sort()
    rows, states = [], {}
    for gsis, pos in pos_of.items():
        if pos not in SKILL + ("QB",):
            continue
        for team in sorted(teams_of[gsis]):   # sorted: the same row order on every run
            full = player_games(d, gsis, name_of[gsis], team, 99)
            chron = sorted(full, key=lambda g: g["week"])
            for i, g in enumerate(chron):
                w = g["week"]
                if i == 0 or w > last_week(s):
                    continue
                prev = chron[i - 1]
                if not any(x["played"] and x["team"] == team for x in chron[:i]):
                    continue
                games_w = player_games(d, gsis, name_of[gsis], team, w)
                st = R.absence(games_w, rep, gsis, name_of[gsis], team, w, pos, ruled_out=ruled_out)
                # On a reserve list for week W right after playing: what a live board sees as
                # Sleeper's "IR" with no game served. Only right after he played: the weeks after
                # a missed game are the first family's, which never reads the roster.
                placed = prev["played"] and w in res.get(gsis, ())
                if not st and placed:
                    st = R.absence(games_w, rep, gsis, name_of[gsis], team, w, pos, {"status": "IR"})
                if not st:
                    continue
                row = R.outcome_rows(s, full, st, w, tweeks[team])
                row.update({"gsis": gsis, "team": team, "name": name_of[gsis]})
                if placed and st["status"] != "IR":
                    row["placed"] = True     # ruled out on the report and on a reserve list that week
                rows.append(row)
                states[(gsis, team, w)] = st
    # Return events: a first choice comes back; what share does each fill-in keep?
    events = []
    by_team_pos = defaultdict(set)
    for gsis, pos in pos_of.items():
        if pos in SKILL:
            for t in teams_of[gsis]:
                by_team_pos[(t, pos)].add(gsis)
    for row in rows:
        # The state going into the game he came back in (g == 0) closes a spell. (A no-game-missed
        # row never makes an event: with no game played without him, no fill-in's share is inflated.)
        if row["pos"] not in SKILL or row["g"] != 0:
            continue
        a, team, pos = row["gsis"], row["team"], row["pos"]
        rweek = row["week"]
        st_r = states[(a, team, rweek)]
        ga = player_games(d, a, name_of[a], team, rweek)
        pre = R.pre_role(ga, st_r)
        a_full = player_games(d, a, name_of[a], team, 99)
        a_played = {g["week"] for g in a_full if g["played"]}
        after_weeks = sorted(w for w in a_played if w >= rweek)[:R.WINDOW]
        for x in sorted(by_team_pos[(team, pos)] - {a}):
            gx = player_games(d, x, name_of[x], team, rweek)
            split = R.split_shares(gx, a_played, set(st_r["missed_weeks"]), st_r["spell_start"], team)
            if not (R.is_first_choice(pos, pre, split) and R.is_inflated(pos, split)):
                continue
            gx_full = {g["week"]: g for g in player_games(d, x, name_of[x], team, 99)}
            after = [gx_full[w] for w in after_weeks if w in gx_full and R._on_team(gx_full[w])]
            if not after:
                continue
            a_after = [g for g in a_full if g["week"] in after_weeks]
            events.append({
                "season": s, "week": rweek, "team": team, "pos": pos, "first": name_of[a], "fill": name_of[x],
                "pre": pre, "split": split, "last_after_week": max(after_weeks),
                "after_share": statistics.mean(g["share"] for g in after),
                "after_carry_share": statistics.mean(g["carry_share"] for g in after),
                "a_after_share": statistics.mean(g["share"] for g in a_after) if a_after else None,
                "a_after_carry_share": statistics.mean(g["carry_share"] for g in a_after) if a_after else None,
            })
    return rows, events


def all_rows(L: Loader | None = None, rebuild: bool = False) -> tuple[list[dict], list[dict]]:
    path = OWN / "ret_rows.json"
    if path.exists() and not rebuild:
        x = json.loads(path.read_text())
        return x["rows"], x["events"]
    L = L or Loader()
    rows, events = [], []
    for s in range(FIRST_SEASON, CURRENT + 1):
        t = time.time()
        r, e = season_rows(L, s)
        rows += r
        events += e
        print(f"{s}: {len(r)} absence rows, {len(e)} return events ({time.time() - t:.0f}s)", flush=True)
    path.write_text(json.dumps({"rows": rows, "events": events}))
    return rows, events


def fit_lam(events: list[dict], current: int, before: int | None) -> dict:
    """lam per position and dimension: after - with = lam * (during - with),
    season-weighted; events in the current season count once all their
    after-games are before `before`."""
    use = [e for e in events if e["season"] < current
           or (e["season"] == current and before is not None and e["last_after_week"] < before)]
    count = defaultdict(int)
    for e in use:
        count[e["season"]] += 1
    out = {}
    for pos, dims in R.DIMS.items():
        for dim in dims:
            num_, den, rn, rd, n, nn = 0.0, 0.0, 0.0, 0.0, 0, 0
            for e in use:
                if e["pos"] != pos or e["split"][f"during_{dim}"] is None:
                    continue
                w = R.season_share(e["season"], current) / count[e["season"]]
                d, a, wi = e["split"][f"during_{dim}"], e[f"after_{dim}"], e["split"][f"with_{dim}"]
                if wi is None:
                    rn += w * a
                    rd += w * d
                    nn += 1
                else:
                    num_ += w * (a - wi) * (d - wi)
                    den += w * (d - wi) ** 2
                    n += 1
            out[f"{pos}|{dim}"] = {"lam": round(num_ / den, 3) if den else 0.3, "n": n,
                                   "ratio_no_with": round(rn / rd, 3) if rd else 0.5, "n_no_with": nn}
    return out


def params_at(rows, events, current: int, before: int | None, policy: bool = True) -> dict:
    p = R.fit(rows, current, before, policy=policy)
    p["lam"] = fit_lam(events, current, before)
    return p


# ---------------------------------------------------------------------------
# Calibration
# ---------------------------------------------------------------------------
def calibrate(rows, events) -> dict:
    res = {}
    for s, label in ((SELECT, "select"), (CONFIRM, "confirm")):
        variants = defaultdict(lambda: defaultdict(list))
        for w in range(2, last_week(s) + 1):
            test = [r for r in rows if r["season"] == s and r["week"] == w]
            if not test:
                continue
            pol = R.ReturnModel(R.fit(rows, s, w, policy=True))
            eq = R.ReturnModel(R.fit(rows, s, w, policy=False))
            for r in test:
                lab = R.labels(r) if s < CURRENT else R.labels(r, last_week(s) + 1)
                st = {"status": r["status"], "missed": r["missed"], "ir_served": r["ir_served"], "pos": r["pos"],
                      "body": r["body"]}
                cp, ce = pol.curve(st), eq.curve(st)
                cs = status_only(pol, st)
                cl = cluster_key(r)
                for j, y in enumerate(lab):
                    if y is None:
                        continue
                    for name, p in (("never_back", 0.0), ("status_only", cs[j]), ("model", cp[j]),
                                    ("model_equal_seasons", ce[j])):
                        variants[name][j].append((p, y, cl))
        out = {}
        for name, byj in variants.items():
            allp = [x for j in byj for x in byj[j]]
            out[name] = {"brier": round(statistics.mean((p - y) ** 2 for p, y, _ in allp), 4),
                         "logloss": round(statistics.mean(_ll(p, y) for p, y, _ in allp), 4), "n": len(allp),
                         "by_j": {j: {"brier": round(statistics.mean((p - y) ** 2 for p, y, _ in v), 4),
                                      "mean_p": round(statistics.mean(p for p, _, _ in v), 3),
                                      "rate": round(statistics.mean(y for _, y, _ in v), 3), "n": len(v)}
                                  for j, v in sorted(byj.items())}}
        # Paired: model vs status-only and vs never-back (squared error = Brier).
        m = variants["model"]
        for base in ("status_only", "never_back", "model_equal_seasons"):
            ea = [p - y for j in sorted(m) for p, y, _ in variants[base][j]]
            eb = [p - y for j in sorted(m) for p, y, _ in m[j]]
            cl = [c for j in sorted(m) for _, _, c in m[j]]
            out[f"model_vs_{base}"] = {k: (round(v, 5) if isinstance(v, float) else v)
                                       for k, v in paired_diff(ea, eb, cl, squared=True).items()}
        # Reliability: predicted bins vs observed.
        bins = defaultdict(lambda: [0.0, 0.0, 0])
        for j in m:
            for p, y, _ in m[j]:
                b = min(9, int(p * 10))
                bins[b][0] += p
                bins[b][1] += y
                bins[b][2] += 1
        out["reliability"] = [{"bin": f"{b / 10:.1f}-{(b + 1) / 10:.1f}", "pred": round(v[0] / v[2], 3),
                               "obs": round(v[1] / v[2], 3), "n": v[2]} for b, v in sorted(bins.items())]
        res[f"{label}_{s}"] = out
    return res


def status_only(model: R.ReturnModel, st: dict) -> list[float]:
    c = model.cells.get(st["status"])
    base = model.cells["*"]
    p = [(c["p"][j] if c and c["p"][j] is not None else base["p"][j] or 0.0) for j in range(R.HORIZON + 1)]
    run, out = 0.0, []
    for v in p:
        run = max(run, v)
        out.append(run)
    return out


def cluster_key(r: dict) -> str:
    return game_cluster(r["season"], r["week"], r["team"])


def _ll(p: float, y: int) -> float:
    p = min(max(p, 1e-3), 1 - 1e-3)
    return -(y * math.log(p) + (1 - y) * math.log(1 - p))


# ---------------------------------------------------------------------------
# Rest-of-season accuracy
# ---------------------------------------------------------------------------
def actual_points(L: Loader, s: int) -> dict:
    """(gsis, week) -> Sleeper-scored points (matrix rows), else league scoring
    of the nflverse line."""
    out = {}
    for w in range(1, 19):
        p = CACHE / f"matrix_rows_{s}_{w:02d}.json"
        if p.exists():
            for r in json.loads(p.read_text()):
                if r.get("gsis") and r.get("played"):
                    out[(r["gsis"], w)] = r["actual"]
    sc = league()["scoring_settings"]
    for r in L.raw[s]["player_weeks"]:
        if r["season_type"] != "REG":
            continue
        k = (r["player_id"], int(r["week"]))
        if k not in out:
            out[k] = total_points(r, sc, r["position"])
    return out


def ros_eval(L: Loader, rows, events, seasons=(SELECT, CONFIRM), weeks=None, variants=("fill", "own")) -> dict:
    sc = league()
    cache = {}
    recs = []
    for s in seasons:
        act = actual_points(L, s)
        full = L.data(s)
        wk_range = weeks or range(2, min(last_week(s), 17) - 1)
        for w in wk_range:
            t = time.time()
            inp = Inputs(season=s, week=w, league=sc, roster_name="", roster_id=0, roster_players=[], starters=[],
                         reserve=[], sleeper_players={}, player_weeks=L.raw[s]["player_weeks"],
                         team_weeks=L.raw[s]["team_weeks"], snaps=L.raw[s]["snaps"],
                         injuries=L.raw[s]["injuries"], schedule=L.schedule, injury_source="nflverse",
                         history={y: L.raw[y] for y in L.raw if y < s}, id_map={})
            ctx = Ctx(inp, cache)
            params = params_at(rows, events, s, w)
            ret = R.Returns(ctx, params)
            d = ctx.cur
            n0 = len(recs)
            for gsis, wr in d.rows.items():
                last = wr[max(wr)]
                pos = last["position"]
                if pos not in SKILL:
                    continue
                team = last["team"]
                sp = {"player_id": gsis, "gsis_id": gsis, "full_name": last["player_display_name"], "position": pos,
                      "team": team}
                prof = ctx.profile(gsis, sp)
                if not prof or len(prof["role"]["window"]) < 2:
                    continue
                own = ret.state(gsis, team)
                healthy_recent = [g for g in prof["role"]["games"][:3] if g["healthy"]]
                if not healthy_recent and not own:
                    continue
                tw = [x for x in R.team_game_weeks(full, team) if w <= x <= min(17, last_week(s))][:6]
                if len(tw) < 3:
                    continue
                base = {x: (ctx.skill_week(prof, x) or {}).get("exp_pts") for x in tw}
                if any(v is None for v in base.values()):
                    continue
                if statistics.mean(base.values()) < 4.0 and not own:
                    continue
                adj = ret.adjust(prof)
                new = dict(base)
                kind = "none"
                if adj:
                    kind = "own" if adj.get("own") else "fill"
                    if kind in variants:
                        new = {x: adj["weekly"][x] for x in tw}
                actual = [act.get((gsis, x), 0.0) for x in tw]
                g = d.games.get((team, w)) or {}
                recs.append({"season": s, "week": w, "gsis": gsis, "name": sp["full_name"], "pos": pos,
                             "team": team, "kind": kind, "cluster": game_cluster(s, w, team, g.get("opp")),
                             "team_cluster": f"{s}-{team}",
                             "base": statistics.mean(base.values()), "new": statistics.mean(new.values()),
                             "actual": statistics.mean(actual), "base_w": base[tw[0]], "new_w": new[tw[0]],
                             "actual_w": actual[0] if tw[0] == w else None, "games": len(tw),
                             "leaders": [L_["name"] for L_ in (adj or {}).get("leaders", [])]})
            print(f"{s} W{w}: {len(recs) - n0} rows, {sum(1 for r in recs[n0:] if r['kind'] != 'none')} adjusted "
                  f"({time.time() - t:.0f}s)", flush=True)
    return recs


def summarize(recs: list[dict], s: int) -> dict:
    out = {}
    rs = [r for r in recs if r["season"] == s]
    for label, sub in (("all", rs), ("fill_ins", [r for r in rs if r["kind"] == "fill"]),
                       ("absent", [r for r in rs if r["kind"] == "own"])):
        if not sub:
            continue
        ea = [r["base"] - r["actual"] for r in sub]
        eb = [r["new"] - r["actual"] for r in sub]
        pd = paired_diff(ea, eb, [r["cluster"] for r in sub])
        pt = paired_diff(ea, eb, [r["team_cluster"] for r in sub])
        wk = [r for r in sub if r["actual_w"] is not None]
        pw = paired_diff([r["base_w"] - r["actual_w"] for r in wk], [r["new_w"] - r["actual_w"] for r in wk],
                         [r["cluster"] for r in wk])
        out[label] = {
            "n": len(sub), "mae_before": round(pd["loss_a"], 3), "mae_after": round(pd["loss_b"], 3),
            "gain": round(pd["mean"], 4), "se": pd["se"] and round(pd["se"], 4), "z": pd["z"] and round(pd["z"], 2),
            "se_team_season": pt["se"] and round(pt["se"], 4),
            "pct": round(100 * pd["mean"] / pd["loss_a"], 2) if pd["loss_a"] else None,
            "bias_before": round(statistics.mean(ea), 3), "bias_after": round(statistics.mean(eb), 3),
            "this_week": {"n": len(wk), "mae_before": round(pw["loss_a"], 3), "mae_after": round(pw["loss_b"], 3),
                          "gain": round(pw["mean"], 4), "se": pw["se"] and round(pw["se"], 4)},
        }
    return out


# ---------------------------------------------------------------------------
# The no-game-missed state, out of sample (rolling origin by season)
# ---------------------------------------------------------------------------
ZERO_SEASONS = range(FIRST_SEASON + 1, CURRENT + 1)
# The rules the curve is compared with, as a share of every later week:
#   full   the rule on main before Phase 2 (a player with no game missed counted every week)
#   half   Phase 2's constant for Out and Doubtful (waivers.absent_share before Dec 2026)
#   never  Phase 2's constant for a reserve list
CONSTANTS = {"full": 1.0, "half": 0.5, "never": 0.0}
POINT_RULES = ("curve", "placement", "full", "half", "never")
READINGS = ("game_time", "report")


def row_state(r: dict) -> dict:
    return {"status": r["status"], "missed": r["missed"], "ir_served": r["ir_served"], "pos": r["pos"],
            "body": r["body"], "ir_confirmed": r["status"] == "IR" and r["missed"] == 0}


def spell_key(r: dict) -> str:
    return f"{r['season']}-{r['gsis']}-{r['week']}"


def season_model(rows: list[dict], s: int) -> R.ReturnModel:
    """Fitted on the seasons before `s` only."""
    return R.ReturnModel(R.fit(rows, s, None))


def placement_rows(rows: list[dict]) -> list[dict]:
    """The rows as a live board reads the same players at game time: one listed Out or Doubtful
    and placed on a reserve list that same week ("placed") is a reserve row, because Sleeper's
    reserve status wins over the report (returns.ruled_out_state). Used two ways:
    - as the test rows of the "game_time" reading (who gets which curve on a board built after
      the week's placements are known);
    - as training rows for the alternative fit "placement" (tested, not adopted: season_rows)."""
    out = []
    for r in rows:
        if r.get("placed"):
            st = {**row_state(r), "status": "IR", "ir_confirmed": True}
            r = {**r, "status": "IR", "listed": r["status"], "keys": R.cell_keys(st), "root": R.cell_root(st)}
        out.append(r)
    return out


def test_rows(rows: list[dict], reading: str) -> list[dict]:
    """Who is tested as what. "game_time": as the board reads him once the week's placements are
    known (placement_rows). "report": as week W's report lists him (early in the week, before a
    Saturday placement can be known)."""
    return placement_rows(rows) if reading == "game_time" else rows


def zero_predictions(rows: list[dict], group: str = "ruled_out", reading: str = "game_time") -> list[dict]:
    """One record per test row and game j = 1..HORIZON: the outcome and each rule's chance.
    group "ruled_out": Out or Doubtful with no game missed; "reserve": a reserve list, 0 served
    (test_rows says who is which).
      curve        the model, fitted on earlier seasons
      status_only  the status cell alone (no position, no body part)
      placement    the model fitted with same-week placements as reserve rows (placement_rows)
      full, half, never   the constants (CONSTANTS)
      old_ladder   reserve only: the pooled off-report IR cells after the 4-game floor (what a
                   confirmed IR with 0 served got before the placement cell existed)"""
    out = []
    alt_rows = placement_rows(rows)
    for s in ZERO_SEASONS:
        model, alt = season_model(rows, s), season_model(alt_rows, s)
        old = R.ReturnModel({"cells": {k: v for k, v in model.cells.items()
                                       if k != R.ROOT_RESERVE and not k.startswith(R.ROOT_RESERVE + "|")}})
        for r in test_rows(rows, reading):
            if r["season"] != s or r["missed"] != 0 or (r["status"] == "IR") != (group == "reserve"):
                continue
            st = row_state(r)
            lab = R.labels(r) if s < CURRENT else R.labels(r, last_week(s) + 1)
            curve = model.curve(st)
            status = model.curve({**st, "pos": "?", "body": "?"})
            altc = alt.curve(st)
            oldc = old.curve(st)
            for j in range(1, R.HORIZON + 1):
                if lab[j] is None:
                    continue
                out.append({"season": s, "j": j, "y": lab[j], "cluster": spell_key(r), "pos": r["pos"],
                            "body": r["body"], "status": r["status"], "listed": r.get("listed"),
                            "curve": curve[j], "status_only": status[j], "placement": altc[j], **CONSTANTS,
                            "old_ladder": oldc[j]})
    return out


def _score(recs: list[dict], name: str) -> dict:
    return {"brier": round(statistics.mean((x[name] - x["y"]) ** 2 for x in recs), 4),
            "logloss": round(statistics.mean(_ll(x[name], x["y"]) for x in recs), 4)}


def _paired(recs: list[dict], base: str, new: str = "curve") -> dict:
    pb = paired_diff([x[base] - x["y"] for x in recs], [x[new] - x["y"] for x in recs],
                     [x["cluster"] for x in recs], squared=True)
    ll = paired_diff([_ll(x[base], x["y"]) for x in recs], [_ll(x[new], x["y"]) for x in recs],
                     [x["cluster"] for x in recs])
    r4 = lambda v: None if v is None else round(v, 4)  # noqa: E731
    return {"brier_gain": r4(pb["mean"]), "se": r4(pb["se"]), "z": pb["z"] and round(pb["z"], 1),
            "logloss_gain": r4(ll["mean"]), "logloss_se": r4(ll["se"]), "logloss_z": ll["z"] and round(ll["z"], 1)}


def zero_calibration(rows: list[dict], group: str = "ruled_out", reading: str = "game_time") -> dict:
    recs = zero_predictions(rows, group, reading)
    rules = ["curve", "status_only", "placement", "full", "half", "never"] + (["old_ladder"] if group == "reserve" else [])

    def block(sub: list[dict]) -> dict:
        if not sub:
            return {"n": 0}
        b = {"n": len(sub), "spells": len({x["cluster"] for x in sub}),
             "rate": round(statistics.mean(x["y"] for x in sub), 3),
             "mean_p": round(statistics.mean(x["curve"] for x in sub), 3)}
        b.update({name: _score(sub, name) for name in rules})
        b["vs"] = {name: _paired(sub, name) for name in rules}   # curve vs curve is the control
        return b

    out = {"pooled": block(recs), "by_j": {j: block([x for x in recs if x["j"] == j]) for j in range(1, R.HORIZON + 1)},
           "by_season": {s: block([x for x in recs if x["season"] == s]) for s in ZERO_SEASONS},
           "by_status": {k: block([x for x in recs if x["status"] == k]) for k in sorted({x["status"] for x in recs})},
           # A reserve row by what week W's report called him (None: not on it with a ruling).
           "by_listed": {str(k): block([x for x in recs if x["listed"] == k])
                         for k in sorted({x["listed"] for x in recs}, key=str)} if group == "reserve" else {},
           "by_pos": {k: block([x for x in recs if x["pos"] == k]) for k in ("QB", "RB", "WR", "TE")},
           "by_body": {k: block([x for x in recs if x["body"] == k]) for k in sorted({x["body"] for x in recs})
                       if sum(1 for x in recs if x["body"] == k and x["j"] == 1) >= 30}}
    # Reliability: tenths of the predicted chance against what happened.
    order = sorted(recs, key=lambda x: x["curve"])
    n = len(order)
    rel = []
    for d in range(10):
        part = order[d * n // 10:(d + 1) * n // 10]
        if part:
            rel.append({"decile": d + 1, "pred": round(statistics.mean(x["curve"] for x in part), 3),
                        "obs": round(statistics.mean(x["y"] for x in part), 3), "n": len(part)})
    out["reliability"] = rel
    return out


def _ctx(L: Loader, s: int, w: int, cache: dict) -> Ctx:
    inp = Inputs(season=s, week=w, league=league(), roster_name="", roster_id=0, roster_players=[], starters=[],
                 reserve=[], sleeper_players={}, player_weeks=L.raw[s]["player_weeks"],
                 team_weeks=L.raw[s]["team_weeks"], snaps=L.raw[s]["snaps"],
                 injuries=L.raw[s]["injuries"], schedule=L.schedule, injury_source="nflverse",
                 history={y: L.raw[y] for y in L.raw if y < s}, id_map={})
    return Ctx(inp, cache)


def healthy_delivery(L: Loader, seasons=range(FIRST_SEASON, CURRENT)) -> dict:
    """What a HEALTHY RB/WR/TE delivers of the volume model's level in his team's j-th next game
    (j = 0 is this week): {season: [[points, level] by j]}. Healthy = played his team's last game
    at a normal workload and has no status on this week's report; level 4+ points. The board
    counts a healthy player's later weeks in full, though he misses some of them, so this is the
    yardstick an absent player's weeks are compared with (reports/returns.md)."""
    path = OWN / "ret_healthy.json"
    if path.exists():
        return {int(k): v for k, v in json.loads(path.read_text()).items()}
    out, cache = {}, {}
    for s in seasons:
        act, full, rep = actual_points(L, s), L.data(s), R.Reports(L.raw[s]["injuries"])
        sums = [[0.0, 0.0, 0, 0] for _ in range(R.HORIZON + 1)]
        for w in range(2, min(last_week(s), 17)):
            ctx = _ctx(L, s, w, cache)
            for gsis, wr in ctx.cur.rows.items():
                last = wr[max(wr)]
                pos, team, name = last["position"], last["team"], last["player_display_name"]
                if pos not in SKILL:
                    continue
                games = player_games(ctx.cur, gsis, name, team, w)
                if not games or not games[0].get("healthy"):
                    continue
                lst = rep.final(gsis, name, team, w)
                if lst and lst[0]:
                    continue
                prof = ctx.profile(gsis, {"player_id": gsis, "gsis_id": gsis, "full_name": name, "position": pos,
                                          "team": team})
                if not prof or len(prof["role"]["window"]) < 2:
                    continue
                tw = [x for x in R.team_game_weeks(full, team) if w <= x <= min(17, last_week(s))][:R.HORIZON + 1]
                base = [(ctx.skill_week(prof, x) or {}).get("exp_pts") for x in tw]
                if any(v is None for v in base) or statistics.mean(base) < 4.0:
                    continue
                played = {g["week"] for g in player_games(full, gsis, name, team, 99) if g["played"]}
                for j, x in enumerate(tw):
                    sums[j][0] += act.get((gsis, x), 0.0)
                    sums[j][1] += base[j]
                    sums[j][2] += x in played
                    sums[j][3] += 1
        out[s] = sums
        print(f"healthy {s}: {sums[1][3]} player-weeks, delivers "
              f"{[round(a / b, 2) for a, b, _, _ in sums]}", flush=True)
    path.write_text(json.dumps(out))
    return out


def delivery_before(healthy: dict, s: int) -> list[float]:
    """The healthy share by game index from the seasons before `s`."""
    out = []
    for j in range(R.HORIZON + 1):
        a = sum(v[j][0] for y, v in healthy.items() if y < s)
        b = sum(v[j][1] for y, v in healthy.items() if y < s)
        out.append(a / b if b else 1.0)
    return out


def zero_ros(L: Loader, rows: list[dict], reading: str = "game_time", cache: dict | None = None,
             seasons=ZERO_SEASONS) -> list[dict]:
    """Rest-of-season points for RB/WR/TE in a no-game-missed state at week W: the volume model's
    weeks W+1..17 (the scale returns.adjust works on) x each rule's share, against what he scored
    (0 in a game he missed). Everything is fitted on the seasons before each one.
    Two units, per rule:
      raw      level x share: the number the board publishes, and the unit a rule is adopted on.
               The level is too high for EVERY player's later weeks (a healthy one misses 8-20%
               of them), so this unit favours any rule that is too low.
      scaled   level x share x what a healthy player of his level delivers in that game. A
               diagnostic only: the board does NOT apply that factor to anyone.
    Rules: the curve, "placement" (placement_rows as training rows) and the constants full, half
    and never (CONSTANTS). reading: who is tested as what (test_rows)."""
    healthy = healthy_delivery(L)
    cache, recs = {} if cache is None else cache, []
    alt_rows = placement_rows(rows)
    for s in seasons:
        act = actual_points(L, s)
        full = L.data(s)
        model, alt = season_model(rows, s), season_model(alt_rows, s)
        h = delivery_before(healthy, s)
        by_week = defaultdict(list)
        for r in test_rows(rows, reading):
            if r["season"] == s and r["missed"] == 0 and r["pos"] in SKILL:
                by_week[r["week"]].append(r)
        t = time.time()
        for w in sorted(by_week):
            ctx = _ctx(L, s, w, cache)
            for r in by_week[w]:
                gsis, team = r["gsis"], r["team"]
                sp = {"player_id": gsis, "gsis_id": gsis, "full_name": r["name"], "position": r["pos"], "team": team}
                prof = ctx.profile(gsis, sp)
                if not prof or len(prof["role"]["window"]) < 2:
                    continue
                games = [x for x in R.team_game_weeks(full, team) if w <= x <= min(17, last_week(s))]
                tw = games[1:]
                base = {x: (ctx.skill_week(prof, x) or {}).get("exp_pts") for x in tw}
                if not tw or any(v is None for v in base.values()):
                    continue
                tgw = R.team_game_weeks(full, team)
                hj = {x: h[min(games.index(x), R.HORIZON)] for x in tw}
                share = {"curve": R.by_week(model.curve(row_state(r)), tgw, w),
                         "placement": R.by_week(alt.curve(row_state(r)), tgw, w),
                         **{name: {x: c for x in tw} for name, c in CONSTANTS.items()}}
                rec = {"season": s, "week": w, "gsis": gsis, "name": r["name"], "pos": r["pos"], "team": team,
                       "status": r["status"], "listed": r.get("listed"), "body": r["body"], "games": len(tw),
                       "level": statistics.mean(base.values()),
                       "actual": statistics.mean(act.get((gsis, x), 0.0) for x in tw),
                       "cluster": f"{s}-{gsis}", "team_cluster": f"{s}-{team}"}
                for name, sh in share.items():
                    rec[name] = statistics.mean(base[x] * sh[x] for x in tw)
                    rec[name + "_scaled"] = statistics.mean(base[x] * sh[x] * hj[x] for x in tw)
                recs.append(rec)
        print(f"{s}: {sum(1 for x in recs if x['season'] == s)} rows ({time.time() - t:.0f}s)", flush=True)
    return recs


def zero_ros_summary(recs: list[dict]) -> dict:
    def block(sub: list[dict], unit: str) -> dict:
        if len(sub) < 2:
            return {"n": len(sub)}
        b = {"n": len(sub), "level": round(statistics.mean(x["level"] for x in sub), 2),
             "actual": round(statistics.mean(x["actual"] for x in sub), 2)}
        for name in POINT_RULES:
            k = name + unit
            b[name] = {"mae": round(statistics.mean(abs(x[k] - x["actual"]) for x in sub), 3),
                       "bias": round(statistics.mean(x[k] - x["actual"] for x in sub), 3)}
            ea, eb = [x[k] - x["actual"] for x in sub], [x["curve" + unit] - x["actual"] for x in sub]
            pd = paired_diff(ea, eb, [x["cluster"] for x in sub])
            pt = paired_diff(ea, eb, [x["team_cluster"] for x in sub])
            b[name]["curve_gain"] = {"mean": round(pd["mean"], 4), "se": pd["se"] and round(pd["se"], 4),
                                     "z": pd["z"] and round(pd["z"], 1), "se_team_season": pt["se"] and round(pt["se"], 4),
                                     "pct": round(100 * pd["mean"] / pd["loss_a"], 1) if pd["loss_a"] else None}
            # Squared error: the loss for an expected value (a sum over weeks uses the mean).
            ps = paired_diff(ea, eb, [x["cluster"] for x in sub], squared=True)
            b[name]["rmse"] = round(math.sqrt(statistics.mean((x[k] - x["actual"]) ** 2 for x in sub)), 3)
            b[name]["curve_gain_sq"] = {"mean": round(ps["mean"], 3), "se": ps["se"] and round(ps["se"], 3),
                                        "z": ps["z"] and round(ps["z"], 1)}
        return b

    out = {}
    for group, pick in (("ruled_out", lambda x: x["status"] != "IR"), ("reserve", lambda x: x["status"] == "IR")):
        sub = [x for x in recs if pick(x)]
        out[group] = {}
        for unit, label in (("", "raw"), ("_scaled", "scaled_by_healthy_delivery")):
            out[group][label] = {
                "all": block(sub, unit), "level_6_plus": block([x for x in sub if x["level"] >= 6.0], unit),
                "by_season": {s: block([x for x in sub if x["season"] == s], unit) for s in ZERO_SEASONS},
                "by_status": {k: block([x for x in sub if x["status"] == k], unit)
                              for k in sorted({x["status"] for x in sub})},
                "by_pos": {k: block([x for x in sub if x["pos"] == k], unit) for k in SKILL},
                "by_games_left": {k: block([x for x in sub if lo <= x["games"] <= hi], unit)
                                  for k, (lo, hi) in (("1-3", (1, 3)), ("4-6", (4, 6)), ("7+", (7, 99)))}}
    return out


def slim(view: dict) -> dict:
    """The headline blocks of a reading (pooled, by season, by status), for the second reading in
    the report file."""
    out = {g: {k: view[g][k] for k in ("pooled", "by_season", "by_status")} for g in ("ruled_out", "reserve")}
    out["ros"] = {g: {unit: {k: v[k] for k in ("all", "by_season")} for unit, v in view["ros"][g].items()}
                  for g in ("ruled_out", "reserve")}
    return out


def raw_curve(rs: list[dict]) -> dict:
    """Unweighted share back by game j over rows (2026 outcomes as far as they are known)."""
    num_, den = [0] * (R.HORIZON + 1), [0] * (R.HORIZON + 1)
    for r in rs:
        lab = R.labels(r) if r["season"] < CURRENT else R.labels(r, last_week(r["season"]) + 1)
        for j, y in enumerate(lab):
            if y is not None:
                num_[j] += y
                den[j] += 1
    return {"n": den[0], "back_by": [round(a / b, 3) if b else None for a, b in zip(num_, den)]}


def questionable_reference(L: Loader) -> dict:
    """For reference only: the curve of a player who played his team's last game and is listed
    Questionable for the next one. Not an absence (returns.RULED_OUT): most of them play."""
    rows = []
    for s in range(FIRST_SEASON, CURRENT + 1):
        rq, _ = season_rows(L, s, ruled_out=R.RULED_OUT + ("Questionable",))
        rows += [r for r in rq if r["missed"] == 0 and r["status"] == "Questionable"]
    return raw_curve(rows)


def fallback_calibration(rows: list[dict]) -> dict:
    """The no-timeline rule (waivers.absent_share: the curve by status alone, counted from this
    week as if no game were missed) on rows where a state CAN be built, as a check of what it costs
    a player who gets it anyway: a QB (returns.adjust serves RB/WR/TE only) or one with no id
    match. Rolling origin by season. Rules: fallback (the status curve), half (0.5), own (his own
    state's curve, what he would get with a state). Out and Doubtful only: "IR" in the 1+ rows is
    "missing games off the report", not Sleeper's reserve-list status."""
    recs = []
    for s in ZERO_SEASONS:
        model = season_model(rows, s)
        for r in rows:
            if r["season"] != s or r["status"] not in R.RULED_OUT:
                continue
            lab = R.labels(r) if s < CURRENT else R.labels(r, last_week(s) + 1)
            own, fb = model.curve(row_state(r)), R.status_curve(model, r["status"])
            for j in range(1, R.HORIZON + 1):
                if lab[j] is not None:
                    recs.append({"y": lab[j], "cluster": spell_key(r), "pos": r["pos"], "missed": r["missed"],
                                 "curve": fb[j], "half": 0.5, "own": own[j]})

    def block(sub: list[dict]) -> dict:
        if not sub:
            return {"n": 0}
        out = {"n": len(sub), "spells": len({x["cluster"] for x in sub}),
               "rate": round(statistics.mean(x["y"] for x in sub), 3)}
        for name in ("curve", "half", "own"):
            out[name if name != "curve" else "fallback"] = {**_score(sub, name), "fallback_gain": _paired(sub, name)}
        return out

    return {"qb_none_missed": block([x for x in recs if x["pos"] == "QB" and x["missed"] == 0]),
            "qb_missed_1_plus": block([x for x in recs if x["pos"] == "QB" and x["missed"] > 0]),
            "all_none_missed": block([x for x in recs if x["missed"] == 0]),
            "all_missed_1_plus": block([x for x in recs if x["missed"] > 0])}


# ---------------------------------------------------------------------------
# Hurt in the game just played (Dec 2026): a status left over from the game he was hurt in,
# before the coming week's report rules (returns.HURT). Its own family (returns.ROOT_HURT).
# ---------------------------------------------------------------------------
# History can't see Sleeper's status on the Monday after a game (the state a live board is in), so
# the family is fitted on a stand-in. Every row is a player on week W's injury report with an injury
# (listings: a game status OR a practice listing only, so players cleared by Friday are in; until
# the 1 Dec 2026 review only rows with a game status were, which dropped about 2 in 5 of them):
#   left_early   he played his team's previous game at under 3/4 of his usual snap share (median of
#                his games so far). Chosen: an in-game exit is what Sleeper marks Out right away.
#                1,259 rows; the final report later said Out 33%, Doubtful 4%, Questionable 24%,
#                nothing (practice only) 39%.
#   new_listing  the report lists him with an injury that the previous week's did not (any snap
#                share). 4,438 rows; practice only 48%.
#   either       the two together.
#   left_early_status   a sensitivity only, never fitted for the board: left_early with a game
#                status on the final report (the population before the review). It selects on the
#                outcome's twin, so it shows how far the answer moves, nothing more.
# Being on week W's report at all is the one input from after Monday; its final status is read only
# by the sensitivity above (and kept in `listed` for the splits).
HURT_DEFS = ("left_early", "new_listing", "either", "left_early_status")
HURT_DEF = "left_early"
LEFT_EARLY = 0.75     # share of his usual snaps under which a game counts as one he left


def listings(injuries: list[dict]) -> R.Reports:
    """Week W's report as the stand-in reads it: every player it lists with an injury, a game status
    (Out, Doubtful, Questionable) or a practice listing only. nflverse leaves report_primary_injury
    blank when there is no game status, so a practice-only row (cleared by Friday) takes its body
    part from practice_primary_injury and has status "". Without that, every row would need a game
    status from the final report the state comes before (review, 1 Dec 2026)."""
    return R.Reports([{**r, "report_primary_injury": (r.get("report_primary_injury") or "").strip()
                       or (r.get("practice_primary_injury") or "").strip()} for r in injuries])


def hurt_rows(L: Loader, s: int) -> list[dict]:
    """Rows of the hurt-in-the-game family for one season, one per player and week W that meets any
    definition (flags `left_early`, `new_listing`; hurt_select picks a definition). The state is
    {status HURT, no game missed, position, body part from week W's report}; the outcome is the
    index of his team's first game he played from W on (0 = W itself), as for every family."""
    d = L.data(s)
    rep = listings(L.raw[s].get("listings") or L.raw[s]["injuries"])
    pos_of, name_of, teams_of = {}, {}, defaultdict(set)
    for r in d.pw:
        pos_of[r["player_id"]] = r["position"]
        name_of[r["player_id"]] = r["player_display_name"]
        teams_of[r["player_id"]].add(r["team"])
    tweeks = defaultdict(list)
    for (t, w) in d.team:
        tweeks[t].append(w)
    for t in tweeks:
        tweeks[t].sort()
    rows = []
    for gsis, pos in sorted(pos_of.items()):
        if pos not in SKILL + ("QB",):
            continue
        for team in sorted(teams_of[gsis]):
            full = player_games(d, gsis, name_of[gsis], team, 99)
            chron = sorted(full, key=lambda g: g["week"])
            for i, g in enumerate(chron):
                w = g["week"]
                if i == 0 or w > last_week(s):
                    continue
                prev = chron[i - 1]
                if not prev["played"] or prev["team"] != team:
                    continue
                now = rep.final(gsis, name_of[gsis], team, w)
                if not now or not R.is_injury(now[1]):
                    continue
                before = rep.final(gsis, name_of[gsis], team, prev["week"])
                snaps = [x["snap"] for x in chron[:i] if x["snap"]]
                med = statistics.median(snaps) if snaps else None
                frac = prev["snap"] / med if prev["snap"] is not None and med else None
                left = frac is not None and frac < LEFT_EARLY
                new = (not before or not R.is_injury(before[1])
                       or R.body_group(before[1]) != R.body_group(now[1]))
                if not (left or new):
                    continue
                st = {"status": R.HURT, "missed": 0, "ir_served": 0, "pos": pos, "body": R.body_group(now[1])}
                row = R.outcome_rows(s, full, st, w, tweeks[team])
                row.update({"gsis": gsis, "team": team, "name": name_of[gsis], "left_early": left,
                            "new_listing": new, "snap_frac": frac and round(frac, 3),
                            "listed": now[0] or "None", "opp": (d.games.get((team, w)) or {}).get("opp")})
                rows.append(row)
    return rows


def hurt_all_rows(L: Loader | None = None, rebuild: bool = False) -> list[dict]:
    path = OWN / "ret_hurt_rows.json"
    if path.exists() and not rebuild:
        return json.loads(path.read_text())
    L = L or Loader()
    rows = []
    for s in range(FIRST_SEASON, CURRENT + 1):
        rows += hurt_rows(L, s)
    path.write_text(json.dumps(rows))
    return rows


def hurt_select(rows: list[dict], definition: str = HURT_DEF) -> list[dict]:
    if definition == "either":
        return list(rows)
    if definition == "left_early_status":
        return [r for r in rows if r["left_early"] and r["listed"] not in ("None", "")]
    return [r for r in rows if r[definition]]


def hurt_state(r: dict) -> dict:
    return {"status": R.HURT, "missed": 0, "ir_served": 0, "pos": r["pos"], "body": r["body"]}


def today_state(r: dict, status: str = "Out") -> dict:
    """How the board read the same player before Dec 2026: ruled out for the next game (Sleeper's
    left-over Out), no game missed, his position and body part."""
    return {"status": status, "missed": 0, "ir_served": 0, "pos": r["pos"], "body": r["body"], "ir_confirmed": False}


def hurt_predictions(rows: list[dict], main_rows: list[dict], definition: str = HURT_DEF,
                     test_def: str | None = None) -> list[dict]:
    """One record per test row and game j = 0..HORIZON (j = 0 is week W itself, the game the
    left-over status is about). Fitted on the seasons before each one (rolling origin).
      hurt         the new family (fitted on `definition`'s rows)
      hurt_status  its pooled cell alone (what a QB or kicker gets: waivers' fallback)
      today        the Out family's curve for his position and body part (0 for game 0)
      doubtful     the same for a left-over Doubtful
      full         back for every game
    test_def: the rows tested (default: the fitted definition)."""
    fit_rows, test = hurt_select(rows, definition), hurt_select(rows, test_def or definition)
    out = []
    for s in ZERO_SEASONS:
        hm, om = season_model(fit_rows, s), season_model(main_rows, s)
        for r in test:
            if r["season"] != s:
                continue
            lab = R.labels(r) if s < CURRENT else R.labels(r, last_week(s) + 1)
            hs = hurt_state(r)
            c_h, c_p = hm.curve(hs), hm.curve({**hs, "pos": "?", "body": "?"})
            c_o, c_d = om.curve(today_state(r)), om.curve(today_state(r, "Doubtful"))
            for j in range(R.HORIZON + 1):
                if lab[j] is None:
                    continue
                out.append({"season": s, "j": j, "y": lab[j], "cluster": game_cluster(s, r["week"], r["team"], r.get("opp")),
                            "pos": r["pos"], "body": r["body"], "listed": r["listed"],
                            "hurt": c_h[j], "hurt_status": c_p[j], "today": c_o[j], "doubtful": c_d[j], "full": 1.0})
    return out


HURT_RULES = ("hurt", "hurt_status", "today", "doubtful", "full")


def hurt_calibration(recs: list[dict]) -> dict:
    def block(sub: list[dict]) -> dict:
        if not sub:
            return {"n": 0}
        b = {"n": len(sub), "spells": len({(x["cluster"], x["pos"], x["body"]) for x in sub if x["j"] == 0}) or None,
             "rate": round(statistics.mean(x["y"] for x in sub), 3),
             "mean_p": round(statistics.mean(x["hurt"] for x in sub), 3)}
        b.update({name: _score(sub, name) for name in HURT_RULES})
        b["vs"] = {name: _paired(sub, name, "hurt") for name in HURT_RULES}   # hurt vs hurt: the control
        return b

    out = {"pooled": block(recs), "game_0": block([x for x in recs if x["j"] == 0]),
           "by_j": {j: block([x for x in recs if x["j"] == j]) for j in range(R.HORIZON + 1)},
           "by_season": {s: block([x for x in recs if x["season"] == s]) for s in ZERO_SEASONS},
           "by_pos": {k: block([x for x in recs if x["pos"] == k]) for k in ("QB", "RB", "WR", "TE")},
           "by_body": {k: block([x for x in recs if x["body"] == k]) for k in sorted({x["body"] for x in recs})
                       if sum(1 for x in recs if x["body"] == k and x["j"] == 0) >= 30}}
    order = sorted(recs, key=lambda x: x["hurt"])
    n, rel = len(order), []
    for dd in range(10):
        part = order[dd * n // 10:(dd + 1) * n // 10]
        if part:
            rel.append({"decile": dd + 1, "pred": round(statistics.mean(x["hurt"] for x in part), 3),
                        "obs": round(statistics.mean(x["y"] for x in part), 3), "n": len(part)})
    out["reliability"] = rel
    return out


def hurt_ros(L: Loader, rows: list[dict], main_rows: list[dict], definition: str = HURT_DEF,
             cache: dict | None = None) -> list[dict]:
    """Points for RB/WR/TE in the stand-in state at week W, rolling origin by season: the volume
    model's level for each of his team's games x each rule's share of it (what the board publishes,
    returns.adjust), against what he scored (0 in a game he missed).
      later   weeks W+1..17 (the weeks the curve prices on a card; the unit the no-game-missed state
              was adopted on)
      week    week W alone (this week's chance of playing: today 0, the hurt curve's game 0)
      all     weeks W..17 as the card publishes them: this week stays 0 (the matrix, unchanged), the
              later weeks by each rule."""
    cache, recs = {} if cache is None else cache, []
    fit_rows = hurt_select(rows, definition)
    for s in ZERO_SEASONS:
        act, full = actual_points(L, s), L.data(s)
        hm, om = season_model(fit_rows, s), season_model(main_rows, s)
        by_week = defaultdict(list)
        for r in fit_rows:
            if r["season"] == s and r["pos"] in SKILL and r["week"] <= 17:
                by_week[r["week"]].append(r)
        t = time.time()
        for w in sorted(by_week):
            ctx = _ctx(L, s, w, cache)
            for r in by_week[w]:
                gsis, team = r["gsis"], r["team"]
                sp = {"player_id": gsis, "gsis_id": gsis, "full_name": r["name"], "position": r["pos"], "team": team}
                prof = ctx.profile(gsis, sp)
                if not prof or len(prof["role"]["window"]) < 2:
                    continue
                tgw = R.team_game_weeks(full, team)
                games = [x for x in tgw if w <= x <= min(17, last_week(s))]
                if not games or games[0] != w:
                    continue
                base = {x: (ctx.skill_week(prof, x) or {}).get("exp_pts") for x in games}
                if any(v is None for v in base.values()):
                    continue
                c_h, c_o = hm.curve(hurt_state(r)), om.curve(today_state(r))
                shares = {"hurt": R.by_week(c_h, tgw, w),
                          "hurt_status": R.by_week(hm.curve({**hurt_state(r), "pos": "?", "body": "?"}), tgw, w),
                          "today": R.by_week(c_o, tgw, w),
                          # This week by the family, later weeks by today's reading, kept coherent
                          # (returns.week_only_curve: the chance of being back never falls).
                          "floor": R.by_week(R.week_only_curve(c_h[0], c_o), tgw, w),
                          # For the record: the same two pieces joined by total probability (he plays
                          # this week, or he is ruled out and follows the Out curve).
                          "mix": R.by_week([c_h[0]] + [c_h[0] + (1 - c_h[0]) * x for x in c_o[1:]], tgw, w),
                          "full": {x: 1.0 for x in games}}
                actual = {x: act.get((gsis, x), 0.0) for x in games}
                rec = {"season": s, "week": w, "gsis": gsis, "name": r["name"], "pos": r["pos"], "team": team,
                       "body": r["body"], "listed": r["listed"], "games": len(games),
                       "level": statistics.mean(base.values()), "level_w": base[w],
                       "cluster": game_cluster(s, w, team, r.get("opp")),
                       "actual_later": statistics.mean(actual[x] for x in games[1:]) if len(games) > 1 else None,
                       "actual_week": actual[w], "actual_all": statistics.mean(actual.values())}
                for name, sh in shares.items():
                    later = [base[x] * sh[x] for x in games[1:]]
                    rec[name + "_later"] = statistics.mean(later) if later else None
                    rec[name + "_week"] = base[w] * sh[w]
                    # As the card publishes: this week from the matrix (0 for a left-over Out), later weeks by the rule.
                    rec[name + "_all"] = statistics.mean([0.0] + later)
                recs.append(rec)
        print(f"hurt points {s}: {sum(1 for x in recs if x['season'] == s)} rows ({time.time() - t:.0f}s)", flush=True)
    return recs


def hurt_ros_summary(recs: list[dict]) -> dict:
    def block(sub: list[dict], unit: str) -> dict:
        sub = [x for x in sub if x["actual_" + unit] is not None]
        if len(sub) < 2:
            return {"n": len(sub)}
        b = {"n": len(sub), "level": round(statistics.mean(x["level"] for x in sub), 2),
             "actual": round(statistics.mean(x["actual_" + unit] for x in sub), 2)}
        for name in ("hurt", "hurt_status", "today", "full"):
            k = f"{name}_{unit}"
            ea = [x[k] - x["actual_" + unit] for x in sub]
            eb = [x[f"hurt_{unit}"] - x["actual_" + unit] for x in sub]
            pd = paired_diff(ea, eb, [x["cluster"] for x in sub])
            b[name] = {"mae": round(pd["loss_a"], 3), "bias": round(statistics.mean(ea), 3),
                       "hurt_gain": {"mean": round(pd["mean"], 4), "se": pd["se"] and round(pd["se"], 4),
                                     "z": pd["z"] and round(pd["z"], 2),
                                     "pct": round(100 * pd["mean"] / pd["loss_a"], 1) if pd["loss_a"] else None}}
        return b

    out = {}
    for unit in ("later", "week", "all"):
        out[unit] = {"all": block(recs, unit),
                     "by_season": {s: block([x for x in recs if x["season"] == s], unit) for s in ZERO_SEASONS},
                     "by_pos": {k: block([x for x in recs if x["pos"] == k], unit) for k in SKILL},
                     "by_body": {k: block([x for x in recs if x["body"] == k], unit)
                                 for k in sorted({x["body"] for x in recs})
                                 if sum(1 for x in recs if x["body"] == k) >= 30},
                     "level_6_plus": block([x for x in recs if x["level"] >= 6.0], unit)}
    return out


def hurt_served_summary(recs: list[dict], served: tuple = R.HURT_SERVED) -> dict:
    """The change as served (returns.HURT_SERVED): the hurt curve for those body parts, today's
    reading for the rest, against today's reading everywhere. Pooled (every row of the state),
    targeted (the served body parts), each season and position; the no-change control is 0."""
    def block(sub: list[dict], unit: str) -> dict:
        sub = [x for x in sub if x["actual_" + unit] is not None]
        if len(sub) < 2:
            return {"n": len(sub)}
        old = [x[f"today_{unit}"] - x["actual_" + unit] for x in sub]
        new = [x[f"{'hurt' if x['body'] in served else 'today'}_{unit}"] - x["actual_" + unit] for x in sub]
        pd = paired_diff(old, new, [x["cluster"] for x in sub])
        ctl = paired_diff(old, old, [x["cluster"] for x in sub])
        return {"n": len(sub), "mae_today": round(pd["loss_a"], 3), "mae_served": round(pd["loss_b"], 3),
                "gain": round(pd["mean"], 4), "se": pd["se"] and round(pd["se"], 4), "z": pd["z"] and round(pd["z"], 2),
                "pct": round(100 * pd["mean"] / pd["loss_a"], 1) if pd["loss_a"] else None, "control": ctl["mean"]}

    out = {"served": list(served)}
    for unit in ("later", "all", "week"):
        tg = [x for x in recs if x["body"] in served]
        out[unit] = {"pooled": block(recs, unit), "targeted": block(tg, unit),
                     "by_season": {s: block([x for x in tg if x["season"] == s], unit) for s in ZERO_SEASONS},
                     "by_pos": {p: block([x for x in tg if x["pos"] == p], unit) for p in SKILL}}
    return out


def hurt_report(L: Loader, main_rows: list[dict]) -> dict:
    rows = hurt_all_rows(L)
    res = {"definitions": {}, "chosen": HURT_DEF}
    for dfn in HURT_DEFS:
        sel = hurt_select(rows, dfn)
        res["definitions"][dfn] = {
            "rows": len(sel), "raw": raw_curve(sel),
            "listed": {k: sum(1 for r in sel if r["listed"] == k) for k in sorted({r["listed"] for r in sel})},
            "by_pos": {p: raw_curve([r for r in sel if r["pos"] == p]) for p in ("QB", "RB", "WR", "TE")},
            "by_body": {b: raw_curve([r for r in sel if r["body"] == b]) for b in sorted({r["body"] for r in sel})
                        if sum(1 for r in sel if r["body"] == b) >= 30}}
    cal = {dfn: hurt_calibration(hurt_predictions(rows, main_rows, dfn)) for dfn in HURT_DEFS}
    res["calibration"] = cal[HURT_DEF]
    res["calibration_other_definitions"] = {d: {k: cal[d][k] for k in ("pooled", "game_0", "by_season")}
                                            for d in HURT_DEFS if d != HURT_DEF}
    # The chosen fit tested on the other populations (how the answer moves if the stand-in is wrong).
    res["chosen_fit_on_other_rows"] = {d: {k: v for k, v in hurt_calibration(
        hurt_predictions(rows, main_rows, HURT_DEF, d)).items() if k in ("pooled", "game_0")}
        for d in HURT_DEFS if d != HURT_DEF}
    cache = {}
    recs = hurt_ros(L, rows, main_rows, HURT_DEF, cache)
    (OWN / "ret_hurt_ros.json").write_text(json.dumps(recs))
    res["ros"] = hurt_ros_summary(recs)
    res["served"] = hurt_served_summary(recs)
    res["ros_other_definitions"] = {}
    for dfn in HURT_DEFS:
        if dfn != HURT_DEF:
            rr = hurt_ros(L, rows, main_rows, dfn, cache)
            sm = hurt_ros_summary(rr)
            res["ros_other_definitions"][dfn] = {u: {k: sm[u][k] for k in ("all", "by_season", "by_body")} for u in sm}
            sv = hurt_served_summary(rr)
            res["served_other_definitions"] = res.get("served_other_definitions", {})
            res["served_other_definitions"][dfn] = {u: {k: sv[u][k] for k in ("pooled", "targeted", "by_season")}
                                                    for u in ("later", "all", "week")}
    return res


def hurt_slim(res: dict) -> dict:
    """The hurt-in-the-game result as reports/returns.json keeps it: the headline numbers of every
    block (the full result stays in the script's cache, ret_hurt.json)."""
    def cal(b: dict) -> dict:
        if not b.get("n"):
            return b
        return {"n": b["n"], "rate": b["rate"], "mean_p": b["mean_p"],
                **{k: b[k]["brier"] for k in ("hurt", "today", "full")}, "vs_today": b["vs"]["today"]}

    def pts(b: dict) -> dict:
        if "hurt" not in b:
            return b
        return {"n": b["n"], "level": b["level"], "actual": b["actual"],
                **{k: b[k]["mae"] for k in ("hurt", "today", "full")}, "hurt_vs_today": b["today"]["hurt_gain"]}

    c = res["calibration"]
    out = {"chosen": res["chosen"], "definitions": res["definitions"],
           "calibration": {"pooled": cal(c["pooled"]), "game_0": cal(c["game_0"]),
                           "by_j": {j: cal(b) for j, b in c["by_j"].items()},
                           **{k: {g: cal(b) for g, b in c[k].items()} for k in ("by_season", "by_pos", "by_body")},
                           "reliability": c["reliability"]},
           "calibration_other_definitions": {d: {"pooled": cal(v["pooled"]), "game_0": cal(v["game_0"])}
                                             for d, v in res["calibration_other_definitions"].items()},
           "chosen_fit_on_other_rows": {d: {"game_0": cal(v["game_0"])} for d, v in res["chosen_fit_on_other_rows"].items()},
           "ros": {u: {"all": pts(v["all"]), **{k: {g: pts(b) for g, b in v[k].items()}
                                                 for k in ("by_season", "by_pos", "by_body")}}
                   for u, v in res["ros"].items()},
           "served": res["served"],
           "ros_other_definitions": {d: {u: pts(v[u]["all"]) for u in v} for d, v in res["ros_other_definitions"].items()},
           "served_other_definitions": {d: {u: {k: v[u][k] for k in ("pooled", "targeted")} | {"2026": v[u]["by_season"].get(2026, v[u]["by_season"].get("2026"))}
                                            for u in v} for d, v in res.get("served_other_definitions", {}).items()}}
    return out


SERVE_MIN_ROWS = 30     # a group with fewer test rows is judged with its parent (every injury)


def _prob_vs(sub: list[dict], new: str, base: str = "today") -> dict:
    cl = [x["cluster"] for x in sub]
    pb = paired_diff([x[base] - x["y"] for x in sub], [x[new] - x["y"] for x in sub], cl, squared=True)
    ll = paired_diff([_ll(x[base], x["y"]) for x in sub], [_ll(x[new], x["y"]) for x in sub], cl)
    r4 = lambda v: None if v is None else round(v, 4)  # noqa: E731
    return {"brier_gain": r4(pb["mean"]), "se": r4(pb["se"]), "z": pb["z"] and round(pb["z"], 2),
            "logloss_gain": r4(ll["mean"]), "logloss_se": r4(ll["se"]), "logloss_z": ll["z"] and round(ll["z"], 2),
            "clusters": pb["n_clusters"]}


def _prob_score(sub: list[dict], name: str) -> dict:
    return {"brier": round(statistics.mean((x[name] - x["y"]) ** 2 for x in sub), 4),
            "logloss": round(statistics.mean(_ll(x[name], x["y"]) for x in sub), 4)}


def _tenths(sub: list[dict], name: str) -> list[dict]:
    """Reliability by tenths of the chance said: how often it happened in each."""
    out = []
    for d in range(10):
        part = [x for x in sub if d / 10 <= x[name] < (d + 1) / 10 or (d == 9 and x[name] == 1.0)]
        if part:
            out.append({"bin": f"{d / 10:.1f}-{(d + 1) / 10:.1f}", "n": len(part),
                        "said": round(statistics.mean(x[name] for x in part), 3),
                        "happened": round(statistics.mean(x["y"] for x in part), 3)})
    return out


def _prob_block(sub: list[dict], new: str = "family", seasons: bool = True) -> dict:
    """One group's game-0 grade: the chance `new` says against today's 0, as a probability."""
    if len(sub) < 2:
        return {"n": len(sub)}
    b = {"n": len(sub), "played": round(statistics.mean(x["y"] for x in sub), 3),
         "said": round(statistics.mean(x[new] for x in sub), 3),
         "today": _prob_score(sub, "today"), new: _prob_score(sub, new),
         "vs_today": _prob_vs(sub, new), "control": _prob_vs(sub, "today")["brier_gain"],
         "reliability": _tenths(sub, new)}
    if seasons:
        b["by_season"] = {s: ({"n": len(ss), "played": round(statistics.mean(x["y"] for x in ss), 3),
                               "said": round(statistics.mean(x[new] for x in ss), 3),
                               "today": _prob_score(ss, "today"), new: _prob_score(ss, new),
                               "vs_today": _prob_vs(ss, new)} if len(ss) >= 2 else {"n": len(ss)})
                          for s in ZERO_SEASONS for ss in [[x for x in sub if x["season"] == s]]}
    return b


def season_zs(block: dict) -> dict:
    """{season: z} a group's block carries, for protocol.season_check: week blocks (by_season[s].vs_today.z,
    or a table row's z_seasons / z_now), later-weeks points blocks (_pts_vs: z_seasons, else z_now for
    the current season only, as blocks written before 24 Dec 2026 carry). A season without its own
    rows has z None: no evidence from that season, never a failure."""
    if block.get("by_season"):
        return {s: ((b or {}).get("vs_today") or {}).get("z") for s, b in block["by_season"].items()}
    if block.get("z_seasons"):
        return dict(block["z_seasons"])
    return {CURRENT: block.get("z_now")}


def _guarded(ok: bool, block: dict, cause: dict | None) -> dict:
    """{ok, guard, blocked}: the group's other condition `ok` and the season check (protocol.season_guard)."""
    blocks = P.season_check(season_zs(block))
    g = P.season_guard(blocks, CURRENT, cause)
    ok = bool(ok) and g["state"] != "blocked"
    return {"ok": ok, "guard": g["guard"] if ok else None, "blocked": g["fails"], "season_block": blocks}


def week_verdict_detail(block: dict, cause: dict | None = None) -> dict | None:
    """THE rule for this week's chance (Dec 2026): a group reads the family's game 0 when, on its
    own rows, rolling origin by season 2021-26, the family's Brier score is lower than today's
    reading (0) and the season check passes (protocol.season_guard, owner 25 Dec 2026: no season
    clearly worse, z < protocol.SEASON_BLOCK_Z, or exactly one, remembered by a season guard; two or
    more, or the latest complete season with a measured cause, block; the current season is one
    season, owner 24 Dec 2026; until then this read "current season z >= -1"). Returns {ok, guard
    ({season, z} or None), blocked (the reasons), season_block}; None for a group with fewer than
    SERVE_MIN_ROWS rows (no verdict of its own: hurt_served_table gives it its parent's)."""
    if block.get("n", 0) < SERVE_MIN_ROWS:
        return None
    return _guarded(block["vs_today"]["brier_gain"] > 0, block, cause)


def week_verdict(block: dict) -> bool | None:
    """week_verdict_detail's ok (None under SERVE_MIN_ROWS rows)."""
    d = week_verdict_detail(block)
    return None if d is None else d["ok"]


def later_verdict_detail(block: dict, cause: dict | None = None) -> dict | None:
    """THE rule for later weeks (the points rule the concussion curve was adopted on, the
    sound-and-not-harmful path): on the group's own rows the family is not worse than today's
    reading on rest-of-season points (pooled z >= protocol.SOUND_Z), and the season check passes
    (protocol.season_guard, as week_verdict_detail; _pts_vs carries every season's z in z_seasons, an
    older block only the current season's z_now; until 24 Dec 2026 this read "current season z >= -1").
    None under SERVE_MIN_ROWS rows: no verdict (not served)."""
    if block.get("n", 0) < SERVE_MIN_ROWS:
        return None
    return _guarded(block["z"] is not None and block["z"] >= P.SOUND_Z, block, cause)


def later_verdict(block: dict) -> bool | None:
    """later_verdict_detail's ok (None under SERVE_MIN_ROWS rows)."""
    d = later_verdict_detail(block)
    return None if d is None else d["ok"]


def _pts_vs(sub: list[dict], new, base, unit: str = "later") -> dict:
    """Points, absolute error: rule `new` against rule `base` (names of hurt_ros shares, or
    functions of the record giving the name) on the rows with an outcome for `unit`."""
    sub = [x for x in sub if x["actual_" + unit] is not None]
    if len(sub) < 2:
        return {"n": len(sub)}
    pick = lambda r, x: x[f"{r(x) if callable(r) else r}_{unit}"]  # noqa: E731
    old = [pick(base, x) - x["actual_" + unit] for x in sub]
    nw = [pick(new, x) - x["actual_" + unit] for x in sub]
    cl = [x["cluster"] for x in sub]
    pd, ctl = paired_diff(old, nw, cl), paired_diff(old, old, cl)
    zs = {}
    for s in [y for y in ZERO_SEASONS if any(x["season"] == y for x in sub)]:   # each scored season's z (season_check)
        ix = [i for i, x in enumerate(sub) if x["season"] == s]
        ps = paired_diff([old[i] for i in ix], [nw[i] for i in ix], [cl[i] for i in ix]) if len(ix) >= 2 else None
        zs[s] = ps and ps["z"] and round(ps["z"], 2)
    now = [i for i, x in enumerate(sub) if x["season"] == CURRENT]
    return {"n": len(sub), "mae_base": round(pd["loss_a"], 3), "mae_new": round(pd["loss_b"], 3),
            "gain": round(pd["mean"], 4), "se": pd["se"] and round(pd["se"], 4), "z": pd["z"] and round(pd["z"], 2),
            "pct": round(100 * pd["mean"] / pd["loss_a"], 1) if pd["loss_a"] else None,
            "n_now": len(now), "z_now": zs.get(CURRENT), "z_seasons": zs, "control": ctl["mean"]}


def hurt_by_week(rows: list[dict]) -> dict:
    """The family as the board serves it in season: refitted before every week with the season
    under way at its data-policy weight (returns.fit(rows, s, week)), against the by-season fit the
    tests use (the season's own rows left out). Game 0, Brier; positive z: the in-season fit is
    better. The served cells are fitted this way, so this is the check that the by-season test
    speaks for them."""
    fit_rows, recs = hurt_select(rows), []
    for s in ZERO_SEASONS:
        hs_model = season_model(fit_rows, s)
        for w in sorted({r["week"] for r in fit_rows if r["season"] == s}):
            hw = R.ReturnModel(R.fit(fit_rows, s, w))
            for r in fit_rows:
                if r["season"] != s or r["week"] != w:
                    continue
                lab = R.labels(r) if s < CURRENT else R.labels(r, last_week(s) + 1)
                if lab[0] is None:
                    continue
                st = hurt_state(r)
                recs.append({"season": s, "y": lab[0], "pos": r["pos"], "body": r["body"], "today": 0.0,
                             "cluster": game_cluster(s, r["week"], r["team"], r.get("opp")),
                             "by_week": hw.curve(st)[0], "by_season": hs_model.curve(st)[0]})

    def block(sub: list[dict]) -> dict:
        if len(sub) < 2:
            return {"n": len(sub)}
        return {"n": len(sub), "played": round(statistics.mean(x["y"] for x in sub), 3),
                "said_by_season": round(statistics.mean(x["by_season"] for x in sub), 3),
                "said_by_week": round(statistics.mean(x["by_week"] for x in sub), 3),
                "brier_by_season": _prob_score(sub, "by_season")["brier"],
                "brier_by_week": _prob_score(sub, "by_week")["brier"], "today": _prob_score(sub, "today")["brier"],
                "by_week_vs_by_season": {k: v for k, v in _prob_vs(sub, "by_week", "by_season").items()
                                         if k in ("brier_gain", "se", "z")},
                "by_week_vs_today": {k: v for k, v in _prob_vs(sub, "by_week").items() if k in ("brier_gain", "se", "z")}}

    return {"all": block(recs), "reliability": _tenths(recs, "by_week"),
            "by_body": {k: block([x for x in recs if x["body"] == k]) for k in sorted({x["body"] for x in recs})},
            "by_pos": {k: block([x for x in recs if x["pos"] == k]) for k in HURT_POS}}


HURT_POS = ("QB", "RB", "WR", "TE")     # the positions the family is fitted on (hurt_rows)


def hurt_now(rows: list[dict], main_rows: list[dict], ros_recs: list[dict] | None = None,
             later_served: tuple = R.HURT_SERVED) -> dict:
    """This week's chance of playing for a player hurt in the game just played, graded as a
    probability (Dec 2026, reports/returns.md, "This week's chance"). Game 0 only (the game the
    left-over status is about), rolling origin by season on the chosen stand-in, SE clustered by
    team-game. Rules:
      today   0 (the matrix's chance for a left-over Out)
      family  the hurt family's game 0 (returns.Returns.this_week_hurt)
    Every injury, each injury group and each position, each by season and with reliability by
    tenths of the chance said; the same on the other stand-ins (how the verdict moves if the
    stand-in is wrong); the family as fitted in season (hurt_by_week); and the served table
    (hurt_served_table: the rule, the numbers, the verdict).
    ros_recs (hurt_ros output, optional): the points views. This week alone (absolute error), for
    the record; later weeks by group, the unit the later-weeks served set is adopted on; and the
    join that keeps a week-only player's chance of being back from falling (returns.week_only_curve)."""
    def game0(test_def: str | None = None) -> list[dict]:
        return [{**x, "family": x["hurt"], "today": 0.0}
                for x in hurt_predictions(rows, main_rows, HURT_DEF, test_def) if x["j"] == 0]

    def groups(recs: list[dict], seasons: bool = True) -> dict:
        return {"every_injury": _prob_block(recs, seasons=seasons),
                "by_body": {k: _prob_block([x for x in recs if x["body"] == k], seasons=seasons)
                            for k in sorted({x["body"] for x in recs})},
                "by_pos": {k: _prob_block([x for x in recs if x["pos"] == k], seasons=seasons) for k in HURT_POS}}

    recs = game0()
    out = {"stand_in": HURT_DEF, "rows": len(recs), **groups(recs),
           "by_pos_body": {f"{p}|{k}": {kk: v for kk, v in _prob_block(sub, seasons=False).items() if kk != "reliability"}
                           for p in HURT_POS for k in sorted({x["body"] for x in recs})
                           for sub in [[x for x in recs if x["pos"] == p and x["body"] == k]] if len(sub) >= SERVE_MIN_ROWS},
           # The family tested on the other stand-ins' rows. "left_early_status" keeps only players the
           # final report then gave a game status (it selects on the outcome: the hardest case for
           # the family, not a population a board can see); "new_listing" is the broadest.
           "other_stand_ins": {d: {k: ({g: {kk: vv for kk, vv in b.items() if kk != "reliability"} for g, b in v.items()}
                                       if k != "every_injury" else {kk: vv for kk, vv in v.items() if kk != "reliability"})
                                   for k, v in groups(game0(d), seasons=False).items()}
                               for d in HURT_DEFS if d not in (HURT_DEF, "either")},
           "fitted_in_season": hurt_by_week(rows)}
    if ros_recs:
        bodies = sorted({x["body"] for x in ros_recs})
        as_served = lambda x: "hurt" if x["body"] in later_served else "today"  # noqa: E731
        joined = lambda x: "hurt" if x["body"] in later_served else "floor"     # noqa: E731
        out["points_week"] = {     # this week alone, absolute error: the unit the first verdict used
            "every_injury": _pts_vs(ros_recs, "hurt", "today", "week"),
            "by_body": {k: _pts_vs([x for x in ros_recs if x["body"] == k], "hurt", "today", "week") for k in bodies},
            "by_pos": {k: _pts_vs([x for x in ros_recs if x["pos"] == k], "hurt", "today", "week") for k in SKILL}}
        out["points_later"] = {    # later weeks, family against today's Out curve: the later-weeks rule
            "every_injury": _pts_vs(ros_recs, "hurt", "today"),
            "by_body": {k: _pts_vs([x for x in ros_recs if x["body"] == k], "hurt", "today") for k in bodies},
            "by_pos": {k: _pts_vs([x for x in ros_recs if x["pos"] == k], "hurt", "today") for k in SKILL},
            "as_served": _pts_vs(ros_recs, as_served, "today")}
        if "floor_later" in ros_recs[0]:
            touched = [x for x in ros_recs if x["body"] not in later_served]
            out["points_later_join"] = {   # later weeks as served now (week-only groups joined) against before
                "what": "this week by the family, later weeks by today's curve, never under this week's chance "
                        "(returns.week_only_curve), against today's curve alone; 'mix' joins them by total "
                        "probability instead",
                "pooled": _pts_vs(ros_recs, joined, as_served), "targeted": _pts_vs(touched, "floor", "today"),
                "by_season": {s: _pts_vs([x for x in touched if x["season"] == s], "floor", "today") for s in ZERO_SEASONS},
                "by_pos": {k: _pts_vs([x for x in touched if x["pos"] == k], "floor", "today") for k in SKILL},
                "by_body": {k: _pts_vs([x for x in touched if x["body"] == k], "floor", "today") for k in bodies
                            if k not in later_served},
                "mix_targeted": _pts_vs(touched, "mix", "today")}
    out["served"] = hurt_served_table(out, later_served)
    return out


def hurt_served_table(res: dict, later_keep: tuple | list = R.HURT_SERVED, later_by_rule: bool = False) -> dict:
    """Who reads the hurt family, as data/returns_params.json carries it ("hurt_served") and
    returns.HurtServed reads it: the verdict of each rule on each group, with the numbers beside it.
    No list is written by hand: a group is in because its row passes the rule.
      week   this week's chance (week_verdict, on calibration): each injury group and each position;
             a player reads it when his group and his position both pass. `other` is the verdict for
             a group with too few rows or none (an injury Sleeper doesn't name): every injury's.
      later  his later weeks (later_verdict, on rest-of-season points). `body` is the served set:
             the one already adopted (later_keep) unless later_by_rule, when it becomes every group
             that passes. `passes` says what the rule alone would serve today.
    res: hurt_now's result."""
    def row(b: dict, parent: bool | None = None) -> dict:
        d = week_verdict_detail(b)
        v = None if d is None else d["ok"]
        r = {"n": b.get("n", 0)}
        if b.get("n", 0) >= 2:
            z_now = ((b.get("by_season") or {}).get(CURRENT) or {}).get("vs_today", {}).get("z")
            r.update({"played": b["played"], "said": b["said"], "brier_today": b["today"]["brier"],
                      "brier_family": b["family"]["brier"], "z": b["vs_today"]["z"], "z_now": z_now,
                      "z_seasons": season_zs(b)})
        r["served"] = parent if v is None else v
        if d is not None and d["guard"]:
            r["guard"] = d["guard"]                  # served with one season remembered (protocol.season_guard)
        if v is None:
            r["judged"] = "every injury"
        return r

    every = row(res["every_injury"])
    week = {"rule": f"served when the family's Brier is under today's on the group's rows and at most one season is "
                    f"clearly worse (z < {P.SEASON_BLOCK_Z:g}; one is remembered in 'guard'); under {SERVE_MIN_ROWS} "
                    f"rows: every injury's verdict",
            "every_injury": every, "other": every["served"],
            "body": {k: row(b, every["served"]) for k, b in res["by_body"].items()},
            "pos": {k: row(b, False) for k, b in res["by_pos"].items()}}
    later = {"rule": f"passes when the family is not worse than today's curve on later-weeks points "
                     f"(z >= {P.SOUND_Z:g}) and at most one season is clearly worse (z < {P.SEASON_BLOCK_Z:g}; "
                     f"one is remembered in 'guard'), "
                     f"{SERVE_MIN_ROWS}+ rows",
             "body": sorted(later_keep), "table": {}}
    for k, b in (res.get("points_later") or {}).get("by_body", {}).items():
        d = later_verdict_detail(b)
        v = None if d is None else d["ok"]
        later["table"][k] = {"n": b.get("n", 0), **({"mae_today": b["mae_base"], "mae_family": b["mae_new"],
                                                     "pct": b["pct"], "z": b["z"], "z_now": b["z_now"],
                                                     "z_seasons": season_zs(b)}
                                                    if b.get("n", 0) >= 2 else {}), "passes": bool(v),
                             **({"guard": d["guard"]} if d and d["guard"] else {})}
    later["passes"] = sorted(k for k, r in later["table"].items() if r["passes"])
    if later_by_rule:
        later["body"] = later["passes"]
    return {"stand_in": res["stand_in"], "seasons": f"{ZERO_SEASONS[0]}-{ZERO_SEASONS[-1]}",
            "min_rows": SERVE_MIN_ROWS, "week": week, "later": later}


def write_hurt_served(table: dict, path: Path | None = None) -> dict:
    """Add (or refresh) "hurt_served" in data/returns_params.json. Nothing else in the file moves:
    the cells, lam and the fitted block are re-serialised and checked byte for byte."""
    path = path or ROOT / "data" / "returns_params.json"
    text = path.read_text()
    old = json.loads(text)
    new = {**{k: v for k, v in old.items() if k != "hurt_served"}, "hurt_served": table}
    dump = lambda o: json.dumps(o, separators=(",", ":"))  # noqa: E731
    base = dump({k: v for k, v in old.items() if k != "hurt_served"})
    out = dump(new)
    if "hurt_served" not in old and base != text:
        raise SystemExit(f"{path} is not in this script's format: refusing to rewrite it")
    path.write_text(out)      # base without its closing brace, then the table: nothing before it moves
    import assets
    assets.note_written(path)
    return new


def family_identity(old: dict, new: dict) -> dict:
    """The refit against the parameters before it: the cells of the first family (1+ games
    missed) and lam must be what they were; every difference there is listed. Cells of the new
    families (no game missed, a reserve list with 0 served) may be added or refreshed."""
    ok, nk = set(old["cells"]), set(new["cells"])
    diff, refreshed = [], 0
    for k in sorted(ok & nk):
        if old["cells"][k] == new["cells"][k]:
            continue
        if new_family(k):
            refreshed += 1
            continue
        o, n = old["cells"][k], new["cells"][k]
        diff.append({"cell": k, "max_dp": round(max(abs((a or 0) - (b or 0)) for a, b in zip(o["p"], n["p"])), 4),
                     "max_dn": round(max(abs(a - b) for a, b in zip(o["n"], n["n"])), 1)})
    return {"old_cells": len(ok), "new_cells": len(nk), "first_family_cells": sum(1 for k in ok if not new_family(k)),
            "removed": sorted(ok - nk), "removed_first_family": sorted(k for k in ok - nk if not new_family(k)),
            "added": len(nk - ok), "added_all_new_families": all(new_family(k) for k in nk - ok),
            "old_cells_changed": diff, "new_family_cells_refreshed": refreshed,
            "lam_identical": old.get("lam") == new.get("lam")}


def new_family(key: str) -> bool:
    """Is this cell in a family added in Dec 2026 (no game missed, or a reserve list, 0 served)?"""
    parts = key.split("|")
    return key in (R.ROOT_NONE_MISSED, R.ROOT_HURT) or (len(parts) >= 2 and parts[1] == "0")


def hurt_family(key: str) -> bool:
    """Is this cell in the hurt-in-the-game family (returns.ROOT_HURT, Dec 2026)?"""
    return key == R.ROOT_HURT or key.split("|")[0] == R.HURT


def fallback_curves(params: dict) -> dict:
    """The served curve by status alone, for a player no state can be built for
    (waivers.absent_share): the model's status cell with no game missed; a reserve list counts 0
    (returns.served_curve)."""
    model = R.ReturnModel(params)
    return {st: R.status_curve(model, st) for st in ("Out", "Doubtful", "IR")}


def write_params(rows: list[dict], events: list[dict], add_families: bool = False,
                 path: Path | None = None, hurt: list[dict] | None = None, only_hurt: bool = False) -> dict:
    """Fit on everything known now and write data/returns_params.json.
    Refuses a row cache built before Dec 2026 (no no-game-missed rows): writing from it would
    silently drop the no-game-missed and reserve cells from the file.
    add_families: a refit on a newer download moves the first family a little (nflverse corrects
    old rows; a week under way changes which 2026 returns are complete). When only the new
    families are wanted, the first one and lam stay byte for byte what the file holds.
    hurt: the hurt-in-the-game rows of the chosen definition (hurt_select), fitted as their own
    family. only_hurt (with add_families): every cell already in the file stays byte for byte, the
    no-game-missed and reserve families included; only the hurt family is added or refreshed."""
    path = path or ROOT / "data" / "returns_params.json"
    zero = sum(1 for r in rows if r["missed"] == 0 and (r["season"] < CURRENT or r["week"] <= LAST_DATA_WEEK[CURRENT]))
    if not zero:
        raise SystemExit(f"{OWN / 'ret_rows.json'} has no no-game-missed rows: run `returns_fit.py rows` first")
    if only_hurt and not (add_families and hurt):
        raise SystemExit("--only-hurt needs --add-families and the hurt rows (`returns_fit.py hurt-rows`)")
    p = params_at(rows + list(hurt or []), events, CURRENT, LAST_DATA_WEEK[CURRENT] + 1)
    n_hurt = sum(1 for r in hurt or [] if r["season"] < CURRENT or r["week"] <= LAST_DATA_WEEK[CURRENT])
    n_all = p.pop("rows") - n_hurt
    p["fitted"] = {"seasons": f"{FIRST_SEASON}-{CURRENT}", "through_week": LAST_DATA_WEEK[CURRENT],
                   "absence_rows": n_all - zero, "no_game_missed_rows": zero, "return_events": len(events)}
    if hurt:
        p["fitted"]["hurt_rows"] = n_hurt
        p["fitted"]["hurt_definition"] = HURT_DEF
    # Compact: drop cells with almost no data.
    p["cells"] = {k: v for k, v in p["cells"].items() if max(v["n"]) >= 3 or k.count("|") <= 1}
    if add_families:
        old = R.load_params(path)
        if not old:
            raise SystemExit(f"--add-families needs the parameters it keeps: {path} is missing or unreadable")
        if only_hurt:
            p["cells"] = {**{k: v for k, v in old["cells"].items() if not hurt_family(k)},
                          **{k: v for k, v in p["cells"].items() if hurt_family(k)}}
        else:
            new = {k: v for k, v in p["cells"].items() if new_family(k)}
            p["cells"] = {**{k: v for k, v in old["cells"].items() if not new_family(k)}, **new}
        p["lam"] = old["lam"]
        p["fitted"] = {**old["fitted"], "no_game_missed_rows": old["fitted"].get("no_game_missed_rows", zero)
                       if only_hurt else zero}
        if hurt:
            p["fitted"].update({"hurt_rows": n_hurt, "hurt_definition": HURT_DEF})
    path.write_text(json.dumps(p, separators=(",", ":")))
    import assets
    assets.note_written(path)
    return p


CASES = [(2025, 7, "Rico Dowdle"), (2025, 8, "Rachaad White"), (2025, 8, "Kimani Vidal")]


def case(L: Loader, rows, events, s: int, w: int, name: str) -> dict:
    """What the board would have said about one fill-in, and what happened."""
    inp = Inputs(season=s, week=w, league=league(), roster_name="", roster_id=0, roster_players=[], starters=[],
                 reserve=[], sleeper_players={}, player_weeks=L.raw[s]["player_weeks"],
                 team_weeks=L.raw[s]["team_weeks"], snaps=L.raw[s]["snaps"], injuries=L.raw[s]["injuries"],
                 schedule=L.schedule, injury_source="nflverse", history={y: L.raw[y] for y in L.raw if y < s},
                 id_map={})
    ctx = Ctx(inp)
    ret = R.Returns(ctx, params_at(rows, events, s, w))
    gsis = next(g for g, wr in ctx.cur.rows.items() if wr[max(wr)]["player_display_name"] == name)
    last = ctx.cur.rows[gsis][max(ctx.cur.rows[gsis])]
    sp = {"player_id": gsis, "gsis_id": gsis, "full_name": name, "position": last["position"], "team": last["team"]}
    prof = ctx.profile(gsis, sp)
    adj = ret.adjust(prof)
    base = ctx.skill_ros(prof, w)
    act = actual_points(L, s)
    tw = [x for x in R.team_game_weeks(L.data(s), last["team"]) if w <= x <= 17][:6]
    full = L.data(s)
    out = {"season": s, "week": w, "name": name, "team": last["team"],
           "base": {x: base["weekly"][x] for x in tw}, "adjusted": {x: adj["weekly"][x] for x in tw} if adj else None,
           "actual": {x: round(act.get((gsis, x), 0.0), 1) for x in tw},
           "note": adj and R.note(name, adj, prof["pos"], w), "leaders": []}
    for Ld in (adj or {}).get("leaders", []):
        a_full = player_games(full, Ld["gsis"], Ld["name"], last["team"], 99)
        back = min((g["week"] for g in a_full if g["played"] and g["week"] >= w), default=None)
        out["leaders"].append({"name": Ld["name"], "state": {k: Ld["state"][k] for k in ("status", "missed", "body")},
                               "p_back": {x: round(v, 2) for x, v in Ld["p_back"].items() if x in tw},
                               "with": Ld["split"], "post": Ld["post"], "actually_back_week": back})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["rows", "calibrate", "ros", "params", "case", "zero", "hurt-rows", "hurt",
                                    "hurt-now", "hurt-served"])
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--weeks")
    ap.add_argument("--season", type=int)
    ap.add_argument("--report", action="store_true", help="zero: also write the result into reports/returns.json")
    ap.add_argument("--add-families", action="store_true",
                    help="params: keep the file's 1+ games missed cells and lam exactly as they are and "
                         "add (or refresh) only the no-game-missed and reserve-placement cells")
    ap.add_argument("--only-hurt", action="store_true",
                    help="params --add-families: keep every cell in the file and add only the hurt-in-the-game family")
    ap.add_argument("--later-by-rule", action="store_true",
                    help="hurt-served: the later-weeks served set becomes every group that passes the points rule "
                         "(default: the set the file already serves is kept, and the table says what passes)")
    a = ap.parse_args()
    if a.cmd == "hurt-rows":
        print(len(hurt_all_rows(rebuild=True)), "hurt-in-the-game rows (every definition)")
        return
    if a.cmd == "rows":
        rows, events = all_rows(rebuild=True)
        print(len(rows), len(events))
        return
    rows, events = all_rows()
    if a.cmd == "calibrate":
        res = calibrate(rows, events)
        (OWN / "ret_calibration.json").write_text(json.dumps(res, indent=1))
        print(json.dumps({k: {n: v[n] for n in v if n != "reliability" and not isinstance(v[n], dict) or n.startswith("model_vs")}
                          for k, v in res.items()}, indent=1)[:4000])
    elif a.cmd == "zero":
        # The first reading (game time) at the top level; the report reading beside it.
        L, cache = Loader(), {}
        views = {}
        for reading in READINGS:
            v = {g: zero_calibration(rows, g, reading) for g in ("ruled_out", "reserve")}
            recs = zero_ros(L, rows, reading, cache)
            (OWN / f"ret_zero_ros_{reading}.json").write_text(json.dumps(recs))
            v["ros"] = zero_ros_summary(recs)
            views[reading] = v
        res = {**views["game_time"], "report_reading": slim(views["report"])}
        healthy = healthy_delivery(L)
        res["healthy_delivery"] = {
            "share_of_level": [round(x, 3) for x in delivery_before(healthy, CURRENT)],
            "played": [round(sum(v[j][2] for v in healthy.values()) / sum(v[j][3] for v in healthy.values()), 3)
                       for j in range(R.HORIZON + 1)],
            "player_weeks": sum(v[1][3] for v in healthy.values())}
        res["questionable_reference"] = questionable_reference(L)
        res["fallback"] = fallback_calibration(rows)
        zero_rows = [r for r in rows if r["missed"] == 0]
        res["rows"] = {st: {"n": sum(1 for r in zero_rows if r["status"] == st),
                            **raw_curve([r for r in zero_rows if r["status"] == st])}
                       for st in ("Out", "Doubtful", "IR")}
        # The same rows as a board reads them at game time, and the placed ones alone.
        res["rows"]["game_time"] = {st: raw_curve([r for r in placement_rows(zero_rows) if r["status"] == st])
                                    for st in ("Out", "Doubtful", "IR")}
        res["rows"]["placed"] = raw_curve([r for r in zero_rows if r.get("placed")])
        (OWN / "ret_zero.json").write_text(json.dumps(res, indent=1))
        if a.report:
            rp = OUT / "returns.json"
            rep = json.loads(rp.read_text()) if rp.exists() else {}
            rep["no_game_missed"] = res
            rp.write_text(json.dumps(rep, indent=1) + "\n")
        for g in ("ruled_out", "reserve"):   # the game-time reading
            print(g, json.dumps({k: res[g]["pooled"][k] for k in res[g]["pooled"] if k != "vs"}))
            print("  curve vs:", json.dumps(res[g]["pooled"]["vs"]))
            for unit in ("raw", "scaled_by_healthy_delivery"):
                print(f"  points, {unit}:", json.dumps(res["ros"][g][unit]["all"]))
    elif a.cmd == "ros":
        L = Loader()
        seasons = (a.season,) if a.season else (SELECT, CONFIRM)
        weeks = None
        if a.weeks:
            lo, hi = map(int, a.weeks.split("-"))
            weeks = range(lo, hi + 1)
        recs = ros_eval(L, rows, events, seasons, weeks)
        (OWN / f"ret_ros_{'_'.join(map(str, seasons))}.json").write_text(json.dumps(recs))
        print(json.dumps({s: summarize(recs, s) for s in seasons}, indent=1))
    elif a.cmd == "case":
        L = Loader()
        res = [case(L, rows, events, s, w, n) for s, w, n in CASES]
        (OWN / "ret_cases.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res, indent=1))
    elif a.cmd == "hurt":
        res = hurt_report(Loader(), rows)
        (OWN / "ret_hurt.json").write_text(json.dumps(res, indent=1))
        if a.report:
            rp = OUT / "returns.json"
            rep = json.loads(rp.read_text()) if rp.exists() else {}
            rep["hurt_last_game"] = hurt_slim(res)
            rp.write_text(json.dumps(rep, indent=1) + "\n")
        print("game 0:", json.dumps({k: v for k, v in res["calibration"]["game_0"].items() if k != "vs"}))
        print("  vs:", json.dumps(res["calibration"]["game_0"]["vs"]))
        for u in ("later", "week", "all"):
            print(f"points {u}:", json.dumps(res["ros"][u]["all"]))
    elif a.cmd in ("hurt-now", "hurt-served"):
        # This week's chance for the hurt-in-the-game state, graded as a probability (no refit of
        # the cells). hurt-served also writes the served table into data/returns_params.json.
        rp_ros = OWN / "ret_hurt_ros.json"
        ros_recs = json.loads(rp_ros.read_text()) if rp_ros.exists() else None
        if a.cmd == "hurt-served" and not ros_recs:
            raise SystemExit("hurt-served needs the points records: run `returns_fit.py hurt` first")
        keep = ((R.load_params() or {}).get("hurt_served") or {}).get("later", {}).get("body") or R.HURT_SERVED
        res = hurt_now(hurt_all_rows(), rows, ros_recs, tuple(keep))
        if a.later_by_rule:
            res["served"] = hurt_served_table(res, keep, later_by_rule=True)
        (OWN / "ret_hurt_now.json").write_text(json.dumps(res, indent=1))
        if a.cmd == "hurt-served":
            write_hurt_served(res["served"])
        if a.report:
            rp = OUT / "returns.json"
            rep = json.loads(rp.read_text()) if rp.exists() else {}
            rep["hurt_this_week"] = res
            rp.write_text(json.dumps(rep, indent=1) + "\n")
        print("every injury", {x: v for x, v in res["every_injury"].items() if x not in ("by_season", "reliability")})
        sv = res["served"]
        for g in ("body", "pos"):
            for k, r in sv["week"][g].items():
                print(f"  week {g:4} {k:11}", r)
        print("  later served:", sv["later"]["body"], "| passes the points rule today:", sv["later"]["passes"])
    elif a.cmd == "params":
        hurt = hurt_select(hurt_all_rows()) if (OWN / "ret_hurt_rows.json").exists() else None
        p = write_params(rows, events, a.add_families, hurt=hurt, only_hurt=a.only_hurt)
        print(len(p["cells"]), "cells;", json.dumps(p["lam"]))

if __name__ == "__main__":
    main()
