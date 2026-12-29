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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["practice", "final", "horizon", "ranges", "odds", "summary"])
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--work")
    args = ap.parse_args()
    {"practice": run_practice, "final": run_final, "horizon": run_horizon}[args.cmd](args)


if __name__ == "__main__":
    main()
