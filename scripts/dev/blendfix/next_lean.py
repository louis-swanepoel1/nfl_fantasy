"""Review S1 (reports/blendfix_review.md): the line lean on next week's rows, and its half share in later weeks.
Offline (numpy). reports/blendfix_round.md, "Review fixes".

    .cache/venv/bin/python scripts/dev/blendfix/next_lean.py        # -> .cache/blend/next_lean.json + a table

Rows: the rolling-origin later-weeks history (`scripts/dev/bakeoff/review.py later`, reports/foundation_champion_check.md
8d). At every build week w = 2..16 of 2021-26 next week's rows were built point-in-time (`fs_live.next_week_rows` on
the facts truncated at w plus week w + 1's schedule), and members fitted before w scored them; neutral = the same
members on week w's row with a neutral game. Graded where he played week w + h for the same team (h 1..5).

What is compared, on identical rows:
  base    the shipped next-week number: the later recipe's candidate (RB E6, WR E4, TE E6) + the week's median shift
          (champcheck.shift's constant as of w, read for the week's real rows: review.py stored the first row's,
          0 where that row had no number), floored at 0; later weeks = (next + neutral) / 2 (later_weeks.later_value).
  lean    next week leaned toward the champion by blend_model.lean_weight(week w + 1's implied total) through
          blend_model.lean itself; later weeks = (leaned next + neutral) / 2. Neutral never leans.
  control base against itself (exactly 0).

The implied total is week w + 1's line in nflverse's schedule: the closing line. The store keeps no line as it stood a
week ahead, so the live build's look-ahead line is not what was scored here (said in the report).
Paired by row, SE clustered by target team-game, seasons at equal weight (review._paired, as section 8d).
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev" / "bakeoff"):
    sys.path.insert(0, str(p))

import blend_model as BM  # noqa: E402
import champcheck as C  # noqa: E402
import data as D  # noqa: E402
import review as RV  # noqa: E402

OUT = ROOT / ".cache" / "blend" / "next_lean.json"
STARTERS = {"WR": 24, "RB": 12, "TE": 12}


def week_shift(pos, c):
    """{(s, w): the median shift constant as of w} for the candidate c on the bake-off matrix."""
    M = D.Mat(pos)
    cand = C.candidates(pos, M)
    _, const = C.shift(M, cand[c], return_const=True)
    out = {}
    ok = ~np.isnan(cand[c])
    for s, w, k, v in zip(M.season.tolist(), M.week.tolist(), ok, const):
        if k:
            out.setdefault((int(s), int(w)), float(v))
    return out


def implied_of(pos, s, w):
    f = RV.LATER / f"next_{s}_{w}.json.gz"
    N = json.loads(gzip.decompress(f.read_bytes()))
    return {r["pid"]: r.get("implied") for r in N["rows"][pos]}


def rows(pos):
    c = RV.LATER_CANDS[pos]
    recs = json.loads((RV.LATER / f"recs_{pos}.json").read_text())
    K = week_shift(pos, c)
    imp = {}
    out = []
    for r in recs:
        sw = (r["s"], r["w"])
        if sw not in imp:
            imp[sw] = implied_of(pos, *sw)
        k = K.get(sw, 0.0)
        n1, n1c = r[c + "|flat"], r["champ|flat"]                  # next week: the candidate, the champion
        n0 = 2 * r[c] - n1 if r["h"] > 1 else None                 # neutral (later weeks only)
        i1 = imp[sw].get(r["pid"])
        wt = BM.lean_weight(i1, pos)
        b1 = max(n1 + k, 0.0)
        l1 = BM.lean(b1, None, n1c, None, wt)[0]
        if r["h"] == 1:
            base, lean = b1, l1
        else:
            b0 = max(n0 + k, 0.0)
            base, lean = 0.5 * (b1 + b0), 0.5 * (l1 + b0)
        out.append({"s": r["s"], "w": r["w"], "h": r["h"], "pid": r["pid"], "y": r["y"], "cl": r["cl"],
                    "base": base, "lean": lean, "champ_next": n1c, "w_lean": wt, "implied": i1})
    return out


def control(rs):
    """The no-change control: the mean paired difference of base against itself (must be exactly 0)."""
    y = np.array([r["y"] for r in rs])
    e = np.abs(np.array([r["base"] for r in rs]) - y)
    return {"n": len(rs), "diff": float((e - e).mean())}


def top_mask(rs, n):
    """Each origin's top n by the champion's next-week number (the rows a lineup turns on)."""
    by = {}
    for r in rs:
        by.setdefault((r["s"], r["w"], r["h"]), []).append(r)
    keep = set()
    for grp in by.values():
        for r in sorted(grp, key=lambda x: -x["champ_next"])[:n]:
            keep.add(id(r))
    return [r for r in rs if id(r) in keep]


def table(pos):
    rs = rows(pos)
    out = {}
    for label, hs in (("next week", (1,)), ("later weeks (w+2..w+5)", RV.HORIZONS)):
        sub = [r for r in rs if r["h"] in hs]
        ext = [r for r in sub if r["w_lean"] > 0]
        res = {"rows": len(sub), "leaned_rows": len(ext), "no_implied": sum(1 for r in sub if r["implied"] is None),
               "control": control(sub), "lean": RV._paired(sub, "base", "lean"),
               "extreme": RV._paired(ext, "base", "lean") if ext else None,
               "top": RV._paired(top_mask(sub, STARTERS[pos]), "base", "lean")}
        r26 = res["lean"]["seasons"].get(2026)
        res["sound"] = bool(res["lean"]["z"] >= -1 and (r26 is None or r26[1] >= -1)
                            and (res["extreme"] is None or res["extreme"]["z"] >= -1))
        out[label] = res
    return out


def fmt(x):
    if not x or not x.get("n"):
        return "—"
    return f"{x['pct']:+.2f}% (z {x['z']:+.1f})"


def main():
    res = {p: table(p) for p in ("RB", "WR", "TE")}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True))
    print("| Position, view | Rows (leaned) | Control | Lean vs unleaned | Seasons + | 2021 .. 2026 % | 2026 | "
          "Extreme-line rows | Top | Sound |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for p, d in res.items():
        for label, r in d.items():
            L = r["lean"]
            yrs = " ".join(f"{L['seasons'][s][0]:+.2f}" for s in sorted(L["seasons"]))
            r26 = L["seasons"].get(2026)
            print(f"| {p} {label} | {r['rows']} ({r['leaned_rows']}) | {r['control']['diff']:+.4f} | {fmt(L)} | "
                  f"{L['positive']}/{len(L['seasons'])} | {yrs} | "
                  f"{'—' if r26 is None else f'{r26[0]:+.2f}% (z {r26[1]:+.1f})'} | {fmt(r['extreme'])} | "
                  f"{fmt(r['top'])} | {'pass' if r['sound'] else 'fail'} |")
    return res


if __name__ == "__main__":
    main()
