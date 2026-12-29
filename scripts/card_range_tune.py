"""Research: derive the card range's spread per position and per side on the clean pre-kickoff rows (owner,
22-23 Dec 2026: every number derived from data; reports/derivation_protocol.md; report
reports/card_range_spread.md).

The range on a card (sim.published_range) takes its p10/p25/p75/p90 from data/range_params.json, the simulator's
kind of fit on our own projection, at spread 1.0: PR 129's re-derived spreads reach the simulator only. Here the
same rows (scripts/sim_tune.py --pair: sim_fit.attach on sim_fit.pregame_projections, the chance of playing
recalibrated walk-forward) score a spread for the card: `lo` scales the results under the median (p10, p25), `hi`
those above it (p75, p90). One value a position unless a side earns its own.

  python scripts/card_range_tune.py register --work W    pre-registration (reports/registry/card_range_spread.jsonl)
  python scripts/card_range_tune.py rows     --work W    every relevant row's p10/p90 at every spread, walk-forward
  python scripts/card_range_tune.py analyse  --work W    tables (W/card_range_tables.md, W/card_range_derived.json)
  python scripts/card_range_tune.py examples --work W    the latest week's cards, switch off and on

Offline research (numpy for the analysis). Nothing live reads this file."""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402
import sim_tune as T  # noqa: E402
import status as AV  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = protocol.REGISTRY_DIR / "card_range_spread.jsonl"
# 0.60 .. 1.40 step 0.05, and half steps (0.025) from 0.80 to 1.20 (protocol section 3: refined around the optimum)
GRID = sorted({round(0.60 + 0.05 * i, 3) for i in range(17)} | {round(0.80 + 0.025 * i, 3) for i in range(17)})
SEASONS = T.PLAYER_SEASONS
MIN_CELL = 300
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
TODAY = 1.0
LOW_READS_P90 = 0.2      # under this chance of playing his p90 sits below the if-plays median: it reads `lo`
WORK = Path(".")


def register():
    reg = protocol.Registry(REGISTRY)
    grid = "0.60-1.40 step 0.05 with half steps (0.025) over 0.80-1.20; a side whose best sits on an edge extends it"
    rows = ("Rows: scripts/sim_tune.py --pair (sim_fit.attach on sim_fit.pregame_projections, reserve rows out, the "
            "chance of playing recalibrated walk-forward), relevant rows with a chance to play, 2021-26. Each row's "
            "p10/p90 from sim.fit on the weeks before his (the recipe of data/range_params.json), chance of sitting "
            "from the same fit. Paired SEs clustered by team-game. ")
    for pos in POS:
        reg.register(f"card_range_spread_{pos}", "derived_vs_1.0",
                     rows + f"Objective: pinball loss of the card's p10 (tau 0.1) plus p90 (tau 0.9), mixture keys "
                     f"(the zero for sitting included), every row. Grid {grid}. Derived value: the plateau centre "
                     "(median of grid values within 1 paired SE of the best) on 2021-25, 2026 the holdout. First "
                     "one value for both sides (`sym`); then each side alone (`lo`: the p10 loss, plus the p90 loss "
                     f"of rows under {LOW_READS_P90} to play, whose p90 sits under the median; `hi`: the other p90 "
                     "losses). A side keeps its own value only if the one-value pick costs it more than 2 paired SE "
                     "against its own pick (protocol section 2); else both sides read the one value. Verdict: sound "
                     "path against today's 1.0 on both sides: nested walk-forward (each season at the values the "
                     "seasons before it derive, the split test included) pooled 2022-26, 2026, and targeted rows = "
                     "this league's starters 2023-26, all z >= -1.")
        reg.register(f"card_range_spread_{pos}", "one_value", "Diagnostic: the same with one value for both sides "
                     "whatever the split test says.", primary=False)
        reg.register(f"card_range_spread_{pos}", "cells", "Diagnostic: cells in doubt (status.in_doubt on the row's "
                     f"status and chance) against not, and season stage W2-6 / W7-12 / W13+; minimum {MIN_CELL} rows "
                     "on 2021-25, else thin. A cell is flagged when the derived value costs it more than 2 paired SE "
                     "against its own plateau pick. Flagged cells are reported, not wired (one value a position and "
                     "side is what the reader takes).", primary=False)
        reg.register(f"card_range_spread_{pos}", "shown_bar", "Second check, the bar as the page draws it "
                     "(index.html rangeOf): a row in doubt and under 0.9 to play shows range.plays, his if-plays "
                     "p10/p90, scored on the rows that played (rows that sat have no outcome for it); every other "
                     "row shows the mixture keys. Derived against 1.0, same nesting: reported with its z; under -1 "
                     "is said in the verdict.", primary=False)
        reg.register(f"card_range_spread_{pos}", "coverage", "Diagnostic: share of results below p10 and above p90 "
                     "(target 10% each) before and after, all rows, rows not in doubt, and the shown bar. Not the "
                     "objective: a player over 10% to sit has p10 = 0 and can never fall below it.", primary=False)
    print(protocol.registry_table(REGISTRY))


