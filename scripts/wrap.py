"""Weekly wrap: the gameweek just finished, from a fantasy point of view.

  1. Projected vs actual: the projections the board would have shown before
     kickoff (point-in-time), against Sleeper's actual league points.
  2. Lessons per player: why each projection missed, read from the box score
     (inactive, touchdowns, role change, game script, efficiency).
  3. Scenarios: bench/start swaps, whether another lineup flips the matchup,
     the best free agents, late swaps that came into play.
  4. Model suggestions: candidate training changes re-run walk-forward on the
     last four weeks and the season so far; the predicted improvement is the
     accuracy change they would have produced. Recommended only if they help
     in both windows.
"""
from __future__ import annotations

import json
import os
import statistics
import time
from collections import defaultdict
from pathlib import Path

import bracket as BR
import lineup as LU
import matrix as M
import own_model as OM
import stats as ST
import status as AV
from actuals import played, score, week_stats
from model import SKILL, Ctx, player_name
from sources import nflverse_team, norm_name, num

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")


# ---------------------------------------------------------------------------
# Lessons: pure functions, so they can be tested without the network
# ---------------------------------------------------------------------------
def lesson(row: dict, proj: float, actual: float, box: dict | None, team_box: dict | None,
           team_att_proj: float | None) -> dict:
    """Why a player's week went the way it did, in fantasy terms."""
    err = actual - proj
    pos = row["pos"]
    out = {"miss": round(err, 1), "reason": "close to projection", "text": "", "watch": ""}
    if not row.get("played"):
        pp = row.get("p_play", 1.0)
        out.update(reason="inactive",
                   text=f"Didn't play: {('listed ' + row['status'].lower()) if row.get('status') else 'not on the injury report'}"
                        f"{practice_words(row.get('practice'))}; {round(pp * 100)}% to play.",
                   watch="Check his practice reports midweek before trusting him again.")
        return out
    if abs(err) < 3:
        out["text"] = ""      # the row shows the projection and the miss (one fact once)
        return out
    if pos in SKILL and box:
        tds = num(box.get("receiving_tds")) + num(box.get("rushing_tds"))
        tgts, share = num(box.get("targets")), num(box.get("target_share"))
        exp_t = row.get("exp_targets")
        win_share = row.get("share")
        team_att = num(team_box.get("attempts")) if team_box else None
        if tds and abs(err) <= tds * 6 + 2 and (err > 0):
            out.update(reason="touchdowns",
                       text=f"{int(tds)} TD{'s' if tds > 1 else ''}: {int(tds) * 6} of his {actual:.1f}"
                            + (f" · {int(tgts)} targets ({exp_t:.1f} expected)" if exp_t is not None else ""),
                       watch="Don't chase it: touchdowns rarely repeat week to week unless his red-zone role grew.")
            return out
        if win_share is not None and pos in ("WR", "TE") and abs(share - win_share) >= 0.08:
            up = share > win_share
            out.update(reason="role change",
                       text=f"Target share {share:.0%} vs {win_share:.0%} last 4 healthy ({int(tgts)} targets)",
                       watch=("His role grew: if it holds another week, he moves up." if up else
                              "His role shrank: check the depth chart and who returned from injury."))
            return out
        if team_att is not None and team_att_proj and abs(team_att - team_att_proj) >= 8:
            more = team_att > team_att_proj
            out.update(reason="game script",
                       text=f"Team threw {int(team_att)} passes vs {team_att_proj:.0f} projected "
                            f"({'chasing the game' if more else 'leaning on the run'})",
                       watch="One game's script; the role is what to judge him on.")
            return out
        carries = num(box.get("carries"))
        if pos == "RB":
            touches = tgts + carries
            yds = num(box.get("receiving_yards")) + num(box.get("rushing_yards"))
            rate = f"{yds / touches:.1f} yards per touch" if touches else "no touches"
        else:
            rate = f"{num(box.get('receiving_yards')) / tgts:.1f} yards per target" if tgts else "no targets"
        # The review table has his targets and carries against expected: the words say what decided it.
        out.update(reason="efficiency",
                   text=f"Volume as expected; {'big plays' if err > 0 else 'little came of it'} ({rate})",
                   watch="Efficiency swings week to week; keep ranking him on volume.")
        return out
    if pos == "QB" and box:
        ptd, yds = num(box.get("passing_tds")), num(box.get("passing_yards"))
        rush = num(box.get("rushing_yards")) + 6 * num(box.get("rushing_tds"))
        ints = num(box.get("passing_interceptions"))
        bits = [f"{int(yds)} passing yards", f"{int(ptd)} TD{'s' if ptd != 1 else ''}"]
        if ints:
            bits.append(f"{int(ints)} INT{'s' if ints > 1 else ''}")
        if rush >= 6:
            bits.append(f"{round(num(box.get('rushing_yards')))} rushing yards"
                        + (f" and {int(num(box.get('rushing_tds')))} rushing TD" if num(box.get("rushing_tds")) else ""))
        reason = "touchdowns" if ptd >= 3 and err > 0 or ptd == 0 and err < 0 else "efficiency"
        out.update(reason=reason, text=", ".join(bits),       # the row shows the miss
                   watch="QB weeks swing on touchdowns; judge him on volume, rushing and the matchup.")
        return out
    if pos in ("K", "DEF"):
        out.update(reason="variance", text=f"{'Kickers' if pos == 'K' else 'Defenses'} swing on a few plays",
                   watch="Judge on matchup and implied points, not last week.")
        return out
    out.update(reason="variance", text="")
    return out


