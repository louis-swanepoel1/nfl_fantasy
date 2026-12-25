#!/usr/bin/env python3
"""flags.py: the new-QB-start flag D of the RB check-downs research (reg.py holds the binding definition), built
point-in-time for every RB row of the frame and every team-week 2021-26, and saved for the measure and score steps.

  python3 scripts/dev/rbcheck/flags.py build     # -> scratch flags.npz, prints counts and the checks
  python3 scripts/dev/rbcheck/flags.py pit       # point-in-time proof: 3 team-weeks recomputed with later games removed

The expected starter is the one own_model.add_fields uses for om_newqb: the team's QB row with qb_start = 1 (highest
chance of playing) in the stored week rows (data/training/rows_<season>.json.gz, .cache/matrix_rows_2026_*.json), which
matrix.qb_factors wrote from qb_context.expected_starter (depth chart, injury report, last game's starter) when the
rows were built. Research only; cache read-only; nothing here is read by a build."""
from __future__ import annotations

import csv
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(HERE)]
import own_model as OM  # noqa: E402
import qb_context_eval as QE  # noqa: E402
import reg as R  # noqa: E402
import sources  # noqa: E402

SCRATCH = Path("/tmp/claude-0/s/411218860976/scratchpad")
MAT = SCRATCH / "splitrebuild/res/HRB/mat"
OUT = SCRATCH / "rbcheck" / "flags.npz"
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
CURRENT = 2026
SPELL_GAP = 8     # the same QB's D weeks for a team join one spell when at most 8 team games apart (bookkeeping only)
PRE = (2018, 2019)  # seasons before the stats history, read from PFR's weekly passing file for the career count


def load_hist(before: tuple | None = None):
    """own_model.History from the cached nflverse weekly stats (never downloads). before=(season, week): only games
    strictly before it (the point-in-time proof)."""
    f = QE.readonly_fetcher()
    seasons = {}
    for s in range(sources.FIRST_SEASON, CURRENT + 1):
        rows = f.player_weeks(s, CURRENT)
        if before:
            rows = [r for r in rows if (int(s), int(r["week"])) < before]
        seasons[s] = rows
    return OM.History(seasons, f.schedule_all(), OM.load_draft(f.cache_dir / "db_playerids.csv")), f


def stored_starters(f) -> dict:
    """{(team, season, week): gsis}: add_fields' `starter`, from the stored rows."""
    idm = f.id_map()
    best = {}
    for s in range(sources.FIRST_SEASON, CURRENT + 1):
        for r in QE.load_rows(s):
            if r.get("pos") != "QB" or r.get("qb_start") != 1.0:
                continue
            g = r.get("gsis") or idm.get(str(r.get("sleeper_id")))
            if not g:
                continue
            k = (r.get("team"), int(r["season"]), int(r["week"]))
            p = OM._p_roles(r)
            if k not in best or p > best[k][1]:
                best[k] = (g, p)
    return {k: v[0] for k, v in best.items()}


