"""A key teammate in doubt: the chance-weighted mix of "he plays" and "he sits" (BACKLOG plan row 4,
phase 1; BACKLOG §3 "With and without a questionable teammate", owner 3 Dec 2026). Research only:
nothing here is read by the board. Offline; numpy. Writes reports/research_teammate_doubt.json.

    python scripts/research_teammate_doubt.py rows     # rebuild every week 2020-26 (matrix.week_rows), and
                                                       # each flipped team-week twice: mate "Out" / mate plays
    python scripts/research_teammate_doubt.py check    # walk own_model rolling origin and score

Rows. matrix.week_rows (the served code, own_model.add_fields included) on every week 2020-26 from raw
data ("base"). In each graded week, a key teammate (with_without.is_key: 20%+ of his team's targets or
40%+ of its carries, spikes.team_shares, last four team games) at RB/WR/TE is flipped when he is
  doubt  in doubt on the week's final report: a Questionable or Doubtful listing and a served chance of
         playing (his row's p_play, features.PlayProbability fitted on the seasons before) strictly
         between 0 and 1 (with_without.in_doubt), or
  hurt   hurt in the game just played (returns_fit.hurt_rows, the family's own stand-in "left_early":
         he left his team's last game early and is on this week's report with an injury), the case a
         live board sees as Sleeper's left-over Out before the report rules (returns.report_pending).
Flipping re-runs week_rows with matrix.week_rows `force` (the page's with/without line,
scripts/with_without.py): {mate: "Out"} (he sits: rule 3's out_now, vacated volume, own_model's
availability-weighted and conditional shares all read him out) and {mate: None} (no listing: he plays).
Two mates in doubt on one team are flipped in rounds, one per team per round (with_without.compute):
each is judged with the other as he stands. No new feature code.

Predictions. own_model (OM.FEATURES, the served fit mode per position) fitted rolling origin 2021-26 on
the base rows (each week only from weeks before it); the same fitted model predicts the base row, the
sits row and the plays row. The fit never sees a flipped row.

Registered (reports/registry/teammate_doubt.jsonl, before any result):
  idea "mix" (primary "mix_p_play"): every RB/WR/TE row whose team has a key teammate in doubt (doubt
     flips; the mate's own row excluded) becomes today + sum over its flipped mates of
     [p (plays) + (1 - p) (sits) - today], p the mate's served p_play. Against today's number (base).
     Diagnostics: "mix_p_roles" (p = p_play_roles), "plays" (p = 1), "sits" (p = 0), "oracle" (p = 1 if
     the mate did play, else 0: uses the outcome, never adoptable; the most that knowing would gain).
  idea "hurt" (primary "hurt_mix"): rows whose team has a key teammate hurt-pending (hurt flips). The
     baseline is what a live board serves today, "sits" (Sleeper's left-over Out reaches the mates as a
     full absence); the change is the mix with the hurt family's chance that he plays this game
     (returns_fit.season_model on the seasons before, game 0: what matrix.hurt_this_week serves him).
     Diagnostics: "hurt_plays" (p = 1), "hurt_threshold" (the leak fixed with no mix: plays when the
     family's chance is 0.5 or more, else sits, as rule 3's out_now reads a chance), "hurt_today_report"
     (the base row: the final report's reading, not available to a live board before the report rules),
     "hurt_oracle" (as "oracle").
Scoring: protocol.verdict per position, rows compared on identical rows (paired, SE clustered by
team-game, seasons pooled with equal weights), absolute error against fantasy points scored; the control
(today against itself) is exactly 0, and the hand-rolled walk equals own_model_eval.walk on every row.
own_views event subsets and the player-season view are reported for each primary.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402
import status as AV  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

SCRATCH = Path(os.environ.get("TD_SCRATCH") or CACHE / "research_teammate_doubt")
OUT = Path(os.environ.get("TD_OUT") or ROOT / "reports" / "research_teammate_doubt.json")
REG = Path(os.environ.get("TD_REG") or P.REGISTRY_DIR / "teammate_doubt.jsonl")   # TD_*: smoke runs
SKILL = ("RB", "WR", "TE")
SOUND_MIX = ("A key teammate in doubt plays with a known chance; the player's expected number is the chance-"
             "weighted mix of his number with and without him, each state priced by the inputs the model already "
             "has (rule 3, vacated volume, own_model's conditional shares).")
SOUND_HURT = ("A teammate hurt in the game just played is not ruled out until the report rules; his mates should "
              "read the same chance of playing his own row reads (the hurt family), not a full absence.")


def log(*a):
    print(*a, flush=True)


def ident(r):
    return (r["season"], r["week"], r["pos"], r.get("gsis") or r.get("sleeper_id") or r.get("team"), r.get("name"))


def universe():
    import matrix as MX
    import returns_fit as RF
    return MX.Universe(RF.CacheOnly(), P.CURRENT, RF.league())


def weeks(s):
    import calibrate as C
    return C.proto_weeks(s)


# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------
def hurt_keys() -> dict:
    """{(season, week, gsis, team): body group} for the hurt family's stand-in rows (left_early)."""
    import returns_fit as RF
    rows = RF.hurt_select(RF.hurt_all_rows(), RF.HURT_DEF)
    return {(r["season"], r["week"], r["gsis"], r["team"]): r["body"] for r in rows}


