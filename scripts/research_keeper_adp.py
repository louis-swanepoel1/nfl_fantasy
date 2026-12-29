"""Keepers against the experts' draft price: does a pre-draft ADP (or the experts' preseason rank)
improve our keeper projection? (offline research, numpy allowed; nothing live reads this)

    python scripts/research_keeper_adp.py --rows ROWS.json [--out reports/runs/keeper-adp/t2_results.json] [--record]

The test is pre-registered: reports/registry/keeper_adp_20261229.jsonl, idea 'keeper_adp', primary
'adp_round_linear', and its diagnostics. That text is the specification; this file scores it.

Rows: research_keeper_option.build_rows (held-out keeper projections), targets 2022-2026, K and DEF out.
    ours_par = proj - repl (replacement known before the season)      yp = points Weeks 1-14 - repl_t
A signal (ADP, or the preseason consensus rank) is joined only when it is dated before that season's first
kickoff. Scored rows are inside 1-200. Arms, per position, fitted on scored rows of EARLIER targets only:
    A  yp ~ 1 + ours_par            B  yp ~ 1 + ours_par + signal column
(under MIN_POS_ROWS earlier rows at a position: the all-position fit, both arms). 2022 is fit-only; the
scored seasons are 2023-2026, equal. d = |yp - A| - |yp - B| per row (+ = the signal helps).
Deterministic: no tree or boosted refit, one run, 0 seed arms.

--record appends each variant's result to the registry (run it once); without it nothing is written there.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import adp as ADP  # noqa: E402
import ecr_hist as EH  # noqa: E402
import keepers as K  # noqa: E402
import protocol as P  # noqa: E402
import research_keeper_option as RKO  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IDEA, PRIMARY = "keeper_adp", "adp_round_linear"
REG = P.REGISTRY_DIR / "keeper_adp_20261229.jsonl"
OUT = ROOT / "reports" / "runs" / "keeper-adp" / "t2_results.json"
TARGETS = [2022, 2023, 2024, 2025, 2026]
FIT_SEASONS = list(range(2020, 2027))
SCORED = (2023, 2024, 2025, 2026)
CURRENT = 2026
POS = ("QB", "RB", "WR", "TE")
MIN_POS_ROWS = 20          # under this many earlier rows at a position: the all-position fit (both arms)
TOP = 200
MIN_MAPPED = 0.80          # a season's top 200 must map to Sleeper ids at least this often
ROUNDS = RKO.ROUNDS        # keepable rounds 2-13
SOUND = "the market price of the pick he would cost is a real, dated fact"
GAP_BINS = (("<=0", -99, 0), ("1", 1, 1), ("2", 2, 2), ("3-4", 3, 4), ("5+", 5, 99))
ADP_VARIANTS = (PRIMARY, "adp_log", "adp_pick_value", "adp_pos_rank", "adp_only", "adp_round_lad",
                "adp_round_pooled")
ECR_VARIANTS = ("ecr_pre_round", "ecr_pre_only")


# ---------------------------------------------------------------------------
# Rows and signals
# ---------------------------------------------------------------------------
def prep(rows: list[dict]) -> list[dict]:
    """K and DEF out; ours_par and the unfloored outcome yp added."""
    out = []
    for r in rows:
        if r["pos"] not in POS:
            continue
        out.append({**r, "ours_par": r["proj"] - r["repl"], "yp": r["y"] - r["repl_t"]})
    return out


def kickoffs(games_csv: Path = ROOT / ".cache" / "games.csv") -> dict:
    with open(games_csv, newline="") as f:
        return EH.first_kickoffs(list(csv.DictReader(f)))


def sig_of(val: float, pos_rank: int, dated: str, source: str) -> dict:
    return {"val": float(val), "round": ADP.adp_round(val), "pos_rank": int(pos_rank), "dated": dated,
            "source": source}


def adp_signals(hist, ko: dict, seasons=TARGETS) -> dict:
    """{(season, sleeper id): signal} from the ADP pack, only from a snapshot dated before the season's
    first kickoff (adp.AdpHist.lookup does the date check) and only inside the top TOP."""
    out = {}
    if hist is None:
        return out
    for s in seasons:
        snap, rows = hist.by.get(int(s), (None, {}))
        seen = defaultdict(int)
        for pid, r in sorted(rows.items(), key=lambda kv: kv[1]["adp"]):
            if hist.lookup(s, pid, before=ko.get(s)) is None:
                continue
            seen[r.get("pos")] += 1
            if r["adp"] <= TOP:
                out[(s, str(pid))] = sig_of(r["adp"], seen[r.get("pos")], snap, "adp")
    return out


def adp_scorable(hist, ko: dict, seasons=TARGETS) -> tuple[bool, str]:
    """The registration's bar: a pre-draft ADP for every season, 80% of each top 200 mapped."""
    if hist is None:
        return False, "no ADP pack (data/training/adp/adp_hist.json.gz)"
    for s in seasons:
        rec = (hist.data.get("seasons") or {}).get(str(s))
        if not rec or not rec.get("rows"):
            why = hist.data.get("reason") or "the page could not be read in full"
            return False, f"no pre-draft FantasyPros PPR ADP for {s}: {why}"
        snap = rec.get("snapshot") or ""
        if not (ko.get(s) and snap[:10] < ko[s] and len(snap) == 10):
            return False, f"the {s} ADP snapshot ({snap or 'undated'}) is not dated before the first kickoff"
        head = sorted(rec["rows"], key=lambda r: r["adp"])[:TOP]      # counted here, from the rows themselves
        mapped = sum(1 for r in head if r.get("sleeper_id")) / len(head)
        if len(head) < TOP or mapped < MIN_MAPPED:
            return False, f"{s}: {len(head)} rows in the top {TOP}, {mapped:.0%} mapped (needs {MIN_MAPPED:.0%})"
    return True, ""


