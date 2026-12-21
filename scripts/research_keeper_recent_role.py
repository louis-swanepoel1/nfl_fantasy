"""Keeper prospect model: does a young WR/TE's late-season role predict next season beyond today's inputs?
Offline research (numpy), owner 21 Dec 2026 on Pat Bryant ("Test recent role (Fable)").

    python scripts/research_keeper_recent_role.py     # registers, scores, writes reports/registry/keeper_recent_role.json(l)

The registered form and the reading are in reports/research_keeper_recent_role.md. Rows, fit and projection
are keepers_fit's own (prospect_rows, fit_prospect, keepers.prospect_project); a variant only changes the
feature list. Held out by target season, each fitted on earlier target seasons only.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import keepers as K  # noqa: E402
import keepers_fit as KF  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

TARGETS = [2022, 2023, 2024, 2025, 2026]
POS = ("WR", "TE")
ROUNDS = (7, 8, 9, 10)
TEAMS = 12
LIVE_WEEK = 15            # 2026: weeks with published stats when this ran
REG = P.REGISTRY_DIR / "keeper_recent_role.jsonl"
OUT = P.REGISTRY_DIR / "keeper_recent_role.json"
IDEA = "keeper_recent_role"
BASE = list(K.PROSPECT_FEATURES)
# name: (feature list, spec, primary)
VARIANTS = {
    "rise6": (BASE + ["rise6"], "add last-6 share minus share before, when 9+ games, 1.25x+ and last-6 share 0.10+", True),
    "osh_l6": (BASE + ["osh_l6"], "add the plain last-6 opportunity share", False),
    "l6_for_l4": ([k if k != "osh_l4" else "osh_l6" for k in BASE], "last-6 share in place of last-4 share", False),
    "ppg_l6": (BASE + ["ppg_l6"], "add points a game over the last 6", False),
    "rise6_all": (BASE + ["rise6_all"], "last-6 share minus share before, every 9+ game row", False),
    "rise6_ppg": (BASE + ["rise6", "prise6"], "primary plus the points-a-game rise on triggered rows", False),
    "rise4": (BASE + ["rise4"], "the primary's form on the last 4 games (7+ games)", False),
    "since_return": (BASE + ["ret_rise"], "share since return from 2+ missed team games minus before, 1.25x+ and 0.10+", False),
    "rise6_mate": (BASE + ["rise6_mate"], "primary only where a 15%+ teammate played at most one of his last-6 weeks", False),
}
RISE_RATIO, RISE_MIN = 1.25, 0.10


def _share(hist, rows):
    me = sum(g["tgt"] + g["car"] for _, g in rows)
    tm = sum((hist.team_week.get((g["team"], k[0], k[1])) or {}).get("tgt", 0.0)
             + (hist.team_week.get((g["team"], k[0], k[1])) or {}).get("rb_car", 0.0) for k, g in rows)
    return me / tm if tm else 0.0


def _ppg(rows):
    return sum(g["pts"] for _, g in rows) / len(rows) if rows else 0.0


def _rise(hist, gm, n):
    """(fired, share over the last n, share before, rise) by the registered trigger."""
    if len(gm) < n + 3:
        return False, _share(hist, gm[-n:]) if gm else 0.0, 0.0, 0.0
    l, pre = _share(hist, gm[-n:]), _share(hist, gm[:-n])
    return (l >= RISE_RATIO * pre and l >= RISE_MIN), l, pre, l - pre


class Recent:
    def __init__(self, hist):
        self.h = hist
        self._team = {}

    def _mates(self, team, s):
        """{gsis: {week: opportunities}} for a team-season's RB/WR/TE."""
        if not self._team:
            for g, rows in self.h.games.items():
                for k, x in rows:
                    if x.get("pos") in K.PROSPECT_POS:
                        self._team.setdefault((x["team"], k[0]), {}).setdefault(g, {})[k[1]] = x["tgt"] + x["car"]
        return self._team.get((team, s), {})

    def features(self, g, s, max_week=None) -> dict:
        h = self.h
        gm = [(k, x) for k, x in (h.games.get(g or "") or []) if k[0] == s and (max_week is None or k[1] <= max_week)]
        out = {k: 0.0 for k in ("rise6", "osh_l6", "ppg_l6", "rise6_all", "prise6", "rise4", "ret_rise", "rise6_mate",
                                "fired6", "osh_s_cut", "osh_l4_cut", "games_cut", "team_games_cut")}
        if not gm:
            return out
        out["osh_s_cut"], out["osh_l4_cut"], out["games_cut"] = _share(h, gm), _share(h, gm[-4:]), len(gm)
        team = gm[-1][1]["team"]
        out["team_games_cut"] = sum(1 for w in h.team_games.get((team, s), []) if (max_week is None or w <= max_week)
                                    and (h.team_week.get((team, s, w)) or {}).get("played"))
        f6, l6, pre6, r6 = _rise(h, gm, 6)
        out["osh_l6"], out["ppg_l6"] = l6, _ppg(gm[-6:])
        out["rise6_all"] = r6
        if f6:
            out["fired6"], out["rise6"] = 1.0, r6
            out["prise6"] = _ppg(gm[-6:]) - _ppg(gm[:-6])
            pre_w, last_w = [k[1] for k, _ in gm[:-6]], {k[1] for k, _ in gm[-6:]}
            tm_pre = sum((h.team_week.get((team, s, w)) or {}).get("tgt", 0.0)
                         + (h.team_week.get((team, s, w)) or {}).get("rb_car", 0.0) for w in pre_w)
            for g2, wk in self._mates(team, s).items():
                if g2 != g and tm_pre and sum(wk.get(w, 0.0) for w in pre_w) / tm_pre >= 0.15 \
                        and sum(1 for w in last_w if w in wk) <= 1:
                    out["rise6_mate"] = r6
                    break
        f4, _l4, _p4, r4 = _rise(h, gm, 4)
        if f4:
            out["rise4"] = r4
        # back from 2+ straight missed team games (the last such gap), 3+ games since, 2+ before
        for i in range(len(gm) - 1, 0, -1):
            a, b = gm[i - 1][0][1], gm[i][0][1]
            miss = sum(1 for w in h.team_games.get((gm[i][1]["team"], s), []) if a < w < b
                       and (h.team_week.get((gm[i][1]["team"], s, w)) or {}).get("played"))
            if miss >= 2:
                if len(gm) - i >= 3 and i >= 2:
                    l, pre = _share(h, gm[i:]), _share(h, gm[:i])
                    if l >= RISE_RATIO * pre and l >= RISE_MIN:
                        out["ret_rise"] = l - pre
                break
        return out