def pregame_projection(healthy: float | None, p_play: float | None, entry: dict | None) -> tuple:
    """(value if he plays, projection, chance of playing, source) for a player's finished week: what
    the board published before his kickoff (the prediction ledger's entry), else the point-in-time
    recomputation (the week's pre-game injury report and Sleeper's pre-kickoff line). Never what was
    learned in or after the game: a player hurt in the game keeps his projection; his points stand."""
    import ledger
    e = ledger.pregame(entry)
    if e and e.get("exp_pts") is not None:
        pp = e.get("p_play")
        h = e.get("healthy_pts")
        if h is None:
            h = e["exp_pts"] / pp if pp else healthy
        return h, e["exp_pts"], pp, "published"
    if healthy is None:
        return None, None, p_play, None
    pp = p_play if p_play is not None else 1.0
    return healthy, healthy * pp, pp, "recomputed"


def _ratio(a: float, b: float) -> float | None:
    return a / b if b else None


def review(row: dict | None, box: dict | None, prior: list[dict], snap: float | None, pos: str | None,
           projected: float | None, actual: float | None) -> list[dict]:
    """Player review (owner, Nov 2026): what we expected against what he did, by stat
    group. Expected = known before kickoff: the board's volume (expected targets and
    carries, last-4 snap share) and his own rates over this season's earlier games
    (catch rate, yards per touch, touchdowns a game). Each item: {"k", "exp", "act",
    "fmt": "n1"|"pct"|"int", "gap": "up"|"down"|None}."""
    if pos not in ("QB", "RB", "WR", "TE") or not box:
        return []
    g = [b for b in prior if b]
    tot = lambda k: sum(num(b.get(k)) for b in g)  # noqa: E731
    n = len(g)
    out = []

    def add(k, exp, act, fmt="n1", tol=None):
        if exp is None and act is None:
            return
        gap = None
        if exp is not None and act is not None:
            d = act - exp
            t = tol if tol is not None else max(1.0, 0.25 * abs(exp))
            gap = "up" if d >= t else "down" if d <= -t else None
        out.append({"k": k, "exp": None if exp is None else round(exp, 3 if fmt == "pct" else 1),
                    "act": None if act is None else round(act, 3 if fmt == "pct" else 1), "fmt": fmt, "gap": gap})

    row = row or {}
    if pos != "QB" and (snap is not None or row.get("snap4") is not None):
        add("Snaps", row.get("snap4"), snap, "pct", 0.1)
    if pos == "QB":
        add("Pass yards", _ratio(tot("passing_yards"), n), num(box.get("passing_yards")), "int", 40)
        add("Pass TDs", _ratio(tot("passing_tds"), n), num(box.get("passing_tds")), "n1", 1)
        add("INTs", _ratio(tot("passing_interceptions"), n), num(box.get("passing_interceptions")), "n1", 1)
        add("Rush yards", _ratio(tot("rushing_yards"), n), num(box.get("rushing_yards")), "int", 15)
    else:
        tg, rec, car = num(box.get("targets")), num(box.get("receptions")), num(box.get("carries"))
        catch = _ratio(tot("receptions"), tot("targets"))
        xt = row.get("exp_targets")
        add("Targets", xt, tg, "n1", max(2.0, 0.3 * (xt or 0)))
        add("Receptions", None if xt is None or catch is None else xt * catch, rec, "n1", max(2.0, 0.3 * (xt or 0)))
        if tg or (catch is not None and tot("targets") >= 5):
            add("Catch rate", catch, _ratio(rec, tg), "pct", 0.15)
        xc = row.get("om_xcar")
        if pos == "RB" or car or (xc or 0) >= 1:
            add("Carries", xc, car, "n1", max(3.0, 0.3 * (xc or 0)))
        touches = tot("targets") + tot("carries") if pos == "RB" else tot("targets")
        yds = tot("receiving_yards") + (tot("rushing_yards") if pos == "RB" else 0)
        now_t = (tg + car) if pos == "RB" else tg
        now_y = num(box.get("receiving_yards")) + (num(box.get("rushing_yards")) if pos == "RB" else 0)
        label = "Yards per touch" if pos == "RB" else "Yards per target"
        add(label, _ratio(yds, touches), _ratio(now_y, now_t), "n1", 2.0)
        tds_exp = row.get("om_td")
        if tds_exp is None and n:
            tds_exp = (tot("receiving_tds") + tot("rushing_tds")) / n
        add("TDs", tds_exp, num(box.get("receiving_tds")) + num(box.get("rushing_tds")), "n1", 1)
    if projected is not None or actual is not None:
        add("Points", projected, actual, "n1", 3)
    return out


def practice_words(practice: str | None) -> str:
    return {"dnp": " and missed practice", "limited": " and was limited in practice",
            "full": " and practised fully"}.get(AV.practice(practice), "")


def best_lineup(slots: list[str], pool: list[str], value: dict, pos: dict) -> list[str | None]:
    return LU.best_lineup(slots, pool, value, pos=pos)