def candidates(U, s, w, base, hurt) -> dict:
    """{team: [{gsis, pos, p_play, p_roles, status, kinds, key}]}: key teammates to flip, the biggest
    share first (with_without.doubts' order)."""
    import model as M
    import spikes
    import with_without as WW
    inp = U.inputs(s, w)
    d = M.Data(s, w, inp.player_weeks, inp.team_weeks, inp.snaps, inp.injuries, inp.schedule)
    shares, out = {}, defaultdict(list)
    for r in base:
        if r["pos"] not in SKILL or not r.get("gsis"):
            continue
        team = r["team"]
        if team not in shares:
            shares[team] = spikes.team_shares(d, team, w)
        tgt, car = shares[team].get(r["gsis"], (0.0, 0.0))
        if not WW.is_key(tgt, car):
            continue
        kinds = []
        if WW.in_doubt({"p_play": r.get("p_play")}, r.get("status")):
            kinds.append("doubt")
        if (s, w, r["gsis"], team) in hurt:
            kinds.append("hurt")
        if kinds:
            out[team].append({"gsis": r["gsis"], "name": r["name"], "pos": r["pos"], "p_play": r.get("p_play"),
                              "p_roles": r.get("p_play_roles", r.get("p_play")), "status": r.get("status"),
                              "kinds": kinds, "body": hurt.get((s, w, r["gsis"], team)),
                              "key": max(tgt / WW.TGT_KEY, car / WW.CAR_KEY)})
    for t in out:
        out[t].sort(key=lambda m: (-m["key"], m["gsis"]))
    return dict(out)


def build_rows(seasons=range(P.FIRST_SEASON, P.CURRENT + 1)):
    import matrix as MX
    U = universe()
    hurt = hurt_keys()
    SCRATCH.mkdir(parents=True, exist_ok=True)
    for s in seasons:
        for w in weeks(s):
            p = SCRATCH / f"rows_{s}_{w:02d}.json.gz"
            if p.exists():
                continue
            t = time.time()
            base = MX.week_rows(U, s, w)
            flips = []
            cand = candidates(U, s, w, base, hurt) if s >= P.FIRST_SCORED else {}
            for k in range(max((len(v) for v in cand.values()), default=0)):
                flip = {t_: ms[k] for t_, ms in cand.items() if len(ms) > k}
                sits = MX.week_rows(U, s, w, force={m["gsis"]: "Out" for m in flip.values()})
                plays = MX.week_rows(U, s, w, force={m["gsis"]: None for m in flip.values()})
                for team, m in flip.items():
                    flips.append({"round": k, "team": team, "mate": m,
                                  "sits": [r for r in sits if r.get("team") == team and r["pos"] in SKILL + ("QB",)],
                                  "plays": [r for r in plays if r.get("team") == team and r["pos"] in SKILL + ("QB",)]})
            p.write_bytes(gzip.compress(json.dumps({"base": base, "flips": flips}).encode(), 3))
            log(f"{s} W{w}: {len(base)} rows, {len(flips)} flips ({time.time() - t:.0f}s)")


