"""Mix re-walk T2: the teammate-in-doubt mix (with_without.MIX) scored on the served (Blend) number.

    PY scripts/dev/mixrewalk/mix.py register   # the one diagnostic this tool adds, before any score
    PY scripts/dev/mixrewalk/mix.py walk       # the Base model's rolling-origin walk on today's rows (scratch)
    PY scripts/dev/mixrewalk/mix.py score      # every registered variant of mix_rewalk_ALL / _RB / _WR / _TE
    PY scripts/dev/mixrewalk/mix.py check      # each recorded verdict recomputed from its saved seasons

Registered in reports/registry/mix_rewalk.jsonl (commit 559da1ba) before any score. Rows: the week files of
`scripts/research_teammate_doubt.py rows` in MIX_SCRATCH/rows (every week 2020-26 must be there, or nothing is
scored). Base walk: research_teammate_doubt.main_check's loop (the same fit predicts the base, sits and plays
rows; asserted equal to own_model_eval.walk, so it fits with that walk's fit_gated / predict_gated, the
rank-gated pair own_model serves today, where the 7 Dec loop called fit_np once); main_check is never called. Served number: scripts/dev/
rescoregaps/trig.py frame() (the walk-forward 'ship' series of origin/blend-train's served export through the
leans) times blend_model.trigger_recent's factor, floored at 0, joined to the rows by season, week, gsis id.
delta = sum over the row's 'doubt' flips (both states, the mate's own row excluded) of
[p x plays + (1 - p) x sits - base]; B = max(0, A + delta), as with_without.mix lands it live.
Scoring: common.per_season (paired, SE clustered by team-game), protocol.verdict under the season rule, pick-right
on close pairs (A's two numbers within 1.0) on all pairs and on pairs holding a moved row.

Offline, numpy. Writes only under MIX_SCRATCH, reports/mix_rewalk.json and result lines in the registry. Not
read by any build. Nothing is switched.
"""
from __future__ import annotations

import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve()
SCR = Path(os.environ.get("MIX_SCRATCH", "/tmp/claude-0/s/411218860976/scratchpad/mixrewalk"))
os.environ["TD_SCRATCH"] = str(SCR / "rows")              # before the import: never this checkout's .cache
os.environ["TD_OUT"] = str(SCR / "td_unused.json")
os.environ["TD_REG"] = str(SCR / "td_unused.jsonl")
os.environ.setdefault("RESCORE_SCRATCH", str(SCR / "trig"))
sys.path.insert(0, str(HERE.parents[1] / "rescoregaps"))

import common as G  # noqa: E402
import trig as T  # noqa: E402

np, P, ROOT = G.np, G.P, G.ROOT
import research_teammate_doubt as TD  # noqa: E402

REG = ROOT / "reports" / "registry" / "mix_rewalk.jsonl"
OUT = ROOT / "reports" / "mix_rewalk.json"
SKILL = TD.SKILL
IDEAS = {"ALL": "mix_rewalk_ALL", "RB": "mix_rewalk_RB", "WR": "mix_rewalk_WR", "TE": "mix_rewalk_TE"}
PRIMARY = "served_mix_p_play"
FORM7 = "base_mix_p_play_7dec_form"
VARIANTS = (PRIMARY, "base_mix_p_play", "served_plays", "served_sits", "served_oracle",
            "served_mix_all_rows_with_base", FORM7)
FORM7_SPEC = ("Diagnostic, added by the T2 worker before any score: the 7 Dec comparison exactly as it was made "
              "(teammate_doubt.jsonl mix / mix_p_play): A = the Base model's own walk number, B = A + delta with no "
              "floor at 0, on every graded 2021-26 row with a Base walk number (no Blend join). It says whether the "
              "7 Dec table's 2022 reading holds on today's rows. Never adoptable.")
KEYS = ("gain", "se", "z", "n", "pct")
WALK = SCR / "mix_walk.npz"


def log(*a):
    print(*a, flush=True)


def rows_complete():
    want = [(s, w) for s in range(P.FIRST_SEASON, P.CURRENT + 1) for w in TD.weeks(s)]
    missing = [(s, w) for s, w in want if not (TD.SCRATCH / f"rows_{s}_{w:02d}.json.gz").exists()]
    return len(want), missing


