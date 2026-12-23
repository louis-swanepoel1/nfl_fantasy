"""Keeper projection bias (reports/research_keeper_proj_bias.md): the replay, Stage 8's with the inputs the cells need.

Research only (numpy). Reads the shared cache only. Same strict refits and rows as scripts/dev/stage8
(keeper_cut_score.prep), plus each row's age, his team's games so far, the fitted coefficients, and every league
team's keepable players at each decision week (for the best-two choice).

    python scripts/dev/kproj/kproj_prep.py <scratch>          # -> <scratch>/kprep.pkl
"""
from __future__ import annotations

import csv
import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
for p in ("scripts", "scripts/dev/stage7", "scripts/dev/stage8"):
    sys.path.insert(0, str(ROOT / p))

import keepers as K  # noqa: E402
import keepers_fit as KF  # noqa: E402
import sim_fit as SF  # noqa: E402
import research_rival_demand as R  # noqa: E402
import keeper_cut as C  # noqa: E402
import keeper_cut_score as SC  # noqa: E402

END, POS, LAST = SC.END, SC.POS, SC.LAST


def prep(scratch: Path):
    SC._offline()
    scoring, players = SF.sim_scoring(), SF.sleeper_players()
    seasons = list(range(2020, 2027))
    KF.SEASONS[:] = seasons
    full = {s: KF.season_table(s, LAST[s], scoring, players) for s in seasons}
    repl = {s: KF.replacement(full[s]) for s in seasons}
    crows = KF.pairs(full, players)
    from own_model import load_draft
    import own_model_eval as E
    ids = {}
    with (KF.CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("sleeper_id") not in (None, "", "NA"):
                ids[r["sleeper_id"]] = r.get("gsis_id")
    dg = load_draft(KF.CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in ids.items() if g in dg}
    young = KF.young_tables(seasons, scoring, players, LAST)
    hist = E.history_from_cache()
    tppg = KF.team_ppg(KF.CACHE / "games.csv")
    usage = lambda pid, s: K.opportunity_share(hist, ids.get(pid), s)   # noqa: E731
    extra = KF.prospect_extra_inputs(hist, ids)
    prows = KF.prospect_rows(young, players, draft, tppg, usage, extra)
    adopted = [p for p in (K.load_params().get("prospect") or {}) if p in K.PROSPECT_POS]
    from sources import nflverse_team
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(R.Cache(ROOT / ".cache"), str(cfg["league_id"]))
    rostered = defaultdict(set)
    for s, h in H.items():
        for w, mus in h["matchups"].items():
            for m in mus:
                rostered[s] |= {p for p in (m.get("players") or []) if p}
    out = {"rows": [], "repl": repl, "repl_pred": {}, "fits": {}, "teams": [],
           "train": [{k: r[k] for k in ("season", "target", "pos", "ppg", "games", "age", "y")} for r in crows]}
    for s in C.ORIGINS + [2026]:
        cm, pm = KF.fit_carryover(crows, s), KF.fit_prospect(prows, s)
        out["fits"][s] = {"carry": cm, "prospect_sd": {p: (m.get("sd") if isinstance(m, dict) else None) for p, m in pm.items()}}
        out["repl_pred"][s] = {p: float(np.mean([repl[x][p] for x in (s - 3, s - 2, s - 1) if x in repl])) for p in POS}
        lg = tppg.get(s) or {}
        avg = sum(lg.values()) / len(lg) if lg else 22.0
        ynext = full.get(s + 1)
        for W in C.DECISION_WEEKS + [END]:
            thru = LAST[s] if W == END else W - 1
            if thru > LAST[s]:
                continue
            tab = KF.season_table(s, thru, scoring, players)
            yt = KF.young_tables([s], scoring, players, {s: thru})[s]
            tg = K.team_games(KF.CACHE / "games.csv", s, thru)
            tmax = max(tg.values()) if tg else None
            for pid in sorted(set(tab) | rostered.get(s, set())):
                sp = players.get(pid) or {}
                pos = sp.get("position")
                if pos not in POS:
                    continue
                x = tab.get(pid) or {"ppg": 0.0, "games": 0}
                age = KF.age_at(players, pid, s + 1)
                p, sd = K.project(pos, x["ppg"], x["games"], age, {"carryover": cm})
                model = "carryover"
                yr, ovr = draft.get(pid, (None, None))
                yx = yt.get(pid) or {}
                team = nflverse_team(yx.get("team") or sp.get("team"))
                if pos in adopted and pos in pm and yr is not None and s - yr in (0, 1):
                    ex = dict(extra(pid, s, pos))
                    ex.update({"vac": None, "comp": None, "moved": None})     # off-season inputs: the fill, as live
                    f = K.prospect_features(x["ppg"], x["games"], yx.get("last4"), ovr, s == yr,
                                            (lg.get(team, avg) - avg) if team else 0.0, usage(pid, s), ex,
                                            team_games=tg.get(team))
                    pp = K.prospect_project(pos, f, {"prospect": pm})
                    if pp is not None:
                        (p, sd), model = pp, "prospect"
                out["rows"].append({"s": s, "W": W, "pid": pid, "pos": pos, "proj": float(p), "sd": float(sd), "model": model,
                                    "ppg": x["ppg"], "games": x["games"], "age": age, "tg": tg.get(team) or tmax,
                                    "exp": (s - yr) if yr is not None else None,
                                    "y": (ynext.get(pid, {}).get("pts14", 0.0) if ynext else None),
                                    "has_y": bool(ynext and pid in ynext)})
    dr = KF.drafts()
    picks = {s: d["picks"] for s, d in dr.items()}
    kept = K.kept_by_season(picks)
    for s in C.LEAGUE_ORIGINS:
        tx_all = [t for w in H[s]["tx"].values() for t in w]
        mu = H[s]["matchups"]
        for W in C.DECISION_WEEKS + [END]:
            wk = (W - 1) if W != END else max(w for w in mu if w <= 17 and mu[w])
            tx = tx_all if W == END else [t for t in tx_all if (t.get("leg") or 0) < W]
            for m in mu[wk]:
                rid = m["roster_id"]
                for pid in sorted(m.get("players") or []):
                    pos = (players.get(pid) or {}).get("position")
                    if pos not in POS:
                        continue
                    st = K.keep_status(pid, rid, picks[s], tx, s, kept={k: v for k, v in kept.items() if k <= s}, pos=pos)
                    if st.get("round") is None or not st.get("keepable"):
                        continue
                    out["teams"].append({"s": s, "W": W, "rid": rid, "pid": pid, "pos": pos, "round": st["round"],
                                         "bench": pid not in set(m.get("starters") or [])})
    pickle.dump(out, open(scratch / "kprep.pkl", "wb"))
    print(len(out["rows"]), "rows;", len(out["teams"]), "team rows;", len(out["train"]), "training pairs")


if __name__ == "__main__":
    prep(Path(sys.argv[1]))
