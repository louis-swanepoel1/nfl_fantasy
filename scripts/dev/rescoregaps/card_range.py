"""Season re-score gaps T3: the card range's live spread per position against 1.0, by season.

    PY scripts/dev/rescoregaps/card_range.py register
    PY scripts/dev/rescoregaps/card_range.py score --work <folder holding card_range_rows.json>

B is the spread main serves (data/range_spread.json, on by data/range_spread_switch.json), A is 1.0 on both sides.
The rows are the ones scripts/card_range_tune.py `rows` wrote on 23 Dec (every relevant row's p10 and p90 at every
grid spread, each from sim.fit on the weeks before his): read, not rebuilt. The loss is card_range_tune.analyse's:
pinball loss of p10 (tau 0.1) plus p90 (tau 0.9) on the mixture keys; a row under LOW_READS_P90 to play reads `lo`
for its p90. Paired, SE clustered by team-game (season, week, team). Not MAE and no pick-right: a range has no
ordering of players. Offline, numpy; writes only the gaps registry and --work. Not read by any build.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))

import numpy as np  # noqa: E402

import common as G  # noqa: E402

P = G.P
STEM, VARIANT, LOW_READS_P90 = "card_range_spread", "derived_vs_1.0", 0.2     # card_range_tune.LOW_READS_P90
SOUND = "the card's range should hold the share of results it says it does"
LIVE = json.loads((G.ROOT / "data" / "range_spread.json").read_text())["spread"]
ON = json.loads((G.ROOT / "data" / "range_spread_switch.json").read_text()).get("on") is True
POS = [p for p in ("QB", "RB", "WR", "TE", "K", "DEF") if (LIVE[p]["lo"], LIVE[p]["hi"]) != (1.0, 1.0)]


def idea(pos):
    return f"{STEM}/card_range_spread_{pos}/all"


def register():
    reg = P.Registry(G.REG)
    for pos in POS:
        if reg.entry(idea(pos), VARIANT) is None:
            reg.register(idea(pos), VARIANT, (
                f"One of the 41 not re-checkable passes, live (rule: live_not_recheckable / per_item). {pos} card "
                f"range. A = spread 1.0 on both sides (the table as fitted); B = the spread main serves, lo "
                f"{LIVE[pos]['lo']} hi {LIVE[pos]['hi']} (data/range_spread.json, switch on: {ON}). Objective, as "
                "originally registered: pinball loss of the card's p10 (tau 0.1) plus p90 (tau 0.9), mixture keys, "
                "every relevant row with a chance to play, 2021-26; not MAE, and no pick-right (a range does not "
                "order players). Rows: the saved scripts/card_range_tune.py rows of 23 Dec (p10/p90 at every grid "
                "spread from sim.fit on the weeks before each row), read not rebuilt. Targeted rows: this league's "
                "starters 2023-26. Deviation from the original pass, stated before scoring: the original verdict "
                "was nested (each season at the value earlier seasons derive, 2022-26); here the one live value "
                "is scored on every season 2021-26, so 2021-25 are the seasons it was read on. Paired, SE "
                "clustered by team-game, per season {gain,se,z,n} (gain + = B better, in loss points), seasons "
                "pooled equally, control exactly 0, verdict protocol.verdict under season-equal-r2-2026-12-24 "
                f"(2026 one season among six). Sound reason: {SOUND}. Nothing is tuned or switched."), primary=True)
    print(len(reg.entries()), "entries;", POS)


def per_season(season, cl, la, lb, m):
    out = {}
    for s in G.SEASONS:
        k = m & (season == s)
        if not k.any():
            continue
        g, se = G.cluster_mean(la[k] - lb[k], cl[k])
        z = None if se is None else (0.0 if se == 0 and g == 0 else (None if se == 0 else g / se))
        out[s] = {"gain": g, "se": se, "z": z, "n": int(k.sum()), "pct": g / float(la[k].mean()),
                  "mae_a": float(la[k].mean()), "mae_b": float(lb[k].mean())}
    return out


def score(work):
    reg = P.Registry(G.REG)
    doc = json.loads((work / "card_range_rows.json").read_text())
    grid, R = doc["grid"], doc["rows"]
    y = np.array([r["y"] for r in R], float)
    pp = np.array([r["pp"] for r in R], float)
    season = np.array([r["s"] for r in R], int)
    st = np.array([r["st"] for r in R], bool)
    posv = np.array([r["pos"] for r in R])
    _, cl = np.unique([f"{r['s']}|{r['w']}|{r['team']}" for r in R], return_inverse=True)
    P10, P90 = np.array([r["p10"] for r in R]), np.array([r["p90"] for r in R])

    def pin(q, tau):
        d = y[:, None] - q
        return np.maximum(tau * d, (tau - 1) * d)

    low = pp < LOW_READS_P90
    Llo, Lhi = pin(P10, 0.1), pin(P90, 0.9)
    Llo = Llo + np.where(low[:, None], Lhi, 0.0)
    Lhi = np.where(low[:, None], 0.0, Lhi)
    k1 = grid.index(1.0)
    la = Llo[:, k1] + Lhi[:, k1]
    out = {}
    for pos in POS:
        lb = Llo[:, grid.index(LIVE[pos]["lo"])] + Lhi[:, grid.index(LIVE[pos]["hi"])]
        m = posv == pos
        ctl = per_season(season, cl, la, la, m)
        assert len(ctl) == 6 and all(x["gain"] == 0.0 and x["se"] == 0.0 for x in ctl.values())
        per = per_season(season, cl, la, lb, m)
        assert sorted(per) == list(G.SEASONS) and all(x["z"] is not None for x in per.values())
        tper = per_season(season, cl, la, lb, m & st)
        targeted = dict(G.pooled(tper), cell="this league's starters 2023-26", rows=int((m & st).sum()),
                        seasons={s: {x: v.get(x) for x in ("gain", "se", "z", "n", "pct")} for s, v in tper.items()})
        v = P.verdict(per, subset=targeted, sound=SOUND, registry_entry=reg.entry(idea(pos), VARIANT))
        assert v["rule"] == "season-equal-r2-2026-12-24"
        res = G.result(per, targeted, v, None, float(la[m].mean()),
                       {"rows": "card_range_rows.json written by scripts/card_range_tune.py rows on 23 Dec",
                        "live": LIVE[pos], "switch_on": ON}, {
            "pos": pos, "rows": int(m.sum()), "control": 0.0, "moved": int((m & (la != lb)).sum()),
            "objective": "pinball loss of the card's p10 plus p90 (loss points; not MAE, no pick-right)",
            "deviations": ["one live value on every season 2021-26, not the nested 2022-26 walk of the original",
                           "rows are the saved 23 Dec rows, not rebuilt"]})
        G.record(reg, idea(pos), VARIANT, res)
        out[idea(pos)] = G.plain(res)
        p = res["pooled"]
        print(f"{pos} lo {LIVE[pos]['lo']} hi {LIVE[pos]['hi']}: rows {res['rows']} base loss {res['base_mae']:.4f}; "
              f"pooled {p['gain_exact']:+.5f} ({100 * p['pct_exact']:+.3f}%) z {p['z_exact']:+.2f}; z "
              + " ".join(f"{x['z']:+.2f}" for x in res["seasons"].values())
              + f"; starters n {targeted['rows']} z {targeted['z']}; W/T {v['wins_or_ties']}; block "
              f"{v['season_block']}; adopt {v['adopt']} {v['path']} {v['reasons']}")
    G.record(reg, "season_rescore_gaps", "control", {"task": "T3 card range", "exactly_zero": True,
                                                     "A_vs_A": {i: 0.0 for i in out}})
    (work / "rescore_card_range.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "register":
        register()
    else:
        score(Path(sys.argv[sys.argv.index("--work") + 1]))
