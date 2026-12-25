"""Candidate improvements to our own projection, each tested rolling-origin 2021-2026
(offline; numpy). Writes reports/own_model_exp.json.

    python scripts/own_model_exp.py              # every family, ~10 minutes
    python scripts/own_model_exp.py --only cond  # one family
    python scripts/own_model_exp.py run [names]  # config-driven (data/experiments.json): one table per position
    python scripts/own_model_exp.py full [names] # full check, logged in BACKLOG.md section 2

Each variant is own_model (scripts/own_model.py, no Sleeper input) with one change, walked
week by week exactly as own_model_eval.walk (each week fitted only on earlier weeks), and
compared on identical graded rows with the current own_model (the control), paired and
clustered by team-game, seasons pooled with equal weights. The verdict per position is
protocol.adopt: pooled gain > 2 SE and >= 0.5% of the error, wins or ties in >= 4 of the
6 seasons, no season (2026 included) clearly worse, z < -2 (protocol.RULE). The control against itself must be exactly 0 +- 0.

Families (the brief of 26 Nov 2026):
  cond     teammate absences: shares from the games played without the teammates out this
           week (own_model.add_fields om_*_c), replacing or beside the pro-rata shares,
           several shrinkage strengths (COND_K) and core thresholds.
  rule3    model._mark_noise conditional on the absent teammate's status this week
           (model.NOISE_IF_BACK_ONLY): the volume model's points recomputed for every row
           whose role changed (scripts/own_model_study.py rule3), for own_model AND the
           live designs (both read `vol`).
  form     exponentially weighted points / targets / carries (half-lives 1-4 games), last
           two against the level, a hot/cold streak count; and the usage behind the
           availability-adjusted shares exponentially weighted instead of the last-6 mean.
  qb       qb_quality's fields (qb_good, qb_good_delta, qb_up, a downgrade, a new starter),
           and the QB-downgrade layer (qb_quality.qb_upgrade_adj) on our projection.

Pre-registration (protocol.Registry): every variant is registered in a JSON-lines file under
reports/registry/ (--registry PATH; default one file per run) before it is walked, and its
result recorded after; the run ends with the table of every variant. A family is one idea; its
primary variant is named before the run with --primary FAMILY="variant name" (one per family);
every other variant, slice and the control is a diagnostic, reported and never adoptable. In the
config-driven run|full, each variant is its own idea (or "idea" in data/experiments.json, with
"primary": false for diagnostics).
"""
from __future__ import annotations

import argparse
import copy
import datetime
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

OUT = ROOT / "reports" / "own_model_exp.json"
SKILL = ("RB", "WR", "TE")
TARGETS = E.TARGETS


def verdicts(D, a, b, positions=SKILL, window=None):
    """Today's verdict per position (2021-26, protocol.adopt). window wide: beside it, "wide": the wide window's
    verdict (each position's seasons from history_window.ADOPT_FROM, pooled with equal weights over all of them;
    the season check and the two-thirds count over 2021 on only), through the patched protocol
    (scripts/dev/longhist/patched.load) until reports/longer_history_protocol.patch lands."""
    tab = E.by_pos_season(D, a, b, positions=positions)
    out = {}
    for p in positions + ("ALL",):
        v = P.adopt(tab[p]["seasons"])
        out[p] = {"adopt": v["adopt"] and p != "ALL", "reasons": v["reasons"], "wins_or_ties": v["wins_or_ties"],
                  "pooled": tab[p]["pooled"],
                  "seasons": {Y: {"pct": d.get("pct"), "z": P._z(d)} for Y, d in tab[p]["seasons"].items()}}
    if window is not None and window.wide:
        for p, w in wide_verdicts(D, a, b, positions, window).items():
            out[p]["wide"] = w
    return out


