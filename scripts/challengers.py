"""Champion and challengers: how the model improves week over week.

The champion for each position is the live design (reports/design_selection.json).
Each challenger is the champion plus ONE variable group from
matrix.CHALLENGER_GROUPS (form against the coming matchup, usage trends,
man/zone coverage, team situation...), or one of our own designs. Every week
all are scored walk-forward on identical rows (each week predicted by models
fitted only on earlier weeks), paired and clustered by team-game
(stats.paired_diff).

Promotion rule (one place to change it):
    a challenger replaces the champion for a position only when, with at least
    MIN_WEEKS graded weeks, it beats the champion over the season so far by more
    than SE_THRESHOLD standard errors and by MIN_GAIN_PCT% or more, AND its mean
    gain over the last 4 weeks is positive, AND it is still ahead with its best
    single week left out (no one-week flukes). At most one promotion per
    position per week (the highest z). Every decision is appended to LOG.

Multi-season gate: season so far is one season, and a promotion bar tested
on 2022-26 promoted changes that 40% of the time didn't help the next season.
So a challenger also needs the multi-season evidence: scored rolling-origin
over 2021-2026 against the same champion, it must clear protocol.adopt
(pooled > 2 SE and >= 0.5%, wins or ties in 4 of 6 seasons, not worse on the
current season). select_design.py writes that evidence to EVIDENCE (offline,
numpy); the weekly loop stays season-so-far, because it is what can see a
change in this season's game, and reads the evidence as a gate. A challenger
with no evidence for its champion is never promoted.

Grading uses the published projection from the prediction ledger
(scripts/ledger.py) when a week has one ("published"), and the point-in-time
recomputation otherwise ("recomputed").

    python scripts/challengers.py [--week N] [--apply]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
import stats as ST  # noqa: E402
from sources import ROOT  # noqa: E402

SE_THRESHOLD = 2.0   # standard errors (paired, clustered by team-game) to replace the champion
WATCH_SE = 1.0       # ahead by 1+ SE over the season: shown as "watch" (no weight until it clears the bar).
                     # A 1 SE promotion bar was tested on 2022-26 (reports/calibration.md): +0.03%, and
                     # 40% of what it promoted didn't help the next season, so promotion stays at 2 SE.
MIN_GAIN_PCT = 0.5   # % of the champion's mean absolute error
MIN_WEEKS = 4        # graded weeks before any promotion
RECENT_WEEKS = 4     # "last 4 weeks" window: mean gain must be positive
MIN_PROJ = 3.0       # rows someone projected for 3+ (matrix.evaluate's rule)
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
LOG = ROOT / "reports" / "challenger_log.json"
EVIDENCE = ROOT / "reports" / "protocol.json"


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
def registry(choice: dict) -> dict:
    """{pos: {"champion": design, "challengers": [{"id", "design", "kind", "group"}]}}"""
    out = {}
    for pos in POSITIONS:
        champ = choice.get(pos, "all")
        have = set(champ.split("+")[1:])
        ch = []
        for grp, g in M.CHALLENGER_GROUPS.items():
            if pos not in g["positions"] or grp in have:
                continue
            ch.append({"id": f"{champ}+{grp}", "design": f"{champ}+{grp}", "kind": "variable", "group": grp})
            if M.group_of(pos) == "skill" and not champ.startswith("own"):
                ch.append({"id": f"own+{grp}", "design": f"own+{grp}", "kind": "own+variable", "group": grp})
        for d in ("own", "own_split"):
            if d != champ:
                ch.append({"id": d, "design": d, "kind": "own", "group": None})
        out[pos] = {"champion": champ, "challengers": ch}
    return out


# ---------------------------------------------------------------------------
# Walk-forward scoring
# ---------------------------------------------------------------------------
def game_keys(schedule: list[dict], season: int) -> dict:
    out = {}
    for g in schedule:
        if str(g.get("season")) == str(season) and g.get("game_type", "REG") == "REG":
            key = ST.game_cluster(season, int(g["week"]), g["home_team"], g["away_team"])
            out[(int(g["week"]), g["home_team"])] = out[(int(g["week"]), g["away_team"])] = key
    return out


def published_healthy(ledger_dir, season: int, week: int) -> dict:
    """{sleeper id: healthy projection the board published before kickoff}."""
    if not ledger_dir:
        return {}
    import ledger
    rec = ledger.load(Path(ledger_dir), season, week) or {}
    return {pid: e["healthy_pts"] for pid, e in (rec.get("players") or {}).items()
            if e.get("healthy_pts") is not None}


def walk(U, season: int, weeks: list[int], reg: dict, helped: dict, ledger_dir=None) -> list[dict]:
    """One record per graded player-week: champion and challenger predictions."""
    games = game_keys(U.schedule, season)
    train = M.training_rows(U, season, min(weeks))
    have = min(weeks)
    out = []
    key = records_key(reg, helped)
    for w in sorted(weeks):
        for x in range(have, w):
            train.extend(M.cached_rows(U, season, x))
        have = w
        pub = published_healthy(ledger_dir, season, w)
        # A graded week's records never change (each week is predicted from earlier
        # weeks only), so they're cached: the weekly build fits only the new week.
        path = U.f.cache_dir / f"challenger_rec_{season}_{w:02d}_{key}{'_pub' if pub else ''}.json"
        try:
            out.extend(json.loads(path.read_text()))
            continue
        except (OSError, ValueError):
            pass
        start = len(out)
        models = M.Models(train, season, helped)
        for r in M.cached_rows(U, season, w):
            pos = r["pos"]
            if pos not in reg or not r.get("played") or r.get("actual") is None:
                continue
            champ = models.predict(r, reg[pos]["champion"])[0]
            source = "recomputed"
            if r.get("sleeper_id") in pub:
                champ, source = pub[r["sleeper_id"]], "published"
            if champ is None or max(champ, r.get("sleeper") or 0, M.base_value(r) or 0) < MIN_PROJ:
                continue
            out.append({"week": w, "pos": pos, "actual": r["actual"], "champion": champ, "source": source,
                        "sleeper_id": r.get("sleeper_id"),
                        "cluster": games.get((w, r["team"])) or ST.game_cluster(season, w, r["team"]),
                        "pred": {c["id"]: models.predict(r, c["design"])[0] for c in reg[pos]["challengers"]}})
        try:
            path.write_text(json.dumps(out[start:]))
        except OSError:
            pass
    return out


def records_key(reg: dict, helped: dict) -> str:
    """Changes whenever anything that shapes a week's predictions does: the designs,
    the factors that helped, the fit settings and the code of matrix.py and this file."""
    import hashlib
    h = hashlib.sha1(json.dumps([reg, helped, M.SEASON_RAMP, M.RIDGE,
                                 M.CALIBRATE_OWN, M.CALIBRATE_POS, MIN_PROJ], sort_keys=True, default=str).encode())
    for f in (Path(M.__file__), Path(__file__)):
        h.update(f.read_bytes())
    return h.hexdigest()[:12]


def _stat(rows: list[dict], cid: str) -> dict | None:
    rows = [r for r in rows if r["pred"].get(cid) is not None]
    if not rows:
        return None
    d = ST.paired_diff([r["champion"] - r["actual"] for r in rows], [r["pred"][cid] - r["actual"] for r in rows],
                       [r["cluster"] for r in rows])
    mae = d["loss_a"]
    return {"n": d["n"], "n_clusters": d["n_clusters"], "gain": round(d["mean"], 4),
            "gain_pct": round(100 * d["mean"] / mae, 2) if mae else 0.0,
            "se_pct": round(100 * d["se"] / mae, 2) if (mae and d["se"] is not None) else None,
            "z": round(d["z"], 2) if d["z"] is not None else None,
            "mae_champion": round(mae, 3), "mae_challenger": round(d["loss_b"], 3)}


def _without_best_week(rows: list[dict], cid: str) -> float | None:
    """Mean gain a row with the challenger's single best week left out: a
    one-week fluke (every game that week went its way) can't carry a promotion."""
    by = defaultdict(list)
    for r in rows:
        if r["pred"].get(cid) is not None:
            by[r["week"]].append(abs(r["champion"] - r["actual"]) - abs(r["pred"][cid] - r["actual"]))
    if len(by) < 2:
        return None
    best = max(by, key=lambda w: sum(by[w]))
    rest = [d for w, ds in by.items() if w != best for d in ds]
    return sum(rest) / len(rest)


