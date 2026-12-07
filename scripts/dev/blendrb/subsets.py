"""blendrb round: the rebuilt RB number vs PR 66's on the event subsets (CLAUDE.md "Every evaluation also reports")
and the player-season view (top and bottom 10% of season residuals). Offline; numpy."""
import numpy as np

import reg  # noqa: F401
import common2 as C

I, M, S = C.load("RB")
k = C.base_mask(M, S)
new = np.load(C.ROOT / ".cache" / "blend" / "rb" / "final_RB.npy")
k &= ~np.isnan(new)
f = lambda c: np.nan_to_num(C.col(M, c)) == 1 if c in M.ci else np.zeros(M.n, bool)  # noqa: E731
subs = {"QB change": C.affected(M, "qb_change"), "a key teammate out": f("a_mate_key_out"),
        "returners": f("om_back"), "a new team": f("a_ros_team_chg")}
print("| Subset | Rows | New vs PR 66 |\n|---|---|---|")
for n, a in subs.items():
    r = C.cmp(M, S["shipL"], new, k & a)
    print(f"| {n} | {int((k & a).sum())} | {C.fmt(r)} |")
# player-season view: residual of PR 66's number summed per player-season
res = M.y - S["shipL"]
key = np.array([f"{s}|{p}" for s, p in zip(M.season, M.pid)])
ps = {}
for i in np.where(k)[0]:
    ps.setdefault(key[i], []).append(i)
mean_res = {q: np.mean(res[v]) for q, v in ps.items() if len(v) >= 4}
vals = np.array(list(mean_res.values()))
hi, lo = np.percentile(vals, 90), np.percentile(vals, 10)
top = np.zeros(M.n, bool)
bot = np.zeros(M.n, bool)
for q, v in ps.items():
    if q in mean_res:
        (top if mean_res[q] >= hi else bot if mean_res[q] <= lo else np.zeros(M.n, bool))[v] = True
for n, a in (("top 10% of player-seasons (under-projected)", top), ("bottom 10% (over-projected)", bot)):
    print(f"| {n} | {int((k & a).sum())} | {C.fmt(C.cmp(M, S['shipL'], new, k & a))} |")