def wide_verdicts(D, a, b, positions, window, tab=None) -> dict:
    """{pos: the wide window's verdict summary} (path, adopt, pooled, seasons, pooled_only, season_block)."""
    sys.path.insert(0, str(ROOT / "scripts" / "dev" / "longhist"))
    import patched
    PP = patched.load()
    tab = tab or E.by_pos_season(D, a, b, positions=positions, window=window)
    out = {}
    for p in positions + ("ALL",):
        seas = window.all_seasons(positions) if p == "ALL" else window.seasons_for(p)
        v = PP.verdict(tab[p]["seasons"], seasons=tuple(seas), pooled_only=window.pooled_only(seas))
        out[p] = {"adopt": v["adopt"] and p != "ALL", "path": v["path"], "two_se": v["two_se"],
                  "small_win": v["small_win"], "wins_or_ties": v["wins_or_ties"],
                  "seasons_needed": v["seasons_needed"], "pooled": tab[p]["pooled"],
                  "pooled_only": v["pooled_only"], "season_block": v["season_block"],
                  "seasons": {Y: {"pct": d.get("pct"), "z": PP._z(d), "n": d.get("n")}
                              for Y, d in tab[p]["seasons"].items()}}
    return out


def line(name, v):
    s = []
    for p, d in v.items():
        pl = d["pooled"]
        ss = " ".join(f"{100 * (x['pct'] or 0):+.1f}" for x in d["seasons"].values())
        s.append(f"{p} {100 * (pl['pct'] or 0):+.2f}% z {pl['z']} [{ss}]{' ADOPT' if d['adopt'] else ''}")
    return f"{name:28s} " + " | ".join(s)


def summary(v) -> dict:
    """A compact, table-ready result: {"summary": "RB +0.12% z 1.3 | ..."} from a verdicts() or slice() dict."""
    cells = []
    for p, d in v.items():
        pl = d.get("pooled", d) if isinstance(d, dict) else {}
        pct = pl.get("pct")
        cells.append(f"{p}{' n ' + str(d['n']) if 'n' in d else ''} {100 * (pct or 0):+.2f}% z {pl.get('z')}"
                     f"{' ADOPT' if d.get('adopt') else ''}")
    return {"summary": " / ".join(cells)}


def default_registry(kind="own_model_exp") -> Path:
    return P.REGISTRY_DIR / f"{kind}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"


class Runner:
    def __init__(self, log=print, registry=None, primaries=None, window=None):
        self.registry = registry            # protocol.Registry or None (no pre-registration)
        self.primaries = dict(primaries or {})   # {family: variant name named before the run}
        self.idea = "control"
        self.window = window                # history_window.Window("wide") or None (today's six seasons)
        t = time.time()
        if window is not None and window.wide:
            self.D, self.cols, self.rows = E.window_data(window, log=log)
        else:
            self.rows = E.augmented_rows(log)
            self.D = C.Data(self.rows, C.opponents())
            self.cols = E.Cols(self.D)
        self.log = log
        self.base = self._walk(self.cols, lambda p: OM.FEATURES[p])
        self.results = {}
        log(f"control walked ({time.time() - t:.0f}s)")

    def _walk(self, cols, fn, positions=E.POSITIONS):
        if self.window is not None and self.window.wide:
            return E.walk_window(self.D, cols, fn, self.window, positions=positions)
        return E.walk(self.D, cols, fn, positions=positions)

    def pre(self, name, spec, primary=None):
        """Register a variant before it runs; primary only when named for its family before the run."""
        if self.registry is not None:
            if primary is None:
                primary = self.primaries.get(self.idea) == name
            self.registry.register(self.idea, name, spec, primary=primary)

    def post(self, name, v):
        if self.registry is not None:
            self.registry.record(self.idea, name, summary(v))

    def run(self, name, names_fn=None, override=None, positions=SKILL, post=None):
        """names_fn(pos) -> inputs; override {name: column} replaces columns; post(pred) -> pred."""
        cols = self.cols
        if override:
            cols = E.Cols.__new__(E.Cols)
            cols.D, cols.clean, cols.cache = self.cols.D, self.cols.clean, dict(self.cols.cache)
            cols.cache.update(override)
        fn = names_fn or (lambda p: OM.FEATURES[p])
        spec = []
        for p in positions:
            a, b = set(OM.FEATURES[p]), set(fn(p))
            if b - a or a - b:
                spec.append(f"{p} +{sorted(b - a)} -{sorted(a - b)}")
        spec += [f"override {sorted(override)}"] if override else []
        spec += ["post-processing layer"] if post is not None else []
        self.pre(name, "; ".join(spec) or "own_model as is", primary=None if self.idea != "control" else False)
        pred = self.base.copy()
        got = self._walk(cols, fn, positions=positions)
        k = np.isin(self.D.pos, positions) & ~np.isnan(got)
        pred[k] = got[k]
        if post is not None:
            pred = post(pred)
        v = verdicts(self.D, self.base, pred, positions, window=self.window)
        self.results[name] = v
        self.post(name, v)
        self.log(line(name, v))
        return pred, v

    def slice(self, name, pred, mask, positions=SKILL):
        """The same comparison on the rows a change touches (reported, never the verdict)."""
        self.pre(name, f"slice: {int(np.sum(mask))} rows", primary=False)
        tab = E.by_pos_season(self.D, self.base, pred, positions=positions, mask=mask)
        out = {p: {"n": int(sum(d.get("n", 0) for d in tab[p]["seasons"].values())), **tab[p]["pooled"]}
               for p in positions + ("ALL",)}
        self.results[name] = out
        self.post(name, out)
        self.log(f"{name:28s} " + " | ".join(f"{p} n {d['n']} {100 * (d['pct'] or 0):+.2f}% z {d['z']}"
                                             for p, d in out.items()))
        return out