def load_evidence(path: Path = EVIDENCE) -> dict:
    """{"pos|champion|design": protocol.adopt verdict} from select_design.py's
    rolling-origin run; {} when it hasn't been run."""
    try:
        return (json.loads(path.read_text()).get("challengers") or {}).get("verdicts") or {}
    except (OSError, ValueError):
        return {}


def evidence_for(evidence: dict | None, pos: str, champion: str, design: str) -> dict | None:
    return (evidence or {}).get(f"{pos}|{champion}|{design}")


def decide(stats_by_challenger: dict, graded_weeks: int, threshold: float = None,
           evidence: dict | None = None) -> tuple[str | None, list[dict]]:
    """(promoted challenger id or None, per-challenger verdicts). Pure: the rule.
    `evidence` maps a challenger id to its multi-season verdict (protocol.adopt);
    a challenger without a passing one is not promoted."""
    threshold = SE_THRESHOLD if threshold is None else threshold
    verdicts = []
    for cid, st in stats_by_challenger.items():
        s, l4 = st.get("season"), st.get("last4")
        reasons = []
        if graded_weeks < MIN_WEEKS:
            reasons.append(f"only {graded_weeks} graded weeks (needs {MIN_WEEKS})")
        if not s or s["z"] is None or s["z"] <= threshold:
            reasons.append(f"season so far not better by more than {threshold:g} SE")
        elif s["gain_pct"] < MIN_GAIN_PCT:
            reasons.append(f"gain under {MIN_GAIN_PCT}%")
        if not l4 or l4["gain"] <= 0:
            reasons.append("not ahead over the last 4 weeks")
        if st.get("without_best_week") is not None and st["without_best_week"] <= 0:
            reasons.append("the whole gain comes from one week")
        ev = (evidence or {}).get(cid)
        if not ev:
            reasons.append("no multi-season evidence (run scripts/select_design.py)")
        elif not ev.get("adopt"):
            reasons.append("not confirmed over 2021-2026: " + "; ".join(ev.get("reasons") or ["fails the adoption rule"]))
        verdicts.append({"id": cid, "eligible": not reasons, "reasons": reasons})
    ok = [v["id"] for v in verdicts if v["eligible"]]
    best = max(ok, key=lambda c: stats_by_challenger[c]["season"]["z"]) if ok else None
    return best, verdicts


