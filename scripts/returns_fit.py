"""Fit and evaluate return timelines and post-return roles (offline).

    python scripts/returns_fit.py rows        # build state rows + return events, 2020-2026 (cached)
    python scripts/returns_fit.py calibrate   # walk-forward Brier/log loss on 2025 (select) and 2026 (confirm)
    python scripts/returns_fit.py ros         # rest-of-season accuracy before/after, 2025 and 2026
    python scripts/returns_fit.py params      # write data/returns_params.json (everything known now)
    python scripts/returns_fit.py case        # case studies

Reads the shared .cache read-only; writes its own caches as .cache/ret_*.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import returns as R  # noqa: E402
from model import SKILL, Ctx, Data, Inputs, player_games, total_points  # noqa: E402
from sources import CACHE, FIRST_SEASON, ROOT, Fetcher  # noqa: E402
from stats import game_cluster, paired_diff  # noqa: E402

CURRENT = 2026
SELECT, CONFIRM = 2025, 2026
LAST_DATA_WEEK = {2026: 11}
OUT = ROOT / "reports"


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
                           "snaps": self.f.snaps(s, CURRENT), "injuries": self.f.injuries(s, CURRENT)}
        self.full = {}

    def data(self, s: int) -> Data:
        if s not in self.full:
            r = self.raw[s]
            self.full[s] = Data(s, 99, r["player_weeks"], r["team_weeks"], r["snaps"], r["injuries"], self.schedule)
        return self.full[s]


def last_week(s: int) -> int:
    return LAST_DATA_WEEK.get(s, 17 if s == 2020 else 18)


# ---------------------------------------------------------------------------
# Rows: absence states with outcomes, and return events for lam
# ---------------------------------------------------------------------------
def season_rows(L: Loader, s: int) -> tuple[list[dict], list[dict]]:
    d = L.data(s)
    rep = R.Reports(L.raw[s]["injuries"])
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
        for team in teams_of[gsis]:
            full = player_games(d, gsis, name_of[gsis], team, 99)
            chron = sorted(full, key=lambda g: g["week"])
            for i, g in enumerate(chron):
                w = g["week"]
                if i == 0 or w > last_week(s):
                    continue
                prev = chron[i - 1]
                if prev["played"] or not any(x["played"] and x["team"] == team for x in chron[:i]):
                    continue
                games_w = player_games(d, gsis, name_of[gsis], team, w)
                st = R.absence(games_w, rep, gsis, name_of[gsis], team, w, pos)
                if not st:
                    continue
                row = R.outcome_rows(s, full, st, w, tweeks[team])
                row.update({"gsis": gsis, "team": team, "name": name_of[gsis]})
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
        # The state going into the game he came back in (g == 0) closes a spell.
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
        for x in by_team_pos[(team, pos)] - {a}:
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
    path = CACHE / "ret_rows.json"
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
    ap.add_argument("cmd", choices=["rows", "calibrate", "ros", "params", "case"])
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--weeks")
    ap.add_argument("--season", type=int)
    a = ap.parse_args()
    if a.cmd == "rows":
        rows, events = all_rows(rebuild=True)
        print(len(rows), len(events))
        return
    rows, events = all_rows()
    if a.cmd == "calibrate":
        res = calibrate(rows, events)
        (CACHE / "ret_calibration.json").write_text(json.dumps(res, indent=1))
        print(json.dumps({k: {n: v[n] for n in v if n != "reliability" and not isinstance(v[n], dict) or n.startswith("model_vs")}
                          for k, v in res.items()}, indent=1)[:4000])
    elif a.cmd == "ros":
        L = Loader()
        seasons = (a.season,) if a.season else (SELECT, CONFIRM)
        weeks = None
        if a.weeks:
            lo, hi = map(int, a.weeks.split("-"))
            weeks = range(lo, hi + 1)
        recs = ros_eval(L, rows, events, seasons, weeks)
        (CACHE / f"ret_ros_{'_'.join(map(str, seasons))}.json").write_text(json.dumps(recs))
        print(json.dumps({s: summarize(recs, s) for s in seasons}, indent=1))
    elif a.cmd == "case":
        L = Loader()
        res = [case(L, rows, events, s, w, n) for s, w, n in CASES]
        (CACHE / "ret_cases.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res, indent=1))
    elif a.cmd == "params":
        p = params_at(rows, events, CURRENT, LAST_DATA_WEEK[CURRENT] + 1)
        p["fitted"] = {"seasons": f"{FIRST_SEASON}-{CURRENT}", "through_week": LAST_DATA_WEEK[CURRENT],
                       "absence_rows": p.pop("rows"), "return_events": len(events)}
        # Compact: drop cells with almost no data.
        p["cells"] = {k: v for k, v in p["cells"].items() if max(v["n"]) >= 3 or k.count("|") <= 1}
        (ROOT / "data" / "returns_params.json").write_text(json.dumps(p, separators=(",", ":")))
        print(len(p["cells"]), "cells;", json.dumps(p["lam"]))


if __name__ == "__main__":
    main()
