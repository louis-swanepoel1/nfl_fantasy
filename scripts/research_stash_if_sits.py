"""Good stashes: what a lead's backup scores when the lead sits (owner, 16 Dec 2026: "Make a note that we need
to improve on it"; BACKLOG "Good stashes: measure 'if he sits'"; reports/research_stash_if_sits.md). Research
only: the board reads nothing here except the fitted constants good_stash.IF_SITS copies by hand.

    python scripts/research_stash_if_sits.py register # the pre-registration, before any event is scored
    python scripts/research_stash_if_sits.py rows     # events + forced rows, .cache/research_stash_if_sits/
    python scripts/research_stash_if_sits.py check    # numpy: the walk, the fits, reports/research_stash_if_sits.json

Events (point in time: only games before the week). In every graded week 2021-26, a lead (good_stash's rule:
spikes.KEY_SHARE of his team's carries (RB) or targets (WR, TE) over the team's last four games,
spikes.team_shares) who did not play, and the backup the page's rule picks that week (good_stash.backup: the most
used same-position teammate over those four games, waivers.stash_usage; not ruled out, not a lead himself; no
depth chart in history, so usage alone), who did play. `first`: the lead played his team's previous game (the
state a live stash is in: the lead still playing, the usage window with him in it). Later games of an absence
are a diagnostic only.

Numbers known before the game, all from the Base model walked rolling origin (own_model_eval.fit_np, as
research_teammate_doubt.py; a model fitted on data before the week predicts every variant row):
  lead_h   the lead's healthy number: his row with his listing forced off (matrix.week_rows force=None)
  own      the backup's number with the lead playing (the same forced run): what the page shows for him today
  sits     with / without's value: the backup's row with the lead forced Out (force="Out")
  today    the backup's row as the report stood
Outcome: the backup's points that week (league scoring, the rows' `actual`).

Forms, per position, fitted on the seasons before the scored one (2021 is the warm-up; scored 2022-26) by least
absolute deviations (we are graded on absolute error), every one floored at `own` as the page floors it:
  rule07   max(0.7 x lead_h, own)                 what the page serves today (the baseline)
  lin      max(a + b x lead_h + c x own, own)     PRIMARY
  share    max(a + b x lead_h x lead share + c x own, own)     diagnostic
  ratio    max(r x lead_h, own)                   diagnostic (a measured 0.7)
  lin_raw  a + b x lead_h + c x own               diagnostic (no floor)
  sits     with / without's value                 diagnostic (the comparison the brief asks for)
  own      his own number                         diagnostic
Paired on identical events, SE clustered by team-game, seasons pooled with equal weight, protocol.verdict;
pre-registered in reports/registry/stash_if_sits.jsonl before any event is scored."""
from __future__ import annotations

import gzip
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

SRC = CACHE / "research_teammate_doubt"
SCRATCH = CACHE / "research_stash_if_sits"
OUT = ROOT / "reports" / "research_stash_if_sits.json"
REG = P.REGISTRY_DIR / "stash_if_sits.jsonl"
SKILL = ("RB", "WR", "TE")
SEASONS = tuple(range(P.FIRST_SCORED, P.CURRENT + 1))     # events: the seasons the walk predicts
SCORED = SEASONS[1:]                                       # 2021 fits the first form
CUT = {"RB": 24, "WR": 36, "TE": 12}
INHERIT = 0.7
SOUND = ("A backup's number with the lead out should be what such backups scored when leads sat, from the two "
         "numbers known beforehand (the lead's and his own), not a judgment cut.")


