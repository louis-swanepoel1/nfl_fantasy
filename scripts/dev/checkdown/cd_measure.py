"""QB check-downs, step 1: measure RB usage and the served residual under a new starting QB, 2021-26 (offline; numpy).

    python scripts/dev/checkdown/cd_measure.py      # writes reports/qb_checkdowns_measure.json, .cache/checkdown/rows.json.gz

Research only: nothing is corrected or scored here (reports/registry/qb_checkdowns.jsonl; the primary, shift_all, is
scored by the next step only if the gate below passes).

(c) USAGE, on actual starts. An episode is a (team, season, new QB) whose games meet the registered event with the
    actual starter (0-3 earlier starts for the team this season, 2+ team games, another QB started the majority).
    For every RB with 2+ games under the old QB earlier that season and 1+ in the new starter's event games:
    target share (his targets / team targets), targets, receiving PPR points and PPR points a game, new minus old,
    paired by player-episode, SE clustered by team-season. CONTROL: the same split (old = games before the episode's
    first week, new = the next games, as many as the episode has) on every team whose one QB started all of those
    games that season, so regression to the mean and season drift are not read as a QB effect. Treated minus control
    is the answer. `mate` flags a row where a back with 25%+ of the team's RB touches in one span has no game in the
    other.
(d) RESIDUAL, on expected-starter rows (the registered TARGETED rows): actual - served on graded Blend RB rows for
    the 15 pre-declared gate cells, pooled and by season, SE clustered by team-game (M.cluster).
    GATE: a cell with n >= 40 and |z| >= 2.
Self-check (run on every call): no event, role or old-QB baseline reads a game at or after its own week.
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cd_common as C  # noqa: E402
import numpy as np  # noqa: E402

GATE_N, GATE_Z = 40, 2.0
LABELS = {"starts 1-4": (1, 2, 3, 4), "start 1": (1,), "start 2": (2,), "starts 3-4": (3, 4)}
METRICS = ("tshare", "tgt", "rec_pts", "ppr", "car")
MATE_SHARE = 0.25


# =============================================================================================== (c) usage
def episodes(D):
    """{(team, s, qb): {"w0", "games": [(w, start_no)], "ev": first event}} on actual starts, 2021-26."""
    out = {}
    for (team, s), weeks in sorted(D.weeks.items()):
        if s not in C.T:
            continue
        for w in weeks:
            q = D.starter(team, s, w)
            ev = C.event(D, team, s, w, q)
            if not ev:
                continue
            e = out.setdefault((team, s, q), {"w0": w, "games": [], "ev": ev})
            e["games"].append((w, ev["start_no"]))
    return out


def span_records(D, team, s, old_weeks, new_games, labels, w0, role_cache):
    """Per-RB new-minus-old records and the team-level record for one span pair. old_weeks all < w0 <= new weeks."""
    new_weeks = [w for w, lab in new_games if lab in labels]
    if len(old_weeks) < 2 or not new_weeks:
        return [], None
    assert max(old_weeks) < w0 <= min(w for w, _ in new_games), "old-QB baseline reaches the event week"

    def lines(weeks):
        per, touch, tl = defaultdict(list), defaultdict(float), []
        for w in weeks:
            tt = D.tgt.get((team_key := (team, s, w)), 0.0)
            rbs = D.rb.get(team_key, {})
            if tt > 0:
                tl.append({"rb_tshare": sum(v["tgt"] for v in rbs.values()) / tt, "team_tgt": tt,
                             "rb_rec_pts": sum(v["rec_pts"] for v in rbs.values())})
            for g, v in rbs.items():
                touch[g] += v["car"] + v["tgt"]
                if tt > 0:
                    per[g].append({"tshare": v["tgt"] / tt, "tgt": v["tgt"], "rec_pts": v["rec_pts"], "ppr": v["ppr"],
                                   "car": v["car"]})
        return per, touch, tl

    po, to, teo = lines(old_weeks)
    pn, tn, ten = lines(new_weeks)
    key = (team, s, w0)
    if key not in role_cache:
        role_cache[key] = C.roles(D, team, s, w0)
    rl = role_cache[key]
    so, sn = sum(to.values()) or 1.0, sum(tn.values()) or 1.0
    sig_old = {g for g, v in to.items() if v / so >= MATE_SHARE}
    sig_new = {g for g, v in tn.items() if v / sn >= MATE_SHARE}
    recs = []
    for g in po:
        if len(po[g]) < 2 or g not in pn:
            continue
        r = {"pid": g, "role": rl.get(g, "other"), "n_old": len(po[g]), "n_new": len(pn[g]),
             "mate": bool(any(m != g and m not in pn for m in sig_old) or any(m != g and m not in po for m in sig_new))}
        for m in METRICS:
            a, b = float(np.mean([x[m] for x in po[g]])), float(np.mean([x[m] for x in pn[g]]))
            r["old_" + m], r["new_" + m], r["d_" + m] = a, b, b - a
        recs.append(r)
    trec = None
    if teo and ten:
        trec = {}
        for m in ("rb_tshare", "team_tgt", "rb_rec_pts"):
            a, b = float(np.mean([x[m] for x in teo])), float(np.mean([x[m] for x in ten]))
            trec["old_" + m], trec["new_" + m], trec["d_" + m] = a, b, b - a
    return recs, trec


def usage_rows(D, eps):
    """Treated and control records for every label set: [{..., arm, label, s, cl, vet, w}]."""
    rc, players, teams = {}, [], []
    nochange = {}

    def steady(t, s, weeks):
        k = (t, s, tuple(weeks))
        if k not in nochange:
            st = {D.starter(t, s, w) for w in weeks}
            nochange[k] = len(st) == 1 and None not in st
        return nochange[k]

    all_teams = sorted({t for (t, s) in D.weeks})
    for (team, s, q), e in eps.items():
        tags = {"s": s, "vet": e["ev"]["vet"], "ep": f"{team}-{s}-{q}"}
        for lab, labels in LABELS.items():
            recs, trec = span_records(D, team, s, e["ev"]["old_weeks"], e["games"], labels, e["w0"], rc)
            for r in recs:
                players.append({**r, **tags, "arm": "new QB", "label": lab, "cl": f"{team}-{s}"})
            if trec:
                teams.append({**trec, **tags, "arm": "new QB", "label": lab, "cl": f"{team}-{s}"})
            for t2 in all_teams:
                wk = D.weeks.get((t2, s), [])
                old = [w for w in wk if w < e["w0"]]
                new = [w for w in wk if w >= e["w0"]][:len(e["games"])]
                if len(old) < 2 or not new or not steady(t2, s, old + new):
                    continue
                games = list(zip(new, [x for _, x in e["games"]]))
                recs, trec = span_records(D, t2, s, old, games, labels, e["w0"], rc)
                for r in recs:
                    players.append({**r, **tags, "arm": "no change", "label": lab, "cl": f"{t2}-{s}"})
                if trec:
                    teams.append({**trec, **tags, "arm": "no change", "label": lab, "cl": f"{t2}-{s}"})
    return players, teams


def usage_table(rows, metrics, splits):
    """{split: {metric: {"new QB": stats, "no change": stats, "net": treated - control, levels}}}."""
    out = {}
    for name, f in splits:
        blk = {}
        for m in metrics:
            arm = {}
            for a in ("new QB", "no change"):
                sel = [r for r in rows if r["arm"] == a and f(r)]
                st = C.cl_stats([r["d_" + m] for r in sel], [r["cl"] for r in sel])
                if sel:
                    st["old"] = float(np.mean([r["old_" + m] for r in sel]))
                    st["new"] = float(np.mean([r["new_" + m] for r in sel]))
                arm[a] = st
            arm["net"] = C.diff_stats(arm["new QB"], arm["no change"])
            blk[m] = arm
        out[name] = blk
    return out


def usage_splits(player_level):
    sp = [("pooled 2021-26, starts 1-4", lambda r: r["label"] == "starts 1-4")]
    sp += [(f"season {s}", lambda r, s=s: r["label"] == "starts 1-4" and r["s"] == s) for s in C.T]
    sp += [(c, lambda r, v=v: r["label"] == "starts 1-4" and r["vet"] == v) for c, v in zip(C.EXP_CELLS, (False, True))]
    sp += [(lab, lambda r, lab=lab: r["label"] == lab) for lab in list(LABELS)[1:]]
    if player_level:
        sp += [(f"role {c}", lambda r, c=c: r["label"] == "starts 1-4" and r["role"] == c) for c in C.ROLE_CELLS]
        sp += [("role lead/pass/both", lambda r: r["label"] == "starts 1-4" and r["role"] != "other")]
        sp += [("no other RB in or out", lambda r: r["label"] == "starts 1-4" and not r["mate"]),
               ("another RB in or out", lambda r: r["label"] == "starts 1-4" and r["mate"])]
        sp += [(f"{c} | lead/pass/both", lambda r, v=v: r["label"] == "starts 1-4" and r["vet"] == v
                and r["role"] != "other") for c, v in zip(C.EXP_CELLS, (False, True))]
    return sp


# =============================================================================================== (d) residual
def flag_rows(D, ctx, M, k):
    """Per-row targeted flags from the expected starter (registered TARGETED rows) and each team-game's facts."""
    tg = {}
    n = M.n
    targ, vet, start = np.zeros(n, bool), np.zeros(n, bool), np.zeros(n, int)
    role = np.array(["other"] * n, dtype=object)
    same = np.zeros(n, bool)
    for i in np.flatnonzero(k):
        key = (str(M.team[i]), int(M.season[i]), int(M.week[i]))
        if key not in tg:
            exp = ctx.expected_starter(*key)[0]
            tg[key] = {"exp": exp, "ev": C.event(D, *key, exp), "act": D.starter(*key), "roles": C.roles(D, *key)}
        g = tg[key]
        role[i] = g["roles"].get(str(M.pid[i]), "other")
        same[i] = g["exp"] is not None and g["exp"] == g["act"]
        if g["ev"]:
            targ[i], vet[i], start[i] = True, g["ev"]["vet"], g["ev"]["start_no"]
    return tg, targ, vet, start, role, same