def swaps(slots, starters, bench, actual, pos, names) -> list[dict]:
    """Bench players who would have scored more in a slot they were eligible for."""
    out = []
    for i, s in enumerate(starters):
        if not s:
            continue
        for b in bench:
            if LU.can_start(pos.get(b), slots[i]) and actual.get(b, 0) > actual.get(s, 0) + 0.05:
                out.append({"start": names[b], "instead_of": names.get(s) or "an empty spot", "slot": slots[i],
                            "gain": round(actual.get(b, 0) - actual.get(s, 0), 1)})
    best = {}
    for x in sorted(out, key=lambda x: -x["gain"]):
        best.setdefault(x["instead_of"], x)
    return sorted(best.values(), key=lambda x: -x["gain"])


def pct(new: float, old: float) -> float:
    return round(100 * (old - new) / old, 1) if old else 0.0


# ---------------------------------------------------------------------------
# Model experiments: predicted improvement = measured on recent past weeks
# ---------------------------------------------------------------------------
# Every candidate is scored walk-forward on exactly the same player-weeks as the
# current choice, row by row, so the comparison is paired. The standard error is
# clustered by team-game (stats.paired_diff): teammates' errors move together.
EXPERIMENTS = [
    # Control: changes nothing, so it must score exactly 0% with SE 0. If it
    # doesn't, the comparison is broken and no suggestion is trusted.
    ("control", "No change (control)", lambda: None),
    ("recency_4", "Weight this season's recent weeks more (half-life 4 weeks)",
     lambda: setattr(M, "RECENCY_HALF_LIFE", 4.0)),
    ("recency_2", "Weight this season's recent weeks much more (half-life 2 weeks)",
     lambda: setattr(M, "RECENCY_HALF_LIFE", 2.0)),
    ("current_70", "Give this season 70% of the weight (now 50%)",
     lambda: setattr(M, "SEASON_SHARE_OVERRIDE", [0.70, 0.15, 0.06, 0.04, 0.03, 0.01, 0.01])),
    ("history_more", "Give past seasons more weight (this season 35%)",
     lambda: setattr(M, "SEASON_SHARE_OVERRIDE", [0.35, 0.22, 0.15, 0.11, 0.08, 0.05, 0.04])),
]
SE_GATE = 2.0   # recommend only when better by more than this many standard errors ...
MIN_GAIN_PCT = 0.5  # ... and by enough to matter: a certain 0.1% is not worth a change
MIN_PROJ = 3.0  # same rows as matrix.evaluate(): someone projected him for 3+ points


def _reset():
    M.RECENCY_HALF_LIFE = None
    M.SEASON_SHARE_OVERRIDE = None


def windows_for(done: int) -> dict:
    return {"last 4 weeks": list(range(max(2, done - 3), done + 1)), "season so far": list(range(2, done + 1))}


def game_keys(schedule: list[dict], season: int) -> dict:
    """(week, team) -> team-game cluster key."""
    out = {}
    for g in schedule:
        if str(g.get("season")) != str(season) or g.get("game_type", "REG") != "REG":
            continue
        key = ST.game_cluster(season, int(g["week"]), g["home_team"], g["away_team"])
        out[(int(g["week"]), g["home_team"])] = out[(int(g["week"]), g["away_team"])] = key
    return out


def walk_forward(U: M.Universe, season: int, weeks: list[int], choice: dict, helped: dict,
                 configs=EXPERIMENTS) -> list[dict]:
    """One record per player-week: the healthy prediction of every design (fitted
    only on earlier weeks) and of the chosen design under each training config.
    The slow part of the wrap; everything after it is pure."""
    games = game_keys(U.schedule, season)
    train = M.training_rows(U, season, min(weeks))
    have = min(weeks)
    out = []
    for w in sorted(weeks):
        for x in range(have, w):
            train.extend(M.cached_rows(U, season, x))
        have = w
        rows = M.cached_rows(U, season, w)
        base = M.Models(train, season, helped)
        designs = list(dict.fromkeys(list(M.DESIGNS) + list(choice.values())))
        preds = [{d: base.predict(r, d)[0] for d in designs} for r in rows]
        alt = [dict() for _ in rows]
        for key, _, apply in configs:
            apply()
            try:
                m = M.Models(train, season, helped)
                for r, a in zip(rows, alt):
                    a[key] = m.predict(r, choice.get(r["pos"], "all"))[0]
            finally:
                _reset()
        for r, p, a in zip(rows, preds, alt):
            out.append({"season": season, "week": w, "sleeper_id": r.get("sleeper_id"), "name": r.get("name"),
                        "pos": r["pos"], "team": r.get("team"), "played": bool(r.get("played")),
                        "actual": r.get("actual"), "p_play": r.get("p_play", 1.0), "sleeper": r.get("sleeper"),
                        "base": M.base_value(r), "pred": p, "alt": a,
                        "cluster": games.get((w, r.get("team"))) or ST.game_cluster(season, w, r.get("team"))})
    return out


def _chosen(rec: dict, choice: dict) -> float | None:
    return rec["pred"].get(choice.get(rec["pos"], "all"))


def graded(records: list[dict]) -> list[dict]:
    """The rows every comparison is scored on (matrix.evaluate's rule): he played,
    every design and training config projected him, and someone had him at 3+."""
    out = []
    for r in records:
        if not r["played"] or r["actual"] is None:
            continue
        if any(v is None for v in r["pred"].values()) or any(v is None for v in r["alt"].values()):
            continue
        if max(list(r["pred"].values()) + [r["sleeper"] or 0, r["base"] or 0]) < MIN_PROJ:
            continue
        out.append(r)
    return out