def ecr_signals(pre: dict, fp2sl: dict, ko: dict, seasons=TARGETS) -> tuple[dict, dict]:
    """{(season, sleeper id): signal} from the experts' preseason consensus rank ('pre' of ecr_hist): the
    overall order is every position's ecr sorted together; rank 1-TOP only; a scrape not dated before the
    season's first kickoff is not joined. Also per-season coverage of the top TOP."""
    out, cov = {}, {}
    for s in seasons:
        rec = pre.get(str(s))
        if not rec or not ko.get(s) or not rec.get("date") or not rec["date"] < ko[s]:
            cov[s] = {"joined": False, "date": (rec or {}).get("date")}
            continue
        allr = sorted(((e, pos, k) for pos, d in rec.items() if pos != "date" for k, e in d.items()),
                      key=lambda x: x[0])
        seen, top, mapped = defaultdict(int), 0, 0
        for i, (e, pos, k) in enumerate(allr):
            seen[pos] += 1
            if i + 1 > TOP:
                break
            top += 1
            pid = k if pos == "DEF" else fp2sl.get(str(k))
            mapped += 1 if pid else 0
            if pid and pos in POS:
                out[(s, str(pid))] = sig_of(i + 1, seen[pos], rec["date"], "ecr_pre")
        cov[s] = {"joined": True, "date": rec["date"], "first_kickoff": ko[s], "top": top,
                  "top_mapped": round(mapped / top, 4) if top else 0.0}
    return out, cov


def with_signal(rows: list[dict], sig: dict) -> list[dict]:
    return [{**r, "sig": sig.get((r["target"], str(r["pid"])))} for r in rows]


# ---------------------------------------------------------------------------
# Fits
# ---------------------------------------------------------------------------
def lstsq(X, y):
    return np.linalg.lstsq(np.asarray(X, float), np.asarray(y, float), rcond=None)[0]