def resid_cell(M, res, m):
    """Pooled and per-season stats of the residual on mask m."""
    out = C.cl_stats(res[m], M.cluster[m])
    if out.get("n"):   # a median should be beaten half the time: clustered z of the share over served against 50%
        out["over_z"] = C.cl_stats((res[m] > 0) - 0.5, M.cluster[m]).get("z")
    out["seasons"] = {}
    for s in C.T:
        ms = m & (M.season == s)
        st = C.cl_stats(res[ms], M.cluster[ms])
        out["seasons"][str(s)] = {x: st.get(x) for x in ("n", "mean", "median", "se", "z", "mae", "share_over")}
    return out


def gate_cells(targ, vet, role):
    cells = [("all targeted", targ)]
    ex = list(zip(C.EXP_CELLS, (targ & ~vet, targ & vet)))
    cells += ex
    cells += [(f"role {c}", targ & (role == c)) for c in C.ROLE_CELLS]
    cells += [(f"{e} | role {c}", m & (role == c)) for e, m in ex for c in C.ROLE_CELLS]
    assert len(cells) == 15
    return cells


# =============================================================================================== self-check
def self_check(D, ctx, tg, eps):
    """Rebuild every event, role and baseline from data cut off before its week; anything that moves used the future."""
    by_week = defaultdict(list)
    for key in tg:
        by_week[(key[1], key[2])].append(key)
    n = ne = 0
    for (s, w), keys in sorted(by_week.items()):
        D2, c2 = D.truncated(s, w), C.truncated_ctx(ctx, s, w)
        assert not any((k[1], k[2]) >= (s, w) for k in D2.tgt), "truncation kept a later game"
        assert not any((k[0], k[1]) >= (s, w) for k in c2.games)
        for key in keys:
            g = tg[key]
            assert D2.starter(*key) is None and key not in D2.rb, "the row's own game is still visible"
            exp2 = c2.expected_starter(*key)[0]
            assert exp2 == g["exp"], f"expected starter of {key} reads its own or a later game"
            assert C.event(D2, *key, exp2) == g["ev"], f"event of {key} reads its own or a later game"
            assert C.roles(D2, *key) == g["roles"], f"roles of {key} read its own or a later game"
            if g["ev"]:
                assert max(g["ev"]["old_weeks"]) < key[2] and g["ev"]["team_games"] >= C.MIN_TEAM_GAMES
                ne += 1
            n += 1
    nu = 0
    for (team, s, q), e in eps.items():
        for w, start_no in e["games"]:
            D2 = D.truncated(s, w)
            ev2 = C.event(D2, team, s, w, q)
            assert ev2 and ev2["start_no"] == start_no and (w != e["w0"] or ev2 == e["ev"])
        D2 = D.truncated(s, e["w0"])
        assert all(x < e["w0"] for x in e["ev"]["old_weeks"])
        for x in e["ev"]["old_weeks"]:
            assert D2.rb.get((team, s, x)) == D.rb.get((team, s, x)) and D2.tgt[(team, s, x)] == D.tgt[(team, s, x)]
            assert D2.starter(team, s, x) == e["ev"]["old"] != q
        assert C.roles(D2, team, s, e["w0"]) == C.roles(D, team, s, e["w0"])
        nu += 1
    return {"team_games_checked": n, "targeted_team_games": ne, "usage_episodes_checked": nu, "passed": True}


