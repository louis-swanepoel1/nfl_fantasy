"""research_odds_cover.py: does covering a sitting starter with his best bench player (sim.attach_covers)
keep the matchup odds calibrated? Offline, read-only on the main checkout's .cache (no network, no writes).

    python scripts/research_odds_cover.py [--cache DIR] [--n 4000] [--out FILE.json] [--no-ko]
    python scripts/research_odds_cover.py fa-share [--cache DIR]

Every league matchup of 2023-2026 (weeks 2-14; 2026 to the last week with point-in-time board
projections, .cache/sim_proj.json). Each player: the board's walk-forward value if he plays and his
injury-report chance (sim_fit rows), distributions sim.fit on earlier weeks only. Outcomes: the
teams' points rescored with today's settings (sim_fit.team_points).

Two kinds of lineup, each before and after:
- final: the starters Sleeper kept (after the managers' swaps): before = today's matchup path
  (lineup_dnp_factor), after = attach_covers from the rest of the roster.
- pre-news: each roster's best lineup on its raw expected points (league_sim.best_lineup's rule, the
  lineup a manager sets before the news): before = no cover with the factor (today's matchup path
  for a set lineup), before_raw = no cover on the raw chance (today's league-odds path), after = cover.
Scores: Brier and log loss of head-to-head, Brier of beating the median (both teams), paired
differences with SEs clustered by matchup, and the subset with a starter in doubt (chance < 95%).

Phase 2 (the last-resort free-agent cover): "after2" adds sim.attach_covers' free agents, at
sim.FA_COVER_SHARE ("after2") and at the bench's share ("after2s"). Point in time: each week's
pool is the valued players (sim_fit rows) on no roster at the week's first kickoff (the final
rosters with that week's adds and drops after the first kickoff undone, from Sleeper's
transactions); the pre-news lineups are picked from those rosters too. Kickoffs from games.csv
(--no-ko leaves them out, as phase 1 did): a free agent covers only from a game kicking off no
earlier than the starter's, unless the starter is ruled out (chance 0).
fa-share: the evidence for FA_COVER_SHARE (natural starters who sat with no eligible roster player:
left in, replaced from the roster, or by a player added that week)."""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lineup as LU  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402
import status as AV  # noqa: E402

LEAGUES = {**SF.LEAGUES, 2026: None}


LEFT_IN_KEYS = ("left", "fa", "roster", "empty")


def load(cache: Path, proj_dir: Path | None = None, fit: str = "pregame", base: Path | None = None) -> dict:
    """proj_dir: the folder of sim_fit's pre-kickoff projections (sim_proj_pregame.json); without it the old
    leaked .cache/sim_proj.json, a benchmark only (a sitter's projection there is about 0).
    fit "leaked": lineups and outcomes on the pre-kickoff rows, distributions fitted as the old live file was
    (leaked projection, reserve lists counted as unlisted sitters): the honest 'before' of the Dec 2026 refit."""
    root = cache.parent
    leaked = json.loads((cache / "sim_proj.json").read_text())
    proj = json.loads((proj_dir / SF.PREGAME_FILE).read_text())["proj"] if proj_dir else leaked
    raw = []
    for y in range(2020, 2026):
        raw.extend(json.loads(gzip.decompress((root / "data" / "training" / f"rows_{y}.json.gz").read_bytes())))
    w = 2
    while (cache / f"matrix_rows_2026_{w:02d}.json").exists():
        raw.extend(json.loads((cache / f"matrix_rows_2026_{w:02d}.json").read_text()))
        w += 1
    rows = SF.attach(raw, proj, SF.reserve_status(cache), leaked_ok=True) if proj_dir else SF.attach(raw, proj, leaked_ok=True)
    fit_rows = SF.attach(raw, leaked, leaked_ok=True) if (proj_dir and fit == "leaked") else rows
    opp, ko = {}, {}
    et = ZoneInfo("America/New_York")
    with (cache / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] == "REG":
                s, wk = int(g["season"]), int(g["week"])
                opp[(s, wk, g["home_team"])] = g["away_team"]
                opp[(s, wk, g["away_team"])] = g["home_team"]
                if s >= 2023 and g.get("gametime"):
                    t = datetime.fromisoformat(f"{g['gameday']}T{g['gametime']}").replace(tzinfo=et).astimezone(timezone.utc)
                    ko[(s, wk, g["home_team"])] = ko[(s, wk, g["away_team"])] = t
    return {"rows": rows, "fit_rows": fit_rows, "have": {(r["season"], r["week"]) for r in rows}, "opp": opp, "ko": ko,
            "base": json.loads((base or root / "data" / "sim_params.json").read_text()),
            "cfg": json.loads((root / "config.json").read_text()),
            "players": json.loads((cache / "sleeper_players.json").read_text())}