def lad(X, y, iters: int = 300, eps: float = 1e-6):
    """Least absolute deviations by iteratively reweighted least squares (deterministic)."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    b = lstsq(X, y)
    for _ in range(iters):
        w = 1.0 / np.sqrt(np.maximum(np.abs(y - X @ b), eps))
        nb = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)[0]
        if np.max(np.abs(nb - b)) < 1e-9:
            b = nb
            break
        b = nb
    return b


def _pv(val):
    return K.pick_value(val)[0]


COL_A = lambda r: [1.0, r["ours_par"]]                                     # noqa: E731
COLS = {
    "round": lambda r: [1.0, r["ours_par"], float(r["sig"]["round"])],
    "log": lambda r: [1.0, r["ours_par"], math.log(r["sig"]["val"])],
    "pick_value": lambda r: [1.0, r["ours_par"], _pv(r["sig"]["val"])],
    "pos_rank": lambda r: [1.0, r["ours_par"], math.log(r["sig"]["pos_rank"])],
    "only": lambda r: [1.0, float(r["sig"]["round"])],
    "missing": lambda r: [1.0, r["ours_par"], float(r["sig"]["round"]) if r.get("sig") else 17.0,
                          0.0 if r.get("sig") else 1.0],
    "control": COL_A,
}
SPEC = {   # variant -> (signal source, B's columns, fit, one signal coefficient for all positions)
    PRIMARY: ("adp", "round", lstsq, False), "adp_log": ("adp", "log", lstsq, False),
    "adp_pick_value": ("adp", "pick_value", lstsq, False), "adp_pos_rank": ("adp", "pos_rank", lstsq, False),
    "adp_only": ("adp", "only", lstsq, False), "adp_round_lad": ("adp", "round", lad, False),
    "adp_round_pooled": ("adp", "round", lstsq, True),
    "ecr_pre_round": ("ecr_pre", "round", lstsq, False), "ecr_pre_only": ("ecr_pre", "only", lstsq, False),
}


def walk_forward(rows: list[dict], col_b, col_a=COL_A, fit=lstsq, scored=SCORED, one_coef: bool = False,
                 min_rows: int = MIN_POS_ROWS) -> tuple[list[dict], dict]:
    """Predictions for each scored season from fits on EARLIER targets only. Returns
    ([{row, a, b}], {season: {pos: {a, b, n_train, fit}}}). one_coef: B is one joint fit with position
    intercepts and ours_par slopes and a single coefficient on B's last column (A stays per position)."""
    preds, coefs = [], {}
    for t in scored:
        train = [r for r in rows if r["target"] < t]
        assert all(r["target"] < t for r in train)
        test = [r for r in rows if r["target"] == t]
        if not train or not test:
            continue
        coefs[t] = {}
        by = {pos: [r for r in train if r["pos"] == pos] for pos in POS}
        own = {pos: len(by[pos]) >= min_rows for pos in POS}
        joint = None
        if one_coef:
            groups = [pos for pos in POS if own[pos]] + ["other"]
            gi = lambda r: groups.index(r["pos"] if own[r["pos"]] else "other")   # noqa: E731

            def jrow(r):
                x = [0.0] * (2 * len(groups) + 1)
                x[2 * gi(r)], x[2 * gi(r) + 1], x[-1] = 1.0, r["ours_par"], col_b(r)[-1]
                return x
            joint = (fit([jrow(r) for r in train], [r["yp"] for r in train]), jrow)
        for pos in POS:
            tr = by[pos] if own[pos] else train
            ca = fit([col_a(r) for r in tr], [r["yp"] for r in tr])
            cb = joint[0] if joint else fit([col_b(r) for r in tr], [r["yp"] for r in tr])
            coefs[t][pos] = {"a": [round(float(v), 5) for v in ca], "b": [round(float(v), 5) for v in cb],
                             "n_train": len(tr), "fit": "position" if own[pos] else "all positions"}
            for r in test:
                if r["pos"] != pos:
                    continue
                a = float(np.dot(ca, col_a(r)))
                b = float(np.dot(cb, joint[1](r))) if joint else float(np.dot(cb, col_b(r)))
                preds.append({"row": r, "a": a, "b": b})
    return preds, coefs


# ---------------------------------------------------------------------------
# Scores
# ---------------------------------------------------------------------------
def stats(ea, eb) -> dict:
    """Paired comparison of two absolute-error lists (gain + = B better)."""
    n = len(ea)
    if not n:
        return {"n": 0, "gain": 0.0, "se": None, "z": None, "mae_a": None, "mae_b": None, "pct": None}
    d = np.asarray(ea, float) - np.asarray(eb, float)
    gain = float(d.mean())
    se = float(d.std(ddof=1) / math.sqrt(n)) if n > 1 else None
    z = (0.0 if gain == 0 else None) if not se else gain / se
    ma, mb = float(np.mean(ea)), float(np.mean(eb))
    return {"n": n, "gain": round(gain, 4), "se": None if se is None else round(se, 4),
            "z": None if z is None else round(z, 2), "mae_a": round(ma, 4), "mae_b": round(mb, 4),
            "pct": round(gain / ma, 4) if ma else None}


