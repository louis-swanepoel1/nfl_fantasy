"""Bake-off data (offline; numpy): one cached array file per position, read only through features_store.matrix.

    python3 scripts/dev/bakeoff/data.py build        # .cache/bakeoff/mat_{pos}.npz (about 1 minute a position)

X       every usable store column at the position (F1), float32, gaps as NaN (fills are fitted per fold, training
        rows only, by the engines)
L       the legacy columns the champion reads (fsg.champ NEEDS), float64, gaps as NaN: champ_fs is fitted from these
y, parts  labels (never inputs); bench: bm_champ, champ_4w, bm_sleeper, bm_matrix (scoring only)
Rows: in_champ == 1 rows of the position (the champion's universe), sorted by (season, week, pid).
graded = y_played == 1 and y_pts not null (also the training rows, as the champion's `trainable`).
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "dev"))

OUT = SCRIPTS.parent / ".cache" / "bakeoff"
POS = ("QB", "RB", "WR", "TE")
SEASONS = list(range(2020, 2027))
TARGETS = list(range(2021, 2027))
PARTS = ["y_tgt", "y_car", "y_pass_att", "y_rec", "y_rec_yd", "y_rush_yd", "y_pass_yd", "y_rec_td", "y_rush_td",
         "y_pass_td", "y_int", "y_fum", "y_snap_sh"]
SCHEME_GROUPS = ("scheme_player", "scheme_def", "scheme_off", "cross")
# L4's penalty groups: the store's own groups, merged to nine
PEN_GROUP = {"legacy": "legacy", "player": "player", "role": "role", "avail": "avail", "unplayed": "avail",
             "scheme_player": "scheme", "scheme_def": "scheme", "scheme_off": "scheme", "cross": "scheme",
             "team": "team", "role_team": "team", "team_def": "opp", "game": "lines", "game_team": "lines", "x": "x", "derived": "x"}


def ramp_share(season, current, cur_weeks):
    """The data policy's ramp, the champion's own function (model.ramp_share): the current season
    0.6 n / (n + 10), the rest shared by the seasons before it, each 0.7 of the one after."""
    import model
    return model.ramp_share(int(season), int(current), int(cur_weeks))


def ramp_weights(season, week, current):
    """Per-row training weight, as own_model._shares: the season's share spread evenly over its rows."""
    cur_weeks = len(set(week[season == current].tolist()))
    w = np.zeros(len(season))
    for s in np.unique(season):
        k = season == s
        w[k] = ramp_share(int(s), current, cur_weeks) / k.sum()
    return w


def col_group(man, c):
    F = man["features"]
    if c in F:
        return F[c].get("group") or "x"
    if c.startswith("o_") and "d_" + c[2:] in F:
        return F["d_" + c[2:]].get("group")
    return "x"


def add_derived(X, cols, pos):
    """(X, cols) with the position's derived inputs appended (blend_model.DERIVED_X: flag x level as a float32 product
    of the two store columns, the flag thresholded where the spec says, NaN when either is missing), the definition
    the scorer reads live (blend_model.derived_value)."""
    import blend_model as BM
    der = BM.DERIVED_X.get(pos) or {}
    cols = list(cols)
    new = []
    for n, (a, b, thr) in der.items():
        if n in cols:
            continue
        fa, fb = X[:, cols.index(a)].astype(np.float32), X[:, cols.index(b)].astype(np.float32)
        if thr is not None:
            fa = np.where(np.isnan(fa), np.nan, (fa >= np.float32(thr)).astype(np.float32)).astype(np.float32)
        new.append((fa * fb).astype(np.float32))
        cols.append(n)
    if new:
        X = np.column_stack([X] + new).astype(np.float32)
    return X, cols


def drop_flag_only(X, cols, pos):
    """(X, cols, flags, flag names): the position's flag-only store columns (blend_model.FLAG_ONLY: rain_mm) taken
    out of the member columns once the derived inputs are made from them, so no member reads the raw flag as a
    column and no export lists it. They are kept beside the matrix (`flags`, `flag_names`): the scorer makes a
    derived input from the row's own fields (blend_model.derived_value), so the walk-forward rows need the flag
    (train_blend.hist_rows). A position without one gets (X, cols, None, [])."""
    import blend_model as BM
    gone = [c for c in BM.FLAG_ONLY.get(pos, ()) if c in cols]
    if not gone:
        return X, list(cols), None, []
    keep = [i for i, c in enumerate(cols) if c not in gone]
    return X[:, keep], [cols[i] for i in keep], X[:, [cols.index(c) for c in gone]].astype(np.float32), gone


def col_group_of(man, c, pos):
    import blend_model as BM
    return "derived" if c in (BM.DERIVED_X.get(pos) or {}) else col_group(man, c)


def champ_fields_ok(ch: dict) -> None:
    """The champion's walk-forward numbers (champ.json.gz) must be made under today's own_model.FIELDS_VERSION, as
    the store's legacy columns are: else the matrix would pair the new om_* columns with an older champion's numbers
    (league points history, reports/league_points_build.md). Rebuild them with setup_champ.py."""
    import own_model as OM
    if ch.get("fields_version") != OM.FIELDS_VERSION:
        raise SystemExit(f"champ.json.gz was made under own_model FIELDS_VERSION {ch.get('fields_version')}, now "
                         f"{OM.FIELDS_VERSION}: rebuild it (scripts/dev/bakeoff/setup_champ.py) and save it to the "
                         f"training branch (reports/league_points_build.md)")