def load():
    from own_model import load_draft
    import own_model_eval as E
    scoring, players = KF.SF.sim_scoring(), KF.SF.sleeper_players()
    ids, names = {}, {}
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("sleeper_id") not in (None, "", "NA"):
                ids[r["sleeper_id"]] = r.get("gsis_id")
                names[r["sleeper_id"]] = r.get("name")
    dg = load_draft(CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in ids.items() if g in dg}
    return {"scoring": scoring, "players": players, "ids": ids, "names": names, "draft": draft,
            "tppg": KF.team_ppg(CACHE / "games.csv"), "hist": E.history_from_cache()}


def build_rows(D, cut=None):
    """prospect_rows as the live fit builds them plus the recent-role inputs. cut: every input of season s
    read through that week only (a December build's view); the target is unchanged."""
    last = {s: (17 if s < 2021 else 18) for s in KF.SEASONS}
    last[2026] = LIVE_WEEK
    full = KF.young_tables(KF.SEASONS, D["scoring"], D["players"], last)
    tables = full if cut is None else KF.young_tables(KF.SEASONS, D["scoring"], D["players"],
                                                      {s: min(cut, last[s]) for s in KF.SEASONS})
    hist, ids, R = D["hist"], D["ids"], Recent(D["hist"])
    rows = KF.prospect_rows(tables, D["players"], D["draft"], D["tppg"],
                            lambda pid, s: K.opportunity_share(hist, ids.get(pid), s),
                            KF.prospect_extra_inputs(hist, ids))
    rows = [r for r in rows if r["pos"] in POS]
    for r in rows:
        f = R.features(ids.get(r["pid"]), r["season"], cut)
        r.update({k: f[k] for k in f if not k.endswith("_cut")})
        if cut is not None:
            r["osh_s"], r["osh_l4"] = f["osh_s_cut"], f["osh_l4_cut"]
            r["games"] = K.season_games(r["games"], int(f["team_games_cut"]) or None)
            r["y"] = (full.get(r["target"]) or {}).get(r["pid"], {}).get("pts14", 0.0)
    return rows, full