def score(records: list[dict], reg: dict, through_week: int, threshold: float = None,
          evidence: dict | None = None) -> dict:
    """Pure: tables and decisions from walk() records. `evidence`: load_evidence()."""
    recent = set(range(through_week - RECENT_WEEKS + 1, through_week + 1))
    out = {}
    for pos, info in reg.items():
        rows = [r for r in records if r["pos"] == pos]
        weeks = sorted({r["week"] for r in rows})
        stats = {}
        for c in info["challengers"]:
            s = _stat(rows, c["id"])
            l4 = _stat([r for r in rows if r["week"] in recent], c["id"])
            if s:
                stats[c["id"]] = {"season": s, "last4": l4, "without_best_week": _without_best_week(rows, c["id"])}
        ev = {c["id"]: evidence_for(evidence, pos, info["champion"], c["design"]) for c in info["challengers"]}
        best, verdicts = decide(stats, len(weeks), threshold, {k: v for k, v in ev.items() if v})
        src = defaultdict(int)
        for r in rows:
            src[r["source"]] += 1
        out[pos] = {"champion": info["champion"], "graded_weeks": len(weeks), "promote": best,
                    "challengers": [{**c, **stats.get(c["id"], {}), **next(v for v in verdicts if v["id"] == c["id"])}
                                    for c in info["challengers"] if c["id"] in stats],
                    "source": dict(src)}
    return out


# ---------------------------------------------------------------------------
# Log and selection
# ---------------------------------------------------------------------------
def append_log(result: dict, season: int, week: int, path: Path = LOG) -> int:
    """Append one decision per position for (season, week); a repeat run of the
    same week adds nothing (the log is append-only and idempotent). Returns the
    number of entries added."""
    log = json.loads(path.read_text()) if path.exists() else []
    seen = {(e["season"], e["week"], e["pos"]) for e in log}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    added = 0
    for pos, r in result.items():
        if (season, week, pos) in seen:
            continue
        best = next((c for c in r["challengers"] if c["id"] == r["promote"]), None)
        top = best or max(r["challengers"], key=lambda c: (c.get("season") or {}).get("z") or -99, default=None)
        log.append({"season": season, "week": week, "pos": pos, "logged_at": now, "champion": r["champion"],
                    "decision": "promote" if best else "keep", "challenger": top["design"] if top else None,
                    "season_stats": (top or {}).get("season"), "last4_stats": (top or {}).get("last4"),
                    "reasons": (top or {}).get("reasons", []), "graded_weeks": r["graded_weeks"],
                    "threshold_se": SE_THRESHOLD, "multi_season_gate": True, "source": r["source"]})
        added += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(log, indent=1))
    return added


