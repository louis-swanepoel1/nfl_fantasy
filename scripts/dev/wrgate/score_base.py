"""Rank freshness gate on the Base (own_model): gates, the rolling-origin rule, weights by scrape age (offline).

    python3 scripts/dev/wrgate/score_base.py [--in DIR] [--pos WR RB] [--all-rows]

Reads base.npz (base.py walk). Today's number is the 3-day gate. Rows: own_model_eval's graded rows, Weeks 2-17
(--all-rows: every played row with a score, the Blend's universe). Prints markdown tables, writes base_<pos>.json.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

import lib as L

OUT = Path(os.environ.get("RANKGATE_OUT") or L.SCRIPTS.parent / ".cache" / "rankgate")
STARTERS = {"RB": 12, "WR": 24}


def frame(z, pos, all_rows=False):
    k = (z["pos"] == pos) & (z["week"] <= (18 if all_rows else 17))
    if not all_rows:
        k &= z["graded"].astype(bool)
    F = {n: z[n][k] for n in z if z[n].shape == z["pos"].shape}
    F["has"] = ~np.isnan(F["p1"])
    F["clus"] = np.array([f"{a}|{b}|{t}" for a, b, t in zip(F["season"], F["week"], F["team"])])
    return F


def gate_pred(F, g):
    return np.where(L.open_at(F["age"], F["has"], g), F["p1"], F["p0"])


def subsets(F, pos, today):
    import own_views as OV
    ev = [OV.events({c: (None if np.isnan(F[c][i]) else float(F[c][i])) for c in
                     ("om_newqb", "om_qchg", "qb_good_delta", "om_mate_out", "om_back", "om_newteam")})
          for i in range(len(today))]
    out = {"QB change": np.array([e["qb_change"] for e in ev]), "teammate out": np.array([e["teammate_out"] for e in ev]),
           "returners": np.array([e["returner"] for e in ev]), "new team": np.array([e["new_team"] for e in ev]),
           "backups": F["om_lead"] < 0.5, "weeks 2-4": F["week"] <= 4}
    top = np.zeros(len(today), bool)
    for s, w in L.weeks_of(F["season"], F["week"]):
        i = np.where((F["season"] == s) & (F["week"] == w))[0]
        top[i[np.argsort(-today[i], kind="stable")[:STARTERS[pos]]]] = True
    out[f"starters (top {STARTERS[pos]})"] = top
    return out


def run(z, pos, all_rows=False):
    F = frame(z, pos, all_rows)
    y, se, wk, cl, age, has = F["y"], F["season"], F["week"], F["clus"], F["age"], F["has"]
    today = gate_pred(F, L.TODAY)
    assert float(np.max(np.abs(today - F["std"]))) < 1e-9, "the 3-day selection is not own_model_eval's number"
    cmp_ = lambda b, m=None, a=None: L.compare(y, today if a is None else a, b, se, cl, m)
    res, out = {}, []
    P = {g: gate_pred(F, g) for g in L.GATES}
    out += [f"## {pos}: the Base ({'every played row' if all_rows else 'graded rows, Weeks 2-17'}, {len(y)} rows)", ""]
    # ages
    out += ["### Rows by scrape age (days from the weekly scrape to the game's date)", "",
            "| Season | none | 1 | 2 | 3 | 4 | 5 | 6 | 7+ |", "|---|---|---|---|---|---|---|---|---|"]
    for s in L.TARGETS:
        k = se == s
        a = np.where(has[k], age[k], 0)
        out.append(f"| {s} | " + " | ".join(str(int(((a == v) if v < 7 else (a >= 7)).sum())) for v in range(0, 8)) + " |")
    # what the rank model adds over the rank-free one, by age (the evidence a gate rests on)
    out += ["", "### What the rank model adds over the rank-free model, on the rows of each scrape age", "",
            L.HEAD.replace("Variant", "Scrape age")]
    res["by age"] = {}
    for name, m in [("1 day (Saturday games)", age == 1), ("2 days (Sunday)", age == 2), ("3 days (Monday)", age == 3),
                    ("4-5 days", (age >= 4) & (age <= 5)), ("6 days (Thursday)", age == 6), ("7+ days", age >= 7),
                    ("1-2 days", (age >= 1) & (age <= 2)), ("any age", has)]:
        c = cmp_(F["p1"], m & has, F["p0"])
        res["by age"][name] = c
        out.append(L.row(name, c))
    # gates against today
    out += ["", "### Gates against today's 3-day gate (all rows; the rows that change are the targeted rows)", "",
            L.HEAD.split("\n")[0] + " Rows that change | On those rows (pooled) | On those rows, 2026 |\n"
            + L.HEAD.split("\n")[1] + "---|---|---|"]
    res["gates"] = {}
    for g in L.GATES:
        ch = P[g] != today
        c, t = cmp_(P[g]), (cmp_(P[g], ch) if ch.any() else None)
        res["gates"][g] = {"all": c, "changed": t, "rows changed": int(ch.sum())}
        out.append(L.row(("control: " if g == L.TODAY else "") + L.gate_name(g), c, t)
                   + f" {int(ch.sum())} | {L.cell(t)} | {L.cell(t, 2026)} |")
    # the rolling-origin rule
    cand = {g: P[g] for g in (0, 1, 2, 3, 6, 99)}
    rp, picks = L.rolling_gate(y, se, wk, cand)
    c = cmp_(rp)
    res["rolling gate"] = {"score": c, "picks": picks}
    out += ["", "### The rolling-origin rule (each week served the gate that was best on every earlier week)", "",
            L.HEAD, L.row("rolling choice among never, 1, 2, 3, 6 days, no gate", c, cmp_(rp, rp != today) if (rp != today).any() else None)]
    by = {}
    for s, w, g in picks:
        by.setdefault(s, []).append(g)
    out += ["", "Gate chosen, weeks by season: " + "; ".join(
        f"{s}: " + ", ".join(f"{L.gate_name(g).replace(' (today)', '')} x{v.count(g)}" for g in sorted(set(v))) for s, v in by.items())]
    # continuous alternatives
    lp, tr = L.learned_weights(y, se, wk, F["p0"], F["p1"], age, has)
    dp, tt = L.decay_weights(y, se, wk, F["p0"], F["p1"], age, has)
    c1, c2 = cmp_(lp), cmp_(dp)
    res["weights by age"] = {"score": c1, "last": {n: v[-1] for n, v in tr.items()},
                             "season means": {n: {int(s): float(np.mean([v[i] for i, (a, _) in enumerate(L.weeks_of(se, wk)) if a == s]))
                                                  for s in L.TARGETS} for n, v in tr.items()}}
    res["decay"] = {"score": c2, "tau": tt}
    out += ["", "### A weight by scrape age instead of a gate (fitted each week on earlier walk-forward rows)", "", L.HEAD,
            L.row("free weight per age bucket (1-2, 3, 4-5, 6+ days)", c1, cmp_(lp, lp != today)),
            L.row("one parameter: exp(-(age - 2) / tau)", c2, cmp_(dp, dp != today)), "",
            "| Learned weight | " + " | ".join(str(s) for s in L.TARGETS) + " | last week |", "|---|" + "---|" * 7]
    for n, v in tr.items():
        sm = res["weights by age"]["season means"][n]
        out.append(f"| {n} days | " + " | ".join(f"{sm[s]:.2f}" for s in L.TARGETS) + f" | {v[-1]:.1f} |")
    tb = {}
    for s, w, t in tt:
        tb.setdefault(s, []).append(t)
    out.append("| tau (days) | " + " | ".join("/".join(sorted({('inf' if t > 1e6 else f'{t:g}') for t in tb[s]}, key=str)) for s in L.TARGETS)
               + f" | {'inf' if tt[-1][2] > 1e6 else tt[-1][2]} |")
    # subsets for the gates that matter
    S = subsets(F, pos, today)
    S["Monday rows (scrape 3 days old)"] = has & (age == 3)
    S["Thursday rows (scrape 6 days old)"] = has & (age == 6)
    show = {"2 days": P[2], "no gate": P[99], "6 days": P[6], "weight per age": lp}
    out += ["", "### Subsets: pooled, then 2026 (against today's 3-day gate)", "",
            "| Rows | n | " + " | ".join(f"{n} | {n}, 2026" for n in show) + " |", "|---|---|" + "---|---|" * len(show)]
    res["subsets"] = {}
    for sn, m in S.items():
        cs = {n: cmp_(p, m) for n, p in show.items()}
        res["subsets"][sn] = cs
        out.append(f"| {sn} | {int(m.sum())} | " + " | ".join(f"{L.cell(c)} | {L.cell(c, 2026)}" for c in cs.values()) + " |")
    # player-season view
    out += ["", "### Player-season view (top and bottom 10% of season residuals, 8+ games)", "", L.PS_HEAD]
    res["player seasons"] = {}
    for n, p in show.items():
        v = L.player_seasons(F["pid"], se, wk, y, today, p)
        res["player seasons"][n] = v
        out.append(L.ps_line(n, v))
    return res, out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", default=str(OUT))
    ap.add_argument("--pos", nargs="+", default=["WR", "RB"])
    ap.add_argument("--all-rows", action="store_true")
    x = ap.parse_args()
    z = dict(np.load(Path(x.src) / "base.npz"))
    for pos in x.pos:
        res, lines = run(z, pos, x.all_rows)
        tag = f"base_{pos}{'_all' if x.all_rows else ''}"
        (Path(x.src) / f"{tag}.json").write_text(json.dumps(res, indent=1, default=float))
        (Path(x.src) / f"{tag}.md").write_text("\n".join(lines) + "\n")
        print("\n".join(lines) + "\n")