def register():
    reg = P.Registry(REG)
    for idea in IDEAS.values():
        assert reg.primary(idea) == PRIMARY, (idea, reg.primary(idea))
        if reg.entry(idea, FORM7) is None:
            reg.register(idea, FORM7, FORM7_SPEC, primary=False)
            log("registered", idea, FORM7)


def variant_rows(base, flips):
    """research_teammate_doubt.main_check's variant rows: (rows, [(flip index, side, base index)], base index)."""
    bidx = {}
    for i, r in enumerate(base):
        bidx.setdefault(TD.ident(r), i)
    vrows, vmap = [], []
    for fi, f in enumerate(flips):
        for side in ("sits", "plays"):
            for r in f[side]:
                i = bidx.get(TD.ident(r))
                if i is None or r["pos"] not in SKILL or r.get("gsis") == f["mate"]["gsis"]:
                    continue
                vrows.append(r)
                vmap.append((fi, 0 if side == "sits" else 1, i))
    return vrows, vmap, bidx


def walk():
    import calibrate as C
    import own_model as OM
    import own_model_eval as E

    t0 = time.time()
    n, missing = rows_complete()
    assert not missing, f"rows incomplete: {len(missing)} of {n} weeks missing, e.g. {missing[:3]}"
    base, flips = TD.load()
    log(f"rows {len(base)}, flips {len(flips)}, weeks {n} ({time.time() - t0:.0f}s)")
    D = C.Data(base, C.opponents())
    cols = E.Cols(D)
    vrows, vmap, _ = variant_rows(base, flips)
    DV = C.Data(vrows, C.opponents())
    colsV = E.Cols(DV)
    today = np.full(D.n, np.nan)
    vpred = np.full(DV.n, np.nan)
    for s in E.TARGETS:
        for w in C.proto_weeks(s):
            test_all = D.graded & (D.season == s) & (D.week == w)
            if not test_all.any():
                continue
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for pos in SKILL:
                test = test_all & (D.pos == pos)
                if not test.any():
                    continue
                # own_model_eval.walk's own two calls (the rank-gated pair, own_model.NEEDS): main_check's
                # single fit_np no longer equals that walk on this branch
                names = OM.FEATURES[pos]
                pr = E.fit_gated(D, cols, train, pos, s, names, OM.RIDGE.get(pos, 1.0), True, None)
                today[test] = E.predict_gated(D, cols, pr, test, pos, names)
                vt = (DV.season == s) & (DV.week == w) & (DV.pos == pos)
                if vt.any():
                    vpred[vt] = E.predict_gated(DV, colsV, pr, vt, pos, names)
        log(f"walked {s} ({time.time() - t0:.0f}s)")
    ref = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=SKILL)
    same = bool(np.array_equal(np.nan_to_num(ref, nan=-9e9), np.nan_to_num(today, nan=-9e9)))
    assert same, "the hand walk differs from own_model_eval.walk"
    np.savez(WALK, today=today, vpred=vpred, vmap=np.array(vmap, int).reshape(-1, 3), n=D.n, flips=len(flips),
             fields_version=getattr(OM, "FIELDS_VERSION", -1))
    log(f"hand walk equals own_model_eval.walk: {same}; wrote {WALK} ({time.time() - t0:.0f}s)")


def flag_pairs(rows, a, b, flag, close=G.CLOSE):
    """Pick-right of A and of B on A's close pairs that hold at least one flagged row (pairs as
    pairwise.hit_rate counts them; share_window.flag_pairs' rule), and the pairs B orders the other way."""
    groups = defaultdict(list)
    for (g, y), x, z, f in zip(rows, a, b, flag):
        if x == x and y == y and z == z:
            groups[g].append((float(x), float(y), float(z), bool(f)))
    n = flipped = 0
    ha = hb = fa = fb = 0.0
    for g in groups:
        rs = sorted(groups[g])
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                if rs[j][0] - rs[i][0] > close:
                    break
                if not (rs[i][3] or rs[j][3]):
                    continue
                h = G.PW.hit(rs[i][0], rs[j][0], rs[i][1], rs[j][1])
                ho = G.PW.hit(rs[i][2], rs[j][2], rs[i][1], rs[j][1])
                if h is None or ho is None:
                    continue
                n += 1
                ha += h
                hb += ho
                if (rs[i][0] > rs[j][0]) != (rs[i][2] > rs[j][2]):
                    flipped += 1
                    fa += h
                    fb += ho
    return {"close": close, "pairs": n, "a_hit": ha / n if n else None, "b_hit": hb / n if n else None,
            "flipped": flipped, "flipped_a_right": fa, "flipped_b_right": fb}


