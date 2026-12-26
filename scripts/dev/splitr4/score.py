#!/usr/bin/env python3
"""score.py: served accuracy of the rebuilt Blend stores under rule 1's share split by games and the derived Base
priors (reports/share_split_r4_rebuild.md). Offline, numpy.

    score.py register                                  # the ideas and their one primary each, before any score
    score.py pair POS A_DIR B_DIR VARIANT [--record]   # A_DIR, B_DIR: <dir>/mat/mat_<POS>.npz and <dir>/wf/<POS>.json.gz

Both stores are rebuilt from the same raw files by the training job's own code (weekly refits), the switches off (A)
and on (B). The served number of each is rebuilt as dev/rainx/rainx.frame does (the rank recipe where it differs,
its walk-forward median shift, the lean to the Base model) and compared row by row, rolling origin 2021-26, paired
SEs clustered by team-game (rainx.paired). Targeted rows: a share-split variant's are the rows whose volume number
(`vol`) moved 0.05+ points; an R4 variant's the player's first four games of the season (om_g < 4), where a prior
carries most; both on: either. Pick-right: scripts/pairwise.py on A's top 24 RB / 36 WR / 12 TE of each week (the
same rows for both numbers; close = A's and B's numbers within 3 points each), and rainx.pick_right's close calls."""
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
for p in (SCRIPTS, SCRIPTS / "dev" / "rainx", SCRIPTS / "dev" / "bakeoff"):
    sys.path.insert(0, str(p))
import pairwise as PW  # noqa: E402
import rainx as R  # noqa: E402

P = R.P
# SPLITR4_REG: the registry file (default the 23 Dec rebuild's); the 25 Dec RB run is
# SPLITR4_REG=reports/registry/rb_split_on_20261225.jsonl with the RBON variants below.
REG = Path(os.environ.get("SPLITR4_REG") or SCRIPTS.parent / "reports" / "registry" / "share_split_r4_rebuild_20261223.jsonl")
RB_SOUND = ("a back's target share has a long memory and his carry share a short one; the share itself is predicted "
            "better (RB target share +2.79% of the share error, z 6.4; carries +0.80%, z 3.4; "
            "reports/research_share_games.md)")
# The 25 Dec RB split run (idea "rb_split_on", registered 2ccf1647): CLI variant = registry variant; targeted rows
# = vol moved 0.05+ as for "rbsplit". The primary's run also records top24_rows, first_four_games and
# base_member_alone from the same frame (each registered as its own diagnostic).
RBON = ("H_to_HRB_seed1", "H_to_HRB_seed2", "H_to_HRB_seed3", "seed_noise_H_s1_s2")
RBON_PRIMARY = "H_to_HRB_seed1"
IDEAS = {
    "split": ("Rule 1 share split by games played, served number",
              "a share's season weight waits for the games a season share needs (window alone until game 3 at WR/TE, "
              "4 for a back's targets, 6 for his carries): measured on the next game's share, "
              "reports/research_share_games.md"),
    "r4": ("Derived Base priors (R4), served number",
           "seven Base priors read per position on rolling-origin walks and held-out 2026, "
           "reports/redo_r4_base_priors.md"),
    "both": ("Share split by games and derived Base priors together, served number",
             "the two changes above in one rebuild (owner, 23 Dec 2026: fold R4 into the share-split rebuild)"),
    "rbsplit": ("Share split by games at RB on top of WR/TE split and R4, served number",
                "a back's target share has a long memory and his carry share a short one "
                "(reports/research_share_games.md); checked on three tree seeds before RB joins the switch"),
}
TOPN = {"RB": 24, "WR": 36, "TE": 12}


def register():
    reg = P.Registry(REG)
    for v, (idea, sound) in IDEAS.items():
        reg.register(idea, v, f"served MAE, B (switch on) against A (off), every graded row 2021-26; sound: {sound}",
                     primary=True)
    print("registered", len(IDEAS), "->", REG)