def errs(preds, floored: bool = False, a_key: str = "a"):
    f = (lambda v: max(v, 0.0)) if floored else (lambda v: v)
    y = [f(p["row"]["yp"]) for p in preds]
    a = [p["row"]["ours_par"] if a_key == "raw" else p[a_key] for p in preds]
    return ([abs(yy - f(v)) for yy, v in zip(y, a)], [abs(yy - f(p["b"])) for yy, p in zip(y, preds)])


def per_season(preds, keep=lambda p: True, **kw) -> dict:
    out = {}
    for t in sorted({p["row"]["target"] for p in preds}):
        ps = [p for p in preds if p["row"]["target"] == t and keep(p)]
        out[t] = stats(*errs(ps, **kw))
    return out


def summary(preds, keep=lambda p: True, **kw) -> dict:
    ps = per_season(preds, keep, **kw)
    return {"pooled": P.pooled(ps), "seasons": ps}


def arm_px(preds, key: str, params: dict) -> list[dict]:
    """Each prediction priced at every keepable round as research_keeper_option.priced prices a keeper,
    with the arm's prediction as the projection over replacement. key 'raw' = our projection as it is."""
    rows = [p["row"] if key == "raw" else {**p["row"], "proj": p[key], "repl": 0.0} for p in preds]
    return RKO.priced(rows, params)


def league_costs(drafts: dict | None) -> dict:
    """{(target season, pid): round he costs} from the league's draft of the season before: the round
    before the one he was drafted or kept in; a first-rounder can't be kept (None). A player not in that
    draft costs K.FA_ROUND (read by cost_of)."""
    out = {}
    for s, d in (drafts or {}).items():
        for p in d.get("picks") or []:
            rnd = int(p["round"]) - K.MINUS
            out[(int(s) + 1, str(p["player_id"]))] = rnd if rnd >= 1 else None
    return out


def cost_of(costs: dict, seasons, row: dict):
    """(round, drafted) at this league's real cost, or (None, False) where the league had no draft of
    the season before or he can't be kept."""
    t = row["target"]
    if t - 1 not in seasons:
        return None, False
    key = (t, str(row["pid"]))
    return (costs[key], True) if key in costs else (K.FA_ROUND, False)


def pick_right(pxa, pxb, at=lambda x: True) -> dict:
    """Among (row, round) pairs where the arms' keep calls differ: the share each arm gets right against
    S > 0, pooled and by season."""
    def tally(pairs):
        n = len(pairs)
        if not n:
            return {"n": 0, "a_right": None, "b_right": None}
        ar = sum((xa["value"] > 0) == (xa["S"] > 0) for xa, _ in pairs)
        return {"n": n, "a_right": round(ar / n, 4), "b_right": round((n - ar) / n, 4),
                "players": len({(xa["pid"], xa["target"]) for xa, _ in pairs})}
    pairs = [(xa, xb) for xa, xb in zip(pxa, pxb) if at(xa) and (xa["value"] > 0) != (xb["value"] > 0)]
    out = {"pooled": tally(pairs), "seasons": {}, "considered": sum(1 for xa in pxa if at(xa))}
    for t in sorted({xa["target"] for xa in pxa}):
        out["seasons"][t] = tally([q for q in pairs if q[0]["target"] == t])
    eq = [v for v in out["seasons"].values() if v["n"]]
    if eq:   # seasons counted equally
        out["equal_seasons"] = {"a_right": round(float(np.mean([v["a_right"] for v in eq])), 4),
                                "b_right": round(float(np.mean([v["b_right"] for v in eq])), 4)}
    return out


def differ_ids(pxa, pxb) -> set:
    return {(xa["pid"], xa["target"]) for xa, xb in zip(pxa, pxb) if (xa["value"] > 0) != (xb["value"] > 0)}