def served_numbers(D, gsis):
    """(served number per base row or nan, join table). Served = frame base x (1 + trigger delta), floored at 0
    (trig.compare's B: blend_model.apply_trigger), joined within position by season, week, gsis."""
    served = np.full(D.n, np.nan)
    ym = np.full(D.n, np.nan)
    clm = np.array([None] * D.n, object)
    join = {}
    for pos in SKILL:
        M, b0, rows, k = T.frame(pos, T.WF_SERVED)
        d, _ = T.factors(pos, rows)
        num = np.where(np.isnan(b0), b0, np.maximum(b0 * (1.0 + d), 0.0))
        key = {}
        for j in np.where(k)[0]:
            kk = (int(M.season[j]), int(M.week[j]), str(M.pid[j]))
            assert kk not in key, ("duplicate frame row", pos, kk)
            key[kk] = j
        hit = set()
        for i in np.where(D.pos == pos)[0]:
            j = key.get((int(D.season[i]), int(D.week[i]), gsis[i]))
            if j is None:
                continue
            served[i], ym[i], clm[i] = num[j], M.y[j], M.cluster[j]
            hit.add(j)
        per = {}
        for s in G.SEASONS:
            fk = int((k & (M.season == s)).sum())
            fj = sum(1 for j in hit if M.season[j] == s)
            per[int(s)] = {"frame_rows": fk, "frame_rows_with_a_base_row": fj}
        join[pos] = {"frame_rows": int(k.sum()), "frame_rows_with_a_base_row": len(hit), "seasons": per,
                     "trigger_moved_frame_rows": int((k & (d != 0)).sum())}
    return served, ym, clm, join


