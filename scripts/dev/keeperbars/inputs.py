"""Job 6 task 1: derive the keeper model inputs (research; numpy allowed; never imported at runtime).

    python3 scripts/dev/keeperbars/inputs.py prep  <scratch> [<db_fpecr.csv.gz> [<versions dir>]]
    python3 scripts/dev/keeperbars/inputs.py score <scratch> [--record]
    python3 scripts/dev/keeperbars/inputs.py table <scratch>

Registry: reports/registry/derive_keeper_bars_20261229.jsonl (register.py, before any score). Ideas scored
here: rookie_comp_pick, undrafted_pick, dyn_cap, dyn_max_age, relevant_ppg, pick_market, each with its
registered diagnostics. No constant in scripts/keepers.py or keepers_fit.py is edited: each grid value is
monkey-patched on the imported module, the fit is keepers_fit's own (fit_prospect, fit_carryover) on target
seasons before the scored one, and the held-out rows are identical for every grid value. Today's value is the
control: it is one of the grid values, its projections are asserted equal to the untouched rows', and every
comparison is against it, so it scores exactly 0.

prep reads the shared .cache offline (Sleeper stat lines 2020-26, nflverse rosters and games, the league's
transactions and drafts) and, for dyn_max_age, DynastyProcess's dated archive of FantasyPros dynasty pages
(db_fpecr.csv.gz, to Aug 2025) plus the committed versions of its live file after that (versions/<date>.csv).
score writes <scratch>/inputs.json; --record appends one result line per registered variant.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import pickle
import sys
import urllib.request
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import keepers as K  # noqa: E402
import keepers_fit as KF  # noqa: E402
import protocol as P  # noqa: E402
import sim_fit as SF  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_keeper_bars_20261229.jsonl"
LAST = {2020: 17, 2021: 18, 2022: 18, 2023: 18, 2024: 18, 2025: 18, 2026: 15}
SEASONS = list(range(2020, 2027))
POS4 = ("QB", "RB", "WR", "TE")
BOOT = 2000
INF = 1e9          # the number an "uncapped" / "flat" / "unbounded" grid value sorts at
THIN = 300         # player-seasons (reports/derivation_protocol.md section 2)
TODAY = {"ROOKIE_COMP_PICK": K.ROOKIE_COMP_PICK, "UNDRAFTED_PICK": K.UNDRAFTED_PICK, "DYN_CAP": dict(K.DYN_CAP),
         "DYN_MAX_AGE": K.DYN_MAX_AGE, "RELEVANT_PPG": dict(K.RELEVANT_PPG),
         "MARKET_MIN_TRADES": K.MARKET_MIN_TRADES, "MARKET_BOUNDS": tuple(K.MARKET_BOUNDS)}


def _offline():
    """Shared cache only: no network, nothing written."""
    def cached(path, name, max_age=0):
        return json.loads((SF.CACHE / f"sim_{name}.json").read_text())

    def no_net(*a, **k):
        raise RuntimeError("offline: " + str(getattr(a[0], "full_url", a[0])))
    SF.sleeper_json = cached
    urllib.request.urlopen = no_net


# ------------------------------------------------------------------ prep
def _page(r):
    return (r.get("fp_page") or "").replace("/nfl/rankings/", "").replace(".php", "").strip("/")


def prep(scratch: Path, archive: Path | None, versions: Path | None):
    _offline()
    # Week 1 of 2020-25 is not in the shared cache: read this job's own copies (scratch/stats, fetched from
    # Sleeper's public stats endpoint, the file keepers_fit.week_stats would write), never writing the shared cache.
    ws, rr = KF.week_stats, KF._raw_rows

    def own(season, week):
        f = scratch / "stats" / f"sim_stats_{season}_{week}.json"
        shared = KF.CACHE / f"sleeper_root_stats_nfl_{season}_{week}_season_type_regular.json"
        return json.loads(f.read_text()) if (not shared.exists() and f.exists()) else None

    def week_stats(season, week):
        rows = own(season, week)
        return ws(season, week) if rows is None else {r["player_id"]: r.get("stats") or {} for r in rows if r.get("player_id")}

    def raw_rows(season, week):
        rows = own(season, week)
        return rr(season, week) if rows is None else rows
    KF.week_stats, KF._raw_rows = week_stats, raw_rows
    import own_model_eval as E
    import research_rival_demand as R
    from own_model import load_draft
    scoring, players = SF.sim_scoring(), SF.sleeper_players()
    KF.SEASONS[:] = SEASONS
    full = {s: KF.season_table(s, LAST[s], scoring, players) for s in SEASONS}
    repl = {s: KF.replacement(full[s]) for s in SEASONS}
    ids, fp2sl = {}, {}
    with (KF.CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("sleeper_id") not in (None, "", "NA"):
                ids[r["sleeper_id"]] = r.get("gsis_id")
                if r.get("fantasypros_id") not in (None, "", "NA"):
                    fp2sl[r["fantasypros_id"]] = r["sleeper_id"]
    dg = load_draft(KF.CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in ids.items() if g in dg}
    young = KF.young_tables(SEASONS, scoring, players, LAST)
    hist = E.history_from_cache()
    tppg = KF.team_ppg(KF.CACHE / "games.csv")
    usage = lambda pid, s: K.opportunity_share(hist, ids.get(pid), s)   # noqa: E731
    base_extra = KF.prospect_extra_inputs(hist, ids)
    dynh = KF.dynasty_history()
    nxt = {}

    def extra(pid, s, pos):
        """keepers_fit's own extra inputs, plus the raw ingredients each constant reads (keys with a
        leading underscore: never a model feature)."""
        out = dict(base_extra(pid, s, pos))
        r = (dynh.get(s) or {}).get("ranks", {}).get(pos)
        out["_dynk"], out["_rank"] = bool(r), (r.get(pid) if r else None)
        if s + 1 not in nxt:
            nxt[s + 1] = KF.next_rosters(s + 1)[0]
        nt, g = nxt[s + 1], ids.get(pid)
        gm = [x for k, x in (hist.games.get(g or "") or []) if k[0] == s]
        out["_t"] = (nt.get(g) or gm[-1]["team"]) if (nt and gm) else None
        return out
    prows = KF.prospect_rows(young, players, draft, tppg, usage, extra)
    for r in prows:
        r["_ovr"] = draft.get(r["pid"], (None, None))[1]
    rost = {}
    for s in SEASONS:
        p = KF.CACHE / f"roster_weekly_{s}.csv"
        if p.exists():
            with p.open(newline="") as fh:
                rost[s] = [{k: r.get(k) for k in ("team", "position", "entry_year", "draft_number", "gsis_id")}
                           for r in csv.DictReader(fh) if r.get("week") == "1" and r.get("game_type", "REG") == "REG"
                           and r.get("status") not in ("CUT", "RET") and r.get("gsis_id")]
    # dated dynasty pages (dyn_max_age)
    by_date = defaultdict(list)
    if archive and archive.exists():
        with gzip.open(archive, "rt", newline="") as fh:
            for r in csv.DictReader(fh):
                if _page(r) in K.DYN_PAGES:
                    by_date[r["scrape_date"]].append({k: r.get(k) for k in ("fp_page", "id", "ecr", "scrape_date")})
    for f in (sorted(versions.glob("*.csv")) if versions and versions.exists() else []):
        with f.open(newline="") as fh:
            rows = [r for r in csv.DictReader(fh) if _page(r) in K.DYN_PAGES]
        if rows:
            by_date[max(max(r["scrape_date"] for r in rows), f.stem)] = rows   # as keepers_fit.pack_dynasty
    ends = {}
    with (KF.CACHE / "games.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("game_type") == "REG" and r.get("home_score") not in (None, "", "NA"):
                ends[int(r["season"])] = max(ends.get(int(r["season"]), ""), r["gameday"])
    # the league: who was rostered, its trades in time order, the round each player was drafted in
    cfg = json.loads((ROOT / "config.json").read_text())
    c = R.Cache(ROOT / ".cache")
    H = R.history(c, str(cfg["league_id"]))
    rostered, trades, rounds = {}, [], {}
    for s, h in sorted(H.items()):
        rostered[s] = sorted({p for mus in h["matchups"].values() for m in mus for p in (m.get("players") or []) if p})
        for w, txs in sorted(h["tx"].items()):
            trades += [dict(t, _season=s) for t in txs if t.get("type") == "trade" and t.get("status") == "complete"]
    trades.sort(key=lambda t: t.get("status_updated") or t.get("created") or 0)
    for f in sorted((ROOT / ".cache").glob("sleeper_draft_*_picks.json")):
        d = json.loads(Path(str(f).replace("_picks", "")).read_text())
        d = d.get("data", d) if isinstance(d, dict) and "data" in d and len(d) <= 3 else d
        pk = json.loads(f.read_text())
        pk = pk.get("data", pk) if isinstance(pk, dict) else pk
        rounds[int(d["season"])] = {p["player_id"]: int(p["round"]) for p in pk if p.get("player_id")}
    # Earlier leagues' weekly rosters are not in the shared cache: a season without them reads "rostered at any
    # time" as drafted that season or added in one of its completed transactions (the same set, built another way).
    src = {}
    for s, h in H.items():
        src[s] = "matchups" if rostered[s] else "draft + adds"
        if not rostered[s]:
            rostered[s] = sorted(set(rounds.get(s, {})) | {p for txs in h["tx"].values() for t in txs
                                                           if t.get("status") == "complete" for p in (t.get("adds") or {})})
    slim = {pid: {"position": p.get("position"), "birth_date": p.get("birth_date")} for pid, p in players.items()}
    out = {"full": full, "repl": repl, "prows": prows, "rost": rost, "by_date": dict(by_date), "ends": ends,
           "fp2sl": fp2sl, "rostered": rostered, "trades": trades, "rounds": rounds, "players": slim,
           "dyn_dates": {s: v["date"] for s, v in dynh.items()}, "rostered_source": src}
    scratch.mkdir(parents=True, exist_ok=True)
    (scratch / "inputs_prep.pkl").write_bytes(pickle.dumps(out))
    print("prep:", {"prospect rows": len(prows), "dynasty dates": len(by_date), "trades": len(trades),
                    "drafts": sorted(rounds), "league seasons": sorted(rostered)})


# ------------------------------------------------------------------ statistics
def paired(a, b, cl=None) -> dict:
    """Control a against variant b on identical rows (absolute errors): gain + = b better; SE clustered by cl."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = len(a)
    if n == 0:
        return {"gain": 0.0, "se": None, "z": None, "pct": None, "mae_a": None, "mae_b": None, "n": 0}
    d = a - b
    gain = float(d.mean())
    if cl is None:
        se = float(d.std(ddof=1) / math.sqrt(n)) if n > 1 else 0.0
    else:
        _, inv = np.unique(np.asarray(cl), return_inverse=True)
        G = inv.max() + 1
        s = np.bincount(inv, d - gain)
        se = float(math.sqrt(G / max(G - 1, 1) * float((s ** 2).sum())) / n)
    z = (gain / se) if se > 0 else (0.0 if gain == 0 else None)
    return {"gain": round(gain, 4), "se": round(se, 4), "z": None if z is None else round(z, 2),
            "pct": round(gain / float(a.mean()), 4) if a.mean() else None, "mae_a": round(float(a.mean()), 4),
            "mae_b": round(float(b.mean()), 4), "n": int(n)}


