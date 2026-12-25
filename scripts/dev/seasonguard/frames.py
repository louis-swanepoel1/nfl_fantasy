#!/usr/bin/env python3
"""frames.py: the paired RB rows behind the season guard (reports/season_guard.md), cached once. Offline, numpy.

    frames.py          # build the cache from the scratch arms (a few minutes, 3 processes) and print the tables
    frames.py check    # re-print the per-season tables from the cache (seconds)

Arms (scripts/dev/splitr4, reports/share_split_r4_rebuild.md): A both switches off; B the share split alone at
WR/TE/RB; F the build (WR/TE split + R4, RB's split off); G = F + RB's split; s2, s3 = tree seeds 2 and 3. Each arm's
served number is rebuilt by dev/rainx/rainx.frame. The cache holds the rows every arm grades (the same keys and the
same actual points in every arm, asserted): season, week, pid, team, game, cluster, y, top (F's top 24 of the week),
served_<ARM> for the eight arms, the share columns of A, B, F and G (<col>_<ARM> for vol, om_tsh_c, om_csh_c,
om_xtgt_cq, om_xcar_cq; only `vol` reads the split, the own model's om_ columns are the same in every arm) and the row features of FEATS and PARTS, read from A (the split does not touch them)."""
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
for p in (SCRIPTS, SCRIPTS / "dev" / "rainx", SCRIPTS / "dev" / "bakeoff"):
    sys.path.insert(0, str(p))

RES = Path(os.environ.get("SPLIT_RES", "/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/res"))
CACHE = Path(os.environ.get("SEASONGUARD_CACHE", "/tmp/claude-0/s/411218860976/scratchpad/seasonguard/rb_frames.npz"))
# A and B were fitted on tree seed 1 only (res/As2, Bs2, As3, Bs3 point at walk-forward files that were never made)
ARMS = ("A", "B", "F", "G", "Fs2", "Gs2", "Fs3", "Gs3")
PAIRS = (("A", "B"), ("F", "G"), ("Fs2", "Gs2"), ("Fs3", "Gs3"))
SHARE_COLS = ("vol", "om_tsh_c", "om_csh_c", "om_xtgt_cq", "om_xcar_cq")
SHARE_ARMS = ("A", "B", "F", "G")
FEATS = ("om_g", "om_rookie", "om_miss", "om_back", "om_shr", "om_lead", "om_yrs", "committee", "vacated", "depth1",
         "a_ret_on", "a_ret_since", "a_ret_missed", "a_mate_out_csh", "a_mate_out_tsh", "p_games_s_n", "implied")
PARTS = ("y_tgt", "y_car", "y_snap_sh")
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
# reports/registry/share_split_r4_rebuild_20261223.jsonl (acceptance test 1)
EXPECT = {("A", "B", 2025): -2.10, ("F", "G", 2026): 1.95}


def one(arm):
    import rainx as R
    F = R.frame("RB", RES / arm / "mat", RES / arm / "wf")
    M = F["M"]
    out = {"key": F["key"], "ok": F["ok"], "y": F["y"], "served": F["served"], "top": F["top"], "season": F["season"],
           "cl": F["cl"], "week": M.week, "pid": M.pid, "team": M.team, "game": M.game}
    if arm in SHARE_ARMS:
        for c in SHARE_COLS:
            out[c] = R.x_of(M, c)
    if arm == "A":
        for c in FEATS:
            out["f_" + c] = R.x_of(M, c) if (c in M.ci or c in M.legacy) else np.full(M.n, np.nan)
        z = np.load(RES / arm / "mat" / "mat_RB.npz", allow_pickle=True)
        names = [str(x) for x in z["part_names"]]
        assert len(z["y"]) == M.n
        for c in PARTS:
            out["f_" + c] = z["parts"][:, names.index(c)]
    return arm, out


def build():
    from multiprocessing import Pool
    with Pool(3) as pool:
        got = dict(pool.imap_unordered(one, ARMS))
    A = got["A"]
    ok = np.ones(len(A["key"]), bool)
    for arm in ARMS:
        g = got[arm]
        assert list(g["key"]) == list(A["key"]), f"{arm}: rows differ from A"
        assert np.allclose(g["y"], A["y"], equal_nan=True), f"{arm}: actual points differ from A"
        ok &= g["ok"] & ~np.isnan(g["served"])
    ok &= ~np.isnan(A["y"])
    out = {"season": A["season"][ok], "week": A["week"][ok], "pid": A["pid"][ok], "team": A["team"][ok],
           "game": A["game"][ok], "cluster": A["cl"][ok], "y": A["y"][ok], "top": got["F"]["top"][ok],
           "key": A["key"][ok]}
    for arm in ARMS:
        out["served_" + arm] = got[arm]["served"][ok]
    for arm in SHARE_ARMS:
        for c in SHARE_COLS:
            out[f"{c}_{arm}"] = got[arm][c][ok]
    for k, v in A.items():
        if k.startswith("f_"):
            out[k[2:]] = v[ok]
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE, **out)
    print("wrote", CACHE, "rows", int(ok.sum()), "fields", len(out))


def load():
    z = np.load(CACHE, allow_pickle=False)
    return {k: z[k] for k in z.files}


def paired(C, a, b, mask=None):
    import rainx as R
    m = np.ones(len(C["y"]), bool) if mask is None else mask
    return R.paired(C["y"], C["served_" + a], C["served_" + b], C["season"], C["cluster"], m)


def table(C):
    print(f"rows {len(C['y'])}; by season " + " ".join(f"{s}: {int((C['season'] == s).sum())}" for s in SEASONS))
    print("\n| Pair (off -> on) | Pooled % (z) | " + " | ".join(f"{s} % (z)" for s in SEASONS) + " |")
    print("|---|---|" + "---|" * len(SEASONS))
    bad = []
    for a, b in PAIRS + (("F", "Fs2"),):
        c = paired(C, a, b)
        cells = [f"{100 * c['per'][s]['pct']:+.3f} ({c['per'][s]['z']:+.2f})" for s in SEASONS]
        print(f"| {a} -> {b} | {100 * c['pct']:+.3f} ({c['z']:+.2f}) | " + " | ".join(cells) + " |")
        for s in SEASONS:
            want = EXPECT.get((a, b, s))
            if want is not None and abs(c["per"][s]["z"] - want) > 0.01:
                bad.append((a, b, s, c["per"][s]["z"], want))
    assert not bad, f"the registry's z values are not reproduced: {bad}"
    print("\nacceptance 1: A->B 2025 z -2.10 and F->G 2026 z +1.95 reproduced (within 0.01)")


if __name__ == "__main__":
    if sys.argv[1:2] != ["check"]:
        build()
    table(load())
