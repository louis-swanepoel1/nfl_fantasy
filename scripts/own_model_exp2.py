"""own_model changes under the owner's two adoption paths, with event subsets and the
player-season view (offline; numpy). Writes reports/own_model_exp2.json.

    python scripts/own_model_exp2.py               # Part A: every candidate, then the combination
    python scripts/own_model_exp2.py --only qbvol  # one family

Each candidate is own_model with one change, walked week by week (own_model_eval.walk: every week
fitted only on earlier weeks), compared with the current own_model on identical graded rows,
paired and clustered by team-game, seasons pooled with equal weights. Per position the verdict is
own_model.adopt_verdict: the 2-SE path (protocol.adopt), or, for a change that is logically right,
the sound-and-not-harmful path (pooled z >= -1, 2026 z >= -1, z >= -1 on the subset it targets).

Every result also carries (scripts/own_views.py):
  - the four event subsets (QB change, teammate out, returner, new team), each paired;
  - the player-season view: decile over- and under-performers, catch-up per model.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_model_exp as X  # noqa: E402
import own_views as V  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "own_model_exp2.json"
SKILL = ("RB", "WR", "TE")


class Lab:
    def __init__(self, log=print):
        self.R = X.Runner(log)
        self.D, self.cols, self.log = self.R.D, self.R.cols, log
        self.ids = E.sleeper_to_gsis()
        D = self.D
        ev = [V.events(r) for r in D.rows]
        self.ev = {k: np.array([e[k] for e in ev]) for k in V.EVENTS}
        self.key = [r.get("gsis") or self.ids.get(r.get("sleeper_id") or "") or r.get("sleeper_id") or r.get("name")
                    for r in D.rows]
        self.results = {}
        self.adopted = {p: [] for p in SKILL}

    # -- scoring ------------------------------------------------------------------
    def tab(self, a, b, mask=None, positions=SKILL):
        return E.by_pos_season(self.D, a, b, positions=positions, mask=mask)

    def subset(self, a, b, mask, p):
        """One paired comparison over 2021-26 on the subset (clustered by team-game)."""
        import calibrate as C
        D = self.D
        m = D.graded & np.isin(D.season, E.TARGETS) & mask & ((D.pos == p) if p != "ALL" else np.isin(D.pos, SKILL))
        return C.compare(D, a, b, m)

    def items(self, preds: dict, pos=None):
        D = self.D
        m = D.graded & np.isin(D.season, E.TARGETS) & np.isin(D.pos, pos or SKILL)
        out = []
        for i in np.where(m)[0]:
            it = {"key": self.key[i], "name": D.rows[i].get("name"), "season": int(D.season[i]),
                  "week": int(D.week[i]), "actual": float(D.actual[i])}
            for k, p in preds.items():
                it[k] = None if np.isnan(p[i]) else float(p[i])
            out.append(it)
        return out

    def views(self, a, b, names=("control", "variant")):
        """Event subsets (pooled per position) and the player-season view of b against a."""
        ev = {k: {p: self.subset(a, b, mask, p) for p in SKILL + ("ALL",)} for k, mask in self.ev.items()}
        ps = V.player_season_view(self.items({names[0]: a, names[1]: b}), *names)
        return ev, ps

    def judge(self, name, pred, target=None, sound=None, extra_mask=None):
        """Per position: adopt_verdict with the subset the change targets (an event name, or a mask)."""
        a = self.R.base
        tab = self.tab(a, pred)
        ev, ps = self.views(a, pred)
        mask = extra_mask if extra_mask is not None else (self.ev[target] if target else None)
        out = {}
        for p in SKILL + ("ALL",):
            sp = self.subset(a, pred, mask, p) if mask is not None else None
            v = OM.adopt_verdict(tab[p]["seasons"], sp, sound)
            out[p] = {"adopt": v["adopt"] and p != "ALL", "path": v["path"] if p != "ALL" else None,
                      "reasons": v["reasons"], "two_se": v["two_se"], "pooled": tab[p]["pooled"],
                      "wins_or_ties": v["wins_or_ties"],
                      "seasons": {Y: {"pct": d.get("pct"), "z": P._z(d)} for Y, d in tab[p]["seasons"].items()},
                      "subset": sp}
        res = {"positions": out, "events": ev, "player_season": ps, "target": target, "sound": sound}
        self.results[name] = res
        self.log(self.line(name, res))
        return res

    @staticmethod
    def line(name, res):
        s = []
        for p, d in res["positions"].items():
            pl = d["pooled"]
            ss = " ".join(f"{(x['z'] or 0):+.1f}" for x in d["seasons"].values())
            sub = d.get("subset") or {}
            s.append(f"{p} {100 * (pl['pct'] or 0):+.2f}% z {pl['z']} [{ss}]"
                     + (f" sub n{sub.get('n')} z{sub.get('z')}" if sub else "")
                     + (f" ADOPT({d['path']})" if d["adopt"] else ""))
        ps = res["player_season"]
        late = f"late |res| gain over {ps['over']['late_gain']:+.2f} (z {ps['over']['late_z']}) under {ps['under']['late_gain']:+.2f} (z {ps['under']['late_z']})"
        return f"{name:34s} " + " | ".join(s) + " || " + late

    # -- running a variant (own_model_exp.Runner.run without its verdicts) ----------
    def walk(self, names_fn=None, override=None, post=None, positions=SKILL, opts=None):
        R = self.R
        cols = R.cols
        if override:
            cols = E.Cols.__new__(E.Cols)
            cols.D, cols.clean, cols.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
            cols.cache.update(override)
        fn = names_fn or (lambda p: OM.FEATURES[p])
        pred = R.base.copy()
        got = E.walk(self.D, cols, fn, positions=positions, opts=opts)
        k = np.isin(self.D.pos, positions) & ~np.isnan(got)
        pred[k] = got[k]
        return post(pred) if post is not None else pred


# ---------------------------------------------------------------------------
def names_with(base_fn, replace=None, add=None, positions=SKILL):
    replace, add = replace or {}, add or []

    def fn(p):
        ns = base_fn(p)
        if p not in positions:
            return ns
        ns = [replace.get(n, n) for n in ns]
        return ns + [n for n in add if n not in ns]
    return fn


BASE = lambda p: OM.FEATURES[p]  # noqa: E731
CTX_C = X.CTX_C
QBV_REPLACE = {"om_xtgt": "om_xtgt_q", "om_xcar": "om_xcar_q", "om_xpts": "om_xpts_q", "om_xpts_imp": "om_xpts_imp_q"}
# conditional shares and QB-adjusted components together
CTX_CQ = {**CTX_C, "om_xtgt": "om_xtgt_cq", "om_xcar": "om_xcar_cq", "om_xpts": "om_xpts_cq", "om_xpts_imp": "om_xpts_imp_cq"}
QB_INPUTS = ["qb_good", "qb_good_delta", "qb_up", "om_qbdown", "om_newqb"]

SOUND = {
    "cond": "a WR1 out moves +1.56 targets a game (+28%) to the WR2 and +0.79 (+15%) to the TE1, "
            "and the bump holds while he's out (own_model_study.json)",
    "qb_inputs": "a top-5 vs bottom-5 QB is worth ~2.7 PPR a game to a 25%-share WR (qb_quality.md)",
    "ew_usage": "usage persists (targets + carries lag-1 autocorrelation RB 0.23, WR 0.09; half-life 2-4 games)",
    "qb_layer": "our board over-projects RBs/WRs/TEs after a QB downgrade (RB 0.90x, WR 0.94x; qb_upgrade.md)",
    "rule3": "a game inflated by a teammate's absence is his current role while that teammate stays out",
    "qbvol": "who throws changes team pass volume and how often targets are caught "
             "(IND: Richardson 27.0 passes, TEs caught 45%; Jones 32.0 and 67%)",
}


def layer_post(lab, force_te=True):
    import qb_quality as Q
    params = Q._upgrade_params()
    prm = copy.deepcopy(params)
    if force_te:
        prm["positions"]["TE"]["down"]["apply"] = True
    D = lab.D

    def post(pred):
        out = pred.copy()
        for i in np.where(np.isin(D.pos, SKILL) & ~np.isnan(pred))[0]:
            m, _ = Q.qb_upgrade_adj(D.rows[i]["pos"], float(pred[i]), D.rows[i], prm)
            out[i] = pred[i] * m
        return out
    return post


def rule3_override(lab):
    path = CACHE / "own_model_rule3.json"
    if not path.exists():
        import own_model_study as S
        S.rule3_deltas(lab.log)
    deltas = json.loads(path.read_text())
    dv = np.zeros(lab.D.n)
    for i, r in enumerate(lab.D.rows):
        g = lab.key[i]
        x = deltas.get(f"{r['season']}|{r['week']}|{g}")
        if x and r.get("vol") is not None:
            dv[i] = x["dvol"]
    vol0 = lab.cols.col("vol")
    vol = vol0 + dv
    vac = lab.cols.col("vacated") * np.where(vol0 > 0, vol / np.maximum(vol0, 1e-9), 1.0)
    return {"vol": vol, "vacated": vac}, dv != 0


def fields(lab, hl=None, kpos=None):
    """own_model.add_fields re-run with EW usage (half-life hl) and/or the catch rate by position
    switched off (kpos huge: the QB's overall catch rate); cached."""
    key = (hl, kpos)
    cache = lab.__dict__.setdefault("_fields", {})
    if key not in cache:
        st = {}
        if hl:
            st["usage_hl"] = hl
        if kpos:
            st["QB_K_POS"] = kpos
        cache[key] = X.refields(lab.R, **st) if st else {}
    return cache[key]


def fam_candidates(lab):
    """Part A.1: the tested, sound variants, each alone."""
    pr = lab.walk(names_with(BASE, replace=CTX_C))
    lab.judge("cond shares (replace, K 3)", pr, "teammate_out", SOUND["cond"])
    pr = lab.walk(names_with(BASE, add=QB_INPUTS))
    lab.judge("QB-quality inputs", pr, "qb_change", SOUND["qb_inputs"])
    ov6 = fields(lab, hl=6)
    lab.ov6 = ov6
    pr = lab.walk(override=ov6)
    lab.judge("EW usage in shares (hl 6)", pr, None, SOUND["ew_usage"])
    pr = lab.walk(post=layer_post(lab))
    lab.judge("QB-downgrade layer (+ TE side)", pr, "qb_change", SOUND["qb_layer"])
    ov, changed = rule3_override(lab)
    lab.r3 = (ov, changed)
    pr = lab.walk(override=ov)
    lab.judge("rule 3 conditional", pr, None, SOUND["rule3"], extra_mask=changed)


def fam_qbvol(lab):
    """Part A.2: QB-specific team volume and catch rate."""
    pr = lab.walk(names_with(BASE, replace=QBV_REPLACE))
    lab.judge("qbvol: replace components", pr, "qb_change", SOUND["qbvol"])
    pr = lab.walk(names_with(BASE, add=["om_qvol", "om_qcr"]))
    lab.judge("qbvol: + ratios", pr, "qb_change", SOUND["qbvol"])
    pr = lab.walk(names_with(BASE, replace=QBV_REPLACE, add=["om_qvol", "om_qcr"]))
    lab.judge("qbvol: replace + ratios", pr, "qb_change", SOUND["qbvol"])
    pr = lab.walk(names_with(BASE, add=["om_xpts_q", "om_xpts_imp_q"]))
    lab.judge("qbvol: + _q components beside", pr, "qb_change", SOUND["qbvol"])
    pr = lab.walk(names_with(BASE, replace=QBV_REPLACE), override=fields(lab, kpos=1e9))
    lab.judge("qbvol: replace, overall catch rate", pr, "qb_change", SOUND["qbvol"])


def qbvol_terms(lab, pos):
    """The layer's terms for a position: (ratio - 1) columns."""
    c = lab.cols
    t = [c.col("om_qvol") - 1, c.col("om_qcr") - 1]
    if pos == "RB":
        t.append(c.col("om_qcar") - 1)
    return np.column_stack(t)


def fit_layer(resid, pred, T, w=None):
    """b for mult = 1 + T @ b: least squares of resid on pred x T, each b shrunk by its evidence
    (b x z^2 / (z^2 + 1): an estimate at 2 SE keeps 80%, as qb_upgrade_fit)."""
    X = T * pred[:, None]
    if len(resid) < 200:
        return np.zeros(T.shape[1]), np.zeros(T.shape[1])
    XtX = X.T @ X + 1e-6 * np.eye(X.shape[1])
    b = np.linalg.solve(XtX, X.T @ resid)
    e = resid - X @ b
    se = np.sqrt(np.diag(np.linalg.inv(XtX)) * (e @ e) / max(len(e) - X.shape[1], 1))
    z = np.where(se > 0, b / se, 0.0)
    return b * z ** 2 / (z ** 2 + 1), z


def qbvol_layer_post(lab, base, cap=(0.80, 1.25), positions=SKILL):
    """Walk-forward: each (season, week) uses b fitted on the control's out-of-sample residuals of
    every earlier graded row (2021 on)."""
    import calibrate as C
    D = lab.D

    def post(pred):
        out = pred.copy()
        for pos in positions:
            T = qbvol_terms(lab, pos)
            ok = D.graded & (D.pos == pos) & ~np.isnan(base)
            for s in E.TARGETS:
                for w in C.proto_weeks(s):
                    test = (D.season == s) & (D.week == w) & (D.pos == pos) & ~np.isnan(pred)
                    if not test.any():
                        continue
                    tr = ok & ((D.season < s) | ((D.season == s) & (D.week < w)))
                    b, _ = fit_layer(D.actual[tr] - base[tr], base[tr], T[tr])
                    mult = np.clip(1 + T[test] @ b, *cap)
                    out[test] = pred[test] * mult
        return out
    return post


def fam_qbvol_layer(lab):
    pr = lab.walk(post=qbvol_layer_post(lab, lab.R.base))
    lab.judge("qbvol layer (walk-forward b)", pr, "qb_change", SOUND["qbvol"])
    # the live parameters: fitted on every graded row through the latest week
    D = lab.D
    params = {}
    for pos in SKILL:
        T = qbvol_terms(lab, pos)
        ok = D.graded & (D.pos == pos) & ~np.isnan(lab.R.base)
        b, z = fit_layer(D.actual[ok] - lab.R.base[ok], lab.R.base[ok], T[ok])
        names = ["om_qvol", "om_qcr"] + (["om_qcar"] if pos == "RB" else [])
        params[pos] = {"b": dict(zip(names, np.round(b, 4).tolist())), "z": dict(zip(names, np.round(z, 2).tolist())),
                       "n": int(ok.sum())}
    lab.results["_qbvol_layer_params"] = params
    lab.log(f"qbvol layer params: {params}")


def fam_combo(lab, choice: dict | None = None):
    """Everything adopted, together (per position), against the control."""
    choice = choice or json.loads((ROOT / "reports" / "own_model_exp2.json").read_text()).get("_choice", {})
    rep, add, override, post = {}, {}, {}, None
    for p in SKILL:
        rep[p], add[p] = {}, []
    for p, picks in choice.items():
        qv = "qbvol" in picks or "qbvol_ratios" in picks
        if "cond" in picks:
            rep[p].update(CTX_CQ if qv else CTX_C)
        elif qv:
            rep[p].update(QBV_REPLACE)
        if "qbvol_ratios" in picks:
            add[p] += ["om_qvol", "om_qcr"]
        if "qb_inputs" in picks:
            add[p] += QB_INPUTS
    if any("ew_usage" in v for v in choice.values()):
        override.update(getattr(lab, "ov6", None) or X.refields(lab.R, usage_hl=6))
    if any("rule3" in v for v in choice.values()):
        ov, _ = getattr(lab, "r3", None) or rule3_override(lab)
        override.update(ov)
    # cond with EW usage: the _c / _q fields come from the hl-6 refields when both are chosen

    def fn(p):
        ns = OM.FEATURES[p]
        if p not in SKILL:
            return ns
        # a replace chain: cond and qbvol both map the components; cond's _c first, then _q of
        # the conditional share is not built, so qbvol wins where both are chosen
        ns = [rep[p].get(n, n) for n in ns]
        return ns + [n for n in add[p] if n not in ns]
    if any("qb_layer" in v for v in choice.values()):
        post = layer_post(lab)
    pr = lab.walk(fn, override=override or None, post=post)
    lab.combo = pr
    lab.judge("COMBINATION (adopted, together)", pr, "qb_change", "every adopted change")
    return pr


def build(lab, choice: dict):
    """(names_fn, override, post) for {pos: [tags]}; positions outside `choice` stay the control."""
    rep = {p: {} for p in SKILL}
    add = {p: [] for p in SKILL}
    for p, picks in choice.items():
        qv = any(t.startswith("qbvol") for t in picks)
        if "cond" in picks:
            rep[p].update(CTX_CQ if qv else CTX_C)
        elif qv:
            rep[p].update(QBV_REPLACE)
        if "qbvol_ratios" in picks:
            add[p] += ["om_qvol", "om_qcr"]
        if "qb_inputs" in picks:
            add[p] += QB_INPUTS

    def fn(p):
        ns = OM.FEATURES[p]
        if p not in SKILL:
            return ns
        ns = [rep[p].get(n, n) for n in ns]
        return ns + [n for n in add[p] if n not in ns]
    # Column overrides apply to every position's rows; positions not choosing them get the control's
    # columns back by walking only the chosen positions (Lab.walk positions=...).
    override = {}
    hl = 6 if any("ew_usage" in v for v in choice.values()) else None
    kpos = 1e9 if any("qbvol_overall" in v for v in choice.values()) else None
    override.update(fields(lab, hl, kpos))
    if any("rule3" in v for v in choice.values()):
        override.update(lab.r3[0])
    post = None
    lay = {p for p, v in choice.items() if "qb_layer" in v}
    if lay:
        base_post = layer_post(lab)
        D = lab.D

        def post(pred):
            out = base_post(pred)
            keep = ~np.isin(D.pos, list(lay))
            out[keep] = pred[keep]
            return out
    return fn, override or None, post


def fam_greedy(lab):
    """Per position: candidates in order of their own pooled gain; each kept only if the running set
    still passes adopt_verdict against the control (sound path or 2-SE) and the step is not harmful
    (pooled z >= SOUND_Z against the set before it)."""
    tags = {"cond": "cond shares (replace, K 3)", "qb_inputs": "QB-quality inputs",
            "ew_usage": "EW usage in shares (hl 6)", "qb_layer": "QB-downgrade layer (+ TE side)",
            "rule3": "rule 3 conditional", "qbvol": "qbvol: replace components",
            "qbvol_ratios": "qbvol: replace + ratios", "qbvol_overall": "qbvol: replace, overall catch rate"}
    final = {}
    steps = {}
    for p in SKILL:
        cands = []
        for tag, name in tags.items():
            r = lab.results.get(name)
            if r and r["positions"][p]["adopt"]:
                cands.append((r["positions"][p]["pooled"]["gain"], tag))
        cands.sort(reverse=True)
        cur, cur_pred, log = [], lab.R.base, []
        for _, tag in cands:
            if tag.startswith("qbvol") and any(t.startswith("qbvol") for t in cur):
                continue
            trial = cur + [tag]
            fn, ov, post = build(lab, {p: trial})
            pred = lab.walk(fn, override=ov, post=post, positions=(p,))
            tab = lab.tab(lab.R.base, pred, positions=(p,))
            step = lab.tab(cur_pred, pred, positions=(p,))[p]["pooled"]
            sp = lab.subset(lab.R.base, pred, lab.ev["qb_change"] | lab.ev["teammate_out"], p)
            v = OM.adopt_verdict(tab[p]["seasons"], sp, "each piece is sound (see its own entry)")
            ok = v["adopt"] and (step["z"] is None or step["z"] >= OM.SOUND_Z)
            log.append({"add": tag, "kept": ok, "vs_control": tab[p]["pooled"], "step": step,
                        "2026_z": v["seasons"].get(2026, {}).get("z"), "reasons": v["reasons"]})
            lab.log(f"  {p} + {tag:12s} -> {100 * (tab[p]['pooled']['pct'] or 0):+.2f}% z {tab[p]['pooled']['z']} "
                    f"2026 z {v['seasons'].get(2026, {}).get('z')} step z {step['z']} {'KEEP' if ok else 'drop'} {v['reasons']}")
            if ok:
                cur, cur_pred = trial, pred
        final[p] = cur
        steps[p] = log
    lab.results["_greedy"] = {"choice": final, "steps": steps}
    fn, ov, post = build(lab, final)
    pred = lab.R.base.copy()
    for p in SKILL:   # each position walked with its own choice (column overrides differ by position)
        fp, ovp, postp = build(lab, {p: final[p]})
        got = lab.walk(fp, override=ovp, post=postp, positions=(p,))
        k = lab.D.pos == p
        pred[k] = got[k]
    lab.final = pred
    lab.judge("FINAL (greedy per position)", pred, "qb_change", "every kept change is sound")
    return final


FAMILIES = {"candidates": fam_candidates, "qbvol": fam_qbvol, "qbvol_layer": fam_qbvol_layer, "greedy": fam_greedy}


def choose(results: dict) -> dict:
    """Per position, the candidates adopted (either path)."""
    tags = {"cond shares (replace, K 3)": "cond", "QB-quality inputs": "qb_inputs",
            "EW usage in shares (hl 6)": "ew_usage", "QB-downgrade layer (+ TE side)": "qb_layer",
            "rule 3 conditional": "rule3", "qbvol: replace components": "qbvol",
            "qbvol: replace + ratios": "qbvol_ratios", "qbvol: replace, overall catch rate": "qbvol_overall"}
    out = {p: [] for p in SKILL}
    best_qbvol = {}
    for name, tag in tags.items():
        r = results.get(name)
        if not r:
            continue
        for p in SKILL:
            d = r["positions"][p]
            if not d["adopt"]:
                continue
            if tag.startswith("qbvol"):
                if p not in best_qbvol or (d["pooled"]["gain"] > best_qbvol[p][1]):
                    best_qbvol[p] = (tag, d["pooled"]["gain"])
            else:
                out[p].append(tag)
    for p, (tag, _) in best_qbvol.items():
        out[p].append(tag)
    return out


REPACK_MARK = ROOT / "data" / "training" / "repack.json"


def repack(log=print):
    """Bring data/training (2020-2025) and the local 2026 row cache up to the adopted rules:
      1. rule 3 conditional (model.NOISE_IF_BACK_ONLY, RB/WR): the volume model's points (`vol`, and
         `vacated` in proportion) from own_model_study.rule3_deltas, applied once (data/training/repack.json);
      2. own_model's fields recomputed with today's definitions (FIELDS_VERSION).
    Rows are written as matrix.pack writes them (PACK_KEYS, 3 decimals)."""
    import gzip
    import matrix as M
    import model
    mark = json.loads(REPACK_MARK.read_text()) if REPACK_MARK.exists() else {}
    deltas = json.loads((CACHE / "own_model_rule3.json").read_text())
    ids = E.sleeper_to_gsis()
    hist = E.history_from_cache()
    gs = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "")  # noqa: E731

    def fix(rows, tag):
        done = tag in mark.get("rule3", [])
        n = 0
        if not done:
            for r in rows:
                if r.get("pos") not in model.NOISE_IF_BACK_ONLY_POS or r.get("vol") is None:
                    continue
                x = deltas.get(f"{r['season']}|{r['week']}|{gs(r)}")
                if x and x["dvol"]:
                    v0 = float(r["vol"])
                    r["vol"] = v0 + x["dvol"]
                    if r.get("vacated") and v0 > 0:
                        r["vacated"] = float(r["vacated"]) * r["vol"] / v0
                    n += 1
            mark.setdefault("rule3", []).append(tag)
        for r in rows:
            for k in [k for k in r if k.startswith("om_")]:
                del r[k]
        if not tag[:4].isdigit() or int(tag[:4]) == P.CURRENT:
            OM.ensure_fields(rows, hist, gs)   # the 2026 cache keeps its fields (as week_rows adds them)
        log(f"{tag}: rule 3 {'already applied' if done else f'applied to {n} rows'}")
        return rows

    for y in range(2020, P.CURRENT):
        path = ROOT / "data" / "training" / f"rows_{y}.json.gz"
        rows = fix(json.loads(gzip.decompress(path.read_bytes())), str(y))
        rows = [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k in M.PACK_KEYS and v is not None}
                for r in rows]
        path.write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), 9))
    # the local 2026 cache (CI rebuilds these rows every 6 hours with the new rule)
    for w in range(2, 19):
        path = CACHE / f"matrix_rows_{P.CURRENT}_{w:02d}.json"
        if path.exists():
            st = path.stat()
            rows = fix(json.loads(path.read_text()), f"{P.CURRENT}_{w:02d}")
            path.write_text(json.dumps(rows))
            import os
            os.utime(path, (st.st_atime, st.st_mtime))   # keep its age
    mark["fields_version"] = OM.FIELDS_VERSION
    REPACK_MARK.write_text(json.dumps(mark, indent=1))


def main():
    if "--repack" in sys.argv:
        repack()
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--combo", action="store_true", help="also run the adopted combination")
    a = ap.parse_args()
    t = time.time()
    lab = Lab()
    for name, fn in FAMILIES.items():
        if a.only and name not in a.only:
            continue
        fn(lab)
        print(f"-- {name} done ({time.time() - t:.0f}s)", flush=True)
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old.update(lab.results)
    old["_choice"] = choose(old)
    print("chosen:", old["_choice"])
    if a.combo:
        fam_combo(lab, old["_choice"])
        old.update(lab.results)
    OUT.write_text(json.dumps(E._clean(old), indent=1, default=str))
    print(f"wrote {OUT} ({time.time() - t:.0f}s)")


if __name__ == "__main__":
    main()