def weeks(cache: Path, D: dict):
    """Each league week: (season, week, league, games, transactions (complete), first kickoff)."""
    for season in (2023, 2024, 2025, 2026):
        lid = LEAGUES[season] or D["cfg"]["league_id"]
        league = json.loads((cache / f"sim_league_{lid}.json").read_text())
        for wk in range(2, 15):
            if (season, wk) not in D["have"]:
                continue
            f = (cache / f"sleeper_league_{lid}_matchups_{wk}.json") if season == 2026 else (cache / f"sim_matchups_{season}_{wk}.json")
            tf = (cache / f"sleeper_league_{lid}_transactions_{wk}.json") if season == 2026 else (cache / f"sim_tx_{season}_{wk}.json")
            if not f.exists():
                continue
            tx = [t for t in (json.loads(tf.read_text()) if tf.exists() else []) if t.get("status") == "complete"]
            kos = [v for (s_, w_, _), v in D["ko"].items() if s_ == season and w_ == wk]
            yield season, wk, league, json.loads(f.read_text()), tx, (min(kos) if kos else None)


def pre_roster(m: dict, tx: list, first) -> tuple[set, set]:
    """(the roster at the week's first kickoff, the players added to it after that kickoff)."""
    rid = m["roster_id"]
    final = {x for x in (m.get("players") or []) if x}
    cut = first.timestamp() * 1000 if first else float("inf")
    late = [t for t in tx if (t.get("status_updated") or 0) >= cut]
    adds = {p for t in late for p, r in (t.get("adds") or {}).items() if r == rid}
    drops = {p for t in late for p, r in (t.get("drops") or {}).items() if r == rid}
    return (final - adds) | drops, adds