def calibration(px, cut: float) -> dict:
    """Possible-keeper chance (p_exact of research_keeper_option.worths) against S > 0."""
    p = np.array([RKO.worths(x)["p_exact"] for x in px])
    w = np.array([1.0 if x["S"] > 0 else 0.0 for x in px])
    up = p >= cut
    return {"n": len(px), "brier": round(float(np.mean((p - w) ** 2)), 5), "base_rate": round(float(w.mean()), 4),
            "cut": cut, "flagged": round(float(up.mean()), 4),
            "worth_above": round(float(w[up].mean()), 4) if up.any() else None,
            "worth_below": round(float(w[~up].mean()), 4) if (~up).any() else None,
            "bins": RKO.p_bins(px, "p_exact")}


def gap_table(px_raw, at=lambda x: True, round_of=lambda x: x["round"]) -> list[dict]:
    """The owner's reading: by gap = cost round - the signal's round, how often keeping at that cost was a
    good keep (S > 0), n, mean S, and our own keep call (value > 0 on our projection) beside it."""
    out = []
    xs = [x for x in px_raw if x.get("sig") and at(x)]
    for name, lo, hi in GAP_BINS:
        b = [x for x in xs if lo <= round_of(x) - x["sig"]["round"] <= hi]
        if not b:
            out.append({"gap": name, "n": 0})
            continue
        good = [x["S"] > 0 for x in b]
        keep = [x for x in b if x["value"] > 0]
        skip = [x for x in b if x["value"] <= 0]
        rate = lambda v: round(sum(x["S"] > 0 for x in v) / len(v), 4) if v else None   # noqa: E731
        out.append({"gap": name, "n": len(b), "players": len({(x["pid"], x["target"]) for x in b}),
                    "good_keep": round(sum(good) / len(b), 4), "mean_S": round(float(np.mean([x["S"] for x in b])), 2),
                    "ours_keeps": round(len(keep) / len(b), 4), "ours_keep_n": len(keep), "ours_keep_good": rate(keep),
                    "ours_pass_n": len(skip), "ours_pass_good": rate(skip),
                    "ours_right": round(sum((x["value"] > 0) == (x["S"] > 0) for x in b) / len(b), 4)})
    return out


def subset_stats(preds, ids: set) -> dict:
    ps = per_season(preds, keep=lambda p: (p["row"]["pid"], p["row"]["target"]) in ids)
    pooled = P.pooled(ps)
    return {"gain": pooled["gain"], "se": pooled["se"], "z": pooled["z"], "n": pooled["n"], "seasons": ps}


def score_variant(rows: list[dict], variant: str, params: dict) -> dict:
    """One registered variant on rows that already carry its signal: per-season and pooled miss size,
    the close-pair subset and the no-change control (asserted exactly 0)."""
    _, cols, fit, one = SPEC[variant]
    scored_rows = [r for r in rows if r.get("sig")]
    ctl, _ = walk_forward(scored_rows, COLS["control"], fit=fit)
    c = per_season(ctl)
    assert all(v["gain"] == 0 and all(p["a"] == p["b"] for p in ctl) for v in c.values()), "control is not 0"
    preds, coefs = walk_forward(scored_rows, COLS[cols], fit=fit, one_coef=one)
    ps = per_season(preds)
    pxa, pxb = arm_px(preds, "a", params), arm_px(preds, "b", params)
    sub = subset_stats(preds, differ_ids(pxa, pxb))
    return {"variant": variant, "preds": preds, "coefs": coefs, "per_season": ps, "pooled": P.pooled(ps),
            "subset": sub, "pxa": pxa, "pxb": pxb, "control": {t: v["gain"] for t, v in c.items()},
            "n_fit_only": sum(1 for r in scored_rows if r["target"] < SCORED[0]),
            "n_scored": len(preds)}


def one_line(res: dict) -> str:
    p = res["pooled"]
    won = sum(1 for d in res["per_season"].values() if P.wins_or_ties(d))
    return (f"MAE {p['mae_a']} -> {p['mae_b']} (gain {p['gain']}, z {p['z']}, {100 * (p['pct'] or 0):.2f}%), "
            f"{won} of {len(res['per_season'])} seasons won or tied, n {p['n']}")