def pre_career(f) -> dict:
    """{gsis: games of 10+ passes in 2018-19}, from PFR's weekly passing file (attempts = bad throws / bad-throw
    share, else drops / drop share): the stats history starts in 2020, so a career count needs the years before."""
    out = defaultdict(int)
    pfr = {}
    with (f.cache_dir / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("pfr_id") not in ("", "NA", None) and r.get("gsis_id") not in ("", "NA", None):
                pfr[r["pfr_id"]] = r["gsis_id"]
    for s in PRE:
        p = f.cache_dir / f"advstats_week_pass_{s}.csv"
        if not p.exists():
            continue
        with p.open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("game_type") != "REG":
                    continue
                att = 0.0
                for a, b in (("passing_bad_throws", "passing_bad_throw_pct"), ("passing_drops", "passing_drop_pct")):
                    try:
                        if float(r[b]) > 0:
                            att = max(att, float(r[a]) / float(r[b]))
                    except (ValueError, KeyError):
                        pass
                g = pfr.get(r.get("pfr_player_id"))
                if g and att >= R.QB_ATT:
                    out[g] += 1
    return dict(out)


def team_seq(hist, team, season, week) -> list:
    """The team's played games strictly before (season, week), oldest first, as (season, week)."""
    out = []
    for s in range(sources.FIRST_SEASON, season + 1):
        out += [(s, w) for w in hist.team_games.get((team, s), []) if (s, w) < (season, week) and hist.played(team, s, w)]
    return out


def k_of(hist, qb, team, season, week):
    """(k, first counted game): his games of QB_ATT+ passes for the team among its last NEW_QB_WINDOW played games."""
    win = team_seq(hist, team, season, week)[-R.NEW_QB_WINDOW:]
    hits = [g for g in win if hist.team_qbs.get((team, g[0], g[1]), {}).get(qb, 0.0) >= R.QB_ATT]
    return len(hits), (hits[0] if hits else None)


def career_of(hist, qb, season, week, pre) -> int:
    return sum(1 for _, g in hist.before(qb, season, week) if g.get("att", 0.0) >= R.QB_ATT) + pre.get(qb, 0)


def team_weeks(hist, starters, pre) -> list[dict]:
    """One record per scheduled team-week 2021-26, chronological per team: the flag and its spell."""
    out = []
    teams = sorted({t for (t, s) in hist.team_games if s in SEASONS})
    for t in teams:
        seq = [(s, w) for s in SEASONS for w in hist.team_games.get((t, s), [])]
        open_spell = {}     # qb -> (spell id, anchor, index of its last D game)
        recs = []
        for i, (s, w) in enumerate(seq):
            qb = starters.get((t, s, w))
            rec = dict(team=t, season=s, week=w, qb=qb or "", src=bool(qb), k=-1, D=False, spell="", anchor=(0, 0),
                       career=-1, censored=False, placebo=False, idx=i)
            if qb:
                k, first = k_of(hist, qb, t, s, w)
                c = career_of(hist, qb, s, w, pre)
                d = hist.draft.get(qb)
                rec.update(k=k, D=k <= R.NEW_QB_MAX_PRIOR, career=c,
                           censored=bool(c < R.FIRST_CAREER_MAX and d and d[0] and d[0] < PRE[0]))
                if rec["D"]:
                    o = open_spell.get(qb)
                    if o and i - o[2] <= SPELL_GAP:
                        sid, anchor = o[0], o[1]
                    else:
                        anchor = first or (s, w)
                        sid = f"{t}|{qb}|{anchor[0]}|{anchor[1]}"
                    open_spell[qb] = (sid, anchor, i)
                    rec.update(spell=sid, anchor=anchor)
            recs.append(rec)
        # placebo: the team's games 5-8 counting from the spell's start 1, same season, not themselves D
        sched = {s: hist.team_games.get((t, s), []) for s in SEASONS}
        by = {(r["season"], r["week"]): r for r in recs}
        for a in {r["anchor"] for r in recs if r["D"]}:
            ws = sched.get(a[0], [])
            if a[1] not in ws:
                continue
            j = ws.index(a[1])
            for w in ws[j + 4:j + 8]:
                r = by.get((a[0], w))
                if r and not r["D"]:
                    r["placebo"] = True
        out += recs
    return out


def build():
    hist, f = load_hist()
    starters = stored_starters(f)
    pre = pre_career(f)
    tw = team_weeks(hist, starters, pre)
    by = {(r["team"], r["season"], r["week"]): r for r in tw}
    z = np.load(MAT / "mat_RB.npz", allow_pickle=True)
    season, week, pid, team = z["season"], z["week"], z["pid"], z["team"]
    leg = list(z["legacy"])
    newqb = z["L"][:, leg.index("om_newqb")]
    n = len(pid)
    key = np.array([f"{s}|{w}|{p}" for s, w, p in zip(season, week, pid)])
    col = {c: [] for c in ("D", "k", "qb", "spell", "career", "censored", "placebo", "src", "nq6")}
    for i in range(n):
        r = by.get((str(team[i]), int(season[i]), int(week[i])))
        if r is None:
            r = dict(D=False, k=-1, qb="", spell="", career=-1, censored=False, placebo=False, src=False)
        for c in col:
            if c == "nq6":   # own_model's om_newqb recomputed from the stored starter: the check of the starter source
                col[c].append(hist.new_qb(r["qb"] or None, str(team[i]), int(season[i]), int(week[i])) if r["src"] else np.nan)
            else:
                col[c].append(r[c])
    D = np.array(col["D"], bool)
    k = np.array(col["k"], int)
    career = np.array(col["career"], int)
    cens = np.array(col["censored"], bool)
    first = D & (career >= 0) & (career < R.FIRST_CAREER_MAX) & ~cens
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        OUT, key=key, D=D, k=k, start_no=np.where(D, k + 1, 0), qb=np.array(col["qb"]), spell=np.array(col["spell"]),
        career=career, censored=cens, first_career=first, placebo=np.array(col["placebo"], bool),
        src=np.array(col["src"], bool), nq6=np.array(col["nq6"], float), om_newqb=newqb,
        tw_team=np.array([r["team"] for r in tw]), tw_season=np.array([r["season"] for r in tw]),
        tw_week=np.array([r["week"] for r in tw]), tw_qb=np.array([r["qb"] for r in tw]),
        tw_D=np.array([r["D"] for r in tw]), tw_k=np.array([r["k"] for r in tw]),
        tw_spell=np.array([r["spell"] for r in tw]), tw_anchor_s=np.array([r["anchor"][0] for r in tw]),
        tw_anchor_w=np.array([r["anchor"][1] for r in tw]), tw_career=np.array([r["career"] for r in tw]),
        tw_censored=np.array([r["censored"] for r in tw]), tw_placebo=np.array([r["placebo"] for r in tw]),
        consts=json.dumps(dict(NEW_QB_MAX_PRIOR=R.NEW_QB_MAX_PRIOR, NEW_QB_WINDOW=R.NEW_QB_WINDOW, QB_ATT=R.QB_ATT,
                               FIRST_CAREER_MAX=R.FIRST_CAREER_MAX)))
    tgt = np.isin(season, SEASONS)
    src = np.array(col["src"], bool)
    nq6 = np.array(col["nq6"], float)
    print(f"RB rows {n}, in 2021-26 {int(tgt.sum())}; with a stored expected starter {int((tgt & src).sum())} "
          f"({100 * (tgt & src).sum() / tgt.sum():.2f}%)")
    m = tgt & src & ~np.isnan(newqb)
    print(f"starter-source check: om_newqb recomputed from the stored starter equals the stored column on "
          f"{int((nq6[m] == newqb[m]).sum())} of {int(m.sum())} rows ({100 * (nq6[m] == newqb[m]).mean():.2f}%)")
    s1 = tgt & D & (k == 0)
    print(f"start-1 rows (k = 0): {int(s1.sum())}; of them om_newqb = 1: {int((newqb[s1] == 1).sum())}; "
          f"om_newqb = 1 rows: {int((tgt & (newqb == 1)).sum())}, of them start-1: {int((s1 & (newqb == 1)).sum())}, "
          f"D: {int((tgt & D & (newqb == 1)).sum())}")
    print("season  rows  D rows  start1 2 3 4   spells  first-career rows  censored rows  placebo rows")
    for s in SEASONS:
        q = season == s
        print(s, int(q.sum()), int((q & D).sum()), [int((q & D & (k == j)).sum()) for j in range(4)],
              len(set(np.array(col["spell"])[q & D])), int((q & first).sum()), int((q & D & cens).sum()),
              int((q & np.array(col["placebo"], bool)).sum()))
    print("saved", OUT)