def add(extra, positions=SKILL):
    return lambda p: OM.FEATURES[p] + ([n for n in extra if n not in OM.FEATURES[p]] if p in positions else [])


def replace(mapping):
    return lambda p: [mapping.get(n, n) for n in OM.FEATURES[p]]


CTX_C = {"om_tsh": "om_tsh_c", "om_csh": "om_csh_c", "om_xtgt": "om_xtgt_c", "om_xcar": "om_xcar_c",
         "om_xpts": "om_xpts_c", "om_xpts_imp": "om_xpts_imp_c"}


def refields(R: Runner, **settings) -> dict:
    """own_model.add_fields re-run on copies of the rows with module or History settings
    changed; returns {field: column} for the context and conditional fields."""
    saved = {k: getattr(OM, k) for k in settings if hasattr(OM, k)}
    hist = E.history_from_cache()
    if "usage_hl" in settings:
        hist.usage_hl = settings["usage_hl"]
    for k, v in settings.items():
        if k in saved:
            setattr(OM, k, v)
    try:
        ids = E.sleeper_to_gsis()
        rows = [dict(r) for r in R.rows]
        by = {}
        for r in rows:
            by.setdefault((r["season"], r["week"]), []).append(r)
        for rs in by.values():
            OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    finally:
        for k, v in saved.items():
            setattr(OM, k, v)
    names = list(dict.fromkeys(OM.NEW_FIELDS))   # every om_* field (history settings move om_shr etc.)
    clean = [OM.clean_row(r) for r in rows]
    return {n: np.array([OM.value(r, n) for r in clean], float) for n in names}


# ---------------------------------------------------------------------------
def fam_control(R):
    R.run("control (own_model as is)")


def fam_cond(R):
    pred, _ = R.run("cond: replace shares", replace(CTX_C))
    R.slice("cond: rows with a teammate out", pred, R.cols.col("om_cond_n") > 0)
    R.slice("cond: rows, 3+ games without", pred, R.cols.col("om_cond_n") >= 3)
    R.run("cond: add dx + n", add(["om_cond_dx", "om_cond_n"]))
    R.run("cond: add all _c", add(list(CTX_C.values())))
    for k in (1.0, 6.0):
        ov = refields(R, COND_K=k)
        R.run(f"cond: replace, K {k:g}", replace(CTX_C), override=ov)
    ov = refields(R, COND_CORE_TGT=0.15, COND_CORE_CAR=0.40)
    R.run("cond: replace, core 15%/40%", replace(CTX_C), override=ov)