class feats:
    """Fit and project with another feature list through keepers_fit / keepers' own code."""
    def __init__(self, lst):
        self.lst = lst

    def __enter__(self):
        self.old, K.PROSPECT_FEATURES = K.PROSPECT_FEATURES, list(self.lst)

    def __exit__(self, *a):
        K.PROSPECT_FEATURES = self.old


def predict(rows, lst, targets=TARGETS):
    """{row index: (projection, sd)} held out by target season."""
    out = {}
    with feats(lst):
        for t in targets:
            pm = KF.fit_prospect(rows, t)
            for i, r in enumerate(rows):
                if r["target"] == t and r["pos"] in pm:
                    out[i] = K.prospect_project(r["pos"], r, {"prospect": pm})
    return out


def row_scores(r, p, sd, params):
    rp = (params.get("replacement") or {}).get(r["pos"], 0.0)
    par = abs(K.expected_par(p - rp, sd) - max(r["y"] - rp, 0.0))
    said, hap = [], []
    for rnd in ROUNDS:
        v = K.round_value(rnd, TEAMS, params)
        said.append(K.p_worth(p - rp - v, sd))
        hap.append(1.0 if r["y"] - rp - v > 0 else 0.0)
    brier = sum((a - b) ** 2 for a, b in zip(said, hap)) / len(ROUNDS)
    return {"par": par, "raw": abs(p - r["y"]), "brier": brier, "said": said, "hap": hap, "res": r["y"] - p}


def paired(a, b):
    """Paired comparison (gain + = b better) of two equal-length error lists."""
    n = len(a)
    if not n:
        return {"n": 0, "gain": 0.0, "se": None, "z": None}
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / n
    se = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1) / n) if n > 1 else None
    ma, mb = sum(a) / n, sum(b) / n
    return {"n": n, "gain": round(m, 4), "se": None if se is None else round(se, 4),
            "z": None if not se else round(m / se, 2), "pct": round(m / ma, 4) if ma else None,
            "mae_a": round(ma, 4), "mae_b": round(mb, 4)}


def compare(rows, base, var, params, key="par", pos=None, subset=None):
    idx = [i for i in base if i in var and (pos is None or rows[i]["pos"] == pos) and (subset is None or subset(rows[i]))]
    sa = {i: row_scores(rows[i], *base[i], params) for i in idx}
    sb = {i: row_scores(rows[i], *var[i], params) for i in idx}
    per = {t: paired([sa[i][key] for i in idx if rows[i]["target"] == t], [sb[i][key] for i in idx if rows[i]["target"] == t])
           for t in TARGETS}
    return per, paired([sa[i][key] for i in idx], [sb[i][key] for i in idx])


def calibration(rows, preds, params, subset=None):
    bins = [(0, 0.10), (0.10, 0.25), (0.25, 0.50), (0.50, 1.01)]
    out = [[0, 0.0, 0.0] for _ in bins]
    for i, (p, sd) in preds.items():
        if subset and not subset(rows[i]):
            continue
        s = row_scores(rows[i], p, sd, params)
        for a, b in zip(s["said"], s["hap"]):
            j = next(k for k, (lo, hi) in enumerate(bins) if lo <= a < hi)
            out[j][0] += 1
            out[j][1] += a
            out[j][2] += b
    return [{"bin": f"{int(100 * lo)}-{min(int(100 * hi), 100)}%", "n": n, "said": round(a / n, 3) if n else None,
             "happened": round(b / n, 3) if n else None} for (lo, hi), (n, a, b) in zip(bins, out)]