def _stat(rows: list[dict], cur, new) -> dict:
    a = [cur(r) - r["actual"] for r in rows]
    b = [new(r) - r["actual"] for r in rows]
    d = ST.paired_diff(a, b, [r["cluster"] for r in rows])
    mae = d["loss_a"]
    return {"gain_pct": round(100 * d["mean"] / mae, 2) if mae else 0.0,
            "se_pct": round(100 * d["se"] / mae, 2) if (mae and d["se"] is not None) else None,
            "z": round(d["z"], 2) if d["z"] is not None else None,
            "gain_pts": round(d["mean"], 3), "mae_now": round(mae, 3), "mae_new": round(d["loss_b"], 3),
            "n": d["n"], "n_clusters": d["n_clusters"], "_mean": d["mean"], "_se": d["se"]}


def compare(records: list[dict], done: int, choice: dict, configs=EXPERIMENTS) -> tuple[list[dict], dict]:
    """Paired, clustered comparison of every candidate against the current
    choice, in both windows. Returns (experiments, control)."""
    rows = graded(records)
    wins = windows_for(done)
    by_win = {name: [r for r in rows if r["week"] in set(ws)] for name, ws in wins.items()}
    cands = []
    for pos in POSITIONS:
        cur = choice.get(pos, "all")
        for d in M.DESIGNS:
            if d != cur:
                cands.append({"id": f"design_{pos}_{d}", "kind": "design",
                              "change": f"{pos}: switch from '{M.design_note(cur)}' to '{M.DESIGN_NOTES[d]}'",
                              "positions": [pos], "_rows": lambda r, pos=pos: r["pos"] == pos,
                              "_new": lambda r, d=d: r["pred"][d]})
    for key, text, _ in configs:
        cands.append({"id": key, "kind": "training", "change": text, "positions": list(POSITIONS),
                      "_rows": lambda r: True, "_new": lambda r, key=key: r["alt"][key]})

    def cur_of(r):
        return _chosen(r, choice)

    out = []
    for c in cands:
        st = {}
        for name, rs in by_win.items():
            sub = [r for r in rs if c["_rows"](r)]
            if sub:
                st[name] = _stat(sub, cur_of, c["_new"])
        if len(st) != len(wins):
            continue
        out.append({**{k: v for k, v in c.items() if not k.startswith("_")}, "stats": st})
    control = next((x for x in out if x["id"] == "control"), None)
    valid = bool(control) and all(s["_mean"] == 0.0 and s["_se"] == 0.0 for s in control["stats"].values())
    for x in out:
        s, l4 = x["stats"]["season so far"], x["stats"]["last 4 weeks"]
        x["gain_pct"] = {k: v["gain_pct"] for k, v in x["stats"].items()}
        x["se_pct"] = {k: v["se_pct"] for k, v in x["stats"].items()}
        x["z"] = {k: v["z"] for k, v in x["stats"].items()}
        # Better by more than 2 SE on the season so far, by enough to matter, and not worse lately.
        x["significant"] = bool(s["z"] is not None and s["z"] > SE_GATE)
        x["recommend"] = bool(valid and x["significant"] and s["gain_pct"] >= MIN_GAIN_PCT and l4["_mean"] >= 0)
        x["score"] = s["z"] if s["z"] is not None else -99.0
        x["valid"] = valid
    for x in out:
        for v in x["stats"].values():
            v.pop("_mean"), v.pop("_se")
    ctrl = {"valid": valid, "stats": control["stats"] if control else {}}
    out = [x for x in out if x["id"] != "control"]
    out.sort(key=lambda x: -x["score"])
    return out, ctrl


def published_by_week(ledger_dir, season: int, weeks) -> dict:
    """{week: {sleeper id: ledger record}} for weeks the prediction ledger holds."""
    if not ledger_dir:
        return {}
    import ledger
    out = {}
    for w in weeks:
        pub = ledger.pregame_entries(ledger_dir, season, w)   # published before his kickoff only
        if pub:
            out[w] = pub
    return out


def season_scorecard(records: list[dict], choice: dict, ledger_dir=None) -> dict:
    """The board's chosen projections (chance of playing x value if he plays)
    graded against what happened: every player-week someone projected for 3+,
    including the ones who sat (they score 0). A player with no Sleeper id
    ("unmatched") has no known outcome, so he isn't graded rather than scored 0.
    Where the prediction ledger holds what the board published before kickoff,
    that number is graded ("published"); otherwise the point-in-time
    recomputation ("recomputed")."""
    pub = published_by_week(ledger_dir, records[0]["season"], {r["week"] for r in records}) if records else {}
    rows, source = [], {"published": 0, "recomputed": 0}
    for r in records:
        v = _chosen(r, choice)
        if v is None or max(v, r["sleeper"] or 0, r["base"] or 0) < MIN_PROJ:
            continue
        if r["actual"] is None and not r.get("sleeper_id"):
            continue
        pp = r["p_play"] if r["p_play"] is not None else 1.0
        proj, src = v * pp, "recomputed"
        e = pub.get(r["week"], {}).get(r.get("sleeper_id"))
        if e and e.get("exp_pts") is not None:
            proj, src = e["exp_pts"], "published"
            pp = e["p_play"] if e.get("p_play") is not None else pp
        source[src] += 1
        rows.append({"season": r["season"], "week": r["week"], "pos": r["pos"], "played": r["played"],
                     "p_play": pp, "projection": proj, "source": src,
                     "actual": r["actual"] if (r["played"] and r["actual"] is not None) else 0.0,
                     "cluster": r["cluster"]})
    card = ST.scorecard(rows, median_pos=tuple(M.CALIBRATE_POS) if M.CALIBRATE_OWN else ())
    card["source"] = source
    return card


