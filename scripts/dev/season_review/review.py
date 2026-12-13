"""2026 season review of what the site published (the prediction ledger), sliced for next season's work.

Analysis only. Reads the ledger (git ref, default origin/ledger) and grades only the entries frozen
before each kickoff, never a re-run. Actual points: league scoring on Sleeper's weekly stat lines (the
cache, via actuals.week_stats), as scripts/grade_ledger.py does; the row builder is grade_ledger's.

Sleeper benchmark, row-matched: the ledger's sleeper_pts (recorded from 1 Dec 2026), else the line
Sleeper served before the player's kickoff (actuals' pregame store, .cache/sleeper_proj_pregame_*),
else nothing (the after-kickoff file is not point-in-time and is not used here).

    python scripts/dev/season_review/review.py --out /path/to/review.json   # prints markdown tables

Slices: position, role (weekly expert rank within position at publish), week, event (QB change, a
teammate out, returner, new team, Questionable/Doubtful listed, hurt in the last game), game script
(implied total, spread), build timing (every pre-kickoff version in the ledger's git history), model
(the ledger's own_model field). Decisions, calibration (ranges, chance of playing, win probability).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import grade_ledger as GL  # noqa: E402
import stats as ST  # noqa: E402

SKILL = ("QB", "RB", "WR", "TE")


def ts(s):
    return GL.ts(s)


# ---------------------------------------------------------------------------
# Context from the cache and the ledger's signals
# ---------------------------------------------------------------------------
def stat_rows(f, season, week):
    path = f"/stats/nfl/{season}/{week}?season_type=regular"
    return f.sleeper_root_cached(path, 3600) or []


def team_context(f, season, weeks):
    """Per week: {team: starting QB id (most pass attempts)}, {player id: team} for those who played."""
    qb, team_of, played = {}, {}, {}
    for w in weeks:
        rows = stat_rows(f, season, w)
        q, t, p = {}, {}, set()
        for r in rows:
            st, pid, tm = r.get("stats") or {}, r.get("player_id"), r.get("team")
            if not pid or not tm or pid.startswith("TEAM_"):
                continue
            if st.get("gp") or st.get("off_snp"):
                p.add(pid)
                t[pid] = tm
            if (st.get("pass_att") or 0) > (q.get(tm, (None, 0))[1]):
                q[tm] = (pid, st["pass_att"])
        qb[w] = {k: v[0] for k, v in q.items()}
        team_of[w], played[w] = t, p
    return qb, team_of, played


def signals(git_ref, season, week):
    try:
        return json.loads(GL._git("show", f"{git_ref}:{season}/signals_week_{week:02d}.json"))
    except Exception:  # noqa: BLE001
        return None


def news_at(sig, pid, when):
    best = None
    for e in ((sig or {}).get("news") or {}).get(pid) or []:
        if ts(e[0]) <= when:
            best = e
    return best


def ecr_at(sig, when):
    """Latest expert scrape first seen by a build before `when` and dated before its date."""
    best = None
    for d, s in sorted(((sig or {}).get("ecr") or {}).items()):
        if d < when.strftime("%Y-%m-%d") and ts(s["first_seen"]) <= when:
            best = (d, s)
    return best


def pregame_sleeper(season, week, scoring):
    p = ROOT / ".cache" / f"sleeper_proj_pregame_{season}_{week}.json"
    if not p.exists():
        return {}
    d = json.loads(p.read_text())
    return {pid: (GL.sleeper_projection(v.get("stats"), scoring), v.get("as_of")) for pid, v in d.items()}


def factor(e, name):
    for x in (e.get("matrix") or {}).get("factors") or []:
        if x.get("factor") == name:
            return x.get("value")
    return None


# ---------------------------------------------------------------------------
# Summaries
# ---------------------------------------------------------------------------
def summ(rows):
    """MAE (published median = exp_pts), bias vs mean_pts, Sleeper on the same rows, paired SE by team-game."""
    n = len(rows)
    if not n:
        return {"n": 0}
    cl = [r["cluster"] for r in rows]
    mae = sum(abs(r["actual"] - r["projection"]) for r in rows) / n
    mrows = [r for r in rows if r.get("mean_pts") is not None]
    out = {"n": n, "games": len(set(cl)), "mae": mae}
    if mrows:
        b = ST.cluster_mean([r["actual"] - r["mean_pts"] for r in mrows], [r["cluster"] for r in mrows])
        out.update(bias_n=len(mrows), bias=b["mean"], bias_se=b.get("se"))
    pr = [r for r in rows if r.get("slp") is not None]
    if pr:
        d = ST.paired_diff([r["slp"] - r["actual"] for r in pr], [r["projection"] - r["actual"] for r in pr],
                           [r["cluster"] for r in pr])
        out.update(p_n=len(pr), p_games=len(set(r["cluster"] for r in pr)), p_ours=d["loss_b"],
                   p_slp=d["loss_a"], gain=d["mean"], gain_se=d.get("se"),
                   gain_pct=100 * d["mean"] / d["loss_a"] if d["loss_a"] else None,
                   slp_bias=sum(r["actual"] - r["slp"] for r in pr) / len(pr))
    return out


def fmt(x, k=1, sign=False):
    if x is None:
        return "–"
    return f"{x:+.{k}f}" if sign else f"{x:.{k}f}"


def se_ok(s, key_n="games"):
    return (s.get(key_n) or 0) >= ST.MIN_CLUSTERS


def line(label, s):
    if not s.get("n"):
        return f"| {label} | 0 | – | – | – | – | – |"
    bias = "–"
    if s.get("bias_n"):
        bias = fmt(s["bias"], 1, True) + (f" ± {fmt(s['bias_se'])}" if s.get("bias_se") is not None and
                                          len({1}) and s["games"] >= ST.MIN_CLUSTERS else " (SE n/a)")
        bias += f" (n {s['bias_n']})"
    if s.get("p_n"):
        g = fmt(s["gain"], 2, True)
        se = s.get("gain_se") if s.get("p_games", 0) >= ST.MIN_CLUSTERS else None
        z = (s["gain"] / se) if se else None
        vs = f"{fmt(s['p_ours'])} / {fmt(s['p_slp'])} ({s['p_n']})"
        gp = f"{g} ({fmt(s['gain_pct'], 0, True)}%)" + (f", SE {fmt(se, 2)}, z {fmt(z)}" if se else ", SE n/a")
    else:
        vs, gp = "–", "–"
    noise = " noise?" if s["games"] < 10 else ""
    return f"| {label} | {s['n']} ({s['games']} g){noise} | {fmt(s['mae'])} | {bias} | {vs} | {gp} |"


HEAD = ("| Slice | rows (team-games) | MAE ours | bias = actual − mean ± SE | MAE ours / Sleeper (paired n) "
        "| ours better by (pts, %) |\n|---|---|---|---|---|---|")


def table(title, groups):
    out = [f"### {title}", "", HEAD]
    for k, rows in groups:
        out.append(line(k, summ(rows)))
    return out + [""]


# ---------------------------------------------------------------------------
# Build the rows
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--git-ref", default="origin/ledger")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    from actuals import week_stats
    from sources import Fetcher

    now = datetime.now(timezone.utc)
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    scoring, slots = league["scoring_settings"], league["roster_positions"]
    weeks = GL.load_weeks(a.season, None, a.git_ref)
    ctx_weeks = list(range(max(1, min(weeks) - 4), max(weeks) + 1))
    qb_by_week, team_by_week, played_by_week = team_context(f, a.season, ctx_weeks)
    injuries = {}
    ipath = ROOT / ".cache" / f"injuries_{a.season}.csv"
    if ipath.exists():
        import csv
        for r in csv.DictReader(ipath.open()):
            injuries[(int(r["week"]), r["full_name"], r["team"])] = r.get("report_status") or ""

    rows, pending, versions_rows, decisions = [], [], [], {}
    for w, rec in sorted(weeks.items()):
        st = week_stats(f, a.season, w, final=False)
        g, p = GL.player_rows(a.season, w, rec, st, scoring, now, None)
        try:
            from actuals import _proj_files
            proj = {r["player_id"]: r.get("stats") for r in _proj_files(f, a.season, w, 365 * 86400) if r.get("player_id")}
        except Exception:  # noqa: BLE001
            proj = {}
        pending += p
        sig = signals(a.git_ref, a.season, w)
        pre = pregame_sleeper(a.season, w, scoring)
        for r in g:
            e = rec["players"][r["id"]]
            ko, pub = ts(e["kickoff_utc"]), ts(e["published_at"])
            # Sleeper benchmark, point-in-time only
            if e.get("sleeper_pts") is not None:
                r["slp"], r["slp_src"] = e["sleeper_pts"], "ledger"
            elif r["id"] in pre and pre[r["id"]][0] is not None and pre[r["id"]][1] and ts(pre[r["id"]][1]) < ko:
                r["slp"], r["slp_src"] = pre[r["id"]][0], "pregame store"
            else:
                r["slp"], r["slp_src"] = None, None
            # sensitivity only: Sleeper's file as cached (fetched after the games, not point-in-time)
            r["slp_file"] = GL.sleeper_projection(proj.get(r["id"]), scoring) if r["slp"] is None else r["slp"]
            # role: weekly expert rank within position at publish
            ec = ecr_at(sig, pub)
            rk = ((ec[1]["ranks"].get(r["id"]) if ec else None) or [None, None, None])
            r["ecr_wk"], r["ecr_date"] = rk[1], (ec[0] if ec else None)
            wk = rk[1]
            if r["pos"] in ("K", "DEF"):
                r["role"] = "K/DEF"
            elif wk is None:
                r["role"] = "no weekly rank"
            elif wk <= 12:
                r["role"] = "top 12"
            elif wk <= (24 if r["pos"] in ("QB", "TE") else 36):
                r["role"] = "starter range"
            else:
                r["role"] = "backup"
            # events
            tm = r["team"]
            tw = [x for x in ctx_weeks if x < w and tm in qb_by_week.get(x, {})]
            prev_w = tw[-1] if tw else None
            # known before kickoff: his team's main passer last game differs from the game before
            r["qb_change"] = bool(len(tw) >= 2 and qb_by_week[tw[-1]][tm] != qb_by_week[tw[-2]][tm]) \
                if r["pos"] != "DEF" else False
            # not known before kickoff: this game's main passer differs from last game's (in-game injury too)
            r["qb_ingame"] = bool(prev_w and qb_by_week.get(w, {}).get(tm) and
                                  qb_by_week[w][tm] != qb_by_week[prev_w][tm]) if r["pos"] != "DEF" else False
            r["qb_change_known"] = bool(prev_w and factor(e, "qb_start") is not None)
            r["mate_out"] = any(x.get("label") == "Injuries around him" and (x.get("out") or x.get("points"))
                                for x in e.get("adjustments") or []) or bool(factor(e, "mate_doubt"))
            r["returner"] = bool(prev_w and r["pos"] not in ("DEF",) and r["id"] not in played_by_week.get(prev_w, set()))
            earlier = [team_by_week[x].get(r["id"]) for x in ctx_weeks if x < w and team_by_week[x].get(r["id"])]
            r["new_team"] = bool(earlier and earlier[0] != tm)
            nw = news_at(sig, r["id"], min(pub, ko))
            status = (nw[1] if nw else None) or ""
            rep = injuries.get((w, r["name"], tm), "")
            r["status"] = status or rep
            r["listed_qd"] = status in ("Questionable", "Doubtful") or rep in ("Questionable", "Doubtful")
            r["hurt_last"] = bool(prev_w and r["id"] in played_by_week.get(prev_w, set()) and
                                  status in ("Out", "Doubtful", "Questionable") and
                                  not injuries.get((prev_w, r["name"], tm)))
            r["implied"], r["spread"] = factor(e, "implied"), factor(e, "spread")
            if r["implied"] is None and r["pos"] == "DEF":
                r["implied"] = factor(e, "opp_implied")
            if r["implied"] is None:      # older entries: the game-script line ("total 47.5, favoured by 8.5")
                import re
                for x in e.get("adjustments") or []:
                    m = re.search(r"total ([0-9.]+), (favoured|underdog) by ([0-9.]+)", x.get("detail") or "")
                    if m:
                        tot, sp = float(m.group(1)), float(m.group(3)) * (1 if m.group(2) == "favoured" else -1)
                        r["spread"], r["implied"] = sp, (tot + sp) / 2
                        break
            r["model"] = ("blend" if e.get("own_model") == "blend" else "own (base)" if r["own_model"] else "matrix")
            r["exp"] = e["exp_pts"]
            r["p25"], r["p75"] = (e.get("range") or {}).get("p25"), (e.get("range") or {}).get("p75")
            stl = st.get(r["id"]) or {}
            r["line"] = {k: stl.get(k) for k in ("off_snp", "tm_off_snp", "rec_tgt", "rec", "rec_yd", "rec_td",
                                                 "rush_att", "rush_yd", "rush_td", "pass_att", "pass_yd",
                                                 "pass_td", "pass_int") if stl.get(k)}
            r["adjustments"] = [f"{x['label']}: {x.get('detail', '')} ({x.get('points', 0):+.1f})"
                                for x in e.get("adjustments") or []]
            fac = sorted((e.get("matrix") or {}).get("factors") or [], key=lambda x: -abs(x.get("points") or 0))
            r["top_factors"] = [f"{x['label']} {x.get('points', 0):+.1f}" for x in fac[:4]]
            rows.append(r)
        # build timing: every version of this week's ledger before each kickoff
        for v in GL.history(a.season, w, a.git_ref):
            for pid, e in (v.get("players") or {}).items():
                pub, ko = ts(e.get("published_at")), ts(e.get("kickoff_utc"))
                if e.get("exp_pts") is None or not pub or not ko or pub > ko:
                    continue
                versions_rows.append({"week": w, "id": pid, "pub": pub, "ko": ko, "exp": e["exp_pts"],
                                      "slp": e.get("sleeper_pts"), "pos": e.get("pos")})
        decisions[w] = rec.get("decisions") or {}

    # actuals for the version rows
    act = {(r["week"], r["id"]): r for r in rows}
    seen, vrows = set(), []
    for v in versions_rows:
        k = (v["week"], v["id"], v["pub"])
        if k in seen or (v["week"], v["id"]) not in act:
            continue
        seen.add(k)
        vrows.append({**v, "actual": act[(v["week"], v["id"])]["actual"], "cluster": act[(v["week"], v["id"])]["cluster"]})

    res = {"built_at": now.isoformat(), "rows": rows, "pending": pending, "versions": vrows,
           "decisions": decisions}
    Path(a.out).write_text(json.dumps(res, indent=1, default=str))
    print(report_tables(rows, vrows, decisions, f, cfg, slots, weeks, a.season, scoring))


def report_tables(rows, vrows, decisions, f, cfg, slots, weeks, season, scoring):
    out = []
    pos_rows = lambda p: [r for r in rows if r["pos"] == p]  # noqa: E731
    out += table("By position", [(p, pos_rows(p)) for p in GL.POSITIONS] +
                 [("QB/RB/WR/TE", [r for r in rows if r["pos"] in SKILL]), ("All", rows)])
    sens = []
    for p in GL.POSITIONS + ("QB/RB/WR/TE",):
        rs = [dict(r, slp=r["slp_file"]) for r in rows if (r["pos"] in SKILL if p == "QB/RB/WR/TE" else r["pos"] == p)]
        sens.append((p, rs))
    out += table("Sensitivity: Sleeper from its cached file where the ledger holds no line (Week 12; NOT point-in-time)", sens)
    out += table("By role (weekly expert rank within position, at publish)",
                 [(k, [r for r in rows if r["role"] == k]) for k in
                  ("top 12", "starter range", "backup", "no weekly rank", "K/DEF")])
    out += table("By week", [(f"Week {w}", [r for r in rows if r["week"] == w]) for w in sorted(weeks)])
    ev = [("QB change known before kickoff (last game's main passer ≠ the one before)", "qb_change"),
          ("QB change in or for this game (this game's main passer ≠ last game's)", "qb_ingame"), ("A teammate out or in doubt", "mate_out"),
          ("Returner (missed his team's last game)", "returner"), ("New team this season", "new_team"),
          ("Questionable/Doubtful listed", "listed_qd"), ("Hurt in the last game (status, unlisted before)", "hurt_last")]
    grp = []
    for lab, k in ev:
        grp.append((lab, [r for r in rows if r.get(k)]))
    grp.append(("No event", [r for r in rows if not any(r.get(k) for _, k in ev)]))
    out += table("By event (QB/RB/WR/TE/K/DEF)", grp)
    sk = [r for r in rows if r["implied"] is not None]
    out += table("By game script: team implied total (DEF: opponent's)",
                 [("< 21", [r for r in sk if r["implied"] < 21]), ("21–24.9", [r for r in sk if 21 <= r["implied"] < 25]),
                  ("25+", [r for r in sk if r["implied"] >= 25])])
    sp = [r for r in rows if r["spread"] is not None]
    out += table("By game script: spread (+ = his team favoured; skill positions)",
                 [("underdog by 3+", [r for r in sp if r["spread"] <= -3]),
                  ("within 3", [r for r in sp if -3 < r["spread"] < 3]),
                  ("favoured by 3+", [r for r in sp if r["spread"] >= 3])])
    out += table("By model (ledger own_model field)",
                 [(f"{p} · {m}", [r for r in rows if r["pos"] == p and r["model"] == m])
                  for p in GL.POSITIONS for m in ("matrix", "own (base)", "blend")
                  if any(r["pos"] == p and r["model"] == m for r in rows)])
    # build timing
    out += timing_tables(vrows, rows)
    out += misses(rows)
    out += calibration(rows, decisions, f, cfg, season, weeks)
    return "\n".join(out)


def timing_tables(vrows, rows):
    """Each player-week's published versions: the last before kickoff (what is graded) against the latest
    published 48+ hours before kickoff (midweek), and against the latest before the week's expert scrape
    reached a build (stale ranks)."""
    by = {}
    for v in vrows:
        by.setdefault((v["week"], v["id"]), []).append(v)
    pairs_mid, pairs_scr = [], []
    final = {(r["week"], r["id"]): r for r in rows}
    for k, vs in by.items():
        vs.sort(key=lambda v: v["pub"])
        r = final[k]
        mid = [v for v in vs if v["ko"] - v["pub"] >= timedelta(hours=48)]
        if mid:
            pairs_mid.append((mid[-1], r))
    out = ["### By build timing (same player-week, both published before kickoff)", "",
           "| Comparison | rows (team-games) | MAE earlier | MAE final | final better by | SE | z |", "|---|---|---|---|---|---|---|"]
    for lab, pairs in (("latest 48h+ before kickoff (midweek) vs final", pairs_mid),):
        if not pairs:
            out.append(f"| {lab} | 0 | – | – | – | – | – |")
            continue
        cl = [r["cluster"] for _, r in pairs]
        d = ST.paired_diff([v["exp"] - r["actual"] for v, r in pairs], [r["projection"] - r["actual"] for _, r in pairs], cl)
        se = d.get("se") if len(set(cl)) >= ST.MIN_CLUSTERS else None
        out.append(f"| {lab} | {len(pairs)} ({len(set(cl))} g) | {fmt(d['loss_a'], 2)} | {fmt(d['loss_b'], 2)} | "
                   f"{fmt(d['mean'], 2, True)} | {fmt(se, 2)} | {fmt(d['mean'] / se if se else None)} |")
    nver = [len(v) for v in by.values()]
    out += ["", f"Versions per graded player-week: median {sorted(nver)[len(nver) // 2] if nver else 0}, "
            f"max {max(nver) if nver else 0}.", ""]
    # fresh-rank builds: was a weekly expert rank (scrape dated in the game week) behind the published number?
    fr = [r for r in rows if r["pos"] in ("RB", "WR", "TE")]
    out += table("By expert-rank freshness at publish (RB/WR/TE)",
                 [("weekly rank present", [r for r in fr if r["ecr_wk"] is not None]),
                  ("no weekly rank (stale scrape or none)", [r for r in fr if r["ecr_wk"] is None])])
    return out


def misses(rows):
    out = ["### Biggest misses, skill positions (|actual − published|)", ""]
    for p in SKILL:
        rs = sorted([r for r in rows if r["pos"] == p], key=lambda r: -abs(r["actual"] - r["projection"]))[:20]
        out += [f"#### {p} ({len(rs)} graded rows)", "",
                "| Wk | Player | pub | mean | Sleeper | actual | p(play) | status | role (wk rank) | events | line | top factors / adjustments |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rs:
            evs = ",".join(k for k in ("qb_change", "qb_ingame", "mate_out", "returner", "new_team", "listed_qd", "hurt_last") if r.get(k)) or "–"
            ln = ", ".join(f"{k} {v:g}" for k, v in r["line"].items())
            out.append(f"| {r['week']} | {r['name']} | {fmt(r['projection'])} | {fmt(r.get('mean_pts'))} | {fmt(r.get('slp'))} "
                       f"| {fmt(r['actual'])} | {fmt(r.get('p_play'), 2)} | {r['status'] or '–'} | {r['role']} ({fmt(r['ecr_wk'], 0)}) "
                       f"| {evs} | {ln or '–'} | {'; '.join(r['top_factors'][:3] + r['adjustments'])} |")
        out.append("")
    return out


def calibration(rows, decisions, f, cfg, season, weeks):
    out = ["### Calibration", ""]
    rg = [r for r in rows if r.get("p10") is not None and r.get("played")]
    def share(cond, rs):
        return (sum(1 for r in rs if cond(r)) / len(rs)) if rs else None
    out += ["| Range | rows | inside | below | above | target |", "|---|---|---|---|---|---|"]
    for p in ("QB/RB/WR/TE", "K/DEF", "All"):
        rs = [r for r in rg if (p == "All" or (p == "K/DEF") == (r["pos"] in ("K", "DEF")))]
        out.append(f"| {p} 10–90% | {len(rs)} | {fmt(100 * (share(lambda r: r['p10'] <= r['actual'] <= r['p90'], rs) or 0), 0)}% | "
                   f"{fmt(100 * (share(lambda r: r['actual'] < r['p10'], rs) or 0), 0)}% | "
                   f"{fmt(100 * (share(lambda r: r['actual'] > r['p90'], rs) or 0), 0)}% | 80% / 10% / 10% |")
        r2 = [r for r in rs if r.get("p25") is not None]
        out.append(f"| {p} 25–75% | {len(r2)} | {fmt(100 * (share(lambda r: r['p25'] <= r['actual'] <= r['p75'], r2) or 0), 0)}% | "
                   f"{fmt(100 * (share(lambda r: r['actual'] < r['p25'], r2) or 0), 0)}% | "
                   f"{fmt(100 * (share(lambda r: r['actual'] > r['p75'], r2) or 0), 0)}% | 50% / 25% / 25% |")
    sk = [r for r in rows if r["pos"] in SKILL and r["played"]]
    out += ["", f"Under the published median (skill positions who played): "
            f"{fmt(100 * (share(lambda r: r['actual'] < r['projection'], sk) or 0), 0)}% of {len(sk)} (target 50%).", ""]
    pp = [r for r in rows if r.get("p_play") is not None]
    out += ["| Chance of playing | rows | mean p | played | Brier | Brier 'everyone plays' |", "|---|---|---|---|---|---|"]
    for lab, rs in (("p = 1", [r for r in pp if r["p_play"] >= 0.995]), ("0.9 ≤ p < 1", [r for r in pp if 0.9 <= r["p_play"] < 0.995]),
                    ("p < 0.9", [r for r in pp if r["p_play"] < 0.9]), ("All", pp)):
        if not rs:
            continue
        br = sum((r["p_play"] - r["played"]) ** 2 for r in rs) / len(rs)
        b1 = sum((1 - r["played"]) ** 2 for r in rs) / len(rs)
        out.append(f"| {lab} | {len(rs)} | {sum(r['p_play'] for r in rs) / len(rs):.2f} | "
                   f"{sum(r['played'] for r in rs)} | {br:.3f} | {b1:.3f} |")
    # win probability on the owner's matchups, every pre-kickoff version of the decisions
    out += ["", "| Week | published win % (first lock) | beat-median % | my mean / theirs | result | my pts / theirs | league median |",
            "|---|---|---|---|---|---|---|"]
    for w in sorted(weeks):
        mm = (decisions.get(w) or {}).get("matchup") or {}
        ms = f.sleeper(f"/league/{cfg['league_id']}/matchups/{w}") or []
        mine = next((m for m in ms if m.get("roster_id") == cfg["roster_id"]), None)
        theirs = next((m for m in ms if mine and m.get("matchup_id") == mine.get("matchup_id")
                       and m.get("roster_id") != cfg["roster_id"]), None)
        pts = sorted((m.get("points") or 0) for m in ms)
        med = (pts[len(pts) // 2 - 1] + pts[len(pts) // 2]) / 2 if pts else None
        done = all(r["week"] != w or True for r in rows) and any(r["week"] == w for r in rows)
        res = "pending" if not done or not mine else ("win" if mine["points"] > (theirs or {}).get("points", 0) else "loss")
        out.append(f"| {w} | {fmt(100 * mm['win_prob'], 0) if mm.get('win_prob') is not None else '–'}% | "
                   f"{fmt(100 * mm['beat_median_prob'], 0) if mm.get('beat_median_prob') is not None else '–'}% | "
                   f"{fmt(mm.get('my_mean'))} / {fmt(mm.get('their_mean'))} | {res} | "
                   f"{fmt((mine or {}).get('points'))} / {fmt((theirs or {}).get('points'))} | {fmt(med)} |")
    return out + [""]


if __name__ == "__main__":
    main()