def apply_promotions(result: dict, season: int, week: int, path: Path = M.SELECTION) -> list[dict]:
    """Write promoted designs into the selection file (CLI only)."""
    sel = json.loads(path.read_text()) if path.exists() else {"choice": {}}
    done = []
    for pos, r in result.items():
        if not r["promote"]:
            continue
        new = next(c["design"] for c in r["challengers"] if c["id"] == r["promote"])
        done.append({"season": season, "week": week, "pos": pos, "from": sel["choice"].get(pos), "to": new})
        sel["choice"][pos] = new
    if done:
        sel.setdefault("promotions", []).extend(done)
        path.write_text(json.dumps(sel, indent=1))
    return done


def watch(season_stats: dict) -> bool:
    """Ahead of the champion by WATCH_SE+ standard errors over the season so far:
    shown on the Wrap tab, no weight until it clears the promotion rule."""
    return (season_stats.get("z") or 0) >= WATCH_SE and (season_stats.get("gain_pct") or 0) > 0


def run(U, season: int, through_week: int, ledger_dir=None, log: bool = True, apply: bool = False,
        log_path: Path = LOG) -> dict:
    """Score every challenger on weeks 2..through_week; log decisions; optionally apply."""
    choice, helped = M.load_selection()
    reg = registry(choice)
    records = walk(U, season, list(range(2, through_week + 1)), reg, helped, ledger_dir)
    result = score(records, reg, through_week, evidence=load_evidence())
    if log:
        append_log(result, season, through_week, log_path)
    applied = apply_promotions(result, season, through_week) if apply else []
    table = []
    for pos, r in result.items():
        for c in r["challengers"]:
            s, l4 = c.get("season") or {}, c.get("last4") or {}
            table.append({"pos": pos, "champion": r["champion"], "challenger": c["design"], "kind": c["kind"],
                          "gain_pct": s.get("gain_pct"), "se_pct": s.get("se_pct"), "z": s.get("z"),
                          "last4_gain_pct": l4.get("gain_pct"), "n": s.get("n"), "eligible": c["eligible"],
                          "watch": watch(s),
                          "reasons": c["reasons"]})
    table.sort(key=lambda x: (POSITIONS.index(x["pos"]), -(x["z"] if x["z"] is not None else -99)))
    return {"season": season, "week": through_week, "rule": {"se_threshold": SE_THRESHOLD, "watch_se": WATCH_SE,
                                                             "min_gain_pct": MIN_GAIN_PCT,
                                                             "min_weeks": MIN_WEEKS, "recent_weeks": RECENT_WEEKS,
                                                             "multi_season": "protocol.adopt over 2021-2026"},
            "champions": {p: r["champion"] for p, r in result.items()},
            "graded_weeks": {p: r["graded_weeks"] for p, r in result.items()},
            "promotions": [{"pos": p, "from": r["champion"],
                            "to": next(c["design"] for c in r["challengers"] if c["id"] == r["promote"])}
                           for p, r in result.items() if r["promote"]],
            "applied": applied, "source": {p: r["source"] for p, r in result.items()}, "table": table}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", type=int, default=None, help="last graded week (default: last finished)")
    ap.add_argument("--apply", action="store_true", help="write promotions into design_selection.json")
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--ledger", default=None)
    args = ap.parse_args()
    from sources import Fetcher
    M.use_numpy()
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, int(league["season"]), league)
    week = args.week
    if week is None:
        from build_board import last_finished_week
        from datetime import datetime as dt
        week = last_finished_week(U.schedule, dt.now(timezone.utc))
    res = run(U, U.current, week, ledger_dir=args.ledger, log=not args.no_log, apply=args.apply)
    for x in res["table"]:
        print(f"{x['pos']:<3} {x['challenger']:<28} {x['gain_pct']:+.2f}% ± {x['se_pct']} z {x['z']} "
              f"| last 4 {x['last4_gain_pct']} | {'ELIGIBLE' if x['eligible'] else '; '.join(x['reasons'])}")
    print("promotions:", res["promotions"])
    (ROOT / "reports" / f"challengers_{U.current}_w{week:02d}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