def _lab(v):
    if v == INF:
        return "uncapped"
    return v if isinstance(v, str) else (int(v) if float(v).is_integer() else round(float(v), 4))


class Idea:
    """One constant: H (the fixed held-out rows) and ev(v) -> the errors and projections at grid value v."""

    def __init__(self, name, H, ev, control, num=float):
        self.name, self.H, self._ev, self.control, self.num, self.res = name, H, ev, control, num, {}
        self.season, self.pid, self.pos = (np.asarray(H[k]) for k in ("season", "pid", "pos"))
        self.y, self.ypar = np.asarray(H["y"], float), np.asarray(H["ypar"], float)

    def get(self, v):
        if v not in self.res:
            self.res[v] = self._ev(v)
        return self.res[v]

    def smae(self, v, t, key="abs"):
        return float(self.get(v)[key][self.season == t].mean())

    def obj(self, v, ts, key="abs"):
        return float(np.mean([self.smae(v, t, key) for t in ts]))

    def argmin(self, grid, ts):
        best = min(self.obj(v, ts) for v in grid)
        tied = [v for v in grid if self.obj(v, ts) <= best + 1e-12]
        return self.control if self.control in tied else min(tied, key=lambda v: abs(self.num(v) - self.num(self.control)))


def pick_right(I: Idea, v) -> dict:
    """Close pairs (same position and season, within 10% on the control projection, different outcomes):
    the share the projection orders right; and the keep call (projection above replacement minus the pick's
    value against the realised sign) at each of the idea's rounds."""
    if not hasattr(I, "_pairs"):
        pc = I.get(I.control)["projs"][0][0]
        ii, jj = [], []
        for t in sorted(set(I.season.tolist())):
            for pos in sorted(set(I.pos.tolist())):
                ix = np.where((I.season == t) & (I.pos == pos))[0]
                for a in range(len(ix)):
                    for b in range(a + 1, len(ix)):
                        i, j = ix[a], ix[b]
                        m = max(pc[i], pc[j])
                        if m > 0 and abs(pc[i] - pc[j]) <= 0.10 * m and I.y[i] != I.y[j]:
                            ii.append(i)
                            jj.append(j)
        I._pairs = (np.array(ii, int), np.array(jj, int))
    ii, jj = I._pairs
    shares, keeps = [], defaultdict(list)
    for proj, ppar in I.get(v)["projs"]:
        if len(ii):
            s = np.sign(proj[ii] - proj[jj]) * np.sign(I.y[ii] - I.y[jj])
            shares.append(float(np.mean((s > 0) + 0.5 * (s == 0))))
        for name, pv in I.H["keep_pv"].items():
            m = ~np.isnan(pv)
            if m.sum():
                keeps[name].append(float(np.mean((ppar[m] - pv[m] > 0) == (I.ypar[m] - pv[m] > 0))))
    return {"pairs": int(len(ii)), "right": round(float(np.mean(shares)), 4) if shares else None,
            "keep": {k: round(float(np.mean(x)), 4) for k, x in keeps.items()},
            "keep_n": {k: int((~np.isnan(pv)).sum()) for k, pv in I.H["keep_pv"].items()}}