def pit():
    """Point-in-time proof: D, k and the career count of 3 sample team-weeks recomputed on a History built from
    games strictly before the week (every later stat line removed) must equal the saved flags."""
    z = np.load(OUT, allow_pickle=True)
    idx = np.where(z["tw_D"] & (z["tw_k"] > 0))[0]
    f0 = QE.readonly_fetcher()
    pre = pre_career(f0)
    ok = True
    for i in (idx[len(idx) // 7], idx[len(idx) // 2], idx[-len(idx) // 9]):
        t, s, w, qb = str(z["tw_team"][i]), int(z["tw_season"][i]), int(z["tw_week"][i]), str(z["tw_qb"][i])
        h, _ = load_hist(before=(s, w))
        k, _ = k_of(h, qb, t, s, w)
        c = career_of(h, qb, s, w, pre)
        same = (k == int(z["tw_k"][i])) and (c == int(z["tw_career"][i])) and ((k <= R.NEW_QB_MAX_PRIOR) == bool(z["tw_D"][i]))
        ok &= same
        print(f"{t} {s} week {w} QB {qb}: saved k {int(z['tw_k'][i])} career {int(z['tw_career'][i])} D {bool(z['tw_D'][i])}; "
              f"later games removed k {k} career {c} D {k <= R.NEW_QB_MAX_PRIOR}: {'identical' if same else 'DIFFERENT'}")
    print("point-in-time:", "identical on all 3" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    {"build": build, "pit": pit}[sys.argv[1] if len(sys.argv) > 1 else "build"]()