def experiments(U: M.Universe, season: int, done: int, ledger_dir=None) -> tuple[list[dict], dict, dict]:
    """(experiments, control, season scorecard), walk-forward over weeks 2..done."""
    choice, helped = M.load_selection()
    records = walk_forward(U, season, windows_for(done)["season so far"], choice, helped)
    exp, control = compare(records, done, choice)
    return exp, control, season_scorecard(records, choice, ledger_dir)


# ---------------------------------------------------------------------------
# The wrap
# ---------------------------------------------------------------------------
SETTLED_DAYS = 3   # stat corrections land by about Thursday
# Bumped when the rules change what a cached wrap holds. 2 (1 Dec 2026): a player's projection is
# the one published before his kickoff (ledger) or recomputed point-in-time, never one learned after.
WRAP_VERSION = 2


def wrap_cache_fresh(mtime: float, now: float, settled_after: float | None = None, any_age: bool = False) -> bool:
    """Reuse a cached wrap: always on the fast path, for good once built after the week settled,
    otherwise for a day."""
    return any_age or (settled_after is not None and mtime >= settled_after) or now - mtime < 24 * 3600


def build(U: M.Universe, f, league_id: str, roster_id: int, sleeper_players: dict, scoring: dict,
          season: int, week: int, run_experiments: bool = True, ledger_dir=None,
          settled_after: float | None = None, any_age: bool = False, all_rosters: list | None = None,
          use_cache: bool = True) -> dict:
    """The wrap (_build: cached as before), then the season guard's notes added to its scorecard warnings
    (with_guard): after the cache is read and never into it, so a fire that came after the cache shows and a
    note is never doubled."""
    out = _build(U, f, league_id, roster_id, sleeper_players, scoring, season, week, run_experiments=run_experiments,
                 ledger_dir=ledger_dir, settled_after=settled_after, any_age=any_age, all_rosters=all_rosters,
                 use_cache=use_cache)
    return with_guard(out, season, week)