def fa_share_evidence(cache: Path) -> dict:
    """Last week's starters who are still on the roster at this week's first kickoff, whose NFL team
    plays this week, and who then sat (no row with a game played, and no points on Sleeper): what
    was in their slot in this week's final lineup (the same slot index, as Sleeper keeps them):
    left in (0 points), a player from the roster, or a player added after the first kickoff (a
    free agent), split by whether the roster had a player eligible for the slot who played."""
    D = load(cache)
    rows, sps, opp = D["rows"], D["players"], D["opp"]
    played_rows = {(r["season"], r["week"], r["sleeper_id"]): r for r in rows}
    team_of = {}
    for r in rows:
        team_of[(r["season"], r["week"], r["sleeper_id"])] = r["team"]
    cnt = defaultdict(int)
    prev_games = {}
    for season, wk, league, games, tx, first in weeks_all(cache, D):
        slots = LU.starting_slots(league["roster_positions"])
        last = prev_games.get((season, wk - 1))
        prev_games[(season, wk)] = {m["roster_id"]: m for m in games}
        if not tx or not last or wk < 3:
            continue
        for m in games:
            lm = last.get(m["roster_id"])
            if not lm or len(lm.get("starters") or []) != len(slots) or len(m.get("starters") or []) != len(slots):
                continue
            pre, adds = pre_roster(m, tx, first)
            pts = m.get("players_points") or {}

            def played(p):
                r = played_rows.get((season, wk, p))
                return bool(r["played"]) if r else bool(pts.get(p))

            def pos(p):
                return (sps.get(p) or {}).get("position") or ("DEF" if p.isalpha() else None)

            def team(p):
                t = team_of.get((season, wk - 1, p)) or team_of.get((season, wk, p))
                return t or (sim.nflverse_team(p) if p.isalpha() else None)

            fs, ls = m["starters"], lm["starters"]
            for j, pid in enumerate(ls):
                if not pid or pid == "0" or pid not in pre or played(pid):
                    continue
                t = team(pid)
                if not t or (season, wk, t) not in opp:
                    continue                     # on bye (or unknown): not a sit
                others = pre - {x for x in ls if x}
                kind = "bench" if any(played(b) and LU.can_start(pos(b), slots[j]) for b in others) else "none"
                who = fs[j]
                src = "left" if pid in fs else "fa" if who in adds else "roster" if who in pre else "empty"
                pg = "QB/K/DEF" if pos(pid) in ("QB", "K", "DEF") else "RB/WR/TE"
                for key in (kind, f"{kind} {pg}", f"{kind} {season}"):
                    cnt[(key, src)] += 1
    out = {}
    for key in sorted({k for k, _ in cnt}):
        c = {src: cnt[(key, src)] for src in LEFT_IN_KEYS}
        n = sum(c.values())
        sh = c["fa"] / n if n else None
        cov = (c["fa"] + c["roster"]) / n if n else None
        out[key] = {**c, "n": n, "fa_share": sh and round(sh, 3),
                    "se": round(math.sqrt(sh * (1 - sh) / n), 3) if n > 1 else None,
                    "replaced_share": cov and round(cov, 3)}
    return out