def log(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------
def week_events(d, base: list[dict], week: int) -> list[dict]:
    import good_stash
    import spikes
    import status as AV
    import waivers
    by_team = defaultdict(list)
    for r in base:
        if r.get("pos") in SKILL and r.get("gsis") and r.get("team"):
            by_team[r["team"]].append(r)
    out = []
    for team in sorted(by_team):
        rs = by_team[team]
        if not any(r.get("played") for r in rs):
            continue
        sh = spikes.team_shares(d, team, week)
        use = waivers.stash_usage(d, team, week)
        players = [{"id": r["gsis"], "name": r["name"], "pos": r["pos"], "team": team, "dc_pos": None,
                    "dc_order": None, "out": AV.is_out_now(r.get("status")), "usage": use.get(r["gsis"])} for r in rs]
        values = {r["gsis"]: {"p_play": r.get("p_play")} for r in rs}
        row = {r["gsis"]: r for r in rs}
        prev = max((w for w in range(week - 1, 0, -1) if (team, w) in d.team), default=None)
        prev_ids = {x["player_id"] for x in d.by_team_week.get((team, prev), [])} if prev else set()
        for lead in players:
            s = sh.get(lead["id"])
            if not s:
                continue
            share = s[1] if lead["pos"] == "RB" else s[0]
            if share < spikes.KEY_SHARE[lead["pos"]] or row[lead["id"]].get("played"):
                continue
            b = good_stash.backup(lead, players, {team: sh}, values)
            if b is None or not row[b["id"]].get("played"):
                continue
            bs = sh.get(b["id"]) or (0.0, 0.0)
            br = row[b["id"]]
            out.append({"season": br["season"], "week": week, "team": team, "pos": lead["pos"],
                        "lead": lead["id"], "lead_name": lead["name"], "lead_share": round(share, 4),
                        "lead_status": row[lead["id"]].get("status"), "first": lead["id"] in prev_ids,
                        "backup": b["id"], "backup_name": b["name"],
                        "backup_share": round(bs[1] if lead["pos"] == "RB" else bs[0], 4),
                        "actual": br.get("actual")})
    return out


def build_rows():
    import matrix as MX
    import model as M
    import research_teammate_doubt as T
    U = T.universe()
    SCRATCH.mkdir(parents=True, exist_ok=True)
    for s in SEASONS:
        for w in T.weeks(s):
            p = SCRATCH / f"ev_{s}_{w:02d}.json.gz"
            src = SRC / f"rows_{s}_{w:02d}.json.gz"
            if p.exists() or not src.exists():
                continue
            t = time.time()
            base = json.loads(gzip.decompress(src.read_bytes()))["base"]
            inp = U.inputs(s, w)
            d = M.Data(s, w, inp.player_weeks, inp.team_weeks, inp.snaps, inp.injuries, inp.schedule)
            ev = week_events(d, base, w)
            keep = {e["lead"] for e in ev} | {e["backup"] for e in ev}
            leads = sorted({e["lead"] for e in ev})
            plays = MX.week_rows(U, s, w, force={g: None for g in leads}) if ev else []
            sits = MX.week_rows(U, s, w, force={g: "Out" for g in leads}) if ev else []
            x = {"events": ev, "plays": [r for r in plays if r.get("gsis") in keep and r["pos"] in SKILL],
                 "sits": [r for r in sits if r.get("gsis") in keep and r["pos"] in SKILL]}
            p.write_bytes(gzip.compress(json.dumps(x).encode(), 3))
            log(f"{s} W{w}: {len(ev)} events ({time.time() - t:.0f}s)")


# ---------------------------------------------------------------------------
# Check
# ---------------------------------------------------------------------------
def lad(X, y, iters: int = 300):
    """Least absolute deviations by iteratively reweighted least squares (deterministic; numpy only)."""
    import numpy as np
    X, y = np.asarray(X, float), np.asarray(y, float)
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(iters):
        wt = 1.0 / np.maximum(np.abs(y - X @ b), 1e-3)
        Xw = X * wt[:, None]
        nb = np.linalg.solve(X.T @ Xw + 1e-9 * np.eye(X.shape[1]), Xw.T @ y)
        if np.max(np.abs(nb - b)) < 1e-9:
            b = nb
            break
        b = nb
    return b


def design(form: str, ev: list[dict]):
    import numpy as np
    if form in ("lin", "lin_raw"):
        return np.array([[1.0, e["lead_h"], e["own"]] for e in ev])
    if form == "share":
        return np.array([[1.0, e["lead_h"] * e["lead_share"], e["own"]] for e in ev])
    if form == "ratio":
        return np.array([[e["lead_h"]] for e in ev])
    raise ValueError(form)


FITTED = ("lin", "share", "ratio", "lin_raw")
FLOORED = ("lin", "share", "ratio")


def predict(form: str, coef, ev: list[dict]):
    import numpy as np
    x = design(form, ev) @ coef
    return np.maximum(x, [e["own"] for e in ev]) if form in FLOORED else x


def paired(ev: list[dict], a, b) -> dict | None:
    """|error| of a minus |error| of b (+ = b better), SE clustered by team-game."""
    if not ev:
        return None
    cl, cn = defaultdict(float), defaultdict(int)
    ea = eb = 0.0
    for e, x, y in zip(ev, a, b):
        da, db = abs(e["actual"] - x), abs(e["actual"] - y)
        ea += da
        eb += db
        k = (e["season"], e["week"], e["team"])
        cl[k] += da - db
        cn[k] += 1
    n, g = len(ev), len(cl)
    gain = (ea - eb) / n
    se = math.sqrt(g / (g - 1) * sum((cl[k] - cn[k] * gain) ** 2 for k in cl)) / n if g > 1 else None
    return {"gain": round(gain, 4), "se": None if se is None else round(se, 4),
            "z": None if not se else round(gain / se, 2), "mae_a": round(ea / n, 4),
            "mae_b": round(eb / n, 4), "pct": round(gain / (ea / n), 4) if ea else None, "n": n}


def load_events():
    ev, plays, sits = [], [], []
    for p in sorted(SCRATCH.glob("ev_*.json.gz")):
        x = json.loads(gzip.decompress(p.read_bytes()))
        ev.extend(x["events"])
        plays.extend(x["plays"])
        sits.extend(x["sits"])
    return ev, plays, sits


def register(reg):
    if reg.primary("if_sits") is None:
        reg.register("if_sits", "lin", "per position, first missed game of a lead: max(a + b*lead_h + c*own, own), LAD, "
                     "fitted on earlier seasons, vs max(0.7*lead_h, own); scored 2022-26", primary=True)
        for v in ("share", "ratio", "lin_raw", "sits", "own", "lin_all_games"):
            reg.register("if_sits", v, "diagnostic", primary=False)


def main_check():
    import numpy as np

    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    import research_teammate_doubt as T

    t0 = time.time()
    reg = P.Registry(REG)
    register(reg)
    base, _ = T.load()
    ev, plays, sits = load_events()
    ev = [e for e in ev if e.get("actual") is not None]
    log(f"base rows {len(base)}, events {len(ev)} ({time.time() - t0:.0f}s)")
    vrows = plays + sits
    D, DV = C.Data(base, C.opponents()), C.Data(vrows, C.opponents())
    cols, colsV = E.Cols(D), E.Cols(DV)
    today, vpred = np.full(D.n, np.nan), np.full(DV.n, np.nan)
    for s in E.TARGETS:
        for w in C.proto_weeks(s):
            test_all = (D.season == s) & (D.week == w)
            if not test_all.any():
                continue
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for pos in SKILL:
                m = E.fit_np(D, cols, train, pos, s, OM.FEATURES[pos], OM.RIDGE.get(pos, 1.0), True, None)
                if m is None:
                    continue
                test = test_all & (D.pos == pos)
                if test.any():
                    today[test] = E.predict_np(D, cols, m, test, pos)
                vt = (DV.season == s) & (DV.week == w) & (DV.pos == pos)
                if vt.any():
                    vpred[vt] = E.predict_np(DV, colsV, m, vt, pos)
    log(f"walked ({time.time() - t0:.0f}s)")
    key = lambda r: (r["season"], r["week"], r["gsis"])   # noqa: E731
    pl = {key(r): float(vpred[i]) for i, r in enumerate(plays)}
    st = {key(r): float(vpred[len(plays) + i]) for i, r in enumerate(sits)}
    td, cutv, acut = {}, defaultdict(list), defaultdict(list)
    for i, r in enumerate(base):
        if r["pos"] in SKILL and not math.isnan(today[i]):
            td[key(r)] = float(today[i])
            cutv[(r["season"], r["week"], r["pos"])].append(float(today[i]) * float(r.get("p_play") or 0.0))
            if r.get("played"):
                acut[(r["season"], r["week"], r["pos"])].append(float(r.get("actual") or 0.0))

    def nth(xs, n):
        xs = sorted(xs, reverse=True)
        return xs[min(n, len(xs)) - 1] if xs else None

    good = []
    for e in ev:
        k = (e["season"], e["week"])
        e["lead_h"], e["own"], e["sits"] = pl.get(k + (e["lead"],)), pl.get(k + (e["backup"],)), st.get(k + (e["backup"],))
        e["today"] = td.get(k + (e["backup"],))
        e["cut"] = nth(cutv[k + (e["pos"],)], CUT[e["pos"]])
        e["actual_cut"] = nth(acut[k + (e["pos"],)], CUT[e["pos"]])
        if all(e[x] is not None and not math.isnan(e[x]) for x in ("lead_h", "own", "sits")) and e["cut"] is not None:
            good.append(e)
    log(f"events with every number: {len(good)} of {len(ev)}; first games {sum(e['first'] for e in good)}")
    first = [e for e in good if e["first"]]

    # Walk-forward by season: each scored season's coefficients from the seasons before it.
    pred = {v: {} for v in ("rule07",) + FITTED + ("sits", "own", "lin_all_games")}
    coefs = defaultdict(dict)
    eid = lambda e: (e["season"], e["week"], e["team"], e["lead"])   # noqa: E731
    for pos in SKILL:
        for s in SCORED:
            test = [e for e in good if e["pos"] == pos and e["season"] == s]
            if not test:
                continue
            for form in FITTED + ("lin_all_games",):
                pool = good if form == "lin_all_games" else first
                tr = [e for e in pool if e["pos"] == pos and e["season"] < s]
                f = "lin" if form == "lin_all_games" else form
                if len(tr) < 8:
                    continue
                c = lad(design(f, tr), [e["actual"] for e in tr])
                coefs[form][f"{pos}_{s}"] = [round(float(x), 4) for x in c]
                for e, x in zip(test, predict(f, c, test)):
                    pred[form][eid(e)] = float(x)
            for e in test:
                pred["rule07"][eid(e)] = max(INHERIT * e["lead_h"], e["own"])
                pred["sits"][eid(e)] = e["sits"]
                pred["own"][eid(e)] = e["own"]
    final = {pos: [round(float(x), 3) for x in lad(design("lin", tr), [e["actual"] for e in tr])]
             for pos in SKILL if len(tr := [e for e in first if e["pos"] == pos]) >= 8}
    final_ratio = {pos: round(float(lad(design("ratio", tr), [e["actual"] for e in tr])[0]), 3)
                   for pos in SKILL if (tr := [e for e in first if e["pos"] == pos])}

    def compare(variant, rows, a="rule07"):
        rows = [e for e in rows if eid(e) in pred[variant] and eid(e) in pred[a]]
        per = {}
        for s in SCORED:
            x = [e for e in rows if e["season"] == s]
            r = paired(x, [pred[a][eid(e)] for e in x], [pred[variant][eid(e)] for e in x])
            if r:
                per[s] = r
        return per

    res = {"info": {"events": len(ev), "usable": len(good), "first": len(first),
                    "by_pos_first": {p_: sum(e["pos"] == p_ for e in first) for p_ in SKILL}},
           "final_lin": final, "final_ratio": final_ratio, "walk_coefs": coefs, "variants": {}}
    stashy = lambda e: e["own"] * 1.0 < e["cut"]            # noqa: E731  his own number under the starter cut
    for variant in FITTED + ("sits", "own", "lin_all_games"):
        out = {}
        for grp, rows in [("ALL", first)] + [(p_, [e for e in first if e["pos"] == p_]) for p_ in SKILL]:
            per = compare(variant, rows)
            sub_rows = [e for e in rows if stashy(e) and e["season"] in SCORED and eid(e) in pred[variant]]
            sub = paired(sub_rows, [pred["rule07"][eid(e)] for e in sub_rows], [pred[variant][eid(e)] for e in sub_rows])
            v = P.verdict(per, subset=sub, sound=SOUND, seasons=SCORED, registry_entry=reg.entry("if_sits", variant))
            out[grp] = {"per_season": per, "pooled": v["pooled"], "subset": sub, "adopt": v["adopt"], "path": v["path"],
                        "reasons": v.get("reasons"), "small_win": v.get("small_win"), "registry": v.get("registry")}
        res["variants"][variant] = out
    # The list's cut: of the events a rule puts at a starter's number, how many scored a usable start.
    cal = {}
    for variant in ("rule07", "lin", "ratio", "sits"):
        for p_ in SKILL:
            rows = [e for e in first if e["pos"] == p_ and e["season"] in SCORED and stashy(e) and eid(e) in pred[variant]]
            fl = [e for e in rows if pred[variant][eid(e)] >= e["cut"]]
            cal[f"{variant}_{p_}"] = {"stash_like": len(rows), "listed": len(fl),
                                      "usable": sum(e["actual"] >= e["actual_cut"] for e in fl),
                                      "usable_unlisted": sum(e["actual"] >= e["actual_cut"] for e in rows if e not in fl),
                                      "mean_pred": round(sum(pred[variant][eid(e)] for e in fl) / len(fl), 2) if fl else None,
                                      "mean_actual": round(sum(e["actual"] for e in fl) / len(fl), 2) if fl else None}
    res["list_cut"] = cal
    # Where with / without runs live: the lead listed Questionable or Doubtful on the final report.
    doubt = {}
    for p_ in SKILL + ("ALL",):
        rows = [e for e in first if (p_ == "ALL" or e["pos"] == p_) and e["season"] in SCORED and eid(e) in pred["lin"]
                and str(e.get("lead_status") or "").split()[0:1] in (["Questionable"], ["Doubtful"])]
        doubt[p_] = {v: paired(rows, [pred["rule07"][eid(e)] for e in rows], [pred[v][eid(e)] for e in rows])
                     for v in ("lin", "sits")}
    res["lead_in_doubt"] = doubt
    res["means"] = {p_: {k: round(float(np.mean([e[k] for e in first if e["pos"] == p_])), 2)
                         for k in ("actual", "lead_h", "own", "sits", "today", "lead_share", "backup_share")}
                    | {"median_actual": round(float(np.median([e["actual"] for e in first if e["pos"] == p_])), 2)}
                    for p_ in SKILL}
    for variant in res["variants"]:
        reg.record("if_sits", variant, {g: res["variants"][variant][g]["pooled"] for g in res["variants"][variant]})
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    (SCRATCH / "events_scored.json").write_text(json.dumps(
        [{**e, **{f"p_{v}": pred[v].get(eid(e)) for v in pred}} for e in good], default=str))
    log(f"wrote {OUT} ({time.time() - t0:.0f}s)")
    for variant, out in res["variants"].items():
        for grp, o in out.items():
            pz = o["pooled"]
            log(f"{variant:14s} {grp:4s} n {pz['n']:4d} mae 0.7 {pz['mae_a']} -> {pz['mae_b']} gain {pz['gain']} z {pz['z']} "
                f"adopt {o['adopt']} {o['path']} | " + " ".join(f"{s}:{d['mae_a']:.2f}/{d['mae_b']:.2f}({d['n']})"
                                                               for s, d in sorted(o["per_season"].items())))
    log("final lin", final, "ratio", final_ratio)
    log("list cut", json.dumps(cal))
    log("means", json.dumps(res["means"]))
    log("lead in doubt", json.dumps(doubt))
    from collections import Counter
    log("lead status", Counter(str(e.get("lead_status")) for e in first).most_common(8))
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "register":
        register(P.Registry(REG))
        sys.exit(0)
    sys.exit(build_rows() or 0 if cmd == "rows" else main_check() if cmd == "check" else print(__doc__) or 1)