def analyse(I: Idea, grid, nested, loo, ext_lo=(), ext_hi=(), mid=None, picker=None, sound="", entry=None,
            edge_note="") -> dict:
    """The three readings, the nested comparison and protocol.verdict for one idea."""
    num, ctl = I.num, I.control
    allts = sorted(list(loo) + list(nested))
    reg_grid = list(grid)
    grid, ext_lo, ext_hi = list(grid), list(ext_lo), list(ext_hi)
    for v in grid:
        I.get(v)
    steps = []
    while True:                                  # a grid edge is never the answer: extend
        order = sorted(grid, key=num)
        best = I.argmin(order, allts)
        if best == order[0] and ext_lo:
            grid.append(ext_lo.pop(0))
        elif best == order[-1] and ext_hi:
            grid.append(ext_hi.pop(0))
        else:
            break
        steps.append(_lab(grid[-1]))
    if mid:                                       # refine at half the step around the optimum
        order = sorted(grid, key=num)
        k = order.index(I.argmin(order, allts))
        for nb in (k - 1, k + 1):
            if 0 <= nb < len(order):
                m = mid(order[k], order[nb])
                if m is not None and m not in grid:
                    grid.append(m)
                    steps.append(_lab(m))
    order = sorted(grid, key=num)
    pickf = picker or (lambda ts: I.argmin(order, ts))
    picks = {t: pickf([s for s in allts if s < t]) for t in nested}
    picks_reg = {t: I.argmin(sorted(reg_grid, key=num), [s for s in allts if s < t]) for t in nested}
    proposed = pickf(allts)
    opt = I.argmin(order, allts)
    c = I.get(ctl)

    def per_season(vof, ts, key="abs"):
        return {t: paired(c[key][I.season == t], I.get(vof(t))[key][I.season == t]) for t in ts}

    def subset(vof, ts):
        m = np.zeros(len(I.y), bool)
        b = c["abs"].copy()
        for t in ts:
            if vof(t) == ctl:
                continue
            mt = (I.season == t) & I.get(vof(t))["tgt"]
            m |= mt
            b[mt] = I.get(vof(t))["abs"][mt]
        return paired(c["abs"][m], b[m], I.pid[m]) if m.sum() else None
    ps = per_season(lambda t: picks[t], nested)
    sub = subset(lambda t: picks[t], nested)
    kw = dict(sound=sound, current=2026, seasons=tuple(nested), pooling="equal")
    vd = P.verdict(ps, sub, registry_entry=entry, **kw) if entry is not None else P.verdict(ps, sub, **kw)
    ps_fix = per_season(lambda t: proposed, allts)
    sub_fix = subset(lambda t: proposed, allts)
    vd_fix = P.verdict(ps_fix, sub_fix, sound=sound, current=2026, seasons=tuple(allts), pooling="equal")
    # bootstrap interval of the pooled optimum: players resampled, seasons equal
    rng = np.random.default_rng(6)
    cl, inv = np.unique(I.pid, return_inverse=True)
    T = len(allts)
    S = np.zeros((len(cl), T, len(order)))
    N = np.zeros((len(cl), T))
    for ti, t in enumerate(allts):
        m = I.season == t
        N[:, ti] = np.bincount(inv[m], minlength=len(cl))
        for vi, v in enumerate(order):
            S[:, ti, vi] = np.bincount(inv[m], I.get(v)["abs"][m], minlength=len(cl))
    arg = []
    for _ in range(BOOT // 250):
        ix = rng.integers(0, len(cl), (250, len(cl)))
        mae = S[ix].sum(1) / np.maximum(N[ix].sum(1), 1)[:, :, None]
        arg.append(mae.mean(1).argmin(1))
    arg = np.concatenate(arg)
    nums = np.array([num(v) for v in order])
    lo, hi = (order[int(i)] for i in np.percentile(arg, [2.5, 97.5]).round().astype(int))
    curve, plateau = [], []
    for v in order:
        pv = P.pooled(per_season(lambda t: v, allts), P.season_weights(allts, pooling="equal"))
        vs_best = P.pooled({t: paired(I.get(opt)["abs"][I.season == t], I.get(v)["abs"][I.season == t]) for t in allts},
                           P.season_weights(allts, pooling="equal"))
        if v == opt or (vs_best["se"] is not None and -vs_best["gain"] <= vs_best["se"]):
            plateau.append(v)
        pr = pick_right(I, v)
        pp = P.pooled(per_season(lambda t: v, allts, "par"), P.season_weights(allts, pooling="equal"))
        curve.append({"value": _lab(v), "registered": v in reg_grid, "mae": round(I.obj(v, allts), 4),
                      "mae_par": round(I.obj(v, allts, "par"), 4), "gain": pv["gain"], "z": pv["z"], "par_gain": pp["gain"], "par_z": pp["z"],
                      "by_season": {t: round(I.smae(v, t), 3) for t in allts},
                      "pick_right": pr["right"], "keep": pr["keep"],
                      "boot_share": round(float((nums[arg] == num(v)).mean()), 3)})
    pc = plateau[(len(plateau) - 1) // 2] if len(plateau) % 2 else None
    centre = pc if pc is not None else float(np.median([num(v) for v in plateau]))
    pr_c, pr_p = pick_right(I, ctl), pick_right(I, proposed)
    par = P.pooled(per_season(lambda t: picks[t], nested, "par"), P.season_weights(nested, pooling="equal"))
    n_rows = int(len(I.y))
    if proposed == ctl:
        status = "DERIVED equals today's"
    elif vd["adopt"]:
        status = "DERIVED differs" + (" (season guard)" if vd.get("guard") else "")
    else:
        status = "DERIVED differs; fails the sound path, today's stands"
    return {"idea": I.name, "control": _lab(ctl), "grid": [_lab(v) for v in order], "extended": steps,
            "rows": n_rows, "rows_by_season": {t: int((I.season == t).sum()) for t in allts},
            "thin": n_rows < THIN, "nested_picks": {t: _lab(v) for t, v in picks.items()},
            "nested_picks_registered_grid": {t: _lab(v) for t, v in picks_reg.items()},
            "proposed": _lab(proposed), "pooled_optimum": _lab(opt), "interval": [_lab(lo), _lab(hi)],
            "edge": opt in (order[0], order[-1]), "edge_note": edge_note,
            "plateau": [_lab(v) for v in plateau], "plateau_centre": _lab(centre),
            "control_boot_share": next(r["boot_share"] for r in curve if r["value"] == _lab(ctl)),
            "nested": {"per_season": ps, "pooled": vd["pooled"], "subset": sub, "pooled_par": par,
                       "verdict": {k: vd.get(k) for k in ("adopt", "path", "verdict", "reasons", "guard", "season_guard",
                                                         "season_block", "expected_realised", "realised_factor",
                                                         "registry", "wins_or_ties", "two_se", "small_win")}},
            "fixed_in_sample": {"value": _lab(proposed), "per_season": ps_fix, "pooled": vd_fix["pooled"], "subset": sub_fix,
                                "verdict": {k: vd_fix.get(k) for k in ("adopt", "path", "verdict", "reasons", "guard")}},
            "pick_right": {"pairs": pr_c["pairs"], "control": pr_c["right"], "proposed": pr_p["right"],
                           "delta": None if pr_c["right"] is None else round(pr_p["right"] - pr_c["right"], 4),
                           "keep_control": pr_c["keep"], "keep_proposed": pr_p["keep"], "keep_n": pr_c["keep_n"]},
            "control_scores": P.pooled(per_season(lambda t: ctl, allts), P.season_weights(allts, pooling="equal"))["gain"],
            "status": status, "curve": curve}


# ------------------------------------------------------------------ the prospect harness
class Prospect:
    def __init__(self, D, positions, targets=(2023, 2024, 2025, 2026)):
        self.D, self.rows, self.positions, self.targets = D, D["prows"], positions, targets
        self.params = K.load_params()
        self.held = [i for i, r in enumerate(self.rows) if r["target"] in targets and r["pos"] in positions]
        rp = {t: {p: float(np.mean([D["repl"][x][p] for x in (t - 3, t - 2, t - 1)])) for p in K.PROSPECT_POS}
              for t in targets}
        hr = [self.rows[i] for i in self.held]
        self.rp = np.array([rp[r["target"]][r["pos"]] for r in hr])
        y = np.array([r["y"] for r in hr])
        pv = {f"round {rd}": np.full(len(hr), K.pick_value((rd - 1) * 12 + 6.5, self.params)[0]) for rd in (7, 10)}
        self.H = {"season": [r["target"] for r in hr], "pid": [r["pid"] for r in hr], "pos": [r["pos"] for r in hr],
                  "y": y, "ypar": np.maximum(y - np.array([D["repl"][r["target"]][r["pos"]] for r in hr]), 0.0),
                  "keep_pv": pv}

    def project(self, train, test=None):
        """keepers_fit.fit_prospect on targets before each scored one; (projection, expected above replacement)."""
        test = test if test is not None else train
        p, pp = np.zeros(len(self.held)), np.zeros(len(self.held))
        for t in self.targets:
            pm = KF.fit_prospect(train, t)
            for k, i in enumerate(self.held):
                r = test[i]
                if r["target"] != t:
                    continue
                got = K.prospect_project(r["pos"], r, {"prospect": pm})
                if got is None:
                    raise RuntimeError(f"no {r['pos']} prospect fit before {t}")
                p[k], pp[k] = got[0], K.expected_par(got[0] - self.rp[k], got[1])
        return p, pp

    def out(self, p, pp, tgt):
        return {"abs": np.abs(p - self.H["y"]), "par": np.abs(pp - self.H["ypar"]), "projs": [(p, pp)],
                "tgt": np.asarray(tgt, bool)}

    def base(self):
        return self.project(self.rows)

    def idea(self, name, ev, control, num=float):
        I = Idea(name, self.H, ev, control, num)
        p0, _ = self.base()
        assert np.array_equal(I.get(control)["projs"][0][0], p0), f"{name}: the control is not today's projection"
        return I


def competition(rows, season, cutoff, decay):
    """keepers.rookie_competition with the cutoff and the decay as arguments (decay None = flat weight 1)."""
    if decay == 64:
        old = K.ROOKIE_COMP_PICK
        K.ROOKIE_COMP_PICK = cutoff
        try:
            return K.rookie_competition(rows, season)
        finally:
            K.ROOKIE_COMP_PICK = old
    out, seen = {}, set()
    for r in rows:
        if str(r.get("entry_year")) != str(season) or r.get("gsis_id") in seen:
            continue
        try:
            pk = float(r.get("draft_number"))
        except (TypeError, ValueError):
            continue
        if pk <= cutoff:
            seen.add(r.get("gsis_id"))
            k = (r.get("team"), r.get("position"))
            out[k] = out.get(k, 0.0) + (1.0 if decay is None else math.exp(-pk / decay))
    return out


def comp_rows(PR: Prospect, cutoff, decay=64):
    W = {s: competition(rows, s, cutoff, decay) for s, rows in PR.D["rost"].items()}
    out = []
    for r in PR.rows:
        if r.get("comp") is not None and r.get("_t") is not None and r["season"] + 1 in W:
            r = dict(r, comp=float(W[r["season"] + 1].get((r["_t"], r["pos"]), 0.0)))
        out.append(r)
    return out


def run_comp(D, reg):
    PR = Prospect(D, ("WR",))
    base = [PR.rows[i].get("comp") for i in PR.held]
    chk = comp_rows(PR, TODAY["ROOKIE_COMP_PICK"])
    assert all(a.get("comp") == b.get("comp") for a, b in zip(chk, PR.rows)), "comp recompute differs from keepers_fit's"

    def ev(v):
        rows = comp_rows(PR, v)
        p, pp = PR.project(rows)
        return PR.out(p, pp, [rows[i].get("comp") != b for i, b in zip(PR.held, base)])
    I = PR.idea("rookie_comp_pick", ev, TODAY["ROOKIE_COMP_PICK"])
    mid = lambda a, b: int(round((a + b) / 2)) if abs(a - b) >= 2 else None   # noqa: E731
    main = analyse(I, [32, 48, 64, 80, 100, 128, 160, 200, 260], (2024, 2025, 2026), (2023,), ext_lo=[24, 16, 8, 0],
                   mid=mid, entry=reg.entry("rookie_comp_pick", "nested_mae"),
                   sound="same-position rookies a team drafts take targets from a young WR; the cutoff says which picks count",
                   edge_note="260 is past the last draft slot (every drafted rookie counts); 0 counts nobody (the input is constant)")
    cut = main["proposed"]

    def ev_d(d):
        rows = comp_rows(PR, cut, None if d == INF else d)
        p, pp = PR.project(rows)
        return PR.out(p, pp, np.ones(len(PR.held), bool))
    Id = Idea("rookie_comp_pick/decay", PR.H, ev_d, 64)
    diag = analyse(Id, [16, 32, 64, 128, INF], (2024, 2025, 2026), (2023,),
                   entry=reg.entry("rookie_comp_pick", "decay_grid"), sound="diagnostic")
    diag["note"] = f"decay of exp(-pick/decay) at cutoff {cut}; {INF:g} = flat (every counted rookie weighs 1)"
    return main, diag


def run_undrafted(D, reg):
    PR = Prospect(D, ("WR", "TE"))
    und = np.array([not (PR.rows[i].get("_ovr") and PR.rows[i]["_ovr"] > 0) for i in PR.held])

    def rows_at(v, flag=False):
        out = []
        for r in PR.rows:
            u = not (r.get("_ovr") and r["_ovr"] > 0)
            r = dict(r, capital=math.log(v) if u else r["capital"])
            if flag:
                r["udfa"] = 1.0 if u else 0.0
            out.append(r)
        return out

    def ev(v):
        p, pp = PR.project(rows_at(v))
        return PR.out(p, pp, und)
    I = PR.idea("undrafted_pick", ev, TODAY["UNDRAFTED_PICK"])
    mid = lambda a, b: int(round((a + b) / 2)) if abs(a - b) >= 2 else None   # noqa: E731
    main = analyse(I, [225, 240, 260, 300, 350, 450, 600], (2024, 2025, 2026), (2023,), ext_lo=[200, 180, 160, 128],
                   ext_hi=[800, 1000, 1500, 2500, 5000], mid=mid, entry=reg.entry("undrafted_pick", "nested_mae"),
                   sound="an undrafted player's draft capital is below the last pick's; the slot says how far below")
    main["undrafted_rows"] = int(und.sum())
    main["by_position"] = {}
    for pos in ("WR", "TE"):
        m = I.pos == pos
        cur = {_lab(v): round(float(np.mean([I.res[v]["abs"][m & (I.season == t)].mean() for t in (2023, 2024, 2025, 2026)])), 4)
               for v in sorted(I.res, key=float)}
        best = min(cur, key=cur.get)
        pool = main["pooled_optimum"]
        d = paired(I.res[pool]["abs"][m], I.res[best]["abs"][m], I.pid[m])
        main["by_position"][pos] = {"rows": int(m.sum()), "undrafted": int((m & und).sum()), "optimum": best,
                                    "mae": cur, "own_vs_pooled": d, "own_value": bool(d["z"] is not None and d["z"] > 2)}
    # diagnostic: capital at 260 plus an undrafted 0/1 input (a model change)
    orig = K.prospect_feature_list

    def ev_f(v):
        K.prospect_feature_list = (lambda pos: orig(pos) + ["udfa"]) if v == 1 else orig
        try:
            p, pp = PR.project(rows_at(TODAY["UNDRAFTED_PICK"], flag=bool(v)))
        finally:
            K.prospect_feature_list = orig
        return PR.out(p, pp, und)
    If = Idea("undrafted_pick/flag", PR.H, ev_f, 0)
    diag = analyse(If, [0, 1], (2024, 2025, 2026), (2023,), entry=reg.entry("undrafted_pick", "undrafted_flag"),
                   sound="diagnostic")
    diag["note"] = "0 = today's model; 1 = the same with an undrafted 0/1 input beside capital at 260"
    return main, diag


def dyn_rows(PR, cap, pos="WR"):
    """Rows with the dynasty inputs recomputed at a cap (INF: no cap, an unranked player reads the page's
    deepest rank + 1), from the packed season-end ranks keepers_fit trains on."""
    deep = {}
    old = K.DYN_CAP.get(pos)
    out = []
    try:
        for r in PR.rows:
            if r["pos"] == pos and r.get("_dynk"):
                s = r["season"]
                if cap == INF and s not in deep:
                    deep[s] = max(x["_rank"] or 0 for x in PR.rows if x["pos"] == pos and x["season"] == s) + 1
                K.DYN_CAP[pos] = deep[s] if cap == INF else cap
                r = dict(r, **K.dynasty_features(r.get("_rank"), pos))
            out.append(r)
    finally:
        K.DYN_CAP[pos] = old
    return out


def run_dyn_cap(D, reg):
    PR = Prospect(D, ("WR",))
    chk = dyn_rows(PR, TODAY["DYN_CAP"]["WR"])
    assert all(a.get("dyn_l") == b.get("dyn_l") and a.get("dyn_na") == b.get("dyn_na") for a, b in zip(chk, PR.rows))
    tgt = np.array([bool(PR.rows[i].get("_dynk")) and (PR.rows[i].get("_rank") is None or PR.rows[i]["_rank"] > 60)
                    for i in PR.held])

    def ev(v):
        p, pp = PR.project(dyn_rows(PR, v))
        return PR.out(p, pp, tgt)
    I = PR.idea("dyn_cap", ev, TODAY["DYN_CAP"]["WR"])
    mid = lambda a, b: int(round((a + b) / 2)) if max(a, b) < INF and abs(a - b) >= 2 else None   # noqa: E731
    main = analyse(I, [60, 80, 100, 120, 140, 170, 200, 250, INF], (2024, 2025, 2026), (2023,), ext_lo=[50, 40, 30, 20, 12],
                   mid=mid, entry=reg.entry("dyn_cap", "nested_mae_wr"),
                   sound="beyond some depth a dynasty rank no longer separates WRs; the cap says where, and what 'unranked' reads",
                   edge_note=f"{INF:g} = uncapped (the natural upper edge: unranked reads the deepest rank + 1)")
    main["targeted_rows"] = int(tgt.sum())
    # diagnostic: the same grid on an RB and a TE fit with the rank added (research only; no live reader)
    diag = {"note": "research fit: dyn_l and dyn_na added to the position's prospect inputs; nothing live reads it"}
    old = dict(K.PROSPECT_EXTRA)
    for pos, grid in (("RB", [40, 60, 80, 100, 120, 140, 170, 200, INF]), ("TE", [20, 30, 40, 50, 60, 80, 100, 120, INF])):
        P2 = Prospect(D, (pos,))
        K.PROSPECT_EXTRA = dict(old, **{pos: ["dyn_l", "dyn_na"]})
        try:
            def ev2(v, P2=P2, pos=pos):
                p, pp = P2.project(dyn_rows(P2, v, pos))
                return P2.out(p, pp, np.ones(len(P2.held), bool))
            I2 = Idea(f"dyn_cap/{pos}", P2.H, ev2, TODAY["DYN_CAP"][pos])
            diag[pos] = analyse(I2, grid, (2024, 2025, 2026), (2023,), entry=reg.entry("dyn_cap", "rb_te_research_fit"),
                                sound="diagnostic")
            # the research fit against the live model for the position (no rank at all)
            K.PROSPECT_EXTRA = dict(old)
            p0, _ = P2.project(P2.rows)
            a0 = np.abs(p0 - P2.H["y"])
            diag[pos]["rank_vs_no_rank"] = P.pooled(
                {t: paired(a0[I2.season == t], I2.res[TODAY["DYN_CAP"][pos]]["abs"][I2.season == t])
                 for t in (2023, 2024, 2025, 2026)}, P.season_weights((2023, 2024, 2025, 2026), pooling="equal"))
        finally:
            K.PROSPECT_EXTRA = dict(old)
    return main, diag


def run_dyn_age(D, reg):
    PR = Prospect(D, ("WR",))
    dates = sorted(D["by_date"])
    cache = {}

    def ranks_at(s, a):
        """(WR ranks from the latest dated scrape at least `a` days before season s's last game, its age)."""
        end = date.fromisoformat(D["ends"][s])
        ok = [d for d in dates if d <= (end - timedelta(days=a)).isoformat()]
        if not ok:
            return None, None
        d = ok[-1]
        if d not in cache:
            cache[d] = K.dynasty_ranks(D["by_date"][d], D["fp2sl"])["ranks"].get("WR") or {}
        return cache[d], (end - date.fromisoformat(d)).days
    ages_all = [0, 7, 14, 21, 30, 37, 45, 52, 60, 75, 90, 105, 120, 150, 180, 225, 270, 300, 330, 365, 540, 730]
    held = [PR.rows[i] for i in PR.held]
    y = PR.H["y"]

    def test_rows(a):
        out, used, rk = list(PR.rows), {}, []
        for i in PR.held:
            r = PR.rows[i]
            if a is None:
                out[i] = dict(r, dyn_l=None, dyn_na=None)
                continue
            ranks, age = ranks_at(r["season"], a)
            used[r["season"]] = age
            if not ranks:
                out[i] = dict(r, dyn_l=None, dyn_na=None)
                rk.append(None)
            else:
                out[i] = dict(r, **K.dynasty_features(ranks.get(r["pid"]), "WR"))
                rk.append(ranks.get(r["pid"]))
        return out, used, rk
    fill_p, fill_pp = PR.project(PR.rows, test_rows(None)[0])
    stale, ages_used, rank_at = {}, {}, {}
    for a in ages_all:
        rows, used, rk = test_rows(a)
        stale[a] = PR.project(PR.rows, rows)
        ages_used[a], rank_at[a] = used, rk
    # how the dated archive reproduces the packed season-end ranks the model trains on
    packed = [r.get("_rank") for r in held]
    match = float(np.mean([a == b for a, b in zip(packed, rank_at[0])]))
    season = np.array(PR.H["season"])
    e_fill = np.abs(fill_p - y)
    curve = []
    for a in ages_all:
        e = np.abs(stale[a][0] - y)
        ps = {t: paired(e_fill[season == t], e[season == t]) for t in PR.targets}
        pl = P.pooled(ps, P.season_weights(PR.targets, pooling="equal"))
        curve.append({"age": a, "age_used": ages_used[a], "mae_stale": round(float(np.mean([e[season == t].mean() for t in PR.targets])), 4),
                      "mae_fill": round(float(np.mean([e_fill[season == t].mean() for t in PR.targets])), 4),
                      "stale_beats_fill": pl["gain"], "z": pl["z"], "by_season_z": {t: ps[t]["z"] for t in PR.targets},
                      "by_season_gain": {t: ps[t]["gain"] for t in PR.targets}})
    # Diagnostic added after the first run (registered primary=False before its score): next-season points are
    # skewed, so MAE rewards a lower reading; "everyone unranked" is the reference that separates a stale rank's
    # information from that.
    if reg.entry("dyn_max_age", "all_unranked_reference") is None:
        reg.register("dyn_max_age", "all_unranked_reference",
                     "Diagnostic (added 29 Dec after the primary's first run showed a stale rank beating the fill at every "
                     "age to 730 days): every held-out WR read as unranked (dyn_na 1, dyn_l log cap) against the fill, and "
                     "each age's stale rank against that reading, same rows and fits; plus the share of held-out WRs ranked "
                     "at each age. Never adopted.", primary=False)
    unr_rows = list(PR.rows)
    for i in PR.held:
        unr_rows[i] = dict(PR.rows[i], **K.dynasty_features(None, "WR"))
    unr_p, _ = PR.project(PR.rows, unr_rows)
    e_unr = np.abs(unr_p - y)
    ref = {"unranked_vs_fill": P.pooled({t: paired(e_fill[season == t], e_unr[season == t]) for t in PR.targets},
                                        P.season_weights(PR.targets, pooling="equal")),
           "mae_unranked": round(float(np.mean([e_unr[season == t].mean() for t in PR.targets])), 4), "by_age": []}
    for a in ages_all:
        e = np.abs(stale[a][0] - y)
        pl = P.pooled({t: paired(e_unr[season == t], e[season == t]) for t in PR.targets}, P.season_weights(PR.targets, pooling="equal"))
        ref["by_age"].append({"age": a, "ranked_share": round(float(np.mean([x is not None for x in rank_at[a]])), 3),
                              "stale_beats_unranked": pl["gain"], "z": pl["z"],
                              "mean_proj": round(float(stale[a][0].mean()), 2)})
    ref["mean_proj_fill"], ref["mean_proj_unranked"], ref["mean_y"] = (round(float(x.mean()), 2) for x in (fill_p, unr_p, y))
    S = [7, 14, 30, 45, 60, 90, 120, 180, 365]          # the registered ages: the scenarios a policy is scored over

    def make(Sc, name):
        def ev(A):
            ab = np.mean([np.abs((stale[a][0] if a <= A else fill_p) - y) for a in Sc], axis=0)
            pa = np.mean([np.abs((stale[a][1] if a <= A else fill_pp) - PR.H["ypar"]) for a in Sc], axis=0)
            ref = rank_at[A if A in rank_at else 0]
            return {"abs": ab, "par": pa, "projs": [((stale[a][0] if a <= A else fill_p), (stale[a][1] if a <= A else fill_pp)) for a in Sc],
                    "tgt": np.array([x != z for x, z in zip(ref, rank_at[45])])}
        I = Idea(name, PR.H, ev, 45)

        def crossing(ts):
            """The largest age up to which every staler-or-equal scenario's rank still beats the fill."""
            A = 0
            for a in Sc:
                st = np.mean([np.abs(stale[a][0] - y)[season == t].mean() for t in ts])
                fl = np.mean([e_fill[season == t].mean() for t in ts])
                if st < fl:
                    A = a
                else:
                    break
            return A
        return I, crossing
    I, crossing = make(S, "dyn_max_age")
    main = analyse(I, [0] + S, (2024, 2025, 2026), (2023,), picker=crossing, entry=reg.entry("dyn_max_age", "nested_stale_vs_fill"),
                   sound="a dynasty rank ages; past some age the training mean is the better reading",
                   edge_note="policy 'rank if its age <= A else the fill', scored over the registered ages as equally likely scenarios")
    main["policy_argmin"] = _lab(I.argmin([0] + S, [2023, 2024, 2025, 2026]))
    if main["proposed"] == S[-1]:        # the registered edge: extend the scenarios and the grid
        S2 = S + [540, 730]
        I2, cross2 = make(S2, "dyn_max_age (extended to 730 days)")
        ext = analyse(I2, [0] + S2, (2024, 2025, 2026), (2023,), picker=cross2, sound="extension", edge_note="scenarios extended to 540 and 730 days")
        main["extended_to_730"] = {k: ext[k] for k in ("nested_picks", "proposed", "pooled_optimum", "interval", "plateau",
                                                       "plateau_centre", "nested", "status", "curve")}
        main["extended_to_730"]["policy_argmin"] = _lab(I2.argmin([0] + S2, [2023, 2024, 2025, 2026]))
    main["stale_vs_fill"] = curve
    main["all_unranked_reference"] = ref
    main["season_end_match"] = round(match, 4)
    main["scrape_dates"] = {"n": len(dates), "first": dates[0], "last": dates[-1]}
    return main, ref


# ------------------------------------------------------------------ the carryover harness (RELEVANT_PPG)
def run_relevant(D, reg):
    KF.SEASONS[:] = SEASONS
    full, players, repl = D["full"], D["players"], D["repl"]
    bars = TODAY["RELEVANT_PPG"]
    targets = (2022, 2023, 2024, 2025, 2026)
    params = K.load_params()
    held = []
    for t in targets:
        tab = full[t - 1]
        league = set(D["rostered"].get(t - 1, []))
        rd = D["rounds"].get(t - 1, {})
        for pid in sorted(set(tab) | league):
            pos = (tab.get(pid) or {}).get("pos") or (players.get(pid) or {}).get("position")
            if pos not in POS4:
                continue
            x = tab.get(pid) or {"ppg": 0.0, "games": 0}
            above = x["games"] >= 1 and K.carry_ppg(x["ppg"], x["games"]) >= bars[pos]
            if not above and pid not in league:
                continue
            own = None
            if pid in league:                      # the keep call at his own league round (simplified cost rule)
                r0 = rd.get(pid)
                own = (r0 - K.MINUS) if r0 else K.FA_ROUND
                own = None if own is not None and own < 1 else own
            held.append({"t": t, "pid": pid, "pos": pos, "ppg": x["ppg"], "games": x["games"],
                         "age": KF.age_at(players, pid, t), "y": (full[t].get(pid) or {}).get("pts14", 0.0),
                         "league": pid in league, "above": above, "own": own})
    y = np.array([h["y"] for h in held])
    rp = np.array([float(np.mean([repl[x][h["pos"]] for x in (h["t"] - 3, h["t"] - 2, h["t"] - 1) if x in repl])) for h in held])
    ypar = np.maximum(y - np.array([repl[h["t"]][h["pos"]] for h in held]), 0.0)
    own_pv = np.array([K.pick_value((h["own"] - 1) * 12 + 6.5, params)[0] if h["own"] else np.nan for h in held])
    H = {"season": [h["t"] for h in held], "pid": [h["pid"] for h in held], "pos": [h["pos"] for h in held], "y": y,
         "ypar": ypar, "keep_pv": {"own round": own_pv}}
    tgt = np.array([h["league"] and not h["above"] for h in held])
    nofit = {}

    def project(mult: dict):
        K.RELEVANT_PPG = {p: b * mult.get(p, 1.0) for p, b in bars.items()}
        try:
            rows = KF.pairs(full, players)
        finally:
            K.RELEVANT_PPG = dict(bars)
        p, pp = np.zeros(len(held)), np.zeros(len(held))
        for t in targets:
            cm = KF.fit_carryover(rows, t)
            for pos in POS4:
                if pos not in cm:
                    nofit.setdefault(str(sorted(mult.items())), []).append((t, pos))
            for k, h in enumerate(held):
                if h["t"] == t:
                    m, sd = K.project(h["pos"], h["ppg"], h["games"], h["age"], {"carryover": cm})
                    p[k], pp[k] = m, K.expected_par(m - rp[k], sd)
        return p, pp

    def ev(v):
        p, pp = project({pos: v for pos in POS4})
        return {"abs": np.abs(p - y), "par": np.abs(pp - ypar), "projs": [(p, pp)], "tgt": tgt}
    I = Idea("relevant_ppg", H, ev, 1.0)
    mid = lambda a, b: round((a + b) / 2, 4) if abs(a - b) > 0.06 else None   # noqa: E731
    main = analyse(I, [0, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0], (2023, 2024, 2025, 2026), (2022,), ext_hi=[2.5, 3.0],
                   mid=mid, entry=reg.entry("relevant_ppg", "nested_fit_filter"),
                   sound="the carryover is fitted on fantasy-relevant seasons; the bar says which seasons teach it",
                   edge_note="multiplier of today's bars; 0 = no points bar (4+ games only), the natural lower edge")
    main["targeted_rows"] = int(tgt.sum())
    main["rostered_source"] = D.get("rostered_source")
    main["held_rule"] = "QB/RB/WR/TE rostered in this league in t-1 (2023 on), plus everyone at or above today's bar with a game"
    main["no_fit"] = {k: sorted(set(map(tuple, v))) for k, v in nofit.items()}
    main["bars_today"] = bars
    main["by_position"] = {}
    ts = (2022, 2023, 2024, 2025, 2026)
    for pos in POS4:
        m = I.pos == pos
        cur = {_lab(v): round(float(np.mean([I.res[v]["abs"][m & (I.season == t)].mean() for t in ts])), 4)
               for v in sorted(I.res)}
        best = min(cur, key=cur.get)
        pool = main["pooled_optimum"]
        d = paired(I.res[pool]["abs"][m], I.res[best]["abs"][m], I.pid[m])
        main["by_position"][pos] = {"rows": int(m.sum()), "optimum_multiplier": best, "bar_at_optimum": round(bars[pos] * best, 2),
                                    "mae": cur, "own_vs_pooled": d, "own_value": bool(d["z"] is not None and d["z"] > 2),
                                    "training_pairs_at": {_lab(v): None for v in ()}}
    # how many training pairs each multiplier leaves (the latest fit)
    main["training_pairs"] = {}
    for v in sorted(I.res):
        K.RELEVANT_PPG = {p: b * v for p, b in bars.items()}
        try:
            rows = KF.pairs(full, players)
        finally:
            K.RELEVANT_PPG = dict(bars)
        main["training_pairs"][_lab(v)] = {pos: sum(1 for r in rows if r["pos"] == pos) for pos in K.POSITIONS}
    return main


# ------------------------------------------------------------------ the pick market
def run_market(D, reg):
    params = K.load_params()
    ratios, rows = [], []
    pick_only = 0
    for t in D["trades"]:
        dp = t.get("draft_picks") or []
        if not dp or t.get("adds") or t.get("drops") or t.get("waiver_budget"):
            continue
        pick_only += 1
        got = K.pick_market([t], 12, params)["trades"]
        if got:
            ratios.append(got[0]["ratio"])
            rows.append({"league_season": t.get("_season"), **got[0]})
    n = len(ratios)

    def err(mn, lo, hi):
        e = []
        for k in range(n):
            prior = ratios[:k]
            pred = min(max(sum(prior) / len(prior), lo), hi) if len(prior) >= mn else 1.0
            e.append(abs(pred - ratios[k]))
        return float(np.mean(e)) if e else None
    ctl = err(TODAY["MARKET_MIN_TRADES"], *TODAY["MARKET_BOUNDS"])
    grid = []
    for mn in (1, 2, 3, 4, 5, 6, 8):
        for lo in (0.5, 0.6, 0.75, 0.9, 1.0):
            for hi in (1.0, 1.25, 1.5, 2.0, 3.0, INF):
                e = err(mn, lo, hi)
                grid.append({"min_trades": mn, "lower": lo, "upper": "unbounded" if hi == INF else hi,
                             "abs_error": None if e is None else round(e, 4),
                             "vs_control": None if e is None else round(ctl - e, 4)})
    best = min((g for g in grid if g["abs_error"] is not None), key=lambda g: g["abs_error"], default=None)
    chart = float(np.mean([abs(1.0 - r) for r in ratios])) if ratios else None
    return {"idea": "pick_market", "control": {"min_trades": TODAY["MARKET_MIN_TRADES"], "bounds": list(TODAY["MARKET_BOUNDS"])},
            "trades_all": len(D["trades"]), "pick_only_trades": pick_only, "with_ratio": n, "floor": 30,
            "league_seasons": sorted(D["rostered"]), "trades": rows,
            "control_abs_error": None if ctl is None else round(ctl, 4), "control_scores": 0.0,
            "chart_alone_abs_error": None if chart is None else round(chart, 4),
            "best_on_curve": best, "curve": grid,
            "status": "NOT DERIVABLE" if n < 30 else "scored",
            "would_derive": "log every trade that includes a pick (players and FAAB too) with both sides' chart value, and "
                            "read the league's price as a shrunk ratio 1 + (mean - 1) x n / (n + k), k fitted once 30 "
                            "pick-only trades exist (about a decade at this league's rate), in place of the two bars"}


# ------------------------------------------------------------------ run
def slim(r):
    """A registry line: the result without its per-value curve."""
    if not isinstance(r, dict):
        return r
    keep = ("idea", "control", "grid", "extended", "rows", "thin", "nested_picks", "proposed", "pooled_optimum",
            "interval", "plateau_centre", "nested", "pick_right", "control_scores", "status", "note",
            "pick_only_trades", "with_ratio", "floor", "control_abs_error", "chart_alone_abs_error", "best_on_curve")
    out = {k: r[k] for k in keep if k in r}
    out["seeds"] = 1
    return out



def _prepared(scratch: Path, name: str):
    """<scratch>/<name> when it is there, else the committed copy (reports/runs/derive-keeper-bars/inputs)."""
    import gzip
    f = scratch / name
    if f.exists():
        return pickle.loads(f.read_bytes())
    kept = Path(__file__).resolve().parents[3] / "reports" / "runs" / "derive-keeper-bars" / "inputs" / (name + ".gz")
    return pickle.loads(gzip.decompress(kept.read_bytes()))


def score(scratch: Path, record: bool):
    scratch.mkdir(parents=True, exist_ok=True)
    D = _prepared(scratch, "inputs_prep.pkl")
    reg = P.Registry(REG)
    out = {"today": {k: (list(v) if isinstance(v, tuple) else v) for k, v in TODAY.items()}, "seeds": 1,
           "registry": str(REG.relative_to(ROOT))}
    comp, comp_d = run_comp(D, reg)
    und, und_d = run_undrafted(D, reg)
    cap, cap_d = run_dyn_cap(D, reg)
    age, age_ref = run_dyn_age(D, reg)
    rel = run_relevant(D, reg)
    mkt = run_market(D, reg)
    res = {("rookie_comp_pick", "nested_mae"): comp, ("rookie_comp_pick", "decay_grid"): comp_d,
           ("undrafted_pick", "nested_mae"): und, ("undrafted_pick", "undrafted_flag"): und_d,
           ("dyn_cap", "nested_mae_wr"): cap, ("dyn_cap", "rb_te_research_fit"): cap_d,
           ("dyn_max_age", "nested_stale_vs_fill"): age,
           ("dyn_max_age", "all_unranked_reference"): age_ref, ("relevant_ppg", "nested_fit_filter"): rel,
           ("pick_market", "walk_forward_ratio_error"): mkt}
    for (i, v), r in res.items():
        out[f"{i}/{v}"] = r
    for (i, v), r in res.items():
        if "control_scores" in r:
            assert r["control_scores"] == 0, (i, v, r["control_scores"])
    (scratch / "inputs.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    if record:
        for (i, v), r in res.items():
            line = slim(r) if (i, v) != ("dyn_cap", "rb_te_research_fit") else {"note": r["note"], "RB": slim(r["RB"]), "TE": slim(r["TE"]),
                                                                                "rb_rank_vs_no_rank": r["RB"]["rank_vs_no_rank"],
                                                                                "te_rank_vs_no_rank": r["TE"]["rank_vs_no_rank"]}
            reg.record(i, v, json.loads(json.dumps(line, default=lambda o: o.item() if hasattr(o, "item") else str(o))))
    table(scratch)


def table(scratch: Path):
    out = json.loads((scratch / "inputs.json").read_text())

    def z(d):
        return "-" if not d or d.get("z") is None else f"{d['z']:+.2f}"
    print("| Value | Today | Nested pick (2027) | Picked for each season | Pooled optimum (95%) | Plateau centre | Pooled z | "
          "Targeted z (n) | Season z | MAE (today -> nested) | Pick-right (today -> derived) | Expected realised | Verdict |")
    print("|---|---|---|---|---|---|---:|---:|---|---|---|---:|---|")
    for k in ("rookie_comp_pick/nested_mae", "undrafted_pick/nested_mae", "dyn_cap/nested_mae_wr",
              "dyn_max_age/nested_stale_vs_fill", "relevant_ppg/nested_fit_filter"):
        r = out[k]
        n = r["nested"]
        ps = n["per_season"]
        pr = r["pick_right"]
        er = n["verdict"]["expected_realised"]
        print(f"| {r['idea']}{' (thin)' if r['thin'] else ''} | {r['control']} | {r['proposed']} | "
              + ", ".join(f"{t}: {v}" for t, v in r["nested_picks"].items())
              + f" | {r['pooled_optimum']} ({r['interval'][0]} to {r['interval'][1]}) | {r['plateau_centre']} | {z(n['pooled'])} | "
              + (f"{z(n['subset'])} ({n['subset']['n']})" if n["subset"] else "no rows changed")
              + " | " + ", ".join(f"{t} {z(d)}" for t, d in ps.items())
              + f" | {n['pooled']['mae_a']} -> {n['pooled']['mae_b']} | {pr['control']} -> {pr['proposed']} ({pr['pairs']} pairs) | "
              + ("-" if er is None else f"{100 * er:+.2f}%") + f" | {r['status']} |")
    m = out["pick_market/walk_forward_ratio_error"]
    print(f"| pick_market | {m['control']} | - | - | - | - | - | - | - | - | - | - | {m['status']}: {m['with_ratio']} pick-only trades (floor {m['floor']}) |")
    flat = dict(out)
    for pos in ("RB", "TE"):
        flat[f"dyn_cap/rb_te_research_fit/{pos}"] = out["dyn_cap/rb_te_research_fit"][pos]
        print(pos, "rank vs no rank:", out["dyn_cap/rb_te_research_fit"][pos]["rank_vs_no_rank"])
    a = out["dyn_max_age/nested_stale_vs_fill"]
    print("dyn_max_age extended:", {k: a.get("extended_to_730", {}).get(k) for k in ("nested_picks", "proposed", "pooled_optimum", "policy_argmin")},
          "policy argmin", a["policy_argmin"])
    if "extended_to_730" in a:
        print("   extended nested:", a["extended_to_730"]["nested"]["pooled"], {t: d["z"] for t, d in a["extended_to_730"]["nested"]["per_season"].items()},
              a["extended_to_730"]["nested"]["subset"], a["extended_to_730"]["nested"]["verdict"]["verdict"])
    print("all unranked:", {k: v for k, v in out["dyn_max_age/all_unranked_reference"].items() if k != "by_age"})
    for c in out["dyn_max_age/all_unranked_reference"]["by_age"]:
        print("   ", c)
    rr = out["relevant_ppg/nested_fit_filter"]
    print("relevant:", rr["targeted_rows"], rr["rostered_source"], rr["pick_right"], rr["nested"]["subset"], rr["nested"]["pooled_par"])
    for k in ("rookie_comp_pick/nested_mae", "undrafted_pick/nested_mae", "dyn_cap/nested_mae_wr", "dyn_max_age/nested_stale_vs_fill"):
        print(k, "subset", out[k]["nested"]["subset"], "par", out[k]["nested"]["pooled_par"], "keep", out[k]["pick_right"])
    print("undrafted by position:", {p: (v["optimum"], v["own_vs_pooled"]["z"], v["rows"], v["undrafted"]) for p, v in out["undrafted_pick/nested_mae"]["by_position"].items()})
    for k, r in flat.items():
        if isinstance(r, dict) and "curve" in r and "nested" in r:
            print(f"\n{k}: rows {r['rows']} {r['rows_by_season']}; grid {r['grid']}; extended {r['extended']}; plateau {r['plateau']}; "
                  f"control boot share {r['control_boot_share']}; verdict {r['nested']['verdict']['verdict']} "
                  f"({r['nested']['verdict']['path']}; {r['nested']['verdict']['reasons']}); in-sample at {r['fixed_in_sample']['value']}: "
                  f"z {z(r['fixed_in_sample']['pooled'])}, seasons "
                  + ", ".join(f"{t} {z(d)}" for t, d in r["fixed_in_sample"]["per_season"].items())
                  + f", targeted {z(r['fixed_in_sample']['subset'])}")
            for c in r["curve"]:
                print(f"   {str(c['value']):>10} mae {c['mae']:.4f} par {c['mae_par']:.4f} (z {c['par_z']}) gain {c['gain']:+.4f} z {c['z']} "
                      f"pick-right {c['pick_right']} keep {c['keep']} boot {c['boot_share']} {c['by_season']}")


if __name__ == "__main__":
    cmd, scratch = sys.argv[1], Path(sys.argv[2])
    if cmd == "prep":
        prep(scratch, Path(sys.argv[3]) if len(sys.argv) > 3 else None, Path(sys.argv[4]) if len(sys.argv) > 4 else None)
    elif cmd == "score":
        score(scratch, "--record" in sys.argv)
    else:
        table(scratch)