def weeks_all(cache: Path, D: dict):
    """weeks(), from Week 1 (the evidence needs the week before)."""
    for season in (2023, 2024, 2025, 2026):
        lid = LEAGUES[season] or D["cfg"]["league_id"]
        league = json.loads((cache / f"sim_league_{lid}.json").read_text())
        for wk in range(1, 15):
            f = (cache / f"sleeper_league_{lid}_matchups_{wk}.json") if season == 2026 else (cache / f"sim_matchups_{season}_{wk}.json")
            tf = (cache / f"sleeper_league_{lid}_transactions_{wk}.json") if season == 2026 else (cache / f"sim_tx_{season}_{wk}.json")
            if not f.exists():
                continue
            tx = [t for t in (json.loads(tf.read_text()) if tf.exists() else []) if t.get("status") == "complete"]
            kos = [v for (s_, w_, _), v in D["ko"].items() if s_ == season and w_ == wk]
            yield season, wk, league, json.loads(f.read_text()), tx, (min(kos) if kos else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="calibrate", choices=["calibrate", "fa-share"])
    ap.add_argument("--cache", default=str(HERE.parent / ".cache"), help="a checkout's .cache (its parent holds data/)")
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--out")
    ap.add_argument("--no-ko", action="store_true", help="leave kickoffs out (phase 1's run)")
    ap.add_argument("--proj", help="folder of sim_fit's sim_proj_pregame.json (pre-kickoff rows, reserve lists out)")
    ap.add_argument("--fit", default="pregame", choices=["pregame", "leaked"], help="rows the distributions are fitted on")
    ap.add_argument("--base", help="the params file whose spread, correlations and factor are used")
    args = ap.parse_args()
    cache = Path(args.cache)
    if args.cmd == "fa-share":
        print(json.dumps(fa_share_evidence(cache), indent=1))
        return
    D = load(cache, Path(args.proj) if args.proj else None, args.fit, Path(args.base) if args.base else None)
    rows, opp, base = D["rows"], D["opp"], D["base"]
    acc = defaultdict(lambda: defaultdict(list))   # variant -> metric -> per-matchup values
    meta = []
    for season, wk, league, games, tx, first in weeks(cache, D):
        slots = LU.starting_slots(league["roster_positions"])
        settings = league.get("settings") or {}
        params = sim.fit(D["fit_rows"], season, wk)
        params.update(spread=base.get("spread", {}), corr=base.get("corr", {}),
                      lineup_dnp_factor=base.get("lineup_dnp_factor", 1.0))
        p_same = dict(params, fa_cover_share=max(0.0, 1.0 - params["lineup_dnp_factor"]))
        by_id = {r["sleeper_id"]: r for r in rows if r["season"] == season and r["week"] == wk}

        def inp(pid):
            r = by_id.get(pid)
            if r:
                return {"id": pid, "pos": r["pos"], "team": r["team"], "opp": opp.get((season, wk, r["team"])),
                        "proj": r["proj"], "p_play": r["p_play"],
                        "ko": None if args.no_ko else D["ko"].get((season, wk, r["team"]))}
            return None

        teams, on_rosters = {}, set()
        for m in games:
            starters = m.get("starters") or []
            pts = SF.team_points(m, by_id)
            roster = [x for x in (m.get("players") or []) if x]
            pre_r, _ = pre_roster(m, tx, first)
            on_rosters |= pre_r
            fin = []
            for i, pid in enumerate(starters):
                x = inp(pid) if pid and pid != "0" else None
                if x:
                    x["slot"] = slots[i] if len(starters) == len(slots) else None
                    fin.append(x)
            bench_f = [x for x in (inp(p) for p in roster if p not in starters) if x and AV.sub_sound(None, x["p_play"])]
            # Pre-news: the best lineup on raw expected points (league_sim.best_lineup's rule), from the
            # roster at the week's first kickoff.
            cand = [x for x in (inp(p) for p in pre_r) if x]
            means = [sim._expected(dict(x), params) for x in cand]
            picks = LU.pick(slots, [x["pos"] for x in cand], means)
            pre = []
            for j in LU.fill_order(slots):
                if picks[j] >= 0 and means[picks[j]] > 0:
                    pre.append(dict(cand[picks[j]], slot=slots[j]))
            on = {x["id"] for x in pre}
            bench_p = [x for x in cand if x["id"] not in on and AV.sub_sound(None, x["p_play"])]
            teams[m["roster_id"]] = {"m": m, "pts": pts, "fin": fin, "bench_f": bench_f, "pre": pre, "bench_p": bench_p}
        if not teams:
            continue
        # The week's free agents: valued players on no roster at the first kickoff (sim.top_free_agents).
        fas = sim.top_free_agents([x for x in (inp(p) for p in by_id if p not in on_rosters) if x], params)

        def variant(kind, cover, raw_pp=False, fa=False, prm=None):
            out = {}
            for rid, t in teams.items():
                lu = [dict(x) for x in t[kind]]
                if cover:
                    sim.attach_covers(lu, [dict(b) for b in t["bench_f" if kind == "fin" else "bench_p"]],
                                      prm or params, settings, [dict(f) for f in fas] if fa else None)
                elif raw_pp:
                    for x in lu:
                        x["cover"] = True        # raw chance, no cover (the league-odds path)
                out[rid] = lu
            return out

        variants = {"final_before": variant("fin", False), "final_after": variant("fin", True),
                    "final_after2": variant("fin", True, fa=True), "final_after2s": variant("fin", True, fa=True, prm=p_same),
                    "pre_before": variant("pre", False), "pre_before_raw": variant("pre", False, raw_pp=True),
                    "pre_after": variant("pre", True), "pre_after2": variant("pre", True, fa=True),
                    "pre_after2s": variant("pre", True, fa=True, prm=p_same)}
        prm_of = {"final_after2s": p_same, "pre_after2s": p_same}
        med = statistics.median(t["pts"] for t in teams.values())
        by_match = defaultdict(list)
        for rid, t in teams.items():
            if t["m"].get("matchup_id"):
                by_match[t["m"]["matchup_id"]].append(rid)
        for mid, rids in sorted(by_match.items()):
            if len(rids) != 2:
                continue
            a, b = rids
            ya = 1.0 if teams[a]["pts"] > teams[b]["pts"] else 0.0 if teams[a]["pts"] < teams[b]["pts"] else 0.5
            doubt_f = any(x["p_play"] < AV.IN_DOUBT_P for r in (a, b) for x in teams[r]["fin"])
            doubt_p = any(x["p_play"] < AV.IN_DOUBT_P for r in (a, b) for x in teams[r]["pre"])
            fa_used = {name: sum(1 for r in (a, b) for x in lus[r] if x.get("sub_fa"))
                       for name, lus in variants.items()}
            meta.append({"season": season, "week": wk, "doubt_final": doubt_f, "doubt_pre": doubt_p, "fa": fa_used})
            for name, lus in variants.items():
                res = sim.simulate_matchup(lus[a], lus[b], list(lus.values()), n=args.n, seed=7,
                                           params=prm_of.get(name, params))
                p = res["win_prob"]
                pc = min(max(p, 1e-3), 1 - 1e-3)
                acc[name]["brier"].append((p - ya) ** 2)
                acc[name]["logloss"].append(-(ya * math.log(pc) + (1 - ya) * math.log(1 - pc)))
                mb = 0.0
                for key, r in (("beat_median_prob", a), ("their_beat_median_prob", b)):
                    mb += (res[key] - (1.0 if teams[r]["pts"] > med else 0.0)) ** 2
                acc[name]["median_brier"].append(mb / 2)
                acc[name]["bias"].append(((res["my_mean"] - teams[a]["pts"]) + (res["their_mean"] - teams[b]["pts"])) / 2)
        print(f"{season} W{wk}: {len(meta)} matchups", flush=True)
    out = summarise(acc, meta)
    print(json.dumps(out, indent=1))
    if args.out:
        Path(args.out).write_text(json.dumps({"summary": out, "per_matchup": {k: dict(v) for k, v in acc.items()},
                                              "meta": meta}))