# -- Rows ---------------------------------------------------------------------------------------------------------
def rows_step():
    T.WORK, T.PAIR = WORK, True
    T.patch()
    raw = SF.load_rows()
    doc = SF.pregame_projections(raw, WORK)
    reserve = SF.reserve_status()
    print("recalibrated chance:", T.recalibrate(raw, reserve), flush=True)
    listed = {(r["season"], r["week"], r.get("sleeper_id")): r.get("status") for r in raw}
    rows = SF.attach(raw, doc["proj"], reserve)
    SF.require_pregame(rows)
    starters = set()
    for s in T.LEAGUE_SEASONS:
        for w in T.season_weeks(rows, s):
            for m in T.matchups(s, w):
                starters.update((s, w, p) for p in m.get("starters") or [])
    by = defaultdict(list)
    for r in rows:
        if r["season"] in SEASONS and r["p_play"] > 0 and sim.relevant(r["pos"], r["proj"]):
            by[(r["season"], r["week"])].append(r)
    out, t0 = [], time.time()
    taus = (0.10, 0.90)
    for (s, w) in sorted(by):
        base = sim.fit(rows, s, w, ranges=True)     # the card range's season weights (sim.range_share)
        ps = [{**base, "spread": {p: k for p in sim.POSITIONS}} for k in GRID]
        ns = {pos: [sim._no_sit(p, pos) for p in ps] for pos in sim.POSITIONS}
        for r in by[(s, w)]:
            pos, proj, pp = r["pos"], r["proj"], r["p_play"]
            mix = [sim.player_quantiles(pos, proj, pp, p, taus, sits=base)["q"] for p in ps]
            ifp = [sim.player_quantiles(pos, proj, 1.0, p, taus)["q"] for p in ns[pos]]
            st = listed.get((s, w, r["sleeper_id"]))
            out.append({"s": s, "w": w, "pos": pos, "team": r["team"], "name": r.get("name"), "y": r["actual"],
                        "played": r["played"], "proj": proj, "pp": pp, "status": st,
                        "doubt": bool(AV.in_doubt(st, pp)), "st": (s, w, r["sleeper_id"]) in starters,
                        "p10": [round(q[0], 3) for q in mix], "p90": [round(q[1], 3) for q in mix],
                        "h10": [round(q[0], 3) for q in ifp], "h90": [round(q[1], 3) for q in ifp]})
        print(f"rows {s} W{w}: {len(by[(s, w)])} ({time.time() - t0:.0f}s)", flush=True)
    (WORK / "card_range_rows.json").write_text(json.dumps({"grid": GRID, "rows": out}))