def fired(r):
    return r.get("fired6", 0.0) > 0


def evaluate(rows, lst, params, base=None):
    base = base if base is not None else predict(rows, BASE)
    var = predict(rows, lst)
    per, pool = compare(rows, base, var, params)
    _, sub = compare(rows, base, var, params, subset=fired)
    v = P.verdict(per, subset=sub, sound="a late-season rise in role is a real, measured change in how a young "
                  "receiver is used", current=2026, seasons=tuple(TARGETS))
    return {"per_season": per, "pooled_rows": pool, "protocol_pooled": v["pooled"], "targeted": sub,
            "verdict": {k: v[k] for k in ("adopt", "path", "two_se", "small_win", "reasons", "watch", "wins_or_ties")},
            "by_pos": {p: compare(rows, base, var, params, pos=p)[1] for p in POS},
            "raw": compare(rows, base, var, params, key="raw")[1],
            "brier": compare(rows, base, var, params, key="brier")[1],
            "brier_targeted": compare(rows, base, var, params, key="brier", subset=fired)[1]}, var


def live_rows(D, full, season=2026):
    """This season's first- and second-year WR/TE with the live build's inputs (keepers.player_value's)."""
    from sources import nflverse_team
    hist, ids, R = D["hist"], D["ids"], Recent(D["hist"])
    K.set_prospect_inputs(D["draft"], K.team_offense(CACHE / "games.csv", season),
                          K.team_games(CACHE / "games.csv", season, LIVE_WEEK))
    K.set_prospect_usage(hist, ids, season)
    out = []
    for pid, x in full[season].items():
        yr, ovr = D["draft"].get(pid, (None, None))
        if x["pos"] not in POS or yr is None or season - yr not in (0, 1):
            continue
        sp = D["players"].get(pid) or {}
        tm = nflverse_team(sp.get("team"))
        # points from nflverse on league scoring (History): the shared Sleeper cache had no Week 15 lines
        # when this ran, and the live build reads every played week
        pts = [g["pts"] for k, g in (hist.games.get(ids.get(pid) or "") or []) if k[0] == season and k[1] <= LIVE_WEEK]
        if not pts:
            continue
        ppg, games, last4 = sum(pts) / len(pts), len(pts), sum(pts[-4:]) / len(pts[-4:])
        f = K.prospect_features(ppg, games, last4, ovr, season == yr, K._PROSPECT["team_off"].get(tm),
                                K._PROSPECT["usage"].get(pid), K.prospect_extra(pid, x["pos"]),
                                team_games=K._PROSPECT["team_games"].get(tm))
        f.update({k: v for k, v in R.features(ids.get(pid), season, LIVE_WEEK).items() if not k.endswith("_cut")})
        out.append({"pid": pid, "name": D["names"].get(pid) or sp.get("full_name"), "pos": x["pos"], "team": tm,
                    "n_games": games, "ppg": round(ppg, 1), **f})
    return out


def live_table(rows, live, lst, params, before):
    out = {}
    for name, fl in (("today", BASE), ("on", lst)):
        with feats(fl):
            pm = KF.fit_prospect(rows, before)
            for r in live:
                pp = K.prospect_project(r["pos"], r, {"prospect": pm})
                if pp is None:
                    continue
                rp = (params.get("replacement") or {}).get(r["pos"], 0.0)
                e = out.setdefault(r["pid"], {"name": r["name"], "pos": r["pos"], "team": r["team"], "games": r["n_games"],
                                              "ppg": r["ppg"], "fired": bool(r["fired6"]), "rise6": round(r["rise6"], 3),
                                              "osh_l6": round(r["osh_l6"], 3), "osh_s": round(r["osh_s"], 3)})
                e[name] = {"proj": round(pp[0], 1), "p7": round(K.p_worth(pp[0] - rp - K.round_value(7, TEAMS, params), pp[1]), 3),
                           "p10": round(K.p_worth(pp[0] - rp - K.round_value(10, TEAMS, params), pp[1]), 3)}
            out.setdefault("_coef", {})[name] = {p: {k: pm[p]["coef"].get(k) for k in ("osh_s", "osh_l4", "trend") + tuple(
                k for k in fl if k not in BASE)} | {"sd": pm[p]["sd"], "n": pm[p]["n"]} for p in POS if p in pm}
    return out