def _diff(a, b, idx):
    d = [a[i] - b[i] for i in idx]
    if len(d) < 2:
        return None
    mu = sum(d) / len(d)
    se = statistics.stdev(d) / math.sqrt(len(d))
    return {"diff": round(mu, 5), "se": round(se, 5), "z": round(mu / se, 2) if se else None}


def summarise(acc, meta):
    n = len(meta)
    out = {"matchups": n, "with_doubt_final": sum(m["doubt_final"] for m in meta),
           "with_doubt_pre": sum(m["doubt_pre"] for m in meta)}
    subsets = {"all": list(range(n)), "doubt_final": [i for i, m in enumerate(meta) if m["doubt_final"]],
               "doubt_pre": [i for i, m in enumerate(meta) if m["doubt_pre"]],
               "2026": [i for i, m in enumerate(meta) if m["season"] == 2026]}
    for name, v in acc.items():
        out[name] = {k: round(sum(x) / n, 4) for k, x in v.items()}
    out["free_agent_covers_per_matchup"] = {k: round(sum(m["fa"][k] for m in meta) / n, 3) for k in meta[0]["fa"]} if meta else {}
    for after, befores in (("final_after", ["final_before"]), ("pre_after", ["pre_before", "pre_before_raw"]),
                           ("final_after2", ["final_before", "final_after"]),
                           ("final_after2s", ["final_before", "final_after"]),
                           ("pre_after2", ["pre_before", "pre_before_raw", "pre_after"]),
                           ("pre_after2s", ["pre_before", "pre_before_raw", "pre_after"])):
        for before in befores:
            sub = "doubt_final" if after.startswith("final") else "doubt_pre"
            for sname in ("all", sub, "2026"):
                idx = subsets[sname]
                out[f"{after} - {before} [{sname}, n={len(idx)}]"] = {
                    k: _diff(acc[after][k], acc[before][k], idx) for k in ("brier", "logloss", "median_brier", "bias")}
    return out


if __name__ == "__main__":
    main()