def fam_rule3(R):
    path = CACHE / "own_model_rule3.json"
    if not path.exists():
        import own_model_study as S
        S.rule3_deltas(R.log)
    deltas = json.loads(path.read_text())
    ids = E.sleeper_to_gsis()
    dv = np.zeros(R.D.n)
    for i, r in enumerate(R.rows):
        g = r.get("gsis") or ids.get(r.get("sleeper_id") or "")
        x = deltas.get(f"{r['season']}|{r['week']}|{g}")
        if x and r.get("vol") is not None:
            dv[i] = x["dvol"]
    vol = R.cols.col("vol") + dv
    vac = R.cols.col("vacated") * np.where(R.cols.col("vol") > 0, vol / np.maximum(R.cols.col("vol"), 1e-9), 1.0)
    R.log(f"rule3: {int((dv != 0).sum())} rows changed, mean +{dv[dv != 0].mean():.2f} pts of vol")
    pred, _ = R.run("rule3: conditional noise (own)", override={"vol": vol, "vacated": vac})
    R.slice("rule3: rows whose role changed", pred, dv != 0)
    # The live designs read vol too: re-walk them with the changed column.
    D = R.D
    base = E.baselines(D, R.log)
    R.pre("rule3: conditional noise (live designs)", "live designs re-walked with the rule3 volume")
    D.extra["vol"], D.extra["vacated"] = vol, vac
    try:
        new = E.baselines(D, R.log)
    finally:
        D.extra.pop("vol"), D.extra.pop("vacated")
    v = verdicts(D, base["preds"]["live"], new["preds"]["live"], positions=SKILL)
    R.results["rule3: conditional noise (live designs)"] = v
    R.post("rule3: conditional noise (live designs)", v)
    R.log(line("rule3: (live designs)", v))
    R.rule3 = {"dv": dv, "vol": vol, "vac": vac}


def fam_form(R):
    for k in ("ewp", "ewt", "ewc"):
        for h in OM.FORM_HL:
            R.run(f"form: + {k}{h}", add([f"om_{k}{h}"]))
    R.run("form: + ewt/ewc 2", add(["om_ewt2", "om_ewc2"]))
    R.run("form: + ewt/ewc 3", add(["om_ewt3", "om_ewc3"]))
    R.run("form: + ewp/ewt/ewc 2", add(["om_ewp2", "om_ewt2", "om_ewc2"]))
    R.run("form: + all ew", add([f"om_{k}{h}" for k in ("ewp", "ewt", "ewc") for h in OM.FORM_HL]))
    R.run("form: + dev2, odev2", add(["om_dev2", "om_odev2"]))
    R.run("form: + hot", add(["om_hot"]))
    R.run("form: + every form input", add(OM._FORM))
    for h in (2, 3, 4, 6):
        ov = refields(R, usage_hl=h)
        R.run(f"form: EW usage in shares hl {h}", override=ov)


def fam_form2(R):
    """Recency-weighted levels replacing the season-long ones (om_shr, om_ppg)."""
    for h in (2, 3, 4):
        R.run(f"form: om_shr -> ewp{h}", replace({"om_shr": f"om_ewp{h}"}))
        R.run(f"form: om_shr+ppg -> ewp{h}", replace({"om_shr": f"om_ewp{h}", "om_ppg": f"om_ewp{h}"}))
    R.run("form: drop om_ppg, om_ppg_prev", lambda p: [n for n in OM.FEATURES[p] if n not in ("om_ppg", "om_ppg_prev")]
          if p in SKILL else OM.FEATURES[p])