def score():
    import calibrate as C

    t0 = time.time()
    n_weeks, missing = rows_complete()
    assert not missing, f"rows incomplete: {len(missing)} of {n_weeks} weeks; nothing scored"
    tip = os.popen(f"git -C {ROOT} rev-parse --short=8 origin/blend-train").read().strip()
    assert tip == T.WF_SERVED, f"origin/blend-train moved: {tip} (trig.py names {T.WF_SERVED})"
    reg = P.Registry(REG)
    for idea in IDEAS.values():
        for v in VARIANTS:
            e = reg.entry(idea, v)
            assert e is not None and e["primary"] == (v == PRIMARY) and e.get("result") is None, (idea, v)
    base, flips = TD.load()
    D = C.Data(base, C.opponents())
    W = np.load(WALK)
    assert int(W["n"]) == D.n and int(W["flips"]) == len(flips), "the saved walk is not of these rows"
    today, vpred = W["today"], W["vpred"]
    vrows, vmap, bidx = variant_rows(base, flips)
    assert len(vmap) == len(vpred) and np.array_equal(np.array(vmap, int).reshape(-1, 3), W["vmap"])
    gsis = [str(r.get("gsis") or "") for r in base]
    teams = [r.get("team") for r in base]
    pair = defaultdict(dict)
    for j, (fi, side, i) in enumerate(vmap):
        pair[(i, fi)][side] = vpred[j]
    for f in flips:
        r0 = f["sits"][0]
        j = bidx.get((r0["season"], r0["week"], f["mate"]["pos"], f["mate"]["gsis"], f["mate"]["name"]))
        f["mate_played"] = bool(j is not None and base[j].get("played"))
        f["sw"] = (r0["season"], r0["week"])

    pfn = {"p_play": lambda f: min(max(float(f["mate"]["p_play"]), 0.0), 1.0), "plays": lambda f: 1.0,
           "sits": lambda f: 0.0, "oracle": lambda f: 1.0 if f["mate_played"] else 0.0}
    delta = {k: np.zeros(D.n) for k in pfn}
    moved = np.zeros(D.n, bool)
    row_flips = defaultdict(list)
    for (i, fi), v in pair.items():
        f = flips[fi]
        if "doubt" not in f["mate"]["kinds"] or 0 not in v or 1 not in v or np.isnan(today[i]) \
                or np.isnan(v[0]) or np.isnan(v[1]):
            continue
        moved[i] = True
        row_flips[i].append(fi)
        for k, fn in pfn.items():
            p = fn(f)
            delta[k][i] += p * v[1] + (1 - p) * v[0] - today[i]
    log(f"rows {D.n}, doubt flips {sum('doubt' in f['mate']['kinds'] for f in flips)}, rows with a flip "
        f"{int(moved.sum())} ({time.time() - t0:.0f}s)")

    served, ym, clm, join = served_numbers(D, gsis)
    in_frame = np.isin(D.season, G.SEASONS) & np.isin(D.pos, SKILL)
    F = SimpleNamespace(graded=D.graded & in_frame, season=D.season, y=D.actual, cluster=D.cluster)
    has_base = F.graded & ~np.isnan(today)
    joined = has_base & ~np.isnan(served)
    both = ~np.isnan(served) & ~np.isnan(D.actual)
    y_diff = float(np.abs(ym[both] - D.actual[both]).max()) if both.any() else None
    cl_same = float(np.mean([str(clm[i]) == str(D.cluster[i]) for i in np.where(~np.isnan(served))[0]]))
    for pos in SKILL:
        pm = D.pos == pos
        jp = join[pos]
        jp.update(base_graded_rows=int((F.graded & pm).sum()), base_rows_with_walk=int((has_base & pm).sum()),
                  scored_rows=int((joined & pm).sum()),
                  served_but_not_base_graded_or_walked=int((~np.isnan(served) & pm & in_frame & ~has_base).sum()),
                  base_rows_without_served=int((has_base & pm & np.isnan(served)).sum()),
                  moved_scored=int((joined & pm & moved).sum()),
                  moved_dropped_by_join=int((has_base & pm & moved & np.isnan(served)).sum()))
        for s in G.SEASONS:
            ps = pm & (D.season == s)
            jp["seasons"][int(s)].update(base_rows_with_walk=int((has_base & ps).sum()),
                                         scored_rows=int((joined & ps).sum()),
                                         join_rate_of_base=float((joined & ps).sum() / max((has_base & ps).sum(), 1)),
                                         join_rate_of_frame=float((joined & ps).sum() / max(jp["seasons"][int(s)]["frame_rows"], 1)))
        log(pos, json.dumps({k: v for k, v in jp.items() if k != "seasons"}))
    log(f"y of the frame vs the rows: max |diff| {y_diff}; team-game label equal on {cl_same:.4f}")

    floor = lambda x: np.where(np.isnan(x), x, np.maximum(x, 0.0))      # noqa: E731
    filled = np.where(np.isnan(served), today, served)
    spec = {   # variant: (A, B, row mask before the position)
        PRIMARY: (served, floor(served + delta["p_play"]), joined),
        "base_mix_p_play": (today, floor(today + delta["p_play"]), joined),
        "served_plays": (served, floor(served + delta["plays"]), joined),
        "served_sits": (served, floor(served + delta["sits"]), joined),
        "served_oracle": (served, floor(served + delta["oracle"]), joined),
        "served_mix_all_rows_with_base": (filled, floor(filled + delta["p_play"]), has_base),
        FORM7: (today, today + delta["p_play"], has_base),
    }
    floor_binds = {v: int((m & moved & ((a + delta[{"served_plays": "plays", "served_sits": "sits",
                                                    "served_oracle": "oracle"}.get(v, "p_play")]) < 0)).sum())
                   for v, (a, b, m) in spec.items()}

    def grp(idx):
        return [((str(D.pos[i]), int(D.season[i]), int(D.week[i])), float(D.actual[i])) for i in idx]

    def one(idea_pos, variant):
        a, b, m = spec[variant]
        pm = np.isin(D.pos, SKILL) if idea_pos == "ALL" else (D.pos == idea_pos)
        k = m & pm
        ctl = G.per_season(F, a, a, k)
        assert len(ctl) == 6 and all(x["gain"] == 0.0 and x["se"] == 0.0 for x in ctl.values()), "control is not 0"
        per = G.per_season(F, a, b, k)
        assert sorted(per) == list(G.SEASONS) and all(x["z"] is not None for x in per.values())
        tper = G.per_season(F, a, b, k & moved)
        targeted = dict(G.pooled(tper), rows=int((k & moved).sum()),
                        seasons={s: {x: v.get(x) for x in KEYS + ("mae_a", "mae_b")} for s, v in tper.items()})
        idea = IDEAS[idea_pos]
        v = P.verdict(per, subset=targeted, sound=TD.SOUND_MIX, registry_entry=reg.entry(idea, variant))
        assert v["rule"] == "season-equal-r2-2026-12-24", v["rule"]
        idx = np.where(k & ~np.isnan(a) & ~np.isnan(b))[0]
        rows = grp(idx)
        picks = G.close_pairs(rows, a[idx].tolist(), b[idx].tolist(), close=G.CLOSE)
        picks_m = flag_pairs(rows, a[idx].tolist(), b[idx].tolist(), moved[idx].tolist())
        mae_a = float(np.abs(D.actual[idx] - a[idx]).mean())
        mae_b = float(np.abs(D.actual[idx] - b[idx]).mean())
        res = G.result(per, targeted, v, picks, mae_a, {
            "rows": "research_teammate_doubt.py rows on this branch, 25 Dec 2026 (scratch)",
            "served": f"origin/blend-train {T.WF_SERVED} wf ship series, leans as main, trigger on (trig.py frame x factor)",
            "base_walk": "own_model rolling origin, equals own_model_eval.walk"}, {
            "pos": idea_pos, "rows": int(len(idx)), "moved": int((k & moved).sum()), "control": 0.0,
            "mae_a": mae_a, "mae_b": mae_b, "season_mae": {int(s): {"a": x["mae_a"], "b": x["mae_b"]} for s, x in per.items()},
            "pick_right_moved_pairs": picks_m, "floor_binds_rows": floor_binds[variant],
            "adoptable": variant == PRIMARY})
        return res, a, b, k

    out = {"rule": P.RULE, "wf_served": T.WF_SERVED, "weeks": n_weeks, "rows": D.n, "flips": len(flips),
           "doubt_flips": sum("doubt" in f["mate"]["kinds"] for f in flips), "walk_equals_own_model_eval": True,
           "join": join, "frame_vs_rows": {"max_abs_y_diff": y_diff, "team_game_label_equal": cl_same},
           "results": {}, "drivers": {}}
    pending = []
    for idea_pos in ("ALL",) + SKILL:
        for variant in VARIANTS:
            res, a, b, k = one(idea_pos, variant)
            out["results"][f"{IDEAS[idea_pos]}/{variant}"] = res
            pending.append((IDEAS[idea_pos], variant, res))
            p, t, pk, pm_ = res["pooled"], res["targeted"], res["pick_right"], res["pick_right_moved_pairs"]
            log(f"{idea_pos:3s} {variant:30s} n {res['rows']} moved {res['moved']} MAE {res['mae_a']:.4f}->{res['mae_b']:.4f} "
                f"{p['gain_exact']:+.5f} ({100 * p['pct_exact']:+.3f}%) z {p['z_exact']:+.2f} | "
                + " ".join(f"{x['z']:+.2f}" for x in res["seasons"].values())
                + f" | moved z {t.get('z_exact', t.get('z'))} | picks {pk['a_hit']:.4f}->{pk['b_hit']:.4f} n {pk['pairs']} "
                f"flip {pk['flipped']} ({pk['flipped_a_right']}/{pk['flipped_b_right']}); moved pairs "
                f"{pm_['a_hit']:.4f}->{pm_['b_hit']:.4f} n {pm_['pairs']} | adopt {res['verdict']['adopt']} "
                f"{res['verdict']['path']} {res['verdict']['reasons']} block {res['season_block']}")
            # what drove a season below z -2 (a description, never a tuning input)
            if variant in (PRIMARY, "base_mix_p_play", FORM7):
                for s, x in res["seasons"].items():
                    if x["z"] is not None and x["z"] < P.SEASON_BLOCK_Z:
                        tw = defaultdict(lambda: [0.0, 0, set()])
                        for i in np.where(k & moved & (D.season == int(s)) & ~np.isnan(a) & ~np.isnan(b))[0]:
                            c = tw[(int(D.season[i]), int(D.week[i]), teams[i])]
                            c[0] += abs(a[i] - D.actual[i]) - abs(b[i] - D.actual[i])
                            c[1] += 1
                            c[2].update(row_flips[i])
                        n_s = x["n"]
                        top = sorted(tw.items(), key=lambda kv: kv[1][0])[:10]
                        out["drivers"][f"{IDEAS[idea_pos]}/{variant}/{s}"] = {
                            "season_gain_sum": x["gain"] * n_s, "team_weeks_moved": len(tw),
                            "team_weeks_worse": sum(1 for c in tw.values() if c[0] < 0),
                            "top10": [{"season": key[0], "week": key[1], "team": key[2], "sum_gain": c[0], "rows": c[1],
                                       "mates": [{"name": flips[fi]["mate"]["name"], "pos": flips[fi]["mate"]["pos"],
                                                  "status": flips[fi]["mate"]["status"],
                                                  "p_play": flips[fi]["mate"]["p_play"],
                                                  "played": flips[fi]["mate_played"]} for fi in sorted(c[2])]}
                                      for key, c in top]}
    # the 7 Dec table beside today's (RB and ALL), from the saved report
    old = json.loads((ROOT / "reports" / "research_teammate_doubt.json").read_text())
    out["vs_7dec"] = {}
    for pos in ("RB", "ALL"):
        o = old["mix"]["mix_p_play"][pos]
        out["vs_7dec"][pos] = {
            "7dec_base": {"seasons": {s: {x: d.get(x) for x in ("n", "gain", "se", "z")} for s, d in o["seasons"].items()},
                          "pooled": o["pooled"], "targeted": o["targeted"]},
            "today_base_7dec_form": {x: out["results"][f"{IDEAS[pos]}/{FORM7}"][x] for x in ("seasons", "pooled", "rows", "moved")},
            "today_base_joined_rows": {x: out["results"][f"{IDEAS[pos]}/base_mix_p_play"][x] for x in ("seasons", "pooled", "rows", "moved")},
            "today_served": {x: out["results"][f"{IDEAS[pos]}/{PRIMARY}"][x] for x in ("seasons", "pooled", "rows", "moved")}}
    out["info_7dec"] = {k: old["info"].get(k) for k in ("rows", "flips", "variant_rows")} | {
        "doubt_rows": old["info"]["doubt"]["rows"], "doubt_flips": old["info"]["doubt"]["flips"]}
    # everything computed and asserted: now record, then save
    for idea, variant, res in pending:
        G.record(reg, idea, variant, res)
    a, b, _ = spec[PRIMARY]
    np.savez_compressed(SCR / "mix_rows.npz", season=D.season, week=D.week, pos=D.pos, pid=np.array(gsis),
                        team_game=D.cluster, y=D.actual, graded=F.graded, A=a, B=b, delta=delta["p_play"],
                        moved=moved, base_own=today, scored=joined)
    (SCR / "mix_results.json").write_text(json.dumps(G.plain(out), indent=1))
    compact = dict(out)
    compact["results"] = {k: {x: r[x] for x in ("pos", "rows", "moved", "mae_a", "mae_b", "seasons", "pooled", "targeted",
                                                "wins_or_ties", "season_block", "pick_right", "pick_right_moved_pairs",
                                                "verdict", "floor_binds_rows", "adoptable")}
                          for k, r in out["results"].items()}
    OUT.write_text(json.dumps(G.plain(compact), indent=1) + "\n")
    log(f"recorded {len(pending)} lines; wrote {OUT} ({time.time() - t0:.0f}s)")


def check():
    """Every mix result line: registered before its result, and its verdict equals protocol.verdict recomputed
    from the line's saved per-season numbers."""
    reg = P.Registry(REG)
    n = 0
    for idea in IDEAS.values():
        for variant in VARIANTS:
            e = reg.entry(idea, variant)
            r = e["result"]
            assert r is not None, (idea, variant, "no result line")
            assert e["registered_at"] < e["result_at"], (idea, variant)
            per = {int(s): dict(d, mae_a=r["season_mae"][s]["a"], mae_b=r["season_mae"][s]["b"])
                   for s, d in r["seasons"].items()}
            v = P.verdict(per, subset=r["targeted"], sound=TD.SOUND_MIX, registry_entry=dict(e, result=None, result_at=None))
            got = {x: v.get(x) for x in ("adopt", "path", "reasons")}
            want = {x: r["verdict"].get(x) for x in ("adopt", "path", "reasons")}
            assert got == want, (idea, variant, got, want)
            n += 1
            if variant == PRIMARY:
                log(idea, variant, got)
    log(f"{n} lines: registered before the result, verdict recomputed equals the recorded one")


if __name__ == "__main__":
    {"register": register, "walk": walk, "score": score, "check": check}[sys.argv[1]]()
