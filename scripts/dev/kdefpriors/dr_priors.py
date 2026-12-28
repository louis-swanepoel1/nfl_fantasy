"""Task 2 of the K/DEF priors job: scripts/def_rates.py's season weight and shrink.

    python scripts/dev/kdefpriors/dr_priors.py register | refine | score

READERS. No build reads these values. fs_facts_game.py (the Blend feature store's def_game fact) reads only
def_rates.GF and def_rates.aggregate: raw per-game counts, no window, no weight, no shrink. The windowed, shrunk
rates (DefRates.features) are read by research_matchup.py alone (research). def_rates.SEASON_WEIGHT (1.0, 0.5) is
read by nothing at all: the weight in use is DefRates.window's default prev_w = 0.5, and the shrink is
DefRates.features' default k = 3.0 games of league-average evidence (RATES itself holds no shrink values).
So both are scored on the module's own outcome, the registered rule: the MAE of next-game allowed rates.

THE PREDICTION: for a defense's game (s, w), each of def_rates.RATES is predicted by the shrunk window rate before
the game, (window numerator + k x league numerator per game) / (window denominator + k x league denominator per
game), the window being DefRates.window(team, s, w, n = 8, prev_w); the actual is the game's own numerator /
denominator (skipped when the denominator is 0). A row's loss = the mean over the rates of |actual - predicted| /
that rate's MAE under today's values. Rows: defense games of the seasons whose aggregate is cached and that have
a cached season before them (the league rate reads last season), week 2+. Research only (numpy).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import mod_score as MS  # noqa: E402

KD = MS.KD
sys.path.insert(0, str(KD.ROOT / "scripts"))
import def_rates as DR  # noqa: E402

CONSTS = {
    "SEASON_WEIGHT": {"today": 0.5, "grid": [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 1.0], "kind": "lin", "lo": 0.0, "hi": 1.0,
                      "what": "weight of last season's games in a defense's window (DefRates.window prev_w; the module "
                              "constant SEASON_WEIGHT (1.0, 0.5) states it but no code reads it)"},
    "SHRINK_K": {"today": 3.0, "grid": [0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0], "kind": "geo", "lo": 0.01, "hi": 1000.0,
                 "what": "games of league-average evidence added to every rate (DefRates.features k)"},
}
N = 8


def idea(c):
    return f"kdef_priors.def_rates.{c}"


def spec(c):
    k = CONSTS[c]
    return (f"def_rates {c} ({k['what']}), today {k['today']}. Grid round 1: {k['grid']}; round 2 (registered when "
            "added): the half step either side of the round-1 optimum and one step past an edge it lands on (unless "
            "the stated bound). READERS: none in a build (fs_facts_game reads only raw per-game counts through "
            "def_rates.aggregate; the windowed rates are research_matchup.py's). OBJECTIVE (the registered rule for "
            "def_rates: MAE of next-game allowed rates): for each defense game (week 2+) of the seasons with a cached "
            "aggregate and a cached season before, each of def_rates.RATES predicted by the shrunk window rate "
            "before the game (n = 8 games, prev_w, k) against the game's own rate; a row's loss = the mean over the "
            "rates of |actual - predicted| / that rate's MAE under today's values (dr_priors.py). PRIMARY nested_wf: "
            "season Y reads the grid value with the lowest loss, seasons at equal weight, over the scored seasons "
            "before Y; the first reads today's; ties nearest today's, then the lower. Today's value is the control "
            "and scores exactly 0. Paired by defense game, SE clustered by game, per season and pooled at equal "
            "season weight; every scored season is 2021 or later (in the season check). Verdict: protocol.verdict, "
            "sound path with protocol.season_check; pooled z >= -1, targeted z >= -1; targeted rows = weeks 2-8 for "
            "SEASON_WEIGHT (the window still holds last season's games) and all rows for SHRINK_K. Pick-right does "
            "not apply. Three readings: nested pick for 2027, pooled optimum with a game bootstrap 95% interval "
            "(1,000, seed 20261228), plateau centre. Nothing is wired for def_rates whatever the result (no build "
            "reads it). Diagnostics: every grid value fixed; cells (week bands); six_season_only = the primary; "
            "predict_only not applicable (nothing is fitted).")


class Lab:
    def __init__(self):
        from sources import CACHE
        self.dr = DR.load(CACHE, range(2020, 2027))            # cached aggregates only: nothing is written
        have = sorted({s for xs in self.dr.by_def.values() for s, _, _ in xs})
        self.seasons = [s for s in have if s - 1 in have]
        self.keys = [(s, w, t, v) for t, xs in sorted(self.dr.by_def.items()) for s, w, v in xs if s in self.seasons and w >= 2]
        opp = {}
        for off, xs in self.dr.by_off.items():
            for s, w, v in xs:
                opp[id(v)] = off
        self.season = np.array([k[0] for k in self.keys])
        self.week = np.array([k[1] for k in self.keys])
        self.cl = np.array([f"{s}-{w}-{'-'.join(sorted((t, opp.get(id(v), '?'))))}" for s, w, t, v in self.keys])
        self.names = list(DR.RATES)
        self.scale = np.nanmean(self.errors(0.5, 3.0), axis=0)
        KD.log("dr lab: seasons", have, "scored", self.seasons, "rows", len(self.keys))

    def errors(self, prev_w, k) -> np.ndarray:
        gi, out = DR.GI, np.full((len(self.keys), len(self.names)), np.nan)
        for i, (s, w, t, v) in enumerate(self.keys):
            lg = self.dr.league(s, w)
            tot, _ = self.dr.window(t, s, w, N, "def", prev_w=prev_w)
            for j, (name, (a, b, _)) in enumerate(DR.RATES.items()):
                den = 1.0 if b == "games" else v[gi[b]]
                la, lb = lg[gi[a]], lg[gi[b]]
                if not den or lb <= 0:
                    continue
                out[i, j] = abs(v[gi[a]] / den - (tot[gi[a]] + k * la) / (tot[gi[b]] + k * lb))
        return out

    def losses(self, c):
        g = MS.full_grid(idea(c), CONSTS[c]["grid"])
        E = {v: (self.errors(v, 3.0) if c == "SEASON_WEIGHT" else self.errors(0.5, v)) for v in g}
        L = {v: np.nanmean(e / self.scale, axis=1) for v, e in E.items()}
        return L


def register():
    for c, k in CONSTS.items():
        MS.register(idea(c), spec(c), MS.full_grid(idea(c), k["grid"]), k["today"])


def refine(lab):
    for c, k in CONSTS.items():
        L = lab.losses(c)
        ok = ~np.isnan(L[k["today"]])
        b = MS.best(L, lab.season, lab.seasons, k["today"], ok)
        KD.log(c, "round-1 optimum", b, "adds", MS.round2(idea(c), list(L), b, k["kind"], k["lo"], k["hi"]))
    register()


def score(lab, record=True):
    out = {}
    for c, k in CONSTS.items():
        L = lab.losses(c)
        tgt = (lab.week <= 8) if c == "SEASON_WEIGHT" else np.ones(len(lab.keys), bool)
        out[c] = MS.derive(idea(c), L, k["today"], lab.season, lab.week, lab.cl, tgt, KD.SOUND, record=record,
                           notes={"what": k["what"], "seasons_cached": lab.seasons, "rates": len(lab.names)},
                           extra_diag={"predict_only": {"not_applicable": "nothing is fitted: a window rate"}})
    MS.save("def_rates", out)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    else:
        lab = Lab()
        refine(lab) if cmd == "refine" else score(lab, record="--no-record" not in sys.argv)