def _build(U: M.Universe, f, league_id: str, roster_id: int, sleeper_players: dict, scoring: dict,
           season: int, week: int, run_experiments: bool = True, ledger_dir=None,
           settled_after: float | None = None, any_age: bool = False, all_rosters: list | None = None,
           use_cache: bool = True) -> dict:
    """Cached a day while stat corrections can still land; a wrap built after `settled_after`
    (epoch seconds: the week's last kickoff + SETTLED_DAYS) is kept for good. any_age: the fast
    path for team-news builds keeps whatever is cached (the wrap takes ~15-25 minutes on CI).
    all_rosters: every roster id in the league: each other team's matchup, lineup and player review
    go in out["by_roster"] (read with for_roster). A cache without them gets them added without
    re-running the experiments, on the fast path too (board parity row 24, 30 Dec 2026: the other boards are
    built on a fast run after the owner's deploy, so without this their Wrap had no review); kept, so it runs
    once a cache."""
    cache = f.cache_dir / f"wrap_{season}_{week:02d}.json"
    if use_cache and cache.exists() and wrap_cache_fresh(cache.stat().st_mtime, time.time(), settled_after, any_age):
        cached = json.loads(cache.read_text())
        if not any_age and cached.get("version") != WRAP_VERSION:
            # Built by older rules: the matchup, lineups and player reviews are rebuilt; the slow
            # experiments are kept (the fast path keeps whatever is cached).
            out = _build(U, f, league_id, roster_id, sleeper_players, scoring, season, week, run_experiments=False,
                         ledger_dir=ledger_dir, all_rosters=all_rosters, use_cache=False)
            out.update({k: cached[k] for k in ("experiments", "control", "scorecard", "challengers") if k in cached})
            mtime = cache.stat().st_mtime   # keep the cache's age: it says when the week was graded
            cache.write_text(json.dumps(out))
            os.utime(cache, (mtime, mtime))
            return out
    else:
        cached = None
    if cached is not None:
        if all_rosters is None or "by_roster" in cached:
            return cached
        extra = _build(U, f, league_id, roster_id, sleeper_players, scoring, season, week, run_experiments=False,
                       ledger_dir=ledger_dir, all_rosters=all_rosters, use_cache=False)
        cached["by_roster"] = extra.get("by_roster") or {}
        mtime = cache.stat().st_mtime   # keep the cache's age: it says when the week was graded
        cache.write_text(json.dumps(cached))
        os.utime(cache, (mtime, mtime))
        return cached

    choice, helped = M.load_selection()
    models = M.Models(M.training_rows(U, season, week), U.current, helped)
    rows = M.week_rows(U, season, week)  # fresh: includes final actuals
    # What the board published before each kickoff (the prediction ledger), where it holds it.
    import ledger
    published = ledger.pregame_entries(ledger_dir, season, week)
    (f.cache_dir / f"matrix_rows_{season}_{week:02d}.json").write_text(json.dumps(rows))
    by_sid = {r["sleeper_id"]: r for r in rows if r.get("sleeper_id")}
    ctx = Ctx(U.inputs(season, week), cache=U.cache)
    stats = week_stats(f, season, week, final=False)
    actual_all = {pid: score(st, scoring) for pid, st in stats.items()}
    box = {r["player_id"]: r for r in U.raw[season]["player_weeks"] if int(r["week"]) == week}
    team_box = {r["team"]: r for r in U.raw[season]["team_weeks"] if int(r["week"]) == week}

    def proj_of(r):
        v, contrib, _ = models.predict(r, choice.get(r["pos"], "all"))
        return v, contrib

    # ---- each team's matchup (roster_id: the board's owner; all_rosters: every team, for
    # the league's own boards) ------------------------------------------------------
    mus = f.sleeper(f"/league/{league_id}/matchups/{week}")
    league_users = league_rosters = None

    def roster_part(roster_id):
        nonlocal league_users, league_rosters
        mine = next(m for m in mus if m["roster_id"] == roster_id)
        opp = BR.opponent(mus, roster_id)     # a bye (null matchup_id) has no opponent
        pts = mine.get("players_points") or {}
        slots = LU.starting_slots(U.league["roster_positions"])
        pos = {p: (sleeper_players.get(p, {}).get("position") or ("DEF" if p.isalpha() else None)) for p in mine["players"]}
        names = {p: player_name(p, sleeper_players.get(p, {})) for p in mine["players"]}
        proj = {}
        players = []
        # Player review: his earlier games this season and this week's snap shares.
        prior_box = defaultdict(list)
        for r_ in U.raw[season]["player_weeks"]:
            if int(r_["week"]) < week:
                prior_box[r_["player_id"]].append(r_)
        snap_now = {(norm_name(r_["player"]), r_["team"]): num(r_["offense_pct"])
                    for r_ in U.raw[season].get("snaps") or [] if int(r_["week"]) == week}
        for p in mine["players"]:
            r = by_sid.get(p)
            v, contrib = proj_of(r) if r else (None, [])
            healthy, value, p_play, source = pregame_projection(v, r["p_play"] if r else None, published.get(p))
            proj[p] = value or 0.0
            a = pts.get(p, actual_all.get(p, 0.0))
            team = nflverse_team(sleeper_players.get(p, {}).get("team") or (p if p.isalpha() else None))
            tp = ctx.tm.project(team, week).get("att") if team else None
            les = lesson({**(r or {"pos": pos.get(p), "played": played(stats.get(p, {}))}),
                          "played": played(stats.get(p, {})), "p_play": p_play if p_play is not None else 1.0},
                         healthy or 0.0, a, box.get(r.get("gsis")) if r else None, team_box.get(team), tp) \
                if healthy is not None else {"miss": None, "reason": "bye" if team and (team, week) not in ctx.cur.games else "no projection",
                                             "text": "Bye week." if team and (team, week) not in ctx.cur.games
                                             else "No projection: no recent games (injured or inactive).", "watch": ""}
            bx = box.get(r.get("gsis")) if r else None
            try:
                rv = review(r, bx, prior_box.get(r.get("gsis"), []) if r else [],
                            snap_now.get((norm_name(names[p]), team)) if team else None, pos.get(p),
                            round(value, 1) if value is not None else None, round(a, 1))
            except Exception:  # noqa: BLE001  (display only)
                rv = []
            players.append({"id": p, "name": names[p], "pos": pos.get(p), "started": p in (mine["starters"] or []),
                            "projected": round(value, 1) if value is not None else None,
                            "if_active": round(healthy, 1) if healthy is not None else None,
                            "p_play": p_play, "source": source,
                            "actual": round(a, 1), "lesson": les, "review": rv,
                            "top_factors": OM.rank_safe(contrib[:3])})
        started = [p for p in (mine["starters"] or []) if p and p != "0"]
        bench = [p for p in mine["players"] if p not in started]
        board_lu = [p for p in best_lineup(slots, mine["players"], proj, pos) if p]
        best_lu = [p for p in best_lineup(slots, mine["players"], pts, pos) if p]
        my_pts = round(sum(pts.get(p, 0) for p in started), 2)
        opp_pts = round(opp.get("points") or 0, 2) if opp else None
        board_pts = round(sum(pts.get(p, 0) for p in board_lu), 2)
        best_pts = round(sum(pts.get(p, 0) for p in best_lu), 2)
        lineup = {
            "started_points": my_pts, "started_projected": round(sum(proj.get(p, 0) for p in started), 1),
            "board_points": board_pts, "board_projected": round(sum(proj.get(p, 0) for p in board_lu), 1),
            "best_points": best_pts, "left_on_bench": round(best_pts - my_pts, 1),
            "board_lineup": [names[p] for p in board_lu], "best_lineup": [names[p] for p in best_lu],
            "opponent_points": opp_pts,
            "opponent": None,
            "result": None if opp_pts is None else ("won" if my_pts > opp_pts else "lost" if my_pts < opp_pts else "tied"),
        }
        if opp:
            if league_users is None:
                league_users = {u["user_id"]: u for u in f.sleeper(f"/league/{league_id}/users")}
                league_rosters = {r["roster_id"]: r for r in f.sleeper(f"/league/{league_id}/rosters")}
            o = league_users.get(league_rosters.get(opp["roster_id"], {}).get("owner_id"), {})
            lineup["opponent"] = (o.get("metadata") or {}).get("team_name") or o.get("display_name")
        scen = []
        for s in swaps(slots, [mine["starters"][i] if i < len(mine["starters"] or []) else None for i in range(len(slots))],
                       bench, pts, pos, names)[:4]:
            scen.append(f"{s['start']} instead of {s['instead_of']} ({s['slot']}): +{s['gain']}")
        if opp_pts is not None:
            if lineup["result"] == "lost" and best_pts > opp_pts:
                scen.append(f"Your best lineup ({best_pts}) would have won.")
            if lineup["result"] == "lost" and board_pts > opp_pts:
                scen.append(f"The board's lineup ({board_pts}) would have won the matchup.")
            if lineup["result"] == "won" and board_pts < opp_pts:
                scen.append(f"The board's lineup ({board_pts}) would have lost; your call won it.")
        for p in players:
            if p["started"] and p["lesson"]["reason"] == "inactive":
                scen.append(f"{p['name']} was inactive in your lineup: a later backup would have saved the week.")
        return lineup, players, scen

    lineup, players, scen = roster_part(roster_id)
    others = {}
    for rid in all_rosters or []:
        if rid != roster_id and any(m.get("roster_id") == rid for m in mus):
            others[rid] = roster_part(rid)

    # ---- the whole league: biggest misses and accuracy ---------------------------
    league_rows = []
    for r in rows:
        if not r.get("played") or r.get("actual") is None:
            continue
        v, _ = proj_of(r)
        if v is None or max(v, r.get("sleeper") or 0) < 5:
            continue
        league_rows.append((r, v))
    errs = {pos_: [(abs(v - r["actual"]), abs((r["sleeper"] if r.get("sleeper") is not None else v) - r["actual"]))
                   for r, v in league_rows if r["pos"] == pos_] for pos_ in POSITIONS}
    accuracy = {p_: {"n": len(e), "board_mae": round(statistics.mean(a for a, _ in e), 2),
                     "sleeper_mae": round(statistics.mean(b for _, b in e), 2)} for p_, e in errs.items() if e}
    misses = sorted(league_rows, key=lambda rv: -abs(rv[0]["actual"] - rv[1]))[:8]
    biggest = []
    for r, v in misses:
        team = r["team"]
        tp = ctx.tm.project(team, week).get("att")
        les = lesson(r, v, r["actual"], box.get(r.get("gsis")), team_box.get(team), tp)
        biggest.append({"name": r["name"], "pos": r["pos"], "team": team, "projected": round(v, 1),
                        "actual": r["actual"], "lesson": les})
    reasons = defaultdict(float)
    tot_err = 0.0
    for r, v in league_rows:
        e = abs(r["actual"] - v)
        tot_err += e
        if e >= 3:
            team = r["team"]
            reasons[lesson(r, v, r["actual"], box.get(r.get("gsis")), team_box.get(team),
                           ctx.tm.project(team, week).get("att"))["reason"]] += e
    share = {k: round(100 * v / tot_err, 1) for k, v in sorted(reasons.items(), key=lambda kv: -kv[1])} if tot_err else {}

    # Free agents who'd have helped: best actual scorers nobody rostered.
    owned = {p for m in mus for p in (m.get("players") or [])}
    fas = sorted([(actual_all.get(r["sleeper_id"], 0), r) for r in rows if r.get("sleeper_id") and r["sleeper_id"] not in owned
                  and r["pos"] in SKILL], key=lambda x: -x[0])[:3]
    fa_lines = []
    for a, r in fas:
        v, _ = proj_of(r)
        fa_lines.append(f"Free agent {r['name']} ({r['pos']} {r['team']}) scored {a}; we projected {v:.1f}.")
    scen += fa_lines

    # ---- suggestions -------------------------------------------------------------
    upper = []
    for reason, pct_err in share.items():
        idea = {"role change": "Model teammates returning or leaving (vacated targets) and daily depth-chart moves",
                "touchdowns": "Nothing reliable: touchdowns are mostly noise week to week",
                "inactive": "Weight late-week practice and news; already priced as chance of playing",
                "game script": "Project pass volume from live line moves closer to kickoff",
                "efficiency": "Efficiency is mostly noise; tested PFR stats add little",
                "variance": "Kicker/defense outcomes hinge on a few plays"}.get(reason, "")
        upper.append({"reason": reason, "share_of_error_pct": pct_err, "idea": idea,
                      "ceiling_pct": round(pct_err / 2, 1),
                      "note": "Ceiling if half of this error were removed; not measured."})
    exp, control, card = experiments(U, season, week, ledger_dir) if run_experiments else ([], None, None)
    champions = None
    if run_experiments:
        try:  # champion vs challengers (scripts/challengers.py): decisions are logged
            import challengers
            log_path = Path(ledger_dir) / "challenger_log.json" if ledger_dir else challengers.LOG
            champions = challengers.run(U, season, week, ledger_dir=ledger_dir, log=True, log_path=log_path)
        except Exception as e:  # noqa: BLE001  (the wrap stands without it)
            champions = {"error": f"{type(e).__name__}: {e}"}

    out = {"version": WRAP_VERSION, "season": season, "week": week, "lineup": lineup, "players": players, "scenarios": scen,
           "accuracy": accuracy, "biggest_misses": biggest, "error_by_reason_pct": share,
           "experiments": exp, "control": control, "scorecard": card, "challengers": champions, "ideas": upper}
    if all_rosters is not None:   # every other team's matchup, lineup and player review
        out["by_roster"] = {str(rid): {"lineup": lu, "players": ps, "scenarios": sc + fa_lines}
                            for rid, (lu, ps, sc) in others.items()}
    if use_cache:
        cache.write_text(json.dumps(out))
    return out