def fam_qb(R):
    R.run("qb: + qb_good, delta", add(["qb_good", "qb_good_delta"]))
    R.run("qb: + qb_up, down", add(["qb_up", "om_qbdown"]))
    R.run("qb: + new starter", add(["om_newqb"]))
    pred, _ = R.run("qb: + all", add(["qb_good", "qb_good_delta", "qb_up", "om_qbdown", "om_newqb"]))
    down = (R.cols.col("om_qbdown") >= 0.08) | (R.cols.col("om_newqb") == 1)
    R.slice("qb: + all, QB-change rows", pred, down)
    import qb_quality as Q
    params = Q._upgrade_params()
    D = R.D

    def layer(force_te=False):
        def post(pred):
            out = pred.copy()
            for i in np.where(np.isin(D.pos, SKILL) & ~np.isnan(pred))[0]:
                r = D.rows[i]
                pos = r["pos"]
                prm = params
                if force_te and pos == "TE":   # TE's fitted downgrade side, applied (live: not applied)
                    prm = copy.deepcopy(params)
                    prm["positions"]["TE"]["down"]["apply"] = True
                m, _ = Q.qb_upgrade_adj(pos, float(pred[i]), r, prm)
                out[i] = pred[i] * m
            return out
        return post
    pred, _ = R.run("qb: downgrade layer (as live)", post=layer())
    R.slice("qb: layer, QB-change rows", pred, down)
    pred, _ = R.run("qb: downgrade layer + TE side", post=layer(True))
    R.slice("qb: layer + TE, QB-change rows", pred, down)


def blitz_columns(R, lag=None, oracle=False) -> dict:
    """om_blitz_dev and om_blitz_dev_x_share for every row (scripts/blitz.py; 0 without FTN data)."""
    import blitz as BZ
    if not hasattr(R, "_blitz_counts"):
        R._blitz_counts = BZ.load_counts(range(BZ.FIRST_SEASON, P.CURRENT + 1), ROOT / ".cache_blitz" / "dl",
                                         CACHE / "pbp_raw", ROOT / ".cache_blitz" / "blitz_counts.json")
        with (CACHE / "games.csv").open(newline="") as fh:
            R._blitz_sched = BZ.schedule(fh)
    rows = [{"pos": r["pos"], "season": r["season"], "week": r["week"], "team": r.get("team"),
             "share": r.get("share")} for r in R.D.rows]
    BZ.add_fields(rows, R._blitz_counts, R._blitz_sched, lag=lag, oracle=oracle)
    return {n: np.array([r.get(n, 0.0) for r in rows], float) for n in BZ.FEATURES}


BLITZ_SOUND = ("models a measured effect: RB game-level target share -0.044 per unit of the opponent's "
               "point-in-time blitz rate (z -2.7; ex post z -3.0), reports/research_blitz_share.md")


def fam_blitz_share(R):
    """Pre-registered in reports/registry/blitz_share_20261204.json (phase 2, 4 Dec 2026)."""
    import blitz as BZ
    R.blitz = {}
    for name, kw in (("V1_position_blitz", {}), ("V1_lag2", {"lag": 2}), ("V3_oracle_ex_post", {"oracle": True})):
        ov = blitz_columns(R, **kw)
        pred, v = R.run(name, add(BZ.FEATURES), override=ov)
        mask = np.abs(ov["om_blitz_dev"]) >= BZ.TARGETED
        sl = R.slice(f"{name}: targeted |dev| >= {BZ.TARGETED:g}", pred, mask)
        tab = E.by_pos_season(R.D, R.base, pred, positions=SKILL)
        ver = {}
        for p in SKILL:
            # the targeted rows as one paired comparison over 2021-26, clustered by team-game (the
            # per-season pooling in slice() has no z when a season holds a handful of rows)
            m = R.D.graded & np.isin(R.D.season, TARGETS) & mask & (R.D.pos == p) & ~np.isnan(pred) & ~np.isnan(R.base)
            sl[p] = {**sl[p], **{k: v for k, v in C.compare(R.D, R.base, pred, m).items() if k in ("n", "gain", "se", "z", "pct")}}
            ver[p] = P.verdict(tab[p]["seasons"], subset=sl[p], sound=BLITZ_SOUND)
            R.log(f"   {name} {p}: adopt {ver[p]['adopt']} path {ver[p]['path']} | 2-SE {ver[p]['two_se']} | "
                  f"small {ver[p]['small_win']} | sound {ver[p]['reasons']}")
        nz = ov["om_blitz_dev"] != 0
        R.blitz[name] = {"verdicts": ver, "targeted": sl, "pred": pred, "cols": ov,
                         "coverage": {"rows_nonzero": int(nz.sum()), "targeted": int(mask.sum()),
                                      "dev_sd": float(np.std(ov["om_blitz_dev"][nz])) if nz.any() else None}}


