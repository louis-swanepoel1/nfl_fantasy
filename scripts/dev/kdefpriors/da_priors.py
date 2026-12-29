"""Task 2 of the K/DEF priors job: scripts/def_absences.py's K_SHRINK (db, att), CLIP, P_OFF_DEFAULT, DEF_GAMES.

    python scripts/dev/kdefpriors/da_priors.py register | refine | score

No served K/DEF number reads def_absences (qb_proj.ABS_EXP = 0; its multipliers are the QB-vs-defense card and its
shares are def_components' d_rush / d_cov / ol_out, a display card), so each constant is scored on the module's own
outcome, the registered rule: the MAE of the outcome counts its multiplier predicts. Research only (numpy).

THE PREDICTION (the module's own model, def_absences.fit_effects' expectation x multipliers): for a defense's game
(s, w), for each rate outcome (sack, prs, scr per dropback; yds, td, int per attempt)
    count = denominator x window rate of the defense x window rate of the offence / league rate   (_window_rate:
            the last DEF_GAMES games, shrunk by K_SHRINK)     x  multipliers(state, effects)[outcome]  (CLIP)
and for points allowed: the offence's implied total x multipliers[pts]. state = Absences.state (who is out: the
DEF_GAMES window, the off-report chance with its P_OFF_DEFAULT prior); effects = fit_effects_fe for the game's
season, fitted on earlier seasons only (the estimate the module uses; it reads none of the five constants).
A row's loss = the mean over the seven outcomes of |actual - predicted| / that outcome's MAE under today's
constants over all scored rows (a fixed scale, so no outcome dominates). Rows: defense games 2021-26, week 2+,
with a state of 3+ games (2020 is the first season of the cached inputs, so it only trains: no pooled-only season).
Targeted rows: games where today's state names a key player out or gone (the card's own list: state['out'] or
state['gone'], a 10%+ share of pressures or sacks or 15%+ of coverage snaps).
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import mod_score as MS  # noqa: E402

KD = MS.KD
sys.path.insert(0, str(KD.ROOT / "scripts"))
import def_absences as DA  # noqa: E402

CURRENT = 2026
SOUND = KD.SOUND
CONSTS = {
    "K_SHRINK.db": {"today": 400.0, "grid": [50.0, 100.0, 200.0, 400.0, 800.0, 1600.0, 3200.0], "kind": "geo", "lo": 1.0, "hi": 1e6,
                    "what": "dropbacks of league-average evidence in a window rate per dropback (sack, pressure, scramble)"},
    "K_SHRINK.att": {"today": 340.0, "grid": [42.5, 85.0, 170.0, 340.0, 680.0, 1360.0, 2720.0], "kind": "geo", "lo": 1.0, "hi": 1e6,
                     "what": "attempts of league-average evidence in a window rate per attempt (yards, TD, INT)"},
    "CLIP": {"today": 0.25, "grid": [0.0, 0.05, 0.1, 0.15, 0.25, 0.35, 0.5, 1.0], "kind": "lin", "lo": 0.0, "hi": 1.0,
             "what": "half-width of the multiplier's clip, (1 - h, 1 + h) (0 = no adjustment for absences, the bound)"},
    "P_OFF_DEFAULT": {"today": 0.85, "grid": [0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0], "kind": "lin", "lo": 0.0, "hi": 1.0,
                      "what": "prior (10 pseudo-cases) for the chance a defender who missed the last game off the report misses this one"},
    "DEF_GAMES": {"today": 8, "grid": [4, 6, 8, 10, 12, 16, 24], "kind": "int", "lo": 1, "hi": 34,
                  "what": "the defense's games looked back on (this season and last; 34 = all of them, the bound)"},
}


def idea(c):
    return f"kdef_priors.def_absences.{c}"


def spec(c):
    k = CONSTS[c]
    return (f"def_absences.{c} ({k['what']}), today {k['today']}. Grid round 1: {k['grid']}; round 2 (registered when "
            "added): the half step either side of the round-1 optimum and one step past an edge it lands on (unless "
            "the stated bound). READERS: no served K/DEF number (qb_proj.ABS_EXP = 0): the QB-vs-defense card and "
            "def_components' display card. OBJECTIVE (the registered rule for def_absences: MAE of the outcome rates "
            "its multiplier predicts): for each defense game 2021-26 (week 2+, a state of 3+ games) the module's own "
            "prediction of the seven OUTCOMES, count = denominator x shrunk window rate of the defense x of the "
            "offence / league (def_absences._window_rate) x multipliers(Absences.state, fit_effects_fe fitted on "
            "earlier seasons only), points allowed = implied total x multiplier; a row's loss = the mean over the "
            "seven outcomes of |actual - predicted| / that outcome's MAE under today's constants (da_priors.py). "
            "PRIMARY nested_wf: season Y reads the grid value with the lowest loss, seasons at equal weight, over the "
            "scored seasons before Y; 2021 reads today's; ties nearest today's, then the lower. Today's value is the "
            "control and scores exactly 0. Paired by defense game, SE clustered by game, per season and pooled at "
            "equal season weight; 2021-26 all in the season check (the cached inputs start in 2020: no pooled-only "
            "season). Verdict: protocol.verdict, sound path with protocol.season_check; pooled z >= -1, targeted z >= "
            "-1; targeted rows = games where today's state names a key player out or gone (state['out'] or state['gone']: a 10%+ share of pressures or sacks, 15%+ of coverage snaps). Pick-right on close pairs does not apply "
            "(no players are ranked). Three readings: nested pick for 2027, pooled optimum with a game bootstrap 95% "
            "interval (1,000, seed 20261228), plateau centre. DERIVED-OFF only if the primary passes and the 2027 "
            "pick is not today's. Diagnostics: every grid value fixed; cells (week bands; a key player out against "
            "none; 300+ rows and 2 SE to keep an own value); six_season_only = the primary; predict_only not "
            "applicable (the effects are fitted without the constant); per-outcome MAE in the notes.")


class Lab:
    def __init__(self):
        import qb_context_eval as QE
        from sources import CACHE, FIRST_SEASON
        f = QE.readonly_fetcher()
        sched = f.schedule_all()
        yrs = range(FIRST_SEASON, CURRENT + 1)
        self.absn = DA.Absences({s: DA.load_season(f, s, CURRENT) for s in yrs}, sched)
        pbp = {s: json.loads((CACHE / f"qbproj_pbp_{s}.json").read_text()) for s in yrs}
        self.outc = DA.team_outcomes(pbp, self.absn, sched)
        self.idx = {"def": defaultdict(list), "off": defaultdict(list)}
        for k in sorted(self.outc):
            self.idx["def"][k[2]].append((k[0], k[1], k))
            self.idx["off"][self.outc[k]["opp"]].append((k[0], k[1], k))
        self.lg = {}
        for s in yrs:
            rows = [o for (ys, _, _), o in self.outc.items() if ys in (s - 1, s)]
            self.lg[s] = {n: (sum(o[a] for o in rows) / max(sum(o[b] for o in rows), 1.0)) for n, (a, b) in DA.RATE.items()}
        self.effects = {s: DA.fit_effects_fe(self.absn, self.outc, s) for s in range(FIRST_SEASON + 1, CURRENT + 1)}
        self.keys = [k for k in sorted(self.outc) if k[0] > FIRST_SEASON and k[1] >= 2]
        self.season = np.array([k[0] for k in self.keys])
        self.week = np.array([k[1] for k in self.keys])
        self.cl = np.array([f"{k[0]}-{k[1]}-{'-'.join(sorted((k[2], self.outc[k]['opp'])))}" for k in self.keys])
        self.names = list(DA.RATE) + ["pts"]
        e0, self.out0 = self.errors({})
        self.scale = np.nanmean(e0, axis=0)
        KD.log("da lab:", len(self.keys), "defense games; scored", int((~np.isnan(e0[:, 0])).sum()), "somebody out",
               int(self.out0.sum()), "scale", dict(zip(self.names, np.round(self.scale, 3))))

    def errors(self, st: dict):
        """(|actual - predicted| per row and outcome, somebody-out flag) under the constants in `st`."""
        saved = (dict(DA.K_SHRINK), DA.CLIP, DA.P_OFF_DEFAULT, DA.DEF_GAMES)
        try:
            for k, v in st.items():
                if k.startswith("K_SHRINK."):
                    DA.K_SHRINK[k.split(".")[1]] = v
                elif k == "CLIP":
                    DA.CLIP = (1.0 - v, 1.0 + v)
                else:
                    setattr(DA, k, v)
            self.absn._off, self.absn._state = {}, {}
            err = np.full((len(self.keys), len(self.names)), np.nan)
            out = np.zeros(len(self.keys), bool)
            for i, (s, w, team) in enumerate(self.keys):
                o = self.outc[(s, w, team)]
                state = self.absn.state(team, s, w)
                if not state or state["games"] < 3:
                    continue
                out[i] = bool(state["out"] or state["gone"])
                mult = DA.multipliers(state, self.effects.get(s))
                for j, (name, (a, b)) in enumerate(DA.RATE.items()):
                    L = self.lg[s][name]
                    if not o[b] or not L:
                        continue
                    rd = DA._window_rate(self.outc, self.idx, team, s, w, "def", a, b, L)
                    ro = DA._window_rate(self.outc, self.idx, o["opp"], s, w, "off", a, b, L)
                    err[i, j] = abs(o[a] - o[b] * rd * ro / L * mult[name])
                if o["imp"] is not None:
                    err[i, -1] = abs(o["pts"] - o["imp"] * mult["pts"])
            return err, out
        finally:
            DA.K_SHRINK.clear()
            DA.K_SHRINK.update(saved[0])
            DA.CLIP, DA.P_OFF_DEFAULT, DA.DEF_GAMES = saved[1:]
            self.absn._off, self.absn._state = {}, {}

    def loss(self, c, v):
        f = KD.OUT / f"da_{c}_{v:g}.npy"
        if f.exists():
            return np.load(f)
        e, _ = self.errors({} if v == CONSTS[c]["today"] else {c: v})
        np.save(f, e)
        return e

    def losses(self, c):
        g = MS.full_grid(idea(c), CONSTS[c]["grid"])
        E = {v: self.loss(c, v) for v in g}
        ok = ~np.isnan(E[CONSTS[c]["today"]]).any(1)
        for e in E.values():
            ok &= ~np.isnan(e).any(1)
        L = {v: np.where(ok, np.nanmean(e / self.scale, axis=1), np.nan) for v, e in E.items()}
        return L, E, ok


def register():
    for c, k in CONSTS.items():
        MS.register(idea(c), spec(c), MS.full_grid(idea(c), k["grid"]), k["today"])


def refine(lab):
    for c, k in CONSTS.items():
        L, _, ok = lab.losses(c)
        b = MS.best(L, lab.season, sorted(set(lab.season[ok].tolist())), k["today"], ok)
        KD.log(c, "round-1 optimum", b, "adds", MS.round2(idea(c), list(L), b, k["kind"], k["lo"], k["hi"]))
    register()


def score(lab, record=True):
    out = {}
    for c, k in CONSTS.items():
        L, E, ok = lab.losses(c)
        per = {MS.lab_of(v): {n: float(np.mean(e[ok, j])) for j, n in enumerate(lab.names)} for v, e in E.items()}
        out[c] = MS.derive(idea(c), L, k["today"], lab.season, lab.week, lab.cl, lab.out0, SOUND,
                           cells={"a key player out": lab.out0, "no key player out": ~lab.out0}, record=record,
                           notes={"what": k["what"], "outcome_mae_by_value": KD.clean(per),
                                  "scale": dict(zip(lab.names, np.round(lab.scale, 4).tolist()))},
                           extra_diag={"predict_only": {"not_applicable": "fit_effects_fe reads none of the constants: "
                                                        "only the prediction moves, so this is the primary"}})
    MS.save("def_absences", out)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    else:
        lab = Lab()
        refine(lab) if cmd == "refine" else score(lab, record="--no-record" not in sys.argv) if cmd == "score" else None
