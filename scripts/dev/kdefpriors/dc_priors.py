"""Task 2 of the K/DEF priors job: scripts/def_components.py's windows, weights and shrinkage.

    python scripts/dev/kdefpriors/dc_priors.py register | run | refine | score

def_components is display only (model.py and waivers.py: the DEF cards; its own DEF number did not clear the bar,
reports/def_components.md), so each constant is scored on the module's own outcome, the registered rule: the MAE of
its own DEF points and of its component counts (sacks, interceptions, fumble recoveries). Research only (numpy).

THE WALK is def_components_eval.walk_forward's: for every week of 2021-26 (week 2+), DefComponents fitted on every
team-game before that week (features from def_components.History, 2020 on: the cached PFR, snap and play-by-play
inputs start there, so 2020 only trains and there is no pooled-only season), then project_features for that week's
games. Both arms use the evaluation's numpy Poisson fit (def_components_eval.np_poisson, the same model as
def_components.poisson_fit). A feature-time constant re-makes every feature under the value (a fresh History);
RIDGE and PA_BANDWIDTH re-fit on today's features. A row's loss = the mean of four scaled absolute errors: DEF
points (outcome_points against the calibrated total), sacks, interceptions, fumble recoveries, each divided by its
MAE under today's constants. Targeted rows: the module's DEF number moves 0.05 points or more.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import mod_score as MS  # noqa: E402

KD = MS.KD
sys.path.insert(0, str(KD.ROOT / "scripts"))
import def_components as DC  # noqa: E402
import def_components_eval as DE  # noqa: E402

CURRENT = 2026
MEAS = ("pts", "sack", "int", "fum_rec")
W8 = [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 1.0]
CONSTS = {
    "TEAM_GAMES": {"today": 8, "grid": [4, 6, 8, 10, 12, 16, 24], "kind": "int", "lo": 1, "hi": 34, "fit": False,
                   "what": "a team's games looked back on (this season and last; 34 = all, the bound)"},
    "TEAM_SEASON_W": {"today": 0.5, "grid": W8, "kind": "lin", "lo": 0.0, "hi": 1.0, "fit": False,
                      "what": "weight of last season's games in a team window, (1.0, x)"},
    "QB_SEASON_W": {"today": 0.5, "grid": W8, "kind": "lin", "lo": 0.0, "hi": 1.0, "fit": False,
                    "what": "decay d of the QB's own rates by season, (1, d, d^2); today (1.0, 0.5, 0.25)"},
    "OL_WINDOW": {"today": 4, "grid": [1, 2, 3, 4, 5, 6, 8, 10], "kind": "int", "lo": 1, "hi": 17, "fit": False,
                  "what": "games that define the offensive line's starters"},
    "OL_MIN_PCT": {"today": 0.5, "grid": [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9], "kind": "lin", "lo": 0.05, "hi": 1.0, "fit": False,
                   "what": "share of the offence's snaps that makes a lineman a starter in a game"},
    "OL_MIN_GAMES": {"today": 2, "grid": [1, 2, 3, 4], "kind": "int", "lo": 1, "hi": 4, "fit": False,
                     "what": "games of the window he must have started (an integer from 1 to OL_WINDOW = 4: four points, the whole range)"},
    "P_OFF_DEFAULT": {"today": 0.8, "grid": [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0], "kind": "lin", "lo": 0.0, "hi": 1.0, "fit": False,
                      "what": "prior (10 pseudo-cases) for the chance a lineman who missed the last game off the report misses this one"},
    "K": {"today": 1.0, "grid": [0.125, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0], "kind": "geo", "lo": 0.001, "hi": 1000.0, "fit": False,
          "what": "the table of 16 pseudo-counts of league-average evidence, as one common factor on today's table"},
    "RIDGE": {"today": 2.0, "grid": [0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0], "kind": "geo", "lo": 0.001, "hi": 1e6, "fit": True,
              "what": "ridge (pseudo-games) on every non-intercept coefficient of the count models"},
    "PA_BANDWIDTH": {"today": 2.5, "grid": [0.75, 1.25, 1.75, 2.5, 3.5, 5.0, 7.0, 10.0], "kind": "geo", "lo": 0.1, "hi": 100.0, "fit": True,
                     "what": "kernel width (points of implied total) for the points- and yards-allowed tier chances"},
}


def idea(c):
    return f"kdef_priors.def_components.{c}"


def spec(c):
    k = CONSTS[c]
    return (f"def_components.{c} ({k['what']}), today {k['today']}. Grid round 1: {k['grid']}; round 2 (registered "
            "when added): the half step either side of the round-1 optimum and one step past an edge it lands on "
            "(unless the stated bound). READERS: display only (the DEF cards of model.py and waivers.py); no served "
            "number. OBJECTIVE (the registered rule for def_components: MAE of its own DEF points and of its "
            "component counts): def_components_eval's walk-forward, every week of 2021-26 (week 2+) fitted on all "
            "earlier team-games (2020 on), the numpy Poisson fit in both arms; a row's loss = the mean of four "
            "absolute errors, DEF points (def_components.outcome_points against the calibrated total), sacks, "
            "interceptions, fumble recoveries, each divided by its MAE under today's constants (dc_priors.py). "
            + ("The constant is fit-time: today's features, the models re-fitted under the value. " if k["fit"] else
               "The constant is feature-time: every feature re-made under the value (a fresh History), then the "
               "models re-fitted. ")
            + "PRIMARY nested_wf: season Y reads the grid value with the lowest loss, seasons at equal weight, over "
            "the scored seasons before Y; 2021 reads today's; ties nearest today's, then the lower. Today's value is "
            "the control and scores exactly 0. Paired by team-game, SE clustered by game, per season and pooled at "
            "equal season weight; 2021-26 all in the season check (the cached inputs start in 2020: no pooled-only "
            "season). Verdict: protocol.verdict, sound path with protocol.season_check; pooled z >= -1, targeted z >= "
            "-1; targeted rows = the module's DEF number moves 0.05+ points. Pick-right on close pairs does not apply "
            "to a display card's components and is not scored. Three readings: nested pick for 2027, pooled optimum "
            "with a game bootstrap 95% interval (1,000, seed 20261228), plateau centre. DERIVED-OFF only if the "
            "primary passes and the 2027 pick is not today's. Diagnostics: every grid value fixed; cells (week "
            "bands; 300+ rows and 2 SE to keep an own value); six_season_only = the primary; predict_only not run; "
            "per-measure MAE in the notes. A ridge / Poisson refit has no seed (one run, not three).")


def apply(c, v):
    """Set the constant; returns the undo."""
    saved = {n: getattr(DC, n) for n in ("TEAM_GAMES", "TEAM_SEASON_W", "QB_SEASON_W", "OL_WINDOW", "OL_MIN_PCT",
                                         "OL_MIN_GAMES", "P_OFF_DEFAULT", "K", "RIDGE", "PA_BANDWIDTH")}
    dflt = DC.History.team_window.__defaults__
    if c == "TEAM_GAMES":
        DC.TEAM_GAMES = v
        if dflt != (None,):                              # before the reader: the default argument was bound at import
            DC.History.team_window.__defaults__ = (v,)
    elif c == "TEAM_SEASON_W":
        DC.TEAM_SEASON_W = (1.0, v)
    elif c == "QB_SEASON_W":
        DC.QB_SEASON_W = (1.0, v, v * v)
    elif c == "K":
        DC.K = {n: x * v for n, x in saved["K"].items()}
    else:
        setattr(DC, c, v)

    def undo():
        for n, x in saved.items():
            setattr(DC, n, x)
        DC.History.team_window.__defaults__ = dflt
    return undo


class Lab:
    def __init__(self):
        import def_absences as DA
        import qb_context_eval as QE
        from sources import CACHE, FIRST_SEASON
        f = QE.readonly_fetcher()
        cfg = json.loads((KD.ROOT / "config.json").read_text())
        league = f.sleeper(f"/league/{cfg['league_id']}")
        yrs = range(FIRST_SEASON, CURRENT + 1)
        self.raw = ({s: json.loads((CACHE / f"qbproj_pbp_{s}.json").read_text()) for s in yrs},
                    {s: f.team_weeks(s, CURRENT) for s in yrs}, f.schedule_all(),
                    {s: DC.load_extra(f, s, CURRENT) for s in yrs}, f.pfr_map())
        ctx = QE.build_context(f, league)
        self.starter = lambda t, s, w: ctx.expected_starter(t, s, w)[0]
        self.absn = DA.Absences({s: DA.load_season(f, s, CURRENT) for s in yrs}, self.raw[2])
        self.sc = league["scoring_settings"]
        DE.use_numpy_poisson()
        self.feats0 = self.feats()
        self.keys = sorted((fe["season"], fe["week"], fe["team"]) for fe, _ in self.feats0
                           if fe["season"] > FIRST_SEASON and fe["week"] >= 2)
        self.pos = {k: i for i, k in enumerate(self.keys)}
        self.season = np.array([k[0] for k in self.keys])
        self.week = np.array([k[1] for k in self.keys])
        opp = {(fe["season"], fe["week"], fe["team"]): fe["opp"] for fe, _ in self.feats0}
        self.cl = np.array([f"{k[0]}-{k[1]}-{'-'.join(sorted((k[2], opp[k])))}" for k in self.keys])
        KD.log("dc lab:", len(self.feats0), "team-games,", len(self.keys), "scored")

    def feats(self):
        hist = DC.History(*self.raw)
        out = []
        for (s, w, team), o in sorted(hist.dg.items()):
            g = hist.games.get((s, w, team))
            if g is None or not hist.team_window(team, s, w, 1):
                continue
            fe = DC.features(hist, team, s, w, starter=self.starter(g["opp"], s, w), def_state=self.absn.state(team, s, w))
            if fe is not None:
                out.append((fe, o))
        return out

    def walk(self, feats) -> np.ndarray:
        """Per scored row: |error| of DEF points, sacks, INTs, fumble recoveries, then the predicted DEF points."""
        by = {}
        for fo in feats:
            by.setdefault((fo[0]["season"], fo[0]["week"]), []).append(fo)
        out = np.full((len(self.keys), 5), np.nan)
        for (s, w), test in sorted(by.items()):
            if s <= 2020 or w < 2:
                continue
            m = DC.DefComponents(feats, self.sc, s, w)
            for fe, o in test:
                i = self.pos.get((s, w, fe["team"]))
                if i is None:
                    continue
                p = m.project_features(fe)
                out[i] = (abs(DC.outcome_points(o, self.sc) - p["total"]), abs(o["sack"] - p["counts"]["sack"]),
                          abs(o["int"] - p["counts"]["int"]), abs(o["fum_rec"] - p["counts"]["fum_rec"]), p["total"])
        return out

    def arm(self, c, v) -> np.ndarray:
        today = v == CONSTS[c]["today"]
        f = KD.OUT / ("dc_control.npy" if today else f"dc_{c}_{v:g}.npy")
        if f.exists():
            return np.load(f)
        undo = (lambda: None) if today else apply(c, v)
        try:
            out = self.walk(self.feats0 if today or CONSTS[c]["fit"] else self.feats())
        finally:
            undo()
        np.save(f, out)
        return out

    def losses(self, c):
        g = MS.full_grid(idea(c), CONSTS[c]["grid"])
        A = {v: self.arm(c, v) for v in g}
        base = A[CONSTS[c]["today"]]
        scale = np.nanmean(base[:, :4], axis=0)
        ok = np.ones(len(self.keys), bool)
        for a in A.values():
            ok &= ~np.isnan(a).any(1)
        L = {v: np.where(ok, (a[:, :4] / scale).mean(1), np.nan) for v, a in A.items()}
        tgt = {v: ok & (np.abs(a[:, 4] - base[:, 4]) >= KD.MOVE) for v, a in A.items()}
        per = {MS.lab_of(v): dict(zip(MEAS, np.round(a[ok, :4].mean(0), 5).tolist())) for v, a in A.items()}
        return L, tgt, per, dict(zip(MEAS, np.round(scale, 4).tolist()))


_LAB = None


def _one(job):
    _LAB.arm(*job)
    return job


def run(lab):
    global _LAB
    _LAB = lab
    lab.arm("RIDGE", CONSTS["RIDGE"]["today"])
    jobs = [(c, v) for c, k in CONSTS.items() for v in MS.full_grid(idea(c), k["grid"]) if v != k["today"]]
    with mp.get_context("fork").Pool(int(os.environ.get("KDP_PROCS", "3"))) as pool:
        for i, j in enumerate(pool.imap_unordered(_one, jobs)):
            if i % 10 == 0:
                KD.log(f"walked {i + 1}/{len(jobs)}")


def register():
    for c, k in CONSTS.items():
        MS.register(idea(c), spec(c), MS.full_grid(idea(c), k["grid"]), k["today"])


def refine(lab):
    for c, k in CONSTS.items():
        L, _, _, _ = lab.losses(c)
        ok = ~np.isnan(L[k["today"]])
        b = MS.best(L, lab.season, sorted(set(lab.season[ok].tolist())), k["today"], ok)
        KD.log(c, "round-1 optimum", b, "adds", MS.round2(idea(c), list(L), b, k["kind"], k["lo"], k["hi"]))
    register()


def score(lab, record=True):
    out = {}
    for c, k in CONSTS.items():
        L, tgt, per, scale = lab.losses(c)
        out[c] = MS.derive(idea(c), L, k["today"], lab.season, lab.week, lab.cl, tgt, KD.SOUND, record=record,
                           notes={"what": k["what"], "measure_mae_by_value": per, "scale": scale},
                           extra_diag={"predict_only": {"not_run": "the module's walk re-fits every week; not run in this task"}})
    MS.save("def_components", out)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    else:
        lab = Lab()
        {"run": run, "refine": refine, "score": lambda l: score(l, record="--no-record" not in sys.argv)}[cmd](lab)