def load():
    base, flips = [], []
    for p in sorted(SCRATCH.glob("rows_*.json.gz")):
        x = json.loads(gzip.decompress(p.read_bytes()))
        base.extend(x["base"])
        flips.extend(x["flips"])
    return base, flips


# ---------------------------------------------------------------------------
# Check
# ---------------------------------------------------------------------------
def family_chance(flips) -> dict:
    """{(season, week, gsis, team): the hurt family's chance he plays game 0}, fitted on the seasons
    before (returns_fit.season_model), as matrix.hurt_this_week serves it."""
    import returns_fit as RF
    rows = RF.hurt_select(RF.hurt_all_rows(), RF.HURT_DEF)
    by_s = {}
    out = {}
    for f in flips:
        m = f["mate"]
        if "hurt" not in m["kinds"]:
            continue
        s, w = f["sits"][0]["season"], f["sits"][0]["week"]
        if s not in by_s:
            by_s[s] = RF.season_model(rows, s)
        st = RF.hurt_state({"pos": m["pos"], "body": m["body"]})
        out[(s, w, m["gsis"], f["team"])] = float(by_s[s].curve(st)[0])
    return out


def main_check():
    import numpy as np

    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    import own_views as V
    from protocol import Registry

    t0 = time.time()
    reg = Registry(REG)
    for idea, prim, diags, spec in (
            ("mix", "mix_p_play", ("mix_p_roles", "plays", "sits", "oracle"),
             "rows with a key teammate in doubt (Q/D, 0<p<1): today + sum p*plays + (1-p)*sits - today, p = his p_play"),
            ("hurt", "hurt_mix", ("hurt_plays", "hurt_threshold", "hurt_today_report", "hurt_oracle"),
             "rows with a key teammate hurt-pending: baseline sits (live today), change p_family*plays + (1-p)*sits")):
        if reg.primary(idea) is None:
            reg.register(idea, prim, spec, primary=True)
            for dname in diags:
                reg.register(idea, dname, "diagnostic", primary=False)

    base, flips = load()
    log(f"rows {len(base)}, flips {len(flips)} ({time.time() - t0:.0f}s)")
    D = C.Data(base, C.opponents())
    cols = E.Cols(D)
    bidx = {}
    for i, r in enumerate(base):
        bidx.setdefault(ident(r), i)

    # Variant rows: sits and plays of every flip, one Data.
    vrows, vmap = [], []          # vmap[j] = (flip index, "sits"|"plays", base index)
    for fi, f in enumerate(flips):
        for side in ("sits", "plays"):
            for r in f[side]:
                i = bidx.get(ident(r))
                if i is None or r["pos"] not in SKILL or r.get("gsis") == f["mate"]["gsis"]:
                    continue
                vrows.append(r)
                vmap.append((fi, side, i))
    DV = C.Data(vrows, C.opponents())
    colsV = E.Cols(DV)
    log(f"variant rows {len(vrows)}")

    # Rolling-origin walk: fit on base rows, predict base and variant rows with the same model.
    today = np.full(D.n, np.nan)
    vpred = np.full(DV.n, np.nan)
    for s in E.TARGETS:
        for w in C.proto_weeks(s):
            test_all = D.graded & (D.season == s) & (D.week == w)
            if not test_all.any():
                continue
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for pos in SKILL:
                test = test_all & (D.pos == pos)
                if not test.any():
                    continue
                m = E.fit_np(D, cols, train, pos, s, OM.FEATURES[pos], OM.RIDGE.get(pos, 1.0), True, None)
                if m is None:
                    continue
                today[test] = E.predict_np(D, cols, m, test, pos)
                vt = (DV.season == s) & (DV.week == w) & (DV.pos == pos)
                if vt.any():
                    vpred[vt] = E.predict_np(DV, colsV, m, vt, pos)
    ref = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=SKILL)
    same = bool(np.array_equal(np.nan_to_num(ref, nan=-9e9), np.nan_to_num(today, nan=-9e9)))
    log(f"walked ({time.time() - t0:.0f}s); equals own_model_eval.walk: {same}")

    # Per base row, per flip: (sits, plays)
    pair = defaultdict(dict)      # (base i, flip fi) -> {"sits": v, "plays": v}
    for j, (fi, side, i) in enumerate(vmap):
        pair[(i, fi)][side] = vpred[j]
    fam = family_chance(flips)
    for f in flips:      # did the mate play (the outcome; the oracle diagnostics only)
        r0 = f["sits"][0]
        j = bidx.get((r0["season"], r0["week"], f["mate"]["pos"], f["mate"]["gsis"], f["mate"]["name"]))
        f["mate_played"] = bool(j is not None and base[j].get("played"))

    def build(kind, pfn):
        """today with each targeted row moved by its flips of `kind`: today + sum over its mates of
        [p plays + (1 - p) sits - today], p = pfn(flip)."""
        pred, mask = today.copy(), np.zeros(D.n, bool)
        for (i, fi), v in pair.items():
            f = flips[fi]
            if kind not in f["mate"]["kinds"] or "sits" not in v or "plays" not in v or np.isnan(today[i]):
                continue
            p = pfn(f)
            mask[i] = True
            pred[i] += p * v["plays"] + (1 - p) * v["sits"] - today[i]
        return pred, mask, None

    # --- idea "mix": doubt flips, against today's number
    res = {"protocol": __doc__.strip().split("\n\n")[1:4], "info": {"rows": len(base), "flips": len(flips),
           "variant_rows": len(vrows), "walk_equals_own_model_eval": same}}
    p_play = lambda f: float(f["mate"]["p_play"])                  # noqa: E731
    p_roles = lambda f: float(f["mate"]["p_roles"])                # noqa: E731
    preds = {}
    for name, fn in (("mix_p_play", p_play), ("mix_p_roles", p_roles), ("plays", lambda f: 1.0),
                     ("sits", lambda f: 0.0), ("oracle", lambda f: 1.0 if f["mate_played"] else 0.0)):
        preds[name], mask_doubt, _ = build("doubt", fn)
    # where today sits relative to the two states (doubt rows)
    pos_of = {}
    for (i, fi), v in pair.items():
        if "doubt" in flips[fi]["mate"]["kinds"] and "sits" in v and "plays" in v and not np.isnan(today[i]):
            pos_of.setdefault(i, []).append((today[i] - v["plays"], v["sits"] - v["plays"], flips[fi]["mate"]))
    gaps = [g for x in pos_of.values() for (_, g, _) in x]
    near = [abs(a) < 0.05 for x in pos_of.values() for (a, _, _) in x]
    near_s = [abs(a - g) < 0.05 for x in pos_of.values() for (a, g, _) in x]
    res["info"]["doubt"] = {"rows": int(mask_doubt.sum()), "flips": sum("doubt" in f["mate"]["kinds"] for f in flips),
                            "mean_sits_minus_plays": float(np.mean(gaps)) if gaps else None,
                            "share_gap_over_1pt": float(np.mean([abs(g) >= 1 for g in gaps])) if gaps else None,
                            "today_equals_plays": float(np.mean(near)) if near else None,
                            "today_equals_sits": float(np.mean(near_s)) if near_s else None,
                            "mate_played": float(np.mean([f["mate_played"] for f in flips if "doubt" in f["mate"]["kinds"]])),
                            "mate_p_play_mean": float(np.mean([f["mate"]["p_play"] for f in flips if "doubt" in f["mate"]["kinds"]]))}
    for st in ("Questionable", "Doubtful"):
        sub = [(a, g) for x in pos_of.values() for (a, g, m) in x if AV.category(m["status"]) == AV.category(st)]
        res["info"]["doubt"][st] = {"n": len(sub), "today_minus_plays": float(np.mean([a for a, _ in sub])) if sub else None,
                                    "sits_minus_plays": float(np.mean([g for _, g in sub])) if sub else None}

    lab_ev = {k: np.array([V.events(r)[k] for r in base]) for k in V.EVENTS}
    keyarr = [r.get("gsis") or r.get("sleeper_id") or r.get("name") for r in base]

    def items(a, b):
        m = D.graded & np.isin(D.season, E.TARGETS) & np.isin(D.pos, SKILL)
        out = []
        for i in np.where(m)[0]:
            if np.isnan(a[i]) or np.isnan(b[i]):
                continue
            out.append({"key": keyarr[i], "name": base[i].get("name"), "season": int(D.season[i]),
                        "week": int(D.week[i]), "actual": float(D.actual[i]), "a": float(a[i]), "b": float(b[i])})
        return out

    def score(a, b, target, sound, idea, name, primary):
        out = {}
        scored = D.graded & np.isin(D.season, E.TARGETS)
        for pos in SKILL + ("ALL",):
            tab = E.by_pos_season(D, a, b, positions=SKILL)[pos]
            pm = (D.pos == pos) if pos != "ALL" else np.isin(D.pos, SKILL)
            sub = C.compare(D, a, b, scored & pm & target)
            v = P.verdict(tab["seasons"], sub, sound)
            out[pos] = {"pooled": tab["pooled"],
                        "seasons": {int(Y): {k: d.get(k) for k in ("n", "gain", "se", "z", "pct")}
                                    for Y, d in tab["seasons"].items()},
                        "targeted": sub, "targeted_2026": C.compare(D, a, b, scored & pm & target & (D.season == P.CURRENT)),
                        "verdict": {k: v[k] for k in ("adopt", "path", "two_se", "reasons", "wins_or_ties")}}
        if primary:
            out["events"] = {k: {pos: C.compare(D, a, b, scored & ((D.pos == pos) if pos != "ALL" else np.isin(D.pos, SKILL)) & msk)
                                 for pos in SKILL + ("ALL",)} for k, msk in lab_ev.items()}
            out["events_targeted"] = {k: C.compare(D, a, b, scored & np.isin(D.pos, SKILL) & msk & target)
                                      for k, msk in lab_ev.items()}
            ps = V.player_season_view(items(a, b), "a", "b")
            out["player_season"] = {side: {k: ps[side].get(k) for k in ("n", "late_gain", "late_se", "late_z")}
                                    for side in ("over", "under") if isinstance(ps.get(side), dict)}
        reg.record(idea, name, {p: out[p]["verdict"] | {"pooled_z": out[p]["pooled"].get("z"),
                                                       "pooled_pct": out[p]["pooled"].get("pct")} for p in SKILL + ("ALL",)})
        return out

    ctl = E.by_pos_season(D, today, today.copy(), positions=SKILL)
    res["info"]["control_zero"] = all(not (ctl[p]["pooled"].get("gain") or 0) for p in SKILL + ("ALL",))
    log("control zero", res["info"]["control_zero"], json.dumps(res["info"]["doubt"]))
    res["mix"] = {}
    for name in ("mix_p_play", "mix_p_roles", "plays", "sits", "oracle"):
        res["mix"][name] = score(today, preds[name], mask_doubt, SOUND_MIX, "mix", name, name == "mix_p_play")
        log(line(name, res["mix"][name]))

    # --- idea "hurt": hurt flips; baseline = sits (live today), change = mix with the family's chance
    hurt_flips = [f for f in flips if "hurt" in f["mate"]["kinds"]]
    def pf(f):  # noqa: E306
        return fam[(f["sits"][0]["season"], f["sits"][0]["week"], f["mate"]["gsis"], f["team"])]
    sits_b = today.copy()
    mix_h = today.copy()
    plays_h = today.copy()
    mask_h = np.zeros(D.n, bool)
    acc = defaultdict(lambda: [0.0, 0.0, 0.0, 0])
    thr, orc = defaultdict(float), defaultdict(float)
    thr_h, orc_h = today.copy(), today.copy()
    for (i, fi), v in pair.items():
        f = flips[fi]
        if "hurt" not in f["mate"]["kinds"] or "sits" not in v or "plays" not in v or np.isnan(today[i]):
            continue
        p = pf(f)
        a = acc[i]
        thr[i] += (v["plays"] if p >= AV.OUT_NOW_P else v["sits"]) - today[i]
        orc[i] += (v["plays"] if f["mate_played"] else v["sits"]) - today[i]
        a[0] += v["sits"] - today[i]
        a[1] += p * v["plays"] + (1 - p) * v["sits"] - today[i]
        a[2] += v["plays"] - today[i]
        a[3] += 1
    for i, a in acc.items():
        mask_h[i] = True
        sits_b[i] = today[i] + a[0]
        mix_h[i] = today[i] + a[1]
        plays_h[i] = today[i] + a[2]
        thr_h[i] = today[i] + thr[i]
        orc_h[i] = today[i] + orc[i]
    fp = [pf(f) for f in hurt_flips]
    res["info"]["hurt"] = {"rows": int(mask_h.sum()), "flips": len(hurt_flips),
                           "family_p_mean": float(np.mean(fp)) if fp else None,
                           "also_doubt": sum("doubt" in f["mate"]["kinds"] for f in hurt_flips),
                           "mate_played": float(np.mean([f["mate_played"] for f in hurt_flips])) if hurt_flips else None}
    st_count = defaultdict(int)
    for f in hurt_flips:
        st_count[AV.category(f["mate"]["status"]) or "none"] += 1
    res["info"]["hurt"]["final_status"] = dict(st_count)
    log("hurt", json.dumps(res["info"]["hurt"]))
    res["hurt"] = {}
    for name, b in (("hurt_mix", mix_h), ("hurt_plays", plays_h), ("hurt_threshold", thr_h),
                    ("hurt_today_report", today), ("hurt_oracle", orc_h)):
        res["hurt"][name] = score(sits_b, b, mask_h, SOUND_HURT, "hurt", name, name == "hurt_mix")
        log(line(name, res["hurt"][name]))
    OUT.write_text(json.dumps(E._clean(res), indent=1, default=str) + "\n")
    log(f"wrote {OUT} ({time.time() - t0:.0f}s)")


def line(name, r):
    out = []
    for p in SKILL + ("ALL",):
        d = r[p]
        pl, t = d["pooled"], d["targeted"]
        out.append(f"{p} {100 * (pl.get('pct') or 0):+.2f}% z {pl.get('z')} 26:{100 * (d['seasons'].get(P.CURRENT, {}).get('pct') or 0):+.2f}"
                   f"({d['seasons'].get(P.CURRENT, {}).get('z')}) tgt n{t.get('n')} {100 * (t.get('pct') or 0):+.2f}% z {t.get('z')}"
                   f" W/T {d['verdict']['wins_or_ties']} {d['verdict']['path'] or '-'}")
    return f"{name:18s} " + " | ".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("rows", "check"))
    ap.add_argument("--seasons", default=None, help="e.g. 2024-2026 (rows)")
    a = ap.parse_args()
    if a.cmd == "rows":
        seasons = range(P.FIRST_SEASON, P.CURRENT + 1)
        if a.seasons:
            x, _, y = a.seasons.partition("-")
            seasons = range(int(x), int(y or x) + 1)
        build_rows(seasons)
    else:
        main_check()


if __name__ == "__main__":
    main()