def main():
    reg = P.Registry(REG)
    for name, (_l, spec, prim) in VARIANTS.items():
        if reg.entry(IDEA, name) is None:
            reg.register(IDEA, name, spec, primary=prim)
    if reg.entry(IDEA, "cut14") is None:
        reg.register(IDEA, "cut14", "the primary with every input cut at Week 14, vs today's model on the same cut", primary=False)
    params = K.load_params()
    D = load()
    rows, full = build_rows(D)
    base = predict(rows, BASE)
    res = {"rows": len(rows), "scored": len(base), "fired": sum(1 for i in base if fired(rows[i])),
           "fired_by_target": {t: sum(1 for i in base if fired(rows[i]) and rows[i]["target"] == t) for t in TARGETS},
           "variants": {}}
    # what today's model leaves on the table for the triggered rows (task 1)
    for lab, sub in (("fired", fired), ("not fired", lambda r: not fired(r))):
        ii = [i for i in base if sub(rows[i])]
        rs = [rows[i]["y"] - base[i][0] for i in ii]
        m = sum(rs) / len(rs)
        res.setdefault("base_residual", {})[lab] = {
            "n": len(rs), "mean": round(m, 2),
            "se": round(math.sqrt(sum((x - m) ** 2 for x in rs) / (len(rs) - 1) / len(rs)), 2)}
    res["calibration"] = {"today": calibration(rows, base, params), "today_fired": calibration(rows, base, params, fired)}
    keep = {}
    for name, (lst, _s, _p) in VARIANTS.items():
        r, var = evaluate(rows, lst, params, base)
        res["variants"][name] = r
        keep[name] = var
        if reg.entry(IDEA, name)["result"] is None:
          reg.record(IDEA, name, {"summary": f"pooled {r['protocol_pooled']['gain']:+.3f} (z {r['protocol_pooled']['z']}), "
                                           f"2026 z {r['per_season'][2026]['z']}, targeted z {r['targeted']['z']}, "
                                           f"adopt {r['verdict']['adopt']} ({r['verdict']['path']})"})
        print(name, json.dumps({k: r[k] for k in ("protocol_pooled", "targeted", "verdict", "brier")}, default=str))
    res["calibration"]["rise6"] = calibration(rows, keep["rise6"], params)
    res["calibration"]["rise6_fired"] = calibration(rows, keep["rise6"], params, fired)
    rows_c, _ = build_rows(D, cut=14)
    rc, _ = evaluate(rows_c, VARIANTS["rise6"][0], params)
    res["variants"]["cut14"] = rc
    if reg.entry(IDEA, "cut14")["result"] is None:
      reg.record(IDEA, "cut14", {"summary": f"pooled {rc['protocol_pooled']['gain']:+.3f} (z {rc['protocol_pooled']['z']}), "
                                          f"2026 z {rc['per_season'][2026]['z']}, targeted z {rc['targeted']['z']}"})
    live = live_rows(D, full)
    res["live"] = {"fit_to_2025": live_table(rows, live, VARIANTS["rise6"][0], params, 2026),
                   "fit_to_2026": live_table(rows, live, VARIANTS["rise6"][0], params, 2027)}
    res["live"]["l6_for_l4_fit_to_2025"] = live_table(rows, live, VARIANTS["l6_for_l4"][0], params, 2026)
    res["live_params_coef_WR"] = (params.get("prospect") or {}).get("WR", {}).get("coef")
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("rows", "scored", "fired", "fired_by_target", "base_residual")}, indent=1))


if __name__ == "__main__":
    main()