FAMILIES = {"control": fam_control, "cond": fam_cond, "rule3": fam_rule3, "form": fam_form, "form2": fam_form2,
            "qb": fam_qb, "blitz_share": fam_blitz_share}


def _clean(o):
    return E._clean(o)


def register_config(reg, variants) -> None:
    """Config-driven variants, registered before any is run: each is its own idea unless it names one."""
    for v in variants:
        reg.register(v.get("idea") or v["name"], v["name"],
                     f"{v.get('hypothesis', '')} change {json.dumps(v.get('change'), sort_keys=True)}".strip(),
                     primary=v.get("primary", True) is not False)


def record_config(reg, variants, results) -> None:
    import own_experiments as XP
    for v in variants:
        r = results.get(v["name"])
        if r is not None:
            reg.record(v.get("idea") or v["name"], v["name"], {"summary": " / ".join(
                f"{p} {XP._cell(d['pooled'])}{' adopt' if d.get('adopt') else ''}" for p, d in r["positions"].items())})


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("run", "full"):   # config-driven: data/experiments.json
        import own_experiments as XP
        names = [a for a in sys.argv[2:] if not a.startswith("--")]
        reg = P.Registry(default_registry(f"own_experiments_{sys.argv[1]}"))
        vs = XP.select(XP.load_config(), names or None)
        register_config(reg, vs)
        if sys.argv[1] == "run":
            res = XP.run_variants(names or None)
        else:
            res = XP.full_check(names or None, keep_cache="--keep-cache" in sys.argv)
        record_config(reg, vs, res or {})
        if vs:
            print(P.registry_table(reg.path))
            print(f"registry: {reg.path}")
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--registry", default=None, help="pre-registration file (JSON lines); default one per run")
    ap.add_argument("--primary", nargs="*", default=[], metavar="FAMILY=VARIANT",
                    help="each family's primary variant, named before the run; the rest are diagnostics")
    ap.add_argument("--window", choices=["six", "wide"], default="six",
                    help="adoption window: six (today, 2021-26) or wide (longer history; adds each verdict's 'wide')")
    a = ap.parse_args()
    primaries = {}
    for x in a.primary:
        fam, _, var = x.partition("=")
        if fam not in FAMILIES or not var:
            raise SystemExit(f"--primary wants FAMILY=VARIANT with FAMILY in {sorted(FAMILIES)}: {x!r}")
        if fam in primaries:
            raise SystemExit(f"one primary per family: {fam!r} named twice")
        primaries[fam] = var
    reg = P.Registry(a.registry or default_registry())
    t = time.time()
    import history_window as HW
    R = Runner(registry=reg, primaries=primaries, window=HW.Window(a.window) if a.window == "wide" else None)
    for name, fn in FAMILIES.items():
        if a.only and name not in a.only and name != "control":
            continue
        R.idea = name
        fn(R)
        missing = primaries.get(name)
        if missing and reg.entry(name, missing) is None:
            print(f"!! {name}: the named primary {missing!r} was not run", flush=True)
        print(f"-- {name} done ({time.time() - t:.0f}s)", flush=True)
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    old.update(R.results)
    OUT.write_text(json.dumps(_clean(old), indent=1))
    print(f"wrote {OUT}")
    print(P.registry_table(reg.path))
    print(f"registry: {reg.path}")


if __name__ == "__main__":
    main()
