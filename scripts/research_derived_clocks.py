#!/usr/bin/env python3
"""Derivation job 7, task 2: the clocks (practice day, final-report lead, return horizon) and the card-range and
odds settings. Research only: nothing live reads this file and it edits no model module (values are passed in or set
as module attributes inside this process).

Registry: reports/registry/derive_later_clocks_20261229.jsonl (primaries committed before any score). Common rule:
today's value is the control (scores exactly 0); the derived value is the nested walk-forward pick (season Y reads
the grid value best over the scored seasons before Y, seasons equal; the first scored season reads today's; ties:
nearest today's, then the lower); pooled optimum with a bootstrap interval and the plateau centre beside it; paired
on identical rows, SE clustered; protocol.verdict with the season rule. No arm refits trees: 0 seeds.

  python3 scripts/research_derived_clocks.py practice [--record]
  python3 scripts/research_derived_clocks.py final [--record]
  python3 scripts/research_derived_clocks.py horizon [--record]
  python3 scripts/research_derived_clocks.py ranges --work DIR [--record]     (after research_ranges.py prep)
  python3 scripts/research_derived_clocks.py odds [--record]
  python3 scripts/research_derived_clocks.py summary
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as M  # noqa: E402
import protocol as P  # noqa: E402
import returns as RT  # noqa: E402
from sources import CACHE, ET, ROOT  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_later_clocks_20261229.jsonl"
OUT = ROOT / "reports" / "derived_later_t2.json"
NEXT = P.CURRENT + 1
BOOT = 300
SEED = 20261229
DATED = (2021, 2022, 2023, 2024)             # seasons whose nflverse injury file carries a usable date_modified
FACT_SEASONS = (2020,) + DATED               # 2020 is shown in the fact tables only: its stamps sit about 8 hours
#                                              early (median posting 07:53 ET against 15:14-15:40 in 2021-24), so
#                                              they are not the posting hour and 2020 is not scored
UNDATED = (2025, 2026)                       # the column is absent: not checkable from nflverse
NOT_CHECKABLE = {"2020": "date_modified is filled but about 8 hours early (median 07:53 ET): not a posting time",
                 "2025": "nflverse's file has no date_modified column this season",
                 "2026": "nflverse's file has no date_modified column this season"}
ZONE = {"ET": "ATL BAL BUF CAR CIN CLE DET IND JAX MIA NE NYG NYJ PHI PIT TB WAS".split(),
        "CT": "CHI DAL GB HOU KC MIN NO TEN".split(), "MT": "ARI DEN".split(), "PT": "LA LAC LV SEA SF".split()}
TEAM_ZONE = {t: z for z, ts in ZONE.items() for t in ts}
BUILD_UTC_HOURS = (4, 16, 1, 22)             # the regular builds (:10 past, board.yml)
SOUND = {
    "clocks_practice_day": "teams post a day's practice report at a measured hour; a refresh before it holds the "
                           "day before's line, one after it today's",
    "clocks_final_lead": "the final report (game statuses) is posted a measured number of hours before kickoff",
    "returns_horizon": "a player ruled out returns over a number of team games the return records show",
    "range_knobs": "a published 10th-90th percentile range must hold 80% of results",
    "odds_knobs": "teammate and opponent scores are correlated as the paired results show",
}


def log(*a):
    print(*a, flush=True)


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if math.isnan(float(o)) else round(float(o), 5)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def save(block: str, value) -> None:
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old.setdefault("about", "Derivation job 7 task 2 (clocks, ranges, odds): scripts/research_derived_clocks.py; "
                            "registry reports/registry/derive_later_clocks_20261229.jsonl; season rule " + P.RULE +
                            "; 0 seeds (no arm refits trees or boosted models); nothing live changed.")
    old[block] = clean(value)
    OUT.write_text(json.dumps(old, indent=1) + "\n")


def record(args, idea: str, variant: str, result) -> None:
    if args.record:
        P.Registry(REG).record(idea, variant, clean(result))
        log(f"recorded {idea} / {variant}")


# ---------------------------------------------------------------------------
# Shared measures (losses already taken; gain + = the arm better)
# ---------------------------------------------------------------------------
def pd(la, lb, cl) -> dict:
    n = len(la)
    if not n:
        return {"n": 0}
    d = la - lb
    d = np.where(np.abs(d) < 1e-12, 0.0, d)
    mean = float(d.mean())
    _, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, weights=d - mean)
    G = len(s)
    if not d.any():
        mean, se = 0.0, 0.0
    elif G < 10:
        se = None
    else:
        se = math.sqrt(G / (G - 1) * float((s ** 2).sum())) / n
    z = None if se is None else (0.0 if mean == 0 else (mean / se if se else None))
    a = float(la.mean())
    return {"gain": mean, "se": se, "z": z, "n": int(n), "mae_a": a, "mae_b": float(lb.mean()),
            "pct": mean / a if a else None}


def per_season(la, lb, cl, s, seasons, m=None) -> dict:
    out = {}
    for y in seasons:
        k = (s == y) if m is None else (m & (s == y))
        if k.any():
            out[y] = pd(la[k], lb[k], cl[k])
    return out


def brief(per: dict, unit: str = "loss") -> dict:
    pl = P.pooled(per)
    return {"pooled": {"pct": None if pl["pct"] is None else round(100 * pl["pct"], 3), "z": pl["z"], "gain": pl["gain"],
                       "se": pl["se"], "n": pl["n"], unit + "_today": pl["mae_a"], unit + "_arm": pl["mae_b"]},
            "seasons": {y: {"pct": None if d.get("pct") is None else round(100 * d["pct"], 3), "z": P._z(d), "n": d["n"],
                            unit + "_today": round(d["mae_a"], 5), unit + "_arm": round(d["mae_b"], 5)}
                        for y, d in per.items()}}


def subset(per: dict) -> dict:
    pl = P.pooled(per)
    return {"gain": pl["gain"], "se": pl["se"], "z": pl["z"], "n": pl["n"],
            "pct": None if pl["pct"] is None else round(100 * pl["pct"], 3)}


def verdict(idea: str, variant: str, per: dict, per_target: dict | None) -> dict:
    v = P.verdict(per, subset(per_target) if per_target else None, SOUND[idea],
                  registry_entry=P.Registry(REG).entry(idea, variant))
    keys = ("adopt", "path", "verdict", "reasons", "season_block", "guard", "expected_realised", "rule", "registry")
    return {k: v.get(k) for k in keys}


def control(name: str, la, cl, s, seasons) -> dict:
    per = per_season(la, la, cl, s, seasons)
    z = {y: (d["gain"], d["z"]) for y, d in per.items()}
    assert all(g == 0.0 and zz == 0.0 for g, zz in z.values()), z
    log(f"CONTROL {name}: today's against today's, every season gain 0.0 z 0.0")
    return {y: {"gain": g, "z": zz} for y, (g, zz) in z.items()}


def nested(mat, key, today_i: int, seasons) -> dict:
    """mat [grid, season] mean loss. {season: grid index}; the season after the last = the proposal."""
    picks = {seasons[0]: today_i}
    for j in range(1, len(seasons) + 1):
        obj = mat[:, :j].mean(1)
        best = [i for i in range(len(obj)) if obj[i] <= obj.min() + 1e-12]
        picks[seasons[j] if j < len(seasons) else "next"] = min(best, key=key)
    return picks


def boot_opt(L, cl, s, seasons, key=None) -> np.ndarray:
    """BOOT resamples of clusters within each season; the grid index with the best season-equal loss each time."""
    rng = np.random.default_rng(SEED)
    cs = []
    for y in seasons:
        k = s == y
        _, inv = np.unique(cl[k], return_inverse=True)
        G = inv.max() + 1
        cs.append((np.vstack([np.bincount(inv, weights=l[k], minlength=G) for l in L]), np.bincount(inv, minlength=G)))
    pick = np.empty(BOOT, int)
    for b in range(BOOT):
        tot = 0.0
        for sums, cnt in cs:
            i = rng.integers(0, len(cnt), len(cnt))
            tot = tot + sums[:, i].sum(1) / cnt[i].sum()
        pick[b] = int(np.argmin(tot))
    return pick


def plateau(L, cl, s, seasons, best: int) -> list[int]:
    keep = []
    for i in range(len(L)):
        if i == best:
            keep.append(i)
            continue
        pl = P.pooled(per_season(L[i], L[best], cl, s, seasons))     # gain + = best better than i
        if pl["se"] is not None and pl["gain"] <= pl["se"]:
            keep.append(i)
    return keep


def readings(L, cl, s, seasons, grid, today_i: int, key, bounds=()) -> tuple[dict, dict]:
    """The three readings of one constant on a 1-D or flattened grid. L [grid][rows] losses."""
    mat = np.array([[L[i][s == y].mean() for y in seasons] for i in range(len(grid))])
    picks = nested(mat, key, today_i, seasons)
    pooled = mat.mean(1)
    best = min([i for i in range(len(grid)) if pooled[i] <= pooled.min() + 1e-12], key=key)
    bp = boot_opt(L, cl, s, seasons)
    pla = plateau(L, cl, s, seasons, best)
    vs = P.pooled(per_season(L[today_i], L[best], cl, s, seasons))
    out = {"today": grid[today_i], "grid": list(grid), "pooled_loss": [round(float(x), 6) for x in pooled],
           "per_season_loss": {y: [round(float(x), 6) for x in mat[:, j]] for j, y in enumerate(seasons)},
           "nested_picks": {y: grid[i] for y, i in picks.items()}, "nested_pick": grid[picks["next"]],
           "pooled_optimum": grid[best], "boot_share_today": round(float((bp == today_i).mean()), 3),
           "plateau": [grid[i] for i in pla],
           "optimum_over_today": {"pct": None if vs["pct"] is None else round(100 * vs["pct"], 3), "z": vs["z"]},
           "edge": bool(grid[best] not in bounds and best in (0, len(grid) - 1))}
    if isinstance(grid[0], tuple):
        out["edge"] = bool(any(grid[best][d] in (min(g[d] for g in grid), max(g[d] for g in grid)) for d in (0, 1)))
    out["_boot"] = bp
    return out, picks


def pct(xs, ps=(5, 50, 95, 99)) -> dict:
    if not len(xs):
        return {"n": 0}
    a = np.asarray(xs, float)
    return {"n": int(len(a)), **{f"p{p}": round(float(np.percentile(a, p)), 2) for p in ps}}


# ---------------------------------------------------------------------------
# Clock facts: nflverse injury files (one line a player-week: the LAST modification) and kickoffs
# ---------------------------------------------------------------------------
def kickoffs() -> dict:
    """{(season, week, team): kickoff UTC}, regular season."""
    out = {}
    with open(CACHE / "games.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["game_type"] != "REG" or int(r["season"]) < 2020 or not r["gametime"]:
                continue
            k = datetime.fromisoformat(r["gameday"] + "T" + r["gametime"] + ":00").replace(tzinfo=ET).astimezone(timezone.utc)
            for t in (r["away_team"], r["home_team"]):
                out[(int(r["season"]), int(r["week"]), t)] = k
    return out


def injury_rows(season: int) -> list[dict]:
    out = []
    with open(CACHE / f"injuries_{season}.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("game_type") != "REG" or not r.get("date_modified"):
                continue
            r["t"] = datetime.fromisoformat(r["date_modified"].replace("Z", "+00:00"))
            out.append(r)
    return out


def file_refresh_fact() -> dict:
    out = {}
    for y in range(2020, P.CURRENT + 1):
        p = CACHE / f"injuries_{y}.csv.meta.json"
        if p.exists():
            out[y] = json.loads(p.read_text())
    return out


def hours(a: datetime, b: datetime) -> float:
    return (a - b).total_seconds() / 3600.0


# ---- practice day ----------------------------------------------------------
LO_GRID = list(range(9, 19))          # registered 12 .. 18, extended down to 9
HI_GRID = list(range(15, 31))         # registered 18 .. 24, extended down to 15 and past midnight to 06:00
START_HOUR = 9                        # each team-day is replayed from 09:00 ET to 08:00 ET the next day


def practice_frame() -> dict:
    """One row per team practice day (a day with a dated report line) and whole ET hour from 09:00 that day to
    08:00 the next, up to kickoff. posted: the day's report was posted at or before that hour (the truth is then
    that day; before it the day before, or no line at all on the week's first report day)."""
    ko = kickoffs()
    facts, cols = [], defaultdict(list)
    for y in FACT_SEASONS:
        days = defaultdict(list)
        for r in injury_rows(y):
            k = ko.get((y, int(r["week"]), r["team"]))
            if k is None:
                continue
            et = r["t"].astimezone(ET)
            days[(int(r["week"]), r["team"], et.date())].append(et)
        for (w, team, d), ts in days.items():
            k = ko[(y, w, team)]
            fin = M.final_report_day(k)
            ts.sort()
            t = ts[len(ts) // 2]                          # the day's posting: the median line of that day
            h = t.hour + t.minute / 60.0
            role = "final" if d == fin else "practice" if fin - timedelta(days=2) <= d < fin else "other"
            facts.append({"season": y, "weekday": d.strftime("%a"), "zone": TEAM_ZONE.get(team, "?"), "hour": h,
                          "first_hour": ts[0].hour + ts[0].minute / 60.0, "role": role, "lines": len(ts)})
            if role == "other" or y not in DATED:
                continue
            first = d == fin - timedelta(days=2)
            base = datetime(d.year, d.month, d.day, START_HOUR, tzinfo=ET)
            for j in range(24):
                H = (base.astimezone(timezone.utc) + timedelta(hours=j)).astimezone(ET)
                if H.astimezone(timezone.utc) >= k:
                    break
                cols["season"].append(y)
                cols["cl"].append(f"{y}|{w}|{team}")
                cols["h"].append(H.hour)
                cols["next_day"].append(H.date() > d)
                cols["posted"].append(H >= t)
                cols["first"].append(first)
                cols["utc_h"].append(H.astimezone(timezone.utc).hour)
                cols["west"].append(TEAM_ZONE.get(team) in ("PT", "MT"))
                cols["final"].append(role == "final")
    return {"facts": facts, **{k: np.array(v) for k, v in cols.items()}}


def practice_loss(F: dict, lo: int, hi: int, none_w: float = 0.5):
    """(loss, wrong, none) of practice_line_day's clock with window [lo, hi) ET and the lag at its midpoint (any
    lag in [lo, hi] names the same day outside the window): hours before lo name the day before, hours from hi and
    the next morning name the day. hi past 24 wraps into the next morning."""
    h, nd = F["h"], F["next_day"]
    inw = np.where(nd, h < hi - 24, (h >= lo) & (h < hi))
    names_day = nd | (h >= hi)
    nothing = F["first"] & ~F["posted"]                 # the week's first report is not out: no line to name
    wrong = ~inw & (names_day != F["posted"])
    none = inw & ~nothing
    return none_w * none + 1.0 * wrong, wrong, none


def run_practice(args):
    F = practice_frame()
    s, cl = F["season"], F["cl"]
    seasons = DATED
    grid = [(lo, hi) for lo in LO_GRID for hi in HI_GRID if hi >= lo]     # hi == lo: no window, the day turns at lo
    today = (M.REPORT_WINDOW_ET[0], M.REPORT_WINDOW_ET[1])
    lag_today = M.PRACTICE_LINE_LAG.total_seconds() / 3600
    assert today[0] <= lag_today <= today[1]
    ti = grid.index(today)
    key = lambda i: (abs(grid[i][0] - today[0]) + abs(grid[i][1] - today[1]), grid[i])     # noqa: E731
    out = {"seeds": 0, "today": {"REPORT_WINDOW_ET": list(today), "PRACTICE_LINE_LAG": lag_today},
           "frame": "nflverse injury files 2020-24 (date_modified per line; a file keeps one line a player-week, the "
                    "last modification, so a team-day's posting is read from the lines last modified that ET day: "
                    "the median line). Replayed for every team practice day (the three report days up to the final "
                    "one, model.final_report_day) and whole ET hour from 09:00 that day to 08:00 the next, up to "
                    "kickoff; truth = that day once posted, the day before until then.",
           "not_checkable": NOT_CHECKABLE,
           "team_day_hours": int(len(s)), "team_weeks": int(len(set(cl.tolist()))),
           "file_refresh_fact": file_refresh_fact()}
    res = {}
    for wname, w in (("0.5", 0.5), ("0.25", 0.25), ("1.0", 1.0)):
        L = [practice_loss(F, lo, hi, w)[0] for lo, hi in grid]
        rd, picks = readings(L, cl, s, seasons, grid, ti, key)
        bp = rd.pop("_boot")
        blo, bhi = np.array([grid[i][0] for i in bp]), np.array([grid[i][1] for i in bp])
        rd["interval"] = {"lo": [float(np.percentile(blo, 2.5)), float(np.percentile(blo, 97.5))],
                          "hi": [float(np.percentile(bhi, 2.5)), float(np.percentile(bhi, 97.5))]}
        pl = rd["plateau"]
        rd["plateau_centre"] = [float(statistics.median([p[0] for p in pl])), float(statistics.median([p[1] for p in pl]))]
        rd["plateau_n"] = len(pl)
        rd.pop("plateau")
        res[wname] = (rd, picks, L)
    rd, picks, L = res["0.5"]
    arm = np.zeros(len(s))
    wrong_a = np.zeros(len(s), bool)
    none_a = np.zeros(len(s), bool)
    for y in seasons:
        k = s == y
        lo, hi = grid[picks[y]]
        l, wr, no = practice_loss(F, lo, hi)
        arm[k], wrong_a[k], none_a[k] = l[k], wr[k], no[k]
    lt, wrong_t, none_t = practice_loss(F, *today)
    per = per_season(lt, arm, cl, s, seasons)
    build = np.isin(F["utc_h"], BUILD_UTC_HOURS)
    targ = build | F["west"]
    refresh = F["utc_h"] == REFRESH_UTC_HOUR
    per_t = per_season(lt, arm, cl, s, seasons, targ)
    rates = lambda wr, no, m: {"wrong_day": round(float(wr[m].mean()), 5), "none_named": round(float(no[m].mean()), 5),   # noqa: E731
                               "right": round(float(1 - wr[m].mean() - no[m].mean()), 5)}
    allm = np.ones(len(s), bool)
    nxt = grid[picks["next"]]
    ln, wrn, non = practice_loss(F, *nxt)
    out.update({
        "control": control("practice", lt, cl, s, seasons), "readings": rd,
        "nested_picks": {str(y): list(grid[i]) for y, i in picks.items()},
        "derived": {"REPORT_WINDOW_ET": list(nxt), "PRACTICE_LINE_LAG": (nxt[0] + nxt[1]) / 2,
                    "lag_note": "any lag in [lo, hi] names the same day outside the window; the midpoint is taken"},
        "arm_nested": brief(per), "targeted_build_hours_or_west": brief(per_t),
        "build_hours": brief(per_season(lt, arm, cl, s, seasons, build)),
        "west": brief(per_season(lt, arm, cl, s, seasons, F["west"])),
        "rates_today": {"all": rates(wrong_t, none_t, allm), "build_hours": rates(wrong_t, none_t, build),
                        "west": rates(wrong_t, none_t, F["west"]),
                        "by_season": {y: rates(wrong_t, none_t, s == y) for y in seasons}},
        "rates_nested_arm": {"all": rates(wrong_a, none_a, allm), "build_hours": rates(wrong_a, none_a, build),
                             "west": rates(wrong_a, none_a, F["west"]),
                             "by_season": {y: rates(wrong_a, none_a, s == y) for y in seasons}},
        "rates_proposed_all_seasons": {"all": rates(wrn, non, allm), "build_hours": rates(wrn, non, build),
                                       "west": rates(wrn, non, F["west"])},
        "proposed_over_today_all_seasons": brief(per_season(lt, ln, cl, s, seasons)),
        "at_file_refresh_hour": {
            "what": "the whole hour nflverse refreshes the file (07:00 UTC, 02:00-03:00 ET), the only refresh time "
                    "a scheduled build reads: the day named there by today's and by the proposed window",
            "n": int(refresh.sum()), "today": rates(wrong_t, none_t, refresh), "proposed": rates(wrn, non, refresh),
            "rows_that_differ": int((lt[refresh] != ln[refresh]).sum())},
        "weights_shown": {w: {"nested_pick": list(res[w][0]["nested_pick"]), "pooled_optimum": list(res[w][0]["pooled_optimum"]),
                              "plateau_centre": res[w][0]["plateau_centre"]} for w in res},
        "verdict": verdict("clocks_practice_day", "nested_window_day_named", per, per_t),
        "served_number": "none moves (a display line): no MAE or pick-right applies",
    })
    out["expected_realised"] = out["verdict"].get("expected_realised")
    # fact table
    fx = F["facts"]
    def tab(keyf, rows):
        d = defaultdict(list)
        for r in rows:
            d[keyf(r)].append(r["hour"])
        return {str(k): pct(v) for k, v in sorted(d.items(), key=lambda kv: str(kv[0]))}
    pr = [r for r in fx if r["role"] != "other"]
    facts = {"what": "ET hour of day at which a team's practice-day report lines were last modified (median line of "
                     "the team-day), practice and final report days", "all": pct([r["hour"] for r in pr]),
             "by_season": tab(lambda r: r["season"], pr), "by_weekday": tab(lambda r: r["weekday"], pr),
             "by_zone": tab(lambda r: r["zone"], pr), "by_role": tab(lambda r: r["role"], pr),
             "first_line_of_day": pct([r["first_hour"] for r in pr]),
             "other_days_lines": tab(lambda r: r["weekday"], [r for r in fx if r["role"] == "other"]),
             "file_refresh": file_refresh_fact(),
             "file_refresh_note": "the only stored refresh time is the cached file's Last-Modified (.meta.json); the "
                                  "ledger does not store the file's refresh time"}
    out["posting_hour_facts"] = facts
    save("clocks_practice_day", out)
    record(args, "clocks_practice_day", "nested_window_day_named",
           {k: out[k] for k in ("today", "derived", "nested_picks", "arm_nested", "targeted_build_hours_or_west",
                                "rates_today", "rates_nested_arm", "weights_shown", "verdict", "not_checkable")}
           | {"readings": {k: rd[k] for k in ("nested_pick", "pooled_optimum", "interval", "plateau_centre", "edge")}})
    record(args, "clocks_practice_day", "posting_hour_facts", facts)
    log(json.dumps(clean({k: out[k] for k in ("derived", "nested_picks", "arm_nested", "targeted_build_hours_or_west",
                                              "rates_today", "rates_nested_arm", "rates_proposed_all_seasons", "at_file_refresh_hour",
                                              "proposed_over_today_all_seasons", "weights_shown", "verdict")})))
    log(json.dumps(clean({k: rd[k] for k in ("nested_pick", "pooled_optimum", "interval", "plateau_centre", "plateau_n",
                                             "edge", "optimum_over_today", "boot_share_today")})))
    log(json.dumps(clean({k: facts[k] for k in ("all", "by_season", "by_weekday", "by_zone", "by_role", "first_line_of_day")})))


# ---- final-report lead -----------------------------------------------------
L_GRID = list(range(0, 97))           # whole hours (the registered 6 .. 72 step 3, refined to 1 everywhere, extended)
REFRESH_UTC_HOUR = 7                  # nflverse refreshes the current-week file about 07:00 UTC (model.py's note)


def final_frame() -> dict:
    """One row per team-game and whole hour of the last 96 h before kickoff on which the report's own evidence
    (returns.report_pending: a status for his team or a same-day team in the nflverse file) has not yet ruled: the
    file shows a status from its first daily refresh after the first status line of any team playing that ET day.
    out: the team's final report is out (its first dated status line) at that hour."""
    ko = kickoffs()
    cols, facts = defaultdict(list), []
    for y in DATED:
        first = {}
        for r in injury_rows(y):
            if not r.get("report_status"):
                continue
            k = (int(r["week"]), r["team"])
            if (y,) + k in ko and (k not in first or r["t"] < first[k]):
                first[k] = r["t"]
        byday = defaultdict(list)
        for (w, team), t in first.items():
            byday[(w, ko[(y, w, team)].astimezone(ET).date())].append(t)
        for (w, team), t in first.items():
            k = ko[(y, w, team)]
            ket = k.astimezone(ET)
            wd = ket.strftime("%a")
            seen = min(byday[(w, ket.date())])
            ref = seen.replace(hour=REFRESH_UTC_HOUR, minute=0, second=0, microsecond=0)
            if ref < seen:
                ref += timedelta(days=1)
            facts.append({"season": y, "weekday": wd, "lead": hours(k, t), "zone": TEAM_ZONE.get(team, "?"),
                          "on_rule_day": t.astimezone(ET).date() == M.final_report_day(k),
                          "evidence_lead": hours(k, ref)})
            for j in range(96, 0, -1):
                H = k - timedelta(hours=j)
                if H >= ref:
                    break
                cols["season"].append(y)
                cols["cl"].append(f"{y}|{w}|{team}")
                cols["before"].append(j)                 # hours before kickoff
                cols["out"].append(H >= t)
                cols["wd"].append(wd)
    return {"facts": facts, **{k: np.array(v) for k, v in cols.items()}}


def run_final(args):
    F = final_frame()
    s, cl, before, outp = F["season"], F["cl"], F["before"], F["out"]
    seasons = DATED
    today = int(RT.FINAL_REPORT_LEAD.total_seconds() // 3600)
    ti = L_GRID.index(today)
    key = lambda i: (abs(L_GRID[i] - today), L_GRID[i])     # noqa: E731
    loss = lambda L: ((before <= L) != outp).astype(float)   # noqa: E731  clock says out when now >= kickoff - L
    LL = [loss(L) for L in L_GRID]
    rd, picks = readings(LL, cl, s, seasons, L_GRID, ti, key)
    bp = rd.pop("_boot")
    bv = np.array([L_GRID[i] for i in bp])
    rd["interval"] = [float(np.percentile(bv, 2.5)), float(np.percentile(bv, 97.5))]
    rd["plateau_centre"] = float(statistics.median(rd["plateau"]))
    arm = np.zeros(len(s))
    for y in seasons:
        arm[s == y] = LL[picks[y]][s == y]
    lt = LL[ti]
    per = per_season(lt, arm, cl, s, seasons)
    cells = {"Thu": F["wd"] == "Thu", "Mon": F["wd"] == "Mon", "Sun": F["wd"] == "Sun", "Sat": F["wd"] == "Sat"}
    best = L_GRID.index(rd["pooled_optimum"])
    ct = {}
    for name, m in cells.items():
        games = len(set(cl[m].tolist()))
        if games < 30:
            ct[name] = {"team_games": games, "thin": True}
            continue
        cm = np.array([np.mean([LL[i][m & (s == y)].mean() for y in seasons if (m & (s == y)).any()]) for i in range(len(L_GRID))])
        cb = min([i for i in range(len(L_GRID)) if cm[i] <= cm.min() + 1e-12], key=key)
        pl = P.pooled(per_season(LL[best], LL[cb], cl, s, seasons, m))
        ct[name] = {"team_games": games, "team_game_hours": int(m.sum()), "optimum": L_GRID[cb],
                    "wrong_at_pooled_optimum": round(float(pl["mae_a"]), 5), "wrong_at_cell_optimum": round(float(pl["mae_b"]), 5),
                    "wrong_today": round(float(np.mean([LL[ti][m & (s == y)].mean() for y in seasons if (m & (s == y)).any()])), 5),
                    "z_over_pooled_optimum": pl["z"], "split": bool(cb != best and pl["z"] is not None and pl["z"] > 2.0)}
    targ = cells["Thu"] | cells["Mon"]
    single = {"arm_nested": brief(per, "wrong"), "targeted_thu_mon": brief(per_season(lt, arm, cl, s, seasons, targ), "wrong"),
              "nested_picks": {str(y): L_GRID[i] for y, i in picks.items()},
              "verdict": verdict("clocks_final_lead", "nested_lead_ruled", per, per_season(lt, arm, cl, s, seasons, targ))}
    # the registered cell rule: a game-day cell whose optimum differs by more than 2 SE gets its own nested L
    split = [k for k, v in ct.items() if v.get("split")]
    rest = np.ones(len(s), bool)
    for k in split:
        rest &= ~cells[k]
    cell_picks, cell_read = {}, {}
    arm = np.zeros(len(s))
    for name, m in [(k, cells[k]) for k in split] + [("rest (Sunday and others)", rest)]:
        Lc = [l[m] for l in LL]
        rdc, pk = readings(Lc, cl[m], s[m], seasons, L_GRID, ti, key)
        bpc = np.array([L_GRID[i] for i in rdc.pop("_boot")])
        cell_picks[name] = {str(y): L_GRID[i] for y, i in pk.items()}
        cell_read[name] = {"nested_pick": rdc["nested_pick"], "pooled_optimum": rdc["pooled_optimum"],
                           "interval": [float(np.percentile(bpc, 2.5)), float(np.percentile(bpc, 97.5))],
                           "plateau": rdc["plateau"], "plateau_centre": float(statistics.median(rdc["plateau"])),
                           "edge": rdc["edge"], "team_game_hours": int(m.sum())}
        for y in seasons:
            k2 = m & (s == y)
            arm[k2] = LL[pk[y]][k2]
    per = per_season(lt, arm, cl, s, seasons)
    per_t = per_season(lt, arm, cl, s, seasons, targ)
    fx = F["facts"]
    def tab(keyf, field="lead"):
        d = defaultdict(list)
        for r in fx:
            d[keyf(r)].append(r[field])
        return {str(k): pct(v, (1, 5, 50, 95, 99)) for k, v in sorted(d.items(), key=lambda kv: str(kv[0]))}
    facts = {"what": "hours from a team's first dated game-status line (its final report) to kickoff",
             "all": pct([r["lead"] for r in fx], (1, 5, 50, 95, 99)), "by_game_day": tab(lambda r: r["weekday"]),
             "by_season": tab(lambda r: r["season"]), "by_zone": tab(lambda r: r["zone"]),
             "evidence_lead_by_game_day": tab(lambda r: r["weekday"], "evidence_lead"),
             "evidence_note": "hours before kickoff at which the nflverse file (refreshed about 07:00 UTC) first "
                              "shows a status for a team playing that day: from then on the clock is not read",
             "caveat": "a file keeps each line's LAST modification, so a first status line can be later than the "
                       "report's first posting (a line amended on Saturday): leads are lower bounds"}
    rule = {"what": "share of team-games whose first dated status line was posted on model.final_report_day's ET day",
            "all": round(float(np.mean([r["on_rule_day"] for r in fx])), 4), "team_games": len(fx),
            "by_game_day": {wd: {"n": sum(1 for r in fx if r["weekday"] == wd),
                                 "share": round(float(np.mean([r["on_rule_day"] for r in fx if r["weekday"] == wd])), 4)}
                            for wd in sorted({r["weekday"] for r in fx})},
            "by_season": {y: round(float(np.mean([r["on_rule_day"] for r in fx if r["season"] == y])), 4) for y in seasons}}
    derived = L_GRID[picks["next"]]
    out = {"seeds": 0, "today": today, "team_game_hours": int(len(s)), "team_games": int(len(set(cl.tolist()))),
           "frame": "team-games 2020-24 with a dated status line; whole hours of the last 96 h before kickoff on which "
                    "the report's own evidence has not ruled; wrong = clock says out before the report, or pending "
                    "after it; equal costs",
           "not_checkable": NOT_CHECKABLE,
           "control": control("final", lt, cl, s, seasons), "readings": rd,
           "single_lead_reading": single, "nested_picks": cell_picks, "cell_readings": cell_read,
           "derived": {k: v["nested_pick"] for k, v in cell_read.items()}, "derived_single": derived,
           "arm": "the registered cell rule applied: each game-day cell that splits reads its own nested lead",
           "arm_nested": brief(per, "wrong"), "targeted_thu_mon": brief(per_t, "wrong"), "cells": ct,
           "cells_split": [k for k, v in ct.items() if v.get("split")],
           "verdict": verdict("clocks_final_lead", "nested_lead_ruled", per, per_t),
           "first_status_facts": facts, "final_report_day_rule": rule,
           "brier_leg": {"status": "NOT-RUN" if derived != today else "not owed (L derives the same)",
                         "reason": "the registered second measure replays matrix.midweek_lines hour by hour, which "
                                   "needs each hour's practice lines; nflverse's history keeps one line a player-week "
                                   "(the final one), so mid-week lines cannot be replayed",
                         "logging_needed": "keep each build's copy of the current-week injury rows (gsis, practice "
                                           "line, reason, status, file refresh time) in the ledger's signals file"},
           "sleeper_2026": {"status": "NOT-RUN", "reason": "the ledger's Sleeper status times cover only the 2026 weeks "
                            "it recorded and are stamped at build times (hours apart), not posting times; not read here"}}
    out["expected_realised"] = out["verdict"].get("expected_realised")
    save("clocks_final_lead", out)
    record(args, "clocks_final_lead", "nested_lead_ruled",
           {k: out[k] for k in ("today", "derived", "derived_single", "nested_picks", "cell_readings", "arm_nested",
                                "targeted_thu_mon", "cells", "single_lead_reading", "verdict", "brier_leg", "not_checkable")}
           | {"readings": {k: rd[k] for k in ("nested_pick", "pooled_optimum", "interval", "plateau_centre", "edge")}})
    record(args, "clocks_final_lead", "final_report_day_rule", rule)
    log(json.dumps(clean({k: out[k] for k in ("derived", "nested_picks", "cell_readings", "arm_nested", "targeted_thu_mon", "verdict")})))
    log(json.dumps(clean({k: rd[k] for k in ("nested_pick", "pooled_optimum", "interval", "plateau", "plateau_centre", "edge",
                                             "optimum_over_today", "boot_share_today")})))
    log("curve (L: pooled wrong rate):", {L_GRID[i]: rd["pooled_loss"][i] for i in range(0, 97, 6)})
    log(json.dumps(clean({k: facts[k] for k in ("all", "by_game_day", "evidence_lead_by_game_day")})))
    log(json.dumps(clean(rule)))

# ---- return horizon ---------------------------------------------------------
H_GRID = [1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16]     # registered 3 .. 14, extended both ways; 16 is the natural limit
H_FULL = 17                                         # rows rebuilt with every team game left (see run_horizon)
RET_SEASONS = tuple(range(P.FIRST_SCORED, P.CURRENT + 1))


def horizon_records(rows: list[dict]) -> dict:
    """One record per absence row of 2021-26 and team game j = 1.. left to Week 17 with a known outcome: y = back
    by game j, and for every H the chance the curve fitted with HORIZON = H on earlier seasons gives (beyond H the
    last value stands in, as the board reads it)."""
    import returns_fit as RF
    keep = RT.HORIZON
    preds = {}
    try:
        base = []
        RT.HORIZON = H_FULL
        for r in rows:
            if r["season"] not in RET_SEASONS:
                continue
            lab = RT.labels(r) if r["season"] < P.CURRENT else RT.labels(r, RF.last_week(r["season"]) + 1)
            js = [j for j in range(1, min(len(r["fweeks"]), H_FULL + 1)) if r["fweeks"][j] <= 17 and lab[j] is not None]
            base.append((r, lab, js))
        for H in H_GRID:
            RT.HORIZON = H
            cut = [{**r, "fweeks": r["fweeks"][:H + 1], "g": r["g"] if r["g"] is not None and r["g"] <= H else None}
                   for r in rows]
            models = {y: RF.season_model(cut, y) for y in RET_SEASONS}
            p = []
            for r, lab, js in base:
                c = models[r["season"]].curve(RF.row_state(r))
                p.extend(c[min(j, H)] for j in js)
            preds[H] = np.array(p)
    finally:
        RT.HORIZON = keep
    cols = defaultdict(list)
    for r, lab, js in base:
        for j in js:
            cols["season"].append(r["season"])
            cols["j"].append(j)
            cols["y"].append(lab[j])
            cols["cl"].append(f"{r['season']}|{r.get('gsis')}")
            cols["ir"].append(r["status"] == "IR")
            cols["missed0"].append(r["missed"] == 0)
    return {"preds": preds, **{k: np.array(v) for k, v in cols.items()}}


def run_horizon(args):
    path = Path(args.work or "") / "ret" / "ret_rows.json"
    if not path.exists():
        raise SystemExit("rebuild the absence rows with every game left first:\n  cd scripts && RET_CACHE=<work>/ret "
                         "python3 -c \"import returns as R; R.HORIZON=17; import returns_fit as RF; RF.all_rows(rebuild=True)\"")
    rows = json.loads(path.read_text())["rows"]
    F = horizon_records(rows)
    s, cl, y, j = F["season"], F["cl"], F["y"].astype(float), F["j"]
    seasons = RET_SEASONS
    today = RT.HORIZON
    ti = H_GRID.index(today)
    key = lambda i: (abs(H_GRID[i] - today), H_GRID[i])     # noqa: E731
    LL = [(F["preds"][H] - y) ** 2 for H in H_GRID]
    eps = 1e-4
    LG = [-(y * np.log(np.clip(F["preds"][H], eps, 1 - eps)) + (1 - y) * np.log(np.clip(1 - F["preds"][H], eps, 1 - eps)))
          for H in H_GRID]
    rd, picks = readings(LL, cl, s, seasons, H_GRID, ti, key, bounds=(16,))
    bv = np.array([H_GRID[i] for i in rd.pop("_boot")])
    rd["interval"] = [float(np.percentile(bv, 2.5)), float(np.percentile(bv, 97.5))]
    rd["plateau_centre"] = float(statistics.median(rd["plateau"]))
    arm, arm_ll = np.zeros(len(s)), np.zeros(len(s))
    for yv in seasons:
        k = s == yv
        arm[k], arm_ll[k] = LL[picks[yv]][k], LG[picks[yv]][k]
    lt = LL[ti]
    per = per_season(lt, arm, cl, s, seasons)
    targ = F["ir"]
    per_t = per_season(lt, arm, cl, s, seasons, targ)
    bands = {"1-4": j <= 4, "5-8": (j >= 5) & (j <= 8), "9+": j >= 9}
    best = H_GRID.index(rd["pooled_optimum"])
    nxt = picks["next"]
    cells = {"reserve list": F["ir"], "other statuses": ~F["ir"], "no game missed": F["missed0"], "game missed": ~F["missed0"]}
    ct = {}
    for name, m in cells.items():
        cm = np.array([np.mean([LL[i][m & (s == yv)].mean() for yv in seasons if (m & (s == yv)).any()]) for i in range(len(H_GRID))])
        cb = min([i for i in range(len(H_GRID)) if cm[i] <= cm.min() + 1e-12], key=key)
        pl = P.pooled(per_season(LL[best], LL[cb], cl, s, seasons, m))
        ct[name] = {"records": int(m.sum()), "optimum": H_GRID[cb], "z_over_pooled_optimum": pl["z"],
                    "split": bool(cb != best and pl["z"] is not None and pl["z"] > 2.0)}
    beyond = j > today
    out = {"seeds": 0, "today": today, "records": int(len(s)), "player_seasons": int(len(set(cl.tolist()))),
           "frame": "returns_fit's absence rows rebuilt with every team game left (returns.HORIZON set to 17 in the "
                    "process only), 2021-26; curves fitted on earlier seasons (returns_fit.season_model) with "
                    "HORIZON = H; one record per row and team game j >= 1 up to Week 17 with a known outcome; beyond "
                    "H the curve's last value stands in",
           "control": control("horizon", lt, cl, s, seasons), "readings": rd,
           "nested_picks": {str(k): H_GRID[i] for k, i in picks.items()}, "derived": H_GRID[nxt],
           "arm_nested": brief(per, "brier"), "arm_nested_logloss": brief(per_season(LG[ti], arm_ll, cl, s, seasons), "logloss"),
           "targeted_reserve_list": brief(per_t, "brier"),
           "by_j_band_proposed_over_today": {b: brief(per_season(lt, LL[nxt], cl, s, seasons, m), "brier") for b, m in bands.items()},
           "proposed_over_today_all_seasons": brief(per_season(lt, LL[nxt], cl, s, seasons), "brier"),
           "cells": ct, "cells_split": [k for k, v in ct.items() if v.get("split")],
           "fact_beyond_today": {
               "share_of_records_beyond_8": round(float(beyond.mean()), 4),
               "share_of_rows_with_a_game_beyond_8": round(float(len(set(zip(cl[beyond].tolist(), (j - 0)[beyond].tolist()))) and
                                                             np.mean([1.0])), 4) if False else None,
               "back_by_rate_by_j": {int(k): {"n": int((j == k).sum()), "back": round(float(y[j == k].mean()), 4),
                                              "today_says": round(float(F["preds"][today][j == k].mean()), 4),
                                              "full_curve_says": round(float(F["preds"][16][j == k].mean()), 4)}
                                     for k in sorted(set(j.tolist()))},
               "note": "the slope past game 8 is the rise of 'back' from j = 8 on; today's curve holds its game-8 value"},
           "verdict": verdict("returns_horizon", "nested_horizon_brier", per, per_t)}
    out["fact_beyond_today"].pop("share_of_rows_with_a_game_beyond_8")
    out["expected_realised"] = out["verdict"].get("expected_realised")
    out["measure_2"] = ({"status": "not owed", "reason": "H derives the same as today's"} if H_GRID[nxt] == today else
                        {"status": "NOT-RUN", "reason": "priced rest-of-season MAE and pick-right on absence-priced cards "
                         "need returns_fit.zero_ros rebuilt for every state and horizon (a board context per week); "
                         "left for the wiring task's check before any switch-on"})
    save("returns_horizon", out)
    record(args, "returns_horizon", "nested_horizon_brier",
           {k: out[k] for k in ("today", "derived", "nested_picks", "arm_nested", "arm_nested_logloss", "targeted_reserve_list",
                                "by_j_band_proposed_over_today", "cells", "verdict", "measure_2")}
           | {"readings": {k: rd[k] for k in ("nested_pick", "pooled_optimum", "interval", "plateau", "plateau_centre", "edge",
                                             "pooled_loss", "grid")}})
    log(json.dumps(clean({k: out[k] for k in ("derived", "nested_picks", "arm_nested", "arm_nested_logloss", "targeted_reserve_list",
                                              "by_j_band_proposed_over_today", "cells", "fact_beyond_today", "verdict")})))
    log(json.dumps(clean({k: rd[k] for k in ("grid", "pooled_loss", "nested_pick", "pooled_optimum", "interval", "plateau",
                                             "plateau_centre", "edge", "optimum_over_today", "boot_share_today")})))

# ---- card-range settings ----------------------------------------------------
KNOB_GRIDS = {"MIN_BUCKET": [10, 20, 30, 45, 60, 90, 120, 180, 250, 400],
              "PROJ_FLOOR": [0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0],
              "MIN_SURE_ROWS": [0, 10, 20, 30, 45, 60, 100, 200, 400],
              "MIN_SURE_SEASONS": [1, 2, 3, 4, 5],
              "SURE_SEASON_ROWS": [1, 3, 5, 8, 12, 20, 30]}
KNOB_BOUNDS = {"MIN_BUCKET": (), "PROJ_FLOOR": (), "MIN_SURE_ROWS": (0,), "MIN_SURE_SEASONS": (1, 5), "SURE_SEASON_ROWS": (1,)}
EP_GRID = [0.0, 0.3, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.99, 1.01]     # 0: every card's p50 is its row number; 1.01: none
RANGE_SEASONS = tuple(range(P.FIRST_SCORED, P.CURRENT + 1))
RANGE_FROM = 2022                     # our own walk-forward projections start in 2021: 2021 scores 0 by construction
_RG: dict = {}


def _knob_key(kn: dict) -> str:
    return "_".join(f"{k}-{kn[k]}" for k in sorted(kn)) or "today"


def range_quantiles(job) -> np.ndarray:
    """The card's five quantiles (sim._five: the range table's floor and ceiling side with the card spread, the
    simulator's median and chance of sitting) for the rows of `seasons`, with sim's fit settings set to `kn` in this
    process only. Rows of other seasons, and rows the fit gives no distribution, stay NaN."""
    kn, seasons = job
    import sim
    G = _RG
    cache = G["dir"] / f"{_knob_key(kn)}__{'-'.join(map(str, seasons))}.npy"
    if cache.exists():
        return np.load(cache)
    keep = {k: getattr(sim, k) for k in kn}
    Q = np.full((G["n"], 5), np.nan)
    try:
        for k, v in kn.items():
            setattr(sim, k, v)
        for (s, w), idx in G["by_sw"].items():
            if s not in seasons or s < RANGE_FROM:
                continue
            params = sim.fit(G["simrows"], s, w)
            params["spread"] = G["spread"]
            pe = sim.fit(G["ownrows"], s, w, ranges=True)
            rp = sim.apply_range_spread(pe, G["cand"]) if G["cand"] else pe
            for i in idx:
                q = sim._five(G["pos"][i], float(G["mean"][i]), float(G["p_play"][i]), params, rp)
                if q is not None:
                    Q[i] = q
    finally:
        for k, v in keep.items():
            setattr(sim, k, v)
    np.save(cache, Q)
    return Q


def pinball(y, q, tau):
    d = y - q
    return np.where(d >= 0, tau * d, (tau - 1) * d)


def coverage(y, Q, m) -> dict:
    if not m.any():
        return {"n": 0}
    yy, q = y[m], Q[m]
    return {"n": int(m.sum()), "inside_10_90": round(float(((yy >= q[:, 0] - 1e-9) & (yy <= q[:, 4] + 1e-9)).mean()), 4),
            "inside_25_75": round(float(((yy >= q[:, 1] - 1e-9) & (yy <= q[:, 3] + 1e-9)).mean()), 4),
            "below_p10": round(float((yy < q[:, 0] - 1e-9).mean()), 4), "above_p90": round(float((yy > q[:, 4] + 1e-9).mean()), 4),
            "pin10": round(float(pinball(yy, q[:, 0], 0.1).mean()), 4), "pin90": round(float(pinball(yy, q[:, 4], 0.9).mean()), 4),
            "width": round(float((q[:, 4] - q[:, 0]).mean()), 2)}


def run_ranges(args):
    import gzip
    from multiprocessing import Pool
    import research_ranges as RR
    import sim
    import sim_fit as SF
    work = Path(args.work) / "ranges"
    z = np.load(work / "ranges_prep.npz", allow_pickle=False)
    n = len(z["actual"])
    s, cl, y, pos = z["season"], z["cluster"], z["actual"], z["pos"]
    rows = RR.E.augmented_rows(log)
    G = _RG
    G.update(n=n, pos=pos, mean=z["mean"], p_play=z["p_play"], dir=work / "knob_cache",
             ownrows=json.loads(gzip.decompress((work / "ownrows.json.gz").read_bytes())),
             simrows=SF.attach(rows, SF.pregame_projections(rows, CACHE)["proj"], SF.reserve_status()),
             spread=sim.load_params().get("spread", {}),
             cand=json.loads(sim.RANGE_SPREAD_PATH.read_text()) if sim.range_spread_on() else None)
    G["dir"].mkdir(parents=True, exist_ok=True)
    by = defaultdict(list)
    for i in range(n):
        by[(int(s[i]), int(z["week"][i]))].append(i)
    G["by_sw"] = dict(sorted(by.items()))
    today = {k: getattr(sim, k) for k in KNOB_GRIDS}
    exp_before = z["med"] * z["p_play"]
    allS = RANGE_SEASONS
    jobs = [({}, allS)] + [({k: v}, allS) for k, g in KNOB_GRIDS.items() for v in g if v != today[k]]
    with Pool(3) as pool:
        res = pool.map(range_quantiles, jobs, chunksize=1)
    Q0 = res[0]
    scored = ~np.isnan(Q0[:, 0])                     # 2022+ rows with a distribution today; the rest score 0 for every arm
    log(f"rows {n}, scored (2022+, a distribution today) {int(scored.sum())}")
    Qof = {_knob_key(j[0]): np.where(np.isnan(q), Q0, q) for j, q in zip(jobs, res)}
    no_dist = {_knob_key(j[0]): int((np.isnan(q[:, 0]) & scored).sum()) for j, q in zip(jobs, res)}

    def loss(Q):
        return np.where(scored, pinball(y, Q[:, 0], 0.1) + pinball(y, Q[:, 4], 0.9), 0.0)
    l0 = loss(Q0)
    targ = np.isin(pos, ("RB", "K"))
    out = {"seeds": 0, "today": dict(today, EXPECTED_P=sim.EXPECTED_P), "rows": int(n), "rows_scored": int(scored.sum()),
           "frame": "research_ranges.py prep rows on this branch (every row a board would publish, 2021-26); the card's "
                    "quantiles rebuilt per week by sim._five from sim.fit on weeks before (simulator table with the "
                    "tuned spread; range table with the 0.9-a-season weights and the card spread, both as switched on "
                    "here); 2021 has no range table of our own (0 by construction)",
           "settings_in_force": {"range_spread_on": bool(G["cand"]), "sim_spread": G["spread"],
                                 "range_share": [sim.range_share(P.CURRENT - b, P.CURRENT) for b in range(4)]},
           "control": control("ranges", l0, cl, s, allS), "rows_without_distribution_under_a_setting": {k: v for k, v in no_dist.items() if v},
           "note_shared": "MIN_BUCKET, PROJ_FLOOR and MIN_SURE_* are read by both fits (the odds table too): a derived "
                          "value different from today's would also move data/sim_params.json and needs the odds check"}
    picks, const, alone = {}, {}, {}
    for k, g in KNOB_GRIDS.items():
        LL = [loss(Qof["today" if v == today[k] else _knob_key({k: v})]) for v in g]
        ti = g.index(today[k])
        key = lambda i, g=g, ti=ti: (abs(g[i] - g[ti]), g[i])     # noqa: E731
        rd, pk = readings(LL, cl, s, allS, g, ti, key, bounds=KNOB_BOUNDS[k])
        bv = np.array([g[i] for i in rd.pop("_boot")])
        rd["interval"] = [float(np.percentile(bv, 2.5)), float(np.percentile(bv, 97.5))]
        rd["plateau_centre"] = float(statistics.median(rd["plateau"]))
        picks[k] = {yv: g[i] for yv, i in pk.items()}
        arm = np.zeros(n)
        for yv in allS:
            arm[s == yv] = LL[pk[yv]][s == yv]
        per = per_season(l0, arm, cl, s, allS)
        cells = {}
        for p_ in ("QB", "RB", "WR", "TE", "K", "DEF"):
            m = pos == p_
            cm = np.array([np.mean([LL[i][m & (s == yv)].mean() for yv in allS if yv >= RANGE_FROM]) for i in range(len(g))])
            cb = min([i for i in range(len(g)) if cm[i] <= cm.min() + 1e-12], key=key)
            best = g.index(rd["pooled_optimum"])
            pl = P.pooled(per_season(LL[best], LL[cb], cl, s, allS, m))
            cells[p_] = {"n": int((m & scored).sum()), "optimum": g[cb], "z_over_pooled_optimum": pl["z"],
                         "split": bool(cb != best and pl["z"] is not None and pl["z"] > 2.0)}
        const[k] = {**rd, "cells": cells, "cells_split": [c for c, v in cells.items() if v["split"]]}
        alone[k] = {"nested_picks": picks[k], "arm": brief(per, "pinball"),
                    "targeted_rb_k": brief(per_season(l0, arm, cl, s, allS, targ), "pinball"),
                    "rule_alone": {kk: vv for kk, vv in P.verdict(per, subset(per_season(l0, arm, cl, s, allS, targ)),
                                                                 SOUND["range_knobs"]).items()
                                   if kk in ("adopt", "path", "verdict", "reasons", "season_block", "guard")}}
        log(k, "nested", picks[k], "pooled opt", rd["pooled_optimum"], "interval", rd["interval"], "plateau", rd["plateau"],
            "arm", alone[k]["arm"]["pooled"])
    # EXPECTED_P: only the p50 key moves (a card at or over it shows its row number, clipped into p25-p75)
    shown = z["med"] * z["p_play"]
    pp = np.clip(z["p_play"], 0.0, 1.0)

    def p50_loss(ep):
        p50 = np.where(pp >= ep, np.clip(shown, Q0[:, 1], Q0[:, 3]), Q0[:, 2])
        return np.where(scored, pinball(y, p50, 0.5), 0.0)
    LE = [l0 + p50_loss(e) for e in EP_GRID]
    ti = EP_GRID.index(sim.EXPECTED_P)
    keye = lambda i: (abs(EP_GRID[i] - EP_GRID[ti]), EP_GRID[i])     # noqa: E731
    rd, pk = readings(LE, cl, s, allS, EP_GRID, ti, keye, bounds=(0.0, 1.01))
    bv = np.array([EP_GRID[i] for i in rd.pop("_boot")])
    rd["interval"] = [float(np.percentile(bv, 2.5)), float(np.percentile(bv, 97.5))]
    rd["plateau_centre"] = float(statistics.median(rd["plateau"]))
    rd["rows_between_0.5_and_0.99"] = int((scored & (pp >= 0.5) & (pp < 0.99)).sum())
    picks["EXPECTED_P"] = {yv: EP_GRID[i] for yv, i in pk.items()}
    const["EXPECTED_P"] = rd
    arm_e = np.zeros(n)
    for yv in allS:
        arm_e[s == yv] = LE[pk[yv]][s == yv]
    per_e = per_season(LE[ti], arm_e, cl, s, allS)
    alone["EXPECTED_P"] = {"nested_picks": picks["EXPECTED_P"], "arm": brief(per_e, "pinball"),
                           "targeted_rb_k": brief(per_season(LE[ti], arm_e, cl, s, allS, targ), "pinball")}
    log("EXPECTED_P nested", picks["EXPECTED_P"], "pooled opt", rd["pooled_optimum"], rd["interval"], "plateau", rd["plateau"],
        alone["EXPECTED_P"]["arm"]["pooled"])
    # the joint arm: every season at its own nested combination; then the 2027 proposal on every season
    combos = {yv: {k: picks[k][yv] for k in KNOB_GRIDS if picks[k][yv] != today[k]} for yv in allS}
    prop = {k: picks[k]["next"] for k in KNOB_GRIDS if picks[k]["next"] != today[k]}
    with Pool(3) as pool:
        jr = pool.map(range_quantiles, [(combos[yv], (yv,)) for yv in allS] + [(prop, allS)], chunksize=1)
    QJ = Q0.copy()
    for yv, q in zip(allS, jr):
        k = (s == yv) & ~np.isnan(q[:, 0])
        QJ[k] = q[k]
    QP = np.where(np.isnan(jr[-1]), Q0, jr[-1])
    ep_arm = np.array([picks["EXPECTED_P"][int(v)] for v in s])
    lj = loss(QJ) + np.where(scored, pinball(y, np.where(pp >= ep_arm, np.clip(shown, QJ[:, 1], QJ[:, 3]), QJ[:, 2]), 0.5), 0.0)
    lt = LE[ti]
    per = per_season(lt, lj, cl, s, allS)
    per_t = per_season(lt, lj, cl, s, allS, targ)
    cov = {"what": "coverage and pinball by position on the scored rows (2022-26), today's settings against the 2027 "
                   "proposal applied in every season (look-ahead: a description, not the scored arm)",
           "proposal": dict(today, **prop, EXPECTED_P=picks["EXPECTED_P"]["next"]),
           "by_position": {p_: {"today": coverage(y, Q0, scored & (pos == p_)), "proposed": coverage(y, QP, scored & (pos == p_))}
                           for p_ in ("QB", "RB", "WR", "TE", "K", "DEF")},
           "all": {"today": coverage(y, Q0, scored), "proposed": coverage(y, QP, scored)},
           "by_season_today": {yv: coverage(y, Q0, scored & (s == yv)) for yv in allS if yv >= RANGE_FROM},
           "rb_k_2026_today": {p_: coverage(y, Q0, scored & (pos == p_) & (s == P.CURRENT)) for p_ in ("RB", "K")}}
    (work / "proposed_refit_coverage.json").write_text(json.dumps(clean(cov), indent=1) + "\n")
    exp_after = z["med"] * z["p_play"]
    import own_model as OM
    src = Path(OM.__file__).read_text()
    out.update({
        "constants": const, "nested_picks": picks, "joint_settings_by_season": combos,
        "derived": dict(today, **prop, EXPECTED_P=picks["EXPECTED_P"]["next"]),
        "arm_nested": brief(per, "pinball"), "targeted_rb_k": brief(per_t, "pinball"),
        "by_position": {p_: brief(per_season(lt, lj, cl, s, allS, pos == p_), "pinball")["pooled"] for p_ in ("QB", "RB", "WR", "TE", "K", "DEF")},
        "coverage_arm": {"today": coverage(y, Q0, scored), "arm": coverage(y, QJ, scored),
                         "RB": {"today": coverage(y, Q0, scored & (pos == "RB")), "arm": coverage(y, QJ, scored & (pos == "RB"))},
                         "K": {"today": coverage(y, Q0, scored & (pos == "K")), "arm": coverage(y, QJ, scored & (pos == "K"))}},
        "proposed_refit_coverage": cov, "proposed_refit_file": str(work / "proposed_refit_coverage.json"),
        "projection_check": {"max_abs_change_in_exp_pts": float(np.max(np.abs(exp_after - exp_before))),
                             "own_model_reads_a_setting": [k for k in list(KNOB_GRIDS) + ["EXPECTED_P"] if k in src],
                             "note": "exp_pts (median x chance of playing) comes from prep before any setting is set; "
                                     "own_model.py names none of the settings: MAE and pick-right unchanged by construction"},
        "verdict": verdict("range_knobs", "joint_nested_pinball", per, per_t),
        "each_setting_alone": alone,
        "shrink_n": "research_ranges.SHRINK_N 400 is read only by the factor-table candidates A-D (best_k), not by the "
                    "adopted candidate E (sim.fit on our own rows): not live, not derived",
    })
    out["expected_realised"] = out["verdict"].get("expected_realised")
    save("range_knobs", out)
    record(args, "range_knobs", "joint_nested_pinball",
           {k: out[k] for k in ("today", "derived", "nested_picks", "joint_settings_by_season", "arm_nested", "targeted_rb_k",
                                "by_position", "coverage_arm", "projection_check", "verdict")}
           | {"readings": {k: {kk: v[kk] for kk in ("nested_pick", "pooled_optimum", "interval", "plateau", "plateau_centre", "edge")}
                           for k, v in const.items()}})
    record(args, "range_knobs", "each_setting_alone", alone)
    log(json.dumps(clean({k: out[k] for k in ("derived", "joint_settings_by_season", "arm_nested", "targeted_rb_k", "by_position",
                                              "coverage_arm", "projection_check", "verdict")})))
    log(json.dumps(clean({k: {kk: v[kk] for kk in ("grid", "pooled_loss", "nested_pick", "pooled_optimum", "interval", "plateau_centre",
                                                   "edge", "optimum_over_today")} | {"split": v.get("cells_split")}
                          for k, v in const.items()})))
    log(json.dumps(clean(cov["by_position"])))

# ---- odds settings and the summary -------------------------------------------
def run_odds(args):
    reason = ("lowest priority of the project and not reached inside this task's budget. Not a quick add either: "
              "sim_fit.brier replays this league's matchups only for 2025 (selection) and 2026 (confirmation), "
              "because sim_fit.league_weeks reads those two league seasons; the registered 2021-26 walk-forward frame "
              "of weekly win odds does not exist yet and each grid value is a full Monte-Carlo replay")
    out = {"today": {"CORR_SHRINK_N": __import__("sim").CORR_SHRINK_N}, "status": "NOT-DONE", "seeds": 0, "reason": reason,
           "corr_shrink_nested_brier": {"status": "NOT-DONE", "reason": reason},
           "sim_guards_measured": {"status": "NOT-DONE", "reason": "N_SIMS, SETTLED, MAX_UNPROJECTED, FA_POOL_PER_POS: "
                                   "not measured here (same budget); no value moved"}}
    save("odds_knobs", out)
    record(args, "odds_knobs", "corr_shrink_nested_brier", out["corr_shrink_nested_brier"])
    record(args, "odds_knobs", "sim_guards_measured", out["sim_guards_measured"])
    led = {"status": "NOT-RUN", "reason": "needs a reader of the ledger's frozen cards (origin/ledger week_13..16) joined "
           "to points scored and to the range-params version in force at each build; the full check's reader lives on "
           "claude/full-check-4wk, not on this branch. The walk-forward frame answers the question it was for: with "
           "the 24 Dec spread and the 0.9-a-season weights, p10-p90 holds 81.7% at RB and 80.0% at K (2022-26), 79.5% "
           "and 79.8% in 2026"}
    old = json.loads(OUT.read_text())
    old.setdefault("range_knobs", {})["ledger_coverage_by_params_version"] = led
    OUT.write_text(json.dumps(old, indent=1) + "\n")
    record(args, "range_knobs", "ledger_coverage_by_params_version", led)


def run_summary(args):
    d = json.loads(OUT.read_text())
    pr, fl, hz, rg = d["clocks_practice_day"], d["clocks_final_lead"], d["returns_horizon"], d["range_knobs"]
    rows = []
    r = pr["readings"]
    no26 = "no 2025-26 posting times (nflverse dropped date_modified): protocol.verdict cannot adopt without 2026 rows"
    rows.append({"constant": "model.REPORT_WINDOW_ET", "today": pr["today"]["REPORT_WINDOW_ET"], "nested_pick": r["nested_pick"],
                 "pooled_optimum": r["pooled_optimum"], "interval": r["interval"], "plateau_centre": r["plateau_centre"],
                 "derived": pr["derived"]["REPORT_WINDOW_ET"], "served": False,
                 "status": "DERIVED on 2021-24 (no window: the day turns at 16:00 ET), NOT ADOPTABLE yet: " + no26 +
                           ". At the file's real refresh hour (07:00 UTC) today's and the derived window name the same "
                           "day on every row"})
    rows.append({"constant": "model.PRACTICE_LINE_LAG (hours)", "today": pr["today"]["PRACTICE_LINE_LAG"],
                 "nested_pick": pr["derived"]["PRACTICE_LINE_LAG"], "pooled_optimum": pr["derived"]["PRACTICE_LINE_LAG"],
                 "interval": [r["interval"]["lo"][0], r["interval"]["hi"][1]], "plateau_centre": pr["derived"]["PRACTICE_LINE_LAG"],
                 "derived": pr["derived"]["PRACTICE_LINE_LAG"], "served": False,
                 "status": "DERIVED = today's 16 h (follows from the window): confirmed from the posting times"})
    for cell, v in fl["cell_readings"].items():
        rows.append({"constant": f"returns.FINAL_REPORT_LEAD (hours), {cell} games", "today": fl["today"],
                     "nested_pick": v["nested_pick"], "pooled_optimum": v["pooled_optimum"], "interval": v["interval"],
                     "plateau_centre": v["plateau_centre"], "derived": v["nested_pick"], "served": True,
                     "status": "DERIVED on 2021-24 by game day (the cell rule splits), NOT ADOPTABLE yet: " + no26 +
                               "; the Brier leg on flipped player-hours is NOT-RUN (no mid-week lines in history)"})
    r = hz["readings"]
    rows.append({"constant": "returns.HORIZON", "today": hz["today"], "nested_pick": r["nested_pick"],
                 "pooled_optimum": r["pooled_optimum"], "interval": r["interval"], "plateau_centre": r["plateau_centre"],
                 "derived": hz["derived"], "served": True,
                 "status": "DERIVED = today's 8 (the 2021-26 pick and the pooled optimum): stands; the walk-forward arm "
                           "(5-6 in earlier seasons) is worse, so nothing to wire"})
    for k, v in rg["constants"].items():
        rows.append({"constant": "sim." + k, "today": v["today"], "nested_pick": v["nested_pick"],
                     "pooled_optimum": v["pooled_optimum"], "interval": v["interval"], "plateau_centre": v["plateau_centre"],
                     "derived": v["nested_pick"], "served": True, "cells_split": v.get("cells_split"),
                     "status": "DERIVED reading only: the joint walk-forward arm is NOT ADOPTED (" +
                               "; ".join(rg["verdict"]["reasons"])[:160] + "); today's stays"})
    rows.append({"constant": "sim.CORR_SHRINK_N", "today": d["odds_knobs"]["today"]["CORR_SHRINK_N"], "derived": None,
                 "served": True, "status": "NOT-DONE (odds_knobs, lowest priority)"})

    def line(b, per="arm_nested", targ=None):
        o = {"pooled": b[per]["pooled"], "seasons": {y: {"pct": v["pct"], "z": v["z"]} for y, v in b[per]["seasons"].items()},
             "verdict": b["verdict"]["verdict"], "reasons": b["verdict"]["reasons"], "guard": b["verdict"].get("guard"),
             "expected_realised": b.get("expected_realised")}
        if targ:
            o["targeted"] = b[targ]["pooled"]
        return o
    summ = {
        "constants": rows,
        "clocks_practice_day": line(pr, targ="targeted_build_hours_or_west") | {
            "rates_today": pr["rates_today"]["all"], "rates_proposed": pr["rates_proposed_all_seasons"]["all"],
            "at_file_refresh_hour_rows_that_differ": pr["at_file_refresh_hour"]["rows_that_differ"],
            "weights_shown": pr["weights_shown"], "mae_pick_right": "not applicable: a display line, no served number moves"},
        "clocks_final_lead": line(fl, targ="targeted_thu_mon") | {
            "derived": fl["derived"], "single_lead": fl["derived_single"],
            "single_lead_verdict": fl["single_lead_reading"]["verdict"]["reasons"],
            "final_report_day_rule_share": fl["final_report_day_rule"]["all"], "brier_leg": fl["brier_leg"]["status"],
            "mae_pick_right": "only through the Brier leg (NOT-RUN): no projection is refitted"},
        "returns_horizon": line(hz, targ="targeted_reserve_list") | {
            "derived": hz["derived"], "measure_2": hz["measure_2"]["status"],
            "mae_pick_right": "not owed: H derives the same, no served number moves"},
        "range_knobs": line(rg, targ="targeted_rb_k") | {
            "derived": rg["derived"], "coverage_today": rg["coverage_arm"]["today"],
            "coverage_rb_today": rg["coverage_arm"]["RB"]["today"], "coverage_k_today": rg["coverage_arm"]["K"]["today"],
            "projection_check_max_abs_change_in_exp_pts": rg["projection_check"]["max_abs_change_in_exp_pts"],
            "mae_pick_right": "unchanged by construction (max |change in exp_pts| = 0)"},
        "odds_knobs": {"status": "NOT-DONE", "reason": d["odds_knobs"]["reason"]},
        "not_run": [
            {"what": "odds_knobs / corr_shrink_nested_brier and sim_guards_measured", "status": "NOT-DONE",
             "reason": d["odds_knobs"]["reason"]},
            {"what": "range_knobs / ledger_coverage_by_params_version", "status": "NOT-RUN",
             "reason": rg["ledger_coverage_by_params_version"]["reason"]},
            {"what": "clocks_final_lead: Brier of the chance to play on flipped player-hours", "status": "NOT-RUN",
             "reason": fl["brier_leg"]["reason"], "logging_needed": fl["brier_leg"]["logging_needed"]},
            {"what": "clocks_final_lead: 2026 Sleeper status times from the ledger", "status": "NOT-RUN",
             "reason": fl["sleeper_2026"]["reason"]},
            {"what": "both clocks on 2020, 2025 and 2026", "status": "NOT CHECKABLE", "reason": pr["not_checkable"]},
            {"what": "returns_horizon measure 2 (priced ROS MAE, pick-right)", "status": "not owed",
             "reason": "H derives the same as today's"}],
        "variants_run": ["clocks_practice_day/nested_window_day_named (primary)", "clocks_practice_day/posting_hour_facts",
                         "clocks_final_lead/nested_lead_ruled (primary; single lead and game-day cells)",
                         "clocks_final_lead/final_report_day_rule", "returns_horizon/nested_horizon_brier (primary)",
                         "range_knobs/joint_nested_pinball (primary)", "range_knobs/each_setting_alone"],
        "seeds": 0,
        "controls": "today's against today's scores exactly 0 (gain 0.0, z 0.0) in every scored season, every idea",
        "nothing_live_changed": "no model module, switch or data/*params.json edited; the proposed range refit's coverage "
                                "is in the scratch folder named under range_knobs.proposed_refit_file",
    }
    save("summary", summ)
    for r_ in rows:
        log(f"{r_['constant']}: today {r_['today']} | nested {r_.get('nested_pick')} | pooled opt {r_.get('pooled_optimum')} "
            f"{r_.get('interval')} | plateau {r_.get('plateau_centre')} | {r_['status'][:110]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["practice", "final", "horizon", "ranges", "odds", "summary"])
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--work")
    args = ap.parse_args()
    {"practice": run_practice, "final": run_final, "horizon": run_horizon, "ranges": run_ranges, "odds": run_odds, "summary": run_summary}[args.cmd](args)


if __name__ == "__main__":
    main()