def build(pos, out=None):
    """Writes mat_{pos}.npz to `out` (default OUT; a new week's matrix for the weekly blend job goes to its own
    folder, so the bake-off's files are never rewritten). The champion's walk-forward numbers are read from OUT."""
    import features_store as FS
    import fs_store_report as R
    sys.path.insert(0, str(SCRIPTS / "fsg"))
    import champ as CH
    man = FS.load_manifest()
    cols = R.usable_cols(man, pos)
    legacy = [c for c in CH.NEEDS[pos]]
    assert all(c in cols for c in legacy), [c for c in legacy if c not in cols]
    M = FS.matrix(pos, SEASONS, cols, impute="none", manifest=man)
    ids = M["ids"]
    n = len(ids["pid"])
    keep = np.array([ids["in_champ"][i] == 1 for i in range(n)])
    order = sorted((i for i in range(n) if keep[i]), key=lambda i: (ids["season"][i], ids["week"][i], ids["pid"][i]))
    idx = np.array(order)

    def arr(v, dt):
        return np.array([np.nan if x is None else x for x in v], dt)[idx]
    import blend_model as BM
    cols = [c for c in cols if c not in BM.CHAMPION_ONLY.get(pos, ())]   # the champion's own inputs (legacy block only)
    X = np.column_stack([arr(M["X"][c], np.float32) for c in cols])
    X, cols = add_derived(X, cols, pos)
    X, cols, FL, flag_names = drop_flag_only(X, cols, pos)
    L = np.column_stack([arr(M["X"][c], np.float64) for c in legacy])
    del M
    keys = [(ids["season"][i], ids["week"][i], ids["pid"][i]) for i in order]
    lab = FS.read_labels(SEASONS, ["y_pts", "y_played"] + PARTS)
    bm = FS.read_benchmarks(SEASONS, ["bm_champ", "bm_sleeper", "bm_matrix"])

    def joined(tab, names):
        d = {}
        for s, (i2, c) in tab.items():
            for j, k in enumerate(zip(i2["season"], i2["week"], i2["pid"])):
                d[k] = [c.get(nm, [None] * (j + 1))[j] for nm in names]
        out = np.full((len(keys), len(names)), np.nan)
        for r, k in enumerate(keys):
            if k in d:
                out[r] = [np.nan if v is None else v for v in d[k]]
        return out
    Y = joined(lab, ["y_pts", "y_played"] + PARTS)
    B = joined(bm, ["bm_champ", "bm_sleeper", "bm_matrix"])
    ch = json.loads(gzip.decompress((OUT / "champ.json.gz").read_bytes()))
    champ_fields_ok(ch)
    ch = ch["preds"]
    c4 = np.array([(ch.get("|".join(map(str, k))) or [None, None])[1] or np.nan for k in keys], float)
    c1 = np.array([(ch.get("|".join(map(str, k))) or [None, None])[0] or np.nan for k in keys], float)
    zero = np.array([(ch.get("|".join(map(str, k))) or [1, 1])[0] == 0.0 for k in keys])
    c1[zero] = 0.0
    c4[np.array([(ch.get("|".join(map(str, k))) or [1, 1])[1] == 0.0 for k in keys])] = 0.0
    dest = Path(out) if out else OUT
    dest.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        dest / f"mat_{pos}.npz", X=X, L=L, cols=np.array(cols), legacy=np.array(legacy),
        groups=np.array([col_group_of(man, c, pos) for c in cols]),
        season=np.array([k[0] for k in keys]), week=np.array([k[1] for k in keys]), pid=np.array([k[2] for k in keys]),
        team=np.array([ids["team"][i] or "" for i in order]), opp=np.array([ids["opp"][i] or "" for i in order]),
        game=np.array([ids["game_id"][i] or "" for i in order]),
        y=Y[:, 0], played=Y[:, 1], parts=Y[:, 2:], part_names=np.array(PARTS),
        champ=c1, champ_4w=c4, bm_champ=B[:, 0], sleeper=B[:, 1], matrix=B[:, 2],
        **({"flags": FL, "flag_names": np.array(flag_names)} if flag_names else {}))
    print(pos, X.shape, "legacy", L.shape, "graded", int(((Y[:, 1] == 1) & ~np.isnan(Y[:, 0])).sum()), flush=True)


class Mat:
    def __init__(self, pos, root=None):
        z = np.load((Path(root) if root else OUT) / f"mat_{pos}.npz")
        self.pos = pos
        for k in z.files:
            setattr(self, k, z[k])
        self.cols = [str(c) for c in self.cols]
        self.legacy = [str(c) for c in self.legacy]
        self.groups = np.array([str(g) for g in self.groups])
        self.flag_names = [str(c) for c in getattr(self, "flag_names", ())]   # flag-only columns (drop_flag_only)
        self.n = len(self.y)
        self.graded = (self.played == 1) & ~np.isnan(self.y)
        self.ci = {c: i for i, c in enumerate(self.cols)}
        self.cluster = np.array([f"{s}-{w}-{g}" if g else f"{s}-{w}-{t}" for s, w, g, t in
                                 zip(self.season, self.week, self.game, self.team)])

    def part(self, name):
        return self.parts[:, list(self.part_names).index(name)]

    def before(self, s, w):
        return self.graded & ((self.season < s) | ((self.season == s) & (self.week < w)))

    def test(self, s, w):
        return self.graded & (self.season == s) & (self.week == w)


if __name__ == "__main__":
    for p in (sys.argv[2:] or POS):
        build(p)