def hist_check(D):
    """Starts here against own_model.History.starter_of on every 2020+ team-game (the registered definition)."""
    import own_model_eval as E
    h = E.history_from_cache()
    bad = tot = 0
    for (t, s, w) in D.tgt:
        if s < 2020:
            continue
        tot += 1
        bad += D.starter(t, s, w) != h.starter_of(t, s, w)
    return {"team_games": tot, "starter_differs": bad}


# =============================================================================================== main
def fmt(st, pct=False):
    if not st.get("n"):
        return "n    0"
    k = 100.0 if pct else 1.0
    z = f"{st['z']:+5.1f}" if st.get("z") is not None else "    -"
    return f"n {st['n']:5d}  {st['mean'] * k:+6.2f} +- {(st['se'] or 0) * k:4.2f}  z {z}"


def main():
    t0 = time.time()
    D = C.Data.load()
    ctx = C.build_ctx()
    M, served, src, champ, folder = C.load_blend()
    k = M.graded & np.isin(M.season, C.T) & ~np.isnan(served)
    res = M.y - served
    print(f"loaded in {time.time() - t0:.0f}s; Blend files {folder}; graded RB rows {int(k.sum())}; "
          f"served source {dict(zip(*np.unique(src[k], return_counts=True)))}")
    tg, targ, vet, start, role, same = flag_rows(D, ctx, M, k)
    eps = episodes(D)
    chk = self_check(D, ctx, tg, eps)
    print("self-check:", chk)
    hc = hist_check(D)
    assert hc["starter_differs"] == 0, hc
    print("starts agree with History.starter_of:", hc)
    R = {"spec": "reports/registry/qb_checkdowns.jsonl (shift_all); step 1, nothing scored",
         "blend_files": str(folder), "self_check": chk, "starter_check": hc,
         "rows": {"graded_rb_2021_26": int(k.sum()),
                  "by_source": {str(a): int(b) for a, b in zip(*np.unique(src[k], return_counts=True))},
                  "targeted": int((k & targ).sum()),
                  "by_season": {str(s): {"all": int((k & (M.season == s)).sum()),
                                         "targeted": int((k & targ & (M.season == s)).sum())} for s in C.T}}}

    # ---- events: expected against actual starter ------------------------------------------------------
    ev_keys = [key for key, g in tg.items() if g["ev"]]
    wrong = [key for key in ev_keys if tg[key]["exp"] != tg[key]["act"]]
    act_ev = {(t, s, w) for (t, s, q), e in eps.items() for w, _ in e["games"]}
    missed = [key for key in act_ev if key in tg and not tg[key]["ev"]]
    trunc = sorted({D.names.get(tg[key]["exp"]) for key in ev_keys if not tg[key]["ev"]["vet"]
                    and D.pre.get(tg[key]["exp"], 0) > 0})
    R["events"] = {
        "targeted_team_games": len(ev_keys),
        "by_start_no": {str(n): sum(1 for key in ev_keys if tg[key]["ev"]["start_no"] == n) for n in (1, 2, 3, 4)},
        "first_starts": sum(1 for key in ev_keys if not tg[key]["ev"]["vet"]),
        "veteran": sum(1 for key in ev_keys if tg[key]["ev"]["vet"]),
        "expected_not_actual": len(wrong), "expected_not_actual_share": len(wrong) / max(len(ev_keys), 1),
        "actual_start_events": len(act_ev & set(tg)), "actual_events_not_flagged_before_kickoff": len(missed),
        "usage_episodes": len(eps),
        "career_starts_note": "starts since 2019 from the stats files (most pass attempts) plus starts before 2019 "
                              "from ESPN's weekly QBR file (most plays); under-16 QBs with pre-2019 starts: "
                              + ", ".join(x for x in trunc if x)}
    firsts = [(t, s, e["w0"]) for (t, s, q), e in eps.items() if e["games"][0][1] == 1 and (t, s, e["w0"]) in tg]
    R["events"]["actual_first_starts_flagged_before_kickoff"] = {
        str(y): {"first_starts": sum(1 for x in firsts if x[1] == y),
                 "flagged": sum(1 for x in firsts if x[1] == y and tg[x]["ev"] and tg[x]["exp"] == tg[x]["act"])}
        for y in C.T}
    print("actual first starts seen before kickoff, by season (flagged/all):",
          {y: f"{v['flagged']}/{v['first_starts']}" for y, v in R["events"]["actual_first_starts_flagged_before_kickoff"].items()})
    print(f"\nEVENTS: {len(ev_keys)} targeted team-games (start 1/2/3/4: {R['events']['by_start_no']}), "
          f"first starts {R['events']['first_starts']}, veteran {R['events']['veteran']}; expected starter did not "
          f"start in {len(wrong)} ({100 * R['events']['expected_not_actual_share']:.0f}%); actual-start event games "
          f"{R['events']['actual_start_events']}, of them not flagged before kickoff {len(missed)}")

    # ---- (c) usage ------------------------------------------------------------------------------------
    players, teams = usage_rows(D, eps)
    R["usage"] = {"definition": __doc__.split("(d)")[0].split("(c)")[1].strip(),
                  "players": usage_table(players, METRICS, usage_splits(True)),
                  "teams": usage_table(teams, ("rb_tshare", "team_tgt", "rb_rec_pts"), usage_splits(False))}
    for title, tab, mets in (("RB, paired by player-episode", R["usage"]["players"], ("tshare", "rec_pts", "ppr")),
                             ("team level", R["usage"]["teams"], ("rb_tshare", "rb_rec_pts"))):
        print(f"\n(c) USAGE, {title}: new minus old; treated | no-change control | net")
        for name, blk in tab.items():
            for m in mets:
                a, b, d = blk[m]["new QB"], blk[m]["no change"], blk[m]["net"]
                p = "share" in m
                net = (f"{d['diff'] * (100 if p else 1):+6.2f} +- {d['se'] * (100 if p else 1):4.2f} z {d['z']:+5.1f}"
                       if d.get("z") is not None else "-")
                print(f"  {name:34s} {m:10s} {fmt(a, p)} | {fmt(b, p)} | net {net}")

    # ---- (d) residual ---------------------------------------------------------------------------------
    cells = gate_cells(targ, vet, role)
    R["residual"] = {"gate_cells": {}, "reference": {}, "informational": {}}
    passed = []
    print("\n(d) RESIDUAL actual - served on targeted rows (gate cells)")
    hdr = f"  {'cell':44s} {'n':>5s} {'mean':>6s} {'se':>5s} {'z':>5s} {'median':>6s} {'MAE':>5s} {'over (z v 50%)':>12s}  " \
          + " ".join(f"{s}:n/mean/z" for s in C.T)

    def show(name, st, mark=""):
        if not st.get("n"):
            print(f"  {name:44s}     0")
            return
        z = f"{st['z']:+5.1f}" if st.get("z") is not None else "    -"
        ss = " ".join((f"{v['n']:4d}/{v['mean']:+5.2f}/{v['z']:+4.1f}" if v.get("z") is not None else
                       f"{v.get('n') or 0:4d}/    -/   -") for v in st["seasons"].values())
        print(f"  {name:44s} {st['n']:5d} {st['mean']:+6.2f} {st['se'] or 0:5.2f} {z} {st['median']:+6.2f} "
              f"{st['mae']:5.2f} {100 * st['share_over']:4.0f}% ({st.get('over_z') or 0:+.1f})  {ss} {mark}")

    print(hdr)
    for name, m in cells:
        st = resid_cell(M, res, k & m)
        st["gate"] = bool(st.get("n", 0) >= GATE_N and st.get("z") is not None and abs(st["z"]) >= GATE_Z)
        st["thin"] = st.get("n", 0) < GATE_N
        if st["gate"]:
            passed.append({"cell": name, "n": st["n"], "mean": st["mean"], "se": st["se"], "z": st["z"],
                           "sign": "+" if st["mean"] > 0 else "-"})
        R["residual"]["gate_cells"][name] = st
        show(name, st, "GATE PASSES" if st["gate"] else ("thin (n < 40)" if st["thin"] else ""))
    print("\n  reference: rows that are not targeted")
    ref = [("all not targeted", ~targ)] + [(f"not targeted, role {c}", ~targ & (role == c)) for c in C.ROLE_CELLS]
    for name, m in ref:
        st = resid_cell(M, res, k & m)
        R["residual"]["reference"][name] = st
        show(name, st)
    # the served number is a median and points are skewed right, so a mean residual above 0 is expected on any rows:
    # the gap that matters is targeted minus the same rows' reference
    vs = {}
    for name, m in cells[:7]:
        rname = "all not targeted" if "role" not in name else "not targeted, " + name
        a, b = R["residual"]["gate_cells"][name], R["residual"]["reference"][rname]
        vs[name] = {"reference": rname, **C.diff_stats(a, b), "share_over_targeted": a.get("share_over"),
                    "share_over_reference": b.get("share_over")}
    R["residual"]["targeted_minus_reference"] = vs
    print("\n  targeted minus reference (mean residual; clusters treated as separate)")
    for name, d in vs.items():
        if d.get("z") is not None:
            print(f"  {name:44s} {d['diff']:+6.2f} +- {d['se']:.2f} z {d['z']:+5.1f}   over served "
                  f"{100 * d['share_over_targeted']:.0f}% vs {100 * d['share_over_reference']:.0f}%")
    print("\n  informational (not gate cells)")
    info = [(f"start {n}", targ & (start == n)) for n in (1, 2)] + [
        ("starts 3-4", targ & (start >= 3)), ("expected starter started", targ & same),
        ("expected starter did not start", targ & ~same), ("lead/pass/both", targ & (role != "other"))]
    for name, m in info:
        st = resid_cell(M, res, k & m)
        R["residual"]["informational"][name] = st
        show(name, st)
    st = resid_cell(M, M.y - champ, k & targ)
    R["residual"]["informational"]["own_model (champion) on targeted"] = st
    show("own_model (champion) on targeted", st)

    # what own_model's QB inputs already carry on these rows
    leg = list(M.legacy)
    carry = {}
    for c in ("om_newqb", "om_qbdown", "qb_good_delta", "qb_up", "om_qvol", "om_qcr"):
        v = M.X[:, M.ci[c]].astype(float) if c in M.ci else M.L[:, leg.index(c)].astype(float) if c in leg else None
        if v is None:
            continue
        carry[c] = {"targeted_mean": float(np.nanmean(v[k & targ])), "rest_mean": float(np.nanmean(v[k & ~targ])),
                    "targeted_nonzero_share": float(np.mean(np.nan_to_num(v[k & targ]) != 0)),
                    "by_start_no_nonzero_share": {str(n): float(np.mean(np.nan_to_num(v[k & targ & (start == n)]) != 0))
                                                  for n in (1, 2, 3, 4) if (k & targ & (start == n)).any()}}
    R["existing_inputs_on_targeted"] = carry
    print("\n  own_model QB inputs on targeted rows (mean targeted / rest; share nonzero):")
    for c, v in carry.items():
        print(f"    {c:14s} {v['targeted_mean']:+.3f} / {v['rest_mean']:+.3f}; nonzero {100 * v['targeted_nonzero_share']:.0f}% "
              f"by start {({a: round(100 * b) for a, b in v['by_start_no_nonzero_share'].items()})}")

    R["gate"] = {"passed": bool(passed), "cells": passed, "rule": f"n >= {GATE_N} and |z| >= {GATE_Z:g} of the mean "
                 "residual (actual - served), SE clustered by team-game, seasons pooled", "cells_tested": 15,
                 "cells_with_n_40": sum(1 for v in R["residual"]["gate_cells"].values() if not v["thin"]),
                 "expected_by_chance": "about 0.7 of 15 cells at |z| >= 2 if there were no gap (cells overlap)",
                 "note": "the served number is a median and points are skewed right: read each cell beside its "
                         "reference rows (residual.targeted_minus_reference) and its share over served",
                 "beside_reference": {
                     "not_targeted_mean_residual": R["residual"]["reference"]["all not targeted"]["mean"],
                     "not_targeted_z": R["residual"]["reference"]["all not targeted"]["z"],
                     "all_targeted_minus_reference": vs["all targeted"],
                     "all_targeted_median_residual": R["residual"]["gate_cells"]["all targeted"]["median"],
                     "cells_over_reference_at_2se": [n for n, d in vs.items() if d.get("z") is not None
                                                     and abs(d["z"]) >= GATE_Z]}}
    br = R["gate"]["beside_reference"]
    print(f"  beside the reference: rows that are not targeted have mean residual {br['not_targeted_mean_residual']:+.2f} "
          f"(z {br['not_targeted_z']:+.1f}); targeted minus reference {vs['all targeted']['diff']:+.2f} "
          f"(z {vs['all targeted']['z']:+.1f}); median residual on targeted {br['all_targeted_median_residual']:+.2f}; "
          f"cells 2 SE from their reference: {br['cells_over_reference_at_2se'] or 'none'}")
    print(f"\nGATE: {'PASSED' if passed else 'NOT PASSED'}: {len(passed)} of 15 cells "
          f"({R['gate']['cells_with_n_40']} with n >= 40): "
          + "; ".join(f"{p['cell']} ({p['sign']}, z {p['z']:+.1f}, n {p['n']})" for p in passed))

    C.OUT.write_text(json.dumps(R, indent=1, default=float) + "\n")
    C.WORK.mkdir(parents=True, exist_ok=True)
    idx = np.flatnonzero(k)
    dump = {"blend_files": str(folder), "n_matrix": int(M.n), "served_sum": float(served[k].sum()),
            "fields": ["i", "pid", "season", "week", "team", "cluster", "y", "served", "champ", "source", "targeted",
                       "start_no", "vet", "career", "role", "qb_exp", "qb_old", "exp_started"],
            "rows": [[int(i), str(M.pid[i]), int(M.season[i]), int(M.week[i]), str(M.team[i]), str(M.cluster[i]),
                      float(M.y[i]), float(served[i]), float(champ[i]), str(src[i]), bool(targ[i]), int(start[i]),
                      bool(vet[i]),
                      (g["ev"]["career"] if (g := tg[(str(M.team[i]), int(M.season[i]), int(M.week[i]))])["ev"] else None),
                      str(role[i]), g["exp"], (g["ev"]["old"] if g["ev"] else None), bool(same[i])] for i in idx]}
    with gzip.open(C.ROWS, "wt") as fh:
        json.dump(dump, fh)
    print(f"\nwrote {C.OUT} and {C.ROWS} ({len(idx)} rows, {int((k & targ).sum())} targeted) in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