def views(rows: list[dict], res: dict, params: dict, costs: dict, cost_seasons, sig_label: str) -> dict:
    """The registration's 'always reported beside it' tables for one scored variant."""
    preds, pxa, pxb = res["preds"], res["pxa"], res["pxb"]
    real = lambda x: cost_of(costs, cost_seasons, x)[0] == x["round"]     # noqa: E731
    drafted = lambda x: real(x) and cost_of(costs, cost_seasons, x)[1]    # noqa: E731
    out = {"signal": sig_label,
           "vs_raw_ours": summary(preds, a_key="raw"),
           "floored_outcome": summary(preds, floored=True),
           "by_position": {pos: summary(preds, keep=lambda p, pos=pos: p["row"]["pos"] == pos) for pos in POS},
           "by_model": {m: summary(preds, keep=lambda p, m=m: p["row"]["model"] == m)
                        for m in ("carryover", "prospect")},
           "pick_right": {"every_keepable_round": pick_right(pxa, pxb),
                          "league_real_costs": pick_right(pxa, pxb, at=real),
                          "league_real_costs_drafted_only": pick_right(pxa, pxb, at=drafted)},
           "possible_keeper": {"a": calibration(pxa, K.POSSIBLE_P), "b": calibration(pxb, K.POSSIBLE_P)}}
    # all rows, a missing signal read as round 17 plus a flag
    allp, _ = walk_forward(rows, COLS["missing"])
    out["all_rows_missing_flag"] = {**summary(allp), "n_missing": sum(1 for p in allp if not p["row"].get("sig"))}
    # the owner's reading: no fit, every target season with a dated signal (2022 included)
    sig_rows = [r for r in rows if r.get("sig")]
    px_raw = RKO.priced(sig_rows, params)
    raw_real = [x for x in px_raw if real(x)]
    out["owner_reading"] = {
        "note": f"gap = cost round - {sig_label} round; good keep = S > 0, S = max(points over replacement, 0) "
                "- the pick's value; 'ours' = our projection's keep call. No fit: targets 2022-2026.",
        "every_keepable_round": gap_table(px_raw),
        "every_keepable_round_by_season": {t: gap_table(px_raw, at=lambda x, t=t: x["target"] == t)
                                           for t in sorted({x["target"] for x in px_raw})},
        "league_real_costs": gap_table(raw_real),
        "league_real_costs_drafted_only": gap_table([x for x in raw_real if drafted(x)]),
        "league_real_costs_rows": {"n": len(raw_real), "drafted": sum(1 for x in raw_real if drafted(x)),
                                   "seasons": sorted({x["target"] for x in raw_real})}}
    return out


def verdict_for(res: dict, entry) -> dict:
    return P.verdict(res["per_season"], subset={k: res["subset"][k] for k in ("gain", "se", "z", "n")},
                     sound=SOUND, seasons=SCORED, current=CURRENT, registry_entry=entry)


def public(res: dict) -> dict:
    return {k: res[k] for k in ("variant", "per_season", "pooled", "subset", "control", "coefs", "n_fit_only",
                                "n_scored")}


# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=Path, default=None, help="cache of held-out rows (json)")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--record", action="store_true", help="append the results to the registry (once)")
    a = ap.parse_args(argv)
    if a.rows and a.rows.exists():
        raw = json.loads(a.rows.read_text())
    else:
        raw = RKO.build_rows(targets=TARGETS, seasons=FIT_SEASONS)
        if a.rows:
            a.rows.write_text(json.dumps(raw))
    rows = prep(raw)
    params = K.load_params()
    ko = kickoffs()
    reg = P.Registry(REG)
    try:
        import keepers_fit as KF
        dr = KF.drafts()
        costs, cost_seasons = league_costs(dr), sorted(int(s) for s in dr)
    except Exception as e:      # offline without the league cache: the real-cost tables are empty, said
        costs, cost_seasons = {}, []
        print("league drafts unavailable:", e, file=sys.stderr)
    out = {"idea": IDEA, "registry": str(REG.relative_to(ROOT)), "scored_seasons": list(SCORED),
           "fit_only": [t for t in TARGETS if t not in SCORED], "seed_arms": 0, "deterministic": True,
           "rows": {"all": len(rows), "by_target": {t: sum(r["target"] == t for r in rows) for t in TARGETS}},
           "first_kickoff": {t: ko.get(t) for t in TARGETS}, "league_cost_seasons": [s + 1 for s in cost_seasons],
           "possible_p": K.POSSIBLE_P, "variants": {}, "verdicts": {}, "views": {}}
    results = {}

    # --- ADP arms (the primary and six diagnostics)
    hist = ADP.load()
    ok, why = adp_scorable(hist, ko)
    out["adp"] = {"scorable": ok, "reason": why}
    adp_rows = with_signal(rows, adp_signals(hist, ko)) if ok else None
    for v in ADP_VARIANTS:
        if not ok:
            results[v] = {"scorable": False, "reason": why,
                          "summary": "NOT SCORABLE (nothing adopts, no substitute primary): " + why.split(": ")[0]
                          + "; the pack holds no season with 200 rows (see reason)"}
            continue
        res = score_variant(adp_rows, v, params)
        out["variants"][v] = public(res)
        results[v] = {"scorable": True, "summary": one_line(res), "pooled": res["pooled"],
                      "per_season": res["per_season"], "subset": {k: res["subset"][k] for k in ("gain", "se", "z", "n")}}
        if v == PRIMARY:
            out["views"][v] = views(adp_rows, res, params, costs, cost_seasons, "ADP")

    # --- the experts' preseason consensus rank (runs whether or not the primary is scorable)
    with gzip.open(EH.TRAINING, "rt") as f:
        pre = json.load(f)["pre"]
    sig, cov = ecr_signals(pre, EH.fp_to_sleeper(ADP._id_rows()), ko)
    out["ecr_pre"] = {"coverage": cov}
    ecr_rows = with_signal(rows, sig)
    out["rows"]["ecr_scored_by_target"] = {t: sum(1 for r in ecr_rows if r["target"] == t and r["sig"]) for t in TARGETS}
    for v in ECR_VARIANTS:
        if reg.entry(IDEA, v) is None:
            continue                       # not registered: not scored
        res = score_variant(ecr_rows, v, params)
        out["variants"][v] = public(res)
        results[v] = {"scorable": True, "summary": "preseason expert RANK, not ADP: " + one_line(res),
                      "pooled": res["pooled"], "per_season": res["per_season"],
                      "subset": {k: res["subset"][k] for k in ("gain", "se", "z", "n")}}
        if v == "ecr_pre_round":
            out["views"][v] = views(ecr_rows, res, params, costs, cost_seasons, "expert preseason rank")
            out["verdicts"]["ecr_pre_round_rule_alone_never_adoptable"] = P.verdict(
                res["per_season"], subset={k: res["subset"][k] for k in ("gain", "se", "z", "n")}, sound=SOUND,
                seasons=SCORED, current=CURRENT)

    # --- registry: results first, then the verdicts read the entries
    if a.record:
        for v, r in results.items():
            reg.record(IDEA, v, r)
        reg = P.Registry(REG)
    if ok:
        out["verdicts"][PRIMARY] = verdict_for(score_variant(adp_rows, PRIMARY, params), reg.entry(IDEA, PRIMARY))
    else:
        out["verdicts"][PRIMARY] = {"adopt": False, "path": None, "verdict": "not adopted", "scorable": False,
                                    "reason": why, "expected_realised": None}
    if "ecr_pre_round" in out["variants"]:
        r = out["variants"]["ecr_pre_round"]
        out["verdicts"]["ecr_pre_round"] = P.verdict(
            r["per_season"], subset={k: r["subset"][k] for k in ("gain", "se", "z", "n")}, sound=SOUND,
            seasons=SCORED, current=CURRENT, registry_entry=reg.entry(IDEA, "ecr_pre_round"))
    out["results"] = results
    out["recorded"] = bool(a.record)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, default=float, sort_keys=True) + "\n")
    for v, r in results.items():
        print(f"{v}: {r['summary']}")
    for k, v in out["verdicts"].items():
        print(k, "->", v.get("verdict"), v.get("path"), v.get("registry"), v.get("expected_realised"))


if __name__ == "__main__":
    main()