def pairwise(F, a, b, pos):
    """scripts/pairwise.py on A's weekly top rows: (A all, A close, B all, B close, pairs, close pairs)."""
    rows_a, rows_b = [], []
    for q in np.unique(F["sw"][F["ok"]]):
        m = np.where(F["ok"] & (F["sw"] == q))[0]
        o = m[np.argsort(-a[m], kind="stable")][:TOPN[pos]]
        for i in o:
            rows_a.append((int(q), float(a[i]), float(F["y"][i])))
            rows_b.append((int(q), float(b[i]), float(F["y"][i])))
    ha, hb = PW.hit_rate(rows_a), PW.hit_rate(rows_b)
    return ha, hb


def pair(pos, da, db, variant, record=False):
    A = R.frame(pos, Path(da) / "mat", Path(da) / "wf")
    B = R.frame(pos, Path(db) / "mat", Path(db) / "wf")
    assert list(A["key"]) == list(B["key"]), f"{pos}: the two matrices hold different rows"
    assert np.allclose(A["y"], B["y"], equal_nan=True)
    ok = A["ok"] & B["ok"]
    y, a, b = A["y"], A["served"], B["served"]
    F = dict(A, ok=ok)
    va, vb = R.x_of(A["M"], "vol"), R.x_of(B["M"], "vol")
    dv = np.nan_to_num(np.abs(vb - va), nan=0.0)
    g = R.x_of(A["M"], "om_g")
    early = ok & (np.nan_to_num(g, nan=0.0) < 4)
    moved = ok & (dv >= 0.05)
    tgt = moved if variant in RBON else {"split": moved, "rbsplit": moved, "r4": early, "both": moved | early}[variant]
    c = R.paired(y, a, b, A["season"], A["cl"], ok)
    t = R.paired(y, a, b, A["season"], A["cl"], tgt)
    tp = R.paired(y, a, b, A["season"], A["cl"], ok & A["top"])
    te = R.paired(y, a, b, A["season"], A["cl"], early)
    tm = R.paired(y, a, b, A["season"], A["cl"], moved) if moved.sum() >= 20 else None
    ch = R.paired(y, np.where(np.isnan(A["M"].champ), np.nan, A["M"].champ), B["M"].champ, A["season"], A["cl"], ok)
    sub = None if t is None else {"gain": t["gain"], "se": t["se"], "z": t["z"], "n": t["n"]}
    idea, sound = ("rb_split_on", RB_SOUND) if variant in RBON else IDEAS[variant]
    reg = P.Registry(REG)
    vd = P.verdict(c["per"], subset=sub, sound=sound, registry_entry=reg.entry(idea, variant))
    vd_rule = P.verdict(c["per"], subset=sub, sound=sound)     # the rule alone, registration aside (diagnostics)
    block = P.season_check(c["per"])
    p0, n0 = R.pick_right(F, a)
    p1, _ = R.pick_right(F, b)
    ha, hb = pairwise(F, a, b, pos)
    s26 = c["per"].get(2026, {"pct": 0.0, "z": 0.0})
    seas = " ".join(f"{100 * c['per'][s]['pct']:+.2f}" for s in R.TARGETS if s in c["per"])
    d = b - a
    print(f"\n### {pos} {variant}: {da} -> {db}; rows {int(ok.sum())}, targeted {int(tgt.sum())}, vol moved 0.05+ {int(moved.sum())}")
    print(f"served MAE: {c['mae_a']:.4f} -> {c['mae_b']:.4f}, {100 * c['pct']:+.3f}% (z {c['z']:+.2f}); won/tied {c['won']}/{len(c['per'])}; "
          f"seasons {seas}; 2026 {100 * s26['pct']:+.2f}% (z {s26['z']:+.1f})")
    print(f"targeted rows: {R.cell(t)}; vol-moved rows: {R.cell(tm)}; first four games: {R.cell(te)}; top rows: {R.cell(tp)}; "
          f"the Base member alone: {R.cell(ch)}")
    print(f"pick-right (pairwise.py, A's top {TOPN[pos]} a week): {100 * ha['hit']:.2f}% -> {100 * hb['hit']:.2f}% ({ha['pairs']} pairs); "
          f"close {100 * ha['close_hit']:.2f}% ({ha['close_pairs']}) -> {100 * hb['close_hit']:.2f}% ({hb['close_pairs']}); "
          f"close calls (rainx) {p0:.2f}% -> {p1:.2f}% ({n0} pairs)")
    print(f"moves: mean |move| {np.nanmean(np.abs(d[ok])):.4f}, largest {np.nanmax(np.abs(d[ok])):.2f}, rows moved 0.5+ {int((np.abs(d[ok]) >= 0.5).sum())}")
    why = vd["path"] or ("no path: " + ("; ".join(vd["reasons"]) or str(vd.get("registry"))))
    zs = [c["z"], s26["z"], t["z"] if t else 0.0]
    print("z by season: " + " ".join(f"{s} {c['per'][s]['z']:+.2f}" for s in R.TARGETS if s in c["per"])
          + f"; season_check (blocks below z {P.SEASON_BLOCK_Z}): {block or 'none'}")
    print(f"the rule alone (registration aside): {vd_rule['path']}; registry: {vd.get('registry')}")
    print(f"protocol.verdict: {why}; sound-path z (pooled, 2026, targeted): {zs[0]:+.2f}, {zs[1]:+.2f}, {zs[2]:+.2f}; all >= -1: {min(zs) >= -1}")
    out = {"pos": pos, "variant": variant, "a": str(da), "b": str(db), "pooled": [c["pct"], c["z"], c["n"]],
           "mae": [c["mae_a"], c["mae_b"]], "won": c["won"],
           "seasons": {str(s): [x["pct"], x["z"], x["n"]] for s, x in c["per"].items()},
           "targeted": None if t is None else [t["pct"], t["z"], t["n"]],
           "moved": None if tm is None else [tm["pct"], tm["z"], tm["n"]],
           "early": None if te is None else [te["pct"], te["z"], te["n"]],
           "top": None if tp is None else [tp["pct"], tp["z"], tp["n"]],
           "base": None if ch is None else [ch["pct"], ch["z"], ch["n"]],
           "pairwise": [ha["hit"], hb["hit"], ha["pairs"], ha["close_hit"], hb["close_hit"], ha["close_pairs"], hb["close_pairs"]],
           "close_calls": [p0, p1, n0], "path": vd["path"], "sound_z_ok": bool(min(zs) >= -1)}
    if variant in RBON:
        out.update(z_by_season={str(s): x["z"] for s, x in c["per"].items()}, season_check=block,
                   path_rule_alone=vd_rule["path"], registry=vd.get("registry"), reasons=vd["reasons"],
                   watch=vd["watch"],
                   ship=bool(variant == RBON_PRIMARY and vd["path"] and not any(x["z"] < -2 for x in c["per"].values())))
        print(f"SHIP RULE (path and no season below z -2): {out['ship']}" if variant == RBON_PRIMARY else "")
    print(json.dumps(out))
    if record:
        reg.record(idea, variant, out)
        if variant == RBON_PRIMARY:
            for v, x in (("top24_rows", tp), ("first_four_games", te), ("base_member_alone", ch)):
                r = None if x is None else {"pct": x["pct"], "z": x["z"], "n": x["n"], "mae": [x["mae_a"], x["mae_b"]],
                                            "seasons": {str(s): [y["pct"], y["z"], y["n"]] for s, y in x["per"].items()},
                                            "from": f"{RBON_PRIMARY} run ({da} -> {db})"}
                reg.record(idea, v, r)
    return out


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--record"]
    if a[0] == "register":
        register()
    else:
        pair(a[1], a[2], a[3], a[4], "--record" in sys.argv)