# -- Analysis -----------------------------------------------------------------------------------------------------
def analyse():
    import numpy as np
    import sim_tune_analyse as A
    doc = json.loads((WORK / "card_range_rows.json").read_text())
    grid, R = doc["grid"], doc["rows"]
    K, k1 = len(grid), grid.index(TODAY)
    reg = protocol.Registry(REGISTRY)
    arr = lambda k, t=float: np.array([r[k] for r in R], t)   # noqa: E731
    y, pp, season, week = arr("y"), arr("pp"), arr("s", int), arr("w", int)
    played, doubt, starter = arr("played", bool), arr("doubt", bool), arr("st", bool)
    posv = np.array([r["pos"] for r in R])
    _, cl = np.unique([f"{r['s']}|{r['w']}|{r['team']}" for r in R], return_inverse=True)
    P10, P90, H10, H90 = (np.array([r[k] for r in R]) for k in ("p10", "p90", "h10", "h90"))

    def pin(q, tau, yy=y):
        d = yy[:, None] - q
        return np.maximum(tau * d, (tau - 1) * d)

    low = pp < LOW_READS_P90
    Llo, Lhi = pin(P10, 0.1), pin(P90, 0.9)
    Llo = Llo + np.where(low[:, None], Lhi, 0.0)
    Lhi = np.where(low[:, None], 0.0, Lhi)
    Lsym = Llo + Lhi
    # the bar as the page draws it: range.plays for a row in doubt under 0.9 to play (scored if he played)
    plays = doubt & (pp < sim.EXPECTED_P)
    shown_ok = ~plays | played
    Slo = np.where(plays[:, None], pin(H10, 0.1), pin(P10, 0.1))
    Shi = np.where(plays[:, None], pin(H90, 0.9), pin(P90, 0.9))
    S10, S90 = np.where(plays[:, None], H10, P10), np.where(plays[:, None], H90, P90)
    stage = np.array([T.stage_of(int(w)) for w in week])
    train = season < SEASONS[-1]

    def pick(L, m):
        return A.plateau(L[m], cl[m], grid)

    def derive(m):
        """(lo, hi, detail) from the rows in mask m: one value unless a side's own pick beats it by over 2 SE."""
        sym, lo, hi = pick(Lsym, m), pick(Llo, m), pick(Lhi, m)
        ks = grid.index(sym["pick"])
        out, split = {}, {}
        for name, L, own in (("lo", Llo, lo), ("hi", Lhi, hi)):
            c, se, _ = A.cl_stat(L[m, ks] - L[m, grid.index(own["pick"])], cl[m])
            split[name] = {"cost": round(c, 5), "se": round(se, 5), "own": bool(se > 0 and c > 2 * se)}
            out[name] = own["pick"] if split[name]["own"] else sym["pick"]
        return out["lo"], out["hi"], {"sym": sym, "lo": lo, "hi": hi, "split": split}

    def loss_at(lo, hi, Lo=None, Hi=None):
        Lo, Hi = (Llo if Lo is None else Lo), (Lhi if Hi is None else Hi)
        return Lo[:, grid.index(lo)] + Hi[:, grid.index(hi)]

    def zrow(d, m):
        z, mean, se, n = A.z_of(d[m], cl[m])
        return {"gain": round(mean, 5), "se": round(se, 5), "z": round(z, 2), "n": int(n)}

    def cover(m, lo, hi, q10=P10, q90=P90):
        if not m.any():
            return None
        return [round(float((y[m] < q10[m, grid.index(lo)]).mean()), 4),
                round(float((y[m] > q90[m, grid.index(hi)]).mean()), 4)]

    res, md = {}, []
    today_loss = loss_at(TODAY, TODAY)
    for pos in POS:
        pm = posv == pos
        lo, hi, det = derive(pm & train)
        one = det["sym"]["pick"]
        # nested: each season at what the seasons before it derive
        d_n, d_one, d_sh = np.zeros(len(R)), np.zeros(len(R)), np.zeros(len(R))
        use = np.zeros(len(R), bool)
        picks = {}
        for s in SEASONS[1:]:
            a, b, dd = derive(pm & (season < s))
            te = pm & (season == s)
            picks[s] = [a, b, dd["sym"]["pick"]]
            d_n[te] = (today_loss - loss_at(a, b))[te]
            d_one[te] = (today_loss - loss_at(dd["sym"]["pick"], dd["sym"]["pick"]))[te]
            d_sh[te] = (loss_at(TODAY, TODAY, Slo, Shi) - loss_at(a, b, Slo, Shi))[te]
            use |= te
        latest = use & (season == SEASONS[-1])
        sound = {"pooled": zrow(d_n, use), "latest": zrow(d_n, latest), "targeted": zrow(d_n, use & starter)}
        passes = all(v["z"] >= -1 for v in sound.values())
        one_v = {"pooled": zrow(d_one, use), "latest": zrow(d_one, latest), "targeted": zrow(d_one, use & starter)}
        shown = {"pooled": zrow(d_sh, use & shown_ok), "latest": zrow(d_sh, latest & shown_ok),
                 "in_doubt_rows": zrow(d_sh, use & shown_ok & plays)}
        boot = {n: A.boot_opt(L[pm], cl[pm], grid) for n, L in (("sym", Lsym), ("lo", Llo), ("hi", Lhi))}
        pooled = {n: pick(L, pm)["best"] for n, L in (("sym", Lsym), ("lo", Llo), ("hi", Lhi))}
        # the derived values against today on the holdout and the fit seasons (not nested: descriptive)
        fixed = today_loss - loss_at(lo, hi)
        cells = []
        for cname, cm in ([("not in doubt", ~doubt), ("in doubt", doubt)]
                          + [(n, stage == n) for n, _, _ in T.STAGES]):
            m = pm & train & cm
            n = int(m.sum())
            row = {"cell": cname, "n": n, "thin": n < MIN_CELL}
            if n >= MIN_CELL:
                for side, L, v in (("lo", Llo, lo), ("hi", Lhi, hi)):
                    pk = pick(L, m)
                    c, se, _ = A.cl_stat(L[m, grid.index(v)] - L[m, grid.index(pk["pick"])], cl[m])
                    row[side] = {"best": pk["best"], "plateau": pk["plateau"], "pick": pk["pick"],
                                 "cost": round(c, 5), "se": round(se, 5), "own": bool(se > 0 and c > 2 * se)}
                row["cover_today"], row["cover_derived"] = cover(m, TODAY, TODAY), cover(m, lo, hi)
            cells.append(row)
        cov = {}
        for nm, m in (("2021-25", pm & train), ("2026", pm & ~train), ("2021-25 not in doubt", pm & train & ~doubt),
                      ("2026 not in doubt", pm & ~train & ~doubt)):
            cov[nm] = {"n": int(m.sum()), "today": cover(m, TODAY, TODAY), "derived": cover(m, lo, hi),
                       "pinball_today": round(float(today_loss[m].mean()), 4) if m.any() else None,
                       "pinball_derived": round(float(loss_at(lo, hi)[m].mean()), 4) if m.any() else None}
        for nm, m in (("shown bar 2021-25", pm & train & shown_ok), ("shown bar 2026", pm & ~train & shown_ok),
                      ("shown bar, in doubt under 0.9, played, 2021-26", pm & plays & played)):
            cov[nm] = {"n": int(m.sum()), "today": cover(m, TODAY, TODAY, S10, S90),
                       "derived": cover(m, lo, hi, S10, S90)}
        res[pos] = {"rows": int(pm.sum()), "rows_train": int((pm & train).sum()), "low_rows": int((pm & low).sum()),
                    "derived": {"lo": lo, "hi": hi}, "one_value": one, "detail": det, "nested_picks": picks,
                    "sound": sound, "passes": passes, "one_value_sound": one_v, "shown_bar": shown, "boot": boot,
                    "pooled_best": pooled, "fixed_2026": zrow(fixed, pm & ~train), "cells": cells, "coverage": cov,
                    "curves": {"grid": grid, "sym": det["sym"]["curve"], "lo": det["lo"]["curve"],
                               "hi": det["hi"]["curve"]}}
        reg.record(f"card_range_spread_{pos}", "derived_vs_1.0",
                   {"derived": {"lo": lo, "hi": hi}, "split": det["split"], "sound": sound, "passes": passes,
                    "nested_picks": picks})
        reg.record(f"card_range_spread_{pos}", "one_value", {"value": one, "sound": one_v})
        reg.record(f"card_range_spread_{pos}", "cells", cells)
        reg.record(f"card_range_spread_{pos}", "shown_bar", shown)
        reg.record(f"card_range_spread_{pos}", "coverage", cov)
    (WORK / "card_range_derived.json").write_text(json.dumps(res, indent=1))
    md += tables(res, grid)
    (WORK / "card_range_tables.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


def tables(res, grid):
    pc = lambda c: "" if not c else f"{100 * c[0]:.1f}% / {100 * c[1]:.1f}%"   # noqa: E731
    zz = lambda v: f"{v['z']:+.1f}"                                              # noqa: E731
    rg = lambda p: f"{p[0]}-{p[1]}"                                              # noqa: E731
    md = ["### Derived values (2021-25 plateau centre; sound path nested 2022-26)", "",
          "| Pos | Rows 2021-26 | One value: best, plateau, centre | Low side: best, plateau, centre | Cost of one "
          "value (SE), own? | High side: best, plateau, centre | Cost of one value (SE), own? | **Derived lo / hi** "
          "| Pooled best 2021-26 sym / lo / hi (90% boot) | Sound path pooled / 2026 / starters z | Verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for pos, r in res.items():
        d, sp = r["detail"], r["detail"]["split"]
        side = lambda n: f"{d[n]['best']}, {rg(d[n]['plateau'])}, {d[n]['pick']}"   # noqa: E731
        cost = lambda n: f"{sp[n]['cost']:.4f} ({sp[n]['se']:.4f}), {'yes' if sp[n]['own'] else 'no'}"   # noqa: E731
        bt = " / ".join(f"{r['pooled_best'][n]} ({rg(r['boot'][n])})" for n in ("sym", "lo", "hi"))
        s = r["sound"]
        md.append(f"| {pos} | {r['rows']:,} | {side('sym')} | {side('lo')} | {cost('lo')} | {side('hi')} | "
                  f"{cost('hi')} | **{r['derived']['lo']} / {r['derived']['hi']}** | {bt} | {zz(s['pooled'])} / "
                  f"{zz(s['latest'])} / {zz(s['targeted'])} (n {s['targeted']['n']:,}) | "
                  f"{'pass' if r['passes'] else 'fail'} |")
    md += ["", "### Nested picks (lo / hi / one value) and gains against 1.0 (pinball, + = better)", "",
           "| Pos | 2022 | 2023 | 2024 | 2025 | 2026 | Nested gain pooled (SE) | 2026 gain (SE) | One value only: "
           "pooled / 2026 / starters z | Shown bar: pooled / 2026 / in-doubt rows z |", "|---|---|---|---|---|---|---|---|---|---|"]
    for pos, r in res.items():
        pk = " | ".join("{} / {} / {}".format(*r["nested_picks"][s]) for s in sorted(r["nested_picks"]))
        s, o, b = r["sound"], r["one_value_sound"], r["shown_bar"]
        md.append(f"| {pos} | {pk} | {s['pooled']['gain']:+.4f} ({s['pooled']['se']:.4f}) | "
                  f"{s['latest']['gain']:+.4f} ({s['latest']['se']:.4f}) | {zz(o['pooled'])} / {zz(o['latest'])} / "
                  f"{zz(o['targeted'])} | {zz(b['pooled'])} / {zz(b['latest'])} / {zz(b['in_doubt_rows'])} "
                  f"(n {b['in_doubt_rows']['n']:,}) |")
    md += ["", "### Coverage, below p10 / above p90 (target 10% / 10%)", "",
           "| Pos | Rows | n | Today (1.0) | Derived | Pinball today | Pinball derived |", "|---|---|---|---|---|---|---|"]
    for pos, r in res.items():
        for nm, c in r["coverage"].items():
            md.append(f"| {pos} | {nm} | {c['n']:,} | {pc(c['today'])} | {pc(c['derived'])} | "
                      f"{c.get('pinball_today') or ''} | {c.get('pinball_derived') or ''} |")
    md += ["", "### Cells (2021-25): each side's own plateau, and what the derived value costs the cell", "",
           "| Pos | Cell | Rows | Low: best, plateau | Cost of derived (SE), own? | High: best, plateau | Cost of "
           "derived (SE), own? | Below / above today | Below / above derived |", "|---|---|---|---|---|---|---|---|---|"]
    for pos, r in res.items():
        for c in r["cells"]:
            if c["thin"]:
                md.append(f"| {pos} | {c['cell']} | {c['n']:,}: thin | | | | | | |")
                continue
            f = lambda n: (f"{c[n]['best']}, {rg(c[n]['plateau'])} | {c[n]['cost']:.4f} ({c[n]['se']:.4f}), "   # noqa: E731
                           f"{'yes' if c[n]['own'] else 'no'}")
            md.append(f"| {pos} | {c['cell']} | {c['n']:,} | {f('lo')} | {f('hi')} | {pc(c['cover_today'])} | "
                      f"{pc(c['cover_derived'])} |")
    for side, title in (("sym", "both sides at one value"), ("lo", "low side"), ("hi", "high side")):
        md += ["", f"### Pinball loss by spread, 2021-25: {title}", "", "| Pos | " + " | ".join(str(g) for g in grid) + " |",
               "|---|" + "---|" * len(grid)]
        for pos, r in res.items():
            md.append(f"| {pos} | " + " | ".join(f"{v:.4f}" for v in r["curves"][side]) + " |")
    return md


# -- Examples: the latest week's cards with the switch off and on ---------------------------------------------------
def examples():
    doc = json.loads((WORK / "card_range_rows.json").read_text())
    R = doc["rows"]
    s = max(r["s"] for r in R)
    w = max(r["w"] for r in R if r["s"] == s)
    cand = json.loads(sim.RANGE_SPREAD_PATH.read_text())
    params, rp = sim.load_params(), sim.load_params(sim.RANGE_PATH)
    on = sim.apply_range_spread(rp, cand)
    print(f"### Cards, {s} Week {w} (live tables; p10 / p25 / p50 / p75 / p90)\n")
    print("| Player | Pos | Projection | To play | Off | On |\n|---|---|---|---|---|---|")
    week = [r for r in R if r["s"] == s and r["w"] == w]
    for pos in POS:
        top = sorted((r for r in week if r["pos"] == pos), key=lambda r: -r["proj"])
        pickd = top[:2] + [r for r in top[2:] if r["doubt"] and r["pp"] < sim.EXPECTED_P][:1]
        for r in pickd:
            f = lambda t: sim.published_range(pos, r["proj"], r["pp"], params, t, shown=None)   # noqa: E731
            a, b = f(rp), f(on)
            g = lambda x: " / ".join(str(x[k]) for k in ("p10", "p25", "p50", "p75", "p90")) + (   # noqa: E731
                "; plays " + " / ".join(str(x["plays"][k]) for k in ("p10", "p50", "p90")) if "plays" in x else "")
            print(f"| {r['name']} | {pos} | {r['proj']:.1f} | {100 * r['pp']:.0f}% | {g(a)} | {g(b)} |")


def main():
    global WORK
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["register", "rows", "analyse", "examples"])
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    WORK = Path(a.work)
    {"register": register, "rows": rows_step, "analyse": analyse, "examples": examples}[a.cmd]()


if __name__ == "__main__":
    main()
