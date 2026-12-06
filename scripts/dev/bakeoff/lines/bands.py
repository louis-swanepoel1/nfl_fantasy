"""Q1/Q5: shipped recipe vs the champion by bands of the game lines (offline; numpy).

    .cache/venv/bin/python scripts/dev/bakeoff/lines/bands.py WR [extra series ...] > out.md

Per band: n, champion and ship MAE, gain of each series over the champion (paired, SE clustered by team-game,
seasons weighted equally as score.compare), signed bias (mean prediction - actual). All rows, then starters
(each week's top 24 WR / 12 RB / 12 TE by the champion's number)."""
from __future__ import annotations

import sys

import numpy as np

import common as C

TOP = {"WR": 24, "RB": 12, "TE": 12}


def bands(M):
    imp, sp, tot = C.col(M, "t_g_implied"), C.col(M, "t_g_spread"), C.col(M, "g_total")
    out = {"Team implied total": [
        ("<=13", imp <= 13), ("13-16", (imp > 13) & (imp <= 16)), ("16-19", (imp > 16) & (imp <= 19)),
        ("19-23", (imp > 19) & (imp <= 23)), ("23-27", (imp > 23) & (imp <= 27)), ("27+", imp > 27)],
        "Spread (team's side; + = favourite)": [
        ("dog 10+", sp <= -10), ("dog 7-10", (sp > -10) & (sp <= -7)), ("dog 3-7", (sp > -7) & (sp <= -3)),
        ("+-3", (sp > -3) & (sp < 3)), ("fav 3-7", (sp >= 3) & (sp < 7)), ("fav 7-10", (sp >= 7) & (sp < 10)),
        ("fav 10+", sp >= 10)],
        "Game total": [
        ("<=37", tot <= 37), ("37-41", (tot > 37) & (tot <= 41)), ("41-45", (tot > 41) & (tot <= 45)),
        ("45-49", (tot > 45) & (tot <= 49)), ("49+", tot > 49)]}
    return out


def extreme(M):
    imp, sp = C.col(M, "t_g_implied"), C.col(M, "t_g_spread")
    return (imp <= 16) | (imp > 27) | (np.abs(sp) >= 7)


def table(M, S, k, groups, series, title):
    out = [f"#### {title}", "", "| Band | n | Champion MAE | " + " | ".join(f"{s} gain" for s in series)
           + " | Champion bias | " + " | ".join(f"{s} bias" for s in series) + " | Mean actual |",
           "|---|" + "---|" * (3 + 2 * len(series) + 1)]
    for lab, b in groups:
        m = k & b
        n = int(m.sum())
        if n == 0:
            continue
        cs = [C.cmp(M, S["champ"], S[s], m) for s in series]
        small = " (small)" if n < 150 else ""
        out.append(f"| {lab} | {n}{small} | {np.mean(np.abs(S['champ'][m] - M.y[m])):.3f} | "
                   + " | ".join(C.fmt_c(c) for c in cs) + f" | {C.bias(M, S['champ'], m):+.2f} | "
                   + " | ".join(f"{C.bias(M, S[s], m):+.2f}" for s in series) + f" | {M.y[m].mean():.2f} |")
    return "\n".join(out)


def main(pos, extra=()):
    I, M, S = C.load(pos)
    series = ["ship"] + list(extra)
    k = C.base_mask(M, S, ["champ"] + series)
    st = C.top_n(M, S["champ"], TOP[pos], k)
    print(f"### {pos}: shipped recipe vs champion by line bands\n")
    print(f"All graded rows 2021-26: {int(k.sum())}; overall ship gain {C.fmt_c(C.cmp(M, S['champ'], S['ship'], k))}; "
          f"extreme-line rows (implied <=16 or >27, or |spread| >= 7): {int((k & extreme(M)).sum())}, ship gain "
          f"{C.fmt_c(C.cmp(M, S['champ'], S['ship'], k & extreme(M)))}; starters on extreme rows "
          f"{int((st & extreme(M)).sum())}, {C.fmt_c(C.cmp(M, S['champ'], S['ship'], st & extreme(M)))}\n")
    for g, groups in bands(M).items():
        print(table(M, S, k, groups, series, f"{pos} {g}, all rows"), "\n")
        print(table(M, S, st, groups, series, f"{pos} {g}, starters (top {TOP[pos]} a week by champion)"), "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