def for_roster(wrap: dict | None, roster_id: int, owner_id: int) -> dict | None:
    """One team's wrap from the league's (build with all_rosters): its own matchup, lineup, player
    review and scenarios; the league-wide parts (accuracy, misses, experiments) are shared. The
    owner's is the wrap as built, without every other team's part (board parity row 10: about 107 KB the owner's
    page never reads), his season-guard notes kept. A team missing from an older cache gets the league parts only."""
    if not wrap:
        return wrap
    out = {k: v for k, v in wrap.items() if k != "by_roster"}
    if roster_id == owner_id:
        return out
    sc = out.get("scorecard")
    if isinstance(sc, dict) and isinstance(sc.get("warnings"), list):   # the season guard tells the owner only
        out["scorecard"] = dict(sc, warnings=[w for w in sc["warnings"] if not (isinstance(w, dict) and w.get("guard"))])
    mine = (wrap.get("by_roster") or {}).get(str(roster_id))
    if mine:
        out.update(mine)
    else:
        out.update({"lineup": None, "players": [], "scenarios": []})
    return out


# ---------------------------------------------------------------------------
# The season guard's notes (owner, 25 Dec 2026, "Watch and tell"; scripts/season_guard.py)
# ---------------------------------------------------------------------------
def guard_notes(doc: dict | None, season: int, week: int | None) -> list[dict]:
    """Pure: the season guard's lines for the Wrap's Scorecard fold, [{message, revisit, guard}], as the guard
    stood after `week`. A line only on a flag, a recorded answer (off or keep) or an entry that could not be read:
    a calm watch adds nothing (the page counts every note as a warning; the private scorecard keeps the watch line),
    and nothing at all when the state file itself is missing or broken (with_guard prints a build-log note). On a
    fire the message asks 'Switch it off?' until the owner has answered. guard = the change's id, so for_roster can
    keep them on the owner's wrap only."""
    import season_guard as SG
    doc = doc if isinstance(doc, dict) else {"changes": [], "state": SG.NOT_EVALUATED}
    if doc.get("state") == SG.NOT_EVALUATED:
        return []
    out = []
    for e in doc.get("changes") or []:
        gid = str(e.get("id") or "season_guard") if isinstance(e, dict) else "season_guard"
        if isinstance(e, dict) and e.get("state") == SG.NOT_EVALUATED:
            out.append({"message": SG.wrap_line(e, season),
                        "revisit": SG._fit("Its entry could not be read; no number changes.", "No number changes."),
                        "guard": gid})
            continue
        e = SG.as_of(e, season, week)
        word = SG.answer_of(e, season)
        msg = SG.wrap_line(e, season)
        if not msg or (word is None and not SG.fired(e, season)):    # a calm watch is not a warning
            continue
        if word == "off" and SG.applied(e):
            revisit = SG._fit("The switch PR has landed; it no longer changes a number.")
        elif word == "off":
            revisit = SG._fit("Your word is in; a normal switch PR turns it off. No number changes until then.")
        elif word == "keep":
            revisit = SG._fit("Kept on your word; still watched each week.")
        else:
            # KISS (chief of staff, 25 Dec 2026): no reminder of a past season measured on another build;
            # the line says only what the owner's word does.
            revisit = SG._fit("Nothing switches by itself: your word, then a normal switch PR, turns it off.")
        out.append({"message": msg, "revisit": revisit, "guard": gid})
    return out


def with_guard(wrap: dict | None, season: int, week: int | None, doc: dict | None = None) -> dict | None:
    """The wrap with the guard's notes in scorecard['warnings'] (a fresh list; earlier guard notes replaced, so
    never doubled). No scorecard: unchanged. Soft: any failure leaves the wrap as it was, plus one plain note."""
    if not isinstance(wrap, dict) or not isinstance(wrap.get("scorecard"), dict):
        return wrap
    sc = wrap["scorecard"]
    kept = [w for w in sc.get("warnings") or [] if not (isinstance(w, dict) and w.get("guard"))]
    try:
        import season_guard as SG
        if doc is None:
            doc, warns = SG.load_merged(SG.state_path())
            for w in warns:
                print(f"season guard (build log only): {w}")
        notes = guard_notes(doc, season, week)
    except Exception as e:  # noqa: BLE001  (the wrap stands without it)
        notes = [{"message": f"Season guard not evaluated ({type(e).__name__}).", "revisit": "No number changes.",
                  "guard": "season_guard"}]
    return dict(wrap, scorecard=dict(sc, warnings=kept + notes))
